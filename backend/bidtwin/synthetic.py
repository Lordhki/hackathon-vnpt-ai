"""Deterministic synthetic fixtures, no private data."""
from random import Random

RULE = {"field": "clearance", "op": "==", "target": True}
CRITERIA = {
    "fit": dict(min=0, max=10, direction="benefit", weight=3),
    "risk": dict(min=0, max=10, direction="cost", weight=1),
}


def verified(value):
    return dict(status="verified", value=value)


def fixture(n):
    rng = Random(206 + n)
    days = [f"2027-01-{k:02}" for k in range(4, 9)]
    company = dict(capital=35*n, hours={d: 2*n for d in days})
    tenders, assessments = [], {}
    for j in range(n):
        i = f"T{j:03}"
        tenders.append(dict(id=i, deadline=rng.choice(days), hours=rng.randint(8, 32),
                            capital=rng.randint(20, 120), value=rng.randint(100, 999), rule=RULE))
        assessments[i] = dict(clearance=verified(True), fit=verified(rng.randint(1, 10)),
                              risk=verified(rng.randint(0, 9)))
    return dict(tenders=tenders, company=company, assessments=assessments,
                config=dict(criteria=CRITERIA, objective="value"))


def scenarios():
    data = fixture(4)
    early, late = "2027-01-04", "2027-01-05"
    data["company"] = dict(hours={early: 8, late: 8}, capital=100)
    data["config"]["objective"] = "score"
    for t, (fit, risk) in zip(data["tenders"], [(10, 7), (9, 8), (6, 2), (4, 0)]):
        t.update(deadline=early if fit > 6 else late, hours=8, capital=50)
        data["assessments"][t["id"]].update(fit=verified(fit), risk=verified(risk))
    yield "base", data
    yield "capital", dict(data, company=dict(data["company"], capital=75))
    yield "hours", dict(data, company=dict(data["company"], hours={early: 7, late: 8}))
    cautious = {k: dict(v, weight=4-v["weight"]) for k, v in CRITERIA.items()}
    yield "weights", dict(data, config=dict(data["config"], criteria=cautious))
    yield "eligibility", dict(data, assessments={
        **data["assessments"], "T000": dict(data["assessments"]["T000"], clearance=verified(False))})
    yield "deadline", dict(data, tenders=[dict(t, deadline=late) if t["id"] == "T001" else t
                                          for t in data["tenders"]])
    incomplete = {}
    for i, status in zip(data["assessments"], ("missing", "unresolved", "conflicting", "verified")):
        incomplete[i] = dict(data["assessments"][i], clearance={"status": status, "value": True})
    del incomplete["T003"]["risk"]
    yield "incomplete", dict(data, assessments=incomplete)
