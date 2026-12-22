"""The energy levels of chb.figlib.levels: the numbers at the arrows, the heights and the places of the labels."""

import pytest

from chb.figlib import levels
from chb.figlib.tikz import Canvas


def canvas():
    return Canvas(4.25, 3.2)


def words(c) -> str:
    return " ".join(str(item) for item in c.items)


def test_convert():
    # hc/e = 1239.84198 eV nm, and 1 eV for each particle is 96.485 kJ/mol (CODATA 2018, from the exact constants)
    assert levels.convert(1, "eV", "nm") == pytest.approx(1239.84198, abs=1e-4)
    assert levels.convert(1, "eV", "kJ/mol") == pytest.approx(96.48533, abs=1e-4)
    assert levels.convert(levels.convert(2.5, "eV", "kJ/mol"), "kJ/mol", "eV") == pytest.approx(2.5)
    with pytest.raises(ValueError, match="no light"):
        levels.convert(0, "eV", "nm")


def test_spread_keeps_order_and_distance():
    out = levels.spread([0, 5, 4.9, 4.8], 0.4)
    assert out[0] == 0
    assert out[1] - out[2] == pytest.approx(0.4)
    assert out[2] - out[3] == pytest.approx(0.4)
    assert sum(out[1:]) == pytest.approx(14.7)        # the three stay around their middle
    assert levels.spread([0, 1, 2], 0.4) == [0, 1, 2]
    assert levels.spread([1.0, 1.0], 0.4) == pytest.approx([0.8, 1.2])
    assert levels.spread([]) == []


def test_heights_follow_the_energy():
    a = levels.Axis(canvas(), -14, 2, height=8)
    assert a.y(-14) == 0
    assert a.y(-6) == pytest.approx(4)
    with pytest.raises(ValueError, match="not on the axis"):
        a.y(3)


def test_jump_computes_its_label():
    c = canvas()
    h = levels.Axis(c, -14, 1).column({"n = 1": -13.6, "n = 2": -3.4, "n = 3": -1.5111})
    assert h.difference("n = 1", "n = 2") == pytest.approx(10.2)
    assert h.difference("n = 2", "n = 1") == pytest.approx(-10.2)
    assert h.difference("n = 3", "n = 2", "nm") == pytest.approx(656.4, abs=0.1)
    h.jump("n = 3", "n = 2", "nm")
    h.jump("n = 1", 0.0, "eV")
    h.jump("n = 1", "n = 2", "kJ/mol")
    text = words(c)
    assert r"656\\ \\mathrm{nm}" in text
    assert r"13.6\\ \\mathrm{eV}" in text
    assert r"984\\ \\mathrm{kJ/mol}" in text


def test_jump_stops_on_a_fault():
    h = levels.Axis(canvas(), 0, 10).column({"n = 1": 1, "n = 2": 4, "twin": 4})
    with pytest.raises(ValueError, match="no level"):
        h.jump("n = 1", "n = 7")
    with pytest.raises(ValueError, match="another level"):
        h.jump("n = 2", "twin")
    with pytest.raises(ValueError, match="no room"):
        h.jump("n = 1", "n = 2", x=1.4)


def test_arrows_step_to_the_side():
    h = levels.Axis(canvas(), 0, 10).column({"n = 1": 1, "n = 2": 4})
    first, second = h.jump("n = 1", "n = 2")[0], h.jump("n = 1", "n = 2")[0]
    assert second > first + 0.3


def test_even_ladder_says_so():
    c = canvas()
    a = levels.Axis(c, even=[-13.6, -3.4, -1.5], height=5)
    assert a.y(-3.4) - a.y(-13.6) == pytest.approx(a.y(-1.5) - a.y(-3.4))
    assert "not to scale" in words(c)
    with pytest.raises(ValueError, match="two levels"):
        levels.Axis(canvas(), even=[1, 1])


def test_columns_do_not_overlap():
    a = levels.Axis(canvas(), -60, 1)
    one, two = a.column({"n = 1": -13.6}), a.column({"n = 1": -54.4}, labels="left")
    assert two.x0 > one.x1 + 1


def test_axis_and_electrons_stop_on_a_fault():
    with pytest.raises(ValueError, match="unit"):
        levels.Axis(canvas(), 0, 1, unit="J")
    with pytest.raises(ValueError, match="higher"):
        levels.Axis(canvas(), 1, 0)
    a = levels.Axis(canvas(), 0, 10)
    with pytest.raises(ValueError, match="labels"):
        a.column({"n = 1": 1}, labels="up")
    with pytest.raises(ValueError, match="one orbital"):
        a.column({"n = 1": 1}).electrons("n = 1", "udu")


@pytest.mark.parametrize(("span", "step"), [(15, 2), (1, 0.2), (3200, 500), (0.04, 0.01)])
def test_step(span, step):
    assert levels._step(span) == pytest.approx(step)
