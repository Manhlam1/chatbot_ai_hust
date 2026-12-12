"""Tải và đọc nội dung file đính kèm của bài viết (PDF, DOCX; DOC nếu máy có LibreOffice).

Nhiều thông báo trên hust.edu.vn chỉ có vài dòng giới thiệu, nội dung chính (chỉ tiêu tuyển dụng,
danh sách, lịch, điều kiện...) nằm trong file PDF/Word đính kèm. Module này trích chữ và bảng
(giữ dạng bảng Markdown) từ các file đó, lưu vào bảng `attachments`; bước cắt đoạn sẽ đưa chúng
vào chỉ mục như các đoạn của bài gốc.

    python crawler/attachments.py                 # xử lý file đính kèm chưa có trong DB
    python crawler/attachments.py --retry-errors  # thử lại các file lỗi mạng lần trước
    python crawler/attachments.py --stats         # thống kê theo trạng thái

Trạng thái mỗi file: ok | no_text (PDF scan / font không đọc được, cần OCR) | unsupported (định dạng
chưa hỗ trợ) | too_large | skipped (ngoài tên miền cho phép) | error (lỗi mạng / file hỏng).
Mỗi URL chỉ tải 1 lần; file không đổi thì lần cập nhật sau không tải lại.
"""
import argparse
import io
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from crawler.tables import fill_merged, join_lines, normalize_rows, rows_to_markdown  # noqa: E402
from rag import store  # noqa: E402


class Unsupported(Exception):
    pass


class TooLarge(Exception):
    pass


# ------------------------------------------------------------------ tiện ích
def file_name(url):
    return unquote(Path(urlparse(url).path).name) or url


def file_ext(url):
    return Path(urlparse(url).path).suffix.lower()


def allowed_host(url):
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in config.ATTACHMENT_HOSTS)


# Quốc hiệu, tiêu ngữ, đường kẻ: có ở mọi văn bản hành chính, chỉ làm nhiễu tìm kiếm
_BOILER = re.compile(
    r"CỘNG\s+H\w{1,3}\s+XÃ\s+HỘI\s+CHỦ\s+NGHĨA\s+VIỆT\s+NAM|Độc\s+lập\s*[-–—]\s*Tự\s+do\s*[-–—]\s*Hạnh\s+phúc|"
    r"[-–—_=.·•]{4,}", re.I)
_CID = re.compile(r"\(cid:\d+\)")


def clean_text(text):
    """Bỏ quốc hiệu/tiêu ngữ, ký tự lỗi font; gộp khoảng trắng; bỏ dòng rỗng."""
    lines = []
    for ln in (text or "").replace("\xa0", " ").split("\n"):
        if ln.lstrip().startswith("|"):  # dòng bảng Markdown: giữ nguyên
            lines.append(ln.strip())
            continue
        ln = re.sub(r"\s+", " ", _CID.sub("", _BOILER.sub(" ", ln))).strip()
        if ln:
            lines.append(ln)
    return "\n".join(lines)


def unreadable(raw):
    """PDF dùng font cũ (TCVN3/VNI) không có bảng mã Unicode -> pdfminer trả về '(cid:123)'."""
    n_cid = len(_CID.findall(raw))
    return n_cid > 50 and n_cid > 0.2 * max(1, len(raw.split()))


def cap_words(text, max_words):
    """Giới hạn số từ, cắt theo dòng để không làm vỡ hàng của bảng."""
    out, n = [], 0
    for ln in text.split("\n"):
        w = len(ln.split())
        if n + w > max_words and out:
            break
        out.append(ln)
        n += w
    return "\n".join(out), n >= max_words


def _flat(rows):
    """Bảng không đạt chuẩn bảng dữ liệu (vd. 1 cột) -> các dòng văn bản."""
    return "\n".join(" ".join(c for c in r if c) for r in normalize_rows(rows))


# ------------------------------------------------------------------ đọc PDF
def parse_pdf(data, max_pages=None):
    """Trả về (text, số trang). Bảng được nhận diện theo đường kẻ và chèn đúng vị trí dạng Markdown;
    chữ nằm trong vùng bảng không bị lặp lại ở phần văn bản."""
    import pdfplumber
    max_pages = max_pages or config.ATTACHMENT_MAX_PAGES
    out = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        n_pages = len(pdf.pages)
        for page in pdf.pages[:max_pages]:
            try:
                tables = sorted(page.find_tables(), key=lambda t: t.bbox[1])
            except Exception:  # trang lỗi cấu trúc: vẫn lấy được chữ
                tables = []
            boxes = [t.bbox for t in tables]

            def in_tables(o, boxes=boxes):
                cx, cy = (o["x0"] + o["x1"]) / 2, (o["top"] + o["bottom"]) / 2
                return any(b[0] <= cx <= b[2] and b[1] <= cy <= b[3] for b in boxes)

            def band(y0, y1, page=page, in_tables=in_tables):
                p = page.filter(lambda o: "top" in o and y0 <= (o["top"] + o["bottom"]) / 2 < y1
                                and not in_tables(o))
                return p.extract_text() or ""

            cur = 0
            for t in tables:
                out.append(band(cur, t.bbox[1]))
                rows = fill_merged(t.extract())
                out.append(rows_to_markdown(rows) or _flat(rows))
                cur = t.bbox[3]
            out.append(band(cur, float(page.height) + 1) if tables else (page.extract_text() or ""))
    raw = "\n".join(out)
    if unreadable(raw):
        return "", n_pages
    return clean_text(raw), n_pages


# ------------------------------------------------------------------ đọc DOCX / DOC
def parse_docx(data):
    """Đọc đoạn văn và bảng theo đúng thứ tự trong file Word. Trả về (text, None)."""
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    try:
        d = docx.Document(io.BytesIO(data))
    except Exception as e:  # file .docx thật ra là định dạng khác / hỏng
        raise ValueError(f"không đọc được DOCX: {e}") from e
    out = []
    for el in d.element.body.iterchildren():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "p":
            t = Paragraph(el, d).text.strip()
            if t:
                out.append(t)
        elif tag == "tbl":
            rows = []
            for r in Table(el, d).rows:
                cells, prev = [], None
                for c in r.cells:  # ô gộp ngang được python-docx trả về lặp lại -> chỉ ghi 1 lần
                    cells.append("" if c._tc is prev else
                                 join_lines(x.text for x in c.paragraphs))
                    prev = c._tc
                rows.append(cells)
            out.append(rows_to_markdown(rows) or _flat(rows))
    return clean_text("\n".join(out)), None


def find_soffice():
    if config.SOFFICE_PATH:
        return config.SOFFICE_PATH if Path(config.SOFFICE_PATH).exists() else None
    for name in ("soffice", "libreoffice"):
        p = shutil.which(name)
        if p:
            return p
    for p in (r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
              "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if Path(p).exists():
            return p
    return None


def parse_doc(data):
    """File Word cũ (.doc): chuyển sang .docx bằng LibreOffice (nếu có) rồi đọc như DOCX."""
    soffice = find_soffice()
    if not soffice:
        raise Unsupported("file .doc cần LibreOffice (đặt SOFFICE_PATH hoặc cài LibreOffice)")
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "in.doc"
        src.write_bytes(data)
        subprocess.run([soffice, "--headless", "--convert-to", "docx", "--outdir", d, str(src)],
                       capture_output=True, timeout=180, check=False)
        dst = Path(d) / "in.docx"
        if not dst.exists():
            raise ValueError("LibreOffice không chuyển được file .doc")
        return parse_docx(dst.read_bytes())


PARSERS = {".pdf": lambda data: parse_pdf(data), ".docx": parse_docx, ".doc": parse_doc}


def parse_file(data, ext):
    if ext not in PARSERS:
        raise Unsupported(f"chưa hỗ trợ định dạng {ext or '(không rõ)'}")
    # Một số file .doc thật ra là .docx (và ngược lại): nhận diện theo nội dung
    if data[:4] == b"%PDF":
        ext = ".pdf"
    elif data[:2] == b"PK" and ext == ".doc":
        ext = ".docx"
    return PARSERS[ext](data)


# ------------------------------------------------------------------ tải
def download(session, url, max_bytes):
    time.sleep(random.uniform(config.CRAWL_DELAY_MIN, config.CRAWL_DELAY_MAX))
    with session.get(url, timeout=60, stream=True) as r:
        r.raise_for_status()
        size = int(r.headers.get("Content-Length") or 0)
        if size > max_bytes:
            raise TooLarge(f"{size / 2**20:.1f} MB")
        buf = io.BytesIO()
        for part in r.iter_content(256 * 1024):
            buf.write(part)
            if buf.tell() > max_bytes:
                raise TooLarge(f"> {max_bytes / 2**20:.0f} MB")
    return buf.getvalue()


def process_url(session, url):
    """Tải + đọc 1 file. Trả về bản ghi cho bảng attachments (không ném lỗi)."""
    rec = {"url": url, "name": file_name(url), "ext": file_ext(url), "text": "", "pages": None,
           "bytes": None, "error": None, "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S")}
    if not allowed_host(url):
        return rec | {"status": "skipped", "error": "ngoài ATTACHMENT_HOSTS"}
    if rec["ext"] not in PARSERS:
        return rec | {"status": "unsupported", "error": f"chưa hỗ trợ {rec['ext'] or 'định dạng này'}"}
    if rec["ext"] == ".doc" and not find_soffice():  # khỏi tải về khi biết chắc không đọc được
        return rec | {"status": "unsupported", "error": "file .doc cần LibreOffice"}
    try:
        data = download(session, url, int(config.ATTACHMENT_MAX_MB * 2**20))
        rec["bytes"] = len(data)
        text, pages = parse_file(data, rec["ext"])
    except TooLarge as e:
        return rec | {"status": "too_large", "error": str(e)}
    except Unsupported as e:
        return rec | {"status": "unsupported", "error": str(e)}
    except Exception as e:  # lỗi mạng, file hỏng...
        return rec | {"status": "error", "error": f"{type(e).__name__}: {e}"[:300]}
    text, capped = cap_words(text, config.ATTACHMENT_MAX_WORDS)
    rec.update(text=text, pages=pages)
    if capped:
        rec["error"] = f"chỉ lấy {config.ATTACHMENT_MAX_WORDS} từ đầu"
    if len(text.split()) < 15:
        return rec | {"status": "no_text", "error": "không có lớp chữ (bản scan?) – cần OCR"}
    return rec | {"status": "ok"}


def fetch_attachments(conn, session=None, log=print, retry_errors=False):
    """Xử lý mọi file đính kèm chưa có trong DB (và file lỗi lần trước nếu retry_errors).
    Trả về dict đếm theo trạng thái."""
    from crawler.crawl import make_session
    # Máy đã cài LibreOffice -> các file .doc từng bị bỏ qua được đọc lại tự động
    todo = store.attachments_todo(conn, retry_errors, retry_doc=find_soffice() is not None)
    cnt = {"processed": 0}
    if not todo:
        log("File đính kèm: không có file mới.")
        return cnt
    session = session or make_session()
    log(f"File đính kèm: {len(todo)} file cần xử lý")
    t0 = time.time()
    for i, (aid, url) in enumerate(todo, 1):
        rec = process_url(session, url)
        store.upsert_attachment(conn, rec | {"article_id": aid})
        conn.commit()
        cnt["processed"] += 1
        cnt[rec["status"]] = cnt.get(rec["status"], 0) + 1
        extra = f"{len(rec['text'].split()):6d} từ" if rec["status"] == "ok" else (rec["error"] or "")
        log(f"  [{i}/{len(todo)}] {rec['status']:11s} | {rec['name'][:55]} | {extra}")
    log(f"  => " + ", ".join(f"{v} {k}" for k, v in cnt.items() if k != "processed") +
        f" ({(time.time() - t0) / 60:.1f} phút)")
    return cnt


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Tải + đọc file đính kèm vào data/hust.db")
    ap.add_argument("--retry-errors", action="store_true", help="thử lại các file bị lỗi lần trước")
    ap.add_argument("--stats", action="store_true", help="chỉ in thống kê")
    args = ap.parse_args()
    if args.stats:
        with store.reader() as conn:
            print(json.dumps(store.attachment_stats(conn), ensure_ascii=False, indent=2))
        return
    with store.writer() as conn:
        fetch_attachments(conn, retry_errors=args.retry_errors)
    print("Tiếp theo: python rag/index.py  (cắt đoạn + embed nội dung file mới)")


if __name__ == "__main__":
    main()
