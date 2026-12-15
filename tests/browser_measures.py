"""Exercise the physical study with network access disabled."""

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def test(folder):
    if not __debug__:
        raise RuntimeError("assertions disabled")
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM"),
            args=["--disable-gpu", "--disable-dev-shm-usage"],
        )
        a = b.new_page(offline=True, timezone_id="America/New_York")
        errors = []
        a.on("pageerror", lambda err: errors.append(str(err)))
        a.on(
            "request",
            lambda req: errors.append(req.url) if req.url.startswith("http") else None,
        )
        a.set_default_timeout(6000)
        a.goto((folder / "Measures.html").as_uri())

        def check_widths():
            for width in (320, 390, 768, 1024, 1340):
                a.set_viewport_size(dict(width=width, height=950))
                assert a.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                    width
                )

        for theme in ("light", "dark"):
            assert a.locator("html").get_attribute("data-theme") == theme
            a.click('[data-tab="wet"]')
            for group, n, counts in [
                ("linked", "2,616", [23, 30, 26, 19, 16, 8, 4]),
                ("extension", "1,971", [23, 29, 35, 34, 29, 25, 9]),
            ]:
                a.select_option("#group", group)
                for cut, k in zip(
                    [10, 50, 100, 200, 500, 1000, 2000], counts, strict=True
                ):
                    a.select_option("#mode", str(cut))
                    assert n in a.inner_text("#numbers")
                    assert (
                        a.locator("#rows tr").count()
                        == a.locator("#chart .dots i").count()
                        == k
                    )
                    if cut == 50:
                        assert a.locator("#chart .joint i").count() == 1
                        assert (
                            len(
                                set(
                                    a.locator("#chart .dots i").evaluate_all(
                                        "(xs)=>xs.map(x=>getComputedStyle(x).backgroundColor)"
                                    )
                                )
                            )
                            == 3
                        )
                    check_widths()
            a.click('[data-tab="metrics"]')
            for mode, count in [
                ("precip", "1,149"),
                ("solar", "0"),
                ("pressure", "1,920"),
            ]:
                a.select_option("#mode", mode)
                assert a.locator("#numbers strong").nth(1).inner_text() == count
                check_widths()
            a.click('[data-tab="clock"]')
            for mode, count in [("timing", "202"), ("resolution", "779")]:
                a.select_option("#mode", mode)
                assert count in a.inner_text("#numbers")
                check_widths()
            a.click('[data-tab="edge"]')
            assert "+251.210" in a.inner_text(
                "#callout"
            ) and "+337.000" in a.inner_text("#callout")
            for mode in ["solar", "precip", "pressure"]:
                a.select_option("#mode", mode)
                assert a.locator(
                    "#rows tr"
                ).count() == 28 and "Pacific/Apia" in a.inner_text("#rows")
                check_widths()
            a.click("#theme")
        assert not errors, errors
        b.close()
    print(
        "PASS four measurement tabs, two samples, seven thresholds, three measures, two diagnostics, 28 edges, five viewport widths, both themes and no network"
    )


if __name__ == "__main__":
    test(
        Path(sys.argv[1]).resolve()
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[1] / "release"
    )
