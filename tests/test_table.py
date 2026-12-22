"""The tables of chb.figlib.table: the places of the cells, the ranges, and the faults."""

import pytest

from chb.figlib import table
from chb.figlib.tikz import Canvas


def canvas():
    return Canvas()


def texts(c) -> dict[str, tuple]:
    return {i["text"]: tuple(i["p"]) for i in c.items if i["kind"] == "label"}


def last(c) -> list[tuple]:
    """The corners of the shape that came last."""
    return [tuple(p) for p in c.items[-1]["pts"]]


def test_the_places_of_the_cells():
    c = canvas()
    t = table.Table(c, [["a", "b"], ["d", "e"]], head=["x", "y"], left=["one", "two"], widths=[2, 3], height=0.5)
    assert t.x == [0, 2, 5]
    assert (t.top, t.bottom) == (-0.5, -1.5)
    assert t.center(1, 1) == pytest.approx((3.5, -1.25))
    where = texts(c)
    assert where["e"] == pytest.approx((3.5, -1.25))
    assert where["y"] == pytest.approx((3.5, -0.25))
    assert where["two"][0] < 0
    assert len([i for i in c.items if i["kind"] == "path"]) == 3        # over the head, under it and at the end


def test_a_column_is_as_wide_as_its_longest_text():
    t = table.Table(canvas(), [["a", "a long name of a substance"]], least=0.8)
    assert t.widths[0] == pytest.approx(0.8)
    assert t.widths[1] > 2


def test_tint_and_frame_take_a_range():
    c = canvas()
    t = table.Table(c, [["1", "2", "3"], ["4", "5", "6"]], widths=[1, 1, 1], height=0.5)
    t.tint(col=(1, 2))
    assert last(c) == [(1, -1), (3, -1), (3, 0), (1, 0)]
    t.frame(row=1, col=0)
    xs, ys = zip(*last(c), strict=True)
    assert 0 < min(xs) and max(xs) < 1 and -1 < min(ys) and max(ys) < -0.5
    for bad in ({"row": 2}, {"col": 3}, {"col": (2, 1)}, {"row": -1}):
        with pytest.raises(ValueError, match="there is no"):
            t.frame(**bad)


@pytest.mark.parametrize("align", table.ALIGN)
def test_a_struck_entry_has_its_line_on_the_text(align):
    c = canvas()
    t = table.Table(c, [["g"]], widths=[4], align=align)
    t.strike(0, 0)
    (x0, y0), (x1, y1) = last(c)
    middle = (x0 + x1) / 2
    assert (y0 + y1) / 2 == pytest.approx(t.y(0))
    assert {"left": middle < 1, "center": abs(middle - 2) < 1e-9, "right": middle > 3}[align]


def test_the_faults():
    c = canvas()
    for rows, more in (([], {}), ([["1", "2"], ["3"]], {}), ([["1"]], {"head": ["a", "b"]}), ([["1"]], {"left": []}),
                       ([["1"]], {"widths": [1, 2]}), ([["1"]], {"align": "middle"})):
        with pytest.raises(ValueError):
            table.Table(c, rows, **more)


def test_the_step_between_two_tables():
    c = canvas()
    a = table.Table(c, [["1"]], widths=[1], brackets=True)
    right = table.Table(c, [["2"]], widths=[1], at=(3, 0), brackets=True)
    table.step(a, right, "times two")
    arrow = [i for i in c.items if i["kind"] == "path" and i["arrow"]][-1]
    assert arrow["pts"][0][0] > 1 and arrow["pts"][1][0] < 3
    below = table.Table(c, [["3"]], widths=[1], at=(0, -2))
    table.step(a, below)
    arrow = [i for i in c.items if i["kind"] == "path" and i["arrow"]][-1]
    assert arrow["pts"][0][1] > arrow["pts"][1][1] > -2
    with pytest.raises(ValueError, match="at the right"):
        table.step(a, table.Table(c, [["4"]], widths=[1], at=(0.5, 0)))
