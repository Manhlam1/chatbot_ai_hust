"""Chỉ mục và tìm kiếm: embedding (vector) + BM25 (SQLite FTS5) -> hybrid -> rerank.

Dựng / cập nhật chỉ mục (tăng dần: chỉ cắt đoạn bài mới/đã sửa, chỉ embed đoạn chưa có vector):
    python rag/index.py
    python rag/index.py --rechunk      # ép cắt đoạn lại tất cả (đổi CHUNK_SIZE/OVERLAP thì đã tự cắt lại)
    python rag/index.py --full         # embed lại tất cả (sau khi đổi EMBED_MODEL)
Thử tìm kiếm:
    python rag/index.py --search "câu hỏi" [--mode bm25|vector|hybrid] [--category "..."] [--from 2026-10-01]
"""
import argparse
import math
import re
import sys
import threading
import time
from datetime import date
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402  (config đặt HF_HOME trước khi tải model)
from rag import store  # noqa: E402
from rag.chunk import chunker_version, make_chunks  # noqa: E402
from rag.vntok import tokenize  # noqa: E402

_MODEL_CACHE, _RERANKER_CACHE = {}, {}
_MODEL_LOCK = threading.Lock()  # model torch dùng chung giữa các luồng của web server


def get_model(name):
    with _MODEL_LOCK:
        if name not in _MODEL_CACHE:
            from sentence_transformers import SentenceTransformer  # import chậm, chỉ nạp khi cần
            _MODEL_CACHE[name] = SentenceTransformer(name, device="cpu")
        return _MODEL_CACHE[name]


def get_reranker(name):
    with _MODEL_LOCK:
        if name not in _RERANKER_CACHE:
            from sentence_transformers import CrossEncoder
            _RERANKER_CACHE[name] = CrossEncoder(name, device="cpu", max_length=512)
        return _RERANKER_CACHE[name]


def _prefix(model_name, kind):
    """Model e5 bắt buộc có tiền tố 'query: ' / 'passage: '. bge-m3 thì không cần."""
    return f"{kind}: " if "e5" in model_name.lower() else ""


def embed(texts, model_name, kind):
    model = get_model(model_name)
    texts = [_prefix(model_name, kind) + t for t in texts]
    with _MODEL_LOCK:
        return model.encode(texts, batch_size=config.EMBED_BATCH, normalize_embeddings=True,
                            show_progress_bar=False).astype(np.float32)


def rerank_scores(query, passages):
    model = get_reranker(config.RERANK_MODEL)
    with _MODEL_LOCK:
        return np.asarray(model.predict([(query, p) for p in passages], batch_size=16,
                                        show_progress_bar=False), dtype=np.float32)


# ======================================================================= dựng chỉ mục
def _fill_fts(conn, tokenizer, log=print):
    """Tạo và điền bảng FTS cho 1 cách tách từ từ toàn bộ đoạn đã có."""
    table = store.fts_table(tokenizer)
    conn.execute(f"DROP TABLE IF EXISTS {table}")
    store.ensure_fts(conn, tokenizer)
    rows = conn.execute("SELECT id, embed_text FROM chunks").fetchall()
    t0 = time.time()
    for i in range(0, len(rows), 500):
        part = rows[i:i + 500]
        conn.executemany(f"INSERT INTO {table}(rowid, tokens) VALUES(?, ?)",
                         [(r[0], " ".join(tokenize(r[1], tokenizer))) for r in part])
    log(f"Đã dựng bảng BM25 '{table}' cho {len(rows)} đoạn ({time.time() - t0:.0f}s)")


def build_index(full=False, rechunk=False, log=print, db_path=None):
    """Cập nhật chỉ mục tăng dần. Trả về dict tóm tắt."""
    model_name = config.EMBED_MODEL
    t0 = time.time()
    summary = {"articles_chunked": 0, "chunks_written": 0, "chunks_embedded": 0}
    with store.writer(db_path) as conn:
        if not store.has_fts(conn, config.BM25_TOKENIZER):
            _fill_fts(conn, config.BM25_TOKENIZER, log)
        modes = store.fts_tables(conn)  # cập nhật mọi bảng BM25 đang có

        # 1. Cắt đoạn các bài mới / đã sửa
        arts = store.articles_to_chunk(conn, all_=rechunk, version=chunker_version())
        for i, a in enumerate(arts, 1):
            chunks = make_chunks(a)
            tokens = {m: [" ".join(tokenize(c["embed_text"], m)) for c in chunks] for m in modes}
            store.replace_chunks(conn, a, chunks, tokens)
            summary["chunks_written"] += len(chunks)
            if i % 200 == 0:
                conn.commit()
                log(f"  cắt đoạn {i}/{len(arts)} bài...")
        summary["articles_chunked"] = len(arts)
        conn.commit()
        n_att = sum(len(a.get("attachment_docs") or []) for a in arts)
        log(f"Cắt đoạn: {len(arts)} bài mới/đã sửa" + (f" (kèm {n_att} file đính kèm)" if n_att else "") +
            f" -> {summary['chunks_written']} đoạn")

        # 2. Embed các đoạn chưa có vector (hoặc vector của model khác)
        if full:
            store.clear_embeddings(conn)
        todo = store.chunks_to_embed(conn, model_name)
        if todo:
            log(f"Embed {len(todo)} đoạn bằng {model_name}...")
        batch = 256
        for i in range(0, len(todo), batch):
            part = todo[i:i + batch]
            vecs = embed([r["embed_text"] for r in part], model_name, "passage")
            store.set_embeddings(conn, [r["id"] for r in part], vecs, model_name)
            conn.commit()  # lưu tiến độ: bị ngắt giữa chừng thì lần sau làm tiếp
            if len(todo) > batch:
                log(f"  embed {min(i + batch, len(todo))}/{len(todo)}")
        summary["chunks_embedded"] = len(todo)

        store.set_meta(conn, "embed_model", model_name)
        if arts or todo or full:
            store.bump_index_version(conn)
        summary.update(store.stats(conn))
    summary["secs"] = round(time.time() - t0, 1)
    log(f"Chỉ mục: {summary['articles']} bài, {summary['chunks']} đoạn, {summary['embedded']} đã embed "
        f"(phiên bản {summary['index_version']}, {summary['secs']}s)")
    return summary


# ======================================================================= tìm kiếm
TEMPORAL_RE = re.compile(
    r"gần đây|mới nhất|mới đây|sắp tới|sắp diễn ra|vừa qua|vừa rồi|hiện nay|hiện tại|đang diễn ra|"
    r"tuần (này|tới|sau|trước)|tháng (này|tới|sau|trước)|năm nay|hôm nay|hôm qua|ngày mai|latest|recent",
    re.I)


def is_temporal(query):
    return bool(TEMPORAL_RE.search(query))


def _minmax(x):
    x = np.asarray(x, dtype=np.float32)
    if x.size == 0:
        return x
    lo, hi = float(x.min()), float(x.max())
    return np.zeros_like(x) if hi - lo < 1e-9 else (x - lo) / (hi - lo)


def _age_days(d, today):
    try:
        return max(0, (today - date.fromisoformat(d)).days)
    except (TypeError, ValueError):
        return 3650


class Retriever:
    """Tìm kiếm 2 tầng, chịu được dữ liệu lớn:
    1. Lấy ứng viên: vector (nhân ma trận numpy trên RAM) + BM25 (FTS5 trên đĩa), mỗi nhánh
       CANDIDATES_PER_RETRIEVER đoạn, có lọc theo chuyên mục / khoảng ngày -> trộn (weighted hoặc RRF).
    2. Chỉ đọc text của RERANK_CANDIDATES ứng viên tốt nhất từ SQLite, cho cross-encoder chấm lại,
       cộng điểm bài mới nếu câu hỏi có yếu tố thời gian, rồi chọn top-k (mỗi bài tối đa N đoạn).
    Tự nạp lại vector khi lượt cập nhật dữ liệu tăng index_version (web server không cần khởi động lại).
    Mọi tham số mặc định lấy từ config, truyền vào để ghi đè (dùng khi so sánh trong eval)."""

    def __init__(self, mode=None, alpha=None, tokenizer=None, rerank=None, max_per_article=None,
                 fusion=None, db_path=None, bypass_score=None):
        self.mode = (mode or config.RETRIEVAL_MODE).lower()
        assert self.mode in ("vector", "bm25", "hybrid"), f"RETRIEVAL_MODE không hợp lệ: {self.mode}"
        self.alpha = config.HYBRID_ALPHA if alpha is None else alpha
        self.tokenizer = (tokenizer or config.BM25_TOKENIZER).lower()
        self.rerank = config.RERANK if rerank is None else rerank
        self.max_per_article = config.MAX_CHUNKS_PER_ARTICLE if max_per_article is None else max_per_article
        self.bypass_score = config.MAX_CHUNKS_BYPASS_SCORE if bypass_score is None else bypass_score
        self.fusion = (fusion or config.FUSION).lower()
        self.db_path = db_path
        self._lock = threading.RLock()
        self.version = None
        with store.reader(db_path) as conn:
            has = store.has_fts(conn, self.tokenizer)
            self.model_name = store.get_meta(conn, "embed_model") or config.EMBED_MODEL
        if not has and self.mode != "vector":  # bảng BM25 cho cách tách từ này chưa có -> dựng 1 lần
            with store.writer(db_path) as conn:
                _fill_fts(conn, self.tokenizer)
        if self.model_name != config.EMBED_MODEL:
            print(f"[cảnh báo] chỉ mục dựng bằng {self.model_name}, config đang là {config.EMBED_MODEL}. "
                  f"Chạy lại: python rag/index.py --full", file=sys.stderr)
        self.reload()

    # ---------------------------------------------------------------- nạp dữ liệu
    def _conn(self):
        return store.connect(self.db_path, readonly=True)

    def reload(self):
        conn = self._conn()
        try:
            version = store.index_version(conn)
            ids, vecs, meta = store.load_vector_index(conn, self.model_name)
        finally:
            conn.close()
        with self._lock:
            self.ids, self.vecs, self.meta = ids, vecs, meta
            self.pos = {int(i): p for p, i in enumerate(ids)}
            self.version = version

    def refresh(self):
        """Nạp lại nếu dữ liệu đã đổi từ lần nạp trước. Trả về True nếu có nạp lại."""
        conn = self._conn()
        try:
            v = store.index_version(conn)
        finally:
            conn.close()
        if v != self.version:
            self.reload()
            return True
        return False

    @property
    def n_chunks(self):
        return len(self.ids)

    def n_articles(self):
        return len(set(self.meta["article_id"]))

    def describe(self):
        s = self.mode
        if self.mode == "hybrid":
            s += f" ({self.fusion}" + (f", alpha={self.alpha})" if self.fusion == "weighted" else f", k={config.RRF_K})")
        if self.mode != "vector":
            s += f", BM25 tách từ: {self.tokenizer}"
        s += (f", rerank: {config.RERANK_MODEL} trên {config.RERANK_CANDIDATES} ứng viên "
              f"(trọng số {config.RERANK_WEIGHT})") if self.rerank else ", không rerank"
        if self.max_per_article:
            s += f", tối đa {self.max_per_article} đoạn/bài"
            s += f" (trừ đoạn điểm >= {self.bypass_score:g})" if self.bypass_score else ""
        return s

    # ---------------------------------------------------------------- lọc
    def _mask(self, filters):
        """Mảng bool: đoạn nào thoả bộ lọc. None = không lọc."""
        if not filters:
            return None
        n = len(self.ids)
        mask = np.ones(n, dtype=bool)
        cats = filters.get("category") or filters.get("categories")
        if cats:
            cats = {cats} if isinstance(cats, str) else set(cats)
            mask &= np.fromiter((bool(cats & s) for s in self.meta["categories"]), dtype=bool, count=n)
        if filters.get("date_from"):
            mask &= self.meta["date"] >= filters["date_from"]
        if filters.get("date_to"):
            mask &= self.meta["date"] <= filters["date_to"]
        return mask

    # ---------------------------------------------------------------- tầng 1: lấy ứng viên
    def _candidates(self, query, mask, n_out):
        """Trả về danh sách (chunk id, hybrid, vec, bm25) đã xếp hạng, dài tối đa n_out."""
        N = config.CANDIDATES_PER_RETRIEVER
        n = len(self.ids)
        if n == 0:
            return []
        valid = int(mask.sum()) if mask is not None else n
        if valid == 0:
            return []
        vec_all = None
        vec_rank, bm_rank = {}, {}
        if self.mode in ("vector", "hybrid"):
            q = embed([query], self.model_name, "query")[0]
            vec_all = self.vecs @ q  # cosine (vector đã chuẩn hoá)
            s = vec_all if mask is None else np.where(mask, vec_all, -np.inf)
            m = min(N, valid)
            top = np.argpartition(-s, m - 1)[:m]
            top = top[np.argsort(-s[top])]
            vec_rank = {int(p): r for r, p in enumerate(top)}
        bm = {}
        if self.mode in ("bm25", "hybrid"):
            conn = self._conn()
            try:
                # có lọc thì lấy dư rồi bỏ đoạn không thoả
                hits = store.fts_search(conn, self.tokenizer, tokenize(query, self.tokenizer),
                                        N if mask is None else N * 5)
            finally:
                conn.close()
            for cid, sc in hits:
                p = self.pos.get(cid)
                if p is None or (mask is not None and not mask[p]):
                    continue
                bm[p] = sc
                if len(bm) >= N:
                    break
            bm_rank = {p: r for r, p in enumerate(bm)}  # hits đã xếp theo điểm giảm dần

        cand = list(dict.fromkeys(list(vec_rank) + list(bm_rank)))
        if not cand:
            return []
        vec = np.array([vec_all[p] for p in cand], dtype=np.float32) if vec_all is not None \
            else np.zeros(len(cand), dtype=np.float32)
        bms = np.array([bm.get(p, 0.0) for p in cand], dtype=np.float32)
        if self.mode == "vector":
            final = vec
        elif self.mode == "bm25":
            final = bms
        elif self.fusion == "rrf":
            k = config.RRF_K
            final = np.array([(1 / (k + vec_rank[p] + 1) if p in vec_rank else 0) +
                              (1 / (k + bm_rank[p] + 1) if p in bm_rank else 0) for p in cand], dtype=np.float32)
        else:
            # weighted: chuẩn hoá về 0..1 theo thang của TOÀN BỘ dữ liệu (min vector trên mọi đoạn hợp lệ,
            # BM25 nhỏ nhất = 0) để kết quả không phụ thuộc vào số ứng viên lấy ra.
            sv = vec_all if mask is None else vec_all[mask]
            lo, hi = float(sv.min()), float(sv.max())
            vn = (vec - lo) / (hi - lo) if hi - lo > 1e-9 else np.zeros_like(vec)
            bmax = float(bms.max()) if bms.size else 0.0
            bn = bms / bmax if bmax > 1e-9 else np.zeros_like(bms)
            final = self.alpha * vn + (1 - self.alpha) * bn
        order = np.argsort(-final)[:n_out]
        return [(int(self.ids[cand[i]]), float(final[i]), float(vec[i]), float(bms[i])) for i in order]

    # ---------------------------------------------------------------- tầng 2: rerank + xếp hạng
    def ranked(self, query, k=None, filters=None):
        """Danh sách ứng viên đã xếp hạng (chưa giới hạn số đoạn/bài, chưa cắt top-k)."""
        k = k or config.TOP_K
        with self._lock:
            mask = self._mask(filters)
            n_cand = max(config.RERANK_CANDIDATES, k * 3) if self.rerank else max(k * 4, 20)
            cands_raw = self._candidates(query, mask, n_cand)
        if not cands_raw:
            return []
        conn = self._conn()
        try:
            rows = {c["id"]: c for c in store.get_chunks(conn, [c[0] for c in cands_raw])}
        finally:
            conn.close()
        cands = []
        for cid, hy, v, b in cands_raw:
            if cid in rows:
                cands.append(dict(rows[cid], score=hy, hybrid_score=hy, vec_score=v, bm25_score=b))
        if self.rerank and cands:
            # Cross-encoder đọc cả câu hỏi lẫn đoạn văn cùng lúc -> chấm độ liên quan kỹ hơn
            ce = rerank_scores(query, [c["embed_text"] for c in cands])
            w = config.RERANK_WEIGHT
            mixed = w * _minmax(ce) + (1 - w) * _minmax([c["hybrid_score"] for c in cands])
            for c, s, m in zip(cands, ce, mixed):
                c["rerank_score"] = float(s)
                c["score"] = float(m)
        # thang 0..1 trên các ứng viên, dùng để xét "điểm gần bằng" và cộng điểm bài mới
        norm = _minmax([c["score"] for c in cands])
        temporal = is_temporal(query) and config.RECENCY_WEIGHT > 0
        today = date.today()
        for c, nv in zip(cands, norm):
            c["norm_score"] = float(nv)
            if temporal:
                c["recency_boost"] = config.RECENCY_WEIGHT * math.pow(
                    0.5, _age_days(c["date"], today) / config.RECENCY_HALF_LIFE_DAYS)
                c["norm_score"] += c["recency_boost"]
        cands.sort(key=lambda c: -c["norm_score"])
        # Ưu tiên bài mới hơn khi điểm gần bằng nhau: đổi chỗ 2 chunk kề nhau nếu
        # điểm chuẩn hoá chênh < RECENCY_TIE_EPS và chunk sau mới hơn.
        eps = config.RECENCY_TIE_EPS
        changed = True
        while changed:
            changed = False
            for i in range(len(cands) - 1):
                a, b = cands[i], cands[i + 1]
                if a["norm_score"] - b["norm_score"] < eps and (b["date"] or "") > (a["date"] or ""):
                    cands[i], cands[i + 1] = b, a
                    changed = True
        return cands

    def _pick(self, lists, k):
        """Lấy lần lượt từ các danh sách xếp hạng (xoay vòng nếu có nhiều câu hỏi con),
        bỏ đoạn trùng và giới hạn số đoạn mỗi bài. Đoạn có điểm chuẩn hoá >= bypass_score (gần bằng
        hạng 1) không bị giới hạn: giới hạn để chừa chỗ cho bài khác, không để thay đoạn rất liên quan
        bằng đoạn yếu hơn hẳn của bài khác."""
        out, seen, per_article = [], set(), {}
        pos = [0] * len(lists)
        while len(out) < k and any(p < len(l) for p, l in zip(pos, lists)):
            for qi, l in enumerate(lists):
                while pos[qi] < len(l):
                    c = l[pos[qi]]
                    pos[qi] += 1
                    n = per_article.get(c["article_id"], 0)
                    capped = self.max_per_article and n >= self.max_per_article and not (
                        self.bypass_score and c.get("norm_score", 0) >= self.bypass_score)
                    if c["chunk_id"] in seen or capped:
                        continue
                    out.append(c)
                    seen.add(c["chunk_id"])
                    per_article[c["article_id"]] = n + 1
                    break
                if len(out) >= k:
                    break
        return out

    def search(self, query, k=None, filters=None):
        k = k or config.TOP_K
        return self._pick([self.ranked(query, k, filters)], k)

    def search_multi(self, queries, k=None, filters=None):
        """Tìm cho nhiều câu hỏi con rồi gộp xoay vòng: mỗi câu hỏi con đều có đoạn trong top-k."""
        k = k or config.TOP_K
        if len(queries) == 1:
            return self.search(queries[0], k, filters)
        lists = [self.ranked(q, k, filters) for q in queries]
        for q, l in zip(queries, lists):
            for c in l:
                c["sub_query"] = q
        return self._pick(lists, k)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Dựng chỉ mục / thử tìm kiếm")
    ap.add_argument("--search", help="thử tìm kiếm một câu hỏi thay vì dựng chỉ mục")
    ap.add_argument("--mode", choices=["vector", "bm25", "hybrid"])
    ap.add_argument("--fusion", choices=["weighted", "rrf"])
    ap.add_argument("--k", type=int)
    ap.add_argument("--category", help="lọc theo chuyên mục")
    ap.add_argument("--from", dest="date_from", help="lọc từ ngày YYYY-MM-DD")
    ap.add_argument("--to", dest="date_to", help="lọc đến ngày YYYY-MM-DD")
    ap.add_argument("--full", action="store_true", help="embed lại toàn bộ (sau khi đổi EMBED_MODEL)")
    ap.add_argument("--rechunk", action="store_true", help="ép cắt đoạn lại toàn bộ")
    ap.add_argument("--rebuild-bm25", action="store_true",
                    help="xoá và dựng lại bảng BM25 (sau khi đổi BM25_TOKENIZER), rồi VACUUM thu gọn DB")
    ap.add_argument("--stats", action="store_true", help="in thống kê dữ liệu")
    ap.add_argument("--export-jsonl", nargs="?", const=str(config.RAW_PATH), help="xuất bài viết ra JSONL")
    args = ap.parse_args()
    if args.rebuild_bm25:
        with store.writer() as conn:
            store.drop_fts(conn)
            _fill_fts(conn, config.BM25_TOKENIZER)
            store.bump_index_version(conn)
        conn = store.connect()
        conn.execute("VACUUM")
        conn.close()
        print(f"Dung lượng DB: {config.DB_PATH.stat().st_size / 2**20:.1f} MB")
    elif args.stats:
        with store.reader() as conn:
            for k_, v in store.stats(conn).items():
                print(f"{k_:>14}: {v}")
            for name, n in store.category_counts(conn):
                print(f"  {n:5d}  {name}")
    elif args.export_jsonl:
        with store.reader() as conn:
            print(f"Đã xuất {store.export_jsonl(conn, args.export_jsonl)} bài -> {args.export_jsonl}")
    elif args.search:
        r = Retriever(args.mode, fusion=args.fusion)
        filters = {k_: v for k_, v in (("category", args.category), ("date_from", args.date_from),
                                       ("date_to", args.date_to)) if v}
        print(f"[{r.describe()} | {r.n_chunks} đoạn]")
        t0 = time.time()
        res = r.search(args.search, args.k, filters or None)
        for c in res:
            rr = f", rerank {c['rerank_score']:.2f}" if "rerank_score" in c else ""
            print(f"{c['score']:.3f} (hybrid {c['hybrid_score']:.3f}{rr}, vec {c['vec_score']:.3f}, "
                  f"bm25 {c['bm25_score']:.2f}) {c['date']} {c['chunk_id']} | {c['title'][:70]}")
        print(f"({time.time() - t0:.2f}s)")
    else:
        build_index(args.full, args.rechunk)


if __name__ == "__main__":
    main()
