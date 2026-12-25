# BidSphere

BidSphere giúp đội dự thầu tìm thông báo có tài liệu lưu, rà điều kiện và theo dõi quyết định cùng checklist.

## Bắt đầu cho thành viên mới

1. Đọc [Bàn giao tái thiết BidSphere](docs/ban-giao-tai-thiet-bidsphere.md) để nắm phần Khoa đã làm, phần đang chờ và đề xuất chia việc cho nhóm bốn người.
2. Mở [bản đồ bố cục và plan từng trang](frontend/plan-bo-cuc-dashboard.md), [quy ước của repo](AGENTS.md), [điểm vào frontend](frontend/src/main.tsx) và [API backend](backend/main.py) khi nhận việc.
3. Cài theo [requirements backend](backend/requirements.txt), [requirements nhập dữ liệu và kiểm thử backend](backend/requirements-import.txt), [package.json](frontend/package.json) và [package-lock.json](frontend/package-lock.json). Xem [cấu hình Vite](frontend/vite.config.ts) nếu cần đổi URL backend.

Sau khi pull, dùng [bản SQLite demo](data/demo/workspace.sqlite3) và các PDF đi kèm trong [kho tài liệu](data/collections/). Bản demo chứa dữ liệu thông báo và hồ sơ đã lưu. Các quyết định, nhiệm vụ và hồ sơ năng lực của đội được xóa khỏi bản chia sẻ. Database làm việc `data/workspace.sqlite3`, các tệp cục bộ khác và `docs/personal/` tiếp tục nằm ngoài Git. [Quy tắc Git ignore](.gitignore)

## Chạy thử

Cần Node.js 22.12+, Python 3.12+, `uv` và Poppler (`pdftotext`, `pdftoppm`). Chạy từ thư mục dự án. Lệnh `cp` chỉ tạo database làm việc nếu file đó chưa tồn tại.

```bash
uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv/bin/python -r backend/requirements.txt
test -e data/workspace.sqlite3 || cp data/demo/workspace.sqlite3 data/workspace.sqlite3
backend/.venv/bin/uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Mở terminal thứ hai:

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Mở địa chỉ Vite in ra, mặc định là `http://127.0.0.1:5173/co-hoi`. Backend đọc `data/workspace.sqlite3` và kho `data/collections/`. Có thể đặt `BIDSPHERE_DB` cho backend để dùng bản sao khi thử thao tác ghi. Nếu máy đã có database làm việc và muốn kiểm đúng dữ liệu vừa pull, sao chép riêng bản demo, rồi trỏ `BIDSPHERE_DB` vào bản sao đó. Dùng database làm việc để chạy thử các thao tác ghi.

## Luồng dự thầu

- **Cơ hội** tìm, lọc và phân trang theo mã thông báo có trích đoạn hoặc tệp lưu. Bảng lấy một bản lưu đại diện mỗi mã và cho xem các bản lưu khác trong chi tiết.
- **Chi tiết thông báo** mở tài liệu, nguồn và lịch sử. Chọn **Đưa vào rà soát** để lưu gói vào hàng đợi của đội.
- **Không gian dự thầu** ưu tiên việc đang mở và quá hạn theo hạn nội bộ. Từ một việc, mở trực tiếp điều kiện, căn cứ và checklist. Trong mỗi gói, lưu quyết định kèm lý do và xem lịch sử.
- **Hồ sơ năng lực** lưu năng lực khai báo dùng chung. **Danh mục dự kiến** chạy bộ mô phỏng A–D và hiển thị tập được chọn cùng giới hạn giờ, vốn và lý do từng gói.

Luồng chạy demo nội bộ cho một đội, với vai trò duyệt demo. Bộ đọc quy tắc trích điều kiện từ bản lưu và yêu cầu chuyên viên xác minh căn cứ. PDF ảnh có thể cần Tesseract tiếng Việt (`vie`). Thiết kế mở rộng nằm trong [đề cương proposal](docs/proposal-bidsphere.md).

## Nghiệm thu

Dừng bản backend và Vite preview chạy tay trên cổng 8000 và 4173, hoặc chọn hai cổng trống qua `BIDSPHERE_TEST_API_PORT` và `BIDSPHERE_TEST_PREVIEW_PORT`. Playwright sẽ khởi động cả hai với SQLite thử riêng. [Cấu hình Playwright](frontend/playwright.config.ts)

```bash
cd frontend
npm run build
npx playwright install chromium
npx playwright test
```

## Nhập thông báo từ Mua Sắm Công

Chạy từ thư mục dự án bằng Python 3.12 trở lên. Script dùng thư viện chuẩn và ghi vào `data/workspace.sqlite3`.

```bash
python3 backend/import_muasamcong.py --limit 20
python3 backend/import_muasamcong.py --keyword 'phần mềm' --since 2026-12-01 --limit 20 --max-pages 15
python3 backend/import_muasamcong.py --keyword IB2500330837 --limit 1
```

Script truy vấn tuần tự qua cổng e-GP, chờ mặc định 4 giây giữa các trang và xử lý `429` theo `Retry-After` khi có. Có thể đặt `--delay` từ 3 giây trở lên. `--since` và `--until` lọc các trang đã đọc theo ngày Việt Nam, vì vậy `--max-pages` có thể làm một lần nhập kết thúc trước khi tới ngày cần tìm. Mỗi trang hợp lệ được ghi riêng. Chạy lại cùng mã và phiên bản sẽ bỏ qua bản đã đủ dữ liệu và chỉ bổ sung các trường nguồn mới điền được. Nếu Python trong môi trường ảo báo lỗi TLS `DH_KEY_TOO_SMALL`, dùng Python hệ thống có thể kết nối và giữ nguyên xác thực TLS.

### Dữ liệu cho dashboard

| Màn hình | Dữ liệu |
| --- | --- |
| Danh sách thông báo | Dùng mã TBMT, tên, lĩnh vực, chủ đầu tư, địa bàn, giá có đơn vị, ngày đăng, hạn đóng và phương thức tham dự từ e-GP. Giữ link thông báo gốc để đối chiếu. |
| Kế hoạch lựa chọn nhà thầu | Dùng mã kế hoạch đã lưu trong JSON nguồn để nối với bản ghi kế hoạch khi xây bộ nhập kế hoạch. |
| Kết quả lựa chọn nhà thầu | Thử luồng hiển thị với ngày công bố, tên nhà thầu và mức giá có trong bản ghi tìm kiếm. Thu thập thêm kết quả theo từng lô trước khi làm thống kê giá và hồ sơ nhà thầu. |
| Hồ sơ mời thầu | Hiển thị trạng thái tài liệu từ tệp và văn bản thực sự đã lưu. Đợt nhập e-GP chỉ lấy danh mục. |

API Cơ hội chọn phiên bản có bản lưu trước khi áp dụng các bộ lọc. Nếu trùng mã và phiên bản giữa hai nguồn, ưu tiên bản từ DauThau.bid khi bản đó có tài liệu lưu. API tra cứu cũ vẫn hỗ trợ đọc theo từng phiên bản.

## Nhập hồ sơ từ DauThau.bid

Chạy từ thư mục dự án:

```bash
uv pip install --python backend/.venv/bin/python -r backend/requirements-import.txt
backend/.venv/bin/python backend/import_dauthau.py --until 2026-12-25
```

Bộ nhập mở trang OAuth và chờ cấp quyền đọc. Thông tin đăng nhập nằm trong phiên tiến trình. Mặc định tìm một trang cho mỗi lĩnh vực hàng hóa, xây lắp, tư vấn và phi tư vấn, rồi chọn tối đa 6 mã mới trên mỗi lĩnh vực. Kết quả phù hợp với mẫu kiểm thử, chưa đại diện cho toàn bộ thị trường. Ngày chặn mặc định là ngày hiện tại theo giờ Việt Nam. Có thể giảm cỡ mẫu bằng `--per-field 2` hoặc `--limit 4`.

SQLite lưu danh mục, mục lục, nội dung phần đã đọc và trạng thái từng tệp theo nguồn, mã TBMT và phiên bản. Hàng chờ được lưu trước khi đọc hồ sơ. Tệp đã lấy được nằm trong `data/collections/` với tên theo SHA-256. Batch lấy các phần nhận diện là Chương III/V hoặc tiêu chuẩn/yêu cầu kỹ thuật (tối đa 8 trang mỗi phần), tối đa 3 tệp PDF/DOCX/XLSX có liên kết trực tiếp từ e-GP mỗi gói. Vẫn lưu liên kết cho các tệp ngoài phạm vi tải của batch.

- `--resume` đọc các mã còn chờ mà không truy vấn tìm kiếm. Cần cấp quyền OAuth cho phiên mới.
- `--retry-files --code IB2600636833 --delay 4` thử lại các URL e-GP đã lưu của một gói, không dùng OAuth hoặc lượt MCP. Mỗi yêu cầu cách nhau ít nhất 4 giây. Bỏ `--code` để thử trên các thông báo đang hiển thị trong danh mục.
- `GET /api/procurement/notices?limit=30&offset=0` đọc danh mục và số liệu độ phủ. Có thể lọc bằng `sector`, `mode=online|offline` và `q` theo tên gói, mã hoặc bên mời thầu.
- `GET /api/procurement/notices/{code}/{version}` đọc chi tiết và trạng thái tài liệu của phiên bản. API trả thông tin và liên kết nguồn. Màn chi tiết có thể đọc bản trích và mở tệp qua API cục bộ khi hồ sơ đã được lưu.
- Sau khi cài `backend/requirements-import.txt`, kiểm thử từ thư mục `backend/` bằng `.venv/bin/python -m unittest -v test_procurement test_bid_workspace`.
