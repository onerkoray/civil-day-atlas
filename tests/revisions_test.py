"""Validate the full compressed panel against the edition-specific windows."""

import csv
import json
import sqlite3
import sys
from bisect import bisect_right
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from history_source import H, verify_history
from revisions import N, V, classify, delta, metrics, read


def main(folder):
    if not __debug__:
        raise RuntimeError("Run without -O")
    verify_history()
    db = sqlite3.connect(
        (folder / "revisions.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )

    def one(q):
        return db.execute(q).fetchone()

    assert one("pragma integrity_check") == ("ok",)
    assert not db.execute("pragma foreign_key_check").fetchall()
    for (table,) in db.execute("select name from sqlite_master where type='table'"):
        cur = db.execute(f"select * from {table} order by rowid")
        with (folder / (table + ".csv")).open(newline="") as f:
            rows = csv.reader(f)
            assert next(rows) == [c[0] for c in cur.description]
            for a, b in zip(cur, rows, strict=True):
                assert list(map(str, a)) == b
    assert metrics("skipped") == (0, 0, 0)
    assert delta("0:60|3600:7200", "0:3660") == (
        "membership",
        3660,
        3660,
        2,
        2,
        120,
        3540,
        3540,
    )
    assert classify(["0:86400", "-3600:82800", "0:86400"]) == (1, 0, 0)
    assert one("select count(*),sum(matched) from roster") == (352, 307)
    assert one("select sum(n_dates) from excluded") == (15354,)
    assert (
        one("""select sum(n_dates),sum(n_dates*ever_changed),sum(n_dates*ever_duration),
      sum(n_dates*net_changed),sum(n_dates*hidden_all),sum(n_dates*hidden_any) from panel""")
        == (5591080, 22841, 231, 22840, 100, 101)
    )
    assert one(
        "select count(*),sum(changed),sum(duration),sum(changed>0) from steps"
    ) == (32, 22843, 232, 12)
    assert one("select sum(n_dates),sum(n_dates*(kind='duration')) from events") == (
        22843,
        232,
    )
    assert one("select zone,start_date from panel where hidden_first<>hidden_last") == (
        "Asia/Tehran",
        "1977-10-20",
    )
    assert db.execute(
        "select zone,start_date,version,new_s from events where block in (select block from panel where ever_changed and not net_changed) order by version"
    ).fetchall() == [
        ("Asia/Tehran", "1979-05-27", "2022b", 82800),
        ("Asia/Tehran", "1979-05-27", "2026d", 86400),
    ]
    assert one(
        "select matched,eligible,changed,duration,outside_roster from pairwise where previous='2020a' and version='2026f'"
    ) == (308, 5609066, 40826, 230, 17986)
    stats = json.loads((folder / "summary.json").read_bytes())
    assert (
        stats["comparisons"] == 178914560
        and stats["ever_changed"] == 22841
        and stats["affected_zones"] == 27
    )
    for a, b, total, duration in db.execute(
        "select previous,version,changed,duration from steps union all select '2020a','2026f',22840,230"
    ):
        assert db.execute(
            "select sum(changed*balanced),sum(duration*balanced) from pair_zones where previous=? and version=?",
            (a, b),
        ).fetchone() in [(total, duration)] + (
            [(None, None)] if total == duration == 0 else []
        )
    roster = defaultdict(dict)
    for v, z, key in read(H / "roster.csv"):
        roster[z][v] = key
    runs = defaultdict(list)
    for key, a, b, w in read(folder / "windows.csv"):
        runs[key].append((int(a), int(b), w))
    assert {z for z in roster if len(roster[z]) == len(V)} == {
        z for (z,) in db.execute("select distinct zone from panel")
    }

    def d(s):
        return (date.fromisoformat(s) - date(1970, 1, 1)).days

    ends = defaultdict(int)
    steps = defaultdict(int)
    query = """select zone,start_date,until_date,n_dates,block,initial,latest,ever_changed,net_changed,ever_duration,'' from panel
    union all select zone,start_date,until_date,n_dates,null,null,null,null,null,null,guarded_in from excluded order by 1,2"""
    for z, left, right, k, block, initial, latest, *flags, guard in db.execute(query):
        l, r = d(left), d(right)
        assert l == ends[z] and r - l == k > 0
        ends[z] = r
        path = []
        for v in V:
            items = runs[roster[z][v]]
            a, b, w = items[bisect_right(items, (l, N + 1)) - 1]
            assert a <= l < r <= b
            path.append(w)
        if guard:
            assert guard.split("|") == [v for v, w in zip(V, path) if w == "NA"]
            continue
        assert "NA" not in path and path[0] == initial and path[-1] == latest
        assert tuple(flags) == classify(path)
        expected = []
        for a, b, x, y in zip(V, V[1:], path, path[1:]):
            if x != y:
                expected.append((block, a, b, x, y, *delta(x, y)))
                steps[b] += k
        assert (
            db.execute(
                "select * from changes where block=? order by version", (block,)
            ).fetchall()
            == expected
        )
    assert len(ends) == 307 and set(ends.values()) == {N}
    assert all(
        steps[v] == n for v, n in db.execute("select version,changed from steps")
    )
    print(
        "PASS 307 complete timelines, all release windows, ledger, balanced and pairwise results, masks, CSV and SQLite parity"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "release/history")
