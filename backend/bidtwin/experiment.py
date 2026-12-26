"""Run from backend with python -m bidtwin.experiment."""
import json
from itertools import product
from pathlib import Path
from time import perf_counter

from engine import TENDERS, choose
from .portfolio import recommend
from .synthetic import fixture, scenarios, RULE, CRITERIA, verified


def regression():
    cases = json.loads((Path(__file__).resolve().parents[2] / "data/benchmark.json").read_text(encoding="utf-8"))
    for case in cases["portfolio"]:
        jobs = [t for t in TENDERS if t["id"] != case["excluded"]]
        old = choose(jobs, case["hours"], case["capital"])
        data = dict(tenders=[dict(t, rule=RULE) for t in TENDERS],
                    company=dict(hours={"2026-12-28": case["hours"]}, capital=case["capital"]),
                    assessments={t["id"]: dict(clearance=verified(t in jobs)) for t in TENDERS},
                    config=dict(criteria=CRITERIA, objective="value"))
        for method, key in [("greedy", "baseline"), ("exhaustive", "optimal"), ("milp", "optimal")]:
            result = recommend(**data, algorithm=method)
            observed = dict(ids=result["ids"], value=result["total"],
                            hours=result["usage"]["hours"]["used"],
                            capital=result["usage"]["capital"]["used"])
            if observed != old[key] or old[key] != case[key] or violations(data, result["ids"]):
                raise AssertionError((case["id"], method, observed))
        yield case["id"], old


def violations(data, ids):
    """Independent audit for these fixtures only. Allocate actual slots earliest first."""
    jobs = {t["id"]: t for t in data["tenders"]}
    team = data["company"]
    errors = []
    if len(set(ids)) != len(ids) or not set(ids) <= jobs.keys():
        return ["ids"]
    if sum(jobs[i]["capital"] for i in ids) > team["capital"]:
        errors.append("capital")
    slots = [d for d, n in sorted(team["hours"].items()) for _ in range(n)]
    for i in sorted(ids, key=lambda i: jobs[i]["deadline"]):
        if data["assessments"][i]["clearance"] != verified(True):
            errors.append("clearance")
        h = jobs[i]["hours"]
        if len(slots) < h or slots[h-1] > jobs[i]["deadline"]:
            errors.append(i)
        del slots[:h]
    return errors


def reference(data):
    jobs = data["tenders"]
    if len(jobs) > 10:
        raise ValueError("Small value fixtures only")
    best = (0, 0, 0, [])
    for bits in product([0, 1], repeat=len(jobs)):
        group = [t for t, bit in zip(jobs, bits) if bit]
        ids = sorted(t["id"] for t in group)
        if not violations(data, ids):
            best = min(best, (-sum(t["value"] for t in group), sum(t["hours"] for t in group),
                              sum(t["capital"] for t in group), ids))
    return best[-1]


def benchmark(n, aggregate=False):
    data = fixture(n)
    timed_data = fixture(n)
    if aggregate:
        data["company"]["hours"] = {"2027-01-04": 10*n}
    rows = []
    methods = ["greedy", "milp"]
    if n <= 10:
        methods.append("exhaustive")
        if aggregate:
            start = perf_counter()
            old = choose(data["tenders"], 10*n, 35*n)
            ms = (perf_counter()-start)*1000
            for key, output in old.items():
                rows.append(dict(method="engine."+key, ids=output["ids"], ms=round(ms, 3),
                                 status="optimal" if key == "optimal" else "heuristic"))
    for method in methods:
        start = perf_counter()
        result = recommend(**data, algorithm=method)
        ms = (perf_counter()-start)*1000
        rows.append(dict(method=method, ids=result["ids"], ms=round(ms, 3), status=result["status"],
                         explained=sum(bool(d["reason"]) for d in result["details"].values())))
    ref = reference(data) if n <= 10 else next((r["ids"] for r in rows if r["status"] == "optimal"), None)
    for row in rows:
        if row["status"] == "optimal" and row["ids"] != ref:
            raise AssertionError(row)
        if aggregate:
            row["late_under_daily_limits"] = violations(timed_data, row["ids"])
        row["violations"] = violations(data, row["ids"])
        if row["violations"]:
            raise AssertionError(row)
        for key in ("value", "capital", "hours"):
            row[key] = sum(t[key] for t in data["tenders"] if t["id"] in row["ids"])
    optimum = None if ref is None else sum(t["value"] for t in data["tenders"] if t["id"] in ref)
    for row in rows:
        row["gap"] = None if optimum is None else (optimum-row["value"])/max(1, optimum)
    return rows


def sensitivity():
    out = {}
    for name, data in scenarios():
        result = recommend(**data)
        base = out.get("base", result)
        a, b = set(base["ids"]), set(result["ids"])
        result.update(added=sorted(b-a), removed=sorted(a-b), delta=result["total"]-base["total"],
                      jaccard=len(a & b)/len(a | b) if a | b else 1)
        if name == "weights":
            rescored = sum(result["details"][i]["reward"] for i in a)
            result.update(base_rescored=rescored, gain_at_new_weights=result["total"]-rescored)
        out[name] = result
    return out


if __name__ == "__main__":
    print(json.dumps(dict(regression=dict(regression()),
                          aggregate={n: benchmark(n, True) for n in (4, 10)},
                          timed={n: benchmark(n) for n in (4, 10, 20, 50, 100)},
                          sensitivity=sensitivity()), indent=2))
