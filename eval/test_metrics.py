"""Kiểm thử nhẹ cho eval/metrics.py (không cần torch hay kết nối mạng).

Chạy trực tiếp:
    python eval/test_metrics.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eval import metrics  # noqa: E402


def test_normalize_and_token_f1():
    assert metrics.normalize_vi("Đại học Bách khoa Hà Nội [1][2]!") == "đại học bách khoa hà nội"
    # Giữ nguyên dấu tiếng Việt (khác biệt giữa "bàn" và "bạn")
    assert metrics.normalize_vi("bàn") != metrics.normalize_vi("bạn")
    assert abs(metrics.token_f1("Đại học Bách khoa Hà Nội [1]", "Đại học Bách khoa Hà Nội.") - 1.0) < 1e-9
    f1 = metrics.token_f1("Bách khoa Hà Nội", "Đại học Bách khoa Hà Nội")
    # 4 từ chung, pred=4, gold=6 -> P=1.0, R=4/6 -> F1 = 2*(4/6)/(1+4/6) = 0.8
    assert abs(f1 - 0.8) < 1e-9
    assert metrics.token_f1("", "abc") == 0.0
    assert metrics.token_f1("", "") == 1.0


def test_numbers_and_number_recall():
    # Số trong dấu trích dẫn [1], [2] phải bị bỏ qua
    assert metrics.numbers_in("Trường có 1.200 sinh viên [1] năm 2026 [2].") == {"1.200", "2026"}
    # Khớp cả dạng 1.200 và 1200
    assert metrics.number_recall("Có 1200 sinh viên tham gia [3] năm 2026.", "1.200 sinh viên năm 2026") == 1.0
    assert metrics.number_recall("Năm 2026 [1]", "1.200 sinh viên năm 2026") == 0.5
    # Đáp án chuẩn không có số -> None
    assert metrics.number_recall("Có 5 người [1]", "Đại học Bách khoa Hà Nội") is None


def test_retrieval_metrics():
    ret_aids = ["a2", "a1", "a1", "a3", "a4"]
    assert metrics.hit_at_k(ret_aids, ["a1"], k=1) == 0.0
    assert metrics.hit_at_k(ret_aids, ["a1"], k=3) == 1.0
    assert metrics.hit_at_k(ret_aids, ["a1"], k=5) == 1.0
    assert abs(metrics.mrr(ret_aids, ["a1"]) - 0.5) < 1e-9
    # Khử trùng lặp article_id khi tính MRR: a3 ở hạng 3 (sau a2, a1)
    assert abs(metrics.mrr(ret_aids, ["a3"]) - (1.0 / 3.0)) < 1e-9
    # Câu hỏi nhiều ý có 2 bài gold
    assert metrics.recall_at_k(ret_aids, ["a1", "a9"], k=5) == 0.5
    assert metrics.recall_at_k(ret_aids, ["a1", "a3"], k=5) == 1.0
    # Gold rỗng (câu unanswerable) -> None
    assert metrics.hit_at_k(ret_aids, [], k=5) is None
    assert metrics.mrr(ret_aids, []) is None

    # Mức chunk
    ret_cids = ["c1", "c2", "c3"]
    assert metrics.hit_at_k_chunk(ret_cids, ["c2"], k=2) == 1.0
    assert abs(metrics.mrr_chunk(ret_cids, ["c3"]) - (1.0 / 3.0)) < 1e-9


def test_citation_precision():
    chunks = [
        {"article_id": "a1"},
        {"article_id": "a2"},
        {"article_id": "a1"},
    ]
    assert metrics.citation_precision([1, 3], chunks, ["a1"]) == 1.0
    assert metrics.citation_precision([1, 2], chunks, ["a1"]) == 0.5
    assert metrics.citation_precision([], chunks, ["a1"]) is None


def test_refusal_and_aggregate():
    rows = [
        {"id": "1", "qtype": "factoid", "gold_article_ids": ["a1"], "refused": False,
         "correctness": 2, "faithfulness": 2, "hit_at_5": 1.0, "mrr": 1.0, "token_f1": 0.9, "timings": {"total": 2.0}},
        {"id": "2", "qtype": "factoid", "gold_article_ids": ["a2"], "refused": True,  # FP: từ chối nhầm
         "correctness": 0, "faithfulness": 2, "hit_at_5": 0.0, "mrr": 0.0, "token_f1": 0.0, "timings": {"total": 1.0}},
        {"id": "3", "qtype": "unanswerable", "gold_article_ids": [], "refused": True,  # TP: từ chối đúng
         "correctness": 2, "faithfulness": 2, "hit_at_5": None, "mrr": None, "token_f1": None, "timings": {"total": 1.5}},
        {"id": "4", "qtype": "unanswerable", "gold_article_ids": [], "refused": False,  # FN: bịa
         "correctness": 0, "faithfulness": 0, "hit_at_5": None, "mrr": None, "token_f1": None, "timings": {"total": 2.5}},
    ]
    ref = metrics.refusal_metrics(rows)
    assert ref["tp"] == 1 and ref["fp"] == 1 and ref["fn"] == 1 and ref["tn"] == 1
    assert abs(ref["refusal_precision"] - 0.5) < 1e-9
    assert abs(ref["refusal_recall"] - 0.5) < 1e-9
    assert abs(ref["refusal_f1"] - 0.5) < 1e-9
    assert abs(ref["false_refusal_rate"] - 0.5) < 1e-9

    agg = metrics.aggregate(rows, by="qtype")
    ov = agg["overall"]
    assert ov["n"] == 4
    assert abs(ov["accuracy"] - 0.5) < 1e-9
    assert abs(ov["correctness_norm"] - 0.5) < 1e-9
    assert abs(ov["faithfulness_norm"] - 0.75) < 1e-9
    assert abs(ov["hit_at_5"] - 0.5) < 1e-9
    assert abs(ov["latency_avg"] - 1.75) < 1e-9
    assert set(agg["by_group"].keys()) == {"factoid", "unanswerable"}


def test_retrieval_only_aggregate():
    rows = [
        {"id": "1", "qtype": "factoid", "gold_article_ids": ["a1"], "retrieval_only": True,
         "refused": False, "hit_at_5": 1.0, "mrr": 1.0, "timings": {"total": 0.2}},
        {"id": "2", "qtype": "table", "gold_article_ids": ["a2"], "retrieval_only": True,
         "refused": False, "hit_at_5": 0.0, "mrr": 0.0, "timings": {"total": 0.4}},
        {"id": "3", "qtype": "unanswerable", "gold_article_ids": [], "retrieval_only": True,
         "refused": False, "hit_at_5": None, "mrr": None, "timings": {"total": 0.3}},
    ]
    agg = metrics.aggregate(rows, by="qtype")
    ov = agg["overall"]
    assert abs(ov["hit_at_5"] - 0.5) < 1e-9
    assert abs(ov["mrr"] - 0.5) < 1e-9
    assert ov["refusal_f1"] is None
    assert ov["refusal_precision"] is None
    assert ov["refusal_recall"] is None
    assert ov["false_refusal_rate"] is None


def test_error_rows_excluded():
    rows = [
        {"id": "1", "qtype": "factoid", "gold_article_ids": ["a1"], "refused": False,
         "correctness": 2, "faithfulness": 2, "hit_at_5": 1.0, "mrr": 1.0, "timings": {"total": 2.0}},
        {"id": "2", "qtype": "number", "gold_article_ids": ["a2"], "refused": False,
         "correctness": 2, "faithfulness": 2, "hit_at_5": 1.0, "mrr": 1.0, "timings": {"total": 3.0}},
        {"id": "3", "qtype": "unanswerable", "gold_article_ids": [], "refused": False,
         "hit_at_5": 0.0, "mrr": 0.0, "timings": {"total": 0.5}, "error": "X"},
    ]
    agg = metrics.aggregate(rows, by="qtype")
    ov = agg["overall"]
    assert ov["n"] == 3
    assert ov["n_valid"] == 2
    assert ov["n_errors"] == 1
    assert abs(ov["hit_at_5"] - 1.0) < 1e-9
    assert abs(ov["accuracy"] - 1.0) < 1e-9
    assert abs(ov["latency_avg"] - 2.5) < 1e-9
    assert agg["refusal_detail"]["fn"] == 0


def main():
    tests = [
        test_normalize_and_token_f1,
        test_numbers_and_number_recall,
        test_retrieval_metrics,
        test_citation_precision,
        test_refusal_and_aggregate,
        test_retrieval_only_aggregate,
        test_error_rows_excluded,
    ]
    for fn in tests:
        fn()
        print(f"PASS: {fn.__name__}")
    print(f"\nTất cả {len(tests)} bộ kiểm thử đều đạt!")


if __name__ == "__main__":
    main()
