"""Simulated assets, two sale rounds, illustrations and downloadable rules."""

from datetime import datetime, timedelta

from .catalog import BATCH, PROVINCES

ASSETS = [
    (
        "Đất nền",
        "Thửa đất có đường tiếp giáp",
        2400000000,
        '<path d="m25 88 88-55 92 35-81 55Z" fill="#bfccac"/><path d="m10 101 100-65m22 90 82-50" stroke="#696b65" stroke-width="7"/>',
    ),
    (
        "Xe cộ",
        "Xe tải thanh lý",
        330000000,
        '<path d="M22 45h110v53H22z M134 60h38l22 22v16h-60z" fill="#9cb7c1"/><g fill="#39454a"><circle cx="48" cy="101" r="12"/><circle cx="163" cy="101" r="12"/></g>',
    ),
    (
        "Máy móc",
        "Dây chuyền cơ khí",
        790000000,
        '<g fill="#88939a"><path d="M20 88h175v14H20z M42 65h30v20H42z M90 48h42v37H90z M151 62h33v23h-33z"/></g>',
    ),
    (
        "Quyền khai thác",
        "Khu khai thác khoáng sản",
        950000000,
        '<path d="m18 107 56-65 27 35 35-49 60 79Z" fill="#9a9689"/>',
    ),
    (
        "Biển số xe",
        "Quyền sử dụng biển số mẫu",
        55000000,
        '<rect x="35" y="45" width="150" height="55" rx="6" fill="white" stroke="#555"/><text x="58" y="80" font-family="sans-serif" font-size="21">DEMO 016</text>',
    ),
    (
        "Thi hành án",
        "Kho hàng chờ bàn giao",
        1700000000,
        '<path d="M30 63 110 30l84 33v45H30z" fill="#b5b7af"/><path d="M79 68h60v40H79z" fill="#646c6c"/>',
    ),
]


def seed_auctions(db):
    for i, (category, name, price, shape) in enumerate(ASSETS):
        image = f"tai-san-{i + 1}.svg"
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 150"><title>{name} giả lập</title><rect width="220" height="150" fill="#f0f1ed"/>{shape}<text x="12" y="143" font-family="sans-serif" font-size="10">MINH HỌA TÀI SẢN MÔ PHỎNG</text></svg>'
        db.execute(
            "INSERT INTO demo2_file VALUES(?,?,?,?,?)",
            (image, BATCH, None, "Minh họa loại tài sản", svg.encode()),
        )
        for offset in range(4):
            idx = i + 6 * offset
            asset = f"TS-{idx + 1:03}"
            province = PROVINCES[idx % 8]
            origin = [
                "Thanh lý tự nguyện",
                "Ngân hàng phát mãi",
                "Cưỡng chế thi hành án",
            ][idx % 3]
            risk = [
                "Có giấy tờ gốc; người mua chịu phí sang tên.",
                "Chưa bàn giao mặt bằng; cần xác minh thuế tồn đọng.",
                "Cần đối chiếu giấy tờ gốc và tình trạng tranh chấp.",
            ][idx % 3]
            db.execute(
                "INSERT INTO demo2_asset VALUES(?,?,?,?,?,?,?,?,?,?)",
                (
                    asset,
                    BATCH,
                    name,
                    category,
                    province,
                    f"DG-{idx % 8}",
                    origin,
                    risk,
                    None if idx % 7 == 0 else price * 125 // 100,
                    image,
                ),
            )
            for round_no in (1, 2):
                deposit_until = datetime(2026, 12, 26, 12) + timedelta(
                    days=idx % 8 - 1 - (30 if round_no == 1 else 0)
                )
                sale = deposit_until + timedelta(days=4)
                opening = price * (110 if round_no == 1 else 100) // 100
                outcome = (
                    "Không thành"
                    if round_no == 1
                    else (
                        "Sắp diễn ra"
                        if deposit_until.date() >= datetime(2026, 12, 26).date()
                        else "Đã khóa nhận cọc"
                    )
                )
                if round_no == 1 and offset == 3:
                    outcome = "Đã hủy"
                if offset == 2 and round_no == 2:
                    deposit_until -= timedelta(days=20)
                    sale -= timedelta(days=20)
                    outcome = "Thành công"
                registration = deposit_until - timedelta(hours=2)
                rules = (
                    f'<!doctype html><meta charset="utf-8"><title>Quy chế {asset}</title><h1>Quy chế mô phỏng {asset} · phiên {round_no}</h1>'
                    f"<p>{name} tại {province}. {origin}. {risk}</p><p>Xem tài sản tại kho mẫu {province} "
                    f"ngày {(registration - timedelta(days=3)).date()}. Hình thức {'trực tuyến' if idx % 2 else 'trực tiếp'}.</p>"
                    f"<p>Nhận hồ sơ đến {registration}, nhận cọc đến {deposit_until}, mở phiên {sale} (giờ Việt Nam).</p>"
                )
                db.execute(
                    "INSERT INTO demo2_session VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        asset,
                        round_no,
                        sale.isoformat(),
                        registration.isoformat(),
                        deposit_until.isoformat(),
                        opening,
                        opening // 10,
                        opening // 100,
                        outcome,
                        opening * 108 // 100 if outcome == "Thành công" else None,
                        rules,
                    ),
                )
