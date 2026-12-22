"""Tests of the drawings of molecules and mechanisms (chb.figlib.molecules).

    uv run pytest tests/test_figlib_molecules.py
"""

from __future__ import annotations

import os
import shutil

import numpy as np
import pytest

from chb import figs, molecule
from chb.figlib import Fig, make, molecules
from chb.figlib.tikz import Canvas

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "docs", "figures", "examples")


def get(name: str) -> molecule.Molecule:
    return molecule.load(os.path.join(EXAMPLES, "structures", name + ".yaml"))


def steps(name: str):
    return molecules.mech.load(os.path.join(EXAMPLES, "mechanisms", name + ".yaml"))


def texts(c: Canvas) -> str:
    return " ".join(it["text"] for it in c.items if it["kind"] == "label")


def lines(c: Canvas) -> int:
    return sum(it["kind"] == "path" and it.get("color") == "ink" and len(it["pts"]) == 2 for it in c.items)


# ---------------------------------------------------------------------------------------------- structures
def test_a_skeleton_has_letters_only_at_the_other_atoms():
    c = Canvas()
    d = molecules.skeletal(c, get("aspirin"))
    assert sorted(d.mol.atoms[i].symbol for i in d.boxes) == ["O"] * 4
    assert "mathrm{C}" not in texts(c) and texts(c).count("mathrm{H}}") >= 1
    assert lines(c) == 13 + 5         # each bond, and a second line for each double bond
    size = np.linalg.norm(d.atom(1) - d.atom(2))
    assert abs(size - molecules.BOND) < 0.02 * molecules.BOND


def test_the_two_hands_have_different_wedges():
    r, s = Canvas(), Canvas()
    molecules.skeletal(r, get("carvone-r"))
    molecules.skeletal(s, get("carvone-s"))
    solid = [sum(it["kind"] == "path" and it.get("fill") == "ink" for it in c.items) for c in (r, s)]
    assert solid == [0, 1]


@pytest.mark.parametrize("name, dots", [("water", 4), ("ammonia", 2), ("carbon-dioxide", 8), ("nitrate", 16),
                                        ("methyl", 1)])
def test_the_dots_of_a_lewis_structure(name, dots):
    c = Canvas()
    d = molecules.lewis(c, get(name))
    assert len(d.dots) == dots
    m = d.mol
    assert dots + 2 * sum(b.order for b in m.bonds) == molecule.valence_electrons(m.formula, m.charge)
    ps = [*d.dots]
    for i, p in enumerate(ps):          # no dot on a letter, and no two dots together
        assert all(np.linalg.norm(p - q) > 0.06 for q in ps[:i])
        for b in (b for boxes in d.boxes.values() for b in boxes):
            assert not (b[0] < p[0] < b[2] and b[1] < p[1] < b[3])


def test_newman_turns_with_the_hand():
    # (R)-butan-2-ol from its carbon 2, with the ethyl group behind: OH, CH3, H run clockwise
    m = get("butan-2-ol-r")
    assert m.smiles == "CC[C@@H](C)O"
    assert molecules._clockwise(m, 2, 1, 4, True) == [4, 3, molecule.HYDROGEN]
    assert molecules._clockwise(m, 2, 1, 4, False) == [4, molecule.HYDROGEN, 3]
    d = molecules.newman(Canvas(), get("butane"), (2, 3), (1, 4), 180)
    assert d.atom(1)[1] > 0 > d.atom(4)[1] and abs(d.atom(4)[0]) < 1e-9
    d = molecules.newman(Canvas(), get("butane"), (2, 3), (1, 4), 60)
    assert d.atom(4)[0] > 0 and d.atom(4)[1] > 0          # clockwise from the top
    with pytest.raises(ValueError, match="single bond"):
        molecules.newman(Canvas(), get("butane"), (1, 3), (1, 4), 60)


def test_a_reaction_must_balance():
    acid, ester, water = get("ethanoic-acid"), get("ethyl-ethanoate"), get("water")
    molecules.balance([acid, "+", get("ethanol"), "<=>", ester, "+", water])
    with pytest.raises(ValueError, match="C is 2 on one side and 4 on the other"):
        molecules.row(Canvas(), [acid, "->", ester, "+", water])
    with pytest.raises(ValueError, match="the charge"):
        molecules.balance([molecule.read("[Cl-]"), "->", molecule.read("[Cl]")])


def test_the_faults_of_a_drawing():
    m = molecule.read("CCO")
    with pytest.raises(ValueError, match="no layout"):
        molecules.skeletal(Canvas(), m)
    with pytest.raises(FileNotFoundError):
        molecules.structure("structures/not-here.yaml")
    with pytest.raises(ValueError, match="aromatic"):
        molecules.skeletal(Canvas(), get("benzene"), aromatic="dots")


# ---------------------------------------------------------------------------------------------- arrows
def test_an_arrow_goes_from_the_electrons_to_the_new_place():
    m = steps("sn2-bromomethane")
    s = m.states[0]
    c = Canvas()
    d = molecules.state(c, m, 1, arrows=False)
    first = molecules.push(c, d, s.arrows[0], s.index)
    pair = min(d.pairs[s.index[1]], key=lambda p: np.linalg.norm(p - first[0]))
    assert np.linalg.norm(first[0] - pair) < 0.1                               # it leaves from a lone pair of O
    assert np.linalg.norm(first[-1] - d.at[s.index[2]]) < 0.35                 # and ends at the carbon
    second = molecules.push(c, d, s.arrows[1], s.index, others=[first])
    assert np.linalg.norm(second[0] - d.at[s.index[3]]) > np.linalg.norm(second[-1] - d.at[s.index[3]])


@pytest.mark.parametrize("name, count", [("sn2-bromomethane", 2), ("proton-transfer", 2), ("ester-hydrolysis", 6),
                                         ("benzene-kekule", 3), ("methane-chlorination", 6), ("propene-hbr", 3)])
def test_every_arrow_of_a_record_is_drawn(name, count, monkeypatch):
    m, seen = steps(name), []
    monkeypatch.setattr(molecules, "_tipped", lambda c, pts, color, **kw: seen.append(kw["half"]))
    for k in range(len(m.states)):
        molecules.state(Canvas(), m, k + 1)
    assert len(seen) == count == sum(len(s.arrows) for s in m.states)
    assert all(seen) == (name == "methane-chlorination")


# ---------------------------------------------------------------------------------------------- the page
def test_a_figure_that_is_too_small_is_an_error():
    small = Fig("fig-too-small", lambda c: molecules.skeletal(c, get("aspirin")), size=(3.0, 0.4))
    with pytest.raises(ValueError, match="make the figure larger"):
        make(small)


def test_a_new_record_makes_the_picture_stale(tmp_path):
    (tmp_path / "figs" / "O1").mkdir(parents=True)
    (tmp_path / "structures").mkdir()
    program = tmp_path / "figs" / "O1" / "a.py"
    program.write_text('from chb.figlib import molecules\nM = molecules.structure("structures/water.yaml")\n',
                       encoding="utf-8")
    for n in ("water", "ammonia"):
        shutil.copy(os.path.join(EXAMPLES, "structures", n + ".yaml"), tmp_path / "structures")
    p = figs.Program("O1", "a", str(program))
    assert figs.data_files(p) == ["structures/water.yaml"]
    before = figs.source_hash(p)
    with open(tmp_path / "structures" / "water.yaml", "a", encoding="utf-8") as f:
        f.write("# a note\n")
    assert figs.source_hash(p) != before


@pytest.mark.skipif(shutil.which("tectonic") is None, reason="tectonic is not installed")
def test_the_examples_compile(tmp_path):
    _, registered = figs._load(os.path.join(EXAMPLES, "structures.py"), "O1")
    names = ("fig-wedge", "fig-lewis")
    assert figs.compile_tikz("O1", [(n, make(registered[n])) for n in names], str(tmp_path)) == []
