r"""The substance records of the handbook, substances/*.yaml, and the checks that need no other program.

A file of records has one letter as its name, and a list of the records whose id starts with that letter, in the order
of the ids. substances/README.md of the handbook has the meaning of each field:

    - id: ethanol
      names: {en: ethanol, iupac: ethanol, common: [alcohol], vi: ethanol, vi_old: [etanol]}
      formula: C2H5OH
      kind: molecular                 # molecular, ionic, ion, metal, network, coordination or polymer
      smiles: "CCO"
      inchikey: LFQSCWFLJHTTHZ-UHFFFAOYSA-N
      cas: 64-17-5
      molar_mass: computed            # chb computes it from the formula; `varies` for a polymer
      state: liquid
      ghs: {clp: 603-002-00-5, signal: danger, pictograms: [GHS02], statements: [H225], looked: 2026-12-22}
      kit: kitchen                    # or none
      home: P1
      sources: [pubchem:702, chebi:16236, wikidata:Q153]

`check` is a part of `chb check`:

- D001: the form of a file and of its records: the fields, their values, the order and the ids;
- D002: the formula parses, the SMILES parses, and the two have the same atoms and the same charge;
- D003: a key that has the wrong form or that two records share: the InChIKey, the CAS number, a public record;
- D004: the hazards: the index number, the statements, the pictograms and the signal word fit each other, with a date;
- D005: a restricted substance has `kit: none`, and a substance whose name is on the restricted list has the mark;
- D006: the names: an element has its Vietnamese name, and a compound has the English name of each element;
- D007: a metal, a network solid or a coordination compound has the number of a crystal structure;
- D008: elements.yaml has the 118 elements with the symbols and the atomic weights that chb computes with.

`chb substances --verify` computes each structure again (verify.py, D010 and D011), and `chb substances --compare`
reads the public record of each substance (compare.py, D012).

A difference that a person looked at and accepts stands in the record, with its reason: `differs: {chebi: "ChEBI draws
the solid with a double bond"}`.
"""

from __future__ import annotations

import datetime
import os
import re
from collections import Counter
from dataclasses import dataclass, field

import yaml

from .. import registry
from ..blocks import KITS
from . import formula as chem

KINDS = ("molecular", "ionic", "ion", "metal", "network", "coordination", "polymer")
NEED_COD = ("metal", "network", "coordination")     # the InChI does not tell diamond from graphite
STATES = ("solid", "liquid", "gas", "aqueous")
SOURCES = {"pubchem": r"[1-9]\d*", "chebi": r"[1-9]\d*", "wikidata": r"Q[1-9]\d*"}
REQUIRED = ("id", "names", "formula", "kind", "molar_mass", "state", "ghs", "kit", "home", "sources")
OPTIONAL = ("smiles", "inchikey", "cod", "cas", "restricted", "differs", "note")
NAMES = ("en", "iupac", "common", "vi", "vi_old")
GHS = ("clp", "signal", "pictograms", "statements", "looked")
# what a person may accept: a public record that differs, and a name that OPSIN reads in another way
DIFFERS = (*SOURCES, "opsin", "cod", "clp")
ID = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")
INCHIKEY = re.compile(r"[A-Z]{14}-[A-Z]{8}SA-[A-Z]")     # S and A: a standard InChI of version 1
CAS = re.compile(r"[1-9]\d{1,6}-\d\d-\d")
CLP = re.compile(r"\d{3}-\d{3}-[\dX]{2}-[\dX]")
HOME = re.compile(r"[A-Z]\d+")

# The hazard statements of Annex III of the CLP Regulation, with the letters that Annex VI puts after some of them,
# and the statements that each pictogram stands for. GHS04 is not here: Annex VI gives no statement for a gas under
# pressure, because the classification depends on the package.
STATEMENTS = frozenset(
    "H200 H201 H202 H203 H204 H205 H206 H207 H208 H220 H221 H222 H223 H224 H225 H226 H228 H229 H230 H231 H232 H240 "
    "H241 H242 H250 H251 H252 H260 H261 H270 H271 H272 H280 H281 H290 H300 H301 H302 H304 H310 H311 H312 H314 H315 "
    "H317 H318 H319 H330 H331 H332 H334 H335 H336 H340 H341 H350 H350i H351 H360 H360D H360Df H360F H360FD H360Fd "
    "H361 H361d H361f H361fd H362 H370 H371 H372 H373 H400 H410 H411 H412 H413 H420 EUH014 EUH018 EUH019 EUH029 "
    "EUH031 EUH032 EUH044 EUH066 EUH070 EUH071 EUH380 EUH381 EUH430 EUH431 EUH440 EUH441 EUH450 EUH451".split())
PICTOGRAMS = {
    "GHS01": "H200 H201 H202 H203 H204 H206 H207 H208 H240 H241",
    "GHS02": "H206 H207 H208 H220 H222 H223 H224 H225 H226 H228 H241 H242 H250 H251 H252 H260 H261",
    "GHS03": "H270 H271 H272",
    "GHS04": "",
    "GHS05": "H290 H314 H318",
    "GHS06": "H300 H301 H310 H311 H330 H331",
    "GHS07": "H302 H312 H315 H317 H319 H332 H335 H336 H420",
    "GHS08": "H304 H334 H340 H341 H350 H351 H360 H361 H370 H371 H372 H373",
    "GHS09": "H400 H410 H411",
}
# the statements that go only with the signal word "danger", and those that go with both words
DANGER = frozenset("H200 H201 H202 H203 H205 H206 H220 H222 H224 H225 H230 H231 H232 H240 H241 H250 H260 H270 H271 "
                   "H300 H301 H304 H310 H311 H314 H318 H330 H331 H334 H340 H350 H360 H370 H372".split())
EITHER = frozenset("H207 H228 H242 H251 H252 H261 H272".split())
NO_WORD = frozenset("H362 H411 H412 H413".split())      # no signal word goes with these alone
# the pictograms that the statement asks for, and a stronger pictogram that takes its place (Article 26)
TAKES_PLACE = {"GHS07": ("GHS05", "GHS06", "GHS08"), "GHS01": ("GHS02",), "GHS02": ("GHS01", "GHS06"),
               "GHS03": ("GHS01", "GHS02", "GHS06")}


@dataclass
class Substance:
    id: str
    path: str
    line: int
    data: dict
    lines: dict[str, int] = field(default_factory=dict)      # the line of each field

    def __getitem__(self, key: str):
        return self.data.get(key)

    def at(self, key: str) -> int:
        return self.lines.get(key, self.line)

    @property
    def names(self) -> dict:
        n = self.data.get("names")
        return n if isinstance(n, dict) else {}

    @property
    def ghs(self) -> dict:
        g = self.data.get("ghs")
        return g if isinstance(g, dict) else {}

    @property
    def differs(self) -> dict:
        d = self.data.get("differs")
        return d if isinstance(d, dict) else {}

    @property
    def source_ids(self) -> dict[str, str]:
        """{"pubchem": "702", "chebi": "16236"}"""
        s = self.data.get("sources")
        return dict(x.split(":", 1) for x in s if isinstance(x, str) and ":" in x) if isinstance(s, list) else {}


# ------------------------------------------------------------------ the atoms of a SMILES

_VALENCE = {"B": (3,), "C": (4,), "N": (3, 5), "O": (2,), "P": (3, 5), "S": (2, 4, 6), "F": (1,), "Cl": (1,),
            "Br": (1,), "I": (1,)}
_ORDER = {"-": 1, "=": 2, "#": 3, "$": 4, ":": 1, "/": 1, "\\": 1}
_TOKEN = re.compile(r"\[(?P<mass>\d+)?(?P<symbol>[A-Z][a-z]?|se|as|[bcnops])(?P<hand>@{0,2})(?P<h>H\d*)?"
                    r"(?P<charge>\++\d*|-+\d*)?(?::\d+)?\]|(?P<plain>Cl|Br|[BCNOPSFI]|[bcnops])|"
                    r"(?P<bond>[-=#$:/\\])|(?P<ring>%\d\d|\d)|(?P<open>\()|(?P<close>\))|(?P<dot>\.)")


def smiles_atoms(smiles: str) -> tuple[dict[str, int], int]:
    """The atoms of a SMILES with its hydrogens, and its charge: "CC(=O)[O-]" is {"C": 2, "O": 2, "H": 3} and -1. A
    ValueError when the text is no SMILES. It counts only; whether the structure makes sense is for RDKit."""
    atoms: list[list] = []          # [symbol, hydrogens or None, sum of the bond orders, aromatic]
    charge, last, bond, pos = 0, None, None, 0
    stack: list[int | None] = []
    rings: dict[str, tuple[int, int | None]] = {}

    def join(a: int, b: int, order: int | None):
        for k in (a, b):
            atoms[k][2] += order or 1

    while pos < len(smiles):
        m = _TOKEN.match(smiles, pos)
        if not m:
            raise ValueError(f"no SMILES has \"{smiles[pos:pos + 8]}\" here")
        pos = m.end()
        if m["symbol"] or m["plain"]:
            s = m["symbol"] or m["plain"]
            low = s[0].islower()
            s = s.capitalize()
            if s not in chem.NUMBER:
                raise ValueError(f"{s} is no element")
            h = None if m["plain"] else int(m["h"][1:] or 1) if m["h"] else 0
            c = m["charge"] or ""
            if c:
                charge += (1 if c[0] == "+" else -1) * (int(c.lstrip("+-")) if c[-1].isdigit() else len(c))
            atoms.append([s, h, 0, low])
            if last is not None:
                join(last, len(atoms) - 1, bond)
            last, bond = len(atoms) - 1, None
        elif m["bond"]:
            bond = _ORDER[m["bond"]]
        elif last is None:
            raise ValueError(f"\"{m[0]}\" follows no atom")
        elif m["ring"]:
            n = m["ring"].lstrip("%")
            if n in rings:
                a, order = rings.pop(n)
                join(a, last, order or bond)
            else:
                rings[n] = (last, bond)
            bond = None
        elif m["open"]:
            stack.append(last)
        elif m["close"]:
            if not stack:
                raise ValueError("a bracket closes and none is open")
            last = stack.pop()
        else:
            last = None
    if stack or rings or bond:
        raise ValueError("a bracket, a ring or a bond is open at the end")
    if not atoms:
        raise ValueError("it has no atoms")
    out: Counter[str] = Counter()
    for s, h, bonds, low in atoms:
        out[s] += 1
        if h is None:
            used = bonds + low          # an aromatic atom has one more bond in the ring
            h = next((v - used for v in _VALENCE[s] if v >= used), 0)
        if h:
            out["H"] += h
    return dict(out), charge


# ------------------------------------------------------------------ check digits

def cas_ok(cas: str) -> bool:
    """The last digit of a CAS number is the sum of the others, each times its place from the right, modulo 10."""
    d = cas.replace("-", "")
    return bool(CAS.fullmatch(cas)) and sum(k * int(x) for k, x in enumerate(reversed(d[:-1]), 1)) % 10 == int(d[-1])


def clp_ok(index: str) -> bool:
    """The last digit of an index number of Annex VI is the sum of the others, each times its place from the left,
    modulo 11, as in an ISBN. X is 10."""
    d = [10 if x == "X" else int(x) for x in index.replace("-", "")] if CLP.fullmatch(index) else []
    return bool(d) and sum(k * x for k, x in enumerate(d[:-1], 1)) % 11 == d[-1]


# ------------------------------------------------------------------ the files

def _plain(node, path, say):
    """The value of a YAML node; a key that stands twice in a mapping is a fault."""
    for n in _nodes(node):
        if isinstance(n, yaml.MappingNode):
            seen = set()
            for k, _ in n.value:
                if k.value in seen:
                    say(path, k.start_mark.line + 1, f"the field {k.value} stands twice")
                seen.add(k.value)
    loader = yaml.SafeLoader("")
    try:
        return loader.construct_document(node)
    finally:
        loader.dispose()


def _nodes(node):
    yield node
    if isinstance(node, yaml.MappingNode):
        for k, v in node.value:
            yield k
            yield from _nodes(v)
    elif isinstance(node, yaml.SequenceNode):
        for v in node.value:
            yield from _nodes(v)


def load(root: str, say=lambda path, line, msg: None) -> list[Substance]:
    """The records of the handbook in the order of the files. `say(path, line, message)` takes each fault of form;
    a record with no usable id is left out."""
    out: list[Substance] = []
    for path in registry.files(root, "substances"):
        name = os.path.basename(path)[:-5]
        if path == "substances.yaml" or not re.fullmatch("[a-z]", name):
            say(path, 0, "a file of substances has one letter as its name, as substances/a.yaml")
        try:
            with open(os.path.join(root, path), encoding="utf-8") as f:
                node = yaml.compose(f, Loader=yaml.SafeLoader)
        except yaml.YAMLError as e:
            mark = getattr(e, "problem_mark", None)
            say(path, mark.line + 1 if mark else 0, f"it is no YAML: {getattr(e, 'problem', None) or e}")
            continue
        if not isinstance(node, yaml.SequenceNode):
            say(path, 1, "a file of substances is a list of records")
            continue
        before = ""
        for item in node.value:
            line = item.start_mark.line + 1
            try:
                data = _plain(item, path, say)
            except (yaml.YAMLError, ValueError) as e:
                say(path, line, f"the record does not read: {e}")
                continue
            i = data.get("id") if isinstance(data, dict) else None
            if not isinstance(i, str) or not ID.fullmatch(i):
                say(path, line, "a record starts with its id, in small letters, digits and hyphens, as copper-ii-oxide")
                continue
            s = Substance(i, path, line, data, {k.value: k.start_mark.line + 1 for k, _ in item.value})
            if i[0] != name and re.fullmatch("[a-z]", name):
                say(path, line, f"{i} belongs in substances/{i[0]}.yaml")
            elif i < before:
                say(path, line, f"{i} stands after {before}; the records are in the order of their ids")
            before = max(before, i)
            out.append(s)
    return out


# ------------------------------------------------------------------ the checks

def check(root: str, diags) -> list[Substance]:
    """D001 to D008 on the files of the handbook `root`; the records. A handbook with no records has no faults."""
    def form(path, line, msg, hint=""):
        diags.fault(path, line, 1, "D001", msg, hint)

    out = load(root, form)
    elements = _elements(root, diags)
    codes = _volumes(root)
    restricted = _restricted(root)
    for s in out:
        _form(s, form, codes)
        _structure(s, diags)
        _hazards(s, diags)
        _restriction(s, restricted, diags)
        _names(s, elements, diags)
        if s["kind"] in NEED_COD and s["cod"] is None:
            diags.fault(s.path, s.line, 1, "D007", f"{s.id} is of the kind {s['kind']} and has no `cod`",
                        "the InChI does not tell two solids of the same formula apart; give the number of a crystal "
                        "structure in the Crystallography Open Database")
    _keys(out, diags)
    return out


def _texts(x) -> bool:
    return isinstance(x, list) and bool(x) and all(isinstance(t, str) and t.strip() for t in x)


def _form(s: Substance, form, codes: set[str]) -> None:
    def say(key, msg, hint=""):
        form(s.path, s.at(key), f"{s.id}: {msg}", hint)

    for k in REQUIRED:
        if s[k] is None:
            say(k, f"the field {k} is missing")
    for k in s.data:
        if k not in REQUIRED + OPTIONAL:
            say(k, f"no field has the name {k}")
    for k, allowed in (("kind", KINDS), ("state", STATES), ("kit", (*KITS, "none"))):
        if s[k] is not None and s[k] not in allowed:
            say(k, f"{k} is one of {', '.join(allowed)}, not {s[k]}")
    for k in ("formula", "smiles", "inchikey", "cas", "home", "note"):
        if k in s.data and not (isinstance(s[k], str) and s[k].strip()):
            say(k, f"{k} is a text", "put it between quotes")
    if s["molar_mass"] is not None and s["molar_mass"] != ("varies" if s["kind"] == "polymer" else "computed"):
        say("molar_mass", "molar_mass is `computed`, and `varies` for a polymer: a number has no place in a record")
    if s["cod"] is not None and not (isinstance(s["cod"], int) and 1000000 <= s["cod"] <= 9999999):
        say("cod", "cod is a number of seven digits")
    if s["restricted"] not in (None, True):
        say("restricted", "restricted is `true`, or the field is absent")
    if isinstance(s["home"], str) and (not HOME.fullmatch(s["home"]) or codes and s["home"] not in codes):
        say("home", f"home is the code of a volume of roadmap.yaml, not {s['home']}")
    if s["kind"] in KINDS:
        for k in ("smiles", "inchikey"):
            if s["kind"] == "polymer" and k in s.data:
                say(k, f"a polymer has no {k}")
            if s["kind"] != "polymer" and k not in s.data:
                say("kind", f"the field {k} is missing")
    if s["sources"] is not None:
        if not _texts(s["sources"]):
            say("sources", "sources is a list, as [pubchem:702, wikidata:Q153]")
        else:
            for x in s["sources"]:
                name, _, value = x.partition(":")
                if name not in SOURCES or not re.fullmatch(SOURCES[name], value):
                    say("sources", f"{x} is no source", "write pubchem:702, chebi:16236 or wikidata:Q153")
            if len(s.source_ids) < len(s["sources"]):
                say("sources", "a source stands twice")
    if "differs" in s.data:
        if not s.differs:
            say("differs", "differs has the name of a source and the reason, as {chebi: \"...\"}")
        for k, v in s.differs.items():
            if k not in DIFFERS:
                say("differs", f"differs names one of {', '.join(DIFFERS)}, not {k}")
            elif not (isinstance(v, str) and v.strip()):
                say("differs", f"the difference from {k} needs a reason")


def _structure(s: Substance, diags) -> None:
    """D002: the formula and the SMILES."""
    if not isinstance(s["formula"], str):
        return
    try:
        f = chem.formula(s["formula"])
        if s["kind"] == "polymer":
            return
        atoms, charge = {k: v for k, v in chem.composition(f).items() if v}, chem.charge(f)
    except chem.FormulaError as e:
        diags.fault(s.path, s.at("formula"), 1, "D002", f"{s.id}: the formula {s['formula']} does not parse: {e}")
        return
    if s["kind"] in KINDS and (s["kind"] == "ion") != bool(charge):
        diags.fault(s.path, s.at("formula"), 1, "D002", f"{s.id}: an ion has a charge, and no other kind has one; "
                    f"{s['formula']} is {s['kind']}")
    if not isinstance(s["smiles"], str):
        return
    try:
        found, q = smiles_atoms(s["smiles"])
    except ValueError as e:
        diags.fault(s.path, s.at("smiles"), 1, "D002", f"{s.id}: the SMILES {s['smiles']} does not parse: {e}")
        return
    if found != atoms:
        diags.fault(s.path, s.at("smiles"), 1, "D002", f"{s.id}: the formula {s['formula']} has {_hill(atoms)} and the "
                    f"SMILES {s['smiles']} has {_hill(found)}")
    elif q != charge:
        diags.fault(s.path, s.at("smiles"), 1, "D002", f"{s.id}: the formula {s['formula']} has the charge {charge:+d} "
                    f"and the SMILES {s['smiles']} has {q:+d}")


def _hill(atoms: dict) -> str:
    first = ("C", "H") if "C" in atoms else ()
    return "".join(f"{e}{'' if atoms[e] == 1 else atoms[e]}"
                   for e in [*(x for x in first if x in atoms), *sorted(set(atoms) - set(first))])


def _keys(records: list[Substance], diags) -> None:
    """D003, and D001 for an id that two records have."""
    seen: dict[tuple[str, str], Substance] = {}
    for s in records:
        if isinstance(s["inchikey"], str) and not INCHIKEY.fullmatch(s["inchikey"]):
            diags.fault(s.path, s.at("inchikey"), 1, "D003", f"{s.id}: {s['inchikey']} is no key of a standard InChI",
                        "14 letters, 8 letters with SA, and one letter: LFQSCWFLJHTTHZ-UHFFFAOYSA-N")
        if isinstance(s["cas"], str) and not cas_ok(s["cas"]):
            diags.fault(s.path, s.at("cas"), 1, "D003", f"{s.id}: {s['cas']} is no CAS number: its form or its check "
                        "digit is wrong")
        keys = [("id", s.id), ("cas", s["cas"]), ("cod", s["cod"])]
        # the solids of one element or one formula have the same structure key, and the COD number tells them apart
        shared = [("inchikey", s["inchikey"]), *(("sources", f"{k}:{v}") for k, v in s.source_ids.items()
                                                 if k == "pubchem")]
        keys += [("sources", f"{k}:{v}") for k, v in s.source_ids.items() if k != "pubchem"]
        for k, v in keys + shared:
            if v is None:
                continue
            other = seen.setdefault((k, str(v)), s)
            if other is s or (k, v) in shared and other["cod"] and s["cod"] and other["cod"] != s["cod"]:
                continue
            if k == "id":
                diags.fault(s.path, s.line, 1, "D001", f"two records have the id {s.id}; the other one is at "
                            f"{other.path}:{other.line}")
            else:
                diags.fault(s.path, s.at(k), 1, "D003", f"{s.id} and {other.id} have the same {k} {v}",
                            "one substance has one record; two forms of a solid need a different `cod`")


def _hazards(s: Substance, diags) -> None:
    """D004."""
    def say(msg, hint=""):
        diags.fault(s.path, s.at("ghs"), 1, "D004", f"{s.id}: {msg}", hint)

    g = s["ghs"]
    if g is None:
        return
    if not isinstance(g, dict) or set(g) - set(GHS) or "clp" not in g:
        return say(f"ghs has the fields {', '.join(GHS)}", "ghs: {clp: none, looked: 2026-12-22} when Annex VI has no "
                   "entry")
    day = g.get("looked")
    if type(day) is not datetime.date or day > datetime.date.today():
        say("`looked` is the day when somebody read the entry, as 2026-12-22")
    codes, pics, signal = g.get("statements"), g.get("pictograms"), g.get("signal")
    if g["clp"] == "none":
        if codes or pics or signal:
            say("a hazard statement needs its source: `clp` is none and the record has statements",
                "give the index number of the entry in Annex VI of the CLP Regulation")
        return
    if not isinstance(g["clp"], str) or not clp_ok(g["clp"]):
        return say(f"{g['clp']} is no index number of Annex VI: its form or its check digit is wrong")
    if not _texts(codes):
        return say("the entry has a list of statements")
    if wrong := [x for x in codes if x not in STATEMENTS]:
        return say(f"no hazard statement has the code {', '.join(wrong)}")
    if codes != sorted(set(codes), key=lambda x: (x.startswith("EUH"), x)):
        say("the statements stand in the order of their codes, each one once, and EUH after H")
    if pics is None or not isinstance(pics, list) or [x for x in pics if x not in PICTOGRAMS]:
        return say(f"pictograms is a list with {', '.join(PICTOGRAMS)}, or an empty one")
    if "clp" in s.differs:          # the entry itself has an error in print, and the record gives it as it is printed
        return
    base = {x[:4] for x in codes if x.startswith("H")}
    for p in pics:
        if p != "GHS04" and not base & set(PICTOGRAMS[p].split()):
            say(f"the pictogram {p} has no statement in the record that asks for it")
    for h in sorted(base):
        want = [p for p, x in PICTOGRAMS.items() if h in x.split()]
        if want and not any(p in pics or set(TAKES_PLACE.get(p, ())) & set(pics) for p in want):
            say(f"the statement {h} asks for the pictogram {' or '.join(want)}")
    words = {"danger"} if base & DANGER else {"danger", "warning"} if base & EITHER else {"warning"}
    if not base - NO_WORD:
        words = {None}
    if signal not in words:
        say(f"the signal word for these statements is {' or '.join(str(w or 'absent') for w in sorted(words, key=str))}"
            f", not {signal or 'absent'}")


def _restricted(root: str) -> list[tuple[str, str]]:
    """The words of style/restricted.yaml, the list of the hazard policy: (class, word), in small letters."""
    path = os.path.join(root, "style", "restricted.yaml")
    if not os.path.isfile(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            d = yaml.safe_load(f)
    except yaml.YAMLError:
        return []           # the check of the safety rules gives the fault
    out = []
    for name, x in (d.items() if isinstance(d, dict) else ()):
        words = x.get("words") if isinstance(x, dict) else None
        for ws in (words.values() if isinstance(words, dict) else ()):
            out += [(str(name), str(w).lower()) for w in (ws if isinstance(ws, list) else [])]
    return out


def _restriction(s: Substance, words: list[tuple[str, str]], diags) -> None:
    """D005."""
    if s["restricted"] is True:
        if s["kit"] != "none":
            diags.fault(s.path, s.at("kit"), 1, "D005", f"{s.id} is restricted, and its kit is {s['kit']}",
                        "a restricted substance has `kit: none`")
        return
    names = {str(n).lower() for v in s.names.values() for n in (v if isinstance(v, list) else [v])}
    for name, w in words:
        if w in names:
            diags.fault(s.path, s.line, 1, "D005", f"{s.id} is on the restricted list ({name}: {w}) and has no mark",
                        "add `restricted: true` and `kit: none`; docs/plan/52-hazard-policy.md of the handbook has the "
                        "rules")
            return


def _names(s: Substance, elements: dict[str, dict], diags) -> None:
    """D006."""
    def say(msg, hint=""):
        diags.fault(s.path, s.at("names"), 1, "D006", f"{s.id}: {msg}", hint)

    if s["names"] is None:
        return
    n = s.names
    if not n or set(n) - set(NAMES):
        return say(f"names has the fields {', '.join(NAMES)}")
    for k in ("en", "vi"):
        if not (isinstance(n.get(k), str) and n[k].strip()):
            say(f"names.{k} is missing")
    if "iupac" in n and not (isinstance(n["iupac"], str) and n["iupac"].strip()):
        say("names.iupac is a text")
    for k in ("common", "vi_old"):
        if k in n and not _texts(n[k]):
            say(f"names.{k} is a list of names")
    if not (isinstance(n.get("vi"), str) and isinstance(n.get("en"), str)) or not elements:
        return
    try:
        atoms = [a for a, v in chem.composition(s["formula"]).items() if v] if isinstance(s["formula"], str) else []
    except chem.FormulaError:
        return
    if len(atoms) == 1 and s["kind"] != "ion" and atoms[0] in elements:
        e = elements[atoms[0]]
        if n["en"] == e["name_en"] and n["vi"] != e["name_vi_element"]:
            say(f"the Vietnamese name of the element is {e['name_vi_element']}, not {n['vi']}")
        return
    for e in elements.values():
        own = str(e["name_vi_element"])
        if own != e["name_en"] and re.search(rf"(?<!\w){re.escape(own)}(?!\w)", n["vi"], re.I):
            say(f"{n['vi']} has the name of the element, {own}; the name of a compound or an ion has "
                f"{e['name_vi_compound']}", "docs/languages.md of the handbook, section 5")


def _elements(root: str, diags) -> dict[str, dict]:
    """elements.yaml by symbol, and D008."""
    path = "elements.yaml"
    full = os.path.join(root, path)
    if not os.path.isfile(full):
        return {}
    try:
        with open(full, encoding="utf-8") as f:
            node = yaml.compose(f, Loader=yaml.SafeLoader)
        rows = [(x.start_mark.line + 1, _plain(x, path, lambda *a: None)) for x in node.value]
        table = {str(e["symbol"]): (line, e) for line, e in rows}
        keys = ("name_en", "name_vi_element", "name_vi_compound")
        names = {k: {f: e[f] for f in keys} for k, (_, e) in table.items()}
    except (yaml.YAMLError, AttributeError, KeyError, TypeError, ValueError) as e:
        diags.fault(path, 0, 1, "D008", f"elements.yaml is no list of elements: {type(e).__name__}: {e}")
        return {}
    if len(rows) != len(chem.ELEMENTS):
        diags.fault(path, 0, 1, "D008", f"elements.yaml has {len(rows)} elements, not {len(chem.ELEMENTS)}")
    for k, (line, e) in enumerate(rows, 1):
        sym = str(e["symbol"])
        if sym not in chem.NUMBER or e.get("number") != chem.NUMBER[sym] or k != e["number"]:
            diags.fault(path, line, 1, "D008", f"the element {k} is {chem.ELEMENTS[k - 1] if k <= 118 else 'none'}, "
                        f"not {sym} with the number {e.get('number')}")
            continue
        if e["name_en"] != chem.NAMES[sym]:
            diags.fault(path, line, 1, "D008", f"the name of {sym} is {chem.NAMES[sym]}, not {e['name_en']}")
        w = e.get("weight") if isinstance(e.get("weight"), dict) else {}
        mine = chem._WEIGHTS.get(sym)
        have, want = w.get("abridged"), str(mine.abridged) if mine else None
        if have != want:
            diags.fault(path, line, 1, "D008", f"the abridged atomic weight of {sym} is {want}, not {have}",
                        "chb/chem/atomic_weights.txt has the table of the IUPAC that chb computes with")
    return names


def _volumes(root: str) -> set[str]:
    """The codes of roadmap.yaml, by its lines: the file is long and this check needs only the codes."""
    try:
        with open(os.path.join(root, "roadmap.yaml"), encoding="utf-8") as f:
            return set(re.findall(r"^\s*- code: ([A-Z]\d+)\s*$", f.read(), re.M))
    except OSError:
        return set()


# ------------------------------------------------------------------ the command

def add_parser(sub, common) -> None:
    p = sub.add_parser("substances", parents=[common], help="check the substance records, compute their structures "
                       "again, and compare them with their public records")
    p.add_argument("--verify", action="store_true", help="compute the formula, the molar mass and the InChIKey of each "
                   "structure again with RDKit (uv sync --extra structures)")
    p.add_argument("--inchi", default="", metavar="FILE", help="with --verify: the program inchi-1 of the pinned "
                   "version of InChI (without it, the version inside RDKit)")
    p.add_argument("--opsin", default="", metavar="JAR", help="with --verify: read each systematic name with this jar "
                   "of OPSIN")
    p.add_argument("--compare", nargs="?", const="all", default="", metavar="SOURCES", help="compare each record with "
                   "its public records over the network: all, or a list of pubchem, chebi, wikidata, cod and clp")
    p.add_argument("--clp", default="", metavar="FILE", help="with --compare: the HTML of the consolidated CLP "
                   "Regulation; chb writes the file when it does not exist (28 MB)")
    p.add_argument("--fresh", action="store_true", help="with --compare: ask for each record again, also when an "
                   "earlier run kept it")
    p.add_argument("--only", default="", metavar="IDS", help="verify and compare only these records, as water,ethanol")


def cmd_substances(args) -> int:
    from ..__main__ import find_root
    from ..diag import FAULT, LISTED, Diags
    from . import compare, verify

    diags = Diags()
    records = check(find_root(args.root), diags)
    lines = [f"{len(records)} records"]
    chosen = {x.strip() for x in args.only.split(",") if x.strip()}
    if chosen - {s.id for s in records}:
        print(f"no record has the id {', '.join(sorted(chosen - {s.id for s in records}))}")
        return 2
    some = [s for s in records if not chosen or s.id in chosen]
    wanted = tuple(x.strip() for x in args.compare.split(",") if x.strip() and x.strip() != "all")
    if set(wanted) - {*SOURCES, "cod", "clp"}:
        print("the sources are pubchem, chebi, wikidata, cod and clp")
        return 2
    try:
        if args.verify:
            n, version = verify.verify(some, diags, args.opsin, args.inchi)
            lines.append(f"verified with InChI {version}: " + ", ".join(f"{v} {k}" for k, v in n.items()))
        if args.compare:
            n = compare.compare(some, diags, args.clp, wanted, args.fresh)
            lines.append("compared: " + ", ".join(f"{v} with {k}" for k, v in n.items()))
    except (verify.VerifyError, compare.CompareError) as e:
        print(f"chb substances: {e}")
        return 2
    for d in sorted(diags, key=lambda d: (d.path, d.line, d.code, d.msg)):
        print(d)
    faults, listed = (sum(d.level == x for d in diags) for x in (FAULT, LISTED))
    print("\n".join(lines))
    print(f"{faults} faults, {len(diags) - faults - listed} warnings, {listed} listed")
    return 1 if faults else 0
