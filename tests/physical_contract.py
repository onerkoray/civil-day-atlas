"""Enumerate UTC quarter hours independently of the Rust overlap integrator."""

import csv, sqlite3, sys
from pathlib import Path
from datetime import date
from collections import defaultdict
from fractions import Fraction

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from physical_source import verify, D
from depth_source import rows


def pieces(w):
    q = set()
    for span in w.split("|"):
        l, h = map(int, span.split(":"))
        assert l % 900 == h % 900 == 0 and h > l
        q.update(range(l // 900, h // 900))
    return q


def test(folder):
    if not __debug__:
        raise RuntimeError("assertions disabled")
    meta = verify()
    assert sum(x["hours"] for x in meta.values()) == 859104
    db = sqlite3.connect(
        (folder / "physical/physical.sqlite").as_uri() + "?mode=ro", uri=True
    )
    assert db.execute("pragma integrity_check").fetchone() == ("ok",)
    db.execute("attach database ? as prior", (str(folder / "depth/depth.sqlite"),))
    assert db.execute("select count(*) from targets").fetchone() == (5465,)
    assert db.execute(
        "select reason,count(*) from exclusions group by reason order by reason"
    ).fetchall() == [("empty_window", 1), ("year_edge", 28)]
    assert (
        db.execute("""select site,day from targets t join sites s using(site)
 where s.year=cast(substr(t.day,1,4) as integer) and s.cohort='linked'
 except select station,day from prior.targets""").fetchall()
        == []
    )
    assert db.execute("select count(*) from temperatures").fetchone() == (996,)
    assert db.execute("select count(*) from prior.targets").fetchone() == (3101,)
    for r in rows(D / "sites.csv"):
        if r["cohort"] == "extension":
            assert (
                int(r["year"])
                == db.execute(
                    "select year from prior.horizons where zone=? and year<2010 order by early_diff desc,year limit 1",
                    (r["zone"],),
                ).fetchone()[0]
            )
    points = defaultdict(dict)
    with (D / "hourly.csv").open() as f:
        reader = csv.reader(f)
        next(reader)
        for product, s, t, a, b, c in reader:
            group = points[product, s]
            k = int(t)
            assert k not in group
            group[k] = (int(a), int(b), int(c))
    assert sum(map(len, points.values())) == 859104
    n = 0
    for stem in ("", "guard_"):
        for s, d, mid, x, y in db.execute(
            f"select site,day,mid,old_window,new_window from {stem}targets"
        ):
            assert mid == (date.fromisoformat(d) - date(1970, 1, 1)).days * 24
            a, b = pieces(x), pieces(y)
            labels = {q // 4 for q in a | b}
            cuts = {
                i: (
                    [int(i * 4 + j in a) for j in range(4)],
                    [int(i * 4 + j in b) for j in range(4)],
                )
                for i in labels
            }
            flags = {i: [v - u for u, v in zip(*pair)] for i, pair in cuts.items()}
            aligned = all(sum(p) in (0, 4) for pair in cuts.values() for p in pair)
            cases = db.execute(
                f"select product,metric,aligned,missing,old_num,new_num,den,lo_num,hi_num,old_lo,old_hi,new_lo,new_hi from {stem}estimates where product in ('power','era5') and site=? and day=?",
                (s, d),
            ).fetchall()
            assert len(cases) == 8
            for p, k, whole, gaps, u, v, den, lo, hi, ol, oh, nl, nh in cases:
                assert not gaps and whole == aligned
                data = points[p, s]
                if k == "pressure":
                    arr = [
                        [data[mid + q // 4][2] for q in side if q % 4 == 0]
                        for side in (a, b)
                    ]
                    l, r = [Fraction(sum(part), 100 * len(part)) for part in arr]
                    assert (l, r, r - l, r - l) == tuple(
                        Fraction(i, den) for i in (u, v, lo, hi)
                    )
                else:
                    lag = int(p == "era5" and not k.endswith("_naive"))
                    vals = {
                        i: data[mid + i + lag][int(k.startswith("solar"))]
                        for i in labels
                    }
                    want = []
                    for arr in (
                        {i: cuts[i][0] for i in labels},
                        {i: cuts[i][1] for i in labels},
                        flags,
                    ):
                        want.extend(
                            sum(vals[i] * f(arr[i]) for i in labels)
                            for f in (sum, min, max)
                        )
                    assert den == 360000
                    assert [u, ol, oh, v, nl, nh, v - u, lo, hi] == [
                        w * (900 if i % 3 == 0 else 3600) for i, w in enumerate(want)
                    ]
                    if p == "power" and k == "precip" and aligned and not stem:
                        rounded = tuple(
                            sum(
                                10 * ((vals[q // 4] + 5) // 10)
                                for q in side
                                if q % 4 == 0
                            )
                            for side in (a, b)
                        )
                        assert (
                            rounded
                            == db.execute(
                                "select old_centi,new_centi from quantized where site=? and day=?",
                                (s, d),
                            ).fetchone()
                        )
                n += 1
    assert n == 43944
    assert db.execute("select count(*) from wet").fetchone() == (32109,)
    for t, pm, em, po, pn, eo, en in db.execute(
        "select cut_centi,power_move,era5_move,power_old,power_new,era5_old,era5_new from wet"
    ):
        move = lambda l, r: (
            int(Fraction(str(r)) >= Fraction(t, 100))
            - int(Fraction(str(l)) >= Fraction(t, 100))
        )
        assert (pm, em) == (move(po, pn), move(eo, en))
    assert db.execute(
        "select cohort,power_n,era5_n,joint from sweep where cut_centi=100 order by cohort"
    ).fetchall() == [("extension", 20, 15, 0), ("linked", 13, 13, 0)]
    assert db.execute(
        "select count(*),sum(changed),min(old_value)>0 from main where metric='solar'"
    ).fetchone() == (10930, 0, 1)
    assert db.execute(
        "select product,delta from year_edges where metric='solar' and delta<>0 order by product"
    ).fetchall() == [("era5", 337.0), ("power", 251.21)]
    assert db.execute(
        "select sum(definite),sum(changed) from main where aligned=0 and metric='precip'"
    ).fetchone() == (0, 875)
    for f in sorted((folder / "physical").glob("*.csv")):
        cur = db.execute("select * from " + f.stem)
        with f.open(encoding="utf8", newline="") as src:
            reader = csv.reader(src)
            assert next(reader) == [v[0] for v in cur.description]
            assert sorted(reader) == sorted(
                ["" if x is None else str(x) for x in row] for row in cur
            ), f
    print(
        f"PASS {n:,} primary, diagnostic and year-edge estimates, 32,109 threshold checks, 996 matched temperature dates, 859,104 hourly labels, SQL and CSV parity"
    )


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "release")
