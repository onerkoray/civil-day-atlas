"""Validate clocks, metadata and original UTC labels before attempting numerical replay."""

import json, zipfile
from decimal import Decimal
from datetime import date, datetime, timedelta
from holdout import D
from draw import ROOT, rows
from snapshot import sha, check


def unpack(r, blob):
    x = json.loads(blob, parse_float=Decimal)
    dt = datetime.fromisoformat(r["first"])
    n = ((datetime.fromisoformat(r["last"]) - dt).days + 1) * 24
    seq = [dt + timedelta(hours=i) for i in range(n)]
    if r["product"] == "power":
        h = x["header"]
        check(
            h["time_standard"] == "UTC"
            and h["sources"] == ["MERRA2"]
            and h["api"]["version"] == "v2.10.5"
            and x["parameters"]["PRECTOTCORR"]["units"] == "mm/hour",
            "POWER convention",
        )
        v = x["properties"]["parameter"]["PRECTOTCORR"]
        keys = [t.strftime("%Y%m%d%H") for t in seq]
        check(sorted(v) == keys, "POWER time")
        vals = [v[k] for k in keys]
        lon, lat = x["geometry"]["coordinates"][:2]
    else:
        check(
            x["utc_offset_seconds"] == 0
            and x["timezone"] in ("UTC", "GMT")
            and x["hourly_units"] == dict(time="iso8601", precipitation="mm"),
            "ERA5 convention",
        )
        check(
            x["hourly"]["time"] == [t.isoformat(timespec="minutes") for t in seq],
            "ERA5 time",
        )
        vals = x["hourly"]["precipitation"]
        lat, lon = x["latitude"], x["longitude"]
    check(
        len(vals) == n
        and all(
            v is not None and 0 <= v <= 1000 and v * 100 == int(v * 100) for v in vals
        ),
        "invalid precipitation " + r["file"],
    )
    amounts = [int(v * 100) for v in vals]
    meta = dict(
        **r,
        sha256=sha(blob),
        labels=n,
        latitude=str(lat),
        longitude=str(lon),
        values_sha256=sha(" ".join(map(str, amounts)).encode()),
    )
    return meta, (dt.date() - date(1970, 1, 1)).days * 24, amounts


def locks():
    return {
        f.name: sha(f.read_bytes())
        for f in sorted(D.iterdir())
        if f.name != "lock.json"
    }


def freeze(source):
    data = []
    with zipfile.ZipFile(D / "responses.zip", "w") as archive:
        for r in rows(D / "requests.csv"):
            name = r["file"]
            blob = (source / name).read_bytes()
            data.append(unpack(r, blob)[0])
            archive.writestr(
                zipfile.ZipInfo(name, (2026, 12, 14, 0, 0, 0)),
                blob,
                compress_type=zipfile.ZIP_DEFLATED,
            )
    (D / "sources.json").write_bytes((json.dumps(data, indent=2) + "\n").encode())
    (D / "lock.json").write_bytes((json.dumps(locks(), indent=2) + "\n").encode())


def sources():
    check(locks() == json.loads((D / "lock.json").read_bytes()), "study 09 pins")
    for line in (D / "plan.sha256").read_text().splitlines():
        digest, name = line.split()
        check(sha((ROOT / name).read_bytes()) == digest, "fixed plan")
    pins = json.loads((D / "sources.json").read_bytes())
    with zipfile.ZipFile(D / "responses.zip") as z:
        check(len(z.namelist()) == len(pins) == 216, "response count")
        for r, ref in zip(rows(D / "requests.csv"), pins, strict=True):
            meta, start, v = unpack(r, z.read(r["file"]))
            check(meta == ref, "source mismatch")
            yield meta, start, v


if __name__ == "__main__":
    print(
        "PASS study 09 inputs and",
        sum(len(v) for _, _, v in sources()),
        "source labels",
    )
