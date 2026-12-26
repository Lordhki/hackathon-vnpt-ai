"""BidTwin over the saved TV1 catalog. No demo2 records, assumed evidence or inferred resources."""
import re
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt

import bid_proof
import bid_workspace as workspace
from procurement import notice_detail
from read_documents import saved_notices
from .evaluation import evaluate
from .integration import Scope, compare


class Estimate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    hours: int = Field(gt=0, le=100000)
    capital: int = Field(ge=0, le=10**15)


class WorkspaceScenario(Scope):
    objective: Literal["value", "count"] = "value"
    capital: int | None = Field(None, ge=0, le=10**15)
    calendar: dict[str, NonNegativeInt] = Field(default_factory=dict, max_length=366)
    estimates: dict[str, Estimate] = Field(default_factory=dict)


def budget(notice):
    if notice.get("price_unit") != "VND":
        return None
    try:
        value = Decimal(str(notice["price"]))
        if value.is_finite() and 0 < value <= 10**15 and value == value.to_integral_value():
            return int(value)
    except InvalidOperation:
        pass
    return None


def check(row):
    """Separate numerical evidence from the specialist's version-bound confirmation."""
    key, need = row["key"], row["need"] or {}
    if row.get("conflict"):
        return "unknown", "Điều khoản nhân sự mâu thuẫn."
    if not row["sources"]:
        return "unknown", "Chưa đọc được điều khoản."
    if any(re.search(r"E[-‐‑– ]?TBMT", s["quote"], re.I) for s in row["sources"]):
        return "unknown", "Còn dẫn chiếu E-TBMT, cần rà bản gốc."
    if key == "security" and not any(re.search(r"\d", s["quote"]) for s in row["sources"]):
        return "unknown", "Chưa đọc được thông số bảo đảm dự thầu."
    if row["state"] == "not_required":
        if row["confirmation"]:
            return "not_required", "Người rà đã xác nhận điều khoản không áp dụng."
        return "unknown", "Biểu mẫu ghi không yêu cầu, cần người rà xác nhận."
    if key in bid_proof.NEEDED:
        if key == "revenue" and not need.get("stated"):
            return "unknown", "Chưa xác định được số năm tài chính."
        if key == "contract" and need.get("since") is None:
            return "unknown", "Chưa rõ mốc nghiệm thu hợp đồng."
        usable = [p for p in row["proofs"] if p["usable"]]
        if not usable:
            return "unknown", row["gap"] or "Thiếu minh chứng được xác nhận và còn hiệu lực."
        if any(not (bid_proof.DATA / "proofs" / Path(p["file_path"]).name).is_file() for p in usable):
            return "unknown", "Thiếu tệp minh chứng trên máy."
        if key == "revenue" and len({p["year"] for p in usable}) != len(usable):
            return "unknown", "Trùng báo cáo cùng năm."
        if key != "personnel":
            if row["minimum"] is None or row["provided_by"] != "proof":
                return "unknown", row["gap"] or "Thiếu ngưỡng thống nhất hoặc chỉ có số tự khai."
            if row["state"] == "below":
                return "fail", "Báo cáo đã xác nhận cho thấy doanh thu dưới ngưỡng."
            if row["state"] != "value_met":
                return "unknown", "Chưa kiểm chứng đủ giá trị."
    if not row["confirmation"]:
        return "unknown", "Chờ chuyên viên xác nhận đáp ứng trên đúng bản."
    return "pass", "Đã đối chiếu và xác nhận trên bản này."


def assess(notice, team):
    analysis = workspace.assess(notice, team)
    checks, rules, facts = [], [], {}
    for row in analysis["requirements"]:
        state, reason = check(row)
        key = row["key"]
        proofs = [{k: p[k] for k in ("id", "revision", "title", "year", "accepted_on", "valid_until",
                                     "value_vnd", "usable", "reason", "link")} for p in row["proofs"]]
        checks.append(dict(key=key, label=row["label"], state=state, reason=reason, proofs=proofs,
                           need=row["need"], minimum=row["minimum"], provided=row["provided"],
                           provided_by=row["provided_by"], sources=row["sources"], confirmation=row["confirmation"]))
        if state == "not_required":
            continue
        rules.append(dict(field=key, op="==", target=True))
        if state in ("pass", "fail"):
            facts[key] = dict(status="verified", value=state == "pass")
    rule = dict(op="and", rules=rules)
    state = evaluate(rule, facts)["state"]
    closing = workspace.closing_day(notice)
    review = analysis["review"] or {}
    block = None
    if analysis["eligibility"] != "open" or not closing:
        block = "Chưa xác định được hạn đóng chính xác hoặc đã đóng."
    elif notice["version"] == "unknown" or analysis["newer_saved"] or analysis["stale"]:
        block = "Thiếu phiên bản hoặc căn cứ đã đổi, cần rà lại."
    elif review.get("decision") in ("no_go", "review"):
        block = "Giữ quyết định không tham gia hoặc cần bổ sung của đội."
    elif analysis["notes"]:
        block = "Có tài liệu thiếu hoặc mâu thuẫn, cần rà lại."
    elif state == "pass" and not analysis["go_available"]:
        block = "Chưa đủ xác nhận của đội."
    revision = workspace.fingerprint_for([analysis["fingerprint"], team["revision"], review.get("revision"),
                                          notice["price"], notice["price_unit"], notice["sector"]])
    identity = "/".join((notice["source"], notice["code"], notice["version"], revision))
    item = dict(source=notice["source"], code=notice["code"], version=notice["version"], title=notice["name"],
                closes=notice["closes_at"], sector=notice["sector"], budget=budget(notice), state=state,
                checks=checks, notes=analysis["notes"], block=block, reason=block or
                ("Không đạt điều kiện bắt buộc." if state == "fail" else "Cần rà soát minh chứng."))
    return identity, item, rule, facts, closing


def run_workspace(scenario):
    today = bid_proof.today()
    for day in scenario.calendar:
        parsed = date.fromisoformat(day)
        if day != parsed.isoformat() or parsed < today:
            raise ValueError("Lịch cần ngày YYYY-MM-DD từ hôm nay.")
    if sum(scenario.calendar.values()) > 100000:
        raise ValueError("Tổng lịch vượt 100.000 giờ.")
    team = workspace.profile()
    notices = list(saved_notices())
    sectors, items, jobs, facts = set(), {}, [], {}
    opened = 0
    for saved in notices:
        if saved["has_award"]:
            continue
        notice = notice_detail(saved["code"], saved["version"], saved_only=True)
        status = workspace.opening_status(notice) if notice else "closed"
        if status == "closed":
            continue
        opened += int(status == "open")
        if notice["sector"]:
            sectors.add(notice["sector"])
        if not scenario.includes(notice["sector"], team["focus"]):
            continue
        key, item, rule, evidence, closing = assess(notice, team)
        items[key] = item
        if item["block"] or item["state"] != "pass":
            continue
        estimate = scenario.estimates.get(key)
        if closing <= today:
            item["reason"] = "Không còn ngày chuẩn bị trước hạn."
        elif item["budget"] is None and scenario.objective == "value":
            item["reason"] = "Thiếu giá trị VND hợp lệ."
        elif not estimate or scenario.capital is None or not scenario.calendar:
            item["reason"] = "Thiếu dự toán giờ, vốn hoặc lịch đội."
        else:
            facts[key] = evidence
            jobs.append(dict(id=key, rule=rule, deadline=(closing - timedelta(days=1)).isoformat(),
                             value=item["budget"], **estimate.model_dump()))
    stale = bool(scenario.estimates.keys() - items.keys())
    result = dict(total=len(notices), opened=opened, items=items, sectors=sorted(sectors),
                  profile={k: team[k] for k in ("revision", "name", "focus")}, today=today.isoformat(),
                  eligible=len(jobs), status="empty", plan=None, stale=stale)
    if not jobs:
        return result
    args = dict(tenders=jobs, assessments=facts, company=dict(hours=scenario.calendar, capital=scenario.capital),
                config=dict(objective=scenario.objective, break_ties=scenario.objective != "value",
                            criteria={}))
    greedy, milp, status = compare(args)
    plan = milp if status == "optimal" else greedy
    for key, detail in plan.pop("details").items():
        items[key]["reason"] = "Đề xuất tham gia" if detail["reason"] == "selected" else "Ngoài tổ hợp đề xuất"
        items[key]["blocked"] = detail.get("blocked_if_added", [])
    return dict(result, status=status, plan=plan)
