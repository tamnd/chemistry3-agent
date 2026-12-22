"""Tests of the mechanism records (chb/mechanism.py): the arrows move the electrons and give the next state.

    uv run pytest tests/test_mechanism.py
"""

from __future__ import annotations

import copy
import glob
import os

import pytest
import yaml

from chb import mechanism as me

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORDS = os.path.join(ROOT, "docs", "figures", "examples", "mechanisms")


def record(name: str) -> dict:
    return yaml.safe_load(open(os.path.join(RECORDS, name + ".yaml"), encoding="utf-8"))


def changed(name: str, change) -> str:
    r = copy.deepcopy(record(name))
    change(r["states"])
    return "; ".join(me.faults(r))


@pytest.mark.parametrize("path", sorted(glob.glob(os.path.join(RECORDS, "*.yaml"))))
def test_the_records_of_the_gallery_have_no_fault(path):
    assert me.faults(yaml.safe_load(open(path, encoding="utf-8"))) == []


def test_the_electrons_and_the_charge_are_kept():
    for path in glob.glob(os.path.join(RECORDS, "*.yaml")):
        for s in me.load(path).states:
            before = me._electrons(s)
            free, bonds, faults = me.push(s)
            assert faults == []
            assert sum(free.values()) + sum(bonds.values()) == sum(before[0].values()) + sum(before[1].values())
            assert sum(me._charge(s, n, free, bonds) for n in s.index) == s.mol.charge


def test_push_moves_the_pairs_of_sn2():
    s = me.mechanism(record("sn2-bromomethane")).states[0]
    free, bonds, faults = me.push(s)
    assert (free, bonds, faults) == ({1: 4, 2: 0, 3: 8}, {(1, 2): 2}, [])


# the classic faults of a curved arrow, each made from a good record
def arrow(k: int, **kw):
    def change(states):
        a = states[0]["arrows"][k]
        a.update({"from" if key == "start" else key: v for key, v in kw.items()})
    return change


@pytest.mark.parametrize("name, change, words", [
    # an arrow that starts at the proton, or at a bond that is not there
    ("proton-transfer", arrow(0, start=2, to="1-2"), "An arrow starts at electrons"),
    ("proton-transfer", arrow(0, start="1-3"), "there is no such bond"),
    # five bonds at carbon: the arrow that breaks the old bond is missing
    ("sn2-bromomethane", lambda s: s[0]["arrows"].pop(1), "no bond of the atom breaks"),
    # the pair of the bond goes to the wrong atom
    ("sn2-bromomethane", arrow(1, to=2), "atom 2"),
    # one pair used by two arrows
    ("sn2-bromomethane", lambda s: s[0]["arrows"].append({"from": "2-3", "to": 3}), "move twice"),
    ("sn2-bromomethane", arrow(0, to="2-3"), "not another one"),
    ("sn2-bromomethane", arrow(1, to="2-3"), "ends where it starts"),
    ("sn2-bromomethane", arrow(0, to=9), "no atom has the number 9"),
    # a product that does not follow
    ("sn2-bromomethane", lambda s: s[1].update(smiles="[OH+:1][CH3:2].[Br-:3]"), "charge"),
    ("sn2-bromomethane", lambda s: s[1].update(smiles="[OH:1][CH2:2].[Br-:3]"), "hydrogen"),
    ("sn2-bromomethane", lambda s: s[1].update(smiles="[OH:1][CH3:2]", xy={1: [0, 0], 2: [1, 0]}), "is lost"),
    ("sn2-bromomethane", lambda s: s[1].update(smiles="[OH:1][CH3:2].[Cl-:3]"), "Br, and Cl"),
    ("benzene-kekule", lambda s: s[0]["arrows"].pop(0), ""),
    ("benzene-kekule", lambda s: s[1].update(smiles=s[0]["smiles"]), "a double bond"),
    # a half arrow is missing, and a molecule that comes in with no word
    ("methane-chlorination", lambda s: s[0]["arrows"].pop(1), "a half arrow is missing"),
    ("methane-chlorination", lambda s: s[1].pop("enters"), "`enters`"),
    ("methane-chlorination", lambda s: s[1].pop("leaves"), "`leaves`"),
    # the form of the record
    ("sn2-bromomethane", lambda s: s[0].update(smiles="[OH-].[CH3:2][Br:3]"), "has no number"),
    ("sn2-bromomethane", lambda s: s[0]["xy"].pop(1), "differ"),
    ("sn2-bromomethane", lambda s: s[0].update(then="=>"), "`then`"),
    ("sn2-bromomethane", lambda s: s.pop(), "two states"),
])
def test_the_check_refuses(name, change, words):
    faults = changed(name, change)
    assert faults and words in faults


def test_a_record_with_a_wrong_name_stops_the_program(tmp_path):
    path = tmp_path / "other.yaml"
    path.write_text(yaml.safe_dump(record("sn2-bromomethane")), encoding="utf-8")
    with pytest.raises(ValueError, match="not the name of the file"):
        me.load(str(path))
