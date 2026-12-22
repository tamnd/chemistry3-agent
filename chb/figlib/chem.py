"""The chemistry kit: one name for the helpers of the parts below.

    from chb.figlib import chem as ch

- particles: species, molecules, beakers and boxes with counted particles, the three views of an event.
- crystal: crystals from their lattice.
- reactions: concentration and time, titration curves, the graph of Arrhenius, energy profiles.
- spectra: NMR spectra and vibration bands from their numbers.
- ptable: the periodic table with any property as a colour.
- glass: glassware in section, with levels from volumes (ch.glass.burette).
- elements: the colours of the elements, under the same names (ch.atom, ch.colour, ch.role).
"""

from __future__ import annotations

from . import glass  # noqa: F401
from .crystal import (  # noqa: F401
    Crystal,
    bcc,
    caesium_chloride,
    counted,
    diamond,
    fcc,
    hcp,
    layer,
    neighbours,
    packing,
    rock_salt,
    simple_cubic,
    sites,
    zinc_blende,
)
from .crystal import draw as crystal  # noqa: F401
from .elements import SYMBOLS, atom, colour, formula, ink, role, word_colour  # noqa: F401
from .particles import (  # noqa: F401
    Vessel,
    atoms_of,
    beaker,
    box,
    conserved,
    equation,
    fill,
    from_amounts,
    gas_amount,
    key,
    molecule,
    not_to_scale,
    piston,
    react,
    shape,
    terms,
    tex,
    three_views,
    total,
)
from .ptable import group, period, ptable  # noqa: F401
from .reactions import (  # noqa: F401
    Step,
    Titration,
    Weak,
    arrhenius,
    course,
    half_life,
    indicator,
    ph,
    profile,
)
from .spectra import Diatomic, Signal, nmr, sample, spectrum, transmittance  # noqa: F401
