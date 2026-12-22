"""Tests of chb site: the tools are in the package, the folder of the site is checked, and gen runs on a site.

    uv run pytest tests/test_website.py
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from types import SimpleNamespace

import pytest

from chb import website
from chb.__main__ import main


def test_the_tools_are_there():
    for name in ("build.sh", "deploy.sh", "publish.sh", "gen.py", "check_site.py", "tex.mjs", "package.json",
                 "package-lock.json", "sitemap.py"):
        assert os.path.isfile(website.tool(name)), name


def test_a_folder_without_shell_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="no shell/ folder"):
        main(["site", "check", "--site", str(tmp_path)])
    assert main(["site", "nothing"]) == 2


def test_gen_writes_the_marked_parts(tmp_path, capsys):
    shell = tmp_path / "shell"
    shell.mkdir()
    (shell / "about").mkdir()
    (shell / "map").mkdir()
    (shell / "layout").mkdir()

    def marked(*names):
        return "".join(f"<!-- gen:{n} -->old<!-- /gen:{n} -->\n" for n in names)
    # the parts may be on any page of the shell; a template of the builder is left alone
    figures = ("fade", "fade-readout", "titration", "titration-readout")
    (shell / "about" / "index.html").write_text(marked(*figures, *(f"{n}-vi" for n in figures[:3])))
    (shell / "map" / "index.html").write_text(marked("shelf-map", "shelf-map-vi"))
    (shell / "layout" / "page.html").write_text(marked("titration-readout-vi"))
    assert main(["site", "gen", "--site", str(tmp_path)]) == 1          # titration-readout-vi is on no page
    assert main(["site", "gen", "--check", "--site", str(tmp_path)]) == 1
    (shell / "index.html").write_text(marked("titration-readout-vi"))
    assert main(["site", "gen", "--check", "--site", str(tmp_path)]) == 1
    assert main(["site", "gen", "--site", str(tmp_path)]) == 0
    assert main(["site", "gen", "--check", "--site", str(tmp_path)]) == 0
    for page in ("index.html", "about/index.html", "map/index.html"):
        assert "-->old<!--" not in (shell / page).read_text()
    assert "-->old<!--" in (shell / "layout" / "page.html").read_text()


def test_publish_runs_from_a_copy(tmp_path):
    """site/publish.sh runs chb from a copy of the committed files, so a checkout that moves to another release
    during a publish does not mix two versions (the handbook deploy of 2026-12-15 stopped with "no message
    'site.download'": the Python of 0.2.8 read the strings.yaml of 0.2.9). The copy is gone at the end."""
    import shutil
    import subprocess
    repo = os.path.dirname(os.path.dirname(website.tool("publish.sh")))
    if not (shutil.which("uv") and shutil.which("git") and os.path.isdir(os.path.join(repo, ".git"))):
        pytest.skip("needs uv and a git checkout")
    env = {**os.environ, "TMPDIR": str(tmp_path)}
    r = subprocess.run(["bash", website.tool("publish.sh"), "--help"], capture_output=True, text=True, env=env)
    assert r.returncode == 0 and "usage: chb publish" in r.stdout
    assert f"copied to {tmp_path}/chb-publish." in r.stderr
    assert not [n for n in os.listdir(tmp_path) if n.startswith("chb-publish.")]


def test_the_check_of_the_site_reads_the_ids_of_its_own_pages_only(tmp_path):
    """A fragment of a link to another site is not an id of the page that has the link."""
    page = ('<!doctype html><html lang="en"><head><title>T</title></head><body><main id="top">'
            '<a href="https://example.org/#/g/game">a game</a> <a href="#top">top</a> {}</main></body></html>')
    (tmp_path / "index.html").write_text(page.format(""), encoding="utf-8")
    run = [sys.executable, website.tool("check_site.py"), str(tmp_path)]
    out = subprocess.run(run, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout
    (tmp_path / "index.html").write_text(page.format('<a href="#nothing">no</a>'), encoding="utf-8")
    out = subprocess.run(run, capture_output=True, text=True)
    assert out.returncode == 1 and "the link #nothing names no id of its page" in out.stdout


def test_the_check_of_the_site_refuses_style_attributes_and_leaves_the_words_of_the_reader_to_chb_check(tmp_path):
    """A style attribute outside KaTeX is a fault, also one that only sets a colour (the covers and the spines take
    their colours from classes). The banned words are faults on the pages of the site, but not on the pages of the
    reader: their text is the text of the handbook, which `chb check` checks. v0.1.9 stopped after the build of all
    the books on 132 style attributes and on "alone" in two titles of pitfalls."""
    page = ('<!doctype html><html lang="en"><head><title>T</title></head><body><main>{}</main></body></html>')
    run = [sys.executable, website.tool("check_site.py"), str(tmp_path)]

    def check(rel: str, body: str) -> subprocess.CompletedProcess:
        for f in tmp_path.rglob("*.html"):
            f.unlink()
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(page.format(body), encoding="utf-8")
        return subprocess.run(run, capture_output=True, text=True)

    assert check("index.html", '<span class="cover shelf-S cloth-S1">S1</span>').returncode == 0
    out = check("index.html", '<span class="cover" style="--cloth:#873222">S1</span>')
    assert out.returncode == 1 and "style attribute on <span>" in out.stdout
    out = check("read/s1/index.html", '<li class="spine" style="--cloth:#0A403D">A1</li>')
    assert out.returncode == 1 and "style attribute on <li>" in out.stdout
    pitfall = "<p>Pitfall (Each one alone is not both together)</p>"
    out = check("index.html", pitfall)
    assert out.returncode == 1 and "banned word 'alone'" in out.stdout
    assert check("read/s2/coins/index.html", pitfall).returncode == 0
    assert check("vi/read/s2/coins/index.html", pitfall).returncode == 0
    assert check("vi/index.html", pitfall).returncode == 1


def test_the_links_into_the_book_are_checked_only_when_the_book_is_here(tmp_path):
    """The CI of tamnd/chemistry3 builds the site with no page of the book, so it cannot know the links into it."""
    pub = tmp_path / "public"
    pub.mkdir()
    page = '<!doctype html><html lang="en"><head><title>T</title></head><body><main>{}</main></body></html>'
    run = [sys.executable, website.tool("check_site.py"), str(pub)]
    links = ('<p id="a"><a href="/read/p2/rate/#der-half">A</a> <a href="/vi/read/p2/rate/">B</a></p>')
    (pub / "index.html").write_text(page.format(links), encoding="utf-8")
    out = subprocess.run(run, capture_output=True, text=True)
    assert out.returncode == 0 and "2 links into the book were not checked, the book is not here" in out.stdout
    (pub / "index.html").write_text(page.format(links + '<a href="/about/">C</a>'), encoding="utf-8")
    out = subprocess.run(run, capture_output=True, text=True)
    assert out.returncode == 1 and "broken link /about/" in out.stdout and "broken link /read" not in out.stdout
    (pub / "index.html").write_text(page.format(links), encoding="utf-8")
    (pub / "read" / "p2" / "rate").mkdir(parents=True)
    (pub / "read" / "p2" / "rate" / "index.html").write_text(page.format("<p>Rate</p>"), encoding="utf-8")
    out = subprocess.run(run, capture_output=True, text=True)
    assert out.returncode == 1 and "were not checked" not in out.stdout
    assert "broken link /vi/read/p2/rate/" in out.stdout and "#der-half names no id" in out.stdout


def test_the_check_of_the_site_reads_the_banned_list_of_chb_check(tmp_path):
    """One banned list: the check of the site takes the words of W002, from style/banned.yaml of the handbook when
    it has one (--handbook or $CHB_ROOT), else from the list of chb. A word that only one of the two checks knew was
    first seen at the release."""
    from chb import prose
    hb = tmp_path / "hb"
    (hb / "style").mkdir(parents=True)
    (hb / "style" / "banned.yaml").write_text(
        "entries:\n  - {phrase: frobnicate, group: test}\n  - {phrase: deep, group: hype, context: as praise}\n",
        encoding="utf-8")
    pub = tmp_path / "public"
    pub.mkdir()
    page = '<!doctype html><html lang="en"><head><title>T</title></head><body><main>{}</main></body></html>'
    (pub / "index.html").write_text(page.format("<p>We frobnicate the deep sums alone.</p>"), encoding="utf-8")
    run = [sys.executable, website.tool("check_site.py")]
    out = subprocess.run([*run, "--handbook", str(hb), str(pub)], capture_output=True, text=True)
    assert out.returncode == 1 and "banned word 'frobnicate'" in out.stdout
    assert "'deep'" not in out.stdout and "'alone'" not in out.stdout     # W006 is left to the second reading
    out = subprocess.run([*run, str(pub)], capture_output=True, text=True, env={**os.environ, "CHB_ROOT": ""})
    assert out.returncode == 1 and "banned word 'alone'" in out.stdout and "frobnicate" not in out.stdout
    md = "# T\n\nWe frobnicate the sums.\n\n::: pitfall pit:x (Each one alone is not both)\nText.\n:::\n"
    words = prose.load_words(str(hb))
    assert [f.code for f in prose.check(md, words)].count("W002") == 1
    assert "W002" in [f.code for f in prose.check(md, prose.load_words(""))]


def test_each_link_to_a_style_sheet_or_a_script_carries_the_hash_of_its_file(tmp_path):
    """The build gives each link to a .css or .js file the hash of the file (fingerprint.py), in place of the ?v=7
    that was set by hand, so that a browser fetches a changed file at once. The check of the site refuses a link
    without the hash, as one that a later change of the file left behind."""
    pub = tmp_path / "public"
    (pub / "css").mkdir(parents=True)
    (pub / "js").mkdir()
    (pub / "read").mkdir()
    (pub / "css" / "chemistry3.css").write_text("body { color: #111; }\n", encoding="utf-8")
    (pub / "js" / "theme.js").write_text("// theme\n", encoding="utf-8")
    (pub / "read" / "covers-5eff3f95.css").write_text(".cloth-A1 { --cloth: #123456; }\n", encoding="utf-8")
    head = ('<link rel="stylesheet" href="/css/chemistry3.css?v=7">'
            '<link rel="stylesheet" href="../read/covers-5eff3f95.css">'
            '<script src="/js/theme.js" defer></script><link rel="stylesheet" href="https://example.org/x.css">')
    page = f'<!doctype html><html lang="en"><head><title>T</title>{head}</head><body><main>Text</main></body></html>'
    (pub / "about").mkdir()
    (pub / "about" / "index.html").write_text(page, encoding="utf-8")
    check = [sys.executable, website.tool("check_site.py"), str(pub)]
    out = subprocess.run(check, capture_output=True, text=True)
    assert out.returncode == 1 and "the link /css/chemistry3.css?v=7 does not carry the hash" in out.stdout
    assert "/js/theme.js does not carry" in out.stdout and "covers" not in out.stdout
    fp = [sys.executable, website.tool("fingerprint.py"), str(pub)]
    assert subprocess.run(fp, capture_output=True, text=True).returncode == 0
    html = (pub / "about" / "index.html").read_text(encoding="utf-8")

    h = hashlib.sha256((pub / "css" / "chemistry3.css").read_bytes()).hexdigest()[:10]
    assert f'href="/css/chemistry3.css?v={h}"' in html and "?v=7\"" not in html
    assert 'href="../read/covers-5eff3f95.css"' in html and 'href="https://example.org/x.css"' in html
    assert 'src="/js/theme.js?v=' in html
    assert subprocess.run(check, capture_output=True, text=True).returncode == 0
    (pub / "css" / "chemistry3.css").write_text("body { color: #222; }\n", encoding="utf-8")
    out = subprocess.run(check, capture_output=True, text=True)
    assert out.returncode == 1 and f"/css/chemistry3.css?v={h} does not carry the hash" in out.stdout
    subprocess.run(fp, check=True, capture_output=True)
    assert f"chemistry3.css?v={h}" not in (pub / "about" / "index.html").read_text(encoding="utf-8")


def test_the_check_of_the_site_reads_again_only_the_pages_that_changed(tmp_path):
    """With --cache, a page whose bytes are the same as at the last check is not parsed again. The mark of the build
    (stamp.py) and the hashes in the links (fingerprint.py) do not make a page new, but a link that does not carry
    the hash of its file is a fault on each run."""
    pub = tmp_path / "public"
    (pub / "css").mkdir(parents=True)
    (pub / "css" / "chemistry3.css").write_text("body { color: #111; }\n", encoding="utf-8")
    page = ('<!doctype html><html lang="en"><head><meta name="chemistry3-build" content="{b}"><title>T</title>'
            '<link rel="stylesheet" href="/css/chemistry3.css"></head><body><main id="top">{t}</main></body></html>')
    (pub / "index.html").write_text(page.format(b="1", t="One"), encoding="utf-8")
    (pub / "two.html").write_text(page.format(b="1", t='<a href="/#top">top</a>'), encoding="utf-8")
    fp = [sys.executable, website.tool("fingerprint.py"), str(pub)]
    check = [sys.executable, website.tool("check_site.py"), "--cache", str(tmp_path / "c" / "pages.json"), str(pub)]
    subprocess.run(fp, check=True, capture_output=True)
    out = subprocess.run(check, capture_output=True, text=True)
    assert out.returncode == 0 and "(2 read, 0 unchanged" in out.stdout, out.stdout
    for name in ("index.html", "two.html"):                         # a new build: only the mark changes
        f = pub / name
        f.write_text(f.read_text(encoding="utf-8").replace('content="1"', 'content="2"'), encoding="utf-8")
    out = subprocess.run(check, capture_output=True, text=True)
    assert out.returncode == 0 and "(0 read, 2 unchanged" in out.stdout, out.stdout
    (pub / "css" / "chemistry3.css").write_text("body { color: #222; }\n", encoding="utf-8")
    out = subprocess.run(check, capture_output=True, text=True)    # the old hash is still found
    assert out.returncode == 1 and out.stdout.count("does not carry the hash") == 2, out.stdout
    subprocess.run(fp, check=True, capture_output=True)
    out = subprocess.run(check, capture_output=True, text=True)
    assert out.returncode == 0 and "(0 read, 2 unchanged" in out.stdout, out.stdout
    (pub / "index.html").write_text(page.format(b="2", t="One").replace("top", "up"), encoding="utf-8")
    subprocess.run(fp, check=True, capture_output=True)
    out = subprocess.run(check, capture_output=True, text=True)    # the id that two.html names is gone
    assert out.returncode == 1 and "two.html: the link /#top names no id of its page" in out.stdout
    assert "(1 read, 1 unchanged" in out.stdout


def test_the_csp_check_keeps_what_each_page_loads(tmp_path):
    """csp.check_tree with a cache parses only the pages that changed, and still judges each page by _headers."""
    from chb import csp
    pub = tmp_path / "public"
    pub.mkdir()
    (pub / "_headers").write_text("/*\n  Content-Security-Policy: default-src 'self'\n", encoding="utf-8")
    page = '<!doctype html><html><head><meta name="chemistry3-build" content="{}"></head><body>{}</body></html>'
    (pub / "index.html").write_text(page.format("1", '<img src="/a.png">'), encoding="utf-8")
    cache = str(tmp_path / "csp.json")
    assert csp.check_tree(str(pub), cache=cache) == []
    (pub / "index.html").write_text(page.format("2", '<img src="/a.png">'), encoding="utf-8")
    assert csp.check_tree(str(pub), cache=cache) == []
    (pub / "index.html").write_text(page.format("2", '<img src="https://example.org/a.png">'), encoding="utf-8")
    assert csp.check_tree(str(pub), cache=cache) != []
    (pub / "_headers").write_text("/*\n  Content-Security-Policy: default-src 'self' https://example.org\n",
                                  encoding="utf-8")
    assert csp.check_tree(str(pub), cache=cache) == []


HOST = "https://chemistry3.example"


def _site(public, urls: dict[str, tuple[list[str], str]]):
    """Write pages with a canonical link, links to languages and more lines of the head."""
    for url, (langs, more) in urls.items():
        d = public / url.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        alt = "".join(f'<link rel="alternate" hreflang="{x}" href="{HOST}{u}">' for x, u in
                      (("vi" if u.startswith("/vi/") else "en", u) for u in langs))
        own = "" if "canonical" in more else f'<link rel="canonical" href="{HOST}{url}">'
        (d / "index.html").write_text(f'<!doctype html><html lang="en"><head><title>T</title>{own}{alt}{more}</head>'
                                      '<body><main>x</main></body></html>', encoding="utf-8")


def _sitemap(*args) -> str:
    r = subprocess.run([sys.executable, website.tool("sitemap.py"), *map(str, args)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_the_site_map_lists_each_page_of_each_language_with_its_date(tmp_path):
    """The hand-written map had six pages and no page of the reader."""
    public, both = tmp_path / "public", ["/read/s1/", "/vi/read/s1/"]
    english = ["/read/s1/a/", "/vi/read/s1/a/"]
    _site(public, {"/read/s1/": (both, ""), "/vi/read/s1/": (both, ""), "/read/s1/a/": (english, ""),
                   "/vi/read/s1/a/": (english, '<meta name="chemistry3-text" content="en">'),
                   "/draft/": ([], '<meta name="robots" content="noindex">'),
                   "/copy/": ([], f'<link rel="canonical" href="{HOST}/read/s1/">')})
    (public / "404.html").write_text("<html></html>", encoding="utf-8")
    (tmp_path / "site").mkdir()
    (tmp_path / "site" / "pages.json").write_text(json.dumps({"/read/s1/": "2026-12-01"}), encoding="utf-8")
    assert "3 pages, 1 with a date" in _sitemap(public, "--site", tmp_path)
    links = (f'<xhtml:link rel="alternate" hreflang="en" href="{HOST}/read/s1/"/>'
             f'<xhtml:link rel="alternate" hreflang="vi" href="{HOST}/vi/read/s1/"/>')
    rows = (public / "sitemap.xml").read_text(encoding="utf-8").splitlines()[2:-1]
    assert rows == [f"<url><loc>{HOST}/read/s1/a/</loc></url>",
                    f"<url><loc>{HOST}/read/s1/</loc><lastmod>2026-12-01</lastmod>{links}</url>",
                    f"<url><loc>{HOST}/vi/read/s1/</loc>{links}</url>"]


def test_the_check_of_the_site_compares_the_site_map_with_the_pages(tmp_path):
    import shutil
    check = [sys.executable, website.tool("check_site.py"), str(tmp_path)]
    _site(tmp_path, {"/one/": ([], ""), "/two/": ([], "")})
    out = subprocess.run(check, capture_output=True, text=True)
    assert out.returncode == 1 and "sitemap.xml: the site has no site map" in out.stdout
    _sitemap(tmp_path)
    out = subprocess.run(check, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout
    shutil.rmtree(tmp_path / "two")
    _site(tmp_path, {"/three/": ([], "")})
    out = subprocess.run(check, capture_output=True, text=True)
    assert out.returncode == 1 and f"sitemap.xml: the page {HOST}/three/ is missing" in out.stdout
    assert f"sitemap.xml: it lists {HOST}/two/, which is no page of the site" in out.stdout


def test_the_dates_of_the_pages_come_from_the_history_of_their_text(tmp_path):
    """A page has the date of the newest of its files, and a volume that of its newest page. A shallow clone knows no
    dates, because its one commit would date each file."""
    book, env = tmp_path / "book", dict(os.environ)

    def git(*args, cwd=book, day="2026-12-01"):
        env.update(GIT_AUTHOR_DATE=f"{day}T12:00:00Z", GIT_COMMITTER_DATE=f"{day}T12:00:00Z")
        subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.org", *args], cwd=cwd, env=env,
                       check=True, capture_output=True)

    a, b, vi = "content/S1/a.md", "content/S1/b.md", "i18n/vi/content/S1/a.md"
    for f in (a, b, vi):
        (book / f).parent.mkdir(parents=True, exist_ok=True)
        (book / f).write_text("one\n", encoding="utf-8")
    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "one")
    (book / b).write_text("two\n", encoding="utf-8")
    git("commit", "-qam", "two", day="2026-12-05")
    dates = website.text_dates(str(book))
    assert dates == {a: "2026-12-01", b: "2026-12-05", vi: "2026-12-01"}

    def page(url, *files):
        return SimpleNamespace(url=url, parts=[SimpleNamespace(source=f) for f in files])
    web = SimpleNamespace(url="/read/s1/", pages=[page("/read/s1/a/", a), page("/read/s1/ab/", a, b),
                                                  page("/read/s1/answers/")])
    assert website.page_dates([web], dates, "/read/") == {
        "/read/": "2026-12-05", "/read/s1/": "2026-12-05", "/read/s1/a/": "2026-12-01", "/read/s1/ab/": "2026-12-05"}
    git("clone", "-q", "--depth", "1", f"file://{book}", str(tmp_path / "shallow"), cwd=tmp_path)
    assert website.text_dates(str(tmp_path / "shallow")) == {}
    assert website.text_dates(str(tmp_path)) == {}
