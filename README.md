# BidSphere

Bản web vòng 1 cho luồng **Cơ hội → Hồ sơ mời thầu → Minh chứng → Danh mục dự thầu**.

## Chạy thử

Cần Node.js 22.12+, Python 3.12+, `uv` và Poppler (`pdftotext`, `pdftoppm`). Chạy từ thư mục dự án:

```bash
uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv/bin/python -r backend/requirements.txt
backend/.venv/bin/python backend/fetch_public_tenders.py
backend/.venv/bin/uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Mở terminal thứ hai:

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Mở địa chỉ Vite in ra, mặc định là `http://127.0.0.1:5173`. Backend lưu trạng thái trong `data/workspace.sqlite3`. Mặc định các minh chứng mẫu đã được xác nhận. Khi gói B đang chờ, mở **Minh chứng → Xác nhận đủ minh chứng** để chạy lại ca chính.

Màn **Cơ hội** mặc định đọc danh mục từ SQLite qua API. Trên bản sao mới, hãy nhập dữ liệu theo hướng dẫn bên dưới hoặc chọn **Hồ sơ công khai** để mở bộ CNTT có sẵn. Chuyển sang **Gói mô phỏng** để chạy ca A+B → A+D. Lệnh tải ở trên chuẩn bị bộ PDF CNTT. Nếu bản sao workspace thiếu PDF của bộ thử cũ, tải từ URL trong [data/sources.json](data/sources.json) và lưu đúng tên ghi ở trường `file`. Bản công khai chỉ được dùng làm nguồn đối chiếu trong bản chạy cục bộ. Khi chia sẻ bài thi, ưu tiên trích dẫn trang và URL cơ quan phát hành.

## Nghiệm thu

Dừng bản backend và Vite preview chạy tay trên cổng 8000 và 4173. Playwright sẽ khởi động cả hai với cơ sở dữ liệu thử riêng. Chuẩn bị bộ PDF CNTT và hai PDF ghi trong `data/sources.json` trước khi chạy các bài đối chiếu tài liệu.

Chạy phép đo đọc hồ sơ từ thư mục gốc sau khi có đủ PDF:

```bash
backend/.venv/bin/python backend/benchmark.py
```

```bash
cd frontend
npm run build
npx playwright install chromium
npx playwright test
```

- [Dữ liệu và đáp án](data/answers.json)

## Nhập hồ sơ từ DauThau.bid

Chạy từ thư mục dự án:

```bash
uv pip install --python backend/.venv/bin/python -r backend/requirements-import.txt
backend/.venv/bin/python backend/import_dauthau.py --until 2026-12-25
```

Bộ nhập mở trang OAuth và chờ cấp quyền đọc. Thông tin đăng nhập nằm trong phiên tiến trình. Mặc định tìm một trang cho mỗi lĩnh vực hàng hóa, xây lắp, tư vấn và phi tư vấn, rồi chọn tối đa 6 mã mới trên mỗi lĩnh vực. Kết quả phù hợp với mẫu kiểm thử, chưa đại diện cho toàn bộ thị trường. Ngày chặn mặc định là ngày hiện tại theo giờ Việt Nam. Có thể giảm cỡ mẫu bằng `--per-field 2` hoặc `--limit 4`.

SQLite lưu danh mục, mục lục, nội dung phần đã đọc và trạng thái từng tệp theo nguồn, mã TBMT và phiên bản. Hàng chờ được lưu trước khi đọc hồ sơ. Tệp đã lấy được nằm trong `data/collections/` với tên theo SHA-256. Batch lấy các phần nhận diện là Chương III/V hoặc tiêu chuẩn/yêu cầu kỹ thuật (tối đa 8 trang mỗi phần), tối đa 3 tệp PDF/DOCX/XLSX có liên kết trực tiếp từ e-GP mỗi gói. Vẫn lưu liên kết cho các tệp ngoài phạm vi tải của batch.

- `--resume` đọc các mã còn chờ mà không truy vấn tìm kiếm. Cần cấp quyền OAuth cho phiên mới.
- `--retry-files` tải lại các tệp có URL e-GP đã lưu, không dùng OAuth hoặc lượt MCP.
- `GET /api/procurement/notices?limit=30&offset=0` đọc danh mục và số liệu độ phủ. Có thể lọc bằng `sector`.
- `GET /api/procurement/notices/{code}/{version}` đọc chi tiết và trạng thái tài liệu của phiên bản. API trả thông tin và liên kết nguồn. Màn chi tiết có thể đọc bản trích và mở tệp qua API cục bộ khi hồ sơ đã được lưu.
- Sau khi cài `backend/requirements-import.txt`, kiểm thử từ thư mục `backend/` bằng `.venv/bin/python -m unittest -v test_procurement`.
