"""Tests of the groups of electrons round an atom (chb/figlib/domains.py): the five arrangements, the lone pairs of a
record, the sum of the dipole arrows, and the lobe of the moving figures (site/figures/space.js).

    uv run pytest tests/test_domains.py
"""

from __future__ import annotations

import itertools
import math
import re

import numpy as np
import pytest
from test_models import js, needs_node, path

from chb import molecule as mo
from chb.figlib import Canvas, domains, elements, models

# the least energies of 2 to 6 equal points on a sphere (the problem of J. J. Thomson), and the angles that they make
LEAST = {2: 0.5, 3: 1.732050808, 4: 3.674234614, 5: 6.474691495, 6: 9.985281374}
ANGLES = {2: {180}, 3: {120}, 4: {109.471}, 5: {90, 120, 180}, 6: {90, 180}}


def angles(points) -> set[float]:
    return {round(domains._angle(u, v), 3) for u, v in itertools.combinations(points, 2)}


@pytest.mark.parametrize("n", LEAST)
def test_the_arrangements_have_the_least_energy(n):
    bonds, lone = domains.directions(n)
    assert len(bonds) == n and len(lone) == 0
    assert np.linalg.norm(bonds, axis=1) == pytest.approx(1)
    assert domains.energy(bonds) == pytest.approx(LEAST[n], abs=1e-8)
    assert angles(bonds) == ANGLES[n]
    assert domains.energy(domains.spread([], n)) == pytest.approx(LEAST[n], abs=1e-6)     # and the search finds it


def test_each_name_has_its_picture():
    for n, lone in domains.NAMES:
        bonds, free = domains.directions(n, lone)
        assert (len(bonds), len(free)) == (n - lone, lone)
        assert domains.energy([*bonds, *free]) == pytest.approx(LEAST[n], abs=1e-8)
        c = Canvas()
        domains.groups(c, n, lone)
        assert sum("circle" in it for it in c.items) == 1 + n - lone + 2 * lone       # balls, and electrons
    assert domains.names(5, 1) == ("trigonal bipyramidal", "seesaw")
    assert angles(domains.directions(5, 3)[0]) == {180} and angles(domains.directions(6, 2)[0]) == {90, 180}
    assert angles(domains.directions(5, 2)[0]) == {90, 180}                           # the T
    for wrong in ((1, 0), (4, 3), (7, 0)):
        with pytest.raises(ValueError, match="no shape has"):
            domains.directions(*wrong)


def test_the_lone_pairs_of_a_record():
    water, straight = (mo.load(path(x)) for x in ("water", "carbon-dioxide"))
    (found, single), = domains.lone(water).values()
    assert len(found) == 2 and single == 0
    p = np.array(mo.solid(water)[1])
    away = -(p[1] + p[2] - 2 * p[0])
    assert found @ away == pytest.approx([found[0] @ away] * 2, abs=1e-4) and found[0] @ away > 0
    assert found[0, 2] == pytest.approx(-found[1, 2], abs=1e-4)                       # one before, one behind the page
    assert domains.lone(straight) == {} and set(domains.lone(straight, "all")) == {1, 3}
    assert set(domains.lone(straight, [3])) == {3} and domains.lone(straight, ()) == {}
    methyl = mo.read("[CH3]")          # a flat radical: a single electron
    a = 1.08 * np.stack([[math.cos(t), math.sin(t), 0] for t in np.radians([0, 120, 240])])
    methyl.record = {"space": {"xyz": [[0, 0, 0], *a.tolist()]}}
    (found, single), = domains.lone(methyl).values()
    assert single == 1 and abs(found[0, 2]) == pytest.approx(1, abs=1e-6)


def test_the_arrows_of_water_add_and_those_of_carbon_dioxide_cancel():
    water, straight = mo.load(path("water")), mo.load(path("carbon-dioxide"))
    assert domains.angle(water, 2, 1, 3) == pytest.approx(104.48, abs=0.02)
    total = domains.dipole(water, {(1, 2): 1.51, (1, 3): 1.51})
    assert np.linalg.norm(total) == pytest.approx(2 * 1.51 * math.cos(math.radians(104.48 / 2)), abs=1e-3)
    assert total[1] < 0                                                               # from O to the side of the H
    assert domains.dipole(straight, {(1, 2): 1, (3, 2): 1}) == pytest.approx([0, 0, 0], abs=1e-12)


def drawn(mol, **kw) -> Canvas:
    c = Canvas()
    domains.molecule(c, mol, **kw)
    return c


def test_a_molecule_with_arrows_and_an_angle():
    water, straight = mo.load(path("water")), mo.load(path("carbon-dioxide"))

    def arrows(c):
        return [it for it in c.items if it.get("arrow")]

    c = drawn(water, angles=[(2, 1, 3)], arrows={(1, 2): 1.51, (1, 3): 1.51}, total=True)
    assert [it["color"] for it in arrows(c)] == ["ink", "ink", "accent"]
    assert "$104.5^\\circ$" in [it["text"] for it in c.items if it["kind"] == "label"]
    texts = [it["text"] for it in drawn(water, angles=[(2, 1, 3, "\\theta")]).items if it["kind"] == "label"]
    assert "$\\theta$" in texts
    both = arrows(drawn(straight, arrows={(1, 2): 1.0, (3, 2): 1.0}, total=True))
    assert len(both) == 2                                                             # no sum, so no third arrow
    assert np.sign(both[0]["pts"][0][1]) == np.sign(both[1]["pts"][0][1]) == 1        # both above the molecule
    with pytest.raises(ValueError, match="from its negative end"):
        drawn(water, arrows={(2, 1): -1.51})
    with pytest.raises(ValueError, match="straight angle"):
        drawn(straight, angles=[(1, 2, 3)])


def test_the_outline_of_a_lobe():
    points = domains.outline((0, 0), (3, 0), 1.0)
    r = np.linalg.norm(points[1:] - [3, 0], axis=1)
    assert r == pytest.approx(1) and tuple(points[0]) == (0, 0)
    for t in (points[1], points[-1]):                                             # the sides touch the round end
        assert t @ (t - [3, 0]) == pytest.approx(0, abs=1e-9)
    assert np.linalg.norm(domains.outline((0, 0), (0.5, 0), 1.0) - [0.5, 0], axis=1) == pytest.approx(1)


@needs_node
@pytest.mark.parametrize("electrons", [1, 2])
def test_space_js_has_the_same_lobe(electrons):
    d = domains._unit([1, 2, -0.5])
    piece = js(f"S.lobe([0.1, 0.2, 0.3], {d.tolist()}, {{turn: 30, tilt: 10, cx: 0, cy: 0, scale: 50}}, "
               f"x => x.toFixed(4), {electrons})")
    width = domains.WIDTH if electrons == 2 else domains.ONE
    p = np.array([0.1, 0.2, 0.3])
    tip, _, _ = models._place(p + 0.1 * d, 30, 10, (0, 0), 50)
    mid, z, f = models._place(p + (domains.LENGTH - width) * d, 30, 10, (0, 0), 50)
    ours = domains.outline(tip, mid, 50 * f * width)
    x = [float(v) for v in re.findall(r"-?\d+\.\d+", re.search(r'd="([^"]+)"', piece["svg"])[1])]
    assert piece["z"] == pytest.approx(z) and piece["svg"].count("<circle") == electrons
    assert x[:2] == pytest.approx([tip[0], -tip[1]], abs=1e-3) and x[4] == pytest.approx(50 * f * width, abs=1e-3)
    theirs = {(round(a, 2), round(-b, 2)) for a, b in (x[2:4], x[-2:])}
    assert theirs == {tuple(np.round(q, 2)) for q in (ours[1], ours[-1])}


def test_a_ball_with_no_element():
    c = Canvas()
    domains.groups(c, 2, centre="A", ends=["X", "Cl"], turn=0, tilt=0)
    assert {it["text"] for it in c.items if it["kind"] == "label"} >= {"$\\mathrm{A}$", "$\\mathrm{X}$"}
    assert "#" + elements.element("Cl").fill in {it.get("fill") for it in c.items}
    with pytest.raises(ValueError, match="1 symbols for 2 bonds"):
        domains.groups(c, 2, ends=["X"])
