"""Long revision history, vintage horizon comparison and independent documentary checks."""

from collections import defaultdict
from datetime import date
from pathlib import Path
import csv, shutil, sqlite3, subprocess, sys, tempfile
from depth_source import D, verify
from revisions import day, BASE, delta


def read(file):
    with file.open(encoding="utf8", newline="") as stream:
        records = csv.reader(stream)
        next(records)
        yield from records


from weather import export, load
from snapshot import ROOT, check


def jan(y):
    return (date(y, 1, 1) - BASE).days


def rust(binary, *paths):
    subprocess.run(
        [
            "cargo",
            "run",
            "--release",
            "--offline",
            "--locked",
            "--bin",
            binary,
            "--",
            *paths,
        ],
        cwd=ROOT,
        check=True,
    )


def generate(folder):
    pins = verify()
    vs = list(pins)
    current = vs[-1]
    last = {int(v[:4]): v for v in vs}
    out = folder / "depth"
    out.mkdir()
    shutil.copyfile(D / "NOTICE.md", out / "NOTICE.md")
    rust("revisions", D, out / "windows.csv")
    zones = defaultdict(dict)
    for v, z, p in read(D / "roster.csv"):
        zones[z][v] = int(p)
    windows = defaultdict(list)
    for p, l, h, s in read(out / "windows.csv"):
        windows[int(p)].append((int(l), int(h), s))

    def slices(profiles, a, b):
        cuts = {a, b}
        state = {}
        for p in set(profiles):
            for l, h, s in windows[p]:
                if h <= a:
                    continue
                if l >= b:
                    break
                cuts.add(max(l, a))
        edges = sorted(cuts)
        for p in set(profiles):
            state[p] = {max(l, a): s for l, h, s in windows[p] if l < b and h > a}
        active = {}
        for l, h in zip(edges, edges[1:]):
            for p, byday in state.items():
                if l in byday:
                    active[p] = byday[l]
            yield l, h, [active[p] for p in profiles]

    db = sqlite3.connect(out / "depth.sqlite")
    db.executescript("""
 CREATE TABLE cohort(zone TEXT PRIMARY KEY,editions INT,status TEXT) STRICT;
 CREATE TABLE steps(previous TEXT,edition TEXT PRIMARY KEY,changed INT,membership INT,affected_zones INT) STRICT;
 CREATE TABLE ledger(zone TEXT,previous TEXT,edition TEXT,start_date TEXT,until_date TEXT,days INT,old_window TEXT,new_window TEXT,kind TEXT,PRIMARY KEY(zone,edition,start_date)) STRICT;
 CREATE TABLE paths(zone TEXT PRIMARY KEY,ever INT,endpoint INT,returned INT,changes INT) STRICT;
 CREATE TABLE horizons(year INT,zone TEXT,early TEXT,late TEXT,days INT,early_diff INT,late_diff INT,both_diff INT,PRIMARY KEY(year,zone)) STRICT;
 CREATE TABLE horizon_scope(year INT PRIMARY KEY,early TEXT,late TEXT,union_n INT,common_n INT,eligible_n INT) STRICT;
 CREATE TABLE segments(year INT,zone TEXT,start_date TEXT,until_date TEXT,days INT,early_window TEXT,late_window TEXT,reference_window TEXT,PRIMARY KEY(zone,start_date)) STRICT;
 CREATE TABLE evidence(zone TEXT,start_date TEXT,end_date TEXT,publisher TEXT,locator TEXT,url TEXT,expected_min INT,observed_min INT,agrees INT,PRIMARY KEY(zone,start_date)) STRICT;
 """)
    counts = {v: [0, 0, set()] for v in vs[1:]}
    for z, ed in sorted(zones.items()):
        status = (
            "incomplete"
            if len(ed) != len(vs)
            else (
                "masked"
                if any(
                    l < jan(2000) and s == "NA"
                    for p in set(ed.values())
                    for l, h, s in windows[p]
                )
                else "eligible"
            )
        )
        db.execute("insert into cohort values(?,?,?)", (z, len(ed), status))
        if status != "eligible":
            continue
        profiles = [ed[v] for v in vs]
        edges = [i for i in range(1, len(vs)) if profiles[i] != profiles[i - 1]]
        ever = end = total = 0
        changes = []
        if edges:
            for l, h, path in slices(profiles, 0, jan(2000)):
                n = h - l
                end += n * (path[0] != path[-1])
                touched = False
                for i in edges:
                    a, b = path[i - 1 : i + 1]
                    if a == b:
                        continue
                    touched = True
                    kind = delta(a, b)[0]
                    stat = counts[vs[i]]
                    stat[0] += n
                    stat[1] += n * (kind == "membership")
                    stat[2].add(z)
                    changes.append((z, vs[i - 1], vs[i], day(l), day(h), n, a, b, kind))
                    total += n
                if touched:
                    ever += n
        db.executemany("insert into ledger values(?,?,?,?,?,?,?,?,?)", changes)
        db.execute(
            "insert into paths values(?,?,?,?,?)", (z, ever, end, ever - end, total)
        )
    for a, v in zip(vs, vs[1:]):
        c, m, s = counts[v]
        db.execute("insert into steps values(?,?,?,?,?)", (a, v, c, m, len(s)))
    for y in range(2002, 2020):
        a, b = last[y - 2], last[y + 2]
        common = union = eligible = 0
        for z, ed in sorted(zones.items()):
            if not any(v in ed for v in (a, b, current)):
                continue
            union += 1
            if not all(v in ed for v in (a, b, current)):
                continue
            common += 1
            spans = list(slices([ed[a], ed[b], ed[current]], jan(y), jan(y + 1)))
            if any("NA" in w for _, _, w in spans):
                continue
            eligible += 1
            early = late = both = 0
            for l, h, (x, u, q) in spans:
                n = h - l
                early += n * (x != q)
                late += n * (u != q)
                both += n * (x != q and u != q)
                if x != q or u != q:
                    db.execute(
                        "insert into segments values(?,?,?,?,?,?,?,?)",
                        (y, z, day(l), day(h), n, x, u, q),
                    )
            db.execute(
                "insert into horizons values(?,?,?,?,?,?,?,?)",
                (y, z, a, b, jan(y + 1) - jan(y), early, late, both),
            )
        db.execute(
            "insert into horizon_scope values(?,?,?,?,?,?)",
            (y, a, b, union, common, eligible),
        )
    periods = defaultdict(list)
    for p, l, h, o in read(D / "periods.csv"):
        periods[int(p)].append((int(l), int(h), int(o)))

    def noon(z, d):
        t = (date.fromisoformat(d) - BASE).days * 86400 + 43200
        return next(o for l, h, o in periods[zones[z][current]] if l <= t < h)

    for z, a, b, x, source, loc, url in read(D / "evidence.csv"):
        diff = noon(z, b) - noon(z, a)
        check(diff % 60 == 0, "minute evidence")
        db.execute(
            "insert into evidence values(?,?,?,?,?,?,?,?,?)",
            (z, a, b, source, loc, url, int(x), diff // 60, int(x) * 60 == diff),
        )
    db.executescript("""
 CREATE VIEW yearly AS SELECT year,early,late,count(*) identifiers,sum(days) tested,sum(early_diff) early_diff,sum(late_diff) late_diff,sum(early_diff-both_diff) resolved,sum(late_diff-both_diff) introduced,sum(both_diff) persistent FROM horizons GROUP BY year,early,late;
 CREATE VIEW prefixes AS SELECT substr(zone,1,instr(zone,'/')-1) prefix,count(*) identifier_years,sum(days) tested,sum(early_diff) early_diff,sum(late_diff) late_diff FROM horizons GROUP BY prefix;
 """)
    load(
        db, D / "stations.csv", "stations", {"station", "name", "zone"}, "station,year"
    )
    with tempfile.TemporaryDirectory() as td:
        wd = Path(td)
        with (wd / "targets.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(
                "station,day,base_hour,block,previous,version,old_window,new_window".split(
                    ","
                )
            )
            for station, _, z, year in read(D / "stations.csv"):
                y = int(year)
                check(
                    db.execute(
                        "select count(*) from horizons where year=? and zone=?", (y, z)
                    ).fetchone()
                    == (1,),
                    f"no cohort {z} {year}",
                )
                for l, h, (x, q) in slices(
                    [zones[z][last[y - 2]], zones[z][current]],
                    jan(y) + 1,
                    jan(y + 1) - 1,
                ):
                    if x == q or "skipped" in (x, q):
                        continue
                    for d in range(l, h):
                        w.writerow(
                            (station, day(d), 24 * d, 0, last[y - 2], current, x, q)
                        )
        rust("weather", D / "hourly.csv", wd)
        load(
            db,
            wd / "targets.csv",
            "targets",
            set("station day previous version old_window new_window".split()),
            "station,day",
        )
        load(
            db,
            wd / "pairs.csv",
            "pairs",
            set("station day version".split()),
            "station,day,step_h",
        )
    db.executescript("""
 CREATE VIEW contrasts AS SELECT s.zone,s.year,t.station,t.day,t.previous,t.version,t.old_window,t.new_window,p.step_h,p.old_n,p.new_n,p.shared_n,p.missing_n,p.delta_num,p.delta_den,1.0*p.delta_num/p.delta_den delta_c FROM targets t JOIN pairs p USING(station,day,version) JOIN stations s ON s.station=t.station AND s.year=cast(substr(t.day,1,4) AS INTEGER);
 CREATE VIEW weather AS WITH steps(step_h) AS (VALUES(1),(3),(6))
 SELECT s.zone,s.name,s.station,s.year,k.step_h,h.early_diff,
 count(c.day) targeted,count(c.delta_num) complete,count(*) filter(where c.delta_num<>0) changed,
 avg(abs(c.delta_c)) mean_abs_c
 FROM stations s JOIN horizons h USING(zone,year) CROSS JOIN steps k LEFT JOIN contrasts c ON c.station=s.station AND c.year=s.year AND c.step_h=k.step_h
 GROUP BY s.station,s.year,k.step_h;
 """)
    for name, order in [
        ("steps", "edition"),
        ("ledger", "edition,zone,start_date"),
        ("cohort", "zone"),
        ("paths", "zone"),
        ("horizon_scope", "year"),
        ("yearly", "year"),
        ("horizons", "year,zone"),
        ("segments", "year,zone,start_date"),
        ("prefixes", "prefix"),
        ("evidence", "zone,start_date"),
        ("contrasts", "station,day,step_h"),
        ("weather", "station,year,step_h"),
    ]:
        export(out, name, db.execute(f"select * from {name} order by {order}"))
    db.commit()
    db.execute("vacuum")
    db.close()


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve())
