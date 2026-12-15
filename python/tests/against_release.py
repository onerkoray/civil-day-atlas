"""Compare `civilday scan` with every packaged exception of the Civil Day Atlas release.

Run from the repository: python python/tests/against_release.py
The installed tzdata edition is printed; zones changed between it and 2026f will differ.
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import civilday  # noqa: E402

tables = ROOT / "release/tables"
masks = defaultdict(list)
for r in csv.DictReader((tables / "excluded.csv").open(encoding="utf8")):
    masks[r["zone"]].append((r["from_date"], r["until_date"]))
expected = {
    (r["zone"], r["date"]): (int(r["seconds"]), int(r["missing_s"]), int(r["repeated_s"]), int(r["components"]), int(r["hourly_ticks"]), int(r["quarter_ticks"]))
    for r in csv.DictReader((tables / "exceptions.csv").open(encoding="utf8"))
}
zones = sorted({r["zone"] for r in csv.DictReader((ROOT / "input/offsets.csv").open(encoding="utf8"))})
found = {}
for z in zones:
    for d in civilday.scan(z, "1970-01-01", "2026-01-01"):
        if d.status == "unspecified" or any(a <= d.date < b for a, b in masks[z]):
            continue
        found[(z, d.date)] = (d.seconds, d.missing_s, d.repeated_s, d.components, d.ticks(3600), d.ticks(900))
differ = sorted(k for k in set(found) | set(expected) if found.get(k) != expected.get(k))
print(f"tzdata {civilday.tzdata_version()} · {len(zones)} zones · {len(found):,} nonstandard dates found")
for k in differ[:20]:
    print("DIFFER", k, expected.get(k), found.get(k))
if differ:
    sys.exit(1)
print(f"PASS · civilday reproduces all {len(expected):,} packaged exceptions: duration, gaps, repeats, UTC components, hourly and quarter-hour counts")
