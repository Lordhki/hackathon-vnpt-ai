# Plan Đấu thầu y tế

**P2 · Thí điểm khi có nguồn.** Căn cứ ảnh 3–6. Người dùng là chuyên viên mua sắm hoặc dự thầu y tế cần tìm bản ghi giá trúng và các gói cùng nhóm. Ưu tiên luồng hoạt chất → nhóm quy cách → bằng chứng nguồn. [Sơ đồ điều hướng](../../../plan-bo-cuc-dashboard.md#điều-hướng-đề-xuất-từ-tám-ảnh)

## Trang Y tế

```text
Y tế                 [Tìm hoạt chất hoặc tên thuốc] [Tra cứu]
[Nguồn, thời điểm và khoảng lịch sử]
[Hoạt chất được tra cứu]          [Thông báo và thị trường]
Danh sách có số dòng giá           Thuốc · Thiết bị · Vật tư
[Danh mục hoạt chất]               [Mở tập dữ liệu tương ứng]
```

- Ô tìm kiếm nhận tên hoạt chất, tên thuốc hoặc mã đã có trong từ điển. Gợi ý từng loại bằng nhãn, hiển thị tên chuẩn và tên khác khớp truy vấn. Một thuốc phối hợp phải giữ danh sách hoạt chất đã xác minh. Khi không có kết quả, chỉ ra bộ lọc hoặc cách tìm khác. Khối thông báo dẫn sang Cơ hội; thống kê dẫn sang Thị trường với ngành đã chọn. Chỉ hiện lối vào có dữ liệu phù hợp.
- Khi hiển thị tổng, định nghĩa **hoạt chất** theo mã chuẩn và **dòng giá đã xác minh** theo khóa dòng kết quả; ghi phạm vi lưu và thời điểm cập nhật. Dùng danh sách tĩnh khi ít nhóm; thêm thanh ngang xếp theo số dòng khi người dùng cần so độ phủ. Màn hẹp ưu tiên ô tìm, sau đó là hoạt chất và các lối sang thông báo.

## Chi tiết hoạt chất và nhóm giá

```text
Y tế › Hoạt chất › [Tên hoạt chất]
[Nguồn] [Kỳ] [Địa bàn] [Hàm lượng] [Dạng] [Đơn vị]
[Bảng nhóm giá: Quy cách · Trung vị/kỳ · P10–P90 · n · Lần gần nhất]
  ↓ Chọn nhóm
[Nhóm đang xem + đơn vị] [Xóa lựa chọn] [Số bản hợp lệ / tổng]
[Biểu đồ theo kỳ: Điểm giá · Trung vị · Dải P25–P75 khi đủ mẫu]
[Bảng dòng kết quả: Thuốc · ngày · cơ sở mua · nhà thầu · lượng · giá · nguồn]
[50% Nhà thầu theo lượt trúng] [50% Cơ sở mua theo lượt mua]
```

- Bảng nhóm ưu tiên trước biểu đồ vì lựa chọn quy cách quyết định mẫu. Cố định khóa phân nhóm theo hoạt chất/tổ hợp, hàm lượng và đơn vị đo, dạng bào chế, đường dùng nếu có, đơn vị tính và quy cách đóng gói. Khi dữ liệu thiếu trường bắt buộc, giữ dòng trong danh sách xác minh và loại khỏi thống kê. Chỉ quy đổi khi có quan hệ và hệ số có nguồn.
- **IDV.** P10–P90 là dải của bảng tổng hợp theo kỳ đang chọn. P25–P75 là dải của biểu đồ theo từng kỳ nhỏ; ghi hai dải riêng cùng n. Đường trung vị dùng thang tiền theo đơn vị tính đã khóa. Kỳ thiếu dữ liệu để trống, điểm thiếu ngày nằm trong bảng với nhãn. Nhận diện trùng theo dòng nguồn, ghi tiêu chí điểm ngoại lệ và cho mở danh sách bị loại. Bấm điểm mở đúng quyết định, bấm kỳ lọc bảng.
- Bảng nhà thầu/cơ sở mua dùng cùng phạm vi quy cách và kỳ mặc định; nếu mở rộng sang mọi nhóm giá, ghi rõ phạm vi và đổi nhãn ngay trên hai bảng. Đếm lượt kết quả đã khử trùng, công bố khóa đếm. Bấm tên tổ chức sang hồ sơ đã định danh, giữ bộ lọc khi quay lại.
- **768/390 px.** Giữ hàng chọn nhóm và đơn vị ở trước biểu đồ. Dòng nguồn thu nhỏ vẫn thấy giá, ngày, đơn vị và nút mở chi tiết. Bảng nhà thầu và cơ sở mua xếp dọc. Legend, điểm dữ liệu và lối mở bảng thao tác được bằng chạm và bàn phím.

## Điều kiện duyệt

- Dữ liệu sản phẩm và kết quả được cấp quyền, có mã, kỳ, vai trò tổ chức và khả năng đối chiếu giá theo dòng. Chọn ngưỡng mẫu từ tập kiểm đã duyệt. Nếu thiếu mẫu, hiện bảng dòng kiểm được cùng lý do thay cho dải giá.
- Thử ba dòng trùng tên thương mại nhưng khác hàm lượng, dạng hoặc đơn vị. Thử một quyết định có dòng lặp, một dòng thiếu ngày và một nơi mua có nhiều tên viết. Người dùng chọn đúng nhóm, đọc giá đúng đơn vị, giải thích số mẫu và mở đúng bằng chứng.
- Từ nhóm giá có thể đi sang [Dự toán](../cong-cu/plan-cong-cu.md) với quy cách đã chọn. Nội dung dùng cho tra cứu mua sắm và lập dự toán, không đưa ra chỉ định sử dụng hoặc thay thế thuốc.

## Bản frontend triển khai · 25/12/2026

Tuyến `/y-te`. Chế độ xem thử mở bằng nút riêng, tra tên/hoạt chất, khóa quy cách và đơn vị, xem dòng nguồn mô phỏng, trung vị/dải P10–P90 khi đủ mẫu, phân bố nhà thầu và cơ sở mua. Có lối sang Dự toán. Cần nguồn dòng quyết định và quy cách xác minh trước khi dùng dữ liệu thật.

## Đề xuất giao diện và biểu đồ · 25/12/2026

**Chuyên viên mua sắm y tế** cần đối chiếu giá của đúng hoạt chất và quy cách, theo cùng đơn vị.

- **Bố cục.** Sau khi bật xem thử, dẫn vào một hoạt chất và quy cách đã chọn sẵn trong dữ liệu mô phỏng. Đặt số dòng, dải và trung vị của nhóm ngay cạnh khóa so sánh. Dòng bên dưới mở nguồn và quy cách gốc.
- **Biểu đồ.** Dùng chấm giá kèm dải P10–P90 cho nhóm đủ mẫu, thanh ngang theo cơ sở mua hoặc nhà thầu. Khi có nguồn theo dòng đủ nhiều kỳ, thử đường trung vị đơn giá và dải giá theo kỳ cho đúng hoạt chất, hàm lượng, dạng bào chế, đường dùng, đóng gói và đơn vị so sánh.
- **Nghiệm thu.** Đổi hàm lượng hoặc đóng gói làm đổi đúng tập mẫu. Giữ nhãn mô phỏng trên biểu đồ, bảng và dữ liệu chuyển sang Dự toán trong chế độ xem thử.

### Đã triển khai sau review

Xem thử mặc định chọn một quy cách. Dải P10–P90 và điểm giá mở đúng dòng khi đủ mẫu, thanh nhà thầu/cơ sở mua lọc tập hiện hành. Ghi dữ liệu mô phỏng trên bảng và giữ dấu nguồn mô phỏng khi chuyển sang Dự toán. Chuỗi trung vị chờ dữ liệu theo dòng đủ nhiều kỳ.

### Mật độ và cỡ chữ

Tập quy cách và chi tiết nhóm đang xem nằm cạnh nhau khi đủ rộng. Trước khi bật mô phỏng, hiện trạng thái và thao tác để mở. Khung kết quả xếp dọc khi hẹp.
