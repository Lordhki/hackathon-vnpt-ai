"""Item-level intelligence over the frozen BidSphere demo batch."""

import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import median

from fastapi import HTTPException

AS_OF = date(2026, 12, 26)
FROM_DATE = "2025-12-27"
SCOPE = "Lô mô phỏng bidsphere-demo-r2-v1 · 26/12/2026"
HISTORY_SQL = """
 SELECT l.code,l.line,l.lot,l.model,l.quantity,l.unit,l.base_units,l.awarded_unit,
        l.estimate_unit,l.vat_pct,l.tax_basis,l.winner,t.province,t.award_date,t.contract_end,
        t.method,t.buyer,b.name buyer_name,w.name winner_name,p.unit base_unit,
        p.name product,p.brand,p.sector
 FROM demo2_line l JOIN demo2_tender t USING(code) JOIN demo2_product p USING(model)
 JOIN demo2_org b ON b.id=t.buyer JOIN demo2_org w ON w.id=l.winner
 WHERE t.status='Đã trao' AND t.award_date BETWEEN ? AND ? AND l.awarded_unit IS NOT NULL
"""


def history(db, model="", buyer=""):
    sql = HISTORY_SQL
    args = [FROM_DATE, str(AS_OF)]
    for column, value in [("l.model", model), ("t.buyer", buyer)]:
        if value:
            sql += f" AND {column}=?"
            args.append(value)
    rows = []
    for entry in db.execute(sql + " ORDER BY t.award_date DESC,l.code,l.line", args):
        row = dict(entry)
        reason = ""
        if row["tax_basis"] not in ("Chưa VAT", "Gồm VAT") or row["vat_pct"] is None:
            reason = "Thiếu cơ sở VAT"
        elif not row["base_units"]:
            reason = "Thiếu hệ số đơn vị"
        elif row["method"] == "Chỉ định thầu":
            reason = "Chỉ định thầu"
        row["excluded"] = reason
        row["net"] = None
        if not reason:
            gross_factor = (
                1 + row["vat_pct"] / 100 if row["tax_basis"] == "Gồm VAT" else 1
            )
            row["net"] = round(
                row["awarded_unit"] / row["base_units"] / gross_factor, 2
            )
        rows.append(row)
    return rows


def stats(values):
    if not values:
        return dict(low=None, high=None, median=None, mode=None, count=0, mode_count=0)
    counts = Counter(values)
    # In a tie, show the smaller modal value and disclose the convention in the UI.
    mode = min(counts, key=lambda v: (-counts[v], v))
    return dict(
        low=min(values),
        high=max(values),
        median=median(values),
        mode=mode,
        count=len(values),
        mode_count=counts[mode],
    )


def catalog(db, sector=""):
    product_rows = db.execute(
        """
      SELECT p.*,o.name distributor_name FROM demo2_product p JOIN demo2_org o ON o.id=p.distributor
      WHERE (?='' OR p.sector=?) ORDER BY p.sector,p.model""",
        (sector, sector),
    )
    h = history(db)
    prices, amounts = defaultdict(list), Counter()
    for r in h:
        if r["net"] is not None:
            prices[r["model"]].append(r["net"])
            amounts[r["sector"], r["brand"]] += (
                r["net"] * r["base_units"] * r["quantity"]
            )
    products = []
    for r in product_rows:
        item = dict(r)
        item["specification"] = json.loads(r["specification"])
        item["documents"] = json.loads(r["documents"])
        expiry = item["documents"].get("expires")
        days = (date.fromisoformat(expiry) - AS_OF).days if expiry else None
        item["expiry_state"] = (
            "Cần xác minh"
            if days is None
            else "Hết hạn"
            if days < 0
            else "Sắp hết hạn"
            if days <= 90
            else "Còn hiệu lực"
        )
        item.update(stats(prices[item["model"]]))
        products.append(item)
    brand_totals = Counter()
    for (industry, _), value in amounts.items():
        brand_totals[industry] += value
    return dict(
        scope=SCOPE,
        since=FROM_DATE,
        products=products,
        brands=[
            dict(
                sector=industry,
                brand=brand,
                value=round(value),
                share=round(value / brand_totals[industry] * 100, 2),
            )
            for (industry, brand), value in amounts.most_common()
            if not sector or industry == sector
        ],
        hospitals=[
            dict(r)
            for r in db.execute(
                "SELECT id,name FROM demo2_org WHERE kind='Bệnh viện' ORDER BY name"
            )
        ],
    )


def product_detail(db, model):
    row = db.execute(
        "SELECT distributor,name,documents FROM demo2_product WHERE model=?", (model,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Không có mã hàng trong kho mẫu.")
    rows = history(db, model=model)
    dealer = dict(
        db.execute(
            """
        SELECT o.name,count(f.bidder) bids,coalesce(sum(f.won),0) wins FROM demo2_org o
        LEFT JOIN demo2_offer f ON f.bidder=o.id WHERE o.id=? GROUP BY o.id""",
            (row[0],),
        ).fetchone()
    )
    dealer["territories"] = [
        dict(r)
        for r in db.execute(
            """
        SELECT t.province,count(*) bids FROM demo2_offer f JOIN demo2_tender t USING(code)
        WHERE f.bidder=? GROUP BY t.province ORDER BY bids DESC,t.province LIMIT 3""",
            (row[0],),
        )
    ]
    monthly = defaultdict(list)
    for r in rows:
        if r["net"] is not None:
            monthly[r["award_date"][:7]].append(r["net"])
    return dict(
        model=model,
        name=row["name"],
        documents=json.loads(row["documents"]),
        history=rows,
        distributor=dealer,
        monthly=[
            {"month": period, "median": median(values), "count": len(values)}
            for period, values in sorted(monthly.items())
        ],
    )


def hospital(db, buyer):
    org = db.execute(
        "SELECT name FROM demo2_org WHERE id=? AND kind='Bệnh viện'", (buyer,)
    ).fetchone()
    if not org:
        raise HTTPException(404, "Chưa có hồ sơ bệnh viện.")
    tenders = [
        dict(r)
        for r in db.execute(
            """SELECT code,published,budget,award_date,contract_end,status
       FROM demo2_tender WHERE buyer=? ORDER BY published DESC,code""",
            (buyer,),
        )
    ]
    awards = [
        dict(r)
        for r in db.execute(
            """SELECT o.name,sum(l.awarded_unit*l.quantity) value
       FROM demo2_tender t JOIN demo2_line l USING(code) JOIN demo2_org o ON o.id=l.winner
       WHERE t.buyer=? GROUP BY o.id ORDER BY value DESC""",
            (buyer,),
        )
    ]
    for t in tenders:
        end = t["contract_end"]
        difference = (date.fromisoformat(end) - AS_OF).days if end else None
        t["remind"] = end and str(date.fromisoformat(end) - timedelta(days=90))
        t["renewal"] = (
            "Chưa đủ ngày hợp đồng"
            if difference is None
            else (
                "Đến kỳ chuẩn bị"
                if 0 <= difference <= 90
                else "Đã hết kỳ"
                if difference < 0
                else "Chưa đến kỳ"
            )
        )
    return dict(name=org[0], tenders=tenders, suppliers=awards, scope=SCOPE)
