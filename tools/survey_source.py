"""Offline replay of the study 08 sample and the precipitation series."""

from datetime import datetime, timedelta
from decimal import Decimal
import hashlib, json, zipfile, sys
from draw import D, rows
from snapshot import check


def sha(x):
    return hashlib.sha256(x).hexdigest()


def verify():
    pins = json.loads((D / "lock.json").read_bytes())
    check(
        len(pins) == 7 and all(sha((D / k).read_bytes()) == v for k, v in pins.items()),
        "study 08 digest",
    )
    return json.loads((D / "sources.json").read_bytes())


def extract(r, blob):
    data = json.loads(blob)
    check(
        data["timezone"] in {"UTC", "GMT"} and data["utc_offset_seconds"] == 0,
        "UTC labels",
    )
    check(
        data["hourly_units"] == {"time": "iso8601", "precipitation": "mm"}, "ERA5 units"
    )
    t = datetime.fromisoformat(r["first"])
    n = (datetime.fromisoformat(r["last"]) - t).days * 24 + 24
    labels = data["hourly"]["time"]
    vals = data["hourly"]["precipitation"]
    check(len(vals) == len(labels) == n, "response length")
    z = (t - datetime(1970, 1, 1)).days * 24
    points = {}
    for i, (k, v) in enumerate(zip(labels, vals, strict=True)):
        check(
            k == (t + timedelta(hours=i)).isoformat(timespec="minutes"),
            "unexpected hour",
        )
        check(v is not None, "null precipitation")
        x = Decimal(str(v)) * 100
        check(0 <= x <= 100000 and x == int(x), "rain precision")
        points[z + i] = int(x)
    meta = dict(
        **r,
        sha256=sha(blob),
        hours=n,
        grid_lat=data["latitude"],
        grid_lon=data["longitude"],
        elevation=data["elevation"],
        values_sha256=sha(",".join(map(str, points.values())).encode()),
    )
    return meta, points


def panel():
    pins = verify()
    jobs = list(rows(D / "draw.csv"))
    check(len(pins) == len(jobs) == 117, "source count")
    with zipfile.ZipFile(D / "responses.zip") as f:
        check(sorted(f.namelist()) == sorted(r["file"] for r in jobs), "response names")
        for r, p in zip(jobs, pins, strict=True):
            meta, points = extract(r, f.read(r["file"]))
            check(meta == p, "source metadata")
            yield r, points


if __name__ == "__main__":
    if "--catalogue" in sys.argv:
        import duckdb, tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            q = duckdb.sql(
                """select id,timezone,latitude,longitude from read_parquet(?) where timezone is not null and latitude between -90 and 90 and longitude between -180 and 180 order by timezone,id""",
                params=[str(D / "stations.parquet")],
            )
            p = Path(td) / "catalogue.csv"
            q.write_csv(str(p), header=True)
            check(p.read_bytes() == (D / "catalogue.csv").read_bytes(), "catalogue")
            print("PASS catalogue projection")
    print(
        "PASS 117 ERA5 responses and",
        sum(len(t) for _, t in panel()),
        "hourly precipitation labels",
    )
