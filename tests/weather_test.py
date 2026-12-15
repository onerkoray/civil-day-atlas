"""Independent exact recomputation of every eligibility flag and temperature contrast."""

import csv
import sqlite3
import sys
from collections import Counter
from datetime import date
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from weather_source import SOURCE, verify


def indexes(window, p):
    out = set()
    for bit in window.split("|"):
        x, y = map(int, bit.split(":"))
        out.update(k * p for k in range(-(-x // (p * 3600)), -(-y // (p * 3600))))
    return out


def main(folder):
    if not __debug__:
        raise ValueError("assertions disabled")
    manifest = verify()
    db = sqlite3.connect(
        (folder / "weather/weather.sqlite").as_uri() + "?mode=ro", uri=True
    )
    assert db.execute("pragma integrity_check").fetchone() == ("ok",)
    points = {}
    with (SOURCE / "temperature.csv").open() as f:
        for r in csv.DictReader(f):
            key = r["station"], int(r["utc_hour"])
            assert key not in points
            points[key] = int(r["temp_tenths_c"])
    assert points == {(s, h): t for s, h, t in db.execute("select * from readings")}
    assert (
        len(points)
        == 159964
        == sum(
            v.get("sources_in_window", {}).get("isd_lite", 0)
            for v in manifest["archives"]
        )
    )
    assert all(
        v["kept"] == v.get("sources_in_window", {}).get("isd_lite", 0)
        for v in manifest["archives"]
    )
    assert len(manifest["archives"]) == 147
    lab = sqlite3.connect((folder / "lab/lab.sqlite").as_uri() + "?mode=ro", uri=True)
    grid = {
        (i, v): (x, y, m, n, c)
        for i, v, x, y, m, n, c in lab.execute(
            """select block,version,old_window,new_window,old_n,new_n,shared_n from cases join geometries using(geometry) join grids using(geometry) where cadence_s=3600 and start_s=0"""
        )
    }
    seen = Counter()
    used = set()
    ledger = {
        (s, d, v, p): (t, x, y)
        for s, d, v, p, t, x, y in db.execute("select * from contrasts")
    }
    assert len(ledger) == 37710
    cur = db.execute("""select station,day,version,step_h,old_n,new_n,shared_n,missing_n,
    old_sum,old_min,old_max,new_sum,new_min,new_max,delta_num,delta_den,block,base_hour,old_window,new_window from comparisons order by station,day,version,step_h""")
    for s, d, v, p, m, n, c, gaps, *stats in cur:
        i, mid, a, b = stats[8:]
        assert mid == (date.fromisoformat(d) - date(1970, 1, 1)).days * 24
        A = indexes(a, p)
        B = indexes(b, p)
        if p == 1:
            assert grid[i, v] == (a, b, m, n, c)
        assert (m, n, c) == (len(A), len(B), len(A & B))
        values = {k: points.get((s, mid + k)) for k in A | B}
        missing = {k for k, t in values.items() if t is None}
        assert gaps == len(missing)
        seen[p, "total"] += 1
        if p == 1:
            used.update((s, mid + k) for k in values if k not in missing)
        if gaps:
            assert stats[:8] == [None] * 8
        else:
            seen[p, "complete"] += 1
            x, y = [sorted(values[k] for k in side) for side in (A, B)]
            assert [sum(x), x[0], x[-1], sum(y), y[0], y[-1]] == stats[:6]
            delta = Fraction(sum(y), 10 * n) - Fraction(sum(x), 10 * m)
            assert delta == Fraction(*stats[6:8])
            assert abs(delta) <= Fraction(max(x[-1], y[-1]) - min(x[0], y[0]), 10) * (
                1 - Fraction(c, max(m, n))
            )
            seen[p, "changed"] += bool(delta)
        if A != B:
            t, num, den = ledger.pop((s, d, v, p))

            # Coefficients on unknown values must vanish separately.
            def coef(k):
                return int(k in B) * m - int(k in A) * n

            if any(coef(k) != 0 for k in missing):
                assert (t, num, den) == ("unknown", None, None)
            else:
                assert t == ("edges" if gaps else "complete")
                assert Fraction(num, den) == Fraction(
                    sum(coef(k) * val for k, val in values.items() if val is not None),
                    10 * m * n,
                )
    assert used == set(points) and not ledger
    for p, n, k in ((1, 1957, 1553), (3, 6779, 1745), (6, 7949, 1750)):
        assert (seen[p, "total"], seen[p, "complete"], seen[p, "changed"]) == (
            28935,
            n,
            k,
        )
    assert db.execute(
        "select complete,edge_only,unresolved,known_changed from identification where step_h=1"
    ).fetchone() == (1957, 2728, 24250, 3719)
    assert db.execute(
        "select station,day,old_min,new_min from complete where step_h=1 and (old_min<0)<>(new_min<0)"
    ).fetchall() == [("71957", "1979-09-17", -10, 0)]
    for name in [
        "targets",
        "pairs",
        "contrasts",
        "identification",
        "influence",
        "station_results",
        "schedules",
    ]:
        with (folder / f"weather/{name}.csv").open(encoding="utf8") as f:
            rows = csv.reader(f)
            order = {
                "identification": "step_h",
                "station_results": "step_h,station",
                "schedules": "step_h",
                "influence": "step_h,omitted",
            }.get(name, "rowid")
            cursor = db.execute("select * from " + name + " order by " + order)
            assert next(rows) == [d[0] for d in cursor.description]
            for row, data in zip(rows, cursor, strict=True):
                assert row == ["" if v is None else str(v) for v in data]
    print(
        "PASS 159,964 temperatures, 86,805 pairs, 37,710 contrast classifications, Phase 3 grid parity, exact bounds and table checks"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "release")
