"""Exploratory year-edge audit and resolution sensitivity, outside the primary protocol."""

from datetime import date
from pathlib import Path
import csv, sqlite3, sys, tempfile, subprocess
from snapshot import ROOT, check
from physical_source import D, verify
from weather import export, load
from revisions import parts


def generate(folder):
    verify()
    out = folder / "physical"
    db = sqlite3.connect(out / "physical.sqlite")
    db.execute("attach database ? as prior", (str(folder / "depth/depth.sqlite"),))
    with tempfile.TemporaryDirectory() as wd:
        wd = Path(wd)
        with (wd / "targets.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow("site,day,mid,early,old_window,new_window".split(","))
            for (
                s,
                d,
                v,
                a,
                b,
            ) in db.execute("""select e.site,e.day,h.early,g.early_window,g.reference_window
    from exclusions e join sites s on s.site=e.site and s.year=cast(substr(e.day,1,4) as integer)
    join prior.horizons h on h.zone=s.zone and h.year=s.year
    join prior.segments g on g.zone=s.zone and e.day>=g.start_date and e.day<g.until_date
    where e.reason='year_edge' order by e.site,e.day"""):
                w.writerow(
                    [
                        s,
                        d,
                        (date.fromisoformat(d) - date(1970, 1, 1)).days * 24,
                        v,
                        a,
                        b,
                    ]
                )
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
                wd,
            ],
            cwd=ROOT,
            check=True,
        )
        load(
            db,
            wd / "targets.csv",
            "guard_targets",
            set("site day early old_window new_window".split()),
            "site,day",
        )
        load(
            db,
            wd / "estimates.csv",
            "guard_estimates",
            set("product site day metric".split()),
            "product,site,day,metric",
        )
    db.executescript("""
 CREATE VIEW year_edges AS SELECT s.zone,t.site,t.day,t.early,t.old_window,t.new_window,
 e.product,e.metric,e.aligned,e.missing,e.old_num*1.0/e.den old_value,e.new_num*1.0/e.den new_value,
 (e.new_num-e.old_num)*1.0/e.den delta,e.lo_num*1.0/e.den lower_delta,e.hi_num*1.0/e.den upper_delta
 FROM guard_estimates e JOIN guard_targets t USING(site,day)
 JOIN sites s ON s.site=t.site AND s.year=cast(substr(t.day,1,4) AS INTEGER)
 WHERE metric IN ('precip','solar','pressure');
 CREATE TABLE quantized(site text,day text,old_centi int,new_centi int,PRIMARY KEY(site,day)) STRICT;
 CREATE VIEW resolution AS SELECT a.cohort,count(*) n,
 sum(a.changed) power_native,sum(q.old_centi<>q.new_centi) power_rounded,sum(b.changed) era5_native,
 sum(a.changed<>b.changed) raw_disagreements,sum((q.old_centi<>q.new_centi)<>b.changed) rounded_disagreements,
 sum(a.wet_switch) power_wet,sum((q.old_centi>=100)<>(q.new_centi>=100)) rounded_wet,sum(b.wet_switch) era5_wet,
 sum(a.wet_switch AND b.wet_switch) both_wet
 FROM quantized q JOIN main a USING(site,day) JOIN main b USING(site,day)
 WHERE a.metric='precip' AND a.product='power' AND b.metric='precip' AND b.product='era5'
 GROUP BY a.cohort;
 """)
    check(
        db.execute("select count(*),sum(missing) from year_edges").fetchone()
        == (168, 0),
        "guard coverage",
    )
    points = {}
    with (D / "hourly.csv").open() as f:
        it = csv.reader(f)
        next(it)
        for p, s, t, x, _, _ in it:
            if p == "power" and x:
                points[s, int(t)] = ((int(x) + 5) // 10) * 10

    def quantized():
        for (
            s,
            d,
            mid,
            x,
            y,
        ) in db.execute("""select t.site,t.day,t.mid,t.old_window,t.new_window
   from targets t join paired p using(site,day) where p.metric='precip' order by t.site,t.day"""):
            a, b = [
                sum(
                    points[s, mid + i]
                    for l, h in parts(z)
                    for i in range(l // 3600, h // 3600)
                )
                for z in (x, y)
            ]
            yield s, d, a, b

    db.executemany("insert into quantized values(?,?,?,?)", quantized())
    for name, order in [
        ("year_edges", "site,day,product,metric"),
        ("resolution", "cohort"),
    ]:
        export(out, name, db.execute(f"select * from {name} order by {order}"))
    db.commit()
    db.execute("vacuum")
    db.close()


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve())
