# Một buổi thực hành trích điều kiện HSMT tiếng Việt

**Đầu ra.** Từ một điều khoản có mã nguồn, lấy loại điều kiện, giá trị và đơn vị. Ví dụ NL01 của DEMO2-0001/01 yêu cầu doanh thu 500.000.000 VND. Kết quả API còn giữ đúng câu gốc để người duyệt đối chiếu. Các điều khoản chưa có ngưỡng rõ trả về `null`.

### 1. Chuẩn bị môi trường

Chạy từ gốc repo trên Linux với Python 3.12. Môi trường Torch riêng giúp khởi động web nhanh. Bài đã chạy bằng CPU, ba luồng. Checkpoint đa ngôn ngữ DistilBERT có tiếng Việt, giấy phép Apache-2.0, khoảng 520 MiB cho bộ tệp nền. Dành thêm vài GB đĩa cho môi trường Python. Lần tải đầu cần Internet. Script cố định revision và kiểm từng checksum. [Mã tải checkpoint](../backend/training/prepare_base.py)

```bash
uv venv --python 3.12 backend/training/.local/venv
PY=backend/training/.local/venv/bin/python
uv pip install --python "$PY" torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
uv pip install --python "$PY" transformers==4.57.6 safetensors==0.8.0
"$PY" backend/training/prepare_base.py
python3 -m backend.demo_seed --db /tmp/bidsphere-hoc.sqlite3 seed --size 500
```

### 2. Đọc nhãn và chạy đối chứng

Trích từng mục có ID từ HTML HSMT. Nhãn NL01 là doanh thu, NL02 là hợp đồng tương tự, TC01 là hiệu lực bảo lãnh. Lớp còn lại dùng cho điều khoản khác. Đối chứng tìm các cụm tiếng Việt rồi đọc số và đơn vị có thật trong câu. Có nhiều giá trị hoặc sai đơn vị thì bộ đọc có thể từ chối. Hai phiên bản của một mã luôn thuộc cùng tập. Mã điều khoản được bỏ khỏi đầu câu trước khi phân loại. [Bộ đọc nguồn](../backend/training/clauses.py) · [10 câu thử cách diễn đạt khác](../backend/training/challenge.jsonl)

```bash
PYTHONPATH=backend/training "$PY" - <<'PY'
from clauses import extract_value, rule_label
text = "Doanh thu tối thiểu 500 triệu đồng."
print(extract_value(rule_label(text), text))
PY
```

### 3. Tinh chỉnh và kiểm lại

Đóng băng trọng số nền, học LoRA hạng 4 cùng đầu phân loại. Lệnh sau tạo adapter và báo cáo mới trong thư mục thực hành, chọn trọng số theo validation rồi nạp lại để đo. Phần đọc số và đơn vị dùng chung với đối chứng.

```bash
OUT=backend/training/.local/lan-thu
"$PY" backend/training/train.py train --db /tmp/bidsphere-hoc.sqlite3 \
  --out "$OUT" --limit 120 --epochs 3 --batch 16
```

Máy ít bộ nhớ có thể bắt đầu với `--limit 36 --epochs 1 --batch 2`. Tập nhỏ dành để kiểm luồng train → lưu → nạp. Để so điểm với kết quả trong repo, dùng cấu hình 120 mã và seed 20261226. Máy có Torch hỗ trợ CUDA có thể truyền `--device cuda`.

### 4. Đọc câu mới và mở API

```bash
"$PY" backend/training/train.py infer --out "$OUT" <<'JSON'
[{"id":"DIEU-7","quote":"Doanh thu tối thiểu 650 triệu đồng."}]
JSON
curl -s http://127.0.0.1:8000/api/r2/extract-local -H 'Content-Type: application/json' \
  -d '{"code":"DEMO2-0001","version":"01"}'
```

API dùng adapter đã nghiệm thu tại `backend/training/model/`, runtime và checkpoint ở `.local/`. Khi runtime thiếu hoặc đang bận, phản hồi ghi `method=rules` và lý do tại `state`. Đọc thử bản 00 và 01 để thấy giá trị doanh thu thay đổi cùng nguồn. `GET /api/r2/matches` đối chiếu dữ liệu điều kiện đã xác minh với hồ sơ đội. Việc trích thử bằng mô hình không tự ghi đè điều kiện hoặc quyết định xếp gói.

### Kết quả đã đo

| Tập | Quy tắc | LoRA và bộ đọc số |
| --- | --- | --- |
| Test giữ riêng 18 mã, 80 câu | 60 trường đúng có căn cứ, 20 câu để trống đúng | 60 trường đúng có căn cứ, 20 câu để trống đúng |
| 10 câu đổi cách diễn đạt | Đúng 7/10, bỏ sót 3 trường | Đúng 7/10, bỏ sót 3 trường |

Tập train/validation/test lần lượt có 84/18/18 mã và 368/80/80 câu. Có 15.364 tham số được học. Lần chạy CPU ghi nhận 8,52 giây trong phần huấn luyện và đánh giá, 0 lượt gọi API thương mại. Các hồ sơ sinh từ cùng mẫu câu nên điểm test cao. Ba lỗi trên tập diễn đạt khác được lưu nguyên câu, nhãn và dự đoán để Khoa kiểm lại. Dữ liệu này chưa cho thấy LoRA vượt quy tắc hay làm tăng tỷ lệ trúng thầu. [Kết quả và từng lỗi](../backend/training/model/evaluation.json)
