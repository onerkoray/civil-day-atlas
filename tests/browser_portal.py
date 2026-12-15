"""Validate the offline entry point, date links, mobile navigation and exports."""

import csv
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright

VIEWS = {
    "transfer": [("dates", "1.641%", 42), ("zones", "1.274%", 42)],
    "influence": [("omit", "Omissions", 42), ("hours", "1,325", 14)],
    "events": [
        ("50", "214", 399),
        ("100", "197", 384),
        ("200", "174", 317),
        ("500", "126", 222),
        ("1000", "73", 121),
    ],
    "clock": [("precision", "7,255", 42), ("labels", "294", 42)],
    "replay": [("calendar", "73,389", 18), ("rain", "16,492", 4)],
}


def run(folder):
    if not __debug__:
        raise RuntimeError("assertions disabled")
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM"),
            args=["--disable-gpu", "--disable-dev-shm-usage"],
        )
        a = b.new_page(offline=True, timezone_id="Pacific/Apia")
        errors = []
        a.on("pageerror", lambda err: errors.append(str(err)))
        a.on(
            "request",
            lambda req: errors.append(req.url) if req.url.startswith("http") else None,
        )
        a.set_default_timeout(5000)

        def widths():
            for w in (1340, 1024, 768, 390, 320):
                a.set_viewport_size(dict(width=w, height=920))
                assert a.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                    a.url,
                    w,
                )

        def menu(name):
            a.click("#switcher summary")
            a.click(f'#switcher a[href="{name}.html"]')
            a.wait_for_url("**/" + name + ".html")

        src = (folder / "index.html").as_uri()
        if folder.name == "release":
            a.goto((folder.parent / "index.html").as_uri())
            a.wait_for_url(src)
        for i, expected in enumerate(
            ["23 h 30 min", "23 h 45 min", "25 h", "0 h", "23 h"]
        ):
            a.goto(src)
            a.select_option("#case", str(i))
            assert a.inner_text("#span") == expected
            widths()
            a.click("#detailLink")
            a.wait_for_url("**/Explore.html?*")
            query = parse_qs(urlparse(a.url).query)
            for field in ["date", "zone"]:
                assert a.input_value("#" + field) == query[field][0], (a.url, field)
        menu("index")
        assert a.locator("#catalogue article:visible").count() == 9
        a.fill("#find", "rainfall")
        assert a.locator("#catalogue article:visible").count() == 3
        a.click("#groups button:nth-child(2)")
        a.click("#clear")
        assert a.locator("#catalogue article:visible").count() == 9
        menu("Resources")
        widths()
        assert a.locator("section.resource[id^=study-]").count() == 9
        menu("Benchmarks")
        for color in ("dark", "light"):
            a.click("#theme")
            assert a.get_attribute("html", "data-theme") == color
            for tab, views in VIEWS.items():
                a.click(f'#tabs [data-tab="{tab}"]')
                for mode, expected, count in views:
                    a.select_option("#mode", mode)
                    assert expected in a.inner_text("#numbers"), (
                        mode,
                        a.inner_text("#numbers"),
                    )
                    assert a.locator("#rows tr").count() == count, (
                        mode,
                        a.locator("#rows tr").count(),
                    )
                    if mode == "rain":
                        assert "Not met" in a.inner_text("#rows")
                    if color == "light":
                        with a.expect_download() as job:
                            a.click("#saveCSV")
                        with job.value.path().open(
                            encoding="utf-8-sig", newline=""
                        ) as f:
                            data = list(csv.reader(f))
                        assert data[0] == a.locator("#head th").all_text_contents()
                        assert len(data) == count + 1 and all(
                            len(r) == len(data[0]) for r in data
                        )
                        assert (
                            data[-1]
                            == a.locator("#rows tr:last-child td").all_text_contents()
                        )
                    widths()
        assert not errors, errors
        b.close()
    print(
        "PASS offline portal, 5 deep links, search, mobile navigation, resources, 13 views and CSV round trips, both themes and 5 widths"
    )


if __name__ == "__main__":
    run(Path(sys.argv[1] if len(sys.argv) > 1 else "release").resolve())
