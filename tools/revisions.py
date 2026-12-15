"""Compare canonical windows on a fixed, fully observed cohort."""

import csv
import json
import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from functools import cache

from history_source import PINS, H, check

V = list(PINS)
BASE = date(1970, 1, 1)
N = (date(2020, 1, 1) - BASE).days


@cache
def day(i):
    return (BASE + timedelta(days=i)).isoformat()


@cache
def parts(window):
    if window == "skipped":
        return ()
    return tuple(tuple(map(int, item.split(":"))) for item in window.split("|"))


@cache
def metrics(w):
    intervals = parts(w)
    seconds = sum(b - a for a, b in intervals)
    ticks = sum((b - 1) // 3600 - (a - 1) // 3600 for a, b in intervals)
    return seconds, ticks, int(seconds != 86400 and ticks == 24)


def delta(x, y):
    a, t, _ = metrics(x)
    b, u, _ = metrics(y)
    shared = sum(
        max(0, min(r, q) - max(l, p)) for l, r in parts(x) for p, q in parts(y)
    )
    return (
        "duration" if a != b else "membership",
        a,
        b,
        t,
        u,
        shared,
        a - shared,
        b - shared,
    )


def read(p):
    with p.open(encoding="ascii", newline="") as f:
        rows = csv.reader(f)
        next(rows)
        yield from rows


def spans(profiles, windows):
    cuts = sorted({i for p in set(profiles) for i in windows[p]})
    state = {}
    for l, r in zip(cuts, cuts[1:]):
        for p in set(profiles):
            if l in windows[p]:
                state[p] = windows[p][l]
        yield l, r, [state[p] for p in profiles]


def classify(path):
    return (
        int(len(set(path)) > 1),
        int(path[0] != path[-1]),
        int(len(set(metrics(w)[0] for w in path)) > 1),
    )


def generate(out):
    zones = defaultdict(dict)
    windows = defaultdict(dict)
    for v, z, p in read(H / "roster.csv"):
        check(v in PINS and v not in zones[z], "roster keys")
        zones[z][v] = p
    ends = defaultdict(int)
    for p, l, r, w in read(out / "windows.csv"):
        check(ends[p] == int(l) < int(r) <= N, "profile coverage")
        windows[p][int(l)] = w
        ends[p] = int(r)
    check(
        set(ends) == {p for row in zones.values() for p in row.values()}
        and set(ends.values()) == {N},
        "profile set",
    )
    for p in ends:
        windows[p][N] = None
    panel = []
    ledger = []
    roster = []
    blocked = []
    step = [[a, b, 0, 0, 0, 0, 0] for a, b in zip(V, V[1:])]
    active = [set() for _ in step]
    counts = [[v, 0, 0, 0, 0] for v in V]
    base_total = common = hidden_all = hidden_any = gone = added = 0
    for z, col in sorted(zones.items()):
        missing = [v for v in V if v not in col]
        roster.append((z, len(col), int(not missing), "|".join(missing)))
        if missing:
            continue
        common += 1
        for l, r, path in spans([col[v] for v in V], windows):
            k = r - l
            if "NA" in path:
                blocked.append(
                    (
                        z,
                        day(l),
                        day(r),
                        k,
                        "|".join(v for v, w in zip(V, path) if w == "NA"),
                    )
                )
                continue
            base_total += k
            id_ = len(panel) + 1
            ever, net, dur = classify(path)
            m = [metrics(w) for w in path]
            hidden = [f for _, _, f in m]
            hidden_all += min(hidden) * k
            hidden_any += max(hidden) * k
            gone += k * (hidden[0] and not hidden[-1])
            added += k * (hidden[-1] and not hidden[0])
            panel.append(
                (
                    id_,
                    z,
                    day(l),
                    day(r),
                    k,
                    path[0],
                    path[-1],
                    ever,
                    net,
                    dur,
                    min(hidden),
                    max(hidden),
                    hidden[0],
                    hidden[-1],
                )
            )
            for i, (seconds, ticks, h) in enumerate(m):
                counts[i][1] += k * (seconds != 86400)
                counts[i][2] += k * h
                counts[i][3] += k * (path[i] != path[0])
                counts[i][4] += k * (seconds != m[0][0])
                if not i or path[i] == path[i - 1]:
                    continue
                d = delta(path[i - 1], path[i])
                ledger.append((id_, V[i - 1], V[i], path[i - 1], path[i], *d))
                s = step[i - 1]
                active[i - 1].add(z)
                s[3] += k
                s[4] += k * (d[0] == "duration")
                s[5] += k * (d[0] == "membership")
                s[6] += k * (d[3] != d[4])
    for row, group in zip(step, active):
        row[2] = len(group)
    changes = [x for x in panel if x[7]]
    stats = dict(
        releases=len(V),
        zone_union=len(zones),
        matched=common,
        excluded=common * N - base_total,
        eligible=base_total,
        comparisons=base_total * len(step),
        nonzero_steps=sum(bool(x[3]) for x in step),
        adjacent_changed=sum(x[3] for x in step),
        adjacent_duration=sum(x[4] for x in step),
        affected_zones=len({x[1] for x in changes}),
        ever_changed=sum(x[4] for x in changes),
        ever_duration=sum(x[4] * x[9] for x in changes),
        net_changed=counts[-1][3],
        net_duration=counts[-1][4],
        returned=sum(x[4] for x in changes if not x[8]),
        hidden_all=hidden_all,
        hidden_any=hidden_any,
        hidden_lost=gone,
        hidden_gained=added,
    )
    check(
        stats["ever_changed"] == stats["net_changed"] + stats["returned"],
        "change balance",
    )
    db = sqlite3.connect(out / "revisions.sqlite")
    db.execute("PRAGMA foreign_keys=ON")

    def save(name, columns, rows, keys):
        db.execute(f"create table {name}({columns},{keys}) strict")
        header = [v.split()[0] for v in columns.split(",")]
        db.executemany(
            f"insert into {name} values ({','.join('?' for _ in header)})", rows
        )
        with (out / (name + ".csv")).open("w", newline="", encoding="ascii") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)

    save(
        "roster",
        "zone text,editions integer,matched integer,absent_in text",
        roster,
        "primary key(zone)",
    )
    save(
        "excluded",
        "zone text,start_date text,until_date text,n_dates integer,guarded_in text",
        blocked,
        "primary key(zone,start_date)",
    )
    save(
        "panel",
        "block integer,zone text,start_date text,until_date text,n_dates integer,initial text,latest text,ever_changed integer,net_changed integer,ever_duration integer,hidden_all integer,hidden_any integer,hidden_first integer,hidden_last integer",
        panel,
        "primary key(block),unique(zone,start_date)",
    )
    save(
        "editions",
        "version text,nonstandard integer,hidden integer,changed_from_first integer,duration_from_first integer",
        counts,
        "primary key(version)",
    )
    save(
        "steps",
        "previous text,version text,zones integer,changed integer,duration integer,membership_only integer,ticks_changed integer",
        step,
        "primary key(version)",
    )
    save(
        "changes",
        "block integer,previous text,version text,old_window text,new_window text,kind text,old_s integer,new_s integer,old_ticks integer,new_ticks integer,shared_s integer,removed_s integer,added_s integer",
        ledger,
        "primary key(block,version),foreign key(block) references panel(block),foreign key(version) references editions(version)",
    )
    from sensitivity import compare_pairs

    pairs, details = compare_pairs(out, V, N, read, metrics)
    save(
        "pair_zones",
        "previous text,version text,zone text,balanced integer,eligible integer,changed integer,duration integer",
        details,
        "primary key(previous,version,zone)",
    )
    save(
        "pairwise",
        "previous text,version text,matched integer,eligible integer,changed integer,duration integer,outside_roster integer",
        pairs,
        "primary key(previous,version)",
    )
    db.executescript("""CREATE VIEW events AS SELECT zone,start_date,until_date,n_dates,changes.* FROM changes JOIN panel USING(block);
    CREATE VIEW trajectories AS SELECT p.block,p.zone,p.start_date,p.until_date,p.n_dates,e.version,
    coalesce((select c.new_window from changes c where c.block=p.block and c.version<=e.version order by version desc limit 1),p.initial) AS window
    FROM panel p CROSS JOIN editions e;""")
    db.commit()
    db.close()
    (out / "summary.json").write_bytes((json.dumps(stats, indent=2) + "\n").encode())
    print(stats)
