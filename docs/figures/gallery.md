# Gallery of the figure library

Each picture is drawn by the program under it. The programs are in docs/figures/examples/, and `uv run python scripts/gallery.py` draws them again. The rules and the API are in [figures.md](../figures.md).

## basics.py

Gallery: the canvas. Points, segments, marks, axes, number lines, panels and a figure in space.

### gallery-triangle

Points with labels placed by the canvas, marks of angles and equal sides, and a brace.

![gallery-triangle](gallery-triangle.png)

```python
@figure("gallery-triangle", size=(HALF, 1.9))
def triangle(c):
    A, B, C = (0, 0), (4, 0), (1.2, 2.4)
    c.polygon([A, B, C])
    c.region([A, B, C], k=0.9)
    c.points([A, B, C], ["A", "B", "C"])
    c.angle(A, B, C, r"\alpha")
    H = (1.2, 0)
    c.helper(C, H)
    c.right_angle(H, B, C)
    c.brace((4, -0.12), (0, -0.12), "c")
```

### gallery-graph

Axes with nice ticks, the graph of a function, the region under it, and a marked point.

![gallery-graph](gallery-graph.png)

```python
@figure("gallery-graph", size=(HALF, 1.9))
def graph(c):
    f = lambda x: 0.5 * x * x - 1    # noqa: E731
    c.axes(-2.2, 2.2, -1.4, 1.8, grid=True)
    xs = [i / 20 for i in range(-28, 29)]
    c.region([(-1.4142, 0)] + [(x, f(x)) for x in xs] + [(1.4142, 0)], k=0.85)
    c.function(f, -2.2, 2.2, ymax=1.8)
    c.point((2, f(2)), r"(2,\,1)")
```

### gallery-number-line

A number line with a hollow and a full point.

![gallery-number-line](gallery-number-line.png)

```python
@figure("gallery-number-line", size=(WIDE, 0.8))
def line(c):
    c.number_line(-3, 5)
    c.point((-1.5, 0), "-1.5", pos="above", color="accent", hollow=True, r=2.2)
    c.point((math.pi, 0), r"\pi", pos="above", color="accent", r=2.2)
```

### gallery-panels

Three panels at one scale. Each canvas sets its caption; the panel letters come by themselves.

![gallery-panels](gallery-panels.png)

```python
@figure("gallery-panels", size=(FULL, 1.6), panels=3)
def panels(a, b, c):
    for k, p in enumerate((a, b, c), 1):
        p.grid(0, 3, 0, 2)
        p.vector((0, 0), (k, 2 - k / 2), label=rf"\mathbf{{v}}_{k}", color="accent", width=1.2)
        p.caption = f"$k = {k}$"
```

### gallery-space

Two planes in space in depth order, the line where they meet, and the axes.

![gallery-space](gallery-space.png)

```python
@figure("gallery-space", size=(HALF, 2.0), view=(-50, 22))
def space(c):
    from chb.figlib.geom import plane_patch
    c.polygon3(plane_patch((0, 0, 1), 0, (0, 0, 0), 1.2), fill="accent", k=0.86)
    c.polygon3(plane_patch((1, 0, 0), 0, (0, 0, 0), 1.2), fill="muted", k=0.7)
    c.segment3((0, -1.2, 0), (0, 1.2, 0), color="accent", width=1.4)
    c.axes3(1.6)
    c.point((0, 0, 0), "O")
```

## boxes.py

Orbital boxes (chb.figlib.boxes): the arrows of a configuration, checked against the atom.

### fig-boxes

The arrows follow from the configuration: one in each box first, and then the pairs. The electrons are counted against the atom. The last row is a wrong answer, and it says so.

![fig-boxes](fig-boxes.png)

In Vietnamese:

![fig-boxes in Vietnamese](fig-boxes.vi.png)

```python
@figure("fig-boxes", size=(WIDE, 2.5), kind="orbital",
        alt="Boxes of 2s and 2p with their arrows for carbon, nitrogen and oxygen. Carbon has two single arrows in 2p, "
            "nitrogen three, and oxygen one pair, whose second arrow stands out, and two single arrows. The last row "
            "has carbon with two equal arrows in one box, and a cross.")
def orbital_boxes(c):
    rows = (("carbon", "C", "[He] 2s2 2p2", {}), ("nitrogen", "N", "[He] 2s2 2p3", {}),
            ("oxygen", "O", "[He] 2s2 2p4", {"mark": {"2p": (4,)}}),
            ("carbon", "C", "[He] 2s2 2p2", {"arrows": {"2p": "uu - -"}, "wrong": True}))
    for i, (name, symbol, configuration, more) in enumerate(rows):
        boxes.draw(c, configuration, of=symbol, at=(0, -1.35 * i), title=name, counts=True, **more)
```

### fig-boxes-by-energy

Left: the floors stand in the order of n + l at equal distances. This order is a rule for the filling, and not a scale of energy. Right: an atom and its ion.

![fig-boxes-by-energy](fig-boxes-by-energy.png)

In Vietnamese:

![fig-boxes-by-energy in Vietnamese](fig-boxes-by-energy.vi.png)

```python
@figure("fig-boxes-by-energy", size=(FULL, 2.4), panels=2, share=False, kind="orbital",
        alt="The boxes of iron as floors in the order of n plus l: 1s, 2s, 2p, 3s, 3p, 4s and 3d from the bottom to "
            "the top, with six electrons in 3d. Beside it the boxes of 4s and 3d for Fe and for Fe2+: the ion has lost "
            "the two electrons of 4s.")
def boxes_by_energy(a, b):
    boxes.draw(a, "1s2 2s2 2p6 3s2 3p6 3d6 4s2", of="Fe", by="energy", side=0.45)
    a.caption = "iron, not to scale"
    boxes.draw(b, "[Ar] 3d6 4s2", of="Fe", title="Fe", space=0.8, side=0.45)
    boxes.draw(b, "[Ar] 3d6", of="Fe^2+", empty=("4s",), at=(0, -1.35), title=r"$\mathrm{Fe}^{2+}$",
               space=0.8, side=0.45)
    b.caption = "the atom and its ion"
```

## chem.py

Examples of the chemistry kit (chb.figlib.chem): the three views, beakers, gases and crystals.

### fig-three-views-salt

The three views of salt in water. One ball stands for 0.01 mol, so 0.08 mol of salt gives eight ions of each kind. The library counts them, and an equation that is not balanced is an error.

![fig-three-views-salt](fig-three-views-salt.png)

In Vietnamese:

![fig-three-views-salt in Vietnamese](fig-three-views-salt.vi.png)

```python
@figure("fig-three-views-salt", size=(FULL, 1.8), panels=3,
        alt="Three panels. A beaker with a clear liquid. Eight sodium ions and eight chloride ions far apart. The "
            "equation of salt that dissolves, with the amounts.")
def three_views_salt(see, do, symbols):
    ch.three_views(see, do, symbols)
    ch.beaker(see, 3.0, 0.9, 6.0, 7.2, volume=100, marks=(50, 100))
    ions = ch.from_amounts({"Na+": 0.08, "Cl-": 0.08}, each=0.01)
    ch.box(do, 0, 0, 10, 9, fill="accent!14")
    ch.fill(do, ch.Vessel((0.1, 2.0, 9.9, 8.9)), ions, r=0.7, seed=4, show="symbol")
    ch.not_to_scale(do, (5, 1.6), water=True)
    states = {"NaCl": "s", "Na+": "aq", "Cl-": "aq"}
    ch.conserved({"NaCl": 1}, {"Na+": 1, "Cl-": 1})
    symbols.label((5, 7.4), ch.terms({"NaCl": 1}, states), pos="center")
    symbols.arrow((5, 6.6), (5, 5.3))
    symbols.label((5, 4.5), ch.terms({"Na+": 1, "Cl-": 1}, states), pos="center")
    symbols.label((5, 2.0), r"n = 0.08\,\mathrm{mol}", pos="center")
```

### fig-gas-reaction

Nitrogen and hydrogen before and after the reaction. The reaction stops when the hydrogen is used up, and the library checks that both boxes have the same atoms.

![fig-gas-reaction](fig-gas-reaction.png)

In Vietnamese:

![fig-gas-reaction in Vietnamese](fig-gas-reaction.vi.png)

```python
@figure("fig-gas-reaction", size=(FULL, 2.4), panels=2,
        alt="Two boxes of the same size. Before: four nitrogen molecules and nine hydrogen molecules. After: six "
            "ammonia molecules and one nitrogen molecule.")
def gas_reaction(a, b):
    before = {"N2": 4, "H2": 9}
    after = ch.react(before, {"N2": 1, "H2": 3}, {"NH3": 2})
    for c, contents, seed in ((a, before, 3), (b, after, 8)):
        v = ch.box(c, 0, 0, 12, 6)
        ch.fill(c, v, contents, r=0.5, seed=seed)
        ch.key(c, (1.6, -1.2), contents, step=6, count=True)
        ch.not_to_scale(c, (6, -2.7))
        c.view(0, 12, -3.1, 6)
    a.caption, b.caption = "before", "after"
```

### fig-states

The same twenty atoms of argon as a solid, a liquid and a gas. In the liquid the atoms touch: there is no wide empty space between them. The top of the liquid follows from the number of atoms.

![fig-states](fig-states.png)

In Vietnamese:

![fig-states in Vietnamese](fig-states.vi.png)

```python
@figure("fig-states", size=(FULL, 2.0), panels=3,
        alt="Three boxes with twenty argon atoms each: in rows, close with no order, and far apart.")
def states(a, b, c):
    for canvas, state in ((a, "solid"), (b, "liquid"), (c, "gas")):
        v = ch.box(canvas, 0, 0, 6.6, 7)
        ch.fill(canvas, v, {"Ar": 20}, r=0.5, state=state, seed=2, show="symbol")
        canvas.caption = state
    ch.not_to_scale(a, (3.3, 6.2))
```

### fig-pressure-count

A gas at 298 K in the same volume of 1 litre at three pressures. The amount follows from pV = nRT, and the number of balls from the amount.

![fig-pressure-count](fig-pressure-count.png)

In Vietnamese:

![fig-pressure-count in Vietnamese](fig-pressure-count.vi.png)

```python
@figure("fig-pressure-count", size=(WIDE, 1.9), panels=3,
        alt="Three boxes of the same volume at 1, 2 and 3 bar with four, eight and twelve molecules of oxygen.")
def pressure_count(a, b, c):
    each = ch.gas_amount(1.0, 1.0, 298) / 4
    for canvas, p in ((a, 1.0), (b, 2.0), (c, 3.0)):
        n = ch.gas_amount(p, 1.0, 298)
        v = ch.box(canvas, 0, 0, 8, 7)
        ch.fill(canvas, v, ch.from_amounts({"O2": n}, each), r=0.5, seed=5)
        canvas.caption = f"${p:g}\\,\\mathrm{{bar}}$, ${1000 * n:.0f}\\,\\mathrm{{mmol}}$"
        canvas.view(0, 8, -1.2, 7)
    ch.not_to_scale(b, (4, -0.7))
```

### fig-dilution

The same amount of copper sulfate in 50 mL and in 100 mL of solution. The number of ions stays, and the concentration is one half.

![fig-dilution](fig-dilution.png)

In Vietnamese:

![fig-dilution in Vietnamese](fig-dilution.vi.png)

```python
@figure("fig-dilution", size=(FULL, 2.0), panels=3, ratios=(5, 5, 3),
        alt="Two beakers with the same four copper ions and four sulfate ions, in 50 mL and in 100 mL, and the key.")
def dilution(a, b, names):
    amount = {"Cu^2+": 0.004, "SO4^2-": 0.004}
    ions = ch.from_amounts(amount, each=0.001)
    for c, volume in ((a, 50), (b, 100)):
        v = ch.beaker(c, 0, 0, 11, 11, volume=volume, marks=(50, 100))
        ch.fill(c, v, ions, r=0.5, seed=3)
        c.caption = f"${1000 * amount['Cu^2+'] / volume:.2f}\\,\\mathrm{{mol/L}}$"
    ch.key(names, (0, 7), ions, r=0.5, step=3, down=True)
    ch.not_to_scale(names, (-1.4, 1.2), pos="right", water=True, line=1.2)
    names.view(-1.6, 5, 0, 11)
    names.caption = "key"
```

### fig-crystal-salt

The cell of sodium chloride, drawn from its lattice. The library counts the ions that belong to the cell by their shares, and finds the nearest neighbours.

![fig-crystal-salt](fig-crystal-salt.png)

In Vietnamese:

![fig-crystal-salt in Vietnamese](fig-crystal-salt.vi.png)

```python
@figure("fig-crystal-salt", size=(WIDE, 2.6), panels=2, view=(-62, 18), ratios=(2, 1),
        alt="The cell of sodium chloride, with chloride ions on the corners and faces and sodium ions between them, "
            "and the count of four ions of each kind.")
def crystal_salt(a, b):
    salt = ch.rock_salt("Na+", "Cl-")
    n = ch.crystal(a, salt, r={"Na+": 0.125, "Cl-": 0.155})
    a.caption = "one cell"
    ch.key(b, (0, 1.1), n, r=0.14, step=0.4, down=True, show="symbol", count=True)
    b.text((-0.14, 0.3), f"${ch.neighbours(salt)[0]}$ neighbours", pos="right")
    ch.not_to_scale(b, (-0.14, 0.1), pos="right")
    b.caption = "the count"
```

## chemgraphs.py

Examples of the graphs of the chemistry kit (chb.figlib.chem): rates, titration, Arrhenius, profiles, spectra.

### fig-concentration-time

The decay of dinitrogen pentoxide at 65 °C, with the rate constant of Daniels and Johnston (1921). The curves come from the rate law, so the sum of the nitrogen stays the same. The small part of the dioxide that joins to dinitrogen tetroxide is left out.

![fig-concentration-time](fig-concentration-time.png)

In Vietnamese:

![fig-concentration-time in Vietnamese](fig-concentration-time.vi.png)

```python
@figure("fig-concentration-time", size=(WIDE, 2.5),
        alt="Three curves against time in minutes. Dinitrogen pentoxide falls and halves each 2.4 minutes. Nitrogen "
            "dioxide rises to twice the first concentration, and oxygen to one half of it.")
def concentration_time(c):
    k = PER_MINUTE[-1]
    # The rate of the step is k c / 2, because the step uses two molecules.
    step = ch.Step({"N2O5": 2}, {"NO2": 4, "O2": 1}, k / 2, {"N2O5": 1})
    t, conc = ch.course([step], {"N2O5": 10.0}, 12.0)
    f = pl.Frame(c, (0, 12), (0, 20), box=(0, 0, 9, 4.6))
    f.axes("t", "c", "min", "mmol/L", xticks=range(0, 13, 2), yticks=range(0, 21, 5))
    half = ch.half_life(k)
    for i in (1, 2, 3):
        c.helper(f(i * half, 0), f(i * half, 10 / 2 ** i))
        c.helper(f(0, 10 / 2 ** i), f(i * half, 10 / 2 ** i))
        f.point(i * half, 10 / 2 ** i)
    for s, colour, dash in (("N2O5", "series1", "solid"), ("NO2", "series2", "dashed"), ("O2", "series3", "dotted")):
        f.curve((t, conc[s]), color=colour, dash=dash)
        c.label(f(10, conc[s][-1] if s != "N2O5" else 0.7), ch.tex(s), pos="above", color=colour, gap=5)
```

### fig-titration

The titration of 25 mL of acetic acid, 0.1 mol/L, with sodium hydroxide of the same concentration. Each point is the solution of the charge balance. The dashed curve is that of hydrochloric acid.

![fig-titration](fig-titration.png)

In Vietnamese:

![fig-titration in Vietnamese](fig-titration.vi.png)

```python
@figure("fig-titration", size=(WIDE, 2.7),
        alt="The pH of 25 mL of acetic acid against the volume of sodium hydroxide. The curve starts at 2.9, passes "
            "4.76 at 12.5 mL and rises steeply through 8.7 at 25 mL. The curve of hydrochloric acid starts at 1.")
def titration(c):
    weak = ch.Titration(25, 0.1, 0.1, pka=(4.76,))
    strong = ch.Titration(25, 0.1, 0.1)
    f = pl.Frame(c, (0, 40), (0, 14), box=(0, 0, 8.4, 5))
    f.axes("V", r"\mathrm{pH}", "mL", xticks=range(0, 41, 5), yticks=range(0, 15, 2))
    ch.indicator(f, 8.2, 10.0, "phenolphthalein", at=0.6)
    f.curve(strong.curve(40), color="ink", dash="dashed", width=0.8)
    f.curve(weak.curve(40))
    e = weak.equivalence()[0]
    f.point(e / 2, weak.ph(e / 2), r"\mathrm{pH} = \mathrm{p}K_\mathrm{a}", pos="below right")
    f.point(e, weak.ph(e))
    c.text(f(e, weak.ph(e)), "equivalence point", pos="right", gap=6)
    c.label(f(8, weak.ph(8)), ch.tex("CH3COOH"), pos="above", color="accent", gap=5)
    c.label(f(14, strong.ph(14)), ch.tex("HCl"), pos="below", gap=4)
```

### fig-arrhenius

The graph of Arrhenius for the decay of dinitrogen pentoxide, from the rate constants that Daniels and Johnston measured in 1921. The library fits the line, and the slope gives the activation energy.

![fig-arrhenius](fig-arrhenius.png)

In Vietnamese:

![fig-arrhenius in Vietnamese](fig-arrhenius.vi.png)

```python
@figure("fig-arrhenius", size=(WIDE, 2.6),
        alt="Six points of ln k against 1000 K over T, close to a straight line that falls from 65 to 0 degrees "
            "Celsius. The slope gives an activation energy of 103 kJ/mol.")
def arrhenius(c):
    line = ch.arrhenius(CELSIUS, PER_MINUTE)
    f = pl.Frame(c, (2.9, 3.7), (-11, 0), box=(0, 0, 8.4, 4.8))
    f.axes(r"10^3\,\mathrm{K}/T", r"\ln(k/\mathrm{min}^{-1})", xticks=[2.9 + 0.1 * i for i in range(9)],
           xticklabels=[f"{2.9 + 0.1 * i:.1f}" for i in range(9)], yticks=range(-10, 1, 2))
    f.fit_line(line.fit, 2.92, 3.69)
    for t, x, y in zip(CELSIUS, line.x, line.y, strict=True):
        f.point(x, y, f"{t}\\,^\\circ\\mathrm{{C}}", pos="above right")
    c.label(f(3.0, -8.4), rf"E_\mathrm{{a}} = {line.energy:.0f} \pm {line.energy_err:.0f}\,\mathrm{{kJ/mol}}",
            pos="right", color="accent")
```

### fig-energy-profile

A reaction without and with a catalyst. The catalyst opens another path with two lower tops, and the levels of the reactants and of the products stay. The levels have no source, so the figure says that it is drawn.

![fig-energy-profile](fig-energy-profile.png)

In Vietnamese:

![fig-energy-profile in Vietnamese](fig-energy-profile.vi.png)

```python
@figure("fig-energy-profile", size=(WIDE, 2.7),
        alt="Energy against the progress of a reaction. The curve without a catalyst rises to one high top. The dashed "
            "curve with a catalyst has two lower tops. Both start and end at the same levels, and the end is lower.")
def energy_profile(c):
    window = {"low": -75, "high": 110, "height": 5.0}
    plain = ch.profile(c, (0, 95, -45), xs=(0, 4, 8), color="series1", **window)
    ch.profile(c, (0, 52, 22, 40, -45), xs=(0, 2.6, 4, 5.4, 8), color="series2", dash="dashed", axes=False, **window)
    plain.rise(0, 1, r"E_\mathrm{a}", x=4.0 - 2.2, pos="left")
    plain.rise(0, 2, r"\Delta E", x=9.0, pos="right")
    c.text(plain.at(0), "reactants", pos="below")
    c.text(plain.at(2), "products", pos="below")
    c.text(plain.at(1), "without a catalyst", pos="above", color="series1")
    c.text((4, 22 * plain.scale), "with a catalyst", pos="below", color="series2", gap=5)
```

### fig-spectrum-nmr

The proton NMR spectrum of ethyl acetate in deuterated chloroform at 300 MHz, calculated from the shifts and couplings that Fulmer and others measured (2010, doi 10.1021/om100106e). The boxes stretch the shift 12 times.

![fig-spectrum-nmr](fig-spectrum-nmr.png)

In Vietnamese:

![fig-spectrum-nmr in Vietnamese](fig-spectrum-nmr.vi.png)

```python
@figure("fig-spectrum-nmr", size=(FULL, 2.6),
        alt="The proton NMR spectrum of ethyl acetate, with the shift growing to the left. A quartet at 4.12 ppm for "
            "two protons, a singlet at 2.05 for three, a triplet at 1.26 for three. Two boxes show the splitting.")
def spectrum_nmr(c):
    mhz, signals = 300, (ch.Signal(4.12, 2, ((7, 3),)), ch.Signal(2.05, 3), ch.Signal(1.26, 3, ((7, 2),)))
    spectrum = ch.nmr(signals, mhz, width=1.5)
    top = 1.05 * max(ch.sample(spectrum, 5, 0.5)[1])
    f = ch.spectrum(c, 5.0, 0.5, top, box=(0, 0, 12, 4.2), ticks=(5, 4, 3, 2, 1), minor=(4.5, 3.5, 2.5, 1.5, 0.5),
                    x=r"\delta", unit="ppm")
    f.curve(ch.sample(spectrum, 5, 0.5), width=0.8)
    for s in signals:
        if s.couplings:
            wide = 0.055
            x, y = f(s.shift, 0.62 * top)
            w = 12 * wide * abs(f.kx)
            c.polygon([(x - w, y), (x + w, y), (x + w, y + 1.8), (x - w, y + 1.8)], color="muted", width=0.4)
            g = pl.Frame(c, (s.shift + wide, s.shift - wide), (0, 1.15 * max(spectrum(p) for p, _ in s.lines(mhz))),
                         (x - w, y, x + w, y + 1.8))
            g.curve(ch.sample(spectrum, s.shift + wide, s.shift - wide), width=0.8)
    c.label(f(4.09, 0.15 * top), r"\mathrm{CH_2}", pos="right", gap=4)
    c.label(f(1.23, 0.15 * top), r"\mathrm{CH_3}", pos="right", gap=4)
    c.label(f(2.07, 0.5 * top), r"\mathrm{CH_3CO}", pos="left", gap=4)
    c.text(f(2.95, 0.9 * top), "calculated", color="muted")
```

### fig-spectrum-ir

The first vibration band of hydrogen chloride with chlorine-35 at 298 K, calculated from the constants of the molecule (Huber and Herzberg 1979, in the NIST Chemistry WebBook). The gap marks the vibration itself: no line has J the same in both levels.

![fig-spectrum-ir](fig-spectrum-ir.png)

In Vietnamese:

![fig-spectrum-ir in Vietnamese](fig-spectrum-ir.vi.png)

```python
@figure("fig-spectrum-ir", size=(FULL, 2.4),
        alt="The infrared band of hydrogen chloride, with the wavenumber growing to the left. Two groups of sharp "
            "lines, R on the left and P on the right, with a gap at 2885 per centimetre.")
def spectrum_ir(c):
    gas = ch.Diatomic(we=2990.946, wexe=52.8186, be=10.59341, alpha=0.30718, de=5.3194e-4)
    lines = gas.band(298)
    f = ch.spectrum(c, 3100, 2660, 1.0, box=(0, 0, 12, 4), ticks=range(2700, 3101, 100), minor=range(2750, 3100, 100),
                    x=r"\tilde\nu", unit="cm^{-1}", y="T")
    light = ch.transmittance(lines)
    xs = [3100 - 0.25 * i for i in range(1761)]
    f.curve((xs, [light(x) for x in xs]), width=0.7)
    middle = gas.term(1, 0) - gas.term(0, 0)
    c.brace(f(3080, 1.05), f(middle + 8, 1.05), r"\mathrm{R}")
    c.brace(f(middle - 8, 1.05), f(2668, 1.05), r"\mathrm{P}")
    c.text(f(3095, 0.06), "calculated", pos="right", color="muted")
```

## chemsets.py

Examples of the sets of the chemistry kit (chb.figlib.chem): the periodic table, glassware, metal crystals.

### fig-periodic-table

The first ionization energy on the periodic table, from the values of the NIST Atomic Spectra Database. In general it rises along a period and falls down a group, with exceptions such as boron after beryllium. The elements from 109 on have no value there.

![fig-periodic-table](fig-periodic-table.png)

In Vietnamese:

![fig-periodic-table in Vietnamese](fig-periodic-table.vi.png)

```python
@figure("fig-periodic-table", size=(FULL, 3.4),
        alt="The periodic table with the first ionization energy of each element in five steps of one colour. The "
            "energy rises from left to right and falls from top to bottom. Helium has the highest value.")
def periodic_table(c):
    table = pl.read_table(os.path.join(DATA, "ionization-energy.csv"))
    symbols = ch.SYMBOLS
    values = {symbols[int(n) - 1]: e for n, e in zip(table["number"], table["energy"], strict=True)}
    ch.ptable(c, values, steps=(3, 6, 8, 10, 14, 25), title="first ionization energy (eV)")
```

### fig-glassware

The apparatus of a titration and of a simple distillation. The burette has given 12.5 mL, so the flask holds the 25 mL of the start and these 12.5 mL. In the condenser the water goes in at the low end.

![fig-glassware](fig-glassware.png)

In Vietnamese:

![fig-glassware in Vietnamese](fig-glassware.vi.png)

```python
@figure("fig-glassware", size=(FULL, 3.5), panels=2, ratios=(2, 5),
        alt="Two drawings. A burette on a stand over a conical flask, for a titration. A round flask on a heater with "
            "a still head, a thermometer, a sloping condenser and a flask that takes the liquid, for a distillation.")
def glassware(a, b):
    glass, given = ch.glass, 12.5
    flask = glass.conical_flask(a, (0, 0), 250, liquid=25 + given)
    burette = glass.burette(a, flask.port("mouth") - (0, 1.2), 50, reading=given, length=20)
    glass.stand(a, 6.5, 0, 39, clamps=[burette.port("clamp")], width=11)
    a.text((6.5, burette.port("side")[1]), "burette", pos="right", gap=5)
    a.text((0, -0.7), "conical flask", pos="below", gap=4)
    a.caption = "titration"

    pot = glass.round_flask(b, (0, 0), 250, liquid=110)
    glass.heater(b, (0, 0.05))
    top = glass.still(b, pot.port("mouth"))
    end = top.port("end")
    glass.conical_flask(b, (end[0], end[1] - 9.6), 100, liquid=30)
    b.text(top.port("thermometer"), "thermometer", pos="right", gap=6)
    b.text(top.port("condenser"), "condenser", pos="above right", gap=4)
    b.text(top.port("water in"), "water in", pos="below left", gap=2)
    b.text(top.port("water out"), "water out", pos="above", gap=3)
    b.caption = "distillation"
```

### fig-crystals-metals

The cells of iron, copper and magnesium, drawn from their lattices. The library counts the neighbours and the part of the space that balls fill when they touch. The cell of magnesium has the height for balls that touch, not a measured one.

![fig-crystals-metals](fig-crystals-metals.png)

In Vietnamese:

![fig-crystals-metals in Vietnamese](fig-crystals-metals.vi.png)

```python
@figure("fig-crystals-metals", size=(FULL, 2.4), panels=3, view=(-62, 18),
        alt="Three cells of metals: iron with two atoms, copper with four, magnesium with two. Below each one, the "
            "number of neighbours and the part of the space that the balls fill.")
def crystals_metals(a, b, c):
    c.camera = Camera(-20, 16)
    for canvas, crystal, s in ((a, ch.bcc("Fe"), "Fe"), (b, ch.fcc("Cu"), "Cu"), (c, ch.hcp("Mg"), "Mg")):
        ch.crystal(canvas, crystal, r=0.17)
        n, _, _ = ch.neighbours(crystal)
        canvas.caption = f"${ch.tex(s)}$, ${n}$ neighbours, ${100 * ch.packing(crystal):.0f}\\%$"
```

## domains.py

Groups of electrons round an atom (chb.figlib.domains): the arrangements, lone pairs, angles and dipole arrows.

### fig-five-arrangements

Two to six equal groups at their best places. The caption is the name that `domains.names` gives.

![fig-five-arrangements](fig-five-arrangements.png)

In Vietnamese:

![fig-five-arrangements in Vietnamese](fig-five-arrangements.vi.png)

```python
@figure("fig-five-arrangements", size=(FULL, 1.75), panels=5, share=False, kind="molecule-3d",
        alt="A white ball A with two, three, four, five and six balls X round it: a line, a flat triangle, a "
            "tetrahedron, a double pyramid on a triangle and an octahedron.")
def five_arrangements(*panels):
    for n, c in enumerate(panels, start=2):
        domains.groups(c, n, scale=0.55, turn=25, tilt=12)
        c.caption = f"{n} groups"
```

### fig-electron-groups

Four groups as clouds, as the balloons of the home lab, then with lone pairs. The groups give the frame, and the atoms give the name of the shape.

![fig-electron-groups](fig-electron-groups.png)

In Vietnamese:

![fig-electron-groups in Vietnamese](fig-electron-groups.vi.png)

```python
@figure("fig-electron-groups", size=(FULL, 1.6), panels=4, share=False, kind="molecule-3d",
        alt="Four drops round an atom, then the same with one and with two lone pairs in teal, and then only the "
            "atoms of the last one, which make a bent shape.")
def electron_groups(a, b, c, d):
    domains.groups(a, 4, clouds=True, centre="", scale=0.5)
    a.caption = "four clouds"
    domains.groups(b, 4, 1, centre="N", ends="H", scale=0.62)
    b.caption = "one lone pair"
    domains.groups(c, 4, 2, centre="O", ends="H", scale=0.62, turn=35)
    c.caption = "two lone pairs"
    domains.groups(d, 4, 2, centre="O", ends="H", scale=0.62, turn=35, lobes=False)
    d.caption = domains.names(4, 2)[1]
```

### fig-dipole-arrows

The arrows of the bonds in ink, each from the negative end to the positive end, and their sum in the accent. In a straight molecule the sum is zero, and no arrow is drawn. The sizes are in debye: 1.51 D for each O-H bond gives the 1.85 D of water. The size for C=O here is only an example.

![fig-dipole-arrows](fig-dipole-arrows.png)

In Vietnamese:

![fig-dipole-arrows in Vietnamese](fig-dipole-arrows.vi.png)

```python
@figure("fig-dipole-arrows", size=(FULL, 1.75), panels=3, share=False, kind="molecule-3d",
        alt="Carbon dioxide with two arrows that point at each other, water with its lone pairs and its angle of 104.5 "
            "degrees, and water with two arrows from O to H and a thick arrow between them, their sum.")
def dipole_arrows(a, b, c):
    line, bent = (molecules.structure(f"structures/{name}.yaml") for name in ("carbon-dioxide", "water"))
    domains.molecule(a, line, lobes=(), arrows={(1, 2): 1.5, (3, 2): 1.5}, total=True, scale=0.8)
    a.caption = "the arrows cancel"
    domains.molecule(b, bent, angles=[(2, 1, 3)], scale=1.2, turn=25)
    b.caption = "the measured angle"
    domains.molecule(c, bent, lobes=(), arrows={(1, 2): 1.51, (1, 3): 1.51}, total=True, scale=1.2)
    c.caption = "the arrows add"
```

## elements.py

The colours of the elements (chb.figlib.elements): the common elements, their marks and the roles.

### fig-element-colours

The sixteen common elements. Each has a colour, a symbol for a large ball, and a mark for a small one.

![fig-element-colours](fig-element-colours.png)

```python
@figure("fig-element-colours", size=(FULL, 1.75),
        alt="Sixteen balls in two rows, one for each common element, with the symbol in the ball and a small ball with "
            "the mark of the element beside it.")
def element_colours(c):
    for i, s in enumerate(el.COMMON):
        x, y = 1.9 * (i % 8), -1.5 * (i // 8)
        el.atom(c, (x, y), s, r=0.5)
        el.atom(c, (x + 0.85, y), s, r=0.22, show="mark")
```

## levels.py

Energy levels (chb.figlib.levels): lines at their heights, and jumps whose numbers are computed.

### fig-levels

The heights are to scale. The wavelengths and the energy at the arrows come from the levels and not from the text of the program. The wavelengths are the ones in a vacuum.

![fig-levels](fig-levels.png)

In Vietnamese:

![fig-levels in Vietnamese](fig-levels.vi.png)

```python
@figure("fig-levels", size=(WIDE, 3.2), kind="graph",
        alt="The levels of hydrogen on an axis from -14 to 1 eV. The level n = 1 is at -13.6 eV, and the levels from "
            "n = 2 to n = 5 come closer to zero. Three arrows end at n = 2, from n = 3, 4 and 5, with 656, 486 and 434 "
            "nm. One arrow goes from n = 1 to the grey field above zero, with 13.6 eV.")
def energy_levels(c):
    a = levels.Axis(c, -14, 1, step=2, height=6.4)
    h = a.column({f"n = {n}": -RYDBERG / n**2 for n in range(1, 6)}, width=4.6)
    a.free("free electron", x1=h.x1)
    h.jump("n = 3", "n = 2", "nm", x=0.36, at=-4.4)
    h.jump("n = 4", "n = 2", "nm", x=0.6, at=-4.4)
    h.jump("n = 5", "n = 2", "nm", x=0.84, at=-4.4)
    h.jump("n = 1", 0.0, "eV", x=0.1, at=-8)
```

### fig-levels-even

Left: electrons on levels, and the jump of the highest one. Right: the same ladder of hydrogen at equal distances, for a figure where the order counts and not the distance.

![fig-levels-even](fig-levels-even.png)

In Vietnamese:

![fig-levels-even in Vietnamese](fig-levels-even.vi.png)

```python
@figure("fig-levels-even", size=(FULL, 2.6), panels=2, share=False, kind="graph",
        alt="Left: the levels of an electron in a box, at 1, 4, 9 and 16 units of energy, with two electrons in each "
            "of the lowest two and an arrow from the second to the third. Right: the first levels of the atom in equal "
            "steps, with the words not to scale.")
def levels_even(a, b):
    box = levels.Axis(a, 0, 17, height=4.6, numbers=False)
    w = box.column({f"n = {n}": n**2 for n in range(1, 5)}, width=2.8)
    for n in (1, 2):
        w.electrons(f"n = {n}", "ud", x=0.3)
    w.jump("n = 2", "n = 3", "light", x=0.65)
    a.caption = "electrons in a box"
    ladder = {f"n = {n}": -RYDBERG / n**2 for n in range(1, 5)}
    e = levels.Axis(b, even=ladder.values(), height=4.6)
    h = e.column(ladder, width=2.8)
    h.jump("n = 4", "n = 1", x=0.2)
    h.jump("n = 2", "n = 1", x=0.6)
    b.caption = "two jumps, two lines"
```

## linalg.py

Gallery: the linear algebra kit.

### gallery-vectors

The parallelogram rule, and the combination 2u + v on the grid of u and v.

![gallery-vectors](gallery-vectors.png)

```python
@figure("gallery-vectors", size=(FULL, 1.9), panels=2)
def vectors(a, b):
    la.parallelogram(a, (2.2, 0.4), (0.8, 1.5))
    a.caption = "the sum"
    la.combination(b, (1.0, 0.3), (0.3, 0.8), 2, 1, grid=(-1, 3, -1, 2))
    b.caption = "a combination"
```

### gallery-unit-square

The unit square, and its image under a matrix A with its area det A.

![gallery-unit-square](gallery-unit-square.png)

```python
@figure("gallery-unit-square", size=(FULL, 1.8), panels=2)
def unit_square(a, b):
    a.grid(-0.5, 3.5, -0.5, 2.5)
    la.unit_square(a)
    a.caption = "the unit square"
    b.grid(-0.5, 3.5, -0.5, 2.5)
    la.unit_square(b, [[2, 1], [0.5, 1.5]])
    b.caption = r"its image under $A$"
```

### gallery-planes

Three planes, in depth order, that meet in one point. The kind comes from the ranks, in fractions.

![gallery-planes](gallery-planes.png)

```python
@figure("gallery-planes", size=(HALF, 2.0), view=best_view([r[:3] for r in ROWS]))
def planes(c):
    assert la.planes_meet(c, ROWS, half=1.5, center=(1, 2, 3), point_label="(1,2,3)") == "one"
```

### gallery-row-reduction

The steps of Gauss-Jordan elimination, in exact fractions. TeX sets the table.

![gallery-row-reduction](gallery-row-reduction.png)

```python
@figure("gallery-row-reduction", size=(FULL, 2.6))
def row_reduction(c):
    la.row_reduction(c, [[1, 1, 1, 6], [2, 1, -1, 1], [1, -1, 2, 5]], per_row=3)
```

### gallery-complex

The complex plane with z = 2 + i, its modulus and its argument.

![gallery-complex](gallery-complex.png)

```python
@figure("gallery-complex", size=(HALF, 2.0))
def complex_plane(c):
    la.complex_plane(c, 2 + 1j)
```

## mechanisms.py

Mechanisms from records (chb.figlib.molecules, chb.mechanism): curved arrows that the check follows.

### fig-sn2

One step with two arrows. Each arrow starts at electrons, and the check moves them and finds the product of the record.

![fig-sn2](fig-sn2.png)

```python
@figure("fig-sn2", size=(WIDE, 1.0),
        alt="A lone pair of the hydroxide ion goes to the carbon of bromomethane, and the pair of the C-Br bond goes "
            "to Br. The products are methanol and the bromide ion.")
def sn2(c):
    molecules.steps(c, molecules.mechanism("mechanisms/sn2-bromomethane.yaml"), letters=(2,))
```

### fig-proton-transfer

The arrow goes from the lone pair to the proton. A record with an arrow that starts at the proton is an error.

![fig-proton-transfer](fig-proton-transfer.png)

```python
@figure("fig-proton-transfer", size=(WIDE, 1.0),
        alt="A lone pair of water goes to the hydrogen of hydrogen chloride, and the pair of the H-Cl bond goes to Cl. "
            "The products are the oxonium ion and the chloride ion.")
def proton_transfer(c):
    molecules.steps(c, molecules.mechanism("mechanisms/proton-transfer.yaml"))
```

### fig-ester-hydrolysis

Four states in two lines. The record names no lone pair: the drawing and the check count them from the bonds and the charges.

![fig-ester-hydrolysis](fig-ester-hydrolysis.png)

```python
@figure("fig-ester-hydrolysis", size=(FULL, 2.4),
        alt="Three steps: hydroxide adds to the carbon of the C=O group of ethyl ethanoate; the double bond comes back "
            "and the ethoxide ion leaves; ethoxide takes the proton of ethanoic acid.")
def ester_hydrolysis(c):
    molecules.steps(c, molecules.mechanism("mechanisms/ester-hydrolysis.yaml"), rows=(2, 2))
```

### fig-benzene-kekule

Two drawings of one molecule, with the sign `<->`. The arrows move three pairs round the ring.

![fig-benzene-kekule](fig-benzene-kekule.png)

```python
@figure("fig-benzene-kekule", size=(WIDE, 1.1),
        alt="Benzene with its double bonds in the two possible sets of places, a double-headed arrow between them, and "
            "three curved arrows that move the pairs.")
def benzene_kekule(c):
    molecules.steps(c, molecules.mechanism("mechanisms/benzene-kekule.yaml"))
```

### fig-chlorination

Half arrows, with one electron each. HCl leaves after the first step and Cl2 comes in, and the record says so.

![fig-chlorination](fig-chlorination.png)

```python
@figure("fig-chlorination", size=(FULL, 1.0),
        alt="A chlorine atom takes a hydrogen atom from methane; the methyl radical takes a chlorine atom from Cl2. "
            "Half arrows move one electron each.")
def chlorination(c):
    molecules.steps(c, molecules.mechanism("mechanisms/methane-chlorination.yaml"), letters=(3,))
```

### fig-addition

An arrow from a double bond, then an arrow to the carbon of a carbocation.

![fig-addition](fig-addition.png)

```python
@figure("fig-addition", size=(FULL, 1.5),
        alt="The double bond of propene takes the proton of hydrogen bromide. The bromide ion then adds to the "
            "carbocation, and the product is 2-bromopropane.")
def addition(c):
    molecules.steps(c, molecules.mechanism("mechanisms/propene-hbr.yaml"))
```

## models.py

Models that stand in space (chb.figlib.models): the still pictures of the figures that turn on the web.

### fig-water-turns

One rigid molecule from three sides, with the measured places of its atoms. The angle on the page changes, and the angle of the molecule does not. On the web this is `interactive=water`.

![fig-water-turns](fig-water-turns.png)

In Vietnamese:

![fig-water-turns in Vietnamese](fig-water-turns.vi.png)

```python
@figure("fig-water-turns", size=(FULL, 1.25), panels=3, share=False,
        alt="Water as a red ball with two white balls, from the front, half turned, and along the plane of the "
            "molecule, where one H covers the other.")
def water_turns(a, b, c):
    water = molecules.structure("structures/water.yaml")
    for canvas, turn, words in ((a, 0, "from the front"), (b, 50, "turned by $50^\\circ$"), (c, 90, "from the side")):
        models.molecule(canvas, water, turn=turn, tilt=10, scale=1.05)
        canvas.caption = words
```

### fig-benzene-pi

The six pi orbitals of benzene by the method of Hückel, from the lowest. The size of a ball is the share of the atom, and teal and white are the two signs. On the web this is `interactive=benzene`.

![fig-benzene-pi](fig-benzene-pi.png)

In Vietnamese:

![fig-benzene-pi in Vietnamese](fig-benzene-pi.vi.png)

```python
@figure("fig-benzene-pi", size=(FULL, 3.3), panels=6, cols=3, share=False,
        alt="Benzene six times, with teal and white balls above and below its carbon atoms. In the lowest orbital "
            "all the balls above are teal. The number of changes of sign across the ring grows to three.")
def benzene_pi(*panels):
    benzene = molecules.structure("structures/benzene.yaml")
    for canvas, (x, _, coefficients) in zip(panels, orbitals.ring(6), strict=True):
        models.pi_orbital(canvas, benzene, coefficients, scale=0.4)
        canvas.caption = f"$E = \\alpha {x:+.0f}\\beta$".replace("1", "")
```

### fig-carvone-hands

Two molecules that are mirror images, then one on the other after the best rotation. The misfit is the root mean square distance of the C and O atoms. On the web this is `interactive=carvone`.

![fig-carvone-hands](fig-carvone-hands.png)

In Vietnamese:

![fig-carvone-hands in Vietnamese](fig-carvone-hands.vi.png)

```python
@figure("fig-carvone-hands", size=(FULL, 1.5), panels=3, share=False, ratios=(1.15, 1.15, 1),
        alt="The two hands of carvone as mirror images, and the second one in teal on the first one: the rings meet "
            "and the side groups do not.")
def carvone_hands(r, s, both):
    one, two = (molecules.structure(f"structures/carvone-{h}.yaml") for h in "rs")
    models.molecule(r, one, turn=25, tilt=15, scale=0.46)
    r.caption = "(R)-carvone"
    models.molecule(s, two, turn=180 - 25, tilt=15, scale=0.46)      # its record is the mirror image z to -z
    s.caption = "(S)-carvone"
    places, misfit = models.fit(one, two)
    ghost = models.pieces(both, two, 25, 15, 0.5, hydrogens=False, xyz=places, ghost=True)
    models.molecule(both, one, turn=25, tilt=15, scale=0.5, hydrogens=False, more=ghost)
    both.caption = f"a misfit of {misfit:.2f} \\r{{A}}"
```

### fig-orbitals

Each dot is one place of the electron, drawn from the square of the exact function. Teal is plus and black is minus. The scale bars differ. On the web this is `interactive=orbital`.

![fig-orbitals](fig-orbitals.png)

In Vietnamese:

![fig-orbitals in Vietnamese](fig-orbitals.vi.png)

```python
@figure("fig-orbitals", size=(FULL, 1.95), panels=4, share=False,
        alt="Clouds of dots for four orbitals of hydrogen: 1s a small ball, 2s a ball with a core of the other sign, "
            "2p z two halves, 3d z2 two lobes and a ring.")
def orbitals_of_hydrogen(*panels):
    for canvas, (n, l, m, scale, bar) in zip(panels, ((1, 0, 0, 0.26, 2), (2, 0, 0, 0.1, 5), (2, 1, 0, 0.1, 5),
                                                      (3, 2, 0, 0.055, 10)), strict=True):
        models.cloud(canvas, n, l, m, scale=scale, bar=bar, count=400)
        canvas.caption = f"${orbitals.name(n, l, m)}$"
```

## photos.py

Photographs (chb.figlib.photo): a picture with its author and licence, labels at pixels, and a scale bar.

### fig-photographs

A photograph comes from its record in photos/, with its author and licence under it. A label stands at a pixel of the file. The scale bar comes from two points of the record with a known distance. The right picture is a test card, drawn by a program, so that the eye can compare the bar with a ruler.

![fig-photographs](fig-photographs.png)

In Vietnamese:

![fig-photographs in Vietnamese](fig-photographs.vi.png)

```python
@figure("fig-photographs", size=(FULL, 2.9), panels=2, share=False, kind="photograph",
        alt="Left: rows of small spots on the surface of a gold crystal, with darker and lighter bands and two "
            "bright spots, one of them with a label. Right: a test card with a disc over a ruler, and a scale bar of "
            "20 mm that is as wide as the disc.")
def photographs(a, b):
    p = photo.show(a, photo.read("photos/gold-100"), width=5)
    p.label((310, 110), "bright spot", to=(-0.9, 0.5))
    a.caption = "atoms of gold"
    p = photo.show(b, photo.read("photos/test-card"), width=5, bar="20 mm", credit=False)
    p.label((300, 220), "disc")
    b.caption = "a test card"
```

## physics.py

Gallery: the physics kit (forces, set-ups, fields, circuits, data and orbits).

### gallery-vectors-physics

A force with its components, forces tip to tail, and a length marked as in a drawing.

![gallery-vectors-physics](gallery-vectors-physics.png)

```python
@figure("gallery-vectors-physics", size=(FULL, 1.7), panels=3)
def vectors(a, b, c):
    ph.coord_axes(a, (0, 0), 2.4, labels=("x", "y"), color="muted")
    fx, fy = ph.components(a, (0, 0), (2, 1.3), labels=("F_x", "F_y"))
    ph.force(a, (0, 0), (2, 1.3), r"\mathbf{F}")
    a.angle((0, 0), (1, 0), (2, 1.3), r"\alpha", r=14)
    assert math.isclose(fx, 2) and math.isclose(fy, 1.3)
    a.caption = "components"
    s = ph.tip_to_tail(b, (0, 0), [(1.6, 0.3), (0.4, 1.2), (-0.8, 0.5)],
                       [r"\mathbf{F}_1", r"\mathbf{F}_2", r"\mathbf{F}_3"], total=r"\mathbf{F}")
    assert math.isclose(s[0], 1.2) and math.isclose(s[1], 2.0)
    b.caption = "a sum"
    body = ph.block(c, (0, 0.35), 1.4, 0.7, label="m")
    ph.ground(c, -1.2, 1.2)
    ph.dimension(c, body.corner("top left"), body.corner("top right"), r"\ell", offset=0.3)
    c.caption = "a length"
```

### gallery-free-body

Free-body diagrams: a point, a block pulled at an angle, and a ball on a string. The net force comes back.

![gallery-free-body](gallery-free-body.png)

```python
@figure("gallery-free-body", size=(FULL, 1.9), panels=3)
def free_body(a, b, c):
    net = ph.free_body(a, [((0, -1.0), "m g"), ((0, 1.0), "N")], body="point")
    assert abs(net).max() < 1e-12
    a.caption = "at rest"
    t = math.radians(30)
    T, mg, f = 1.5, 1.3, 0.4
    N = mg - T * math.sin(t)
    ph.free_body(b, [((T * math.cos(t), T * math.sin(t)), "T"), ((0, -mg), "m g"), ((0, N), "N"), ((-f, 0), "f")],
                 body="block", size=(0.9, 0.6), net=r"\mathbf{F}_{\mathrm{net}}")
    b.caption = "pulled"
    ph.ceiling(c, -0.6, 0.6, 1.6)
    ph.rope(c, [(0, 1.6), (0, 0.18)])
    ph.free_body(c, [((0, 0.9), "T", (0, 0.18)), ((0, -0.9), "m g", (0, -0.18))], body="ball", size=(0.36, 0.36))
    c.caption = "hanging"
```

### gallery-mechanisms

A block on an incline, a spring to a wall, and an Atwood machine on a pulley.

![gallery-mechanisms](gallery-mechanisms.png)

```python
@figure("gallery-mechanisms", size=(FULL, 2.0), panels=3, ratios=(1.2, 1, 1.1))
def mechanisms(a, b, c):
    s = ph.incline(a, base=3.0, angle=30)
    blk = ph.block_on(a, s, 1.6, 0.7, 0.45, label="m")
    ph.coord_axes(a, blk.side("top") + 0.15 * s.n, 0.6, labels=("x", "y"), angle=s.tilt, color="muted")
    a.caption = "an incline"
    ph.wall(b, 0, 0, 1.0, side="left")
    ph.ground(b, 0, 2.8)
    ph.spring(b, (0, 0.3), (1.6, 0.3), label="k")
    ph.block(b, (1.95, 0.3), 0.7, 0.6, label="m")
    b.caption = "a spring"
    ph.ceiling(c, -0.5, 0.5, 2.4)
    p = ph.pulley(c, (0, 1.9), 0.3, support=(0, 2.4))
    m1, m2 = ph.block(c, (-0.3, 0.6), 0.4, 0.4, label="m_1"), ph.block(c, (0.3, 1.0), 0.4, 0.4, label="m_2")
    L = ph.rope_over(c, p, m1.side("top"), m2.side("top"))
    assert L > 0
    c.caption = "a pulley"
```

### gallery-fields

The field lines and the equipotentials of a dipole, and of two equal charges.

![gallery-fields](gallery-fields.png)

```python
@figure("gallery-fields", size=(FULL, 2.2), panels=2)
def fields(a, b):
    dip = [(1, (-1, 0)), (-1, (1, 0))]
    box = (-2.6, 2.6, -1.8, 1.8)
    ph.equipotentials(a, dip, [-1.2, -0.6, -0.25, 0.25, 0.6, 1.2], box=box)
    ph.field_lines(a, dip, n=12, box=box)
    a.caption = "a dipole"
    two = [(1, (-1, 0)), (1, (1, 0))]
    ph.equipotentials(b, two, [1.6, 2.2, 3.0], box=box)
    ph.field_lines(b, two, n=12, box=box)
    b.caption = "two equal charges"
```

### gallery-circuit

A circuit: battery, switch, resistor, lamp, capacitor, inductor, two meters and the current.

![gallery-circuit](gallery-circuit.png)

```python
@figure("gallery-circuit", size=(WIDE, 2.2))
def circuit(c):
    ph.battery(c, (0, 0), (0, 2), r"\mathcal{E}", side=1)
    ph.switch(c, (0, 2), (1.5, 2), "S", side=1)
    ph.resistor(c, (1.5, 2), (3, 2), "R")
    ph.meter(c, (3, 2), (4.5, 2), "A")
    ph.inductor(c, (4.5, 2), (4.5, 0), "L", side=-1)
    ph.capacitor(c, (4.5, 0), (3, 0), "C")
    ph.lamp(c, (3, 0), (1.5, 0))
    ph.resistor(c, (1.5, 0), (0, 0), "R_2", iec=True)
    ph.junction(c, (1.5, 2))
    ph.junction(c, (3, 2))
    ph.wire(c, [(1.5, 2), (1.5, 2.8), (2.25, 2.8)])
    ph.meter(c, (2.25, 2.8), (3, 2.8), "V", r=0.18, label=None)
    ph.wire(c, [(3, 2.8), (3, 2)])
    ph.current(c, (4.5, 2), (4.5, 0), "I", t=0.2)
```

### gallery-data

A plot of data with error bars and a weighted fit, and a plot of computed values in a frame with units.

![gallery-data](gallery-data.png)

```python
@figure("gallery-data", size=(FULL, 2.2), panels=2, aspect="auto", share=False)
def data(a, b):
    t = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    v = [1.05, 1.92, 3.01, 3.88, 4.95, 5.93]
    dv = [0.2, 0.2, 0.25, 0.25, 0.3, 0.3]
    fit = ph.linear_fit(t, v, dv)
    assert abs(fit.slope - 9.8) < 0.3 and fit.dof == 4
    ph.plot_frame(a, 0, 0.7, 0, 7, x="t", xunit="s", y="v", yunit="m/s", xticks=[0, 0.2, 0.4, 0.6],
                  yticks=[0, 2, 4, 6])
    ph.fit_line(a, fit, 0, 0.68)
    ph.errorbars(a, t, v, dv)
    a.caption = "data and a fit"
    ts = [i * 0.02 for i in range(51)]
    ph.plot_frame(b, 0, 1, -1.2, 1.2, x="t", xunit="s", y="x", yunit="m", yticks=[-1, 0, 1])
    b.curve([(s, math.exp(-1.5 * s) * math.cos(2 * math.pi * 2 * s)) for s in ts])
    b.caption = "a damped oscillator"
```

### gallery-orbits

A Kepler orbit with its foci, apsides and semi-axes, and equal areas swept in equal times.

![gallery-orbits](gallery-orbits.png)

```python
@figure("gallery-orbits", size=(FULL, 2.0), panels=2, ratios=(1.25, 1))
def orbits(a, b):
    o = ph.orbit(a, a=1.5, e=0.6, sun="S", labels={"peri": "P", "apo": "A", "focus": "F'"})
    ph.semi_axes(a, o)
    a.caption = "an ellipse"
    o2 = ph.orbit(b, a=1.5, e=0.6, sun=None, foci=False)
    b.circle(o2.focus, 0.07, color="accent", fill="accent!40")
    areas = []
    for f0 in (0.0, 0.45):
        p0, p1 = o2.at_time(f0), o2.at_time(f0 + 0.1)
        nu0 = math.degrees(math.atan2(*(p0 - o2.focus)[::-1]))
        nu1 = math.degrees(math.atan2(*(p1 - o2.focus)[::-1]))
        areas.append(ph.swept_area(b, o2, nu0 - 0.0, nu1))
    assert abs(areas[0] - areas[1]) < 0.01 * areas[0]
    b.caption = "equal times"
```

### gallery-incline-forces

A free-body diagram on an incline, with the weight split along and across the slope.

![gallery-incline-forces](gallery-incline-forces.png)

```python
@figure("gallery-incline-forces", size=(HALF, 1.9))
def incline_forces(c):
    s = ph.incline(c, base=3.6, angle=25)
    blk = ph.block_on(c, s, 2.2, 0.7, 0.45)
    th = math.radians(25)
    g = 1.6
    ph.components(c, blk.center, (0, -g), labels=(r"m g \sin\theta", r"m g \cos\theta"), axis=s.tilt,
                  pos=("auto", "auto"))
    ph.force(c, blk.center, (0, -g), "m g")
    ph.force(c, blk.side("bottom"), g * math.cos(th) * s.n, "N")
    ph.force(c, blk.side("bottom") + 0.2 * s.u, g * math.sin(th) * s.u, "f")
```

### gallery-cart-graph

A push on a cart, a graph of its speed in a frame beside it, and energy bars, all on one canvas.

![gallery-cart-graph](gallery-cart-graph.png)

```python
@figure("gallery-cart-graph", size=(FULL, 2.0))
def cart_graph(c):
    ph.ground(c, -0.5, 2.4)
    hand = ph.person(c, (0, 0), h=1.4, arm=-40, lean=0.1)
    cart = ph.cart(c, (hand[0] + 0.6, 0), w=1.2, h=0.7, r=0.12, label="m")
    ph.force(c, cart.corner("top left") + (0, 0.2), (0.8, 0), "F", kind="push")
    ph.cm_mark(c, cart.center + (0.35, -0.12), r=0.08)
    f = ph.Frame(c, (0, 4), (0, 2), box=(3.2, 0.1, 5.8, 1.6))
    f.axes("t", "v", "s", "m/s", xticks=range(5), yticks=(0, 1, 2))
    f.curve(lambda t: 0.45 * t, 0, 4, label="v = a t", at=0.9)
    f.errorbars([0.5, 1.5, 2.5, 3.5], [0.25, 0.66, 1.15, 1.55], yerr=0.1)
    ph.energy_bars(c, (7.0, 0.1), [0.5, 1.0], labels=["K", "U"], colors=["accent", "muted"], total=1.5,
                   total_label="E")
```

### gallery-conics

Orbits r = p / (1 + e cos nu) for four eccentricities, and the paths of a ball thrown at three angles.

![gallery-conics](gallery-conics.png)

```python
@figure("gallery-conics", size=(FULL, 2.0), panels=2, ratios=(1, 1.3))
def conics(a, b):
    a.circle((0, 0), 0.07, color="accent", fill="accent!40")
    # Each label goes where its curve is alone: the periapsis of the circle, the apoapsis of the ellipse and the far
    # ends of the open orbits. All four meet at (0, 1) and (0, -1), where r = p.
    for e, dash, at, pos in ((0.0, "solid", 180, "right"), (0.5, "solid", 0, "left"), (1.0, "dashed", -1, "above"),
                             (1.6, "dotted", 0, "below")):
        pts = ph.conic(1.0, e, rmax=2.6)
        col = "accent" if e == 0.5 else "ink"
        a.path(pts, color=col, width=1.0, dash=dash)
        a.label(pts[at], f"e = {e:g}", pos=pos, color=col)
    a.caption = "conics"
    ph.ground(b, -0.4, 10.8)
    for deg in (30, 45, 60):
        path = ph.projectile(10.0, deg)
        b.path(path, color="accent" if deg == 45 else "ink", width=1.0)
        b.label(path[len(path) // 2], f"{deg}^\\circ", pos="above")
    b.caption = "projectiles"
```

## school.py

Gallery: the school kit. Every drawing comes from numbers, so a change of a number changes the picture.

### gallery-counting

Counters in a dice pattern, a die, a ten frame for 7, and tally marks for 7.

![gallery-counting](gallery-counting.png)

```python
@figure("gallery-counting", size=(FULL, 1.3), panels=4, ratios=(1.2, 1, 1.5, 0.8))
def counting(a, b, c, d):
    for p in (a, b, c, d):
        s.kid(p)
    s.dots(a, 6, how="dice")
    a.caption = "counters"
    s.die(b, 5)
    b.caption = "a die"
    s.ten_frame(c, 7)
    c.caption = "a ten frame"
    s.tally(d, 7)
    d.caption = "tally marks"
```

### gallery-base-ten

Base ten blocks for 134: one hundred, three tens and four ones.

![gallery-base-ten](gallery-base-ten.png)

```python
@figure("gallery-base-ten", size=(WIDE, 1.2))
def base_ten(c):
    s.kid(c)
    s.base_ten(c, 1, 3, 4)
```

### gallery-tracks

A number track with jumps of 3, and a part of the hundred square.

![gallery-tracks](gallery-tracks.png)

```python
@figure("gallery-tracks", size=(FULL, 1.9), panels=2, ratios=(1.4, 1), share=False)
def tracks(a, b):
    s.kid(a)
    pos = s.number_track(a, 0, 10, marked=(3, 6, 9))
    s.jumps(a, [pos[k][0] for k in (0, 3, 6, 9)], y=pos[0][1] + 0.35, labels=["+3"] * 3)
    a.caption = "jumps of 3"
    s.kid(b)
    s.hundred_square(b, marked=range(5, 51, 5))
    b.caption = "multiples of 5"
```

### gallery-bars

A bar model of 3 + 5 = 8, and two bars compared.

![gallery-bars](gallery-bars.png)

```python
@figure("gallery-bars", size=(FULL, 1.5), panels=2)
def bars(a, b):
    s.kid(a)
    s.bar(a, [3, 5], ["3", "5"], unit=0.6, total="8")
    a.caption = "parts and whole"
    s.kid(b)
    s.compare_bars(b, 7, 4, "7", "4", names=("Ana", "Ben"), unit=0.6)
    b.caption = "compare"
```

### gallery-balance-machine

A balance scale for 2x + 1 = 7, and a function machine for 3n + 2.

![gallery-balance-machine](gallery-balance-machine.png)

```python
@figure("gallery-balance-machine", size=(FULL, 1.6), panels=2)
def balance_machine(a, b):
    s.kid(a)
    s.balance(a, ["x", "x", "1"], ["7"])
    a.caption = "a balance"
    s.kid(b, "normalsize")
    s.machine(b, [r"\times 3", r"+\,2"], ["n", "3n", "3n + 2"], under=["5", "15", "17"])
    b.caption = "a machine"
```

### gallery-arrays-fractions

An array of 3 rows of 4, a fraction strip for 3/5, and a fraction circle for 3/8.

![gallery-arrays-fractions](gallery-arrays-fractions.png)

```python
@figure("gallery-arrays-fractions", size=(FULL, 1.5), panels=3, ratios=(1, 1.6, 0.8))
def arrays_fractions(a, b, c):
    for p in (a, b, c):
        s.kid(p)
    s.array(a, 3, 4)
    a.caption = r"$3 \times 4$"
    s.fraction_strip(b, 5, 3)
    b.caption = "a strip"
    s.fraction_circle(c, 8, 3)
    c.caption = "a circle"
```

### gallery-grid-icons

A coordinate grid with a point, and the icons: car, apple and coin.

![gallery-grid-icons](gallery-grid-icons.png)

```python
@figure("gallery-grid-icons", size=(FULL, 1.6), panels=2, ratios=(1, 1.4), share=False)
def grid_icons(a, b):
    s.kid(a, "normalsize")
    s.coordinate_grid(a, 0, 5, 0, 3)
    a.point((3, 2), r"(3,\,2)", color="accent", r=2.2)
    a.caption = "a grid"
    s.kid(b)
    s.road(b, -0.2, 3.2, -0.05, width=1.0)
    s.car(b, (1.4, 0), s=1.2)
    s.apple(b, (4.2, 0.2), s=1.0)
    s.coin(b, (5.6, 0.2), s=1.0, value="5")
    b.caption = "icons"
```

## structures.py

Molecules from records (chb.figlib.molecules): skeletal, wedge, Lewis and Newman drawings, and reactions.

### fig-skeletal

Two molecules as organic chemists draw them. The places of the atoms come from the records, and a group can stand out in the accent.

![fig-skeletal](fig-skeletal.png)

In Vietnamese:

![fig-skeletal in Vietnamese](fig-skeletal.vi.png)

```python
@figure("fig-skeletal", size=(FULL, 1.7), panels=2, share=False,
        alt="Caffeine, C8H10N4O2, as two rings that share a side, with four N, two O and three CH3 groups at the "
            "corners. Aspirin, C9H8O4, as a benzene ring with an acid group and an ester group; the ester "
            "group is marked.")
def skeletal(a, b):
    molecules.skeletal(a, molecules.structure("structures/caffeine.yaml"))
    a.caption = "caffeine"
    molecules.skeletal(b, molecules.structure("structures/aspirin.yaml"), highlight=(2, 3, 4))
    b.caption = "aspirin and its ester group"
```

### fig-wedge

The two hands of carvone. The wedge is computed from the hand in the SMILES and the places on the page.

![fig-wedge](fig-wedge.png)

In Vietnamese:

![fig-wedge in Vietnamese](fig-wedge.vi.png)

```python
@figure("fig-wedge", size=(FULL, 1.7), panels=3, share=False,
        alt="(R)-carvone and (S)-carvone, the same skeleton with the side group on a solid wedge in one and on a "
            "hashed wedge in the other. (R)-butan-2-ol with its hydrogen drawn.")
def wedge(r, s, b):
    molecules.skeletal(r, molecules.structure("structures/carvone-r.yaml"))
    r.caption = "(R)-carvone"
    molecules.skeletal(s, molecules.structure("structures/carvone-s.yaml"))
    s.caption = "(S)-carvone"
    molecules.skeletal(b, molecules.structure("structures/butan-2-ol-r.yaml"), h=(3,), highlight=(3,))
    b.caption = "(R)-butan-2-ol"
```

### fig-lewis

Each line is two electrons and each dot is one. The record says how many lone pairs each atom has, and the check compares the total with the valence electrons.

![fig-lewis](fig-lewis.png)

In Vietnamese:

![fig-lewis in Vietnamese](fig-lewis.vi.png)

```python
@figure("fig-lewis", size=(FULL, 1.5), panels=5, ratios=(1, 1.1, 1.2, 1.1, 1.2), share=False,
        alt="Lewis structures: water with two lone pairs on O, ammonia with one on N, carbon dioxide with two double "
            "bonds, the nitrate ion with 24 electrons and three formal charges, and the methyl radical with one dot.")
def lewis(w, a, c, n, m):
    for canvas, name in ((w, "water"), (a, "ammonia"), (c, "carbon-dioxide"), (n, "nitrate"), (m, "methyl")):
        molecule = molecules.structure(f"structures/{name}.yaml")
        molecules.lewis(canvas, molecule)
        canvas.caption = molecule.name
```

### fig-newman

Butane along the bond between its middle carbons. The near carbon is the dot and the far one is the circle.

![fig-newman](fig-newman.png)

In Vietnamese:

![fig-newman in Vietnamese](fig-newman.vi.png)

```python
@figure("fig-newman", size=(WIDE, 1.75), panels=3,
        alt="Butane seen along its middle bond: anti, with the two CH3 groups on opposite sides; gauche, with an angle "
            "of 60 degrees between them; and eclipsed, with one behind the other.")
def newman(a, g, e):
    butane = molecules.structure("structures/butane.yaml")
    for c, angle, words in ((a, 180, "anti"), (g, 60, "gauche"), (e, 0, "eclipsed")):
        molecules.newman(c, butane, bond=(2, 3), torsion=(1, 4), angle=angle, highlight=(1, 4))
        c.caption = words
```

### fig-reaction

A reaction in one line. The row stops with an error when the atoms or the charge do not balance.

![fig-reaction](fig-reaction.png)

In Vietnamese:

![fig-reaction in Vietnamese](fig-reaction.vi.png)

```python
@figure("fig-reaction", size=(FULL, 1.0),
        alt="Ethanoic acid and ethanol in equilibrium with ethyl ethanoate and water.")
def reaction(c):
    acid, alcohol, ester, water = (molecules.structure(f"structures/{n}.yaml") for n in
                                   ("ethanoic-acid", "ethanol", "ethyl-ethanoate", "water"))
    molecules.row(c, [acid, "+", alcohol, "<=>", ester, "+", water])
```

### fig-atom-numbers

`numbers=True` helps the writer: it shows the numbers that `highlight`, `h`, `letters` and `pairs` take. A ring can also have a circle in place of its double bonds.

![fig-atom-numbers](fig-atom-numbers.png)

In Vietnamese:

![fig-atom-numbers in Vietnamese](fig-atom-numbers.vi.png)

```python
@figure("fig-atom-numbers", size=(WIDE, 1.3), panels=2, share=False,
        alt="Ethyl ethanoate with the numbers 1 to 6 beside its atoms, and benzene with a circle in the ring.")
def atom_numbers(e, b):
    molecules.skeletal(e, molecules.structure("structures/ethyl-ethanoate.yaml"), numbers=True)
    e.caption = "the numbers of the atoms"
    molecules.skeletal(b, molecules.structure("structures/benzene.yaml"), aromatic="circle")
    b.caption = "benzene with a circle"
```

## table.py

Tables and matrices (chb.figlib.table): a coloured column, a frame, entries that cancel, and a step.

### fig-table

The slopes of three chords of x squared at x = 3 are computed and not typed.

![fig-table](fig-table.png)

In Vietnamese:

![fig-table in Vietnamese](fig-table.vi.png)

```python
@figure("fig-table", size=(WIDE, 1.7), kind="drawing",
        alt="A table with the columns step and slope of the chord. The steps 1, 0.1 and 0.01 give the slopes 7, 6.1 "
            "and 6.01. The column of the slopes is coloured, and the last row has a frame.")
def chords(c):
    steps = [Fraction(1), Fraction(1, 10), Fraction(1, 100)]
    slopes = [((3 + h) ** 2 - 9) / h for h in steps]
    t = table.Table(c, [[f"{float(h):g}", f"{float(s):g}"] for h, s in zip(steps, slopes, strict=True)],
                    head=[r"step $\Delta x$", "slope of the chord"], align="left")
    t.tint(col=1)
    t.frame(row=2)
    t.beside(2, r"near $6$")
```

### fig-table-steps

Two states of a matrix. The second one is computed from the first, so the arrow says what was done.

![fig-table-steps](fig-table-steps.png)

In Vietnamese:

![fig-table-steps in Vietnamese](fig-table-steps.vi.png)

```python
@figure("fig-table-steps", size=(FULL, 1.3), kind="drawing",
        alt="Two matrices with an arrow between them. In the first one the second row is 2, 4 and 10. The step takes "
            "two times the first row from it, and the second matrix has the row 0, 1 and 4 there. The zero has a frame.")
def elimination(c):
    first, second = [1, 1.5, 3], [2, 4, 10]
    new = [b - 2 * a for a, b in zip(first, second, strict=True)]
    a = table.Table(c, [[f"{x:g}" for x in first], [f"{x:g}" for x in second]], brackets=True)
    b = table.Table(c, [[f"{x:g}" for x in first], [f"{x:g}" for x in new]], brackets=True, at=(6.4, 0))
    for t in (a, b):
        t.rule(1, dash="dashed")
    b.frame(row=1, col=0)
    table.step(a, b, r"row $2$ less $2$ times row $1$")
```

### fig-table-units

Entries that cancel.

![fig-table-units](fig-table-units.png)

In Vietnamese:

![fig-table-units in Vietnamese](fig-table-units.vi.png)

```python
@figure("fig-table-units", size=(WIDE, 1.0), kind="drawing",
        alt="Three cells in a row: 5.00 g, then 1 mol over 58.44 g, then 0.0856 mol. The two units g are struck.")
def units(c):
    t = table.Table(c, [["5.00", "g", r"$\times$", "1 mol", "/ 58.44", "g", "=", f"{5 / 58.44:.4f} mol"]],
                    lines=False, least=0.3, pad=0.08)
    t.strike(0, 1, color="accent")
    t.strike(0, 5, color="accent")
```
