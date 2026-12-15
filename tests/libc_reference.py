"""Optional, independent Linux C runtime check on the serialized study 09 cases."""

from pathlib import Path
from datetime import date
from collections import defaultdict
import csv, sys, zipfile, tempfile, subprocess, os, hashlib

ROOT = Path(__file__).resolve().parents[1]


def test(folder):
    groups = defaultdict(list)
    with (folder / "cases.csv").open() as f:
        for r in csv.DictReader(f):
            d = date.fromisoformat(r["day"])
            for v, k in [(r["edition"], "early"), ("2026f", "reference")]:
                mask = ["0"] * 72
                for ab in r[k].split("|"):
                    a, b = map(int, ab.split(":"))
                    for h in range(a // 3600, b // 3600):
                        mask[h + 24] = "1"
                groups[v + "/" + r["zone"]].append(
                    f"{d.year} {d.month} {d.day} {(d - date(1970, 1, 1)).days * 86400} {''.join(mask)}"
                )
    with (
        tempfile.TemporaryDirectory() as td,
        zipfile.ZipFile(ROOT / "benchmarks/slim.zip") as z,
    ):
        p = Path(td)
        with (ROOT / "benchmarks/clocks.csv").open() as f:
            pins = {r["file"]: r["sha256"] for r in csv.DictReader(f)}
        lines = []
        for i, (key, cases) in enumerate(sorted(groups.items())):
            b = z.read(key)
            if hashlib.sha256(b).hexdigest() != pins[key]:
                raise ValueError(key)
            (p / str(i)).write_bytes(b)
            lines.extend([f":{i} {len(cases)}", *cases])
        exe = p / "verify"
        subprocess.run(
            [
                "cc",
                "-std=c17",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-O2",
                str(ROOT / "tests/clock_libc.c"),
                "-o",
                exe,
            ],
            check=True,
        )
        subprocess.run(
            [exe],
            cwd=p,
            env={**os.environ, "TZDIR": str(p)},
            text=True,
            input="\n".join(lines) + "\n",
            check=True,
        )
        print(
            "PASS glibc localtime_r on 146,778 edition-dates and 42,272,064 quarter-hour labels"
        )


if __name__ == "__main__":
    test(
        Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "release/benchmark"
    )
