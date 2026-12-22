"""chb site: build, check and deploy the website of Chemistry 3.0 from a checkout of tamnd/chemistry3.

    chb site build  [--site DIR] [--check]   assemble DIR/public/ from shell/ and site/, render the math, check
    chb site check  [--site DIR]             check DIR/public/, and that the computed parts of shell/ are current
    chb site figures [--site DIR] [--browser chrome] [--fail]
                                             open each moving figure of DIR/public/ in a headless browser and use its
                                             sliders and buttons (livefigs.py)
    chb site gen    [--site DIR] [--check]   write the computed figures and tables into the pages of shell/
    chb site deploy [--site DIR] [--no-build] [--dry-run]
                                             build, check, pack (pack.py) and deploy DIR/public/ with wrangler
    chb site pages  [--site DIR] [--root HANDBOOK] [--out DIR] [--volume all] [--split auto] [--downloads auto]
                    [--lang all|en]          write the web reader of the handbook into DIR/site/read/ (reader.py), and
                                             of each active language into DIR/site/<folder>/read/
    chb site sync   [--site DIR] [--root HANDBOOK | --ref main] [--lang all|en] [--no-build]
                                             the handbook at a ref, its figures, the readers, site/version.json,
                                             then build --check, with each page marked with the build (stamp.py)

`chb publish` (chb/publish.py) runs the same functions: sync() after the fetch of gitsync.py, then deploy().

The site checkout holds only the static sources (shell/ and wrangler.jsonc). The tools are the files of site/ in
this repository (in an installed wheel, chb/assets/site/): build.sh, deploy.sh, gen.py, check_site.py, tex.mjs, the
package files of KaTeX, pack.py and worker.js. Each one also runs without chb, with the site folder as its argument.
Without --site the folder is $CHEMISTRY3_SITE, else the current folder.

The languages. English is at / and /read/. Each language of i18n/languages.yaml in the state active or released has
its reader under its `url` (/vi/read/ for Vietnamese), with the volumes that have at least one translated file. A
file with no translation is there in English, with a note; a page from a draft says that no reviewer has read it.
The translated pages have the URLs of English below the path of the language (the English reader decides which
chapters are on one page), each page links the same page in the other languages (hreflang, with English as
x-default) and in a list of the languages by their own names, and nothing sends a reader to a language by itself.
The home page of a language is shell/<folder>/index.html of the site; build.sh (with home.py) fills its shelf of
covers from site/<folder>/read/volumes.json, and the row of volumes to come from the English one.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

from . import livefigs
from .paths import asset


def tool(name: str) -> str:
    return asset("site", name)


def site_dir(arg: str) -> str:
    d = os.path.abspath(arg or os.environ.get("CHEMISTRY3_SITE") or ".")
    if not os.path.isdir(os.path.join(d, "shell")):
        raise SystemExit(f"chb: {d} has no shell/ folder; give the checkout of tamnd/chemistry3 with --site")
    return d


def public_dir(site: str) -> str:
    d = os.path.join(site, "public")
    if not os.path.isdir(d):
        raise SystemExit(f"chb: {d} does not exist; run chb site build first")
    return d


def run(cmd: list[str]) -> int:
    env = dict(os.environ, PYTHON=sys.executable)
    return subprocess.run(cmd, env=env).returncode


def build(site: str, check: bool = False, build_id: str = "", root: str = "") -> int:
    """Assemble public/ with build.sh; with build_id, mark with it the pages that the check after a deploy fetches
    (stamp.py); with check, run check()."""
    rc = run(["bash", tool("build.sh"), site])
    if rc:
        return rc
    if build_id:
        from . import publish, stamp
        paths = ["/", *publish.reader_paths(site)]
        n = stamp.mark_pages(os.path.join(site, "public"), build_id, paths)
        print(f"marked {n} pages with the build {build_id} ({', '.join(paths)}); the other pages keep their bytes",
              file=sys.stderr)
    return checks(site, root) if check else 0


def check(site: str, root: str = "") -> int:
    return checks(site, root)


def checks(site: str, root: str = "") -> int:
    """The checks of public/: the computed parts of shell/ are current (gen.py), the links, anchors and text rules
    (check_site.py), and the Content-Security-Policy of _headers allows what each page loads (csp.py)."""
    from . import csp
    public_dir(site)
    from concurrent.futures import ThreadPoolExecutor
    cache = os.path.join(os.path.dirname(csp.check_cache()), "pages.json")
    with ThreadPoolExecutor(2) as pool:                  # the two scripts run while the CSP check runs here
        a = pool.submit(run, [sys.executable, tool("gen.py"), "--check", site])
        b = pool.submit(run, [sys.executable, tool("check_site.py"), *(["--handbook", root] if root else []),
                              "--cache", cache, os.path.join(site, "public")])
        faults = csp.check_tree(os.path.join(site, "public"), cache=csp.check_cache())
        a, b = a.result(), b.result()
    for f in faults:
        print(f"csp: {f}")
    print(f"CSP: {len(faults)} faults", file=sys.stderr)
    return 1 if a or b or faults else 0


def gen(site: str, check_only: bool = False) -> int:
    return run([sys.executable, tool("gen.py"), *(["--check"] if check_only else []), site])


def pack(site: str) -> int:
    """Put the pages of each chapter of the reader in public/ into one pack (site/pack.py) when CHB_PACK=1 and the
    wrangler.jsonc of the site names a Worker; the default is no pack. It fails when a deploy would make a page load
    run the Worker (run_worker_first, or packed pages with no CHB_PACK=1). deploy.sh does it too, before wrangler."""
    return run([sys.executable, tool("pack.py"), os.path.join(site, "public")])


def pack_module():
    """site/pack.py as a module: read() and index() of a pack."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("chb_site_pack", tool("pack.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def deploy(site: str, no_build: bool = False, dry_run: bool = False) -> int:
    """Deploy public/ with wrangler (deploy.sh). With dry_run, wrangler checks the settings and uploads nothing."""
    return run(["bash", tool("deploy.sh"), *(["--no-build"] if no_build else []), *(["--dry-run"] if dry_run else []),
                site])


HANDBOOK = "https://github.com/tamnd/chemistry3-handbook"


def handbook(arg: str, ref: str) -> str:
    """The handbook: the folder given, else a clone of tamnd/chemistry3-handbook at the ref in ~/.cache/chb/handbook."""
    if arg:
        return os.path.abspath(arg)
    from . import gitsync
    d = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "chb", "handbook")
    # The clone belongs to chb, and `chb figs` redraws the pictures in it, so a checkout drops what changed.
    try:
        gitsync.fetch_clean(HANDBOOK, d, ref)
    except gitsync.GitError as e:
        raise SystemExit(f"chb: {e}") from e
    return d


def site_languages(root: str, which: str = "all") -> list:
    """The languages of the site besides English: those in the state active or released, unless `which` is en."""
    from . import languages

    if which == "en":
        return []
    out = [x for x in languages.load(root)[1:] if x.state in ("active", "released")]
    if which != "all":
        want = {t.strip().lower() for t in which.split(",")}
        out = [x for x in out if x.tag.lower() in want or x.folder in want]
    return out


def pages(args, site: str) -> int:
    from .__main__ import find_root
    root = handbook(args.root, args.ref) if args.cmd_action == "sync" else find_root(args.root)
    return write_pages(root, site, volume=getattr(args, "volume", "all"), split=getattr(args, "split", "auto"),
                       downloads=getattr(args, "downloads", "auto"), out=getattr(args, "out", ""),
                       layout=getattr(args, "layout", ""), draw=args.cmd_action == "sync",
                       lang=getattr(args, "lang", "all"))


def sync(site: str, root: str, volume: str = "all", split: str = "auto", downloads: str = "auto",
         build_site: bool = True, data: dict | None = None, lang: str = "all") -> int:
    """The steps of `chb site sync` after the fetch, which `chb publish` runs too: the figures and the reader of
    the handbook in `root`, site/version.json, then the build of public/ with the pages marked, and its checks."""
    from . import stamp
    rc = write_pages(root, site, volume=volume, split=split, downloads=downloads, draw=True, lang=lang)
    if rc or not build_site:
        return rc
    hb = _head(root)
    data = data or stamp.info(hb, _head(site), stamp.release_ref(root, hb) if hb else "")
    stamp.write_version(site, data)
    return build(site, check=True, build_id=data["build"], root=root)


def _head(folder: str) -> str:
    r = subprocess.run(["git", "-C", folder, "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def write_pages(root: str, site: str, volume: str = "all", split: str = "auto", downloads: str = "auto",
                out: str = "", layout: str = "", draw: bool = False, lang: str = "all") -> int:
    """Write the web reader of the handbook in `root` into <site>/site/read/ (or `out`), and the reader of each other
    language of the site into <site>/site/<folder>/read/. With draw, first draw the figures of all volumes, in English
    and with the labels of each language (the cache keeps those that did not change)."""
    from . import languages, reader
    from .book import Book
    if not os.path.isdir(os.path.join(root, "content")):
        raise SystemExit(f"chb: {root} has no content/ folder; give the handbook with --root")
    langs = site_languages(root, lang)
    if draw:
        from . import figs
        drawn, failed = figs.run(root, "all")
        print(f"{drawn} figures drawn, {len(failed)} failed", file=sys.stderr)
        for x in langs:
            drawn, failed = figs.run(root, "all", lang=x.tag)
            print(f"{drawn} figures drawn with the labels of {x.tag}, {len(failed)} failed", file=sys.stderr)
    dates: dict[str, str] | None = None if out else {}         # for the site map (site/sitemap.py)
    files = {} if out else text_dates(root)
    out = os.path.abspath(out) if out else os.path.join(site, "site", "read")
    layout = layout or os.path.join(site, "shell", "layout", "page.html")
    want = None if volume == "all" else {c.strip() for c in volume.split(",")}
    book = Book(root)
    others = []
    for x in langs:
        tb = Book(root, x.tag)
        codes = {v.code for v in tb.volumes if (v.chapters or v.planned) and (want is None or v.code in want)
                 and v.translation.get("total", 0) > v.translation.get("missing", 0)}
        if codes:
            others.append((x, tb, codes))
    english = languages.load(root)[0]
    alts = [reader.Alt(english.tag, english.name, "/read/", "/")] + [
        reader.Alt(x.tag, x.name, f"{x.url}read/", x.url, codes) for x, _, codes in others]
    kw = {"split_mode": split, "downloads": downloads, "alts": alts if others else None}
    bad = False
    try:
        webs, faults = reader.run(book, out, layout, volumes=volume, **kw)
        bad = report(webs, faults) or bad
        if dates is not None:
            dates.update(page_dates(webs, files, "/read/"))
        splits = {w.volume.code: w.splits for w in webs}
        outs = {english.tag: out}
        for x, tb, codes in others:
            lout = os.path.join(os.path.dirname(out), x.url.strip("/"), "read")
            webs, faults = reader.run(tb, lout, layout, volumes=",".join(sorted(codes)), prefix=f"{x.url}read/",
                                      home=x.url, splits=splits, shared=(out, "/read/"), **kw)
            bad = report(webs, faults, x.tag) or bad
            if dates is not None:
                dates.update(page_dates(webs, files, f"{x.url}read/"))
            outs[x.tag] = lout
        if others:
            n = reader.fix_alternates(alts, outs)
            if n:
                print(f"{n} pages link the home page of a language that has no such page", file=sys.stderr)
        if dates is not None:
            known = os.path.join(site, "site", "pages.json")
            if volume != "all" and os.path.isfile(known):      # the other volumes keep their pages
                with open(known, encoding="utf-8") as f:
                    dates = {**json.load(f), **dates}
            with open(known, "w", encoding="utf-8") as f:
                json.dump(dates, f, indent=0, sort_keys=True)
    except reader.Fault as e:
        print(f"chb: {e}", file=sys.stderr)
        return 1
    return 1 if bad else 0


def text_dates(root: str) -> dict[str, str]:
    """The date of the last commit of each file of content/ and i18n/ of the handbook, by its path; empty for a folder
    that is no checkout, and for a shallow clone, whose only commit would date each file."""
    def git(*args: str) -> str:
        r = subprocess.run(["git", "-C", root, "-c", "core.quotePath=false", *args], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else ""

    if git("rev-parse", "--is-shallow-repository").strip() != "false":
        return {}
    out: dict[str, str] = {}
    date = ""
    for line in git("log", "--format=%x00%cs", "--name-only", "--relative", "--", "content", "i18n").splitlines():
        if line.startswith("\0"):
            date = line[1:]
        elif line:
            out.setdefault(line, date)
    return out


def page_dates(webs, files: dict[str, str], shelf: str) -> dict[str, str]:
    """The date of the last change of the text of each page of a reader, by its path. The page of a volume and the
    list of the volumes (`shelf`) have the newest date of their pages. A page that chb makes from other pages, as the
    answers, has none."""
    out: dict[str, str] = {}
    for w in webs:
        for p in w.pages:
            date = max((files.get(x.source, "") for x in p.parts), default="")
            if date:
                out[p.url] = date
        dates = [out[p.url] for p in w.pages if p.url in out]
        if dates:
            out[w.url] = max(dates)
            out[shelf] = max(out.get(shelf, ""), out[w.url])
    return out


def report(webs, faults, tag: str = "") -> bool:
    """Print what the reader wrote; give back True when it has faults (warnings are not faults)."""
    who = f"{tag}: " if tag else ""
    for w in webs:
        how = [f"{len(w.inline)} in the page"] if w.inline else []
        how += [f"{len(w.shared)} the same as in English, linked there"] if w.shared else []
        how_text = f" ({', '.join(how)})" if how else ""
        print(f"{who}{w.volume.code} {w.volume.title}: {len(w.pages) + 1} pages, {len(w.figures)} figures{how_text}, "
              f"{w.url}", file=sys.stderr)
    if not webs:
        print(f"{who}no volume has a written chapter; the reader lists none", file=sys.stderr)
    for f in faults:
        print(f"{who}{f}", file=sys.stderr)
    return any(not f.startswith("warning:") for f in faults)


def add_parser(sub, common) -> None:
    s = sub.add_parser("site", parents=[common], help="build, check and deploy the website (tamnd/chemistry3)")
    acts = s.add_subparsers(dest="action", required=True)
    site = {"default": "", "help": "the checkout of tamnd/chemistry3 (default: $CHEMISTRY3_SITE, else the current "
                                   "folder)"}
    strict = {"action": "store_true", "help": "stop when this chb is not the release that EDITION of the handbook pins "
              "(also when CI is set)"}
    b = acts.add_parser("build", help="assemble public/, render the math with KaTeX")
    b.add_argument("--site", **site)
    b.add_argument("--strict", **strict)
    b.add_argument("--check", action="store_true", help="then check the output")
    c = acts.add_parser("check", help="check public/ as it is")
    c.add_argument("--site", **site)
    f = acts.add_parser("figures", help="use each moving figure of public/ in a headless browser (needs playwright)")
    f.add_argument("--site", **site)
    f.add_argument("--browser", choices=livefigs.BROWSERS, default="chrome")
    f.add_argument("--only", default="", help="only the moving figure with this name")
    f.add_argument("--jobs", type=int, default=4, help="pages at the same time (default 4)")
    f.add_argument("--json", default="", help="also write the figures that ran and the faults to this file")
    f.add_argument("--summary", default="", help="add the list as Markdown to this file ($GITHUB_STEP_SUMMARY)")
    f.add_argument("--sheet", default="", help="write one HTML page with small pictures of each figure to this file")
    f.add_argument("--fail", action="store_true", help="exit with 1 when there is a fault")
    g = acts.add_parser("gen", help="write the computed figures and tables of the pages of shell/")
    g.add_argument("--site", **site)
    g.add_argument("--check", action="store_true", help="fail when a computed part of shell/ is not current")
    d = acts.add_parser("deploy", help="build, check and deploy with wrangler")
    d.add_argument("--site", **site)
    d.add_argument("--no-build", action="store_true", help="deploy public/ as it is")
    d.add_argument("--dry-run", action="store_true", help="let wrangler check the settings, and upload nothing")
    p = acts.add_parser("pages", parents=[common], help="write the web reader of the handbook into site/read/")
    p.add_argument("--site", **site)
    p.add_argument("--strict", **strict)
    p.add_argument("--out", default="", help="the output folder (default <site>/site/read)")
    p.add_argument("--layout", default="", help="the page template (default <site>/shell/layout/page.html)")
    p.add_argument("--volume", default="all")
    p.add_argument("--split", choices=("auto", "section", "chapter"), default="auto",
                   help="a page for each section, for each chapter, or by the length of the sections")
    p.add_argument("--downloads", choices=("auto", "yes", "no"), default="auto",
                   help="link the PDF and EPUB of the latest release: when it has them, always, or never")
    p.add_argument("--lang", default="all",
                   help="all: English and each active language (default); en: English only; or a list of tags")
    y = acts.add_parser("sync", parents=[common], help="the handbook at a ref, its figures and the reader, then build")
    y.add_argument("--site", **site)
    y.add_argument("--strict", **strict)
    y.add_argument("--ref", default="main", help="the branch, tag or commit of chemistry3-handbook (default main)")
    y.add_argument("--volume", default="all")
    y.add_argument("--split", choices=("auto", "section", "chapter"), default="auto")
    y.add_argument("--downloads", choices=("auto", "yes", "no"), default="auto")
    y.add_argument("--lang", default="all",
                   help="all: English and each active language (default); en: English only; or a list of tags")
    y.add_argument("--no-build", action="store_true", help="write the pages only")


def cmd_site(args) -> int:
    from .__main__ import edition_guard, find_root, in_ci
    site = site_dir(args.site)
    if args.action == "figures":
        return livefigs.command(public_dir(site), args.browser, args.only, args.jobs, args.json, args.summary,
                                args.sheet, args.fail)
    args.root = getattr(args, "root", "")
    args.cmd_action = args.action
    strict = getattr(args, "strict", False) or in_ci()
    if args.action in ("build", "pages"):
        edition_guard(find_root(args.root), strict)
    if args.action == "pages":
        return pages(args, site)
    if args.action == "sync":
        root = handbook(args.root, args.ref)
        edition_guard(root, strict)
        return sync(site, root, volume=args.volume, split=args.split, downloads=args.downloads,
                    build_site=not args.no_build, lang=args.lang)
    if args.action == "build":
        return build(site, args.check, root=args.root)
    if args.action == "check":
        return check(site, args.root)
    if args.action == "gen":
        return gen(site, args.check)
    if not args.no_build and (rc := build(site, check=True, root=args.root)):
        return rc
    return deploy(site, no_build=True, dry_run=args.dry_run)
