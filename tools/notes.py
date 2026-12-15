"""Small renderer for this project's constrained English research notes."""

from html import escape
import re
from draw import ROOT

WEB = ROOT / "web"


def inline(line):
    def link(m):
        label, url = m.groups()
        if url.startswith("../release/"):
            url = "../" + url[11:]
        elif url.startswith("../docs/"):
            url = url[8:].replace(".md", ".html")
        elif url.startswith("../"):
            url = "../" + url
        elif url.endswith(".md"):
            url = url[:-3] + ".html"
        return f'<a href="{url}">{label}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, escape(line))
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)


def article(lines):
    chunks = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line:
            continue
        if line.startswith(("~~~", "```")):
            j = i
            while i < len(lines) and not lines[i].strip().startswith(line[:3]):
                i += 1
            s = "<pre>" + escape("\n".join(lines[j:i])) + "</pre>"
            i += 1
        elif line.startswith("|"):
            grid = [line]
            while i < len(lines) and lines[i].startswith("|"):
                grid.append(lines[i])
                i += 1
            s = '<div class="scroll" tabindex="0" role="region" aria-label="Table, scrolls sideways"><table>'
            for n, row in enumerate(grid):
                if n == 1:
                    continue
                tag = "th" if n == 0 else "td"
                s += (
                    "<tr>"
                    + "".join(
                        f"<{tag}>{inline(x.strip())}</{tag}>"
                        for x in row.strip("|").split("|")
                    )
                    + "</tr>"
                )
            s += "</table></div>"
        elif line.startswith("#"):
            h = line.split(" ")[0]
            s = f"<h{len(h)}>" + inline(line[len(h) :].strip()) + f"</h{len(h)}>"
        else:
            s = "<p>" + inline(line) + "</p>"
        chunks.append(s)
    return "\n".join(chunks)


def render_notes(out):
    dest = out / "notes"
    dest.mkdir(exist_ok=True)
    # Fonts sit beside the notes: Firefox does not load file:// fonts from a parent folder.
    (dest / "fonts").mkdir(exist_ok=True)
    for f in sorted((WEB / "fonts").iterdir()):
        (dest / "fonts" / f.name).write_bytes(f.read_bytes())
    style = (
        (WEB / "family.css").read_text(encoding="utf8").split(":root")[0].replace("__FONTS__", "fonts")
        + """:root{color-scheme:light dark;--ink:#111318;--muted:#5e6470;--line:#e2e4e9;--base:#fff;--paper:#f7f8fa;--accent:#2b47b5}
@media(prefers-color-scheme:dark){:root{--ink:#e6e8eb;--muted:#8b919a;--line:#262a32;--base:#0b0d10;--paper:#14171d;--accent:#7d93f0}}
body{margin:0;background:var(--base);color:var(--ink);font:16px/1.7 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;overflow-wrap:anywhere}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
main a{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:2px;text-decoration-color:color-mix(in srgb,currentColor 45%,transparent)}main a:hover{text-decoration-color:currentColor}.scroll:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
nav{display:flex;align-items:center;gap:18px;flex-wrap:wrap;min-height:56px;padding:0 20px;border-bottom:1px solid var(--line);font-size:13px}
nav a{color:var(--muted)}nav a:first-child{color:var(--ink);font-weight:650;font-size:15px;letter-spacing:-.02em;margin-right:auto}
main{max-width:760px;margin:auto;padding:36px 5% 72px}
h1,h2,h3{line-height:1.2;letter-spacing:-.03em;font-weight:650}h1{font-size:clamp(26px,4vw,38px);letter-spacing:-.04em}h2{margin-top:1.8em;font-size:21px}h3{font-size:16px}
p,li{color:var(--ink)}
pre,code{font:13px/1.55 "JetBrains Mono",ui-monospace,Menlo,Consolas,monospace;background:var(--paper)}code{padding:1px 4px;border-radius:4px}pre{padding:16px;overflow:auto;border:1px solid var(--line);border-radius:10px}
table{border-collapse:collapse;min-width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}td,th{padding:9px 10px;border-bottom:1px solid var(--line);text-align:left;min-width:80px}th{color:var(--muted);font-weight:550}.scroll{overflow:auto}"""
    )
    for f in sorted((ROOT / "docs").glob("*.md")):
        lines = f.read_text(encoding="utf8").splitlines()
        title = escape(lines[0].lstrip("# "))
        page = (
            f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Civil Day Atlas</title><style>{style}</style><nav><a href="../index.html">Civil Day Atlas</a><a href="../Resources.html">Data and methods</a><a href="../../docs/{f.name}">Markdown source</a></nav><main>'
            + article(lines)
            + "</main></html>"
        )
        (dest / (f.stem + ".html")).write_bytes(page.encode())
