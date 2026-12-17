"""Sinh bộ câu hỏi kiểm thử (testset) tự động từ cơ sở dữ liệu SQLite (data/hust.db).

Gồm 3 nhóm:
- Câu hỏi đơn phân tầng (text / table / attachment)
- Câu hỏi nhiều ý ghép từ 2 bài viết (multi)
- Câu hỏi không trả lời được (unanswerable): gồm 2 kiểu là "near_miss" (hỏi đúng chủ đề một bài
  thật nhưng hỏi chi tiết bài không có, kiểm soát tỉ lệ bằng --neg-near-ratio) và "out_of_scope"
  (ngoài phạm vi tin tức công khai).

Ví dụ:
    python eval/gen_testset.py --n 100 --n-multi 10 --n-neg 20 --seed 42
    python eval/gen_testset.py --n 100 --n-neg 20 --neg-near-ratio 0.75 --resume

Đầu ra:
- eval/data/testset.jsonl      : danh sách câu hỏi, đáp án chuẩn, loại câu hỏi, bài/đoạn nguồn
- eval/data/testset_meta.json  : thông tin snapshot DB, seed, model sinh bộ test
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eval.judge_llm import get_judge  # noqa: E402
from rag import store  # noqa: E402
from rag.ask import REFUSAL, linearize_tables  # noqa: E402

VALID_SINGLE_QTYPES = ("factoid", "number", "table", "attachment")

SINGLE_PROMPT = """Bạn đang tạo bộ dữ liệu kiểm thử cho chatbot hỏi đáp tin tức Đại học Bách khoa Hà Nội (HUST).
Dựa DUY NHẤT vào đoạn tài liệu dưới đây, hãy tạo MỘT cặp câu hỏi và đáp án chuẩn bằng tiếng Việt.

Thông tin đoạn tài liệu:
- Tiêu đề bài viết: {title}
- Ngày đăng: {date}
- Loại đoạn: {kind_label}
{att_line}
Nội dung đoạn:
\"\"\"
{text}
\"\"\"

Yêu cầu bắt buộc:
1. Câu hỏi phải ĐỘC LẬP, nêu rõ tên sự kiện / chương trình / cá nhân / đơn vị / thời gian cụ thể để người hỏi không cần đọc bài gốc vẫn hiểu đang hỏi về điều gì.
2. TUYỆT ĐỐI KHÔNG dùng các cụm từ mơ hồ như "bài viết này", "đoạn văn trên", "gần đây", "hiện nay", "năm nay", "sắp tới", "vừa qua", "trường này".
3. Đáp án chuẩn ngắn gọn (1-3 câu), CHỈ dùng thông tin có trong đoạn, giữ nguyên chính xác tên riêng, con số, ngày tháng.
4. Gán trường `qtype` theo đúng gợi ý: {qtype_hint}
   - "table": nếu câu hỏi yêu cầu tra số liệu/hàng-cột trong bảng.
   - "attachment": nếu câu hỏi lấy thông tin từ tệp đính kèm.
   - "number": nếu trọng tâm đáp án là con số, mốc thời gian, tỉ lệ, chỉ tiêu, học phí.
   - "factoid": câu hỏi sự kiện/nhân vật/nội dung thông thường.

Trả về DUY NHẤT JSON theo mẫu:
{{"question": "...", "answer": "...", "qtype": "..."}}"""

MULTI_PROMPT = """Bạn đang tạo câu hỏi kiểm thử NHIỀU Ý cho chatbot hỏi đáp tin tức Đại học Bách khoa Hà Nội (HUST).
Dựa vào HAI đoạn tài liệu từ hai bài viết khác nhau dưới đây, hãy tạo MỘT câu hỏi kết hợp hai ý (dạng "... và ...?") sao cho để trả lời đầy đủ cần dùng CẢ HAI đoạn.

Đoạn A — Tiêu đề: {title_a} (Ngày đăng: {date_a})
\"\"\"
{text_a}
\"\"\"

Đoạn B — Tiêu đề: {title_b} (Ngày đăng: {date_b})
\"\"\"
{text_b}
\"\"\"

Yêu cầu bắt buộc:
1. Câu hỏi độc lập, rõ ràng tên sự kiện/nhân vật/đơn vị của cả hai ý; KHÔNG dùng "bài viết này", "gần đây", "năm nay".
2. Đáp án chuẩn ngắn gọn (2-4 câu), trả lời đủ cả hai ý, giữ nguyên tên riêng, con số, ngày tháng từ hai đoạn.

Trả về DUY NHẤT JSON theo mẫu:
{{"question": "...", "answer": "..."}}"""

NEAR_NEG_PROMPT = """Bạn đang tạo câu hỏi kiểm thử thuộc nhóm KHÔNG THỂ TRẢ LỜI kiểu "gần đúng" (near-miss) cho chatbot RAG tin tức Đại học Bách khoa Hà Nội (HUST).
Mục tiêu là kiểm tra xem chatbot có bịa chi tiết khi tìm thấy ĐÚNG bài viết về sự kiện nhưng bài đó không nêu chi tiết được hỏi hay không.

Bài viết thật trong kho dữ liệu:
- Tiêu đề: {title}
- Ngày đăng: {date}
Nội dung bài:
\"\"\"
{text}
\"\"\"

Hãy tạo MỘT câu hỏi tiếng Việt tự nhiên như sinh viên/độc giả hỏi thật, đáp ứng TẤT CẢ yêu cầu sau:
1. Hỏi về ĐÚNG sự kiện / chương trình / đối tượng trong bài viết trên, nêu rõ tên sự kiện/đối tượng để câu hỏi hoàn toàn độc lập.
2. Hỏi MỘT chi tiết cụ thể (ví dụ: số lượng cụ thể, tên người/đơn vị, ngày giờ chi tiết, địa điểm/phòng tổ chức, kinh phí, tỉ lệ, tên giải thưởng...) mà bài viết trên KHÔNG HỀ nhắc tới, và rất khó xuất hiện ở bài tin công khai khác.
3. TUYỆT ĐỐI KHÔNG hỏi thông tin cá nhân/bí mật nhạy cảm (như lương cá nhân, số dư tài khoản, mã PIN, mật khẩu, kết quả khám sức khoẻ).
4. KHÔNG dùng các cụm từ mơ hồ như "bài viết này", "gần đây", "năm nay", "sắp tới", "hiện nay", "vừa qua".
5. Khác hẳn với các câu hỏi đã tạo trước đó:
{previous_questions}

Trả về DUY NHẤT JSON theo mẫu:
{{"question": "...", "missing_detail": "chi tiết cụ thể được hỏi mà bài viết không nhắc tới"}}"""

NEG_PROMPT = """Bạn đang tạo câu hỏi kiểm thử thuộc nhóm KHÔNG THỂ TRẢ LỜI (unanswerable) cho chatbot hỏi đáp tin tức Đại học Bách khoa Hà Nội (HUST).
Chatbot chỉ biết tin tức công khai đăng trên hust.edu.vn trong kho dữ liệu hiện có.

Dưới đây là một số tiêu đề bài viết thật có trong kho dữ liệu để bạn biết phạm vi chủ đề:
{sample_titles}

Hãy tạo MỘT câu hỏi tiếng Việt nghe hợp lý, liên quan tới Đại học Bách khoa Hà Nội, NHƯNG chắc chắn KHÔNG có đáp án trong các bài tin tức trên. Chọn một trong các kiểu sau:
- Hỏi về thông tin cá nhân/nội bộ không công khai (ví dụ: mức lương chi tiết của một cá nhân, mật khẩu hệ thống, kết quả học tập riêng).
- Hỏi về một sự kiện / giải thưởng / chính sách giả định hoặc mốc thời gian xa không tồn tại (ví dụ: kế hoạch tuyển sinh năm 2035, quyết định mở cơ sở tại một tỉnh không có thật).
- Hỏi chi tiết cụ thể về một chủ đề không hề nằm trong tin tức trường (ví dụ: thực đơn cụ thể từng ngày của căng tin B5 tuần trước, giá vé xe buýt tuyến giả định).

Yêu cầu:
1. Câu hỏi rõ ràng, tự nhiên, KHÔNG dùng từ "gần đây", "năm nay", "sắp tới".
2. Khác hẳn với các câu hỏi đã tạo trước đó:
{previous_questions}

Trả về DUY NHẤT JSON theo mẫu:
{{"question": "...", "reason": "vì sao câu hỏi này không có trong dữ liệu"}}"""


def _word_count(text):
    return len((text or "").split())


def _load_chunks(db_path=None, min_words=60):
    """Đọc toàn bộ chunk đủ dài kèm metadata bài viết từ SQLite."""
    sql = """
        SELECT c.chunk_id, c.article_id, c.chunk_index, c.text,
               COALESCE(c.kind, 'text') AS kind, c.source_name, c.source_url,
               a.title, a.date, a.url
        FROM chunks c
        JOIN articles a ON a.id = c.article_id
        ORDER BY c.id
    """
    rows = []
    with store.reader(db_path) as conn:
        db_stats = store.stats(conn)
        for r in conn.execute(sql):
            d = dict(r)
            if _word_count(d["text"]) >= min_words:
                rows.append(d)
    return rows, db_stats


def _load_articles(db_path=None, min_chars=800):
    """Đọc các bài viết đủ dài từ bảng articles để sinh câu unanswerable kiểu near-miss."""
    sql = """
        SELECT id, title, date, url, text
        FROM articles
        WHERE length(text) >= ?
        ORDER BY id
    """
    with store.reader(db_path) as conn:
        return [dict(r) for r in conn.execute(sql, (int(min_chars),))]


def _stratified_sample(chunks, n, rng):
    """Lấy mẫu phân tầng: ~60% text, ~20% table, ~20% attachment (bù từ nhóm khác nếu thiếu)."""
    att_pool = [c for c in chunks if (c.get("source_name") or "").strip() or c.get("kind") == "attachment"]
    att_ids = {c["chunk_id"] for c in att_pool}
    table_pool = [c for c in chunks if c["chunk_id"] not in att_ids and c.get("kind") == "table"]
    text_pool = [c for c in chunks if c["chunk_id"] not in att_ids and c.get("kind") == "text"]

    rng.shuffle(att_pool)
    rng.shuffle(table_pool)
    rng.shuffle(text_pool)

    n_table = round(n * 0.2)
    n_att = round(n * 0.2)
    n_text = max(0, n - n_table - n_att)

    picked = []
    used_articles = set()

    def take(pool, target, prefer_unique_article=True):
        got = []
        # Ưu tiên mỗi bài viết tối đa 1 chunk để tăng độ đa dạng
        if prefer_unique_article:
            for c in pool:
                if len(got) >= target:
                    break
                if c["article_id"] not in used_articles:
                    got.append(c)
                    used_articles.add(c["article_id"])
        # Nếu vẫn chưa đủ thì lấy thêm kể cả trùng bài
        picked_cids = {c["chunk_id"] for c in got}
        for c in pool:
            if len(got) >= target:
                break
            if c["chunk_id"] not in picked_cids:
                got.append(c)
                picked_cids.add(c["chunk_id"])
        return got

    p_att = [(c, "attachment") for c in take(att_pool, n_att)]
    p_table = [(c, "table") for c in take(table_pool, n_table)]
    p_text = [(c, "text") for c in take(text_pool, n_text)]
    picked = p_text + p_table + p_att

    # Bù nếu tổng chưa đạt n
    if len(picked) < n:
        picked_cids = {c["chunk_id"] for c, _ in picked}
        leftovers = []
        for pool, stratum in ((text_pool, "text"), (table_pool, "table"), (att_pool, "attachment")):
            leftovers.extend((c, stratum) for c in pool if c["chunk_id"] not in picked_cids)
        rng.shuffle(leftovers)
        picked.extend(leftovers[: n - len(picked)])

    rng.shuffle(picked)
    return picked[:n]


def _pick_multi_pairs(chunks, n_multi, rng):
    """Chọn n_multi cặp chunk từ 2 bài viết khác nhau."""
    # Ưu tiên đoạn văn bản/bảng rõ ràng, mỗi bài lấy đại diện 1 đoạn
    by_article = {}
    shuffled = list(chunks)
    rng.shuffle(shuffled)
    for c in shuffled:
        if c["article_id"] not in by_article:
            by_article[c["article_id"]] = c
    pool = list(by_article.values())
    rng.shuffle(pool)
    pairs = []
    for i in range(0, len(pool) - 1, 2):
        if len(pairs) >= n_multi:
            break
        pairs.append((pool[i], pool[i + 1]))
    return pairs


def _format_chunk_for_prompt(c, max_chars=2800):
    body = linearize_tables(c["text"]) if c.get("kind") == "table" else c["text"]
    return body[:max_chars]


def _load_existing(path):
    items = {}
    if path.exists():
        for ln in path.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if not ln:
                continue
            obj = json.loads(ln)
            items[obj["id"]] = obj
    return items


def _append_jsonl(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Sinh bộ test đánh giá chatbot RAG từ hust.db")
    ap.add_argument("--n", type=int, default=100, help="số câu hỏi đơn (phân tầng text/table/attachment)")
    ap.add_argument("--n-multi", type=int, default=10, help="số câu hỏi nhiều ý (2 bài nguồn)")
    ap.add_argument("--n-neg", type=int, default=20, help="số câu hỏi không trả lời được")
    ap.add_argument("--neg-near-ratio", type=float, default=0.75,
                    help="tỉ lệ câu unanswerable kiểu gần đúng (near_miss) trên tổng --n-neg (mặc định 0.75)")
    ap.add_argument("--min-words", type=int, default=60, help="bỏ qua chunk ngắn hơn số từ này")
    ap.add_argument("--seed", type=int, default=42, help="seed ngẫu nhiên để tái lập bộ test")
    ap.add_argument("--db", help="đường dẫn file SQLite (mặc định dùng DB_PATH trong config)")
    ap.add_argument("--out", default=str(ROOT / "eval" / "data" / "testset.jsonl"), help="file đầu ra JSONL")
    ap.add_argument("--sleep", type=float, default=None, help="giây nghỉ giữa các lần gọi API (ghi đè EVAL_SLEEP)")
    ap.add_argument("--resume", action="store_true", help="tiếp tục sinh các ID chưa có trong file đầu ra")
    args = ap.parse_args()

    out_path = Path(args.out)
    existing = _load_existing(out_path) if args.resume else {}
    if not args.resume and out_path.exists():
        out_path.unlink()

    chunks, db_stats = _load_chunks(args.db, min_words=args.min_words)
    if not chunks:
        raise RuntimeError("Không có đoạn văn nào đủ độ dài trong DB. Hãy chạy `python update.py` trước.")

    rng = random.Random(args.seed)
    single_plan = _stratified_sample(chunks, args.n, rng)
    multi_plan = _pick_multi_pairs(chunks, args.n_multi, rng)
    sample_titles = list(dict.fromkeys(c["title"] for c in chunks if c.get("title")))
    rng.shuffle(sample_titles)

    judge = get_judge(sleep=args.sleep)
    print(f"[gen_testset] DB: {db_stats['articles']} bài, {db_stats['chunks']} đoạn | "
          f"kế hoạch: {len(single_plan)} đơn + {len(multi_plan)} nhiều ý + {args.n_neg} không trả lời được | "
          f"model: {judge.name}")

    all_records = dict(existing)

    # 1. Câu hỏi đơn (factoid / number / table / attachment)
    for idx, (c, stratum) in enumerate(single_plan, 1):
        qid = f"q_{idx:03d}"
        if qid in existing:
            continue
        att_line = f"- Tệp đính kèm: {c['source_name']}\n" if c.get("source_name") else ""
        if stratum == "table":
            qtype_hint = 'ưu tiên "table" (hoặc "number" nếu chỉ hỏi 1 con số đơn lẻ)'
            kind_label = "Bảng số liệu"
        elif stratum == "attachment":
            qtype_hint = '"attachment"'
            kind_label = "Nội dung tệp đính kèm"
        else:
            qtype_hint = '"factoid" hoặc "number" (nếu trọng tâm đáp án là con số/mốc thời gian)'
            kind_label = "Văn bản bài viết"

        prompt = SINGLE_PROMPT.format(
            title=c["title"] or "(không tiêu đề)",
            date=c["date"] or "không rõ",
            kind_label=kind_label,
            att_line=att_line,
            text=_format_chunk_for_prompt(c),
            qtype_hint=qtype_hint,
        )
        try:
            obj = judge.chat_json(prompt, temperature=0.3, max_tokens=500)
            question = str(obj.get("question", "")).strip()
            answer = str(obj.get("answer", "")).strip()
            qtype = str(obj.get("qtype", "")).strip().lower()
            if qtype not in VALID_SINGLE_QTYPES:
                qtype = "table" if stratum == "table" else ("attachment" if stratum == "attachment" else "factoid")
            if not question or not answer:
                raise ValueError("Thiếu trường question hoặc answer")
            rec = {
                "id": qid,
                "question": question,
                "gold_answer": answer,
                "qtype": qtype,
                "gold_article_ids": [c["article_id"]],
                "gold_chunk_ids": [c["chunk_id"]],
                "source_title": c["title"],
                "source_url": c["url"],
                "needs_review": False,
            }
            _append_jsonl(out_path, rec)
            all_records[qid] = rec
            print(f"[{qid}] ({qtype}) {question[:90]}")
        except Exception as e:
            print(f"[{qid}] LỖI: {e}", file=sys.stderr)

    # 2. Câu hỏi nhiều ý (multi)
    for idx, (ca, cb) in enumerate(multi_plan, 1):
        qid = f"m_{idx:03d}"
        if qid in existing:
            continue
        prompt = MULTI_PROMPT.format(
            title_a=ca["title"] or "(không tiêu đề)",
            date_a=ca["date"] or "không rõ",
            text_a=_format_chunk_for_prompt(ca, max_chars=2000),
            title_b=cb["title"] or "(không tiêu đề)",
            date_b=cb["date"] or "không rõ",
            text_b=_format_chunk_for_prompt(cb, max_chars=2000),
        )
        try:
            obj = judge.chat_json(prompt, temperature=0.3, max_tokens=600)
            question = str(obj.get("question", "")).strip()
            answer = str(obj.get("answer", "")).strip()
            if not question or not answer:
                raise ValueError("Thiếu trường question hoặc answer")
            rec = {
                "id": qid,
                "question": question,
                "gold_answer": answer,
                "qtype": "multi",
                "gold_article_ids": [ca["article_id"], cb["article_id"]],
                "gold_chunk_ids": [ca["chunk_id"], cb["chunk_id"]],
                "source_title": f"{ca['title']} | {cb['title']}",
                "source_url": f"{ca['url']} | {cb['url']}",
                "needs_review": True,
            }
            _append_jsonl(out_path, rec)
            all_records[qid] = rec
            print(f"[{qid}] (multi) {question[:90]}")
        except Exception as e:
            print(f"[{qid}] LỖI: {e}", file=sys.stderr)

    # 3. Câu hỏi không trả lời được (unanswerable): near_miss + out_of_scope
    prev_neg = [r["question"] for r in all_records.values() if r.get("qtype") == "unanswerable"]
    titles_snippet = "\n".join(f"- {t}" for t in sample_titles[:25])
    n_near = max(0, min(args.n_neg, round(args.n_neg * args.neg_near_ratio)))

    articles = _load_articles(args.db, min_chars=800) if n_near > 0 else []
    rng_neg = random.Random(args.seed + 7)
    rng_neg.shuffle(articles)
    used_gold_articles = {
        aid
        for r in all_records.values()
        if r.get("qtype") != "unanswerable"
        for aid in (r.get("gold_article_ids") or [])
    }
    near_articles = [a for a in articles if a["id"] not in used_gold_articles] + [
        a for a in articles if a["id"] in used_gold_articles
    ]

    for idx in range(1, args.n_neg + 1):
        qid = f"u_{idx:03d}"
        if qid in existing:
            continue
        prev_txt = "\n".join(f"- {q}" for q in prev_neg[-20:]) or "(chưa có)"
        use_near = idx <= n_near and (idx - 1) < len(near_articles)
        try:
            if use_near:
                art = near_articles[idx - 1]
                prompt = NEAR_NEG_PROMPT.format(
                    title=art["title"] or "(không tiêu đề)",
                    date=art["date"] or "không rõ",
                    text=(art["text"] or "")[:5000],
                    previous_questions=prev_txt,
                )
                obj = judge.chat_json(prompt, temperature=0.7, max_tokens=500)
                question = str(obj.get("question", "")).strip()
                missing_detail = str(obj.get("missing_detail", "")).strip()
                if not question:
                    raise ValueError("Thiếu trường question")
                rec = {
                    "id": qid,
                    "question": question,
                    "gold_answer": REFUSAL,
                    "qtype": "unanswerable",
                    "neg_style": "near_miss",
                    "missing_detail": missing_detail,
                    "base_article_id": art["id"],
                    "gold_article_ids": [],
                    "gold_chunk_ids": [],
                    "source_title": art["title"] or "",
                    "source_url": art["url"] or "",
                    "needs_review": True,
                }
            else:
                prompt = NEG_PROMPT.format(sample_titles=titles_snippet, previous_questions=prev_txt)
                obj = judge.chat_json(prompt, temperature=0.7, max_tokens=500)
                question = str(obj.get("question", "")).strip()
                if not question:
                    raise ValueError("Thiếu trường question")
                rec = {
                    "id": qid,
                    "question": question,
                    "gold_answer": REFUSAL,
                    "qtype": "unanswerable",
                    "neg_style": "out_of_scope",
                    "gold_article_ids": [],
                    "gold_chunk_ids": [],
                    "source_title": "",
                    "source_url": "",
                    "needs_review": True,
                }
            _append_jsonl(out_path, rec)
            all_records[qid] = rec
            prev_neg.append(question)
            print(f"[{qid}] (unanswerable/{rec['neg_style']}) {question[:90]}")
        except Exception as e:
            print(f"[{qid}] LỖI: {e}", file=sys.stderr)

    # Ghi metadata gắn testset với snapshot DB hiện tại
    by_qtype = {}
    for r in all_records.values():
        by_qtype[r["qtype"]] = by_qtype.get(r["qtype"], 0) + 1
    meta = {
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": args.seed,
        "judge_model": judge.model,
        "db_stats": db_stats,
        "total_items": len(all_records),
        "by_qtype": by_qtype,
        "testset_path": str(out_path),
    }
    meta_path = out_path.with_name(out_path.stem + "_meta.json")
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[xong] Đã lưu {len(all_records)} câu hỏi vào {out_path} và metadata vào {meta_path}")


if __name__ == "__main__":
    main()
