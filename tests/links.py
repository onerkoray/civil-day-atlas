"""Validate the static links in the release. No external requests."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        row = dict(attrs)
        if row.get("id"):
            self.ids.add(row["id"])
        if row.get("href"):
            self.links.append(row["href"])


def check(folder):
    docs = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
    pages = {}
    for file in [ROOT / "index.html", *sorted(folder.rglob("*.html"))]:
        obj = Links()
        obj.feed(file.read_text(encoding="utf-8"))
        pages[file] = obj
    urls = {p: o.links for p, o in pages.items()}
    for p in docs:
        urls[p] = re.findall(r"\[[^\]]+\]\(([^)]+)\)", p.read_text(encoding="utf-8"))
    bad = []
    n = 0
    for p, links in urls.items():
        for link in links:
            u = urlsplit(link)
            if u.scheme or u.netloc:
                continue
            n += 1
            dest = (p.parent / unquote(u.path)).resolve() if u.path else p
            if (
                p in pages
                and p != ROOT / "index.html"
                and folder not in dest.parents
                and folder != dest
            ):
                dest = (
                    ROOT / "release" / p.relative_to(folder).parent / unquote(u.path)
                ).resolve()
            if (ROOT / "release") in dest.parents:
                dest = folder / dest.relative_to(ROOT / "release")
            if not dest.exists() or (
                u.fragment
                and dest in pages
                and unquote(u.fragment) not in pages[dest].ids
            ):
                bad.append((p.name, link))
    if bad:
        raise SystemExit(str(bad))
    print(
        f"PASS {n} local links in {len(pages)} HTML pages and {len(docs)} Markdown files"
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "release")
