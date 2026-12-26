"""Manage the v1 synthetic batch without modifying application-owned records."""

import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from .auctions import seed_auctions
from .catalog import AS_OF, BATCH, seed_catalog
from .tenders import create_tender

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIXTURES = ROOT / "data" / "demo-fixtures"
FILES = {
    "DEMO2-0001-BOQ.xlsx": ("DEMO2-0001", "Import và dự toán y tế"),
    "DEMO2-0002-BOM.xlsx": ("DEMO2-0002", "Đối chiếu 1000 dòng thiết bị"),
    "DEMO2-0001-danh-muc.pdf": (
        "DEMO2-0001",
        "Danh mục y tế trích 6 dòng đầu để khớp PDF",
    ),
    "DEMO2-0001-EHSDT-nhap.pdf": ("DEMO2-0001", "Hồ sơ nháp có lỗi hiệu lực và chữ ký"),
    "DEMO2-0001-don-du-thau.docx": ("DEMO2-0001", "Mẫu xuất đơn từ hồ sơ đội"),
}


def validate(db, size):
    count = db.execute(
        "SELECT count(*) FROM demo2_tender WHERE batch=?", (BATCH,)
    ).fetchone()[0]
    if count != size:
        raise ValueError(f"Sai số gói của lô: {count} / {size}")
    invalid = db.execute(
        """
        SELECT t.code FROM demo2_tender t LEFT JOIN demo2_line l USING(code)
        WHERE t.batch=? GROUP BY t.code
        HAVING count(l.line)=0 OR sum(l.estimate_unit*l.quantity)<>t.budget
           OR sum((t.status='Đã trao')<>(l.winner IS NOT NULL AND l.awarded_unit IS NOT NULL))>0
           OR NOT EXISTS(SELECT 1 FROM demo2_revision r WHERE r.code=t.code AND r.version='01')
    """,
        (BATCH,),
    ).fetchone()
    if invalid:
        raise ValueError(f"Gói không đủ dữ liệu: {invalid[0]}")
    for row in db.execute("PRAGMA foreign_key_check"):
        if row[0].startswith("demo2_"):
            raise ValueError(f"Khóa ngoại lỗi: {row}")


def apply(db, size):
    # executescript would commit pending writes. Keep schema, files and rows atomic.
    db.execute("BEGIN IMMEDIATE")
    for statement in (HERE / "schema.sql").read_text(encoding="utf-8").split(";"):
        if statement.strip():
            db.execute(statement)
    batch = db.execute("SELECT size FROM demo2_batch WHERE id=?", (BATCH,)).fetchone()
    if batch and size < batch[0]:
        raise ValueError(
            "Lô hiện tại lớn hơn mốc yêu cầu. Dùng bản sao để thử mốc 150."
        )
    start = batch[0] if batch else 0
    if not batch:
        db.execute(
            "INSERT INTO demo2_batch VALUES(?,?,?,?)",
            (BATCH, "Sinh tổng hợp bằng quy tắc", AS_OF, 0),
        )
        seed_catalog(db)
        seed_auctions(db)
    for n in range(start + 1, size + 1):
        create_tender(db, n)
    if not batch:
        for name, (code, purpose) in FILES.items():
            db.execute(
                "INSERT INTO demo2_file VALUES(?,?,?,?,?)",
                (name, BATCH, code, purpose, (FIXTURES / name).read_bytes()),
            )
    db.execute("UPDATE demo2_batch SET size=? WHERE id=?", (size, BATCH))
    validate(db, size)


def export(db, code, version, directory):
    row = db.execute(
        "SELECT filename,hsmt_html FROM demo2_revision WHERE code=? AND version=?",
        (code, version),
    ).fetchone()
    if not row:
        raise ValueError("Không tìm thấy mã/phiên bản")
    files = [(row[0], row[1].encode())]
    if version == "01":
        files.extend(
            db.execute("SELECT name,content FROM demo2_file WHERE code=?", (code,))
        )
    for name, data in files:
        if Path(name).name != name:
            raise ValueError("Tên tệp không hợp lệ")
        path = directory / name
        if path.exists() and path.read_bytes() != data:
            raise ValueError(f"Tệp đích đã tồn tại với nội dung khác: {path}")
    directory.mkdir(parents=True, exist_ok=True)
    for name, data in files:
        (directory / name).write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--db",
        type=Path,
        default=Path(os.environ.get("BIDSPHERE_DB", ROOT / "data/workspace.sqlite3")),
    )
    commands = parser.add_subparsers(dest="action", required=True)
    seed = commands.add_parser("seed")
    seed.add_argument("--size", type=int, choices=[150, 500], default=500)
    commands.add_parser("remove")
    output = commands.add_parser("export")
    output.add_argument("code")
    output.add_argument("--version", default="01")
    output.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.action != "seed" and not args.db.is_file():
        parser.error(f"Không tìm thấy database: {args.db}")
    with closing(sqlite3.connect(args.db, timeout=30)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        if args.action == "seed":
            apply(db, args.size)
            print(f"{BATCH}: {args.size} gói.")
        elif args.action == "remove":
            db.execute("BEGIN IMMEDIATE")
            if db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='demo2_batch'"
            ).fetchone():
                db.execute("DELETE FROM demo2_batch WHERE id=?", (BATCH,))
            print(f"Đã gỡ dữ liệu thuộc {BATCH}.")
        else:
            export(db, args.code, args.version, args.out)


if __name__ == "__main__":
    main()
