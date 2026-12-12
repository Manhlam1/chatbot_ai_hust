"""Chuyển bảng (HTML, PDF, DOCX) sang bảng Markdown để giữ quan hệ hàng–cột.

Trước đây bảng bị làm phẳng thành mỗi ô một dòng ("1", "Nguyễn Văn A", "Trường Cơ khí", "Đạt"...),
nên LLM không biết số nào thuộc người nào. Dạng Markdown giữ mỗi hàng trên một dòng kèm tiêu đề cột:

    | TT | Họ và tên | Đơn vị | Kết quả |
    |---|---|---|---|
    | 1 | Nguyễn Văn A | Trường Cơ khí | Đạt |

Bảng dùng để dàn trang (1 cột, hoặc 1 hàng) không phải bảng dữ liệu -> trả về None để xử lý như văn bản.
"""
import re

MAX_CELL_CHARS = 300


def clean_cell(text):
    t = re.sub(r"\s+", " ", (text or "").replace("\xa0", " ")).strip()
    t = t.replace("|", "/")  # '|' là ký tự phân cột của Markdown
    return t[:MAX_CELL_CHARS]


def normalize_rows(rows):
    """Bỏ hàng rỗng, cột rỗng, hàng lặp liên tiếp (do rowspan ở hàng tiêu đề); đều số cột."""
    rows = [[clean_cell(c) for c in r] for r in rows]
    rows = [r for r in rows if any(r)]
    if not rows:
        return []
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    keep = [j for j in range(width) if any(r[j] for r in rows)]
    rows = [[r[j] for j in keep] for r in rows]
    out = []
    for r in rows:
        # hàng có mọi ô giống nhau (vd. PDF/DOCX lặp chữ của ô gộp cả hàng) -> chỉ giữ ô đầu
        if len(r) > 1 and len(set(r)) == 1:
            r = [r[0]] + [""] * (len(r) - 1)
        if not out or r != out[-1]:
            out.append(r)
    return out


def _single(r):
    return bool(r[0]) and not any(r[1:])


def split_caption(rows):
    """Các hàng đầu chỉ có 1 ô (tên bảng, tên đơn vị...) -> tách ra làm chú thích phía trên bảng."""
    caption = []
    while rows and len(rows[0]) > 1 and _single(rows[0]):
        caption.append(rows.pop(0)[0])
    return caption, rows


def is_data_table(rows):
    return len(rows) >= 2 and len(rows[0]) >= 2


def merge_subheader(rows):
    """Tiêu đề 2 tầng ('Chức danh' gộp trên 'Giáo sư | Ngành') -> 1 hàng tiêu đề 'Chức danh Giáo sư | Ngành'.
    Hàng 2 được coi là tiêu đề phụ khi không có ô nào chứa số và có ô trùng/khuyết khớp với hàng 1."""
    if len(rows) < 3:
        return rows
    h, r = rows[0], rows[1]
    if any(re.search(r"\d", c) for c in r) or sum(1 for c in r if c) < 2:
        return rows
    if not (any(a == b and a for a, b in zip(h, r)) or any(not a and b for a, b in zip(h, r))):
        return rows
    merged, last_top = [], ""
    for a, b in zip(h, r):
        top = a or last_top  # ô gộp ngang của hàng 1 để trống -> dùng chữ ô bên trái
        last_top = top
        merged.append(a if a == b else (f"{top} {b}".strip() if b else a))
    return [merged] + rows[2:]


def to_markdown(rows):
    """rows: list hàng, mỗi hàng là list chuỗi (đã chuẩn hoá). Hàng đầu là tiêu đề."""
    if not rows:
        return ""
    head, body = rows[0], rows[1:]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(r) + " |" for r in body]
    return "\n".join(lines)


def rows_to_markdown(rows):
    """Chuẩn hoá + chuyển Markdown (kèm các dòng chú thích phía trên nếu có).
    Trả về None nếu không phải bảng dữ liệu."""
    rows = normalize_rows(rows)
    if not is_data_table(rows):
        return None
    caption, rows = split_caption(rows)
    if not is_data_table(rows):
        return None
    return "\n".join(caption + [to_markdown(merge_subheader(rows))])


def fill_merged(rows):
    """Bảng từ pdfplumber: ô thuộc vùng gộp có giá trị None. None ngay sau một ô có thật -> gộp ngang
    (để trống); còn lại (cột đầu, hoặc sau một None khác) -> gộp dọc (lấy giá trị hàng trên)."""
    out = []
    for i, r in enumerate(rows):
        row = []
        for j, c in enumerate(r):
            if c is not None:
                row.append(c)
            elif j > 0 and r[j - 1] is not None:
                row.append("")
            else:
                row.append(out[-1][j] if out and j < len(out[-1]) else "")
        out.append(row)
    return out


# ------------------------------------------------------------------ HTML
_CELL_BLOCKS = ["p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote"]
_BULLET = re.compile(r"^[-–•+*·]+$")


def join_lines(lines):
    """Các dòng trong 1 ô -> 1 chuỗi: dòng kết thúc bằng dấu câu thì nối bằng dấu cách, còn lại bằng '; '.
    Bỏ dòng chỉ có ký hiệu gạch đầu dòng."""
    out = ""
    for ln in (re.sub(r"\s+", " ", x).strip() for x in lines):
        if not ln or _BULLET.match(ln):
            continue
        out = ln if not out else out + (" " if out[-1] in ";,.:" else "; ") + ln
    return out


def _cell_text(cell):
    """Chữ trong 1 ô. Chỉ xuống dòng ở thẻ khối (<p>, <br>, <li>...), không phải ở mọi thẻ <span>
    (Word xuất HTML hay chia 1 ngày '01/11/2026' thành nhiều span)."""
    from bs4 import NavigableString
    for br in cell.find_all("br"):
        br.replace_with(NavigableString("\n"))
    for t in cell.find_all(_CELL_BLOCKS):
        t.insert_before(NavigableString("\n"))
        t.insert_after(NavigableString("\n"))
    return join_lines(cell.get_text().split("\n"))


def is_gallery(table):
    """Bảng dùng để xếp ảnh + chú thích (không phải bảng dữ liệu): phần lớn ô có chứa ảnh."""
    cells = table.find_all(["td", "th"])
    with_img = sum(1 for c in cells if c.find("img"))
    return bool(cells) and with_img * 2 >= len(cells)


def _span(cell, name):
    try:
        return max(1, min(int(cell.get(name, 1)), 50))
    except (TypeError, ValueError):
        return 1


def html_table_rows(table):
    """<table> (BeautifulSoup) -> lưới hàng/cột. Ô rowspan được điền lặp xuống các hàng dưới, nên mỗi hàng
    tự đủ nghĩa (vd. tên đơn vị gộp nhiều hàng được ghi ở từng hàng). Ô colspan chỉ ghi ở cột đầu."""
    rows = []
    pending = {}  # cột -> (số hàng còn lại, chữ) do rowspan của hàng trên
    for tr in table.find_all("tr"):
        if tr.find_parent("table") is not table:  # bỏ hàng của bảng lồng bên trong
            continue
        row, col = [], 0
        cells = [c for c in tr.find_all(["td", "th"]) if c.find_parent("tr") is tr]
        it = iter(cells)
        cell = next(it, None)
        while cell is not None or any(c >= col for c in pending):
            if col in pending:
                left, text = pending[col]
                row.append(text)
                if left > 1:
                    pending[col] = (left - 1, text)
                else:
                    del pending[col]
                col += 1
                continue
            if cell is None:  # hàng thiếu ô nhưng cột sau còn rowspan từ hàng trên
                row.append("")
                col += 1
                continue
            text = _cell_text(cell)
            rs, cs = _span(cell, "rowspan"), _span(cell, "colspan")
            for j in range(cs):
                v = text if j == 0 else ""  # colspan: chữ ở ô đầu, các ô gộp còn lại để trống
                row.append(v)
                if rs > 1:
                    pending[col] = (rs - 1, v)
                col += 1
            cell = next(it, None)
        rows.append(row)
    return rows


def html_table_to_markdown(table):
    return rows_to_markdown(html_table_rows(table))
