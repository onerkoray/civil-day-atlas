"""Finish the release with the holdout study and a shared offline interface."""

import sys, subprocess, json, re, sqlite3
from pathlib import Path
from datetime import date
from draw import ROOT, rows
from snapshot import check

WEB = ROOT / "web"
studies = [
    (
        "Explore",
        "Day explorer",
        "Inspect the length of a local day and find skipped or repeated hours.",
        "STUDY",
        "DATA",
        "atlas.sqlite",
        "claims",
        "exceptions",
        "tables/exceptions.csv",
        "time calendar clock timezone",
    ),
    (
        "Revisions",
        "Rule revisions",
        "Follow changes to past dates across 33 editions of the IANA database.",
        "REVISIONS",
        "HISTORY-DATA",
        "history/revisions.sqlite",
        "revisions",
        "revisions",
        "history/steps.csv",
        "tzdb release history",
    ),
    (
        "Lab",
        "Sampling lab",
        "Change the observation interval and see which readings stay in the day.",
        "LAB",
        "LAB-DATA",
        "lab/lab.sqlite",
        "lab",
        "trials",
        "lab/summary.csv",
        "synthetic grid simulation",
    ),
    (
        "Weather",
        "Temperature records",
        "Compare daily averages calculated from the same station readings.",
        "WEATHER",
        "WEATHER-DATA",
        "weather/weather.sqlite",
        "weather",
        "weather",
        "weather/contrasts.csv",
        "meteorology climate station",
    ),
    (
        "Coverage",
        "Coverage and precision",
        "Test how missing readings, rounding and archive choice affect comparisons.",
        "COVERAGE",
        "COVERAGE-DATA",
        "coverage/coverage.sqlite",
        "coverage",
        "coverage",
        "coverage/panel.csv",
        "regions precision",
    ),
    (
        "Archive",
        "Historical archive",
        "Trace 219 rule editions and examine when historical changes reverse.",
        "DEPTH",
        "DEPTH-DATA",
        "depth/depth.sqlite",
        "depth",
        "archive",
        "depth/horizons.csv",
        "history calendar",
    ),
    (
        "Measures",
        "Physical measurements",
        "Compare rainfall, solar energy and pressure under different calendars.",
        "PHYSICAL",
        "PHYSICAL-DATA",
        "physical/physical.sqlite",
        "physical",
        "measurements",
        "physical/main.csv",
        "wet days precipitation POWER ERA5",
    ),
    (
        "Inference",
        "Sampling and inference",
        "Inspect probability weights and intervals for a sample of 117 zone-years.",
        "INFERENCE",
        "INFERENCE-DATA",
        "inference/inference.sqlite",
        "inference",
        "estimates",
        "inference/estimates.csv",
        "rainfall bootstrap uncertainty",
    ),
    (
        "Benchmarks",
        "Replication benchmarks",
        "Check the original totals and compare 42 previously unused time zones.",
        "BENCHMARKS",
        "BENCHMARK-DATA",
        "benchmark/benchmark.sqlite",
        "benchmark",
        "replication",
        "benchmark/paired.csv",
        "validation rainfall ERA5 POWER transfer",
    ),
]


def read(name):
    return (WEB / name).read_text(encoding="utf8")


def write(p, s):
    p.write_bytes(s.encode())


def header(page):
    logo = (
        read("index.html")
        .split("<header>")[1]
        .split("<nav>")[0]
        .replace('href="#start"', 'href="index.html"')
    )

    def a(file, title, cls=""):
        current = ' aria-current="page"' if file == page else ""
        return f'<a class="{cls}" href="{file}.html"{current}>{title}</a>'

    links = (
        a("index", "Overview", "secondary")
        + a("Explore", "Day explorer")
        + a("Revisions", "Revisions", "secondary")
        + a("Resources", "Data &amp; methods")
        + '<a class="secondary" href="https://oss.korayoner.dev/">All projects</a>'
    )
    menu = (
        a("index", "Overview")
        + "".join(
            a(f, f"<small>{i:02}</small>{label}")
            for i, (f, label, *_) in enumerate(studies, 1)
        )
        + a("Resources", "Data &amp; methods")
    )
    return (
        "<header>"
        + logo
        + '<nav aria-label="Main">'
        + links
        + '<details id="switcher"><summary>Studies ⌄</summary><div>'
        + menu
        + '</div></details><button id="theme" aria-label="Switch theme">◐</button></nav></div></header>'
    )


FOOTER = (
    '<footer class="wrap kd-foot"><span class="kd-by">Built by <a href="https://korayoner.dev/koray-oner/">Koray Öner</a></span>'
    "<span>Civil Day Atlas 1.2.0 · works offline</span>"
    '<a href="Resources.html#rights">Rights and credits</a>'
    '<a href="https://oss.korayoner.dev/">More projects</a>'
    '<a class="top-link" href="#start">Back to top ↑</a></footer>'
)


def enhance(s, page):
    s = re.sub(r'href="\.\./docs/([A-Z-]+)\.md"', r'href="notes/\1.html"', s)
    s = re.sub("<header>.*?</header>", lambda m: header(page), s, count=1, flags=re.S)
    s = s.replace(
        "<body>", '<body><a class="skip" href="#start">Skip to content</a>', 1
    )
    s = s.replace(
        "↗</a>",
        '<svg aria-hidden="true" width="13" height="13" style="vertical-align:middle" viewBox="0 0 16 16"><path d="M3 13 13 3M4 3h9v9" stroke="currentColor" fill="none" stroke-width="1.8"/></svg></a>',
    )
    s = re.sub('<footer class="wrap">.*?</footer>', lambda m: FOOTER, s, count=1, flags=re.S)
    family = read("family.css").replace("__FONTS__", "fonts")
    return s.replace("</style>", read("shared.css") + family + "</style>", 1).replace(
        "</body>", "<script>" + read("shared.js") + "</script></body>", 1
    )


def shell(name, title, body, css, js=""):
    head = (
        read("index.html")
        .split("<header>")[0]
        .replace("1970–2025", title)
        .replace("__STYLE__", read("style.css") + css)
    )
    footer = FOOTER
    return (
        enhance(
            head
            + "<header></header>"
            + body
            + footer
            + "<script>"
            + js
            + "</script></body></html>",
            name,
        )
        + "\n<!--"
        + (ROOT / "LICENSE").read_text()
        + "\n"
        + (ROOT / "input/LICENSE.iana").read_text()
        + "-->\n"
    )


def profiles(out):
    items = [
        (
            "Australia/Lord_Howe",
            "2025-10-05",
            "The amber segment marks 30 minutes skipped at 02:00.",
        ),
        (
            "Asia/Kathmandu",
            "1986-01-01",
            "The day began at 00:15. The first quarter-hour is missing.",
        ),
        (
            "America/New_York",
            "2025-11-02",
            "The green arc marks an hour repeated from 01:00.",
        ),
        (
            "Pacific/Apia",
            "2011-12-30",
            "The calendar skipped the entire date. No UTC hour belongs to it.",
        ),
        ("Africa/Cairo", "2024-04-26", "The clock skipped the first hour of the date."),
    ]
    result = []
    for z, d, note in items:
        r = next(
            x
            for x in rows(out / "tables/exceptions.csv")
            if (x["zone"], x["date"]) == (z, d)
        )
        intervals = [
            (
                int(x["start_utc_s"]) + int(x["offset_s"]),
                int(x["end_utc_s"]) + int(x["offset_s"]),
            )
            for x in rows(out / "tables/pieces.csv")
            if (x["zone"], x["date"]) == (z, d)
        ]
        mid = (date.fromisoformat(d) - date(1970, 1, 1)).days * 86400
        slots = [sum(a <= mid + i * 900 < b for a, b in intervals) for i in range(96)]
        check(sum(slots) * 900 == int(r["seconds"]), "clock profile mismatch")
        result.append((z, d, int(r["seconds"]), slots, note))
    return result


def assets(out):
    fonts = out / "fonts"
    fonts.mkdir(exist_ok=True)
    for f in sorted((WEB / "fonts").iterdir()):
        (fonts / f.name).write_bytes(f.read_bytes())
    records = []
    cards = []
    for i, (name, title, desc, note, method, db, sql, tag, table, extra) in enumerate(
        studies, 1
    ):
        group = 1 if i in (1, 2, 3, 6) else 2 if i in (4, 5, 7) else 3
        links = [
            ("Open study", name + ".html"),
            ("Research note", "notes/" + note + ".html"),
            ("Methods", "notes/" + method + ".html"),
            ("SQLite", db),
            ("CSV", table),
            ("Queries", "../replication/" + sql + ".sql"),
        ]
        if i == 1 and (out / "daily.parquet").is_file():
            links.append(("Parquet", "daily.parquet"))
        if i == 8:
            links.extend(
                [
                    ("Research tables", "inference/Tables.html"),
                    ("LaTeX", "inference/Tables.tex"),
                ]
            )
        if i == 9:
            links.extend(
                [
                    ("Protocol", "../benchmarks/protocol.md"),
                    ("Manifest", "../benchmarks/sources.json"),
                    ("Events", "benchmark/events.csv"),
                ]
            )
        records.append(
            f'<section class="resource" id="study-{i}"><span class="idtag">STUDY {i:02}</span><h2>{title}</h2><p>{desc}</p><div class="docs">'
            + "".join(f'<a href="{url}">{lab}</a>' for lab, url in links)
            + "</div></section>"
        )
        cards.append(
            f'<article data-group="{group}" data-tags="{extra}"><div class="cardtop"><span class="idtag">STUDY {i:02}</span>{["", "Calendar", "Observations", "Validation"][group]}</div><h3><a href="{name}.html">{title}</a></h3><p>{desc}</p><div class="links"><a href="{name}.html">Explore ↗</a><a href="Resources.html#study-{i}">Data &amp; methods</a></div></article>'
        )
    info = json.loads((out / "results.json").read_bytes())
    stats = "".join(
        f"<div><strong>{n:,}</strong>{k}</div>"
        for n, k in [
            (info["zones"], "Time zones"),
            (info["zone_dates"], "Zone-dates"),
            (info["anomalous"], "Exceptional dates"),
            (219, "Archived editions"),
        ]
    )
    js = read("portal.js").replace("__PROFILES__", json.dumps(profiles(out)))
    body = (
        read("portal.html")
        .replace("__CARDS__", "".join(cards))
        .replace("__METRICS__", stats)
    )
    write(
        out / "index.html",
        shell("index", "Research overview", body, read("portal.css"), js),
    )
    guide = (
        '<main class="wrap" id="start"><div class="lead"><div><div class="eyeline">CIVIL DAY ATLAS / 1.2.0</div><h1>Data and methods</h1><p>Download the data behind each study or read the research notes offline.</p></div></div><div class="docs"><a href="notes/REPRODUCE.html">Reproduction guide</a><a href="notes/RIGHTS.html">Rights and attribution</a><a href="../CITATION.cff">Citation</a><a href="../SHA256SUMS">SHA-256</a></div>'
        + "".join(records)
    )
    guide += (
        '<section class="resource" id="rights"><h2>Source credits and licensing</h2><p>Weather data by <a href="https://open-meteo.com/">Open-Meteo.com</a>, NASA Langley POWER and Meteostat and its providers. Separate terms apply to some source layers. Preserve notices when reusing files.</p><div class="docs"><a href="notes/RIGHTS.html">Full rights register</a><a href="../LICENSE">MIT licence</a>'
        + "".join(
            f'<a href="../{dir}/NOTICE.md">Study {i:02} notice</a>'
            for i, dir in enumerate(
                [
                    "observations",
                    "coverage",
                    "depth",
                    "physical",
                    "inference",
                    "benchmarks",
                ],
                4,
            )
        )
        + "</div></section></main>"
    )
    write(
        out / "Resources.html",
        shell("Resources", "Data and methods", guide, read("portal.css")),
    )


def render(out):
    for name, *_ in studies[:-1]:
        f = out / (name + ".html")
        s = f.read_text(encoding="utf8")
        if 'id="switcher"' not in s:
            write(f, enhance(s, name))
    assets(out)
    from notes import render_notes

    render_notes(out)
    db = sqlite3.connect(
        (out / "benchmark/benchmark.sqlite").as_uri() + "?mode=ro", uri=True
    )
    db.row_factory = sqlite3.Row
    payload = {
        table: [
            dict(r) for r in db.execute("select * from " + table + " order by " + order)
        ]
        for table, order in [
            ("audit", "dates"),
            ("pooled", "zones"),
            ("by_zone", "zone"),
            ("deletions", "zone"),
            ("scorecard", "test"),
            ("calendar", "edition"),
            ("sweep", "cut"),
            ("attribution", "dates"),
            ("shift_rates", "sample,lost,gained"),
        ]
    }
    sql = (
        "select zone,day,e0,e1,p0,p1 from paired where "
        + " or ".join(
            f"({k}0>={v})<>({k}1>={v})"
            for k in ("e", "p")
            for v in (50, 100, 200, 500, 1000)
        )
        + " order by day,zone"
    )
    payload["events"] = [dict(r) for r in db.execute(sql)]
    db.close()
    panel = (
        read("coverage.html")
        .split('<section id="inspect"')[1]
        .split('<div class="notes">')[0]
    )
    body = read("benchmark.html").replace("__PANEL__", '<section id="inspect"' + panel)
    script = (read("widgets.js") + read("benchmark.js")).replace(
        "__EVIDENCE__",
        json.dumps(payload, separators=(",", ":")).replace("<", "\\u003c"),
    )
    write(
        out / "Benchmarks.html",
        shell(
            "Benchmarks",
            "Replication benchmarks",
            body,
            read("coverage.css") + read("benchmark.css"),
            script,
        ),
    )


if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve()
    if "--ui" not in sys.argv:
        from benchmark import generate

        generate(target)
        subprocess.run(
            [sys.executable, ROOT / "tests/benchmark_contract.py", target], check=True
        )
    render(target)
