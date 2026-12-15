"""Read an eligible zone-date across all 33 editions. Uses only local SQLite."""

import argparse
import csv
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from revisions import metrics, parts


def run():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("zone")
    ap.add_argument("day", type=date.fromisoformat)
    ap.add_argument(
        "--changes",
        action="store_true",
        help="include only the initial window and subsequent revisions",
    )
    a = ap.parse_args()
    if not 1970 <= a.day.year < 2020:
        ap.error("date outside 1970–2019")
    db = sqlite3.connect(
        (
            Path(__file__).resolve().parents[1] / "release/history/revisions.sqlite"
        ).as_uri()
        + "?mode=ro",
        uri=True,
    )
    zone = db.execute(
        "select matched,absent_in from roster where zone=?", (a.zone,)
    ).fetchone()
    if zone is None:
        ap.error("unknown identifier")
    if not zone[0]:
        ap.error("outside fixed cohort, absent in " + zone[1])
    rows = db.execute(
        "select version,window from trajectories where zone=? and start_date<=? and until_date>? order by version",
        (a.zone, a.day.isoformat(), a.day.isoformat()),
    ).fetchall()
    if not rows:
        ap.error("unspecified or guarded date")
    base = datetime.combine(a.day, datetime.min.time())

    def stamp(t):
        return (base + timedelta(seconds=t)).isoformat() + "Z"

    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        ["zone", "local_date", "release", "seconds", "hourly_points", "utc_intervals"]
    )
    last = None
    for v, w in rows:
        if a.changes and last == w:
            continue
        last = w
        out.writerow(
            [
                a.zone,
                a.day,
                v,
                *metrics(w)[:2],
                "|".join(stamp(l) + "/" + stamp(r) for l, r in parts(w)) or "skipped",
            ]
        )


if __name__ == "__main__":
    run()
