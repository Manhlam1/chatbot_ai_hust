"""Crawler tin tức hust.edu.vn (website chạy NukeViet, HTML tĩnh).

Ví dụ:
    python crawler/crawl.py                       # crawl mọi chuyên mục trong categories.json
    python crawler/crawl.py --skip-existing       # chỉ tải bài MỚI (dùng cho chạy định kỳ)
    python crawler/crawl.py --category-url https://hust.edu.vn/vi/news/hoat-dong-chung/ \
                            --category-name "Hoạt động chung" --limit 20   # chỉ 1 chuyên mục
    python crawler/crawl.py --refetch             # tải lại mọi bài đã có (sau khi đổi cách trích nội dung)

Đầu ra: bảng articles trong data/hust.db (SQLite). Khử trùng theo ID bài (cùng một bài thường được
đăng ở nhiều chuyên mục với URL khác nhau); các chuyên mục được ghi đủ trong trường "categories".
Thêm --export-jsonl để xuất ra data/raw/articles.jsonl.
"""
import argparse
import json
import random
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup, NavigableString
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from crawler.tables import html_table_to_markdown, is_gallery  # noqa: E402
from rag import store  # noqa: E402

# Link bài viết luôn kết thúc bằng -<số>.html
ARTICLE_RE = re.compile(r"-\d+\.html$")
# Phần mở rộng file đính kèm cần ghi lại link
ATTACH_EXT = (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".zip", ".rar")
# Thẻ khối: chèn xuống dòng trước/sau để giữ ranh giới đoạn văn
BLOCK_TAGS = ["p", "div", "figure", "figcaption", "li", "ul", "ol", "table", "tr",
              "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "section"]


def make_session():
    """Session có User-Agent rõ ràng, retry khi lỗi mạng / 5xx / 429."""
    s = requests.Session()
    s.headers.update({"User-Agent": config.USER_AGENT, "Accept-Language": "vi,en;q=0.8"})
    retry = Retry(total=3, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504],
                  allowed_methods=["GET"])
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.mount("http://", HTTPAdapter(max_retries=retry))
    return s


def polite_get(session, url):
    """GET lịch sự: nghỉ 1–2 giây trước mỗi request, timeout 30s."""
    time.sleep(random.uniform(config.CRAWL_DELAY_MIN, config.CRAWL_DELAY_MAX))
    r = session.get(url, timeout=30)
    r.raise_for_status()
    r.encoding = "utf-8"
    return r.text


def page_url(category_url, page):
    """NukeViet phân trang dạng <chuyên mục>/page-N (trang 1 là URL gốc)."""
    return category_url if page == 1 else f"{category_url.rstrip('/')}/page-{page}"


def links_on_page(html, category_url):
    """Link bài trên 1 trang danh sách, theo thứ tự hiển thị (mới nhất trước).

    Hai bố cục đều có bài nằm trong .panel-body:
      - trang tag:        div.news_column .panel-body h3 a
      - trang chuyên mục: .panel-body h2 a (bài nổi bật) và .panel-body h3 a
    Với trang chuyên mục, chỉ giữ link thuộc đúng chuyên mục đó (bỏ link ở menu, cột bên).
    """
    soup = BeautifulSoup(html, "lxml")
    cat_path = unquote(urlparse(category_url).path).rstrip("/") + "/"
    is_tag = "/tag/" in cat_path
    links = []
    for a in soup.select(".panel-body h2 a[href], .panel-body h3 a[href]"):
        url = urljoin(category_url, a["href"])
        path = unquote(urlparse(url).path)
        if not ARTICLE_RE.search(path):
            continue
        if not is_tag and not path.startswith(cat_path):
            continue
        if url not in links:
            links.append(url)
    return links


def list_article_links(session, category_url, limit, known_ids=None, max_pages=60):
    """Lấy tối đa `limit` link mới nhất của chuyên mục.

    Nếu truyền `known_ids` (tập id bài đã có): dừng sớm khi cả một trang toàn bài đã biết,
    vì danh sách xếp mới -> cũ nên các trang sau chắc chắn cũng đã có.
    """
    links = []
    for page in range(1, max_pages + 1):
        new_in_page = [u for u in links_on_page(polite_get(session, page_url(category_url, page)), category_url)
                       if u not in links]
        if not new_in_page:  # hết trang
            break
        links.extend(new_in_page)
        if len(links) >= limit:
            break
        if known_ids is not None and all(article_id(u) in known_ids for u in new_in_page):
            break
    return links[:limit]


def parse_vn_date(text):
    """'Chủ nhật - 11/10/2026 12:05' -> '2026-10-11'."""
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", text or "")
    if not m:
        return None
    d, mth, y = map(int, m.groups())
    return f"{y:04d}-{mth:02d}-{d:02d}"


def html_to_text(node):
    """Chuyển HTML nội dung bài sang text, giữ xuống dòng giữa các đoạn.
    Bảng dữ liệu được giữ nguyên dạng bảng Markdown (mỗi hàng 1 dòng); bảng dàn trang thì làm phẳng."""
    # Bảng xếp ảnh (gallery) phải nhận diện TRƯỚC khi bỏ thẻ <img>
    data_tables = [t for t in node.find_all("table") if t.find_parent("table") is None and not is_gallery(t)]
    for t in node.find_all(["script", "style", "img", "iframe", "noscript"]):
        t.decompose()
    for t in data_tables:
        md = html_table_to_markdown(t)
        if md:
            t.replace_with(NavigableString(f"\n{md}\n"))
    for br in node.find_all("br"):
        br.replace_with(NavigableString("\n"))
    for t in node.find_all(BLOCK_TAGS):
        t.insert_before(NavigableString("\n"))
        t.insert_after(NavigableString("\n"))
    text = node.get_text()
    lines = [re.sub(r"\s+", " ", ln.replace("\xa0", " ")).strip() for ln in text.split("\n")]
    out = []
    for ln in lines:
        # bỏ dòng rỗng và dòng lặp lại liên tiếp (chú thích ảnh trong album thường bị lặp)
        if ln and (not out or ln != out[-1]):
            out.append(ln)
    return "\n".join(out)


def article_id(url):
    """'.../vi/news/hoat-dong-chung/abc-656119.html' -> 'hust-news-656119'.
    Ghép tên module vì news và su-kien-noi-bat là 2 module riêng, số id có thể trùng."""
    path = urlparse(url).path
    m = re.search(r"-(\d+)\.html$", path)
    parts = [p for p in path.split("/") if p]
    module = parts[1] if len(parts) > 2 and parts[0] == "vi" else (parts[0] if parts else "x")
    return f"hust-{module}-{m.group(1)}" if m else re.sub(r"\W+", "-", url)[-60:]


def parse_article(html, url, category_name):
    soup = BeautifulSoup(html, "lxml")
    art = soup.select_one('[itemtype="http://schema.org/NewsArticle"]') or soup

    title_el = art.select_one('h1[itemprop="headline"]') or soup.select_one("h1")
    title = title_el.get_text(" ", strip=True) if title_el else ""

    # Ngày đăng: lấy ngày HIỂN THỊ trên trang (khớp với trang danh sách).
    # Thẻ meta datePublished trên site này đôi khi là ngày sửa bài nên chỉ dùng làm dự phòng.
    date = None
    for span in art.select("span.h5"):
        date = parse_vn_date(span.get_text())
        if date:
            break
    if not date:
        meta = art.select_one('[itemprop="datePublished"]')
        if meta:
            date = meta.get_text(strip=True)[:10]

    # Nội dung chính: phần mô tả ngắn (hometext) + thân bài (#news-bodyhtml).
    # Chỉ lấy 2 phần này nên tự động bỏ menu, footer, "tin liên quan", tags...
    parts = []
    home = art.select_one("div.hometext")
    if home and home.get_text(strip=True):
        parts.append(html_to_text(home))
    body = art.select_one("#news-bodyhtml")
    if body is None:
        raise ValueError("không tìm thấy #news-bodyhtml – có thể website đã đổi cấu trúc")

    # File đính kèm: chỉ lưu link (lấy trước khi body bị biến đổi)
    attachments = []
    for a in art.select("a[href]"):
        href = urljoin(url, a["href"])
        path = href.split("?")[0].lower()
        if ("/uploads/" in path and path.endswith(ATTACH_EXT)) or "/download/" in path:
            if href not in attachments:
                attachments.append(href)

    parts.append(html_to_text(body))
    text = "\n".join(p for p in parts if p)

    return {
        "id": article_id(url),
        "url": url,
        "title": title,
        "date": date,
        "category": category_name,
        "categories": [category_name],
        "text": text,
        "attachments": attachments,
        "crawled_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
    }




def crawl_category(session, conn, name, url, limit, skip_existing, fresh, log=print):
    """Crawl 1 chuyên mục, ghi thẳng vào SQLite. Trả về dict đếm {new, updated, failed, categorized}.

    fresh: tập id bài đã tải trong lượt này (bài đăng ở nhiều chuyên mục chỉ tải 1 lần)."""
    log(f"\n=== {name} ({limit} bài mới nhất): {url}")
    # Chỉ dừng sớm khi chuyên mục đã có đủ `limit` bài; nếu chưa đủ (lần đầu, hoặc vừa tăng limit)
    # thì đi tiếp các trang sau để lấy bù bài cũ hơn.
    have = store.count_in_category(conn, name)
    known = store.article_ids(conn) if (skip_existing and have >= limit) else None
    links = list_article_links(session, url, limit, known_ids=known)
    log(f"  -> {len(links)} link")
    cnt = {"new": 0, "updated": 0, "failed": 0, "categorized": 0}
    for i, link in enumerate(links, 1):
        aid = article_id(link)
        exists = store.get_article(conn, aid) is not None
        # Bài đã có (từ lần trước, hoặc vừa tải ở chuyên mục khác trong lượt này): chỉ ghi thêm chuyên mục
        if exists and (skip_existing or aid in fresh):
            cnt["categorized"] += store.add_category(conn, aid, name)
            continue
        try:
            rec = parse_article(polite_get(session, link), link, name)
        except Exception as e:  # ghi lỗi rồi đi tiếp, không dừng cả lượt crawl
            cnt["failed"] += 1
            log(f"  [{i}/{len(links)}] LỖI {link}: {e}")
            continue
        st = store.upsert_article(conn, rec)
        conn.commit()  # lưu từng bài: bị ngắt giữa chừng không mất tiến độ
        fresh.add(aid)
        cnt["new" if st == "new" else "updated"] += st != "same"
        log(f"  [{i}/{len(links)}] {rec['date']} | {len(rec['text'].split()):5d} từ | {st:7s} | {rec['title'][:60]}")
    conn.commit()
    log(f"  => {cnt['new']} mới, {cnt['updated']} cập nhật, {cnt['failed']} lỗi")
    return cnt


def refetch_known(conn, session, log=print, ids=None):
    """Tải lại các bài ĐÃ CÓ theo URL đã lưu (không đi qua trang danh sách). Dùng khi đổi cách trích
    nội dung (vd. bản 3 giữ bảng dạng Markdown) để cập nhật dữ liệu cũ. Trả về dict đếm."""
    rows = conn.execute("SELECT id, url, category FROM articles ORDER BY date DESC").fetchall()
    if ids is not None:
        rows = [r for r in rows if r["id"] in ids]
    cnt = {"new": 0, "updated": 0, "failed": 0, "categorized": 0}
    log(f"\n=== Tải lại {len(rows)} bài đã có")
    for i, r in enumerate(rows, 1):
        try:
            rec = parse_article(polite_get(session, r["url"]), r["url"], r["category"])
        except Exception as e:
            cnt["failed"] += 1
            log(f"  [{i}/{len(rows)}] LỖI {r['url']}: {e}")
            continue
        st = store.upsert_article(conn, rec)
        conn.commit()
        cnt["updated"] += st == "updated"
        if st == "updated" or i % 50 == 0:
            log(f"  [{i}/{len(rows)}] {st:7s} | {rec['title'][:60]}")
    log(f"  => {cnt['updated']} bài thay đổi nội dung, {cnt['failed']} lỗi")
    return cnt


def load_categories(path=None):
    path = Path(path or config.CATEGORIES_FILE)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8-sig"))
    return [{"name": config.CATEGORY_NAME, "url": config.CATEGORY_URL, "limit": config.CRAWL_LIMIT}]


def crawl(categories, skip_existing=True, limit=None, log=print, db_path=None, refetch=False):
    """Crawl danh sách chuyên mục vào SQLite. Trả về dict tổng hợp.
    refetch=True: trước đó tải lại toàn bộ bài đã có (cập nhật nội dung theo cách trích mới)."""
    session = make_session()
    t0 = time.time()
    tot = {"new": 0, "updated": 0, "failed": 0, "categorized": 0, "category_errors": 0}
    fresh = set()
    with store.writer(db_path) as conn:
        before = conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
        if refetch:
            cnt = refetch_known(conn, session, log)
            for k, v in cnt.items():
                tot[k] += v
            fresh |= store.article_ids(conn)
        for c in categories:
            try:
                cnt = crawl_category(session, conn, c["name"], c["url"],
                                     limit or c.get("limit", config.CRAWL_LIMIT), skip_existing, fresh, log)
            except Exception as e:  # lỗi cả chuyên mục (vd. trang danh sách không tải được)
                log(f"  LỖI chuyên mục {c['name']}: {e}")
                tot["category_errors"] += 1
                continue
            for k, v in cnt.items():
                tot[k] += v
        tot["total"] = conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
    tot["before"] = before
    tot["secs"] = round(time.time() - t0, 1)
    log(f"\nXONG sau {tot['secs'] / 60:.1f} phút: {tot['new']} bài mới, {tot['updated']} cập nhật, "
        f"{tot['failed']} lỗi. Tổng {tot['total']} bài (trước đó {before})")
    return tot


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Crawl tin tức hust.edu.vn vào data/hust.db")
    ap.add_argument("--categories-file", default=str(config.CATEGORIES_FILE),
                    help="danh sách chuyên mục (mặc định categories.json)")
    ap.add_argument("--category-url", help="chỉ crawl 1 chuyên mục này (bỏ qua categories.json)")
    ap.add_argument("--category-name", default=None)
    ap.add_argument("--limit", type=int, help="ghi đè số bài mỗi chuyên mục")
    ap.add_argument("--skip-existing", action="store_true",
                    help="không tải lại bài đã có (dùng khi crawl định kỳ chỉ lấy bài mới)")
    ap.add_argument("--refetch", action="store_true",
                    help="tải lại MỌI bài đã có theo URL (sau khi đổi cách trích nội dung, vd. giữ bảng)")
    ap.add_argument("--export-jsonl", nargs="?", const=str(config.RAW_PATH),
                    help="sau khi crawl, xuất toàn bộ bài ra JSONL")
    args = ap.parse_args()

    if args.category_url:
        cats = [{"name": args.category_name or config.CATEGORY_NAME, "url": args.category_url,
                 "limit": args.limit or config.CRAWL_LIMIT}]
    else:
        cats = load_categories(args.categories_file)
    tot = crawl(cats, args.skip_existing or args.refetch, args.limit, refetch=args.refetch)
    if args.export_jsonl:
        with store.writer() as conn:
            print(f"Đã xuất {store.export_jsonl(conn, args.export_jsonl)} bài -> {args.export_jsonl}")
    print("Tiếp theo: python rag/index.py  (cắt đoạn + embed các bài mới)")
    print(f"NEW_ARTICLES={tot['new']}")


if __name__ == "__main__":
    main()
