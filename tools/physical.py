"""Build study 07 from the frozen long archive and paired gridded extracts."""

import csv, shutil, sqlite3, subprocess, sys
from datetime import date, timedelta
from pathlib import Path
from snapshot import check, ROOT
from physical_source import D, verify, rows
from weather import load, export


def targets(db, out):
    with (
        (out / "targets.csv").open("w", newline="") as f,
        (out / "exclusions.csv").open("w", newline="") as g,
    ):
        w, e = [csv.writer(x, lineterminator="\n") for x in (f, g)]
        w.writerow("site,day,mid,early,old_window,new_window".split(","))
        e.writerow(["site", "day", "reason"])
        for row in rows(D / "sites.csv"):
            s, z, y = row["site"], row["zone"], int(row["year"])
            (v, n) = db.execute(
                "select early,early_diff from prior.horizons where year=? and zone=?",
                (y, z),
            ).fetchone()
            found = 0
            for first, count, a, b in db.execute(
                "select start_date,days,early_window,reference_window from prior.segments where year=? and zone=? and early_window<>reference_window order by start_date",
                (y, z),
            ):
                for i in range(count):
                    d = date.fromisoformat(first) + timedelta(days=i)
                    found += 1
                    if d in (date(y, 1, 1), date(y, 12, 31)):
                        e.writerow([s, d, "year_edge"])
                    elif "skipped" in (a, b):
                        e.writerow([s, d, "empty_window"])
                    else:
                        w.writerow([s, d, (d - date(1970, 1, 1)).days * 24, v, a, b])
            check(found == n and n > 0, "incomplete schedule")


def generate(folder):
    verify()
    out = folder / "physical"
    out.mkdir()
    shutil.copyfile(D / "NOTICE.md", out / "NOTICE.md")
    db = sqlite3.connect(out / "physical.sqlite")
    db.execute("attach database ? as prior", (str(folder / "depth/depth.sqlite"),))
    targets(db, out)
    subprocess.run(
        [
            "cargo",
            "run",
            "--release",
            "--locked",
            "--offline",
            "--bin",
            "physical",
            "--",
            D / "hourly.csv",
            out,
        ],
        cwd=ROOT,
        check=True,
    )
    load(
        db,
        D / "sites.csv",
        "sites",
        set("cohort site name region zone lat lon".split()),
        "site,year",
    )
    load(
        db,
        out / "targets.csv",
        "targets",
        set("site day early old_window new_window".split()),
        "site,day",
    )
    load(
        db, out / "exclusions.csv", "exclusions", {"site", "day", "reason"}, "site,day"
    )
    load(
        db,
        out / "estimates.csv",
        "estimates",
        set("product site day metric".split()),
        "product,site,day,metric",
    )
    db.executescript("""
 CREATE TABLE temperatures AS SELECT station site,day,delta_num,delta_den
 FROM prior.contrasts WHERE step_h=1 AND delta_num IS NOT NULL;
 CREATE UNIQUE INDEX temp_idx ON temperatures(site,day);
 CREATE VIEW panel AS
 SELECT s.cohort,s.region,s.zone,t.site,t.day,t.early,e.product,e.metric,e.aligned,e.missing,
 e.old_num*1.0/e.den old_value,e.new_num*1.0/e.den new_value,
 (e.new_num-e.old_num)*1.0/e.den delta,e.lo_num*1.0/e.den lower_delta,e.hi_num*1.0/e.den upper_delta,
 (e.old_num<>e.new_num) changed,(e.lo_num>0 OR e.hi_num<0) definite,
 (e.lo_num<>e.hi_num) uncertain,
 CASE WHEN e.metric LIKE 'precip%' THEN (e.old_num>=e.den)<>(e.new_num>=e.den) END wet_switch,
 CASE WHEN e.metric LIKE 'precip%' THEN (e.old_lo>=e.den AND e.new_hi<e.den) OR (e.new_lo>=e.den AND e.old_hi<e.den) END wet_definite,
 (e.new_num>e.old_num)-(e.new_num<e.old_num) direction,
 (f.day IS NOT NULL) has_temp, (f.delta_num<>0) temp_changed
 FROM estimates e JOIN targets t USING(site,day)
 JOIN sites s ON s.site=t.site AND s.year=cast(substr(t.day,1,4) AS INTEGER)
 LEFT JOIN temperatures f ON f.site=t.site AND f.day=t.day;
 CREATE VIEW main AS SELECT * FROM panel WHERE metric IN ('precip','solar','pressure');
 CREATE VIEW summary AS SELECT cohort,product,metric,aligned,count(*) screened,count(delta) n,
 sum(changed) changed,sum(definite) definite,sum(uncertain) uncertain,sum(wet_switch) wet_switch,
 sum(wet_definite) wet_definite,avg(abs(delta)) mae,avg(delta) signed_mean
 FROM main GROUP BY cohort,product,metric,aligned;
 CREATE VIEW by_site AS SELECT cohort,site,region,zone,product,metric,aligned,count(delta) n,
 sum(changed) changed,sum(definite) definite,sum(wet_switch) wet_switch,avg(abs(delta)) mae
 FROM main GROUP BY cohort,site,region,zone,product,metric,aligned;
 CREATE VIEW paired AS SELECT a.cohort,a.zone,a.site,a.day,a.metric,a.delta power_delta,b.delta era5_delta,
 a.direction=b.direction same_sign,a.changed AND b.changed both_changed,
 a.direction=-b.direction AND a.changed opposite,(a.changed<>b.changed) one_changed,
 (a.changed=0 AND b.changed=0) neither,a.has_temp,a.temp_changed
 FROM main a JOIN main b USING(site,day,metric)
 WHERE a.product='power' AND b.product='era5' AND a.aligned=1 AND a.delta IS NOT NULL AND b.delta IS NOT NULL;
 CREATE VIEW concordance AS SELECT cohort,metric,count(*) n,sum(neither) neither,sum(one_changed) one_changed,
 sum(both_changed) both_changed,sum(opposite) opposite,sum(same_sign) same_sign
 FROM paired GROUP BY cohort,metric;
 CREATE VIEW label_test AS SELECT a.cohort,a.zone,a.site,a.day,a.metric,a.delta correct_delta,b.delta naive_delta,
 a.changed<>b.changed decision_flip,a.direction<>b.direction direction_flip,
 a.wet_switch<>b.wet_switch wet_flip
 FROM main a JOIN panel b ON b.site=a.site AND b.day=a.day AND b.metric=a.metric||'_naive' AND b.product=a.product
 WHERE a.product='era5' AND a.aligned=1 AND a.delta IS NOT NULL AND b.delta IS NOT NULL;
 CREATE VIEW label_summary AS SELECT cohort,metric,count(*) n,sum(decision_flip) decision_flips,
 sum(direction_flip) direction_flips,sum(wet_flip) wet_flips,avg(abs(correct_delta-naive_delta)) mean_gap
 FROM label_test GROUP BY cohort,metric;
 CREATE VIEW matched AS SELECT product,metric,aligned,count(*) n,sum(temp_changed) temperature_changes,
 sum(changed) changes,sum(changed AND temp_changed) both_changed,sum(definite) definite
 FROM main WHERE has_temp AND missing=0 GROUP BY product,metric,aligned;
 """)
    for name, order in [
        ("summary", "cohort,product,metric,aligned"),
        ("by_site", "site,product,metric,aligned"),
        ("concordance", "cohort,metric"),
        ("label_summary", "cohort,metric"),
        ("matched", "product,metric,aligned"),
        ("paired", "site,day,metric"),
        ("label_test", "site,day,metric"),
        ("main", "site,day,product,metric"),
    ]:
        export(out, name, db.execute(f"select * from {name} order by {order}"))
    db.commit()
    db.execute("vacuum")
    db.close()


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve())
