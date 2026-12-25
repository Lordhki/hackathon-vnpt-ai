from importlib.util import find_spec
from unittest import TestCase, skipUnless

from .evaluation import evaluate, score, workspace_fact
from .experiment import reference, regression, sensitivity, violations
from .portfolio import recommend
from .synthetic import CRITERIA, fixture, scenarios, verified

solver = skipUnless(find_spec("pulp"), "Install bidtwin/requirements.txt for MILP")


class EvaluationTests(TestCase):
    def test_three_states(self):
        a = dict(field="x", op=">=", target=0)
        b = dict(field="y", op="in", target=["a", "b"])
        rule = dict(op="or", rules=[a, b])
        for status in ("missing", "unresolved", "conflicting"):
            facts = dict(x=dict(status=status, value=0), y=verified("c"))
            result = evaluate(rule, facts)
            self.assertEqual(result["state"], "unknown")
            self.assertEqual(result["children"][0]["status"], status)
            self.assertEqual(evaluate(dict(rule, op="and"), facts)["state"], "fail")
        self.assertEqual(evaluate(rule, dict(x=verified(0)))["state"], "pass")
        self.assertEqual(evaluate(rule, dict(y=verified("a")))["state"], "pass")
        self.assertEqual(evaluate(dict(op="and", rules=[rule, b]), {})["state"], "unknown")
        with self.assertRaises(ValueError):
            evaluate(a, dict(x=verified(False)))

    def test_workspace_adapter(self):
        snapshot = dict(go_available=False, suggestion="review", requirements=[dict(state="missing_source")])
        self.assertEqual(workspace_fact(snapshot)["status"], "missing")
        self.assertEqual(workspace_fact(dict(snapshot, suggestion="no_go")), verified(False))
        self.assertEqual(workspace_fact(dict(snapshot, go_available=True, stale=True))["status"], "unresolved")
        self.assertEqual(workspace_fact(dict(snapshot, go_available=True, requirements=[])), verified(True))

    def test_weighted_scores(self):
        full = score(CRITERIA, dict(fit=verified(10), risk=verified(8)))
        self.assertEqual(full["points"], 8000)
        self.assertAlmostEqual(full["criteria"]["risk"]["contribution"], .05)
        partial = score(CRITERIA, dict(fit=verified(5)))
        self.assertEqual((partial["coverage"], partial["points"]), (.75, 5000))
        self.assertIsNone(partial["criteria"]["risk"]["contribution"])
        self.assertIsNone(score(CRITERIA, {})["points"])
        with self.assertRaises(ValueError):
            score(dict(fit=dict(CRITERIA["fit"], weight=-1)), {})

    def test_pending_and_missing(self):
        data = dict(scenarios())["incomplete"]
        result = recommend(**data, algorithm="greedy")
        self.assertEqual(result["ids"], [])
        self.assertEqual([d["reason"] for d in result["details"].values()],
                         ["review"]*3 + ["insufficient_coverage"])
        data["config"]["min_coverage"] = .75
        self.assertEqual(recommend(**data, algorithm="greedy")["ids"], ["T003"])
        data["tenders"][-1]["hours"] = None
        detail = recommend(**data, algorithm="greedy")["details"]["T003"]
        self.assertEqual(detail["missing"], ["hours"])

    def test_deadline_overlap(self):
        data = dict(scenarios())["base"]
        data["tenders"] = data["tenders"][:2]
        result = recommend(**data, algorithm="exhaustive")
        self.assertEqual(result["ids"], ["T000"])
        self.assertEqual(result["details"]["T001"]["blocked_if_added"], ["2027-01-04"])
        self.assertEqual(result["usage"]["hours"]["slack"], 8)
        data["company"]["hours"] = {"2027-01-04": 16}
        self.assertEqual(recommend(**data, algorithm="exhaustive")["ids"], ["T000", "T001"])

    def test_size_and_negative_inputs(self):
        with self.assertRaises(ValueError):
            recommend(**fixture(20), algorithm="exhaustive")
        data = fixture(4)
        data["company"]["capital"] = -1
        with self.assertRaises(ValueError):
            recommend(**data, algorithm="greedy")

    @solver
    def test_regression(self):
        self.assertEqual(len(dict(regression())), 5)

    @solver
    def test_independent_and_objectives(self):
        for n in (4, 10):
            data = fixture(n)
            self.assertEqual(recommend(**data)["ids"], reference(data))
            for objective in ("value", "count", "score"):
                data["config"]["objective"] = objective
                result = recommend(**data)
                self.assertEqual(result["status"], "optimal")
                self.assertEqual(result["ids"], recommend(**data, algorithm="exhaustive")["ids"])
                self.assertFalse(violations(data, result["ids"]))

    @solver
    def test_zero_ties_and_timeout(self):
        data = dict(scenarios())["base"]
        data["tenders"].reverse()
        data["config"]["objective"] = "count"
        self.assertEqual(recommend(**data)["ids"], ["T000", "T002"])
        self.assertEqual(recommend(**data, seconds=1e-12)["status"], "approximate")
        data["config"]["objective"] = "value"
        for t in data["tenders"]:
            t["value"] = t["capital"] = 0
        self.assertEqual(recommend(**data)["ids"], [])
        data["assessments"] = {}
        self.assertEqual(recommend(**data)["ids"], [])

    @solver
    def test_sensitivity(self):
        result = sensitivity()
        self.assertEqual(result["weights"]["jaccard"], 1/3)
        self.assertGreater(result["weights"]["gain_at_new_weights"], 0)
        self.assertEqual(result["eligibility"]["details"]["T000"]["reason"], "ineligible")
        self.assertEqual(result["deadline"]["delta"], 750)
        for name in ("capital", "hours"):
            self.assertLess(result[name]["delta"], 0)

    @solver
    def test_repeatable_large_solution(self):
        data = fixture(100)
        first = recommend(**data)
        data["tenders"].reverse()
        repeat = recommend(**data)
        self.assertEqual(first["ids"], repeat["ids"])
        self.assertFalse(violations(data, first["ids"]))
        self.assertTrue(all(row["reason"] for row in first["details"].values()))
