"""Audit the frozen Meteostat subset. No download is needed to reproduce the study."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import sqlite3
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from revisions import parts
from snapshot import ROOT, check

SOURCE = ROOT / "observations"
INDEX = "https://data.meteostat.net/stations.parquet"
HOST = "https://data.meteostat.net/hourly/{}/{}.csv.gz"
BASE = date(1970, 1, 1)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def roster():
    with (SOURCE / "stations.csv").open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def events(db, station):
    for block, previous, version, start, n, old, new in db.execute(
        """SELECT block,previous,version,start_date,n_dates,old_window,new_window
            FROM events WHERE zone=? ORDER BY start_date,version""",
        (station["zone"],),
    ):
        for i in range(n):
            day = date.fromisoformat(start) + timedelta(days=i)
            yield (
                station["station"],
                day.isoformat(),
                (day - BASE).days * 24,
                block,
                previous,
                version,
                old,
                new,
            )


def needed(db, station):
    target = {}
    for _, _, mid, *_, a, b in events(db, station):
        for l, r in parts(a) + parts(b):
            for hour in range(mid - (-l // 3600), mid - (-r // 3600)):
                year = (BASE + timedelta(days=hour // 24)).year
                target.setdefault(year, set()).add(hour)
    return target


def clean(body, year, required):
    plain = gzip.decompress(body)
    by_hour = {}
    counts = {}
    reader = csv.DictReader(io.StringIO(plain.decode("utf8")))
    check(
        {"year", "month", "day", "hour", "temp", "temp_source"}
        <= set(reader.fieldnames or []),
        "schema",
    )
    for row in reader:
        stamp = datetime(*(int(row[f]) for f in ["year", "month", "day", "hour"]))
        h = (stamp.date() - BASE).days * 24 + stamp.hour
        check(stamp.year == year, "invalid year")
        if h not in required or not row["temp"]:
            continue
        source = row["temp_source"]
        counts[source] = counts.get(source, 0) + 1
        if source != "isd_lite":
            continue
        value = Decimal(row["temp"]) * 10
        check(
            value.is_finite() and value == int(value) and -900 <= value <= 600,
            "review units or range",
        )
        check(h not in by_hour, "duplicate temperature")
        by_hour[h] = int(value)
    return dict(
        gzip_sha256=sha(body),
        csv_sha256=sha(plain),
        sources_in_window=dict(sorted(counts.items())),
        kept=len(by_hour),
    ), sorted(by_hour.items())


def derive(db, folder, unavailable):
    rows = io.StringIO(newline="")
    w = csv.writer(rows, lineterminator="\n")
    w.writerow(["station", "utc_hour", "temp_tenths_c"])
    files = []
    for station in roster():
        sid = station["station"]
        for year, required in sorted(needed(db, station).items()):
            name = f"{sid}-{year}.gz"
            item = dict(
                station=sid,
                year=year,
                name=name,
                url=HOST.format(year, sid),
                hours_requested=len(required),
            )
            if name in unavailable:
                item.update(status="no_file_404", kept=0)
            else:
                m, values = clean((folder / name).read_bytes(), year, required)
                item.update(status="read", **m)
                w.writerows((sid, h, t) for h, t in values)
            files.append(item)
    return files, rows.getvalue().encode()


def verify(archive=None):
    manifest = json.loads((SOURCE / "sources.json").read_bytes())
    for name in ("stations.csv", "temperature.csv", "NOTICE.md"):
        check(
            sha((SOURCE / name).read_bytes()) == manifest["files"][name],
            "weather input mismatch " + name,
        )
    pins = manifest["archives"]
    check(len(pins) == len({r["name"] for r in pins}), "duplicate pin")
    for row in pins:
        check(
            row["url"] == HOST.format(row["year"], row["station"])
            and row["status"] in ("read", "no_file_404"),
            "archive record",
        )
    if archive:
        db = sqlite3.connect(
            (ROOT / "release/history/revisions.sqlite").as_uri() + "?mode=ro", uri=True
        )
        files, table = derive(
            db, archive, {r["name"] for r in pins if r["status"] == "no_file_404"}
        )
        check(
            files == pins and table == (SOURCE / "temperature.csv").read_bytes(),
            "release replay mismatch",
        )
        db.close()
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--archive-dir", type=Path)
    a = ap.parse_args()
    verify(a.archive_dir)
    print(
        "PASS weather input digests"
        + (" and available station archive replay" if a.archive_dir else "")
    )
