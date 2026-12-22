"""A table or a matrix as a picture: coloured columns, frames, struck entries, and arrows between two states.

    from chb.figlib import WIDE, figure, table

    @figure("f1-04-chord-table", size=(WIDE, 1.8), kind="drawing", alt="...")
    def chord_table(c):
        t = table.Table(c, [["1", "7"], ["0.1", "6.1"], ["0.01", "6.01"]], head=[r"$\\Delta x$", "slope"])
        t.tint(col=1)
        t.frame(row=2)

The picture is for a table that the text works on: a column that goes away, two entries that cancel, one row that
becomes another. A table that only holds data is a table of the text and not a picture. The cells are strings, and
mathematics stands between dollar signs, as in the text. Rows and columns count from 0, and the head and the names at
the left are outside the count. The sizes are in cm.
"""

from __future__ import annotations

from collections.abc import Sequence

from . import style
from .tikz import BACK, FILL, MARK, Canvas, text_size, tint

ALIGN = ("left", "center", "right")

class Table:
    """The cells `rows` with their upper left corner at `at`. `head` names the columns and `left` names the rows.
    `widths` are the widths of the columns, else each is as wide as its longest text and at least `least`. `align` is
    one word or one for each column. `lines` draws a line under the head and under the last row, and `brackets` draws the
    brackets of a matrix. `pad` is the space beside the text of a cell."""

    def __init__(self, c: Canvas, rows: Sequence[Sequence[str]], head: Sequence[str] | None = None,
                 left: Sequence[str] | None = None, widths: Sequence[float] | None = None, height: float = 0.55,
                 at=(0.0, 0.0), align: str | Sequence[str] = "center", lines: bool = True, brackets: bool = False,
                 least: float = 0.8, pad: float = 0.22):
        self.rows = [[str(x) for x in row] for row in rows]
        if not self.rows or not self.rows[0]:
            raise ValueError("a table has one cell or more")
        n = len(self.rows[0])
        if any(len(row) != n for row in self.rows):
            raise ValueError("the rows of a table have the same number of cells")
        if head is not None and len(head) != n:
            raise ValueError(f"{len(head)} names for {n} columns")
        if left is not None and len(left) != len(self.rows):
            raise ValueError(f"{len(left)} names for {len(self.rows)} rows")
        if widths is not None and len(widths) != n:
            raise ValueError(f"{len(widths)} widths for {n} columns")
        self.align = [align] * n if isinstance(align, str) else list(align)
        if len(self.align) != n or any(a not in ALIGN for a in self.align):
            raise ValueError('align is "left", "center" or "right", for all columns or for each one')
        self.c, self.height, self.at, self.pad, self.brackets = c, height, at, pad, brackets
        c.fixed = 1.0
        full = [[*([head[j]] if head is not None else []), *(row[j] for row in self.rows)] for j in range(n)]
        self.widths = list(widths) if widths is not None else [max(least, _wide(col) + 2 * pad) for col in full]
        self.x = [at[0]]
        for w in self.widths:
            self.x.append(self.x[-1] + w)
        self.top = at[1] - (height if head is not None else 0)       # the upper edge of row 0
        self.bottom = self.top - height * len(self.rows)
        for i, row in enumerate(self.rows):
            for j, words in enumerate(row):
                self._write(words, j, self.y(i))
        for j, words in enumerate(head or ()):
            self._write(words, j, self.top + height / 2)
        for i, words in enumerate(left or ()):
            c.text((at[0] - 0.12 - 0.12 * brackets, self.y(i)), words, pos="left", gap=1)
        if lines and not brackets:
            for y in ([at[1], self.top] if head is not None else [self.top]) + [self.bottom]:
                c.path([(self.x[0], y), (self.x[-1], y)], color="ink", width=style.AXIS)
        if brackets:
            for x, s in ((self.x[0], 1), (self.x[-1], -1)):
                c.path([(x + s * 0.12, self.top), (x, self.top), (x, self.bottom), (x + s * 0.12, self.bottom)],
                       color="ink", width=style.VECTOR)

    def _write(self, words: str, j: int, y: float):
        x = {"left": self.x[j] + self.pad, "center": (self.x[j] + self.x[j + 1]) / 2, "right": self.x[j + 1] - self.pad}
        side = {"left": "right", "center": "center", "right": "left"}[self.align[j]]
        if words:
            self.c.text((x[self.align[j]], y), words, pos=side, gap=0)

    def y(self, row: int) -> float:
        """The height of the middle of a row."""
        return self.top - self.height * (row + 0.5)

    def center(self, row: int, col: int) -> tuple[float, float]:
        """The middle of a cell, for an arrow or a label of your own."""
        self._box(row, col)
        return (self.x[col] + self.x[col + 1]) / 2, self.y(row)

    def _box(self, row, col) -> tuple[float, float, float, float]:
        """The rectangle x0, x1, y0, y1 of a row, of a column or of a cell. A pair (a, b) is a range with both ends."""
        out = []
        for value, size, what in ((row, len(self.rows), "row"), (col, len(self.widths), "column")):
            a, b = (0, size - 1) if value is None else value if isinstance(value, tuple) else (value, value)
            if not 0 <= a <= b < size:
                raise ValueError(f"there is no {what} {value} in a table with {size}")
            out.append((a, b))
        (r0, r1), (c0, c1) = out
        return self.x[c0], self.x[c1 + 1], self.top - self.height * (r1 + 1), self.top - self.height * r0

    def tint(self, row=None, col=None, color: str = "accent", k: float = style.REGION):
        """A light field behind a row, a column or a cell. A pair (a, b) is a range with both ends."""
        x0, x1, y0, y1 = self._box(row, col)
        self.c.path([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color=None, closed=True, fill=tint(color, k), layer=BACK)

    def frame(self, row=None, col=None, color: str = "accent"):
        """A line round a row, a column or a cell. A pair (a, b) is a range with both ends."""
        x0, x1, y0, y1 = self._box(row, col)
        d, e = 0.04, 0.16 if self.brackets else 0.04            # clear of the brackets of a matrix
        self.c.path([(x0 + e, y0 + d), (x1 - e, y0 + d), (x1 - e, y1 - d), (x0 + e, y1 - d)], color=color, closed=True,
                    width=style.CURVE, layer=MARK)

    def strike(self, row: int, col: int, color: str = "ink"):
        """A line through the text of a cell: the entry cancels."""
        x, y = self.center(row, col)
        half, h = text_size(self.rows[row][col])[0] / 2, 0.15
        x = {"left": self.x[col] + self.pad + half, "center": x,
             "right": self.x[col + 1] - self.pad - half}[self.align[col]]
        w = half + 0.08
        self.c.path([(x - w, y - h), (x + w, y + h)], color=color, width=style.VECTOR, layer=MARK)

    def rule(self, after: int, dash: str = "solid"):
        """An upright line after a column, as before the right side of a set of equations."""
        self._box(None, after)
        self.c.path([(self.x[after + 1], self.top), (self.x[after + 1], self.bottom)], color="muted", width=style.CTRL,
                    dash=dash, layer=FILL)

    def beside(self, row: int, words: str, color: str = "ink"):
        """Words at the right of a row, as the step that made it."""
        self._box(row, None)
        self.c.text((self.x[-1] + 0.15, self.y(row)), words, pos="right", color=color, gap=1)


def step(a: Table, b: Table, words: str = "", color: str = "ink"):
    """An arrow from the table a to the table b, with the words of the step at the arrow. b stands at the right of a or
    below it."""
    if b.x[0] > a.x[-1]:
        y = (max(a.bottom, b.bottom) + min(a.top, b.top)) / 2
        p, q, pos = (a.x[-1] + 0.15, y), (b.x[0] - 0.15, y), "above"
    elif max(b.top, b.at[1]) < a.bottom:
        x = (max(a.x[0], b.x[0]) + min(a.x[-1], b.x[-1])) / 2
        p, q, pos = (x, a.bottom - 0.1), (x, b.at[1] + 0.1), "right"
    else:
        raise ValueError("the second table stands at the right of the first one or below it")
    a.c.path([p, q], color=color, width=style.VECTOR, arrow="->")
    if words:
        a.c.text(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), words, pos=pos, gap=2.5)


def _wide(texts: Sequence[str]) -> float:
    """The width of the longest text, in cm."""
    return max(text_size(t)[0] for t in texts)
