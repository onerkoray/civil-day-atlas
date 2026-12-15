"""Independent arithmetic oracle. Assign raw interval midpoints to local dates."""

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from collections import defaultdict, Counter
from decimal import Decimal
from hashlib import sha256
import sys, io, json, csv, sqlite3, zipfile

ROOT = Path(__file__).resolve().parents[1]


def test(folder):
    if not __debug__:
        raise RuntimeError("assertions disabled")
    out = folder / "benchmark"
    db = sqlite3.connect((out / "benchmark.sqlite").as_uri() + "?mode=ro", uri=True)
    one = lambda q: db.execute(q).fetchone()
    assert one("pragma integrity_check") == ("ok",)
    assert one("select sum(dates),sum(probes) from calendar") == (73389, 31704048)
    assert one(
        "select count(*),count(distinct zone),sum(gap<>rounding_term+residual_term) from paired"
    ) == (12008, 42, 0)
    assert one("select count(*) from totals") == (64524,)
    prior = sqlite3.connect(
        (folder / "inference/inference.sqlite").as_uri() + "?mode=ro", uri=True
    )
    banned = {
        r[0]
        for r in prior.execute("select distinct zone from frame where chosen or prior")
    }
    assert {r[0] for r in db.execute("select distinct zone from paired")} == {
        r[0]
        for r in prior.execute("select distinct zone from frame where population>0")
    } - banned
    editions = {
        (z, y): v
        for z, y, v in prior.execute(
            "select zone,year,edition from frame where population>0"
        )
    }
    prior.close()
    with zipfile.ZipFile(ROOT / "benchmarks/slim.zip") as z:
        zones = {n: ZoneInfo.from_file(io.BytesIO(z.read(n))) for n in z.namelist()}
    truth = {}
    ticks = 0
    for sample, path in [("replay", "inference"), ("holdout", "benchmarks")]:
        p = ROOT / path
        with zipfile.ZipFile(p / "responses.zip") as z:
            for r in json.loads((p / "sources.json").read_bytes()):
                blob = z.read(r["file"])
                assert sha256(blob).hexdigest() == r["sha256"]
                obj = json.loads(blob, parse_float=Decimal)
                zone = r["zone"]
                clocks = [
                    zones[v + "/" + zone]
                    for v in [editions[zone, int(r["year"])], "2026f"]
                ]
                power = "properties" in obj
                if power:
                    series = obj["properties"]["parameter"]["PRECTOTCORR"]
                    hours = (
                        (k[:4] + "-" + k[4:6] + "-" + k[6:8] + "T" + k[8:] + ":00", v)
                        for k, v in series.items()
                    )
                else:
                    hours = zip(
                        obj["hourly"]["time"],
                        obj["hourly"]["precipitation"],
                        strict=True,
                    )
                data = defaultdict(lambda: [0, 0])
                for label, v in hours:
                    t = int(
                        (
                            datetime.fromisoformat(label) - datetime(1970, 1, 1)
                        ).total_seconds()
                    )
                    ticks += 1
                    x = int(v * 100)
                    assert 0 <= x == v * 100
                    for i, tz in enumerate(clocks):
                        d = datetime.fromtimestamp(
                            t + (1800 if power else -1800), tz
                        ).date()
                        data[d, "power" if power else "era5"][i] += x
                        if power:
                            data[d, "rounded"][i] += (
                                int(
                                    (Decimal(v) * 10).to_integral_value(
                                        rounding="ROUND_HALF_UP"
                                    )
                                )
                                * 10
                            )
                        elif sample == "holdout":
                            data[
                                datetime.fromtimestamp(t + 1800, tz).date(), "shifted"
                            ][i] += x
                for (d, m), totals in data.items():
                    if d.year == int(r["year"]) and (d.month, d.day) not in [
                        (1, 1),
                        (12, 31),
                    ]:
                        k = sample, zone, str(d), m
                        assert k not in truth
                        truth[k] = totals
    assert ticks == 1516392
    for sample, z, d, m, a, b, w, delta in db.execute("select * from totals"):
        assert (
            [a, b] == truth[sample, z, d, m]
            and delta == b - a
            and w == int(b >= 100) - int(a >= 100)
        )
    pairs = list(db.execute("select e0,e1,p0,p1 from paired"))
    for c, n, era, power, joint, either, same, opposite in db.execute(
        "select * from sweep"
    ):
        moves = [
            (int(b >= c) - int(a >= c), int(y >= c) - int(x >= c))
            for a, b, x, y in pairs
        ]
        assert (
            len(moves) == n
            and era == sum(bool(e) for e, p in moves)
            and power == sum(bool(p) for e, p in moves)
        )
        assert joint == sum(bool(e * p) for e, p in moves) and either == sum(
            bool(e or p) for e, p in moves
        )
        assert (
            opposite == sum(e * p == -1 for e, p in moves) and same == joint - opposite
        )
    assert one(
        "select era_wet,power_wet,joint,either,era_changes,power_changes,rounded_changes from pooled"
    ) == (197, 207, 20, 384, 3259, 7255, 4247)
    assert one(
        "select zone from deletions cross join audit where era_rate between low and high"
    ) == ("Antarctica/Casey",)
    assert dict(db.execute("select test,met from scorecard")) == dict(
        transfer=0, native=1, rounded=1, overlap=1
    )
    assert one(
        "select dates,era_wet,casey_dates from shift_rates where sample='holdout' and lost=3 and gained=3"
    ) == (1325, 56, 1325)
    for f in out.glob("*.csv"):
        with f.open(newline="", encoding="utf8") as h:
            reader = csv.reader(h)
            query = db.execute("select * from " + f.stem)
            assert next(reader) == [x[0] for x in query.description]
            assert Counter(map(tuple, reader)) == Counter(
                tuple("" if v is None else str(v) for v in row) for row in query
            ), f
    db.close()
    print(
        "PASS 1,516,392 hourly labels, 64,524 total pairs, five thresholds, 42 zones, negative transfer result, CSV and SQLite parity"
    )


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "release")
