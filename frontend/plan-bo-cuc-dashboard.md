# Plan bố cục dashboard BidSphere

**Bản phác để duyệt luồng và mật độ.** Kế hoạch nền giữ sitemap và phạm vi chung. Mỗi plan trang giữ bản phác, thao tác, dữ liệu và ca kiểm riêng. Thiết kế dùng shell và theme sáng/tối của BidSphere. [Kế hoạch tái thiết](../docs/personal/ke-hoach-tai-thiet-bidsphere.md) · [Chuẩn giao diện](../docs/personal/DESIGN.md) · [Tài liệu IDV](../docs/personal/dashboard-visualization.md)

Đọc [đề xuất giao diện và biểu đồ sau vòng Playwright](#đề-xuất-giao-diện-và-biểu-đồ--25122026) để xem thay đổi theo đợt và lối đến từng plan trang.

## Trang, điểm vào và thứ tự đọc

| Trang | Vào từ | Nhìn trước → thao tác → chứng cứ |
| --- | --- | --- |
| [Không gian dự thầu](src/pages/khong-gian-du-thau/plan-khong-gian-du-thau.md) | Menu chính | Hồ sơ đội đã chọn cạnh gợi ý AI (60/40) → tiếp tục rà hoặc mở gợi ý → E-HSMT đúng bản. |
| [Hồ sơ năng lực](src/pages/ho-so-nang-luc/plan-ho-so-nang-luc.md) | Menu chính hoặc phiên bản hồ sơ ở cột gợi ý | Nhóm năng lực cạnh minh chứng (60/40) → bổ sung hoặc xác nhận bản → mở gợi ý trong Không gian. |
| [Theo dõi](src/pages/theo-doi/plan-theo-doi.md) | Lưu bộ lọc từ Cơ hội, xem cảnh báo từ Không gian | Thay đổi cần xem cạnh bộ lọc đã lưu (65/35) → lọc sự kiện → mở đúng gói và hai bản. |
| [Phân tích tổ chức](src/pages/phan-tich-to-chuc/plan-phan-tich-to-chuc.md) | Bấm tổ chức từ gói hoặc Thị trường | Danh tính và vai trò → biểu đồ hoạt động → gói nguồn. So A/B bằng hai cột cùng thang khi mở rộng. |
| [Giá tham chiếu](src/pages/gia-tham-chieu/plan-gia-tham-chieu.md) | Từ gói có kết quả hoặc lối tra cứu đã duyệt | Tìm mẫu tương đương → số mẫu và dải giá → bảng giá có nguồn. |
| [Thị trường và báo cáo](src/pages/thi-truong-bao-cao/plan-thi-truong-bao-cao.md) | Từ ngành/tổ chức hoặc lối phân tích khi được duyệt | Chọn phạm vi → xu hướng và cơ cấu → danh sách gói → xem trước báo cáo trên cùng tập. |

Ba mục menu hiện tại vẫn là điểm vào giai đoạn lõi. Khoa duyệt lối vào dự kiến cho các trang nâng cao cùng wireframe.

## Điều hướng đề xuất từ tám ảnh

### Tổ chức sidebar

```text
BidSphere
  Cơ hội ▾                  Thông báo mời thầu
                              Gói sắp mời
                              Kết quả đấu thầu
  Không gian dự thầu         Việc của đội và gợi ý AI
  Hồ sơ năng lực             Dữ liệu và minh chứng của đội
  ──────────────────
  Phân tích ▸                Tổ chức, Giá tham chiếu, Thị trường
  Theo dõi                   Một lối đến hộp thông báo khi đủ luồng dùng
  ──────────────────
  Công cụ ▸                  Công cụ đã sẵn sàng, theo quyền
```

- **Giai đoạn lõi:** giữ ba mục trên cùng và Cơ hội mở mặc định. Đề xuất thêm lối **Lịch sử kết quả** trong chi tiết và vào **Theo dõi** từ Cơ hội/Không gian trước. Mở nhóm **Phân tích** khi có trang phân tích đủ dữ liệu và nhiệm vụ đã thử. Mở nhóm **Công cụ** khi có công cụ thật đầu tiên. Sơ đồ mô tả cả đích mở rộng, các mục xuất hiện theo đợt.
- **Màn rộng.** Nếu một mục vừa mở trang vừa mở nhóm, tên là liên kết và mũi tên là nút riêng. Mục con được chọn có nhãn và nền theo theme. Mở nhóm chứa trang hiện tại khi vào từ URL. Trạng thái menu dùng chung trong phiên, bộ lọc theo từng trang. Giữ sidebar thu gọn của template; khi thu gọn, bấm biểu tượng để mở nhóm có tên và mục con mà không điều hướng nhầm.
- **Màn hẹp.** Dùng menu trượt của template và nhóm đóng/mở bằng chạm. Chọn mục thì đóng menu và đưa focus đến tiêu đề màn. Tab/Enter/Space dùng được, Esc đóng lớp nổi và trả focus về nơi mở. Breadcrumb dành cho màn con như Dự án → KHLCNT → Gói, thanh trên giữ một tiêu đề và hành động chính. Không đặt nhóm thứ ba trong sidebar.
- **Phân hệ.** Đề xuất **Y tế** và **Đấu giá** là hai nhánh chuyên biệt, có trang dẫn và bộ lọc riêng khi đủ điều kiện. Ưu tiên Y tế sau lõi nếu có bộ giá và định danh quy cách đủ tin cậy. Đấu giá cần xác minh nhóm người dùng, dữ liệu tài sản và kết quả trước khi có mặt trong điều hướng. Ở pilot thử lối vào từ trang tra cứu theo ngữ cảnh trước khi cấp chỗ trong sidebar.

### Ánh xạ từng mục qua các ảnh

| Căn cứ | Mục đã quan sát | Nơi đặt trong BidSphere và thứ tự |
| --- | --- | --- |
| **Ảnh 1 · Đấu thầu** | Thông báo mời thầu | Cơ hội mặc định. Giữ bản phác hiện tại và bổ sung liên kết sang hồ sơ liên quan. |
| Ảnh 1 | Gói sắp mời, Kế hoạch LCNT, Dự án | Một luồng **Gói sắp mời**, có chi tiết KHLCNT và Dự án. Tách cấp đếm, mở qua quan hệ có nguồn. P1 khi có dữ liệu nối. |
| Ảnh 1 | Kết quả mở thầu, Kết quả lựa chọn nhà thầu | Hai chế độ trong **Kết quả đấu thầu**, mở được từ chi tiết Cơ hội. P1 theo tập có nguồn. |
| Ảnh 1 | Sơ tuyển, Chỉ định thầu, ODA và quốc tế | Sơ tuyển dùng chế độ hồ sơ riêng khi đủ chuỗi mời/mở/kết quả. Chỉ định thầu là bộ lọc hình thức và trạng thái đọc phù hợp. ODA/quốc tế lọc theo nguồn vốn/phạm vi khi đã có trường tin cậy. |
| Ảnh 1 | Tổ chức | [Phân tích tổ chức](src/pages/phan-tich-to-chuc/plan-phan-tich-to-chuc.md), lối vào qua tên tổ chức hoặc nhóm Phân tích. |
| **Ảnh 2 · Đấu giá** | Thông báo đấu giá, đấu giá đất/ô tô, tài sản thi hành án, lựa chọn tổ chức đấu giá, kết quả, thanh lý ngân hàng | [Plan Đấu giá](src/pages/dau-gia/plan-dau-gia.md). Đất, ô tô là loại tài sản; thi hành án, ngân hàng là nguồn/nhóm quy trình; lựa chọn đơn vị đấu giá có danh mục riêng trong phân hệ. P2 khảo sát. |
| **Ảnh 3–6 · Y tế** | Tìm hoạt chất, thông báo thuốc/thiết bị/vật tư, nhóm giá, biểu đồ, dòng nguồn, nhà thầu và bệnh viện | [Plan Y tế](src/pages/y-te/plan-y-te.md). Hai màn chuyên biệt cho hoạt chất; các nhóm thông báo dùng bộ lọc của Cơ hội, thống kê dùng Thị trường khi đã có dữ liệu tương ứng. P2 thí điểm. |
| **Ảnh 7 · Phân tích** | Thị trường, đơn giá hàng hóa, so sánh nhà thầu, báo cáo nhà thầu, báo cáo dữ liệu, bài viết | Thị trường, Giá tham chiếu và Tổ chức sở hữu các màn phân tích. Báo cáo về chung một màn xem trước theo điểm vào. Bài viết ưu tiên liên kết giải thích phương pháp tại chỉ số và nguồn. |
| **Ảnh 8 · Công cụ** | Dự toán thuốc, dự toán xây dựng, tiện ích trình duyệt, MCP, tài liệu API | [Plan Công cụ](src/pages/cong-cu/plan-cong-cu.md). Dùng chung một luồng dự toán khi hai ngành có bộ dữ liệu hợp lệ. Tiện ích, AI và API vào từ nhóm Tích hợp theo quyền. |
| Ảnh 1–8 · Thanh trên | Cho bạn, Theo dõi, Bảng giá | Ưu tiên việc gấp và gợi ý tại Không gian 60/40. Hộp cảnh báo tại Theo dõi. Bảng giá dịch vụ là quyết định thương mại độc lập. |

### Chỉ mục plan bổ sung

| Plan | Nội dung có bản phác |
| --- | --- |
| [Hồ sơ liên quan](src/pages/ho-so-lien-quan/plan-ho-so-lien-quan.md) | Gói sắp mời, chi tiết Dự án/KHLCNT, Kết quả đấu thầu và Sơ tuyển. |
| [Đấu giá](src/pages/dau-gia/plan-dau-gia.md) | Danh mục chuyên biệt, chi tiết tài sản, kết quả và lựa chọn tổ chức. |
| [Y tế](src/pages/y-te/plan-y-te.md) | Trang tra hoạt chất, chi tiết nhóm giá, chứng cứ và phân tích hai vai trò. |
| [Công cụ](src/pages/cong-cu/plan-cong-cu.md) | Dự toán theo danh mục và thiết lập tích hợp. |

### Đợt duyệt và ca kiểm điều hướng

1. **Lõi:** từ Cơ hội mở gói, phân biệt bản nguồn và bản đội đang rà, xác nhận một bất thường từ Theo dõi rồi quay lại đúng việc ở Không gian. Kiểm URL trực tiếp, điều hướng bàn phím và trường hợp không có liên kết hồ sơ.
2. **P1:** từ KHLCNT thấy một gói chưa có TBMT, một gói đã có và một quan hệ chưa xác minh. Từ một gói đọc giá mở thầu rồi sang giá trúng để đối chiếu hai số khác nhau. Mở báo cáo từ đúng tổ chức hoặc bộ lọc mà người dùng đang xem.
3. **P2:** tìm một nhóm thuốc cùng quy cách, mở đúng dòng nguồn; tìm một tài sản theo loại và theo nguồn, đối chiếu trạng thái và giá; thử công cụ với hàng dữ liệu lỗi và quyền tích hợp hạn chế. Danh mục từng phân hệ có trạng thái rỗng/lỗi riêng.
4. **Chốt thiết kế:** kiểm 1440/768/390 px, tên mục dài, menu thu gọn, trạng thái nhiều mục, việc quay lại vẫn giữ bộ lọc. Có thể thử trên bản phác với dữ liệu mẫu được gắn nhãn. Ưu tiên cấu trúc dễ tìm và tác vụ chính rõ ràng trong cả hai theme. Chỉ tăng số mục khi người dùng thực sự cần đi tới một công việc độc lập.

## Quy tắc IDV áp dụng khi duyệt

1. Trang thao tác ưu tiên hàng chờ, bảng hoặc biểu mẫu. Trang phân tích đặt bộ lọc và phạm vi trước biểu đồ. Đặt bảng đối soát ngay dưới biểu đồ để mở được đúng dòng tạo ra con số.
2. Ghi mỗi dòng đại diện cho gì, khoảng thời gian theo giờ Việt Nam, thời điểm tập nguồn, đơn vị và mẫu số. Tổng tính trên tập sau lọc trước phân trang, trừ chỉ số có phạm vi riêng và nhãn rõ. Bấm biểu đồ áp dụng bộ lọc có thể nhìn thấy và xóa được. Quay lại từ chi tiết giữ bộ lọc và ngữ cảnh.
3. Thanh so sánh bắt đầu tại 0. Chuỗi thời gian dùng cùng độ rộng kỳ, có đơn vị trên trục. Dải giá ghi trung vị, phân vị và cỡ mẫu. Màu đi cùng chữ hoặc ký hiệu, nội dung tooltip đọc được qua bàn phím và thao tác chạm. Phân biệt **0 đã xác nhận**, **thiếu nguồn**, **chưa đủ mẫu** và **lỗi tải**.
4. Dùng khoảng cách chính 16 px và vùng nội dung tối đa 1380 px theo chuẩn dự án. Duyệt ở 1440, 768 và 390 px, dữ liệu rỗng, một dòng, nhiều trang, thiếu một phần và lỗi từng khối. Từ 850 px trở xuống, vùng chia cột xếp dọc theo thứ tự ghi trong từng plan. Giữ thao tác chính và tên bộ lọc dễ tìm, bảng rộng cuộn trong khối.
5. Trên mỗi wireframe, chạy thử nhiệm vụ ghi trong plan bằng một ca có đáp án và kiểm chéo mẫu số/nguồn. Khi duyệt xong, cập nhật kết quả vào plan trước khi thiết kế chi tiết hoặc viết FE/BE.

## Ảnh và căn cứ nội bộ

Ảnh dưới đây trích nguyên từ hai báo cáo có hình. Báo cáo thứ ba mô tả khả năng công bố và luồng đề xuất bằng chữ. Dùng các ảnh để nhận diện mẫu tương tác, sau đó áp dụng bố cục và token BidSphere. Số liệu trong hình thuộc báo cáo gốc.

### Theo dõi

Danh sách có tiêu chí tra cứu và chi tiết có hành động theo dõi. Phần inbox, quản lý bộ lọc và lịch gửi dùng đặc tả *Premium*, mục 3.1–3.5. Hình 3 và 4 là bề mặt công khai.

![Danh sách thông báo với vùng lọc và kết quả](../docs/personal/wireframe-refs/chuyen-sau-hinh-3.jpg)
![Chi tiết thông báo có hành động theo dõi](../docs/personal/wireframe-refs/chuyen-sau-hinh-4.jpg)

### Hồ sơ và tổ chức

Tách định danh và tổng quan khỏi lịch sử gói. Bố cục minh chứng cạnh form của Hồ sơ năng lực là đề xuất riêng cho dữ liệu đội. Hình 18 chỉ quan sát bước chọn tổ chức để so sánh, phần kết quả A/B dùng plan riêng. Đối chiếu *Premium*, mục 4.1–4.5.

![Trang tra cứu tổ chức theo vai trò](../docs/personal/wireframe-refs/chuyen-sau-hinh-14.jpg)
![Hồ sơ tổ chức công khai có định danh và hoạt động gần đây](../docs/personal/wireframe-refs/chuyen-sau-hinh-15.jpg)
![Màn chọn hai tổ chức để so sánh](../docs/personal/wireframe-refs/chuyen-sau-hinh-18.jpg)

### Giá tham chiếu

Chi tiết kết quả cung cấp giá theo gói và nguồn quyết định. Tra cứu đơn giá trả dữ liệu theo dòng hàng. Hai cấp cần bộ lọc và cách so riêng. Đối chiếu *Premium*, mục 4.6–4.7 và 5.2.

![Chi tiết kết quả và các mức giá theo gói](../docs/personal/wireframe-refs/chuyen-sau-hinh-13.jpg)
![Trang tra đơn giá theo mặt hàng](../docs/personal/wireframe-refs/chuyen-sau-hinh-16.jpg)

### Thị trường và báo cáo

Mượn cách đi từ ngành sang tập gói và hai cách đọc theo cơ cấu, thời gian. Hình 3 của báo cáo khảo sát có nhãn ngành, hình 4 có mốc quý. Khi áp dụng cần kiểm mã duy nhất, quý chưa đủ và nhãn ngành chồng lấn. Bước xem trước và xuất báo cáo dựa trên *Premium*, mục 4.8–4.9 và 5.1.

![Trang công khai tra cứu thống kê theo ngành](../docs/personal/wireframe-refs/chuyen-sau-hinh-17.jpg)
![Biểu đồ thanh đếm theo phân ngành CNTT](../docs/personal/wireframe-refs/khao-sat-hinh-3.png)
![Biểu đồ số gói theo từng quý](../docs/personal/wireframe-refs/khao-sat-hinh-4.png)

**Tài liệu nguồn** gồm [Báo cáo khảo sát](../docs/personal/Bao_cao_khao_sat_DauThau_bid.docx), [Báo cáo phân tích chuyên sâu](../docs/personal/Bao_cao_phan_tich_chuyen_sau_DauThau_bid.docx) và [Báo cáo chuyên sâu Premium](<../docs/personal/Báo cáo chuyên sâu Premium DauThau.docx>).

## Tiến độ triển khai và đầu vào để duyệt tiếp

| Đợt | Đã có trên bản chạy | Cần chốt trước khi mở thêm |
| --- | --- | --- |
| Lõi | Cơ hội và chi tiết; hàng đợi và sàng lọc 60/40; form năng lực 60/40 với ghi chú; bảng so phương án BidTwin mô phỏng | Minh chứng có cấu trúc, quyền, phiên bản hồ sơ và API trả gợi ý có căn cứ |
| Hồ sơ liên quan | Mở nhóm thông báo theo KHLCNT, mã tổ chức theo vai trò và quyết định từ bản lưu | Nguồn Dự án/KHLCNT, lịch sử mở thầu và kết quả theo lô, rồi duyệt lối vào P1 |
| Theo dõi | Hàng đợi theo hạn và trạng thái gói đã đưa vào rà | Định danh bộ lọc lưu, quy tắc sự kiện, chống trùng và quyền nhận |
| Tổ chức, Giá, Thị trường | Có các trường nguồn để đọc từng gói | Định danh tổ chức, tập mẫu giá tương đương, độ phủ theo kỳ và phép đối chiếu báo cáo |
| Y tế, Đấu giá, Công cụ | Wireframe và ca thí điểm trong plan riêng | Duyệt nguồn, quyền và ca sử dụng trước khi mở tuyến |

### Các tuyến mở rộng đã chạy

Sidebar giữ ba mục lõi ở đầu. Tám tuyến mới chia thành Hồ sơ và theo dõi, Phân tích, Chuyên ngành và công cụ. Nhóm Hồ sơ liên quan mở được từ mã kế hoạch. Tổ chức và Giá tham chiếu mở được từ nguồn đang đọc. Hồ sơ tổ chức dùng chung trang báo cáo theo vai trò. Y tế và Đấu giá có trạng thái chưa nối nguồn và nút bật dữ liệu mô phỏng.

| Phạm vi | Nguồn và giới hạn |
| --- | --- |
| Hồ sơ liên quan, Tổ chức, Giá tham chiếu, Thị trường | Đọc danh mục có bản lưu, lấy chi tiết đúng mã/bản khi cần. Tập đọc chi tiết giới hạn 100 bản, ghi rõ số dòng đọc được. Gói sắp mời và đơn giá theo mặt hàng cần nguồn riêng. |
| Theo dõi | Lưu bộ lọc và inbox tại trình duyệt, kiểm thay đổi thủ công. Cần API đội và dịch vụ chạy nền để đồng bộ, phân quyền và gửi email. |
| Y tế, Đấu giá | Luồng xem thử gắn nhãn mô phỏng. Cần nguồn hợp lệ để chuyển sang dữ liệu thật. |
| Công cụ | Dự toán nhập và duyệt giá theo dòng, xuất CSV. Kiểm đọc API hiện có. MCP, tiện ích, nhập tệp và quản trị kết nối là các đầu vào tiếp theo. |

## Đề xuất giao diện và biểu đồ · 25/12/2026

Đây là hướng sửa để duyệt ở wireframe. Các mục trên ghi bối cảnh, bố cục và trạng thái đã triển khai. Vòng Playwright trên kho cục bộ thấy Cơ hội có 21 mã trong ngày đăng 24–25/12, mục danh sách xuống dưới màn đầu mobile, Thị trường chỉ có một kỳ và Giá tham chiếu chưa có ứng viên. Vì vậy, đợt đầu dùng trực quan hóa để đưa quyết định dự thầu lên trước. Đợt phân tích mở rộng theo độ phủ và nhu cầu đã xác minh.

### Chỉnh sửa dùng chung

- **Thứ tự đọc.** Trang tra cứu ưu tiên bộ lọc chính và kết quả. Trang quyết định ưu tiên tên gói, hạn, điều kiện chặn, phương án và thao tác. Trang phân tích ưu tiên phạm vi, một biểu đồ chính, các biểu đồ giải thích bên dưới rồi tới bảng nguồn. Duyệt lại mật độ khung và khoảng trắng để ba loại màn dễ phân biệt.
- **Nhận diện.** Giữ shell, font Be Vietnam Pro và token sáng/tối hiện tại. Dùng màu cam cho hành động chính. Làm nổi giá, hạn và mức sử dụng nguồn lực bằng cỡ chữ, độ đậm, vị trí và số căn thẳng hàng. Dùng cách viết gọn như **3,13 tỷ ₫** ở tổng quan, có số chính xác ở chi tiết.
- **Lối vào danh mục.** Đặt lối **Danh mục dự kiến** ở hàng đợi của Không gian dự thầu. Các nhóm sidebar giữ cách hiển thị tĩnh đã chốt.
- **Tương tác.** Điểm, thanh hoặc mốc dùng để lọc cần nhận focus, có nhãn giá trị và dùng được bằng chạm/bàn phím. Khi chọn, hiển thị bộ lọc đang áp dụng và cách bỏ chọn. Bảng hoặc danh sách nguồn cho phép đọc các giá trị tương ứng. Khi báo cáo có xuất tệp, dùng cùng tập lọc.

### Biểu đồ theo câu hỏi kinh doanh

| Mảng | Câu hỏi và hình đề xuất | Điều kiện dữ liệu và nơi thực hiện |
| --- | --- | --- |
| **Đấu thầu** | Gói nào sắp hết hạn, đang ở mốc nào, đội còn bao nhiêu giờ và vốn? Cột đếm theo nhóm hạn, timeline hồ sơ, hai thanh nguồn lực có giới hạn. | Ngày giờ và phiên bản xác minh được. Tách A–D mô phỏng khỏi gói thật. [Cơ hội](src/pages/co-hoi/plan-co-hoi.md) · [Hồ sơ liên quan](src/pages/ho-so-lien-quan/plan-ho-so-lien-quan.md) · [Không gian dự thầu](src/pages/khong-gian-du-thau/plan-khong-gian-du-thau.md) |
| **Vĩ mô và thị trường** | Cơ hội thay đổi thế nào qua các kỳ và ngành nào đóng góp nhiều? Đường theo tháng/quý, cột quy mô, thanh cơ cấu hoặc ma trận ngành × kỳ. Khi có nguồn, thêm CPI, sản xuất hoặc giá hàng hóa làm bối cảnh. | Kỳ, đơn vị, cách tính và độ phủ phải so sánh được. Chuỗi vĩ mô có nguồn, năm gốc và cách điều chỉnh theo công bố. [Thị trường và báo cáo](src/pages/thi-truong-bao-cao/plan-thi-truong-bao-cao.md) |
| **Tổ chức và cạnh tranh** | Ai có hoạt động mua sắm hoặc kết quả nổi bật trong cùng phạm vi? Cột theo kỳ và thanh đối chiếu hai tổ chức cùng vai trò. | Định danh theo mã, phân vai trong dữ liệu nguồn; tỷ lệ trúng cần cả lượt dự hợp lệ. [Tổ chức](src/pages/phan-tich-to-chuc/plan-phan-tich-to-chuc.md) |
| **Hàng hóa** | Đơn giá tương đương nằm trong dải nào và thay đổi ra sao? Dải phân vị kèm điểm mẫu, đường trung vị, đồ thị điểm đơn giá theo lượng mua. | Cùng quy cách, đơn vị và cách tính thuế; nguồn giá đã đối chiếu. [Giá tham chiếu](src/pages/gia-tham-chieu/plan-gia-tham-chieu.md) |
| **Y tế** | Cùng hoạt chất và quy cách, các cơ sở mua với mức giá nào? Dải giá, điểm theo dòng và thanh theo cơ sở mua. | Cùng hàm lượng, dạng bào chế, đường dùng, quy cách và đơn vị so sánh. Giữ nhãn mô phỏng cho chế độ xem thử. [Y tế](src/pages/y-te/plan-y-te.md) |
| **Bất động sản và đấu giá** | Phiên nào sắp tới, giá trúng lô đất đã công bố khác giá khởi điểm thế nào? Lịch phiên, thanh so giá, điểm giá/m² theo kỳ. | Nguồn xác nhận lịch, kết quả và diện tích. Chỉ số thị trường bất động sản cần tập giao dịch riêng. [Đấu giá](src/pages/dau-gia/plan-dau-gia.md) |
| **Vận hành và dự toán** | Chứng từ nào sắp hết hiệu lực, thay đổi nào cần xử lý và khoản nào chi phối dự toán? Dải hết hiệu lực, cột sự kiện theo kỳ, thanh chi phí và thác nước chênh lệch. | Chỉ dùng ngày xác minh, sự kiện đã khử trùng và các dòng chi phí cùng cơ sở tính. [Hồ sơ năng lực](src/pages/ho-so-nang-luc/plan-ho-so-nang-luc.md) · [Theo dõi](src/pages/theo-doi/plan-theo-doi.md) · [Công cụ](src/pages/cong-cu/plan-cong-cu.md) |

### Quy tắc dữ liệu trước khi mở biểu đồ

- Mỗi biểu đồ ghi chỉ số, đơn vị, kỳ, nguồn, thời điểm cập nhật, mẫu số hoặc số mẫu và liên kết tới các dòng đứng sau số liệu. Phân biệt giá gói, giá trúng, đơn giá và giá trị danh mục. Giá trị gói được chọn và doanh thu kỳ vọng là hai chỉ số khác nhau.
- Chuỗi thời gian dùng kỳ so sánh được. Với xu hướng theo tháng/quý, thử đường từ bốn kỳ quan sát đủ độ phủ. Kỳ chưa chốt có nhãn, kỳ thiếu để khoảng trống, kỳ 0 cần dữ liệu xác nhận. Cột so quy mô bắt đầu từ 0. Khi hai chỉ số khác đơn vị, dùng hai biểu đồ chung trục thời gian.
- Một kỳ dùng thẻ số và biểu đồ cơ cấu nếu có nhóm có ý nghĩa. Tập không đủ mẫu dùng số mẫu, lý do thiếu hoặc bảng nguồn. Dữ liệu mô phỏng có nhãn tại biểu đồ, bản xem trước và bản xuất có chứa dữ liệu đó.
- Khi biểu diễn địa bàn, ưu tiên thanh xếp hạng và bảng. Chỉ thử bản đồ khi vị trí là phần quan trọng của câu hỏi. Dùng kích thước điểm cho tổng tuyệt đối và kiểm mẫu số trước khi tô màu theo tỷ lệ.

### Thứ tự thực hiện và nghiệm thu

1. **Luồng lõi.** Duyệt wireframe Cơ hội và Chi tiết → Một gói đang rà → Danh mục dự kiến. Thử với ca thật `IB2600636833/01` và ca A–D mô phỏng. Người xem cần tìm được gói, mở đúng bằng chứng, nêu được điều kiện cần bổ sung và chỉ ra giới hạn giờ/vốn.
2. **Nhất quán các màn hỗ trợ.** Cập nhật hàng đợi, Theo dõi, Hồ sơ năng lực, Hồ sơ liên quan và trạng thái thiếu mẫu của Tổ chức/Giá. Kiểm nhiệm vụ vẫn làm được với dữ liệu thật hiện có.
3. **Mở rộng phân tích.** Bổ sung đường Thị trường sau khi kiểm lịch sử, rồi duyệt các biểu đồ theo ngành, giá, tổ chức, y tế hoặc đấu giá theo từng nguồn. Phần vĩ mô và bất động sản là đề xuất mở rộng cần xác minh nguồn, kỳ và cách dùng trước khi đưa vào demo sản phẩm.
4. **Kiểm bằng Playwright CLI.** Duyệt ảnh 1440, 768 và 390 px ở hai theme, kiểm thao tác bàn phím và trạng thái tải, rỗng, thiếu kỳ, lỗi, mô phỏng. Đối chiếu số khi chọn hoặc bỏ điểm với bảng nguồn và tệp xuất. Cho chuyên viên và trưởng nhóm thử từng quyết định trên wireframe trước khi chuyển sang mã.

### Phạm vi đã triển khai sau review

- Cơ hội đưa bộ lọc chính, tổng quan gập và bảng lên trước. Không gian đưa danh mục và điều kiện chặn lên đầu quyết định.
- Các trang phân tích dùng phạm vi và nguồn sẵn có. Một kỳ dùng cơ cấu, nhiều kỳ quan sát dùng cột. Tập giá đã đối chiếu dùng dải và điểm. Bộ xem thử Y tế/Đấu giá tiếp tục có nhãn riêng.
- Chờ đầu vào có thể kiểm chứng cho đường xu hướng, giá/m², chỉ số vĩ mô, lịch hết hiệu lực, phân bổ tải theo tuần, biểu đồ so nhiều kịch bản, chuỗi đơn giá và phân tích thị phần. Các phần còn thiếu theo dõi trong plan trang tương ứng.


## Lần 2 · Trang đầu Tổng quan

Từ 26/12/2026, `/` và `/tong-quan` mở Tổng quan. Các số trên trang đọc API mốc 2 theo kỳ của lô demo. Mục Cơ hội và những tuyến đang có tiếp tục dùng luồng của từng trang. [Plan Tổng quan](src/pages/tong-quan/plan-tong-quan.md) · [Checklist tiếp theo](../plan/02-dashboard-va-phan-tich.md)
