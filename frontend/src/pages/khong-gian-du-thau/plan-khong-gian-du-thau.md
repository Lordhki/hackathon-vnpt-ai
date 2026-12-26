# Plan Không gian dự thầu

**Tuyến:** /du-thau · **Phạm vi đề xuất:** bản mở rộng sau bản demo hiện có.

Chuyên viên vào đây để tiếp tục các hồ sơ nhóm đã chọn và xem AI gợi ý cơ hội nào đáng rà tiếp. Trưởng nhóm hoặc người phụ trách đầu tư nguồn lực xem các phương án, điều kiện và đánh đổi trước khi chốt.

## Bố cục một hàng hai cột 60/40

```text
┌─────────────────────────────────────┬────────────────────────┐
│ 60% · Hồ sơ đang xem xét             │ 40% · HSMT AI đề xuất   │
│ Tên gói, bản đang rà, hạn, người giữ │ Hồ sơ AI đang dùng     │
│ Trạng thái, việc tiếp theo           │ Gói, hạn, lý do, nguồn │
│ [Tiếp tục rà]  [Việc đang chờ]        │ [Xem HSMT]  [Đưa vào rà]│
│                                     │ [So phương án]         │
└─────────────────────────────────────┴────────────────────────┘
```

- **Trái.** Chỉ gồm hồ sơ nhóm đã chủ động đưa vào rà. Ưu tiên việc trễ, gói gần hạn và gói cần duyệt. Giữ hàng đợi theo hạn, người phụ trách, việc tiếp theo và lối sang Danh mục dự kiến. Khi đếm, tách số hồ sơ và số việc. Nhấp tên hồ sơ mở đúng bản và việc cần xử lý.
- **Phải.** Danh sách ngắn, dự kiến tối đa 5 gợi ý từ tập **Cơ hội** có E-HSMT đọc được ở bản đang xét. Mỗi dòng có mã/bản, tên, hạn, mức phù hợp, một lý do khớp và điều kiện cần xác minh nếu có. Xem thêm ở Cơ hội với bộ lọc tương ứng. Gói chỉ có quyết định kết quả vẫn thuộc danh mục tra cứu nếu có bản lưu, nhưng nằm ngoài danh sách HSMT được AI gợi ý.
- **Màn hẹp.** Xếp hồ sơ đội trước, gợi ý sau. Nếu danh sách trái rỗng, hiện đường dẫn sang Cơ hội và vẫn có thể xem gợi ý nếu đã chọn hồ sơ năng lực. Khối AI tải/lỗi/thử lại độc lập với hàng đợi.

### Duyệt bố cục theo IDV

- Dùng bảng hoặc dòng gói để đọc nhanh hạn, trạng thái và việc tiếp theo. Tách số hồ sơ theo mã/bản khỏi số việc. Số gợi ý có E-HSMT đọc được dùng tập sau khi đã loại mã nằm trong hàng đợi và những gói ngoài phạm vi, có mốc tính và phiên bản hồ sơ năng lực. Khi đọc được một phần, ghi rõ điều kiện chưa kiểm được. Ứng viên mới khớp thông tin thông báo có thể dẫn sang Cơ hội để mở xem, nằm ngoài tập đối chiếu điều khoản.
- Ở 1440 px, dùng một hàng 60/40 với hai cột cao theo nội dung. Ở 768 và 390 px, xếp hồ sơ của đội trước, gợi ý sau. Kiểm tình huống cột trái có một việc quá hạn và cột phải thiếu căn cứ hoặc tải lỗi; người dùng vẫn mở đúng việc quá hạn.
- Khi bấm **So phương án**, đặt các phương án trên cùng hàng tiêu chí gồm giờ, vốn, thời hạn và minh chứng. Dùng bảng có nhãn bằng chữ và cùng đơn vị. Ô chưa có dữ liệu ghi rõ phần cần xác minh. Khi quay lại, giữ hồ sơ/nhóm hàng đợi đang xem.

[Ảnh tham chiếu hành động từ danh sách và chi tiết](../../../plan-bo-cuc-dashboard.md#theo-dõi)

## Dữ liệu và luồng chọn phương án

1. Lấy ứng viên từ danh mục Cơ hội đang dùng. Đối chiếu đúng mã/bản, hạn và loại tài liệu. Gói đã có trong hàng đợi không lặp ở gợi ý thông thường. Khi có bản mới liên quan, hiện việc cần rà ở hồ sơ đã chọn.
2. Áp dụng tiêu chí bắt buộc và ràng buộc do người dùng chốt trước khi xếp hạng. Đối chiếu sản phẩm/thông số, địa bàn, kinh nghiệm, tài chính, giấy tờ và thời gian chuẩn bị theo [plan Hồ sơ năng lực](../ho-so-nang-luc/plan-ho-so-nang-luc.md). Gói đã xác minh không đạt tiêu chí bắt buộc không vào nhóm ưu tiên. Nếu thiếu căn cứ, hiển thị **Cần xác minh** và việc phải làm trước khi đổi trạng thái.
3. AI giải thích tối đa vài phương án có khác biệt trên đầu vào. **Ưu tiên gói đủ căn cứ**, **cân nhắc gói cần bổ sung**, hoặc **giữ nguồn lực và theo dõi** nếu chưa có ứng viên phù hợp. Trình bày cùng tiêu chí gồm lý do, căn cứ, việc phải bổ sung, giờ/vốn hoặc hạn nếu có và yếu tố khiến thứ tự thay đổi. Một gói có điểm phù hợp cao vẫn phải qua kiểm điều kiện bắt buộc. Điểm dùng để xếp hạng, không diễn giải thành xác suất trúng.
4. Bấm **Xem HSMT** mở chi tiết nguồn trong Cơ hội. Bấm **Đưa vào rà** mới tạo hồ sơ ở cột trái, dùng cùng khóa mã/bản và xử lý gửi lại mà không tạo hồ sơ trùng. Lưu phản hồi đáng xem/bỏ qua cùng lý do. Trưởng nhóm duyệt phương án. Nếu cần chọn đồng thời nhiều gói dưới giới hạn giờ/vốn, mở Danh mục dự kiến và chỉ dùng dữ liệu nguồn lực đã xác minh.

## Đầu ra và nghiệm thu

Mỗi gợi ý cần có hồ sơ năng lực đang dùng, phiên bản đầu vào, thời điểm tính, trạng thái sàng lọc, lý do có liên kết tới điều khoản và chứng cứ, dữ liệu còn thiếu và hành động. Khi năng lực hoặc HSMT thay đổi, đánh dấu kết quả cũ cần tính lại. File lỗi, không đọc được hoặc hồ sơ chưa khai có thông báo và hành động phù hợp.

| Ca | Kết quả cần thấy |
| --- | --- |
| Hai gói khớp ngành, một gói có yêu cầu bắt buộc không đạt | Gói không đạt bị loại khỏi ưu tiên dù điểm khớp cao, lý do trỏ đúng điều khoản. |
| HSMT đọc được một phần hoặc chứng cứ hết hạn | Hiện mục cần xác minh và chứng cứ còn thiếu. Có thể đưa vào rà thủ công. |
| Cùng một gói được đưa vào rà hai lần | Cột trái chỉ có một hồ sơ cho cùng bản. Khi có phiên bản mới, thấy trạng thái cần rà. |
| Đổi phiên bản hồ sơ năng lực hoặc đổi mức vốn/giờ | Thấy phương án được tính lại theo đầu vào mới, quyết định đã lưu còn dấu vết cũ. |
| Tắt AI hoặc thu hẹp tập ứng viên còn rỗng | Hàng đợi vẫn hoạt động. Cột phải giải thích tình trạng và dẫn sang Cơ hội hoặc Hồ sơ năng lực. |

**Đo đề xuất:** so tìm kiếm từ khóa hiện có với AI trên cùng bộ mã gán nhãn, báo precision@5 khi đủ 5 gợi ý, recall trên tập đã gán nhãn, tỷ lệ dẫn nguồn đúng và thời gian đến quyết định. Giai đoạn đầu dùng đúng tập dữ liệu đã lưu hợp lệ. [Cơ hội](../co-hoi/plan-co-hoi.md) · [Kế hoạch nền](../../../../docs/personal/ke-hoach-tai-thiet-bidsphere.md)

## Bổ sung từ mục Cho bạn

- Tại cột **hồ sơ đội** (60%), đưa **Cần chú ý hôm nay** lên đầu danh sách. Mỗi dòng có nguyên nhân cụ thể: quá hạn, hạn đang gần, có bản mới hoặc chờ duyệt. Khối chỉ gom công việc của hồ sơ đã đưa vào rà. Cạnh đó là lối **Xem thay đổi đang theo dõi** nếu có sự kiện liên quan.
- Tại cột **AI** (40%), đặt tên bản hồ sơ đang dùng trước kết quả. Nếu chưa đủ E-HSMT, hiện lý do và đường sang Cơ hội để tự tìm. Mọi gợi ý dựa trên metadata có nhãn sàng lọc sơ bộ và lối mở bản nguồn. Tác vụ đưa gói vào rà vẫn cần chuyên viên xác nhận.
- Thử một gói đã theo dõi mà đội chưa chọn, một gói đang rà có bản mới, và trường hợp AI lỗi. Kiểm số việc không cộng thêm từ inbox; nút xử lý việc mở đúng hồ sơ.

## Bàn giao frontend · 25/12/2026

| Vị trí | Bản triển khai và lý do |
| --- | --- |
| Trái 60% | Hàng đợi giữ việc quá hạn và chờ duyệt ở đầu. Ảnh kiểm cho thấy cùng một gói hiện hai lần khi chọn nhóm cần rà. Danh sách phía dưới giờ chỉ hiện gói khác trong chế độ này. Khi mở hồ sơ rồi quay lại, giữ lựa chọn hàng đợi. |
| Phải 40% | Sàng lọc theo lĩnh vực khai báo và dẫn đến Cơ hội đã lọc còn hạn, có trích đoạn. API đang xếp mức khớp từ tên/lĩnh vực. Khi thiếu hồ sơ hoặc tải lỗi, vẫn giữ lối tra cứu và hàng đợi hoạt động độc lập. |
| 768 và 390 px | Hàng đợi và gói đang xử lý xếp trước vùng sàng lọc. Giữ cả hai cột cao theo nội dung. |

**Ca kiểm:** mở việc quá hạn và focus đúng điều kiện; mở gói chờ rà rồi quay lại đúng nhóm và thấy một dòng cho gói đó; giả lập API hồ sơ lỗi rồi thử lại; kiểm tỷ lệ cột, thứ tự xếp dọc và tràn ngang ở 1440, 768, 390 px, cả hai theme. Đối chiếu luồng mở Cơ hội trên bản sao SQLite với ba mã khớp ở lần chạy.

**Đầu vào FE/BE cần duyệt cho đợt sau:** API gợi ý theo điều khoản cần trả phiên bản hồ sơ năng lực, mã/bản gói, nguồn, thời điểm tính, điều kiện chặn và dữ liệu thiếu. Tập so phương án cần giờ/vốn và hạn theo cùng kỳ. Wireframe Hồ sơ năng lực mở rộng và các luồng P1/P2 chờ duyệt theo từng đợt. [Prompt bàn giao](../../../../docs/personal/prompt-ban-giao-frontend.md)

### Sàng lọc và đối chiếu danh mục đã triển khai

- Cột phải đọc 10 kết quả đầu từ Cơ hội đã lọc còn hạn và có trích đoạn, giữ tối đa 5 dòng khớp tên/lĩnh vực và bỏ mã đã có trong hàng đợi. Ghi đây là phạm vi sàng lọc. Mỗi dòng mở chính xác mã/bản tại phần tài liệu. Ca kiểm có một mã đã lưu, một mã khớp mới và một mã không có lý do khớp.
- Danh mục dự kiến đưa các phương án BidTwin về cùng hàng chỉ tiêu gói, giờ, vốn và giá trị cơ hội. Bộ A–D mang nhãn mô phỏng. Ca đổi HD-02 sang cần xác minh chuyển A+B sang A+D và chuyển lại sau khi xác minh.

Hàng đợi có lối **Theo dõi thay đổi**. Bộ lọc theo dõi lưu tại trình duyệt, độc lập với công việc đã đưa vào hàng đợi.

## Đề xuất giao diện và biểu đồ · 25/12/2026

**Chuyên viên** cần biết hôm nay xử lý gói nào. **Trưởng nhóm** cần biết điều kiện nào chặn quyết định và nguồn lực nào đã chạm giới hạn.

- **Hàng đợi.** Đưa gói gần hạn, việc quá hạn và gói chờ duyệt lên trước. Khi có 0 việc mở nhưng còn gói chờ duyệt, mục đó có tên, hạn và nút tiếp tục rà. Giữ gợi ý cơ hội ở cột phụ, kèm lý do khớp. Khi hàng đợi có nhiều gói chồng hạn, thêm dải hạn theo ngày có thể bấm để lọc việc.
- **Một gói đang rà.** Gom ba thông tin trên đầu: ngưỡng HSMT, trạng thái minh chứng và thao tác tiếp theo. Hiển thị “Doanh thu bình quân yêu cầu 4,348 tỷ đồng” ở ca thật; giữ số đầy đủ, khóa kỹ thuật và trích dẫn trong phần nguồn. Bấm trạng thái để mở đúng điều kiện, chứng cứ và checklist.
- **Danh mục dự kiến.** Đưa hai thanh sử dụng nguồn lực lên đầu, dùng đơn vị riêng: **280/280 giờ** và **1.900/2.000 triệu đồng** ở ca A+B. Đặt **còn 0 giờ** và **còn 100 triệu đồng** ngay cạnh thanh. So phương án cạnh nhau dưới cùng giới hạn, làm nổi gói thêm/bớt, lý do và chênh lệch. Đổi nhãn giá trị sang **Tổng giá trị các gói được chọn**. Giữ nhãn mô phỏng A–D và phạm vi thuật toán hiện tại.
- **Biểu đồ nâng cao.** Khi có giờ và hạn đáng tin, thử biểu đồ tải theo tuần so với giờ đội còn dành được. Khi tính được nhiều phương án dưới cùng giả định, thử đồ thị điểm để so tổng giá trị và một nguồn lực, ghi tài nguyên còn lại trong bảng chi tiết.
- **Nghiệm thu.** Trưởng nhóm chỉ được nguồn lực đã hết ở ca A+B. Chuyển HD-02 sang **Cần xác minh**, so với A+D và xác nhận vì sao B ra khỏi danh mục; khôi phục minh chứng rồi kiểm lại kết quả.

### Đã triển khai sau review

Hàng đợi ưu tiên gói còn hạn, mở nhóm cần rà khi chưa có đầu việc. Nút Danh mục dự kiến là hành động chính của hàng đợi. Phần rà đưa điều kiện chặn, ngưỡng gọn và lối tới nguồn lên trước. BidTwin dùng thanh giờ/vốn riêng, hiển thị tài nguyên còn lại và chênh lệch với lần chạy trước cùng giới hạn. Kiểm A+B → A+D → A+B bằng HD-02. Tải tuần và đồ thị điểm nhiều phương án chờ đầu vào đã xác minh.

### Trạng thái đọc hồ sơ · 26/12/2026

Điều kiện nhân sự có nhãn **Không yêu cầu · cần xác minh** khi biểu mẫu e-GP ghi `isPersonnel: 0` và không tài liệu nào khác nhắc tới. Người rà vẫn phải xác nhận trước khi chọn Tham gia. **Ghi chú khi đọc** nêu tên tệp và số trang chưa có chữ.

### Minh chứng của đội · 26/12/2026

Mỗi điều kiện doanh thu, hợp đồng và nhân sự có danh sách **Minh chứng của đội**. Giấy được tính đứng trước, kèm phần người rà còn phải xem. Giấy không được tính ghi **Không tính** và lý do. Số tự khai đủ ngưỡng nhưng chưa có giấy tờ mang nhãn **Đạt theo số tự khai · thiếu minh chứng** và chưa xác nhận được. Khi giấy tờ đã dùng cho một quyết định thay đổi, gói được báo cần rà lại. [Cách tính](../../../../docs/minh-chung.md#cách-tính)

### Mật độ và cỡ chữ

Hàng đợi và một gói đang rà dùng khung rộng hơn, chữ lớn hơn. Danh mục dự kiến đặt phần mô phỏng cạnh gói và minh chứng trên màn rộng. Khung kết quả xếp dọc khi hẹp.

## Danh mục dự kiến · BidTwin R2 (26/12/2026)

Chuyên viên so căn cứ từng gói và trưởng nhóm thử phân bổ nguồn lực trước khi quyết định. Giữ lối Không gian dự thầu → /du-thau/danh-muc. A–D mặc định và dữ liệu chung là hai bộ mô phỏng riêng. Không thêm tuyến, không ghi quyết định. Dùng hồ sơ R2 của đội, lô demo2 theo ngày chụp và đúng bản phát hành. Nghiệm thu bằng danh mục rỗng khi thiếu minh chứng, so hai thuật toán cùng giới hạn, kiểm lý do và thay đổi khi chỉnh lịch, quay lại A–D vẫn ra A+B.

Wireframe đã đối chiếu với sơ đồ trang và luồng trên

    [A–D | BidTwin dữ liệu chung]
    [Ngày chụp · hồ sơ · phạm vi · giả định]
    [Vốn · giờ · lịch ngày] [Mục tiêu · trọng số] [Chạy]
    [Số gói qua mỗi bước · so MILP và Greedy · thay đổi so với lần trước]
    [Gói/bản · hạn · nhu cầu · trạng thái · điểm/phủ · lý do]
       ↳ Mở chi tiết điều khoản, bằng chứng và đóng góp điểm

Đổi cấu hình cần chạy lại. Phân biệt lỗi tải/cấu hình, thiếu căn cứ, không đủ điều kiện, vượt nguồn lực và CBC không hoàn tất. Khi hẹp, xếp dọc và cuộn trong bảng. Kiểm bằng Playwright và benchmark SQLite.

## Nghiệm thu MVP · 26/12/2026

Chuyên viên kiểm minh chứng tại màn rà hiện có. Trưởng nhóm mở Không gian dự thầu → Danh mục dự kiến để chọn phạm vi và kiểm nguồn lực. Dữ liệu thật dùng bản lưu mới nhất, hồ sơ và xác nhận TV1. Mô phỏng dùng riêng demo2 hoặc A–D. Không thêm tuyến, không ghi quyết định. Mặc định chỉ ngành hồ sơ, có thể chọn nhiều ngành hoặc khám phá tất cả. Nghiệm thu bằng đổi minh chứng, đổi bản và đổi ngành, kiểm không chuyển giả định qua chế độ thật, không dùng kết quả cũ, phân biệt không áp dụng và cần rà.

Wireframe rà theo sơ đồ hiện có

    [Dữ liệu thật | Mô phỏng chung | A–D]
    [Nguồn · phiên bản đội] [Ngành hồ sơ / Chọn nhiều / Khám phá]
    Thật: [Gói · điều kiện và chứng từ → mở rà đúng bản]
          [Giờ và vốn từng gói đủ điều kiện · lịch và vốn đội → Chạy]
    Mô phỏng: [Giả định · lịch · trọng số · mục tiêu → Chạy]
    [Đề xuất hoặc lý do rỗng · giới hạn · dự phòng solver]

Thiếu ngành trùng khớp cho phép chọn thủ công. Thiếu lịch, dự toán, phiên bản hoặc minh chứng thì báo thiếu, không tự điền. Dữ liệu đổi cần tải lại. Duyệt bằng kiểm thử API, Playwright thật trên SQLite tạm và hồi quy A–D.
