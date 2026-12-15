"""Render publication tables from study 08 SQLite results."""

import sqlite3, sys
from pathlib import Path
from html import escape


def render(folder):
    out = folder / "inference"
    db = sqlite3.connect((out / "inference.sqlite").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row

    def num(v):
        return f"{v:,}"

    def rate(v):
        return f"{100 * v:.3f}"

    def interval(a, b):
        return f"[{rate(a)}, {rate(b)}]"

    def clean(s):
        return (
            s.replace("%", r"\%")
            .replace("–", "--")
            .replace("−", "-")
            .replace("&", r"\&")
        )

    tables = []
    tables.append(
        (
            "Coverage by time zone prefix",
            ["Prefix", "Whole hours", "Study 07", "Eligible", "Study 08"],
            [
                [p, *map(num, x)]
                for p, *x in db.execute(
                    """select substr(stratum,1,instr(stratum,'-')-1) p,sum(whole),sum(previous),sum(eligible),sum(observed) from scope group by p order by p"""
                )
            ]
            + [
                [
                    "Total",
                    *map(
                        num,
                        db.execute(
                            "select sum(whole),sum(previous),sum(eligible),sum(observed) from scope"
                        ).fetchone(),
                    ),
                ]
            ],
            "Columns count zone-dates. Eligible dates have a matching catalogue coordinate. The two samples can overlap. Prefixes follow IANA naming.",
        )
    )
    names = {
        "wet": "Wet-day switch",
        "changed": "Rain total change",
        "duration": "Length change",
    }
    tables.append(
        (
            "Estimated frequency of a change",
            ["Outcome", "Events", "Raw %", "Design %", "95% interval", "Bootstrap 95%"],
            [
                [
                    names[r["metric"]],
                    num(r["sample_events"]),
                    rate(r["raw"]),
                    rate(r["estimate"]),
                    interval(r["low"], r["high"]),
                    interval(r["boot_low"], r["boot_high"]),
                ]
                for r in db.execute("select * from estimates order by metric desc")
            ],
            "16,492 selected dates in 117 zone-years. The design uses a fixed denominator of 66,995 dates. Intervals are in percent. The length control has a known census rate of 1.285%. A wet day has at least 1 mm.",
        )
    )
    tables.append(
        (
            "Paired product sensitivity in study 07",
            ["Sample", "Outcome", "Blocks", "Gap", "Lower", "Upper"],
            [
                [
                    r["cohort"].title(),
                    names[r["metric"]],
                    str(r["blocks"]),
                    rate(r["gap"]),
                    rate(r["boot_low"]),
                    rate(r["boot_high"]),
                ]
                for r in db.execute(
                    "select * from sensitivity where method='site' order by cohort desc,metric desc"
                )
            ],
            "Gap in percentage points, POWER minus ERA5. Bounds are percentiles 2.5 and 97.5 of 9,999 location resamples within each purposive sample.",
        )
    )
    db.close()
    html = [
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Study 08 · Research tables</title>
 <style>body{font:16px/1.5 Georgia,serif;color:#14243b;max-width:860px;margin:3em auto;padding:0 16px}header,footer{font:13px/1.6 system-ui;color:#39546b}section{break-inside:avoid;margin:2em 0}h1{margin:.4em 0}h2{font-size:19px}a{color:#075787}div{overflow:auto}table{width:100%;font:14px/1.4 system-ui;font-variant-numeric:tabular-nums;border-collapse:collapse;border-block:2px solid}th,td{text-align:right;white-space:nowrap;padding:.45em}th{border-bottom:1px solid}td:first-child,th:first-child{text-align:left}p{font-size:14px}@media print{body{margin:0}section{margin:12pt 0}table,p,footer,header{font-size:9pt}h1{font-size:16pt}h2{font-size:11pt}div{overflow:visible}}</style>
 <header>CIVIL DAY ATLAS · RESEARCH TABLES 08 · 1.2.0 &nbsp; <a href="../Inference.html">Explore</a> · <a href="Tables.tex">LaTeX</a></header>
 <h1>Daily precipitation under two calendar editions</h1>
 <header>2002–2019 · <a href="https://open-meteo.com/">Weather data by Open-Meteo.com</a> · NASA POWER · Meteostat · <a href="NOTICE.md">Credits</a></header>"""
    ]
    tex = [
        r"% Civil Day Atlas 1.2.0. Include booktabs and graphicx. See inference/NOTICE.md."
    ]
    for i, (title, columns, body, note) in enumerate(tables, 1):
        html.append(
            f"<section><h2>Table {i}. {title}</h2><div><table><thead><tr>"
            + "".join(f"<th>{escape(x)}</th>" for x in columns)
            + "</tr></thead><tbody>"
        )
        tex.extend(
            [
                r"\begin{table}[htbp]\centering\small",
                r"\caption{" + clean(title) + "}",
                r"\resizebox{\linewidth}{!}{%",
                r"\begin{tabular}{l" + "r" * (len(columns) - 1) + r"}\toprule",
                " & ".join(map(clean, columns)) + r" \\\midrule",
            ]
        )
        for row in body:
            html.append(
                "<tr>" + "".join(f"<td>{escape(x)}</td>" for x in row) + "</tr>"
            )
            tex.append(" & ".join(map(clean, row)) + r" \\")
        html.append("</tbody></table></div><p>" + escape(note) + "</p></section>")
        tex.extend(
            [
                r"\bottomrule\end{tabular}}",
                r"\par\smallskip\raggedright\footnotesize " + clean(note),
                r"\par Weather data by Open-Meteo.com (https://open-meteo.com/), NASA POWER and Meteostat. See Civil Day Atlas 1.2.0, Study 08 source notice.",
                r"\end{table}",
            ]
        )
    html.append(
        '<footer>Derived from ERA5 via Open-Meteo, NASA Langley POWER Hourly v2.10.5 and Meteostat catalogue metadata. Adapted 14 December 2026 · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Contains modified Copernicus Climate Change Service information 2026. Neither the European Commission nor ECMWF is responsible for how these data are used.</footer></html>'
    )
    for ext, data in [("html", html), ("tex", tex)]:
        (out / ("Tables." + ext)).write_bytes(("\n".join(data) + "\n").encode("utf8"))


if __name__ == "__main__":
    render(Path(sys.argv[1]).resolve())
