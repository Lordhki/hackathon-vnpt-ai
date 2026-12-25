"""Build linked, synthetic tender dossiers and lot-level awards."""

from datetime import date, timedelta
from html import escape

from .catalog import AS_OF, BATCH, CATALOG, PROVINCES, bidder, packed


def create_tender(db, number):
    cycle, sector_idx = divmod(number - 1, len(CATALOG))
    group = list(CATALOG)[sector_idx]
    sector, items = CATALOG[group]
    if group == "DI" and cycle % 3 == 1:
        sector = "Xây lắp hạ tầng điện"
    elif group == "IT" and cycle % 3 == 2:
        sector = "Dịch vụ triển khai CNTT"
    code = f"DEMO2-{number:04}"
    province_idx = (cycle + sector_idx) % len(PROVINCES)
    province = PROVINCES[province_idx]
    current = cycle % 13 == 0
    status = "Đang mở" if current else ("Đã hủy" if cycle % 17 == 0 else "Đã trao")
    if current:
        published = date.fromisoformat(AS_OF) - timedelta(
            days=(cycle + sector_idx) % 10
        )
        closes = date.fromisoformat(AS_OF) + timedelta(
            days=1 + (cycle + sector_idx) % 19
        )
    else:
        month = cycle % 36
        published = date(
            2024 + month // 12, month % 12 + 1, 1 + (cycle + sector_idx) % 7
        )
        closes = published + timedelta(days=14)
    award = closes + timedelta(days=5) if status == "Đã trao" else None
    # All open/closed decisions use the same frozen reference date.
    budget = 0
    lines, lots, display_rows = [], {}, []
    n_lines = {1: 120, 2: 1000}.get(number, 4 + (number * 7) % 13)
    for idx in range(n_lines):
        k = idx % len(items)
        name, unit, base = items[k]
        model = f"{group}-{k + 1:02}"
        factor = 1
        if unit == "kg" and cycle % 2:
            unit, factor = "tấn", 1000
        elif unit == "viên" and cycle % 3 == 2:
            unit, factor = "hộp", 30
        estimate_net = max(1, base * (95 + cycle % 17) // 100) * factor
        vat = None if (number + idx) % 29 == 0 else (5 if group == "YT" else 10)
        basis = "Chưa rõ" if vat is None else ("Gồm VAT" if cycle % 2 else "Chưa VAT")
        estimate = (
            estimate_net * (100 + (vat or 0)) // 100
            if basis == "Gồm VAT"
            else estimate_net
        )
        qty = (
            1 + (number + idx) % 3
            if base >= 10000000 or factor == 1000
            else 10 + (number * 3 + idx) % 180
        )
        reduction = 32 if (number + idx) % 23 == 0 else 4 + (idx + cycle) % 8
        awarded = estimate * (100 - reduction) // 100 if award else None
        lot = 1 + idx % 3
        winner = bidder(number + lot) if award else None
        pack = 100 if idx % 7 == 1 else (30 if items[k][1] == "viên" else 1)
        if k == 3:
            match = "Không có hàng"
        elif group == "YT" and items[k][1] == "viên" and idx % 11 == 10:
            match = "Sai nhóm"
        elif idx % 7 == 1:
            match = "Khác quy cách"
        else:
            match = "Khớp"
        required = {
            "pack_size": pack,
            "standard": f"TC-MẪU-{group}-{k + 1}",
            "single_brand": idx % 19 == 18,
        }
        if group == "YT" and items[k][1] == "viên":
            required["technical_group"] = str(1 + (k + int(match == "Sai nhóm")) % 5)
        lines.append(
            (
                code,
                idx + 1,
                model,
                lot,
                qty,
                unit,
                factor,
                vat,
                basis,
                estimate,
                awarded,
                winner,
                estimate * 82 // 100,
                match,
                packed(required),
            )
        )
        budget += qty * estimate
        if award:
            lots[lot] = lots.get(lot, 0) + qty * awarded
        display_rows.append(
            f"<tr><td>{idx + 1}</td><td>{lot}</td><td>{model} · {escape(name)}</td>"
            f"<td>{qty} {unit}</td><td>{estimate:,}</td><td>{basis}</td>"
            f"<td>{pack} / {required['standard']}</td></tr>"
        )
    title = f"{sector} · {items[(cycle // 2) % len(items)][0]} và danh mục kèm theo · đợt {cycle + 1}"
    buyer = f"{'BV' if group == 'YT' else 'DT'}-{province_idx}"
    hours, capital = 16 + number % 65, min(budget // 5, 1200000000)
    contract_end = (
        (award + timedelta(days=365)).isoformat() if award and cycle % 16 else None
    )
    db.execute(
        "INSERT INTO demo2_tender VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            code,
            BATCH,
            title,
            sector,
            province,
            buyer,
            f"MT-{province_idx}",
            str(published),
            str(closes),
            status,
            "Chỉ định thầu" if cycle % 11 == 3 else "Đấu thầu rộng rãi",
            budget,
            str(award) if award else None,
            contract_end,
            hours,
            capital,
        ),
    )
    db.executemany(
        "INSERT INTO demo2_line VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", lines
    )
    for lot, total in lots.items():
        for rank in range(3):
            db.execute(
                "INSERT INTO demo2_offer VALUES(?,?,?,?,?,?)",
                (
                    code,
                    lot,
                    bidder(number + lot + rank),
                    total * (100 + rank * 3) // 100,
                    89 - rank * 2,
                    rank == 0,
                ),
            )
    versions = ["00", "01"] if number % 10 == 1 else ["01"]
    for version in versions:
        issued = published - timedelta(days=1) if version == "00" else published
        revenue = (
            500000000 + (cycle % 8) * 400000000 + (100000000 if version == "00" else 0)
        )
        conditions = [
            {
                "id": "NL01",
                "label": "Doanh thu năm 2025 tối thiểu",
                "amount": revenue,
                "unit": "VND",
                "evidence": "DT01",
            },
            {
                "id": "NL02",
                "label": "Hợp đồng tương tự tối thiểu",
                "amount": capital,
                "unit": "VND",
                "evidence": "HD01",
            },
            {
                "id": "KT01",
                "label": "Quy cách và tiêu chuẩn theo từng dòng tại phụ lục",
                "annex": "BOQ",
            },
            {
                "id": "TC01",
                "label": "Hiệu lực bảo lãnh dự thầu tối thiểu",
                "amount": 90,
                "unit": "ngày",
            },
        ]
        terms = "".join(
            f'<li id="{c["id"]}">{c["id"]} · {c["label"]} {c.get("amount", "")} {c.get("unit", "")}</li>'
            for c in conditions
        )
        html = (
            f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>{code}/{version} · HSMT mô phỏng</title>'
            "<style>body{font:16px/1.5 system-ui;max-width:1000px;margin:2rem auto;padding:1rem}table{border-collapse:collapse;width:100%}"
            "td,th{padding:5px;border-bottom:1px solid #ccc;text-align:left}h1{font-size:1.6rem}</style>"
            f"<p>BidSphere · Hồ sơ mô phỏng</p><h1>{title}</h1><p>{code}/{version} · {province} · {buyer} / MT-{province_idx}</p>"
            f"<p>Phát hành {issued} · Đóng thầu {closes} · Dự toán {budget:,} đồng theo cơ sở thuế của từng dòng.</p>"
            f'<h2>Điều kiện dự thầu</h2><ul>{terms}</ul><h2 id="BOQ">Phụ lục khối lượng</h2><table>'
            "<thead><tr><th>Dòng</th><th>Lô</th><th>Mặt hàng</th><th>Khối lượng</th><th>Đơn giá dự toán</th><th>Thuế</th><th>Quy cách / tiêu chuẩn</th></tr></thead>"
            "<tbody>" + "".join(display_rows) + "</tbody></table></html>"
        )
        db.execute(
            "INSERT INTO demo2_revision VALUES(?,?,?,?,?,?)",
            (
                code,
                version,
                str(issued),
                packed(conditions),
                f"{code}-{version}-HSMT.html",
                html,
            ),
        )
    for profile in db.execute(
        "SELECT id,sector,province,revenue,org FROM demo2_profile ORDER BY id"
    ):
        same_sector, local = profile[1] == sector, profile[2] == province
        # Selected historical decisions connect profile, original HSMT, offer and award.
        participated = db.execute(
            "SELECT 1 FROM demo2_offer WHERE code=? AND bidder=? LIMIT 1",
            (code, profile[4]),
        ).fetchone()
        if not current and not participated:
            continue
        missing = cycle % 3 == 1 and current
        decision = (
            "Bổ sung"
            if missing and same_sector
            else ("Theo" if same_sector else "Bỏ qua")
        )
        if not current:
            decision = "Đã dự"
        why = (
            f"{'Cùng' if same_sector else 'Khác'} ngành {sector}; "
            f"{'cùng' if local else 'khác'} địa bàn {province}; doanh thu {profile[3]:,} "
            f"so với ngưỡng {revenue:,} VND."
            + (" Chờ xác minh HD01." if missing else "")
        )
        db.execute(
            "INSERT INTO demo2_review VALUES(?,?,?,?,?,?,?)",
            (
                code,
                "01",
                profile[0],
                decision,
                why,
                str(closes - timedelta(days=1)),
                "NL01,NL02",
            ),
        )
