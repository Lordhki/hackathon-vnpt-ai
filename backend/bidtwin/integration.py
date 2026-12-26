"""Shared run contract for the R2 endpoint and SQLite benchmark."""
from time import perf_counter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, model_validator

from .adapter import load
from .portfolio import recommend


class Scope(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    scope: Literal["profile", "selected", "all"] = "profile"
    sectors: list[str] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def selection(self):
        if (self.scope == "selected") != bool(self.sectors) or any(not s.strip() for s in self.sectors):
            raise ValueError("Chọn ít nhất một ngành khi lọc theo danh sách.")
        return self

    def includes(self, sector, focus):
        if self.scope == "all":
            return True
        if self.scope == "selected":
            return sector in self.sectors
        return bool(sector and focus and sector.strip().casefold() == focus.strip().casefold())


class Scenario(Scope):
    objective: Literal["value", "score", "count"] = "value"
    capital: int | None = Field(None, ge=0, le=10**15)
    hours: int | None = Field(None, ge=0, le=100000)
    calendar: dict[str, NonNegativeInt] | None = None
    sector: int = Field(60, ge=0, le=100)
    province: int = Field(40, ge=0, le=100)
    assume: bool = False

    @model_validator(mode="after")
    def weights(self):
        if not self.sector + self.province:
            raise ValueError("Tổng trọng số phải dương")
        return self


def inputs(data, scenario):
    profile, dates = data["profile"], data["dates"]
    hours = scenario.hours if scenario.hours is not None else profile["hours"]
    capital = scenario.capital if scenario.capital is not None else profile["capital"]
    calendar = scenario.calendar
    if calendar is None:
        q, r = divmod(hours, len(dates))
        calendar = {d: q + int(i < r) for i, d in enumerate(dates)}
    elif not calendar or set(calendar).difference(dates) or sum(calendar.values()) > hours:
        raise ValueError("Lịch phải thuộc kỳ chuẩn bị và tổng giờ không vượt giới hạn.")
    criteria = {key: dict(min=0, max=1, direction="benefit", weight=getattr(scenario, key))
                for key in ("sector", "province")}
    jobs = [t for t in data["tenders"]
            if scenario.includes(data["items"][t["id"]]["sector"], profile["sector"])]
    return dict(tenders=jobs, assessments=data["assessments"],
                company=dict(capital=capital, hours=calendar),
                # Avoid re-solving with an exact 12-digit VND objective equality.
                config=dict(objective=scenario.objective, criteria=criteria,
                            break_ties=scenario.objective != "value"))


def timed(args, algorithm, seconds=5):
    start = perf_counter()
    result = recommend(**args, algorithm=algorithm, seconds=seconds)
    result["ms"] = round(1000 * (perf_counter() - start), 2)
    return result


def compare(args, seconds=5):
    greedy = timed(args, "greedy")
    if not any("reward" in d for d in greedy["details"].values()):
        return greedy, None, "empty"
    try:
        import pulp
    except ImportError:
        return greedy, None, "unavailable"
    try:
        result = timed(args, "milp", seconds)
    except (pulp.PulpSolverError, OSError, RuntimeError):
        return greedy, None, "solver_error"
    if result["status"] != "optimal":
        return greedy, result, "incomplete"
    return greedy, result, "optimal"


def run(db, profile, scenario):
    data = load(db, profile, scenario.assume)
    args = inputs(data, scenario)
    greedy, milp, status = compare(args)
    best = milp if status == "optimal" else greedy
    details = best["details"]
    for result in (greedy, milp):
        if result:
            result["value"] = sum(data["items"][key]["budget"] for key in result["ids"])
            result.pop("details")
    sectors = sorted({item["sector"] for item in data["items"].values() if item["sector"]})
    items = {key: data["items"][key] for key in details}
    for key, item in items.items():
        item.update(details[key])
        item.setdefault("original", item["hard"]["state"])
    return dict(batch=data["batch"], profile=profile, total=data["total"], opened=data["opened"],
                candidates=len(details), eligible=sum("reward" in d for d in details.values()),
                items=items, sectors=sectors, calendar=args["company"]["hours"], dates=data["dates"],
                scenario=scenario.model_dump(), status=status, greedy=greedy, milp=milp)
