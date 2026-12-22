"""Orbital boxes: one box for each orbital, one arrow for each electron.

    from chb.figlib import HALF, boxes, figure

    @figure("p1-07-nitrogen", size=(HALF, 0.8), kind="orbital", alt="...")
    def nitrogen(c):
        boxes.draw(c, "1s2 2s2 2p3", of="N")

A figure gives a configuration, and the arrows follow from it: one electron in each box of a subshell first, all with
the arrow up, and then the second ones with the arrow down. The helper stops when a subshell has more electrons than
places, when the electrons do not add up to the atom or the ion in `of`, or when a box has two equal arrows. A picture
of a wrong answer is possible: it says so (`wrong=True`), and it gets a mark.

`ground` gives the configuration of the rule of n + l. It is a rule and not a measurement: for some atoms, as Cr and
Cu, the measured one is another. The measured ones are in elements.yaml of the handbook.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import style
from .elements import SYMBOLS
from .tikz import FILL, MAIN, Canvas, tint

LETTERS = "spdf"
SIDE = 0.52          # the side of a box, in cm
STEP = 0.72          # between two floors of the arrangement by energy, in cm
GAP = 0.3            # between two subshells in a row
CORES = {"He": 2, "Ne": 10, "Ar": 18, "Kr": 36, "Xe": 54, "Rn": 86}

Config = dict[str, int]


# ------------------------------------------------------------------------------------------- configurations
def places(subshell: str) -> int:
    """The orbitals of a subshell: 1 for s, 3 for p, 5 for d, 7 for f."""
    m = re.fullmatch(r"([1-9])([spdf])", subshell)
    if not m or LETTERS.index(m[2]) >= int(m[1]):
        raise ValueError(f"{subshell!r} is no subshell: a shell n has the letters s, p, d, f up to l = n - 1")
    return 2 * LETTERS.index(m[2]) + 1


def by_energy(subshell: str) -> tuple[int, int]:
    """The place of a subshell in the rule of n + l: the smaller sum first, and for equal sums the smaller n."""
    places(subshell)
    n = int(subshell[0])
    return n + LETTERS.index(subshell[1]), n


ORDER = sorted((f"{n}{x}" for n in range(1, 9) for x in LETTERS[:n]), key=by_energy)


def ground(electrons: int) -> Config:
    """The configuration of an atom with so many electrons by the rule of n + l."""
    out: Config = {}
    for s in ORDER:
        if electrons <= 0:
            break
        out[s] = min(electrons, 2 * places(s))
        electrons -= out[s]
    return out


def read(text: str) -> tuple[str, Config]:
    """The core and the subshells of a configuration as "[Ar] 3d6 4s2": ("Ar", {"3d": 6, "4s": 2})."""
    words = text.split()
    core = ""
    if words and (m := re.fullmatch(r"\[(\w+)\]", words[0])):
        if m[1] not in CORES:
            raise ValueError(f"[{m[1]}] is no core: the cores are {', '.join(CORES)}")
        core, words = m[1], words[1:]
    out: Config = {}
    inner = ground(CORES[core]) if core else {}
    for w in words:
        m = re.fullmatch(r"([1-9][spdf])(\d+)", w)
        if not m:
            raise ValueError(f"{w!r} is no subshell with its electrons, as 2p4")
        s, n = m[1], int(m[2])
        if n > 2 * places(s):
            raise ValueError(f"{w}: the subshell {s} has {2 * places(s)} places for electrons")
        if s in out or s in inner:
            raise ValueError(f"{s} stands twice in {text!r}" + (f": it is in [{core}]" if s in inner else ""))
        out[s] = n
    return core, out


def electrons(text: str) -> int:
    core, config = read(text)
    return CORES.get(core, 0) + sum(config.values())


def electrons_of(species: str) -> int:
    """The electrons of an atom or an ion of one atom: 26 for Fe, 24 for Fe^2+, 18 for Cl^-."""
    m = re.fullmatch(r"([A-Z][a-z]?)(?:\^?(\d*)([+-]))?", species)
    if not m or m[1] not in SYMBOLS:
        raise ValueError(f"{species!r} is no atom and no ion of one atom, as Fe or Fe^2+")
    charge = int(m[2] or 1) * (1 if m[3] == "+" else -1) if m[3] else 0
    return SYMBOLS.index(m[1]) + 1 - charge


def fill(n: int, boxes: int) -> list[str]:
    """The arrows of n electrons in a subshell, one text for each box: one each first, "u", and then "ud"."""
    return ["ud" if i < n - boxes else "u" if i < n else "" for i in range(boxes)]


def broken(config: Config, arrows: dict[str, list[str]]) -> list[str]:
    """The rules that the arrows break: "pauli" (two equal arrows or three arrows in a box), "hund" (a pair beside an
    empty box, or single arrows that point both ways), "order" (a subshell with a place while a higher one in the rule
    of n + l has electrons)."""
    out = []
    if any(len(b) > 2 or len(set(b)) < len(b) for a in arrows.values() for b in a):
        out.append("pauli")
    for a in arrows.values():
        singles = {b for b in a if len(b) == 1}
        if len(singles) > 1 or (any(len(b) > 1 for b in a) and "" in a):
            out.append("hund")
            break
    have = [s for s in ORDER if config.get(s)]
    if have and any(config.get(s, 0) < 2 * places(s) for s in ORDER[:ORDER.index(have[-1])]):
        out.append("order")
    return out


# ------------------------------------------------------------------------------------------------ the page
@dataclass
class Boxes:
    """What `draw` drew: the middle of each box, for arrows and labels of the figure."""

    c: Canvas
    side: float
    middle: dict[tuple[str, int], tuple[float, float]] = field(default_factory=dict)
    right: float = 0.0         # the right end of the row
    broken: list[str] = field(default_factory=list)

    def box(self, subshell: str, i: int = 1) -> tuple[float, float]:
        """The middle of box i of a subshell, counted from 1 on the left."""
        return self.middle[subshell, i]

    def top(self, subshell: str, i: int = 1) -> tuple[float, float]:
        x, y = self.box(subshell, i)
        return x, y + self.side / 2


def spin(c: Canvas, x: float, y: float, arrows: str, height: float = SIDE, color="ink", colors=None):
    """The electrons at one place, as half arrows: "u" up, "d" down, "ud" a pair with the up arrow on the left. colors
    gives each arrow its own colour."""
    wide = 0.24 * height
    for k, a in enumerate(arrows):
        if a not in "ud":
            raise ValueError(f"the arrows {arrows!r} are written with u (up) and d (down)")
        px = x + (k - (len(arrows) - 1) / 2) * wide
        s = 1 if a == "u" else -1
        h = 0.34 * height
        ink = colors[k] if colors else color
        c.path([(px, y - s * h), (px, y + s * h)], color=ink, width=1.1, layer=MAIN)
        side = -1 if a == "u" else 1              # the half tip is on the outer side of a pair
        c.path([(px, y + s * h), (px + side * 0.13 * height, y + s * (h - 0.2 * height))], color=ink, width=1.1,
               layer=MAIN)


def draw(c: Canvas, configuration: str, of: str = "", at=(0.0, 0.0), by: str = "row", arrows=None, empty=(),
         mark=None, only=None, labels: bool = True, counts: bool = False, wrong: bool = False, excited: bool = False,
         side: float = SIDE, title: str = "", space: float = 1.5) -> Boxes:
    """Draw the boxes of a configuration with the lower left corner of the first box at `at`.

    of          the atom or the ion, as "Fe" or "Fe^2+": the electrons are counted against it
    by          "row": one after the other as written. "energy": one floor for each subshell in the order of n + l, with
                s, p, d and f beside each other; the floors have equal distances, so the figure is not to scale
    arrows      {"2p": "ud u u"}: the arrows of a subshell, box by box ("-" is an empty box), in place of the usual ones
    empty       subshells with no electron that are drawn too, as ("3d",)
    mark        {"2p": (4,)}: the electrons that stand out in the accent, counted in the order in which they come in
    only        the subshells to draw, when the inner ones are left out; they count all the same
    counts      the labels are 2p^4 and not 2p
    wrong       the picture of a wrong answer: the arrows may break a rule, and a cross stands at the right end
    excited     an atom that took up energy: the arrows may break the rule of Hund, and no cross stands there
    title       words at the left of a row, as the name of the atom, in a column that is `space` cm wide
    """
    core, config = read(configuration)
    if of and electrons(configuration) != electrons_of(of):
        raise ValueError(f"{configuration} has {electrons(configuration)} electrons, and {of} has {electrons_of(of)}")
    if by not in ("row", "energy"):
        raise ValueError('by is "row" or "energy"')
    for s in empty:
        if config.get(s) or (core and s in ground(CORES[core])):
            raise ValueError(f"{s} is not empty")
        config.setdefault(s, 0)
    hands = _arrows(config, arrows or {})
    bad = broken((ground(CORES[core]) if core else {}) | config, hands)
    if "pauli" in bad and not wrong:
        raise ValueError("a box has two equal arrows or three arrows: wrong=True is for the picture of a wrong answer")
    if "hund" in bad and not (wrong or excited):
        raise ValueError("the arrows break the rule of Hund: wrong=True is for the picture of a wrong answer, and "
                         "excited=True for an atom that took up energy")
    show = [s for s in config if only is None or s in only]
    if only is not None and set(only) - set(config):
        raise ValueError(f"no {', '.join(sorted(set(only) - set(config)))} in {configuration}")
    out = Boxes(c, side, broken=bad)
    c.fixed = 1.0
    x, y = at
    spots = _row(c, x, y, core, show, title, side, space) if by == "row" else _floors(x, y, show, side)
    for s, (x0, y0) in spots.items():
        accent = _marked(hands[s], (mark or {}).get(s, ()), s)
        for i, a in enumerate(hands[s]):
            px = x0 + (i + 0.5) * side
            l, r = px - side / 2, px + side / 2
            c.polygon([(l, y0), (r, y0), (r, y0 + side), (l, y0 + side)],
                      fill=tint("accent", 0.88) if any(accent[i]) else "white", width=style.CONSTR, layer=FILL)
            spin(c, px, y0 + side / 2, a, side, colors=["accent" if m else "ink" for m in accent[i]])
            out.middle[s, i + 1] = (px, y0 + side / 2)
        out.right = max(out.right, x0 + len(hands[s]) * side)
        if labels:
            name = f"{s[0]}\\mathrm{{{s[1]}}}" + (f"^{{{config[s]}}}" if counts and config[s] else "")
            if by == "row":
                c.label((x0 + len(hands[s]) * side / 2, y0), name, pos="below")
            else:
                c.label((x0, y0 + side / 2), name, pos="left")
    if wrong:
        px, py, r = out.right + 0.35, y + side / 2, 0.13
        for d in (-1, 1):
            c.segment((px - r, py - d * r), (px + r, py + d * r), color="accent", width=2.0)
    return out


def _arrows(config: Config, given: dict) -> dict[str, list[str]]:
    out = {s: fill(n, places(s)) for s, n in config.items()}
    for s, text in given.items():
        a = ["" if w == "-" else w for w in text.split()]
        if s not in config or len(a) != places(s) or re.search("[^ud]", "".join(a)):
            raise ValueError(f"the arrows {text!r} are not {places(s)} boxes of a subshell {s} of this configuration, "
                             'written as "ud u -"')
        if sum(map(len, a)) != config[s]:
            raise ValueError(f"the arrows {text!r} are {sum(map(len, a))} electrons, and {s} has {config[s]}")
        out[s] = a
    return out


def _marked(arrows: list[str], mark, s: str) -> list[list[bool]]:
    """For each arrow of each box, whether it stands out. The electrons come in one to each box, and then the second."""
    order = [(i, k) for k in range(max([len(a) for a in arrows] + [1])) for i, a in enumerate(arrows) if k < len(a)]
    out = [[False] * len(a) for a in arrows]
    for m in mark:
        if not 1 <= m <= len(order):
            raise ValueError(f"{s} has no electron {m}")
        i, k = order[m - 1]
        out[i][k] = True
    return out


def _row(c: Canvas, x, y, core, show, title, side, space) -> dict:
    if title:
        c.text((x, y + side / 2), title, pos="right", gap=0)
        x += space
    if core:
        c.label((x, y + side / 2), rf"[\mathrm{{{core}}}]", pos="right", gap=0)
        x += 0.75
    out = {}
    for s in show:
        out[s] = (x, y)
        x += places(s) * side + GAP
    return out


def _floors(x, y, show, side) -> dict:
    """One floor for each subshell from the lowest one up, and a column for each of the letters s, p, d and f."""
    rank = sorted(show, key=by_energy)
    column, at = {}, x
    for letter in LETTERS:
        if any(s[1] == letter for s in show):
            column[letter] = at
            at += (2 * LETTERS.index(letter) + 1) * side + 2.4 * GAP
    return {s: (column[s[1]], y + i * STEP) for i, s in enumerate(rank)}
