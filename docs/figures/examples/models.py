"""Models that stand in space (chb.figlib.models): the still pictures of the figures that turn on the web."""

from chb import orbitals
from chb.figlib import FULL, figure, models, molecules

CODE = "O2"


@figure("fig-water-turns", size=(FULL, 1.25), panels=3, share=False,
        alt="Water as a red ball with two white balls, from the front, half turned, and along the plane of the "
            "molecule, where one H covers the other.")
def water_turns(a, b, c):
    """One rigid molecule from three sides, with the measured places of its atoms. The angle on the page changes, and
    the angle of the molecule does not. On the web this is `interactive=water`."""
    water = molecules.structure("structures/water.yaml")
    for canvas, turn, words in ((a, 0, "from the front"), (b, 50, "turned by $50^\\circ$"), (c, 90, "from the side")):
        models.molecule(canvas, water, turn=turn, tilt=10, scale=1.05)
        canvas.caption = words


@figure("fig-benzene-pi", size=(FULL, 3.3), panels=6, cols=3, share=False,
        alt="Benzene six times, with teal and white balls above and below its carbon atoms. In the lowest orbital "
            "all the balls above are teal. The number of changes of sign across the ring grows to three.")
def benzene_pi(*panels):
    """The six pi orbitals of benzene by the method of Hückel, from the lowest. The size of a ball is the share of the
    atom, and teal and white are the two signs. On the web this is `interactive=benzene`."""
    benzene = molecules.structure("structures/benzene.yaml")
    for canvas, (x, _, coefficients) in zip(panels, orbitals.ring(6), strict=True):
        models.pi_orbital(canvas, benzene, coefficients, scale=0.4)
        canvas.caption = f"$E = \\alpha {x:+.0f}\\beta$".replace("1", "")


@figure("fig-carvone-hands", size=(FULL, 1.5), panels=3, share=False, ratios=(1.15, 1.15, 1),
        alt="The two hands of carvone as mirror images, and the second one in teal on the first one: the rings meet "
            "and the side groups do not.")
def carvone_hands(r, s, both):
    """Two molecules that are mirror images, then one on the other after the best rotation. The misfit is the root mean
    square distance of the C and O atoms. On the web this is `interactive=carvone`."""
    one, two = (molecules.structure(f"structures/carvone-{h}.yaml") for h in "rs")
    models.molecule(r, one, turn=25, tilt=15, scale=0.46)
    r.caption = "(R)-carvone"
    models.molecule(s, two, turn=180 - 25, tilt=15, scale=0.46)      # its record is the mirror image z to -z
    s.caption = "(S)-carvone"
    places, misfit = models.fit(one, two)
    ghost = models.pieces(both, two, 25, 15, 0.5, hydrogens=False, xyz=places, ghost=True)
    models.molecule(both, one, turn=25, tilt=15, scale=0.5, hydrogens=False, more=ghost)
    both.caption = f"a misfit of {misfit:.2f} \\r{{A}}"


@figure("fig-orbitals", size=(FULL, 1.95), panels=4, share=False,
        alt="Clouds of dots for four orbitals of hydrogen: 1s a small ball, 2s a ball with a core of the other sign, "
            "2p z two halves, 3d z2 two lobes and a ring.")
def orbitals_of_hydrogen(*panels):
    """Each dot is one place of the electron, drawn from the square of the exact function. Teal is plus and black is
    minus. The scale bars differ. On the web this is `interactive=orbital`."""
    for canvas, (n, l, m, scale, bar) in zip(panels, ((1, 0, 0, 0.26, 2), (2, 0, 0, 0.1, 5), (2, 1, 0, 0.1, 5),
                                                      (3, 2, 0, 0.055, 10)), strict=True):
        models.cloud(canvas, n, l, m, scale=scale, bar=bar, count=400)
        canvas.caption = f"${orbitals.name(n, l, m)}$"
