"""Tổng hợp kết quả chấm điểm từ một hoặc nhiều lần chạy -> report.md và summary.json.

Ví dụ:
    python eval/report.py                                     # tự quét mọi eval/results/*/judged.jsonl
    python eval/report.py eval/results/api_hybrid/judged.jsonl eval/results/api_bm25/judged.jsonl
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eval import metrics  # noqa: E402


def _pct(val):
    return f"{val * 100:.1f}%" if val is not None else "—"


def _num(val, digits=3):
    return f"{val:.{digits}f}" if val is not None else "—"


def _sec(val):
    return f"{val:.2f}s" if val is not None else "—"


def _load_jsonl(path):
    rows = []
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if ln:
            rows.append(json.loads(ln))
    return rows


def _load_run(path):
    p = Path(path)
    if p.is_dir():
        p = p / "judged.jsonl"
    rows = _load_jsonl(p)
    cfg_path = p.with_name("config.json")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}
    tag = cfg.get("tag") or p.parent.name
    agg = metrics.aggregate(rows, by="qtype")
    return {"tag": tag, "path": str(p), "config": cfg, "rows": rows, "agg": agg}


def _clean_cell(text, max_len=240):
    s = " ".join(str(text or "").split())
    if len(s) > max_len:
        s = s[: max_len - 1] + "…"
    return s.replace("|", "\\|")


def _pick_error_examples(rows, limit=10):
    """Chọn tối đa 10 câu sai tiêu biểu (ưu tiên correctness=0, trải đều các qtype)."""
    bad = [r for r in rows if r.get("correctness") == 0]
    partial = [r for r in rows if r.get("correctness") == 1]
    pool = bad + partial
    if not pool:
        return []
    # Ưu tiên đa dạng loại câu hỏi trước khi lấp đầy đủ limit
    picked, seen = [], set()
    by_qtype = {}
    for r in pool:
        by_qtype.setdefault(r.get("qtype", "unknown"), []).append(r)
    while len(picked) < limit:
        added = False
        for qt in sorted(by_qtype):
            if by_qtype[qt] and len(picked) < limit:
                r = by_qtype[qt].pop(0)
                if r["id"] not in seen:
                    picked.append(r)
                    seen.add(r["id"])
                    added = True
        if not added:
            break
    return picked


def build_markdown(runs, max_errors=10):
    lines = [
        "# Báo cáo đánh giá Chatbot RAG tin tức HUST",
        "",
        f"Thời điểm tổng hợp: `{datetime.now(timezone.utc).isoformat(timespec='seconds')}`",
        "",
        "## 1. Bảng so sánh tổng quan các lần chạy",
        "",
        "| Lần chạy (`tag`) | LLM | Chế độ | N | Hợp lệ/Lỗi | Đã chấm | Accuracy (`corr=2`) | Correctness (`0-1`) | Faithfulness (`0-1`) | Hit@5 | MRR | Token F1 | Num Recall | Refusal F1 | False Refusal | Thời gian TB |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    err_notes = []
    for run in runs:
        ov = run["agg"]["overall"]
        cfg = run["config"]
        ok_rows = [r for r in run["rows"] if not r.get("error")]
        is_retr = bool(cfg.get("retrieval_only")) or (bool(ok_rows) and all(r.get("retrieval_only") for r in ok_rows))
        llm_label = "retrieval-only" if is_retr else (cfg.get("llm") or "—")
        mode_str = cfg.get("mode", "?")
        if cfg.get("rerank") is False:
            mode_str += " (no rerank)"
        if cfg.get("verify"):
            mode_str += " +verify"
        lines.append(
            f"| `{run['tag']}` | {llm_label} | {mode_str} | {ov['n']} | "
            f"{ov['n_valid']}/{ov['n_errors']} | {ov['n_judged']} | "
            f"{_pct(ov['accuracy'])} | {_pct(ov['correctness_norm'])} | {_pct(ov['faithfulness_norm'])} | "
            f"{_pct(ov['hit_at_5'])} | {_num(ov['mrr'])} | {_num(ov['token_f1'])} | "
            f"{_pct(ov['number_recall'])} | {_pct(ov['refusal_f1'])} | {_pct(ov['false_refusal_rate'])} | "
            f"{_sec(ov['latency_avg'])} |"
        )
        if ov["n_errors"] > 0:
            err_notes.append(
                f"> ⚠️ `{run['tag']}`: {ov['n_errors']} câu lỗi khi chạy bot (không tính vào điểm) — chạy lại `run_eval --resume`."
            )

    if err_notes:
        lines.append("")
        lines.extend(err_notes)

    lines.extend(["", "## 2. Kết quả chi tiết theo loại câu hỏi (`qtype`)", ""])
    for run in runs:
        lines.append(f"### `{run['tag']}`")
        lines.append("")
        lines.append("| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for qt, st in run["agg"]["by_group"].items():
            lines.append(
                f"| `{qt}` | {st['n']} | {_pct(st['accuracy'])} | {_pct(st['correctness_norm'])} | "
                f"{_pct(st['faithfulness_norm'])} | {_pct(st['hit_at_1'])} | {_pct(st['hit_at_5'])} | "
                f"{_num(st['mrr'])} | {_pct(st['recall_at_5'])} | {_num(st['token_f1'])} | "
                f"{_pct(st['citation_precision'])} |"
            )
        is_retr = bool(run["config"].get("retrieval_only")) or (
            bool(run["rows"]) and all(r.get("retrieval_only") for r in run["rows"])
        )
        lines.append("")
        if not is_retr:
            ref = run["agg"]["refusal_detail"]
            lines.append(
                f"- Thống kê từ chối: TP={ref['tp']} (từ chối đúng), FP={ref['fp']} (từ chối nhầm), "
                f"FN={ref['fn']} (bịa câu trả lời), TN={ref['tn']} (trả lời bình thường)."
            )
            lines.append("")

    # Phân tích 10 câu sai tiêu biểu cho lần chạy chính (bỏ qua các lần chạy retrieval-only)
    lines.extend(["## 3. Phân tích lỗi tiêu biểu", ""])
    for run in runs:
        is_retr = bool(run["config"].get("retrieval_only")) or (
            bool(run["rows"]) and all(r.get("retrieval_only") for r in run["rows"])
        )
        if is_retr:
            lines.append(f"### `{run['tag']}`")
            lines.append("")
            lines.append("Chế độ retrieval-only: xem Hit@k/MRR.")
            lines.append("")
            continue
        errs = _pick_error_examples(run["rows"], limit=max_errors)
        lines.append(f"### `{run['tag']}` ({len(errs)} câu sai/thiếu tiêu biểu)")
        lines.append("")
        if not errs:
            lines.append("Không có câu nào bị chấm 0 hoặc 1 điểm.")
            lines.append("")
            continue
        for idx, r in enumerate(errs, 1):
            hit_str = "Đúng nguồn" if r.get("hit_at_5") == 1.0 else ("Không áp dụng" if r.get("hit_at_5") is None else "Lệch nguồn (Hit@5=0)")
            lines.append(f"**{idx}. `{r['id']}` (`{r.get('qtype')}` | corr={r.get('correctness')}, faith={r.get('faithfulness')} | {hit_str})**")
            lines.append(f"- **Câu hỏi:** {_clean_cell(r.get('question'), 300)}")
            lines.append(f"- **Đáp án chuẩn:** {_clean_cell(r.get('gold_answer'), 350)}")
            lines.append(f"- **Bot trả lời:** {_clean_cell(r.get('answer_body'), 350)}")
            lines.append(f"- **Nhận xét judge:** {_clean_cell(r.get('judge_reason'), 300)}")
            lines.append("")

    return "\n".join(lines).strip() + "\n"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Tổng hợp báo cáo đánh giá từ các file judged.jsonl")
    ap.add_argument("inputs", nargs="*", help="đường dẫn tới judged.jsonl hoặc thư mục lần chạy (bỏ trống = tự quét eval/results)")
    ap.add_argument("--out-dir", default=str(ROOT / "eval" / "results"), help="thư mục lưu report.md và summary.json")
    ap.add_argument("--max-errors", type=int, default=10, help="số câu sai tiêu biểu in ra cho mỗi lần chạy")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    if args.inputs:
        paths = [Path(p) for p in args.inputs]
    else:
        paths = sorted(out_dir.glob("*/judged.jsonl"))

    if not paths:
        raise FileNotFoundError(f"Không tìm thấy file judged.jsonl nào trong {out_dir}")

    runs = [_load_run(p) for p in paths]
    md = build_markdown(runs, max_errors=args.max_errors)

    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / "report.md"
    json_path = out_dir / "summary.json"
    md_path.write_text(md, encoding="utf-8")

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "runs": [
            {
                "tag": r["tag"],
                "path": r["path"],
                "config": r["config"],
                "overall": r["agg"]["overall"],
                "by_qtype": r["agg"]["by_group"],
                "refusal_detail": r["agg"]["refusal_detail"],
            }
            for r in runs
        ],
    }
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(md)
    print(f"[xong] Đã ghi báo cáo vào {md_path} và {json_path}")


if __name__ == "__main__":
    main()
