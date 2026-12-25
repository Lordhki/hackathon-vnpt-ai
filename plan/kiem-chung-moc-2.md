# Hợp đồng và ca nghiệm thu backend mốc 2

Chạy từ thư mục gốc. Kho chính đã có lô 500 mã. Muốn thử ghi, đặt `BIDSPHERE_DB` thành đường dẫn tuyệt đối của bản sao SQLite hoặc kho thử đã seed trước khi khởi động server. Trang `/docs` của FastAPI cung cấp toàn bộ chữ ký, mặc định, kiểu dữ liệu, giới hạn đầu vào và cách gọi trực tiếp.

```bash
backend/.venv/bin/uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

**Quy ước.** API bắt đầu bằng `/api/r2`. Mốc nghiệp vụ demo là 26/12/2026 giờ Việt Nam, tách khỏi ngày người dùng ghi thao tác. Tiền là VND, thời lượng là giờ và ngày là ISO. Điều kiện, tệp và hàng đợi dùng cặp mã/bản. Chuỗi `00` và `01` là hai bản khác nhau. Lịch sử giá đọc ở cấp dòng/lô, hồ sơ đếm theo mã. Các phân tích và bảng chuyên ngành dưới đây dùng lô mô phỏng. Danh sách Cơ hội hỗ trợ lọc nguồn thật hoặc demo.

| Tác vụ | Giao diện HTTP sau tiền tố | Kết quả và căn cứ |
| --- | --- | --- |
| Tổng quan và tra cứu | GET `/overview?days=30`, `/catalog?scope=demo&published_from=2026-11-27&limit=25&offset=0` | 54 mã đăng trong 30 ngày, 9 mã Y tế. Danh sách trả `total` trước phân trang cùng `items`. Có thể lọc mã/tên, tỉnh, ngành, kỳ, mặt hàng, trạng thái, hạn. Hạn sắp đóng và gợi ý dùng phạm vi riêng ghi trên thẻ. |
| Chi tiết và tệp | GET `/tenders/DEMO2-0001/01` và `/download` nối sau URL đó | 120 dòng BOQ, 30 dòng xem trước, toàn bộ trong tệp HTML có tên bản. NL01 bản 01 là 500 triệu, bản 00 là 600 triệu. Bản thật có chi tiết và tệp qua `/api/procurement/notices/{code}/{version}`. |
| Theo gói và thông báo | PUT `/queue/{code}/{version}`, GET `/queue`, `/notifications` | Dùng đội demo của workspace. Thêm lặp cùng mã/bản sinh một mục và một sự kiện. Các mục có ID, ngày, đối tượng, URL nguồn. Hạn giấy phép mở đúng model, hạn cọc mở quy chế đúng phiên. |
| Năng lực và gợi ý | GET/PUT `/profile`, GET `/matches` | Gửi ngành, tỉnh, doanh thu, giờ, vốn, tình trạng minh chứng, revision hiện tại. Ghi đồng thời dùng revision. Cả hàng đợi và trang tổng quan dùng cùng bộ đối chiếu. `qualified_only=true` lấy Theo/Bổ sung. Trả mã, bản, lý do và ngưỡng NL01/NL02. |
| Danh mục | GET `/portfolio?hours=280&capital=2000000000` | Lọc căn cứ bắt buộc, duyệt toàn bộ tổ hợp của tập nhỏ, so với chọn gói lớn trước. Có mã chọn/loại, lý do, tổng vốn, giờ và giá trị. Quỹ giờ/vốn bằng 0 trả tổ hợp rỗng. Mô hình ngoại tuyến có ràng buộc thời hạn được đánh giá riêng. [BidTwin](../backend/bidtwin/report.md) |
| Phân tích | GET `/analysis/options`, `/organizations?role=Nhà thầu&org=NT-08`, `/markets?sector=Y%20tế&period=2026-Q4` | Đếm gói riêng và lượt dự/trúng theo lô riêng. Tỷ lệ trúng = lô trúng / lô dự. Lọc vai trò, vùng, địa bàn, ngành, kỳ hoạt động và kết quả. Thị trường trả theo quý đăng, nhóm mặt hàng và danh sách hồ sơ của cùng phạm vi. |
| Đơn giá và thử giá chào | GET `/analysis/prices?model=YT-01&months=12`, `/analysis/simulate?quote=800&cost=600`, `/analysis/prices.xlsx` | Trước VAT/đơn vị cơ sở, tách lý do loại, thống kê 5 phân vị, kỳ và mẫu số. Chào 800, vốn 600 thì lãi 200 và biên 25%. Thiếu vốn trả null. Chỉ số cạnh tranh là tỷ phần mẫu giá trúng cao hơn giá đang thử. |
| Đọc điều khoản và tên/ĐVT | POST `/explain`, `/extract-local` với JSON mã/bản. GET `/normalize/DEMO2-0007/1` | Trả phương thức, model, câu/trường nguồn, yêu cầu duyệt. Chuẩn hóa tên và đơn vị phải khớp danh mục, phép đổi giữ hệ số và VAT từ chứng từ. Giá 765 gồm VAT 5% thành 728,57 VND/viên trước thuế. |
| Y tế và hàng hóa | GET `/special/catalog`, `/special/product/YT-01`, `/special/hospital/BV-0` | 35 model, sáu ngành hàng. Truy lịch sử từng dòng, phân phối giá và thị phần từ dòng hợp lệ, hiệu lực giấy tờ, nhà cung cấp, hợp đồng và ngày nhắc trước 90 ngày khi có căn cứ. |
| Đấu giá | GET `/special/auctions`, PUT `/special/auction/{asset}/{round}/follow`, GET `/special/auction/{asset}/{round}/rules` | 24 tài sản, 48 phiên, tài liệu, thời điểm, so giá và kết quả từng đơn vị. Gửi `{"channels":["Email","Zalo"]}` để ghi lịch nhắc mô phỏng vào workspace. Gửi mảng rỗng để hủy. |
| BOQ, kiểm hồ sơ và biểu mẫu | GET `/special/files/{name}`, POST `/special/match?filename=…` (bytes), `/special/check` (hai tệp base64), `/special/calculate`, `/special/estimate`, GET `/special/template`, POST `/special/export` | Dùng Excel 120/1.000 dòng, PDF 6 dòng và bộ E-HSDT mẫu. Nhập sai định dạng báo lỗi. Dự toán tính tổng dòng đã duyệt và giữ tham chiếu, Word/Excel điền dữ liệu đội và mã gói, CSV/Excel xuất cột đã chọn. Biểu mẫu và quy chế trong lô ghi rõ nguồn mô phỏng. |

**Ca có kết quả** (trích các trường). `GET /api/r2/catalog?q=DEMO2-0001&scope=demo` trả `{"total":1,"items":[{"code":"DEMO2-0001","version":"01","source":"demo",…}],…}`. Với `q=absent-987654`, trả `{"total":0,"items":[],…}`. Tải bản không có trả 404, tệp lỗi/giá chào 0 trả 422, lưu trên revision cũ trả 409, kho chưa seed trả 503.

**Ca đối chứng của đội mặc định.** Ba mã đứng đầu là DEMO2-0001, DEMO2-0235 và DEMO2-0469. Cả ba có nhãn Theo trong bảng rà của bộ mẫu. Đây là phép kiểm hồi quy trên dữ liệu mô phỏng có dùng trạng thái chờ chứng từ trong xếp hạng. Trong 7 gợi ý có 5 gói đủ căn cứ và 2 gói cần bổ sung. Phương án mặc định xét 32 tổ hợp, chọn 5 gói với 163/280 giờ, dùng 912.951.171/2.000.000.000 VND vốn, tổng dự toán 4.564.755.866 VND, ngang đối chứng. Trường hợp đổi minh chứng A+B → A+D và quỹ bằng 0 có trong bộ kiểm độc lập. [Ca nghiệp vụ](../backend/test_r2_core.py) · [Kiểm chỉ số](../backend/test_r2_analysis.py)

**Ca AI.** `backend/.env.example` mô tả biến khóa và giới hạn chờ. Cấu hình cục bộ ở `backend/.env`, nằm ngoài Git. Khi cấu hình cả hai khóa, server thử Gemini rồi mới đến OpenRouter. Đã chạy bằng HTTP giả lập cho ca thành công, timeout, quota, lỗi mạng, JSON sai và ID ngoài tài liệu. Lượt này chưa gọi dịch vụ thật có khóa. Đường không khóa và suy luận DistilBERT cục bộ đã chạy trên lô demo. [Ca nhà cung cấp](../backend/test_r2_ai.py) · [Thực hành fine-tune](tinh-chinh-hsmt.md)

**Tái hiện kiểm thử** từ gốc repo sau khi cài môi trường backend. Cài thêm gói nhập dữ liệu và solver cho các ca cũ. Bộ kiểm tự tạo dữ liệu thử.

```bash
uv pip install --python backend/.venv/bin/python -r backend/requirements-import.txt -r backend/bidtwin/requirements.txt
backend/.venv/bin/python -m unittest discover -s backend
```


Đã chạy lại toàn bộ thử nghiệm BidTwin bằng `cd backend && .venv/bin/python -m bidtwin.experiment`. So nghiệm tổng hợp với nghiệm theo kỳ trước khi chọn phép duyệt tổ hợp cho quy mô hiện tại. Lần bàn giao này có 40 kiểm thử backend đạt, 19 kiểm thử trình duyệt đạt và build frontend thành công.
