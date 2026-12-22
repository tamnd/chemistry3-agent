"""Examples of the sets of the chemistry kit (chb.figlib.chem): the periodic table, glassware, metal crystals."""

import os

from chb.figlib import FULL, Camera, figure
from chb.figlib import chem as ch
from chb.figlib import physics as pl

CODE = "P2"
DATA = os.path.join(os.path.dirname(__file__), "data")


@figure("fig-periodic-table", size=(FULL, 3.4),
        alt="The periodic table with the first ionization energy of each element in five steps of one colour. The "
            "energy rises from left to right and falls from top to bottom. Helium has the highest value.")
def periodic_table(c):
    """The first ionization energy on the periodic table, from the values of the NIST Atomic Spectra Database. In
    general it rises along a period and falls down a group, with exceptions such as boron after beryllium. The
    elements from 109 on have no value there."""
    table = pl.read_table(os.path.join(DATA, "ionization-energy.csv"))
    symbols = ch.SYMBOLS
    values = {symbols[int(n) - 1]: e for n, e in zip(table["number"], table["energy"], strict=True)}
    ch.ptable(c, values, steps=(3, 6, 8, 10, 14, 25), title="first ionization energy (eV)")


@figure("fig-glassware", size=(FULL, 3.5), panels=2, ratios=(2, 5),
        alt="Two drawings. A burette on a stand over a conical flask, for a titration. A round flask on a heater with "
            "a still head, a thermometer, a sloping condenser and a flask that takes the liquid, for a distillation.")
def glassware(a, b):
    """The apparatus of a titration and of a simple distillation. The burette has given 12.5 mL, so the flask holds the
    25 mL of the start and these 12.5 mL. In the condenser the water goes in at the low end."""
    glass, given = ch.glass, 12.5
    flask = glass.conical_flask(a, (0, 0), 250, liquid=25 + given)
    burette = glass.burette(a, flask.port("mouth") - (0, 1.2), 50, reading=given, length=20)
    glass.stand(a, 6.5, 0, 39, clamps=[burette.port("clamp")], width=11)
    a.text((6.5, burette.port("side")[1]), "burette", pos="right", gap=5)
    a.text((0, -0.7), "conical flask", pos="below", gap=4)
    a.caption = "titration"

    pot = glass.round_flask(b, (0, 0), 250, liquid=110)
    glass.heater(b, (0, 0.05))
    top = glass.still(b, pot.port("mouth"))
    end = top.port("end")
    glass.conical_flask(b, (end[0], end[1] - 9.6), 100, liquid=30)
    b.text(top.port("thermometer"), "thermometer", pos="right", gap=6)
    b.text(top.port("condenser"), "condenser", pos="above right", gap=4)
    b.text(top.port("water in"), "water in", pos="below left", gap=2)
    b.text(top.port("water out"), "water out", pos="above", gap=3)
    b.caption = "distillation"


@figure("fig-crystals-metals", size=(FULL, 2.4), panels=3, view=(-62, 18),
        alt="Three cells of metals: iron with two atoms, copper with four, magnesium with two. Below each one, the "
            "number of neighbours and the part of the space that the balls fill.")
def crystals_metals(a, b, c):
    """The cells of iron, copper and magnesium, drawn from their lattices. The library counts the neighbours and the
    part of the space that balls fill when they touch. The cell of magnesium has the height for balls that touch, not a
    measured one."""
    c.camera = Camera(-20, 16)
    for canvas, crystal, s in ((a, ch.bcc("Fe"), "Fe"), (b, ch.fcc("Cu"), "Cu"), (c, ch.hcp("Mg"), "Mg")):
        ch.crystal(canvas, crystal, r=0.17)
        n, _, _ = ch.neighbours(crystal)
        canvas.caption = f"${ch.tex(s)}$, ${n}$ neighbours, ${100 * ch.packing(crystal):.0f}\\%$"
