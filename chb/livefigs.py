"""chb site figures: open each moving figure of the built website in a browser, and use it as a reader does.

    chb site figures [--site DIR] [--browser chrome] [--only NAME] [--jobs 4] [--json FILE] [--summary FILE]
                     [--sheet FILE] [--fail]

`chb check` runs the models of the moving figures in Node (interactive.py). It does not see the page: a script that the
Content-Security-Policy stops, a label that the picture cuts off, a slider that moves nothing. This command serves
public/ on this computer, with the policy of its _headers, and opens each page with a <figure data-figure=...> in a
headless browser: the figures with sliders, the molecules and orbitals that turn, and the simulations with a
WebAssembly bundle. In each figure it

- waits until the figure starts;
- moves each slider to its low end and its high end with the keyboard, and to its middle, with the others at the start;
- puts all the sliders at their ends together, each pair of ends for up to four sliders;
- turns a picture that follows the pointer, and presses each button.

After each step it looks at the figure. The faults:

- start: the figure does not start, so the reader has only the still picture, or nothing;
- console: an error in the console, an exception, or a file that does not load;
- number: NaN, Infinity or undefined in a visible text or in a value of the picture, or a {key} that nothing filled;
- label: a label of the picture that lies outside it, so that the reader sees a part of it or nothing;
- empty: a picture with nothing in it that the reader can see;
- still: a slider or the pointer that does not change the picture, also with the other sliders in other places;
- button: a button that does nothing, or a Reset that does not bring the start picture back;
- control: a slider that the keyboard does not reach.

Each figure runs in English and in Vietnamese. A figure whose page is not in the Vietnamese reader yet runs on the
English page with the language of the page changed, so that its Vietnamese labels are looked at before the page comes.

It needs the package playwright (the extra `browser` of chb) and the browser: `chrome` is the Chrome of the computer,
and `playwright install --with-deps firefox webkit` brings the two others. --sheet writes one HTML page with small
pictures of each figure as it is at the start and with all its sliders at the low ends and at the high ends, the figures
with a fault first, so that a person can look at all of them. With no --fail the faults are a list and the
exit code is 0.
"""

from __future__ import annotations

import asyncio
import base64
import html
import json
import os
import re
import sys
import threading
from collections import Counter
from dataclasses import dataclass, field
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from . import csp

LANGS = ("en", "vi")
AS = "chb-lang"             # ?chb-lang=vi asks the server for a page in another language than its own
KINDS = ("start", "console", "number", "label", "empty", "still", "button", "control")
HAS_FIGURE = re.compile(r"<figure\b[^>]*\sdata-figure=", re.I)
BROWSERS = ("chrome", "chromium", "firefox", "webkit")
SHOT = 420                  # the width of a picture on the sheet, in pixels

# What the browser does in the page. Each function takes the place of the figure among the moving figures of the page.
PROBE = r"""() => {
  const figs = () => Array.from(document.querySelectorAll("figure[data-figure]"));
  const inputs = (f) => Array.from(f.querySelectorAll(".fig-controls input[data-key]"));
  const hash = (s) => {
    let a = 5381, b = 52711;
    for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); a = (a * 33) ^ c; b = (b * 31) ^ c; }
    return (a >>> 0) + "." + (b >>> 0) + "." + s.length;
  };
  const BAD = /(?<![\w-])(NaN|-?Infinity|undefined)(?![\w-])|\[object /;
  const MARK = /<\/?(?:i|em|b|var|sub|sup|span|tspan|br)\b[^<>]*>/;     // a mark that the reader sees as text
  const seen = (el, top) => {
    for (let e = el; e && e !== top; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.display === "none" || s.visibility === "hidden" || Number(s.opacity) === 0) return false;
    }
    return true;
  };
  const short = (s) => { s = s.replace(/\s+/g, " ").trim(); return s.length > 90 ? s.slice(0, 87) + "..." : s; };
  const put = (input, x) => {
    if (Number(input.value) === Number(x)) return;
    input.value = x;
    input.dispatchEvent(new Event("input", { bubbles: true }));
  };
  const middle = (i) => {
    const lo = Number(i.min), hi = Number(i.max), st = Number(i.step) || 1;
    return lo + Math.round((hi - lo) / 2 / st) * st;
  };
  const to = (i, where) => where === "low" ? i.min : where === "high" ? i.max : where === "start" ? i.defaultValue
    : middle(i);
  window.chbProbe = {
    list: () => {
      document.querySelectorAll("details").forEach((d) => { d.open = true; });
      return figs().map((f) => ({
        name: f.getAttribute("data-figure"), id: f.id || "", sim: f.getAttribute("data-sim") || "",
        lang: (f.closest("[lang]") || document.documentElement).getAttribute("lang") || "en",
        keys: inputs(f).map((i) => i.getAttribute("data-key")),
      }));
    },
    show: (n) => {
      const f = figs()[n];
      (f.offsetParent === null && f.parentElement ? f.parentElement : f).scrollIntoView({ block: "center" });
      return f.classList.contains("live");
    },
    put: (n, k, where) => { const i = inputs(figs()[n])[k]; put(i, to(i, where)); },
    all: (n, where) => { inputs(figs()[n]).forEach((i, k) => put(i, to(i, Array.isArray(where) ? where[k] : where))); },
    focus: (n, k) => { const i = inputs(figs()[n])[k]; i.focus(); return document.activeElement === i; },
    at: (n, k, where) => { const i = inputs(figs()[n])[k]; return Number(i.value) === Number(to(i, where)); },
    drags: (n) => {
      const s = figs()[n].querySelector("svg.fig-drag");
      if (!s) return null;
      s.scrollIntoView({ block: "center" });
      const r = s.getBoundingClientRect();
      return [r.left + r.width / 2, r.top + r.height / 2];
    },
    buttons: (n) => Array.from(figs()[n].querySelectorAll("button")).map((b) => [short(b.textContent),
      b.classList.contains("fig-reset")]),
    look: (n) => {
      const f = figs()[n], svg = f.querySelector("svg.fig-live-svg");
      const out = { picture: "", state: "", words: [], outside: [], values: {}, say: "", empty: false };
      inputs(f).forEach((i) => { out.values[i.getAttribute("data-key")] = Number(i.value); });
      const said = Array.from(f.querySelectorAll(".readout")).map((e) => e.textContent).join(" ");
      out.state = hash(said + JSON.stringify(out.values));
      out.say = Array.from(f.querySelectorAll(".ro-say")).map((e) => e.textContent).join(" ");
      const cells = Array.from(f.querySelectorAll(".readout .ro-eq, .readout .ro-say"));
      (cells.length ? cells : Array.from(f.querySelectorAll(".readout"))).forEach((e) => {
        const hole = BAD.exec(e.textContent) || /\{[A-Za-z_]\w*\}/.exec(e.textContent)
          || MARK.exec(e.textContent);
        if (hole) out.words.push("the readout has " + hole[0].trim() + ": " + short(e.textContent));
      });
      if (!svg) { out.empty = !f.querySelector("canvas"); return out; }
      out.picture = hash(svg.innerHTML);
      const box = svg.getBoundingClientRect(), view = svg.viewBox.baseVal;
      const unit = view && view.width ? box.width / view.width : 1;
      out.empty = !Array.from(svg.querySelectorAll("text, path, line, polyline, polygon, rect, circle, ellipse, image"))
        .some((e) => {
          const r = e.getBoundingClientRect();
          return (r.width > 0 || r.height > 0) && r.right > box.left && r.left < box.right && r.bottom > box.top
            && r.top < box.bottom && !e.closest("defs") && seen(e, svg);
        });
      svg.querySelectorAll("text").forEach((t) => {
        const text = t.textContent;
        if (!text.trim() || !seen(t, svg)) return;
        if (BAD.test(text) || MARK.test(text)) out.words.push("a label says: " + short(text));
        const r = t.getBoundingClientRect(), em = parseFloat(getComputedStyle(t).fontSize) || 10;
        const side = Math.max(box.left - r.left, r.right - box.right) / unit;
        const up = (box.top - r.top) / unit - em / 4, down = (r.bottom - box.bottom) / unit - em / 4;
        // the box of a text is higher than its letters, so a quarter of the size is free above and below
        const over = [[side, "at the side"], [up, "at the top"], [down, "at the bottom"]]
          .sort((a, b) => b[0] - a[0])[0];
        if (over[0] > 0.75) out.outside.push([short(text), Math.round(over[0] * 10) / 10, over[1]]);
      });
      for (const e of svg.querySelectorAll("*")) {
        for (const a of e.attributes) {
          if (!BAD.test(a.value)) continue;
          out.words.push("<" + e.tagName + " " + a.name + "=\"" + short(a.value) + "\">");
          break;
        }
        if (out.words.length > 5) break;
      }
      return out;
    },
  };
}"""


@dataclass
class Fault:
    kind: str
    name: str                   # the moving figure, or "" for a fault of the page before any figure moves
    what: str
    page: str                   # the path of the page, with the anchor of the figure
    langs: list[str] = field(default_factory=list)
    at: str = ""                # the values of the sliders where it came first
    times: int = 1


@dataclass
class Result:
    ran: list[tuple[str, str, str, bool]] = field(default_factory=list)     # (figure, language, page, has a bundle)
    faults: list[Fault] = field(default_factory=list)
    steps: int = 0
    # the small pictures for the sheet: (figure, language, page) -> (what it shows, a JPEG)
    shots: dict[tuple[str, str, str], list[tuple[str, bytes]]] = field(default_factory=dict)

    def add(self, kind: str, name: str, what: str, page: str, lang: str, at: str = "") -> None:
        """Take a fault; the same fault at another place of the sliders or in the other language counts once."""
        key = re.sub(r"-?\d+(?:[.,]\d+)?", "#", what)
        for f in self.faults:
            if (f.kind, f.name) == (kind, name) and re.sub(r"-?\d+(?:[.,]\d+)?", "#", f.what) == key \
                    and (name or f.page == page):
                f.times += 1
                if lang not in f.langs:
                    f.langs.append(lang)
                return
        self.faults.append(Fault(kind, name, what, page, [lang], at))


def pages(public: str) -> list[str]:
    """The paths of the pages with a moving figure, as the website gives them."""
    out = []
    for folder, dirs, names in os.walk(public):
        dirs.sort()
        for n in sorted(names):
            if not n.endswith(".html"):
                continue
            path = os.path.join(folder, n)
            with open(path, encoding="utf-8") as f:
                if HAS_FIGURE.search(f.read()):
                    rel = os.path.relpath(path, public).replace(os.sep, "/")
                    out.append("/" + (rel[:-len("index.html")] if n == "index.html" else rel[:-len(".html")]))
    return out


class Handler(SimpleHTTPRequestHandler):
    """public/ as the website serves it: a page without .html, the policy of _headers, and ?chb-lang."""

    protocol_version = "HTTP/1.1"
    rules: list = []

    def log_message(self, *args) -> None:
        pass

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        path = self.translate_path(unquote(url.path))
        if os.path.isdir(path):
            path = os.path.join(path, "index.html")
        elif not os.path.isfile(path) and os.path.isfile(path + ".html"):
            path += ".html"
        if not os.path.isfile(path):
            self.send_error(404)
            return
        with open(path, "rb") as f:
            data = f.read()
        want = parse_qs(url.query).get(AS)
        if want and path.endswith(".html") and re.fullmatch(r"[a-z]{2}", want[0]):
            data = re.sub(rb'(<[a-z][^<>]*\slang=)"[a-zA-Z-]+"', rb'\1"' + want[0].encode() + b'"', data)
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Length", str(len(data)))
        for pattern, headers in self.rules:
            if (policy := headers.get("content-security-policy")) and csp.matches(pattern, url.path):
                # this server has no https
                self.send_header("Content-Security-Policy", policy.replace("upgrade-insecure-requests", "").strip())
        self.end_headers()
        self.wfile.write(data)


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address) -> None:
        pass                        # the browser ends a request when its page closes


def serve(public: str) -> Server:
    rules: list = []
    headers = os.path.join(public, "_headers")
    if os.path.isfile(headers):
        with open(headers, encoding="utf-8") as f:
            rules = csp.parse_headers(f.read())
    cls = type("PublicHandler", (Handler,), {"rules": rules})
    server = Server(("127.0.0.1", 0), partial(cls, directory=public))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def corners(n: int) -> list[list[str]]:
    """The places of n sliders with each at one of its ends: all of them for up to four sliders, else two."""
    if n > 4:
        return [["low"] * n, ["high"] * n]
    return [["high" if k >> i & 1 else "low" for i in range(n)] for k in range(2 ** n)] if n > 1 else []


class Visit:
    """One page in the browser: its moving figures, one after the other."""

    def __init__(self, page, base: str, path: str, lang: str, res: Result, sheet: bool = False):
        self.page, self.base, self.path, self.res = page, base, path, res
        self.sheet = sheet
        self.cdp = None
        self.asked = lang                       # "" for the page as it is, else the language to draw it in
        self.name, self.lang, self.at, self.where = "", lang or ("vi" if path.startswith("/vi/") else "en"), "", path
        page.on("console", self.console)
        page.on("pageerror", lambda e: self.fault("console", f"exception: {str(e).splitlines()[0]}"))
        page.on("response", lambda r: r.status >= 400 and self.fault("console", f"{r.status} for {self.short(r.url)}"))

    def short(self, url: str) -> str:
        return url.replace(self.base, "").split("?")[0]

    def fault(self, kind: str, what: str) -> None:
        self.res.add(kind, self.name, what, self.where, self.lang, self.at)

    def console(self, msg) -> None:
        if msg.type == "error" and "Failed to load resource" not in msg.text:       # `response` has these
            self.fault("console", self.short(msg.text)[:300])

    async def call(self, what: str, *args):
        return await self.page.evaluate("([f, a]) => window.chbProbe[f](...a)", [what, list(args)])

    async def look(self, n: int) -> dict:
        """The figure as it is now; what is wrong with it goes to the faults."""
        self.res.steps += 1
        got = await self.call("look", n)
        self.at = ", ".join(f"{k} = {v:g}" for k, v in got["values"].items())
        for w in got["words"]:
            self.fault("number", w)
        if got["empty"]:
            self.fault("empty", "the picture has nothing in it")
        for text, over, side in got["outside"]:
            self.fault("label", f'the label "{text}" is {over:g} units outside the picture {side}')
        return got

    async def shoot(self, n: int, what: str) -> None:
        """A small picture of the figure as it is now, for the sheet."""
        if not self.sheet:
            return
        try:
            box = await self.page.evaluate("""(n) => {
              const f = document.querySelectorAll("figure[data-figure]")[n], r = f.getBoundingClientRect();
              return {x: r.left + scrollX, y: r.top + scrollY, width: r.width, height: r.height};
            }""", n)
            self.cdp = self.cdp or await self.page.context.new_cdp_session(self.page)
            shot = await asyncio.wait_for(self.cdp.send("Page.captureScreenshot", {
                "format": "jpeg", "quality": 55, "captureBeyondViewport": True,
                "clip": {**box, "scale": min(1.0, SHOT / box["width"])}}), 5)
            data = base64.b64decode(shot["data"])
        except Exception as e:                          # the sheet has a gap, and the check goes on
            print(f"chb: no picture of {self.name} ({what}): {str(e).splitlines()[0]}", file=sys.stderr)
            return
        self.res.shots.setdefault((self.name, self.lang, self.where), []).append((what, data))

    async def run(self, only: str = "", skip=frozenset()) -> None:
        await self.page.goto(f"{self.base}{self.path}" + (f"?{AS}={self.asked}" if self.asked else ""),
                             wait_until="load", timeout=60000)
        await self.page.evaluate(PROBE)
        for n, f in enumerate(await self.call("list")):
            if (only and f["name"] != only) or f["name"] in skip:
                continue
            self.name, self.lang, self.at = f["name"], f["lang"].split("-")[0], ""
            self.where = self.path + (f"#{f['id']}" if f["id"] else "")
            if not await self.live(n, bool(f["sim"])):
                self.fault("start", "the figure does not start")
                continue
            await self.look(n)
            await self.shoot(n, "start")
            # a part of a Vietnamese page that is still in English has the figure of the English page: it starts, and
            # that is enough
            if self.path.startswith("/vi/") and self.lang == "en":
                continue
            self.res.ran.append((self.name, self.lang, self.where, bool(f["sim"])))
            await self.move(n, f["keys"])
        self.name, self.at, self.where = "", "", self.path

    async def live(self, n: int, sim: bool) -> bool:
        for _ in range(300 if sim else 30):             # a bundle has some megabytes to compile
            if await self.call("show", n):
                return True
            await asyncio.sleep(0.1)
        return False

    async def move(self, n: int, keys: list[str]) -> None:
        for k, key in enumerate(keys):
            await self.call("all", n, "start")
            pictures, says = set(), set()
            if not await self.call("focus", n, k):
                self.fault("control", f"the keyboard does not reach the slider {key}")
            for where, press in (("low", "Home"), ("high", "End"), ("middle", "")):
                if press:
                    await self.page.keyboard.press(press)
                if not press or not await self.call("at", n, k, where):
                    await self.call("put", n, k, where)
                got = await self.look(n)
                pictures.add(got["picture"])
                says.add(re.sub(r"[\d.,]+", "#", got["say"]))
            for others in ("middle", "high", "low"):
                if len(pictures) > 1 or len(keys) == 1:
                    break
                pictures = set()
                for where in ("low", "middle", "high"):
                    await self.call("all", n, others)
                    await self.call("put", n, k, where)
                    got = await self.look(n)
                    pictures.add(got["picture"])
                    says.add(re.sub(r"[\d.,]+", "#", got["say"]))
            # a slider that shows the answer in words changes the sentence and not the picture
            if len(pictures) < 2 and len(says) < 2:
                self.fault("still", f"the picture does not change when the slider {key} moves")
        for where in corners(len(keys)):
            await self.call("all", n, where)
            await self.look(n)
        for where in ("low", "high") if keys and self.sheet else ():
            await self.call("all", n, where)
            await self.look(n)
            await self.shoot(n, f"all {where}: {self.at}")
        await self.call("all", n, "start")
        start = await self.look(n)
        if centre := await self.call("drags", n):
            mouse = self.page.mouse
            await mouse.move(*centre)
            await mouse.down()
            await mouse.move(centre[0] + 50, centre[1] + 30, steps=3)
            await mouse.up()
            if (await self.look(n))["picture"] == start["picture"]:
                self.fault("still", "the picture does not turn with the pointer")
        for b, (text, reset) in enumerate(await self.call("buttons", n)):
            await self.call("all", n, "high" if reset else "start")
            before = await self.look(n)
            try:
                await self.page.locator("figure[data-figure]").nth(n).locator("button").nth(b).click(timeout=5000)
            except Exception as e:                      # playwright's own classes; the message says what is in the way
                self.fault("button", f'the button "{text}" cannot be pressed: {str(e).splitlines()[0]}')
                continue
            after = await self.look(n)
            if reset and keys and after["picture"] != start["picture"]:
                self.fault("button", f'the button "{text}" does not bring the start picture back')
            if not reset and (after["picture"], after["state"]) == (before["picture"], before["state"]):
                self.fault("button", f'the button "{text}" does nothing')


async def _run(public: str, browser: str, only: str, jobs: int, sheet: bool) -> Result:
    from playwright.async_api import async_playwright
    res = Result()
    server = serve(public)
    base = f"http://127.0.0.1:{server.server_address[1]}"
    found = pages(public)

    async def visit(b, path: str, lang: str, skip=frozenset()) -> None:
        context = await b.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
        page = await context.new_page()
        v = Visit(page, base, path, lang, res, sheet)
        try:
            await v.run(only, skip)
        except Exception as e:                          # a page that ends the browser is a fault, and the rest goes on
            v.fault("console", f"the check of the page stopped: {str(e).splitlines()[0][:300]}")
        finally:
            await context.close()

    async def each(b, work: list[tuple]) -> None:
        gate = asyncio.Semaphore(max(1, jobs))

        async def one(w: tuple) -> None:
            async with gate:
                await visit(b, *w)
        await asyncio.gather(*(one(w) for w in work))

    try:
        async with async_playwright() as p:
            kind = p.chromium if browser in ("chrome", "chromium") else getattr(p, browser)
            b = await kind.launch(**({"channel": "chrome"} if browser == "chrome" else {}))
            await each(b, [(path, "") for path in found])
            # then the labels of the other languages, for the figures with no page in that language
            for lang in LANGS[1:]:
                done = frozenset(name for name, la, *_ in res.ran if la == lang)
                names: dict[str, set[str]] = {}
                for name, la, where, _ in res.ran:
                    if la == "en" and name not in done and not where.startswith(f"/{lang}/"):
                        names.setdefault(where.split("#")[0], set()).add(name)
                await each(b, [(path, lang, done) for path in names])
            await b.close()
    finally:
        server.shutdown()
        server.server_close()
    order = {k: i for i, k in enumerate(KINDS)}
    res.faults.sort(key=lambda f: (f.page.removeprefix("/vi"), f.name, order[f.kind], f.what))
    res.ran.sort()
    return res


def run(public: str, browser: str = "chrome", only: str = "", jobs: int = 4, sheet: bool = False) -> Result:
    """Open the moving figures of public/ and use them. Raises SystemExit with no playwright."""
    try:
        import playwright  # noqa: F401
    except ImportError:
        raise SystemExit("chb: chb site figures needs the package playwright: install chb with its extra `browser`, "
                         "as uv pip install 'chb[browser]'") from None
    return asyncio.run(_run(public, browser, only, jobs, sheet))


def line(f: Fault) -> str:
    more = f", {f.times} times" if f.times > 1 else ""
    at = f" (at {f.at}{more})" if f.at else f" ({f.times} times)" if more else ""
    return f"{f.page}: {f.name or 'the page'} [{', '.join(sorted(f.langs))}] {f.kind}: {f.what}{at}"


def counts(res: Result) -> str:
    langs = Counter(lang for _, lang, *_ in res.ran)
    names = {r[0] for r in res.ran}
    sims = {r[0] for r in res.ran if r[3]}
    return (f"{len(names)} moving figures ({len(sims)} with a simulation bundle) ran, "
            f"{' and '.join(f'{langs[x]} in {x}' for x in sorted(langs)) or 'none'}, in {res.steps} positions: "
            f"{len(res.faults)} faults in {len({f.name for f in res.faults if f.name})} figures")


def markdown(res: Result, browser: str) -> str:
    out = [f"## The moving figures in {browser}", "", counts(res) + ".", ""]
    if res.faults:
        out += ["| Page | Figure | Language | Fault | At |", "| --- | --- | --- | --- | --- |"]

        def cell(s: str) -> str:
            return html.escape(s, quote=False).replace("|", "\\|")
        for f in res.faults:
            out.append(f"| {cell(f.page)} | {cell(f.name)} | {', '.join(sorted(f.langs))} | {f.kind}: {cell(f.what)} | "
                       f"{cell(f.at)}{f' ({f.times} times)' if f.times > 1 else ''} |")
    return "\n".join(out) + "\n\n"


SHEET = """body{font:14px system-ui,sans-serif;margin:1rem;color:#222;background:#fff}
section{border-top:1px solid #bbb;padding:.5rem 0}h2{font-size:1rem;margin:.2rem 0}ul{color:#a00;margin:.3rem 0}
.row{display:flex;flex-wrap:wrap;gap:.5rem}
.row div{width:300px;font-size:12px}.row img{width:300px;border:1px solid #ddd;display:block}"""


def sheet_page(res: Result, browser: str) -> str:
    """One HTML page, complete in itself, with each figure in each language; the figures with a fault come first."""
    e = html.escape
    names: dict[str, list[tuple[str, str]]] = {}
    for name, lang, where in sorted(res.shots):
        names.setdefault(name, []).append((lang, where))
    for f in res.faults:
        if f.name:
            names.setdefault(f.name, [])
    bad = {f.name for f in res.faults}
    out = ["<!doctype html>", '<html lang="en"><head><meta charset="utf-8">'
           f"<title>The moving figures in {e(browser)}</title><style>{SHEET}</style></head><body>",
           f"<h1>The moving figures in {e(browser)}</h1><p>{e(counts(res))}.</p>"]
    for name in sorted(names, key=lambda n: (n not in bad, n)):
        out.append(f'<section id="{e(name)}"><h2>{e(name)}</h2>')
        if name in bad:
            out.append("<ul>" + "".join(f"<li>{e(line(f))}</li>" for f in res.faults if f.name == name) + "</ul>")
        for lang, where in names[name]:
            out.append(f"<p>{e(lang)} {e(where)}</p><div class=\"row\">")
            for what, data in res.shots[name, lang, where]:
                out.append(f'<div><img loading="lazy" alt="{e(name)}, {e(what)}" src="data:image/jpeg;base64,'
                           f'{base64.b64encode(data).decode()}">{e(what)}</div>')
            out.append("</div>")
        out.append("</section>")
    return "\n".join(out) + "\n</body></html>\n"


def command(public: str, browser: str, only: str, jobs: int, to_json: str, summary: str, sheet: str,
            fail: bool) -> int:
    res = run(public, browser, only, jobs, bool(sheet))
    for f in res.faults:
        print(line(f))
    print(counts(res), file=sys.stderr)
    if to_json:
        with open(to_json, "w", encoding="utf-8") as f:
            json.dump({"browser": browser, "steps": res.steps, "ran": res.ran, "faults": [vars(x) for x in res.faults]},
                      f, ensure_ascii=False, indent=1)
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(markdown(res, browser))
    if sheet:
        with open(sheet, "w", encoding="utf-8") as f:
            f.write(sheet_page(res, browser))
    if not res.ran:
        print("chb: no moving figure ran", file=sys.stderr)
        return 1
    return 1 if fail and res.faults else 0
