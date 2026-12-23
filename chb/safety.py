"""The safety check (H001 to H008), after docs/plan/41-experiments.md and docs/plan/52-hazard-policy.md in the handbook.

- H001 (fault): a home lab and a supervised lab have a ::: safety block, with text, that names the hazards and how to
  avoid them. A safety block of any lab has text.
- H002 (fault): in an elementary or a middle volume, an activity or a home lab whose text names heat, a sharp tool,
  small parts, glass, or water and electricity together has `adult=true`, and so has one with a material that the
  allowed list marks `adult: true`. The book prints it as "With an adult".
- H003 (fault): the text of an activity or a home lab names nothing that a lab must never use: mains electricity,
  high voltage, a laser above class 2, a strong acid or base, chlorine bleach or another cleaning product, an organic
  solvent, a flame beyond a candle, a pressure vessel, a radioactive source, the inside of a smoke detector or a
  microwave oven, a lithium cell opened or shorted, the Sun through optics; and no pair that is dangerous together:
  rubbing alcohol and a flame, electrolysis and salt water, a gas and a closed vessel. The safety block may name these
  things, to warn the reader.
- H004 (fault): a home lab names its materials (`materials=`), each one is on the allowed list of style/materials.yaml
  at the level of the volume, with no more than its largest amount and its strongest concentration, and in a kit of
  the lab. The text of an activity or a home lab names no material of the list that `materials=` leaves out, and no
  larger amount or stronger solution than `materials=` gives. A lab uses a kit only from the level of the kit on, and
  a supervised lab is in a volume from high school on. The file style/materials.yaml reads.
- H005 (fault): the safety block of a home lab says how to throw things away and what to do if something goes wrong,
  with the poison centre or the emergency number, and from middle school on it says to wear safety glasses.
- H006 (fault): the safety block of a lab shows the pictograms of its materials (`ghs=GHS02,GHS07`). A home lab shows
  no pictogram that is not for a home. A supervised lab gives its pictograms, or `ghs=none`.
- H007 (fault): a text, a figure, a data set or a program that names a class of style/restricted.yaml has a safety
  review of this version of the file in style/reviews.yaml. A handbook with no list gets a warning.

- H008 (warning): a sentence outside a lab that tells the reader to do something with a substance or a material that
  asks for care: "Put a piece of aluminium into a solution with copper ions". A reader can follow it, and no safety box
  stands beside it. A material that style/materials.yaml gives without `adult` and `ghs`, as salt or vinegar, asks for
  no care here. For the other materials of the list, a safety box above the sentence on the page or a lab that the
  paragraph names (@lab:...) is enough. The words are `order:` of the language, and only English has them. The check
  does not see an order with no name of a thing in it ("put the bottles outside") and none in the form of a story ("you
  add silver nitrate"), because most of those are problems on paper.

chb/hazards.py has the form of the files of style/. No chb:allow comment allows H004 and H007: a material goes on the
list, and a text gets its review, in a pull request that a person reads. The checks read words. They do not see a
danger that the text describes in other words, so a person reads each safety box too.

The words are in chb/i18n/<lang>/safety.yaml. A text takes the words of its language, so that `chb check --lang vi`
checks the Vietnamese labs with the Vietnamese words. A handbook may add words in safety/<lang>.yaml. A word matches
as a whole word, in any case; a word in capitals (LED, USB) matches only in capitals.
"""

from __future__ import annotations

import functools
import os
import re
from dataclasses import dataclass

from . import blocks, constants, content, hazards
from . import yamls as yaml
from .blocks import YES
from .chem import substances
from .diag import Diags
from .paths import HERE
from .style import front_end

ADULT_LEVELS = ("elementary", "middle")     # the volumes where heat, tools and small parts ask for an adult
ADULT_KINDS = ("activity", "home")          # the labs that the reader does with things
SUPERVISED_FROM = "high"                    # the lowest level of a supervised lab
GLASSES_FROM = "middle"                     # safety glasses are in every kit from this level on
NOT_ALLOWED = ("H004", "H007")              # no chb:allow comment allows these
# H007 reads the text files of these folders of a volume (a picture comes from its program in figs/), up to 2 MB
SCANNED = ("figs", "sims", "examples", "data")
TEXT_FILES = (".md", ".yaml", ".yml", ".py", ".go", ".js", ".json", ".csv", ".tsv", ".txt", ".toml", ".cif", ".xyz")
LARGEST = 2 * 1024 * 1024


@dataclass
class Words:
    adult: dict[str, list[re.Pattern]]      # heat, sharp tool, small parts: the words that ask for an adult
    water: list[re.Pattern]
    electricity: list[re.Pattern]
    never: dict[str, list[re.Pattern]]      # what a lab never uses, in the words of the message
    together: dict[str, list[list[re.Pattern]]]   # pairs that a lab never uses together
    box: dict[str, list[re.Pattern]]        # what the safety block of a home lab says
    order: dict[str, list[str]]             # the words of an order to the reader (H008)


def _tones() -> dict[str, str]:
    """The two places of a tone mark in Vietnamese, each form with both as a pattern: "thuỷ" and "thủy" are one word."""
    out = {}
    for old, new in (("òa óa ỏa õa ọa", "oà oá oả oã oạ"), ("òe óe ỏe õe ọe", "oè oé oẻ oẽ oẹ"),
                     ("ùy úy ủy ũy ụy", "uỳ uý uỷ uỹ uỵ")):
        for a, b in zip(old.split(), new.split(), strict=True):
            out[a] = out[b] = f"(?:{a}|{b})"
    return out


_TONES = _tones()
_TONE = re.compile(rf"(?:{'|'.join(_TONES)})(?!\w)")


def _pattern(word: str) -> re.Pattern:
    flags = 0 if word.isupper() else re.I
    if flags:
        word = word.lower()
    body = r"\s+".join(_TONE.sub(lambda m: _TONES[m[0]], re.escape(w)) for w in word.split())
    return re.compile(r"(?<!\w)" + body + r"(?!\w)", flags)


def _read(p: str) -> dict:
    try:
        with open(p, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except OSError:
        return {}


@functools.cache
def _chb_words(lang: str) -> dict:
    return _read(os.path.join(HERE, "i18n", lang, "safety.yaml"))


def words(lang: str, root: str) -> Words:
    """The words of the language: those of chb and those of the handbook (safety/<lang>.yaml)."""
    data: dict = {}
    for more in (_chb_words(lang), _read(os.path.join(root, "safety", f"{lang}.yaml"))):
        for k, v in more.items():
            if k == "together":
                data.setdefault(k, {}).update(v or {})
            elif isinstance(v, dict):
                for kk, vv in v.items():
                    data.setdefault(k, {}).setdefault(kk, []).extend(vv or [])
            else:
                data.setdefault(k, []).extend(v or [])
    return Words(
        adult={k: [_pattern(str(w)) for w in v] for k, v in (data.get("adult") or {}).items()},
        water=[_pattern(str(w)) for w in data.get("water") or []],
        electricity=[_pattern(str(w)) for w in data.get("electricity") or []],
        never={k: [_pattern(str(w)) for w in v] for k, v in (data.get("never") or {}).items()},
        together={k: [[_pattern(str(w)) for w in side] for side in v]
                  for k, v in (data.get("together") or {}).items()},
        box={k: [_pattern(str(w)) for w in v] for k, v in (data.get("box") or {}).items()},
        order={k: [str(w) for w in v] for k, v in (data.get("order") or {}).items()},
    )


def _found(patterns: list[re.Pattern], text: str) -> str:
    """The first word of the patterns in the text, as the text has it, or ""."""
    for p in patterns:
        m = p.search(text)
        if m:
            return m.group(0)
    return ""


def _text(lines: list[str]) -> str:
    """The prose of the lines: no block fences, no mathematics, no attributes and no references."""
    t = " ".join(ln for ln in lines if not ln.lstrip().startswith(":::"))
    t = re.sub(r"\$\$.*?\$\$|\$[^$]*\$", " ", t)
    t = re.sub(r"\{[^{}]*\}|\[@[^\]]*\]|@[a-z]+:[\w.:-]*\w", " ", t)
    return t


def _a(word: str) -> str:
    return f"an {word}" if word[:1] in "aeiou" else f"a {word}"


def _all(b) -> list[str]:
    """The lines of the block and of the blocks in it."""
    return b.src + [ln for x in b.inner for ln in _all(x)]


def check_volume(book, v, conv, diags: Diags):
    """H001 to H006 for the labs of the volume v, from what the converter read (conv.blocks), and H007 and H008 for its
    files."""
    cache: dict[str, Words] = {}
    allowed = hazards.materials(book.root)
    check_restricted(book, v, diags)
    check_orders(book, v, diags)
    for b in conv.blocks:
        if b.kind != "lab":
            continue
        kind = b.attrs.get("kind", "")
        what = f"the lab {b.label}" if b.label else "a lab with no label"
        safety = [x for x in b.inner if x.kind == "safety"]
        if kind in ("home", "supervised") and not safety:
            diags.fault(b.path, b.line, 1, "H001", f"{what} is a {kind} lab with no safety block",
                        "add a ::: safety block inside the lab that names the hazards and how to avoid them")
        for s in safety:
            if not _text(_all(s)).strip():
                diags.fault(s.path, s.line, 1, "H001", f"the safety block of {what} is empty",
                            "name the hazards of the lab and how to avoid them")
        _levels(b, what, v.level, diags)
        if kind == "supervised":
            _pictograms(b, what, safety, set(), diags)
        if kind not in ADULT_KINDS:
            continue
        if b.lang not in cache:
            cache[b.lang] = words(b.lang, book.root)
        w = cache[b.lang]
        body = _text(b.src + [ln for x in b.inner if x.kind != "safety" for ln in _all(x)])
        for thing, patterns in w.never.items():
            word = _found(patterns, body)
            if word:
                diags.fault(b.path, b.line, 1, "H003", f"{what} uses '{word}': a lab never uses {thing}",
                            "change the lab (the list is in section 41.6 of docs/plan/41-experiments.md); "
                            "a warning goes in the ::: safety block")
        for why, sides in w.together.items():
            both = [_found(side, body) for side in sides]
            if all(both):
                diags.fault(b.path, b.line, 1, "H003", f"{what} uses '{both[0]}' and '{both[1]}': {why}",
                            "change the lab; a warning goes in the ::: safety block")
        used = _materials(b, what, v.level, allowed, diags)
        _pictograms(b, what, safety, {g for m in used for g in m.ghs}, diags)
        if kind == "home":
            for s in safety:
                _box(s, what, v.level, w, diags)
        if v.level in ADULT_LEVELS and b.attrs.get("adult", "") not in YES:
            text = body + " " + " ".join(_text(_all(s)) for s in safety)
            why = next(((k, x) for k, p in w.adult.items() if (x := _found(p, text))), None)
            if why is None and (x := _found(w.water, text)) and (y := _found(w.electricity, text)):
                why = ("water and electricity", f"'{x}' and '{y}'")
            elif why is not None:
                why = (why[0], f"'{why[1]}'")
            elif m := next((m for m in used if m.adult), None):
                why = (hazards.MATERIALS, m.slug)
            if why:
                diags.fault(b.path, b.line, 1, "H002", f"{what} in {_a(v.level)} volume names {why[1]} ({why[0]}), "
                            "so the reader does it with an adult", "add adult=true to the lab; the book prints "
                            "With an adult")


def _below(level: str, lowest: str) -> bool:
    """True when the level of a volume is below `lowest`. A volume with a wrong level has a fault of its own."""
    return level in content.LEVELS and content.LEVELS.index(level) < content.LEVELS.index(lowest)


def _levels(b, what: str, level: str, diags: Diags):
    """H004 for the level of the kits of a lab and of a supervised lab."""
    for kit in blocks.kits(b.attrs):
        lowest = blocks.KIT_LEVEL.get(kit)
        if lowest and _below(level, lowest):
            diags.fault(b.path, b.line, 1, "H004", f"{what} in {_a(level)} volume uses the kit {kit}, which starts at "
                        f"the level {lowest}", "use only the kits of the volume or of a lower level")
    if b.attrs.get("kind") == "supervised" and _below(level, SUPERVISED_FROM):
        diags.fault(b.path, b.line, 1, "H004", f"{what} in {_a(level)} volume is a supervised lab, which starts at the "
                    f"level {SUPERVISED_FROM}", "make it an activity, or move it to a volume of a higher level")


def _over(q: hazards.Quantity | None, most: hazards.Quantity | None) -> bool:
    return q is not None and most is not None and q.kind == most.kind and q.value > most.value


def _materials(b, what: str, level: str, allowed: hazards.Data, diags: Diags) -> list[hazards.Material]:
    """H004 for the materials of an activity or a home lab. Gives those that are on the allowed list."""
    def fault(msg: str, hint: str = ""):
        diags.fault(b.path, b.line, 1, "H004", msg, hint)

    uses, _ = hazards.uses(b.attrs.get("materials", ""))
    if b.attrs.get("kind") == "home":
        if not b.attrs.get("materials", "").strip():
            fault(f"{what} is a home lab that does not say what it uses",
                  'add materials="vinegar 100 mL 5 %, baking-soda 10 g" from style/materials.yaml, or materials=none')
        elif not allowed.there:
            fault(f"{what} is a home lab, and the handbook has no {hazards.MATERIALS}",
                  "the file has the materials that a home lab may use, with their amounts by level")
    kits = blocks.kits(b.attrs)
    used: list[hazards.Material] = []
    declared: dict[str, hazards.Use] = {}
    for u in uses if allowed.there else []:
        m = allowed.items.get(u.slug)
        if m is None:
            fault(f"{what} uses {u.slug}, which is not on the allowed list", f"use a material of {hazards.MATERIALS}; "
                  "a new one goes on the list in a pull request with the label safety")
            continue
        used.append(m)
        declared[u.slug] = u
        if m.kit not in kits:
            fault(f"{what} uses {u.slug} of the kit {m.kit}, which its kit= does not name",
                  f"add {m.kit} to kit=, when the level of the volume has this kit")
        limit = m.limit(level)
        if limit is None:
            fault(f"{what} uses {u.slug}, which the allowed list does not give for {_a(level)} volume",
                  f"it starts at the level {min(m.limits, key=content.LEVELS.index)}")
            continue
        for q, most, name in ((u.amount, limit.amount, "amount"),
                              (u.concentration, limit.concentration, "concentration")):
            if most is None and (q is None or name == "amount"):
                continue
            if most is None:
                fault(f"{what} gives a concentration of {u.slug}, but the allowed list has none")
            elif q is None or q.kind != most.kind:
                fault(f"{what} does not give the {name} of {u.slug} as the allowed list does, in {most.unit}",
                      f"the most for {_a(level)} volume is {most}")
            elif q.value > most.value:
                fault(f"{what} uses {q} of {u.slug}, but the most for {_a(level)} volume is {most}")
    text = _with_numbers(b.src + [ln for x in b.inner if x.kind != "safety" for ln in _all(x)], b.lang)
    for slug, word, amount, strength in _named(text, allowed.items.values(), b.lang):
        u = declared.get(slug)
        if u is None:
            if not any(x.slug == slug for x in uses):
                fault(f"the text of {what} names '{word}', but materials= does not list {slug}",
                      "list each material that the lab uses, with its amount")
            continue
        for q, most in ((amount, u.amount), (strength, u.concentration)):
            if _over(q, most):
                fault(f"the text of {what} uses {q} of '{word}', but materials= gives {most}")
    return used


# the units as a text writes them, in English and in Vietnamese, and the units of chb/hazards.py
_UNITS = {
    "mL": ("mL", "ml", "millilitre", "millilitres", "milliliter", "milliliters", "mililit", "mililít"),
    "L": ("L", "l", "litre", "litres", "liter", "liters", "lít"),
    "g": ("g", "gram", "grams", "gam"),
    "mg": ("mg", "milligram", "milligrams", "miligam"),
    "kg": ("kg", "kilogram", "kilograms", "kilôgam", "kilogam"),
    "drops": ("drop", "drops", "giọt"),
    "tablets": ("tablet", "tablets", "viên"),
}
_UNIT = {word: unit for unit, words_ in _UNITS.items() for word in words_}
_NUM = r"(\d+(?:\.\d+)?)"
_PERCENT = r"\s*(?:%|percent\b|phần\s+trăm\b)"
_ONE_WORD = r"(?:(?!of\b|and\b|or\b|in\b|và\b|hoặc\b)\w+\s+)?"
_AMOUNT = re.compile(rf"(?<![\w.]){_NUM}\s*({'|'.join(sorted(_UNIT, key=len, reverse=True))})\s+(?:of\s+)?(?:the\s+)?"
                     rf"(?:\d+(?:\.\d+)?{_PERCENT}\s+)?{_ONE_WORD}$")
_STRENGTH = re.compile(rf"(?<![\w.]){_NUM}{_PERCENT}\s+{_ONE_WORD}$")
_STRENGTH_AFTER = re.compile(rf"\s*\(?(?:of\s+|at\s+|nồng\s+độ\s+|loại\s+)?{_NUM}{_PERCENT}")


def _with_numbers(lines: list[str], lang: str) -> str:
    """The prose of the lines, with the numbers that the mathematics holds: $100$ mL and \\qty{100}{mL} as 100 mL."""
    t = " ".join(ln for ln in lines if not ln.lstrip().startswith(":::"))
    t = re.sub(r"\\qty\{([^{}]*)\}\{\\?([^{}]*)\}", r"\1 \2", t)
    t = re.sub(r"\$\s*(\d+(?:(?:\.|\{,\}|,)\d+)?)\s*(?:\\[,;]|\\ )?\s*(\\?%)?\s*([A-Za-z]*)\s*\$",
               lambda m: f"{m[1].replace('{,}', ',')}{' %' if m[2] else ''} {m[3]}".rstrip(), t)
    if constants.decimal_of(lang) == ",":
        t = re.sub(r"(?<=\d),(?=\d)", ".", t)
    return _text([t.replace("\\%", "%")])


def _named(text: str, materials, lang: str) -> list[tuple[str, str, hazards.Quantity | None, hazards.Quantity | None]]:
    """(slug, word, amount, concentration) of each material of the list that the text names, with the quantity beside
    the word. The longest words go first, so that "Epsom salt" is not salt. A material that the text names more than
    once is there once with no quantity, and once for each quantity."""
    out = {}
    pairs = sorted(((w, m.slug) for m in materials for w in m.said(lang)), key=lambda x: -len(x[0]))
    for word, slug in pairs:
        for hit in _pattern(word).finditer(text):
            before, after = text[max(0, hit.start() - 60):hit.start()], text[hit.end():hit.end() + 30]
            amount = strength = None
            if a := _AMOUNT.search(before):
                amount = hazards.quantity(f"{a[1]} {_UNIT[a[2]]}")
            if s := _STRENGTH.search(before) or _STRENGTH_AFTER.match(after):
                strength = hazards.quantity(f"{s[1]} %")
            out.setdefault((slug, str(amount), str(strength)), (slug, hit.group(0), amount, strength))
        text = _pattern(word).sub(lambda m: "\0" * len(m.group(0)), text)
    seen, once = set(), []
    for x in out.values():
        if x[2] is None and x[3] is None and x[0] in seen:
            continue
        seen.add(x[0])
        once.append(x)
    return once


def _box(s, what: str, level: str, w: Words, diags: Diags):
    """H005 for the safety block s of a home lab."""
    text = _text(_all(s))
    if not text.strip():
        return                      # H001 says it
    need = {"glasses": ("to wear safety glasses", "safety glasses are in every kit from middle school on"),
            "waste": ("how to throw things away", "nothing in a home lab needs more than the sink or the waste bin"),
            "emergency": ("what to do if something goes wrong",
                          "end with the poison centre or the emergency number to call")}
    if _below(level, GLASSES_FROM):
        del need["glasses"]
    for key, (msg, hint) in need.items():
        if w.box.get(key) and not _found(w.box[key], text):
            diags.fault(s.path, s.line, 1, "H005", f"the safety block of {what} does not say {msg}", hint)


def _pictograms(b, what: str, safety: list, needed: set[str], diags: Diags):
    """H006 for the lab b: its safety blocks show the pictograms `needed` of its materials."""
    codes = {c for s in safety for c in hazards.pictograms(s.attrs.get("ghs", ""))[0]}
    at = safety[0] if safety else b
    if b.attrs.get("kind") == "supervised":
        if safety and not any(s.attrs.get("ghs", "").strip() for s in safety):
            diags.fault(at.path, at.line, 1, "H006", f"the safety block of {what} gives no pictograms",
                        "as ::: safety {ghs=GHS02,GHS07}, or {ghs=none} when nothing in the lab has one")
        return
    if missing := sorted(needed - codes):
        diags.fault(at.path, at.line, 1, "H006", f"the materials of {what} have the pictograms {', '.join(missing)}, "
                    "which no safety block shows", f"as ::: safety {{ghs={','.join(sorted(needed | codes))}}}")
    if wrong := sorted(codes.intersection(hazards.NOT_AT_HOME)):
        diags.fault(at.path, at.line, 1, "H006", f"{what} shows the pictogram {', '.join(wrong)}: a material with it "
                    "is not for a lab at home", "use another material, or make it a supervised lab")


def check_files(book, diags: Diags):
    """H004 and H007 for the files of style/, and H007 for the files that no volume owns."""
    for code, data in (("H004", hazards.materials(book.root)), *(("H007", x) for x in _restricted(book.root))):
        for line, msg in data.problems:
            diags.fault(data.path, line, 1, code, msg)
    if not _restricted(book.root)[0].there:
        diags.warn(hazards.RESTRICTED, 0, 0, "H007", "the handbook has no restricted list, so chb does not look for "
                   "the subjects that need a safety review", "section \"The review\" of docs/plan/52-hazard-policy.md "
                   "says what the list has")
    for folder in ("concepts", "interactive"):
        _scan(book.root, os.path.join(book.root, folder), "en", diags)


def check_restricted(book, v, diags: Diags):
    """H007 for the files of the volume v; in a translated book, for its translated files with the words of the
    language."""
    if book.lang is not None:
        base = os.path.join(book.root, "i18n", book.lang.folder)
        for folder in (os.path.join(base, v.dirname), os.path.join(base, "figs", v.code)):
            _scan(book.root, folder, book.lang.folder, diags)
        return
    _scan(book.root, v.dir, "en", diags)
    for name in SCANNED:
        _scan(book.root, os.path.join(book.root, name, v.code), "en", diags)


def _restricted(root: str) -> tuple[hazards.Data, hazards.Data]:
    return hazards.restricted(root), hazards.reviews(root)


def _scan(root: str, folder: str, lang: str, diags: Diags):
    """H007 for each text file under the folder: one fault for each class that it names and no review covers."""
    if not os.path.isdir(folder):
        return
    listed, reviews = _restricted(root)
    # an English word counts in a translation too
    classes = []
    for c in listed.items.values():
        words_ = [w for k in dict.fromkeys(("en", lang)) for w in c.words.get(k, [])]
        if words_:
            classes.append((c, re.compile("|".join(_pattern(w).pattern for w in words_), re.I)))
    if not classes:
        return
    for d, dirs, names in os.walk(folder):
        dirs[:] = sorted(x for x in dirs if not x.startswith("."))
        for name in sorted(names):
            path = os.path.join(d, name)
            if not name.endswith(TEXT_FILES) or os.path.getsize(path) > LARGEST:
                continue
            with open(path, "rb") as f:
                raw = f.read()
            text = raw.decode("utf-8", "replace")
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            now = content.source_hash(raw)
            done = reviews.items.get(rel, [])
            for c, pattern in classes:
                m = pattern.search(text)
                if not m or any(r.hash == now and c.slug in r.classes for r in done):
                    continue
                line = text.count("\n", 0, m.start()) + 1
                col = m.start() - (text.rfind("\n", 0, m.start()) + 1) + 1
                old = any(c.slug in r.classes for r in done)
                diags.fault(rel, line, col, "H007", f"'{' '.join(m.group(0).split())}' is on the restricted list "
                            f"({c.name.get('en', c.slug)}), and " + ("the file changed since its safety review" if old
                            else "the file has no safety review"),
                            "ask for the review of docs/plan/52-hazard-policy.md in a pull request with the label "
                            f"safety; after it, {hazards.REVIEWS} gets the file with the class {c.slug} and the hash "
                            f"{now}")


class Orders:
    """H008: finds the sentences that tell the reader to do something with a thing that asks for care."""

    def __init__(self, order: dict[str, list[str]], materials, records):
        def one_of(ws):
            return "|".join(re.escape(w) for w in sorted(ws, key=len, reverse=True)) or r"(?!)"

        listed = {w.lower(): m.adult or bool(m.ghs) for m in materials for w in m.said("en")}
        self.handled = {w for w, care in listed.items() if care}            # the materials that ask for care
        self.care = set(self.handled)
        on_paper = set(order.get("paper names", ()))
        for s in records:
            names = [s.names.get("en"), s.names.get("iupac"), *(s.names.get("common") or [])]
            if s["kit"] in (None, "none") or s.ghs.get("pictograms"):
                self.care.update(n.lower() for n in names if isinstance(n, str) and len(n) > 2
                                 and n.lower() not in on_paper and n.lower() not in listed)
            if s["kit"] in (None, "none") and s["kind"] != "ion" and str(s["formula"]) not in on_paper:
                self.care.add(f"\\ce{{{s['formula']}}}".lower())
        # every name is in the pattern, so that a longer harmless name ("warm water") hides a shorter one
        self.thing = re.compile(rf"(?<![\w-])(?:{one_of(self.care | set(listed))})(?![\w-])", re.I)
        do, handle = order.get("do", []), order.get("handle", [])
        self.start = re.compile(rf"[\W_]*(?:(?:{one_of(order.get('before', []))}),?\s+)*"
                                rf"({one_of(do + handle)})(?=\s)", re.I)
        self.do = set(do)
        self.paper = re.compile(rf"\b(?:{one_of(order.get('paper', []))})\b|\$[^$]*[=/][^$]*\$|@(?:fig|der|eq|tab|sim):"
                                r"|`", re.I)
        self.may = re.compile(rf"\byou (?:can|may)\b[^.;:]*?\b({one_of(order.get('fire', []))})\s+"
                              r"(?:it|them|the|a|an|this|that|these|those|some|your)\b", re.I)

    def __call__(self, sentence: str) -> tuple[str, bool]:
        """What the order is, as "put ... aluminium", or "", and whether a home lab may use the thing."""
        s = re.sub(r"\[([^\[\]]*)\]\{[^{}]*\}", r"\1", sentence)         # [ammonia]{.idx} is ammonia
        if m := self.start.match(s):
            verb = m[1].lower()
            for x in self.thing.finditer(s, m.end()):
                name = x[0].lower()
                between = s[m.end():x.start()]
                if name not in self.care or (verb not in self.do and name not in self.handled):
                    continue
                if name not in self.handled and self.paper.search(s):
                    continue
                if verb in ("take", "make") and not _PIECE.search(between):
                    continue
                if verb in ("light", "warm", "cool", "heat") and between.strip() and not _OBJECT.match(between):
                    continue                # "heat drives the water out" and "warm water holds less gas"
                return f"{verb} ... {x[0]}", name in self.handled
        if (m := self.may.search(s)) and not self.paper.search(s):
            return f"you may {m[1].lower()} it", False
        return "", False


_PIECE = re.compile(r"\d|\b(?:pieces?|balls?|spoons?|teaspoons?|cups?|drops?|strips?|pinch)\b", re.I)
_OBJECT = re.compile(r"\s*(?:an?|the|some|it|them|your|this|that|these|those|one|two|three|four|\d[\d.]*|\\qty)\b",
                     re.I)
_SENTENCE = re.compile(r"(?<=[.!?:;])[\"”*_)]*\s+")
_MARK = re.compile(r"\s*(?:[-*>]|\d+\.|#+)\s+(?:\[.\]\s*)?")
_FENCE = re.compile(r"\s*(:{3,})\s*\{?\.?([\w-]*)")


def check_orders(book, v, diags: Diags):
    """H008 for the text of the volume v outside its labs."""
    lang = book.lang.folder if book.lang is not None else "en"
    order = words(lang, book.root).order
    if not order:
        return
    find = Orders(order, hazards.materials(book.root).items.values(), substances.load(book.root))
    for folder, dirs, names in os.walk(v.dir):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(names):
            if name.endswith(".md"):
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8", errors="replace") as f:
                    lines = f.read().split("\n")
                for line, col, what in orders(lines, find):
                    diags.warn(os.path.relpath(path, book.root).replace(os.sep, "/"), line, col, "H008",
                               f"an order to the reader outside a lab ({what}), with no safety box beside it",
                               "tell it as what a chemist does or sees, or make it a step of a lab; for a material of "
                               "a home lab, refer to the lab whose safety box holds here (@lab:...)")


def orders(lines: list[str], find: Orders) -> list[tuple[int, int, str]]:
    """(line, column, order) for each order of a page outside a lab. For a material of style/materials.yaml, a safety
    box above it on the page or a lab that the paragraph names is enough; for another substance it is not."""
    out, open_blocks, code, box = [], [], False, False
    for i, ln in enumerate(lines[(top := front_end(lines)):], top + 1):
        if ln.lstrip().startswith("```"):
            code = not code
        if code:
            continue
        if m := _FENCE.match(ln):
            if m[2]:
                open_blocks.append(m[2])
                box = box or m[2] == "safety"            # the box is for the rest of the page too
            elif open_blocks:
                open_blocks.pop()
            continue
        if "lab" in open_blocks or ln.lstrip().startswith(("|", "<!--")):
            continue
        at = m.end() if (m := _MARK.match(ln)) else 0
        for gap in [*_SENTENCE.finditer(ln, at), None]:
            end = gap.start() if gap else len(ln)
            what, home = find(ln[at:end])
            if what and not (home and (box or "@lab:" in ln)):
                out.append((i, at + 1, what))
            at = gap.end() if gap else end
    return out
