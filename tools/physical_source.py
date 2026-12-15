"""Study 07. Normalize hourly labels without overwriting provider time conventions."""

import zipfile
import argparse, csv, io, json
from pathlib import Path
from datetime import date, datetime, timedelta
from decimal import Decimal
from functools import cache
from snapshot import check, sha, ROOT
from history_source import manifest
from depth_source import rows

D = ROOT / "physical"
POWER = "https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=PRECTOTCORR,ALLSKY_SFC_SW_DWN,PS&community=RE&longitude={lon}&latitude={lat}&start={year}0101&end={year}1231&format=JSON&time-standard=UTC"
ERA = "https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={year}-01-01&end_date={year}-12-31&hourly=precipitation,shortwave_radiation,surface_pressure&models=era5&timezone=GMT&elevation=nan&cell_selection=nearest"


def jobs():
    for r in [*rows(D / "sites.csv"), *rows(D / "guards.csv")]:
        for product, url in [("power", POWER), ("era5", ERA)]:
            fn = f"{product}-{r['site']}-{r['year']}.json"
            yield fn, url.format(**r), r, product


@cache
def stamps(year, product):
    t = datetime(year, 1, 1)
    fmt = "%Y%m%d%H" if product == "power" else "%Y-%m-%dT%H:%M"
    return [
        (t + timedelta(hours=i)).strftime(fmt)
        for i in range((datetime(year + 1, 1, 1) - t).days * 24)
    ]


def scale(raw, k):
    if raw is None:
        return ""
    x = Decimal(str(raw)) * k
    check(
        x.is_finite() and x == int(x) and 0 <= x <= 250000,
        "unexpected value / precision",
    )
    return int(x)


def normalize(blob, r, product):
    obj = json.loads(blob)
    year = int(r["year"])
    labels = stamps(year, product)
    hour0 = (date(year, 1, 1) - date(1970, 1, 1)).days * 24
    if product == "power":
        header = obj["header"]
        check(
            header["time_standard"] == "UTC" and header["fill_value"] == -999,
            "POWER convention",
        )
        check(set(header["sources"]) == {"MERRA2", "SYN1DEG"}, "POWER sources")
        check(
            {k: v["units"] for k, v in obj["parameters"].items()}
            == {"PRECTOTCORR": "mm/hour", "ALLSKY_SFC_SW_DWN": "Wh/m^2", "PS": "kPa"},
            "POWER units",
        )
        data = obj["properties"]["parameter"]
        columns = [data[n] for n in ("PRECTOTCORR", "ALLSKY_SFC_SW_DWN", "PS")]
        check(all(set(c) == set(labels) for c in columns), "POWER time keys")
        series = ([None if c[t] == -999 else c[t] for c in columns] for t in labels)
        lon, lat, elevation = obj["geometry"]["coordinates"]
        info = dict(header=header, messages=obj.get("messages", []))
    else:
        check(
            obj["utc_offset_seconds"] == 0 and obj["timezone"] in ("GMT", "UTC"),
            "ERA5 time",
        )
        check(
            obj["hourly_units"]
            == dict(
                time="iso8601",
                precipitation="mm",
                shortwave_radiation="W/m²",
                surface_pressure="hPa",
            ),
            "ERA5 units",
        )
        data = obj["hourly"]
        check(data["time"] == labels, "ERA5 time keys")
        series = zip(
            data["precipitation"],
            data["shortwave_radiation"],
            data["surface_pressure"],
            strict=True,
        )
        lon, lat, elevation = obj["longitude"], obj["latitude"], obj["elevation"]
        info = dict(timezone=obj["timezone"])
    check(
        abs(lat - float(r["lat"])) < 0.5 and abs(lon - float(r["lon"])) < 0.5,
        "point mismatch",
    )
    info.update(response_lat=lat, response_lon=lon, response_elevation=elevation)
    f = io.StringIO(newline="")
    w = csv.writer(f, lineterminator="\n")
    missing = [0, 0, 0]
    for i, (a, b, c) in enumerate(series):
        vals = [
            scale(a, 100),
            scale(b, 100),
            scale(c, 1000 if product == "power" else 100),
        ]
        for j, x in enumerate(vals):
            missing[j] += int(x == "")
        w.writerow([product, r["site"], hour0 + i, *vals])
    check(i + 1 == len(labels), "hour count")
    content = f.getvalue().encode()
    return content, dict(
        **info, hours=len(labels), missing=missing, normalized_sha256=sha(content)
    )


def extract(directory, dest, pins=None):
    entries = []
    changed = []
    with (dest / "hourly.csv").open("wb") as out:
        out.write(
            b"product,site,label_hour,precip_centi_mm,solar_centi_wh_m2,pressure_centi_hpa\n"
        )
        for filename, url, r, product in jobs():
            blob = (directory / filename).read_bytes()
            data, meta = normalize(blob, r, product)
            item = dict(file=filename, url=url, sha256=sha(blob), **meta)
            entries.append(item)
            if pins:
                old = pins[filename]
                check(
                    old["normalized_sha256"] == meta["normalized_sha256"],
                    "values changed " + filename,
                )
                check(
                    all(old[k] == item[k] for k in item if k != "sha256"),
                    "metadata changed " + filename,
                )
                if old["sha256"] != item["sha256"]:
                    changed.append(filename)
            out.write(data)
    if pins is None:
        (dest / "sources.json").write_bytes(
            (json.dumps(entries, indent=2, ensure_ascii=False) + "\n").encode()
        )
    return changed


def verify():
    check(
        manifest(D) == json.loads((D / "lock.json").read_bytes()),
        "study 07 input mismatch",
    )
    entries = json.loads((D / "sources.json").read_bytes())
    check(
        len(entries) == 98
        and [(x["file"], x["url"]) for x in entries]
        == [(f, u) for f, u, _, _ in jobs()],
        "request list",
    )
    return {x["file"]: x for x in entries}


if __name__ == "__main__":
    import tempfile

    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--archive-dir", type=Path)
    group.add_argument("--bundled", action="store_true")
    parser.add_argument("--strict-bytes", action="store_true")
    a = parser.parse_args()
    pins = verify()
    if a.bundled:
        with (
            zipfile.ZipFile(D / "responses.zip") as bundle,
            tempfile.TemporaryDirectory() as td,
        ):
            check(sorted(bundle.namelist()) == sorted(pins), "expected response files")
            changed = extract(zipfile.Path(bundle), Path(td), pins)
            check(
                not changed
                and (Path(td) / "hourly.csv").read_bytes()
                == (D / "hourly.csv").read_bytes(),
                "response replay mismatch",
            )
            print("PASS 98 pinned JSON responses re-extracted byte for byte")
    elif a.strict_bytes and not a.archive_dir:
        parser.error("--strict-bytes requires --archive-dir")
    if a.archive_dir:
        with tempfile.TemporaryDirectory() as td:
            changed = extract(a.archive_dir, Path(td), pins)
            check(
                (Path(td) / "hourly.csv").read_bytes()
                == (D / "hourly.csv").read_bytes(),
                "normalized values differ",
            )
            check(not a.strict_bytes or not changed, "raw bytes changed")
            print(
                "PASS 98 normalized payloads. Responses differing in raw bytes:",
                len(changed),
            )
            for f in changed:
                print(f)
    print("PASS study 07 pins, roster and unit conventions")
