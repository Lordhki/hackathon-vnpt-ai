"""Proof of what the team can do. A person confirms each paper before it counts for a tender."""

from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from procurement import DATA, catalog_db

VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")
# One team until the group decides how people sign in. Proofs are already stored, listed and changed per team.
TEAM = "demo"
# What each kind of proof has to state before somebody can confirm it.
NEEDED = {
    "revenue": {"year": "năm tài chính", "value_vnd": "doanh thu"},
    "contract": {"accepted_on": "ngày nghiệm thu", "value_vnd": "giá trị hợp đồng"},
    "personnel": {"holder": "tên người được cấp", "valid_until": "ngày hết hạn"},
}
BLANK = {"title": "", "holder": "", "year": None, "value_vnd": None, "accepted_on": None, "valid_until": None, "no_expiry": 0}
# What was checked about a contract that counts, by whether the tender states a value and a first year.
CONTRACT_CHECKED = {
    (True, True): "Đủ giá trị và đúng thời gian. Cần xem có cùng loại việc không.",
    (True, False): "Đủ giá trị. Cần xem thời gian và loại việc.",
    (False, True): "Đúng thời gian. Cần xem giá trị và loại việc.",
    (False, False): "Cần xem giá trị, thời gian và loại việc.",
}


class Invalid(ValueError):
    """The content itself is wrong. A plain ValueError means that somebody else changed the proof first."""


def today():
    return datetime.now(VIETNAM).date()


@contextmanager
def writing():
    """The table appears with the first saved proof, not when a page is opened."""
    with catalog_db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS bid_proof (
            id INTEGER PRIMARY KEY, team TEXT NOT NULL,
            requirement TEXT NOT NULL CHECK(requirement IN ('revenue', 'contract', 'personnel')),
            title TEXT NOT NULL, holder TEXT NOT NULL, year INTEGER, value_vnd INTEGER,
            accepted_on TEXT, valid_until TEXT, no_expiry INTEGER NOT NULL,
            file_name TEXT, file_path TEXT,
            status TEXT NOT NULL CHECK(status IN ('declared', 'confirmed', 'retired')),
            status_by TEXT NOT NULL, status_at TEXT, revision INTEGER NOT NULL)""")
        conn.execute("BEGIN IMMEDIATE")
        yield conn


def missing(row):
    gaps = [label for field, label in NEEDED[row["requirement"]].items()
            if row[field] in (None, "") and not (field == "valid_until" and row["no_expiry"])]
    return gaps if row["file_path"] else [*gaps, "tệp"]


def described(conn, row):
    gaps = missing(row)
    if row["status"] == "retired":
        state = "retired"
    elif gaps:
        state = "incomplete"
    elif row["status"] == "declared":
        state = "declared"
    else:
        state = "expired" if row["valid_until"] and row["valid_until"] < today().isoformat() else "verified"
    shared = conn.execute("""SELECT title FROM bid_proof WHERE team=? AND file_path=? AND id!=? AND status!='retired'
        ORDER BY id""", (row["team"], row["file_path"], row["id"])).fetchall()
    return {**dict(row), "no_expiry": bool(row["no_expiry"]), "state": state, "missing": gaps,
            "same_file": [other["title"] for other in shared],
            "link": f"/api/bid-workspace/proofs/{row['id']}/file" if row["file_path"] else None}


def find(conn, proof_id, team):
    row = conn.execute("SELECT * FROM bid_proof WHERE id=? AND team=?", (proof_id, team)).fetchone()
    if row is None:
        raise LookupError(proof_id)
    return row


def require_current(row, revision):
    if row["revision"] != revision:
        raise ValueError("Minh chứng đã được cập nhật. Tải lại trước khi lưu.")


def require_active(row):
    if row["status"] == "retired":
        raise ValueError("Minh chứng đã ngừng dùng. Mở lại trước khi sửa hoặc xác nhận.")


def require_free_year(conn, team, year, proof_id=None):
    if year is not None and conn.execute("""SELECT 1 FROM bid_proof
            WHERE team=? AND year=? AND status!='retired' AND id IS NOT ?""", (team, year, proof_id)).fetchone():
        raise ValueError(f"Đã có báo cáo tài chính năm {year}. Sửa bản đang có hoặc ngừng dùng bản đó trước.")


def update(conn, row, **changes):
    """Write one change. Anything but a new status sends the proof back to be confirmed."""
    values = {"status": "declared", "status_by": "", "status_at": None, **changes, "revision": row["revision"] + 1}
    conn.execute(f"UPDATE bid_proof SET {', '.join(name + '=?' for name in values)} WHERE id=?", (*values.values(), row["id"]))
    return described(conn, find(conn, row["id"], row["team"]))


def content(payload):
    """Values to store. A field that this kind of proof does not use stays blank."""
    requirement = payload["requirement"]
    kept = {"title", *NEEDED[requirement]} | ({"no_expiry"} if requirement == "personnel" else set())
    values = {field: payload.get(field) if field in kept and payload.get(field) is not None else blank
              for field, blank in BLANK.items()}
    for field, value in values.items():
        if isinstance(value, date):
            values[field] = value.isoformat()
        elif field in ("title", "holder"):
            values[field] = value.strip()
    if values["no_expiry"]:
        values["valid_until"] = None
    if not values["title"]:
        raise Invalid("Ghi tên minh chứng.")
    if values["year"] is not None and values["year"] >= today().year:
        raise Invalid(f"Năm tài chính {values['year']} chưa kết thúc.")
    if values["accepted_on"] and values["accepted_on"] > today().isoformat():
        raise Invalid("Ngày nghiệm thu chưa tới.")
    return {"requirement": requirement, **values}


def listed(team=TEAM, retired=False):
    with catalog_db() as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='bid_proof'").fetchone():
            return []
        rows = conn.execute("""SELECT * FROM bid_proof WHERE team=? AND (status!='retired' OR ?)
            ORDER BY requirement, year DESC, accepted_on DESC, valid_until, id""", (team, retired)).fetchall()
        return [described(conn, row) for row in rows]


def save(payload, proof_id=None, revision=0, team=TEAM):
    """Add a proof or change one. Sending the same content twice neither adds nor changes anything."""
    values = content(payload)
    columns, marks = ", ".join(values), ", ".join("?" * len(values))
    with writing() as conn:
        if proof_id is None:
            same = conn.execute(f"SELECT * FROM bid_proof WHERE team=? AND status!='retired' AND ({columns}) IS ({marks})",
                                (team, *values.values())).fetchone()
            if same:
                return described(conn, same)
            require_free_year(conn, team, values["year"])
            added = conn.execute(f"""INSERT INTO bid_proof({columns}, team, status, status_by, revision)
                VALUES ({marks}, ?, 'declared', '', 1)""", (*values.values(), team))
            return described(conn, find(conn, added.lastrowid, team))
        current = find(conn, proof_id, team)
        require_active(current)
        if all(current[field] == value for field, value in values.items()):
            return described(conn, current)
        require_current(current, revision)
        require_free_year(conn, team, values["year"], proof_id)
        return update(conn, current, **values)


def require_editable(proof_id, revision, team=TEAM):
    """Refuse an unknown, retired or changed proof before its private file is written to disk."""
    with writing() as conn:
        current = find(conn, proof_id, team)
        require_active(current)
        require_current(current, revision)


def attach(proof_id, name, file_path, revision, team=TEAM):
    with writing() as conn:
        current = find(conn, proof_id, team)
        require_active(current)
        if (current["file_name"], current["file_path"]) == (name, file_path):
            return described(conn, current)
        require_current(current, revision)
        return update(conn, current, file_name=name, file_path=file_path)


def set_status(proof_id, status, by, revision, team=TEAM):
    """Confirm, stop using, or bring back a proof, and remember who did it."""
    if not by.strip():
        raise Invalid("Ghi tên người thực hiện.")
    with writing() as conn:
        current = find(conn, proof_id, team)
        if (current["status"], current["status_by"]) == (status, by.strip()):
            return described(conn, current)
        require_current(current, revision)
        if status == "confirmed":
            require_active(current)
            if missing(current):
                raise Invalid("Còn thiếu " + ", ".join(missing(current)) + ". Bổ sung trước khi xác nhận.")
        elif status == "declared":
            require_free_year(conn, team, current["year"], proof_id)
        return update(conn, current, status=status, status_by=by.strip(),
                      status_at=datetime.now(VIETNAM).isoformat(timespec="seconds"))


def saved_file(proof_id, team=TEAM):
    """Path and original name of the attached file, or None when it is not on this computer."""
    row = next((row for row in listed(team, retired=True) if row["id"] == proof_id), None)
    if row is None or not row["file_path"]:
        return None
    path = DATA / "proofs" / Path(row["file_path"]).name
    return (path, row["file_name"]) if path.is_file() else None


def report_years(closing, count):
    """Financial years that the bidding form asks for, for a year that ends on 31 December.

    Until the end of March the newest finished year is not due yet, so the form asks for the years before it.
    """
    last = closing.year - (2 if closing.month <= 3 else 1)
    return list(range(last - count + 1, last + 1))


def shown(day):
    return "/".join(reversed(day.split("-")))


def asked_years(need):
    years = ", ".join(map(str, need["years"]))
    return f"Gói này tính các năm {years}." if need["stated"] else f"Chưa đọc được số năm gói yêu cầu, tạm tính {years}."


def checked_for(requirement, need):
    """What a proof that counts was checked for, and what is still left to the person who confirms the condition."""
    if requirement == "contract":
        return CONTRACT_CHECKED[need["minimum"] is not None, need["since"] is not None]
    if requirement == "personnel":
        return "Còn hạn vào ngày đóng thầu. Cần xem có đúng vị trí không."
    return "Đúng năm gói yêu cầu." if need["stated"] else asked_years(need)


def refusal(proof, need, closing):
    """Why a proof does not count for one tender, or an empty text when it does."""
    if proof["missing"]:
        return "Còn thiếu " + ", ".join(proof["missing"]) + "."
    if proof["status"] != "confirmed":
        return "Chưa có người xác nhận."
    if closing is None:
        return "Gói chưa có ngày đóng thầu."
    closes = closing.isoformat()
    if proof["requirement"] == "revenue" and proof["year"] not in need["years"]:
        return asked_years(need)
    if proof["accepted_on"] and need.get("since") and proof["accepted_on"] < f"{need['since']}-01-01":
        return f"Nghiệm thu ngày {shown(proof['accepted_on'])}, trước mốc 01/01/{need['since']} của gói."
    if proof["accepted_on"] and proof["accepted_on"] > closes:
        return f"Nghiệm thu ngày {shown(proof['accepted_on'])}, sau ngày đóng thầu {shown(closes)}."
    if proof["valid_until"] and proof["valid_until"] < closes:
        return f"Hết hạn ngày {shown(proof['valid_until'])}, trước ngày đóng thầu {shown(closes)}."
    if need.get("minimum") and proof["value_vnd"] < need["minimum"]:
        return "Giá trị thấp hơn ngưỡng của gói."
    return ""


def matched(requirement, proofs, need, closing):
    """Every proof for one condition of one tender, each with the reason why it counts or not. Those that count come first."""
    refusals = [(proof, refusal(proof, need, closing)) for proof in proofs if proof["requirement"] == requirement]
    return sorted(({**proof, "usable": not refused, "reason": refused or checked_for(requirement, need)}
                   for proof, refused in refusals), key=lambda proof: not proof["usable"])


def used(checked):
    return [[proof["id"], proof["revision"]] for proof in checked if proof["usable"]]


def moved(conn, checked):
    """True when a proof behind an analysis was changed after that analysis."""
    expected = used(checked)
    if not expected:
        return False
    current = {row["id"]: row["revision"] for row in conn.execute("SELECT id, revision FROM bid_proof")}
    return any(current.get(proof_id) != revision for proof_id, revision in expected)


def verdict(requirement, checked, need, minimum, declared):
    """Compare what the team can prove with the threshold.

    A pass needs proof. A number that the team only typed can rule a tender out, but never passes it.
    """
    usable = [proof for proof in checked if proof["usable"]]
    if requirement == "personnel":
        gap = "" if usable else "Chưa có bằng cấp hoặc chứng chỉ dùng được vào ngày đóng thầu."
        return {"state": "missing_profile" if gap else "review", "gap": gap}
    proven, gap = None, ""
    if requirement == "revenue":
        revenue = {proof["year"]: proof["value_vnd"] for proof in usable}
        lacking = [str(year) for year in need["years"] if year not in revenue]
        if not need["years"]:
            gap = "Gói chưa có ngày đóng thầu nên chưa biết cần báo cáo của năm nào."
        elif lacking:
            gap = "Thiếu báo cáo tài chính năm " + ", ".join(lacking) + "." + ("" if need["stated"] else " " + asked_years(need))
        else:
            proven = sum(revenue.values()) // len(revenue)
    else:
        # Smaller contracts on file do not show that the team has no larger one, so they never rule a tender out.
        proven = max((proof["value_vnd"] for proof in usable), default=None)
        if proven is None:
            gap = "Chưa có hợp đồng đạt giá trị này" + (f", nghiệm thu từ năm {need['since']}." if need["since"] else ".")
    if proven is not None:
        return {"state": "value_met" if proven >= minimum else "below", "provided": proven, "provided_by": "proof", "gap": gap}
    if declared is None:
        return {"state": "missing_profile", "gap": gap}
    return {"state": "below" if declared < minimum else "declared", "gap": gap}
