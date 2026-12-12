"""Tách từ tiếng Việt cho BM25.

- syllable: theo âm tiết ("giảng", "viên")
- word: tách từ bằng pyvi ("giảng_viên", "nguyễn_đức_chiến")
- word+syllable: cả hai -> khớp cụm từ chính xác hơn mà vẫn khớp được tên riêng lẻ ("chiến")

Mọi cách tách đều thêm token cho số có dấu phân cách: "69,44" / "69.44" -> "n69_44", "15/10/2026" ->
"n15_10_2026". Nếu chỉ tách theo \\w+ thì "69,44" thành "69" và "44" - hai số quá phổ biến, nên không
tìm được đúng hàng trong bảng điểm, bảng số liệu.
"""
import re

_NUM = re.compile(r"\d+(?:[.,/]\d+)+")


def number_tokens(text):
    return ["n" + re.sub(r"[.,/]", "_", m) for m in _NUM.findall(text)]

_PYVI = None


def _pyvi():
    global _PYVI
    if _PYVI is None:
        from pyvi import ViTokenizer  # nạp chậm (~1s), chỉ nạp khi cần
        _PYVI = ViTokenizer
    return _PYVI


def tokenize(text, mode="syllable"):
    nums = number_tokens(text)
    if mode == "syllable":
        return re.findall(r"\w+", text.lower()) + nums
    words = re.findall(r"\w+", _pyvi().tokenize(text).lower())  # \w giữ dấu "_" nối từ ghép
    if mode == "word":
        return words + nums
    if mode == "word+syllable":
        return words + [s for w in words if "_" in w for s in w.split("_") if s] + nums
    raise ValueError(f"BM25_TOKENIZER không hợp lệ: {mode}")
