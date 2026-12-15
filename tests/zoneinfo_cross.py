"""Third method. Uses the operating system's compiled time zone files, no project parser and no zic.

The result depends on the installed tzdata edition. Zones changed between that edition and 2026f
will be listed as differences. Run: python tests/zoneinfo_cross.py
"""

import csv
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from zoneinfo import TZPATH, ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "release/tables"
DAY = 86400
FIRST = date(1970, 1, 1).toordinal()
LAST = date(2026, 1, 1).toordinal()
LO = -3 * DAY
HI = (LAST - FIRST) * DAY + 3 * DAY


def offset(zone, t):
    return int(datetime.fromtimestamp(t, zone).utcoffset().total_seconds())


def regimes(zone):
    """Constant-offset UTC intervals, located by six-hour probes and bisection."""
    prior, start, t, out = offset(zone, LO), LO, LO, []
    while t < HI:
        nxt = min(t + 21600, HI)
        cur = offset(zone, nxt) if nxt < HI else prior
        if cur != prior:
            a, b = t, nxt
            while b - a > 1:
                k = (a + b) // 2
                if offset(zone, k) == prior:
                    a = k
                else:
                    b = k
            out.append((start, b, prior))
            start, prior = b, cur
        t = nxt
    out.append((start, HI, prior))
    return out


def edition():
    for base in TZPATH:
        zi = Path(base) / "tzdata.zi"
        if zi.is_file():
            return zi.read_text(encoding="utf8").splitlines()[0].lstrip("# ").strip()
    return "unknown edition"


def main():
    with (ROOT / "input/offsets.csv").open(encoding="utf8", newline="") as f:
        zones = sorted({row["zone"] for row in csv.DictReader(f)})
    masks = defaultdict(list)
    with (TABLES / "excluded.csv").open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            masks[row["zone"]].append(
                (
                    date.fromisoformat(row["from_date"]).toordinal(),
                    date.fromisoformat(row["until_date"]).toordinal(),
                )
            )
    with (TABLES / "exceptions.csv").open(encoding="utf8", newline="") as f:
        packaged = {
            (r["zone"], r["date"]): tuple(
                int(r[k])
                for k in ("seconds", "components", "hourly_ticks", "quarter_ticks")
            )
            for r in csv.DictReader(f)
        }
    found = {}
    for name in zones:
        parts = defaultdict(list)
        for a, b, o in regimes(ZoneInfo(name)):
            lo, hi = a + o, b + o
            for d in range(lo // DAY, (hi - 1) // DAY + 1):
                s, e = max(lo, d * DAY), min(hi, (d + 1) * DAY)
                if e > s:
                    parts[d].append((s - o, e - o))
        for d in range(LAST - FIRST):
            if any(f <= d + FIRST < u for f, u in masks[name]):
                continue
            merged = []
            for a, b in sorted(parts.get(d, [])):
                if merged and merged[-1][1] == a:
                    merged[-1][1] = b
                else:
                    merged.append([a, b])
            seconds = sum(b - a for a, b in merged)
            if seconds != DAY or len(merged) != 1:
                found[(name, date.fromordinal(d + FIRST).isoformat())] = (
                    seconds,
                    len(merged),
                    sum((b - 1) // 3600 - (a - 1) // 3600 for a, b in merged),
                    sum((b - 1) // 900 - (a - 1) // 900 for a, b in merged),
                )
    differ = sorted(k for k in set(found) | set(packaged) if found.get(k) != packaged.get(k))
    print(f"System tzdata: {edition()} · {len(zones)} identifiers · {len(found):,} exceptions found")
    if differ:
        by_zone = defaultdict(int)
        for zone, _ in differ:
            by_zone[zone] += 1
        for zone, n in sorted(by_zone.items()):
            print(f"DIFFER {zone}: {n} dates")
        sys.exit(1)
    print(
        f"PASS · all {len(packaged):,} packaged exceptions, durations, UTC components and hourly "
        "and quarter-hour counts reproduced from the operating system's zone files"
    )


if __name__ == "__main__":
    main()
