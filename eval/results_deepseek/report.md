# Báo cáo đánh giá Chatbot RAG tin tức HUST

Thời điểm tổng hợp: `2026-12-27T06:29:09+00:00`

## 1. Bảng so sánh tổng quan các lần chạy

| Lần chạy (`tag`) | LLM | Chế độ | N | Hợp lệ/Lỗi | Đã chấm | Accuracy (`corr=2`) | Correctness (`0-1`) | Faithfulness (`0-1`) | Hit@5 | MRR | Token F1 | Num Recall | Refusal F1 | False Refusal | Thời gian TB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `deepseek_free` | api:deepseek-v4.1-flash-1214-free | hybrid | 130 | 130/0 | 130 | 86.2% | 86.5% | 94.2% | 96.4% | 0.897 | 0.513 | 83.0% | 75.5% | 11.8% | 6.84s |

## 2. Kết quả chi tiết theo loại câu hỏi (`qtype`)

### `deepseek_free`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | 75.0% | 75.0% | 100.0% | 85.0% | 100.0% | 0.917 | 100.0% | 0.522 | 93.1% |
| `factoid` | 34 | 97.1% | 97.1% | 88.2% | 94.1% | 100.0% | 0.958 | 100.0% | 0.563 | 94.4% |
| `multi` | 10 | 40.0% | 45.0% | 90.0% | 80.0% | 100.0% | 0.867 | 75.0% | 0.674 | 94.4% |
| `number` | 25 | 92.0% | 92.0% | 94.0% | 80.0% | 92.0% | 0.843 | 92.0% | 0.391 | 90.3% |
| `table` | 21 | 81.0% | 81.0% | 95.2% | 81.0% | 90.5% | 0.857 | 90.5% | 0.493 | 97.2% |
| `unanswerable` | 20 | 100.0% | 100.0% | 100.0% | — | — | — | — | — | — |

- Thống kê từ chối: TP=20 (từ chối đúng), FP=13 (từ chối nhầm), FN=0 (bịa câu trả lời), TN=97 (trả lời bình thường).

## 3. Phân tích lỗi tiêu biểu

### `deepseek_free` (10 câu sai/thiếu tiêu biểu)

**1. `q_005` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong đợt tuyển dụng đợt 1 năm 2025 của Đại học Bách khoa Hà Nội, Ban Xúc tiến Đầu tư và Phát triển Hạ tầng yêu cầu trình độ và chứng chỉ gì đối với chuyên viên Thư ký và Phát triển dự án?
- **Đáp án chuẩn:** Ứng viên cần có trình độ đại học trở lên loại Giỏi chuyên ngành Quản lý dự án và Chứng chỉ nghiệp vụ đo bóc khối lượng và lập dự toán.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**2. `q_014` (`factoid` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Bùi Huy Hoàng, sinh viên ngành Global ICT - IT-E7 của Đại học Bách khoa Hà Nội, cho biết việc học tiếng Anh ảnh hưởng thế nào đến tình cảm của mình với tiếng Việt?
- **Đáp án chuẩn:** Càng học tiếng Anh, Bùi Huy Hoàng càng yêu và trân trọng tiếng Việt hơn, đồng thời có ý thức giữ gìn sự trong sáng và vẻ đẹp của tiếng Việt.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**3. `m_001` (`multi` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong lễ trao Huy hiệu 30 năm tuổi Đảng tại Đại học Bách khoa Hà Nội, đồng chí Nguyễn Thị Hoàng Oanh được ghi nhận như thế nào khi gặp khó khăn về sức khỏe, và trong chuỗi seminar khoa học của 02 giáo sư NUS tại HUST, mục tiêu của Dự án DELTA do GS. Dean Ho trình bày là gì?
- **Đáp án chuẩn:** Dù có thời điểm gặp khó khăn về sức khỏe, Nguyễn Thị Hoàng Oanh vẫn hoàn thành khối lượng công việc lớn kịp thời, nghiêm túc và có trách nhiệm. Dự án DELTA hướng tới tạo ra bản sao kỹ thuật số để cá nhân hóa việc tối ưu hóa sức khỏe con người, từ quá trình trao đổi chất đến giấc ngủ và hiệu suất.
- **Bot trả lời:** Theo [3], đồng chí Nguyễn Thị Hoàng Oanh dù có thời điểm gặp khó khăn về sức khỏe vẫn đảm bảo hoàn thành khối lượng công việc lớn một cách kịp thời và nghiêm túc, thể hiện rõ trách nhiệm trước đơn vị. Về mục tiêu của Dự án DELTA do GS. Dean Ho trình bày trong chuỗi seminar của 02 giáo sư NUS tại HUST: Không tìm thấy thông tin này trong các bài viế…
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**4. `q_076` (`number` | corr=0, faith=1 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Theo thông tin công bố ngày 30/9/2026, dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích và tổng vốn đầu tư bao nhiêu?
- **Đáp án chuẩn:** Dự án rộng 70 ha, với tổng vốn đầu tư 14.000 tỷ đồng.
- **Bot trả lời:** Không có bài viết nào trong các đoạn tài liệu được cung cấp có ngày đăng 30/9/2026 đề cập dự án Cơ sở 2 tại Hưng Yên. Thông tin gần nhất về dự án này nằm trong bài đăng ngày 13/7/2026: dự án Phân hiệu tại Hưng Yên có quy mô 68,21 ha, đã được Bộ GD&ĐT phê duyệt chủ trương đầu tư với tổng mức kinh phí dự kiến 1.205 tỷ đồng [3].
- **Nhận xét judge:** Bot nêu hai con số khác đáp án chuẩn; các số liệu có trong ngữ cảnh nhưng nhận định đó là thông tin gần nhất chưa rõ căn cứ.

**5. `q_002` (`table` | corr=0, faith=2 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Trong đợt tuyển dụng năm 2023 theo đề án “Tạo nguồn giảng viên Đại học Bách khoa Hà Nội giai đoạn 2023-2030”, Viện Toán ứng dụng và Tin học tuyển bao nhiêu người ở từng lĩnh vực?
- **Đáp án chuẩn:** Toán Cơ bản: 1 người; Toán ứng dụng: 1 người.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**6. `q_035` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf, Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội được hưởng quyền lợi chăm sóc sức khỏe nào?
- **Đáp án chuẩn:** Được hưởng chế độ bảo hiểm xã hội, y tế theo quy định của Nhà nước và gói chăm sóc sức khỏe HustCare với mức quyền lợi từ 300 triệu đồng/năm trở lên.
- **Bot trả lời:** Theo tệp đính kèm, Đề án HUST-Talent có nhóm vị trí "Giảng viên, trưởng phòng thí nghiệm nghiên cứu, trưởng nhóm nghiên cứu" làm việc dài hạn theo hợp đồng [2]. Chính sách đãi ngộ chung của Đề án nêu: "Được hưởng các gói ưu đãi khác tùy theo vị trí tuyển dụng (gói bảo hiểm sức khỏe và tai nạn cho gia đình và người thân, gói tri ân hàng năm….)" [2]…
- **Nhận xét judge:** Bot không nêu bảo hiểm theo quy định và gói HustCare từ 300 triệu đồng/năm, nhưng nội dung trả lời có căn cứ trong ngữ cảnh.

**7. `m_002` (`multi` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Buổi gặp mặt, định hướng và tập huấn vòng 1 cuộc thi “Khởi nghiệp sáng tạo Việt Đức 2016” diễn ra khi nào, ở đâu và tại ngày hội gia đình “BK STEAM day 2025”, con em cán bộ, viên chức được tham gia những hoạt động gì?
- **Đáp án chuẩn:** Buổi gặp mặt diễn ra lúc 18h00, thứ sáu, ngày 28/10/2016 tại Phòng 206-D7, Trường ĐHBK Hà Nội. Tại “BK STEAM day 2025”, con em cán bộ, viên chức được khám phá khoa học và nhận lời biểu dương cho thành tích học tập xuất sắc.
- **Bot trả lời:** Buổi gặp mặt, định hướng và tập huấn vòng 1 cuộc thi “Khởi nghiệp sáng tạo Việt Đức 2016” diễn ra lúc 18h00, thứ sáu, ngày 28/10/2016 tại Phòng 206-D7, Trường ĐHBK Hà Nội [1]. Về ngày hội gia đình “BK STEAM day 2025”: Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**8. `q_095` (`number` | corr=0, faith=2 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Kỳ thi Đánh giá tư duy (TSA) được đề cập trong báo cáo tổng kết năm học 2024–2025 của Đại học Bách khoa Hà Nội được tổ chức tại bao nhiêu điểm thi trên toàn quốc?
- **Đáp án chuẩn:** 31 điểm thi.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**9. `q_053` (`table` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong thông báo về nhu cầu bổ nhiệm chức danh Giáo sư, Phó giáo sư của Đại học Bách khoa Hà Nội đăng ngày 09/11/2016, ngành Hoá học có nhu cầu bổ nhiệm bao nhiêu Giáo sư và Phó Giáo sư?
- **Đáp án chuẩn:** Ngành Hoá học có nhu cầu bổ nhiệm 02 Giáo sư và 04 Phó Giáo sư.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**10. `q_047` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong kế hoạch học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, khóa Computer And Mobile Forensics do đơn vị nào tổ chức và diễn ra từ ngày nào đến ngày nào?
- **Đáp án chuẩn:** Khóa học do National Forensic Sciences University tổ chức, từ 14/07/25 đến 25/07/25.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.
