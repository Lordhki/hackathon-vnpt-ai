# Plan Hồ sơ năng lực

**Tuyến:** /nang-luc · **Phạm vi đề xuất:** hồ sơ nội bộ cho một đội và luồng dùng hồ sơ để tạo nhiều phương án tại Không gian dự thầu.

Giữ **Hồ sơ năng lực** là hồ sơ của doanh nghiệp/đội xem xét tham gia dự thầu, như màn hiện có. Người quyết định là trưởng nhóm hoặc người được giao phê duyệt đầu tư nguồn lực cho đội. Với nghĩa nghiệp vụ chính thức, **chủ đầu tư/bên mời thầu** là vai trò của tổ chức trong hồ sơ công khai. Thông tin đó là ngữ cảnh của gói và thuộc [Phân tích tổ chức](../phan-tich-to-chuc/plan-phan-tich-to-chuc.md). Nếu Khoa muốn xây riêng luồng cho chủ đầu tư lựa chọn nhà thầu, cần chốt nhiệm vụ, dữ liệu và người duyệt của vai trò đó trước khi bổ sung.

## Các nhóm đầu vào

| Nhóm | Dữ liệu và cách xác minh | AI dùng để làm gì |
| --- | --- | --- |
| **Định danh và phạm vi** | Doanh nghiệp, lĩnh vực, sản phẩm/dịch vụ, địa bàn, mức giá trị quan tâm. Người dùng có thể đánh dấu điều kiện cứng hoặc ưu tiên mềm. | Chọn tập gói, giải thích khớp lĩnh vực/phạm vi và tránh gợi ý ngoài phạm vi cứng. |
| **Tài chính** | Doanh thu theo kỳ có đơn vị tiền, hạn mức vốn theo khoảng thời gian, tệp hoặc tham chiếu nội bộ do người dùng cấp quyền. | Đối chiếu ngưỡng và vốn khả dụng. Thiếu kỳ, đơn vị hoặc chứng cứ thì gắn cần xác minh. |
| **Kinh nghiệm và sản phẩm** | Hợp đồng tương tự theo vai trò, phạm vi, giá trị, thời điểm hoàn thành và chứng cứ nghiệm thu. Sản phẩm có model, cấu hình nếu phù hợp. | So phạm vi và điều kiện kỹ thuật trước khi xác nhận mức đáp ứng. |
| **Nhân sự và chứng chỉ** | Vai trò, khung thời gian huy động, loại chứng chỉ, ngày hết hạn và tài liệu chứng minh. | Nhận diện thiếu người, lịch chồng hoặc chứng cứ hết hiệu lực nếu đã có đủ đầu vào. |
| **Ưu tiên và nguồn lực** | Quỹ giờ, khả năng cung ứng, địa bàn ưu tiên và số gói tối đa xử lý đồng thời do người duyệt xác nhận. | So nhiều phương án theo khả năng chuẩn bị, vốn và hạn nộp. |

## Bố cục làm việc 60/40

```text
Hồ sơ năng lực            Doanh nghiệp · Bản đang dùng · Lần xác nhận
[Định danh] [Tài chính] [Kinh nghiệm] [Nhân sự] [Nguồn lực]
┌──────────────────────────────────┬────────────────────────┐
│ 60% · Nội dung nhóm đang sửa     │ 40% · Minh chứng        │
│ Giá trị, kỳ/hiệu lực, ngày sửa    │ Nguồn cho trường chọn   │
│ Nhãn cần bổ sung ngay cạnh trường│ Thiếu · hết hiệu lực    │
│ [Lưu bản nháp]                   │ [Mở tệp] [Gắn căn cứ]   │
└──────────────────────────────────┴────────────────────────┘
[Xác nhận dùng cho gợi ý]                         [Xem trong Không gian]
```

- **Đọc và sửa.** Phần đầu cho thấy bản AI đang dùng cùng mốc xác nhận. Chọn nhóm để đổi cả form và khối minh chứng. Ưu tiên định danh và các mục cần bổ sung để người dùng biết cần sửa gì. Khi form chưa lưu, báo trước lúc đổi nhóm hoặc rời trang. Khi xác nhận, hiện phiên bản mới và trạng thái cần tính lại gợi ý.
- **IDV.** Dùng bảng trường–giá trị và nhãn trạng thái. Một dòng minh chứng là một tài liệu hoặc tham chiếu trong nhóm đã chọn. Trường đã khai báo, chứng cứ hết hiệu lực và tệp không có quyền xem hiển thị riêng. Để trạng thái tại trường và tệp tương ứng, thay cho điểm hoàn thiện tổng hợp.
- **768 và 390 px.** Xếp form trước minh chứng của nhóm đang mở. Đặt liên kết đến minh chứng ngay cạnh trường cần sửa. Tiêu đề trường và lỗi đọc được khi zoom và khi dùng bàn phím.
- **Thử wireframe.** Dùng một hợp đồng thiếu ngày nghiệm thu và một chứng chỉ hết hạn. Người dùng tìm đúng minh chứng, lưu nháp, xác nhận phiên bản rồi kiểm bản AI đang dùng ở Không gian. Thử thêm một tài liệu không có quyền xem và ca lưu lỗi để kiểm còn giữ nội dung vừa nhập.

[Ảnh đối chiếu mẫu định danh và nhóm thông tin](../../../plan-bo-cuc-dashboard.md#hồ-sơ-và-tổ-chức)

## Luồng lưu và xác nhận

1. Mở hồ sơ hiện có. Giữ tên, lĩnh vực quan tâm, doanh thu khai báo, hợp đồng và ghi chú như dữ liệu bước đầu. Khi tách trường có cấu trúc cần cho người dùng đối chiếu bản nháp.
2. Khi lưu, phân biệt **đã khai báo**, **đã xác minh**, **cần bổ sung** và **hết hiệu lực**. Lưu nguồn, kỳ, hiệu lực và người xác nhận theo mỗi chứng cứ. Chứng cứ làm căn cứ xác nhận chỉ dùng trong phạm vi được duyệt. Một hồ sơ có thể đủ để sàng lọc sơ bộ và vẫn thiếu dữ liệu để ra quyết định.
3. Khi kích hoạt bản hồ sơ, Không gian dự thầu tải phiên bản đã chọn và tạo nhiều phương án trên cùng tập HSMT. Thay đổi đầu vào phải cho biết gợi ý nào cần tính lại. Khi thiếu dữ liệu thiết yếu, hiện câu hỏi cụ thể hoặc phương án giữ theo dõi. Có thể so nhiều kịch bản giới hạn thời gian/vốn mà vẫn truy được bộ đầu vào đã dùng.
4. AI chỉ đọc phần hồ sơ được cấp quyền cho nhiệm vụ cụ thể. Phân tầng dữ liệu doanh nghiệp riêng và thông tin tổ chức công khai. Mỗi lần duyệt giữ tham chiếu đến chứng cứ đã dùng, kể cả khi một chứng cứ hết hiệu lực hoặc được thay thế về sau.

## Ca nghiệm thu

- Đổi lĩnh vực hoặc giới hạn địa bàn làm đổi tập ưu tiên, có lý do đối chiếu được.
- Hợp đồng đủ giá trị nhưng khác phạm vi không tự chuyển sang “Đáp ứng”.
- Hai kịch bản thay đổi giờ hoặc vốn cho phương án khác nhau khi có căn cứ. Khi chỉ có một ứng viên khả thi, hiển thị kết quả thực và phương án theo dõi nếu hữu ích.
- Chứng chỉ hết hạn và tài liệu không có quyền xem được phân biệt. Hồ sơ của đội khác không xuất hiện trong truy vấn, báo cáo hoặc đầu ra của AI.
- Gợi ý và quyết định đều mở lại được phiên bản hồ sơ cùng căn cứ phù hợp quyền.

[Không gian dự thầu](../khong-gian-du-thau/plan-khong-gian-du-thau.md) · [Kế hoạch nền](../../../../docs/personal/ke-hoach-tai-thiet-bidsphere.md)

## Nối với hồ sơ tổ chức công khai

- Trên đầu bản hồ sơ giữ tên doanh nghiệp, phiên bản nội bộ, hiệu lực và người xác nhận. Nếu có MST đã xác minh, đặt liên kết **Xem thông tin công khai** ở vùng phụ. Hồ sơ công khai có phạm vi và nguồn riêng. Form 60/40 tiếp tục đặt minh chứng nội bộ bên phải nhóm đang sửa.
- Nếu hỗ trợ gắn hợp đồng từ lịch sử công khai, mở danh sách chọn ở cột minh chứng. Sau khi chọn, hiện trường có nguồn, trường do đội bổ sung và bước xác nhận phạm vi sử dụng. Tài liệu gốc và bản nội bộ vẫn có quyền riêng.
- Thử cùng tên doanh nghiệp khác MST và dữ liệu lịch sử có vai trò liên danh. Người dùng kiểm đúng tổ chức, gắn tham chiếu vào bản nháp và xác nhận quyền AI đọc. [Plan tổ chức](../phan-tich-to-chuc/plan-phan-tich-to-chuc.md)

## Đã chạy trên API hiện có

Bố cục 60/40 đặt thông tin và giá trị khai báo bên trái, ghi chú minh chứng bên phải. Tablet và mobile đọc form trước. Doanh thu bằng 0 và doanh thu chưa khai có thể phân biệt ngay trong form. Ca lưu gửi revision hiện tại, giữ bản sửa khi API trả 409 và yêu cầu xác nhận trước khi bỏ nội dung để tải lại. Thử tải lại sau khi lưu để kiểm dữ liệu còn nguyên. Tệp minh chứng và hiệu lực từng mục đã có API, xem phần ngay dưới. Phiên bản được chọn để tạo gợi ý cần hợp đồng riêng.

### API minh chứng · 26/12/2026

Backend lưu báo cáo tài chính từng năm, hợp đồng tương tự và chứng chỉ nhân sự, mỗi giấy có tệp, người xác nhận và một trong các trạng thái **đã khai báo**, **đã xác minh**, **cần bổ sung**, **hết hiệu lực**, **ngừng dùng**. Khối minh chứng 40% của trang này chưa nối với API. [Trường dữ liệu, ví dụ khi có, trống, lỗi và cách tính](../../../../docs/minh-chung.md)

## Đề xuất giao diện và biểu đồ · 25/12/2026

**Người phụ trách hồ sơ** cần biết mục nào thiếu để rà gói đang chọn và mục nào cần cập nhật.

- **Bố cục.** Đưa tóm tắt tài chính, hợp đồng và nhân sự lên trên form. Với dữ liệu hiện có, tách **Đã khai** và **Chưa khai**; giữ riêng số 0 và giá trị bỏ trống. Hiện kỳ, đơn vị và ghi chú minh chứng cùng nhóm tương ứng.
- **Biểu đồ có điều kiện.** Khi có minh chứng cấu trúc, thêm thanh tiến độ có mẫu số theo nhóm điều kiện đang rà. Dải thời gian hết hiệu lực dùng ngày chứng từ và chỉ hiện cho giấy tờ có ngày xác minh. Xu hướng doanh thu dùng cột theo năm tài chính khi đã lưu nhiều năm cùng đơn vị, kèm dòng nguồn.
- **Nghiệm thu.** Người dùng mở từ điều kiện thiếu về đúng mục hồ sơ khi liên kết đã có, biết trường nào cần điền và phân biệt chứng từ thiếu với doanh thu bằng 0. Giữ ca xung đột revision 409 và tải lại sau lưu.

### Đã triển khai sau review

Có tóm tắt doanh thu, hợp đồng và nhân sự trên form, điều hướng về đúng trường. Giá bằng 0 hiển thị thành 0 ₫, giá rỗng ghi Chưa khai. Kiểm giữ bản sửa sau 409 và tải lại sau lưu. Biểu đồ hiệu lực, tiến độ xác minh và doanh thu theo năm cần chứng từ cấu trúc hoặc lịch sử nhiều kỳ.

### Mật độ và cỡ chữ

Khung khai báo và khung minh chứng vẫn cạnh nhau trên desktop. Nhóm trường khai báo dùng hai cột khi đủ chỗ, nhân sự trải toàn cột. Tóm tắt và form dễ đọc hơn. Khung kết quả xếp dọc khi hẹp.
