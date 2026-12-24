"""Chạy chatbot RAG trên bộ test và lưu toàn bộ dự đoán + ngữ cảnh truy xuất.

Ví dụ:
    python eval/run_eval.py --testset eval/data/testset.jsonl --provider api --mode hybrid --tag api_hybrid
    python eval/run_eval.py --testset eval/data/testset.jsonl --provider api --mode bm25 --tag api_bm25
    python eval/run_eval.py --testset eval/data/testset.jsonl --provider api --mode hybrid --no-rerank --tag api_hybrid_norerank
    python eval/run_eval.py --testset eval/data/testset.jsonl --provider ollama --mode hybrid --tag qwen_hybrid --resume

Đầu ra:
- eval/results/<tag>/predictions.jsonl : câu trả lời, chunk truy xuất, context, thời gian chạy từng câu
- eval/results/<tag>/config.json       : cấu hình lần chạy (không lưu API key)
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from rag.ask import RAG, format_context  # noqa: E402
from rag.index import Retriever  # noqa: E402

MAX_CONTEXT_CHARS = 6000


def _load_jsonl(path):
    rows = []
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if ln:
            rows.append(json.loads(ln))
    return rows


def _load_done_ids(path):
    """Đọc các ID đã chạy thành công (không có lỗi) trong predictions.jsonl."""
    done = set()
    if path.exists():
        for ln in path.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln:
                try:
                    obj = json.loads(ln)
                    if not obj.get("error"):
                        done.add(obj["id"])
                except (ValueError, KeyError):
                    pass
    return done


def _prepare_resume(path):
    """Dọn các dòng lỗi cũ và khử trùng ID (giữ dòng cuối) trước khi chạy tiếp --resume."""
    if not path.exists():
        return set()
    kept_order = []
    kept_by_id = {}
    n_err = 0
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            obj = json.loads(ln)
            qid = obj["id"]
        except (ValueError, KeyError):
            n_err += 1
            continue
        if obj.get("error"):
            n_err += 1
            continue
        if qid not in kept_by_id:
            kept_order.append(qid)
        kept_by_id[qid] = obj
    kept = [kept_by_id[qid] for qid in kept_order]
    with path.open("w", encoding="utf-8") as f:
        for obj in kept:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    print(f"[resume] bỏ {n_err} dòng lỗi cũ, giữ {len(kept)} dòng", flush=True)
    return set(kept_by_id)


def _pack_retrieved(chunks):
    out = []
    for rank, c in enumerate(chunks or [], 1):
        out.append({
            "rank": rank,
            "chunk_id": c.get("chunk_id"),
            "article_id": c.get("article_id"),
            "title": c.get("title"),
            "url": c.get("url"),
            "kind": c.get("kind") or "text",
            "score": round(float(c.get("score", 0.0)), 4),
        })
    return out


def _default_tag(args):
    mode = args.mode or config.RETRIEVAL_MODE
    if args.retrieval_only:
        parts = ["retr", mode]
        if args.no_rerank:
            parts.append("norerank")
        return "_".join(parts)
    prov = args.provider or config.LLM_PROVIDER
    parts = [prov, mode]
    if args.no_rerank:
        parts.append("norerank")
    if args.no_decompose:
        parts.append("nodec")
    if args.verify:
        parts.append("verify")
    return "_".join(parts)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Chạy chatbot RAG trên bộ test đánh giá")
    ap.add_argument("--testset", default=str(ROOT / "eval" / "data" / "testset.jsonl"), help="file testset JSONL")
    ap.add_argument("--provider", choices=["ollama", "api", "openai"], help="ghi đè LLM_PROVIDER")
    ap.add_argument("--mode", choices=["vector", "bm25", "hybrid"], help="ghi đè RETRIEVAL_MODE")
    ap.add_argument("--no-rerank", action="store_true", help="tắt cross-encoder rerank")
    ap.add_argument("--k", type=int, help="số chunk truy xuất (mặc định TOP_K)")
    ap.add_argument("--no-decompose", action="store_true", help="tắt bước tách câu hỏi nhiều ý")
    ap.add_argument("--verify", action="store_true", help="bật bước LLM tự soát câu trả lời")
    ap.add_argument("--retrieval-only", action="store_true",
                    help="chỉ chạy tìm kiếm, không gọi LLM (đo Hit@k/MRR, chạy CPU được)")
    ap.add_argument("--tag", help="tên thư mục kết quả trong eval/results/<tag>")
    ap.add_argument("--out-dir", default=str(ROOT / "eval" / "results"), help="thư mục gốc lưu kết quả")
    ap.add_argument("--limit", type=int, help="chỉ chạy N câu đầu (dùng thử nhanh)")
    ap.add_argument("--sleep", type=float, default=None, help="giây nghỉ giữa các câu (mặc định đọc EVAL_SLEEP)")
    ap.add_argument("--max-consecutive-errors", type=int, default=5,
                    help="dừng sớm nếu gặp N lỗi liên tiếp (mặc định 5; 0 = không dừng)")
    ap.add_argument("--resume", action="store_true", help="bỏ qua các ID đã chạy thành công, tự làm lại dòng lỗi")
    args = ap.parse_args()

    testset = _load_jsonl(args.testset)
    if args.limit:
        testset = testset[: args.limit]
    if not testset:
        raise RuntimeError(f"Bộ test rỗng: {args.testset}")

    tag = args.tag or _default_tag(args)
    run_dir = Path(args.out_dir) / tag
    run_dir.mkdir(parents=True, exist_ok=True)
    pred_path = run_dir / "predictions.jsonl"
    cfg_path = run_dir / "config.json"

    done_ids = _prepare_resume(pred_path) if args.resume else set()
    if not args.resume and pred_path.exists():
        pred_path.unlink()

    sleep_s = float(os.getenv("EVAL_SLEEP", "0")) if args.sleep is None else float(args.sleep)

    # Khởi tạo Retriever 1 lần để không tải lại model embedding/rerank mỗi câu
    k = args.k or config.TOP_K
    retriever = Retriever(mode=args.mode, rerank=False if args.no_rerank else None)
    rag = None
    if not args.retrieval_only:
        rag = RAG(
            mode=args.mode,
            k=k,
            provider=args.provider,
            decompose=False if args.no_decompose else None,
            verify=True if args.verify else None,
            retriever=retriever,
        )
        # Kiểm tra kết nối LLM trước khi chạy cả bộ test (tránh ghi hàng trăm dòng lỗi khi Ollama chết)
        try:
            rag.llm.chat([{"role": "user", "content": "Trả lời: OK"}], max_tokens=5)
        except Exception as e:
            print(
                f"[LỖI] Không gọi được LLM {rag.llm.name}: {e} "
                "(Ollama đã chạy chưa? Chạy `ollama serve` rồi chạy lại với `--resume`)",
                file=sys.stderr,
                flush=True,
            )
            sys.exit(2)

    run_cfg = {
        "tag": tag,
        "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "testset": str(args.testset),
        "n_total": len(testset),
        "retrieval_only": bool(args.retrieval_only),
        "llm": None if args.retrieval_only else rag.llm.name,
        "provider": None if args.retrieval_only else rag.provider,
        "mode": retriever.mode,
        "rerank": retriever.rerank,
        "retriever_desc": retriever.describe(),
        "k": k,
        "decompose": False if args.retrieval_only else rag.decompose,
        "verify": False if args.retrieval_only else rag.verify,
        "n_articles": retriever.n_articles(),
        "n_chunks": retriever.n_chunks,
    }
    cfg_path.write_text(json.dumps(run_cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.retrieval_only:
        print(f"[run_eval:{tag}] RETRIEVAL-ONLY | {retriever.describe()} | k={k} | "
              f"{len(testset)} câu (đã có {len(done_ids)})", flush=True)
    else:
        print(f"[run_eval:{tag}] LLM={rag.llm.name} | {retriever.describe()} | k={rag.k} | "
              f"decompose={rag.decompose} | verify={rag.verify} | {len(testset)} câu (đã có {len(done_ids)})",
              flush=True)

    n_ok = n_err = consec_err = 0
    with pred_path.open("a", encoding="utf-8") as fout:
        for i, item in enumerate(testset, 1):
            qid = item["id"]
            if qid in done_ids:
                continue
            t0 = time.time()
            rec = {
                "id": qid,
                "question": item["question"],
                "qtype": item.get("qtype", "unknown"),
                "gold_answer": item.get("gold_answer", ""),
                "gold_article_ids": item.get("gold_article_ids") or [],
                "gold_chunk_ids": item.get("gold_chunk_ids") or [],
                "retrieval_only": bool(args.retrieval_only),
                "answer_body": "",
                "refused": False,
                "cited": [],
                "retrieved": [],
                "context": "",
                "timings": {},
                "error": None,
            }
            try:
                if args.retrieval_only:
                    retriever.refresh()
                    chunks = retriever.search(item["question"], k)
                    dt = round(time.time() - t0, 3)
                    rec["retrieved"] = _pack_retrieved(chunks)
                    rec["context"] = format_context(chunks)[:MAX_CONTEXT_CHARS]
                    rec["timings"] = {"retrieve": dt, "total": dt}
                    n_ok += 1
                    consec_err = 0
                    print(f"[{i}/{len(testset)}] {qid} ({rec['qtype']}) -> RETR ({dt:.2f}s)", flush=True)
                else:
                    res = rag.answer(item["question"], stream=False)
                    chunks = res.get("chunks") or []
                    rec["answer_body"] = res.get("answer_body", "")
                    rec["refused"] = bool(res.get("refused"))
                    rec["cited"] = res.get("cited") or []
                    rec["retrieved"] = _pack_retrieved(chunks)
                    rec["context"] = format_context(chunks)[:MAX_CONTEXT_CHARS]
                    rec["timings"] = res.get("timings") or {}
                    n_ok += 1
                    consec_err = 0
                    status = "REFUSE" if rec["refused"] else "OK"
                    print(f"[{i}/{len(testset)}] {qid} ({rec['qtype']}) -> {status} ({rec['timings'].get('total', 0):.2f}s)",
                          flush=True)
            except Exception as e:
                rec["error"] = f"{type(e).__name__}: {e}"
                rec["timings"] = {"total": round(time.time() - t0, 2)}
                n_err += 1
                consec_err += 1
                print(f"[{i}/{len(testset)}] {qid} -> LỖI: {rec['error']}", file=sys.stderr, flush=True)

            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fout.flush()
            if args.max_consecutive_errors > 0 and consec_err >= args.max_consecutive_errors:
                llm_name = "retriever" if args.retrieval_only else rag.llm.name
                print(
                    f"[LỖI] Gặp {consec_err} lỗi liên tiếp khi gọi {llm_name} — dừng sớm "
                    "(Ollama đã chạy chưa? Chạy `ollama serve` rồi chạy lại với `--resume`).",
                    file=sys.stderr,
                    flush=True,
                )
                sys.exit(2)
            if sleep_s > 0 and not args.retrieval_only:
                time.sleep(sleep_s)

    print(f"\n[xong] {tag}: thành công {n_ok}, lỗi {n_err} -> {pred_path}", flush=True)


if __name__ == "__main__":
    main()
