# Trình diễn BidTwin MVP

## Chạy cục bộ

Từ gốc repo trên Linux, dùng Python 3.12 và Node 22.14. Cần mạng để cài gói lần đầu. Sau đó tính toán cục bộ, không cần khóa dịch vụ. Giữ nguyên thư mục data/collections. Tạo bản sao mới mỗi lần muốn trở về trạng thái ban đầu.

```bash
python3 -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install -r backend/requirements-import.txt
export BIDSPHERE_DB="$(mktemp -d)/workspace.sqlite3"
cp data/workspace.sqlite3 "$BIDSPHERE_DB"
# Với Poppler và Tesseract tiếng Việt, đọc trước tài liệu TV1 trên bản sao.
python backend/read_documents.py
python -c 'import pulp; print(pulp.PULP_CBC_CMD().available())'
python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Nếu lệnh kiểm tra CBC không in đường dẫn thực thi, kiểm tra PuLP 3.3.0 và quyền chạy CBC trên nền tảng sử dụng. API có thể dự phòng bằng Greedy. Cần CBC để tái lập benchmark. Mở terminal thứ hai tại gốc repo.

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Mở [Danh mục dự kiến](http://127.0.0.1:5173/du-thau/danh-muc) từ Không gian dự thầu. Nếu Vite chọn cổng khác, dùng cổng hiển thị khi chạy.

## Dữ liệu thật

Chọn **Dữ liệu thật**. Cần Poppler để đọc PDF, Tesseract với bộ vie để đọc ảnh scan. Xem [cài đặt](../../README.md#đọc-trước-tài-liệu-đã-lưu). Nếu thiếu công cụ, trang vẫn hiển thị phần đã đọc được và cảnh báo thiếu nguồn. Thời gian lấy theo giờ Việt Nam trên máy, không chỉnh đồng hồ để mở lại gói đã đóng.

1. Với bản chụp kiểm ngày 26/12/2026, có 21 mã lưu, 3 đang mở và 1 thuộc Hàng hóa. Mở **Điều kiện và minh chứng** ở IB2600636833/01, xem các năm 2023–2025, ngưỡng doanh thu, mốc nghiệm thu và cờ nhân sự đang chờ xác nhận. Chọn **Khám phá tất cả** rồi **Đối chiếu và chạy BidTwin** để xem cả ba gói. Sau các hạn 02 và 04/01/2027, số gói mở sẽ giảm.
2. **Mở rà soát** đi tới đúng mã/bản. Hồ sơ đội ở /nang-luc. TV1 quản lý giấy tờ qua [API minh chứng](../../docs/minh-chung.md), chưa có form web thêm giấy. Chỉ dùng chứng từ được phép sử dụng, xác nhận theo đúng bản tại màn rà. Khi quay lại Danh mục, mở lại Dữ liệu thật để đọc mới.
3. Với gói đủ điều kiện, nhập giờ và vốn từng gói, vốn đội và các ngày có giờ trống, chọn giá trị hoặc số gói rồi chạy lại. Không có giờ ngầm định. Giới hạn tổng giờ bằng tổng lịch. Gói thiếu dự toán không vào solver. Dự toán chỉ dùng trong lượt này. Không tự ghi Tham gia.
4. Bản SQLite chia sẻ không có đủ minh chứng, danh mục thật rỗng là kết quả mong đợi. Để kiểm đường chạy thành công, dùng Playwright bên dưới với hồ sơ thử biệt lập. Không đưa dữ liệu thử vào kho giấy tờ thật.

## Mô phỏng

1. Kiểm A+B ở tab A–D. Chuyển sang **Mô phỏng · Dữ liệu chung**. Kiểm 500 gói, 42 mở, 7 ứng viên Y tế, 0 đủ điều kiện. Mở căn cứ DEMO2-0001/01. Điểm mềm 100 vẫn phải rà HD01, BOQ và bảo lãnh. Bản 00 có ngưỡng doanh thu cũ.
2. Bật **Mô phỏng có giả định** rồi **Chạy BidTwin**. Kiểm 5 gói Y tế đủ điều kiện, 3 được chọn. Chọn thêm CNTT và viễn thông trong **Chọn ngành** để kiểm 12 ứng viên và 8 đủ điều kiện. Đổi sang **Khám phá tất cả** và chạy lại để kiểm 30 gói đủ điều kiện theo giả định và 12 còn chờ. Với 280 giờ, 2 tỷ đồng và mục tiêu giá trị, so 6 gói MILP với 3 gói Greedy. Giá trị cơ hội là tổng ngân sách gói. Chưa có ước lượng lợi nhuận hay xác suất thắng.
3. Đổi mục tiêu số gói để xem 9 so với 7. Chọn tổng điểm, thử 60/40 rồi 0/100. Xem gói thêm/bớt, giao hai danh mục, lịch thay đổi và chênh lệch giá trị. Điểm ở hai hệ trọng số khác nhau không so trực tiếp. Các lần chạy chỉ được giữ trong tab hiện tại.
4. Thử 150 giờ, hoặc mở Lịch chuẩn bị, nhập giờ từng ngày. Tổng vượt quỹ sẽ báo lỗi. Đặt vốn về 0 để kiểm danh mục rỗng do nguồn lực. Tắt giả định để trở về trạng thái thiếu căn cứ. Không lưu quyết định tham gia.
5. Đổi ngành qua PUT /api/r2/profile trên bản sao nếu muốn thử hồ sơ khác. Lấy sector, province, revenue, hours, capital, verified và revision từ GET /api/r2/profile, gửi đủ bảy trường. R2 dùng DOI-YT cùng r2_settings, tách khỏi hồ sơ văn bản của Không gian dự thầu. Mở lại tab dữ liệu chung để lấy hạn mức mới.

## Hợp đồng và giả định

Giữ GET /api/r2/portfolio và POST /api/portfolio như cũ. Giao diện mới gọi POST /api/r2/portfolio/bidtwin. Thử bằng lệnh sau hoặc gửi {} cho chế độ mặc định.

```bash
curl -s http://127.0.0.1:8000/api/r2/portfolio/bidtwin -H 'Content-Type: application/json' \
  -d '{"scope":"all","objective":"count","capital":2000000000,"hours":280,"sector":60,"province":40,"assume":true}'
```

- Lấy lô của hồ sơ, lọc đang mở và published ≤ as_of < closes. Chọn issued mới nhất không sau as_of, cùng ngày ưu tiên version số lớn. Khóa lô/mã/bản. Không có bản thì đánh dấu ? để rà. Mặc định lọc theo ngành hồ sơ trước khi đánh giá. Phạm vi và trọng số ngành độc lập. Vốn giữ đồng thời. Mọi số tiền R2 là VND nguyên. Prototype cũ chạy riêng ở đơn vị triệu.
- Cả bốn điều kiện nối bằng AND theo cấu trúc lô v1. NL01 so doanh thu DT01 đã đối chiếu năm 2025. NL02 so HD01 có giá trị, có xác nhận và còn hiệu lực đến ngày đóng. Giữ trạng thái cần rà nếu review của đúng bản ghi Bổ sung hoặc lý do chờ HD01. KT01 cần xác nhận toàn bộ phụ lục BOQ, TC01 cần hiệu lực bảo lãnh. Điều khoản lạ, thiếu, trùng, sai đơn vị hoặc hồ sơ chưa xác minh không tạo PASS. FAIL đã xác minh loại gói ngay cả khi còn điều khoản UNKNOWN.
- assume chỉ bổ sung giả định cho HD01 thiếu nhãn nhưng có dữ liệu và không chờ xác minh, BOQ có dòng và bảo lãnh bằng ngưỡng. Mỗi lá giả định có rule.simulated, trạng thái tổng hợp gốc ở items[id].original. Không ghi giả định vào SQLite. Không diễn giải giả định là xác nhận của người thật.
- Hai tiêu chí bằng 1 khi trùng ngành hoặc trùng tỉnh tương ứng, khác là 0. Trọng số từng tiêu chí 0–100, tổng dương. Chia tổng có trọng số cho tổng trọng số quan sát được. Độ phủ là tỷ lệ trọng số quan sát được. Mục tiêu score yêu cầu đủ 100% và cộng điểm nguyên thang 10.000, UI chia 100. Không cộng điểm kỹ thuật, vốn hay giờ. Trọng số ví dụ chưa được kiểm định.
- calendar tùy chọn là ánh xạ ngày ISO sang giờ nguyên không âm, ngày bỏ trống có 0 giờ. Ví dụ {"2026-12-26":17}. Tổng không vượt hours. Mặc định chia đều từ ngày chụp tới trước ngày đóng cuối cùng, dư mỗi ngày đầu thêm 1 giờ, kể cả cuối tuần. Vì chỉ có ngày, không tính giờ làm trong ngày đóng. Việc có thể chia, tất cả sẵn sàng từ đầu, chưa phân vai. usage dùng ngày chuẩn bị cuối cùng, kiểm tổng tích lũy theo hạn.
- status bằng empty khi không có đầu vào đủ điều kiện. optimal chọn milp. incomplete, unavailable hoặc solver_error chọn greedy, không tuyên bố tối ưu. Ngân sách CBC mềm 5 giây. Trên R2 value chỉ tối ưu giá trị, không khóa đẳng thức VND lớn để phá hòa vì CBC từng báo vô nghiệm ở pha phụ tại 150 và 200 giờ. Có thể có nhiều tập cùng giá trị. score và count giữ quy tắc phá hòa cũ. Danh sách blocked_if_added chỉ các giới hạn sẽ vượt nếu thêm trực tiếp. Kết quả là đề xuất.

## Kiểm tra lại

Dừng backend và chạy từ terminal đầu tiên còn BIDSPHERE_DB và môi trường Python đã kích hoạt. Playwright tự seed DB tạm riêng.

```bash
(cd backend && python -m unittest discover -v)
(cd backend && python -m bidtwin.experiment > /tmp/prototype.json)
(cd backend && python -m bidtwin.shared_benchmark > /tmp/shared.json)
cd frontend
npm run build
npx playwright install chromium
npx playwright test
```

Xem [nghiệm thu MVP](acceptance.md), [kiểm kê](audit.md) và [kết quả đo](shared-report.md). TV1 cần cung cấp giờ đóng và múi giờ, mã nguồn/bản ổn định, cờ chờ có cấu trúc thay cho câu tiếng Việt, lịch thực theo vai trò và xác nhận dự toán giờ/vốn. TV2 cần gắn điều khoản bắt buộc, nhóm AND/OR, fingerprint hồ sơ, kỳ doanh thu, nguồn xác nhận HD01, đối chiếu BOQ từng dòng, bảo lãnh, hạn và xung đột theo bản. Chủ nghiệp vụ cần xác nhận trọng số, phạm vi ngành và quyền quyết định trước khi dùng cho người thật.

Để kiểm benchmark PDF cũ mà không ghi đè benchmark và đáp án trong repo, chạy từ gốc repo sau khi kích hoạt môi trường Python. Riêng bước tải PDF cần mạng.

```bash
scratch="$(mktemp -d)"
mkdir -p "$scratch/backend" "$scratch/data"
cp backend/{engine,fetch_public_tenders,benchmark}.py "$scratch/backend/"
cp data/{sources,answers,public_tenders,public_tender_answers}.json "$scratch/data/"
python "$scratch/backend/fetch_public_tenders.py"
python "$scratch/backend/benchmark.py"
cmp data/benchmark.json "$scratch/data/benchmark.json"
```
