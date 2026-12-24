# HUST News RAG — Chatbot hỏi đáp tin tức Đại học Bách khoa Hà Nội

Chatbot RAG (Retrieval-Augmented Generation) trả lời câu hỏi tiếng Việt dựa trên tin tức đăng trên [hust.edu.vn](https://hust.edu.vn). Câu trả lời luôn kèm link bài nguồn; nếu dữ liệu không có thông tin thì bot từ chối chứ không tự bịa.

## Tính năng

- Thu thập dữ liệu: crawl 15 chuyên mục tin của hust.edu.vn, mỗi ngày lúc 12:00 tự lấy thêm bài mới (chỉ xử lý phần mới).
- Đọc file đính kèm và bảng: lấy chữ và bảng trong file PDF/DOCX đính kèm bài viết, bảng giữ cấu trúc hàng–cột.
- Tìm kiếm hybrid: BM25 (SQLite FTS5, có tách từ tiếng Việt) kết hợp vector (multilingual-e5), sau đó rerank bằng cross-encoder; câu hỏi có yếu tố thời gian thì ưu tiên bài mới.
- Chọn LLM: Qwen 2.5 7B chạy local qua Ollama, hoặc API tương thích OpenAI (OpenAI, Gemini, Groq, OpenRouter…), đổi được ngay trên giao diện.
- Giao diện web: chat streaming, bấm vào trích dẫn `[n]` để xem đoạn tài liệu gốc, hỏi nối tiếp nhiều lượt, lọc theo chuyên mục / khoảng ngày, xem lại các bài đã thu thập.

## Kiến trúc

```mermaid
flowchart LR
    subgraph Ingest["Thu thập dữ liệu"]
        W[hust.edu.vn] --> C[crawler/crawl.py]
        C --> AT[crawler/attachments.py<br/>PDF · DOCX]
        C --> DB[(SQLite<br/>bài viết · đoạn · embedding · BM25)]
        AT --> DB
        DB --> CH[rag/chunk.py<br/>cắt đoạn]
        CH --> E[rag/index.py<br/>embedding]
        E --> DB
    end
    subgraph Query["Hỏi đáp"]
        U[Người dùng] --> R[Tìm kiếm hybrid<br/>BM25 + vector]
        DB -.-> R
        R --> RR[Rerank<br/>cross-encoder]
        RR --> L{LLM}
        L --> Q[Qwen local<br/>Ollama]
        L --> A[API tương thích<br/>OpenAI]
        L --> ANS[Câu trả lời<br/>+ link nguồn]
    end
```

| Thành phần | Công nghệ |
|---|---|
| Crawler | `requests`, `BeautifulSoup` |
| File đính kèm | `pdfplumber`, `python-docx` |
| Lưu trữ | SQLite (bài viết, đoạn văn, embedding, chỉ mục BM25 FTS5) trong một file |
| Embedding | `intfloat/multilingual-e5-small` |
| Tách từ tiếng Việt | `pyvi` |
| Rerank | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` |
| LLM | Ollama (`qwen2.5:7b`) hoặc API tương thích OpenAI |
| Web | FastAPI + Server-Sent Events, giao diện HTML/CSS/JS thuần |

## Cài đặt

Cần Python 3.10+ và khoảng 2 GB ổ đĩa cho model embedding và rerank. Nếu dùng Qwen local thì cài thêm [Ollama](https://ollama.com) và chừa khoảng 4,7 GB cho model.

```bash
git clone https://github.com/Manhlam1/chatbot_ai_hust.git
cd chatbot_ai_hust
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
cp .env.example .env              # Windows PowerShell: Copy-Item .env.example .env
```

Lần chạy đầu, model embedding và rerank sẽ tự tải về `.cache/huggingface` trong thư mục dự án.

Dùng LLM local (Qwen qua Ollama):

```bash
ollama pull qwen2.5:7b
ollama serve
```

Hoặc dùng LLM qua API, điền 3 biến trong `.env`:

```ini
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_API_KEY=...
LLM_MODEL=gemini-2.5-flash
```

## Chạy

```bash
python update.py          # lần đầu: crawl dữ liệu, cắt đoạn, tạo embedding (khoảng 10–15 phút)
python web/app.py         # mở http://127.0.0.1:8000
```

Giao diện web có 3 tab:

- Hỏi đáp: chọn LLM, lọc chuyên mục / khoảng ngày; bấm vào số `[n]` để xem đoạn tài liệu đã dùng.
- Bài viết: tìm và đọc các bài đã thu thập.
- Hệ thống: thống kê dữ liệu, lịch cập nhật và nút "Cập nhật ngay".

Khi web server đang chạy, dữ liệu tự cập nhật mỗi ngày lúc 12:00 (đổi giờ bằng `UPDATE_TIME` trong `.env`).

Dùng dòng lệnh:

```bash
python rag/ask.py "Đại học Bách khoa Hà Nội được trao huân chương gì?"
python rag/ask.py                              # hỏi liên tục ('new' để xoá ngữ cảnh, 'exit' để thoát)
python rag/ask.py "..." --provider api         # dùng LLM qua API
python rag/ask.py "..." --debug                # in các đoạn đã lấy và điểm số
python rag/index.py --search "Huân chương"     # chỉ thử phần tìm kiếm, không gọi LLM
python rag/index.py --stats                    # thống kê dữ liệu
```

## Cấu hình

Các tham số đặt trong `.env` (danh sách đầy đủ ở [`.env.example`](.env.example)). Một số tham số chính:

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `LLM_PROVIDER` | LLM mặc định: `ollama` / `api` | `ollama` |
| `OLLAMA_MODEL` | model Ollama | `qwen2.5:7b` |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | API tương thích OpenAI | trống |
| `UPDATE_TIME`, `SCHEDULER_ENABLED` | giờ tự cập nhật, bật/tắt lịch | `12:00`, `true` |
| `RETRIEVAL_MODE` | `vector` / `bm25` / `hybrid` | `hybrid` |
| `RERANK` | bật/tắt rerank | `true` |
| `TOP_K` | số đoạn tài liệu đưa cho LLM | `5` |

Danh sách chuyên mục cần thu thập và số bài mỗi mục nằm trong [`categories.json`](categories.json).

## Cấu trúc thư mục

```
├── config.py            tham số chung, đọc từ .env
├── categories.json      danh sách chuyên mục cần crawl
├── update.py            một lượt cập nhật dữ liệu: crawl → file đính kèm → cắt đoạn → embedding
├── crawler/
│   ├── crawl.py         crawler hust.edu.vn
│   ├── tables.py        chuyển bảng HTML/PDF/DOCX sang Markdown
│   └── attachments.py   tải và đọc file đính kèm PDF/DOCX
├── rag/
│   ├── store.py         lớp lưu trữ SQLite
│   ├── chunk.py         cắt đoạn văn bản và bảng
│   ├── vntok.py         tách từ tiếng Việt cho BM25
│   ├── index.py         tạo chỉ mục và tìm kiếm (vector, BM25, hybrid, rerank)
│   ├── llm.py           kết nối Ollama / API tương thích OpenAI
│   ├── ask.py           pipeline hỏi đáp RAG + dòng lệnh
│   └── updater.py       cập nhật dữ liệu theo lịch
└── web/
    ├── app.py           server FastAPI
    └── static/          giao diện web
```

## Ghi chú

- Đây là dự án học tập. Crawler tuân thủ `robots.txt` của hust.edu.vn, chỉ truy cập trang tin công khai và nghỉ 1–2 giây giữa các request.
- Nội dung bài viết thuộc bản quyền của Đại học Bách khoa Hà Nội. Repo không kèm dữ liệu đã crawl, chạy `python update.py` để tự tạo.
- File `.env` chứa API key nên không đưa lên Git (đã có trong `.gitignore`).
