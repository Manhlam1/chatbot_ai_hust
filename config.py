"""Cấu hình chung cho toàn dự án.

Mọi tham số có thể đổi qua file .env (hoặc biến môi trường) mà không phải sửa code.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


def _get(name, default):
    return os.getenv(name, default)


def _bool(name, default):
    return str(_get(name, default)).strip().lower() in ("1", "true", "yes", "on")


# --- Cache model đặt trong thư mục dự án. Phải đặt TRƯỚC khi import
# sentence_transformers. Muốn dùng cache chung của máy thì đặt HF_HOME trong .env/biến môi trường.
os.environ.setdefault("HF_HOME", str(ROOT / ".cache" / "huggingface"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")  # Windows không bật symlink, cảnh báo vô hại

# --- Đường dẫn dữ liệu
DATA_DIR = ROOT / "data"
DB_PATH = Path(_get("DB_PATH", str(DATA_DIR / "hust.db")))   # SQLite: bài viết, đoạn, embedding, BM25 (FTS5)
RAW_PATH = DATA_DIR / "raw" / "articles.jsonl"               # bản xuất JSONL (tuỳ chọn)
LOG_DIR = ROOT / "logs"
STATUS_PATH = DATA_DIR / "last_update.json"
LOCK_PATH = DATA_DIR / ".update.lock"

# --- Crawler
# Danh sách chuyên mục cần crawl (tên, url, số bài mới nhất mỗi mục)
CATEGORIES_FILE = ROOT / _get("CATEGORIES_FILE", "categories.json")
# Chuyên mục mặc định khi không có categories.json
CATEGORY_NAME = _get("CATEGORY_NAME", "70 năm Bách khoa")
CATEGORY_URL = _get(
    "CATEGORY_URL",
    "https://hust.edu.vn/vi/news/tag/chào-mừng-kỷ-niệm-70-năm-thành-lập-đại-học-bách-khoa-hà-nội",
)
CRAWL_LIMIT = int(_get("CRAWL_LIMIT", 10))
CRAWL_DELAY_MIN = float(_get("CRAWL_DELAY_MIN", 1.0))   # nghỉ giữa các request (giây)
CRAWL_DELAY_MAX = float(_get("CRAWL_DELAY_MAX", 2.0))
USER_AGENT = _get(
    "USER_AGENT",
    "HUST-RAG-prototype/0.2 (student research project; polite crawler, 1-2s delay)",
)

# --- File đính kèm (PDF, DOCX; DOC nếu máy có LibreOffice): tải về, trích chữ + bảng, đưa vào RAG
ATTACHMENTS_ENABLED = _bool("ATTACHMENTS_ENABLED", "true")
ATTACHMENT_MAX_MB = float(_get("ATTACHMENT_MAX_MB", 20))        # file lớn hơn thì bỏ qua
ATTACHMENT_MAX_PAGES = int(_get("ATTACHMENT_MAX_PAGES", 40))    # PDF dài thì chỉ đọc N trang đầu
ATTACHMENT_MAX_WORDS = int(_get("ATTACHMENT_MAX_WORDS", 15000))  # giới hạn chữ mỗi file
# Chỉ tải file từ các tên miền này (và tên miền con)
ATTACHMENT_HOSTS = [h.strip().lower() for h in _get("ATTACHMENT_HOSTS", "hust.edu.vn").split(",") if h.strip()]
# Đường dẫn soffice (LibreOffice) để đọc file .doc cũ; để trống = tự tìm, không có thì bỏ qua file .doc
SOFFICE_PATH = _get("SOFFICE_PATH", "")

# --- Lịch cập nhật tự động
UPDATE_TIME = _get("UPDATE_TIME", "12:00")             # giờ crawl hằng ngày (HH:MM, giờ máy)
SCHEDULER_ENABLED = _bool("SCHEDULER_ENABLED", "true")  # web server tự chạy lịch
# Khi server khởi động mà đã lỡ mốc UPDATE_TIME của hôm nay (máy tắt lúc 12h) thì chạy bù
UPDATE_CATCH_UP = _bool("UPDATE_CATCH_UP", "true")

# --- Chunking (đơn vị: từ)
CHUNK_SIZE = int(_get("CHUNK_SIZE", 400))
CHUNK_MIN = int(_get("CHUNK_MIN", 300))
CHUNK_OVERLAP = int(_get("CHUNK_OVERLAP", 50))
# Bảng được cắt riêng theo hàng, mỗi đoạn tối đa ~N từ và luôn lặp lại hàng tiêu đề cột
TABLE_CHUNK_WORDS = int(_get("TABLE_CHUNK_WORDS", 250))

# --- Embedding
# Mặc định e5-small (nhẹ, chạy CPU). Có thể đổi sang BAAI/bge-m3 nếu máy đủ RAM/ổ đĩa.
EMBED_MODEL = _get("EMBED_MODEL", "intfloat/multilingual-e5-small")
EMBED_BATCH = int(_get("EMBED_BATCH", 32))

# --- Tìm kiếm
# RETRIEVAL_MODE: vector | bm25 | hybrid
RETRIEVAL_MODE = _get("RETRIEVAL_MODE", "hybrid").lower()
# Cách trộn điểm hybrid: weighted (min-max rồi cộng có trọng số) | rrf (Reciprocal Rank Fusion)
FUSION = _get("FUSION", "weighted").lower()
HYBRID_ALPHA = float(_get("HYBRID_ALPHA", 0.6))  # trọng số vector trong weighted (0..1)
RRF_K = int(_get("RRF_K", 60))
TOP_K = int(_get("TOP_K", 5))
# Mỗi nhánh (vector, BM25) lấy bao nhiêu ứng viên trước khi trộn. Chỉ ứng viên mới được đọc text từ DB,
# nên chi phí tìm kiếm gần như không tăng theo số bài.
CANDIDATES_PER_RETRIEVER = int(_get("CANDIDATES_PER_RETRIEVER", 100))
# Khi điểm 2 chunk chênh nhau ít hơn ngưỡng này thì ưu tiên bài mới hơn
RECENCY_TIE_EPS = float(_get("RECENCY_TIE_EPS", 0.02))
# Câu hỏi có yếu tố thời gian ("gần đây", "mới nhất", "sắp tới"...) thì cộng điểm cho bài mới:
#   điểm += RECENCY_WEIGHT * 0.5^(tuổi bài / RECENCY_HALF_LIFE_DAYS)
RECENCY_WEIGHT = float(_get("RECENCY_WEIGHT", 0.15))
RECENCY_HALF_LIFE_DAYS = float(_get("RECENCY_HALF_LIFE_DAYS", 60))
# Cách tách từ cho BM25: syllable (theo âm tiết) | word (tách từ tiếng Việt bằng pyvi)
#   | word+syllable (cả từ ghép lẫn âm tiết: khớp cụm "giảng_viên" mà vẫn khớp được "Chiến")
BM25_TOKENIZER = _get("BM25_TOKENIZER", "word+syllable").lower()
# Tối đa bao nhiêu đoạn của CÙNG một bài trong top-k (để chừa chỗ cho bài khác). 0 = không giới hạn
MAX_CHUNKS_PER_ARTICLE = int(_get("MAX_CHUNKS_PER_ARTICLE", 2))
# Đoạn có điểm chuẩn hoá (0..1 trên các ứng viên) >= ngưỡng này vẫn được lấy dù bài đã đủ số đoạn ở trên:
# giới hạn chỉ chặn đoạn yếu hơn hẳn, không chặn đoạn gần bằng hạng 1 (vd. bảng dài bị cắt thành nhiều
# đoạn, đáp án nằm ở đoạn thứ 3). 0 = luôn giới hạn cứng.
MAX_CHUNKS_BYPASS_SCORE = float(_get("MAX_CHUNKS_BYPASS_SCORE", 0.8))

# --- Reranker: lấy RERANK_CANDIDATES đoạn theo hybrid rồi cho cross-encoder chấm lại
RERANK = _bool("RERANK", "true")
RERANK_MODEL = _get("RERANK_MODEL", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1")
RERANK_CANDIDATES = int(_get("RERANK_CANDIDATES", 15))
# Điểm cuối = w * reranker + (1-w) * hybrid (cả hai chuẩn hoá 0..1 trên các ứng viên).
# 1.0 = chỉ dùng reranker. Trộn 0.7 giữ được bài mà reranker đánh giá thấp nhưng hybrid thấy khớp.
RERANK_WEIGHT = float(_get("RERANK_WEIGHT", 0.7))

# --- Các bước dùng thêm LLM (mỗi bước thêm 1 lần gọi LLM / câu hỏi)
# Tách câu hỏi nhiều ý ("A và B") thành các câu hỏi con, tìm riêng rồi gộp
QUERY_DECOMPOSE = _bool("QUERY_DECOMPOSE", "true")
# Sau khi trả lời, cho LLM soát lại từng ý với tài liệu và sửa nếu có ý không có căn cứ.
# Mặc định TẮT: thử với Qwen 2.5 7B thì model không phát hiện được lỗi gán nhầm
# mà mỗi câu chậm thêm ~20s. Nên bật khi dùng LLM mạnh hơn qua API.
VERIFY_ANSWER = _bool("VERIFY_ANSWER", "false")
# Hội thoại nhiều lượt: viết lại câu hỏi nối tiếp ("còn năm ngoái thì sao?") thành câu hỏi độc lập
CONDENSE_FOLLOWUP = _bool("CONDENSE_FOLLOWUP", "true")
HISTORY_TURNS = int(_get("HISTORY_TURNS", 3))

# --- LLM
# LLM_PROVIDER mặc định: ollama (Qwen chạy local) | api (mọi API tương thích OpenAI: OpenAI, Gemini,
# Groq, OpenRouter, DeepSeek...). Trên web có thể đổi qua lại từng câu hỏi.
LLM_PROVIDER = _get("LLM_PROVIDER", "ollama").lower()
OLLAMA_BASE_URL = _get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
OLLAMA_MODEL = _get("OLLAMA_MODEL", "qwen2.5:7b")
OLLAMA_NUM_CTX = int(_get("OLLAMA_NUM_CTX", 8192))
LLM_BASE_URL = _get("LLM_BASE_URL", "")
LLM_API_KEY = _get("LLM_API_KEY", "")  # KHÔNG in giá trị này ra màn hình
LLM_MODEL = _get("LLM_MODEL", "")
LLM_TEMPERATURE = float(_get("LLM_TEMPERATURE", 0.1))
LLM_TIMEOUT = float(_get("LLM_TIMEOUT", 300))

# --- Web
WEB_HOST = _get("WEB_HOST", "127.0.0.1")
WEB_PORT = int(_get("WEB_PORT", 8000))
# Nếu đặt, nút "Cập nhật ngay" trên web phải gửi kèm token này (nên đặt khi mở server ra mạng ngoài)
ADMIN_TOKEN = _get("ADMIN_TOKEN", "")
