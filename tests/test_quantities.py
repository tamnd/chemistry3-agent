"""Tests of the units check: the dimensions and units of dims.py, quantities.yaml, and the check of the formulas of a
volume (quantities.py).

    uv run pytest tests/test_quantities.py
"""

from __future__ import annotations

import functools
import os
import tempfile
from fractions import Fraction

import pytest
from conftest import make

from chb import dims, quantities
from chb.book import Book
from chb.check import check

SETS = "content/Y1-counting/01-small-numbers/01-sets.md"
Z0 = os.path.join(os.path.dirname(__file__), "..", "testdata", "handbook")

QUANTITIES = """
- {symbol: t, name: time, dim: T, unit: s, home: Y1}
- {symbol: x, name: position, dim: L, unit: m, home: Y1}
- {symbol: v, name: speed, dim: L T^-1, unit: m/s, home: Y1}
- {symbol: a, name: acceleration, dim: L T^-2, unit: m/s^2, home: Y1}
- {symbol: g, name: free-fall acceleration, dim: L T^-2, unit: m/s^2, home: Y1}
- {symbol: m, name: mass, dim: M, unit: kg, home: Y1}
- {symbol: F, name: force, dim: M L T^-2, unit: N, home: Y1}
- {symbol: E, name: energy, dim: M L^2 T^-2, unit: J, home: Y1}
- {symbol: 'E_\\mathrm{k}', name: kinetic energy, dim: M L^2 T^-2, unit: J, home: Y1}
- {symbol: \\ell, name: length, dim: L, unit: m, home: Y1}
- {symbol: T, name: period, dim: T, unit: s, home: Y1}
- {symbol: \\omega, name: angular frequency, dim: T^-1, unit: rad/s, home: Y1}
- {symbol: \\theta, name: angle, dim: 1, unit: rad, home: Y1}
- {symbol: \\phi, name: phase, dim: 1, unit: rad, home: Y1}
- {symbol: \\tau, name: time constant, dim: T, unit: s, home: Y1}
- {symbol: k, name: spring constant, dim: M T^-2, unit: N/m, home: Y1}
- {symbol: k, name: wave number, dim: L^-1, unit: m^-1, home: Y1/01-small-numbers}
- {symbol: \\rho, name: density, dim: M L^-3, unit: kg/m^3, home: Y1}
- {symbol: p, name: pressure, dim: M L^-1 T^-2, unit: Pa, home: Y1}
- {symbol: h, name: height, dim: L, unit: m, home: Y1}
- {symbol: r, name: distance, dim: L, unit: m, home: Y1}
- {symbol: M, name: mass of a star, dim: M, unit: kg, home: Y1}
- {symbol: V, name: electric potential, dim: M L^2 T^-3 I^-1, unit: V, home: Y1}
- {symbol: U, name: potential energy, dim: M L^2 T^-2, unit: J, home: Y1}
"""

CONSTANTS = """
c:
  symbol: c
  name: speed of light in vacuum
  value: "299792458"
  uncertainty: exact
  unit: m/s
  source: SI
  version: "9th edition, 2019"
G:
  symbol: G
  name: Newtonian constant of gravitation
  value: "6.67430e-11"
  uncertainty: "0.00015e-11"
  unit: m^3 kg^-1 s^-2
  source: CODATA
  version: "2022"
g:
  symbol: g
  name: acceleration of free fall
  value: "9.81"
  uncertainty: exact
  unit: m/s^2
  source: SI
  version: "9th edition, 2019"
  digits: 3
e:
  symbol: e
  name: elementary charge
  value: "1.602176634e-19"
  uncertainty: exact
  unit: C
  source: SI
  version: "9th edition, 2019"
hbar:
  symbol: \\hbar
  name: reduced Planck constant
  value: "1.054571817...e-34"
  uncertainty: exact
  unit: J s
  source: SI
  version: "9th edition, 2019"
"""


@functools.cache
def qs() -> quantities.Quantities:
    root = tempfile.mkdtemp()
    for name, text in (("quantities.yaml", QUANTITIES), ("constants.yaml", CONSTANTS)):
        with open(os.path.join(root, name), "w", encoding="utf-8") as f:
            f.write(text)
    return quantities.load(root)


def faults(tex: str, place: str = "Y1/02-other", root: str | None = None) -> list[str]:
    """The codes of the faults of one formula."""
    q = qs()
    if root:
        q = quantities.load(root)
    scope = quantities.Scope(q, place, {"Y1"})
    dims.read(tex, scope)
    return [c for c, _ in scope.faults]


# ------------------------------------------------------------------ dimensions and units
def test_dimensions():
    assert str(dims.parse_dim("M L^2 T^-2")) == "L^2 M T^-2"
    assert dims.parse_dim("1") == dims.ONE
    assert dims.parse_dim("L^1/2") == dims.L ** Fraction(1, 2)
    assert dims.parse_dim("Θ") == dims.parse_dim("Theta") == dims.TH
    for bad in ("", "X", "L^a", "kg"):
        with pytest.raises(ValueError):
            dims.parse_dim(bad)


@pytest.mark.parametrize("unit,dim,factor", [
    ("m/s^2", "L T^-2", 1), ("kg m^2 s^-2", "M L^2 T^-2", 1), ("J/(kg K)", "L^2 T^-2 Θ^-1", 1),
    ("km/h", "L T^-1", 1 / 3.6), ("km h^-1", "L T^-1", 1 / 3.6), ("\\mu s", "T", 1e-6), ("µs", "T", 1e-6),
    ("kJ", "M L^2 T^-2", 1e3), ("N.m", "M L^2 T^-2", 1), ("N \\cdot m", "M L^2 T^-2", 1), ("eV", "M L^2 T^-2",
    1.602176634e-19), ("\\Omega", "M L^2 T^-3 I^-2", 1), ("kOhm", "M L^2 T^-3 I^-2", 1e3), ("1", "1", 1),
    ("", "1", 1), ("m^{1/2}", "L^1/2", 1), ("°", "1", 0.017453292519943295), ("GeV", "M L^2 T^-2",
    1.602176634e-10), ("mol^-1", "N^-1", 1), ("W/(m^2 K^4)", "M T^-3 Θ^-4", 1), ("au", "L", 149597870700),
    ("\\micro T", "M T^-2 I^-1", 1e-6), ("\\micro{}s", "T", 1e-6), ("\\kilo\\ohm", "M L^2 T^-3 I^-2", 1e3),
    ("\\milli m", "L", 1e-3), ("\\mega eV", "M L^2 T^-2", 1.602176634e-13), ("\\nano m", "L", 1e-9),
    ("\\pico F", "M^-1 L^-2 T^4 I^2", 1e-12), ("\\deca m", "L", 10), ("\\quetta g", "M", 1e27),
])
def test_units(unit, dim, factor):
    u = dims.parse_unit(unit)
    assert u.dim == dims.parse_dim(dim)
    assert u.factor == pytest.approx(factor)


def test_bad_units():
    for bad in ("furlong", "m/", "(m", "kmin", "m^x", "m s)", "\\micro", "\\kilo min", "\\microT", "\\micros"):
        with pytest.raises(ValueError):
            dims.parse_unit(bad)


def test_the_prefix_macros_of_siunitx():
    # \micro T is written as \mu T, so TeX and KaTeX need no siunitx
    assert dims.qty_tex("20", "\\micro T") == dims.qty_tex("20", "\\mu T") == r"20\ \mu\mathrm{T}"
    assert dims.qty_tex("3", "\\kilo m") == dims.qty_tex("3", "km")
    assert set(dims.SI_PREFIX_MACROS.values()) == set(dims.PREFIXES)


def test_numbers():
    n = dims.parse_number("9.807(3)")
    assert n.value == 9.807 and n.unc == "3" and n.ulp == pytest.approx(1e-3) and n.sig == 4
    assert dims.parse_number("6.02e23").value == 6.02e23
    assert dims.parse_number("6.02\\times 10^{23}").value == 6.02e23
    assert dims.parse_number("-1.5e-3").value == -1.5e-3
    assert dims.parse_number("0.0050").sig == 2
    with pytest.raises(ValueError):
        dims.parse_number("abc")


def test_a_bare_power_of_ten():
    """\\qty{10^4}{N/C} is 10^{4} N/C, with one significant digit and no 1 \\times."""
    n = dims.parse_number("10^4")
    assert n.value == 1e4 and n.bare and n.sig == 1 and n.ulp == 1e4
    assert dims.parse_number("10^{-3}").value == 1e-3 and dims.parse_number("-10^{5}").value == -1e5
    assert not dims.parse_number("1e4").bare
    assert dims.qty_tex("10^4", "N/C") == "10^{4}\\ \\mathrm{N}/\\mathrm{C}"
    assert dims.qty_tex("10^{-3}", "m", ",") == "10^{-3}\\ \\mathrm{m}"
    assert dims.qty_tex("-10^{5}", "") == "-10^{5}"
    assert dims.qty_tex("1e4", "N/C") == "1\\times 10^{4}\\ \\mathrm{N}/\\mathrm{C}"
    assert dims.format_number("1", 4, bare=True) == "10^{4}"
    for bad in ("10^x", "100^2", "10^{4", "10^4.5"):
        with pytest.raises(ValueError):
            dims.parse_number(bad)
    assert faults("x = \\qty{10^{-3}}{m}") == [] and faults("x = \\qty{10^3}{s}") == ["U003"]


def test_a_vector_in_components():
    assert [n.value for n in dims.parse_values("(3, -2)")] == [3, -2]
    assert [n.value for n in dims.parse_values("(3{,}5, 4, 0)")] == [3.5, 4, 0]
    assert [n.value for n in dims.parse_values("9.81")] == [9.81]
    for bad in ("(3)", "(3, x)", "()"):
        with pytest.raises(ValueError):
            dims.parse_values(bad)
    assert dims.qty_tex("(3, -2)", "m") == "(3, -2)\\ \\mathrm{m}"
    assert dims.qty_tex("(3.5, 4)", "m/s", ",") == "(3{,}5; 4)\\ \\mathrm{m}/\\mathrm{s}"


def test_symbol_keys():
    assert dims.symbol_key("v_\\mathrm{max}") == ("v_max", "v")
    assert dims.symbol_key("E_\\mathrm{k}") == ("E_k", "E")
    assert dims.symbol_key("\\mathbf{F}") == ("F", "F")
    assert dims.symbol_key("\\varepsilon_0") == ("\\epsilon_0", "\\epsilon")
    assert dims.symbol_key("m_{1}") == ("m_1", "m")
    with pytest.raises(ValueError):
        dims.symbol_key("a b")


def test_a_mark_is_part_of_the_key():
    """A dot, a bar, a hat, a tilde and a prime make a symbol of its own: \\dot m is a mass rate, not a mass."""
    assert dims.symbol_key("\\dot{m}") == ("\\dot m", "\\dot m")
    assert dims.symbol_key("\\dot m_1") == ("\\dot m_1", "\\dot m")
    assert dims.symbol_key("\\ddot{x}") == ("\\ddot x", "\\ddot x")
    assert dims.symbol_key("\\bar{v}") == dims.symbol_key("\\overline{v}") == ("\\bar v", "\\bar v")
    assert dims.symbol_key("\\bar{v_1}") == ("\\bar v_1", "\\bar v")
    assert dims.symbol_key("\\hat{\\mathbf{x}}") == ("\\hat x", "\\hat x")
    assert dims.symbol_key("\\tilde{x}") == ("\\tilde x", "\\tilde x")
    assert dims.symbol_key("v'") == dims.symbol_key("v^\\prime") == ("v'", "v'")
    assert dims.symbol_key("v'_1") == dims.symbol_key("v_1'") == ("v_1'", "v'")
    assert dims.symbol_key("\\mathbf{v}'") == ("v'", "v'")
    assert dims.symbol_key("x^*") == ("x", "x")


# ------------------------------------------------------------------ formulas
@pytest.mark.parametrize("tex", [
    "F = m a",
    "E = m c^2",
    "E_\\mathrm{k} = \\frac{1}{2} m v^2",
    "E_\\mathrm{k} = \\tfrac12 m v^2",
    "v = \\frac{dx}{dt}",
    "a = \\frac{\\mathrm{d}^2 x}{\\mathrm{d}t^2} = \\ddot{x}",
    "\\mathbf{F} = m \\mathbf{a} = m \\dot{\\mathbf{v}}",
    "T = 2\\pi \\sqrt{\\frac{\\ell}{g}}",
    "x(t) = x_0 \\cos(\\omega t + \\phi_0)",
    "x(t) = x_0 e^{-t/\\tau}",
    "x = x_0 \\exp\\left(-\\frac{t}{\\tau}\\right)",
    "\\omega = \\sqrt{k/m}",
    "x = v_0 t + \\tfrac{1}{2} a t^2",
    "v^2 = v_0^2 + 2 a (x - x_0)",
    "\\Delta x = v \\, \\Delta t",
    "x = \\int_0^t v \\, dt'",
    "x = \\int_0^t v(t') \\, \\mathrm{d}t'",
    "p = \\rho g h",
    "F = \\frac{G M m}{r^2}",
    "g \\approx \\qty{9.81}{m/s^2}",
    "v \\ll c",
    "x \\propto t^2",
    "E = \\hbar \\omega",
    "\\ln\\frac{x}{x_0} = -\\frac{t}{\\tau}",
    "T^2 \\propto r^3",
    "\\frac{d}{dt}\\left(\\tfrac12 m v^2\\right) = F v",
    "\\Delta\\left(\\tfrac12 m v^2\\right) = F x",
    "\\begin{aligned} x &= v t \\\\ &= \\qty{3}{m} \\end{aligned}",
    "x = v t, \\quad t > 0",
    "\\frac{\\partial p}{\\partial x} = -\\rho g",
    "\\sum_{i=1}^{n} m_i = M",
    "\\left| x \\right| \\le \\ell",
    "\\displaystyle x = v t",
    "\\theta = 30^\\circ",
    "x := v t",
    "\\phi = \\qty{30}{\\degree}",
    "v = \\qty{1.5e3}{km/h}",
    "x = 0",
    "\\mathbf{v} = \\qty{(3, 4)}{m/s}",
    "\\mathbf{x} = \\qty{(3, -2)}{m}",
    "\\mathbf{v} = (3, 4)\\ \\mathrm{m/s}",
    "\\mathbf{v} = \\left(3, 4\\right)\\,\\mathrm{m/s}",
    "\\mathbf{F} = (\\qty{0}{N}, \\qty{10}{N})",
    "\\mathbf{x} = (x, 0, v t)",
    "\\mathbf{v} = \\dot{\\mathbf{x}}",
    "\\bar{v} = x / t",
    "v' = v - \\qty{3}{m/s}",
    "F = \\dot{m} v",
    "a = \\frac{d}{dt} v",
    "a = \\frac{d^2 x}{dt^2}",
    "x = \\left[v t\\right]_{-\\ell/2}^{\\ell/2}",
    "x = \\left[\\frac{v t^2}{t}\\right]_0^\\ell",
    "x = \\Big[v t\\Big]^{\\ell}_{x}",
    "x = [v t]_0^t = v t",
    "\\omega = 3\\,\\unit{1/s}",
    "F = 2\\,\\unit{N}/(\\unit{m/s})\\, v",
    "\\omega = \\sqrt{2}\\,\\unit{rad/s}",
    "x < v^\\infty",
])
def test_good_formulas(tex):
    assert faults(tex) == []


@pytest.mark.parametrize("tex,code", [
    ("E = m c", "U003"),
    ("F = m v", "U003"),
    ("x = v_0 t + a t", "U003"),
    ("x = \\exp(x)", "U004"),
    ("x = x_0 e^{x}", "U004"),
    ("x = \\ell \\sin(t)", "U004"),
    ("E = \\ln m", "U004"),
    ("x = t^{v}", "U004"),
    ("x = z t", "U002"),
    ("g = \\qty{9.81}{furlongs}", "U005"),
    ("g = \\qty{9,81 x}{m/s^2}", "U005"),
    ("g = \\qty{9.81}{m/s}", "U003"),
    ("E = \\tfrac12 m v", "U003"),
    ("T = 2\\pi\\sqrt{\\ell g}", "U003"),
    ("\\displaystyle x = v", "U003"),
    ("x := v", "U003"),
    ("\\theta = x^\\circ", "U003"),
    ("\\mathbf{v} = \\qty{(3, 4)}{m}", "U003"),
    ("\\mathbf{v} = (3, 4)\\ \\mathrm{m}", "U003"),
    ("\\mathbf{F} = (\\qty{0}{N}, \\qty{10}{N})\\, t", "U003"),
    ("\\mathbf{x} = \\qty{(3)}{m}", "U005"),
    ("\\mathbf{x} = \\qty{(3, y)}{m}", "U005"),
    ("x = \\bar{v}", "U003"),
    ("x = \\left[v t\\right]^{\\ell}", "U004"),
    ("x = \\left[v\\right]_0^t", "U003"),
    ("\\omega = 3\\,\\unit{m/s}", "U003"),
    ("\\omega = 3\\,\\unit{furlongs}", "U005"),
])
def test_wrong_formulas(tex, code):
    assert code in faults(tex)


@pytest.mark.parametrize("tex", [
    "E^\\circ = \\qty{1.10}{J}",
    "E^{\\circ} = \\qty{1.10}{J}",
    "E^\\ominus = \\qty{1.10}{J}",
    "E^\\circ_\\mathrm{cell} = \\qty{1.10}{J}",
    "E_\\mathrm{cell}^\\circ = E^\\circ_1 - E^\\circ_2",
    "p^\\circ = \\qty{1}{bar}",
    "\\theta = \\ln\\frac{p}{p^\\circ}",
    "\\theta = \\left(\\frac{p_1}{p^\\circ}\\right)^2",
    "\\Delta E^\\circ = E - E^\\circ",
    "E^\\circ(T) = E + F x",
    "\\sin\\theta^\\circ = 0.5",           # a pure number with a circle is still a number of degrees
])
def test_a_circle_is_the_mark_of_a_standard_value(tex):
    assert faults(tex) == []


@pytest.mark.parametrize("tex, code", [
    ("E^\\circ = \\qty{1.10}{N}", "U003"),
    ("E^\\circ_\\mathrm{cell} = \\qty{1.10}{N}", "U003"),
    ("p^\\circ = \\qty{1}{J}", "U003"),
    ("\\theta = \\ln p^\\circ", "U004"),
    ("\\theta = \\exp(E^\\circ)", "U004"),
    ("E = E^\\circ + p^\\circ", "U003"),
    ("\\theta = (E)^\\circ", "U004"),
    ("z^\\circ = \\qty{1}{J}", "U002"),
])
def test_a_standard_value_with_a_wrong_unit(tex, code):
    assert code in faults(tex)


def test_a_standard_symbol_with_an_entry_of_its_own(tmp_path):
    root = make(tmp_path, {"quantities.yaml": QUANTITIES +
                           "- {symbol: 'p^\\circ', name: standard force, dim: M L T^-2, unit: N, home: Y1}\n"})
    assert faults("p^\\circ = \\qty{1}{N}", root=root) == []
    assert faults("p^\\circ = \\qty{1}{Pa}", root=root) == ["U003"]
    assert faults("p = \\qty{1}{Pa}", root=root) == []


def test_a_standard_symbol_of_another_volume_that_is_a_constant_too(tmp_path):
    """p° of handbook T4 stopped the table of quantities of P3: the entry does not hold there, and p° is a constant."""
    root = make(tmp_path, {"quantities.yaml": QUANTITIES +
                           "- {symbol: 'p^\\circ', name: standard force, dim: M L T^-2, unit: N, home: X1/03-gas}\n",
                           "constants.yaml": """
p_std:
  symbol: p^\\circ
  name: standard pressure
  value: "100000"
  uncertainty: exact
  unit: Pa
  source: SI
  version: "9th edition, 2019"
"""})
    q = quantities.load(root)
    assert "p°" in q.const_by_symbol
    for place, volumes in (("Y1/02-other", {"Y1"}), ("Y1/02-other", {"Y1", "X1"})):
        scope = quantities.Scope(q, place, volumes)
        dims.read("p^\\circ = \\qty{1}{Pa}", scope)
        assert scope.faults == []
        dims.read("p^\\circ = \\qty{1}{N}", scope)
        assert [c for c, _ in scope.faults] == ["U003"]


def test_a_standard_symbol_that_is_only_a_constant(tmp_path):
    """The constant p° comes before the entry of p, also when no entry has the symbol p°."""
    root = make(tmp_path, {"quantities.yaml": QUANTITIES.replace(
        "{symbol: p, name: pressure, dim: M L^-1 T^-2, unit: Pa, home: Y1}",
        "{symbol: p, name: momentum, dim: M L T^-1, unit: kg m/s, home: Y1}"), "constants.yaml": CONSTANTS + """
p_std:
  symbol: p^\\circ
  name: standard pressure
  value: "100000"
  uncertainty: exact
  unit: Pa
  source: SI
  version: "9th edition, 2019"
"""})
    assert faults("p^\\circ = \\qty{1}{Pa}", root=root) == []
    assert faults("p_1^\\circ = \\qty{1}{Pa}", root=root) == []
    assert faults("p = \\qty{1}{kg.m/s}", root=root) == []
    assert faults("p^\\circ = \\qty{1}{N}", root=root) == ["U003"]


def test_a_letter_of_another_shelf_does_not_win_over_a_constant(tmp_path):
    """The g of handbook P6 is a number of states of a whole volume. In E2, on another shelf and with no P6 before it,
    g is the constant."""
    entry = "- {symbol: g, name: number of states of a level, dim: 1, unit: 1, home: X1}\n"
    others = "\n".join(x for x in QUANTITIES.splitlines() if "symbol: g," not in x) + "\n"
    root = make(tmp_path, {"quantities.yaml": others + entry, "constants.yaml": CONSTANTS})
    q = quantities.load(root)
    for volumes, unit in (({"Y1"}, "m/s^2"), ({"Y1", "X1"}, "1")):
        scope = quantities.Scope(q, "Y1/02-other", volumes)
        dims.read("g = 2" if unit == "1" else "g = \\qty{2}{m/s^2}", scope)
        assert scope.faults == []
    assert quantities.Scope(q, "X1/01-levels", {"X1"}).pick("g")[0].home == "X1"
    # a meaning in the notation of the shelf names the entry of the other shelf
    q.notes["Y"] = {"g": [quantities.Note("number of states of a level", "Y1", False)]}
    scope = quantities.Scope(q, "Y1/02-other", {"Y1"})
    assert [e.home for e in scope.pick("g", scope.meanings("g"))] == ["X1"]


AMOUNTS = QUANTITIES + """
- {symbol: \\xi, name: extent, dim: N, unit: mol, home: Y1}
- {symbol: \\kappa, name: rate constant of order one, dim: T^-1, unit: s^-1, home: Y1}
- {symbol: 'r_\\mathrm{v}', name: rate of a reaction, dim: N L^-3 T^-1, unit: mol/(L s), home: Y1}
- {symbol: 'V_\\mathrm{s}', name: volume, dim: L^3, unit: L, home: Y1}
- {symbol: 'K_\\mathrm{w}', name: ion product, dim: 1, unit: 1, home: Y1}
"""


@pytest.fixture
def amounts(tmp_path):
    return make(tmp_path, {"quantities.yaml": AMOUNTS})


@pytest.mark.parametrize("tex", [
    # the three formulas of handbook P2, chapter 6, where J is a substance
    "r_\\mathrm{v} = \\frac{1}{\\theta}\\,\\frac{\\mathrm{d}[\\mathrm{J}]}{\\mathrm{d}t}",
    "[\\mathrm{J}] = [\\mathrm{J}]_0 + \\frac{\\theta\\,\\xi}{V_\\mathrm{s}}",
    "\\frac{\\mathrm{d}[\\mathrm{J}]}{\\mathrm{d}t} = \\frac{1}{V_\\mathrm{s}}\\,\\frac{\\mathrm{d}\\xi}{\\mathrm{d}t}",
    "r_\\mathrm{v} = -\\frac{1}{2}\\,\\mathrm{d}[\\ce{N2O5}]/\\mathrm{d}t = \\kappa\\,[\\ce{N2O5}]",
    "r_\\mathrm{v} = -\\frac{\\Delta[\\mathrm{A}]}{\\Delta t}",
    "[\\mathrm{A}] = \\qty{0.10}{mol/L}",
    "[\\ce{Ca^2+}] = \\qty{0.10}{mol/L}",
    "\\left[\\mathrm{Ca^{2+}}\\right] = \\qty{0.10}{mol/L}",
    "[\\mathrm{dye}] = \\qty{2}{mmol/L}",
    "[\\ce{A}]^2 = \\qty{4}{mol^2/L^2}",
    "[\\mathrm{A}]_0^2 = \\qty{4}{mol^2/L^2}",          # not the limits of an integral
    "[\\mathrm{A}](t) = [\\mathrm{A}]_0\\,\\mathrm{e}^{-\\kappa t}",
    "\\ln\\frac{[\\mathrm{A}]_0}{[\\mathrm{A}]} = \\kappa t",
    # the number of mol/L
    "\\ln[\\mathrm{A}] = \\ln[\\mathrm{A}]_0 - \\kappa t",
    "\\theta = -\\log_{10}[\\ce{H3O+}]",
    "[\\ce{H3O+}] = 10^{-\\theta}",
    "K_\\mathrm{w} = [\\ce{H3O+}][\\ce{OH-}]",
    "[\\ce{OH-}] = \\frac{K_\\mathrm{w}}{[\\ce{H3O+}]} = 1.0\\times10^{-12}",
    # a unit, or a bracket of a calculation
    "E = 3\\,[\\mathrm{kg}]\\,v^2",
    "E = [\\mathrm{J}/\\mathrm{kg}]\\,m",
])
def test_a_substance_in_brackets_is_a_concentration(tex, amounts):
    assert faults(tex, root=amounts) == []


@pytest.mark.parametrize("tex, code", [
    ("r_\\mathrm{v} = [\\mathrm{J}]", "U003"),
    ("E = [\\mathrm{J}]", "U003"),
    ("[\\mathrm{A}] = \\qty{0.10}{mol}", "U003"),
    ("[\\ce{Ca^2+}] = \\qty{0.10}{g/L}", "U003"),
    ("[\\ce{A}]^2 = \\qty{4}{mol/L}", "U003"),
    ("[\\mathrm{A}]_0^2 = [\\mathrm{A}]", "U003"),
    ("[\\mathrm{A}] = 2\\,[\\mathrm{B}]^2", "U003"),
    # the two sides agree when the brackets are numbers, but the sides are rates and not numbers
    ("\\frac{\\mathrm{d}[\\mathrm{J}]}{\\mathrm{d}t} = \\kappa\\,[\\mathrm{J}]^2", "U003"),
    ("\\theta = \\ln(\\kappa\\,[\\ce{A}])", "U004"),
    ("\\theta = \\exp([\\ce{A}]\\,t)", "U004"),
    ("[\\ce{A}] = [\\ce{B}] + x", "U003"),
    ("[\\ce{A}] = z", "U002"),
])
def test_a_concentration_with_a_wrong_unit(tex, code, amounts):
    assert faults(tex, root=amounts) == [code]


P_NUMBERS = AMOUNTS + """
- {symbol: p, name: pressure, dim: M L^-1 T^-2, unit: Pa, home: Y1}
- {symbol: 'K_\\mathrm{a}', name: acidity constant, dim: 1, unit: 1, home: Y1}
- {symbol: 'L_\\mathrm{c}', name: inductance, dim: M L^2 T^-2 I^-2, unit: H, home: Y1}
"""


@pytest.fixture
def acids(tmp_path):
    return make(tmp_path, {"quantities.yaml": P_NUMBERS})


@pytest.mark.parametrize("tex", [
    "\\mathrm{pH} = -\\log_{10}[\\ce{H3O+}]",
    "[\\ce{H3O+}] = 10^{-\\mathrm{pH}}",
    "\\mathrm{pH} + \\mathrm{pOH} = 14.00",
    "\\mathrm{p}K_\\mathrm{a} = -\\log_{10} K_\\mathrm{a}",
    "\\mathrm{pK}_\\mathrm{a} = \\mathrm{pK_a}",
    "\\mathrm{pH} \\approx \\tfrac{1}{2}\\,(\\mathrm{p}K_\\mathrm{a} - \\log_{10} \\theta)",
    "\\mathrm{pH} = \\mathrm{p}K_\\mathrm{a} + \\log_{10}\\frac{[\\mathrm{A^-}]}{[\\mathrm{HA}]}",
    "\\theta = 0.05916\\,\\mathrm{pH}",
    "\\Delta\\mathrm{pH} = 1",
    # a pressure and a picohenry
    "p = \\qty{1}{Pa}",
    "L_\\mathrm{c} = \\qty{5}{pH}",
])
def test_the_p_of_ph_is_an_operator(tex, acids):
    assert faults(tex, root=acids) == []


@pytest.mark.parametrize("tex, code", [
    ("p = \\mathrm{p}K_\\mathrm{a}", "U003"),
    ("L_\\mathrm{c} = \\mathrm{pH}", "U003"),
    ("\\mathrm{pH} = \\qty{7}{mol/L}", "U003"),
    ("\\mathrm{p}z = 1", "U002"),
])
def test_a_p_number_with_a_unit(tex, code, acids):
    assert code in faults(tex, root=acids)


def test_a_symbol_takes_the_entry_of_its_chapter():
    # k is a spring constant in Y1, and a wave number in its first chapter
    assert faults("\\omega = \\sqrt{k/m}", "Y1/02-other") == []
    assert faults("\\omega = \\sqrt{k/m}", "Y1/01-small-numbers/01-sets") == ["U003"]
    assert faults("\\omega t = k x", "Y1/01-small-numbers/01-sets") == []


def test_unknown_forms_are_left_out():
    assert faults("\\begin{cases} x & t > 0 \\\\ 0 & t \\le 0 \\end{cases}") == []
    assert faults("(x, t) = (\\qty{3}{m}, \\qty{2}{s})") == []   # components with different dimensions
    assert faults("x \\in \\mathbb{R}") == []
    assert faults("\\{ x : x > 0 \\}") == []


def test_formulas_of_a_body():
    body = ("Text $x = v t$ and $x$.\n\n::: law law:n2 (Second law)\nThen $F = m a$ and $m$.\n\n$$\nF = m v\n"
            "$$\n:::\n\n```text\n$$ E = m $$ {#eq:no}\n```\n\n$$ E = m c^2 $$ {#eq:e}\n")
    got = [(f.line, f.tex.strip(), quantities.checked(f)) for f in quantities.formulas(body, 1)]
    assert got == [(1, "x = v t", False), (1, "x", False), (4, "F = m a", True), (4, "m", False),
                   (6, "F = m v", True), (15, "E = m c^2", True)]


# ------------------------------------------------------------------ the check of a handbook
def page(body: str) -> str:
    return f"---\ntitle: Sets\n---\n\n{body}\n"


def codes(root: str) -> list[tuple[str, str, int]]:
    return [(d.code, d.path, d.line) for d in check(Book(root)) if d.code.startswith("U")]


def test_a_wrong_equation_fails_the_check(tmp_path):
    body = ("A **set** is a collection of things, and @thm:three counts one [@euclid300, Book VII].\n\n"
            "::: definition def:set (Set)\nA set is a collection of distinct objects.\n:::\n\n"
            "::: theorem thm:three (Three dots)\nThe row has three dots, as @eq:sum shows.\n:::\n\n"
            "$$\nE = m c\n$$ {#eq:sum}\n\n$$\nx = \\exp(x)\n$$ {#eq:exp}\n\n$$ E = m c^2 $$ {#eq:right}\n\n"
            "::: proof\nCount them one by one.\n:::\n\n::: check chk:count\nHow many dots are there?\n:::\n")
    root = make(str(tmp_path), {"quantities.yaml": QUANTITIES, "constants.yaml": CONSTANTS, SETS: page(body)})
    assert codes(root) == [("U003", SETS, 15), ("U003", SETS, 19), ("U004", SETS, 19)]
    d = [x for x in check(Book(root)) if x.code == "U003"][0]
    assert "`E` is L^2 M T^-2" in d.msg and "`m c` is L M T^-1" in d.msg
    # a volume in natural units has no units check
    vol = os.path.join(root, "content", "Y1-counting", "volume.yaml")
    with open(vol, "a", encoding="utf-8") as f:
        f.write("units: natural\n")
    assert codes(root) == []


def test_no_quantities_yaml_no_check(tmp_path):
    body = "$$\nE = m c\n$$ {#eq:sum}\n"
    root = make(str(tmp_path), {SETS: page(body)})
    assert quantities.load(root) is None
    assert not [x for x in check(Book(root)) if x.code.startswith("U")]


def test_the_faults_of_quantities_yaml(tmp_path):
    bad = """
- {symbol: v, name: speed, dim: L T^-1, unit: m/s, home: Y1}
- {symbol: v, name: speed again, dim: L T^-1, unit: m/s, home: Y1}
- {symbol: x, name: position, dim: L, unit: s, home: Y1}
- {symbol: y, name: position, dim: Q, unit: m, home: Y1}
- {symbol: z, name: position, dim: L, unit: m, home: mechanics}
- {symbol: w, name: width, dim: L, unit: m}
- {symbol: a b, name: two, dim: L, unit: m, home: Y1}
- {symbol: u, name: speed, dim: L T^-1, unit: m/s, home: Y1, note: extra}
- just a string
"""
    root = make(str(tmp_path), {"quantities.yaml": bad})
    d = Book(root).diags
    q = quantities.load(root, d)
    got = [(x.code, x.line) for x in d]
    assert got == [("U001", n) for n in (2, 3, 4, 5, 6, 7, 8, 9)]
    assert sorted(q.by_key) == ["u", "v", "x"]
    root = make(str(tmp_path), {"quantities.yaml": "a: 1\n"})
    d = Book(root).diags
    quantities.load(root, d)
    assert [x.code for x in d] == ["U001"]


def test_the_constants_give_their_dimensions(tmp_path):
    root = make(str(tmp_path), {"quantities.yaml": QUANTITIES, "constants.yaml": CONSTANTS})
    assert faults("E = m c^2", root=root) == []
    assert faults("E = m c", root=root) == ["U003"]
    assert faults("F = \\frac{G M m}{r^2}", root=root) == []
    assert faults("F = \\frac{G M m}{r}", root=root) == ["U003"]
    assert faults("E = \\const{hbar} \\omega", root=root) == []
    assert faults("E = \\const{hbar}", root=root) == ["U003"]


def test_z0_passes_the_units_check():
    book = Book(Z0)
    q = quantities.load(Z0, book.diags)
    assert q is not None and not list(book.diags)
    v = book.volume("Z0")
    read = 0
    for f in v.files:
        scope = quantities.Scope(q, quantities.place_of(v, f.rel), {"Z0"})
        for fm in quantities.formulas(f.body, f.line0):
            if quantities.checked(fm):
                read += len(dims.read(book.notation.expand(f"$${fm.tex}$$")[2:-2], scope))
                assert scope.faults == [], (f.rel, fm.tex)
    assert read >= 2
    assert not [x for x in check(book) if x.code.startswith("U")]


@pytest.mark.parametrize("tex, codes", [
    ("\\Delta t = 1.89\\ \\mathrm{s} - 0.146\\ \\mathrm{s}", []),
    ("t = 2\\ \\mathrm{s}", []),
    ("a = 5.0\\ \\text{m/s}^2", []),
    ("v = 12~\\mathrm{m/s}", []),
    ("F = 1200\\ \\text{kg} \\times 5.0\\ \\text{m/s}^2", []),
    ("x = 3\\ \\mathrm{s}", ["U003"]),
    ("x = 3\\ \\mathrm{m} \\text{ and } t = 4\\ \\mathrm{s}", []),
    ("x = 3 \\text{ at } t = 4\\ \\mathrm{s}", ["U003"]),
    ("v = 12.3 \\pm 0.4\\ \\mathrm{m/s}", []),
    ("t = \\sqrt{0.02^2 + 0.02^2}\\ \\mathrm{s} = 0.028\\ \\mathrm{s}", []),
    ("x = \\frac{30^2}{2 \\times 9.81}\\,\\mathrm{m}", []),
    ("x = v \\cos\\theta\\; t - \\tfrac12 g t^2", []),
    ("x = v \\cos\\theta t", ["U004", "U003"]),
])
def test_a_number_with_its_unit_in_roman(tex, codes):
    assert faults(tex) == codes


# ------------------------------------------------------------------ the notation of the shelf
NOTATION = """
symbols:
  - {latex: '\\mathbf{a}', meaning: acceleration, volume: Y1/01-small-numbers, local: false}
  - {latex: k, meaning: wave number, volume: Y1/02-other, local: true}
  - {latex: 'm, M', meaning: 'mass; M for a large body', volume: Y1/01-small-numbers, local: false}
"""

BOHR = """a_0:
  symbol: a_0
  name: Bohr radius
  value: "5.29177210544e-11"
  uncertainty: "0.00000000082e-11"
  unit: m
  source: CODATA
  version: "2022"
"""

OTHER_SHELF = """
- {symbol: B, name: bulk modulus, dim: M L^-1 T^-2, unit: Pa, home: Y2}
- {symbol: B, name: surface tension, dim: M T^-2, unit: N/m, home: X1}
"""


def test_the_notation_of_the_shelf_comes_first(tmp_path):
    files = {"quantities.yaml": QUANTITIES + OTHER_SHELF, "constants.yaml": CONSTANTS + BOHR}
    bare = make(str(tmp_path / "bare"), files)
    root = make(str(tmp_path / "shelf"), {**files, "notation/Y.yaml": NOTATION})
    q = quantities.load(root)
    assert [n.meaning for n in q.notes["Y"]["M"]] == ["mass; M for a large body"]
    # a_0 is the Bohr radius without the notation, and \mathbf{a}_0 an initial acceleration where the notation gives
    # \mathbf{a}; the bold a of the notation does not give its meaning to the plain a
    assert faults("\\mathbf{v} = \\mathbf{a}_0 t", root=bare) == ["U003"]
    assert faults("\\mathbf{v} = \\mathbf{a}_0 t", root=root) == []
    assert faults("\\mathbf{x} = \\mathbf{a}_0", root=root) == ["U003"]
    assert faults("v = a_0 t", root=root) == ["U003"]
    # the meaning that the notation gives in the chapter picks the entry of k
    assert faults("k x = \\theta", root=bare) == ["U003"]
    assert faults("k x = \\theta", root=root) == []
    assert faults("k x = \\theta", place="Y1/03-more", root=root) == ["U003"]
    # the entries of another shelf count only when the shelf has none
    assert faults("B = p", root=root) == []
    assert faults("B = k", place="Y1/03-more", root=root) == ["U003"]


def test_an_entry_of_the_chapter_comes_before_a_meaning_of_the_shelf(tmp_path):
    """k is a spring constant in the notation of the whole shelf, and quantities.yaml gives it as a wave number in
    Y1/01-small-numbers: the entry of the chapter wins there, as k of M1/12-orbits does over the spring constant."""
    spring = NOTATION + "  - {latex: k, meaning: spring constant, volume: Y1/01-small-numbers, local: false}\n"
    root = make(str(tmp_path), {"quantities.yaml": QUANTITIES, "constants.yaml": CONSTANTS,
                                "notation/Y.yaml": spring})
    assert faults("k x = \\theta", place="Y1/01-small-numbers/01-sets", root=root) == []
    assert faults("k x = \\theta", place="Y1/03-more", root=root) == ["U003"]
    assert faults("\\omega = \\sqrt{k/m}", place="Y1/03-more", root=root) == []
    # the meaning local to Y1/02-other comes first
    assert faults("k x = \\theta", place="Y1/02-other", root=root) == []


LOCAL = QUANTITIES + """
- {symbol: m, name: magnetic moment of a current loop, dim: L^2 I, unit: A m^2, home: Y1/08-sources}
- {symbol: c, name: distance from the centre of an ellipse to a focus, dim: L, unit: m, home: Y1/12-orbits}
"""


def test_an_entry_of_a_chapter_holds_in_that_chapter_only(tmp_path):
    """m is a mass in Y1 and a magnetic moment in Y1/08-sources only, as m of E1/08-sources-of-field: in the chapters
    before and after it m is the mass. An entry of a chapter does not hide a constant elsewhere: c is the distance to a
    focus in Y1/12-orbits and the speed of light in the other chapters."""
    root = make(str(tmp_path), {"quantities.yaml": LOCAL, "constants.yaml": CONSTANTS})
    for place in ("Y1/02-other", "Y1/07-field/01-x", "Y1/13-late/02-y", "Y1"):
        assert faults("m = F/a", place=place, root=root) == [], place
        assert faults("x = c t", place=place, root=root) == [], place
    assert faults("m = F/a", place="Y1/08-sources/01-loop", root=root) == ["U003"]
    assert faults("m = \\qty{2}{A m^2}", place="Y1/08-sources/01-loop", root=root) == []
    assert faults("m = \\qty{2}{A m^2}", place="Y1/13-late", root=root) == ["U003"]
    assert faults("x = c t", place="Y1/12-orbits/01-kepler", root=root) == ["U003"]
    assert faults("x = c", place="Y1/12-orbits/01-kepler", root=root) == []


def test_a_bold_symbol_is_not_its_plain_letter(tmp_path):
    """The notation of E gives \\mathbf{m} as the magnetic dipole moment in the whole shelf: that is not a meaning of
    the plain m, which stays the mass in E1/07, as \\mathbf{m} stays a moment in E1/08 and in the other chapters. A
    bold symbol with no meaning of its own takes those of its plain letter, as \\mathbf{B} of B (here the surface
    tension of another shelf, not the bulk modulus of the shelf)."""
    moment = "symbols:\n  - {latex: '\\mathbf{m}', meaning: magnetic moment, volume: Y1/08-sources, local: false}\n" \
        "  - {latex: B, meaning: surface tension, volume: Y1, local: false}\n"
    root = make(str(tmp_path), {"quantities.yaml": LOCAL + OTHER_SHELF, "constants.yaml": CONSTANTS,
                                "notation/Y.yaml": moment})
    q = quantities.load(root)
    assert "m" not in q.notes["Y"] and [n.meaning for n in q.notes["Y"]["\\mathbf m"]] == ["magnetic moment"]
    assert faults("m = F/a", place="Y1/07-field/02-motion", root=root) == []
    assert faults("m = \\qty{2}{A m^2}", place="Y1/07-field/02-motion", root=root) == ["U003"]
    assert faults("\\mathbf{m} = \\qty{2}{A m^2}", place="Y1/08-sources/01-loop", root=root) == []
    assert faults("\\boldsymbol{m} = \\qty{2}{A m^2}", place="Y1/07-field/02-motion", root=root) == []
    assert faults("\\mathbf{m} = F/a", place="Y1/08-sources/01-loop", root=root) == ["U003"]
    assert faults("\\mathbf{B} = \\qty{2}{N/m}", place="Y1/07-field", root=root) == []
    assert faults("\\mathbf{B} = p", place="Y1/07-field", root=root) == ["U003"]


def test_an_entry_of_a_chapter_can_name_other_chapters_or_be_global(tmp_path):
    """`chapters` lists the other chapters where an entry of a chapter holds, and `global: true` makes it hold
    everywhere, as an entry of a volume. With no entry that holds at the place, an entry of another chapter is the
    last resort."""
    named = LOCAL.replace("home: Y1/08-sources}", "home: Y1/08-sources, chapters: [Y1/09-matter]}")
    root = make(str(tmp_path / "named"), {"quantities.yaml": named, "constants.yaml": CONSTANTS})
    assert faults("m = \\qty{2}{A m^2}", place="Y1/09-matter/01-x", root=root) == []
    assert faults("m = F/a", place="Y1/09-matter/01-x", root=root) == ["U003"]
    assert faults("m = F/a", place="Y1/10-after", root=root) == []
    # an entry of a volume of another shelf does not hide the entries of the shelf, as sigma of E1 in M1/01
    other = named + "- {symbol: \\sigma, name: charge per unit area, dim: L^-2 T I, unit: C/m^2, home: X1}\n" \
        "- {symbol: \\sigma, name: mass per unit area, dim: M L^-2, unit: kg/m^2, home: Y1/05-five}\n"
    root = make(str(tmp_path / "other"), {"quantities.yaml": other, "constants.yaml": CONSTANTS})
    assert faults("\\sigma = \\qty{2}{kg/m^2}", place="Y1/02-other", root=root) == []
    assert faults("\\sigma = \\qty{2}{C/m^2}", place="Y1/02-other", root=root) == ["U003"]
    # an index of another shelf does not hide the letter of the shelf, as I_1 of M2/12 (an intensity) in E1
    index = QUANTITIES + "- {symbol: I, name: electric current, dim: I, unit: A, home: Y1}\n" \
        "- {symbol: I_1, name: intensity of one source, dim: M T^-3, unit: W/m^2, home: X1/12-interference}\n"
    root = make(str(tmp_path / "index"), {"quantities.yaml": index, "constants.yaml": CONSTANTS})
    assert faults("I_1 = \\qty{2}{A}", place="Y1/02-other", root=root) == []
    assert faults("I_1 = \\qty{2}{W/m^2}", place="Y1/02-other", root=root) == ["U003"]
    assert faults("I_1 = \\qty{2}{W/m^2}", place="X1/12-interference", root=root) == []
    # nor does an entry of another chapter of the shelf that does not hold here, as I_1 of M2/12 in M1/09, where the
    # letter I is the moment of inertia; in its chapter, and with a meaning in the notation, the index comes first
    inertia = QUANTITIES + "- {symbol: I, name: moment of inertia, dim: M L^2, unit: kg m^2, home: Y1}\n" \
        "- {symbol: I_1, name: intensity of one source, dim: M T^-3, unit: W/m^2, home: Y1/12-interference}\n"
    root = make(str(tmp_path / "inertia"), {"quantities.yaml": inertia, "constants.yaml": CONSTANTS})
    assert faults("I_1 = \\qty{3.5}{kg m^2}", place="Y1/09-spin/02-x", root=root) == []
    assert faults("I_1 = \\qty{2}{W/m^2}", place="Y1/09-spin/02-x", root=root) == ["U003"]
    assert faults("I_1 = \\qty{2}{W/m^2}", place="Y1/12-interference/01-x", root=root) == []
    assert faults("I_1 = \\qty{3.5}{kg m^2}", place="Y1/12-interference/01-x", root=root) == ["U003"]
    noted = "symbols:\n  - {latex: I_1, meaning: intensity of one source, volume: Y1, local: false}\n"
    root = make(str(tmp_path / "noted"), {"quantities.yaml": inertia, "constants.yaml": CONSTANTS,
                                          "notation/Y.yaml": noted})
    assert faults("I_1 = \\qty{2}{W/m^2}", place="Y1/09-spin/02-x", root=root) == []
    # an index that is not a number names another quantity, as A_\mathrm{c} (an area of M2/06) in M2/07
    area = inertia + "- {symbol: 'I_\\mathrm{c}', name: area of a cross-section, dim: L^2, unit: m^2, " \
        "home: Y1/06-rods}\n"
    root = make(str(tmp_path / "area"), {"quantities.yaml": area, "constants.yaml": CONSTANTS})
    assert faults("I_\\mathrm{c} = \\qty{2}{m^2}", place="Y1/07-waves/02-x", root=root) == []
    # a number as index is a value of the entry of the index n of the letter where that entry holds, as b_3 of the
    # Fourier coefficient b_n in M2/08 (with b the drag of M1, and b_1 of another shelf)
    fourier = QUANTITIES + "- {symbol: b, name: coefficient of linear drag, dim: M T^-1, unit: kg/s, home: Y1}\n" \
        "- {symbol: b_n, name: Fourier coefficient of the mode n, dim: L, unit: m, home: Y1/08-standing}\n" \
        "- {symbol: b_1, name: bond of a molecule, dim: 1, unit: 1, home: X1/01-vectors}\n"
    root = make(str(tmp_path / "fourier"), {"quantities.yaml": fourier, "constants.yaml": CONSTANTS})
    for b in ("b_1", "b_3"):
        assert faults(b + " = \\qty{2.29}{mm}", place="Y1/08-standing/05-timbre", root=root) == [], b
        assert faults(b + " = \\qty{2}{kg/s}", place="Y1/08-standing/05-timbre", root=root) == ["U003"], b
        assert faults(b + " = \\qty{2}{kg/s}", place="Y1/02-other", root=root) == [], b
    # a constant with an index stays the constant where the letter has another entry, as \varepsilon_0 in E1, which
    # has an entry in F3/02: here a_0 (the Bohr radius) with an entry of another chapter or of another shelf
    for home in ("Y1/12-interference", "X1/12-interference"):
        bohr = QUANTITIES + f"- {{symbol: a_0, name: speed of a wave, dim: L T^-1, unit: m/s, home: {home}}}\n"
        root = make(str(tmp_path / ("bohr" + home[0])), {"quantities.yaml": bohr, "constants.yaml": CONSTANTS + BOHR})
        assert faults("x = a_0", place="Y1/09-spin/02-x", root=root) == [], home
    wide = QUANTITIES + "- {symbol: H, name: height of a tower, dim: L, unit: m, home: Y1/03-more}\n"
    root = make(str(tmp_path / "wide"), {"quantities.yaml": wide, "constants.yaml": CONSTANTS})
    assert faults("H = \\qty{3}{m}", place="Y1/05-five", root=root) == []
    glob = LOCAL.replace("home: Y1/12-orbits}", "home: Y1/12-orbits, global: true}")
    root = make(str(tmp_path / "global"), {"quantities.yaml": glob, "constants.yaml": CONSTANTS})
    assert faults("x = c", place="Y1/02-other", root=root) == []
    assert faults("x = c t", place="Y1/02-other", root=root) == ["U003"]


@pytest.mark.parametrize("extra, ok", [
    ("chapters: [Y1/09-matter, Y1/10-after]", True),
    ("global: true", True),
    ("chapters: Y1/09-matter", False),
    ("chapters: [Y1]", False),
    ("global: maybe", False),
    ("scope: Y1", False),
])
def test_the_fields_chapters_and_global(tmp_path, extra, ok):
    root = make(str(tmp_path), {"quantities.yaml": QUANTITIES + "- {symbol: m, name: magnetic moment, dim: L^2 I, "
                                f"unit: A m^2, home: Y1/08-sources, {extra}}}\n", "constants.yaml": CONSTANTS})
    d = Book(root).diags
    quantities.load(root, d)
    assert [x.code for x in d if x.code == "U001"] == ([] if ok else ["U001"])


MARKED = """
- {symbol: '\\dot{q}', name: heat flux, dim: M T^-3, unit: W/m^2, home: Y1}
- {symbol: '\\tilde{x}', name: position in units of the length, dim: 1, unit: '1', home: Y1}
- {symbol: "x'", name: position in units of the length, dim: 1, unit: '1', home: Y1}
"""


def test_a_symbol_with_a_mark_has_its_own_entry(tmp_path):
    """A symbol with a dot, a bar, a hat, a tilde or a prime takes its own entry first; without one it is its letter,
    and a dot is a time derivative."""
    bare = make(str(tmp_path / "bare"), {"quantities.yaml": QUANTITIES, "constants.yaml": CONSTANTS})
    root = make(str(tmp_path / "marked"), {"quantities.yaml": QUANTITIES + MARKED, "constants.yaml": CONSTANTS})
    for tex in ("\\tilde{x} = x / \\ell", "x' = x / \\ell", "\\tilde{x}_1 = x / \\ell", "x'_1 = x / \\ell"):
        assert faults(tex, root=bare) == ["U003"], tex
        assert faults(tex, root=root) == [], tex
    assert faults("\\dot{q} = \\qty{3}{W/m^2}", root=bare) == ["U002"]
    assert faults("\\dot{q} = \\qty{3}{W/m^2}", root=root) == []
    # the letter without the mark keeps its own entry, and a dot without an entry is a derivative
    assert faults("x = \\qty{3}{m}", root=root) == []
    assert faults("\\dot{x} = v", root=root) == []
    assert faults("\\Delta \\tilde{x} = \\Delta x / \\ell", root=root) == []


def test_a_d_alone_over_a_number_is_a_symbol(tmp_path):
    """d/2 and d^2/4z^2 are the distance d, not the operator d/dt: a d alone is a derivative only over a part that
    starts with d (E1/02-electric-field, the torque on a dipole). So is a d before an operator, as d^2/4 - x^2/4."""
    root = make(str(tmp_path), {"quantities.yaml": QUANTITIES + "- {symbol: d, name: distance, dim: L, unit: m, "
                                "home: Y1}\n", "constants.yaml": CONSTANTS})
    for tex in ("F x = 2 F \\frac{d}{2}", "x^2 = \\frac{d^2}{4}", "\\frac{d^2}{4 x^2} = \\theta",
                "a = \\frac{d}{dt} v", "a = \\frac{d^2 x}{dt^2}", "v = \\frac{\\mathrm{d}x}{\\mathrm{d}t}"):
        assert faults(tex, root=root) == [], tex
    assert faults("F = 2 F \\frac{d}{2}", root=root) == ["U003"]
    # a d with a power before an operator is the distance too: x^2/(d^2/4 - x^2/4) of M2/12, the quiet lines
    for tex in ("\\theta = \\frac{x^2}{d^2/4 - x^2/4}", "\\theta = \\frac{x^2}{d^2 + x^2}",
                "\\theta = \\frac{x}{d/2 - x}"):
        assert faults(tex, root=root) == [], tex
    assert faults("\\theta = \\frac{x^2}{d^2/4 - x^2/4} + x", root=root) == ["U003"]
    assert faults("\\theta = \\frac{x}{d^2/4}", root=root) == ["U003"]


# ------------------------------------------------------------------ warnings until v0.2.0
@pytest.mark.parametrize("fault", [False, True])
def test_the_units_are_warnings_until_v0_2_0(tmp_path, monkeypatch, fault):
    """U001 to U008 and N001 to N003 are warnings while the writers convert the text; the commit of chb v0.2.0 sets
    constants.UNITS_ARE_FAULTS and makes them faults. U005 and U007 are faults at all times: chb cannot write the
    macro, and TeX stops on it. N004, a new value of a symbol, is a warning at all times."""
    from chb import constants
    monkeypatch.setenv("CHB_NO_CHECK_CACHE", "1")
    monkeypatch.setattr(constants, "UNITS_ARE_FAULTS", fault)
    body = ("::: example ex:drop (A drop)\nA stone falls through $h = \\qty{20.0}{m}$, with $g = \\qty{9.81}{m/s^2}$."
            "\n$$\nv = \\sqrt{2 g h} = \\qty{19.0}{m/s}\n$$\nA new value is "
            "$v = \\qty{25.0}{m/s}$.\n:::\n\n$$\nE = m c\n$$ {#eq:wrong}\n\n"
            "Here \\const{nothing}, \\qty{3}{furlongs} and $G = 6.674\\times 10^{-11}$.\n")
    consts = CONSTANTS + "bad:\n  symbol: b\n"
    root = make(str(tmp_path), {"quantities.yaml": QUANTITIES + "- {symbol: q}\n", "constants.yaml": consts,
                                SETS: page(body)})
    got = sorted((d.code, d.level) for d in check(Book(root)) if d.code[0] in "NU")
    level = "fault" if fault else "warning"
    assert got == [(c, "fault" if c in ("U005", "U007") else "warning" if c == "N004" else level)
                   for c in ("N002", "N004", "U001", "U003", "U005", "U006", "U007", "U008")]


@pytest.mark.parametrize("tex, codes", [
    (r"F = -U'(x)", []),
    (r"k = U''(x)", []),
    (r"F = -U'(t)", ["U003"]),
    (r"U'(x) = (3U/x)(1 - x^2/\ell^2)", []),
    (r"v' = v", []),
])
def test_a_prime_with_an_argument_is_a_derivative(tex, codes):
    """U'(x) with no entry U' is the derivative of U by x, so U over x; U''(x) is U over x^2."""
    assert faults(tex) == codes


def faults_in_order(*texs: str, place: str = "Y1/02-other") -> list[list[str]]:
    """The codes of the faults of each formula of one file, read in order with one scope."""
    scope = quantities.Scope(qs(), place, {"Y1"})
    out = []
    for tex in texs:
        scope.faults = []
        dims.read(tex, scope)
        out.append([c for c, _ in scope.faults])
    return out


@pytest.mark.parametrize("texs, codes", [
    ((r"F = -U'",), [["U003"]]),
    ((r"U = U(x)", r"F = -U'", r"k = U''"), [[], [], []]),
    ((r"U = U(x, t)", r"F = -U'"), [[], []]),
    ((r"U = U(2x)", r"F = -U'"), [[], ["U003"]]),
    ((r"U = U(t)", r"F = -U'"), [[], ["U003"]]),
    ((r"v = v(t)", r"v' = v", r"a = v'"), [[], [], []]),
    ((r"F = -U'\left(1 + \frac{x}{x}\right)",), [["U003"]]),
    ((r"U = U(x)", r"F = -U'\left(1 + \frac{x}{x}\right)"), [[], []]),
    ((r"U = U(x)", r"F = -U'(t)"), [[], ["U003"]]),
    ((r"F = (x U)''",), [["U003"]]),
    ((r"U = U(x)", r"F = (x U)''"), [[], []]),
    ((r"U = U(x)", r"F = (x v)''"), [[], ["U003"]]),
])
def test_a_prime_after_a_function_of_one_variable(texs, codes):
    """When the file used U before as U(x), or U(x, t), U' and U'' with no argument can be its derivatives by x. They
    can still be a value of U, as v' is a value of v. U' before a bracket that is not one symbol can also be U' times
    the bracket, and a prime after a bracket with U in it, as (x U)'', can be a derivative by x."""
    assert faults_in_order(*texs) == codes


@pytest.mark.parametrize("tex, codes", [
    (r"x = \mathrm{Re}\left[x\,e^{\mathrm{i}\omega t}\right]", []),
    (r"x = \mathrm{Re}\,x\,e^{\mathrm{i}\omega t} + v t", []),
    (r"x = \operatorname{Re}(v\,e^{\mathrm{i}\omega t})", ["U003"]),
    (r"v = \operatorname{Im}(v)", []),
    (r"x = \Re\, x", []),
    (r"\mathrm{Re} = 2", ["U002"]),
])
def test_the_real_and_the_imaginary_part(tex, codes):
    """\\mathrm{Re} and \\operatorname{Im} before a factor are the real and the imaginary part, with the dimension of
    the factor. \\mathrm{Re} with no factor after it is a symbol, as the Reynolds number."""
    assert faults(tex) == codes


@pytest.mark.parametrize("tex, codes", [
    (r"OB = v t", []),
    (r"OP = OB\cos\theta", []),
    (r"OB^2 = x^2 + h^2", []),
    (r"OB = t", ["U003"]),
    (r"FT = x", ["U003"]),
    (r"O = x", ["U002"]),
    (r"O B = x", ["U002", "U002"]),
    (r"OB_1 = x", ["U002", "U002"]),
])
def test_a_segment_between_two_points(tex, codes):
    """OB in a figure: two or three capital letters with no space, one of which has no entry, are a length. FT, with
    an entry for each letter, is still a product."""
    assert faults(tex) == codes


@pytest.mark.parametrize("tex, codes", [
    (r"\mathrm{d}m = \rho\,\mathrm{d}V", []),
    (r"m = \int \rho\, dV", []),
    (r"\mathrm{d}U = q\,\mathrm{d}V", ["U002"]),
    (r"\mathrm{d}m = \rho\,\mathrm{d}x", ["U003"]),
    (r"\frac{\mathrm{d}V}{\mathrm{d}x} = x^2", ["U003"]),
    (r"\frac{\partial V}{\partial x} = x^2", ["U003"]),
])
def test_dv_is_an_element_of_volume(tex, codes):
    """dV is an element of volume also when V is the electric potential: dm = \\rho\\,dV."""
    assert faults(tex) == codes



# ------------------------------------------------------------------ the appendix of the quantities
BACK = "content/Y1-counting/99-back/quantities.md"
APPENDIX_QUANTITIES = """
- {symbol: x, name: position, dim: L, unit: m, home: Y1}
- {symbol: v, name: speed, dim: L T^-1, unit: m/s, home: Y1}
- {symbol: m, name: mass, dim: M, unit: kg, home: Y1}
- {symbol: k, name: spring constant, dim: M T^-2, unit: N/m, home: Y1/01-small-numbers}
- {symbol: \\theta, name: angle; phase, dim: 1, unit: rad, home: Y1}
- {symbol: T, name: temperature, dim: Theta, unit: K, home: Y1}
"""


def test_the_cells_of_the_table():
    assert quantities.dim_tex(dims.parse_dim("M L^2 T^-2")) == r"\mathsf{L}^{2}\,\mathsf{M}\,\mathsf{T}^{-2}"
    assert quantities.dim_tex(dims.parse_dim("Theta")) == r"\mathsf{\Theta}"
    assert quantities.dim_tex(dims.parse_dim("L^1/2")) == r"\mathsf{L}^{1/2}"
    assert quantities.dim_tex(dims.ONE) == "1"
    assert quantities.unit_tex("m/s") == dims.parse_unit("m/s").tex
    assert quantities.unit_tex("1") == "1"
    table = {"speed": "tốc độ", "angle": "góc", "phase": "pha"}
    assert quantities.name_in("speed", None) == "speed"
    assert quantities.name_in("Speed", table) == "tốc độ"
    assert quantities.name_in("angle; phase", table) == "góc; pha"
    # a name with no word in the language stays English, in italics (the rule of the glossary)
    assert quantities.name_in("angle; mass", table) == "*angle; mass*"
    assert quantities.name_in("mass", table) == "*mass*"


def test_the_names_in_a_language(tmp_path):
    root = make(str(tmp_path), {
        "i18n/vi/glossary.yaml": "entries:\n  - {en: speed, vi: tốc độ, home: M1, source: GDPT 2018}\n"
                                 "  - {en: Mass, vi: khối lượng, home: M1, source: GDPT 2018}\n",
        "i18n/vi/quantities.yaml": "speed: tốc độ (của vật)\nangle: góc\nphase:\n"})
    # the names of the language come first, then the glossary; an empty name counts for nothing
    assert quantities.names(root, "vi") == {"speed": "tốc độ (của vật)", "mass": "khối lượng", "angle": "góc"}
    assert quantities.names(root, "fr") == {}


def test_the_entries_that_a_volume_uses(tmp_path):
    body = "The speed is $v = x / t$, and $m$ is a mass.\n\n$$\nv = 2 x\n$$ {#eq:v}\n"
    root = make(str(tmp_path), {"quantities.yaml": APPENDIX_QUANTITIES, SETS: page(body)})
    book = Book(root)
    v = book.volume("Y1")
    got = quantities.used(book, v, quantities.load(root))
    # the order of quantities.yaml; k has its home in the chapter, and T is not used
    assert [(ch.num, [e.symbol for e in es]) for ch, es in got] == [(1, ["x", "v", "m", "k"])]
    md = quantities.appendix(got, book.s, lambda ch: ch.title, None)
    assert md.startswith("### Chapter 1: Small numbers {.unnumbered}\n\n| Symbol | Name | SI unit | Dimension |\n")
    assert "| $v$ | speed | $" + dims.parse_unit("m/s").tex + r"$ | $\mathsf{L}\,\mathsf{T}^{-1}$ |" in md
    assert quantities.appendix([], book.s, lambda ch: ch.title, None) == ""


def test_the_name_of_a_quantity_stands_in_the_text():
    text = "a number of molecules hold two nuclei, and the temperature of the gas rises"
    assert quantities._said("thermodynamic temperature", text)
    assert quantities._said("mass; number of molecules", text)
    assert not quantities._said("distance from the nucleus", text) and not quantities._said("molar entropy", text)
    assert quantities._said("half-life", "the half life of iodine") and quantities._said("half life", "a half-life")
    assert quantities._said("Debye-Hückel constant", "the constant of debye-hückel")
    assert not quantities._said("rate constant of a first-order step", "first, the rate constant; the order of a step")


def test_an_entry_of_another_volume_needs_its_name(tmp_path):
    """The m of Y1 is a mass. An m of Y2 that is no mass gets no row, and in Y1 the entry holds."""
    sums = "content/Y2-adding/01-sums/01-two-sets.md"
    for n, (body, want) in enumerate([("The number of tries is $m = 3$.\n", []), ("The mass is $m = 3$.\n", ["m"])]):
        files = {"quantities.yaml": APPENDIX_QUANTITIES, sums: page(body), SETS: page(body)}
        root = make(str(tmp_path / str(n)), files)
        book, qs = Book(root), quantities.load(root)
        assert [e.symbol for _, es in quantities.used(book, book.volume("Y2"), qs) for e in es] == want
        assert "m" in [e.symbol for _, es in quantities.used(book, book.volume("Y1"), qs) for e in es]


SUMS = "content/Y2-adding/01-sums/01-two-sets.md"


def rows(root: str, code: str = "Y2") -> tuple[list[str], list[quantities.LeftOut]]:
    """The symbols of the table of a volume, and what it leaves out."""
    book, left = Book(root), []
    got = quantities.used(book, book.volume(code), quantities.load(root), left)
    return [e.symbol for _, es in got for e in es], left


@pytest.mark.parametrize("symbol, tex, there", [
    ("H^\\circ", "H^\\circ = 2", True),
    ("S_\\mathrm{m}", "S_\\mathrm{m} = 2", True),
    ("S_\\mathrm{m}", "S_{\\mathrm{m}} = 2", True),
    ("Z_\\mathrm{eff}", "Z_\\text{eff} = 2", True),
    ("E_\\mathrm{i}", "E_i = 2", False),            # the energy of the state i is no ionization energy
    ("r_0", "r_0 = 2", False),
])
def test_a_mark_is_as_good_as_the_name(tmp_path, symbol, tex, there):
    entry = f"- {{symbol: '{symbol}', name: molar something, dim: 1, unit: 1, home: Y1}}\n"
    root = make(str(tmp_path), {"quantities.yaml": APPENDIX_QUANTITIES + entry, SUMS: page(f"Here ${tex}$.\n")})
    got, left = rows(root)
    assert got == ([symbol] if there else []) and [x.entry.symbol for x in left] == ([] if there else [symbol])


def test_the_number_of_a_state_is_no_imaginary_unit(tmp_path):
    entry = "- {symbol: '\\mathrm{i}', name: imaginary unit, dim: 1, unit: 1, home: Y1}\n"
    for n, (body, want) in enumerate([("The state $i = 2$.\n", []),
                                      ("The imaginary unit, and $E_\\mathrm{i} = 2$.\n", []),
                                      ("The imaginary unit in $\\mathrm{e}^{\\mathrm{i}x}$.\n", ["\\mathrm{i}"])]):
        root = make(str(tmp_path / str(n)), {"quantities.yaml": APPENDIX_QUANTITIES + entry, SUMS: page(body)})
        got, left = rows(root)
        assert [x for x in got if x == "\\mathrm{i}"] == want and "\\mathrm{i}" not in [x.entry.symbol for x in left]


NOTE = """conventions: []
symbols:
  - latex: m
    macro: ""
    meaning: MEANING
    concept: ""
    volume: Y2/01-sums
    local: true
"""


def test_a_row_that_the_table_leaves_out_gives_a_warning(tmp_path):
    """U009, at the first formula with the letter, until the text says the name or the notation gives the meaning."""
    back = "content/Y2-adding/99-back/01-quantities.md"
    block = "---\ntitle: Quantities\n---\n\nThe quantities of the volume.\n\n::: quantities\n:::\n"

    def u009(name: str, body: str, **files: str) -> tuple[list[str], list[tuple[str, int]]]:
        root = make(str(tmp_path / name),
                    {"quantities.yaml": APPENDIX_QUANTITIES, SUMS: page(body), back: block, **files})
        return rows(root)[0], [(d.path, d.line) for d in check(Book(root)) if d.code == "U009"]

    tries = "A line.\n\nThe number of tries is $m = 3$, and $m = 4$ later.\n"
    line = page(tries).split("\n").index("The number of tries is $m = 3$, and $m = 4$ later.") + 1
    assert u009("plain", tries) == ([], [(SUMS, line)])
    assert u009("said", tries + "\nThe mass is not here.\n") == (["m"], [])
    assert u009("same", tries, **{"notation/Y.yaml": NOTE.replace("MEANING", "mass")}) == (["m"], [])
    assert u009("other", tries, **{"notation/Y.yaml": NOTE.replace("MEANING", "number of tries")}) == ([], [])
    # a local meaning that is another one wins over the name in the text
    assert u009("both", tries + "\nThe mass is not here.\n",
                **{"notation/Y.yaml": NOTE.replace("MEANING", "number of tries")}) == ([], [])
    # so does the local meaning for a whole volume; what stands behind a semicolon is no meaning
    volume = NOTE.replace("Y2/01-sums", "Y2").replace("MEANING", "number of tries; no mass here")
    assert u009("volume", tries, **{"notation/Y.yaml": volume}) == ([], [])
    # a meaning that Y2 gave its whole shelf ends the warning too, and the name in the text still brings the row
    shelf = NOTE.replace("local: true", "local: false").replace("MEANING", "number of tries")
    assert u009("shelf", tries, **{"notation/Y.yaml": shelf}) == ([], [])
    assert u009("shelf-said", tries + "\nThe mass is not here.\n", **{"notation/Y.yaml": shelf}) == (["m"], [])
    assert u009("else", tries, **{"notation/Y.yaml": shelf.replace("Y2/01-sums", "Y1")}) == ([], [(SUMS, line)])
    # with no table there is nothing to leave out
    assert u009("none", tries, **{back: "---\ntitle: Quantities\n---\n\nNo table.\n"}) == ([], [])


@pytest.mark.parametrize("name, meaning, there", [
    ("rate constant of a first-order reaction", "rate constant of the step", True),
    ("rate constant of a first-order reaction", "force constant", False),
    ("rate constant of a first-order reaction", "constant", False),
    ("rate constant of a first-order reaction", "a rate", True),
    ("Boltzmann constant", "Boltzmann constant", True),
    ("equilibrium constant", "constant of the equilibrium", True),
])
def test_a_constant_is_a_constant_of_something(tmp_path, name, meaning, there):
    """k is a force constant in a chapter of Q1, and the table had the rate constant for it."""
    entry = f"- {{symbol: k, name: {name}, dim: 1, unit: 1, home: Y1}}\n"
    note = NOTE.replace("latex: m", "latex: k").replace("MEANING", meaning)
    root = make(str(tmp_path), {"quantities.yaml": APPENDIX_QUANTITIES + entry, SUMS: page("Here $k = 3$.\n"),
                                "notation/Y.yaml": note})
    assert rows(root) == (["k"] if there else [], [])


def test_a_symbol_of_two_letters_is_no_product(tmp_path):
    """The linking number Lk of B3 has no L and no k in it."""
    note = NOTE.replace("latex: m", "latex: Tm").replace("MEANING", "number of tries").replace("true", "false")
    for n, (body, want) in enumerate([("Here $Tm = 3$ and $Tm_0 = 2$.\n", []), ("Here $T m = 3$.\n", ["T", "m"])]):
        root = make(str(tmp_path / str(n)), {"quantities.yaml": APPENDIX_QUANTITIES, SUMS: page(body),
                                             "notation/Y.yaml": note})
        got, left = rows(root)
        assert got == [] and [x.entry.symbol for x in left] == want


def test_the_table_has_the_same_rows_in_each_language(tmp_path):
    """K of handbook F5 came only into the Vietnamese table: the source of a translated file had its front matter."""
    english = page("The number of tries is $m = 3$.\n").replace("title: Sets", "title: The mass of a set")
    root = make(str(tmp_path), {"quantities.yaml": APPENDIX_QUANTITIES, SUMS: english,
                                "i18n/vi/" + SUMS.removeprefix("content/"):
                                "---\ntitle: Tập hợp\nsource: " + SUMS + "\n---\n\nSố lần thử là $m = 3$.\n"})
    for lang in ("en", "vi"):
        book, left = Book(root, lang), []
        assert quantities.used(book, book.volume("Y2"), quantities.load(root), left) == []
        assert [x.entry.symbol for x in left] == ["m"]


def test_an_upright_letter_of_a_reaction_is_no_quantity(tmp_path):
    """D in a A + b B = c C + d D is a substance and not the bond energy; the slanted D of the next text is."""
    entry = "- {symbol: D, name: bond energy, dim: M L^2 T^-2 N^-1, unit: J/mol, home: Y1}\n"
    reaction = "The rate of $a\\mathrm{A} + b\\mathrm{B} \\to d\\mathrm{D}$ falls.\n"
    energy = "\nThe bond energy is $D = 2$ in this unit.\n"
    for n, (body, want) in enumerate([(reaction, []), (reaction + energy, ["D"])]):
        root = make(str(tmp_path / str(n)), {"quantities.yaml": APPENDIX_QUANTITIES + entry, SETS: page(body)})
        book = Book(root)
        got = quantities.used(book, book.volume("Y1"), quantities.load(root))
        assert [e.symbol for _, es in got for e in es if e.symbol == "D"] == want


def test_a_quantities_block_in_the_back_matter(tmp_path):
    back = "---\ntitle: Quantities\n---\n\nThe quantities of the volume.\n\n::: quantities\n:::\n"
    root = make(str(tmp_path), {"quantities.yaml": APPENDIX_QUANTITIES, SETS: page("A speed $v$ and $x$."),
                                BACK: back})
    book = Book(root)
    md = book.markdown(book.volume("Y1"))[0]
    assert "| Symbol | Name | SI unit | Dimension |" in md and "| $v$ | speed |" in md
    assert "::: quantities" not in md and "{.quantities" not in md
    assert not [d for d in check(Book(root)) if d.code == "S004"]
    # the block is empty, has no title, and belongs in a file of 99-back/
    bad = {BACK: back.replace("::: quantities\n:::", "::: quantities (All)\nSome text.\n:::"),
           SETS: page("A speed $v$.\n\n::: quantities\n:::\n")}
    root = make(str(tmp_path / "bad"), {"quantities.yaml": APPENDIX_QUANTITIES, **bad})
    got = sorted((d.path, d.msg) for d in check(Book(root)) if d.code == "S004")
    assert got == [(SETS, "a quantities block belongs in a file of 99-back/"),
                   (BACK, "a quantities block has no title and no attributes: write ::: quantities"),
                   (BACK, "a quantities block is empty: chb fills it from quantities.yaml")]
    # without quantities.yaml the block gives nothing
    root = make(str(tmp_path / "none"), {SETS: page("A speed $v$."), BACK: back})
    book = Book(root)
    assert "| Symbol |" not in book.markdown(book.volume("Y1"))[0]


def test_a_quantities_block_with_a_function_of_a_variable(tmp_path):
    """The check and the book read x(t) and then x: dims.py keeps the variable t of x in the scope (#69), and the
    table keeps its entries apart from it. Before, the two shared the attribute used, and the table met a frozenset."""
    qs = APPENDIX_QUANTITIES + "- {symbol: t, name: time, dim: T, unit: s, home: Y1}\n"
    back = "---\ntitle: Quantities\n---\n\nThe quantities of the volume.\n\n::: quantities\n:::\n"
    body = "The position is $x(t)$ at the time $t$.\n\n$$\nv = \\frac{x}{t}\n$$ {#eq:v}\n"
    root = make(str(tmp_path), {"quantities.yaml": qs, SETS: page(body), BACK: back})
    # the check runs to the end; the base tree of conftest has its own faults (C002, R002), none of the units
    assert not [d for d in check(Book(root)) if d.code.startswith("U") or d.code == "S004"]
    book = Book(root)
    md = book.markdown(book.volume("Y1"))[0]
    assert "| $x$ | position |" in md and "| $v$ | speed |" in md and "| $t$ | time |" in md


def test_z0_has_the_table_of_its_quantities_in_english_and_vietnamese():
    book = Book(Z0)
    md = book.markdown(book.volume("Z0"))[0]
    assert "| Symbol | Name | SI unit | Dimension |" in md
    assert "| $n$ | an integer | $1$ | $1$ |" in md
    vi = Book(Z0, "vi")
    md = vi.markdown(vi.volume("Z0"))[0]
    assert "| Ký hiệu | Tên | Đơn vị SI | Thứ nguyên |" in md and "### Chương 1: " in md
    assert "| $n$ | một số nguyên | $1$ | $1$ |" in md


@pytest.mark.parametrize("tex, codes", [
    (r"x = r\left( \frac{T}{\tau} \right)^{2/3}", []),
    (r"x = r\left( \frac{T}{\tau} \right)^{2/3} t", ["U003"]),
    (r"x^{2/3} = r(t)^{2/3}", []),
    (r"x = r(t)", []),
])
def test_a_power_after_a_bracket_after_a_symbol(tex, codes):
    """r(T'/T)^{2/3} is r(T'/T) to the power 2/3, or r times (T'/T)^{2/3}: the power of a product takes only the
    bracket."""
    assert faults(tex) == codes


@pytest.mark.parametrize("tex, codes", [
    (r"T = 365.256\ \mathrm{d} \times 1.880\,81", []),
    (r"T = 2\ \mathrm{d}", []),
    (r"v = 2\ \mathrm{d}", ["U003"]),
    (r"x = \int v \, \mathrm{d}t", []),
])
def test_a_d_with_nothing_after_it_is_the_day(tex, codes):
    """365.256\\ \\mathrm{d} is a time in days; \\mathrm{d}t is still a differential."""
    assert faults(tex) == codes


@pytest.mark.parametrize("tex, codes", [
    (r"\mathbf{v} = v_1\mathbf{e}_1 + v_2\mathbf{e}'_2", []),
    (r"\mathbf{x} = x\,\boldsymbol{e}_r", []),
    (r"x = \mathbf{e}_1", ["U003"]),
])
def test_a_bold_e_is_a_unit_vector(tex, codes):
    """\\mathbf{e}_1 and \\mathbf{e}'_2 are unit vectors with no dimension, not the elementary charge."""
    assert faults(tex) == codes


@pytest.mark.parametrize("tex, codes", [
    (r"v_\perp = \omega r", []),
    (r"v_\perp = \omega", ["U003"]),
    (r"v_\parallel = v \cos\theta", []),
])
def test_a_perp_in_a_subscript_is_a_name(tex, codes):
    """v_\\perp is a speed with a subscript, not a sign of geometry: chb reads the formula."""
    assert faults(tex) == codes



def test_a_large_number_has_the_comma_of_english():
    """\\qty writes 14{,}400 in English and 14\\,400 in Vietnamese; the groups after the point keep the thin space."""
    assert dims.qty_tex("16132", "kg") == "16{,}132\\ \\mathrm{kg}"
    assert dims.qty_tex("16132", "kg", ",") == "16\\,132\\ \\mathrm{kg}"
    assert dims.qty_tex("1234567.12345", "") == "1{,}234{,}567.123\\,45"
    assert dims.qty_tex("45288.9", "", ",") == "45\\,288{,}9"
    assert dims.qty_tex("4500", "J") == "4500\\ \\mathrm{J}"
    assert dims.format_number("299792458") == "299\\,792\\,458"          # \const keeps the thin space


def test_a_typed_comma_between_groups_is_no_decimal_comma():
    for s, v in (("14{,}400", 14400), ("1{,}234{,}567.5", 1234567.5), ("-6{,}120", -6120), ("3{,}5", 3.5),
                 ("0{,}250", 0.25), ("12{,}3456", 12.3456), ("14{,}400e3", 14400e3)):
        assert dims.parse_number(s).value == pytest.approx(v), s
    assert [t.text for t in dims.tokens("14{,}400 + 5{,}694.5")] == ["14400", "+", "5694.5"]
    assert [t.text for t in dims.tokens("(1, 200)")] == ["(", "1", ",", "200", ")"]
    assert "3{,}5" not in [t.text for t in dims.tokens("3{,}5")]
