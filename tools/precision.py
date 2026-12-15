"""Sensitivity of release contrasts to whole-degree reporting on the same matched observations."""

import csv
from fractions import Fraction as F

from boundary import indices
from coverage_source import C
from snapshot import check
from weather import export


def nearest(t, mode):
    if mode == "native":
        return t
    q, r = divmod(abs(t), 10)
    up = r > 5 or (
        r == 5
        and (
            mode == "half_away"
            or (mode == "half_even" and q % 2 == 1)
            or (mode == "half_upward" and t > 0)
        )
    )
    return (-1 if t < 0 else 1) * 10 * (q + int(up))


def run(db, out):
    canada = {}
    with (C / "hourly.csv").open() as f:
        for row in csv.DictReader(f):
            if row["provider"] == "ECCC":
                canada[row["site"], int(row["utc_hour"])] = int(row["tenths_c"])
    isd = {
        (s, h): t
        for s, h, t in db.execute(
            "select station,utc_hour,temp_tenths_c from base.readings where station in (select counterpart from sites where design='archive')"
        )
    }
    mapping = dict(
        db.execute("select site,counterpart from sites where design='archive'")
    )
    db.execute("""create table precision(site text,mode text,overlap_hours integer,prior_whole integer,native_whole integer,equal_hours integer,
                    joint integer,equal_contrast integer,switches integer,mean_gap_c real,primary key(site,mode)) strict""")
    for site, s in sorted(mapping.items()):
        overlap = [
            (v, isd[s, h])
            for (code, h), v in canada.items()
            if code == site and (s, h) in isd
        ]
        common = db.execute(
            """select a.base_hour,a.old_window,a.new_window,b.delta_num,b.delta_den,c.delta_num,c.delta_den
                    from targets a join pairs b using(station,day,version) join pairs c on c.station=? and c.day=a.day and c.version=a.version
                    where a.station=? and b.missing_n=0 and c.missing_n=0""",
            ("O" + s, site),
        ).fetchall()
        for mode in ("native", "half_even", "half_away", "half_upward"):
            gaps = []
            switches = 0
            for base, a, b, num, den, u, v in common:

                def mean(w):
                    hours = indices(w, 1)
                    return F(
                        sum(nearest(canada[site, base + i], mode) for i in hours),
                        10 * len(hours),
                    )

                difference = mean(b) - mean(a)
                if mode == "native":
                    check(difference == F(num, den), "native precision")
                gaps.append(abs(difference - F(u, v)))
                switches += bool(difference) != bool(u)
            db.execute(
                "insert into precision values(?,?,?,?,?,?,?,?,?,?)",
                (
                    site,
                    mode,
                    len(overlap),
                    sum(b % 10 == 0 for a, b in overlap),
                    sum(a % 10 == 0 for a, b in overlap),
                    sum(nearest(a, mode) == b for a, b in overlap),
                    len(common),
                    gaps.count(0),
                    switches,
                    float(sum(gaps) / len(common)),
                ),
            )
    export(out, "precision", db.execute("select * from precision order by site,mode"))
    export(
        out,
        "rounding",
        db.execute("""select mode,sum(overlap_hours) overlap_hours,sum(prior_whole) prior_whole,sum(native_whole) native_whole,
         sum(equal_hours) equal_hours,sum(joint) joint,sum(equal_contrast) equal_contrast,sum(switches) switches,
         round(sum(joint*mean_gap_c)/sum(joint),9) mean_gap_c from precision group by mode order by mode"""),
    )
    db.execute("""create table threshold(site text,day text,version text,paired integer,mode text,
      old_min_tenths integer,new_min_tenths integer,prior_old integer,prior_new integer,
      changed_mean integer,primary key(site,day,version,mode)) strict""")

    def tests():
        for (
            code,
            d,
            v,
            base,
            old,
            new,
            prior_old,
            prior_new,
        ) in db.execute("""select t.station,t.day,t.version,t.base_hour,t.old_window,t.new_window,r.old_min,r.new_min
          from targets t join pairs p using(station,day,version) join sites s on s.site=t.station
          join pairs r on r.station='O'||s.counterpart and r.day=t.day and r.version=t.version
          where s.design='archive' and p.missing_n=0 order by 1,2,3"""):
            a, b = [[canada[code, base + i] for i in indices(w, 1)] for w in (old, new)]
            for mode in ("native", "half_even", "half_away", "half_upward"):
                x, y = [[nearest(t, mode) for t in group] for group in (a, b)]
                yield (
                    code,
                    d,
                    v,
                    int(prior_old is not None),
                    mode,
                    min(x),
                    min(y),
                    prior_old,
                    prior_new,
                    int(sum(x) * len(y) != sum(y) * len(x)),
                )

    db.executemany("insert into threshold values(?,?,?,?,?,?,?,?,?,?)", tests())
    db.execute("""create view threshold_summary as select mode,paired,count(*) n,sum(changed_mean) changed_mean,
        sum((old_min_tenths<0)<>(new_min_tenths<0)) below_zero_switch,
        sum((prior_old<0)<>(prior_new<0)) prior_switch from threshold group by mode,paired""")
    export(
        out,
        "threshold_summary",
        db.execute("select * from threshold_summary order by paired desc,mode"),
    )
