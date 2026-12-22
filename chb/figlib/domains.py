"""The groups of electrons round an atom: clouds that keep apart, lone pairs as lobes, angles and dipole arrows, on a
molecule that stands in space.

    from chb.figlib import WIDE, domains, figure, molecules

    @figure("p1-11-water", size=(WIDE, 1.8), panels=2, share=False, kind="molecule-3d")
    def water(a, b):
        domains.groups(a, 4, 2, turn=20, tilt=10)                       # four groups, and two of them are lone pairs
        mol = molecules.structure("structures/water.yaml")
        domains.molecule(b, mol, turn=20, tilt=10, angles=[(2, 1, 3)], arrows={(1, 2): 1.51, (1, 3): 1.51}, total=True)

The view is that of `models`: x goes right, y goes up, z comes toward the reader, `turn` is about the upright axis and
`tilt` then brings the top toward the reader, in degrees. A unit of the canvas is a centimetre, and `scale` is the
centimetres for one angstrom.

A lobe says where a lone pair is, and that it takes room. It is not the surface of a density. A dipole arrow goes from
the negative end to the positive end, as IUPAC has it. Atoms
have the numbers of the record, from 1, and the hydrogens that the record does not write come after them.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from .. import molecule as mo
from . import elements, models, style

LENGTH, WIDTH = 1.15, 0.36       # a lobe in angstroms: from the nucleus to its end, and the radius of its round end
ONE = 0.27                       # the radius of a lobe with a single electron
BOND = 1.3                       # the bonds of `groups` in angstroms
TOP = 1e6                        # the depth of the things that lie on the picture and not in it

# (groups, lone pairs): the arrangement of the groups, and the shape that the atoms make
NAMES = {
    (2, 0): ("linear", "linear"),
    (3, 0): ("trigonal planar", "trigonal planar"), (3, 1): ("trigonal planar", "bent"),
    (4, 0): ("tetrahedral", "tetrahedral"), (4, 1): ("tetrahedral", "trigonal pyramidal"),
    (4, 2): ("tetrahedral", "bent"),
    (5, 0): ("trigonal bipyramidal", "trigonal bipyramidal"), (5, 1): ("trigonal bipyramidal", "seesaw"),
    (5, 2): ("trigonal bipyramidal", "T-shaped"), (5, 3): ("trigonal bipyramidal", "linear"),
    (6, 0): ("octahedral", "octahedral"), (6, 1): ("octahedral", "square pyramidal"),
    (6, 2): ("octahedral", "square planar"),
}


def names(n: int, lone: int = 0) -> tuple[str, str]:
    """The name of the arrangement of n groups, and the name of the shape when `lone` of them are lone pairs."""
    if (n, lone) not in NAMES:
        raise ValueError(f"no shape has {n} groups with {lone} lone pairs (2 to 6 groups, and two or more atoms)")
    return NAMES[n, lone]


def directions(n: int, lone: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """The unit vectors of the bonds and of the lone pairs for n equal groups at their best places. Of five groups, a
    lone pair takes a place on the triangle, and the second one of six is across from the first."""
    names(n, lone)

    def round_y(k: int, y: float = 0.0, start: float = 0.0) -> list:
        s = math.sqrt(1 - y * y)
        return [(s * math.sin(a), y, s * math.cos(a)) for a in np.radians(start + 360 / k * np.arange(k))]

    if n == 2:
        all_ = [(1, 0, 0), (-1, 0, 0)]
    elif n == 3:                                 # flat on the page, and a lone pair is the one that goes up
        all_ = [(math.sin(a), math.cos(a), 0) for a in np.radians([0, 120, 240])]
    elif n == 4 and lone == 2:                   # the two bonds lie on the page, below
        s, k = math.sqrt(2 / 3), math.sqrt(1 / 3)
        all_ = [(0, k, s), (0, k, -s), (-s, -k, 0), (s, -k, 0)]
    elif n == 4:
        all_ = [(0, 1, 0), *round_y(3, -1 / 3, start=-10)]
    elif n == 5:
        all_ = [*round_y(3, start=70), (0, 1, 0), (0, -1, 0)]
    else:
        all_ = [(0, 1, 0), (0, -1, 0), *round_y(4)]
    all_ = np.array(all_, float)
    return all_[lone:], all_[:lone]


def energy(points) -> float:
    """The sum of 1/r over the pairs of points: the push of equal points on a sphere."""
    p = np.asarray(points, float)
    i, j = np.triu_indices(len(p), 1)
    return float((1 / np.linalg.norm(p[i] - p[j], axis=1)).sum())


@cache
def _spread(fixed: tuple, n: int) -> np.ndarray:
    fixed_ = np.array(fixed, float).reshape(-1, 3)
    rng, best = np.random.default_rng(1), None
    for _ in range(12):                          # from several starts, because a start can end in a poor place
        p = rng.normal(size=(n, 3))
        p /= np.linalg.norm(p, axis=1, keepdims=True)
        step, now = 0.2, energy([*fixed_, *p])
        while step > 1e-9:
            every = np.concatenate([fixed_, p])
            d = p[:, None] - every[None]
            r = np.linalg.norm(d, axis=2)
            r[r == 0] = np.inf
            push = (d / r[..., None] ** 3).sum(axis=1)
            push -= (push * p).sum(axis=1, keepdims=True) * p
            q = p + step * push
            q /= np.linalg.norm(q, axis=1, keepdims=True)
            then = energy([*fixed_, *q])
            if then < now - 1e-14:
                p, now, step = q, then, 1.2 * step
            else:
                step /= 2
        if best is None or now < best[0] - 1e-9:
            best = (now, p)
    return best[1]


def spread(fixed, n: int) -> np.ndarray:
    """The best places for n more groups round an atom whose other groups are the unit vectors `fixed`."""
    return _spread(tuple(tuple(round(float(x), 9) for x in v) for v in fixed), n) if n else np.zeros((0, 3))


def lone(mol: mo.Molecule, atoms="centre") -> dict[int, tuple[np.ndarray, int]]:
    """The lone groups of a record with places in space: for each atom, the unit vectors, and how many of them, at the
    end of the list, are a single electron. atoms is "centre" for the atoms with two or more neighbours, "all", or a
    list of numbers. The directions are the best ones beside the measured bonds: they are a model and no measurement."""
    full, places = mo.solid(mol)
    places = np.array(places)
    out = {}
    for n, a in enumerate(full.atoms, start=1):
        near = [j - 1 for j in full.neighbours(n)]
        if a.symbol == "H" or not (len(near) > 1 if atoms == "centre" else atoms == "all" or n in atoms):
            continue
        pairs, single = full.lone_pairs(n), full.unpaired(n)
        if pairs + single:
            d = places[near] - places[n - 1]
            out[n] = (spread(d / np.linalg.norm(d, axis=1, keepdims=True), pairs + single), single)
    return out


def dipole(mol: mo.Molecule, arrows: dict[tuple[int, int], float]) -> np.ndarray:
    """The sum of the arrows of `molecule` as a vector in the axes of the record, in the unit of the numbers."""
    return _sum(np.array(mo.solid(mol)[1]), arrows)


def _sum(places, arrows: dict) -> np.ndarray:
    return sum((size * _unit(places[j - 1] - places[i - 1]) for (i, j), size in arrows.items()), np.zeros(3))


def angle(mol: mo.Molecule, i: int, centre: int, j: int) -> float:
    """The angle between two bonds of a record, in degrees, from its places in space."""
    p = np.array(mo.solid(mol)[1])
    return _angle(_unit(p[i - 1] - p[centre - 1]), _unit(p[j - 1] - p[centre - 1]))


def _angle(u, v) -> float:
    return math.degrees(math.atan2(np.linalg.norm(np.cross(u, v)), float(np.dot(u, v))))


def _unit(v) -> np.ndarray:
    return np.asarray(v, float) / np.linalg.norm(v)


# ------------------------------------------------------------------------------------------------- the parts
def outline(p, q, r: float, n: int = 40) -> np.ndarray:
    """The outline on the page of a drop: the point p, and the ball of radius r about q."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    far = np.linalg.norm(p - q)
    if far <= r * 1.02:                          # the drop points at the reader or away
        t = np.linspace(0, 2 * math.pi, n, endpoint=False)
        return q + r * np.stack([np.cos(t), np.sin(t)], axis=1)
    back, half = math.atan2(*(p - q)[::-1]), math.acos(r / far)
    t = np.linspace(back + half, back + 2 * math.pi - half, n)
    return np.concatenate([[p], q + r * np.stack([np.cos(t), np.sin(t)], axis=1)])


def lobe(c, at_atom, direction, view: dict, electrons: int = 2, fill: str = "accent", length: float = LENGTH,
         width: float | None = None, opacity: float = 0.3) -> tuple:
    """One group as a drop with its electrons as dots: the depth, and the function that draws it."""
    width = width or (WIDTH if electrons != 1 else ONE)
    p, d = np.asarray(at_atom, float), _unit(direction)
    tip, _, _ = models._place(p + 0.1 * d, **view)
    mid, z, f = models._place(p + (length - width) * d, **view)
    r = view["scale"] * f * width

    def draw():
        c.path(outline(tip, mid, r), closed=True, fill=fill, color=None, opacity=opacity)
        c.path(outline(tip, mid, r), closed=True, color="ink", width=0.6)
        if electrons:
            along = mid - tip
            across = _unit([-along[1], along[0]]) if np.linalg.norm(along) > 0.3 * r else np.array([1.0, 0.0])
            for s in (-1, 1) if electrons == 2 else (0,):
                c.circle(mid + 0.4 * s * r * across, 0.035, n=20, fill="ink", color=None)

    return z, draw


def _arc(c, centre, u, v, view: dict, r: float, text: str | None):
    """The parts of the mark of an angle in space: an arc from the direction u to v, and its label."""
    t = math.radians(_angle(u, v))
    if not 1e-3 < t < math.pi - 1e-3:
        raise ValueError("a straight angle has no arc: say 180 degrees in the caption")
    way = [(math.sin((1 - s) * t) * u + math.sin(s * t) * v) / math.sin(t) for s in np.linspace(0, 1, 25)]
    pts = [models._place(centre + r * w, **view)[0] for w in way]
    here, _, _ = models._place(centre, **view)
    out = pts[12] - here
    out = _unit(out) if np.linalg.norm(out) > 0.05 else np.array([0.0, -1.0])

    def draw():
        c.path(pts, color="ink", width=0.6)
        if text:
            c.label(pts[12] + 0.02 * out, text, pos=math.degrees(math.atan2(out[1], out[0])))

    return TOP, draw


def _marks(c, places, view: dict, angles) -> list:
    out = []
    for i, centre, j, *more in angles:
        p = places[centre - 1]
        u, v = _unit(places[i - 1] - p), _unit(places[j - 1] - p)
        text = more[0] if more else f"{_angle(u, v):.1f}^\\circ"
        out.append(_arc(c, p, u, v, view, more[1] if len(more) > 1 else 0.7, text))
    return out


def _arrows(c, places, view: dict, arrows: dict, total, debye: float, gap: float, flip) -> list:
    """The dipole arrows: one beside each bond, in ink, and their sum in the accent."""
    scale = view["scale"]
    on_page = [models._place(p, **view)[0] for p in places]
    middle, out = np.mean(on_page, axis=0), []
    for (i, j), size in arrows.items():
        if size < 0:
            raise ValueError(f"the arrow {(i, j)} has the size {size}: give the bond from its negative end, {(j, i)}")
        p, q = places[i - 1], places[j - 1]
        d, m = _unit(q - p), (p + q) / 2
        a, b = (models._place(m + s * debye * size / 2 * d, **view)[0] for s in (-1, 1))
        if np.linalg.norm(b - a) < 0.08:         # it points at the reader, or it has no size
            continue
        across = _unit([(b - a)[1], (a - b)[0]])
        out_ = float(np.dot(across, (a + b) / 2 - middle))
        if out_ < 0 if abs(out_) > 0.05 * scale else tuple(across[::-1]) < (0, 0):      # above, in a straight molecule
            across = -across
        across = -across if (i, j) in flip else across
        shift = gap * scale * across
        out.append((TOP, lambda a=a + shift, b=b + shift: c.arrow(a, b, width=1.0)))
    if total:
        whole = _sum(places, arrows)
        start, shift = total if isinstance(total, tuple) else (min(arrows)[0], (0.0, 0.0))
        if np.linalg.norm(whole) > 1e-6:
            d = _unit(whole)
            a, b = (models._place(places[start - 1] + s * d, **view)[0] + np.asarray(shift, float)
                    for s in (0.42, 0.42 + debye * np.linalg.norm(whole)))
            out.append((TOP, lambda: c.arrow(a, b, color="accent", width=2.0)))
    return out


# ------------------------------------------------------------------------------------------------- the pictures
def molecule(c, mol: mo.Molecule, turn: float = 0.0, tilt: float = 0.0, scale: float = 0.8, at=(0.0, 0.0),
             lobes="centre", angles=(), arrows: dict | None = None, total=False, debye: float = 0.6, gap: float = 0.55,
             flip=(), more: list = ()):
    """`models.molecule` with the lone pairs of its atoms as lobes, and with angles and dipole arrows.

    lobes is "centre" (each atom with two or more neighbours), "all", a list of atoms, or () for none. angles has
    triples of atoms (end, centre, end), and after them a text and a radius in angstroms if you like: without a text the
    label is the angle of the record. arrows has a number for each bond, as {(1, 2): 1.51}: the arrow goes from the
    first atom, the negative end, to the second, `debye` angstroms long for each unit, `gap` angstroms beside the bond
    on the outside, or on the other side for a bond in `flip`. total draws their sum, computed: True, or (atom, (x, y))
    for the atom where it starts and a shift in centimetres."""
    view = {"turn": turn, "tilt": tilt, "at": at, "scale": scale}
    places = np.array(mo.solid(mol)[1])
    parts = list(more)
    for i, (found, single) in lone(mol, lobes).items():
        for k, d in enumerate(found):
            parts.append(lobe(c, places[i - 1], d, view, 1 if k >= len(found) - single else 2))
    parts += _marks(c, places, view, angles)
    if arrows:
        parts += _arrows(c, places, view, arrows, total, debye, gap, set(flip))
    models.molecule(c, mol, turn, tilt, scale, at, more=parts)


def groups(c, n: int, lone: int = 0, turn: float = 20.0, tilt: float = 12.0, scale: float = 0.8, at=(0.0, 0.0),
           centre: str = "A", ends: str | list[str] = "X", clouds: bool = False, lobes: bool = True, angles=(),
           places: np.ndarray | None = None):
    """An atom with n groups at their best places, and `lone` of them are lone pairs. centre and ends are symbols of
    elements, which get their colours, or other letters, as A and X, on white balls. clouds draws each group as a drop
    with two electrons and no atom at its end: the picture of the balloons. lobes=False leaves the lone pairs out: the
    atoms that give the shape its name. angles has pairs of bonds, as (1, 2), with a text after them if you like. places
    has other unit vectors, for the bonds and then for the lone pairs."""
    bonds, free = directions(n, lone) if places is None else (np.asarray(places)[:n - lone],
                                                              np.asarray(places)[n - lone:])
    view = {"turn": turn, "tilt": tilt, "at": at, "scale": scale}
    ends = [ends] * len(bonds) if isinstance(ends, str) else list(ends)
    if len(ends) != len(bonds):
        raise ValueError(f"{len(ends)} symbols for {len(bonds)} bonds")
    zero = np.zeros(3)
    balls = [(zero, centre, models.radius(centre))]
    parts = []
    for d, symbol in zip(bonds, ends, strict=True):
        if clouds:
            parts.append(lobe(c, zero, d, view, fill="ink", opacity=0.12, length=1.5, width=0.45))
            continue
        r = 0.3 if symbol != "H" else models.radius("H")
        a, b = (models._place(s * d, **view)[0] for s in (0.36, BOND - r))
        parts.append((models.view(d * BOND / 2, turn, tilt)[2], lambda a=a, b=b: c.segment(a, b, width=1.1)))
        balls.append((BOND * d, symbol, r))
    if lobes:
        size = {"length": 1.5, "width": 0.45} if clouds else {}
        parts += [lobe(c, zero, d, view, **size) for d in free]
    parts += [_ball(c, *ball, view, balls) for ball in balls]
    marks = [(i, len(bonds) + 1, j, *more) for i, j, *more in angles]
    parts += _marks(c, np.concatenate([BOND * bonds, [zero]]), view, marks)
    c.fixed = 1.0
    models._paint(parts)


def _ball(c, p, symbol: str, r: float, view: dict, others: list) -> tuple:
    q, z, f = models._place(p, **view)
    r *= view["scale"] * f

    def covered() -> bool:                       # a letter goes on top of the whole drawing
        for p2, _, r2 in others:
            q2, z2, f2 = models._place(p2, **view)
            if z2 > z + 1e-9 and np.linalg.norm(q2 - q) < view["scale"] * f2 * r2 + 0.4 * r:
                return True
        return False

    def draw():
        letters = r >= (models.LETTER if symbol in elements.SYMBOLS else 0.14) and not covered()
        if symbol in elements.SYMBOLS:
            mark = "mark" if elements.element(symbol).mark and not covered() else "none"
            elements.atom(c, q, symbol, r, "symbol" if letters else mark)
            return
        c.circle(q, r, n=36, fill="white", color="ink", width=style.CONSTR)
        if symbol and letters:
            c.label(q, f"\\mathrm{{{symbol}}}", pos="center", size="footnotesize")

    return z, draw
