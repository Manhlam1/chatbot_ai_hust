# Đánh giá chatbot RAG tin tức HUST

Thư mục này chứa các script chấm chất lượng chatbot theo 3 tầng: truy xuất, sinh câu trả lời và từ chối. Nhóm chạy toàn bộ 7 cấu hình trên cùng một máy Windows gắn GPU NVIDIA GeForce RTX 4060 Laptop (8 GB VRAM) với Ollama `qwen2.5:7b` (`Qwen2.5-7B`).

## 1. Phương pháp đánh giá

Một câu trả lời sai có thể do tìm nhầm tài liệu (retrieval), do LLM đọc sai hoặc bịa (generation), hoặc do bot không từ chối khi dữ liệu không có thông tin (refusal). Vì vậy các chỉ số được tách thành 3 nhóm.

### Tầng 1 — Truy xuất
- Hit@1, Hit@3, Hit@5 (tính theo bài `article_id`, có thêm bản theo đoạn `chunk_id`): tỉ lệ câu hỏi tìm được ít nhất 1 bài nguồn đúng trong top-$k$.
- MRR (Mean Reciprocal Rank): dựa trên thứ hạng đầu tiên của bài nguồn đúng (hạng 1 = `1.0`, hạng 2 = `0.5`…).
- Recall@5: tỉ lệ bài nguồn đúng có mặt trong top-5, dùng cho câu hỏi nhiều ý `multi` cần $\ge 2$ bài.

### Tầng 2 — Sinh câu trả lời
- Correctness (LLM-as-a-Judge, thang 0–2):
  - `2`: đúng đủ các ý chính, tên riêng, con số, ngày tháng so với đáp án chuẩn (câu `unanswerable` thì từ chối đúng).
  - `1`: đúng một phần (thiếu ý hoặc sai nhẹ chi tiết phụ).
  - `0`: sai trọng tâm, bịa thông tin, hoặc từ chối nhầm.
  - Báo cáo ghi Accuracy (`% câu đạt 2/2`) và Correctness chuẩn hoá (`điểm TB / 2`).
- Faithfulness (LLM-as-a-Judge, thang 0–2): các ý trong câu trả lời có căn cứ trong `context` đã truy xuất hay không.
- Token F1 (tiếng Việt) và Number Recall: chỉ số tự động, không tốn API, đo độ trùng từ và độ đúng của các con số (đã bỏ dấu trích dẫn `[n]`).
- Citation Precision: tỉ lệ trích dẫn `[n]` trỏ đúng vào bài nguồn (`gold_article_ids`).

### Tầng 3 — Từ chối
- Refusal Precision / Recall / F1: khả năng từ chối đúng các câu `unanswerable`.
- False Refusal Rate: tỉ lệ câu có đáp án trong DB nhưng bot lại từ chối.

## 2. Các file

| File | Chức năng |
|---|---|
| `eval/metrics.py` | Các hàm tính chỉ số tự động (Python thuần, không cần `torch`). |
| `eval/judge_llm.py` | Client gọi API tương thích OpenAI cho judge, có retry backoff (429/5xx) và xử lý model reasoning (`max_completion_tokens`). |
| `eval/gen_testset.py` | Sinh bộ test phân tầng từ `data/hust.db` (text/table/attachment + multi + unanswerable). |
| `eval/run_eval.py` | Chạy chatbot trên testset theo từng cấu hình (`ollama`/`api`, `--verify`, `--no-decompose`), hoặc `--retrieval-only` để chỉ đo tầng tìm kiếm (không gọi LLM). |
| `eval/judge.py` | Tính chỉ số tự động + gọi LLM-as-a-Judge chấm `predictions.jsonl` → `judged.jsonl`. |
| `eval/report.py` | Tổng hợp bảng so sánh các cấu hình và 10 câu sai tiêu biểu (`report.md`, `summary.json`). |
| `eval/test_metrics.py` | Unit test cho `eval/metrics.py`. |

## 3. Quy trình chạy

Cả 7 cấu hình (4 cấu hình tầng tìm kiếm + 3 cấu hình `Qwen2.5-7B`) đều chạy trên cùng một máy để thời gian phản hồi so sánh được trực tiếp với nhau.

### Bước 1 — Chuẩn bị dữ liệu và bộ câu hỏi
1. Tạo `.env` từ `.env.example`, giữ mặc định Ollama (`LLM_PROVIDER=ollama`, `OLLAMA_MODEL=qwen2.5:7b`) và điền thông tin OpenAI cho judge:
   ```ini
   JUDGE_BASE_URL=https://api.openai.com/v1
   JUDGE_API_KEY=sk-...
   JUDGE_MODEL=gpt-6.1-terra
   EVAL_SLEEP=0
   ```
2. Chốt snapshot `data/hust.db` (407 bài, 3.215 đoạn) bằng `python update.py`, rồi chạy unit test bộ chỉ số:
   ```powershell
   python eval/test_metrics.py
   ```
3. Sinh bộ test 130 câu (`eval/data/testset.jsonl`, `seed=42`, đã có sẵn trong repo):
   ```powershell
   python eval/gen_testset.py --n 100 --n-multi 10 --n-neg 20 --seed 42
   ```

### Bước 2 — 4 cấu hình tầng tìm kiếm (`--retrieval-only`, không tốn API)
```powershell
python eval/run_eval.py --retrieval-only --mode hybrid --tag retr_hybrid --resume
python eval/run_eval.py --retrieval-only --mode bm25 --tag retr_bm25 --resume
python eval/run_eval.py --retrieval-only --mode vector --tag retr_vector --resume
python eval/run_eval.py --retrieval-only --mode hybrid --no-rerank --tag retr_hybrid_norerank --resume
```

### Bước 3 — 3 cấu hình Qwen2.5-7B qua Ollama
Chạy `ollama pull qwen2.5:7b`, kiểm tra `ollama ps` báo `100% GPU` (nên tắt bớt ứng dụng chiếm VRAM), sau đó:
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

Các lệnh sinh bộ test, chạy bot và chấm điểm đều có `--resume` để chạy tiếp từ câu đang dở nếu bị ngắt giữa chừng.

## 4. Lưu ý

1. Giữ nguyên `data/hust.db` trong suốt quá trình so sánh 7 cấu hình (không chạy `update.py` giữa chừng) để mọi cấu hình dùng chung tập bài và `gold_article_ids`.
2. Prompt sinh bộ test cấm các cụm "gần đây", "năm nay", "sắp tới" vì `SYSTEM_PROMPT` có gắn ngày hiện tại (`date.today()`), câu hỏi kiểu đó sẽ phụ thuộc ngày chạy.
3. Dùng mô hình khác họ (`gpt-6.1-terra`) chấm câu trả lời của `Qwen2.5-7B`. Lưu ý cùng mô hình này cũng sinh bộ 130 câu hỏi và chưa có đối chiếu chấm thủ công, nên điểm chấm tự động là ước lượng ban đầu; ngoài ra `run_eval.py` đang cắt ngữ cảnh lưu cho judge ở mức 6.000 ký tự (`MAX_CONTEXT_CHARS`).
4. Với GPU 8 GB: trong `rag/index.py`, `e5-small` và `CrossEncoder` chạy trên CPU để dành VRAM cho Ollama (`qwen2.5:7b` chiếm khoảng 4,7–6,5 GB). Nếu vừa chạy vừa quay màn hình (OBS) thì có thể hạ `OLLAMA_NUM_CTX=4096` trong `.env` để giữ trạng thái `100% GPU`.

## 5. Đối chiếu mở rộng với DeepSeek V4.1 Flash và Qwen 4

Ngoài 7 cấu hình chính trên `Qwen2.5-7B`, repo lưu thêm 2 báo cáo đối chiếu mô hình sinh ở cùng chế độ `hybrid + rerank + decompose`:

- `eval/results_deepseek/`: `api:deepseek-v4.1-flash-1214-free` (snapshot 444 bài / 3.363 đoạn) — đạt **86,2% (112/130)**, nhóm bảng **81,0% (17/21)**, Faithfulness **94,2%**, từ chối đúng **20/20** (0 ca bịa), từ chối nhầm **13/110 (11,8%)**, thời gian TB **6,84 s**.
- `eval/results_qwen4/`: `ollama:qwen4` (`Qwen4-35B-A3B`, 23 GB trên Ollama, ~28,4 GB VRAM 100% GPU trên NVIDIA RTX PRO 6000 Blackwell 96 GB với `OLLAMA_REASONING_EFFORT=none`, cùng snapshot 407 bài / 3.215 đoạn với `qwen_default`) — đạt **85,4% (111/130)** (vượt `qwen_default` có ý nghĩa thống kê với McNemar hai phía $p = 0,0146$), nhóm bảng **81,0% (17/21)** ($p = 0,0215$), nhóm nhiều ý **70,0% (7/10)**, tệp đính kèm **75,0% (15/20)**, không có đáp án **95,0% (19/20)**, từ chối nhầm **8/110 (7,3%)**, Refusal F1 **80,9%**, Faithfulness **90,4%**, thời gian TB **4,51 s**.
