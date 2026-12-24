# Tài liệu tổng hợp toàn bộ dự án: HUST News RAG

*(Bản tổng hợp đầy đủ, đối chiếu trực tiếp từ mã nguồn và kết quả thực nghiệm, phục vụ soạn slide báo cáo học phần Nhập môn Trí tuệ Nhân tạo — Đại học Bách khoa Hà Nội.)*

---

## 1. Tổng quan bài toán & Mục tiêu

### 1.1. Bối cảnh & Vấn đề
- Cổng thông tin **hust.edu.vn** đăng tải hàng trăm bài tin, thông báo tuyển sinh, đào tạo, học bổng, tuyển dụng… dưới nhiều định dạng phức tạp (**văn bản, bảng HTML, tệp đính kèm PDF/DOCX nhiều trang**).
- Người dùng khó tìm nhanh thông tin chi tiết (điểm chuẩn một năm cụ thể, điều kiện một vị trí tuyển dụng trong PDF 20 trang, chỉ tiêu trong bảng…).
- Các LLM đa dụng (như ChatGPT/Qwen gốc) gặp 3 hạn chế: **(1)** không cập nhật tin nội bộ mới nhất của trường, **(2)** dễ **ảo giác (hallucination)** khi bị hỏi số liệu cụ thể, **(3)** không dẫn link bài nguồn để kiểm chứng.

### 1.2. Giải pháp & Mục tiêu hệ thống
Xây dựng **HUST News RAG** — chatbot hỏi đáp tiếng Việt theo kiến trúc **RAG (Retrieval-Augmented Generation)** với 5 mục tiêu:
1. **Trả lời đúng dựa trên dữ liệu thật** từ `hust.edu.vn` (bao gồm cả **bảng biểu** và **tệp đính kèm PDF/DOCX**).
2. **Có trích dẫn nguồn `[n]`** gắn trực tiếp link bài gốc và tệp đính kèm.
3. **Biết từ chối thay vì bịa** khi kho dữ liệu không có thông tin.
4. **Gọn nhẹ, chạy được trên máy cá nhân** (1 file SQLite duy nhất, không cần server Vector DB riêng; hỗ trợ chạy LLM local qua Ollama **\$0** hoặc đổi sang API tương thích OpenAI).
5. **Tự động cập nhật tăng dần** (chỉ tải/xử lý bài mới) và có **hệ thống đánh giá định lượng (Eval)** riêng để kiểm chứng từng thành phần.

---

## 2. Kiến trúc tổng thể & Công nghệ sử dụng

### 2.1. Sơ đồ kiến trúc 2 luồng (Offline Ingest & Online Query)

```mermaid
flowchart TB
    subgraph Offline["1. Luồng thu thập & lập chỉ mục (Offline — update.py)"]
        W["hust.edu.vn<br/>15 chuyên mục"] --> CR["crawler/crawl.py<br/>requests + BeautifulSoup"]
        CR --> TB["crawler/tables.py<br/>Bảng HTML/PDF/DOCX -> Markdown"]
        CR --> AT["crawler/attachments.py<br/>Đọc PDF/DOCX trong RAM"]
        CR & AT --> DB[("data/hust.db (SQLite + WAL)<br/>articles · chunks · attachments · FTS5")]
        DB --> CH["rag/chunk.py<br/>Cắt text (400 từ) & bảng (250 từ)"]
        CH --> VT["rag/vntok.py<br/>pyvi (word+syllable) + number_tokens"]
        CH --> EM["rag/index.py<br/>multilingual-e5-small (vector 384d)"]
        VT & EM --> DB
    end

    subgraph Online["2. Luồng hỏi đáp (Online — rag/ask.py)"]
        U["Người dùng"] --> CD["Viết lại câu nối tiếp<br/>(condense, nếu có history)"]
        CD --> DC["Tách câu nhiều ý<br/>(decompose, tối đa 3 câu con)"]
        DC --> R1["Tầng 1: Hybrid Search<br/>0.6×Vector + 0.4×BM25 -> Top 15"]
        DB -.-> R1
        R1 --> R2["Tầng 2: Cross-Encoder Rerank<br/>0.7×Rerank + 0.3×Hybrid + Recency -> Top 5"]
        R2 --> LIN["linearize_tables + SYSTEM_PROMPT"]
        LIN --> LLM["LLM<br/>Qwen 2.5 7B (Ollama) / API OpenAI"]
        LLM --> VF["Tự soát (verify, mặc định TẮT)"]
        VF --> OUT["Câu trả lời + [n] + Link nguồn gốc"]
    end
```

### 2.2. Bảng công nghệ (Tech Stack)

| Thành phần | Công nghệ / Model | Vai trò |
|---|---|---|
| **Crawler** | `requests`, `BeautifulSoup4`, `lxml` | Thu thập HTML tĩnh từ 15 chuyên mục `hust.edu.vn` |
| **Đọc file đính kèm** | `pdfplumber`, `python-docx` | Trích văn bản & bảng từ PDF/DOCX ngay trong RAM (`.doc` dùng LibreOffice nếu có) |
| **Lưu trữ & BM25** | **SQLite** (WAL mode) + **FTS5** | Lưu bài viết, chunk, attachment, vector `float32` và chỉ mục ngược BM25 trong **1 file** |
| **Tách từ tiếng Việt** | `pyvi` (`word+syllable`) + regex số | Tokenize tiếng Việt cho BM25, giữ nguyên cụm số thập phân/ngày tháng |
| **Embedding (Vector)** | `intfloat/multilingual-e5-small` | Biểu diễn ngữ nghĩa đa ngôn ngữ (có tiền tố `query:` / `passage:`) |
| **Reranker** | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | Chấm điểm lại trực tiếp cặp `(câu hỏi, đoạn văn)` trên top 15 ứng viên |
| **LLM sinh câu trả lời** | **Ollama (`qwen2.5:7b`)** hoặc API OpenAI-compatible | Trả lời tiếng Việt có trích dẫn `[n]` (`num_ctx = 8192`, `temperature = 0.1`) |
| **Web App** | **FastAPI**, `uvicorn`, **SSE**, HTML/CSS/JS thuần | Giao diện chat streaming 3 tab + lịch tự cập nhật |
| **Đánh giá (Eval)** | Module `eval/` (Python) + **OpenAI `gpt-6.1-terra`** | Sinh bộ test 130 câu, chấm tự động + LLM-as-a-Judge, chạy Qwen 2.5 7B cục bộ trên **RTX 4060 8 GB** |

### 2.3. Cấu trúc mã nguồn

```text
chatbot_ai_hust/
├── config.py              # Tập trung toàn bộ tham số, đọc từ .env
├── categories.json        # 15 chuyên mục cần crawl (mỗi mục tối đa 50 bài mới nhất)
├── update.py              # 1 lượt cập nhật tăng dần: crawl -> file đính kèm -> chunk -> embed
├── crawler/               # crawl.py, attachments.py, tables.py
├── rag/                   # store.py, chunk.py, vntok.py, index.py, llm.py, ask.py, updater.py
├── web/                   # app.py (FastAPI + SSE) và static/ (index.html, app.js, style.css)
└── eval/                  # Bộ đánh giá (phần thực hiện & kiểm chứng)
    ├── gen_testset.py     # Sinh bộ test phân tầng 130 câu
    ├── run_eval.py        # Chạy chatbot (hoặc --retrieval-only), hỗ trợ --resume & preflight
    ├── judge_llm.py       # Client OpenAI-compatible (retry 429/5xx, tương thích reasoning model)
    ├── judge.py           # Chấm chỉ số tự động + LLM-as-a-Judge
    ├── metrics.py         # Các hàm đo thuần Python (Hit@k, MRR, Recall@k, F1, Refusal...)
    ├── report.py          # Tổng hợp report.md + summary.json + 10 lỗi tiêu biểu
    └── test_metrics.py    # 7 bộ unit test kiểm thử metrics.py
```

---

## 3. Chi tiết luồng dữ liệu (Offline Pipeline)

### Bước 1 — Crawl bài viết (`crawler/crawl.py`)
- Quét **15 chuyên mục** khai báo trong `categories.json` (tối đa **50 bài mới nhất/mục**).
- Website `hust.edu.vn` chạy NukeViet (HTML tĩnh), link bài có dạng `...-<số>.html`.
- **Khử trùng theo ID bài viết** (vì 1 bài thường xuất hiện ở nhiều chuyên mục với URL khác nhau — các chuyên mục được gom đủ vào cột `categories`).
- **Crawl lịch sự & bền bỉ:** chỉ truy cập trang tin công khai, đặt `User-Agent` rõ ràng, nghỉ ngẫu nhiên **1–2 giây** giữa các request (`polite_get`), tự retry tối đa 3 lần với backoff khi gặp lỗi 429/5xx.

### Bước 2 — Xử lý tệp đính kèm & bảng biểu (`crawler/attachments.py`, `tables.py`)
- Tải tệp đính kèm (chỉ từ tên miền `hust.edu.vn`) **thẳng vào RAM (`io.BytesIO`)**, không lưu rác ra ổ đĩa; chỉ lưu phần chữ đã trích vào SQLite.
- Giới hạn an toàn: tối đa **20 MB/file**, **40 trang/PDF**, **15.000 từ/file**.
- **Bảo toàn cấu trúc bảng (`tables.py`):** thay vì làm phẳng từng ô thành 1 dòng (khiến LLM mất liên kết người–số liệu), mọi bảng HTML/PDF/DOCX đều được chuẩn hoá (bỏ hàng/cột rỗng, bỏ bảng dàn trang 1 cột/1 hàng) và chuyển sang **bảng Markdown**.

### Bước 3 — Cắt đoạn thông minh (`rag/chunk.py`)
- **Văn bản thường:** cắt theo đoạn/câu, kích thước mục tiêu **~400 từ** (tối đa 500 từ), **chồng lấn (overlap) 50 từ** để không đứt ngữ cảnh ở ranh giới; đoạn cuối quá ngắn (`< 100 từ`) được gộp vào đoạn trước.
- **Bảng Markdown:** tách riêng khỏi văn bản thường; lấy **1–3 dòng chú thích** ngay phía trên bảng (≤ 40 từ) và cắt theo hàng sao cho mỗi đoạn **≤ 250 từ**, **luôn lặp lại chú thích + hàng tiêu đề cột** ở mọi đoạn bảng.
- **Làm giàu ngữ cảnh trước khi lập chỉ mục (`embed_text`):** mọi đoạn đều được gắn đầu đề:
  ```text
  [Tiêu đề bài viết] (YYYY-MM-DD)
  Tệp đính kèm: <tên file>   (nếu xuất phát từ file đính kèm)
  <nội dung đoạn>
  ```

### Bước 4 — Tách từ tiếng Việt & số hoá cho BM25 (`rag/vntok.py`)
- Chế độ mặc định **`word+syllable`**: dùng `pyvi` tách từ ghép (vd. `giảng_viên`) **đồng thời** giữ cả âm tiết lẻ (`giảng`, `viên`) → vừa khớp chính xác cụm từ, vừa khớp được tên riêng lẻ.
- **Mẹo xử lý số (`number_tokens`):** chuyển các số có dấu phân cách như `69,44` / `69.44` → `n69_44`, ngày `15/10/2026` → `n15_10_2026` để không bị tách rời thành các số phổ thông (`69`, `44`).

### Bước 5 — Lưu trữ & cập nhật tăng dần (`rag/store.py`)
- Gom tất cả vào **1 file `data/hust.db`** bật chế độ **WAL** (web vẫn đọc song song khi đang cập nhật) với 4 bảng chính (`articles`, `chunks`, `attachments`, `meta`) và bảng ảo `fts_word_syllable` (BM25).
- So sánh `content_hash` / `chunked_hash` và `chunker_version` → khi chạy lại `update.py`, **chỉ cắt đoạn và embed các bài mới hoặc bài bị sửa**.

### 3.1. Thống kê thực tế kho dữ liệu snapshot dùng để đánh giá
- **Dung lượng file DB:** `data/hust.db` = **31.27 MB** (tất cả trong 1 file).
- **Thời gian bài viết:** từ `2016-08-04` đến `2026-12-15`.
- **Tổng số bài viết (sau khử trùng 15 chuyên mục):** **407 bài**.
- **Tổng số tệp đính kèm:** **451 file** (đã xử lý 100%): **370 đọc thành công (`ok`)**, 52 file ảnh scan không có chữ (`no_text`), 26 file `.doc` cũ chưa có LibreOffice (`unsupported`), 2 lỗi tải (`error`), 1 quá dung lượng (`too_large`).
- **Tổng số đoạn văn (chunks):** **3.215 đoạn** (đã embed đủ **3.215/3.215**):
  - Bảng số liệu (`table`): **1.369 đoạn** (42.6%) — *chứng tỏ dữ liệu đại học cực giàu bảng biểu!*
  - Văn bản bài viết (`text`): **1.114 đoạn** (34.6%)
  - Văn bản từ tệp đính kèm (`attachment`): **732 đoạn** (22.8%)

---

## 4. Chi tiết luồng hỏi đáp RAG (Online Pipeline)

1. **Hiểu câu hỏi nối tiếp (`condense`):** Nếu người dùng chat nhiều lượt (giữ **3 lượt** gần nhất), LLM viết lại câu hỏi nối tiếp (*"còn năm ngoái thì sao?"*) thành câu hỏi độc lập.
2. **Tách câu hỏi nhiều ý (`QUERY_DECOMPOSE`, mặc định BẬT):**
   - Cổng lọc sơ bộ `looks_multi_part`: kích hoạt khi câu hỏi chứa `" và "`, `";"`, `" đồng thời "`, hoặc `> 1` dấu `?`.
   - Gọi LLM tách thành **tối đa 3 câu hỏi con** độc lập, đủ chủ ngữ.
3. **Tìm kiếm 2 tầng (`rag/index.py`):**
   - **Tầng 1 — Hybrid Retrieval (60% Vector + 40% BM25):**
     - Nhánh Vector (`multilingual-e5-small`) lấy top **100** đoạn (cosine similarity trên vector đã chuẩn hoá L2).
     - Nhánh BM25 (SQLite FTS5) lấy top **100** đoạn.
     - Chuẩn hoá điểm vector về `[0, 1]` theo min–max toàn bộ DB hợp lệ; chuẩn hoá BM25 về `[0, 1]` bằng cách chia cho max; trộn theo công thức:
       $$\text{hybrid} = 0.6 \times \text{vector\_norm} + 0.4 \times \text{bm25\_norm}$$
     - Chọn ra **15 ứng viên** tốt nhất (`RERANK_CANDIDATES = 15`).
   - **Tầng 2 — Cross-Encoder Rerank + Recency + Đa dạng hoá:**
     - `mmarco-mMiniLMv2-L12-H384-v1` đọc trực tiếp cặp `(câu hỏi, embed_text)` (`max_length = 512`) cho cả 15 ứng viên.
     - Trộn điểm cuối:
       $$\text{score} = 0.7 \times \text{rerank\_norm} + 0.3 \times \text{hybrid\_norm}$$
     - **Ưu tiên bài mới (Recency):** nếu câu hỏi có từ chỉ thời gian (*"gần đây", "mới nhất", "sắp tới"*), cộng thêm $0.15 \times 0.5^{\text{tuổi\_bài} / 60}$; nếu 2 đoạn chênh điểm `< 0.02`, ưu tiên bài mới hơn.
     - **Chọn Top 5 (`TOP_K = 5`):** mỗi bài viết tối đa **2 đoạn** (trừ đoạn có điểm chuẩn hoá `≥ 0.8` để không chặn bảng dài); nếu có nhiều câu hỏi con thì lấy **xoay vòng (round-robin)** để ý nào cũng có tài liệu.
4. **Định dạng ngữ cảnh & gọi LLM (`rag/ask.py`):**
   - Các đoạn bảng được chuyển qua **`linearize_tables`** thành dạng `- Tên cột: giá trị; ...` (bỏ ô trống) để model nhỏ đỡ đọc nhầm cột.
   - Đánh số `[1]..[5]` và gửi kèm **`SYSTEM_PROMPT`** gồm **7 quy tắc bắt buộc**: chỉ dùng tài liệu được cấp, không có thì trả lời đúng câu `"Không tìm thấy thông tin này trong các bài viết đã thu thập."`, ngắn gọn ≤ ~5 câu, giữ chính xác tên/số/ngày, gắn `[n]` sau mỗi ý.
5. **Tự soát câu trả lời (`VERIFY_ANSWER`, mặc định TẮT) & gắn nguồn:**
   - Nếu bật, gọi LLM lần nữa kèm cảnh báo các con số xuất hiện trong nháp nhưng không thấy trong tài liệu (`unsupported_numbers`) để tự kiểm tra/viết lại.
   - Tự động trích các số `[n]` hợp lệ để gắn danh sách **link bài gốc + link tệp đính kèm** (không cho LLM tự bịa URL).

---

## 5. Ứng dụng Web & Tự động cập nhật (`web/app.py`)

- **Backend:** **FastAPI** + **Server-Sent Events (SSE)** (trả từng mẩu chữ streaming `status → chunks → delta → final` để người dùng không phải đợi trắng màn hình). Khi khởi động có luồng **warmup** nạp sẵn chỉ mục + model.
- **API chính:** `GET /api/status`, `POST /api/chat`, `GET /api/search`, `GET /api/articles`, `GET/POST /api/update` (hỗ trợ bảo vệ bằng `ADMIN_TOKEN`).
- **Frontend (HTML/CSS/JS thuần, 3 tab):**
  1. **Hỏi đáp:** chọn LLM (`Ollama` / `API`), lọc theo chuyên mục và khoảng ngày, bấm vào `[n]` xem đúng đoạn tài liệu gốc, hỏi nối tiếp nhiều lượt.
  2. **Bài viết:** tìm kiếm và đọc toàn bộ bài đã thu thập + trạng thái file đính kèm.
  3. **Hệ thống:** xem thống kê DB, lịch cập nhật, nút **Cập nhật ngay** kèm log trực tiếp.
- **Lịch tự động:** `DailyScheduler` chạy `update.py` hằng ngày lúc **12:00** (có cơ chế chạy bù nếu lỡ giờ do tắt máy và file khoá `.update.lock` chống chạy trùng).

---

## 6. Thiết kế đánh giá hệ thống (Evaluation)

### 6.1. Hạ tầng & Công cụ thực hiện (đồng nhất trên máy RTX 4060 8 GB)
Toàn bộ thực nghiệm (cả 4 cấu hình tầng tìm kiếm lẫn 3 cấu hình đường ống Qwen 2.5 7B) được chạy trên cùng một máy tính Windows cài **NVIDIA GeForce RTX 4060 Laptop GPU (8 GB VRAM, CUDA 13.2)** để đảm bảo tốc độ đo đạc đồng nhất và sát với môi trường chạy demo thực tế:
- **Thu thập & tiền xử lý:** chạy `python update.py` đóng băng snapshot `data/hust.db` (407 bài / 3.215 đoạn), chạy unit test `eval/test_metrics.py` (**7/7 PASS**).
- **Chạy LLM cục bộ qua Ollama (`qwen2.5:7b`, Q4\_K\_M):** nạp **100% lên GPU RTX 4060** (~4,7–6,5 GB VRAM tuỳ `OLLAMA_NUM_CTX`), còn `e5-small` và `CrossEncoder` chạy trên CPU để không tranh VRAM 8 GB với Ollama. Mọi lệnh hỗ trợ `--resume` lưu ngay từng câu.
- **Giám khảo độc lập (LLM-as-a-Judge):** dùng **OpenAI `gpt-6.1-terra`** (khác họ và mạnh hơn Qwen 2.5 7B để **giảm thiên vị tự chấm**).

### 6.2. Cách xây dựng bộ test chuẩn 130 câu (`eval/gen_testset.py`)
Sinh từ snapshot cố định `data/hust.db` (407 bài / 3.215 đoạn), cố định `seed = 42`, lọc bỏ đoạn `< 60 từ`, cấm các từ phụ thuộc ngày chạy (*"gần đây", "năm nay", "sắp tới", "bài viết này"* — kiểm tra regex được **0/130 câu vi phạm**):

| Nhóm câu hỏi (`qtype`) | Số câu | Tỉ lệ | Cách sinh & Mục đích kiểm tra |
|---|---:|---:|---|
| `factoid` | **34** | 26.2% | Lấy mẫu phân tầng từ văn bản thường (~60% trong 100 câu đơn, ưu tiên mỗi bài 1 đoạn). Hỏi sự kiện, nhân vật, nội dung. |
| `number` | **25** | 19.2% | Trọng tâm đáp án là con số, mốc thời gian, điểm chuẩn, kinh phí, chỉ tiêu. |
| `table` | **21** | 16.2% | Lấy mẫu từ các đoạn bảng (~20% trong 100 câu đơn). Kiểm tra năng lực đọc hàng–cột. |
| `attachment` | **20** | 15.4% | Lấy mẫu từ tệp PDF/DOCX đính kèm (~20% trong 100 câu đơn). Kiểm tra trích xuất từ tài liệu dài. |
| `multi` | **10** | 7.7% | Ghép 2 đoạn từ **2 bài viết khác nhau** thành 1 câu dạng *"A và B?"* (lưu cả 2 `gold_article_ids`). Kiểm tra tách câu hỏi & `Recall@5`. |
| `unanswerable` | **20** | 15.4% | **15 câu `near_miss`** (hỏi đúng sự kiện trong 1 bài thật nhưng hỏi 1 chi tiết bài không nêu, vd. thời lượng tham luận, phiên bản GAMS) + **5 câu `out_of_scope`** (lương, mật khẩu, điểm riêng). Kiểm tra chống bịa. |
| **Tổng cộng** | **130** | **100%** | 110 câu có đáp án + 20 câu phải từ chối |

### 6.3. Hệ thống chỉ số 3 tầng (vì sao phải chia?)
Để phân biệt rõ lỗi do **tìm sai bài**, **LLM đọc sai/bịa**, hay **không biết từ chối**, hệ thống chấm tách bạch 3 tầng:

| Tầng | Chỉ số | Công thức / Thang đo | Ý nghĩa |
|---|---|---|---|
| **1. Retrieval** *(tự động)* | **Hit@1, Hit@5** | 0 hoặc 1 (tính trên 110 câu có đáp án) | Có tìm trúng ít nhất 1 bài nguồn chuẩn trong top 1 / top 5 không? |
| | **MRR** | $\text{TB}(1 / \text{rank đầu tiên đúng})$ | Bài nguồn đúng xếp càng cao (gần #1) càng gần `1.0`. |
| | **Recall@5** | $\frac{\|\text{top5} \cap \text{gold}\|}{\|\text{gold}\|}$ | Tìm đủ bao nhiêu % bài nguồn cần thiết (quan trọng cho `multi` cần 2 bài). |
| **2. Generation** *(Judge + tự động)* | **Accuracy (`corr=2`)** | % câu đạt `2/2` (judge chấm `0/1/2`) | Tỉ lệ câu trả lời **đúng đầy đủ** các ý chính, tên, số, ngày (chặt nhất). |
| | **Correctness (`0–1`)** | $\text{TB}(\text{correctness}) / 2$ | Có tính điểm `1/2` cho câu đúng một phần. |
| | **Faithfulness (`0–1`)** | $\text{TB}(\text{faithfulness}) / 2$ | Mọi ý/con số có căn cứ trực tiếp trong `context` truy xuất không? |
| | **Token F1** | F1 mức từ tiếng Việt (đã bỏ `[n]`) | Độ trùng từ với đáp án chuẩn (chỉ số tham khảo tự động). |
| | **Num Recall** | % số trong đáp án chuẩn có ở câu trả lời | Đo độ chính xác con số (khớp cả `1.200` và `1200`, bỏ `[n]`). |
| | **Cite Prec** | % số `[n]` trỏ đúng bài `gold` | Đo độ tin cậy của trích dẫn nguồn. |
| **3. Refusal** *(tự động)* | **Refusal F1** | F1 trên nhãn `(unanswerable, refused)` | Cân bằng giữa từ chối đúng câu không có dữ liệu và không từ chối nhầm. |
| | **False Refusal** | $FP / (FP + TN)$ | % câu **có đáp án** nhưng bot từ chối nhầm (càng thấp càng tốt). |

---

## 7. Kết quả thực nghiệm chi tiết (7 cấu hình trên RTX 4060 8 GB — 130/130 câu, 0 lỗi)

### 7.1. Bảng tổng quan toàn bộ 7 cấu hình

| Lần chạy (`tag`) | LLM | Chế độ | Hợp lệ/Lỗi | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@5 | MRR | Token F1 | Num Recall | Refusal F1 | False Refusal | Thời gian TB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`qwen_default`** | `ollama:qwen2.5:7b` | hybrid + rerank + decompose | 130/0 | **75.4%** *(98/130)* | **78.5%** | 76.2% | **97.3%** | 0.905 | **0.523** | 75.0% | **78.3%** | **7.3%** | 6.72s |
| **`qwen_nodecompose`** | `ollama:qwen2.5:7b` | hybrid + rerank *(tắt decompose)* | 130/0 | 74.6% *(97/130)* | 77.7% | **79.2%** | **97.3%** | **0.916** | 0.510 | **78.4%** | 75.0% | 9.1% | **4.33s** |
| **`qwen_verify`** | `ollama:qwen2.5:7b` | hybrid + rerank + decompose + verify | 130/0 | 73.8% *(96/130)* | **78.8%** | 78.8% | **97.3%** | 0.905 | 0.519 | 77.8% | **78.3%** | **7.3%** | 8.05s |
| **`retr_bm25`** | retrieval-only | bm25 + rerank | 130/0 | — | — | — | **98.2%** | 0.908 | — | — | — | — | 1.88s |
| **`retr_hybrid`** | retrieval-only | hybrid + rerank | 130/0 | — | — | — | 97.3% | **0.916** | — | — | — | — | 2.40s |
| **`retr_hybrid_norerank`** | retrieval-only | hybrid *(tắt rerank)* | 130/0 | — | — | — | 97.3% | 0.911 | — | — | — | — | **0.13s** |
| **`retr_vector`** | retrieval-only | vector + rerank | 130/0 | — | — | — | 92.7% | 0.852 | — | — | — | — | 1.61s |

### 7.2. Thí nghiệm 1 — Ablation tầng Tìm kiếm (4 cấu hình `retr_*`)

| Cấu hình | Hit@5 | MRR | Hit@1 (`factoid`) | Hit@1 (`table`) | Hit@1 (`attachment`) | Recall@5 (`multi`) | Thời gian TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`retr_hybrid`** | 97.3% | **0.916** | **97.1%** | **85.7%** | **85.0%** | 70.0% | 2.40s |
| **`retr_bm25`** | **98.2%** | 0.908 | 94.1% | 81.0% | 80.0% | 60.0% | 1.88s |
| **`retr_hybrid_norerank`** | 97.3% | 0.911 | **97.1%** | 71.4% | **85.0%** | **85.0%** | **0.13s** |
| **`retr_vector`** | 92.7% | 0.852 | 85.3% | 81.0% | 80.0% | 55.0% | 1.61s |

**Phát hiện chính:**
- **Vector thuần yếu nhất (`92.7%` Hit@5, `0.852` MRR):** vì tin tức HUST nhiều tên riêng, mã ngành (`IT-E7`, `IT-E10`), tên chương trình (`HUST-NATV`, `ITEC 2025-26`), tên file PDF — BM25 (`pyvi` `word+syllable` + `number_tokens`) bắt từ khoá chính xác vượt trội.
- **Hybrid + Rerank cân bằng tốt nhất (`MRR = 0.916` cao nhất):** `retr_bm25` chỉ hơn đúng **1 câu** ở Hit@5 (`108/110` vs `107/110`), nhưng `retr_hybrid` xếp bài đúng lên vị trí #1 tốt hơn trên `factoid`, `table`, `attachment` và vượt trội ở `multi` (`70%` vs `60%`).
- **Tác dụng & chi phí của Reranker:** bật Rerank giúp **Hit@1 của `table` tăng +14.3%** (`71.4% → 85.7%`, MRR `0.819 → 0.905`), nhưng làm thời gian tìm kiếm tăng **~18 lần** trên CPU (`0.13s → 2.40s`).

### 7.3. Thí nghiệm 2 — Ablation pipeline LLM & Chi tiết theo 6 loại câu hỏi

| Loại câu hỏi (`qtype`) | N | `qwen_default` Acc (Hit@5 / Rec@5) | `qwen_nodecompose` Acc (Hit@5 / Rec@5) | `qwen_verify` Acc (Faith) |
|---|---:|---:|---:|---:|
| `factoid` | 34 | **91.2%** (100% / 100%) | **91.2%** (100% / 100%) | 88.2% (**89.7%**) |
| `unanswerable` | 20 | **90.0%** (—) | **90.0%** (—) | **90.0%** (**92.5%**) |
| `number` | 25 | **88.0%** (92% / 92%) | **88.0%** (92% / 92%) | **88.0%** (84.0%) |
| `attachment` | 20 | **70.0%** (95% / 95%) | 65.0% (100% / 100%) | 65.0% (**75.0%**) |
| `multi` | 10 | **40.0%** (100% / **100%**) | 10.0% (100% / 70%) | **40.0%** (50.0%) |
| `table` | 21 | 42.9% (100% / 100%) | **57.1%** (95.2% / 95.2%) | 42.9% (**59.5%**) |

- **Thống kê từ chối:** `qwen_default` và `qwen_verify` cùng đạt **TP=18, FP=8, FN=2, TN=102** (`Refusal F1 = 78.3%`); `qwen_nodecompose` là **TP=18, FP=10, FN=2, TN=100** (`Refusal F1 = 75.0%`).

**Phát hiện chính:**
- **`QUERY_DECOMPOSE` hiệu quả rõ rệt trên câu nhiều ý (`multi`):** kéo `Recall@5` từ **70% → 100%**, tăng `Accuracy` **gấp 4 lần (10% → 40%)** và `Correctness` từ **25% → 60%**, giảm từ chối nhầm (**9.1% → 7.3%**). *Đánh đổi:* chậm thêm ~2.4s/câu (`4.33s → 6.72s`) và làm tụt nhóm `table` (**57.1% → 42.9%**) do tách nhầm câu bảng có chữ `"và"` trong tên đơn vị.
- **`VERIFY_ANSWER` không nên bật cho Qwen 7B:** chậm thêm 1.33s/câu (lên **8.05s**), tăng nhẹ Faithfulness (**76.2% → 78.8%**) nhưng **Accuracy giảm (75.4% → 73.8%)** do model 7B đôi lúc tự sửa đúng thành sai → **xác nhận thực nghiệm** quyết định tắt mặc định trong `config.py`.

---

## 8. Đánh giá thẳng thắn: Hệ thống có đủ tốt không? Nhanh hay chậm?

### 8.1. Hệ thống phản hồi có đủ tốt không?
- **Đủ tốt cho mục đích học tập & hỏi đáp tin tức thông thường:** `factoid` (**91.2%**), `number` (**88.0%**), từ chối bịa **90.0%** (18/20 câu, ngay cả khi có 15 câu bẫy `near_miss` khó), trích dẫn `[n]` trỏ đúng nguồn cao (**75%–94%** tuỳ nhóm).
- **Chưa đủ tin cậy cho tra cứu bảng số liệu quan trọng:** `table` chỉ đạt **42.9%** (`qwen_default`) / **57.1%** (`qwen_nodecompose`) dù tìm đúng bài **95–100%**. **Nút thắt nằm ở năng lực đọc hiểu bảng và tổng hợp nhiều ý của LLM 7B (~22% khoảng cách so với Hit@5 97.3%)**, không phải tầng tìm kiếm.

### 8.2. Hệ thống trả lời nhanh hay chậm?
- **Tìm kiếm không Rerank:** **0.13s/câu** (median 0.04s) → gần như tức thì.
- **Tìm kiếm có Rerank:** **1.61–2.40s/câu** trên CPU. Trong `rag/index.py` (dòng 35 & 43), cả embedding lẫn Cross-Encoder đang chạy `device="cpu"` — đây là lựa chọn có chủ đích trên GPU 8 GB như RTX 4060 để chừa trọn 8 GB VRAM cho Qwen 2.5 7B (`100% GPU`, ~5,0 GB VRAM ở ngữ cảnh 4096 khi chạy cùng OBS và ~6,2 GB ở ngữ cảnh 8192).
- **Trọn luồng có Qwen 2.5 7B (Ollama trên RTX 4060 8 GB):**
  - `qwen_nodecompose`: **4.33s/câu** (median 4.00s) → rất mượt khi sử dụng thực tế.
  - `qwen_default`: **6.72s/câu** (median 5.38s) → phản hồi tốt nhờ SSE streaming hiện chữ dần.
  - `qwen_verify`: **8.05s/câu** (median 7.15s) → chậm hơn mà Accuracy lại giảm.
- *(Trên laptop không có GPU rời, người dùng có thể đổi ngay sang chế độ API tương thích OpenAI trên giao diện Web.)*

### 8.3. Phân tích lỗi tiêu biểu (Error Analysis)
1. **Đọc bảng số liệu / nhầm đợt tương tự (`q_002` — `table`):** hỏi đợt tuyển dụng năm 2023 theo *Đề án Tạo nguồn giảng viên* (đáp án: Toán Cơ bản 1, Toán ứng dụng 1), bot lấy nhầm bảng *Đợt 3 năm 2023* và ghi sai số lượng.
2. **Nhầm năm/phiên bản cùng chủ đề (`q_069`, `q_089`, `q_076`):** nhầm điểm chuẩn 2024 với 2026 (`29,54`); nhầm chương trình HUST–NATV `2024–2025` (N5–N4) với `2024–2026` (N3); nhầm diện tích Cơ sở 2 Hưng Yên cũ (`68,21 ha`, `1.205 tỷ`) với bài công bố mới ngày 30/9/2026 (`70 ha`, `14.000 tỷ`).
3. **Suy diễn / bịa trên câu bẫy `near_miss` (`u_009` — `unanswerable`):** hỏi mỗi tham luận tại hội thảo tiếng Hàn trình bày bao nhiêu phút; tài liệu chỉ có lịch `8:45–9:15` và phiên toàn thể `9:45–11:30` — bot tính nhầm `8:45–9:15` thành 15 phút và gán cả phiên 1 giờ 45 phút cho một tham luận.
4. **Bước `verify` tự sửa đúng thành sai (`m_007` — `multi`):** ở `qwen_default` trả lời đúng Nguyễn Đức Duy trúng tuyển PhD tại *Đại học UNC Charlotte*, sang `qwen_verify` bị tự sửa sai thành *University of Florida*.
5. **Từ chối nhầm / bỏ sót do chunking (`q_014`, `q_035`, `q_047`):** tìm đúng bài (`Hit@5 = 1`) nhưng chi tiết nằm ở đoạn khác của PDF dài hoặc bị rớt khỏi top 5 (vd. thiếu gói *HustCare từ 300 triệu đồng/năm*).

---

## 9. Hạn chế & Hướng phát triển

### 9.1. Hạn chế (nêu trung thực trong báo cáo)
- **Về hệ thống:** (1) Đọc bảng bằng Qwen 7B còn yếu (42.9%); (2) cổng lọc `looks_multi_part` quá thô (`" và " in q`) hay tách nhầm tên đơn vị; (3) chưa tích hợp OCR cho **52 file PDF scan dạng ảnh** (`no_text`); (4) dễ nhầm các bài cùng chủ đề khác năm/đợt.
- **Về quy trình Eval:** (1) `MAX_CONTEXT_CHARS = 6000` trong `run_eval.py` cắt bớt phần cuối ngữ cảnh gửi cho judge nên một số câu `corr=2` bị chấm `faith=0` — **Faithfulness thực tế cao hơn mức 76–79% trong bảng**; (2) 10 câu `multi` ghép 2 bài ngẫu nhiên nên hơi gượng về ngữ cảnh tự nhiên; (3) bộ test sinh tự động vẫn cần bổ sung câu hỏi thực tế từ sinh viên.

### 9.2. Hướng phát triển (có cơ sở từ số liệu thực nghiệm)
1. **Tự nhận GPU cho Reranker khi VRAM rộng ($\ge 12$ GB):** đổi `device="cpu"` sang cấu hình linh hoạt (tự dùng CUDA trên GPU lớn để giảm tìm kiếm xuống `< 0.5s`, vẫn giữ CPU mặc định cho GPU 8 GB như RTX 4060 để không tranh VRAM với Qwen 7B; hoặc tắt Rerank trên máy yếu để đạt `0.13s`, giữ nguyên `97.3%` Hit@5).
2. **Tinh chỉnh tách câu hỏi:** lọc `"và"` nằm trong tên đơn vị quen thuộc của HUST và siết `DECOMPOSE_PROMPT` chỉ tách khi hỏi 2 sự kiện/đối tượng ở 2 bài khác nhau (lấy lại **+14%** nhóm `table`).
3. **Kiến trúc định tuyến thông minh (Smart Routing — Hybrid Local + Cloud):**
   - *Tách câu hỏi:* dùng API nhẹ (`gpt-4.1-mini` / `gpt-5.4-nano`, ~150 token/câu, rất rẻ và nhanh).
   - *Câu `factoid`/`number`/`unanswerable`:* giữ **Qwen 2.5 7B local (\$0)** trên RTX 4060 vì đã đạt **88–91%** với độ trễ chỉ ~4–6s.
   - *Câu có ngữ cảnh chứa bảng dài (`kind == 'table'`):* định tuyến sang API mạnh hơn để đẩy Accuracy vượt xa mốc **75.4%** với chi phí tối thiểu.
4. **Cải thiện xử lý dữ liệu:** thêm OCR cho PDF scan, thử tăng kích thước chunk bảng / gom nhóm các chunk thuộc cùng 1 bảng, lọc mềm theo năm trích xuất từ câu hỏi.

---

## 10. Gợi ý khung 15 slide & Bộ câu hỏi Q&A phản biện

### 10.1. Khung chia 15 slide (thời lượng trình bày ~12–15 phút)

| # | Tiêu đề slide | Nội dung trọng tâm | Gợi ý hình ảnh / biểu đồ |
|---:|---|---|---|
| 1 | **Trang bìa** | Tên đề tài: *HUST News RAG — Chatbot hỏi đáp tin tức ĐHBK Hà Nội*; tên 4 thành viên, GVHD, ngày báo cáo | Logo HUST + ảnh chụp UI chat |
| 2 | **Bài toán & Mục tiêu** | Khó khăn tìm tin/PDF/bảng trên `hust.edu.vn`; 3 hạn chế LLM gốc; 5 mục tiêu hệ thống | 3 icon (cập nhật, chống bịa, trích nguồn) |
| 3 | **Kiến trúc tổng thể** | Sơ đồ 2 luồng Offline Ingest & Online Query + bảng Tech Stack gọn | `fig1_architecture.png` |
| 4 | **Thu thập & Dữ liệu thực tế** | Crawl 15 chuyên mục (khử trùng ID, delay 1–2s), đọc PDF/DOCX trong RAM; snapshot **407 bài / 451 file / 3.215 đoạn / 31.3 MB** | `fig2_data_corpus.png` |
| 5 | **Tiền xử lý: Bảng, Chunking & Tiếng Việt** | Bảng -> Markdown + lặp caption/header (250 từ); `embed_text` gắn tiêu đề/ngày; `pyvi` `word+syllable` + `number_tokens` (`69,44 → n69_44`); 1 file SQLite WAL | `fig3_table_transform.png` |
| 6 | **Tìm kiếm 2 tầng (Retrieval)** | Tầng 1: `0.6×Vector + 0.4×BM25` → Top 15; Tầng 2: `0.7×Rerank + 0.3×Hybrid` + Recency → Top 5 (≤ 2 đoạn/bài) | `fig4_retrieval_funnel.png` |
| 7 | **Tách câu hỏi & Sinh câu trả lời** | `condense` (3 lượt), `decompose` (≤ 3 câu con), `linearize_tables`, `SYSTEM_PROMPT` 7 quy tắc, `verify` (tắt), tự gắn link `[n]` | Minh hoạ 1 bảng Markdown → dạng `Cột: giá trị` |
| 8 | **Giao diện Web & Demo RTX 4060** | FastAPI + SSE streaming, 3 tab (Hỏi đáp, Bài viết, Hệ thống), chạy `100% GPU` trên RTX 4060 8 GB, tự cập nhật 12:00 | `ui_chat_answer.png`, `ui_system.png`, `rtx4060_gpu_proof.png` |
| 9 | **Thiết kế Eval & Bộ test 130 câu** | Chạy toàn bộ 7 cấu hình trên RTX 4060 8 GB; bộ test 130 câu phân tầng 6 nhóm; **15 câu `near_miss`** | `fig5_testset_dist.png` |
| 10 | **Phương pháp chấm điểm 3 tầng** | Retrieval · Generation · Refusal; kết hợp công thức tự động + **LLM-as-a-Judge (`gpt-6.1-terra`)** khác họ Qwen | Sơ đồ 3 tầng chỉ số |
| 11 | **Kết quả 1: Ablation tầng Tìm kiếm** | Bảng 4 cấu hình `retr_*`: Vector 92.7% yếu nhất; Hybrid MRR cao nhất **0.916**; Rerank tăng `table` Hit@1 **+14.3%** (tốc độ `0.13s → 2.40s`) | `fig6_retrieval_ablation.png` |
| 12 | **Kết quả 2: Ablation pipeline Qwen (RTX 4060)** | Bảng 3 cấu hình `qwen_*`: `qwen_default` **75.4%** (`6.72s`) tốt nhất; `decompose` tăng `multi` **10% → 40%** (`Rec@5 70% → 100%`); `verify` chậm (`8.05s`) & giảm Accuracy (`73.8%`) | `fig7_qwen_ablation.png` |
| 13 | **Hiệu năng theo loại câu hỏi & Tốc độ** | `factoid` 91.2% · `unanswerable` 90% · `number` 88% · `attachment` 70% · `table` 42.9% · `multi` 40.0%; tốc độ thực tế 4–7s/câu | `fig8_hit_vs_accuracy.png` |
| 14 | **Phân tích lỗi tiêu biểu** | 4 ví dụ thật: `q_002` (bảng/đợt), `u_009` (bịa giờ hội thảo), `m_007` (verify sửa sai UNC Charlotte → Florida), `q_069` (nhầm năm) | Bảng 3 cột: Câu hỏi / Bot / Nguyên nhân |
| 15 | **Hạn chế, Hướng cải tiến & Kết luận** | Hạn chế (bảng, PDF scan, cắt context 6k khi chấm); Smart Routing (API nhẹ tách câu + Qwen 7B RTX 4060 câu thường + API mạnh câu bảng) | Bảng 3 dòng Smart Routing |

### 10.2. 8 câu hỏi giảng viên hay hỏi & cách trả lời ngắn gọn

1. **Tại sao không dùng Vector DB chuyên dụng (Chroma, Qdrant, Milvus) mà dùng SQLite?**
   → Dữ liệu quy mô ~3.200–vài chục nghìn đoạn nhân ma trận NumPy chỉ mất vài mili-giây; dùng SQLite (WAL + FTS5) gom cả metadata, BM25 và vector vào **1 file duy nhất (31 MB)**, không phải cài Docker hay server riêng, dễ triển khai local.
2. **Tại sao BM25 lại có Hit@5 (98.2%) cao hơn nhẹ Hybrid (97.3%) và cao hơn hẳn Vector (92.7%)?**
   → Chỉ hơn đúng **1 câu** (`108/110` vs `107/110`) vì tin tức đại học giàu tên riêng, mã ngành, số liệu mà BM25 (nhờ `pyvi` `word+syllable` + `number_tokens`) khớp rất mạnh. Tuy nhiên Hybrid lại **xếp hạng 1 tốt hơn** (`MRR 0.916` vs `0.908`, `factoid` Hit@1 `97.1%` vs `94.1%`) và `multi` Recall@5 cao hơn (`70%` vs `60%`).
3. **Tại sao không dùng F1/ROUGE/BLEU để chấm mà phải dùng LLM-as-a-Judge?**
   → Tiếng Việt diễn đạt rất đa dạng; bot trả lời đúng đầy đủ nhưng dài hơn đáp án chuẩn nên Token F1 chỉ ~`0.52` dù Accuracy là `75.4%`. Chúng em **kết hợp cả hai**: chỉ số tự động cho tìm kiếm/số/trích dẫn + **OpenAI `gpt-6.1-terra`** (khác họ model với Qwen 7B) chấm ngữ nghĩa `0/1/2` để tránh thiên vị tự chấm.
4. **Sao lại dùng cùng 1 model Qwen chạy 3 lần (`default`, `nodecompose`, `verify`)?**
   → Đó là *Ablation Study*: bật/tắt đúng 1 công tắc mỗi lần để đo đóng góp thực tế của từng thành phần, chứng minh `decompose` giúp `multi` tăng gấp 4 (`10% → 40%`, `Rec@5 70% → 100%`) còn `verify` không hiệu quả trên model 7B (`75.4% → 73.8%`).
5. **Tại sao `Hit@5` lên tới 97.3% mà `Accuracy` chỉ đạt 75.4%?**
   → `Hit@5` đo ở mức *tìm trúng bài viết*, còn khoảng hụt ~22% chủ yếu rơi vào nhóm **`table` (42.9%)** và **`multi` (40.0%)**: bảng/PDF dài bị cắt nhiều đoạn hoặc Qwen 7B nhầm dòng, nhầm đợt tuyển sinh/năm gần giống nhau (vd. `q_002`, `q_089`).
6. **Vì sao không tách câu hỏi bằng code regex thay vì LLM?**
   → Vì chữ `"và"` trong tiếng Việt thường nằm trong tên đơn vị (*"Khoa học và Công nghệ"*, *"Toán ứng dụng và Tin học"*) hoặc nối 2 thuộc tính của cùng 1 đối tượng; cắt chuỗi cơ học còn làm mất chủ ngữ ở vế sau. Hướng cải tiến là lọc tên đơn vị bằng code kết hợp model API nhẹ tách câu.
7. **Tại sao `e5-small` và `CrossEncoder` trong `rag/index.py` lại để `device="cpu"` dù máy có RTX 4060 8 GB?**
   → Vì `qwen2.5:7b` bản lượng tử hoá Q4\_K\_M cùng KV cache đã dùng khoảng 5,0–6,5 GB VRAM; để hai model tìm kiếm chạy trên CPU giúp chừa trọn 8 GB VRAM cho Ollama chạy `100% GPU` ổn định (~4,3–6,7s/câu) mà không bị tràn VRAM khi chạy cùng trình duyệt hoặc phần mềm quay màn hình.
8. **Nếu cho cải thiện tiếp 1 việc để tăng điểm mạnh nhất với chi phí thấp nhất, nhóm làm gì?**
   → Áp dụng **Smart Routing**: giữ Qwen 2.5 7B local trên RTX 4060 (\$0) cho câu thường (`88–91%`), dùng model API nhẹ cho bước tách câu hỏi sau khi lọc tên đơn vị, và chỉ đẩy ~16–20% câu liên quan **bảng số liệu dài** sang model API mạnh hơn.
