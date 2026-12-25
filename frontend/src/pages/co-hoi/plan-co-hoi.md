# Plan trang Cơ hội

Cơ hội giúp chuyên viên tìm gói có bản lưu, đọc thông báo và quyết định đưa gói vào rà soát. Plan này áp dụng cho **Cơ hội** và **Chi tiết thông báo**. Khi chỉnh trang, cập nhật plan này cùng mã. Khi đổi vai trò trang, luồng chung hoặc tiêu chí nghiệm thu, cập nhật cả kế hoạch tái thiết.

[Tài liệu nền](../../../../docs/personal/ke-hoach-tai-thiet-bidsphere.md) · [IDV, mục 1–6](../../../../docs/personal/dashboard-visualization.md) · [Chuẩn frontend](../../../../docs/personal/DESIGN.md)

## Cơ hội · /co-hoi

Trình tự đọc theo IDV là **định phạm vi → xem tổng quan → chọn nhóm → đọc danh sách và chi tiết**. Hai biểu đồ hiển thị sẵn dưới bộ lọc. Lối **Đến danh sách** nằm ngay tại bộ lọc để người đã biết mã gói có thể đi thẳng tới bảng.

```text
┌─────────────────────────────────────────────────────────────┐
│ Tìm mã hoặc tên       Lĩnh vực       Hạn nộp       Tài liệu │
│ Lọc thêm                                     Đến danh sách │
├──────────────────────────────┬──────────────────────────────┤
│ Thông báo theo lĩnh vực      │ Tài liệu đã lưu              │
│ Hàng hóa        ██████   8   │ |████|████████████████████|  │
│ Tư vấn          ████     6   │ Có trích đoạn   3 · 14,3%    │
│                 0 ── số mã   │ Chỉ có tệp     18 · 85,7%    │
├──────────────────────────────┴──────────────────────────────┤
│ Danh sách · Tổng kết quả · Phạm vi ngày đăng                │
│ Tên/mã và phiên bản      Hạn       Giá      Tài liệu        │
│ …                                              Phân trang │
└─────────────────────────────────────────────────────────────┘
Số trong phác họa là ví dụ bố cục.
```

| Khối | Quy tắc trực quan và tương tác |
| --- | --- |
| **Lĩnh vực** | Thanh ngang bắt đầu từ 0, có tên và số ở cuối từng dòng. Giữ thang theo nhóm lớn nhất qua các trang lĩnh vực. Khi đang lọc lĩnh vực, giữ số của các lựa chọn thay thế và ghi rõ phạm vi trước bộ lọc đó. Bấm dòng để chọn/bỏ, đồng bộ ô lọc và về trang đầu của bảng. |
| **Tài liệu** | Thanh 100% và hai dòng có nhãn, số, tỷ lệ. Có trích đoạn được xếp trước, còn lại là chỉ có tệp. Mẫu số là số mã sau các bộ lọc còn lại và trước khi lọc tài liệu. Bấm dòng để chọn/bỏ. Mẫu số 0 hiển thị trạng thái rỗng. |
| **Danh sách** | Mỗi mã dùng một bản lưu đại diện. Tổng và kỳ là toàn bộ tập khớp bộ lọc, kể cả trang chưa mở. Bấm tên mở đúng mã/bản. Quay lại giữ truy vấn, trang, vị trí cuộn và focus. |

Chiều dài thanh mã hóa số lượng hoặc tỷ lệ. Có nhãn trạng thái và focus bàn phím để nhận diện lựa chọn bằng chữ. Trên màn hẹp, biểu đồ xếp dọc. Khi API lỗi có thử lại. Khi tập sau lọc rỗng, giữ các nhóm thay thế nếu API còn trả số để người dùng mở rộng kết quả.

## Chi tiết thông báo · /co-hoi/:code/:version

Đầu trang nhận diện gói, nguồn và hành động. Nội dung chính có **một hàng với hai cột bằng nhau**, mỗi cột là một luồng đọc độc lập. Cột trái mô tả thông báo và diễn biến. Cột phải tập hợp tài liệu nguồn và kết quả. Từ 850 px trở xuống, xếp cột trái trước cột phải theo cùng thứ tự đọc và focus.

```text
               Về danh sách
┌─────────────────────────────────────────────────────────────┐
│ Tên gói · Mã · Phiên bản                                   │
│ Xem tài liệu         Đưa vào rà soát         Mua Sắm Công  │
├──────────────────────────────┬──────────────────────────────┤
│ Cột trái                     │ Cột phải                     │
│ Thông tin gói                │ Hồ sơ và tài liệu            │
│ Hạn · Giá · Phương thức      │ Trích đoạn · Tệp đã lưu      │
│ Bên mời · Chủ đầu tư         │ Mở căn cứ · Lịch sử bản lưu  │
│ Địa bàn · KHLCNT             │                              │
│                              │                              │
│ Các mốc của gói thầu         │ Kết quả lựa chọn nhà thầu    │
│ Các mốc theo thứ tự thời gian│ Trạng thái · Nhà thầu · Giá  │
│ Giờ Việt Nam                 │ So giá khi cùng phạm vi     │
│                              │ Trích quyết định · Trang gốc│
└──────────────────────────────┴──────────────────────────────┘
               Thời điểm lưu bản đang xem
```

- **Thông tin gói.** Đặt hạn, giá và cách tham dự trước metadata. Mã tổ chức dẫn về bộ lọc ở danh sách. Có mã KHLCNT thì mở được nhóm gói đã lưu liên quan.
- **Hồ sơ và tài liệu.** Hiện nội dung hoặc tệp có bản lưu, ghi đúng loại và phiên bản. Nút “Xem tài liệu” cuộn và chuyển focus tới vùng này. Lịch sử phiên bản hiển thị ngay trong cùng khối khi có ít nhất hai bản lưu.
- **Các mốc.** Xếp theo thời gian, phân biệt lịch dự kiến với mốc đã ghi nhận. Dùng giờ Việt Nam.
- **Kết quả.** Tách giá gói và giá trúng. Hai thanh chỉ xuất hiện khi có cả hai giá cùng đơn vị, cùng phạm vi một gói và chưa ghi nhận hủy kết quả. Nếu bản lưu thiếu kết quả, dùng một dòng trạng thái. Trường trích quyết định dẫn đúng tệp và trang.

## Mã và nghiệm thu

Plan và mã riêng của Cơ hội nằm cùng thư mục này. Shell, tuyến, token và định dạng tiền/ngày dùng chung thuộc cấp ứng dụng. Nguồn dữ liệu là API bản lưu hiện có.

- Desktop 1440 px thấy biểu đồ trước bảng và một hàng hai cột bằng nhau trong chi tiết. Tài liệu dài chỉ đẩy các mục bên dưới trong cột phải. Tablet 768 px và mobile 390 px đọc đúng thứ tự, không tràn ngang.
- Lọc từ mỗi biểu đồ bằng bàn phím hoặc chuột. Kiểm tổng, tỷ lệ, trạng thái lọc và tập kết quả. Mở bản lưu, trang trích dẫn và lịch sử. Kiểm khôi phục vị trí khi quay lại.
- Thử tập rỗng, lỗi, một mã và nhiều trang. Kiểm gói chỉ có quyết định và gói có trích đoạn, theme sáng/tối, focus và đường dẫn sâu vào tài liệu.

## Mở rộng đề xuất từ ảnh 1

- **Điểm vào.** Giữ bộ lọc → biểu đồ → bảng ở trang Cơ hội. Đặt lối **Gói sắp mời** và **Kết quả đấu thầu** cạnh tiêu đề hoặc trong nhóm thu gọn khi các màn đó sẵn sàng. **Chỉ định thầu** ở bộ lọc hình thức; **ODA/quốc tế** ở bộ lọc phạm vi/nguồn vốn, hiện khi có dữ liệu đã chuẩn hóa. Lưu bộ lọc hiện hành dẫn sang Theo dõi kèm bản xem trước.
- **Chi tiết 50/50.** Bổ sung khối **Hồ sơ liên quan** ở cuối cột thông tin, sau các mốc. Mỗi dòng có loại (Dự án, KHLCNT, gói kế hoạch, Sơ tuyển), mã và nguồn liên kết. Ở cột tài liệu/kết quả, thêm lối **Xem mở thầu** và **Xem kết quả lựa chọn** khi đã xác minh tương ứng. Khi thu hẹp, thứ tự theo cột trái rồi phải. Mở liên kết rồi quay lại giữ đúng bản thông báo và vùng đang xem.
- **Duyệt.** Thử mở từ một mã có cả KHLCNT và kết quả, rồi thử mã chỉ lưu quyết định. Tên nhóm tài liệu, hạn và mã vẫn thấy trong danh sách. Hai chế độ kết quả dùng các nhãn ngày/giá riêng. [Plan Hồ sơ liên quan](../ho-so-lien-quan/plan-ho-so-lien-quan.md)

### Đối chiếu thông báo cùng kế hoạch

Mở nhóm thông báo cùng KHLCNT từ Chi tiết. Hiện mã/bản đang xem và mở đúng bản của thông báo khác. Phép thử dùng cùng một mã KHLCNT có hai thông báo, kiểm nhãn **Đang xem** và lối về danh sách đã lọc kế hoạch.

Cơ hội có lối lưu tìm kiếm vào Theo dõi và mở Kết quả đấu thầu. Chi tiết có lối mở trang Hồ sơ liên quan, tra tổ chức theo mã/vai trò và Giá tham chiếu theo mã gói hiện tại.

## Đề xuất giao diện và biểu đồ · 25/12/2026

**Chuyên viên sàng lọc gói** cần thấy gói nào còn thời gian chuẩn bị và có hồ sơ để rà. Vòng kiểm Playwright thấy dòng gói đầu tiên ở 781 px trên desktop và đầu danh sách ở 979 px trên mobile.

- **Cơ hội.** Gom ô tìm tên/mã, **Còn hạn** và **Có trích đoạn** thành hàng lọc chính. Đưa bảng lên ngay sau bộ lọc, đặt tên gói, hạn đóng và giá gói ở vị trí dễ quét. Giữ bộ lọc nâng cao trong vùng mở rộng. Chuyển hai biểu đồ tổng quan sang khối có thể mở; dùng số đếm ngay trên lựa chọn tài liệu. Thanh lĩnh vực vẫn bấm được để lọc bảng và giữ phạm vi đếm đã ghi trong plan.
- **Biểu đồ thêm khi có tác dụng.** Thử cột số gói còn hạn theo nhóm **0–3 ngày**, **4–7 ngày**, **trên 7 ngày**, tính theo giờ Việt Nam và chỉ dùng hồ sơ có hạn xác định. Bấm cột để lọc danh sách. Hiện số hồ sơ thiếu hạn riêng.
- **Chi tiết thông báo.** Với `IB2600636833/01`, đưa **3,13 tỷ ₫**, **09:00 04/01/2027**, **bản 01** và nút **Đưa vào rà soát** lên dưới tên gói. Đặt timeline đăng, đóng, mở và đổi bản gần cụm này. Mỗi mốc mở được chứng cứ khi có. Số tiền chính xác vẫn hiện ở thông tin gói.
- **Nghiệm thu.** Ở 390 px thấy ít nhất một gói trên màn đầu của danh sách mặc định. Trên snapshot đã review, chọn **Có trích đoạn** lọc từ 21 còn 3 mã. Mở một mã từ bảng, kiểm đúng bản và thử quay lại phục hồi bộ lọc.

### Đã triển khai sau review

Ô tìm, hạn và tài liệu ở hàng chính. Lĩnh vực và các tiêu chí còn lại trong Lọc thêm. Tổng quan mặc định gập và vẫn lọc bảng qua biểu đồ. Chi tiết đưa giá gọn và hạn lên đầu, giữ giá đầy đủ và liên kết các bản lưu khi có lịch sử. Chrome trên snapshot thật đo dòng đầu ở 515/545/513 px tương ứng 1440/768/390 px. Lọc trích đoạn từ 21 còn 3 mã. Cột nhóm hạn cần phép đếm theo toàn tập sau lọc và ca đối chiếu trước khi bật.

### Mật độ và cỡ chữ

Danh sách và chi tiết dùng hết chiều rộng nội dung. Tăng chữ bảng, nhãn lọc và số hạn/giá. Hai cột chi tiết giữ logic đọc tài liệu hiện có. Khung kết quả xếp dọc khi hẹp.
