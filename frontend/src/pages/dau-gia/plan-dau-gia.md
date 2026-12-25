# Plan Đấu giá tài sản

**P2 · Khảo sát độc lập, căn cứ ảnh 2.** Phục vụ người tìm tài sản hoặc kết quả đấu giá và chuyên viên theo dõi thông báo lựa chọn tổ chức đấu giá. Cần xác minh nguồn lưu được, quyền dùng và vòng đời dữ liệu trước khi đề xuất mở trong menu. [Sơ đồ điều hướng](../../../plan-bo-cuc-dashboard.md#điều-hướng-đề-xuất-từ-tám-ảnh)

## Danh mục và các lối vào

```text
Đấu giá tài sản
[Thông báo | Kết quả | Lựa chọn tổ chức đấu giá]
[Tên/mã] [Tỉnh] [Loại tài sản] [Nguồn] [Hạn đăng ký]
[Phạm vi & số thông báo] [Sắp xếp hạn gần/mới đăng]
[Bảng: Mã · Tài sản/lô · Nơi có tài sản · Mốc · Giá theo tab]
```

- **Loại tài sản** gồm đất, ô tô và loại khác đã chuẩn hóa; mỗi lối mở sẵn bộ lọc trên cùng danh mục. **Nguồn** tách tài sản thi hành án và ngân hàng thanh lý nếu có trường xác minh. Tài sản thanh lý chỉ vào danh sách phiên đấu giá khi có thông báo đấu giá xác nhận; lối tra thanh lý mở dạng danh sách riêng khi tập nguồn có cả tài sản bán theo hình thức khác.
- Tab **Kết quả** hiển thị ngày, giá trúng nếu công bố, trạng thái thành công/không thành hoặc hủy và liên kết với thông báo. Tab **Lựa chọn tổ chức đấu giá** đổi bộ lọc và cột sang bên có tài sản, tài sản liên quan, hạn gửi hồ sơ, quyết định chọn đơn vị. Đây là một quy trình riêng trong phân hệ.
- Bộ lọc ngày phải chọn rõ **hạn đăng ký**, **ngày tổ chức** hoặc **ngày công bố kết quả**. Dùng bảng cho tác vụ tra cứu. Khi có dữ liệu cần so theo loại, dùng thanh gốc 0 và mẫu số theo thông báo hoặc lô, có nhãn rõ.

## Chi tiết tài sản hoặc lô

```text
Đấu giá › [Tên tài sản hoặc lô]              [Mở nguồn]
[Trạng thái · hạn đăng ký · mốc đấu giá] [Giá khởi điểm · tiền đặt trước]
[60% Mô tả, địa chỉ, lịch xem và tham gia] [40% Tài liệu, đơn vị, lịch sử]
[Kết quả và giá trúng khi có, theo đúng lô]
```

- Tách giá khởi điểm, tiền đặt trước và giá trúng. Khi có nhiều lô, bảng chỉ rõ các giá thuộc lô hay toàn phiên. Nhãn **Chưa công bố**, **Chưa lưu**, **Hủy** và **Cần xác minh** đặt ngay tại trường. Tệp ảnh tài sản chỉ hiện khi nguồn cho phép; trang đọc được nếu ảnh thiếu. Theo dõi có thể dùng cùng mẫu inbox khi đã hỗ trợ loại đối tượng và khóa sự kiện.
- Ở 768/390 px, giữ hạn, địa điểm và lối mở nguồn đầu tiên. Khối tài liệu xếp sau mô tả. Tên tài sản, mã và giá luôn nhận ra khi quay lại danh sách. Không dùng chung cụm từ **Đưa vào rà HSMT** trong phân hệ này.

## Ca duyệt thiết kế

Dùng một lô ô tô thi hành án có lịch đổi, hai lô đất cùng thông báo và một tài sản thanh lý không có phiên đấu giá đã xác nhận. Kiểm người dùng lọc được loại lẫn nguồn, mở đúng lịch mới nhất và đọc đúng ba loại giá. Dùng thêm một kết quả không công bố giá và một nguồn lỗi, kiểm hai trạng thái không trộn. Rà menu và chi tiết ở 1440, 768, 390 px.

## Bản frontend triển khai · 25/12/2026

Tuyến `/dau-gia`. Chế độ xem thử có thông báo, kết quả và lựa chọn tổ chức. Lọc tên, tỉnh, loại tài sản, nguồn và mốc. Chi tiết tách giá khởi điểm, đặt trước và trúng. Luồng chưa có nguồn đấu giá được cấp quyền.
