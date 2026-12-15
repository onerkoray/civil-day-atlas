"""Independent repeated samples from a fully known calendar outcome."""

from collections import defaultdict
from pathlib import Path
from hashlib import sha256
from math import sqrt
import sqlite3, sys
from weather import export


def generate(folder):
    out = folder / "inference"
    db = sqlite3.connect(out / "inference.sqlite")
    g = defaultdict(list)
    denom, total = db.execute(
        "select sum(eligible),sum(known_duration) from scope"
    ).fetchone()
    for h, z, y, n, v in db.execute(
        "select stratum,zone,year,draws,duration from frame where population>0 order by stratum,zone,year"
    ):
        g[h].append((f"|{z}|{y}".encode(), v, n))

    def simulate():
        for i in range(1, 5000):
            tag = f"calendar-check|{i}".encode()
            ht = var = 0.0
            for group in g.values():
                N, n = len(group), group[0][2]
                picked = sorted(group, key=lambda r: sha256(tag + r[0]).digest())[:n]
                s = sum(x[1] for x in picked)
                ht += N * s / n
                if n < N:
                    ss = sum(x[1] ** 2 for x in picked)
                    var += N * (N - n) * (n * ss - s * s) / (n * n * (n - 1))
            yield (
                i,
                ht / denom,
                sqrt(var) / denom,
                int(abs(ht - total) <= 1.95996398454 * sqrt(var)),
            )

    db.execute(
        "create table calibration(replicate integer primary key,estimate real,se real,covered integer) strict"
    )
    db.executemany("insert into calibration values(?,?,?,?)", simulate())
    db.executescript("""
 create view validation as
 with center as (select sum(known_duration)*1.0/sum(eligible) truth from scope)
 select count(*) repetitions,truth,avg(estimate) mean_rate,avg(estimate-truth) bias,
 avg(se) mean_se,avg(covered) coverage from calibration cross join center group by truth;
 create view lag_pairs as
 with lags(lag) as (values(1),(7),(30))
 select lag,count(*) pairs,sum(a.wet) earlier_wet_switches,sum(b.wet) later_wet_switches,
 sum(a.wet*b.wet) joint_switches,sum(a.changed*b.changed) joint_changes,
 sum((a.new_centi-a.old_centi)*(b.new_centi-b.old_centi)<0) opposite,
 sum(a.changed) earlier_changes,sum(b.changed) later_changes
 from lags cross join daily a join daily b on b.zone=a.zone and b.year=a.year
 and b.day=date(a.day,'+'||lag||' days') group by lag;
 """)
    for name, order in [
        ("calibration", "replicate"),
        ("validation", "repetitions"),
        ("lag_pairs", "lag"),
    ]:
        export(out, name, db.execute(f"select * from {name} order by {order}"))
    db.commit()
    db.execute("vacuum")
    db.close()


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve())
