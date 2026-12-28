"""The last names of the short form of a citation, and the key of a record in a note."""

import pytest

from chb.refs import Refs, _last


@pytest.mark.parametrize("name, last", [
    ("John A. Porco Jr.", "Porco"), ("John A. Porco, Jr.", "Porco"), ("I. Tinoco Jr", "Tinoco"),
    ("Henry L. Roediger III", "Roediger"), ("John H. Lienhard V", "Lienhard"), ("Fernando M. dos Santos Jr.", "Santos"),
    ("Porco, John A., Jr.", "Porco"), ("Wang, V.", "Wang"), ("Alessandro Volta", "Volta"),
    ("Louis de Broglie", "de Broglie"), ("U.S. Geological Survey", "U.S. Geological Survey"),
    ("MIT Department of Chemistry", "MIT Department of Chemistry"),
    ("Materials Laboratory, University of Cambridge", "Materials Laboratory"),
])
def test_last_name(name, last):
    assert _last(name) == last


def test_key_in_a_note(tmp_path):
    (tmp_path / "strynadka1992.yaml").write_text(
        "key: strynadka1992\nauthors: [N. C. Strynadka, H. Adachi, S. E. Jensen]\ntitle: A\nyear: 1992\n"
        "doi: 10.1038/359700a0\n", encoding="utf-8")
    (tmp_path / "pdb1fqg.yaml").write_text(
        "key: pdb1fqg\nauthors: [N. C. Strynadka]\ntitle: B\npublisher: Protein Data Bank\nyear: 2000\n"
        "note: The paper is strynadka1992, not other1999.\n", encoding="utf-8")
    refs = Refs(str(tmp_path))
    assert refs.check(refs.get("pdb1fqg")) == [
        (6, "pdb1fqg: the note prints the key strynadka1992 as it stands; write Strynadka et al. 1992")]
    assert refs.check(refs.get("strynadka1992")) == []
