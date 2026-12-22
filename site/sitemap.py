#!/usr/bin/env python3
"""Write sitemap.xml of the assembled site: each page that a reader can open, in each language.

    python sitemap.py PUBLIC [--site DIR]     build.sh runs it, after the pages are in public/

An entry has the address of the page (its canonical link), the links to the same page in the other languages (its
hreflang links) and the date of the last change of its text. The dates of the reader come from DIR/site/pages.json
(chb/website.py takes them from the history of the handbook), and those of the pages of shell/ from the history of DIR.
A page with no known date has no date in the map.

These pages are not in the map: 404.html, a page whose canonical link names another page, a page with noindex, and a
page of a translation whose whole text is still English (<meta name="chemistry3-text" content="en">, from the reader).

faults() compares the map with the pages on the disk, for check_site.py.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from html import escape, unescape
from pathlib import Path
from urllib.parse import urlsplit

HEAD = re.compile(r"<head\b.*?</head>", re.S)
TAG = re.compile(r"<(?:link|meta)\b[^>]*>")
ATTR = re.compile(r"""([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
LOC = re.compile(r"<loc>([^<]*)</loc>")
LINK = re.compile(r'<xhtml:link rel="alternate" hreflang="[^"]*" href="([^"]*)"/>')


def head(page: Path) -> tuple[str, list[tuple[str, str]], bool]:
    """The canonical address of a page, its (language, address) links, and whether a search engine should have it."""
    m = HEAD.search(page.read_text(encoding="utf-8"))
    own, links, open_ = "", [], True
    for tag in TAG.findall(m.group(0) if m else ""):
        a = {k.lower(): unescape(v or w) for k, v, w in ATTR.findall(tag)}
        if a.get("rel") == "canonical":
            own = a.get("href", "")
        elif a.get("rel") == "alternate" and a.get("hreflang"):
            links.append((a["hreflang"], a.get("href", "")))
        elif a.get("name") == "robots" and "noindex" in a.get("content", "") or a.get("name") == "chemistry3-text":
            open_ = False
    return own, links, open_


def pages(public: Path) -> dict[str, list[tuple[str, str]]]:
    """The address of each page that belongs in the map, with its links to the languages that belong in it too."""
    out = {}
    for f in sorted(public.rglob("index.html")):
        rel = f.parent.relative_to(public).as_posix()
        own, links, open_ = head(f)
        if open_ and own and urlsplit(own).path == ("/" if rel == "." else f"/{rel}/"):
            out[own] = links
    for own, links in out.items():
        keep = [(lang, u) for lang, u in links if u in out]
        out[own] = keep if len({u for _, u in keep}) > 1 else []
    return out


def shell_dates(site: Path) -> dict[str, str]:
    """The date of the last commit of each page of shell/, by its path in the site; none in a shallow clone."""
    def git(*args: str) -> str:
        r = subprocess.run(["git", "-C", str(site), *args], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""

    if git("rev-parse", "--is-shallow-repository") != "false":
        return {}
    out = {}
    for f in (site / "shell").rglob("index.html"):
        rel = f.parent.relative_to(site / "shell").as_posix()
        out["/" if rel == "." else f"/{rel}/"] = git("log", "-1", "--format=%cs", "--", str(f))
    return out


def text(found: dict[str, list[tuple[str, str]]], dates: dict[str, str]) -> str:
    rows = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for own, links in found.items():
        date = dates.get(urlsplit(own).path, "")
        rows.append(f"<url><loc>{escape(own)}</loc>" + (f"<lastmod>{date}</lastmod>" if date else "")
                    + "".join(f'<xhtml:link rel="alternate" hreflang="{escape(lang)}" href="{escape(u)}"/>'
                              for lang, u in links) + "</url>")
    return "\n".join([*rows, "</urlset>", ""])


def faults(public: Path) -> list[str]:
    """What is wrong with sitemap.xml: a page that is missing, or one that the site does not have."""
    f, want = public / "sitemap.xml", set(pages(public))
    if not f.is_file():
        return ["sitemap.xml: the site has no site map"] if want else []
    body = f.read_text(encoding="utf-8")
    have = {unescape(u) for u in LOC.findall(body)}
    linked = {unescape(u) for u in LINK.findall(body)}
    return ([f"sitemap.xml: the page {u} is missing" for u in sorted(want - have)]
            + [f"sitemap.xml: it lists {u}, which is no page of the site" for u in sorted((have | linked) - want)])


def main() -> int:
    args = sys.argv[1:]
    site = Path(args.pop(args.index("--site") + 1)) if "--site" in args else None
    args = [a for a in args if a != "--site"]
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    public, dates = Path(args[0]), {}
    if site is not None:
        dates = shell_dates(site)
        known = site / "site" / "pages.json"
        if known.is_file():
            dates.update(json.loads(known.read_text(encoding="utf-8")))
    found = pages(public)
    (public / "sitemap.xml").write_text(text(found, dates), encoding="utf-8")
    dated = sum(1 for u in found if dates.get(urlsplit(u).path))
    print(f"sitemap.xml: {len(found)} pages, {dated} with a date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
