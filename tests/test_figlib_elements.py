"""The colours of the elements: the same everywhere, apart for each kind of sight, and never colour alone."""

import pytest

from chb.figlib import Canvas, i18n, style
from chb.figlib import elements as el


def test_the_colours_pass_their_own_check():
    assert el.check() == []


def test_check_finds_a_pair_that_looks_alike(monkeypatch):
    monkeypatch.setitem(el.COMMON, "Cu", (el.COMMON["Fe"][0], "stripes"))
    faults = el.check()
    assert any("delta E" in f for f in faults)
    assert any(f.startswith("Fe and Cu: one mark") for f in faults)


def test_symbols_and_numbers():
    assert len(el.SYMBOLS) == len(set(el.SYMBOLS)) == 118
    assert [el.element(s).number for s in ("H", "Ne", "Fe", "I", "Au", "U", "Og")] == [1, 10, 26, 53, 79, 92, 118]
    for bad in ("", "Xx", "na", "NA"):
        with pytest.raises(ValueError):
            el.element(bad)


def test_the_colours_of_a_molecular_model():
    assert el.colour("H") == "#FFFFFF"
    for s, channel in (("O", 0), ("N", 2), ("Cl", 1)):
        rgb = style.rgb(el.colour(s))
        assert max(range(3), key=lambda i: rgb[i]) == channel
    assert style.luminance(el.colour("C")) < 0.1


def test_an_element_outside_the_table_has_its_family_and_its_symbol():
    assert el.colour("Zn") == el.colour("Ti") != el.colour("Si")
    with pytest.raises(ValueError, match="symbol"):
        el.atom(Canvas(), (0, 0), "Zn", show="mark")


def test_letters_on_white_can_be_read():
    for s in el.SYMBOLS:
        assert style.contrast(el.word_colour(s)) >= 4.5
    assert el.word_colour("O") == el.colour("O")


def test_an_atom_is_a_ball_with_a_symbol_or_a_mark():
    c = Canvas()
    el.atom(c, (0, 0), "Na")
    assert [it["text"] for it in c.items if it["kind"] == "label"] == [r"$\mathrm{Na}$"]
    assert el.formula("Ca", 2) == r"\mathrm{Ca}^{2+}" and el.formula("Cl", -1) == r"\mathrm{Cl}^{-}"
    for s in el.COMMON:
        c = Canvas()
        el.atom(c, (1, 2), s, r=0.1, show="mark")
        assert not any(it["kind"] == "label" for it in c.items)
        assert (len(c.items) > 1) == (el.element(s).mark != "plain")
        for it in c.items:       # the mark stays in the ball
            assert (((it["pts"] - (1, 2)) ** 2).sum(axis=1) <= 0.1 ** 2 + 1e-9).all()
    with pytest.raises(ValueError):
        el.atom(Canvas(), (0, 0), "O", show="colour")


def test_each_role_has_one_colour():
    assert len(set(el.ROLES.values())) == len(el.ROLES)
    with pytest.raises(ValueError, match="positive"):
        el.role("neutral")


def test_a_symbol_is_not_a_word_to_translate():
    c = Canvas()
    for i, s in enumerate(el.SYMBOLS):
        el.atom(c, (i, 0), s, charge=2)
    assert i18n.labels(c.picture(5, 1)) == []
