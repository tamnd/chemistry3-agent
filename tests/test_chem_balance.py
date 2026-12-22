r"""The balance check of the equations (chb/chem/balance.py, Q002 and Q003) and the check of the oxidation numbers
(chb/chem/oxidation.py, Q004), with the real equations of equations.txt and the formulas of formulas.txt."""

from __future__ import annotations

import os
import re
from fractions import Fraction

import pytest

from chb.book import Book
from chb.check import run_checks
from chb.chem import balance as b
from chb.chem import oxidation as o
from chb.chem.formula import Amount, formula, parse

HERE = os.path.dirname(__file__)
PAIRS = "content/Y1-counting/01-small-numbers/02-pairs.md"


def lines(name: str) -> list[str]:
    with open(os.path.join(HERE, name), encoding="utf-8") as h:
        return [ln.strip() for ln in h if ln.strip() and not ln.startswith("#")]


EQUATIONS = lines("equations.txt")
FORMULAS = [ln.split(" | ")[1].strip() for ln in lines("formulas.txt")]


def faults(src: str) -> list[tuple[str, str]]:
    return [(x.code, x.message) for x in b.faults(parse(src))]


def written(src: str) -> str | None:
    """The right equation in the message of the one fault."""
    (_, message), = faults(src)
    m = re.search(r"write \\ce\{(.*)\}$", message)
    return m and m.group(1)


# ------------------------------------------------------------------ the balance

@pytest.mark.parametrize("src", EQUATIONS)
def test_a_real_equation_balances(src):
    assert faults(src) == []


def real() -> list[str]:
    """The equations with one arrow and one balance, in the smallest whole numbers, with no letter in an index."""
    out = []
    for s in EQUATIONS:
        e = parse(s)
        sides = [[x for x in side if x.atoms() or x.charge] for side in e.sides] if \
            len(e.arrows) == 1 and all(x.known for x in e.species) else []
        if not sides or any(x.kind == "particle" and x.symbol != "e" or x.mass for y in e.species for x, _ in y.nodes):
            continue
        got, only = b._balance(*sides)
        now = [x.coefficient for side in sides for x in side]
        if only and got == now and any(c != Amount.of(1) for c in now):
            out.append(s)
    return out


REAL = real()


def test_enough_equations_lose_their_coefficients():
    assert len(REAL) >= 60


@pytest.mark.parametrize("src", REAL)
def test_the_message_has_the_right_coefficients(src):
    """A real equation without its coefficients fails, and the equation in the message has them again."""
    e = parse(src)
    bare = f" {e.arrows[0].kind} ".join(" + ".join(x.source for x in side if not x.energy) for side in e.sides)
    good = parse(written(bare))
    assert [x.coefficient for x in good.species] == [x.coefficient for x in e.species if not x.energy]
    assert [x.source for x in good.species] == [x.source for x in e.species if not x.energy]
    assert b.faults(good) == []


@pytest.mark.parametrize("src, code, message", [
    ("H2 + O2 -> H2O", "Q002", r"O has 2 on the left and 1 on the right; write \ce{2H2 + O2 -> 2H2O}"),
    ("Fe^3+ + Cu -> Fe^2+ + Cu^2+", "Q003",
     r"the charge is +3 on the left and +4 on the right; write \ce{2Fe^3+ + Cu -> 2Fe^2+ + Cu^2+}"),
    ("CaCO3 -> CaO", "Q002", "C has 1 on the left and 0 on the right, O has 3 on the left and 1 on the right; "
                             "no coefficients balance it"),
    ("CH4 + O2 + CO2 -> H2O", "Q002", "it balances only with CO2 on the other side"),
    ("Zn + Ag+ + Cl- -> Zn^2+ + Ag", "Q002", "it balances only without Cl-"),
    ("MnO4- + H2O2 + H+ -> Mn^2+ + O2 + H2O", "Q002", "it balances in more than one way; one is "),
    ("H2 + ? O2 -> 3H2O", "Q002", "no numbers in the place of the ? balance the equation; write "),
    ("? H2 + ? O2 -> ? NaCl", "Q002", "no numbers in the place of the ? balance the equation; no coefficients"),
])
def test_what_is_wrong(src, code, message):
    (got, said), = faults(src)
    assert got == code and message in said


@pytest.mark.parametrize("src, good", [
    ("C_nH_{2n+2} + O2 -> CO2 + H2O", "C_nH_{2n+2} + (3n+1)/2 O2 -> n CO2 + (n+1) H2O"),
    ("C_xH_y + O2 -> CO2 + H2O", "C_xH_y + (4x+y)/4 O2 -> x CO2 + y/2 H2O"),
    ("Fe_{1-x}O + H2 -> Fe + H2O", "Fe_{1-x}O + H2 -> (1-x) Fe + H2O"),
    ("CH2=CH2 -> (CH2CH2)_n", "n CH2=CH2 -> (CH2CH2)_n"),
    ("HO(CH2CH2O)_nH + H2O -> HOCH2CH2OH", "HO(CH2CH2O)_nH + (n-1) H2O -> n HOCH2CH2OH"),
])
def test_letters(src, good):
    assert written(src) == good and faults(good) == []


def test_two_reactions_in_one_equation():
    """The coefficients of the message keep what is written and are right."""
    (_, said), = faults("2MnO4- + 5H2O2 + 6H+ -> 2Mn^2+ + 5O2 + 7H2O")
    assert r"one is \ce{2MnO4- + 5H2O2 + 6H+ -> 2Mn^2+ + 5O2 + 8H2O}" in said


def test_a_hard_redox_equation():
    assert written("K4[Fe(CN)6] + KMnO4 + H2SO4 -> KHSO4 + Fe2(SO4)3 + MnSO4 + HNO3 + CO2 + H2O") == \
        "10K4[Fe(CN)6] + 122KMnO4 + 299H2SO4 -> 162KHSO4 + 5Fe2(SO4)3 + 122MnSO4 + 60HNO3 + 60CO2 + 188H2O"


@pytest.mark.parametrize("src", [
    "4H2 + 2O2 -> 4H2O", "H2 + 1/2 O2 -> H2O", "? H2 + ? O2 -> ? H2O", "2H2 + ? O2 -> ? H2O", "A + B -> C",
    r"\text{ATP} + H2O -> \text{ADP}", "C2H5OH ->[H2SO4][-H2O] CH2=CH2", "CH2=CH2 ->[+H2][Ni] CH3CH3",
    r"Cl2 + h\nu -> 2Cl^.", r"2H2 + O2 -> 2H2O + \qty{572}{kJ}", "CO2 + H2O <=> H2CO3 <=> H+ + HCO3-", "Zn"])
def test_what_is_right(src):
    assert faults(src) == []


def test_a_sequence_and_the_conditions():
    (_, said), = faults("CO2 + H2O <=> H2CO3 <=> H+ + CO3^2-")
    assert r"write \ce{H2CO3 <=> 2H+ + CO3^2-}" in said
    assert [c for c, _ in faults("C2H5OH ->[H2SO4] CH2=CH2")] == ["Q002"]
    assert [c for c, _ in faults("CH2=CH2 ->[+HCl] CH3CH3")] == ["Q002"]


def test_labelled_atoms_count_apart():
    assert faults("^{13}CO + H2O -> ^{13}CO2 + H2") == []
    (_, said), = faults("^{13}CO + H2O -> CO2 + H2")
    assert "^13C has 1 on the left and 0 on the right" in said
    assert written("H2O + D2O -> HDO") == "H2O + D2O -> 2HDO"


def test_balance():
    e = parse("Fe + O2 -> Fe2O3")
    assert b.balance(e.sides[0], e.sides[1]) == [Amount.of(4), Amount.of(3), Amount.of(2)]
    assert b.balance(e.sides[0], e.sides[0][:1]) is None


# ------------------------------------------------------------------ nuclear equations

@pytest.mark.parametrize("src", [
    r"^{238}_{92}U -> ^{234}_{90}Th + \alpha", "^{235}_{92}U + n -> ^{141}_{56}Ba + ^{92}_{36}Kr + 3n",
    r"^{14}C -> ^{14}N + e^- + \bar{\nu}_e", r"^{7}Be + e^- -> ^{7}Li + \nu_e", r"^{18}F -> ^{18}O + e^+ + \nu_e",
    "^2H + ^3H -> ^4He + n"])
def test_a_nuclear_equation(src):
    assert faults(src) == []


@pytest.mark.parametrize("src, code, message", [
    ("^{235}_{92}U + n -> ^{141}_{56}Ba + ^{92}_{36}Kr + 2n", "Q002",
     r"the sum of the mass numbers is 236 on the left and 235 on the right; write \ce{^{235}_{92}U + n -> "
     r"^{141}_{56}Ba + ^{92}_{36}Kr + 3n}"),
    (r"^{238}_{92}U -> ^{234}_{91}Pa + \alpha", "Q003",
     "the sum of the atomic numbers is 92 on the left and 93 on the right"),
    (r"^{14}C -> ^{14}N + e^+", "Q003", "the sum of the atomic numbers is 6 on the left and 8 on the right"),
    ("U + n -> ^{141}Ba + ^{92}Kr + 3n", "Q002", "U has no mass number"),
])
def test_a_wrong_nuclear_equation(src, code, message):
    (got, said), = faults(src)
    assert got == code and message in said


# ------------------------------------------------------------------ oxidation numbers

NUMBERS = """
H2O O -2, H2O2 O -1, KO2 O -1/2, OF2 O 2, NaH H -1, LiAlH4 H -1, NaBH4 B 3, SiHCl3 Si 4, H2PtCl6 Pt 4, HBF4 B 3
SO2Cl2 S 6, NOCl N 3, ClF3 Cl 3, S2Cl2 S 1, MoS2 Mo 4, As2S3 As 3, CaC2 C -1, NF3 N 3, Mg3N2 N -3, NaN3 N -1/3
NH3 N -3, NH2OH N -1, N2H4 N -2, N2O N 1, N2O5 N 5, NH4NO3 N 1, HNO2 N 3, CH3NO2 N 3, HCN C 2, CO(NH2)2 C 4
Fe(NO3)3 Fe 3, Fe2(SO4)3 Fe 3, Fe(ClO4)3 Fe 3, FeSO4 Fe 2, Fe3O4 Fe 8/3, K2FeO4 Fe 6, FeO(OH) Fe 3, LiFePO4 Fe 2
KMnO4 Mn 7, MnO4^2- Mn 6, MnO2 Mn 4, K2Cr2O7 Cr 6, CrO2Cl2 Cr 6, NH4VO3 V 5, VO^2+ V 4, OsO4 Os 8, UO2^2+ U 6
Na2S2O3 S 2, Na2S4O6 S 5/2, Na2SO3 S 4, H2S2O7 S 6, KIO3 I 5, KI3 I -1/3, H5IO6 I 7, Ca(ClO)2 Cl 1, XeF4 Xe 4
[Fe(CN)6]^4- Fe 2, K3[Fe(CN)6] Fe 3, H4[Fe(CN)6] Fe 2, [Cu(NH3)4]^2+ Cu 2, [Co(en)3]^3+ Co 3, [Ca(edta)]^2- Ca 2
[Co(NH3)5(CO3)]+ Co 3, Ni(CO)4 Ni 0, Na[Co(CO)4] Co -1, [Pt(NH3)4][PtCl4] Pt 2, [FeSCN]^2+ Fe 3, Hg2Cl2 Hg 1
YBa2Cu3O7 Cu 7/3, Pb(CH3COO)2 Pb 2, CuSO4.5H2O Cu 2, C6H12O6 C 0, CH3COOH C 0, CH4 C -4, Zn(C2H5)2 Zn 2
"""


@pytest.mark.parametrize("case", [x.strip() for x in NUMBERS.replace("\n", ",").split(",") if x.strip()])
def test_an_oxidation_number(case):
    src, sym, value = case.rsplit(" ", 2)
    assert o.numbers(formula(src))[sym] == Fraction(value)


@pytest.mark.parametrize("src", ["FeS2", "CuFeS2", "FeCr2O4", "NCl3", "TlI3", "HCo(CO)4", "[Fe(CN)5(NO)]^2-", "MeOH",
                                 "SiC", "CrO5", "R2O", r"\text{ATP}", "C_nH_{2n+2}"])
def test_the_rules_give_no_answer(src):
    assert o.numbers(formula(src)) is None and o.fault(formula(src)) is None


def test_each_known_formula_keeps_the_sum():
    """The numbers of a formula times its atoms give its charge."""
    answers = 0
    for src in FORMULAS:
        s = formula(src)
        got = o.numbers(s)
        if got is None or any(x.kind == "short" for x, _ in s.nodes):
            continue
        answers += 1
        count: dict[str, Fraction] = {}
        for sym, n in s.atoms().items():
            count[sym] = n.number
        assert sum(got[k] * n for k, n in count.items()) == s.charge.number, src
    assert answers >= 180


@pytest.mark.parametrize("src, message", [
    (r"\overset{+6}{Mn}O4^-", "Mn has the oxidation number +7 in "),
    ("Fe^{II}2O3", "Fe has the oxidation number +3 in "),
    ("Fe^{III}Fe^{III}2O4", "Fe has the mean oxidation number +8/3 in "),
    (r"\overset{+1}{H}2\overset{-2}{O}2", "O has the oxidation number -1 in "),
    (r"K3[\overset{+2}{Fe}(CN)6]", "Fe has the oxidation number +3 in "),
    (r"\overset{+1}{N}H4\overset{+5}{N}O3", "N has the oxidation number -3 in "),
    (r"\overset{+2}{C}O2", "C has the oxidation number +4 in "),
    (r"\overset{-3}{C}H3\overset{+2}{C}OOH", "C has the mean oxidation number 0 in "),
    (r"\overset{+2}{Zn}", "Zn has the oxidation number 0 in "),
    (r"\overset{+2}{Cu}\overset{+3}{Fe}\overset{-2}{S}2", "give the charge +1, not 0"),
    (r"\overset{+9}{Mn}O4^-", "no compound of Mn with the oxidation number +9 is known"),
])
def test_a_wrong_oxidation_number(src, message):
    assert message in o.fault(formula(src))


@pytest.mark.parametrize("src", [
    r"\overset{+7}{Mn}O4^-", "Fe^{III}2O3", "Fe^{II}Fe^{III}2O4", r"\overset{-3}{C}H3\overset{+3}{C}OOH",
    r"\overset{-3}{N}H4\overset{+5}{N}O3", r"\overset{+2}{Cu}\overset{+2}{Fe}\overset{-2}{S}2", r"\overset{0}{Zn}"])
def test_a_right_oxidation_number(src):
    assert o.fault(formula(src)) is None


# ------------------------------------------------------------------ in the handbook

def test_the_check_of_a_page(handbook):
    body = ("Hydrogen burns: $\\ce{2H2 + O2 -> 2H2O}$.\n\n$$\n\\ce{H2 + O2 -> H2O}\n$$\n\n"
            "Iron rusts to $\\ce{Fe^{II}2O3}$.\n\nCopper: $\\ce{Cu + Ag+ -> Cu^2+ + Ag}$.\n\n"
            "<!-- chb:allow Q002 the scheme shows the organic product alone -->\n$\\ce{C2H5OH -> CH3CHO}$ is a scheme.")
    diags = run_checks(Book(handbook({PAIRS: f"---\ntitle: Pairs\n---\n\n{body}\n"})))
    got = [(d.code, d.line) for d in diags if d.code[0] == "Q" and d.level == "fault"]
    assert got == [("Q002", 8), ("Q004", 11), ("Q003", 13)]
    assert any(d.code == "Q002" and "2H2 + O2 -> 2H2O" in d.msg for d in diags)
