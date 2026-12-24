import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import httpx

import import_dauthau
import procurement
from import_dauthau import ImportQuotaError, candidate, discover, import_notice
from main import app


class ProcurementTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        root_patch = patch.object(import_dauthau, "DATA", self.root)
        db_patch = patch.object(procurement, "DB", self.root / "test.sqlite3")
        self.addCleanup(root_patch.stop)
        self.addCleanup(db_patch.stop)
        root_patch.start()
        db_patch.start()

    async def test_import_repeatedly_and_query_from_fastapi(self):
        code = "IB2600000001"
        official = "https://muasamcong.mof.gov.vn/file"
        official_notice = f"https://muasamcong.mof.gov.vn/web/guest/contractor-selection?notifyNo={code}"
        item = candidate({"code": code, "name": "Gói kiểm thử", "publicDate": "2026-12-25T16:30:00Z"},
                         "Tư vấn", date(2026, 12, 25))
        self.assertEqual(item["published_on"], "2026-12-25")
        self.assertIsNone(candidate(dict(item["raw"], publicDate="2026-12-25T17:30:00Z"),
                                    "Tư vấn", date(2026, 12, 25)))

        async def read_tool(name, params):
            self.assertEqual(name, "noi_dung_hsmt")
            if "phan" in params:
                return {"noiDung": "Văn bản kiểm thử", "trang": 1, "goiThau": {"phienBan": "00"}}
            return {"goiThau": {"ma": code, "phienBan": 0, "url": "https://dauthau.bid/goi-thau"},
                    "nguon": "Hệ thống mạng đấu thầu quốc gia — " + official_notice,
                    "webform": {"phan": [{"phan": "evaluation", "chuong": "Chương III", "tongTrang": 1}]},
                    "tep": [{"ten": "Chương V.pdf", "link": official, "nhom": "QD_KQLCNT"},
                            {"ten": "Tệp ngoài.pdf", "link": "https://example.org/file"}]}

        for status in (200, 404):
            def fake_file(request):
                self.assertEqual(str(request.url), official)
                return httpx.Response(status, content=b"%PDF-1.7\nfixture")

            async with httpx.AsyncClient(transport=httpx.MockTransport(fake_file)) as files:
                await import_notice(item, read_tool, files)

        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            listing = await client.get("/api/procurement/notices", params={"sector": "Tư vấn", "q": " KIỂM THỬ "})
            self.assertEqual(listing.status_code, 200)
            result = listing.json()
            self.assertEqual(result["total"], 1)
            self.assertEqual(result["items"][0]["files_saved"], 1)
            self.assertEqual(result["items"][0]["sections_saved"], 1)
            detail = await client.get(f"/api/procurement/notices/{code}/00")
            self.assertEqual(detail.status_code, 200)
            self.assertEqual(detail.json()["official_url"], official_notice)
            self.assertEqual(sum(part["downloaded"] for part in detail.json()["materials"]), 1)
            self.assertNotIn("Văn bản kiểm thử", detail.text)
            base = f"/api/procurement/notices/{code}/00/materials/"
            for material in detail.json()["materials"]:
                path = base + material["item_key"]
                if material["downloaded"]:
                    self.assertTrue(material["is_award_decision"])
                    with patch("main.DATA", self.root):
                        response = await client.get(path + "/file")
                    self.assertEqual(response.headers["content-type"], "application/pdf")
                    self.assertEqual(response.content, b"%PDF-1.7\nfixture")
                else:
                    self.assertEqual((await client.get(path + "/file")).status_code, 404)
                if material["text_saved"]:
                    self.assertEqual((await client.get(path + "/content")).json(),
                                     {"text": "Văn bản kiểm thử", "page": 1})
            self.assertEqual((await client.get("/api/procurement/notices", params={"q": "%"})).json()["total"], 0)
            self.assertEqual((await client.get("/api/procurement/notices?limit=101")).status_code, 422)
            self.assertEqual((await client.get(f"/api/procurement/notices/{code}/01")).status_code, 404)
            self.assertEqual((await client.get("/api/public-tenders")).status_code, 200)

    async def test_download_rejects_html_and_redirect(self):
        url = "https://muasamcong.mof.gov.vn/file"
        for response, error in (
            (httpx.Response(200, content=b"<html>"), ValueError),
            (httpx.Response(302, headers={"location": "https://example.org/"}), httpx.HTTPStatusError),
        ):
            async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: response)) as client:
                with self.assertRaises(error):
                    await import_dauthau.download(client, url, ".pdf")
        self.assertEqual(list((self.root / "collections").iterdir()), [])

    async def test_discovery_retains_candidates_if_quota_runs_out(self):
        async def read_tool(_, params):
            if params["linh_vuc"] != "HH":
                raise ImportQuotaError()
            return {"items": [{"code": "IB2600000001", "name": "Hàng hoá", "publicDate": "2026-12-25"}]}

        args = SimpleNamespace(until=date(2026, 12, 25), per_field=2)
        with self.assertRaises(ImportQuotaError):
            await discover({"properties": {"linh_vuc": {}}}, read_tool, args)
        with procurement.catalog_db() as conn:
            self.assertEqual([item["code"] for item in procurement.queued_notices(conn)], ["IB2600000001"])
            procurement.complete_notice(conn, "IB2600000001")
            self.assertFalse(procurement.queued_notices(conn))
