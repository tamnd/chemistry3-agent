r"""Formulas and equations: the one parser of `\ce{}` (docs/formulas.md).

The PDF, the EPUB, the web pages and the checks all start from the value that `parse` gives, so they cannot differ.

The parts that other modules of chb use:

    parse("2 H2 + O2 -> 2 H2O")   an Expr: `sides` (tuples of Species), `arrows`, `species`, `tex()`
    formula("K4[Fe(CN)6].3H2O")   one Species, with no coefficient; FormulaError when the text is not one formula
    composition("C6H8O6")         {"C": 6, "H": 8, "O": 6}, exact Fractions
    charge("SO4^2-")              -2
    hill("CH3COOH")               "C2H4O2", the formula in the order of Hill
    molar_mass("H2O")             Decimal("18.015"), in g/mol, from the abridged standard atomic weights
    mass_range("H2O")             the least and the greatest molar mass of normal materials, in g/mol
    atomic_weight("C")            a Weight: `standard`, `abridged`, `uncertainty`, `low`, `high`
    ELEMENTS                      the symbols of the 118 elements in the order of their numbers; NUMBER gives the number
    expand(markdown, lang)        each `\ce{}` of a Markdown text as LaTeX

The functions composition, charge, hill, molar_mass and mass_range take a formula as text or a Species. FormulaError is
a ValueError, and its message says what to write.

The syntax is a part of that of the LaTeX package mhchem, read strictly: a text with two readings is an error. An index
is a digit after a symbol or `_{...}`. A charge is `^2-`, `^{2-}`, or a sign at the end. A number before a symbol is a
mass number: `^{14}_{6}C`. The state is `(aq)`, the dot of a hydrate `.`, `*` or `\cdot`, and an oxidation number
`Fe^{III}` or `\overset{+3}{Fe}`. The arrows are those of ARROWS, with the conditions as `->[above][below]`.

The LaTeX uses only commands that LaTeX, KaTeX and the MathML writer of pandoc know. The number of atoms, the charge
and the coefficients are exact (`Amount`): a Fraction, or a polynomial with letters as in C_nH_{2n+2}.

The atomic weights are those of atomic_weights.txt, which names its source.
"""

from __future__ import annotations

import functools
import os
import re
from dataclasses import dataclass, field, replace
from decimal import Decimal
from fractions import Fraction


class FormulaError(ValueError):
    """The text is no formula or equation; the message says why, and what to write."""


# ------------------------------------------------------------------ the elements

@dataclass(frozen=True)
class Weight:
    """The standard atomic weight of an element (IUPAC, 2024)."""
    symbol: str
    standard: str          # as the table gives it: 15.99903 to 15.99977, or 55.845(2)
    abridged: Decimal
    uncertainty: Decimal   # of the abridged value
    low: Decimal
    high: Decimal


def _table() -> tuple[list[str], dict[str, str], dict[str, Weight]]:
    symbols, names, weights = [], {}, {}
    path = os.path.join(os.path.dirname(__file__), "atomic_weights.txt")
    for ln in open(path, encoding="utf-8"):
        if not ln.strip() or ln.startswith("#"):
            continue
        head, *rest = (x.strip() for x in ln.split("|"))
        _, sym, name = head.split()
        symbols.append(sym)
        names[sym] = name
        if rest:
            std, short, unc = rest
            if " to " in std:
                low, high = (Decimal(x) for x in std.split(" to "))
            else:
                digits, u = std.rstrip(")").split("(")
                step = Decimal(u).scaleb(Decimal(digits).as_tuple().exponent)
                low, high = Decimal(digits) - step, Decimal(digits) + step
            weights[sym] = Weight(sym, std, Decimal(short), Decimal(unc), low, high)
    return symbols, names, weights


ELEMENTS, NAMES, _WEIGHTS = _table()
NUMBER = {s: k for k, s in enumerate(ELEMENTS, 1)}

# Symbols with no composition: a group of atoms, a metal, a ligand, a halogen or any species. They count as themselves.
GENERIC = ("Ln", "Nu", "LG", "R", "X", "M", "L", "A", "E", "G", "J", "Q", "Z")
# Groups of atoms with a short name. Bu and Pr are the straight chains, but Pr alone is praseodymium and Ac actinium.
GROUPS = {"iPr": {"C": 3, "H": 7}, "nPr": {"C": 3, "H": 7}, "tBu": {"C": 4, "H": 9}, "nBu": {"C": 4, "H": 9},
          "iBu": {"C": 4, "H": 9}, "sBu": {"C": 4, "H": 9}, "Me": {"C": 1, "H": 3}, "Et": {"C": 2, "H": 5},
          "Bu": {"C": 4, "H": 9}, "Ph": {"C": 6, "H": 5}, "Bn": {"C": 7, "H": 7}, "Bz": {"C": 7, "H": 5, "O": 1},
          "Tf": {"C": 1, "F": 3, "S": 1, "O": 2}, "Ms": {"C": 1, "H": 3, "S": 1, "O": 2}, "Cp": {"C": 5, "H": 5}}
_ACETYL, _TOSYL = {"C": 2, "H": 3, "O": 1}, {"C": 7, "H": 7, "S": 1, "O": 2}
# Ligands in small letters, with the charge that they have as ligands.
LIGANDS = {"en": {"C": 2, "H": 8, "N": 2}, "dien": {"C": 4, "H": 13, "N": 3}, "py": {"C": 5, "H": 5, "N": 1},
           "bpy": {"C": 10, "H": 8, "N": 2}, "bipy": {"C": 10, "H": 8, "N": 2}, "phen": {"C": 12, "H": 8, "N": 2},
           "acac": {"C": 5, "H": 7, "O": 2}, "ox": {"C": 2, "O": 4}, "edta": {"C": 10, "H": 12, "N": 2, "O": 8}}
LIGAND_CHARGE = {"acac": -1, "ox": -2, "edta": -4}
STATES = ("s", "l", "g", "aq", "cr", "am", "vit", "lc", "sln", "ads", "sc")
# Each particle: its mass number and its charge number. The sign of \beta gives the charge number of a beta particle.
PARTICLES = {"e": (0, -1), "n": (1, 0), "p": (1, 1), r"\alpha": (4, 2), r"\beta": (0, -1), r"\gamma": (0, 0),
             r"\nu": (0, 0), r"\nu_e": (0, 0), r"\bar{\nu}": (0, 0), r"\bar{\nu}_e": (0, 0), r"h\nu": (0, 0)}
# Elements whose X2+ or X3- can only mean two or three atoms, as in O2- and I3-. For the others, Fe3+ is most often a
# slip for Fe^3+, so the parser asks.
_POLYATOMIC = {"H", "He", "C", "N", "O", "F", "Ne", "Cl", "Ar", "Br", "Kr", "I", "Xe"}


# ------------------------------------------------------------------ exact numbers, with letters

@dataclass(frozen=True)
class Amount:
    """A polynomial with exact coefficients: 2, 1/2, 1-x, 2n+2. `terms` maps each product of letters to its number."""
    terms: tuple[tuple[tuple[str, ...], Fraction], ...] = ()

    @staticmethod
    def of(x) -> Amount:
        if isinstance(x, Amount):
            return x
        return Amount(((((), Fraction(x))),)) if x else Amount()

    @staticmethod
    def _make(d: dict) -> Amount:
        return Amount(tuple(sorted((k, v) for k, v in d.items() if v)))

    def __add__(self, other) -> Amount:
        d = dict(self.terms)
        for k, v in Amount.of(other).terms:
            d[k] = d.get(k, Fraction(0)) + v
        return Amount._make(d)

    def __neg__(self) -> Amount:
        return Amount(tuple((k, -v) for k, v in self.terms))

    def __sub__(self, other) -> Amount:
        return self + -Amount.of(other)

    def __mul__(self, other) -> Amount:
        d: dict = {}
        for a, x in self.terms:
            for b, y in Amount.of(other).terms:
                k = tuple(sorted(a + b))
                d[k] = d.get(k, Fraction(0)) + x * y
        return Amount._make(d)

    __radd__, __rmul__ = __add__, __mul__

    def __bool__(self) -> bool:
        return bool(self.terms)

    @property
    def number(self) -> Fraction | None:
        """The value, or None when it has a letter."""
        if not self.terms:
            return Fraction(0)
        return self.terms[0][1] if len(self.terms) == 1 and not self.terms[0][0] else None

    def __str__(self) -> str:
        out, terms = "", sorted(self.terms, key=lambda t: (-len(t[0]), t[0]))
        if terms and terms[0][1] < 0:       # 1-x, not -x+1
            terms.sort(key=lambda t: t[1] < 0)
        for letters, v in terms:
            size = str(abs(v)) if abs(v) != 1 or not letters else ""
            out += ("-" if v < 0 else "+" if out else "") + size + "".join(letters)
        return out or "0"


ZERO, ONE = Amount.of(0), Amount.of(1)
_NUMBER = r"\d+(?:\.\d+)?"
_AMOUNT_TOKEN = re.compile(rf"{_NUMBER}|[a-z]|\\[a-z]+|[-+/()]")


def amount(src: str) -> Amount:
    r"""The value of a number, a fraction, or a sum with letters: 2, 1/2, 0.95, 1-x, 2n+2, (3n+1)/2, 7-\delta."""
    text = src.replace(" ", "").replace("{,}", ".")
    toks = _AMOUNT_TOKEN.findall(text)
    bad = FormulaError(f"{src} is not a number: write 2, 1/2, 0.95, n or 2n+2")
    if not toks or "".join(toks) != text:
        raise bad
    k = 0

    def total(k: int) -> tuple[Amount, int]:
        out, sign = ZERO, 1
        if toks[k:k + 1] == ["-"]:
            sign, k = -1, k + 1
        while True:
            x, k = product(k)
            out = out + x * sign
            if toks[k:k + 1] not in (["+"], ["-"]):
                return out, k
            sign, k = 1 if toks[k] == "+" else -1, k + 1

    def product(k: int) -> tuple[Amount, int]:
        out, start = ONE, k
        while k < len(toks) and toks[k] not in "+-)":
            t = toks[k]
            if t == "/":
                if k == start or not toks[k + 1:k + 2] or not re.fullmatch(r"\d+", toks[k + 1]) or toks[k + 1] == "0":
                    raise bad
                out, k = out * Fraction(1, int(toks[k + 1])), k + 2
            elif t == "(":
                x, k = total(k + 1)
                if toks[k:k + 1] != [")"]:
                    raise bad
                out, k = out * x, k + 1
            else:
                out = out * (Amount.of(Fraction(t)) if t[0].isdigit() else Amount((((t,), Fraction(1)),)))
                k += 1
        if k == start:
            raise bad
        return out, k

    out, k = total(k)
    if k != len(toks):
        raise bad
    return out


def _amount_tex(src: str, decimal: str, fraction: bool = False) -> str:
    """An amount as written, with the decimal mark of the language. With `fraction`, a / makes a fraction."""
    out = re.sub(r"(?<=\d)\.(?=\d)", "{,}" if decimal == "," else ".", src.replace(" ", ""))
    if fraction and (m := re.fullmatch(r"\(?([^()/]+)\)?/(\d+)", out)):
        return rf"\tfrac{{{m.group(1)}}}{{{m.group(2)}}}"
    return out


# ------------------------------------------------------------------ the parsed value

@dataclass(frozen=True)
class Node:
    """One piece of a formula: an atom, a group in brackets, a named species, a particle, a bond or a prefix."""
    kind: str                      # element, generic, letter, short (Me, en), name, group, particle, bond or prefix
    symbol: str = ""               # Fe, R', Me, the text of a name, ( or [ of a group, the TeX of a bond or a prefix
    items: tuple[Node, ...] = ()   # of a group
    count: Amount = ONE
    index: str = ""                # the count as written, "" for 1
    mass: int | None = None        # 99 of ^{99m}Tc
    meta: str = ""                 # m of ^{99m}Tc
    z: int | None = None           # 6 of ^{14}_{6}C, only when it is written
    oxidation: int | None = None   # 3 of Fe^{III}
    over: bool = False             # the oxidation number stands over the symbol
    charge: Amount = ZERO          # of the whole piece, with its count
    sup: str = ""                  # the charge as written: 2-, +, n+
    radical: str = ""              # . or 2. of a radical
    excited: bool = False          # ^*
    atoms: tuple[tuple[str, int], ...] = ()   # of a short name


@dataclass(frozen=True)
class Part:
    """A formula, or one of the parts between the dots of a hydrate, as 5 H2O of CuSO4.5H2O."""
    count: Amount
    index: str
    items: tuple[Node, ...]


def _walk(items, times: Amount = ONE):
    """Each piece with no pieces inside, with its number in the formula."""
    for x in items:
        if x.kind == "group":
            yield from _walk(x.items, times * x.count)
        else:
            yield x, times * x.count


def _symbol(x: Node) -> str:
    """The symbol of the element of an atom: H for D and T."""
    return "H" if x.symbol in ("D", "T") else x.symbol


def _charge(items) -> Amount:
    return sum((x.charge + (_charge(x.items) * x.count if x.items else ZERO) for x in items), ZERO)


@dataclass(frozen=True)
class Species:
    """A formula with its coefficient and its state."""
    parts: tuple[Part, ...]
    source: str                    # the formula as written, with its state, with no coefficient and no spaces
    coefficient: Amount = ONE
    factor: str = ""               # the coefficient as written, "" for none, "?" for a blank to fill in
    state: str = ""                # aq
    form: str = ""                 # the words after the state, as \text{graphite}
    mark: str = ""                 # up for a gas that leaves, down for a solid that falls
    energy: str = ""               # \qty{890}{kJ}: an amount of energy in the place of a species

    @property
    def nodes(self) -> list[tuple[Node, Amount]]:
        """Each atom, short name, name and particle, with its number in one formula unit."""
        return [(x, n) for p in self.parts for x, n in _walk(p.items, p.count) if x.kind not in ("bond", "prefix")]

    @property
    def charge(self) -> Amount:
        """The charge number of one formula unit."""
        return sum((_charge(p.items) * p.count for p in self.parts), ZERO)

    @property
    def known(self) -> bool:
        r"""Whether the composition is known: false with a \text{...}, and for the A and the B of A + B -> C."""
        return all(x.kind not in ("name", "letter") for x, _ in self.nodes)

    @property
    def particle(self) -> Node | None:
        """The particle, when the species is one: an electron, a neutron, an alpha particle, a photon."""
        ns = self.nodes
        return ns[0][0] if len(ns) == 1 and ns[0][0].kind == "particle" else None

    def atoms(self, nuclides: bool = False) -> dict[str, Amount]:
        """The number of atoms of each element in one formula unit; R, X and the other general symbols count as
        themselves. With `nuclides`, a labelled atom counts apart, as ^18O."""
        out: dict[str, Amount] = {}
        for x, n in self.nodes:
            if x.kind in ("name", "letter"):
                raise FormulaError(f"the composition of {x.symbol} is not known")
            if x.kind == "short":
                got = {s: n * k for s, k in x.atoms}
            elif x.kind == "particle":
                got = {}
            else:
                sym = _symbol(x)
                got = {f"^{x.mass}{sym}" if nuclides and x.mass is not None else sym: n}
            for s, k in got.items():
                out[s] = out.get(s, ZERO) + k
        return {s: n for s, n in out.items() if n}

    def tex(self, decimal: str = ".") -> str:
        """The LaTeX of the formula with its coefficient and its state."""
        if self.energy:
            return self.energy
        head = r"\square\," if self.factor == "?" else \
            _amount_tex(self.factor, decimal, True) + r"\," if self.factor else ""
        body = _part_tex(self.parts[0], decimal)
        for p in self.parts[1:]:
            index = _amount_tex(p.index, decimal, True) + r"\," if p.index else ""
            body += r"{\cdot}" + index + _part_tex(p, decimal)
        if self.state:
            body += rf"(\mathrm{{{self.state}}}" + (f", {self.form}" if self.form else "") + ")"
        elif self.form:
            body += f"({self.form})"
        return head + body + {"up": r"{\uparrow}", "down": r"{\downarrow}"}.get(self.mark, "")

    def __str__(self) -> str:
        return self.factor + (" " if self.factor and not self.factor[-1].isdigit() else "") + self.source


@dataclass(frozen=True)
class Arrow:
    """An arrow between two sides. `above` and `below` are its conditions: each is a list of items, and an item is a
    list of pieces, which are Species or LaTeX: {-} and {+} are the signs of -H2O and +H2."""
    kind: str
    above: tuple[tuple[Species | str, ...], ...] = ()
    below: tuple[tuple[Species | str, ...], ...] = ()
    source: str = ""
    align: str = ""                # & of an aligned display: "l" before the arrow, "r" after it

    def signed(self, sign: str) -> list[Species]:
        """The species with a sign in the conditions: -H2O leaves the reaction, and +H2 joins it."""
        return [x for item in self.above + self.below for s, x in zip(item, item[1:], strict=False)
                if s == f"{{{sign}}}" and isinstance(x, Species)]

    def tex(self, decimal: str = ".") -> str:
        one, two = (r",\ ".join(r"\ ".join(x if isinstance(x, str) else x.tex(decimal) for x in item) for item in c)
                    .replace(r"{-}\ ", "{-}").replace(r"{+}\ ", "{+}") for c in (self.above, self.below))
        tex = ARROWS[self.kind]
        if one or two:
            tex = CONDITIONS[self.kind] + (f"[{two}]" if two else "") + f"{{{one}}}"
        return ("&" if self.align == "l" else "") + tex + (" &" if self.align == "r" else "")


# each arrow and its LaTeX, and the LaTeX of those that take conditions
ARROWS = {"->": r"\longrightarrow", "<-": r"\longleftarrow", "<=>": r"\rightleftharpoons",
          "<->": r"\longleftrightarrow", "<-->": r"\rightleftarrows", "=": "="}
CONDITIONS = {"->": r"\xrightarrow", "<-": r"\xleftarrow", "<=>": r"\xrightleftharpoons"}


@dataclass(frozen=True)
class Expr:
    r"""The value of a `\ce{}`: one side with no arrow, or the sides of an equation with the arrows between them."""
    source: str
    sides: tuple[tuple[Species, ...], ...]
    arrows: tuple[Arrow, ...] = field(default=())

    @property
    def species(self) -> tuple[Species, ...]:
        return tuple(x for side in self.sides for x in side)

    def tex(self, decimal: str = ".") -> str:
        """The LaTeX of the formula or the equation."""
        sides = [" + ".join(x.tex(decimal) for x in side) for side in self.sides]
        out = sides[0]
        for a, side in zip(self.arrows, sides[1:], strict=True):
            out += f" {a.tex(decimal)} {side}"
        return out.strip()


# ------------------------------------------------------------------ writing

class _Writer:
    """Joins the letters of neighbouring atoms into one \\mathrm."""

    def __init__(self):
        self.out: list[str] = []
        self.letters = ""

    def flush(self):
        if self.letters:
            self.out.append(rf"\mathrm{{{self.letters}}}")
            self.letters = ""

    def raw(self, tex: str):
        self.flush()
        self.out.append(tex)

    def done(self) -> str:
        self.flush()
        return "".join(self.out)


def _prescripts(x: Node) -> str:
    """The mass number and the atomic number before a symbol, in line at their right ends."""
    if x.mass is None or x.symbol in ("D", "T"):
        return ""
    up = f"{x.mass}{x.meta}"
    if x.z is None:
        return rf"{{}}^{{{up}}}"
    low = str(x.z)
    pad = lambda s, other: rf"\phantom{{{other[:len(other) - len(s)]}}}" if len(s) < len(other) else ""  # noqa: E731
    return rf"{{}}^{{{pad(up, low)}{up}}}_{{{pad(low, up)}{low}}}"


def _roman(n: int) -> str:
    out, k = "-" if n < 0 else "", abs(n)
    for v, s in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        out, k = out + s * (k // v), k % v
    return out or "0"


def _node_tex(w: _Writer, x: Node, decimal: str):
    if x.kind in ("bond", "prefix"):
        return w.raw(x.symbol)
    if pre := _prescripts(x):
        w.raw(pre)
    if x.kind == "group":
        inner = _Writer()
        for y in x.items:
            _node_tex(inner, y, decimal)
        w.raw(x.symbol + inner.done() + {"(": ")", "[": "]"}[x.symbol])
    elif x.kind == "name":
        w.raw(rf"\text{{{x.symbol}}}")
    elif x.symbol in ("P_i", "PP_i"):
        w.raw(rf"\mathrm{{{x.symbol[:-2]}}}_{{\mathrm{{i}}}}")
    elif x.kind == "short" and x.symbol[0] in "inst" and x.symbol not in LIGANDS:   # iPr: the i is small and raised
        w.raw(rf"{{}}^{{{x.symbol[0]}}}")
        w.letters = x.symbol[1:]
    elif x.kind == "particle" and x.symbol[0] in "\\h":
        w.raw(x.symbol.replace("_e", r"_{\mathrm{e}}"))
    elif x.over:
        w.raw(rf"\overset{{{x.oxidation:+d}}}{{\mathrm{{{x.symbol}}}}}" if x.oxidation else
              rf"\overset{{0}}{{\mathrm{{{x.symbol}}}}}")
    elif m := re.fullmatch(r"([A-Za-z]+)('+|\^\d+)", x.symbol):      # R' and R^1
        w.letters += m.group(1)
        w.raw(m.group(2) if m.group(2)[0] == "'" else f"^{{{m.group(2)[1:]}}}")
    else:
        w.letters += x.symbol
    low = f"_{{{_amount_tex(x.index, decimal)}}}" if x.index else ""
    ox = rf"^{{\mathrm{{{_roman(x.oxidation)}}}}}" if x.oxidation is not None and not x.over else ""
    if ox or low:
        w.raw(ox + low)
    sup = (x.radical.replace(".", r"\bullet ") + _amount_tex(x.sup, decimal)).strip() + ("*" if x.excited else "")
    if sup:
        w.raw(("{}" if ox or low else "") + f"^{{{sup}}}")     # the charge comes after the index, as SO4 2-


def _part_tex(p: Part, decimal: str) -> str:
    w = _Writer()
    for x in p.items:
        _node_tex(w, x, decimal)
    return w.done()


# ------------------------------------------------------------------ reading a formula

_ROMAN = {_roman(n): n for n in range(-9, 11)}
_CLOSE = {"(": ")", "[": "]", "{": "}"}
_SHORTS = [(re.compile(r"(?<=[ONSH])Ac(?!\d)|Ac(?=(?:[ONSHFI]|Cl|Br|2O)(?!\d))"), _ACETYL),
           (re.compile(r"(?<=O)Ts|Ts(?=O|Cl)"), _TOSYL),
           *((re.compile(s + r"(?![a-z])"), a) for s, a in GROUPS.items())]
_LIGAND = re.compile("(?:" + "|".join(sorted(LIGANDS, key=len, reverse=True)) + r")(?![a-z])")
_SUP = re.compile(r"\^(?:\{([^{}]*)\}|(\d*[+-]|[a-z][+-]|\.[+-]?|\*|\d+))")
_SUB = re.compile(r"_(?:\{([^{}]*)\}|(\d+|[a-z]|\\[a-z]+))")
_PARTICLE = re.compile(r"h\\nu(?![a-z])|\\bar\{?\\nu\}?(?![a-z])(?:_\{?e\}?)?|\\nu(?![a-z])(?:_\{?e\}?)?|"
                       r"\\(?:alpha|beta|gamma)(?![a-z])|[enp](?![a-zA-Z(\[])")
_PREFIX = re.compile(r"(cis|trans|fac|mer)-(?=[\[(A-Z])|\\(eta|mu|kappa)(?:([\^_])(?:\{(\d+)\}|(\d)))?-")
_BONDS = {"-": "{-}", "=": "{=}", "#": r"{\equiv}"}
_WIDE_BONDS = {"...": r"{\cdots}", "->": r"{\rightarrow}", "<-": r"{\leftarrow}", "~": r"{\sim}"}


def _group(s: str, k: int) -> int:
    """The index after the bracket that closes the one at s[k]."""
    stack = []
    for j in range(k, len(s)):
        c = s[j]
        if c in "([{":
            stack.append(_CLOSE[c])
        elif c in ")]}":
            if not stack or stack.pop() != c:
                break
            if not stack:
                return j + 1
    raise FormulaError(f"the bracket {s[k]} of {s} does not close")


class _Reader:
    """Reads one formula with no spaces, no coefficient and no state."""

    def __init__(self, s: str):
        self.s, self.k = s, 0

    def fail(self, msg: str):
        raise FormulaError(f"{self.s}: {msg}")

    def take(self, rx: re.Pattern) -> re.Match | None:
        m = rx.match(self.s, self.k)
        if m:
            self.k = m.end()
        return m

    @property
    def rest(self) -> str:
        return self.s[self.k:]

    def parts(self) -> tuple[Part, ...]:
        out, count, index = [], ONE, ""
        while True:
            items = self.items("")
            if not items:
                self.fail("a formula is missing" + (" beside the dot" if out or self.rest else ""))
            out.append(Part(count, index, items))
            if not self.rest:
                return tuple(out)
            self.take(re.compile(r"\\cdot(?![a-z])|[.*·]"))      # the dot of a hydrate
            m = self.take(re.compile(rf"{_NUMBER}(?:/\d+)?|\([^()]*\)(?=[A-Z])|[a-z](?=[A-Z])"))
            count, index = (amount(m.group(0)), m.group(0)) if m else (ONE, "")

    def items(self, close: str) -> tuple[Node, ...]:
        """The pieces up to `close`, or up to the end or the dot of a hydrate when `close` is empty."""
        out: list[Node] = []
        while True:
            c = self.rest[:1]
            if c == close or (not close and (c in ".*·" or re.match(r"\\cdot(?![a-z])", self.rest))):
                return tuple(out)
            if self.rest.startswith("{}"):
                self.k += 2
            elif c in "-=#" and c:
                self.k += 1
                nxt = self.rest[:1]
                if c == "-" and nxt in ("", close, ".", "*", "·", "]", ")") and not (out and out[0].kind == "bond"):
                    self.sign(out, c)
                elif nxt == "-" or not nxt:
                    self.fail(f"nothing follows the bond {c}")
                else:
                    out.append(Node("bond", _BONDS[c]))
            elif c == "+":
                self.k += 1
                if self.rest[:1] not in ("", close, ".", "*", "·"):
                    self.fail("put a space on both sides of the + between two formulas, and write a charge inside a "
                              "formula as ^+")
                self.sign(out, c)
            elif not out and (m := self.take(re.compile(r"\^(?:\.|\{\.\})"))):      # the radical ^.OH
                out.append(Node("prefix", r"{}^{\bullet}"))
            elif not out and (m := self.take(re.compile(r"\^(?:\{([+-])\}|([+-]))(?=[A-Z])"))):     # ^+H3NCH2COO^-
                c = m.group(1) or m.group(2)
                out.append(Node("prefix", f"{{}}^{{{c}}}", charge=ONE if c == "+" else -ONE, sup=c))
            elif m := self.take(re.compile(r"\\bond\{([^{}]*)\}")):
                if m.group(1) not in _WIDE_BONDS and m.group(1) not in _BONDS:
                    self.fail(f"{m.group(0)} is no bond: write one of {', '.join([*_BONDS, *_WIDE_BONDS])}")
                out.append(Node("bond", (_BONDS | _WIDE_BONDS)[m.group(1)]))
            elif not (m := _PARTICLE.match(self.s, self.k)) and (m := self.take(_PREFIX)):
                sup = f"{m.group(3)}{{{m.group(4) or m.group(5)}}}" if m.group(3) else ""
                out.append(Node("prefix", rf"\textit{{{m.group(1)}}}\text{{-}}" if m.group(1) else
                                rf"\{m.group(2)}{sup}\text{{-}}"))
            else:
                out.append(self.piece(out))

    def sign(self, out: list[Node], c: str):
        """A sign at the end of a formula or of a group: the charge of the last piece."""
        if not out or out[-1].kind in ("bond", "prefix"):
            self.fail(f"the sign {c} stands after no symbol")
        x = out[-1]
        if x.charge:
            self.fail("the formula has two charges in one place")
        if len(out) == 1 and x.kind == "element" and x.index and x.mass is None and x.symbol not in _POLYATOMIC:
            self.fail(f"write {x.symbol}^{x.index}{c} for the ion with the charge {x.index}{c}, or "
                      f"{x.symbol}{x.index}^{c} for {x.index} atoms with the charge 1{c}")
        out[-1] = replace(x, charge=amount("1") if c == "+" else -ONE, sup=c)

    def prescript(self) -> tuple[int | None, str, int | None]:
        """The mass number, its m, and the atomic number before a symbol, in either order."""
        start, mass, meta, z = self.k, None, "", None
        for _ in range(2):
            if mass is None and (m := self.take(re.compile(r"\^(?:\{(\d+)(m?)\}|(\d+))"))):
                mass, meta = int(m.group(1) or m.group(3)), m.group(2) or ""
            elif z is None and (m := self.take(re.compile(r"_(?:\{(-?\d+)\}|(\d+))"))):
                z = int(m.group(1) or m.group(2))
        if self.k > start and (mass is None or not re.match(r"[A-Za-z\\]", self.rest)):
            got = self.s[start:self.k]
            self.fail(f"{got} is neither a charge, as ^2+ or ^2-, nor a mass number before a symbol, as ^{{14}}C"
                      if got[:1] == "^" or got[:1] == "_" and mass is None else f"{got} stands before no symbol")
        return mass, meta, z

    def piece(self, before: list[Node]) -> Node:
        """An atom, a short name, a name, a particle or a group, with its index and its charge."""
        mass, meta, z = self.prescript()
        rest, over = self.rest, None
        if m := self.take(re.compile(r"\\overset\{([+-]?\d+|0)\}\{([A-Z][a-z]?)\}")):
            over = int(m.group(1))
            if m.group(2) not in NUMBER:
                self.fail(f"{m.group(2)} is not the symbol of an element")
            x = Node("element", m.group(2), oxidation=over, over=True)
        elif m := self.take(re.compile(r"\\text\{([^{}]*)\}")):
            if not m.group(1).strip():
                self.fail("the \\text{} is empty")
            x = Node("name", m.group(1))
        elif rest[:1] in ("(", "["):
            self.k += 1
            items = self.items(_CLOSE[rest[0]])
            if not self.rest:
                self.fail(f"the bracket {rest[0]} does not close")
            self.k += 1
            if not items:
                self.fail("a pair of brackets is empty")
            x = Node("group", rest[0], items)
        elif not before and (m := self.take(_PARTICLE)):
            sym = m.group(0)
            if "nu" in sym and sym[0] != "h":
                sym = (r"\bar{\nu}" if "bar" in sym else r"\nu") + (r"_e" if "_" in sym else "")
            a, q = PARTICLES[sym]
            low = (q, 1) if sym in ("e", r"\beta") else (q,)       # 1 for a positron
            if (mass is not None and mass != a) or (z is not None and z not in low):
                self.fail(f"the numbers before {sym} are {a} and {q}")
            return self.suffix(Node("particle", sym, mass=mass, z=z))
        else:
            x = self.symbol()
        if mass is not None:
            if x.kind != "element":
                self.fail(f"a mass number stands before the symbol of an element, not before {x.symbol}")
            if z is not None and NUMBER[x.symbol] != z:
                self.fail(f"the atomic number of {x.symbol} is {NUMBER[x.symbol]}, not {z}")
            if mass < NUMBER[x.symbol]:
                self.fail(f"the mass number of {x.symbol} is at least {NUMBER[x.symbol]}, not {mass}")
            x = replace(x, mass=mass, meta=meta, z=z)
        return self.suffix(x)

    def symbol(self) -> Node:
        """The symbol of an element, a short name or a general symbol at this place."""
        rest = self.rest
        if m := self.take(re.compile(r"(P{1,2})_(?:i|\{i\})")):     # the phosphate and the diphosphate of biochemistry
            return Node("generic", m.group(1) + "_i")
        for rx, atoms in _SHORTS:
            if m := self.take(rx):
                return Node("short", m.group(0), atoms=tuple(atoms.items()))
        if m := self.take(_LIGAND):
            return Node("short", m.group(0), atoms=tuple(LIGANDS[m.group(0)].items()))
        two, one = rest[:2], rest[:1]
        if len(two) == 2 and two[1].islower():
            if two in NUMBER:
                self.k += 2
                return Node("element", two)
            if two in GENERIC and two != "LG":
                self.k += 2
                return self.primes(two)
            if one.isupper():
                x = one if one in NUMBER or one in GENERIC else ""
                self.fail(f"{two} is not the symbol of an element" + (
                    f": write {x}_{two[1]} when {two[1]} is an index, or \\text{{...}} for a name" if x else ""))
        if rest.startswith("LG"):
            self.k += 2
            return self.primes("LG")
        if one in NUMBER:
            self.k += 1
            return Node("element", one)
        if one in ("D", "T"):
            self.k += 1
            return Node("element", one, mass=2 if one == "D" else 3)
        if one in GENERIC:
            self.k += 1
            return self.primes(one)
        if one.isdigit():
            self.fail(f"the number {re.match(_NUMBER, rest).group(0)} stands after no symbol")
        if one and one in ")]}":
            self.fail(f"the bracket {one} closes nothing")
        if one == "\\":
            word = re.match(r"\\[A-Za-z]*", rest).group(0)
            self.fail(f"{word} is not a part of a formula; write words in \\text{{...}}")
        self.fail(f"{one or 'the end'} is not a part of a formula" + (
            "; write _" + one + " for an index and \\text{...} for a name" if one.islower() else ""))

    def primes(self, sym: str) -> Node:
        """A general symbol with its primes or its number: R', R'' or R^1."""
        m = self.take(re.compile(r"'+")) or self.take(re.compile(r"\^(?:\{(\d)\}|(\d))(?![+-])"))
        if not m:
            return Node("generic", sym)
        return Node("generic", sym + (m.group(0) if m.group(0)[0] == "'" else f"^{m.group(1) or m.group(2)}"))

    def suffix(self, x: Node) -> Node:
        """The index, the oxidation number, the charge and the marks after a piece."""
        while True:
            m = self.take(re.compile(r"\d+")) or self.take(_SUB)
            if m:
                if x.index:
                    self.fail(f"{x.symbol} has two indexes")
                index = m.group(0) if m.group(0)[0] != "_" else m.group(1) or m.group(2) or ""
                x = replace(x, count=amount(index), index=index)
                if not x.count:
                    self.fail(f"the index of {x.symbol} is zero")
                continue
            m = _SUP.match(self.s, self.k)
            if not m:
                return x
            body = (m.group(1) if m.group(1) is not None else m.group(2)).replace(" ", "")
            if re.fullmatch(r"\d+m?", body) and not (body == "0" and not re.match(r"[A-Za-z_]", self.s[m.end():])):
                return x                # the mass number of the next symbol, or a fault that prescript() gives
            self.k = m.end()
            x = self.superscript(x, body)

    def superscript(self, x: Node, body: str) -> Node:
        """`x` with the oxidation number, the radical or the charge of a superscript."""
        if body in ("+", "-") and self.s[self.k - 1] != "}" and self.rest[:1].isdigit():
            n = re.match(r"\d+", self.rest).group(0)
            self.fail(f"write the charge as ^{n}{body}, with the number first")
        if body in _ROMAN:
            if x.oxidation is not None:
                self.fail(f"{x.symbol} has two oxidation numbers")
            if x.kind != "element":
                self.fail(f"an oxidation number belongs to an element, not to {x.symbol}")
            return replace(x, oxidation=_ROMAN[body])
        if m := re.fullmatch(r"([+-])(\d+)", body):
            self.fail(f"write the charge as ^{m.group(2)}{m.group(1)}, with the number first")
        m = re.fullmatch(r"\(?(\d?\.)?\)?(.*?)(\.?)(\*?)", body)
        rad, sup, late, star = m.group(1) or "", m.group(2), m.group(3), m.group(4)
        out = replace(x, radical=rad or late or x.radical, excited=bool(star) or x.excited)
        if sup:
            if x.sup:
                self.fail("the formula has two charges in one place")
            if sup[-1] not in "+-":
                self.fail(f"^{{{body}}} is no charge: write ^2+, ^2- or ^{{n+}}")
            size = ONE if sup in "+-" else amount(sup[:-1])
            if re.fullmatch(r"0|1", sup[:-1]):
                self.fail(f"write the charge as ^{sup[-1]}")
            out = replace(out, charge=size if sup[-1] == "+" else -size, sup=sup)
        elif not (rad or late or star):
            self.fail("the superscript is empty")
        return out


def _aryl(parts: tuple[Part, ...]) -> tuple[Part, ...]:
    """Ar beside the other atoms of an organic formula is an aryl group and not argon, as in ArNO2 and ArH."""
    nodes = [x for p in parts for x, _ in _walk(p.items)]
    if not any(x.symbol == "Ar" and x.mass is None for x in nodes) or len(nodes) == 1:
        return parts
    others = {x.symbol for x in nodes} - {"Ar"}
    if not others or "F" in others and others <= {"H", "F"} or others == {"H"} and any(x.charge for x in nodes):
        return parts

    def fix(items):
        return tuple(replace(x, items=fix(x.items)) if x.items else
                     replace(x, kind="generic") if x.symbol == "Ar" and x.mass is None else x for x in items)
    return tuple(replace(p, items=fix(p.items)) for p in parts)


# ------------------------------------------------------------------ reading an equation

_STATE = re.compile(r"\((" + "|".join(STATES) + r")(?:,\s*((?:\\text\{[^{}]*\}|\\[a-z]+|[^(){}\\])+))?\)$|"
                    r"\((\\text\{[^{}]*\})\)$")
_OPEN_DOT = re.compile(rf"(?:[.*·]|\\cdot)(?:{_NUMBER}(?:/\d+)?|[a-z])?$")
_FACTOR = re.compile(rf"\?|\([-+/\d\sa-z]*\)/\d+|\([-+/\d\sa-z]*\)(?=[A-Z\[(^\\]|$)|{_NUMBER}/\d+|"
                     rf"(?:{_NUMBER})?[a-z]/\d+|"
                     rf"(?:{_NUMBER})?[a-z](?=[A-Z\[(]|$)|{_NUMBER}")
_ARROW = re.compile(r"<=>>|<<=>|<=>|<-->|<->|->|<-")
_RAW = re.compile(r"(?:\\Delta|h\\nu|\\(?:qty|unit)\{[^{}]*\}(?:\{(?:[^{}]|\{[^{}]*\})*\})?|"
                  r"\\const(?:\[[^\]]*\])?\{[^{}]*\}|\\text\{[^{}]*\}|"
                  r"[kK]_(?:[a-z]|\d+|\{-?[\da-z]+\}|\{?\\mathrm\{[a-z]+\}\}?))$")
_ENERGY = re.compile(r"\\qty\{[^{}]*\}\{\s*[kM]?J\s*\}$")


def _words(s: str) -> list[str]:
    """The words of a text: split at the spaces that no bracket holds."""
    out, cur, k = [], "", 0
    while k < len(s):
        if s[k] in "([{":
            j = _group(s, k)
            cur, k = cur + s[k:j], j
            continue
        if s[k].isspace():
            out, cur = out + [cur] if cur else out, ""
        else:
            cur += s[k]
        k += 1
    return out + [cur] if cur else out


def _species(words: list[str]) -> Species:
    """A formula from its words: the coefficient, the formula, the state and the mark."""
    if len(words) == 1 and _ENERGY.match(words[0]):
        return Species((), words[0], energy=words[0])
    mark, factor = "", ""
    if len(words) > 1 and words[-1] in ("^", "v", r"\uparrow", r"\downarrow"):
        mark = "up" if words[-1] in ("^", r"\uparrow") else "down"
        words = words[:-1]
    if m := re.fullmatch(rf"({_NUMBER})([np])", words[0]):       # 3n is three neutrons
        words = [m.group(1), m.group(2), *words[1:]]
    m = _FACTOR.match(words[0])
    if m and (m.end() < len(words[0]) or len(words) > 1) and not re.match(r"[a-z]?(?:Pr|Bu)(?![a-z])", words[0]):
        factor = m.group(0)
        words = [words[0][m.end():], *words[1:]] if m.end() < len(words[0]) else words[1:]
    text, state, form = words[0], "", ""
    for w in words[1:]:
        if w in (".", "*", "·", r"\cdot") or _OPEN_DOT.search(text) or _STATE.fullmatch(w):
            text += w
        else:
            raise FormulaError(f"put a + or an arrow between {text} and {w}")
    source = text
    if m := _STATE.search(text):
        if m.start():
            text, state, form = text[:m.start()], m.group(1) or "", (m.group(2) or m.group(3) or "").strip()
    elif (m := re.search(r"\(([a-z][^()]*)\)$", text)) and m.start() and not _LIGAND.fullmatch(m.group(1)):
        raise FormulaError(f"{text}: ({m.group(1)}) is no state: write one of {', '.join(STATES)}, or "
                           f"(\\text{{{m.group(1)}}}) for a word")
    if re.search(r"[A-Za-z]", re.sub(r"\\[A-Za-z]+(\{[^{}]*\})?", "", form)) and len(form) > 1:
        raise FormulaError(f"{source}: write the words after the state in \\text{{...}}")
    parts = _aryl(_Reader(text).parts())
    if state and any(x.kind == "particle" for x in parts[0].items) and state != "aq":
        raise FormulaError(f"{source}: a particle has no state")
    return Species(parts, source, amount(factor) if factor not in ("", "?") else ONE, factor, state, form, mark)


def _condition(text: str) -> tuple[tuple[Species | str, ...], ...]:
    """The conditions over or under an arrow: items with commas between them. An item is words of formulas, \\text,
    \\qty, \\Delta, h\\nu and rate constants."""
    items, cur, k = [], "", 0
    while k <= len(text):
        if k == len(text) or text[k] == ",":
            items, cur, k = [*items, cur.strip()], "", k + 1
        elif text[k] in "([{":
            j = _group(text, k)
            cur, k = cur + text[k:j], j
        else:
            cur, k = cur + text[k], k + 1
    out = []
    for item in items:
        got: list[Species | str] = []
        words = _words(item)
        if not words:
            raise FormulaError(f"a condition of [{text}] is empty")
        while words:
            w = words.pop(0)
            if _RAW.match(w):
                got.append(w)
            elif w in "+-" and words:
                words[0] = w + words[0]
            elif (m := _FACTOR.fullmatch(w)) and words:
                got.append(_species([m.group(0), words.pop(0)]))
            else:
                sign = w[0] if w[0] in "+-" and len(w) > 1 else ""
                try:
                    got += [*([f"{{{sign}}}"] if sign else []), _species([w[len(sign):]])]
                except FormulaError as e:
                    raise FormulaError(f"the condition {item}: {e}; write words in \\text{{...}} and a quantity in "
                                       "\\qty{100}{°C}") from None
        out.append(tuple(got))
    return tuple(out)


def _schematic(sides: list[list[Species]]) -> tuple[tuple[Species, ...], ...]:
    """The sides of an equation. When each species is made of letters for general substances, as in A + B -> C + D and
    E + S <=> ES -> E + P, C is no carbon and D no deuterium: each letter is a substance with no known atoms."""
    every = [x for side in sides for x in side]
    plain = all(re.fullmatch(r"(?:[A-EILMP-SXYZ]\d*)+(?:\^\{?\*\}?)?", x.source) for x in every)
    if not plain or not any(x.source.rstrip("^*") in {*GENERIC, "D"} for x in every):
        return tuple(tuple(x) for x in sides)

    def letters(x: Species) -> Species:
        items = tuple(replace(n, kind="letter", mass=None) for n in x.parts[0].items)
        return replace(x, parts=(replace(x.parts[0], items=items),))
    return tuple(tuple(letters(x) for x in side) for side in sides)


@functools.lru_cache(maxsize=4096)
def parse(source: str) -> Expr:
    r"""The value of the text of a `\ce{}`: a formula, a sum of formulas, or an equation with one arrow or more."""
    s, k = " ".join(source.split()), 0
    if not s:
        raise FormulaError("the formula is empty")
    if "$" in s:
        raise FormulaError(f"{s}: a formula has no $")
    plain = re.sub(r"\\text\{[^{}]*\}", "", s)
    if re.search("[→⟶⇌⇄↔⟷←]", plain):
        raise FormulaError(f"{s}: write an arrow as ->, <=>, <-, <-> or <-->")
    if re.search("[₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]", plain):
        raise FormulaError(f"{s}: write an index as H2O and a charge as ^2-, not with small characters of Unicode")
    tokens: list[str | Arrow] = []
    cur = ""
    while k < len(s):
        if m := _ARROW.match(s, k):
            kind, k, start = m.group(0), m.end(), k
            if kind not in ARROWS:
                raise FormulaError(f"write <=> for {kind}, and say in words which side has more")
            got = []
            while s[k:k + 1] == "[" and len(got) < 2:
                j = _group(s, k)
                got.append(s[k + 1:j - 1].strip())
                k = j
            if got and kind not in CONDITIONS:
                raise FormulaError(f"the arrow {kind} takes no conditions")
            above, below = (_condition(x) if x else () for x in (*got, "", "")[:2])
            tokens += [*_words(cur), Arrow(kind, above, below, s[start:k])]
            cur = ""
        elif s[k] in "([{":
            j = _group(s, k)
            cur, k = cur + s[k:j], j
        elif s[k] in ")]}":
            raise FormulaError(f"{s}: the bracket {s[k]} closes nothing")
        else:
            cur, k = cur + s[k], k + 1
    tokens += _words(cur)
    sides: list[list[Species]] = [[]]
    arrows: list[Arrow] = []
    words: list[str] = []
    tokens = [Arrow("=", source="=") if t == "=" else t for t in tokens]

    def close(what: str):
        if not words:
            raise FormulaError(f"{s}: a formula is missing {what}")
        sides[-1].append(_species(words))
        words.clear()

    align = ""
    for t in tokens:
        if t == "&":
            if align or any(a.align for a in arrows):
                raise FormulaError(f"{s}: an equation has one &")
            if arrows and not words and not sides[-1]:
                arrows[-1] = replace(arrows[-1], align="r")
            else:
                align = "l"
        elif isinstance(t, Arrow):
            close("before the arrow")
            arrows.append(replace(t, align=align))
            align = ""
            sides.append([])
        elif t == "+":
            close("before a +")
        elif align:
            raise FormulaError(f"{s}: write the & before or after the arrow")
        else:
            words.append(t)
    if align:
        raise FormulaError(f"{s}: write the & before or after the arrow")
    close("at the end" if len(s) > 1 else "")
    return Expr(s, _schematic(sides) if arrows else tuple(tuple(x) for x in sides), tuple(arrows))


# ------------------------------------------------------------------ what other modules ask

def formula(source: str) -> Species:
    """The one formula of a text, with no coefficient."""
    got = parse(source)
    if got.arrows or len(got.species) != 1 or got.species[0].factor or got.species[0].energy:
        raise FormulaError(f"{source} is not one formula with no coefficient")
    return got.species[0]


def _of(f: str | Species) -> Species:
    return formula(f) if isinstance(f, str) else f


def _number(x: Amount, f: Species) -> Fraction:
    if x.number is None:
        raise FormulaError(f"{f.source} has an index with a letter")
    return x.number


def composition(f: str | Species) -> dict[str, Fraction]:
    """The atoms of one formula unit, by the symbol of the element. FormulaError for a formula with a letter as index
    (Species.atoms takes it) or with a name."""
    x = _of(f)
    return {s: _number(n, x) for s, n in x.atoms().items()}


def charge(f: str | Species) -> int:
    """The charge number of a formula."""
    x = _of(f)
    q = _number(x.charge, x)
    if q.denominator != 1:
        raise FormulaError(f"the charge of {x.source} is {q}, not a whole number")
    return int(q)


def hill(f: str | Species) -> str:
    """The formula in the order of Hill: carbon, hydrogen, then the others by letter; by letter with no carbon."""
    def index(n: Fraction) -> str:
        d = Decimal(n.numerator) / n.denominator
        return "" if n == 1 else str(d if Fraction(d) == n else n)

    got = composition(f)
    first = [s for s in ("C", "H") if s in got] if "C" in got else []
    return "".join(s + index(got[s]) for s in [*first, *sorted(set(got) - set(first))])


def atomic_weight(symbol: str) -> Weight:
    """The standard atomic weight of an element. FormulaError for an element with none, as technetium."""
    if symbol not in NUMBER:
        raise FormulaError(f"{symbol} is not the symbol of an element")
    if symbol not in _WEIGHTS:
        raise FormulaError(f"{NAMES[symbol]} has no standard atomic weight")
    return _WEIGHTS[symbol]


def _masses(f: str | Species, pick) -> Decimal:
    x = _of(f)
    if label := next((n for n, _ in x.nodes if n.mass is not None), None):
        raise FormulaError(f"{x.source} has the nuclide {_symbol(label)}-{label.mass}, and the table has elements only")
    if general := next((n.symbol for n, _ in x.nodes if n.kind == "generic"), None):
        raise FormulaError(f"{x.source} has the general symbol {general}, which has no mass")
    return sum((pick(atomic_weight(s)) * n.numerator / n.denominator for s, n in composition(x).items()), Decimal(0))


def molar_mass(f: str | Species) -> Decimal:
    """The molar mass of a formula in g/mol, from the abridged standard atomic weights. The mass of the electrons that
    an ion gained or lost is not counted. FormulaError for a nuclide, a general symbol or a name."""
    return _masses(f, lambda w: w.abridged)


def mass_range(f: str | Species) -> tuple[Decimal, Decimal]:
    """The least and the greatest molar mass, in g/mol, that the standard atomic weights allow for normal materials."""
    return _masses(f, lambda w: w.low), _masses(f, lambda w: w.high)


# ------------------------------------------------------------------ \ce{} in Markdown

_CE = re.compile(r"\\ce(?![A-Za-z])")


@dataclass(frozen=True)
class Use:
    r"""A `\ce{}` of a Markdown text. `source` is None when no pair of braces follows."""
    start: int
    end: int
    source: str | None


def uses(text: str) -> list[Use]:
    r"""Each `\ce{}` of a text, code left out."""
    from ..constants import segments
    out, at = [], 0
    for code, part in segments(text):
        k = 0
        while not code and (m := _CE.search(part, k)):
            k = m.end()
            src = None
            if part[k:k + 1] == "{":
                try:
                    j = _group(part, k)
                except FormulaError:
                    j = k
                if j > k and "\n\n" not in part[k:j]:
                    src, k = part[k + 1:j - 1], j
            out.append(Use(at + m.start(), at + k, src))
        at += len(part)
    return out


_MATH = re.compile(r"\$\$.*?\$\$|(?<![\\$])\$[^$\n]+\$", re.S)


def expand(md: str, lang: str = "en") -> str:
    r"""Write each `\ce{}` of the Markdown `md` as LaTeX: in the mathematics as it is, in the prose between dollars.
    Code keeps its text. A `\ce{}` that does not parse stays as it is (the check gives its fault). It runs before
    constants.expand, which writes the \qty{} over an arrow."""
    if "\\ce" not in md:
        return md
    from ..constants import decimal_of
    dec = decimal_of(lang)
    math = [m.span() for m in _MATH.finditer(md)]
    out, pos = [], 0
    for u in uses(md):
        out.append(md[pos:u.start])
        pos = u.end
        try:
            tex = parse(u.source).tex(dec) if u.source is not None else None
        except FormulaError:
            tex = None
        inside = any(a < u.start < b for a, b in math)
        out.append(md[u.start:u.end] if tex is None else tex if inside else f"${tex}$")
    return "".join([*out, md[pos:]])
