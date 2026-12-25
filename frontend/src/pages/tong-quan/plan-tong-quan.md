# Tổng quan

Chuyên viên vào `/` hoặc `/tong-quan` để xem hồ sơ mới, rà gói cùng năng lực và ưu tiên các hạn trong tuần. Mặc định chọn 30 ngày ở mốc dữ liệu 26/12/2026. Có thể đổi sang hôm nay, 7 hoặc 90 ngày. Danh sách nguồn mở trong Tổng quan, giữ kỳ và phạm vi trên URL để tải lại hoặc gửi cho đồng đội.

| Thao tác | Tập nguồn và cách kiểm |
| --- | --- |
| Nhấn HSMT mới, Y tế hoặc một lĩnh vực | So `overview.new/medical/sectors` với `catalog.total` đã lọc ngày và ngành. Khoảng ngày tính cả hai đầu. Chọn một dòng và mở HTML đúng mã/bản. |
| Xem gói phù hợp, hạn đóng gần | Gợi ý lấy gói đang mở đủ điều kiện hoặc cần bổ sung chứng từ. Hạn dùng nhóm đang mở từ ngày dữ liệu đến 7 ngày sau. Đọc lý do, ngày và mã hồ sơ tại danh sách nguồn. |
| Chọn tháng trên đường dự toán | Đổi tháng bằng bàn phím, nhấn “Xem hồ sơ tháng này”, so số lượng và tổng dự toán với danh mục tháng đó. |
| Kiểm dữ liệu chuyên ngành | 35 model từ danh mục và 24 tài sản riêng từ các phiên. Mỗi tài sản dẫn đến tệp quy chế của phiên mới nhất. |
| Rỗng, lỗi, tải lại | Kỳ rỗng hiện 0 hồ sơ. Lỗi API hiện lý do và nút thử lại. Kiểm desktop sáng và điện thoại 390 px tối. |

Nguồn là lô mô phỏng của mốc 1. Hệ thống để riêng tập bản lưu thật tại Cơ hội. [Kiểm thử trình duyệt](../../../e2e/overview.spec.ts) · [API và ca nghiệm thu](../../../../plan/kiem-chung-moc-2.md)
