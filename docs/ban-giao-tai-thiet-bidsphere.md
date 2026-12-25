# Bàn giao tái thiết BidSphere cho nhóm 4 người

Cập nhật **25/12/2026**. Phạm vi từ lúc Khoa quay lại chốt yêu cầu và tái thiết BidSphere. Tài liệu này là điểm bắt đầu cho người tiếp quản. Bản chạy hiện phục vụ demo nội bộ cho một đội dự thầu.

## Khoa đã làm gì

1. **Chốt nền sản phẩm.** Chọn luồng chính cho chuyên viên và trưởng nhóm dự thầu: tìm gói còn phù hợp, mở đúng phiên bản E-HSMT, rà điều kiện với minh chứng, lưu quyết định có lý do và giao việc. Tách Cơ hội (tra cứu bên ngoài), Không gian dự thầu (việc của đội) và Hồ sơ năng lực (đầu vào dùng chung). Chốt tiêu chí trước khi viết màn và phân bổ dashboard theo IDV.
2. **Làm lại lát cắt P0 từ giao diện đến API.** Một mã thông báo có một bản đại diện trong danh mục có bản lưu, chọn bản trước khi lọc và phân trang. Chi tiết giữ lịch sử bản khác và đường dẫn nguồn. Không gian có hành động đưa vào rà, checklist theo điều kiện, người phụ trách, hạn, xác nhận và lịch sử quyết định. Ghi revision/fingerprint để phát hiện căn cứ hoặc bản ghi đã đổi khi lưu.
3. **Cân lại bố cục và mở rộng điều hướng.** Cơ hội theo thứ tự bộ lọc → biểu đồ → bảng, chi tiết hai cột bằng nhau. Không gian và Hồ sơ năng lực 60/40 trên màn rộng, xếp phần thao tác chính lên trước ở màn hẹp. Giữ shell, sidebar, theme sáng/tối và token dùng chung. Các màn mới có plan riêng cạnh mã.
4. **Nối tám tuyến frontend mở rộng theo dữ liệu sẵn có.** Đã có lối đi từ gói tới kế hoạch, tổ chức và giá tham chiếu, từ tổ chức tới báo cáo, từ Y tế tới Dự toán. Các chức năng cần nguồn hoặc quyền riêng có trạng thái thiếu dữ liệu hoặc chế độ mô phỏng.

## Hiện trạng từng phần

| Phần | Đã chạy và có thể thử | Chưa hoàn tất |
| --- | --- | --- |
| **Cơ hội và Chi tiết** | Tra mã/tên, bộ lọc, biểu đồ lĩnh vực/tài liệu, mở đúng mã/bản, thông báo cùng KHLCNT, kết quả và tài liệu đã lưu. | Độ phủ tải E-HSMT, quan hệ dự án/kế hoạch đầy đủ, thu thập mở thầu và kết quả theo lô. |
| **Không gian dự thầu** | Hàng đợi, việc quá hạn, chờ rà/duyệt, lưu quyết định và checklist. Sàng lọc sơ bộ từ tên/lĩnh vực, loại mã đã đưa vào rà. | Gợi ý AI theo điều khoản có nguồn, phương án theo năng lực và tài nguyên thật, quy trình phân quyền duyệt. |
| **Hồ sơ năng lực** | Form một đội, giá trị khai báo và ghi chú minh chứng. Giữ bản sửa khi lưu xung đột. | Kho tệp minh chứng, quyền xem theo đội, hiệu lực theo chứng từ và phiên bản được chọn cho AI. |
| **Danh mục dự kiến** | BidTwin so giờ, vốn, giá trị và lý do chọn/loại trên bộ mô phỏng A–D. Mốc kiểm A+B → A+D khi HD-02 cần xác minh. | Nguồn giờ/vốn thực theo kỳ, lịch nhân sự và đánh giá với nhóm dự thầu đang làm nhiều gói. |
| **Hồ sơ liên quan và Tổ chức** | Kế hoạch đã nối, mốc mở thầu và kết quả có bản lưu. Tra tổ chức theo mã/vai trò, xem lịch sử, lọc theo tháng và so A/B. | Gói trước TBMT, dự án/KHLCNT riêng, hồ sơ sơ tuyển, lượt dự, giá dự, liên danh và mẫu số tỷ lệ trúng có nguồn. |
| **Giá tham chiếu và Thị trường/Báo cáo** | Tập giá gói với lý do loại, chọn mẫu để tính dải từ 5 dòng đã đối chiếu. Lọc kỳ tháng/quý, mở dòng nguồn, xuất CSV và in PDF qua trình duyệt. | Đơn giá theo mặt hàng có quy cách/thuế/đơn vị, kiểm độ phủ lịch sử, lưu snapshot, xuất XLSX, quyền xuất và benchmark nếu làm dự báo. |
| **Theo dõi** | Bộ lọc và inbox lưu ngay trên trình duyệt. Chủ động kiểm thay đổi, gộp sự kiện trùng, mở bản cũ/mới và đánh dấu đã đọc. | Lưu theo tài khoản/đội, chạy nền, thông báo email, quyền nhận và AI tóm tắt. |
| **Y tế, Đấu giá và Công cụ** | Y tế/Đấu giá có chế độ xem thử ghi rõ dữ liệu mô phỏng. Công cụ lập dự toán theo dòng, kiểm đơn vị, duyệt giá và xuất CSV, thử đọc API hiện có. | Nguồn chuyên ngành có thể kiểm lại, lưu và nhập nháp dự toán từ tệp, quản trị kết nối MCP/tiện ích, cấp quyền và nhật ký. |

Bốn trang mở rộng đọc dữ liệu nguồn đã được thử với **21/21 mã có bản lưu** trên bản sao SQLite. Mẫu kiểm có **3 mã có trích đoạn và 18 mã chỉ có tệp lưu**. Đây là phạm vi bộ bản lưu dùng để kiểm, số liệu không đại diện cho toàn bộ thị trường hoặc tình trạng công bố E-HSMT tại nguồn.

## Bắt đầu từ đâu trong mã

| Muốn làm gì | Mở file nào |
| --- | --- |
| Xem luồng chạy, thay đổi nhóm menu và tuyến | [Điểm vào frontend](../frontend/src/main.tsx), [tuyến và URL cũ](../frontend/src/routes.ts), [sơ đồ bố cục và chỉ mục plan từng trang](../frontend/plan-bo-cuc-dashboard.md) |
| Sửa Cơ hội, bảng và chi tiết | [Danh mục Cơ hội](../frontend/src/pages/co-hoi/ProcurementCatalog.tsx), [tổng quan và biểu đồ](../frontend/src/pages/co-hoi/ProcurementOverview.tsx), [thông tin gói](../frontend/src/pages/co-hoi/ProcurementNoticeInfo.tsx) |
| Sửa hàng đợi, quyết định, hồ sơ và mô phỏng | [Không gian dự thầu](../frontend/src/BidWorkspace.tsx), [Hồ sơ năng lực](../frontend/src/pages/ho-so-nang-luc/Capability.tsx), [BidTwin](../frontend/src/BidPortfolio.tsx) |
| Sửa backend, định danh nguồn hoặc luồng nhập | [API FastAPI](../backend/main.py), [mô hình danh mục](../backend/procurement.py), [nghiệp vụ và lưu workspace](../backend/bid_workspace.py), [bộ nhập e-GP](../backend/import_muasamcong.py), [bộ nhập hồ sơ](../backend/import_dauthau.py) |
| Sửa bảng, phạm vi và truy vấn ở trang mở rộng | [Bảng, bộ lọc và lớp đọc bản lưu](../frontend/src/pages/shared/records.tsx) cùng mã và `plan-*.md` trong từng thư mục trang |
| Kiểm đường chạy và hồi quy | [Backend danh mục](../backend/test_procurement.py), [Backend workspace](../backend/test_bid_workspace.py), [Playwright lõi](../frontend/e2e/dashboard.spec.ts), [Playwright mở rộng](../frontend/e2e/extension-pages.spec.ts) |

**Điểm nối FE/BE đang dùng:** Cơ hội gọi `GET /api/procurement/notices?saved_only=true` và chi tiết theo mã/bản. Không gian gọi `/api/bid-workspace/cases`, thông tin năng lực qua `/api/bid-workspace/profile`, phân tích/ghi chú việc/quyết định qua `/api/bid-workspace/{code}/{version}/...`. BidTwin mô phỏng gọi `/api/portfolio`. Kiểm kiểu và route trong API trước khi đổi hợp đồng, giữ lỗi 409 cho lượt ghi trên revision hoặc căn cứ cũ.

## Sau khi pull

1. Kiểm tra commit được nhóm bàn giao và chạy theo [README](../README.md). Bộ cài từ Git gồm [requirements backend](../backend/requirements.txt), [requirements nhập dữ liệu và kiểm thử backend](../backend/requirements-import.txt), [package.json](../frontend/package.json), [package-lock.json](../frontend/package-lock.json) và [cấu hình Vite](../frontend/vite.config.ts).
2. Mở Cơ hội, Không gian rồi vào Danh mục dự kiến. Bản mới có thể chạy với Cơ hội và hàng đợi rỗng. Dùng mô phỏng A–D hoặc bộ test để kiểm môi trường ngay. [Cấu hình Playwright](../frontend/playwright.config.ts) tạo SQLite tạm riêng.
3. Để thử với gói thật, nhận **bản sao SQLite đã rà dữ liệu được phép chia sẻ** và **cây `data/collections/` đi cùng**, giữ nguyên đường dẫn tương đối. Có thể trỏ backend vào bản sao bằng `BIDSPHERE_DB`. Tệp đính kèm vẫn được giải từ thư mục `data/` của repo, do đó chỉ chép SQLite sẽ bỏ sót một số bản có tệp. Khởi động rồi đối soát tổng mã, mở một bản cũ và một tệp nguồn trước khi thử chức năng ghi. Bộ nhập thông báo e-GP chỉ lấy danh mục, cần bước lấy/lưu hồ sơ nếu muốn gói xuất hiện ở Cơ hội.
4. SQLite, tệp nguồn, ảnh kiểm và `docs/personal/` nằm trong quy tắc Git ignore. Nếu cần đặc tả sâu, nhận bộ Markdown được phép chia sẻ từ Khoa gồm kế hoạch tái thiết, hợp đồng P0, quy chuẩn thiết kế và IDV. Một số liên kết tham chiếu trong plan frontend cần bộ tài liệu này mới mở được. Chạy code và test thường không phụ thuộc các tệp riêng. [Quy tắc Git ignore](../.gitignore)
5. Khi cập nhật dữ liệu nội bộ, dùng bản sao dành cho phát triển. Bản demo hiện dùng một đội và vai trò duyệt mẫu. Cần xác thực, quyền ở API và phân vùng dữ liệu trước khi đưa dữ liệu doanh nghiệp hoặc tài khoản thật vào pilot.

**Mốc Git:** Bản bàn giao tái thiết tiếp nối commit `ded3401`. Sau khi pull nhánh chia sẻ, kiểm tra repo có tài liệu này, mã trang mở rộng trong `frontend/src/pages/` và `backend/bid_workspace.py`. Bộ dữ liệu riêng được bàn giao theo bước 3.

## Chia việc cho 4 người

Đề xuất theo vai trò để Khoa chốt người nhận. Mỗi việc có một người chịu trách nhiệm ghép thay đổi và một kết quả kiểm được.

| Đầu mối | Việc tiếp theo | Điều kiện bàn giao |
| --- | --- | --- |
| **Khoa · sản phẩm và tích hợp** | Chốt ca demo, ưu tiên P0, chọn bộ hồ sơ được chia sẻ, xác định nhánh mốc và người giữ hợp đồng FE/BE. | Một thành viên khác chạy lại từ máy riêng, mở đúng bản HSMT và hoàn thành luồng đến quyết định/checklist. |
| **Thành viên 2 · frontend/IDV** | Rà tám tuyến mở rộng, làm các trạng thái thiếu/lỗi và nối từng endpoint có hợp đồng. Cập nhật plan cùng mã. | Test 1440/768/390 px, hai theme, thao tác bàn phím, lọc đúng cấp đếm và mở đúng nguồn. |
| **Thành viên 3 · backend/workspace** | Chốt quyền và phiên bản minh chứng, hợp đồng gợi ý có căn cứ và lưu Theo dõi theo đội. Duy trì revision và tương thích dữ liệu có sẵn. | Có fixture quyền đúng/sai, đổi bản HSMT, lưu xung đột và kiểm không lẫn dữ liệu giữa các đội. |
| **Thành viên 4 · dữ liệu và nghiệm thu** | Chuẩn bị bộ hồ sơ hợp lệ, đo độ phủ danh mục/tệp/trích đoạn riêng. Gán nhãn điều khoản, dữ liệu thiếu và kết quả; kiểm các nguồn mở rộng trước triển khai thật. | Có bảng đối soát mã/bản, căn cứ và đáp án. So trích xuất, gợi ý và thời gian thao tác trên các ca đã chốt. |

Ưu tiên giải quyết dữ liệu E-HSMT, minh chứng và quyền trước khi mở pilot nhiều người. Frontend và backend có thể làm song song trên cùng fixture đã chốt. Với thay đổi chung ở schema/API, tuyến hoặc menu, ghi quyết định và ca hồi quy trong plan để người ghép kiểm lại.

## Kiểm tra tại thời điểm bàn giao

- Build/typecheck frontend, **13 Playwright** và **14 unittest backend** đạt trên cây làm việc đang bàn giao. Playwright kiểm tám tuyến ở 1440/768/390 px với hai theme.
- Tạo bản sao tạm chỉ gồm các file Git có thể chia sẻ, dùng môi trường Python đã cài. API chạy với **0 mã có bản lưu**, hàng đợi rỗng và mô phỏng BidTwin trả **A+B**.
- Phép đo tiết kiệm thời gian với chuyên viên, benchmark đủ cỡ mẫu cho gợi ý AI và nghiệm thu vận hành nhiều đội vẫn còn mở.
