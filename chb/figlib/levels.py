"""Energy levels as lines at their heights, with jumps as arrows.

    from chb.figlib import WIDE, figure, levels

    @figure("p1-05-hydrogen", size=(WIDE, 3.2), kind="energy", alt="...")
    def hydrogen(c):
        a = levels.Axis(c, -14, 1, step=2)
        h = a.column({"n = 1": -13.598, "n = 2": -3.400, "n = 3": -1.511}, title="H")
        h.jump("n = 3", "n = 2", "nm")

A level has a value, and its height follows from it. The energy and the wavelength of a jump are computed from the two
levels, so the figure cannot say another number than the one that its levels give. With even=... the levels stand at
equal distances, and the figure says "not to scale".
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import style
from .boxes import spin
from .tikz import BACK, FILL, MARK, Canvas, tint

H = 6.62607015e-34          # J s, exact in the SI since 2019, as the next three
LIGHT = 299792458.0         # m/s
E = 1.602176634e-19         # C
AVOGADRO = 6.02214076e23    # 1/mol
JOULE = {"eV": E, "kJ/mol": 1000 / AVOGADRO}
UNIT = {"eV": r"\mathrm{eV}", "kJ/mol": r"\mathrm{kJ/mol}", "nm": r"\mathrm{nm}"}
APART = 0.4                 # the least distance of two labels, in cm


def convert(value: float, unit: str, to: str) -> float:
    """An energy of one particle in eV, or of one mole of them in kJ/mol, in the other unit; `to` may be "nm": the
    wavelength of the light (in a vacuum) whose photon has this energy."""
    joule = value * JOULE[unit]
    if to == "nm":
        if not joule:
            raise ValueError("a jump between equal levels has no light")
        return H * LIGHT / abs(joule) * 1e9
    return joule / JOULE[to]


def spread(values, least: float = APART) -> list[float]:
    """The heights of labels as near to their levels as they can be when two of them are at least `least` apart."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    groups: list[list] = []            # [the sum of (value - its place in the group), the count, the first index]
    for k, i in enumerate(order):
        groups.append([values[i], 1, k])
        while len(groups) > 1:
            (sa, na, ka), (sb, nb, _) = groups[-2:]
            if sa / na + na * least <= sb / nb + 1e-12:
                break
            groups[-2:] = [[sa + sb - nb * na * least, na + nb, ka]]
    out = [0.0] * len(values)
    for s, n, k in groups:
        for j in range(n):
            out[order[k + j]] = s / n + j * least
    return out


class Axis:
    """The upright axis of energy from `low` to `high`. The lower end is at `at`, and `height` is in cm. With
    even=[values] the values stand at equal distances, the axis has no numbers, and it says "not to scale"."""

    def __init__(self, c: Canvas, low: float = 0.0, high: float = 1.0, unit: str = "eV", height: float = 6.0,
                 step: float | None = None, at=(0.0, 0.0), even=None, name: str = "E", numbers: bool = True):
        if unit not in JOULE:
            raise ValueError(f"the unit is {' or '.join(JOULE)}, not {unit}")
        self.even = sorted(set(even)) if even is not None else None
        if self.even is not None and len(self.even) < 2:
            raise ValueError("an even ladder has two levels or more")
        if self.even is None and high <= low:
            raise ValueError("the axis goes from a low energy to a higher one")
        self.c, self.low, self.high, self.unit, self.height, self.at = c, low, high, unit, height, at
        self.next = at[0] + 0.55           # where the next column begins
        c.fixed = 1.0
        x, y = at
        c.path([(x, y), (x, y + height + 0.3)], color="ink", width=style.AXIS, arrow="->", layer=BACK)
        if self.even is not None or not numbers:
            c.label((x, y + height + 0.3), name, pos="left")
            if self.even is not None:
                c.text((x, y - 0.1), "not to scale", pos="below right", color="muted", gap=1)
            return
        c.label((x, y + height + 0.3), rf"{name}\;({UNIT[unit]})", pos="left")
        step = step or _step(high - low)
        k = math.ceil(low / step - 1e-9)
        while k * step <= high + 1e-9 * step:
            v = k * step
            c.tick((x, self.y(v)), direction=(1, 0))
            c.label((x, self.y(v)), f"{_digits(v, step)}", pos="left", tick=True, size="footnotesize", gap=3)
            k += 1

    def y(self, value: float) -> float:
        """The height of an energy on the canvas."""
        if self.even is not None:
            e = self.even
            if not e[0] <= value <= e[-1]:
                raise ValueError(f"{value} is not on the axis, {e[0]} to {e[-1]}")
            i = next(i for i in range(len(e) - 1) if value <= e[i + 1])
            return self.at[1] + (0.05 + 0.9 * (i + (value - e[i]) / (e[i + 1] - e[i])) / (len(e) - 1)) * self.height
        if not self.low <= value <= self.high:
            raise ValueError(f"{value} {self.unit} is not on the axis, {self.low} to {self.high}")
        return self.at[1] + (value - self.low) / (self.high - self.low) * self.height

    def free(self, words: str = "free", x1: float | None = None, above: float = 0.0):
        """A grey field from `above` to the top of the axis: the electron has left, and each energy is possible."""
        x0, x1 = self.at[0], x1 if x1 is not None else self.next - 0.55
        top = self.at[1] + self.height
        self.c.path([(x0, self.y(above)), (x1, self.y(above)), (x1, top), (x0, top)], color=None, closed=True,
                    fill=tint("muted", 0.8), layer=BACK)
        self.c.text((x0 + 0.1, (self.y(above) + top) / 2), words, pos="right", gap=1)

    def column(self, levels: dict[str, float], width: float = 2.6, title: str = "", values: bool = False,
               labels: str = "right", gap: float = 1.4) -> Column:
        """The levels {name: energy} as lines `width` cm long, in the next free place. The names stand on the side
        `labels` ("left", "right" or "" for none), with their values when values=True. Names that would touch move
        apart, and a thin line leads each to its level."""
        if labels not in ("left", "right", ""):
            raise ValueError('labels is "left", "right" or ""')
        x0 = self.next + (gap if labels == "left" else 0)
        x1 = x0 + width
        out = Column(self, dict(levels), x0, x1)
        for v in levels.values():
            self.c.path([(x0, self.y(v)), (x1, self.y(v))], color="ink", width=style.VECTOR, layer=FILL)
        if labels:
            s = 1 if labels == "right" else -1
            x = x1 if s > 0 else x0
            tall = [self.y(v) for v in levels.values()]
            for (name, v), y, t in zip(levels.items(), tall, spread(tall), strict=True):
                if abs(t - y) > 0.03:
                    self.c.path([(x + s * 0.05, y), (x + s * 0.28, t)], color="muted", width=style.CONSTR, layer=BACK)
                text = _words(name) + (rf",\ {v:g}\ {UNIT[self.unit]}" if values else "")
                self.c.label((x + s * (0.28 if abs(t - y) > 0.03 else 0.02), t), text, pos=labels, gap=1.5)
        if title:
            self.c.text(((x0 + x1) / 2, self.at[1] + self.height + 0.3), title, pos="center")
        self.next = x1 + (gap if labels == "right" else 0.55)
        return out


@dataclass
class Column:
    """Levels over each other in one place of the axis."""

    axis: Axis
    levels: dict[str, float]
    x0: float
    x1: float
    used: list[float] = field(default_factory=list)

    def value(self, level) -> float:
        """The energy of a level by its name, or a number as it is."""
        if isinstance(level, (int, float)):
            return level
        if level not in self.levels:
            raise ValueError(f"no level {level!r}: the levels are {', '.join(self.levels)}")
        return self.levels[level]

    def difference(self, a, b, unit: str = "") -> float:
        """The energy that goes in from a to b (below zero when it goes out), in the unit of the axis or in `unit`;
        "nm" gives the wavelength of its light."""
        return convert(self.value(b) - self.value(a), self.axis.unit, unit or self.axis.unit)

    def jump(self, a, b, label: str = "", x: float | None = None, color: str = "accent", digits: int = 3,
             pos: str = "right", at: float | None = None, dash: str = "solid") -> tuple[float, float, float]:
        """An arrow from level a to level b. The label is "eV", "kJ/mol" or "nm" for a number that is computed from the
        levels, with so many digits, or words. x is the place in the column from 0 to 1; without it the arrows stand
        side by side from the left. `at` is the energy where the label stands, in the middle of the arrow without it.
        Gives back the place and the two heights."""
        if x is None:
            x = 0.12 + 0.2 * len(self.used)
        if not 0 <= x <= 1:
            raise ValueError(f"the column has no room for one more arrow at {x:.2f}: give x, or a wider column")
        self.used.append(x)
        px = self.x0 + x * (self.x1 - self.x0)
        ya, yb = self.axis.y(self.value(a)), self.axis.y(self.value(b))
        if abs(ya - yb) < 1e-9:
            raise ValueError("a jump goes to another level")
        c = self.axis.c
        c.path([(px, ya), (px, yb)], color=color, width=style.CURVE, arrow="->", dash=dash, layer=MARK)
        if label in UNIT:
            label = rf"{_round(abs(self.difference(a, b, label)), digits)}\ {UNIT[label]}"
        else:
            label = _words(label)
        if label:
            y = (ya + yb) / 2 if at is None else self.axis.y(at)
            c.label((px, y), label, pos=pos, color=color, halo=True, gap=3)
        return px, ya, yb

    def electrons(self, level, arrows: str = "ud", x: float = 0.5, color: str = "ink"):
        """The electrons of a level as arrows on its line: "u", "d" or "ud"."""
        if arrows not in ("u", "d", "ud"):
            raise ValueError('a level of one orbital has "u", "d" or "ud"')
        spin(self.axis.c, self.x0 + x * (self.x1 - self.x0), self.axis.y(self.value(level)), arrows, 0.62, color=color)


def _words(text: str) -> str:
    """A name as math when it is a formula (n = 2, 3\\mathrm{d}), and as words when it has a word."""
    letters = "".join(ch if ch.isalpha() else " " for ch in text)
    plain = "\\" not in text and any(len(w) > 1 for w in letters.split())
    return rf"\text{{{text}}}" if plain else text


def _round(v: float, digits: int) -> str:
    """A number with so many significant digits, with no power of ten."""
    return f"{v:.{max(0, digits - 1 - math.floor(math.log10(v)))}f}"


def _digits(v: float, step: float) -> str:
    places = max(0, -math.floor(math.log10(step) + 1e-9))
    return f"{v + 0.0:.{places}f}"


def _step(span: float) -> float:
    ten = 10.0 ** math.floor(math.log10(span / 4))
    return next(k * ten for k in (1, 2, 5, 10) if span / (k * ten) <= 8)
