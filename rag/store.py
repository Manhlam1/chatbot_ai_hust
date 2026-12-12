"""Kho dữ liệu SQLite: bài viết, đoạn (chunk), embedding và chỉ mục BM25 (FTS5) trong MỘT file.

Vì sao SQLite thay cho JSONL + numpy:
- Cập nhật tăng dần: thêm/sửa 1 bài chỉ ghi các dòng liên quan, không phải ghi lại cả file.
- BM25 bằng FTS5 (chỉ mục ngược trên đĩa): không phải dựng lại cả chỉ mục trong RAM mỗi lần khởi động,
  chỉ lấy ứng viên khớp từ khoá -> tìm kiếm vẫn nhanh khi có hàng chục nghìn đoạn.
- Giao dịch (transaction) + WAL: web server vẫn đọc được trong lúc lượt cập nhật đang ghi.

Bảng:
  articles(id, url, title, date, category, categories[json], text, attachments[json], crawled_at,
           content_hash, chunked_hash)
  chunks(id INTEGER PK, chunk_id, article_id, chunk_index, text, embed_text, text_hash,
         embedding BLOB float32, embed_model, kind[text|table|attachment], source_name, source_url)
  attachments(url PK, article_id, name, ext, status, text, pages, bytes, text_hash, error, fetched_at)
  fts_<tokenizer>(tokens)   rowid = chunks.id ; mỗi cách tách từ một bảng FTS (để so sánh trong eval)
  meta(key, value)          index_version, ...
"""
import hashlib
import json
import sqlite3
import sys
import threading
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote, urlparse

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id           TEXT PRIMARY KEY,
    url          TEXT NOT NULL,
    title        TEXT NOT NULL DEFAULT '',
    date         TEXT,
    category     TEXT,
    categories   TEXT NOT NULL DEFAULT '[]',
    text         TEXT NOT NULL DEFAULT '',
    attachments  TEXT NOT NULL DEFAULT '[]',
    crawled_at   TEXT,
    content_hash TEXT,
    chunked_hash TEXT
);
CREATE INDEX IF NOT EXISTS idx_articles_date ON articles(date);

CREATE TABLE IF NOT EXISTS chunks (
    id          INTEGER PRIMARY KEY,
    chunk_id    TEXT NOT NULL UNIQUE,
    article_id  TEXT NOT NULL REFERENCES articles(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    text        TEXT NOT NULL,
    embed_text  TEXT NOT NULL,
    text_hash   TEXT NOT NULL,
    embedding   BLOB,
    embed_model TEXT
);
CREATE INDEX IF NOT EXISTS idx_chunks_article ON chunks(article_id);
CREATE INDEX IF NOT EXISTS idx_chunks_noemb ON chunks(embed_model);

CREATE TABLE IF NOT EXISTS attachments (
    url         TEXT PRIMARY KEY,
    article_id  TEXT NOT NULL,          -- bài đầu tiên có link tới file (file có thể dùng chung)
    name        TEXT,
    ext         TEXT,
    status      TEXT NOT NULL,          -- ok | no_text | unsupported | too_large | skipped | error
    text        TEXT NOT NULL DEFAULT '',
    pages       INTEGER,
    bytes       INTEGER,
    text_hash   TEXT,
    error       TEXT,
    fetched_at  TEXT
);

CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
"""

# Cột thêm ở bản 3 (DB cũ được bổ sung tự động khi mở để ghi)
CHUNK_EXTRA_COLUMNS = {"kind": "TEXT NOT NULL DEFAULT 'text'", "source_name": "TEXT", "source_url": "TEXT"}

TOKENIZERS = ("syllable", "word", "word+syllable")
_WRITE_LOCK = threading.Lock()  # trong cùng 1 tiến trình, chỉ 1 luồng ghi tại một thời điểm


def sha1(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def connect(path=None, readonly=False):
    """Mở kết nối SQLite. Mỗi luồng nên dùng kết nối riêng (mở rất rẻ)."""
    path = Path(path or config.DB_PATH)
    if readonly:  # chỉ đọc: không tạo bảng (nhưng vẫn mở thường để dùng chung file WAL với tiến trình ghi)
        if not path.exists():
            raise FileNotFoundError(f"Chưa có cơ sở dữ liệu {path}. Chạy: python update.py")
        conn = sqlite3.connect(path, timeout=30, check_same_thread=False)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(path, timeout=60, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")  # người đọc không bị chặn khi đang ghi
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA journal_size_limit=67108864")  # file WAL không phình quá 64MB sau checkpoint
        conn.executescript(SCHEMA)
        have = {r[1] for r in conn.execute("PRAGMA table_info(chunks)")}
        for col, decl in CHUNK_EXTRA_COLUMNS.items():
            if col not in have:
                conn.execute(f"ALTER TABLE chunks ADD COLUMN {col} {decl}")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def reader(path=None):
    """Kết nối chỉ đọc, tự đóng khi xong. (Lưu ý: `with sqlite3.connect()` KHÔNG tự đóng kết nối.)"""
    conn = connect(path, readonly=True)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def writer(path=None):
    """Kết nối để ghi, tự commit (hoặc rollback nếu lỗi) và đóng."""
    with _WRITE_LOCK:
        conn = connect(path)
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()


# ---------------------------------------------------------------- meta
def get_meta(conn, key, default=None):
    row = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def set_meta(conn, key, value):
    conn.execute("INSERT INTO meta(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                 (key, str(value)))


def index_version(conn):
    """Số hiệu chỉ mục, tăng mỗi khi dữ liệu tìm kiếm thay đổi -> web server biết để nạp lại."""
    return int(get_meta(conn, "index_version", 0))


def bump_index_version(conn):
    set_meta(conn, "index_version", index_version(conn) + 1)


# ---------------------------------------------------------------- articles
def _content_hash(rec):
    return sha1(f"{rec.get('title', '')}\n{rec.get('date', '')}\n{rec.get('text', '')}")


def _row_to_article(row):
    a = dict(row)
    a["categories"] = json.loads(a.get("categories") or "[]")
    a["attachments"] = json.loads(a.get("attachments") or "[]")
    return a


def article_ids(conn):
    return {r[0] for r in conn.execute("SELECT id FROM articles")}


def get_article(conn, aid):
    row = conn.execute("SELECT * FROM articles WHERE id=?", (aid,)).fetchone()
    return _row_to_article(row) if row else None


def count_in_category(conn, name):
    """Số bài đã có của 1 chuyên mục (một bài có thể thuộc nhiều chuyên mục)."""
    return conn.execute("SELECT COUNT(*) FROM articles, json_each(articles.categories) "
                        "WHERE json_each.value = ?", (name,)).fetchone()[0]


def add_category(conn, aid, name):
    """Ghi thêm chuyên mục cho bài đã có. Trả về True nếu có thay đổi."""
    a = get_article(conn, aid)
    if a is None or name in a["categories"]:
        return False
    conn.execute("UPDATE articles SET categories=? WHERE id=?",
                 (json.dumps(a["categories"] + [name], ensure_ascii=False), aid))
    return True


def upsert_article(conn, rec):
    """Thêm hoặc cập nhật 1 bài. Trả về 'new' | 'updated' | 'same'.
    Giữ lại url và danh sách chuyên mục cũ khi bài đã có (cùng bài đăng ở nhiều chuyên mục)."""
    old = get_article(conn, rec["id"])
    h = _content_hash(rec)
    cats = list(dict.fromkeys((old["categories"] if old else []) + rec.get("categories", [rec.get("category")])))
    cats = [c for c in cats if c]
    if old is None:
        conn.execute(
            "INSERT INTO articles(id, url, title, date, category, categories, text, attachments, crawled_at, "
            "content_hash) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (rec["id"], rec["url"], rec.get("title", ""), rec.get("date"), rec.get("category"),
             json.dumps(cats, ensure_ascii=False), rec.get("text", ""),
             json.dumps(rec.get("attachments", []), ensure_ascii=False), rec.get("crawled_at"), h))
        return "new"
    conn.execute(
        "UPDATE articles SET title=?, date=?, categories=?, text=?, attachments=?, crawled_at=?, content_hash=? "
        "WHERE id=?",
        (rec.get("title", ""), rec.get("date"), json.dumps(cats, ensure_ascii=False), rec.get("text", ""),
         json.dumps(rec.get("attachments", []), ensure_ascii=False), rec.get("crawled_at"), h, rec["id"]))
    return "same" if old["content_hash"] == h else "updated"


def chunk_signature(content_hash, att_hashes, version):
    """Dấu vân tay đầu vào của bước cắt đoạn: nội dung bài + nội dung các file đính kèm đọc được
    + phiên bản/tham số bộ cắt. Đổi bất kỳ thứ gì trong đó thì bài được cắt đoạn lại."""
    return sha1(f"{version}|{content_hash}|" + "|".join(att_hashes))


def articles_to_chunk(conn, all_=False, version=""):
    """Bài cần cắt đoạn (mới, sửa nội dung, có thêm file đính kèm đọc được, hoặc đổi bộ cắt).
    Mỗi bài trả về kèm 'attachment_docs' (các file đọc được) và '_sig' (ghi lại sau khi cắt)."""
    ok = {r[0]: r[1] for r in conn.execute("SELECT url, text_hash FROM attachments WHERE status='ok'")}
    todo = []
    for r in conn.execute("SELECT id, content_hash, chunked_hash, attachments FROM articles"):
        urls = list(dict.fromkeys(u for u in json.loads(r["attachments"] or "[]") if u in ok))
        sig = chunk_signature(r["content_hash"], [f"{u}:{ok[u]}" for u in urls], version)
        if all_ or r["chunked_hash"] != sig:
            todo.append((r["id"], sig, urls))
    out = []
    for aid, sig, urls in todo:
        a = get_article(conn, aid)
        a["_sig"] = sig
        docs = {}
        if urls:
            docs = {d["url"]: dict(d) for d in conn.execute(
                f"SELECT url, name, text FROM attachments WHERE url IN ({','.join('?' * len(urls))})", urls)}
        a["attachment_docs"] = [docs[u] for u in urls if u in docs]
        out.append(a)
    return out


def list_articles(conn, q=None, category=None, date_from=None, date_to=None, limit=20, offset=0):
    where, args = [], []
    if q:
        where.append("(title LIKE ? OR text LIKE ?)")
        args += [f"%{q}%", f"%{q}%"]
    if category:
        where.append("EXISTS (SELECT 1 FROM json_each(articles.categories) WHERE json_each.value = ?)")
        args.append(category)
    if date_from:
        where.append("date >= ?")
        args.append(date_from)
    if date_to:
        where.append("date <= ?")
        args.append(date_to)
    w = (" WHERE " + " AND ".join(where)) if where else ""
    total = conn.execute(f"SELECT COUNT(*) FROM articles{w}", args).fetchone()[0]
    rows = conn.execute(f"SELECT id, url, title, date, categories, substr(text, 1, 300) AS snippet, "
                        f"length(text) AS n_chars FROM articles{w} ORDER BY date DESC, id DESC LIMIT ? OFFSET ?",
                        args + [limit, offset]).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        d["categories"] = json.loads(d["categories"] or "[]")
        items.append(d)
    return total, items


def category_counts(conn):
    return [(r[0], r[1]) for r in conn.execute(
        "SELECT json_each.value, COUNT(*) FROM articles, json_each(articles.categories) "
        "GROUP BY json_each.value ORDER BY COUNT(*) DESC")]


def stats(conn):
    s = {
        "articles": conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0],
        "chunks": conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0],
        "embedded": conn.execute("SELECT COUNT(*) FROM chunks WHERE embedding IS NOT NULL").fetchone()[0],
        "index_version": index_version(conn),
        "embed_model": get_meta(conn, "embed_model"),
    }
    row = conn.execute("SELECT MIN(date), MAX(date) FROM articles").fetchone()
    s["date_min"], s["date_max"] = row[0], row[1]
    s["chunks_by_kind"] = dict(conn.execute("SELECT kind, COUNT(*) FROM chunks GROUP BY kind").fetchall())
    s["attachments"] = attachment_stats(conn)
    return s


# ---------------------------------------------------------------- file đính kèm
def attachments_todo(conn, retry_errors=False, retry_doc=False):
    """[(article_id, url)] các file đính kèm chưa xử lý (mỗi url 1 lần), bài mới trước.
    retry_errors: thử lại file lỗi lần trước; retry_doc: đọc lại file .doc từng bị bỏ qua (máy đã có LibreOffice)."""
    done = {r[0]: r[1] for r in conn.execute("SELECT url, status FROM attachments")}
    old_doc = {r[0] for r in conn.execute("SELECT url FROM attachments WHERE status='unsupported' AND ext='.doc'")}
    out, seen = [], set()
    for aid, att in conn.execute("SELECT id, attachments FROM articles ORDER BY date DESC, id"):
        for u in json.loads(att or "[]"):
            if u in seen:
                continue
            seen.add(u)
            st = done.get(u)
            if st is None or (retry_errors and st == "error") or (retry_doc and u in old_doc):
                out.append((aid, u))
    return out


def upsert_attachment(conn, rec):
    text = rec.get("text") or ""
    conn.execute(
        "INSERT INTO attachments(url, article_id, name, ext, status, text, pages, bytes, text_hash, error, fetched_at) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET article_id=excluded.article_id, "
        "name=excluded.name, ext=excluded.ext, status=excluded.status, text=excluded.text, pages=excluded.pages, "
        "bytes=excluded.bytes, text_hash=excluded.text_hash, error=excluded.error, fetched_at=excluded.fetched_at",
        (rec["url"], rec["article_id"], rec.get("name"), rec.get("ext"), rec["status"], text, rec.get("pages"),
         rec.get("bytes"), sha1(text) if text else None, rec.get("error"), rec.get("fetched_at")))


def attachments_of(conn, urls):
    """Trạng thái các file đính kèm (theo thứ tự urls); file chưa xử lý có status 'pending'."""
    if not urls:
        return []
    rows = {r["url"]: dict(r) for r in conn.execute(
        f"SELECT url, name, ext, status, pages, bytes, error, length(text) AS n_chars FROM attachments "
        f"WHERE url IN ({','.join('?' * len(urls))})", list(urls))}
    return [rows.get(u) or {"url": u, "name": unquote(Path(urlparse(u).path).name), "status": "pending"}
            for u in urls]


def attachment_stats(conn):
    by = dict(conn.execute("SELECT status, COUNT(*) FROM attachments GROUP BY status").fetchall())
    total = len({u for (att,) in conn.execute("SELECT attachments FROM articles") for u in json.loads(att or "[]")})
    return {"total": total, "processed": sum(by.values()), "by_status": by}


# ---------------------------------------------------------------- chunks + FTS
def fts_table(tokenizer):
    if tokenizer not in TOKENIZERS:
        raise ValueError(f"BM25_TOKENIZER không hợp lệ: {tokenizer} (chọn {' | '.join(TOKENIZERS)})")
    return "fts_" + tokenizer.replace("+", "_")


def has_fts(conn, tokenizer):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE name=?", (fts_table(tokenizer),)).fetchone() is not None


def ensure_fts(conn, tokenizer):
    """Tạo bảng FTS5 cho 1 cách tách từ. Token được tách sẵn bằng Python (pyvi) rồi nối bằng dấu cách,
    nên FTS5 chỉ cần tách theo khoảng trắng; tokenchars '_' giữ nguyên từ ghép 'giảng_viên'.
    Dạng contentless (content=''): chỉ lưu chỉ mục ngược, không lưu lại chuỗi token -> DB nhỏ hơn nhiều.
    contentless_delete=1 (SQLite >= 3.43) cho phép DELETE bình thường; SQLite cũ hơn thì dùng bảng thường."""
    if has_fts(conn, tokenizer):
        return
    tok = "tokenize=\"unicode61 remove_diacritics 0 tokenchars '_'\""
    try:
        conn.execute(f"CREATE VIRTUAL TABLE {fts_table(tokenizer)} USING fts5("
                     f"tokens, content='', contentless_delete=1, {tok})")
    except sqlite3.OperationalError:
        conn.execute(f"CREATE VIRTUAL TABLE {fts_table(tokenizer)} USING fts5(tokens, {tok})")


def drop_fts(conn):
    for t in TOKENIZERS:
        conn.execute(f"DROP TABLE IF EXISTS {fts_table(t)}")


def fts_tables(conn):
    return [t for t in TOKENIZERS if has_fts(conn, t)]


def replace_chunks(conn, article, chunks, tokens_by_tokenizer):
    """Thay toàn bộ đoạn của 1 bài. Đoạn có nội dung y hệt lần trước được giữ lại embedding.
    tokens_by_tokenizer: {tokenizer: [chuỗi token của từng chunk]}"""
    old = conn.execute("SELECT id, text_hash, embedding, embed_model FROM chunks WHERE article_id=?",
                       (article["id"],)).fetchall()
    reuse = {r["text_hash"]: (r["embedding"], r["embed_model"]) for r in old if r["embedding"] is not None}
    for t in fts_tables(conn):
        conn.executemany(f"DELETE FROM {fts_table(t)} WHERE rowid=?", [(r["id"],) for r in old])
    conn.execute("DELETE FROM chunks WHERE article_id=?", (article["id"],))
    for i, c in enumerate(chunks):
        h = sha1(c["embed_text"])
        emb, model = reuse.get(h, (None, None))
        cur = conn.execute(
            "INSERT INTO chunks(chunk_id, article_id, chunk_index, text, embed_text, text_hash, embedding, "
            "embed_model, kind, source_name, source_url) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (c["chunk_id"], article["id"], c["chunk_index"], c["text"], c["embed_text"], h, emb, model,
             c.get("kind", "text"), c.get("source_name"), c.get("source_url")))
        for t, toks in tokens_by_tokenizer.items():
            conn.execute(f"INSERT INTO {fts_table(t)}(rowid, tokens) VALUES(?, ?)", (cur.lastrowid, toks[i]))
    if article.get("_sig"):
        conn.execute("UPDATE articles SET chunked_hash=? WHERE id=?", (article["_sig"], article["id"]))
    else:
        conn.execute("UPDATE articles SET chunked_hash=content_hash WHERE id=?", (article["id"],))


def chunks_to_embed(conn, model, limit=None):
    sql = "SELECT id, embed_text, text_hash FROM chunks WHERE embedding IS NULL OR embed_model IS NOT ? ORDER BY id"
    if limit:
        sql += f" LIMIT {int(limit)}"
    return conn.execute(sql, (model,)).fetchall()


def set_embeddings(conn, ids, vecs, model):
    conn.executemany("UPDATE chunks SET embedding=?, embed_model=? WHERE id=?",
                     [(np.asarray(v, dtype=np.float32).tobytes(), model, int(i)) for i, v in zip(ids, vecs)])


def clear_embeddings(conn):
    conn.execute("UPDATE chunks SET embedding=NULL, embed_model=NULL")


def get_chunks(conn, ids):
    """Đọc đầy đủ các đoạn theo id (kèm metadata bài). Giữ đúng thứ tự ids."""
    ids = [int(i) for i in ids]
    if not ids:
        return []
    out = {}
    for start in range(0, len(ids), 500):  # giới hạn số tham số của SQLite
        part = ids[start:start + 500]
        q = ",".join("?" * len(part))
        for r in conn.execute(
                f"SELECT c.id, c.chunk_id, c.article_id, c.chunk_index, c.text, c.embed_text, "
                f"c.kind, c.source_name, c.source_url, a.title, a.date, a.url, a.category, a.categories "
                f"FROM chunks c JOIN articles a ON a.id = c.article_id WHERE c.id IN ({q})", part):
            d = dict(r)
            d["categories"] = json.loads(d["categories"] or "[]")
            out[d["id"]] = d
    return [out[i] for i in ids if i in out]


def load_vector_index(conn, model):
    """Nạp toàn bộ vector + metadata nhẹ (không có text) để tìm kiếm trong RAM.
    100k đoạn x 384 chiều float32 ~ 150MB; text chỉ đọc từ DB cho vài chục ứng viên."""
    rows = conn.execute(
        "SELECT c.id, c.article_id, c.embedding, a.date, a.categories FROM chunks c "
        "JOIN articles a ON a.id = c.article_id WHERE c.embed_model = ? AND c.embedding IS NOT NULL "
        "ORDER BY c.id", (model,)).fetchall()
    ids = np.fromiter((r[0] for r in rows), dtype=np.int64, count=len(rows))
    if rows:
        vecs = np.frombuffer(b"".join(r[2] for r in rows), dtype=np.float32).reshape(len(rows), -1).copy()
    else:
        vecs = np.zeros((0, 0), dtype=np.float32)
    meta = {
        "article_id": [r[1] for r in rows],
        "date": np.array([r[3] or "" for r in rows], dtype=object),
        "categories": [frozenset(json.loads(r[4] or "[]")) for r in rows],
    }
    return ids, vecs, meta


def fts_search(conn, tokenizer, tokens, limit):
    """BM25 qua FTS5. Trả về [(chunk id, điểm)], điểm càng cao càng khớp.
    (bm25() của FTS5 trả số âm: càng nhỏ càng tốt -> đổi dấu.)"""
    toks = list(dict.fromkeys(t for t in tokens if t))
    if not toks:
        return []
    match = " OR ".join('"' + t.replace('"', '""') + '"' for t in toks)
    table = fts_table(tokenizer)
    rows = conn.execute(f"SELECT rowid, bm25({table}) FROM {table} WHERE {table} MATCH ? "
                        f"ORDER BY bm25({table}) LIMIT ?", (match, int(limit))).fetchall()
    return [(r[0], -r[1]) for r in rows]


# ---------------------------------------------------------------- xuất / nhập JSONL
def export_jsonl(conn, path=None):
    path = Path(path or config.RAW_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    n = 0
    with tmp.open("w", encoding="utf-8") as f:
        for r in conn.execute("SELECT * FROM articles ORDER BY date DESC, id"):
            a = _row_to_article(r)
            for k in ("content_hash", "chunked_hash"):
                a.pop(k, None)
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
            n += 1
    tmp.replace(path)
    return n
