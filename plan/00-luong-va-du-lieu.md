# Mốc 0 · Phạm vi, luồng và căn cứ nghiệm thu

**Quyết định cần hỗ trợ.** Chuyên viên chọn hồ sơ để rà, trưởng nhóm chọn gói đáng dùng giờ và vốn, người lập giá chốt các dòng có căn cứ. Điểm vào là Tổng quan. Phiên bản, mã gói và mã dòng phải theo người dùng suốt một tác vụ. Bộ mẫu dùng ngày nghiệp vụ 26/12/2026 để các ca gần hạn chạy lại được.

## Đi ba luồng trên wireframe

Mở [wireframe cục bộ](wireframe-moc-0.html) bằng trình duyệt. Đây là bản giấy có thể bấm, dùng dữ liệu minh họa và trạng thái trong phiên. Thanh “Ca kiểm” cho đổi tình huống. Hồ sơ chung là **DEMO2-0001/01**, dòng thuốc **YT-01**. Hồ sơ đối chứng đã trúng là **DEMO2-0007/01**.

| Người thử | Đường đi và thao tác | Được coi là đạt khi |
| --- | --- | --- |
| Chuyên viên | Tổng quan → Cơ hội → mở DEMO2-0001/01 → thêm vào Quản lý dự thầu → mở hàng đợi | Thấy đúng mã/bản, hàng đợi từ rỗng thành một gói. Bấm thêm lần nữa vẫn một gói. |
| Trưởng nhóm | Cài đặt → xem hồ sơ đội → Gợi ý phù hợp → xem điều kiện và căn cứ → Danh mục dự kiến | Giải thích được gói phù hợp ở đâu, thấy lý do giữ/chờ khi thiếu chứng từ và so được giờ/vốn. |
| Người lập giá | Y tế (hoặc Hàng hóa → Y tế) → chọn YT-01 → Giá tham chiếu → Công cụ → xuất dòng duyệt | Cùng mã hàng/ĐVT từ đầu đến cuối, mở được CSV của gói; thiếu căn cứ thì dòng chờ bổ sung. |

## Sơ đồ trang và hợp đồng dữ liệu dùng để tạo mẫu

Sidebar lần lượt gồm Tổng quan, Cơ hội, Quản lý dự thầu, Danh mục dự kiến, Gợi ý phù hợp. Nhóm Phân tích gồm Tổ chức, Thị trường, Báo cáo, Giá tham chiếu. Nhóm Chuyên ngành gồm Y tế, Hàng hóa, Đấu giá, Công cụ. Cài đặt và tài khoản nằm dưới cùng. Theo dõi chuyển sang chuông. Xây lắp & Hạ tầng còn ở danh sách mở rộng. Bảng sau quy định trường và quan hệ cần có trong SQLite trước khi sinh dữ liệu.

| Nơi làm việc | Đầu vào và quan hệ bắt buộc | Tình huống và phép thử |
| --- | --- | --- |
| Tổng quan | Ngày đăng/đóng, ngành, mã riêng và phiên bản, gợi ý của đội | Đếm theo mã, mở đúng danh sách; kỳ rỗng trả 0. |
| Cơ hội và chi tiết | Gói → phiên bản → nội dung HSMT, điều kiện, dòng hàng | Mở bản 01 và bản cũ theo mã; tệp tải được ghi đúng bản. |
| Quản lý dự thầu | Đội → quyết định/hạn và giờ/vốn của gói; gợi ý theo cùng hồ sơ | Thử rỗng, thêm trùng và danh sách dài. Hai khung dưới giữ kích thước; ở mobile xếp dọc. |
| Danh mục dự kiến | Quỹ đội, gói đang mở, dự kiến giờ/vốn, minh chứng | So tổng với giới hạn, đổi chứng từ thành cần xác minh để kiểm lý do chờ. |
| Gợi ý phù hợp | Hồ sơ đội → ngành/địa bàn/doanh thu → điều kiện, lý do và nguồn | Kiểm một ca khớp, một ca thiếu và một ca khác ngành. |
| Cài đặt, tài khoản và chuông | Đội/cá nhân, kho hàng, chứng từ/hiệu lực, hạn gói và hạn cọc | Mở hồ sơ mặc định; từ thông báo truy đúng đối tượng. |
| Tổ chức | Tổ chức → vai trò bên mời/chủ đầu tư/nhà thầu → lần dự và kết quả | So hai đơn vị cùng kỳ, trả trống khi chưa dự. |
| Thị trường | Ngành → gói → quý, tổng giá, số ứng viên | Mở nhóm theo quý về Cơ hội, so tập mã, kiểm quý rỗng. |
| Báo cáo | Định danh tổ chức, pháp lý giả lập, tỉnh, lần tham gia và giá trúng | Chọn nhà thầu của gói 0007, đối chiếu số dòng xuất. |
| Giá tham chiếu | Dòng mời → model, đơn vị, VAT, số lượng → giá trúng/dự toán, giá vốn | Cùng mã YT-01, bằng chứng giá quá thấp, khác đơn vị, thiếu VAT và không đủ mẫu. |
| Y tế | Bệnh viện → hợp đồng/lô → thuốc hoặc vật tư → SĐK, nhóm, hàm lượng, quy cách, hạn | So giá 12 tháng, kiểm khớp/khác quy cách/sai nhóm, theo dõi nhiều năm tại cùng bệnh viện. |
| Hàng hóa | Sáu ngành → model/hãng → đại lý, địa bàn, tồn kho và chứng từ | Tra theo ngành hoặc xuyên ngành, so BOM với kho và nhận diện dòng chỉ có một hãng. |
| Đấu giá | Tài sản → ảnh, quy chế, phiên cũ/mới, đơn vị, cọc, bước giá, giá so sánh | Lần từ hạn cọc về phiên; thử hết hạn, dưới 24/48 giờ, thiếu đối chứng. |
| Công cụ | BOQ và dự toán → nguồn giá → dòng duyệt; E-HSMT, E-HSDT nháp, hồ sơ đội → biểu mẫu | Mở Excel/PDF, kiểm dòng thiếu căn cứ, đọc mẫu xuất và đối chiếu cùng gói. |

## Đối chiếu plan đợt trước

| Plan đang có | Phần còn dùng | Nơi tiếp tục ở đợt hai |
| --- | --- | --- |
| plan.md gốc, bản nội bộ và kế hoạch tái thiết | Ca gói thật, benchmark A–D, quy ước trước wireframe | [Chỉ mục lần 2](../plan.md) và [proposal](../plan_proposal.md) |
| frontend/plan-bo-cuc-dashboard.md | Test responsive, trạng thái và mật độ | Sơ đồ trang trong tài liệu này |
| co-hoi, khong-gian-du-thau, ho-so-nang-luc, ho-so-lien-quan, theo-doi | Lọc và mã/bản, rà gói, chứng từ, căn cứ, lịch hoạt động | Cơ hội/Tổng quan, Quản lý/Danh mục, Cài đặt, Gợi ý và chuông |
| phan-tich-to-chuc, thi-truong-bao-cao, gia-tham-chieu | Cấp đếm, tập so sánh, nguồn và ngoại lệ | Tổ chức, Thị trường, Báo cáo riêng và Giá tham chiếu |
| y-te, dau-gia, cong-cu và plan tính năng nâng cao | Ca chuyên ngành, bộ lọc và tệp đầu vào | [Y tế/Hàng hóa, Đấu giá và Công cụ](03-chuyen-nganh-va-cong-cu.md) |

Giữ plan trang bên cạnh mã của phiên bản đang chạy để bảo toàn tiêu chí và kết quả kiểm cũ. Khi đổi trang, cập nhật tại chỗ theo bảng trên. Đợt này có thể tạo dữ liệu kiểm trên cả hai phương án menu vì cả hai dùng cùng định danh.

## Kết quả duyệt ngày 26/12/2026

Khoa đã chốt wireframe cho mốc 0 sau khi xem bản bấm thử. Hai khung ở Tổng quan phục vụ thử đường đi. Khi triển khai trang thật ở mốc 3, phải có số HSMT mới theo kỳ, gợi ý theo hồ sơ đội, Y tế và các khối thị trường trên cùng trang theo [plan dashboard](02-dashboard-va-phan-tich.md). Mỗi chỉ số phải mở được đúng tập bản ghi tương ứng.

Đã đi đủ ba luồng bằng Chrome ở 1440 và 390 px, kiểm thêm trùng, đối chiếu điều kiện NL01, vốn/giờ, giá tham chiếu và nội dung CSV tải xuống. Ca thiếu minh chứng chuyển sang chờ, ca rỗng hiện đường đi tiếp, danh sách dài cuộn trong khung. Cả hai kích thước đều vừa chiều rộng và không có lỗi JavaScript. Đây là kiểm thao tác nội bộ; thử với chuyên viên nghiệp vụ thuộc đợt đánh giá sản phẩm.
