"""The chemistry kit: what it draws follows from numbers, and the particles are counted."""

import math
import os
import shutil
from collections import Counter
from fractions import Fraction

import numpy as np
import pytest

from chb import figs
from chb.figlib import Camera, Canvas, crystal, i18n, make, particles
from chb.figlib import chem as ch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "docs", "figures", "examples", "chem.py")


def circles(c):
    return [(tuple(it["circle"][0]), it["circle"][1]) for it in c.items if it.get("circle")]


# ---------------------------------------------------------------------------------------------- species and counts
def test_atoms_and_charge_of_a_species():
    assert ch.atoms_of("Ca(OH)2") == {"Ca": 1, "O": 2, "H": 2}
    assert ch.atoms_of("Al2(SO4)3") == {"Al": 2, "S": 3, "O": 12}
    assert particles.split_charge("SO4^2-") == ("SO4", -2)
    assert particles.split_charge("NH4+") == ("NH4", 1)
    assert ch.tex("SO4^2-", "aq") == r"\mathrm{SO_{4}}^{2-}\mathrm{(aq)}"
    for bad in ("", "Xy2", "Ca(OH", "H2O)", "2H", "h2o"):
        with pytest.raises(ValueError):
            ch.atoms_of(bad)


def test_an_equation_must_be_balanced_in_atoms_and_charge():
    assert ch.equation({"H2": 2, "O2": 1}, {"H2O": 2}) == (
        r"2\,\mathrm{H_{2}} + \mathrm{O_{2}} \longrightarrow 2\,\mathrm{H_{2}O}")
    with pytest.raises(ValueError, match="O: 2 before, 1 after"):
        ch.equation({"H2": 1, "O2": 1}, {"H2O": 1})
    with pytest.raises(ValueError, match="charge"):
        ch.equation({"Fe^2+": 1}, {"Fe^3+": 1})


def test_a_reaction_stops_when_a_reactant_is_used_up():
    before = {"N2": 4, "H2": 9}
    after = ch.react(before, {"N2": 1, "H2": 3}, {"NH3": 2})
    assert after == {"N2": 1, "NH3": 6}
    assert ch.conserved(before, after) == {"N": 8, "H": 18}
    with pytest.raises(ValueError, match="3 times"):
        ch.react(before, {"N2": 1, "H2": 3}, {"NH3": 2}, times=4)


def test_whole_particles_from_amounts():
    assert ch.from_amounts({"Na+": 0.08, "Cl-": 0.16}, each=0.01) == {"Na+": 8, "Cl-": 16}
    with pytest.raises(ValueError, match="another scale"):
        ch.from_amounts({"Na+": 0.025}, each=0.01)
    # 1 mol at 1 bar and 273.15 K takes 22.711 L (the molar volume of an ideal gas)
    assert ch.gas_amount(1, 22.71095, 273.15) == pytest.approx(1, abs=1e-6)


# ---------------------------------------------------------------------------------------------- drawings
def test_the_drawing_has_the_atoms_of_the_contents():
    c = Canvas()
    v = ch.fill(c, ch.box(c, 0, 0, 14, 8), {"N2": 4, "H2": 9, "NH3": 2}, seed=5)
    assert v.contents == {"N2": 4, "H2": 9, "NH3": 2}
    assert v.atoms == {"N": 10, "H": 24}
    assert len(circles(c)) == 34          # neither N nor H has a round mark
    assert Counter(s for s, *_ in v.places) == v.contents


def test_a_gas_is_apart_in_its_box_and_the_same_at_each_run():
    def run(seed):
        c = Canvas()
        ch.fill(c, ch.box(c, 0, 0, 10, 8), {"Ar": 20}, r=0.5, seed=seed, show="none")
        return circles(c)
    a = run(1)
    assert a == run(1) != run(2)
    for i, (p, r) in enumerate(a):
        assert r <= p[0] <= 10 - r and r <= p[1] <= 8 - r
        assert all(math.dist(p, q) >= 1.15 - 1e-9 for q, _ in a[:i])


def test_a_liquid_touches_and_keeps_its_place_below_the_gas():
    radii = [0.5] * 40
    at, top = particles.pour(radii, 0, 8, 0, seed=3)
    d = [min(math.dist(p, q) for q in at if q != p) for p in at]
    assert min(d) >= 1 - 1e-9 and np.median(d) < 1.12
    assert 40 * math.pi / 4 / (8 * top) > 0.62       # no wide empty space
    rows, high = particles.stack(radii, 0, 8, 0)
    assert min(math.dist(p, q) for i, p in enumerate(rows) for q in rows[:i]) == pytest.approx(1)
    assert high < top + 1


def test_particles_that_do_not_fit_are_an_error():
    with pytest.raises(ValueError, match="no room"):
        ch.fill(Canvas(), ch.Vessel((0, 0, 4, 4)), {"Ar": 30})
    with pytest.raises(ValueError, match="too low"):
        ch.fill(Canvas(), ch.Vessel((0, 0, 4, 2)), {"Ar": 12}, state="solid")
    with pytest.raises(ValueError, match="no shape"):
        ch.molecule(Canvas(), (0, 0), "C6H6")


def test_each_known_shape_has_the_atoms_of_its_formula():
    for s in (*particles.CENTRED, "H2", "HCl", "CO", "Na+", "Ar"):
        assert Counter(e for e, *_ in ch.shape(s)) == ch.atoms_of(s)
    h, o, k = (np.array(b[1:]) for b in sorted(ch.shape("H2O"), key=lambda b: b[1]))
    cos = (h - o) @ (k - o) / np.linalg.norm(h - o) / np.linalg.norm(k - o)
    assert math.degrees(math.acos(cos)) == pytest.approx(104.5)


def test_the_level_of_a_beaker_follows_from_the_volume():
    v = [ch.beaker(Canvas(), 0, 0, 5, 10, volume=x, capacity=100).box[3] for x in (0, 50, 100)]
    assert v == pytest.approx([0, 4.25, 8.5])
    with pytest.raises(ValueError, match="does not fit"):
        ch.beaker(Canvas(), 0, 0, 5, 10, volume=150, capacity=100)


def test_the_three_views_have_one_order_and_one_frame():
    cs = [Canvas() for _ in range(3)]
    ch.three_views(*cs)
    assert [c.caption for c in cs] == ["what you see", "what the particles do", "what the symbols say"]
    assert len({c.window for c in cs}) == 1


# ---------------------------------------------------------------------------------------------- crystals
def test_the_count_of_a_cell_by_shares_is_the_count_of_the_basis():
    assert ch.counted(ch.simple_cubic("Po")) == {"Po": 1}
    assert ch.counted(ch.bcc("Fe")) == {"Fe": 2}
    assert ch.counted(ch.fcc("Cu")) == {"Cu": 4}
    assert ch.counted(ch.hcp("Mg")) == {"Mg": 2}
    assert ch.counted(ch.diamond("C")) == {"C": 8}
    assert ch.counted(ch.rock_salt()) == {"Cl-": 4, "Na+": 4}
    assert ch.counted(ch.rock_salt(), (2, 1, 3)) == {"Cl-": 24, "Na+": 24}
    assert crystal.share((0, 0.5, 0.5)) == Fraction(1, 2)
    assert len(ch.sites(ch.fcc("Cu"))) == 14
    with pytest.raises(ValueError, match="outside"):
        ch.Crystal((("Na+", (1.0, 0, 0)),))


def test_neighbours_and_packing():
    known = {"simple_cubic": (6, math.pi / 6), "bcc": (8, math.pi * math.sqrt(3) / 8),
             "fcc": (12, math.pi / math.sqrt(18)), "hcp": (12, math.pi / math.sqrt(18)),
             "diamond": (4, math.pi * math.sqrt(3) / 16)}
    for name, (n, part) in known.items():
        k = getattr(ch, name)("C")
        assert ch.neighbours(k)[0] == n
        assert ch.packing(k) == pytest.approx(part)
    assert ch.neighbours(ch.rock_salt())[::2] == (6, {"Na+": 6})
    assert ch.neighbours(ch.caesium_chloride())[::2] == (8, {"Cs+": 8})
    assert ch.neighbours(ch.zinc_blende())[::2] == (4, {"Zn^2+": 4})


def test_a_crystal_is_drawn_from_back_to_front():
    c = Canvas()
    c.camera = Camera(-62, 18)
    assert ch.crystal(c, ch.rock_salt(), show="none") == {"Cl-": 4, "Na+": 4}
    assert len(circles(c)) == 27
    where = {tuple(np.round(c.camera.project(p), 6)): float(c.camera.depth(p))
             for _, p in ch.sites(ch.rock_salt())}
    depths = [where[tuple(np.round(p, 6))] for p, _ in circles(c)]
    assert depths == sorted(depths)
    with pytest.raises(ValueError, match="camera"):
        ch.crystal(Canvas(), ch.fcc("Cu"))


# ---------------------------------------------------------------------------------------------- the gallery
def test_the_examples_draw_and_have_their_words_in_vietnamese():
    _, registered = figs._load(EXAMPLES, "P2")
    words = i18n.load(os.path.join(os.path.dirname(EXAMPLES), "vi", "chem.yaml"))
    used = set()
    for f in registered.values():
        labels = i18n.labels(make(f), words)
        assert set(labels) <= set(words)
        used |= set(labels)
    assert used == set(words)


@pytest.mark.skipif(not (shutil.which("tectonic") and shutil.which("pdftocairo")), reason="needs Tectonic")
def test_the_examples_compile(tmp_path):
    _, registered = figs._load(EXAMPLES, "P2")
    assert figs.compile_tikz("P2", [(n, make(f)) for n, f in registered.items()], str(tmp_path)) == []
