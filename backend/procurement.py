"""Local catalog of procurement notices and their source material."""

import json
import os
import sqlite3
from contextlib import contextmanager
from math import isfinite
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from procurement_decision import decision_fields

DATA = Path(__file__).resolve().parents[1] / "data"
DB = Path(os.environ.get("BIDSPHERE_DB", DATA / "workspace.sqlite3"))
SOURCE = "dauthau.bid"
EGP_SOURCE = "muasamcong.mof.gov.vn"
OFFICIAL_HOSTS = {"muasamcong.mof.gov.vn", "muasamcong.mpi.gov.vn"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS procurement_notices (
    source TEXT NOT NULL,
    code TEXT NOT NULL,
    version TEXT NOT NULL,
    name TEXT NOT NULL,
    sector TEXT NOT NULL,
    published_on TEXT NOT NULL,
    source_url TEXT,
    catalog_json TEXT NOT NULL,
    hsmt_json TEXT,
    collected_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (source, code, version)
);
CREATE INDEX IF NOT EXISTS procurement_date ON procurement_notices (published_on DESC, code, version);
CREATE TABLE IF NOT EXISTS procurement_queue (
    source TEXT NOT NULL,
    code TEXT NOT NULL,
    candidate_json TEXT NOT NULL,
    PRIMARY KEY (source, code)
);
CREATE TABLE IF NOT EXISTS procurement_material (
    source TEXT NOT NULL,
    code TEXT NOT NULL,
    version TEXT NOT NULL,
    item_key TEXT NOT NULL,
    label TEXT NOT NULL,
    source_url TEXT,
    content_json TEXT,
    file_path TEXT,
    sha256 TEXT,
    PRIMARY KEY (source, code, version, item_key),
    FOREIGN KEY (source, code, version) REFERENCES procurement_notices (source, code, version)
);
"""


def valid_url(value, hosts):
    if not isinstance(value, str) or any(ord(char) < 32 for char in value):
        return None
    try:
        url = urlsplit(value)
        if (url.scheme == "https" and url.hostname in hosts and
                url.port in (None, 443) and url.username is None and url.password is None):
            return value
    except ValueError:
        pass
    return None


@contextmanager
def catalog_db():
    conn = sqlite3.connect(DB, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA)
        with conn:
            yield conn
    finally:
        conn.close()


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def queue_notices(conn, items):
    conn.executemany(
        """INSERT INTO procurement_queue (source, code, candidate_json)
           SELECT ?, ?, ? WHERE NOT EXISTS (
               SELECT 1 FROM procurement_notices WHERE source=? AND code=?
           ) ON CONFLICT(source, code) DO NOTHING""",
        [(SOURCE, item["code"], json_text(item), SOURCE, item["code"]) for item in items],
    )


def queued_notices(conn):
    return [json.loads(row["candidate_json"]) for row in conn.execute(
        "SELECT candidate_json FROM procurement_queue WHERE source=? ORDER BY rowid", (SOURCE,),
    )]


def complete_notice(conn, code):
    conn.execute("DELETE FROM procurement_queue WHERE source=? AND code=?", (SOURCE, code))


def save_notice(conn, item, version, manifest=None, *, source=SOURCE):
    conn.execute(
        """INSERT INTO procurement_notices
           (source, code, version, name, sector, published_on, source_url, catalog_json, hsmt_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(source, code, version) DO UPDATE SET
           name=excluded.name, sector=excluded.sector, published_on=excluded.published_on,
           source_url=excluded.source_url, catalog_json=excluded.catalog_json,
           hsmt_json=COALESCE(excluded.hsmt_json, procurement_notices.hsmt_json),
           collected_at=CURRENT_TIMESTAMP""",
        (source, item["code"], version, item["name"], item["sector"], item["published_on"],
         item["source_url"], json_text(item["raw"]), json_text(manifest) if manifest is not None else None),
    )


def save_material(conn, code, version, key, label, *, url=None, content=None, path=None, digest=None, source=SOURCE):
    conn.execute(
        """INSERT INTO procurement_material
           (source, code, version, item_key, label, source_url, content_json, file_path, sha256)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(source, code, version, item_key) DO UPDATE SET
           label=excluded.label, source_url=excluded.source_url, content_json=excluded.content_json,
           file_path=COALESCE(excluded.file_path, procurement_material.file_path),
           sha256=COALESCE(excluded.sha256, procurement_material.sha256)""",
        (source, code, version, key, label, url, json_text(content) if content is not None else None, path, digest),
    )


HAS_TEXT = """json_type(m.content_json, '$.noiDung') = 'text'
              AND trim(json_extract(m.content_json, '$.noiDung'), char(9) || char(10) || char(13) || ' ') <> ''"""

NOTICE_FACTS = """n.code, n.version, n.name, n.sector, n.published_on, n.source,
              n.source_url, n.collected_at, n.hsmt_json IS NOT NULL AS has_hsmt_index,
              json_extract(n.catalog_json, '$.closeDate') AS closes_at,
              json_extract(n.catalog_json, '$.provinceName') AS province,
              json_extract(n.catalog_json, '$.procuringEntityName') AS procuring_entity,
              json_extract(n.catalog_json, '$.investorName') AS investor_name,
              json_extract(n.catalog_json, '$.price') AS price,
              json_extract(n.catalog_json, '$.priceUnit') AS price_unit,
              json_extract(n.catalog_json, '$.isInternet') AS is_online,
              json_extract(n.catalog_json, '$.hasAward') AS has_award"""

NOTICE_COLUMNS = f"""{NOTICE_FACTS},
              (SELECT COUNT(*) FROM procurement_material m
               WHERE (m.source,m.code,m.version)=(n.source,n.code,n.version)
               AND m.file_path IS NOT NULL) AS files_saved,
              (SELECT COUNT(*) FROM procurement_material m
               WHERE (m.source,m.code,m.version)=(n.source,n.code,n.version)
               AND {HAS_TEXT}) AS sections_saved"""

# Keep existing document links stable when both suppliers carry a version.
VISIBLE_NOTICE = """(n.source = ? OR (n.source = ? AND NOT EXISTS (
    SELECT 1 FROM procurement_notices existing
    WHERE (existing.source, existing.code, existing.version) = (?, n.code, n.version)
)))"""
VISIBLE_SOURCES = (SOURCE, EGP_SOURCE, SOURCE)
DOCUMENT_CONDITIONS = {
    "text": "sections_saved > 0",
    "files": "sections_saved = 0 AND files_saved > 0",
    "missing": "sections_saved = 0 AND files_saved = 0",
}


def official_notice_url(source_url, origin, code):
    direct = valid_url(source_url, OFFICIAL_HOSTS)
    if direct:
        return direct
    if isinstance(origin, str):
        link = valid_url(origin.rsplit(" — ", 1)[-1].strip(), OFFICIAL_HOSTS)
        if link and parse_qs(urlsplit(link).query).get("notifyNo") == [code]:
            return link
    return None


def official_plan_from_source(source_url, origin, code):
    link = official_notice_url(source_url, origin, code)
    return next(iter(parse_qs(urlsplit(link).query).get("planNo", [])), None) if link else None


def list_notices(limit, offset, sector=None, q=None, mode=None, sort=None, documents=None, *,
                 province=None, published_from=None, published_to=None, closing_from=None, closing_to=None,
                 plan=None, investor=None, buyer=None, contractor=None, saved_only=False, open_only=False,
                 price_min=None, price_max=None, fit=None):
    with catalog_db() as conn:
        prefix, source = "WITH ", "procurement_notices n"
        conditions, args = [VISIBLE_NOTICE], list(VISIBLE_SOURCES)
        columns = NOTICE_COLUMNS
        if saved_only:
            conn.create_function("local_file", 1, lambda path: int(bool(path and collection_file(DATA, path))))
            prefix += f"""saved AS (
                SELECT n.*, materials.files_saved, materials.sections_saved FROM procurement_notices n
                JOIN (
                    SELECT source, code, version, SUM(local_file(m.file_path)) AS files_saved,
                           SUM(CASE WHEN {HAS_TEXT} THEN 1 ELSE 0 END) AS sections_saved
                    FROM procurement_material m GROUP BY source, code, version
                ) materials USING (source, code, version)
                WHERE n.source IN (?, ?) AND (materials.files_saved > 0 OR materials.sections_saved > 0)
            ), ranked AS (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY code ORDER BY version = 'unknown',
                    CAST(version AS INTEGER) DESC, version DESC, source = ? DESC, collected_at DESC) AS rank
                FROM saved
            ), """
            columns = NOTICE_FACTS + ", n.files_saved, n.sections_saved"
            source, conditions = "ranked n", ["n.rank = 1"]
        if mode:
            conditions.append("json_extract(n.catalog_json, '$.isInternet') = ?")
            args.append(int(mode == "online"))
        if q and q.strip():
            conn.create_function("casefold", 1, str.casefold, deterministic=True)
            conditions.append("""(instr(casefold(n.name), ?) > 0 OR instr(casefold(n.code), ?) > 0
                OR instr(casefold(COALESCE(json_extract(n.catalog_json, '$.procuringEntityName'), '')), ?) > 0
                OR instr(casefold(COALESCE(json_extract(n.catalog_json, '$.investorName'), '')), ?) > 0)""")
            args.extend([q.strip().casefold()] * 4)
        if province:
            conn.create_function("casefold", 1, str.casefold, deterministic=True)
            conditions.append("instr(casefold(COALESCE(json_extract(n.catalog_json, '$.provinceName'), '')), ?) > 0")
            args.append(province.strip().casefold())
        close_day = """date(json_extract(n.catalog_json, '$.closeDate'), CASE
            WHEN length(json_extract(n.catalog_json, '$.closeDate')) > 10 AND (
                upper(substr(json_extract(n.catalog_json, '$.closeDate'), -1)) = 'Z'
                OR substr(json_extract(n.catalog_json, '$.closeDate'), -6, 1) IN ('+', '-'))
            THEN '+7 hours' ELSE '+0 hours' END)"""
        for column, operator, value in (
            ("n.published_on", ">=", published_from), ("n.published_on", "<=", published_to),
            (close_day, ">=", closing_from), (close_day, "<=", closing_to),
        ):
            if value:
                conditions.append(f"{column} {operator} ?")
                args.append(value.isoformat())
        if open_only:
            closes = "json_extract(n.catalog_json, '$.closeDate')"
            conditions.append(f"""{local_deadline(closes)} > julianday('now')
                AND COALESCE(json_extract(n.catalog_json, '$.hasAward'), 0) = 0
                AND json_extract(n.catalog_json, '$.cancelDate') IS NULL
                AND json_extract(n.catalog_json, '$.isInternet') IS NOT 0""")
        for operator, value in ((">=", price_min), ("<=", price_max)):
            if value is not None:
                conditions.append(f"""json_extract(n.catalog_json, '$.priceUnit') = 'VND'
                    AND CAST(json_extract(n.catalog_json, '$.price') AS REAL) {operator} ?""")
                args.append(value)
        if plan:
            conn.create_function("official_plan", 3, official_plan_from_source, deterministic=True)
            conditions.append("""COALESCE(NULLIF(json_extract(n.catalog_json, '$.egp.planNo'), ''),
                official_plan(n.source_url, json_extract(n.hsmt_json, '$.nguon'), n.code)) = ?""")
            args.append(plan)
        for column, value in (
            ("json_extract(n.catalog_json, '$.egp.investorCode')", investor),
            ("COALESCE(json_extract(n.catalog_json, '$.procuringEntityCode'), json_extract(n.catalog_json, '$.egp.procuringEntityCode'))", buyer),
        ):
            if value:
                conditions.append(f"{column} = ?")
                args.append(value)
        if contractor:
            conditions.append("""EXISTS (SELECT 1 FROM json_each(n.catalog_json, '$.egp.winningCode')
                WHERE value = ?)""")
            args.append(contractor)
        where = " WHERE " + " AND ".join(conditions)
        base_scope = f"{prefix}matching AS (SELECT {columns} FROM {source}{where}) "
        sector_filter = " WHERE sector = ?" if sector else ""
        scope = base_scope + ", scoped AS (SELECT * FROM matching" + sector_filter + ") "
        scoped_args = [*args, sector] if sector else args
        document_filter = " WHERE " + DOCUMENT_CONDITIONS[documents] if documents else ""
        conn.execute("BEGIN")
        groups = conn.execute(
            scope + """SELECT sector, COUNT(*) AS total,
                      SUM(is_online IS 1) AS online,
                      SUM(sections_saved > 0) AS with_text,
                      SUM(files_saved > 0) AS with_files,
                      SUM(sections_saved = 0 AND files_saved > 0) AS files_only,
                      MIN(published_on) AS first_date, MAX(published_on) AS last_date, MAX(collected_at) AS last_collected
               FROM scoped""" + document_filter + " GROUP BY sector ORDER BY total DESC, sector", scoped_args,
        ).fetchall()
        order = "published_on DESC, code, version DESC"
        if q and q.strip():
            order = "casefold(code) <> " + "?, " + order
            order_args = (q.strip().casefold(),)
        else:
            order_args = ()
        if sort == "closing":
            # Naive source dates are stored in Vietnam local time.
            deadline = local_deadline("closes_at")
            order = f"{deadline} IS NULL, {deadline}, " + order
        if fit is not None and sort == "fit":
            conn.create_function("profile_fit", 2, fit, deterministic=True)
            order = "profile_fit(name, sector) DESC, " + order
        items = conn.execute(
            scope + "SELECT * FROM scoped" + document_filter
            + " ORDER BY " + order + " LIMIT ? OFFSET ?",
            (*scoped_args, *order_args, limit, offset),
        ).fetchall()
        totals = {key: sum(row[key] for row in groups)
                  for key in ("total", "online", "with_text", "with_files", "files_only")}
        facets = {"text": totals["with_text"], "files": totals["files_only"],
                  "missing": totals["total"] - totals["with_text"] - totals["files_only"]}
        if documents:
            columns = ", ".join(f"COUNT(*) FILTER (WHERE {condition}) AS {key}"
                                for key, condition in DOCUMENT_CONDITIONS.items())
            facets = dict(conn.execute(scope + "SELECT " + columns + " FROM scoped", scoped_args).fetchone())
        by_sector = [{"sector": row["sector"], "count": row["total"]} for row in groups]
        sector_facets = by_sector
        if sector:
            sector_facets = [dict(row) for row in conn.execute(
                base_scope + "SELECT sector, COUNT(*) AS count FROM matching" + document_filter
                + " GROUP BY sector ORDER BY count DESC, sector", args,
            )]
        return {
            "items": [dict(item) for item in items], "total": totals["total"], "limit": limit, "offset": offset,
            "document_facets": facets,
            "sector_facets": sector_facets,
            "as_of": max((row["last_collected"] for row in groups), default=None),
            "summary": {
                **totals,
                "first_date": min((row["first_date"] for row in groups), default=None),
                "last_date": max((row["last_date"] for row in groups), default=None),
                "by_sector": by_sector,
            },
        }


def local_deadline(column):
    return f"""julianday({column}, CASE
        WHEN length({column}) > 10 AND (upper(substr({column}, -1)) = 'Z'
             OR substr({column}, -6, 1) IN ('+', '-')) THEN '+0 hours'
        ELSE '-7 hours' END)"""


def saved_versions(conn, code):
    rows = conn.execute(f"""SELECT n.version, n.source, n.collected_at, m.file_path,
        CASE WHEN {HAS_TEXT} THEN 1 ELSE 0 END AS text_saved
        FROM procurement_notices n JOIN procurement_material m USING (source, code, version)
        WHERE n.code = ? AND n.source IN (?, ?)
        ORDER BY n.version = 'unknown', CAST(n.version AS INTEGER) DESC, n.version DESC, n.source = ? DESC""",
        (code, *VISIBLE_SOURCES)).fetchall()
    versions = {}
    for row in rows:
        if row["text_saved"] or (row["file_path"] and collection_file(DATA, row["file_path"])):
            versions.setdefault(row["version"], {
                "version": row["version"], "source": row["source"], "collected_at": row["collected_at"],
            })
    return versions


def notice_detail(code, version, *, saved_only=False):
    with catalog_db() as conn:
        history = saved_versions(conn, code)
        saved = history.get(version)
        if saved_only and saved is None:
            return None
        condition = "n.source = ?" if saved_only else VISIBLE_NOTICE
        sources = (saved["source"],) if saved_only else VISIBLE_SOURCES
        item = conn.execute(
            "SELECT " + NOTICE_COLUMNS + ", n.hsmt_json, n.catalog_json, "
            "json_extract(n.catalog_json, '$.bidFormName') AS bid_form, "
            "json_extract(n.catalog_json, '$.awardPublishedAt') AS award_published_at FROM procurement_notices n"
            " WHERE " + condition + " AND n.code=? AND n.version=?",
            (*sources, code, version),
        ).fetchone()
        if item is None:
            return None
        materials = conn.execute(
            f"""SELECT item_key, label, source_url, file_path,
               CASE WHEN {HAS_TEXT} THEN 1 ELSE 0 END AS text_saved FROM procurement_material m
               WHERE source=? AND code=? AND version=? ORDER BY item_key""", (item["source"], code, version),
        ).fetchall()
        result = dict(item)
        result["saved_only"] = saved_only
        result["saved_versions"] = list(history.values())
        catalog = json.loads(result.pop("catalog_json"))
        egp = catalog.get("egp") or {}
        manifest = json.loads(result.pop("hsmt_json") or "{}")
        origin = manifest.get("nguon")
        official_url = official_notice_url(result["source_url"], origin, code)
        award_links = {file.get("link") for file in (manifest.get("tep") or [])
                       if file.get("nhom") == "QD_KQLCNT"}
        result["official_url"] = official_url
        official_params = parse_qs(urlsplit(official_url).query) if official_url else {}
        result.update(
            published_at=catalog.get("publishedAt") or egp.get("publicDate"),
            opened_at=catalog.get("openedAt"),
            scheduled_open_at=catalog.get("openDate") or egp.get("bidOpenDate"),
            canceled_at=catalog.get("cancelDate"),
            award_decided_on=catalog.get("awardDecisionDate") or egp.get("decisionDate"),
            award_canceled_at=catalog.get("awardCancelDate"),
            plan_no=egp.get("planNo") or next(iter(official_params.get("planNo", [])), None),
            bid_no=egp.get("bidNo"),
            investor_code=egp.get("investorCode"),
            procuring_entity_code=catalog.get("procuringEntityCode") or egp.get("procuringEntityCode"),
            is_multi_lot=egp.get("isMultiLot"),
            locations=[list(location) for location in dict.fromkeys(
                (location.get("districtName"), location.get("provName"))
                for location in egp.get("locations") or [] if isinstance(location, dict)
                and (location.get("districtName") or location.get("provName"))
            )],
        )
        winner_codes = egp.get("winningCode")
        if isinstance(winner_codes, str):
            winner_codes = [winner_codes]
        result["award_winner_codes"] = list(dict.fromkeys(code for code in (winner_codes or [])
                                                          if isinstance(code, str) and code.strip()))
        names = egp.get("contractorName") or catalog.get("winnerName")
        if not isinstance(names, list):
            names = [names]
        result["award_winners"] = list(dict.fromkeys(name.strip() for name in names if isinstance(name, str) and name.strip()))
        egp_price = egp.get("bidWinningPrice")
        if isinstance(egp_price, list):
            egp_price = egp_price[0] if len(egp_price) == 1 else None
        if (egp.get("isMultiLot") == 1 or type(egp_price) not in (int, float)
                or not isfinite(egp_price) or egp_price < 0):
            egp_price = None
        result["award_price"] = catalog.get("awardedPrice") if not egp else egp_price
        award_unit = egp.get("bidWinningPriceUnit") if egp else catalog.get("priceUnit")
        if not award_unit and egp.get("isDomestic") == 1:
            award_unit = "VND"
        result["award_price_unit"] = award_unit if isinstance(award_unit, str) else None
        if saved_only:
            materials = [
                dict(row, file_path=row["file_path"] if row["file_path"] and collection_file(DATA, row["file_path"]) else None)
                for row in materials
            ]
            materials = [row for row in materials if row["text_saved"] or row["file_path"]]
            result["files_saved"] = sum(bool(row["file_path"]) for row in materials)
            result["sections_saved"] = sum(row["text_saved"] for row in materials)
        result["materials"] = [
            {"item_key": row["item_key"], "label": row["label"], "text_saved": row["text_saved"],
             "downloaded": int(row["file_path"] is not None), "source_url": valid_url(row["source_url"], OFFICIAL_HOSTS),
             "is_award_decision": bool(row["source_url"] and row["source_url"] in award_links)}
            for row in materials
        ]
    decisions = [row for row in materials if row["source_url"] in award_links and row["file_path"]]
    result["decision_excerpt"] = None
    if len(decisions) == 1:
        decision = decisions[0]
        path = collection_file(DATA, decision["file_path"])
        if path and path.suffix == ".pdf":
            try:
                stat = path.stat()
                fields = decision_fields(path, stat.st_mtime_ns, stat.st_size)
            except OSError:
                fields = []
            if fields:
                result["decision_excerpt"] = {"item_key": decision["item_key"], "fields": fields}
    return result


def collection_file(data, file_path):
    path = (data / file_path).resolve()
    if path.parent == data / "collections" and path.suffix in {".pdf", ".docx", ".xlsx"} and path.is_file():
        return path
    return None


def notice_material(code, version, item_key, *, saved_only=False):
    with catalog_db() as conn:
        saved = saved_versions(conn, code).get(version) if saved_only else None
        if saved_only and saved is None:
            return None
        condition = "n.source = ?" if saved_only else VISIBLE_NOTICE
        sources = (saved["source"],) if saved_only else VISIBLE_SOURCES
        return conn.execute(
            """SELECT m.label, m.content_json, m.file_path
               FROM procurement_material m JOIN procurement_notices n
                 ON (n.source,n.code,n.version)=(m.source,m.code,m.version)
               WHERE """ + condition + " AND n.code=? AND n.version=? AND m.item_key=?",
            (*sources, code, version, item_key),
        ).fetchone()
