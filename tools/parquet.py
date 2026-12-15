"""Optional dense release. Run before distribution. No external database extensions."""

import os
import sys
from pathlib import Path

import duckdb


def export(folder):
    os.chdir(folder)
    if Path("daily.parquet").exists():
        raise FileExistsError("daily.parquet")
    db = duckdb.connect(
        config={"threads": 1, "memory_limit": "600MB", "enable_external_access": True}
    )
    db.execute("SET autoinstall_known_extensions=false")
    db.execute("SET autoload_known_extensions=false")
    db.execute("""CREATE VIEW normal AS
        SELECT zone,unnest(generate_series(from_date,until_date-1,interval '1 day'))::DATE as date,
        'ordinary' status,86400 AS seconds,0 missing_s,0 repeated_s,1 components,24 hourly_ticks,96 quarter_ticks
        FROM read_csv('tables/runs.csv');
        CREATE VIEW exceptional AS SELECT zone,date, CASE WHEN seconds=0 THEN 'skipped' WHEN components>1 THEN 'split'
        WHEN seconds<86400 THEN 'short' WHEN seconds>86400 THEN 'long' ELSE 'other' END AS status,
        seconds,missing_s,repeated_s,components,hourly_ticks,quarter_ticks FROM read_csv('tables/exceptions.csv');
        CREATE VIEW invalid AS SELECT zone,unnest(generate_series(from_date,until_date-1,interval '1 day'))::DATE as date,
        'excluded',NULL,NULL,NULL,NULL,NULL,NULL FROM read_csv('tables/excluded.csv');
        CREATE VIEW panel AS SELECT * FROM normal UNION ALL SELECT * FROM exceptional UNION ALL SELECT * FROM invalid;""")
    db.execute("""COPY (SELECT zone,date,status,seconds::INT AS seconds,missing_s::INT AS missing_s,repeated_s::INT AS repeated_s,
        components::INT AS components,hourly_ticks::INT AS hourly_ticks,quarter_ticks::INT AS quarter_ticks
        FROM panel ORDER BY zone,date) TO 'daily.parquet' (FORMAT parquet,COMPRESSION zstd,ROW_GROUP_SIZE 131072)""")
    result = db.execute("""SELECT count(*),count(seconds),count(distinct zone),sum(seconds<>86400),sum(components>1),
        sum(hourly_ticks*3600<>seconds),sum(quarter_ticks*900<>seconds) FROM 'daily.parquet'""").fetchone()
    if result != (6381648, 6366018, 312, 15148, 126, 260, 126):
        raise ValueError(result)
    print("PASS dense panel", result)


if __name__ == "__main__":
    export(Path(sys.argv[1]))
