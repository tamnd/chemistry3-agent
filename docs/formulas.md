# Formulas and equations

`\ce{...}` writes a chemical formula or an equation. It works in the prose and in the mathematics, in English and in the translations, and in the conditions, tables and captions. `chb/chem/formula.py` parses the text to a value. The PDF, the EPUB, the web pages and the checks use this value, so they always agree. The syntax is a part of the syntax of the LaTeX package mhchem, but it is strict: when a text has two readings, `chb` asks which one you mean.

```text
Water is \ce{H2O}, and the sulfate ion is \ce{SO4^2-}.

$$
\ce{CaCO3(s) + 2H+(aq) -> Ca^2+(aq) + CO2(g) + H2O(l)}
$$ {#eq:lime-acid}
```

## Formulas

| You write | It is |
| --- | --- |
| `\ce{H2O}`, `\ce{Ca(OH)2}`, `\ce{[Fe(CN)6]^4-}` | Indexes and brackets. A digit after a symbol or a bracket is an index |
| `\ce{C_nH_{2n+2}}`, `\ce{Fe_{0.95}O}`, `\ce{YBa2Cu3O_{7-x}}` | An index with a letter, a sum or a decimal stands after `_`. Vietnamese gets its decimal comma from `chb` |
| `\ce{Fe^3+}`, `\ce{SO4^2-}`, `\ce{Fe^{3+}}`, `\ce{Na+}`, `\ce{NO3-}` | Charges: the number, then the sign. A sign alone at the end is a charge of one |
| `\ce{^.OH}`, `\ce{CH3^.}`, `\ce{O2^{.-}}`, `\ce{A^*}` | Radicals and excited species |
| `\ce{CuSO4.5H2O}`, `\ce{CaSO4.1/2H2O}` | Hydrates. The dot can also be `*` or `\cdot`, and it can have spaces |
| `\ce{^{14}C}`, `\ce{^{14}_{6}C}`, `\ce{H2^{18}O}`, `\ce{^{99m}Tc}`, `\ce{D2O}` | Isotopes: the mass number stands before the symbol. `chb` checks the atomic number |
| `\ce{Fe^{III}2O3}`, `\ce{\overset{+7}{Mn}O4-}` | Oxidation numbers, in Roman numerals or over the symbol |
| `\ce{NaCl(aq)}`, `\ce{Fe(s)}`, `\ce{C(s, \text{graphite})}` | States: s, l, g, aq, cr, am, vit, lc, sln, ads and sc, and words in `\text{...}` |
| `\ce{CH2=CH2}`, `\ce{HC#CH}`, `\ce{CH3-CH3}`, `\ce{H3N\bond{->}BF3}` | Bonds. `\bond{...}` takes `-`, `=`, `#`, `~`, `...`, `->` and `<-` |
| `\ce{cis-[PtCl2(NH3)2]}`, `\ce{[Fe(\eta^5-C5H5)2]}`, `\ce{Co2(\mu-CO)2(CO)6}` | Prefixes: cis, trans, fac and mer, and `\eta`, `\mu` and `\kappa` with their number |
| `\ce{RCOOH}`, `\ce{R'OH}`, `\ce{R^1X}`, `\ce{ArH}`, `\ce{M}` | General symbols: R, X, M, L, A, E, G, J, Q, Z, Ln, Nu and LG, and Ar beside other atoms. The checks count them like elements |
| `\ce{EtOH}`, `\ce{NaOAc}`, `\ce{nBuLi}`, `\ce{[Co(en)3]^3+}` | Short names with known atoms: Me, Et, nPr, iPr, Bu (n, i, s and t), Ph, Bn, Bz, Ac, Ts, Tf, Ms and Cp, and the ligands en, dien, py, bpy, bipy, phen, acac, ox and edta |
| `\ce{\text{ATP}^4-}`, `\ce{P_i}` | A name with no known atoms stands in `\text{...}`. An equation with such a name is not checked |

`\ce{Fe3+}` is a fault, because it can be `\ce{Fe^3+}` or `\ce{Fe3^+}`. `\ce{O2-}` and `\ce{I3-}` are right, and are the ions with two and three atoms: write `\ce{O^2-}` for the oxide ion.

## Equations

| You write | It is |
| --- | --- |
| `\ce{2H2 + O2 -> 2H2O}` | A sum has a space on both sides of the `+` |
| `\ce{1/2 O2}`, `\ce{n CO2}`, `\ce{(3n+1)/2 O2}` | Coefficients: whole numbers, fractions, letters and sums with letters |
| `\ce{? H2 + ? O2 -> ? H2O}` | Blanks for the reader to fill in |
| `->`, `<-`, `<=>`, `<->`, `<-->`, `=` | A reaction, the reverse, an equilibrium, resonance, two arrows, and an equals sign |
| `\ce{A -> B -> C}` | A sequence |
| `->[above][below]`, `<=>[above][below]` | Conditions, with commas between them: formulas, `\Delta`, `h\nu`, `\qty{450}{°C}`, rate constants as `k_1` and `k_{-1}`, and all other words in `\text{...}` |
| `\ce{CO2 ^}`, `\ce{AgCl v}` | A gas that leaves and a solid that falls, with a space before the mark |
| `\ce{CH4 + 2O2 -> CO2 + 2H2O + \qty{890}{kJ}}` | An energy as a term |
| `e-`, `n`, `p`, `\alpha`, `\beta`, `\gamma`, `\nu`, `\bar{\nu}`, `h\nu` | Particles |

In an aligned display, each line is one `\ce{...}` with one `&` before or after its arrow: `\ce{H2CO3 &<=> H+ + HCO3-}`. In a scheme with only letters, as `\ce{A + B -> C}` or `\ce{E + S <=> ES -> E + P}`, the letters are general substances, so C is not carbon there.

## The checks

`chb check` reads each `\ce{...}` of the handbook and of its translations.

| Code | What is wrong |
| --- | --- |
| Q001 | The `\ce{...}` does not parse. The message says what to write |
| Q002 | The atoms of an equation do not balance, or the mass numbers of a nuclear equation |
| Q003 | The atoms balance and the charge does not, or the atomic numbers of a nuclear equation do not |
| Q004 | An oxidation number that a formula states is wrong |

A wrong equation gets its coefficients in the message:

```text
Q002 the equation does not balance: O has 2 on the left and 1 on the right; write \ce{2H2 + O2 -> 2H2O}
```

- Each multiple of a balanced equation is right, and so is `\ce{H2 + 1/2 O2 -> H2O}`.
- In a sequence, the check reads each arrow alone.
- A term `\qty{890}{kJ}` and a photon have no atoms and no charge.
- `\ce{C2H5OH ->[H2SO4][-H2O] CH2=CH2}`: a condition with `-` leaves the reaction and counts on the right, and one with `+`, as `->[+H2]`, counts on the left. The other conditions, as the catalyst, do not count.
- A labelled atom, as `^{18}O`, and an atom with no label count apart.
- An equation with blanks `?` needs numbers that balance it.
- An equation with letters in its indices has coefficients with letters: `\ce{C_nH_{2n+2} + (3n+1)/2 O2 -> n CO2 + (n+1) H2O}`.
- When an equation balances in more than one way, as `\ce{MnO4- + H2O2 + H+ -> Mn^2+ + O2 + H2O}`, the message says so and gives the way that keeps most of the written coefficients.
- An equation with an atomic number, as `^{238}_{92}U`, with a nuclear particle, or with nothing but nuclides is a nuclear equation. Each nuclide needs its mass number. The check does not ask for a neutrino.
- An equation with `\text{...}` as a species, or with only letters, has no known atoms, so the check leaves it out.

The check of the oxidation numbers reads the numbers that a formula states, as `\overset{+7}{Mn}O4^-` and `Fe^{III}2O3`. The rules are those of the first courses. The formula is split at the ions and the ligands that chb knows, as `NO3`, `CN` and `NH3`. Where the rules give no answer, as for `FeS2`, amino acids and nitrosyl complexes, the check compares the sum with the charge when each atom has a number, and else it says nothing. When atoms of one element have different numbers, it compares their mean. The known oxidation states of the elements are in `chb/chem/oxidation_states.txt`, with the source.

A scheme can leave out a product on purpose. Then put the reason on the line before:

```markdown
<!-- chb:allow Q002 the scheme shows the organic product alone -->
```

## The Python functions

`from chb.chem import formula` gives the parser to the other modules of `chb`:

```python
formula.parse("2H2 + O2 -> 2H2O")      # an Expr with its sides, its arrows and tex()
formula.formula("CuSO4.5H2O")          # one Species with no coefficient
formula.composition("C6H8O6")          # {"C": 6, "H": 8, "O": 6}, as exact fractions
formula.charge("SO4^2-")               # -2
formula.hill("CH3COOH")                # "C2H4O2"
formula.molar_mass("H2O")              # Decimal("18.0150"), in g/mol
formula.mass_range("H2O")              # the least and the greatest value for normal materials
formula.atomic_weight("Cl")            # the standard atomic weight: its interval and its abridged value
```

`chb.chem.balance` and `chb.chem.oxidation` use its values:

```python
e = formula.parse("Fe + O2 -> Fe2O3")
balance.balance(e.sides[0], e.sides[1])                 # the coefficients 4, 3 and 2
balance.faults(e)                                       # the faults, with a code, a message and a hint
oxidation.numbers(formula.formula("K2Cr2O7"))           # {"Cr": 6, "K": 1, "O": -2}
```

`FormulaError`, a `ValueError`, has the message for the writer. The molar masses are sums of the abridged standard atomic weights, with all their digits: round the result where you print it. The table is `chb/chem/atomic_weights.txt`, the standard atomic weights of 2024 of the IUPAC Commission on Isotopic Abundances and Atomic Weights, and the file names its sources.
