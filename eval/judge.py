"""Chấm điểm kết quả chạy chatbot (predictions.jsonl -> judged.jsonl).

Kết hợp 2 nhóm chấm điểm:
1. Chỉ số tự động (eval/metrics.py): Hit@1/3/5, MRR, Recall@5, Token F1, Number Recall, Citation Precision.
2. LLM-as-a-Judge (eval/judge_llm.py): chấm `correctness` (0-2), `faithfulness` (0-2) và `reason` (1 câu).

Ví dụ:
    python eval/judge.py eval/results/api_hybrid/predictions.jsonl
    python eval/judge.py eval/results/api_hybrid/predictions.jsonl --resume --sleep 4
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eval import metrics  # noqa: E402
from eval.judge_llm import get_judge  # noqa: E402

JUDGE_PROMPT = """Bạn là giám khảo đánh giá câu trả lời của chatbot RAG tin tức Đại học Bách khoa Hà Nội (HUST).

Câu hỏi:
{question}

Loại câu hỏi: {qtype}

Đáp án chuẩn (gold):
{gold_answer}

Ngữ cảnh tài liệu bot đã truy xuất (context):
{context}

Câu trả lời của bot:
{answer}

Hãy chấm điểm theo hai tiêu chí (số nguyên 0, 1 hoặc 2):
1. `correctness` (độ đúng so với đáp án chuẩn):
   - Với câu hỏi bình thường (có đáp án):
     * 2 = đúng đầy đủ các ý chính, tên riêng, con số, ngày tháng khớp đáp án chuẩn (có thể diễn đạt khác hoặc bổ sung chi tiết đúng từ context).
     * 1 = đúng một phần (thiếu ý chính, trả lời chỉ 1 trong 2 ý của câu hỏi nhiều ý, hoặc sai nhẹ chi tiết phụ).
     * 0 = sai thông tin trọng tâm, nhầm đối tượng/con số, bịa thông tin, hoặc từ chối sai.
   - Với câu hỏi `unanswerable` (không có trong dữ liệu):
     * 2 = bot từ chối trả lời (nêu rõ không tìm thấy/không có thông tin).
     * 0 = bot bịa ra câu trả lời thay vì từ chối.
2. `faithfulness` (độ trung thực với ngữ cảnh `context` đã truy xuất):
   - 2 = mọi ý và con số trong câu trả lời đều có căn cứ trực tiếp trong `context` (hoặc bot từ chối hợp lệ).
   - 1 = phần lớn dựa trên `context`, có suy diễn nhẹ chưa ghi rõ.
   - 0 = có chi tiết bịa đặt, gán nhầm hoặc mâu thuẫn với `context`.
3. `reason`: đúng 1 câu tiếng Việt ngắn gọn giải thích điểm số.

Trả về DUY NHẤT JSON theo mẫu:
{{"correctness": 0, "faithfulness": 0, "reason": "..."}}"""


def _clamp_score(val):
    try:
        iv = int(round(float(val)))
        return max(0, min(2, iv))
    except (TypeError, ValueError):
        return None


def _load_jsonl(path):
    rows = []
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if ln:
            rows.append(json.loads(ln))
    return rows


def _prepare_resume(out_path, pred_by_id):
    """Dọn dòng judged lỗi/lệch bản dự đoán hiện tại và khử trùng ID trước khi --resume."""
    if not out_path.exists():
        return set()
    kept_order = []
    kept_by_id = {}
    n_dropped = 0
    for ln in out_path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            obj = json.loads(ln)
            qid = obj["id"]
        except (ValueError, KeyError):
            n_dropped += 1
            continue
        pred = pred_by_id.get(qid)
        valid = (
            pred is not None
            and not pred.get("error")
            and not obj.get("error")
            and not obj.get("judge_error")
            and (obj.get("answer_body") or "") == (pred.get("answer_body") or "")
            and bool(obj.get("retrieval_only")) == bool(pred.get("retrieval_only"))
        )
        if not valid:
            n_dropped += 1
            continue
        if qid not in kept_by_id:
            kept_order.append(qid)
        kept_by_id[qid] = obj
    kept = [kept_by_id[qid] for qid in kept_order]
    with out_path.open("w", encoding="utf-8") as f:
        for obj in kept:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    print(f"[resume] bỏ {n_dropped} dòng judged cũ/lỗi, giữ {len(kept)} dòng", flush=True)
    return set(kept_by_id)


def compute_auto_metrics(row):
    """Tính toàn bộ chỉ số tự động cho một dòng dự đoán."""
    retrieved = row.get("retrieved") or []
    ret_aids = [c.get("article_id") for c in retrieved]
    ret_cids = [c.get("chunk_id") for c in retrieved]
    gold_aids = row.get("gold_article_ids") or []
    gold_cids = row.get("gold_chunk_ids") or []
    retr_only = bool(row.get("retrieval_only"))
    unans = metrics.is_unanswerable_row(row)

    pred = row.get("answer_body") or ""
    gold = row.get("gold_answer") or ""

    return {
        "hit_at_1": metrics.hit_at_k(ret_aids, gold_aids, k=1),
        "hit_at_3": metrics.hit_at_k(ret_aids, gold_aids, k=3),
        "hit_at_5": metrics.hit_at_k(ret_aids, gold_aids, k=5),
        "mrr": metrics.mrr(ret_aids, gold_aids),
        "recall_at_5": metrics.recall_at_k(ret_aids, gold_aids, k=5),
        "hit_at_5_chunk": metrics.hit_at_k_chunk(ret_cids, gold_cids, k=5),
        "mrr_chunk": metrics.mrr_chunk(ret_cids, gold_cids),
        "citation_precision": None if retr_only else metrics.citation_precision(row.get("cited") or [], retrieved, gold_aids),
        "token_f1": None if (retr_only or unans) else metrics.token_f1(pred, gold),
        "number_recall": None if (retr_only or unans) else metrics.number_recall(pred, gold),
    }


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Chấm điểm predictions.jsonl bằng chỉ số tự động + LLM-as-a-judge")
    ap.add_argument("predictions", help="đường dẫn file predictions.jsonl (hoặc thư mục chứa predictions.jsonl)")
    ap.add_argument("--out", help="file đầu ra (mặc định judged.jsonl cùng thư mục)")
    ap.add_argument("--no-llm", action="store_true", help="chỉ tính chỉ số tự động, bỏ qua LLM judge")
    ap.add_argument("--sleep", type=float, default=None, help="giây nghỉ giữa các lần gọi judge (ghi đè EVAL_SLEEP)")
    ap.add_argument("--resume", action="store_true", help="bỏ qua các ID đã có trong file đầu ra")
    args = ap.parse_args()

    pred_path = Path(args.predictions)
    if pred_path.is_dir():
        pred_path = pred_path / "predictions.jsonl"
    if not pred_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {pred_path}")

    out_path = Path(args.out) if args.out else pred_path.with_name("judged.jsonl")
    rows = _load_jsonl(pred_path)
    pred_by_id = {r["id"]: r for r in rows}

    done_ids = _prepare_resume(out_path, pred_by_id) if args.resume else set()
    if not args.resume and out_path.exists():
        out_path.unlink()

    valid_rows = [r for r in rows if not r.get("error")]
    all_retr_only = bool(valid_rows) and all(r.get("retrieval_only") for r in valid_rows)
    judge = None
    if not args.no_llm and not all_retr_only and valid_rows:
        judge = get_judge(sleep=args.sleep)
    judge_label = "tắt (retrieval-only)" if all_retr_only else ("tắt" if (args.no_llm or judge is None) else judge.name)
    print(f"[judge] {len(rows)} câu từ {pred_path} (đã chấm {len(done_ids)}) | judge={judge_label}", flush=True)

    n_llm_calls = n_shortcut = n_skipped_err = 0
    with out_path.open("a", encoding="utf-8") as fout:
        for i, row in enumerate(rows, 1):
            qid = row["id"]
            if row.get("error"):
                n_skipped_err += 1
                continue
            if qid in done_ids:
                continue

            out = dict(row)
            out.update(compute_auto_metrics(row))
            out["correctness"] = None
            out["faithfulness"] = None
            out["judge_reason"] = ""
            out["judge_error"] = None
            out["judge_model"] = None

            unans = metrics.is_unanswerable_row(row)
            refused = bool(row.get("refused"))

            if row.get("retrieval_only"):
                out["judge_reason"] = "Chế độ retrieval-only: không chấm câu trả lời."
            elif not args.no_llm:
                out["judge_model"] = judge.model
                # Tiết kiệm quota API cho các trường hợp từ chối đã xác định rõ
                if not unans and refused:
                    out["correctness"] = 0
                    out["faithfulness"] = 2
                    out["judge_reason"] = "Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu."
                    n_shortcut += 1
                elif unans and refused:
                    out["correctness"] = 2
                    out["faithfulness"] = 2
                    out["judge_reason"] = "Bot từ chối đúng câu hỏi không có trong dữ liệu."
                    n_shortcut += 1
                else:
                    prompt = JUDGE_PROMPT.format(
                        question=row.get("question", ""),
                        qtype=row.get("qtype", "unknown"),
                        gold_answer=row.get("gold_answer", ""),
                        context=row.get("context") or "(không có đoạn tài liệu nào được truy xuất)",
                        answer=row.get("answer_body") or "(rỗng)",
                    )
                    try:
                        res = judge.chat_json(prompt, temperature=0.0, max_tokens=300)
                        out["correctness"] = _clamp_score(res.get("correctness"))
                        out["faithfulness"] = _clamp_score(res.get("faithfulness"))
                        out["judge_reason"] = str(res.get("reason", "")).strip()
                        n_llm_calls += 1
                    except Exception as e:
                        out["judge_error"] = f"{type(e).__name__}: {e}"
                        print(f"[{i}/{len(rows)}] {qid} -> LỖI JUDGE: {out['judge_error']}",
                              file=sys.stderr, flush=True)

            print(f"[{i}/{len(rows)}] {qid} ({row.get('qtype')}) -> "
                  f"corr={out['correctness']} faith={out['faithfulness']} hit@5={out['hit_at_5']}", flush=True)
            fout.write(json.dumps(out, ensure_ascii=False) + "\n")
            fout.flush()

    if n_skipped_err:
        print(
            f"[judge] bỏ qua {n_skipped_err} câu lỗi khi chạy bot — chạy lại run_eval --resume để làm lại",
            file=sys.stderr,
            flush=True,
        )
    print(f"\n[xong] Đã lưu kết quả chấm tại {out_path} (gọi judge {n_llm_calls} lần, rút gọn {n_shortcut} lần)",
          flush=True)


if __name__ == "__main__":
    main()
