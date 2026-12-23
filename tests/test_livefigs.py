"""Tests of chb site figures (chb/livefigs.py): a small website whose figures have one planted fault each.

    uv run pytest tests/test_livefigs.py

They need playwright and Chrome, and do not run without them.
"""

from __future__ import annotations

import json
import os
import shutil

import pytest

from chb import interactive, livefigs
from chb.__main__ import main

POLICY = ("default-src 'none'; style-src 'self'; style-src-attr 'unsafe-inline'; img-src 'self' data:; "
          "script-src 'self'; connect-src 'self'; upgrade-insecure-requests")
HEADERS = f"/*\n  Content-Security-Policy: {POLICY}\n"
GOOD = """chbFigure("%s", {view: "0 0 200 100",
  model: function (v) { return {y: v.a * 2}; },
  draw: function (v, m, t) {
    return '<text class="lab" x="10" y="20">' + (t.lang === "vi" ? "độ cao" : "height") + "</text>" +
      '<circle cx="' + (20 + v.a) + '" cy="50" r="5"/>';
  }});"""


def bad(old: str, new: str) -> str:
    assert old in GOOD
    return GOOD.replace(old, new)


CASES = {
    "good": GOOD,
    "nan": bad("(20 + v.a)", "(20 + Math.sqrt(9 - v.a))"),
    "words": bad('"height")', '"height " + v.b)'),
    "readout": bad("v.a * 2", "v.a > 9 ? NaN : v.a * 2"),
    "wide": bad('x="10"', "x=\"' + (10 + 18 * v.a) + '\""),
    "high": bad('y="20"', 'y="4"'),
    "wide-vi": bad('"độ cao"', '"một nhãn dài hơn nhiều so với cả bức tranh này"'),
    "still": bad("(20 + v.a)", "20"),
    "blank": "chbFigure(\"%s\", {view: \"0 0 200 100\", model: function (v) { return {y: v.a}; }, "
             "draw: function (v) { return v.a > 5 ? '<g></g><circle cx=\"900\" cy=\"' + v.a + '\" r=\"5\"/>' : "
             "'<circle cx=\"' + v.a + '\" cy=\"50\" r=\"5\"/>'; }});",
    "answer": bad("(20 + v.a)", "20").replace("return {y", "return {say: v.a > 5 ? 'big' : 'small', y"),
    "marks": bad("return {y", "return {say: 'marks', y"),
    "tags": bad('"height")', '"p<sub>K</sub>".replace(/</g, "&lt;"))'),
    "hole": bad("return {y", "return {say: 'hole', y"),
    "throws": bad("return {y", "if (v.a === 10) throw new Error('no such place'); return {y"),
    "silent": bad("chbFigure(", "void ("),
    "fetches": bad("return {y", "fetch('https://example.org/x').catch(function () {}); return {y"),
}


def write(root, path: str, text: str) -> None:
    path = os.path.join(root, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def page(name: str, script: str = "", lang: str = "en", extra: str = "") -> str:
    fig = interactive.Figure(name, "", inputs=[{"key": "a", "label": {"en": "a"}, "min": 0, "max": 10, "step": 1,
                                                "start": 2}],
                             readout=[{"key": "y", "label": {"en": "y"}, "unit": {"en": ""}, "digits": 1}],
                             say={"small": {"en": "It is {a}."}, "big": {"en": "It is large."},
                                  "hole": {"en": "It is {z} high."},
                                  "marks": {"en": "At p<var>K</var><sub>a</sub> 1 < 2."}})
    body = f'<figure id="fig-{name}" data-figure="{name}"><img class="fig-img" alt="a dot"></figure>{extra}'
    body, used = interactive.apply(body, {name: fig}, lang, "Move it.", "Reset")
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>{name}</title>'
            f'<link rel="icon" href="data:,">{interactive.head("/", used)}{script}</head><body>{body}</body></html>')


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    """The faults of each case, from one run of the browser."""
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as p:
        try:
            p.chromium.launch(channel="chrome").close()
        except sync.Error:
            pytest.skip("no Chrome")
    site = tmp_path_factory.mktemp("site")
    public = site / "public"
    (site / "shell").mkdir()
    write(public, "_headers", HEADERS)
    for f in interactive.RUNTIME:
        os.makedirs(public / "figures", exist_ok=True)
        shutil.copyfile(os.path.join(interactive.shipped(), f), public / "figures" / f)
    for name, js in CASES.items():
        write(public, f"figures/{name}.js", js.replace("%s", name))
        write(public, f"read/{name}/index.html", page(name))
    write(public, "vi/read/good.html", page("good", lang="vi"))
    write(public, "read/plain.html", "<p>No figure.</p>")
    out = site / "out.json"
    code = main(["site", "figures", "--site", str(site), "--json", str(out), "--summary", str(site / "s.md"),
                 "--sheet", str(site / "sheet.html"), "--fail"])
    return {**json.loads(out.read_text(encoding="utf-8")), "code": code, "site": site}


def faults(results, name: str) -> list[tuple[str, str, list[str]]]:
    return [(f["kind"], f["what"], sorted(f["langs"])) for f in results["faults"] if f["name"] == name]


def test_a_good_figure_has_no_fault_and_runs_in_both_languages(results):
    assert faults(results, "good") == []
    assert [r[1:3] for r in results["ran"] if r[0] == "good"] == [["en", "/read/good/#fig-good"],
                                                                 ["vi", "/vi/read/good#fig-good"]]


@pytest.mark.parametrize("name, kind, words, langs", [
    ("nan", "number", '<circle cx="NaN">', ["en", "vi"]),
    ("nan", "console", "Expected length", ["en", "vi"]),
    ("words", "number", "a label says: height undefined", ["en"]),
    ("readout", "number", "the readout has NaN: y = NaN", ["en", "vi"]),
    ("hole", "number", "the readout has {z}: It is {z} high.", ["en", "vi"]),
    ("tags", "number", "a label says: p<sub>K</sub>", ["en"]),
    ("wide", "label", 'the label "height" is', ["en"]),
    ("high", "label", 'the label "độ cao" is', ["vi"]),
    ("wide-vi", "label", "at the side", ["vi"]),
    ("still", "still", "the slider a", ["en", "vi"]),
    ("blank", "empty", "nothing in it", ["en", "vi"]),
    ("throws", "console", "no such place", ["en", "vi"]),
    ("silent", "start", "does not start", ["en"]),
    ("fetches", "console", "Connecting to 'https://example.org/x' violates", ["en", "vi"]),
])
def test_a_planted_fault_is_found(results, name, kind, words, langs):
    found = [f for f in faults(results, name) if f[0] == kind]
    assert [x for _, what, x in found if words in what] == [langs], faults(results, name)


@pytest.mark.parametrize("name, kinds", [("words", {"number"}), ("readout", {"number"}), ("wide", {"label"}),
                                         ("high", {"label"}), ("wide-vi", {"label"}), ("still", {"still"}),
                                         ("blank", {"empty"}), ("silent", {"start"})])
def test_a_planted_fault_gives_no_other_kind(results, name, kinds):
    assert {k for k, *_ in faults(results, name)} == kinds


def test_a_slider_that_changes_the_sentence_only_is_no_fault(results):
    """The answer to a question comes in words: `small` also has {a}, which the runtime takes from the inputs."""
    assert faults(results, "answer") == []


def test_the_marks_of_a_sentence_are_no_text(results):
    assert faults(results, "marks") == []


def test_the_exit_code_and_the_summary(results):
    assert results["code"] == 1
    text = (results["site"] / "s.md").read_text(encoding="utf-8")
    assert "| /read/still/#fig-still | still | en, vi | still: the picture does not change" in text
    assert f"{len(CASES) - 1} moving figures (0 with a simulation bundle) ran" in text


def test_the_sheet_shows_each_figure_and_the_ones_with_a_fault_first(results):
    text = (results["site"] / "sheet.html").read_text(encoding="utf-8")
    order = [part.split('"')[0] for part in text.split('<section id="')[1:]]
    assert sorted(order) == sorted(CASES) and order.index("still") < order.index("good")
    good = text.split('<section id="good">')[1].split("</section>")[0]
    assert good.count("data:image/jpeg;base64,/9j/") == 6 and "all high: a = 10" in good and "<li>" not in good


def test_the_pages_and_the_corners(tmp_path):
    write(tmp_path, "a/index.html", '<figure class="x" data-figure="b">')
    write(tmp_path, "c.html", "<figure data-figure=\"b\">")
    write(tmp_path, "d.html", "<figure>")
    assert livefigs.pages(str(tmp_path)) == ["/c", "/a/"]
    assert livefigs.corners(1) == [] and len(livefigs.corners(3)) == 8 and len(livefigs.corners(6)) == 2


def test_the_same_fault_counts_once():
    res = livefigs.Result()
    res.add("label", "x", 'the label "a" is 3 units outside', "/p", "en", "t = 1")
    res.add("label", "x", 'the label "a" is 5.5 units outside', "/p", "vi", "t = 2")
    res.add("label", "y", 'the label "a" is 3 units outside', "/p", "en")
    assert [(f.name, f.times, f.langs, f.at) for f in res.faults] == [("x", 2, ["en", "vi"], "t = 1"),
                                                                      ("y", 1, ["en"], "")]
    assert "2 times" in livefigs.line(res.faults[0])
