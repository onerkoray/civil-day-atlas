"""Study 08. Survey estimation and paired sensitivity on distinct samples."""

from collections import defaultdict
from datetime import date
from pathlib import Path
import math, sqlite3, statistics, sys, subprocess, shutil
from draw import ROOT, D, make, write, rows, hours
from survey_source import panel
from snapshot import check
from weather import export, load

METRICS = ["wet", "changed", "duration"]


def labels(w):
    a = hours(w)
    return [i + 1 for l, h in zip(a[::2], a[1::2]) for i in range(l, h)]


def measure(folder, out):
    frame, dates, jobs = make(folder)
    check(
        jobs == list({**r, "year": int(r["year"])} for r in rows(D / "draw.csv")),
        "draw drift",
    )
    write(out / "frame.csv", frame)
    units = {(u["zone"], u["year"]): u for u in frame}
    daily = []
    clusters = []
    for r, v in panel():
        k = r["zone"], int(r["year"])
        u = units[k]
        events = []
        for d, a, b in dates[k]:
            mid = (d - date(1970, 1, 1)).days * 24
            old, new = labels(a), labels(b)
            p, q = (sum(v[mid + i] for i in g) for g in (old, new))
            events.append(
                dict(
                    zone=k[0],
                    year=k[1],
                    site=u["site"],
                    day=d.isoformat(),
                    early=a,
                    reference=b,
                    old_centi=p,
                    new_centi=q,
                    wet=int((p >= 100) != (q >= 100)),
                    changed=int(p != q),
                    duration=int(len(old) != len(new)),
                )
            )
        daily.extend(events)
        clusters.append(
            dict(
                stratum=u["stratum"],
                zone=k[0],
                year=k[1],
                site=u["site"],
                population=u["population"],
                draws=u["draws"],
                dates=len(events),
                **{m: sum(r[m] for r in events) for m in METRICS},
            )
        )
    write(out / "daily.csv", daily)
    write(out / "clusters.csv", clusters)
    return frame, clusters


def distance(a, b):
    x, y = map(math.radians, a)
    u, v = map(math.radians, b)
    return 12742 * math.asin(
        math.sqrt(
            min(
                1,
                math.sin((x - u) / 2) ** 2
                + math.cos(x) * math.cos(u) * math.sin((y - v) / 2) ** 2,
            )
        )
    )


def geography(coords, radius):
    keys = sorted(coords)
    rep = {s: s for s in keys}
    for i, s in enumerate(keys):
        for t in keys[i + 1 :]:
            if distance(coords[s], coords[t]) <= radius:
                a, b = sorted((rep[s], rep[t]))
                rep = {k: (a if v == b else v) for k, v in rep.items()}
    return rep


def group(folder, clusters):
    blocks = [
        dict(
            scheme=r["stratum"],
            block=f"{r['zone']}/{r['year']}",
            population=r["population"],
            a=r["wet"],
            b=r["changed"],
            c=r["duration"],
        )
        for r in clusters
    ]
    by = defaultdict(lambda: [0, 0, 0])
    membership = []
    db = sqlite3.connect(
        (folder / "physical/physical.sqlite").as_uri() + "?mode=ro", uri=True
    )
    for cohort in ("linked", "extension"):
        series = db.execute(
            """select w.site,w.day,w.power_move,w.era5_move,s.lat,s.lon,w.power_old,w.power_new,w.era5_old,w.era5_new from wet w join sites s on w.site=s.site and s.year=cast(substr(w.day,1,4) as int) where w.cut_centi=100 and w.cohort=? order by w.site,w.day""",
            (cohort,),
        ).fetchall()
        coords = {s: (float(a), float(b)) for s, _, _, _, a, b, *_ in series}
        space = {k: geography(coords, k) for k in (1500, 3000)}
        for s in sorted(coords):
            membership.append(
                dict(
                    cohort=cohort,
                    site=s,
                    latitude=coords[s][0],
                    longitude=coords[s][1],
                    near=space[1500][s],
                    wide=space[3000][s],
                )
            )
        for s, d, p, e, _, _, po, pn, eo, en in series:
            t = date.fromisoformat(d).toordinal()
            groups = {
                "week": f"{s}/{(t - 1) // 7}",
                "month30": f"{s}/{(t - 1) // 30}",
                "site": s,
                "near": space[1500][s],
                "wide": space[3000][s],
            }
            for outcome, flag, other in [
                ("wet", p != 0, e != 0),
                ("changed", po != pn, eo != en),
            ]:
                for scheme, k in groups.items():
                    row = by[(f"{cohort}_{outcome}_{scheme}", k)]
                    row[0] += flag
                    row[1] += other
                    row[2] += 1
    db.close()
    blocks.extend(
        dict(scheme=s, block=k, population=0, a=a, b=b, c=n)
        for (s, k), (a, b, n) in sorted(by.items())
    )
    return blocks, membership


def quantile(v, p):
    x = (len(v) - 1) * p
    i = int(x)
    return v[i] + (v[i + 1] - v[i]) * (x - i)


def interval(xs):
    v = sorted(xs)
    check(len(v) == 9999, "replicates")
    return dict(
        boot_low=round(quantile(v, 0.025), 10),
        boot_high=round(quantile(v, 0.975), 10),
        boot_se=round(statistics.stdev(v), 10),
    )


def calculate(frame, clusters, blocks, out):
    design = defaultdict(list)
    for u in clusters:
        design[u["stratum"]].append(u)
    used = [u for u in frame if u["population"]]
    denom = sum(u["aligned"] for u in used)
    raw = sum(u["dates"] for u in clusters)
    fitted = sum(u["dates"] * u["population"] / u["draws"] for u in clusters)
    groups = defaultdict(list)
    for r in blocks:
        if not r["population"]:
            groups[r["scheme"]].append(r)
    survey = defaultdict(list)
    paired = defaultdict(list)
    for r in rows(out / "draws.csv"):
        if r["scheme"] == "survey":
            for m, col in zip(METRICS, "abc"):
                survey[m].append(float(r[col]) / denom)
        else:
            paired[r["scheme"]].append((int(r["a"]) - int(r["b"])) / int(r["c"]))
    results = []
    details = []
    for m in METRICS:
        ht = variance = 0.0
        for h, g in sorted(design.items()):
            big, n = g[0]["population"], len(g)
            check(g[0]["draws"] == n and (big == n or n >= 2), "sample size")
            counts = [u[m] for u in g]
            total = big * sum(counts) / n
            var = big * (big - n) * statistics.variance(counts) / n if big > n else 0.0
            ht += total
            variance += var
            details.append(
                dict(
                    stratum=h,
                    metric=m,
                    population=big,
                    draws=n,
                    sample_events=sum(counts),
                    estimated_total=round(total, 9),
                    variance=round(var, 9),
                )
            )
        rate = ht / denom
        se = math.sqrt(variance) / denom
        count = sum(u[m] for u in clusters)
        results.append(
            dict(
                metric=m,
                sample_events=count,
                sample_dates=raw,
                frame_dates=denom,
                raw=count / raw,
                ratio=ht / fitted,
                estimate=rate,
                se=se,
                low=rate - 1.95996398454 * se,
                high=rate + 1.95996398454 * se,
                **interval(survey[m]),
                census=sum(u["duration"] for u in used) / denom
                if m == "duration"
                else "",
            )
        )
    comparison = []
    for scheme, g in sorted(groups.items()):
        cohort, metric, method = scheme.split("_")
        a, b, n = [sum(r[k] for r in g) for k in "abc"]
        comparison.append(
            dict(
                cohort=cohort,
                metric=metric,
                method=method,
                blocks=len(g),
                dates=n,
                power=a,
                era5=b,
                gap=(a - b) / n,
                **interval(paired[scheme]),
                min_drop=min((a - b - r["a"] + r["b"]) / (n - r["c"]) for r in g),
                max_drop=max((a - b - r["a"] + r["b"]) / (n - r["c"]) for r in g),
            )
        )
    for name, data in [
        ("estimates", results),
        ("components", details),
        ("sensitivity", comparison),
    ]:
        write(out / (name + ".csv"), data)


def generate(folder):
    out = folder / "inference"
    out.mkdir()
    frame, clusters = measure(folder, out)
    blocks, membership = group(folder, clusters)
    write(out / "blocks.csv", blocks)
    write(out / "membership.csv", membership)
    subprocess.run(
        [
            "cargo",
            "run",
            "--offline",
            "--locked",
            "--release",
            "--bin",
            "resample",
            "--",
            out,
        ],
        cwd=ROOT,
        check=True,
    )
    calculate(frame, clusters, blocks, out)
    shutil.copyfile(D / "NOTICE.md", out / "NOTICE.md")
    db = sqlite3.connect(out / "inference.sqlite")
    for name, strings, key in [
        ("frame", "zone stratum edition site lat lon", "zone,year"),
        ("daily", "zone site day early reference", "zone,day"),
        ("clusters", "stratum zone site", "zone,year"),
        ("blocks", "scheme block", "scheme,block"),
    ]:
        load(db, out / (name + ".csv"), name, set(strings.split()), key)
    for name, key in [
        ("membership", "cohort,site"),
        ("components", "stratum,metric"),
        ("estimates", "metric"),
        ("sensitivity", "cohort,metric,method"),
        ("draws", "scheme,replicate"),
    ]:
        it = rows(out / (name + ".csv"))
        first = next(it)

        def dtype(k):
            if k in "cohort metric site near wide stratum scheme method".split():
                return "text"
            if (
                k
                in "population draws sample_events sample_dates frame_dates blocks dates power era5 replicate".split()
            ):
                return "integer"
            return "real"

        cols = ",".join(k + " " + dtype(k) for k in first)
        db.execute(
            f"create table {name}({cols},primary key({key})) strict, without rowid"
        )
        db.executemany(
            f"insert into {name} values({','.join('?' for k in first)})",
            ([x or None for x in r.values()] for r in rows(out / (name + ".csv"))),
        )
    db.executescript("""create view scope as select stratum,count(*) zone_years,sum(days) calendar_days,sum(diff) revised,sum(edge) edges,sum(empty) skipped,sum(partial) fractional,sum(aligned) whole,sum(case when population>0 then aligned else 0 end) eligible,sum(case when population>0 then 1 else 0 end) units,sum(chosen) selected,sum(chosen*aligned) observed,sum(prior*aligned) previous,sum(duration*(population>0)) known_duration from frame group by stratum;
 create view switches as select d.zone,d.site,d.day,d.old_centi,d.new_centi,c.population,c.draws from daily d join clusters c using(zone,year) where d.wet=1;""")
    for name, order in [("scope", "stratum"), ("switches", "day,zone")]:
        export(out, name, db.execute(f"select * from {name} order by {order}"))
    db.commit()
    db.execute("vacuum")
    db.close()


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve())
