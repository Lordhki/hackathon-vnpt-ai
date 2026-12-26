"""Round two demo workspace. Source records stay immutable; team edits live separately."""

import json
import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from engine import choose
from bidtwin.integration import Scenario, run as run_bidtwin
from bidtwin.workspace import WorkspaceScenario, run_workspace
from bid_workspace import case_queue, workspace_tables
from procurement import list_notices, notice_detail

router = APIRouter(prefix="/api/r2", tags=["Quản lý dự thầu"])
DB = Path(__file__).resolve().parents[1] / "data/workspace.sqlite3"
TEAM = "DOI-YT"


@contextmanager
def database():
    with (
        closing(
            sqlite3.connect(os.environ.get("BIDSPHERE_DB", str(DB)), timeout=15)
        ) as db,
        db,
    ):
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        if (
            not db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='demo2_batch'"
            ).fetchone()
            or not db.execute("SELECT 1 FROM demo2_batch").fetchone()
        ):
            raise HTTPException(
                503,
                "Chưa nạp bộ dữ liệu. Chạy python3 -m backend.demo_seed seed từ gốc repo.",
            )
        db.execute(
            "CREATE TABLE IF NOT EXISTS r2_settings (id TEXT PRIMARY KEY, revision INTEGER NOT NULL, payload TEXT NOT NULL)"
        )
        db.execute("""CREATE TABLE IF NOT EXISTS r2_queue (
           code TEXT, version TEXT, added TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
           PRIMARY KEY(code,version), FOREIGN KEY(code,version) REFERENCES demo2_revision ON DELETE CASCADE)""")
        db.execute("""CREATE TABLE IF NOT EXISTS r2_event (id TEXT PRIMARY KEY, label TEXT NOT NULL, url TEXT NOT NULL,
                    created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        yield db


def vnd(value):
    if value is None:
        return None
    try:
        amount = Decimal(str(value))
        return int(amount) if amount.is_finite() and amount >= 0 else None
    except (ValueError, InvalidOperation):
        return None


def rows(cursor):
    return [dict(r) for r in cursor]


def as_of(db):
    return db.execute("SELECT as_of FROM demo2_batch LIMIT 1").fetchone()[0]


def current_profile(db):
    profile = dict(
        db.execute("SELECT * FROM demo2_profile WHERE id=?", (TEAM,)).fetchone()
    )
    profile["evidence"] = json.loads(profile["evidence"])
    profile.update(revision=0, verified=True)
    override = db.execute("SELECT * FROM r2_settings WHERE id=?", (TEAM,)).fetchone()
    if override:
        profile.update(json.loads(override["payload"]), revision=override["revision"])
    return profile


def recommendations(db):
    profile = current_profile(db)
    result = []
    for r in db.execute(
        """SELECT t.*,v.version,v.requirements,
            EXISTS(SELECT 1 FROM demo2_review a WHERE a.code=t.code AND a.version=v.version AND a.profile=? AND a.decision='Bổ sung') pending
            FROM demo2_tender t JOIN demo2_revision v USING(code)
            WHERE t.status='Đang mở' AND v.version=(SELECT MAX(version) FROM demo2_revision WHERE code=t.code)
            AND t.sector=? ORDER BY t.closes,t.code""",
        (TEAM, profile["sector"]),
    ):
        facts = {c["id"]: c for c in json.loads(r["requirements"])}
        revenue = facts["NL01"]["amount"]
        contract = facts["NL02"]["amount"]
        met = (
            profile["revenue"] >= revenue
            and profile["evidence"]["HD01"]["value_vnd"] >= contract
        )
        status = "Theo" if met else "Không đạt"
        if met and (r["pending"] or not profile["verified"]):
            status = "Bổ sung"
        local = r["province"] == profile["province"]
        reason = f"Cùng ngành {r['sector']}, {'cùng' if local else 'khác'} địa bàn. NL01 yêu cầu {revenue:,} đồng, đội có {profile['revenue']:,}. NL02 yêu cầu hợp đồng {contract:,} đồng."
        if status == "Bổ sung":
            reason += " HD01 cần xác minh."
        elif status == "Không đạt":
            reason += " Năng lực khai báo thấp hơn ngưỡng bắt buộc."
        result.append(
            {
                k: r[k]
                for k in (
                    "code",
                    "version",
                    "title",
                    "province",
                    "sector",
                    "budget",
                    "hours",
                    "capital",
                    "closes",
                )
            }
            | dict(
                status=status,
                reason=reason,
                local=local,
                threshold=revenue,
                contract=contract,
            )
        )
    return sorted(
        result,
        key=lambda r: (
            r["status"] != "Theo",
            r["status"] == "Không đạt",
            not r["local"],
            r["closes"],
            r["code"],
        ),
    )


@router.get("/profile")
def get_profile():
    with database() as db:
        return dict(
            profile=current_profile(db),
            sectors=[
                r[0]
                for r in db.execute(
                    "SELECT DISTINCT sector FROM demo2_tender ORDER BY sector"
                )
            ],
            provinces=[
                r[0]
                for r in db.execute(
                    "SELECT DISTINCT province FROM demo2_tender ORDER BY province"
                )
            ],
        )


class ProfileEdit(BaseModel):
    sector: str = Field(min_length=1, max_length=100)
    province: str = Field(min_length=1, max_length=100)
    revenue: int = Field(ge=0, le=10**15)
    hours: int = Field(ge=0, le=100000)
    capital: int = Field(ge=0, le=10**15)
    verified: bool
    revision: int = Field(ge=0)


@router.put("/profile")
def save_profile(body: ProfileEdit):
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        profile = current_profile(db)
        if profile["revision"] != body.revision:
            raise HTTPException(409, "Hồ sơ đã thay đổi. Tải lại trước khi lưu.")
        for field in ("sector", "province"):
            if not db.execute(
                f"SELECT 1 FROM demo2_tender WHERE {field}=? LIMIT 1",
                (getattr(body, field),),
            ).fetchone():
                raise HTTPException(422, "Ngành hoặc địa bàn ngoài danh mục.")
        payload = body.model_dump(exclude={"revision"})
        db.execute(
            "INSERT OR REPLACE INTO r2_settings VALUES(?,?,?)",
            (TEAM, body.revision + 1, json.dumps(payload, ensure_ascii=False)),
        )
        db.execute(
            "INSERT OR IGNORE INTO r2_event(id,label,url) VALUES(?,?,?)",
            (
                f"profile-{body.revision + 1}",
                "Đã cập nhật năng lực của đội",
                "/api/r2/profile",
            ),
        )
        return current_profile(db)


@router.get("/matches")
def matches(qualified_only: bool = False):
    with database() as db:
        return dict(
            items=[
                r
                for r in recommendations(db)
                if not qualified_only or r["status"] != "Không đạt"
            ],
            as_of=as_of(db),
            method="Quy tắc NL01/NL02",
            profile=TEAM,
        )


def queue_items(db):
    return rows(
        db.execute("""SELECT t.*,q.version,q.added FROM r2_queue q JOIN demo2_tender t USING(code)
                              ORDER BY q.added DESC,t.code""")
    )


@router.get("/queue")
def queue():
    with database() as db:
        tracked = [
            dict(
                code=r["code"],
                version=r["version"],
                title=r["name"],
                closes=(r["closes_at"] or "")[:10],
                budget=vnd(r["budget"]),
                source="real",
            )
            for r in case_queue()["items"]
        ]
        return dict(
            items=queue_items(db) + tracked,
            suggestions=recommendations(db),
            as_of=as_of(db),
        )


@router.put("/queue/{code}/{version}")
def add_case(code: str, version: str):
    with database() as db:
        if not code.startswith("DEMO2-"):
            if not notice_detail(code, version, saved_only=True):
                raise HTTPException(404, "Không tìm thấy bản lưu thật.")
            workspace_tables(db)
            db.execute(
                "INSERT OR IGNORE INTO bid_case(code,version) VALUES(?,?)",
                (code, version),
            )
        elif db.execute(
            "SELECT 1 FROM demo2_revision WHERE code=? AND version=?", (code, version)
        ).fetchone():
            db.execute(
                "INSERT OR IGNORE INTO r2_queue(code,version) VALUES(?,?)",
                (code, version),
            )
        else:
            raise HTTPException(404, "Không tìm thấy bản HSMT.")
        db.execute(
            "INSERT OR IGNORE INTO r2_event(id,label,url) VALUES(?,?,?)",
            (
                f"queue-{code}-{version}",
                f"Đã thêm {code}/{version} vào Quản lý dự thầu",
                (
                    f"/api/r2/tenders/{code}/{version}/download"
                    if code.startswith("DEMO2-")
                    else f"/co-hoi/{code}/{version}"
                ),
            ),
        )
        return {"code": code, "version": version}


@router.get("/catalog")
def catalog(
    q: str = "",
    sector: str = "",
    province: str = "",
    status: str = "",
    scope: Literal["all", "demo", "real"] = "all",
    product: str = "",
    quarter: str = "",
    month: str = "",
    published_from: str = "",
    closes_to: str = "",
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
):
    # Real records come through the existing saved-version selector and its source precedence.
    result = []
    if scope != "demo" and not product:
        real = list_notices(100000, 0, q=q or None, saved_only=True)
        for r in real["items"]:
            result.append(
                dict(
                    code=r["code"],
                    version=r["version"],
                    title=r["name"],
                    sector=r["sector"],
                    province=r.get("province"),
                    published=r["published_on"],
                    closes=(r.get("closes_at") or "")[:10],
                    budget=vnd(r.get("price"))
                    if r.get("price_unit") == "VND"
                    else None,
                    status="Bản lưu",
                    source="real",
                )
            )
    with database() as db:
        if scope != "real":
            needle = q.casefold().strip()
            for r in db.execute(
                """SELECT t.*, (SELECT max(version) FROM demo2_revision WHERE code=t.code) version
                FROM demo2_tender t WHERE ?='' OR EXISTS(SELECT 1 FROM demo2_line l JOIN demo2_product p USING(model)
                WHERE l.code=t.code AND p.name=?)""",
                (product, product),
            ):
                if (
                    not needle
                    or needle
                    in (r["title"] + " " + r["code"] + " " + r["province"]).casefold()
                ):
                    result.append(dict(r) | {"source": "demo"})
        sectors = sorted({r["sector"] for r in result if r["sector"]})
        provinces = sorted({r["province"] for r in result if r["province"]})

        def in_scope(r):
            published = (r["published"] or "")[:10]
            period = (
                f"{published[:4]}-Q{(int(published[5:7]) - 1) // 3 + 1}"
                if len(published) >= 7 and published[5:7].isdigit()
                else ""
            )
            return (
                (not sector or r["sector"] == sector)
                and (not province or r["province"] == province)
                and (not status or r["status"] == status)
                and (not published_from or published >= published_from)
                and (not month or published[:7] == month)
                and (not quarter or period == quarter)
                and (
                    not closes_to
                    or bool(r["closes"] and as_of_day <= r["closes"] <= closes_to)
                )
            )

        as_of_day = as_of(db)
        result = sorted(
            (r for r in result if in_scope(r)),
            key=lambda r: (r["published"] or "", r["code"]),
            reverse=True,
        )
        return dict(
            items=result[offset : offset + limit],
            total=len(result),
            sectors=sectors,
            provinces=provinces,
            as_of=as_of_day,
        )


@router.get("/tenders/{code}/{version}")
def detail(code: str, version: str):
    with database() as db:
        r = db.execute(
            """SELECT t.*,v.version,v.issued,v.requirements,b.name buyer_name FROM demo2_tender t
            JOIN demo2_revision v USING(code) JOIN demo2_org b ON b.id=t.buyer WHERE code=? AND version=?""",
            (code, version),
        ).fetchone()
        if not r:
            raise HTTPException(404, "Không tìm thấy phiên bản HSMT.")
        return dict(r) | dict(
            requirements=json.loads(r["requirements"]),
            versions=[
                x[0]
                for x in db.execute(
                    "SELECT version FROM demo2_revision WHERE code=? ORDER BY version DESC",
                    (code,),
                )
            ],
            lines=rows(
                db.execute(
                    "SELECT l.*,p.name FROM demo2_line l JOIN demo2_product p USING(model) WHERE code=? ORDER BY line LIMIT 30",
                    (code,),
                )
            ),
            line_count=db.execute(
                "SELECT count(*) FROM demo2_line WHERE code=?", (code,)
            ).fetchone()[0],
        )


@router.get("/tenders/{code}/{version}/download")
def download(code: str, version: str):
    with database() as db:
        r = db.execute(
            "SELECT filename,hsmt_html FROM demo2_revision WHERE code=? AND version=?",
            (code, version),
        ).fetchone()
        if not r:
            raise HTTPException(404, "Không có tệp của phiên bản này.")
        return Response(
            r["hsmt_html"],
            media_type="text/html",
            headers={
                "Content-Disposition": f'attachment; filename="{r["filename"]}"',
                "Content-Security-Policy": "sandbox",
            },
        )


@router.post("/portfolio/workspace")
def workspace_portfolio(body: WorkspaceScenario):
    try:
        return run_workspace(body)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@router.post("/portfolio/bidtwin")
def bidtwin(body: Scenario):
    with database() as db:
        db.execute("BEGIN")
        try:
            return run_bidtwin(db, current_profile(db), body)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error


@router.get("/portfolio")
def portfolio(
    hours: int | None = Query(None, ge=0, le=100000),
    capital: int | None = Query(None, ge=0, le=10**15),
):
    with database() as db:
        p = current_profile(db)
        h = p["hours"] if hours is None else hours
        c = p["capital"] if capital is None else capital
        candidates = recommendations(db)
        eligible = [
            dict(
                id=r["code"], hours=r["hours"], capital=r["capital"], value=r["budget"]
            )
            for r in candidates
            if r["status"] == "Theo"
        ]
        result = choose(eligible, h, c)
        for r in candidates:
            if r["status"] != "Theo":
                r["selection"] = r["status"] + " · " + r["reason"]
            elif r["code"] in result["optimal"]["ids"]:
                r["selection"] = "Chọn trong phương án tối ưu"
            elif r["hours"] > h or r["capital"] > c:
                r["selection"] = "Vượt giới hạn khi xét riêng"
            else:
                r["selection"] = (
                    "Tổ hợp khác cho tổng giá trị cao hơn hoặc dùng ít nguồn lực hơn"
                )
        return dict(
            **result,
            items=candidates,
            hours=h,
            capital=c,
            eligible=len(eligible),
            combinations=2 ** len(eligible),
            method="Duyệt tổ hợp chính xác theo giờ và vốn",
        )


@router.get("/overview")
def overview(days: int = Query(30, ge=1, le=365)):
    with database() as db:
        day = date.fromisoformat(as_of(db))
        start = (day - timedelta(days=days - 1)).isoformat()
        sectors = rows(
            db.execute(
                "SELECT sector,count(*) count,sum(budget) budget FROM demo2_tender WHERE published BETWEEN ? AND ? GROUP BY sector ORDER BY count DESC,sector",
                (start, day.isoformat()),
            )
        )
        trend = rows(
            db.execute("""SELECT substr(published,1,7) month,count(*) count,sum(budget) budget FROM demo2_tender
            WHERE substr(published,1,7) IN (SELECT DISTINCT substr(published,1,7) FROM demo2_tender ORDER BY 1 DESC LIMIT 12)
            GROUP BY month ORDER BY month""")
        )
        soon = rows(
            db.execute(
                "SELECT t.*, (SELECT MAX(version) FROM demo2_revision v WHERE v.code=t.code) version FROM demo2_tender t WHERE status='Đang mở' AND closes BETWEEN ? AND ? ORDER BY closes,code",
                (str(day), str(day + timedelta(days=7))),
            )
        )
        m = recommendations(db)
        return dict(
            as_of=str(day),
            start=start,
            days=days,
            new=sum(r["count"] for r in sectors),
            sectors=sectors,
            trend=trend,
            medical=sum(r["count"] for r in sectors if r["sector"] == "Y tế"),
            matches=sum(r["status"] != "Không đạt" for r in m),
            due=soon,
            volume=sum(r["budget"] for r in sectors),
            models=db.execute("SELECT count(*) FROM demo2_product").fetchone()[0],
            assets=db.execute("SELECT count(*) FROM demo2_asset").fetchone()[0],
        )


@router.get("/notifications")
def notifications():
    with database() as db:
        day = date.fromisoformat(as_of(db))
        items = rows(
            db.execute(
                "SELECT id,label,url,created FROM r2_event ORDER BY created DESC,rowid DESC LIMIT 40"
            )
        )

        def event(key, label, url):
            items.append(dict(id=key, label=label, url=url, created=str(day)))

        count = db.execute(
            "SELECT count(*) FROM demo2_tender WHERE published=?", (str(day),)
        ).fetchone()[0]
        event("new", f"{count} HSMT mới trong ngày", "/tong-quan?days=1&view=new#nguon")
        event(
            "match",
            f"{sum(r['status'] != 'Không đạt' for r in recommendations(db))} gợi ý phù hợp với ngành của đội",
            "/tong-quan?view=matches#nguon",
        )
        for r in db.execute(
            "SELECT code,closes FROM demo2_tender WHERE status='Đang mở' AND closes<=? ORDER BY closes LIMIT 6",
            (str(day + timedelta(days=3)),),
        ):
            event(
                r["code"],
                f"{r['code']} đóng thầu ngày {r['closes']}",
                f"/api/r2/tenders/{r['code']}/01/download",
            )
        for r in db.execute(
            "SELECT model,name,json_extract(documents,'$.expires') expires FROM demo2_product WHERE expires BETWEEN ? AND ?",
            (str(day), str(day + timedelta(days=30))),
        ):
            event(
                r["model"],
                f"{r['name']} · giấy phép hết hạn {r['expires']}",
                f"/api/r2/special/product/{r['model']}",
            )
        for r in db.execute(
            "SELECT asset,round,deposit_until FROM demo2_session WHERE date(deposit_until) BETWEEN ? AND ? ORDER BY deposit_until",
            (str(day), str(day + timedelta(days=2))),
        ):
            event(
                f"deposit-{r['asset']}-{r['round']}",
                f"{r['asset']} · hạn cọc {r['deposit_until']}",
                f"/api/r2/special/auction/{r['asset']}/{r['round']}/rules",
            )
        return dict(items=items, as_of=str(day))
