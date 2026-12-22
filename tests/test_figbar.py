"""Tests of the figure bar (chb/figbar.py): the count of `chb figs --count`, F004 and F008.

    uv run pytest tests/test_figbar.py
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

import pytest

from chb import budget, figbar, figs
from chb.__main__ import main
from chb.book import Book
from chb.check import check
from chb.figlib import KINDS, figure

Y1 = "content/Y1-counting/volume.yaml"
CH = "content/Y1-counting/01-small-numbers/chapter.yaml"
PAIRS = "content/Y1-counting/01-small-numbers/02-pairs.md"
CHAPTER = "title: Small numbers\nbudget: {}\nconcepts: [set]\n"
VOLUME = """
    code: Y1
    slug: counting
    title: Counting
    level: {level}
    budget: 20
    prerequisites: []
    status: {status}
    chapters:
      - 01-small-numbers
"""
MOVING = {"interactive/dots/figure.yaml": "", "interactive/dots/figure.js": ""}    # K006 finds the empty files
BLOCK = '::: figure fig:{0} {{fig={0} alt="A picture." {1}}}\nA picture.\n:::\n'


def volume(level: str = "elementary", status: str = "draft") -> str:
    return VOLUME.format(level=level, status=status)


def pairs(*blocks: str) -> str:
    return "---\ntitle: Pairs\n---\n\nA pair has two things.\n\n" + "\n".join(blocks)


def program(kind: str = "") -> str:
    return (f'KIND = "{kind}"\n\n\n' if kind else "") + 'def tikz():\n    return r"\\fill (0,0) circle (0.2);"\n'


def bar(root: str, code: str = "F004") -> list[tuple[str, str, str]]:
    return [(d.level, d.path, d.msg) for d in check(Book(root)) if d.code == code]


def row(root: str) -> figbar.Count:
    book = Book(root)
    return figbar.count(root, book.volume("Y1"), ["Y1", "Y2"])[0]


# ------------------------------------------------------------------ the kinds of the programs
def test_the_kind_comes_from_the_program(tmp_path):
    p = tmp_path / "y1.py"
    p.write_text('from chb.figlib import figure\n\nKIND = "graph"\nBALL = "molecule-3d"\n\n\n'
                 '@figure("a", kind="apparatus")\ndef a(c):\n    pass\n\n\n'
                 '@figure("b", size=(3, 2),\n        alt="Two atoms.", kind=BALL)\ndef b(c):\n    pass\n\n\n'
                 '@figure("c")\ndef c(c):\n    pass\n')
    assert [(x.name, x.kind) for x in figs.scan(str(p), "Y1")] == [("a", "apparatus"), ("b", "molecule-3d"),
                                                                  ("c", "graph")]
    p.write_text(program("crystal"))
    assert [x.kind for x in figs.scan(str(p), "Y1")] == ["crystal"]
    p.write_text(program())
    assert [x.kind for x in figs.scan(str(p), "Y1")] == [""]


def test_the_decorator_refuses_an_unknown_kind():
    figure("y1-a", kind="spectrum")
    figure("y1-a")
    with pytest.raises(ValueError, match="the kind is one of three-views, .*, not grpah"):
        figure("y1-a", kind="grpah")


def test_the_record_has_the_kind(handbook):
    root = handbook({"figs/Y1/y1-two.py": program()})
    assert figs.read_record(os.path.join(root, "figs", "Y1", "y1-dots.svg"))["kind"] == "drawing"
    assert "kind" not in figs.read_record(os.path.join(root, "figs", "Y1", "y1-two.svg"))


def test_a_figure_with_no_kind_or_an_unknown_kind(handbook):
    root = handbook({"figs/Y1/y1-dots.py": program(), "figs/Y1/y1-two.py": program("grpah")})
    got = bar(root, "F008")
    assert got[0] == ("warning", "figs/Y1/y1-dots.py", "the figure y1-dots has no kind")
    assert got[1][:2] == ("fault", "figs/Y1/y1-two.py") and "has the kind grpah, which is not one of" in got[1][2]
    assert len(got) == 2
    assert row(root).kinds == {"no kind": 1}


# ------------------------------------------------------------------ the count
def test_the_count_of_a_chapter(handbook):
    root = handbook({
        **MOVING, CH: CHAPTER.format(4),
        "figs/Y1/ball.py": program("molecule-3d"), "figs/Y1/line.py": program("graph"),
        PAIRS: pairs(BLOCK.format("ball", ""), BLOCK.format("line", "interactive=dots"),
                     BLOCK.format("line", "interactive=later").replace("fig:line", "fig:line-two"),
                     "::: simulation sim:fall (A fall) {sim=fall interactive=dots}\nA stone falls.\n:::\n")})
    c = row(root)
    assert (c.figures, c.pages, c.pages_from, c.bare) == (4, 4, "budget", None)
    assert c.kinds == {"drawing": 1, "molecule-3d": 1, "graph": 2}
    # dots counts once for the figure and the simulation, the molecule is in 3D, and later has no folder yet
    assert (c.moving, c.planned) == (2, 1)


def test_the_words_leave_out_code_mathematics_and_attributes():
    assert figbar.words('::: figure fig:a {fig=a alt="one two"}\nThree words here.\n:::\n\n$a + b$ and $$\nx y\n$$\n'
                        "```go\nfunc main()\n```\nin cm $x$\n") == 6


def _toc(pages: int, marks=(), text: int = 0) -> str:
    """The contents and the marks of a build: chapter 1 starts on page 3, and its text ends on its page `text`."""
    return ("\\contentsline {chapter}{\\numberline {1}Small numbers}{3}{section*.2}%\n"
            f"\\contentsline {{chapter}}{{Solutions}}{{{pages + 3}}}{{section*.9}}%\n"
            + "\n".join(f"\\chbfigpage{{fig-a}}{{{m}}}" for m in marks)
            + (f"\n\\chbtextpage{{1}}{{{text + 2}}}" if text else ""))


def test_the_pages_with_no_figure_come_from_the_build(handbook):
    root = handbook({**MOVING, Y1: volume(), CH: CHAPTER.format(10)})
    vol = Book(root).volume("Y1")
    budget.record(root, vol, _toc(5, marks=(1, 3, 3, 5, 9), text=4), 20)       # pages 1 and 9 are not of the chapter
    c = row(root)
    assert (c.pages, c.text_pages, c.pages_from, c.bare) == (5, 4, "build", [2, 4])      # page 5 has the problems
    msg = bar(root)[0][2]
    assert "1 figure on 4 pages of the text (counted in the last build), and the bar is 4" in msg
    assert "no figure on 2 pages of the text in the last build (2, 4)" in msg
    # a change of the text moves the figures: the pages are scaled, and the pages with no figure are not known
    root = handbook({PAIRS: pairs("One more sentence.")})
    c = row(root)
    assert c.pages_from == "build" and c.bare is None
    assert c.how == "scaled from the 4 pages of its last build by its words"
    # a build of an older chb has no marks, or no mark of the text: the text has its part of the pages by its words
    for marks in ((), (3, 4)):
        budget.record(root, Book(root).volume("Y1"), _toc(20, marks), 20)
        c = row(root)
        assert c.bare is None and 1 <= c.text_pages < c.pages == 20
        assert c.how == "counted in the last build, and the part of the text by its words"


def test_the_bar_is_a_mean_over_the_text(handbook, capsys):
    """Two figures on one page and none on the next meet the bar of the undergraduate level, and the count names the
    page. The pages of the notes and their figures do not count. An elementary chapter needs one on each page."""
    files = {**MOVING, CH: CHAPTER.format(9), "figs/Y1/line.py": program("three-views"),
             "content/Y1-counting/01-small-numbers/notes.md":
             "---\ntitle: Notes\n---\n\n" + BLOCK.format("line", "").replace("fig:line", "fig:line-notes"),
             PAIRS: pairs(BLOCK.format("line", "interactive=dots"))}
    root = handbook({**files, Y1: volume("undergraduate")})
    budget.record(root, Book(root).volume("Y1"), _toc(6, marks=(3, 3, 6), text=2), 20)
    c = row(root)
    assert (c.figures, c.pages, c.text_figures, c.text_pages, c.bare) == (3, 6, 2, 2, [2])
    assert [m for *_, m in bar(root)] == ["chapter 1 is under the figure bar of the level undergraduate: 1 moving "
                                          "figure, and the bar is 3"]
    assert main(["figs", "--root", root, "--count", "--volume", "Y1"]) == 0
    out = capsys.readouterr().out
    assert "Pages of the text with no figure, for the reader." in out and "\n  1: 2\n" in out
    root = handbook({**files, Y1: volume("elementary")})
    assert [m.split(": ", 1)[1] for *_, m in bar(root)] == ["no figure on 1 page of the text in the last build (2)"]
    assert main(["figs", "--root", root, "--count", "--volume", "Y1"]) == 0
    assert "for the reader" not in capsys.readouterr().out


# ------------------------------------------------------------------ the bar in chb check
def test_under_the_bar_is_a_warning_in_a_draft_and_a_fault_after(handbook):
    root = handbook({CH: CHAPTER.format(3), Y1: volume(status="draft")})
    want = ("chapter 1 is under the figure bar of the level elementary: 1 figure on 3 pages of the text (the "
            "budget, and the part of the text by its words), and the bar is 3; 0 moving figures, and the bar is 1")
    assert bar(root) == [("warning", CH, want)]
    assert main(["check", "--root", root, "--volume", "Y1"]) == 0
    root = handbook({CH: CHAPTER.format(3), Y1: volume(status="complete")})
    assert bar(root) == [("fault", CH, want)]
    assert main(["check", "--root", root, "--volume", "Y1"]) == 1


def test_a_chapter_that_meets_the_bar(handbook):
    root = handbook({**MOVING, CH: CHAPTER.format(2), Y1: volume(status="complete"),
                     "figs/Y1/line.py": program("graph"),
                     PAIRS: pairs(BLOCK.format("line", "interactive=dots"))})
    assert bar(root) == []


@pytest.mark.parametrize(("level", "lacks"), [
    ("middle", ["no figure of the kind three-views", "0 moving figures, and the bar is 1"]),
    ("high", ["no figure of the kind three-views", "no figure of the kind energy-profile or graph",
              "no figure of the kind apparatus", "0 moving figures, and the bar is 3"]),
    ("undergraduate", ["no figure of the kind three-views", "0 moving figures, and the bar is 3"]),
    ("graduate", ["no figure of the kind map", r"1 figure in \d+ words, and the bar is 2"]),
    ("research", ["no figure of the kind map"]),
])
def test_the_bar_of_each_level(handbook, level, lacks):
    root = handbook({CH: CHAPTER.format(1), Y1: volume(level), PAIRS: pairs(" ".join(["word"] * 850))})
    got = bar(root)[0][2].split(": ", 1)[1].split("; ")
    assert len(got) == len(lacks)
    for x in lacks:
        assert any(re.fullmatch(x, g) for g in got), (x, got)


def test_a_planned_moving_figure_does_not_meet_the_bar(handbook):
    root = handbook({CH: CHAPTER.format(1), Y1: volume(),
                     PAIRS: pairs(BLOCK.format("y1-dots", "interactive=later"))})
    assert bar(root)[0][2].endswith("0 moving figures and 1 planned, and the bar is 1")


def test_a_chapter_can_have_a_reason(handbook):
    root = handbook({CH: "title: Small numbers\n# chb:allow F004 one picture is the lesson here\nbudget: 3\n"
                         "concepts: [set]\n", Y1: volume(status="complete")})
    assert bar(root) == []


# ------------------------------------------------------------------ chb figs --count
def test_the_command_prints_the_count(handbook, capsys):
    root = handbook({CH: CHAPTER.format(3), Y1: volume(), "figs/Y1/y1-two.py": program()})
    before = sorted(os.listdir(root))
    assert main(["figs", "--root", root, "--count", "--volume", "Y1"]) == 0
    out = capsys.readouterr().out
    assert ("Y1 Counting (elementary, draft). The bar of a chapter: 1 for each page of the text as a mean, 1 on "
            "each page of the text, 1 moving.") in out
    assert re.search(r"^1 +Small numbers +1 +3\* +1 +3\* +0\.33 +- +\d+ +0 +under$", out, re.M)
    assert "* pages of the budget, because no build counted the chapter" in out
    assert "  1: drawing 1\n" in out
    assert "Figures with no kind: y1-two" in out and "Figures that no text uses: y1-two" in out
    assert "Y2" not in out and sorted(os.listdir(root)) == before          # it draws nothing
    assert main(["figs", "--root", root, "--count", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert [v["volume"] for v in data] == ["Y1", "Y2"]
    ch = data[0]["chapters"][0]
    assert (ch["figures"], ch["pages"], ch["pages_from"], ch["kinds"]) == (1, 3, "budget", {"drawing": 1})
    assert len(ch["under"]) == 2 and data[0]["no_kind"] == ["y1-two"]


def test_front_and_back_matter_have_a_row_when_they_have_a_figure(handbook, capsys):
    root = handbook({"content/Y1-counting/00-front/01-preface.md":
                     "---\ntitle: Preface\n---\n\nHello.\n\n" + BLOCK.format("y1-dots", "")})
    cs = figbar.count(root, Book(root).volume("Y1"), ["Y1"])
    assert [(c.title, c.figures) for c in cs] == [("Small numbers", 1), ("front matter", 1)]


def test_the_kinds_are_in_the_docs():
    with open(os.path.join(os.path.dirname(__file__), "..", "docs", "figures.md"), encoding="utf-8") as f:
        text = f.read()
    assert [k for k in KINDS if f"| `{k}` |" not in text] == []


# ------------------------------------------------------------------ the mark of a figure in a build
@pytest.mark.skipif(not all(shutil.which(t) for t in ("pandoc", "tectonic", "pdfseparate", "pdftocairo")),
                    reason="needs pandoc, tectonic and poppler")
def test_a_build_keeps_the_pages_of_the_figures(handbook):
    """The picture that does not fit on the page counts on the next page, where the PDF has it."""
    tall = 'KIND = "drawing"\n\n\ndef tikz():\n    return r"\\fill (0,0) rectangle (4,14);"\n'
    text = "\n\n".join(["Count the dots once more, and say each number aloud before you go on to the next one."] * 28)
    root = handbook({"figs/Y1/tall.py": tall, PAIRS: pairs(text + "\n", BLOCK.format("tall", "width=1"))})
    assert main(["build", "--root", root, "--volume", "Y1", "--formats", "pdf", "--version", "0.1.0"]) == 0
    c = row(root)
    with open(budget.path(root, "Y1"), encoding="utf-8") as f:
        ch = json.load(f)["chapters"]["1"]
    pdf = os.path.join(root, "build", "Y1-counting-0.1.0.pdf")
    body = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout.split("\f")
    first = next(i for i, p in enumerate(body) if "Three dots in a row." in p)
    pic = next(i for i, p in enumerate(body) if re.search(r"Figure 1\.2", p) and "A picture." in p)
    assert ch["figures"] == [1, pic - first + 1]
    assert c.pages_from == "build" and pic - first + 1 not in c.bare and 1 not in c.bare
    last = next(i for i, p in enumerate(body) if i >= first and re.search(r"^ *Notes", p, re.M))
    assert ch["text"] in (last - first, last - first + 1) and ch["text"] < ch["pages"]
