r"""The thermodynamic tables of the handbook, and the values of a reaction from them: ΔH°, ΔS°, ΔG° and K
(docs/plan/44-numbers-and-data.md of the handbook).

Each file thermo/<name>.yaml is one table, from one source:

    name: CODATA key values for thermodynamics
    source: Cox, J. D., Wagman, D. D., and Medvedev, V. A., ...
    url: https://...
    version: "1989"
    looked: 2026-12-22
    temperature: 298.15
    pressure: 1 bar
    species:
      N2(g): {dfH: 0, S: 191.609 ± 0.004}
      C(cr, \text{graphite}): {dfH: 0, S: 5.74 ± 0.10}

A species is a formula with its state, as in `\ce{}`. `dfH` and `dfG` are the standard enthalpy and Gibbs energy of
formation in kJ/mol, `S` is the standard entropy and `Cp` the standard heat capacity in J/(mol K). A value is the one
of the source, with its uncertainty after ± when the source gives one; 0 is exact. A volume takes one table, so
no sum mixes two sources: the one table of the handbook, or the one that `thermo: <name>` in volume.yaml names.

An `example` or an `estimate` block uses the table through the standard symbols (examples.py reads them):

- $\Delta_\mathrm{r} H^\circ$, $\Delta_\mathrm{r} S^\circ$, $\Delta_\mathrm{r} G^\circ$ and
  $\Delta_\mathrm{r} C_p^\circ$ of the reaction: the last equation `\ce{... -> ...}` before the value in the block,
  or the first one after it. The index r can be missing, or it can name a process, as vap. A number as an index of
  the letter, $\Delta_\mathrm{r} H_2^\circ$, takes the second equation of the block;
- $K$, $K^\circ$, $\ln K$ and $\log_{10} K$ of the reaction, in a block with one of the symbols above, or with
  `assume=`; $K^\circ$ in each block. A K with another index, as K_\mathrm{a} or K_1, is a symbol like the others;
- $\Delta_\mathrm{f} H^\circ(\ce{NH3(g)})$, $\Delta_\mathrm{f} G^\circ(\ce{NH3(g)})$, $S^\circ(\ce{NH3(g)})$ and
  $C_p^\circ(\ce{NH3(g)})$: the values of the table.

The circle (or \ominus) is the mark of a value from the table. $\Delta H$ with no circle is a symbol like the others,
with the value that the block gives.

The temperature of a value is its argument, $\Delta_\mathrm{r} H^\circ(\qty{700}{K})$ or $(T_1)$; else the value of T
in the block before it (or after it, when its formula has T); else the temperature of the table. More than 0.5 K away
from the table, the block states its assumption, and the book prints it:

- `{assume="constant-H-S"}`: ΔH° and ΔS° do not change with the temperature;
- `{assume="constant-Cp"}`: the heat capacities do not change with the temperature, so
  ΔH°(T) = ΔH° + ΔCp (T - T0) and ΔS°(T) = ΔS° + ΔCp ln(T/T0).

ΔG° is ΔH° - T ΔS°. When a species has no dfH or S, it is the sum of dfG, at the temperature of the table only.
K is exp(-ΔG°/(R T)). The uncertainty of a sum is the root of the sum of the squares, as if the values of the table
did not depend on each other. It holds the uncertainties of dfH, dfG and S, not those of Cp or of the assumption.

chb does not see a change of phase between the two temperatures, and it does not check a value of the prose, of a
table or of a figure.
"""

from __future__ import annotations

import math
import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from fractions import Fraction

from . import dims, registry
from . import yamls as yaml
from .chem import formula as chem
from .content import Volume
from .diag import Diags

R = 8.314462618153240            # J/(mol K), exact: k times N_A of the SI
NEAR = 0.5                       # K: 298 K is the temperature of a table for 298.15 K
ASSUME = ("constant-H-S", "constant-Cp")
QUANTITIES = {"dfH": 1000.0, "dfG": 1000.0, "S": 1.0, "Cp": 1.0}       # the field, and its unit in SI units
UNITS = {"dfH": "kJ/mol", "dfG": "kJ/mol", "S": "J/(mol K)", "Cp": "J/(mol K)"}
FIELDS = ("name", "source", "version", "looked", "temperature", "pressure", "species")
OPTIONAL = ("url", "note")
SPECIES_OPTIONAL = ("page", "note")
HINT = "each file of thermo/ is one table, with " + ", ".join(FIELDS)


@dataclass(frozen=True)
class Value:
    """A value of a table in SI units, with its uncertainty (None: the source gives none) and half of its last
    digit."""
    text: str
    val: float
    unc: float | None
    half: float


@dataclass
class Entry:
    key: str                     # as the file writes it: NH3(g)
    species: chem.Species
    line: int
    values: dict[str, Value] = field(default_factory=dict)


@dataclass
class Table:
    rel: str                     # thermo/codata.yaml
    name: str = ""
    source: str = ""
    version: str = ""
    temperature: float = 298.15
    entries: dict[tuple[str, str, str], Entry] = field(default_factory=dict)

    @property
    def key(self) -> str:
        """The name of the file with no ending, which `thermo:` in volume.yaml takes."""
        return os.path.basename(self.rel).removesuffix(".yaml")

    def find(self, sp: chem.Species) -> Entry:
        """The entry of a species. A Missing says what the table has in its place."""
        body, state, form = identity(sp)
        name = str(replace(sp, factor=""))
        if not state:
            raise Missing(f"{name} has no state in the equation, so chb cannot find it in {self.rel}")
        same = [e for (b, s, _), e in self.entries.items() if (b, s) == (body, state)]
        for e in same:
            if identity(e.species)[2] == form:
                return e
        if len(same) == 1 and not form:
            return same[0]
        others = [e.key for (b, _, _), e in self.entries.items() if b == body]
        if len(same) > 1 and not form:
            raise Missing(f"{name} is more than one species of {self.rel}: {' or '.join(others)}")
        raise Missing(f"{name} is not in {self.rel}" + (f", which has {', '.join(others)}" if others else ""))


class Missing(Exception):
    """Why chb cannot compute a value from the table."""


def identity(sp: chem.Species) -> tuple[str, str, str]:
    r"""What makes two species one entry: the formula, the state and the form. The states s and cr are one: C(s,
    \text{graphite}) is C(cr, \text{graphite})."""
    body = replace(sp, coefficient=chem.ONE, factor="", state="", form="", mark="").tex()
    form = " ".join(re.sub(r"\\text\s*|[{}]", "", sp.form).split())
    return body, "cr" if sp.state == "s" else sp.state, form


_VALUE = re.compile(r"^\s*([+\-−]?)(\d+(?:\.\d+)?)(?:\s*(?:±|\+/-)\s*(\d+(?:\.\d+)?))?\s*$")


def value(text: str, unit: float = 1.0) -> Value:
    """A value as the source writes it: `-45.94 ± 0.35`, `191.609`, or 0, which is exact."""
    m = _VALUE.match(text)
    if not m:
        raise ValueError(f"`{text}` is not a value: write as -45.94 ± 0.35")
    x = float(m.group(2)) * (-1 if m.group(1) in ("-", "−") else 1) * unit
    ulp = 10.0 ** -len(m.group(2).partition(".")[2]) * unit
    if m.group(3):
        return Value(text.strip(), x, float(m.group(3)) * unit, ulp / 2)
    exact = x == 0               # an element, or H+(aq): 0 by definition
    return Value(text.strip(), x, 0.0 if exact else None, 0.0 if exact else ulp / 2)


def load(root: str, diags: Diags | None = None) -> dict[str, Table] | None:
    """The tables of thermo/*.yaml, by the name of the file; None when the handbook has none. The faults of the files
    go to `diags` (N008)."""
    rels = registry.files(root, "thermo")
    if not rels:
        return None
    diags = diags if diags is not None else Diags()
    out = {}
    for rel in rels:
        t = _load_file(root, rel, diags)
        if t is not None:
            out[t.key] = t
    return out


def _load_file(root: str, rel: str, diags: Diags) -> Table | None:
    def bad(line: int, msg: str, hint: str = HINT):
        diags.fault(rel, line, 1, "N008", msg, hint)

    try:
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            node = yaml.compose(f.read())
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        bad((mark.line + 1) if mark else 1, f"{rel} is not YAML: {e}")
        return None
    if not isinstance(node, yaml.MappingNode):
        bad(1, f"{rel} must be a mapping")
        return None

    def pairs(n: yaml.MappingNode) -> dict[str, tuple[int, yaml.Node]]:
        """The text of the keys, as the file writes them: YAML reads 191.60 as 191.6."""
        out: dict[str, tuple[int, yaml.Node]] = {}
        for k, v in n.value:
            line = k.start_mark.line + 1
            if str(k.value) in out:
                bad(line, f"{k.value} is in {rel} twice")
            out[str(k.value)] = (line, v)
        return out

    top = pairs(node)
    text = {k: v.value.strip() for k, (_, v) in top.items() if isinstance(v, yaml.ScalarNode)}
    missing = [f for f in FIELDS if f != "species" and not text.get(f)]
    if missing:
        bad(1, f"{rel} has no {', no '.join(missing)}")
    for k in sorted(set(top) - set(FIELDS) - set(OPTIONAL)):
        bad(top[k][0], f"{rel} has the unknown field {k}", f"the fields are {', '.join(FIELDS + OPTIONAL)}")
    if text.get("looked") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text["looked"]):
        bad(top["looked"][0], f"`looked` of {rel} is not a date", "write the day of the look-up as 2026-12-22")
    if text.get("pressure") and text["pressure"] not in ("1 bar", "100 kPa", "100000 Pa"):
        bad(top["pressure"][0], f"the pressure {text['pressure']} of {rel} is not the standard pressure, 1 bar",
            "take a table for 1 bar; a table for 1 atm has other entropies and Gibbs energies of the gases")
    out = Table(rel, text.get("name", ""), text.get("source", ""), text.get("version", ""))
    if text.get("temperature"):
        try:
            out.temperature = float(text["temperature"])
            if not 0 < out.temperature < 1e4:
                raise ValueError
        except ValueError:
            bad(top["temperature"][0], f"`temperature` of {rel} is not a temperature in kelvins", "write 298.15")
            return None
    line, species = top.get("species", (1, None))
    if not isinstance(species, yaml.MappingNode) or not species.value:
        bad(line, f"{rel} has no species", "write `species:` and then a line for each, as NH3(g): {dfH: -45.94 ± 0.35}")
        return out
    for key, (at, node) in pairs(species).items():
        _entry(out, key, at, node, bad, pairs)
    for e in out.entries.values():
        _agree(out, e, bad)
    return out


def _entry(out: Table, key: str, line: int, node: yaml.Node, bad, pairs) -> None:
    try:
        sp = chem.formula(key)
    except chem.FormulaError as e:
        bad(line, str(e), r"write a species as in \ce{}, with its state: SO4^2-(aq)")
        return
    if not sp.state or not sp.known or sp.particle or sp.coefficient != chem.ONE:
        bad(line, f"{key} is not one species with its state", "write NH3(g), Ag+(aq) or C(cr, \\text{graphite})")
        return
    if identity(sp) in out.entries:
        bad(line, f"{key} is the species of line {out.entries[identity(sp)].line}", "keep one entry for a species")
        return
    e = Entry(key, sp, line)
    fields = pairs(node) if isinstance(node, yaml.MappingNode) else {}
    if not set(fields) & set(QUANTITIES):
        bad(line, f"{key} has no value", f"give {', '.join(f'{q} ({UNITS[q]})' for q in QUANTITIES)}")
        return
    for q, (at, v) in fields.items():
        if q in SPECIES_OPTIONAL:
            continue
        if q not in QUANTITIES:
            bad(at, f"{key} has the unknown field {q}", f"the fields are {', '.join((*QUANTITIES, *SPECIES_OPTIONAL))}")
            continue
        try:
            e.values[q] = value(v.value if isinstance(v, yaml.ScalarNode) else "", QUANTITIES[q])
        except ValueError as err:
            bad(at, f"{q} of {key}: {err}", "write the value of the source, with its uncertainty after ±")
    out.entries[identity(sp)] = e


def _agree(t: Table, e: Entry, bad) -> None:
    """dfG of an entry is dfH - T times the entropy of formation, when the table has the entropies of the elements: a
    wrong digit in one of the three shows. The two differ by the uncertainties and by 1 kJ/mol at most, because a
    source can fit dfG to other measurements than dfH."""
    if not {"dfH", "dfG", "S"} <= set(e.values):
        return
    refs = {}                    # the entry of each element in its reference state, with the atoms of its formula
    for x in t.entries.values():
        atoms = x.species.atoms()
        h = x.values.get("dfH")
        if len(atoms) == 1 and not x.species.charge and h and h.val == 0 and h.unc == 0 and "S" in x.values:
            refs[next(iter(atoms))] = (x, next(iter(atoms.values())).number)
    parts = [(1.0, e.values["S"])]
    for el, n in e.species.atoms().items():
        if el not in refs or n.number is None:
            return
        parts.append((-float(n.number / refs[el][1]), refs[el][0].values["S"]))
    z = e.species.charge.number
    if z:                        # the convention for an ion: H+(aq) has the values 0
        if "H" not in refs:
            return
        parts.append((float(z) / 2, refs["H"][0].values["S"]))
    h, g = e.values["dfH"], e.values["dfG"]
    x = h.val - t.temperature * sum(c * s.val for c, s in parts)
    unc = math.sqrt(sum(v.unc**2 for v in (h, g) if v.unc) +
                    sum((t.temperature * c * s.unc)**2 for c, s in parts if s.unc))
    if abs(x - g.val) > unc + 1000:
        bad(e.line, f"dfG of {e.key} is {g.text} kJ/mol, but dfH and the entropies of {t.rel} give {x / 1000:.1f}",
            "compare the three values with the source")


# ------------------------------------------------------------------ a reaction

@dataclass
class Reaction:
    """An equation with its species and their numbers: more than 0 for a product, less for a reactant."""
    source: str
    species: list[tuple[Fraction, chem.Species]] = field(default_factory=list)
    trouble: str = ""            # why chb cannot compute it


def equation(source: str) -> bool:
    r"""Whether a `\ce{}` is an equation of a reaction."""
    try:
        e = chem.parse(source)
    except chem.FormulaError:
        return False
    return bool(e.arrows) and all(a.kind not in ("<->",) for a in e.arrows)


def reaction(source: str) -> Reaction:
    out = Reaction(" ".join(source.split()))
    e = chem.parse(source)
    if len(e.sides) != 2:
        out.trouble = f"the equation {out.source} has more than one arrow"
        return out
    signs = (1, -1) if e.arrows[0].kind == "<-" else (-1, 1)
    total: dict[str, Fraction] = {}
    charge = Fraction(0)
    for sign, side in zip(signs, e.sides, strict=True):
        for sp in side:
            n, z = sp.coefficient.number, sp.charge.number
            if sp.energy or sp.factor == "?" or n is None or z is None or not sp.known:
                out.trouble = f"chb cannot read the amount of {sp} in the equation {out.source}"
                return out
            out.species.append((sign * n, sp))
            charge += sign * n * z
            for el, k in sp.atoms().items():
                if k.number is None:
                    out.trouble = f"chb cannot read the amount of {sp} in the equation {out.source}"
                    return out
                total[el] = total.get(el, Fraction(0)) + sign * n * k.number
    off = [el for el, k in total.items() if k] + (["the charge"] if charge else [])
    if off:
        out.trouble = f"the equation {out.source} does not balance in {', '.join(off)}"
    return out


def total(t: Table, rx: Reaction, q: str) -> tuple[float, float | None]:
    """The sum of a quantity of the table over a reaction, in SI units, with its uncertainty (None when a value of the
    table has none)."""
    if rx.trouble:
        raise Missing(rx.trouble)
    val, var = 0.0, 0.0
    known = True
    for n, sp in rx.species:
        v = _of(t, sp, q)
        val += float(n) * v.val
        if v.unc is None:
            known = False
        else:
            var += (float(n) * v.unc)**2
    return val, math.sqrt(var) if known else None


def _of(t: Table, sp: chem.Species, q: str) -> Value:
    e = t.find(sp)
    if q not in e.values:
        raise Missing(f"{e.key} has no {q} in {t.rel}")
    return e.values[q]


def compute(t: Table, rx: Reaction, what: str, temp: float | None = None,
            assume: str = "") -> tuple[float, float | None]:
    """A value of a reaction at a temperature, in SI units, with its uncertainty: `what` is H, S, G, Cp, K, lnK or
    logK."""
    t0 = t.temperature
    temp = t0 if temp is None else temp
    if temp <= 0:
        raise Missing(f"T = {temp:g} K is not a temperature")
    near = abs(temp - t0) <= NEAR
    if rx.trouble:
        raise Missing(rx.trouble)
    if not near and assume not in ASSUME:
        raise Missing(f"the temperature is {temp:g} K and {t.rel} is for {t0:g} K, and the block does not say what "
                      "it assumes")
    if what == "Cp":
        if not near and assume != "constant-Cp":
            raise Missing(f"the block does not assume that the heat capacities at {temp:g} K are those at {t0:g} K")
        return total(t, rx, "Cp")
    dcp = 0.0 if near or assume != "constant-Cp" else total(t, rx, "Cp")[0]
    if what in ("H", "S"):
        x, u = total(t, rx, "dfH" if what == "H" else "S")
        return x + (dcp * (temp - t0) if what == "H" else dcp * math.log(temp / t0)), u
    try:
        (h, uh), (s, us) = total(t, rx, "dfH"), total(t, rx, "S")
        g = h + dcp * (temp - t0) - temp * (s + dcp * math.log(temp / t0))
        ug = None if uh is None or us is None else math.hypot(uh, temp * us)
    except Missing:
        if not near:
            raise
        try:
            g, ug = total(t, rx, "dfG")
        except Missing:
            g = None
        if g is None:
            raise
    if what == "G":
        return g, ug
    x, ux = -g / (R * temp), None if ug is None else ug / (R * temp)
    if what == "lnK":
        return x, ux
    if what == "logK":
        return x / math.log(10), None if ux is None else ux / math.log(10)
    if abs(x) > 690:
        raise Missing("K is outside the numbers that chb can compute: print \\ln K or \\log_{10} K")
    return math.exp(x), None if ux is None else math.exp(x) * ux


# ------------------------------------------------------------------ the symbols in the mathematics

_DEGREE = {r"\circ", r"\ominus", r"\standardstate", "∘", "°", "⦵"}
_WRAP = re.compile(r"\\(?:mathrm|text|textrm|rm|mathit|mathsf|operatorname)(?![A-Za-z])|\\[,;:! ]|[{}\s]")
_MASKED = re.compile(r"\\(?:qty|unit|const|mathrm|text|textrm|operatorname|ce)(?![A-Za-z])")
_COMMAND = re.compile(r"\\(?:[A-Za-z]+|.)", re.S)
_LOG = re.compile(r"\\(ln|log|lg)(?![A-Za-z])\s*(?:_\s*(?:10|\{\s*10\s*\}))?\s*")
_BIG = r"(?:\\(?:left|right|[bB]igg?[lr]?)\s*)?"
_T = r"T(?:_(?:[0-9a-z]|\{(?:[^{}]|\{[^{}]*\})*\}|\\(?:mathrm|text)\s*\{[^{}]*\}))?"
_AT = re.compile(rf"\s*{_BIG}\(\s*(\\qty\s*\{{[^{{}}]*\}}\s*\{{[^{{}}]*\}}|{_T})\s*{_BIG}\)")
_OF = re.compile(rf"\s*{_BIG}[(\[]\s*(?=\\ce\s*\{{)")
_SHUT = re.compile(rf"\s*{_BIG}[)\]]")
_STANDARD = re.compile(r"\\Delta(?![A-Za-z])[^=]{0,40}?\\(?:circ|ominus|standardstate)(?![A-Za-z])", re.S)
_HAS_T = re.compile(r"(?<![A-Za-z\\])T(?![A-Za-z_^])|(?<=[A-Z])T(?![A-Za-z_^])")


@dataclass
class Found:
    """A symbol of thermodynamics in a formula."""
    start: int
    end: int
    what: str                    # H, S, G, U, Cp, K, lnK or logK
    kind: str                    # reaction, species, or plain for a symbol whose value the block gives
    equation: int = 0            # 2 for the second equation of the block, 0 for the one near the symbol
    at: str = ""                 # the temperature: \qty{700}{K} or T_1, "" for none
    of: str = ""                 # the species of a value of the table: NH3(g)


def _scripts(tex: str, k: int) -> tuple[list[str], list[str], int]:
    """The subscripts and the superscripts at `k`, with no \\mathrm, braces and spaces."""
    subs: list[str] = []
    sups: list[str] = []
    while True:
        j = k + len(tex[k:]) - len(tex[k:].lstrip())
        if tex[j:j + 1] not in ("_", "^") or not tex[j:j + 1]:
            return subs, sups, k
        to = subs if tex[j] == "_" else sups
        j += 1
        j += len(tex[j:]) - len(tex[j:].lstrip())
        if tex[j:j + 1] == "{":
            end = _brace(tex, j)
        elif tex[j:j + 1] == "\\":
            end = _COMMAND.match(tex, j).end()
            if re.fullmatch(r"\\(?:mathrm|text|textrm|mathit|mathsf|operatorname)", tex[j:end]) and \
                    tex[end:].lstrip()[:1] == "{":
                end = _brace(tex, tex.index("{", end))
        else:
            end = j + 1
        if end <= j:
            return subs, sups, k
        to.append(_WRAP.sub("", tex[j:end]))
        k = end


def _brace(tex: str, k: int) -> int:
    """The end of the group in braces at `k`, or -1."""
    depth = 0
    for j in range(k, len(tex)):
        depth += {"{": 1, "}": -1}.get(tex[j], 0)
        if depth == 0:
            return j + 1
    return -1


def _letter(tex: str, k: int, start: int, delta: str | None) -> Found | None:
    """The symbol H, S, G, U, C_p or K at `k`; `delta` is the index of the \\Delta before it (None: no \\Delta)."""
    what = tex[k:k + 1]
    if what not in ("H", "S", "G", "U", "C", "K") or not what:
        return None
    subs, sups, end = _scripts(tex, k + 1)
    if end == k + 1 and tex[end:end + 1].isalpha():
        return None              # HA, SN: other letters
    standard = bool(sups) and sups[0] in _DEGREE
    if sups and (len(sups) > 1 or not standard):
        return None              # S^2
    index = [x for s in subs for x in s.split(",") if x and x != "m"]
    if what == "C":
        if not {"p", "P"} & set(index):
            return None
        what, index = "Cp", [x for x in index if x not in ("p", "P")]
    out = Found(start, end, what, "plain")
    if delta is None and index[:1] == ["r"]:
        delta, index = "r", index[1:]
    if delta is None and what in ("H", "S", "G", "Cp"):
        m = _OF.match(tex, end)
        if standard and m and not index and what in ("S", "Cp"):
            return _species(out, tex, m.end())
        return None              # H and S alone: symbols of the volume
    if what == "K" and (delta is not None or index):
        return None
    if delta == "" and not standard:
        return None              # \Delta H: a change of H, which the reader knows
    number = index[0] if len(index) == 1 else ""
    if index and not re.fullmatch(r"\d|\d{3,4}(?:\.\d+)?K?", number):
        return out               # \Delta_r H_\mathrm{exp}: a value of its own
    if delta == "f":
        m = _OF.match(tex, end)
        if m:
            got = _species(out, tex, m.end())
            return replace(got, kind=got.kind if standard else "plain") if got else out
    if len(number) == 1:
        out.equation = int(number)
    elif number:
        out.at = rf"\qty{{{number.removesuffix('K')}}}{{K}}"
    m = _AT.match(tex, end)
    if m:
        out.at, out.end = m.group(1), m.end()
    if what == "K" or standard and what != "U":
        out.kind = "species" if delta == "f" else "reaction"
    return out


def _species(out: Found, tex: str, k: int) -> Found | None:
    end = _brace(tex, tex.index("{", k))
    m = _SHUT.match(tex, end) if end > 0 else None
    if m is None:
        return None
    out.of, out.end, out.kind = tex[tex.index("{", k) + 1:end - 1].strip(), m.end(), "species"
    return out


def symbols(tex: str) -> list[Found]:
    r"""The symbols of thermodynamics of a formula, from left to right. A bare K is one too: the caller knows whether
    it is the equilibrium constant."""
    out: list[Found] = []
    k = 0
    while k < len(tex):
        got = None
        if tex[k] == "\\":
            if m := _MASKED.match(tex, k):
                k = m.end()      # \mathrm{K} is a kelvin
                while tex[k:].lstrip()[:1] == "{" and (end := _brace(tex, tex.index("{", k))) > 0:
                    k = end
                    if m.group(0) not in (r"\qty",):
                        break
                continue
            if m := _LOG.match(tex, k):
                j = re.compile(rf"({_BIG}\(\s*)?").match(tex, m.end())
                got = _letter(tex, j.end(), k, None)
                shut = _SHUT.match(tex, got.end) if got and j.group(1) else None
                if got is None or got.what != "K" or bool(j.group(1)) != bool(shut):
                    k = m.end()
                    continue
                got.what, got.end = "lnK" if m.group(1) == "ln" else "logK", shut.end() if shut else got.end
            elif re.match(r"\\Delta(?![A-Za-z])", tex[k:]):
                subs, _, end = _scripts(tex, k + 6)
                gap = re.compile(r"(?:\s|\\[,;:!]|\{\})*").match(tex, end).end()
                got = _letter(tex, gap, k, subs[0] if subs else "")
            if got is None:
                k = _COMMAND.match(tex, k).end()
                continue
        elif tex[k] == "_":      # the K of x_K and x_{K} is an index
            j = k + 1 + len(tex[k + 1:]) - len(tex[k + 1:].lstrip())
            k = max(_brace(tex, j), j) if tex[j:j + 1] == "{" else j + (tex[j:j + 1] != "\\")
            continue
        elif tex[k] in "SGHCK":
            got = _letter(tex, k, k, None)
        if got is None:
            k += 1
            continue
        out.append(got)
        k = got.end
    return out


UNIT = {"H": "J/mol", "G": "J/mol", "U": "J/mol", "S": "J/(mol K)", "Cp": "J/(mol K)"}


def units(tex: str) -> str:
    r"""The formula for the units check: \unit{J/mol} in the place of \Delta_\mathrm{r} H^\circ and of the like. The
    reader of dims.py knows a change \Delta H, but not an index of \Delta or the circle of a standard value."""
    out, at = "", 0
    for f in symbols(tex):
        if f.what in UNIT:
            out += tex[at:f.start] + rf" \unit{{{UNIT[f.what]}}} "
        elif "^" in tex[f.start:f.end]:
            out += tex[at:f.start] + (" K " if f.what == "K" else r" \ln K ")
        else:
            continue
        at = f.end
    return out + tex[at:]


# ------------------------------------------------------------------ an example block

@dataclass
class Symbol:
    tex: str                     # as the text writes it
    found: Found
    reaction: Reaction | None = None


_TOKEN = re.compile(r"X_\{\\mathrm\{thermo\}(\d+)\}|X_thermo(\d+)")


class Block:
    r"""The table, the equations and the symbols of one example or estimate block. `rewrite` puts a symbol of its own,
    X_{\mathrm{thermo}3}, in the place of each symbol of thermodynamics, and `value` gives its value."""

    def __init__(self, table: Table | str | None, equations: list[tuple[int, int, str]] | None = None,
                 assume: str = "", texs: list[str] | None = None):
        self.table = table if isinstance(table, Table) else None
        self.why = table if isinstance(table, str) else ""     # why the volume has no table
        self.active = table is not None                        # the handbook has tables
        self.equations = equations or []                       # (line, column, equation), in the order of the text
        self.assume = assume
        self.symbols: dict[str, Symbol] = {}
        self.trouble: list[str] = []                           # why chb could not compute a symbol
        self.statement = ""                                    # the statement that the reader reads
        self._keys: dict[tuple, str] = {}
        self._reactions: dict[str, Reaction] = {}
        self._k = bool(assume) or any(_STANDARD.search(t) for t in texs or [])

    def _equation(self, at: tuple[int, int], n: int) -> str:
        """The equation of a symbol at the line and the column `at`: number `n` of the block, else the last one before
        the symbol, else the first one after it."""
        if n:
            return self.equations[n - 1][2] if n <= len(self.equations) else ""
        before = [x for x in self.equations if x[:2] < at]
        return (before[-1:] or self.equations[:1] or [(0, 0, "")])[0][2]

    def rewrite(self, tex: str, pos: tuple[int, int] = (0, 0)) -> str:
        r"""`tex` with a symbol of the block for each symbol of thermodynamics, and with no equation \ce{}. `pos` is the
        line and the column of its first character."""
        cuts = [(u.start, u.end, r"\qquad ") for u in chem.uses(tex) if u.source and equation(u.source)]
        for f in symbols(tex):
            source = " ".join(tex[f.start:f.end].split())
            if f.what in ("K", "lnK", "logK"):
                if not self.active or not (self._k or "^" in source):
                    continue
            rx = None
            if not self.active:
                f = replace(f, kind="plain")
            if f.kind == "reaction":
                head = tex[:f.start]
                at = (pos[0] + head.count("\n"),
                      len(head.rpartition("\n")[2]) + (0 if "\n" in head else pos[1]))
                eq = self._equation(at, f.equation)
                if eq:
                    rx = self._reactions.get(eq) or self._reactions.setdefault(eq, reaction(eq))
            same = (_WRAP.sub("", source), rx.source if rx else "")
            key = self._keys.setdefault(same, f"X_thermo{len(self._keys) + 1}")
            self.symbols.setdefault(key, Symbol(source, f, rx))
            cuts.append((f.start, f.end, rf" X_{{\mathrm{{thermo}}{key.removeprefix('X_thermo')}}} "))
        out, at = "", 0
        for a, b, new in sorted(cuts):
            out += tex[at:a] + new
            at = b
        return out + tex[at:]

    def restore(self, text: str) -> str:
        """A message, or a side of a formula, with the symbols as the text writes them."""
        return _TOKEN.sub(lambda m: self.symbols[f"X_thermo{m.group(1) or m.group(2)}"].tex
                          if f"X_thermo{m.group(1) or m.group(2)}" in self.symbols else m.group(0), text)

    def plain(self, key: str) -> bool:
        """Whether the value of a symbol comes from the text, and not from the table."""
        return key in self.symbols and self.symbols[key].found.kind == "plain"

    def of_table(self, key: str | None) -> bool:
        return key in self.symbols and not self.plain(key)

    def dim(self, key: str) -> dims.Dim:
        u = UNIT.get(self.symbols[key].found.what)
        return dims.parse_unit(u).dim if u else dims.ONE

    def value(self, key: str, known: Callable[..., float | None]) -> tuple[dims.Q, float | None]:
        """The value of a symbol from the table with its uncertainty, in SI units. `known` gives the value of a symbol
        of the block, as T_1. A value that chb cannot compute is None, and `trouble` says why."""
        s = self.symbols[key]
        try:
            x, u = self._value(s, known)
        except Missing as e:
            if str(e) not in self.trouble:
                self.trouble.append(str(e))
            return dims.Q.of(self.dim(key)), None
        return dims.Q.of(self.dim(key), x), u

    def _value(self, s: Symbol, known) -> tuple[float, float | None]:
        if self.table is None:
            raise Missing(self.why)
        f = s.found
        if f.kind == "species":
            if not f.of:
                raise Missing(f"{s.tex} does not name its species, as \\Delta_\\mathrm{{f}} H^\\circ(\\ce{{NH3(g)}})")
            try:
                sp = chem.formula(f.of)
            except chem.FormulaError as e:
                raise Missing(str(e)) from None
            v = _of(self.table, sp, {"H": "dfH", "G": "dfG"}.get(f.what, f.what))
            return v.val, v.unc
        if s.reaction is None:
            raise Missing(f"the block has no equation number {f.equation}" if f.equation else
                          "the block has no equation of the reaction")
        return compute(self.table, s.reaction, f.what, self.temperature(f, known), self.assume)

    def temperature(self, f: Found, known) -> float | None:
        if f.at.startswith(r"\qty"):
            m = re.fullmatch(r"\\qty\s*\{([^{}]*)\}\s*\{([^{}]*)\}", f.at)
            try:
                u = dims.parse_unit(m.group(2))
                x = dims.parse_number(m.group(1)).value * u.factor + u.offset
            except ValueError as e:
                raise Missing(str(e)) from None
            if u.dim != dims.parse_unit("K").dim:
                raise Missing(f"{f.at} is not a temperature")
            return x
        if f.at:
            x = known(dims.symbol_key(f.at)[0])
            if x is None:
                raise Missing(f"the temperature {f.at} has no value in the block")
            return x
        return known("T", bool(_HAS_T.search(re.sub(r"\\(?:qty|unit|mathrm|text)\s*(?:\{[^{}]*\}\s*)+", " ",
                                                    self.statement))))


def of_volume(root: str, v: Volume, tables: dict[str, Table] | None,
              diags: Diags | None = None) -> Table | str | None:
    """The table of a volume: the one that `thermo:` in volume.yaml names, else the one table of the handbook. A text
    says why there is none, and None is for a handbook with no table."""
    if not tables and tables is not None:
        return "no file of thermo/ gives a table"
    if tables is None:
        return None
    try:
        text = open(os.path.join(root, v.yaml_rel), encoding="utf-8").read()
        y = yaml.safe_load(text) or {}
    except (OSError, yaml.YAMLError):
        return None
    name = y.get("thermo") if isinstance(y, dict) else None
    if name is None:
        if len(tables) == 1:
            return next(iter(tables.values()))
        return f"the handbook has the tables {', '.join(sorted(tables))}, and `thermo:` in {v.yaml_rel} names none"
    if str(name) in tables:
        return tables[str(name)]
    if diags is not None:
        line = next((i for i, ln in enumerate(text.split("\n"), 1) if ln.startswith("thermo:")), 1)
        diags.fault(v.yaml_rel, line, 1, "N008", f"`thermo: {name}` names no table",
                    f"the tables of thermo/ are {', '.join(sorted(tables))}")
    return f"`thermo: {name}` in {v.yaml_rel} names no table of the handbook"


def equations(lines: list[str]) -> list[tuple[int, int, str]]:
    r"""The equations \ce{... -> ...} of the lines of a block, as (line, column, equation), with 0 for the first
    line."""
    text = "\n".join(lines)
    out = []
    for u in chem.uses(text):
        if u.source and equation(u.source):
            head = text[:u.start]
            out.append((head.count("\n"), len(head.rpartition("\n")[2]), u.source))
    return out
