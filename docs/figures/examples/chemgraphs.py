"""Examples of the graphs of the chemistry kit (chb.figlib.chem): rates, titration, Arrhenius, profiles, spectra."""

from chb.figlib import FULL, WIDE, figure
from chb.figlib import chem as ch
from chb.figlib import physics as pl

CODE = "P2"

# Daniels and Johnston 1921 (doi 10.1021/ja01434a007), Table VI, the averages: °C and k per minute for the decay of
# dinitrogen pentoxide in the gas phase.
CELSIUS = (0, 25, 35, 45, 55, 65)
PER_MINUTE = (0.0000472, 0.00203, 0.00808, 0.0299, 0.0900, 0.292)


@figure("fig-concentration-time", size=(WIDE, 2.5),
        alt="Three curves against time in minutes. Dinitrogen pentoxide falls and halves each 2.4 minutes. Nitrogen "
            "dioxide rises to twice the first concentration, and oxygen to one half of it.")
def concentration_time(c):
    """The decay of dinitrogen pentoxide at 65 °C, with the rate constant of Daniels and Johnston (1921). The curves
    come from the rate law, so the sum of the nitrogen stays the same. The small part of the dioxide that joins to
    dinitrogen tetroxide is left out."""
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


@figure("fig-titration", size=(WIDE, 2.7),
        alt="The pH of 25 mL of acetic acid against the volume of sodium hydroxide. The curve starts at 2.9, passes "
            "4.76 at 12.5 mL and rises steeply through 8.7 at 25 mL. The curve of hydrochloric acid starts at 1.")
def titration(c):
    """The titration of 25 mL of acetic acid, 0.1 mol/L, with sodium hydroxide of the same concentration. Each point
    is the solution of the charge balance. The dashed curve is that of hydrochloric acid."""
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


@figure("fig-arrhenius", size=(WIDE, 2.6),
        alt="Six points of ln k against 1000 K over T, close to a straight line that falls from 65 to 0 degrees "
            "Celsius. The slope gives an activation energy of 103 kJ/mol.")
def arrhenius(c):
    """The graph of Arrhenius for the decay of dinitrogen pentoxide, from the rate constants that Daniels and Johnston
    measured in 1921. The library fits the line, and the slope gives the activation energy."""
    line = ch.arrhenius(CELSIUS, PER_MINUTE)
    f = pl.Frame(c, (2.9, 3.7), (-11, 0), box=(0, 0, 8.4, 4.8))
    f.axes(r"10^3\,\mathrm{K}/T", r"\ln(k/\mathrm{min}^{-1})", xticks=[2.9 + 0.1 * i for i in range(9)],
           xticklabels=[f"{2.9 + 0.1 * i:.1f}" for i in range(9)], yticks=range(-10, 1, 2))
    f.fit_line(line.fit, 2.92, 3.69)
    for t, x, y in zip(CELSIUS, line.x, line.y, strict=True):
        f.point(x, y, f"{t}\\,^\\circ\\mathrm{{C}}", pos="above right")
    c.label(f(3.0, -8.4), rf"E_\mathrm{{a}} = {line.energy:.0f} \pm {line.energy_err:.0f}\,\mathrm{{kJ/mol}}",
            pos="right", color="accent")


@figure("fig-energy-profile", size=(WIDE, 2.7),
        alt="Energy against the progress of a reaction. The curve without a catalyst rises to one high top. The dashed "
            "curve with a catalyst has two lower tops. Both start and end at the same levels, and the end is lower.")
def energy_profile(c):
    """A reaction without and with a catalyst. The catalyst opens another path with two lower tops, and the levels of
    the reactants and of the products stay. The levels have no source, so the figure says that it is drawn."""
    window = {"low": -75, "high": 110, "height": 5.0}
    plain = ch.profile(c, (0, 95, -45), xs=(0, 4, 8), color="series1", **window)
    ch.profile(c, (0, 52, 22, 40, -45), xs=(0, 2.6, 4, 5.4, 8), color="series2", dash="dashed", axes=False, **window)
    plain.rise(0, 1, r"E_\mathrm{a}", x=4.0 - 2.2, pos="left")
    plain.rise(0, 2, r"\Delta E", x=9.0, pos="right")
    c.text(plain.at(0), "reactants", pos="below")
    c.text(plain.at(2), "products", pos="below")
    c.text(plain.at(1), "without a catalyst", pos="above", color="series1")
    c.text((4, 22 * plain.scale), "with a catalyst", pos="below", color="series2", gap=5)


@figure("fig-spectrum-nmr", size=(FULL, 2.6),
        alt="The proton NMR spectrum of ethyl acetate, with the shift growing to the left. A quartet at 4.12 ppm for "
            "two protons, a singlet at 2.05 for three, a triplet at 1.26 for three. Two boxes show the splitting.")
def spectrum_nmr(c):
    """The proton NMR spectrum of ethyl acetate in deuterated chloroform at 300 MHz, calculated from the shifts and
    couplings that Fulmer and others measured (2010, doi 10.1021/om100106e). The boxes stretch the shift 12 times."""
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


@figure("fig-spectrum-ir", size=(FULL, 2.4),
        alt="The infrared band of hydrogen chloride, with the wavenumber growing to the left. Two groups of sharp "
            "lines, R on the left and P on the right, with a gap at 2885 per centimetre.")
def spectrum_ir(c):
    """The first vibration band of hydrogen chloride with chlorine-35 at 298 K, calculated from the constants of the
    molecule (Huber and Herzberg 1979, in the NIST Chemistry WebBook). The gap marks the vibration itself: no line
    has J the same in both levels."""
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
