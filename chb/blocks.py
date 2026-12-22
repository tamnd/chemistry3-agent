"""The science blocks of the content format, and their checks (K001 to K006 and K010 to K014).

The content format of Chemistry 3.0 (docs/content-format.md of the handbook, section 5) adds these kinds of block to
the kinds of Math 3.0:

    ::: law law:gravitation (Newton's law of gravitation) {evidence=xp:cavendish}
    ::: model mod:point-mass (The point mass)
    ::: derivation der:fall-distance (The distance of a fall)
    ::: estimate est:fall-one-second (A fall of one second)
    ::: experiment xp:cavendish (The Cavendish experiment)
    ::: lab lab:clock (The vitamin C clock) {kind=home kit=kitchen,pharmacy materials="iodine-tincture 10 drops"}
    ::: safety {ghs=GHS07}                             (inside a lab)
    ::: simulation sim:fall (A falling ball) {sim=fall}
    ::: reaction rxn:chlorine-hydrogen (Hydrogen and chlorine)
    ::: mechanism mech:chlorine-chain (The chain) {reaction=rxn:chlorine-hydrogen record=hydrogen-chlorine}
    ::: substance sub:chlorine                         (the record chlorine of substances/)
    ::: misconception mis:heavy-falls-faster (Heavy things fall faster)
    ::: state state:dark-matter (What dark matter is) {date=2026-12}

A law, a model, a derivation, an estimate, an experiment, a lab, a simulation, a reaction, a mechanism and a substance
have a number from the counter of the statements of the chapter (Law 2.1, Example 2.2, Lab 2.3). A misconception, a
safety box and a state have no number. md.py reads the blocks, gives them their numbers and heads, and checks the form
of their attributes (S004). This module has the words of the attributes and the checks that need the whole volume:

- K001: the evidence of a law names an experiment or a lab (`evidence=xp:...` or `evidence=lab:...`, more than one
  with commas) that exists (fault). A law with no evidence is a warning, because the lab may come later.
- K002 (fault): an experiment cites its source, as `[@cavendish1798]`.
- K003 (fault): a simulation names its program with `sim=<name>`, and `sims/<code>/<name>/` has `main.go`, a
  test and a README.md.
- K004 (fault): a misconception refers to a section or a lab, where the text settles it.
- K005 (fault): a state is in a research volume, has `date=YYYY-MM` (or a full date), and cites its sources.
- K006 (fault; a warning for a name that is not in the registry yet, md.PLANNED_MOVING_IS_FAULT):
  `interactive=<name>` on a figure or a simulation names a moving figure of the registry
  (site/figures/<name>/ in chb, or interactive/<name>/ of the handbook). md.py checks it where it reads the block,
  and check.py checks the folders of interactive/ (chb/interactive.py).
- K010 (fault): a reaction has an equation with an arrow, as `$$\\ce{H2 + Cl2 -> 2HCl}$$`.
- K011 (fault): each species of a reaction has a record in substances/ of the handbook with its atoms and its charge,
  or `intermediates="Cl, H"` names it. A species of this list is in an equation of the reaction. A \\text{...} name, a
  general symbol such as R, an electron, a photon and an energy need no record. A handbook with no substances/ gives
  one warning for each volume that has a reaction.
- K012 (fault): a mechanism has steps, which are the states of the record that `record=<id>` names in mechanisms/, or
  the equations in its text, or both, one after the other. Its steps, each one taken as often as needed, add up to an
  equation of its reaction. No sum is made when the atoms of a species are not known, or when the reaction is in
  another volume.
- K013 (fault): a mechanism cites the evidence for it, or refers to an experiment or a lab: the arrows are a model.
- K014 (fault): a substance has a record in substances/, by the name in its label or by `record=<id>`.
"""

from __future__ import annotations

import glob
import os
import re
from dataclasses import dataclass, field

from . import mechanism
from .chem import balance, formula, steps
from .diag import Diags

SCIENCE = ("law", "model", "derivation", "estimate", "experiment", "lab", "safety", "simulation", "misconception",
           "state", "reaction", "mechanism", "substance")
LAB_KINDS = ("activity", "home", "supervised", "data", "reproduction")
WITH_DATA = ("supervised", "data")  # the labs that name their data set: a reader with no laboratory analyses the data
# the kits of docs/plan/41-experiments.md, each with the lowest level that may use it
KIT_LEVEL = {"kitchen": "elementary", "pharmacy": "middle", "measuring": "middle", "light": "high", "electric": "high",
             "models": "middle"}
KITS = tuple(KIT_LEVEL)
YES = ("true", "yes")
NO = ("false", "no")
EVIDENCE = ("xp", "lab")            # the prefixes that the evidence of a law may name
STATES_OF_MATTER = ("solid", "liquid", "gas", "aqueous")
SIGNALS = ("danger", "warning")     # the signal words of the GHS
SETTLED_BY = ("sec", "lab")         # the prefixes that a misconception refers to
STATE_LEVELS = ("research",)
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_DATE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?$")


def kits(attrs: dict) -> list[str]:
    """The kits of a lab: `kit=kitchen,pharmacy` gives kitchen and pharmacy."""
    return [k.strip() for k in attrs.get("kit", "").split(",") if k.strip()]


def record_of(label: str, attrs: dict) -> str:
    """The id of the record of a substance: `record=`, or the name in the label sub:sodium-chloride."""
    return attrs.get("record") or label.partition(":")[2]


def molar_mass(text: str) -> str:
    """The molar mass of a formula in g/mol, with the decimals of the abridged atomic weights, or "" for none."""
    try:
        return str(formula.molar_mass(text))
    except formula.FormulaError:
        return ""


@dataclass
class Block:
    """A science block, where the text has it, with what the checks need."""
    kind: str
    label: str
    attrs: dict
    path: str
    line: int
    refs: set[str] = field(default_factory=set)    # the labels that its text refers to
    cites: set[str] = field(default_factory=set)   # the keys of the works that it cites
    parent: str = ""                                # the kind of the block it is in, for a safety box
    src: list[str] = field(default_factory=list)   # the source lines of its body, not those of the inner blocks
    lang: str = "en"                                # the language of its text
    inner: list[Block] = field(default_factory=list)   # the science blocks in it, as the safety block of a lab


def moving_figures(root: str | None = None) -> set[str]:
    """The names of the moving figures that a figure or a simulation may show with interactive=<name>: the folders
    of site/figures/ in chb and of interactive/ in the handbook at root (chb/interactive.py)."""
    from . import interactive

    return set(interactive.names(root))


def sim_dir(root: str, code: str, name: str) -> str:
    return os.path.join(root, "sims", code, name)


def check_volume(book, v, conv, diags: Diags):
    """K001 to K005 and K010 to K014 for the volume v, from what the converter read."""
    labels = book.state.labels
    chem = _Chemistry(book.root, conv.blocks, diags)
    for b in conv.blocks:
        what = f"the {b.kind} {b.label}" if b.label else f"a {b.kind} with no label"
        if b.kind == "law":
            ev = [x.strip() for x in b.attrs.get("evidence", "").split(",") if x.strip()]
            if not ev:
                diags.warn(b.path, b.line, 1, "K001", f"{what} names no evidence",
                           "add {evidence=xp:...} or {evidence=lab:...}: the experiment or the lab that tests it")
            for e in ev:
                if e.split(":")[0] not in EVIDENCE:
                    diags.fault(b.path, b.line, 1, "K001", f"the evidence {e} of {what} is not an experiment or a "
                                "lab", "name a label xp:... or lab:...")
                elif e not in labels:
                    diags.fault(b.path, b.line, 1, "K001", f"the evidence {e} of {what} names no label")
        elif b.kind == "experiment" and not b.cites:
            diags.fault(b.path, b.line, 1, "K002", f"{what} cites no source",
                        "cite the paper or the book of the experiment, as [@cavendish1798]")
        elif b.kind == "simulation":
            name = b.attrs.get("sim", "")
            d = sim_dir(book.root, v.code, name)
            if name and not os.path.exists(os.path.join(d, "main.go")):
                diags.fault(b.path, b.line, 1, "K003", f"the program sims/{v.code}/{name}/main.go of {what} "
                            "does not exist")
            elif name and not glob.glob(os.path.join(d, "*_test.go")):
                diags.fault(b.path, b.line, 1, "K003", f"the program sims/{v.code}/{name}/ of {what} has no test",
                            "add a file *_test.go that checks what the text says it shows")
            elif name and not os.path.exists(os.path.join(d, "README.md")):
                diags.fault(b.path, b.line, 1, "K003", f"the program sims/{v.code}/{name}/ of {what} has no README.md",
                            "say in a few lines what the program computes and how to run it")
        elif b.kind == "reaction":
            chem.reaction(b, what)
        elif b.kind == "mechanism":
            chem.mechanism(b, what)
        elif b.kind == "substance":
            chem.substance(b, what)
        elif b.kind == "misconception":
            if not any(r.split(":")[0] in SETTLED_BY for r in b.refs):
                diags.fault(b.path, b.line, 1, "K004", f"{what} refers to no section and no lab",
                            "refer to the section or the lab that settles it, as @sec:... or @lab:...")
        elif b.kind == "state":
            if v.level not in STATE_LEVELS:
                diags.fault(b.path, b.line, 1, "K005", f"{what} is in a {v.level} volume; a state is only for "
                            "research volumes")
            date = b.attrs.get("date", "")
            if not _DATE.match(date):
                diags.fault(b.path, b.line, 1, "K005", f"{what} has no date" if not date else
                            f"the date {date} of {what} is not YYYY-MM or YYYY-MM-DD",
                            "give the month when the text was true, as {date=2026-12}")
            if not b.cites:
                diags.fault(b.path, b.line, 1, "K005", f"{what} cites no source",
                            "cite the papers that give the state, as [@key]")


class _Chemistry:
    """K010 to K014: the reactions, mechanisms and substances of a volume."""

    def __init__(self, root: str, found: list[Block], diags: Diags):
        self.root, self.diags = root, diags
        self.reactions = {b.label: b for b in found if b.kind == "reaction" and b.label}
        self.records: steps.Records | None = None
        self.told = False           # whether the volume has the warning of a handbook with no records

    def substances(self) -> steps.Records:
        if self.records is None:
            self.records = steps.Records(self.root)
        return self.records

    def fault(self, b: Block, code: str, msg: str, hint: str = ""):
        self.diags.fault(b.path, b.line, 1, code, msg, hint)

    def reaction(self, b: Block, what: str):
        equations = _equations(b)
        if not equations:
            return self.fault(b, "K010", f"{what} has no equation", "write it as $$\\ce{H2(g) + Cl2(g) -> 2HCl(g)}$$")
        if not self.substances().items:
            if not self.told:
                self.told = True
                self.diags.warn(b.path, b.line, 1, "K011", "the handbook has no records in substances/, so nothing "
                                "says which species of the reactions are substances")
            return
        species = {x.source: x for e in equations for side in _all_sides(e) for x in side if steps.specific(x)}
        short = set()
        for text in filter(None, (t.strip() for t in b.attrs.get("intermediates", "").split(","))):
            try:
                x = formula.formula(text)
                k = steps.key(x)
            except (formula.FormulaError, steps.Unknown):
                self.fault(b, "K011", f"the intermediate {text} of {what} is no formula",
                           'as {intermediates="Cl, CH3+"}')
                continue
            if k not in {steps.key(y) for y in species.values()}:
                self.fault(b, "K011", f"the intermediate {text} is in no equation of {what}",
                           "an intermediate that only the mechanism has needs no word here")
            short.add(k)
        missing = {}
        for x in species.values():
            k = steps.key(x)
            if k not in short and not self.substances().of(x):
                missing.setdefault(k, x.source)
        if missing:
            self.fault(b, "K011", f"no record of substances/ has the atoms and the charge of "
                       f"{', '.join(missing.values())} in {what}", "add the record, or name a species that "
                       "lives only for a short time in intermediates=")

    def mechanism(self, b: Block, what: str):
        if not b.cites and not any(r.split(":")[0] in EVIDENCE for r in b.refs):
            self.fault(b, "K013", f"{what} cites no evidence", "cite the work with the experiments that support it, as "
                       "[@rodebush1933], or refer to an experiment or a lab, as @xp:... or @lab:...")
        parts: list[tuple[steps.Change, bool]] = []
        known = True
        if name := b.attrs.get("record", ""):
            path = os.path.join(self.root, "mechanisms", f"{name}.yaml")
            if not SLUG.match(name) or not os.path.isfile(path):
                return self.fault(b, "K012", f"the record mechanisms/{name}.yaml of {what} does not exist")
            try:
                parts += steps.record_changes(mechanism.load(path))
            except ValueError:
                return              # M002 has the faults of the record
        for e in _equations(b):
            try:
                parts += steps.changes(e)
            except steps.Unknown:
                known = False
        if known and not parts:
            return self.fault(b, "K012", f"{what} has no steps",
                              "write each step as an equation, or name a record of mechanisms/ with record=")
        whole = self.reactions.get(b.attrs.get("reaction", ""))
        if whole is None or not known or len(parts) > steps.MOST_STEPS:
            return
        try:
            want = [c for e in _equations(whole) for c, _ in steps.changes(e)]
        except steps.Unknown:
            return
        names = {steps.key(x): x.source for e in (*_equations(b), *_equations(whole)) for side in _all_sides(e)
                 for x in side if x.known}
        if want and not steps.adds_up(parts, want):
            self.fault(b, "K012", f"the steps of {what} do not add up to {whole.label}: taken once each, they give "
                       f"{steps.total(parts, names)}", "a step is missing or wrong, or the equation of the "
                       "reaction has ions that take no part; give the reaction the ionic equation too")

    def substance(self, b: Block, what: str):
        name = record_of(b.label, b.attrs)
        if not name:
            self.fault(b, "K014", f"{what} names no record", "as ::: substance sub:chlorine, or with record=chlorine")
        elif name not in self.substances().items:
            self.fault(b, "K014", f"substances/ has no record {name} for {what}",
                       "add the record, or name another one with record=")


def _equations(b: Block) -> list[formula.Expr]:
    """The equations with an arrow in the text of a block. Q001 has the faults of those that do not read."""
    out = []
    for use in formula.uses("\n".join(b.src)):
        try:
            e = formula.parse(use.source or "")
        except formula.FormulaError:
            continue
        if any(a.kind != "<->" for a in e.arrows):
            out.append(e)
    return out


def _all_sides(e: formula.Expr) -> list[list[formula.Species]]:
    return [side for k in range(len(e.arrows)) for side in balance._sides(e, k)]
