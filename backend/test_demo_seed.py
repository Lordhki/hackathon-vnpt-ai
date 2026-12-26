"""Regression coverage for importing the two checkpoints and removing only their batch."""

import hashlib
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

try:
    from .demo_seed import __main__ as seed
except ImportError:  # unittest discovery from backend/
    from demo_seed import __main__ as seed


def snapshot(db, scope):
    result = {}
    for (name,) in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ):
        if name.startswith("demo2_") != (scope == "demo"):
            continue
        digest = hashlib.sha256()
        for row in db.execute(f'SELECT * FROM "{name}" ORDER BY rowid'):
            digest.update(repr(row).encode())
            digest.update(b"\n")
        result[name] = digest.hexdigest()
    return result


class DemoSeedTest(unittest.TestCase):
    def test_milestones(self):
        with TemporaryDirectory() as tmp, sqlite3.connect(":memory:") as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("CREATE TABLE existing_user_data(value TEXT)")
            db.execute("INSERT INTO existing_user_data VALUES('đội đang rà')")
            db.commit()
            original = snapshot(db, "original")
            with db:
                seed.apply(db, 150)
            early = db.execute("""
                SELECT code,decision,reason FROM demo2_review JOIN demo2_tender USING(code)
                WHERE profile='DOI-YT' AND status='Đang mở' AND decision<>'Bỏ qua' ORDER BY code
            """).fetchall()
            self.assertEqual(
                [(r[0], r[1]) for r in early],
                [("DEMO2-0001", "Theo"), ("DEMO2-0079", "Bổ sung")],
            )
            self.assertTrue(all("ngưỡng" in r[2] for r in early))
            first = db.execute(
                "SELECT * FROM demo2_revision WHERE code='DEMO2-0001' ORDER BY version"
            ).fetchall()
            with db:
                seed.apply(db, 500)
            self.assertEqual(
                first,
                db.execute(
                    "SELECT * FROM demo2_revision WHERE code='DEMO2-0001' ORDER BY version"
                ).fetchall(),
            )
            historical = db.execute("""
                SELECT l.awarded_unit,o.won,r.decision,l.quantity,t.award_date
                FROM demo2_line l JOIN demo2_tender t USING(code) JOIN demo2_review r USING(code)
                JOIN demo2_profile p ON p.id=r.profile
                JOIN demo2_offer o ON o.code=l.code AND o.lot=l.lot AND o.bidder=p.org
                WHERE l.code='DEMO2-0007' AND l.line=1 AND p.id='DOI-YT'
            """).fetchone()
            self.assertEqual(historical, (765, 1, "Đã dự", 31, "2024-02-21"))
            self.assertEqual(
                db.execute("""
                SELECT count(*) FROM (
                  SELECT l.code,l.lot FROM demo2_line l JOIN demo2_offer o
                  ON o.code=l.code AND o.lot=l.lot AND o.won=1 AND o.bidder=l.winner
                  GROUP BY l.code,l.lot HAVING sum(l.quantity*l.awarded_unit)<>o.price)
            """).fetchone()[0],
                0,
            )
            self.assertEqual(
                db.execute(
                    "SELECT count(DISTINCT substr(award_date,1,7)) FROM demo2_tender"
                ).fetchone()[0],
                36,
            )
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            expected = snapshot(db, "demo")
            with db:
                seed.apply(db, 500)
            self.assertEqual(snapshot(db, "demo"), expected)
            seed.export(db, "DEMO2-0001", "01", Path(tmp))
            for name, (code, _) in seed.FILES.items():
                if code == "DEMO2-0001":
                    self.assertEqual(
                        (Path(tmp) / name).read_bytes(),
                        (seed.FIXTURES / name).read_bytes(),
                    )
            self.assertIn("TC01", (Path(tmp) / "DEMO2-0001-01-HSMT.html").read_text(encoding="utf-8"))
            with db:
                db.execute("DELETE FROM demo2_batch WHERE id=?", (seed.BATCH,))
            for table in expected:
                self.assertEqual(
                    db.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0], 0
                )
            with db:
                seed.apply(db, 500)
            self.assertEqual(snapshot(db, "demo"), expected)
            self.assertEqual(snapshot(db, "original"), original)

    def test_failed_file_load_rolls_back_schema_and_rows(self):
        with sqlite3.connect(":memory:") as db, TemporaryDirectory() as tmp:
            db.execute("PRAGMA foreign_keys=ON")
            with (
                self.assertRaises(FileNotFoundError),
                patch.object(seed, "FIXTURES", Path(tmp)),
                db,
            ):
                seed.apply(db, 150)
            self.assertEqual(snapshot(db, "demo"), {})
