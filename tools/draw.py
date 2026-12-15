"""Study 08 frame, chosen without reading weather outcomes."""

import csv, hashlib, collections
from pathlib import Path
from datetime import date, timedelta

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "inference"
SEED = "f80f40a211861ac2a4a73041d4bd8714"
DAY = timedelta(days=1)


def rows(p):
    with p.open(encoding="utf8", newline="") as f:
        yield from csv.DictReader(f)


def key(*args):
    return hashlib.sha256("|".join(map(str, args)).encode()).hexdigest()


def write(p, data):
    with p.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def hours(w):
    return [int(s) // 3600 for ab in w.split("|") for s in ab.split(":")]


def make(out):
    anchors = {}
    for r in rows(D / "catalogue.csv"):
        z = r["timezone"]
        if z not in anchors or key("anchor", z, r["id"]) < key(
            "anchor", z, anchors[z]["id"]
        ):
            anchors[z] = r
    units = {}
    strata = collections.defaultdict(list)
    sampled7 = {(r["zone"], int(r["year"])) for r in rows(ROOT / "physical/sites.csv")}
    for r in rows(out / "depth/horizons.csv"):
        z, y = r["zone"], int(r["year"])
        a = anchors.get(z, {})
        s = z.split("/")[0] + ("-early" if y < 2010 else "-late")
        units[z, y] = dict(
            zone=z,
            year=y,
            stratum=s,
            edition=r["early"],
            days=int(r["days"]),
            diff=int(r["early_diff"]),
            edge=0,
            empty=0,
            partial=0,
            aligned=0,
            duration=0,
            site=a.get("id", ""),
            lat=a.get("latitude", ""),
            lon=a.get("longitude", ""),
            prior=int((z, y) in sampled7),
            population=0,
            draws=0,
            position=0,
            chosen=0,
        )
    dates = collections.defaultdict(list)
    for r in rows(out / "depth/segments.csv"):
        a, b = r["early_window"], r["reference_window"]
        if a == b:
            continue
        z, y = r["zone"], int(r["year"])
        u = units[z, y]
        for i in range(int(r["days"])):
            d = date.fromisoformat(r["start_date"]) + DAY * i
            if (d.month, d.day) in [(1, 1), (12, 31)]:
                u["edge"] += 1
            elif "skipped" in (a, b):
                u["empty"] += 1
            elif any(
                int(v) % 3600 for w in (a, b) for v in w.replace("|", ":").split(":")
            ):
                u["partial"] += 1
            else:
                u["aligned"] += 1

                def duration(w):
                    return sum(j - i for i, j in zip(hours(w)[::2], hours(w)[1::2]))

                u["duration"] += int(duration(a) != duration(b))
                dates[z, y].append((d, a, b))
    for k, u in units.items():
        if u["diff"] != sum(u[f] for f in ["edge", "empty", "partial", "aligned"]):
            raise ValueError(k)
        if u["site"] and u["aligned"]:
            strata[u["stratum"]].append(k)
    jobs = []
    for s, g in sorted(strata.items()):
        N = len(g)
        n = min(N, max(4, (N + 4) // 5))
        for j, k in enumerate(sorted(g, key=lambda k: key(SEED, *k)), 1):
            u = units[k]
            u.update(population=N, draws=n, position=j, chosen=int(j <= n))
            if j > n:
                continue
            lo = min(dates[k])[0] - DAY
            hi = max(dates[k])[0] + DAY
            url = f"https://archive-api.open-meteo.com/v1/archive?latitude={u['lat']}&longitude={u['lon']}&start_date={lo}&end_date={hi}&hourly=precipitation&models=era5&timezone=GMT&elevation=nan&cell_selection=nearest"
            jobs.append(
                dict(
                    file=f"{u['site']}-{k[1]}.json",
                    zone=k[0],
                    year=k[1],
                    site=u["site"],
                    stratum=s,
                    first=lo.isoformat(),
                    last=hi.isoformat(),
                    url=url,
                )
            )
    return list(units.values()), dates, jobs


if __name__ == "__main__":
    import sys

    p = Path(sys.argv[1])
    p.mkdir()
    frame, _, jobs = make(ROOT / "release")
    write(p / "frame.csv", frame)
    write(p / "draw.csv", jobs)
