"""The colours of the elements and of a few roles, the same in every figure of every volume.

A chemist knows the colours of a molecular model: white hydrogen, dark carbon, blue nitrogen, red oxygen. This module
keeps them, moved a little so that each pair of the common elements stays apart for a reader with protanopia,
deuteranopia or tritanopia (style.simulate, then the CIE 1976 difference). Colour is never the only sign. An atom also
carries its symbol, or a mark when it is too small for letters, and two common elements with the same mark differ by
MARK_LIGHTNESS in lightness, so that they read in grey. `check()` tests all of this.

    from chb.figlib import elements as el

    el.colour("O")                      # "#C30503", for any colour argument of a Canvas
    el.atom(c, (0, 0), "Na")            # a ball with its symbol
    el.atom(c, (1, 0), "O", r=0.1, show="mark")
    el.atom(c, (2, 0), "Ca", charge=2)  # an ion
    el.word_colour("S")                 # the colour of the letter S on white paper, dark enough to read
    el.role("negative")                 # the colour of negative charge

An element that is not in COMMON has the pale colour of its family, and always its symbol.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import style
from .tikz import MAIN, text_size

SYMBOLS = ("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb "
           "Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu "
           "Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db "
           "Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og").split()

# The common elements: the colour of the ball and its mark.
COMMON = {
    "H": ("FFFFFF", "plain"), "C": ("43474D", "plain"), "N": ("0353C9", "bar"), "O": ("C30503", "dot"),
    "F": ("B9DF8D", "ring"), "Na": ("B190FE", "cross"), "Mg": ("5EE1BD", "dot"), "P": ("FFA621", "triangle"),
    "S": ("F9E370", "bar"), "Cl": ("5DB77D", "plain"), "K": ("975FA4", "half"), "Ca": ("A7E0FE", "half"),
    "Fe": ("E57936", "stripes"), "Cu": ("AB6241", "ring"), "Br": ("691310", "ring"), "I": ("590674", "cross"),
}
MARKS = ("plain", "dot", "ring", "bar", "stripes", "cross", "half", "triangle")
MARK_LIGHTNESS = 25.0      # the least difference of L* (0 to 100) of two common elements with one mark

NONMETALS = {"H", "He", "C", "N", "O", "F", "Ne", "P", "S", "Cl", "Ar", "Se", "Br", "Kr", "I", "Xe", "Rn"}
METALLOIDS = {"B", "Si", "Ge", "As", "Sb", "Te"}
FAMILIES = {"metal": "CBD2DA", "metalloid": "D9CDA9", "nonmetal": "E9D3E6"}

# One colour for each side of an opposition. Negative is red and positive is blue, as on a map of the electrostatic
# potential of a molecule. A charge also carries its sign, and heat and reactants their words.
ROLES = {"positive": "1D4ED8", "negative": "BE123C", "heat in": "0284C7", "heat out": "B45309",
         "reactant": "86198F", "product": "0F6868"}


@dataclass(frozen=True)
class Element:
    symbol: str
    number: int
    fill: str          # the colour of the ball, a hex colour without #
    ink: str           # the colour of the letters on the ball
    mark: str          # "" for an element that must carry its symbol


def element(symbol: str) -> Element:
    """The record of an element from its symbol. A symbol that does not exist is an error."""
    if symbol not in SYMBOLS:
        raise ValueError(f"no element has the symbol {symbol!r}")
    fill, mark = COMMON.get(symbol) or (FAMILIES[family(symbol)], "")
    ink = max((style.INK, style.WHITE), key=lambda k: style.contrast(k, fill))
    return Element(symbol, SYMBOLS.index(symbol) + 1, fill, ink, mark)


def family(symbol: str) -> str:
    """metal, metalloid or nonmetal. Six elements are metalloids here: B, Si, Ge, As, Sb and Te. An element that nobody
    has seen in bulk, such as At or Og, counts as a metal: only its colour depends on it."""
    return "nonmetal" if symbol in NONMETALS else "metalloid" if symbol in METALLOIDS else "metal"


def colour(symbol: str) -> str:
    """The colour of an element, in the form that a Canvas takes ("#C30503")."""
    return "#" + element(symbol).fill


def ink(symbol: str) -> str:
    """The colour of letters on the colour of an element."""
    return "#" + element(symbol).ink


def word_colour(symbol: str, least: float = 4.5) -> str:
    """The colour of an element for letters on white: the same hue, darker until its contrast is `least`. Hydrogen and
    the elements outside COMMON are in the ink of the text."""
    if symbol == "H" or symbol not in COMMON:
        element(symbol)
        return "#" + style.INK
    k, c = 0.0, element(symbol).fill
    while style.contrast(c) < least:
        k += 0.02
        c = style.shade(element(symbol).fill, k)
    return "#" + c


def role(name: str) -> str:
    """The colour of a role: positive, negative, heat in, heat out, reactant, product."""
    if name not in ROLES:
        raise ValueError(f"no role {name!r}: the roles are {', '.join(ROLES)}")
    return "#" + ROLES[name]


def formula(symbol: str, charge: int = 0) -> str:
    """The symbol in upright letters with its charge, as TeX math: \\mathrm{Ca}^{2+}."""
    n = "" if abs(charge) == 1 else str(abs(charge))
    return f"\\mathrm{{{symbol}}}" + (f"^{{{n}{'+' if charge > 0 else '-'}}}" if charge else "")


def atom(c, p, symbol: str, r: float = 0.5, show: str = "symbol", charge: int = 0, layer: int = MAIN,
         width: float = style.CONSTR, size: str = "footnotesize"):
    """An atom as a ball of radius r, in the units of the canvas, at the point p of the plane. show is "symbol", "mark"
    for a ball too small for letters (less than about 7 pt in radius), or "none" for an atom that a letter elsewhere
    names. An ion has its charge after the symbol."""
    if show not in ("symbol", "mark", "none"):
        raise ValueError(f"show is symbol, mark or none, not {show!r}")
    e = element(symbol)
    if show == "mark" and not e.mark:
        raise ValueError(f"{symbol} has no mark: show its symbol")
    p = np.asarray(p, float)
    c.circle(p, r, n=36, fill="#" + e.fill, color="ink", width=width, layer=layer)
    if show == "mark":
        _mark(c, p, r, e, layer)
    if show == "symbol":
        # smash: the tail of the g in Mg would push the letters up
        tex, box = formula(symbol, charge), None
        if set(symbol) & set("gpy"):
            tex, box = f"\\smash[b]{{{tex}}}", text_size(tex, size)
        c.label(p, tex, pos="center", color="#" + e.ink, size=size, tick=True, box=box)


def _mark(c, p, r: float, e: Element, layer: int):
    ink = "#" + e.ink
    line = {"color": ink, "width": 0.7, "layer": layer}

    def turned(x, y, a=45):
        a = math.radians(a)
        return p + r * np.array([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)])

    if e.mark == "dot":
        c.circle(p, 0.34 * r, n=24, fill=ink, color=None, layer=layer)
    elif e.mark == "ring":
        c.circle(p, 0.5 * r, n=24, **line)
    elif e.mark in ("bar", "stripes"):
        for y in (0,) if e.mark == "bar" else (-0.4, 0.4):
            x = math.sqrt(1 - y * y)
            c.segment(turned(-x, y), turned(x, y), **line)
    elif e.mark == "cross":
        for a in (45, 135):
            c.segment(turned(-0.6, 0, a), turned(0.6, 0, a), **line)
    elif e.mark == "half":
        t = np.radians(np.linspace(-90, 90, 19))
        c.path(p + r * np.stack([np.cos(t), np.sin(t)], axis=1), color=None, closed=True, fill=ink, layer=layer)
    elif e.mark == "triangle":
        c.path([turned(0.62, 0, a) for a in (90, 210, 330)], color=None, closed=True, fill=ink, layer=layer)


def check() -> list[str]:
    """The faults of the colours. An empty list means that they pass: common elements apart for the four kinds of
    sight, letters with a contrast of 4.5 on their ball, equal marks far apart in lightness, and roles that stay apart
    and read on white."""
    faults = style.check_series([f for f, _ in COMMON.values()], min_contrast=0) + style.check_series(ROLES.values())
    for s in SYMBOLS:
        e = element(s)
        if style.contrast(e.ink, e.fill) < 4.5:
            faults.append(f"{s}: the letters have a contrast of {style.contrast(e.ink, e.fill):.2f} on the ball")
    names = list(COMMON)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            d = abs(style.lab(COMMON[a][0])[0] - style.lab(COMMON[b][0])[0])
            if COMMON[a][1] == COMMON[b][1] and d < MARK_LIGHTNESS:
                faults.append(f"{a} and {b}: one mark, and only {d:.0f} apart in lightness")
    return faults
