"""HTTP contract for sector research, file matching, auctions and tender tools."""

import base64
import io
import csv
import json
import mimetypes
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field

from r2_core import database
from r2_special_auctions import auction_rows, follow
from r2_special_files import (
    MAX_BYTES,
    compliance,
    match_rows,
    read_boq,
    sheet_bytes,
    template,
    text_from,
)
from r2_special_goods import SCOPE, catalog, hospital, product_detail

router = APIRouter(prefix="/api/r2/special", tags=["Chuyên ngành"])
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def download(data, name, media):
    return Response(
        data,
        media_type=media,
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''"
            + quote(name, safe=""),
            "X-Content-Type-Options": "nosniff",
        },
    )


async def body(request, limit):
    result = bytearray()
    async for chunk in request.stream():
        if len(result) + len(chunk) > limit:
            raise HTTPException(413, "Tệp vượt dung lượng cho phép.")
        result.extend(chunk)
    return bytes(result)


@router.get("/catalog")
def goods(sector: str = ""):
    with database() as db:
        return catalog(db, sector)


@router.get("/product/{model}")
def item(model: str):
    with database() as db:
        return product_detail(db, model)


@router.get("/hospital/{buyer}")
def institution(buyer: str):
    with database() as db:
        return hospital(db, buyer)


@router.get("/auctions")
def sessions():
    with database() as db:
        return {"scope": SCOPE, "items": auction_rows(db)}


class Channels(BaseModel):
    channels: list[Literal["Zalo", "Email"]] = Field(max_length=2)


@router.put("/auction/{asset}/{rnd}/follow")
def track(asset: str, rnd: int, data: Channels):
    with database() as db:
        return follow(db, asset, rnd, data.channels)


@router.get("/auction/{asset}/{rnd}/rules")
def rules(asset: str, rnd: int):
    with database() as db:
        row = db.execute(
            "SELECT rules_html FROM demo2_session WHERE asset=? AND round=?",
            (asset, rnd),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Thiếu quy chế cho phiên đã chọn.")
    return download(row[0], f"{asset}-phien-{rnd}-quy-che.html", "text/html")


@router.get("/files/{name}")
def fixture(name: str):
    with database() as db:
        row = db.execute(
            "SELECT content FROM demo2_file WHERE name=?", (name,)
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Không tìm thấy tệp mẫu.")
    if name.endswith(".svg"):
        return Response(
            row[0],
            media_type="image/svg+xml",
            headers={
                "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'"
            },
        )
    return download(
        row[0], name, mimetypes.guess_type(name)[0] or "application/octet-stream"
    )


@router.get("/hsmt/{code}")
def hsmt(code: str):
    with database() as db:
        row = db.execute(
            "SELECT hsmt_html,filename FROM demo2_revision WHERE code=? AND version='01'",
            (code,),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Không tìm thấy HSMT bản 01.")
    return download(row[0], row[1], "text/html")


@router.post("/match")
async def match(
    request: Request, filename: str, profile: Literal["DOI-YT", "CN-IT"] = "DOI-YT"
):
    rows = read_boq(await body(request, MAX_BYTES), filename)
    with database() as db:
        return dict(
            rows=match_rows(db, rows, profile),
            mode="Quy tắc đối chiếu kho mô phỏng",
            scope=SCOPE,
        )


@router.post("/check")
async def check(request: Request):
    raw = await body(request, MAX_BYTES * 3)
    try:
        data = json.loads(raw)
        texts = [
            text_from(base64.b64decode(data[k]["data"], validate=True), data[k]["name"])
            for k in ("invitation", "draft")
        ]
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise HTTPException(
            422, "Cần hai tệp, hồ sơ mời thầu và bản dự thầu nháp."
        ) from exc
    return dict(rows=compliance(*texts), mode="Quy tắc đọc lớp chữ · cần người duyệt")


class Calc(BaseModel):
    budget: float = Field(gt=0, le=1e16)
    months: float = Field(gt=0, le=240)
    months_to_cover: float = Field(ge=0, le=240)
    active: float = Field(ge=0, le=1e16)
    available: float = Field(ge=0, le=1e16)
    bid_rate: float = Field(ge=0, le=100)
    contract_rate: float = Field(ge=0, le=100)
    technical: float = Field(ge=0, le=100)
    weight: float = Field(ge=0, le=100)
    quote: float = Field(gt=0, le=1e16)
    competitor: float = Field(gt=0, le=1e16)


@router.post("/calculate")
def calculate(c: Calc):
    needed = min(c.months, c.months_to_cover) * c.budget / c.months + c.active
    price_score = 100 * min(c.quote, c.competitor) / c.quote
    return dict(
        capacity=round(needed),
        credit=round(max(0, needed - c.available)),
        bid_guarantee=round(c.budget * c.bid_rate / 100),
        performance_guarantee=round(c.quote * c.contract_rate / 100),
        score=round(
            c.technical * c.weight / 100 + price_score * (100 - c.weight) / 100, 3
        ),
        price_score=round(price_score, 3),
        mode="Kịch bản theo hệ số nhập từ E-HSMT. Đơn vị VND.",
    )


@router.get("/template")
def generate(
    code: str,
    profile: Literal["DOI-YT", "CN-IT"] = "DOI-YT",
    kind: Literal["don", "nhan-su", "thiet-bi"] = "don",
    fmt: Literal["docx", "xlsx"] = "docx",
):
    with database() as db:
        data = template(db, code, profile, kind, fmt)
    return download(data, f"{code}-01-{kind}.{fmt}", XLSX if fmt == "xlsx" else DOCX)


class Export(BaseModel):
    headers: list[str] = Field(min_length=1, max_length=30)
    rows: list[list[str | int | float | None]] = Field(max_length=5000)
    fmt: Literal["xlsx", "csv"]


@router.post("/export")
def export_table(e: Export):
    if any(len(r) != len(e.headers) for r in e.rows):
        raise HTTPException(422, "Số cột của bảng chưa nhất quán.")
    if e.fmt == "xlsx":
        return download(
            sheet_bytes("Dữ liệu", e.headers, e.rows), "bidsphere.xlsx", XLSX
        )
    stream = io.StringIO()
    csv.writer(stream).writerows(
        [
            [
                (
                    "'" + v
                    if isinstance(v, str)
                    and v.lstrip().startswith(("=", "+", "-", "@"))
                    else v
                )
                for v in row
            ]
            for row in [e.headers, *e.rows]
        ]
    )
    return download(
        b"\xef\xbb\xbf" + stream.getvalue().encode(), "bidsphere.csv", "text/csv"
    )


class EstimateLine(BaseModel):
    reference: str = Field(min_length=1, max_length=200)
    qty: float = Field(gt=0, le=1e12)
    quote: float = Field(ge=0, le=1e15)
    cost: float | None = Field(default=None, ge=0, le=1e15)
    approved: bool = False


class Estimate(BaseModel):
    budget: float = Field(gt=0, le=1e16)
    rows: list[EstimateLine] = Field(max_length=5000)


@router.post("/estimate")
def estimate(data: Estimate):
    approved = [r for r in data.rows if r.approved]
    quoted = sum(r.qty * r.quote for r in approved)
    total_cost = (
        sum(r.qty * r.cost for r in approved)
        if all(r.cost is not None for r in approved)
        else None
    )
    return dict(
        unit="VND",
        approved=len(approved),
        count=len(data.rows),
        quoted=quoted,
        cost=total_cost,
        saving_pct=100 * (1 - quoted / data.budget) if approved else None,
        margin_pct=100 * (1 - total_cost / quoted)
        if total_cost is not None and quoted
        else None,
        items=[dict(**r.model_dump(), amount=r.qty * r.quote) for r in approved],
    )
