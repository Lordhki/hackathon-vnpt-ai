"""Proof of what the team can do: storage, files, confirmation and the check against each closing day."""

import json
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import httpx

import bid_proof
import bid_workspace
import procurement
from main import app

ROOT = "/api/bid-workspace"
PDF = b"%PDF-1.4\n"


def report(year, value):
    return {"requirement": "revenue", "title": f"Báo cáo tài chính {year}", "year": year, "value_vnd": value}


def contract(accepted_on, value, title="Cung cấp máy tính"):
    return {"requirement": "contract", "title": title, "value_vnd": value, "accepted_on": accepted_on}


def certificate(valid_until, title="Chứng chỉ quản lý dự án", holder="Nguyễn Văn A"):
    return {"requirement": "personnel", "title": title, "holder": holder, "valid_until": valid_until}


class ProofCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for patcher in (patch.object(procurement, "DB", self.root / "workspace.sqlite3"),
                        patch.object(bid_proof, "DATA", self.root), patch("main.DATA", self.root)):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)

    async def add(self, body, status=200):
        response = await self.client.post(ROOT + "/proofs", json=body)
        self.assertEqual(response.status_code, status, response.text)
        return response.json()

    async def attach(self, proof, content=PDF, name="tep.pdf", status=200):
        response = await self.client.put(f"{ROOT}/proofs/{proof['id']}/file", content=content,
                                         params={"name": name, "revision": proof["revision"]})
        self.assertEqual(response.status_code, status, response.text)
        return response.json()

    async def mark(self, proof, status="confirmed", by="Linh", expected=200):
        response = await self.client.put(f"{ROOT}/proofs/{proof['id']}/status",
                                         json={"status": status, "by": by, "revision": proof["revision"]})
        self.assertEqual(response.status_code, expected, response.text)
        return response.json()

    async def confirmed(self, body):
        return await self.mark(await self.attach(await self.add(body), PDF + body["title"].encode()))

    async def listed(self, **params):
        return (await self.client.get(ROOT + "/proofs", params=params)).json()["items"]


class ProofStorageTests(ProofCase):
    async def test_a_proof_is_confirmed_only_when_complete_and_loses_it_when_changed(self):
        proof = await self.add(contract(None, 2_000_000_000))
        self.assertEqual((proof["state"], proof["missing"]), ("incomplete", ["ngày nghiệm thu", "tệp"]))
        refused = await self.mark(proof, expected=422)
        self.assertIn("ngày nghiệm thu", refused["detail"])

        body = contract("2024-05-20", 2_000_000_000)
        response = await self.client.put(f"{ROOT}/proofs/{proof['id']}", json={**body, "revision": proof["revision"]})
        proof = await self.attach(response.json())
        self.assertEqual((proof["state"], proof["missing"]), ("declared", []))
        proof = await self.mark(proof)
        self.assertEqual((proof["state"], proof["status_by"]), ("verified", "Linh"))

        changed = await self.client.put(f"{ROOT}/proofs/{proof['id']}",
                                        json={**body, "value_vnd": 9_000_000_000, "revision": proof["revision"]})
        self.assertEqual((changed.json()["state"], changed.json()["status_by"]), ("declared", ""))
        confirmed = await self.mark(changed.json())
        replaced = await self.attach(confirmed, PDF + b"ban moi")
        self.assertEqual(replaced["state"], "declared")

    async def test_a_forgotten_expiry_date_is_not_read_as_valid_forever(self):
        proof = await self.attach(await self.add(certificate(None)))
        self.assertEqual(proof["missing"], ["ngày hết hạn"])
        await self.mark(proof, expected=422)
        lasting = await self.attach(await self.add({**certificate(None, "Bằng đại học"), "no_expiry": True}), PDF + b"2")
        self.assertEqual((await self.mark(lasting))["state"], "verified")

    async def test_two_people_editing_the_same_proof_do_not_overwrite_each_other(self):
        first = await self.add(report(2024, 4_000_000_000))
        url = f"{ROOT}/proofs/{first['id']}"
        saved = await self.client.put(url, json={**report(2024, 5_000_000_000), "revision": first["revision"]})
        self.assertEqual(saved.status_code, 200)
        late = await self.client.put(url, json={**report(2024, 6_000_000_000), "revision": first["revision"]})
        self.assertEqual(late.status_code, 409)
        repeated = await self.client.put(url, json={**report(2024, 5_000_000_000), "revision": first["revision"]})
        self.assertEqual(repeated.json()["revision"], saved.json()["revision"])
        await self.attach(first, status=409)
        self.assertFalse((self.root / "proofs").exists())
        await self.mark(first, status="retired", expected=409)
        self.assertEqual((await self.listed())[0]["value_vnd"], 5_000_000_000)

    async def test_the_same_proof_is_not_counted_twice(self):
        first = await self.add(report(2024, 4_000_000_000))
        self.assertEqual((await self.add(report(2024, 4_000_000_000)))["id"], first["id"])
        clash = await self.add(report(2024, 5_000_000_000), status=409)
        self.assertIn("2024", clash["detail"])
        retired = await self.mark(first, status="retired")
        await self.add(report(2024, 5_000_000_000))
        await self.mark(retired, status="declared", expected=409)

    async def test_one_file_used_twice_is_stored_once_and_pointed_out(self):
        first = await self.attach(await self.add(certificate("2027-06-30", "Chứng chỉ A")))
        self.assertEqual(first["same_file"], [])
        second = await self.attach(await self.add(certificate("2027-06-30", "Chứng chỉ B")))
        self.assertEqual(second["same_file"], ["Chứng chỉ A"])
        self.assertEqual(len(list((self.root / "proofs").iterdir())), 1)
        await self.mark(first, status="retired")
        self.assertEqual((await self.listed())[0]["same_file"], [])

    async def test_only_readable_file_types_within_the_limit_are_kept(self):
        proof = await self.add(certificate("2027-06-30"))
        await self.attach(proof, b"<html>", "gia-mao.pdf", status=422)
        await self.attach(proof, b"MZ", "phan-mem.exe", status=422)
        with patch.object(bid_workspace, "MAX_UPLOAD", 20):
            await self.attach(proof, PDF + b"x" * 40, status=413)
        self.assertEqual(list((self.root / "proofs").iterdir()), [])
        photo = await self.attach(proof, b"\x89PNG\r\n\x1a\n", "chung-chi.PNG")
        self.assertEqual(photo["file_name"], "chung-chi.PNG")
        opened = await self.client.get(f"{ROOT}/proofs/{proof['id']}/file")
        self.assertEqual((opened.status_code, opened.headers["content-type"]), (200, "image/png"))
        self.assertEqual((await self.client.get(ROOT + "/proofs/99/file")).status_code, 404)

    async def test_impossible_dates_are_refused(self):
        with patch.object(bid_proof, "today", return_value=date(2026, 12, 26)):
            self.assertIn("2026", (await self.add(report(2026, 1), status=422))["detail"])
            await self.add(report(2025, 1))
            await self.add(contract("2026-12-27", 1), status=422)
            await self.add(contract("2026-12-26", 1))

    async def test_a_retired_proof_stays_on_record_and_can_come_back(self):
        proof = await self.confirmed(contract("2024-05-20", 2_000_000_000))
        retired = await self.mark(proof, status="retired", by="Nam")
        self.assertEqual(await self.listed(), [])
        self.assertEqual([item["state"] for item in await self.listed(retired=True)], ["retired"])
        edit = await self.client.put(f"{ROOT}/proofs/{proof['id']}",
                                     json={**contract("2024-05-20", 1), "revision": retired["revision"]})
        self.assertEqual(edit.status_code, 409)
        await self.mark(retired, status="confirmed", expected=409)
        self.assertEqual((await self.mark(retired, status="declared"))["state"], "declared")

    async def test_another_team_can_neither_see_nor_change_a_proof(self):
        proof = await self.confirmed(contract("2024-05-20", 2_000_000_000))
        self.assertEqual(bid_proof.listed(team="doi-khac"), [])
        with self.assertRaises(LookupError):
            bid_proof.set_status(proof["id"], "retired", "Người lạ", proof["revision"], team="doi-khac")
        other = bid_proof.save(contract("2024-05-20", 2_000_000_000), team="doi-khac")
        self.assertNotEqual(other["id"], proof["id"])
        self.assertEqual([item["id"] for item in await self.listed()], [proof["id"]])

    async def test_looking_at_the_page_does_not_change_the_database(self):
        self.assertEqual(await self.listed(), [])
        with procurement.catalog_db() as conn:
            self.assertIsNone(conn.execute("SELECT 1 FROM sqlite_master WHERE name='bid_proof'").fetchone())


# The scenario of the demo, moved to 2099 so that the tender is still open whenever the tests run.
TODAY, CLOSING = date(2098, 12, 26), "2099-01-08T09:00:00"
FORM = """averageRevenue.totalRevenueMin: 4348000000
averageRevenue.revenueYear: 3
contractExperience.experienceYear: 2095
contractExperience.contractValue: tối thiểu 1.565.310.000 đồng."""
PEOPLE = """isPersonnel: 1
Table[1].fullName: Quản lý điều hành
Table[1].qty: 1"""


class ProofMatchingTests(ProofCase):
    def setUp(self):
        super().setUp()
        patcher = patch.object(bid_proof, "today", return_value=TODAY)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tender(self, closes=CLOSING, code="IB2600000009", form=FORM, people=PEOPLE):
        row = {"code": code, "name": "Gói thử", "sector": "Hàng hóa", "published_on": "2026-12-20", "source_url": None,
               "raw": {"priceUnit": "VND", "closeDate": closes}}
        with procurement.catalog_db() as conn:
            procurement.save_notice(conn, row, "00")
            procurement.save_material(conn, code, "00", "section:1", "Năng lực và kinh nghiệm", content={"noiDung": form})
            procurement.save_material(conn, code, "00", "section:2", "Nhân sự chủ chốt", content={"noiDung": people})
        return f"{ROOT}/{code}/00"

    async def analysis(self, endpoint):
        result = (await self.client.get(endpoint + "/analysis?saved_only=true")).json()
        return result, {row["key"]: row for row in result["requirements"]}

    async def confirm(self, endpoint, key):
        result, _ = await self.analysis(endpoint)
        return await self.client.put(f"{endpoint}/requirements/{key}",
                                     json={"fingerprint": result["base_fingerprint"], "note": "Đã đối chiếu với tệp."})

    def test_report_years_follow_the_examples_printed_in_the_bidding_form(self):
        self.assertEqual(bid_proof.report_years(date(2024, 3, 20), 3), [2020, 2021, 2022])
        self.assertEqual(bid_proof.report_years(date(2024, 11, 15), 3), [2021, 2022, 2023])
        self.assertEqual(bid_proof.report_years(date(2027, 3, 31), 3), [2023, 2024, 2025])
        self.assertEqual(bid_proof.report_years(date(2027, 4, 1), 3), [2024, 2025, 2026])

    async def test_a_number_without_proof_can_rule_a_tender_out_but_not_pass_it(self):
        endpoint = self.tender()
        await self.client.put(ROOT + "/profile", json={"revenue_vnd": 9_000_000_000, "similar_vnd": 1_000_000_000})
        result, rows = await self.analysis(endpoint)
        self.assertEqual((rows["revenue"]["state"], rows["revenue"]["provided_by"]), ("declared", "profile"))
        self.assertEqual(rows["contract"]["state"], "below")
        self.assertEqual(rows["personnel"]["state"], "missing_profile")
        self.assertFalse(result["go_available"])
        self.assertEqual((await self.confirm(endpoint, "revenue")).status_code, 422)

    async def test_revenue_is_the_average_of_every_year_that_the_tender_asks_for(self):
        endpoint = self.tender()
        for year, value in ((2094, 99_000_000_000), (2095, 4_000_000_000), (2096, 4_400_000_000)):
            await self.confirmed(report(year, value))
        revenue = (await self.analysis(endpoint))[1]["revenue"]
        self.assertEqual((revenue["state"], revenue["gap"]), ("missing_profile", "Thiếu báo cáo tài chính năm 2097."))
        self.assertEqual([(proof["year"], proof["usable"]) for proof in revenue["proofs"]],
                         [(2096, True), (2095, True), (2094, False)])
        self.assertIn("2095, 2096, 2097", revenue["proofs"][-1]["reason"])

        last = await self.confirmed(report(2097, 4_644_000_000))
        revenue = (await self.analysis(endpoint))[1]["revenue"]
        self.assertEqual((revenue["state"], revenue["provided"], revenue["provided_by"], revenue["gap"]),
                         ("value_met", 4_348_000_000, "proof", ""))
        self.assertEqual((await self.confirm(endpoint, "revenue")).status_code, 200)

        lower = await self.client.put(f"{ROOT}/proofs/{last['id']}",
                                      json={**report(2097, 4_643_999_997), "revision": last["revision"]})
        self.assertEqual((await self.analysis(endpoint))[1]["revenue"]["state"], "missing_profile")
        await self.mark(lower.json())
        self.assertEqual((await self.analysis(endpoint))[1]["revenue"]["state"], "below")

    async def test_a_contract_counts_from_the_year_of_the_tender_and_needs_the_value(self):
        endpoint = self.tender()
        await self.confirmed(contract("2094-12-31", 9_000_000_000, "Quá cũ"))
        await self.confirmed(contract("2095-01-01", 1_000_000_000, "Quá nhỏ"))
        rows = (await self.analysis(endpoint))[1]
        self.assertEqual([(proof["title"], proof["usable"]) for proof in rows["contract"]["proofs"]],
                         [("Quá nhỏ", False), ("Quá cũ", False)])
        self.assertIn("thấp hơn", rows["contract"]["proofs"][0]["reason"])
        self.assertIn("01/01/2095", rows["contract"]["proofs"][1]["reason"])
        # A small contract on file does not say that the team has no larger one.
        self.assertEqual((rows["contract"]["state"], rows["contract"]["gap"]),
                         ("missing_profile", "Chưa có hợp đồng đạt giá trị này, nghiệm thu từ năm 2095."))
        await self.confirmed(contract("2096-06-30", 1_565_310_000, "Đủ"))
        rows = (await self.analysis(endpoint))[1]
        self.assertEqual((rows["contract"]["state"], rows["contract"]["provided"]), ("value_met", 1_565_310_000))
        # The value and the date are checked here. Whether it is the same kind of work is left to a person, and said so.
        self.assertIn("cùng loại việc", rows["contract"]["proofs"][0]["reason"])

    async def test_the_same_certificate_counts_for_one_tender_and_not_for_a_later_one(self):
        early, late = self.tender("2099-01-04T09:00:00", "IB2600000004"), self.tender(code="IB2600000008")
        proof = await self.confirmed(certificate("2099-01-05"))
        first, second = [(await self.analysis(endpoint))[1]["personnel"] for endpoint in (early, late)]
        self.assertEqual((first["state"], first["proofs"][0]["usable"]), ("review", True))
        self.assertEqual((await self.confirm(early, "personnel")).status_code, 200)
        self.assertEqual((second["state"], second["proofs"][0]["usable"]), ("missing_profile", False))
        self.assertIn("05/01/2099", second["proofs"][0]["reason"])
        self.assertIn("08/01/2099", second["proofs"][0]["reason"])

        changed = await self.client.put(f"{ROOT}/proofs/{proof['id']}",
                                        json={**certificate("2099-01-03"), "revision": proof["revision"]})
        self.assertEqual((await self.analysis(early))[1]["personnel"]["proofs"][0]["reason"], "Chưa có người xác nhận.")
        await self.mark(changed.json())
        after, rows = await self.analysis(early)
        self.assertEqual((rows["personnel"]["state"], rows["personnel"]["confirmation"]), ("missing_profile", ""))
        self.assertEqual((await self.confirm(early, "personnel")).status_code, 422)

    async def test_a_certificate_still_counts_on_its_last_day(self):
        await self.confirmed(certificate("2099-01-08"))
        self.assertTrue((await self.analysis(self.tender()))[1]["personnel"]["proofs"][0]["usable"])

    async def test_a_tender_without_a_closing_day_cannot_use_any_proof(self):
        endpoint = self.tender(None)
        await self.confirmed(report(2097, 9_000_000_000))
        revenue = (await self.analysis(endpoint))[1]["revenue"]
        self.assertEqual((revenue["state"], revenue["proofs"][0]["usable"]), ("missing_profile", False))
        self.assertIn("ngày đóng thầu", revenue["gap"])

    async def test_what_the_tender_does_not_state_is_left_to_a_person_and_said_so(self):
        # The conditions are only in a document, so neither the years nor the values can be compared here. The table of
        # positions also mentions similar contracts, which must not be taken for a threshold.
        endpoint = self.tender(form="Doanh thu bình quân hằng năm theo Chương III.",
                               people=PEOPLE + "\nTable[1].major: Đã phụ trách ít nhất 01 hợp đồng tương tự")
        await self.client.put(ROOT + "/profile", json={"revenue_vnd": 1, "similar_vnd": 1})
        await self.confirmed(report(2097, 9_000_000_000))
        await self.confirmed(report(2090, 9_000_000_000))
        await self.confirmed(contract("2096-06-30", 9_000_000_000))
        rows = (await self.analysis(endpoint))[1]
        self.assertEqual([(rows[key]["state"], rows[key]["provided_by"]) for key in ("revenue", "contract")],
                         [("review", "profile")] * 2)
        counted, other = rows["revenue"]["proofs"]
        self.assertEqual((counted["usable"], other["usable"]), (True, False))
        self.assertEqual({counted["reason"], other["reason"]},
                         {"Chưa đọc được số năm gói yêu cầu, tạm tính 2095, 2096, 2097."})
        self.assertEqual([proof["reason"] for proof in rows["contract"]["proofs"]],
                         ["Cần xem giá trị, thời gian và loại việc."])

    async def test_an_assumed_number_of_years_is_named_next_to_what_is_missing(self):
        endpoint = self.tender(form="averageRevenue.totalRevenueMin: 4348000000")
        revenue = (await self.analysis(endpoint))[1]["revenue"]
        self.assertEqual(revenue["state"], "missing_profile")
        self.assertIn("2095, 2096, 2097", revenue["gap"])
        self.assertIn("tạm tính", revenue["gap"])

    async def test_a_decision_is_reviewed_again_only_when_its_own_proof_changes(self):
        endpoint = self.tender()
        proof = await self.confirmed(certificate("2099-06-30"))
        result, rows = await self.analysis(endpoint)
        body = {"fingerprint": result["fingerprint"], "revision": "", "decision": "review", "note": "Đủ nhân sự."}
        self.assertEqual((await self.client.put(endpoint + "/review?saved_only=true", json=body)).status_code, 200)

        async def flagged():
            case = (await self.client.get(ROOT + "/cases")).json()["items"][0]
            return (await self.analysis(endpoint))[0]["stale"], case["profile_changed"]

        await self.confirmed(contract("2094-05-20", 1, "Không liên quan"))
        self.assertEqual(await flagged(), (False, False))
        added = await self.confirmed(certificate("2099-06-30", "Chứng chỉ thứ hai"))
        self.assertEqual(await flagged(), (True, True))
        await self.mark(added, status="retired")
        self.assertEqual(await flagged(), (False, False))
        await self.mark(proof, status="retired")
        self.assertEqual(await flagged(), (True, True))

        with procurement.catalog_db() as conn:
            payload = json.loads(conn.execute("SELECT payload FROM bid_review_history").fetchone()["payload"])
        kept = next(row for row in payload["basis"]["requirements"] if row["key"] == "personnel")["proofs"]
        self.assertEqual([(item["id"], item["file_path"]) for item in kept], [(proof["id"], proof["file_path"])])
        with self.assertRaises(ValueError):
            bid_workspace.save_requirement_check("IB2600000009", "00", "personnel", result["base_fingerprint"], "Đã xem", "",
                                                 result["profile_revision"], rows["personnel"]["proofs"])


if __name__ == "__main__":
    unittest.main()
