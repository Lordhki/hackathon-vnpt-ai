# BidSphere · Kế hoạch tổng cải tạo lần 2

Mục tiêu là giúp đội dự thầu chọn gói phù hợp với năng lực và nguồn lực, định giá có căn cứ và rà hồ sơ trước khi nộp. Đợt này bắt đầu từ dữ liệu, backend và AI. Người mới phải đọc được căn cứ của một gợi ý và biết thao tác tiếp theo trên dashboard. Các liên kết đến [prompts.md](prompts.md#L2-L5) trỏ tới tài liệu làm việc riêng trên máy Khoa. Các checklist bên dưới chứa phạm vi triển khai để nhóm dùng sau khi pull.

## Thứ tự thực hiện

Mỗi ô trong các plan chi tiết là một đầu việc của **lần 2**. Chỉ đánh dấu khi đã chạy được phép thử ghi ở mục tương ứng. Cột cuối là điều kiện để chuyển mốc.

| Mốc                              | Checklist cần mở                                                                        | Điều kiện hoàn tất                                                                                                                                                   |
| --------------------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0 · Phạm vi và wireframe       | Các ô ngay dưới bảng này                                                            | Duyệt người dùng, sơ đồ, luồng, nguồn và tiêu chí trước wireframe. Đi thử luồng trên wireframe trước khi lập trình nghiệp vụ.                     |
| 1 · Dữ liệu                    | [Bộ mẫu và SQLite](plan/01-du-lieu-backend-ai.md#1-bộ-dữ-liệu-dùng-chung)           | Tái tạo được khoảng 500 hồ sơ giàu nội dung. Có mốc 150 hồ sơ để kiểm gợi ý. Đối chiếu được kho thật trước/sau.                               |
| 2 · Backend và AI               | [API, thuật toán và thử mô hình](plan/01-du-lieu-backend-ai.md)                      | Chạy từ API với dữ liệu đã nạp, kiểm đầu ra có căn cứ, cả ca thiếu dữ liệu và lỗi nhà cung cấp. Đủ điều kiện mới triển khai FE tương ứng. |
| 3 · Dashboard và phân tích    | [Checklist từng trang và đường đi](plan/02-dashboard-va-phan-tich.md)                | Từ một gợi ý đi được tới hồ sơ, hàng đợi, phương án danh mục và căn cứ đánh giá. Số trên màn khớp API.                                        |
| 4 · Các trang chuyên ngành    | [Y tế, Hàng hóa, Đấu giá và Công cụ](plan/03-chuyen-nganh-va-cong-cu.md)          | Chạy được ca nghiệp vụ, mở nguồn, kiểm kết quả và tệp xuất của từng trang.                                                                                |
| 5 · Rà giao diện và bàn giao | [Nghiệm thu lần 2](#nghiệm-thu-và-bàn-giao) và [checklist proposal](plan_proposal.md) | Rà từng trang bằng /Unslop sau khi hoàn tất toàn bộ FE, sửa và kiểm lại. Dùng bản đã nghiệm thu để viết proposal.                                      |

**Tiến độ 26/12/2026.** Khoa đã chốt [wireframe mốc 0](plan/wireframe-moc-0.html) và [ba luồng cùng ma trận dữ liệu](plan/00-luong-va-du-lieu.md). Mốc 1 đã nạp **500 gói** vào SQLite và kiểm đối chiếu kho thật. Xem [số liệu, ca kiểm và lệnh lấy hồ sơ](plan/01-du-lieu-backend-ai.md#bàn-giao-dữ-liệu-mốc-1--26122026). Mốc 2 đã triển khai backend, AI và mô hình cục bộ. Mốc 3 đã triển khai **Tổng quan** ở trang đầu. Lượt kế tiếp tiếp tục từ **Cơ hội** và các đầu việc điều hướng còn mở theo [checklist dashboard](plan/02-dashboard-va-phan-tich.md). [Hợp đồng và kết quả kiểm mốc 2](plan/kiem-chung-moc-2.md)

## Phạm vi cần duyệt trước khi triển khai

- [x] Kiểm kê plan gốc, plan bố cục và plan từng trang. Dùng plan này thay checklist triển khai cũ. Với từng plan cũ, đối chiếu nội dung còn hiệu lực và thay liên kết trước khi gỡ bản lỗi thời. Bảo toàn phần đồng đội đang sửa và kết quả nghiệm thu đợt trước (do hiện tại chỉ có minfg tôi làm chính nên thoai mái ko làm cái j ngoài plan là đc). [Yêu cầu tổ chức lại plan](prompts.md#L3-L5)
- [x] Chốt ba đường đi trên giấy với người dùng tương ứng. Chuyên viên đi Tổng quan → Cơ hội → chi tiết → thêm gói vào hàng đợi. Trưởng nhóm đi Cài đặt hồ sơ → gợi ý → lý do → so danh mục. Người làm báo giá đi Hàng hóa/Y tế → Giá tham chiếu → Công cụ → xuất kết quả.
- [x] Chốt sơ đồ sidebar ở [plan dashboard](plan/02-dashboard-va-phan-tich.md), hành động chính, nguồn, trạng thái thiếu/lỗi và phép thử cho từng trang. Vẽ wireframe với cùng mã hồ sơ xuyên trang. Duyệt cả ca danh sách trống, có gói, dữ liệu thiếu và danh sách dài trước khi viết nghiệp vụ. Cập nhật plan ngay trong thư mục trang khi triển khai trang đó. [Quy ước repo](AGENTS.md)
- [x] Duyệt hai cách hiểu khi làm wireframe và thiết kế dữ liệu. **150** là mốc thử gợi ý sớm, **khoảng 500** là mục tiêu cuối. Giữ lối vào **Y tế** ngay trên **Hàng hóa**, mở trực tiếp chế độ chuyên sâu của cùng phân hệ. **Xây lắp & Hạ tầng** là mục mở rộng khi triển khai vật liệu, nhân công và máy thi công. [Dữ liệu](prompts.md#L8) · [Mốc gợi ý](prompts.md#L14) · [Menu chuyên ngành](prompts.md#L40-L44)

## Nghiệm thu và bàn giao

- [ ] Mở bản chạy từ phiên mới. Đối chiếu mã/bản, nguồn, bộ lọc và dữ liệu sau tải lại. Thử API lỗi, tệp thiếu, không có kết quả, hồ sơ thật và hồ sơ mô phỏng. Kiểm đường đi tiếp trên từng màn, cả tệp tải về và bảng xuất.
- [ ] Sau khi **toàn bộ FE** đã xong, dùng **/Unslop** rà riêng từng trang và màn con trong hai checklist giao diện. Mỗi trang có ảnh thực tế, tác vụ đã thử, điểm trông rập khuôn hoặc khó đọc, hướng sửa cụ thể và ảnh kiểm lại. Kiểm desktop/mobile, sáng/tối, chữ số, chiều rộng bảng, focus và cuộn trong khung. [Nguồn](prompts.md#L84)
- [ ] Chạy lại kiểm thử backend, benchmark, typecheck/build và Playwright trên bản dùng demo. Đối chiếu ít nhất một hành trình thật và một hành trình demo từ đầu đến cuối. Ghi bộ mẫu, phiên bản, lỗi còn mở, ảnh và kết quả ngay cạnh tác vụ được chứng minh.
- [ ] Đưa toàn bộ platform vào proposal theo [đầu việc bàn giao lần 2](plan_proposal.md#8-bàn-giao-toàn-bộ-platform-sau-cải-tạo-lần-2). Mỗi tuyên bố về AI, định giá, tỷ lệ thắng hoặc hiệu quả phải truy về ca chạy và phạm vi đo. [Nguồn](prompts.md#L85)
