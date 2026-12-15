"""Compare a single UTC series over two release windows in the fixed cohort."""

import argparse
import csv
import json
import re
import sqlite3
from datetime import date, datetime, timedelta
from fractions import Fraction
from pathlib import Path

from revisions import parts

ROOT = Path(__file__).resolve().parents[1]
STAMP = "%Y-%m-%dT%H:%M:%SZ"


def required(window, period, origin, base):
    return {
        base + timedelta(seconds=k * period + origin)
        for l, r in parts(window)
        for k in range(-((origin - l) // period), -((origin - r) // period))
    }


def summarize(data):
    if not data:
        return {"n": 0, "sum": None, "mean": None, "min": None, "max": None}
    total = sum(data)
    return {
        "n": len(data),
        "sum": total,
        "mean": total / len(data),
        "min": min(data),
        "max": max(data),
    }


def compare(
    zone, day, old, new, source, period=3600, origin=0, folder=ROOT / "release"
):
    if period not in (900, 3600) or not 0 <= origin < period:
        raise ValueError("invalid grid")
    if old == new:
        raise ValueError("select two different releases")
    db = sqlite3.connect(
        (folder / "history/revisions.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    label = day.isoformat()
    windows = dict(
        db.execute(
            "select version,window from trajectories where zone=? and start_date<=? and until_date>?",
            (zone, label, label),
        )
    )
    db.close()
    if old not in windows or new not in windows:
        raise ValueError("check zone, eligible date and editions in the fixed cohort")
    base = datetime.combine(day, datetime.min.time())
    a, b = [required(windows[v], period, origin, base) for v in [old, new]]
    want = a | b
    values = {}
    with source.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        if next(reader, None) != ["utc", "value"]:
            raise ValueError("expected utc,value header")
        for line, row in enumerate(reader, 2):
            if len(row) != 2:
                raise ValueError(f"wrong field count at row {line}")
            ts, x = row
            stamp = datetime.strptime(ts, STAMP)
            if stamp.strftime(STAMP) != ts or stamp not in want:
                raise ValueError(
                    f"off-grid, unexpected or non-canonical UTC time at row {line}"
                )
            if stamp in values:
                raise ValueError(f"duplicate timestamp at row {line}")
            if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,24})?", x):
                raise ValueError(f"expected a finite decimal at row {line}")
            values[stamp] = Fraction(x)
    missing = sorted(want - values.keys())
    if missing:
        raise ValueError(
            f"{len(missing)} missing UTC points, first {missing[0].strftime(STAMP)}"
        )
    left, right = [summarize([values[i] for i in s]) for s in [a, b]]
    delta = {
        k: right[k] - left[k] if left[k] is not None and right[k] is not None else None
        for k in left
    }

    def stamps(s):
        return [d.strftime(STAMP) for d in sorted(s)]

    return dict(
        zone=zone,
        local_date=label,
        old=old,
        new=new,
        cadence_s=period,
        origin_s=origin,
        shared_n=len(a & b),
        removed_utc=stamps(a - b),
        added_utc=stamps(b - a),
        before=left,
        after=right,
        delta=delta,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zone")
    parser.add_argument("day", type=date.fromisoformat)
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--period", type=int, default=3600, choices=[900, 3600])
    parser.add_argument("--origin", type=int, default=0)
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                compare(
                    args.zone,
                    args.day,
                    args.old,
                    args.new,
                    args.csv,
                    args.period,
                    args.origin,
                ),
                indent=2,
                default=str,
            )
        )
    except (ValueError, OSError, csv.Error) as e:
        parser.error(str(e))
