"""Các chỉ số đánh giá tự động cho chatbot RAG (thuần Python, không phụ thuộc torch/config).

Bao gồm 3 nhóm chỉ số:
- Truy xuất (Retrieval): Hit@k, MRR, Recall@k (mức bài viết và mức đoạn văn).
- Sinh câu trả lời (Generation): Token F1 (tiếng Việt), Number Recall, Citation Precision.
- Từ chối (Refusal): Precision / Recall / F1 khi từ chối câu không trả lời được,
  và tỉ lệ từ chối nhầm (False Refusal Rate) trên câu trả lời được.
"""
from collections import Counter, defaultdict
import re
import unicodedata

# Bỏ dấu trích dẫn [1], [2]... trước khi tính F1 / đếm số
_CITE_RE = re.compile(r"\[\d+\]")
_NUM_RE = re.compile(r"\d[\d.,]*")
_WS_RE = re.compile(r"\s+")


def normalize_vi(text):
    """Chuẩn hoá văn bản tiếng Việt: chữ thường, giữ nguyên dấu tiếng Việt, bỏ dấu câu và gộp khoảng trắng."""
    if not text:
        return ""
    s = unicodedata.normalize("NFC", str(text))
    s = _CITE_RE.sub(" ", s).lower()
    # Giữ ký tự chữ cái (kể cả dấu tiếng Việt), chữ số và khoảng trắng; thay phần còn lại bằng dấu cách
    chars = [ch if (ch.isalnum() or ch.isspace()) else " " for ch in s]
    return _WS_RE.sub(" ", "".join(chars)).strip()


def token_f1(pred, gold):
    """F1 mức từ (token) giữa câu trả lời dự đoán và đáp án chuẩn sau khi chuẩn hoá tiếng Việt."""
    p_toks = normalize_vi(pred).split()
    g_toks = normalize_vi(gold).split()
    if not p_toks and not g_toks:
        return 1.0
    if not p_toks or not g_toks:
        return 0.0
    common = Counter(p_toks) & Counter(g_toks)
    n_same = sum(common.values())
    if n_same == 0:
        return 0.0
    prec = n_same / len(p_toks)
    rec = n_same / len(g_toks)
    return 2 * prec * rec / (prec + rec)


def numbers_in(text):
    """Trích tập các con số xuất hiện trong văn bản (đã loại bỏ chỉ số trích dẫn [n])."""
    if not text:
        return set()
    body = _CITE_RE.sub(" ", str(text))
    out = set()
    for m in _NUM_RE.findall(body):
        n = m.strip(".,")
        if n:
            out.add(n)
    return out


def _num_variants(n):
    """Các biến thể tương đương của một con số (vd. 1.000 và 1000, 05 và 5)."""
    v = {n}
    compact = n.replace(".", "").replace(",", "")
    if compact:
        v.add(compact)
    if compact.isdigit():
        v.add(str(int(compact)))
    return v


def number_recall(pred, gold):
    """Tỉ lệ các con số trong đáp án chuẩn xuất hiện trong câu trả lời dự đoán.

    Trả về None nếu đáp án chuẩn không chứa con số nào (để không làm méo trung bình).
    """
    gold_nums = numbers_in(gold)
    if not gold_nums:
        return None
    pred_nums = numbers_in(pred)
    pred_expanded = set()
    for p in pred_nums:
        pred_expanded |= _num_variants(p)
    matched = sum(1 for g in gold_nums if _num_variants(g) & pred_expanded)
    return matched / len(gold_nums)


def _dedup_keep_order(items):
    seen, out = set(), []
    for x in items:
        if x is not None and x not in seen:
            seen.add(x)
            out.append(x)
    return out


def hit_at_k(retrieved_ids, gold_ids, k=5):
    """1.0 nếu ít nhất một ID chuẩn (article_id hoặc chunk_id) nằm trong top-k truy xuất, ngược lại 0.0.

    Trả về None nếu gold_ids rỗng (ví dụ câu hỏi không trả lời được).
    """
    gold = set(gold_ids or [])
    if not gold:
        return None
    top = list(retrieved_ids or [])[:k]
    return 1.0 if any(rid in gold for rid in top) else 0.0


def mrr(retrieved_ids, gold_ids, k=None):
    """Mean Reciprocal Rank (1 / thứ hạng đầu tiên khớp gold; 0.0 nếu không khớp).

    Khử trùng lặp ID theo thứ tự (hữu ích khi nhiều đoạn thuộc cùng 1 bài viết).
    Trả về None nếu gold_ids rỗng.
    """
    gold = set(gold_ids or [])
    if not gold:
        return None
    seq = list(retrieved_ids or [])
    if k is not None:
        seq = seq[:k]
    unique_seq = _dedup_keep_order(seq)
    for rank, rid in enumerate(unique_seq, 1):
        if rid in gold:
            return 1.0 / rank
    return 0.0


def recall_at_k(retrieved_ids, gold_ids, k=5):
    """Tỉ lệ các ID chuẩn được tìm thấy trong top-k (hữu ích cho câu hỏi nhiều ý có >= 2 bài nguồn).

    Trả về None nếu gold_ids rỗng.
    """
    gold = set(gold_ids or [])
    if not gold:
        return None
    top = set(list(retrieved_ids or [])[:k])
    return len(gold & top) / len(gold)


def hit_at_k_chunk(retrieved_chunk_ids, gold_chunk_ids, k=5):
    """Biến thể Hit@k ở mức đoạn văn (chunk_id)."""
    return hit_at_k(retrieved_chunk_ids, gold_chunk_ids, k=k)


def mrr_chunk(retrieved_chunk_ids, gold_chunk_ids, k=None):
    """Biến thể MRR ở mức đoạn văn (chunk_id)."""
    return mrr(retrieved_chunk_ids, gold_chunk_ids, k=k)


def recall_at_k_chunk(retrieved_chunk_ids, gold_chunk_ids, k=5):
    """Biến thể Recall@k ở mức đoạn văn (chunk_id)."""
    return recall_at_k(retrieved_chunk_ids, gold_chunk_ids, k=k)


def citation_precision(cited_idx, chunks, gold_article_ids):
    """Tỉ lệ các số trích dẫn [n] hợp lệ mà trỏ tới bài viết thuộc gold_article_ids.

    Trả về None nếu không có gold_article_ids hoặc bot không ghi số trích dẫn [n] nào.
    """
    gold = set(gold_article_ids or [])
    if not gold or not cited_idx or not chunks:
        return None
    valid = [int(i) for i in cited_idx if isinstance(i, int) and 1 <= i <= len(chunks)]
    if not valid:
        return None
    good = 0
    for idx in valid:
        c = chunks[idx - 1]
        aid = c.get("article_id") if isinstance(c, dict) else None
        if aid in gold:
            good += 1
    return good / len(valid)


def is_unanswerable_row(row):
    """Xác định dòng dữ liệu thuộc nhóm câu không trả lời được."""
    return row.get("qtype") == "unanswerable" or not row.get("gold_article_ids")


def refusal_metrics(rows):
    """Tính các chỉ số về khả năng từ chối:
    - refusal_precision, refusal_recall, refusal_f1: trên nhóm bài toán phân loại từ chối
      (positive = câu không trả lời được / bot từ chối).
    - false_refusal_rate: tỉ lệ câu TRẢ LỜI ĐƯỢC nhưng bot lại từ chối nhầm.
    - unanswerable_refusal_rate: tỉ lệ câu KHÔNG TRẢ LỜI ĐƯỢC mà bot từ chối đúng (= refusal_recall).
    """
    tp = fp = fn = tn = 0
    for r in rows:
        unans = is_unanswerable_row(r)
        refused = bool(r.get("refused"))
        if unans and refused:
            tp += 1
        elif not unans and refused:
            fp += 1
        elif unans and not refused:
            fn += 1
        else:
            tn += 1
    prec = tp / (tp + fp) if (tp + fp) else None
    rec = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * prec * rec / (prec + rec)) if (prec and rec) else (0.0 if (prec is not None and rec is not None) else None)
    n_ans = fp + tn
    n_unans = tp + fn
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "n_answerable": n_ans,
        "n_unanswerable": n_unans,
        "refusal_precision": prec,
        "refusal_recall": rec,
        "refusal_f1": f1,
        "false_refusal_rate": (fp / n_ans) if n_ans else None,
        "unanswerable_refusal_rate": rec,
    }


def _mean(vals):
    clean = [v for v in vals if v is not None]
    return (sum(clean) / len(clean)) if clean else None


def _summarize_group(rows):
    """Tính trung bình tất cả chỉ số cho một nhóm các dòng kết quả đã chấm (loại bỏ dòng lỗi bot)."""
    n = len(rows)
    ok = [r for r in rows if not r.get("error")]
    n_valid = len(ok)
    n_err = n - n_valid
    corr_vals = [r.get("correctness") for r in ok if r.get("correctness") is not None]
    faith_vals = [r.get("faithfulness") for r in ok if r.get("faithfulness") is not None]

    # Chỉ tính độ chính xác tuyệt đối (correctness == 2) và điểm chuẩn hoá về 0..1
    acc_strict = (sum(1 for v in corr_vals if v == 2) / len(corr_vals)) if corr_vals else None
    acc_partial = (sum(1 for v in corr_vals if v >= 1) / len(corr_vals)) if corr_vals else None
    corr_mean = _mean(corr_vals)
    corr_norm = (corr_mean / 2.0) if corr_mean is not None else None
    faith_mean = _mean(faith_vals)
    faith_norm = (faith_mean / 2.0) if faith_mean is not None else None

    latencies = []
    for r in ok:
        t = (r.get("timings") or {}).get("total")
        if t is not None:
            latencies.append(float(t))

    all_retr_only = bool(ok) and all(r.get("retrieval_only") for r in ok)
    ref = refusal_metrics(ok)
    return {
        "n": n,
        "n_valid": n_valid,
        "n_errors": n_err,
        "n_judged": len(corr_vals),
        "accuracy": acc_strict,
        "accuracy_partial": acc_partial,
        "correctness_mean": corr_mean,
        "correctness_norm": corr_norm,
        "faithfulness_mean": faith_mean,
        "faithfulness_norm": faith_norm,
        "token_f1": _mean([r.get("token_f1") for r in ok]),
        "number_recall": _mean([r.get("number_recall") for r in ok]),
        "hit_at_1": _mean([r.get("hit_at_1") for r in ok]),
        "hit_at_3": _mean([r.get("hit_at_3") for r in ok]),
        "hit_at_5": _mean([r.get("hit_at_5") for r in ok]),
        "mrr": _mean([r.get("mrr") for r in ok]),
        "recall_at_5": _mean([r.get("recall_at_5") for r in ok]),
        "hit_at_5_chunk": _mean([r.get("hit_at_5_chunk") for r in ok]),
        "mrr_chunk": _mean([r.get("mrr_chunk") for r in ok]),
        "citation_precision": _mean([r.get("citation_precision") for r in ok]),
        "refusal_precision": None if all_retr_only else ref["refusal_precision"],
        "refusal_recall": None if all_retr_only else ref["refusal_recall"],
        "refusal_f1": None if all_retr_only else ref["refusal_f1"],
        "false_refusal_rate": None if all_retr_only else ref["false_refusal_rate"],
        "latency_avg": _mean(latencies),
    }


def aggregate(rows, by="qtype"):
    """Tổng hợp chỉ số chung (`overall`) và theo từng nhóm (`by`, mặc định là `qtype`)."""
    groups = defaultdict(list)
    for r in rows:
        key = r.get(by) or "unknown"
        groups[key].append(r)
    ok_all = [r for r in rows if not r.get("error")]
    return {
        "overall": _summarize_group(rows),
        "by_group": {k: _summarize_group(groups[k]) for k in sorted(groups)},
        "refusal_detail": refusal_metrics(ok_all),
    }
