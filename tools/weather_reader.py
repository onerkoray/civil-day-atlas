"""Self-contained replay of every identifiable hourly observation contrast."""

import json
import sqlite3
import sys
from pathlib import Path

from boundary import indices
from snapshot import ROOT


def render(folder):
    db = sqlite3.connect(
        (folder / "weather/weather.sqlite").as_uri() + "?mode=ro", uri=True
    )
    points = {(s, h): t for s, h, t in db.execute("select * from readings")}
    cases = []
    for (
        s,
        d,
        v,
        old,
        start,
        a,
        b,
        num,
        den,
        missing,
    ) in db.execute("""select station,day,version,previous,base_hour,
        old_window,new_window,num,den,missing_n from contrasts join comparisons using(station,day,version,step_h)
        where step_h=1 and num is not null order by station,day,version"""):
        left, right = indices(a, 1), indices(b, 1)
        values = [
            [k, int(k in left) + 2 * int(k in right), points.get((s, start + k))]
            for k in sorted(left | right)
        ]
        cases.append([s, d, old, v, num, den, missing, values])
    db.row_factory = sqlite3.Row
    stations = [
        dict(r)
        for r in db.execute("select * from station_results order by step_h,station")
    ]
    db.close()
    web = ROOT / "web"

    def read(name):
        return (web / name).read_text(encoding="utf8")

    html = read("index.html").split("<nav>")[0].replace(
        "1970–2025", "Weather observations"
    ).replace('href="#start"', 'href="Explore.html"') + read("weather.html")
    html = (
        html.replace("__STYLE__", read("style.css") + "\n" + read("weather.css"))
        .replace("__SCRIPT__", read("weather.js"))
        .replace(
            "__CASES__",
            json.dumps([cases, stations], separators=(",", ":")).replace(
                "<", "\\u003c"
            ),
        )
    )
    notice = (
        (ROOT / "LICENSE").read_text()
        + "\n"
        + (ROOT / "input/LICENSE.iana").read_text()
    )
    (folder / "Weather.html").write_bytes((html + "\n<!--" + notice + "-->\n").encode())


if __name__ == "__main__":
    render(Path(sys.argv[1]).resolve())
