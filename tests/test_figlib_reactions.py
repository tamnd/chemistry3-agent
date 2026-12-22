"""The graphs of the chemistry kit follow from their numbers."""

import math
import os
import shutil

import numpy as np
import pytest

from chb import figs
from chb.figlib import Canvas, i18n, make, spectra
from chb.figlib import chem as ch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "docs", "figures", "examples", "chemgraphs.py")


# ---------------------------------------------------------------------------------------------- rates
def test_the_course_of_a_first_order_reaction_is_exponential():
    k = 0.292
    step = ch.Step({"N2O5": 2}, {"NO2": 4, "O2": 1}, k / 2, {"N2O5": 1})
    t, c = ch.course([step], {"N2O5": 10.0}, 12.0)
    assert c["N2O5"] == pytest.approx(10 * np.exp(-k * t), rel=1e-7)
    assert 2 * c["N2O5"] + c["NO2"] == pytest.approx(np.full(len(t), 20.0))
    assert c["O2"] == pytest.approx(c["NO2"] / 4)
    assert ch.half_life(k) == pytest.approx(2.3738, abs=1e-4)


def test_an_elementary_step_takes_its_orders_from_the_equation():
    # 2 A -> A2 with rate k c^2: 1/c grows by 2 k t
    t, c = ch.course([ch.Step({"I": 2}, {"I2": 1}, 0.7)], {"I": 1.5}, 5.0)
    assert 1 / c["I"] == pytest.approx(1 / 1.5 + 2 * 0.7 * t, rel=1e-6)


def test_a_reversible_reaction_ends_at_its_equilibrium():
    there, back = ch.Step({"N2O4": 1}, {"NO2": 2}, 3.0), ch.Step({"NO2": 2}, {"N2O4": 1}, 0.5)
    _, c = ch.course([there, back], {"N2O4": 1.0}, 5.0)
    assert c["NO2"][-1] ** 2 / c["N2O4"][-1] == pytest.approx(6, rel=1e-6)


def test_rates_that_cannot_be_right_are_errors():
    with pytest.raises(ValueError, match="O: "):
        ch.Step({"N2O5": 1}, {"NO2": 2}, 1.0)
    with pytest.raises(ValueError, match="not negative"):
        ch.Step({"N2O4": 1}, {"NO2": 2}, -1.0)
    with pytest.raises(ValueError, match="too few"):
        ch.course([ch.Step({"N2O4": 1}, {"NO2": 2}, 900.0)], {"N2O4": 1.0}, 10.0, n=50)


# ---------------------------------------------------------------------------------------------- titration
def test_the_titration_of_the_moving_figure_of_the_site():
    """The same four values as in the simulation of site/figures/titration."""
    t = ch.Titration(25, 0.1, 0.1, pka=(4.76,))
    want = {0: 2.882862536135, 12.5: 4.760452344012, 25: 8.729537177573, 30: 11.95860745234}
    for v, p in want.items():
        assert t.ph(v) == pytest.approx(p, abs=1e-9)
    assert t.equivalence() == [25]
    v, p = t.curve(40)
    assert 25 in v and v[0] == 0 and v[-1] == 40
    assert np.all(np.diff(p) > 0)


def test_strong_acids_bases_and_acids_with_more_protons():
    acid, base = ch.Titration(25, 0.1, 0.1), ch.Titration(25, 0.1, 0.1, base=True)
    assert acid.ph(0) == pytest.approx(1, abs=1e-9)
    assert acid.ph(25) == pytest.approx(7, abs=1e-9)
    assert [acid.ph(v) + base.ph(v) for v in (0, 10, 24.9, 40)] == pytest.approx([14] * 4)
    ammonia = ch.Titration(25, 0.1, 0.1, pka=(9.25,), base=True)
    assert ammonia.ph(12.5) == pytest.approx(9.25, abs=0.01)
    assert ammonia.ph(0) == pytest.approx(11.13, abs=0.01)
    assert ammonia.ph(25) < 7
    two = ch.Titration(20, 0.1, 0.1, pka=(3.0, 8.0))
    assert two.equivalence() == [20, 40]
    assert two.ph(20) == pytest.approx(5.5, abs=0.05)
    assert ch.ph() == pytest.approx(7)
    assert ch.ph(0.1, [ch.Weak(0.1, (4.76,))]) == pytest.approx(8.88, abs=0.01)
    with pytest.raises(ValueError, match="no pH"):
        ch.ph(-1000)


# ---------------------------------------------------------------------------------------------- Arrhenius
def test_the_graph_of_arrhenius_gives_the_energy_back():
    celsius = (0, 20, 40, 60)
    k = [5e13 * math.exp(-80_000 / (8.31446261815324 * (t + 273.15))) for t in celsius]
    line = ch.arrhenius(celsius, k)
    assert line.energy == pytest.approx(80)
    assert line.factor == pytest.approx(5e13)
    # Daniels and Johnston (1921) give 24,700 cal/mol for their own points
    measured = ch.arrhenius((0, 25, 35, 45, 55, 65), (0.0000472, 0.00203, 0.00808, 0.0299, 0.0900, 0.292))
    assert measured.energy == pytest.approx(24.7 * 4.184, abs=1)
    assert 0 < measured.energy_err < 2


# ---------------------------------------------------------------------------------------------- energy profiles
def test_a_profile_without_a_source_says_so_and_has_no_numbers():
    def draw(source):
        c = Canvas()
        p = ch.profile(c, (0, 95, -45), source=source)
        p.rise(0, 1, "E_a", x=1.5)
        return str(c.items), p
    free, p = draw("")
    assert "drawn, not measured" in free
    assert "kJ/mol" not in free
    known, _ = draw("daniels1921")
    assert "drawn, not measured" not in known and "E_a = 95" in known and "kJ/mol" in known
    assert p.difference(0, 2) == -45
    assert p.at(1)[1] > p.at(0)[1] > p.at(2)[1]


@pytest.mark.parametrize("levels, why", [((0, 10), "needs"), ((0, 10, 20), "not a top"), ((0, -9, 20), "second level")])
def test_a_profile_needs_a_top_between_two_valleys(levels, why):
    with pytest.raises(ValueError, match=why):
        ch.profile(Canvas(), levels)


# ---------------------------------------------------------------------------------------------- spectra
def test_the_lines_of_a_multiplet():
    triplet = ch.Signal(1.26, 3, ((7, 2),)).lines(300)
    assert [h for _, h in triplet] == pytest.approx([0.75, 1.5, 0.75])
    assert triplet[1][0] - triplet[0][0] == pytest.approx(7 / 300)
    quartet = ch.Signal(4.12, 2, ((7, 3),)).lines(300)
    assert [4 * h for _, h in quartet] == pytest.approx([1, 3, 3, 1])
    assert len(ch.Signal(6.4, 1, ((17, 1), (10, 1))).lines(300)) == 4


def test_the_area_of_a_signal_is_its_number_of_protons():
    f = ch.nmr([ch.Signal(2.0, 3), ch.Signal(4.0, 2, ((7, 3),))], 300, width=1.0)
    x, y = ch.sample(f, 5, 0)
    assert np.all(np.diff(x) < 0)
    left = x > 3
    area = [-np.trapezoid(y[m], x[m]) for m in (left, ~left)]
    assert area == pytest.approx([2, 3], rel=0.02)


def test_the_band_of_hydrogen_chloride():
    gas = ch.Diatomic(we=2990.946, wexe=52.8186, be=10.59341, alpha=0.30718, de=5.3194e-4)
    lines = gas.band(298)
    at = {(b, j): x for b, j, x, _ in lines}
    middle = gas.we - 2 * gas.wexe
    assert at["R", 0] > middle > at["P", 1]
    assert ("P", 0) not in at
    assert at["R", 0] - at["P", 1] == pytest.approx(4 * gas.be, rel=0.05)
    assert max(s for *_, s in lines) == 1
    light = ch.transmittance(lines[:1] and [("R", 0, 2900.0, 1.0)], deepest=0.9)
    assert light(2900.0) == pytest.approx(0.1)
    assert light(2000.0) > 0.99


def test_a_spectrum_has_its_larger_number_on_the_left():
    c = Canvas()
    f = ch.spectrum(c, 10, 0, box=(0, 0, 12, 4), ticks=(10, 5, 0), x=r"\delta", unit="ppm")
    assert f(10, 0)[0] < f(0, 0)[0]
    with pytest.raises(ValueError, match="on the left"):
        ch.spectrum(Canvas(), 0, 10)
    assert spectra.HC_K == pytest.approx(6.62607015e-34 * 299792458e2 / 1.380649e-23)


# ---------------------------------------------------------------------------------------------- the gallery
def test_the_graph_examples_have_their_words_in_vietnamese():
    _, registered = figs._load(EXAMPLES, "P2")
    table = i18n.load(os.path.join(os.path.dirname(EXAMPLES), "vi", "chemgraphs.yaml"))
    assert {w for f in registered.values() for w in i18n.labels(make(f), table)} == set(table)


@pytest.mark.skipif(not (shutil.which("tectonic") and shutil.which("pdftocairo")), reason="needs Tectonic")
def test_the_graph_examples_compile(tmp_path):
    _, registered = figs._load(EXAMPLES, "P2")
    assert figs.compile_tikz("P2", [(n, make(f)) for n, f in registered.items()], str(tmp_path)) == []
