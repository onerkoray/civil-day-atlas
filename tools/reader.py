"""Build a self-contained reader for every historical revision event."""

import json
import sqlite3
import sys
from pathlib import Path

from snapshot import ROOT


def render(folder, study="history"):
    web = ROOT / "web"
    h = folder / "history"
    db = sqlite3.connect(
        (h / "revisions.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    db.row_factory = sqlite3.Row

    def rows(table, order):
        return [dict(r) for r in db.execute(f"select * from {table} order by {order}")]

    payload = dict(
        steps=rows("steps", "version"), events=rows("events", "version,zone,start_date")
    )

    db.close()
    if study == "lab":
        db = sqlite3.connect(
            (folder / "lab/lab.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
        db.row_factory = sqlite3.Row
        payload = dict(
            events=payload["events"],
            summary=rows("summary", "cadence_s,signal,measure"),
        )
        db.close()

    def read(f):
        return (web / f).read_text(encoding="utf8")

    base = read("index.html")
    head = (
        base.split("<nav>")[0]
        .replace('href="#start"', 'href="Explore.html"')
        .replace(
            "1970–2025", "Revision history" if study == "history" else "Aggregation lab"
        )
    )
    shell = head + read(study + ".html")
    for token, value in {
        "__STYLE__": read("style.css") + "\n" + read(study + ".css"),
        "__SCRIPT__": read(study + ".js"),
        "__LEDGER__": json.dumps(payload, separators=(",", ":")).replace(
            "<", "\\u003c"
        ),
    }.items():
        if shell.count(token) != 1:
            raise ValueError(token)
        shell = shell.replace(token, value)
    notice = (
        (ROOT / "LICENSE").read_text(encoding="utf8")
        + "\n"
        + (ROOT / "input/LICENSE.iana").read_text(encoding="utf8")
    )
    (folder / ("Revisions.html" if study == "history" else "Lab.html")).write_bytes(
        (shell + "\n<!--" + notice + "-->\n").encode()
    )


if __name__ == "__main__":
    render(Path(sys.argv[1]))
    render(Path(sys.argv[1]), "lab")
