# Đối chiếu BidTwin · 25/12/2026

Chạy [hướng dẫn](README.md) trên Linux x86-64, Python 3.12.3, PuLP 3.3.0 và CBC. Một lượt mỗi bộ sau khi chạy A–D, thời gian tường bằng perf_counter gồm chấm điểm, giải, giải thích, không gồm sinh bộ và kiểm độc lập. Đây là mẫu đo để kiểm lại, chưa đủ để ước lượng độ trễ vận hành. Mỗi lần recommend cho MILP có ngân sách mềm 5 giây.

## Hồi quy

Đọc trực tiếp phần portfolio của data/benchmark.json, so với engine.choose và chạy lại cả ba thuật toán mới. Đặt tất cả giờ khả dụng trước hạn đầu tiên. Cả 5 ca khớp id, giờ, vốn và giá trị, không vi phạm. Đơn vị tiền triệu VND.

| Ca | Greedy | Vét cạn và MILP | Giá trị tối ưu | Giờ | Vốn |
|---|---|---|---:|---:|---:|
| DT-01 | BD | ACD | 12900 | 340 | 2100 |
| DT-02 | BC | BC | 9900 | 260 | 1600 |
| DT-03 | AB | AB | 11000 | 280 | 1900 |
| DT-04 | AD | AD | 9800 | 260 | 1700 |
| DT-05 | ∅ | ∅ | 0 | 0 | 0 |

DT-01 Greedy đạt 12400, thiếu 3,88% so với tối ưu. Lợi thế này đã có ở vét cạn cũ. DT-04 loại B. Không chạy khối trích PDF của benchmark.py vì thiếu PDF cục bộ. Giữ nguyên đáp án. 14 test backend cũ và 11 test mới đạt. Build frontend và 13 Playwright đạt trên bản sao tạm.

## Cùng dữ liệu, cùng giới hạn

Với lịch gộp, cả engine.choose và ba thuật toán thử nghiệm cùng đạt 844 ở 4 gói và 2950 ở 10 gói. engine.choose trả cả hai cách trong 0,062 và 2,307 ms tương ứng. MILP cần 19,289 và 30,353 ms. Không gọi engine.choose cho tập lớn vì hàm luôn vét cạn.

Khi trải lại cùng tổng giờ đều trong 5 ngày, các phương pháp trong bảng đều tuân theo cùng hạn. Mỗi ô thuật toán ghi giá trị cơ hội và thời gian ms. Gap = (tối ưu − Greedy) / tối ưu.

| Gói | Greedy | Vét cạn | MILP | Gap Greedy | Giờ MILP | Vốn MILP |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 844 / 0,105 | 844 / 0,135 | 844 / 20,820 | 0% | 8/40 | 107/140 |
| 10 | 2386 / 0,174 | 2386 / 4,355 | 2386 / 77,048 | 0% | 81/100 | 349/350 |
| 20 | 6405 / 0,613 | — | 6405 / 58,835 | 0% | 160/200 | 678/700 |
| 50 | 19423 / 2,042 | — | 20560 / 148,725 | 5,53% | 435/500 | 1745/1750 |
| 100 | 36863 / 1,552 | — | 38504 / 162,663 | 4,26% | 986/1000 | 3499/3500 |

- Kiểm độc lập bằng cách cấp từng giờ theo hạn tăng dần, đối chiếu mã, clearance và vốn. Không phát hiện vi phạm trên các nghiệm theo đúng mô hình của chúng. Với 4 và 10 gói, duyệt riêng 16 và 1024 chuỗi bit cho cùng nghiệm tối ưu. Với 20–100 gói, CBC báo tối ưu qua các bước phá hòa, gap MILP bằng 0 theo solver. Kiểm độc lập ở các cỡ lớn chỉ xác nhận khả thi. Đảo thứ tự 100 gói giữ nguyên tập id.
- Danh mục gộp 10 gói dùng 93/100 giờ và 227/350 vốn nhưng T000, T007, T008 trễ khi cấp giờ theo lịch ngày. Giá trị khả thi giảm 564 khi thêm hạn. Đây là thay đổi miền khả thi. Trong ví dụ nhỏ hơn, T000 và T001 cùng cần 8 giờ trước khi hết ngày đầu, trong khi chỉ có 8 giờ ngày đầu và 8 giờ ngày sau.
- Mọi gói trong các lượt thử mới đều có mã lý do. Kiểm tra này đo độ phủ giải thích, chưa đo chuyên viên hiểu hay đồng ý. Xem ids, violations, gap và explained trong JSON. Không suy rộng từ một seed cho mỗi cỡ.

## Độ nhạy theo tổng điểm

Mã rút gọn 0 là T000. D1 và D2 là ngày 04 và 05/01/2027. V là vốn, H là tổng giờ. J là tỷ lệ giao/hợp tập chọn với gốc. Mỗi hàng thay một yếu tố so với gốc.

| Thay đổi | Chọn | Điểm | Δ | Giờ | Vốn | Chạm giới hạn | J |
|---|---|---:|---:|---:|---:|---|---:|
| Gốc | 0,2 | 14750 | 0 | 16/16 | 100/100 | V,H,D1,D2 | 1 |
| Vốn 75 | 0 | 8250 | −6500 | 8/16 | 50/75 | D1 | 0,5 |
| D1 còn 7 giờ | 2 | 6500 | −8250 | 8/15 | 50/100 | — | 0,5 |
| fit/risk từ 3/1 sang 1/3 | 2,3 | 16000 | +1250 | 16/16 | 100/100 | V,H,D2 | 0,33 |
| 0 không đạt | 1,2 | 13750 | −1000 | 16/16 | 100/100 | V,H,D1,D2 | 0,33 |
| 1 dời sang D2 | 0,1 | 15500 | +750 | 16/16 | 100/100 | V,H,D1,D2 | 0,33 |

Khi đổi trọng số, Δ thô so hai hàm điểm khác nhau. Chấm lại tập 0,2 theo trọng số mới được 12250. Chuyển sang 2,3 tăng 3750 trên cùng hàm. J = 1/3 cho thấy quyết định nhạy với ưu tiên giả lập. Không kết luận về ổn định trên mọi trọng số.

Ca incomplete có 3 gói chờ rà (thiếu, tham chiếu chưa giải quyết, xung đột), 1 gói đạt điều kiện nhưng thiếu risk nên phủ 75%. Không chọn gói nào theo chính sách phủ đủ. Hạ ngưỡng còn 75% cho phép chọn gói cuối. Điểm thiếu vẫn là null.

## Giới hạn và bước tiếp

1. Xác nhận với đội dự thầu đơn vị vốn, cách giữ vốn, giờ hữu dụng trước mốc đóng, giới hạn song song và nguồn ước lượng. Đo sai số trên giờ thực ghi nhận.
2. Gán nhãn thủ công dữ liệu thiếu, mâu thuẫn và điều kiện bắt buộc theo đúng phiên bản. So tín hiệu của adapter với chuyên viên trước khi đưa vào luồng thật.
3. Chốt tiêu chí và trọng số theo từng đội, thử nhiều seed, mức tải, giới hạn thời gian và lịch sử đã ẩn danh. So độ ổn định, lý do bác đề xuất và thời gian rà. Giá trị cơ hội chưa cho biết doanh thu, lợi nhuận hay xác suất thắng.
4. Lịch nhân sự chi tiết, tài nguyên thực hiện hợp đồng, dòng tiền và Pareto còn ngoài phạm vi.
