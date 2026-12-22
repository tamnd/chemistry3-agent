"""Mechanisms from records (chb.figlib.molecules, chb.mechanism): curved arrows that the check follows."""

from chb.figlib import FULL, WIDE, figure, molecules

CODE = "O1"


@figure("fig-sn2", size=(WIDE, 1.0),
        alt="A lone pair of the hydroxide ion goes to the carbon of bromomethane, and the pair of the C-Br bond goes "
            "to Br. The products are methanol and the bromide ion.")
def sn2(c):
    """One step with two arrows. Each arrow starts at electrons, and the check moves them and finds the product of the
    record."""
    molecules.steps(c, molecules.mechanism("mechanisms/sn2-bromomethane.yaml"), letters=(2,))


@figure("fig-proton-transfer", size=(WIDE, 1.0),
        alt="A lone pair of water goes to the hydrogen of hydrogen chloride, and the pair of the H-Cl bond goes to Cl. "
            "The products are the oxonium ion and the chloride ion.")
def proton_transfer(c):
    """The arrow goes from the lone pair to the proton. A record with an arrow that starts at the proton is an error."""
    molecules.steps(c, molecules.mechanism("mechanisms/proton-transfer.yaml"))


@figure("fig-ester-hydrolysis", size=(FULL, 2.4),
        alt="Three steps: hydroxide adds to the carbon of the C=O group of ethyl ethanoate; the double bond comes back "
            "and the ethoxide ion leaves; ethoxide takes the proton of ethanoic acid.")
def ester_hydrolysis(c):
    """Four states in two lines. The record names no lone pair: the drawing and the check count them from the bonds and
    the charges."""
    molecules.steps(c, molecules.mechanism("mechanisms/ester-hydrolysis.yaml"), rows=(2, 2))


@figure("fig-benzene-kekule", size=(WIDE, 1.1),
        alt="Benzene with its double bonds in the two possible sets of places, a double-headed arrow between them, and "
            "three curved arrows that move the pairs.")
def benzene_kekule(c):
    """Two drawings of one molecule, with the sign `<->`. The arrows move three pairs round the ring."""
    molecules.steps(c, molecules.mechanism("mechanisms/benzene-kekule.yaml"))


@figure("fig-chlorination", size=(FULL, 1.0),
        alt="A chlorine atom takes a hydrogen atom from methane; the methyl radical takes a chlorine atom from Cl2. "
            "Half arrows move one electron each.")
def chlorination(c):
    """Half arrows, with one electron each. HCl leaves after the first step and Cl2 comes in, and the record says so."""
    molecules.steps(c, molecules.mechanism("mechanisms/methane-chlorination.yaml"), letters=(3,))


@figure("fig-addition", size=(FULL, 1.5),
        alt="The double bond of propene takes the proton of hydrogen bromide. The bromide ion then adds to the "
            "carbocation, and the product is 2-bromopropane.")
def addition(c):
    """An arrow from a double bond, then an arrow to the carbon of a carbocation."""
    molecules.steps(c, molecules.mechanism("mechanisms/propene-hbr.yaml"))
