"""Particles that are counted: species, molecules, beakers, boxes of gas, the three views, and the check that no atom is
lost.

A picture of particles is an argument about numbers, so the numbers come first. A writer gives amounts or counts, and
the library turns amounts into whole particles (from_amounts), lets a reaction run until one reactant is used up
(react), puts the particles at random places from a seed (never by hand), and counts the atoms again (conserved). The
sizes of the balls are a model and not to scale, and every drawing of particles says so (not_to_scale).

A species is written as on a line of text: "NaCl", "Ca(OH)2", "Na+", "SO4^2-". A charge of more than one has a caret.
"""

from __future__ import annotations

import math
import random
import re
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from . import elements, style
from .geom import fmt
from .tikz import BACK, FILL, tint

R_GAS = 0.08314462618        # L bar / (mol K), from the exact constants of the SI
ANY_PART = re.compile(r"([A-Z][a-z]?)(\d*)|(\()|(\))(\d*)")


# ---------------------------------------------------------------------------------------------- species
def split_charge(species: str) -> tuple[str, int]:
    """("SO4", -2) from "SO4^2-", ("Na", 1) from "Na+"."""
    m = re.fullmatch(r"(.+?)(?:\^(\d*))?([+-])", species)
    if not m:
        return species, 0
    return m[1], int(m[2] or 1) * (1 if m[3] == "+" else -1)


def atoms_of(species: str) -> Counter:
    """The atoms of one unit of a species: {"Ca": 1, "O": 2, "H": 2} from "Ca(OH)2"."""
    body, _ = split_charge(species)
    stack, at = [Counter()], 0
    while at < len(body):
        m = ANY_PART.match(body, at)
        if not m or (m[4] and len(stack) == 1):
            raise ValueError(f"cannot read the formula {species!r} at {body[at:]!r}")
        at = m.end()
        if m[1]:
            elements.element(m[1])
            stack[-1][m[1]] += int(m[2] or 1)
        elif m[3]:
            stack.append(Counter())
        else:
            inner = stack.pop()
            for s, n in inner.items():
                stack[-1][s] += n * int(m[5] or 1)
    if len(stack) != 1 or not stack[0]:
        raise ValueError(f"cannot read the formula {species!r}: a bracket is open or there is no atom")
    return stack[0]


def tex(species: str, state: str = "") -> str:
    """The species as TeX math, with its state (s, l, g, aq) when given."""
    atoms_of(species)
    body, q = split_charge(species)
    out = "\\mathrm{" + re.sub(r"(\d+)", r"_{\1}", body) + "}"
    if q:
        out += f"^{{{'' if abs(q) == 1 else abs(q)}{'+' if q > 0 else '-'}}}"
    return out + (f"\\mathrm{{({state})}}" if state else "")


def total(contents: dict[str, int]) -> tuple[Counter, int]:
    """All the atoms and the charge of a collection {species: number}."""
    atoms, charge = Counter(), 0
    for s, n in contents.items():
        for e, k in atoms_of(s).items():
            atoms[e] += n * k
        charge += n * split_charge(s)[1]
    return Counter({e: n for e, n in atoms.items() if n}), charge


def conserved(before: dict[str, int], after: dict[str, int]) -> Counter:
    """The atoms of both sides, or an error that names what is lost or made. The charge must agree too."""
    (a, qa), (b, qb) = total(before), total(after)
    if a != b:
        wrong = [f"{e}: {a[e]} before, {b[e]} after" for e in sorted(a | b) if a[e] != b[e]]
        raise ValueError("atoms are not conserved, " + "; ".join(wrong))
    if qa != qb:
        raise ValueError(f"charge is not conserved: {qa:+d} before, {qb:+d} after")
    return a


def terms(side: dict[str, int], states: dict[str, str] | None = None) -> str:
    """One side of an equation as TeX math, from {species: coefficient}."""
    return " + ".join(("" if n == 1 else f"{n}\\,") + tex(s, (states or {}).get(s, "")) for s, n in side.items())


def equation(left: dict[str, int], right: dict[str, int], states: dict[str, str] | None = None,
             arrow: str = "\\longrightarrow") -> str:
    """A balanced equation as TeX math from two maps {species: coefficient}. One that is not balanced is an error."""
    conserved(left, right)
    return f"{terms(left, states)} {arrow} {terms(right, states)}"


# ---------------------------------------------------------------------------------------------- from amounts to counts
def gas_amount(p: float, V: float, T: float) -> float:
    """The amount of an ideal gas in mol, for p in bar, V in litres and T in kelvin."""
    return p * V / (R_GAS * T)


def from_amounts(amounts: dict[str, float], each: float, tolerance: float = 0.02) -> dict[str, int]:
    """Whole numbers of particles for amounts, when one drawn particle stands for the amount `each`. An amount that
    is not close to a whole number of particles is an error, because the drawing would show a false ratio."""
    out = {}
    for s, n in amounts.items():
        k = n / each
        if round(k) < 1 or abs(k - round(k)) > tolerance * max(k, 1):
            raise ValueError(f"{s}: {n:g} is {k:.2f} particles at {each:g} for each: choose another scale")
        out[s] = round(k)
    return out


def react(contents: dict[str, int], left: dict[str, int], right: dict[str, int], times: int | None = None):
    """The contents after the reaction left -> right has run `times` times, or until a reactant is used up."""
    conserved(left, right)
    most = min(contents.get(s, 0) // n for s, n in left.items())
    times = most if times is None else times
    if times > most:
        raise ValueError(f"the reaction can run {most} times with these particles, not {times}")
    after = Counter(contents)
    for s, n in left.items():
        after[s] -= n * times
    for s, n in right.items():
        after[s] += n * times
    after = {s: n for s, n in after.items() if n}
    conserved(contents, after)
    return after


# ---------------------------------------------------------------------------------------------- the shape of a molecule
RADIUS = {"H": 0.36}         # the radius of a ball: 0.5 for each atom but hydrogen
TOUCH = 0.78                 # the distance of two bonded atoms as a part of the sum of their radii
# The centre and the directions of its neighbours in degrees, as the drawing shows them. The angle of water is 104.5
# degrees. The other bent molecules have the 120 degrees of the model of electron pairs, which is not a measurement.
CENTRED = {
    "H2O": ("O", "HH", (-142.25, -37.75)), "SO2": ("S", "OO", (-150, -30)), "NO2": ("N", "OO", (-150, -30)),
    "O3": ("O", "OO", (-150, -30)), "CO2": ("C", "OO", (0, 180)), "NH3": ("N", "HHH", (90, 210, 330)),
    "SO3": ("S", "OOO", (90, 210, 330)), "CH4": ("C", "HHHH", (0, 90, 180, 270)),
    "H3O+": ("O", "HHH", (90, 210, 330)), "NH4+": ("N", "HHHH", (0, 90, 180, 270)),
    "NO3-": ("N", "OOO", (90, 210, 330)), "CO3^2-": ("C", "OOO", (90, 210, 330)),
    "SO4^2-": ("S", "OOOO", (0, 90, 180, 270)), "PO4^3-": ("P", "OOOO", (0, 90, 180, 270)),
}


def radius(symbol: str) -> float:
    return RADIUS.get(symbol, 0.5)


def shape(species: str) -> list[tuple[str, float, float]]:
    """The balls of a species as (symbol, x, y), with the middle of its frame at the origin. A single atom, two atoms
    and the molecules of CENTRED are known; put another one into CENTRED, or give its balls to the drawing."""
    if species in CENTRED:
        mid, around, angles = CENTRED[species]
        balls = [(mid, 0.0, 0.0)]
        for s, a in zip(around, angles, strict=True):
            d = TOUCH * (radius(mid) + radius(s))
            balls.append((s, d * math.cos(math.radians(a)), d * math.sin(math.radians(a))))
    else:
        atoms = list(atoms_of(species).elements())
        if len(atoms) > 2:
            raise ValueError(f"no shape for {species}: add it to particles.CENTRED or give shapes={{...}}")
        d = TOUCH * sum(radius(s) for s in atoms) if len(atoms) == 2 else 0.0
        balls = [(s, d * i, 0.0) for i, s in enumerate(atoms)]
    if Counter(s for s, *_ in balls) != atoms_of(species):
        raise ValueError(f"the shape of {species} does not have the atoms of its formula")
    return _centred(balls)


def _balls(species: str, shapes=None):
    return _centred(shapes[species]) if species in (shapes or {}) else shape(species)


def _centred(balls):
    x0, x1 = min(x - radius(s) for s, x, _ in balls), max(x + radius(s) for s, x, _ in balls)
    y0, y1 = min(y - radius(s) for s, _, y in balls), max(y + radius(s) for s, _, y in balls)
    return [(s, x - (x0 + x1) / 2, y - (y0 + y1) / 2) for s, x, y in balls]


def reach(balls) -> float:
    """The radius of the circle round the origin that holds the molecule."""
    return max(math.hypot(x, y) + radius(s) for s, x, y in balls)


def molecule(c, p, species: str, r: float = 0.5, turn: float = 0.0, show: str = "mark", shapes=None):
    """One molecule at p. r is the radius of a heavy atom in the units of the canvas, turn its angle in degrees. An
    ion of one atom shows its charge with show="symbol"."""
    balls = _balls(species, shapes)
    k, a = r / 0.5, math.radians(turn)
    q = split_charge(species)[1] if len(balls) == 1 else 0
    order = sorted(range(len(balls)), key=lambda i: (radius(balls[i][0]), -i))   # the centre on top
    for s, x, y in (balls[i] for i in order):
        at = (p[0] + k * (x * math.cos(a) - y * math.sin(a)), p[1] + k * (x * math.sin(a) + y * math.cos(a)))
        elements.atom(c, at, s, r=k * radius(s), show=show, charge=q)


# ---------------------------------------------------------------------------------------------- places from a seed
def scatter(bodies, box, seed: int = 1, gap: float = 0.1, tries: int = 1500, turn: bool = True):
    """Random places for molecules in box = (x0, y0, x1, y1): a gas, or ions in water. A body is a list of balls
    (radius, x, y) round its origin. Each body gets a place and an angle at random until its balls are at least `gap`
    from all the others, the largest bodies first. The same seed gives the same places on every machine. Gives
    (x, y, angle in degrees) for each body."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = box
    size = [max(math.hypot(x, y) + r for r, x, y in b) for b in bodies]
    order = sorted(range(len(bodies)), key=lambda i: (-size[i], i))

    def one_body(balls, i):
        r, x, y = np.asarray(bodies[i], float).T
        for _ in range(tries):
            p, q, a = x0 + (x1 - x0) * rnd.random(), y0 + (y1 - y0) * rnd.random(), rnd.random() if turn else 0.0
            ca, sa = math.cos(2 * math.pi * a), math.sin(2 * math.pi * a)
            u, v = p + x * ca - y * sa, q + x * sa + y * ca
            if min((u - r).min() - x0, x1 - (u + r).max(), (v - r).min() - y0, y1 - (v + r).max()) < gap / 2:
                continue
            far = np.hypot(balls[:, :1] - u, balls[:, 1:2] - v) - balls[:, 2:] - r
            if far.min(initial=gap) >= gap:
                return (p, q, 360 * a), np.stack([u, v, r], axis=1)
        return None

    for _ in range(12):          # a start that leaves no room for the last bodies begins again
        placed, balls = {}, np.zeros((0, 3))
        for i in order:
            got = one_body(balls, i)
            if got is None:
                break
            placed[i], balls = got[0], np.vstack([balls, got[1]])
        else:
            return [placed[i] for i in range(len(bodies))]
    raise ValueError(f"no room for {len(bodies)} particles: make the box larger or the particles smaller")


def pour(radii, x0: float, x1: float, floor: float, seed: int = 1, filled: float = 0.8):
    """Places for circles that touch and have no order: a liquid. The circles start at random in a layer whose height
    gives the filled part of the area, and push each other apart. Gives the places and the top of the liquid."""
    rnd = random.Random(seed)
    n = len(radii)
    real = np.asarray(radii, float)
    rho = real * np.array([1.0 + 0.14 * rnd.random() for _ in range(n)])     # uneven gaps, so that no lattice forms
    h = float((math.pi * rho ** 2).sum() / (filled * (x1 - x0)))
    p = np.array([(x0 + (x1 - x0) * rnd.random(), floor + h * rnd.random()) for _ in range(n)])
    for step in range(20000):
        d = p[:, None] - p[None]
        dist = np.hypot(d[..., 0], d[..., 1]) + np.eye(n)
        over = np.maximum(rho[:, None] + rho[None] - dist, 0) * (1 - np.eye(n))
        if step > 200 and (real[:, None] + real[None] - dist)[~np.eye(n, dtype=bool)].max(initial=-1) < 0:
            break
        p += 0.25 * (d / dist[..., None] * over[..., None]).sum(axis=1)
        p[:, 0] = np.clip(p[:, 0], x0 + real, x1 - real)
        p[:, 1] = np.clip(p[:, 1], floor + real, max(floor + h, floor + 2 * real.max()) - real)
        if step % 1000 == 999:
            h *= 1.03
    else:
        raise ValueError("the liquid does not settle: fewer particles or a wider vessel")
    return [tuple(q) for q in p], float((p[:, 1] + real).max())


def stack(radii, x0: float, x1: float, floor: float):
    """Places for equal circles in a close-packed layer that starts on the floor: a solid."""
    r = max(radii)
    if min(radii) < 0.999 * r:
        raise ValueError("a solid of different particles needs a crystal, not stack()")
    wide = int((x1 - x0) / (2 * r) - 0.5 + 1e-9)
    if wide < 1:
        raise ValueError("a particle is larger than its box")
    left = (x0 + x1 - (2 * wide + 1) * r) / 2
    out = []
    for i in range(len(radii)):
        row, k = divmod(i, wide)
        out.append((left + r * (1 + 2 * k + row % 2), floor + r + row * r * math.sqrt(3)))
    return out, max(y for _, y in out) + r


# ---------------------------------------------------------------------------------------------- vessels
@dataclass
class Vessel:
    """A drawn vessel: box is the inside that particles may use, contents what fill() put there."""
    box: tuple[float, float, float, float]
    contents: dict[str, int] = field(default_factory=dict)
    places: list[tuple[str, float, float]] = field(default_factory=list)

    @property
    def atoms(self) -> Counter:
        return total(self.contents)[0]


WATER = 0.86        # the share of white in the colour of a liquid


def box(c, x0: float, y0: float, x1: float, y1: float, fill=None) -> Vessel:
    """A closed box, for a gas or for a look at the particles."""
    c.polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=fill, layer=BACK)
    return Vessel((x0, y0, x1, y1))


def piston(c, x0: float, y0: float, x1: float, top: float, y1: float) -> Vessel:
    """A cylinder with a piston at the height y1. top is the height of the walls."""
    if not y0 < y1 < top:
        raise ValueError("the piston must be between the floor and the top of the walls")
    c.path([(x0, top), (x0, y0), (x1, y0), (x1, top)])
    t = 0.05 * (x1 - x0)
    c.polygon([(x0, y1), (x1, y1), (x1, y1 + t), (x0, y1 + t)], fill="light")
    c.segment(((x0 + x1) / 2, y1 + t), ((x0 + x1) / 2, top + t), width=2.0, color="muted")
    return Vessel((x0, y0, x1, y1))


def beaker(c, x: float, y: float, w: float, h: float, volume: float = 0.0, capacity: float = 100.0, marks=None,
           unit: str = "mL", liquid="accent", k: float = WATER) -> Vessel:
    """A beaker with its lower left corner at (x, y), w wide and h high. The level of the liquid follows from volume:
    `capacity` fills 0.85 of the height. marks are the volumes on the scale, beside the glass, with the unit at the
    highest one. liquid is the colour, and k its share of white. The box of the vessel is the liquid."""
    full = 0.85 * h
    if not 0 <= volume <= 1.1 * capacity:
        raise ValueError(f"{volume:g} {unit} does not fit in a beaker of {capacity:g} {unit}")
    level = y + full * volume / capacity
    r = min(0.08 * w, 0.08 * h)
    corners = [(x + r * (1 - math.sin(t)), y + r * (1 - math.cos(t))) for t in np.linspace(math.pi / 2, 0, 7)]
    left = [(x - 0.05 * w, y + h), (x, y + h - 0.05 * w)] + corners
    right = [(2 * x + w - a, b) for a, b in reversed(left)]
    if volume:
        low = [q for q in corners + [(2 * x + w - a, b) for a, b in reversed(corners)] if q[1] < level]
        c.path([(x, level), *low, (x + w, level)], color=None, closed=True, fill=tint(liquid, k), layer=BACK)
        c.segment((x, level), (x + w, level), color=liquid, width=style.AXIS, layer=FILL)
    c.path(left + right)
    for v in marks or ():
        q = y + full * v / capacity
        c.segment((x, q), (x + 0.12 * w, q), color="ink", width=style.AXIS)
        words = fmt(v) + (f"\\,\\mathrm{{{unit}}}" if v == max(marks) else "")
        c.label((x, q), words, pos="left", size="footnotesize", tick=True)
    return Vessel((x, y, x + w, level))


def fill(c, vessel: Vessel, contents: dict[str, int], r: float = 0.5, state: str = "gas", seed: int = 1,
         show: str = "mark", gap: float | None = None, turn: bool = True, shapes=None) -> Vessel:
    """Put whole particles into a vessel: {"N2": 4, "H2": 9}. state is "gas" (apart, at random; also ions in water),
    "liquid" (they touch, with no order, and the top follows from their number) or "solid" (rows). r is the radius of
    a heavy atom. The vessel remembers its contents, for conserved()."""
    if state not in ("gas", "liquid", "solid"):
        raise ValueError(f"state is gas, liquid or solid, not {state!r}")
    names = [s for s, n in contents.items() for _ in range(n)]
    k = r / 0.5
    bodies = {s: [(k * radius(e), k * x, k * y) for e, x, y in _balls(s, shapes)] for s in contents}
    radii = [k * reach(_balls(s, shapes)) for s in names]
    x0, y0, x1, y1 = vessel.box
    rnd = random.Random(seed + 7919)
    if state == "gas":
        at = scatter([bodies[s] for s in names], vessel.box, seed, 0.3 * r if gap is None else gap, turn=turn)
        high = y1
    elif state == "liquid":
        at, high = pour(radii, x0, x1, y0, seed)
        at = [(*p, 360 * rnd.random() if turn else 0.0) for p in at]
    else:
        at, high = stack(radii, x0, x1, y0)
        at = [(*p, 0.0) for p in at]
    if high > y1 + 1e-6:
        raise ValueError(f"{len(names)} particles do not fit as a {state}: the vessel is too low")
    for s, (x, y, angle) in zip(names, at, strict=True):
        molecule(c, (x, y), s, r=r, turn=angle, show=show, shapes=shapes)
        vessel.places.append((s, x, y))
    vessel.contents = dict(Counter(vessel.contents) + Counter(contents))
    return vessel


def key(c, p, contents, r: float = 0.5, step: float = 4.0, show: str = "mark", down: bool = False, words=None,
        count: bool = False, shapes=None):
    """The key of a drawing of particles: each species once with its formula, or its words, from p to the right (or
    down). With count=True and a map of numbers the key says how many the drawing has."""
    for i, s in enumerate(contents):
        q = (p[0], p[1] - step * i) if down else (p[0] + step * i, p[1])
        molecule(c, q, s, r=r, show=show, shapes=shapes)
        edge = reach(_balls(s, shapes)) * r / 0.5
        at = (q[0] + edge, q[1])
        name = (words or {}).get(s)
        n = f"{contents[s]}\\;" if count else ""
        if name:
            c.text(at, (f"${n}$" if n else "") + name, pos="right")
        else:
            c.label(at, n + tex(s), pos="right")


def not_to_scale(c, p, pos="center", water: bool = False, line: float = 1.0):
    """The words that a drawing of particles needs when it has no scale bar. water=True adds a second line, `line`
    lower: the molecules of the water are not in the drawing."""
    c.text(p, "not to scale", pos=pos, color="muted")
    if water:
        c.text((p[0], p[1] - line), "water not drawn", pos=pos, color="muted")


# ---------------------------------------------------------------------------------------------- the three views
VIEWS = ("what you see", "what the particles do", "what the symbols say")


def three_views(see, do, symbols, height: float = 9.0, frame: bool = True):
    """Make three panels into the three views of one event, always in this order and with these captions: what you see,
    what the particles do, what the symbols say. Each panel is 10 units wide and `height` high, with its lower left at
    (0, 0), so that the three keep one frame. Draw into the panels after this call."""
    for c, words in zip((see, do, symbols), VIEWS, strict=True):
        c.caption = words
        c.view(0, 10, 0, height)
        if frame:
            c.path([(0, 0), (10, 0), (10, height), (0, height)], color="light", width=style.AXIS, closed=True,
                   layer=BACK)
    return see, do, symbols
