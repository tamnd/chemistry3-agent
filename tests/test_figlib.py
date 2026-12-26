"""Tests of the figure library (chb.figlib) and of the pictures beside the figure programs.

    uv run pytest tests/test_figlib.py
"""

from __future__ import annotations

import json
import math
import os
import shutil
from fractions import Fraction

import numpy as np
import pytest
from conftest import pictures, write

from chb import figlib, figs
from chb.figlib import geom, space, style
from chb.figlib.tikz import Canvas, text_size, tint

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ---------------------------------------------------------------------------------------------- geometry
def test_lines_and_angles():
    p = geom.intersect_lines((0, 0), (1, 1), (2, 0), (-1, 1))
    assert np.allclose(p, (1, 1))
    assert geom.intersect_lines((0, 0), (1, 0), (0, 1), (2, 0)) is None
    assert math.isclose(geom.angle_between((1, 0), (0, 2)), 90)
    assert geom.orient((0, 0), (1, 0), (0, 1)) > 0
    assert np.allclose(geom.rotate((1, 0), 90), (0, 1))
    assert np.allclose(geom.perp((2, 0)), (0, 2)) or np.allclose(geom.unit(geom.perp((2, 0))), (0, 1))


def test_clip_line_to_box():
    a, b = geom.clip_line((0, 0), (1, 1), (-1, 2, -1, 1))
    assert np.allclose(sorted([tuple(a), tuple(b)]), [(-1, -1), (1, 1)])
    assert geom.clip_line((0, 5), (1, 0), (-1, 1, -1, 1)) is None


def test_planes():
    n, d = (1, 2, 2), 6
    x = geom.plane_point(n, d)
    assert math.isclose(np.dot(n, x), d)
    u, v = geom.plane_basis(n)
    assert abs(u @ np.array(n)) < 1e-12 and abs(v @ np.array(n)) < 1e-12 and abs(u @ v) < 1e-12
    patch = geom.plane_patch(n, d, (0, 0, 0), 1.0)
    assert len(patch) == 4 and np.allclose(patch @ np.array(n, float), d)
    box = geom.plane_in_box((0, 0, 1), 0.5, (0, 0, 0), (1, 1, 1))
    assert len(box) == 4 and np.allclose(box[:, 2], 0.5)
    p, w = geom.meet_of_planes((1, 0, 0), 1, (0, 0, 1), 3)
    assert np.isclose(p[0], 1) and np.isclose(p[2], 3) and np.allclose(np.cross(w, (0, 1, 0)), 0)
    assert geom.meet_of_planes((0, 0, 1), 0, (0, 0, 2), 1) is None


def test_exact_algebra():
    M = [[1, 1, 1, 6], [2, 1, -1, 1], [1, -1, 2, 5]]
    assert geom.rank(M) == 3
    R = geom.rref(M)
    assert [row[-1] for row in R] == [1, 2, 3]
    steps = geom.rref_steps(M)
    assert steps[0][0] == "" and steps[-1][1] == R
    assert all(isinstance(x, Fraction) for row in R for x in row)
    assert not any("-1 R" in op or r"1\,R" in op for op, _ in steps)
    assert geom.solve_kind([(1, 1, 1, 6), (2, 1, -1, 1), (1, -1, 2, 5)]) == "one"
    assert geom.solve_kind([(0, 0, 1, 3), (1, 0, 0, 1), (1, 0, 1, 4)]) == "many"
    assert geom.solve_kind([(0, 0, 1, 3), (1, 0, 0, 1), (1, 0, 1, 5)]) == "none"
    assert geom.tex_frac(Fraction(-3, 2)) == r"-\tfrac{3}{2}"
    assert geom.tex_frac(4) == "4"


def test_ticks_and_numbers():
    assert geom.ticks(-2.2, 2.2) == [-2, -1, 0, 1, 2]
    assert geom.nice_step(10) in (1, 2, 2.5)
    assert geom.fmt(0.30000000004) == "0.3" and geom.fmt(-0.0) == "0"


# ---------------------------------------------------------------------------------------------- colours
def test_series_colours_pass_the_check():
    """The series keep a contrast of 3 with white and stay apart for the three kinds of colour blindness."""
    assert style.check_series() == []


def test_colour_helpers():
    assert style.contrast("ink") > 12
    assert style.delta_e("ink", "ink") == 0
    assert style.tint("ink", 1.0).upper() in ("FFFFFF", "#FFFFFF")
    style.use_volume("A1")
    a = style.accent()
    style.use_volume("S1")
    assert style.accent() == a == "0F6868"          # the teal of the site, in every volume
    assert style.shelf_accent("S1") != style.shelf_accent("A1")
    assert style.hexof("teal") == "0F6868" and style.ACCENT_DARK == "7CCFCB"
    pre = style.preamble_colours("A1")
    assert r"\definecolor{accent}{HTML}{0F6868}" in pre and r"\definecolor{mutedtext}{HTML}{4B5563}" in pre
    assert style.contrast("accent") > 4.5
    assert style.contrast("mutedtext") > style.contrast("muted") > 4.5


def test_a_hex_colour_works_in_each_part_of_a_drawing():
    assert tint("#1D4ED8", 0.5) == "{rgb,255:red,142;green,166;blue,236}"
    c = Canvas()
    hue = "#1D4ED8"
    c.point((0, 0), color=hue)
    c.angle((0, 0), (1, 0), (0, 1), color=hue, fill=True)
    c.right_angle((0, 0), (1, 0), (0, 1), color=hue)
    c.tick((1, 0), color=hue)
    c.equal_marks((0, 0), (1, 0), color=hue)
    c.brace((0, 1), (1, 1), "a", color=hue)
    c.region([(0, 0), (1, 0), (0, 1)], color=hue)
    out = c.tikz(4, 3)
    assert out.count("rgb,255") == 8
    assert "[{" not in out          # TikZ takes a colour without a key only when it is a name


def test_labels_have_a_least_size_and_grey_words_are_darker():
    c = Canvas()
    c.axes(0, 3, 0, 2, xlabel="x", ylabel="y", xticks=(1, 2), yticks=(1,))
    c.label((1, 1), r"E_\mathrm{min}", size="footnotesize", color="muted")
    c.label((2, 1), r"U", size="scriptsize")
    c.label((2, 2), r"W", size="large")
    t = figlib.picture(c, 2.5, 1.6)
    assert r"font=\small,text=mutedtext] at" in t and r"{$E_\mathrm{min}$}" in t
    assert t.count(r"font=\footnotesize") == 3          # the numbers on the three ticks keep 8 pt
    assert "scriptsize" not in t and r"font=\large" in t
    assert "text=muted]" not in t
    assert r"\dfrac" not in t                  # no fraction, no change


def test_a_fraction_in_a_label_is_as_large_as_the_label():
    c = Canvas()
    c.axes(0, 3, 0, 2, xticks=(1, 2), xticklabels=[r"\frac{1}{2}", "1"], yticks=())
    c.label((1, 1), r"\frac{L^2}{2 m r^2}", size="footnotesize", color="muted")
    t = figlib.picture(c, 2.5, 1.6)
    assert t.count(r"execute at begin node={\let\frac\dfrac}") == 1     # the label, not the number on the tick
    assert r"{$\frac{L^2}{2 m r^2}$}" in t                                # the text (and its sidecar key) stays
    w, h = text_size(r"$\frac{L^2}{2 m r^2}$", "small", display=True)
    assert h > 2 * text_size("$L$", "small")[1] - 0.2


# ---------------------------------------------------------------------------------------------- space
def test_depth_order_puts_the_far_plane_first():
    cam = space.Camera(30, 20)
    near = space.Poly3(geom.plane_patch((*cam.eye,), 1.0, cam.eye * 1.0, 0.5), {"n": "near"})
    far = space.Poly3(geom.plane_patch((*cam.eye,), -1.0, -cam.eye * 1.0, 0.5), {"n": "far"})
    out = space.order([near, far], [], cam)
    names = [it.style["n"] for it in out if isinstance(it, space.Poly3)]
    assert names == ["far", "near"]


def test_crossing_planes_are_cut():
    cam = space.Camera(-40, 25)
    a = space.Poly3(geom.plane_patch((0, 0, 1), 0, (0, 0, 0), 1.0), {})
    b = space.Poly3(geom.plane_patch((1, 0, 0), 0, (0, 0, 0), 1.0), {})
    out = [it for it in space.order([a, b], [], cam) if isinstance(it, space.Poly3)]
    assert len(out) >= 3          # one of the two planes is cut by the other


def test_the_line_where_planes_meet_is_drawn_over_them():
    for az in range(-180, 180, 30):
        cam = space.Camera(az, 25)
        a = space.Poly3(geom.plane_patch((0, 0, 1), 0, (0, 0, 0), 1.0), {})
        b = space.Poly3(geom.plane_patch((1, 0, 0), 0, (0, 0, 0), 1.0), {})
        line = space.Seg3(np.array([0.0, -1, 0]), np.array([0.0, 1, 0]), {"n": "line"})
        out = space.order([a, b], [line], cam)
        last = max(i for i, it in enumerate(out) if isinstance(it, space.Poly3))
        assert all(i > last for i, it in enumerate(out) if isinstance(it, space.Seg3)), az


def test_best_view_takes_fractions():
    assert space.best_view([(Fraction(1), Fraction(1, 2), Fraction(2))]) == space.best_view([(1, 0.5, 2)])


def test_best_view_sees_no_plane_edge_on():
    normals = [(1, 1, 1), (2, 1, -1), (1, -1, 2)]
    az, el = space.best_view(normals)
    eye = space.Camera(az, el).eye
    assert min(abs(np.dot(geom.unit(n), eye)) for n in normals) > 0.3


# ---------------------------------------------------------------------------------------------- the canvas
def test_canvas_writes_tikz_with_labels_in_the_frame():
    c = Canvas()
    c.polygon([(0, 0), (4, 0), (1, 2)])
    c.points([(0, 0), (4, 0), (1, 2)], ["A", "B", "C"])
    c.angle((0, 0), (4, 0), (1, 2), r"\alpha")
    t = figlib.picture(c, 2.5, 1.6)
    assert t.startswith(r"\begin{tikzpicture}") and t.rstrip().endswith(r"\end{tikzpicture}")
    for s in ("$A$", "$B$", "$C$", r"$\alpha$"):
        assert s in t
    w, h = c.used(2.5, 1.6)
    assert w <= 2.5 + 1e-6 and h <= 1.6 + 1e-6


def test_a_circle_in_the_plane_is_one_short_line():
    c = Canvas()
    c.circle((0, 0), 1, fill="white")
    c.circle((3, 0), 0.5)
    t = figlib.picture(c, 2.5, 1.2)
    assert t.count(" circle (") == 2 and " -- " not in t
    c = Canvas(aspect="auto")
    c.circle((0, 0), 1)
    c.segment((0, 0), (4, 0))
    assert "ellipse [x radius=" in figlib.picture(c, 2.5, 1.2)


def test_text_size_grows_with_the_text():
    assert text_size("$x$")[0] < text_size("$x + y + z$")[0]
    assert text_size("x", "large")[0] > text_size("x", "small")[0]


def test_panels_get_letters():
    a, b = Canvas(), Canvas()
    a.segment((0, 0), (1, 1))
    b.segment((0, 0), (1, 0))
    a.caption, b.caption = "first", "second"
    t = figlib.render([a, b], 4.0, 1.5)
    assert "(a)~first" in t and "(b)~second" in t


def test_figure_decorator_and_make():
    figlib._collect = []
    try:
        @figlib.figure("t1-two", size=(3, 1.2), panels=2)
        def two(a, b):
            a.segment((0, 0), (1, 0))
            b.point((0, 0), "P")
    finally:
        got, figlib._collect = figlib._collect, None
    assert [f.name for f in got] == ["t1-two"] and got[0].function == "two"
    t = figlib.make(got[0])
    assert "$P$" in t and got[0].labels == ["$P$"]
    with pytest.raises(ValueError):
        figlib.figure("t1-tall", size=(3, 5))
    with pytest.raises(ValueError):
        figlib.figure("t1-wide", size=(6, 2))


def test_a_figure_uses_the_accent_or_the_series():
    def both(c):
        c.segment((0, 0), (1, 0), color="accent")
        c.segment((0, 1), (1, 1), color="series2")

    with pytest.raises(ValueError, match="both the accent and the series"):
        figlib.make(figlib.Fig("t1-both", both, (2, 1)))


# ---------------------------------------------------------------------------------------------- the kits
def test_school_kit_counts():
    from chb.figlib import school
    c = Canvas()
    assert len(school.ten_frame(c, 7)) == 7
    assert len(school.dots(c, 6, how="dice")) == 6
    assert len(school.array(c, 3, 4)) == 12
    assert math.isclose(school.tally(c, 8, gap=0.2, group=0.4), school.tally_width(8, gap=0.2, group=0.4))
    pts = school.arrange(6, "dice")
    assert min(np.hypot(p[0] - q[0], p[1] - q[1]) for i, p in enumerate(pts) for q in pts[i + 1:]) > 2 * 0.27
    with pytest.raises(ValueError):
        school.ten_frame(c, 11)


def test_linalg_kit():
    from chb.figlib import linalg
    style.use_volume("A1")
    for rows, kind in (([(1, 1, 1, 6), (2, 1, -1, 1), (1, -1, 2, 5)], "one"),
                       ([(0, 0, 1, 3), (1, 0, 0, 1), (1, 0, 1, 4)], "many"),
                       ([(0, 0, 1, 3), (1, 0, 0, 1), (1, 0, 1, 5)], "none")):
        c = Canvas()
        c.camera = space.Camera(26, 32)
        assert linalg.planes_meet(c, rows, half=1.5, center=(1, 2, 3)) == kind
        assert r"\begin{tikzpicture}" in figlib.picture(c, 2, 2)
    c = Canvas()
    assert math.isclose(linalg.unit_square(c, [[2, 1], [0.5, 1.5]]), 2.5)
    steps = linalg.row_reduction(Canvas(), [[1, 1, 1, 6], [2, 1, -1, 1], [1, -1, 2, 5]])
    assert len(steps) > 3
    r, th = linalg.complex_plane(Canvas(), 2 + 1j)
    assert math.isclose(r, math.sqrt(5)) and math.isclose(th, math.atan2(1, 2))


# ---------------------------------------------------------------------------------------------- programs and pictures
PROG = '''
"""T1, Chapter 1, fig:pair."""
from chb.figlib import figure


@figure("t1-pair", size=(2, 1))
def pair(c):
    c.segment((0, 0), (1, 0))


@figure("t1-lone", size=(2, 1))
def lone(c):
    c.point((0, 0))
'''

TEXT = '''---
title: A section
---

::: figure fig:pair {fig=t1-pair width=0.5}
A pair.
:::
'''


def book(tmp_path) -> str:
    root = str(tmp_path)
    write(root, {"figs/T1/t1-figs.py": PROG, "figs/T1/t1-old.py": "def tikz():\n    return ''\n",
                 "content/T1-test/01-a/01-b.md": TEXT})
    return root


def test_scan_finds_decorated_figures(tmp_path):
    root = book(tmp_path)
    progs = {p.name: p for p in figs.programs(root, "T1")}
    assert set(progs) == {"t1-pair", "t1-lone", "t1-old"}
    assert progs["t1-pair"].function == "pair" and progs["t1-pair"].line == 5
    assert progs["t1-old"].function == ""
    assert figs.known(root, "T1") >= {"t1-pair", "t1-lone"}


def test_known_reads_the_programs_again_only_after_a_change(tmp_path, monkeypatch):
    root, scans, programs = book(tmp_path), [], figs.programs
    monkeypatch.setattr(figs, "programs", lambda *a: scans.append(a) or programs(*a))
    for _ in range(3):
        assert figs.known(root, "T1") == {"t1-pair", "t1-lone", "t1-old"}
    assert len(scans) == 1
    write(root, {"figs/T1/t1-new.py": "def tikz():\n    return ''\n"})           # a new program
    assert "t1-new" in figs.known(root, "T1")
    write(root, {"figs/T1/t1-figs.py": PROG.replace("t1-lone", "t1-alone")})      # a changed one
    assert figs.known(root, "T1") == {"t1-pair", "t1-alone", "t1-old", "t1-new"}
    os.remove(os.path.join(root, "figs/T1/t1-old.py"))                            # one that is gone
    assert figs.known(root, "T1") == {"t1-pair", "t1-alone", "t1-new"}
    assert len(scans) == 4 and figs.known(root, "T2") == set()


def test_the_programs_of_one_name_and_no_helper(tmp_path, monkeypatch):
    root = book(tmp_path)
    write(root, {"figs/T1/t1-kit.py": "X = 1\n", "figs/T1/_t1.py": "import t1kit\n",
                 "figs/T1/t1-file.py": "print('t1-pair')\n", "figs/T1/t1kit.py": "Y = 't1-pair'\n",
                 "figs/T2/t2-one.py": "import t1kit\ndef tikz():\n    return ''\n"})
    every = {p.name for p in figs.programs(root, "T1")}
    assert every == {"t1-pair", "t1-lone", "t1-old", "t1-kit", "t1-file"}      # t1kit is imported, t1-kit is not
    for only in ("t1-pair", "t1-", "kit", "old", "none"):
        assert {p.name for p in figs.programs(root, "T1", only)} == {n for n in every if only in n}
    # with --only, a volume with no such figure is not drawn, so one volume needs no pool of processes
    monkeypatch.setattr(figs, "run_volumes", lambda *a, **k: 1 / 0)
    seen = []
    monkeypatch.setattr(figs, "run_volume", lambda root, code, *a, **k: seen.append(code) or (0, []))
    assert figs.run(root, "all", "t1-lone", 4) == (0, []) and seen == ["T1"]
    assert figs.run(root, "all", "none", 4) == (0, []) and seen == ["T1"]


def test_scan_decorator_on_several_lines(tmp_path):
    prog = ('from chb.figlib import HALF, figure\n\n\n'
            '@figure("t1-long", size=(HALF, 1),\n'
            '        alt="a long text "\n'
            '            "on two lines")\n'
            'def long(c):\n'
            '    c.point((0, 0))\n\n\n'
            '@figure("t1-short", size=(HALF, 1))\n'
            'def short(c):\n'
            '    c.point((0, 0))\n')
    path = tmp_path / "t1-two.py"
    path.write_text(prog)
    found = {p.name: (p.function, p.line) for p in figs.scan(str(path), "T1")}
    assert found == {"t1-long": ("long", 4), "t1-short": ("short", 11)}


def test_uses_where_and_index(tmp_path):
    root = book(tmp_path)
    used = figs.uses(root, "T1")
    assert [(u.label, u.line) for u in used["t1-pair"]] == [("fig:pair", 5)]
    lines = figs.where(root, "fig:pair")
    assert lines[0] == "t1-pair: figs/T1/t1-figs.py:5 (function pair)"
    assert "content/T1-test/01-a/01-b.md:5" in lines[1]
    assert figs.where(root, "t1-lone")[1].strip() == "not used in the text"
    text = figs.index(root, "T1")
    assert "fig:pair" in text and "- t1-lone" in text and "- t1-old" in text


def test_record_round_trip(tmp_path):
    root = book(tmp_path)
    p = next(p for p in figs.programs(root, "T1") if p.name == "t1-pair")
    rec = figs.record(root, p, figs.uses(root, "T1"), alt="a <pair> & more")
    svg = figs.stamp_svg('<svg xmlns="http://www.w3.org/2000/svg">\n<path d="M 1.23456 2 L 3 4"/>\n</svg>\n', rec)
    assert svg.count('<metadata id="m3-figure">') == 1
    assert "<!-- figure t1-pair from figs/T1/t1-figs.py, function pair; fig:pair -->" in svg
    again = figs.stamp_svg(svg, rec)
    assert again == svg                             # a new record replaces the old one
    path = os.path.join(p.folder, "t1-pair.svg")
    open(path, "w").write(svg)
    got = figs.read_record(path)
    assert got == json.loads(rec.json())
    assert got["source"] == "figs/T1/t1-figs.py" and got["function"] == "pair" and got["labels"] == ["fig:pair"]
    assert got["alt"] == "a <pair> & more"


def test_a_picture_that_is_not_drawn_again_takes_the_alt_of_its_program(tmp_path):
    """chb figs writes the record of a picture from the cache (not drawn again) with the alt of its program when the
    old record has none, as for a picture of the store or of an older chb (F006 of md.py reads the record)."""
    root = book(tmp_path)
    prog = os.path.join(root, "figs", "T1", "t1-figs.py")
    text = open(prog, encoding="utf-8").read()
    text = text.replace('size=(2, 1))\ndef pair', 'size=(2, 1), alt="Two dots.")\ndef pair')
    open(prog, "w", encoding="utf-8").write(text)
    p = next(p for p in figs.programs(root, "T1") if p.name == "t1-pair")
    base = os.path.join(figs.cache_dir(root, "T1"), "t1-pair")
    os.makedirs(os.path.dirname(base), exist_ok=True)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1pt" height="1pt"></svg>\n'
    for e, body in ((".pdf", "%PDF-1.5\n"), (".svg", svg), (".hash", figs.stamp(p))):
        open(base + e, "w").write(body)
    open(os.path.join(p.folder, "t1-pair.svg"), "w").write(figs.stamp_svg(svg, figs.record(root, p, {})))
    assert figs.current(root, p) and "alt" not in figs.read_record(os.path.join(p.folder, "t1-pair.svg"))
    assert figs.run_volume(root, "T1", only="t1-pair") == (0, [])
    assert figs.read_record(os.path.join(p.folder, "t1-pair.svg"))["alt"] == "Two dots."


def test_a_picture_from_the_cache_takes_the_new_alt_of_its_program_not_the_old_record(tmp_path, monkeypatch):
    """Handbook #589: the alt text of a program changed, an earlier run drew the new picture into the cache, and chb
    figs (0 drawn) wrote the new picture and the new hash with the alt of the old record, so F003 passed and the page
    kept the old alt. The record takes the alt of the program as it is now, and so does the record of a picture of
    a language (chb figs --lang gives no alts). An old record of the same program keeps its alt with no run of the
    program."""
    root = book(tmp_path)
    prog = os.path.join(root, "figs", "T1", "t1-figs.py")
    text = open(prog, encoding="utf-8").read()
    text = text.replace('size=(2, 1))\ndef pair', 'size=(2, 1), alt="Old dots.")\ndef pair')
    open(prog, "w", encoding="utf-8").write(text)
    old = figs.record(root, next(p for p in figs.programs(root, "T1") if p.name == "t1-pair"), {}, alt="Old dots.")
    open(prog, "w", encoding="utf-8").write(text.replace("Old dots.", "New dots."))
    p = next(p for p in figs.programs(root, "T1") if p.name == "t1-pair")
    assert old.sha256 != figs.source_hash(p)
    base = os.path.join(figs.cache_dir(root, "T1"), "t1-pair")
    os.makedirs(os.path.dirname(base), exist_ok=True)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1pt" height="1pt"></svg>\n'
    for e, body in ((".pdf", "%PDF-1.5\n"), (".svg", svg), (".hash", figs.stamp(p))):    # drawn by an earlier run
        open(base + e, "w").write(body)
    pic = os.path.join(p.folder, "t1-pair.svg")
    open(pic, "w").write(figs.stamp_svg(svg, old))
    assert figs.current(root, p) and figs.read_record(pic)["alt"] == "Old dots."
    assert figs._alt_now(p, {}) == "New dots."           # the call of run_lang, with the old English record
    assert figs.run_volume(root, "T1", only="t1-pair") == (0, [])
    assert figs.read_record(pic)["alt"] == "New dots." and figs.read_record(pic)["sha256"] == figs.source_hash(p)
    open(pic, "w").write(figs.stamp_svg(svg, figs.record(root, p, {}, alt="Kept.")))
    real, loads = figs._load, []
    monkeypatch.setattr(figs, "_load", lambda *x: loads.append(x) or real(*x))
    assert figs._alt_now(p, {}) == "Kept." and loads == []     # the record of this program: no run of it
    assert figs._alt_now(p, {}, {"t1-pair": "Drawn."}) == "Drawn."


def test_small_svg_rounds_numbers():
    out = figs.small_svg('<svg width="10.123456">\n   <path d="M 1.23456 2.0001 L 3 4"/>  </svg>')
    assert 'd="M 1.23 2 L 3 4"' in out and 'width="10.123pt"' in out
    out = figs.small_svg('<svg><path fill="none" stroke-linecap="butt" stroke-opacity="1" '
                         'stroke="rgb(78.823853%, 80.784607%, 83.921814%)" d="M 0 0"/></svg>')
    assert '<path fill="none" stroke="#c9ced6" d="M 0 0"/>' in out


def test_pictures_beside_programs_must_be_current(tmp_path):
    root = book(tmp_path)
    p = next(p for p in figs.programs(root, "T1") if p.name == "t1-pair")
    assert "missing" in figs.stale(root, p)
    path = os.path.join(p.folder, "t1-pair.svg")
    open(path, "w").write('<svg xmlns="http://www.w3.org/2000/svg"></svg>\n')
    assert "no record" in figs.stale(root, p)
    svg = open(path).read()
    open(path, "w").write(figs.stamp_svg(svg, figs.record(root, p, {})))
    assert figs.stale(root, p) == ""
    with open(p.path, "a") as f:
        f.write("# a change\n")
    assert "another version of its program" in figs.stale(root, p)
    helper = os.path.join(p.folder, "_t1.py")      # a helper is part of the programs that import it
    svg = open(path).read()
    open(path, "w").write(figs.stamp_svg(svg, figs.record(root, p, {})))
    open(helper, "w").write("X = 1\n")
    assert figs.stale(root, p) == ""
    with open(p.path, "a") as f:
        f.write("import _t1  # noqa: F401\n")
    open(path, "w").write(figs.stamp_svg(svg, figs.record(root, p, {})))
    assert figs.stale(root, p) == ""
    open(helper, "w").write("X = 2\n")
    assert "another version" in figs.stale(root, p)


def test_check_reports_a_stale_picture(handbook):
    from chb.book import Book
    from chb.check import check
    root = handbook()
    assert not [d for d in check(Book(root)) if d.code == "F003"]
    with open(os.path.join(root, "figs/Y1/y1-dots.py"), "a") as f:
        f.write("# a change\n")
    got = [(d.code, d.path) for d in check(Book(root)) if d.code == "F003"]
    assert got == [("F003", "figs/Y1/y1-dots.py")]
    open(os.path.join(root, "figs/Y1/y1-dots.svg"), "w").write('<svg xmlns="http://www.w3.org/2000/svg"></svg>\n')
    got = [(d.code, d.level, d.msg) for d in check(Book(root)) if d.code == "F003"]
    assert got == [("F003", "warning", "1 picture of figs/Y1/ has no record of the program")]


def test_check_reports_a_picture_whose_record_has_other_labels(handbook):
    """On 2026-12-21 the handbook had 376 pictures (188 programs, English and vi) drawn before their figure blocks had
    labels: the records said "no label", and each run of chb figs changed them. F003 now finds them."""
    from chb.book import Book
    from chb.check import check

    root = handbook()
    assert figs.label_drift(figs.programs(root, "Y1")[0], figs.uses(root, "Y1")) == []
    index = os.path.join(root, "content/Y1-counting/01-small-numbers/index.md")
    text = open(index, encoding="utf-8").read()
    open(index, "w", encoding="utf-8").write(text.replace("fig:dots", "fig:three-dots"))
    svg = os.path.join(root, "figs/Y1/y1-dots.svg")
    vi = os.path.join(root, "figs/Y1/y1-dots.vi.svg")
    old = open(svg, encoding="utf-8").read()
    open(vi, "w", encoding="utf-8").write(old.replace('"labels": ["fig:dots"]', '"labels": []'))

    def f003() -> list[tuple[str, str, str, str]]:
        return [(d.level, d.path, d.msg, d.hint) for d in check(Book(root)) if d.code == "F003"]

    assert f003() == [("fault", "figs/Y1/y1-dots.py", "the record of the picture figs/Y1/y1-dots.svg (and 1 more of "
                       "its pictures) has the labels fig:dots, but the figure blocks of the text have fig:three-dots",
                       "run chb figs --volume Y1, and commit the pictures")]
    pictures(root)              # as chb figs writes the records: the labels of the text
    assert [x[2] for x in f003()] == ["the record of the picture figs/Y1/y1-dots.vi.svg has the labels none, but "
                                      "the figure blocks of the text have fig:three-dots"]
    open(vi, "w", encoding="utf-8").write(open(svg, encoding="utf-8").read())
    assert f003() == []


def test_text_may_use_a_decorated_figure(handbook):
    from chb.book import Book
    from chb.check import check
    root = handbook({"figs/Y1/y1-dots.py": None,
                     "figs/Y1/y1-many.py": '''
from chb.figlib import figure


@figure("y1-dots", size=(2, 1))
def dots(c):
    c.point((0, 0))
'''})

    pictures(root)
    assert not [d for d in check(Book(root)) if d.code in ("F001", "F003")]


def test_a_change_of_a_helper_draws_the_figure_again(tmp_path, monkeypatch):
    root = str(tmp_path)
    write(root, {
        "figs/T2/header.py": "SIDE = 1\n",
        "figs/T2/_t2.py": "WIDTH = '0.4pt'\n",
        "figs/T2/t2-square.py": '''
            from header import SIDE

            def tikz():
                return rf"\\draw (0,0) rectangle ({SIDE},{SIDE});"
            ''',
        "figs/T2/t2-dot.py": '''
            from _t2 import WIDTH  # noqa: F401
            from chb.figlib import figure

            @figure("t2-dot", size=(1, 1))
            def dot(c):
                c.point((0, 0))
            ''',
    })
    names = {p.name: p for p in figs.programs(root, "T2")}
    assert set(names) == {"t2-square", "t2-dot"}               # header.py is a helper, not a figure
    sq, dot = names["t2-square"], names["t2-dot"]
    assert [os.path.basename(f) for f in figs.helpers(sq)] == ["header.py"]     # only what it imports
    assert [os.path.basename(f) for f in figs.helpers(dot)] == ["_t2.py"]
    drawn, failed = figs.run(root, "T2")
    assert (drawn, failed) == (2, [])
    assert figs.run(root, "T2") == (0, [])
    write(root, {"figs/T2/header.py": "SIDE = 2\n"})
    assert not figs.current(root, sq) and figs.stale(root, sq)
    assert figs.run(root, "T2") == (1, [])
    write(root, {"figs/T2/_t2.py": "WIDTH = '0.8pt'\n"})
    assert figs.run(root, "T2") == (1, [])                     # only t2-dot imports _t2
    # a new helper that no figure imports yet makes no figure stale (S6 #719 drew all its figures again)
    write(root, {"figs/T2/_new.py": "X = 1\n"})
    assert figs.run(root, "T2") == (0, []) and not figs.stale(root, sq) and not figs.stale(root, dot)
    monkeypatch.setattr(figs, "_library", lambda: "a new style")   # a change of chb.figlib
    assert not figs.current(root, dot) and figs.current(root, sq)


def test_a_change_of_a_data_file_makes_the_picture_stale(tmp_path):
    """A program that reads a table of data/ or an output of sims/ is from those files too: before, a new table left
    the old picture with a current hash (F003 passed)."""
    root = str(tmp_path)
    write(root, {
        "figs/T6/_t6.py": '''
            import os

            HERE = os.path.dirname(os.path.abspath(__file__))
            DATA = os.path.join(HERE, "..", "..", "data", "T6", "metals", "extract")


            def rows():
                return [open(os.path.join(DATA, f), encoding="utf-8").read().split() for f in sorted(os.listdir(DATA))]
            ''',
        "figs/T6/t6-plot.py": '''
            import json
            import os

            from _t6 import HERE, rows

            RUN = json.load(open(os.path.join(HERE, "../../sims/T6/fall/out/summary.json"), encoding="utf-8"))


            def tikz():
                return rf"\\draw (0,0) -- ({len(rows())},{RUN['t']});"
            ''',
        "figs/T6/t6-word.py": '''
            def tikz():
                return r"\\node {T6};" + "\\node {" + "data" + "};"
            ''',
        "data/T6/metals/extract/zinc.csv": "1 2\n",
        "data/T6/metals/extract/iron.csv": "1\n",
        "data/T6/metals/fetch.py": "URL = 'https://example.org'\n",
        "sims/T6/fall/out/summary.json": '{"t": 1}\n',
        "sims/T6/fall/out/steps.csv": "0\n",
        "sims/T6/fall/main.go": "package main\n",
    })
    names = {p.name: p for p in figs.programs(root, "T6")}
    plot, word = names["t6-plot"], names["t6-word"]
    # a folder whose files the program does not name (it lists them) gives all its files
    assert figs.data_files(plot) == ["data/T6/metals/extract/iron.csv", "data/T6/metals/extract/zinc.csv",
                                     "sims/T6/fall/out/summary.json"]
    assert figs.data_files(word) == []
    assert figs.run(root, "T6") == (2, [])
    assert not figs.stale(root, plot)
    write(root, {"sims/T6/fall/main.go": "package main\n\nfunc main() {}\n",
                 "sims/T6/fall/out/steps.csv": "0\n1\n", "data/T6/metals/fetch.py": "URL = ''\n"})
    assert not figs.stale(root, plot) and figs.run(root, "T6") == (0, [])
    write(root, {"data/T6/metals/extract/iron.csv": "1\n2\n"})
    assert "the data files that they read" in figs.stale(root, plot) and not figs.stale(root, word)
    assert figs.run(root, "T6") == (1, []) and not figs.stale(root, plot)
    write(root, {"sims/T6/fall/out/summary.json": '{"t": 2}\n'})
    assert figs.stale(root, plot) and figs.run(root, "T6") == (1, [])
    # a record of phb 0.1.6 has no data files in its hash: a fault, and chb figs --rehash writes the new hash
    svg = os.path.join(root, "figs", "T6", "t6-plot.svg")
    text = open(svg, encoding="utf-8").read()
    old, new = figs.source_hash(plot, data=False), figs.source_hash(plot)
    assert old != new and new in text and figs.source_hash(word, data=False) == figs.source_hash(word)
    open(svg, "w", encoding="utf-8").write(text.replace(new, old))
    assert "another version of its program" in figs.stale(root, plot) and not figs.legacy_pictures(plot)
    assert figs.rehash(root, "T6") == ["figs/T6/t6-plot.svg"] and figs.rehash(root, "T6") == []
    assert open(svg, encoding="utf-8").read() == text and not figs.stale(root, plot)


@pytest.mark.parametrize("code", ["F1", "F2", "F3", "F4", "P1", "P2"])
def test_the_code_of_a_volume_is_a_plain_word_too(tmp_path, code):
    """A new folder data/F2/ made 42 pictures stale (handbook #515): their programs read a table of data/P1/ and have
    "F2" as the molecule of fluorine. The code counts as a folder when the program has it in a path, or names a file or
    a folder in it."""
    other = "P2" if code == "P1" else "P1"
    for rel in (f"data/{code}/labels/extract/a.csv", f"data/{code}/labels/extract/b.csv", f"sims/{code}/run/out.csv",
                f"data/{other}/curve/extract/c.csv"):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n1\n")
    folder = tmp_path / "figs" / "T6"
    folder.mkdir(parents=True)
    head = "import os\nfrom pathlib import Path\nROOT = Path(__file__).parents[2]\n"

    def read(*lines):
        p = folder / "t6-a.py"
        p.write_text(head + "\n".join(lines) + "\n")
        return figs.data_files(figs.Program("T6", "t6-a", str(p)))

    both = [f"data/{code}/labels/extract/a.csv", f"data/{code}/labels/extract/b.csv"]
    curve = f'T = ROOT / "data" / "{other}" / "curve" / "extract" / "c.csv"'
    c = [f"data/{other}/curve/extract/c.csv"]
    # a plain word: an entry of a table, a label, a list of names, a fraction in a label
    assert read(curve, f'LENGTH = {{"{code}": 141.2}}', f'print("{code}", LENGTH["{code}"])') == c
    assert read(curve, f'print(", ".join(["{code}", "HF"]), "{code}/HF")') == c
    assert read(curve, f'"""The pictures of data/{other}/ and of {code}."""') == c
    # a file or a folder of it that the program names, in one expression or in two
    assert read(f'name = "labels"\nT = os.path.join(ROOT, "data", "{code}", name, "extract", "a.csv")') == both[:1]
    assert read('DATA = ROOT / "data"', f'read(DATA, "{code}", "labels")') == both
    # a path whose next part the program makes
    assert read(f'DATA = ROOT / "data" / "{code}"\nT = DATA / name') == both
    assert read(f'T = os.path.join(ROOT, "data", "{code}", name)') == both
    assert read(f'T = f"data/{code}/{{name}}/x.csv"') == both
    assert read('DATA = ROOT / "data"', f'T = DATA.joinpath("{code}", name)') == both
    # a path of sims/ names no folder of data/
    assert read(curve, f'S = ROOT / "sims" / "{code}" / name') == [*c, f"sims/{code}/run/out.csv"]


def test_the_helpers_of_a_volume_are_read_once(tmp_path, monkeypatch):
    """The programs of a volume share their helpers. In chb 0.1.6 the search for the folder of a volume read each
    helper again for each program, and the check of the pictures of P1 took minutes."""
    folder = tmp_path / "figs" / "T6"
    folder.mkdir(parents=True)
    for d in ("data/F2/labels", "data/P1/curve"):
        (tmp_path / d).mkdir(parents=True)
        (tmp_path / d / "a.csv").write_text("x\n1\n")
    (folder / "_t6.py").write_text('ROWS = "data/P1/curve/a.csv"\nLENGTH = {"F2": 141.2}\n')
    (folder / "_t6_other.py").write_text('LENGTH = {"F2": 141.2}\n')
    for i in range(8):
        (folder / f"t6-{i}.py").write_text(f"from _t6 import ROWS\nN = {i}\n")
    parse, read = figs.ast.parse, []

    def counted(text, path=""):
        read.append(os.path.basename(path))
        return parse(text, path)

    with monkeypatch.context() as patch:
        patch.setattr(figs.ast, "parse", counted)
        for i in range(8):
            p = figs.Program("T6", f"t6-{i}", str(folder / f"t6-{i}.py"))
            assert figs.data_files(p) == ["data/P1/curve/a.csv"]
            figs.legacy_hash(p)
    # the imports, the words and the paths of a file: at most three times for each
    assert read.count("_t6.py") <= 3 and read.count("_t6_other.py") <= 3


def test_a_program_reads_its_data_from_another_folder(tmp_path, monkeypatch):
    """`chb site sync --root handbook` runs outside the handbook, and the programs open data/... from its root."""
    root = str(tmp_path / "hb")
    write(root, {
        "data/T7/one/extract/x.csv": "1\n",
        "figs/T7/t7-line.py": '''
            with open("data/T7/one/extract/x.csv", encoding="utf-8") as f:
                X = f.read().strip()

            def tikz():
                return rf"\\draw (0,0) -- ({X},0);"
            ''',
    })
    monkeypatch.chdir(tmp_path)
    assert figs.run("hb", "T7") == (1, [])
    assert os.getcwd() == os.path.realpath(tmp_path)


def test_a_record_with_the_hash_of_all_the_helpers_is_current(tmp_path):
    """mhb 0.2.16 and before hashed all the helpers _*.py of the folder. Those records stay current, so no picture
    needs a new commit; `chb figs` writes the new hash."""
    root = str(tmp_path)
    write(root, {
        "figs/T5/_t5.py": "X = 1\n",
        "figs/T5/t5-line.py": '''
            def tikz():
                return r"\\draw (0,0) -- (1,0);"
            ''',
    })
    p = figs.programs(root, "T5")[0]
    assert figs.run(root, "T5") == (1, [])
    svg = os.path.join(root, "figs", "T5", "t5-line.svg")
    text = open(svg, encoding="utf-8").read()
    assert figs.source_hash(p) in text and figs.legacy_hash(p) != figs.source_hash(p)
    open(svg, "w", encoding="utf-8").write(text.replace(figs.source_hash(p), figs.legacy_hash(p)))
    assert figs.stale(root, p) == ""
    # chb check warns (F003), so that a legacy hash does not stay until a writer of another volume runs chb figs
    import types

    from chb import check
    from chb.diag import Diags

    def warnings() -> list[str]:
        d = Diags()
        check._pictures(types.SimpleNamespace(root=root), "T5", d)
        assert not [x for x in d if x.level == "fault"]
        return [f"{x.code} {x.path}: {x.msg} ({x.hint})" for x in d]

    assert warnings() == ["F003 figs/T5/t5-line.svg: 1 picture of figs/T5/ has the hash of mhb 0.2.16 in the record, "
                          "and each run of chb figs writes it again (run chb figs --rehash --volume T5, and commit the "
                          "pictures)"]
    assert figs.rehash(root, "T5") == ["figs/T5/t5-line.svg"]          # chb figs --rehash
    assert open(svg, encoding="utf-8").read() == text and figs.rehash(root, "T5") == []
    assert warnings() == []
    open(svg, "w", encoding="utf-8").write(text.replace(figs.source_hash(p), "0" * 64))
    assert "another version of its program" in figs.stale(root, p) and figs.rehash(root, "T5") == []


def test_two_volumes_with_a_helper_of_the_same_name(tmp_path):
    """figs/A1/c12kit.py and figs/P1/c12kit.py are two helpers: the second program gets its own one (on 2026-12-15
    the P1 pictures of Markov chains failed with "cannot import name 'chain' from 'c12kit'" of A1)."""
    root = str(tmp_path)
    write(root, {
        "figs/T3/c12kit.py": "SIDE = 1\n",
        "figs/T3/t3-square.py": "from c12kit import SIDE\n\ndef tikz():\n    return str(SIDE)\n",
        "figs/T4/c12kit.py": "def chain():\n    return 'chain'\n",
        "figs/T4/t4-chain.py": "from c12kit import chain\n\ndef tikz():\n    return chain()\n",
    })
    a = figs._load(os.path.join(root, "figs/T3/t3-square.py"), "T3")[0]
    b = figs._load(os.path.join(root, "figs/T4/t4-chain.py"), "T4")[0]
    assert (a.tikz(), b.tikz()) == ("1", "chain")


def test_a_new_clone_takes_the_figures_from_the_store(tmp_path):
    """Each drawing goes to a store outside the clone, keyed by its stamp. A new clone, or a clone without .cache/,
    draws no figure that did not change, and a helper that goes back to an old text takes the old drawing again. On
    2026-12-15 a publish drew all 2903 figures and 1029 Vietnamese ones again (24 minutes) for a new hash."""
    a, b = str(tmp_path / "a"), str(tmp_path / "b")
    files = {
        "figs/T3/header.py": "SIDE = 1\n",
        "figs/T3/t3-square.py": '''
            from header import SIDE

            def tikz():
                return rf"\\draw (0,0) rectangle ({SIDE},{SIDE});"
            ''',
    }
    write(a, files)
    write(b, files)
    assert figs.run(a, "T3") == (1, [])
    assert figs.run(b, "T3") == (0, [])                         # from the store
    sq = figs.programs(b, "T3")[0]
    assert figs.current(b, sq) and not figs.stale(b, sq)
    assert os.path.exists(os.path.join(figs.cache_dir(b, "T3"), "t3-square.svg"))
    write(b, {"figs/T3/header.py": "SIDE = 2\n"})
    assert figs.run(b, "T3") == (1, [])
    write(b, {"figs/T3/header.py": "SIDE = 1\n"})
    assert figs.run(b, "T3") == (0, [])                         # the old drawing, from the store
    assert figs.prune_store(days=0) >= 2 and figs.run(a, "T3") == (0, [])    # the cache of the clone stays


def test_the_store_does_not_give_the_drawing_of_an_old_page(tmp_path):
    """A program can read the pages of the volume (the table of the kit) and the tables of the elements, of thermo/ and
    of substances/. The record of its picture has only data/ and sims/. So the stamp has them, and a change draws the
    figure again: the store gave the old table of the kit to a clone with the new pages."""
    prog = """
        from pathlib import Path
        ROOT = Path(__file__).resolve().parents[2]
        KIT = (ROOT / "content" / "T3-test" / "kit.md").read_text().strip()

        def tikz():
            return rf"\\node {{{KIT}}};"
        """
    files = {"figs/T3/t3-kit.py": prog, "content/T3-test/kit.md": "one die\n", "content/T4-other/a.md": "A\n",
             "figs/T3/t3-mass.py": 'TABLE = "elements.yaml"\n\n\ndef tikz():\n    return r"\\node {F2};"\n',
             "elements.yaml": "H: 1.008\n"}
    a, b = str(tmp_path / "a"), str(tmp_path / "b")
    write(a, files)
    write(b, files | {"content/T4-other/a.md": "Another page\n"})
    assert figs.run(a, "T3") == (2, [])
    kit, mass = figs.programs(a, "T3")
    assert figs.page_files(a, kit) == ["content/T3-test/kit.md"] and figs.table_files(a, mass) == ["elements.yaml"]
    assert figs.page_files(a, mass) == [] == figs.table_files(a, kit)
    assert figs.run(b, "T3") == (0, [])                         # a page that no program reads changes nothing
    write(b, {"content/T3-test/kit.md": "two dice\n"})
    assert figs.run(b, "T3") == (1, [])
    write(b, {"elements.yaml": "H: 1.0080\n"})
    assert figs.run(b, "T3") == (1, [])
    assert figs.source_hash(kit) == figs.source_hash(figs.programs(b, "T3")[0])      # the record does not change


def test_the_store_knows_the_other_folders_that_a_figure_reads(tmp_path):
    """constants/ (through an f-string), the results of examples/ and the table in the figure.js of a moving figure."""
    head = "from pathlib import Path\n\nROOT = Path(__file__).resolve().parents[2]\n"
    tail = "\n\ndef tikz():\n    return r'\\node {' + str(len(TEXT)) + '};'\n"
    files = {
        "figs/T3/t3-const.py":
            head + 'TEXT = "".join((ROOT / f"constants/{n}.yaml").read_text() for n in ["si"])' + tail,
        "figs/T3/t3-lines.py": head + 'TEXT = (ROOT / "examples" / "T3" / "data" / "lines.csv").read_text()' + tail,
        "figs/T3/t3-move.py": head + 'TEXT = (ROOT / "interactive" / "push" / "figure.js").read_text()' + tail,
        "figs/T3/t3-plain.py": head + 'TEXT = "interactive"' + tail,
        "constants/si.yaml": "a: 1\n", "constants/exact.yaml": "b: 1\n",
        "examples/T3/data/lines.csv": "1\n", "examples/T3/data/other.csv": "1\n",
        "examples/T4/data/lines.csv": "1\n",
        "interactive/push/figure.js": "1\n", "interactive/push/figure.css": "1\n",
        "interactive/pull/figure.js": "1\n",
    }
    root = str(tmp_path)
    write(root, files)
    const, lines, move, plain = figs.programs(root, "T3")
    assert figs.table_files(root, const) == ["constants/si.yaml"]
    assert figs.table_files(root, lines) == ["examples/T3/data/lines.csv"]
    assert figs.table_files(root, move) == ["interactive/push/figure.js"]
    assert figs.table_files(root, plain) == []
    old = [figs.stamp(p) for p in (const, lines, move, plain)]
    write(root, {"constants/si.yaml": "a: 2\n", "examples/T3/data/lines.csv": "2\n",
                 "interactive/push/figure.js": "2\n", "interactive/pull/figure.js": "2\n"})
    new = [figs.stamp(p) for p in (const, lines, move, plain)]
    assert [a != b for a, b in zip(old, new, strict=True)] == [True, True, True, False]


def test_a_figure_from_the_store_takes_its_alt_text_from_the_store_and_runs_no_program(tmp_path, monkeypatch):
    """An entry of the store keeps the alt text of its program (alt.txt), so a new clone takes a figure from the
    store with no run of the program. On 2026-12-19 a prebuild in a new clone of the handbook spent 315 s of 418 s of
    its figures in the programs, for their alt text only: m1-02-best-angle-vs-drag computes for 196 s as it loads.
    An entry of an older chb, with no alt.txt, runs the program once and gets its alt.txt."""
    files = {"figs/T3/t3-dot.py": 'from chb.figlib import figure\n\n\n'
                                  '@figure("t3-dot", size=(1, 1), alt="One dot.")\n'
                                  'def dot(c):\n    c.point((0, 0))\n',
             "content/T3-test/01-a/01-b.md": "# A\n\n::: figure fig:dot {fig=t3-dot}\nA dot.\n:::\n"}
    a, b, c = (str(tmp_path / x) for x in "abc")
    for root in (a, b, c):
        write(root, files)
    assert figs.run(a, "T3") == (1, [])
    key = figs.stamp(figs.programs(a, "T3")[0])
    assert figs.stored_alt(key) == "One dot."
    real, loads = figs._load, []
    monkeypatch.setattr(figs, "_load", lambda *x: loads.append(x) or real(*x))
    assert figs.run(b, "T3") == (0, []) and loads == []
    pic = os.path.join(b, "figs", "T3", "t3-dot.svg")
    assert figs.read_record(pic)["alt"] == "One dot." and figs.read_record(pic)["labels"] == ["fig:dot"]
    os.remove(os.path.join(figs.store_dir(), key[:2], key, "alt.txt"))      # an entry of an older chb
    assert figs.run(c, "T3") == (0, []) and len(loads) == 1
    assert figs.stored_alt(key) == "One dot."
    assert figs.read_record(os.path.join(c, "figs", "T3", "t3-dot.svg"))["alt"] == "One dot."


def test_a_current_picture_beside_its_program_is_not_written_again(tmp_path, monkeypatch):
    """The picture beside a program is made smaller (small_svg) and stamped only when the drawing is newer or the
    record changed: on server1 this work took 2.6 s of the 4.4 s of a `chb figs` of A1 with nothing to draw."""
    root = str(tmp_path)
    write(root, {"figs/T3/t3-square.py": 'def tikz():\n    return r"\\draw (0,0) rectangle (1,1);"\n'})
    assert figs.run(root, "T3") == (1, [])
    sq = figs.programs(root, "T3")[0]
    pic = os.path.join(sq.folder, "t3-square.svg")
    before = open(pic).read()
    calls = []
    real = figs.small_svg
    monkeypatch.setattr(figs, "small_svg", lambda s: calls.append(1) or real(s))
    assert figs.run(root, "T3") == (0, []) and not calls and open(pic).read() == before
    base = os.path.join(figs.cache_dir(root, "T3"), "t3-square.svg")
    os.utime(base, (os.path.getmtime(pic) + 5,) * 2)          # a drawing newer than the picture
    assert figs.run(root, "T3") == (0, []) and calls and open(pic).read() == before
    calls.clear()
    with open(pic, "w") as f:                                  # a picture with an old record
        f.write(before.replace('"sha256": "', '"sha256": "0'))
    assert figs.run(root, "T3") == (0, []) and calls and open(pic).read() == before
    assert not figs.stale(root, sq)


def test_the_volumes_are_drawn_in_a_pool_of_processes(tmp_path, monkeypatch):
    """`chb figs`, the build and the site draw all the volumes at once, a process for each volume: on server1 on
    2026-12-16 the cold figures of a release took 37 minutes, one volume after the other. A volume of the pool and a
    volume drawn in this process give the same pictures, and the counts of the workers reach COUNTS."""
    files = {}
    for c in ("T6", "T7", "T8"):
        files[f"figs/{c}/_{c.lower()}.py"] = f"SIDE = {c[1]}\n"
        files[f"figs/{c}/{c.lower()}-square.py"] = (f"from _{c.lower()} import SIDE\n\ndef tikz():\n"
                                                    f"    return rf\"\\draw (0,0) rectangle ({{SIDE}},{{SIDE}});\"\n")
    a, b = str(tmp_path / "a"), str(tmp_path / "b")
    write(a, files)
    write(b, files)
    assert figs.volume_codes(a) == ["T6", "T7", "T8"] and figs.volume_codes(a, "T8, T6,T9") == ["T8", "T6"]
    before = dict(figs.COUNTS)
    assert figs.run(a, "all", jobs=3) == (3, [])                # the pool
    assert figs.COUNTS["drawn"] == before["drawn"] + 3
    monkeypatch.setenv("CHB_FIG_DIR", str(tmp_path / "other-store"))
    assert figs.run(b, "all", jobs=1) == (3, [])                # one volume after the other, in this process
    for c in ("T6", "T7", "T8"):
        pic = f"figs/{c}/{c.lower()}-square.svg"
        assert open(os.path.join(a, pic)).read() == open(os.path.join(b, pic)).read()
    assert figs.run(a, "T6,T8", jobs=2) == (0, [])              # current


def test_the_drawings_at_once_follow_chb_fig_jobs(tmp_path, monkeypatch):
    """$CHB_FIG_JOBS, else $CHB_JOBS, else the cores: 20 agents on server3 (8 cores) each drew with 8 processes, and
    the load went over 60. The value is read at each run, not at the import of chb.figs."""
    monkeypatch.delenv("CHB_FIG_JOBS", raising=False)
    monkeypatch.delenv("CHB_JOBS", raising=False)
    assert figs.fig_jobs() == max(1, os.cpu_count() or 4)
    monkeypatch.setenv("CHB_JOBS", "3")
    assert figs.fig_jobs() == 3
    monkeypatch.setenv("CHB_FIG_JOBS", "2")
    assert figs.fig_jobs() == 2
    for bad in ("0", "-1", "two", " "):
        monkeypatch.setenv("CHB_FIG_JOBS", bad)
        assert figs.fig_jobs() == 3                             # not set: $CHB_JOBS
    import concurrent.futures

    seen, inits = [], []

    class Pool(concurrent.futures.ThreadPoolExecutor):        # a pool of threads that records its size
        def __init__(self, workers, mp_context=None, initializer=None, initargs=()):
            seen.append(workers)
            inits.append(initializer)                          # not run: the slots stay out of this process
            super().__init__(workers)

    monkeypatch.setattr(concurrent.futures, "ProcessPoolExecutor", Pool)
    monkeypatch.setattr(figs, "_volume_job", lambda root, c, only, jobs, force, lang: (seen.append(("inner", jobs))
                                                                                         or (0, [], {})))
    monkeypatch.setenv("CHB_FIG_JOBS", "2")
    root = str(tmp_path)
    write(root, {f"figs/{c}/{c.lower()}-line.py": 'def tikz():\n    return r"\\draw (0,0) -- (1,0);"\n'
                 for c in ("T6", "T7", "T8")})
    assert figs.run(root, "all") == (0, [])
    # each volume may run 2 documents of tectonic at once; the shared slots keep all of them to 2
    assert seen[0] == 2 and sorted(seen[1:]) == [("inner", 2)] * 3 and inits == [figs._init_slots]
    assert figs._SLOTS is None


def test_the_pictures_of_a_volume_go_in_documents_of_at_most_chunk():
    """M1 had 294 TikZ figures in one document, and one tectonic ran 33 minutes on a cold store of server3. Now a
    document has at most CHUNK pictures, as many documents as jobs when each keeps MIN_CHUNK, in the order of the
    pictures."""
    items = list(range(294))
    docs = figs.chunks(items, 2)
    assert [len(d) for d in docs] == [30] * 9 + [24] and sum(docs, []) == items
    assert [len(d) for d in figs.chunks(items, 16)] == [25] * 11 + [19]                  # MIN_CHUNK
    assert [len(d) for d in figs.chunks(items[:112], 4)] == [28] * 4
    assert [len(d) for d in figs.chunks(items[:50], 10)] == [25, 25]
    assert figs.chunks(items[:20], 8) == [items[:20]]
    assert figs.chunks(list(range(5)), 4) == [list(range(5))]
    assert figs.chunks(list(range(5)), 0) == [list(range(5))]


def _fake_tools(monkeypatch, slow: float = 0.0, at_once: int = 0):
    """tectonic, pdfseparate and pdftocairo as Python: a picture with BAD fails the document. Give back the record
    of the runs: the pictures of each document, and the most runs of tectonic at once. With `at_once`, a run of
    tectonic waits (at most 30 s) until that many runs were at once, so a loaded machine that starts the threads
    late does not give a smaller count; after that, the runs do not wait."""
    import subprocess
    import threading
    import time

    lock = threading.Lock()
    full = threading.Event()
    runs = {"docs": [], "now": 0, "most": 0}

    def run(cmd, cwd=None, capture_output=False, text=False, check=False, **pipe):
        if cmd[0] == "tectonic":
            tex = open(os.path.join(cwd, "f.tex")).read()
            with lock:
                runs["now"] += 1
                runs["most"] = max(runs["most"], runs["now"])
                if runs["most"] >= at_once:
                    full.set()
            full.wait(30)
            time.sleep(slow)
            with lock:
                runs["now"] -= 1
                runs["docs"].append(tex.count("\\begin{tikzpicture}"))
            if "BAD" in tex:
                return subprocess.CompletedProcess(cmd, 1, "! Undefined control sequence.", "")
            open(os.path.join(cwd, "f.pdf"), "w").write(str(tex.count("\\begin{tikzpicture}")))
        elif cmd[0] == "pdfseparate":
            for i in range(int(open(os.path.join(cwd, "f.pdf")).read())):
                open(os.path.join(cwd, f"p-{i + 1}.pdf"), "w").write("page")
        elif cmd[0] == "pdftocairo":
            open(cmd[-1], "w").write("<svg/>")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(figs.subprocess, "run", run)
    return runs


def test_the_documents_of_a_volume_compile_at_once_and_a_bad_picture_fails_alone(tmp_path, monkeypatch, capsys):
    """The documents of a volume run `jobs` at a time, and within the slots of run_volumes when it has them. A
    document that fails is cut in halves until the bad picture is alone; the other pictures of it are drawn."""
    import threading

    runs = _fake_tools(monkeypatch, slow=0.05, at_once=4)
    items = [(f"f{i}", r"\draw (0,0) -- (1,0);") for i in range(100)]
    items[37] = ("f37", r"\BAD")
    assert figs.compile_tikz("M1", items, str(tmp_path), jobs=4) == ["f37"]
    assert "figure f37 failed" in capsys.readouterr().err
    assert sorted(os.listdir(tmp_path)) == sorted([f"f{i}.{x}" for i in range(100) if i != 37 for x in ("pdf", "svg")])
    # 4 documents of 25 at once; then f25 to f49 in halves: 12 and 13, 6 and 7, 3 and 3, 1 (f37) and 2
    assert sorted(runs["docs"]) == sorted([25] * 4 + [12, 13, 6, 7, 3, 3, 1, 2]) and runs["most"] == 4
    runs = _fake_tools(monkeypatch, slow=0.05, at_once=2)
    monkeypatch.setattr(figs, "_SLOTS", threading.BoundedSemaphore(2))
    assert figs.compile_tikz("M1", items[:37] + items[38:], str(tmp_path), jobs=4) == []
    assert runs["most"] == 2


def test_a_volume_whose_worker_cannot_run_is_drawn_in_this_process(tmp_path, monkeypatch):
    """No processes (OSError), or a worker that dies: the volumes left are drawn in this process, so a figure that
    fails still names itself and the run is not lost."""
    root = str(tmp_path)
    write(root, {
        "figs/T6/t6-line.py": 'def tikz():\n    return r"\\draw (0,0) -- (1,0);"\n',
        "figs/T7/t7-bad.py": 'def tikz():\n    raise ValueError("no picture")\n',
    })
    import concurrent.futures

    class NoPool:
        def __init__(self, *a, **k):
            raise OSError("no processes")

    monkeypatch.setattr(concurrent.futures, "ProcessPoolExecutor", NoPool)
    assert figs.run(root, "all", jobs=4) == (1, ["T7/t7-bad"])
    assert figs.run(root, "all", jobs=4) == (0, ["T7/t7-bad"])


def test_the_copy_of_a_figure_replaces_the_old_one_and_leaves_the_store_as_it_was(tmp_path):
    src, dst = tmp_path / "fig.svg", tmp_path / "out.svg"
    src.write_text("<svg>store</svg>")
    dst.write_text("<svg>old, and longer than the new one</svg>")
    figs.copy(str(src), str(dst))
    assert dst.read_text() == "<svg>store</svg>"
    dst.write_text("<svg>changed</svg>")          # a clone on APFS: the store keeps its bytes
    assert src.read_text() == "<svg>store</svg>"


@pytest.mark.skipif(not (shutil.which("tectonic") and shutil.which("pdftocairo")), reason="needs Tectonic")
def test_a_picture_drawn_in_a_small_document_is_the_picture_of_one_large_document(tmp_path, monkeypatch):
    """The documents of tectonic change only where the work goes: each picture has one page, and its SVG is the same
    in a document of 2 pictures as in one document of all of them, so the store and the pictures beside the
    programs do not change."""
    items = [(f"f{i}", rf"\draw (0,0) -- ({i + 1},0); \node at (0,1) {{$x_{i} = {i}\,\mathrm{{m}}$}};")
             for i in range(5)]
    one, small = tmp_path / "one", tmp_path / "small"
    one.mkdir()
    small.mkdir()
    assert figs.compile_tikz("M1", items, str(one), jobs=1) == []
    monkeypatch.setattr(figs, "CHUNK", 2)
    monkeypatch.setattr(figs, "MIN_CHUNK", 1)
    assert len(figs.chunks(items, 2)) == 3
    assert figs.compile_tikz("M1", items, str(small), jobs=2) == []
    for name, _ in items:
        assert (one / f"{name}.svg").read_text() == (small / f"{name}.svg").read_text()


def _svg(width: float, text: bool = True, glyph: str = "glyph-0-1", unit: str = "pt", sha: str = "ab" * 32,
         ticks: bool = False) -> str:
    shape = f'<g id="{glyph}"><path d="M 0 0 L 1 1"/></g>' if text else '<g id="clip-1"><path d="M 0 0"/></g>'
    more = ', "text": "ticks"' if ticks else ""
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="{width}{unit}" '
            f'height="100{unit}" viewBox="0 0 {width} 100">\n<metadata id="m3-figure">{{"sha256": "{sha}"{more}}}'
            '</metadata>'
            f'\n<defs>{shape}</defs>\n</svg>\n')


BLOCKS = '''---
title: A section
---

# A section

::: figure fig:wide {fig=t6-wide width=0.5}
Wide.
:::

::: figure fig:fit {fig=t6-fit}
Fits.
:::

::: figure fig:bare {fig=t6-bare width=0.3}
No text.
:::

::: figure fig:full {fig=t6-full width=1}
The full width.
:::

::: figure fig:huge {fig=t6-huge width=1}
Wider than the text block.
:::
'''


def _f007(root, lang=None) -> list[str]:
    import types

    from chb import check
    from chb.diag import Diags

    d = Diags()
    check._label_sizes(types.SimpleNamespace(root=root), "T6", d, lang)
    assert all(x.code == "F007" for x in d)
    return [f"{x.level} {x.path}:{x.line} {x.msg} ({x.hint})" for x in d]


def test_a_figure_block_that_prints_its_labels_under_9_pt(tmp_path):
    """F007: the PDF sets a picture that is wider than `width=` of its block times the text block at that width, so
    its 9 pt labels shrink. A picture that fits, a picture of the full width (5.3 in and the 2 pt border), a picture
    of the default size at the default width, and a picture with no text give no fault. With a language, the blocks
    of the translation and the pictures of the language."""
    import types

    root = str(tmp_path)
    write(root, {"content/T6-test/01-a/01-b.md": BLOCKS, "figs/T6/t6-wide.svg": _svg(377.25),
                 "figs/T6/t6-fit.svg": _svg(4.25 * 72 + 4), "figs/T6/t6-bare.svg": _svg(300, text=False),
                 "figs/T6/t6-full.svg": _svg(5.3 * 72 + 4), "figs/T6/t6-huge.svg": _svg(500),
                 "i18n/vi/T6-test/01-a/01-b.md": BLOCKS.replace("width=0.5", "width=0.6"),
                 "figs/T6/t6-wide.vi.svg": _svg(377.25), "figs/T6/t6-huge.vi.svg": _svg(380)})
    assert [(u.label, u.width) for name in ("t6-wide", "t6-fit") for u in figs.uses(root, "T6")[name]] == [
        ("fig:wide", 0.5), ("fig:fit", 0.8)]
    assert figs.LINE_PT == style.TEXT_WIDTH * 72
    md = "content/T6-test/01-a/01-b.md"
    assert _f007(root) == [
        f"fault {md}:7 the picture figs/T6/t6-wide.svg is 377 pt wide, and width=0.5 gives it 193 pt of the line: its "
        "9 pt labels print at 4.6 pt, under the least of 8.9 pt (set width=0.98 on the block, or draw the figure 2.62 "
        "in wide or less (the size= of its @figure), and run chb figs)",
        f"fault {md}:23 the picture figs/T6/t6-huge.svg is 500 pt wide, and width=1 gives it 385 pt of the line: its 9 "
        "pt labels print at 6.9 pt, under the least of 8.9 pt (draw the figure 5.29 in wide or less (the size= of its "
        "@figure), and run chb figs)"]
    vi = "i18n/vi/T6-test/01-a/01-b.md"
    assert _f007(root, types.SimpleNamespace(folder="vi")) == [
        f"fault {vi}:7 the picture figs/T6/t6-wide.vi.svg is 377 pt wide, and width=0.6 gives it 231 pt of the line: "
        "its 9 pt labels print at 5.5 pt, under the least of 8.9 pt (set width=0.98 on the block, or draw the figure "
        "3.15 in wide or less (the size= of its @figure), and run chb figs)"]


def test_the_small_labels_of_an_old_picture_are_allowed_until_it_is_drawn_again(tmp_path):
    """figs/<code>/small-labels.yaml allows the pictures that printed small labels when F007 came, while their
    record has the hash of the entry and their labels are no smaller. A new drawing, a smaller place, or a picture
    that now fits ends the entry: a fault at the block, or a warning at the entry."""
    import types

    root = str(tmp_path)
    old, new = "ab" * 32, "cd" * 32
    write(root, {"content/T6-test/01-a/01-b.md": BLOCKS, "figs/T6/t6-wide.svg": _svg(377.25, sha=old),
                 "figs/T6/t6-huge.svg": _svg(500, sha=old), "figs/T6/t6-fit.svg": _svg(310, sha=old),
                 "i18n/vi/T6-test/01-a/01-b.md": BLOCKS, "figs/T6/t6-wide.vi.svg": _svg(377.25, sha=old),
                 "figs/T6/small-labels.yaml": f"""# F007: allowed until the figure is drawn again
                     t6-wide: {old[:12]} 4.6   # 4.6 pt
                     t6-huge: {old} 6.9
                     t6-wide.vi: {old[:12]} 4.6
                     """})
    assert {k: (a.size, a.line) for k, a in figs.small_list(root, "T6").items()} == {
        "t6-wide": (4.6, 2), "t6-huge": (6.9, 3), "t6-wide.vi": (4.6, 4)}
    assert _f007(root) == [] and _f007(root, types.SimpleNamespace(folder="vi")) == []
    # the program of t6-huge changed and the figure was drawn again, still too wide; t6-wide now fits its place
    write(root, {"figs/T6/t6-huge.svg": _svg(500, sha=new),
                 "content/T6-test/01-a/01-b.md": BLOCKS.replace("width=0.5", "width=1")})
    md, listed = "content/T6-test/01-a/01-b.md", "figs/T6/small-labels.yaml"
    assert _f007(root) == [
        f"fault {md}:23 the picture figs/T6/t6-huge.svg is 500 pt wide, and width=1 gives it 385 pt of the line: its 9 "
        f"pt labels print at 6.9 pt, under the least of 8.9 pt; {listed} allowed it before the figure was drawn again "
        "(draw the figure 5.29 in wide or less (the size= of its @figure), and run chb figs)",
        f"warning {listed}:2 the entry t6-wide holds no more: the picture figs/T6/t6-wide.svg prints its labels large "
        "enough now (remove the line)",
        f"warning {listed}:3 the entry t6-huge holds no more: the picture figs/T6/t6-huge.svg was drawn again from "
        "another version of its program (remove the line)"]
    # a smaller place than the entry says is a fault too, with the same drawing
    write(root, {"i18n/vi/T6-test/01-a/01-b.md": BLOCKS.replace("width=0.5", "width=0.4")})
    assert [x.split(" the picture")[0] for x in _f007(root, types.SimpleNamespace(folder="vi"))] == [
        "fault i18n/vi/T6-test/01-a/01-b.md:7"]


def test_a_picture_whose_only_text_is_tick_numbers_is_held_to_8_pt(tmp_path):
    """The figure library draws the tick numbers at 8 pt and the other labels at 9 pt. A picture whose record says
    that its only text is tick numbers ("text": "ticks") fails F007 under 7.9 pt in print; a picture with labels
    fails under 8.9 pt, before its tick numbers. A size in print that rounds to the least size shows two decimals."""
    root = str(tmp_path)
    wide = figs.LINE_PT / 0.988            # 9 pt prints at 8.89 pt, 8 pt at 7.90 pt
    write(root, {"content/T6-test/01-a/01-b.md": BLOCKS, "figs/T6/t6-full.svg": _svg(wide, ticks=True),
                 "figs/T6/t6-huge.svg": _svg(500, ticks=True)})
    md = "content/T6-test/01-a/01-b.md"
    assert _f007(root) == [
        f"fault {md}:23 the picture figs/T6/t6-huge.svg is 500 pt wide, and width=1 gives it 385 pt of the line: its 8 "
        "pt tick numbers print at 6.2 pt, under the least of 7.9 pt (draw the figure 5.29 in wide or less (the size= "
        "of its @figure), and run chb figs)"]
    write(root, {"figs/T6/t6-full.svg": _svg(wide)})
    assert _f007(root)[0] == (
        f"fault {md}:19 the picture figs/T6/t6-full.svg is 390 pt wide, and width=1 gives it 385 pt of the line: its 9 "
        "pt labels print at 8.89 pt, under the least of 8.9 pt (draw the figure 5.29 in wide or less (the size= of its "
        "@figure), and run chb figs)")


def test_the_text_of_a_tikz_picture_that_is_only_tick_numbers(tmp_path):
    """ticks_only: every node with text is in \\footnotesize or less (the tick numbers of the figure library). A node
    of 9 pt, a node with no font of its own, or a node with a label= option is a label. mark_ticks keeps the answer
    in the cache, and the record of the picture takes it."""
    tick = "\\node[anchor=north,inner sep=1.5pt,font=\\footnotesize,text=ink] at (1,0) {$2$};"
    label = "\\node[anchor=west,inner sep=1.5pt,font=\\small,text=ink] at (2,1) {$v$};"
    assert figs.ticks_only("\\draw (0,0) -- (1,0);\n" + tick + "\n\\node at (0,0) {};\n\\coordinate (a) at (0,0);")
    assert not figs.ticks_only(tick + label)
    assert not figs.ticks_only(tick + "\\draw (0,0) -- node[above] {$x$} (1,0);")
    assert not figs.ticks_only(tick.replace("text=ink", "label=above:$x$"))
    assert not figs.ticks_only("\\draw (0,0) -- (1,0);") and not figs.ticks_only(label)
    write(str(tmp_path), {"figs/T6/t6-a.py": "def tikz():\n    return ''\n"})
    p = figs.Program("T6", "t6-a", str(tmp_path / "figs/T6/t6-a.py"))
    base = os.path.join(figs.cache_dir(str(tmp_path), "T6"), "t6-a")
    os.makedirs(os.path.dirname(base), exist_ok=True)
    figs.mark_ticks(base, tick)
    assert figs.record(str(tmp_path), p, {}).text == "ticks" and figs.record(str(tmp_path), p, {}, "", ".vi").text == ""
    assert '"text": "ticks"' in figs.record(str(tmp_path), p, {}).json()
    figs.mark_ticks(base, tick + label)
    assert figs.record(str(tmp_path), p, {}).text == "" and "text" not in figs.record(str(tmp_path), p, {}).json()


def test_the_width_and_the_text_of_a_picture():
    """picture_width reads the <svg> width in points (an SVG pixel is 0.75 pt), and None for a picture with no text:
    the glyphs of pdftocairo, or the glyph paths of matplotlib (svg.fonttype "path")."""
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "x.svg")
        for text, want in ((_svg(300), 300.0), (_svg(300, glyph="DejaVuSans-31"), 300.0),
                           (_svg(300, glyph="LibertinusSerif-Regular-3b1"), 300.0), (_svg(400, unit=""), 300.0),
                           (_svg(300, text=False), None)):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            assert figs.picture_width(path) == want
    assert figs.picture_width("/no/such/picture.svg") is None
