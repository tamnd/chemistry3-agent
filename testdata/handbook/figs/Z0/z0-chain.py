"""The chain of hydrogen and chlorine: two steps with half arrows."""

from chb.figlib import FULL, figure, molecules


@figure("z0-chain", size=(FULL, 1.0), kind="mechanism",
        alt="A chlorine atom takes a hydrogen atom from H2, and HCl leaves. The hydrogen atom takes a chlorine atom "
            "from Cl2, and a chlorine atom is left.")
def chain(c):
    molecules.steps(c, molecules.mechanism("mechanisms/hydrogen-chlorine.yaml"))
