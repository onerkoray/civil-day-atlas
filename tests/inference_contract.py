"""Reconstruct study 08 from raw end labels, then check the sample and estimators."""

from pathlib import Path
from datetime import datetime, timedelta
from fractions import Fraction
from collections import defaultdict
from hashlib import sha256
import math, statistics, sqlite3, json, zipfile, csv, sys

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "inference"


def test(folder):
    if not __debug__:
        raise RuntimeError("assertions disabled")
    out = folder / "inference"
    db = sqlite3.connect((out / "inference.sqlite").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    one = lambda q: db.execute(q).fetchone()
    assert one("pragma integrity_check")[0] == "ok"
    assert tuple(
        one(
            "select sum(calendar_days),sum(revised),sum(whole),sum(eligible),sum(units),sum(selected),sum(observed),sum(previous),sum(known_duration) from scope"
        )
    ) == (2460129, 77764, 73389, 66995, 484, 117, 16492, 4587, 861)
    assert tuple(
        one(
            "select count(distinct zone),sum(wet),sum(changed),sum(duration) from daily"
        )
    ) == (73, 195, 3969, 198)
    assert one("select count(*) from switches")[0] == 195
    assert (
        one(
            "select count(*) from frame where population>0 and (position<=draws)<>chosen"
        )[0]
        == 0
    )
    assert (
        one("select count(*) from frame where diff<>edge+empty+partial+aligned")[0] == 0
    )
    hashkey = lambda s: sha256(s.encode()).digest()
    groups = defaultdict(list)
    for u in db.execute("select * from frame where population>0"):
        groups[u["stratum"]].append(u)
    assert len(groups) == 17
    for g in groups.values():
        order = sorted(
            g,
            key=lambda r: hashkey(
                f"f80f40a211861ac2a4a73041d4bd8714|{r['zone']}|{r['year']}"
            ),
        )
        for i, u in enumerate(order, 1):
            assert u["position"] == i and u["draws"] == min(
                len(g), max(4, math.ceil(len(g) / 5))
            )
            assert u["population"] == len(g)
    clusters = {}
    with zipfile.ZipFile(D / "responses.zip") as z:
        for m in json.loads((D / "sources.json").read_text()):
            blob = z.read(m["file"])
            assert sha256(blob).hexdigest() == m["sha256"]
            series = json.loads(blob)["hourly"]
            q = db.execute(
                "select * from frame where zone=? and year=? and chosen=1",
                (m["zone"], m["year"]),
            ).fetchone()
            assert (
                q["site"] == m["site"]
                and abs(float(q["lat"]) - m["grid_lat"]) < 0.13
                and abs(float(q["lon"]) - m["grid_lon"]) < 0.13
            )
            data = dict(zip(series["time"], series["precipitation"], strict=True))
            counts = [0, 0, 0]
            n = 0
            for r in db.execute(
                "select * from daily where zone=? and year=?", (q["zone"], q["year"])
            ):
                mid = datetime.fromisoformat(r["day"])

                def total(w):
                    seconds = [tuple(map(int, x.split(":"))) for x in w.split("|")]
                    assert all(a % 3600 == b % 3600 == 0 for a, b in seconds)
                    keys = [
                        (mid + timedelta(hours=i)).isoformat(timespec="minutes")
                        for i in range(-23, 49)
                        if any(a < i * 3600 <= b for a, b in seconds)
                    ]
                    return sum(round(data[x] * 100) for x in keys), len(keys)

                a, x = total(r["early"])
                b, y = total(r["reference"])
                assert a == r["old_centi"] and b == r["new_centi"]
                events = [(a < 100) != (b < 100), a != b, x != y]
                assert events == [r[k] for k in ("wet", "changed", "duration")]
                counts = [s + t for s, t in zip(counts, events)]
                n += 1
            assert q["aligned"] == n and q["duration"] == counts[2]
            clusters[q["zone"], q["year"]] = counts
    assert len(clusters) == 117
    for i, name in enumerate(("wet", "changed", "duration")):
        ht = var = Fraction()
        for g in groups.values():
            x = [clusters[u["zone"], u["year"]][i] for u in g if u["chosen"]]
            n, N = len(x), len(g)
            ht += sum(x) * Fraction(N, n)
            if N > n:
                var += sum((a - b) ** 2 for a in x for b in x) * Fraction(
                    N * (N - n), 2 * n * n * (n - 1)
                )
        r = one(f"select * from estimates where metric='{name}'")
        assert (
            abs(float(ht / 66995) - r["estimate"]) < 1e-12
            and abs(math.sqrt(var) / 66995 - r["se"]) < 1e-12
        )
        assert abs(r["boot_se"] / r["se"] - 1) < 0.04
        q = [
            t[0] / 66995
            for t in db.execute(f"select {'abc'[i]} from draws where scheme='survey'")
        ]
        lo, hi = statistics.quantiles(q, n=40, method="inclusive")[::38]
        assert abs(lo - r["boot_low"]) < 1e-9 and abs(hi - r["boot_high"]) < 1e-9
    assert tuple(one("select count(*),count(distinct scheme) from draws")) == (
        209979,
        21,
    )
    for row in db.execute("select * from sensitivity"):
        key = "_".join(row[k] for k in ("cohort", "metric", "method"))
        assert tuple(
            db.execute(
                "select count(*),sum(a),sum(b),sum(c) from blocks where scheme=?",
                (key,),
            ).fetchone()
        ) == tuple(row[k] for k in ("blocks", "power", "era5", "dates"))
        q = [
            (a - b) / c
            for a, b, c in db.execute("select a,b,c from draws where scheme=?", (key,))
        ]
        lo, hi = statistics.quantiles(q, n=40, method="inclusive")[::38]
        assert (
            len(q) == 9999
            and abs(lo - row["boot_low"]) < 1e-9
            and abs(hi - row["boot_high"]) < 1e-9
        )
    assert tuple(one("select count(*),sum(covered) from calibration")) == (4999, 4727)
    assert all(
        (abs(r[0] - 861 / 66995) <= 1.95996398454 * r[1]) == r[2]
        for r in db.execute("select estimate,se,covered from calibration")
    )
    assert tuple(
        one("select pairs,joint_changes,opposite from lag_pairs where lag=1")
    ) == (16342, 2692, 2114)
    for file in out.glob("*.csv"):
        with file.open(encoding="utf8", newline="") as f:
            data = csv.reader(f)
            head = next(data)
            cursor = db.execute("select * from " + file.stem)
            assert head == [x[0] for x in cursor.description]

            def fingerprint(row):
                return tuple(
                    ""
                    if x is None
                    else round(x, 10)
                    if isinstance(x, float)
                    else str(x)
                    for x in row
                )

            binary = {fingerprint(t) for t in cursor}
            reals = [
                i for i, s in enumerate(next(iter(binary))) if isinstance(s, float)
            ]
            for t in data:
                for j in reals:
                    if t[j]:
                        t[j] = float(t[j])
                if file.stem == "estimates" and t[-1]:
                    t[-1] = float(t[-1])
                binary.remove(fingerprint(t))
            assert not binary
    db.close()
    print(
        "PASS 117 sampled units, 16,492 daily aggregates from ERA5 end labels, three exact design estimates and variances, 209,979 resamples, 4,999 validation draws and all CSV/SQLite records"
    )


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "release")
