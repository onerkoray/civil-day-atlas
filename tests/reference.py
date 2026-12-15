"""Second method. Requires zic and Python, no Rust parser or operating-system zone lookup."""

import csv
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from snapshot import FILES, HI, LO, verify

DAY = 86400
ZIC_VERSION = "unknown"
EPOCH = date(1970, 1, 1)
LAST = (date(2026, 1, 1) - EPOCH).days
TABLES = ROOT / "release/tables"


def day(x):
    return (date.fromisoformat(x) - EPOCH).days


def groups(path):
    result = defaultdict(list)
    with path.open(encoding="utf8", newline="") as f:
        rd = csv.reader(f)
        next(rd)
        for zone, *row in rd:
            result[zone].append(row)
    return result


def observe(zone):
    # A separate slim compilation, with neither trimming nor offset-table parsing.
    def state(t):
        d = datetime.fromtimestamp(t, zone)
        return int(d.utcoffset().total_seconds()), d.tzname() == "-00"

    prior = state(LO)
    points = [(LO, *prior)]
    for probe in range(LO + 43200, HI, 43200):
        cur = state(probe)
        if cur == prior:
            continue
        a, b = probe - 43200, probe
        while b - a > 1:
            k = (a + b) // 2
            if state(k) == prior:
                a = k
            else:
                b = k
        assert state(a) == prior and state(b) == cur
        points.append((b, *cur))
        prior = cur
    assert state(HI - 1) == prior
    return points


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    verify()
    off = groups(ROOT / "input/offsets.csv")
    runs, exc, pieces, mask = [
        groups(TABLES / (x + ".csv"))
        for x in ("runs", "exceptions", "pieces", "excluded")
    ]
    assert all(set(x) <= set(off) for x in [runs, exc, pieces, mask])
    global ZIC_VERSION
    ZIC_VERSION = subprocess.run(
        ["zic", "--version"], capture_output=True, text=True, check=True
    ).stdout.strip()
    totals = [0, 0, 0]
    with TemporaryDirectory() as tmp:
        subprocess.run(
            ["zic", "-b", "slim", "-d", tmp, *FILES],
            cwd=ROOT / "input/rules",
            check=True,
        )
        for z, periods in off.items():
            with (Path(tmp) / z).open("rb") as f:
                zone = ZoneInfo.from_file(f)
            points = observe(zone)
            # Confirm the probe spacing is finer than every offset regime in the source.
            assert min(int(b) - int(a) for a, b, _ in periods) > 43200
            merged = []
            for t, o, _ in points:
                if not merged or o != merged[-1][1]:
                    merged.append((t, o))
            wanted = [(int(a), int(o)) for a, b, o in periods]
            if merged != wanted:
                # The compiler is part of this reference. Name it and the first disagreement.
                first = next(
                    (x, y) for x, y in zip(merged + [None], wanted + [None]) if x != y
                )
                raise SystemExit(
                    f"FAIL · {z}: zic output {first[0]} differs from the source offsets {first[1]} "
                    f"(UTC seconds, offset). Compiler: {ZIC_VERSION}. The recorded pass used "
                    "Debian glibc zic 2.41. See docs/REPRODUCE.md."
                )
            assert int(periods[-1][1]) == HI and all(
                a[1] == b[0] for a, b in zip(periods, periods[1:])
            )
            omitted = set()
            expected = defaultdict(lambda: [0, 0])
            for (t, o, unknown), (end, after, _) in zip(
                points, points[1:] + [(HI, points[-1][1], False)]
            ):
                if unknown:
                    omitted.update(
                        range(max(0, t // DAY - 1), min(LAST, (end - 1) // DAY + 2))
                    )
                # Project the jumped / rewound wall-label interval, split it at date boundaries.
                lo, hi = sorted([end + o, end + after])
                while lo < hi:
                    d = lo // DAY
                    nxt = min((d + 1) * DAY, hi)
                    if 0 <= d < LAST:
                        expected[d][int(after < o)] += nxt - lo
                    lo = nxt
            actual_mask = {i for a, b in mask[z] for i in range(day(a), day(b))}
            assert actual_mask == omitted, z
            expected = {k: v for k, v in expected.items() if k not in omitted}
            assert {day(row[0]) for row in exc[z]} == set(expected), z
            cover = bytearray(LAST)
            for i in omitted:
                cover[i] = 1
            for a, b, o in runs[z]:
                l, h = day(a), day(b)
                assert 0 <= l < h <= LAST and not any(cover[l:h])
                cover[l:h] = bytes([1]) * (h - l)
                # Whole run must fit within a single reference regime.
                x, y = l * DAY - int(o), h * DAY - int(o)
                assert any(
                    t <= x < y <= end and int(o) == offset and not unknown
                    for (t, offset, unknown), end in zip(
                        points, [p[0] for p in points[1:]] + [HI]
                    )
                ), (z, a)
            spans = defaultdict(list)
            for iso, k, start, end, offset in pieces[z]:
                a, b, o = map(int, [start, end, offset])
                assert day(iso) in expected and int(k) == len(spans[iso]) + 1 and b > a
                assert any(
                    t <= a < b <= stop and o == v and not u
                    for (t, v, u), stop in zip(
                        points, [p[0] for p in points[1:]] + [HI]
                    )
                )
                assert (
                    datetime.fromtimestamp(a, zone).date().isoformat()
                    == iso
                    == datetime.fromtimestamp(b - 1, zone).date().isoformat()
                )
                spans[iso].append((a, b))
            for iso, *vals in exc[z]:
                d = day(iso)
                assert not cover[d]
                cover[d] = 1
                missing, repeated = expected[d]
                duration = DAY - missing + repeated
                chunks = spans[iso]
                assert all(b <= x for (_, b), (x, _) in zip(chunks, chunks[1:]))
                assert sum(b - a for a, b in chunks) == duration
                parts = int(bool(chunks)) + sum(
                    b < x for (_, b), (x, _) in zip(chunks, chunks[1:])
                )
                # Enumerate actual UTC point samples against the independently compiled zone.
                ticks = [
                    sum(
                        datetime.fromtimestamp(t, zone).date().isoformat() == iso
                        for t in range((d - 1) * DAY, (d + 2) * DAY, step)
                    )
                    for step in (3600, 900)
                ]
                assert list(map(int, vals)) == [
                    duration,
                    missing,
                    repeated,
                    parts,
                    *ticks,
                ], (z, iso)
            assert all(cover)
            totals[0] += len(cover)
            totals[1] += len(omitted)
            totals[2] += len(exc[z])
    assert totals == [6381648, 15630, 15148], totals
    print(
        "PASS · 312 zones and 6,381,648 date classifications, including 15,630 exclusions"
    )
    print(
        "PASS · all 15,148 exceptions, UTC components, wall gaps, repetitions and sampled counts"
    )
    print(
        "Reference implementation: unbounded slim zic + Python ZoneInfo, 12-hour probes and second-level bisection"
    )
    print("Compiler:", ZIC_VERSION)


if __name__ == "__main__":
    main()
