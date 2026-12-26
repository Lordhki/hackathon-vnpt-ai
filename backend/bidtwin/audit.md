# Kiểm kê SQLite tại 2cca1de

Đọc bản sao data/workspace.sqlite3 (SHA-256 3c77265c1d1214cec6a4e3b9907c17d17eedc263855767823c9453116b421458). Lô bidsphere-demo-r2-v1, ngày chụp 26/12/2026. Toàn bộ demo2 là dữ liệu sinh theo quy tắc, kể cả hồ sơ và kết quả. Không ghép với bản lưu mua sắm công, PDF ngoài lô hay hồ sơ bid_team_profile. Không có override R2 trong bản chụp.

| Trạng thái | Gói | Ngân sách VND | Đóng thầu | Vốn VND | Giờ |
|---|---:|---:|---|---:|---:|
| Đang mở |42|159.942.354–286.130.262.500|27/12/26–14/01/27|31.988.470–1.200.000.000|17–74|
| Đã trao |434|149.623.656–21.083.920.000|15/01/24–21/12/26|29.924.731–1.200.000.000|16–80|
| Đã hủy |24|158.644.001–19.209.000.000|15/04/25–21/11/26|31.728.800–1.200.000.000|26–68|

Tổng/mở theo ngành gồm Y tế 84/7, CNTT và viễn thông 56/5, Điện và tự động hóa 55/5, Cơ khí và vận tải 83/7, Giáo dục và văn phòng 83/7, Nông nghiệp và môi trường 83/7, Dịch vụ triển khai CNTT 28/2, Xây lắp hạ tầng điện 28/2. Cả 42 đã phát hành và còn hạn, 2–3 gói mỗi ngày trên 19 ngày đóng. Cả 42 ngân sách đều lẻ triệu. 500/500 đủ trường cốt lõi, giờ và giá dương, vốn không âm, tổng dự toán từng dòng khớp ngân sách. PRAGMA foreign_key_check không trả lỗi.

550 phiên bản gồm 50 bản 00 và 500 bản 01, không có bản tương lai. Cả 550 có NL01, NL02, KT01, TC01. DEMO2-0001 đổi NL01 từ 600 sang 500 triệu. 6.098 dòng demo2_line gồm 4.192 Khớp, 809 Khác quy cách, 1.053 Không có hàng và 44 Sai nhóm, 208 dòng thiếu VAT. 1.482 dòng thuộc gói mở. match_expected là nhãn mẫu, thiếu biên bản nghiệm thu theo đội/bản về BOQ. 3.906 offer chỉ có ở 434 gói đã trao. Điểm kỹ thuật lịch sử không xác minh KT01. Không có chứng từ bảo lãnh theo gói để kiểm TC01 (90 ngày).

Hai hồ sơ có DT01 năm 2025 đã đối chiếu và HD01 ghi giá trị, hạn 01/05/2027 nhưng thiếu trạng thái xác nhận. DOI-YT có 6 tỷ doanh thu, HD01 2 tỷ, 280 giờ, 2 tỷ vốn. Các ngưỡng số NL01 và NL02 của 42 gói đều trong mức khai báo. 264 review trên bản 01 gồm 90 lịch sử và 42 đang mở mỗi hồ sơ. DOI-YT có 5 Theo, 2 Bổ sung, 35 Bỏ qua. 12 lý do ghi chờ HD01 kể cả 10 Bỏ qua. CN-IT có 3 Theo nhưng 2 trong đó thiếu doanh thu và 1 dưới ngưỡng hợp đồng khi so số khai báo. Review sinh theo ngành và chu kỳ, chỉ trỏ NL01,NL02. recommendations của R2 chỉ so hai số trong ngành, r2_ai tái dùng gợi ý đó. Không suy từ Theo, value_met, verified toàn hồ sơ hay nhãn dòng sang đạt mọi điều khoản. Đối chiếu workspace dùng nguồn và fingerprint khác.

Truy vấn kiểm lại sau khi đặt BIDSPHERE_DB tới bản sao (SQLite có JSON1)

```sql
SELECT status,count(*),min(budget),max(budget),min(closes),max(closes),min(capital),max(capital),min(hours),max(hours) FROM demo2_tender GROUP BY status;
SELECT sector,count(*),sum(status='Đang mở') FROM demo2_tender GROUP BY sector;
SELECT version,count(*),sum(json_array_length(requirements)=4) FROM demo2_revision GROUP BY version;
SELECT profile,decision,count(*),sum(json_extract(requirements,'$[0].amount')>revenue),sum(json_extract(requirements,'$[1].amount')>json_extract(evidence,'$.HD01.value_vnd')) FROM demo2_review JOIN demo2_revision USING(code,version) JOIN demo2_profile ON profile=id GROUP BY profile,decision;
SELECT match_expected,count(*),sum(vat_pct IS NULL) FROM demo2_line GROUP BY match_expected;
SELECT status,count(*),count(DISTINCT code) FROM demo2_offer JOIN demo2_tender USING(code) GROUP BY status;
```
