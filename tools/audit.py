"""One series per file, fixed UTC sampling phase. No external packages."""

import argparse
import csv
import json
import sqlite3
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def compatible(spans, step, count):
    # A bit represents an integer-second origin modulo the sampling period.
    cuts = sorted({0, step} | {t % step for a, b in spans for t in (a, b)})
    mask = 0
    for a, b in zip(cuts, cuts[1:]):
        ticks = sum(
            (end - 1 - a) // step - (start - 1 - a) // step for start, end in spans
        )
        if ticks == count:
            mask |= ((1 << (b - a)) - 1) << a
    return mask


def audit(db, zone, step, rows):
    if step not in (900, 3600):
        raise ValueError("Expected period 900 or 3600")
    if not db.execute("SELECT 1 FROM zones WHERE zone=?", (zone,)).fetchone():
        raise ValueError("Unsupported zone")
    seen = set()
    full = (1 << step) - 1
    joint = full
    results = []
    for r in rows:
        if (
            set(r) != {"date", "count"}
            or not r["count"]
            or not r["count"].isascii()
            or not r["count"].isdecimal()
        ):
            raise ValueError("Expected date,count and nonnegative integers")
        d = r["date"]
        if not d or date.fromisoformat(d).isoformat() != d or d in seen:
            raise ValueError("Dates must be unique YYYY-MM-DD")
        seen.add(d)
        count = int(r["count"])
        row = db.execute(
            "SELECT status,seconds,hourly_ticks,quarter_ticks FROM daily WHERE zone=? AND date=?",
            (zone, d),
        ).fetchone()
        if row is None or row[0] == "excluded":
            raise ValueError(f"Outside supported dates or unspecified: {d}")
        status, seconds, h, q = row
        target = h if step == 3600 else q
        if status == "ordinary":
            mask = full if count == target else 0
        else:
            pieces = list(
                db.execute(
                    "SELECT start_utc_s,end_utc_s FROM pieces WHERE zone=? AND date=?",
                    (zone, d),
                )
            )
            mask = compatible(pieces, step, count)
        joint &= mask
        results.append(
            dict(
                date=d,
                observed=count,
                aligned=target,
                compatible_origins=mask.bit_count(),
                seconds=seconds,
                status=status,
            )
        )
    if not results:
        raise ValueError("No rows")
    return dict(
        zone=zone,
        period_s=step,
        rows=results,
        individually_possible=all(r["compatible_origins"] > 0 for r in results),
        shared_origins=joint.bit_count(),
        aligned_compatible=bool(joint & 1),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("zone")
    p.add_argument("csv", type=Path)
    p.add_argument("--period", type=int, default=3600, choices=(900, 3600))
    p.add_argument("--db", type=Path, default=ROOT / "release/atlas.sqlite")
    args = p.parse_args()
    db = sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)
    with args.csv.open(encoding="utf-8-sig", newline="") as f:
        print(
            json.dumps(audit(db, args.zone, args.period, csv.DictReader(f)), indent=2)
        )
    db.close()
