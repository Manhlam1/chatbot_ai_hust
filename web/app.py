"""Web server: giao diện chat + API, kèm lịch tự động cập nhật dữ liệu lúc UPDATE_TIME (mặc định 12:00).

    python web/app.py                 # mở http://127.0.0.1:8000
    uvicorn web.app:app --port 8000   # cách khác

API chính:
    GET  /api/status                  thống kê dữ liệu, LLM có thể chọn, lịch cập nhật
    POST /api/chat                    hỏi đáp, trả về luồng Server-Sent Events (status/chunks/delta/final)
    GET  /api/search?q=...            chỉ tìm kiếm (không gọi LLM) - để debug
    GET  /api/articles, /api/articles/{id}   duyệt dữ liệu đã crawl
    GET  /api/update, POST /api/update       xem log / kích hoạt cập nhật ngay
"""
import json
import sys
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config  # noqa: E402
from rag import llm as llm_mod  # noqa: E402
from rag import store  # noqa: E402
from rag.updater import DailyScheduler, UpdateManager  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"


class State:
    rag = None
    rag_error = None
    lock = threading.Lock()
    updates = UpdateManager()
    scheduler = None


S = State()


def get_rag():
    """Tạo pipeline RAG lần đầu cần dùng (server vẫn chạy được khi chưa có dữ liệu)."""
    with S.lock:
        if S.rag is None:
            from rag.ask import RAG
            try:
                S.rag = RAG()
                S.rag_error = None
            except Exception as e:
                S.rag_error = f"{type(e).__name__}: {e}"
                raise HTTPException(503, f"Chưa sẵn sàng: {S.rag_error}. Hãy chạy cập nhật dữ liệu trước.")
        return S.rag


def _warmup():
    """Nạp sẵn chỉ mục + model embedding/reranker để câu hỏi đầu tiên không phải chờ lâu."""
    try:
        r = get_rag()
        r.retriever.search("Đại học Bách khoa Hà Nội", k=1)
    except Exception as e:  # chưa có dữ liệu: bỏ qua
        print(f"[warmup] bỏ qua: {e}", file=sys.stderr)


@asynccontextmanager
async def lifespan(app):
    threading.Thread(target=_warmup, daemon=True, name="warmup").start()
    if config.SCHEDULER_ENABLED:
        S.scheduler = DailyScheduler(S.updates)
        S.scheduler.start()
        print(f"[lịch] tự động cập nhật dữ liệu lúc {config.UPDATE_TIME} hằng ngày "
              f"(lần tới: {S.scheduler.next_run:%Y-%m-%d %H:%M})")
    yield
    if S.scheduler:
        S.scheduler.stop()


app = FastAPI(title="HUST News RAG", version="3.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


# ------------------------------------------------------------------ trạng thái
@app.get("/api/status")
def status():
    data = {"ready": False, "providers": llm_mod.providers(), "default_provider": llm_mod.normalize(None),
            "config": {"top_k": config.TOP_K, "decompose": config.QUERY_DECOMPOSE, "verify": config.VERIFY_ANSWER,
                       "embed_model": config.EMBED_MODEL, "rerank": config.RERANK,
                       "retrieval_mode": config.RETRIEVAL_MODE, "fusion": config.FUSION},
            "scheduler": {"enabled": config.SCHEDULER_ENABLED, "time": config.UPDATE_TIME,
                          "next_run": S.scheduler.next_run.isoformat(timespec="minutes") if S.scheduler else None},
            "update": S.updates.snapshot() | {"log": []}, "admin_token_required": bool(config.ADMIN_TOKEN)}
    try:
        conn = store.connect(readonly=True)
    except FileNotFoundError:
        data["message"] = "Chưa có dữ liệu. Vào tab Hệ thống và bấm \"Cập nhật ngay\"."
        return data
    try:
        data["stats"] = store.stats(conn)
        data["categories"] = [{"name": n, "count": c} for n, c in store.category_counts(conn)]
    finally:
        conn.close()
    data["ready"] = data["stats"]["embedded"] > 0
    if S.rag is not None:
        data["retrieval"] = S.rag.retriever.describe()
    return data


# ------------------------------------------------------------------ hỏi đáp
class Turn(BaseModel):
    question: str
    answer: str = ""


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    provider: Optional[str] = None
    history: List[Turn] = []
    category: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    k: Optional[int] = Field(None, ge=1, le=15)
    decompose: Optional[bool] = None
    verify: Optional[bool] = None


def _sse(event, data):
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _filters(category, date_from, date_to):
    f = {k: v for k, v in (("category", category), ("date_from", date_from), ("date_to", date_to)) if v}
    return f or None


@app.post("/api/chat")
def chat(req: ChatRequest):
    rag = get_rag()
    from rag.ask import public_chunk
    provider = llm_mod.normalize(req.provider)
    try:
        llm_mod.get_llm(provider)  # báo lỗi cấu hình ngay (vd. chưa điền API key)
    except RuntimeError as e:
        raise HTTPException(400, str(e))

    def gen():
        try:
            for ev, data in rag.events(req.question.strip(), provider=provider,
                                       filters=_filters(req.category, req.date_from, req.date_to),
                                       history=[t.model_dump() for t in req.history], k=req.k,
                                       decompose=req.decompose, verify=req.verify, stream=True):
                if ev == "final":
                    data = {k: v for k, v in data.items() if k != "chunks"} | {
                        "chunks": [public_chunk(i, c) for i, c in enumerate(data["chunks"], 1)]}
                yield _sse(ev, data)
        except Exception as e:
            yield _sse("error", {"message": str(e)})

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/search")
def search(q: str = Query(..., min_length=1), k: int = Query(config.TOP_K, ge=1, le=30),
           category: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None):
    from rag.ask import public_chunk
    rag = get_rag()
    rag.retriever.refresh()
    res = rag.retriever.search(q, k, _filters(category, date_from, date_to))
    return {"query": q, "retrieval": rag.retriever.describe(),
            "results": [public_chunk(i, c) for i, c in enumerate(res, 1)]}


# ------------------------------------------------------------------ dữ liệu
@app.get("/api/articles")
def articles(q: Optional[str] = None, category: Optional[str] = None, date_from: Optional[str] = None,
             date_to: Optional[str] = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    try:
        conn = store.connect(readonly=True)
    except FileNotFoundError:
        return {"total": 0, "items": [], "page": page, "page_size": page_size}
    try:
        total, items = store.list_articles(conn, q, category, date_from, date_to, page_size, (page - 1) * page_size)
    finally:
        conn.close()
    return {"total": total, "items": items, "page": page, "page_size": page_size}


@app.get("/api/articles/{aid}")
def article(aid: str):
    conn = store.connect(readonly=True)
    try:
        a = store.get_article(conn, aid)
        if a is None:
            raise HTTPException(404, "Không tìm thấy bài")
        a["n_chunks"] = conn.execute("SELECT COUNT(*) FROM chunks WHERE article_id=?", (aid,)).fetchone()[0]
        a["attachment_files"] = store.attachments_of(conn, a["attachments"])  # trạng thái đọc từng file
    finally:
        conn.close()
    a.pop("content_hash", None)
    a.pop("chunked_hash", None)
    return a


# ------------------------------------------------------------------ cập nhật
@app.get("/api/update")
def update_status():
    snap = S.updates.snapshot()
    snap["scheduler"] = {"enabled": config.SCHEDULER_ENABLED, "time": config.UPDATE_TIME,
                         "next_run": S.scheduler.next_run.isoformat(timespec="minutes") if S.scheduler else None}
    return snap


@app.post("/api/update", status_code=202)
def update_now(x_admin_token: Optional[str] = Header(None)):
    if config.ADMIN_TOKEN and x_admin_token != config.ADMIN_TOKEN:
        raise HTTPException(403, "Sai hoặc thiếu admin token")
    if not S.updates.start(trigger="bấm trên web"):
        raise HTTPException(409, "Đang có một lượt cập nhật chạy")
    return {"started": True}


def main():
    import uvicorn
    print(f"Mở trình duyệt: http://{config.WEB_HOST}:{config.WEB_PORT}")
    uvicorn.run(app, host=config.WEB_HOST, port=config.WEB_PORT, log_level="info")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
