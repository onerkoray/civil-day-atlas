"""Independent day-level path, horizon and phase arithmetic for the long archive."""

import csv, sqlite3, sys
from collections import Counter, defaultdict
from datetime import date
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from depth_source import D, verify, compatible
from weather_test import indexes
from revisions import read


def index(d):
    return (date.fromisoformat(d) - date(1970, 1, 1)).days


def run(out):
    if not __debug__:
        raise RuntimeError("assertions disabled")
    vs = list(verify())
    folder = out / "depth"
    db = sqlite3.connect((folder / "depth.sqlite").as_uri() + "?mode=ro", uri=True)
    assert db.execute("pragma integrity_check").fetchone() == ("ok",)
    for kind, years in [("even", [1990, 1992, 1994]), ("odd", [1991, 1993])]:
        spec = f"Rule AS 1990 1994 {kind} Mar Sun>=18 2:00s 0 -\n".encode()
        assert [int(r.split()[2]) for r in compatible(spec)] == years
    by_zone = defaultdict(dict)
    w = defaultdict(list)
    ids = {}
    for v, z, p in read(D / "roster.csv"):
        by_zone[z][v] = p
    for p, a, b, window in read(folder / "windows.csv"):
        assert len(w[p]) == int(a) < int(b)
        w[p].extend([ids.setdefault(window, chr(len(ids) + 1))] * (int(b) - int(a)))
    assert set(map(len, w.values())) == {18262}
    profiles = {p: "".join(bits) for p, bits in w.items()}
    del w
    horizon = index("2000-01-01")
    changes = defaultdict(dict)
    for z, v, d, n, x, y in db.execute(
        "select zone,edition,start_date,days,old_window,new_window from ledger"
    ):
        for j in range(index(d), index(d) + n):
            assert j not in changes[z, v]
            changes[z, v][j] = (ids[x], ids[y])
    totals = Counter()
    for z, n, status in db.execute("select * from cohort"):
        ed = by_zone[z]
        assert n == len(ed)
        if n != len(vs):
            assert status == "incomplete"
            continue
        assert status == "eligible"
        ever = set()
        count = 0
        first = prior = profiles[ed[vs[0]]][:horizon]
        for v in vs[1:]:
            nxt = profiles[ed[v]][:horizon]
            if prior != nxt:
                actual = {
                    i: (a, b) for i, (a, b) in enumerate(zip(prior, nxt)) if a != b
                }
                assert changes.pop((z, v)) == actual
                count += len(actual)
                ever.update(actual)
                totals[v] += len(actual)
            prior = nxt
        end = sum(a != b for a, b in zip(first, prior))
        assert (len(ever), end, len(ever) - end, count) == db.execute(
            "select ever,endpoint,returned,changes from paths where zone=?", (z,)
        ).fetchone()
    assert not changes
    assert all(
        totals[v] == n for v, n in db.execute("select edition,changed from steps")
    )
    tested = 0
    for y in range(2002, 2020):
        a, b = [max(v for v in vs if int(v[:4]) == t) for t in (y - 2, y + 2)]
        start, stop = [index(f"{yr}-01-01") for yr in [y, y + 1]]
        expected = {}
        for z, ed in by_zone.items():
            if not {a, b, vs[-1]} <= ed.keys():
                continue
            x, l, q = [profiles[ed[v]][start:stop] for v in (a, b, vs[-1])]
            if any(ids["NA"] in s for s in (x, l, q)):
                continue
            early = {i for i, c in enumerate(x) if c != q[i]}
            late = {i for i, c in enumerate(l) if c != q[i]}
            expected[z] = (a, b, len(q), len(early), len(late), len(early & late))
            tested += len(q)
        assert expected == {
            z: tuple(row)
            for z, *row in db.execute(
                "select zone,early,late,days,early_diff,late_diff,both_diff from horizons where year=?",
                (y,),
            )
        }
    assert tested == 2460129
    points = {(s, int(h)): int(x) for s, h, x in read(D / "hourly.csv")}
    assert len(points) == 246565
    matches = 0
    for s, d, x, y, step, gaps, num, den in db.execute(
        "select station,day,old_window,new_window,step_h,missing_n,delta_num,delta_den from contrasts"
    ):
        a, b = indexes(x, step), indexes(y, step)
        t = index(d) * 24
        assert gaps == sum((s, t + i) not in points for i in a | b)
        if gaps:
            assert num is None and den is None
        else:
            u, v = [
                Fraction(sum(points[s, t + i] for i in arr), 10 * len(arr))
                for arr in (a, b)
            ]
            assert v - u == Fraction(num, den)
        matches += 1
    count = 0
    for s, d, x, y, step, origin, grid, num, den in db.execute(
        "select station,day,old_window,new_window,step_h,origin_h,grid_changed,num,den from rotations join targets using(station,day)"
    ):
        start = index(d) * 24
        a, b = [
            [start + i for i in indexes(c, 1) if (start + i - origin) % step == 0]
            for c in (x, y)
        ]
        u, v = [
            Fraction(sum(points[s, h] for h in arr), 10 * len(arr)) for arr in (a, b)
        ]
        assert grid == (set(a) != set(b)) and v - u == Fraction(num, den)
        count += 1
    assert count == 9960 and matches == 9303
    assert db.execute("select count(*),sum(agrees) from evidence").fetchone() == (
        12,
        10,
    )
    assert db.execute(
        "select count(*),count(distinct zone),sum(primary_s<>bounded_zoneinfo_s) from probe_flags"
    ).fetchone() == (75, 9, 0)
    assert db.execute(
        "select identifiers,ever,complete,changed from diagnostics where sample='unflagged'"
    ).fetchone() == (313, 57981, 988, 832)
    for name in [
        "yearly",
        "paths",
        "weather",
        "timing",
        "diagnostics",
        "steps",
        "prefixes",
        "evidence",
        "horizon_scope",
        "ledger",
        "horizons",
        "segments",
        "contrasts",
        "probe_flags",
        "cohort",
    ]:
        with (folder / (name + ".csv")).open(encoding="utf8", newline="") as f:
            header, *values = csv.reader(f)
        cur = db.execute("select * from " + name)
        assert header == [r[0] for r in cur.description]
        assert sorted(values) == sorted(
            ["" if x is None else str(x) for x in row] for row in cur
        ), name
    print(
        f"PASS {len(vs)} editions, {sum(totals.values()):,} historical changes, {tested:,} horizon comparisons, {matches:,} weather contrasts, {count:,} matched phases, 15 CSV exports and diagnostics"
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "release")
