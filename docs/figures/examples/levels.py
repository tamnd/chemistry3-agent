"""Energy levels (chb.figlib.levels): lines at their heights, and jumps whose numbers are computed."""

from chb.figlib import FULL, WIDE, figure, levels

CODE = "P1"

RYDBERG = 13.598      # eV, the depth of the lowest level of hydrogen


@figure("fig-levels", size=(WIDE, 3.2), kind="graph",
        alt="The levels of hydrogen on an axis from -14 to 1 eV. The level n = 1 is at -13.6 eV, and the levels from "
            "n = 2 to n = 5 come closer to zero. Three arrows end at n = 2, from n = 3, 4 and 5, with 656, 486 and 434 "
            "nm. One arrow goes from n = 1 to the grey field above zero, with 13.6 eV.")
def energy_levels(c):
    """The heights are to scale. The wavelengths and the energy at the arrows come from the levels and not from the
    text of the program. The wavelengths are the ones in a vacuum."""
    a = levels.Axis(c, -14, 1, step=2, height=6.4)
    h = a.column({f"n = {n}": -RYDBERG / n**2 for n in range(1, 6)}, width=4.6)
    a.free("free electron", x1=h.x1)
    h.jump("n = 3", "n = 2", "nm", x=0.36, at=-4.4)
    h.jump("n = 4", "n = 2", "nm", x=0.6, at=-4.4)
    h.jump("n = 5", "n = 2", "nm", x=0.84, at=-4.4)
    h.jump("n = 1", 0.0, "eV", x=0.1, at=-8)


@figure("fig-levels-even", size=(FULL, 2.6), panels=2, share=False, kind="graph",
        alt="Left: the levels of an electron in a box, at 1, 4, 9 and 16 units of energy, with two electrons in each "
            "of the lowest two and an arrow from the second to the third. Right: the first levels of the atom in equal "
            "steps, with the words not to scale.")
def levels_even(a, b):
    """Left: electrons on levels, and the jump of the highest one. Right: the same ladder of hydrogen at equal
    distances, for a figure where the order counts and not the distance."""
    box = levels.Axis(a, 0, 17, height=4.6, numbers=False)
    w = box.column({f"n = {n}": n**2 for n in range(1, 5)}, width=2.8)
    for n in (1, 2):
        w.electrons(f"n = {n}", "ud", x=0.3)
    w.jump("n = 2", "n = 3", "light", x=0.65)
    a.caption = "electrons in a box"
    ladder = {f"n = {n}": -RYDBERG / n**2 for n in range(1, 5)}
    e = levels.Axis(b, even=ladder.values(), height=4.6)
    h = e.column(ladder, width=2.8)
    h.jump("n = 4", "n = 1", x=0.2)
    h.jump("n = 2", "n = 1", x=0.6)
    b.caption = "two jumps, two lines"
