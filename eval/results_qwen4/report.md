# Báo cáo đánh giá Chatbot RAG tin tức HUST

Thời điểm tổng hợp: `2026-12-28T07:50:44+00:00`

## 1. Bảng so sánh tổng quan các lần chạy

| Lần chạy (`tag`) | LLM | Chế độ | N | Hợp lệ/Lỗi | Đã chấm | Accuracy (`corr=2`) | Correctness (`0-1`) | Faithfulness (`0-1`) | Hit@5 | MRR | Token F1 | Num Recall | Refusal F1 | False Refusal | Thời gian TB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `qwen4_default` | ollama:qwen4 | hybrid | 130 | 130/0 | 130 | 85.4% | 86.9% | 90.4% | 97.3% | 0.905 | 0.444 | 87.4% | 80.9% | 7.3% | 4.51s |

## 2. Kết quả chi tiết theo loại câu hỏi (`qtype`)

### `qwen4_default`

| Loại câu hỏi | N | Accuracy (`corr=2`) | Correctness | Faithfulness | Hit@1 | Hit@5 | MRR | Recall@5 | Token F1 | Cite Prec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `attachment` | 20 | 75.0% | 77.5% | 92.5% | 85.0% | 100.0% | 0.917 | 100.0% | 0.448 | 97.1% |
| `factoid` | 34 | 94.1% | 94.1% | 86.8% | 94.1% | 100.0% | 0.966 | 100.0% | 0.444 | 94.9% |
| `multi` | 10 | 70.0% | 70.0% | 90.0% | 90.0% | 100.0% | 0.950 | 90.0% | 0.665 | 93.3% |
| `number` | 25 | 84.0% | 88.0% | 88.0% | 80.0% | 92.0% | 0.841 | 92.0% | 0.343 | 86.8% |
| `table` | 21 | 81.0% | 83.3% | 90.5% | 76.2% | 95.2% | 0.849 | 95.2% | 0.456 | 92.9% |
| `unanswerable` | 20 | 95.0% | 95.0% | 97.5% | — | — | — | — | — | — |

- Thống kê từ chối: TP=19 (từ chối đúng), FP=8 (từ chối nhầm), FN=1 (bịa câu trả lời), TN=102 (trả lời bình thường).

## 3. Phân tích lỗi tiêu biểu

### `qwen4_default` (10 câu sai/thiếu tiêu biểu)

**1. `q_035` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Theo tệp 20250925_thong-tin-truyen-thong-v3.0.pdf, Trưởng phòng thí nghiệm nghiên cứu hoặc Trưởng nhóm nghiên cứu tại Đại học Bách khoa Hà Nội được hưởng quyền lợi chăm sóc sức khỏe nào?
- **Đáp án chuẩn:** Được hưởng chế độ bảo hiểm xã hội, y tế theo quy định của Nhà nước và gói chăm sóc sức khỏe HustCare với mức quyền lợi từ 300 triệu đồng/năm trở lên.
- **Bot trả lời:** Theo tệp **20250925_thong-tin-truyen-thong-v3.0.pdf**, trong mục **Chính sách đãi ngộ chung** của Đề án HUST-Talent, vị trí **Giảng viên, Trưởng phòng thí nghiệm nghiên cứu, Trưởng nhóm nghiên cứu** được hưởng các quyền lợi liên quan đến chăm sóc sức khỏe như sau: - **Được hưởng các gói ưu đãi khác tùy theo vị trí tuyển dụng**, trong đó có **gói b…
- **Nhận xét judge:** Câu trả lời có căn cứ trong ngữ cảnh nhưng không nêu bảo hiểm xã hội, y tế và gói HustCare từ 300 triệu đồng/năm theo đáp án chuẩn.

**2. `q_014` (`factoid` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Bùi Huy Hoàng, sinh viên ngành Global ICT - IT-E7 của Đại học Bách khoa Hà Nội, cho biết việc học tiếng Anh ảnh hưởng thế nào đến tình cảm của mình với tiếng Việt?
- **Đáp án chuẩn:** Càng học tiếng Anh, Bùi Huy Hoàng càng yêu và trân trọng tiếng Việt hơn, đồng thời có ý thức giữ gìn sự trong sáng và vẻ đẹp của tiếng Việt.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**3. `m_006` (`multi` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Học bổng Erasmus Mundus chuyên ngành Điều khiển hệ thống năng lượng tái tạo mà Nguyễn Đăng Duy giành được có bao nhiêu chỉ tiêu trên tổng số hồ sơ toàn cầu, và ai đã chúc mừng Nguyễn Thu Giang nhận bằng tốt nghiệp xuất sắc vào thời gian nào?
- **Đáp án chuẩn:** Học bổng có 20 chỉ tiêu trên 2.598 hồ sơ toàn cầu, với tỷ lệ trúng tuyển 0,77%. GS. Lê Anh Tuấn - Giám đốc Đại học Bách khoa Hà Nội - đã chúc mừng Nguyễn Thu Giang nhận bằng tốt nghiệp xuất sắc vào tháng 9/2026.
- **Bot trả lời:** **Về học bổng Erasmus Mundus của Nguyễn Đăng Duy:** Học bổng Erasmus Mundus chuyên ngành Điều khiển hệ thống năng lượng tái tạo có **20 chỉ tiêu** trên tổng số **2.598 hồ sơ** toàn cầu, tương đương tỷ lệ trúng tuyển 0,77% [1][2]. **Về việc chúc mừng Nguyễn Thu Giang nhận bằng tốt nghiệp xuất sắc:** Không tìm thấy thông tin này trong các bài viết đ…
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**4. `q_076` (`number` | corr=0, faith=0 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Theo thông tin công bố ngày 30/9/2026, dự án Cơ sở 2 của Đại học Bách khoa Hà Nội tại Hưng Yên có diện tích và tổng vốn đầu tư bao nhiêu?
- **Đáp án chuẩn:** Dự án rộng 70 ha, với tổng vốn đầu tư 14.000 tỷ đồng.
- **Bot trả lời:** Trước tiên, cần lưu ý rằng không có bài viết nào được đăng đúng ngày 30/9/2026 trong các tài liệu cung cấp. Tuy nhiên, dựa trên bài viết ngày 13/7/2026 [4], dự án Phân hiệu tại Hưng Yên có **quy mô 68,21 ha** với **tổng mức kinh phí dự kiến 1.205 tỷ đồng**. Ngoài ra, bài viết ngày 2/11/2026 [1] ghi nhận diện tích "hơn 68" hecta, đặt tại hai xã Ngh…
- **Nhận xét judge:** Bot nêu sai cả diện tích và vốn đầu tư so với đáp án chuẩn, đồng thời viện dẫn tài liệu [4] không có trong context.

**5. `q_053` (`table` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong thông báo về nhu cầu bổ nhiệm chức danh Giáo sư, Phó giáo sư của Đại học Bách khoa Hà Nội đăng ngày 09/11/2016, ngành Hoá học có nhu cầu bổ nhiệm bao nhiêu Giáo sư và Phó Giáo sư?
- **Đáp án chuẩn:** Ngành Hoá học có nhu cầu bổ nhiệm 02 Giáo sư và 04 Phó Giáo sư.
- **Bot trả lời:** Trong thông báo đăng ngày 09/11/2016 [2], tài liệu chỉ đề cập chung rằng Đại học Bách khoa Hà Nội có nhu cầu bổ nhiệm các chức danh Giáo sư, Phó giáo sư thuộc các ngành, nhưng **không cung cấp bảng chi tiết số lượng cụ thể cho từng ngành**, trong đó có ngành Hoá học. Do đó, không thể xác định được ngành Hoá học cần bao nhiêu Giáo sư và Phó Giáo sư…
- **Nhận xét judge:** Bot không đưa ra đáp án chuẩn 02 Giáo sư và 04 Phó Giáo sư, nhưng từ chối có căn cứ vì ngữ cảnh không có bảng năm 2016.

**6. `u_009` (`unanswerable` | corr=0, faith=1 | Không áp dụng)**
- **Câu hỏi:** Tại Hội thảo quốc tế “Nghiên cứu và Giảng dạy tiếng Hàn chuyên ngành Khoa học và Công nghệ trong kỷ nguyên số” ngày 10/04/2026, mỗi tham luận được bố trí trình bày trong bao nhiêu phút?
- **Đáp án chuẩn:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Bot trả lời:** Dựa trên chương trình Hội thảo [3], thời lượng trình bày của từng tham luận không hoàn toàn giống nhau mà phụ thuộc vào từng phiên: - **Phiên 1 (8:45 – 9:30):** GS. Lee Haiyoung (Ewha Womens University, Hàn Quốc) trình bày báo cáo đề dẫn về "Xu hướng nghiên cứu và giảng dạy tiếng Hàn chuyên ngành" trong **30 phút** (8:45 – 9:15), sau đó thảo luận …
- **Nhận xét judge:** Bot nêu 30 phút thay vì khẳng định không đủ thông tin về thời lượng mỗi tham luận, đồng thời suy diễn rằng thời lượng giữa các phiên khác nhau.

**7. `q_047` (`attachment` | corr=0, faith=2 | Đúng nguồn)**
- **Câu hỏi:** Trong kế hoạch học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, khóa Computer And Mobile Forensics do đơn vị nào tổ chức và diễn ra từ ngày nào đến ngày nào?
- **Đáp án chuẩn:** Khóa học do National Forensic Sciences University tổ chức, từ 14/07/25 đến 25/07/25.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.

**8. `q_050` (`factoid` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Theo GS. Lê Anh Tuấn, các quy chế và chính sách của Đại học Bách khoa Hà Nội nhằm phục vụ mục tiêu gì?
- **Đáp án chuẩn:** Các quy chế, chính sách nhằm phục vụ người học tốt nhất, đồng thời tạo môi trường làm việc công bằng, văn minh, mang lại niềm vui và kích thích tinh thần sáng tạo cho cán bộ, giảng viên.
- **Bot trả lời:** Theo GS. Lê Anh Tuấn, mọi quy chế, chính sách được ban hành cuối cùng đều nhằm **phục vụ người học tốt nhất**, đồng thời **tạo dựng môi trường làm việc công bằng, văn minh, mang lại niềm vui và kích thích tinh thần sáng tạo cho đội ngũ cán bộ, giảng viên** [2]. Ông nhấn mạnh triết lý quản trị cốt lõi: "Lấy người học làm trung tâm, lấy cán bộ viên …
- **Nhận xét judge:** Bot nêu đúng mục tiêu chính nhưng gán thêm một phát ngôn không có căn cứ trong ngữ cảnh và dẫn nguồn [4] không tồn tại.

**9. `m_007` (`multi` | corr=0, faith=0 | Đúng nguồn)**
- **Câu hỏi:** Trong danh sách học bổng toàn phần Ấn Độ ngắn hạn ITEC 2025-26, chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ ngày nào đến ngày nào, và Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo tại trường đại học nào ở Mỹ với loại học bổn…
- **Đáp án chuẩn:** Chương trình M Tech In Irrigation Water Management tại Indian Institute Of Technology -Roorkee diễn ra từ 13/07/25 đến 08/07/27. Nguyễn Đức Duy được tuyển thẳng PhD ngành Trí tuệ nhân tạo tại Đại học UNC Charlotte (Mỹ) với học bổng toàn phần.
- **Bot trả lời:** Dựa trên các tài liệu cung cấp: **Về chương trình M Tech In Irrigation Water Management:** Theo bảng học bổng ITEC 2025-26, chương trình **M Tech In Irrigation Water Management** tại Indian Institute Of Technology - Roorkee (Department Of Water Resources Development And Management) bắt đầu từ ngày **13/07/25** và kết thúc ngày **08/07/27** [1]. **…
- **Nhận xét judge:** Bot nêu đúng thời gian và học bổng tại UNC Charlotte nhưng bịa việc Duy nhận học bổng toàn phần và chọn University of Florida, trong khi ngữ cảnh cho biết anh vẫn đang chờ kết quả học bổng tại một trường ở Florida.

**10. `q_095` (`number` | corr=0, faith=2 | Lệch nguồn (Hit@5=0))**
- **Câu hỏi:** Kỳ thi Đánh giá tư duy (TSA) được đề cập trong báo cáo tổng kết năm học 2024–2025 của Đại học Bách khoa Hà Nội được tổ chức tại bao nhiêu điểm thi trên toàn quốc?
- **Đáp án chuẩn:** 31 điểm thi.
- **Bot trả lời:** Không tìm thấy thông tin này trong các bài viết đã thu thập.
- **Nhận xét judge:** Bot từ chối trả lời câu hỏi có thông tin trong dữ liệu.
