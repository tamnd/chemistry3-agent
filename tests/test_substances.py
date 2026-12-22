"""Tests of the substance records (chb/chem/substances.py, verify.py and compare.py). Each code has a planted fault.

    uv run pytest tests/test_substances.py
"""

from __future__ import annotations

import copy
import datetime
import io
import json
import os
import re

import pytest
import yaml

from chb.__main__ import main
from chb.chem import compare, substances, verify
from chb.chem import formula as chem
from chb.diag import Diags

DAY = datetime.date(2026, 12, 22)
ACETATE = {
    "id": "acetate", "names": {"en": "acetate", "iupac": "acetate", "vi": "ion acetate"}, "formula": "CH3COO^-",
    "kind": "ion", "smiles": "CC(=O)[O-]", "inchikey": "QTBSBXVTEAMEQO-UHFFFAOYSA-M", "cas": "71-50-1",
    "molar_mass": "computed", "state": "aqueous", "ghs": {"clp": "none", "looked": DAY}, "kit": "none", "home": "P2",
    "sources": ["pubchem:175", "chebi:30089"]}
ACETIC = {
    "id": "acetic-acid", "names": {"en": "acetic acid", "iupac": "acetic acid", "common": ["ethanoic acid"],
                                   "vi": "acetic acid", "vi_old": ["axit axetic"]},
    "formula": "CH3COOH", "kind": "molecular", "smiles": "CC(=O)O", "inchikey": "QTBSBXVTEAMEQO-UHFFFAOYSA-N",
    "cas": "64-19-7", "molar_mass": "computed", "state": "liquid",
    "ghs": {"clp": "607-002-00-6", "signal": "danger", "pictograms": ["GHS02", "GHS05"],
            "statements": ["H226", "H314"], "looked": DAY},
    "kit": "kitchen", "home": "P2", "sources": ["pubchem:176", "chebi:15366", "wikidata:Q47512"]}
COPPER = {
    "id": "copper", "names": {"en": "copper", "vi": "đồng"}, "formula": "Cu", "kind": "metal", "smiles": "[Cu]",
    "inchikey": "RYGMFSIKBFXOCR-UHFFFAOYSA-N", "cod": 9008468, "cas": "7440-50-8", "molar_mass": "computed",
    "state": "solid", "ghs": {"clp": "none", "looked": DAY}, "kit": "kitchen", "home": "P1",
    "sources": ["pubchem:23978"]}
CHLORIDE = {
    "id": "copper-ii-chloride", "names": {"en": "copper(II) chloride", "vi": "copper(II) chloride"},
    "formula": "CuCl2", "kind": "ionic", "smiles": "Cl[Cu]Cl", "inchikey": "ORTQZVOHEJQUHG-UHFFFAOYSA-L",
    "cas": "7447-39-4", "molar_mass": "computed", "state": "solid", "ghs": {"clp": "none", "looked": DAY},
    "kit": "none", "home": "P1", "sources": ["pubchem:24014"]}
RECORDS = [ACETATE, ACETIC, COPPER, CHLORIDE]


def book(tmp_path, records=RECORDS, files=None):
    """A handbook with the records, one file for each letter."""
    folder = tmp_path / "substances"
    folder.mkdir()
    for a in sorted({r["id"][0] for r in records}):
        text = yaml.safe_dump([r for r in records if r["id"][0] == a], sort_keys=False, allow_unicode=True)
        (folder / f"{a}.yaml").write_text(text, encoding="utf-8")
    symbols = [(k, s) for s, k in chem.NUMBER.items()]
    vi = {"Cu": "đồng", "Na": "natri"}
    rows = [{"number": k, "symbol": s, "name_en": chem.NAMES[s], "name_vi_element": vi.get(s, chem.NAMES[s]),
             "name_vi_compound": chem.NAMES[s],
             **({"weight": {"abridged": str(chem._WEIGHTS[s].abridged)}} if s in chem._WEIGHTS else {})}
            for k, s in symbols]
    (tmp_path / "elements.yaml").write_text(yaml.safe_dump(rows, sort_keys=False, allow_unicode=True), encoding="utf-8")
    (tmp_path / "roadmap.yaml").write_text("volumes:\n  - code: P1\n  - code: P2\n", encoding="utf-8")
    for name, text in (files or {}).items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    return str(tmp_path)


def faults(root) -> list[tuple[str, str]]:
    d = Diags()
    substances.check(root, d)
    return [(x.code, x.msg) for x in d]


def planted(tmp_path, k, **change) -> list[tuple[str, str]]:
    """The faults after a change of the fields of the record `k`; None takes the field away."""
    rs = copy.deepcopy(RECORDS)
    for key, v in change.items():
        if v is None:
            rs[k].pop(key)
        else:
            rs[k][key] = v
    return faults(book(tmp_path, rs))


def test_good_records_have_no_fault(tmp_path):
    root = book(tmp_path)
    assert faults(root) == []
    d = Diags()
    rs = substances.check(root, d)
    assert [r.id for r in rs] == ["acetate", "acetic-acid", "copper", "copper-ii-chloride"]
    assert rs[1].path == "substances/a.yaml" and rs[1].line > rs[0].at("sources") > rs[0].line == 1
    assert rs[1].source_ids == {"pubchem": "176", "chebi": "15366", "wikidata": "Q47512"}


def test_a_handbook_with_no_records(tmp_path):
    assert faults(str(tmp_path)) == []


def test_the_command(tmp_path, capsys):
    root = book(tmp_path)
    assert main(["substances", "--root", root]) == 0
    assert "4 records\n0 faults, 0 warnings, 0 listed" in capsys.readouterr().out
    assert main(["substances", "--root", root, "--only", "gold"]) == 2
    assert main(["substances", "--root", root, "--compare", "nist"]) == 2


@pytest.mark.parametrize("k, change, code, text", [
    (1, {"formula": None}, "D001", "the field formula is missing"),
    (1, {"formular": "x"}, "D001", "no field has the name formular"),
    (1, {"kind": "molecule"}, "D001", "kind is one of"),
    (1, {"state": "vapour"}, "D001", "state is one of"),
    (1, {"kit": "garage"}, "D001", "kit is one of"),
    (1, {"home": "P999"}, "D001", "home is the code of a volume"),
    (1, {"molar_mass": 60.05}, "D001", "a number has no place"),
    (1, {"smiles": None}, "D001", "the field smiles is missing"),
    (1, {"sources": ["nist:64-19-7"]}, "D001", "is no source"),
    (1, {"differs": {"nist": "x"}}, "D001", "differs names one of"),
    (1, {"differs": {"chebi": ""}}, "D001", "needs a reason"),
    (1, {"id": "a-acid"}, "D001", "order of their ids"),
    (1, {"formula": "CH3COOX2q"}, "D002", "does not parse"),
    (1, {"formula": "CH3CHO"}, "D002", "has C2H4O and the SMILES"),
    (1, {"smiles": "CC(=O"}, "D002", "does not parse"),
    (0, {"formula": "CH3COO^2-"}, "D002", "has the charge -2 and the SMILES"),
    (1, {"kind": "ion"}, "D002", "an ion has a charge"),
    (1, {"inchikey": "QTBSBXVTEAMEQO-UHFFFAOYSA"}, "D003", "no key of a standard InChI"),
    (1, {"inchikey": "QTBSBXVTEAMEQO-UHFFFAOYSA-M"}, "D003", "the same inchikey"),
    (1, {"cas": "64-19-1"}, "D003", "no CAS number"),
    (1, {"cas": "71-50-1"}, "D003", "the same cas"),
    (1, {"sources": ["pubchem:175"]}, "D003", "the same sources pubchem:175"),
    (2, {"names": {"en": "copper", "vi": "copper"}}, "D006", "is đồng, not copper"),
    (3, {"names": {"en": "copper(II) chloride", "vi": "đồng(II) chloride"}}, "D006", "has the name of the element"),
    (1, {"names": {"en": "acetic acid"}}, "D006", "names.vi is missing"),
    (1, {"names": {"en": "acetic acid", "vi": "acetic acid", "fr": "x"}}, "D006", "names has the fields"),
    (2, {"cod": None}, "D007", "has no `cod`"),
])
def test_planted_faults(tmp_path, k, change, code, text):
    found = planted(tmp_path, k, **change)
    assert [m for c, m in found if c == code and text in m], found


@pytest.mark.parametrize("change, text", [
    ({"looked": None}, "`looked` is the day"),
    ({"looked": datetime.date(2999, 1, 1)}, "`looked` is the day"),
    ({"clp": "607-002-00-7"}, "check digit"),
    ({"clp": "none"}, "a hazard statement needs its source"),
    ({"statements": ["H226", "H999"]}, "no hazard statement has the code H999"),
    ({"statements": ["H314", "H226"]}, "in the order of their codes"),
    ({"statements": []}, "a list of statements"),
    ({"pictograms": ["GHS05"]}, "H226 asks for the pictogram GHS02"),
    ({"pictograms": ["GHS02", "GHS05", "GHS06"]}, "the pictogram GHS06 has no statement"),
    ({"pictograms": ["GHS10"]}, "pictograms is a list with"),
    ({"signal": "warning"}, "is danger, not warning"),
    ({"signal": None}, "is danger, not absent"),
    ({"supplier": "x"}, "ghs has the fields"),
])
def test_planted_faults_of_the_hazards(tmp_path, change, text):
    found = planted(tmp_path, 1, ghs={k: v for k, v in {**ACETIC["ghs"], **change}.items() if v is not None})
    assert [m for c, m in found if c == "D004" and text in m], found


def test_restricted_substances(tmp_path):
    rs = copy.deepcopy(RECORDS)
    rs[1]["restricted"] = True
    words = "acids:\n  name: {en: acids, vi: axit}\n  words: {en: [Acetate], vi: []}\n"
    found = faults(book(tmp_path, rs, {"style/restricted.yaml": words}))
    assert [c for c, _ in found] == ["D005", "D005"]
    assert "acetate is on the restricted list (acids: acetate)" in found[0][1]
    assert "acetic-acid is restricted, and its kit is kitchen" in found[1][1]


def test_two_forms_of_one_solid(tmp_path):
    """Diamond and graphite have one InChIKey, and the number of the crystal structure tells them apart."""
    other = {**copy.deepcopy(COPPER), "id": "copper-b", "names": {"en": "copper b", "vi": "copper b"}, "cod": 9008469}
    del other["cas"]
    assert faults(book(tmp_path, [COPPER, other])) == []
    other["cod"] = COPPER["cod"]
    (tmp_path / "b").mkdir()
    assert {c for c, _ in faults(book(tmp_path / "b", [COPPER, other]))} == {"D003"}


def test_faults_of_the_files(tmp_path):
    root = book(tmp_path, files={"substances/b.yaml": "- id: water\n- id: Boron\n", "substances/more.yaml": "a: 1\n",
                                 "substances/d.yaml": "- id: [\n", "substances/e.yaml": "- id: ethane\n  id: ethane\n"})
    text = " ".join(m for c, m in faults(root) if c == "D001")
    for x in ("water belongs in substances/w.yaml", "one letter as its name", "a list of records", "no YAML",
              "the field id stands twice", "in small letters, digits and hyphens"):
        assert x in text


def test_the_same_id_twice(tmp_path):
    assert ("D001", "two records have the id copper; the other one is at substances/c.yaml:1") in \
        faults(book(tmp_path, [COPPER, COPPER]))


def test_elements(tmp_path):
    root = book(tmp_path)
    p = tmp_path / "elements.yaml"
    good = p.read_text(encoding="utf-8")
    p.write_text(good.replace("'1.0080'", "'1.0079'").replace("name_en: helium", "name_en: hellium"), encoding="utf-8")
    assert [c for c, _ in faults(root)] == ["D008", "D008"]
    p.write_text(good.replace("symbol: Li\n", "symbol: Na\n"), encoding="utf-8")
    assert "the element 3 is Li, not Na" in " ".join(m for c, m in faults(root) if c == "D008")
    p.write_text("- 1\n", encoding="utf-8")
    assert [c for c, _ in faults(root)] == ["D008"]


@pytest.mark.parametrize("smiles, atoms, charge", [
    ("O", {"O": 1, "H": 2}, 0),
    ("[OH3+]", {"O": 1, "H": 3}, 1),
    ("CC(=O)[O-]", {"C": 2, "O": 2, "H": 3}, -1),
    ("c1ccccc1", {"C": 6, "H": 6}, 0),
    ("c1ccncc1", {"C": 5, "H": 5, "N": 1}, 0),
    ("c1cc[nH]c1", {"C": 4, "H": 5, "N": 1}, 0),
    ("c1ccc2ccccc2c1", {"C": 10, "H": 8}, 0),
    ("CN1C=NC2=C1C(=O)N(C(=O)N2C)C", {"C": 8, "H": 10, "N": 4, "O": 2}, 0),
    ("OS(=O)(=O)O", {"O": 4, "S": 1, "H": 2}, 0),
    ("[Na+].[Cl-]", {"Na": 1, "Cl": 1}, 0),
    ("[Cu+2].O.O", {"Cu": 1, "O": 2, "H": 4}, 2),
    ("FS(F)(F)(F)(F)F", {"F": 6, "S": 1}, 0),
    ("OC[C@H](O)C=O", {"O": 3, "C": 3, "H": 6}, 0),
    ("C%12CCCC%12", {"C": 5, "H": 10}, 0),
    ("C/C=C\\C", {"C": 4, "H": 8}, 0),
    ("[13CH4]", {"C": 1, "H": 4}, 0),
])
def test_the_atoms_of_a_smiles(smiles, atoms, charge):
    assert substances.smiles_atoms(smiles) == (atoms, charge)


@pytest.mark.parametrize("smiles", ["", "C(", "C)", "C1CC", "(C)", "C=", "[Xx]", "C!C", "1CC1"])
def test_no_smiles(smiles):
    with pytest.raises(ValueError):
        substances.smiles_atoms(smiles)


def test_check_digits():
    assert substances.cas_ok("7732-18-5") and not substances.cas_ok("7732-18-4") and not substances.cas_ok("7732185")
    assert substances.clp_ok("603-002-00-5") and substances.clp_ok("020-001-00-X")
    assert not substances.clp_ok("603-002-00-6") and not substances.clp_ok("603-200-00-5")


# ------------------------------------------------------------------ verify

def test_verify_needs_rdkit(tmp_path, monkeypatch, capsys):
    def none():
        raise verify.VerifyError("RDKit is missing")
    monkeypatch.setattr(verify, "rdkit", none)
    assert main(["substances", "--root", book(tmp_path), "--verify"]) == 2
    assert "RDKit is missing" in capsys.readouterr().out


def test_verify_reads_halogens_with_many_bonds():
    pytest.importorskip("rdkit")
    found, _ = verify.keys([verify.molecule(x) for x in ("FBr(F)(F)(F)F", "C(C)(C)(C)(C)C", "C(", "O")])
    assert found == ["XHVUVQAANZKEKF-UHFFFAOYSA-N", "", "", "XLYOFNOQVPJJNP-UHFFFAOYSA-N"]


def test_verify(tmp_path, monkeypatch):
    """With RDKit: a wrong key and a wrong name are found."""
    pytest.importorskip("rdkit")
    rs = copy.deepcopy(RECORDS)
    rs[0]["inchikey"] = "QTBSBXVTEAMEQO-UHFFFAOYSA-K"
    records = substances.load(book(tmp_path, rs))
    monkeypatch.setattr(verify, "read_names", lambda names, jar: ["CC(=O)[O-]", "CCC(=O)O"])
    d = Diags()
    n, version = verify.verify(records, d, "opsin.jar")
    assert n == {"structures": 4, "names": 2, "names not read": 0} and version.endswith(" of RDKit")
    assert [(x.code, x.msg.split(":")[0]) for x in d] == [("D010", "acetate"), ("D011", "acetate"),
                                                          ("D011", "acetic-acid")]
    monkeypatch.setattr(verify, "read_names", lambda names, jar: ["", "CC(=O)O"])
    d = Diags()
    verify.verify(records, d, "opsin.jar")
    assert [(x.code, x.level) for x in d] == [("D010", "fault"), ("D011", "listed")]
    with pytest.raises(verify.VerifyError, match="InChI does not run"):
        verify.verify(records, d, program=str(tmp_path / "inchi-1"))


def test_atoms_of():
    assert verify.atoms_of("C2H3O2-") == {"C": 2, "H": 3, "O": 2}
    assert verify.atoms_of("Ca+2") == {"Ca": 1}
    assert verify.atoms_of("2H4N.O4S") == {"N": 2, "H": 8, "S": 1, "O": 4}
    assert verify.atoms_of("(S)n.S2") == verify.atoms_of("") == {}
    assert verify.atoms_of("CuH10O9S") == {"Cu": 1, "H": 10, "O": 9, "S": 1}


# ------------------------------------------------------------------ compare

ROW = ("<tr><td><p>607-002-00-6</p></td><td><p>acetic acid ... %</p></td><td><p>200-580-7</p></td><td><p>64-19-7</p>"
       "</td><td><p>Flam. Liq. 3</p><p>Skin Corr. 1A</p></td><td><p>H226</p><p>H314</p></td><td><p>GHS02</p>"
       "<p>GHS05</p><p>Dgr</p></td><td><p>H226</p><p>H314</p></td><td><p></p></td><td><p></p></td><td><p>B</p></td>"
       "</tr>")
POWDER = ("<tr><td><p>029-024-00-X</p></td><td><p>copper</p></td><td></td><td><p>7440-50-8</p></td><td></td><td></td>"
          "<td><p>GHS09</p><p>Wng</p></td><td><p>H410</p></td><td></td><td></td></tr>")


SAVED = os.path.join(os.path.dirname(__file__), "..", "testdata", "sources")


def saved(name: str) -> bytes:
    """An answer of PubChem or Wikidata of 2026-12-22, cut to the fields that chb reads."""
    try:
        with open(os.path.join(SAVED, name + ".json"), "rb") as f:
            return f.read()
    except FileNotFoundError:
        raise compare.NoRecord(name) from None


def answers(url: str, headers=None) -> bytes:
    """What the public databases say about the four records."""
    if url.startswith(compare.CLP_URL):
        return (ROW + POWDER).encode()
    if m := re.fullmatch(r"https://pubchem\.ncbi\.nlm\.nih\.gov/rest/pug_view/data/compound/(\d+)/JSON\?.*", url):
        return saved(f"pubchem-{m[1]}")
    if m := re.fullmatch(r"https://www\.wikidata\.org/wiki/Special:EntityData/(Q\d+)\.json", url):
        return saved(f"wikidata-{m[1]}")
    if "chebi" in url:
        def one(f, r):
            return {"data": {"chemical_data": {"formula": f}, "default_structure":
                             {"standard_inchi_key": r["inchikey"]} if r else None}}
        rows = {"30089": one("C2H3O2", ACETATE), "15366": one("C2H4O2", None)}
        return json.dumps({f"CHEBI:{i}": rows[i] for i in url.split("=")[-1].split(",")}).encode()
    if url.endswith("9008468.cif"):
        return b"data_9008468\n_chemical_formula_sum             'Cu'\n"
    raise AssertionError(url)


def compared(tmp_path, monkeypatch, k=0, **change) -> list[tuple[str, str]]:
    monkeypatch.setattr(compare, "fetch", answers)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    rs = copy.deepcopy(RECORDS)
    rs[2]["differs"] = {"clp": "The entry is for the powder."}
    for key, v in change.items():
        rs[k][key] = v
        if v is None:
            del rs[k][key]
    d = Diags()
    compare.compare(substances.load(book(tmp_path, rs)), d)
    return [(x.level, x.msg) for x in d if x.code == "D012"]


def test_compare_good_records(tmp_path, monkeypatch):
    assert compared(tmp_path, monkeypatch) == [
        ("listed", "acetic-acid: chebi 15366 has no InChIKey to compare")]


@pytest.mark.parametrize("k, change, level, text", [
    (1, {"formula": "CH3CHO"}, "fault", "pubchem 176 has the atoms C2H4O2, and the record has CH3CHO"),
    (1, {"formula": "CH3CHO"}, "fault", "chebi 15366 has the atoms"),
    (0, {"formula": "CH3COO^2-"}, "fault", "pubchem 175 has the charge -1, and the record has -2"),
    (1, {"inchikey": "QTBSBXVTEAMEQO-UHFFFAOYSA-M"}, "fault", "wikidata Q47512 has the key"),
    (1, {"cas": "71-50-1"}, "warning", "pubchem 176 has the CAS number 64-19-7"),
    (1, {"cas": "71-50-1"}, "fault", "clp 607-002-00-6 has the CAS number 64-19-7"),
    (1, {"sources": ["pubchem:175", "wikidata:Q47512"]}, "fault", "wikidata Q47512 has pubchem:176"),
    (1, {"sources": ["wikidata:Q1"]}, "fault", "wikidata Q1 has no record"),
    (1, {"ghs": {**ACETIC["ghs"], "statements": ["H225", "H314"]}}, "fault", "has the statements H226, H314"),
    (1, {"ghs": {**ACETIC["ghs"], "signal": "warning"}}, "fault", "has the signal danger"),
    (1, {"ghs": {**ACETIC["ghs"], "pictograms": ["GHS05"]}}, "fault", "has the pictograms GHS02, GHS05"),
    (1, {"ghs": {"clp": "none", "looked": DAY}}, "fault", "Annex VI has the CAS number 64-19-7 in 607-002-00-6"),
    (2, {"differs": None}, "fault", "Annex VI has the CAS number 7440-50-8"),
    (2, {"formula": "Cu2O"}, "fault", "cod 9008468 has the atoms Cu"),
    (1, {"differs": {"pubchem": "x"}}, "fault", "`differs` names pubchem, and pubchem 176 agrees"),
])
def test_planted_differences(tmp_path, monkeypatch, k, change, level, text):
    found = compared(tmp_path, monkeypatch, k, **change)
    assert [m for x, m in found if x == level and text in m], found


def test_an_entry_with_a_mark_or_with_another_number(tmp_path, monkeypatch):
    marked = ROW.replace("607-002-00-6", "►C6 607-002-00-6 ◄")
    assert compare.annex(marked).keys() == {"607-002-00-6"}
    other = answers(compare.CLP_URL).replace(b"64-19-7", b"50-21-5").replace(b"acetic acid ... %",
                                                                             b"Acetic acid; [of some form]")
    d = Diags()
    monkeypatch.setattr(compare, "fetch", lambda url, headers=None: other)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    rs = copy.deepcopy(RECORDS)
    rs[1]["ghs"] = {"clp": "none", "looked": DAY}
    rs[2]["differs"] = {"clp": "The entry is for the powder."}
    compare.compare(substances.load(book(tmp_path, rs)), d, only=("clp",))
    assert [x.msg for x in d] == ["acetic-acid: Annex VI has the name of acetic-acid in 607-002-00-6, with another CAS "
                                  "number, and the record has `clp: none`"]


def test_an_accepted_difference(tmp_path, monkeypatch):
    found = compared(tmp_path, monkeypatch, 0, sources=["chebi:15366"], differs={"chebi": "An example."})
    assert not [m for x, m in found if x == "fault"], found


def test_the_readers_of_pubchem_and_wikidata(tmp_path, monkeypatch):
    monkeypatch.setattr(compare, "fetch", answers)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert compare.pubchem(["175", "176", "1"]) == {
        "175": {"atoms": {"C": 2, "H": 3, "O": 2}, "charge": -1, "inchikey": {ACETATE["inchikey"]}, "cas": {"71-50-1"}},
        "176": {"atoms": {"C": 2, "H": 4, "O": 2}, "charge": 0, "inchikey": {ACETIC["inchikey"]},
                "cas": {"64-19-7", "68475-71-8"}}}      # not the deprecated and not the removed numbers
    assert compare.wikidata(["Q47512", "Q1"]) == {"Q47512": {
        "inchikey": {ACETIC["inchikey"]}, "cas": {"64-19-7"}, "pubchem": {"176"}, "chebi": {"15366"}}}


def test_a_second_run_asks_only_for_what_it_does_not_have(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr(compare, "fetch", lambda url, headers=None: asked.append(url) or answers(url))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    records = substances.load(book(tmp_path))
    names = ("pubchem", "chebi", "wikidata", "cod")

    def run(some, **kw) -> tuple[list[str], int]:
        asked.clear()
        d = Diags()
        compare.compare(some, d, only=names, **kw)
        return [x.msg for x in d], len(asked)

    first, n = run(records[1:])
    assert n == 6                               # three compounds, one batch of ChEBI, one item and one structure
    assert run(records[1:]) == (first, 0)
    assert run(records)[1] == 2                 # the new record: PubChem and ChEBI
    assert run(records) == (first, 0)
    assert run(records, fresh=True) == (first, 7)
    for folder, _, files in os.walk(tmp_path / "cache"):
        for f in files:                         # a file that is cut short is asked for again
            with open(os.path.join(folder, f), "r+b") as g:
                g.truncate(20)
    assert run(records) == (first, 7)


def test_the_clp_text_is_asked_for_as_xhtml_and_only_once(tmp_path, monkeypatch):
    asked = []

    def office(req, timeout):                   # the publications office has the text only as XHTML
        asked.append(req.full_url)
        if req.headers["Accept"] != "application/xhtml+xml":
            raise compare.urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)
        return io.BytesIO((ROW + POWDER).encode())
    monkeypatch.setattr(compare.time, "sleep", lambda s: None)
    monkeypatch.setattr(compare.urllib.request, "urlopen", office)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    assert set(compare.annex(compare.clp_text(""))) == {"607-002-00-6", "029-024-00-X"}
    path = tmp_path / "clp.html"
    assert compare.clp_text(str(path)) == compare.clp_text("") == path.read_text(encoding="utf-8")
    assert asked == [compare.CLP_URL]
    compare.clp_text("", fresh=True)
    assert len(asked) == 2


def test_a_page_that_is_not_the_clp_text_stops_the_run(tmp_path, monkeypatch):
    """A page that asks for a person, or an error: chb names the page for a person, and keeps nothing."""
    monkeypatch.setattr(compare.time, "sleep", lambda s: None)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))

    def refused(req, timeout):
        raise compare.urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)
    for answer in (lambda req, timeout: io.BytesIO(b"<html>Are you a person?</html>"), refused):
        monkeypatch.setattr(compare.urllib.request, "urlopen", answer)
        with pytest.raises(compare.CompareError, match=r"Open https://eur-lex\.europa\.eu/.*`--clp clp\.html`") as e:
            compare.clp_text(str(tmp_path / "clp.html"))
        assert not isinstance(e.value, compare.NoRecord)
    assert not (tmp_path / "clp.html").exists() and not (tmp_path / "cache").exists()


def test_the_addresses_are_open_for_tools_and_the_pause_is_the_one_of_the_site(monkeypatch):
    urls = [compare.PUBCHEM, compare.WIKIDATA, compare.CHEBI, compare.COD, compare.CLP_URL]
    assert not [u for u in urls if re.search(r"/rest/pug/|wikidata\.org/w/", u)]
    waits = []
    monkeypatch.setattr(compare.time, "sleep", waits.append)

    def gone(req, timeout):
        raise compare.urllib.error.HTTPError(req.full_url, 404, "gone", {}, None)
    monkeypatch.setattr(compare.urllib.request, "urlopen", gone)
    for u in urls:
        with pytest.raises(compare.NoRecord, match="HTTP 404"):
            compare.fetch(u.format("1"))
    assert waits == [5, 1, 10, 1, 5]            # one request each: a missing record is not asked for again


def test_fetch_waits_and_stops(monkeypatch):
    waits = []
    monkeypatch.setattr(compare.time, "sleep", waits.append)

    def busy(req, timeout):
        assert re.search("compatible", req.headers["User-agent"])
        raise compare.urllib.error.HTTPError(req.full_url, 503, "busy", {"Retry-After": "7"}, None)
    monkeypatch.setattr(compare.urllib.request, "urlopen", busy)
    with pytest.raises(compare.CompareError, match="HTTP 503"):
        compare.fetch("https://example.org/x")
    assert len(waits) == compare.TRIES and waits[0] == compare.PAUSE and waits[1] == 7 and max(waits) <= 120
