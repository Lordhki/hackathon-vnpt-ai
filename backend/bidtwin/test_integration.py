from importlib.util import find_spec
import os
import sqlite3
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from demo_seed.__main__ import apply
from main import app
from r2_core import current_profile, database
from .adapter import load
from .integration import Scenario, compare, inputs, run
from .shared_benchmark import sample, violations

ENDPOINT = "/api/r2/portfolio/bidtwin"
FIRST = "bidsphere-demo-r2-v1/DEMO2-0001/01"


class SharedPortfolio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.template = Path(temp.name) / "seed.sqlite3"
        with sqlite3.connect(cls.template) as db:
            db.execute("PRAGMA foreign_keys=ON")
            apply(db, 500)

    def setUp(self):
        path = self.template.with_name("test.sqlite3")
        path.write_bytes(self.template.read_bytes())
        self.enterContext(patch.dict(os.environ, BIDSPHERE_DB=str(path)))
        self.client = self.enterContext(TestClient(app))

    def post(self, **changes):
        response = self.client.post(ENDPOINT, json={"scope": "all", **changes})
        self.assertEqual(response.status_code, 200, response.text[:200])
        return response.json()

    def test_strict_version_vnd_and_no_write(self):
        result = self.post()
        self.assertEqual([result[k] for k in ("total", "opened", "candidates", "eligible")], [500, 42, 42, 0])
        self.assertIsNone(result["milp"])
        item = result["items"][FIRST]
        self.assertEqual(item["budget"], 3641414232)
        self.assertEqual(item["decision"], "Theo")
        self.assertEqual(item["reason"], "review")
        self.assertEqual(item["score"]["points"], 10000)
        checks = item["hard"]["children"]
        self.assertEqual(checks[0]["rule"]["target"], 500000000)
        self.assertEqual([c["state"] for c in checks], ["pass", "unknown", "unknown", "unknown"])
        with database() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM demo2_review").fetchone()[0], 264)
            self.assertFalse(db.execute("SELECT * FROM r2_settings").fetchall())

    def test_as_of_and_missing_revision(self):
        with database() as db:
            db.execute("UPDATE demo2_tender SET closes='2026-12-26' WHERE code='DEMO2-0002'")
            db.execute("UPDATE demo2_revision SET issued='2026-12-27' WHERE version='01'")
        result = self.post(assume=True)
        self.assertEqual(result["candidates"], 41)
        self.assertNotIn(FIRST, result["items"])
        self.assertEqual(result["items"][FIRST[:-1] + "0"]["hard"]["children"][0]["rule"]["target"], 600000000)
        self.assertEqual(result["items"][FIRST.replace("0001/01", "0003/?")]["reason"], "review")

    def test_override_hard_failure_beats_soft_score(self):
        body = dict(sector="CNTT và viễn thông", province="Đà Nẵng", revenue=1,
                    capital=1, hours=3, revision=0, verified=True)
        self.assertEqual(self.client.put("/api/r2/profile", json=body).status_code, 200)
        result = self.post(assume=True, objective="score")
        self.assertEqual(result["profile"]["revision"], 1)
        self.assertEqual(result["greedy"]["usage"]["hours"]["limit"], 3)
        self.assertEqual(result["greedy"]["usage"]["capital"]["limit"], 1)
        self.assertEqual(result["eligible"], 0)
        second = result["items"][FIRST.replace("0001", "0002")]
        self.assertEqual((second["score"]["points"], second["reason"]), (10000, "ineligible"))

    def test_untrusted_or_expired_document_cannot_be_assumed(self):
        with database() as db:
            for change in [dict(expires="2026-12-26"), dict(value_vnd=None), dict(status="Chờ")]:
                profile = current_profile(db)
                profile["evidence"]["HD01"].update(change)
                self.assertEqual(run(db, profile, Scenario(assume=True))["eligible"], 0)
            for change in [dict(verified=False), dict(evidence={})]:
                profile = dict(current_profile(db), **change)
                self.assertEqual(run(db, profile, Scenario(assume=True))["eligible"], 0)

    def test_conflict_and_verified_shortfall(self):
        with database() as db:
            profile = current_profile(db)
            profile["evidence"]["HD01"].update(status="Đã đối chiếu", value_vnd=1)
            item = run(db, profile, Scenario())["items"][FIRST]
            self.assertEqual(item["hard"]["children"][1]["state"], "fail")
            self.assertEqual(item["reason"], "ineligible")
            db.execute("""UPDATE demo2_revision SET requirements=json_insert(
                requirements,'$[#]',json_extract(requirements,'$[0]'))
                WHERE code='DEMO2-0001' AND version='01'""")
        item = self.post(assume=True)["items"][FIRST]
        self.assertEqual(item["hard"]["children"][0]["status"], "conflicting")
        self.assertEqual(item["reason"], "review")

    def test_calendar_and_invalid_inputs(self):
        for body in [dict(capital=1.5), dict(hours=-1), dict(assume="true"),
                     dict(sector=0, province=0), dict(calendar={"2026-12-25": 1}),
                     dict(calendar={"2026-12-26": 281}), dict(calendar={})]:
            self.assertEqual(self.client.post(ENDPOINT, json=body).status_code, 422)
        for limits in [dict(capital=0), dict(hours=0), dict(hours=1), dict(capital=1)]:
            self.assertEqual(self.post(assume=True, **limits)["greedy"]["ids"], [])
        with database() as db:
            db.execute("UPDATE demo2_tender SET closes='2026-12-27' WHERE status='Đang mở'")
        result = self.post(assume=True, calendar={"2026-12-26": 17}, objective="count")
        self.assertEqual(len(result["greedy"]["ids"]), 1)
        self.assertTrue(any("2026-12-26" in d.get("blocked_if_added", []) for d in result["items"].values()))

    def test_scope_before_scoring(self):
        default = self.client.post(ENDPOINT, json={"assume": True}).json()
        self.assertEqual((default["candidates"], default["eligible"]), (7, 5))
        self.assertEqual({item["sector"] for item in default["items"].values()}, {"Y tế"})
        multi = self.post(scope="selected", sectors=["Y tế", "CNTT và viễn thông"], assume=True)
        self.assertEqual(multi["candidates"], 12)
        self.assertEqual(multi["items"][FIRST.replace("0001", "0002")]["score"]["criteria"]["sector"]["value"], 0)
        self.assertEqual(self.client.post(ENDPOINT, json={"scope": "selected"}).status_code, 422)

    def test_pulp_missing(self):
        with patch.dict(sys.modules, pulp=None):
            result = self.post(assume=True)
        self.assertEqual(result["status"], "unavailable")
        self.assertTrue(result["greedy"]["ids"])

    @unittest.skipUnless(find_spec("pulp"), "PuLP required to test CBC execution")
    def test_solver_execution_error(self):
        with patch("bidtwin.portfolio.milp", side_effect=OSError):
            self.assertEqual(self.post(assume=True)["status"], "solver_error")

    @unittest.skipUnless(find_spec("pulp"), "PuLP optional")
    def test_milp_deadlines_timeout_and_exhaustive(self):
        with database() as db:
            data = load(db, current_profile(db), True)
        for objective in ("value", "score", "count"):
            small = sample(data, Scenario(assume=True, objective=objective), small=True)
            self.assertEqual((small["candidates"], small["eligible"]), (7, 5))
            self.assertEqual(small["results"][1]["total"], small["results"][2]["total"])
        for hours in (150, 200, 280):
            args = inputs(data, Scenario(scope="all", assume=True, hours=hours))
            greedy, milp, status = compare(args)
            self.assertEqual(status, "optimal")
            self.assertEqual(violations(args, milp), 0)
            self.assertGreaterEqual(milp["total"], greedy["total"])
        greedy, milp, status = compare(args, seconds=1e-12)
        self.assertEqual(status, "incomplete")
        self.assertEqual(milp["ids"], greedy["ids"])

    def test_weights_missing_coverage_and_pending(self):
        result = self.post(assume=True, sector=0, province=1, objective="score")
        self.assertEqual(result["eligible"], 30)
        self.assertEqual(result["items"][FIRST]["original"], "unknown")
        self.assertEqual(result["items"][FIRST.replace("0001", "0079")]["reason"], "review")
        with database() as db:
            db.execute("UPDATE demo2_tender SET province='' WHERE code='DEMO2-0001'")
        first = self.post(assume=True, objective="score")["items"][FIRST]
        self.assertEqual(first["score"]["coverage"], 0.6)
        self.assertEqual(first["reason"], "insufficient_coverage")
