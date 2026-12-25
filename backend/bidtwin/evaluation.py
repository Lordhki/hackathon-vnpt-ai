"""Pure evaluations on supplied observations. No evidence extraction or review writes."""
import operator
from math import isfinite

OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
       "==": operator.eq, "in": lambda x, choices: x in choices}
UNKNOWN = {"missing", "unresolved", "conflicting"}


def numeric(x):
    return type(x) in (int, float) and isfinite(x)


def observation(facts, field):
    item = facts.get(field) or {}
    status = item.get("status", "missing")
    if status in UNKNOWN:
        return status, None
    if status != "verified":
        raise ValueError(f"Invalid evidence status for {field}")
    value = item.get("value")
    if value is None or (isinstance(value, str) and not value.strip()):
        return "missing", None
    return status, value


def evaluate(rule, facts):
    op = rule["op"]
    if op in ("and", "or"):
        children = [evaluate(child, facts) for child in rule["rules"]]
        if not children:
            raise ValueError("Empty condition")
        states = {child["state"] for child in children}
        decisive, default = ("fail", "pass") if op == "and" else ("pass", "fail")
        state = decisive if decisive in states else "unknown" if "unknown" in states else default
        return dict(op=op, state=state, children=children)

    field, target = rule["field"], rule["target"]
    if op not in OPS or target is None:
        raise ValueError("Invalid comparison")
    status, value = observation(facts, field)
    result = dict(rule=rule, status=status, state="unknown", observed=value)
    if status != "verified":
        return result
    if op in ("==", "in"):
        options = target if op == "in" else [target]
        if not isinstance(options, list) or not options:
            raise ValueError("Expected nonempty choices")
        if not all(type(x) == type(value) or numeric(x) and numeric(value) for x in options):
            raise ValueError("Incompatible comparison types")
    elif not numeric(value) or not numeric(target):
        raise ValueError("Expected finite numeric operands")
    result["state"] = "pass" if OPS[op](value, target) else "fail"
    return result


def workspace_fact(assessment):
    """Consume bid_workspace.assess output without turning a suggestion into a decision."""
    if assessment.get("newer_saved") or assessment.get("stale"):
        return {"status": "unresolved"}
    if assessment["suggestion"] == "no_go":
        return {"status": "verified", "value": False}
    if assessment["go_available"]:
        return {"status": "verified", "value": True}
    missing = any(r["state"] in ("missing_source", "missing_profile")
                  for r in assessment["requirements"])
    return {"status": "missing" if missing else "unresolved"}


def score(criteria, facts):
    rows = {}
    for key, spec in criteria.items():
        low, high, weight = spec["min"], spec["max"], spec["weight"]
        if (not all(map(numeric, (low, high, weight))) or high <= low or weight < 0
                or spec["direction"] not in ("cost", "benefit")):
            raise ValueError(f"Invalid criterion {key}")
        status, value = observation(facts, key)
        normalized = None
        if status == "verified":
            if not numeric(value) or not low <= value <= high:
                raise ValueError(f"Out of range: {key}")
            normalized = (value - low) / (high - low)
            if spec["direction"] == "cost":
                normalized = 1 - normalized
        rows[key] = dict(status=status, value=value, normalized=normalized, weight=weight,
                         contribution=None)
    total = sum(row["weight"] for row in rows.values())
    if not total:
        raise ValueError("Positive weight required")
    known = sum(row["weight"] for row in rows.values() if row["normalized"] is not None)
    points = None
    if known:
        for row in rows.values():
            if row["normalized"] is not None:
                row["contribution"] = row["normalized"] * row["weight"] / known
        points = round(10000 * sum(row["contribution"] or 0 for row in rows.values()))
    return dict(criteria=rows, coverage=known / total, points=points)
