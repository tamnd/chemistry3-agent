"""The chemistry kit: one name for the helpers of the parts below.

    from chb.figlib import chem as ch

- particles: species, molecules, beakers and boxes with counted particles, the three views of an event.
- crystal: crystals from their lattice.
- elements: the colours of the elements, under the same names (ch.atom, ch.colour, ch.role).
"""

from __future__ import annotations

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
from .elements import atom, colour, formula, ink, role, word_colour  # noqa: F401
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
