"""The kinds of figure, from docs/plan/42-figures-and-code.md of the handbook, for `@figure(..., kind="graph")` and for
the line `KIND = "graph"` of a tikz() or draw() program. `chb figs --count` counts the figures of each kind.

`drawing` is not in the table of the plan: it is for a scene, an object, an analogy or a flow scheme that no other
kind fits.
"""

KINDS = {
    "three-views": "what you see, what the particles do and what the symbols say, in one frame",
    "particles": "a beaker, a gas or a solid at the scale of atoms",
    "structure": "a Lewis, skeletal, wedge or Newman drawing",
    "molecule-3d": "a molecule in space: ball and stick, space-filling, a surface with its charge",
    "orbital": "an orbital or an electron density",
    "mechanism": "structures with curved arrows, step by step",
    "energy-profile": "the energy along a reaction",
    "graph": "points, curves or bars of data or of a calculation",
    "spectrum": "an NMR, IR, mass, UV, visible or X-ray spectrum",
    "phase-map": "a phase, Pourbaix, Ellingham or speciation diagram",
    "apparatus": "glassware and instruments",
    "crystal": "a unit cell, a close packing or polyhedra",
    "periodic-table": "the periodic table, or a part of it",
    "map": "a map of ideas or a time line",
    "photograph": "a photograph or a micrograph",
    "story": "a comic strip or a picture story",
    "drawing": "a scene, an object, an analogy or a scheme that no other kind fits",
}
