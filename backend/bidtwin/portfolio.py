"""Offline portfolio recommendations. Use one integer money unit per run (demo2 VND, prototype millions)."""
from datetime import date
from itertools import combinations
from time import monotonic

from .evaluation import evaluate, score, numeric


def amount(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"Expected integer >= {minimum}")
    return value


def day(value):
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError("Expected YYYY-MM-DD")
    return value


def greedy(ids, reward, constraints):
    chosen = []
    for i in sorted(ids, key=lambda i: (-reward[i], i)):
        if all(sum(cost[j] for j in chosen) + cost[i] <= cap for cost, cap in constraints):
            chosen.append(i)
    return sorted(chosen)


def exhaustive(ids, reward, constraints):
    if len(ids) > 16:
        raise ValueError("Exhaustive search limited to 16 eligible tenders")

    def rank(group):
        capital, hours = constraints[:2]
        return (-sum(reward[i] for i in group), sum(hours[0][i] for i in group),
                sum(capital[0][i] for i in group), group)

    return list(min((group for n in range(len(ids) + 1) for group in combinations(ids, n)
                     if all(sum(cost[i] for i in group) <= cap for cost, cap in constraints)),
                    key=rank))


def milp(ids, reward, constraints, seconds, break_ties=True):
    import pulp as lp

    end = monotonic() + seconds
    model = lp.LpProblem("portfolio", lp.LpMaximize)
    x = {i: lp.LpVariable(f"x{k}", cat="Binary") for k, i in enumerate(ids)}

    def linear(weights):
        return lp.lpSum(w * x[i] for i, w in weights.items() if w)

    for cost, cap in constraints:
        model += linear(cost) <= cap
    # Fix each proven optimum before breaking ties. Equal hours and positive
    # job sizes preclude strict subsets, so earlier IDs win at the first difference.
    phases = [reward, *({i: -v for i, v in cost.items()} for cost, _ in reversed(constraints[:2]))]
    for start in range(0, len(ids), 16):
        phases.append({i: 1 << (15 - j) for j, i in enumerate(ids[start:start + 16])})
    chosen = greedy(ids, reward, constraints)
    for weights in (phases if break_ties else [reward]):
        if not any(weights.values()):
            continue
        objective = linear(weights)
        model.setObjective(objective)
        remaining = end - monotonic()
        if remaining <= 0:
            return chosen, "approximate"
        solver = lp.PULP_CBC_CMD(msg=False, timeLimit=remaining, options=["randomSeed 1"])
        model.solve(solver)
        if model.sol_status != lp.LpSolutionOptimal or model.status != lp.LpStatusOptimal:
            if model.status in (lp.LpStatusInfeasible, lp.LpStatusUnbounded):
                raise RuntimeError("Unexpected infeasible/unbounded portfolio")
            return chosen, "approximate"
        chosen = [i for i in ids if x[i].value() > 0.5]
        model += objective == sum(weights.get(i, 0) for i in chosen)
    return chosen, "optimal"


def recommend(tenders, company, assessments, config, algorithm="milp", seconds=5):
    objective = config["objective"]
    threshold = config.get("min_coverage", 1)
    if (objective not in ("value", "score", "count") or not numeric(threshold)
            or not 0 <= threshold <= 1 or not numeric(seconds) or seconds <= 0):
        raise ValueError("Invalid optimization settings")
    periods = {day(k): amount(v) for k, v in company["hours"].items()}
    if not periods:
        raise ValueError("Supply a calendar, including explicit zero capacity if needed")
    capital = amount(company["capital"])
    details, jobs, reward = {}, {}, {}
    for t in tenders:
        i = t["id"]
        if not isinstance(i, str) or not i or i in details:
            raise ValueError("Expected unique string ID")
        facts = assessments.get(i, {})
        hard = evaluate(t["rule"], facts)
        rating = (score(config["criteria"], facts) if config["criteria"] or objective == "score"
                  else dict(criteria={}, coverage=0, points=None))
        detail = details[i] = dict(hard=hard, score=rating)
        required = ["hours", "capital", "deadline"] + (["value"] if objective == "value" else [])
        missing = [key for key in required if t.get(key) is None]
        if hard["state"] != "pass":
            detail["reason"] = "ineligible" if hard["state"] == "fail" else "review"
        elif missing:
            detail.update(reason="missing_input", missing=missing)
        elif objective == "score" and (rating["points"] is None or rating["coverage"] < threshold):
            detail["reason"] = "insufficient_coverage"
        else:
            day(t["deadline"])
            amount(t["hours"], 1)
            amount(t["capital"])
            jobs[i] = t
            reward[i] = (amount(t["value"]) if objective == "value" else
                         rating["points"] if objective == "score" else 1)
    ids = sorted(jobs)
    resources = {"capital": ({i: jobs[i]["capital"] for i in ids}, capital),
                 "hours": ({i: jobs[i]["hours"] for i in ids}, sum(periods.values()))}
    for d in sorted({t["deadline"] for t in jobs.values()}):
        resources[d] = ({i: jobs[i]["hours"] if jobs[i]["deadline"] <= d else 0 for i in ids},
                        sum(h for k, h in periods.items() if k <= d))
    args = ids, reward, list(resources.values())
    if algorithm == "greedy":
        chosen, status = greedy(*args), "heuristic"
    elif algorithm == "exhaustive":
        chosen, status = exhaustive(*args), "optimal"
    elif algorithm == "milp":
        chosen, status = milp(*args, seconds, config.get("break_ties", True))
    else:
        raise ValueError("Unknown algorithm")
    usage = {}
    for name, (cost, cap) in resources.items():
        used = sum(cost[i] for i in chosen)
        if used > cap:
            raise RuntimeError(f"Constraint violation: {name}")
        usage[name] = dict(used=used, limit=cap, slack=cap-used)
    for i in ids:
        details[i].update(reward=reward[i], hours=jobs[i]["hours"], capital=jobs[i]["capital"],
                          deadline=jobs[i]["deadline"])
        if i in chosen:
            details[i].update(reason="selected", basis="greedy_order" if status == "heuristic" else
                              "optimal_portfolio" if status == "optimal" else "feasible_incumbent")
        else:
            blocked = [k for k, (cost, _) in resources.items() if cost[i] > usage[k]["slack"]]
            details[i].update(reason="excluded", blocked_if_added=blocked,
                              basis="capacity" if blocked else "tie_break")
    return dict(ids=chosen, algorithm=algorithm, status=status, objective=objective,
                total=sum(reward[i] for i in chosen), usage=usage,
                binding=[k for k, v in usage.items() if not v["slack"]], details=details)
