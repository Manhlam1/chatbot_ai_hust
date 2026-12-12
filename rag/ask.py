"""Hỏi đáp RAG trên tin tức HUST.

    python rag/ask.py "câu hỏi"                       # hỏi 1 câu
    python rag/ask.py                                 # chế độ hỏi liên tục, nhớ ngữ cảnh (gõ 'exit' để thoát)
    python rag/ask.py "câu hỏi" --provider api        # dùng LLM qua API thay cho Qwen local
    python rag/ask.py "câu hỏi" --debug               # in kèm các đoạn đã lấy, điểm số
    python rag/ask.py "câu hỏi" --category "Thông báo chung" --from 2026-10-01
    python rag/ask.py "câu hỏi" --no-decompose --no-verify   # bỏ các bước gọi thêm LLM (nhanh hơn)

Luồng xử lý: (viết lại câu hỏi nối tiếp) -> (tách câu hỏi nhiều ý) -> tìm kiếm hybrid + rerank
-> LLM viết câu trả lời -> (LLM soát lại với tài liệu) -> gắn link nguồn.
"""
import argparse
import json
import re
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from rag.index import Retriever  # noqa: E402
from rag.llm import get_llm, normalize  # noqa: E402

REFUSAL = "Không tìm thấy thông tin này trong các bài viết đã thu thập."

SYSTEM_PROMPT = """Bạn là trợ lý hỏi đáp tin tức của Đại học Bách khoa Hà Nội (HUST).
Hôm nay là {today} (định dạng YYYY-MM-DD). Dùng ngày này để hiểu các từ như "sắp tới", "vừa rồi", "gần đây", "năm nay".

Quy tắc bắt buộc:
1. CHỈ trả lời dựa trên các đoạn tài liệu được cung cấp bên dưới. Không dùng kiến thức bên ngoài.
2. Nếu các đoạn tài liệu không chứa thông tin để trả lời, trả lời đúng một câu: "{refusal}" Không được bịa, không đoán.
3. Trả lời ngắn gọn (tối đa khoảng 5 câu), bằng tiếng Việt, giữ chính xác tên người, con số, ngày tháng như trong tài liệu.
4. Sau mỗi ý, ghi số thứ tự đoạn tài liệu đã dùng trong ngoặc vuông, ví dụ [1] hoặc [2][3].
5. Không tự viết danh sách link; hệ thống sẽ tự thêm link bài nguồn dựa trên các số [n] bạn ghi.
6. Đoạn có dòng "BẢNG" là bảng số liệu: mỗi dòng bắt đầu bằng "- " là MỘT hàng của bảng, viết dạng "Tên cột: giá trị; ...". Chỉ dùng giá trị ghi trên đúng dòng của đối tượng được hỏi; nếu đối tượng có nhiều dòng thì đọc hết các dòng đó (và cộng lại nếu câu hỏi hỏi tổng). Không suy đoán giá trị không có trong bảng.
7. Đoạn có dòng "Nguồn: tệp đính kèm ..." là nội dung file đính kèm của bài viết đó; vẫn trích dẫn bằng số [n] như các đoạn khác."""

CONDENSE_PROMPT = """Dưới đây là lịch sử hội thoại và một câu hỏi tiếp theo. Hãy viết lại câu hỏi tiếp theo thành MỘT câu hỏi độc lập, đầy đủ chủ ngữ, hiểu được mà không cần đọc lịch sử (thay "ông ấy", "sự kiện đó", "còn ... thì sao" bằng tên cụ thể). Nếu câu hỏi đã độc lập thì chép lại nguyên văn.
Chỉ in câu hỏi đã viết lại, không giải thích.

Lịch sử:
{history}

Câu hỏi tiếp theo: {q}"""

DECOMPOSE_PROMPT = """Câu hỏi dưới đây có thể hỏi nhiều ý khác nhau. Nếu nó hỏi từ 2 ý trở lên mà mỗi ý cần tìm thông tin riêng, hãy tách thành các câu hỏi con (tối đa 3), mỗi câu hỏi con phải đầy đủ chủ ngữ để hiểu được khi đứng một mình (không dùng "ông ấy", "trường này"...). Nếu chỉ hỏi một ý, chép lại nguyên câu hỏi.
Chỉ in các câu hỏi, mỗi câu một dòng, không đánh số, không giải thích.

Câu hỏi: {q}"""

VERIFY_PROMPT = """Bạn là người kiểm tra câu trả lời. Dưới đây là các đoạn tài liệu, câu hỏi và BẢN NHÁP câu trả lời (các số [n] chỉ đoạn tài liệu được trích).

Các đoạn tài liệu:

{context}

Câu hỏi: {q}

BẢN NHÁP:
{draft}
{hint}
Hãy kiểm tra từng ý trong bản nháp: tên người, chức vụ, con số, ngày tháng có được ghi đúng như tài liệu không, và có gán ĐÚNG người, ĐÚNG sự việc không (ví dụ chức vụ của người A không được gán cho người B).
- Nếu mọi ý đều đúng với tài liệu: chỉ trả lời đúng một từ: OK
- Nếu có ý sai hoặc không có trong tài liệu: viết lại TOÀN BỘ câu trả lời đã sửa (bỏ hoặc sửa ý sai, giữ các ý đúng, giữ cách ghi [n] sau mỗi ý). Không giải thích, không viết chữ OK."""


def split_queries(text, question):
    """Đọc kết quả tách câu hỏi của LLM -> danh sách câu hỏi con (luôn có ít nhất 1)."""
    qs = []
    for ln in text.splitlines():
        ln = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", ln).strip()
        if len(ln.split()) >= 3 and ln not in qs:
            qs.append(ln)
    return qs[:3] or [question]


def unsupported_numbers(answer, chunks):
    """Các con số trong câu trả lời mà không thấy trong đoạn tài liệu nào (gợi ý cho bước soát)."""
    def dates(d):  # ngày đăng ghi cả 2 dạng 2026-10-15 và 15/10/2026
        if not d:
            return ""
        y, m, dd = (d.split("-") + ["", ""])[:3]
        return f"{d} {dd}/{m}/{y} {int(dd)}/{int(m)}/{y}" if dd.isdigit() and m.isdigit() else d
    ctx = " ".join(c["text"] + " " + c["title"] + " " + dates(c["date"]) for c in chunks)
    body = re.sub(r"\[\d+\]", " ", answer)  # bỏ số trích dẫn [n]
    nums = {n.rstrip(".,") for n in re.findall(r"\d[\d.,]*", body)}
    return sorted(n for n in nums if n and n not in ctx)


def _cells(line):
    return [x.strip() for x in line.strip().strip("|").split("|")]


def linearize_tables(text):
    """Bảng Markdown -> mỗi hàng 1 dòng "Tên cột: giá trị; ..." (bỏ ô trống). Model nhỏ (Qwen 7B) đọc nhầm
    cột khi bảng Markdown có nhiều ô trống; dạng tên cột - giá trị thì mỗi con số đi kèm tên cột của nó.
    Chỉ dùng khi đưa vào prompt; dữ liệu lưu và giao diện vẫn giữ dạng bảng."""
    out, header = [], None
    for ln in text.split("\n"):
        s = ln.strip()
        if not (s.startswith("|") and s.endswith("|")):
            out.append(ln)
            header = None
            continue
        cells = _cells(s)
        if header is None:
            header = [h or f"Cột {j + 1}" for j, h in enumerate(cells)]
            out.append("BẢNG (cột: " + " | ".join(header) + ")")
        elif all(re.fullmatch(r":?-{2,}:?", x) for x in cells if x):
            continue  # dòng |---|
        else:
            pairs = [f"{h}: {v}" for h, v in zip(header, cells) if v]
            if pairs:
                out.append("- " + "; ".join(pairs))
    return "\n".join(out)


def format_context(chunks):
    blocks = []
    for i, c in enumerate(chunks, 1):
        src = f"\nNguồn: tệp đính kèm \"{c['source_name']}\" của bài viết" if c.get("source_name") else ""
        body = linearize_tables(c["text"]) if c.get("kind") == "table" else c["text"]
        blocks.append(f"[{i}] Tiêu đề: {c['title']}\nNgày đăng: {c['date']}{src}\n{body}")
    return "\n\n---\n\n".join(blocks)


def collect_sources(chunks, indices):
    """Danh sách bài nguồn (mỗi bài 1 lần, theo thứ tự trích dẫn), kèm các file đính kèm đã dùng."""
    sources, by_url = [], {}
    for idx in indices:
        c = chunks[idx - 1]
        s = by_url.get(c["url"])
        if s is None:
            s = {"n": idx, "title": c["title"], "date": c["date"], "url": c["url"], "files": []}
            by_url[c["url"]] = s
            sources.append(s)
        if c.get("source_url") and c["source_url"] not in [f["url"] for f in s["files"]]:
            s["files"].append({"name": c["source_name"], "url": c["source_url"]})
    return sources


def format_sources(sources):
    lines = []
    for s in sources:
        lines.append(f"- {s['title']} ({s['date']}): {s['url']}")
        lines += [f"    tệp đính kèm {f['name']}: {f['url']}" for f in s.get("files", [])]
    return "\n".join(lines)


def is_refusal(answer):
    a = answer.lower()
    return "không tìm thấy" in a or "không có thông tin" in a


def strip_sources(raw):
    """Bỏ phần "Nguồn" nếu model tự viết (hệ thống sẽ tự gắn link chuẩn từ metadata)."""
    return re.split(r"\n\s*\**\s*(Nguồn|Tham khảo|Sources?)\b", raw, flags=re.I)[0].strip()


def looks_multi_part(question):
    """Chỉ gọi LLM tách câu hỏi khi câu hỏi có dấu hiệu nhiều ý (tiết kiệm 1 lần gọi LLM)."""
    q = f" {question.lower()} "
    return " và " in q or ";" in q or " đồng thời " in q or question.count("?") > 1


def public_chunk(i, c):
    """Thông tin 1 đoạn để hiển thị (web / debug)."""
    kind = c.get("kind") or "text"
    return {"n": i, "chunk_id": c["chunk_id"], "article_id": c["article_id"], "title": c["title"],
            "date": c["date"], "url": c["url"], "categories": c.get("categories", []),
            "kind": kind, "source_name": c.get("source_name"), "source_url": c.get("source_url"),
            "snippet": c["text"][:1500 if kind == "table" else 400], "score": round(c["score"], 4),
            "hybrid": round(c["hybrid_score"], 4), "vector": round(c["vec_score"], 4),
            "bm25": round(c["bm25_score"], 3),
            "rerank": round(c["rerank_score"], 3) if "rerank_score" in c else None,
            "recency_boost": round(c.get("recency_boost", 0), 4), "sub_query": c.get("sub_query")}


class RAG:
    def __init__(self, mode=None, k=None, provider=None, decompose=None, verify=None, retriever=None):
        self.retriever = retriever or Retriever(mode)
        self.k = k or config.TOP_K
        self.provider = normalize(provider)
        self.decompose = config.QUERY_DECOMPOSE if decompose is None else decompose
        self.verify = config.VERIFY_ANSWER if verify is None else verify

    @property
    def llm(self):
        return get_llm(self.provider)

    # ---------------------------------------------------------------- các bước dùng LLM
    @staticmethod
    def condense(llm, history, question):
        """Câu hỏi nối tiếp -> câu hỏi độc lập (dựa vào vài lượt hỏi đáp gần nhất)."""
        turns = history[-config.HISTORY_TURNS:]
        h = "\n".join(f"Người dùng: {t['question']}\nTrợ lý: {strip_sources(t.get('answer', ''))[:600]}"
                      for t in turns)
        out = llm.chat([{"role": "user", "content": CONDENSE_PROMPT.format(history=h, q=question)}],
                       temperature=0, max_tokens=200).strip().strip('"')
        out = out.splitlines()[0].strip() if out else ""
        return out if len(out.split()) >= 3 else question

    @staticmethod
    def sub_queries(llm, question, decompose):
        if not (decompose and looks_multi_part(question)):
            return [question]
        out = llm.chat([{"role": "user", "content": DECOMPOSE_PROMPT.format(q=question)}],
                       temperature=0, max_tokens=200)
        return split_queries(out, question)

    @staticmethod
    def check(llm, question, chunks, draft):
        """Bước soát: LLM đối chiếu bản nháp với tài liệu. Trả về (câu trả lời cuối, có sửa không)."""
        bad = unsupported_numbers(draft, chunks)
        hint = (f"\nLưu ý: các con số sau trong bản nháp KHÔNG thấy trong tài liệu: {', '.join(bad)}\n"
                if bad else "")
        out = strip_sources(llm.chat([{"role": "user", "content": VERIFY_PROMPT.format(
            context=format_context(chunks), q=question, draft=draft, hint=hint)}], temperature=0))
        if re.fullmatch(r"\W*OK\W*", out, flags=re.I) or len(out.split()) < 3:
            return draft, False
        if out.upper().startswith("OK"):  # "OK" kèm giải thích -> coi như không sửa
            return draft, False
        # Model nhỏ hay chép lại nguyên bản nháp thay vì ghi OK -> so bỏ khoảng trắng/dấu câu
        if re.sub(r"\W+", "", out) == re.sub(r"\W+", "", draft):
            return draft, False
        return out, True

    # ---------------------------------------------------------------- luồng chính
    def events(self, question, provider=None, filters=None, history=None, k=None,
               decompose=None, verify=None, stream=True):
        """Chạy cả luồng RAG, sinh ra các sự kiện (tên, dữ liệu) để web hiển thị dần:
        status, rewritten, queries, chunks, delta (mẩu chữ khi đang viết), final (kết quả đầy đủ)."""
        t0 = time.time()
        llm = get_llm(provider or self.provider)
        k = k or self.k
        decompose = self.decompose if decompose is None else decompose
        verify = self.verify if verify is None else verify
        timings = {}

        standalone = question
        if history and config.CONDENSE_FOLLOWUP:
            yield "status", "Đang hiểu câu hỏi nối tiếp..."
            standalone = self.condense(llm, history, question)
            if standalone != question:
                yield "rewritten", standalone
        queries = [standalone]
        if decompose and looks_multi_part(standalone):
            yield "status", "Đang tách câu hỏi nhiều ý..."
            queries = self.sub_queries(llm, standalone, decompose)
        if len(queries) > 1:
            yield "queries", queries
        timings["prepare"] = round(time.time() - t0, 2)

        yield "status", "Đang tìm trong các bài viết..."
        t1 = time.time()
        self.retriever.refresh()  # có dữ liệu mới từ lượt cập nhật -> nạp lại
        chunks = self.retriever.search_multi(queries, k, filters)
        timings["retrieve"] = round(time.time() - t1, 2)
        yield "chunks", [public_chunk(i, c) for i, c in enumerate(chunks, 1)]

        t2 = time.time()
        if not chunks:
            draft = REFUSAL
            yield "delta", draft
        else:
            yield "status", f"Đang viết câu trả lời ({llm.name})..."
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT.format(today=date.today().isoformat(), refusal=REFUSAL)},
                {"role": "user", "content": f"Các đoạn tài liệu:\n\n{format_context(chunks)}\n\n"
                                            f"Câu hỏi: {standalone}"},
            ]
            if stream:
                parts = []
                for piece in llm.stream(messages):
                    parts.append(piece)
                    yield "delta", piece
                draft = strip_sources("".join(parts).strip())
            else:
                draft = strip_sources(llm.chat(messages))
        timings["generate"] = round(time.time() - t2, 2)

        body, revised = draft, False
        if verify and chunks and not is_refusal(draft):
            yield "status", "Đang soát lại câu trả lời..."
            t3 = time.time()
            body, revised = self.check(llm, standalone, chunks, draft)
            timings["verify"] = round(time.time() - t3, 2)

        cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", body) if 1 <= int(n) <= len(chunks)})
        refused = is_refusal(body)
        # Nếu model quên ghi [n] thì liệt kê các bài đã đưa vào ngữ cảnh
        sources = [] if refused else collect_sources(chunks, cited or range(1, len(chunks) + 1))
        text = body
        if sources:
            text += "\n\nNguồn:\n" + format_sources(sources)
        timings["total"] = round(time.time() - t0, 2)
        yield "final", {"question": question, "standalone": standalone, "answer": text, "answer_body": body,
                        "refused": refused, "sources": sources, "chunks": chunks, "cited": cited,
                        "cited_markers": bool(cited), "queries": queries, "draft": draft, "revised": revised,
                        "llm": llm.name, "timings": timings}

    def answer(self, question, **kw):
        """Chạy cả luồng, trả về kết quả cuối (không streaming)."""
        kw.setdefault("stream", False)
        for ev, data in self.events(question, **kw):
            if ev == "final":
                return data
        raise RuntimeError("không có kết quả")


def print_debug(res):
    print("\n--- DEBUG ---")
    if res["standalone"] != res["question"]:
        print(f"Câu hỏi viết lại: {res['standalone']}")
    if len(res["queries"]) > 1:
        print("Câu hỏi con: " + " | ".join(res["queries"]))
    for i, c in enumerate(res["chunks"], 1):
        rr = f", rerank {c['rerank_score']:.2f}" if "rerank_score" in c else ""
        rb = f", +mới {c['recency_boost']:.3f}" if c.get("recency_boost") else ""
        src = f" [{c.get('kind')}" + (f": {c['source_name']}" if c.get("source_name") else "") + "]"
        print(f"[{i}] score={c['score']:.3f} (hybrid {c['hybrid_score']:.3f}{rr}, vec {c['vec_score']:.3f}, "
              f"bm25 {c['bm25_score']:.2f}{rb}) {c['date']} {c['chunk_id']}{src}\n    {c['title']}\n    {c['url']}\n"
              f"    {c['text'][:200].replace(chr(10), ' ')}...")
    if res["revised"]:
        print(f"\nBản nháp trước khi soát:\n{res['draft']}")
    print(f"Thời gian: {res['timings']}")
    print("-------------\n")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdin.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Hỏi đáp tin tức HUST (RAG)")
    ap.add_argument("question", nargs="?", help="câu hỏi; bỏ trống để vào chế độ hỏi liên tục")
    ap.add_argument("--provider", choices=["ollama", "api", "openai"], help="ghi đè LLM_PROVIDER")
    ap.add_argument("--debug", action="store_true", help="in các chunk đã lấy và điểm số")
    ap.add_argument("--mode", choices=["vector", "bm25", "hybrid"], help="ghi đè RETRIEVAL_MODE")
    ap.add_argument("--k", type=int, help="số chunk lấy (mặc định TOP_K)")
    ap.add_argument("--category", help="chỉ tìm trong 1 chuyên mục")
    ap.add_argument("--from", dest="date_from", help="chỉ tìm bài từ ngày YYYY-MM-DD")
    ap.add_argument("--to", dest="date_to", help="chỉ tìm bài đến ngày YYYY-MM-DD")
    ap.add_argument("--no-decompose", action="store_true", help="tắt bước tách câu hỏi nhiều ý")
    ap.add_argument("--no-verify", action="store_true", help="tắt bước soát câu trả lời (nhanh hơn)")
    args = ap.parse_args()

    rag = RAG(args.mode, args.k, provider=args.provider, decompose=False if args.no_decompose else None,
              verify=False if args.no_verify else None)
    filters = {k: v for k, v in (("category", args.category), ("date_from", args.date_from),
                                 ("date_to", args.date_to)) if v} or None
    last = ""
    if config.STATUS_PATH.exists():
        try:
            st = json.loads(config.STATUS_PATH.read_text(encoding="utf-8-sig"))
            last = f" | cập nhật lần cuối: {st.get('finished_at', '?').replace('T', ' ')} ({st.get('status')})"
        except ValueError:
            pass
    r = rag.retriever
    print(f"[LLM: {rag.llm.name} | tìm kiếm: {r.describe()} | k={rag.k} | "
          f"tách câu hỏi: {'bật' if rag.decompose else 'tắt'} | soát câu trả lời: {'bật' if rag.verify else 'tắt'} | "
          f"{r.n_articles()} bài, {r.n_chunks} đoạn{last}]")

    history = []

    def run(q):
        res = None
        for ev, data in rag.events(q, filters=filters, history=history, stream=not args.debug):
            if ev == "delta":
                print(data, end="", flush=True)
            elif ev == "rewritten":
                print(f"(hiểu là: {data})\n", end="", flush=True)
            elif ev == "final":
                res = data
        if args.debug:
            print_debug(res)
            print(res["answer"])
        else:  # phần chữ đã in dần; in thêm danh sách nguồn
            print("\n\nNguồn:\n" + format_sources(res["sources"]) if res["sources"] else "")
        history.append({"question": res["standalone"], "answer": res["answer_body"]})

    if args.question:
        run(args.question)
        return
    print("Chế độ hỏi liên tục (nhớ ngữ cảnh vài câu gần nhất). Gõ 'exit' để thoát, 'new' để bắt đầu chủ đề mới.")
    while True:
        try:
            q = input("\nBạn hỏi: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in ("exit", "quit", "thoat", "thoát"):
            break
        if q.lower() in ("new", "mới", "moi"):
            history.clear()
            print("(đã xoá ngữ cảnh)")
            continue
        if q:
            print("Bot: ", end="")
            try:
                run(q)
            except RuntimeError as e:
                print(f"\n[lỗi] {e}")


if __name__ == "__main__":
    main()
