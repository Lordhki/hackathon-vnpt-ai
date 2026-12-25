# Plan Công cụ và tích hợp

**P2 · Đề xuất từ ảnh 8.** Hai nhu cầu có mẫu bố cục riêng: lập nháp dự toán bằng dữ liệu giá có nguồn, và quản lý kết nối theo quyền. Mở nhóm trong sidebar theo công cụ đã được duyệt. [Sơ đồ điều hướng](../../../plan-bo-cuc-dashboard.md#điều-hướng-đề-xuất-từ-tám-ảnh)

## Dự toán theo danh mục

```text
Dự toán                  [Thuốc | Xây dựng] · Hồ sơ nháp
[Nhập danh mục] → [Ghép mẫu giá] → [Duyệt và xuất]
[65% Danh mục và bảng ghép]       [35% Chi tiết dòng đang chọn]
Tên · SL · ĐVT · Giá đã duyệt     Mẫu, chênh quy cách, kỳ, nguồn
                                   [Chọn mẫu] [Cần xác minh]
[Tổng các dòng đã duyệt · số dòng chưa đủ giá] [Xem trước]
```

- **Nhập** theo mẫu, cho xem trước ánh xạ cột và báo lỗi tại dòng. **Ghép** theo quy cách, đơn vị, địa bàn và kỳ. Thuốc nhận quy cách từ [Y tế](../y-te/plan-y-te.md). Xây dựng tách mã công tác hoặc vật liệu, đơn vị, địa bàn, mốc giá và phạm vi chi phí. Hai nhánh dùng bố cục chung nhưng áp dụng bộ tiêu chí ghép riêng.
- **Duyệt**: người dùng chọn mẫu hoặc nhập căn cứ được phép. AI có thể đề xuất mẫu và giải thích điểm khác. Dòng chưa xác minh hiện riêng và không cộng vào tổng đã duyệt. Ghi giả định thuế/chi phí, đơn vị tiền, nguồn, kỳ và số lượng. Bản xuất lấy từ nháp đã duyệt và mở lại được căn cứ. Lỗi ghép hoặc lỗi xuất giữ bản nháp.
- **IDV và responsive:** bảng theo dòng hàng/công tác. Tổng ghi số dòng đã duyệt trên toàn bản nháp. Màn hẹp đưa phần mẫu vào vùng mở theo dòng; giữ thanh bước, nút quay lại và tổng nằm chung trong ngữ cảnh. Thử một dòng sai đơn vị, một dòng ghi thiếu thuế và một dòng thiếu kỳ trước khi cho xuất.

## Tích hợp và tài liệu API

```text
Tích hợp                    [Tiện ích trình duyệt | MCP | API]
[Mục đích · Quyền có thể cấp · Trạng thái] [Kiểm tra kết nối]
[Danh sách kết nối: tên · chủ sở hữu · phạm vi · lần dùng · trạng thái]
[Hướng dẫn theo lựa chọn]                          [Nhật ký]
```

- **Tiện ích:** mô tả lối mở đúng mã gói và trang nguồn hỗ trợ. Hiện trạng thái chưa cài, đã kết nối hoặc nguồn không nhận diện được. Hướng dẫn quyền truy cập theo tác vụ.
- **MCP:** từng kết nối nêu phạm vi tài liệu công khai/được cấp quyền, người sở hữu và nhật ký. Thử kết nối có kết quả đọc được và thất bại có lý do. Kết quả AI mở được nguồn theo quyền.
- **API:** tài liệu dành cho người tích hợp gồm đối tượng, trường, mã lỗi và ví dụ có dữ liệu mô phỏng. Quản trị kết nối và thu hồi đặt cạnh danh sách quyền, chỉ người có quyền thao tác. Hiển thị tên hoặc phần nhận diện đã che, cùng thời điểm và mức sử dụng nếu có. Trang tài liệu đọc được khi không có quyền quản trị.
- **Duyệt:** chuyên viên thử mở mã gói, người tích hợp tìm được ví dụ đúng và quản trị viên thu hồi một kết nối mẫu. Thử vai trò chỉ đọc, kết nối hết hạn và lỗi tải nhật ký bằng màn 1440, 768, 390 px. Màn hẹp mở từng hướng dẫn theo tab và ưu tiên trạng thái kết nối.

## Bản frontend triển khai · 25/12/2026

Tuyến `/cong-cu`. Dự toán thuốc/xây dựng tách danh mục, cho khai dòng, kiểm đơn vị, ghi kỳ và căn cứ, duyệt từng giá và xuất dòng đã duyệt. Tích hợp có tài liệu và phép kiểm đọc API hiện có; MCP/tiện ích chưa có kết nối. Nháp dùng trong phiên, nhập tệp đối chiếu và quản trị kết nối cần bổ sung.

## Đề xuất giao diện và biểu đồ · 25/12/2026

**Người lập dự toán** cần biết đã duyệt bao nhiêu tiền, còn thiếu dòng nào và khoản nào chi phối chi phí.

- **Bố cục.** Đưa tổng tiền đã duyệt và số dòng chưa có căn cứ lên đầu. Bấm số dòng để lọc bảng. Giữ ô nhập giá, thuế, đơn vị và nguồn cạnh dòng đang chọn. Đặt tích hợp trong tab phụ.
- **Biểu đồ.** Khi có nhiều hạng mục đã duyệt, thêm thanh ngang xếp theo thành tiền trên cùng cơ sở thuế, cho bấm để mở dòng. Khi có kịch bản thay đơn giá/số lượng được lưu, thử biểu đồ thác nước giải thích chênh lệch hai tổng. Hiện các giả định và phần chi phí còn thiếu.
- **Nghiệm thu.** Tổng các thanh bằng tổng dòng đã duyệt trong đúng phạm vi lọc. Dòng thiếu căn cứ xuất hiện trong hàng đợi bổ sung. Đối chiếu bảng với CSV và giữ thông tin nguồn của mọi dòng xuất.

### Đã triển khai sau review

Tổng đã duyệt và số dòng cần căn cứ nằm trên đầu. Bấm số dòng để chỉ xem dòng chưa duyệt. Thanh thành tiền chỉ hiện cho từ hai dòng cùng cơ sở thuế xác định và mở đúng dòng. CSV giữ kỳ, căn cứ, cơ sở thuế và dấu mẫu mô phỏng. Thác nước cần cơ chế lưu kịch bản trước/sau.

### Mật độ và cỡ chữ

Bộ chọn dự toán/tích hợp nằm chung hàng tiêu đề. Danh mục dùng một vùng khi chưa chọn dòng. Khung căn cứ chỉ mở khi chọn dòng và nằm cạnh danh mục ở desktop. Khung kết quả xếp dọc khi hẹp.
