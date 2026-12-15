"""Render the sampling dashboard from the same SQLite tables as the study."""

from pathlib import Path
import sqlite3, json, sys
from snapshot import ROOT


def render(out):
    db = sqlite3.connect(
        (out / "inference/inference.sqlite").as_uri() + "?mode=ro", uri=True
    )
    db.row_factory = sqlite3.Row

    def read(f):
        return (ROOT / "web" / f).read_text(encoding="utf8")

    def fetch(sql):
        return [dict(r) for r in db.execute(sql)]

    payload = {
        k: fetch(f"select * from {k} order by {order}")
        for k, order in [
            ("estimates", "metric"),
            ("scope", "stratum"),
            ("components", "stratum,metric"),
            ("sensitivity", "cohort,metric,method"),
            ("validation", "repetitions"),
            ("lag_pairs", "lag"),
            ("switches", "day,zone"),
        ]
    }
    payload["bins"] = fetch(
        """select cast(estimate*2000 as integer) bin, count(*) n,sum(covered) hit from calibration group by bin order by bin"""
    )
    db.close()
    head = (
        read("index.html")
        .split("<nav>")[0]
        .replace('href="#start"', 'href="Explore.html"')
        .replace("1970–2025", "Sampling and inference")
    )
    common = read("coverage.html")
    panel = common[
        common.index('<section id="inspect"') : common.index('<div class="notes">')
    ]
    shell = (
        head
        + read("inference.html").replace("__PANEL__", panel)
        + common[common.index("<footer") :]
    )
    app = (read("widgets.js") + read("inference.js")).replace(
        "__EVIDENCE__",
        json.dumps(payload, separators=(",", ":")).replace("<", "\\u003c"),
    )
    notice = (
        (ROOT / "LICENSE").read_text(encoding="utf8")
        + "\n"
        + (ROOT / "input/LICENSE.iana").read_text(encoding="utf8")
    )
    html = shell.replace(
        "__STYLE__", read("style.css") + read("coverage.css") + read("inference.css")
    ).replace("__APP__", app)
    (out / "Inference.html").write_bytes((html + "\n<!--" + notice + "-->\n").encode())


if __name__ == "__main__":
    render(Path(sys.argv[1]).resolve())
