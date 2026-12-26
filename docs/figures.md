# Figures

A figure of Chemistry 3.0 is a Python program in `figs/<code>/` of the handbook. `chb figs` runs the program and writes the picture beside it, so a reader of the repository sees the picture and the code that drew it in the same folder. This page gives the rules of a good figure, the library that helps to keep them, how the pictures are traced back to their programs, and how to start. The gallery of every helper, with its program, is [figures/gallery.md](figures/gallery.md).

The library is the package `chb.figlib` of this repository. The plan of the handbook (docs/plan/10_figures.md) calls it `chemistry3fig`; it is the same thing, kept inside `chb` so that one `uv` environment and one version pin serve the tool and the figures.

## How a writer starts

1. Put a file in `figs/<code>/` of the handbook, for example `figs/S1/s1-counting.py`. A helper shared by the programs of a folder goes in a file whose name starts with `_`, such as `figs/S1/_s1.py`.
2. Write the first line of the docstring as the place where the figure is used: `"""S1, Chapter 1, fig:tally-cars."""`.
3. Register each figure with `@figure`, and draw on the canvas that the function gets:

```python
"""S1, Chapter 1, fig:tally-cars. Eight cars go past; each car gets one tally mark."""

from chb.figlib import FULL, figure
from chb.figlib import school as s


@figure("s1-tally-cars", size=(FULL, 1.75), panels=2, ratios=(2.3, 1), kind="drawing")
def tally_cars(cars, marks):
    s.kid(cars)
    s.kid(marks)
    ...
    s.tally(marks, 8, h=1.5)
    cars.caption = "the cars"
    marks.caption = "the marks"
```

4. Use the figure in the text with `::: figure fig:tally-cars {fig=s1-tally-cars width=1}`.
5. Run `chb figs --volume S1`. It draws the figure into `.cache/figs/S1/` for the build, and writes `figs/S1/s1-tally-cars.svg` beside the program.
6. Look at the SVG. Then run `chb check --volume S1` and commit the program and the SVG together.

The width in the text is a fraction of the text block, and `\chbfig` makes a figure smaller only when it is wider than that fraction. A figure drawn at its print size (the size of `@figure`) wants `width=1`; a smaller width makes the figure smaller than drawn, and its labels too.

## The rules of a good figure

- One idea. The figure shows what its caption says, and no more. A second idea is a second panel or a second figure.
- Data from computation. The program computes the points, the meeting sets and the counts, and checks them with `assert`, so the figure and the text agree. The kits do this for their own drawings: `planes_meet` finds the kind of the meeting set from the ranks in exact fractions, and `row_reduction` takes its steps from `rref_steps`.
- One accent. The main object is in the accent, the teal 0F6868 of the site (`accent` in a program). The rest is ink, grey (`muted`) and `light`. A figure uses the accent or the series colours, not both; `make` stops with an error when a figure uses both.
- Light fills. A region is a tint of a colour (`tint("accent", 0.85)`), never a new colour.
- Colour is not the only carrier of meaning. Two series differ also by a dash, a marker or a label next to them.
- Labels next to what they name, at 9 pt (tick labels at 8 pt). These are also the least sizes: a label that asks for a smaller size (`footnotesize`, `scriptsize`) gets 9 pt, and a number on a tick (`tick=True`, as the axes and the number lines give) gets at least 8 pt. The words of a grey label are in `mutedtext` 4B5563, a darker grey than grey lines. A `\frac` in a label is set at the size of the label (as `\dfrac`), not at the small size of a fraction in a line; a number on a tick keeps the small fraction, and `\tfrac` asks for it. Draw a figure at its print size and use it with `width=1`, because a smaller width makes the labels smaller than these sizes: the PDF sets a picture that is wider than `width=` times the text block (5.35 in) at that width. `chb check` faults on such a block when its labels print under 8.9 pt, or when the tick numbers of a picture with no other text print under 7.9 pt (F007), with the size in print. The widest picture for a block of `width=w` is w times 5.35 in, less the 2 pt border on each side: `FULL` (5.3 in) for `width=1`, `WIDE` (4.25 in) for the default 0.8, `HALF` (2.6 in) for 0.5. A label outside the frame makes the picture wider, and so does a longer Vietnamese label. The school kit (`kid`) sets labels at 12 pt or 10 pt for young readers. No legend when a direct label fits.
- No words in the picture that the caption or the text says. A figure in panels has a short caption under each panel, and the letters (a), (b), (c) come by themselves.
- Sizes at print size, in inches. The text block is 5.35 in wide. Use `FULL` (5.3), `WIDE` (4.25), `HALF` (2.6) or `MARGIN` (1.5) for the width, and at most 3.6 in for the height. `@figure` refuses a larger size.
- Space with care. A figure in space has a view in which no plane is seen edge on (`best_view`), and its surfaces are drawn in depth order. Panels of one figure in space use the same camera and the same box, so that the eye sees what changes from panel to panel; choose the view that shows that change.
- Alt text. `@figure(..., alt="...")` gives the text for readers who cannot see the picture. It goes into the record of the picture.

## The kind of a figure, and the figure bar

Each figure has a kind, which its program gives: `@figure(..., kind="graph")`, or a line `KIND = "graph"` at the top level of the module, for all its figures and for a `tikz()` or `draw()` program. The list is in `chb/figlib/kinds.py`. A figure with no kind is a warning of `chb check`, and a kind that is not in the list is a fault (F008).

| Kind | What the figure shows |
| --- | --- |
| `three-views` | What you see, what the particles do and what the symbols say, in one frame |
| `particles` | A beaker, a gas or a solid at the scale of atoms |
| `structure` | A Lewis, skeletal, wedge or Newman drawing |
| `molecule-3d` | A molecule in space: ball and stick, space-filling, a surface with its charge |
| `orbital` | An orbital or an electron density |
| `mechanism` | Structures with curved arrows, step by step |
| `energy-profile` | The energy along a reaction |
| `graph` | Points, curves or bars of data or of a calculation |
| `spectrum` | An NMR, IR, mass, UV, visible or X-ray spectrum |
| `phase-map` | A phase, Pourbaix, Ellingham or speciation diagram |
| `apparatus` | Glassware and instruments |
| `crystal` | A unit cell, a close packing or polyhedra |
| `periodic-table` | The periodic table, or a part of it |
| `map` | A map of ideas or a time line |
| `photograph` | A photograph or a micrograph |
| `story` | A comic strip or a picture story |
| `drawing` | A scene, an object, an analogy or a scheme that no other kind fits |

The site turns the colours of a figure in dark mode, so that a black line on white becomes a light line on black. A figure whose colours are part of the result must not change: dark blue starch and iodine would become pale lavender, and white hydrogen and dark carbon would change places. The reader leaves the kinds `apparatus`, `photograph`, `three-views`, `particles`, `molecule-3d` and `crystal` alone and shows them on a light panel. For any other figure whose colours are those of the things, write the line `COLOURS = "real"` at the top level of the module. `COLOURS = "drawn"` lets dark mode turn an apparatus drawing that has only lines. A figure whose colours only tell two curves apart needs no such line.

`chb figs --count` prints the figures of each chapter: how many, for each page of the text, the pages of the text with no figure, the words for each figure, the moving ones, the kinds, and what is under the bar. `--volume P2` takes one volume, and `--format json` gives the same as JSON. It draws nothing.

The bar of each level is the table "The figure bar" of `docs/plan/roadmap/levels.md` in the handbook. This is the part that `chb` counts, for each chapter:

| Level | Figures | Moving or 3D | Kinds |
| --- | --- | --- | --- |
| `elementary` | 1 for each page as a mean, and one on each page | 1 | |
| `middle` | 1 for each page as a mean, and one on each page | 1 | `three-views` |
| `high` | 1 for each page as a mean | 3 | `three-views`, `energy-profile` or `graph`, `apparatus` |
| `undergraduate` | 1 for each page as a mean | 3 | `three-views` |
| `graduate` | 1 for each 450 words | | `map` |
| `research` | 1 for each 600 words | | `map` |

- A chapter under the bar is F004 of `chb check`: a warning in a draft volume, a fault in a complete one. A line `# chb:allow F004 <the reason>` over `budget:` in `chapter.yaml` allows it.
- The mean is over the pages of the text: the opening, the sections and the labs. The pages of the notes, the summary, the problems and the answers do not count, and the mean leaves out their figures too. The page where the text ends counts as a whole page.
- At the levels `high` and `undergraduate`, a page of the text with no figure is not under the bar. It must go on with a worked example or a derivation from the page before. Only a reader can judge that, so the count prints these pages as information.
- The pages are those of the last build of the English PDF, scaled by the words when the text changed, else the `budget:` of the chapter. A star marks the pages of the budget. When no build of this version of `chb` counted the text of the chapter, the text has its part of the pages by its words.
- The pages with no figure are known only from a build of the same text. After a change of the text, build the volume again.
- A figure moves when its block, or a simulation block, has `interactive=<name>` and the folder `interactive/<name>/` is there. A name with no folder yet counts as planned. A figure of the kind `molecule-3d` counts as one that moves.
- The figures of the solutions do not count, because the book prints the solutions in an appendix.
- `chb` does not count what needs a reader: a figure for each main idea, main result, experiment and data set, the "zoom in" of an elementary chapter, the key data of a research chapter, and the problems with a figure.

## The library in short

`from chb.figlib import figure, FULL, WIDE, HALF, MARGIN, Canvas, picture, render, tint`

`@figure(name, size=(w, h), panels=1, cols=None, ratios=None, share=True, view=None, target=(0, 0, 0), aspect="equal", backend="tikz", alt="", kind="")` registers a figure. One module can register several figures. The function gets one `Canvas` for each panel; with `view=(azimuth, elevation)` the canvases have a camera for figures in space. With `share=True` the panels have one scale; `ratios` gives the relative widths of the columns. With `backend="mpl"` the function gets a matplotlib `Figure` in the style of the book (`chb.figlib.mpl`).

The canvas (`chb.figlib.tikz.Canvas`) works in the units of the drawing and fits them to the size of the figure. It writes TikZ in layers, so that fills are under lines and labels are on top, and it places each label where it is clear of the lines, the points and the other labels.

| Group | Methods |
| --- | --- |
| Lines | `segment`, `helper` (dashed grey), `construction`, `line` (cut to the window), `polyline`, `curve`, `function`, `path` |
| Shapes | `polygon`, `region` (a light tint), `circle`, `arc`, `rounded_rect` |
| Arrows and points | `arrow`, `vector`, `point`, `points` |
| Text | `label` (pos `auto`, a direction name or an angle), `text` |
| Marks | `angle`, `right_angle`, `brace`, `tick`, `equal_marks` |
| Frames | `axes` (nice ticks, grid, arrows), `grid`, `number_line`, `view` (a window that clips) |
| Space | `polygon3`, `segment3`, `arrow3`, `axes3`; points in space go through the camera, and polygons and segments are drawn in depth order (a BSP tree); a segment on a polygon, as the line where two planes meet, is drawn over the polygons it touches |
| Panels | `caption`; `render(canvases, width, height, cols, ratios)` puts panels in rows with (a), (b), (c) |

Other modules:

- `style`: the palette (`ink` 1F2328, `muted` 6B7280, `mutedtext` 4B5563 for the words of grey labels, `light` C9CED6, the accent 0F6868, also named `teal`, which is the accent of the site in light mode (`ACCENT_DARK` 7CCFCB is the accent in dark mode, for a dark variant that chb does not draw yet), the series 1D4ED8, B45309, 0D9488, 86198F, BE123C in this order), the line widths (`CURVE` 1.2 pt, `VECTOR` 0.8, `AXIS` 0.5, `CTRL` 0.5, `CONSTR` 0.4, `GRID` 0.4), the sizes, `tint` and `shade`, and `check_series`, which checks the contrast with white and the distance of the series for protanopia, deuteranopia and tritanopia. The fourth series colour of the plan, 7C3AED, is too near 1D4ED8 for deuteranopia; 86198F passes.
- `geom`: lines, angles, clipping, planes and their meeting sets, exact ranks and Gauss-Jordan steps in fractions, nice ticks and sampling of functions.
- `space`: `Camera(azimuth, elevation, target)`, depth order, `box_edges` and `best_view(normals)`.
- `school`: `kid`, counters and `dots`, `die`, `ten_frame`, `tally`, `base_ten`, `number_track` and `jumps`, `hundred_square`, `bar` and `compare_bars`, `balance`, `machine` and `machine_box`, `array`, `fraction_strip`, `fraction_circle`, `coordinate_grid`, and the icons `car`, `road`, `apple` and `coin`. Each one takes numbers and draws from them.
- `linalg`: `parallelogram`, `lattice`, `combination`, `unit_square` (the image of the unit square and its area), `planes_meet` (three planes in depth order, cut to a box, each in its own light tint and with its own outline through `edges`, the meeting set in the accent), `row_reduction` and `complex_plane`.
- `elements`: the colours of the elements, described below.
- `physics`: the physics kit, described below.
- `chem`: the chemistry kit, described below.
- `molecules`: molecules, Lewis structures, Newman projections and mechanisms from records, described below.
- `models`: molecules as balls and sticks, the pi orbitals of a flat ring and the orbitals of hydrogen, described below.
- `domains`: the groups of electrons round an atom, lone pairs as lobes, angles and dipole arrows, described below.
- `mpl`: `setup`, `new`, `save` and `accent` for matplotlib, with the fonts of the book and output that is the same at each run.

The old forms of a program still work: a module with a function `tikz()` that gives back the body of a TikZ picture, or with `draw(base)` that writes `base.pdf` and `base.svg` (or `base.png`) itself. Such a module gives its kind in a line `KIND = "graph"`. `picture(canvas, w, h)` gives the TikZ of a canvas for a `tikz()` function.

## The colours of the elements

`from chb.figlib import elements as el` gives the colours that every drawing of atoms uses, in every volume. They are the usual colours of a molecular model: white hydrogen, dark carbon, blue nitrogen, red oxygen. Do not write an element colour in a program: take it from here.

| Function | What it gives |
| --- | --- |
| `el.atom(c, p, "Na", r=0.5, show="symbol", charge=0)` | A ball with the symbol. `show="mark"` draws the mark of the element in place of the symbol, for a ball with a radius of less than about 7 pt. `show="none"` draws no sign: use it only when a letter near the ball names the atom |
| `el.colour("Na")`, `el.ink("Na")` | The colour of the ball, and of the letters on it, for the `color` and `fill` of a canvas |
| `el.word_colour("Na")` | The colour for the letters of the symbol on white paper: the same hue, dark enough for a contrast of 4.5 |
| `el.formula("Ca", 2)` | The symbol with its charge as TeX math. A label in this form needs no translation |
| `el.role("negative")` | The colour of a role: `positive`, `negative`, `heat in`, `heat out`, `reactant`, `product`. Write the sign or the word too |

Colour is never the only sign. Sixteen common elements have a mark (`el.COMMON`), and two of them with the same mark are at least 25 apart in lightness, so they read in grey. The other elements have the pale colour of a metal, a metalloid or a nonmetal, and no mark: they must show their symbol. `el.check()` tests the colours for normal sight, protanopia, deuteranopia and tritanopia, and the contrast of the letters.

## The physics kit

`from chb.figlib import physics as ph`

Each helper draws on a canvas in the units of the drawing and computes what it draws from its numbers: the tangent points of a rope on a pulley, the field lines by integration of the field, the fit by weighted least squares, the orbit from `a` and `e`. The main object is in the accent; the set-up is in ink and grey. Labels are math, as `"m g"`; a label with words goes through the file of labels of the figure, so no helper draws a word by itself. The gallery shows each group with its program.

| Group | Helpers |
| --- | --- |
| Vectors | `force` (a thick arrow in the accent, gives the tip; `kind="weight"` and the other keys of `FORCES` give each kind of force its own series colour, as M1 does), `components` (the two components along a tilted axis, with dashed helper lines), `tip_to_tail` (gives the sum), `dimension` (a length with a label), `coord_axes` (small x and y axes at any angle) |
| Bodies | `block`, `ball`, `particle`, `cart` (a body on two wheels, at any angle, gives a `Body`), `person` (a stick person, gives the hand), `cm_mark` (the sign of a centre of mass), `free_body(c, [(v, label), ...], body="point"\|"block"\|"ball", net=...)` (gives the net force; draws it dashed when `net` is a label) |
| Set-ups | `surface`, `ground`, `ceiling`, `wall`, `spring` (gives its length), `pulley`, `rope`, `rope_over` (a rope over a pulley on its tangent points, gives the length of the rope), `incline` (gives a `Slope`), `block_on` (a block that sits on a slope) |
| Fields | `field_at`, `potential_at`, `charge` (+ in the accent, - in ink), `field_lines` (lines from the positive charges, with arrows, integrated with RK4), `contour`, `equipotentials` (dashed grey) |
| Circuits | `wire`, `junction`, `resistor` (zigzag, or a box with `iec=True`), `capacitor`, `inductor`, `battery` (the long plate is +), `switch`, `meter` (V, A, or any letter), `lamp`, `current` (an arrow on a wire) |
| Plots | `quantity("t", "s")` gives `t\;(\mathrm{s})`, `plot_frame` (axes with ticks, units and a light grid), `Frame(c, xr, yr, box)` (a plot in a box of a drawing, beside a set-up or another plot, with `axes`, `curve`, `point`, `errorbars` and `fit_line` in the units of the data), `energy_bars` (bars of energy or momentum with a dashed total), `errorbars`, `linear_fit` (weighted least squares, gives a `Fit` with slope, intercept, their errors and chi^2), `fit_line`, `read_table` (a CSV file with a header, for the output of a simulation) |
| Orbits and paths | `ellipse`, `kepler` and `true_anomaly` (Kepler's equation by Newton's method), `orbit` (gives an `Orbit` with `point(nu)`, `at_time(frac)`, the foci and the apsides), `semi_axes`, `swept_area` (gives the area), `conic(p, e)` (the points of any orbit, open ones up to `rmax`), `projectile(v0, angle, h0)` (the path with no air down to the ground) |

A short example, a block on a slope with its weight and the normal force:

```python
from chb.figlib import HALF, figure
from chb.figlib import physics as ph


@figure("m1-block-slope", size=(HALF, 1.6))
def block_slope(c):
    s = ph.incline(c, base=3.6, angle=25)
    b = ph.block_on(c, s, 2.2)
    ph.force(c, b.center, (0, -1.4), "m g")
    ph.force(c, b.center, 1.4 * s.n, "N")
```

## The chemistry kit

`from chb.figlib import chem as ch` gives the helpers for chemistry. The numbers come first: a program gives amounts or counts, and the library turns them into whole particles, puts them at random places from a seed, and counts the atoms again. Do not put a particle by hand.

| Group | Helpers |
| --- | --- |
| Species | `atoms_of("Ca(OH)2")`, `tex("SO4^2-", "aq")`, `terms` and `equation({"H2": 2, "O2": 1}, {"H2O": 2})` (an equation that is not balanced in atoms and charge is an error). A species is written as on a line of text, and a charge of more than one has a caret |
| Counts | `gas_amount(p, V, T)` (bar, litre, kelvin), `from_amounts({"Na+": 0.08}, each=0.01)` (an amount that is not a whole number of particles is an error), `react(contents, left, right)` (runs until a reactant is used up), `conserved(before, after)` |
| Three views | `three_views(see, do, symbols)`: what you see, what the particles do, what the symbols say, always in this order and in one frame of 10 by 9 units |
| Vessels | `box`, `piston`, `beaker(c, x, y, w, h, volume=50, marks=(50, 100))` (the level follows from the volume); each gives a `Vessel` with the box inside it |
| Particles | `fill(c, vessel, {"N2": 4, "H2": 9}, state="gas", seed=1, show="mark")` with the states `gas`, `liquid` (the particles touch, and the top follows from their number) and `solid`; `molecule`, `key(..., count=True)`, `not_to_scale` |
| Crystals | `rock_salt`, `caesium_chloride`, `zinc_blende`, `fcc`, `bcc`, `hcp`, `simple_cubic`, `diamond`, or a `Crystal` with your own basis and cell; `counted` (the atoms of a cell by the shares of its sites, checked against the basis), `neighbours`, `packing`; `crystal(c, lattice, cells=(1, 1, 1))` draws it through the camera of the figure, and `layer` draws its bottom layer from above |
| Rates | `Step({"N2O5": 2}, {"NO2": 4, "O2": 1}, k, orders)` (one reaction with its rate law; with no orders it is elementary), `course(steps, start, t)` (the concentrations against time, from the rate laws), `half_life(k)`, `arrhenius(celsius, k)` (the line through measured rate constants, with `energy`, `energy_err` in kJ/mol and `factor`) |
| Acids and bases | `ph(strong, [Weak(c, pka, top)])` (the pH from the charge balance), `Titration(25, 0.1, 0.1, pka=(4.76,))` with `ph(v)`, `equivalence()` and `curve(to)`, `indicator(frame, 8.2, 10.0, "phenolphthalein")` (the band of an indicator). Activities are taken as concentrations |
| Energy profiles | `profile(c, levels, source="")` draws the path through the levels, and `rise(i, j, label, x)` of its result marks a difference. With no source the figure says "drawn, not measured" and gives no numbers |
| Spectra | `spectrum` (a frame with the larger number on the left), `Signal(shift, protons, couplings)` with `nmr` and `sample` (the splitting is of the first order), `Diatomic(we, wexe, be, alpha, de)` with `band(T)` and `transmittance` (the lines P and R of a molecule of two atoms). A calculated spectrum must say so in the figure or in its caption |
| The periodic table | `ptable(c, values, steps, title)` (a property in 2 to 6 steps of one hue; an element with no value is white, and the key says so), `ptable(c, colours={...})` for classes, `only={...}` for a part of the table, `group`, `period` |
| Glassware | `glass.beaker`, `glass.conical_flask`, `glass.cylinder`, `glass.volumetric_flask`, `glass.round_flask`, `glass.test_tube`, `glass.burette(c, tip, 50, reading=12.5)`, `glass.stand`, `glass.heater`, `glass.thermometer`, `glass.still` (still head, condenser and bend). The units are cm and mL: the size follows from the capacity, and the level from the volume. `piece.port("mouth")` is the place for the next part |

The graphs are drawn in a `Frame` of the physics kit: `f = ph.Frame(...)`, then `f.axes(...)` and `f.curve(titration.curve(40))`.

- Each drawing of particles needs a scale bar or the words of `not_to_scale`. For ions in water use `water=True`, since the water molecules are not in the picture.
- Use `show="symbol"` when a ball has a radius of 7 pt or more, and `show="mark"` with a `key` when it is smaller.
- The shapes of the common small molecules are in `particles.CENTRED`. They are flat models: only the angle of water is a measured one. Give `shapes={"X": [(symbol, x, y), ...]}` for another molecule.

## Molecules and mechanisms

`from chb.figlib import molecules`

A molecule in a figure comes from a record, and a figure program never has the places of atoms. A record is a small YAML file in `structures/` of the handbook, named by its id. `chb structure` writes a new one:

```text
$ chb structure carvone-r "(R)-carvone" "CC1=CC[C@H](CC1=O)C(C)=C"
structures/carvone-r.yaml: C10H14O, charge 0
  atom 5 (C) is R
Compare the formula, the charge and the hands with a source: the SMILES is not checked against the name.
```

```yaml
id: nitrate
name: nitrate ion
formula: NO3
charge: -1
smiles: "[N+](=O)([O-])[O-]"
pairs: [0, 2, 3, 3]
layout:
  by: rdkit 2026.09.3
  xy:
    - [0, 0]
    - ...
```

| Field | What it is |
| --- | --- |
| `formula`, `charge` | The atoms in the order of Hill, with no charge in the formula, and the charge as a number |
| `smiles` | The bonds, the charges and the hands. Its order gives the numbers of the atoms, from 1 |
| `pairs` | The lone pairs of each atom, as a person counts them. The field is optional, and a record for a Lewis structure has it |
| `open` | The atoms with fewer than 8 electrons on purpose: the carbon of a radical or of a carbocation |
| `layout` | Who made the places, and a place for each atom. The unit is one bond |
| `space` | The places in space in angstroms, for a model that turns. The field is optional, and the next section has it |

The command needs RDKit for the layout, and nothing else does: run `uv sync --extra structures` once, or `uv run --extra structures chb structure ...`. The places stay in the record, so `chb figs` and `chb check` read them with no RDKit, and a new version of RDKit does not move a picture. `--turn 30` and `--flip` turn and mirror a layout. `chb` reads the SMILES of the common molecules of a course: brackets, charges, isotopes, rings, aromatic atoms, `@` and `@@` at tetrahedral centres, and `/` and `\` at double bonds. It does not read the marks of square planar and octahedral centres.

The canvas of a molecule has one unit for one centimetre, and a bond has the same length in each figure (0.72 cm, or 0.92 cm between two letters). When the molecule does not fit in the `size` of the figure, `chb figs` stops and prints the two sizes.

| Function | What it draws |
| --- | --- |
| `structure(path)`, `mechanism(path)` | Nothing: they read a record and stop at a fault. The path is from the root of the handbook, as `"structures/water.yaml"` |
| `skeletal(c, mol)` | The skeletal formula, with a wedge at each centre that has a hand. `highlight=(2, 3, 4)` puts atoms in the accent, `h=(3,)` draws the hydrogens of an atom, `letters=(1,)` writes a carbon as CH3, `pairs="all"` shows the lone pairs, `aromatic="circle"` draws the circle, and `numbers=True` shows the numbers while you write |
| `lewis(c, mol)` | The Lewis structure, with each lone pair, each unpaired electron and each formal charge |
| `newman(c, mol, bond=(2, 3), torsion=(1, 4), angle=60)` | The Newman projection along a bond, with the angle from group 1 to group 4, clockwise |
| `row(c, [a, "+", b, "->", p])` | A reaction in one line. It stops when the atoms or the charge do not balance. A number before a molecule is its coefficient |
| `steps(c, m, rows=(2, 2))`, `state(c, m, 1)` | A mechanism with its curved arrows, or one state of it |

Each function gives back what it drew, so that a program can put a mark beside an atom: `d = molecules.skeletal(c, mol)`, then `c.text(d.atom(5), "C5")`.

The program does not choose the wedges. The SMILES has the hand, the layout has the places, and `chb` computes which bond is solid or hashed. The numbers of `numbers=True` are the ones of the record, and not the ones of the name.

### Mechanisms

A mechanism is a record in `mechanisms/` with its states in order. Each atom has a number that it keeps, and each arrow says where the electrons start and where they go:

```yaml
id: sn2-bromomethane
name: hydroxide ion and bromomethane
states:
  - smiles: "[OH-:1].[CH3:2][Br:3]"
    xy: {1: [0, 0], 2: [2, 0], 3: [3, 0]}
    arrows:
      - {from: 1, to: 1-2}
      - {from: 2-3, to: 3}
  - smiles: "[OH:1][CH3:2].[Br-:3]"
    xy: {1: [0, 0], 2: [1, 0], 3: [2.4, 0]}
```

`1` is a lone pair of atom 1, and `2-3` is the bond of atoms 2 and 3. An arrow to `1-2` makes that bond, or makes it double. `electrons: 1` gives a half arrow. A hydrogen that moves has its own number, `[H:4]`. `leaves: [1, 2]` and `enters: [4, 5]` name the atoms of a molecule that goes or comes between two states, and `then: "<->"` puts the arrow of resonance after a state.

The check moves the electrons of the arrows and compares the answer with the next state: the atoms, the bonds, the lone pairs, the unpaired electrons and each formal charge. It refuses an arrow that starts at a proton or where there is no pair, a pair that two arrows use, a carbon with five bonds, and a product that does not follow. The figure, `chb figs` and `chb check` (M001 for structures, M002 for mechanisms) use the same check. It counts electrons only. It does not know whether a reaction happens, whether its steps are the real ones, or whether a centre turns over: a mechanism needs a source, and a person reads it.

## Models in space and orbitals

`from chb.figlib import models` draws the still picture of a thing that turns on the web. The moving figures `water`, `benzene`, `carvone` and `orbital` use the same view, the same numbers and the same colours, and a test compares the two programs.

A molecule needs its places in space in the record:

```yaml
space:
  source: "NIST CCCBDB, experimental geometry of H2O (1979Hoy/Bun)"
  xyz:
    - [0, 0.1173, 0]
    - ...
```

The atoms of the SMILES come first, in their order, and then the hydrogens, atom by atom. Take a measured geometry where there is one. `chb structure --space ...` writes a model of RDKit in its place (the conformer of least energy of 20, by ETKDGv3 and MMFF94), and the source says so. M001 is a fault when the count, a bond length, a hand or the side of a double bond does not fit. It cannot see that a length is a little wrong, so the source counts.

| Function | What it draws |
| --- | --- |
| `molecule(c, mol, turn=20, tilt=10, scale=0.55)` | Balls and sticks. `turn` is about the upright axis, and then `tilt` brings the top toward the reader, in degrees. `scale` is the centimetres for one angstrom. `hydrogens=False` leaves them out |
| `fit(one, two)` | Nothing: it gives the places of the second molecule after the best rotation onto the first, and the misfit in angstroms. Draw them with `xyz=places, ghost=True` |
| `pi_orbital(c, mol, coefficients)` | A flat molecule with one pi orbital: the balls above and below an atom follow its coefficient, and teal and white are the signs |
| `cloud(c, 2, 1, 0, bar=5)` | An orbital of hydrogen by `n`, `l` and `m`, as dots. Teal is plus and dark is minus. `bar` is a scale bar in Bohr radii |

The orbitals come from `chb/orbitals.py`, and nobody draws a lobe by hand. For hydrogen the functions are exact, for a nucleus at rest and with no spin. `cloud` draws each dot from the square of the function with a fixed seed. For pi orbitals `orbitals.huckel(n, bonds)` solves the matrix of the method of Hückel, and `orbitals.ring(n)` has the closed form for a ring. That method gives the order and the signs of the orbitals, and its energies are in units of beta. `chb` has no program for the orbitals of water or of other molecules in full.

## Photographs

`from chb.figlib import photo` puts a photograph into a figure, with its author and licence, a scale bar and labels. The file is `photos/<name>.jpg` or `photos/<name>.png` of the handbook, and its record `photos/<name>.yaml` stands beside it:

```yaml
what: The (100) face of a crystal of gold in a scanning tunnelling microscope at 77 K. Each small spot is an atom.
source: https://commons.wikimedia.org/wiki/File:Atomic_resolution_Au100.JPG
author: Erwin Rossen
licence: public domain
changed: "no"
date: 2006
date_read: 2026-12-22
scale: "none: the page of the file gives no scale"
```

- Read the licence on the page of the file, and not in a list of pictures. The book can take public domain, CC0, CC BY, CC BY-SA and CC BY-NC-SA, with the version (`CC BY 4.0`).
- `source: own` is for a photograph of our own, and then `date:` is needed. Look at the picture first: no person, no address and no screen with a name.
- `changed` is `"no"` or says what was done, for example "cut at the left". Never change a picture in a way that changes what it shows. A changed picture under CC BY-SA has the field `licence_of_change: CC BY-SA 4.0`.
- `scale` gives two points of the picture with a known distance, in pixels from the upper left corner: `{from: [50, 420], to: [550, 420], length: 50 mm}`. The units are pm, nm, um, mm, cm, m and km. With no known distance write `"none: <the reason>"`, and do not guess one.
- The picture has at most 2400 pixels in width and 1.5 MB, and its EXIF does not tell the place where it was made.

`chb check` gives F009 for a fault of a record, for a picture with no record and for a record with no picture. It cannot see whether the author, the licence or the scale is true.

```python
@figure("p1-01-gold-rows", size=(WIDE, 2.9), kind="photograph", alt="...")
def gold_rows(c):
    p = photo.show(c, photo.read("photos/gold-100"), width=5)
    p.label((310, 110), "bright spot", to=(-0.9, 0.5))
```

| Function | What it does |
| --- | --- |
| `photo.read("photos/gold-100")` | Reads the record and the picture, and stops at a fault. Write the name with no ending and as one word, so that `chb figs` draws the figure again when one of the two files changes |
| `photo.show(c, p, width, at=(0, 0), bar=True, credit=True)` | Draws the picture `width` cm wide, with its upper left corner at `at`. The scale bar has a round length, or the one of `bar="20 mm"`; `bar=False` is for a picture with a bar of its own. The line under it names the author and the licence. With `credit=False` the caption of the figure must name them |
| `.label(pixel, text, to=None)` | Words at a pixel of the file, on a white ground. `to=(dx, dy)` moves them away and draws a line to the place |
| `.p(pixel)` | The place of a pixel on the canvas, for other shapes |

A picture that has fewer than 180 pixels for one inch of the page is an error, and the message says how wide it can be. A picture under CC BY-SA that gets labels makes the whole figure CC BY-SA, and its line says so.

### Electron groups, lone pairs and dipoles

`from chb.figlib import domains` draws what the model of electron groups says about a shape, on the same view as `models`.

| Function | What it draws |
| --- | --- |
| `groups(c, 4, 1, centre="N", ends="H")` | An atom with 2 to 6 groups at their best places, and the last number of them are lone pairs. `clouds=True` draws each group as a drop, the picture of the balloons, and `lobes=False` leaves the lone pairs out. A letter that is no element, as A or X, gets a white ball |
| `molecule(c, mol, turn=20, tilt=10)` | `models.molecule` with the lone pairs of its central atoms as lobes. `lobes="all"` draws them on every atom, a list on the atoms that you name, and `()` on none. An odd electron has a smaller lobe with one dot |
| `molecule(..., angles=[(2, 1, 3)])` | The arc between two bonds, with the angle of the record as its label. Give your own text after the three atoms, and then a radius in angstroms |
| `molecule(..., arrows={(1, 2): 1.51}, total=True)` | A dipole arrow beside each bond, from the negative end to the positive end, and the sum of the arrows in the accent. The sum is computed: when the arrows cancel, no arrow is drawn. `total=(atom, (x, y))` starts it at another atom, with a shift in centimetres |
| `names(5, 1)`, `directions(5, 1)` | Nothing: the names of the arrangement and of the shape, and the unit vectors |
| `angle(mol, 2, 1, 3)`, `dipole(mol, arrows)`, `lone(mol)` | Nothing: an angle of the record in degrees, the sum of the arrows as a vector, and the directions of the lone pairs |

Atoms have the numbers of the record, from 1, and the hydrogens that the SMILES does not write come after them. The bonds of a record are measured. A lobe is not: it sits where equal charges on a sphere push each other least beside the measured bonds, and its size says only that a pair takes room. Say so in the text, and do not draw it as the surface of a density. For a moving figure `chbSpace.lobe` gives the same drop.

## Boxes for electrons

`from chb.figlib import boxes` draws one box for each orbital and one arrow for each electron. A figure gives a configuration as text, and the arrows follow: one electron in each box of a subshell first, and then the pairs.

```python
boxes.draw(c, "[He] 2s2 2p4", of="O", mark={"2p": (4,)}, counts=True)
```

| Function | What it does |
| --- | --- |
| `draw(c, configuration, of="Fe^2+", at=(0, 0), by="row")` | One row of boxes as written. `by="energy"` puts each subshell on a floor of its own, in the order of n + l; the floors have equal distances, so say "not to scale". `of` is the atom or the ion that the electrons are counted against: give it in each figure of a real atom |
| `draw(..., arrows={"2p": "ud - -"}, excited=True)` | Your own arrows for a subshell, box by box. `excited=True` is for an atom that took up energy, and `wrong=True` for the picture of a wrong answer, which gets a cross |
| `draw(..., empty=("3d",), only=("3s", "3p"), title="S", counts=True)` | Subshells with no electron, a part of the subshells, words at the left, and labels with the count |
| `ground(26)` | The configuration by the rule of n + l |
| `broken(configuration, arrows)` | The rules that a picture breaks: `pauli`, `hund`, `order` |
| `spin(c, x, y, "ud")` | The arrows with no box, for a level of another diagram |

The helper stops when a subshell has too many electrons, when the electrons do not fit the atom, and when a box has two equal arrows. It does not know which configuration was measured. The rule of n + l gives a wrong answer for some atoms, as Cr and Cu, so take the configuration of an atom from `elements.yaml` of the handbook. The result has `.box("2p", 4)` and `.top("2p", 4)` for arrows of your own.

## Energy levels and jumps

`from chb.figlib import levels` draws levels at their heights, and arrows for the jumps between them. The energy and the wavelength at an arrow are computed from its two levels.

```python
a = levels.Axis(c, -14, 1, step=2)
h = a.column({"n = 1": -13.598, "n = 2": -3.400, "n = 3": -1.511}, title="H")
h.jump("n = 3", "n = 2", "nm")
a.free("free electron")
```

| Function | What it does |
| --- | --- |
| `Axis(c, low, high, unit="eV", height=6, step=2)` | The axis of energy, in `eV` for one particle or in `kJ/mol` for one mole. `numbers=False` leaves the numbers out |
| `Axis(c, even=[-13.6, -3.4, -1.5])` | The levels stand at equal distances, and the figure says "not to scale" |
| `.column({name: energy}, width=2.6, title="He+", values=True, labels="left")` | Levels over each other. Call it again for a second column on the same axis. Names that would touch move apart, with a thin line to each level |
| `.free("free electron")` | A grey field above zero, for an electron that has left the atom. Call it after the last column |
| `column.jump(a, b, "nm", x=0.3, at=-4.4)` | An arrow from level a to level b. The label is `eV`, `kJ/mol` or `nm` for a computed number, or words. A level is a name or an energy; `x` is its place in the column, and `at` is the energy where the label stands |
| `column.electrons("n = 1", "ud")` | The electrons of a level |
| `column.difference(a, b, "nm")`, `convert(value, "eV", "kJ/mol")` | The numbers for an `assert` against a measured value |

A wavelength is the one in a vacuum. A table of lines in air has a number that is smaller by 0.03 percent, 0.2 nm for the red line of hydrogen, so say which one the figure gives.


## Tables and matrices

`from chb.figlib import table` draws a table that the text works on: a column that counts, two entries that cancel, a matrix before and after a step. A table that only holds data is a table of the text and not a picture.

```python
t = table.Table(c, [["1", "7"], ["0.1", "6.1"], ["0.01", "6.01"]], head=[r"step $\Delta x$", "slope"])
t.tint(col=1)
t.frame(row=2)
```

| Function | What it does |
| --- | --- |
| `Table(c, rows, head=None, left=None, at=(0, 0))` | The cells are strings, with mathematics between dollar signs. `head` names the columns and `left` the rows. `at` is the upper left corner in cm |
| `Table(c, rows, brackets=True)` | A matrix, with brackets in place of the lines |
| `widths=[2, 1.5]`, `height=0.55`, `pad=0.22`, `align="right"` | The sizes in cm, and the side of the text, for all columns or as a list. With no `widths` a column is as wide as its longest text |
| `.tint(row=, col=)`, `.frame(row=, col=)` | A light field behind, or a line round, a row, a column or a cell. A pair `(0, 2)` is a range with both ends |
| `.strike(row, col)` | A line through an entry that cancels |
| `.rule(col)`, `.beside(row, "words")` | An upright line after a column, and words at the right of a row |
| `.center(row, col)` | The middle of a cell, for an arrow of your own |
| `step(a, b, "words")` | An arrow from one table to the next, which stands at its right or below it |

Rows and columns count from 0, and the head is outside the count. The helper does not know the arithmetic of a step: compute the numbers of the second table in the program of the figure, as the example in the gallery does.

## Pictures beside the programs

`chb figs` compiles the TikZ figures of a volume in one Tectonic run, cuts the pages apart and converts each to SVG. The PDF and the SVG for the build stay in `.cache/figs/<code>/`, which is not committed. The picture for readers of the repository is `figs/<code>/<name>.svg`, beside the program; a figure of the decorator form gives one SVG for each figure. The SVG is small (numbers rounded to 1/100 pt, no blank space) and the same at each run, so a commit shows only real changes. A `draw(base)` program that makes only a PNG gets `figs/<code>/<name>.png` beside it.

A figure is drawn again only when what it comes from changes. The stamp in `.cache/figs/<code>/<name>.hash` covers the program, its helpers, the preamble of the volume and, for a program that imports `chb.figlib`, the source of the library. The helpers of a program are the files `_*.py` of its folder and each module of the folder that it imports, as `figs/S23/header.py` for `from header import ...`, with the modules those import. A module of the folder that another program imports and that has no figure (no `@figure`, `tikz()` or `draw(base)`) is a helper, not a figure. The source hash covers the files of `data/` and `sims/` that the program and its helpers read too, so a new table of data or a new output of a simulation draws the figure again, and F003 of `chb check` finds a picture drawn from the old files. chb finds those files by the string constants of the program and of its helpers: `os.path.join(ROOT, "data", "E1", "millikan1913", "extract", "table20.csv")` names `data/E1/millikan1913/extract/table20.csv`. When the program makes a name (`metal + ".csv"`) or lists a folder, each file of the deepest folder that it names counts. Only a folder of a volume that a constant names counts, so a label "data" takes no file. The records of `structures/` and `mechanisms/` that the program names count too. A record of phb 0.1.6 and before has the hash with no data files, and F003 finds its picture stale. When the data files did not change after the picture was drawn, `chb figs --rehash --volume <code>` writes the new hash into the record and draws nothing. So a change of a helper, of a data file or of the style of the library draws the figures again, and the cache does not need to be cleared by hand.

Each picture carries a record of where it comes from:

- The SVG has a comment and a `<metadata id="m3-figure">` element just after the `<svg>` tag. The element holds JSON with the keys `name` (the name of the figure), `source` (the program, from the root of the handbook), `function` (the decorated function, or empty for the old forms), `labels` (the labels of the `::: figure` blocks that use the figure), `sha256` (the hash of the program, its helpers and the data files that they read) and, when there is one, `alt`.

```xml
<!-- figure s1-tally-cars from figs/S1/s1-tally-cars.py, function tally_cars; fig:tally-cars -->
<metadata id="m3-figure">{"name": "s1-tally-cars", "source": "figs/S1/s1-tally-cars.py", "function": "tally_cars", "labels": ["fig:tally-cars"], "sha256": "..."}</metadata>
```

- The PDF has the same record in its document information: `Title` is the name, `Subject` is the source and the function (`figs/S1/s1-tally-cars.py:tally_cars`), `Keywords` are the labels, and the key `M3Figure` holds the JSON.
- A PNG has the JSON in a text chunk with the key `m3-figure`.

The check F003 of `chb check` faults when the picture beside a program is missing, or when its `sha256` is not the hash of the program now. It also faults when the `labels` of the record of a picture (in English or in a language) are not the labels of the figure blocks of the text that use the program. A picture drawn before its block had a label has such a record, and `chb figs --volume <code>` writes the labels of the text into it. It draws again only a figure that is not in the store. The fault points at the program and says to run `chb figs --volume <code>` and commit the picture. Pictures drawn before `chb` wrote records have no record; they give one warning for each volume until `chb figs` draws them again.

When a hash of a record is old, `chb check` draws that picture again in a temporary folder and compares. The same drawing is the warning F010: a helper or a data file changed for another figure, and the picture is right. chb keeps this result, so the next check does not draw the picture again until the program, a helper, a data file or the picture changes. The warning stops no pull request and no release. Another drawing, another alt text, or a program that cannot run (an error, no tectonic, or no end in 300 seconds for all the drawings of one check, `$CHB_REDRAW_SECONDS`) is the fault F003. The comparison is of the drawing and not of the bytes, because another version of pdftocairo names the letters in another way: `chb/redraw.py` compares the lines, the outlines of the letters, the clips and the colours in the order in which they are painted, with the lengths up to 0.05 pt and the colours up to one step of the 255 in red, green and blue. The message gives the first difference, so a rounding and a real change look different. A box that pdftocairo puts round a part of a picture, with its edges on whole points, counts up to 1 pt, and only when both drawings have it. On 2026-12-22 a runner of GitHub (Ubuntu, pdftocairo 24.02) drew all 2889 pictures of the handbook, and `chb` compared them with the pictures of a Mac (pdftocairo 26.10): 2614 had the same bytes and 262 the same drawing. Of the other 13, four had no Chinese letters because the runner had no `poppler-data` (chb stops with a message now), in three some parts of a molecule with the same depth were painted in another order, and in six a surface and its edge were one part in one drawing and two parts in the other. Such a picture keeps its fault F003: draw it again. `chb figs --old` prints the pictures with an old hash, and `chb figs --renew` writes the new hash into those with the right drawing and changes nothing else.

The record of a picture of a language (`<name>.vi.svg`) also has `sidecar`, the sha256 of the sidecar that translated its labels (`i18n/vi/figs/<code>/<name>.yaml`). With `--lang vi`, F003 faults on such a picture when it is missing, when its `sha256` is not the hash of the program, or when its `sidecar` is not the hash of the sidecar now: an edit of the sidecar needs `chb figs --volume <code> --lang vi` and a commit of the picture. The fault points at the sidecar. A record with no `sidecar` (phb 0.1.6 and before) gives one F003 warning for each volume; `chb figs --volume <code> --lang vi` writes the hash into each record and draws the pictures whose drawing is not in the cache. When the pictures follow their sidecars, `chb figs --rehash --volume <code>` writes the hash into each record and draws nothing.

## The labels in other languages

A figure program keeps its English labels. The labels of a language are in a file beside the translated text, `i18n/<folder>/figs/<code>/<name>.yaml` for `figs/<code>/<name>.py`, which maps each English label to its translation:

```yaml
# The labels of figs/S11/s11-bal-equals-chain.py in Vietnamese.
"(a) one line": "(a) một dòng"
"(b) two lines": "(b) hai dòng"
```

Write the label as `chb check --lang vi` prints it in I006, with its math as it is. A label with no entry or with an empty entry stays English. `chb figs --volume S11 --lang vi` draws each figure that has a file of labels again with the translations, into `.cache/figs/<code>/<name>.vi.pdf` and `.vi.svg`, writes `figs/<code>/<name>.vi.svg` beside the English picture with the same record, and removes the pictures whose file of labels is gone. In Vietnamese the decimal point of a number in a label becomes a decimal comma (`0.5` becomes `0{,}5` in math and `0,5` in text); the coordinates of the drawing do not change. A figure with numbers but no words needs a file of labels too, so that it gets the commas; a file with only a comment line is enough. Commit the picture with the file of labels; I006 warns when it is missing or older than its program. The stamp of a picture covers its file of labels, so a change of a translation draws it again. The Vietnamese PDF, EPUB and web reader use the picture of the language when there is one, and else the English picture. The code is in `chb/figlib/i18n.py`.

## From a figure to its program, and back

`chb figs --where NAME` and `chb figs --where fig:LABEL` print the program of a figure, with its line, and each place in the text that uses it:

```text
$ chb figs --where fig:tally-cars
s1-tally-cars: figs/S1/s1-tally-cars.py:13 (function tally_cars)
  used at content/S1-numbers-to-100/01-how-many/04-see-at-once.md:33 fig:tally-cars
```

`chb figs --index` draws the figures and then writes `figs/<code>/README.md` for each volume: a table with the picture, the program and its line, the labels and the places that use each figure, and at the end the figures that no text uses. GitHub shows this page when a reader opens the folder. Do not edit it; run `chb figs --index` again.

The first line of the docstring of each program (or of each decorated function) names the chapter and the label, so that the program also points to the text.

## Moving figures on the web

A figure of the text can also move on the web: the reader moves a slider, and the picture, a readout of numbers and a sentence change with it. The PDF and the EPUB show the still picture of `fig=`, and so does the web page with JavaScript off. A chapter wants three or more of them. Each one is a folder with two files, so a writer adds one in a few minutes.

1. Make the folder `interactive/<name>/` of the handbook, for example `interactive/gnomons/`. The name is lower case letters, digits and hyphens. chb ships `fade`, `titration`, `water`, `benzene`, `carvone` and `orbital` (in `site/figures/` of this repository); a handbook may not use these names for its own.
2. Write `figure.yaml`: the inputs (one slider each), the readout, the sentences, and at least one check of the model.

```yaml
inputs:
  - key: n
    label: {en: "Pieces, <var>n</var>", vi: "Số mảnh, <var>n</var>"}
    min: 1
    max: 8
    step: 1
    start: 4                # the value of the still picture
readout:
  - key: sum
    label: "1 + 3 + ⋯ + (2<var>n</var> − 1)"
    unit: ""                # as "m", "s", "°" or "<var>r</var><sub>0</sub>"
    digits: 0
say:
  square:
    en: "The {n} pieces fill a square of {n} by {n} dots."
    vi: "{n} mảnh lấp đầy một hình vuông {n} nhân {n} chấm."
checks:
  - in: {n: 8}
    out: {sum: 64, say: square}
```

3. Write `figure.js`. `model` takes the values of the sliders by key and gives the values of the readout by key (null shows as ∞), and `say`, the key of the sentence. A sentence is plain text, with no markup. `draw` gives the SVG elements of the picture, in the coordinates of `view`. `t.f2(x)` writes a coordinate with two decimals, `t.num(x, digits)` a number with the decimal mark of the page, and `t.lang` is the language of the page.

```js
chbFigure("gnomons", {
  view: "0 0 200 200",
  model: function (v) { return { n: v.n, sum: v.n * v.n, say: "square" }; },
  draw: function (v, m, t) { return '<circle class="dot-a" cx="100" cy="100" r="' + t.f2(4 * m.n) + '"/>'; },
});
```

4. Name it on the figure of the text: `::: figure fig:gnomons {fig=z0-gnomons width=0.4 interactive=gnomons}`.
   A simulation can also name one: `::: simulation sim:fall (Steps of a fall) {sim=fall interactive=gnomons}`. A simulation has no still picture, so the web page shows the moving figure at the end of the box only when JavaScript runs, and the PDF and the EPUB show the box with its text.
5. Run `chb check`. K006 reports a name of `interactive=` with no folder (a warning until M1 is released: the page shows the still picture, and a simulation shows its text), and a folder with a fault: a missing file, a slider whose start is outside its range, a label with markup other than `<var>`, `<sub>`, `<sup>`, `<i>`, `<b>` and `<em>`, and, when the machine has Node, a check of `figure.yaml` that the model does not pass, a readout key that the model does not give, or a sentence with a `{key}` that is no value of the model and no input.
6. Run `chb site pages` and open the page. The reader writes the controls under the picture and links `figures/figures.css`, `figures/figures.js` and `figures/<name>.js` in the head of the page, and only on the pages that use them. `site/check_site.py` fails on a moving figure whose page does not load its script.
7. After `chb site build`, run `chb site figures --only <name>`. It opens the figure in Chrome in both languages, moves each slider, presses each button, and lists each fault with the values of the sliders.

The classes of `site/figures/figures.css` give the colours of the page in light and dark: `bg`, `axis`, `tick`, `grid`, `ref` (dashed), `path` (the curve, in the accent colour), `alt` (a second curve, dashed), `vel` and `head` (an arrow), `dot`, `dot-a` (a dot in the accent colour), `soft`, `muted`, `num` (the numbers of an axis), `lab` (a label), `it` (italic), `sub`, `line` (a solid line in ink), `body` (a block, a cart or a ball: paper with an ink edge), `ground` (a floor or a slope), `force` (a force arrow in the accent colour), the fills `fill-a`, `fill-ink`, `fill-soft` and `fill-grid` (bars and areas), and `a` on a text (in the accent colour). The model and the picture follow the program of `fig=`: the still picture is the state at the start values. The code is in `chb/interactive.py` and `site/figures/figures.js`, and `uv run pytest tests/test_interactive.py` tests them, with the figures of the about page against `site/gen.py`.

### A molecule that turns

A figure with `uses: space` in `figure.yaml` loads `site/figures/space.js` before its own script. It gives `chbSpace`: `molecule` (balls and sticks in the colours of the library), `paint` (from back to front), `cloud`, `ring` and `fit`. Four steps make a new one, and `site/figures/water/` is the shortest example to copy:

1. Write the record with its places in space, and run `chb check`.
2. Run `chb model <id>`. It prints the atoms and the bonds for `figure.js`.
3. Give the figure the sliders `turn` and `tilt`, and `drag: {x: "turn", y: "tilt"}` in `figure.js`. The reader then turns the molecule with the pointer too. On a touch screen a move up or down still scrolls the page. The sliders work from the keyboard.
4. Draw the still picture with `models.molecule` and the start values of the sliders.

### A model that runs a Go simulation

A model that is too large for JavaScript can run the Go simulation of the handbook in WebAssembly. Each volume of the handbook has one bundle, the Go command `sims/web/<code>/` (for example `sims/web/M1/`). It puts an object for each simulation on `chbSim` (for example `chbSim.orbit`) and then calls `chbSimReady("<code>")`; `docs/plan/52-webassembly.md` and `sims/README.md` of the handbook give the functions of each bundle. Write `sim: M1` in `figure.yaml`, and call the functions in `model`:

```js
model: function (v) {
  var p = chbSim.orbit.period(1, 0, v.a);       // null when the arguments are bad
  return { T: p === null ? null : p[0] };
},
```

- `chb site pages` builds the bundle with Go (`go` on PATH, or `CHB_GO`), with `GOOS=js GOARCH=wasm`, and keeps it in `~/.cache/chb/wasm/` (or `$CHB_WASM_DIR`). A change of a Go file of `sims/` or of the version of Go makes a new one. It writes the bundle to `figures/wasm/<code>.<hash>.wasm` and `wasm_exec.js` of the same Go beside it, and only on the sites that use them. A page with such a figure names the two files in the meta tags `chb-wasm-<code>` and `chb-wasm-exec`. With no Go the build gives a warning, and the figures stay still.
- `figures.js` loads the bundle when the figure comes within 300 pixels of the screen, so a page that the reader does not scroll down loads no bundle. Until the bundle runs, and when it does not load, the page shows the still picture. The CSP of the site must allow `'wasm-unsafe-eval'`.
- `chb check` builds the bundle and runs the checks of `figure.yaml` on it in Node. With no Go, K006 does not check these figures.

## Tools

- `uv sync --extra plots` installs matplotlib for `backend="mpl"`. The TikZ figures need only numpy, Tectonic and poppler (`pdfseparate`, `pdftocairo`; the package `poppler-utils` on Debian and Ubuntu, `poppler` in Homebrew). Without one of them `chb figs` stops with the name of the program and its package.
- `uv run python scripts/gallery.py` draws every example of `docs/figures/examples/` into small PNGs in `docs/figures/` and writes [figures/gallery.md](figures/gallery.md).
- `uv run pytest tests/test_figlib.py tests/test_figlib_physics.py` tests the geometry, the depth order, the colour check, the canvas, the kits (the physics kit too), the records and F003.
- `uv run pytest tests/test_molecule.py tests/test_mechanism.py tests/test_figlib_molecules.py` tests the molecules. RDKit reads the drawings back and must find the same molecule with the same hands.
