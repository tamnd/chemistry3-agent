"""The periodic table, with the place of each element from its atomic number, and any property as a colour.

The table has 18 groups and 7 periods. The elements 57 to 71 and 89 to 103 stand in two rows below it, as on the table
of IUPAC, and a star marks their place. A property goes in steps of one hue from light to dark. A reader can tell a few
steps apart, also in grey, but not a smooth scale.
"""

from __future__ import annotations

import numpy as np

from . import elements, style
from .geom import fmt
from .tikz import BACK, tint

NOBLE = (0, 2, 10, 18, 36, 54, 86, 118)
BELOW = 0.45               # the space between the table and the two rows below it, in cells


def period(symbol: str) -> int:
    z = elements.element(symbol).number
    return next(i for i, n in enumerate(NOBLE) if z <= n)


def group(symbol: str) -> int | None:
    """The group from 1 to 18, or None for the 30 elements of the two rows below the table."""
    z, p = elements.element(symbol).number, period(symbol)
    after, left = z - NOBLE[p - 1], NOBLE[p] - z
    if after <= 2 and z != 2:
        return after
    if p >= 6 and 3 <= after <= 17:
        return None
    return 18 - left


def cell(symbol: str) -> tuple[float, float]:
    """The centre of the cell: x is the group, and y goes down from -1 for the first period."""
    g, p = group(symbol), period(symbol)
    if g is not None:
        return float(g), -float(p)
    return elements.element(symbol).number - NOBLE[p - 1] + 0.5, -float(p + 2) - BELOW


def step_of(value: float, steps) -> int:
    """The number of the step that holds the value: a step has its lower end and not its upper end, and the last step
    has both. A value outside all steps is an error, so that no element gets a wrong colour in silence."""
    if not steps[0] <= value <= steps[-1]:
        raise ValueError(f"{value:g} is outside the steps from {steps[0]:g} to {steps[-1]:g}")
    return min(int(np.searchsorted(steps, value, side="right")) - 1, len(steps) - 2)


def shades(n: int, hue: str = "accent") -> list[str]:
    """n colours from light to dark, at equal distances in lightness, so that they stay apart in grey."""
    if not 2 <= n <= 6:
        raise ValueError("use 2 to 6 steps: more do not stay apart in grey")
    full = style.ACCENT if hue == "accent" else hue.lstrip("#")
    light = np.linspace(93, style.lab(full)[0], n)
    out = []
    for want in light:
        lo, hi = 0.0, 1.0
        for _ in range(30):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if style.lab(style.tint(full, mid))[0] < want else (lo, mid)
        out.append("#" + style.tint(full, (lo + hi) / 2))
    return out


def ptable(c, values: dict[str, float] | None = None, steps=None, title: str = "", missing: str = "no value",
           colours: dict[str, str] | None = None, hue: str = "accent", only=None) -> dict[str, tuple[float, float]]:
    """Draw the table with one unit for each cell, and give back the centre of each cell.

    values maps symbols to numbers, and steps are the ends of the steps, one more than there are colours. title is
    the name and the unit of the property, in words, over the key. An element with no value is white, with grey
    letters, and the key says so. colours maps symbols to colours ("#C30503") for a table that shows classes. only is
    a set of symbols: the others are left out."""
    if values is not None and (steps is None or colours is not None):
        raise ValueError("give values with steps, or colours, and not both")
    for s in (*(values or {}), *(colours or {})):
        elements.element(s)
    ramp = shades(len(steps) - 1, hue) if values is not None else []
    places = {s: cell(s) for s in elements.SYMBOLS if only is None or s in only}
    for s, (x, y) in places.items():
        fill = None
        if values is not None and s in values:
            fill = ramp[step_of(values[s], steps)]
        elif colours and s in colours:
            fill = colours[s]
        square(c, x, y, fill)
        if fill:
            word = "#" + max((style.INK, style.WHITE), key=lambda k, f=fill: style.contrast(k, f.lstrip("#")))
        else:
            word = "muted" if values is not None else "ink"
        tex = f"\\mathrm{{{s}}}"
        c.label((x, y), f"\\smash[b]{{{tex}}}" if set(s) & set("gpy") else tex, pos="center", color=word,
                size="footnotesize", tick=True, box=(0.4, 0.25))
    if only is None:
        for row, stars in ((6, r"\ast"), (7, r"\ast\ast")):
            c.label((3, -row), stars, pos="center", size="footnotesize", tick=True)
            c.label((3, -row - 2 - BELOW), stars, pos="left", size="footnotesize", tick=True)
        for g in range(1, 19):
            top = -1 if g in (1, 18) else -2 if g in (2, *range(13, 18)) else -4
            c.label((g, top + 0.5), str(g), pos="above", size="footnotesize", color="muted", tick=True, gap=1.5)
        for p in range(1, 8):
            c.label((0.5, -p), str(p), pos="left", size="footnotesize", color="muted", tick=True)
    if values is not None:
        _key(c, ramp, steps, title, missing if any(s not in values for s in places) else "")
    return places


def square(c, x: float, y: float, fill, w: float = 0.5):
    c.path([(x - w, y - 0.5), (x + w, y - 0.5), (x + w, y + 0.5), (x - w, y + 0.5)], color="muted",
           width=style.CONSTR, closed=True, fill=fill or tint("light", 1.0), layer=BACK)


def _key(c, ramp, steps, title: str, missing: str):
    """The key stands in the empty space over the groups 3 to 12."""
    w = 6.25 / len(ramp)
    x0 = 2.9 if missing else 7.5 - 6.25 / 2
    if title:
        c.text((7.5, -0.75), title)
    for i, fill in enumerate(ramp):
        square(c, x0 + w * (i + 0.5), -1.85, fill, w / 2)
    for i, v in enumerate(steps):
        c.label((x0 + w * i, -2.35), fmt(v), pos="below", size="footnotesize", tick=True, gap=1.5)
    if missing:
        square(c, 11.0, -1.85, None)
        c.text((11.0, -2.35), missing, pos="below", gap=1.5)
