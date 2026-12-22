"""Tests of registry.py: constants and quantities in one file or in a folder of files."""

from __future__ import annotations

from chb import constants, quantities, registry
from chb.diag import Diags

SI = """
c: {symbol: c, name: speed of light, value: "299792458", uncertainty: exact, unit: m/s, source: SI, version: "2019"}
"""
MEASURED = """
G: {symbol: G, name: constant of gravitation, value: "6.67430e-11", uncertainty: "0.00015e-11", unit: m^3/(kg s^2),
  source: CODATA, version: "2022"}
"""
P1 = "- {symbol: m, name: mass, dim: M, unit: kg, home: P1}\n"
P2 = "- {symbol: t, name: time, dim: T, unit: s, home: P2}\n"


def write(root, files: dict[str, str]) -> str:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    return str(root)


def test_the_files_of_a_registry(tmp_path):
    assert registry.files(str(tmp_path), "constants") == []
    root = write(tmp_path, {"constants/si.yaml": SI, "constants/README.md": "x", "constants.yaml": MEASURED,
                            "constants/a.yaml": ""})
    assert registry.files(root, "constants") == ["constants.yaml", "constants/a.yaml", "constants/si.yaml"]


def test_folders_give_the_same_registry_as_one_file(tmp_path):
    one = write(tmp_path / "one", {"constants.yaml": SI + MEASURED, "quantities.yaml": P1 + P2})
    many = write(tmp_path / "many", {"constants/si.yaml": SI, "constants/measured.yaml": MEASURED,
                                     "quantities/P1.yaml": P1, "quantities/P2.yaml": P2})
    d = Diags()
    a, b = quantities.load(one, d), quantities.load(many, d)
    assert d == []
    assert [e.symbol for e in a.entries] == [e.symbol for e in b.entries] == ["m", "t"]
    assert set(a.constants) == set(b.constants) == {"c", "G"}
    assert b.constants["G"].path == "constants/measured.yaml"


def test_a_fault_names_its_file(tmp_path):
    root = write(tmp_path, {"constants/a.yaml": SI, "constants/b.yaml": MEASURED + SI.replace("m/s", "m/x9"),
                            "quantities/P1.yaml": P1, "quantities/P2.yaml": P2 + P1 + "- {symbol: q}\n"})
    d = Diags()
    assert set(constants.check_file(root, d)) == {"c", "G"}
    assert [(x.path, x.line, x.code) for x in d] == [("constants/b.yaml", 5, "U006")] * 2
    assert "is also in constants/a.yaml, line 2" in d[1].msg
    d = Diags()
    quantities.load(root, d)
    assert [(x.path, x.line, x.code) for x in d] == [("quantities/P2.yaml", n, "U001") for n in (2, 3)]
    assert "the first in quantities/P1.yaml, line 1" in d[0].msg
