# Tài liệu thiết kế Slide báo cáo — HUST News RAG

> **Dành cho người làm slide:** Toàn bộ chữ đặt lên slide đã rút gọn theo từng khung, khớp 100% với báo cáo LaTeX (`Bao_cao_Do_an_HUST_News_RAG.pdf`) và bộ kết quả chạy thực nghiệm đồng nhất trên **NVIDIA GeForce RTX 4060 8 GB**.
> Toàn bộ hình ảnh độ phân giải cao nằm sẵn tại thư mục [`docs/figures/`](figures/).

---

## 0. Quy ước thiết kế nhanh

- **Tỉ lệ slide:** 16:9 (Widescreen).
- **Bảng màu (khớp với 12 hình PNG có sẵn):**
  - Màu nhấn chính (Đỏ Bách khoa): `#B91C1C`
  - Màu phụ (Xanh Navy): `#1E3A5F`
  - Màu bổ trợ (Xanh ngọc / Vàng hổ phách): `#0D9488` / `#D97706`
  - Nền slide: trắng (`#FFFFFF`) hoặc xám rất nhạt (`#F8FAFC`), chữ chính `#0F172A`.
- **Font chữ:** Sans-serif hỗ trợ tốt dấu tiếng Việt (`Segoe UI`, `Inter`, `Roboto` hoặc `Be Vietnam Pro`). Tiêu đề 24–28 pt, nội dung 14–16 pt, chú thích hình 11–12 pt.
- **Mật độ chữ:** Tối đa 3–5 ý ngắn trên mỗi slide. Phần nội dung dài để ở mục **Ghi chú thuyết trình (Speaker Notes)** để người nói trình bày.
- **Tổng thời lượng dự kiến:** 12–15 phút (15 slide).

### Bảng ánh xạ 12 tệp hình trong `docs/figures/`

| Tệp hình | Dùng ở Slide | Nội dung hình |
|---|---|---|
| `ui_chat_answer.png` | Slide 1 (nhỏ), Slide 8 | Giao diện Web hỏi đáp kèm trích dẫn `[1][2]` và khung nguồn |
| `fig1_architecture.png` | Slide 3 | Sơ đồ kiến trúc 2 luồng Offline & Online |
| `fig2_data_corpus.png` | Slide 4 | Cơ cấu 3.215 đoạn văn và trạng thái 451 tệp đính kèm |
| `fig3_table_transform.png` | Slide 5 | Quy trình bảng gốc → Markdown lặp tiêu đề → `linearize_tables` |
| `fig4_retrieval_funnel.png` | Slide 6 | Phễu tìm kiếm 2 tầng (`3.215 → 100+100 → 15 → 5`) |
| `ui_system.png` | Slide 8 | Tab Hệ thống (thống kê DB, nút Cập nhật ngay, lịch 12:00) |
| `ui_articles.png` | Slide 8 *(tuỳ chọn)* | Tab duyệt danh sách 407 bài viết đã thu thập |
| `rtx4060_gpu_proof.png` | Slide 8 | Ảnh thật `ollama ps` (`100% GPU`) + `nvidia-smi` trên RTX 4060 |
| `fig5_testset_dist.png` | Slide 9 | Phân bố 130 câu hỏi kiểm thử theo 6 nhóm (`15 near_miss`) |
| `fig6_retrieval_ablation.png` | Slide 11 | Thí nghiệm 1: Ablation 4 cấu hình tầng tìm kiếm |
| `fig7_qwen_ablation.png` | Slide 12 | Thí nghiệm 2: Ablation 3 cấu hình Qwen 2.5 7B trên RTX 4060 |
| `fig8_hit_vs_accuracy.png` | Slide 13 | Khoảng cách Hit@5 vs Accuracy trên 6 loại câu hỏi |

---

## Phần 1 — Mở đầu & Kiến trúc (Slide 1–4 · ~3 phút)

### Slide 1 — Trang bìa
- **Bố cục:** Trái là thông tin đề tài và thành viên; phải đặt logo HUST / SoICT và ảnh nhỏ `docs/figures/ui_chat_answer.png` có viền bo góc.
- **Chữ đặt lên slide:**
  - **Tiêu đề lớn:** HUST News RAG
  - **Phụ đề:** Hệ thống Hỏi đáp Tin tức Đại học Bách khoa Hà Nội với Truy xuất Lai Hai Tầng và Đánh giá Ba Tầng
  - **Học phần:** IT3160 — Nhập môn Trí tuệ Nhân tạo · Trường CNTT&TT (SoICT), ĐHBK Hà Nội
  - **Giảng viên hướng dẫn:** PGS.TS. Phạm Văn Hải
  - **Nhóm thực hiện:**
    - Nguyễn Văn Khiêm — `202416529`
    - Vũ Mạnh Tuyên — `202416644`
    - Lâm Tuấn Mạnh — `202416554`
    - Trần Việt Hưng — `202416509`
- **Ghi chú thuyết trình:** Giới thiệu ngắn gọn đề tài: xây dựng và đánh giá định lượng một chatbot RAG hỏi đáp tin tức tiếng Việt chạy cục bộ cho sinh viên và cán bộ HUST.

---

### Slide 2 — Bài toán & Mục tiêu
- **Bố cục:** Chia 2 cột song song (Trái: *Vấn đề thực tế* viền xám; Phải: *4 mục tiêu hệ thống* viền đỏ `#B91C1C`).
- **Chữ đặt lên slide:**
  - **Cột trái — Thực trạng & hạn chế của LLM thuần:**
    - Tin tức trên `hust.edu.vn` phân tán qua nhiều chuyên mục; số liệu nằm sâu trong **bảng HTML** và **tệp PDF/DOCX dài**.
    - Ô tìm kiếm truyền thống chỉ trả danh sách link, phải mở đọc thủ công.
    - LLM đa dụng không có tin mới của trường, dễ sai/bịa số liệu và không dẫn được link bài gốc.
  - **Cột phải — 4 mục tiêu của HUST News RAG:**
    1. Trả lời đúng từ dữ liệu thật (`hust.edu.vn`), đọc được cả **bảng** và **PDF/DOCX**.
    2. Mọi ý trả lời gắn trích dẫn `[n]` trỏ trực tiếp tới bài gốc và tệp đính kèm.
    3. Biết **từ chối** bằng câu chuẩn thay vì bịa khi kho dữ liệu không có thông tin.
    4. Chạy gọn cục bộ trên **1 tệp SQLite** + **GPU phổ thông (RTX 4060 8 GB, chi phí 0đ)** và có bộ đánh giá định lượng riêng.
- **Ghi chú thuyết trình:** Nhấn mạnh bài toán tin tức đại học khác văn bản thường ở chỗ rất giàu bảng số liệu và tệp đính kèm, nên đánh giá chống bịa và đọc bảng là trọng tâm của đồ án.

---

### Slide 3 — Kiến trúc tổng thể & Công nghệ
- **Bố cục:** 75% diện tích phía trên đặt hình; 25% phía dưới đặt 1 thanh ngang tóm tắt công nghệ.
- **Hình cần chèn:** `docs/figures/fig1_architecture.png`
- **Chữ đặt lên slide (thanh ngang dưới hình):**
  - **Thu thập & đọc tệp:** `requests`, `BeautifulSoup4`, `pdfplumber`, `python-docx`
  - **Lưu trữ & BM25:** SQLite (WAL mode + FTS5) · `pyvi` (`word+syllable`)
  - **Truy xuất 2 tầng:** `intfloat/multilingual-e5-small` + `cross-encoder/mmarco-mMiniLMv2`
  - **LLM & Web:** Ollama `qwen2.5:7b` (hoặc API tương thích OpenAI) · FastAPI + SSE
- **Ghi chú thuyết trình:** Hệ thống tách 2 luồng: luồng Offline (`update.py`) cập nhật tăng dần vào 1 tệp SQLite duy nhất (không cần Docker hay Vector DB riêng); luồng Online (`rag/ask.py`, `web/app.py`) phục vụ hỏi đáp theo thời gian thực.

---

### Slide 4 — Thu thập dữ liệu & Kho dữ liệu thực tế
- **Bố cục:** Trên là 4 thẻ số (KPI cards) nằm ngang; dưới chèn hình thống kê kho dữ liệu.
- **Hình cần chèn:** `docs/figures/fig2_data_corpus.png`
- **Chữ đặt lên slide (4 thẻ KPI phía trên):**
  - **407 bài viết** *(15 chuyên mục · 08/2016–12/2026 · khử trùng theo ID)*
  - **451 tệp đính kèm** *(370 đọc thành công = 82,0% · tải thẳng vào RAM)*
  - **3.215 đoạn văn** *(bảng **42,6%** · văn bản 34,7% · tệp đính kèm 22,8%)*
  - **31,3 MB** *(toàn bộ bài, đoạn, vector 384d & BM25 trong 1 tệp `hust.db`)*
- **Ghi chú thuyết trình:** Crawler tuân thủ delay lịch sự 1–2s và tự thử lại lỗi 429/5xx. Đáng chú ý nhất là đoạn bảng chiếm tới 42,6% kho dữ liệu; 52 tệp PDF scan ảnh và 26 tệp `.doc` cũ chưa trích được chữ sẽ là một hạn chế nêu ở cuối bài.

---

## Phần 2 — Kỹ thuật cốt lõi & Sản phẩm (Slide 5–8 · ~4 phút)

### Slide 5 — Xử lý bảng biểu, Cắt đoạn & Tách từ tiếng Việt
- **Bố cục:** Trên chèn hình biến đổi bảng; dưới chia 2 hộp ngang (Trái: *Cắt đoạn*; Phải: *BM25 tiếng Việt*).
- **Hình cần chèn:** `docs/figures/fig3_table_transform.png`
- **Chữ đặt lên slide:**
  - **Hộp trái — Cắt đoạn thông minh (`rag/chunk.py`):**
    - Văn bản thường: ~400 từ/đoạn, chồng lấn 50 từ, gộp đoạn cuối `< 100` từ.
    - Bảng Markdown: cắt theo hàng $\le 250$ từ, **luôn lặp chú thích + hàng tiêu đề cột**.
    - Mọi đoạn đều gắn ngữ cảnh `[Tiêu đề] (YYYY-MM-DD)` và tên tệp đính kèm.
  - **Hộp phải — BM25 tối ưu cho tiếng Việt (`rag/vntok.py`):**
    - `pyvi` chế độ `word+syllable`: lưu cả từ ghép (`giảng_viên`) lẫn âm tiết lẻ (`giảng`, `viên`).
    - `number_tokens`: gom số thập phân & ngày tháng (`28,53 → n28_53`, `15/10/2026 → n15_10_2026`) để không bị tách rời khi tìm kiếm.
- **Ghi chú thuyết trình:** Trước khi đưa bảng vào Qwen 7B, hàm `linearize_tables` chuyển mỗi hàng sang dạng `- Tên cột: giá trị;` và bỏ ô trống để model nhỏ đỡ đọc lệch cột.

---

### Slide 6 — Tìm kiếm lai hai tầng (Retrieval)
- **Bố cục:** Trái (65%) đặt hình phễu tìm kiếm; Phải (35%) đặt 2 công thức và 2 luật chọn Top 5.
- **Hình cần chèn:** `docs/figures/fig4_retrieval_funnel.png`
- **Chữ đặt lên slide (cột phải):**
  - **Tầng 1 — Hybrid (Top 100 + Top 100 → Top 15):**
    $$S_{\text{hybrid}}(d) = 0{,}6 \cdot \tilde{S}_{\text{vec}}(d) + 0{,}4 \cdot \tilde{S}_{\text{bm25}}(d)$$
  - **Tầng 2 — Cross-Encoder Rerank (Top 15 → Top 5):**
    $$S_{\text{final}}(d) = 0{,}7 \cdot \tilde{S}_{\text{rerank}}(d) + 0{,}3 \cdot \tilde{S}_{\text{hybrid}}(d)$$
  - **Ưu tiên bài mới:** Cộng thêm $0{,}15 \cdot 0{,}5^{\text{age}/60}$ với câu hỏi có yếu tố thời gian (*gần đây, mới nhất*).
  - **Đa dạng nguồn:** Tối đa 2 đoạn/bài (ngoại lệ điểm $\ge 0{,}8$ cho bảng dài); lấy xoay vòng khi có nhiều câu con.
- **Ghi chú thuyết trình:** Nhấn mạnh tốc độ: tắt Rerank chỉ mất 0,13s/câu, còn bật Rerank tăng Hit@1 nhóm bảng biểu thêm +14,3% và đạt MRR 0,916.

---

### Slide 7 — Đường ống Hỏi đáp & Trích dẫn nguồn
- **Bố cục:** Sơ đồ 4 khối mũi tên chạy ngang ở giữa slide; dưới là hộp tóm tắt `SYSTEM_PROMPT` & `VERIFY_ANSWER`.
- **Chữ đặt lên slide:**
  - **4 bước xử lý câu hỏi (`rag/ask.py`):**
    1. **`condense`:** Viết lại câu nối tiếp dựa trên 3 lượt hội thoại gần nhất.
    2. **`decompose`:** Lọc câu chứa `" và "`, `";"`, `" đồng thời "`, nhiều dấu `?` → tách thành tối đa 3 câu con.
    3. **Sinh câu trả lời (`SYSTEM_PROMPT` 7 quy tắc):** Chỉ dùng 5 đoạn được cấp; thiếu căn cứ phải trả đúng câu từ chối chuẩn; giữ nguyên tên riêng/số liệu; gắn `[n]` sau mỗi ý.
    4. **Gắn nguồn tự động:** Code tự tách `[n]` hợp lệ để gắn link bài gốc và tệp PDF/DOCX (không cho LLM tự viết URL).
  - **Lưu ý thiết kế:** Bước tự soát (`VERIFY_ANSWER`) mặc định **TẮT** cho mô hình 7B vì làm chậm thêm 1,33s và giảm Accuracy.
- **Ghi chú thuyết trình:** Giải thích vì sao tách phần gắn URL bằng code: tránh hoàn toàn hiện tượng LLM tự bịa đường dẫn hỏng.

---

### Slide 8 — Giao diện Web & Triển khai cục bộ trên RTX 4060 8 GB
- **Bố cục:** Lưới 3 ảnh rõ ràng:
  - Bên trái (lớn, chiếm 55%): `docs/figures/ui_chat_answer.png`
  - Bên phải trên (45%): `docs/figures/ui_system.png`
  - Bên phải dưới (45%): `docs/figures/rtx4060_gpu_proof.png`
- **Chữ đặt lên slide (dải chú thích gọn phía dưới):**
  - **FastAPI + SSE streaming:** chữ hiện theo luồng thời gian thực; 3 tab (*Hỏi đáp · Bài viết · Hệ thống*), lọc chuyên mục/ngày, đổi qua lại Ollama / API, lịch tự cập nhật 12:00 hằng ngày.
  - **Vận hành trên RTX 4060 8 GB:** `qwen2.5:7b` (4,7 GB) chạy **`100% GPU`** (~5,0 GB VRAM ở ngữ cảnh 4096 song song OBS; ~6,2 GB ở ngữ cảnh 8192); `e5-small` và `CrossEncoder` chạy trên CPU để không tranh VRAM với LLM.
- **Ghi chú thuyết trình:** Đây là điểm chuyển tự nhiên sang mở video demo (hoặc minh hoạ trực tiếp) nếu hội đồng muốn xem ngay.

---

## Phần 3 — Đánh giá định lượng & Phân tích lỗi (Slide 9–14 · ~5 phút)

### Slide 9 — Thiết kế thực nghiệm & Bộ kiểm thử 130 câu
- **Bố cục:** Trái (60%) đặt hình phân bố testset; Phải (40%) đặt 4 bullet ngắn.
- **Hình cần chèn:** `docs/figures/fig5_testset_dist.png`
- **Chữ đặt lên slide (cột phải):**
  - **Môi trường đo đồng nhất:** Tất cả **7 cấu hình** chạy trên cùng máy Windows gắn **NVIDIA GeForce RTX 4060 Laptop GPU (8 GB, CUDA 13.2)**; `eval/test_metrics.py` đạt **7/7 PASS**.
  - **Bộ test 130 câu (`seed=42`):** Sinh từ snapshot `hust.db` (407 bài / 3.215 đoạn), lọc đoạn `< 60` từ, **0/130 câu** dính từ phụ thuộc ngày chạy.
  - **110 câu có đáp án:** `factoid` (34), `number` (25), `table` (21), `attachment` (20), `multi` (10 câu ghép 2 bài khác nhau).
  - **20 câu không có đáp án:** **15 câu bẫy gần đúng (`near_miss`)** hỏi chi tiết không có trong một bài thật + 5 câu ngoài phạm vi (`out_of_scope`).
- **Ghi chú thuyết trình:** Nhấn mạnh giá trị của 15 câu `near_miss`: bot vẫn tìm ra bài viết rất liên quan nên nếu không cẩn thận rất dễ suy diễn/bịa đặt thay vì từ chối.

---

### Slide 10 — Khung chỉ số đánh giá 3 tầng
- **Bố cục:** 3 thẻ cột đứng cạnh nhau (Xanh Navy — Đỏ — Xanh ngọc).
- **Chữ đặt lên slide:**
  - **Tầng 1 — Truy xuất (Tự động · 110 câu):**
    - `Hit@1`, `Hit@5`: tỉ lệ tìm trúng ít nhất 1 bài nguồn đúng.
    - `MRR`: ưu tiên bài nguồn đúng đứng hạng #1.
    - `Recall@5`: tỉ lệ tìm đủ bài nguồn (đặc biệt cho nhóm `multi` cần 2 bài).
  - **Tầng 2 — Sinh câu trả lời (Judge + Tự động):**
    - Giám khảo độc lập **OpenAI `gpt-6.1-terra`** (khác họ và mạnh hơn Qwen 7B để giảm thiên vị tự chấm).
    - `Correctness` (0–2 → báo cáo **Accuracy** = % đạt 2/2) & `Faithfulness` (0–2).
    - Chỉ số tự động: `Token F1`, `Number Recall`, `Citation Precision`.
  - **Tầng 3 — Khả năng từ chối (Tự động):**
    - `Refusal F1` trên nhóm `unanswerable`.
    - `False Refusal Rate`: tỉ lệ câu có đáp án nhưng bot từ chối nhầm.
- **Ghi chú thuyết trình:** Tách 3 tầng giúp chẩn đoán đúng bệnh: khi câu trả lời sai, ta biết ngay là do tìm nhầm tài liệu hay do LLM đọc sai tài liệu đã tìm đúng.

---

### Slide 11 — Kết quả 1: Ablation tầng Tìm kiếm (4 cấu hình)
- **Bố cục:** 70% phía trên chèn hình; 30% phía dưới đặt 3 bullet chốt kết quả.
- **Hình cần chèn:** `docs/figures/fig6_retrieval_ablation.png`
- **Chữ đặt lên slide (dưới hình):**
  - **Vector thuần yếu nhất** (`Hit@5 = 92,7%`, `MRR = 0,852`, `multi Rec@5 = 55%`) do tin HUST nhiều tên riêng, mã ngành (`IT-E7`, `IT-E10`) và tên tệp PDF.
  - **Hybrid + Rerank đạt MRR cao nhất (0,916):** dù `retr_bm25` nhỉnh hơn đúng 1 câu ở Hit@5 (`98,2%` vs `97,3%`), Hybrid xếp bài đúng lên #1 đều hơn (`factoid` **97,1%**, `table` **85,7%**, `attachment` **85,0%**).
  - **Đánh đổi của Cross-Encoder Rerank:** tăng `table Hit@1` thêm **+14,3%** (`71,4% → 85,7%`), nhưng tắt Rerank chạy chỉ **0,13s/câu** (nhanh gấp **18×** so với `2,40s`, vẫn giữ `Hit@5 = 97,3%`).
- **Ghi chú thuyết trình:** Vì cả 4 cấu hình đo trên cùng một CPU, độ chênh 18× phản ánh chính xác chi phí thực tế của Cross-Encoder.

---

### Slide 12 — Kết quả 2: Ablation đường ống Qwen 2.5 7B trên RTX 4060
- **Bố cục:** 70% phía trên chèn hình; 30% phía dưới chia 2 hộp kết luận (`QUERY_DECOMPOSE` vs `VERIFY_ANSWER`).
- **Hình cần chèn:** `docs/figures/fig7_qwen_ablation.png`
- **Chữ đặt lên slide (2 hộp dưới hình):**
  - **Hộp trái — Tác động của `QUERY_DECOMPOSE`:**
    - Đẩy `multi` Recall@5 từ **70% → 100%**, tăng **Accuracy gấp 4× (10% → 40%)**, giảm từ chối nhầm (**9,1% → 7,3%**).
    - *Đánh đổi:* chậm thêm `2,39s` (`4,33s → 6,72s`) và làm tụt `table` (**57,1% → 42,9%**) do lọc chuỗi `" và "` tách nhầm tên đơn vị.
  - **Hộp phải — Tác động của `VERIFY_ANSWER`:**
    - Chậm nhất (**8,05s/câu**), Faithfulness chỉ nhích nhẹ (`76,2% → 78,8%`), nhưng **Accuracy giảm từ 75,4% xuống 73,8%**.
    - Khẳng định quyết định **tắt mặc định `VERIFY_ANSWER`** với mô hình 7B.
- **Ghi chú thuyết trình:** Cấu hình mặc định (`qwen_default`) đạt Accuracy cao nhất **75,4%** (98/130) và Refusal F1 **78,3%** với tốc độ trung bình **6,72s/câu** (trung vị 5,38s).

---

### Slide 13 — Khoảng cách Tìm kiếm vs Trả lời theo loại câu hỏi
- **Bố cục:** Chèn biểu đồ ngang chiếm gần toàn bộ slide; đặt 1 dòng tóm tắt KPI ở góc trên hoặc dưới.
- **Hình cần chèn:** `docs/figures/fig8_hit_vs_accuracy.png`
- **Chữ đặt lên slide:**
  - **Nhóm đạt kết quả tốt:** `factoid` **91,2%** · `unanswerable` **90,0%** (18/20) · `number` **88,0%** · `attachment` **70,0%**.
  - **Điểm nghẽn lộ rõ:** Bộ tìm kiếm đạt **92–100%** ở mọi nhóm, nhưng Qwen 7B bị hụt **57,1%** ở nhóm `table` (**42,9%** vs 100%) và **60,0%** ở nhóm `multi` (**40,0%** vs 100%).
  - **Tốc độ sử dụng thực tế trên RTX 4060:** **4,33s** (tắt decompose) đến **6,72s/câu** (mặc định), kết hợp SSE streaming nên chữ hiện sớm.
- **Ghi chú thuyết trình:** Biểu đồ này trả lời trực tiếp câu hỏi "hệ thống tốt ở đâu và yếu ở đâu": điểm yếu không nằm ở tầng tìm kiếm mà nằm ở năng lực đọc bảng và tổng hợp nhiều ý của model 7B.

---

### Slide 14 — Phân tích lỗi tiêu biểu (Error Analysis)
- **Bố cục:** 1 bảng sạch gồm 4 hàng × 3 cột (nên dùng màu nhẹ phân biệt từng hàng).
- **Chữ đặt lên slide (bảng 4 dòng):**

| Dạng lỗi | Ví dụ thực tế trong bộ test | Nguyên nhân gốc |
|---|---|---|
| **1. Đọc bảng & nhầm năm/đợt** | `q_002`: nhầm bảng Đợt 3/2023 với Đề án 2023–2030; `q_089`: nhầm N3 (2024–2026) sang N5–N4 (2024–2025); `q_069`: nhầm điểm chuẩn 2026 sang 2024 | Hai bảng/bài gần giống nhau về từ khoá; Qwen 7B hay đọc nhầm dòng/mốc năm |
| **2. Suy diễn trên câu bẫy `near_miss`** | `u_009`: bịa thời lượng tham luận hội thảo tiếng Hàn (15 phút / 1 giờ 45 phút) | Tính nhầm khung giờ `8:45–9:15` và gán cả phiên toàn thể cho 1 tham luận (chỉ 2/20 ca bịa) |
| **3. `verify` sửa đúng thành sai** | `m_007`: ở `qwen_default` nêu đúng *Đại học UNC Charlotte*, bật `verify` đổi sai thành *University of Florida* | Model 7B không đủ khả năng tự kiểm chứng câu phức chứa nhiều thực thể |
| **4. Thiếu chi tiết trong PDF dài** | `q_035`: thiếu gói *HustCare từ 300 triệu/năm*; `q_014`, `q_047` từ chối nhầm | Tìm trúng bài nguồn nhưng đoạn chứa chi tiết cụ thể rơi ngoài Top 5 |

- **Ghi chú thuyết trình:** Chỉ ra 4 lỗi thật từ `report.md` chứng tỏ nhóm đã kiểm tra kỹ từng ca sai thay vì chỉ nhìn con số tổng.

---

## Phần 4 — Hạn chế, Hướng phát triển & Kết luận (Slide 15 · ~1–2 phút)

### Slide 15 — Hạn chế, Hướng phát triển & Kết luận
- **Bố cục:** Chia 2 cột phía trên (Trái: *Hạn chế*; Phải: *4 hướng cải tiến*), phía dưới là dải kết luận nền Xanh Navy (`#1E3A5F`) chữ trắng.
- **Chữ đặt lên slide:**
  - **Cột trái — Hạn chế hiện tại:**
    - Qwen 2.5 7B đọc bảng nhiều cột mới đạt **42,9%**.
    - Cổng lọc `" và "` còn tách nhầm tên đơn vị HUST.
    - 52 tệp PDF dạng ảnh scan chưa trích được do chưa tích hợp OCR.
    - Khi chấm, `run_eval.py` cắt `context` ở 6.000 ký tự nên Faithfulness thực tế cao hơn mức 76–79% trong bảng.
  - **Cột phải — Hướng cải tiến trọng tâm:**
    1. **Tinh chỉnh tách câu:** loại tên đơn vị HUST khỏi bộ lọc `" và "` để lấy lại **57,1%** nhóm `table` mà vẫn giữ 100% Recall@5 nhóm `multi`.
    2. **Smart Routing (Local + API):** giữ **Qwen 7B trên RTX 4060 (0đ)** cho câu thường (`88–91%`), dùng API nhẹ tách câu, chỉ đẩy ~16–20% câu bảng dài sang API mạnh hơn.
    3. **Reranker linh hoạt:** giữ CPU cho GPU 8 GB (tránh tranh VRAM), tự bật CUDA khi GPU $\ge 12$ GB (`< 0,5s`).
    4. **Dữ liệu:** tích hợp OCR cho PDF scan và lọc mềm theo năm trích xuất từ câu hỏi.
  - **Dải kết luận dưới đáy:**
    **HUST News RAG** · 1 tệp SQLite (31,3 MB · 407 bài · 3.215 đoạn) · RTX 4060 8 GB (`4,3–6,7s/câu`) · **Hit@5 97,3% · MRR 0,916 · Accuracy 75,4% · Chống bịa 90,0%**
- **Ghi chú thuyết trình:** Chốt lại bài trình bày và mời giảng viên đặt câu hỏi phản biện.

---

## Phụ lục cho cả nhóm — 8 câu hỏi phản biện hay gặp

1. **Tại sao dùng SQLite thay vì Vector DB (Chroma, Qdrant, Milvus)?**
   → Với ~3.200 đến vài chục nghìn đoạn, nhân ma trận NumPy trên RAM chỉ tốn vài mili-giây. SQLite (WAL + FTS5) gom đủ bài viết, BM25 và vector vào 1 tệp 31,3 MB, cài đặt nhẹ, không cần Docker hay server riêng.
2. **Tại sao BM25 có Hit@5 (98,2%) nhỉnh hơn Hybrid (97,3%) và cao hơn hẳn Vector (92,7%)?**
   → BM25 chỉ hơn đúng 1 câu (108/110 vs 107/110) nhờ tin HUST nhiều tên riêng, mã ngành, số liệu khớp tốt với `pyvi` `word+syllable` và `number_tokens`. Tuy nhiên Hybrid xếp bài đúng lên vị trí #1 tốt hơn hẳn (MRR 0,916 vs 0,908; `factoid` Hit@1 97,1% vs 94,1%; `table` 85,7% vs 81,0%).
3. **Tại sao dùng LLM-as-a-Judge thay vì chỉ dùng Token F1 / ROUGE?**
   → Tiếng Việt diễn đạt đa dạng; câu trả lời đúng nhưng đầy đủ câu từ hơn đáp án ngắn nên Token F1 chỉ ~0,52 dù Accuracy đạt 75,4%. Nhóm kết hợp chỉ số tự động với giám khảo độc lập OpenAI `gpt-6.1-terra` (khác họ model với Qwen 7B) để giảm thiên vị tự chấm.
4. **Tại sao thử 3 cấu hình cùng trên Qwen 2.5 7B?**
   → Để làm *Ablation Study* (bật/tắt đúng 1 mô-đun mỗi lần), đo định lượng tác động của `decompose` (`multi` tăng 10% → 40%, `Rec@5` 70% → 100%) và chứng minh `verify` không có lợi trên model 7B (`75,4% → 73,8%`).
5. **Tại sao Hit@5 đạt 97,3% nhưng Accuracy tổng chỉ đạt 75,4%?**
   → Khoảng hụt ~22% tập trung ở hai nhóm khó nhất là `table` (42,9%) và `multi` (40,0%), khi Qwen 7B phải đọc bảng nhiều cột hoặc ghép nhiều mốc thời gian từ các bài gần giống nhau.
6. **Tại sao không tách câu hỏi bằng regex thay vì gọi LLM?**
   → Chữ `"và"` trong tiếng Việt thường nằm trong tên đơn vị (*"Toán ứng dụng và Tin học"*) hoặc nối hai thuộc tính của cùng một đối tượng; cắt chuỗi cơ học còn làm mất chủ ngữ ở vế sau.
7. **Tại sao `e5-small` và `CrossEncoder` để chạy CPU dù máy có RTX 4060 8 GB?**
   → Vì `qwen2.5:7b` Q4\_K\_M cùng KV cache đã chiếm 5,0–6,2 GB VRAM. Chạy hai model nhỏ trên CPU giúp chừa trọn 8 GB VRAM cho Ollama chạy ổn định `100% GPU` (4,3–6,7s/câu), không bị tràn VRAM khi chạy kèm trình duyệt hay OBS.
8. **Nếu tối ưu tiếp với chi phí thấp nhất, nhóm làm gì trước?**
   → Lọc tên đơn vị HUST khỏi điều kiện tách câu (miễn phí, lấy lại ~14% nhóm `table`) kết hợp **Smart Routing**: giữ Qwen 7B cục bộ (0đ) cho câu thường (`88–91%`) và chỉ chuyển ~16–20% câu bảng dài sang API mạnh hơn.
