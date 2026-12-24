"""Tách từ tiếng Việt cho BM25.

- syllable: theo âm tiết ("giảng", "viên")
- word: tách từ bằng pyvi ("giảng_viên", "nguyễn_đức_chiến")
- word+syllable: cả hai, vẫn khớp được tên riêng lẻ ("chiến")

Số có dấu phân cách được thêm token riêng ("69,44" -> "n69_44"), vì tách \\w+ thì thành "69", "44"
quá phổ biến, không tìm được đúng hàng trong bảng số liệu.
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
