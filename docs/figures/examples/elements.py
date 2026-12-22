"""The colours of the elements (chb.figlib.elements): the common elements, their marks and the roles."""

from chb.figlib import FULL, figure
from chb.figlib import elements as el

CODE = "P2"


@figure("fig-element-colours", size=(FULL, 1.75),
        alt="Sixteen balls in two rows, one for each common element, with the symbol in the ball and a small ball with "
            "the mark of the element beside it.")
def element_colours(c):
    """The sixteen common elements. Each has a colour, a symbol for a large ball, and a mark for a small one."""
    for i, s in enumerate(el.COMMON):
        x, y = 1.9 * (i % 8), -1.5 * (i // 8)
        el.atom(c, (x, y), s, r=0.5)
        el.atom(c, (x + 0.85, y), s, r=0.22, show="mark")
