"""Crystals from their lattice: the sites of a cell, the atoms that belong to it, the neighbours, and the picture.

A crystal is a cell and a basis, and all else is computed. The count of atoms goes two ways, by the basis and by the
shares of the sites on the walls of the cell (a corner is shared by eight cells), and the two must agree.
"""

from __future__ import annotations

import itertools
import math
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from . import elements, style
from .particles import atoms_of, split_charge

EPS = 1e-6


@dataclass(frozen=True)
class Crystal:
    """basis is a list of (species, (x, y, z)) in parts of the cell, from 0 up to 1. cell has the three edges as rows,
    in units of the edge a; the default is a cube."""
    basis: tuple
    cell: tuple = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

    def __post_init__(self):
        for s, p in self.basis:
            if len(atoms_of(s)) != 1:
                raise ValueError(f"{s} is not one atom or an ion of one atom")
            if not all(-EPS <= x < 1 - EPS for x in p):
                raise ValueError(f"{s} at {p} is outside the cell: use parts from 0 up to 1")

    def place(self, p) -> np.ndarray:
        """The position of a point of the cell, in units of a."""
        return np.asarray(p, float) @ np.asarray(self.cell, float)

    @property
    def volume(self) -> float:
        return float(abs(np.linalg.det(np.asarray(self.cell, float))))


CORNER = ((0.0, 0.0, 0.0),)
BODY = (*CORNER, (0.5, 0.5, 0.5))
FACES = (*CORNER, (0.5, 0.5, 0.0), (0.5, 0.0, 0.5), (0.0, 0.5, 0.5))
TETRA = tuple((x + 0.25, y + 0.25, z + 0.25) for x, y, z in FACES)


def _of(s, sites):
    return tuple((s, p) for p in sites)


def simple_cubic(s: str) -> Crystal:
    return Crystal(_of(s, CORNER))


def bcc(s: str) -> Crystal:
    """The body-centred cubic structure, as iron at room temperature."""
    return Crystal(_of(s, BODY))


def fcc(s: str) -> Crystal:
    """The face-centred cubic structure, as copper."""
    return Crystal(_of(s, FACES))


def hcp(s: str) -> Crystal:
    """Hexagonal close packing, with the height of the cell for balls that touch."""
    h = math.sqrt(8 / 3)
    return Crystal(_of(s, (CORNER[0], (1 / 3, 2 / 3, 0.5))), ((1, 0, 0), (-0.5, math.sqrt(3) / 2, 0), (0, 0, h)))


def diamond(s: str) -> Crystal:
    return Crystal(_of(s, FACES + TETRA))


def rock_salt(a: str = "Na+", b: str = "Cl-") -> Crystal:
    """The structure of sodium chloride: b on the corners and the faces, a on the edges and in the middle."""
    return Crystal(_of(b, FACES) + _of(a, tuple(((x + 0.5) % 1, y, z) for x, y, z in FACES)))


def caesium_chloride(a: str = "Cs+", b: str = "Cl-") -> Crystal:
    return Crystal(((b, CORNER[0]), (a, (0.5, 0.5, 0.5))))


def zinc_blende(a: str = "Zn^2+", b: str = "S^2-") -> Crystal:
    return Crystal(_of(b, FACES) + _of(a, TETRA))


# ---------------------------------------------------------------------------------------------- counts
def sites(crystal: Crystal, cells=(1, 1, 1)) -> list[tuple[str, tuple[float, float, float]]]:
    """Every site in a block of cells, with the sites on all its walls, in parts of the cell."""
    out = []
    for s, p in crystal.basis:
        for t in itertools.product(*(range(n + 1) for n in cells)):
            q = tuple(x + k for x, k in zip(p, t, strict=True))
            if all(x <= n + EPS for x, n in zip(q, cells, strict=True)):
                out.append((s, q))
    return out


def share(p, cells=(1, 1, 1)) -> Fraction:
    """The part of a site that belongs to the block: 1 inside, 1/2 on a face, 1/4 on an edge, 1/8 at a corner."""
    walls = sum(abs(x) < EPS or abs(x - n) < EPS for x, n in zip(p, cells, strict=True))
    return Fraction(1, 2 ** walls)


def counted(crystal: Crystal, cells=(1, 1, 1)) -> dict[str, int]:
    """The atoms that belong to the block of cells, by the shares of its sites. It must be the count of the basis."""
    out: Counter = Counter()
    for s, p in sites(crystal, cells):
        out[s] += share(p, cells)
    basis = Counter(s for s, _ in crystal.basis)
    if any(out[s] != n * math.prod(cells) for s, n in basis.items()):
        raise ValueError(f"the shares give {dict(out)} and the basis {dict(basis)}")
    return {s: int(out[s]) for s in basis}


def neighbours(crystal: Crystal, k: int = 0, reach: int = 2) -> tuple[int, float, dict[str, int]]:
    """The nearest neighbours of the atom k of the basis: how many, how far in units of a, and of which species."""
    here = crystal.place(crystal.basis[k][1])
    far = []
    for s, p in crystal.basis:
        for t in itertools.product(range(-reach, reach + 1), repeat=3):
            d = float(np.linalg.norm(crystal.place(np.asarray(p) + t) - here))
            if d > EPS:
                far.append((d, s))
    near = min(far)[0]
    kinds = Counter(s for d, s in far if d < near + 1e-4)
    return sum(kinds.values()), near, dict(kinds)


def packing(crystal: Crystal) -> float:
    """The part of space that equal balls fill when the nearest ones touch."""
    r = neighbours(crystal)[1] / 2
    return len(crystal.basis) * 4 / 3 * math.pi * r ** 3 / crystal.volume


# ---------------------------------------------------------------------------------------------- pictures
def draw(c, crystal: Crystal, cells=(1, 1, 1), r=0.14, show: str = "symbol", bonds: bool = True, edges: bool = True,
         charge: bool = True) -> dict[str, int]:
    """The block of cells through the camera of the canvas (view=(azimuth, elevation) of the figure). r is the radius
    of the balls in units of a, one number or a map {species: r}. bonds joins the nearest neighbours. The parts are
    drawn from back to front, and a ball that another one covers has no letters. Gives the count of counted()."""
    if c.camera is None:
        raise ValueError("a crystal needs a camera: give the figure view=(azimuth, elevation)")
    size = (lambda s: r[s]) if isinstance(r, dict) else (lambda s: r)
    balls = [(s, crystal.place(p)) for s, p in sites(crystal, cells)]
    parts = [(float(c.camera.depth(p)), 1, (s, p)) for s, p in balls]
    solid = [(p, size(s)) for s, p in balls]
    if bonds:
        near = min(neighbours(crystal, i)[1] for i in range(len(crystal.basis)))
        for (_, p), (_, q) in itertools.combinations(balls, 2):
            if abs(np.linalg.norm(p - q) - near) < 1e-4:
                parts += _pieces(c, p, q, "muted", style.CONSTR, solid)
    if edges:
        for i in range(3):
            j, k = (m for m in range(3) if m != i)
            for u, v in itertools.product(range(cells[j] + 1), range(cells[k] + 1)):
                a, b = np.zeros(3), np.zeros(3)
                a[j] = b[j] = u
                a[k] = b[k] = v
                b[i] = cells[i]
                parts += _pieces(c, crystal.place(a), crystal.place(b), "ink", style.AXIS, solid)
    parts.sort(key=lambda t: t[:2])
    order = [(c.P(p), size(s)) for _, kind, (s, p, *_) in parts if kind == 1]
    i = -1
    for _, kind, what in parts:
        if kind == 0:
            p, q, colour, width = what
            c.segment(c.P(p), c.P(q), color=colour, width=width)
            continue
        i += 1
        s, _ = what
        at, rad = order[i]
        clear = all(math.dist(at, q) > 0.6 * rad + t for q, t in order[i + 1:])
        body, q = split_charge(s)
        elements.atom(c, at, body, r=rad, show=show if clear or show != "symbol" else "none",
                      charge=q if charge else 0)
    return counted(crystal, cells)


def _pieces(c, p, q, colour, width, solid, n: int = 4):
    """The parts of a line outside the balls, in pieces with a depth for each, so that a ball covers only what is
    behind it. At a ball on the line itself the line stops at the edge of the disc on the page, so that it does not
    cross the letters."""
    d = q - p
    length = float(np.linalg.norm(d))
    flat = max(float(np.linalg.norm(c.camera.project(q) - c.camera.project(p))), EPS)
    inside = []
    for m, r in solid:
        t = float((m - p) @ d) / length ** 2
        off = r ** 2 - float(np.sum((p + t * d - m) ** 2))
        if off > 0:
            half = r / flat if r ** 2 - off < EPS else math.sqrt(off) / length
            inside.append((t - half, t + half))
    out, at = [], 0.0
    for a, b in [*sorted(inside), (1.0, 1.0)]:
        if min(a, 1.0) - at > EPS:
            pts = [p + d * k for k in np.linspace(at, min(a, 1.0), n + 1)]
            out += [(float(c.camera.depth((u + v) / 2)), 0, (u, v, colour, width))
                    for u, v in zip(pts[:-1], pts[1:], strict=True)]
        at = max(at, b)
    return out


def layer(c, crystal: Crystal, cells=(2, 2), r=0.24, at=(0.0, 0.0), scale: float = 1.0, show: str = "symbol",
          charge: bool = True) -> dict[str, int]:
    """The bottom layer of a crystal seen from above: every site with z = 0 in cells of the plane. Gives the number of
    each species in the drawing (whole balls, not shares)."""
    out: Counter = Counter()
    for s, p in sites(crystal, (*cells, 1)):
        if p[2] < EPS:
            x, y, _ = crystal.place(p)
            body, q = split_charge(s)
            elements.atom(c, (at[0] + scale * x, at[1] + scale * y), body, show=show, charge=q if charge else 0,
                          r=scale * (r[s] if isinstance(r, dict) else r))
            out[s] += 1
    return dict(out)
