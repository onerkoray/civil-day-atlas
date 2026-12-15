"""Exercise the sampling reader with network access disabled."""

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
        a.goto((folder / "Inference.html").as_uri())

        def check_widths():
            for width in (320, 390, 768, 1024, 1340):
                a.set_viewport_size(dict(width=width, height=950))
                assert a.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                    width
                )

        for theme in ("light", "dark"):
            assert a.locator("html").get_attribute("data-theme") == theme
            for name, modes in {
                "survey": [
                    ("wet", "1.20%"),
                    ("changed", "22.89%"),
                    ("duration", "1.19%"),
                ],
                "scope": [("all", "66,995"), ("early", "Revised"), ("late", "Revised")],
                "blocks": [
                    ("linked_wet", "2,616"),
                    ("extension_wet", "1,971"),
                    ("linked_changed", "685"),
                    ("extension_changed", "1,149"),
                ],
                "test": [("n", "94.56%"), ("miss", "94.56%"), ("hit", "94.56%")],
            }.items():
                a.click('[data-tab="' + name + '"]')
                for mode, t in modes:
                    a.select_option("#mode", mode)
                    assert t in a.inner_text("#numbers"), a.inner_text("#numbers")
                    check_widths()
                    if name == "survey":
                        assert (
                            a.locator("#rows tr").count() == 17
                            and a.locator(".ci").count() == 4
                        )
                    if name == "blocks":
                        assert a.locator("#rows tr").count() == 5
                    if name == "test":
                        assert a.locator(".hist span").count() > 5
                        assert {"n": "4,999", "miss": "272", "hit": "4,727"}[
                            mode
                        ] in a.inner_text("#caption")
            a.click("#theme")
        assert not errors, errors
        b.close()
    print(
        "PASS four tabs, 13 views, survey estimates, strata, paired sensitivity, calibration histogram, five screen widths, both themes, no network"
    )


if __name__ == "__main__":
    test(
        Path(sys.argv[1]).resolve()
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[1] / "release"
    )
