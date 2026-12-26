import io
import json
import shutil
import subprocess
import sys
import threading
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import httpx

import bid_workspace
import engine
import fetch_public_tenders
import procurement
import read_documents
from main import app
from procurement_decision import decision_fields

# Longer than the limit under which a page counts as a scan.
PARAGRAPH = ("Nhà thầu phải nộp cùng hồ sơ dự thầu các tài liệu để chứng minh sự phù hợp của hàng hóa\n"
             "với yêu cầu về kỹ thuật nêu tại chương này của hồ sơ mời thầu.")
# What e-GP prints on a signed file, here for a buyer with a long name.
STAMP = ("Nội dung được ký số bởi:\nTên đơn vị: BAN QUẢN LÝ DỰ ÁN ĐẦU TƯ XÂY DỰNG HẠ TẦNG VÀ CÔNG NGHỆ THÔNG TIN\n"
         "Mã số thuế: 0100000000\nThời gian ký: 24-12-2026 23:05:59")


def sample_pdf(path, pages):
    """Write a PDF with the given page texts. An empty text makes a page without a text layer."""
    letters = sorted(set("".join(pages)) - {"\n"})
    codes = {letter: f"{number:02X}" for number, letter in enumerate(letters, 1)}
    names = "\n".join(f"1 beginbfchar <{codes[letter]}> <{ord(letter):04X}> endbfchar" for letter in letters)
    streams = ["/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /Test def /CMapType 2 def\n"
               f"1 begincodespacerange <00> <FF> endcodespacerange\n{names}\nendcmap end end"]
    for text in pages:
        lines = " T* ".join(f"<{''.join(codes[letter] for letter in line)}> Tj" for line in text.split("\n") if line)
        streams.append(f"BT /F1 11 Tf 14 TL 40 780 Td {lines} ET" if lines else "")
    count = len(pages)
    kids = " ".join(f"{4 + 2 * index} 0 R" for index in range(count))
    objects = ["<< /Type /Catalog /Pages 2 0 R >>",
               f"<< /Type /Pages /Count {count} /Kids [{kids}] /MediaBox [0 0 595 842] "
               "/Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica /ToUnicode 3 0 R "
               f"/FirstChar 1 /LastChar {len(letters)} /Widths [{'500 ' * len(letters)}] >> >> >> >>"]
    for index, stream in enumerate(streams):
        if index:
            objects.append(f"<< /Type /Page /Parent 2 0 R /Contents {3 + 2 * index} 0 R >>")
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    body, offsets = "%PDF-1.4\n", []
    for number, content in enumerate(objects, 1):
        offsets.append(len(body))
        body += f"{number} 0 obj\n{content}\nendobj\n"
    table = "".join(f"{offset:010d} 00000 n \n" for offset in offsets)
    path.write_bytes(f"{body}xref\n0 {len(objects) + 1}\n0000000000 65535 f \n{table}"
                     f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{len(body)}\n%%EOF\n".encode("ascii"))
    return path


def saved_notice(*files, code="IB2600000001", closes="2099-12-31T09:00:00", **raw):
    """A catalogued tender with the given stored files, as the analysis sees it."""
    row = {"code": code, "name": "Gói thử", "published_on": "2026-12-26", "sector": "Hàng hóa",
           "source_url": None, "raw": {"priceUnit": "VND", "closeDate": closes, **raw}}
    with procurement.catalog_db() as conn:
        procurement.save_notice(conn, row, "00")
        for number, name in enumerate(files):
            procurement.save_material(conn, row["code"], "00", f"attachment:{number}", "Chương V.pdf", path=f"collections/{name}")
    return procurement.notice_detail(row["code"], "00", saved_only=True)


def run_batch(*options):
    """Run the batch reader as a separate process would and return what it prints."""
    bid_workspace.read_saved.cache_clear()
    with patch.object(sys, "argv", ["read_documents.py", *options]), redirect_stdout(io.StringIO()) as output:
        read_documents.main()
    return output.getvalue()


def stored_rows(columns):
    with procurement.catalog_db() as conn:
        return [tuple(row) for row in conn.execute(f"SELECT {columns} FROM document_page ORDER BY file_path, position")]


@unittest.skipUnless(shutil.which("pdftotext"), "Cần pdftotext để đọc PDF")
class PdfReadingTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.folder = self.root / "collections"
        self.folder.mkdir()
        for target, name, value in ((procurement, "DB", self.root / "thu.sqlite3"), (procurement, "DATA", self.root),
                                    (bid_workspace, "DATA", self.root), (read_documents, "DATA", self.root)):
            patcher = patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_every_reader_keeps_vietnamese_letters(self):
        path = sample_pdf(self.root / "mau.pdf", [
            "YÊU CẦU VỀ KỸ THUẬT\n1. Nhà thầu trúng thầu: Công ty Kiểm thử\n"
            "Giá trị bảo đảm dự thầu: 12.500.000 đồng"])
        self.assertIn("YÊU CẦU VỀ KỸ THUẬT", bid_workspace.read_saved(path, 1, 1)[0][1])
        self.assertEqual(decision_fields(path, 1, 1)[0]["value"][:16], "Công ty Kiểm thử")
        self.assertEqual([field["value"] for field in engine.extract(path)], [12500000])

    def test_punctuation_from_ocr_preserves_short_text_layer(self):
        source = bid_workspace.Part("PDF trang 1", "YÊU CẦU VỀ KỸ THUẬT", 1)
        with patch.object(bid_workspace, "ocr_page", return_value='% # "%'):
            kept = bid_workspace.recognize(self.root / "short.pdf", source, 5)
        self.assertEqual((kept.text, kept.location), (source.text, source.location))
        self.assertFalse(bid_workspace.needs_ocr(kept))

    def test_a_long_pdf_is_read_to_its_last_page(self):
        path = sample_pdf(self.root / "dai.pdf", [f"{PARAGRAPH}\nTrang số {page}" for page in range(1, 46)])
        parts = bid_workspace.read_saved(path, 1, 1)
        self.assertEqual([part.page for part in parts], list(range(1, 46)))
        self.assertEqual(parts[-1].location, "PDF trang 45")
        self.assertIn("Trang số 45", parts[-1].text)

    def test_a_web_request_recognizes_two_scanned_pages_and_a_batch_run_all_of_them(self):
        path = sample_pdf(self.root / "scan.pdf", ["", "Ký số bởi: Đơn vị A", PARAGRAPH, "", ""])
        with patch.object(bid_workspace, "ocr_page", side_effect=lambda _, page, timeout: "" if page == 5 else f"Ảnh {page}") as ocr:
            request = bid_workspace.read_saved(path, 1, 1)
            batch = bid_workspace.read_saved(path, 1, 1, ocr_pages=None)
        self.assertEqual([(part.location, part.method) for part in request], [
            ("OCR trang 1", "ocr"), ("OCR trang 2", "ocr"), ("PDF trang 3", "text"), ("PDF trang 4", "text"), ("PDF trang 5", "text")])
        self.assertEqual([part.page for part in request if bid_workspace.needs_ocr(part)], [4, 5])
        self.assertEqual([part.text for part in batch if part.method == "ocr"], ["Ảnh 1", "Ảnh 2", "Ảnh 4", ""])
        # A page that is blank even after OCR is done, so nobody is asked to scan it again.
        self.assertFalse(any(map(bid_workspace.needs_ocr, batch)))
        self.assertEqual(ocr.call_count, 2 + 4)

    def test_scanned_pages_are_recognized_together_and_keep_their_order(self):
        path = sample_pdf(self.root / "scan.pdf", ["", PARAGRAPH, "", "", ""])
        together = threading.Barrier(4, timeout=5)

        def recognize(_, page, timeout):
            together.wait()  # Breaks unless four pages are being read at the same moment.
            if page == 4:
                raise subprocess.TimeoutExpired("tesseract", timeout)
            return f"Ảnh {page}"

        with patch.object(bid_workspace, "ocr_page", side_effect=recognize):
            parts = bid_workspace.read_saved(path, 1, 1, ocr_pages=None)
        self.assertEqual([(part.page, part.location) for part in parts], [
            (1, "OCR trang 1"), (2, "PDF trang 2"), (3, "OCR trang 3"), (4, "PDF trang 4"), (5, "OCR trang 5")])
        self.assertEqual([part.text for part in parts if part.method == "ocr"], ["Ảnh 1", "Ảnh 3", "Ảnh 5"])
        self.assertEqual([part.page for part in parts if bid_workspace.needs_ocr(part)], [4])

    def test_pages_that_could_not_be_read_are_named(self):
        sample_pdf(self.folder / "scan.pdf", [PARAGRAPH, "", "", PARAGRAPH, STAMP])
        with patch.object(bid_workspace, "ocr_page", side_effect=FileNotFoundError):
            blocks, notes = bid_workspace.source_blocks(saved_notice("scan.pdf"))
        self.assertEqual([(page, location) for _, page, location, _ in blocks],
                         [(1, "PDF trang 1"), (4, "PDF trang 4"), (5, "PDF trang 5")])
        self.assertEqual(notes, ["Chương V.pdf · trang 2–3, 5 không có hoặc rất ít chữ, cần OCR"])

    def test_text_is_stored_by_page_and_then_used_without_opening_the_file(self):
        sample_pdf(self.folder / "dai.pdf", [f"{PARAGRAPH}\nTrang số {page}" for page in range(1, 4)])
        notice = saved_notice("dai.pdf")
        direct = bid_workspace.source_blocks(notice)
        with procurement.catalog_db() as conn:
            tables = {name for (name,) in conn.execute("SELECT name FROM sqlite_master")}
        self.assertNotIn("document_page", tables, "Mở trang phân tích không được sửa database dùng chung")
        run_batch()
        self.assertEqual(stored_rows("file_path, page, location, method"),
                         [("collections/dai.pdf", page, f"PDF trang {page}", "text") for page in (1, 2, 3)])
        with patch.object(bid_workspace, "read_saved", side_effect=AssertionError("Đã đọc lại tệp")):
            self.assertEqual(bid_workspace.source_blocks(notice), direct)

    def test_a_second_run_only_returns_to_files_with_unread_pages(self):
        sample_pdf(self.folder / "du-chu.pdf", [PARAGRAPH])
        sample_pdf(self.folder / "scan.pdf", ["", "", ""])
        saved_notice("du-chu.pdf", "scan.pdf")
        with patch.object(bid_workspace, "ocr_page", side_effect=FileNotFoundError):
            self.assertIn("2 tệp, 4 trang: 1 trang có sẵn chữ, 0 trang OCR, 3 trang cần OCR", run_batch())
        with (patch.object(bid_workspace, "ocr_page", return_value="Chữ trong ảnh"),
              patch.object(read_documents, "read_saved", wraps=bid_workspace.read_saved) as read):
            self.assertIn("2 tệp, 4 trang: 1 trang có sẵn chữ, 3 trang OCR, 0 trang cần OCR", run_batch())
        self.assertEqual([call.args[0].name for call in read.call_args_list], ["scan.pdf"])
        self.assertEqual(stored_rows("content, method")[1:], [("Chữ trong ảnh", "ocr")] * 3)

    def test_a_damaged_file_does_not_stop_the_run(self):
        (self.folder / "a-hong.docx").write_bytes(b"PK hong")
        sample_pdf(self.folder / "b-tot.pdf", [PARAGRAPH])
        saved_notice("a-hong.docx", "b-tot.pdf")
        output = run_batch()
        self.assertIn("Đang đọc tệp 2/2", output)
        self.assertIn("a-hong.docx", output)
        self.assertEqual(stored_rows("file_path"), [("collections/b-tot.pdf",)])

    def test_report_shows_what_was_found_in_each_open_tender(self):
        sample_pdf(self.folder / "scan.pdf", ["", ""])
        saved_notice("scan.pdf", code="IB2600000001", closes="2099-01-15T09:00:00")
        saved_notice("scan.pdf", code="IB2600000002", closes="2099-01-07T09:00:00")
        saved_notice("scan.pdf", code="IB2600000003")
        saved_notice("scan.pdf", code="IB2600000004", hasAward=True)
        with procurement.catalog_db() as conn:
            procurement.save_material(conn, "IB2600000001", "00", "section:a", "Tiêu chuẩn đánh giá",
                                      content={"noiDung": "averageRevenue.totalRevenueMin: 4348000000"})
            procurement.save_material(conn, "IB2600000001", "00", "section:b", "Nhân sự chủ chốt",
                                      content={"noiDung": "isPersonnel: 0"})
        with patch.object(bid_workspace, "ocr_page", side_effect=FileNotFoundError):
            report = run_batch("--open-on", "2099-01-08")
        self.assertIn("4 gói có tài liệu, trong đó 3 gói chưa có kết quả.", report)
        self.assertIn("Còn nhận hồ sơ ngày 08/01/2099: 2 gói, 1 gói đọc được điều kiện.", report)
        self.assertRegex(report, r"IB2600000001 +15/01/2099 +có số +thiếu +không cần +thiếu +thiếu")
        self.assertIn("Chương V.pdf · trang 1–2", report)
        self.assertNotIn("IB2600000002", report)
        self.assertNotIn("IB2600000004", report)

    async def test_document_text_is_served_by_page_with_its_source(self):
        sample_pdf(self.folder / "scan.pdf", [PARAGRAPH, ""])
        saved_notice("scan.pdf")
        with procurement.catalog_db() as conn:
            procurement.save_material(conn, "IB2600000001", "00", "section:a", "Tiêu chuẩn đánh giá",
                                      content={"trang": 1, "noiDung": "isPersonnel: 0"})
        root = "/api/bid-workspace/IB2600000001/00/pages"
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            with patch.object(bid_workspace, "ocr_page", side_effect=FileNotFoundError):
                result = (await client.get(root, params={"saved_only": "true"})).json()
            self.assertEqual((await client.get(root.replace("0001", "0009"))).status_code, 404)
            self.assertEqual([(item["label"], item["page"], item["location"]) for item in result["items"]],
                             [("Chương V.pdf", 1, "PDF trang 1"), ("Tiêu chuẩn đánh giá", 1, "Webform")])
            self.assertEqual(result["items"][0]["text"].split(), PARAGRAPH.split())
            self.assertTrue(result["items"][0]["link"].endswith("/file?saved_only=true#page=1"))
            self.assertEqual((await client.get(result["items"][1]["link"])).json()["text"], "isPersonnel: 0")
        self.assertEqual(result["notes"], ["Chương V.pdf · trang 2 không có hoặc rất ít chữ, cần OCR"])


class SampleDownloadTests(unittest.TestCase):
    def test_missing_samples_of_both_lists_are_downloaded(self):
        with TemporaryDirectory() as folder, patch.object(fetch_public_tenders, "DATA", Path(folder)):
            data = Path(folder)
            (data / "public_tenders.json").write_text(json.dumps([
                {"file": "co-san.pdf", "url": "https://vi-du/1"}, {"file": "thieu.pdf", "url": "https://vi-du/2"}]))
            (data / "sources.json").write_text(json.dumps({"development": {"file": "lang-son.pdf", "url": "https://vi-du/3"}}))
            (data / "co-san.pdf").write_bytes(b"%PDF-1.4 cu")
            with patch.object(fetch_public_tenders, "urlopen", side_effect=lambda *_, **__: io.BytesIO(b"%PDF-1.4 moi")) as request:
                fetch_public_tenders.main()
            self.assertEqual([call.args[0] for call in request.call_args_list], ["https://vi-du/2", "https://vi-du/3"])
            self.assertEqual((data / "co-san.pdf").read_bytes(), b"%PDF-1.4 cu")


if __name__ == "__main__":
    unittest.main()
