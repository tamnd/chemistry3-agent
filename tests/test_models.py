"""Tests of the models that stand in space: the orbitals (chb/orbitals.py), the places in space of a record
(chb/molecule.py), the still pictures (chb/figlib/models.py) and the moving ones (site/figures/space.js), which must
compute the same.

    uv run pytest tests/test_models.py
"""

from __future__ import annotations

import copy
import json
import math
import os
import re
import shutil
import subprocess

import numpy as np
import pytest
import yaml

from chb import figs, interactive, orbitals
from chb import molecule as mo
from chb.__main__ import main
from chb.figlib import Canvas, elements, make, models, molecules

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "..", "docs", "figures", "examples")
SITE = os.path.join(HERE, "..", "site", "figures")
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="needs node")
ORBITALS = [(n, l, m) for n in (1, 2, 3) for l in range(n) for m in range(-l, l + 1)]
SOLID = ("water", "benzene", "carvone-r", "carvone-s")


def path(name: str) -> str:
    return os.path.join(EXAMPLES, "structures", name + ".yaml")


def js(code: str):
    """The value of an expression in Node, where S is chbSpace."""
    program = f"const S = require({json.dumps(os.path.abspath(os.path.join(SITE, 'space.js')))});" \
              f"console.log(JSON.stringify({code}));"
    return json.loads(subprocess.run([NODE, "-e", program], check=True, capture_output=True, text=True).stdout)


# ---------------------------------------------------------------------------------------------- hydrogen
def quadrature(n: int, order: int = 60):
    """Points and weights of the whole space for functions that fall as exp(-2 r / n), exact for their polynomials."""
    x, w = np.polynomial.laguerre.laggauss(order)
    r, wr = x * n / 2, w * np.exp(x) * n / 2
    z, wz = np.polynomial.legendre.leggauss(12)
    f = 2 * math.pi * np.arange(16) / 16
    r, z, f = np.meshgrid(r, z, f, indexing="ij")
    s = np.sqrt(1 - z**2)
    w = wr[:, None, None] * wz[None, :, None] * (2 * math.pi / 16) * r**2
    return np.stack([r * s * np.cos(f), r * s * np.sin(f), r * z], axis=-1), w


def test_the_orbitals_are_normal_and_orthogonal():
    p, w = quadrature(3)
    values = [orbitals.psi(*o, p) for o in ORBITALS]
    overlap = np.array([[(w * a * b).sum() for b in values] for a in values])
    assert overlap == pytest.approx(np.eye(len(ORBITALS)), abs=1e-6)


@pytest.mark.parametrize("n, l, r, value", [
    # the closed forms of the first functions
    (1, 0, 0.7, 2 * math.exp(-0.7)),
    (2, 0, 1.3, (1 - 0.65) * math.exp(-0.65) / math.sqrt(2)),
    (2, 1, 1.3, 1.3 * math.exp(-0.65) / math.sqrt(24)),
    (3, 2, 4.0, 4 / (81 * math.sqrt(30)) * 16 * math.exp(-4 / 3)),
])
def test_the_radial_functions(n, l, r, value):
    assert float(orbitals.radial(n, l, r)) == pytest.approx(value, rel=1e-12)


@pytest.mark.parametrize("o", ORBITALS)
def test_each_orbital_solves_the_schroedinger_equation(o):
    """- laplacian(psi) / 2 - psi / r = E psi, in atomic units, with E = -1 / (2 n^2)."""
    p, h = np.array([[0.9, 1.4, 0.8], [2.1, -0.7, 1.9], [-3.0, 1.1, -2.2]]), 1e-3
    here = orbitals.psi(*o, p)
    around = sum(orbitals.psi(*o, p + s * h * np.eye(3)[k]) for k in range(3) for s in (1, -1))
    left = -(around - 6 * here) / h**2 / 2 - here / np.linalg.norm(p, axis=1)
    assert left == pytest.approx(-here / (2 * o[0] ** 2), abs=1e-6)


def test_the_mean_distance_and_the_nodes():
    r = np.linspace(1e-6, orbitals.reach(3), 200_001)
    for n in (1, 2, 3):
        for l in range(n):
            f = orbitals.radial(n, l, r)
            assert np.trapezoid(r**3 * f**2, r) == pytest.approx(orbitals.mean_radius(n, l), rel=1e-5)
            inner = f[np.abs(f) > 1e-9]
            assert (np.diff(np.sign(inner)) != 0).sum() == n - l - 1


def test_the_cloud_follows_the_function():
    dots = orbitals.cloud(2, 1, 0, 4000)
    r = np.linalg.norm(dots[:, :3], axis=1)
    assert r.mean() == pytest.approx(5, abs=0.15)               # the mean distance of 2p, with an error near 0.035
    assert (np.sign(dots[:, 2]) == dots[:, 3]).all()            # 2p z is plus above the plane and minus below
    assert (dots[:, 2] ** 2 / r**2).mean() == pytest.approx(3 / 5, abs=0.02)
    assert (orbitals.cloud(2, 1, 0, 50) == dots[:50]).all()     # one seed, one picture
    assert np.sign(orbitals.psi(3, 2, 0, orbitals.cloud(3, 2, 0, 200)[:, :3])) == pytest.approx(
        orbitals.cloud(3, 2, 0, 200)[:, 3])


def test_an_orbital_that_does_not_exist_is_an_error():
    for o in ((1, 1, 0), (2, 1, 2), (4, 3, 0)):
        with pytest.raises(ValueError, match="no orbital"):
            orbitals.cloud(*o, 5)


# ---------------------------------------------------------------------------------------------- Hückel
def test_a_ring_is_the_same_as_the_matrix():
    for n in (3, 4, 5, 6, 7, 8):
        x, _ = orbitals.huckel(n, [(k, (k + 1) % n) for k in range(n)])
        rows = orbitals.ring(n)
        assert sorted((e for e, *_ in rows), reverse=True) == pytest.approx(list(x))
        c = np.array([c for *_, c in rows])
        assert c @ c.T == pytest.approx(np.eye(n), abs=1e-12)
        for e, _, v in rows:
            assert np.roll(v, 1) + np.roll(v, -1) == pytest.approx(e * v, abs=1e-12)


def test_butadiene():
    x, _ = orbitals.huckel(4, [(0, 1), (1, 2), (2, 3)])
    golden = (1 + math.sqrt(5)) / 2
    assert x == pytest.approx([golden, 1 / golden, -1 / golden, -golden])


# ---------------------------------------------------------------------------------------------- the records
def record(name: str) -> dict:
    with open(path(name), encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.mark.parametrize("name", SOLID)
def test_the_places_of_the_examples(name):
    assert mo.record_faults(record(name)) == []


def test_a_wrong_place_in_space_is_a_fault():
    good = record("carvone-r")
    other = copy.deepcopy(good)
    other["space"]["xyz"] = record("carvone-s")["space"]["xyz"]
    assert mo.record_faults(other) == ["in space atom 5 (C) does not have the hand of the SMILES"]
    short = copy.deepcopy(good)
    short["space"]["xyz"].pop()
    assert "24 places, and the molecule has 25 atoms" in mo.record_faults(short)[0]
    long = record("water")
    long["space"]["xyz"][1][0] -= 2
    assert "in space the bond 1-2 is 2.8" in mo.record_faults(long)[0]
    silent = record("water")
    del silent["space"]["source"]
    assert "needs `source`" in mo.record_faults(silent)[0]
    with pytest.raises(ValueError, match="no places in space"):
        mo.solid(mo.load(path("ammonia")))


@pytest.mark.parametrize("smiles, sides", [("F/C=C/F", True), ("F/C=C\\F", False)])
def test_rdkit_gives_places_with_the_hands_and_the_sides(smiles, sides):
    pytest.importorskip("rdkit")
    r = yaml.safe_load(mo.record_text("x", "x", smiles, mo.layout(smiles), solid=mo.space(smiles)))
    assert mo.record_faults(r) == []
    r["smiles"] = "F/C=C\\F" if sides else "F/C=C/F"
    assert any("in space" in f and "wrong sides" in f for f in mo.record_faults(r))


def test_the_commands(tmp_path, capsys):
    (tmp_path / "structures").mkdir()
    (tmp_path / "volumes.yaml").write_text("{}\n")
    shutil.copy(path("water"), tmp_path / "structures")
    shutil.copy(path("ammonia"), tmp_path / "structures")
    assert main(["model", "water", "--root", str(tmp_path)]) == 0
    data = json.loads(capsys.readouterr().out)
    assert [a[0] for a in data["atoms"]] == ["O", "H", "H"] and data["bonds"] == [[0, 1, 1], [0, 2, 1]]
    assert main(["model", "ammonia", "--root", str(tmp_path)]) == 1
    assert "no places in space" in capsys.readouterr().err
    pytest.importorskip("rdkit")
    assert main(["structure", "alanine", "L-alanine", "C[C@H](N)C(=O)O", "--space", "--root", str(tmp_path)]) == 0
    assert mo.load(str(tmp_path / "structures" / "alanine.yaml")).record["space"]["source"].startswith("calculated")


# ---------------------------------------------------------------------------------------------- the two programs
@needs_node
def test_space_js_has_the_same_orbitals():
    names = json.dumps(ORBITALS)
    theirs = js(f"{names}.map(o => S.cloud(o[0], o[1], o[2], 60))")
    for o, dots in zip(ORBITALS, theirs, strict=True):
        assert np.array(dots) == pytest.approx(orbitals.cloud(*o, 60), rel=1e-9, abs=1e-9)
    r = [0.0, 0.3, 2.0, 9.5]
    values = js(f"{names}.map(o => {r}.map(r => S.radial(o[0], o[1], r)))")
    for (n, l, _), row in zip(ORBITALS, values, strict=True):
        assert row == pytest.approx(orbitals.radial(n, l, r), rel=1e-12)
    for theirs, (x, nodes, c) in zip(js("S.ring(6)"), orbitals.ring(6), strict=True):
        assert (theirs["x"], theirs["nodes"]) == (pytest.approx(x), nodes)
        assert theirs["c"] == pytest.approx(c, abs=1e-12)


@needs_node
def test_space_js_has_the_same_view_and_colours():
    p = [0.3, -1.2, 2.5]
    assert js(f"S.view({p}, 35, -20)") == pytest.approx(models.view(p, 35, -20))
    q = js(f"S.place({p}, {{turn: 35, tilt: -20, cx: 0, cy: 0, scale: 2}})")
    at, z, f = models._place(p, 35, -20, (0, 0), 2)
    assert (q["x"], -q["y"], q["z"], q["f"]) == pytest.approx((*at, z, f))
    for symbol, (ball, letter) in js("S.COLOURS").items():
        e = elements.element(symbol)
        assert (ball, letter) == ("#" + e.fill, "#" + e.ink), symbol


@needs_node
def test_the_best_fit_of_the_two_carvones():
    one, two = mo.load(path("carvone-r")), mo.load(path("carvone-s"))
    moved, misfit = models.fit(one, two)
    a, b = json.dumps(mo.model(one)), json.dumps(mo.model(two))
    theirs = js(f"S.fit({a}, {b}, s => s !== 'H')")
    assert misfit == pytest.approx(theirs["misfit"], rel=1e-9) and misfit > 0.5
    assert moved == pytest.approx(np.array([x[1:] for x in theirs["molecule"]["atoms"]]), abs=1e-6)
    # a molecule fits itself after any turn
    turned = copy.deepcopy(one)
    turned.record["space"]["xyz"] = models.view(mo.solid(one)[1], 70, 40).tolist()
    assert models.fit(one, turned)[1] == pytest.approx(0, abs=1e-9)


@needs_node
@pytest.mark.parametrize("name, file", [("water", "water"), ("carvone", "carvone-r")])
def test_the_moving_figures_have_the_places_of_the_records(name, file):
    with open(os.path.join(SITE, name, "figure.js"), encoding="utf-8") as f:
        found = re.search(r"\{ atoms: \[.*?\],\s*bonds: \[.*?\]\s*\]? \}", f.read(), re.S)
    data = js(found.group(0))
    assert data == json.loads(json.dumps(mo.model(mo.load(path(file)))))


def test_benzene_has_the_measured_lengths_in_both():
    full, xyz = mo.solid(mo.load(path("benzene")))
    lengths = {round(math.dist(xyz[b.a], xyz[b.b]), 3) for b in full.bonds}
    with open(os.path.join(SITE, "benzene", "figure.js"), encoding="utf-8") as f:
        cc, ch = map(float, re.search(r"CC = ([\d.]+), CH = ([\d.]+)", f.read()).groups())
    assert sorted(lengths) == pytest.approx([ch, cc], abs=1.1e-3)


@needs_node
def test_the_figures_that_turn_pass_their_checks():
    shipped, faults = interactive.registry(os.path.join(HERE, "..", "testdata", "handbook"))
    turn = {n: f for n, f in shipped.items() if f.uses == "space"}
    assert faults == [] and set(turn) == {"water", "benzene", "carvone", "orbital"}
    assert interactive.check_models(turn) == []


# ---------------------------------------------------------------------------------------------- the still pictures
def test_a_hidden_letter_is_not_drawn(monkeypatch):
    shown = []
    monkeypatch.setattr(elements, "atom", lambda c, p, symbol, r, show: shown.append((symbol, show)))
    water = molecules.structure(path("water"))
    models.molecule(Canvas(), water, scale=1.2)
    assert sorted(shown) == [("H", "symbol"), ("H", "symbol"), ("O", "symbol")]
    shown.clear()
    models.molecule(Canvas(), water, turn=90, tilt=10, scale=1.2)
    assert sorted(shown) == [("H", "none"), ("H", "symbol"), ("O", "symbol")]


def test_a_pi_orbital_needs_a_flat_molecule():
    with pytest.raises(ValueError, match="not flat"):
        models.pi_orbital(Canvas(), mo.load(path("carvone-r")), [0.3] * 11)
    with pytest.raises(ValueError, match="5 coefficients for 6 atoms"):
        models.pi_orbital(Canvas(), mo.load(path("benzene")), [0.4] * 5)


@pytest.mark.skipif(shutil.which("tectonic") is None, reason="tectonic is not installed")
def test_the_examples_compile(tmp_path):
    _, registered = figs._load(os.path.join(EXAMPLES, "models.py"), "O2")
    names = ("fig-water-turns", "fig-carvone-hands")
    assert figs.compile_tikz("O2", [(n, make(registered[n])) for n in names], str(tmp_path)) == []
