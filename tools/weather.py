"""Build the observation study and its machine-readable audit trail."""

import csv
import sqlite3
import subprocess
import sys
from pathlib import Path

from snapshot import check
from weather_source import ROOT, SOURCE, events, roster, verify


def export(out, name, cur):
    with (out / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow([r[0] for r in cur.description])
        w.writerows(cur)


def load(db, path, name, strings, key):
    with path.open(encoding="utf8", newline="") as f:
        reader = csv.reader(f)
        cols = next(reader)
        types = ",".join(c + (" text" if c in strings else " integer") for c in cols)
        db.execute(f"create table {name}({types},primary key({key})) strict")
        db.executemany(
            f"insert into {name} values({','.join('?' for _ in cols)})",
            ([x or None for x in row] for row in reader),
        )


def generate(folder):
    meta = verify()
    out = folder / "weather"
    out.mkdir()
    h = sqlite3.connect(
        (folder / "history/revisions.sqlite").as_uri() + "?mode=ro", uri=True
    )
    with (out / "targets.csv").open("w", encoding="ascii", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "station,day,base_hour,block,previous,version,old_window,new_window".split(
                ","
            )
        )
        for station in roster():
            w.writerows(events(h, station))
    h.close()
    subprocess.run(
        [
            "cargo",
            "run",
            "--locked",
            "--offline",
            "--release",
            "--bin",
            "weather",
            "--",
            str(SOURCE / "temperature.csv"),
            str(out),
        ],
        cwd=ROOT,
        check=True,
    )
    db = sqlite3.connect(out / "weather.sqlite")
    key = "station,day,version"
    load(
        db,
        SOURCE / "stations.csv",
        "stations",
        set("station name listed_zone zone assignment".split()),
        "station",
    )
    load(db, SOURCE / "temperature.csv", "readings", {"station"}, "station,utc_hour")
    load(
        db,
        out / "targets.csv",
        "targets",
        set("station day version previous old_window new_window".split()),
        key,
    )
    load(
        db,
        out / "pairs.csv",
        "pairs",
        set("station day version".split()),
        key + ",step_h",
    )
    db.executescript("""
    CREATE VIEW comparisons AS SELECT p.*,t.previous,t.block,t.base_hour,t.old_window,t.new_window,s.zone,s.name,s.assignment,
      (shared_n<max(old_n,new_n)) AS distinct_points, old_n=new_n AS equal_count,
      delta_num*1.0/delta_den AS d_mean,(new_min-old_min)/10.0 AS d_min,(new_max-old_max)/10.0 AS d_max,
      (max(old_max,new_max)-min(old_min,new_min))*(max(old_n,new_n)-shared_n)/(10.0*max(old_n,new_n)) AS bound_c
      FROM pairs p JOIN targets t USING(station,day,version) JOIN stations s USING(station);
    CREATE VIEW complete AS SELECT * FROM comparisons WHERE missing_n=0;
    CREATE VIEW station_results AS SELECT station,name,zone,assignment,step_h,count(*) AS candidates,
      count(delta_num) AS eligible,sum(missing_n>0) AS excluded, sum(missing_n=0 AND distinct_points) AS different_sets,
      sum(missing_n=0 AND distinct_points AND equal_count) AS same_count_swaps,
      count(*) FILTER(WHERE delta_num<>0) AS changed_mean,
      count(*) FILTER(WHERE d_min<>0) AS changed_min, count(*) FILTER(WHERE d_max<>0) AS changed_max,
      round(avg(d_mean),9) AS signed_c, round(avg(abs(d_mean)),9) AS mae_c, round(max(abs(d_mean)),9) AS largest_c,
      min(day) FILTER (WHERE missing_n=0) AS first_day,max(day) FILTER (WHERE missing_n=0) AS last_day
      FROM comparisons GROUP BY station,step_h;
    CREATE VIEW schedules AS SELECT step_h,count(*) AS candidates,count(delta_num) AS eligible,
      count(distinct station) FILTER (WHERE missing_n=0) AS stations,count(distinct zone) FILTER (WHERE missing_n=0) AS zones,
      sum(missing_n=0 AND distinct_points) AS different_sets,
      sum(missing_n=0 AND distinct_points AND equal_count) AS same_count_swaps,
      count(*) FILTER (WHERE delta_num<>0) AS changed_mean,
      count(*) FILTER (WHERE d_min<>0) AS changed_min, count(*) FILTER (WHERE d_max<>0) AS changed_max,
      count(*) FILTER (WHERE (old_min<0)<>(new_min<0)) AS below_zero_switch,
      round(avg(d_mean),9) AS signed_c,round(avg(abs(d_mean)),9) AS mae_c,round(max(abs(d_mean)),9) AS largest_c,
      min(day) FILTER (WHERE missing_n=0) AS first_day,max(day) FILTER (WHERE missing_n=0) AS last_day
      FROM comparisons GROUP BY step_h;
    CREATE VIEW matched AS SELECT p.* FROM complete p JOIN
      (SELECT station,day,version FROM complete WHERE step_h=1) USING(station,day,version);
    CREATE VIEW influence AS WITH total AS (select step_h,count(*) n,sum(delta_num<>0) as changes,sum(abs(d_mean)) absolute from complete group by step_h)
      select c.step_h,c.station AS omitted, t.n-count(*) AS remaining, t.changes-sum(c.delta_num<>0) AS changed_mean,
      round((t.absolute-sum(abs(c.d_mean)))/(t.n-count(*)),9) AS mae_c from complete c join total t using(step_h) group by c.step_h,c.station;
    """)
    for name, order in [
        ("station_results", "step_h,station"),
        ("schedules", "step_h"),
        ("influence", "step_h,omitted"),
    ]:
        export(out, name, db.execute(f"select * from {name} order by {order}"))
    export(
        out,
        "matched_summary",
        db.execute("""select step_h,count(*) eligible,sum(distinct_points) different_sets,sum(delta_num<>0) changed_mean,
           sum(d_min<>0) changed_min,sum(d_max<>0) changed_max,round(avg(abs(d_mean)),9) mae_c from matched group by step_h order by step_h"""),
    )
    check(
        db.execute("select count(*) from readings").fetchone()[0]
        == sum(f["kept"] for f in meta["archives"]),
        "input count",
    )
    check(
        db.execute(
            "select count(*) from complete where abs(d_mean)>bound_c+1e-12"
        ).fetchone()[0]
        == 0,
        "bound",
    )
    from boundary import audit

    audit(out, db, export)
    db.commit()
    print(db.execute("select * from schedules order by step_h").fetchall())
    db.close()
    (out / "NOTICE.md").write_bytes(
        (SOURCE / "NOTICE.md")
        .read_text()
        .replace("(sources.json)", "(../../observations/sources.json)")
        .replace("(../docs/", "(../../docs/")
        .encode()
    )


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve())
