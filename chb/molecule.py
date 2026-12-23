"""Molecules for the figures and the checks: a SMILES string read into atoms, bonds and electrons.

    m = read("CC(=O)[O-]")
    m.formula, m.charge                 # "C2H3O2", -1
    m.lone_pairs(3)                     # 3: the atoms are numbered from 1, in the order of the SMILES
    lewis_faults(m, formula="C2H3O2", charge=-1)

A structure record (structures/<id>.yaml of the handbook) has the SMILES, the formula, the charge and the places of the
atoms on the page:

    id: ethanoate
    name: ethanoate ion
    formula: C2H3O2
    charge: -1
    smiles: "CC(=O)[O-]"
    layout: {by: "rdkit 2026.9.3", xy: [[0, 0], [0.87, 0.5], [0.87, 1.5], [1.73, 0]]}

A record may also have the places of the atoms in space, for a model that turns: `space: {source: ..., xyz: [...]}` in
angstroms, first each atom of the SMILES and then the hydrogens, atom by atom (the order of `with_hydrogens`).

`load(path)` gives the molecule of a record and stops at the first fault; `record_faults(record)` lists them all. The
module needs only the standard library, so the checks and the figures do not need a chemistry toolkit. RDKit writes the
layout of a new record once (`layout`, `chb structure`), and only that step needs it.

What the reader takes: the elements of the main groups with their charges, isotopes, atom maps, explicit and implicit
hydrogen, rings, branches, several molecules (.), tetrahedral centres (@ and @@), double bonds with a side (/ and \\)
and aromatic atoms in lower case, which get a Kekulé structure. It does not take a transition metal in a Lewis count, a
chiral class such as @TH1, or a wildcard.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
from dataclasses import dataclass, field

from . import yamls as yaml

SYMBOLS = ("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y "
           "Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re "
           "Os Ir Pt Au Hg Tl Pb Bi Po At Rn").split()
# The electrons of the valence shell of an atom of the main groups.
VALENCE_ELECTRONS = {s: g for g, row in {
    1: "H Li Na K Rb Cs", 2: "He Be Mg Ca Sr Ba", 3: "B Al Ga In Tl", 4: "C Si Ge Sn Pb", 5: "N P As Sb Bi",
    6: "O S Se Te", 7: "F Cl Br I", 8: "Ne Ar Kr Xe Rn"}.items() for s in row.split()}
# The bonds that an atom without brackets has: the first value that is large enough for the bonds that are written.
NORMAL = {"B": (3,), "C": (4,), "N": (3, 5), "O": (2,), "P": (3, 5), "S": (2, 4, 6), "F": (1,), "Cl": (1,), "Br": (1,),
          "I": (1,)}
SHELL = {"H": 2, "He": 2, "Li": 8, "Be": 8, "B": 8, "C": 8, "N": 8, "O": 8, "F": 8, "Ne": 8}    # the most that fits
FULL_OCTET = {"C", "N", "O", "F"}      # an atom of these with fewer than 8 electrons must be named in the record


class SmilesError(ValueError):
    """A SMILES string that cannot be read, with the place in the string."""


@dataclass
class Atom:
    symbol: str
    charge: int = 0
    h: int = 0                  # the hydrogen atoms that are not atoms of the list
    isotope: int = 0
    map: int = 0
    aromatic: bool = False
    stereo: tuple = ()          # (neighbours, sign): from the first the others run counterclockwise (+1) or not (-1)


@dataclass
class Bond:
    a: int                      # indexes of the list of atoms, from 0
    b: int
    order: int = 1
    aromatic: bool = False

    def other(self, i: int) -> int:
        return self.b if i == self.a else self.a


HYDROGEN = -1      # the place of an implicit hydrogen in Atom.stereo


@dataclass
class Molecule:
    smiles: str
    atoms: list[Atom]
    bonds: list[Bond]
    sides: list[tuple[int, int, int, int, bool]] = field(default_factory=list)   # (x, a, b, y, same side) of a=b
    xy: list[tuple[float, float]] | None = None      # in bond lengths
    record: dict = field(default_factory=dict)

    # The methods take the numbers of atoms from 1, as a record and a figure do. Names with _ take indexes.
    @property
    def name(self) -> str:
        return self.record.get("name", "")

    @property
    def charge(self) -> int:
        return sum(a.charge for a in self.atoms)

    @property
    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for a in self.atoms:
            out[a.symbol] = out.get(a.symbol, 0) + 1
            if a.h:
                out["H"] = out.get("H", 0) + a.h
        return out

    @property
    def formula(self) -> str:
        """The formula in the order of Hill: C, H, then the other elements by letter."""
        n = self.counts
        keys = sorted(n, key=lambda s: (("C" not in n) or s not in "CH", s != "C", s))
        return "".join(k + (str(n[k]) if n[k] > 1 else "") for k in keys)

    def nonbonding(self, n: int) -> int:
        return self._free(n - 1)

    def lone_pairs(self, n: int) -> int:
        return self._free(n - 1) // 2

    def unpaired(self, n: int) -> int:
        return self._free(n - 1) % 2

    def bond(self, m: int, n: int) -> Bond | None:
        return self._bond(m - 1, n - 1)

    def neighbours(self, n: int) -> list[int]:
        return [j + 1 for j in self._near(n - 1)]

    def _bond(self, i: int, j: int) -> Bond | None:
        return next((b for b in self.bonds if {b.a, b.b} == {i, j}), None)

    def _near(self, i: int) -> list[int]:
        return [b.other(i) for b in self.bonds if i in (b.a, b.b)]

    def _orders(self, i: int) -> int:
        """The bonds of an atom, counted with their orders and with its implicit hydrogens."""
        return self.atoms[i].h + sum(b.order for b in self.bonds if i in (b.a, b.b))

    def _free(self, i: int) -> int:
        """The electrons of an atom that are in no bond: the valence electrons, less the charge, less one for each
        bond."""
        a = self.atoms[i]
        if a.symbol not in VALENCE_ELECTRONS:
            raise ValueError(f"{a.symbol} is not in the main groups: the valence electrons are not counted")
        return VALENCE_ELECTRONS[a.symbol] - a.charge - self._orders(i)

    def _around(self, i: int) -> int:
        return self._free(i) + 2 * self._orders(i)

    def parts(self) -> list[list[int]]:
        """The indexes of the atoms of each molecule."""
        left, out = set(range(len(self.atoms))), []
        while left:
            todo, seen = [min(left)], set()
            while todo:
                i = todo.pop()
                if i not in seen:
                    seen.add(i)
                    todo += self._near(i)
            out.append(sorted(seen))
            left -= seen
        return out

    def rings(self) -> list[list[int]]:
        """The smallest ring through each bond, each ring once, as indexes in order round the ring."""
        found = {}
        for b in self.bonds:
            back, todo = {b.a: None}, [b.a]
            while todo and b.b not in back:
                step = []
                for i in todo:
                    for j in self._near(i):
                        if j not in back and {i, j} != {b.a, b.b}:
                            back[j] = i
                            step.append(j)
                todo = step
            if b.b in back:
                ring, i = [], b.b
                while i is not None:
                    ring.append(i)
                    i = back[i]
                found.setdefault(frozenset(ring), ring)
        return sorted(found.values(), key=len)

    def with_hydrogens(self, which=None) -> Molecule:
        """A copy with the implicit hydrogens of the atoms `which` (numbers, all by default) as atoms at the end of the
        list. With a layout, each new atom gets a place in the largest free angle of its atom."""
        atoms = [Atom(**vars(a)) for a in self.atoms]
        bonds = [Bond(**vars(b)) for b in self.bonds]
        xy = [tuple(p) for p in self.xy] if self.xy else None
        for i, a in enumerate(self.atoms):
            if not a.h or (which is not None and i + 1 not in which):
                continue
            new = []
            for angle in free_angles(self, i, a.h) if xy else [None] * a.h:
                new.append(len(atoms))
                atoms.append(Atom("H"))
                bonds.append(Bond(i, new[-1]))
                if xy:
                    t = math.radians(angle)
                    xy.append((xy[i][0] + math.cos(t), xy[i][1] + math.sin(t)))
            atoms[i].h = 0
            if a.stereo:
                order, sign = a.stereo
                atoms[i].stereo = (tuple(new[0] if j == HYDROGEN else j for j in order), sign)
        return Molecule(self.smiles, atoms, bonds, list(self.sides), xy, self.record)


# ---------------------------------------------------------------------------------------------- the SMILES reader
BRACKET = re.compile(r"(?P<iso>\d+)?(?P<sym>[A-Z][a-z]?|b|c|n|o|p|se|s|te|as)(?P<chi>@@?)?(?P<h>H\d*)?"
                     r"(?P<q>\+\d+|-\d+|\++|-+)?(?::(?P<map>\d+))?$")
PLAIN = re.compile(r"Cl|Br|[BCNOPSFI]|[bcnops]")
BONDS = {"-": 1, "=": 2, "#": 3, "$": 4, ":": 1, "/": 1, "\\": 1}


def read(smiles: str) -> Molecule:
    """The molecule of a SMILES string."""
    atoms: list[Atom] = []
    bonds: list[Bond] = []
    chiral: dict[int, tuple[str, list]] = {}      # the mark and the neighbours in the order of the string
    slants: dict[tuple[int, int], int] = {}       # (i, j): j is above (+1) or below (-1) i
    plain: set[int] = set()
    stack: list[int | None] = []
    rings: dict[str, tuple[int, str]] = {}
    last: int | None = None
    mark, k = "", 0

    def fail(why: str):
        raise SmilesError(f"{smiles!r}, character {k + 1}: {why}")

    def join(i: int, j: int, sign: str):
        if any({b.a, b.b} == {i, j} for b in bonds) or i == j:
            fail("two bonds between the same atoms")
        both = atoms[i].aromatic and atoms[j].aromatic
        bonds.append(Bond(i, j, BONDS.get(sign, 1), both and sign in ("", ":")))
        if sign in ("/", "\\"):
            up = 1 if sign == "/" else -1
            slants[i, j], slants[j, i] = up, -up

    def add(atom: Atom, chi: str = ""):
        nonlocal last, mark
        atoms.append(atom)
        i = len(atoms) - 1
        near: list = []
        if last is not None:
            join(last, i, mark)
            near.append(last)
            if last in chiral:
                chiral[last][1].append(i)
        elif mark:
            fail("a bond with no atom before it")
        if atom.h and chi:
            near.append(HYDROGEN)
        if chi:
            chiral[i] = (chi, near)
        last, mark = i, ""

    while k < len(smiles):
        ch = smiles[k]
        if ch == "[":
            end = smiles.find("]", k)
            m = BRACKET.match(smiles[k + 1:end]) if end > 0 else None
            if not m:
                fail("an atom in brackets that chb cannot read")
            sym = m["sym"][0].upper() + m["sym"][1:]
            if sym not in SYMBOLS:
                fail(f"no element has the symbol {sym}")
            q = m["q"] or ""
            charge = int(q) if re.search(r"\d", q) else q.count("+") - q.count("-")
            h = int(m["h"][1:] or 1) if m["h"] else 0
            add(Atom(sym, charge, h, int(m["iso"] or 0), int(m["map"] or 0), m["sym"][0].islower()), m["chi"] or "")
            k = end + 1
        elif m := PLAIN.match(smiles, k):
            add(Atom(m[0].capitalize(), aromatic=m[0].islower()))
            plain.add(last)
            k = m.end()
        elif ch in BONDS:
            if mark:
                fail("two bond signs together")
            mark, k = ch, k + 1
        elif ch == "(":
            if last is None:
                fail("a branch with no atom before it")
            stack.append(last)
            k += 1
        elif ch == ")":
            if not stack or mark:
                fail("a branch that does not end well")
            last, k = stack.pop(), k + 1
        elif ch.isdigit() or ch == "%":
            if last is None:
                fail("a ring number with no atom before it")
            n = smiles[k + 1:k + 3] if ch == "%" else ch
            if not n.isdigit():
                fail("% needs two digits")
            if n in rings:
                j, sign = rings.pop(n)
                if sign and mark and sign != mark and not {sign, mark} <= {"/", "\\"}:
                    fail("the two ends of the ring have different bonds")
                if mark in ("/", "\\") or not sign:
                    join(last, j, mark)
                else:
                    join(j, last, sign)
                if j in chiral:
                    chiral[j][1][chiral[j][1].index("ring" + n)] = last
                if last in chiral:
                    chiral[last][1].append(j)
            else:
                rings[n] = (last, mark)
                if last in chiral:
                    chiral[last][1].append("ring" + n)
            mark = ""
            k += 3 if ch == "%" else 1
        elif ch == ".":
            if mark:
                fail("a bond sign before a dot")
            last, k = None, k + 1
        else:
            fail(f"the character {ch!r}")
    if rings or stack or mark:
        fail("the string ends in an open ring, an open branch or a bond")
    if not atoms:
        fail("no atom")
    mol = Molecule(smiles, atoms, bonds)
    _kekulize(mol, plain)
    for i in plain:
        a = atoms[i]
        if a.aromatic and a.symbol != "C":
            continue
        used = mol._orders(i)
        full = next((v for v in NORMAL[a.symbol] if v >= used), None)
        if full is None:
            raise SmilesError(f"{smiles!r}: atom {i + 1} ({a.symbol}) has {used} bonds")
        a.h = full - used
    for i, (chi, near) in chiral.items():
        if len(near) != 4:
            raise SmilesError(f"{smiles!r}: atom {i + 1} has {chi} and {len(near)} neighbours, not 4")
        atoms[i].stereo = (tuple(near), 1 if chi == "@" else -1)
    for b in bonds:
        if b.order == 2:
            xs = [(j, slants[b.a, j]) for j in mol._near(b.a) if (b.a, j) in slants]
            ys = [(j, slants[b.b, j]) for j in mol._near(b.b) if (b.b, j) in slants]
            if xs and ys:
                mol.sides.append((xs[0][0], b.a, b.b, ys[0][0], xs[0][1] == ys[0][1]))
    return mol


def _kekulize(mol: Molecule, plain: set[int]):
    """Give the aromatic atoms double bonds, so that each one that needs a double bond has one."""
    ring = [i for i, a in enumerate(mol.atoms) if a.aromatic]
    need = set()
    for i in ring:
        a, near = mol.atoms[i], mol._near(i)
        if any(b.order > 1 for b in mol.bonds if i in (b.a, b.b)):
            continue
        sigma = len(near) + a.h
        if (a.symbol == "C" and a.charge == 0) or (a.symbol in "NP" and (sigma == 2) == (a.charge == 0)
                                                   and a.charge in (0, 1)):
            need.add(i)
        elif a.symbol in ("O", "S") and a.charge == 1:
            need.add(i)
    options = {i: [b for b in mol.bonds if b.aromatic and i in (b.a, b.b) and b.other(i) in need] for i in need}

    def solve(left: frozenset) -> list[Bond] | None:
        if not left:
            return []
        i = min(left, key=lambda i: (sum(b.other(i) in left for b in options[i]), i))
        for b in options[i]:
            if b.other(i) in left:
                rest = solve(left - {i, b.other(i)})
                if rest is not None:
                    return [b, *rest]
        return None

    found = solve(frozenset(need))
    if found is None:
        raise SmilesError(f"{mol.smiles!r}: the aromatic atoms have no Kekulé structure (is an [nH] missing?)")
    for b in found:
        b.order = 2


# ---------------------------------------------------------------------------------------------- the electrons
def parse_formula(formula: str) -> dict[str, int]:
    """The atoms of a plain formula such as C2H6O."""
    parts = re.findall(r"([A-Z][a-z]?)(\d*)", formula)
    if "".join(a + n for a, n in parts) != formula or not parts:
        raise ValueError(f"the formula {formula!r} is not a list of symbols and numbers")
    out: dict[str, int] = {}
    for a, n in parts:
        out[a] = out.get(a, 0) + int(n or 1)
    return out


def valence_electrons(formula: str, charge: int = 0) -> int:
    """The electrons that a Lewis structure of this formula must have: 24 for NO3 and -1."""
    n = parse_formula(formula)
    bad = [s for s in n if s not in VALENCE_ELECTRONS]
    if bad:
        raise ValueError(f"{', '.join(bad)} is not in the main groups: the valence electrons are not counted")
    return sum(VALENCE_ELECTRONS[s] * k for s, k in n.items()) - charge


def drawn_electrons(mol: Molecule, pairs: list[int] | None = None) -> int:
    """The electrons of the drawing: two for each line, and the dots. pairs are the lone pairs that the record states;
    without them the dots are the ones that the figure draws."""
    lines = 2 * sum(b.order for b in mol.bonds) + 2 * sum(a.h for a in mol.atoms)
    dots = sum(mol._free(i) for i in range(len(mol.atoms)))
    if pairs is not None:
        dots = sum(2 * p + mol._free(i) % 2 for i, p in enumerate(pairs))
    return lines + dots


def lewis_faults(mol: Molecule, formula: str | None = None, charge: int | None = None, pairs: list[int] | None = None,
                 open_shell=()) -> list[str]:
    """What is wrong in the Lewis structure: the atoms and the charge against the formula, the electrons of the drawing
    against the valence electrons, the formal charge of each atom, and the full shells. pairs are the lone pairs of
    each atom as a person states them. open_shell are the numbers of the atoms that have fewer than 8 electrons on
    purpose, as the carbon of a carbocation or of a radical."""
    out = []
    formula = formula or mol.formula
    charge = mol.charge if charge is None else charge
    if parse_formula(formula) != mol.counts:
        out.append(f"the structure has the atoms {mol.formula}, and the formula is {formula}")
    if mol.charge != charge:
        out.append(f"the formal charges add up to {signed(mol.charge)}, and the charge is {signed(charge)}")
    if pairs is not None and len(pairs) != len(mol.atoms):
        return [*out, f"{len(pairs)} numbers of lone pairs for {len(mol.atoms)} atoms"]
    try:
        need, drawn = valence_electrons(formula, charge), drawn_electrons(mol, pairs)
    except ValueError as e:
        return [*out, str(e)]
    if need != drawn:
        out.append(f"the drawing has {drawn} electrons, and {formula} with the charge {signed(charge)} has {need} "
                   "valence electrons")
    for i, a in enumerate(mol.atoms):
        who, free = f"atom {i + 1} ({a.symbol})", mol._free(i)
        if free < 0:
            out.append(f"{who} has more bonds than electrons for them")
            continue
        if pairs is not None and 2 * pairs[i] + free % 2 != free:
            q = VALENCE_ELECTRONS[a.symbol] - 2 * pairs[i] - free % 2 - mol._orders(i)
            out.append(f"{who} with {plural(pairs[i], 'lone pair')} and {plural(mol._orders(i), 'bond')} has the "
                       f"formal charge {signed(q)}, not {signed(a.charge)}")
        around = mol._around(i)
        if around > SHELL.get(a.symbol, 18):
            out.append(f"{who} has {around} electrons round it, and its shell holds {SHELL.get(a.symbol, 18)}")
        if a.symbol in FULL_OCTET and around < 8 and i + 1 not in open_shell:
            out.append(f"{who} has {around} electrons round it, not 8: name it in `open` if that is right")
        if a.symbol in FULL_OCTET and around >= 8 and i + 1 in open_shell:
            out.append(f"{who} is in `open`, and it has {around} electrons round it")
    return out


def signed(q: int) -> str:
    return f"{q:+d}" if q else "0"


def plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


# ---------------------------------------------------------------------------------------------- the page and the hands
def free_angles(mol: Molecule, i: int, n: int) -> list[float]:
    """The directions (degrees) of n new bonds at the atom of index i, in its largest free angle."""
    x, y = mol.xy[i]
    used = sorted(math.degrees(math.atan2(mol.xy[j][1] - y, mol.xy[j][0] - x)) % 360 for j in mol._near(i))
    if not used:      # an atom with only hydrogen: a cross, and a bent molecule of water
        return {1: [0.0], 2: [-142.25, -37.75], 3: [180.0, 270.0, 0.0], 4: [90.0, 180.0, 270.0, 0.0]}[n]
    if len(used) == 1 and n == 1:      # O-H: a bend of 120 degrees, on the side with more room
        def room(t):
            p = (x + math.cos(math.radians(t)), y + math.sin(math.radians(t)))
            return min([math.dist(p, q) for j, q in enumerate(mol.xy) if j != i])
        return [max((used[0] - 120, used[0] + 120), key=lambda t: (round(room(t), 3), -abs(math.sin(math.radians(t)))))]
    gaps = [((used[(k + 1) % len(used)] - a) % 360 or 360, a) for k, a in enumerate(used)]
    size, start = max(gaps, key=lambda g: round(g[0], 3))
    return [start + size * (k + 1) / (n + 1) for k in range(n)]


def handedness(order, places: dict[int, tuple[float, float, float]]) -> int:
    """+1 when the last three neighbours of `order` run counterclockwise as seen from the first one, -1 when they run
    clockwise, 0 when the four places are flat. places are vectors from the centre; a hydrogen without a place is
    opposite to the other three."""
    vs = []
    for j in order:
        if j in places:
            vs.append(places[j])
        else:
            s = [sum(v[k] for v in places.values()) for k in range(3)]
            size = math.hypot(*s) or 1.0
            vs.append(tuple(-c / size for c in s))
    a, b, c = ([v[k] - vs[0][k] for k in range(3)] for v in vs[1:])
    det = (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
           + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return 0 if abs(det) < 1e-3 else (-1 if det > 0 else 1)


def _places(mol: Molecule, i: int, wedges: dict[tuple[int, int], int]) -> dict:
    x, y = mol.xy[i]
    out = {}
    for j in mol._near(i):
        dx, dy = mol.xy[j][0] - x, mol.xy[j][1] - y
        d = math.hypot(dx, dy) or 1.0
        out[j] = (dx / d, dy / d, 0.8 * wedges.get((i, j), 0))
    return out


def wedges(mol: Molecule) -> dict[tuple[int, int], int]:
    """The wedges of the drawing: {(centre, neighbour): +1 toward the reader or -1 away}, by index. Each centre gets
    one wedge, on the bond where it is easiest to read: not in a ring, not between two centres, to an end atom if
    possible. A centre with its hydrogen drawn gets a second one, on the hydrogen, the other way."""
    centres = [i for i, a in enumerate(mol.atoms) if a.stereo]
    ringed = {frozenset((r[k], r[k - 1])) for r in mol.rings() for k in range(len(r))}
    out: dict[tuple[int, int], int] = {}

    def cost(i, j):
        symbol, ends = mol.atoms[j].symbol, len(mol._near(j)) == 1
        return (99 * (mol._bond(i, j).order > 1 or (j, i) in out) + 8 * (frozenset((i, j)) in ringed)
                + 4 * (j in centres) + (not ends) + 2 * (symbol == "H") - 0.5 * (symbol not in "CH"))

    for i in sorted(centres, key=lambda i: sorted(cost(i, j) for j in mol._near(i))):
        order, sign = mol.atoms[i].stereo
        near = sorted(mol._near(i), key=lambda j: cost(i, j))
        shown = [j for j in near if mol.atoms[j].symbol == "H"]
        done = False
        for j in near:
            for up in (1, -1):
                trial = {(i, j): up} | {(i, h): -up for h in shown if h != j}
                if not done and cost(i, j) < 99 and handedness(order, _places(mol, i, trial)) == sign:
                    out |= trial
                    done = True
        if not done:
            raise ValueError(f"atom {i + 1} ({mol.atoms[i].symbol}) has no bond for a wedge that shows its hand")
    return out


def layout_faults(mol: Molecule) -> list[str]:
    """What a reader would see wrong in the places of the atoms: bonds of unequal length, atoms on top of each other,
    bonds that cross, and a double bond with its groups on the wrong sides."""
    if not mol.xy:
        return ["the record has no layout"]
    if len(mol.xy) != len(mol.atoms):
        return [f"the layout has {len(mol.xy)} places, and the SMILES has {len(mol.atoms)} atoms"]
    out, xy = [], mol.xy
    for b in mol.bonds:
        d = math.dist(xy[b.a], xy[b.b])
        if not 0.75 <= d <= 1.35:
            out.append(f"the bond {b.a + 1}-{b.b + 1} is {d:.2f} long, and the unit is one bond")
    for i in range(len(xy)):
        for j in range(i):
            if not mol._bond(i, j) and math.dist(xy[i], xy[j]) < 0.6:
                out.append(f"the atoms {j + 1} and {i + 1} are {math.dist(xy[i], xy[j]):.2f} apart")
    for k, b in enumerate(mol.bonds):
        for c in mol.bonds[:k]:
            if not {b.a, b.b} & {c.a, c.b} and _cross(xy[b.a], xy[b.b], xy[c.a], xy[c.b]):
                out.append(f"the bonds {c.a + 1}-{c.b + 1} and {b.a + 1}-{b.b + 1} cross")
    for x, a, b, y, same in mol.sides:
        if (_side(xy[a], xy[b], xy[x]) * _side(xy[a], xy[b], xy[y]) > 0) != same:
            out.append(f"atoms {x + 1} and {y + 1} are on {'one side' if same else 'two sides'} of the double bond "
                       f"{a + 1}={b + 1} in the SMILES, and not in the layout")
    if not out:
        try:
            wedges(mol)
        except ValueError as e:
            out.append(str(e))
    return out


def _side(a, b, p) -> float:
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def _cross(a, b, c, d) -> bool:
    return _side(a, b, c) * _side(a, b, d) < 0 and _side(c, d, a) * _side(c, d, b) < 0


# ---------------------------------------------------------------------------------------------- the places in space
def solid(mol: Molecule) -> tuple[Molecule, list[tuple[float, float, float]]]:
    """The molecule with all its hydrogens as atoms, and the place of each atom in angstroms."""
    space = mol.record.get("space")
    if not space:
        raise ValueError(f"the record {mol.record.get('id', mol.smiles)} has no places in space (`space`)")
    return mol.with_hydrogens(), [tuple(float(x) for x in p) for p in space["xyz"]]


def model(mol: Molecule) -> dict:
    """The data of a molecule for site/figures/space.js, with the atoms counted from 0."""
    full, xyz = solid(mol)
    return {"atoms": [[a.symbol, *p] for a, p in zip(full.atoms, xyz, strict=True)],
            "bonds": [[b.a, b.b, b.order] for b in full.bonds]}


def space_faults(mol: Molecule) -> list[str]:
    """What is wrong in the places in space: their source and count, a bond of an impossible length, atoms that touch,
    and a centre or a double bond that does not have the hand or the side of the SMILES. A length must fit the kind
    of bond only roughly, so the source is what makes the places right."""
    space = mol.record.get("space")
    if space is None:
        return []
    if not (isinstance(space, dict) and space.get("source") and isinstance(space.get("xyz"), list)):
        return ["`space` needs `source`, where the places come from, and `xyz`, a place in angstroms for each atom"]
    full, xyz = solid(mol)
    if len(xyz) != len(full.atoms) or any(len(p) != 3 for p in xyz):
        return [f"`space` has {len(xyz)} places, and the molecule has {len(full.atoms)} atoms with its hydrogens"]
    out = []
    for i in range(len(xyz)):
        for j in range(i):
            d, bond = math.dist(xyz[i], xyz[j]), full._bond(i, j)
            light = "H" in (full.atoms[i].symbol, full.atoms[j].symbol)
            low, high = ((0.7, 1.8) if light else (1.05, 2.9)) if bond else (1.4 if light else 1.9, math.inf)
            if not low <= d <= high:
                what = "bond" if bond else "distance between the atoms"
                out.append(f"in space the {what} {j + 1}-{i + 1} is {d:.2f} angstroms")
    for i, a in enumerate(mol.atoms):
        if a.stereo:
            order, sign = a.stereo
            near = {j: tuple((xyz[j][k] - xyz[i][k]) / math.dist(xyz[i], xyz[j]) for k in range(3))
                    for j in mol._near(i)}
            if handedness(order, near) != sign:
                out.append(f"in space atom {i + 1} ({a.symbol}) does not have the hand of the SMILES")
    for x, a, b, y, same in mol.sides:
        axis = [xyz[b][k] - xyz[a][k] for k in range(3)]
        across = []
        for p, q in ((x, a), (y, b)):
            v = [xyz[p][k] - xyz[q][k] for k in range(3)]
            t = sum(v[k] * axis[k] for k in range(3)) / sum(c * c for c in axis)
            across.append([v[k] - t * axis[k] for k in range(3)])
        if (sum(u * v for u, v in zip(*across, strict=True)) > 0) != same:
            out.append(f"in space the atoms {x + 1} and {y + 1} are on the wrong sides of the double bond "
                       f"{a + 1}={b + 1}")
    return out


# ---------------------------------------------------------------------------------------------- the records
FIELDS = {"id", "name", "vi", "formula", "charge", "smiles", "pairs", "open", "layout", "space", "sources"}


def molecule(record: dict) -> Molecule:
    """The molecule of a record, with its places, and with no check."""
    mol = read(str(record["smiles"]))
    mol.record = record
    if record.get("layout"):
        mol.xy = [(float(x), float(y)) for x, y in record["layout"]["xy"]]
    return mol


def record_faults(record: dict) -> list[str]:
    """What is wrong in a structure record. An empty list means that chb can draw it."""
    if not isinstance(record, dict):
        return ["the record is not a map of fields"]
    out = [f"no field `{k}`" for k in ("id", "name", "formula", "smiles", "layout") if not record.get(k)]
    out += [f"an unknown field `{k}`" for k in sorted(set(record) - FIELDS)]
    layout = record.get("layout")
    if layout and not (isinstance(layout, dict) and layout.get("by") and isinstance(layout.get("xy"), list)):
        out.append("the layout needs `by`, who made it, and `xy`, a place for each atom")
    if out:
        return out
    try:
        mol = molecule(record)
        formula = str(record["formula"])
        return lewis_faults(mol, formula, int(record.get("charge", 0)), record.get("pairs"),
                            record.get("open") or ()) + layout_faults(mol) + space_faults(mol)
    except (ValueError, TypeError) as e:
        return [str(e)]


def read_record(path: str, check) -> tuple[dict, list[str]]:
    """The record of a file and its faults: those of `check`, or that the id is not the name of the file."""
    try:
        with open(path, encoding="utf-8") as f:
            record = yaml.safe_load(f)
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        return {}, ["the file is not YAML: " + " ".join(str(e).split())]
    faults = check(record)
    if not faults and record["id"] != os.path.splitext(os.path.basename(path))[0]:
        faults = [f"the id {record['id']} is not the name of the file"]
    return record, faults


def load(path: str) -> Molecule:
    """The molecule of a structure record. A record with a fault stops the program."""
    record, faults = read_record(path, record_faults)
    if faults:
        raise ValueError(f"{os.path.basename(path)}: " + "; ".join(faults))
    return molecule(record)


# ---------------------------------------------------------------------------------------------- RDKit, for a new layout
def layout(smiles: str, turn: float = 0.0, flip: bool = False) -> dict:
    """The layout of a new record, by RDKit: {"by": "rdkit <version>", "xy": [...]} in bond lengths, turned by `turn`
    degrees and then, with flip=True, mirrored left to right."""
    try:
        import rdkit
        from rdkit import Chem
        from rdkit.Chem import rdDepictor
    except ImportError as e:
        raise ValueError("a new layout needs RDKit: run `uv sync --extra structures`, or install rdkit") from e
    options = Chem.SmilesParserParams()
    options.removeHs = False
    mol = Chem.MolFromSmiles(smiles, options)
    if mol is None:
        raise ValueError(f"RDKit cannot read {smiles!r}")
    rdDepictor.SetPreferCoordGen(False)
    rdDepictor.Compute2DCoords(mol)
    rdDepictor.StraightenDepiction(mol)
    places = [mol.GetConformer().GetAtomPosition(i) for i in range(mol.GetNumAtoms())]
    lengths = [(places[b.GetBeginAtomIdx()] - places[b.GetEndAtomIdx()]).Length() for b in mol.GetBonds()] or [1.0]
    unit, t = sorted(lengths)[len(lengths) // 2], math.radians(turn)
    xy = []
    for p in places:
        x, y = (p.x * math.cos(t) - p.y * math.sin(t)) / unit, (p.x * math.sin(t) + p.y * math.cos(t)) / unit
        xy.append([round(-x if flip else x, 3) + 0.0, round(y, 3) + 0.0])
    return {"by": f"rdkit {rdkit.__version__}", "xy": xy}


def space(smiles: str, tries: int = 20, seed: int = 1) -> dict:
    """The places in space of a new record, by RDKit: the conformer of least energy of `tries`, made by ETKDGv3 and
    then brought to rest in the force field MMFF94. The heavy atoms have their centre at 0, the longest direction of
    the molecule is x and the shortest is z. It is a model, and a measured structure is better where there is one."""
    import numpy as np
    import rdkit
    from rdkit import Chem
    from rdkit.Chem import AllChem

    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    ids = list(AllChem.EmbedMultipleConfs(mol, tries, params))
    if not ids:
        raise ValueError(f"RDKit finds no places in space for {smiles!r}")
    done = AllChem.MMFFOptimizeMoleculeConfs(mol, maxIters=5000)
    good = [(energy, k) for k, (rest, energy) in zip(ids, done, strict=True) if rest == 0]
    if not good:
        raise ValueError(f"the force field MMFF94 does not come to rest for {smiles!r}")
    p = np.array(mol.GetConformer(min(good)[1]).GetPositions())
    heavy = np.array([a.GetAtomicNum() > 1 for a in mol.GetAtoms()])
    p -= p[heavy].mean(axis=0)
    axes = np.linalg.eigh(p[heavy].T @ p[heavy])[1][:, ::-1]
    axes *= np.sign(axes[np.abs(axes).argmax(axis=0), range(3)])
    axes[:, 2] *= np.sign(np.linalg.det(axes))          # a rotation, so that the hands stay
    source = (f"calculated: the conformer of least energy of {tries} by ETKDGv3 (seed {seed}) and MMFF94, "
              f"rdkit {rdkit.__version__}")
    return {"source": source, "xyz": [[round(float(x), 3) + 0.0 for x in q] for q in p @ axes]}


def hands(smiles: str) -> list[tuple[int, str]]:
    """The centres of a SMILES and their hands by RDKit: [(5, "R")], and "?" for a centre with no hand."""
    from rdkit import Chem
    mol = Chem.MolFromSmiles(smiles)
    return [(i + 1, c) for i, c in Chem.FindMolChiralCenters(mol, includeUnassigned=True,
                                                             useLegacyImplementation=False)]


def record_text(id: str, name: str, smiles: str, places: dict, pairs=None, open_shell=(), solid=None) -> str:
    """The YAML of a new structure record. The formula and the charge come from the SMILES, so a person must compare
    them with a source."""
    m = read(smiles)
    out = [f"id: {id}", f"name: {name}", f"formula: {m.formula}", f"charge: {m.charge}", f'smiles: "{smiles}"']
    if "\\" in smiles:
        out[-1] = f"smiles: '{smiles}'"
    if pairs is not None:
        out.append(f"pairs: {list(pairs)}")
    if open_shell:
        out.append(f"open: {list(open_shell)}")
    out += ["layout:", f"  by: {places['by']}", "  xy:"]
    out += [f"    - [{x:g}, {y:g}]" for x, y in places["xy"]]
    if solid:
        out += ["space:", f'  source: "{solid["source"]}"', "  xyz:"]
        out += [f"    - [{x:g}, {y:g}, {z:g}]" for x, y, z in solid["xyz"]]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------------------------- the command
def add_parser(sub, common) -> None:
    p = sub.add_parser("structure", parents=[common], help="write a new structure record, structures/<id>.yaml, with "
                       "a layout from RDKit")
    p.add_argument("id", help="the name of the file, as carvone-r")
    p.add_argument("name", help="the name in English, as (R)-carvone")
    p.add_argument("smiles", help="the SMILES, in quotes. Its order gives the numbers of the atoms")
    p.add_argument("--turn", type=float, default=0.0, metavar="DEG", help="turn the drawing counterclockwise")
    p.add_argument("--flip", action="store_true", help="mirror the drawing left to right; the hands stay the same")
    p.add_argument("--space", action="store_true", help="also write the places of the atoms in space, for a model that "
                   "turns, from a force field")
    p.add_argument("--force", action="store_true", help="write over the record")
    m = sub.add_parser("model", parents=[common], help="print a molecule of structures/ as the data of a moving "
                       "figure that turns (site/figures/space.js)")
    m.add_argument("id", help="the id of a record with `space`")


def cmd_model(args) -> int:
    from .__main__ import find_root
    try:
        data = model(load(os.path.join(find_root(args.root), "structures", args.id + ".yaml")))
    except (ValueError, OSError) as e:
        print(f"chb model: {e}", file=sys.stderr)
        return 1
    print(json.dumps(data))
    return 0


def cmd_structure(args) -> int:
    from .__main__ import find_root
    path = os.path.join(find_root(args.root), "structures", args.id + ".yaml")
    try:
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", args.id):
            raise ValueError(f"the id {args.id!r} is not lower-case letters, digits and hyphens")
        if os.path.exists(path) and not args.force:
            raise ValueError(f"structures/{args.id}.yaml exists. Use --force to write over it")
        mol = read(args.smiles)
        thin = [i + 1 for i in range(len(mol.atoms)) if mol.atoms[i].symbol in FULL_OCTET and mol._around(i) < 8]
        text = record_text(args.id, args.name, args.smiles, layout(args.smiles, args.turn, args.flip),
                           open_shell=thin, solid=space(args.smiles) if args.space else None)
        faults = record_faults(yaml.safe_load(text))
    except ValueError as e:
        print(f"chb structure: {e}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"structures/{args.id}.yaml: {mol.formula}, charge {signed(mol.charge)}")
    for n, hand in hands(args.smiles):
        print(f"  atom {n} ({mol.atoms[n - 1].symbol}) is {hand}")
    print("Compare the formula, the charge and the hands with a source: the SMILES is not checked against the name.")
    for f in faults:
        print(f"structures/{args.id}.yaml: {f}", file=sys.stderr)
    return 1 if faults else 0
