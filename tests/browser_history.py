"""Exercise the bundled revision reader in an offline browser."""

import csv
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    a = b.new_page(timezone_id="Asia/Kathmandu", locale="en-GB", offline=True)
    a.set_default_timeout(4000)
    errors = []
    a.on("pageerror", lambda e: errors.append(e))
    a.on(
        "request", lambda r: errors.append(r.url) if r.url.startswith("http") else None
    )
    a.goto(Path(sys.argv[1]).resolve().as_uri())
    a.click("a[href='Revisions.html']")

    def detail():
        return a.inner_text("#detail")

    assert "24 h 30 min" in detail() and detail().count("24 hourly points") == 2
    assert a.locator("#bars button").count() == 32
    a.click("button[data-case='1']")
    assert "4,842 dates" in detail() and "23 h" in detail()
    a.click("button[data-case='2']")
    assert "1979-05-27" in detail()
    a.click("button[data-related='2026d']")
    assert "1979-05-27" in detail() and "2026d" in detail()
    a.click("#bars button[data-version='2026f']")
    assert a.is_disabled("#save") and "No changes" in detail()
    a.click("#reset")
    a.click("#next")
    a.click("#prev")
    with a.expect_download() as job:
        a.click("#save")
    with job.value.path().open(newline="") as f:
        data = list(csv.DictReader(f))
    assert len(data) == 331 and sum(int(r["n_dates"]) for r in data) == 22843
    a.select_option("#kind", "membership")
    assert "22,611" in a.inner_text("#count")
    a.select_option("#zone", "America/Cancun")
    a.click("#theme")
    for width in (320, 390, 768, 1024, 1340):
        a.set_viewport_size(dict(width=width, height=950))
        assert a.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
    a.click("nav a[href='Explore.html']")
    assert a.locator("#date").count() == 1
    assert not errors, errors
    b.close()
    print(
        "PASS offline reader links, all three cases, reversal, empty transition, filters, CSV totals, dark theme, five viewport widths"
    )
