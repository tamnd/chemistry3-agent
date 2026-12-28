"""The moving figures (chb/interactive.py and site/figures/): the registry, the checks of the models in Node, the
attribute interactive= of a figure, the controls in a page of the reader, and the rules of check_site and pack.py.

    uv run pytest tests/test_interactive.py
"""

from __future__ import annotations

import dataclasses
import importlib.util
import json
import os
import shutil
import subprocess

import pytest
import yaml

from chb import interactive, website
from chb.__main__ import main

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "testdata", "handbook")
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="needs node")
LAYOUT = """<!doctype html><html lang="{{lang}}"><head><title>{{title}}</title>
<link rel="canonical" href="{{canonical}}"></head><body><nav>{{breadcrumbs}}</nav>
<nav class="toc" aria-label="{{toc_label}}">{{toc}}</nav><main>{{body}}</main>{{pager}}<footer>{{footer}}</footer>
</body></html>
"""


def module(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def figure(folder, name: str, yaml_text: str, js: str | None = None):
    d = folder / name
    d.mkdir(parents=True)
    (d / "figure.yaml").write_text(yaml_text, encoding="utf-8")
    js = js if js is not None else (f'chbFigure("{name}", {{view: "0 0 10 10", model: function (v) {{ return '
                                    '{x: v.a * 2}; }, draw: function () { return ""; }});\n')
    (d / "figure.js").write_text(js, encoding="utf-8")
    return d


GOOD = """
inputs:
  - {key: a, label: {en: "<var>a</var>", vi: "<var>a</var>"}, min: 0, max: 10, step: 1, start: 2}
readout:
  - {key: x, label: "<var>x</var>", digits: 1}
checks:
  - in: {a: 3}
    out: {x: 6}
"""


def test_the_registry_has_the_figures_of_chb_and_of_the_handbook():
    figs, faults = interactive.registry(ROOT)
    assert faults == []
    assert {"fade", "titration", "gnomons"} <= set(figs)
    assert figs["fade"].inputs[0]["key"] == "t10" and figs["fade"].inputs[0]["start"] == 10
    assert figs["gnomons"].folder.endswith(os.path.join("interactive", "gnomons"))
    assert interactive.names(ROOT) >= {"fade", "titration", "gnomons"}
    # the wheel ships the registry with the other tools of the site
    assert os.path.isfile(website.tool(os.path.join("figures", "figures.js")))


def test_a_bad_folder_is_a_fault(tmp_path):
    top = tmp_path / "interactive"
    figure(top, "good", GOOD)
    figure(top, "no-js", GOOD).joinpath("figure.js").unlink()
    figure(top, "bad-range", GOOD.replace("start: 2", "start: 20"))
    figure(top, "bad-label", GOOD.replace('"<var>x</var>"', '"<script>x</script>"'))
    figure(top, "wrong-name", GOOD, 'chbFigure("other", {});\n')
    figure(top, "no-check", GOOD.split("checks:")[0])
    figure(top, "fade", GOOD.replace("a: 3", "a: 4"))
    figure(top, "no-part", GOOD + "uses: other\n")
    figs, faults = interactive.registry(str(tmp_path))
    assert "good" in figs and not {"no-js", "bad-range", "bad-label", "wrong-name", "no-check", "no-part"} & set(figs)
    text = "\n".join(faults)
    for want in ("no-js: figure.js is missing", "bad-range/figure.yaml: input 1 needs min < max",
                 "bad-label/figure.yaml: readout 1 label (en) may hold only", 'wrong-name/figure.js: it must call',
                 "no-check/figure.yaml: a moving figure needs at least one check",
                 "no-part/figure.yaml: uses is one of space",
                 "interactive/fade: chb ships a moving figure of this name"):
        assert want in text, want
    assert figs["fade"].folder.startswith(interactive.shipped())


@needs_node
def test_the_models_pass_their_checks():
    figs, _ = interactive.registry(ROOT)
    assert interactive.check_models(figs) == []


@needs_node
def test_a_sentence_has_marks_and_no_other_html():
    """capacity-curve and four more of the handbook had "p<var>K</var><sub>a</sub>" as text on the page."""
    script = """
const rt = require(process.argv[1]);
process.stdout.write(JSON.stringify([rt.rich("p<var>K</var><sub>a</sub> < 5 & more"),
  rt.rich('<img src=x onerror="f()"><b onclick="f()">a</b>')]));
"""
    r = subprocess.run([NODE, "-e", script, os.path.join(interactive.shipped(), "figures.js")],
                       capture_output=True, text=True, check=True)
    assert json.loads(r.stdout) == ["p<var>K</var><sub>a</sub> &lt; 5 &amp; more",
                                    '&lt;img src=x onerror="f()"&gt;&lt;b onclick="f()"&gt;a</b>']


@needs_node
def test_a_model_that_misses_a_check_is_a_fault(tmp_path):
    figure(tmp_path / "interactive", "good", GOOD)
    figure(tmp_path / "interactive", "wrong", GOOD.replace("x: 6", "x: 7"))
    figure(tmp_path / "interactive", "throws", GOOD, 'chbFigure("throws", {view: "0 0 1 1", model: function () '
                                                     '{ throw new Error("no model"); }, draw: function () {}});\n')
    figure(tmp_path / "interactive", "no-readout", GOOD.replace("key: x", "key: y").replace("x: 6", "y: 6"))
    said = GOOD.replace("checks:", 'say:\n  one: {en: "At {a} it is {x}, or {z}.", vi: "Ở {a}: {x}, {z}."}\nchecks:')
    figure(tmp_path / "interactive", "hole", said, 'chbFigure("hole", {view: "0 0 1 1", model: function (v) '
                                                   '{ return {x: v.a * 2, say: "one"}; }, '
                                                   'draw: function () { return ""; }});\n')
    figs, faults = interactive.registry(str(tmp_path))
    assert faults == []
    local = {n: f for n, f in figs.items() if n in ("good", "wrong", "throws", "no-readout", "hole")}
    out = interactive.check_models(local)
    assert "wrong: check 1: x is 6, not 7" in out
    assert any(x.startswith("throws: the start values: no model") for x in out)
    assert "no-readout: the model gives no y for the readout" in out
    assert not any(x.startswith("good:") for x in out)
    assert [x for x in out if x.startswith("hole:")] == [
        f"hole: {w}: the sentence one has {{z}}, which is no value of the model and no input"
        for w in ("the start values", "check 1")]


def test_a_say_key_that_yaml_reads_as_false_names_the_cause(tmp_path):
    """The key `off` became false, and the message named a key "False" that is not in the file."""
    text = GOOD.replace("checks:", 'say:\n  off: {en: "a", vi: "b"}\nchecks:').replace("{x: 6}", "{x: 6, say: off}")
    figure(tmp_path / "interactive", "lamp", text)
    figure(tmp_path / "interactive", "quoted", text.replace("off", '"off"'))
    _, faults = interactive.registry(str(tmp_path))
    cause = "YAML reads off, no and false as false, not as a text: write the word in quotes, or another name"
    assert len(faults) == 2 and all("lamp" in f and f.endswith(cause) for f in faults)


@needs_node
@pytest.mark.parametrize("lang", ["en", "vi"])
def test_the_figures_draw_what_gen_py_draws(lang):
    """fade and titration of site/figures/ give the readout and the drawing of site/gen.py, which draws the pictures
    of the about page for the reader with JavaScript off, at each step of the sliders and in both languages."""
    gen = module("gen_of_the_site", website.tool("gen.py"))
    figs, _ = interactive.registry(None)
    script = """
const rt = require(process.argv[1]); require(process.argv[2]); require(process.argv[3]);
const lang = process.argv[4], t = {num: (x, d) => rt.num(x, d, lang === "vi"), f2: rt.f2, lang: lang};
const out = {fade: [], titration: []}, f = rt.figures;
for (let k = 0; k <= 50; k++) {
  const m = f.fade.model({t10: k});
  out.fade.push([m.t, m.pct, m.n, m.say, f.fade.draw({t10: k}, m, t)]);
}
for (let k = 0; k <= 80; k++) {
  const m = f.titration.model({V: k / 2});
  out.titration.push([m.pH, m.say, f.titration.draw({V: k / 2}, m, t)]);
}
process.stdout.write(JSON.stringify(out));
"""
    r = subprocess.run([NODE, "-e", script, os.path.join(interactive.shipped(), "figures.js"), figs["fade"].script,
                        figs["titration"].script, lang], capture_output=True, text=True, check=True)
    js = json.loads(r.stdout)
    assert len(js["fade"]) == 51 and len(js["titration"]) == 81
    for t10, (t, pct, n, say, svg) in enumerate(js["fade"]):
        assert [t, pct, n] == pytest.approx(list(gen.fade_state(t10)), abs=1e-12) and say == gen.fade_say(t10)
        for part in (gen.fade_frame(lang), gen.fade_body(t10), gen.FADE_GLASS):
            assert part.replace("\n", "") in svg
    for k, (ph, say, svg) in enumerate(js["titration"]):
        assert ph == pytest.approx(gen.titration_ph(k / 2), abs=1e-12) and say == gen.titration_say(k / 2)
        for part in (gen.titration_frame(lang), gen.titration_body(k / 2), gen.TITR_GLASS):
            assert part.replace("\n", "") in svg
    # the controls and the sentences of the registry are those of the about page
    assert figs["fade"].inputs[0]["start"] == gen.FT10 and figs["titration"].inputs[0]["start"] == gen.TV
    for name, texts in (("fade", gen.FADE_SAY), ("titration", gen.TITR_SAY)):
        with open(os.path.join(interactive.shipped(), name, "figure.yaml"), encoding="utf-8") as f:
            assert {k: v[lang] for k, v in yaml.safe_load(f)["say"].items()} == texts[lang]


def test_the_crowd_follows_the_curve():
    """The 100 particles of fade are a fair draw: at each time the count is within three standard deviations of the
    law, and the crowd is not the law itself."""
    gen = module("gen_of_the_site", website.tool("gen.py"))
    off = []
    for t10 in range(51):
        _, pct, n = gen.fade_state(t10)
        p = pct / 100
        assert abs(n - 100 * p) <= 3 * (100 * p * (1 - p)) ** 0.5 + 1e-9
        off.append(abs(n - pct))
    assert max(off) > 3


@needs_node
def test_a_negative_readout_has_the_true_minus():
    """num() of figures.js writes a negative number with U+2212 and the decimal mark of the page, in a cell of the
    readout and in a text of figure.yaml; a number that rounds to zero has no sign. A text also
    takes {key} from the inputs, when the model has no such key: "At {T} K" of three figures stood so on the page."""
    script = """
const rt = require(process.argv[1]);
const out = [rt.num(-1.734, 2, false), rt.num(-1.734, 2, true), rt.num(-12, 0, false), rt.num(2.5, 1, true),
             rt.num(-0.001, 2, false), rt.num(-0.4, 0, true), rt.num(null, 2, false),
             rt.fill("E = {E} J", {E: -1.734}, {}, {E: 2}, true), rt.fill("E = {E} J", {E: -1.734}, {}, {E: 2}, false),
             rt.fill("{T} K, {E}, {x}", {E: 1.5}, {T: 300, E: 9}, {E: 1}, false)];
process.stdout.write(JSON.stringify(out));
"""
    r = subprocess.run([NODE, "-e", script, os.path.join(interactive.shipped(), "figures.js")],
                       capture_output=True, text=True, check=True)
    assert json.loads(r.stdout) == ["\u22121.73", "\u22121,73", "\u221212", "2,5", "0.00", "0", "∞",
                                    "E = \u22121,73 J", "E = \u22121.73 J", "300 K, 1.5, {x}"]


@needs_node
def test_a_large_number_of_the_readout_has_groups():
    """A number from 10,000 on has a mark between the groups of three, as in the books: a comma in English and a narrow
    space in Vietnamese. The readout of M1 wrote 100000. num(), which writes the labels in a drawing, stays as it is."""
    script = """
const rt = require(process.argv[1]);
const f = (x, d, vi) => rt.fill("{n}", {n: x}, {}, {n: d}, vi);
process.stdout.write(JSON.stringify([f(100000, 0, false), f(100000, 0, true), f(1234567.25, 2, false),
    f(1234567.25, 2, true), f(-10000, 0, false), f(9999, 0, false), f(0.12345, 5, false), rt.num(100000, 0, false)]));
"""
    r = subprocess.run([NODE, "-e", script, os.path.join(interactive.shipped(), "figures.js")],
                       capture_output=True, text=True, check=True)
    assert json.loads(r.stdout) == ["100,000", "100\u202f000", "1,234,567.25", "1\u202f234\u202f567,25", "\u221210,000",
                                    "9999", "0.12345", "100000"]


def test_a_unit_of_the_readout_has_its_space():
    """400 °C has a space before its unit, and an angle of 30° has none (style book: units)."""
    figs, _ = interactive.registry(None)
    fig = figs["titration"]
    for unit, shown in (("°C", "</span> °C</span>"), ("°", "</span>°</span>"), ("mL", "</span> mL</span>"),
                        ("", "</span></span>")):
        one = dataclasses.replace(fig, readout=[{**fig.readout[0], "unit": {"en": unit}}])
        assert shown in interactive.controls(one, "en", "a", "help", "reset")


def test_the_controls_of_a_figure():
    figs, _ = interactive.registry(None)
    page = ('<figure id="fig-a" class="fig" data-figure="titration"><svg class="fig-img"></svg>\n'
            '<figcaption>A curve.</figcaption></figure><figure data-figure="nothing"><figcaption>x</figcaption>'
            "</figure>")
    faults: list[str] = []
    out, used = interactive.apply(page, figs, "vi", "Kéo thanh trượt.", "Đặt lại", faults)
    assert used == ["titration"] and faults == ["the moving figure nothing is not in the registry"]
    assert '<label for="fig-a-1-V">Thể tích base đã thêm, <var>V</var> (mL)</label>' in out
    assert '<input id="fig-a-1-V" type="range" data-key="V" min="0" max="40" step="0.5" value="12.5">' in out
    assert '<span class="ro-v" data-key="V" data-digits="1"></span> mL</span>' in out
    assert '<span class="ro-v" data-key="pH" data-digits="2"></span></span>' in out
    assert 'data-say-acid="Chỉ có acid yếu và nước."' in out
    assert out.index('class="fig-help" hidden>Kéo thanh trượt. <button') < out.index("<figcaption>A curve.")
    head = interactive.head("/vi/read/", used)
    assert head.split("\n")[:3] == ['<link rel="stylesheet" href="/vi/read/figures/figures.css">',
                                    '<script src="/vi/read/figures/figures.js" defer></script>',
                                    '<script src="/vi/read/figures/titration.js" defer></script>']
    assert interactive.head("/read/", []) == ""


def test_the_shared_script_of_the_figures_that_turn(tmp_path):
    figs, _ = interactive.registry(None)
    assert interactive.parts(figs, ["fade", "titration"]) == []
    assert interactive.parts(figs, ["benzene", "fade", "water"]) == ["space"]
    head = interactive.head("/read/", ["fade", "water"], shared=["space"]).split("\n")
    names = [line.split("figures/")[1].split('"')[0] for line in head[1:4]]
    assert names == ["figures.js", "space.js", "fade.js"]           # before each figure that uses it
    interactive.write_scripts(str(tmp_path), figs, ["water"])
    assert {"space.js", "water.js"} <= {p.name for p in tmp_path.rglob("*.js")}


def test_an_unknown_interactive_name_is_k006(tmp_path):
    from chb.book import Book
    from chb.check import check
    root = str(tmp_path / "handbook")
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("build", ".cache"))
    index = os.path.join(root, "content", "Z0-even-and-odd", "02-odd-sums", "index.md")
    text = open(index, encoding="utf-8").read()
    assert "interactive=gnomons " in text
    open(index, "w", encoding="utf-8").write(text.replace("interactive=gnomons ", "interactive=gnomon "))
    os.makedirs(os.path.join(root, "interactive", "broken"))
    diags = [d for d in check(Book(root), None, web_pages=False) if d.code == "K006"]
    msgs = "\n".join(f"{d.path}: {d.msg}" for d in diags)
    assert "02-odd-sums/index.md: the moving figure gnomon is planned: there is no interactive/gnomon/ yet" in msgs
    assert "interactive/broken/figure.yaml: interactive/broken: figure.yaml is missing" in msgs
    # the planned name is a warning; the broken folder is a fault
    assert {d.level for d in diags if "gnomon is planned" in d.msg} == {"warning"}
    assert {d.level for d in diags if d.path.startswith("interactive/broken")} == {"fault"}


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """The reader of Z0, whose figure fig:gnomons moves (interactive=gnomons)."""
    if not shutil.which("pandoc"):
        pytest.skip("needs pandoc")
    tmp = tmp_path_factory.mktemp("moving")
    root = str(tmp / "handbook")
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("build", ".cache"))
    s = tmp / "site"
    (s / "shell" / "layout").mkdir(parents=True)
    (s / "shell" / "layout" / "page.html").write_text(LAYOUT)
    assert main(["site", "pages", "--site", str(s), "--root", root, "--downloads", "no"]) in (0, 1)
    return s / "site" / "read"


def test_the_reader_page_of_a_moving_figure(site):
    page = (site / "z0" / "odd-sums" / "index.html").read_text(encoding="utf-8")
    assert page.count('<script src="/read/figures/gnomons.js" defer></script>') == 1
    assert page.index("/read/figures/figures.js") < page.index("/read/figures/gnomons.js") < page.index("</head>")
    fig = page[page.index('<figure id="fig-gnomons"'):]
    fig = fig[:fig.index("</figure>")]
    assert 'data-figure="gnomons"' in fig and 'data-fig="z0-gnomons"' in fig     # the still picture stays
    assert fig.index('class="fig-controls" hidden') < fig.index('class="readout"') < fig.index("<figcaption>")
    assert 'data-say-square="The {n} pieces fill a square of {n} by {n} dots."' in fig
    for f in ("figures.js", "figures.css", "gnomons.js"):
        assert (site / "figures" / f).is_file()
    assert not (site / "figures" / "fade.js").exists()         # only the figures of the pages
    # a page with no moving figure loads none of these files
    assert "figures.js" not in (site / "z0" / "parity" / "index.html").read_text(encoding="utf-8")
    check_site = module("check_site", website.tool("check_site.py"))
    from pathlib import Path
    faults = check_site.read_page(Path("read/z0/odd-sums/index.html"), page, [])["faults"]
    assert not [f for f in faults if "moving figure" in f]



def test_a_simulation_shows_its_moving_figure(site):
    """sim:fall of Z0 names interactive=gnomons: an empty figure at the end of the box, with the controls."""
    pages = [p for p in site.rglob("index.html") if 'class="fig fig-sim"' in p.read_text(encoding="utf-8")]
    assert len(pages) == 1
    page = pages[0].read_text(encoding="utf-8")
    assert page.count('figures/gnomons.js" defer></script>') == 1 and "figures/figures.js" in page
    assert "data-interactive" not in page
    box = page[page.index('<div id="sim-fall" class="box simulation"'):]
    fig = box[box.index('<figure id="sim-fall-live" class="fig fig-sim" data-figure="gnomons"'):]
    fig = fig[:fig.index("</figure>")]
    assert 'data-alt="Simulation' in fig and "Steps of a fall" in fig
    assert "<img" not in fig and "<figcaption" not in fig
    assert fig.index('class="fig-controls" hidden') < fig.index('class="readout"') < fig.index('class="fig-help"')
    assert 'id="sim-fall-live-1-n"' in fig or 'id="sim-fall-live-2-n"' in fig

def test_check_site_wants_the_scripts_of_a_moving_figure():
    from pathlib import Path
    check_site = module("check_site", website.tool("check_site.py"))
    body = ('<!doctype html><html lang="en"><head><title>t</title>{head}</head><body><main>'
            '<figure data-figure="fade"><figcaption>c</figcaption></figure></main></body></html>')
    bare = check_site.read_page(Path("a/index.html"), body.format(head=""), [])["faults"]
    assert "the moving figure 'fade' has no script figures/fade.js" in bare
    assert "a page with a moving figure does not load figures/figures.js" in bare
    good = body.format(head='<script src="/figures/figures.js?v=1" defer></script>'
                            '<script src="/figures/fade.js?v=2" defer></script>')
    assert not [f for f in check_site.read_page(Path("a/index.html"), good, [])["faults"] if "moving" in f]


def test_a_page_with_a_moving_figure_loads_whole_from_its_pack():
    pack = website.pack_module()
    assert pack.MOVING.search(b'<figure id="fig-a" class="fig" data-figure="fade">')
    assert not pack.MOVING.search(b'<figure id="fig-a" class="fig">')


def test_a_figure_is_read_once_until_a_file_of_it_changes(tmp_path, monkeypatch):
    folder = tmp_path / "interactive" / "count"
    folder.mkdir(parents=True)
    text = ("inputs:\n  - {key: n, label: Number, min: 0, max: 4, step: 1, start: 1}\n"
            "checks:\n  - {in: {n: 2}, out: {}}\n")
    (folder / "figure.yaml").write_text(text, encoding="utf-8")
    (folder / "figure.js").write_text('chbFigure("count", {});\n', encoding="utf-8")
    reads = []
    read = interactive.yaml.safe_load
    monkeypatch.setattr(interactive.yaml, "safe_load", lambda s: reads.append(s.name) or read(s))
    for _ in range(3):
        fig, faults = interactive.load(str(folder))
        assert fig.inputs[0]["max"] == 4 and faults == []
    assert reads == [str(folder / "figure.yaml")]
    (folder / "figure.yaml").write_text(text.replace("max: 4", "max: 5"), encoding="utf-8")
    assert interactive.load(str(folder))[0].inputs[0]["max"] == 5
    (folder / "figure.yaml").write_text("inputs: [1\n", encoding="utf-8")
    fig, faults = interactive.load(str(folder))
    assert fig is None and "interactive/count/figure.yaml:" in faults[0] and str(folder) in faults[0]
    (folder / "figure.yaml").write_text(text, encoding="utf-8")
    (folder / "figure.js").write_text('chbFigure("other", {});\n', encoding="utf-8")
    bad = ['interactive/count/figure.js: it must call chbFigure("count", ...)']
    assert interactive.load(str(folder)) == (None, bad)
