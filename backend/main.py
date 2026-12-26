import json
import hashlib
import os
import sqlite3
import subprocess
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

import bid_proof
import bid_workspace
from r2_core import router as core_router
from r2_analysis import router as analysis_router
from r2_ai import router as ai_router
from r2_special import router as special_router
from engine import EVIDENCE, TENDERS, choose, extract
from procurement import catalog_db, collection_file, list_notices, notice_detail, notice_material, save_material

DATA = Path(__file__).resolve().parents[1] / "data"
DOCUMENT_TYPES = {".pdf": b"%PDF-", ".docx": b"PK\x03\x04", ".xlsx": b"PK\x03\x04"}
PROOF_TYPES = {**DOCUMENT_TYPES, ".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}
SHOWN_IN_BROWSER = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
DB = Path(os.environ.get("BIDSPHERE_DB", DATA / "workspace.sqlite3"))
app = FastAPI(title="BidSphere")
for router in (core_router, analysis_router, ai_router, special_router):
    app.include_router(router)


def store():
    conn = sqlite3.connect(DB)
    conn.execute("CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY, status TEXT NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS readings (key TEXT PRIMARY KEY, value INTEGER NOT NULL)")
    return conn


def workspace():
    with closing(store()) as conn:
        statuses = dict(conn.execute("SELECT id, status FROM evidence"))
    evidence = [dict(item, status=statuses.get(item["id"], "verified"),
                     tenders=[t["id"] for t in TENDERS if t["evidence"] == item["id"]])
                for item in EVIDENCE]
    status_by_id = {item["id"]: item["status"] for item in evidence}
    return dict(tenders=[dict(t, status=status_by_id[t["evidence"]]) for t in TENDERS], evidence=evidence)


@app.get("/api/workspace")
def get_workspace():
    return workspace()


class Review(BaseModel):
    status: Literal["verified", "pending", "rejected"]


@app.patch("/api/evidence/{evidence_id}")
def review(evidence_id: str, body: Review):
    if evidence_id not in {item["id"] for item in EVIDENCE}:
        raise HTTPException(404, "Không tìm thấy minh chứng.")
    with closing(store()) as conn, conn:
        conn.execute("INSERT OR REPLACE INTO evidence VALUES (?, ?)", (evidence_id, body.status))
    return workspace()


class Budget(BaseModel):
    hours: int = Field(ge=0, le=10000)
    capital: int = Field(ge=0, le=10000000)


@app.post("/api/portfolio")
def portfolio(budget: Budget):
    tenders = workspace()["tenders"]
    eligible = [t for t in tenders if t["status"] == "verified"]
    result = choose(eligible, budget.hours, budget.capital)
    result["reasons"] = {
        t["id"]: ("Đã chọn" if t["id"] in result["optimal"]["ids"] else
                  "Minh chứng không đáp ứng" if t["status"] == "rejected" else
                  "Chờ xác minh minh chứng" if t["status"] == "pending" else
                  "Vượt giới hạn khi xét riêng" if t["hours"] > budget.hours or t["capital"] > budget.capital else
                  "Tổ hợp khác có tổng giá trị cao hơn hoặc dùng ít nguồn lực hơn")
        for t in tenders
    }
    return result


@app.get("/api/reference-pdf")
def reference_pdf():
    source = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))["development"]
    path = DATA / source["file"]
    if not path.is_file():
        raise HTTPException(404, "Tệp PDF nguồn chưa được tải.")
    return FileResponse(path, media_type="application/pdf")


def public_tenders():
    return json.loads((DATA / "public_tenders.json").read_text(encoding="utf-8"))


@app.get("/api/public-tenders")
def public_catalog():
    return [{key: value for key, value in tender.items() if key != "file"}
            for tender in public_tenders()]


def public_tender(tender_id: str):
    for tender in public_tenders():
        if tender["id"] == tender_id:
            return tender
    raise HTTPException(404, "Không tìm thấy gói công khai.")


@app.get("/api/public-tenders/{tender_id}/reading")
def public_reading(tender_id: str):
    tender = public_tender(tender_id)
    source = {key: value for key, value in tender.items() if key != "file"}
    return dict(source=source, fields=read_fields(DATA / tender["file"]))


@app.get("/api/public-tenders/{tender_id}/preview/{page}")
def public_preview(tender_id: str, page: int):
    tender = public_tender(tender_id)
    if not 1 <= page <= tender["pages"]:
        raise HTTPException(404, "Không tìm thấy trang tài liệu.")
    return preview_page(DATA / tender["file"], page)


@app.get("/api/reference-preview/{page}")
def reference_preview(page: int):
    if not 1 <= page <= 142:
        raise HTTPException(404, "Không tìm thấy trang tài liệu.")
    path = DATA / json.loads((DATA / "sources.json").read_text(encoding="utf-8"))["development"]["file"]
    return preview_page(path, page)


def preview_page(path: Path, page: int):
    try:
        result = subprocess.run(
            ["pdftoppm", "-f", str(page), "-l", str(page), "-singlefile", "-scale-to", "1300", "-png", str(path)],
            capture_output=True, check=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise HTTPException(422, "Chưa tạo được ảnh trang PDF.") from exc
    return Response(result.stdout, media_type="image/png")


def read_fields(path: Path):
    try:
        return extract(path)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else "Chưa đọc được PDF. Kiểm tra tệp nguồn và thử lại."
        raise HTTPException(422, message) from exc


@app.get("/api/reading")
def reading():
    source = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))["development"]
    fields = read_fields(DATA / source["file"])
    with closing(store()) as conn:
        edits = dict(conn.execute("SELECT key, value FROM readings"))
    return dict(source=source, fields=[dict(field, value=edits[field["key"]], method="Người dùng sửa")
                                      if field["key"] in edits else field for field in fields])


class ReadingEdit(BaseModel):
    value: int = Field(ge=0, le=10**12)


@app.patch("/api/reading/{key}")
def edit_reading(key: str, body: ReadingEdit):
    if key not in {field["key"] for field in reading()["fields"]}:
        raise HTTPException(404, "Không tìm thấy trường trích xuất.")
    with closing(store()) as conn, conn:
        conn.execute("INSERT OR REPLACE INTO readings VALUES (?, ?)", (key, body.value))
    return reading()


@app.get("/api/benchmark")
def benchmark():
    path = DATA / "benchmark.json"
    if not path.exists():
        raise HTTPException(404, "Chưa có lần chạy kiểm thử.")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/procurement/notices")
def procurement_notices(limit: int = 30, offset: int = 0, sector: str | None = None, q: str = "", mode: str | None = None,
                        sort: str | None = None, documents: Literal["text", "files", "missing"] | None = None,
                        province: str = "", published_from: date | None = None, published_to: date | None = None,
                        closing_from: date | None = None, closing_to: date | None = None, plan: str = "",
                        investor: str = "", buyer: str = "", contractor: str = "",
                        saved_only: bool = False, open_only: bool = False,
                        price_min: int | None = None, price_max: int | None = None):
    if not 1 <= limit <= 100 or not 0 <= offset <= 100000 or (sector and len(sector) > 60) or len(q) > 200:
        raise HTTPException(422, "Bộ lọc danh mục không hợp lệ.")
    if mode not in (None, "online", "offline"):
        raise HTTPException(422, "Hình thức tham dự không hợp lệ.")
    if sort not in (None, "closing", "fit"):
        raise HTTPException(422, "Thứ tự sắp xếp không hợp lệ.")
    if len(province) > 120 or any(len(value) > 64 for value in (plan, investor, buyer, contractor)):
        raise HTTPException(422, "Bộ lọc địa bàn, kế hoạch hoặc tổ chức không hợp lệ.")
    for start, end in ((published_from, published_to), (closing_from, closing_to)):
        if start and end and start > end:
            raise HTTPException(422, "Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.")
    if any(value is not None and not 0 <= value <= 10**15 for value in (price_min, price_max)) or (
        price_min is not None and price_max is not None and price_min > price_max
    ):
        raise HTTPException(422, "Khoảng giá VND không hợp lệ.")
    focus = bid_workspace.profile()["focus"] if saved_only else ""
    def reasons(name, sector):
        return bid_workspace.rank_matches(focus, name, sector)

    result = list_notices(limit, offset, sector, q, mode, sort, documents, province=province.strip(),
                        published_from=published_from, published_to=published_to,
                        closing_from=closing_from, closing_to=closing_to, plan=plan.strip(), investor=investor.strip(),
                        buyer=buyer.strip(), contractor=contractor.strip(), saved_only=saved_only, open_only=open_only,
                        price_min=price_min, price_max=price_max, fit=lambda name, sector: len(reasons(name, sector)))
    if saved_only:
        for item in result["items"]:
            item["fit_reasons"] = reasons(item["name"], item["sector"])
        result["has_fit_profile"] = bool(focus.strip())
    return result


@app.get("/api/procurement/notices/{code}/{version}")
def procurement_notice(code: str, version: str, saved_only: bool = False):
    result = notice_detail(code, version, saved_only=saved_only)
    if result is None:
        raise HTTPException(404, "Không tìm thấy phiên bản hồ sơ.")
    return result


@app.get("/api/procurement/notices/{code}/{version}/materials/{item_key}/content")
def procurement_content(code: str, version: str, item_key: str, saved_only: bool = False):
    result = notice_material(code, version, item_key, saved_only=saved_only)
    if result is None or result["content_json"] is None:
        raise HTTPException(404, "Chưa có nội dung đã lưu.")
    content = json.loads(result["content_json"])
    text = content.get("noiDung") if isinstance(content, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(404, "Chưa có văn bản đã lưu cho phần này.")
    return {"text": text, "page": content.get("trang")}


def saved_file_response(path, label):
    label = Path(label).name
    filename = label if label.lower().endswith(path.suffix) else label + path.suffix
    media_type = SHOWN_IN_BROWSER.get(path.suffix)
    return FileResponse(path, filename=filename, media_type=media_type or "application/octet-stream",
                        content_disposition_type="inline" if media_type else "attachment",
                        headers={"X-Content-Type-Options": "nosniff"})


@app.get("/api/procurement/notices/{code}/{version}/materials/{item_key}/file")
def procurement_file(code: str, version: str, item_key: str, saved_only: bool = False):
    result = notice_material(code, version, item_key, saved_only=saved_only)
    if result is None or not result["file_path"]:
        raise HTTPException(404, "Chưa có bản tệp lưu trên BidSphere.")
    path = collection_file(DATA, result["file_path"])
    if path is None:
        raise HTTPException(404, "Không tìm thấy bản tệp đã lưu.")
    return saved_file_response(path, result["label"])


class TeamProfile(BaseModel):
    name: str = Field(default="", max_length=150)
    focus: str = Field(default="", max_length=200)
    revenue_vnd: int | None = Field(default=None, ge=0, le=10**15)
    similar_vnd: int | None = Field(default=None, ge=0, le=10**15)
    personnel: str = Field(default="", max_length=4000)
    documents: str = Field(default="", max_length=4000)
    revision: str | None = None


class Proof(BaseModel):
    requirement: Literal["revenue", "contract", "personnel"]
    title: str = Field(max_length=200)
    holder: str = Field(default="", max_length=150)
    year: int | None = Field(default=None, ge=1990, le=2100)
    value_vnd: int | None = Field(default=None, ge=0, le=10**15)
    accepted_on: date | None = None
    valid_until: date | None = None
    no_expiry: bool = False
    revision: int = Field(default=0, ge=0)


class ProofStatus(BaseModel):
    status: Literal["declared", "confirmed", "retired"]
    by: str = Field(max_length=100)
    revision: int = Field(ge=1)


class BidDecision(BaseModel):
    fingerprint: str = Field(min_length=64, max_length=64)
    decision: Literal["go", "no_go", "review"]
    note: str = Field(max_length=4000)
    revision: str | None = None
    version_confirmed: bool = False


class BidCase(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    version: str = Field(min_length=1, max_length=32)


class BidTask(BaseModel):
    owner: str = Field(max_length=100)
    due_on: date | None
    done: bool
    revision: int = Field(ge=0)


class BidRequirementCheck(BaseModel):
    fingerprint: str = Field(min_length=64, max_length=64)
    note: str = Field(min_length=1, max_length=1000)
    previous: str = Field(default="", max_length=1000)


@app.get("/api/bid-workspace/profile")
def bid_profile():
    return bid_workspace.profile()


@app.put("/api/bid-workspace/profile")
def update_bid_profile(body: TeamProfile):
    try:
        return bid_workspace.save_profile(body.model_dump(exclude={"revision"}), body.revision)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


def proof_result(action, *args, **options):
    try:
        return action(*args, **options)
    except LookupError as error:
        raise HTTPException(404, "Không tìm thấy minh chứng.") from error
    except bid_proof.Invalid as error:
        raise HTTPException(422, str(error)) from error
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@app.get("/api/bid-workspace/proofs")
def proofs(retired: bool = False):
    return {"items": bid_proof.listed(retired=retired)}


@app.post("/api/bid-workspace/proofs")
def add_proof(body: Proof):
    return proof_result(bid_proof.save, body.model_dump())


@app.put("/api/bid-workspace/proofs/{proof_id}")
def change_proof(proof_id: int, body: Proof):
    return proof_result(bid_proof.save, body.model_dump(), proof_id, body.revision)


@app.put("/api/bid-workspace/proofs/{proof_id}/status")
def change_proof_status(proof_id: int, body: ProofStatus):
    return proof_result(bid_proof.set_status, proof_id, body.status, body.by, body.revision)


@app.put("/api/bid-workspace/proofs/{proof_id}/file")
async def attach_proof_file(proof_id: int, name: str, revision: int, request: Request):
    proof_result(bid_proof.require_editable, proof_id, revision)
    # A private paper must not land in data/collections, which the group commits with "git add -f".
    label, _, target = await store_upload(request, name, "proofs", PROOF_TYPES)
    return proof_result(bid_proof.attach, proof_id, label, target.relative_to(DATA).as_posix(), revision)


@app.get("/api/bid-workspace/proofs/{proof_id}/file")
def proof_file(proof_id: int):
    saved = bid_proof.saved_file(proof_id)
    if saved is None:
        raise HTTPException(404, "Không tìm thấy tệp minh chứng.")
    return saved_file_response(*saved)


@app.get("/api/bid-workspace/cases")
def bid_cases():
    return bid_workspace.case_queue()


@app.post("/api/bid-workspace/cases")
def add_bid_case(body: BidCase):
    procurement_notice(body.code, body.version, saved_only=True)
    bid_workspace.add_case(body.code, body.version)
    return body.model_dump()


@app.put("/api/bid-workspace/{code}/{version}/tasks/{key}")
def bid_task(code: str, version: str, key: str, body: BidTask):
    procurement_notice(code, version, saved_only=True)
    if key not in bid_workspace.TOPICS:
        raise HTTPException(404, "Không tìm thấy nhóm điều kiện.")
    try:
        return bid_workspace.save_task(code, version, key, body.owner.strip(),
                                       body.due_on.isoformat() if body.due_on else None, body.done, body.revision)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error


@app.put("/api/bid-workspace/{code}/{version}/requirements/{key}")
def bid_requirement(code: str, version: str, key: str, body: BidRequirementCheck):
    analysis = bid_analysis(code, version, saved_only=True)
    if body.fingerprint != analysis["base_fingerprint"]:
        raise HTTPException(409, "Căn cứ đã thay đổi. Tải lại trước khi lưu xác nhận.")
    row = next((row for row in analysis["requirements"] if row["key"] == key), None)
    if not row or row.get("conflict") or not row["sources"] or row["state"] in bid_workspace.UNPROVEN or not body.note.strip():
        raise HTTPException(422, "Cần trích đoạn và minh chứng đủ trước khi xác nhận.")
    try:
        bid_workspace.save_requirement_check(code, version, key, body.fingerprint, body.note.strip(),
                                             body.previous, analysis["profile_revision"], row["proofs"])
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    return bid_analysis(code, version, saved_only=True)


@app.get("/api/bid-workspace/discover")
def bid_discover(q: str = "", recent: bool = True, scope: Literal["all", "open", "materials"] = "all"):
    if len(q) > 200:
        raise HTTPException(422, "Từ khóa dài tối đa 200 ký tự.")
    return bid_workspace.discoveries(q.strip(), recent, scope)


@app.get("/api/bid-workspace/{code}/{version}/analysis")
def bid_analysis(code: str, version: str, saved_only: bool = False):
    notice = procurement_notice(code, version, saved_only=saved_only)
    result = bid_workspace.assess(notice, bid_workspace.profile())
    if saved_only:
        result.update(name=notice["name"], closes_at=notice["closes_at"], tasks=bid_workspace.case_tasks(code, version),
                      review_history=bid_workspace.review_history(code, version))
    return result


@app.get("/api/bid-workspace/{code}/{version}/pages")
def bid_pages(code: str, version: str, saved_only: bool = False):
    """Text of every saved document by page, each with a link back to its source."""
    notice = procurement_notice(code, version, saved_only=saved_only)
    blocks, notes = bid_workspace.source_blocks(notice)
    return {"items": [{"item_key": material["item_key"], "label": material["label"], "page": page, "location": location,
                       "link": bid_workspace.material_link(notice, material, page, location), "text": text}
                      for material, page, location, text in blocks], "notes": notes}


@app.put("/api/bid-workspace/{code}/{version}/review")
def bid_review(code: str, version: str, body: BidDecision, saved_only: bool = False):
    analysis = bid_analysis(code, version, saved_only=saved_only)
    if analysis["fingerprint"] != body.fingerprint:
        raise HTTPException(409, "Hồ sơ hoặc năng lực đã thay đổi. Hãy tải lại phân tích trước khi lưu.")
    if body.decision == "go" and (not analysis["go_available"] or not body.version_confirmed):
        raise HTTPException(422, "Go cần xác nhận các điều kiện, độ đầy đủ và phiên bản còn hiệu lực.")
    note = body.note.strip()
    if not note:
        raise HTTPException(422, "Ghi căn cứ quyết định trước khi lưu.")
    snapshot = {key: analysis[key] for key in ("profile_revision", "base_fingerprint", "requirements", "suggestion")}
    snapshot["version_confirmed"] = body.version_confirmed
    try:
        result = bid_workspace.save_review(code, version, body.fingerprint, body.decision, note,
                                           expected=body.revision, checked=saved_only, snapshot=snapshot)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    if saved_only:
        bid_workspace.add_case(code, version)
    return result


async def store_upload(request, name, folder, signatures):
    """Check an uploaded file and keep it under its SHA-256. Returns its label, size and path."""
    label = Path(name.strip()).name
    suffix = Path(label).suffix.lower()
    if not label or len(label) > 200 or suffix not in signatures:
        *others, last = (kind[1:].upper() for kind in signatures)
        raise HTTPException(422, f"Chọn tệp {', '.join(others)} hoặc {last}.")
    directory = DATA / folder
    directory.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix=".upload-", dir=directory) as staged:
        path = Path(staged) / "upload"
        digest = hashlib.sha256()
        byte_count = 0
        with path.open("wb") as stream:
            async for chunk in request.stream():
                byte_count += len(chunk)
                if byte_count > bid_workspace.MAX_UPLOAD:
                    raise HTTPException(413, "Dung lượng tệp tối đa 12 MB.")
                digest.update(chunk)
                stream.write(chunk)
        with path.open("rb") as stream:
            signature = signatures[suffix]
            if stream.read(len(signature)) != signature:
                raise HTTPException(422, "Nội dung tệp không khớp đuôi tệp.")
        if suffix in (".docx", ".xlsx"):
            part = "word/document.xml" if suffix == ".docx" else "xl/workbook.xml"
            try:
                with ZipFile(path) as archive:
                    archive.getinfo(part)
            except (BadZipFile, KeyError):
                raise HTTPException(422, "Tệp Office không có cấu trúc phù hợp.") from None
        target = directory / (digest.hexdigest() + suffix)
        path.replace(target)
    return label, byte_count, target


@app.put("/api/bid-workspace/{code}/{version}/document")
async def bid_document(code: str, version: str, name: str, request: Request):
    # Resolve the exact visible version before writing any file.
    notice = procurement_notice(code, version)
    label, byte_count, target = await store_upload(request, name, "collections", DOCUMENT_TYPES)
    with catalog_db() as conn:
        save_material(conn, code, version, "attachment:upload:" + target.name, "Tệp người dùng cung cấp · " + label,
                      path=target.relative_to(DATA).as_posix(), digest=target.stem, source=notice["source"])
    return {"label": label, "size": byte_count}
