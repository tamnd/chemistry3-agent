"""Draw a picture again when its record is old, and compare the two drawings (F003 and F010 of `chb check`).

The record of a picture has the sha256 of its program, of the helpers and of the data files (figs.source_hash). Two
pull requests can be green alone and leave an old hash on main together: one changes a helper, and the other brings a
picture that was drawn with the helper as it was. In most cases the helper changed for another figure, and the
picture is still the one that the program draws. So `chb check` runs the programs of the pictures with an old hash
again, in a temporary folder, and compares:

- the same drawing is the warning F010: only the record is old. `chb figs --renew` writes the new hash;
- another drawing, or a program that cannot run, is the fault F003 as before.

The drawings run in a process of their own, which ends after limit() seconds over the whole check: a program that
does not end keeps its fault.

same() does not compare bytes. pdftocairo and matplotlib give other names of glyphs and clips, another order of
attributes and other last decimals on another computer. It compares the parts of the drawing in their order (the
lines, the outlines of the letters, the clips, the colours), each `use` and `url(#...)` with what it names in its
place, the colours up to COLOUR, and the numbers up to POINT (in points) or RATIO (for the numbers that have no unit, as
a scale or an opacity).
pdftocairo also puts a box round a part of a picture, with its edges on whole points and not always on the same one,
or leaves the box out where it cuts nothing (_box): such a box counts up to BOX, and only when both drawings have it.
All 2889 pictures of the handbook, drawn on Linux (pdftocairo 24.02) and compared with those of a Mac (26.10): see
docs/figures.md.
"""

from __future__ import annotations

import contextlib
import glob
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from . import figs, kept

SECONDS = 300      # the time for all the drawings of one check
POINT = 0.05       # two lengths are the same up to this, in points: a fiftieth of a millimetre
RATIO = 0.0021     # two scales, turns or opacities are the same up to this (small_svg writes three decimals)
COLOUR = 1         # two colours are the same up to this in each of red, green and blue (of 255): a half that rounds
BOX = 1.01         # the edges of a box of pdftocairo are the same up to this, in points
_USED = 0.0        # the seconds that this process used for drawings


def limit() -> float:
    """The seconds for the drawings of one check: $CHB_REDRAW_SECONDS, else SECONDS. 0 draws nothing again."""
    try:
        return max(0.0, float(os.environ["CHB_REDRAW_SECONDS"]))
    except (KeyError, ValueError):
        return SECONDS


# ---------------------------------------------------------------------------------------------- two drawings
TOKEN = re.compile(r"#[0-9A-Fa-f]{3,8}\b|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
URL = re.compile(r"url\(\s*[\"']?#([^\"')]+)[\"']?\s*\)")
LENGTHS = {"d", "x", "y", "width", "height", "viewBox", "points", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry"}
SKIP = {"metadata", "title", "desc", "defs", "clipPath", "symbol", "mask", "pattern", "linearGradient",
        "radialGradient", "marker", "filter"}      # what the picture shows only where something names it


CLIP = "a box of pdftocairo"


def _tag(e: ET.Element) -> str:
    return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""


def _numbers(name: str, value: str) -> tuple[str, list[tuple[float, float]]]:
    """The value of an attribute with "~" for each number, and its numbers with how far each may differ."""
    out: list[tuple[float, float]] = []

    def one(m: re.Match) -> str:
        t = m.group(0)
        if t[0] == "#":
            if len(t) != 7:
                return t
            out.extend((float(int(t[i:i + 2], 16)), COLOUR) for i in (1, 3, 5))
            return "#~"
        eps = POINT if name in LENGTHS else RATIO
        if name == "transform":     # the shift of a matrix and of a translation is a length, the rest is not
            before = value[:m.start()]
            call = before[before.rfind("(") + 1:]
            kind = before[:before.rfind("(")].rsplit(" ", 1)[-1].strip(" ,)")
            shift = kind == "translate" or kind == "matrix" and len(TOKEN.findall(call)) >= 4
            eps = POINT if shift else RATIO
        out.append((float(t), eps))
        return "~"

    shape = re.sub(r"[\s,]+", " ", TOKEN.sub(one, value.strip()))
    return re.sub(r" ?([;:()]) ?", r"\1", shape) if name not in ("d", "points") else shape.replace(" ", ""), out


def _box(clip: ET.Element | None) -> list[tuple[float, float]]:
    """The numbers of a clip that is one box with an edge on a whole point: pdftocairo makes it from the extent of
    what it paints, and the last decimals of the extent decide which whole point it takes. Else []."""
    inside = list(clip) if clip is not None and _tag(clip) == "clipPath" else []
    if len(inside) != 1 or _tag(inside[0]) != "path":
        return []
    shape, nums = _numbers("d", inside[0].get("d", ""))
    at = [n for n, _ in nums]
    if shape not in ("M~~L~~L~~L~~ZM~~", "M~~L~~L~~L~~Z") or len({*at[0:8:2]}) != 2 or len({*at[1:8:2]}) != 2:
        return []
    return [(n, BOX) for n in at[:8]] if any(n == int(n) for n in at) else []


def parts(svg: str) -> list[tuple[str, list[tuple[float, float]]]]:
    """The drawing as a list of its parts, in the order in which they are painted."""
    root = ET.fromstring(svg)
    ids = {e.get("id"): e for e in root.iter() if e.get("id")}
    out: list[tuple[str, list[tuple[float, float]]]] = []

    def walk(e: ET.Element, deep: int = 0, named: bool = False) -> None:
        tag = _tag(e)
        if not tag or deep > 40 or tag in SKIP and not named:
            return
        shape, nums, refs = [tag if not named else "named"], [], []
        for k, v in sorted((k.rsplit("}", 1)[-1], v) for k, v in e.attrib.items()):
            if k == "id" or k in ("version", "overflow") or k == "href" and v.startswith("#"):
                refs += [v[1:]] if k == "href" else []
                continue
            box = _box(ids.get(m.group(1))) if k == "clip-path" and (m := URL.fullmatch(v.strip())) else []
            if box:
                out.append((CLIP, box))
                continue
            refs += URL.findall(v)
            s, n = _numbers(k, URL.sub("url()", v))
            shape.append(f"{k}={s}")
            nums += n
        if (e.text or "").strip():
            shape.append(e.text.strip())
        if tag != "g" or len(shape) > 1 or named:       # a bare group paints nothing of its own
            out.append((" ".join(shape), nums))
        for r in refs:
            if r in ids:
                walk(ids[r], deep + 1, True)
        for c in e:
            walk(c, deep + 1)

    walk(root)
    return out


def difference(a: str, b: str) -> str:
    """How the drawing b (an SVG) differs from a, in a few words, or "" when a reader sees the same picture."""
    if figs.METAEL.sub("", a) == figs.METAEL.sub("", b):
        return ""
    try:
        x, y = parts(a), parts(b)
    except ET.ParseError as e:
        return f"one of the two is no SVG that chb can read ({e})"
    boxes = [[p for p in z if p[0] == CLIP] for z in (x, y)]
    if len(boxes[0]) != len(boxes[1]):
        x, y = ([p for p in z if p[0] != CLIP] for z in (x, y))
    if len(x) != len(y):
        return f"it has {len(y)} parts, and the committed picture has {len(x)}"
    far = [d for (s, p), (t, q) in zip(x, y, strict=True) if (d := _far(s, p, t, q))]
    return f"{len(far)} of its {len(x)} parts {'is' if len(far) == 1 else 'are'} different; the first: {far[0]}" \
        if far else ""


def _far(s: str, p: list[tuple[float, float]], t: str, q: list[tuple[float, float]]) -> str:
    """How two parts differ, or "": the words show the writer whether it is a rounding or another picture."""
    if s != t or len(p) != len(q):
        return f"{s[:60]} became {t[:60]}" if s[:60] != t[:60] else f"{s[:60]} with other attributes"
    most = max(((abs(u - v) / max(e, e_), u, v) for (u, e), (v, e_) in zip(p, q, strict=True)), default=(0, 0, 0))
    return f"{s[:60]}: {most[1]:g} became {most[2]:g}" if most[0] > 1 else ""


def _same_png(a: str, b: str) -> str:
    from PIL import Image, ImageChops
    x, y = Image.open(a).convert("RGBA"), Image.open(b).convert("RGBA")
    if x.size != y.size:
        return f"it has {y.width} x {y.height} pixels, and the committed picture has {x.width} x {x.height}"
    return "" if ImageChops.difference(x, y).getbbox() is None else "some of its pixels are different"


# ---------------------------------------------------------------------------------------------- the drawings
@dataclass(frozen=True)
class Found:
    """A picture with an old record: its path, its record, the record that it needs, and what a new drawing says."""
    path: str
    rec: dict
    now: dict
    other: str = ""         # the new drawing is another one, and how
    unknown: str = ""       # chb could not draw it, and why

    @property
    def same(self) -> bool:
        return not self.other and not self.unknown


def old(root: str, p: figs.Program, suffix: str = "") -> tuple[str, dict, dict] | None:
    """(path, record, new record) of the picture beside the program when a hash of its record is not the hash now."""
    base = os.path.join(p.folder, p.name + suffix)
    path = next((base + e for e in (".svg", ".png") if os.path.exists(base + e)), "")
    rec = figs.read_record(path) if path else None
    if rec is None or not figs.stale(root, p, suffix):
        return None
    side = figs.sidecar_hash(root, p, suffix) if suffix else ""
    return path, rec, {**rec, "sha256": figs.source_hash(p), **({"sidecar": side} if side else {})}


def _key(root: str, p: figs.Program, suffix: str, path: str) -> str:
    """What the comparison of the picture `path` with a new drawing depends on: chb, the stamp of the drawing (the
    program, its helpers, its data, the preamble, the versions of tectonic and matplotlib), the Python files of
    another volume that they import from, the other files that they read, the sidecar, and the picture itself."""
    from .check import _OTHER_FIGS, check_builder_hash
    from .figlib import i18n

    h = hashlib.sha256(f"{check_builder_hash()}\0{p.code}\0{p.name}{suffix}\0".encode())
    side = i18n.sidecar(root, suffix[1:], p.path) if suffix else ""
    h.update((figs.lang_stamp(p, side) if side else figs.stamp(p)).encode())
    more: set[str] = set()
    for f in [p.path, *figs.helpers(p)]:
        with open(f, encoding="utf-8", errors="replace") as fh:
            more.update(_OTHER_FIGS.findall(fh.read()))
    other = [f for c in sorted(more - {p.code}) for f in sorted(glob.glob(os.path.join(root, "figs", c, "*.py")))]
    for f in [path, *([side] if side and os.path.exists(side) else []), *other]:
        with open(f, "rb") as fh:
            h.update(os.path.relpath(f, root).encode() + b"\0" + hashlib.sha256(fh.read()).digest())
    for rel, sha in figs.read_files_of(root, [p]).items():
        h.update(rel.encode() + b"\0" + sha)
    return h.hexdigest()


def look(root: str, items: list[tuple[figs.Program, str]]) -> dict[tuple[str, str], Found]:
    """Draw each picture of `items` (a program and "", or ".vi" for the picture of a language) that has an old record
    again, and compare: {(name, suffix): Found}. The programs of one volume run in one process. The result "the same
    drawing" is kept (kept.py), so the next check does not draw the picture again."""
    global _USED
    root = os.path.abspath(root)
    out: dict[tuple[str, str], Found] = {}
    keys: dict[tuple[str, str], str] = {}
    by_code: dict[str, list[tuple[figs.Program, str, tuple[str, dict, dict]]]] = {}
    for p, suffix in items:
        was = old(root, p, suffix)
        if not was:
            continue
        key = keys[p.name, suffix] = _key(root, p, suffix, was[0])
        now = kept.read("redraw", key)
        if isinstance(now, dict):
            out[p.name, suffix] = Found(was[0], was[1], now)
        else:
            by_code.setdefault(p.code, []).append((p, suffix, was))
    for code, group in by_code.items():
        left = limit() - _USED
        with tempfile.TemporaryDirectory() as tmp:
            start = time.monotonic()
            why = _run(root, code, [p.name + s for p, s, _ in group], tmp, left) if left > 0 else \
                f"the {limit():g} seconds for the drawings of one check are over"
            _USED += time.monotonic() - start
            for p, suffix, (path, rec, now) in group:
                f = out[p.name, suffix] = _judge(p, suffix, path, rec, now, tmp, why)
                if f.same:          # only what is sure: another drawing, and one that failed, are drawn again
                    kept.write("redraw", keys[p.name, suffix], f.now)
    return out


def _judge(p: figs.Program, suffix: str, path: str, rec: dict, now: dict, tmp: str, why: str) -> Found:
    base = os.path.join(tmp, p.name + suffix)
    try:
        with open(base + ".json", encoding="utf-8") as f:
            info = json.load(f)
    except (OSError, ValueError):
        return Found(path, rec, now, unknown=why or "the drawing gave nothing")
    if "failed" in info:
        return Found(path, rec, now, unknown=info["failed"])
    for key, name in (("function", "function"), ("alt", "alt text")):      # a reader hears the alt text
        if key in info and info[key] != rec.get(key, ""):
            return Found(path, rec, now, other=f"its {name} is another one")
    now = {k: v for k, v in {**now, "kind": info["kind"], "text": info["text"]}.items()
           if v or k not in ("kind", "text")}
    new = base + path[-4:]
    if not os.path.exists(new):
        return Found(path, rec, now, other=f"the program draws no {path[-3:]} file now")
    if path.endswith(".png"):
        return Found(path, rec, now, other=_same_png(path, new))
    with open(path, encoding="utf-8") as f, open(new, encoding="utf-8") as g:
        return Found(path, rec, now, other=difference(f.read(), figs.small_svg(g.read())))


def _run(root: str, code: str, names: list[str], out: str, seconds: float) -> str:
    """Draw the pictures in a new process; give back why it did not come to its end, or ""."""
    proc = subprocess.Popen([sys.executable, "-P", "-m", "chb.redraw", root, code, out, *names], cwd=root,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        err = proc.communicate(timeout=seconds)[1]
    except subprocess.TimeoutExpired:
        with contextlib.suppress(OSError):
            os.killpg(proc.pid, signal.SIGKILL)       # tectonic too: the process has a group of its own
        proc.communicate()
        return f"the drawing did not end in {seconds:.0f} seconds"
    last = (err.strip().splitlines() or [""])[-1][:200]
    return f"the drawing stopped: {last or f'exit code {proc.returncode}'}" if proc.returncode else ""


def draw(root: str, code: str, out: str, names: set[str]) -> None:
    """Draw the pictures of the volume into the folder `out`, with <name>.json beside each: the parts of the record
    that the program gives, or why it failed. A drawing comes from the store of figures when it is there, and goes to
    it, so the next `chb figs` draws nothing."""
    from .figlib import i18n, style

    loaded: dict[str, tuple] = {}
    tikz: list[tuple[figs.Program, str, str, str]] = []

    def done(name: str, info: dict) -> None:
        with open(os.path.join(out, name + ".tmp"), "w", encoding="utf-8") as f:
            json.dump(info, f)
        os.replace(os.path.join(out, name + ".tmp"), os.path.join(out, name + ".json"))

    def finish(p: figs.Program, name: str, key: str = "") -> None:
        """The drawing is in `out`; with `key`, it is new, and goes to the store."""
        base = os.path.join(out, name)
        alt = figs._program_alt(p, loaded)
        if key:
            figs.to_store(base, key)
        if key and name == p.name:
            figs.store_alt(key, alt)
        info = {"kind": p.kind, "text": "ticks" if os.path.exists(base + ".ticks") else ""}
        done(name, {**info, **({"function": p.function, "alt": alt} if p.function else {})})

    for p in figs.programs(root, code):
        for name in sorted(n for n in names if n == p.name or n.startswith(p.name + ".")):
            suffix, base = name[len(p.name):], os.path.join(out, name)
            words, key = None, ""
            try:
                if suffix:
                    side = i18n.sidecar(root, suffix[1:], p.path)
                    words, key = i18n.load(side), figs.lang_stamp(p, side)
                else:
                    key = figs.stamp(p)
                if figs.from_store(base, key):
                    finish(p, name)
                    continue
                t = figs._produce(p, loaded, base, {}, words, comma=suffix[1:] in i18n.DECIMAL_COMMA)
                if t is None and "matplotlib" in sys.modules and not style.font("LibertinusSerif-Regular.otf"):
                    raise ValueError("the Libertinus fonts are not on this computer (tectonic brings them)")
            except (Exception, SystemExit) as e:      # noqa: BLE001 - a program of a writer can fail in any way
                done(name, {"failed": f"{type(e).__name__}: {e}"[:300]})
                continue
            if t is None:
                figs.mark_ticks(base, None)
                finish(p, name, key)
            else:
                tikz.append((p, name, key, t))
    if not tikz:
        return
    try:
        bad = set(figs.compile_tikz(code, [(name, t) for _, name, _, t in tikz], out))
    except (Exception, SystemExit) as e:      # noqa: BLE001 - no tectonic or no pdftocairo on this computer
        for _, name, _, _ in tikz:
            done(name, {"failed": f"{e}"[:300]})
        return
    for p, name, key, t in tikz:
        if name in bad:
            done(name, {"failed": "tectonic does not compile it"})
        else:
            figs.mark_ticks(os.path.join(out, name), t)
            finish(p, name, key)


def pictures(root: str, code: str = "all") -> list[tuple[figs.Program, str]]:
    """Each picture beside a program, in English and in each language: the program, and "" or ".vi"."""
    return [(p, os.path.basename(path)[len(p.name):-4]) for p in figs.programs(root, code)
            for path in figs.pictures_of(p)]


def olds(root: str, code: str = "all") -> list[str]:
    """The paths of the pictures with an old record (F003 or F010). It reads the records, and draws nothing."""
    found = [old(root, p, suffix) for p, suffix in pictures(root, code)]
    return [os.path.relpath(x[0], root).replace(os.sep, "/") for x in found if x]


def renew(root: str, code: str = "all") -> tuple[list[str], list[tuple[str, str]]]:
    """Write the hash of now into the record of each picture (in each language) that has an old record and the right
    drawing, and change nothing else in the file. Give back the paths of these pictures, and (path, why) of the
    pictures with an old record that need `chb figs`."""
    root = os.path.abspath(root)
    new, left = [], []
    for f in look(root, pictures(root, code)).values():
        rel = os.path.relpath(f.path, root).replace(os.sep, "/")
        if f.same and figs.write_record(f.path, f.rec, f.now):
            new.append(rel)
        else:
            left.append((rel, f.other or f.unknown or "its record is not in the form of this chb"))
    return new, left


if __name__ == "__main__":
    with contextlib.chdir(sys.argv[1]):
        draw(sys.argv[1], sys.argv[2], sys.argv[3], set(sys.argv[4:]))
