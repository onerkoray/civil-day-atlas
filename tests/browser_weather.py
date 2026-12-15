"""Verify local weather replay, exports, selection and all embedded contrasts."""

import csv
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
        a.goto((folder / "Weather.html").as_uri())
        assert a.inner_text("#value") == "+0.0833 °C" and "below 0" in a.inner_text(
            "#note"
        )
        assert a.locator("#rows tr").count() == 25
        assert a.evaluate("""()=>cases.every(([s,d,p,v,num,den,gaps,a])=>{
        const x=a.filter(r=>r[1]&1),y=a.filter(r=>r[1]&2);
        if(a.filter(r=>r[2]===null).length!==gaps)return false;
        if(gaps && (x.length!==y.length||a.some(r=>r[2]===null&&r[1]!==3)))return false;
        const sum=arr=>arr.reduce((k,r)=>k+(r[2]??0),0);
        return (sum(y)*x.length-sum(x)*y.length)*den===num*10*x.length*y.length;
        })&&cases.length===4685""")
        a.click('[data-i="1"]')
        assert a.inner_text("#value") == "+0.1917 °C"
        a.click('[data-i="2"]')
        assert a.inner_text("#value") == "+0.1250 °C"
        a.click('[data-i="3"]')
        assert "missing" in a.inner_text("#note") and "—" in a.inner_text("#statsTable")
        with a.expect_download() as job:
            a.click("#save")
        with job.value.path().open() as f:
            rows = list(csv.DictReader(f))
        assert all(
            r["license"].endswith("/by/4.0/") and r["station"] == "76648" for r in rows
        )
        assert any(r["temperature_c"] == "" for r in rows)
        a.select_option("#step", "3")
        assert "6,779" in a.inner_text("#sum")
        a.select_option("#step", "6")
        assert "7,949" in a.inner_text("#sum")
        a.select_option("#station", "08509")
        a.click("#next")
        a.click("#prev")
        a.click("#theme")
        for width in (320, 390, 768, 1024, 1340):
            a.set_viewport_size(dict(width=width, height=950))
            assert a.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        assert not errors, errors
        b.close()
    print(
        "PASS 4,685 hourly differences in browser, missing values, source credit, export, presets, schedules, five widths and no network"
    )


if __name__ == "__main__":
    test(
        Path(sys.argv[1]).resolve()
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[1] / "release"
    )
