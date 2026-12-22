"""Molecules from records (chb.figlib.molecules): skeletal, wedge, Lewis and Newman drawings, and reactions."""

from chb.figlib import FULL, WIDE, figure, molecules

CODE = "O1"


@figure("fig-skeletal", size=(FULL, 1.7), panels=2, share=False,
        alt="Caffeine, C8H10N4O2, as two rings that share a side, with four N, two O and three CH3 groups at the "
            "corners. Aspirin, C9H8O4, as a benzene ring with an acid group and an ester group; the ester "
            "group is marked.")
def skeletal(a, b):
    """Two molecules as organic chemists draw them. The places of the atoms come from the records, and a group can stand
    out in the accent."""
    molecules.skeletal(a, molecules.structure("structures/caffeine.yaml"))
    a.caption = "caffeine"
    molecules.skeletal(b, molecules.structure("structures/aspirin.yaml"), highlight=(2, 3, 4))
    b.caption = "aspirin and its ester group"


@figure("fig-wedge", size=(FULL, 1.7), panels=3, share=False,
        alt="(R)-carvone and (S)-carvone, the same skeleton with the side group on a solid wedge in one and on a "
            "hashed wedge in the other. (R)-butan-2-ol with its hydrogen drawn.")
def wedge(r, s, b):
    """The two hands of carvone. The wedge is computed from the hand in the SMILES and the places on the page."""
    molecules.skeletal(r, molecules.structure("structures/carvone-r.yaml"))
    r.caption = "(R)-carvone"
    molecules.skeletal(s, molecules.structure("structures/carvone-s.yaml"))
    s.caption = "(S)-carvone"
    molecules.skeletal(b, molecules.structure("structures/butan-2-ol-r.yaml"), h=(3,), highlight=(3,))
    b.caption = "(R)-butan-2-ol"


@figure("fig-lewis", size=(FULL, 1.5), panels=5, ratios=(1, 1.1, 1.2, 1.1, 1.2), share=False,
        alt="Lewis structures: water with two lone pairs on O, ammonia with one on N, carbon dioxide with two double "
            "bonds, the nitrate ion with 24 electrons and three formal charges, and the methyl radical with one dot.")
def lewis(w, a, c, n, m):
    """Each line is two electrons and each dot is one. The record says how many lone pairs each atom has, and the check
    compares the total with the valence electrons."""
    for canvas, name in ((w, "water"), (a, "ammonia"), (c, "carbon-dioxide"), (n, "nitrate"), (m, "methyl")):
        molecule = molecules.structure(f"structures/{name}.yaml")
        molecules.lewis(canvas, molecule)
        canvas.caption = molecule.name


@figure("fig-newman", size=(WIDE, 1.75), panels=3,
        alt="Butane seen along its middle bond: anti, with the two CH3 groups on opposite sides; gauche, with an angle "
            "of 60 degrees between them; and eclipsed, with one behind the other.")
def newman(a, g, e):
    """Butane along the bond between its middle carbons. The near carbon is the dot and the far one is the circle."""
    butane = molecules.structure("structures/butane.yaml")
    for c, angle, words in ((a, 180, "anti"), (g, 60, "gauche"), (e, 0, "eclipsed")):
        molecules.newman(c, butane, bond=(2, 3), torsion=(1, 4), angle=angle, highlight=(1, 4))
        c.caption = words


@figure("fig-reaction", size=(FULL, 1.0),
        alt="Ethanoic acid and ethanol in equilibrium with ethyl ethanoate and water.")
def reaction(c):
    """A reaction in one line. The row stops with an error when the atoms or the charge do not balance."""
    acid, alcohol, ester, water = (molecules.structure(f"structures/{n}.yaml") for n in
                                   ("ethanoic-acid", "ethanol", "ethyl-ethanoate", "water"))
    molecules.row(c, [acid, "+", alcohol, "<=>", ester, "+", water])


@figure("fig-atom-numbers", size=(WIDE, 1.3), panels=2, share=False,
        alt="Ethyl ethanoate with the numbers 1 to 6 beside its atoms, and benzene with a circle in the ring.")
def atom_numbers(e, b):
    """`numbers=True` helps the writer: it shows the numbers that `highlight`, `h`, `letters` and `pairs` take. A ring
    can also have a circle in place of its double bonds."""
    molecules.skeletal(e, molecules.structure("structures/ethyl-ethanoate.yaml"), numbers=True)
    e.caption = "the numbers of the atoms"
    molecules.skeletal(b, molecules.structure("structures/benzene.yaml"), aromatic="circle")
    b.caption = "benzene with a circle"
