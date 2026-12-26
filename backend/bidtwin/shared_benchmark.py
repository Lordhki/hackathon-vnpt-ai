"""Run on a BIDSPHERE_DB copy, without changing the batch or the profile."""
import json
import os
from copy import deepcopy

from r2_core import current_profile, database
from .adapter import load
from .integration import Scenario, inputs, timed


def violations(args, result):
    """Check the selected set by consuming daily capacity in earliest-deadline order."""
    ids = result["ids"]
    selected = sorted((t for t in args["tenders"] if t["id"] in ids), key=lambda t: t["deadline"])
    company = args["company"]
    errors = int(len(ids) != len(selected))
    errors += int(sum(t["capital"] for t in selected) > company["capital"])
    remaining = dict(company["hours"])
    for job in selected:
        errors += int(result["details"][job["id"]]["hard"]["state"] != "pass")
        work = job["hours"]
        for day in sorted(remaining):
            if day > job["deadline"]:
                break
            hours = min(work, remaining[day])
            remaining[day] -= hours
            work -= hours
        errors += int(work > 0)
    return errors


def sample(data, scenario, small=False):
    args = inputs(data, scenario)
    results = [timed(args, "greedy")]
    details = results[0]["details"]
    if any("reward" in d for d in details.values()):
        results.append(timed(args, "milp"))
        if small:
            results.append(timed(args, "exhaustive"))
    ref = next((r for r in reversed(results) if r["status"] == "optimal"), None)
    rows = []
    for result in results:
        repeat = timed(args, result["algorithm"])
        count = violations(args, result)
        if count or (result["status"] == "optimal" and result["total"] != ref["total"]):
            raise AssertionError(result["ids"])
        rows.append(dict(method=result["algorithm"], status=result["status"], total=result["total"],
                         gap=(ref["total"] - result["total"]) / max(1, ref["total"]) if ref else None,
                         ms=result["ms"], selected=len(result["ids"]), ids=result["ids"],
                         hours=result["usage"]["hours"], capital=result["usage"]["capital"],
                         stable=result["ids"] == repeat["ids"], violations=count))
    return dict(total=data["total"], opened=data["opened"], candidates=len(details),
                eligible=sum("reward" in d for d in details.values()),
                explained=sum(bool(d["reason"]) for d in details.values()),
                full_score=sum(d["score"]["coverage"] == 1 for d in details.values()),
                verified_clauses=sum(c["state"] != "unknown" and not c["rule"]["simulated"]
                                     for d in details.values() for c in d["hard"]["children"]),
                scenario=scenario.model_dump(), results=rows)


def benchmark():
    if not os.getenv("BIDSPHERE_DB"):
        raise SystemExit("Set BIDSPHERE_DB to a working copy")
    with database() as db:
        profile = current_profile(db)
        strict = load(db, profile)
        data = load(db, profile, True)
        other = load(db, dict(profile, sector="CNTT và viễn thông", province="Đà Nẵng"), True)
    expired = deepcopy(profile)
    expired["evidence"]["HD01"]["expires"] = "2026-12-01"
    with database() as db:
        stale = load(db, expired, True)
    yield "default", sample(strict, Scenario(scope="all"))
    for name, options in [
        ("value", {}), ("score", {"objective": "score"}), ("count", {"objective": "count"}),
        ("location", {"objective": "score", "sector": 0, "province": 100}),
        ("capital", {"capital": 1000000000}), ("zero", {"capital": 0}),
        ("hours", {"hours": 150}), ("no_hours", {"hours": 0}),
        ("late", {"calendar": {data["dates"][-1]: 280}}),
    ]:
        yield name, sample(data, Scenario(scope="all", assume=True, **options))
    yield "other", sample(other, Scenario(scope="all", assume=True, objective="score"))
    yield "expired", sample(stale, Scenario(scope="all", assume=True))
    yield "profile_strict", sample(strict, Scenario())
    yield "profile", sample(data, Scenario(assume=True))
    yield "multi", sample(data, Scenario(scope="selected", sectors=["Y tế", "CNTT và viễn thông"], assume=True))
    for objective in ("value", "score", "count"):
        yield "medical_" + objective, sample(data, Scenario(assume=True, objective=objective), True)


if __name__ == "__main__":
    print(json.dumps(dict(benchmark()), indent=2, ensure_ascii=False))
