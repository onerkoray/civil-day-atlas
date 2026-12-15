"""Build a paired, exhaustive finite experiment from the verified change ledger."""

import csv
import json
import sqlite3
import subprocess
import sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from snapshot import ROOT, check

MEASURES = ("sum", "mean", "min", "max")


def write(root, table, header, rows):
    with (root / (table + ".csv")).open("w", encoding="ascii", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split(","))
        writer.writerows(rows)


def load(db, root, name, strings, primary):
    with (root / (name + ".csv")).open(encoding="ascii", newline="") as f:
        rows = csv.reader(f)
        header = next(rows)
        schema = ",".join(
            c + (" text" if c in strings else " integer") + " not null" for c in header
        )
        db.execute(f"create table {name}({schema},primary key({primary})) strict")
        db.executemany(
            f"insert into {name} values ({','.join('?' for _ in header)})", rows
        )


def experiment(folder):
    history = sqlite3.connect(
        (folder / "history/revisions.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    out = folder / "lab"
    out.mkdir()
    groups = history.execute("""select old_window,new_window,sum(n_dates) from events
        group by old_window,new_window order by old_window,new_window""").fetchall()
    keys = {(a, b): i for i, (a, b, _) in enumerate(groups, 1)}
    write(
        out,
        "geometries",
        "geometry,old_window,new_window,weight",
        [(keys[a, b], a, b, w) for a, b, w in groups],
    )
    events = history.execute("""select block,previous,version,zone,start_date,until_date,n_dates,old_window,new_window
        from events order by version,zone,start_date""")
    write(
        out,
        "cases",
        "block,previous,version,zone,start_date,until_date,n_dates,geometry",
        [(*event, keys[a, b]) for *event, a, b in events],
    )
    history.close()
    subprocess.run(
        [
            "cargo",
            "run",
            "--release",
            "--locked",
            "--offline",
            "--bin",
            "lab",
            "--",
            str(out.resolve()),
        ],
        cwd=ROOT,
        check=True,
    )
    db = sqlite3.connect(out / "lab.sqlite")
    load(db, out, "geometries", {"old_window", "new_window"}, "geometry")
    load(
        db,
        out,
        "cases",
        {"previous", "version", "zone", "start_date", "until_date"},
        "block,version",
    )
    load(db, out, "grids", set(), "grid")
    load(db, out, "trials", {"signal"}, "grid,signal,phase")
    db.executescript("""CREATE INDEX cases_by_zone ON cases(zone,start_date);
    CREATE VIEW paired AS
    SELECT t.*, g.geometry,g.cadence_s,g.start_s,g.until_s,g.old_n,g.new_n,g.shared_n,
    (new_sum-old_sum)*1.0/scale AS delta_sum,
    (new_sum*old_n-old_sum*new_n)*1.0/(scale*old_n*new_n) AS delta_mean,
    (new_min-old_min)*1.0/scale AS delta_min,(new_max-old_max)*1.0/scale AS delta_max
    FROM trials t JOIN grids g USING(grid);
    CREATE VIEW exposure AS SELECT g.*,h.weight,h.old_window,h.new_window,
    weight*(until_s-start_s) AS mass FROM grids g JOIN geometries h USING(geometry);""")
    total = sum(w for _, _, w in groups)
    check(total == 22843 and len(keys) == 88, "review a changed event sample")
    summary = []
    gridstats = []
    pooled = defaultdict(lambda: [Fraction(), Fraction(), Fraction(), Fraction()])
    for grid, cad, start, stop, m, n, mass in db.execute(
        "select grid,cadence_s,start_s,until_s,old_n,new_n,mass from exposure order by grid"
    ):
        by = defaultdict(list)
        for signal, scale, s, l, h, t, a, b in db.execute(
            "select signal,scale,old_sum,old_min,old_max,new_sum,new_min,new_max from trials where grid=?",
            (grid,),
        ):
            by[signal].append((scale, t - s, t * m - s * n, a - l, b - h))
        for signal, rows in sorted(by.items()):
            for j, measure in enumerate(MEASURES, 1):
                denom = rows[0][0] * (m * n if j == 2 else 1)
                nums = [r[j] for r in rows]
                changed = sum(v != 0 for v in nums)
                k = len(nums)
                gridstats.append(
                    (
                        grid,
                        signal,
                        measure,
                        k,
                        changed,
                        sum(nums),
                        sum(map(abs, nums)),
                        max(map(abs, nums)),
                        denom,
                    )
                )
                target = pooled[cad, signal, measure]
                target[0] += Fraction(changed * mass, k)
                target[1] += Fraction(sum(nums) * mass, k * denom)
                target[2] += Fraction(sum(map(abs, nums)) * mass, k * denom)
                target[3] = max(target[3], Fraction(max(map(abs, nums)), denom))
    write(
        out,
        "effects",
        "grid,signal,measure,trials_n,changed,signed_num,absolute_num,peak_num,denominator",
        gridstats,
    )
    load(db, out, "effects", {"signal", "measure"}, "grid,signal,measure")
    for (cad, signal, metric), values in sorted(pooled.items()):
        r = [v / (cad * total) if i < 3 else v for i, v in enumerate(values)]
        summary.append(
            (cad, signal, metric, *(format(float(v), ".12g") for v in r), *map(str, r))
        )
    write(
        out,
        "summary",
        "cadence_s,signal,measure,change_share,mean_delta,mean_abs_delta,max_abs_delta,share_exact,signed_exact,absolute_exact,peak_exact",
        summary,
    )
    db.execute("""create table summary(cadence_s integer,signal text,measure text,change_share real,mean_delta real,mean_abs_delta real,max_abs_delta real,
    share_exact text,signed_exact text,absolute_exact text,peak_exact text,primary key(cadence_s,signal,measure)) strict""")
    db.executemany("insert into summary values (?,?,?,?,?,?,?,?,?,?,?)", summary)
    report = dict(
        change_events=total,
        geometries=len(groups),
        grids=db.execute("select count(*) from grids").fetchone()[0],
        trials=db.execute("select count(*) from trials").fetchone()[0],
        cadences={},
    )
    for cad in (900, 3600):
        full, partial, never = db.execute(
            """select sum(n=?),sum(n>0 and n<?),sum(n=0) from
            (select sum((until_s-start_s)*extreme_bound) as n from grids where cadence_s=? group by geometry)""",
            (cad, cad, cad),
        ).fetchone()
        row = db.execute(
            """select sum(mass),sum(mass*(old_n=new_n)*extreme_bound),sum(mass*(old_n<>new_n)),sum(mass*(extreme_bound=0)),
        sum(weight*(start_s=0)*extreme_bound),sum(weight*(start_s=0)*(old_n=new_n)*extreme_bound) from exposure where cadence_s=?""",
            (cad,),
        ).fetchone()
        check(row[0] == sum(row[1:4]) == total * cad, "mass discrepancy")
        report["cadences"][str(cad)] = dict(
            origin_event_pairs=row[0],
            same_count_distinct=row[1],
            different_count=row[2],
            identical=row[3],
            aligned_distinct=row[4],
            aligned_same_count_distinct=row[5],
            always_distinct_profiles=full,
            sometimes_distinct_profiles=partial,
            never_distinct_profiles=never,
        )
    db.commit()
    db.close()
    (out / "report.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())
    print(report)


if __name__ == "__main__":
    experiment(Path(sys.argv[1]).resolve())
