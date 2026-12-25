# Plan Thị trường và báo cáo

**Tuyến dự kiến:** /phan-tich/thi-truong và lối xuất báo cáo từ trang có dữ liệu · **Ưu tiên:** P2 sau khi có số liệu lịch sử đủ độ phủ.

Căn cứ báo cáo Premium mục 4.8–4.9 và 5.1. Có quan sát được bề mặt thị trường/biểu đồ và nút báo cáo, còn biểu đồ khóa và mẫu PDF trả phí chưa được kiểm thử. [Báo cáo Premium](<../../../../docs/personal/Báo cáo chuyên sâu Premium DauThau.docx>)

1. **Thị trường:** cho chọn ngành, tỉnh, kỳ và hình thức. Hiện xu hướng theo tháng hoặc quý, số gói, số gói có kết quả, giá trị mời/trúng và các bên mời nổi bật nếu đủ dữ liệu. Ghi rõ kỳ, loại bản ghi, tỷ lệ có dữ liệu, mẫu số và lúc lấy. So với kỳ liền trước cùng độ dài và độ phủ đủ. Từ một điểm trên biểu đồ, mở đúng danh sách gói của tập đang so.
2. **Báo cáo:** từ tổ chức, thị trường hoặc giá tham chiếu, chọn phạm vi và nội dung, xem trước, duyệt rồi mới xuất Excel/PDF. Báo cáo giữ phiên bản chỉ số, tập dữ liệu, quyền và đường dẫn chứng cứ. AI viết phần tóm tắt có nguồn từ kết quả đã tính. Người dùng có thể đọc bản nháp và sửa trước khi phát hành.
3. **Dữ liệu lịch sử:** đưa vào theo từng nguồn và khoảng thời gian có căn cứ. Ghép trùng mã và phiên bản, công bố đoạn thời gian thiếu cùng với chỉ số. Khi một gói thuộc nhiều nhóm, tổng hợp theo mã duy nhất ở cấp thị trường.

## Bố cục từ xu hướng đến gói và báo cáo

```text
Thị trường                              [Xem trước báo cáo]
[Kỳ] [Nhóm ngành] [Tỉnh] [Hình thức] [Tháng | Quý]
[Số mã duy nhất] [Có kết quả / tổng] [Độ phủ và thời điểm]
[Xu hướng số gói theo kỳ · chiếm toàn chiều rộng]
┌────────────────────────────────┬───────────────────────────┐
│ 60% · Cơ cấu theo phân ngành   │ 40% · Bên mời nổi bật     │
│ Thanh ngang · xem nhóm đã chọn │ Bảng xếp theo chỉ số chọn │
└────────────────────────────────┴───────────────────────────┘
[Bảng gói của điểm/nhóm đang chọn · mã, ngày, giá, nguồn]

Xem trước báo cáo     [Tóm tắt] [Chỉ số] [Danh sách nguồn]
[Phạm vi snapshot · ngày chốt · quyền] → [Xuất Excel/PDF]
```

- **Điểm vào.** Khi đi từ một ngành hoặc tổ chức, hiện lựa chọn đó trong bộ lọc và cho xóa để xem toàn tập. Chọn cột thời gian hoặc thanh ngành để lọc bảng gói phía dưới. Hiện nhãn phạm vi và nút bỏ lựa chọn ngay đầu bảng. Quay lại từ chi tiết giữ kỳ và nhóm đã chọn.
- **IDV.** Dùng cột theo tháng/quý với trục gốc 0 cho số gói. Nếu xem tiền, đổi chỉ số và đơn vị hoặc dùng biểu đồ riêng cùng kỳ. Kỳ chưa kết thúc có nhãn, kỳ mất dữ liệu có khoảng trống. Cơ cấu theo ngành dùng thanh ngang. Nếu một mã có nhiều nhãn, ghi rõ một mã có thể xuất hiện ở nhiều thanh; tổng thị trường vẫn tính theo mã duy nhất. Khi chọn giá trị trúng, ghi số gói có giá hợp lệ trên tổng và cách tính.
- **768 và 390 px.** Bộ lọc, xu hướng, cơ cấu, bên mời, rồi bảng nguồn. Thanh trạng thái lựa chọn nằm cùng bảng. Bản xem trước ghi phiên bản chỉ số, thời điểm chốt và phạm vi ở đầu để người duyệt phát hiện đổi kỳ trước khi xuất.
- **Thử wireframe.** Chọn quý chưa kết thúc và một ngành có gói mang hai nhãn. Người dùng đọc đúng tổng, mở tập gói, xác nhận số trong bản xem trước khớp bảng. Thử kỳ ngoài độ phủ và ca xuất lỗi để kiểm vẫn tải lại được bản xem trước.

[Ảnh đối chiếu thống kê ngành và chuỗi thời gian](../../../plan-bo-cuc-dashboard.md#thị-trường-và-báo-cáo)

**Nghiệm thu:** so hai kỳ tương đương, hiển thị rõ kỳ chưa kết thúc, không cộng lặp gói có nhiều nhãn hoặc giá liên danh theo từng thành viên. Một ca thiếu dữ liệu cần hiện trạng thái đúng. Số, bộ lọc và nguồn trong tệp xuất khớp với snapshot đã xem trước. Kiểm quyền cả khi tạo và tải lại tệp.

## Hai lối vào cùng màn báo cáo

```text
Báo cáo    [Theo tổ chức | Theo tập dữ liệu]
[Đối tượng hoặc bộ lọc hiện hành] [Kỳ] [Nội dung được xuất]
[65% Xem trước các trang và số liệu] [35% Phạm vi, nguồn và quyền]
[Giữ snapshot]                                     [Xuất]
```

- **Theo tổ chức** nhận sẵn MST và vai trò khi đi từ hồ sơ, hoặc yêu cầu chọn rồi mới hiện xem trước. **Theo tập dữ liệu** nhận bộ lọc khi đi từ thị trường/giá, hoặc mở lựa chọn nguồn, cột và kỳ. Khi đổi phạm vi hiện trạng thái cần cập nhật xem trước. Kiểm quyền xuất trên snapshot đã duyệt, kể cả lần tải lại.
- Trang Thị trường thêm mục **Cách tính và độ phủ** gần chỉ số hoặc bảng, giải thích định nghĩa, ngày chốt và phần thiếu. Lối vào từ Y tế khóa nhãn ngành theo lựa chọn lúc mở và cho thay dần ngay trên trang. Nội dung hướng dẫn ưu tiên đúng ngữ cảnh của chỉ số.
- Thử hai lối vào cho kết quả khác phạm vi dễ nhận ra. Tại 390 px, phần phạm vi xuất hiện trước bản xem trước. Nếu tải bản xem trước lỗi hoặc thiếu quyền, vẫn thấy bộ lọc và hành động phù hợp.

## Bản frontend triển khai · 25/12/2026

Tuyến `/phan-tich/thi-truong`. Kỳ tháng/quý, loại hình và các bộ lọc đọc từ kho có bản lưu. Thanh kỳ lọc đúng bảng, xem trước, xuất CSV và in PDF từ cùng tập. Giữ snapshot lâu dài, xuất XLSX và phân quyền cần phần máy chủ.

## Đề xuất giao diện và biểu đồ · 25/12/2026

**Trưởng nhóm kinh doanh** cần biết cơ hội mua sắm đang dịch chuyển theo ngành, địa bàn và kỳ ra sao để chọn phạm vi theo dõi.

- **Bố cục.** Đưa kỳ, ngành, địa bàn và phạm vi dữ liệu lên đầu. Dành vùng lớn nhất cho một chỉ số chính; bên dưới là cơ cấu và bảng nguồn. Snapshot đã kiểm chỉ có 21 mã đăng trong 24–25/12/2026, thuộc một tháng. Với dữ liệu đó, đề xuất tóm tắt số mã và ngày đăng, kèm thanh cơ cấu lĩnh vực có thể lọc bảng.
- **Biểu đồ khi có lịch sử.** Dùng đường gấp khúc cho diễn biến số mã theo tháng/quý khi có từ bốn kỳ quan sát so sánh được. Dùng cột gốc 0 để đọc quy mô từng kỳ, hoặc chuyển giữa cột và đường bằng cùng chỉ số. Tách số gói, tổng giá gói và tổng giá trúng thành biểu đồ hoặc chế độ riêng. Bấm điểm/kỳ để lọc bảng; khi có đủ dữ liệu vùng và ngành, thử ma trận ngành × kỳ hoặc thanh xếp hạng địa bàn.
- **Mở rộng vĩ mô.** Thử vùng tham chiếu trong trang này cho CPI, chỉ số sản xuất hoặc chỉ số giá hàng hóa khi đã chọn nguồn, tần suất, năm gốc và chính sách hiệu chỉnh. Mỗi chuỗi có biểu đồ riêng hoặc xếp thẳng hàng theo kỳ với số gói. Ghi rõ mức chỉ số, thay đổi theo tháng hoặc cùng kỳ. Nếu dùng chung gốc 100 để so diễn biến, ghi kỳ gốc và cho xem giá trị gốc. Các chuỗi dùng để đọc bối cảnh; kết luận về tác động cần phân tích riêng.
- **Nghiệm thu.** Thử dữ liệu một kỳ, kỳ thiếu, kỳ có 0 xác nhận và kỳ đang mở. Chọn kỳ rồi đối chiếu KPI, bảng, CSV và bản xem trước. Thử hai chỉ số có độ phủ giá khác nhau và kiểm mỗi biểu đồ hiển thị đúng số mẫu.

### Đã triển khai sau review

Với snapshot một kỳ, màn dùng số mã, ngày đăng và cơ cấu lĩnh vực. Khi có nhiều kỳ quan sát dùng cột gốc 0, ghi rõ kỳ vắng bản ghi chưa xác định độ phủ. Chọn kỳ hoặc lĩnh vực cập nhật KPI, bảng, xem trước và CSV. Đường xu hướng nhiều kỳ và khu vĩ mô chờ chuỗi có độ phủ kiểm được.

### Chữ và mật độ theo phản hồi của Khoa

Trang dùng hết chiều rộng nội dung có sẵn. Ở màn rộng, cơ cấu và bảng nguồn đặt cạnh nhau, bảng có phần rộng hơn. Ở màn hẹp, xếp dọc và gom bộ lọc theo hai cột. Tiêu đề khối 21 px, chữ bảng 15 px và ô nhập 16 px. Tách ngày và giá sang các cột giữ số nguyên dòng ở desktop. Các quy tắc chỉ áp dụng cho trang Thị trường và báo cáo.
