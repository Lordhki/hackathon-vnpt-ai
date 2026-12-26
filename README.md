# BidSphere

BidSphere giúp đội dự thầu tìm thông báo có tài liệu lưu, rà điều kiện và theo dõi quyết định cùng checklist.

Trang đầu **Tổng quan** dùng lô mô phỏng 500 mã. Có thể chọn kỳ, xem tập hồ sơ tạo ra từng số và tải bản HSMT ngay trong danh sách nguồn. Mục **Cơ hội** mở bản lưu thật. [API và ca kiểm mốc 2](plan/kiem-chung-moc-2.md) · [Thực hành fine-tune](plan/tinh-chinh-hsmt.md)

## Bắt đầu cho thành viên mới

1. Đọc [Bàn giao tái thiết BidSphere](docs/ban-giao-tai-thiet-bidsphere.md) để nắm phần Khoa đã làm, phần đang chờ và đề xuất chia việc cho nhóm bốn người.
2. Mở [bản đồ bố cục và plan từng trang](frontend/plan-bo-cuc-dashboard.md), [quy ước của repo](AGENTS.md), [điểm vào frontend](frontend/src/main.tsx) và [API backend](backend/main.py) khi nhận việc.
3. Cài theo [requirements backend](backend/requirements.txt), [requirements nhập dữ liệu và kiểm thử backend](backend/requirements-import.txt), [package.json](frontend/package.json) và [package-lock.json](frontend/package-lock.json). Xem [cấu hình Vite](frontend/vite.config.ts) nếu cần đổi URL backend.

Sau khi pull, backend dùng trực tiếp [database chính](data/workspace.sqlite3) và các PDF trong [kho tài liệu](data/collections/). Để thử thao tác ghi mà vẫn giữ file Git sạch, sao chép SQLite sang `data/workspace-local.sqlite3` và đặt `BIDSPHERE_DB` trỏ tới bản sao. Bản sao thử nghiệm và `docs/personal/` nằm ngoài Git. [Quy tắc Git ignore](.gitignore)

## Chạy thử

Chạy các lệnh từ thư mục gốc của repo. Mỗi dịch vụ dùng một terminal riêng.

### Terminal 1 · Chạy backend (BE)

Cần Python 3.12+ và `uv`. Lần đầu, tạo môi trường và cài thư viện:

```bash
uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv/bin/python -r backend/requirements.txt
```

Mỗi lần chạy backend:

```bash
backend/.venv/bin/uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Trên Windows, dùng PowerShell. `PYTHONUTF8` giúp đọc và in tiếng Việt đúng:

```powershell
uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv/Scripts/python.exe -r backend/requirements.txt
$env:PYTHONUTF8 = "1"
backend/.venv/Scripts/python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Mở [Swagger tại 127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) để kiểm tra backend. Backend dùng sẵn `data/workspace.sqlite3` và kho `data/collections/`. Cài Poppler (`pdftotext`, `pdftoppm`) khi cần đọc hoặc xem trước PDF. Để thử ghi với database riêng, thêm `BIDSPHERE_DB=data/workspace-local.sqlite3` trước lệnh khởi động sau khi tạo bản sao.

### Terminal 2 · Chạy frontend (FE)

Cần Node.js 22.12+. Chạy `npm ci` ở lần đầu hoặc khi lockfile thay đổi.

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Mở địa chỉ Vite in ra, mặc định là [127.0.0.1:5173/co-hoi](http://127.0.0.1:5173/co-hoi).

## BidTwin MVP

Xem [cách chạy với bản sao SQLite và trình diễn hai chế độ](backend/bidtwin/demo.md) và [kiến trúc, giới hạn và kết quả nghiệm thu](backend/bidtwin/acceptance.md). Mở Không gian dự thầu → Danh mục dự kiến. Dữ liệu thật dùng hồ sơ TV1. Dữ liệu mô phỏng giữ riêng A–D và lô 500 gói.

## Luồng dự thầu

- **Cơ hội** tìm, lọc và phân trang theo mã thông báo có trích đoạn hoặc tệp lưu. Bảng lấy một bản lưu đại diện mỗi mã và cho xem các bản lưu khác trong chi tiết.
- **Chi tiết thông báo** mở tài liệu, nguồn và lịch sử. Chọn **Đưa vào rà soát** để lưu gói vào hàng đợi của đội.
- **Không gian dự thầu** ưu tiên việc đang mở và quá hạn theo hạn nội bộ. Từ một việc, mở trực tiếp điều kiện, căn cứ và checklist. Trong mỗi gói, lưu quyết định kèm lý do và xem lịch sử.
- **Hồ sơ năng lực** lưu năng lực khai báo dùng chung. Giấy tờ chứng minh năng lực được nhập qua API và so với ngày đóng thầu của từng gói. [Cách tính và API](docs/minh-chung.md) **Danh mục dự kiến** chạy bộ mô phỏng A–D và hiển thị tập được chọn cùng giới hạn giờ, vốn và lý do từng gói.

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

Script truy vấn tuần tự qua cổng e-GP, chờ mặc định 4 giây giữa các trang và xử lý `429` theo `Retry-After` khi có. Có thể đặt `--delay` từ 3 giây trở lên. `--since` và `--until` lọc các trang đã đọc theo ngày Việt Nam, vì vậy `--max-pages` có thể làm một lần nhập kết thúc trước khi tới ngày cần tìm. Mỗi trang hợp lệ được ghi riêng. Chạy lại cùng mã và phiên bản sẽ bỏ qua bản đã đủ dữ liệu và chỉ bổ sung các trường nguồn mới điền được.

Mỗi lần chạy bắt đầu lại từ thông báo mới nhất và mặc định dừng sau 20 phiên bản hoặc 15 trang (5 thông báo mỗi trang). Vì vậy chạy lại ngay thường báo 0 mới. Muốn lấy thêm, tăng cả `--limit` và `--max-pages`, ví dụ `--since 2026-12-19 --limit 2000 --max-pages 400`.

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

SQLite lưu danh mục, mục lục, nội dung phần đã đọc và trạng thái từng tệp theo nguồn, mã TBMT và phiên bản. Hàng chờ được lưu trước khi đọc hồ sơ. Tệp đã lấy được nằm trong `data/collections/` với tên theo SHA-256. Batch lấy các phần nhận diện là Chương II/III/V, tiêu chuẩn đánh giá, yêu cầu kỹ thuật hoặc yêu cầu hợp đồng tương tự (tối đa 8 trang mỗi phần), tối đa 3 tệp PDF/DOCX/XLSX có liên kết trực tiếp từ e-GP mỗi gói. Vẫn lưu liên kết cho các tệp ngoài phạm vi tải của batch.

- `--code IB2600636833 IB2600644757` chỉ đọc hồ sơ của các mã đã có trong danh mục, theo thứ tự ghi, không gọi tìm kiếm. Theo [tài liệu API của DauThau.bid](https://dauthau.bid/tai-lieu-api) xem ngày 26/12/2026, gói Miễn phí có 30 lượt MCP mỗi tháng, đặt lại vào ngày 1. Mỗi lần tìm kiếm tính một lượt. Đọc hồ sơ tính một lượt cho mỗi gói thầu trong ngày, không kể số phần.
- `--resume` đọc các mã còn chờ mà không truy vấn tìm kiếm. Cần cấp quyền OAuth cho phiên mới.
- `--retry-files --code IB2600636833 --delay 4` tải mọi tệp còn thiếu của gói từ các URL e-GP đã lưu, không dùng OAuth hoặc lượt MCP. Chạy sau lệnh `--code` để có đủ tệp. Mỗi yêu cầu cách nhau ít nhất 4 giây. Bỏ `--code` để thử trên các thông báo đang hiển thị trong danh mục, tối đa 3 tệp mỗi gói.
- `GET /api/procurement/notices?limit=30&offset=0` đọc danh mục và số liệu độ phủ. Có thể lọc bằng `sector`, `mode=online|offline` và `q` theo tên gói, mã hoặc bên mời thầu.
- `GET /api/procurement/notices/{code}/{version}` đọc chi tiết và trạng thái tài liệu của phiên bản. API trả thông tin và liên kết nguồn. Màn chi tiết có thể đọc bản trích và mở tệp qua API cục bộ khi hồ sơ đã được lưu.
- Sau khi cài `backend/requirements-import.txt`, kiểm thử từ thư mục `backend/` bằng `.venv/bin/python -m unittest -v test_procurement test_bid_workspace test_bid_proof test_pdf_reading`.

### Đọc trước tài liệu đã lưu

```bash
backend/.venv/bin/python backend/read_documents.py --open-on 2027-01-08
```

Lệnh đọc mọi tệp đã lưu tới trang cuối, ghi chữ theo trang vào bảng `document_page`, rồi in điều kiện tìm được của từng gói còn nhận hồ sơ vào ngày đã chọn. Khi chạy lại, lệnh chỉ mở tệp mới và tệp còn trang chưa có chữ. Thêm `--again` để đọc lại tất cả. Lệnh ghi vào database đang dùng, nên hãy trỏ `BIDSPHERE_DB` tới bản sao khi chạy thử. Phần bóc tách lấy chữ qua [API theo trang](docs/chu-theo-trang.md).

Trang scan cần `pdftoppm`, Tesseract và [dữ liệu tiếng Việt](https://github.com/tesseract-ocr/tessdata_fast) đặt trong `data/sourcing/tessdata/`. Khi thiếu, lệnh vẫn chạy và ghi rõ trang nào cần OCR. Mỗi trang scan mất khoảng 3 giây, lệnh đọc tối đa 4 trang cùng lúc.

Cài trên Windows:

```powershell
winget install oschwartz10612.Poppler
winget install UB-Mannheim.TesseractOCR
New-Item -ItemType Directory -Force data/sourcing/tessdata
Invoke-WebRequest https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/vie.traineddata -OutFile data/sourcing/tessdata/vie.traineddata
```

Sau đó mở cửa sổ PowerShell mới để Windows nhận Poppler. Bộ cài Tesseract không tự thêm vào `PATH`, nên mỗi cửa sổ cần chạy thêm:

```powershell
$env:PATH += ";C:\Program Files\Tesseract-OCR"
```

### PDF mẫu

`backend/fetch_public_tenders.py` tải các PDF công khai mà `/api/public-tenders` và `/api/benchmark` đọc vào `data/`. Git bỏ qua các tệp này nên mỗi máy cần chạy lệnh một lần.
