# BidSphere — Kế hoạch triển khai web và chuẩn bị proposal

> Kế hoạch triển khai và checklist chuẩn bị hồ sơ vòng 1 của BidSphere.

**Mục tiêu trước mắt:** hoàn thành một bản web BidSphere có thể thao tác và kiểm chứng. Dùng kết quả chạy, ảnh giao diện và lỗi quan sát được để viết proposal Việt–Anh sau khi nghiệm thu web.

BidSphere phục vụ trưởng nhóm dự thầu. **BidChain** đọc hồ sơ và đối chiếu minh chứng. **BidTwin** dùng trạng thái hồ sơ để đề xuất danh mục gói trong giới hạn giờ và vốn. Người dùng có thể lần từ một quyết định về chứng từ và điều khoản gốc.

Kế hoạch dành cho một người triển khai. **Web hoàn thành** ở đây là bản dùng được để chứng minh giá trị của sản phẩm tại vòng 1. Phạm vi 11 module định hướng sản phẩm và được triển khai theo từng mốc bên dưới.

## 1. Phạm vi dashboard

Khi triển khai hoặc chỉnh giao diện, bám bảng màu và token của [stylesheet dashboard](frontend/src/styles.css).

Trang đầu là **Cơ hội**, với bộ lọc, bảng gói thầu và thông tin sắp đóng thầu. Thanh bên gồm **Cơ hội**, **Hồ sơ năng lực** và **Danh mục dự thầu**. **Tài chính** xuất hiện khi có luồng dòng tiền. Không gian một gói dùng các tab **Tổng quan**, **Hồ sơ mời thầu**, **Minh chứng**, **Công việc**, **Đánh giá** và, khi triển khai, **Bản thảo**. Màn **Kiểm thử** nằm trong chế độ trình diễn.

| Module gốc          | Vị trí và hành vi                                                                                                                    | Mốc        |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ----------- |
| Opportunity Radar    | **Cơ hội**. Tìm, lọc, sắp xếp và mở các gói nạp sẵn có nguồn hoặc có nhãn mô phỏng.                             | Web vòng 1 |
| Tender Reader        | **Hồ sơ mời thầu**. Xem PDF cạnh điều kiện, mở đúng trang và sửa kết quả trích.                                    | Web vòng 1 |
| Evidence Graph       | **Minh chứng**, **Hồ sơ năng lực**. Nối yêu cầu với chứng từ, mở ngược các gói tham chiếu cùng chứng từ. | Web vòng 1 |
| Compliance Workspace | **Công việc**. Hiển thị mục cần bổ sung hoặc xác minh phát sinh từ điều kiện.                                        | Web vòng 1 |
| Bid/No-Bid Engine    | **Đánh giá**. Đề xuất theo, chờ hoặc bỏ qua một gói và hiển thị lý do.                                              | Web vòng 1 |
| Portfolio Optimizer  | **Danh mục dự thầu**. Sửa quỹ giờ/vốn, so các tổ hợp và xem lý do giữ hoặc loại từng gói.                         | Web vòng 1 |
| Bid Draft            | **Bản thảo**. Tạo nháp một mục hồ sơ từ minh chứng đã duyệt, mở được nguồn từng phần.                          | MVP vòng 2 |
| Financial Simulator  | **Tài chính → Dòng tiền**. Mô phỏng một lịch dòng tiền và chỉ ra mốc vượt hạn mức.                               | MVP vòng 2 |
| BFSI Pack            | **Tài chính → Bảo lãnh**. Chuẩn bị bộ hồ sơ trình ngân hàng sau khi người phụ trách duyệt.                       | Mở rộng   |
| Competition Scenario | **Đánh giá → Gói tương tự**. Đối chiếu gói lịch sử có căn cứ về nguồn và độ tương đồng.                  | Mở rộng   |
| Buyer Review         | **Rà soát hồ sơ**. Không gian riêng của bên mời thầu, đánh dấu điều khoản để chuyên gia xem lại.               | Mở rộng   |

## 2. Checklist xây web trước

### A. Khóa dữ liệu và khởi tạo

- [X] Lưu hai hồ sơ công khai có trường bảo đảm tương đương. Dùng hồ sơ TP. Lạng Sơn để phát triển và hồ sơ thuê máy chủ VISTA để kiểm tra giữ riêng. Hai hồ sơ khác loại công việc. Giữ bản PDF để chạy cục bộ và dẫn URL nguồn khi chia sẻ.
- [X] Gán nhãn trước các trường hẹp có thể đo, ưu tiên số tiền bảo đảm và thời hạn. Ghi giá trị, đơn vị, trang và đoạn nguồn. Chuẩn bị riêng điều kiện về hợp đồng tương tự cho ca xuyên module.
- [X] Nạp bộ A–D từ sáng kiến gốc, một hồ sơ năng lực giả lập và các kịch bản giờ/vốn. Lập bảng tính độc lập cho đủ 16 tổ hợp.
- [X] Khởi tạo `frontend/` bằng `python3 <skill-dir>/scripts/scaffold.py ./frontend`. Dùng React/Vite, TypeScript, DashboardShell, sidebar, sheet mobile, toolbar, theme và primitive shadcn/Radix. Lấy thêm bảng, lịch, form và mẫu danh sách–chi tiết từ frontend đầy đủ của skill, giữ ghi công đi kèm.
- [X] Dựng FastAPI + SQLite và ghi cách chạy frontend, backend và dữ liệu mẫu. Thử trang Cơ hội bằng Playwright CLI ngay khi có shell.

### B. Nối nghiệp vụ từ hồ sơ đến quyết định

- [X] Dựng **Cơ hội** làm trang mặc định. Tìm/lọc và mở gói được. Khi quay lại giữ bộ lọc và gói đã chọn.
- [X] Dựng **Hồ sơ mời thầu**. Đọc PDF có lớp chữ trong phạm vi đã chọn, lưu trường trích, trang và đoạn nguồn. Ghi rõ phương thức tạo từng dòng: nhập tay, quy tắc hoặc VNPT AI khi có tích hợp.
- [X] Dựng **Hồ sơ năng lực**, **Minh chứng** và **Công việc**. Lưu liên kết điều kiện–chứng từ. Khi minh chứng chưa được xác minh, điều kiện bắt buộc chờ xử lý và công việc tương ứng hiện trên gói liên quan.
- [X] Dựng **Đánh giá** và **Danh mục dự thầu**. Chỉ đưa các gói đủ căn cứ vào tập ứng viên. Duyệt các tổ hợp thỏa giờ và vốn, chọn tổng giá trị cơ hội cao nhất. Nếu hòa, ưu tiên ít giờ hơn, rồi ít vốn hơn, rồi mã gói theo thứ tự.
- [X] Dùng API chung cho danh sách/chi tiết gói, cập nhật minh chứng và tính danh mục. Trả về tập gói, tổng giá trị cơ hội, giờ, vốn và lý do tạm giữ hoặc loại. Lưu trạng thái để kiểm tra sau khi tải lại.
- [X] Xử lý PDF thiếu lớp chữ, điều kiện thiếu nguồn, không có tổ hợp khả thi và lỗi API. Hiển thị bước tiếp theo và giữ kết quả đã duyệt khi tác vụ đọc mới lỗi.

### C. Chạy thử và nghiệm thu web

- [X] **BidChain:** đo trên tài liệu giữ riêng. Ghi số trường đúng, sai, bỏ sót và đúng trang theo đáp án đã khóa. Chỉ chấm điều kiện tự trích và lưu một ví dụ đúng cùng một lỗi nếu có.
- [X] **BidTwin:** so cách chọn gói giá trị cao nhất trước với bộ tối ưu trên cùng dữ liệu. Đối chiếu bảng 16 tổ hợp, ghi giá trị cơ hội, giờ, vốn và số vi phạm. Báo cả ca cải thiện và ca bằng nhau.
- [X] **Ca đối chứng:** với 340 giờ và 2,5 tỷ vốn, đáp án giả lập là B+D (12,4 tỷ) theo cách chọn gói lớn trước và A+C+D (12,9 tỷ) theo bộ tối ưu. Thêm ca 260 giờ, 2 tỷ vốn, hai cách cùng chọn B+C.
- [X] **Ca trình diễn:** với 280 giờ, 2 tỷ vốn và đủ minh chứng, danh mục là A+B. Chuyển minh chứng bắt buộc của B sang cần xác minh. Công việc xuất hiện, B chuyển sang chờ và danh mục thành A+D. Từ kết quả mở lại đúng chứng từ và điều khoản.
- [ ] **Đo thao tác nội bộ:** thử PDF + bảng tính và web trên hai tác vụ tương đương. Ghi thời gian, lỗi và phần nạp sẵn. Gắn nhãn thử nghiệm một người.
- [X] **Playwright CLI theo từng mốc:** chạy `npx playwright test` trong `frontend/` khi xong shell, không gian gói và luồng danh mục. Kiểm tra desktop/mobile, sáng/tối, focus, bộ lọc được giữ, lưu sau tải lại, nguồn trích dẫn, ca A+B → A+D và thử lại khi lỗi. Chụp và mở ảnh để rà bố cục.
- [X] Chạy typecheck, build và Playwright trên bản dùng trình diễn. Lưu kết quả theo mã mẫu, ảnh trước/sau và hướng dẫn tái hiện. Nếu màn Kiểm thử chưa hoàn thiện, dùng bảng kết quả đã lưu để phục vụ proposal.

**Điều kiện chuyển sang proposal:** bản web mở được từ một phiên mới, chạy xuyên suốt ca chính, lưu được kết quả khi tải lại và cho phép kiểm tra điều khoản gốc. Có kết quả thực đo cho BidChain và BidTwin, ảnh từ bản đã chạy và danh sách giới hạn của phép thử. Các giá trị gói trong kịch bản là giá trị cơ hội giả lập.

> Bản web và kết quả kỹ thuật đã có. Phép đo thời gian do người thao tác vẫn để mở. Xem kết quả nghiệm thu đã ghi trong dự án.

### D. Mở rộng dataset theo lĩnh vực

- [X] Nạp 5 hồ sơ công khai thuộc lĩnh vực công nghệ thông tin vào **Cơ hội**. Gắn tài liệu theo từng gói và giữ bộ mô phỏng riêng.
- [X] Chạy lại phép đo BidChain trên dataset CNTT. Ghi trường đọc đúng, bỏ sót, đúng trang và để trống đúng. Ghi rõ nguồn chung, cỡ mẫu và hồ sơ từng dùng trong đánh giá trước.
- [ ] Xây kịch bản BidTwin cho các gói thật sau khi xác định đủ giá trị gói và giả định năng lực. Báo riêng dữ liệu nguồn và đầu vào mô phỏng.

## 3. Checklist viết proposal sau khi web đã nghiệm thu

- [ ] Trình bày bảng đối chứng trên cùng đầu vào, đáp án kiểm tra độc lập và một mã mẫu có thể mở lại trên web. Báo cỡ mẫu, lỗi và đánh đổi quan sát được.
- [ ] Trình bày **Tính phù hợp** bằng người dùng đích và một ca công khai có nguồn. Nêu rõ phạm vi ca đó chứng minh được, nhất là khi mô phỏng nguồn lực dùng giả định.
- [ ] Trình bày **Giá trị** bằng thời gian, sai sót và quyết định gói. Trình bày **Đổi mới** bằng luồng chứng từ làm đổi danh mục và bảng đối chiếu có căn cứ.
- [ ] Trình bày **Phương pháp AI** bằng mẫu đầu vào/đầu ra, kết quả trích xuất, phần người duyệt và phương án tích hợp VNPT. Dùng kiến trúc, ảnh dashboard, nguồn dữ liệu và các ca lỗi cho **Thiết kế** và **Khả thi**.
- [ ] Hoàn thiện DOCX và bộ slide Việt–Anh từ cùng số liệu. Kiểm tra nguồn, khả năng mở ảnh/demo và trường tải tệp theo giờ khóa cổng vòng 1 ngày 26/12/2026.

## 4. Sau vòng 1

- [ ] Nếu vào Top 20, xác nhận mô-đun VNPT AI thực cấp, nối vào bước đọc tài liệu và chạy lại tập đáp án. Ghi chất lượng, độ trễ và lỗi.
- [ ] Hoàn thiện nhập PDF mới, lịch sử duyệt, bản thảo có nguồn và một kịch bản dòng tiền. Bàn giao web tương tác và thuyết minh MVP Việt–Anh theo hạn vòng 2 ngày 02/01/2027.
- [ ] Sau MVP web, mở rộng bảo lãnh, gói tương tự và không gian bên mời thầu theo dữ liệu và quyền sử dụng. App di động dùng chung backend, ưu tiên nhận việc bổ sung chứng từ và duyệt đề xuất.

## Tài liệu tham chiếu

- Skill `frontend-dashboard-template`
- [Thể lệ và tiêu chí Track 1](https://vnptai.io/sovereign-intelligence-now)
