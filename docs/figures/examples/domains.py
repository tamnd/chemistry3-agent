"""Groups of electrons round an atom (chb.figlib.domains): the arrangements, lone pairs, angles and dipole arrows."""

from chb.figlib import FULL, domains, figure, molecules

CODE = "O2"


@figure("fig-five-arrangements", size=(FULL, 1.75), panels=5, share=False, kind="molecule-3d",
        alt="A white ball A with two, three, four, five and six balls X round it: a line, a flat triangle, a "
            "tetrahedron, a double pyramid on a triangle and an octahedron.")
def five_arrangements(*panels):
    """Two to six equal groups at their best places. The caption is the name that `domains.names` gives."""
    for n, c in enumerate(panels, start=2):
        domains.groups(c, n, scale=0.55, turn=25, tilt=12)
        c.caption = f"{n} groups"


@figure("fig-electron-groups", size=(FULL, 1.6), panels=4, share=False, kind="molecule-3d",
        alt="Four drops round an atom, then the same with one and with two lone pairs in teal, and then only the "
            "atoms of the last one, which make a bent shape.")
def electron_groups(a, b, c, d):
    """Four groups as clouds, as the balloons of the home lab, then with lone pairs. The groups give the frame, and the
    atoms give the name of the shape."""
    domains.groups(a, 4, clouds=True, centre="", scale=0.5, turn=30)
    a.caption = "four clouds"
    domains.groups(b, 4, 1, centre="N", ends="H", scale=0.62)
    b.caption = "one lone pair"
    domains.groups(c, 4, 2, centre="O", ends="H", scale=0.62, turn=35)
    c.caption = "two lone pairs"
    domains.groups(d, 4, 2, centre="O", ends="H", scale=0.62, turn=35, lobes=False)
    d.caption = domains.names(4, 2)[1]


@figure("fig-dipole-arrows", size=(FULL, 1.75), panels=3, share=False, kind="molecule-3d",
        alt="Carbon dioxide with two arrows that point at each other, water with its lone pairs and its angle of 104.5 "
            "degrees, and water with two arrows from O to H and a thick arrow between them, their sum.")
def dipole_arrows(a, b, c):
    """The arrows of the bonds in ink, each from the negative end to the positive end, and their sum in the accent. In a
    straight molecule the sum is zero, and no arrow is drawn. The sizes are in debye: 1.51 D for each O-H bond gives the
    1.85 D of water. The size for C=O here is only an example."""
    line, bent = (molecules.structure(f"structures/{name}.yaml") for name in ("carbon-dioxide", "water"))
    domains.molecule(a, line, lobes=(), arrows={(1, 2): 1.5, (3, 2): 1.5}, total=True, scale=0.8)
    a.caption = "the arrows cancel"
    domains.molecule(b, bent, angles=[(2, 1, 3)], scale=1.2, turn=25)
    b.caption = "the measured angle"
    domains.molecule(c, bent, lobes=(), arrows={(1, 2): 1.51, (1, 3): 1.51}, total=True, scale=1.2)
    c.caption = "the arrows add"
