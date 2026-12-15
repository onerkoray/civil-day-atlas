"""Independent enumeration. Read published CSV and SQLite with Python only."""

import csv
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def members(w, p, o):
    return tuple(
        i
        for i in range(-86400 // p, 172800 // p)
        if any(a <= p * i + o < b for a, b in w)
    )


def calc(x):
    return sum(x), min(x), max(x)


def check_lab(folder):
    if not __debug__:
        raise ValueError("do not disable assertions")
    lab = folder / "lab"
    db = sqlite3.connect((lab / "lab.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    hist = sqlite3.connect(
        (folder / "history/revisions.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    assert db.execute("pragma integrity_check").fetchone() == ("ok",)
    for name in ["geometries", "cases", "grids", "trials", "effects"]:
        cur = db.execute(f"select * from {name} order by rowid")
        with (lab / (name + ".csv")).open(newline="", encoding="ascii") as f:
            reader = csv.reader(f)
            assert next(reader) == [c[0] for c in cur.description]
            for row, ref in zip(reader, cur, strict=True):
                assert row == list(map(str, ref))
    fields = "block,previous,version,zone,start_date,until_date,n_dates,old_window,new_window"
    assert sorted(hist.execute("select " + fields + " from events")) == sorted(
        db.execute("select " + fields + " from cases join geometries using(geometry)")
    )
    assert db.execute("select count(*) from trials").fetchone() == (110670,)
    assert db.execute("select count(*) from effects").fetchone() == (3880,)
    ends = Counter()
    agg = defaultdict(lambda: [F(), F(), F(), F()])
    verified = 0
    origin_count = 0
    for (
        gid,
        geo,
        p,
        lo,
        hi,
        m,
        n,
        c,
        bn,
        bd,
        bs,
        be,
        weight,
        w1,
        w2,
        mass,
    ) in db.execute("select * from exposure order by grid"):
        assert ends[geo, p] == lo < hi <= p
        ends[geo, p] = hi
        assert (
            db.execute(
                "select sum(n_dates) from cases where geometry=?", (geo,)
            ).fetchone()[0]
            == weight
        )
        a, b = (
            [tuple(map(int, piece.split(":"))) for piece in w.split("|")]
            for w in (w1, w2)
        )
        x, y = members(a, p, lo), members(b, p, lo)
        # A grid point may enter and leave inside a segment only if a boundary falls inside.
        assert not any(lo < t % p < hi for l, r in a + b for t in (l, r))
        assert x == members(a, p, hi - 1) and y == members(b, p, hi - 1)
        origin_count += hi - lo
        assert (len(x), len(y), len(set(x) & set(y))) == (m, n, c)
        union = sorted(set(x) | set(y))
        # Evaluate the positive coefficients of the signed difference directly.
        coefs = [F(i in y, n) - F(i in x, m) for i in union]
        assert sum(abs(k) for k in coefs) / 2 == F(bn, bd)
        assert bs == max(len(set(x) - set(y)), len(set(y) - set(x))) and be == (x != y)
        expected = {
            "constant": [0],
            "pulse": union,
            "dip": union,
            "daily": list(range(86400 // p)),
            "weekly": list(range(604800 // p)),
        }
        grouped = defaultdict(list)
        for signal, phase, d, s, l, h, t, k, r in db.execute(
            "select signal,phase,scale,old_sum,old_min,old_max,new_sum,new_min,new_max from trials where grid=? order by signal,phase",
            (gid,),
        ):
            assert phase == expected[signal][len(grouped[signal])]
            if signal in ("daily", "weekly"):
                assert d == (43200 if signal == "daily" else 302400) // p
                values = {i: d - abs((i - phase) % (2 * d) - d) for i in union}
            else:
                assert d == 1
                values = {
                    i: int(
                        signal == "constant"
                        or (signal == "pulse" and i == phase)
                        or (signal == "dip" and i != phase)
                    )
                    for i in union
                }
            assert calc([values[i] for i in x]) == (s, l, h)
            assert calc([values[i] for i in y]) == (t, k, r)
            v = (F(t - s, d), F(t, n * d) - F(s, m * d), F(k - l, d), F(r - h, d))
            assert (
                abs(v[0]) <= bs
                and abs(v[1]) <= F(bn, bd)
                and max(abs(v[2]), abs(v[3])) <= be
            )
            if (
                signal == "daily"
                and m == n == 86400 // p
                and x[-1] - x[0] == m - 1
                and y[-1] - y[0] == n - 1
            ):
                assert not any(v)
            grouped[signal].append(v)
            verified += 1
        for signal, phases in expected.items():
            rows = grouped[signal]
            assert len(rows) == len(phases)
            for metric, col in zip(
                ("sum", "mean", "min", "max"), zip(*rows), strict=True
            ):
                vals = [
                    sum(u != 0 for u in col),
                    sum(col),
                    sum(map(abs, col)),
                    max(map(abs, col)),
                ]
                count, changed, signed, absolute, peak, den = db.execute(
                    "select trials_n,changed,signed_num,absolute_num,peak_num,denominator from effects where grid=? and signal=? and measure=?",
                    (gid, signal, metric),
                ).fetchone()
                assert count == len(col) and vals == [
                    changed,
                    F(signed, den),
                    F(absolute, den),
                    F(peak, den),
                ]
                target = agg[p, signal, metric]
                for j in range(3):
                    target[j] += vals[j] * F(weight * (hi - lo), 22843 * p * count)
                target[3] = max(target[3], vals[3])
                if (signal, metric) in (("pulse", "max"), ("dip", "min")):
                    assert changed == len(set(x) ^ set(y))
    assert len(ends) == 176 and all(end == p for (_, p), end in ends.items())
    assert origin_count == 88 * 4500 and verified == 110670
    with (lab / "summary.csv").open(encoding="ascii") as f:
        rows = list(csv.reader(f))[1:]
    assert len(rows) == len(agg) == 40
    for p, s, m, *vals in rows:
        z = agg.pop((int(p), s, m))
        assert list(map(F, vals[4:])) == z
        assert vals[:4] == [format(float(v), ".12g") for v in z]
        assert db.execute(
            "select * from summary where cadence_s=? and signal=? and measure=?",
            (p, s, m),
        ).fetchone() == (int(p), s, m, *map(float, vals[:4]), *vals[4:])
    report = json.loads((lab / "report.json").read_bytes())
    assert report["cadences"]["3600"]["aligned_same_count_distinct"] == 22612
    assert report["cadences"]["900"]["aligned_same_count_distinct"] == 22611
    print(
        f"PASS {verified:,} paired trials, {origin_count:,} profile-origin combinations, 40 exact summaries, four bounds and CSV/SQLite agreement"
    )


if __name__ == "__main__":
    check_lab(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "release")
