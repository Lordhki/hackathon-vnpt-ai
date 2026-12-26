"""Local, evidence-linked workflow for a bidding team."""

import hashlib
import json
import os
import re
import subprocess
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from math import isfinite
from statistics import quantiles
from functools import lru_cache
from tempfile import TemporaryDirectory
from typing import NamedTuple
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile
from urllib.parse import quote
from zoneinfo import ZoneInfo

import bid_proof
from procurement import DATA, catalog_db, collection_file, list_notices, notice_detail, notice_material

VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")
PROFILE_DEFAULT = {"name": "", "focus": "", "revenue_vnd": None, "similar_vnd": None, "personnel": "", "documents": ""}
TOPICS = {
    "revenue": "Doanh thu bình quân",
    "contract": "Hợp đồng tương tự",
    "personnel": "Nhân sự chủ chốt",
    "security": "Bảo đảm dự thầu",
    "technical": "Yêu cầu kỹ thuật",
    "documents": "Tài liệu và biểu mẫu",
}
# The source publishes these codes without a legend. In the saved forms, 0 comes without a personnel table
# and 1 comes with one, so 0 is shown as "not required" and a reviewer still has to confirm it.
SWITCHED_OFF = {"personnel": "isPersonnel: 0"}
# A person may confirm a condition only after leaving these states.
UNPROVEN = ("below", "declared", "missing_profile")
TIMEOUT = 8
READ_TIMEOUT = 30
SCAN_LETTERS = 100
# Scanned pages read at the same time. Each one keeps a single core busy, so the computer stays usable.
OCR_WORKERS = 4
# e-GP prints this on every signed file, so it does not mean that the page itself has readable text.
SIGNATURE = re.compile(r"Nội dung được ký số bởi:.{0,400}?Thời gian ký:[\d\s:-]*", re.S)
UNREADABLE = (OSError, subprocess.SubprocessError, BadZipFile, KeyError, ValueError, ElementTree.ParseError)
OFFICE_ENTRY_LIMIT = 4 * 1024 * 1024
MAX_UPLOAD = 12 * 1024 * 1024
DEMO_REVIEWER = "Người duyệt nội bộ (demo)"
SYNONYMS = (
    ("cntt", "cong nghe thong tin", "tin hoc", "phan mem", "may chu", "may tinh", "ha tang so"),
    ("van chuyen", "logistics", "van tai", "giao nhan"),
    ("y te", "benh vien", "thiet bi y te", "vat tu y te", "duoc pham"),
    ("xay lap", "thi cong", "xay dung", "cong trinh"),
    ("moi truong", "chat thai", "thu gom", "xu ly rac"),
)


def folded(text):
    return "".join(c for c in unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
                   if not unicodedata.combining(c))


def rank_matches(query, title, context):
    query = folded(query).strip()
    if not query:
        return []
    title = folded(title)
    context = folded(context)
    matches = []
    if query in title:
        matches.append("Cụm từ trùng tên gói")
    tokens = re.findall(r"[a-z0-9]+", query)
    if tokens and all(token in f"{title} {context}" for token in tokens):
        matches.append("Khớp từ khóa")
    for aliases in SYNONYMS:
        if any(term in query for term in aliases) and any(term in title for term in aliases):
            matches.append(f"Nhóm liên quan: {aliases[0].upper() if aliases[0] == 'cntt' else aliases[0]}")
    return matches


def workspace_tables(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS bid_team_profile (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)")
    conn.execute("""CREATE TABLE IF NOT EXISTS bid_review (
        code TEXT NOT NULL, version TEXT NOT NULL, fingerprint TEXT NOT NULL,
        decision TEXT NOT NULL, note TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(code, version))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS bid_case (
        code TEXT NOT NULL, version TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(code, version))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS bid_task (
        code TEXT NOT NULL, version TEXT NOT NULL, requirement TEXT NOT NULL,
        owner TEXT NOT NULL, due_on TEXT, done INTEGER NOT NULL,
        revision INTEGER NOT NULL, PRIMARY KEY(code, version, requirement))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS bid_requirement_check (
        code TEXT NOT NULL, version TEXT NOT NULL, requirement TEXT NOT NULL,
        fingerprint TEXT NOT NULL, note TEXT NOT NULL, PRIMARY KEY(code, version, requirement))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS bid_review_history (
        code TEXT NOT NULL, version TEXT NOT NULL, reviewed_at TEXT NOT NULL,
        reviewer TEXT NOT NULL, payload TEXT NOT NULL)""")


def fingerprint_for(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def read_profile(conn):
    row = conn.execute("SELECT payload FROM bid_team_profile WHERE id=1").fetchone()
    return {**PROFILE_DEFAULT, **(json.loads(row["payload"]) if row else {})}


def profile():
    with catalog_db() as conn:
        workspace_tables(conn)
        value = read_profile(conn)
    return {**value, "revision": fingerprint_for(value)}


def save_profile(payload, expected=None):
    with catalog_db() as conn:
        workspace_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        if expected is not None and expected != fingerprint_for(read_profile(conn)):
            raise ValueError("Hồ sơ năng lực đã được cập nhật. Tải lại trước khi lưu.")
        conn.execute("INSERT OR REPLACE INTO bid_team_profile(id, payload) VALUES (1, ?)",
                     (json.dumps(payload, ensure_ascii=False),))
    return {**payload, "revision": fingerprint_for(payload)}


def persisted_review(code, version):
    with catalog_db() as conn:
        workspace_tables(conn)
        row = conn.execute("SELECT * FROM bid_review WHERE code=? AND version=?", (code, version)).fetchone()
    return review_result(row)


def review_result(row):
    if row is None:
        return None
    value = dict(row)
    return {**value, "revision": fingerprint_for(value), "reviewer": DEMO_REVIEWER}


def save_review(code, version, fingerprint, decision, note, *, expected=None, checked=False, snapshot=None):
    with catalog_db() as conn:
        workspace_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        current = review_result(conn.execute("SELECT * FROM bid_review WHERE code=? AND version=?", (code, version)).fetchone())
        if checked and (current["revision"] if current else "") != expected:
            raise ValueError("Quyết định đã được cập nhật. Tải lại trước khi lưu.")
        if snapshot and snapshot["profile_revision"] != fingerprint_for(read_profile(conn)):
            raise ValueError("Hồ sơ năng lực đã được cập nhật. Tải lại trước khi lưu.")
        if snapshot and any(bid_proof.moved(conn, row["proofs"]) for row in snapshot["requirements"]):
            raise ValueError("Minh chứng đã được cập nhật. Tải lại trước khi lưu.")
        if snapshot:
            checks = dict(conn.execute("""SELECT requirement, note FROM bid_requirement_check
                WHERE code=? AND version=? AND fingerprint=?""",
                (code, version, snapshot["base_fingerprint"])).fetchall())
            if fingerprint_for([snapshot["base_fingerprint"], checks]) != fingerprint:
                raise ValueError("Xác nhận điều kiện đã thay đổi. Tải lại trước khi lưu.")
        if current and (current["fingerprint"], current["decision"], current["note"]) == (fingerprint, decision, note):
            return current
        stamp = datetime.now(VIETNAM).isoformat(timespec="microseconds")
        if current and not conn.execute(
            "SELECT 1 FROM bid_review_history WHERE code=? AND version=? AND reviewed_at=?",
            (code, version, current["updated_at"]),
        ).fetchone():
            conn.execute("INSERT INTO bid_review_history VALUES (?, ?, ?, ?, ?)",
                         (code, version, current["updated_at"], "Quyết định nguyên mẫu", json.dumps(current, ensure_ascii=False)))
        conn.execute("""INSERT OR REPLACE INTO bid_review(code, version, fingerprint, decision, note, updated_at)
                      VALUES (?, ?, ?, ?, ?, ?)""", (code, version, fingerprint, decision, note, stamp))
        saved = review_result(conn.execute("SELECT * FROM bid_review WHERE code=? AND version=?", (code, version)).fetchone())
        conn.execute("INSERT INTO bid_review_history VALUES (?, ?, ?, ?, ?)",
                     (code, version, stamp, DEMO_REVIEWER, json.dumps({"review": saved, "basis": snapshot}, ensure_ascii=False)))
    return saved


def add_case(code, version):
    with catalog_db() as conn:
        workspace_tables(conn)
        conn.execute("INSERT OR IGNORE INTO bid_case(code, version) VALUES (?, ?)", (code, version))


def proofs_changed(requirements, proofs, closing):
    """Whether a saved decision would now rest on other proof. Decisions from before there was any proof are left alone."""
    return any(bid_proof.used(row["proofs"]) != bid_proof.used(bid_proof.matched(row["key"], proofs, row["need"], closing))
               for row in requirements if row.get("need") is not None)


def case_queue():
    with catalog_db() as conn:
        workspace_tables(conn)
        team_revision = fingerprint_for(read_profile(conn))
        rows = conn.execute("""SELECT tracked.code, tracked.version, r.decision
            , json_extract(h.payload, '$.basis.profile_revision') AS reviewed_profile
            , json_extract(h.payload, '$.basis.requirements') AS reviewed_requirements
            FROM (SELECT code, version FROM bid_case UNION SELECT code, version FROM bid_review) tracked
            LEFT JOIN bid_review r USING (code, version)
            LEFT JOIN bid_review_history h ON (h.code, h.version, h.reviewed_at) = (r.code, r.version, r.updated_at)
            ORDER BY tracked.code, tracked.version""").fetchall()
        tasks = conn.execute("""SELECT * FROM bid_task ORDER BY due_on IS NULL, due_on, requirement""").fetchall()
    proofs = bid_proof.listed()
    by_case = {}
    for task in tasks:
        by_case.setdefault((task["code"], task["version"]), []).append(dict(task))
    items = []
    for row in rows:
        code, version = row["code"], row["version"]
        notice = notice_detail(code, version, saved_only=True)
        if notice:
            items.append({"code": code, "version": version, "decision": row["decision"],
                          "name": notice["name"], "closes_at": notice["closes_at"],
                          "budget": notice.get("price") if notice.get("price_unit") == "VND" else None,
                          "profile_changed": bool(row["decision"] and (
                              row["reviewed_profile"] != team_revision
                              or proofs_changed(json.loads(row["reviewed_requirements"] or "[]"), proofs, closing_day(notice)))),
                          "newer_saved": notice["saved_versions"][0]["version"] != version,
                          "tasks": by_case.get((code, version), [])})
    return {"items": items, "today": datetime.now(VIETNAM).date().isoformat()}


def case_tasks(code, version):
    with catalog_db() as conn:
        workspace_tables(conn)
        return [dict(row) for row in conn.execute("SELECT * FROM bid_task WHERE code=? AND version=? ORDER BY due_on IS NULL, due_on, requirement", (code, version))]


def review_history(code, version):
    with catalog_db() as conn:
        workspace_tables(conn)
        rows = conn.execute("""SELECT reviewed_at, reviewer, payload FROM bid_review_history
            WHERE code=? AND version=? ORDER BY reviewed_at DESC""", (code, version)).fetchall()
    history = []
    for row in rows:
        payload = json.loads(row["payload"])
        review = payload.get("review", payload)
        history.append({"updated_at": row["reviewed_at"], "reviewer": row["reviewer"],
                        "decision": review["decision"], "note": review["note"]})
    return history


def save_task(code, version, requirement, owner, due_on, done, revision):
    with catalog_db() as conn:
        workspace_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        key = (code, version, requirement)
        params = (owner, due_on, int(done))
        query = "SELECT * FROM bid_task WHERE code=? AND version=? AND requirement=?"
        current = conn.execute(query, key).fetchone()
        if current and tuple(current[field] for field in ("owner", "due_on", "done")) == params:
            return dict(current)
        if (current["revision"] if current else 0) != revision:
            raise ValueError("Việc đã được cập nhật. Tải lại trước khi lưu.")
        conn.execute("INSERT OR IGNORE INTO bid_case(code, version) VALUES (?, ?)", (code, version))
        conn.execute("INSERT OR REPLACE INTO bid_task VALUES (?, ?, ?, ?, ?, ?, ?)", (*key, *params, revision + 1))
        return dict(conn.execute(query, key).fetchone())


def requirement_checks(code, version, fingerprint):
    with catalog_db() as conn:
        workspace_tables(conn)
        return dict(conn.execute("""SELECT requirement, note FROM bid_requirement_check
            WHERE code=? AND version=? AND fingerprint=?""", (code, version, fingerprint)).fetchall())


def save_requirement_check(code, version, key, fingerprint, note, expected, team_revision, proofs=()):
    with catalog_db() as conn:
        workspace_tables(conn)
        conn.execute("BEGIN IMMEDIATE")
        current = conn.execute("""SELECT note FROM bid_requirement_check
            WHERE code=? AND version=? AND requirement=? AND fingerprint=?""",
            (code, version, key, fingerprint)).fetchone()
        if (current["note"] if current else "") != expected or fingerprint_for(read_profile(conn)) != team_revision \
                or bid_proof.moved(conn, proofs):
            raise ValueError("Căn cứ đã thay đổi. Tải lại trước khi lưu xác nhận.")
        conn.execute("INSERT OR REPLACE INTO bid_requirement_check VALUES (?, ?, ?, ?, ?)",
                     (code, version, key, fingerprint, note))


def discoveries(query, recent=True, scope="all"):
    today = datetime.now(VIETNAM).date()
    first = today - timedelta(days=6)
    args = {"published_from": first, "published_to": today} if recent else {}
    if re.fullmatch(r"(?:IB|DC)\d{10}", query, re.I):
        args["q"] = query
    first_page = list_notices(100, 0, **args)
    rows = first_page["items"]
    # Bound interactive search while exposing the scope of the index.
    for offset in range(100, min(first_page["total"], 1000), 100):
        rows.extend(list_notices(100, offset, **args)["items"])
    matched = []
    seen = set()
    for row in rows:
        if row["code"] in seen:
            continue
        seen.add(row["code"])
        matches = rank_matches(query, row["name"], " ".join(str(row.get(key) or "") for key in
                                                               ("code", "sector", "province", "investor_name", "procuring_entity")))
        if query.strip() and not matches:
            continue
        matched.append({
            **{key: row[key] for key in ("code", "version", "name", "sector", "province",
                                         "price", "price_unit", "published_on", "closes_at", "has_award",
                                         "files_saved", "sections_saved")},
            "reasons": matches, "eligibility": opening_status(row),
        })
    open_items = [row for row in matched if row["eligibility"] == "open"]
    with_material = [row for row in open_items if row["sections_saved"] or row["files_saved"]]
    scoped_items = {"all": matched, "open": open_items, "materials": with_material}
    scored = scoped_items[scope]
    scored.sort(key=lambda row: (len(row["reasons"]), row["eligibility"] == "open", row["sections_saved"] > 0, row["files_saved"] > 0,
                                 row["published_on"]), reverse=True)
    return {"items": scored[:24], "matched": len(scored), "searched": len(seen),
            "facets": {key: len(items) for key, items in scoped_items.items()},
            "available_versions": first_page["total"], "from": first.isoformat() if recent else None,
            "to": today.isoformat(), "limited": first_page["total"] > len(rows)}


def xml_entry(archive, name):
    info = archive.getinfo(name)
    if info.file_size > OFFICE_ENTRY_LIMIT:
        raise ValueError("Thành phần Office quá lớn")
    return ElementTree.fromstring(archive.read(info))


def node_name(node):
    return node.tag.rsplit("}", 1)[-1]


def cell_text(node):
    return " ".join(part.text for part in node.iter() if node_name(part) in ("t", "v") and part.text)


def markdown_row(cells):
    return "| " + " | ".join(cell.replace("|", "\\|").replace("\n", " ") for cell in cells) + " |"


def markdown_table(rows):
    if not rows:
        return ""
    width = max(map(len, rows))
    expanded = [row + [""] * (width - len(row)) for row in rows]
    return "\n".join(map(markdown_row, [expanded[0], ["---"] * width, *expanded[1:]]))


def office_blocks(path):
    with ZipFile(path) as archive:
        if path.suffix == ".docx":
            document = xml_entry(archive, "word/document.xml")
            body = next(node for node in document if node_name(node) == "body")
            blocks = []
            for node in body:
                if node_name(node) == "tbl":
                    rows = [[cell_text(cell) for cell in row if node_name(cell) == "tc"]
                            for row in node if node_name(row) == "tr"]
                    blocks.append(markdown_table(rows))
                elif node_name(node) == "p":
                    blocks.append(cell_text(node))
            return [("Nội dung Word", "\n".join(blocks))]
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            shared = [cell_text(item) for item in xml_entry(archive, "xl/sharedStrings.xml")]
        result = []
        for name in sorted(n for n in archive.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))[:12]:
            sheet = xml_entry(archive, name)
            rows = []
            for row in sheet.iter():
                if node_name(row) != "row":
                    continue
                values = []
                for cell in row:
                    value = cell_text(cell)
                    if cell.get("t") == "s" and value.isdecimal() and int(value) < len(shared):
                        value = shared[int(value)]
                    values.append(f"{cell.get('r', '')} {value}".strip())
                rows.append(values)
                if len(rows) >= 150:
                    break
            result.append((Path(name).stem, markdown_table(rows)))
        return result


class Part(NamedTuple):
    """One readable piece of a saved file: a PDF page, a Word body or an Excel sheet."""
    location: str
    text: str
    page: int | None = None
    method: str = "text"


def needs_ocr(part):
    """A scanned page has no text besides a page number or a digital signature stamp."""
    return (part.page is not None and part.method != "ocr"
            and len("".join(SIGNATURE.sub("", part.text).split())) < SCAN_LETTERS)


def page_ranges(pages):
    ranges = []
    for page in pages:
        if ranges and page == ranges[-1][1] + 1:
            ranges[-1][1] = page
        else:
            ranges.append([page, page])
    return ", ".join(str(first) if first == last else f"{first}–{last}" for first, last in ranges)


def ocr_page(path, page, timeout=TIMEOUT):
    model_dir = DATA / "sourcing" / "tessdata"
    language = ["--tessdata-dir", str(model_dir)] if (model_dir / "vie.traineddata").is_file() else []
    with TemporaryDirectory(prefix="bidsphere-ocr-") as temp:
        png = Path(temp) / "page"
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "150", "-singlefile",
                        "-png", str(path), str(png)], capture_output=True, check=True, timeout=timeout)
        process = subprocess.run(["tesseract", str(png.with_suffix(".png")), "stdout", "-l", "vie",
                                  *language], capture_output=True, check=True, timeout=timeout,
                                 env={**os.environ, "OMP_THREAD_LIMIT": "1"})
        return process.stdout.decode("utf-8", "replace")


def recognize(path, part, timeout):
    """Read a scanned page from its image. It stays as it was when a tool is missing or fails."""
    try:
        text = ocr_page(path, part.page, timeout)
    except (OSError, subprocess.SubprocessError):
        return part
    # A short text layer can be valid even when the image only yields punctuation.
    if not any(char.isalnum() for char in text):
        return part._replace(method="ocr")
    return Part(f"OCR trang {part.page}", text, part.page, "ocr")


@lru_cache(maxsize=64)
def read_saved(path, modified_ns, size, ocr_pages=2, ocr_timeout=TIMEOUT):
    """Read a saved file to the end. OCR is slow, so a web request only tries the first two pages."""
    if path.suffix != ".pdf":
        return [Part(*block) for block in office_blocks(path)]
    process = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-eol", "unix", str(path), "-"],
        capture_output=True, check=True, timeout=READ_TIMEOUT,
    )
    pages = process.stdout.decode("utf-8", "replace").split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    parts = [Part(f"PDF trang {page}", text, page) for page, text in enumerate(pages, 1)]
    scanned = [part for part in parts if needs_ocr(part) and (ocr_pages is None or part.page <= ocr_pages)]
    with ThreadPoolExecutor(OCR_WORKERS) as pool:
        for part in pool.map(lambda part: recognize(path, part, ocr_timeout), scanned):
            parts[part.page - 1] = part
    return parts


def save_parts(conn, file_path, parts):
    """Keep the text of one file. The table appears with the first batch run, not when a page is opened."""
    conn.execute("""CREATE TABLE IF NOT EXISTS document_page (
        file_path TEXT NOT NULL, position INTEGER NOT NULL, page INTEGER, location TEXT NOT NULL,
        method TEXT NOT NULL CHECK(method IN ('text', 'ocr')), content TEXT NOT NULL,
        PRIMARY KEY(file_path, position))""")
    conn.execute("DELETE FROM document_page WHERE file_path=?", (file_path,))
    conn.executemany("INSERT INTO document_page VALUES (?, ?, ?, ?, ?, ?)",
                     [(file_path, position, part.page, part.location, part.method, part.text)
                      for position, part in enumerate(parts, 1)])


def stored_parts(file_path):
    with catalog_db() as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='document_page'").fetchone():
            return []
        rows = conn.execute("""SELECT location, content, page, method FROM document_page
            WHERE file_path=? ORDER BY position""", (file_path,)).fetchall()
    return [Part(*row) for row in rows]


def source_blocks(notice):
    code, version = notice["code"], notice["version"]
    blocks, notes, seen_paths = [], [], set()
    for material in notice["materials"]:
        if material["is_award_decision"]:
            continue
        key = material["item_key"]
        if not (material["text_saved"] or material["downloaded"]):
            continue
        stored = notice_material(code, version, key, saved_only=notice.get("saved_only", False))
        if stored is None:
            continue
        raw = json.loads(stored["content_json"]) if stored["content_json"] else {}
        text = raw.get("noiDung")
        if isinstance(text, str) and text.strip():
            blocks.append((material, raw.get("trang"), "Webform", text[:80_000]))
        if not stored["file_path"] or stored["file_path"] in seen_paths:
            continue
        path = collection_file(DATA, stored["file_path"])
        if path is None:
            notes.append(f"{material['label']} · bản tệp không còn trên máy")
            continue
        seen_paths.add(stored["file_path"])
        try:
            stat = path.stat()
            parts = stored_parts(stored["file_path"]) or read_saved(path, stat.st_mtime_ns, stat.st_size)
        except UNREADABLE:
            notes.append(f"{material['label']} · chưa đọc được định dạng hoặc vượt giới hạn xử lý")
            continue
        scanned = [part.page for part in parts if needs_ocr(part)]
        if scanned:
            notes.append(f"{material['label']} · trang {page_ranges(scanned)} không có hoặc rất ít chữ, cần OCR")
        elif not any(part.text.strip() for part in parts):
            notes.append(f"{material['label']} · không có chữ đọc được")
        blocks.extend((material, part.page, part.location, part.text[:80_000]) for part in parts if part.text.strip())
    return blocks, notes


def amount(text):
    match = re.search(r"(\d{1,3}(?:[., ]\d{3})+|\d{5,})", text)
    return int(re.sub(r"\D", "", match[1])) if match else None


def material_link(notice, material, page, location):
    base = "/api/procurement/notices/" + "/".join(quote(value, safe="") for value in (
        notice["code"], notice["version"], "materials", material["item_key"]))
    query = "?saved_only=true" if notice.get("saved_only") else ""
    if location == "Webform" or not material["downloaded"]:
        return base + "/content" + query
    return base + "/file" + query + (f"#page={page}" if page else "")


def evidence_items(notice, blocks):
    rules = {
        "revenue": r"averageRevenue\.totalRevenueMin:.*|[^\n]*(?:doanh thu bình quân|doanh thu trung bình)[^\n]*",
        "contract": r"contractExperience\.(?:contractValue|similarProperties):.*|[^\n]*hợp đồng (?:tương tự|có tính chất tương tự)[^\n]*",
        "personnel": r"Table\[\d+\]\.(?:fullName|qty|txtYear|major):.*|[^\n]*nhân sự chủ chốt[^\n]*",
        "security": r"[^\n]*(?:giá trị bảo đảm dự thầu|hiệu lực của bảo đảm dự thầu|bảo đảm dự thầu không hợp lệ)[^\n]*",
        "technical": r"[^\n]*(?:yêu cầu kỹ thuật|tiêu chuẩn kỹ thuật|thông số kỹ thuật)[^\n]*",
        "documents": r"[^\n]*(?:tài liệu chứng minh|bằng cấp nhân sự|biên bản nghiệm thu|hồ sơ chứng minh)[^\n]*",
    }
    output = {topic: [] for topic in TOPICS}

    def add(topic, material, page, location, text):
        output[topic].append({"label": material["label"], "location": location, "page": page, "quote": text,
                              "link": material_link(notice, material, page, location), "item_key": material["item_key"]})

    for material, page, location, content in blocks:
        for topic, pattern in rules.items():
            if topic == "personnel" and material["item_key"].startswith("section:") and "nhân sự" not in material["label"].lower():
                continue
            for match in re.finditer(pattern, content, re.I):
                excerpt = " ".join(match[0].split())[:420]
                if any(row["quote"] == excerpt for row in output[topic]) or len(output[topic]) >= 4:
                    continue
                add(topic, material, page, location, excerpt)
    for material, page, location, content in blocks:
        for topic, line in SWITCHED_OFF.items():
            if not output[topic] and location == "Webform" and line in map(str.strip, content.splitlines()):
                add(topic, material, page, location, line)
    return output


def form_number(blocks, name, low, high):
    """A whole number that the webform states once. None when it is absent, out of range or differs between lots."""
    found = {int(value) for _, _, location, text in blocks if location == "Webform"
             for value in re.findall(rf"^\s*{re.escape(name)}:\s*(\d{{1,4}})\s*$", text, re.M)}
    value = found.pop() if len(found) == 1 else 0
    return value if low <= value <= high else None


def proof_need(key, blocks, closing, minimum):
    """Which proof one tender accepts: the years of the reports, or the first year and the value of a contract.

    Three years are assumed when the form gives no number, and "stated" tells the reader so.
    """
    if key == "revenue":
        count = form_number(blocks, "averageRevenue.revenueYear", 1, 10)
        return {"years": bid_proof.report_years(closing, count or 3) if closing else [], "stated": count is not None}
    if key == "contract":
        return {"since": form_number(blocks, "contractExperience.experienceYear", 1990, 2100), "minimum": minimum}
    return {}


def assess(notice, team):
    blocks, notes = source_blocks(notice)
    evidence = evidence_items(notice, blocks)
    proofs, closing = bid_proof.listed(), closing_day(notice)
    personnel_flags = {line.strip() for _, _, location, text in blocks if location == "Webform"
                       for line in text.splitlines() if line.strip().startswith("isPersonnel:")}
    personnel_conflict = "isPersonnel: 0" in personnel_flags and (
        len(personnel_flags) > 1 or any(s["quote"] != SWITCHED_OFF["personnel"] for s in evidence["personnel"]))
    if personnel_conflict:
        notes.append("Biểu mẫu nhân sự mâu thuẫn, cần đối chiếu lại.")
    requirements = []
    for key, label in TOPICS.items():
        items = evidence[key]
        minimum = None
        field = "revenue_vnd" if key == "revenue" else "similar_vnd" if key == "contract" else None
        if key in ("revenue", "contract") and notice["price_unit"] == "VND":
            prefix = "averageRevenue.totalRevenueMin:" if key == "revenue" else "contractExperience.contractValue:"
            recorded = {amount(row["quote"].split(":", 1)[1]) for row in items if row["quote"].startswith(prefix) and not re.search(r"\b(?:USD|EUR|JPY)\b", row["quote"], re.I)}
            recorded.discard(None)
            if len(recorded) == 1:
                minimum = recorded.pop()
        provided = team.get(field) if field else None
        state = "missing_source" if not items else "review"
        if items and items[0]["quote"] == SWITCHED_OFF.get(key):
            state = "not_required"
        row = {"key": key, "label": label, "state": state, "minimum": minimum, "provided": provided,
               "provided_by": None if provided is None else "profile", "sources": items, "need": None, "proofs": [], "gap": ""}
        if key in bid_proof.NEEDED and state == "review":
            row["need"] = proof_need(key, blocks, closing, minimum)
            row["proofs"] = bid_proof.matched(key, proofs, row["need"], closing)
            # Without a threshold or a table of positions, only a person can tell whether the condition applies.
            positions = key == "personnel" and any(source["quote"].startswith("Table[") for source in items)
            if minimum is not None or positions:
                row.update(bid_proof.verdict(key, row["proofs"], row["need"], minimum, provided))
        if key == "personnel" and personnel_conflict:
            row.update(state="review", conflict=True)
        requirements.append(row)
    profile_revision = team["revision"]
    underlying = [{"key": row["key"], "state": row["state"], "minimum": row["minimum"],
                   "provided": row["provided"], "sources": [
                       {key: source[key] for key in ("item_key", "quote", "location", "page")} for source in row["sources"]
                   ]} for row in requirements]
    for entry, row in zip(underlying, requirements):
        # Added only when present, so decisions saved before the team had any proof keep their fingerprint.
        if bid_proof.used(row["proofs"]):
            entry["proofs"] = bid_proof.used(row["proofs"])
    # A confirmation belongs to one supplier, revision, and extracted set of terms.
    base_fingerprint = fingerprint_for([notice.get("source"), notice["code"], notice["version"], notes,
                                        profile_revision, underlying, [row["need"] for row in requirements],
                                        notice["closes_at"]])
    checks = requirement_checks(notice["code"], notice["version"], base_fingerprint)
    for row in requirements:
        row["confirmation"] = checks.get(row["key"], "")
    fingerprint = fingerprint_for([base_fingerprint, checks])
    saved = persisted_review(notice["code"], notice["version"])
    eligibility = opening_status(notice)
    newer = next(iter(notice.get("saved_versions", ())), {}).get("version")
    newer_saved = bool(newer and newer != notice["version"])
    go_available = bool(eligibility == "open" and not newer_saved and notice["version"] != "unknown"
                        and all(row["confirmation"] and row["sources"] and not row.get("conflict") and row["state"] not in UNPROVEN
                                for row in requirements))
    state = "no_go" if any(row["state"] == "below" for row in requirements) else "review"
    return {"requirements": requirements, "suggestion": state, "fingerprint": fingerprint,
            "base_fingerprint": base_fingerprint, "profile_revision": profile_revision, "eligibility": eligibility,
            "review": saved, "stale": bool(saved and (saved["fingerprint"] != fingerprint or newer_saved)),
            "go_available": go_available, "newer_saved": newer if newer_saved else None,
            "read_blocks": len(blocks), "notes": notes, "official_url": notice.get("official_url"),
            "draft": [{"key": row["key"], "label": row["label"], "source": row["sources"][0] if row["sources"] else None}
                      for row in requirements],
            "price": {"value": notice["price"], "unit": notice["price_unit"],
                      "award": notice.get("award_price"), "award_unit": notice.get("award_price_unit"),
                      "history": pricing_history(notice)}}

def deadline(notice):
    """Closing time with its time zone, or None when the source gives no exact time."""
    value = notice["closes_at"]
    if not value or len(value) <= 10:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=VIETNAM)


def closing_day(notice):
    """Closing date in Vietnam. Unlike deadline(), a source that gives only the date is enough."""
    closes = deadline(notice)
    if closes:
        return closes.astimezone(VIETNAM).date()
    try:
        return date.fromisoformat((notice["closes_at"] or "")[:10])
    except ValueError:
        return None


def opening_status(notice):
    if notice["has_award"] or notice.get("canceled_at"):
        return "closed"
    closes = deadline(notice)
    if closes is None:
        return "unknown"
    return "open" if closes > datetime.now(VIETNAM) else "closed"

def pricing_history(notice):
    """Reference ratios from single-lot results for the same identified organization."""
    investor = notice.get("investor_code")
    buyer = notice.get("procuring_entity_code")
    role = "chủ đầu tư" if investor else "bên mời thầu"
    result = {"count": 0, "minimum_samples": 5, "role": role, "examples": [], "range_vnd": None,
              "reason": None}
    if notice.get("price_unit") != "VND" or notice.get("is_multi_lot") != 0:
        result["reason"] = "Cần giá gói VND và xác nhận gói không chia lô."
        return result
    if not (investor or buyer):
        result["reason"] = "Chưa có mã tổ chức để xác định lịch sử so sánh."
        return result
    budget = finite_amount(notice["price"])
    if not budget:
        result["reason"] = "Chưa có giá gói hợp lệ."
        return result
    field = "$.egp.investorCode" if investor else "$.egp.procuringEntityCode"
    with catalog_db() as conn:
        candidates = conn.execute(
            """SELECT code, version, name, catalog_json FROM procurement_notices
               WHERE source='muasamcong.mof.gov.vn' AND sector=? AND code<>?
               AND json_extract(catalog_json, ?)=?
               AND json_extract(catalog_json, '$.egp.isMultiLot')=0
               ORDER BY json_extract(catalog_json, '$.awardPublishedAt') DESC, version DESC LIMIT 250""",
            (notice["sector"], notice["code"], field, investor or buyer),
        ).fetchall()
    cutoff = datetime.now(VIETNAM).date().isoformat()
    if notice["closes_at"]:
        try:
            cutoff = min(cutoff, datetime.fromisoformat(notice["closes_at"]).date().isoformat())
        except ValueError:
            pass
    lower_date = (datetime.fromisoformat(cutoff) - timedelta(days=730)).date().isoformat()
    samples = {}
    for row in candidates:
        if row["code"] in samples:
            continue
        catalog = json.loads(row["catalog_json"])
        raw = catalog.get("egp", {})
        stamp = catalog.get("awardPublishedAt") or ""
        if not lower_date <= stamp[:10] < cutoff or raw.get("awardCancelDate"):
            continue
        amount_approved = raw.get("bidWinningPrice")
        if isinstance(amount_approved, list):
            amount_approved = amount_approved[0] if len(amount_approved) == 1 else None
        award = finite_amount(amount_approved)
        estimated = finite_amount(catalog.get("price"))
        award_unit = raw.get("bidWinningPriceUnit") or ("VND" if raw.get("isDomestic") == 1 else None)
        if (award is None or not estimated or award_unit != "VND" or catalog.get("priceUnit") != "VND"
                or not budget * .5 <= estimated <= budget * 2):
            continue
        samples[row["code"]] = {"code": row["code"], "version": row["version"], "name": row["name"],
                                 "day": stamp[:10], "ratio": award / estimated}
    result["count"] = len(samples)
    result["examples"] = list(samples.values())[:5]
    if len(samples) >= result["minimum_samples"]:
        lower, _, upper = quantiles([sample["ratio"] for sample in samples.values()], n=4, method="inclusive")
        result["range_vnd"] = [round(budget * lower), round(budget * upper)]
    else:
        result["reason"] = "Chưa đủ kết quả cùng tổ chức, lĩnh vực, phạm vi gói và tiền tệ."
    return result


def finite_amount(value):
    if isinstance(value, bool):
        return None
    try:
        amount = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return amount if isfinite(amount) and 0 <= amount <= 10**15 else None
