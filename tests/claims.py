"""Run the nine replication SQL files and compare them with the recorded output in checks/.

Standard library only. Each file is executed read-only against its release database.
Recorded outputs use three layouts: Python lists (claims), CSV blocks (benchmark) and
pipe-separated blocks (the other seven). The script renders each result in the layout of
its recorded file and reports the first difference.
"""

from __future__ import annotations

import csv
import io
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "claims": ("release/atlas.sqlite", "repr"),
    "benchmark": ("release/benchmark/benchmark.sqlite", "csv"),
    "coverage": ("release/coverage/coverage.sqlite", "pipe"),
    "depth": ("release/depth/depth.sqlite", "pipe"),
    "inference": ("release/inference/inference.sqlite", "pipe"),
    "lab": ("release/lab/lab.sqlite", "pipe"),
    "physical": ("release/physical/physical.sqlite", "pipe"),
    "revisions": ("release/history/revisions.sqlite", "pipe"),
    "weather": ("release/weather/weather.sqlite", "pipe"),
}
RECORDED = {"revisions": "history-claims"}
NULL = {"coverage": "NA", "physical": "NA"}


def statements(text: str):
    buf = ""
    for line in text.splitlines(keepends=True):
        if not buf and line.lstrip().startswith("--"):
            continue
        buf += line
        if sqlite3.complete_statement(buf):
            if buf.strip():
                yield buf.strip()
            buf = ""


def cell(v, null: str = "") -> str:
    if v is None:
        return null
    return repr(v) if isinstance(v, float) else str(v)


def render(cur, kind: str, null: str = "") -> str:
    names = [d[0] for d in cur.description]
    rows = cur.fetchall()
    if kind == "repr":
        return f"{names}\n{rows}\n"
    if kind == "csv":
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(names)
        w.writerows([[cell(v) for v in r] for r in rows])
        return out.getvalue() + "\n"
    lines = [" | ".join(names)] + [" | ".join(cell(v, null) for v in r) for r in rows]
    return "\n".join(lines) + "\n\n"


def run(name: str) -> str:
    db, kind = FILES[name]
    con = sqlite3.connect((ROOT / db).as_uri() + "?mode=ro", uri=True)
    sql = (ROOT / "replication" / f"{name}.sql").read_text(encoding="utf8")
    out = ""
    for stmt in statements(sql):
        cur = con.execute(stmt)
        if cur.description:
            out += render(cur, kind, NULL.get(name, ""))
    return out


def norm(text: str) -> list[str]:
    return [line.rstrip() for line in text.strip().splitlines()]


def main(argv: list[str]) -> int:
    write = "--write" in argv
    names = [a for a in argv if not a.startswith("--")] or list(FILES)
    failed = 0
    for name in names:
        stem = "claims" if name == "claims" else RECORDED.get(name, name + "-claims")
        target = ROOT / "checks" / f"{stem}.txt"
        got = run(name)
        if write:
            target.write_text(got, encoding="utf8", newline="\n")
            print("wrote", target.relative_to(ROOT))
            continue
        want = norm(target.read_text(encoding="utf8"))
        have = norm(got)
        if want == have:
            print(f"PASS {name}: {len(have)} lines match {target.name}")
            continue
        failed += 1
        for i, (a, b) in enumerate(zip(want, have)):
            if a != b:
                print(f"FAIL {name} line {i + 1}\n  recorded: {a[:160]}\n  computed: {b[:160]}")
                break
        else:
            print(f"FAIL {name}: {len(want)} recorded lines, {len(have)} computed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
