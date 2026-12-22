"""Tables and matrices (chb.figlib.table): a coloured column, a frame, entries that cancel, and a step."""

from fractions import Fraction

from chb.figlib import FULL, WIDE, figure, table

CODE = "F1"


@figure("fig-table", size=(WIDE, 1.7), kind="drawing",
        alt="A table with the columns step and slope of the chord. The steps 1, 0.1 and 0.01 give the slopes 7, 6.1 "
            "and 6.01. The column of the slopes is coloured, and the last row has a frame.")
def chords(c):
    """The slopes of three chords of x squared at x = 3 are computed and not typed."""
    steps = [Fraction(1), Fraction(1, 10), Fraction(1, 100)]
    slopes = [((3 + h) ** 2 - 9) / h for h in steps]
    t = table.Table(c, [[f"{float(h):g}", f"{float(s):g}"] for h, s in zip(steps, slopes, strict=True)],
                    head=[r"step $\Delta x$", "slope of the chord"], align="left")
    t.tint(col=1)
    t.frame(row=2)
    t.beside(2, r"near $6$")


@figure("fig-table-steps", size=(FULL, 1.3), kind="drawing",
        alt="Two matrices with an arrow between them. In the first one the second row is 2, 4 and 10. The step takes "
            "two times the first row from it, and the second matrix has the row 0, 1 and 4 there. The zero has a frame.")
def elimination(c):
    """Two states of a matrix. The second one is computed from the first, so the arrow says what was done."""
    first, second = [1, 1.5, 3], [2, 4, 10]
    new = [b - 2 * a for a, b in zip(first, second, strict=True)]
    a = table.Table(c, [[f"{x:g}" for x in first], [f"{x:g}" for x in second]], brackets=True)
    b = table.Table(c, [[f"{x:g}" for x in first], [f"{x:g}" for x in new]], brackets=True, at=(6.4, 0))
    for t in (a, b):
        t.rule(1, dash="dashed")
    b.frame(row=1, col=0)
    table.step(a, b, r"row $2$ less $2$ times row $1$")


@figure("fig-table-units", size=(WIDE, 1.0), kind="drawing",
        alt="Three cells in a row: 5.00 g, then 1 mol over 58.44 g, then 0.0856 mol. The two units g are struck.")
def units(c):
    """Entries that cancel."""
    t = table.Table(c, [["5.00", "g", r"$\times$", "1 mol", "/ 58.44", "g", "=", f"{5 / 58.44:.4f} mol"]],
                    lines=False, least=0.3, pad=0.08)
    t.strike(0, 1, color="accent")
    t.strike(0, 5, color="accent")
