r"""Oxidation numbers: the numbers that the rules give, and the check of the numbers that a text states.

    numbers(formula.formula("K2Cr2O7"))              {"Cr": 6, "K": 1, "O": -2}
    fault(formula.formula(r"\overset{+6}{Mn}O4^-"))  "Mn has the oxidation number +7 in \ce{...}, not +6"

The rules are those of the first courses: an atom of an element alone has its charge, fluorine has -1, the metals of the
groups 1 and 2 have +1 and +2, hydrogen +1 (-1 in hydrides), oxygen -2, a halide -1, a sulfide -2, and the sum is the
charge. A known ion or ligand in the formula, as NO3^-, CN^- or NH3, is taken apart on its own, so Fe(NO3)3 has an
answer. When the rules leave two elements open, or give a state that no compound of the element has, there is no answer,
and the check says nothing. The answer for some atoms of an element is their mean: 8/3 for the iron of Fe3O4.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from fractions import Fraction

from .formula import LIGAND_CHARGE, LIGANDS, NUMBER, Node, Species, _charge

# ------------------------------------------------------------------ the data


def _states() -> dict[str, tuple[int, ...]]:
    out = {}
    for ln in open(os.path.join(os.path.dirname(__file__), "oxidation_states.txt"), encoding="utf-8"):
        if ln.strip() and not ln.startswith("#"):
            sym, states = ln.split("|")
            out[sym.strip()] = tuple(sorted({0, *(int(x.rstrip("*")) for x in states.split())}))
    return out


STATES = _states()              # each element: the oxidation states that are known, with 0
_ONE, _TWO = ("Li", "Na", "K", "Rb", "Cs", "Fr"), ("Be", "Mg", "Ca", "Sr", "Ba", "Ra")
_FIXED = {"F": -1, **dict.fromkeys(_ONE, 1), **dict.fromkeys(_TWO, 2), "Al": 3, "Sc": 3, "Y": 3, "La": 3, "Zn": 2,
          "Cd": 2, "Ag": 1}
_USUAL = {"O": -2, "Cl": -1, "Br": -1, "I": -1, "N": -3, "S": -2}      # in this order, after F, the metals and H
_HALOGENS = {"F", "Cl", "Br", "I"}
_NONMETALS = {"H", "C", "N", "O", "P", "S", "Se", "Te", "As", "At", "He", "Ne", "Ar", "Kr", "Xe", "Rn", *_HALOGENS}
_METALLOIDS = {"B", "Si", "Ge"}                                        # less electronegative than hydrogen
_METALS = set(NUMBER) - _NONMETALS - _METALLOIDS - {"Sb", "D", "T"}
# Ions and ligands that keep their charge in a formula. The longest that fits is taken.
_IONS = {"NH4": 1, "NO3": -1, "NO2": -1, "ONO": -1, "SO4": -2, "SO3": -2, "S2O3": -2, "CO3": -2, "PO4": -3,
         "ClO4": -1, "ClO3": -1, "C2O4": -2, "CrO4": -2, "MnO4": -1, "CN": -1, "NC": -1, "SCN": -1, "NCS": -1,
         "OCN": -1, "NCO": -1, "BF4": -1, "PF6": -1, "SiF6": -2, "BH4": -1, "CH3COO": -1, "CH3CO2": -1, "C2H3O2": -1,
         "HCOO": -1, "NH3": 0, "NH2": -1}
_BRACKETS = {"CO": 0, "C2H4": 0, "N3": -1, "N2": 0}                    # only when they stand alone in brackets


def _spell(items: list[Node]) -> tuple[tuple[str, Fraction], ...]:
    return tuple((x.symbol, x.count.number) for x in items)


def _table(names: dict[str, int]) -> dict[tuple, int]:
    from .formula import formula
    return {_spell(formula(k).parts[0].items): q for k, q in names.items()}


_RUNS: dict[tuple, int] = {}
_ALONE: dict[tuple, int] = {}


# ------------------------------------------------------------------ the pieces of a formula

Leaf = tuple[Node, Fraction]


class _Unknown(ValueError):
    """The rules give no answer."""


def _plain(items: tuple[Node, ...]) -> list[Node]:
    """The atoms and the groups, with no bonds and no prefixes."""
    out = [x for x in items if x.kind not in ("bond", "prefix")]
    if any(x.kind not in ("element", "group", "short") or x.count.number is None for x in out):
        raise _Unknown
    return out


def _pieces(items: tuple[Node, ...], n: Fraction, ions: bool) -> Iterator[tuple[list[Leaf], int | None]]:
    """The pieces of a formula: the leaves and the charge of each ion or ligand, and each other leaf with None."""
    if not _RUNS:
        _RUNS.update(_table(_IONS))
        _ALONE.update(_table(_BRACKETS))
    todo, k = _plain(items), 0
    while k < len(todo):
        x = todo[k]
        inner = _plain(x.items) if x.kind == "group" else []
        if x.kind == "group" and _spell(inner) in _ALONE:
            for _ in range(int(n * x.count.number)):
                yield [(y, y.count.number) for y in inner], _ALONE[_spell(inner)]
        elif x.kind == "group":
            if _spell(inner) in {(("N", 1), ("O", 1)), (("O", 2),)}:       # a nitrosyl, a peroxide or a superoxide
                raise _Unknown
            yield from _pieces(x.items, n * x.count.number, ions)
        elif x.kind == "short":
            if x.symbol not in LIGANDS:
                raise _Unknown
            yield [], int(LIGAND_CHARGE.get(x.symbol, 0) * n * x.count.number)
        else:
            size = next((m for m in range(min(5, len(todo) - k), 1, -1)
                         if ions and all(y.kind == "element" for y in todo[k:k + m]) and
                         _spell(todo[k:k + m]) in _RUNS), 0)
            if size:
                for _ in range(int(n)):
                    yield [(y, y.count.number) for y in todo[k:k + size]], _RUNS[_spell(todo[k:k + size])]
                k += size
                continue
            yield [(x, n * x.count.number)], None
        k += 1


# ------------------------------------------------------------------ the rules

def _hydrogen(symbols: set[str], first: str) -> int:
    """+1, or -1 in a hydride: with metals and metalloids alone, or with halogens beside a metalloid."""
    others = symbols - {"H"}
    if others <= _METALS | _METALLOIDS or others & _METALLOIDS and others <= _HALOGENS | _METALLOIDS:
        return -1
    if first != "H" and others & _METALS - {*_ONE, *_TWO} and others <= _METALS | _HALOGENS:
        return -1
    return 1


def _assign(counts: dict[str, Fraction], charge: Fraction, first: str) -> dict[str, Fraction]:
    """The oxidation number of each element of a piece, from the rules and the charge."""
    symbols = set(counts)
    if len(counts) == 1:
        return {s: charge / n for s, n in counts.items()}
    order = [s for s in (*_FIXED, "H", *_USUAL) if s in counts]
    order += [s for s in counts if s not in order]
    if len([s for s in order if s not in _FIXED and s != "H" and s not in _USUAL]) > 1:
        raise _Unknown                                                  # FeCr2O4
    if "N" in symbols and symbols & {"Cl", "Br", "I"} and "O" not in symbols and order[-1] == "N" or \
            {"C", "O"} < symbols and symbols & {"N", "S"} or \
            counts.get("S") == 2 and symbols & {"Fe", "Co", "Ni", "Mn"} and len(symbols) == 2 or \
            "Tl" in symbols and "I" in symbols:
        raise _Unknown                                                  # NCl3, amino acids, FeS2, TlI3
    out, left = {}, charge
    for s in order[:-1]:
        out[s] = Fraction(_FIXED.get(s, _hydrogen(symbols, first) if s == "H" else _USUAL.get(s, 0)))
        left -= out[s] * counts[s]
    out[order[-1]] = left / counts[order[-1]]
    return out


def _count(leaves: list[Leaf]) -> dict[str, Fraction]:
    out: dict[str, Fraction] = {}
    for x, n in leaves:
        s = "H" if x.symbol in ("D", "T") else x.symbol
        out[s] = out.get(s, Fraction(0)) + n
    return out


def _solve(items: tuple[Node, ...], ions: bool) -> list[tuple[list[Leaf], dict[str, Fraction]]]:
    """The leaves of each piece, with the oxidation numbers of its elements."""
    charge = _charge(items).number
    if charge is None:
        raise _Unknown
    out, rest = [], []
    for leaves, q in _pieces(items, Fraction(1), ions):
        if q is None:
            rest += leaves
            continue
        charge -= q
        if leaves:
            out.append((leaves, _assign(_count(leaves), Fraction(q), leaves[0][0].symbol)))
    if rest:
        counts, first = _count(rest), rest[0][0].symbol
        if first == "H" and charge != _charge(items).number and set(counts) - {"H"} <= _METALS and len(counts) == 2:
            charge -= counts.pop("H")                                   # the acid H4[Fe(CN)6]
            out.append((rest[:1], {"H": Fraction(1)}))
            rest = rest[1:]
        elif first == "H" and out and set(counts) - {"H"} <= _METALS and len(counts) == 2:
            raise _Unknown                                              # the hydride HCo(CO)4
        out.append((rest, _assign(counts, charge, first)))
    elif charge:
        raise _Unknown
    for _, got in out:
        for s, v in got.items():
            if not STATES[s][0] <= v <= STATES[s][-1] or s == "O" and v > Fraction(-1, 3) and len(got) > 1 and \
                    "F" not in got:
                raise _Unknown
    return out


def _pieces_of(items: tuple[Node, ...]) -> list[tuple[list[Leaf], dict[str, Fraction]]] | None:
    """The pieces of a part with their numbers. When the ions do not fit, as for the NO3 of N2O5, the rules see the
    formula as a whole."""
    for ions in (True, False):
        try:
            return _solve(items, ions)
        except _Unknown:
            continue
    return None


def numbers(s: Species) -> dict[str, Fraction] | None:
    """The oxidation number of each element of a formula, the mean when its atoms differ, or None with no answer."""
    total: dict[str, Fraction] = {}
    count: dict[str, Fraction] = {}
    for p in s.parts:
        got = _pieces_of(p.items)
        if got is None or p.count.number is None:
            return None
        for leaves, each in got:
            for sym, n in _count(leaves).items():
                total[sym] = total.get(sym, Fraction(0)) + each[sym] * n * p.count.number
                count[sym] = count.get(sym, Fraction(0)) + n * p.count.number
    return {sym: total[sym] / count[sym] for sym in sorted(total)}


# ------------------------------------------------------------------ the numbers that a text states

def _signed(x: Fraction) -> str:
    return f"+{x}" if x > 0 else str(x)


def _leaves(items: tuple[Node, ...], n: Fraction = Fraction(1)) -> Iterator[Leaf]:
    for x in items:
        if x.kind == "group":
            yield from _leaves(x.items, n * (x.count.number or 0))
        elif x.kind == "element":
            yield x, n * (x.count.number or 0)


def _mean(leaves: list[Leaf], sym: str) -> Fraction | None:
    """The mean of the numbers stated for an element, or None when one of its atoms has none."""
    mine = [(x, n) for x, n in leaves if x.symbol == sym]
    if not mine or any(x.oxidation is None for x, _ in mine):
        return None
    return Fraction(sum(x.oxidation * n for x, n in mine)) / sum(n for _, n in mine)


def fault(s: Species) -> str | None:
    """Why the oxidation numbers of a formula are wrong, or None."""
    for p in s.parts:
        leaves = [(x, n) for x, n in _leaves(p.items) if n]
        said = [x for x, _ in leaves if x.oxidation is not None]
        if not said:
            continue
        for x in said:
            if x.oxidation not in STATES["H" if x.symbol in ("D", "T") else x.symbol]:
                known = ", ".join(_signed(Fraction(v)) for v in STATES[x.symbol])
                return f"no compound of {x.symbol} with the oxidation number {_signed(Fraction(x.oxidation))} is " \
                       f"known: {known}"
        got = _pieces_of(p.items)
        carbon = [(piece, each["C"]) for piece, each in got or [] if "C" in each]
        if len(carbon) > 1:                         # the atoms of a carbon chain differ: only their sum counts
            n = [_count(piece)["C"] for piece, _ in carbon]
            mean = sum((v * k for (_, v), k in zip(carbon, n, strict=True)), Fraction(0)) / sum(n)
            got = [(piece, {k: v for k, v in each.items() if k != "C"}) for piece, each in got] + \
                [([x for piece, _ in carbon for x in piece], {"C": mean})]
        for piece, each in got or []:
            for sym, v in each.items():
                mean = _mean(piece, sym)
                if mean is not None and mean != v:
                    what = "oxidation number" if sum(x.symbol == sym for x, _ in piece) == 1 else \
                        "mean oxidation number"
                    return f"{sym} has the {what} {_signed(v)} in \\ce{{{s.source}}}, not {_signed(mean)}"
        if got is None and (why := _sum(p.items, leaves, s)):
            return why
    return None


def _sum(items: tuple[Node, ...], leaves: list[Leaf], s: Species) -> str | None:
    """When each atom has a stated number, their sum is the charge."""
    charge = _charge(items).number
    if charge is None or any(x.oxidation is None for x, _ in leaves) or \
            any(x.kind not in ("element", "group", "bond", "prefix") for x, _ in s.nodes):
        return None
    total = sum((x.oxidation * n for x, n in leaves), Fraction(0))
    return None if total == charge else \
        f"the oxidation numbers of \\ce{{{s.source}}} give the charge {_signed(total)}, not {_signed(charge)}"
