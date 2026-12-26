from datetime import date
from unittest.mock import patch

import bid_proof
import procurement
from test_bid_proof import ProofCase, report, contract, certificate

ROUTE = "/api/r2/portfolio/workspace"
ROOT = "/api/bid-workspace/IB-FINAL/01"
FORM = """averageRevenue.totalRevenueMin: 1000000
averageRevenue.revenueYear: 1
contractExperience.experienceYear: 2095
contractExperience.contractValue: 2000000
Giá trị bảo đảm dự thầu 100000 đồng
Yêu cầu kỹ thuật theo danh mục máy tính
Biên bản nghiệm thu
isPersonnel: 0"""


class WorkspacePortfolio(ProofCase):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(bid_proof, "today", return_value=date(2098, 12, 26)))
        self.notice()

    def notice(self, version="01", form=FORM):
        row = dict(code="IB-FINAL", name="Máy tính", sector="Hàng hóa", published_on="2026-01-01",
                   source_url=None, raw=dict(price="3500000.00", priceUnit="VND", closeDate="2099-01-04T10:00:00"))
        with procurement.catalog_db() as db:
            procurement.save_notice(db, row, version)
            procurement.save_material(db, row["code"], version, "section:1", "Nhân sự", content={"noiDung": form})

    async def run_case(self, **extra):
        response = await self.client.post(ROUTE, json=dict(scope="all", **extra))
        self.assertEqual(response.status_code, 200, response.text[:200])
        return response.json()

    async def confirm_all(self):
        current = (await self.client.get(ROOT + "/analysis?saved_only=true")).json()
        for row in current["requirements"]:
            response = await self.client.put(ROOT + "/requirements/" + row["key"], json={
                "fingerprint": current["base_fingerprint"], "note": "Đã đối chiếu chứng từ theo bản 01."})
            self.assertEqual(response.status_code, 200, row["key"])

    async def test_proof_to_portfolio_and_invalidation(self):
        self.assertEqual((await self.client.post(ROUTE, json={"assume": True})).status_code, 422)
        finance = await self.confirmed(report(2097, 1000000))
        await self.confirmed(contract("2096-01-01", 2000000))
        before = next(iter((await self.run_case())["items"].values()))
        self.assertEqual(before["state"], "unknown")
        await self.confirm_all()
        initial = await self.run_case()
        key, item = next(iter(initial["items"].items()))
        self.assertEqual(item["state"], "pass")
        self.assertEqual(initial["eligible"], 0)
        self.assertEqual(next(c["state"] for c in item["checks"] if c["key"] == "personnel"), "not_required")
        args = dict(capital=10, calendar={"2099-01-03": 4}, estimates={key: dict(hours=4, capital=10)})
        plan = (await self.run_case(**args))["plan"]
        self.assertEqual((plan["ids"], plan["total"]), ([key], 3500000))
        for change in [dict(capital=9), dict(calendar={"2099-01-04": 12}), dict(calendar={"2099-01-03": 3})]:
            self.assertEqual((await self.run_case(**{**args, **change}))["plan"]["ids"], [])
        await self.mark(finance, "retired")
        changed = await self.run_case(**args)
        self.assertTrue(changed["stale"])
        self.assertIsNone(changed["plan"])
        self.assertEqual(next(iter(changed["items"].values()))["state"], "unknown")

    async def test_new_profile_or_edition_never_reuses_estimates(self):
        await self.confirmed(report(2097, 1000000))
        await self.confirmed(contract("2096-01-01", 2000000))
        await self.confirm_all()
        key = next(iter((await self.run_case())["items"]))
        await self.client.put("/api/bid-workspace/profile", json={"focus": "hàng hóa"})
        current = await self.run_case(estimates={key: dict(hours=2, capital=0)})
        self.assertTrue(current["stale"])
        self.assertEqual(next(iter(current["items"].values()))["state"], "unknown")
        self.notice("02")
        current = await self.run_case()
        self.assertEqual(len(current["items"]), 1)
        self.assertIn("/IB-FINAL/02/", next(iter(current["items"])))
        self.assertIsNone(current["plan"])

    async def test_missing_expired_conflicting_reference_and_below(self):
        async def states():
            item = next(iter((await self.run_case())["items"].values()))
            return {c["key"]: c for c in item["checks"]}
        await self.client.put("/api/bid-workspace/profile", json={"revenue_vnd": 1})
        self.assertEqual((await states())["revenue"]["state"], "unknown")
        await self.confirmed(report(2097, 900000))
        self.assertEqual((await states())["revenue"]["state"], "fail")
        self.notice(form=FORM + "\naverageRevenue.totalRevenueMin: 2000000\nisPersonnel: 1")
        checks = await states()
        self.assertEqual(checks["revenue"]["state"], "unknown")
        self.assertEqual(checks["personnel"]["state"], "unknown")
        self.notice(form=FORM.replace("isPersonnel: 0", "Table[1].qty: 1").replace("100000 đồng", "theo E-TBMT"))
        await self.confirmed(certificate("2099-01-03"))
        checks = await states()
        self.assertFalse(checks["personnel"]["proofs"][0]["usable"])
        self.assertEqual(checks["personnel"]["state"], "unknown")
        self.assertIn("E-TBMT", checks["security"]["reason"])
