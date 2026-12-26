# Minh chứng năng lực của đội

Backend lưu giấy tờ chứng minh năng lực của đội, rồi so từng giấy với điều kiện và ngày đóng thầu của từng gói. Chỉ giấy đã có người xác nhận mới được tính. Trang rà soát gói đã hiện kết quả. Màn hình nhập giấy tờ chưa có, nên phần API dưới đây viết cho người làm màn hình đó.

## Ba loại giấy tờ

| `requirement` | Giấy tờ | Cần ghi, ngoài tên và tệp | Được tính cho một gói khi |
| --- | --- | --- | --- |
| `revenue` | Báo cáo tài chính của một năm | `year`, `value_vnd` | Năm đó nằm trong các năm gói yêu cầu |
| `contract` | Hợp đồng tương tự đã nghiệm thu | `accepted_on`, `value_vnd` | Nghiệm thu từ 01/01 của năm gói ghi tới ngày đóng thầu, và đủ giá trị |
| `personnel` | Bằng cấp hoặc chứng chỉ của một người | `holder`, `valid_until` | Còn hạn vào ngày đóng thầu, tính cả ngày cuối |

Tiền luôn ghi bằng đồng. Ngày ghi dạng `2027-01-05`. Giấy không có thời hạn thì gửi `no_expiry: true`, vì ngày hết hạn để trống được hiểu là còn thiếu.

## API

| Việc | Lệnh |
| --- | --- |
| Xem danh sách | `GET /api/bid-workspace/proofs`. Thêm `?retired=true` để xem cả giấy đã ngừng dùng |
| Thêm | `POST /api/bid-workspace/proofs` |
| Sửa | `PUT /api/bid-workspace/proofs/{id}`, gửi đủ các trường kèm `revision` |
| Gắn hoặc thay tệp | `PUT /api/bid-workspace/proofs/{id}/file?name=…&revision=…`, phần thân là nội dung tệp |
| Xác nhận, ngừng dùng, mở lại | `PUT /api/bid-workspace/proofs/{id}/status`, gửi `status`, `by` và `revision`. `status` lần lượt là `confirmed`, `retired`, `declared` |
| Mở tệp | `GET /api/bid-workspace/proofs/{id}/file` |

Tệp nhận PDF, DOCX, XLSX, PNG và JPG, tối đa 12 MB.

Thứ tự thường dùng là thêm, gắn tệp, rồi xác nhận:

```text
POST /api/bid-workspace/proofs
{"requirement": "personnel", "title": "Chứng nhận an toàn lao động (mô phỏng)", "holder": "Nguyễn Văn A", "valid_until": "2027-01-05"}

PUT /api/bid-workspace/proofs/6/file?name=chung-nhan-an-toan.pdf&revision=1
nội dung tệp

PUT /api/bid-workspace/proofs/6/status
{"status": "confirmed", "by": "Người rà (demo)", "revision": 2}
```

Mỗi lệnh ghi trả về giấy tờ với `revision` mới, lệnh kế tiếp gửi lại số này. Sửa nội dung hoặc thay tệp thì phải xác nhận lại. Bảng `bid_proof` được tạo khi lưu giấy tờ đầu tiên, nên mở web không làm đổi database chung.

### Một giấy tờ

Dữ liệu trong các ví dụ là mô phỏng.

```json
{
  "id": 6,
  "team": "demo",
  "requirement": "personnel",
  "title": "Chứng nhận an toàn lao động (mô phỏng)",
  "holder": "Nguyễn Văn A",
  "year": null,
  "value_vnd": null,
  "accepted_on": null,
  "valid_until": "2027-01-01",
  "no_expiry": false,
  "file_name": "chung-nhan-an-toan.pdf",
  "file_path": "proofs/07a448df…6386.pdf",
  "status": "confirmed",
  "status_by": "Người rà (demo)",
  "status_at": "2026-12-26T09:06:10+07:00",
  "revision": 5,
  "state": "verified",
  "missing": [],
  "same_file": [],
  "link": "/api/bid-workspace/proofs/6/file"
}
```

`same_file` là tên các giấy khác đang dùng chung đúng tệp này. Backend chỉ báo để người dùng xem lại, không chặn.

Màn hình lấy nhãn từ `state`:

| `state` | Nhãn | Nghĩa |
| --- | --- | --- |
| `incomplete` | Cần bổ sung | Còn thiếu các mục ghi trong `missing` |
| `declared` | Đã khai báo | Đủ thông tin, chờ người xác nhận |
| `verified` | Đã xác minh | Đã có người xác nhận |
| `expired` | Hết hiệu lực | Đã xác nhận nhưng hết hạn tính tới hôm nay |
| `retired` | Ngừng dùng | Giữ lại để tra cứu, không tính cho gói nào |

`state` tính theo hôm nay. Giấy có dùng được cho một gói hay không thì tính theo ngày đóng thầu của gói đó. Chứng nhận ở trên còn hiệu lực hôm nay, nhưng không dùng được cho gói đóng thầu ngày 02/01/2027.

### Khi trống và khi lỗi

| Trường hợp | Trả về |
| --- | --- |
| Chưa có giấy tờ | `{"items": []}` |
| Nội dung sai | `422`, ví dụ `{"detail": "Năm tài chính 2026 chưa kết thúc."}`. Khi thiếu trường hoặc sai kiểu, `detail` là danh sách |
| Người khác vừa sửa, hoặc đã có báo cáo của năm đó | `409`, ví dụ `{"detail": "Minh chứng đã được cập nhật. Tải lại trước khi lưu."}`. Giữ nội dung đang nhập để người dùng không phải gõ lại |
| Không có giấy tờ hoặc tệp | `404` |
| Tệp quá 12 MB | `413` |

## Kết quả trên từng gói

`GET /api/bid-workspace/{code}/{version}/analysis` có thêm các trường sau trong mỗi điều kiện:

| Trường | Nghĩa |
| --- | --- |
| `provided`, `provided_by` | Số đem so với ngưỡng và nơi lấy số đó. `proof` là từ giấy tờ, `profile` là số đội tự khai |
| `proofs` | Các giấy cùng loại, giấy được tính đứng trước. `usable` cho biết giấy có được tính không, `reason` nêu lý do và phần người rà còn phải xem |
| `gap` | Phần còn thiếu, để trống khi đủ |
| `state` | Có thêm `declared`: số tự khai đạt ngưỡng nhưng chưa có giấy tờ |

Giấy hết hạn trước ngày đóng thầu, lấy từ gói `IB2600645941/00`:

```json
{
  "key": "personnel",
  "state": "missing_profile",
  "gap": "Chưa có bằng cấp hoặc chứng chỉ dùng được vào ngày đóng thầu.",
  "proofs": [{
    "title": "Chứng nhận an toàn lao động (mô phỏng)",
    "usable": false,
    "reason": "Hết hạn ngày 01/01/2027, trước ngày đóng thầu 02/01/2027."
  }]
}
```

### Cách tính

- **Số tự khai chỉ loại được gói, không làm gói đạt.** Tự khai thấp hơn ngưỡng thì gói không đạt. Tự khai đủ ngưỡng mà chưa có giấy tờ thì vẫn phải bổ sung, và chưa xác nhận được điều kiện.
- **Doanh thu là bình quân của đủ các năm gói yêu cầu.** Thiếu năm nào thì `gap` ghi năm đó.
- **Gói đóng thầu từ tháng 1 tới hết tháng 3 dùng các năm trước năm vừa kết thúc.** Gói đóng tháng 1/2027 cần báo cáo 2023, 2024, 2025, chưa cần 2026. Quy định và ví dụ nằm ở trang 54–55 của [E-HSMT mẫu 07/2025](https://vista.gov.vn/vn-uploads/dau-thau/2025_07/e-hsmt-ban-quyen-pm.pdf).
- **Hợp đồng nhỏ hơn ngưỡng không làm gói bị loại**, vì đội có thể còn hợp đồng lớn hơn chưa nhập.
- **Không đọc được thì nói là không đọc được.** Khi gói không ghi số năm báo cáo, backend tạm tính 3 năm và ghi rõ trong `reason`. Khi gói không ghi giá trị hoặc mốc thời gian của hợp đồng, `reason` nhắc người rà tự xem.
- **Quyết định giữ lại giấy tờ đã dùng**, gồm mã, `revision` và tệp. Khi một giấy trong số đó đổi, gói được báo cần rà lại.

## Cách đã chọn

Thành viên 1 chọn cách đầu tiên ngày 26/12/2026.

| Cách | Lưu gì | Được | Mất |
| --- | --- | --- | --- |
| **Ba loại chính** | Báo cáo tài chính từng năm, hợp đồng tương tự, chứng chỉ nhân sự | Khớp ba điều kiện đang đọc được từ gói thật, mỗi loại có cách tính riêng | Chưa có giấy phép và bảo lãnh dự thầu |
| Một loại chung | Tên và ngày hết hạn tự gõ | Làm nhanh nhất | Báo cáo và hợp đồng không có ngày hết hạn, gõ tay dễ sai |
| Đủ loại | Ba loại chính, thêm giấy phép, ISO, bảo lãnh, thiết bị | Gần hồ sơ thật nhất | Dễ không kịp vòng 2 |

## Giới hạn

- **Web chưa có màn hình nhập.** Tới khi có, điều kiện doanh thu và hợp đồng chỉ xác nhận được với giấy tờ nhập qua API, vì số tự khai không đủ.
- **Chưa có đăng nhập.** API phục vụ một đội `demo`, tên người xác nhận là chữ tự gõ, và ai gọi được API đều mở được tệp. Chỉ dùng giấy tờ thật khi backend chạy trên máy cá nhân. Bảng đã có cột `team` để tách đội khi nhóm chốt cách đăng nhập.
- **Người rà vẫn phải xem** hợp đồng có cùng loại việc không, chứng chỉ có đúng vị trí không và có đủ số người không.
- **Năm tài chính** được hiểu là kết thúc ngày 31/12. Đội thành lập chưa đủ số năm gói yêu cầu được tính bình quân theo số năm đã có, phần này backend chưa làm.
- **Tệp nằm trong `data/proofs/`** và không lên Git. Khi chuyển máy, chép cả database và thư mục này.
