# BidSphere · Trợ lý đấu thầu có căn cứ

Đề cương phục vụ xây dựng proposal. Xem [bàn giao tái thiết](ban-giao-tai-thiet-bidsphere.md) để đối chiếu chức năng và kịch bản chạy trên nhánh hiện tại.

BidSphere giúp đội dự thầu tìm cơ hội phù hợp, đọc nhanh điều kiện E-HSMT và ghi quyết định theo bằng chứng. Mỗi kết luận quan trọng đi kèm mã gói, phiên bản và trích đoạn hoặc tệp nguồn để chuyên viên kiểm tra. Mục tiêu của cuộc thi là chứng minh đội ngũ hiện có xử lý được nhiều cơ hội hơn trong cùng thời gian, sau đó đo tác động lên tỷ lệ qua vòng hợp lệ và tỷ lệ trúng.

## Sản phẩm và kịch bản demo

- **Theo dõi gói thầu** phục vụ quan sát toàn danh mục đã thu thập. Các bộ lọc, chỉ số và biểu đồ giữ đơn vị đếm theo phiên bản. Số lượng trong kết quả lọc có nhãn riêng.
- **Không gian dự thầu** phục vụ doanh nghiệp cân nhắc tham gia. Tìm gói theo mã, cụm từ hoặc nhóm đồng nghĩa trong dữ liệu bảy ngày, lọc gói còn hạn có tài liệu lưu, mở phân tích của đúng phiên bản, đối chiếu hồ sơ năng lực, xem khung nháp và lưu quyết định. Khi có liên kết chính thức, người dùng mở Mua Sắm Công từ màn phân tích để bổ sung hồ sơ cho phiên bản đang rà.
- **Kịch bản trình diễn.** Mở gói `IB2600636833/01`, hồ sơ mua sắm trang thiết bị tin học. Căn cứ webform nêu doanh thu bình quân tối thiểu **4.348.000.000 đồng** và giá trị hàng hóa tương tự tối thiểu **1.565.310.000 đồng**. Với **năng lực giả lập** 3 tỷ doanh thu và 2 tỷ hợp đồng tương tự, dashboard đánh dấu thiếu ngưỡng doanh thu. Trạng thái tiêu chí hợp đồng ghi đạt ngưỡng số và vẫn cần kiểm chứng phạm vi cũng như biên bản nghiệm thu. Mở trích đoạn, tải bảng tóm tắt, ghi lý do và lưu No-Go. Sửa số liệu năng lực để kiểm chứng quyết định cũ được đánh dấu cần rà lại.

## Kiến trúc theo bốn bước nghiệp vụ

| Bước | Đầu vào và xử lý | Đầu ra và quyền quyết định |
| --- | --- | --- |
| **1. Săn tìm và sàng lọc** | Đồng bộ thông báo từ e-GP theo cửa sổ 7 ngày. Khóa theo nguồn, mã thông báo và phiên bản. Lọc hạn, lĩnh vực, địa bàn trước khi xếp hạng. Ghép tìm kiếm từ khóa và đồng nghĩa trong MVP. Mở rộng bằng truy hồi vector tiếng Việt và xếp hạng lại theo năng lực doanh nghiệp. | Danh sách có lý do khớp và dấu hiệu còn hạn. Go/No-Go dựa trên điều kiện bắt buộc, căn cứ và độ đầy đủ. Chuyên viên xác nhận quyết định. |
| **2. Phân tích và bóc tách** | Ưu tiên webform gốc, PDF có lớp chữ, cây bảng và ô trong DOCX/XLSX. Với PDF scan, nhận dạng tiếng Việt theo trang. Chuẩn hóa sang đoạn, hàng bảng và vị trí nguồn. Lớp quy tắc đọc những trường rõ nghĩa. LLM có cấu hình xử lý điều khoản phức tạp và trả cấu trúc gồm điều kiện, đơn vị, mức bắt buộc, vị trí và câu trích. | Bản tóm tắt một trang, ngưỡng năng lực, nhân sự, hợp đồng tương tự, bảo đảm dự thầu và checklist. Trạng thái có căn cứ, thiếu hồ sơ và cần xác minh tách rõ. Các giá trị do OCR hoặc LLM đọc được kiểm với nguồn trước khi dùng. |
| **3. Lập hồ sơ** | Truy hồi điều kiện theo phiên bản gói, hồ sơ năng lực có hiệu lực và các hồ sơ trúng thầu doanh nghiệp được phép tái sử dụng. LLM soạn từng phần có dẫn nguồn. Bộ kiểm tra xác định trùng lịch bằng giao nhau của khoảng huy động trên cùng mã nhân sự, so đơn vị và số lượng giữa biểu mẫu, kiểm thiếu chữ ký và phụ lục. | Nháp thuyết minh kỹ thuật và bảng lỗi. Mỗi phần có căn cứ hoặc ô chờ chuyên viên bổ sung. Bản duyệt thuộc trách nhiệm chuyên viên. Bản demo hiện sinh khung nháp từ trích đoạn và dữ liệu khai báo. |
| **4. Định giá và hậu kiểm** | Nối kết quả công bố với mã gói, mã lô, mã tổ chức và đơn vị tiền. Tách giá gói, giá dự thầu, giá trúng và đơn giá mặt hàng. Xây nhóm so sánh theo cùng phạm vi, thời gian, đơn vị và địa bàn; bổ sung chi phí nội bộ để kiểm sàn giá. Ghi nhận kết quả thực để đánh giá vòng sau. | Hiện số quan sát, kỳ dữ liệu và dải phân vị khi có tập so sánh đủ lớn. Chuyên viên định giá quyết định cuối. Bản demo hiện tính P25–P75 của tỷ lệ giá trúng trên giá gói khi có ít nhất 5 kết quả chính thức cùng tổ chức, lĩnh vực, tiền tệ và phạm vi không chia lô. Mẫu có giá gói từ 0,5 đến 2 lần giá gói đang xem, trong 730 ngày trước mốc so sánh. Ca demo báo thiếu mẫu. |

### Luồng xử lý và dữ liệu

```mermaid
flowchart LR
    A[Cổng e-GP và tệp được cung cấp] --> B[Đồng bộ theo mã và phiên bản]
    B --> C[Danh mục và kho tệp]
    C --> D[Chuyển PDF, Word, Excel và OCR]
    D --> E[Điều kiện có trích dẫn]
    F[Hồ sơ năng lực doanh nghiệp] --> G[Đối chiếu năng lực]
    E --> G
    G --> H[Chuyên viên duyệt Go hoặc No-Go]
    H --> I[Soạn nháp và kiểm chéo]
    I --> J[Chuyên viên duyệt bản dự thầu]
    C --> K[Giá công bố và kết quả theo lô]
    K --> L[So sánh giá và hậu kiểm]
    J --> L
```

- **Mỗi lần chạy** đi qua các trạng thái đã nhận, đã đọc, cần xác minh và đã duyệt. Căn cứ thay đổi khi hồ sơ mới hoặc năng lực được cập nhật. Quyết định đã lưu có dấu vết phiên bản của đầu vào. FastAPI điều phối. SQLite và kho tệp cục bộ đủ cho demo một nhóm. Khi mở nhiều doanh nghiệp, chuyển tác vụ nặng sang worker có hàng đợi và tách tenant tại lớp dữ liệu.
- **Hồ sơ nguồn** lưu mã gói, phiên bản, thời điểm thu thập, URL gốc và băm tệp. Kết quả bóc tách lưu trang, mục hoặc vị trí ô. DOCX giữ thứ tự hàng và ô, XLSX giữ tọa độ, PDF giữ vị trí theo trang. Phần OCR thử ở hai trang đầu khi thiếu lớp chữ. Tài liệu tải lên được ghi rõ là do người dùng cung cấp.
- **Kiểm soát AI** dùng dữ liệu nguồn làm bằng chứng, coi câu lệnh trong PDF/Word là nội dung tài liệu. LLM chỉ trả trường theo hợp đồng, chặn kết quả thiếu trích dẫn ở điều kiện bắt buộc, lưu phiên bản prompt và lần chạy. Tài liệu nội bộ chỉ đưa vào mô hình theo cấu hình và chính sách của doanh nghiệp. Tra cứu nguồn công khai và chỉnh hồ sơ nội bộ được phân quyền riêng.

## Lộ trình triển khai và cách đo

| Ưu tiên | Bản bàn giao | Kiểm chứng |
| --- | --- | --- |
| **1. Bóc tách E-HSMT** | Demo đã có tìm gói, đọc webform/tệp, đối chiếu hai ngưỡng số, ghi trạng thái cần rà, tải Markdown và lưu quyết định. Hoàn thiện tiếp LLM schema và kiểm chất lượng OCR trên bộ hồ sơ nhiều định dạng. | Gán tay từng điều kiện bắt buộc theo phiên bản. Đo tỷ lệ tìm đúng, tỷ lệ trích đúng giá trị và tỷ lệ dẫn đúng trang/mục. Đo riêng bản PDF scan, PDF chữ, DOCX và XLSX. |
| **2. Bộ nhớ năng lực** | Chuẩn hóa hợp đồng, doanh thu, nhân sự, thiết bị và giấy tờ có thời hạn với minh chứng gốc. Dùng bộ lọc cấu trúc kết hợp vector cho khớp ngữ nghĩa. Hiện khoảng thiếu hụt riêng của từng tiêu chí. | Thử cùng 10–20 gói với chuyên viên. So thời gian từ mở TBMT đến quyết định có ghi căn cứ. **5 phút** là mục tiêu nghiệm thu cần đo. |
| **3. Tự động hóa có chuyên viên duyệt** | RAG từ hồ sơ doanh nghiệp thực được cấp quyền, soạn theo biểu mẫu, phát hiện trùng lịch. Nhập biên bản và kết quả theo lô để theo dõi chi phí và chất lượng quyết định. | Đo số giờ sửa nháp, tỷ lệ lỗi bị phát hiện trước khi nộp, tỷ lệ qua vòng hợp lệ và tỷ lệ trúng theo nhóm gói tương đương. Tách ảnh hưởng ngân sách, cạnh tranh và cơ cấu gói khi đánh giá. |

**Luận điểm khi thuyết trình.** Một dữ liệu có thể dẫn về đúng trang hồ sơ đáng giá hơn một điểm AI thiếu căn cứ. Demo một gói thật có luồng đầy đủ, nêu rõ năng lực giả lập và phần việc chuyên viên duyệt. Dùng số liệu thử nghiệm để nói về thời gian xử lý, sai sót và độ truy xuất trước khi tuyên bố cải thiện tỷ lệ thắng.
