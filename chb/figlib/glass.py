"""Glassware in section, in centimetres and millilitres. Each vessel is a shape that turns round its axis, so its
volume follows from the outline, and the level of a liquid from the volume. Parts fit together at their ports.

    from chb.figlib import chem as ch

    f = ch.glass.conical_flask(c, (0, 0), 250, liquid=37.5)
    b = ch.glass.burette(c, f.port("mouth") + (0, 1), 50, reading=12.5)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import elements, style
from .geom import A, fmt
from .tikz import MAIN, tint

WALL = 0.9                 # the line of the glass, in points
LIQUID = 0.72              # the share of white in the colour of a liquid
JOINT = 1.0                # the inner radius of a joint, in cm: each round flask, still head and condenser has it


# --------------------------------------------------------------------------------------------- volume and level
def volume(outline, z: float | None = None) -> float:
    """The volume in mL up to the height z of a vessel with the outline [(radius, height), ...] from the bottom up: a
    sum of cones without a tip."""
    v = 0.0
    for (r0, z0), (r1, z1) in zip(outline, outline[1:], strict=False):
        if z is not None and z <= z0:
            break
        if z is not None and z < z1:
            r1, z1 = r0 + (r1 - r0) * (z - z0) / (z1 - z0), z
        v += math.pi * (z1 - z0) * (r0 * r0 + r0 * r1 + r1 * r1) / 3
    return v


def level(outline, v: float) -> float:
    """The height of v mL of liquid. More than the vessel holds is an error."""
    if not 0 <= v <= volume(outline) + 1e-9:
        raise ValueError(f"{v:g} mL does not fit: the vessel holds {volume(outline):.0f} mL")
    lo, hi = outline[0][1], outline[-1][1]
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if volume(outline, mid) < v else (lo, mid)
    return (lo + hi) / 2


@dataclass
class Piece:
    """A part that has been drawn. port(name) is a point where another part fits, in the units of the drawing."""
    outline: list
    at: np.ndarray
    ports: dict = field(default_factory=dict)
    level: float | None = None

    def port(self, name: str) -> np.ndarray:
        if name not in self.ports:
            raise ValueError(f"no port {name!r}: this part has {', '.join(self.ports)}")
        return A(self.ports[name])


# ----------------------------------------------------------------------------------------------------- drawing
def _ring(outline, at):
    x, y = at
    return [(x + r, y + z) for r, z in outline] + [(x - r, y + z) for r, z in reversed(outline)]


def _cut(outline, z):
    """The outline up to the height z."""
    out = [outline[0]]
    for (r0, z0), (r1, z1) in zip(outline, outline[1:], strict=False):
        if z1 >= z:
            t = 0 if z1 == z0 else (z - z0) / (z1 - z0)
            return [*out, (r0 + t * (r1 - r0), z)]
        out.append((r1, z1))
    return out


def join(c, shapes, mouths=(), inside="white"):
    """Draw hollow shapes that open into each other: first the walls of all, then the inside of all. The walls between
    two shapes that overlap go away. mouths are the pairs of points of the open ends."""
    for pts in shapes:
        c.path(pts, color="ink", width=2 * WALL, closed=True)
    for pts in shapes:
        c.path(pts, color=None, closed=True, fill=inside)
    for p, q in mouths:
        c.path([p, q], color="white", width=2.4 * WALL)


def tube(p, q, r: float) -> list:
    """The section of a straight tube from p to q with the radius r."""
    p, q = A(p), A(q)
    n = r * np.array([-(q - p)[1], (q - p)[0]]) / np.hypot(*(q - p))
    return [p + n, q + n, q - n, p - n]


def _vessel(c, outline, at, liquid: float, colour: str, ports, lip: float = 0.0) -> Piece:
    at = A(at)
    top_r, top_z = outline[-1]
    join(c, [_ring(outline, at)], [(at + (-top_r, top_z), at + (top_r, top_z))])
    if lip:
        for s in (-1, 1):
            c.segment(at + (s * top_r, top_z), at + (s * (top_r + lip), top_z + 0.3 * lip), width=WALL)
    z = None
    if liquid:
        z = level(outline, liquid)
        pour(c, outline, at, z, colour)
    return Piece(outline, at, {k: at + A(v) for k, v in ports.items()}, z)


def pour(c, outline, at, z: float, colour: str = "accent", low: float | None = None):
    """The liquid from the bottom of a vessel (or from the height low) to the height z."""
    part = _cut(outline, z)
    if low is not None:
        part = [(r, h) for r, h in part if h >= low]
    c.path(_ring(part, A(at)), color=None, closed=True, fill=tint(colour, LIQUID))
    r = part[-1][0]
    c.segment(A(at) + (-r, z), A(at) + (r, z), color=colour, width=style.AXIS)


def _to_size(shape, capacity: float, mark: float):
    """The shape made larger or smaller until it holds `capacity` mL up to the height `mark` of the shape."""
    k = (capacity / volume(shape, mark)) ** (1 / 3)
    return [(k * r, k * z) for r, z in shape], k


# ---------------------------------------------------------------------------------------------------- vessels
def beaker(c, at, capacity: float = 250, liquid: float = 0, colour: str = "accent") -> Piece:
    """A beaker with the middle of its floor at `at`. `capacity` fills 0.8 of its height."""
    shape, _ = _to_size([(0, 0), (0.9, 0), (1, 0.1), (1, 2.7)], capacity, 0.8 * 2.7)
    r, z = shape[-1]
    return _vessel(c, shape, at, liquid, colour, {"mouth": (0, z), "side": (r, z / 2), "floor": (0, 0)}, 0.12 * r)


def conical_flask(c, at, capacity: float = 250, liquid: float = 0, colour: str = "accent") -> Piece:
    """A conical flask (Erlenmeyer flask) with the middle of its floor at `at`."""
    shape, _ = _to_size([(0, 0), (0.92, 0), (1, 0.1), (0.99, 0.2), (0.42, 2.2), (0.42, 3.0)], capacity, 1.9)
    r, z = shape[-1]
    return _vessel(c, shape, at, liquid, colour, {"mouth": (0, z), "side": (0.7 * shape[2][0], 0.38 * z),
                                                  "floor": (0, 0)}, 0.25 * r)


def cylinder(c, at, capacity: float = 100, liquid: float = 0, colour: str = "accent", marks=()) -> Piece:
    """A measuring cylinder. marks are volumes on its scale."""
    shape, _ = _to_size([(0, 0), (1, 0), (1, 14)], capacity, 12)
    r, z = shape[-1]
    p = _vessel(c, shape, at, liquid, colour, {"mouth": (0, z), "side": (r, z / 2), "floor": (0, 0)}, 0.3 * r)
    c.segment(p.at + (-1.8 * r, 0), p.at + (1.8 * r, 0), width=2 * WALL)
    _scale(c, p, marks, lambda v: level(shape, v))
    return p


def volumetric_flask(c, at, capacity: float = 100, liquid: float = 0, colour: str = "accent") -> Piece:
    """A volumetric flask. The ring on its neck is the mark of `capacity`."""
    t = np.linspace(-65, 78, 25)
    ball = [(math.cos(math.radians(a)), 0.9 + math.sin(math.radians(a))) for a in t]
    neck = ball[-1][0]
    shape = [(0, ball[0][1]), *ball, (neck, 4.4)]
    shape = [(r, z - ball[0][1]) for r, z in shape]
    shape, k = _to_size(shape, capacity, 3.0)
    r, z = shape[-1]
    p = _vessel(c, shape, at, liquid, colour, {"mouth": (0, z), "side": (0.9 * k, 0.9 * k), "floor": (0, 0),
                                               "mark": (r, 3.0 * k)}, 0.2 * r)
    c.segment(p.at + (-1.3 * r, 3.0 * k), p.at + (1.3 * r, 3.0 * k), width=WALL)
    return p


def round_flask(c, at, capacity: float = 250, liquid: float = 0, colour: str = "accent", neck: float = 3.0) -> Piece:
    """A flask with a round bottom, its lowest point at `at`. `capacity` fills the ball, and the neck has a joint."""
    R = (3 * capacity / (4 * math.pi)) ** (1 / 3)
    if R <= 1.2 * JOINT:
        raise ValueError(f"a round flask of {capacity:g} mL is too small for its joint")
    end = 90 - math.degrees(math.asin(JOINT / R))
    ball = [(R * math.cos(math.radians(a)), R + R * math.sin(math.radians(a))) for a in np.linspace(-90, end, 40)]
    top = ball[-1][1] + neck
    return _vessel(c, [*ball, (JOINT, top)], at, liquid, colour,
                   {"mouth": (0, top), "side": (R, R), "floor": (0, 0), "neck": (JOINT, top - neck / 2)})


def test_tube(c, at, liquid: float = 0, colour: str = "accent", r: float = 0.8, length: float = 15.0) -> Piece:
    """A test tube with its lowest point at `at`."""
    ball = [(r * math.cos(math.radians(a)), r + r * math.sin(math.radians(a))) for a in np.linspace(-90, 0, 12)]
    ports = {"mouth": (0, length), "side": (r, length / 2)}
    return _vessel(c, [*ball, (r, length)], at, liquid, colour, ports, 0.2 * r)


test_tube.__test__ = False      # pytest takes a name that starts with test_ for a test


def _scale(c, p: Piece, marks, height, unit: str = "mL"):
    for v in marks:
        z = height(v)
        r = _cut(p.outline, z)[-1][0]
        c.segment(p.at + (-r, z), p.at + (-0.2 * r, z), width=style.AXIS)
        c.label(p.at + (-r, z), fmt(v) + (f"\\,\\mathrm{{{unit}}}" if v == max(marks) else ""), pos="left",
                size="footnotesize", tick=True)


def burette(c, tip, capacity: float = 50, reading: float = 0, marks=None, length: float = 26.0,
            colour: str = "accent") -> Piece:
    """A burette with its tip at `tip`. The scale starts at 0 at the top, and `reading` is the volume that has left it.
    length is the height of the scale in cm. The width follows from it and from the capacity, so a scale shorter than
    the real one (about 60 cm for 50 mL) makes the burette wider and lets it fit on a page."""
    if not 0 <= reading <= capacity:
        raise ValueError(f"the reading of the burette goes from 0 to {capacity:g} mL")
    r = math.sqrt(capacity / (math.pi * length))
    foot = 4.6
    outline = [(0.14, 0), (0.24, 2.0), (0.24, 3.4), (r, foot), (r, foot + length + 2.0)]
    at = A(tip)
    top = outline[-1][1]
    join(c, [_ring(outline, at)], [(at + (-r, top), at + (r, top)), (at + (-0.14, 0), at + (0.14, 0))])

    def height(v):
        return foot + length * (1 - v / capacity)

    pour(c, outline, at, height(reading), colour)
    c.path([at + p for p in ((-0.75, 2.5), (0.75, 2.5), (0.75, 3.0), (-0.75, 3.0))], fill="white", closed=True,
           width=WALL)
    c.segment(at + (0.75, 2.75), at + (1.25, 2.75), width=2 * WALL)
    c.segment(at + (1.25, 2.3), at + (1.25, 3.2), width=2 * WALL)
    p = Piece(outline, at, {"tip": at, "top": at + (0, top), "side": at + (r, foot + 0.6 * length),
                            "clamp": at + (r, foot + 0.72 * length), "tap": at + (1.25, 2.75)}, height(reading))
    _scale(c, p, range(0, int(capacity) + 1, 10) if marks is None else marks, height)
    return p


# ------------------------------------------------------------------------------------------- stand and heater
def stand(c, x: float, floor: float, top: float, clamps=(), width: float = 9.0, foot: float = 2.0):
    """A stand with its rod at x, from the floor to top. clamps are the points of the glass that it holds. The foot
    reaches `width` from the rod toward the clamps."""
    side = -1 if clamps and clamps[0][0] < x else 1
    a, b = sorted((x - side * foot, x + side * width))
    c.path([(a, floor - 0.7), (b, floor - 0.7), (b, floor), (a, floor)], fill="light", closed=True, width=style.AXIS)
    c.segment((x, floor), (x, top), width=2.2, color="muted")
    for p in clamps:
        p = A(p)
        c.segment((x, p[1]), p, width=1.6, color="muted")
        c.path([(x - 0.4, p[1] - 0.4), (x + 0.4, p[1] - 0.4), (x + 0.4, p[1] + 0.4), (x - 0.4, p[1] + 0.4)],
               fill="muted", color=None, closed=True)


def heater(c, top, width: float = 8.0, height: float = 1.8):
    """A hot plate with the middle of its top at `top`."""
    x, y = top
    c.rounded_rect(x - width / 2, y - height, x + width / 2, y, 0.3, fill="light", width=style.AXIS)
    c.circle((x + 0.32 * width, y - height / 2), 0.35, fill="white", width=style.AXIS)


# ------------------------------------------------------------------------------------------------ distillation
def thermometer(c, bulb, length: float = 9.0, reading: float = 0.6):
    """A thermometer with its bulb at `bulb`. reading is the height of the thread, as a part of the length."""
    (x, y), red = bulb, elements.role("negative")
    c.path([(x - 0.22, y), (x + 0.22, y), (x + 0.22, y + length), (x - 0.22, y + length)], fill="white", closed=True,
           width=0.6)
    c.segment((x, y), (x, y + reading * length), width=1.0, color=red)
    c.circle((x, y), 0.42, fill=red, width=0.6, n=24)


def still(c, joint, slope: float = 20.0, condenser: float = 13.0, drop: float = 3.0) -> Piece:
    """The parts of a simple distillation above the flask, on its joint: the still head with its thermometer, a
    condenser of the type of Liebig that goes down at `slope` degrees, and the bend at its end.

    The bulb of the thermometer is level with the side arm. The water goes in at the low end of the jacket, so that
    the jacket fills. The end of the bend stays open to the air: heat on a closed apparatus can break it."""
    joint = A(joint)
    d = np.array([math.cos(math.radians(slope)), -math.sin(math.radians(slope))])
    n = np.array([-d[1], d[0]])
    turn = joint + (0, 3.4)
    head = tube(joint, joint + (0, 5.6), 0.75)
    start = turn + 4.0 * d
    end = start + condenser * d
    bend = end + 1.8 * d
    a, b = start + 1.0 * d, end - 1.0 * d
    out, into = a + 1.2 * d + 1.4 * n, b - 1.2 * d - 1.4 * n
    join(c, [tube(a, b, 1.4), tube(out, out + 1.3 * n, 0.35), tube(into, into - 1.3 * n, 0.35)],
         [(out + 1.3 * n - 0.35 * d, out + 1.3 * n + 0.35 * d), (into - 1.3 * n - 0.35 * d, into - 1.3 * n + 0.35 * d)],
         inside=tint("accent", 0.86))
    elbow = [bend + 0.5 * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    last = bend + (0, -drop)
    join(c, [head, tube(turn, bend, 0.5), elbow, tube(bend, last, 0.5), tube(joint - (0, 0.9), joint, 0.75)],
         [(joint + (-0.75, 5.6), joint + (0.75, 5.6)), (joint + (-0.75, -0.9), joint + (0.75, -0.9)),
          (last - (0.5, 0), last + (0.5, 0))])
    thermometer(c, turn - (0, 0.1), length=8.0)
    c.path([joint + p for p in ((-0.75, 5.0), (0.75, 5.0), (0.95, 6.2), (-0.95, 6.2))], fill="muted", closed=True,
           width=0.6, layer=MAIN)
    return Piece([], joint, {"head": turn, "thermometer": turn + (0, 7.0), "condenser": (a + b) / 2 + 1.4 * n,
                             "water in": into - 1.3 * n, "water out": out + 1.3 * n, "end": last})
