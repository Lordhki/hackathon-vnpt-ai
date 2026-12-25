"""Read auction fixtures, derive comparison metrics and persist per-round reminders."""

from collections import defaultdict
from datetime import datetime, timedelta
from html import unescape
import re

from fastapi import HTTPException

NOW = datetime(2026, 12, 26, 0, 0)


def auction_rows(db):
    db.execute("""CREATE TABLE IF NOT EXISTS r2_auction_follow (
       asset TEXT NOT NULL, round INTEGER NOT NULL, channel TEXT NOT NULL,
       PRIMARY KEY(asset,round,channel),FOREIGN KEY(asset,round) REFERENCES demo2_session(asset,round) ON DELETE CASCADE)""")
    rows = [
        dict(r)
        for r in db.execute("""SELECT a.*,s.round,s.sale_on,s.registration_until,s.deposit_until,
       s.opening,s.deposit,s.step,s.outcome,s.final_vnd,s.rules_html,o.name org_name
       FROM demo2_asset a JOIN demo2_session s ON s.asset=a.id JOIN demo2_org o ON o.id=a.organizer
       ORDER BY s.sale_on DESC,a.id,s.round DESC""")
    ]
    follows = defaultdict(list)
    for asset, rnd, channel in db.execute(
        "SELECT asset,round,channel FROM r2_auction_follow"
    ):
        follows[asset, rnd].append(channel)
    for r in rows:
        text = unescape(re.sub("<[^>]+>", " ", r.pop("rules_html")))
        r["clause"] = " ".join(text.split())
        sentences = [
            part.strip()
            for part in re.split(r"(?<=\.)\s+", r["clause"])
            if part.strip()
        ]
        rules_link = f"/api/r2/special/auction/{r['id']}/{r['round']}/rules"
        r["checks"] = [
            {
                "field": field,
                "quote": next((s for s in sentences if term in s.casefold()), None),
                "url": rules_link,
            }
            for field, term in [
                ("Nguồn gốc", r["source_type"].casefold()),
                ("Giấy tờ gốc", "giấy tờ gốc"),
                ("Kê biên", "kê biên"),
                ("Tranh chấp", "tranh chấp"),
                ("Bàn giao", "bàn giao"),
                ("Thuế tồn đọng", "thuế tồn đọng"),
                ("Phí sang tên", "phí sang tên"),
                ("Xem tài sản", "xem tài sản"),
            ]
        ]
        r["mode"] = "Trực tuyến" if "trực tuyến" in text else "Trực tiếp"
        r["hours_left"] = (
            datetime.fromisoformat(r["deposit_until"]) - NOW
        ).total_seconds() / 3600
        r["open"] = (
            datetime.fromisoformat(r["registration_until"]) > NOW
            and r["outcome"] == "Sắp diễn ra"
        )
        r["spread"] = (
            round((r["opening"] / r["comparison_vnd"] - 1) * 100, 1)
            if r["comparison_vnd"]
            else None
        )
        r["channels"] = follows[r["id"], r["round"]]
        r["remind_at"] = (
            datetime.fromisoformat(r["deposit_until"]) - timedelta(hours=48)
        ).isoformat()
    for r in rows:
        earlier = [
            other
            for other in rows
            if other["category"] == r["category"]
            and other["final_vnd"]
            and other["sale_on"] < r["sale_on"]
        ]
        r["comparables"] = len(earlier)
        r["uplift"] = (
            round(
                100
                * sum(o["final_vnd"] / o["opening"] - 1 for o in earlier)
                / len(earlier),
                1,
            )
            if earlier
            else None
        )
        closed = [
            x
            for x in rows
            if x["organizer"] == r["organizer"]
            and x["outcome"] in ("Thành công", "Không thành", "Đã hủy")
        ]
        r["org_closed"], r["org_won"], r["org_cancelled"] = (
            len(closed),
            sum(x["outcome"] == "Thành công" for x in closed),
            sum(x["outcome"] == "Đã hủy" for x in closed),
        )
    return rows


def follow(db, asset, rnd, channels):
    valid = next(
        (r for r in auction_rows(db) if r["id"] == asset and r["round"] == rnd), None
    )
    if not valid:
        raise HTTPException(404, "Không tìm thấy phiên đấu giá.")
    if channels and not valid["open"]:
        raise HTTPException(422, "Phiên đã khóa hồ sơ hoặc kết thúc.")
    db.execute("DELETE FROM r2_auction_follow WHERE asset=? AND round=?", (asset, rnd))
    db.executemany(
        "INSERT INTO r2_auction_follow VALUES(?,?,?)",
        [(asset, rnd, c) for c in sorted(set(channels))],
    )
    event_id = f"auction-follow-{asset}-{rnd}"
    if channels:
        db.execute(
            "INSERT OR REPLACE INTO r2_event(id,label,url) VALUES(?,?,?)",
            (
                event_id,
                f"Theo dõi {asset} · phiên {rnd} · hạn cọc {valid['deposit_until']}",
                f"/api/r2/special/auction/{asset}/{rnd}/rules",
            ),
        )
    else:
        db.execute("DELETE FROM r2_event WHERE id=?", (event_id,))
    return dict(
        channels=sorted(set(channels)),
        remind_at=valid["remind_at"],
        delivery="Lịch nhắc mô phỏng trong ứng dụng",
    )
