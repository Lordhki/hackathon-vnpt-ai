# Plan Phân tích tổ chức và đối thủ

**Tuyến dự kiến:** /phan-tich/to-chuc và chi tiết theo mã tổ chức · **Ưu tiên:** P1 cho hồ sơ và lịch sử có nguồn, P2 cho so sánh và mạng lưới.

Báo cáo Premium mục 4.1–4.5 mô tả tra cứu tổ chức, một số mục khách xem được và công bố phân tích lịch sử, đối thủ, liên danh. Các bảng/biểu đồ trả phí đầy đủ chưa được xác minh. [Báo cáo Premium](<../../../../docs/personal/Báo cáo chuyên sâu Premium DauThau.docx>)

- **Điểm vào.** Từ mã tổ chức ở chi tiết gói hoặc từ trang phân tích. Tìm bằng tên/mã số thuế, chọn đúng tổ chức khi trùng tên. Hiện vai trò **nhà thầu**, **chủ đầu tư** hoặc **bên mời thầu** theo từng gói.
- **Tổng quan và lịch sử.** Giữ bộ lọc chung theo kỳ, địa bàn, lĩnh vực, phương thức. Bên nhà thầu có số gói dự/trúng/thua và bảng kết quả. Bên chủ đầu tư/bên mời có gói đã mời, kết quả đã công bố, tập gói có dữ liệu cạnh tranh và kế hoạch đã xác minh. Hiện số mẫu, kỳ, phạm vi, ngày cập nhật và danh sách gói mở được sau mỗi chỉ số. Tách chỉ định thầu khỏi tập cạnh tranh.
- **Quan hệ và so sánh.** Bắt đầu bằng bảng đồng dự và liên danh có bằng chứng tới đúng gói/lô. Sau đó thử so hai tổ chức dưới cùng kỳ, cùng phạm vi và công thức. Đồ thị quan hệ chỉ cân nhắc khi bảng không trả lời được câu hỏi đã kiểm.
- **AI.** Tóm tắt lịch sử mua sắm hoặc năng lực quan sát được từ gói công khai. Gợi ý nhóm cơ hội tương tự và câu hỏi cần xác minh. Phân biệt dấu hiệu lịch sử với khả năng đáp ứng pháp lý hoặc kết quả trong tương lai.

## Bố cục tra cứu, chi tiết và so sánh

```text
Tổ chức   [Tên/MST] [Vai trò] [Địa bàn]
Danh sách toàn chiều rộng · Tên | MST | Vai trò quan sát | Nguồn
  ↓ Chọn tổ chức
[Tên · MST · Nguồn] [Vai trò đang xem] [Kỳ] [Lĩnh vực]
[Số gói quan sát được] [Số có kết quả] [Độ phủ]
[Biểu đồ hoạt động theo kỳ · chọn kỳ để lọc bảng]
[Bảng lịch sử gói: mã, vai trò, thời gian, kết quả, nguồn]
  ↓ P2: So hai tổ chức dưới cùng bộ lọc
[ Tổ chức A · chỉ số và nguồn ] 50/50 [ Tổ chức B · cùng thang ]
```

- **Điểm vào và thứ tự.** Bấm tên tổ chức từ chi tiết gói mở đúng MST và vai trò nguồn. Lối tra cứu cho phép phân biệt tổ chức cùng tên ngay từ bảng. Nếu cùng tổ chức có nhiều vai trò, đổi vai trò cập nhật cả chỉ số, biểu đồ và lịch sử. Phần so sánh P2 dùng trường chọn A/B và một thanh bộ lọc chung.
- **IDV.** Dùng cột cho số gói theo kỳ, trục từ 0, ghi rõ mốc thời gian theo loại hoạt động đang xem. Hiện tỷ lệ trúng ở vai trò nhà thầu khi đủ dữ liệu, cạnh đó là số gói trúng, mẫu số và số loại khỏi mẫu. Khi chọn một cột, bảng lịch sử chỉ hiện đúng tập gói góp vào cột. Giá trị trúng có nhãn đơn vị riêng. Nếu một vai trò thiếu dữ liệu, hiện độ phủ và danh sách kiểm được.
- **768 và 390 px.** Danh tính, phạm vi, chỉ số và bảng đọc từ trên xuống. Khi so A/B, trình bày từng chỉ số với hai giá trị cạnh nhau hoặc liền nhau trong cùng hàng; giữ tên A/B ở từng dòng để tránh phải nhớ số khi cuộn.
- **Thử wireframe.** Dùng hai tổ chức trùng tên, một gói liên danh và một gói thiếu dữ liệu kết quả. Người dùng chọn đúng MST, mở ra gói từ một kỳ và đối chiếu số gói trong tập đó với biểu đồ.

[Ảnh đối chiếu tra cứu, hồ sơ và bước chọn A/B](../../../plan-bo-cuc-dashboard.md#hồ-sơ-và-tổ-chức)

**Điều kiện dữ liệu:** cần định danh tổ chức theo mã nguồn/MST, vai trò theo từng gói, phiên bản, lượt dự, kết quả và liên danh có nguồn. Tỷ lệ trúng tính trên số gói cạnh tranh có kết quả trúng/thua và đủ dữ liệu; hiện riêng số loại khỏi mẫu. Khi không có số nhà thầu tham gia hoặc lịch sử đủ dài, ghi đúng phần thiếu. Tổng giá trị trúng ghi theo dữ liệu kết quả, khác với số liệu doanh thu doanh nghiệp.

**Nghiệm thu:** hai tổ chức cùng tên được tách theo định danh. Thành viên cùng liên danh không thành hai đối thủ dự độc lập. Số gói qua drill-down khớp số hiển thị. Khi đảo A/B, dữ liệu đổi cột dưới cùng bộ lọc. Không suy luận sai phạm từ tần suất gặp nhau.

## Bổ sung theo ảnh 1 và 7

- **Tra cứu** dùng một danh mục chung, vai trò có bộ lọc **Nhà thầu / Bên mời thầu / Chủ đầu tư**. Hiển thị nhiều vai trò nếu có chứng cứ theo từng gói. Cùng MST đi vào cùng hồ sơ, còn vai trò và kỳ đọc giữ trong bộ lọc.
- **So sánh** mở qua nút **Thêm tổ chức so sánh**, có màn chọn A/B, xác nhận cùng vai trò và kỳ trước khi hiện số. **Đối thủ và liên danh** đặt ở mục hoạt động dưới lịch sử: bảng đối tác, số gói cùng xuất hiện, vai trò và gói chứng minh. Hiển thị mối quan hệ đã quan sát theo từng gói.
- **Báo cáo nhà thầu** mở từ hồ sơ đã chọn, đưa MST, vai trò, kỳ và nhóm dữ liệu sang màn xem trước chung. Ca duyệt bắt đầu từ kết quả của một gói có liên danh và chạy đến báo cáo đúng tổ chức. [Plan báo cáo](../thi-truong-bao-cao/plan-thi-truong-bao-cao.md)

## Bản frontend triển khai · 25/12/2026

Tuyến `/phan-tich/to-chuc`. Chọn mã theo vai trò, tách trùng tên, mở tháng để lọc bảng, so A/B trong cùng phạm vi và mở báo cáo. Có phạm vi bản lưu, độ phủ tải chi tiết. Vai trò nhà thầu chỉ ghi nhận mã trúng từ nguồn, cần lượt dự và liên danh để tính tỷ lệ và quan hệ.

## Đề xuất giao diện và biểu đồ · 25/12/2026

**Chuyên viên phân tích đối tác hoặc đối thủ** cần nhận diện đúng tổ chức và so lịch sử trong cùng vai trò.

- **Bố cục.** Khi đi từ gói, mở sẵn mã và vai trò. Khi vào trực tiếp, đặt tìm theo tên/mã tổ chức trước bộ lọc nâng cao. Lượt kiểm với vai trò mặc định có 0 định danh; trạng thái này cần chỉ rõ phạm vi bản lưu và cho đổi vai trò hoặc trở về gói nguồn.
- **Biểu đồ.** Dùng cột theo tháng/quý cho số gói có ghi nhận theo vai trò. Thêm thanh ngang so A/B cùng kỳ, vai trò, mẫu số và thang đo. Khi chuỗi đủ kỳ, dùng đường xu hướng và chấm chọn kỳ để lọc bảng. Chỉ tính tỷ lệ trúng khi có số lượt dự hợp lệ; tách phương thức và cho xem mẫu số. Phân tích tập trung nhà thầu chỉ hiện theo tập kết quả đủ trường để đo thị phần trong phạm vi đó.
- **Nghiệm thu.** Mở hai tổ chức trùng tên theo mã, bấm một kỳ và kiểm số gói trong bảng. Thử tổ chức có bản ghi trúng nhưng thiếu lượt dự để xác nhận trạng thái thiếu mẫu số.

### Đã triển khai sau review

Tìm tên/mã và chọn vai trò ở trên, bộ lọc thông báo gập. Khi thiếu định danh, hiện phạm vi bản lưu và lối kiểm nguồn. Có cột tháng/quý lọc lịch sử, thanh và bảng A/B theo cùng vai trò và kỳ. Thiếu lượt dự thì chưa tính tỷ lệ trúng. Dãy lịch sử và thị phần cần thêm nguồn có độ phủ phù hợp.

### Mật độ và cỡ chữ

Khi đã chọn tổ chức, phần nhận diện và so sánh đặt cạnh lịch sử thông báo trên desktop. Nếu chưa chọn, phần tra cứu dùng một cột. Khung kết quả xếp dọc khi hẹp.
