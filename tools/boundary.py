"""Identify a mean difference when individual means are not recoverable."""

from functools import lru_cache

from revisions import parts


@lru_cache(maxsize=None)
def indices(window, step):
    return frozenset(
        i
        for i in range(-24, 48, step)
        if any(a <= 3600 * i < b for a, b in parts(window))
    )


def audit(out, db, export):
    readings = {(s, h): t for s, h, t in db.execute("select * from readings")}
    db.execute("""create table contrasts(station text,day text,version text,step_h integer,
        status text,num integer,den integer,primary key(station,day,version,step_h)) strict""")

    def build_rows():
        for (
            s,
            d,
            v,
            h,
            start,
            a,
            b,
            missing,
            num,
            den,
        ) in db.execute("""select station,day,version,step_h,base_hour,
          old_window,new_window,missing_n,delta_num,delta_den from comparisons where distinct_points order by station,day,version,step_h"""):
            left, right = indices(a, h), indices(b, h)
            if missing == 0:
                status = "complete"
            elif len(left) == len(right) and all(
                (s, start + i) in readings for i in left ^ right
            ):
                num = sum(readings[s, start + i] for i in right - left) - sum(
                    readings[s, start + i] for i in left - right
                )
                den = 10 * len(left)
                status = "edges"
            else:
                status = "unknown"
            yield (s, d, v, h, status, num, den)

    db.executemany("insert into contrasts values (?,?,?,?,?,?,?)", build_rows())
    db.execute("""create view identification as select step_h,count(*) target,
        sum(status='complete') complete,sum(status='edges') edge_only,sum(status='unknown') unresolved,
        count(*) filter(where status='edges' and num<>0) edge_changed,
        count(*) filter(where num<>0) known_changed,
        count(*) filter(where num=0) known_unchanged,
        count(distinct station) filter(where num is not null) stations,
        round(count(*) filter(where num<>0)*1.0/count(*),9) lower_share,
        round(1-count(*) filter(where num=0)*1.0/count(*),9) upper_share
        from contrasts group by step_h""")
    export(
        out,
        "contrasts",
        db.execute("select * from contrasts order by station,day,version,step_h"),
    )
    export(
        out,
        "identification",
        db.execute("select * from identification order by step_h"),
    )
