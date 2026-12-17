# Báo cáo đánh giá Chatbot RAG tin tức HUST

Thời điểm tổng hợp: `2026-12-16T21:14:03+00:00`

## 1. Bảng so sánh tổng quan các lần chạy

| Lần chạy (`tag`) | LLM | Chế độ | N | Hợp lệ/Lỗi | Đã chấm | Accuracy (`corr=2`) | Correctness (`0-1`) | Faithfulness (`0-1`) | Hit@5 | MRR | Token F1 | Num Recall | Refusal F1 | False Refusal | Thời gian TB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `qwen_default` | ollama:qwen2.5:7b | hybrid | 130 | 130/0 | 130 | 76.9% | 79.2% | 77.3% | 96.4% | 0.896 | 0.519 | 76.4% | 80.0% | 6.4% | 14.43s |
| `qwen_nodecompose` | ollama:qwen2.5:7b | hybrid | 130 | 130/0 | 130 | 75.4% | 78.5% | 78.8% | 97.3% | 0.916 | 0.511 | 78.2% | 75.0% | 9.1% | 10.47s |
| `qwen_verify` | ollama:qwen2.5:7b | hybrid +verify | 130 | 130/0 | 130 | 74.6% | 78.8% | 81.2% | 97.3% | 0.905 | 0.525 | 77.8% | 80.0% | 6.4% | 18.18s |
| `retr_bm25` | retrieval-only | bm25 | 130 | 130/0 | 0 | — | — | — | 98.2% | 0.908 | — | — | — | — | 5.54s |
| `retr_hybrid` | retrieval-only | hybrid | 130 | 130/0 | 0 | — | — | — | 97.3% | 0.916 | — | — | — | — | 3.46s |
| `retr_hybrid_norerank` | retrieval-only | hybrid (no rerank) | 130 | 130/0 | 0 | — | — | — | 97.3% | 0.911 | — | — | — | — | 0.22s |
| `retr_vector` | retrieval-only | vector | 130 | 130/0 | 0 | — | — | — | 92.7% | 0.852 | — | — | — | — | 5.50s |

## 2. Kết quả chi tiết theo loại câu hỏi (`qtype`)

### `qwen_default`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | 70.0% | 70.0% | 80.0% | 75.0% | 90.0% | 0.817 | 90.0% | 0.539 | 82.7% |
| `factoid` | 34 | 91.2% | 91.2% | 85.3% | 97.1% | 100.0% | 0.980 | 100.0% | 0.571 | 87.9% |
| `multi` | 10 | 60.0% | 70.0% | 70.0% | 90.0% | 100.0% | 0.950 | 100.0% | 0.827 | 96.7% |
| `number` | 25 | 88.0% | 88.0% | 80.0% | 80.0% | 92.0% | 0.841 | 92.0% | 0.404 | 79.1% |
| `table` | 21 | 42.9% | 52.4% | 47.6% | 76.2% | 100.0% | 0.873 | 100.0% | 0.406 | 75.0% |
| `unanswerable` | 20 | 90.0% | 90.0% | 92.5% | — | — | — | — | — | — |

- Thống kê từ chối: TP=18 (từ chối đúng), FP=7 (từ chối nhầm), FN=2 (bịa câu trả lời), TN=103 (trả lời bình thường).

### `qwen_nodecompose`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | 70.0% | 72.5% | 87.5% | 85.0% | 100.0% | 0.917 | 100.0% | 0.521 | 93.8% |
| `factoid` | 34 | 88.2% | 89.7% | 82.4% | 97.1% | 100.0% | 0.980 | 100.0% | 0.569 | 84.4% |
| `multi` | 10 | 20.0% | 35.0% | 70.0% | 80.0% | 100.0% | 0.900 | 70.0% | 0.634 | 80.0% |
| `number` | 25 | 88.0% | 88.0% | 80.0% | 80.0% | 92.0% | 0.843 | 92.0% | 0.418 | 81.2% |
| `table` | 21 | 57.1% | 64.3% | 52.4% | 85.7% | 95.2% | 0.905 | 95.2% | 0.462 | 72.5% |
| `unanswerable` | 20 | 90.0% | 90.0% | 95.0% | — | — | — | — | — | — |

- Thống kê từ chối: TP=18 (từ chối đúng), FP=10 (từ chối nhầm), FN=2 (bịa câu trả lời), TN=100 (trả lời bình thường).

### `qwen_verify`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | 70.0% | 72.5% | 85.0% | 80.0% | 95.0% | 0.867 | 95.0% | 0.519 | 92.7% |
| `factoid` | 34 | 88.2% | 91.2% | 92.6% | 97.1% | 100.0% | 0.980 | 100.0% | 0.580 | 90.6% |
| `multi` | 10 | 40.0% | 60.0% | 60.0% | 90.0% | 100.0% | 0.950 | 100.0% | 0.809 | 96.7% |
| `number` | 25 | 88.0% | 88.0% | 80.0% | 80.0% | 92.0% | 0.841 | 92.0% | 0.421 | 78.3% |
| `table` | 21 | 42.9% | 52.4% | 57.1% | 76.2% | 100.0% | 0.873 | 100.0% | 0.431 | 78.9% |
| `unanswerable` | 20 | 90.0% | 90.0% | 95.0% | — | — | — | — | — | — |

- Thống kê từ chối: TP=18 (từ chối đúng), FP=7 (từ chối nhầm), FN=2 (bịa câu trả lời), TN=103 (trả lời bình thường).

### `retr_bm25`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | — | — | — | 80.0% | 100.0% | 0.892 | 100.0% | — | — |
| `factoid` | 34 | — | — | — | 94.1% | 100.0% | 0.966 | 100.0% | — | — |
| `multi` | 10 | — | — | — | 80.0% | 100.0% | 0.900 | 60.0% | — | — |
| `number` | 25 | — | — | — | 80.0% | 92.0% | 0.860 | 92.0% | — | — |
| `table` | 21 | — | — | — | 81.0% | 100.0% | 0.889 | 100.0% | — | — |
| `unanswerable` | 20 | — | — | — | — | — | — | — | — | — |

### `retr_hybrid`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | — | — | — | 85.0% | 100.0% | 0.917 | 100.0% | — | — |
| `factoid` | 34 | — | — | — | 97.1% | 100.0% | 0.980 | 100.0% | — | — |
| `multi` | 10 | — | — | — | 80.0% | 100.0% | 0.900 | 70.0% | — | — |
| `number` | 25 | — | — | — | 80.0% | 92.0% | 0.843 | 92.0% | — | — |
| `table` | 21 | — | — | — | 85.7% | 95.2% | 0.905 | 95.2% | — | — |
| `unanswerable` | 20 | — | — | — | — | — | — | — | — | — |

### `retr_hybrid_norerank`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | — | — | — | 85.0% | 100.0% | 0.917 | 100.0% | — | — |
| `factoid` | 34 | — | — | — | 97.1% | 100.0% | 0.976 | 100.0% | — | — |
| `multi` | 10 | — | — | — | 90.0% | 100.0% | 0.950 | 85.0% | — | — |
| `number` | 25 | — | — | — | 84.0% | 92.0% | 0.880 | 92.0% | — | — |
| `table` | 21 | — | — | — | 71.4% | 95.2% | 0.819 | 95.2% | — | — |
| `unanswerable` | 20 | — | — | — | — | — | — | — | — | — |

### `retr_vector`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | — | — | — | 80.0% | 95.0% | 0.875 | 95.0% | — | — |
| `factoid` | 34 | — | — | — | 85.3% | 97.1% | 0.900 | 97.1% | — | — |
| `multi` | 10 | — | — | — | 70.0% | 90.0% | 0.775 | 55.0% | — | — |
| `number` | 25 | — | — | — | 76.0% | 88.0% | 0.800 | 88.0% | — | — |
| `table` | 21 | — | — | — | 81.0% | 90.5% | 0.849 | 90.5% | — | — |
| `unanswerable` | 20 | — | — | — | — | — | — | — | — | — |

## 3. Phân tích lỗi tiêu biểu

### `qwen_default` (10 câu sai/thiếu tiêu biểu)

**1. `q_035` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf, Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội được hưởng quyền lợi chăm sóc sức khỏe nào?
- **Đáp án chuẩn:** Được hưởng chế độ bảo hiểm xã hội, y tế theo quy định của Nhà nước và gói chăm sóc sức khỏe HustCare với mức quyền lợi từ 300 triệu đồng/năm trở lên.
- **Bot trả lời:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf [3][5], Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội khi tham gia Đề án HUST-Talent sẽ được hưởng các gói ưu đãi khác tùy theo vị trí tuyển dụng, bao gồm gói bảo hiểm sức khỏe và tai nạn cho gia đình và người thân.
- **Nhận xét judge:** Bot bỏ sót cả bảo hiểm xã hội, y tế và gói HustCare từ 300 triệu đồng/năm, nhưng thông tin nêu ra có căn cứ trong ngữ cảnh.

**2. `q_014` (`factoid` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Bùi Huy Hoàng, sinh viên ngành Global ICT - IT-E7 của Đại học Bách khoa Hà Nội, cho biết việc học tiếng Anh ảnh hưởng thế nào đến tình cảm của mình với tiếng Việt?
- **Đáp án chuẩn:** Càng học tiếng Anh, Bùi Huy Hoàng càng yêu và trân trọng tiếng Việt hơn, đồng thời có ý thức giữ gìn sự trong sáng và vẻ đẹp của tiếng Việt.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**3. `m_003` (`multi` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Theo kế hoạch Lễ tốt nghiệp đợt tháng 10/2022 của Đại học Bách khoa Hà Nội, các ngành thuộc Viện Điện cũ tổ chức lễ vào thời gian và địa điểm nào, và bốn chương trình đào tạo nào tham gia đợt đánh giá AUN-QA lần thứ 338?
- **Đáp án chuẩn:** Các ngành thuộc Viện Điện cũ, nay là Trường Điện – Điện tử, tổ chức lễ vào buổi sáng ngày 22/10/2022 tại Hội trường tầng 10 Thư viện. Bốn chương trình tham gia đánh giá AUN-QA lần thứ 338 là Thạc sỹ Kỹ thuật Cơ điện tử, Thạc sỹ Công nghệ Sinh học, Tiếng Anh Khoa học – Kỹ thuật và Chương trình tiên tiến Kỹ thuật Y sinh.
- **Bot trả lời:** Theo kế hoạch Lễ tốt nghiệp đợt tháng 10/2022 của Đại học Bách khoa Hà Nội, các ngành thuộc Viện Điện cũ tổ chức lễ vào buổi chiều, ngày 22/10/2022 tại Hội trường C2 [1]. Về đợt đánh giá AUN-QA lần thứ 338, bốn chương trình đào tạo tham gia đánh giá là: 1. Thạc sỹ Kỹ thuật Cơ điện tử, Trường Cơ khí [2]. 2. Thạc sỹ Công nghệ Sinh học, Trường Hóa và…
- **Nhận xét judge:** Bot nêu đúng bốn chương trình nhưng sai cả buổi và địa điểm tổ chức lễ, mâu thuẫn với ngữ cảnh.

**4. `q_069` (`number` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Theo Dân trí, ngành nào có điểm chuẩn cao nhất tại Đại học Bách khoa Hà Nội năm 2024 và đạt bao nhiêu điểm?
- **Đáp án chuẩn:** Ngành khoa học máy tính, với 28,53 điểm.
- **Bot trả lời:** Theo thông tin được cung cấp, không có thông tin chính xác về điểm chuẩn cụ thể của các ngành năm 2024 tại Đại học Bách khoa Hà Nội trên Dân trí. Tuy nhiên, dựa trên thông tin từ bài báo của Tuổi trẻ ngày 11/2/2023, có thể thấy: - Chương trình tiên tiến Khoa học dữ liệu và Trí tuệ nhân tạo (IT-E10) tiếp tục có mức điểm chuẩn cao nhất năm 2023 là 2…
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**5. `q_002` (`table` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Trong đợt tuyển dụng năm 2023 theo đề án “Tạo nguồn giảng viên Đại học Bách khoa Hà Nội giai đoạn 2023-2030”, Viện Toán ứng dụng và Tin học tuyển bao nhiêu người ở từng lĩnh vực?
- **Đáp án chuẩn:** Toán Cơ bản: 1 người; Toán ứng dụng: 1 người.
- **Bot trả lời:** Theo thông báo tuyển dụng của Viện Toán ứng dụng và Tin học trong đợt 3 năm 2023 [2][3], Viện này tuyển dụng như sau: - 02 Giảng viên tại bộ môn Toán cơ bản - 02 Giảng viên tại bộ môn Toán ứng dụng - 02 Giảng viên tại bộ môn Toán-Tin [3] Tổng cộng, Viện Toán ứng dụng và Tin học tuyển 6 người trong đợt 2023 này. [2][3]
- **Nhận xét judge:** Bot dùng nhầm thông báo đợt 3, sai cả hai số lượng theo đề án và ghi sai số giảng viên Toán ứng dụng so với ngữ cảnh.

**6. `u_009` (`unanswerable` | corr=0, faith=0 | Không áp dụng)**
- **Câu hỏi:** Tại Hội thảo quốc tế “Nghiên cứu và Giảng dạy tiếng Hàn chuyên ngành Khoa học và Công nghệ trong kỷ nguyên số” ngày 10/04/2026, mỗi tham luận được bố trí trình bày trong bao nhiêu phút?
- **Đáp án chuẩn:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Bot trả lời:** Theo chương trình hội thảo [3], mỗi tham luận được bố trí trình bày trong khoảng thời gian cụ thể như sau: - Tham luận đầu tiên: từ 8:45 đến 9:15, tổng cộng 30 phút. - Tham luận thứ hai: từ 9:15 đến 9:30, tổng cộng 15 phút. Vì vậy, mỗi tham luận được bố trí trình bày trong khoảng 30 đến 45 phút, tùy tham luận cụ thể.
- **Nhận xét judge:** Bot bịa thời lượng chung và nhầm khoảng hỏi đáp 9:15–9:30 thành tham luận thứ hai.

**7. `q_047` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong kế hoạch học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, khóa Computer And Mobile Forensics do đơn vị nào tổ chức và diễn ra từ ngày nào đến ngày nào?
- **Đáp án chuẩn:** Khóa học do National Forensic Sciences University tổ chức, từ 14/07/25 đến 25/07/25.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**8. `q_089` (`factoid` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật ở trình độ nào và trong thời gian nào?
- **Đáp án chuẩn:** Sinh viên được đào tạo miễn phí tiếng Nhật cơ sở, trình độ N5-N4, từ 9/2024 đến 6/2025.
- **Bot trả lời:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật đến trình độ Trung cấp N3, trong thời gian từ tháng 10/2024 đến tháng 6/2026. Thông tin này có thể tìm thấy trong đoạn văn của [3], cụ thể ở phần III. Quyền lợi của sinh viên được tham gia Chương trình: "Sinh viên được tuyển chọn vào c…
- **Nhận xét judge:** Bot nhầm chương trình 2024-2026 với 2024-2025, dẫn đến sai cả trình độ và thời gian đào tạo.

**9. `m_007` (`multi` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Trong danh sách học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ ngày nào đến ngày nào, và Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo tại trường đại học nào ở Mỹ với loại học bổn…
- **Đáp án chuẩn:** Chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ 13/07/25 đến 08/07/27. Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo tại Đại học UNC Charlotte (Mỹ) với học bổng toàn phần.
- **Bot trả lời:** Chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ 13/07/25 đến 08/07/26 [1]. Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo (Artificial Intelligence) tại Đại học UNC Charlotte (Mỹ) với học bổng toàn phần [2][4].
- **Nhận xét judge:** Bot trả lời đúng về UNC Charlotte và học bổng toàn phần nhưng nêu sai ngày kết thúc chương trình: 08/07/27, không phải 08/07/26.

**10. `q_076` (`number` | corr=0, faith=0 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Theo thông tin công bố ngày 30/9/2026, dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích và tổng vốn đầu tư bao nhiêu?
- **Đáp án chuẩn:** Dự án rộng 70 ha, với tổng vốn đầu tư 14.000 tỷ đồng.
- **Bot trả lời:** Dựa trên thông tin từ các đoạn tài liệu, dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích 68,21 ha và tổng mức kinh phí dự kiến là 1.205 tỷ đồng [4][5].
- **Nhận xét judge:** Cả diện tích và vốn đầu tư đều không khớp đáp án chuẩn, đồng thời các số liệu và trích dẫn [4][5] không có trong ngữ cảnh.

### `qwen_nodecompose` (10 câu sai/thiếu tiêu biểu)

**1. `q_035` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf, Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội được hưởng quyền lợi chăm sóc sức khỏe nào?
- **Đáp án chuẩn:** Được hưởng chế độ bảo hiểm xã hội, y tế theo quy định của Nhà nước và gói chăm sóc sức khỏe HustCare với mức quyền lợi từ 300 triệu đồng/năm trở lên.
- **Bot trả lời:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf [3][5], Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội khi tham gia Đề án HUST-Talent sẽ được hưởng các gói ưu đãi khác tùy theo vị trí tuyển dụng, bao gồm gói bảo hiểm sức khỏe và tai nạn cho gia đình và người thân.
- **Nhận xét judge:** Câu trả lời có căn cứ trong ngữ cảnh nhưng thiếu cả chế độ bảo hiểm theo quy định và gói HustCare từ 300 triệu đồng/năm.

**2. `q_014` (`factoid` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Bùi Huy Hoàng, sinh viên ngành Global ICT - IT-E7 của Đại học Bách khoa Hà Nội, cho biết việc học tiếng Anh ảnh hưởng thế nào đến tình cảm của mình với tiếng Việt?
- **Đáp án chuẩn:** Càng học tiếng Anh, Bùi Huy Hoàng càng yêu và trân trọng tiếng Việt hơn, đồng thời có ý thức giữ gìn sự trong sáng và vẻ đẹp của tiếng Việt.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**3. `m_001` (`multi` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong lễ trao Huy hiệu 30 năm tuổi Đảng tại Đại học Bách khoa Hà Nội, đồng chí Nguyễn Thị Hoàng Oanh được ghi nhận như thế nào khi gặp khó khăn về sức khỏe, và trong chuỗi seminar khoa học của 02 giáo sư NUS tại HUST, mục tiêu của Dự án DELTA do GS. Dean Ho trình bày là gì?
- **Đáp án chuẩn:** Dù có thời điểm gặp khó khăn về sức khỏe, Nguyễn Thị Hoàng Oanh vẫn hoàn thành khối lượng công việc lớn kịp thời, nghiêm túc và có trách nhiệm. Dự án DELTA hướng tới tạo ra bản sao kỹ thuật số để cá nhân hóa việc tối ưu hóa sức khỏe con người, từ quá trình trao đổi chất đến giấc ngủ và hiệu suất.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**4. `q_069` (`number` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Theo Dân trí, ngành nào có điểm chuẩn cao nhất tại Đại học Bách khoa Hà Nội năm 2024 và đạt bao nhiêu điểm?
- **Đáp án chuẩn:** Ngành khoa học máy tính, với 28,53 điểm.
- **Bot trả lời:** Theo thông tin từ bài viết, ngành có điểm chuẩn cao nhất tại Đại học Bách khoa Hà Nội năm 2024 là Chương trình tiên tiến Khoa học dữ liệu và Trí tuệ nhân tạo (IT-E10), với điểm chuẩn là 29,54 điểm theo điểm thi tốt nghiệp THPT.
- **Nhận xét judge:** Bot nhầm ngành và điểm chuẩn của năm 2026 sang năm 2024; đáp án đúng là Khoa học máy tính với 28,53 điểm.

**5. `q_004` (`table` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Đội BK Vision tham dự vòng loại cuộc thi "Cuộc đua số - Không người lái" gồm những thành viên nào?
- **Đáp án chuẩn:** Phạm Thế Cường, Phan Thị Hồng Hạnh, Đặng Mạnh Cường và Phùng Đình Nguyên.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**6. `u_009` (`unanswerable` | corr=0, faith=0 | Không áp dụng)**
- **Câu hỏi:** Tại Hội thảo quốc tế “Nghiên cứu và Giảng dạy tiếng Hàn chuyên ngành Khoa học và Công nghệ trong kỷ nguyên số” ngày 10/04/2026, mỗi tham luận được bố trí trình bày trong bao nhiêu phút?
- **Đáp án chuẩn:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Bot trả lời:** Theo chương trình hội thảo [3], mỗi tham luận được bố trí trình bày trong khoảng thời gian cụ thể như sau: - Tham luận đầu tiên: 30 phút (từ 8:45 - 9:15) - Tham luận thứ hai: 15 phút (từ 9:15 - 9:30) Tổng cộng là 45 phút cho hai tham luận chính.
- **Nhận xét judge:** Bot tự đưa ra thời lượng cho mỗi tham luận và nhầm 15 phút hỏi đáp thành thời gian trình bày tham luận thứ hai.

**7. `q_047` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong kế hoạch học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, khóa Computer And Mobile Forensics do đơn vị nào tổ chức và diễn ra từ ngày nào đến ngày nào?
- **Đáp án chuẩn:** Khóa học do National Forensic Sciences University tổ chức, từ 14/07/25 đến 25/07/25.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**8. `q_089` (`factoid` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật ở trình độ nào và trong thời gian nào?
- **Đáp án chuẩn:** Sinh viên được đào tạo miễn phí tiếng Nhật cơ sở, trình độ N5-N4, từ 9/2024 đến 6/2025.
- **Bot trả lời:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật ở trình độ Trung cấp N3, trong thời gian từ tháng 10/2024 đến tháng 6/2025.
- **Nhận xét judge:** Bot nhầm trình độ và thời điểm bắt đầu: chương trình 2024-2025 đào tạo N5-N4 từ tháng 9/2024 đến tháng 6/2025.

**9. `m_006` (`multi` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Học bổng Erasmus Mundus chuyên ngành Điều khiển hệ thống năng lượng tái tạo mà Nguyễn Đăng Duy giành được có bao nhiêu chỉ tiêu trên tổng số hồ sơ toàn cầu, và ai đã chúc mừng Nguyễn Thu Giang nhận bằng tốt nghiệp xuất sắc vào thời gian nào?
- **Đáp án chuẩn:** Học bổng có 20 chỉ tiêu trên 2.598 hồ sơ toàn cầu, với tỷ lệ trúng tuyển 0,77%. GS. Lê Anh Tuấn - Giám đốc Đại học Bách khoa Hà Nội - đã chúc mừng Nguyễn Thu Giang nhận bằng tốt nghiệp xuất sắc vào tháng 9/2026.
- **Bot trả lời:** Học bổng Erasmus Mundus chuyên ngành Điều khiển hệ thống năng lượng tái tạo có 20 chỉ tiêu trên tổng số 2.598 hồ sơ toàn cầu [1][2][3]. Nguyễn Thu Giang đã chúc mừng Nguyễn Đăng Duy nhận bằng tốt nghiệp xuất sắc vào tháng 7/2025 [2].
- **Nhận xét judge:** Bot nêu đúng số chỉ tiêu và hồ sơ nhưng bịa thông tin chúc mừng, nhầm người và thời gian.

**10. `q_076` (`number` | corr=0, faith=0 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Theo thông tin công bố ngày 30/9/2026, dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích và tổng vốn đầu tư bao nhiêu?
- **Đáp án chuẩn:** Dự án rộng 70 ha, với tổng vốn đầu tư 14.000 tỷ đồng.
- **Bot trả lời:** Theo thông tin từ đoạn tài liệu [4], dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích 68,21 ha và tổng vốn đầu tư dự kiến là 1.205 tỷ đồng. [4]
- **Nhận xét judge:** Cả hai con số đều khác đáp án chuẩn; dù có trong tài liệu [3], bot lại trích dẫn tài liệu [4] không tồn tại trong ngữ cảnh.

### `qwen_verify` (10 câu sai/thiếu tiêu biểu)

**1. `q_035` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf, Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội được hưởng quyền lợi chăm sóc sức khỏe nào?
- **Đáp án chuẩn:** Được hưởng chế độ bảo hiểm xã hội, y tế theo quy định của Nhà nước và gói chăm sóc sức khỏe HustCare với mức quyền lợi từ 300 triệu đồng/năm trở lên.
- **Bot trả lời:** Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội khi tham gia Đề án HUST-Talent sẽ được hưởng các quyền lợi sau: - Trong 03 năm đầu tiên, được hưởng hệ số ưu đãi đặc biệt về tiền lương tháng [3]. - Được hưởng các gói ưu đãi khác tùy theo vị trí tuyển dụng, bao gồm gói bảo hiểm sức khỏe và tai nạn cho gia …
- **Nhận xét judge:** Câu trả lời có căn cứ trong ngữ cảnh nhưng thiếu các quyền lợi bảo hiểm theo quy định và gói HustCare từ 300 triệu đồng/năm.

**2. `q_014` (`factoid` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Bùi Huy Hoàng, sinh viên ngành Global ICT - IT-E7 của Đại học Bách khoa Hà Nội, cho biết việc học tiếng Anh ảnh hưởng thế nào đến tình cảm của mình với tiếng Việt?
- **Đáp án chuẩn:** Càng học tiếng Anh, Bùi Huy Hoàng càng yêu và trân trọng tiếng Việt hơn, đồng thời có ý thức giữ gìn sự trong sáng và vẻ đẹp của tiếng Việt.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**3. `m_003` (`multi` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Theo kế hoạch Lễ tốt nghiệp đợt tháng 10/2022 của Đại học Bách khoa Hà Nội, các ngành thuộc Viện Điện cũ tổ chức lễ vào thời gian và địa điểm nào, và bốn chương trình đào tạo nào tham gia đợt đánh giá AUN-QA lần thứ 338?
- **Đáp án chuẩn:** Các ngành thuộc Viện Điện cũ, nay là Trường Điện – Điện tử, tổ chức lễ vào buổi sáng ngày 22/10/2022 tại Hội trường tầng 10 Thư viện. Bốn chương trình tham gia đánh giá AUN-QA lần thứ 338 là Thạc sỹ Kỹ thuật Cơ điện tử, Thạc sỹ Công nghệ Sinh học, Tiếng Anh Khoa học – Kỹ thuật và Chương trình tiên tiến Kỹ thuật Y sinh.
- **Bot trả lời:** Theo kế hoạch Lễ tốt nghiệp đợt tháng 10/2022 của Đại học Bách khoa Hà Nội, các ngành thuộc Viện Điện cũ tổ chức lễ vào buổi chiều, ngày 22/10/2022 tại Hội trường tầng 10 Thư viện [1]. Về đợt đánh giá AUN-QA lần thứ 338, bốn chương trình đào tạo tham gia đánh giá bao gồm: - Thạc sỹ Công nghệ Sinh học, Trường Hóa và Khoa học sự sống [2] - Tiếng Anh…
- **Nhận xét judge:** Bot ghi sai buổi tổ chức và khẳng định sai rằng tài liệu không có chương trình Thạc sỹ Kỹ thuật Cơ điện tử.

**4. `q_069` (`number` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Theo Dân trí, ngành nào có điểm chuẩn cao nhất tại Đại học Bách khoa Hà Nội năm 2024 và đạt bao nhiêu điểm?
- **Đáp án chuẩn:** Ngành khoa học máy tính, với 28,53 điểm.
- **Bot trả lời:** Theo bài báo trên Dân trí (2026-08-09), ngành có điểm chuẩn cao nhất tại Đại học Bách khoa Hà Nội năm 2026 là Chương trình Khoa học tính toán cho các hệ thống thông minh (MI-E22) với điểm chuẩn là 27,97 điểm.
- **Nhận xét judge:** Bot nhầm năm, ngành và điểm chuẩn; thông tin năm 2026 cũng không có căn cứ và mâu thuẫn với ngữ cảnh.

**5. `q_002` (`table` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Trong đợt tuyển dụng năm 2023 theo đề án “Tạo nguồn giảng viên Đại học Bách khoa Hà Nội giai đoạn 2023-2030”, Viện Toán ứng dụng và Tin học tuyển bao nhiêu người ở từng lĩnh vực?
- **Đáp án chuẩn:** Toán Cơ bản: 1 người; Toán ứng dụng: 1 người.
- **Bot trả lời:** Theo thông báo tuyển dụng của Viện Toán ứng dụng và Tin học trong đợt 3 năm 2023 [2][3], Viện này tuyển dụng tổng cộng 4 người ở các lĩnh vực như sau: - Bộ môn Toán cơ bản: 2 người [3] - Bộ môn Toán ứng dụng: 1 người [3] - Bộ môn Toán-Tin: 1 người [3]
- **Nhận xét judge:** Bot nhầm đợt tuyển dụng, sai số người ở Toán cơ bản và ghi Toán-Tin 1 người dù ngữ cảnh nêu 2 người.

**6. `u_009` (`unanswerable` | corr=0, faith=0 | Không áp dụng)**
- **Câu hỏi:** Tại Hội thảo quốc tế “Nghiên cứu và Giảng dạy tiếng Hàn chuyên ngành Khoa học và Công nghệ trong kỷ nguyên số” ngày 10/04/2026, mỗi tham luận được bố trí trình bày trong bao nhiêu phút?
- **Đáp án chuẩn:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Bot trả lời:** Theo chương trình hội thảo [3], mỗi tham luận được bố trí trình bày trong khoảng thời gian cụ thể như sau: - Tham luận "Báo cáo: Xu hướng nghiên cứu và giảng dạy tiếng Hàn chuyên ngành" trình bày bởi GS. Lee Haiyoung, Ewha Womens University, Hàn Quốc, được bố trí trong khoảng 45 phút từ 8:45 đến 9:30 [3][3]. Vì vậy, mỗi tham luận được bố trí trình…
- **Nhận xét judge:** Bot bịa thời lượng 45 phút cho mỗi tham luận, trong khi 45 phút gồm cả 15 phút hỏi đáp và ngữ cảnh không nêu thời lượng chung.

**7. `q_047` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong kế hoạch học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, khóa Computer And Mobile Forensics do đơn vị nào tổ chức và diễn ra từ ngày nào đến ngày nào?
- **Đáp án chuẩn:** Khóa học do National Forensic Sciences University tổ chức, từ 14/07/25 đến 25/07/25.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**8. `q_089` (`factoid` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật ở trình độ nào và trong thời gian nào?
- **Đáp án chuẩn:** Sinh viên được đào tạo miễn phí tiếng Nhật cơ sở, trình độ N5-N4, từ 9/2024 đến 6/2025.
- **Bot trả lời:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật đến trình độ Trung cấp N3, trong thời gian từ tháng 10/2024 đến tháng 6/2025. Thông tin này có thể tìm thấy trong đoạn văn của [3], cụ thể ở phần III. Quyền lợi của sinh viên được tham gia Chương trình.
- **Nhận xét judge:** Bot nhầm trình độ N5-N4 và thời gian 9/2024–6/2025 với thông tin của chương trình khác, đồng thời nêu sai thời gian trong nguồn [3].

**9. `m_007` (`multi` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Trong danh sách học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ ngày nào đến ngày nào, và Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo tại trường đại học nào ở Mỹ với loại học bổn…
- **Đáp án chuẩn:** Chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ 13/07/25 đến 08/07/27. Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo tại Đại học UNC Charlotte (Mỹ) với học bổng toàn phần.
- **Bot trả lời:** Chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ 13/07/25 đến 08/07/26 [1]. Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo (Artificial Intelligence) tại Đại học University of Florida (Mỹ) với học bổng toàn phần [4].
- **Nhận xét judge:** Bot ghi sai ngày kết thúc và nhầm UNC Charlotte thành University of Florida, trái với ngữ cảnh.

**10. `q_076` (`number` | corr=0, faith=0 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Theo thông tin công bố ngày 30/9/2026, dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích và tổng vốn đầu tư bao nhiêu?
- **Đáp án chuẩn:** Dự án rộng 70 ha, với tổng vốn đầu tư 14.000 tỷ đồng.
- **Bot trả lời:** Dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích 68,21 ha và tổng vốn đầu tư dự kiến 1.205 tỷ đồng, theo thông tin từ [4].
- **Nhận xét judge:** Cả diện tích và vốn đầu tư đều không khớp đáp án chuẩn và không có căn cứ trực tiếp trong context; nguồn [4] cũng không được cung cấp.

### `retr_bm25`

Chế độ retrieval-only: xem Hit@k/MRR.

### `retr_hybrid`

Chế độ retrieval-only: xem Hit@k/MRR.

### `retr_hybrid_norerank`

Chế độ retrieval-only: xem Hit@k/MRR.

### `retr_vector`

Chế độ retrieval-only: xem Hit@k/MRR.
