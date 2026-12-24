# Tài liệu thiết kế Slide báo cáo — HUST News RAG

> **Dành cho người làm slide:** Toàn bộ chữ đặt lên slide đã rút gọn theo từng khung, khớp với báo cáo LaTeX (`Bao_cao_Do_an_HUST_News_RAG.pdf`) và bộ kết quả chạy thực nghiệm đồng nhất trên **NVIDIA GeForce RTX 4060 8 GB**.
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
| `rtx4060_gpu_proof.png` | Không dùng (tuỳ chọn) | Ảnh `ollama ps` + `nvidia-smi` chụp lúc GPU nghỉ, không đưa vào báo cáo |
| `fig5_testset_dist.png` | Slide 9 | Phân bố 130 câu hỏi kiểm thử theo 6 nhóm (`15 near_miss`) |
| `fig6_retrieval_ablation.png` | Slide 11 | Thí nghiệm 1: Ablation 4 cấu hình tầng tìm kiếm |
| `fig7_qwen_ablation.png` | Slide 12 | Thí nghiệm 2: so sánh 3 cấu hình Qwen2.5-7B |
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
- **Ghi chú thuyết trình:** Trước khi đưa bảng vào Qwen2.5-7B, hàm `linearize_tables` chuyển mỗi hàng sang dạng `- Tên cột: giá trị;` và bỏ ô trống để model nhỏ đỡ đọc lệch cột.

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
- **Ghi chú thuyết trình:** Tắt Rerank rút thời gian tìm kiếm trên CPU xuống 0,13 s/câu; bật Rerank cho xu hướng tăng Hit@1 nhóm bảng 14,3 điểm phần trăm (18/21 so với 15/21) và đạt MRR 0,916 ở chế độ truy xuất đơn.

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

### Slide 8 — Giao diện web và khả năng chuyển đổi mô hình
- **Bố cục:** Chia 2 ảnh lớn cạnh nhau (`ui_chat_answer.png` bên trái, `ui_system.png` bên phải). *(Ảnh `rtx4060_gpu_proof.png` không đưa vào báo cáo chính thức vì chụp lúc GPU nghỉ; chỉ dùng khi cần minh họa màn hình lệnh `ollama ps`.)*
- **Chữ đặt lên slide (dải chú thích gọn phía dưới):**
  - **FastAPI + SSE streaming:** hiển thị câu trả lời theo luồng; 3 thẻ (*Hỏi đáp · Bài viết · Hệ thống*), lọc chuyên mục/ngày, bấm `[n]` xem đoạn nguồn và điểm số từng tầng.
  - **Chuyển đổi linh hoạt Ollama / API:** ảnh minh họa chế độ API (`gpt-4.1-mini`, lịch tự động tắt) trên máy chỉ có CPU; trên máy có GPU 8 GB, chọn `Qwen2.5-7B` cục bộ ngay trên thanh chọn mô hình và có thể bật lịch tự cập nhật lúc 12:00.
- **Ghi chú thuyết trình:** Đây là điểm chuyển tự nhiên sang mở video demo chạy thực tế trên máy có GPU.

---

## Phần 3 — Đánh giá định lượng & Phân tích lỗi (Slide 9–14 · ~5 phút)

### Slide 9 — Thiết kế thực nghiệm & Bộ kiểm thử 130 câu
- **Bố cục:** Trái (60%) đặt hình phân bố testset; Phải (40%) đặt 4 ý ngắn.
- **Hình cần chèn:** `docs/figures/fig5_testset_dist.png`
- **Chữ đặt lên slide (cột phải):**
  - **Môi trường đo đồng nhất:** Tất cả 7 cấu hình chạy trên cùng máy Windows gắn GPU **NVIDIA GeForce RTX 4060 Laptop (8 GB VRAM)**; embedding và cross-encoder chạy trên CPU để nhường trọn 8 GB VRAM cho Qwen2.5-7B.
  - **110 câu có đáp án (`seed=42`):** `factoid` (34), `number` (25), `table` (21), `attachment` (20), `multi` (10 câu ghép hai bài dạng *"A và B?"*).
  - **20 câu không có đáp án:** **15 câu bẫy gần đúng (`near_miss`)** + 5 câu ngoài phạm vi (`out_of_scope`).
  - **Lưu ý minh bạch:** Cùng mô hình `gpt-6.1-terra` sinh câu hỏi và chấm điểm; khuôn *"A và B?"* của `multi` trùng điều kiện kích hoạt `" và "` của bộ tách câu.
- **Ghi chú thuyết trình:** Nêu thẳng hai hạn chế thiết kế ngay từ đầu để thấy nhóm đánh giá trung thực và có căn cứ.

---

### Slide 10 — Khung chỉ số đánh giá 3 tầng
- **Bố cục:** 3 thẻ cột đứng cạnh nhau (Xanh Navy — Đỏ — Xanh ngọc).
- **Chữ đặt lên slide:**
  - **Tầng 1 — Truy xuất (Tự động · 110 câu):**
    - `Hit@1`, `Hit@5` **theo bài** và **`Hit@5` theo đoạn (`gold_chunk_ids`)**.
    - `MRR` (ưu tiên bài đúng ở hạng #1) và `Recall@5` (cho nhóm `multi`).
  - **Tầng 2 — Sinh câu trả lời (Chấm tự động + Chỉ số từ):**
    - Mô hình chấm tự động **`gpt-6.1-terra`** (khác họ với Qwen2.5-7B): chấm `Correctness` (0–2 → tỷ lệ đúng đủ ý `corr=2`) và `Faithfulness` (0–2).
    - Chỉ số tự động: `Token F1`, `Number Recall`, `Citation Precision`.
  - **Tầng 3 — Từ chối & Kiểm định (Tự động):**
    - `Refusal F1` và `False Refusal Rate`; so sánh cặp bằng **kiểm định McNemar hai phía chính xác**.
- **Ghi chú thuyết trình:** Đo thêm Hit@5 ở mức đoạn giúp phân biệt chính xác lỗi tìm trượt đoạn trong PDF dài với lỗi đọc bảng của Qwen2.5-7B.

---

### Slide 11 — Kết quả 1: Thí nghiệm loại bỏ thành phần ở tầng tìm kiếm
- **Bố cục:** 70% phía trên chèn hình; 30% phía dưới đặt 3 ý chốt kết quả (kèm số câu và p-value).
- **Hình cần chèn:** `docs/figures/fig6_retrieval_ablation.png`
- **Chữ đặt lên slide (dưới hình):**
  - **Vector thuần thấp nhất:** Hit@5 bài **92,7% (102/110)**, Hit@5 đoạn **78,2% (86/110)**; thua tìm kiếm lai 10 câu ở mức đoạn (**87,3%, 96/110**, McNemar **$p = 0{,}0063$**).
  - **BM25 vs Hybrid (+ Rerank):** BM25 nhỉnh hơn 1 câu ở Hit@5 (108/110 bài; 97/110 đoạn); Hybrid đạt **MRR cao hơn (0,916 vs 0,908)** và nhỉnh hơn 1 câu ở Hit@1 trên `factoid` (33/34), `attachment` (17/20), `table` (18/21) ($p = 0{,}453$).
  - **Bật/tắt Cross-Encoder:** tắt Rerank giữ Hit@5 bài 97,3%, Hit@5 đoạn giảm 3 câu (96 → 93), `table` Hit@1 giảm **14,3 điểm phần trăm** (18/21 → 15/21, $p = 0{,}250$), nhưng thời gian giảm từ **2,40 s → 0,13 s/câu**.
- **Ghi chú thuyết trình:** Chênh lệch có ý nghĩa thống kê rõ nhất nằm giữa tìm kiếm lai và vector thuần ở mức đoạn ($p = 0{,}0063$).

---

### Slide 12 — Kết quả 2: Thí nghiệm loại bỏ thành phần ở quy trình Qwen2.5-7B
- **Bố cục:** 70% phía trên chèn hình; 30% phía dưới chia 2 hộp kết luận.
- **Hình cần chèn:** `docs/figures/fig7_qwen_ablation.png`
- **Chữ đặt lên slide (2 hộp dưới hình):**
  - **Hộp trái — Bật vs tắt bước tách câu:**
    - `multi` tăng từ **1/10 → 4/10** (tìm đủ 2 đoạn nguồn 4/10 → 10/10); từ chối nhầm giảm 10/110 → 8/110.
    - `table` giảm **14,3 điểm phần trăm** (**12/21 → 9/21**) do tách nhầm tên đơn vị chứa `" và "`.
    - Tính chung 130 câu chỉ chênh **1 câu** (**98/130 vs 97/130**, $p = 1{,}00$), thời gian tăng **4,33 s → 6,72 s/câu** → chưa đủ cơ sở kết luận cải thiện tổng thể ở cỡ mẫu này.
  - **Hộp phải — Bật bước tự soát:**
    - Chậm nhất (**8,05 s/câu**), đúng đủ ý giảm **98/130 → 96/130** ($p = 0{,}774$), Faithfulness **78,8%** vẫn thấp hơn cấu hình tắt tách câu (**79,2%**).
    - Từ chối không có đáp án đều đạt **18/20 (90,0%)**: `out_of_scope` **5/5** và `near_miss` **13/15 (86,7%)**.
- **Ghi chú thuyết trình:** Cấu hình mặc định đạt 75,4% đúng đủ ý (MRR mức bài 0,905); tắt tách câu đạt 74,6% nhưng nhanh hơn (4,33 s/câu) và nhóm bảng cao hơn (12/21).

---

### Slide 13 — Đối chiếu Hit@5 bài, Hit@5 đoạn và tỷ lệ trả lời đúng
- **Bố cục:** Chèn biểu đồ ngang 3 thanh chiếm phần lớn slide; đặt 3 ý phân tích ngắn ở dưới.
- **Hình cần chèn:** `docs/figures/fig8_hit_vs_accuracy.png`
- **Chữ đặt lên slide:**
  - **Nhóm đạt tốt:** `factoid` **91,2% (31/34)** · `number` **88,0% (22/25)** · không đáp án **90,0% (18/20; riêng bẫy `near_miss` 13/15 = 86,7%)**.
  - **Nhóm `attachment` (14/20 = 70,0%):** Hit@5 bài 95,0% nhưng **Hit@5 đoạn chỉ 60,0% (12/20)** — trong 6 ca lỗi có **4 ca trượt đoạn trong PDF dài**, chỉ 1 ca sai trên đoạn đúng.
  - **Nhóm `table` (9/21 = 42,9% mặc định; 12/21 = 57,1% tắt tách câu):** Hit@5 đoạn đạt **90,5% (19/21)**; ở mặc định có **10/12 ca lỗi** xảy ra dù đã có đúng đoạn bảng, cho thấy lỗi đến từ cả đọc bảng của Qwen2.5-7B lẫn nhiễu do tách câu.
- **Ghi chú thuyết trình:** Biểu đồ 3 thanh tách rõ nguyên nhân lỗi giữa hai nhóm khó: `attachment` vướng truy xuất mức đoạn, còn `table` và `multi` vướng cả khâu tổng hợp của Qwen2.5-7B.

---

### Slide 14 — Phân tích lỗi tiêu biểu (Error Analysis)
- **Bố cục:** 1 bảng sạch gồm 4 hàng × 3 cột.
- **Chữ đặt lên slide (bảng 4 dòng):**

| Dạng lỗi | Ví dụ thực tế | Nguyên nhân quan sát được |
|---|---|---|
| **1. Nhầm đợt/năm tương tự** | `q_002` (Đợt 3/2023 vs Đề án 2023–2030); `q_089` (N3 vs N5–N4); `q_069` (điểm chuẩn 2026 vs 2024) | Hai bài cùng chủ đề gần nhau; Qwen2.5-7B lẫn cột và mốc năm |
| **2. Sinh thông tin ngoài nguồn (`near_miss`)** | `u_009`: tính sai khung giờ `8:45–9:15` thành 15 phút và gán cả phiên toàn thể cho 1 tham luận | 2/15 câu `near_miss` hệ thống suy diễn thay vì từ chối |
| **3. Tự soát sửa đúng thành sai** | `m_007`: mặc định nêu đúng *Đại học UNC Charlotte*, bật tự soát đổi thành *University of Florida* | Qwen2.5-7B không đủ ổn định để tự kiểm chứng câu nhiều thực thể |
| **4. Trượt đoạn trong PDF dài** | `q_035` (thiếu gói *HustCare 300 triệu/năm*); `q_047` từ chối nhầm | Hit@5 đoạn nhóm `attachment` chỉ 12/20 (60,0%) |

- **Ghi chú thuyết trình:** Các lỗi thật đều khớp trực tiếp với phân tích định lượng mức đoạn ở Slide 13.

---

## Phần 4 — Hạn chế, Hướng phát triển & Kết luận (Slide 15 · ~1–2 phút)

### Slide 15 — Hạn chế, Hướng phát triển & Kết luận
- **Bố cục:** Chia 2 cột phía trên (Trái: *Hạn chế*; Phải: *Hướng phát triển*), phía dưới là dải kết luận nền Xanh Navy (`#1E3A5F`) chữ trắng.
- **Chữ đặt lên slide:**
  - **Cột trái — Hạn chế:**
    - Cùng mô hình `gpt-6.1-terra` sinh câu hỏi và chấm điểm, chưa có chấm thủ công đối chiếu; cỡ mẫu nhỏ (10–34 câu/nhóm).
    - 116/130 câu bị cắt ngữ cảnh ở 6.000 ký tự khi chấm Faithfulness; khuôn `multi` trùng điều kiện `" và "`.
    - Hit@5 đoạn nhóm `attachment` thấp (60,0%), đọc bảng mới đạt 42,9–57,1%, 52 PDF scan chưa có OCR, chưa đo riêng tác động của tuyến tính hoá bảng.
  - **Cột phải — Hướng phát triển:**
    - **Đánh giá:** bỏ ngưỡng cắt 6.000 ký tự rồi chấm lại; thêm câu nhiều ý viết tay; chấm thủ công 30–50 câu tính độ đồng thuận.
    - **Hệ thống:** lọc tên đơn vị HUST khỏi điều kiện tách câu; mở rộng đoạn lân cận cho PDF dài; thêm OCR và lọc mềm theo năm; nghiên cứu định tuyến câu bảng dài sang mô hình lớn hơn và giữ Qwen2.5-7B cục bộ (không tốn phí API) cho câu thông thường.
  - **Dải kết luận dưới đáy:**
    **HUST News RAG** · 1 tệp SQLite (31,3 MB · 407 bài · 3.215 đoạn) · Qwen2.5-7B (4,33–6,72 s/câu) · **Mặc định: Hit@5 bài 97,3% · Hit@5 đoạn 85,5% · MRR 0,905 · Đúng đủ ý 75,4% (98/130) · Từ chối 18/20 (near_miss 13/15)**
- **Ghi chú thuyết trình:** Chốt lại bài trình bày và mời giảng viên đặt câu hỏi phản biện.

---

## Phụ lục cho cả nhóm — 8 câu hỏi phản biện hay gặp

1. **Tại sao dùng SQLite thay vì Vector DB (Chroma, Qdrant, Milvus)?**
   → Với ~3.200 đến vài chục nghìn đoạn, nhân ma trận NumPy trên RAM chỉ tốn vài mili-giây. SQLite (WAL + FTS5) gom đủ bài viết, BM25 và vector vào 1 tệp 31,3 MB, cài đặt nhẹ, không cần Docker hay server riêng.
2. **Tại sao BM25 có Hit@5 (98,2%) nhỉnh hơn Hybrid (97,3%) và cao hơn hẳn Vector (92,7%)?**
   → BM25 chỉ hơn đúng 1 câu (108/110 so với 107/110) nhờ tin HUST nhiều tên riêng, mã ngành, số liệu khớp tốt với `pyvi` `word+syllable` và chuẩn hoá số. Hybrid có MRR cao hơn (0,916 so với 0,908) và nhỉnh hơn 1 câu ở Hit@1 trên `factoid`, `attachment`, `table`, nhưng chênh lệch tổng Hit@1 (96 so với 93/110) chưa có ý nghĩa thống kê (p = 0,453).
3. **Tại sao dùng LLM chấm điểm thay vì chỉ dùng Token F1 / ROUGE?**
   → Câu trả lời đúng nhưng diễn đạt dài hơn đáp án mẫu nên Token F1 chỉ ~0,52 dù tỷ lệ đúng đủ ý là 75,4%. Nhóm dùng thêm mô hình chấm tự động `gpt-6.1-terra` (khác họ với Qwen2.5-7B). Hạn chế: cùng mô hình này cũng sinh bộ câu hỏi và chưa có chấm thủ công đối chiếu, nên số liệu là ước lượng ban đầu.
4. **Tại sao chạy 3 cấu hình trên cùng Qwen2.5-7B?**
   → Để làm thí nghiệm loại bỏ thành phần: bật/tắt đúng 1 bước mỗi lần. Bước tách câu tăng `multi` từ 1/10 lên 4/10 nhưng làm `table` giảm từ 12/21 xuống 9/21; tính chung chỉ chênh 1 câu (98 so với 97/130, p = 1,00). Bước tự soát làm số câu đúng giảm từ 98 xuống 96/130 (p = 0,774).
5. **Tại sao Hit@5 mức bài đạt 97,3% nhưng tỷ lệ đúng đủ ý chỉ 75,4%?**
   → Hit@5 mức bài chỉ cho biết tìm đúng bài. Ở mức đoạn, Hit@5 còn 85,5%; riêng nhóm `attachment` chỉ 12/20 vì đoạn chứa đáp án trong PDF dài rơi ra ngoài Top 5. Nhóm `table` thì khác: 19/21 đã có đúng đoạn bảng nhưng vẫn sai nhiều, do Qwen2.5-7B đọc bảng và do bước tách câu tách nhầm.
6. **Tại sao không tách câu hỏi bằng regex thay vì gọi LLM?**
   → Chữ `"và"` trong tiếng Việt thường nằm trong tên đơn vị (*"Toán ứng dụng và Tin học"*) hoặc nối hai thuộc tính của cùng một đối tượng; cắt chuỗi cơ học còn làm mất chủ ngữ ở vế sau.
7. **Tại sao `e5-small` và `CrossEncoder` để chạy CPU dù máy có RTX 4060 8 GB?**
   → Để nhường trọn VRAM cho Qwen2.5-7B (bản lượng tử hoá 4,7 GB cộng bộ nhớ ngữ cảnh), tránh tràn VRAM khi chạy kèm trình duyệt hay phần mềm quay màn hình.
8. **Nếu tối ưu tiếp, nhóm làm gì trước?**
   → Trước hết sửa khâu đánh giá: bỏ giới hạn cắt ngữ cảnh 6.000 ký tự rồi chấm lại, chấm thủ công 30–50 câu. Về hệ thống: lọc tên đơn vị HUST khỏi điều kiện tách câu, mở rộng đoạn lân cận cho PDF dài, thêm OCR, và thử định tuyến câu hỏi về bảng sang mô hình lớn hơn. Các mức cải thiện này chưa được đo.
