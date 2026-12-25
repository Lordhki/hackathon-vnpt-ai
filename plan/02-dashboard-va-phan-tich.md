# Dashboard, hồ sơ dự thầu và phân tích

[Plan tổng](../plan.md) · Điều kiện bắt đầu FE là dữ liệu và API tương ứng đã đạt [mốc backend](01-du-lieu-backend-ai.md). Tên đề xuất cho **Không gian dự thầu** là **Quản lý dự thầu**, tên đề xuất cho **Hồ sơ liên quan** là **Gợi ý phù hợp**.

**Tiến độ 26/12/2026.** Trang đầu và mục Tổng quan trên sidebar đã chạy với dữ liệu của mốc 2. Nhấn số hoặc nhóm trên biểu đồ để mở danh sách nguồn ngay trong trang. Các ô dưới đây tiếp tục là phạm vi của mốc 3. Lượt sau bắt đầu với Cơ hội, rồi nối các màn vào điều hướng khi từng luồng sẵn sàng. [Plan và phép thử Tổng quan](../frontend/src/pages/tong-quan/plan-tong-quan.md)

## Điều hướng và cách đọc

- [ ] Sắp cụm đầu thành **Tổng quan → Cơ hội → Quản lý dự thầu → Danh mục dự kiến → Gợi ý phù hợp**. Cụm **Phân tích** gồm Tổ chức, Thị trường, Báo cáo và Giá tham chiếu. Cụm **Chuyên ngành** có Y tế, Hàng hóa, Đấu giá và tab Công cụ. Bỏ chữ “công cụ” ở tên nhóm. Cuối sidebar là Cài đặt rồi avatar và tên tài khoản demo. Đặt chuông ở góc trên phải. Kiểm từng liên kết ở desktop và menu mobile. [Nguồn](../prompts.md#L10-L27) · [Chuyên ngành](../prompts.md#L40-L44)
- [ ] Bố trí hàng với khung chữ nhật 2–3 cột khi phù hợp, ưu tiên câu hỏi nghiệp vụ ở đầu khung. Viết đoạn mô tả đủ ngữ cảnh dưới tiêu đề ở Cơ hội, Quản lý dự thầu, Danh mục dự kiến, Gợi ý phù hợp và Tổ chức. Đọc thử với người mới, kiểm ở màn hẹp và khi số/tên gói dài. [Nguồn](../prompts.md#L10-L24)

## Tổng quan và Cơ hội

- [x] Tách khối tổng quan khỏi Cơ hội, đưa **Tổng quan** thành trang đầu sau khi truy cập. Cho biết có bao nhiêu HSMT mới theo kỳ, bao nhiêu gói phù hợp hồ sơ hiện tại và hoạt động Y tế. Tóm lược các phân hệ còn lại bằng số/biểu đồ kinh tế gọn theo hàng. Mỗi khối có khoảng thời gian/phạm vi và mở được tập bản ghi tạo ra con số. [Nguồn](../prompts.md#L10)
- [ ] Cơ hội dành cho tìm HSMT. Thu hẹp thanh tìm kiếm và bộ lọc, bỏ mũi tên xổ xuống dư thừa, giữ tiêu chí đang áp dụng dễ thấy. Danh sách gồm dữ liệu thật và demo với nhãn demo nhỏ, dễ đọc. Thử tìm một mã thật và một mã demo, mở rồi quay về đúng kết quả. [Nguồn](../prompts.md#L11-L12)
- [ ] Nhấn một HSMT demo mở đúng chi tiết theo phiên bản. Chia thông tin, điều kiện, hạng mục và thời hạn thành các khung gọn 2–3 cột. Gom thao tác tài liệu còn **Tải hồ sơ** và **Mở Mua sắm công**. Demo trỏ tới trang chủ MSC, gói thật dùng nguồn chính thức khi có. Dọn nút xem tài liệu/bản lưu/tệp nguồn, link và mũi tên trùng. Kiểm tệp tải mở được và đúng mã. [Nguồn](../prompts.md#L12-L13)
- [ ] Bố trí hành động **Thêm vào Quản lý dự thầu** tại danh sách Cơ hội để chi tiết vẫn gọn. Thêm một gói, quay lại và kiểm hàng đợi cùng chuông chỉ ghi nhận một lần. [Nguồn](../prompts.md#L13-L14)

## Quản lý dự thầu, Danh mục dự kiến và tài khoản

- [ ] Dựng hàng dưới của **Quản lý dự thầu** thành hai khung. Khung trái nền đậm hơn nền trang, giữ kích thước khi rỗng và khi có gói được thêm từ Cơ hội. Khung phải hiện gợi ý từ bộ 150 mẫu đầu, mỗi thẻ có tên/mã, giá, hạn và lý do phù hợp ngắn. Có lối mở chi tiết tại Gợi ý phù hợp. [Nguồn](../prompts.md#L14-L15) · [Liên kết gợi ý](../prompts.md#L20)
- [ ] Hàng trên gồm đúng hai biểu đồ ứng với hai danh sách bên dưới. Đề xuất bên trái là giá trị gói đang theo theo tuần đóng thầu, bên phải là tổng giá trị gợi ý theo mức phù hợp. Bấm nhóm để đối chiếu các gói góp số. Khống chế chiều cao và cuộn trong khung khi danh sách dài. Kiểm rỗng, 1 và nhiều gói ở desktop mà vẫn thấy hai hàng. [Nguồn](../prompts.md#L15)
- [ ] Bỏ nút Danh mục dự kiến ở trang cũ, mở **Danh mục dự kiến** bằng tab riêng. Dùng đầu vào demo và dịch vụ BidTwin đã kiểm, cho thay đổi ngân sách/giờ, chạy mô phỏng và hiển thị gói chọn/loại, lý do, vốn/giờ dùng, giá trị và chênh lệch với baseline theo hàng/khung. Ghi mô hình hoặc thuật toán thực chạy, phần AI giải thích, cùng chất lượng đầu ra. Thử ca đủ, thiếu nguồn lực và thay đổi minh chứng. [Nguồn](../prompts.md#L16-L17)
- [ ] Chuyển **Hồ sơ năng lực** vào **Cài đặt** cuối sidebar như hồ sơ người dùng cá nhân hoặc đội. Bố trí nhóm ngành, địa bàn, nguồn lực và minh chứng theo khung. Cài sẵn một hồ sơ demo đủ để có gợi ý ngay lần đầu, hiển thị avatar/tên demo phía dưới Cài đặt. Đổi một trường, lưu và mở gợi ý để kiểm tác động. [Nguồn](../prompts.md#L18-L19)
- [ ] Thay danh sách Hồ sơ liên quan bằng kết quả gợi ý của chính dịch vụ cấp cho Quản lý dự thầu. Có bộ lọc gọn dưới mô tả. Mở từ khung phải phải tới đúng gợi ý. Thể hiện theo từng khung điều kiện gói, năng lực tương ứng, điểm mạnh/yếu và căn cứ để đánh giá cơ hội thắng. Dùng kết quả demo có nhãn khi model chưa sẵn sàng. Thử đổi hồ sơ, lọc hết kết quả và truy ngược về HSMT. [Nguồn](../prompts.md#L20-L21)
- [ ] Gỡ tab **Theo dõi**, mở hoạt động toàn platform bằng chuông. Cho xem gói vừa thêm, số HSMT mới theo ngày, gói sắp hết hạn, số gợi ý hấp dẫn, hạn giấy phép/hạn cọc và sự kiện từ các trang chuyên ngành. Thử chuỗi sự kiện demo, đọc thông báo và mở đúng đối tượng. [Nguồn](../prompts.md#L22)

## Tổ chức, Thị trường và Báo cáo

- [ ] **Tổ chức** cho so nhà thầu/tổ chức trong demo. Backend tính giá trị và số gói tham dự/trúng, tỷ lệ trúng, hoạt động theo kỳ/địa bàn và mức cạnh tranh. Ghi công thức, vai trò, mẫu số và kỳ cho từng chỉ tiêu. Chọn hai đơn vị, so theo cùng tập kết quả trong các khung, thử cả đơn vị thiếu lịch sử. [Nguồn](../prompts.md#L24)
- [ ] **Báo cáo** là tab mới để tra cứu nhà thầu trúng và tổ chức liên quan. Lọc riêng theo bên mời thầu/chủ đầu tư/nhà thầu/tất cả, tỉnh/thành/vùng, hoạt động gần đây hoặc N ngày, ngành và loại kết quả. Kiểm kết hợp nhiều bộ lọc và ca rỗng. [Nguồn](../prompts.md#L25)
- [ ] Chọn một đơn vị để mở báo cáo đầy đủ từ demo. Gồm tổng quan, vai trò, thông báo đã dự, gói trúng, tổng giá trị, hoạt động gần đây và thông tin pháp lý. Chọn trường đang hiển thị rồi xuất CSV. Mở lại file, so tên đơn vị, cột, số dòng, dấu tiếng Việt và tổng với màn hình. [Nguồn](../prompts.md#L26)
- [ ] Đổi **Thị trường và báo cáo** thành **Thị trường**, đặt trên Báo cáo. Trang đầu xếp khung 2–3 cột, mỗi khung một lĩnh vực liệt kê các ngành/thị trường với số HSMT hiện có. Nhấn thị trường mở báo cáo riêng, so số đếm với API cùng phạm vi. [Nguồn](../prompts.md#L27)
- [ ] Trong báo cáo thị trường, theo dõi theo quý bằng cột/đường, dùng biểu đồ tròn khi thể hiện cơ cấu; có mức cạnh tranh, xu hướng, bảng xếp hạng và HSMT mới nhất. Nhấn vào nhóm hoặc gói mở Cơ hội đúng lọc/mã rồi quay về đúng thị trường. Kiểm quý trống và nhiều quý. [Nguồn](../prompts.md#L27)

## Giá tham chiếu và giả lập giá chào

- [ ] Thay màn cũ bằng luồng **chọn tập tương tự → xem phân phối → thử giá chào**. Cho lọc lĩnh vực/địa bàn/kỳ. Hiện box plot hoặc đường phân phối, sàn–trung vị–trần, tỷ lệ giảm từ dự toán và cỡ mẫu. Vẽ xu hướng đơn giá vật tư/dịch vụ 6–12 tháng. Dùng ví dụ xây lắp TP.HCM để kiểm cách tính; các con số minh họa phải xuất phát từ tập đang chọn. [Nguồn](../prompts.md#L28)
- [ ] Bảng đối chiếu ngang có tên gói, chủ đầu tư, dự toán, giá trúng, tỷ lệ tiết kiệm và nhà thầu trúng. Có danh sách **Mẫu bị loại** kèm số thực và lý do khác ĐVT/cơ sở thuế hoặc chỉ định thầu thiếu tính cạnh tranh. Đánh cờ mức giảm bất thường (ví dụ >25%), cho người dùng chọn giữ/loại và tính lại thống kê. [Nguồn](../prompts.md#L29)
- [ ] Hỗ trợ tra theo gói hoặc đơn giá hạng mục. Dùng AI đề xuất chuẩn hóa và quy tắc kiểm quy đổi tấn/kg, bộ/cái khi biết cấu phần, tách VAT khi có thuế suất. Trình giá/đơn vị gốc cạnh giá quy đổi, tách riêng dòng thiếu căn cứ. Thử các trường hợp đổi được và không thể so. [Nguồn](../prompts.md#L29)
- [ ] Cho nhập giá vốn và kéo thanh **Mức giá dự kiến chào**. Cập nhật ngay vị trí so với lịch sử giá thắng trong khu vực, mức/xác suất cạnh tranh mô phỏng, lợi nhuận, biên lợi nhuận và cảnh báo giá thấp bất thường. Thử giá dưới vốn, hòa vốn và có lãi; so phần trăm và kết quả với phép tính tay. [Nguồn](../prompts.md#L30)
- [ ] Phân tích lịch sử để thấy khi nào chủ đầu tư thiên về giá hoặc kỹ thuật, đối thủ thường dự và khoảng giá họ chào trong địa bàn. Hiện cỡ mẫu, kỳ và căn cứ. Tổ chức các khối theo hàng. Làm bản demo trước rồi nối AI theo mốc backend. Khi thiếu điểm kỹ thuật/giá dự của đối thủ, hiển thị phần chưa đủ dữ liệu. [Nguồn](../prompts.md#L30-L31)
