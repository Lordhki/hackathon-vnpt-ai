"""BidSphere analysis on the versioned synthetic batch. All currency fields are VND."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import mean, median
from typing import Literal

from demo_seed.catalog import AS_OF, BATCH
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from io import BytesIO
from r2_core import database

router = APIRouter(prefix="/api/r2/analysis", tags=["Phân tích"])
TODAY = date.fromisoformat(AS_OF)
REGIONS = {
    "Hà Nội": "Miền Bắc",
    "Hải Phòng": "Miền Bắc",
    "Huế": "Miền Trung",
    "Đà Nẵng": "Miền Trung",
    "Khánh Hòa": "Miền Trung",
    "Cần Thơ": "Miền Nam",
    "TP.HCM": "Miền Nam",
    "Đồng Nai": "Miền Nam",
}


def rows(db, sql, args=()):
    return [dict(row) for row in db.execute(sql, args)]


def quarter(day):
    return (int(day[:4]), (int(day[5:7]) - 1) // 3 + 1)


def quarter_key(year, period):
    return f"{year}-Q{period}"


@router.get("/options")
def options():
    with database() as db:
        return {
            "as_of": AS_OF,
            "source": BATCH,
            "sectors": [
                r[0]
                for r in db.execute(
                    "select distinct sector from demo2_tender order by sector"
                )
            ],
            "provinces": [
                r[0]
                for r in db.execute(
                    "select distinct province from demo2_tender order by province"
                )
            ],
            "models": rows(
                db,
                "select model,name,unit,sector from demo2_product order by sector,name,model",
            ),
            "organizations": rows(
                db, "select id,name,kind,province from demo2_org order by name"
            ),
        }


# Each record represents one organization in one role on one tender. The bidder
# aggregate counts lots before it is joined to a tender so budget is never multiplied.
INVOLVEMENT = """
WITH lot_size AS (
 SELECT code,lot,count(*) bidders FROM demo2_offer GROUP BY code,lot
), bids AS (
 SELECT o.code,o.bidder,count(*) lots,sum(o.won) wins,sum(o.price) offered,
        sum(CASE WHEN o.won=1 THEN o.price ELSE 0 END) awarded,
        sum(s.bidders) competition_sum
 FROM demo2_offer o JOIN lot_size s USING(code,lot) GROUP BY o.code,o.bidder
), links AS (
 SELECT code,buyer org,'Chủ đầu tư' role,0 lots,0 wins,NULL offered,0 awarded,0 competition_sum FROM demo2_tender
 UNION ALL SELECT code,inviter,'Bên mời thầu',0,0,NULL,0,0 FROM demo2_tender
 UNION ALL SELECT code,bidder,'Nhà thầu',lots,wins,offered,awarded,competition_sum FROM bids
)
SELECT l.*,t.title,t.sector,t.province,t.budget,t.status,t.published,
       COALESCE(t.award_date,t.published) activity,t.award_date
FROM links l JOIN demo2_tender t USING(code)
WHERE t.batch=? AND (?='' OR t.sector=?) AND (?='' OR t.province=?)
AND COALESCE(t.award_date,t.published) BETWEEN ? AND ?
"""


def org_metrics(activities):
    bids = [r for r in activities if r["role"] == "Nhà thầu"]
    lots = sum(r["lots"] for r in bids)
    wins = sum(r["wins"] for r in bids)
    owned = {r["code"]: r for r in activities if r["role"] != "Nhà thầu"}
    return {
        "involvement": len({r["code"] for r in activities}),
        "bids": len(bids),
        "won": sum(r["wins"] > 0 for r in bids),
        "lots": lots,
        "wins": wins,
        "won_value": sum(r["awarded"] for r in bids),
        "budget": sum(r["budget"] for r in owned.values()),
        "win_rate": 100 * wins / lots if lots else None,
        "competitors": sum(r["competition_sum"] for r in bids) / lots if lots else None,
        "last_active": max((r["activity"] for r in activities), default=None),
    }


@router.get("/organizations")
def organizations(
    q: str = "",
    role: str = "",
    province: str = "",
    region: str = "",
    sector: str = "",
    days: int = Query(0, ge=0, le=3650),
    awarded_only: bool = False,
    org: str = "",
    area: str = "",
):
    since = str(TODAY - timedelta(days=days - 1)) if days else "0001-01-01"
    with database() as db:
        entities = rows(
            db,
            "SELECT id,name,kind,province,registration FROM demo2_org WHERE batch=? ORDER BY name",
            (BATCH,),
        )
        records = rows(
            db, INVOLVEMENT, (BATCH, sector, sector, area, area, since, AS_OF)
        )
    grouped = defaultdict(list)
    for r in records:
        grouped[r["org"]].append(r)
    result, detail = [], None
    for entity in entities:
        key = entity["id"]
        roles = "Chủ đầu tư" if entity["kind"] == "Bệnh viện" else entity["kind"]
        if role and roles != role or province and entity["province"] != province:
            continue
        if region and REGIONS.get(entity["province"]) != region:
            continue
        if q.strip().casefold() not in (key + " " + entity["name"]).casefold():
            continue
        activity = sorted(
            grouped[key], key=lambda r: (r["activity"], r["code"]), reverse=True
        )
        if (days or area or sector) and not activity:
            continue
        metrics = org_metrics(activity)
        if awarded_only and not metrics["won"]:
            continue
        summary = dict(entity, role=roles, **metrics)
        result.append(summary)
        if key == org:
            detail = dict(summary, activities=activity)
    return {
        "source": BATCH,
        "as_of": AS_OF,
        "since": since if days else None,
        "items": result,
        "detail": detail,
    }


@router.get("/markets")
def markets(sector: str = "", province: str = "", period: str = "", product: str = ""):
    with database() as db:
        tenders = rows(
            db,
            """SELECT t.code,t.title,t.sector,t.province,t.budget,t.status,t.published,t.closes,
            t.award_date, (SELECT count(DISTINCT o.bidder) FROM demo2_offer o WHERE o.code=t.code) bidders
            FROM demo2_tender t WHERE t.batch=? AND (?='' OR t.province=?) ORDER BY t.published DESC,t.code""",
            (BATCH, province, province),
        )
        products = rows(
            db,
            """SELECT t.sector,p.sector category,p.name,count(DISTINCT t.code) n FROM demo2_tender t
            JOIN demo2_line l USING(code) JOIN demo2_product p USING(model)
            WHERE t.batch=? AND (?='' OR t.province=?) GROUP BY t.sector,p.sector,p.name ORDER BY n DESC,p.name""",
            (BATCH, province, province),
        )
        product_codes = (
            {
                r[0]
                for r in db.execute(
                    "SELECT DISTINCT l.code FROM demo2_line l JOIN demo2_product p USING(model) WHERE p.name=?",
                    (product,),
                )
            }
            if product
            else None
        )
        awards = rows(
            db,
            """SELECT o.code,b.name,sum(o.price) value,count(*) lots FROM demo2_offer o
            JOIN demo2_org b ON b.id=o.bidder WHERE o.won=1 GROUP BY o.code,b.id""",
        )
    groups = defaultdict(list)
    for t in tenders:
        groups[t["sector"]].append(t)
    cards = [
        {
            "sector": s,
            "count": len(group),
            "budget": sum(t["budget"] for t in group),
            "products": [r for r in products if r["sector"] == s],
        }
        for s, group in sorted(groups.items())
    ]
    selected = [
        t
        for t in tenders
        if (not sector or t["sector"] == sector)
        and (product_codes is None or t["code"] in product_codes)
    ]
    if selected:
        first = min(quarter(t["published"]) for t in selected)
        last = max(quarter(t["published"]) for t in selected)
        timeline = []
        for index in range(first[0] * 4 + first[1] - 1, last[0] * 4 + last[1]):
            year, q = divmod(index, 4)
            bucket = [t for t in selected if quarter(t["published"]) == (year, q + 1)]
            timeline.append(
                {
                    "period": quarter_key(year, q + 1),
                    "count": len(bucket),
                    "budget": sum(t["budget"] for t in bucket),
                }
            )
    else:
        timeline = []
    scoped = [
        t
        for t in selected
        if not period or quarter_key(*quarter(t["published"])) == period
    ]
    codes = {t["code"] for t in scoped}
    rankings = Counter()
    for a in awards:
        if a["code"] in codes:
            rankings[a["name"]] += a["value"]
    with_bids = [t["bidders"] for t in scoped if t["bidders"]]
    return {
        "as_of": AS_OF,
        "source": BATCH,
        "cards": cards,
        "timeline": timeline,
        "items": scoped,
        "budget": sum(t["budget"] for t in scoped),
        "awarded_count": len(with_bids),
        "competition": mean(with_bids) if with_bids else None,
        "status_counts": dict(Counter(t["status"] for t in scoped)),
        "leaders": [{"name": k, "value": v} for k, v in rankings.most_common(6)],
    }


def percentiles(values):
    values = sorted(values)

    def value_at(fraction):
        pos = fraction * (len(values) - 1)
        lower = int(pos)
        return values[lower] + (
            values[min(lower + 1, len(values) - 1)] - values[lower]
        ) * (pos - lower)

    return [value_at(p) for p in (0, 0.25, 0.5, 0.75, 1)] if values else None


def normalize(row):
    if row["vat_pct"] is None or row["tax_basis"] not in ("Chưa VAT", "Gồm VAT"):
        return None, None, "Thiếu căn cứ VAT"
    factor = row["base_units"]
    if not factor or factor <= 0 or (row["unit"] != row["base_unit"] and factor == 1):
        return None, None, "Thiếu hệ số quy đổi ĐVT"
    divisor = factor * (
        1 + row["vat_pct"] / 100 if row["tax_basis"] == "Gồm VAT" else 1
    )
    if row["estimate_unit"] <= 0 or row["awarded_unit"] is None:
        return None, None, "Thiếu dự toán hoặc kết quả"
    return row["estimate_unit"] / divisor, row["awarded_unit"] / divisor, ""


PRICE_LINES = """SELECT t.code,t.title,t.sector,t.province,t.award_date,t.method,
 buyer.name buyer_name,winner.name winner_name,l.line,l.model,l.quantity,l.base_units,l.unit,
 p.unit base_unit,l.vat_pct,l.tax_basis,l.estimate_unit,l.awarded_unit,l.lot
 FROM demo2_tender t JOIN demo2_line l USING(code) JOIN demo2_product p USING(model)
 JOIN demo2_org buyer ON buyer.id=t.buyer LEFT JOIN demo2_org winner ON winner.id=l.winner
 WHERE t.status='Đã trao' AND t.batch=? AND t.award_date BETWEEN ? AND ?
 AND (?='' OR t.sector=?) AND (?='' OR t.province=?) AND (?='' OR l.model=?)
 ORDER BY t.award_date DESC,t.code,l.line"""


def price_points(lines, mode):
    points = []
    grouped = defaultdict(list)
    for r in lines:
        estimate, award, reason = normalize(r)
        point = dict(r, estimate=estimate, award=award, excluded=reason)
        if mode == "item":
            points.append(point)
        else:
            grouped[r["code"]].append(point)
    for code, group in grouped.items():
        first = group[0]
        reason = next((r["excluded"] for r in group if r["excluded"]), "")
        total_est = sum(
            (r["estimate"] or 0) * r["quantity"] * r["base_units"] for r in group
        )
        total_award = sum(
            (r["award"] or 0) * r["quantity"] * r["base_units"] for r in group
        )
        points.append(
            dict(
                first,
                model="",
                line=0,
                unit="gói",
                base_unit="gói",
                quantity=1,
                base_units=1,
                tax_basis="Theo từng dòng",
                vat_pct=None,
                winner_name=", ".join(
                    sorted({r["winner_name"] for r in group if r["winner_name"]})
                ),
                awarded_unit=sum(r["awarded_unit"] * r["quantity"] for r in group),
                estimate_unit=sum(r["estimate_unit"] * r["quantity"] for r in group),
                estimate=None if reason else total_est,
                award=None if reason else total_award,
                excluded=reason,
            )
        )
    return points


@router.get("/prices")
def prices(
    mode: Literal["item", "package"] = "item",
    model: str = "YT-01",
    sector: str = "",
    province: str = "",
    months: int = Query(12, ge=1, le=36),
    include_outliers: bool = False,
    buyer: str = "",
    quote: float | None = Query(None, gt=0, le=1e16, allow_inf_nan=False),
    cost: float | None = Query(None, ge=0, le=1e16, allow_inf_nan=False),
):
    start_index = TODAY.year * 12 + TODAY.month - months
    year, month = divmod(start_index, 12)
    since = date(year, month + 1, 1).isoformat()
    if mode == "item" and not model:
        raise HTTPException(422, "Chọn một model để so cùng mặt hàng.")
    if mode == "package" and not sector:
        raise HTTPException(422, "Chọn lĩnh vực trước khi so sánh theo gói.")
    model_filter = model if mode == "item" else ""
    with database() as db:
        lines = rows(
            db,
            PRICE_LINES,
            (
                BATCH,
                since,
                AS_OF,
                sector,
                sector,
                province,
                province,
                model_filter,
                model_filter,
            ),
        )
        offers = rows(
            db,
            """SELECT o.code,o.lot,o.price,o.technical_score,o.won,b.name bidder FROM demo2_offer o
                    JOIN demo2_org b ON o.bidder=b.id ORDER BY o.code,o.lot,o.price""",
        )
    buyers = sorted({r["buyer_name"] for r in lines})
    if buyer:
        lines = [r for r in lines if r["buyer_name"] == buyer]
    scope_lots = {(r["code"], r["lot"]) for r in lines}
    points = price_points(lines, mode)
    valid, excluded = [], []
    for p in points:
        p["saving"] = 100 * (1 - p["award"] / p["estimate"]) if p["estimate"] else None
        p["outlier"] = p["saving"] is not None and p["saving"] > 25
        if p["method"] == "Chỉ định thầu":
            p["excluded"] = p["excluded"] or "Chỉ định thầu"
        if p["outlier"] and not include_outliers:
            p["excluded"] = p["excluded"] or "Mức giảm trên 25%"
        (excluded if p["excluded"] else valid).append(p)
    values = [p["award"] for p in valid]
    trend = defaultdict(list)
    for p in valid:
        trend[p["award_date"][:7]].append(p["award"])
    lot_offers = defaultdict(list)
    for o in offers:
        if (o["code"], o["lot"]) in scope_lots:
            lot_offers[o["code"], o["lot"]].append(o)
    winning = [(lot, o) for lot in lot_offers.values() for o in lot if o["won"]]
    rivals = defaultdict(list)
    for lot in lot_offers.values():
        for o in lot:
            rivals[o["bidder"]].append(o["price"])
    simulation = None
    if quote is not None:
        percentile = (
            100 * sum(quote < v for v in values) / len(values) if values else None
        )
        simulation = {
            "below_pct": percentile,
            "profit": None if cost is None else quote - cost,
            "margin": None if cost is None else (quote - cost) / quote * 100,
            "below_floor": bool(values and quote < min(values)),
        }
    return {
        "as_of": AS_OF,
        "since": since,
        "source": BATCH,
        "unit": lines[0]["base_unit"]
        if mode == "item" and lines
        else "gói"
        if mode == "package"
        else None,
        "buyers": buyers,
        "points": valid,
        "excluded": excluded,
        "box": percentiles(values),
        "mean_saving": mean([r["saving"] for r in valid]) if valid else None,
        "trend": [
            {"month": k, "median": median(v), "count": len(v)}
            for k, v in sorted(trend.items())
        ],
        "competition": {
            "lots": len(winning),
            "cheapest_wins": sum(
                o["price"] == min(x["price"] for x in lot) for lot, o in winning
            ),
            "technical_wins": sum(
                o["technical_score"] == max(x["technical_score"] for x in lot)
                for lot, o in winning
            ),
            "rivals": [
                {
                    "name": name,
                    "lots": len(v),
                    "median": median(v),
                    "min": min(v),
                    "max": max(v),
                }
                for name, v in sorted(rivals.items(), key=lambda kv: -len(kv[1]))[:5]
            ],
        },
        "simulation": simulation,
    }


@router.get("/simulate")
def simulate(result: dict = Depends(prices)):
    return result["simulation"]


@router.get("/prices.xlsx")
def export_prices(result: dict = Depends(prices)):
    from openpyxl import Workbook

    output = BytesIO()
    workbook = Workbook()
    for tab, records in (
        ("Mẫu hợp lệ", result["points"]),
        ("Mẫu bị loại", result["excluded"]),
    ):
        sheet = workbook.active if tab == "Mẫu hợp lệ" else workbook.create_sheet()
        sheet.title = tab
        sheet.append(
            [
                "Mã gói",
                "Dòng",
                "Tên gói",
                "Chủ đầu tư",
                "Nhà thầu",
                "Giá gốc",
                "ĐVT gốc",
                "VAT (%)",
                "Dự toán trước VAT",
                "Giá trúng trước VAT",
                "ĐVT cơ sở",
                "Mức giảm (%)",
                "Ngày kết quả",
                "Lý do loại",
            ]
        )
        for row in records:
            sheet.append(
                [
                    row[k]
                    for k in (
                        "code",
                        "line",
                        "title",
                        "buyer_name",
                        "winner_name",
                        "awarded_unit",
                        "unit",
                        "vat_pct",
                        "estimate",
                        "award",
                        "base_unit",
                        "saving",
                        "award_date",
                        "excluded",
                    )
                ]
            )
        sheet.freeze_panes = "C2"
        sheet.auto_filter.ref = sheet.dimensions
    workbook.save(output)
    return Response(
        content=output.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="BidSphere-gia-tham-chieu.xlsx"'
        },
    )
