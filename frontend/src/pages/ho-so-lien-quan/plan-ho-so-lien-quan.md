# Plan Hồ sơ liên quan và Kết quả đấu thầu

**P1 · Đề xuất từ ảnh 1.** Chuyên viên cần phát hiện gói trước lúc thông báo, lần từ kế hoạch đến gói, và đọc được kết quả ở từng mốc. Cơ hội vẫn là đầu mối tra cứu; đề xuất lối đến **Gói sắp mời** và **Kết quả đấu thầu** từ Cơ hội sau khi xác nhận dữ liệu. [Sơ đồ điều hướng](../../../plan-bo-cuc-dashboard.md#điều-hướng-đề-xuất-từ-tám-ảnh)

## Gói sắp mời và hồ sơ Dự án/KHLCNT

```text
Gói sắp mời               [Tên/mã] [Lĩnh vực] [Tỉnh] [Kỳ dự kiến]
[Phạm vi dữ liệu] [Chưa phát hành TBMT | Đã có TBMT | Chưa xác minh]
[Bảng theo mã gói: Gói · Dự án/KHLCNT · Kỳ dự kiến · Chủ đầu tư]
  ↓
Dự án › Kế hoạch          [Định danh · trạng thái · nguồn]
[65% Danh sách gói và trạng thái] [35% Mốc phê duyệt và tài liệu]
  ↓
Gói kế hoạch              [Chi tiết TBMT nếu nối được] [Theo dõi]
```

- Danh sách trước phát hành dùng **mã gói trong kế hoạch**. Trạng thái **Chưa xác minh quan hệ** khi thiếu khóa nối. Hiển thị thời điểm dự kiến với độ chính xác theo nguồn, thí dụ quý hoặc tháng. Khi đã xác minh TBMT, mở chi tiết đúng mã/bản ở Cơ hội.
- Chi tiết Dự án hiển thị các KHLCNT đã liên kết; chọn một kế hoạch mở danh sách gói và tệp phê duyệt. Tổng mức đầu tư dự án, giá trị kế hoạch và giá gói có nhãn riêng. Theo dõi chuyển đối tượng sang inbox dùng chung, ghi đúng loại đối tượng. Trên mobile đặt danh sách trước, mốc và tài liệu sau; mã và ngày vẫn thấy ngay trong mỗi dòng.

## Kết quả đấu thầu và Sơ tuyển

```text
Kết quả đấu thầu           [Mở thầu | Lựa chọn nhà thầu]
[Tìm mã/tên] [Kỳ theo tab] [Lĩnh vực] [Hình thức]
[Bảng gói: Mã · Mốc · Tổ chức · Giá theo tab · Tình trạng nguồn]
  ↓ Chi tiết
[Tên gói · bản · mốc · nguồn]
[60% Lượt dự hoặc kết quả theo lô] [40% Biên bản/quyết định và lịch sử]
[Giá tham chiếu] [Hồ sơ tổ chức]
```

- **Mở thầu:** hiển thị từng lượt dự hoặc liên danh, giá dự, thời điểm và biên bản đã lưu. **Lựa chọn nhà thầu:** hiển thị nhà thầu trúng, lô, giá trúng, ngày duyệt và quyết định. Gói hủy hoặc chưa có quyết định có trạng thái riêng. Khi đổi tab, đổi nhãn giá và ngày đang lọc.
- **Sơ tuyển:** dùng cùng mẫu trang, đổi các mốc thành **Mời sơ tuyển / Mở sơ tuyển / Kết quả sơ tuyển**, giữ mã sơ tuyển và nối gói khi có nguồn. **Chỉ định thầu** lọc theo hình thức và đặt nhãn cho loại tài liệu đang có. **ODA/quốc tế** hiện phạm vi và nguồn vốn đã xác minh; chỉ tách trang nếu cần nhiệm vụ và nguồn riêng.
- **IDV và duyệt:** danh sách đếm mã đại diện trước phân trang; chi tiết ghi cấp lô, lượt dự hay liên danh. Thử một dự án có hai kế hoạch, một liên kết chưa xác minh, một gói có giá dự khác giá trúng, và một gói nhiều lô có liên danh. Người dùng mở đúng biên bản/quyết định, quay lại đúng tab, lọc và trang ở 1440/768/390 px. Hiện riêng rỗng, lỗi khối, có tệp nhưng chưa đọc được và chưa thu thập.

## Lát cắt đang dùng ở Chi tiết Cơ hội

Vùng **Thông báo cùng kế hoạch** xem trước tối đa năm thông báo có bản lưu. Dòng của bản hiện tại có nhãn **Đang xem**. Từ các dòng khác mở đúng mã/bản hoặc mở toàn bộ tập theo mã KHLCNT. Khi API trả rỗng, diễn giải theo phạm vi bản lưu. Trang dự án/kế hoạch đầy đủ và danh mục mở thầu cần dữ liệu riêng.

## Bản frontend triển khai · 25/12/2026

Tuyến `/ho-so-lien-quan`. Mở kế hoạch đã liên kết, mốc mở thầu có nguồn và kết quả từ kho bản lưu. Mỗi dòng mở đúng mã/bản. Sơ tuyển, dự án độc lập, gói trước TBMT và lượt dự/giá dự cần nguồn chuyên biệt.

## Đề xuất giao diện và biểu đồ · 25/12/2026

**Chuyên viên kiểm lịch sử** cần biết gói đang ở mốc nào và có thể mở hồ sơ nào để đối chiếu.

- **Bố cục.** Giữ danh sách tra cứu theo loại. Khi chọn một gói, thêm timeline **Kế hoạch → Thông báo → Mở thầu → Kết quả**, ghi thời điểm, mã/bản và nguồn. Mốc thiếu ghi **Chưa có bản lưu**, tách với kết quả có nguồn và trạng thái đã xác minh.
- **Biểu đồ thêm khi đủ dữ liệu.** Với một nhóm gói xuất phát từ cùng tập kế hoạch, thử thanh số gói đã ghi nhận từng mốc. Giữ mẫu số là số gói duy nhất trong nhóm và ghi độ phủ nguồn. Mỗi thanh mở danh sách làm căn cứ.
- **Nghiệm thu.** Với một KHLCNT có hai thông báo, mở đúng mã/bản và kiểm mốc thiếu sau khi đổi gói. Từ biểu đồ, đối chiếu số mã duy nhất với danh sách nguồn.

### Đã triển khai sau review

Mỗi thông báo có lối xem timeline nội tuyến theo đúng mã/bản. Mỗi mốc có bản ghi mở được hoặc hiện Chưa có bản lưu. Biểu đồ tiến độ theo kế hoạch chờ tập gói đầy đủ từ nguồn KHLCNT.

### Mật độ và cỡ chữ

Loại hồ sơ và mã kế hoạch nằm cùng hàng khi đủ chỗ. Bảng và timeline dùng toàn chiều rộng, với chữ bảng 15 px. Khung kết quả xếp dọc khi hẹp.
