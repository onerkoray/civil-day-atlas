"""Exercise the coverage notebook with network access disabled."""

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
        a.goto((folder / "Coverage.html").as_uri())

        def check_widths():
            for width in (320, 390, 768, 1024, 1340):
                a.set_viewport_size(dict(width=width, height=950))
                assert a.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                    width
                )

        for theme in ("light", "dark"):
            assert a.locator("html").get_attribute("data-theme") == theme
            a.click('[data-tab="precision"]')
            assert "84" in a.inner_text("#numbers") and "-0.7" in a.inner_text(
                "#callout"
            )
            assert a.locator("#rows tr").count() == 5
            for mode, hits in (
                ("half_even", 672),
                ("half_upward", 695),
                ("half_away", 739),
            ):
                a.select_option("#mode", mode)
                assert str(hits) in a.inner_text("#numbers")
            check_widths()
            a.click('[data-tab="history"]')
            for mode, n in (
                ("expanded", "2,027"),
                ("original", "1,957"),
                ("historical", "70"),
                ("substitution", "8,652"),
            ):
                a.select_option("#mode", mode)
                assert n in a.inner_text("#numbers")
            assert "84.2%" in a.inner_text("#caption") and "6,625" in a.inner_text(
                "#caption"
            )
            check_widths()
            a.click('[data-tab="regions"]')
            assert "15,031" in a.inner_text("#numbers")
            assert a.locator("#rows tr").count() == 48
            a.select_option("#mode", "pooled")
            a.select_option("#area", "Africa")
            assert a.locator("#rows tr").count() == 8
            assert "Durban" in a.inner_text("#rows")
            check_widths()
            a.click("#theme")
        assert not errors, errors
        b.close()
    print(
        "PASS coverage, four precision rules, four historical designs, two weighting choices, Africa filter, five widths, both themes and no network"
    )


if __name__ == "__main__":
    test(
        Path(sys.argv[1]).resolve()
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[1] / "release"
    )
