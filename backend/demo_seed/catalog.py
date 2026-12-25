"""Invented products, organizations and profiles for the frozen 2026-12-26 scenario."""

import json

BATCH = "bidsphere-demo-r2-v1"
AS_OF = "2026-12-26"
PROVINCES = (
    "Hà Nội",
    "Đà Nẵng",
    "TP.HCM",
    "Cần Thơ",
    "Hải Phòng",
    "Huế",
    "Đồng Nai",
    "Khánh Hòa",
)
# Name, base unit, synthetic unit estimate in VND.
CATALOG = {
    "YT": (
        "Y tế",
        [
            ("Paracetamol 500 mg", "viên", 800),
            ("Găng khám không bột", "đôi", 2800),
            ("Máy siêu âm xách tay", "máy", 145000000),
            ("Dung dịch đối chứng xét nghiệm", "lọ", 390000),
            ("Amoxicillin 500 mg", "viên", 1600),
            ("Băng cuộn vô khuẩn", "cuộn", 15000),
            ("Paracetamol 500 mg", "viên", 930),
            ("Paracetamol 500 mg", "viên", 970),
            ("Paracetamol 500 mg", "viên", 890),
            ("Paracetamol 500 mg", "viên", 850),
        ],
    ),
    "IT": (
        "CNTT và viễn thông",
        [
            ("Máy chủ rack", "máy", 72000000),
            ("Laptop Core i7", "máy", 19000000),
            ("Bộ chuyển mạch", "cái", 4300000),
            ("Giấy phép phần mềm", "gói", 1250000),
            ("Camera giám sát", "cái", 1700000),
            ("Bộ phát thanh số", "bộ", 8900000),
        ],
    ),
    "DI": (
        "Điện và tự động hóa",
        [
            ("Máy biến áp", "máy", 83000000),
            ("Cáp điện hạ thế", "m", 46000),
            ("Tủ phân phối", "tủ", 12500000),
            ("Tấm pin mặt trời", "tấm", 2400000),
            ("Cảm biến áp suất", "cái", 850000),
        ],
    ),
    "CK": (
        "Cơ khí và vận tải",
        [
            ("Xe cứu thương", "xe", 920000000),
            ("Xe ép rác", "xe", 780000000),
            ("Xe tải nhẹ", "xe", 340000000),
            ("Máy xúc", "máy", 460000000),
            ("Dây chuyền đóng gói", "bộ", 265000000),
        ],
    ),
    "GD": (
        "Giáo dục và văn phòng",
        [
            ("Bảng dạy học thông minh", "bộ", 23000000),
            ("Bàn ghế học sinh", "bộ", 1150000),
            ("Ghế hội trường", "cái", 940000),
            ("Điều hòa", "máy", 11200000),
            ("Máy in", "máy", 4900000),
        ],
    ),
    "NN": (
        "Nông nghiệp và môi trường",
        [
            ("Phân bón hữu cơ", "kg", 7400),
            ("Hạt giống lúa", "kg", 29000),
            ("Hóa chất xử lý nước", "kg", 18000),
            ("Trạm quan trắc", "bộ", 170000000),
        ],
    ),
}


def packed(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def bidder(number):
    return f"NT-{number % 24:02}"


def seed_catalog(db):
    for pos, province in enumerate(PROVINCES):
        for prefix, kind in (
            ("BV", "Bệnh viện"),
            ("DT", "Chủ đầu tư"),
            ("MT", "Bên mời thầu"),
            ("DG", "Tổ chức đấu giá"),
        ):
            org = f"{prefix}-{pos}"
            db.execute(
                "INSERT INTO demo2_org VALUES(?,?,?,?,?,?)",
                (
                    org,
                    BATCH,
                    f"{kind} mẫu {province}",
                    kind,
                    province,
                    f"Đăng ký mô phỏng {org}",
                ),
            )
    for i in range(24):
        org = bidder(i)
        db.execute(
            "INSERT INTO demo2_org VALUES(?,?,?,?,?,?)",
            (
                org,
                BATCH,
                f"Nhà phân phối mẫu {i + 1:02}",
                "Nhà thầu",
                PROVINCES[i % 8],
                f"Đăng ký mô phỏng {org}",
            ),
        )
    for profile, kind, sector, province, hours, capital in [
        ("DOI-YT", "Đội", "Y tế", "Hà Nội", 280, 2000000000),
        ("CN-IT", "Cá nhân", "CNTT và viễn thông", "Đà Nẵng", 120, 600000000),
    ]:
        evidence = {
            "DT01": {"type": "Doanh thu", "year": 2025, "status": "Đã đối chiếu"},
            "HD01": {
                "type": "Hợp đồng tương tự",
                "value_vnd": capital,
                "expires": "2027-05-01",
            },
        }
        db.execute(
            "INSERT INTO demo2_profile VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                profile,
                BATCH,
                kind,
                sector,
                province,
                capital * 3,
                hours,
                capital,
                packed(evidence),
                bidder(8 if profile == "DOI-YT" else 9),
            ),
        )
    for group, (sector, entries) in CATALOG.items():
        for i, (name, unit, price) in enumerate(entries):
            model = f"{group}-{i + 1:02}"
            spec = {
                "pack_size": 30 if unit == "viên" else 1,
                "standard": f"TC-MẪU-{group}-{i + 1}",
            }
            docs = {
                "MA": "2027-06-30",
                "CO/CQ": "Có bản mẫu",
                "warranty_months": 24,
                "inspection": "Cần xác minh",
            }
            if group == "YT":
                docs = {
                    "registration": f"SĐK-MẪU-{i + 1:02}",
                    "expires": ["2027-01-10", "2026-12-01", "2028-12-31"][i % 3],
                    "device_class": (
                        None if unit == "viên" else {1: "A", 2: "C", 3: "D", 5: "B"}[i]
                    ),
                    "ceiling_vnd": (price if i == 4 else None),
                    "price_rule": [
                        "Đàm phán giá",
                        "Tập trung địa phương",
                        "Tập trung quốc gia",
                    ][i % 3],
                }
                if unit == "viên":
                    spec.update(
                        inn=name.split()[0],
                        strength="500 mg",
                        form="Viên nang" if i == 4 else "Viên nén",
                        route="Uống",
                        technical_group=str(1 + i % 5),
                    )
            origin = ("Việt Nam", "Ấn Độ", "Đức", "Nhật Bản")[i % 4]
            db.execute(
                "INSERT INTO demo2_product VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (
                    model,
                    BATCH,
                    sector,
                    name,
                    f"Hãng mẫu {group}-{1 + i % 3}",
                    origin,
                    unit,
                    price,
                    bidder(i),
                    packed(spec),
                    packed(docs),
                ),
            )
            if i != 3:  # Fourth entry deliberately missing from both inventories.
                for profile in ("DOI-YT", "CN-IT"):
                    db.execute(
                        "INSERT INTO demo2_stock VALUES(?,?,?,?,?)",
                        (
                            profile,
                            model,
                            1500 + i * 10,
                            spec["pack_size"],
                            spec.get("technical_group"),
                        ),
                    )
