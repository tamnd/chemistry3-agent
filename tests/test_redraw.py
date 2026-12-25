"""Tests of chb/redraw.py: a picture with an old record, drawn again and compared (F003 and F010 of chb check).

    uv run pytest tests/test_redraw.py
"""

from __future__ import annotations

import json
import os
import re
import subprocess

import pytest
from conftest import write

from chb import figs, redraw
from chb.__main__ import main
from chb.book import Book
from chb.check import check

SQUARE = '''
from _y1 import SIDE


ALT = "Three dots."


def tikz():
    return rf"\\draw (0,0) rectangle ({SIDE},{SIDE}) node {{A}};"
'''
PLOT = '''
from _y1 import SIDE

from chb.figlib import figure

ALT = "A line."


@figure("y1-plot", size=(2, 1.5), kind="graph", alt=ALT, backend="mpl")
def plot(fig):
    ax = fig.add_subplot()
    ax.plot([0, SIDE], [0, 1])
    ax.set_xlabel("time")
'''


@pytest.fixture
def root(handbook, monkeypatch):
    """A handbook with two programs that share the helper _y1.py, drawn by `chb figs`."""
    pytest.importorskip("matplotlib")
    monkeypatch.setattr(redraw, "_USED", 0.0)
    r = handbook({"figs/Y1/_y1.py": "SIDE = 2\n", "figs/Y1/y1-dots.py": SQUARE, "figs/Y1/y1-plot.py": PLOT})
    assert figs.run(r, "Y1") == (2, [])
    assert found(r) == []
    return r


def found(root: str) -> list[tuple[str, str, str]]:
    return [(d.code, d.level, d.path) for d in check(Book(root)) if d.code in ("F003", "F010")]


def text(root: str, rel: str) -> str:
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return f.read()


BOTH = ["figs/Y1/y1-dots.py", "figs/Y1/y1-plot.py"]


def test_a_change_of_a_helper_that_does_not_reach_the_drawing_is_a_warning(root, capsys):
    """The case of 2026-12-22: a helper got a new function for another figure, and four pictures of F4 were faults."""
    was = {n: text(root, f"figs/Y1/{n}.svg") for n in ("y1-dots", "y1-plot")}
    write(root, {"figs/Y1/_y1.py": "SIDE = 2\nOTHER = 3        # for another figure\n"})
    assert found(root) == [("F010", "warning", p) for p in BOTH]
    assert {n: text(root, f"figs/Y1/{n}.svg") for n in was} == was         # chb check writes nothing
    assert main(["figs", "--old", "--root", root]) == 0
    assert capsys.readouterr().out.split() == ["figs/Y1/y1-dots.svg", "figs/Y1/y1-plot.svg"]
    assert main(["figs", "--renew", "--root", root]) == 0
    assert capsys.readouterr().out.split() == ["figs/Y1/y1-dots.svg", "figs/Y1/y1-plot.svg"]
    assert found(root) == []
    for n, old in was.items():                                             # only the hash is new
        new = text(root, f"figs/Y1/{n}.svg")
        assert new != old and re.sub('"sha256": "[0-9a-f]+"', "", new) == re.sub('"sha256": "[0-9a-f]+"', "", old)


def test_the_same_drawing_is_kept(root, monkeypatch):
    """O1 had 345 old records, and each check drew the 345 pictures again."""
    drawn = []
    real = redraw._run
    monkeypatch.setattr(redraw, "_run", lambda r, c, names, *a: drawn.append(sorted(names)) or real(r, c, names, *a))
    write(root, {"figs/Y1/_y1.py": "SIDE = 2\nOTHER = 3\n"})
    old = [(p, "") for p in figs.programs(root, "Y1")]
    first = redraw.look(root, old)
    assert first == redraw.look(root, old) and drawn == [["y1-dots", "y1-plot"]]
    assert all(f.same for f in first.values())
    write(root, {"figs/Y1/y1-plot.py": PLOT.replace("[0, 1]", "[0, 9]")})
    for n in (2, 3):            # another drawing is drawn again each time
        out = redraw.look(root, old)
        assert out["y1-plot", ""].other and out["y1-dots", ""].same
        assert len(drawn) == n and drawn[-1] == ["y1-plot"]


def test_a_change_of_a_helper_that_changes_the_drawing_is_a_fault(root, capsys):
    was = text(root, "figs/Y1/y1-dots.svg")
    write(root, {"figs/Y1/_y1.py": "SIDE = 2.01\n"})
    got = [d for d in check(Book(root)) if d.code in ("F003", "F010")]
    assert [(d.code, d.level, d.path) for d in got] == [("F003", "fault", p) for p in BOTH]
    assert "another version of its program" in got[0].msg and "the picture is another one" in got[0].msg
    assert main(["figs", "--renew", "--root", root]) == 0
    out = capsys.readouterr()
    assert out.out == "" and "0 records renewed, 2 pictures need chb figs" in out.err
    assert text(root, "figs/Y1/y1-dots.svg") == was
    assert figs.run(root, "Y1") == (0, []) and found(root) == []           # chb check left the drawings in the store


def test_a_new_alt_text_is_a_fault(root):
    write(root, {"figs/Y1/y1-plot.py": PLOT.replace("A line.", "A line that goes up.")})
    got = [d for d in check(Book(root)) if d.code in ("F003", "F010")]
    assert [d.code for d in got] == ["F003"] and "its alt text is another one" in got[0].msg


def test_a_program_that_fails_keeps_its_fault(root):
    write(root, {"figs/Y1/_y1.py": "SIDE = 2\nraise ValueError('no table')\n"})
    got = [d for d in check(Book(root)) if d.code in ("F003", "F010")]
    assert [d.code for d in got] == ["F003", "F003"]
    assert "chb could not draw it again to compare: ValueError: no table" in got[0].msg


def test_a_program_that_does_not_end_keeps_its_fault(root, monkeypatch):
    write(root, {"figs/Y1/_y1.py": "import time\nSIDE = 2\ntime.sleep(60)\n"})
    monkeypatch.setenv("CHB_REDRAW_SECONDS", "3")
    items = [(p, "") for p in figs.programs(root, "Y1")]
    got = redraw.look(root, items)
    assert {f.unknown for f in got.values()} == {"the drawing did not end in 3 seconds"}
    assert not any(f.same for f in got.values())
    got = redraw.look(root, items)                  # the time is for the whole check, not for each volume
    assert {f.unknown for f in got.values()} == {"the 3 seconds for the drawings of one check are over"}


def test_no_tectonic_keeps_the_fault_of_a_tikz_picture(root, monkeypatch, tmp_path_factory):
    write(root, {"figs/Y1/_y1.py": "SIDE = 2  # two\n"})
    monkeypatch.setenv("PATH", str(tmp_path_factory.mktemp("empty")))
    monkeypatch.setattr(figs, "_RENDERER", ["none"])
    p = next(p for p in figs.programs(root, "Y1") if p.name == "y1-dots")
    f = redraw.look(root, [(p, "")])["y1-dots", ""]
    assert not f.same and "tectonic is not on PATH" in f.unknown


def test_the_picture_of_a_language(root):
    write(root, {"i18n/vi/figs/Y1/y1-plot.yaml": "time: thời gian\nA line.: Một đường.\n"})
    figs.run(root, "Y1", lang="vi")
    p = next(p for p in figs.programs(root, "Y1") if p.name == "y1-plot")
    assert redraw.look(root, [(p, ".vi")]) == {}
    write(root, {"figs/Y1/_y1.py": "SIDE = 2  # two\n"})
    assert redraw.look(root, [(p, ".vi")])["y1-plot", ".vi"].same
    write(root, {"i18n/vi/figs/Y1/y1-plot.yaml": "time: giờ\nA line.: Một đường.\n"})
    assert redraw.look(root, [(p, ".vi")])["y1-plot", ".vi"].other
    write(root, {"i18n/vi/figs/Y1/y1-plot.yaml": "# read again\ntime: thời gian\nA line.: Một đường.\n"})
    new, left = redraw.renew(root)
    assert new == ["figs/Y1/y1-dots.svg", "figs/Y1/y1-plot.svg", "figs/Y1/y1-plot.vi.svg"] and left == []
    rec = figs.read_record(os.path.join(root, "figs/Y1/y1-plot.vi.svg"))
    assert rec["sidecar"] == figs.sidecar_hash(root, p, ".vi") and figs.stale(root, p, ".vi") == ""


# ---------------------------------------------------------------------------------------------- two drawings
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="20pt" height="9pt">'
       '<defs><g id="glyph-0-1"><path d="M 0 0 L 1 1"/></g><g id="glyph-0-2"><path d="M 0 0 L 2 1"/></g>'
       '<clipPath id="c1"><rect x="0" y="0" width="9" height="9"/></clipPath></defs>'
       '<g clip-path="url(#c1)"><path d="M 1 2 L 3.25 4" fill="none" stroke="#1f3a5f" stroke-width="0.6" '
       'transform="matrix(1 0 0 -1 5 7)"/></g>'
       '<g fill="#000000"><use xlink:href="#glyph-0-1" x="3" y="4"/><use xlink:href="#glyph-0-2" x="5" y="4"/></g>'
       '</svg>')


@pytest.mark.parametrize("old, new", [
    ("glyph-0-", "glyph0-"),                                             # other names of the letters
    ('"c1"', '"c9"'), ("url(#c1)", "url( '#c1' )"),
    ('x="3" y="4"', 'y="4" x="3"'),                                      # another order of the attributes
    ("3.25", "3.27"), ("5 7)", "5.03 7)"), ("0.6", "0.601"),             # other last decimals
    ("#1f3a5f", "#1f3a60"),                                              # a half that rounds the other way
    ("M 1 2 L", "M1,2 L"),
])
def test_the_same_drawing_from_another_computer(old, new):
    other = SVG.replace(old, new) if old != '"c1"' else SVG.replace('"c1"', '"c9"').replace("#c1", "#c9")
    assert other != SVG and redraw.difference(SVG, other) == ""


@pytest.mark.parametrize("old, new", [
    ("L 1 1", "L 1 2"),                                                  # another outline of a letter
    ('xlink:href="#glyph-0-1" x="3"', 'xlink:href="#glyph-0-2" x="3"'),  # another letter
    ("3.25", "3.4"), ("#1f3a5f", "#1f3a61"), ("#1f3a5f", "#1f3b6f"),
    ("matrix(1 ", "matrix(1.01 "), ("5 7)", "5.2 7)"), ('"0.6"', '"0.7"'),
    ('width="9"', 'width="8"'),                                          # another clip
    ('<use xlink:href="#glyph-0-1" x="3" y="4"/>', ""),
])
def test_another_drawing(old, new):
    assert SVG.replace(old, new) != SVG and redraw.difference(SVG, SVG.replace(old, new))


def test_the_words_name_the_first_difference():
    assert redraw.difference(SVG, SVG.replace("3.25", "3.4")) == \
        "1 of its 12 parts is different; the first: " \
        "path d=M~~L~~ fill=none stroke=#~ stroke-width=~ transform=m: 3.25 became 3.4"
    assert " became " in redraw.difference(SVG, SVG.replace(' fill="none"', ""))


def boxed(d: str) -> str:
    box = f'<clipPath id="b"><path clip-rule="nonzero" d="{d}"/></clipPath></defs>'
    return SVG.replace("</defs>", box).replace('<g fill="#000000">', '<g clip-path="url(#b)" fill="#000000">')


def test_the_box_of_pdftocairo_round_a_part():
    a = boxed("M 3 0.42 L 9 0.42 L 9 7 L 3 7 Z M 3 0.42 ")
    assert redraw.difference(a, boxed("M 4 0.42 L 9 0.42 L 9 7 L 4 7 Z M 4 0.42 ")) == ""    # the next whole point
    assert redraw.difference(a, boxed("M 6 0.42 L 9 0.42 L 9 7 L 6 7 Z M 6 0.42 "))          # another box
    assert redraw.difference(a, SVG) == "" == redraw.difference(SVG, a)                      # it cuts nothing
    exact = boxed("M 3.5 0.42 L 9.5 0.42 L 9.5 7.5 L 3.5 7.5 Z M 3.5 0.42 ")
    assert redraw.difference(exact, SVG)                                                     # a clip of the program


def test_letters_that_pdftocairo_leaves_out_stop_the_drawing(monkeypatch, tmp_path):
    monkeypatch.setattr(figs, "_compile_doc", lambda code, items, outdir: [])
    done = subprocess.CompletedProcess([], 0, None, "Syntax Error (2625): No font in show/space\n")
    monkeypatch.setattr(figs.tools, "run", lambda *a, **kw: done)
    with pytest.raises(figs.tools.MissingTool, match="left letters out of y1-a"):
        figs.compile_tikz("Y1", [("y1-a", "")], str(tmp_path))


def test_the_record_does_not_count():
    rec = figs.Record("a", "figs/Y1/a.py", "", sha256="1")
    assert json.loads(rec.json())["sha256"] == "1"
    assert redraw.difference(figs.stamp_svg(SVG, rec), SVG.replace("><", ">\n<", 1)) == ""
