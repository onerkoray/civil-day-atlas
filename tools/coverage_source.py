"""Read pinned archive copies. Network creation is intentionally separate from reproduction."""

import argparse
import csv
import gzip
import io
import json
import sqlite3
import zipfile
from collections import Counter
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from snapshot import ROOT, check
from weather_source import BASE, HOST, needed, sha

C = ROOT / "coverage"
CA = "https://api.weather.gc.ca/collections/climate-hourly/items?CLIMATE_IDENTIFIER={0}&datetime={1}-01-01T00:00:00Z/{1}-12-31T23:00:00Z&limit=10000&f=csv"
DWD = "https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/hourly/air_temperature/historical/stundenwerte_TU_01420_19810101_20251231_hist.zip"
ALLOW = {"isd_lite", "metar", "ghcnh", "dwd_hourly", "dwd_poi", "eccc_hourly"}


def sites():
    with (C / "sites.csv").open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def hour(stamp):
    check(stamp.minute == stamp.second == stamp.microsecond == 0, "unexpected sub-hour")
    return (stamp.date() - BASE).days * 24 + stamp.hour


def temp(s):
    x = Decimal(s) * 10
    check(
        x.is_finite() and -900 <= x <= 600 and int(x) == x, "temperature out of range"
    )
    return int(x)


def observations(blob, design, year, key, flags):
    if design == "check":
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            note = z.read("Metadaten_Parameter_tu_stunde_01420.txt").decode("latin1")
            check(
                any(
                    "20010401;20260418" in l and "TT_TU" in l and "in UTC" in l
                    for l in note.splitlines()
                ),
                "time convention",
            )
            data = z.read("produkt_tu_stunde_19810101_20251231_01420.txt").decode(
                "latin1"
            )
        for l in data.splitlines()[1:]:
            s, d, q, t, *_ = map(str.strip, l.split(";"))
            if not d.startswith(str(year)):
                continue
            check(int(s) == 1420, "DWD station")
            flags["QN_" + q] += 1
            if Decimal(t) != -999:
                yield hour(datetime.strptime(d, "%Y%m%d%H")), temp(t), "DWD_CDC"
        return
    if design == "archive":
        for r in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"))):
            check(
                r["CLIMATE_IDENTIFIER"] == key and int(r["LOCAL_YEAR"]) == year,
                "station-year mismatch",
            )
            flags[r["TEMP_FLAG"] or ("unflagged" if r["TEMP"] else "empty")] += 1
            if r["TEMP"] and not r["TEMP_FLAG"]:
                yield (
                    hour(datetime.fromisoformat(r["UTC_DATE"])),
                    temp(r["TEMP"]),
                    "ECCC",
                )
        return
    for r in csv.DictReader(io.StringIO(gzip.decompress(blob).decode("utf8"))):
        if not r["temp"]:
            continue
        src = r["temp_source"]
        flags[src] += 1
        if src not in ALLOW or (design == "historical" and src != "isd_lite"):
            continue
        stamp = datetime(*(int(r[f]) for f in ["year", "month", "day", "hour"]))
        check(stamp.year == year, "wrong station-year file")
        yield hour(stamp), temp(r["temp"]), src


def derive(folder, unavailable):
    db = sqlite3.connect(
        (ROOT / "release/history/revisions.sqlite").as_uri() + "?mode=ro", uri=True
    )
    table = io.StringIO(newline="")
    w = csv.writer(table, lineterminator="\n")
    w.writerow(["site", "utc_hour", "tenths_c", "provider"])
    pins = []
    for site in sites():
        code, key, design = site["site"], site["source_id"], site["design"]
        subset = design in ("historical", "archive")
        req = needed(db, {**site, "station": code}) if subset else {}
        wanted = set().union(*req.values())
        taken = set()
        for year in sorted(req) if subset else [2024]:
            if design == "archive":
                path, url = f"ca/{key}-{year}.csv", CA.format(key, year)
            elif design == "check":
                path, url = "dwd.zip", DWD
            else:
                path, url = f"raw/{key}-{year}.gz", HOST.format(year, key)
            entry = dict(site=code, year=year, path=path, url=url)
            pins.append(entry)
            if path in unavailable:
                check(design == "historical", "unexpected absence")
                entry.update(status="404", retained=0)
                continue
            blob = (folder / path).read_bytes()
            counts = Counter()
            rows = []
            for h, x, source in observations(blob, design, year, key, counts):
                if subset and h not in wanted:
                    continue
                check(h not in taken, f"duplicate {code} {h}")
                taken.add(h)
                rows.append((code, h, x, source))
            w.writerows(sorted(rows))
            entry.update(
                status="read",
                sha256=sha(blob),
                retained=len(rows),
                screen=dict(sorted(counts.items())),
            )
    db.close()
    return pins, table.getvalue().encode()


def verify(archive=None):
    pins = json.loads((C / "sources.json").read_bytes())
    for name in ("sites.csv", "hourly.csv", "NOTICE.md"):
        check(
            pins["derived"][name] == sha((C / name).read_bytes()),
            "coverage digest mismatch " + name,
        )
    files = pins["archives"]
    check(
        len(files) == len({r["path"] for r in files}) and len(sites()) == 76,
        "unexpected roster",
    )
    if archive:
        raw, data = derive(archive, {r["path"] for r in files if r["status"] == "404"})
        check(
            raw == files and sha(data) == pins["derived"]["hourly.csv"],
            "coverage re-extraction mismatch",
        )
    return pins


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive-dir", type=Path)
    a = p.parse_args()
    verify(a.archive_dir)
    print(
        "PASS normalized observation digests"
        + (" and available archive replay" if a.archive_dir else "")
    )
