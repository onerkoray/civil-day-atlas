"""Optional accessibility audit of every offline page with axe-core.

Needs Playwright with Chromium and a local copy of axe.min.js (npm install axe-core).
    python tests/accessibility.py path/to/axe.min.js [release directory]
Each page is checked in the light and dark theme against WCAG 2.2 A and AA rules.
Exit status 1 when any violation remains.
"""

from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]


def pages(base: Path) -> list[Path]:
    return [ROOT / "index.html", *sorted(base.rglob("*.html"))]


def main(axe: str, base: Path) -> int:
    script = Path(axe).read_text(encoding="utf8")
    total = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, color_scheme=scheme, reduced_motion="reduce")
            page = ctx.new_page()
            for p in pages(base):
                page.goto(p.as_uri())
                page.wait_for_load_state("load")
                page.wait_for_timeout(400)
                page.add_script_tag(content=script)
                result = page.evaluate(
                    "tags => axe.run(document, {runOnly: {type: 'tag', values: tags}, resultTypes: ['violations']})",
                    TAGS,
                )
                found = result["violations"]
                nodes = sum(len(v["nodes"]) for v in found)
                total += nodes
                rel = p.relative_to(ROOT).as_posix() if ROOT in p.parents else p.as_posix()
                if found:
                    print(f"FAIL {scheme:5} {rel}")
                    for v in found:
                        print(f"  {v['id']} ({v['impact']}): {len(v['nodes'])} · {v['nodes'][0]['target']}")
                else:
                    print(f"PASS {scheme:5} {rel}")
            ctx.close()
        browser.close()
    print("violations", total)
    return 1 if total else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    axe = args[0] if args else "node_modules/axe-core/axe.min.js"
    base = Path(args[1]).resolve() if len(args) > 1 else ROOT / "release"
    sys.exit(main(axe, base))
