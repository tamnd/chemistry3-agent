"""Examples of the chemistry kit (chb.figlib.chem): the three views, beakers, gases and crystals."""

from chb.figlib import FULL, WIDE, figure
from chb.figlib import chem as ch

CODE = "P2"


@figure("fig-three-views-salt", size=(FULL, 1.8), panels=3,
        alt="Three panels. A beaker with a clear liquid. Eight sodium ions and eight chloride ions far apart. The "
            "equation of salt that dissolves, with the amounts.")
def three_views_salt(see, do, symbols):
    """The three views of salt in water. One ball stands for 0.01 mol, so 0.08 mol of salt gives eight ions of each
    kind. The library counts them, and an equation that is not balanced is an error."""
    ch.three_views(see, do, symbols)
    ch.beaker(see, 3.0, 0.9, 6.0, 7.2, volume=100, marks=(50, 100))
    ions = ch.from_amounts({"Na+": 0.08, "Cl-": 0.08}, each=0.01)
    ch.box(do, 0, 0, 10, 9, fill="accent!14")
    ch.fill(do, ch.Vessel((0.1, 2.0, 9.9, 8.9)), ions, r=0.7, seed=4, show="symbol")
    ch.not_to_scale(do, (5, 1.6), water=True)
    states = {"NaCl": "s", "Na+": "aq", "Cl-": "aq"}
    ch.conserved({"NaCl": 1}, {"Na+": 1, "Cl-": 1})
    symbols.label((5, 7.4), ch.terms({"NaCl": 1}, states), pos="center")
    symbols.arrow((5, 6.6), (5, 5.3))
    symbols.label((5, 4.5), ch.terms({"Na+": 1, "Cl-": 1}, states), pos="center")
    symbols.label((5, 2.0), r"n = 0.08\,\mathrm{mol}", pos="center")


@figure("fig-gas-reaction", size=(FULL, 2.4), panels=2,
        alt="Two boxes of the same size. Before: four nitrogen molecules and nine hydrogen molecules. After: six "
            "ammonia molecules and one nitrogen molecule.")
def gas_reaction(a, b):
    """Nitrogen and hydrogen before and after the reaction. The reaction stops when the hydrogen is used up, and the
    library checks that both boxes have the same atoms."""
    before = {"N2": 4, "H2": 9}
    after = ch.react(before, {"N2": 1, "H2": 3}, {"NH3": 2})
    for c, contents, seed in ((a, before, 3), (b, after, 8)):
        v = ch.box(c, 0, 0, 12, 6)
        ch.fill(c, v, contents, r=0.5, seed=seed)
        ch.key(c, (1.6, -1.2), contents, step=6, count=True)
        ch.not_to_scale(c, (6, -2.7))
        c.view(0, 12, -3.1, 6)
    a.caption, b.caption = "before", "after"


@figure("fig-states", size=(FULL, 2.0), panels=3,
        alt="Three boxes with twenty argon atoms each: in rows, close with no order, and far apart.")
def states(a, b, c):
    """The same twenty atoms of argon as a solid, a liquid and a gas. In the liquid the atoms touch: there is no wide
    empty space between them. The top of the liquid follows from the number of atoms."""
    for canvas, state in ((a, "solid"), (b, "liquid"), (c, "gas")):
        v = ch.box(canvas, 0, 0, 6.6, 7)
        ch.fill(canvas, v, {"Ar": 20}, r=0.5, state=state, seed=2, show="symbol")
        canvas.caption = state
    ch.not_to_scale(a, (3.3, 6.2))


@figure("fig-pressure-count", size=(WIDE, 1.9), panels=3,
        alt="Three boxes of the same volume at 1, 2 and 3 bar with four, eight and twelve molecules of oxygen.")
def pressure_count(a, b, c):
    """A gas at 298 K in the same volume of 1 litre at three pressures. The amount follows from pV = nRT, and the
    number of balls from the amount."""
    each = ch.gas_amount(1.0, 1.0, 298) / 4
    for canvas, p in ((a, 1.0), (b, 2.0), (c, 3.0)):
        n = ch.gas_amount(p, 1.0, 298)
        v = ch.box(canvas, 0, 0, 8, 7)
        ch.fill(canvas, v, ch.from_amounts({"O2": n}, each), r=0.5, seed=5)
        canvas.caption = f"${p:g}\\,\\mathrm{{bar}}$, ${1000 * n:.0f}\\,\\mathrm{{mmol}}$"
        canvas.view(0, 8, -1.2, 7)
    ch.not_to_scale(b, (4, -0.7))


@figure("fig-dilution", size=(FULL, 2.0), panels=3, ratios=(5, 5, 3),
        alt="Two beakers with the same four copper ions and four sulfate ions, in 50 mL and in 100 mL, and the key.")
def dilution(a, b, names):
    """The same amount of copper sulfate in 50 mL and in 100 mL of solution. The number of ions stays, and the
    concentration is one half."""
    amount = {"Cu^2+": 0.004, "SO4^2-": 0.004}
    ions = ch.from_amounts(amount, each=0.001)
    for c, volume in ((a, 50), (b, 100)):
        v = ch.beaker(c, 0, 0, 11, 11, volume=volume, marks=(50, 100))
        ch.fill(c, v, ions, r=0.5, seed=3)
        c.caption = f"${1000 * amount['Cu^2+'] / volume:.2f}\\,\\mathrm{{mol/L}}$"
    ch.key(names, (0, 7), ions, r=0.5, step=3, down=True)
    ch.not_to_scale(names, (-1.4, 1.2), pos="right", water=True, line=1.2)
    names.view(-1.6, 5, 0, 11)
    names.caption = "key"


@figure("fig-crystal-salt", size=(WIDE, 2.6), panels=2, view=(-62, 18), ratios=(2, 1),
        alt="The cell of sodium chloride, with chloride ions on the corners and faces and sodium ions between them, "
            "and the count of four ions of each kind.")
def crystal_salt(a, b):
    """The cell of sodium chloride, drawn from its lattice. The library counts the ions that belong to the cell by
    their shares, and finds the nearest neighbours."""
    salt = ch.rock_salt("Na+", "Cl-")
    n = ch.crystal(a, salt, r={"Na+": 0.125, "Cl-": 0.155})
    a.caption = "one cell"
    ch.key(b, (0, 1.1), n, r=0.14, step=0.4, down=True, show="symbol", count=True)
    b.text((-0.14, 0.3), f"${ch.neighbours(salt)[0]}$ neighbours", pos="right")
    ch.not_to_scale(b, (-0.14, 0.1), pos="right")
    b.caption = "the count"
