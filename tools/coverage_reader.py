"""Render the offline coverage and precision notebook from the published evidence."""

import json, sqlite3, sys
from pathlib import Path
from snapshot import ROOT


def render(folder):
    db = sqlite3.connect(
        (folder / "coverage/coverage.sqlite").as_uri() + "?mode=ro", uri=True
    )
    db.row_factory = sqlite3.Row

    def dataset(sql):
        return [dict(r) for r in db.execute(sql)]

    data = {
        t: dataset(f"select * from {t} order by 1,2")
        for t in (
            "totals",
            "regions",
            "crosscheck",
            "threshold_summary",
            "sensitivity",
            "precision",
        )
    }
    data["stations"] = dataset(
        "select t.*,s.name from station_table t join sites s using(site) order by t.n desc,t.site"
    )
    data["modes"] = dataset(
        """select mode,sum(equal_contrast) agree,sum(joint) n,sum(switches) flips,sum(equal_hours) hours from precision group by mode"""
    )
    data["cases"] = dataset(
        """select mode,old_min_tenths,new_min_tenths,prior_old,prior_new from threshold where site='C2202570' and day='1979-09-17' order by mode"""
    )
    db.close()

    def read(name):
        return (ROOT / "web" / name).read_text(encoding="utf8")

    base = (
        read("index.html")
        .split("<nav>")[0]
        .replace('href="#start"', 'href="Explore.html"')
        .replace("1970–2025", "Coverage and robustness")
    )
    doc = (
        (base + read("coverage.html"))
        .replace("__STYLE__", read("style.css") + "\n" + read("coverage.css"))
        .replace("__APP__", read("widgets.js") + read("coverage.js"))
        .replace(
            "__EVIDENCE__",
            json.dumps(data, separators=(",", ":")).replace("<", "\\u003c"),
        )
    )
    notice = (
        (ROOT / "LICENSE").read_text(encoding="utf8")
        + "\n"
        + (ROOT / "input/LICENSE.iana").read_text(encoding="utf8")
    )
    (folder / "Coverage.html").write_bytes((doc + "\n<!--" + notice + "-->\n").encode())


if __name__ == "__main__":
    render(Path(sys.argv[1]).resolve())
