import json
import sys
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx

import import_dauthau
import procurement
from procurement_decision import decision_fields
from import_dauthau import ImportQuotaError, candidate, discover, import_notice
from import_muasamcong import normalize
from main import DATA, app


class ProcurementTests(unittest.IsolatedAsyncioTestCase):
    async def test_saved_catalog_deduplicates_before_filter_and_keeps_history(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "collections").mkdir()
            (root / "collections" / "fixture.pdf").write_bytes(b"%PDF-1.7")
            text = {"noiDung": "Tiêu chuẩn đánh giá đã lưu", "trang": 1}
            with patch.object(procurement, "DATA", root):
                with procurement.catalog_db() as conn:
                    for code, version in (("IB1", "00"), ("IB1", "01"), ("IB1", "02"), ("IB2", "00"), ("IB3", "00")):
                        row = {"code": code, "name": code, "published_on": "2026-12-25",
                               "sector": "Hàng hóa", "source_url": None, "raw": {}}
                        procurement.save_notice(conn, row, version)
                    procurement.save_material(conn, "IB1", "00", "section:old", "Bản cũ", path="collections/fixture.pdf")
                    procurement.save_material(conn, "IB1", "01", "section:read", "Trích đoạn", content=text)
                    procurement.save_material(conn, "IB2", "00", "attachment:saved", "Tệp lưu", path="collections/fixture.pdf")
                    procurement.save_material(conn, "IB3", "00", "attachment:missing", "Tệp mất", path="collections/missing.pdf")
                result = procurement.list_notices(1, 0, saved_only=True)
                self.assertEqual(result["total"], 2)
                self.assertEqual(result["document_facets"], {"text": 1, "files": 1, "missing": 0})
                self.assertEqual(result["items"][0]["version"], "01")
                files = procurement.list_notices(10, 0, documents="files", saved_only=True)
                self.assertEqual([row["code"] for row in files["items"]], ["IB2"])
                detail = procurement.notice_detail("IB1", "00", saved_only=True)
                self.assertEqual([row["version"] for row in detail["saved_versions"]], ["01", "00"])
                self.assertIsNone(procurement.notice_detail("IB1", "02", saved_only=True))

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

    async def test_dashboard_counts_filtered_versions_beyond_page(self):
        deadlines = [None, "2026-12-25 09:00:00", "2026-12-25T03:00:00Z", "2026-12-25T10:30:00+07:00"]
        with procurement.catalog_db() as conn:
            for index, online in enumerate((True, True, False, False)):
                item = candidate({
                    "code": f"IB260000000{index}",
                    "name": f"Thông báo {index}",
                    "publicDate": "2026-12-25T00:00:00Z",
                    "procuringEntityName": "Ban Quản lý",
                    "isInternet": online,
                    "closeDate": deadlines[index],
                }, "Tư vấn" if online else "Xây lắp", date(2026, 12, 25))
                procurement.save_notice(conn, item, "00")
                if index < 2:
                    procurement.save_material(conn, item["code"], "00", "section:1", "Nội dung",
                                              content={"noiDung": "Yêu cầu kỹ thuật" if index == 0 else " \n"})
                if index in (0, 2):
                    procurement.save_material(conn, item["code"], "00", "attachment:1", "Tệp",
                                              path="collections/file.pdf")

        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/procurement/notices", params={"limit": 1, "q": "BAN QUẢN LÝ"})
            self.assertEqual(response.status_code, 200)
            result = response.json()
            self.assertEqual(len(result["items"]), 1)
            self.assertEqual(result["summary"], {
                "total": 4, "online": 2, "with_text": 1, "with_files": 2, "files_only": 1,
                "first_date": "2026-12-25", "last_date": "2026-12-25",
                "by_sector": [{"sector": "Tư vấn", "count": 2}, {"sector": "Xây lắp", "count": 2}],
            })
            online_only = await client.get("/api/procurement/notices", params={"mode": "online", "sector": "Tư vấn"})
            self.assertEqual(online_only.json()["summary"]["total"], 2)
            self.assertEqual(online_only.json()["items"][1]["sections_saved"], 0)
            invalid = await client.get("/api/procurement/notices", params={"mode": "other"})
            self.assertEqual(invalid.status_code, 422)
            ordered = await client.get("/api/procurement/notices", params={"sort": "closing"})
            self.assertEqual(ordered.status_code, 200)
            self.assertEqual([item["closes_at"] for item in ordered.json()["items"]], deadlines[1:] + deadlines[:1])
            self.assertEqual(ordered.json()["summary"], result["summary"])
            files_only = await client.get("/api/procurement/notices", params={"documents": "files", "limit": 1})
            self.assertEqual(files_only.status_code, 200)
            self.assertEqual(files_only.json()["total"], 1)
            self.assertEqual(files_only.json()["items"][0]["code"], "IB2600000002")
            self.assertEqual(files_only.json()["document_facets"], {"text": 1, "files": 1, "missing": 2})
            scoped = await client.get("/api/procurement/notices", params={"documents": "files", "mode": "online"})
            self.assertEqual(scoped.json()["summary"]["total"], 0)
            self.assertEqual(scoped.json()["document_facets"], {"text": 1, "files": 0, "missing": 1})
            by_sector = await client.get("/api/procurement/notices", params={"sector": "Tư vấn", "documents": "files"})
            self.assertEqual(by_sector.json()["total"], 0)
            self.assertEqual(by_sector.json()["sector_facets"], [{"sector": "Xây lắp", "count": 1}])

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

    async def test_saved_json_is_served_as_utf8(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            result = await client.get("/api/benchmark")
        self.assertEqual(result.json(), json.loads((DATA / "benchmark.json").read_bytes()))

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

    async def test_egp_versions_are_visible_without_duplicating_existing_documents(self):
        code = "IB2600000001"
        row = {"type": "es-notify-contractor", "notifyNo": code, "notifyVersion": "00",
               "notifyId": "a-notice-id", "bidName": ["Máy chủ"], "bidField": "HH",
               "publicDate": "2026-12-24T18:30:00Z", "investorName": "Chủ đầu tư thử",
               "bidPrice": [12000000], "isDomestic": 1, "isInternet": 1, "planNo": "PL2600000001",
               "contractorName": ["Nhà thầu thử"], "bidWinningPrice": [11000000],
               "winningCode": ["vn1234"], "bidCloseDate": "2026-12-30T10:00:00+07:00",
               "locations": [{"districtName": "Xã Kiểm thử", "provName": "Tỉnh Kiểm thử"}]}
        item = normalize(row)
        revised = normalize(dict(row, notifyVersion="01"))
        with procurement.catalog_db() as conn:
            procurement.save_notice(conn, item, "00")
            procurement.save_material(conn, code, "00", "section:test", "Mục thử", content={"noiDung": "Bản lưu"})
            procurement.save_notice(conn, item, "00", source=procurement.EGP_SOURCE)
            for _ in range(2):
                procurement.save_notice(conn, revised, "01", source=procurement.EGP_SOURCE)

        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            listing = (await client.get("/api/procurement/notices?q=Chủ đầu tư thử&mode=online")).json()
            self.assertEqual(listing["total"], 2)
            self.assertEqual([item["version"] for item in listing["items"]], ["01", "00"])
            detail = (await client.get(f"/api/procurement/notices/{code}/01")).json()
            self.assertEqual(detail["published_on"], "2026-12-25")
            self.assertEqual(detail["price_unit"], "VND")
            self.assertIn(f"notifyNo={code}", detail["official_url"])
            self.assertIsNone(detail["procuring_entity"])
            self.assertEqual(detail["investor_name"], row["investorName"])
            self.assertEqual(detail["plan_no"], row["planNo"])
            self.assertEqual(detail["award_winners"], ["Nhà thầu thử"])
            self.assertEqual(detail["award_price"], 11000000)
            self.assertEqual(detail["award_price_unit"], "VND")
            self.assertEqual(detail["locations"], [["Xã Kiểm thử", "Tỉnh Kiểm thử"]])
            filtered = await client.get("/api/procurement/notices", params={
                "plan": row["planNo"], "contractor": "vn1234", "province": "kiểm thử",
                "published_from": "2026-12-25", "closing_to": "2026-12-30",
            })
            self.assertEqual(filtered.json()["total"], 2)
            earlier = await client.get("/api/procurement/notices", params={"closing_to": "2026-12-29"})
            self.assertEqual(earlier.json()["total"], 0)
            invalid = await client.get("/api/procurement/notices", params={
                "published_from": "2026-12-26", "published_to": "2026-12-25",
            })
            self.assertEqual(invalid.status_code, 422)
            self.assertEqual((await client.get(f"/api/procurement/notices/{code}/00/materials/section:test/content")).json()["text"], "Bản lưu")

    def test_decision_excerpt_preserves_page_and_skips_ambiguous_fields(self):
        content = """QUYẾT ĐỊNH\f
5. Đơn vị trúng thầu: Công ty TNHH
Kiểm thử
Địa chỉ: Xã Kiểm thử
6. Giá trúng thầu: 4.723.000 đồng (Bằng chữ: …)
7. Thời gian thực hiện hợp đồng: 5 ngày.
Điều 2. Thi hành quyết định.
\f
1. Thời gian thực hiện hợp đồng: 6 ngày.
"""
        with patch("procurement_decision.subprocess.run", return_value=SimpleNamespace(stdout=content.encode())):
            fields = decision_fields(self.root / "sample.pdf", 1, 1)
        self.assertEqual(fields, [
            {"key": "winner", "value": "Công ty TNHH Kiểm thử", "page": 2},
            {"key": "price", "value": 4723000, "page": 2},
        ])

    async def test_chosen_codes_are_read_in_order_without_spending_a_search(self):
        with procurement.catalog_db() as conn:
            for code, version in (("IB2600000001", "00"), ("IB2600000002", "00"), ("IB2600000003", "00"),
                                  ("IB2600000003", "01")):
                row = {"code": code, "name": code, "published_on": "2026-12-25", "sector": "Hàng hóa",
                       "source_url": None, "raw": {"closeDate": "2027-01-15T09:00:00"}}
                procurement.save_notice(conn, row, version, source=procurement.EGP_SOURCE)
        calls = []

        class Session:
            async def list_tools(self):
                return SimpleNamespace(tools=[SimpleNamespace(name="noi_dung_hsmt", inputSchema={})])

            async def call_tool(self, name, params):
                calls.append((name, params["ma"]))
                version = "01" if params["ma"] == "IB2600000003" else "00"
                return SimpleNamespace(isError=False, content=[], structuredContent={
                    "goiThau": {"ma": params["ma"], "phienBan": version}})

        args = SimpleNamespace(code=["IB2600000003", "IB2600000009", "IB2600000001"], missing_documents=False,
                               resume=False, limit=24, until=date(2026, 12, 26))
        with patch.object(import_dauthau.asyncio, "sleep", AsyncMock()):
            await import_dauthau.collect(Session(), args)
        self.assertEqual(calls, [("noi_dung_hsmt", "IB2600000003"), ("noi_dung_hsmt", "IB2600000001")])
        with procurement.catalog_db() as conn:
            read = conn.execute("""SELECT code, version, json_extract(catalog_json, '$.closeDate')
                FROM procurement_notices WHERE hsmt_json IS NOT NULL ORDER BY code""").fetchall()
        self.assertEqual([tuple(row) for row in read], [("IB2600000001", "00", "2027-01-15T09:00:00"),
                                                        ("IB2600000003", "01", "2027-01-15T09:00:00")])

    def test_code_list_cannot_be_combined_with_automatic_selection(self):
        for extra, accepted in ([], True), (["--retry-files"], True), (["--resume"], False), (["--missing-documents"], False):
            with (patch.object(sys, "argv", ["import_dauthau.py", "--code", "ib2600000001", "IB2600000002", *extra]),
                  patch.object(sys, "stderr"), patch.object(import_dauthau, "retry_files", AsyncMock()) as retry,
                  patch.object(import_dauthau, "authorized_import", AsyncMock()) as read):
                if not accepted:
                    self.assertRaises(SystemExit, import_dauthau.main)
                    continue
                import_dauthau.main()
                codes = retry.call_args.args[0] if extra else read.call_args.args[0].code
                self.assertEqual(codes, ["IB2600000001", "IB2600000002"])

    async def test_file_retry_is_limited_to_the_given_codes(self):
        with procurement.catalog_db() as conn:
            for code in ("IB2600000001", "IB2600000002", "IB2600000003"):
                row = {"code": code, "name": code, "published_on": "2026-12-25", "sector": "Hàng hóa",
                       "source_url": None, "raw": {}}
                procurement.save_notice(conn, row, "00")
                procurement.save_material(conn, code, "00", "attachment:1", "Chương V.pdf",
                                          url=f"https://muasamcong.mof.gov.vn/{code}")
        asked = []

        def answer(request):
            asked.append(request.url.path[1:])
            return httpx.Response(200, content=b"%PDF-1.7")

        client = httpx.AsyncClient(transport=httpx.MockTransport(answer))
        with patch.object(import_dauthau, "file_client", return_value=client):
            await import_dauthau.retry_files(["IB2600000003", "IB2600000001"], 0)
        self.assertEqual(sorted(asked), ["IB2600000001", "IB2600000003"])

    async def test_chosen_code_gets_all_its_files_while_a_sweep_takes_three_per_notice(self):
        code = "IB2600000001"
        row = {"code": code, "name": code, "published_on": "2026-12-25", "sector": "Hàng hóa", "source_url": None, "raw": {}}
        with procurement.catalog_db() as conn:
            procurement.save_notice(conn, row, "00")
            for number in range(5):
                procurement.save_material(conn, code, "00", f"attachment:{number}", f"Tệp {number}.pdf",
                                          url=f"https://muasamcong.mof.gov.vn/{number}")

        async def saved_after(codes):
            transport = httpx.MockTransport(lambda request: httpx.Response(200, content=b"%PDF-1.7" + request.url.path.encode()))
            with patch.object(import_dauthau, "file_client", return_value=httpx.AsyncClient(transport=transport)):
                await import_dauthau.retry_files(codes, 0)
            with procurement.catalog_db() as conn:
                return conn.execute("SELECT count(file_path) FROM procurement_material").fetchone()[0]

        self.assertEqual(await saved_after(None), 3)
        with procurement.catalog_db() as conn:
            conn.execute("UPDATE procurement_material SET file_path = NULL")
        self.assertEqual(await saved_after([code]), 5)

    async def test_import_reads_every_section_that_holds_a_bid_condition(self):
        titles = {"bang-du-lieu": "Chương II: Bảng dữ liệu",
                  "nang-luc": "Mục 2.1. Tiêu chuẩn đánh giá về năng lực và kinh nghiệm",
                  "hop-dong": "BẢNG Y. BẢNG YÊU CẦU VỀ HỢP ĐỒNG TƯƠNG TỰ, NĂNG LỰC SẢN XUẤT HÀNG HÓA",
                  "nhan-su": "Mục 2.2. Tiêu chuẩn đánh giá về nhân sự chủ chốt",
                  "pham-vi": "Mẫu số 01B – Phạm vi cung cấp hàng hóa",
                  "ky-thuat": "Chương V: Yêu cầu về kỹ thuật",
                  "dieu-kien-hop-dong": "Chương VII: Điều kiện cụ thể của hợp đồng"}
        asked = []

        async def read_tool(_, params):
            if "phan" in params:
                asked.append(params["phan"])
                return {"noiDung": "Nội dung", "trang": 1}
            return {"goiThau": {"ma": params["ma"], "phienBan": "00"},
                    "webform": {"phan": [{"phan": key, "chuong": title, "tongTrang": 1}
                                         for key, title in titles.items()]}}

        item = candidate({"code": "IB2600000001", "name": "Gói kiểm thử", "publicDate": "2026-12-25"},
                         "Hàng hóa", date(2026, 12, 25))
        await import_notice(item, read_tool, None)
        self.assertEqual(asked, ["bang-du-lieu", "nang-luc", "hop-dong", "nhan-su", "ky-thuat"])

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
