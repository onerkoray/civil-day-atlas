"""Independent UTC-to-date intersection check, including all historical source snapshots."""

import io
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from history_source import H, materialize, verify_history
from reference import DAY, FILES, HI, ROOT, groups, observe
from snapshot import check, sha

N = 18262


def project(points):
    # Offset regimes can only affect the two days adjacent to a UTC date and that date.
    # Invert each candidate date, intersect with the regime, then union UTC endpoints.
    buckets = [[] for _ in range(N)]
    masked = set()
    for (a, o, unknown), b in zip(points, [p[0] for p in points[1:]] + [HI]):
        if unknown:
            masked.update(range(max(0, a // DAY - 1), min(N, (b - 1) // DAY + 2)))
        for d in range(max(0, a // DAY - 1), min(N, (b - 1) // DAY + 2)):
            left = max(a - d * DAY, -o)
            right = min(b - d * DAY, DAY - o)
            if left >= right:
                continue
            row = buckets[d]
            if row and row[-1][1] == left:
                row[-1][1] = right
            else:
                row.append([left, right])
    return [
        "NA" if d in masked else "|".join(f"{l}:{r}" for l, r in pieces) or "skipped"
        for d, pieces in enumerate(buckets)
    ]


def main(out):
    refs = verify_history()
    roster = groups(H / "roster.csv")
    periods = groups(H / "periods.csv")
    windows = groups(out / "windows.csv")
    seen = {}
    count = 0
    for v, item in refs.items():
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            materialize(H, item, root)
            subprocess.run(
                ["zic", "-b", "slim", "-d", str(root / "out"), *FILES],
                cwd=root,
                check=True,
            )
            for zone, key in roster[v]:
                buf = (root / "out" / zone).read_bytes()
                tag = (sha(buf), key)
                count += 1
                if tag in seen:
                    continue
                points = observe(ZoneInfo.from_file(io.BytesIO(buf)))
                check(
                    min(int(b) - int(a) for a, b, o in periods[key]) > 43200,
                    "short source interval",
                )
                expected = project(points)
                actual = [w for a, b, w in windows[key] for _ in range(int(a), int(b))]
                check(actual == expected, f"{v} {zone} profile {key}")
                seen[tag] = True
    check({p for _, p in seen} == set(windows) == set(periods), "missing profile")
    print(
        f"PASS {len(refs)} slim compilations, {count:,} identifier-release records, {len(seen)} distinct binary/profile pairs"
    )
    print(
        f"PASS {len(windows)} profiles, {N:,} dates per pair, including guards, skips and disconnected UTC sets"
    )
    print(
        "Reference path uses Python ZoneInfo, 12-hour probes, bisection and independent per-date intersections."
    )


if __name__ == "__main__":
    check(__debug__, "do not use -O")
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "release/history")
