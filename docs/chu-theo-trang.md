# Chữ theo trang cho phần bóc tách điều kiện

Backend đọc một lần mọi tệp đã lưu và giữ chữ theo từng trang. Phần bóc tách lấy chữ qua API, không cần mở lại PDF, và luôn có trang nguồn để trích dẫn.

## Lấy dữ liệu

Chạy `read_documents.py` sau mỗi lần nhập hồ sơ, xem [README](../README.md#đọc-trước-tài-liệu-đã-lưu). Sau đó gọi:

```text
GET /api/bid-workspace/{code}/{version}/pages?saved_only=true
```

Kết quả gồm `items`, mỗi mục là một trang hoặc một phần, và `notes`, tên các tệp và trang chưa đọc được.

| Trường | Nghĩa |
| --- | --- |
| `item_key` | Mã tài liệu trong gói |
| `label` | Tên tệp, hoặc tên mục trong biểu mẫu e-GP |
| `page` | Số trang của PDF. Với biểu mẫu là số thứ tự phần. Word và Excel không có |
| `location` | Chỗ ghi trong trích dẫn: `PDF trang N`, `OCR trang N`, `Webform`, hoặc vị trí trong Word và Excel |
| `text` | Chữ của trang, tối đa 80.000 ký tự |
| `link` | Đường dẫn mở đúng nguồn |

`location` bắt đầu bằng `OCR` là chữ nhận từ ảnh, có thể sai như mô tả ở [phần cuối](#độ-chính-xác-của-chữ-nhận-từ-ảnh). Quyết định kết quả chọn nhà thầu được bỏ qua khi nguồn có xếp nhóm cho tệp.

## Hai ví dụ từ gói `IB2600636833/01`

Trang PDF, phần `text` được rút gọn:

```json
{
  "item_key": "attachment:ae0380dc76fadbb4601edae7047d538e4404d0a47575dee106df2f3271a056af",
  "label": "Chuong V Yeu cau ky thuat dieu chinh.pdf",
  "page": 10,
  "location": "PDF trang 10",
  "link": "/api/procurement/notices/IB2600636833/01/materials/attachment%3Aae03…56af/file?saved_only=true#page=10",
  "text": "… 5. Tài liệu, chứng từ và hướng dẫn vận hành\n\n Nhà thầu có trách nhiệm bàn giao cho Chủ đầu tư các tài liệu, chứng từ sau: …"
}
```

Một mục trong biểu mẫu e-GP:

```json
{
  "item_key": "section:BD.CG.02.0095:1",
  "label": "Mục 2.2. Tiêu chuẩn đánh giá về nhân sự chủ chốt",
  "page": 1,
  "location": "Webform",
  "link": "/api/procurement/notices/IB2600636833/01/materials/section%3ABD.CG.02.0095%3A1/content?saved_only=true",
  "text": "isPersonnel: 0"
}
```

## Cần biết khi bóc tách

- **Đọc hết `items`.** Màn rà soát chỉ giữ 4 câu đầu cho mỗi điều kiện. Trong 6 E-HSMT mẫu dài 99–171 trang, 39 trên 55 trang có câu về nhân sự nằm sau trang 40.
- **Không yêu cầu khác với thiếu nguồn.** Khi biểu mẫu ghi `isPersonnel: 0` và không tài liệu nào khác nhắc tới nhân sự chủ chốt, điều kiện có trạng thái `not_required`. Nguồn không giải nghĩa mã này. Cách hiểu dựa trên 3 gói đã lưu: hai gói ghi 0 không có bảng nhân sự, một gói ghi 1 thì có. Người rà vẫn phải xác nhận.
- **Bảo đảm dự thầu** nằm ở Chương II, phần này chưa có trong 3 gói đã lưu nên đang báo thiếu nguồn. Lần nhập tiếp theo có đọc Chương II. Khi đó cần xem biểu mẫu ghi điều kiện này bằng trường nào.

## Độ chính xác của chữ nhận từ ảnh

Đo ngày 26/12/2026 với Tesseract 5.4.0 và `tessdata_fast`. Các trang E-HSMT mẫu đã có sẵn chữ được đổi thành ảnh, đọc lại rồi so với chữ gốc. Bản scan mờ hoặc nghiêng có thể kém hơn.

| Nội dung | Kết quả | Nên làm khi bóc tách |
| --- | --- | --- |
| Từ, trên 12 trang | Đúng 96,8%, bỏ dấu thì đúng 99,2% | So từ khoá sau khi bỏ dấu |
| Tìm điều kiện bằng từ khoá, trên 70 trang | Có dấu tìm được 93/97 lần, bỏ dấu đủ 97/97 và không nhầm | Như trên |
| Số tiền, gồm 44 số trên trang mẫu và 5 số trên bản scan thật | Mọi chữ số đều đúng, 2 số bị chèn dấu cách | Bỏ dấu cách nằm trong số. Trang gốc ghi `2.335.241`, chữ nhận được là `2.335. 241` |
| Số ngắn kèm đơn vị như `1 người`, `01 hợp đồng`, trên 24 trang | Đúng 37/42 | Không tự kết luận từ số này. Số 1 hay thành `l` hoặc `I`, ví dụ trang gốc ghi `141`, chữ nhận được là `l4I` |

Người rà vẫn cần đối chiếu số tiền, số lượng, số năm và ngày với trang gốc.
