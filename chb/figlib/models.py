"""Models that stand in space: molecules as balls and sticks, the pi orbitals of a ring, and orbitals as clouds of dots.

    from chb.figlib import WIDE, figure, models, molecules

    @figure("s2-04-water", size=(WIDE, 1.6))
    def water(c):
        models.molecule(c, molecules.structure("structures/water.yaml"), turn=20, tilt=10)

These are the still pictures of the moving figures of site/figures/ that load space.js, with the same view: x goes
right, y goes up and z comes toward the reader; `turn` is about the upright axis, then `tilt` brings the top toward the
reader, both in degrees. A molecule needs the places in space of its record (`space`, chb/molecule.py). The orbitals
come from chb/orbitals.py. A unit of the canvas is a centimetre, and `scale` is the centimetres for one angstrom, or
for one Bohr radius.
"""

from __future__ import annotations

import math

import numpy as np

from .. import molecule as mo
from .. import orbitals
from . import elements, style
from .tikz import FILL

EYE = 14.0             # the distance of the eye from a molecule in angstroms, for a little perspective
LETTER = 0.25          # the least radius in centimetres, before the perspective, of a ball with its letter on it


def radius(symbol: str) -> float:
    """The radius of a ball in angstroms. It shows the kind of the atom and not its true size."""
    return 0.25 if symbol == "H" else 0.36


def view(p, turn: float, tilt: float) -> np.ndarray:
    """Points after the turn and the tilt."""
    a, b = math.radians(turn), math.radians(tilt)
    p = np.asarray(p, float)
    x = p[..., 0] * math.cos(a) + p[..., 2] * math.sin(a)
    z = p[..., 2] * math.cos(a) - p[..., 0] * math.sin(a)
    return np.stack([x, p[..., 1] * math.cos(b) - z * math.sin(b), p[..., 1] * math.sin(b) + z * math.cos(b)], axis=-1)


def _place(p, turn: float, tilt: float, at, scale: float, flat: bool = False) -> tuple[np.ndarray, float, float]:
    """The point of the page, the depth (larger is nearer) and the factor of the perspective."""
    q = view(p, turn, tilt)
    f = 1.0 if flat else EYE / (EYE - q[2])
    return np.asarray(at, float) + scale * f * q[:2], float(q[2]), f


def _paint(parts: list):
    for _, draw in sorted(parts, key=lambda part: part[0]):         # from back to front
        draw()


def molecule(c, mol: mo.Molecule, turn: float = 0.0, tilt: float = 0.0, scale: float = 0.55, at=(0.0, 0.0),
             hydrogens: bool = True, xyz=None, ghost: bool = False, more: list = ()):
    """A molecule as balls and sticks. A ball has the colour of its element, and its symbol when it is large enough or
    else its mark. A double bond is two sticks. xyz are other places for the atoms, in the order of the record. ghost
    draws the molecule in the accent with small balls, to lay on another one. more has the `pieces` of another drawing
    that goes in the same picture."""
    c.fixed = 1.0
    _paint(pieces(c, mol, turn, tilt, scale, at, hydrogens, xyz, ghost) + list(more))


def pieces(c, mol: mo.Molecule, turn: float = 0.0, tilt: float = 0.0, scale: float = 0.55, at=(0.0, 0.0),
           hydrogens: bool = True, xyz=None, ghost: bool = False) -> list:
    """The parts of `molecule` with their depths, for the `more` of another molecule: the two then mix in depth."""
    full, places = mo.solid(mol)
    places = np.asarray(places if xyz is None else xyz, float)
    keep = [i for i, a in enumerate(full.atoms) if hydrogens or a.symbol != "H"]
    size = {i: (0.5 if ghost else 1.0) * radius(full.atoms[i].symbol) for i in keep}
    spot = {i: _place(places[i], turn, tilt, at, scale) for i in keep}
    out = []
    for b in full.bonds:
        if b.a not in size or b.b not in size:
            continue
        p, q = places[b.a], places[b.b]
        d = np.linalg.norm(q - p)
        u, v = (_place(p + s * (q - p), turn, tilt, at, scale)[0] for s in (size[b.a] / d, 1 - size[b.b] / d))
        across = np.array([-(v - u)[1], (v - u)[0]]) / (np.linalg.norm(v - u) or 1.0) * 0.09 * scale
        for k in range(b.order):
            s = (2 * k - b.order + 1) * across
            out.append(((spot[b.a][1] + spot[b.b][1]) / 2, lambda u=u + s, v=v + s: c.segment(
                u, v, color="accent" if ghost else "ink", width=1.1)))
    for i in keep:
        (p, z, f), symbol = spot[i], full.atoms[i].symbol
        r = scale * f * size[i]
        if ghost:
            out.append((z, lambda p=p, r=r: c.circle(p, r, n=36, fill="accent", color=None)))
            continue
        # a letter goes on top of the whole drawing, so an atom with a nearer ball over its centre has none
        hidden = any(j != i and spot[j][1] > z and np.linalg.norm(spot[j][0] - p) < scale * spot[j][2] * size[j]
                     + 0.4 * r for j in keep)
        plain = "mark" if elements.element(symbol).mark else "none"
        show = "none" if hidden else "symbol" if scale * size[i] >= LETTER else plain
        out.append((z, lambda p=p, r=r, symbol=symbol, show=show: elements.atom(c, p, symbol, r, show)))
    return out


def fit(mol: mo.Molecule, other: mo.Molecule) -> tuple[np.ndarray, float]:
    """The places of `other` after the best rotation onto `mol`, atom on atom, and the misfit: the root mean square
    distance of the atoms that are not hydrogen, in angstroms. The method is that of W. Kabsch. The shape of each
    molecule stays as its record has it: no turn about a single bond is tried."""
    (full, a), (full2, b) = mo.solid(mol), mo.solid(other)
    if [x.symbol for x in full.atoms] != [x.symbol for x in full2.atoms]:
        raise ValueError("the two molecules do not have the same atoms in the same order")
    a, b = np.array(a), np.array(b)
    heavy = np.array([x.symbol != "H" for x in full.atoms])
    ca, cb = a[heavy].mean(axis=0), b[heavy].mean(axis=0)
    u, _, vt = np.linalg.svd((b[heavy] - cb).T @ (a[heavy] - ca))
    turn = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
    moved = (b - cb) @ turn + ca
    return moved, float(np.sqrt(((moved - a)[heavy] ** 2).sum(axis=1).mean()))


def pi_orbital(c, mol: mo.Molecule, coefficients, turn: float = 15.0, tilt: float = 30.0, scale: float = 0.42,
               at=(0.0, 0.0), hydrogens: bool = True):
    """A flat molecule with one pi orbital: a ball above and a ball below each atom, whose radius follows the
    coefficient of the atom and whose colour is the sign, teal or white. coefficients has a number for each atom of
    the record. The balls are signs, and not the shape of a p orbital."""
    places = np.array(mo.solid(mol)[1])
    heavy = places[:len(mol.atoms)]
    if len(coefficients) != len(heavy):
        raise ValueError(f"{len(coefficients)} coefficients for {len(heavy)} atoms")
    _, flat, axes = np.linalg.svd(heavy - heavy.mean(axis=0))
    if len(flat) < 3 or flat[2] > 0.05:
        raise ValueError("the molecule is not flat: it has no pi orbitals of its own")
    up = axes[2] * (1 if axes[2][np.abs(axes[2]).argmax()] > 0 else -1)
    lobes = []
    for p, k in zip(heavy, coefficients, strict=True):
        r = 0.95 * math.sqrt(3) * abs(k)
        for side in (1, -1) if r > 1e-9 else ():
            q, z, f = _place(p + side * (r + 0.1) * up, turn, tilt, at, scale)
            lobes.append((z, lambda q=q, r=r * scale * f, plus=side * k > 0: c.circle(
                q, r, n=48, fill="accent" if plus else "white", opacity=0.5, width=style.CONSTR)))
    molecule(c, mol, turn, tilt, scale, at, hydrogens, more=lobes)


def cloud(c, n: int, l: int, m: int, turn: float = 30.0, tilt: float = 15.0, scale: float = 0.1, at=(0.0, 0.0),
          count: int = 500, axes: float = 1.25, bar: float = 0.0):
    """An orbital of hydrogen as a cloud: each dot is one place of the electron, drawn from the square of the function.
    A teal dot is where the orbital is positive and a dark one where it is negative. axes is the half length of the
    axes in centimetres, and bar the length in Bohr radii of a scale bar under the cloud."""
    c.fixed = 1.0
    at = np.asarray(at, float)
    # the axes of the atom: x toward the reader, y to the right, z up
    for name, a in (("x", (0, 0, 1)), ("y", (1, 0, 0)), ("z", (0, 1, 0))) if axes else ():
        q = axes * view(a, turn, tilt)[:2]
        c.segment(at - q, at + q, color="muted", width=style.CONSTR, layer=FILL)
        c.label(at + q, name, pos=math.degrees(math.atan2(q[1], q[0])), tick=True, size="footnotesize")
    dots = orbitals.cloud(n, l, m, count)
    seen = view(dots[:, [1, 2, 0]], turn, tilt)
    for k in np.argsort(seen[:, 2]):
        c.circle(at + scale * seen[k, :2], 0.022, n=8, fill="accent" if dots[k, 3] > 0 else "ink", color=None)
    if bar:
        y = at[1] + min(scale * seen[:, 1].min(), -axes) - 0.2
        c.segment((at[0] - bar * scale / 2, y), (at[0] + bar * scale / 2, y), width=1.0)
        c.label((at[0], y), f"{bar:g}\\,a_0", pos="below", tick=True, size="footnotesize")
