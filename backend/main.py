import json
import os
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from engine import EVIDENCE, TENDERS, choose, extract
from procurement import list_notices, notice_detail, notice_material

DATA = Path(__file__).resolve().parents[1] / "data"
DB = Path(os.environ.get("BIDSPHERE_DB", DATA / "workspace.sqlite3"))
app = FastAPI(title="BidSphere")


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
    source = json.loads((DATA / "sources.json").read_text())["development"]
    path = DATA / source["file"]
    if not path.is_file():
        raise HTTPException(404, "Tệp PDF nguồn chưa được tải.")
    return FileResponse(path, media_type="application/pdf")


def public_tenders():
    return json.loads((DATA / "public_tenders.json").read_text())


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
    path = DATA / json.loads((DATA / "sources.json").read_text())["development"]["file"]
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
    source = json.loads((DATA / "sources.json").read_text())["development"]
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
    return json.loads(path.read_text())


@app.get("/api/procurement/notices")
def procurement_notices(limit: int = 30, offset: int = 0, sector: str | None = None, q: str = ""):
    if not 1 <= limit <= 100 or not 0 <= offset <= 100000 or (sector and len(sector) > 60) or len(q) > 200:
        raise HTTPException(422, "Bộ lọc danh mục không hợp lệ.")
    return list_notices(limit, offset, sector, q)


@app.get("/api/procurement/notices/{code}/{version}")
def procurement_notice(code: str, version: str):
    result = notice_detail(code, version)
    if result is None:
        raise HTTPException(404, "Không tìm thấy phiên bản hồ sơ.")
    return result


@app.get("/api/procurement/notices/{code}/{version}/materials/{item_key}/content")
def procurement_content(code: str, version: str, item_key: str):
    result = notice_material(code, version, item_key)
    if result is None or result["content_json"] is None:
        raise HTTPException(404, "Chưa có nội dung đã lưu.")
    content = json.loads(result["content_json"])
    text = content.get("noiDung") if isinstance(content, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(404, "Chưa có văn bản đã lưu cho phần này.")
    return {"text": text, "page": content.get("trang")}


@app.get("/api/procurement/notices/{code}/{version}/materials/{item_key}/file")
def procurement_file(code: str, version: str, item_key: str):
    result = notice_material(code, version, item_key)
    if result is None or not result["file_path"]:
        raise HTTPException(404, "Chưa có bản tệp lưu trên BidSphere.")
    root = DATA / "collections"
    path = (DATA / result["file_path"]).resolve()
    if path.parent != root or path.suffix not in {".pdf", ".docx", ".xlsx"} or not path.is_file():
        raise HTTPException(404, "Không tìm thấy bản tệp đã lưu.")
    pdf = path.suffix == ".pdf"
    label = Path(result["label"]).name
    filename = label if label.lower().endswith(path.suffix) else label + path.suffix
    return FileResponse(path, filename=filename, media_type="application/pdf" if pdf else "application/octet-stream",
                        content_disposition_type="inline" if pdf else "attachment",
                        headers={"X-Content-Type-Options": "nosniff"})
