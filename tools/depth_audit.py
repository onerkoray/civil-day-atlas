"""Conservative exclusions and matched grid phases for study 06."""

import sqlite3, sys
from collections import defaultdict
from pathlib import Path
from depth_source import D, verify
from revisions import parts, read
from weather import load, export
from snapshot import check


def matched(db):
    points = defaultdict(dict)
    for s, h, x in read(D / "hourly.csv"):
        points[s][int(h)] = int(x)

    def hours(window):
        return {
            k for l, h in parts(window) for k in range(-(-l // 3600), -(-h // 3600))
        }

    for (
        s,
        day,
        mid,
        a,
        b,
    ) in db.execute("""select station,day,base_hour,old_window,new_window
 from targets join pairs using(station,day,version)
 where step_h=1 and missing_n=0 order by station,day"""):
        old, new = hours(a), hours(b)
        for step in (1, 3, 6):
            for origin in range(step):
                x, y = [{h for h in grid if h % step == origin} for grid in (old, new)]
                m, n = len(x), len(y)
                check(m * n > 0, "empty shifted grid")
                u, v = [sum(points[s][mid + h] for h in grid) for grid in (x, y)]
                yield s, day, step, origin, int(x != y), v * m - u * n, 10 * m * n


def generate(folder):
    verify()
    out = folder / "depth"
    db = sqlite3.connect(out / "depth.sqlite")
    load(
        db,
        D / "probe_flags.csv",
        "probe_flags",
        {"edition", "zone"},
        "edition,zone,utc_second",
    )
    db.executescript("""
 CREATE TABLE rotations(station text,day text,step_h int,origin_h int,grid_changed int,num int,den int,primary key(station,day,step_h,origin_h)) strict;
 CREATE VIEW timing AS SELECT step_h,origin_h,count(*) n,sum(grid_changed) grids,sum(num<>0) changed,avg(abs(num*1.0/den)) mae_c
 FROM rotations GROUP BY step_h,origin_h;
 CREATE VIEW diagnostics AS WITH samples AS (
 SELECT 'all' sample,zone FROM cohort
 UNION ALL SELECT 'unflagged',zone FROM cohort WHERE zone NOT IN (SELECT zone FROM probe_flags)
 ),past AS (SELECT sample,count(*) identifiers,sum(ever) ever,sum(endpoint) endpoint,sum(returned) returned,sum(changes) changes
 FROM samples JOIN paths USING(zone) GROUP BY sample),
 future AS (SELECT sample,sum(days) tested,sum(early_diff) early_diff,sum(late_diff) late_diff FROM samples JOIN horizons USING(zone) GROUP BY sample),
 met AS (SELECT sample,sum(complete) complete,sum(changed) changed FROM samples JOIN weather USING(zone) WHERE step_h=1 GROUP BY sample)
 SELECT * FROM past JOIN future USING(sample) JOIN met USING(sample);
 """)
    db.executemany("insert into rotations values(?,?,?,?,?,?,?)", matched(db))
    for name, order in [
        ("timing", "step_h,origin_h"),
        ("probe_flags", "edition,zone,utc_second"),
        ("diagnostics", "sample"),
    ]:
        export(out, name, db.execute(f"select * from {name} order by {order}"))
    db.commit()
    db.execute("vacuum")
    db.close()


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve())
