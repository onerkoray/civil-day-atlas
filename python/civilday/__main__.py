"""Command line: civilday day | scan | audit. Results use the installed time zone data."""

from __future__ import annotations

import argparse
import csv
import json
import sys

from . import __version__, audit, day, scan, tzdata_version


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="civilday", description=__doc__)
    p.add_argument("--version", action="version", version=f"civilday {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("day", help="duration, gaps, repeats and UTC pieces of one local date")
    d.add_argument("zone")
    d.add_argument("date")
    s = sub.add_parser("scan", help="list every date in [start, end) that is not 24 ordinary hours")
    s.add_argument("zone")
    s.add_argument("start")
    s.add_argument("end")
    a = sub.add_parser("audit", help="test daily counts in a date,count CSV against fixed UTC sampling origins")
    a.add_argument("zone")
    a.add_argument("csv")
    a.add_argument("--period", type=int, default=3600, help="sampling period in seconds (default 3600)")
    args = p.parse_args(argv)
    try:
        run(args)
    except (ValueError, OSError) as e:
        raise SystemExit(f"civilday: {e}") from None


def run(args: argparse.Namespace) -> None:
    if args.cmd == "day":
        result = day(args.zone, args.date).as_dict()
        result["tzdata"] = tzdata_version()
        print(json.dumps(result, indent=2))
    elif args.cmd == "scan":
        w = csv.writer(sys.stdout, lineterminator="\n")
        w.writerow(
            [
                "zone",
                "date",
                "status",
                "seconds",
                "missing_s",
                "repeated_s",
                "components",
                "hourly_ticks",
                "quarter_ticks",
            ]
        )
        for r in scan(args.zone, args.start, args.end):
            w.writerow(
                [
                    r.zone,
                    r.date,
                    r.status,
                    r.seconds,
                    r.missing_s,
                    r.repeated_s,
                    r.components,
                    r.ticks(3600),
                    r.ticks(900),
                ]
            )
    else:
        with open(args.csv, encoding="utf-8-sig", newline="") as f:
            rows = []
            for line in csv.DictReader(f):
                if set(line) != {"date", "count"} or not (line["count"] or "").isdecimal():
                    raise SystemExit("Expected the columns date,count with nonnegative integer counts")
                rows.append((line["date"], int(line["count"])))
        print(json.dumps(audit(args.zone, rows, args.period), indent=2))


if __name__ == "__main__":
    main()
