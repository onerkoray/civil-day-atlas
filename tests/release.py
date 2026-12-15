"""Offline release contracts. Run after the standard build."""

import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from phase import distribution
from snapshot import verify


def run(folder, dense=False):
    if not __debug__:
        raise RuntimeError("Run without -O")
    verify()
    db = sqlite3.connect(
        (folder / "atlas.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    assert db.execute("pragma integrity_check").fetchone() == ("ok",)
    assert not list(db.execute("pragma foreign_key_check"))
    assert db.execute("SELECT count(*) FROM exceptions").fetchone() == (15148,)
    for z, d, seconds, h, q in [
        ("Africa/Monrovia", "1972-01-07", 83730, 23, 93),
        ("Pacific/Apia", "2011-12-30", 0, 0, 0),
        ("Asia/Kathmandu", "1986-01-01", 85500, 24, 95),
        ("America/St_Johns", "1988-10-30", 86460, 24, 97),
        ("America/Montevideo", "1974-01-13", 81000, 23, 90),
        ("Africa/Casablanca", "2025-02-23", 90000, 25, 100),
        ("Australia/Lord_Howe", "2025-10-05", 84600, 23, 94),
        ("Antarctica/Vostok", "1994-01-31", None, None, None),
        ("Asia/Tokyo", "2000-02-29", 86400, 24, 96),
    ]:
        assert db.execute(
            "SELECT seconds,hourly_ticks,quarter_ticks FROM daily WHERE zone=? AND date=?",
            (z, d),
        ).fetchall() == [(seconds, h, q)]
    # Check every distinct grid alignment of the observed UTC shapes. Brute-force
    # enumeration includes quiet phases, skips, folds and cross-date jumps.
    cache = {}
    for z, d, s, h, q in db.execute(
        "SELECT zone,date,seconds,hourly_ticks,quarter_ticks FROM exceptions"
    ):
        parts = list(
            db.execute(
                "SELECT start_utc_s,end_utc_s FROM pieces WHERE zone=? AND date=? ORDER BY piece",
                (z, d),
            )
        )
        for step, baseline in ((3600, h), (900, q)):
            stored = dict(
                db.execute(
                    "SELECT ticks,origins FROM phase_counts WHERE zone=? AND date=? AND period_s=?",
                    (z, d, step),
                )
            )
            key = step, tuple((a % step, b - a) for a, b in parts)
            if key not in cache:
                vals = [
                    sum(len(range(a + ((v - a) % step), b, step)) for a, b in parts)
                    for v in range(step)
                ]
                cache[key] = (Counter(vals), vals[0])
            expected, zero = cache[key]
            assert baseline == zero and expected == stored == distribution(parts, step)
            assert sum(t * n for t, n in stored.items()) == s
    print(
        "PASS · every phase histogram, including",
        len(cache),
        "distinct modulo patterns and nine fixed cases",
    )
    if dense:
        import duckdb

        c = duckdb.connect()
        c.execute("SET threads=1")
        path = str((folder / "daily.parquet").resolve())
        c.read_parquet(path).create_view("dense")
        # Each format is checked row by row, including the keys and nullable columns.
        fields = "zone,cast(date AS VARCHAR),status,seconds,missing_s,repeated_s,components,hourly_ticks,quarter_ticks"
        b = c.execute("SELECT " + fields + " FROM dense ORDER BY zone,date")
        rows = 0
        for (zone,) in db.execute("SELECT zone FROM zones ORDER BY zone"):
            panel = db.execute(
                "SELECT * FROM daily WHERE zone=? ORDER BY date", (zone,)
            ).fetchall()
            assert len(panel) == 20454 and panel == b.fetchmany(len(panel)), zone
            rows += len(panel)
        assert not b.fetchone()
        print("PASS · SQLite and Parquet agree on all nine fields for", rows, "rows")
    db.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), "--dense" in sys.argv)
