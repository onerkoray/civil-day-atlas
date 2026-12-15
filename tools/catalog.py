"""Build compact SQLite, metrics and a browser-readable local edition with Python stdlib."""

import csv
import json
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

import phase
from snapshot import ROOT, verify

DDL = """
PRAGMA application_id=1128546625;
PRAGMA user_version=1;
PRAGMA foreign_keys=ON;
CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL) STRICT, WITHOUT ROWID;
CREATE TABLE zones(zone TEXT PRIMARY KEY) STRICT, WITHOUT ROWID;
CREATE TABLE dates(date TEXT PRIMARY KEY) STRICT, WITHOUT ROWID;
CREATE TABLE runs(zone TEXT REFERENCES zones,from_date TEXT,until_date TEXT NOT NULL,offset_s INTEGER NOT NULL,PRIMARY KEY(zone,from_date),CHECK(until_date>from_date)) STRICT, WITHOUT ROWID;
CREATE TABLE excluded(zone TEXT REFERENCES zones,from_date TEXT,until_date TEXT NOT NULL,PRIMARY KEY(zone,from_date),CHECK(until_date>from_date)) STRICT, WITHOUT ROWID;
CREATE TABLE exceptions(zone TEXT REFERENCES zones,date TEXT REFERENCES dates,seconds INTEGER NOT NULL,missing_s INTEGER NOT NULL,repeated_s INTEGER NOT NULL,components INTEGER NOT NULL,hourly_ticks INTEGER NOT NULL,quarter_ticks INTEGER NOT NULL,PRIMARY KEY(zone,date),CHECK(seconds=86400-missing_s+repeated_s),CHECK(seconds>=0 AND missing_s BETWEEN 0 AND 86400 AND repeated_s>=0)) STRICT, WITHOUT ROWID;
CREATE TABLE pieces(zone TEXT,date TEXT,piece INTEGER,start_utc_s INTEGER NOT NULL,end_utc_s INTEGER NOT NULL,offset_s INTEGER NOT NULL,PRIMARY KEY(zone,date,piece),FOREIGN KEY(zone,date) REFERENCES exceptions(zone,date),CHECK(end_utc_s>start_utc_s)) STRICT, WITHOUT ROWID;
CREATE VIEW daily AS
 SELECT r.zone,d.date,'ordinary' AS status,86400 AS seconds,0 AS missing_s,0 AS repeated_s,1 AS components,24 AS hourly_ticks,96 AS quarter_ticks FROM runs r JOIN dates d ON d.date>=r.from_date AND d.date<r.until_date
 UNION ALL
 SELECT zone,date,CASE WHEN seconds=0 THEN 'skipped' WHEN components>1 THEN 'split' WHEN seconds<86400 THEN 'short' WHEN seconds>86400 THEN 'long' ELSE 'other' END,seconds,missing_s,repeated_s,components,hourly_ticks,quarter_ticks FROM exceptions
 UNION ALL
 SELECT r.zone,d.date,'excluded',NULL,NULL,NULL,NULL,NULL,NULL FROM excluded r JOIN dates d ON d.date>=r.from_date AND d.date<r.until_date;
CREATE VIEW audit AS SELECT *, hourly_ticks*3600-seconds AS hourly_error_s, quarter_ticks*900-seconds AS quarter_error_s,
 CASE WHEN seconds>0 THEN 100.0*(seconds-86400)/86400 END AS fixed_rate_error_pct FROM daily;
"""


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def table_csv(folder, name, cur):
    with (folder / (name + ".csv")).open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow([x[0] for x in cur.description])
        w.writerows(cur)


def catalog(folder):
    source = verify()
    dbfile = folder / "atlas.sqlite"
    if dbfile.exists():
        raise FileExistsError(dbfile)
    zones = (ROOT / "input/zones.txt").read_text().splitlines()
    db = sqlite3.connect(dbfile)
    db.executescript(DDL)
    db.executemany(
        "INSERT INTO metadata VALUES(?,?)",
        dict(
            tzdb=source["version"],
            source_url=source["url"],
            archive_sha256=source["sha256"],
            release="1.2.0",
            time_axis="POSIX seconds, no leap seconds",
            date_window="[1970-01-01, 2026-01-01)",
        ).items(),
    )
    db.executemany("INSERT INTO zones VALUES(?)", [(z,) for z in zones])
    dates = [(date(1970, 1, 1) + timedelta(days=i)).isoformat() for i in range(20454)]
    db.executemany("INSERT INTO dates VALUES(?)", [(d,) for d in dates])
    payload = {z: [[], [], []] for z in zones}
    for name in ("runs", "excluded", "exceptions", "pieces"):
        with (folder / "tables" / (name + ".csv")).open(
            encoding="utf8", newline=""
        ) as f:
            rd = csv.reader(f)
            keys = next(rd)
            require(
                keys == [c[1] for c in db.execute("pragma table_info(" + name + ")")],
                "column mismatch",
            )
            db.executemany(
                "INSERT INTO " + name + " VALUES(" + ",".join("?" for _ in keys) + ")",
                rd,
            )
    db.commit()
    require(
        db.execute("pragma integrity_check").fetchone() == ("ok",), "database integrity"
    )
    # Validate the union by tiles instead of assuming the absence of a record means normal.
    coverage = """WITH tiles AS (
    SELECT zone,from_date a,until_date b FROM runs UNION ALL SELECT zone,from_date,until_date FROM excluded
    UNION ALL SELECT zone,date,date(date,'+1 day') FROM exceptions),
    t AS (SELECT *,lag(b,1,'1970-01-01') OVER (PARTITION BY zone ORDER BY a) prev FROM tiles)
    SELECT zone FROM t GROUP BY zone HAVING min(prev=a)=1 AND max(b)='2026-01-01'"""
    require(len(db.execute(coverage).fetchall()) == len(zones), "gap or duplicate")
    sql = """SELECT count(*) AS zone_dates,count(seconds) AS eligible,sum(status='excluded') AS excluded,
        sum(seconds<>86400) AS anomalous,sum(seconds=0) AS skipped,sum(components>1) AS split,
        sum(hourly_error_s<>0) AS hourly_mismatch,sum(quarter_error_s<>0) AS quarter_mismatch,
        sum(hourly_ticks=24 AND seconds<>86400) AS hidden_hourly FROM audit"""
    r = db.execute(sql)
    summary = dict(zip([x[0] for x in r.description], r.fetchone()))
    require(
        list(summary.values())
        == [6381648, 6366018, 15630, 15148, 5, 126, 260, 126, 101],
        summary,
    )
    table_csv(
        folder,
        "by_zone",
        db.execute("""SELECT zone,count(seconds) AS eligible,count(*)-count(seconds) AS excluded,
        coalesce(sum(seconds<>86400),0) AS exceptional,sum(status='skipped') AS skipped,sum(status='split') AS split,
        sum(hourly_error_s<>0) AS hourly_mismatch,sum(quarter_error_s<>0) AS quarter_mismatch FROM audit GROUP BY zone ORDER BY zone"""),
    )
    table_csv(
        folder,
        "durations",
        db.execute(
            "SELECT seconds,count(*) AS zone_dates,count(distinct zone) AS zones FROM exceptions GROUP BY seconds ORDER BY seconds"
        ),
    )
    for z, a, b, o in db.execute("SELECT * FROM runs ORDER BY zone,from_date"):
        payload[z][0].append([a, b, o])
    for z, a, b in db.execute("SELECT * FROM excluded ORDER BY zone,from_date"):
        payload[z][1].append([a, b])
    pp = {}
    for z, d, k, a, b, o in db.execute("SELECT * FROM pieces ORDER BY zone,date,piece"):
        pp.setdefault((z, d), []).append([a, b, o])
    for z, d, *vals in db.execute("SELECT * FROM exceptions ORDER BY zone,date"):
        payload[z][2].append([d, *vals, pp.get((z, d), [])])
    summary.update(phase.build(db))
    table_csv(
        folder,
        "phase_counts",
        db.execute("SELECT * FROM phase_counts ORDER BY zone,date,period_s,ticks"),
    )
    db.close()
    summary.update(zones=len(zones), release="1.2.0", tzdb=source["version"])
    (folder / "results.json").write_bytes(
        (json.dumps(summary, indent=2) + "\n").encode()
    )
    web = ROOT / "web"
    shell = (web / "index.html").read_text(encoding="utf8")
    for token, content in {
        "__STYLE__": (web / "style.css").read_text(encoding="utf8"),
        "__APP__": (web / "app.js").read_text(encoding="utf8"),
        "__DATA__": json.dumps([summary, payload], separators=(",", ":")).replace(
            "<", "\\u003c"
        ),
    }.items():
        require(shell.count(token) == 1, token)
        shell = shell.replace(token, content)
    notice = (
        (ROOT / "LICENSE").read_text(encoding="utf8")
        + "\n"
        + (ROOT / "input/LICENSE.iana").read_text(encoding="utf8")
    )
    require("--" not in notice, "unsafe comment")
    (folder / "Explore.html").write_bytes(
        (shell + "\n<!--" + notice + "-->\n").encode()
    )
    print(summary)


if __name__ == "__main__":
    catalog(Path(sys.argv[1]))
