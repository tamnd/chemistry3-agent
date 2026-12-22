"""Orbital boxes (chb.figlib.boxes): the arrows of a configuration, checked against the atom."""

from chb.figlib import FULL, WIDE, boxes, figure

CODE = "P1"


@figure("fig-boxes", size=(WIDE, 2.5), kind="orbital",
        alt="Boxes of 2s and 2p with their arrows for carbon, nitrogen and oxygen. Carbon has two single arrows in 2p, "
            "nitrogen three, and oxygen one pair, whose second arrow stands out, and two single arrows. The last row "
            "has carbon with two equal arrows in one box, and a cross.")
def orbital_boxes(c):
    """The arrows follow from the configuration: one in each box first, and then the pairs. The electrons are counted
    against the atom. The last row is a wrong answer, and it says so."""
    rows = (("carbon", "C", "[He] 2s2 2p2", {}), ("nitrogen", "N", "[He] 2s2 2p3", {}),
            ("oxygen", "O", "[He] 2s2 2p4", {"mark": {"2p": (4,)}}),
            ("carbon", "C", "[He] 2s2 2p2", {"arrows": {"2p": "uu - -"}, "wrong": True}))
    for i, (name, symbol, configuration, more) in enumerate(rows):
        boxes.draw(c, configuration, of=symbol, at=(0, -1.35 * i), title=name, counts=True, **more)


@figure("fig-boxes-by-energy", size=(FULL, 2.4), panels=2, share=False, kind="orbital",
        alt="The boxes of iron as floors in the order of n plus l: 1s, 2s, 2p, 3s, 3p, 4s and 3d from the bottom to "
            "the top, with six electrons in 3d. Beside it the boxes of 4s and 3d for Fe and for Fe2+: the ion has lost "
            "the two electrons of 4s.")
def boxes_by_energy(a, b):
    """Left: the floors stand in the order of n + l at equal distances. This order is a rule for the filling, and not a
    scale of energy. Right: an atom and its ion."""
    boxes.draw(a, "1s2 2s2 2p6 3s2 3p6 3d6 4s2", of="Fe", by="energy", side=0.45)
    a.caption = "iron, not to scale"
    boxes.draw(b, "[Ar] 3d6 4s2", of="Fe", title="Fe", space=0.8, side=0.45)
    boxes.draw(b, "[Ar] 3d6", of="Fe^2+", empty=("4s",), at=(0, -1.35), title=r"$\mathrm{Fe}^{2+}$",
               space=0.8, side=0.45)
    b.caption = "the atom and its ion"
