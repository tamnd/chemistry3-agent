r"""The parser of formulas and equations (chb/chem/formula.py) and the check of \ce{} (Q001).

formulas.txt has real formulas with their atoms and their charge, typed by hand, and equations.txt real equations. The
tests of the outputs set all of them with KaTeX (when CHB_NODE_DIR has it), Tectonic and the MathML writer of pandoc.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from decimal import Decimal
from fractions import Fraction

import pytest

from chb import constants
from chb.book import Book
from chb.check import run_checks
from chb.chem import formula as f
from chb.epub import mathml_safe

HERE = os.path.dirname(__file__)
PAIRS = "content/Y1-counting/01-small-numbers/02-pairs.md"


def page(title: str, body: str) -> str:
    return f"---\ntitle: {title}\n---\n\n{body}\n"


def lines(name: str) -> list[str]:
    with open(os.path.join(HERE, name), encoding="utf-8") as h:
        return [ln.strip() for ln in h if ln.strip() and not ln.startswith("#")]


FORMULAS = [tuple(x.strip() for x in ln.split(" | ")) for ln in lines("formulas.txt")]
EQUATIONS = lines("equations.txt")


def all_tex(lang: str = "en") -> list[str]:
    """The LaTeX that chb writes for each formula and each equation of the two files."""
    sources = [src for _, src, _, _ in FORMULAS] + [s.replace("&", "") for s in EQUATIONS]
    return [constants.expand(f.expand(f"$\\ce{{{s}}}$", lang), None, "elementary", lang)[1:-1] for s in sources]


# ------------------------------------------------------------------ formulas

def test_the_files_have_300_real_cases():
    assert len(FORMULAS) + len(EQUATIONS) >= 300 and len(EQUATIONS) >= 100


@pytest.mark.parametrize("name, src, hill, charge", FORMULAS, ids=[src for _, src, _, _ in FORMULAS])
def test_a_formula(name, src, hill, charge):
    assert (f.hill(src), f.charge(src)) == (hill, int(charge))


def test_the_public_functions():
    assert f.composition("C6H8O6") == {"C": 6, "H": 8, "O": 6}
    assert f.composition("Fe_{0.95}O")["Fe"] == Fraction(19, 20)
    assert f.charge("SO4^2-") == -2 and f.hill("CH3COOH") == "C2H4O2"
    assert f.formula("H2O(l)").state == "l"
    for bad in ("2H2O", "H2 + O2", "A -> B", r"\qty{3}{kJ}"):
        with pytest.raises(f.FormulaError, match="is not one formula"):
            f.formula(bad)
    with pytest.raises(f.FormulaError, match="index with a letter"):
        f.composition("C_nH_{2n+2}")
    with pytest.raises(f.FormulaError, match="composition of ATP is not known"):
        f.composition(r"\text{ATP}")
    with pytest.raises(f.FormulaError, match="not a whole number"):
        f.charge("(Fe^3+)_{0.5}")


def test_the_table_of_the_elements():
    assert len(f.ELEMENTS) == 118 and f.NUMBER["C"] == 6 and f.NUMBER["Og"] == 118 and f.NAMES["W"] == "tungsten"
    w = f.atomic_weight("Cl")
    assert (w.low, w.abridged, w.high) == (Decimal("35.446"), Decimal("35.45"), Decimal("35.457"))
    weights = [f.atomic_weight(s) for s in f.ELEMENTS if s in f._WEIGHTS]
    assert len(weights) == 84 and all(w.low - w.uncertainty <= w.abridged <= w.high + w.uncertainty for w in weights)
    with pytest.raises(f.FormulaError, match="technetium has no standard atomic weight"):
        f.atomic_weight("Tc")
    with pytest.raises(f.FormulaError, match="Xx is not the symbol of an element"):
        f.atomic_weight("Xx")


def test_molar_masses():
    """Sums of the abridged atomic weights, done by hand: 2 x 1.0080 + 15.999 and so on."""
    assert f.molar_mass("H2O") == Decimal("18.0150")
    assert f.molar_mass("CuSO4.5H2O") == Decimal("63.546") + Decimal("32.06") + 9 * Decimal("15.999") + \
        10 * Decimal("1.0080")
    assert f.molar_mass("Na+") == f.molar_mass("Na")
    low, high = f.mass_range("H2O")
    assert low < f.molar_mass("H2O") < high
    for bad, why in (("D2O", "nuclide H-2"), ("RCOOH", "general symbol R"), ("^{14}CO2", "nuclide C-14")):
        with pytest.raises(f.FormulaError, match=why):
            f.molar_mass(bad)


def test_the_parts_of_a_formula():
    x = f.formula(r"^{99m}Tc")
    assert (x.nodes[0][0].mass, x.nodes[0][0].meta) == (99, "m")
    x = f.parse("2 Fe^{III}2O3(s)").species[0]
    assert (str(x.coefficient), x.factor, x.state, x.nodes[0][0].oxidation) == ("2", "2", "s", 3)
    x = f.parse(r"\overset{-1}{O}2^2-").species[0]
    assert x.nodes[0][0].oxidation == -1 and x.charge == f.Amount.of(-2)
    assert f.parse("H2^{18}O").species[0].atoms(nuclides=True).keys() == {"H", "^18O"}
    assert f.parse("e-").species[0].particle and not f.parse("H+").species[0].particle
    assert not f.formula(r"\text{ATP}^4-").known and f.formula(r"\text{ATP}^4-").charge == f.Amount.of(-4)
    assert str(f.parse("C_nH_{2n+2}").species[0].atoms()["H"]) == "2n+2"
    # argon alone, and an aryl group beside other atoms
    assert f.formula("Ar").nodes[0][0].kind == "element" and f.formula("ArOH").nodes[0][0].kind == "generic"


def test_the_letters_of_a_scheme_are_no_elements():
    for s in ("A + B <=> C + D", "E + S <=>[k_1][k_{-1}] ES ->[k_2] E + P", "A + A <=> A^* + A", "2A -> A2"):
        assert not any(x.known for x in f.parse(s).species), s
    assert all(x.known for x in f.parse("O + O2 + M -> O3 + M").species)
    assert all(x.known for x in f.parse("C + O2 -> CO2").species)


# ------------------------------------------------------------------ equations

@pytest.mark.parametrize("src", EQUATIONS)
def test_an_equation(src):
    """The sides of each equation have the same atoms and the same charge, so that each formula was read right."""
    got = f.parse(src)
    assert got.arrows and len(got.sides) == len(got.arrows) + 1
    sums = []
    for side in got.sides:
        total = {}
        for x in side:
            for s, n in ({} if x.energy else {**x.atoms(nuclides=True), "charge": x.charge}).items():
                total[s] = total.get(s, f.ZERO) + n * x.coefficient
        sums.append({s: n for s, n in total.items() if n})
    assert all(x == sums[0] for x in sums)


def test_nuclear_equations():
    got = f.parse(r"^{238}_{92}U -> ^{234}_{90}Th + ^4_2\alpha + 2\gamma")
    assert got.species[2].particle.mass == 4 and str(got.species[3].coefficient) == "2"
    got = f.parse(r"^{14}_{6}C -> ^{14}_{7}N + e^- + \bar{\nu}_e")
    assert got.tex().endswith(r"\mathrm{e}^{-} + \bar{\nu}_{\mathrm{e}}")
    f.parse(r"^{235}_{92}U + ^1_0n -> ^{141}_{56}Ba + ^{92}_{36}Kr + 3^1_0n")
    f.parse(r"^{18}_{9}F -> ^{18}_{8}O + ^0_{1}e + \nu_e")


def test_arrows_and_conditions():
    got = f.parse(r"A ->[H2SO4, \Delta][\text{2 h}] B <=> C")
    assert [a.kind for a in got.arrows] == ["->", "<=>"]
    acid, heat = got.arrows[0].above
    assert acid[0].source == "H2SO4" and heat == (r"\Delta",) and got.arrows[0].below == ((r"\text{2 h}",),)
    assert f.parse("A ->[2 H2O] B").arrows[0].above[0][0].factor == "2"


TEX = {
    "H2O": r"\mathrm{H}_{2}\mathrm{O}",
    "SO4^2-": r"\mathrm{SO}_{4}{}^{2-}",
    "Fe^3+": r"\mathrm{Fe}^{3+}",
    "2H2 + O2 -> 2H2O": r"2\,\mathrm{H}_{2} + \mathrm{O}_{2} \longrightarrow 2\,\mathrm{H}_{2}\mathrm{O}",
    "CuSO4.5H2O": r"\mathrm{CuSO}_{4}{\cdot}5\,\mathrm{H}_{2}\mathrm{O}",
    "^14_6C": r"{}^{14}_{\phantom{1}6}\mathrm{C}",
    "Fe^{III}2O3": r"\mathrm{Fe}^{\mathrm{III}}_{2}\mathrm{O}_{3}",
    r"\overset{+7}{Mn}O4-": r"\overset{+7}{\mathrm{Mn}}\mathrm{O}_{4}{}^{-}",
    "1/2 O2": r"\tfrac{1}{2}\,\mathrm{O}_{2}",
    "NaCl(aq)": r"\mathrm{NaCl}(\mathrm{aq})",
    "HC#CH": r"\mathrm{HC}{\equiv}\mathrm{CH}",
    "O2^{.-}": r"\mathrm{O}_{2}{}^{\bullet -}",
    "CO2 ^": r"\mathrm{CO}_{2}{\uparrow}",
    "AgCl v": r"\mathrm{AgCl}{\downarrow}",
    "iPrOH": r"{}^{i}\mathrm{PrOH}",
    "P_i": r"\mathrm{P}_{\mathrm{i}}",
    "? H2": r"\square\,\mathrm{H}_{2}",
    "A <-> B": r"\mathrm{A} \longleftrightarrow \mathrm{B}",
    "A <--> B": r"\mathrm{A} \rightleftarrows \mathrm{B}",
    "A <- B": r"\mathrm{A} \longleftarrow \mathrm{B}",
    "A &-> B": r"\mathrm{A} &\longrightarrow \mathrm{B}",
    "A -> & B": r"\mathrm{A} \longrightarrow & \mathrm{B}",
    "A <=>[H+][OH-] B": r"\mathrm{A} \xrightleftharpoons[\mathrm{OH}^{-}]{\mathrm{H}^{+}} \mathrm{B}",
    "A ->[-H2O] B": r"\mathrm{A} \xrightarrow{{-}\mathrm{H}_{2}\mathrm{O}} \mathrm{B}",
}


@pytest.mark.parametrize("src", TEX)
def test_the_latex(src):
    assert f.parse(src).tex() == TEX[src]


# ------------------------------------------------------------------ faults

@pytest.mark.parametrize("src, why", [
    ("", "the formula is empty"),
    ("Fe3+", r"write Fe\^3\+ for the ion with the charge 3\+, or Fe3\^\+ for 3 atoms"),
    ("Fe^+3", r"write the charge as \^3\+"),
    ("SO4^{-2}", r"write the charge as \^2-"),
    ("Na^{1+}", r"write the charge as \^\+"),
    ("H2+O2", r"put a space on both sides of the \+"),
    ("H2 O2", r"put a \+ or an arrow between H2 and O2"),
    ("H2 +", "a formula is missing at the end"),
    ("-> H2O", "a formula is missing before the arrow"),
    ("Xy2", "Xy is not the symbol of an element"),
    ("Hx", "write H_x when x is an index"),
    ("water", r"write _w for an index and \\text"),
    ("Ca(OH2", "the bracket"),
    ("CaOH)2", "closes nothing"),
    ("NaCl(foo)", r"\(foo\) is no state"),
    ("H₂O", "not with small characters of Unicode"),
    ("A → B", "write an arrow as ->"),
    ("A <=>> B", "write <=> for <=>>"),
    ("A <->[H+] B", "takes no conditions"),
    ("A ->[heat] B", r"write words in \\text"),
    ("A ->[H+,] B", "is empty"),
    ("^{14}_{7}C", "the atomic number of C is 6, not 7"),
    ("^{4}C", "the mass number of C is at least 6"),
    ("^{14}(CO2)", "nor a mass number before a symbol"),
    ("$H2O$", r"has no \$"),
    ("H_{0}", "is zero"),
    ("H_{2n+}", "is not a number"),
    ("(NH4^+)^+-", "two charges|stands after no symbol|nothing follows"),
    (r"\foo", r"\\foo is not a part of a formula"),
    (r"CH3\bond{x}CH3", "is no bond"),
    ("CuSO4.", "a formula is missing beside the dot"),
    ("A & B -> C", "write the & before or after the arrow"),
])
def test_a_fault_says_what_to_write(src, why):
    with pytest.raises(f.FormulaError, match=why):
        f.parse(src)


JUNK = """^ _ ( ) [ ] { } \\ + - = . 2 ^2 _{ -> ->[ & ? H^ H_ H^{ ^{2 v (s) () \\text{ 1/0H H. .H H- H--H ^{} H^{}
          \\ce{H} e 1/2 n (n+1) (n+1)/2 ^{-} \\cdot \\nu \\overset{2}{Mg} \\bond{-} , ' H' ^. ^* *""".split()


@pytest.mark.parametrize("junk", JUNK)
def test_junk_is_a_formula_error_or_a_value(junk):
    """No text makes another error than FormulaError, which the check gives as Q001."""
    for s in (junk, "H2O " + junk, junk + " H2O", "Na" + junk, junk + "Na", f"A ->[{junk}] B"):
        try:
            f.parse(s).tex()
        except f.FormulaError as e:
            assert str(e)


# ------------------------------------------------------------------ Markdown

def test_expand():
    assert f.expand(r"The ion \ce{SO4^2-} and $c(\ce{H+})$.") == \
        r"The ion $\mathrm{SO}_{4}{}^{2-}$ and $c(\mathrm{H}^{+})$."
    code = "`\\ce{H2O}` and\n\n```text\n\\ce{H2O}\n```\n"
    assert f.expand(code) == code
    assert f.expand("\\ce{Fe3+} and \\ce") == "\\ce{Fe3+} and \\ce"           # Q001 gives the fault
    assert f.expand("$\\ce{Fe_{0.95}O}$", "vi") == "$\\mathrm{Fe}_{0{,}95}\\mathrm{O}$"
    md = "\\ce{A ->[\\qty{450}{K}] B}"
    assert "\\qty" not in constants.expand(f.expand(md), None, "elementary", "en")


def codes(root) -> list[tuple[str, int]]:
    return [(d.code, d.line) for d in run_checks(Book(root)) if d.level == "fault" and d.code[0] in "QSU"]


def test_the_check_of_the_text(handbook):
    body = ("Water is \\ce{H2O}, and $\\ce{2H2 + O2 ->[\\text{lửa}] 2H2O}$.\n\n"
            "The ion \\ce{Fe3+} is wrong.\n\nSo is $\\ce$, but `\\ce{x}` is code.")
    assert codes(handbook({PAIRS: page("Pairs", body)})) == [("Q001", 7), ("Q001", 9)]


def test_the_units_check_reads_an_equation_with_formulas(handbook):
    """A formula as the index or the argument of a quantity, a labelled equation, and an aligned display."""
    body = ("$$\n\\ce{2H2 + O2 -> 2H2O}\n$$ {#eq:water}\n\n"
            "$$\n[\\ce{H+}] = \\qty{0.10}{mol/L}\n$$\n\n"
            "$$\n\\begin{aligned} \\ce{H2CO3 &<=> H+ + HCO3-} \\\\ \\ce{HCO3- &<=> H+ + CO3^2-} \\end{aligned}\n$$\n\n"
            "By @eq:water, $c(\\ce{H+}) = \\qty{0.10}{mol/L}$.")
    assert codes(handbook({PAIRS: page("Pairs", body)})) == []


# ------------------------------------------------------------------ the outputs

@pytest.mark.skipif(not shutil.which("pandoc"), reason="pandoc is not installed")
def test_the_epub_has_each_formula_as_mathml():
    """Pandoc keeps the TeX of a formula that it cannot write as MathML, and says so."""
    md = mathml_safe("\n\n".join(f"${t}$" for t in all_tex()))
    run = subprocess.run(["pandoc", "-f", "markdown", "-t", "html", "--mathml"], input=md, capture_output=True,
                         text=True, check=True, timeout=300)
    assert "Could not convert" not in run.stderr and run.stdout.count("<math") == len(FORMULAS) + len(EQUATIONS)


def test_the_site_sets_each_formula(tmp_path):
    from test_md import _katex
    out = _katex(tmp_path, [
        "const bad = [];",
        "for (const t of JSON.parse(process.argv[3])) {",
        "  try { katex.renderToString(t, { throwOnError: true, strict: 'error', trust: false }); }",
        "  catch (e) { bad.push(t + ': ' + e.message); }",
        "}",
        "console.log(JSON.stringify({ bad }));"], json.dumps(all_tex() + all_tex("vi") + [
            t.replace("&", "") for t in TEX.values()]))
    assert out["bad"] == []


@pytest.mark.skipif(not shutil.which("tectonic"), reason="tectonic is not installed")
def test_the_pdf_sets_each_formula(tmp_path):
    tex = os.path.join(HERE, "..", "tex")
    for name in os.listdir(tex):
        shutil.copy(os.path.join(tex, name), tmp_path / name)
    (tmp_path / "chbcode.tex").write_text("")
    every = [t for t in all_tex() + all_tex("vi") + list(TEX.values()) if "&" not in t]
    (tmp_path / "ce.tex").write_text(
        "\\documentclass[10pt,twoside,openany]{book}\n\\usepackage{chemistry3}\n\\begin{document}\n"
        + "\n\n".join(f"\\({t}\\)" for t in every)
        + "\n\\begin{align*}" + "\\\\".join(t for t in TEX.values() if "&" in t) + "\\end{align*}\n\\end{document}\n")
    run = subprocess.run(["tectonic", "--keep-logs", "ce.tex"], cwd=tmp_path, capture_output=True, text=True,
                         timeout=900)
    assert run.returncode == 0, run.stderr[-2000:]
    assert "Missing character" not in (tmp_path / "ce.log").read_text(errors="replace")


@pytest.mark.skipif(not shutil.which("pandoc"), reason="pandoc is not installed")
def test_the_book_has_the_latex_of_the_parser(handbook):
    """The Markdown of the PDF, the EPUB and the web pages has the LaTeX of the parsed value, also in a solution."""
    sol = "content/Y1-counting/01-small-numbers/solutions.md"
    root = handbook({PAIRS: page("Pairs", "Water is \\ce{H2O}."),
                     sol: page("Solutions", "::: answer chk:count\nThree \\ce{O2}.\n:::")})
    book = Book(root)
    md = book.markdown(book.volume("Y1"))[0]
    assert "Water is $\\mathrm{H}_{2}\\mathrm{O}$." in md and "\\ce" not in md
