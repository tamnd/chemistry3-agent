"""Molecules on the page: skeletal and wedge drawings, Lewis structures, Newman projections and curved arrows.

    from chb.figlib import WIDE, figure, molecules

    CARVONE = molecules.structure("structures/carvone-r.yaml")

    @figure("o1-02-carvone", size=(WIDE, 1.6))
    def carvone(c):
        molecules.skeletal(c, CARVONE)

A drawing comes from a record (chb/molecule.py), never from points typed in a figure program. `structure` and
`mechanism` read a record and stop at a fault: a wrong count of electrons, a lost charge, an arrow that starts where no
electrons are. The style is the one of the library: ink bonds, one teal accent, and the letters of an element in its
colour (chb/figlib/elements.py). A molecule has a fixed size in print, so one unit of the canvas is one centimetre, a
bond is BOND long in each figure, and a figure that is too small for its molecules is an error.
"""

from __future__ import annotations

import itertools
import math
import os
import re
import sys
from dataclasses import dataclass, field

import numpy as np

from .. import mechanism as mech
from .. import molecule as mole
from ..molecule import Molecule
from . import elements, style
from .tikz import FILL, MARK, PT, Canvas, tint

BOND = 0.72            # the length of a bond, in cm
LEWIS = 0.92           # the length of a bond between two letters
SMALL = 9              # the letters, in points
LINE = 0.8             # the width of a bond, in points
OFFSET = 0.17          # the distance of the lines of a double bond, as a part of the bond
WEDGE = 2.1            # half the wide end of a wedge, in points
GAP = 1.7              # the white round a letter, in points
CAP = 0.658            # the height of a capital letter, in em

# The widths of the letters of Libertinus Serif, in em: the text font of the book.
WIDTH = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz", (
    0.695, 0.588, 0.646, 0.701, 0.557, 0.485, 0.685, 0.73, 0.297, 0.322, 0.637, 0.528, 0.839, 0.699, 0.702, 0.541,
    0.702, 0.587, 0.485, 0.597, 0.661, 0.652, 0.951, 0.66, 0.575, 0.604, 0.457, 0.493, 0.428, 0.506, 0.447, 0.31, 0.5,
    0.538, 0.271, 0.272, 0.512, 0.264, 0.79, 0.542, 0.504, 0.519, 0.503, 0.372, 0.39, 0.316, 0.531, 0.497, 0.747,
    0.49, 0.515, 0.424), strict=True)) | dict.fromkeys("0123456789", 0.465)

Box = tuple[float, float, float, float]


# ---------------------------------------------------------------------------------------------- the records
def _find(path: str) -> str:
    """The file of a record: its path from the folder of the program that asks, or from a folder above it."""
    d = os.path.dirname(os.path.abspath(sys._getframe(2).f_code.co_filename))
    while True:
        if os.path.isfile(os.path.join(d, path)):
            return os.path.join(d, path)
        if os.path.dirname(d) == d:
            raise FileNotFoundError(f"no file {path} in the folder of the program or above it")
        d = os.path.dirname(d)


def structure(path: str) -> Molecule:
    """The molecule of a structure record, as structure("structures/carvone-r.yaml"). A fault in the record is an
    error."""
    return mole.load(_find(path))


def mechanism(path: str) -> mech.Mechanism:
    """The mechanism of a record, as mechanism("mechanisms/sn2-bromomethane.yaml"). An arrow that the check refuses is
    an error."""
    return mech.load(_find(path))


# ---------------------------------------------------------------------------------------------- what is drawn
@dataclass
class Drawn:
    """What a drawing put on the canvas, for arrows and marks that come after it."""
    mol: Molecule
    at: list[np.ndarray]                                   # the place of each atom, in cm
    boxes: dict[int, list[Box]] = field(default_factory=dict)       # the letters of each atom
    pairs: dict[int, list[np.ndarray]] = field(default_factory=dict)      # the middle of each lone pair
    dots: list[np.ndarray] = field(default_factory=list)
    segments: list[tuple] = field(default_factory=list)
    signs: list[Box] = field(default_factory=list)         # the charges

    def atom(self, n: int) -> np.ndarray:
        return self.at[n - 1]

    def middle(self, m: int, n: int) -> np.ndarray:
        return (self.at[m - 1] + self.at[n - 1]) / 2

    @property
    def box(self) -> Box:
        r = 1.5 * PT
        bs = [(p[0] - r, p[1] - r, p[0] + r, p[1] + r) for p in [*self.at, *self.dots]]
        return _around([*bs, *itertools.chain(*self.boxes.values()), *self.signs])


def _around(boxes: list[Box]) -> Box:
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def _unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) or 1.0)


def _turn(deg: float) -> np.ndarray:
    return np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])


def _angle(v) -> float:
    return math.degrees(math.atan2(v[1], v[0])) % 360


def _apart(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def _symbol(sym: str, n: int = 1) -> tuple[str, float]:
    """The TeX of a symbol with the number of its atoms, and its width in cm."""
    w = sum(WIDTH[ch] for ch in sym) * SMALL
    if n > 1:
        return f"\\mathrm{{{sym}}}_{{{n}}}", (w + (0.465 * len(str(n))) * 6 + 0.5) * PT
    return f"\\mathrm{{{sym}}}", w * PT


def _write(c, p, tex: str, w: float, color) -> Box:
    """Letters with their middle at p. The box is the one of the capitals: a subscript hangs under it."""
    h = CAP * SMALL * PT
    box = (p[0] - w / 2, p[1] - h / 2, p[0] + w / 2, p[1] + h / 2)
    c.label(p, f"\\smash{{{tex}}}\\vphantom{{\\mathrm{{H}}}}", pos="center", color=color, box=(w, h))
    # the frame of the figure has room for the subscripts
    c.path([(box[0], box[1] - (2.2 * PT if "_" in tex else 0)), (box[2], box[3])], color=None)
    return box


def _letters(c, p, sym: str, h: int = 0, side: str = "right", color=None) -> list[Box]:
    """An atom with its hydrogens: the symbol has its middle at p, and the hydrogens are at the side."""
    color = color or elements.word_colour(sym)
    p = np.asarray(p, float)
    tex, w = _symbol(sym)
    out = [_write(c, p, tex, w, color)]
    if h:
        tex, hw = _symbol("H", h)
        step = {"right": (w / 2 + hw / 2, 0), "left": (-w / 2 - hw / 2 - 0.2 * PT, 0),
                "up": (0, 9.2 * PT), "down": (0, -9.2 * PT)}[side]
        out.append(_write(c, p + step, tex, hw, color))
    return out


def _leave(p, q, boxes: list[Box], gap: float = GAP) -> float:
    """How far (cm) a line from p to q goes before it is clear of the boxes that it starts in."""
    d = _unit(np.asarray(q) - p)
    out, g = 0.0, gap * PT
    for x0, y0, x1, y1 in boxes:
        t0, t1 = 0.0, math.inf
        for k, lo, hi in ((0, x0 - g, x1 + g), (1, y0 - g, y1 + g)):
            if abs(d[k]) < 1e-9:
                if not lo < p[k] < hi:
                    t0, t1 = 1.0, 0.0
                continue
            a, b = sorted(((lo - p[k]) / d[k], (hi - p[k]) / d[k]))
            t0, t1 = max(t0, a), min(t1, b)
        if t0 < t1:
            out = max(out, t1)
    return out


# ---------------------------------------------------------------------------------------------- the main drawing
def skeletal(c, mol: Molecule, at=(0.0, 0.0), bond: float = BOND, h=(), letters=(), pairs=(), highlight=(),
             aromatic: str = "lines", numbers: bool = False, color=None, toward: dict | None = None) -> Drawn:
    """The skeletal formula: a corner is a carbon with its hydrogens, and each other atom has its letters. A centre
    with a hand in the SMILES (@ or @@) gets its wedge from the check of the places, so the picture and the record
    show the same hand.

    `at` is the place of the first atom. h are the numbers of the atoms (from 1, in the order of the SMILES) whose
    hydrogens are drawn as atoms. letters are carbons that show their letters, or "all". pairs are atoms that show
    their lone pairs, or "all" (each atom but carbon and hydrogen has them then). highlight are atoms: they and the
    bonds between them are in the accent, on a light band. aromatic="circle" draws a ring of one and a half bonds.
    numbers=True writes the number of each atom beside it, to help the writer. color is one colour for all letters."""
    if h:
        mol = mol.with_hydrogens(h)
    if not mol.xy:
        raise ValueError(f"{mol.smiles}: no layout. Draw a molecule from its record")
    c.fixed = 1.0
    first = np.asarray(mol.xy[0], float)
    d = Drawn(mol, [np.asarray(at, float) + bond * (np.asarray(p, float) - first) for p in mol.xy])
    lit = {n - 1 for n in highlight}
    dotted = _with_pairs(mol, pairs)
    showc = range(len(mol.atoms)) if letters == "all" else {n - 1 for n in letters}
    for i in sorted(lit):
        c.circle(d.at[i], 0.17, n=24, color=None, fill=tint("accent", 0.8), layer=FILL)
    for b in mol.bonds:
        if {b.a, b.b} <= lit:
            _band(c, d.at[b.a], d.at[b.b], 0.17)
    for i, a in enumerate(mol.atoms):
        near = mol._near(i)
        if a.symbol == "C" and not a.charge and not a.isotope and near and i not in showc and not mol._free(i) \
                and not _straight(mol, i):
            continue
        shade = "accent" if i in lit else color
        d.boxes[i] = _letters(c, d.at[i], a.symbol, a.h, _side(mol, i, i in dotted), shade)
        if a.isotope:
            w = 0.465 * 6 * len(str(a.isotope)) * PT
            x0, _, _, y1 = d.boxes[i][0]
            c.label((x0 - w / 2 - 0.3 * PT, y1 - 0.5 * PT), f"\\scriptstyle {a.isotope}", pos="center", box=(w, w),
                    color=shade or elements.word_colour(a.symbol))
    _bonds(c, d, bond, lit, aromatic)
    _electrons(c, d, dotted, toward or {}, color)
    if numbers:
        for i, p in enumerate(d.at):
            c.label(p, str(i + 1), pos=_free_angle(d, i), color="muted", gap=5 if i in d.boxes else 2)
    return d


def lewis(c, mol: Molecule, at=(0.0, 0.0), bond: float = LEWIS, h=None, highlight=(), color=None) -> Drawn:
    """The Lewis structure: a letter for each atom, a line for each shared pair, two dots for each lone pair, one dot
    for an unpaired electron, and the formal charges. The counts are the ones that the check of the record passed. h
    are the atoms whose hydrogens stand apart, all by default; the others keep them in their letters, as CH3."""
    faults = mole.lewis_faults(mol, mol.record.get("formula"), mol.record.get("charge"), mol.record.get("pairs"),
                               mol.record.get("open") or [n + 1 for n in range(len(mol.atoms))
                                                          if mol._around(n) < 8 and mol.atoms[n].symbol != "H"])
    if faults:
        raise ValueError(f"{mol.smiles}: " + "; ".join(faults))
    full = mol.with_hydrogens(h)
    return skeletal(c, full, at, bond, letters="all", pairs=[n + 1 for n in range(len(full.atoms))],
                    highlight=highlight, color=color)


def _with_pairs(mol: Molecule, pairs) -> set[int]:
    if pairs == "all":
        return {i for i, a in enumerate(mol.atoms) if a.symbol not in ("C", "H") or mol._free(i)}
    return {n - 1 for n in pairs} | {i for i in range(len(mol.atoms)) if _radical(mol, i)}


def _radical(mol: Molecule, i: int) -> bool:
    return mol.atoms[i].symbol in mole.VALENCE_ELECTRONS and mol._free(i) % 2 == 1


def _straight(mol: Molecule, i: int) -> bool:
    """A carbon between two bonds in one line has letters, except in a triple bond or in C=C=C, where the lines change
    at it."""
    near = mol._near(i)
    if len(near) != 2 or mol.atoms[i].h == 0:
        return False
    u, v = (np.subtract(mol.xy[j], mol.xy[i]) for j in near)
    return _apart(_angle(u), _angle(v)) > 170


def _side(mol: Molecule, i: int, dots: bool) -> str:
    """The side of the hydrogens of an atom: away from its bonds. An atom that stands alone and shows its electrons has
    them on the left, as H2O and H3C, so that the dots are beside the atom that owns them."""
    near = [_unit(np.subtract(mol.xy[j], mol.xy[i])) for j in mol._near(i)]
    if not near:
        if dots and mol._free(i):
            return "left"
        return "left" if mol.atoms[i].symbol in ("O", "S", "F", "Cl", "Br", "I") else "right"
    if len(near) == 1:
        return "left" if near[0][0] > 0.35 else "right"
    room = {s: min(_apart(_angle(v), t) for v in near) for s, t in
            (("right", 0), ("left", 180), ("up", 90), ("down", 270))}
    if room["right"] >= 65:
        return "right"
    return max(room, key=lambda s: room[s])


def _band(c, p, q, r: float):
    n = np.array([-(q - p)[1], (q - p)[0]]) / np.linalg.norm(q - p) * r
    c.path([p + n, q + n, q - n, p - n], color=None, closed=True, fill=tint("accent", 0.8), layer=FILL)


def _bonds(c, d: Drawn, bond: float, lit: set[int], aromatic: str):
    mol = d.mol
    rings = mol.rings()
    wedge = mole.wedges(mol) if any(a.stereo for a in mol.atoms) else {}
    if aromatic not in ("lines", "circle"):
        raise ValueError(f"aromatic is lines or circle, not {aromatic!r}")
    circled = []
    for r in rings:
        edges = [mol._bond(r[k], r[k - 1]) for k in range(len(r))]
        if aromatic == "circle" and all(b.aromatic for b in edges):
            circled += edges
            o = np.mean([d.at[i] for i in r], axis=0)
            size = min(np.linalg.norm((d.at[b.a] + d.at[b.b]) / 2 - o) for b in edges)
            c.circle(o, 0.68 * size, color="accent" if set(r) <= lit else "ink", width=LINE)
    for b in mol.bonds:
        ink = "accent" if {b.a, b.b} <= lit else "ink"
        i, j = (b.b, b.a) if (b.b, b.a) in wedge else (b.a, b.b)
        p, q = d.at[i], d.at[j]
        u = _unit(q - p)
        n = np.array([-u[1], u[0]])
        size = np.linalg.norm(q - p)
        s, e = p + _leave(p, q, d.boxes.get(i, [])) * u, q - _leave(q, p, d.boxes.get(j, [])) * u
        if size < _leave(p, q, d.boxes.get(i, [])) + _leave(q, p, d.boxes.get(j, [])) + 2 * PT:
            raise ValueError(f"{mol.smiles}: the letters of atoms {i + 1} and {j + 1} hide their bond")
        d.segments.append((s, e, i, j))
        up = wedge.get((i, j))
        if up == 1:
            c.path([s, e + WEDGE * PT * n, e - WEDGE * PT * n], color=ink, width=0.2, closed=True, fill=ink)
            continue
        if up == -1:
            count = max(5, round(np.linalg.norm(e - s) / (2.3 * PT)))
            for k in range(count):
                t = (k + 0.6) / (count - 0.4)
                m, half = s + t * (e - s), (0.35 + t * (WEDGE + 0.1 - 0.35)) * PT
                c.segment(m - half * n, m + half * n, color=ink, width=0.75)
            continue
        order = 1 if b in circled else b.order
        gap = OFFSET * bond
        if order == 1:
            c.segment(s, e, color=ink, width=LINE)
        elif order == 3:
            for k in (-1, 0, 1):
                c.segment(s + k * gap * 0.9 * n, e + k * gap * 0.9 * n, color=ink, width=LINE)
        elif order == 2:
            where = _inner(mol, i, j, rings, d)
            if where == 0:
                for k in (-0.5, 0.5):
                    c.segment(s + k * gap * n, e + k * gap * n, color=ink, width=LINE)
            else:
                cut = 0.62 * gap
                s2 = s if i in d.boxes else s + cut * u
                e2 = e if j in d.boxes else e - cut * u
                c.segment(s, e, color=ink, width=LINE)
                c.segment(s2 + where * gap * n, e2 + where * gap * n, color=ink, width=LINE)
        else:
            raise ValueError(f"{mol.smiles}: no drawing for a bond of order {order}")


def _inner(mol: Molecule, i: int, j: int, rings, d: Drawn) -> int:
    """The side of the second line of a double bond: +1 left of i to j, -1 right, 0 for two lines about the middle."""
    def side(p):
        v, w = d.at[j] - d.at[i], np.asarray(p) - d.at[i]
        return 1 if v[0] * w[1] - v[1] * w[0] > 0 else -1
    own = [r for r in rings if i in r and j in r and (r[r.index(i) - 1] == j or r[r.index(j) - 1] == i)]
    if own:
        best = min(own, key=lambda r: (-sum(mol._bond(r[k], r[k - 1]).aromatic for k in range(len(r))), len(r)))
        return side(np.mean([d.at[k] for k in best], axis=0))
    near = [k for k in mol._near(i) if k != j], [k for k in mol._near(j) if k != i]
    if not near[0] or not near[1]:
        lone = i if not near[0] else j
        if lone in d.boxes or not (near[0] or near[1]) or len(near[0] or near[1]) == 2:
            return 0
    if i in d.boxes and j in d.boxes:
        return 0
    total = sum(side(d.at[k]) for k in near[0] + near[1])
    return 1 if total >= 0 else -1


# ---------------------------------------------------------------------------------------------- charges and dots
def _taken(d: Drawn, i: int) -> list[float]:
    """The directions of an atom that are not free: its bonds and its hydrogens."""
    out = [_angle(d.at[j] - d.at[i]) for j in d.mol._near(i)]
    for b in d.boxes.get(i, [])[1:]:
        out.append(_angle(((b[0] + b[2]) / 2 - d.at[i][0], (b[1] + b[3]) / 2 - d.at[i][1])))
    return out


def _free_angle(d: Drawn, i: int) -> float:
    used = _taken(d, i)
    return max((t for t in range(0, 360, 15)), key=lambda t: min([_apart(t, u) for u in used] or [0]))


def _electrons(c, d: Drawn, shown: set[int], toward: dict, color):
    """The dots of the atoms `shown` and the formal charges, each in a free direction. toward is {index: angle}, the
    direction in which an arrow leaves the atom."""
    mol = d.mol
    for i, a in enumerate(mol.atoms):
        free = mol._free(i) if i in shown else 0
        things = [1] * (free % 2) + [2] * (free // 2)       # an arrow leaves from the first of them
        if not things and not a.charge:
            continue
        ink = color or elements.word_colour(a.symbol)
        used = _taken(d, i)
        places = _spread(used, len(things) + bool(a.charge), toward.get(i), bool(a.charge))
        if a.charge:
            sign = places.pop()
            number = str(abs(a.charge)) if abs(a.charge) > 1 else ""
            w = (0.55 * 7 + 0.465 * 7 * len(number)) * PT
            q = _outside(d, i, sign, w / 2, 0.24 * 7 * PT, 2.8 if things else 1.0)
            c.label(q, f"\\scriptstyle {number}{'+' if a.charge > 0 else '-'}", pos="center", color=ink,
                    box=(w, 0.6 * 7 * PT))
            d.signs.append((q[0] - w / 2, q[1] - 2 * PT, q[0] + w / 2, q[1] + 2 * PT))
        for n, t in zip(things, places, strict=True):
            m = _outside(d, i, t, 0.8 * PT, 0.8 * PT, 1.7)
            v = _turn(t + 90) * 1.75 * PT
            for p in ((m + v, m - v) if n == 2 else (m,)):
                c.path([p + (r * PT, s * PT) for r, s in ((-1, -1), (1, 1))], color=None)
                c.point(p, color=ink, r=0.85 if n == 2 else 1.0)
                d.dots.append(p)
            d.pairs.setdefault(i, []).append(m)


def _outside(d: Drawn, i: int, t: float, hw: float, hh: float, gap: float) -> np.ndarray:
    """The place in the direction t from the atom i for a thing of half size (hw, hh), just outside its letters."""
    p, u = d.at[i], _turn(t)
    r = 2.6 * PT
    while any(b[0] - gap * PT < p[0] + r * u[0] + hw and p[0] + r * u[0] - hw < b[2] + gap * PT
              and b[1] - gap * PT < p[1] + r * u[1] + hh and p[1] + r * u[1] - hh < b[3] + gap * PT
              for b in d.boxes.get(i, [])):
        r += 0.2 * PT
    return p + r * u


def _spread(used: list[float], n: int, toward: float | None, charge: bool) -> list[float]:
    """n directions as far as possible from the ones in use and from one another. The last one is for the charge when
    there is one: it can stand closer, and likes the upper right."""
    if n == 0:
        return []
    grid = [float(t) for t in range(0, 360, 15 if n < 4 else 30 if n > 4 else 15)]
    if toward is not None:
        grid = [t for t in grid if _apart(t, toward) > 40]
    best, score = None, -1e9
    pairs = n - charge
    for ts in itertools.combinations(grid, pairs - (toward is not None and pairs > 0)):
        full = ((toward,) if toward is not None and pairs else ()) + ts
        gaps = [_apart(a, b) for a, b in itertools.combinations(full, 2)] + [_apart(a, b) for a in full for b in used]
        near = min(gaps, default=180)
        if near < 40 and best is not None and near * 3 < score:
            continue
        value = 3 * min(near, 120) - 0.02 * sum(min(t % 90, 90 - t % 90) for t in full) + 0.02 * sum(
            _apart(t, 270) < 100 for t in full)
        if value > score:
            best, score = list(full), value
    if charge:
        around = [*used, *best]
        best.append(max((float(t) for t in range(0, 360, 5)), key=lambda t: (
            min(min([_apart(t, u) for u in around] or [180]), 42) - 0.05 * _apart(t, 45))))
    return best


# ---------------------------------------------------------------------------------------------- Newman projections
def newman(c, mol: Molecule, bond: tuple[int, int], torsion: tuple[int, int], angle: float, at=(0.0, 0.0),
           r: float = 0.5, turn: float = 0.0, highlight=()) -> Drawn:
    """The Newman projection along the bond (front, back), by the numbers of the two atoms. torsion=(a, b) are a group
    of the front atom and one of the back atom, and `angle` is the angle in degrees from a to b, clockwise as the reader
    sees it. 0 marks a hydrogen that is not an atom of the SMILES. The groups of a centre with a hand stand in the
    order of that hand. An angle near 0 is drawn 12 degrees off, so that the groups behind can be seen. turn turns the
    whole picture clockwise; the group a is at the top without it. highlight are groups in the accent."""
    front, back = (n - 1 for n in bond)
    if mol._bond(front, back) is None or mol._bond(front, back).order != 1:
        raise ValueError(f"{mol.smiles}: no single bond between atoms {bond[0]} and {bond[1]}")
    c.fixed = 1.0
    o = np.asarray(at, float)
    d = Drawn(mol, [o] * len(mol.atoms))
    ahead, behind = (_clockwise(mol, i, j, n - 1, i == front) for i, j, n in
                     ((front, back, torsion[0]), (back, front, torsion[1])))
    close = min(_apart(angle + 120 * k, 0) for k in range(3)) < 5
    c.circle(o, r, color="ink", width=LINE)
    front_boxes: list[Box] = []
    for groups, start, inner in ((ahead, 0.0, 0.0), (behind, angle + (12 if close else 0), r)):
        for k, g in enumerate(groups):
            t = 90 - turn - start - 120 * k
            u = _turn(t)
            sym, h, color = "H", 0, None
            if g >= 0:
                sym, h = mol.atoms[g].symbol, mol.atoms[g].h
                if len(mol._near(g)) > 1:
                    raise ValueError(f"{mol.smiles}: atom {g + 1} is a group with a chain of its own: name the whole "
                                     "group with a record of a smaller molecule")
            if g + 1 in highlight and g >= 0:
                color = "accent"
            side = "left" if u[0] < -0.3 else "right"
            if close and abs(u[0]) < 0.3:       # the letters of the two groups go away from each other
                side = "left" if (u[1] > 0) != bool(inner) else "right"
            w = _symbol(sym)[1]
            half = min(w / 2 / max(abs(u[0]), 1e-6), CAP * SMALL * PT / 2 / max(abs(u[1]), 1e-6)) + GAP * PT
            size = r + 0.42
            while close and inner and _meet(_letters(Canvas(), o + (size + half) * u, sym, h, side), front_boxes):
                size += 0.02         # the group behind stands farther out than the one in front of it
            end = o + size * u
            boxes = _letters(c, end + half * u, sym, h, side, color)
            if not inner:
                front_boxes += boxes
            c.segment(o + inner * u, end, color=color or "ink", width=LINE)
            d.boxes.setdefault(max(g, 0) if g >= 0 else front, []).extend(boxes)
            if g >= 0:
                d.at[g] = end
    c.circle(o, 0.7 * PT, n=12, color="ink", fill="ink", width=0.2, layer=MARK)
    return d


def _meet(some: list[Box], others: list[Box], m: float = 1.2 * PT) -> bool:
    return any(a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m
               for a in some for b in others)


def _clockwise(mol: Molecule, i: int, j: int, first: int, front: bool) -> list[int]:
    """The three groups of atom i besides atom j, clockwise as the reader sees them, from `first`. -1 is a hydrogen."""
    a = mol.atoms[i]
    groups = [k for k in mol._near(i) if k != j] + [mole.HYDROGEN] * a.h
    if len(groups) != 3:
        raise ValueError(f"{mol.smiles}: atom {i + 1} has {len(groups) + 1} neighbours, and a Newman projection needs "
                         "4")
    if a.stereo:
        # seen from j, the others run counterclockwise for the sign +1; the reader is opposite to j for the front atom
        order, sign = list(a.stereo[0]), a.stereo[1]
        k = order.index(j)
        rest = [x for x in order if x != j]
        seen = sign if k % 2 == 0 else -sign
        groups = rest if (seen == 1) == front else rest[::-1]
    if first not in groups:
        raise ValueError(f"{mol.smiles}: atom {first + 1} is not a group of atom {i + 1}")
    k = groups.index(first)
    return groups[k:] + groups[:k]


# ---------------------------------------------------------------------------------------------- arrows
def _bezier(p, a, b, q, n: int = 28) -> np.ndarray:
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t ** 2 * b + t ** 3 * q


def _hit(pts: np.ndarray, b: Box, m: float) -> int:
    return int(np.sum((pts[:, 0] > b[0] - m) & (pts[:, 0] < b[2] + m) & (pts[:, 1] > b[1] - m)
                      & (pts[:, 1] < b[3] + m)))


def _to_segment(pts: np.ndarray, p, q) -> np.ndarray:
    v = q - p
    t = np.clip(((pts - p) @ v) / max(float(v @ v), 1e-12), 0, 1)
    return np.linalg.norm(pts - (p + t[:, None] * v), axis=1)


def _starts(d: Drawn, a: mech.Arrow, index: dict[int, int]) -> list[tuple]:
    """The places where an arrow can start, each with its direction."""
    if len(a.start) == 1:
        i = index[a.start[0]]
        goal = d.at[index[next(n for n in a.end if n != a.start[0])]]
        spots = d.pairs.get(i) or []
        if not spots:
            raise ValueError(f"atom {a.start[0]} shows no electrons for {a}")
        m = min(spots, key=lambda p: _apart(_angle(p - d.at[i]), _angle(goal - d.at[i])))
        t = _angle(m - d.at[i])
        return [(m + 1.6 * PT * _turn(t + s), _turn(t + s)) for s in (0, -35, 35, -65, 65)]
    p, q = (d.at[index[n]] for n in a.start)
    seg = next(s for s in d.segments if {s[2], s[3]} == {index[n] for n in a.start})
    n = np.array([-(q - p)[1], (q - p)[0]]) / np.linalg.norm(q - p)
    wide = 3.4 if d.mol._bond(seg[2], seg[3]).order > 1 else 1.6
    return [((seg[0] + seg[1]) / 2 + s * wide * PT * n, s * n) for s in (1, -1)]


def _ends(d: Drawn, a: mech.Arrow, index: dict[int, int]) -> list[tuple]:
    """The places where an arrow can end, each with the direction from the place back along the arrow, and a cost."""
    def round_atom(i, toward, gap):
        out, used = [], _taken(d, i)
        for t in range(0, 360, 15):
            u = _turn(t)
            clear = min([_apart(t, x) for x in used] or [180])
            r = _leave(d.at[i], d.at[i] + u, d.boxes.get(i, []), gap) or gap * PT
            busy = any(np.linalg.norm(d.at[i] + r * u - x) < 4.5 * PT for x in d.dots)
            sign = any(_hit((d.at[i] + r * u)[None, :], b, 2 * PT) for b in d.signs)
            out.append((d.at[i] + r * u, u, (max(0, 50 - clear) + 0.35 * _apart(t, toward)) / 60 + 0.8 * busy + sign))
        return out
    if len(a.end) == 1:
        i = index[a.end[0]]
        away = _angle(d.at[i] - (d.at[index[a.start[0]]] + d.at[index[a.start[-1]]]) / 2)
        return [(p, u, w + 0.6 * (_apart(_angle(u), away) < 40)) for p, u, w in round_atom(i, away, 2.6)]
    m, n = (index[x] for x in a.end)
    p, q = d.at[m], d.at[n]
    side = np.array([-(q - p)[1], (q - p)[0]]) / np.linalg.norm(q - p)
    made = d.mol._bond(m, n)
    if made:
        wide = 4.2 if made.order > 1 else 2.8
        return [((p + q) / 2 + s * wide * PT * side, s * side, 0.0) for s in (1, -1)]
    if a.electrons == 1:       # two half arrows meet between the two atoms
        back = -1 if a.start == (min(a.end),) or a.start[0] == a.end[0] else 1
        u = _unit(q - p) if back == 1 else _unit(p - q)
        return [((p + q) / 2 + u * 1.5 * PT + s * 2 * PT * side, _unit(s * side + 0.5 * u), 0.0) for s in (1, -1)]
    old = [x for x in a.end if x not in a.start] or [a.end[1]]
    i = index[old[0]]
    j = n if i == m else m
    return round_atom(i, _angle(d.at[j] - d.at[i]), 2.4)


def push(c, d: Drawn, arrow: mech.Arrow, index: dict[int, int], color="accent", others: list | None = None):
    """A curved arrow on a drawing, in the clearest of the ways from its electrons to its end. The canvas draws it, and
    the check of the record has its two ends. The answer is the points of the curve."""
    others = [] if others is None else others
    hidden = {index[n] for n in arrow.start} if len(arrow.start) == 2 else set()
    best, score = None, math.inf
    for p, u in _starts(d, arrow, index):
        for q, v, extra in _ends(d, arrow, index):
            size = float(np.linalg.norm(q - p))
            if size < 2 * PT:
                continue
            for k in (0.4, 0.65, 0.95):
                reach = max(k * size, 7 * PT)
                pts = _bezier(p, p + reach * u, q + reach * v, q)
                length = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
                turn = np.diff(np.unwrap(np.arctan2(*np.diff(pts, axis=0).T[::-1])))
                bend = float(np.sum(np.abs(turn)))
                cost = extra + 0.7 * length + 0.9 * max(0.0, 0.7 - bend) + 0.35 * max(0.0, bend - 2.4)
                cost += 1.6 * float(np.sum(np.abs(turn)) - abs(np.sum(turn)))           # a bend and a bend back
                cost += 0.6 * max(0.0, 0.75 - length) * 2
                for boxes in d.boxes.values():
                    cost += sum(0.5 * _hit(pts[2:-2], b, 1.2 * PT) for b in boxes)
                cost += sum(0.4 * _hit(pts[2:-2], b, 0.8 * PT) for b in d.signs)
                for s, e, i, j in d.segments:
                    inside = pts[4:-3] if {i, j} == hidden else pts[1:-1]
                    cost += 0.3 * float(np.sum(_to_segment(inside, s, e) < 1.4 * PT))
                for x in d.dots:
                    cost += 0.3 * float(np.sum(np.linalg.norm(pts[3:] - x, axis=1) < 2 * PT))
                for o in others:
                    gap = np.min(np.linalg.norm(pts[:, None] - o[None], axis=2), axis=1)
                    cost += 0.25 * float(np.sum(gap < 2.2 * PT)) if arrow.electrons == 2 else 0.0
                if cost < score:
                    best, score = pts, cost
    if best is None:
        raise ValueError(f"no room for {arrow}")
    _tipped(c, best, color, half=arrow.electrons == 1)
    others.append(best)
    return best


def _tipped(c, pts: np.ndarray, color, width: float = 0.9, half: bool = False):
    """A curve with a tip at its end, or with half a tip on its outer side."""
    size, wide = 5.2 * PT, 1.9 * PT
    q = pts[-1]
    far = np.linalg.norm(pts - q, axis=1)
    k = max(1, int(np.max(np.nonzero(far >= 0.75 * size)[0], initial=1)))
    u = _unit(q - pts[k])
    n = np.array([-u[1], u[0]])
    c.path([*pts[:k + 1], q - 0.72 * size * u], color=color, width=width, layer=MARK)
    if half:
        chord = _unit(pts[-1] - pts[0])
        middle = pts[len(pts) // 2] - pts[0]
        outer = 1 if chord[0] * middle[1] - chord[1] * middle[0] > 0 else -1
        tip = [q, q - size * u + outer * 1.25 * wide * n, q - 0.72 * size * u]
        c.path([q - 0.8 * size * u, q], color=color, width=width * 0.8, layer=MARK)
    else:
        tip = [q, q - size * u + wide * n, q - 0.72 * size * u, q - size * u - wide * n]
    c.path(tip, color=None, fill=color, closed=True, layer=MARK)


def reaction_arrow(c, p, sign: str = "->", length: float = 1.0, above: str = "", below: str = "") -> Box:
    """The arrow of a reaction from the point p to the right: "->", "<=>" for an equilibrium, or "<->" between two
    drawings of one molecule."""
    p = np.asarray(p, float)
    x, y = p
    ink = {"color": "ink", "width": 0.7}
    if sign == "->":
        c.path([p, (x + length, y)], arrow="->", **ink)
    elif sign == "<->":
        c.path([p, (x + length, y)], arrow="<->", **ink)
    elif sign == "<=>":
        for s in (1, -1):
            e = 1.6 * PT * s
            a, b = (x, y + e), (x + length, y + e)
            q = b if s == 1 else a
            c.path([a, b], **ink)
            c.path([q, (q[0] - s * 4 * PT, q[1] + s * 2.4 * PT)], **ink)
    else:
        raise ValueError(f"the sign is ->, <=> or <->, not {sign!r}")
    for words, pos in ((above, "above"), (below, "below")):
        if words:
            c.text((x + length / 2, y), words, pos=pos, gap=4)
    return (x, y - 0.1, x + length, y + 0.1)


def row(c, items: list, at=(0.0, 0.0), gap: float = 0.3, draw=None, **kw) -> list[Drawn]:
    """Molecules and signs from left to right, with their middles on one line: row(c, [a, "+", b, "->", p]). A sign is
    "+", "->", "<=>" or "<->"; ("->", "words above") writes over it. draw is the drawing of a molecule, `skeletal` by
    default, and the other arguments go to it. The atoms on the two sides of "->" and "<=>" must balance: a coefficient
    is a number in the list before its molecule."""
    draw = draw or skeletal
    balance(items)
    x, y = float(at[0]), float(at[1])
    out = []
    for it in items:
        if isinstance(it, Molecule):
            d = _place(c, x, y, lambda cc, p, it=it: draw(cc, it, at=p, **kw))
            out.append(d)
            x = d.box[2] + gap
            continue
        words = ""
        if isinstance(it, tuple):
            it, words = it
        if isinstance(it, int):
            w = 0.465 * SMALL * len(str(it)) * PT
            _write(c, (x + w / 2, y), str(it), w, "ink")
            x += w + 0.4 * gap
        elif it == "+":
            w = 0.55 * SMALL * PT
            c.label((x + w / 2, y), "+", pos="center", box=(w, w))
            x += w + gap
        else:
            x = reaction_arrow(c, (x, y), it, above=words)[2] + gap
    return out


def _place(c, x: float, y: float, draw) -> Drawn:
    """Draw with the left side of the drawing at x and its middle at the height y."""
    b = draw(Canvas(), (0.0, 0.0)).box
    return draw(c, (x - b[0], y - (b[1] + b[3]) / 2))


def balance(items: list):
    """Stop when the atoms or the charge on the two sides of a reaction differ."""
    sides, times = [{}], 1
    for it in items:
        it = it[0] if isinstance(it, tuple) else it
        if isinstance(it, int):
            times = it
        elif isinstance(it, Molecule):
            for s, n in [*it.counts.items(), ("the charge", it.charge)]:
                sides[-1][s] = sides[-1].get(s, 0) + times * n
            times = 1
        elif it in ("->", "<=>", "<->"):
            sides.append({})
    for a, b in itertools.pairwise(sides):
        for s in sorted({*a, *b}):
            if a.get(s, 0) != b.get(s, 0):
                raise ValueError(f"the sides do not balance: {s} is {a.get(s, 0)} on one side and {b.get(s, 0)} on "
                                 "the other")


def state(c, m: mech.Mechanism, k: int, at=(0.0, 0.0), bond: float = LEWIS, arrows: bool = True, letters=(),
          pairs="all") -> Drawn:
    """The state k (from 1) of a mechanism, with its arrows in the accent. letters are the numbers of the carbons that
    show their letters. The atoms have the numbers of the record."""
    s = m.states[k - 1]
    toward = {}
    for a in s.arrows if arrows else ():
        if len(a.start) == 1:
            i = s.index[a.start[0]]
            goal = s.index[next(n for n in a.end if n != a.start[0])]
            v = np.subtract(s.mol.xy[goal], s.mol.xy[i])
            if s.mol._bond(i, goal):       # a pair that makes a double bond stands beside the bond
                used = [_angle(np.subtract(s.mol.xy[j], s.mol.xy[i])) for j in s.mol._near(i)]
                v = _turn(max((_angle(v) + 75, _angle(v) - 75), key=lambda t: (min(_apart(t, u) for u in used), t)))
            toward[i] = _angle(v)
    shown = [s.index[n] + 1 for n in letters if n in s.index] if letters != "all" else "all"
    if pairs not in ("all", ()):
        pairs = [s.index[n] + 1 for n in pairs if n in s.index]
    d = skeletal(c, s.mol, at, bond, letters=shown, pairs=pairs, toward=toward)
    drawn: list = []
    for a in s.arrows if arrows else ():
        push(c, d, a, s.index, others=drawn)
    return d


def steps(c, m: mech.Mechanism, rows: tuple[int, ...] | None = None, at=(0.0, 0.0), gap: float = 0.35,
          leading: float = 0.45, **kw) -> list[Drawn]:
    """The whole mechanism: its states from left to right with the signs between them. rows are the numbers of states in
    each line, as (2, 1); a sign that starts a line leads from the line above. The words `name` of a state are under
    it."""
    rows = rows or (len(m.states),)
    if sum(rows) != len(m.states):
        raise ValueError(f"rows has {sum(rows)} states, and the mechanism has {len(m.states)}")
    out, k = [], 0
    top = float(at[1])
    for n in rows:
        boxes = []
        for j in range(k, k + n):
            trial = Canvas()
            state(trial, m, j + 1, **kw)
            x0, x1, y0, y1 = trial.bbox()
            boxes.append((x0, x1, y0, y1))
        high = max((y1 - y0) / 2 for *_, y0, y1 in boxes)
        y, x = top - high, float(at[0])
        for j, (x0, x1, y0, y1) in zip(range(k, k + n), boxes, strict=True):
            if j:
                x = reaction_arrow(c, (x, y), m.states[j - 1].then, 0.9)[2] + gap
            out.append(state(c, m, j + 1, (x - x0, y - (y0 + y1) / 2), **kw))
            if m.states[j].name:
                c.text((x + (x1 - x0) / 2, y - high), m.states[j].name, pos="below", gap=3)
            x += x1 - x0 + gap
        named = any(m.states[j].name for j in range(k, k + n))
        top = y - high - leading - (0.4 if named else 0)
        k += n
    return out


def alt(mol: Molecule) -> str:
    """The first words of the alt text of a structure, from its record: the name and the formula. The program adds what
    the picture shows."""
    text = f"{mol.name}, {mol.formula}"
    if mol.charge:
        text += f" with the charge {mole.signed(mol.charge)}"
    return re.sub(r"\s+", " ", text)


__all__ = ["BOND", "LEWIS", "Drawn", "alt", "balance", "lewis", "mechanism", "newman", "push", "reaction_arrow", "row",
           "skeletal", "state", "steps", "structure", "style"]
