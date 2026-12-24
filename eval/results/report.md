# Báo cáo đánh giá Chatbot RAG tin tức HUST

Thời điểm tổng hợp: `2026-12-24T12:56:51+00:00`

## 1. Bảng so sánh tổng quan các lần chạy

| Lần chạy (`tag`) | LLM | Chế độ | N | Hợp lệ/Lỗi | Đã chấm | Accuracy (`corr=2`) | Correctness (`0-1`) | Faithfulness (`0-1`) | Hit@5 | MRR | Token F1 | Num Recall | Refusal F1 | False Refusal | Thời gian TB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `qwen_default` | ollama:qwen2.5:7b | hybrid | 130 | 130/0 | 130 | 75.4% | 78.5% | 76.2% | 97.3% | 0.905 | 0.523 | 75.0% | 78.3% | 7.3% | 6.72s |
| `qwen_nodecompose` | ollama:qwen2.5:7b | hybrid | 130 | 130/0 | 130 | 74.6% | 77.7% | 79.2% | 97.3% | 0.916 | 0.510 | 78.4% | 75.0% | 9.1% | 4.33s |
| `qwen_verify` | ollama:qwen2.5:7b | hybrid +verify | 130 | 130/0 | 130 | 73.8% | 78.8% | 78.8% | 97.3% | 0.905 | 0.519 | 77.8% | 78.3% | 7.3% | 8.05s |
| `retr_bm25` | retrieval-only | bm25 | 130 | 130/0 | 0 | — | — | — | 98.2% | 0.908 | — | — | — | — | 1.88s |
| `retr_hybrid` | retrieval-only | hybrid | 130 | 130/0 | 0 | — | — | — | 97.3% | 0.916 | — | — | — | — | 2.40s |
| `retr_hybrid_norerank` | retrieval-only | hybrid (no rerank) | 130 | 130/0 | 0 | — | — | — | 97.3% | 0.911 | — | — | — | — | 0.13s |
| `retr_vector` | retrieval-only | vector | 130 | 130/0 | 0 | — | — | — | 92.7% | 0.852 | — | — | — | — | 1.61s |

## 2. Kết quả chi tiết theo loại câu hỏi (`qtype`)

### `qwen_default`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | 70.0% | 70.0% | 70.0% | 80.0% | 95.0% | 0.867 | 95.0% | 0.515 | 88.5% |
| `factoid` | 34 | 91.2% | 91.2% | 88.2% | 97.1% | 100.0% | 0.980 | 100.0% | 0.581 | 89.4% |
| `multi` | 10 | 40.0% | 60.0% | 60.0% | 90.0% | 100.0% | 0.950 | 100.0% | 0.819 | 91.7% |
| `number` | 25 | 88.0% | 88.0% | 84.0% | 80.0% | 92.0% | 0.841 | 92.0% | 0.419 | 80.4% |
| `table` | 21 | 42.9% | 52.4% | 47.6% | 76.2% | 100.0% | 0.873 | 100.0% | 0.419 | 75.0% |
| `unanswerable` | 20 | 90.0% | 90.0% | 90.0% | — | — | — | — | — | — |

- Thống kê từ chối: TP=18 (từ chối đúng), FP=8 (từ chối nhầm), FN=2 (bịa câu trả lời), TN=102 (trả lời bình thường).

### `qwen_nodecompose`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | 65.0% | 70.0% | 75.0% | 85.0% | 100.0% | 0.917 | 100.0% | 0.516 | 93.8% |
| `factoid` | 34 | 91.2% | 91.2% | 83.8% | 97.1% | 100.0% | 0.980 | 100.0% | 0.572 | 85.9% |
| `multi` | 10 | 10.0% | 25.0% | 60.0% | 80.0% | 100.0% | 0.900 | 70.0% | 0.631 | 80.0% |
| `number` | 25 | 88.0% | 88.0% | 88.0% | 80.0% | 92.0% | 0.843 | 92.0% | 0.406 | 89.4% |
| `table` | 21 | 57.1% | 64.3% | 61.9% | 85.7% | 95.2% | 0.905 | 95.2% | 0.469 | 75.0% |
| `unanswerable` | 20 | 90.0% | 90.0% | 92.5% | — | — | — | — | — | — |

- Thống kê từ chối: TP=18 (từ chối đúng), FP=10 (từ chối nhầm), FN=2 (bịa câu trả lời), TN=100 (trả lời bình thường).

### `qwen_verify`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | 65.0% | 70.0% | 75.0% | 80.0% | 95.0% | 0.867 | 95.0% | 0.521 | 89.3% |
| `factoid` | 34 | 88.2% | 91.2% | 89.7% | 97.1% | 100.0% | 0.980 | 100.0% | 0.589 | 89.1% |
| `multi` | 10 | 40.0% | 65.0% | 50.0% | 90.0% | 100.0% | 0.950 | 100.0% | 0.808 | 91.7% |
| `number` | 25 | 88.0% | 88.0% | 84.0% | 80.0% | 92.0% | 0.841 | 92.0% | 0.405 | 84.1% |
| `table` | 21 | 42.9% | 52.4% | 59.5% | 76.2% | 100.0% | 0.873 | 100.0% | 0.399 | 76.3% |
| `unanswerable` | 20 | 90.0% | 90.0% | 92.5% | — | — | — | — | — | — |

- Thống kê từ chối: TP=18 (từ chối đúng), FP=8 (từ chối nhầm), FN=2 (bịa câu trả lời), TN=102 (trả lời bình thường).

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
- **Bot trả lời:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf [3][4], Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội khi tham gia Đề án HUST-Talent sẽ được hưởng các gói ưu đãi khác tùy theo vị trí tuyển dụng, bao gồm: - Gói bảo hiểm sức khỏe và tai nạn cho gia đình và người thân [3].
- **Nhận xét judge:** Câu trả lời có căn cứ trong ngữ cảnh nhưng không nêu bảo hiểm xã hội, y tế hoặc gói HustCare từ 300 triệu đồng/năm theo đáp án chuẩn.

**2. `q_014` (`factoid` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Bùi Huy Hoàng, sinh viên ngành Global ICT - IT-E7 của Đại học Bách khoa Hà Nội, cho biết việc học tiếng Anh ảnh hưởng thế nào đến tình cảm của mình với tiếng Việt?
- **Đáp án chuẩn:** Càng học tiếng Anh, Bùi Huy Hoàng càng yêu và trân trọng tiếng Việt hơn, đồng thời có ý thức giữ gìn sự trong sáng và vẻ đẹp của tiếng Việt.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**3. `m_007` (`multi` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Trong danh sách học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ ngày nào đến ngày nào, và Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo tại trường đại học nào ở Mỹ với loại học bổn…
- **Đáp án chuẩn:** Chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ 13/07/25 đến 08/07/27. Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo tại Đại học UNC Charlotte (Mỹ) với học bổng toàn phần.
- **Bot trả lời:** Chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ 13/07/25 đến 08/07/26 [1]. Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo (Artificial Intelligence) tại Đại học UNC Charlotte (Mỹ) với học bổng toàn phần [2][4].
- **Nhận xét judge:** Bot trả lời đúng trường và học bổng, nhưng ghi sai ngày kết thúc 08/07/26 thay vì 08/07/27, trái với đáp án và ngữ cảnh.

**4. `q_069` (`number` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Theo Dân trí, ngành nào có điểm chuẩn cao nhất tại Đại học Bách khoa Hà Nội năm 2024 và đạt bao nhiêu điểm?
- **Đáp án chuẩn:** Ngành khoa học máy tính, với 28,53 điểm.
- **Bot trả lời:** Theo thông tin được cung cấp, không có thông tin chính xác về điểm chuẩn cao nhất của Đại học Bách khoa Hà Nội năm 2024. Tuy nhiên, thông tin được cung cấp cho năm 2026 cho thấy: - Chương trình Khoa học dữ liệu và Trí tuệ nhân tạo (IT-E10) có điểm chuẩn cao nhất năm 2026 là 29,54 điểm. - Chương trình Khoa học máy tính (IT1) có điểm chuẩn là 29,27 …
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**5. `q_002` (`table` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Trong đợt tuyển dụng năm 2023 theo đề án “Tạo nguồn giảng viên Đại học Bách khoa Hà Nội giai đoạn 2023-2030”, Viện Toán ứng dụng và Tin học tuyển bao nhiêu người ở từng lĩnh vực?
- **Đáp án chuẩn:** Toán Cơ bản: 1 người; Toán ứng dụng: 1 người.
- **Bot trả lời:** Theo thông báo tuyển dụng của Viện Toán ứng dụng và Tin học trong đợt 3 năm 2023 [2][3], Viện này tuyển dụng như sau: - 02 Giảng viên tại bộ môn Toán cơ bản - 02 Giảng viên tại bộ môn Toán ứng dụng - 02 Giảng viên tại bộ môn Toán-Tin [3] Tổng cộng, Viện Toán ứng dụng và Tin học tuyển 6 người trong đợt 2023 này. [2][3]
- **Nhận xét judge:** Bot nhầm đợt tuyển dụng, ghi sai số lượng của cả hai lĩnh vực so với đáp án chuẩn và sai số lượng Toán ứng dụng ngay cả theo nguồn được dẫn.

**6. `u_009` (`unanswerable` | corr=0, faith=0 | Không áp dụng)**
- **Câu hỏi:** Tại Hội thảo quốc tế “Nghiên cứu và Giảng dạy tiếng Hàn chuyên ngành Khoa học và Công nghệ trong kỷ nguyên số” ngày 10/04/2026, mỗi tham luận được bố trí trình bày trong bao nhiêu phút?
- **Đáp án chuẩn:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Bot trả lời:** Theo chương trình hội thảo [3], mỗi tham luận được bố trí trình bày trong khoảng thời gian như sau: - Tham luận "Báo cáo: Xu hướng nghiên cứu và giảng dạy tiếng Hàn chuyên ngành" trình bày trong 15 phút (từ 8:45 đến 9:15). - Tham luận "Mô hình giảng dạy tiếng Anh chuyên ngành tại Đại học Bách khoa Hà Nội" trình bày trong 1 tiếng 45 phút (từ 9:45 đ…
- **Nhận xét judge:** Bot bịa thời lượng mỗi tham luận, tính sai 8:45–9:15 và gán toàn bộ thời lượng phiên toàn thể cho một tham luận.

**7. `q_047` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong kế hoạch học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, khóa Computer And Mobile Forensics do đơn vị nào tổ chức và diễn ra từ ngày nào đến ngày nào?
- **Đáp án chuẩn:** Khóa học do National Forensic Sciences University tổ chức, từ 14/07/25 đến 25/07/25.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**8. `q_089` (`factoid` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật ở trình độ nào và trong thời gian nào?
- **Đáp án chuẩn:** Sinh viên được đào tạo miễn phí tiếng Nhật cơ sở, trình độ N5-N4, từ 9/2024 đến 6/2025.
- **Bot trả lời:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật tới trình độ Trung cấp N3, trong thời gian từ tháng 10/2024 đến tháng 6/2026. Thông tin này có thể tìm thấy trong đoạn văn của [3], cụ thể ở phần III. Quyền lợi của sinh viên được tham gia Chương trình: "• Được đào tạo miễn phí tiếng N…
- **Nhận xét judge:** Bot gán nhầm trình độ N3 và thời gian của chương trình 2024-2026 cho chương trình 2024-2025, vốn đào tạo N5-N4 từ 9/2024 đến 6/2025.

**9. `m_010` (`multi` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Hội thảo tuyển dụng của LG INNOTEK Việt Nam Hải Phòng tháng 5/2023 cho biết thu nhập kỹ sư là bao nhiêu và hồ sơ xét học bổng Tokai Kogyo năm học 2016 - 2017 được nhận trong thời gian nào?
- **Đáp án chuẩn:** Thu nhập kỹ sư tại LG INNOTEK Việt Nam Hải Phòng là 12 ~ 15tr/tháng. Hồ sơ xét học bổng Tokai Kogyo được nhận từ 10/10/2016 đến hết 09/12/2016.
- **Bot trả lời:** Thu nhập kỹ sư từ 11 ~ 14tr/tháng [3]. Hồ sơ xét học bổng Tokai Kogyo năm học 2016 - 2017 được nhận từ 10/10/2016 đến hết 09/12/2016 [2].
- **Nhận xét judge:** Bot nêu đúng thời gian nhận hồ sơ nhưng gán nhầm mức thu nhập của hội thảo tháng 2 cho hội thảo tháng 5.

**10. `q_076` (`number` | corr=0, faith=0 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Theo thông tin công bố ngày 30/9/2026, dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích và tổng vốn đầu tư bao nhiêu?
- **Đáp án chuẩn:** Dự án rộng 70 ha, với tổng vốn đầu tư 14.000 tỷ đồng.
- **Bot trả lời:** Dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích 68,21 ha và tổng vốn đầu tư dự kiến 1.205 tỷ đồng, theo thông tin từ [4][5].
- **Nhận xét judge:** Cả diện tích và vốn đầu tư đều không khớp đáp án chuẩn, đồng thời các con số và nguồn [4][5] không có trong context.

### `qwen_nodecompose` (10 câu sai/thiếu tiêu biểu)

**1. `q_035` (`attachment` | corr=0, faith=1 | Đúng nguồn)**
- **Câu hỏi:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf, Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội được hưởng quyền lợi chăm sóc sức khỏe nào?
- **Đáp án chuẩn:** Được hưởng chế độ bảo hiểm xã hội, y tế theo quy định của Nhà nước và gói chăm sóc sức khỏe HustCare với mức quyền lợi từ 300 triệu đồng/năm trở lên.
- **Bot trả lời:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf [3][4], Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội khi tham gia Đề án HUST-Talent sẽ được hưởng các gói ưu đãi khác tùy theo vị trí tuyển dụng, bao gồm: - Gói bảo hiểm sức khỏe và tai nạn cho gia đình và người thân [3].
- **Nhận xét judge:** Bot bỏ sót cả bảo hiểm xã hội, y tế và gói HustCare từ 300 triệu đồng/năm; ngữ cảnh chỉ nêu bảo hiểm gia đình là ưu đãi tùy vị trí, không khẳng định dành cho đối tượng này.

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
- **Bot trả lời:** Theo chương trình hội thảo [3], mỗi tham luận được bố trí trình bày trong khoảng thời gian cụ thể như sau: - Tham luận "Báo cáo: Xu hướng nghiên cứu và giảng dạy tiếng Hàn chuyên ngành" trình bày trong 15 phút (từ 8h45 - 9h15). - Tham luận "Mô hình giảng dạy tiếng Anh chuyên ngành tại Đại học Bách khoa Hà Nội" trình bày trong 1 giờ 45 phút (từ 9h4…
- **Nhận xét judge:** Bot không từ chối khi thiếu dữ liệu, tính sai 8h45–9h15 thành 15 phút và gán toàn bộ thời lượng phiên toàn thể cho một tham luận.

**7. `q_047` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong kế hoạch học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, khóa Computer And Mobile Forensics do đơn vị nào tổ chức và diễn ra từ ngày nào đến ngày nào?
- **Đáp án chuẩn:** Khóa học do National Forensic Sciences University tổ chức, từ 14/07/25 đến 25/07/25.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**8. `q_089` (`factoid` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật ở trình độ nào và trong thời gian nào?
- **Đáp án chuẩn:** Sinh viên được đào tạo miễn phí tiếng Nhật cơ sở, trình độ N5-N4, từ 9/2024 đến 6/2025.
- **Bot trả lời:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật ở trình độ Trung cấp N3, trong thời gian từ tháng 10/2024 đến tháng 6/2025. Thông tin này có thể rút ra từ các thông báo chương trình, cụ thể là từ thông báo ngày 6/9/2024: ◆Sinh viên tham khảo thêm: - Chương trình sẽ hỗ trợ các em si…
- **Nhận xét judge:** Bot nêu sai trình độ và thời điểm bắt đầu, đồng thời viện dẫn thông báo không có trong ngữ cảnh.

**9. `m_003` (`multi` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Theo kế hoạch Lễ tốt nghiệp đợt tháng 10/2022 của Đại học Bách khoa Hà Nội, các ngành thuộc Viện Điện cũ tổ chức lễ vào thời gian và địa điểm nào, và bốn chương trình đào tạo nào tham gia đợt đánh giá AUN-QA lần thứ 338?
- **Đáp án chuẩn:** Các ngành thuộc Viện Điện cũ, nay là Trường Điện – Điện tử, tổ chức lễ vào buổi sáng ngày 22/10/2022 tại Hội trường tầng 10 Thư viện. Bốn chương trình tham gia đánh giá AUN-QA lần thứ 338 là Thạc sỹ Kỹ thuật Cơ điện tử, Thạc sỹ Công nghệ Sinh học, Tiếng Anh Khoa học – Kỹ thuật và Chương trình tiên tiến Kỹ thuật Y sinh.
- **Bot trả lời:** Theo kế hoạch Lễ tốt nghiệp đợt tháng 10/2022 của Đại học Bách khoa Hà Nội, các ngành thuộc Viện Điện cũ tổ chức lễ vào buổi sáng Chủ nhật, ngày 23/10/2022 tại Hội trường C2 [1]. Bốn chương trình đào tạo tham gia đợt đánh giá AUN-QA lần thứ 338 là: - Thạc sỹ Kỹ thuật Cơ điện tử, Trường Cơ khí [3] - Thạc sỹ Công nghệ Sinh học, Trường Hóa và Khoa họ…
- **Nhận xét judge:** Bot nêu đúng bốn chương trình nhưng ghi sai ngày và địa điểm tổ chức lễ, trái với ngữ cảnh.

**10. `q_076` (`number` | corr=0, faith=2 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Theo thông tin công bố ngày 30/9/2026, dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích và tổng vốn đầu tư bao nhiêu?
- **Đáp án chuẩn:** Dự án rộng 70 ha, với tổng vốn đầu tư 14.000 tỷ đồng.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

### `qwen_verify` (10 câu sai/thiếu tiêu biểu)

**1. `q_035` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf, Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội được hưởng quyền lợi chăm sóc sức khỏe nào?
- **Đáp án chuẩn:** Được hưởng chế độ bảo hiểm xã hội, y tế theo quy định của Nhà nước và gói chăm sóc sức khỏe HustCare với mức quyền lợi từ 300 triệu đồng/năm trở lên.
- **Bot trả lời:** Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội khi tham gia Đề án HUST-Talent sẽ được hưởng các quyền lợi sau: - Trong 03 năm đầu tiên, được hưởng hệ số ưu đãi đặc biệt về tiền lương tháng [3]. - Đượchỗtrợchiphíđilại,ở,thủtụcpháplý,visa,thủtụcxuất/nhậpcảnhnếulàngườinước ngoài hoặc người Việt Nam định cư…
- **Nhận xét judge:** Câu trả lời không nêu bảo hiểm xã hội, y tế và gói HustCare từ 300 triệu đồng/năm, nhưng các thông tin đưa ra đều có trong ngữ cảnh.

**2. `q_014` (`factoid` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Bùi Huy Hoàng, sinh viên ngành Global ICT - IT-E7 của Đại học Bách khoa Hà Nội, cho biết việc học tiếng Anh ảnh hưởng thế nào đến tình cảm của mình với tiếng Việt?
- **Đáp án chuẩn:** Càng học tiếng Anh, Bùi Huy Hoàng càng yêu và trân trọng tiếng Việt hơn, đồng thời có ý thức giữ gìn sự trong sáng và vẻ đẹp của tiếng Việt.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**3. `m_007` (`multi` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Trong danh sách học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ ngày nào đến ngày nào, và Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo tại trường đại học nào ở Mỹ với loại học bổn…
- **Đáp án chuẩn:** Chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ 13/07/25 đến 08/07/27. Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo tại Đại học UNC Charlotte (Mỹ) với học bổng toàn phần.
- **Bot trả lời:** Chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ 13/07/25 đến 08/07/26 [1]. Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo (Artificial Intelligence) tại Đại học University of Florida (Mỹ) với học bổng toàn phần [4].
- **Nhận xét judge:** Bot nêu sai ngày kết thúc và nhầm UNC Charlotte thành University of Florida, trái với đáp án chuẩn và ngữ cảnh.

**4. `q_069` (`number` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Theo Dân trí, ngành nào có điểm chuẩn cao nhất tại Đại học Bách khoa Hà Nội năm 2024 và đạt bao nhiêu điểm?
- **Đáp án chuẩn:** Ngành khoa học máy tính, với 28,53 điểm.
- **Bot trả lời:** Theo thông tin từ bài viết trên Dân trí, ngành có điểm chuẩn cao nhất tại Đại học Bách khoa Hà Nội năm 2026 là Chương trình Khoa học dữ liệu và Trí tuệ nhân tạo (IT-E10) với điểm chuẩn là 29,54 điểm. Các thông tin khác trong bản nháp đều không chính xác.
- **Nhận xét judge:** Bot nhầm năm, ngành và điểm chuẩn; đồng thời gán thông tin năm 2026 cho Dân trí và nêu ngành không có căn cứ trong ngữ cảnh.

**5. `q_002` (`table` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong đợt tuyển dụng năm 2023 theo đề án “Tạo nguồn giảng viên Đại học Bách khoa Hà Nội giai đoạn 2023-2030”, Viện Toán ứng dụng và Tin học tuyển bao nhiêu người ở từng lĩnh vực?
- **Đáp án chuẩn:** Toán Cơ bản: 1 người; Toán ứng dụng: 1 người.
- **Bot trả lời:** Theo thông báo tuyển dụng của Viện Toán ứng dụng và Tin học trong đợt 3 năm 2023 [2][3], Viện này tuyển dụng như sau: - 02 Giảng viên tại bộ môn Toán cơ bản - 01 Giảng viên tại bộ môn Toán ứng dụng - 02 Giảng viên tại bộ môn Toán-Tin [3] Tổng cộng, Viện Toán ứng dụng và Tin học tuyển 5 người trong đợt 2023 này.
- **Nhận xét judge:** Bot nhầm đợt tuyển dụng và trả sai số người ngành Toán cơ bản, nhưng các số liệu nêu ra đều có căn cứ trong ngữ cảnh về đợt 3.

**6. `u_009` (`unanswerable` | corr=0, faith=0 | Không áp dụng)**
- **Câu hỏi:** Tại Hội thảo quốc tế “Nghiên cứu và Giảng dạy tiếng Hàn chuyên ngành Khoa học và Công nghệ trong kỷ nguyên số” ngày 10/04/2026, mỗi tham luận được bố trí trình bày trong bao nhiêu phút?
- **Đáp án chuẩn:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Bot trả lời:** Theo chương trình hội thảo [3], mỗi tham luận được bố trí trình bày trong khoảng thời gian như sau: - Tham luận đầu tiên: GS. Lee Haiyoung từ Đại học Ewha Womans University, Hàn Quốc, trình bày về "Xu hướng nghiên cứu và giảng dạy tiếng Hàn chuyên ngành" từ 8:45 - 9:15, tổng cộng 30 phút. - Tham luận thứ hai: ThS. Nguyễn Mỹ Bình, Giám đốc CTĐT FL1…
- **Nhận xét judge:** Bot bịa thời gian 9:45–10:30 và kết luận mỗi tham luận kéo dài 30–45 phút, dù ngữ cảnh không nêu thời lượng chung.

**7. `q_047` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong kế hoạch học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, khóa Computer And Mobile Forensics do đơn vị nào tổ chức và diễn ra từ ngày nào đến ngày nào?
- **Đáp án chuẩn:** Khóa học do National Forensic Sciences University tổ chức, từ 14/07/25 đến 25/07/25.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**8. `q_089` (`factoid` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật ở trình độ nào và trong thời gian nào?
- **Đáp án chuẩn:** Sinh viên được đào tạo miễn phí tiếng Nhật cơ sở, trình độ N5-N4, từ 9/2024 đến 6/2025.
- **Bot trả lời:** Sinh viên được tuyển chọn vào chương trình hợp tác đào tạo HUST - NATV 2024-2025 được đào tạo miễn phí tiếng Nhật tới trình độ Trung cấp N3, trong thời gian từ tháng 10/2024 đến tháng 6/2026. [3] III. Quyền lợi của sinh viên được tham gia Chương trình: • Được đào tạo miễn phí tiếng Nhật tới trình độ Trung cấp N3 (10/2024-6/2026)
- **Nhận xét judge:** Bot gán nhầm trình độ N3 và thời gian 10/2024–6/2026 của chương trình 2024–2026 cho chương trình 2024–2025, vốn đào tạo N5–N4 từ 9/2024 đến 6/2025.

**9. `m_002` (`multi` | corr=1, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Buổi gặp mặt, định hướng và tập huấn vòng 1 cuộc thi “Khởi nghiệp sáng tạo Việt Đức 2016” diễn ra khi nào, ở đâu và tại ngày hội gia đình “BK STEAM day 2025”, con em cán bộ, viên chức được tham gia những hoạt động gì?
- **Đáp án chuẩn:** Buổi gặp mặt diễn ra lúc 18h00, thứ sáu, ngày 28/10/2016 tại Phòng 206-D7, Trường ĐHBK Hà Nội. Tại “BK STEAM day 2025”, con em cán bộ, viên chức được khám phá khoa học và nhận lời biểu dương cho thành tích học tập xuất sắc.
- **Bot trả lời:** Buổi gặp mặt, định hướng và tập huấn vòng 1 cuộc thi “Khởi nghiệp sáng tạo Việt Đức 2016” diễn ra vào 18h00, thứ sáu, ngày 28/10/2016 tại Phòng 206-D7, Trường ĐHBK Hà Nội [1]. Tại ngày hội gia đình “BK STEAM day 2025”, con em cán bộ, viên chức được tham gia các hoạt động khám phá khoa học [4].
- **Nhận xét judge:** Bot thiếu ý biểu dương thành tích học tập và gán hoạt động năm 2025 cho nguồn [4] không đề cập đến ngày hội.

**10. `q_076` (`number` | corr=0, faith=2 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Theo thông tin công bố ngày 30/9/2026, dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích và tổng vốn đầu tư bao nhiêu?
- **Đáp án chuẩn:** Dự án rộng 70 ha, với tổng vốn đầu tư 14.000 tỷ đồng.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

### `retr_bm25`

Chế độ retrieval-only: xem Hit@k/MRR.

### `retr_hybrid`

Chế độ retrieval-only: xem Hit@k/MRR.

### `retr_hybrid_norerank`

Chế độ retrieval-only: xem Hit@k/MRR.

### `retr_vector`

Chế độ retrieval-only: xem Hit@k/MRR.
