import os
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import procurement
from demo_seed.__main__ import apply
from main import app


class RoundTwoFlow(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        db = Path(folder.name) / "demo.sqlite3"
        with closing(sqlite3.connect(db)) as c, c:
            c.execute("PRAGMA foreign_keys=ON")
            apply(c, 500)
        for patcher in (
            patch.dict(os.environ, BIDSPHERE_DB=str(db)),
            patch.object(procurement, "DB", db),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.client = TestClient(app)

    def test_overview_links_and_source(self):
        overview = self.client.get("/api/r2/overview").json()
        found = self.client.get(
            "/api/r2/catalog",
            params={"scope": "demo", "published_from": overview["start"]},
        ).json()
        self.assertEqual(found["total"], overview["new"])
        self.assertEqual(
            self.client.get("/api/r2/catalog?q=rien-ici").json()["total"], 0
        )
        detail = self.client.get("/api/r2/tenders/DEMO2-0001/01").json()
        self.assertEqual(detail["line_count"], 120)
        self.assertEqual(detail["requirements"][0]["amount"], 500000000)
        download = self.client.get("/api/r2/tenders/DEMO2-0001/00/download")
        self.assertIn("DEMO2-0001/00", download.text)
        self.assertEqual(
            self.client.get("/api/r2/tenders/DEMO2-0001/09/download").status_code, 404
        )

    def test_persistent_changes_and_limits(self):
        for _ in range(2):
            self.assertEqual(
                self.client.put("/api/r2/queue/DEMO2-0001/01").status_code, 200
            )
        self.assertEqual(len(self.client.get("/api/r2/queue").json()["items"]), 1)
        events = self.client.get("/api/r2/notifications").json()["items"]
        self.assertEqual(sum(r["id"].startswith("queue-") for r in events), 1)
        matches = self.client.get("/api/r2/matches").json()["items"]
        self.assertEqual(matches[0]["code"], "DEMO2-0001")
        portfolio = self.client.get("/api/r2/portfolio?hours=0&capital=0").json()
        self.assertEqual(portfolio["optimal"]["ids"], [])
        p = self.client.get("/api/r2/profile").json()["profile"]
        self.assertEqual(
            self.client.put(
                "/api/r2/profile", json=p | {"verified": False}
            ).status_code,
            200,
        )
        self.assertEqual(self.client.put("/api/r2/profile", json=p).status_code, 409)
        self.assertEqual(self.client.get("/api/r2/portfolio").json()["eligible"], 0)

    def test_sector_fixtures_files_and_reminders(self):
        import base64
        from io import BytesIO
        from openpyxl import load_workbook
        from docx import Document

        special = "/api/r2/special"

        def file(name):
            response = self.client.get(special + "/files/" + name)
            self.assertEqual(response.status_code, 200)
            return response.content

        for name, count in [
            ("DEMO2-0001-BOQ.xlsx", 120),
            ("DEMO2-0002-BOM.xlsx", 1000),
            ("DEMO2-0001-danh-muc.pdf", 6),
        ]:
            response = self.client.post(
                special + "/match", params={"filename": name}, content=file(name)
            )
            matches = response.json()["rows"]
            self.assertEqual(len(matches), count)
            self.assertTrue(all(r["reason"] for r in matches))
            if count == 120:
                self.assertEqual(
                    {r["match"] for r in matches}, {"Khớp", "Cần lưu ý", "Loại"}
                )
        hsmt = self.client.get(special + "/hsmt/DEMO2-0001").content
        draft = "DEMO2-0001-EHSDT-nhap.pdf"

        def upload(name, data):
            return dict(name=name, data=base64.b64encode(data).decode())

        checked = self.client.post(
            special + "/check",
            json=dict(
                invitation=upload("ho-so.html", hsmt), draft=upload(draft, file(draft))
            ),
        )
        self.assertIn("Không đạt", {r["status"] for r in checked.json()["rows"]})
        source = self.client.get(special + "/catalog").json()
        self.assertEqual(len(source["products"]), 35)
        hospital = self.client.get(
            special + "/hospital/" + source["hospitals"][0]["id"]
        ).json()
        self.assertTrue(any(t["remind"] for t in hospital["tenders"]))
        self.assertTrue(self.client.get(special + "/product/YT-01").json()["monthly"])
        auctions = self.client.get(special + "/auctions").json()["items"]
        self.assertEqual(len(auctions), 48)
        active = next(r for r in auctions if r["open"])
        route = f"/auction/{active['id']}/{active['round']}"
        for _ in range(2):
            self.assertEqual(
                self.client.put(
                    special + route + "/follow", json={"channels": ["Email", "Zalo"]}
                ).status_code,
                200,
            )
        items = self.client.get("/api/r2/notifications").json()["items"]
        event = [i for i in items if i["id"].startswith("auction-follow")]
        self.assertEqual(len(event), 1)
        self.assertEqual(self.client.get(event[0]["url"]).status_code, 200)
        calculated = self.client.post(
            special + "/calculate",
            json=dict(
                budget=1000,
                months=10,
                months_to_cover=3,
                active=100,
                available=250,
                bid_rate=1,
                contract_rate=5,
                technical=80,
                weight=60,
                quote=800,
                competitor=720,
            ),
        ).json()
        self.assertEqual(
            [
                calculated[k]
                for k in [
                    "capacity",
                    "credit",
                    "bid_guarantee",
                    "performance_guarantee",
                    "score",
                ]
            ],
            [400, 150, 10, 40, 84],
        )
        template = self.client.get(special + "/template?code=DEMO2-0001").content
        self.assertIn(
            "DEMO2-0001/01",
            [
                cell.text
                for row in Document(BytesIO(template)).tables[0].rows
                for cell in row.cells
            ],
        )
        exported = self.client.post(
            special + "/export",
            json=dict(headers=["Đơn giá"], rows=[[765]], fmt="xlsx"),
        ).content
        self.assertEqual(
            load_workbook(BytesIO(exported), read_only=True).active["A2"].value, 765
        )
        self.assertEqual(
            self.client.post(
                special + "/match?filename=loi.xlsx", content=b"invalid"
            ).status_code,
            422,
        )

    def test_normalization_and_portfolio_against_review(self):
        with patch.dict(os.environ, GEMINI_API_KEY="", OPENROUTER_API_KEY=""):
            result = self.client.get("/api/r2/normalize/DEMO2-0007/1").json()
        self.assertEqual(result["method"], "rules")
        self.assertAlmostEqual(result["award_net_vnd"], 765 / 1.05)
        top = self.client.get("/api/r2/matches").json()["items"][:3]
        with closing(sqlite3.connect(os.environ["BIDSPHERE_DB"])) as db:
            reviewed = set(
                r[0]
                for r in db.execute(
                    "SELECT code FROM demo2_review WHERE profile='DOI-YT' AND decision='Theo'"
                )
            )
        self.assertTrue(all(r["code"] in reviewed for r in top))
        p = self.client.get("/api/r2/portfolio").json()
        self.assertLessEqual(p["optimal"]["hours"], p["hours"])
        self.assertLessEqual(p["optimal"]["capital"], p["capital"])
        self.assertGreaterEqual(p["optimal"]["value"], p["baseline"]["value"])

    def test_estimate_only_approved_rows(self):
        rows = [
            dict(
                reference="DEMO2-0007 · dòng 1",
                qty=10,
                quote=80,
                cost=64,
                approved=True,
            ),
            dict(reference="Dòng chờ", qty=10, quote=100, approved=False),
        ]

        def calculate():
            return self.client.post(
                "/api/r2/special/estimate", json={"budget": 1000, "rows": rows}
            ).json()

        data = calculate()
        self.assertEqual(
            (data["quoted"], data["cost"], data["approved"]), (800, 640, 1)
        )
        self.assertAlmostEqual(data["saving_pct"], 20)
        self.assertAlmostEqual(data["margin_pct"], 20)
        rows[0]["cost"] = None
        self.assertIsNone(calculate()["margin_pct"])
