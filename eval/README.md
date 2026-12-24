# Đánh giá (Eval) Chatbot RAG tin tức HUST

Thư mục này chứa bộ công cụ chấm điểm chất lượng chatbot theo **3 tầng** (Truy xuất – Sinh câu trả lời – Từ chối), chạy trực tiếp trên máy cục bộ có GPU (đã kiểm chứng trên **NVIDIA GeForce RTX 4060 8 GB** với Ollama `qwen2.5:7b`).

## 1. Phương pháp đánh giá (3 tầng)

Một câu trả lời sai trong RAG có thể do **tìm nhầm tài liệu** (Retrieval), **LLM đọc sai / bịa thông tin** (Generation), hoặc **không từ chối** khi kho dữ liệu không có thông tin (Refusal). Hệ thống tách riêng 3 nhóm chỉ số:

### Tầng 1 — Truy xuất (Retrieval)
- **Hit@1, Hit@3, Hit@5** (mức bài viết `article_id`, kèm biến thể mức đoạn `chunk_id`): tỉ lệ câu hỏi tìm được ít nhất 1 bài nguồn đúng trong top-$k$.
- **MRR (Mean Reciprocal Rank)**: đánh giá thứ hạng xuất hiện đầu tiên của bài nguồn đúng (hạng 1 = `1.0`, hạng 2 = `0.5`…).
- **Recall@5**: tỉ lệ bài nguồn đúng tìm đủ trong top-5 (quan trọng cho câu hỏi nhiều ý `multi` cần $\ge 2$ bài).

### Tầng 2 — Sinh câu trả lời (Generation)
- **Correctness (LLM-as-a-Judge, thang 0–2)**:
  - `2`: đúng đầy đủ các ý chính, tên riêng, con số, ngày tháng so với đáp án chuẩn (với câu `unanswerable`: từ chối đúng).
  - `1`: đúng một phần (thiếu ý hoặc sai nhẹ chi tiết phụ).
  - `0`: sai trọng tâm, bịa thông tin, hoặc từ chối nhầm.
  - Báo cáo hiển thị **Accuracy** (`% câu đạt 2/2`) và **Correctness chuẩn hoá** (`điểm TB / 2`).
- **Faithfulness (LLM-as-a-Judge, thang 0–2)**: kiểm tra các ý trong câu trả lời có căn cứ trực tiếp trong ngữ cảnh `context` đã truy xuất không.
- **Token F1** (tiếng Việt) & **Number Recall**: chỉ số tự động không tốn API, đo độ trùng từ và độ chính xác của các con số (đã loại bỏ dấu trích dẫn `[n]`).
- **Citation Precision**: tỉ lệ chỉ số trích dẫn `[n]` trỏ đúng vào bài viết nguồn (`gold_article_ids`).

### Tầng 3 — Khả năng từ chối (Refusal)
- **Refusal Precision / Recall / F1**: đo khả năng bot từ chối đúng các câu hỏi `unanswerable`.
- **False Refusal Rate**: tỉ lệ câu hỏi **có đáp án** trong DB nhưng bot lại từ chối nhầm.

## 2. Cấu trúc file

| File | Chức năng |
|---|---|
| `eval/metrics.py` | Toàn bộ hàm tính chỉ số tự động (thuần Python, không cần `torch`). |
| `eval/judge_llm.py` | Client gọi API tương thích OpenAI cho Judge LLM, có retry backoff (429/5xx) và tự tương thích model reasoning (`max_completion_tokens`). |
| `eval/gen_testset.py` | Sinh bộ test phân tầng từ `data/hust.db` (text/table/attachment + multi + unanswerable). |
| `eval/run_eval.py` | Chạy chatbot trên testset theo từng cấu hình (`ollama`/`api`, `--verify`, `--no-decompose`), hoặc `--retrieval-only` để chỉ đo tầng tìm kiếm (không gọi LLM). |
| `eval/judge.py` | Tính chỉ số tự động + gọi LLM-as-a-Judge chấm `predictions.jsonl` → `judged.jsonl`. |
| `eval/report.py` | Tổng hợp bảng so sánh nhiều cấu hình + phân tích 10 câu sai tiêu biểu (`report.md`, `summary.json`). |
| `eval/test_metrics.py` | Kiểm thử đơn vị cho `eval/metrics.py` (7/7 PASS). |

## 3. Quy trình đánh giá trên máy cục bộ (GPU RTX 4060 8 GB)

Toàn bộ 7 cấu hình (4 cấu hình tầng tìm kiếm + 3 cấu hình đường ống Qwen 2.5 7B) được chạy trên cùng một máy Windows có **NVIDIA GeForce RTX 4060 Laptop GPU (8 GB VRAM)**, giúp số liệu tốc độ đồng nhất và sát với môi trường chạy demo thực tế.

### Bước 1 — Chuẩn bị dữ liệu và bộ câu hỏi kiểm thử
1. Tạo file `.env` từ `.env.example`, giữ mặc định Ollama (`LLM_PROVIDER=ollama`, `OLLAMA_MODEL=qwen2.5:7b`) và điền thông tin OpenAI cho giám khảo chấm điểm:
   ```ini
   JUDGE_BASE_URL=https://api.openai.com/v1
   JUDGE_API_KEY=sk-...
   JUDGE_MODEL=gpt-6.1-terra
   EVAL_SLEEP=0
   ```
2. Đóng băng snapshot `data/hust.db` (407 bài viết, 3.215 đoạn văn) bằng `python update.py` và kiểm thử đơn vị bộ chỉ số:
   ```powershell
   python eval/test_metrics.py
   ```
3. Sinh bộ kiểm thử 130 câu (`eval/data/testset.jsonl`, `seed=42`, đã lưu sẵn trong repo):
   ```powershell
   python eval/gen_testset.py --n 100 --n-multi 10 --n-neg 20 --seed 42
   ```

### Bước 2 — Chạy 4 cấu hình tầng tìm kiếm (`--retrieval-only`, không tốn API)
```powershell
python eval/run_eval.py --retrieval-only --mode hybrid --tag retr_hybrid --resume
python eval/run_eval.py --retrieval-only --mode bm25 --tag retr_bm25 --resume
python eval/run_eval.py --retrieval-only --mode vector --tag retr_vector --resume
python eval/run_eval.py --retrieval-only --mode hybrid --no-rerank --tag retr_hybrid_norerank --resume
```

### Bước 3 — Chạy 3 cấu hình Qwen 2.5 7B qua Ollama trên RTX 4060
Kiểm tra `ollama pull qwen2.5:7b` và `ollama ps` hiển thị `100% GPU` (tắt bớt ứng dụng chiếm VRAM khi chạy benchmark), sau đó chạy:
```powershell
python eval/run_eval.py --provider ollama --mode hybrid --tag qwen_default --resume
python eval/run_eval.py --provider ollama --mode hybrid --no-decompose --tag qwen_nodecompose --resume
python eval/run_eval.py --provider ollama --mode hybrid --verify --tag qwen_verify --resume
```

### Bước 4 — Chấm điểm và tổng hợp báo cáo
```powershell
foreach ($t in "retr_hybrid","retr_bm25","retr_vector","retr_hybrid_norerank","qwen_default","qwen_nodecompose","qwen_verify") {
    python eval/judge.py "eval/results/$t/predictions.jsonl" --resume
}
python eval/report.py
```

Mọi lệnh sinh bộ test, chạy bot và chấm điểm đều hỗ trợ `--resume` để chạy tiếp ngay tại câu đang dở nếu bị gián đoạn.

## 4. Lưu ý để kết quả đáng tin cậy

1. **Đóng băng snapshot DB**: Giữ cố định `data/hust.db` trong suốt quá trình so sánh 7 cấu hình (không chạy `update.py` giữa chừng) để toàn bộ cấu hình dùng chung một tập bài viết và `gold_article_ids`.
2. **Tránh câu hỏi phụ thuộc ngày chạy**: Prompt sinh bộ test cấm các cụm từ "gần đây", "năm nay", "sắp tới" vì `SYSTEM_PROMPT` gắn ngày hiện tại (`date.today()`).
3. **Giám khảo độc lập khác họ**: Dùng OpenAI (`gpt-6.1-terra`) chấm câu trả lời của `qwen2.5:7b` giúp hạn chế thiên vị tự chấm so với việc dùng chính Qwen chấm Qwen.
4. **Cấu hình GPU 8 GB**: Trong `rag/index.py`, `e5-small` và `CrossEncoder` chạy trên CPU để dành trọn 8 GB VRAM cho Ollama (`qwen2.5:7b` chiếm ~4,7–6,5 GB VRAM). Khi vừa chạy vừa quay màn hình OBS, có thể hạ `OLLAMA_NUM_CTX=4096` trong `.env` để giữ `100% GPU`.
