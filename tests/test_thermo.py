r"""Tests of the thermodynamic tables (thermo.py) and of the values that the examples take from them (examples.py):
ΔH°, ΔS°, ΔG° and K of a reaction, at the temperature of the table and at another one, and wrong printed values.

The tables are those of testdata/handbook/thermo/: a part of the CODATA key values, and a part of USGS Bulletin 2131.

    uv run pytest tests/test_thermo.py
"""

from __future__ import annotations

import os
import re

import pytest
from conftest import make
from test_quantities import CONSTANTS, QUANTITIES, SETS, page, qs

from chb import examples, quantities, thermo
from chb.book import Book
from chb.check import check
from chb.diag import Diags

ROOT = os.path.join(os.path.dirname(__file__), "..", "testdata", "handbook")
TABLES = thermo.load(ROOT)
AMMONIA = r"N2(g) + 3H2(g) <=> 2NH3(g)"
LIME = r"CaCO3(cr, \text{calcite}) -> CaO(cr) + CO2(g)"
H, S, G = (rf"\Delta_\mathrm{{r}} {x}^\circ" for x in "HSG")


def found(md: str, table: str | None = "codata") -> list[tuple[int, str, str]]:
    out = []
    for kind, fs in examples.blocks(quantities.formulas(md, 1)):
        scope = examples.Values(qs(), "Y1/02-other", {"Y1"})
        scope.thermo = examples.thermo_block(TABLES[table] if table else None, fs, md.split("\n"), 1, lambda s: s)
        out += examples.check_block(fs, kind == "estimate", scope, lambda s: s)
    return out


def example(text: str, eq: str = AMMONIA, attrs: str = "", kind: str = "example") -> str:
    head = rf"For \ce{{{eq}}} " if eq else ""
    return f"::: {kind} ex:one (A reaction){attrs}\n{head}{text}\n:::\n"


def codes(text: str, eq: str = AMMONIA, attrs: str = "", table: str | None = "codata",
          kind: str = "example") -> list[str]:
    return [c for _, c, _ in found(example(text, eq, attrs, kind), table)]


def message(text: str, eq: str = AMMONIA, attrs: str = "", table: str | None = "codata") -> str:
    ((_, _, m),) = found(example(text, eq, attrs), table)
    return m


# ------------------------------------------------------------------ the values at the temperature of the table

@pytest.mark.parametrize("symbol, good, bad", [
    (H, r"\qty{-91.88}{kJ/mol}", r"\qty{-92.22}{kJ/mol}"),              # 2 (-45.94)
    (H, r"\qty{-91880}{J/mol}", r"\qty{91.88}{kJ/mol}"),
    (S, r"\qty{-198.11}{J/(mol K)}", r"\qty{-198.76}{J/(mol K)}"),      # 2 (192.77) - 191.609 - 3 (130.680)
    (G, r"\qty{-32.81}{kJ/mol}", r"\qty{-32.90}{kJ/mol}"),              # -91.88 + 298.15 (0.198109)
    ("K", r"5.61 \times 10^5", r"6.1 \times 10^5"),
    (r"K^\circ", r"5.61 \times 10^{5}", r"5.62 \times 10^{5}"),
    (r"\ln K", "13.24", "13.3"),
    (r"\log_{10} K", "5.749", "5.76"),
])
def test_a_value_of_a_reaction(symbol, good, bad):
    text = f"at the temperature of the table, ${G} < 0$ and $%s = %s$."
    assert codes(text % (symbol, good)) == []
    assert codes(text % (symbol, bad)) == ["N006"]


def test_the_message_has_the_symbol_of_the_text_and_the_value_of_the_table():
    m = message(rf"${H} = \qty{{-92.2}}{{kJ/mol}}$.")
    assert "-91.88" in m and r"\qty{-92.2}{kJ/mol}" in m and "±0.05" in m
    m = message(rf"${H} = 2 {H} = \qty{{-91.88}}{{kJ/mol}}$.")
    assert m.startswith(rf"the formula 2 {H} gives -1.8376e+05")


@pytest.mark.parametrize("symbol", [
    r"\Delta H^\circ", r"\Delta_r H^\circ", r"\Delta_{\mathrm{r}}H^{\circ}", r"\Delta_\mathrm{r}\,H^\ominus",
    r"\Delta_\mathrm{r} H_\mathrm{m}^\circ", r"\Delta_\mathrm{r} H^\circ_{298}", r"\Delta_\mathrm{r} H^\circ(T)",
    r"\Delta_\mathrm{r} H^\circ(\qty{298.15}{K})", r"\Delta_\mathrm{r} H^\circ\left(\qty{25}{°C}\right)"])
def test_the_forms_of_a_symbol(symbol):
    text = rf"at $T = \qty{{298}}{{K}}$, ${symbol} = \qty{{%s}}{{kJ/mol}}$."
    assert codes(text % "-91.88") == []
    assert codes(text % "-92.88") == ["N006"]


def test_the_steps_of_an_example():
    text = "\n".join([
        "the table gives", "$$",
        rf"{H} = 2\,\Delta_\mathrm{{f}} H^\circ(\ce{{NH3(g)}}) - \Delta_\mathrm{{f}} H^\circ(\ce{{N2(g)}}) - "
        r"3\,\Delta_\mathrm{f} H^\circ(\ce{H2(g)}) = 2(\qty{-45.94}{kJ/mol}) = \qty{-91.88}{kJ/mol},", "$$",
        r"with $\Delta_\mathrm{f} H^\circ(\ce{NH3(g)}) = \qty{%s}{kJ/mol}$, and", "$$",
        rf"{S} = 2 S^\circ(\ce{{NH3(g)}}) - S^\circ(\ce{{N2(g)}}) - 3 S^\circ(\ce{{H2(g)}}) = "
        r"\qty{-198.11}{J/(mol K)}.", "$$", r"With $T = \qty{298.15}{K}$,", "$$",
        rf"{G} = {H} %s T {S} = \qty{{-32.81}}{{kJ/mol}},", "$$",
        rf"so $K = \exp\left(-\frac{{{G}}}{{R T}}\right) = 5.61 \times 10^5$."])
    assert codes(text % ("-45.94", "-")) == []
    assert codes(text % ("-46.11", "-")) == ["N006"]           # a value of another table
    assert codes(text % ("-45.94", "+")) == ["N006"]           # a sign in the formula


def test_the_uncertainty():
    # the root of the sum of the squares: 2 (0.35) = 0.70 for H; 0.10 for S; 0.70 for G
    good = (rf"${H} = \qty{{-91.9(7)}}{{kJ/mol}}$, ${S} = \qty{{-198.1(1)}}{{J/(mol K)}}$, "
            rf"${G} = \qty{{-32.8(7)}}{{kJ/mol}}$")
    assert codes(good) == []
    assert codes(good.replace("91.9(7)", "91.9(3)")) == ["N006"]
    assert codes(good.replace("91.9(7)", "91.5(7)")) == ["N006"]     # the uncertainty gives no room to the digits
    assert codes(rf"${H} < 0$ and $K = 5.6(16) \times 10^5$.") == []
    lime = r"$\Delta_\mathrm{r} C_p^\circ = \qty{-4.28%s}{J/(mol K)}$."
    assert codes(lime % "", LIME, table="usgs") == []
    assert codes(lime % "(5)", LIME, table="usgs") == ["N007"]       # the source gives none for Cp


def test_an_estimate_is_within_a_factor_of_3():
    assert codes(rf"${H} \approx \qty{{-1e2}}{{kJ/mol}}$.", kind="estimate") == []
    assert codes(rf"${H} \approx \qty{{-1e3}}{{kJ/mol}}$.", kind="estimate") == ["N006"]
    assert codes(rf"${H} \sim \qty{{-1e2}}{{kJ/mol}}$.") == []


def test_ions_and_hydrates_of_the_table():
    # AgCl: 105.79 - 167.080 + 127.01 = 65.72; log K = -55643/(R T ln 10) = -9.748
    eq = "AgCl(s) <=> Ag+(aq) + Cl-(aq)"
    text = rf"${H} = \qty{{65.72}}{{kJ/mol}}$ and $\log K = %s$."
    assert codes(text % "-9.75", eq) == []
    assert codes(text % "-9.81", eq) == ["N006"]


# ------------------------------------------------------------------ another temperature

HOT = rf"at $T = \qty{{1200}}{{K}}$ one has ${H} = \qty{{%s}}{{kJ/mol}}$, ${G} = \qty{{%s}}{{kJ/mol}}$ and $K = %s$."


def test_constant_enthalpy_and_entropy():
    # 178.8 - 1200 (0.1602) = -13.44; K = 3.846
    a = ' {assume="constant-H-S"}'
    assert codes(HOT % ("178.8", "-13.4", "3.8"), LIME, a, "usgs") == []
    assert codes(HOT % ("178.8", "-13.4", "3.9"), LIME, a, "usgs") == ["N006"]
    for form in (" {assume=constant-H-S}", " assume=constant-H-S"):
        assert codes(HOT % ("178.8", "-13.4", "3.8"), LIME, form, "usgs") == []


def test_constant_heat_capacities():
    # dCp = 42.07 + 37.12 - 83.47 = -4.28: H = 174.94, S = 154.24, G = -10.15, K = 2.765
    a = ' {assume="constant-Cp"}'
    assert codes(HOT % ("174.9", "-10.1", "2.77"), LIME, a, "usgs") == []
    assert codes(HOT % ("178.8", "-13.4", "3.8"), LIME, a, "usgs") == ["N006"] * 3


def test_a_temperature_far_from_the_table_needs_an_assumption():
    got = codes(HOT % ("178.8", "-13.4", "3.8"), LIME, "", "usgs")
    assert set(got) == {"N007"}
    m = message(rf"$K(\qty{{1200}}{{K}}) = 3.8$, with ${H} > 0$.", LIME, "", "usgs")
    assert "1200 K" in m and "298.15 K" in m
    # the value of a temperature that stands in the argument, and one that comes after its formula
    a = ' {assume="constant-H-S"}'
    assert codes(r"with $T_1 = \qty{1200}{K}$, $K(T_1) = 3.8$.", LIME, a, "usgs") == []
    assert codes(r"$K(T_2) = 3.8$.", LIME, a, "usgs") == ["N007"]
    assert codes(rf"${G} = {H} - T {S} = \qty{{-13.4}}{{kJ/mol}}$ at $T = \qty{{1200}}{{K}}$.", LIME, a, "usgs") == []


def test_the_temperature_of_the_balance_point():
    # 178800 / 160.2 = 1116.1
    text = rf"$T = {H} / {S} = \qty{{%s}}{{K}}$."
    a = ' {assume="constant-H-S"}'
    assert codes(text % "1116", LIME, a, "usgs") == []
    assert codes(text % "1118", LIME, a, "usgs") == ["N002"]
    assert codes(text % "1116", LIME, "", "usgs") == ["N007"]


# ------------------------------------------------------------------ what chb cannot compute

@pytest.mark.parametrize("eq, part", [
    ("N2(g) + 3H2(g) -> NH3(g)", "does not balance in N, H"),
    ("Ag(cr) -> Ag+(aq)", "does not balance in the charge"),
    ("N2 + 3H2 -> 2NH3", "N2 has no state"),
    ("N2(g) + 3H2(g) -> 2NH3(l)", "NH3(l) is not in thermo/codata.yaml, which has NH3(g)"),
    ("2NO(g) -> N2(g) + O2(g)", "NO(g) is not in thermo/codata.yaml"),
    ("n N2(g) + 3H2(g) -> 2NH3(g)", "cannot read the amount of n N2(g)"),
    ("N2(g) -> N2(g) -> N2(g)", "more than one arrow"),
    ("", "no equation"),
])
def test_an_equation_that_does_not_serve(eq, part):
    m = message(rf"${H} = \qty{{-91.88}}{{kJ/mol}}$.", eq)
    assert part in m and m.startswith(f"chb cannot compute {H}")


def test_a_form_is_named_when_there_are_two():
    text = rf"${H} = \qty{{-393.5}}{{kJ/mol}}$."
    assert codes(text, r"C(s, \text{graphite}) + O2(g) -> CO2(g)", table="usgs") == []
    assert codes(text, r"C(s, \text{diamond}) + O2(g) -> CO2(g)", table="usgs") == ["N006"]
    m = message(text, "C(s) + O2(g) -> CO2(g)", table="usgs")
    assert "graphite" in m and "diamond" in m
    assert codes(rf"${H} = \qty{{-393.51}}{{kJ/mol}}$.", "C(s) + O2(g) -> CO2(g)") == []       # one form in the table


def test_k_out_of_range():
    eq = "2H2(g) + O2(g) -> 2H2O(l)"
    cold = r' {assume="constant-H-S"}'
    assert codes(r"$K(\qty{50}{K}) = 1 \times 10^{300}$.", eq, cold) == ["N007"]
    # ln K = -(-571660 + 50 (326.612)) / (50 R) = 1335.8
    assert codes(r"$\ln K(\qty{50}{K}) = 1335.8$.", eq, cold) == []


def test_which_equation():
    two = (r"First \ce{C(s) + O2(g) -> CO2(g)} with $%s = \qty{-393.51}{kJ/mol}$, and then \ce{CO(g) + 1/2 O2(g) -> "
           r"CO2(g)} with $%s = \qty{-282.98}{kJ/mol}$.")
    assert codes(two % (H, H), "") == []                       # the last equation before the value
    h1, h2 = (rf"\Delta_\mathrm{{r}} H_{n}^\circ" for n in (1, 2))
    assert codes(two % (h1, h2), "") == []
    assert codes(two % (h2, h1), "") == ["N006", "N006"]
    assert codes(two % (h1, h2.replace("2", "3")), "") == ["N007"]
    # the equation in the display of the value, and an equation after it
    md = ("::: example ex:one (A reaction)\n$$\n\\ce{C(s) + O2(g) -> CO2(g)} \\qquad " + H +
          " = \\qty{-393.51}{kJ/mol}\n$$\n:::\n")
    assert found(md) == []
    assert codes(rf"${H} = \qty{{-393.51}}{{kJ/mol}}$ is the value of \ce{{C(s) + O2(g) -> CO2(g)}}.", "") == []


def test_symbols_that_do_not_come_from_the_table():
    # with no circle, or with a name, the value is the one of the text
    assert codes(r"an experiment gives $\Delta_\mathrm{r} H = \qty{-90}{kJ/mol}$, and $\Delta_\mathrm{r} "
                 r"H^\circ_\mathrm{exp} = \qty{-91}{kJ/mol}$.") == []
    assert codes(r"$K_\mathrm{p} = 3$, $K_1 = 4$ and $K = 5$.") == []         # no standard value in the block
    text = r"$\Delta_\mathrm{r} H = \qty{-90}{kJ/mol}$, so $x = 2 \Delta_\mathrm{r} H = \qty{%s}{kJ/mol}$."
    assert codes(text % "-180") == []
    assert codes(text % "-170") == ["N002"]


def test_a_handbook_with_no_table():
    text = rf"${H} = \qty{{-90}}{{kJ/mol}}$, so $x = 2 {H} = \qty{{%s}}{{kJ/mol}}$."
    assert codes(text % "-180", table=None) == []
    assert codes(text % "-170", table=None) == ["N002"]


# ------------------------------------------------------------------ the units check

@pytest.mark.parametrize("tex, faults", [
    (rf"{G} = {H} - T {S}", []),
    (rf"{G} = {H} - {S}", ["U003"]),
    (rf"K^\circ = \exp\left(-\frac{{{G}}}{{R T}}\right)", []),
    (rf"K^\circ = \exp\left(-\frac{{{S}}}{{R T}}\right)", ["U004"]),
    (r"\Delta_\mathrm{f} H^\circ(\ce{NH3(g)}) = \qty{-45.94}{kJ/mol}", []),
    (r"S^\circ(\ce{NH3(g)}) = \qty{192.77}{kJ/mol}", ["U003"]),
])
def test_the_units_of_the_symbols(tmp_path, tex, faults):
    more = ("- {symbol: T, name: temperature, dim: Θ, unit: K, home: Y1/01-small-numbers}\n"
            "- {symbol: R, name: gas constant, dim: M L^2 T^-2 Θ^-1 N^-1, unit: J/(mol K), home: Y1}\n"
            "- {symbol: K, name: equilibrium constant, dim: 1, unit: 1, home: Y1}\n")
    root = make(tmp_path, {"quantities.yaml": QUANTITIES + more, "constants.yaml": CONSTANTS,
                           SETS: page(f"$$\n{tex}\n$$ {{#eq:one}}\n")})
    assert [d.code for d in check(Book(root)) if d.code[0] == "U"] == faults


# ------------------------------------------------------------------ the files and the volumes

def test_the_tables_of_the_test_handbook():
    diags = Diags()
    got = thermo.load(ROOT, diags)
    assert not diags and set(got) == {"codata", "usgs"}
    assert got["codata"].temperature == 298.15 and "1989" in got["codata"].source


GOOD = """name: a table
source: a source
version: "1"
looked: 2026-12-22
temperature: 298.15
pressure: 1 bar
species:
  H2(g): {dfH: 0, dfG: 0, S: 130.680 ± 0.003}
  O2(g): {dfH: 0, dfG: 0, S: 205.152 ± 0.005}
  H2O(l): {dfH: -285.830 ± 0.040, dfG: -237.140 ± 0.041, S: 69.95 ± 0.03}
"""


@pytest.mark.parametrize("old, new, part", [
    ("version: \"1\"\n", "", "no version"),
    ("looked: 2026-12-22", "looked: last week", "not a date"),
    ("1 bar", "1 atm", "not the standard pressure"),
    ("temperature: 298.15", "temperature: 25 C", "not a temperature in kelvins"),
    ("name: a table", "name: a table\ncolour: red", "unknown field colour"),
    ("H2(g):", "H2:", "not one species with its state"),
    ("H2(g):", "H2(q):", "H2(q)"),
    ("O2(g):", "H2(g):", "twice"),
    ("O2(g):", "2H2(g):", "no coefficient"),
    ("0.040,", "0.040 kJ,", "is not a value"),
    ("dfG: 0, S: 205", "gibbs: 0, S: 205", "unknown field gibbs"),
    ("-237.140", "-273.140", "give -237.1"),
    ("69.95", "96.95", "give -245.2"),
])
def test_the_faults_of_a_table(tmp_path, old, new, part):
    (tmp_path / "thermo").mkdir()
    file = tmp_path / "thermo" / "one.yaml"
    for text, want in ((GOOD, False), (GOOD.replace(old, new, 1), True)):
        file.write_text(text, encoding="utf-8")
        diags = Diags()
        thermo.load(str(tmp_path), diags)
        assert bool(diags) == want and {d.code for d in diags} <= {"N008"}
    assert part in " ".join(d.msg for d in diags)


def test_in_a_volume(tmp_path):
    def table(name):
        return open(os.path.join(ROOT, "thermo", f"{name}.yaml"), encoding="utf-8").read()

    body = page(example(rf"${H} = \qty{{%s}}{{kJ/mol}}$.", attrs="%s"))
    yaml = "content/Y1-counting/volume.yaml"
    files = {"quantities.yaml": QUANTITIES, "constants.yaml": CONSTANTS, "thermo/codata.yaml": table("codata"),
             SETS: body % ("", "-92.88")}
    root = make(tmp_path, files)

    def got():
        return [(d.path, d.code, d.level) for d in check(Book(root)) if d.code in ("N006", "N007", "N008")]

    assert got() == [(SETS, "N006", "fault")]
    (tmp_path / SETS).write_text(body % ("", "-91.88"), encoding="utf-8")
    assert got() == []
    (tmp_path / SETS).write_text(body % (" {assume=nothing}", "-91.88"), encoding="utf-8")
    assert got() == [(SETS, "N007", "fault")]
    # two tables: the volume names one
    (tmp_path / SETS).write_text(body % ("", "-91.88"), encoding="utf-8")
    (tmp_path / "thermo/usgs.yaml").write_text(table("usgs"), encoding="utf-8")
    assert got() == [(SETS, "N007", "fault")]
    old = (tmp_path / yaml).read_text(encoding="utf-8")
    (tmp_path / yaml).write_text(old + "\nthermo: codata\n", encoding="utf-8")
    assert got() == []
    (tmp_path / yaml).write_text(old + "\nthermo: nist\n", encoding="utf-8")
    assert got() == [(SETS, "N007", "fault"), (yaml, "N008", "fault")]


@pytest.mark.parametrize("name, words", [("constant-H-S", "enthalpy and entropy"), ("constant-Cp", "heat capacities")])
def test_the_book_prints_the_assumption(tmp_path, name, words):
    root = make(tmp_path, {SETS: page(example("the text.", attrs=f' {{assume="{name}"}}'))})
    book = Book(root)
    book.collect()
    md = book.markdown(next(v for v in book.volumes if v.code == "Y1"))[0]
    assert re.search(rf"\[Assumption: [^\]]*{words}[^\]]*\]\{{\.boxmeta", md)
