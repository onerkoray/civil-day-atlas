"""Study 05. Separate historical expansion, alternate archives and common shifts."""

import csv
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from coverage_source import C, sites, verify
from snapshot import ROOT, check
from weather import export, load
from weather_source import BASE, events


def rows(f):
    with f.open(encoding="utf8", newline="") as src:
        yield from csv.DictReader(src)


def runs(folder):
    year = {}
    for r in rows(folder / "tables/runs.csv"):
        start = max(date.fromisoformat(r["from_date"]), date(2024, 1, 2))
        end = min(date.fromisoformat(r["until_date"]), date(2024, 12, 31))
        if start >= end:
            continue
        for j in range((end - start).days):
            d = start + timedelta(days=j)
            year[r["zone"], str(d)] = -int(r["offset_s"])
    return year


def generate(folder):
    verify()
    out = folder / "coverage"
    out.mkdir()
    h = sqlite3.connect(
        (folder / "history/revisions.sqlite").as_uri() + "?mode=ro", uri=True
    )
    calendar = runs(folder)
    db = sqlite3.connect(out / "coverage.sqlite")
    db.execute("pragma temp_store=memory")
    db.execute("attach database ? as base", (str(folder / "weather/weather.sqlite"),))
    load(
        db,
        C / "sites.csv",
        "sites",
        set("site design source_id name region listed_zone zone counterpart".split()),
        "site",
    )
    db.execute("""insert into sites select 'O'||station,'original',station,name,
        case when zone in ('America/Guyana','America/Bogota') then 'South America'
        when zone like 'America/%' then 'North America' when zone like 'Asia/%' then 'Asia'
        when zone like 'Antarctica/%' then 'Polar' when zone like 'Pacific/%' then 'Oceania' else 'Europe' end,
        listed_zone,zone,null from base.stations""")
    # Same event keys allow source substitution while keeping the target dates fixed.
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        with (wd / "targets.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(
                "station,day,base_hour,block,previous,version,old_window,new_window".split(
                    ","
                )
            )
            for r in sites():
                if r["design"] in ("archive", "historical"):
                    w.writerows(events(h, {**r, "station": r["site"]}))
                    continue
                for j in range(364):
                    d = date(2024, 1, 2) + timedelta(days=j)
                    a = calendar.get((r["zone"], str(d)))
                    if a is None:
                        continue
                    w.writerow(
                        (
                            r["site"],
                            d,
                            (d - BASE).days * 24,
                            0,
                            "2026f",
                            "plus1",
                            f"{a}:{a + 86400}",
                            f"{a + 3600}:{a + 90000}",
                        )
                    )
        load(
            db,
            wd / "targets.csv",
            "targets",
            set("station day previous version old_window new_window".split()),
            "station,day,version",
        )
        with (wd / "points.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["station", "utc_hour", "temp_tenths_c"])
            for row in rows(C / "hourly.csv"):
                w.writerow([row["site"], row["utc_hour"], row["tenths_c"]])
        subprocess.run(
            [
                "cargo",
                "run",
                "--release",
                "--offline",
                "--locked",
                "--bin",
                "weather",
                "--",
                str(wd / "points.csv"),
                str(wd),
            ],
            cwd=ROOT,
            check=True,
        )
        load(
            db,
            wd / "pairs.csv",
            "pairs",
            {"station", "day", "version"},
            "station,day,version,step_h",
        )
    db.execute("delete from pairs where step_h<>1")
    db.execute(
        "insert into pairs select 'O'||station,day,version,step_h,old_n,new_n,shared_n,missing_n,old_sum,old_min,old_max,new_sum,new_min,new_max,delta_num,delta_den from base.pairs where step_h=1"
    )
    db.execute(
        "insert into targets select 'O'||station,day,base_hour,block,previous,version,old_window,new_window from base.targets"
    )
    # For the 24h shift experiment, retain whether provider labels are uniform across the union.
    sources = defaultdict(dict)
    for r in rows(C / "hourly.csv"):
        if r["site"][0] == "G":
            sources[r["site"]][int(r["utc_hour"])] = r["provider"]
    db.execute(
        "create table labels(site text,day text,providers integer,primary key(site,day)) strict"
    )

    def providers():
        for s, d, mid, w in db.execute(
            "select station,day,base_hour,old_window from targets where station like 'G%'"
        ):
            start = mid - (-int(w.split(":")[0]) // 3600)
            yield s, d, len({sources[s].get(start + k) for k in range(25)} - {None})

    db.executemany("insert into labels values(?,?,?)", providers())
    db.executescript("""
    CREATE VIEW panel AS SELECT s.design,s.site,s.name,s.region,s.zone,s.counterpart,t.day,t.previous,t.version,t.block,
        t.old_window,t.new_window,p.old_n,p.new_n,p.shared_n,p.missing_n,l.providers,
        p.delta_num,p.delta_den,p.delta_num*1.0/p.delta_den d_mean,
        (p.new_min-p.old_min)/10.0 d_min,(p.new_max-p.old_max)/10.0 d_max
        FROM pairs p JOIN targets t USING(station,day,version) JOIN sites s ON s.site=t.station
        LEFT JOIN labels l ON l.site=s.site AND l.day=t.day;
    CREATE VIEW matched AS SELECT a.design,a.site,a.counterpart,a.day,a.version,a.missing_n AS direct_missing,b.missing_n AS prior_missing,
        a.d_mean AS direct,b.d_mean AS prior,a.delta_num*b.delta_den=b.delta_num*a.delta_den AS same_difference,
        (a.delta_num=0)<>(b.delta_num=0) AS switch, abs(a.d_mean-b.d_mean) AS gap_c
        FROM panel a JOIN panel b ON b.site=CASE a.design WHEN 'archive' THEN 'O'||a.counterpart ELSE a.counterpart END
         AND a.day=b.day AND a.version=b.version WHERE a.design IN ('archive','check');
    CREATE TABLE scenarios(design text,site text,region text,zone text,day text,version text,d_mean real,d_min real,d_max real,providers integer);
    INSERT INTO scenarios SELECT design,site,region,zone,day,version,d_mean,d_min,d_max,providers FROM panel;
    INSERT INTO scenarios SELECT 'expanded',site,region,zone,day,version,d_mean,d_min,d_max,providers FROM panel WHERE design IN ('historical','original');
    INSERT INTO scenarios SELECT 'substitution',site,region,zone,day,version,d_mean,d_min,d_max,providers FROM panel
        WHERE design IN ('archive','historical') OR (design='original' AND substr(site,2) NOT IN (SELECT counterpart FROM sites WHERE design='archive'));
    CREATE VIEW crosscheck AS SELECT site,counterpart,count(*) candidates,sum(direct_missing=0) direct_n,sum(prior_missing=0) prior_n,
        count(same_difference) joint, sum(same_difference) agreed,sum(switch) switches, round(avg(gap_c),9) mean_gap_c
        FROM matched GROUP BY site,counterpart;
    CREATE VIEW station_table AS SELECT design,site,region,zone,count(*) screened,count(d_mean) n,count(*) filter(where d_mean<>0) changed,
       avg(d_mean<>0) share,avg(abs(d_mean)) mae_c,avg(d_mean) signed_c,avg(d_min<>0) min_share,avg(d_max<>0) max_share
       FROM scenarios GROUP BY design,site;
    CREATE VIEW regions AS SELECT design,region,count(*) sites,sum(n>0) contributing,sum(screened) screened,sum(n) n,sum(changed) changed,
      sum(changed)*1.0/nullif(sum(n),0) pooled_share,avg(share) station_share,avg(mae_c) station_mae_c
      FROM station_table GROUP BY design,region;
    CREATE VIEW totals AS SELECT design,count(*) sites,sum(n>0) contributing,sum(screened) screened,sum(n) n,sum(changed) changed,
      sum(changed)*1.0/sum(n) pooled_share,sum(n*mae_c)/sum(n) pooled_mae_c,
      avg(share) station_share,avg(mae_c) station_mae_c,max(n)*1.0/sum(n) largest_weight,
      1.0*sum(n)*sum(n)/sum(n*n) effective_sites,
      (select avg(r.station_share) from regions r where r.design=t.design) balanced_share,
      (select avg(r.station_mae_c) from regions r where r.design=t.design) balanced_mae_c,
      1.0*sum(changed)/sum(screened) lower_share,1.0-(sum(n)-sum(changed))*1.0/sum(screened) upper_share
      FROM station_table t GROUP BY design;
    CREATE VIEW omitted AS SELECT t.design,s.site omitted,t.n-s.n remaining,
       (t.changed-s.changed)*1.0/(t.n-s.n) pooled_share,(t.pooled_mae_c*t.n-s.mae_c*s.n)/(t.n-s.n) pooled_mae_c
       FROM totals t join station_table s using(design) where s.n>0 and t.n>s.n;
    CREATE VIEW sensitivity AS SELECT design,region omitted_region,avg(station_share) over (partition by design rows between unbounded preceding and unbounded following exclude current row) share,
       avg(station_mae_c) over (partition by design rows between unbounded preceding and unbounded following exclude current row) mae_c
       FROM regions WHERE n>0;
    """)
    check(
        db.execute("select count(*) from matched where design='archive'").fetchone()
        == (7390,),
        "unpaired events",
    )
    for table, order in [
        ("crosscheck", "site"),
        ("totals", "design"),
        ("station_table", "design,site"),
        ("regions", "design,region"),
        ("omitted", "design,omitted"),
        ("sensitivity", "design,omitted_region"),
        ("matched", "site,day,version"),
        ("panel", "site,day,version"),
    ]:
        export(out, table, db.execute(f"select * from {table} order by {order}"))
    import precision

    precision.run(db, out)
    db.commit()
    db.execute("vacuum")
    db.close()
    shutil.copyfile(C / "NOTICE.md", out / "NOTICE.md")
    print("PASS coverage tables and paired archive keys")


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve())
