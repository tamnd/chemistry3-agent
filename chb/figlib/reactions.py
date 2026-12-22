"""Graphs of reactions, computed from their numbers: concentration and time from the rate law, a titration curve from
the charge balance, the graph of Arrhenius from rate constants, and energy profiles.

The numbers come first. `course` integrates the rate law and gives the concentrations, `ph` solves the charge balance
of a solution, `arrhenius` fits the line. The graph is then drawn in a Frame of the physics kit, so that the picture
cannot disagree with the text.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import style
from .geom import A, fmt
from .particles import conserved
from .physics import Fit, Frame, linear_fit
from .tikz import BACK, tint

R = 8.31446261815324      # J/(mol K), exact: the product of the Avogadro and the Boltzmann constant of the SI
ZERO_C = 273.15           # K
KW = 1e-14                # the ion product of water near 25 °C, for concentrations in mol/L


# ---------------------------------------------------------------------------------------- concentration and time
@dataclass(frozen=True)
class Step:
    """One reaction with its rate law: rate = k times each concentration to its order. With no orders the step is
    elementary, and the orders are the numbers of the equation. The two sides must have the same atoms and charge."""
    left: dict
    right: dict
    k: float
    orders: dict | None = None

    def __post_init__(self):
        conserved(self.left, self.right)
        if self.k < 0:
            raise ValueError("a rate constant is not negative")

    def rate(self, c: dict) -> float:
        orders = self.left if self.orders is None else self.orders
        return self.k * math.prod(max(c[s], 0.0) ** n for s, n in orders.items())


def course(steps, start: dict, t: float, n: int = 400) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """The concentrations from 0 to t: the times, and one array for each species. start has the concentrations at the
    start; a species that is not in it starts at 0. The rate laws are integrated with the method of Runge and Kutta of
    order 4, and with 2n steps too: if the two differ by more than 1 part in 10^5, n is too small."""
    names = list(dict.fromkeys([s for st in steps for s in (*st.left, *st.right)] + list(start)))
    change = np.array([[st.right.get(s, 0) - st.left.get(s, 0) for s in names] for st in steps], float)
    first = np.array([start.get(s, 0.0) for s in names], float)

    def slope(y):
        c = dict(zip(names, y, strict=True))
        return np.array([st.rate(c) for st in steps]) @ change

    def run(m):
        h, y, out = t / m, first, [first]
        for _ in range(m):
            a = slope(y)
            b = slope(y + h / 2 * a)
            d = slope(y + h / 2 * b)
            y = y + h / 6 * (a + 2 * b + 2 * d + slope(y + h * d))
            out.append(y)
        return np.array(out)

    rough, fine = run(n), run(2 * n)[::2]
    if not np.all(np.abs(rough - fine) <= 1e-5 * first.max()):
        raise ValueError(f"{n} steps are too few for these rate constants: give a larger n")
    return np.linspace(0, t, n + 1), {s: fine[:, i] for i, s in enumerate(names)}


def half_life(k: float) -> float:
    """The half-life of a reaction of order 1, for a rate law of the form rate = k c."""
    return math.log(2) / k


# --------------------------------------------------------------------------------------------------- titration
@dataclass(frozen=True)
class Weak:
    """A weak acid or a weak base in water. c is its amount concentration in all its forms, pka the values of pKa one
    after another, and top the charge of the form with all its protons: 0 for acetic acid, +1 for ammonium."""
    c: float
    pka: tuple
    top: int = 0

    def charge(self, h: float) -> float:
        """The mean charge of one unit at the hydrogen ion concentration h."""
        parts, term = [1.0], 1.0
        for p in self.pka:
            term *= 10.0 ** -p / h
            parts.append(term)
        return sum((self.top - i) * a for i, a in enumerate(parts)) / sum(parts)


def ph(strong: float = 0.0, weak=(), kw: float = KW) -> float:
    """The pH from the charge balance: the charges of all the ions add up to 0. strong is the concentration of the
    strong cations less that of the strong anions (sodium counts +, chloride counts -). The balance falls with the pH,
    so bisection finds its one root. Activities are taken as concentrations."""
    def balance(p):
        h = 10.0 ** -p
        return h - kw / h + strong + sum(w.c * w.charge(h) for w in weak)

    lo, hi = -2.0, 16.0
    if balance(lo) < 0 or balance(hi) > 0:
        raise ValueError("there is no pH from -2 to 16 for these concentrations")
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if balance(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


@dataclass(frozen=True)
class Titration:
    """An acid in the flask and a strong base in the burette, or a base and a strong acid. volume (mL) and c (mol/L)
    are those of the solution in the flask, titrant (mol/L) that of the burette. pka is empty for a strong acid or a
    strong base. For a weak base give the pKa of its acid. The count is the same when the base is the salt of an acid,
    such as sodium carbonate, because its sodium ions stay."""
    volume: float
    c: float
    titrant: float
    pka: tuple = ()
    base: bool = False
    kw: float = KW

    def ph(self, v: float) -> float:
        """The pH after v mL from the burette."""
        whole = self.volume + v
        c, t = self.c * self.volume / whole, self.titrant * v / whole
        strong = -t if self.base else t
        if not self.pka:
            return ph(strong + (c if self.base else -c), kw=self.kw)
        return ph(strong, (Weak(c, tuple(self.pka), len(self.pka) if self.base else 0),), self.kw)

    def equivalence(self) -> list[float]:
        """The volumes at which the burette has given one proton (or taken one) for each unit in the flask, and so on:
        one volume for each pKa."""
        one = self.c * self.volume / self.titrant
        return [one * (i + 1) for i in range(max(1, len(self.pka)))]

    def curve(self, to: float, n: int = 300) -> tuple[np.ndarray, np.ndarray]:
        """The volumes from 0 to `to` and the pH at each. The volumes stand closer near an equivalence point."""
        v = set(np.linspace(0, to, n + 1))
        for e in self.equivalence():
            for d in np.geomspace(1e-4 * e, 0.1 * e, 60):
                v |= {e - d, e + d}
            v.add(e)
        v = np.array(sorted(x for x in v if 0 <= x <= to))
        return v, np.array([self.ph(x) for x in v])


def indicator(f: Frame, low: float, high: float, name: str = "", at: float | None = None):
    """The band of pH in which an indicator changes its colour, in light grey under the curves, with its name at the
    volume `at` (words). Read low and high in the source of the chapter."""
    x0, x1 = f.xr
    f.c.path([f(x0, low), f(x1, low), f(x1, high), f(x0, high)], color=None, closed=True, fill=tint("light", 0.45),
             layer=BACK)
    if name:
        f.c.text(f(x0 if at is None else at, (low + high) / 2), name, pos="right", gap=3)


# ---------------------------------------------------------------------------------------- the graph of Arrhenius
@dataclass(frozen=True)
class Arrhenius:
    """The line of ln k against 1/T. energy is the activation energy in kJ/mol, energy_err its standard uncertainty
    from the scatter of the points, and factor the pre-exponential factor in the unit of k."""
    x: np.ndarray            # 1000 K / T
    y: np.ndarray            # ln of the number of k
    fit: Fit

    @property
    def energy(self) -> float:
        return -self.fit.slope * R

    @property
    def energy_err(self) -> float:
        return self.fit.slope_err * R

    @property
    def factor(self) -> float:
        return math.exp(self.fit.intercept)


def arrhenius(celsius, k) -> Arrhenius:
    """The straight line through measured rate constants, from the temperatures in °C. Each point has the same weight
    in ln k. The slope is -Ea/(1000 R) because the axis is 1000 K / T, so that its numbers are easy to read."""
    x = 1000 / (np.asarray(celsius, float) + ZERO_C)
    y = np.log(np.asarray(k, float))
    return Arrhenius(x, y, linear_fit(x, y))


# --------------------------------------------------------------------------------------------- energy profiles
@dataclass
class Profile:
    """The profile that `profile` has drawn. at(i) is the place of level i, rise(i, j) marks a difference."""
    c: object
    xs: list
    levels: list
    scale: float
    half: float
    measured: bool

    def at(self, i: int) -> np.ndarray:
        return A((self.xs[i], self.levels[i] * self.scale))

    def difference(self, i: int, j: int) -> float:
        return self.levels[j] - self.levels[i]

    def rise(self, i: int, j: int, label: str, x: float, pos="right", color: str = "ink", at: float = 0.5):
        """An arrow from the height of level i to that of level j at the place x, with thin lines to both levels. The
        label gets the number and its unit when the profile has a source."""
        a, b = self.at(i), self.at(j)
        for p in (a, b):
            near = p[0] + (self.half if x > p[0] else -self.half)
            if abs(x - p[0]) > self.half:
                self.c.path([(near, p[1]), (x + (0.1 if x > p[0] else -0.1), p[1])], color="muted",
                            width=style.CONSTR, layer=BACK)
        self.c.path([(x, a[1]), (x, b[1])], color=color, width=style.VECTOR, arrow="->")
        if self.measured:
            label += f" = {fmt(self.difference(i, j))}\\,\\mathrm{{kJ/mol}}"
        self.c.label((x, a[1] + at * (b[1] - a[1])), label, pos=pos, color=color)


def profile(c, levels, source: str = "", height: float = 5.0, step: float = 2.6, half: float = 0.55,
            color: str = "accent", dash: str = "solid", axes: bool = True, low: float | None = None,
            high: float | None = None, xs=None) -> Profile:
    """An energy profile through the levels (kJ/mol, one after another: reactants, transition state, products, or with
    more steps). A level between two lower ones is a transition state, and the curve has its top there; a level
    between two higher ones is an intermediate.

    source is the key of the source of the numbers. With no source the figure says "drawn, not measured", and it has
    no numbers. height is the height of the drawing for the range from low to high, step the distance from one level to
    the next. Draw a second path over the same axes with axes=False and the same low, high and height."""
    if len(levels) < 3:
        raise ValueError("a profile needs the reactants, a transition state and the products")
    for i in range(1, len(levels) - 1):
        a, b, d = levels[i - 1:i + 2]
        if not (b > max(a, d) or b < min(a, d)):
            raise ValueError(f"level {i} is not a top and not a valley: each step goes over a transition state")
    if levels[1] < levels[0]:
        raise ValueError("the second level is the first transition state: it must be above the reactants")
    span = max(levels) - min(levels)
    low = min(levels) - 0.12 * span if low is None else low
    high = max(levels) + 0.12 * span if high is None else high
    k = height / (high - low)
    xs = [step * i for i in range(len(levels))] if xs is None else list(xs)
    pts = [(xs[0] - half, levels[0] * k)]
    for i in range(len(levels) - 1):
        a = xs[i] + (half if i == 0 else 0)
        b = xs[i + 1] - (half if i == len(levels) - 2 else 0)
        for u in np.linspace(0, 1, 41):
            rise = (1 - math.cos(math.pi * u)) / 2
            pts.append((a + u * (b - a), k * (levels[i] + (levels[i + 1] - levels[i]) * rise)))
    pts.append((xs[-1] + half, levels[-1] * k))
    if axes:
        x0, y0 = xs[0] - half - 0.5, low * k
        c.path([(x0, y0), (xs[-1] + half + 0.5, y0)], color="ink", width=style.AXIS, arrow="->", layer=BACK)
        c.path([(x0, y0), (x0, high * k + 0.2)], color="ink", width=style.AXIS, arrow="->", layer=BACK)
        c.text(((x0 + xs[-1] + half + 0.5) / 2, y0), "progress of the reaction", pos="below")
        c.label((x0, high * k + 0.2), "E", pos="right", gap=4)
        if not source:
            c.text((xs[-1] + half + 0.5, high * k + 0.2), "drawn, not measured", pos="left", color="muted")
    c.curve(pts, color=color, dash=dash)
    return Profile(c, xs, list(levels), k, half, bool(source))
