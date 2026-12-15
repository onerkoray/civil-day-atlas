"""Numerical replay of study 08 and the independent identifier holdout."""

import sqlite3, sys, shutil, subprocess
from datetime import date
from fractions import Fraction
from pathlib import Path
from draw import rows, ROOT
from holdout import D, split
from survey_source import panel
from benchmark_source import sources
from clock_reference import verify_grid
from snapshot import check
from weather import load, export


def generate(folder, cache=None):
    out = folder / "benchmark"
    out.mkdir()
    units, days, jobs = split(folder)
    check(jobs == list(rows(D / "requests.csv")), "split drift")
    if cache:
        shutil.copyfile(cache / "cases.csv", out / "cases.csv")
    else:
        verify_grid(folder, out)
    with (out / "series.txt").open("w", encoding="ascii", newline="") as f:

        def send(sample, r, model, first, vals):
            print("S", model, first, *vals, file=f)
            for d, a, b in days[r["zone"], int(r["year"])]:
                print(
                    "D",
                    sample,
                    r["zone"],
                    d,
                    (d - date(1970, 1, 1)).days * 24,
                    a,
                    b,
                    file=f,
                )

        for r, x in panel():
            send("replay", r, "era5", min(x), x.values())
        for r, start, v in sources():
            send("holdout", r, r["product"], start, v)
    subprocess.run(
        [
            "cargo",
            "run",
            "--release",
            "--locked",
            "--offline",
            "--bin",
            "benchmark",
            "--",
            out,
        ],
        cwd=ROOT,
        check=True,
    )
    (out / "series.txt").unlink()
    db = sqlite3.connect(out / "benchmark.sqlite")
    load(
        db,
        out / "cases.csv",
        "cases",
        set("zone day edition early reference".split()),
        "zone,day",
    )
    load(
        db,
        out / "totals.csv",
        "totals",
        set("sample zone day model".split()),
        "sample,zone,day,model",
    )
    prior = sqlite3.connect(
        (folder / "inference/inference.sqlite").as_uri() + "?mode=ro", uri=True
    )
    a = list(
        prior.execute(
            "select zone,day,old_centi,new_centi,wet from daily order by zone,day"
        )
    )
    b = list(
        db.execute(
            "select zone,day,old_centi,new_centi,abs(wet_move) from totals where sample='replay' order by zone,day"
        )
    )
    check(a == b and len(a) == 16492, "daily replay")
    w = {
        (z, y): Fraction(N, n)
        for z, y, N, n in prior.execute(
            "select zone,year,population,draws from clusters"
        )
    }
    total = prior.execute("select sum(eligible) from scope").fetchone()[0]
    result = sum(w[z, int(d[:4])] * x for z, d, _, _, x in b) / total
    rate, lo, hi = prior.execute(
        "select estimate,low,high from estimates where metric='wet'"
    ).fetchone()
    check(abs(float(result) - rate) < 1e-14, "weighted replay")
    prior.close()
    db.execute(
        "create table audit(dates integer,matched integer,estimate real,low real,high real) strict"
    )
    db.execute(
        "insert into audit values(?,?,?,?,?)", (len(a), len(b), float(result), lo, hi)
    )
    db.executescript((ROOT / "tools/benchmark.sql").read_text(encoding="utf8"))
    for name, order in [
        ("audit", "dates"),
        ("paired", "zone,day"),
        ("scorecard", "test"),
        ("sweep", "cut"),
        ("by_zone", "zone"),
        ("pooled", "zones"),
        ("events", "day,zone"),
        ("deletions", "zone"),
        ("attribution", "dates"),
        ("shift_rates", "sample,lost,gained"),
        ("geography", "prefix"),
        ("calendar", "edition"),
    ]:
        export(out, name, db.execute(f"select * from {name} order by {order}"))
    db.commit()
    db.execute("vacuum")
    db.close()
    shutil.copyfile(D / "NOTICE.md", out / "NOTICE.md")


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve())
