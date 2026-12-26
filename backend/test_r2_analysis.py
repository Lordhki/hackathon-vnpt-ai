import asyncio
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import httpx
from demo_seed.__main__ import apply
from fastapi import FastAPI
from r2_analysis import normalize, router


class AnalysisAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.db = Path(cls.directory.name) / "analysis.sqlite3"
        with closing(sqlite3.connect(cls.db)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            apply(db, 500)
        cls.app = FastAPI()
        cls.app.include_router(router)

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def get(self, path, **params):
        async def run():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self.app), base_url="http://test"
            ) as client:
                return await client.get("/api/r2/analysis/" + path, params=params)

        with patch.dict(os.environ, {"BIDSPHERE_DB": str(self.db)}):
            return asyncio.run(run())

    def test_reports_count_lots_and_tenders_independently(self):
        result = self.get("organizations", org="NT-08", role="Nhà thầu").json()[
            "detail"
        ]
        with closing(sqlite3.connect(self.db)) as db:
            bids, lots, wins, value = db.execute(
                "SELECT count(distinct code),count(*),sum(won),sum(price*won) FROM demo2_offer WHERE bidder='NT-08'"
            ).fetchone()
        self.assertEqual(
            [result[k] for k in ("bids", "lots", "wins", "won_value")],
            [bids, lots, wins, value],
        )
        self.assertEqual(len(result["activities"]), bids)
        self.assertEqual(
            self.get(
                "organizations", role="Chủ đầu tư", province="Hà Nội", sector="Y tế"
            ).json()["items"][0]["id"],
            "BV-0",
        )
        self.assertIsNone(
            self.get("organizations", org="DG-0").json()["detail"]["win_rate"]
        )

    def test_market_scope(self):
        all_markets = self.get("markets").json()
        self.assertEqual(sum(c["count"] for c in all_markets["cards"]), 500)
        scoped = self.get("markets", sector="Y tế", period="2026-Q4").json()
        self.assertEqual(
            next(t["count"] for t in scoped["timeline"] if t["period"] == "2026-Q4"),
            len(scoped["items"]),
        )
        self.assertEqual(scoped["budget"], sum(t["budget"] for t in scoped["items"]))
        self.assertFalse(self.get("markets", sector="Khuyết").json()["items"])

    def test_benchmark_and_simulation(self):
        self.assertEqual(
            normalize(
                dict(
                    tax_basis="Gồm VAT",
                    vat_pct=10,
                    unit="tấn",
                    base_unit="kg",
                    base_units=1000,
                    estimate_unit=1100000,
                    awarded_unit=990000,
                )
            ),
            (1000, 900, ""),
        )
        self.assertEqual(
            normalize(dict(tax_basis="Chưa rõ", vat_pct=None))[-1], "Thiếu căn cứ VAT"
        )
        result = self.get(
            "prices", model="YT-01", months=36, quote=800, cost=800
        ).json()
        anchor = next(
            p for p in result["points"] if p["code"] == "DEMO2-0007" and p["line"] == 1
        )
        self.assertAlmostEqual(anchor["award"], 765 / 1.05)
        self.assertEqual(result["simulation"]["margin"], 0)
        self.assertEqual(result["box"][0], min(p["award"] for p in result["points"]))
        included = self.get(
            "prices", model="YT-01", months=36, include_outliers=True
        ).json()
        self.assertGreater(len(included["points"]), len(result["points"]))
        self.assertEqual(
            sum(map(len, (included["points"], included["excluded"]))),
            sum(map(len, (result["points"], result["excluded"]))),
        )
        self.assertIsNone(self.get("prices", model="absent").json()["box"])
        self.assertEqual(self.get("prices", quote=0).status_code, 422)
        self.assertEqual(self.get("prices", mode="package").status_code, 422)
        pack = self.get(
            "prices",
            mode="package",
            sector="Xây lắp hạ tầng điện",
            province="TP.HCM",
            months=36,
        ).json()
        self.assertTrue(all(r["base_unit"] == "gói" for r in pack["points"]))

    def test_quote_profit_and_missing_cost(self):
        for cost, profit, margin in [(1000, -200, -25), (800, 0, 0), (600, 200, 25)]:
            s = self.get("simulate", quote=800, cost=cost).json()
            self.assertEqual((s["profit"], s["margin"]), (profit, margin))
        self.assertIsNone(self.get("simulate", quote=800).json()["profit"])
