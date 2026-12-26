# BidTwin

[Kiến trúc và nghiệm thu MVP](acceptance.md) · [Chạy demo SQLite và API](demo.md) · [Kiểm kê dữ liệu](audit.md) · [Benchmark trước tích hợp TV1](shared-report.md)

## Prototype ngoại tuyến

Mốc so sánh `8985aba`. Chạy từ `backend/` với Python 3.12 và môi trường riêng. PuLP dùng CBC đi kèm trên Linux x86-64 đã thử. Bộ cài backend đã bao gồm PuLP cho demo R2.

```bash
python -m pip install -r requirements-import.txt -r bidtwin/requirements.txt
python -m unittest discover -v
python -m bidtwin.experiment > /tmp/bidtwin.json
python -c 'import json; from bidtwin.synthetic import fixture; print(json.dumps(fixture(100), indent=2))'
```

Xem [kết quả thực đo](report.md). [synthetic.py](synthetic.py) sinh dữ liệu giả lập, seed 206 + n. Dùng `dict(scenarios())` lấy bảy bộ đầu vào có tên. Không cần SQLite, PDF hay khóa dịch vụ. Ví dụ thay mục tiêu và ngân sách thời gian

```python
from bidtwin.synthetic import fixture
from bidtwin.portfolio import recommend

data = fixture(20)
data["config"]["objective"] = "count"
result = recommend(**data, algorithm="milp", seconds=5)
print(result["ids"], result["usage"], result["details"]["T000"])
```

## Hợp đồng đề xuất

Các dict/list tương thích JSON. Trong prototype cũ, đơn vị tiền của value và capital là **triệu VND nguyên**, giờ công chuẩn bị là số nguyên. Không tự làm tròn dữ liệu thật. Adapter R2 dùng VND nguyên xuyên suốt một lần chạy.

| Đầu vào | Trường và ý nghĩa |
|---|---|
| tenders[] | id chuỗi duy nhất theo phiên bản, deadline ngày YYYY-MM-DD, hours > 0, capital ≥ 0, value ≥ 0 khi tối đa giá trị, rule bắt buộc |
| company | capital ≥ 0, hours ánh xạ ngày sang giờ ≥ 0. Lịch đầy đủ cho kỳ tính, chỉ các ngày liệt kê có thể làm việc. Chưa biết lịch thì chưa chạy |
| assessments[id][field] | status verified kèm value, hoặc missing, conflicting, unresolved. Thiếu trường, null hay chuỗi trắng được xem là thiếu. Dữ liệu chưa xác minh không dùng để so sánh |
| config | objective thuộc value, score, count. criteria ánh xạ tên trường sang min, max, direction benefit/cost, weight ≥ 0. Tổng trọng số dương. min_coverage trong [0,1], mặc định 1 |
| Tham số chạy | algorithm thuộc greedy, exhaustive, milp. seconds là ngân sách giây cho các lần giải CBC cộng lại, mặc định 5 |

Quy tắc lá như `{"field":"years","op":">=","target":3}`. Toán tử số <, <=, >, >= hoặc == với kiểu tương thích, in với danh sách cùng kiểu. Ngưỡng do bên cung cấp quy tắc chuẩn hóa và xác nhận trước. Gộp đệ quy bằng `{"op":"and","rules":[...]}` hoặc or. AND gặp fail thì fail, OR gặp pass thì pass. Khi chưa có kết luận quyết định và có dữ liệu chưa rõ thì trả unknown. Không dùng cây rỗng để mặc định đạt.

Đầu ra gồm ids đề xuất, algorithm, status, objective, total theo đơn vị mục tiêu, usage theo vốn, giờ và từng hạn (used, limit, slack), binding là các dòng hết dư địa. Có thể có dòng trùng ý nghĩa, bằng giới hạn chưa chứng minh tăng giới hạn sẽ có lợi. details theo id chứa cây hard, score và reason. Phân biệt ineligible, review, missing_input, insufficient_coverage, selected, excluded. Gói được xét có reward và nhu cầu tài nguyên. blocked_if_added chỉ ra giới hạn sẽ vượt khi thêm trực tiếp vào tập hiện tại. Không khẳng định đây là nguyên nhân duy nhất, hay mọi gói được chọn đều bắt buộc trong mọi nghiệm tối ưu. Sai kiểu, giá trị ngoài thang hoặc cấu hình sai làm dừng lượt chạy.

## Mô hình

Chỉ xét hard = pass có đủ dữ liệu cho mục tiêu. Điểm mềm không bù được vi phạm. Với khoảng cố định [L,U], lợi ích có z = (v−L)/(U−L), chi phí có z = (U−v)/(U−L). Gọi K là tập quan sát xác minh được. Coverage = Σ_K w / Σ w. Từng đóng góp bằng w z / Σ_K w. Tổng nhân 10.000 và làm tròn một lần mỗi gói thành points. Khi Σ_K w = 0, points là null. Mặc định mục tiêu score chỉ xét đủ trọng số. Hạ ngưỡng có thể thiên vị gói ít dữ liệu. fit và risk trong ví dụ chỉ minh họa hai chiều điểm.

Biến nhị phân xᵢ chọn gói. Tối đa Σ rᵢ xᵢ với rᵢ là value, points hoặc 1. Yêu cầu

- Σ cᵢ xᵢ ≤ C, vốn giữ đồng thời cho các gói đã chọn, không xoay vòng.
- Σ hᵢ xᵢ ≤ Σ Hₜ và với mỗi hạn d, Σ_{dᵢ ≤ d} hᵢ xᵢ ≤ Σ_{t ≤ d} Hₜ.

Tất cả hồ sơ sẵn sàng từ đầu, chia nhỏ và chuyển người được, dùng một quỹ giờ đồng nhất. Mỗi kỳ kết thúc trước thời điểm nộp tương ứng. Làm theo hạn sớm nhất sẽ hoàn thành từng nhóm cùng hạn vì tổng việc đến hạn không vượt giờ tích lũy. Do vậy các bất đẳng thức đủ dưới giả định này. Không áp dụng trực tiếp cho lịch có ngày bắt đầu riêng, ca liên tục, vai trò chuyên biệt hoặc giờ đóng giữa ngày. Không tính nguồn lực thi công sau trúng thầu.

Greedy xếp giảm dần r rồi tăng id, thêm nếu còn khả thi. Vét cạn giới hạn 16 gói đủ điều kiện. Mô hình tuyến tính nhị phân cho phép CBC giải MILP và báo trạng thái. Hai phương pháp chính xác lần lượt tối đa mục tiêu, giảm giờ, giảm vốn rồi ưu tiên bộ id tăng dần nhỏ nhất theo thứ tự từ điển. CBC khóa từng cực trị rồi tối đa lần lượt các khối 16 bit chọn theo id. Giờ dương loại trường hợp một tập con thực sự hòa giờ. Hết giờ trả nghiệm khả thi đã giữ (ban đầu là Greedy), đánh dấu approximate kể cả khi chỉ còn bước phá hòa. Khởi tạo tiến trình và I/O có thể vượt ngân sách mềm. Chỉ so tính tái lập tuyệt đối khi hoàn tất phá hòa.

## Dữ liệu cần bàn giao

TV1 và TV2 dưới đây là giả định phân vai theo chức năng, cần nhóm xác nhận tên người phụ trách.

- **TV1 · Data & Backend** cung cấp nguồn, mã, phiên bản, id ghép, thời điểm chụp, hạn kèm múi giờ, trạng thái mở, giá gói, đơn vị tiền và phạm vi lô. Cùng đội dự thầu cung cấp mã đội, revision hồ sơ, quỹ giờ khả dụng từng kỳ sau công việc đã cam kết, ước lượng giờ và vốn từng gói, hạn mức vốn, đơn vị, nguồn và người xác nhận ước lượng. Phải tách vốn chuẩn bị khỏi giá trị hợp đồng.
- **TV2 · BidChain** cung cấp cùng khóa phiên bản, fingerprint, mã điều kiện, tính bắt buộc, toán tử, nhóm AND/OR, ngưỡng và đơn vị, giá trị đối chiếu, trạng thái, tham chiếu chưa giải quyết, xung đột, item_key, trang/vị trí, trích đoạn, xác nhận và hiệu lực. Với tiêu chí mềm cần giá trị có nguồn, thang đo và ngày cập nhật.
- **BidTwin và chủ nghiệp vụ** chốt mapping trường, trọng số, ngưỡng phủ, mục tiêu và phiên bản cấu hình. Chuyên viên giữ quyết định cuối. Không ghi vào review hoặc gọi API khi chạy thử.

Có thể đưa `workspace_fact(bid_workspace.assess(notice, team))` vào trường clearance cho rule mẫu. Adapter dùng go_available làm tín hiệu sẵn sàng, no_go làm cờ loại trong mô phỏng, dữ liệu cũ hoặc chưa rõ chuyển rà lại. Giữ snapshot và fingerprint bên nguồn. assess chưa phân biệt mọi xung đột với review, cần TV2 gắn nhãn rõ. Không suy ra xác nhận từ value_met. API /api/portfolio vẫn dùng trạng thái minh chứng và engine.choose như cũ.
