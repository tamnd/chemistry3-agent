r"""The species of an equation, and the sum of the steps of a mechanism.

    Records(root).of(species)         the ids of the records of substances/ with the atoms and the charge of a species
    changes(equation)                 what each arrow of a \ce{} makes (+) and uses up (-)
    record_changes(mechanism)         the same for each step of a record of mechanisms/
    adds_up(steps, equations)         whether the steps, each taken as often as needed, give one of the equations

A species is known here by its atoms and its charge, as ("C2H6O", 0). So the sum of the steps does not tell two isomers
apart, and a step that turns one isomer into the other changes nothing. A photon and an amount of energy are no
species. A step with a \text{...} name or a letter has no known atoms, and then no sum is made.
"""

from __future__ import annotations

import itertools
from collections import Counter
from fractions import Fraction

from ..mechanism import Mechanism, _charge, push
from . import balance, formula

Key = tuple[str, int]               # the formula in the order of Hill, and the charge
Change = dict[Key, Fraction]        # the number of units that a step makes, or uses up when it is negative
MOST_STEPS = 12                     # with more steps than this, no sum is made


class Unknown(ValueError):
    """The atoms of a species are not known."""


def _hill(atoms: dict[str, Fraction]) -> str:
    order = sorted(atoms, key=lambda s: (s not in "CH" if "C" in atoms else False, s))
    return "".join(s + (str(atoms[s]) if atoms[s] != 1 else "") for s in order)


def key(x: formula.Species) -> Key | None:
    """The key of a species, or None for a photon and an energy. Unknown when its atoms are not known."""
    if x.energy:
        return None
    if x.particle is not None:
        if x.particle.symbol != "e":
            return None
        return ("e", -1)
    if not x.known:
        raise Unknown(x.source)
    atoms = {s: n.number for s, n in x.atoms(nuclides=True).items()}
    if None in atoms.values() or x.charge.number is None:
        raise Unknown(x.source)
    return _hill(atoms), int(x.charge.number)


def show(k: Key) -> str:
    """The key as a formula: SO4^2-."""
    name, q = k
    return "e-" if name == "e" else name + (f"^{abs(q) if abs(q) > 1 else ''}{'+' if q > 0 else '-'}" if q else "")


class Records:
    """The substances of the handbook, by their ids and by their atoms and charge."""

    def __init__(self, root: str):
        from . import substances  # not at the top: it reads the kits of blocks.py, which reads this module

        self.items = {s.id: s for s in substances.load(root)}
        self.keys: dict[Key, list[str]] = {}
        for s in self.items.values():
            try:
                k = key(formula.formula(str(s["formula"])))
            except (formula.FormulaError, Unknown):
                continue            # D002 has the fault of a formula, and a polymer has no number of atoms
            self.keys.setdefault(k, []).append(s.id)

    def of(self, x: formula.Species) -> list[str]:
        return self.keys.get(key(x), [])


def specific(x: formula.Species) -> bool:
    """Whether the species is one substance: not a photon, not an electron, not a name in \\text{...}, not a nuclide,
    and with no general symbol such as the R of ROH and no letter as an index."""
    if x.energy or x.particle is not None or not x.known or set(x.atoms(nuclides=True)) != set(x.atoms()):
        return False
    if any(n.number is None for n in x.atoms().values()) or x.charge.number is None:
        return False
    return all(s in formula.NUMBER or s in "DT" for s in x.atoms())


# ---------------------------------------------------------------------------------------------- what a step changes
def _change(left, right) -> Change:
    out: Counter = Counter()
    for side, sign in ((left, -1), (right, 1)):
        for x in side:
            k = key(x)
            if k is not None:
                n = x.coefficient.number
                if n is None:
                    raise Unknown(x.source)
                out[k] += sign * n
    return {k: n for k, n in out.items() if n}


def _back(c: Change) -> Change:
    return {k: -n for k, n in c.items()}


def changes(e: formula.Expr) -> list[tuple[Change, bool]]:
    """What each arrow of an equation makes and uses up, and whether the step also runs back."""
    out = []
    for k, arrow in enumerate(e.arrows):
        got = _change(*balance._sides(e, k))
        out.append((_back(got) if arrow.kind == "<-" else got, arrow.kind in ("<=>", "<-->")))
    return out


def _molecules(atoms: dict[int, tuple[str, int, int]], bonds) -> Counter:
    """The molecules of atoms {number: (symbol, hydrogens, charge)} with the pairs of numbers that a bond holds."""
    out: Counter = Counter()
    left = set(atoms)
    while left:
        group, todo = set(), [min(left)]
        while todo:
            n = todo.pop()
            if n in group:
                continue
            group.add(n)
            todo += [b if a == n else a for a, b in bonds if n in (a, b)]
        left -= group
        count: Counter = Counter()
        for n in group:
            symbol, h, _ = atoms[n]
            count[symbol] += 1
            count["H"] += h
        out[_hill({s: Fraction(c) for s, c in count.items() if c}), sum(atoms[n][2] for n in group)] += 1
    return out


def record_changes(m: Mechanism) -> list[tuple[Change, bool]]:
    """What each step of a record of mechanisms/ makes and uses up. The record has no fault (mechanism.faults)."""
    out = []
    for s, t in itertools.pairwise(m.states):
        free, bonds, _ = push(s)
        gone, new = set(t.leaves), set(t.enters)

        def atoms(state, numbers, charge=None):
            got = {n: state.mol.atoms[state.index[n]] for n in numbers}
            return {n: (a.symbol, a.h, a.charge if charge is None else charge(n)) for n, a in got.items()}

        def lines(state):
            return [(state.mol.atoms[b.a].map, state.mol.atoms[b.b].map) for b in state.mol.bonds]

        before = _molecules(atoms(s, s.index), lines(s)) + _molecules(
            atoms(t, new), [b for b in lines(t) if set(b) <= new])
        after = _molecules(atoms(t, t.index), lines(t)) + _molecules(
            atoms(s, gone, lambda n: _charge(s, n, free, bonds)), [b for b in bonds if set(b) <= gone])  # noqa: B023
        step = {k: Fraction(after[k] - before[k]) for k in {*before, *after} if after[k] != before[k]}
        out.append((step, s.then == "<=>"))
    return out


# ---------------------------------------------------------------------------------------------- the sum
def _solve(columns: list[Change], want: Change) -> list[Fraction] | None:
    """The numbers of the columns that give `want`, when the columns are independent."""
    keys = sorted({k for c in (*columns, want) for k in c})
    rows = [[c.get(k, Fraction(0)) for c in columns] + [-want.get(k, Fraction(0))] for k in keys]
    basis = balance._null_space(rows, len(columns) + 1)
    if len(basis) != 1 or not basis[0][-1]:
        return None
    return [x / basis[0][-1] for x in basis[0][:-1]]


def adds_up(steps: list[tuple[Change, bool]], equations: list[Change]) -> bool:
    """Whether some number of each step, none below zero, gives one of the equations or a multiple of it. A chain
    reaction needs that: its steps run often for one start. A step that runs back can also count with a minus."""
    columns = [c for c, _ in steps if c] + [_back(c) for c, both in steps if both and c]
    for want in equations:
        if not want:
            return True             # one isomer into the other: the atoms do not show it
        for n in range(1, len(columns) + 1):
            for some in itertools.combinations(columns, n):
                got = _solve(list(some), want)
                if got is not None and all(x >= 0 for x in got):
                    return True
    return False


def total(steps: list[tuple[Change, bool]], names: dict[Key, str] | None = None) -> str:
    """The sum of the steps, each taken once, as an equation. `names` has the usual form of a formula: HCl for ClH."""
    out: Counter = Counter()
    for c, _ in steps:
        for k, n in c.items():
            out[k] += n

    def side(sign: int) -> str:
        some = [(k, n * sign) for k, n in sorted(out.items()) if n * sign > 0]
        return " + ".join((f"{n} " if n != 1 else "") + (names or {}).get(k, show(k)) for k, n in some) or "nothing"
    return f"{side(-1)} -> {side(1)}"
