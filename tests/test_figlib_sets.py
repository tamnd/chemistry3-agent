"""The periodic table and the glassware of the chemistry kit follow from their numbers."""

import math
import os
import shutil

import pytest

from chb import figs
from chb.figlib import Canvas, i18n, make, ptable, style
from chb.figlib import chem as ch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "docs", "figures", "examples", "chemsets.py")


# ---------------------------------------------------------------------------------------------- the periodic table
def test_the_place_of_an_element():
    known = {"H": (1, 1), "He": (18, 1), "Li": (1, 2), "B": (13, 2), "Ne": (18, 2), "Al": (13, 3), "Sc": (3, 4),
             "Fe": (8, 4), "Zn": (12, 4), "Br": (17, 4), "Ag": (11, 5), "Ba": (2, 6), "Hf": (4, 6), "Au": (11, 6),
             "Rn": (18, 6), "Ra": (2, 7), "Rf": (4, 7), "Og": (18, 7)}
    assert {s: (ch.group(s), ch.period(s)) for s in known} == known
    below = [s for s in ch.SYMBOLS if ch.group(s) is None]
    assert len(below) == 30 and below[0] == "La" and below[14] == "Lu" and below[15] == "Ac" and below[-1] == "Lr"
    places = [ptable.cell(s) for s in ch.SYMBOLS]
    assert len(places) == len(set(places)) == 118


def test_a_value_belongs_to_one_step():
    steps = (3, 6, 8, 25)
    assert [ptable.step_of(v, steps) for v in (3, 5.999, 6, 8, 25)] == [0, 0, 1, 2, 2]
    for bad in (2.9, 25.1):
        with pytest.raises(ValueError, match="outside the steps"):
            ptable.step_of(bad, steps)


def test_the_shades_stay_apart_in_grey():
    for n in (2, 5, 6):
        light = [style.lab(s.lstrip("#"))[0] for s in ptable.shades(n)]
        gaps = [a - b for a, b in zip(light, light[1:], strict=False)]
        assert min(gaps) > 9 and max(gaps) - min(gaps) < 1.5
    with pytest.raises(ValueError, match="2 to 6"):
        ptable.shades(7)


def test_the_table_draws_what_it_gets():
    c = Canvas()
    places = ch.ptable(c, {"H": 1.0, "He": 2.0}, steps=(0, 1.5, 3), title="value", only={"H", "He", "Li"})
    assert set(places) == {"H", "He", "Li"} and places["He"] == (18.0, -1.0)
    with pytest.raises(ValueError, match="not both"):
        ch.ptable(Canvas(), {"H": 1.0})
    with pytest.raises(ValueError):
        ch.ptable(Canvas(), colours={"Xx": "#0F6868"})


# ---------------------------------------------------------------------------------------------- glassware
def test_volume_and_level_of_an_outline():
    tube = [(0, 0), (2, 0), (2, 10)]
    assert ch.glass.volume(tube) == pytest.approx(40 * math.pi)
    assert ch.glass.level(tube, 10 * math.pi) == pytest.approx(2.5)
    cone = [(0, 0), (3, 6)]
    assert ch.glass.volume(cone, 2) == pytest.approx(math.pi * 2 / 3)
    with pytest.raises(ValueError, match="does not fit"):
        ch.glass.level(tube, 200)


@pytest.mark.parametrize("name", ["beaker", "conical_flask", "cylinder", "volumetric_flask", "round_flask"])
def test_a_vessel_has_its_capacity(name):
    p = getattr(ch.glass, name)(Canvas(), (3, 1), 250, liquid=250)
    assert ch.glass.volume(p.outline, p.level) == pytest.approx(250)
    assert p.level < p.outline[-1][1]
    if name == "volumetric_flask":
        assert p.port("mark")[1] - 1 == pytest.approx(p.level)
    small = getattr(ch.glass, name)(Canvas(), (0, 0), 100)
    assert small.outline[-1][1] < p.outline[-1][1] and small.level is None


def test_the_burette_reads_what_has_left_it():
    p = ch.glass.burette(Canvas(), (0, 0), 50, reading=12.5, length=20)
    full = ch.glass.burette(Canvas(), (0, 0), 50, reading=0, length=20)
    left = ch.glass.volume(full.outline, full.level) - ch.glass.volume(p.outline, p.level)
    assert left == pytest.approx(12.5)
    with pytest.raises(ValueError, match="reading"):
        ch.glass.burette(Canvas(), (0, 0), 50, reading=51)


def test_parts_fit_at_their_ports():
    c = Canvas()
    pot = ch.glass.round_flask(c, (0, 0), 250, liquid=100)
    head = ch.glass.still(c, pot.port("mouth"))
    assert tuple(head.at) == tuple(pot.port("mouth"))
    assert head.port("water in")[1] < head.port("water out")[1]
    with pytest.raises(ValueError, match="no port 'lid'"):
        pot.port("lid")
    with pytest.raises(ValueError, match="too small"):
        ch.glass.round_flask(c, (0, 0), 5)
    ch.glass.test_tube(c, (9, 0), 8)


# ---------------------------------------------------------------------------------------------- the gallery
def test_the_set_examples_have_their_words_in_vietnamese():
    _, registered = figs._load(EXAMPLES, "P2")
    table = i18n.load(os.path.join(os.path.dirname(EXAMPLES), "vi", "chemsets.yaml"))
    assert {w for f in registered.values() for w in i18n.labels(make(f), table)} == set(table)


@pytest.mark.skipif(not (shutil.which("tectonic") and shutil.which("pdftocairo")), reason="needs Tectonic")
def test_the_set_examples_compile(tmp_path):
    _, registered = figs._load(EXAMPLES, "P2")
    assert figs.compile_tikz("P2", [(n, make(f)) for n, f in registered.items()], str(tmp_path)) == []
