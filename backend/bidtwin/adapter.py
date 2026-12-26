"""Read the demo2 batch linked to the R2 team. All monetary inputs are integer VND."""
import json
from datetime import date, timedelta

from .evaluation import evaluate

CLAUSES = ("NL01", "NL02", "KT01", "TC01")


def observation(key, clause, profile, row, assume):
    """Return observation, explanation and whether it relies on the scenario."""
    def unknown(reason, status="unresolved"):
        return {"status": status}, reason, False

    def known(value, reason, simulated=False):
        return {"status": "verified", "value": value}, reason, simulated

    if not clause:
        return unknown("Thiếu điều khoản hoặc ngưỡng hợp lệ", "missing")
    if key == "KT01":
        if clause.get("annex") != "BOQ" or not row["lines"]:
            return unknown("Thiếu phụ lục BOQ hoặc dòng yêu cầu", "missing")
        if assume:
            return known(True, "Giả định đáp ứng mọi dòng BOQ", True)
        return unknown("Chưa xác nhận quy cách từng dòng BOQ", "missing")
    if key == "TC01":
        if assume:
            return known(clause["amount"], "Giả định bảo lãnh đúng số ngày yêu cầu", True)
        return unknown("Thiếu số ngày hiệu lực bảo lãnh", "missing")
    if key not in ("NL01", "NL02"):
        return unknown("Chưa có quy tắc đối chiếu")
    ref = "DT01" if key == "NL01" else "HD01"
    doc = (profile.get("evidence") or {}).get(ref)
    if not isinstance(doc, dict) or clause.get("evidence") != ref:
        return unknown("Thiếu hoặc sai tham chiếu " + ref, "missing")
    if not profile["verified"]:
        return unknown("Hồ sơ đội chưa xác minh")
    if "expires" in doc:
        try:
            if date.fromisoformat(doc["expires"]) < date.fromisoformat(row["closes"]):
                return unknown(ref + " hết hạn trước ngày đóng")
        except (ValueError, TypeError):
            return unknown(ref + " chưa rõ hạn")
    if key == "NL01":
        if doc.get("year") != 2025 or "2025" not in str(clause.get("label")):
            return unknown("Chưa khớp kỳ doanh thu DT01")
        if doc.get("status") != "Đã đối chiếu":
            return unknown("DT01 chưa đối chiếu")
        if type(profile.get("revenue")) is not int or profile["revenue"] < 0:
            return unknown("Thiếu doanh thu hợp lệ", "missing")
        return known(profile["revenue"], "Doanh thu DT01 năm 2025")
    value = doc.get("value_vnd")
    if type(value) is not int or value < 0 or not doc.get("expires"):
        return unknown("Thiếu giá trị hoặc hạn HD01", "missing")
    if row["decision"] == "Bổ sung" or "Chờ xác minh HD01" in (row["reason"] or ""):
        return unknown("Rà soát bản này còn chờ HD01")
    if doc.get("status") == "Đã đối chiếu":
        return known(value, "HD01 đã đối chiếu")
    if assume and "status" not in doc:
        return known(value, "Giả định đã xác nhận HD01 theo giá trị khai báo", True)
    return unknown("HD01 chưa xác minh")


def conditions(row, profile, assume):
    try:
        clauses = json.loads(row["requirements"] or "[]")
    except ValueError:
        clauses = []
    if not isinstance(clauses, list):
        clauses = []
    grouped = {}
    for clause in clauses:
        if not isinstance(clause, dict) or not isinstance(clause.get("id"), str):
            clause = {"id": "?"}
        grouped.setdefault(clause["id"], []).append(clause)
    rules, facts = [], {}
    for key in dict.fromkeys((*CLAUSES, *grouped)):
        entries = grouped.get(key, [])
        clause = entries[0] if entries else {}
        unit = "ngày" if key == "TC01" else "VND"
        numeric = key in ("NL01", "NL02", "TC01")
        target = clause.get("amount")
        valid = not numeric or (type(target) is int and target >= 0 and clause.get("unit") == unit)
        fact, reason, simulated = observation(key, clause if valid else {}, profile, row, assume)
        if len(entries) > 1:
            fact, reason, simulated = {"status": "conflicting"}, "Trùng mã điều khoản", False
        field = "clause:" + key
        facts[field] = fact
        # An unsupported/missing threshold has no verified observation. A boolean
        # placeholder keeps the leaf unknown, never compares against an invented amount.
        rules.append(dict(field=field, op=">=" if numeric and valid else "==",
                          target=target if numeric and valid else True, clause=clause,
                          key=key, reason=reason, simulated=simulated))
    for key in ("sector", "province"):
        if row[key] and profile.get(key):
            facts[key] = dict(status="verified", value=int(row[key] == profile[key]))
    return dict(op="and", rules=rules), facts


def load(db, profile, assume=False):
    batch = dict(db.execute("SELECT * FROM demo2_batch WHERE id=?", (profile["batch"],)).fetchone())
    today = date.fromisoformat(batch["as_of"])
    counts = dict(db.execute("SELECT status,count(*) FROM demo2_tender WHERE batch=? GROUP BY status",
                             (batch["id"],)))
    rows = db.execute("""
        SELECT t.*,v.version,v.issued,v.requirements,r.decision,r.reason,
               (SELECT count(*) FROM demo2_line l WHERE l.code=t.code) AS lines
        FROM demo2_tender t
        LEFT JOIN demo2_revision v ON v.rowid=(
            SELECT rowid FROM demo2_revision WHERE code=t.code AND issued<=?
            ORDER BY issued DESC, CAST(version AS INTEGER) DESC, version DESC LIMIT 1)
        LEFT JOIN demo2_review r ON r.code=t.code AND r.version=v.version AND r.profile=?
        WHERE t.batch=? AND t.status='Đang mở' AND t.published<=? AND t.closes>?
        ORDER BY t.closes,t.code
    """, (batch["as_of"], profile["id"], batch["id"], batch["as_of"], batch["as_of"]))
    jobs, assessments, items = [], {}, {}
    for row in rows:
        key = f"{batch['id']}/{row['code']}/{row['version'] or '?'}"
        rule, facts = conditions(row, profile, assume)
        deadline = date.fromisoformat(row["closes"]) - timedelta(days=1)
        jobs.append(dict(id=key, value=row["budget"], capital=row["capital"], hours=row["hours"],
                         deadline=deadline.isoformat(), rule=rule))
        assessments[key] = facts
        items[key] = {k: row[k] for k in ("code", "title", "sector", "province", "version", "issued",
                                           "closes", "hours", "capital", "budget", "lines", "decision")}
        if assume:
            base, observed = conditions(row, profile, False)
            items[key]["original"] = evaluate(base, observed)["state"]
    last = max((date.fromisoformat(job["deadline"]) for job in jobs), default=today)
    dates = [(today + timedelta(days=i)).isoformat() for i in range((last - today).days + 1)]
    return dict(batch=batch, profile=profile, total=sum(counts.values()), opened=counts.get("Đang mở", 0),
                dates=dates, tenders=jobs, assessments=assessments, items=items)
