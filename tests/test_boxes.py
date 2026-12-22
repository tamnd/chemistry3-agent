"""Tests of the orbital boxes (chb.figlib.boxes).

    uv run pytest tests/test_boxes.py
"""

from __future__ import annotations

import pytest

from chb.figlib import Fig, boxes, make
from chb.figlib.tikz import Canvas


def test_a_configuration_is_read_and_counted():
    assert boxes.read("[Ar] 3d6 4s2") == ("Ar", {"3d": 6, "4s": 2})
    assert boxes.electrons("[Ar] 3d6 4s2") == 26 and boxes.electrons("1s2 2s1") == 3 and boxes.electrons("") == 0


@pytest.mark.parametrize("text, words", [
    ("1s3", "has 2 places"), ("2d1", "is no subshell"), ("1p1", "is no subshell"), ("[Mn] 4s1", "is no core"),
    ("2s1 2s1", "stands twice"), ("[Ne] 2p6", "it is in .Ne."), ("2p", "with its electrons")])
def test_a_wrong_configuration(text, words):
    with pytest.raises(ValueError, match=words):
        boxes.read(text)


@pytest.mark.parametrize("species, n", [("H", 1), ("Fe", 26), ("Fe^2+", 24), ("Na^+", 10), ("Cl-", 18), ("S^2-", 18)])
def test_the_electrons_of_an_ion(species, n):
    assert boxes.electrons_of(species) == n


def test_the_order_of_the_rule():
    assert boxes.ORDER[:19] == "1s 2s 2p 3s 3p 4s 3d 4p 5s 4d 5p 6s 4f 5d 6p 7s 5f 6d 7p".split()
    for core, n in boxes.CORES.items():       # each noble gas ends a full p subshell, or 1s2
        last = list(boxes.ground(n).items())[-1]
        assert last[1] == 2 * boxes.places(last[0]) and (last[0][1] == "p" or core == "He")
    assert boxes.ground(26) == {"1s": 2, "2s": 2, "2p": 6, "3s": 2, "3p": 6, "4s": 2, "3d": 6}


def test_one_in_each_box_first():
    assert boxes.fill(2, 3) == ["u", "u", ""] and boxes.fill(4, 3) == ["ud", "u", "u"]
    assert boxes.fill(6, 3) == ["ud"] * 3


@pytest.mark.parametrize("config, arrows, rules", [
    ({"2p": 2}, ["u", "u", ""], ["order"]), ({"1s": 2}, ["uu"], ["pauli"]), ({"1s": 3}, ["udu"], ["pauli"]),
    ({"1s": 2, "2s": 2, "2p": 2}, ["ud", "", ""], ["hund"]), ({"1s": 2, "2s": 2, "2p": 2}, ["u", "d", ""], ["hund"]),
    ({"1s": 2, "2s": 2, "2p": 3}, ["u", "u", "u"], []), ({"1s": 2, "2s": 2, "2p": 3}, ["d", "d", "d"], [])])
def test_the_rules_that_a_picture_breaks(config, arrows, rules):
    last = list(config)[-1]
    hands = {s: boxes.fill(n, boxes.places(s)) for s, n in config.items()} | {last: arrows}
    assert boxes.broken(config, hands) == rules


def test_the_electrons_fit_the_atom():
    with pytest.raises(ValueError, match="has 7 electrons, and O has 8"):
        boxes.draw(Canvas(), "[He] 2s2 2p3", of="O")
    boxes.draw(Canvas(), "[Ar] 3d5", of="Fe^3+")


def test_a_wrong_picture_must_say_so():
    c = Canvas()
    for arrows, words in (("uu - -", "wrong=True"), ("ud - -", "excited=True"), ("u u", "are not 3 boxes"),
                          ("u u u", "are 3 electrons")):
        with pytest.raises(ValueError, match=words):
            boxes.draw(c, "[He] 2s2 2p2", of="C", arrows={"2p": arrows})
    with pytest.raises(ValueError, match="two equal arrows"):
        boxes.draw(c, "[He] 2s2 2p2", arrows={"2p": "uu - -"}, excited=True)
    assert boxes.draw(c, "[He] 2s2 2p2", arrows={"2p": "uu - -"}, wrong=True).broken == ["pauli", "hund"]
    assert boxes.draw(c, "[He] 2s2 2p2", arrows={"2p": "ud - -"}, excited=True).broken == ["hund"]


def test_the_places_of_the_boxes():
    d = boxes.draw(Canvas(), "[He] 2s2 2p4", of="O")
    assert d.box("2p", 2)[0] - d.box("2p", 1)[0] == pytest.approx(boxes.SIDE)
    up = boxes.draw(Canvas(), "1s2 2s2 2p6 3s2 3p6 3d6 4s2", of="Fe", by="energy")
    assert up.box("3d")[1] > up.box("4s")[1] > up.box("3p")[1] > up.box("3s")[1]
    part = boxes.draw(Canvas(), "1s2 2s2 2p4", of="O", only=("2p",), empty=("3s",))
    assert {s for s, _ in part.middle} == {"2p"}
    with pytest.raises(ValueError, match="is not empty"):
        boxes.draw(Canvas(), "[Ne] 3s1", empty=("2p",))


def test_the_electron_that_stands_out():
    config = ["ud", "u", "u"]
    assert boxes._marked(config, (4,), "2p") == [[False, True], [False], [False]]
    assert boxes._marked(config, (1, 2), "2p") == [[True, False], [True], [False]]
    with pytest.raises(ValueError, match="no electron 5"):
        boxes._marked(config, (5,), "2p")


def test_the_picture():
    tikz = make(Fig("a", lambda c: boxes.draw(c, "[Ar] 3d6 4s2", of="Fe", counts=True), size=(4.25, 1.0)))
    assert r"3\mathrm{d}^{6}" in tikz and r"[\mathrm{Ar}]" in tikz
