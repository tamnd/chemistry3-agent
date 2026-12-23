"""The materials that a home lab may use, the pictograms of the GHS, and the restricted list of the hazard policy.

The handbook has the data, in files that a person can read and change in a pull request.

**style/materials.yaml** is the allowed list, after docs/plan/41-experiments.md. Each material has its names, its kit,
and the largest amount and the strongest concentration for each level:

    vinegar:
      name: {en: vinegar, vi: giấm}
      words: {vi: [giấm ăn, giấm trắng]}      # the words that a text may use; without them the text uses the name
      kit: kitchen
      limits:
        elementary: {amount: 100 mL, concentration: 5 %}
        high: {amount: 250 mL, concentration: 5 %}
      adult: true                             # when a child uses it with an adult (default false)
      ghs: [GHS07]                            # the pictograms on its pack, with the source and the date of the look
      source: "..."
      looked: 2026-12-22
      buy: {en: "White vinegar from a food shop.", vi: "Giấm trắng ở cửa hàng thực phẩm."}
      disposal: {en: "Down the sink with water.", vi: "Đổ xuống bồn rửa với nước."}

`buy` says where a reader gets the material and `disposal` how to throw it away. Both keys are optional, and each has a
text in English and in Vietnamese.

A level that the limits do not name takes the limits of the nearest level below it. A level below the first one of the
limits may not use the material. An amount is a mass (kg, g, mg), a volume (L, mL) or a count (drops, tablets,
pieces), or `any`. A concentration is in % or in mol/L. A material with GHS01, 04, 05, 06 or 08 is not for a home.

A lab names what it uses in its attribute, with the slug of the list, the amount and the concentration, or says that
it uses none:

    ::: lab lab:clock (The vitamin C clock) {kind=home kit=pharmacy materials="iodine-tincture 10 drops, starch 2 g"}
    ::: lab lab:ramp (A ball on a ramp) {kind=home kit=measuring materials=none}

**style/restricted.yaml** is the restricted list of docs/plan/52-hazard-policy.md: classes of substances, each with
its name and its trigger words in each language. It holds the names of subjects and nothing about them:

    explosives:
      name: {en: explosives, vi: chất nổ}
      words: {en: [explosive, explosives], vi: [chất nổ, thuốc nổ]}

**style/reviews.yaml** is the record of the safety reviews: a list with one entry for each file and pull request. The
hash is the start of the SHA-256 of the file, as `source_hash` of a translation, so that a new version of the file asks
for a new review:

    - file: content/F2-safety/03-reactive/02-accidents.md
      classes: [explosives]
      hash: 1a2b3c4d
      pull: 57
      date: 2026-12-22

The checks are in chb/safety.py (H004, H006 and H007).
"""

from __future__ import annotations

import datetime
import functools
import os
import re
from dataclasses import dataclass, field

from . import yamls as yaml
from .blocks import KITS, SLUG, YES
from .content import LEVELS

MATERIALS = "style/materials.yaml"
RESTRICTED = "style/restricted.yaml"
REVIEWS = "style/reviews.yaml"
PICTOGRAMS = tuple(f"GHS0{n}" for n in range(1, 10))
NOT_AT_HOME = ("GHS01", "GHS04", "GHS05", "GHS06", "GHS08")
MATERIAL_KEYS = {"name", "words", "kit", "limits", "adult", "ghs", "source", "looked", "note", "buy", "disposal"}
ANY = "any"
TEXT_LANGS = ("en", "vi")            # the languages of `buy` and `disposal`
_UNITS = {"kg": ("mass", 1000.0), "g": ("mass", 1.0), "mg": ("mass", 0.001),
          "L": ("volume", 1000.0), "mL": ("volume", 1.0),
          "drop": ("drops", 1.0), "drops": ("drops", 1.0), "tablet": ("tablets", 1.0), "tablets": ("tablets", 1.0),
          "piece": ("pieces", 1.0), "pieces": ("pieces", 1.0), "%": ("percent", 1.0), "mol/L": ("molar", 1.0)}
_STRENGTHS = ("percent", "molar")
_NUMBER = r"\d+(?:\.\d+)?"
_QUANTITY = re.compile(rf"({_NUMBER})\s*(mol/L|kg|mg|g|mL|L|drops?|tablets?|pieces?|%)(?![\w/])")


@dataclass(frozen=True)
class Quantity:
    """An amount or a concentration: 100 mL is 100 of the kind "volume", as the text writes it."""
    value: float        # in g, mL, a count, percent or mol/L
    kind: str
    number: str         # as written: "100"
    unit: str           # as written: "mL"

    def __str__(self) -> str:
        return f"{self.number} {self.unit}"


@dataclass
class Limit:
    amount: Quantity | None = None              # None: any amount
    concentration: Quantity | None = None       # None: the material has no concentration


@dataclass
class Material:
    slug: str
    name: dict[str, str]
    words: dict[str, list[str]]
    kit: str
    limits: dict[str, Limit]                    # by level
    adult: bool = False
    ghs: tuple[str, ...] = ()
    buy: dict[str, str] = field(default_factory=dict)         # where to get it, by language
    disposal: dict[str, str] = field(default_factory=dict)    # how to throw it away, by language

    def limit(self, level: str) -> Limit | None:
        """The limit of the level: its own, or that of the nearest level below it; None when it is not allowed."""
        below = LEVELS[:LEVELS.index(level) + 1] if level in LEVELS else ()
        return next((self.limits[x] for x in reversed(below) if x in self.limits), None)

    def said(self, lang: str) -> list[str]:
        """The words that a text of the language uses for it."""
        return self.words.get(lang) or [self.name.get(lang) or self.name.get("en") or self.slug]


@dataclass
class Use:
    """One material of the `materials` attribute of a lab."""
    slug: str
    amount: Quantity | None = None
    concentration: Quantity | None = None


@dataclass
class Restricted:
    slug: str
    name: dict[str, str]
    words: dict[str, list[str]]


@dataclass
class Review:
    file: str
    classes: tuple[str, ...]
    hash: str
    pull: int


@dataclass
class Data:
    """One file of style/: what it gives, and its problems as (line, message)."""
    path: str
    there: bool = False
    items: dict = field(default_factory=dict)
    problems: list[tuple[int, str]] = field(default_factory=list)


def quantity(s: str) -> Quantity | None:
    """"100 mL", "5 %" or "5%" as a Quantity, or None."""
    m = _QUANTITY.fullmatch(s.strip())
    if not m:
        return None
    kind, factor = _UNITS[m.group(2)]
    return Quantity(float(m.group(1)) * factor, kind, m.group(1), m.group(2))


def uses(s: str) -> tuple[list[Use], list[str]]:
    """The materials that the attribute names, and the parts that do not read as `slug amount concentration`."""
    out, bad = [], []
    if s.strip() == "none":
        return out, bad
    for part in s.split(","):
        slug, _, rest = part.strip().partition(" ")
        found = [quantity(m.group(0)) for m in _QUANTITY.finditer(rest)]
        amounts = [q for q in found if q.kind not in _STRENGTHS]
        strengths = [q for q in found if q.kind in _STRENGTHS]
        if not SLUG.match(slug) or _QUANTITY.sub("", rest).strip() or len(amounts) > 1 or len(strengths) > 1:
            bad.append(part.strip())
            continue
        out.append(Use(slug, amounts[0] if amounts else None, strengths[0] if strengths else None))
    return out, bad


def _kept(read):
    """`read(root)` once for each version of the files of style/: a check reads them for each volume."""
    kept: dict = {}

    @functools.wraps(read)
    def get(root: str) -> Data:
        stamp = []
        for rel in (MATERIALS, RESTRICTED, REVIEWS):
            try:
                st = os.stat(os.path.join(root, rel))
                stamp.append((st.st_mtime_ns, st.st_size))
            except OSError:
                stamp.append(None)
        if root not in kept or kept[root][0] != stamp:
            kept[root] = (stamp, read(root))
        return kept[root][1]
    return get


def _yaml(root: str, rel: str) -> tuple[Data, object, object]:
    """The file as (Data, the data of the YAML, its node with the lines)."""
    out = Data(rel)
    p = os.path.join(root, rel)
    if not os.path.exists(p):
        return out, None, None
    out.there = True
    with open(p, encoding="utf-8") as f:
        text = f.read()
    try:
        return out, yaml.safe_load(text), yaml.compose(text)
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        out.problems.append((mark.line + 1 if mark else 1, f"{rel} is not YAML: {getattr(e, 'problem', None) or e}"))
        return out, None, None


def _entries(out: Data, data, node):
    """(slug, line, entry) of each entry of a mapping of slugs. A wrong form is a problem."""
    if data is None:
        return
    if not isinstance(data, dict):
        out.problems.append((1, f"{out.path} must be a mapping from a slug to an entry"))
        return
    lines = {k.value: k.start_mark.line + 1 for k, _ in node.value}
    for slug, e in data.items():
        line = lines.get(str(slug), 1)
        if not isinstance(slug, str) or not SLUG.match(slug):
            out.problems.append((line, f"`{slug}` is not a slug, as baking-soda"))
        elif not isinstance(e, dict):
            out.problems.append((line, f"the entry {slug} must be a mapping"))
        else:
            yield slug, line, e


def _names(e: dict, slug: str, say) -> dict[str, str]:
    name = e.get("name")
    if not isinstance(name, dict) or not name.get("en") or not all(isinstance(x, str) for x in name.values()):
        say(f"the entry {slug} has no name, as name: {{en: vinegar, vi: giấm}}")
        return {}
    return {str(k): v for k, v in name.items()}


def _words(e: dict, slug: str, say) -> dict[str, list[str]]:
    words = e.get("words") or {}
    if not isinstance(words, dict) or not all(isinstance(v, list) and v for v in words.values()):
        say(f"the words of {slug} must be a list for each language, as words: {{en: [vinegar]}}")
        return {}
    return {str(k): [str(w) for w in v] for k, v in words.items()}


def _texts(e: dict, key: str, slug: str, say) -> dict[str, str]:
    """The text of `buy` or `disposal` in each language; {} when the entry does not have the key."""
    if key not in e:
        return {}
    x = e[key]
    if not isinstance(x, dict) or set(x) - set(TEXT_LANGS) \
            or not all(isinstance(x.get(k), str) and x[k].strip() for k in TEXT_LANGS):
        say(f"the {key} of {slug} must have a text in each language, as {key}: {{en: ..., vi: ...}}")
        return {}
    return dict(x)


def _limit(slug: str, level: str, x, say) -> Limit | None:
    where = f"the limit of {slug} at the level {level}"
    if not isinstance(x, dict) or "amount" not in x or set(x) - {"amount", "concentration"}:
        say(f"{where} must have an amount, and a concentration for a solution, as "
            "{amount: 100 mL, concentration: 5 %}")
        return None
    out = Limit()
    for key in ("amount", "concentration"):
        if key not in x or (key == "amount" and x[key] == ANY):
            continue
        q = quantity(str(x[key]))
        if q is None or (q.kind in _STRENGTHS) != (key == "concentration"):
            say(f"{where} has the {key} `{x[key]}`, which does not read as "
                + ("5 % or 0.1 mol/L" if key == "concentration" else "100 mL, 10 g, 5 drops or any"))
            return None
        setattr(out, key, q)
    return out


@_kept
def materials(root: str) -> Data:
    """The materials of style/materials.yaml, by slug. An entry with a problem is not in the list, so that a lab
    cannot use it."""
    out, data, node = _yaml(root, MATERIALS)
    for slug, line, e in _entries(out, data, node):
        before = len(out.problems)

        def say(msg: str, line=line):
            out.problems.append((line, msg))

        more = set(e) - MATERIAL_KEYS
        if more:
            say(f"the entry {slug} has the key `{sorted(map(str, more))[0]}`, which chb does not know")
        m = Material(slug, _names(e, slug, say), _words(e, slug, say), str(e.get("kit") or ""), {},
                     str(e.get("adult", "")).lower() in YES, tuple(str(x) for x in e.get("ghs") or ()),
                     _texts(e, "buy", slug, say), _texts(e, "disposal", slug, say))
        if m.kit not in KITS:
            say(f"the kit of {slug} must be one of {', '.join(KITS)}")
        limits = e.get("limits")
        if not isinstance(limits, dict) or not limits:
            say(f"the entry {slug} has no limits, as limits: {{middle: {{amount: 100 mL}}}}")
            limits = {}
        for level, x in limits.items():
            if level not in LEVELS:
                say(f"the limits of {slug} name `{level}`, which is not one of {', '.join(LEVELS)}")
            elif (limit := _limit(slug, level, x, say)) is not None:
                m.limits[level] = limit
        for g in m.ghs:
            if g not in PICTOGRAMS:
                say(f"the pictogram {g} of {slug} is not one of {', '.join(PICTOGRAMS)}")
            elif g in NOT_AT_HOME:
                say(f"{slug} has the pictogram {g}, so it is not a material for a home lab")
        if m.ghs and (not e.get("source") or not isinstance(e.get("looked"), datetime.date)):
            say(f"the pictograms of {slug} need their source and the date of the look, as looked: 2026-12-22")
        if len(out.problems) == before:
            out.items[slug] = m
    return out


@_kept
def restricted(root: str) -> Data:
    """The classes of style/restricted.yaml, by slug."""
    out, data, node = _yaml(root, RESTRICTED)
    for slug, line, e in _entries(out, data, node):
        def say(msg: str, line=line):
            out.problems.append((line, msg))

        more = set(e) - {"name", "words"}
        if more:
            say(f"the class {slug} has the key `{sorted(map(str, more))[0]}`: the list has only names and words, and "
                "no detail")
        r = Restricted(slug, _names(e, slug, say), _words(e, slug, say))
        if not r.words.get("en"):
            say(f"the class {slug} has no words, as words: {{en: [...], vi: [...]}}")
        out.items[slug] = r
    return out


@_kept
def reviews(root: str) -> Data:
    """The records of style/reviews.yaml, by file."""
    out, data, node = _yaml(root, REVIEWS)
    classes = restricted(root).items
    if data is None:
        return out
    if not isinstance(data, list):
        out.problems.append((1, f"{REVIEWS} must be a list of reviews"))
        return out
    for e, n in zip(data, node.value, strict=True):
        line = n.start_mark.line + 1
        names = e.get("classes") if isinstance(e, dict) else None
        if not isinstance(e, dict) or not isinstance(e.get("file"), str) or not isinstance(names, list) \
                or not isinstance(e.get("pull"), int) or not isinstance(e.get("date"), datetime.date) \
                or not re.fullmatch(r"[0-9a-f]{8}", str(e.get("hash", ""))):
            out.problems.append((line, "a review has file, classes (a list), hash (8 hex digits, in quotes when all "
                                       "are digits), pull (the number of the pull request) and date"))
            continue
        for c in names:
            if c not in classes:
                out.problems.append((line, f"the review of {e['file']} names the class {c}, which is not in "
                                           f"{RESTRICTED}"))
        if not os.path.exists(os.path.join(root, e["file"])):
            out.problems.append((line, f"the review names {e['file']}, which does not exist"))
        out.items.setdefault(e["file"], []).append(Review(e["file"], tuple(map(str, names)), str(e["hash"]),
                                                          e["pull"]))
    return out


def pictograms(s: str) -> tuple[list[str], list[str]]:
    """The codes of the attribute `ghs` of a safety block (GHS02,GHS07 or none), and the parts that are no code."""
    parts = [x.strip() for x in s.split(",") if x.strip()]
    if parts == ["none"]:
        return [], []
    return [x for x in parts if x in PICTOGRAMS], [x for x in parts if x not in PICTOGRAMS]
