"""Cắt bài viết thành các đoạn (chunk) ~300–500 từ, chồng lấn ~50 từ.

Từ bản 3: bảng (dạng Markdown) được cắt riêng theo hàng và luôn kèm hàng tiêu đề cột; nội dung file
đính kèm (PDF/DOCX) được cắt thành các đoạn riêng, gắn với bài gốc và ghi tên file nguồn.

Thường không cần chạy riêng: `python rag/index.py` (hoặc update.py) tự cắt đoạn các bài mới/đã sửa.
Chạy riêng để xem thống kê:  python rag/chunk.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402


def split_long_paragraph(para, max_words):
    """Đoạn văn quá dài thì tách theo câu, gom lại sao cho mỗi phần <= max_words."""
    sentences = re.split(r"(?<=[.!?…])\s+", para)
    parts, cur = [], []
    for s in sentences:
        n = len(s.split())
        if cur and len(" ".join(cur).split()) + n > max_words:
            parts.append(" ".join(cur))
            cur = []
        if n > max_words:  # câu siêu dài (hiếm) -> cắt cứng theo từ
            words = s.split()
            for i in range(0, len(words), max_words):
                parts.append(" ".join(words[i:i + max_words]))
            continue
        cur.append(s)
    if cur:
        parts.append(" ".join(cur))
    return parts


def chunk_text(text, size=None, overlap=None, max_words=500):
    """Gom các đoạn văn liên tiếp đến khi đạt ~size từ; chunk sau bắt đầu bằng
    `overlap` từ cuối của chunk trước để không mất ngữ cảnh ở ranh giới."""
    size = size or config.CHUNK_SIZE
    overlap = config.CHUNK_OVERLAP if overlap is None else overlap

    units = []
    for para in text.split("\n"):
        para = para.strip()
        if not para:
            continue
        units.extend(split_long_paragraph(para, max_words - overlap) if len(para.split()) > max_words - overlap else [para])

    chunks, cur, cur_words = [], [], 0
    for u in units:
        n = len(u.split())
        if cur and (cur_words + n > max_words or cur_words >= size):
            chunks.append("\n".join(cur))
            tail = " ".join(chunks[-1].split()[-overlap:]) if overlap else ""
            cur, cur_words = ([tail] if tail else []), len(tail.split())
        cur.append(u)
        cur_words += n
    if cur:
        last = "\n".join(cur)
        # Chunk cuối quá ngắn thì nhập vào chunk trước (nếu không vượt quá nhiều)
        if chunks and len(last.split()) - overlap < 100 and len(chunks[-1].split()) + len(last.split()) - overlap <= max_words + 100:
            extra = " ".join(last.split()[overlap:])
            chunks[-1] = chunks[-1] + "\n" + extra
        else:
            chunks.append(last)
    return chunks


def chunker_version():
    """Phiên bản + tham số của bộ cắt đoạn. Đổi giá trị nào thì các bài tự được cắt lại ở lần
    `python rag/index.py` sau (đoạn có nội dung y hệt vẫn giữ embedding cũ)."""
    return f"v3:{config.CHUNK_SIZE}:{config.CHUNK_OVERLAP}:{config.TABLE_CHUNK_WORDS}"


def is_table_line(line):
    return line.startswith("|") and line.endswith("|")


def split_blocks(text):
    """Tách văn bản thành phần chữ thường và các bảng Markdown.
    Trả về (các dòng chữ thường, [(chú thích, [dòng bảng])]). Chú thích = 1–3 dòng ngắn ngay trên bảng
    (tên bảng, tên đơn vị...), để đoạn bảng tự đủ nghĩa khi đứng riêng."""
    lines = [ln.strip() for ln in text.split("\n")]
    plain, tables = [], []
    i = 0
    while i < len(lines):
        if is_table_line(lines[i]):
            j = i
            while j < len(lines) and is_table_line(lines[j]):
                j += 1
            block = lines[i:j]
            if len(block) >= 3:  # tiêu đề + dòng |---| + ít nhất 1 hàng
                cap, words = [], 0
                for prev in reversed(plain[-3:]):
                    if words + len(prev.split()) > 40:
                        break
                    cap.insert(0, prev)
                    words += len(prev.split())
                tables.append(("\n".join(cap), block))
            else:
                plain.extend(block)
            i = j
        else:
            if lines[i]:
                plain.append(lines[i])
            i += 1
    return plain, tables


def chunk_table(caption, block, max_words=None):
    """Cắt bảng theo hàng; mỗi đoạn = chú thích + hàng tiêu đề cột + các hàng (tổng <= max_words)."""
    max_words = max_words or config.TABLE_CHUNK_WORDS
    head = block[:2]
    prefix = ([caption] if caption else []) + head
    base = sum(len(x.split()) for x in prefix)
    out, cur, n = [], [], base
    for row in block[2:]:
        w = len(row.split())
        if cur and n + w > max_words:
            out.append("\n".join(prefix + cur))
            cur, n = [], base
        cur.append(row)
        n += w
    if cur:
        out.append("\n".join(prefix + cur))
    return out


def embed_text(chunk):
    """Văn bản dùng để embed / BM25 / rerank: ghép tiêu đề và ngày vào đầu (và tên file nếu là
    nội dung file đính kèm)."""
    head = f"[{chunk['title']}] ({chunk['date']})"
    if chunk.get("source_name"):
        head += f"\nTệp đính kèm: {chunk['source_name']}"
    return f"{head}\n{chunk['text']}"


def _pieces(text):
    """Văn bản -> [(kind, text)]: các đoạn chữ thường rồi đến các đoạn bảng."""
    plain, tables = split_blocks(text)
    out = [("text", t) for t in chunk_text("\n".join(plain))] if plain else []
    for cap, block in tables:
        out += [("table", t) for t in chunk_table(cap, block)]
    return out


def make_chunks(article):
    """Cắt 1 bài -> danh sách chunk kèm metadata.
    Thứ tự: đoạn chữ của bài, đoạn bảng của bài, rồi nội dung từng file đính kèm đọc được
    (article['attachment_docs'] = [{url, name, text}], do store.articles_to_chunk điền)."""
    pieces = [(k, t, None) for k, t in _pieces(article.get("text") or "")]
    for doc in article.get("attachment_docs") or []:
        pieces += [("attachment" if k == "text" else "table", t, doc) for k, t in _pieces(doc.get("text") or "")]
    if not pieces and article.get("title"):  # bài chỉ có ảnh/file không đọc được: vẫn tìm được theo tiêu đề
        pieces = [("text", article["title"], None)]
    out = []
    for i, (kind, t, doc) in enumerate(pieces):
        c = {"chunk_id": f"{article['id']}#{i}", "article_id": article["id"], "title": article.get("title", ""),
             "date": article.get("date"), "url": article.get("url"), "chunk_index": i, "text": t, "kind": kind,
             "source_name": doc["name"] if doc else None, "source_url": doc["url"] if doc else None}
        c["embed_text"] = embed_text(c)
        out.append(c)
    return out


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from rag import store
    conn = store.connect(readonly=True)
    sizes, n_art = [], 0
    kinds = {}
    for a in store.articles_to_chunk(conn, all_=True):
        n_art += 1
        for c in make_chunks(a):
            sizes.append(len(c["text"].split()))
            kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    if not sizes:
        print("Chưa có bài nào. Chạy: python update.py")
        return
    print(f"{n_art} bài -> {len(sizes)} chunk | số từ/chunk: min {min(sizes)}, TB {sum(sizes) // len(sizes)}, "
          f"max {max(sizes)} (CHUNK_SIZE={config.CHUNK_SIZE}, OVERLAP={config.CHUNK_OVERLAP})")
    print("Theo loại: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
    pending = len(store.articles_to_chunk(conn, version=chunker_version()))
    print(f"{pending} bài mới/đã sửa chưa được cắt đoạn -> chạy python rag/index.py")


if __name__ == "__main__":
    main()
