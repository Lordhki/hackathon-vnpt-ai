# Benchmark BidTwin với SQLite · 26/12/2026

Bản sao [lô mô phỏng 2cca1de](audit.md) trên Linux, Python 3.12, PuLP 3.3.0 và CBC đi kèm. Chạy theo [hướng dẫn demo](demo.md). 500 gói trong lô, 42 mở và 42 ứng viên. Mặc định chỉ xác minh được 42/168 lá bắt buộc, đều là NL01. Cả 42 cần rà, không gọi CBC. Bật giả định bổ sung 114 quan sát, giữ 12 HD01 chờ xác nhận, còn 30 biến chọn. Gói khác ngành vẫn có thể được chọn khi tối đa giá trị.

## Kết quả

Đơn vị mục tiêu là VND, điểm thang 100 cộng dồn hoặc số gói. G/M là Greedy và MILP trên cùng đầu vào. Cột giờ và vốn là mức sử dụng MILP. Thời gian đo một lượt recommend gồm đánh giá và giải, bỏ qua SQLite và HTTP. Gap của Greedy bằng (tối ưu − Greedy) / max(1, tối ưu). CBC báo optimal ở mọi dòng chạy MILP, gap tham chiếu của MILP là 0. Chỉ ba dòng cuối có kiểm chứng tối ưu độc lập bằng vét cạn. Dấu — chỉ chưa chạy.

| Kịch bản | Ứng viên/đủ | Mục tiêu G | Mục tiêu M | Gap G | Chọn G/M | Giờ M | Vốn M (VND) | ms G/M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mặc định | 42/0 | 0 | — | — | 0/— | — | — | 0.5/— |
| Giá trị | 42/30 | 289.983.586.000 | 290.128.908.840 | 0.0501% | 3/6 | 195 | 1.999.729.267 | 0.83/522.15 |
| Điểm 60/40 | 42/30 | 220 | 220 | 0.0000% | 6/4 | 122 | 491.671.737 | 1.61/45.57 |
| Số gói | 42/30 | 7 | 9 | 22.2222% | 7/9 | 194 | 1.563.518.057 | 1.24/58.08 |
| Điểm 0/100 | 42/30 | 100 | 100 | 0.0000% | 7/1 | 32 | 352.962.120 | 1.93/49.62 |
| Vốn 1 tỷ | 42/30 | 4.967.542.100 | 4.999.854.080 | 0.6463% | 2/4 | 104 | 999.970.816 | 1.44/560.7 |
| Vốn 0 | 42/30 | 0 | 0 | 0.0000% | 0/0 | 0 | 0 | 0.68/7.19 |
| 150 giờ | 42/30 | 12.432.168.500 | 12.576.672.396 | 1.1490% | 3/4 | 102 | 1.999.565.479 | 1.07/145.86 |
| 0 giờ | 42/30 | 0 | 0 | 0.0000% | 0/0 | 0 | 0 | 2.29/8.17 |
| Dồn 280 giờ vào ngày cuối | 42/30 | 0 | 0 | 0.0000% | 0/0 | 0 | 0 | 1.61/9.38 |
| Điểm CNTT và Đà Nẵng | 42/30 | 200 | 200 | 0.0000% | 7/3 | 66 | 1.545.184.237 | 1.14/52.34 |
| HD01 hết hạn | 42/0 | 0 | — | — | 0/— | — | — | 1.01/— |
| Y tế · giá trị | 7/5 | 693.548.092 | 693.548.092 | 0.0000% | 3/3 | 90 | 138.709.617 | 0.38/6.96 |
| Y tế · điểm | 7/5 | 180 | 180 | 0.0000% | 3/3 | 90 | 138.709.617 | 0.3/24.56 |
| Y tế · số gói | 7/5 | 3 | 3 | 0.0000% | 3/3 | 90 | 138.709.617 | 0.29/26.83 |

Ngoài mặc định, mọi kịch bản bật giả định. Thay từng biến trên hồ sơ DOI-YT với vốn 2 tỷ, 280 giờ, lịch chia đều và mục tiêu giá trị trừ khi ghi khác. Ca CNTT đổi cả ngành lẫn địa bàn của hồ sơ trong bộ nhớ. Nhóm Y tế lọc 7 ứng viên cùng ngành, 5 đủ điều kiện. Vét cạn đạt 693.548.092 đồng, 180 điểm và 3 gói, lần lượt 0,46 / 0,34 / 0,44 ms.

- Không phát hiện vi phạm ở các phương án. Kiểm lại bằng cách tiêu giờ theo thứ tự hạn sớm nhất, kiểm vốn, định danh và trạng thái bắt buộc. Mỗi phương pháp chạy hai lần cho cùng tập mã ở từng kịch bản. Chưa đo trên máy khác hoặc khi CBC dừng giữa chừng trong thực tế.
- Đủ dữ liệu mềm và lý do cho 42/42 ứng viên, 7/7 khi giới hạn Y tế. Đây là độ phủ trường và lý do, chưa đo độ đúng bằng nhãn chuyên gia. Khi tối đa điểm, Greedy có thể thêm gói 0 điểm, MILP ưu tiên ít giờ khi hòa.
- Mục tiêu giá trị tăng 145.322.840 đồng so với Greedy. DEMO2-0002 chiếm 286.130.262.500 đồng ngân sách, khiến kết quả nhạy với khả năng hoàn thành gói này. Đổi sang 150 giờ làm thay đổi cả giờ tích lũy trước từng hạn. Không suy rộng mức tăng sang dữ liệu khác.
- 49/49 unittest, 5/5 ca A–D, benchmark prototype đến 100 gói, build/typecheck và 20/20 Playwright đạt. Kiểm thêm Chromium trên bản sao repo với giá trị, đổi trọng số và lịch. Unittest mô phỏng mất solver, giới hạn thời gian cực nhỏ, xung đột và hồ sơ thay đổi. Chưa chạy phần trích PDF của backend/benchmark.py do thiếu tệp nguồn như data/lang-son.pdf. Không sửa đáp án hoặc benchmark đã lưu.
