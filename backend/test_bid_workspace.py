import io
import ssl
import unittest
from http.client import IncompleteRead
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

import httpx

import bid_workspace
import import_muasamcong
import procurement
from main import app


class WorkspaceFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_saved_case_deduplicates_tasks_and_rejects_concurrent_edits(self):
        code, version = "IB-SAVED", "01"
        row = {"code": code, "name": "Gói kiểm hàng đợi", "sector": "Hàng hóa", "published_on": "2026-12-25",
               "source_url": None, "raw": {"priceUnit": "VND", "closeDate": "2099-12-31T23:59:00+07:00"}}
        with procurement.catalog_db() as conn:
            procurement.save_notice(conn, row, version)
            procurement.save_material(conn, code, version, "section:a", "Doanh thu",
                                      content={"noiDung": "averageRevenue.totalRevenueMin: 4348000000"})
        root = "/api/bid-workspace"
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            for _ in range(2):
                self.assertEqual((await client.post(root + "/cases", json={"code": code, "version": version})).status_code, 200)
            endpoint = f"{root}/{code}/{version}"
            task = {"owner": "Linh", "due_on": "2026-12-24", "done": False, "revision": 0}
            for _ in range(2):
                response = await client.put(endpoint + "/tasks/revenue", json=task)
                self.assertEqual(response.json()["revision"], 1)
            conflict = await client.put(endpoint + "/tasks/revenue", json={**task, "owner": "Nam"})
            self.assertEqual(conflict.status_code, 409)
            result = (await client.get(root + "/cases")).json()["items"]
            self.assertEqual(len(result), 1)
            self.assertEqual(len(result[0]["tasks"]), 1)
            self.assertEqual(result[0]["tasks"][0]["owner"], "Linh")
            analysis = (await client.get(endpoint + "/analysis?saved_only=true")).json()
            review = {"fingerprint": analysis["fingerprint"], "revision": "", "decision": "review", "note": "Thiếu doanh thu."}
            rejected = await client.put(endpoint + "/review?saved_only=true", json={**review, "decision": "go"})
            self.assertEqual(rejected.status_code, 422)
            saved = await client.put(endpoint + "/review?saved_only=true", json=review)
            self.assertEqual(saved.status_code, 200)
            conflict = await client.put(endpoint + "/review?saved_only=true", json={**review, "note": "Đã có doanh thu."})
            self.assertEqual(conflict.status_code, 409)

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        patcher = patch.object(procurement, "DB", self.root / "workspace.sqlite3")
        patcher.start()
        self.addCleanup(patcher.stop)

    async def test_missing_profile_can_be_compared_and_review_requires_current_evidence(self):
        row = {"code": "IB2600000001", "version": "01", "name": "Máy chủ cho trung tâm",
               "published_on": "2026-12-24", "sector": "Hàng hóa", "source_url": None,
               "raw": {"price": 200000000, "priceUnit": "VND", "closeDate": "2099-12-31T23:59:00+07:00"}}
        with procurement.catalog_db() as conn:
            procurement.save_notice(conn, row, "01")
            procurement.save_material(conn, row["code"], "01", "section:test:1", "Tiêu chuẩn đánh giá",
                                      content={"trang": 1, "noiDung": "averageRevenue.totalRevenueMin: 4348000000\n"
                                               "contractExperience.contractValue: tối thiểu 1.565.310.000 đồng."})
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            results = (await client.get("/api/bid-workspace/discover?q=CNTT&recent=false")).json()
            self.assertEqual(results["items"][0]["code"], row["code"])
            scoped = (await client.get("/api/bid-workspace/discover", params={
                "q": row["code"].lower(), "recent": "false", "scope": "materials",
            })).json()
            self.assertEqual(scoped["facets"], {"all": 1, "open": 1, "materials": 1})
            self.assertEqual(scoped["items"][0]["version"], "01")
            root = "/api/bid-workspace/IB2600000001/01"
            initial = (await client.get(root + "/analysis")).json()
            self.assertEqual(initial["requirements"][0]["state"], "missing_profile")
            self.assertEqual(initial["requirements"][1]["minimum"], 1565310000)
            self.assertTrue(initial["requirements"][0]["sources"][0]["link"].endswith("/content"))
            await client.put("/api/bid-workspace/profile", json={"revenue_vnd": 3000000000, "similar_vnd": 2000000000})
            updated = (await client.get(root + "/analysis")).json()
            self.assertEqual(updated["suggestion"], "no_go")
            self.assertEqual(updated["requirements"][1]["state"], "value_met")
            note = {"decision": "no_go", "note": "Thiếu doanh thu."}
            stale = await client.put(root + "/review", json={**note, "fingerprint": initial["fingerprint"]})
            self.assertEqual(stale.status_code, 409)
            saved = await client.put(root + "/review", json={**note, "fingerprint": updated["fingerprint"]})
            self.assertEqual(saved.json()["decision"], "no_go")
            self.assertEqual((await client.get(root + "/analysis")).json()["review"]["note"], "Thiếu doanh thu.")

    async def test_upload_stays_with_the_selected_source_and_version(self):
        row = {"code": "IB2600000002", "name": "Gói thử", "sector": "Hàng hóa",
               "published_on": "2026-12-24", "source_url": None, "raw": {}}
        with procurement.catalog_db() as conn:
            procurement.save_notice(conn, row, "02", source=procurement.EGP_SOURCE)
        file = self.root / "checklist.xlsx"
        with ZipFile(file, "w") as archive:
            archive.writestr("xl/workbook.xml", "<workbook/>")
            archive.writestr("xl/worksheets/sheet1.xml", """<worksheet><sheetData>
                <row><c r="A1" t="inlineStr"><is><t>Tài liệu chứng minh</t></is></c>
                <c r="B1" t="inlineStr"><is><t>Biên bản nghiệm thu</t></is></c></row>
                </sheetData></worksheet>""")
        with patch("main.DATA", self.root), patch.object(bid_workspace, "DATA", self.root):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                endpoint = "/api/bid-workspace/IB2600000002/02/document"
                rejected = await client.put(endpoint, params={"name": "checklist.xlsx"}, content=b"html")
                self.assertEqual(rejected.status_code, 422)
                uploaded = await client.put(endpoint, params={"name": file.name}, content=file.read_bytes())
                self.assertEqual(uploaded.status_code, 200)
                analysis = (await client.get("/api/bid-workspace/IB2600000002/02/analysis")).json()
                self.assertEqual(analysis["read_blocks"], 1)
                source = analysis["requirements"][-1]["sources"][0]
                self.assertIn("Tệp người dùng cung cấp", source["label"])
                self.assertEqual((await client.get(source["link"])).status_code, 200)

    def test_condition_switched_off_by_the_buyer_is_not_reported_as_missing(self):
        code = "IB2600000003"
        row = {"code": code, "name": "Gói thử", "sector": "Hàng hóa", "published_on": "2026-12-26", "source_url": None,
               "raw": {"priceUnit": "VND", "closeDate": "2099-12-31T09:00:00"}}

        def personnel(*sections):
            with procurement.catalog_db() as conn:
                procurement.save_notice(conn, row, "00")
                for number, (label, text) in enumerate(sections):
                    procurement.save_material(conn, code, "00", f"section:{number}", label, content={"noiDung": text})
            notice = procurement.notice_detail(code, "00", saved_only=True)
            result = bid_workspace.assess(notice, bid_workspace.profile())
            return next(item for item in result["requirements"] if item["key"] == "personnel"), result

        form = "Mục 2.2. Tiêu chuẩn đánh giá về nhân sự chủ chốt"
        self.assertEqual(personnel((form, "isPersonnel: 1"))[0]["state"], "missing_source")
        found, result = personnel((form, "isPersonnel: 0"))
        self.assertEqual(found["state"], "not_required")
        self.assertEqual([source["quote"] for source in found["sources"]], ["isPersonnel: 0"])
        self.assertFalse(result["go_available"], "Người duyệt vẫn phải xác nhận")
        # When another document does ask for key personnel, a person has to look.
        found, _ = personnel((form, "isPersonnel: 0"), ("Chương V. Nhân sự", "Nhân sự chủ chốt: 02 kỹ thuật viên"))
        self.assertEqual(found["state"], "review")

    def test_price_range_requires_comparable_verified_results(self):
        current = {"code": "IB2600000009", "sector": "Hàng hóa", "price": 100000000,
                   "price_unit": "VND", "is_multi_lot": 0, "investor_code": "org-a",
                   "closes_at": "2099-12-31T23:59:00+07:00"}
        self.assertIsNone(bid_workspace.pricing_history(current)["range_vnd"])
        award_day = (bid_workspace.datetime.now(bid_workspace.VIETNAM).date() -
                     bid_workspace.timedelta(days=1)).isoformat()
        with procurement.catalog_db() as conn:
            for i, percent in enumerate((80, 85, 90, 95, 100, 1)):
                row = {"code": f"IB260000000{i}", "name": f"Gói {i}", "published_on": award_day,
                       "sector": "Hàng hóa", "source_url": None,
                       "raw": {"price": 100000000, "priceUnit": "VND", "awardPublishedAt": award_day,
                               "egp": {"investorCode": "org-a", "isMultiLot": int(i == 5),
                                       "isDomestic": 1, "bidWinningPrice": [percent * 1000000]}}}
                procurement.save_notice(conn, row, "01", source=procurement.EGP_SOURCE)
        result = bid_workspace.pricing_history(current)
        self.assertEqual(result["count"], 5)
        self.assertEqual(result["range_vnd"], [85000000, 95000000])

    def test_office_table_preserves_rows_and_escapes_cells(self):
        path = self.root / "matrix.docx"
        with ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml", """<document><body><tbl>
                <tr><tc><p><r><t>Mục</t></r></p></tc><tc><p><r><t>Giá</t></r></p></tc></tr>
                <tr><tc><p><r><t>Thiết bị | A</t></r></p></tc><tc><p><r><t>100</t></r></p></tc></tr>
                </tbl></body></document>""")
        self.assertIn("| Mục | Giá |\n| --- | --- |\n| Thiết bị \\| A | 100 |",
                      bid_workspace.read_saved(path, 1, path.stat().st_size)[0][1])

    def test_search_retries_when_server_truncates_a_page(self):
        complete = io.BytesIO(b'{"page":{"currentPage":2,"content":[],"totalPages":3}}')
        with patch.object(import_muasamcong, "urlopen", side_effect=[IncompleteRead(b'{"page":'), complete]) as request:
            with patch.object(import_muasamcong.time, "sleep") as sleep:
                page = import_muasamcong.fetch_page("", 2, 4)
        self.assertEqual(page["currentPage"], 2)
        self.assertEqual(request.call_count, 2)
        sleep.assert_called_once_with(15)

    def test_search_offers_only_modern_key_exchange_and_checks_the_certificate(self):
        page = io.BytesIO(b'{"page":{"currentPage":0,"content":[],"totalPages":1}}')
        with patch.object(import_muasamcong, "urlopen", return_value=page) as request:
            import_muasamcong.fetch_page("", 0, 4)
        tls = request.call_args.kwargs.get("context")
        self.assertIsInstance(tls, ssl.SSLContext)
        self.assertEqual([suite["name"] for suite in tls.get_ciphers() if suite["name"].startswith("DHE-")], [])
        self.assertEqual(tls.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(tls.check_hostname)

    def test_import_skips_complete_versions_and_enriches_without_erasing(self):
        row = {"type": "es-notify-contractor", "notifyNo": "IB2600000001", "notifyVersion": "00",
               "notifyId": "sample", "bidName": ["Thiết bị"], "publicDate": "2026-12-24",
               "investorName": "Chủ đầu tư"}
        args = SimpleNamespace(max_pages=1, limit=10, delay=4, since="2026-12-19", until="2026-12-25", keyword="")
        for values in (row, row, dict(row, procuringEntityName="Bên mời thầu", investorName=None)):
            with patch.object(import_muasamcong, "fetch_page", return_value={"content": [values], "totalPages": 1}):
                self.assertEqual(import_muasamcong.collect(args), 1)
        with procurement.catalog_db() as conn:
            visible = conn.execute("SELECT count(*) FROM procurement_notices").fetchone()[0]
        self.assertEqual(visible, 1)
        detail = procurement.notice_detail("IB2600000001", "00")
        self.assertEqual(detail["procuring_entity"], "Bên mời thầu")
        self.assertEqual(detail["investor_name"], "Chủ đầu tư")


if __name__ == "__main__":
    unittest.main()
