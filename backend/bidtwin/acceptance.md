# BidTwin MVP · Nghiệm thu ngày 26/12/2026

**Đóng băng tính năng để review.** Phạm vi sau mốc này gồm sửa lỗi, tài liệu, benchmark và chuẩn bị trình diễn. [Chạy demo](demo.md) · [Kiểm kê demo2](audit.md) · [Mốc trước TV1](shared-report.md).

## Hợp nhất

Đã đối chiếu các SHA trên Lordhki và duckhoa206 trước khi làm. Nhánh feature/bidtwin-final xuất phát từ 73d0dda. Kiểm tra git merge-base --is-ancestor xác nhận d0ebe6c (nhập) → 2409474 (PDF) → 423d551 (minh chứng). Merge duy nhất nhánh cuối vào nhánh tích hợp tại d1bd0c3. Giữ nguyên main 2cca1de và các nhánh TV1.

Chỉ backend/requirements.txt xung đột. Giữ cả PuLP 3.3.0 và tzdata trên Windows. Plan Không gian ghép tự động, sau đó bổ sung luồng nghiệm thu. Giữ API thêm, thay tệp, xác nhận, ngừng dùng giấy tờ của TV1. Không ghi đè benchmark, dữ liệu hoặc review cũ. Đổi fingerprint để gắn cả nguồn, mã, phiên bản, ghi chú đọc, kỳ và mốc nghiệm thu. Xác nhận theo fingerprint cũ phải rà lại.

## Hai đường dữ liệu

| | Dữ liệu thật | Mô phỏng chung |
|---|---|---|
| POST | /api/r2/portfolio/workspace | /api/r2/portfolio/bidtwin |
| Gói | Bản đại diện mới nhất có tài liệu của procurement, xem qua saved_notices và notice_detail | demo2_tender và demo2_revision tại as_of của lô |
| Năng lực | bid_team_profile, bid_proof, xác nhận từng điều khoản và quyết định TV1 | demo2_profile DOI-YT với r2_settings và demo2_review |
| Lịch | Giờ đội theo ngày, dự toán theo từng bản, từ người dùng trong lượt chạy | Cho phép chia đều quỹ giờ theo kỳ có ghi giả định |
| Mục tiêu | Giá trị VND hoặc số gói | Giá trị VND, tổng điểm, số gói |
| Đồng hồ | Thời gian Việt Nam của máy, cần giờ đóng chính xác | Mốc lô 26/12/2026 |

Hai đường không sao chép hồ sơ qua lại. API thật từ chối trường assume, điểm hoặc minh chứng gửi trực tiếp từ client. A–D tiếp tục qua /api/portfolio, đơn vị triệu. GET /api/r2/portfolio vẫn là luồng cũ, không dùng để kết luận đủ điều kiện thật.

**Phạm vi** dùng scope bằng profile (mặc định, so tên sau khi bỏ khoảng trắng đầu cuối và bỏ phân biệt hoa thường), selected kèm sectors là danh sách tên ngành, hoặc all khi khám phá. Nếu focus là mô tả tự do, chọn ngành thủ công. Lọc trước khi cho vào engine. Điểm mềm ngành trong mô phỏng vẫn so với hồ sơ gốc. Chọn thêm CNTT không tự cộng điểm CNTT cho hồ sơ Y tế. Mô phỏng giữ cùng kỳ lịch của lô để so các phạm vi.

**Đối chiếu thật** đi từ văn bản theo trang, Webform → bid_workspace.assess → bid_proof.matched và verdict → bidtwin.workspace → cây AND của evaluation → portfolio. Dùng đúng nguồn, mã, bản, dấu vân tay của hồ sơ, điều khoản, giấy tờ được dùng, xác nhận và quyết định. Mỗi lần chạy đọc lại. Khóa items là khóa bất biến cho dự toán của lượt đó, không tự ghép theo mã khi căn cứ đổi. Thiếu bản, bản cũ, đã đóng, hủy, đã trao, hồ sơ cần rà lại, tài liệu chưa đọc đủ, quyết định cần bổ sung hoặc không tham gia đều không được đề xuất.

- Doanh thu cần kỳ được nêu rõ và đủ báo cáo đã xác nhận theo quy ước năm tài chính TV1. Số tự khai thấp hoặc thiếu giấy không tạo FAIL. Doanh thu được chứng minh thấp hơn ngưỡng mới tạo FAIL. Hợp đồng phải đạt ngưỡng và nghiệm thu đúng khoảng, chuyên viên kiểm tính tương tự. Hợp đồng nhỏ không chứng minh đội không có hợp đồng lớn hơn.
- Nhân sự kiểm giấy còn hạn vào ngày đóng, sau đó người rà xác nhận vị trí. Chỉ cờ isPersonnel bằng 0 không mâu thuẫn cùng xác nhận đúng bản mới cho NOT REQUIRED. Loại lá này khỏi AND. Không suy từ ô trống. Điều khoản thiếu, xung đột, thiếu tệp, kỳ tạm tính, dẫn chiếu E-TBMT hoặc chưa xác nhận là UNKNOWN.
- Bảo đảm, kỹ thuật và tài liệu cần trích đoạn cùng xác nhận thủ công. Bảo đảm cần có thông số, không tự kết luận từ câu dẫn chiếu. Chưa có kho chứng thư bảo lãnh hoặc đối chiếu kỹ thuật theo dòng trong TV1. PASS là kết quả của quy trình kiểm nội bộ, không đảm bảo mọi điều khoản trong hồ sơ gốc đã được trích.
- Cấu hình thật có thể gửi {} để xem. Khi có gói đạt, gửi capital, calendar và estimates với khóa lấy nguyên từ items, mỗi dự toán gồm hours dương và capital không âm. Ngày chưa nhập có 0 giờ. Hoàn tất trước ngày đóng, không xoay vòng vốn. Thiếu giá VND chặn mục tiêu giá trị. Mỗi phương án phải qua kiểm vốn, giờ và các hạn tích lũy. Không tạo điểm cho hồ sơ thật thiếu dữ liệu chuẩn hóa.
- Dùng lại MILP/CBC với Greedy dự phòng. Giữ ngân sách mềm 5 giây. Phân biệt unavailable (không import PuLP), solver_error (thực thi lỗi), incomplete (chưa tối ưu xong). Quyết định cuối thuộc về chuyên viên. Không tự lưu lựa chọn.

## Kết quả đo

Từ bản sao workspace.sqlite3 có SHA-256 3c77265c1d1214cec6a4e3b9907c17d17eedc263855767823c9453116b421458. Đã chạy read_documents.py với Poppler và Tesseract tiếng Việt trên 23 tệp, 71 trang gồm 56 trang có lớp chữ và 15 trang qua OCR. Không còn trang xếp hàng OCR. Đã sửa trường hợp OCR chỉ ra ký hiệu làm mất lớp chữ ngắn. Chưa đo độ chính xác nhận dạng từng ký tự.

Có 21 mã thật có tài liệu và 3 mã mở trong ngày kiểm. Focus hàng hóa khớp IB2600636833/01. Khám phá thêm IB2600645941/00 và IB2600644757/00. Không có giấy tờ trong bid_proof trên bản gốc và cả ba thiếu căn cứ bảo đảm, nên 0 gói vào solver. Kiểm cả hai chế độ trên Chromium với bản sao đã đọc trang, gồm chiều rộng 390 px. Đường thành công qua TV1 sử dụng fixture trong DB Playwright tạm, không phải bằng chứng năng lực của doanh nghiệp.

**Mô phỏng** có 500 gói, 42 gói mở, 18 kịch bản. Giữ 15 kịch bản trước với cùng phạm vi, mã chọn và mục tiêu khớp kết quả 73d0dda. Thêm 3 ca phạm vi. default trong JSON giữ nghĩa lịch sử là tất cả ngành không giả định, profile_strict là mặc định giao diện. Bảng sau dùng 280 giờ và 2 tỷ VND, trừ dòng đầu đều có giả định. Thời gian ms của một lượt đánh giá và giải, không gồm mạng hay SQL.

| Phạm vi / mục tiêu | Ứng viên | Vào solver | Chọn Greedy / MILP | Mục tiêu MILP | Giờ / vốn VND MILP | ms Greedy / MILP |
|---|---:|---:|---:|---:|---:|---:|
| Y tế, không giả định | 7 | 0 | 0 / — | — | — | 0,11 / — |
| Y tế, giá trị | 7 | 5 | 3 / 3 | 693.548.092 đ | 90 / 138.709.617 | 0,18 / 4,76 |
| Y tế và CNTT, giá trị | 12 | 8 | 4 / 4 | 288.086.711.210 đ | 109 / 1.591.289.741 | 0,27 / 5,67 |
| Tất cả, giá trị | 42 | 30 | 3 / 6 | 290.128.908.840 đ | 195 / 1.999.729.267 | 0,79 / 375,61 |
| Tất cả, tổng điểm 60/40 | 42 | 30 | 6 / 4 | 220 điểm | 122 / 491.671.737 | 1,13 / 27,68 |
| Tất cả, số gói | 42 | 30 | 7 / 9 | 9 gói | 194 / 1.563.518.057 | 0,79 / 46,85 |

Hai lần chạy từng thuật toán cho cùng tập mã. Không phát hiện vi phạm khi kiểm lại vốn và phân bổ giờ theo hạn sớm nhất. Có lý do cho mọi ứng viên. Gap Greedy so với CBC ở ba dòng cuối lần lượt 0,0501%, 0% và 22,2222%. CBC báo optimal ở các lượt MILP. Vét cạn trên 5 gói đủ điều kiện Y tế khớp cả ba mục tiêu (693.548.092 đồng, 180 điểm và 3 gói). Không chạy solver độc lập lần nữa cho 30 gói trong lượt nghiệm thu này.

## Hồi quy và giới hạn

- 94/94 unittest ở cả hai cấu hình có và không có Tesseract. Đã thử thiếu PuLP trong môi trường tách gói, ca lỗi thực thi được bỏ qua đúng khi thiếu PuLP. Khi có PuLP, giả lập OSError và timeout cực ngắn thành công.
- A–D 5/5, prototype đến 100 gói, 7 kịch bản độ nhạy. Tải 7 PDF công khai sang thư mục tạm, chạy benchmark.py, so sánh byte cho kết quả trùng data/benchmark.json. Giữ nguyên lỗi bỏ sót giá trị bảo đảm ở it-server-2021 trang 29, nơi số và chữ mâu thuẫn. Không sửa đáp án.
- Typecheck và build thành công. Playwright 22/22, gồm luồng tạo giấy, gắn tệp thử, xác nhận, đối chiếu, nhập dự toán, chọn và thu hồi minh chứng. Test nhập dữ liệu dùng nguồn giả lập. Không chạy nhập hàng loạt vào hệ thống thật.
- Một đội TV1, chưa có xác thực nhiều đội, chưa kiểm chuyên môn với người thật hay đối soát mọi sửa đổi trực tuyến. Hệ thống chỉ thấy phiên bản có bản lưu. Chưa hỗ trợ lịch theo vai trò, quyền duyệt, kết luận pháp lý, dự báo lợi nhuận hoặc xác suất thắng. Chưa kiểm trên máy khác. Trọng số và ước lượng nguồn lực cần người dùng xác nhận.
