# Plan Giá tham chiếu

**Tuyến dự kiến:** /phan-tich/gia-tham-chieu · **Ưu tiên:** P1 có bộ kết quả hợp lệ cho CNTT, P2 nghiên cứu dự báo khi đủ dữ liệu.

Căn cứ báo cáo Premium mục 4.6–4.7 và 5.2. Báo cáo ghi nhận panel mức giảm và tra đơn giá. Dự báo giá xuất hiện như thông tin công bố, chưa xác minh vận hành. [Báo cáo Premium](<../../../../docs/personal/Báo cáo chuyên sâu Premium DauThau.docx>)

- **Giá theo gói.** Mở từ mã gói để lọc các gói đã có kết quả tương đương theo phạm vi, đơn vị tiền, kỳ, bên mời/lĩnh vực và địa bàn. Tách giá gói, giá dự và giá trúng; ghi những mẫu bị loại và lý do. Khi có số mẫu đạt ngưỡng đã duyệt, hiện trung vị và dải phân vị cùng bảng nguồn.
- **Đơn giá theo mặt hàng.** Tìm theo model/thông số và đơn vị, đưa lên bàn so sánh theo dữ liệu mặt hàng trích từ quyết định. Kiểm lượng, đơn vị, thuế, bảo hành và cấu hình. AI giải thích mức tương đồng giữa từng dòng và đưa ra đề xuất cần người dùng duyệt. Chỉ quy đổi đơn vị khi có hệ số có căn cứ.
- **Phương án chi phí nội bộ.** Người dùng khai chi phí và biên tối thiểu nếu muốn xem kịch bản trong workspace riêng. Hiện từng giả định và kết quả tính. Giá lịch sử là một đầu vào tham khảo, dự báo giá tương lai cần benchmark riêng.

## Bố cục so giá theo tập mẫu

```text
Giá tham chiếu                      [Theo gói | Theo mặt hàng]
[Phạm vi hoặc model] [Đơn vị/tiền] [Kỳ] [Lọc thêm]
[Mẫu hợp lệ] [Trung vị] [Khoảng Q1–Q3] [Xem lý do loại mẫu]
[Dải giá và mốc gói đang xem · nhãn đơn vị · dữ liệu theo kỳ]
[Bảng mẫu so sánh · quy cách, đơn vị, giá, thuế, ngày, nguồn]
```

- **Điểm vào và tương tác.** Từ gói có kết quả, mở tab theo gói và điền sẵn thông tin nguồn làm mốc; mẫu so sánh không gồm chính gói đó. Tab mặt hàng có bộ lọc quy cách/đơn vị riêng. Đổi tab đổi tập, đơn vị, mẫu số và nhãn. Mở mỗi dòng đến quyết định hoặc bảng hàng hóa đã dùng.
- **IDV.** Nếu đủ mẫu, hiển thị trên một trục giá dải Q1–Q3, trung vị và mốc đang xem với nhãn riêng. Khi thiếu mẫu, giữ bộ lọc và bảng nguồn, hiện số bản hợp lệ và lý do thiếu tại vị trí biểu đồ. Ghi rõ giá gói, giá dự hay giá trúng, thuế và thời điểm. Một dòng theo gói đại diện cho kết quả của một gói/lô; theo mặt hàng là một dòng hàng có nguồn.
- **768 và 390 px.** Hiện mẫu hợp lệ và đơn vị trước dải giá. Bảng giữ giá, đơn vị và lối xem chứng cứ; chi tiết thuế/bảo hành mở theo dòng. Sai đơn vị hoặc cấu hình hiện lý do loại ngay trong phần xem mẫu bị loại.
- **Thử wireframe.** Dùng ba dòng cùng tên nhưng bán theo chiếc, theo bộ và khác cấu hình. Người dùng chọn đúng tập, giải thích một mẫu bị loại và mở nguồn của số đang dùng. Chạy lại với tập dưới ngưỡng để kiểm dải giá được thay bằng trạng thái thích hợp.

[Ảnh đối chiếu hai cấp giá](../../../plan-bo-cuc-dashboard.md#giá-tham-chiếu)

**Điều kiện dữ liệu:** yêu cầu đúng mã/bản/lô, kết quả có nguồn và quyền dùng. Ngưỡng hiển thị do nhóm duyệt trên dữ liệu thử, đối chiếu quy tắc cohort trong báo cáo. Nếu tập hợp lệ nhỏ, hiện các bản ghi có thể kiểm và trạng thái **Chưa đủ mẫu để kết luận**. Bộ bản lưu hiện có chưa xác nhận đủ lịch sử để phát hành phân tích giá.

**Nghiệm thu:** loại giá thiếu/khác tiền/lô không tương đương, loại chính gói đang xem khỏi tập lịch sử, phân biệt giá theo chiếc và theo bộ. Số mẫu, trung vị và dải mở ra đúng các dòng cùng kỳ. Dự báo chỉ được duyệt khi backtest theo thời gian, có tập giữ lại và tốt hơn baseline trung vị theo tiêu chí đã chốt.

## Bổ sung lối Đơn giá hàng hóa

- Mở nhóm **Theo mặt hàng** từ Phân tích với ô tìm model, thông số và đơn vị ngay đầu. Hiện tiêu chí bắt buộc để ghép và số kết quả hợp lệ. Đặt **Mức giảm giá** dưới nhóm **Theo gói**, trên cùng tập đã có giá gói hợp lệ và giá trúng có nguồn; hiển thị công thức (giá gói − giá trúng) / giá gói, mẫu số và phạm vi.
- Với loại dữ liệu y tế, dẫn sang màn hoạt chất có bộ khóa quy cách riêng. Với dự toán, chỉ chuyển dòng người dùng chọn kèm đơn vị, thời điểm và nguồn. Kiểm giá trúng theo lô khác giá toàn gói, một dòng có giá gói bằng 0 và bảng nhiều đơn vị. [Plan Y tế](../y-te/plan-y-te.md)

## Bản frontend triển khai · 25/12/2026

Tuyến `/phan-tich/gia-tham-chieu`. Lọc gói, loại mã đang đối chiếu và dữ liệu giá thiếu, sai đơn vị, hủy hoặc chưa xác minh cấp gói. Người dùng chọn từng dòng đã đối chiếu, dải chỉ hiện từ 5 dòng đã chọn. Tab mặt hàng cần nguồn đơn giá theo quy cách.

## Đề xuất giao diện và biểu đồ · 25/12/2026

**Người lập giá** cần hiểu gói hoặc mặt hàng tương đương đang có dải giá nào và dựa vào mẫu gì.

- **Bố cục.** Đưa số ứng viên, số đã chọn và bảng lý do loại lên trước khi thiếu mẫu. Với kho đã kiểm, mở đầu bằng **0 ứng viên theo gói** và khả năng xem các mẫu bị loại; giải thích giá trúng cần đủ dữ liệu để so được.
- **Biểu đồ.** Từ 5 dòng đã đối chiếu theo ngưỡng hiện có, hiện dải **P10–P90**, trung vị, số mẫu và các điểm giá có thể mở nguồn. Ghi rõ ngưỡng này là điều kiện hiển thị, mẫu ít làm phân vị nhạy với từng dòng. Khi có nhiều kỳ đủ mẫu cùng quy cách, thêm đường trung vị theo kỳ với dải phân vị và số mẫu từng kỳ. Khi đủ thông tin số lượng, thử đồ thị điểm đơn giá so với quy mô mua, tách cùng đơn vị, cấu hình và cách tính thuế.
- **Nghiệm thu.** Thử tập có 0, 4 và 5 mẫu đã chọn. Kiểm loại gói đang đối chiếu, gói/lô sai cấp, giá thiếu và sai đơn vị. Đối chiếu điểm, phân vị và bảng nguồn theo cùng tập.

### Đã triển khai sau review

Số ứng viên, số đã chọn và lý do loại ở trước bảng. Từ năm dòng đã đối chiếu hiện P10, trung vị, P90 và điểm giá mở đúng mã/bản. Playwright kiểm 0/4/5 mẫu. Chuỗi theo kỳ và quan hệ đơn giá–số lượng còn phụ thuộc dữ liệu chi tiết.

### Mật độ và cỡ chữ

Tách tóm tắt và bảng nguồn thành hai vùng cạnh nhau khi có ứng viên. Nếu chưa có ứng viên, hiển thị lý do ngay trong bảng tóm tắt và ẩn khung nguồn trống. Khung kết quả xếp dọc khi hẹp.
