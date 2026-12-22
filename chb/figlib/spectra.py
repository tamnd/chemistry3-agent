"""Spectra from their numbers: an NMR spectrum from the shifts and the couplings, and the vibration band of a molecule
of two atoms from its constants. The axis goes the way chemists draw it: the shift and the wavenumber grow to the left.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import style
from .geom import fmt
from .physics import Frame, quantity
from .tikz import BACK

HC_K = 1.438776877        # cm K: h c / k from the exact constants of the SI


# --------------------------------------------------------------------------------------------------------- axis
def spectrum(c, left: float, right: float, top: float = 1.0, box=None, ticks=(), minor=(), x: str = "", unit: str = "",
             y: str = "") -> Frame:
    """The frame of a spectrum with the larger number on the left. The axis has no arrow: it is a scale, and it does
    not grow to the right. y is the name of the vertical axis, or nothing when only the shape counts."""
    if left <= right:
        raise ValueError("chemists draw the larger shift or wavenumber on the left: left must be above right")
    f = Frame(c, (left, right), (0.0, top), box)
    c.path([f(left, 0), f(right, 0)], color="ink", width=style.AXIS, layer=BACK)
    for t in ticks:
        c.tick(f(t, 0), (0, 1), length=5)
        c.label(f(t, 0), fmt(t), pos="below", size="footnotesize", gap=3.4, tick=True)
    for t in minor:
        c.tick(f(t, 0), (0, 1), length=3)
    if x:
        c.label(f((left + right) / 2, 0), quantity(x, unit), pos="below", gap=15)
    if y:
        c.path([f(left, 0), f(left, top)], color="ink", width=style.AXIS, layer=BACK)
        c.label(f(left, top), y, pos="above right", gap=2)
    return f


# ---------------------------------------------------------------------------------------------------------- NMR
@dataclass(frozen=True)
class Signal:
    """One signal of a proton NMR spectrum: the shift in ppm, the number of protons, and the couplings as pairs
    (J in Hz, number of equal neighbours). Three protons beside two others with 7 Hz are Signal(1.26, 3, ((7, 2),))."""
    shift: float
    protons: int
    couplings: tuple = ()

    def lines(self, mhz: float) -> list[tuple[float, float]]:
        """The lines of the signal: (shift, protons). The splitting is that of the first order: each neighbour of spin
        1/2 cuts each line in two halves, J apart. That holds when the shifts are far apart next to J."""
        out = {0.0: float(self.protons)}
        for j, n in self.couplings:
            for _ in range(n):
                new: dict[float, float] = {}
                for at, h in out.items():
                    for d in (-j / 2, j / 2):
                        new[round(at + d, 9)] = new.get(round(at + d, 9), 0.0) + h / 2
                out = new
        return sorted((self.shift + at / mhz, h) for at, h in out.items())


def nmr(signals, mhz: float, width: float = 1.0):
    """The spectrum as a function of the shift: a line of Lorentz, `width` Hz wide at half its height, for each line of
    each signal. The area under a signal is its number of protons, in ppm."""
    lines = [x for s in signals for x in s.lines(mhz)]
    w = width / mhz / 2

    def f(ppm):
        return sum(h * w / math.pi / ((ppm - at) ** 2 + w * w) for at, h in lines)

    f.lines, f.half = lines, w
    return f


def sample(f, left: float, right: float) -> tuple[np.ndarray, np.ndarray]:
    """Points of an NMR spectrum from left to right, close together at each line, so that no line is cut."""
    x = set(np.linspace(left, right, 400))
    for at, _ in f.lines:
        for d in np.geomspace(0.05 * f.half, 60 * f.half, 30):
            x |= {at - d, at + d}
        x.add(at)
    x = np.array(sorted((q for q in x if right <= q <= left), reverse=True))
    return x, np.array([f(q) for q in x])


# ---------------------------------------------------------------------------------------------- vibration bands
@dataclass(frozen=True)
class Diatomic:
    """The constants of a molecule of two atoms in one state, in 1/cm, with the names that spectroscopists use."""
    we: float
    wexe: float
    be: float
    alpha: float
    de: float = 0.0

    def term(self, v: int, j: int) -> float:
        """The energy of the level (v, J) above the bottom of the curve, in 1/cm."""
        b, r = self.be - self.alpha * (v + 0.5), j * (j + 1)
        return self.we * (v + 0.5) - self.wexe * (v + 0.5) ** 2 + b * r - self.de * r * r

    def band(self, T: float, top: int = 14) -> list[tuple[str, int, float, float]]:
        """The lines of the band from v = 0 to v = 1: the branch, J of the lower level, the wavenumber and the
        strength against the strongest line. The strength is the number of molecules in the lower level at T, times the
        factor of the branch: J for P and J + 1 for R."""
        out = []
        for j in range(top + 1):
            n = math.exp(-HC_K * (self.term(0, j) - self.term(0, 0)) / T)
            if j:
                out.append(("P", j, self.term(1, j - 1) - self.term(0, j), n * j))
            out.append(("R", j, self.term(1, j + 1) - self.term(0, j), n * (j + 1)))
        most = max(s for *_, s in out)
        return [(b, j, at, s / most) for b, j, at, s in sorted(out, key=lambda q: -q[2])]


def transmittance(lines, width: float = 3.0, deepest: float = 0.9):
    """The part of the light that goes through, against the wavenumber: 10 to the power -A, where the absorbance A is a
    line of Lorentz for each line, `width` 1/cm wide. deepest is the part that the strongest line takes away."""
    most, w = -math.log10(1 - deepest), width / 2

    def f(x):
        return 10 ** -sum(most * s * w * w / ((x - at) ** 2 + w * w) for _, _, at, s in lines)

    return f
