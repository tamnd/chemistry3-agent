r"""The balance of equations: atoms and charge, with exact numbers (docs/formulas.md).

    faults(formula.parse("H2 + O2 -> H2O"))    [Fault("Q002", "\ce{...} does not balance: ...", hint)]
    balance(left, right)                       the smallest whole coefficients of two lists of Species, or None

Each species is a column of a matrix, with one row for each element and one for the charge, and the sides have opposite
signs. The coefficients are the null space of the matrix, which is found with Fractions. In an equation with letters, as
the combustion of C_nH_{2n+2}, the coefficients are quotients of determinants of polynomials.

An equation with a nuclide and its atomic number, or with nuclear particles, is a nuclear equation: the sums of the
mass numbers and of the atomic numbers are the same on both sides.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from fractions import Fraction

from .formula import NUMBER, PARTICLES, ZERO, Amount, Expr, Species

ALLOW = "for a scheme that leaves something out on purpose, put <!-- chb:allow {} reason --> on the line before"


@dataclass(frozen=True)
class Fault:
    """An equation that is wrong: Q002 for the atoms, Q003 for the charge alone."""
    code: str
    message: str
    hint: str


class Unsolved(ValueError):
    """No coefficients balance the equation; the message says why."""


# ------------------------------------------------------------------ the coefficients

Rows = list[list[Fraction]]


def _null_space(rows: Rows, n: int) -> list[list[Fraction]]:
    """A basis of the solutions x of rows * x = 0, by elimination."""
    rows, pivots = [list(r) for r in rows], []
    for col in range(n):
        at = len(pivots)
        k = next((k for k in range(at, len(rows)) if rows[k][col]), None)
        if k is None:
            continue
        rows[at], rows[k] = rows[k], rows[at]
        rows[at] = [v / rows[at][col] for v in rows[at]]
        for j, r in enumerate(rows):
            if j != at and r[col]:
                rows[j] = [a - r[col] * b for a, b in zip(r, rows[at], strict=True)]
        pivots.append(col)
    out = []
    for free in (c for c in range(n) if c not in pivots):
        x = [Fraction(int(c == free)) for c in range(n)]
        for r, p in zip(rows, pivots, strict=False):
            x[p] = -r[free]
        out.append(x)
    return out


def _whole(x: list[Fraction]) -> list[Fraction]:
    """The smallest whole numbers in the ratios of `x`."""
    m = math.lcm(*(v.denominator for v in x))
    d = math.gcd(*(int(v * m) for v in x)) or 1
    return [v * m / d for v in x]


def _combine(basis: list[list[Fraction]], fixed: tuple[int, ...], values: list[Fraction]) -> list[Fraction] | None:
    """The solution with the given values at the places `fixed`, one place for each vector of the basis."""
    k = len(basis)
    rows = [[b[i] for b in basis] + [-values[i]] for i in fixed]
    sol = _null_space(rows, k + 1)
    if len(sol) != 1 or not sol[0][k]:
        return None
    c = [v / sol[0][k] for v in sol[0][:k]]
    return [sum((c[j] * basis[j][i] for j in range(k)), Fraction(0)) for i in range(len(values))]


def _matrix(species: list[Species], left: int) -> list[list[Amount]]:
    """The rows of the elements and of the charge; the species from `left` on are products."""
    cols = [{**x.atoms(nuclides=True), "charge": x.charge} for x in species]
    keys = sorted({k for c in cols for k in c})
    return [[c.get(k, ZERO) * (1 if j < left else -1) for j, c in enumerate(cols)] for k in keys]


def _solve(rows: Rows, species: list[Species], written: list[Fraction]) -> tuple[list[Fraction], bool]:
    """The coefficients, and whether they are the only ones."""
    n = len(species)
    basis = _null_space(rows, n)
    if not basis:
        raise Unsolved("no coefficients balance it")
    if len(basis) == 1:
        x = basis[0] if sum(v > 0 for v in basis[0]) >= sum(v < 0 for v in basis[0]) else [-v for v in basis[0]]
        if any(v < 0 for v in x):
            names = " and ".join(s.source for s, v in zip(species, x, strict=True) if v < 0)
            raise Unsolved(f"it balances only with {names} on the other side")
        if not all(x):
            names = " and ".join(s.source for s, v in zip(species, x, strict=True) if not v)
            raise Unsolved(f"it balances only without {names}")
        return _whole(x), True
    best, most = None, (0, Fraction(0))
    for fixed in itertools.combinations(range(n), len(basis)):
        x = _combine(basis, fixed, written)
        if x is None or min(x) <= 0:
            continue
        x = _whole(x)
        rank = (sum(a == b for a, b in zip(x, written, strict=True)), -sum(x))
        if best is None or rank > most:
            best, most = x, rank
    if best is None:
        raise Unsolved("it has more than one reaction in it: write one equation for each")
    return best, False


def _divide(x: Amount, y: Amount) -> Amount | None:
    """The polynomial x / y, or None when the division leaves something."""
    out = ZERO

    def lead(v: Amount) -> tuple[tuple[str, ...], Fraction]:
        return min(v.terms, key=lambda t: (-len(t[0]), t[0]))
    down, by = lead(y)
    while x:
        up, value = lead(x)
        rest = list(up)
        for t in down:
            if t not in rest:
                return None
            rest.remove(t)
        step = Amount(((tuple(rest), value / by),))
        out, x = out + step, x - step * y
    return out


def _minors(rows: list[list[Amount]], n: int) -> list[Amount]:
    """The determinants of n-1 rows of n columns without the column j, with the signs of a solution of the rows."""
    known: dict[tuple[int, ...], Amount] = {(): Amount.of(1)}

    def det(cols: tuple[int, ...]) -> Amount:
        if cols not in known:
            row = rows[len(rows) - len(cols)]
            known[cols] = sum((row[c] * det(cols[:i] + cols[i + 1:]) * (-1) ** i
                               for i, c in enumerate(cols) if row[c]), ZERO)
        return known[cols]
    return [det(tuple(c for c in range(n) if c != j)) * (-1) ** j for j in range(n)]


def _solve_letters(rows: list[list[Amount]], letters: set[str], n: int) -> list[Amount]:
    """The coefficients of an equation with letters in its indices: polynomials in them."""
    at = {t: Fraction(k) for t, k in zip(sorted(letters), (7, 11, 13, 17, 19, 23), strict=False)}
    chosen: list[list[Amount]] = []         # n-1 rows that say different things
    for row in rows:
        plain = [[_at(v, at) for v in r] for r in (*chosen, row)]
        if len(_null_space(plain, n)) == n - len(plain):
            chosen.append(row)
    if len(chosen) == n:
        raise Unsolved("no coefficients balance it")
    x = _minors(chosen, n) if len(chosen) == n - 1 else [ZERO]
    if all(x):
        for one in sorted(x, key=lambda v: len(v.terms)):
            got = [_divide(v, one) for v in x]
            if all(got):
                return got
    raise Unsolved("chb does not find its coefficients")


def _at(x: Amount, values: dict[str, Fraction]) -> Fraction:
    """The value of an amount with numbers in the place of its letters."""
    return sum((v * math.prod(values[t] for t in letters) for letters, v in x.terms), Fraction(0))


def balance(left: list[Species], right: list[Species]) -> list[Amount] | None:
    """The smallest whole coefficients that balance the two sides, or None. With a letter in an index they are
    polynomials. When there is more than one way, the coefficients are the nearest to the written ones."""
    try:
        return _balance(left, right)[0]
    except Unsolved:
        return None


def _balance(left: list[Species], right: list[Species]) -> tuple[list[Amount], bool]:
    species = [*left, *right]
    here = [j for j, x in enumerate(species) if x.atoms() or x.charge]       # a photon and an energy change nothing
    some = [species[j] for j in here]
    if not some:
        raise Unsolved("it has no atoms")
    n_left = sum(j < len(left) for j in here)
    rows = _matrix(some, n_left)
    if letters := {t for r in rows for v in r for word, _ in v.terms for t in word}:
        got, only = _solve_letters(rows, letters, len(some)), True
    else:
        numbers = [[v.number or Fraction(0) for v in r] for r in rows]
        written = [x.coefficient.number or Fraction(1) for x in some]
        plain, only = _solve(numbers, some, written)
        got = [Amount.of(v) for v in plain]
    out = [x.coefficient for x in species]
    for j, v in zip(here, got, strict=True):
        out[j] = v
    return out, only


# ------------------------------------------------------------------ the messages

def _coefficient(x: Amount) -> str:
    """A coefficient as \\ce{} takes it: nothing for 1, 2, 1/2, n, (n+1), (3n+1)/2."""
    if x == Amount.of(1):
        return ""
    m = math.lcm(*(v.denominator for _, v in x.terms))
    top = str(x * m)
    if m > 1:
        return f"({top})/{m} " if len(x.terms) > 1 else f"{top}/{m} "
    return f"({top}) " if len(x.terms) > 1 else top + ("" if top.isdigit() else " ")


def _text(species: list[Species], coefficients: list[Amount]) -> str:
    return " + ".join(_coefficient(c) + x.source + {"up": " ^", "down": " v"}.get(x.mark, "")
                      for x, c in zip(species, coefficients, strict=True) if not x.energy)


def _total(side: list[Species]) -> dict[str, Amount]:
    out: dict[str, Amount] = {}
    for x in side:
        for k, v in {**x.atoms(nuclides=True), "charge": x.charge}.items():
            out[k] = out.get(k, ZERO) + v * x.coefficient
    return out


def _signed(x: Amount) -> str:
    return "0" if not x else f"{x}" if str(x).startswith("-") else f"+{x}"


def _sides(e: Expr, k: int) -> tuple[list[Species], list[Species]]:
    """The two sides of the arrow k: with the species that the conditions add (+H2) and take away (-H2O)."""
    arrow = e.arrows[k]
    left, right = [*e.sides[k], *arrow.signed("+")], [*e.sides[k + 1], *arrow.signed("-")]
    return [x for x in left if not x.energy], [x for x in right if not x.energy]


def _chemical(left: list[Species], right: list[Species], arrow: str) -> Fault | None:
    here, there = _total(left), _total(right)
    wrong = [k for k in sorted({*here, *there}) if here.get(k, ZERO) != there.get(k, ZERO)]
    blank = any(x.factor == "?" for x in (*left, *right))
    if not wrong and not blank:
        return None
    try:
        coefficients, only = _balance(left, right)
        n = len(left)
        right_one = f"\\ce{{{_text(left, coefficients[:n])} {arrow} {_text(right, coefficients[n:])}}}"
        why, hint = "", (f"write {right_one}" if only else f"it balances in more than one way; one is {right_one}")
    except Unsolved as e:
        coefficients, only, why, hint = [], False, f"; {e}", "check the formulas"
    if blank:
        if only:            # the written coefficients are in the ratios of the balance
            pairs = [(c.number, x.coefficient.number) for x, c in zip((*left, *right), coefficients, strict=True)
                     if x.factor != "?" and (x.atoms() or x.charge)]
            if all(a and b for a, b in pairs) and len({a / b for a, b in pairs}) > 1:
                why = f"; {hint}"
        return Fault("Q002", f"no numbers in the place of the ? balance the equation{why}", hint) if why else None
    atoms = [k for k in wrong if k != "charge"]
    said = [f"{k} has {here.get(k, ZERO)} on the left and {there.get(k, ZERO)} on the right" for k in atoms]
    if "charge" in wrong:
        said.append(f"the charge is {_signed(here['charge'])} on the left and {_signed(there['charge'])} on the right")
    code = "Q002" if atoms else "Q003"
    return Fault(code, f"the equation does not balance: {', '.join(said)}{why or '; ' + hint}",
                 f"{hint}; {ALLOW.format(code)}" if why else ALLOW.format(code))


# ------------------------------------------------------------------ nuclear equations

def _nuclear(species: list[Species]) -> bool:
    """Whether the equation is nuclear: an atomic number, a nuclear particle, or nothing but nuclides and particles."""
    nodes = [x for s in species for x, _ in s.nodes]
    if any(x.z is not None or x.kind == "particle" and x.symbol not in ("e", r"h\nu") for x in nodes):
        return True
    alone = [s.nodes[0][0] for s in species if len(s.nodes) == 1 and s.nodes[0][1] == Amount.of(1)]
    return len(alone) == len(species) and any(x.mass is not None for x in alone) and \
        all(x.mass is not None or x.kind == "particle" for x in alone)


def _numbers(s: Species) -> tuple[Amount, Amount, str]:
    """The mass number and the atomic number of one unit of a species, and an element with no mass number."""
    a, z, missing = ZERO, ZERO, ""
    for x, n in s.nodes:
        if x.kind == "particle":
            m, q = PARTICLES[x.symbol]
            if x.symbol in ("e", r"\beta"):
                q = x.z if x.z is not None else 1 if x.sup == "+" else -1
            a, z = a + n * m, z + n * q
        elif x.symbol in NUMBER or x.symbol in ("D", "T"):
            if x.mass is None:
                missing = x.symbol
            a, z = a + n * (x.mass or 0), z + n * NUMBER["H" if x.symbol in "DT" else x.symbol]
        else:
            raise Unsolved(f"{x.symbol} is no nuclide")
    return a, z, missing


def _nuclear_fault(left: list[Species], right: list[Species], arrow: str) -> Fault | None:
    try:
        numbers = [_numbers(s) for s in (*left, *right)]
    except Unsolved:
        return None
    if missing := next((m for _, _, m in numbers if m), ""):
        return Fault("Q002", f"{missing} has no mass number in a nuclear equation", f"write it as ^{{A}}{missing}")
    n, species = len(left), [*left, *right]
    if any(x.factor == "?" for x in species):
        return None
    signs = [1] * n + [-1] * len(right)

    def rest(k: int, coefficients: list[Amount]) -> Amount:
        return sum((v[k] * c * s for v, c, s in zip(numbers, coefficients, signs, strict=True)), ZERO)

    written = [x.coefficient for x in species]
    if not rest(0, written) and not rest(1, written):
        return None
    said = []
    for k, name in enumerate(("mass", "atomic")):
        each = [v[k] * c for v, c in zip(numbers, written, strict=True)]
        here, there = sum(each[:n], ZERO), sum(each[n:], ZERO)
        if here != there:
            said.append(f"the sum of the {name} numbers is {here} on the left and {there} on the right")
    fixes = []
    for j in range(len(species)):       # one other coefficient that makes it right
        for c in range(1, 13):
            new = [*written[:j], Amount.of(c), *written[j + 1:]]
            if not rest(0, new) and not rest(1, new):
                fixes.append(f"\\ce{{{_text(left, new[:n])} {arrow} {_text(right, new[n:])}}}")
    code = "Q002" if rest(0, written) else "Q003"
    write = f"; write {fixes[0]}" if len(fixes) == 1 else ""
    return Fault(code, f"the nuclear equation does not balance: {', '.join(said)}{write}",
                 f"check the nuclides and the particles; {ALLOW.format(code)}")


def faults(e: Expr) -> list[Fault]:
    r"""The faults of the balance of an equation, one for each arrow at most. An equation with a \text{...} name or with
    the letters of a scheme is not checked, because its atoms are not known."""
    out = []
    for k, arrow in enumerate(e.arrows):
        left, right = _sides(e, k)
        if not left or not right or not all(x.known for x in (*left, *right)):
            continue
        check = _nuclear_fault if _nuclear([*left, *right]) else _chemical
        if got := check(left, right, arrow.kind):
            out.append(got)
    return out
