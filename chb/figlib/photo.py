"""Photographs on the page: the picture, its author and licence, a scale bar and labels.

    from chb.figlib import WIDE, figure, photo

    @figure("p1-01-gold-rows", size=(WIDE, 2.6), kind="photograph", alt="...")
    def gold_rows(c):
        p = photo.show(c, photo.read("photos/gold-100"), width=5)
        p.label((310, 110), "one bright spot", to=(1.2, 0.5))

Each photograph is a file of photos/ with a record of the same name beside it: photos/gold-100.jpg and
photos/gold-100.yaml. The record says what the photograph shows, where it is from, who made it and under which licence,
and it gives the scale. `read` stops at a fault of the record, and `chb check` finds the same faults (F009). A place in
a photograph is in pixels of the file, from the upper left corner, as each program for pictures shows it.
"""

from __future__ import annotations

import datetime
import glob
import math
import os
import re
import sys
from dataclasses import dataclass

import yaml

from .tikz import MAIN, Canvas

FOLDER = "photos"
ENDINGS = (".jpg", ".png")
FIELDS = ("what", "source", "author", "licence", "changed", "date_read", "scale")
MORE = ("date", "licence_of_change")
LICENCES = re.compile(r"public domain|CC0 1\.0|CC (?:BY|BY-SA|BY-NC-SA) [1-4]\.\d(?: [A-Z]{2})?")
UNITS = {"nm": r"\mathrm{nm}", "um": r"\mathrm{\mu m}", "mm": r"\mathrm{mm}", "cm": r"\mathrm{cm}", "m": r"\mathrm{m}",
         "pm": r"\mathrm{pm}", "km": r"\mathrm{km}"}
SHARP = 180          # the fewest pixels for one inch of the page
WIDEST = 2400        # pixels
HEAVIEST = 1_500_000  # bytes
GPS = 0x8825         # the tag of EXIF for the place where a photograph was made
CM = 2.54


@dataclass(frozen=True)
class Photo:
    path: str                    # the file of the picture
    width: int                   # in pixels
    height: int
    record: dict
    per_unit: float = 0.0        # the pixels for one unit of the scale, or 0
    unit: str = ""

    @property
    def credit(self) -> str:
        """The line of the author and the licence. A picture under CC BY-SA with our labels has the same licence, and
        the line says so."""
        licence = self.record["licence"]
        own = f", with labels {self.record.get('licence_of_change') or licence}" if "BY-SA" in licence else ""
        return f"Photograph: {self.record['author']}, {licence}{own}"


# ---------------------------------------------------------------------------------------------- the records
def _length(text) -> tuple[float, str]:
    m = re.fullmatch(r"(\d+(?:\.\d+)?) (\w+)", str(text))
    if not m or m[2] not in UNITS or float(m[1]) <= 0:
        raise ValueError(f"the length {text!r} is no number with one of the units {', '.join(UNITS)}")
    return float(m[1]), m[2]


def _scale(scale) -> tuple[float, str]:
    """The pixels for one unit, from {from: [x, y], to: [x, y], length: 5 nm}; (0, "") for "none: <the reason>"."""
    if isinstance(scale, str):
        if not re.match(r"none: \S", scale):
            raise ValueError('scale is {from: [x, y], to: [x, y], length: 5 nm}, or "none: <the reason>"')
        return 0.0, ""
    try:
        (x0, y0), (x1, y1) = scale["from"], scale["to"]
        d = math.hypot(x1 - x0, y1 - y0)
    except (KeyError, TypeError, ValueError):
        raise ValueError('scale is {from: [x, y], to: [x, y], length: 5 nm}, or "none: <the reason>"') from None
    n, unit = _length(scale.get("length"))
    if not d:
        raise ValueError("the two points of the scale are one point")
    return d / n, unit


def _is_date(value) -> bool:
    if isinstance(value, datetime.date):
        return True
    try:
        datetime.date.fromisoformat(str(value))
        return True
    except ValueError:
        return False


def faults(path: str) -> list[str]:
    """What is wrong with one photograph: `path` is its record, photos/<name>.yaml, with the picture beside it."""
    try:
        with open(path, encoding="utf-8") as f:
            rec = yaml.safe_load(f)
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as e:
        return [f"the record cannot be read: {str(e).splitlines()[0]}"]
    if not isinstance(rec, dict):
        return ["the record is no list of fields"]
    out = [f"the field {k} is missing" for k in FIELDS if rec.get(k) in (None, "")]
    out += [f"the field {k} is not known" for k in rec if k not in FIELDS + MORE]
    if out:
        return out
    source = str(rec["source"])
    if source != "own" and not re.match(r"https?://\S+$", source):
        out.append('source is the address of the page of the file, or "own"')
    if source == "own" and not rec.get("date"):
        out.append("a photograph of our own gives the date when it was made (date:)")
    out += [f"{k} is no date such as 2026-12-22" for k in ("date_read",) if not _is_date(rec[k])]
    licence = str(rec["licence"])
    if not LICENCES.fullmatch(licence):
        out.append(f"the licence {licence!r} is not one that the book can take: public domain, CC0 1.0, CC BY 4.0, "
                   "CC BY-SA 4.0 or CC BY-NC-SA 4.0, with its own version")
    own = rec.get("licence_of_change")
    if "BY-SA" in licence and str(rec["changed"]) != "no" and not re.match(r"CC BY-SA ", str(own or "")):
        out.append("a changed picture under CC BY-SA has its own licence, CC BY-SA too (licence_of_change:)")
    try:
        _scale(rec["scale"])
    except ValueError as e:
        out.append(str(e))
    pictures = [path[:-5] + e for e in ENDINGS if os.path.isfile(path[:-5] + e)]
    if len(pictures) != 1:
        return out + [f"the record needs one picture beside it, {' or '.join(ENDINGS)}, and has {len(pictures)}"]
    return out + _picture_faults(pictures[0], rec["scale"])


def _picture_faults(path: str, scale) -> list[str]:
    from PIL import Image, UnidentifiedImageError

    out = []
    if os.path.getsize(path) > HEAVIEST:
        out.append(f"the picture has {os.path.getsize(path) / 1e6:.1f} MB, more than {HEAVIEST / 1e6} MB")
    try:
        with Image.open(path) as im:
            (w, h), form, exif = im.size, im.format, im.getexif()
    except (OSError, UnidentifiedImageError):
        return out + ["the picture cannot be read"]
    if form != {".jpg": "JPEG", ".png": "PNG"}[path[-4:]]:
        out.append(f"the picture is a file of the form {form}, and its name ends in {path[-4:]}")
    if w > WIDEST:
        out.append(f"the picture is {w} pixels wide, more than {WIDEST}")
    if GPS in exif:
        out.append("the picture tells the place where it was made (EXIF): take that out")
    if exif.get(0x0112, 1) != 1:
        out.append("the picture is turned by a mark in its EXIF, which TeX does not read: save it turned")
    if isinstance(scale, dict):
        for k in ("from", "to"):
            p = scale.get(k)
            if isinstance(p, list) and len(p) == 2 and not (0 <= p[0] <= w and 0 <= p[1] <= h):
                out.append(f"the point {k} of the scale is not in the picture, {w} by {h} pixels")
    return out


def all_faults(root: str) -> list[tuple[str, str]]:
    """The faults of photos/ of a handbook, as (the path from the root, the text)."""
    folder = os.path.join(root, FOLDER)
    out = []
    for path in sorted(glob.glob(os.path.join(folder, "*"))):
        rel = f"{FOLDER}/{os.path.basename(path)}"
        stem, end = os.path.splitext(path)
        if end == ".yaml":
            out += [(rel, msg) for msg in faults(path)]
        elif end not in ENDINGS and end != ".md":
            out.append((rel, f"photos/ holds pictures ({' and '.join(ENDINGS)}) and their records (.yaml)"))
        elif end != ".md" and not os.path.isfile(stem + ".yaml"):
            out.append((rel, "the picture has no record beside it with its source, author and licence"))
    return out


def read(path: str) -> Photo:
    """The photograph photos/<name> (no ending), from the folder of the program that asks or from a folder above it. The
    name stands as a word in the program, so that `chb figs` sees when the picture or its record changes."""
    d = os.path.dirname(os.path.abspath(sys._getframe(1).f_code.co_filename))
    while not os.path.isfile(os.path.join(d, path + ".yaml")):
        if os.path.dirname(d) == d:
            raise FileNotFoundError(f"no record {path}.yaml in the folder of the program or above it")
        d = os.path.dirname(d)
    full = os.path.join(d, path + ".yaml")
    bad = faults(full)
    if bad:
        raise ValueError(f"{path}.yaml: " + "; ".join(bad))
    from PIL import Image

    with open(full, encoding="utf-8") as f:
        rec = yaml.safe_load(f)
    picture = next(full[:-5] + e for e in ENDINGS if os.path.isfile(full[:-5] + e))
    with Image.open(picture) as im:
        w, h = im.size
    return Photo(picture, w, h, rec, *_scale(rec["scale"]))


# ------------------------------------------------------------------------------------------------- the page
@dataclass
class Placed:
    """A photograph on a canvas. Its places are pixels of the file, from the upper left corner."""

    c: Canvas
    photo: Photo
    x: float           # the upper left corner on the canvas, in cm
    y: float
    k: float           # cm for one pixel

    def p(self, at) -> tuple[float, float]:
        """The place on the canvas of a pixel of the file."""
        if not (0 <= at[0] <= self.photo.width and 0 <= at[1] <= self.photo.height):
            raise ValueError(f"the pixel {tuple(at)} is not in the picture, {self.photo.width} by {self.photo.height}")
        return self.x + at[0] * self.k, self.y - at[1] * self.k

    def label(self, at, text: str, to=None, math: bool = False):
        """Words at a pixel, on a white ground. With `to` = (dx, dy) in cm, the words stand so far from the place, and
        a line goes to it."""
        x, y = self.p(at)
        if to is None:
            self.c.label((x, y), text, pos="center", math=math, halo=True)
            return
        q = (x + to[0], y + to[1])
        self.c.segment((x, y), q, color="white", width=2.2)
        self.c.segment((x, y), q, width=0.7)
        self.c.point((x, y), r=1.6)
        side = ("right" if to[0] > 0 else "left") if abs(to[0]) > abs(to[1]) else ("above" if to[1] > 0 else "below")
        self.c.label(q, text, pos=side, math=math, halo=True)


def _tex(words: str) -> str:
    return re.sub(r"([&%#_$])", r"\\\1", words)


def bar_length(photo: Photo, most: float) -> float:
    """The largest length 1, 2 or 5 times a power of ten that is not longer than `most` pixels."""
    n = most / photo.per_unit
    ten = 10.0 ** math.floor(math.log10(n))
    return max(k * ten for k in (1, 2, 5) if k * ten <= n * (1 + 1e-9))


def show(c: Canvas, photo: Photo, width: float, at=(0.0, 0.0), bar=True, credit: bool = True) -> Placed:
    """Draw a photograph `width` cm wide with its upper left corner at `at`. The picture is not changed. Under it stands
    a scale bar, when the record has a scale: its length is a round one, or the one of `bar`, as "2 nm"; bar=False
    leaves it out, for a picture with a bar of its own. The line with the author and the licence is the last one;
    credit=False leaves it out when the caption of the figure has it."""
    c.fixed = 1.0
    sharp = photo.width / (width / CM)
    if sharp < SHARP:
        raise ValueError(f"{os.path.basename(photo.path)} has {photo.width} pixels: at {width:g} cm that is "
                         f"{sharp:.0f} for one inch, less than {SHARP}. Draw it at most "
                         f"{photo.width / SHARP * CM:.1f} cm wide")
    k = width / photo.width
    x, y = at
    low = y - photo.height * k
    c._add(MAIN, "image", p=(x, low), q=(x + width, y), file=photo.path)
    if bar and photo.per_unit:
        if bar is True:
            n = bar_length(photo, 0.4 * photo.width)
        else:
            n, unit = _length(bar)
            if unit != photo.unit:
                raise ValueError(f"the bar is in {unit}, and the scale of the record is in {photo.unit}")
        long = n * photo.per_unit * k
        if long > width:
            raise ValueError(f"the bar {n:g} {photo.unit} is longer than the picture")
        low -= 0.22
        c.segment((x, low), (x + long, low), width=2.2)
        c.label((x + long, low), rf"{n:g}\ {UNITS[photo.unit]}", pos="right")
    elif bar not in (True, False):
        raise ValueError(f"the bar {bar} needs a scale in the record")
    if credit:
        low -= 0.42 if bar and photo.per_unit else 0.28
        c.label((x, low), _tex(photo.credit), pos="right", math=False, gap=0)
    return Placed(c, photo, x, y, k)
