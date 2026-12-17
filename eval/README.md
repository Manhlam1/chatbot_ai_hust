# Đánh giá (Eval) Chatbot RAG tin tức HUST

Thư mục này chứa bộ công cụ chấm điểm chất lượng chatbot theo **3 tầng** (Truy xuất – Sinh câu trả lời – Từ chối) và notebook chạy trọn gói trên **Google Colab** (phù hợp khi máy cá nhân không đủ tài nguyên chạy model local).

## 1. Phương pháp đánh giá (3 tầng)

Một câu trả lời sai trong RAG có thể do **tìm nhầm tài liệu** (Retrieval) hoặc **LLM đọc sai / bịa thông tin** (Generation), hoặc **không biết từ chối** khi dữ liệu không có (Refusal). Vì vậy hệ thống tách riêng 3 nhóm chỉ số:

### Tầng 1 — Truy xuất (Retrieval)
- **Hit@1, Hit@3, Hit@5** (mức bài viết `article_id`, kèm biến thể mức đoạn `chunk_id`): tỉ lệ câu hỏi tìm được ít nhất 1 bài nguồn đúng trong top-k.
- **MRR (Mean Reciprocal Rank)**: đánh giá thứ hạng xuất hiện đầu tiên của bài nguồn đúng (đứng hạng 1 = `1.0`, hạng 2 = `0.5`…).
- **Recall@5**: tỉ lệ bài nguồn đúng tìm được trong top-5 (đặc biệt quan trọng cho câu hỏi nhiều ý `multi` cần ≥ 2 bài).

### Tầng 2 — Sinh câu trả lời (Generation)
- **Correctness (LLM-as-a-Judge, thang 0–2)**:
  - `2`: đúng đầy đủ các ý chính, tên riêng, con số, ngày tháng so với đáp án chuẩn (với câu `unanswerable`: từ chối đúng).
  - `1`: đúng một phần (thiếu ý hoặc sai nhẹ chi tiết phụ).
  - `0`: sai trọng tâm, bịa thông tin, hoặc từ chối nhầm.
  - Báo cáo hiển thị **Accuracy** (`% câu đạt 2/2`) và **Correctness chuẩn hoá** (`điểm TB / 2`).
- **Faithfulness (LLM-as-a-Judge, thang 0–2)**: mọi ý trong câu trả lời có căn cứ trực tiếp trong ngữ cảnh `context` đã truy xuất không (phát hiện ảo giác / gán nhầm).
- **Token F1** (tiếng Việt) & **Number Recall**: chỉ số tự động không tốn API, đo độ trùng từ và độ chính xác của các con số (đã loại bỏ dấu trích dẫn `[n]`).
- **Citation Precision**: tỉ lệ chỉ số trích dẫn `[n]` trỏ đúng vào bài viết nguồn (`gold_article_ids`).

### Tầng 3 — Khả năng từ chối (Refusal)
- **Refusal Precision / Recall / F1**: đo mức độ bot từ chối đúng các câu hỏi `unanswerable` (không có trong dữ liệu).
- **False Refusal Rate**: tỉ lệ câu hỏi **có đáp án** trong DB nhưng bot lại từ chối nhầm.

## 2. Cấu trúc file

| File | Chức năng |
|---|---|
| `eval/metrics.py` | Toàn bộ hàm tính chỉ số tự động (thuần Python, không cần `torch`, test trực tiếp ở local). |
| `eval/judge_llm.py` | Client gọi API tương thích OpenAI cho Judge LLM, có retry backoff (429/5xx) và `EVAL_SLEEP`. |
| `eval/gen_testset.py` | Sinh bộ test phân tầng từ `data/hust.db` (text/table/attachment + multi + unanswerable). |
| `eval/run_eval.py` | Chạy chatbot trên testset theo từng cấu hình (`ollama`/`api`, `--verify`, `--no-decompose`), hoặc `--retrieval-only` để chỉ đo tầng tìm kiếm (không gọi LLM). |
| `eval/judge.py` | Tính chỉ số tự động + gọi LLM-as-a-judge chấm `predictions.jsonl` → `judged.jsonl`. |
| `eval/report.py` | Tổng hợp bảng so sánh nhiều cấu hình + phân tích 10 câu sai tiêu biểu (`report.md`, `summary.json`). |
| `eval/colab_eval.ipynb` | Notebook Google Colab chạy trọn quy trình và lưu dữ liệu/kết quả lên Google Drive. |
| `eval/test_metrics.py` | Kiểm thử đơn vị cho `eval/metrics.py`. |

## 3. Quy trình thực hiện (chia việc 2 máy: Laptop + Colab GPU T4)

Để vừa **crawl nhanh không bị chặn** từ mạng Việt Nam, vừa chấm đúng **Qwen 2.5 7B** (cấu hình local mặc định cần GPU), đồng thời dùng **OpenAI API làm giám khảo độc lập** (khác họ với Qwen để giảm thiên vị), quy trình chia thành 2 phần:

### Phần A — Trên laptop cá nhân (CPU là đủ)

1. Tạo file `.env` từ `.env.example` và điền thông tin OpenAI cho Judge:
   ```ini
   JUDGE_BASE_URL=https://api.openai.com/v1
   JUDGE_API_KEY=sk-...
   JUDGE_MODEL=<đúng model ID trong trang OpenAI>
   EVAL_SLEEP=0
   ```
2. Crawl dữ liệu và tạo chỉ mục (đóng băng snapshot `data/hust.db`):
   ```bash
   python update.py
   ```
3. Sinh bộ câu hỏi kiểm thử (100 câu đơn + 10 câu nhiều ý + 20 câu không trả lời được):
   ```bash
   python eval/gen_testset.py --n 100 --n-multi 10 --n-neg 20 --seed 42
   ```
4. *(Khuyên làm)* Đo riêng tầng tìm kiếm với cờ **`--retrieval-only`** — không gọi LLM, chỉ chạy embedding + rerank trên CPU để so sánh `hybrid`, `bm25`, `vector`, `hybrid --no-rerank` (đo Hit@5, MRR và tách bạch lỗi tìm kiếm với lỗi LLM):
   ```bash
   python eval/run_eval.py --retrieval-only --mode hybrid --tag retr_hybrid
   python eval/run_eval.py --retrieval-only --mode bm25 --tag retr_bm25
   python eval/run_eval.py --retrieval-only --mode vector --tag retr_vector
   python eval/run_eval.py --retrieval-only --mode hybrid --no-rerank --tag retr_hybrid_norerank

   python eval/judge.py eval/results/retr_hybrid/predictions.jsonl
   python eval/judge.py eval/results/retr_bm25/predictions.jsonl
   python eval/judge.py eval/results/retr_vector/predictions.jsonl
   python eval/judge.py eval/results/retr_hybrid_norerank/predictions.jsonl
   python eval/report.py
   ```
5. Upload các file sau lên thư mục **`MyDrive/hust_rag/`** trên Google Drive:
   - `data/hust.db` (bắt buộc)
   - `eval/data/testset.jsonl` và `eval/data/testset_meta.json` (nếu đã sinh ở bước 3)
   - Cả thư mục `eval/` (nếu bạn chưa đẩy thư mục `eval/` lên nhánh GitHub của mình)

### Phần B — Trên Google Colab (GPU T4)

1. Mở [colab_eval.ipynb](colab_eval.ipynb) trên Google Colab và chọn **Runtime → Change runtime type → T4 GPU**.
2. Mở mục **Secrets** (🔑 bên trái) và thêm **`OPENAI_API_KEY`**.
3. Chạy lần lượt **Bước 1 → Bước 7** trong notebook:
   - Cài Ollama + tải `qwen2.5:7b` chạy trên GPU T4.
   - Chạy 3 cấu hình Qwen: `qwen_default`, `qwen_verify` (`--verify`), `qwen_nodecompose` (`--no-decompose`) — ghi trực tiếp vào `MyDrive/hust_rag/results/` sau từng câu.
   - Tự động chấm bằng OpenAI Judge và tổng hợp `report.md` + `summary.json`.
   - *(Tuỳ chọn Bước 8)*: có thể chạy `--retrieval-only` ngay trên Colab nếu chưa chạy ở laptop.

Mọi lệnh sinh bộ test, chạy bot và chấm điểm đều hỗ trợ `--resume` để chạy tiếp ngay tại chỗ nếu bị ngắt giữa chừng.

## 4. Lưu ý quan trọng để kết quả đánh giá đáng tin cậy

1. **Đóng băng snapshot DB**: Khi đã sinh `eval/data/testset.jsonl`, hãy giữ cố định file `data/hust.db` trong suốt quá trình so sánh các cấu hình (file `testset_meta.json` lưu thống kê DB đi kèm). Không chạy `update.py` giữa chừng.
2. **Duyệt tay (human review) bộ test**:
   - Bắt buộc kiểm tra lại các câu có `"needs_review": true` (nhóm `unanswerable` và `multi`). Nhóm `unanswerable` gồm 2 kiểu (tỉ lệ chỉnh bằng `--neg-near-ratio`, mặc định `0.75`): `near_miss` (hỏi đúng sự kiện trong một bài thật nhưng hỏi chi tiết bài không có) và `out_of_scope` (ngoài phạm vi tin tức). Với mỗi câu `near_miss`, hãy mở `source_url` (kiểm tra cả tệp đính kèm nếu có) để chắc chắn chi tiết trong `missing_detail` thực sự không có đáp án.
   - Nên đọc nhanh thêm khoảng ~20% câu hỏi đơn để loại câu hỏi mơ hồ hoặc đáp án chuẩn thiếu ý.
3. **Tránh câu hỏi phụ thuộc ngày chạy**: Prompt sinh bộ test đã cấm các từ "gần đây", "năm nay", "sắp tới", vì `SYSTEM_PROMPT` của chatbot gắn `date.today()`. Khi duyệt tay nên xoá/sửa nếu còn sót.
4. **Giảm thiên vị Judge LLM**: Dùng **OpenAI API** để chấm câu trả lời của **Qwen 2.5 7B** là lựa chọn tốt vì giám khảo khác họ và mạnh hơn model được chấm, tránh tình trạng model tự chấm ưu ái chính mình.
5. **Bản quyền & Git**: `eval/data/testset.jsonl` có thể chứa tiêu đề/trích đoạn bài viết từ `hust.edu.vn`; cân nhắc không đẩy dữ liệu lớn trong `eval/data/` hoặc `eval/results/` lên repo công khai nếu chỉ cần nộp mã nguồn và `report.md`.
