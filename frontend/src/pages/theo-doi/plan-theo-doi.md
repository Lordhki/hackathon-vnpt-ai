# Plan Theo dõi và cảnh báo

**Tuyến dự kiến:** /theo-doi · **Ưu tiên:** P1. Mở từ Cơ hội hoặc Không gian dự thầu. Quyết định đưa lên thanh điều hướng thuộc bước duyệt sitemap.

Báo cáo Premium mục 3.1–3.5 và 5.1 ghi nhận nút theo dõi và công bố tính năng bộ lọc lưu, bản tin, lịch gửi và xuất Excel. Giao diện quản lý sau đăng nhập chưa được xác minh. [Báo cáo Premium](<../../../../docs/personal/Báo cáo chuyên sâu Premium DauThau.docx>)

| Vùng | Nội dung và hành động | Đầu vào |
| --- | --- | --- |
| **Bộ lọc đã lưu** | Đặt tên, xem trước số mã, lưu hoặc tạm dừng. Có thể mô tả bằng tiếng Việt để AI tạo bản nháp tiêu chí và đánh dấu từ cần làm rõ. Người dùng xem và xác nhận tiêu chí trước khi bật theo dõi. | Trạng thái, mã, ngành, địa bàn, khoảng giá, hạn, ngày đăng và phiên bản bộ lọc. |
| **Đối tượng đang theo dõi** | Liệt kê gói theo mã và bản đang lưu. Giữ liên kết lịch sử khi HSMT đổi bản. Mở rộng tới KHLCNT/dự án/tổ chức khi đã xác minh quan hệ. Đưa vào Không gian dự thầu là thao tác riêng do người dùng chọn. | Mã nguồn, loại đối tượng, thời điểm cập nhật, sự kiện thay đổi và nguồn. |
| **Hộp thông báo** | Nhóm thông báo mới, đổi hạn, đổi HSMT và đã có kết quả. AI tóm tắt đoạn đổi có căn cứ và gợi ý việc cần làm. Lựa chọn gửi email và xuất Excel thuộc bước sau khi chốt quyền và định dạng. | Mã sự kiện, phiên bản trước/sau, lý do khớp; email cần cấu hình đồng ý nhận và lịch gửi. |

## Bố cục hộp thông báo và bộ lọc 65/35

```text
Theo dõi                                 [Tạo bộ lọc]
[Chưa đọc | Tất cả] [Loại thay đổi] [Khoảng ngày]
┌─────────────────────────────────┬──────────────────────────┐
│ 65% · Thay đổi cần xem          │ 35% · Bộ lọc đã lưu      │
│ Thời điểm · Loại · Tên/mã gói   │ Tên · Bật/tạm dừng       │
│ Lý do khớp · Bản cũ → bản mới   │ Kết quả mới · Lần chạy   │
│ [Mở thay đổi]                   │ [Xem kết quả] [Sửa]     │
└─────────────────────────────────┴──────────────────────────┘
Cùng trang · [Gói đang theo dõi] [Lịch gửi khi có quyền]
```

- **Điểm vào và tương tác.** Từ Cơ hội mở form lưu với bộ tiêu chí đang áp dụng. Từ Không gian mở hộp thông báo với sự kiện liên quan. Mở một bộ lọc thu hẹp hộp thông báo và hiện tên bộ lọc đang áp dụng. Mở sự kiện đổi bản đưa đến đối chiếu cùng mã, thấy bản trước và bản mới nếu đã lưu. Sự kiện thiếu bản cũ vẫn mở được bản mới.
- **IDV.** Một dòng là một sự kiện duy nhất trong workspace, có thể khớp nhiều bộ lọc. Tổng chưa đọc dùng cùng phạm vi đang hiển thị, tính trước phân trang. Lần chạy, lỗi chạy và trạng thái tạm dừng hiển thị tại bộ lọc liên quan. Dùng nhãn loại sự kiện và thời điểm, không cần biểu đồ khi tác vụ là xử lý từng thay đổi.
- **768 và 390 px.** Hộp thông báo trước, quản lý bộ lọc sau. Đầu trang có lối đến bộ lọc, nút mở thay đổi và hành động đánh dấu đã đọc dùng được khi chạm và bằng bàn phím.
- **Thử wireframe.** Hai bộ lọc khớp cùng mã đổi hạn, một mục chưa đọc và một mục tải lỗi. Người dùng tìm đúng hạn mới, xác định vì sao gói xuất hiện và quay lại đúng bộ lọc.

[Ảnh đối chiếu danh sách và nút theo dõi](../../../plan-bo-cuc-dashboard.md#theo-dõi)

**Nghiệm thu:** chạy lại cùng sự kiện và hai bộ lọc cùng khớp thì trong cùng workspace chỉ hiện một thông báo với cả hai nguồn khớp. Phiên bản mới sinh đúng một sự kiện. Tạm dừng bộ lọc dừng gửi tiếp nhưng vẫn cho xem trước. Thử lỗi khi chưa có bản cũ và trạng thái inbox rỗng. Khi xuất Excel, dùng snapshot theo quyền, ghi thời điểm và phạm vi, giữ ô thiếu để trống và kiểm nội dung công thức từ dữ liệu nhập.

## Mở theo loại đối tượng

- Thêm lọc **Gói thầu / Gói kế hoạch / Dự án / Tổ chức** theo phạm vi đã nối. Các nguồn tương lai như Đấu giá chỉ hiện lựa chọn khi đã có luồng sự kiện tương ứng. Cột inbox 65% giữ loại thay đổi, mốc, nhãn đối tượng và việc tiếp theo. Cột bộ lọc 35% giữ kỳ chạy và trạng thái bật/tạm dừng.
- Từ Không gian mở sự kiện của gói đang rà; từ Cơ hội mở tất cả đối tượng mình theo dõi. Sự kiện nào đã tạo việc nội bộ hiển thị lối **Mở việc** bên cạnh chi tiết nguồn. Kiểm trên mobile với tên bộ lọc dài, một mã trùng giữa hai loại nguồn và 0 sự kiện chưa đọc.

## Bản frontend triển khai · 25/12/2026

Tuyến `/theo-doi`. Inbox 65/35 lưu bộ lọc tại trình duyệt, so lần kiểm thủ công với lần trước, khử trùng sự kiện giữa nhiều bộ lọc và mở được bản cũ/mới. Ca kiểm hai bộ lọc khớp một đổi hạn. Lịch chạy server, phân quyền, email, lịch sử nhiều thiết bị và AI tóm tắt cần tích hợp riêng.

## Đề xuất giao diện và biểu đồ · 25/12/2026

**Chuyên viên theo dõi** cần thấy thay đổi nào ảnh hưởng hạn hoặc hồ sơ đang chuẩn bị.

- **Bố cục.** Đưa đổi hạn và đổi bản của gói đang rà lên trước. Mỗi sự kiện ghi giá trị cũ, mới, thời điểm phát hiện và lối mở đúng bản. Điểm vào cho người mới là tạo bộ lọc đầu tiên. Hiện thời điểm kiểm thủ công gần nhất và phân biệt lần lấy mốc với lần đã đối chiếu.
- **Biểu đồ thêm.** Khi inbox có nhiều sự kiện, thử thanh ngang theo loại thay đổi hoặc cột xếp chồng theo tuần kể từ lúc bắt đầu ghi nhận. Đếm theo sự kiện đã khử trùng, ghi khoảng thời gian và chỉ dùng ngày có lịch sử kiểm. Bấm thanh để lọc inbox.
- **Nghiệm thu.** Hai bộ lọc cùng khớp một đổi hạn cho đúng một sự kiện. Mở bản cũ và mới, đánh dấu đã đọc, kiểm danh sách và số đếm cập nhật nhất quán.

### Đã triển khai sau review

Ưu tiên đổi hạn/đổi bản của gói đang rà, hiển thị giá trị cũ–mới, thời điểm phát hiện và lần kiểm thủ công. Lần đầu ghi Lấy mốc, từ lần sau ghi Đã đối chiếu. Thanh theo loại chỉ hiện từ năm sự kiện và hai loại trong phạm vi đọc. Ca hai bộ lọc chỉ tạo một sự kiện vẫn đạt.

### Mật độ và cỡ chữ

Tóm tắt và thao tác kiểm đặt chung một hàng nếu đủ rộng. Inbox giữ nhiều diện tích hơn phần quản lý bộ lọc. Khung kết quả xếp dọc khi hẹp.
