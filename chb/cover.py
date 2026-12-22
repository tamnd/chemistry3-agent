"""The covers of the volumes: one design for the whole series, drawn from the data of volume.yaml.

Each cover has the cloth colour of its shelf, a chemical motif of the shelf drawn in thin cream lines with one mark
in gold, and the type: the series and the level at the top, the code in gold, the title and the author at the
bottom. The number of the volume changes the motif (the shape of a complex, the rings of a molecule, the peaks of a
chromatogram, ...), so each volume of a shelf has its own picture. A school volume has a picture of its subject
(SCHOOL: a hand lens for S1, the three states of matter for S2, a filter for S3, a candle for S4), or a flask. The
number also makes the cloth a little darker (cloth), so two volumes of a shelf side by side differ.

The motif is a list of shapes (lines, circles, polygons) in a box of 700 by 1000 units, the page of the PDF at 7 by
10 inches. Two writers draw the same list:

    art_svg(code, title, level)       the picture without type, for the web: the type of the web cover is HTML
                                      over the picture, in the font of the site (cover_html, and shelf_css for the
                                      colours of a shelf)
    cover_png(vol, ...)               the whole cover with its type, with Pillow, for the PDF and the EPUB

A new volume gets its cover from its code, title and level, with no other input.
"""

from __future__ import annotations

import html
import math
import re
import textwrap

W, H = 700, 1000
BOX = (60, 130, 640, 610)          # the box of the motif: left, top, right, bottom

CREAM = "F6F1E4"
GOLD = "E9C46A"

# The cloth of each shelf: dark enough that cream type has a contrast of 4.5 or more.
CLOTH = {
    "S": "A63D2A",   # School chemistry: brick red
    "F": "1F3654",   # Foundations and methods: navy
    "P": "7D5310",   # Physical chemistry: ochre
    "Q": "4B2A5A",   # Quantum, theoretical and computational chemistry: plum
    "A": "0D5652",   # Analytical chemistry and measurement: deep teal
    "I": "2A468A",   # Inorganic chemistry: cobalt
    "O": "2C5638",   # Organic chemistry: forest green
    "B": "6B1F2D",   # Biochemistry, chemical biology and medicinal chemistry: burgundy
    "M": "2E383E",   # Polymers and materials: graphite
    "E": "46521C",   # Environment, Earth, food and everyday life: olive
    "T": "1E1C34",   # Technology, catalysis, energy and industry: midnight
    "X": "5C3A1E",   # Frontiers: umber
}
SHELF_NAMES = {"S": "School chemistry", "F": "Foundations and methods", "P": "Physical chemistry",
               "Q": "Quantum, theoretical and computational chemistry", "A": "Analytical chemistry and measurement",
               "I": "Inorganic chemistry", "O": "Organic chemistry",
               "B": "Biochemistry, chemical biology and medicinal chemistry", "M": "Polymers and materials",
               "E": "Environment, Earth, food and everyday life",
               "T": "Technology, catalysis, energy and industry", "X": "Frontiers"}
SOURCE = "chb/cover.py of tamnd/chemistry3-agent"


def _rgb(hexs: str) -> tuple[int, int, int]:
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


def _hex(rgb) -> str:
    return "".join(f"{round(c):02X}" for c in rgb)


def mix(a: str, b: str, t: float) -> str:
    """The colour t of the way from a to b."""
    return _hex(x + (y - x) * t for x, y in zip(_rgb(a), _rgb(b), strict=True))


def shelf_of(code: str) -> str:
    return (code[:1] or "A").upper()


def number_of(code: str) -> int:
    m = re.search(r"\d+", code)
    return int(m.group()) if m else 1


def cloth(code: str) -> str:
    """The cloth of a volume: the colour of its shelf, made a little darker by an amount that the number of the
    volume sets, so that two volumes of a shelf side by side are not the same colour. Darker only: the cream type
    keeps its contrast."""
    base = CLOTH.get(shelf_of(code), CLOTH["X"])
    t = (number_of(code) * 0.6180339887) % 1      # the golden ratio spreads the numbers over [0, 1)
    return mix(base, "000000", 0.3 * t)


def palette(code: str) -> dict[str, str]:
    """The colours of a cover: the cloth, the cream of the type, two strengths of line, and the gold."""
    bg = cloth(code)
    return {"bg": bg, "ink": CREAM, "line": mix(bg, CREAM, 0.62), "faint": mix(bg, CREAM, 0.26),
            "fill": mix(bg, CREAM, 0.12), "gold": GOLD}


def luminance(hexs: str) -> float:
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in _rgb(hexs))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ------------------------------------------------------------------ the shapes

# A shape is a tuple: ("line", points, colour, width), ("circle", cx, cy, r, fill, stroke, width) or
# ("poly", points, fill, stroke, width). A colour is a role of palette() or None.

class Rng:
    """A small linear congruential generator, so that a motif is the same on every machine and in every run."""

    def __init__(self, seed: int):
        self.s = (seed * 2654435761 + 12345) % 2**32

    def __call__(self) -> float:
        self.s = (1664525 * self.s + 1013904223) % 2**32
        return self.s / 2**32


def _clip(p, q, box):
    """The part of the segment pq in the box (Liang and Barsky), or None."""
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, x0 - box[0]), (dx, box[2] - x0), (-dy, y0 - box[1]), (dy, box[3] - y0)):
        if pp == 0:
            if qq < 0:
                return None
            continue
        t = qq / pp
        if pp < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return (x0 + t0 * dx, y0 + t0 * dy), (x0 + t1 * dx, y0 + t1 * dy)


def _centre():
    return (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2


def _arc(x0, x1, y, h, up=True, k=24):
    """Half of an ellipse from (x0, y) to (x1, y), h high, above the line or below it."""
    cx, rx = (x0 + x1) / 2, (x1 - x0) / 2
    s = -1 if up else 1
    return [(cx - rx * math.cos(math.pi * i / k), y + s * h * math.sin(math.pi * i / k)) for i in range(k + 1)]


def _arrow(p, q, role, width, head=26) -> list:
    """A line from p to q with a filled head at q."""
    (x0, y0), (x1, y1) = p, q
    a = math.atan2(y1 - y0, x1 - x0)
    left = (x1 - head * math.cos(a - 0.42), y1 - head * math.sin(a - 0.42))
    right = (x1 - head * math.cos(a + 0.42), y1 - head * math.sin(a + 0.42))
    back = (x1 - 0.8 * head * math.cos(a), y1 - 0.8 * head * math.sin(a))
    return [("line", [p, back], role, width), ("poly", [q, left, right], role, None, 0)]


def _inside(pts, box=BOX, pad=0) -> list:
    """The runs of a polyline that stay in the box, each of two points or more."""
    runs, cur = [], []
    for x, y in pts:
        if box[0] - pad <= x <= box[2] + pad and box[1] - pad <= y <= box[3] + pad:
            cur.append((x, y))
        else:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
    if len(cur) > 1:
        runs.append(cur)
    return runs


def _flask(cx, top, floor, neck, base) -> list:
    """The outline of a conical flask, open at the top: neck and base are half widths, floor is the table."""
    sh = top + 0.34 * (floor - top)
    return [(cx - neck - 12, top), (cx - neck, top + 10), (cx - neck, sh), (cx - base, floor - 24),
            (cx - base + 20, floor), (cx + base - 20, floor), (cx + base, floor - 24), (cx + neck, sh),
            (cx + neck, top + 10), (cx + neck + 12, top)]


def school_flask(n: int) -> list:
    """A conical flask on a table with a liquid that gives bubbles; one bubble is gold. The number sets the level of
    the liquid and the places of the bubbles."""
    rng = Rng(n * 11 + 3)
    cx, top, floor, neck, base = (BOX[0] + BOX[2]) / 2, BOX[1] + 30, BOX[3] - 20, 46, 200
    sh = top + 0.34 * (floor - top)

    def half(y):                                               # half the width inside the glass at the height y
        return neck if y < sh else neck + (base - neck) * (y - sh) / (floor - 24 - sh)
    level = sh + (0.25 + 0.09 * (n % 5)) * (floor - sh)
    out = [("poly", [(cx - half(level), level), (cx + half(level), level), (cx + base, floor - 24),
                     (cx + base - 20, floor), (cx - base + 20, floor), (cx - base, floor - 24)], "fill", None, 0)]
    out.append(("line", [(cx - half(level), level), (cx + half(level), level)], "line", 2.6))
    for i in range(16):
        y = floor - 40 - (floor - 40 - top) * (i + 0.4 * rng()) / 16
        r = 6 + 9 * rng()
        x = cx + (half(y) - r - 8) * (2 * rng() - 1)
        out.append(("circle", x, y, r, "gold" if i == 5 else None, None if i == 5 else "line", 0 if i == 5 else 2))
    out.append(("line", _flask(cx, top, floor, neck, base), "ink", 4))
    out.append(("line", [(BOX[0] + 10, floor + 4), (BOX[2] - 10, floor + 4)], "faint", 3))
    return out


def school_lens(n: int) -> list:
    """A hand lens over a sheet of small squares: in the lens the squares are large, and one is gold."""
    cx, cy, rad = BOX[0] + 270, BOX[1] + 210, 165
    out = []
    for i in range(13):
        for j in range(11):
            x, y = BOX[0] + 14 + 46 * i, BOX[1] + 10 + 46 * j
            if math.dist((x, y), (cx, cy)) > rad + 24:
                out.append(("poly", [(x - 11, y - 11), (x + 11, y - 11), (x + 11, y + 11), (x - 11, y + 11)],
                            None, "faint", 2))
    out.append(("line", [(cx + 0.72 * rad, cy + 0.72 * rad), (BOX[2] - 20, BOX[3] - 5)], "line", 22))
    for i in range(-1, 2):
        for j in range(-1, 2):
            x, y, h = cx + 92 * i, cy + 92 * j, 34
            role = "gold" if i == j == 0 else "fill"
            out.append(("poly", [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)], role, "line", 2.4))
    out.append(("circle", cx, cy, rad, None, "ink", 7))
    return out


def school_states(n: int) -> list:
    """The same 16 particles three times: in rows (a solid), touching with no order (a liquid), far apart (a gas).
    One particle of each is gold."""
    r, w, gap = 17, 176, 26
    y0, y1 = BOX[1] + 90, BOX[3] - 40
    liquid = [(24, 18), (62, 20), (100, 17), (139, 19), (43, 51), (82, 52), (121, 50), (157, 52), (21, 74), (60, 85),
              (102, 84), (140, 86), (30, 110), (76, 119), (117, 118), (155, 121)]
    gas = [(30, 330), (120, 345), (75, 290), (150, 262), (28, 245), (95, 226), (140, 180), (48, 170), (24, 108),
           (92, 130), (150, 95), (60, 62), (118, 42), (26, 28), (156, 28), (100, 185)]
    out = []
    for k in range(3):
        x0 = BOX[0] + k * (w + gap)
        spots = [(24 + 36 * (i % 4), 18 + 35 * (i // 4)) for i in range(16)] if k == 0 else (liquid, gas)[k - 1]
        for i, (x, y) in enumerate(spots):
            gold = i == 6
            out.append(("circle", x0 + x, y1 - y, r, "gold" if gold else "fill", None if gold else "line",
                        0 if gold else 2.4))
        out.append(("line", [(x0, y0), (x0, y1), (x0 + w, y1), (x0 + w, y0)], "ink", 4))
    out.append(("line", [(BOX[2] - w - 8, y0 - 2), (BOX[2] + 2, y0 - 2)], "ink", 9))     # the gas needs a lid
    return out


def school_filter(n: int) -> list:
    """A funnel with a paper: the sand stays in it, and gold drops of clear water fall in the glass below."""
    cx, top, mid = (BOX[0] + BOX[2]) / 2, BOX[1] + 20, BOX[1] + 215
    out = [("poly", [(cx - 118, top + 60), (cx + 118, top + 60), (cx + 14, mid - 8), (cx - 14, mid - 8)], "fill",
            None, 0)]
    rng = Rng(23)
    for _ in range(46):                                        # the sand, in the point of the paper
        y = mid - 18 - 74 * rng()
        h = 8 + (mid - 18 - y) * 0.72
        out.append(("circle", cx + h * (2 * rng() - 1), y, 4.5, "line", None, 0))
    out.append(("line", [(cx - 160, top), (cx - 16, mid), (cx - 16, mid + 70), (cx + 16, mid + 60), (cx + 16, mid),
                         (cx + 160, top)], "ink", 4))
    for i in range(3):
        out.append(("circle", cx, mid + 92 + 33 * i, 7, "gold", None, 0))
    gx, gy, floor = 120, mid + 130, BOX[3] - 15
    out.append(("poly", [(cx - gx, floor - 62), (cx + gx, floor - 62), (cx + gx, floor), (cx - gx, floor)], "fill",
                None, 0))
    out.append(("line", [(cx - gx, floor - 62), (cx + gx, floor - 62)], "line", 2.6))
    out.append(("line", [(cx - gx, gy), (cx - gx, floor), (cx + gx, floor), (cx + gx, gy)], "ink", 4))
    return out


def school_candle(n: int) -> list:
    """A candle: the flame in gold with its dark cone, the wick, and the melted wax."""
    cx, wick, floor = (BOX[0] + BOX[2]) / 2, BOX[1] + 262, BOX[3] - 10

    def flame(w, h, y0):
        side = [(w * math.sin(math.pi * t) ** 0.8 * (1 - t) ** 0.55 * 1.55, y0 - h * t)
                for t in (i / 40 for i in range(41))]
        return [(cx + x, y) for x, y in side] + [(cx - x, y) for x, y in reversed(side)]
    out = [("circle", cx, wick - 100, r, None, "faint", 1.8) for r in (150, 185, 222)]
    out.append(("poly", flame(74, 236, wick + 4), "gold", None, 0))
    out.append(("poly", flame(34, 92, wick + 2), "bg", None, 0))
    out.append(("line", [(cx, wick + 34), (cx + 2, wick + 6), (cx + 8, wick - 18)], "ink", 5))
    out.append(("poly", [(cx - 72, wick + 34), (cx + 72, wick + 34), (cx + 72, floor), (cx - 72, floor)], "fill",
                "line", 3.4))
    out.append(("line", _arc(cx - 72, cx + 72, wick + 34, 14, up=False), "line", 2.6))
    out.append(("line", [(BOX[0] + 60, floor + 2), (BOX[2] - 60, floor + 2)], "faint", 3))
    return out


def school_atom(n: int) -> list:
    """The shell model of a sodium atom: 2, 8 and 1 electrons, with the outer electron in gold."""
    cx, cy = _centre()
    out = [("circle", cx, cy, 24, "ink", None, 0)]
    for k, (r, count) in enumerate(((82, 2), (150, 8), (220, 1))):
        out.append(("circle", cx, cy, r, None, "line" if k < 2 else "faint", 2.2))
        for i in range(count):
            a = 2 * math.pi * i / count - 0.7
            out.append(("circle", cx + r * math.cos(a), cy + r * math.sin(a), 12, "gold" if k == 2 else "line", None,
                        0))
    return out


# The picture of each school volume, by its number; a volume with no picture of its own gets the flask.
SCHOOL = {1: school_lens, 2: school_states, 3: school_filter, 4: school_candle, 13: school_atom}


def motif_school(n: int) -> list:
    """The school shelf: a picture for each volume (SCHOOL), or the flask."""
    return SCHOOL.get(n, school_flask)(n)


def motif_foundations(n: int) -> list:
    """Measured points with error bars on log-log axes, and the gold line of a power law through them. The number
    sets the power."""
    x0, x1, y0, y1 = BOX[0] + 30, BOX[2] - 10, BOX[3] - 20, BOX[1] + 10
    power = (0.5, 1.0, 1.5, 2.0)[n % 4]
    rng = Rng(n * 5 + 2)
    out = [("line", [(x0, y1), (x0, y0), (x1, y0)], "line", 2.6)]
    for d in range(4):                                         # decades
        x = x0 + (x1 - x0) * d / 3
        y = y0 - (y0 - y1) * d / 3
        out.append(("line", [(x, y0), (x, y1)], "faint", 1.2))
        out.append(("line", [(x0, y), (x1, y)], "faint", 1.2))

    def at(u, v):                                              # u and v in decades, 0 to 3
        return x0 + (x1 - x0) * u / 3, y0 - (y0 - y1) * v / 3
    lo, hi = 0.2, 2.8 if power <= 1 else 2.8 / power
    out.append(("line", [at(lo - 0.15, power * (lo - 0.15) + 0.1), at(hi + 0.15, power * (hi + 0.15) + 0.1)],
                "gold", 3.4))
    for i in range(9):
        u = lo + (hi - lo) * i / 8
        v = power * u + 0.1 + (rng() - 0.5) * 0.18
        e = 0.06 + 0.1 * rng()
        x, y = at(u, v)
        out.append(("line", [at(u, v - e), at(u, v + e)], "line", 2))
        out.append(("circle", x, y, 8, "ink", None, 0))
    return out


def motif_physical(n: int) -> list:
    """The Maxwell distributions of the speeds of a gas at four temperatures; the gold one is filled, with its
    most probable speed."""
    x0, x1, yb, top = BOX[0] + 10, BOX[2] - 10, BOX[3] - 20, BOX[1] + 20
    vmax = 5.0
    temps = [0.8, 1.15, 1.6, 2.2]
    gold = n % 4

    def f(v, a):
        return 4 / math.sqrt(math.pi) * v * v / a ** 3 * math.exp(-(v / a) ** 2)

    def at(v, y):
        return x0 + (x1 - x0) * v / vmax, yb - (yb - top) * y / 1.1
    out = [("line", [(x0 - 10, yb), (x1 + 10, yb)], "line", 2.6), ("line", [(x0, yb + 10), (x0, top)], "line", 2.6)]
    for i, a in enumerate(temps):
        pts = [at(vmax * j / 120, f(vmax * j / 120, a)) for j in range(121)]
        if i == gold:
            out.append(("poly", [at(0, 0), *pts, at(vmax, 0)], "fill", None, 0))
            out.append(("line", [at(a, 0), at(a, f(a, a))], "gold", 2.4))
            out.append(("line", pts, "gold", 3.4))
        else:
            out.append(("line", pts, "line", 2.2))
    return out


def motif_quantum(n: int) -> list:
    """A Morse curve, the energy of two atoms against their distance, with the wave function on each level of the
    vibration. The levels come closer together towards the break of the bond, and the lowest is gold."""
    lam = 5.5 + n % 3                                          # there are lam - 1/2 levels, rounded up
    levels = int(lam)
    x0, x1, y0, y1 = -1.05, 4.6, 0.0, 1.12
    xs = [x0 + (x1 - x0) * i / 160 for i in range(161)]

    def at(x, e):                                              # e in units of the depth of the well
        return BOX[0] + 10 + (BOX[2] - BOX[0] - 20) * (x - x0) / (x1 - x0), \
            BOX[3] - 10 - (BOX[3] - BOX[1] - 20) * (e - y0) / (y1 - y0)

    def well(x):
        return (1 - math.exp(-x)) ** 2
    out = [("line", [at(x0 + 0.4, 1), at(x1, 1)], "faint", 1.6)]
    out.append(("line", [at(x, well(x)) for x in (x0 + (x1 - x0) * i / 400 for i in range(401)) if well(x) <= y1],
                "line", 2.8))
    for v in range(levels):
        s = lam - v - 0.5
        e = 1 - (s / lam) ** 2
        psi = []
        for x in xs:
            z = 2 * lam * math.exp(-x)
            a, b = 1.0, 1 + 2 * s - z                          # the Laguerre polynomials of order 2s
            for k in range(1, v):
                a, b = b, ((2 * k + 1 + 2 * s - z) * b - (k + 2 * s) * a) / (k + 1)
            psi.append(z ** s * math.exp(-z / 2) * (a if v == 0 else b))
        top = max(abs(p) for p in psi)
        gap = min(0.075, 0.42 * (1 - ((s - 1) / lam) ** 2 - e) if s > 1 else 0.02)
        out.append(("line", [at(x, e + gap * p / top) for x, p in zip(xs, psi, strict=True)],
                    "gold" if v == 0 else "line", 3.2 if v == 0 else 1.8))
    return out


def motif_analytical(n: int) -> list:
    """A chromatogram: the peaks that a detector sees one after the other, wider as they come later, with the
    substance that the analyst looks for in gold. The number sets the places of the peaks."""
    rng = Rng(n * 13 + 7)
    x0, x1, yb, top = BOX[0] + 10, BOX[2] - 10, BOX[3] - 20, BOX[1] + 20
    peaks = []
    for i in range(7):
        t = 0.09 + 0.125 * i + 0.05 * rng()
        peaks.append((t, 0.007 + 0.016 * t, 0.2 + 0.75 * rng()))   # time, width, height
    gold = n % 5 + 1
    peaks[gold] = (peaks[gold][0], peaks[gold][1], 0.92)

    def f(t, which=None):
        return sum(h * math.exp(-((t - c) / w) ** 2 / 2) for i, (c, w, h) in enumerate(peaks)
                   if which is None or i == which)

    def at(t, y):
        return x0 + (x1 - x0) * t, yb - (yb - top) * min(y, 1.0)
    c, w, _ = peaks[gold]
    out = [("line", [(x0, top), (x0, yb), (x1, yb)], "line", 2.6)]
    out += [("line", [at(i / 10, 0), (at(i / 10, 0)[0], yb + 12)], "line", 2) for i in range(11)]
    out.append(("line", [at(i / 700, 0.02 + f(i / 700)) for i in range(701)], "line", 2.4))
    near = [c - 4 * w + 8 * w * i / 60 for i in range(61)]
    out.append(("poly", [at(near[0], 0), *(at(t, 0.02 + f(t, gold)) for t in near), at(near[-1], 0)], "gold", None, 0))
    return out


# The shapes of a coordination compound: the directions of the ligands, and the edges between them.
_S3 = math.sqrt(3) / 2
COORDINATION = (
    ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)),                      # octahedral
    ((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)),                                        # tetrahedral
    ((0, 0, 1), (0, 0, -1), (1, 0, 0), (-0.5, _S3, 0), (-0.5, -_S3, 0)),                       # trigonal bipyramidal
    ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)),                                            # square planar
    ((0, 0, 1), (0.95, 0, -0.2), (-0.95, 0, -0.2), (0, 0.95, -0.2), (0, -0.95, -0.2)),         # square pyramidal
)


def motif_inorganic(n: int) -> list:
    """A metal atom in gold with its ligands at the corners of a polyhedron: octahedral, tetrahedral, trigonal
    bipyramidal, square planar or square pyramidal by the number, which also turns it."""
    cx, cy = _centre()
    a, b, size = 0.35 + 0.23 * (n % 7), 0.42, 205
    pts = []
    for x, y, z in COORDINATION[n % len(COORDINATION)]:
        r = math.sqrt(x * x + y * y + z * z)
        x, y, z = x / r, y / r, z / r
        x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        depth, up = y * math.cos(b) - z * math.sin(b), y * math.sin(b) + z * math.cos(b)
        pts.append((depth, cx + size * x * (1 - 0.12 * depth), cy - size * up * (1 - 0.12 * depth)))
    out = []
    for i, p in enumerate(pts):
        for q in pts[i + 1:]:
            mid = math.dist((cx, cy), ((p[1] + q[1]) / 2, (p[2] + q[2]) / 2))
            if mid > 14:                                       # an edge, not a line through the metal
                out.append(("line", [p[1:], q[1:]], "faint", 2.2))
    shapes = [(p[0], p) for p in pts] + [(0.0, None)]
    for _, p in sorted(shapes, key=lambda s: -s[0]):           # the far ligands first
        if p is None:
            out.append(("circle", cx, cy, 44, "gold", None, 0))
            continue
        depth, x, y = p
        d = math.dist((cx, cy), (x, y)) or 1
        near = depth < 0
        out.append(("line", [(cx + (x - cx) * (30 if near else 44) / d, cy + (y - cy) * (30 if near else 44) / d),
                             (x, y)], "ink" if near else "line", 11 * (1 - 0.35 * depth)))
        out.append(("circle", x, y, 32 * (1 - 0.2 * depth), "fill", "line", 3))
    return out


# The rings of some fused aromatic compounds, as cells (q, r) of a honeycomb.
RINGS = (
    ((0, 0), (1, 0)),                                          # naphthalene
    ((0, 0), (1, 0), (2, 0)),                                  # anthracene
    ((0, 0), (1, 0), (1, 1)),                                  # phenanthrene
    ((0, 0), (1, 0), (0, 1), (1, 1)),                          # pyrene
    ((0, 0), (1, 0), (1, 1), (2, 1)),                          # chrysene
    ((0, 0), (1, 0), (-1, 1), (0, -1)),                        # triphenylene
    ((0, 0), (1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)),   # coronene
)


def double_bonds(bonds) -> list | None:
    """Bonds (pairs of atoms) so that each atom has exactly one of them: the double bonds of a Kekulé structure, or
    None when there is no such choice."""
    left = sorted({a for b in bonds for a in b})
    if not left:
        return []
    a = min(left, key=lambda a: (sum(a in b for b in bonds), a))
    for b in sorted(b for b in bonds if a in b):
        rest = [c for c in bonds if not set(b) & set(c)]
        if len({x for c in rest for x in c}) == len(left) - 2:
            more = double_bonds(rest)
            if more is not None:
                return [b, *more]
    return None


def motif_organic(n: int) -> list:
    """The skeleton of a compound of fused benzene rings, with its single and double bonds and one ring in gold. The
    number chooses the compound, turns it, and chooses the gold ring."""
    cells = RINGS[n % len(RINGS)]
    s = {2: 104, 3: 82, 4: 74, 7: 66}[len(cells)]
    mids = [(s * math.sqrt(3) * (q + r / 2), s * 1.5 * r) for q, r in cells]
    mx, my = sum(x for x, _ in mids) / len(mids), sum(y for _, y in mids) / len(mids)
    turn = math.radians((0, 30, -30, 15)[n % 4])
    cx, cy = _centre()

    def at(p):
        x, y = p[0] - mx, p[1] - my
        return cx + x * math.cos(turn) - y * math.sin(turn), cy + x * math.sin(turn) + y * math.cos(turn)

    def corners(m, r=s):
        return [(round(m[0] + r * math.sin(math.pi * k / 3), 3), round(m[1] + r * math.cos(math.pi * k / 3), 3))
                for k in range(6)]
    names: list[tuple[float, float]] = []                      # the atoms; two rings give the same atom twice

    def atom(p):
        for i, q in enumerate(names):
            if math.dist(p, q) < 1:
                return i
        names.append(p)
        return len(names) - 1
    rings = [[atom(p) for p in corners(m)] for m in mids]
    bonds = sorted({tuple(sorted((r[k], r[(k + 1) % 6]))) for r in rings for k in range(6)})
    gold = n // len(RINGS) % len(cells)
    out = [("poly", [at(names[i]) for i in rings[gold]], "fill", None, 0)]
    for i, p in enumerate(names):
        own = [m for m, r in zip(mids, rings, strict=True) if i in r]
        if len(own) == 1:                                      # an atom of one ring has a hydrogen atom
            out.append(("line", [at(p), at((p[0] + 0.42 * (p[0] - own[0][0]), p[1] + 0.42 * (p[1] - own[0][1])))],
                        "faint", 3))
    in_gold = {tuple(sorted((rings[gold][k], rings[gold][(k + 1) % 6]))) for k in range(6)}
    for b in sorted(bonds, key=lambda b: b in in_gold):
        out.append(("line", [at(names[b[0]]), at(names[b[1]])], "gold" if b in in_gold else "ink", 5))
    for b in double_bonds(bonds) or []:
        homes = [k for k, r in enumerate(rings) if b[0] in r and b[1] in r]
        home = gold if gold in homes else homes[0]             # the second line goes inside a ring
        m = mids[home]
        p, q = (tuple(m[j] + 0.78 * (names[a][j] - m[j]) for j in (0, 1)) for a in b)
        out.append(("line", [at(p), at(q)], "gold" if home == gold else "line", 4))
    return out


def motif_life(n: int) -> list:
    """A double helix: two strands and the rungs between them, with one rung in gold. The number sets the turn."""
    x0, x1 = BOX[0] + 10, BOX[2] - 10
    cy = (BOX[1] + BOX[3]) / 2
    amp, k = 170.0, 2 * math.pi * (2.0 + 0.25 * (n % 3)) / (x1 - x0)
    phase = 0.5 * (n % 4)

    def y(x, off):
        return cy + amp * math.sin(k * (x - x0) + phase + off)
    out = []
    rungs = 22
    for i in range(rungs + 1):
        x = x0 + (x1 - x0) * i / rungs
        gold = i == rungs // 2
        out.append(("line", [(x, y(x, 0)), (x, y(x, 2.4))], "gold" if gold else "faint", 3.4 if gold else 2))
    for off in (0, 2.4):
        out.append(("line", [(x, y(x, off)) for x in (x0 + (x1 - x0) * i / 200 for i in range(201))], "line", 4))
    return out


def motif_materials(n: int) -> list:
    """A crystal: atoms and their bonds in a square, a triangular or a honeycomb lattice, with one cell in gold."""
    kind = n % 3
    cx, cy = _centre()
    d = 74.0
    if kind == 0:
        a1, a2, basis = (d, 0.0), (0.0, d), [(0.0, 0.0)]
    elif kind == 1:
        a1, a2, basis = (d, 0.0), (d / 2, d * math.sqrt(3) / 2), [(0.0, 0.0)]
    else:
        s = d / math.sqrt(3)
        a1, a2, basis = (d, 0.0), (d / 2, d * math.sqrt(3) / 2), [(0.0, 0.0), (d / 2, s / 2)]
    pts = []
    for i in range(-9, 10):
        for j in range(-9, 10):
            for bx, by in basis:
                x = cx + i * a1[0] + j * a2[0] + bx
                y = cy + i * a1[1] + j * a2[1] + by
                if BOX[0] - 20 <= x <= BOX[2] + 20 and BOX[1] - 20 <= y <= BOX[3] + 20:
                    pts.append((x, y))
    near = min(math.dist(p, q) for p in pts[:40] for q in pts if p != q)
    out = []
    for i, p in enumerate(pts):
        for q in pts[i + 1:]:
            if math.dist(p, q) < near * 1.05:
                s = _clip(p, q, BOX)
                if s:
                    out.append(("line", list(s), "faint", 2))
    cell = [(cx, cy), (cx + a1[0], cy + a1[1]), (cx + a1[0] + a2[0], cy + a1[1] + a2[1]), (cx + a2[0], cy + a2[1])]
    out.append(("poly", cell, "fill", "gold", 3.4))
    for x, y in pts:
        if BOX[0] <= x <= BOX[2] and BOX[1] <= y <= BOX[3]:
            out.append(("circle", x, y, 11, "line", None, 0))
    out.append(("circle", cx, cy, 13, "gold", None, 0))
    return out


def motif_environment(n: int) -> list:
    """The air from the ground to 85 km: the temperature of the standard atmosphere as a gold line, and dots that
    get fewer with the height as the pressure falls. The number moves the dots."""
    rng = Rng(n * 19 + 4)
    base = ((0, 288.15), (11, 216.65), (20, 216.65), (32, 228.65), (47, 270.65), (51, 270.65), (71, 214.65),
            (84.9, 186.95))
    x0, x1, yb, top = BOX[0] + 10, BOX[2] - 10, BOX[3] - 20, BOX[1] + 10

    def at(temp, z):
        return x0 + 40 + (x1 - x0 - 80) * (temp - 180) / 115, yb - (yb - top) * z / 86
    out = []
    for z in (11, 47, 84.9):                                   # the tops of the layers
        out.append(("line", [(x0, at(200, z)[1]), (x1, at(200, z)[1])], "faint", 2))
    for _ in range(150):
        z = -26 * math.log(1 - 0.962 * rng())                  # thinner with the height, on a stretched scale
        out.append(("circle", x0 + 8 + (x1 - x0 - 16) * rng(), at(200, z)[1] - 6, 3.6, "line", None, 0))
    out.append(("line", [at(t, z) for z, t in base], "gold", 5))
    hills = [(x0 + (x1 - x0) * i / 60, yb + 26 - 14 * math.sin(i / 7 + n) - 8 * math.sin(i / 3.1)) for i in range(61)]
    out.append(("poly", [*hills, (x1, yb + 56), (x0, yb + 56)], "line", None, 0))
    return out


def motif_technology(n: int) -> list:
    """The energy along a reaction with no catalyst, over one high hill, and with a catalyst, over two low hills, in
    gold. The number sets the heights."""
    x0, x1, yb, top = BOX[0] + 10, BOX[2] - 10, BOX[3] - 20, BOX[1] + 10
    start, end = 0.36, 0.10 + 0.05 * (n % 4)
    low = 0.24 + 0.04 * (n % 3)

    def path(knots):
        """A smooth line through the knots, flat at each of them."""
        pts = []
        for (xa, ya), (xb, yb_) in zip(knots, knots[1:], strict=False):
            for i in range(31):
                t = i / 30
                pts.append((x0 + (x1 - x0) * (xa + (xb - xa) * t),
                            yb - (yb - top) * (ya + (yb_ - ya) * t * t * (3 - 2 * t))))
        return pts
    out = [("line", [(x0, top), (x0, yb), (x1, yb)], "line", 2.6)]
    ya, ye = yb - (yb - top) * start, yb - (yb - top) * end
    out += [("line", [(x0, ya), (x1, ya)], "faint", 1.6), ("line", [(x0, ye), (x1, ye)], "faint", 1.6)]
    out.append(("line", path([(0.02, start), (0.14, start), (0.5, 0.95), (0.86, end), (0.98, end)]), "line", 3))
    out.append(("line", path([(0.02, start), (0.14, start), (0.34, 0.56 + 0.03 * (n % 3)), (0.5, low),
                              (0.67, 0.47 + 0.03 * (n % 2)), (0.86, end), (0.98, end)]), "gold", 5))
    for x, y in ((0.08, start), (0.92, end)):
        out.append(("circle", x0 + (x1 - x0) * x, yb - (yb - top) * y - 24, 15, "ink", None, 0))
    return out


def motif_frontiers(n: int) -> list:
    """The spiral waves of an oscillating reaction in a dish, with the tip of the spiral in gold. The number sets the
    arms and their turn."""
    cx, cy = _centre()
    arms, side = 1 + n % 3, 1 if n % 2 else -1
    pitch = 58 + 7 * (n % 4)
    out = [("circle", cx, cy, 236, "fill", "line", 3.4)]
    for k in range(arms):
        for shift, role, width in ((0.0, "line", 4), (0.5, "faint", 2)):
            pts = []
            for i in range(700):
                t = 0.06 * i
                r = 8 + pitch * arms / 2 * t / math.pi / 2 + shift * pitch / 4
                if r > 228:
                    break
                a = side * (t + 2 * math.pi * k / arms) + 0.5 * n
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
            out.append(("line", pts, role, width))
    out.append(("circle", cx, cy, 13, "gold", None, 0))
    return out


MOTIFS = {"S": motif_school, "F": motif_foundations, "P": motif_physical, "Q": motif_quantum, "A": motif_analytical,
          "I": motif_inorganic, "O": motif_organic, "B": motif_life, "M": motif_materials, "E": motif_environment,
          "T": motif_technology, "X": motif_frontiers}


def motif(code: str) -> list:
    return MOTIFS.get(shelf_of(code), motif_frontiers)(number_of(code))


# ------------------------------------------------------------------ SVG

def _f(x: float) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".")


def _svg_shape(s, pal) -> str:
    kind = s[0]

    def col(role):
        return f"#{pal[role]}" if role else "none"
    if kind == "line":
        _, pts, c, w = s
        d = " ".join(f"{_f(x)},{_f(y)}" for x, y in pts)
        return f'<polyline points="{d}" fill="none" stroke="{col(c)}" stroke-width="{_f(w)}"/>'
    if kind == "circle":
        _, x, y, r, fill, stroke, w = s
        st = f' stroke="{col(stroke)}" stroke-width="{_f(w)}"' if stroke else ""
        return f'<circle cx="{_f(x)}" cy="{_f(y)}" r="{_f(r)}" fill="{col(fill)}"{st}/>'
    _, pts, fill, stroke, w = s
    d = " ".join(f"{_f(x)},{_f(y)}" for x, y in pts)
    st = f' stroke="{col(stroke)}" stroke-width="{_f(w)}"' if stroke else ""
    return f'<polygon points="{d}" fill="{col(fill)}"{st}/>'


def art_svg(code: str, title: str = "", source: str = "") -> str:
    """The picture of the cover without type: the cloth and the motif, 700 by 1000. The site sets the type over it in
    HTML. `source` names the file of the volume, for the comment that says where the picture comes from."""
    pal = palette(code)
    body = "\n".join(_svg_shape(s, pal) for s in motif(code))
    where = f" from {source}" if source else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n'
            f"<!-- The cover of {html.escape(code)} {html.escape(title)}, drawn by {SOURCE}{html.escape(where)}. -->\n"
            f'<rect width="{W}" height="{H}" fill="#{pal["bg"]}"/>\n'
            f'<g stroke-linecap="round" stroke-linejoin="round">\n{body}\n</g>\n</svg>\n')


def cloth_class(code: str) -> str:
    """The class of the cloth of one volume on the site (cloth-S1): shelf_css gives it the colour of the cover."""
    return f"cloth-{code}"


def shelf_css(codes=()) -> str:
    """The colours for the site: .shelf-A { --cloth; --cloth-line } for each shelf, then .cloth-A1 { --cloth } for
    each volume of `codes`, the tint of its cover. A class and not a style attribute: the check of the site allows
    no style attribute outside KaTeX."""
    rows = [f".shelf-{k} {{ --cloth: #{v}; --cloth-line: #{mix(v, CREAM, 0.62)}; }}" for k, v in CLOTH.items()]
    rows += [f".{cloth_class(c)} {{ --cloth: #{cloth(c)}; }}" for c in dict.fromkeys(codes)
             if re.fullmatch(r"[A-Z][A-Z0-9]*", c)]
    return ("/* The cloth of each shelf, from chb/cover.py of tamnd/chemistry3-agent. Do not edit: chb site pages "
            "writes it. */\n:root { --cloth-ink: #" + CREAM + "; --cloth-gold: #" + GOLD + "; }\n"
            + "\n".join(rows) + "\n")


def cover_html(code: str, title: str, level: str, art: str, series: str = "Chemistry 3.0", author: str = "",
               lang: str = "") -> str:
    """The cover on the web: the picture, and the type in HTML over it. It is decoration next to the title of the
    volume, so the reader of a screen skips it."""
    la = f' lang="{lang}"' if lang else ""
    by = f'<span class="cover-author">{html.escape(author)}</span>' if author else ""
    return (f'<span class="cover shelf-{shelf_of(code)} {cloth_class(code)}" aria-hidden="true"{la}>'
            f'<img src="{art}" alt="" width="{W}" height="{H}" decoding="async">'
            f'<span class="cover-top"><span>{html.escape(series)}</span><span>{html.escape(level)}</span></span>'
            f'<span class="cover-code">{html.escape(code)}</span>'
            f'<span class="cover-title">{html.escape(title)}</span>{by}</span>')


# ------------------------------------------------------------------ PNG

def _draw_shapes(d, shapes, pal, k: float):
    def col(role):
        return "#" + pal[role] if role else None
    for s in shapes:
        kind = s[0]
        if kind == "line":
            _, pts, c, w = s
            d.line([(x * k, y * k) for x, y in pts], fill=col(c), width=max(1, round(w * k)), joint="curve")
            for x, y in (pts[0], pts[-1]):     # round caps
                r = w * k / 2
                d.ellipse([x * k - r, y * k - r, x * k + r, y * k + r], fill=col(c))
        elif kind == "circle":
            _, x, y, r, fill, stroke, w = s
            d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=col(fill), outline=col(stroke),
                      width=max(1, round(w * k)) if stroke else 0)
        else:
            _, pts, fill, stroke, w = s
            d.polygon([(x * k, y * k) for x, y in pts], fill=col(fill))
            if stroke:
                d.line([(x * k, y * k) for x, y in pts + pts[:1]], fill=col(stroke), width=max(1, round(w * k)),
                       joint="curve")


# The sizes of the title on the cover: the size of the type, the most characters of a line, and the most lines, so
# that the last line keeps a clear gap above the author (the baselines from y 780 to y 880; the author is at 932).
TITLE_SIZES = ((54, 17, 2), (44, 21, 3), (36, 26, 3))


def balance(words: list[str], n: int) -> list[str]:
    """The words in n lines, in order, so that the longest line is as short as possible, and of those the lines are
    the most even. A greedy wrap fills the first lines and can leave one word alone on the last line ("Điện học và
    từ" and "học"); this gives "Điện học" and "và từ học"."""
    if n >= len(words):
        return list(words)
    best: tuple | None = None

    def go(i: int, left: int, acc: list[str]):
        nonlocal best
        if left == 1:
            lines = acc + [" ".join(words[i:])]
            key = (max(map(len, lines)), sum(len(x) ** 2 for x in lines))
            if best is None or key < best[0]:
                best = (key, lines)
            return
        for j in range(i + 1, len(words) - left + 2):
            go(j, left - 1, acc + [" ".join(words[i:j])])

    go(0, n, [])
    return best[1] if best else [" ".join(words)]


def title_lines(title: str) -> tuple[int, list[str]]:
    """The size of the title on the cover and its lines: the largest size of TITLE_SIZES at which the title fits,
    in the fewest lines, balanced. A word is never cut. A title that fits at no size gets the smallest size and all
    its lines, as a greedy wrap gives them."""
    words = title.split(" ")        # a no-break space (U+00A0) keeps two words on one line, as "lượng tử"
    words = [w for w in words if w]
    if not words:
        return TITLE_SIZES[0][0], [""]
    for size, width, most in TITLE_SIZES:
        lines = textwrap.wrap(title, width, break_long_words=False)
        if len(lines) <= most and max(map(len, words)) <= width:
            return size, balance(words, len(lines))
    return size, lines          # too long for a cover: the greedy lines at the smallest size


def level_name(s, vol) -> str:
    """The level of a volume in the language of the book (strings.yaml level.<level>), else as volume.yaml has it."""
    try:
        return s(f"level.{vol.level}") if vol.level else ""
    except KeyError:
        return vol.level


def cover_png(vol, series: str, author: str, volume_line: str, version_line: str, path: str, w: int = 1400,
              h: int = 2000, level: str = "") -> str:
    """Draw the whole cover at 7 by 10 (the page of the PDF) into path: the picture of art_svg and the type."""
    from PIL import Image, ImageDraw, ImageFont

    from .fonts import _find, ensure_fonts
    ensure_fonts()
    pal = palette(vol.code)
    ss = 2                                     # draw at twice the size, then scale down, for smooth lines
    k = w / W * ss
    img = Image.new("RGB", (w * ss, h * ss), "#" + pal["bg"])
    d = ImageDraw.Draw(img)
    _draw_shapes(d, motif(vol.code), pal, k)

    def font(name: str, size: float):
        p = _find(name)
        return ImageFont.truetype(p, round(size * k)) if p else ImageFont.load_default(round(size * k))

    ink, line, gold = "#" + pal["ink"], "#" + pal["line"], "#" + pal["gold"]
    small = font("LibertinusSerif-Regular.otf", 22)
    top = " ".join(series.upper())
    d.text((70 * k, 78 * k), top, font=small, fill=line, anchor="ls")
    lv = (level or getattr(vol, "level", "")).upper()
    if lv:
        if d.textlength(top + "    " + " ".join(lv), font=small) < 560 * k:   # letter spaced when it fits
            lv = " ".join(lv)
        d.text((630 * k, 78 * k), lv, font=small, fill=line, anchor="rs")
    d.text((70 * k, 708 * k), vol.code, font=font("LibertinusSerif-Regular.otf", 88), fill=gold, anchor="ls")
    size, lines = title_lines(vol.title)
    y = 780
    for ln in lines:
        d.text((70 * k, y * k), ln, font=font("LibertinusSerif-Regular.otf", size), fill=ink, anchor="ls")
        y += size * 1.12
    d.text((70 * k, 932 * k), author, font=font("LibertinusSerif-Regular.otf", 26), fill=ink, anchor="ls")
    d.text((630 * k, 932 * k), version_line, font=font("LibertinusSerif-Italic.otf", 20), fill=line, anchor="rs")
    img = img.resize((w, h), Image.LANCZOS)
    img.save(path, dpi=(200, 200))
    return path
