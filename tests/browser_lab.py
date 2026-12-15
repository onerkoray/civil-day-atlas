"""Browser and Rust parity across every case, with a local CSV round trip."""

import json
import os
import sqlite3
import sys
from datetime import date
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from compare_day import compare


def test(folder):
    if not __debug__:
        raise RuntimeError("assertions disabled")
    db = sqlite3.connect(
        (folder / "lab/lab.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    with sync_playwright() as p:
        b = p.chromium.launch(
            executable_path=os.getenv("CHROMIUM"),
            args=["--disable-gpu", "--disable-dev-shm-usage"],
        )
        a = b.new_page(timezone_id="Pacific/Apia", locale="en-GB", offline=True)
        errors = []
        a.on("pageerror", lambda e: errors.append(str(e)))
        a.on(
            "request",
            lambda r: errors.append(r.url) if r.url.startswith("http") else None,
        )
        a.set_default_timeout(5000)
        a.goto((folder / "Revisions.html").resolve().as_uri())
        a.locator('a[href^="Lab.html#"]').click()
        assert a.inner_text("#heading") == "Asia/Tehran"
        a.click('[data-demo="0"]')
        assert "-0.04167" in a.inner_text("#results")
        with a.expect_download() as job:
            a.click("#save")
        data = compare(
            "America/Cancun",
            date(1983, 1, 4),
            "2024a",
            "2024b",
            job.value.path(),
            folder=folder,
        )
        assert json.loads(json.dumps(data, default=str)) == json.loads(
            (ROOT / "replication/cancun.json").read_bytes()
        )
        a.click('[data-demo="1"]')
        assert "23 shared" in a.inner_text("#caption")
        a.locator("#offset").evaluate(
            "s=>{s.value=1800;s.dispatchEvent(new Event('input'))}"
        )
        assert "24 shared" in a.inner_text(
            "#caption"
        ) and "exactly the same" in a.inner_text("#interpret")
        a.select_option("#period", "900")
        assert "94 shared" in a.inner_text("#caption")
        a.click('[data-demo="2"]')
        assert "0.45238" in a.inner_text("#results")
        a.click('[data-demo="3"]')
        assert "all four results agree" in a.inner_text("#interpret")
        a.select_option("#metric", "max")
        assert "7.545%" in a.inner_text("#compare")
        # Exercise the actual controls and capture rendered cells. The stored trials were
        # evaluated by Rust, while the reader derives values from the event windows alone.
        rows = a.evaluate("""()=>events.map((r,i)=>{
          const s=['daily','weekly','pulse','dip','constant'][i%5];
          const p=i%2?3600:900;
          pick(i,s,0);
          el('period').value=p;
          el('offset').value=i%2?i*131%3600:i*127%900;
          paint();
          const q=i*13%(1+Number(el('phase').max));
          el('phase').value=q;paint();
          return [r.block,r.version,p,Number(value('offset')),s,s==='constant'?0:
            (s==='pulse'||s==='dip'?series[q].i:q),Array.from(document.querySelectorAll('#results tbody td:not(:first-child)'),cell=>Number(cell.textContent))];
        })""")
        assert len(rows) == 331
        for block, v, p, o, signal, q, cells in rows:
            row = db.execute(
                """select scale,old_n,new_n,old_sum,new_sum,old_min,new_min,old_max,new_max
                from cases join grids using(geometry) join trials using(grid)
                where block=? and version=? and cadence_s=? and start_s<=? and ?<until_s and signal=? and phase=?""",
                (block, v, p, o, o, signal, q),
            ).fetchone()
            scale, n, m, s1, s2, l1, l2, h1, h2 = row
            expected = []
            for x, y in [(s1 / n, s2 / m), (s1, s2), (l1, l2), (h1, h2)]:
                expected.extend([x / scale, y / scale, (y - x) / scale])
            assert all(
                abs(x - y) < 0.00000501 for x, y in zip(cells, expected, strict=True)
            ), (block, cells, expected)
        a.click("#theme")
        for width in (320, 390, 768, 1024, 1340):
            a.set_viewport_size(dict(width=width, height=950))
            assert a.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        assert not errors, errors
        b.close()
    print(
        "PASS 331 browser comparisons with Rust, 4 presets, CSV round trip, 5 widths, theme, deep link, no network"
    )


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "release")
