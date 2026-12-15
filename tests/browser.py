"""Optional browser regression. Uses either CHROMIUM or Playwright's browser."""

import csv
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    a = b.new_page(
        viewport=dict(width=1260, height=900),
        timezone_id="Pacific/Apia",
        locale="en-GB",
    )
    a.set_default_timeout(3500)
    errors = []
    a.on("pageerror", lambda e: errors.append(e))
    a.on(
        "request", lambda r: errors.append(r.url) if r.url.startswith("http") else None
    )
    a.goto(Path(sys.argv[1]).resolve().as_uri())
    assert not errors, errors
    assert a.locator("#zone option").count() == 312
    assert a.inner_text("#duration") == "23 h 30 m"
    a.click("#theme")
    for i, expected in enumerate(
        ("23 h 30 m", "23 h 45 m", "24 h 1 m", "0 h", "23 h 15 m 30 s", "25 h")
    ):
        a.locator("#examples button").nth(i).click()
        assert a.inner_text("#duration") == expected
    a.get_by_role("button", name="24 ticks", exact=True).click()
    assert "2,700" in a.inner_text(".sim") and a.inner_text("#countH") == "24"
    a.locator("#origin").evaluate(
        "(el)=>{el.value=900;el.dispatchEvent(new Event('input'))}"
    )
    assert a.inner_text("#countH") == "23"
    with a.expect_download() as job:
        a.click("#save")
    rec = next(csv.DictReader(job.value.path().open(encoding="utf8")))
    assert (rec["hourly_ticks"], rec["shifted_hourly_ticks"]) == ("24", "23")
    a.click("#prev")
    assert a.inner_text("#duration") == "24 h"
    a.select_option("#zone", "Antarctica/Vostok")
    a.fill("#date", "1994-01-31")
    a.locator("#date").press("Tab")
    assert a.is_disabled("#save") and "Excluded" in a.inner_text("#day")
    a.select_option("#kind", "hidden")
    assert "101 matching" in a.inner_text("#range")
    a.click("#forward")
    assert "11–20" in a.inner_text("#range")
    a.select_option("#kind", "skip")
    with a.expect_download() as result:
        a.click("#export")
    assert len(list(csv.DictReader(result.value.path().open(encoding="utf8")))) == 5
    a.locator("#rows button").first.click()
    assert a.inner_text("#duration") == "0 h"
    a.select_option("#area", "Europe")
    assert a.is_disabled("#export")
    a.select_option("#kind", "all")
    a.select_option("#year", "2024")
    a.locator("#rows button").first.click()
    for width in (320, 390, 768, 1024, 1340):
        a.set_viewport_size(dict(width=width, height=940))
        assert a.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
    assert not errors, errors
    print(
        "PASS · six cases, shifted grid export, exclusions, date navigation, filters, pagination and five screen widths. No network requests."
    )
    b.close()
