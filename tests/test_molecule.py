"""Tests of the structure records (chb/molecule.py): the SMILES reader, the electrons, the wedges and the places.

    uv run pytest tests/test_molecule.py

The last tests compare the reader and the wedges with RDKit, a program that does not share their code. They need
`uv sync --extra structures`, which scripts/ci.sh does.
"""

from __future__ import annotations

import math

import pytest
import yaml

from chb import molecule as mo
from chb.__main__ import main

NITRATE = {"id": "nitrate", "name": "nitrate ion", "formula": "NO3", "charge": -1, "smiles": "[N+](=O)([O-])[O-]",
           "pairs": [0, 2, 3, 3], "layout": {"by": "hand", "xy": [[0, 0], [0, -1], [-0.866, 0.5], [0.866, 0.5]]}}


# ---------------------------------------------------------------------------------------------- the reader
@pytest.mark.parametrize("smiles, formula, charge", [
    ("O", "H2O", 0), ("CC(=O)Oc1ccccc1C(=O)O", "C9H8O4", 0), ("Cn1cnc2c1c(=O)n(C)c(=O)n2C", "C8H10N4O2", 0),
    ("CC1=CC[C@H](CC1=O)C(C)=C", "C10H14O", 0), ("c1cc[nH]c1", "C4H5N", 0), ("C[N+](C)(C)C", "C4H12N", 1),
    ("[O-]S(=O)(=O)[O-]", "O4S", -2), ("[Na+].[Cl-]", "ClNa", 0), ("BrCCl", "CH2BrCl", 0), ("C%10CCCCC%10", "C6H12", 0),
    ("[13CH4]", "CH4", 0), ("CP(C)(C)=O", "C3H9OP", 0), ("[CH3]", "CH3", 0)])
def test_the_formula_and_the_charge_of_a_smiles(smiles, formula, charge):
    m = mo.read(smiles)
    assert (m.formula, m.charge) == (formula, charge)


@pytest.mark.parametrize("smiles, words", [
    ("C(C", "open branch"), ("C1CC", "open ring"), ("C(C)(C)(C)(C)C", "5 bonds"), ("[Xx]", "Xx"), ("c1cccc1", "Kekul"),
    ("CC)", "character 3")])
def test_a_wrong_smiles_is_an_error(smiles, words):
    with pytest.raises(ValueError, match=words):
        mo.read(smiles)


def test_aromatic_rings_get_double_bonds():
    m = mo.read("c1ccc2ccccc2c1")
    assert sorted(b.order for b in m.bonds) == [1] * 6 + [2] * 5
    for i in range(10):
        assert m._orders(i) == 4
    assert sorted(len(r) for r in m.rings()) == [6, 6]


# ---------------------------------------------------------------------------------------------- the electrons
@pytest.mark.parametrize("smiles, electrons", [("O", 8), ("N", 8), ("O=C=O", 16), ("[N+](=O)([O-])[O-]", 24),
                                               ("[CH3]", 7), ("[NH4+]", 8), ("N#N", 10), ("[O-]S(=O)(=O)[O-]", 32)])
def test_the_valence_electrons_are_all_drawn(smiles, electrons):
    m = mo.read(smiles)
    assert mo.valence_electrons(m.formula, m.charge) == electrons == mo.drawn_electrons(m)


def test_lone_pairs():
    m = mo.read("[N+](=O)([O-])[O-]")
    assert [m.lone_pairs(n) for n in range(1, 5)] == [0, 2, 3, 3]
    assert mo.read("[CH3]").unpaired(1) == 1


@pytest.mark.parametrize("change, words", [
    ({"formula": "NO2"}, "NO2"), ({"charge": 0}, "charge"), ({"pairs": [0, 2, 2, 3]}, "electrons"),
    ({"pairs": [0, 3, 3, 2]}, ""), ({"smiles": "[N+2]([O-])([O-])[O-]", "pairs": [0, 3, 3, 3]}, "electrons"),
    ({"smiles": "N(=O)([O-])[O-]"}, ""), ({"color": "red"}, "unknown field"), ({"layout": None}, "layout"),
    ({"layout": {"by": "hand", "xy": [[0, 0], [0, -1], [-0.866, 0.5]]}}, "3 places"),
    ({"layout": {"by": "hand", "xy": [[0, 0], [0, -3], [-0.866, 0.5], [0.866, 0.5]]}}, "long"),
    ({"layout": {"by": "hand", "xy": [[0, 0], [0, -1], [0.7, 0.72], [0.866, 0.5]]}}, "apart")])
def test_a_record_with_a_fault(change, words):
    assert mo.record_faults(NITRATE) == []
    faults = mo.record_faults(NITRATE | change)
    assert faults and words in "; ".join(faults)


def test_a_carbocation_must_be_named():
    m = mo.read("C[CH+]C")
    assert any("6" in f for f in mo.lewis_faults(m))
    assert mo.lewis_faults(m, open_shell=[2]) == []


# ---------------------------------------------------------------------------------------------- hands and sides
def star(smiles: str) -> mo.Molecule:
    m = mo.read(smiles)
    m.xy = [(math.cos(math.radians(t)), math.sin(math.radians(t))) for t in (150, 0, 30, 270)]
    m.xy[1] = (0.0, 0.0)       # the centre
    return m


def test_the_wedge_of_the_two_hands():
    one, two = mo.wedges(star("N[C@@H](C)O")), mo.wedges(star("N[C@H](C)O"))
    assert list(one) == list(two) and len(one) == 1
    assert [*one.values()] == [-v for v in two.values()]


def test_handedness_of_four_places():
    # seen from the first, the others run counterclockwise: +1
    places = {0: (0, 0, 1), 1: (1, 0, 0), 2: (-0.5, 0.9, 0), 3: (-0.5, -0.9, 0)}
    assert mo.handedness([0, 1, 2, 3], places) == 1
    assert mo.handedness([0, 2, 1, 3], places) == -1


def test_the_sides_of_a_double_bond():
    z = {"id": "z", "name": "(Z)-but-2-ene", "formula": "C4H8", "smiles": "C/C=C\\C",
         "layout": {"by": "hand", "xy": [[-1.366, 0.866], [-0.866, 0], [0.134, 0], [0.634, 0.866]]}}
    assert mo.record_faults(z) == []
    assert "double bond" in mo.record_faults(z | {"smiles": "C/C=C/C"})[0]


# ------------------------------------------------------------------------------------------- the check, the command
def test_m001_a_wrong_record_of_the_handbook(handbook):
    from chb.book import Book
    from chb.check import check

    good = yaml.safe_dump(NITRATE)
    root = handbook({"structures/nitrate.yaml": good})
    assert [d for d in check(Book(root), web_pages=False) if d.code == "M001"] == []
    root = handbook({"structures/nitrate.yaml": good.replace("NO3", "NO2"), "structures/no3.yaml": good,
                     "structures/bad.yaml": "a: [", "mechanisms/bad.yaml": "id: bad\nname: x\n"})
    got = {(d.code, d.level, d.path) for d in check(Book(root), web_pages=False) if d.code[0] == "M"}
    assert got == {("M002", "fault", "mechanisms/bad.yaml"), ("M001", "fault", "structures/bad.yaml"),
                   ("M001", "fault", "structures/nitrate.yaml"), ("M001", "fault", "structures/no3.yaml")}


def test_the_command_writes_a_record(tmp_path, capsys):
    pytest.importorskip("rdkit")
    root = str(tmp_path)
    args = ["structure", "carvone-r", "(R)-carvone", "CC1=CC[C@H](CC1=O)C(C)=C", "--root", root]
    assert main(args) == 0
    said = capsys.readouterr().out
    assert "C10H14O" in said and "atom 5 (C) is R" in said
    m = mo.load(str(tmp_path / "structures" / "carvone-r.yaml"))
    assert m.record["layout"]["by"].startswith("rdkit 20") and m.name == "(R)-carvone"
    assert main(args) == 1 and "--force" in capsys.readouterr().err
    assert main([*args, "--force", "--flip", "--turn", "30"]) == 0
    assert mo.load(str(tmp_path / "structures" / "carvone-r.yaml")).xy != m.xy
    assert main(["structure", "Bad Id", "x", "C", "--root", root]) == 1
    assert main(["structure", "bad", "x", "C(", "--root", root]) == 1


# ---------------------------------------------------------------------------------------------- RDKit as the judge
SMILES = (
    "O", "CC(=O)[O-]", "[N+](=O)([O-])[O-]", "c1ccccc1", "c1ccc2ccccc2c1", "CC1=CC[C@@H](CC1=O)C(C)=C",
    "CC1=CC[C@H](CC1=O)C(C)=C", "C[C@H](O)C(=O)O", "OC[C@H]1OC(O)[C@H](O)[C@@H](O)[C@@H]1O", "F/C=C/F", "F/C=C\\F",
    "C(\\F)=C/F", "CC(C)Cc1ccc(cc1)[C@@H](C)C(=O)O", "Cn1cnc2c1c(=O)n(C)c(=O)n2C", "c1cc[nH]c1", "c1ccncc1",
    "CC(=O)Oc1ccccc1C(=O)O", "C[C@@H]1CC[C@H]([C@@H](C1)O)C(C)C", "OC[C@H](O)[C@H]1OC(=O)C(O)=C1O",
    "C[C@]12CCCC[C@H]1CCCC2", "N[C@@H](C)C(=O)O", "CC/C=C\\CC", "[H]O[H]", "O=S(=O)(O)O", "C1CC1", "CC(C)=O", "c1ccsc1",
    "C[n+]1ccccc1", "CC[C@](C)(O)Cl", "Br[C@H](F)Cl", "C1C[C@@H]2CC[C@H]1C2")


def mol_block(m: mo.Molecule) -> str:
    """The drawing as a molfile: the places, the bonds and our wedges."""
    wedge = mo.wedges(m)
    out = ["", "  chb", "", f"{len(m.atoms):3d}{len(m.bonds):3d}  0  0  1  0  0  0  0  0999 V2000"]
    out += [f"{x:10.4f}{y:10.4f}{0:10.4f} {a.symbol:3s} 0  0  0  0  0  0  0  0  0  0  0  0"
            for a, (x, y) in zip(m.atoms, m.xy, strict=True)]
    for b in m.bonds:
        i, j = (b.b, b.a) if (b.b, b.a) in wedge else (b.a, b.b)
        out.append(f"{i + 1:3d}{j + 1:3d}{b.order:3d}{ {0: 0, 1: 1, -1: 6}[wedge.get((i, j), 0)]:3d}")
    charged = [(i + 1, a.charge) for i, a in enumerate(m.atoms) if a.charge]
    if charged:
        out.append(f"M  CHG{len(charged):3d}" + "".join(f"{i:4d}{q:4d}" for i, q in charged))
    return "\n".join([*out, "M  END"])


@pytest.mark.parametrize("smiles", SMILES)
def test_rdkit_sees_the_same_molecule(smiles):
    chem = pytest.importorskip("rdkit.Chem")
    m = mo.read(smiles)
    options = chem.SmilesParserParams()
    options.removeHs = False
    theirs = chem.MolFromSmiles(smiles, options)
    assert [a.h for a in m.atoms] == [a.GetTotalNumHs() for a in theirs.GetAtoms()]
    m.xy = mo.layout(smiles)["xy"]
    assert mo.lewis_faults(m) + mo.layout_faults(m) == []
    # RDKit reads the drawing with the wedges back, and finds the molecule of the SMILES with its hands
    back = chem.MolFromMolBlock(mol_block(m), removeHs=False)
    assert chem.CanonSmiles(chem.MolToSmiles(back)) == chem.CanonSmiles(smiles)
