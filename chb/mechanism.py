"""Mechanisms as data, and the check of their curved arrows.

A mechanism record (mechanisms/<id>.yaml of the handbook) is a list of states. A state has the molecules as SMILES with
a number on each atom, the places of the atoms, and the arrows that lead to the next state:

    id: sn2-bromomethane
    name: hydroxide ion and bromomethane
    states:
      - smiles: "[OH-:1].[CH3:2][Br:3]"
        xy: {1: [0, 0], 2: [2, 0], 3: [3, 0]}
        arrows:
          - {from: 1, to: 1-2}        # a lone pair of atom 1 makes the bond 1-2
          - {from: 2-3, to: 3}        # the pair of the bond 2-3 goes to atom 3
      - smiles: "[OH:1][CH3:2].[Br-:3]"
        xy: {1: [0, 0], 2: [1, 0], 3: [2.5, 0]}

An arrow starts at electrons: at an atom, which is one of its lone pairs, or at a bond. It ends at a bond that it makes
or makes stronger, or at an atom that keeps the electrons. `electrons: 1` is a half arrow, for one electron. A state can
say `enters: [6]` and `leaves: [3]`, the atoms of the molecules that come in and go out before it, and `then:` with
"->" (the default), "<=>" or "<->" for the sign between it and the next state.

`faults(record)` moves the electrons of the arrows and compares the result with the next state, atom by atom and bond by
bond. So the electrons and the charge are kept by the count, no shell holds too many, and the product is the one that
the arrows give. The check does not know whether the mechanism is right: experiments decide that. It does not compare
the hands (@ and @@) of a centre before and after a step.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from .molecule import FULL_OCTET, SHELL, VALENCE_ELECTRONS, Molecule, layout_faults, plural, read, read_record, signed

SIGNS = ("->", "<=>", "<->")
RECORD_FIELDS = {"id", "name", "vi", "states", "sources"}
STATE_FIELDS = {"smiles", "xy", "arrows", "enters", "leaves", "then", "name"}


@dataclass(frozen=True)
class Arrow:
    start: tuple[int, ...]      # the number of an atom (a lone pair), or of the two atoms of a bond
    end: tuple[int, ...]
    electrons: int = 2

    def __str__(self) -> str:
        def end(e):
            return f"atom {e[0]}" if len(e) == 1 else f"bond {e[0]}-{e[1]}"
        return f"the arrow from {end(self.start)} to {end(self.end)}"


@dataclass
class State:
    mol: Molecule
    index: dict[int, int]                       # the number of an atom: its index in mol.atoms
    arrows: list[Arrow] = field(default_factory=list)
    enters: tuple[int, ...] = ()
    leaves: tuple[int, ...] = ()
    then: str = "->"
    name: str = ""


@dataclass
class Mechanism:
    id: str
    name: str
    states: list[State]


def _end(value) -> tuple[int, ...]:
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", str(value).strip())
    if not m:
        raise ValueError(f"the end {value!r} of an arrow is not an atom (3) or a bond (2-3)")
    return tuple(int(g) for g in m.groups() if g)


def _state(raw: dict) -> State:
    unknown = set(raw) - STATE_FIELDS
    if unknown:
        raise ValueError(f"an unknown field `{sorted(unknown)[0]}`")
    mol = read(str(raw["smiles"]))
    index: dict[int, int] = {}
    for i, a in enumerate(mol.atoms):
        if not a.map:
            raise ValueError(f"atom {i + 1} ({a.symbol}) of {mol.smiles} has no number")
        if a.map in index:
            raise ValueError(f"two atoms of {mol.smiles} have the number {a.map}")
        index[a.map] = i
    if raw.get("xy"):
        places = {int(k): v for k, v in raw["xy"].items()}
        if set(places) != set(index):
            odd = sorted(set(places) ^ set(index))
            raise ValueError(f"the atoms of `xy` and of the SMILES differ: {', '.join(map(str, odd))}")
        mol.xy = [(float(places[a.map][0]), float(places[a.map][1])) for a in mol.atoms]
    arrows = [Arrow(_end(a["from"]), _end(a["to"]), int(a.get("electrons", 2))) for a in raw.get("arrows") or []]
    then = raw.get("then", "->")
    if then not in SIGNS:
        raise ValueError(f"`then` is one of {', '.join(SIGNS)}, not {then!r}")
    return State(mol, index, arrows, tuple(raw.get("enters") or ()), tuple(raw.get("leaves") or ()), then,
                 raw.get("name", ""))


def mechanism(record: dict) -> Mechanism:
    """The mechanism of a record, with no check of its arrows."""
    states = []
    for k, raw in enumerate(record["states"]):
        try:
            states.append(_state(raw))
        except (ValueError, TypeError, KeyError) as e:
            raise ValueError(f"state {k + 1}: {e}") from e
    return Mechanism(record["id"], record["name"], states)


# ---------------------------------------------------------------------------------------------- the electrons move
def _pairkey(a: int, b: int) -> tuple[int, int]:
    return (min(a, b), max(a, b))


def _electrons(s: State) -> tuple[dict[int, int], dict[tuple[int, int], int]]:
    """The electrons of a state: the free ones of each atom, and the ones of each bond."""
    free = {n: s.mol._free(i) for n, i in s.index.items()}
    bonds = {_pairkey(s.mol.atoms[b.a].map, s.mol.atoms[b.b].map): 2 * b.order for b in s.mol.bonds}
    return free, bonds


def push(s: State) -> tuple[dict[int, int], dict[tuple[int, int], int], list[str]]:
    """Move the electrons of the arrows of a state. The answer is the free electrons of each atom, the electrons of each
    bond, and the faults. An arrow with a fault moves nothing."""
    free, bonds = _electrons(s)
    start_free, start_bonds = dict(free), dict(bonds)
    faults = []

    def who(n):
        return f"{s.mol.atoms[s.index[n]].symbol} (atom {n})"

    for a in s.arrows:
        why = ""
        strangers = [n for n in (*a.start, *a.end) if n not in s.index]
        if strangers:
            why = f"no atom has the number {strangers[0]}"
        elif a.electrons not in (1, 2):
            why = f"an arrow moves 2 electrons or 1, not {a.electrons}"
        elif len(a.start) == 1:
            n = a.start[0]
            if start_free[n] < a.electrons:
                atom = s.mol.atoms[s.index[n]]
                what = "a proton has no electrons" if atom.symbol == "H" and atom.charge == 1 else \
                    f"{who(n)} has {'no lone pair' if a.electrons == 2 else 'no free electron'}"
                why = f"{what}. An arrow starts at electrons: at a lone pair or at a bond"
            elif free[n] < a.electrons:
                why = f"the electrons of {who(n)} move twice"
            elif len(a.end) == 1:
                why = "electrons of one atom go to a bond: write the bond that they make"
            elif n not in a.end:
                why = f"a lone pair of {who(n)} makes a bond of that atom, and not another one"
        else:
            key = _pairkey(*a.start)
            if not start_bonds.get(key):
                why = "there is no such bond"
            elif bonds[key] < a.electrons:
                why = "the electrons of the bond move twice"
            elif not set(a.start) & set(a.end):
                why = "the electrons of a bond stay at one of its two atoms"
            elif len(a.end) == 2 and _pairkey(*a.end) == key:
                why = "the arrow ends where it starts"
        if why:
            faults.append(f"{a}: {why}")
            continue
        if len(a.start) == 1:
            free[a.start[0]] -= a.electrons
        else:
            bonds[_pairkey(*a.start)] -= a.electrons
        if len(a.end) == 1:
            free[a.end[0]] += a.electrons
        else:
            key = _pairkey(*a.end)
            bonds[key] = bonds.get(key, 0) + a.electrons
    for (m, n), e in bonds.items():
        if e % 2:
            faults.append(f"the bond {m}-{n} has {plural(e, 'electron')} after the arrows, and a line is two: a half "
                          "arrow is missing")
    if not faults:
        for n, i in s.index.items():
            atom = s.mol.atoms[i]
            around = free[n] + 2 * atom.h + sum(e for key, e in bonds.items() if n in key)
            if around > SHELL.get(atom.symbol, 18):
                faults.append(f"{who(n)} gets {around} electrons round it, and its shell holds "
                              f"{SHELL.get(atom.symbol, 18)}: no bond of the atom breaks")
    return free, {k: e for k, e in bonds.items() if e}, faults


def _charge(s: State, n: int, free: dict, bonds: dict) -> int:
    atom = s.mol.atoms[s.index[n]]
    return VALENCE_ELECTRONS[atom.symbol] - free[n] - atom.h - sum(e for key, e in bonds.items() if n in key) // 2


def step_faults(s: State, t: State) -> list[str]:
    """What is wrong between a state and the next one."""
    try:
        free, bonds, faults = push(s)
        have, lines = _electrons(t)
    except ValueError as e:
        return [str(e)]
    if faults:
        return faults
    if not s.arrows and not t.enters and not t.leaves:
        return ["no arrow leads to the next state"]
    gone, new = set(t.leaves), set(t.enters)
    for n in sorted(gone - set(s.index)):
        faults.append(f"atom {n} leaves, and it was not there")
    for n in sorted((set(s.index) - set(t.index)) - gone):
        faults.append(f"atom {n} ({s.mol.atoms[s.index[n]].symbol}) is lost: name it in `leaves` if its molecule goes")
    for n in sorted((set(t.index) - set(s.index)) - new):
        faults.append(f"atom {n} ({t.mol.atoms[t.index[n]].symbol}) is new: name it in `enters` if its molecule comes")
    for n in sorted((gone & set(t.index)) | (new & set(s.index)) | (new - set(t.index))):
        faults.append(f"atom {n} is in `enters` or `leaves`, and the two states do not agree with that")
    for m, n in bonds:
        if (m in gone) != (n in gone):
            faults.append(f"atom {m if m in gone else n} leaves, and its bond {m}-{n} is not broken")
    for m, n in lines:
        if (m in new) != (n in new):
            faults.append(f"atom {m if m in new else n} comes in with the bond {m}-{n} already made")
    if faults:
        return faults
    for n in sorted(set(s.index) & set(t.index)):
        a, b = s.mol.atoms[s.index[n]], t.mol.atoms[t.index[n]]
        if (a.symbol, a.isotope) != (b.symbol, b.isotope):
            faults.append(f"atom {n} is {a.symbol}, and {b.symbol} in the next state")
            continue
        if a.h != b.h:
            faults.append(f"atom {n} ({a.symbol}) has {plural(a.h, 'hydrogen')}, and {b.h} in the next state. Give a "
                          "hydrogen that moves its own number, as [H:9]")
            continue
        q = _charge(s, n, free, bonds)
        if q != b.charge:
            faults.append(f"the arrows give atom {n} ({a.symbol}) the charge {signed(q)}, and the next state has "
                          f"{signed(b.charge)}")
        elif free[n] != have[n]:
            faults.append(f"the arrows leave {plural(free[n], 'free electron')} on atom {n} ({a.symbol}), and the next "
                          f"state has {have[n]}")
    for key in sorted(set(bonds) | set(lines)):
        if key[0] in gone or key[0] in new:
            continue
        x, y = bonds.get(key, 0) // 2, lines.get(key, 0) // 2
        if x != y:
            names = ("no bond", "a single bond", "a double bond", "a triple bond", "a quadruple bond")
            faults.append(f"the arrows give {names[x]} between atoms {key[0]} and {key[1]}, and the next state has "
                          f"{names[y]}")
    return faults


def faults(record: dict) -> list[str]:
    """What is wrong in a mechanism record. An empty list means that the arrows give each next state."""
    if not isinstance(record, dict):
        return ["the record is not a map of fields"]
    out = [f"no field `{k}`" for k in ("id", "name", "states") if not record.get(k)]
    out += [f"an unknown field `{k}`" for k in sorted(set(record) - RECORD_FIELDS)]
    if out:
        return out
    try:
        m = mechanism(record)
    except ValueError as e:
        return [str(e)]
    if len(m.states) < 2:
        return ["a mechanism has two states or more"]
    for k, s in enumerate(m.states):
        for i, a in enumerate(s.mol.atoms):
            try:
                around, free = s.mol._around(i), s.mol._free(i)
            except ValueError as e:
                out.append(f"state {k + 1}: {e}")
                continue
            if free < 0 or around > SHELL.get(a.symbol, 18):
                out.append(f"state {k + 1}: atom {a.map} ({a.symbol}) has too many bonds for its electrons")
            elif a.symbol in FULL_OCTET and around < 6:
                out.append(f"state {k + 1}: atom {a.map} ({a.symbol}) has only {around} electrons round it")
        if s.mol.xy:
            out += [f"state {k + 1}: {f}" for f in layout_faults(s.mol)]
        else:
            out.append(f"state {k + 1}: no `xy`, the places of the atoms")
    if m.states[-1].arrows:
        out.append("the last state has arrows, and no state follows it")
    if m.states[0].enters or m.states[0].leaves:
        out.append("the first state has no state before it for `enters` and `leaves`")
    if out:
        return out
    for k, (s, t) in enumerate(zip(m.states, m.states[1:], strict=False)):
        out += [f"state {k + 1} to state {k + 2}: {f}" for f in step_faults(s, t)]
    return out


def load(path: str) -> Mechanism:
    """The mechanism of a record. A record with a fault stops the program."""
    record, found = read_record(path, faults)
    if found:
        raise ValueError(f"{os.path.basename(path)}: " + "; ".join(found))
    return mechanism(record)
