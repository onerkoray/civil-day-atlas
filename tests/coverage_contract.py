"""Verify all panel observations, UTC joins, arithmetic and reporting rules with a second method."""

import csv
import sqlite3
import sys
from collections import Counter
from datetime import date
from decimal import ROUND_FLOOR, ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from coverage_source import C, verify
from weather_test import indexes


def test(folder):
    if not __debug__:
        raise ValueError("assertions disabled")
    manifest = verify()
    db = sqlite3.connect(
        (folder / "coverage/coverage.sqlite").as_uri() + "?mode=ro", uri=True
    )
    conn = sqlite3.connect(
        (folder / "weather/weather.sqlite").as_uri() + "?mode=ro", uri=True
    )
    assert db.execute("pragma integrity_check").fetchone() == ("ok",)
    points = {}
    with (C / "hourly.csv").open() as f:
        for r in csv.DictReader(f):
            key = r["site"], int(r["utc_hour"])
            assert key not in points
            assert r["provider"] in (
                "isd_lite",
                "ghcnh",
                "eccc_hourly",
                "metar",
                "dwd_poi",
                "dwd_hourly",
                "DWD_CDC",
                "ECCC",
            )
            points[key] = int(r["tenths_c"])
    assert len(points) == 618155 == sum(r["retained"] for r in manifest["archives"])
    points.update(
        {("O" + s, h): t for s, h, t in conn.execute("select * from readings")}
    )
    n = Counter()
    rounded = {}
    for site, d, v, old, new, missing, num, den, l, h, u, w in db.execute(
        """select t.station,t.day,t.version,t.old_window,t.new_window,p.missing_n,p.delta_num,p.delta_den,p.old_min,p.old_max,p.new_min,p.new_max from pairs p join targets t using(station,day,version)"""
    ):
        mid = (date.fromisoformat(d) - date(1970, 1, 1)).days * 24
        a, b = indexes(old, 1), indexes(new, 1)
        if v == "plus1":
            assert len(a) == 24 and {i + 1 for i in a} == b
        count = sum((site, mid + i) not in points for i in a | b)
        assert count == missing
        n["targets"] += 1
        if count:
            assert all(i is None for i in (num, den, l, h, u, w))
            continue
        n["complete"] += 1
        x, y = [[points[site, mid + i] for i in side] for side in (a, b)]
        assert (l, h, u, w) == (min(x), max(x), min(y), max(y))
        diff = Fraction(sum(y), 10 * len(y)) - Fraction(sum(x), 10 * len(x))
        assert Fraction(num, den) == diff
        if site[0] in "CO":
            rounded[site, d, v] = (x, y, diff)
    assert n == {"targets": 61958, "complete": 24786}
    assert db.execute("select count(*) from matched").fetchone() == (7752,)
    links = dict(
        db.execute("select site,'O'||counterpart from sites where design='archive'")
    )

    def independent(t, mode):
        value = Decimal(t) / 10
        if mode == "native":
            return t
        if mode == "half_upward":
            return (
                int((value + Decimal("0.5")).to_integral_value(rounding=ROUND_FLOOR))
                * 10
            )
        return 10 * int(
            value.to_integral_value(
                rounding=ROUND_HALF_EVEN if mode == "half_even" else ROUND_HALF_UP
            )
        )

    matches = Counter()
    for s, d, v, paired, mode, l, h, prior, newer, changed in db.execute(
        "select * from threshold"
    ):
        a, b, _ = rounded[s, d, v]
        x, y = [[independent(t, mode) for t in arr] for arr in (a, b)]
        diff = Fraction(sum(y), 10 * len(y)) - Fraction(sum(x), 10 * len(x))
        assert (min(x), min(y), bool(diff)) == (l, h, changed)
        ref = rounded.get((links[s], d, v))
        assert bool(ref) == paired
        if paired:
            assert (prior, newer) == (min(ref[0]), min(ref[1]))
            matches[mode] += int(diff == ref[2])
    assert matches == {
        "native": 84,
        "half_even": 672,
        "half_away": 739,
        "half_upward": 695,
    }
    assert db.execute("select count(*) from threshold").fetchone() == (29472,)
    for scenario, sites, screened, n, changed in db.execute(
        "select design,sites,screened,n,changed from totals"
    ):
        assert db.execute(
            "select count(distinct site),count(*),count(d_mean),sum(d_mean<>0) from scenarios where design=?",
            (scenario,),
        ).fetchone() == (sites, screened, n, changed)
    assert db.execute(
        "select n,changed from totals where design='shift'"
    ).fetchone() == (15031, 13030)
    assert db.execute(
        "select count(distinct region),min(sites),max(sites) from regions where design='shift'"
    ).fetchone() == (6, 8, 8)
    assert db.execute(
        "select n,changed from totals where design='substitution'"
    ).fetchone() == (8652, 7871)
    assert not db.execute(
        "select site from scenarios where design='substitution' and site in (select 'O'||counterpart from sites where design='archive')"
    ).fetchall()
    print(
        "PASS 61,958 panel rows, all observed means and extrema, 29,472 rounding checks, archive substitution and six-region balance"
    )


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "release")
