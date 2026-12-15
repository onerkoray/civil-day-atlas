"""Render the archive dashboard from the same SQLite tables as the study."""

from pathlib import Path
import sqlite3, json, sys
from snapshot import ROOT


def render(out):
    db = sqlite3.connect((out / "depth/depth.sqlite").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row

    def read(f):
        return (ROOT / "web" / f).read_text(encoding="utf8")

    def fetch(sql):
        return [dict(r) for r in db.execute(sql)]

    payload = {
        name: fetch(f"select * from {name} order by 1,2")
        for name in ("timing", "diagnostics", "prefixes", "yearly", "evidence")
    }
    payload["phase"] = fetch(
        "select zone,step_h,origin_h,count(*) n,sum(grid_changed) grids,sum(num<>0) changed,avg(abs(num*1.0/den)) mae_c from rotations join (select distinct zone,station from stations) using(station) group by zone,step_h,origin_h order by zone,step_h,origin_h"
    )
    payload["risk"] = fetch(
        "select zone,count(*) n from probe_flags group by zone order by zone"
    )
    payload["paths"] = fetch("select * from paths where ever>0 order by ever desc,zone")
    db.close()
    head = (
        read("index.html")
        .split("<nav>")[0]
        .replace('href="#start"', 'href="Explore.html"')
        .replace("1970–2025", "Historical archive")
    )
    common = read("coverage.html")
    panel = common[
        common.index('<section id="inspect"') : common.index('<div class="notes">')
    ]
    shell = (
        head
        + read("archive.html").replace("__PANEL__", panel)
        + common[common.index("<footer") :]
    )
    app = (read("widgets.js") + read("archive.js")).replace(
        "__EVIDENCE__",
        json.dumps(payload, separators=(",", ":")).replace("<", "\\u003c"),
    )
    notice = (
        (ROOT / "LICENSE").read_text(encoding="utf8")
        + "\n"
        + (ROOT / "input/LICENSE.iana").read_text(encoding="utf8")
    )
    html = shell.replace(
        "__STYLE__", read("style.css") + read("coverage.css") + read("archive.css")
    ).replace("__APP__", app)
    (out / "Archive.html").write_bytes((html + "\n<!--" + notice + "-->\n").encode())


if __name__ == "__main__":
    render(Path(sys.argv[1]).resolve())
