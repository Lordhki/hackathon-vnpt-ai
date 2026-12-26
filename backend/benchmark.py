import csv
import itertools
import json
from pathlib import Path

from engine import TENDERS, choose, extract

DATA = Path(__file__).resolve().parents[1] / "data"
sources = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
answers = json.loads((DATA / "answers.json").read_text(encoding="utf-8"))
reading = []
for split, expected in answers.items():
    source = sources[split]
    actual = {field["key"]: field for field in extract(DATA / source["file"])}
    correct = [key for key, answer in expected.items() if key in actual and
               (actual[key]["value"], actual[key]["unit"]) == (answer["value"], answer["unit"])]
    reading.append(dict(
        source=source["name"], url=source["url"], page=next(iter(expected.values()))["page"],
        split=split, expected=len(expected), correct=len(correct),
        wrong=len(actual) - len(correct), missed=len(expected) - len(correct),
        pageCorrect=sum(actual[key]["page"] == expected[key]["page"] for key in correct),
        predictions=list(actual.values()), answers=expected,
    ))

public_catalog = json.loads((DATA / "public_tenders.json").read_text(encoding="utf-8"))
public_answers = json.loads((DATA / "public_tender_answers.json").read_text(encoding="utf-8"))
public_reading = []
for source in public_catalog:
    expected = public_answers[source["id"]]
    actual = {field["key"]: field for field in extract(DATA / source["file"])}
    correct = [key for key, answer in expected.items() if key in actual and
               (actual[key]["value"], actual[key]["unit"]) == (answer["value"], answer["unit"])]
    public_reading.append(dict(
        id=source["id"], source=source["name"], url=source["url"], page=source["page"],
        edition=source["edition"], expected=sum(answer["value"] is not None for answer in expected.values()),
        correct=len(correct), wrong=len(actual) - len(correct),
        missed=sum(answer["value"] is not None and key not in actual for key, answer in expected.items()),
        pageCorrect=sum(actual[key]["page"] == expected[key]["page"] for key in correct),
        blankExpected=sum(answer["value"] is None for answer in expected.values()),
        blankCorrect=sum(answer["value"] is None and key not in actual for key, answer in expected.items()),
        predictions=list(actual.values()), answers=expected,
    ))

# Independent reference: enumerate the binary choices as rows, then rank feasible rows.
rows = []
for switches in itertools.product((0, 1), repeat=4):
    ids = "".join(code for code, enabled in zip("ABCD", switches) if enabled)
    hours = sum(v * s for v, s in zip((100, 180, 80, 160), switches))
    capital = sum(v * s for v, s in zip((700, 1200, 400, 1000), switches))
    value = sum(v * s for v, s in zip((4200, 6800, 3100, 5600), switches))
    rows.append(dict(ids=ids, hours=hours, capital=capital, value=value))
with (DATA / "combinations.csv").open("w", newline="", encoding="utf-8") as stream:
    writer = csv.DictWriter(stream, fieldnames=["ids", "hours", "capital", "value"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)

cases = [
    ("DT-01", 340, 2500, "", "ACD", "BD"),
    ("DT-02", 260, 2000, "", "BC", "BC"),
    ("DT-03", 280, 2000, "", "AB", "AB"),
    ("DT-04", 280, 2000, "B", "AD", "AD"),
    ("DT-05", 0, 0, "", "", ""),
]
portfolio = []
for code, hours, capital, excluded, expected_optimal, expected_baseline in cases:
    result = choose([t for t in TENDERS if t["id"] != excluded], hours, capital)
    feasible = [row for row in rows if row["hours"] <= hours and row["capital"] <= capital
                and (not excluded or excluded not in row["ids"])]
    reference = min(feasible, key=lambda row: (-row["value"], row["hours"], row["capital"], row["ids"]))
    violations = sum(choice["hours"] > hours or choice["capital"] > capital or excluded in choice["ids"]
                     for choice in result.values())
    passed = ("".join(result["optimal"]["ids"]) == expected_optimal == reference["ids"] and
              "".join(result["baseline"]["ids"]) == expected_baseline and not violations)
    portfolio.append(dict(id=code, hours=hours, capital=capital, excluded=excluded,
                          violations=violations, passed=passed, **result))

report = dict(reading=reading, publicReading=public_reading, portfolio=portfolio)
(DATA / "benchmark.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("BidChain:", [(row["split"], row["correct"], row["expected"], row["pageCorrect"]) for row in reading])
print("Hồ sơ CNTT:", [(row["id"], row["correct"], row["expected"], row["blankCorrect"]) for row in public_reading])
print("BidTwin:", sum(row["passed"] for row in portfolio), "/", len(portfolio), "ca đạt")
if not all(row["passed"] for row in portfolio):
    raise SystemExit(1)
