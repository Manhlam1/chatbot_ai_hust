"""Chỉ số đánh giá tự động (thuần Python, không phụ thuộc torch/config): truy xuất (Hit@k, MRR,
Recall@k), sinh câu trả lời (Token F1, Number Recall, Citation Precision) và từ chối.
"""
from collections import Counter, defaultdict
import re
import unicodedata

# Bỏ dấu trích dẫn [1], [2]... trước khi tính F1 / đếm số
_CITE_RE = re.compile(r"\[\d+\]")
_NUM_RE = re.compile(r"\d[\d.,]*")
_WS_RE = re.compile(r"\s+")


def normalize_vi(text):
    """Chữ thường, giữ dấu tiếng Việt, bỏ dấu câu và trích dẫn [n], gộp khoảng trắng."""
    if not text:
        return ""
    s = unicodedata.normalize("NFC", str(text))
    s = _CITE_RE.sub(" ", s).lower()
    # isalnum() vẫn đúng với chữ có dấu nên chỉ dấu câu bị thay bằng khoảng trắng
    chars = [ch if (ch.isalnum() or ch.isspace()) else " " for ch in s]
    return _WS_RE.sub(" ", "".join(chars)).strip()


def token_f1(pred, gold):
    """F1 mức token sau khi chuẩn hoá."""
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
    """Tập các con số trong văn bản (bỏ qua trích dẫn [n])."""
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
    """Coi 1.000 ~ 1000 và 05 ~ 5 là cùng một số."""
    v = {n}
    compact = n.replace(".", "").replace(",", "")
    if compact:
        v.add(compact)
    if compact.isdigit():
        v.add(str(int(compact)))
    return v


def number_recall(pred, gold):
    """Tỉ lệ con số trong đáp án chuẩn có mặt trong câu trả lời.

    None nếu gold không có số nào, để không kéo lệch trung bình.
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
    """1.0 nếu có ID gold trong top-k, ngược lại 0.0; None nếu không có gold."""
    gold = set(gold_ids or [])
    if not gold:
        return None
    top = list(retrieved_ids or [])[:k]
    return 1.0 if any(rid in gold for rid in top) else 0.0


def mrr(retrieved_ids, gold_ids, k=None):
    """1 / hạng đầu tiên khớp gold; None nếu không có gold.

    Khử trùng ID trước vì nhiều đoạn có thể thuộc cùng một bài.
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
    """Tỉ lệ ID gold nằm trong top-k (cho câu nhiều ý); None nếu không có gold."""
    gold = set(gold_ids or [])
    if not gold:
        return None
    top = set(list(retrieved_ids or [])[:k])
    return len(gold & top) / len(gold)


def hit_at_k_chunk(retrieved_chunk_ids, gold_chunk_ids, k=5):
    return hit_at_k(retrieved_chunk_ids, gold_chunk_ids, k=k)


def mrr_chunk(retrieved_chunk_ids, gold_chunk_ids, k=None):
    return mrr(retrieved_chunk_ids, gold_chunk_ids, k=k)


def recall_at_k_chunk(retrieved_chunk_ids, gold_chunk_ids, k=5):
    return recall_at_k(retrieved_chunk_ids, gold_chunk_ids, k=k)


def citation_precision(cited_idx, chunks, gold_article_ids):
    """Tỉ lệ trích dẫn [n] hợp lệ trỏ tới bài gold.

    None nếu không có gold hoặc bot không trích dẫn gì.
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
    return row.get("qtype") == "unanswerable" or not row.get("gold_article_ids")


def refusal_metrics(rows):
    """Chỉ số từ chối, positive = câu không trả lời được.

    false_refusal_rate: tỉ lệ câu trả lời được mà bot từ chối nhầm.
    unanswerable_refusal_rate: bằng refusal_recall.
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
    """Trung bình các chỉ số của một nhóm, bỏ dòng lỗi khi chạy bot."""
    n = len(rows)
    ok = [r for r in rows if not r.get("error")]
    n_valid = len(ok)
    n_err = n - n_valid
    corr_vals = [r.get("correctness") for r in ok if r.get("correctness") is not None]
    faith_vals = [r.get("faithfulness") for r in ok if r.get("faithfulness") is not None]

    # accuracy chỉ tính corr == 2, partial tính corr >= 1; *_norm đưa điểm 0-2 về 0-1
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
    """Chỉ số chung (overall) và theo từng nhóm `by`."""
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
