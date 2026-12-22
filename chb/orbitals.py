"""The orbitals of the figures, each from a calculation: hydrogen exactly, and the pi orbitals of a flat molecule by
the method of Hückel.

    from chb import orbitals

    orbitals.radial(2, 0, r)                    # R(2, 0) of hydrogen; r is in Bohr radii
    orbitals.psi(3, 2, 0, points)               # 3d z2 at an array of points (x, y, z)
    orbitals.cloud(2, 1, 0, 400)                # 400 places of the electron, drawn from psi squared
    orbitals.huckel(4, [(0, 1), (1, 2), (2, 3)])        # butadiene

Hydrogen: the nucleus is at rest and the electron has no spin, so an energy is -RYDBERG / n**2. The functions are the
real ones, with 2p x in place of the complex 2p with m = 1. Hückel: each atom gives one p orbital, only neighbours
interact, the overlap is left out, and an energy is alpha + x beta with beta below zero. It gives the shape and the
order of the pi orbitals and not a number to compare with a measurement.

site/figures/space.js computes the same for the moving figures, and tests/test_models.py compares the two.
"""

from __future__ import annotations

import math

import numpy as np

RYDBERG = 13.605693122990      # eV, the Rydberg constant times hc of CODATA 2022 (physics.nist.gov/cuu/Constants)
SEED = 2148

ANGULAR = {
    (0, 0): lambda x, y, z: np.full(np.shape(z), math.sqrt(1 / (4 * math.pi))),
    (1, 0): lambda x, y, z: math.sqrt(3 / (4 * math.pi)) * z,
    (1, 1): lambda x, y, z: math.sqrt(3 / (4 * math.pi)) * x,
    (1, -1): lambda x, y, z: math.sqrt(3 / (4 * math.pi)) * y,
    (2, 0): lambda x, y, z: math.sqrt(5 / (16 * math.pi)) * (3 * z * z - 1),
    (2, 1): lambda x, y, z: math.sqrt(15 / (4 * math.pi)) * x * z,
    (2, -1): lambda x, y, z: math.sqrt(15 / (4 * math.pi)) * y * z,
    (2, 2): lambda x, y, z: math.sqrt(15 / (16 * math.pi)) * (x * x - y * y),
    (2, -2): lambda x, y, z: math.sqrt(15 / (4 * math.pi)) * x * y,
}
NAMES = {(0, 0): "", (1, 0): "z", (1, 1): "x", (1, -1): "y", (2, 0): "z^2", (2, 1): "xz", (2, -1): "yz",
         (2, 2): "x^2-y^2", (2, -2): "xy"}


def name(n: int, l: int, m: int) -> str:
    """The name of an orbital as TeX math: 3d_{z^2}."""
    _known(n, l, m)
    return f"{n}\\mathrm{{{'spd'[l]}}}" + (f"_{{{NAMES[l, m]}}}" if l else "")


def _known(n: int, l: int, m: int):
    if not (0 <= l < n and (l, m) in ANGULAR):
        raise ValueError(f"no orbital with n = {n}, l = {l}, m = {m}: chb has s, p and d")


def energy(n: int) -> float:
    """The energy of the level n, in eV."""
    return -RYDBERG / n**2


def mean_radius(n: int, l: int) -> float:
    """The mean distance of the electron from the nucleus, in Bohr radii."""
    return (3 * n * n - l * (l + 1)) / 2


def radial(n: int, l: int, r):
    """R(n, l) of hydrogen at the distance r, normal in the sense that the integral of r^2 R^2 is 1."""
    x, a, k = 2 * np.asarray(r, float) / n, 2 * l + 1, n - l - 1
    p, last = np.ones_like(x), np.zeros_like(x)
    for i in range(k):
        p, last = ((2 * i + 1 + a - x) * p - (i + a) * last) / (i + 1), p
    size = math.sqrt((2 / n) ** 3 * math.factorial(k) / (2 * n * math.factorial(n + l)))
    return size * np.exp(-x / 2) * x**l * p


def psi(n: int, l: int, m: int, points):
    """The orbital at an array of points, with z the axis of the atom."""
    _known(n, l, m)
    p = np.asarray(points, float)
    r = np.linalg.norm(p, axis=-1)
    u = p / np.where(r > 0, r, 1.0)[..., None]
    return radial(n, l, r) * ANGULAR[l, m](u[..., 0], u[..., 1], u[..., 2])


def reach(n: int) -> float:
    """The radius of the grid of `cloud`."""
    return 4.0 * n * n + 8 * n


def cloud(n: int, l: int, m: int, count: int, seed: int = SEED) -> np.ndarray:
    """Places of the electron, drawn from psi squared: rows of x, y, z and the sign of the orbital there. The distance
    comes from the sum of r^2 R^2 on a grid, and a direction is kept with a chance that follows the square of the
    angular function. One seed gives one picture."""
    _known(n, l, m)
    grid = 2000
    h = reach(n) / grid
    r = h * np.arange(grid + 1)
    f = (r * radial(n, l, r)) ** 2
    f[0] = 0.0
    total = np.concatenate([[0.0], np.cumsum((f[1:] + f[:-1]) / 2)])
    state, out = seed, []

    def draw():
        nonlocal state
        state = state * 16807 % 2147483647
        return state / 2147483647

    while len(out) < count:
        want = draw() * total[-1]
        i = min(max(int(np.searchsorted(total, want, side="left")) - 1, 0), grid - 1)
        d = h * (i + (want - total[i]) / (total[i + 1] - total[i]))
        while True:
            z, t = 2 * draw() - 1, 2 * math.pi * draw()
            s = math.sqrt(1 - z * z)
            x, y = s * math.cos(t), s * math.sin(t)
            a = float(ANGULAR[l, m](x, y, z))
            if draw() * (2 * l + 1) / (4 * math.pi) <= a * a:
                break
        out.append((d * x, d * y, d * z, -1.0 if a * float(radial(n, l, d)) < 0 else 1.0))
    return np.array(out)


# ---------------------------------------------------------------------------------------------- Hückel
def huckel(n: int, bonds) -> tuple[np.ndarray, np.ndarray]:
    """The pi orbitals of n atoms, each with one p orbital, that the pairs `bonds` join: (x, c). The orbital k has the
    energy alpha + x[k] beta and the coefficient c[j, k] at the atom j. The lowest orbital is the first."""
    a = np.zeros((n, n))
    for i, j in bonds:
        a[i, j] = a[j, i] = 1.0
    x, c = np.linalg.eigh(a)
    return x[::-1], c[:, ::-1]


def ring(n: int) -> list[tuple[float, int, np.ndarray]]:
    """The pi orbitals of a ring of n equal atoms in closed form, from the lowest: x of the energy alpha + x beta, the
    count of the planes across the ring where the orbital is zero, and the coefficients. Two orbitals of one energy
    are the cosine and the sine; any mixture of them is as good."""
    out = []
    j = np.arange(n)
    for k in range(n // 2 + 1):
        for f in (np.cos, np.sin):
            if f is np.sin and k in (0, n / 2):
                continue
            c = f(2 * math.pi * j * k / n)
            c = c / np.linalg.norm(c)
            out.append((2 * math.cos(2 * math.pi * k / n), k, np.where(np.abs(c) < 1e-12, 0.0, c)))
    return out
