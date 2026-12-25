# Dữ liệu, backend và AI

[Plan tổng](../plan.md) · [Yêu cầu về thứ tự, dữ liệu và mô hình](../prompts.md#L4-L9)

## 1. Bộ dữ liệu dùng chung

- [x] Trước khi sinh mẫu, dùng cả [plan dashboard](02-dashboard-va-phan-tich.md) và [plan chuyên ngành](03-chuyen-nganh-va-cong-cu.md) lập bảng **tác vụ → trường dữ liệu → quan hệ → ví dụ → kết quả mong đợi**. Thử lần theo một mã từ thông báo đến tệp HSMT, điều kiện, gợi ý, dự toán, kết quả trúng và báo cáo.
- [x] Lấy một **mã gói riêng** làm đơn vị đếm cho mục tiêu khoảng 500. Mỗi mẫu có phiên bản, hồ sơ chi tiết/tệp tải được, ngày đăng/đóng, ngành, địa bàn VN, tổ chức và vai trò, điều kiện kỹ thuật/năng lực và các bảng con theo nghiệp vụ. Gói đã có kết quả có người thắng, giá dự toán/trúng, ngày và hạng mục. Gói đang mở có hạn và trạng thái tương ứng. Các dòng hàng, phiên bản và tài sản đấu giá đếm riêng.
- [x] Phân bổ nhiều tỉnh/thành, ngành nghề, quy mô, trạng thái, chủ đầu tư và nhà thầu. Sinh chuỗi theo quý và đủ ≥12 tháng cho cửa sổ so giá, kèm lịch sử nhiều năm cho chu kỳ bệnh viện. Tạo trường hợp cùng hàng khác VAT/đơn vị, mẫu ngoại lệ, thiếu căn cứ, không khớp, gần hết hạn và cùng đơn vị tham gia nhiều kỳ.
- [x] Nạp quan hệ cho hồ sơ năng lực cá nhân/đội, chứng từ, tồn kho/model, đề xuất, quyết định, hạn, giờ/vốn, BOQ và minh chứng. Nối hãng–đại lý–địa bàn, bệnh viện–mặt hàng–giấy phép–hợp đồng, tài sản–phiên–ảnh–quy chế–hạn cọc. Chuẩn bị tệp Excel/PDF, bản E-HSDT nháp và biểu mẫu xuất để thử từng luồng.
- [x] Lưu demo trong **cùng SQLite với dữ liệu thật**. Có mã nguồn gốc, ID/namespace và phiên bản seed riêng. Có thể học cấu trúc từ mẫu thật được phép dùng. Ghi rõ nguồn và phương thức tạo để KPI, báo cáo và tệp xuất chọn đúng phạm vi.
- [x] Thử nhập trên bản sao, chạy seed hai lần, so số dòng, khóa liên kết, tệp và dữ liệu thật trước/sau. Kiểm khả năng gỡ đúng lô demo trên bản sao. Dừng ở 150 gói để thử danh sách gợi ý có lý do, rồi nạp đủ khoảng 500 và báo số mã riêng, độ phủ trường/ngành/kỳ cùng danh sách ca thiếu có chủ đích. [Mốc 150](../prompts.md#L14)

## 2. Nghiệp vụ và hợp đồng API trước frontend

- [x] Lập hợp đồng đầu vào/đầu ra từng tác vụ ở hai plan trang. Ghi mã/bản, loại nguồn, đơn vị tiền/thuế, cửa sổ thời gian, phạm vi lọc, mẫu số, phân trang và trạng thái thiếu/lỗi. Viết ví dụ request/response cho cả ca có kết quả và ca rỗng.
- [x] Dùng API nối tra cứu/chi tiết/tải HSMT, thêm gói vào hàng đợi, hồ sơ năng lực mặc định, danh sách gợi ý và lý do theo cùng một ID. Kiểm thêm trùng, sửa năng lực, tải lại và so tập gợi ý giữa hai trang.
- [x] Chạy mô phỏng danh mục với giới hạn giờ/vốn, căn cứ bắt buộc và lý do chọn/loại. Đối chiếu cách chọn theo giá trị với bộ tối ưu, chạy lại ca A+B → A+D và trường hợp không có phương án. Đánh giá prototype BidTwin ngoại tuyến trước khi chọn phần nối API.
- [x] Tính chỉ tiêu tổ chức, thống kê kết quả, nhóm thị trường/quý, phân phối giá, độ giảm giá và lợi nhuận ở backend. Kiểm từng phép tính với tập nhỏ có đáp án tay, gồm nhóm ít mẫu, thiếu chi phí, số 0 và khác đơn vị/VAT.
- [x] Cho mỗi nghiệp vụ Y tế, Hàng hóa, Đấu giá và Công cụ ở [checklist chuyên ngành](03-chuyen-nganh-va-cong-cu.md), cung cấp fixture, hàm xử lý và API/tệp đầu ra. Chạy các ca nhập, khớp, cảnh báo, dự báo và xuất tệp qua API trước khi nối màn.
- [x] Phát sự kiện khi thêm gói, có HSMT mới/gần hạn, có gợi ý, cập nhật chuyên ngành và hạn cọc/giấy phép. Kiểm thời điểm, đối tượng nhận, định danh chống lặp và liên kết về đúng gói hoặc sản phẩm.

## 3. AI qua API và mô hình tự tinh chỉnh

- [x] Tạo file `.env` cục bộ cho backend, một `.env.example` chỉ chứa tên biến và cấu hình mẫu, kiểm quy tắc bỏ qua Git. Cấu hình khóa, tên model và giới hạn chờ cho **Gemini** và **OpenRouter**. Kiểm khóa chỉ được đọc phía server.
- [x] Nối tác vụ nhẹ trước. Đề xuất Gemini tóm tắt điều khoản và viết lý do phù hợp từ các trường đã kiểm, OpenRouter dự phòng khi lỗi/hết quota. Dùng cùng cách gọi cho đọc dòng, chuẩn hóa tên/đơn vị hoặc trích cờ khi đầu vào đơn giản. Thử lần lượt đường gọi chính, dự phòng, thiếu khóa, timeout và kết quả sai cấu trúc.
- [x] Đầu ra mang nhãn API/model, quy tắc hoặc mô phỏng, kèm phiên bản, trường/trang nguồn và trạng thái cần duyệt. Với matching, định giá, xếp hạng và dự báo phức tạp, chuẩn bị kết quả demo có thể tái hiện trong khi chờ mô hình. Đối chiếu riêng từng cách xử lý trên ca có đáp án.
- [x] Soạn **hướng dẫn thực hành trong một buổi tối** để Khoa tự fine-tune một model pretrained đọc tài liệu tiếng Việt. Chọn checkpoint phù hợp RAM/GPU và giấy phép, ghi môi trường, lệnh chuẩn bị dữ liệu, chạy baseline, fine-tune nhỏ (ví dụ LoRA), lưu/nạp adapter và suy luận trên một hồ sơ mới. Có phương án tập nhỏ theo tài nguyên thực tế.
- [x] Chọn bài học lõi có thể đo trong buổi đó. Đề xuất trích điều kiện từ HSMT thành giá trị/đơn vị/trang nguồn; nối kết quả với hồ sơ năng lực để giải thích gói nên theo trong cùng quỹ giờ/chi phí. Chuẩn bị mẫu huấn luyện, validation và test tách theo gói/tài liệu, giữ bộ đáp án độc lập. Ghi trường đúng/sai/bỏ sót, độ đúng nguồn, thời gian và chi phí so với baseline.
- [x] Đánh giá gợi ý bằng gói phù hợp trong top-k và danh mục bằng số vi phạm vốn/giờ cùng giá trị cơ hội. Muốn báo tăng tỷ lệ trúng thực tế phải có lịch sử theo dõi và đối chứng cùng mức chi; khi trình diễn ghi rõ điểm cạnh tranh là ước tính trên dữ liệu demo.
- [x] Nghiệm thu bằng một lệnh chạy backend và một bộ ca API tái hiện được. Lưu mẫu đầu vào, kết quả, căn cứ, lỗi và chế độ xử lý thực tế cho từng phân hệ. Chỉ bắt đầu FE của luồng khi hợp đồng và kết quả đã kiểm được.

## Bàn giao dữ liệu mốc 1 · 26/12/2026

Lô **bidsphere-demo-r2-v1** nằm trong [workspace.sqlite3](../data/workspace.sqlite3), cùng kho hiện hành. Các bảng có tiền tố `demo2_` và quan hệ có khóa ngoại. Mốc nghiệp vụ cố định **26/12/2026, giờ Việt Nam**. Nguồn là quy tắc sinh mô phỏng và các tệp mẫu trong repo. Khi làm API ở mốc 2, chọn rõ phạm vi thật/demo, lọc trạng thái và phiên bản trước khi đếm. Màn Cơ hội hiện hành vẫn truy vấn các bảng nghiệp vụ cũ.

| Phạm vi đã nạp | Số lượng và cách kiểm |
| --- | --- |
| Hồ sơ | 500 mã riêng, 550 phiên bản có HSMT HTML tải được và 4 điều kiện mỗi bản. 42 gói đang mở, 434 gói đã trao, 24 gói đã hủy. |
| Ngành và địa bàn | 84 Y tế, 83 cơ khí/vận tải, 83 giáo dục/văn phòng, 83 nông nghiệp/môi trường, 56 CNTT/viễn thông, 55 điện/tự động hóa, 28 xây lắp hạ tầng điện, 28 dịch vụ triển khai CNTT. Tám tỉnh/thành có dữ liệu. |
| Giá và lịch sử | 6.098 dòng tiên lượng, 3.906 lượt chào theo lô, 36 tháng có kết quả từ 01/2024 đến 12/2026. Riêng YT-01 có kết quả ở cả 12 tháng cuối. Đơn giá theo cơ sở thuế gốc, cột hệ số dùng để đổi về đơn vị cơ sở. |
| Hồ sơ và minh chứng | 56 tổ chức, 35 model trong 6 ngành hàng, 2 hồ sơ đội/cá nhân, 58 dòng tồn kho, 264 dòng đối chiếu và quyết định. Trong đó 180 dòng là lịch sử đã dự; muốn lấy gợi ý hiện tại, lọc theo trạng thái gói đang mở. |
| Đấu giá | 24 tài sản, 48 phiên, 6 hình minh họa theo loại tài sản, quy chế theo từng phiên. Có phiên đã hủy, thành công, không thành và khóa cọc. |
| Đầu vào thao tác | [Excel 120 dòng Y tế](../data/demo-fixtures/DEMO2-0001-BOQ.xlsx), [Excel BOM 1.000 dòng](../data/demo-fixtures/DEMO2-0002-BOM.xlsx), [PDF danh mục 6 dòng](../data/demo-fixtures/DEMO2-0001-danh-muc.pdf), [E-HSDT nháp](../data/demo-fixtures/DEMO2-0001-EHSDT-nhap.pdf), [đơn dự thầu Word](../data/demo-fixtures/DEMO2-0001-don-du-thau.docx). Các tệp dùng cùng mã với bản nằm trong SQLite. |

**Chuỗi đối chiếu đã chạy.** Tại mốc 150, hồ sơ DOI-YT nhận “Theo” cho DEMO2-0001/01 từ ngành, địa bàn, doanh thu 6 tỷ và điều kiện NL01 là 500 triệu. DEMO2-0079/01 ở trạng thái “Bổ sung” do HD01 chờ xác minh. Ở hồ sơ lịch sử DEMO2-0007/01, nối HSMT và điều kiện → quyết định đã dự của DOI-YT → BOQ dòng 1 (YT-01, 31 viên) → kết quả lô 1 của NT-08 (765 đồng/viên, gồm 5% VAT) → lịch sử của nhà thầu. Kết quả trao ngày 21/02/2024. Cột `won` trong lượt chào tính theo lô.

**Ca thiếu có chủ đích.** 208 dòng thiếu thuế suất, 188 dòng đã trao giảm hơn 25%, 1.053 dòng không có hàng trong kho, 809 dòng khác quy cách và 44 dòng sai nhóm. Có 30 gói đã trao thiếu ngày kết thúc hợp đồng, 4 tài sản thiếu giá so sánh và sản phẩm còn/gần/hết hiệu lực. Trường thiếu để trống hoặc có trạng thái cần xác minh.

**Cách dùng từ gốc repo** với Python 3, dùng thư mục riêng cho tệp trích xuất.

```bash
# Xuất đầy đủ HSMT bản 01 và các tệp gắn với gói này.
python3 -m backend.demo_seed export DEMO2-0001 --out /tmp/bidsphere-hsmt-0001

# Tái hiện hai mốc trên SQLite thử riêng.
python3 -m backend.demo_seed --db /tmp/bidsphere-thu-moc1.sqlite3 seed --size 150
python3 -m backend.demo_seed --db /tmp/bidsphere-thu-moc1.sqlite3 seed --size 500
python3 -m backend.demo_seed --db /tmp/bidsphere-thu-moc1.sqlite3 remove
python3 -m unittest backend.test_demo_seed
```

Seed đọc các tệp nhập mẫu đi kèm repo. Mỗi lần nạp chạy trong một transaction. Nạp lại cùng cỡ giữ nguyên bản ghi, tăng 150 → 500 nối tiếp cùng định danh; lệnh gỡ xóa dữ liệu đúng lô bằng khóa ngoại. Có thể đặt `BIDSPHERE_DB` hoặc chỉ định `--db`. [Mã seed](../backend/demo_seed/__main__.py) · [Schema](../backend/demo_seed/schema.sql) · [Kiểm thử hồi quy](../backend/test_demo_seed.py)

**Kết quả trên kho thực tế.** Sao SQLite bằng SQLite Backup, so dấu vân tay nội dung từng bảng cũ sau mỗi lần nạp 150, 150, 500, 500. Gỡ lô trên bản sao, kiểm tất cả bảng demo về 0, nạp lại trực tiếp 500 rồi so toàn bộ dữ liệu demo với lần tăng từ 150. Sau khi nạp kho chính, cả 12 bảng cũ khớp trước/sau, cả lô demo khớp bản sao, integrity_check trả ok và foreign_key_check trả 0 lỗi. Đã đọc lại hai bảng Excel và đối chiếu toàn bộ 1.120 dòng, mở PDF/Word và chạy đủ 27 kiểm thử backend với phụ thuộc BidTwin.


## Bàn giao mốc 2 · 26/12/2026

[Hợp đồng API, đầu vào, đầu ra và ca tái hiện](kiem-chung-moc-2.md) · [Bài thực hành LoRA trên CPU](tinh-chinh-hsmt.md). Đã thử xuyên ứng dụng bằng FastAPI, gồm mã thật DC2600238683/00 trên bản sao SQLite và mã mô phỏng DEMO2-0001/01. Có thể thử các nghiệp vụ qua API trong khi frontend tiếp tục theo mốc 3 và 4.

**Phạm vi đối chứng.** Đã kiểm nhánh gọi chính/dự phòng bằng HTTP giả lập, chạy chế độ không khóa và chạy mô hình cục bộ thật. Cuộc gọi thật tới nhà cung cấp cần khóa của môi trường triển khai. Dữ liệu chuyên ngành, lịch gửi Zalo/Email và biểu mẫu là bản mô phỏng để kiểm nghiệp vụ. Checklist nguồn chuyên ngành và biểu mẫu chính thức vẫn nằm ở mốc 4.
