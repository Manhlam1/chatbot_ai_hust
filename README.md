# HUST News RAG — Hệ thống hỏi đáp tin tức Đại học Bách khoa Hà Nội

Hệ thống hỏi đáp tiếng Việt theo kiến trúc RAG (Retrieval-Augmented Generation) trên tin tức công khai của [hust.edu.vn](https://hust.edu.vn). Mọi câu trả lời đều kèm trích dẫn `[n]` trỏ tới liên kết bài nguồn và tệp đính kèm; khi kho dữ liệu không có thông tin, hệ thống trả lời bằng câu từ chối chuẩn thay vì suy diễn ngoài nguồn.

Đồ án học phần IT3160 (Nhập môn Trí tuệ Nhân tạo), Trường CNTT&TT (SoICT), Đại học Bách khoa Hà Nội.

- Giảng viên hướng dẫn: PGS.TS. Phạm Văn Hải
- Nhóm thực hiện: Nguyễn Văn Khiêm (202416529), Vũ Mạnh Tuyên (202416644), Lâm Tuấn Mạnh (202416554), Trần Việt Hưng (202416509)

## Tính năng chính

- Thu thập dữ liệu tăng dần: quét 15 chuyên mục trong [`categories.json`](categories.json), khử trùng theo mã bài viết, hỗ trợ tự cập nhật hằng ngày lúc 12:00 (có thể bật/tắt trong `.env`) và chỉ xử lý bài mới hoặc bài thay đổi.
- Xử lý bảng biểu và tệp đính kèm: tải PDF/DOCX trực tiếp trong RAM, chuyển bảng HTML/PDF/DOCX sang Markdown lặp tiêu đề cột khi cắt đoạn (≤ 250 từ) và tuyến tính hoá theo hàng trước khi đưa vào LLM.
- Tìm kiếm lai hai tầng: tầng 1 trộn 0,6 Vector (`intfloat/multilingual-e5-small`) và 0,4 BM25 (SQLite FTS5, tách từ tiếng Việt bằng `pyvi` chế độ `word+syllable` kèm chuẩn hoá số liệu); tầng 2 tái xếp hạng Top 15 bằng cross-encoder (`mmarco-mMiniLMv2`) và ưu tiên bài mới cho câu hỏi có yếu tố thời gian.
- Chọn mô hình linh hoạt: dùng `Qwen2.5-7B` chạy cục bộ qua Ollama hoặc chuyển sang API tương thích OpenAI (OpenAI, Gemini, Groq, OpenRouter…) ngay trên giao diện web.
- Giao diện web: phát luồng câu trả lời qua SSE, bấm `[n]` xem đoạn nguồn và điểm thành phần, hỗ trợ hội thoại nhiều lượt, lọc chuyên mục/khoảng ngày và duyệt toàn bộ bài đã thu thập.
- Đánh giá ba tầng (`eval/`): đo tách bạch truy xuất (mức bài và mức đoạn), chất lượng sinh câu trả lời và khả năng từ chối trên bộ 130 câu hỏi phân tầng.

## Kiến trúc

```mermaid
flowchart LR
    subgraph Ingest["Thu thập dữ liệu (Offline)"]
        W[hust.edu.vn] --> C[crawler/crawl.py]
        C --> AT[crawler/attachments.py<br/>PDF · DOCX]
        C --> DB[(SQLite WAL + FTS5<br/>bài · đoạn · vector · BM25)]
        AT --> DB
        DB --> CH[rag/chunk.py<br/>cắt đoạn]
        CH --> E[rag/index.py<br/>embedding + FTS5]
        E --> DB
    end
    subgraph Query["Hỏi đáp (Online)"]
        U[Người dùng] --> R[Tầng 1: Hybrid<br/>BM25 + Vector]
        DB -.-> R
        R --> RR[Tầng 2: Rerank<br/>Cross-Encoder]
        RR --> L{LLM}
        L --> Q[Qwen2.5-7B<br/>Ollama]
        L --> A[API tương thích<br/>OpenAI]
        L --> ANS[Câu trả lời<br/>+ trích dẫn nguồn]
    end
```

| Thành phần | Công nghệ / Mô hình |
|---|---|
| Thu thập dữ liệu | `requests`, `BeautifulSoup4`, `lxml` |
| Tệp đính kèm | `pdfplumber`, `python-docx` |
| Lưu trữ & BM25 | SQLite (WAL mode + FTS5) trong một tệp `data/hust.db` |
| Tách từ tiếng Việt | `pyvi` (`word+syllable`) + chuẩn hoá số liệu |
| Biểu diễn vector | `intfloat/multilingual-e5-small` (384 chiều) |
| Tái xếp hạng | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` |
| Mô hình ngôn ngữ | Ollama (`qwen2.5:7b`) hoặc API tương thích OpenAI |
| Giao diện web | FastAPI + Server-Sent Events (SSE), HTML/CSS/JS thuần |

## Cài đặt

Yêu cầu Python 3.10+ (đã kiểm thử trên Python 3.13), RAM tối thiểu 8 GB và khoảng 2 GB ổ đĩa cho hai mô hình tìm kiếm. Nếu chạy `Qwen2.5-7B` cục bộ cần cài thêm [Ollama](https://ollama.com), khoảng 4,7 GB ổ đĩa cho trọng số mô hình và khuyến nghị GPU ≥ 6 GB VRAM (đã đo đạc trên NVIDIA GeForce RTX 4060 8 GB).

```powershell
git clone https://github.com/Manhlam1/chatbot_ai_hust.git
cd chatbot_ai_hust
python -m venv .venv
.\.venv\Scripts\Activate.ps1              # Linux/macOS: source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
Copy-Item .env.example .env               # Linux/macOS: cp .env.example .env
```

Chỉ cần cài PyTorch bản CPU vì mô hình embedding và cross-encoder chạy trên CPU để dành trọn VRAM cho Ollama; Ollama tự dùng GPU NVIDIA có sẵn. Ở lần chạy đầu, hai mô hình tìm kiếm tự tải vào `.cache/huggingface`.

Chạy `Qwen2.5-7B` cục bộ qua Ollama (mặc định):

```powershell
ollama pull qwen2.5:7b
ollama serve
```

Hoặc kết nối tới máy chủ Ollama chạy từ xa (ví dụ chạy `qwen4` trên Google Colab rồi mở đường hầm Cloudflare tới cổng `11434`), điền vào `.env`:

```ini
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=https://<link-tunnel>.trycloudflare.com/v1
OLLAMA_MODEL=qwen4
OLLAMA_REASONING_EFFORT=none
```

> **Lưu ý:** Link đường hầm chỉ hoạt động trong lúc phiên Colab còn mở. Sau khi tắt Colab để quay về chạy `qwen2.5:7b` cục bộ, nhớ đổi lại `OLLAMA_BASE_URL=http://localhost:11434/v1`, `OLLAMA_MODEL=qwen2.5:7b` và bỏ trống `OLLAMA_REASONING_EFFORT=` trong `.env`.

Hoặc dùng API tương thích OpenAI (máy không có GPU), điền vào `.env`:

```ini
LLM_PROVIDER=api
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=<API key của bạn>
LLM_MODEL=gpt-4.1-mini
```

## Chạy hệ thống

```powershell
python update.py          # thu thập dữ liệu, trích tệp đính kèm, cắt đoạn và tạo vector (~30–60 phút lần đầu)
python web/app.py         # mở giao diện web tại http://127.0.0.1:8000
```

Giao diện web gồm 3 thẻ:
- Hỏi đáp: đổi giữa Ollama và API, lọc chuyên mục/khoảng ngày, bấm `[n]` xem đoạn nguồn và điểm số.
- Bài viết: tìm kiếm và đọc lại các bài đã thu thập cùng trạng thái tệp đính kèm.
- Hệ thống: xem thống kê cơ sở dữ liệu, lịch cập nhật và nút "Cập nhật ngay".

Dùng qua dòng lệnh:

```powershell
python rag/ask.py "Chính phủ Hung-ga-ri cấp tối đa bao nhiêu suất học bổng diện Hiệp định năm 2025?"
python rag/ask.py                              # hỏi liên tục ('new' để xoá ngữ cảnh, 'exit' để thoát)
python rag/ask.py "..." --provider api         # dùng LLM qua API
python rag/ask.py "..." --debug                # in các đoạn truy xuất và điểm số
python rag/index.py --search "Học bổng ITEC"   # chỉ chạy tầng tìm kiếm
python rag/index.py --stats                    # xem thống kê data/hust.db
```

## Đánh giá (Evaluation)

Thư mục [`eval/`](eval/) chứa bộ công cụ đánh giá ba tầng trên tập 130 câu hỏi ([`eval/data/testset.jsonl`](eval/data/testset.jsonl), 110 câu có đáp án và 20 câu không có đáp án gồm 15 câu bẫy gần đúng `near_miss`), chấm tự động bằng `gpt-6.1-terra` trên kho dữ liệu 407 bài và 3.215 đoạn văn.

Tóm tắt kết quả chính (chi tiết và hướng dẫn chạy lại xem tại [`eval/README.md`](eval/README.md) và [`eval/results/report.md`](eval/results/report.md)):

| Cấu hình | Đúng đủ ý (`corr=2`) | Hit@5 bài | Hit@5 đoạn | MRR (bài) | Thời gian TB |
|---|---:|---:|---:|---:|---:|
| `qwen_default` (`hybrid + rerank + decompose`) | 75,4% (98/130) | 97,3% | 85,5% | 0,905 | 6,72 s |
| `qwen_nodecompose` (`hybrid + rerank`) | 74,6% (97/130) | 97,3% | 87,3% | 0,916 | 4,33 s |
| `qwen_verify` (`hybrid + rerank + decompose + verify`) | 73,8% (96/130) | 97,3% | 85,5% | 0,905 | 8,05 s |
| `retr_hybrid` (chỉ đo truy xuất) | — | 97,3% | 87,3% | 0,916 | 2,40 s |
| `retr_hybrid_norerank` (tắt rerank) | — | 97,3% | 84,5% | 0,911 | 0,13 s |
| `retr_bm25` | — | 98,2% | 88,2% | 0,908 | 1,88 s |
| `retr_vector` | — | 92,7% | 78,2% | 0,852 | 1,61 s |

Ở cấu hình mặc định, hệ thống từ chối đúng 18/20 câu không có đáp án (gồm 5/5 câu ngoài phạm vi và 13/15 câu `near_miss`).

### Đối chiếu thêm mô hình LLM (`Qwen2.5-7B` vs `DeepSeek V4.1 Flash` vs `Qwen 4`)

Cùng cấu hình truy xuất `hybrid + rerank + decompose` trên bộ 130 câu hỏi (`eval/results_deepseek/report.md` và `eval/results_qwen4/report.md`):

| Chỉ tiêu | `Qwen2.5-7B` (Ollama, RTX 4060) | `DeepSeek V4.1 Flash` (API)* | `Qwen 4 (35B-A3B)` (Ollama, Colab) |
|---|---:|---:|---:|
| Đúng đủ ý (`corr=2`, 130 câu) | 75,4% (98/130) | **86,2% (112/130)** | 85,4% (111/130) |
| Correctness (`0–1`) | 78,5% | 86,5% | **86,9%** |
| Faithfulness (`0–1`) | 76,2% | **94,2%** | 90,4% |
| Nhóm bảng (`table`, 21 câu) | 42,9% (9/21) | **81,0% (17/21)** | **81,0% (17/21)** |
| Tệp đính kèm (`attachment`, 20 câu) | 70,0% (14/20) | **75,0% (15/20)** | **75,0% (15/20)** |
| Nhiều ý (`multi`, 10 câu) | 40,0% (4/10) | 40,0% (4/10) | **70,0% (7/10)** |
| Không có đáp án (20 câu) | 90,0% (18/20) | **100,0% (20/20)** | 95,0% (19/20) |
| Từ chối nhầm (110 câu) | **7,3% (8/110)** | 11,8% (13/110) | **7,3% (8/110)** |
| Refusal F1 | 78,3% | 75,5% | **80,9%** |
| Thời gian TB / câu | 6,72 s | 6,84 s | **4,51 s** |

*\*Lưu ý: `Qwen2.5-7B` và `Qwen 4` chạy trên cùng kho dữ liệu 407 bài / 3.215 đoạn (kiểm định McNemar hai phía: Qwen 4 vượt Qwen2.5-7B với $p = 0,015$ trên toàn bộ 130 câu và $p = 0,021$ ở nhóm bảng); `DeepSeek V4.1 Flash` chạy trên bản dữ liệu cập nhật sau gồm 444 bài / 3.363 đoạn.*

Chạy nhanh unit test và vẽ lại bộ biểu đồ:

```powershell
python eval/test_metrics.py
python docs/make_figures.py
```

## Cấu hình

Các tham số nằm trong `.env` (xem đầy đủ ở [`.env.example`](.env.example)):

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `LLM_PROVIDER` | Nhà cung cấp LLM mặc định: `ollama` / `api` | `ollama` |
| `OLLAMA_MODEL`, `OLLAMA_NUM_CTX` | Tên mô hình Ollama và độ dài ngữ cảnh | `qwen2.5:7b`, `8192` |
| `OLLAMA_REASONING_EFFORT` | Tắt/giới hạn thinking trên Ollama cho Qwen 3/4 (`none`, `low`…) | trống |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | API tương thích OpenAI cho chatbot | trống |
| `JUDGE_BASE_URL`, `JUDGE_API_KEY`, `JUDGE_MODEL` | API cho bước sinh test và chấm điểm `eval/` | rơi về `LLM_*` |
| `RETRIEVAL_MODE`, `RERANK`, `TOP_K` | Chế độ tìm kiếm (`vector`/`bm25`/`hybrid`), bật rerank, số đoạn | `hybrid`, `true`, `5` |
| `QUERY_DECOMPOSE`, `VERIFY_ANSWER` | Bật/tắt bước tách câu hỏi nhiều ý và bước tự soát | `true`, `false` |
| `UPDATE_TIME`, `SCHEDULER_ENABLED` | Giờ tự cập nhật hằng ngày và bật/tắt lịch | `12:00`, `true` |

## Cấu trúc thư mục

```text
├── config.py               tham số hệ thống, đọc từ .env
├── categories.json         15 chuyên mục thu thập từ hust.edu.vn
├── update.py               chạy 1 lượt cập nhật tăng dần (crawl -> tệp -> cắt đoạn -> vector)
├── requirements.txt        danh sách thư viện Python
├── crawler/
│   ├── crawl.py            thu thập bài viết hust.edu.vn
│   ├── tables.py           chuẩn hoá bảng HTML/PDF/DOCX sang Markdown
│   └── attachments.py      tải và trích nội dung PDF/DOCX trong RAM
├── rag/
│   ├── store.py            lớp lưu trữ SQLite (WAL + FTS5)
│   ├── chunk.py            cắt đoạn văn bản và bảng lặp tiêu đề
│   ├── vntok.py            tách từ tiếng Việt (pyvi) và chuẩn hoá số cho BM25
│   ├── index.py            lập chỉ mục và tìm kiếm hai tầng (Hybrid + Cross-Encoder)
│   ├── llm.py              giao tiếp Ollama / API tương thích OpenAI
│   ├── ask.py              quy trình hỏi đáp RAG và giao diện dòng lệnh
│   └── updater.py          cập nhật tăng dần và lịch chạy tự động
├── web/
│   ├── app.py              máy chủ FastAPI + SSE
│   └── static/             giao diện web 3 thẻ (HTML/CSS/JS)
├── eval/
│   ├── README.md           hướng dẫn chi tiết bộ đánh giá ba tầng
│   ├── data/               bộ 130 câu hỏi kiểm thử (testset.jsonl, testset_meta.json)
│   ├── results/            báo cáo tổng hợp 7 cấu hình Qwen2.5-7B & truy xuất
│   ├── results_deepseek/   báo cáo đối chiếu DeepSeek V4.1 Flash (API)
│   ├── results_qwen4/      báo cáo đối chiếu Qwen 4 (35B-A3B, Ollama trên Colab)
│   ├── gen_testset.py      sinh bộ câu hỏi phân tầng từ hust.db
│   ├── run_eval.py         chạy đánh giá từng cấu hình hoặc --retrieval-only
│   ├── judge.py            chấm chỉ số tự động và LLM chấm điểm
│   ├── judge_llm.py        client gọi API chấm điểm có retry backoff
│   ├── metrics.py          hàm tính Hit@k, MRR, Recall@k, Token F1, Number Recall, Refusal
│   ├── report.py           tổng hợp bảng kết quả và phân tích lỗi
│   └── test_metrics.py     unit test cho eval/metrics.py
└── docs/
    ├── make_figures.py     script vẽ các sơ đồ và biểu đồ báo cáo (300 DPI)
    └── figures/            các hình minh hoạ kiến trúc, dữ liệu, giao diện và kết quả
```

## Ghi chú

- Đây là dự án học tập. Bộ thu thập tuân thủ `robots.txt` của `hust.edu.vn`, chỉ truy cập trang tin công khai và nghỉ 1–2 giây giữa các yêu cầu.
- Nội dung bài viết thuộc bản quyền Đại học Bách khoa Hà Nội. Repo không lưu sẵn `data/hust.db` và các tệp kết quả thô `eval/results/*/` (đã nằm trong `.gitignore`); chạy `python update.py` để tạo dữ liệu.
- Không đưa tệp `.env` chứa API key lên Git.
