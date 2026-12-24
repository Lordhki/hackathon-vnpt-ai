"""Local catalog of procurement notices and their source material."""

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

DATA = Path(__file__).resolve().parents[1] / "data"
DB = Path(os.environ.get("BIDSPHERE_DB", DATA / "workspace.sqlite3"))
SOURCE = "dauthau.bid"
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


def save_notice(conn, item, version, manifest=None):
    conn.execute(
        """INSERT INTO procurement_notices
           (source, code, version, name, sector, published_on, source_url, catalog_json, hsmt_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(source, code, version) DO UPDATE SET
           name=excluded.name, sector=excluded.sector, published_on=excluded.published_on,
           source_url=excluded.source_url, catalog_json=excluded.catalog_json,
           hsmt_json=COALESCE(excluded.hsmt_json, procurement_notices.hsmt_json),
           collected_at=CURRENT_TIMESTAMP""",
        (SOURCE, item["code"], version, item["name"], item["sector"], item["published_on"],
         item["source_url"], json_text(item["raw"]), json_text(manifest) if manifest is not None else None),
    )


def save_material(conn, code, version, key, label, *, url=None, content=None, path=None, digest=None):
    conn.execute(
        """INSERT INTO procurement_material
           (source, code, version, item_key, label, source_url, content_json, file_path, sha256)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(source, code, version, item_key) DO UPDATE SET
           label=excluded.label, source_url=excluded.source_url, content_json=excluded.content_json,
           file_path=COALESCE(excluded.file_path, procurement_material.file_path),
           sha256=COALESCE(excluded.sha256, procurement_material.sha256)""",
        (SOURCE, code, version, key, label, url, json_text(content) if content is not None else None, path, digest),
    )


NOTICE_COLUMNS = """n.code, n.version, n.name, n.sector, n.published_on, n.source,
              n.source_url, n.collected_at, n.hsmt_json IS NOT NULL AS has_hsmt_index,
              json_extract(n.catalog_json, '$.closeDate') AS closes_at,
              json_extract(n.catalog_json, '$.provinceName') AS province,
              json_extract(n.catalog_json, '$.procuringEntityName') AS procuring_entity,
              json_extract(n.catalog_json, '$.price') AS price,
              (SELECT COUNT(*) FROM procurement_material m
               WHERE (m.source,m.code,m.version)=(n.source,n.code,n.version)
               AND m.file_path IS NOT NULL) AS files_saved,
              (SELECT COUNT(*) FROM procurement_material m
               WHERE (m.source,m.code,m.version)=(n.source,n.code,n.version)
               AND m.content_json IS NOT NULL) AS sections_saved"""


def list_notices(limit, offset, sector=None, q=None):
    with catalog_db() as conn:
        conditions = ["n.source = ?"]
        args = [SOURCE]
        if sector:
            conditions.append("n.sector = ?")
            args.append(sector)
        if q and q.strip():
            conn.create_function("casefold", 1, str.casefold, deterministic=True)
            conditions.append("(instr(casefold(n.name), ?) > 0 OR instr(casefold(n.code), ?) > 0)")
            args.extend([q.strip().casefold()] * 2)
        where = " WHERE " + " AND ".join(conditions)
        items = conn.execute(
            "SELECT " + NOTICE_COLUMNS + " FROM procurement_notices n" + where
            + " ORDER BY n.published_on DESC, n.code, n.version DESC LIMIT ? OFFSET ?",
            (*args, limit, offset),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM procurement_notices n" + where, args).fetchone()[0]
        return {"items": [dict(item) for item in items], "total": total, "limit": limit, "offset": offset}


def notice_detail(code, version):
    with catalog_db() as conn:
        item = conn.execute(
            "SELECT " + NOTICE_COLUMNS + ", n.hsmt_json, "
            "json_extract(n.catalog_json, '$.bidFormName') AS bid_form, "
            "json_extract(n.catalog_json, '$.isInternet') AS is_online FROM procurement_notices n"
            " WHERE n.source=? AND n.code=? AND n.version=?",
            (SOURCE, code, version),
        ).fetchone()
        if item is None:
            return None
        materials = conn.execute(
            """SELECT item_key, label, source_url, file_path IS NOT NULL AS downloaded,
               CASE WHEN json_type(content_json, '$.noiDung') = 'text'
                    AND trim(json_extract(content_json, '$.noiDung')) <> '' THEN 1
                    ELSE 0 END AS text_saved FROM procurement_material
               WHERE source=? AND code=? AND version=? ORDER BY item_key""", (SOURCE, code, version),
        ).fetchall()
        result = dict(item)
        manifest = json.loads(result.pop("hsmt_json") or "{}")
        origin = manifest.get("nguon")
        official_url = valid_url(result["source_url"], OFFICIAL_HOSTS)
        if not official_url and isinstance(origin, str):
            link = valid_url(origin.rsplit(" — ", 1)[-1].strip(), OFFICIAL_HOSTS)
            if link and parse_qs(urlsplit(link).query).get("notifyNo") == [code]:
                official_url = link
        award_links = {file.get("link") for file in (manifest.get("tep") or [])
                       if file.get("nhom") == "QD_KQLCNT"}
        result["official_url"] = official_url
        result["materials"] = [
            {**dict(row), "source_url": valid_url(row["source_url"], OFFICIAL_HOSTS),
             "is_award_decision": bool(row["source_url"] and row["source_url"] in award_links)}
            for row in materials
        ]
        return result


def notice_material(code, version, item_key):
    with catalog_db() as conn:
        return conn.execute(
            """SELECT label, content_json, file_path FROM procurement_material
               WHERE source=? AND code=? AND version=? AND item_key=?""",
            (SOURCE, code, version, item_key),
        ).fetchone()
