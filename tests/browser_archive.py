"""Exercise the long archive with network access disabled."""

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
        a.goto((folder / "Archive.html").as_uri())

        def check_widths():
            for width in (320, 390, 768, 1024, 1340):
                a.set_viewport_size(dict(width=width, height=950))
                assert a.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                    width
                )

        for theme in ("light", "dark"):
            assert a.locator("html").get_attribute("data-theme") == theme
            a.click('[data-tab="sampling"]')
            assert "654" in a.inner_text("#numbers") and "996" in a.inner_text(
                "#numbers"
            )
            for mode, counts in [
                ("6", [0, 0, 103, 654, 74, 7]),
                ("3", [654, 74, 110]),
                ("1", [839]),
            ]:
                a.select_option("#mode", mode)
                assert a.locator("#chart button").count() == len(counts)
                for i, n in enumerate(counts):
                    a.locator("#chart button").nth(i).click()
                    assert a.locator("#numbers strong").last.inner_text() == str(n)
                    assert a.inner_text("#subject") == f"{i:02d}:00 UTC"
                check_widths()
            a.click('[data-tab="history"]')
            assert "59,840" in a.inner_text("#numbers")
            a.select_option("#mode", "unflagged")
            assert "57,981" in a.inner_text("#numbers")
            check_widths()
            a.click('[data-tab="early"]')
            assert (
                "2,460,129" in a.inner_text("#numbers")
                and a.locator("#rows tr").count() == 18
            )
            a.select_option("#mode", "2002")
            assert (
                "2000h" in a.inner_text("#rows") and a.locator("#rows tr").count() == 1
            )
            check_widths()
            a.click('[data-tab="sources"]')
            assert a.locator("#rows a").count() == 12
            a.select_option("#mode", "flags")
            assert a.locator("#rows a").count() == 2 and "Khartoum" in a.inner_text(
                "#rows"
            )
            check_widths()
            a.click("#theme")
        assert not errors, errors
        b.close()
    print(
        "PASS four archive tabs, all ten sampling origins, two cohorts, edition filter, evidence flags, five viewport widths, both themes and no network"
    )


if __name__ == "__main__":
    test(
        Path(sys.argv[1]).resolve()
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[1] / "release"
    )
