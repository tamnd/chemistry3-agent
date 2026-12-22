# Thermodynamic tables

`chb` computes the standard values of a reaction from a table with a source, and compares them with the values that the book prints. `chb/thermo.py` reads the tables. `chb/examples.py` checks the blocks.

## A table

A table is one file, `thermo/<name>.yaml`, from one source:

```yaml
name: CODATA key values for thermodynamics
source: Cox, J. D., Wagman, D. D., and Medvedev, V. A., CODATA Key Values for Thermodynamics, Hemisphere Publishing Corp., New York, 1989
url: https://www.codata.info/resources/databases/key1.html
version: "1989"
looked: 2026-12-22
temperature: 298.15
pressure: 1 bar
species:
  N2(g): {dfH: 0, S: 191.609 ± 0.004}
  NH3(g): {dfH: -45.94 ± 0.35, S: 192.77 ± 0.05}
  'C(cr, \text{graphite})': {dfH: 0, S: 5.74 ± 0.10}
```

| Field | It is |
| --- | --- |
| `dfH`, `dfG` | The standard enthalpy and Gibbs energy of formation, in kJ/mol |
| `S`, `Cp` | The standard entropy and heat capacity, in J/(mol K) |
| `looked` | The day on which a person compared the values with the source |
| `page`, `note` | Of a species, for the reader of the file. `chb` does not use them |

Write each value as the source writes it, with its uncertainty after ±. A 0 is exact. The pressure is 1 bar: a table for 1 atm has other entropies of the gases. When a species has `dfH`, `dfG` and `S`, and the table has the elements, the three values must agree. A fault in a file is N008.

A volume uses one table, so that no sum mixes two sources. When the handbook has more than one, `thermo: codata` in `volume.yaml` names the table of the volume.

## A value in the text

The symbols below, in an `example` or an `estimate` block, are values of the table. The circle is the mark: ΔH with no circle is a symbol like the others.

| You write | It is |
| --- | --- |
| `\Delta_\mathrm{r} H^\circ`, and the same with `S`, `G` and `C_p` | The value of the reaction. The index r can be missing |
| `\Delta_\mathrm{r} H_2^\circ` | The value of the second equation of the block |
| `K^\circ`, `\ln K^\circ`, `\log_{10} K^\circ` | The equilibrium constant, exp(-ΔG°/RT). `K` with no circle is this value too, in a block with one of the symbols above or with `assume=` |
| `\Delta_\mathrm{f} H^\circ(\ce{NH3(g)})`, `S^\circ(\ce{NH3(g)})` | The value of a species |
| `\Delta_\mathrm{r} G^\circ(\qty{700}{K})`, `K(T_1)` | A value at another temperature |

The reaction is the last equation `\ce{... -> ...}` before the value, or the first one after it. It must balance, and each species has its state.

```text
::: example ex:lime (The burning of lime) {assume="constant-H-S"}
For \ce{CaCO3(cr, \text{calcite}) -> CaO(cr) + CO2(g)} at $T = \qty{1200}{K}$,
$\Delta_\mathrm{r} G^\circ = \Delta_\mathrm{r} H^\circ - T \Delta_\mathrm{r} S^\circ = \qty{-13.4}{kJ/mol}$.
:::
```

A printed value that is not the value of the table, at the printed precision, is N006. So is a formula that gives another value, and a printed uncertainty, as `\qty{-91.9(7)}{kJ/mol}`, that is not the one of the table. In an estimate, a value within a factor of 3 passes. A value that `chb` cannot compute is N007.

## Another temperature

More than 0.5 K away from the temperature of the table, the block states an assumption, and the book prints it at the end of the block.

| You write | ΔH°(T) | ΔS°(T) |
| --- | --- | --- |
| `{assume="constant-H-S"}` | ΔH° | ΔS° |
| `{assume="constant-Cp"}` | ΔH° + ΔCp (T - T0) | ΔS° + ΔCp ln(T/T0) |

## What `chb` does not check

- A change of phase between the two temperatures.
- A value in the prose, in a table or in a figure.
- How the values of a table depend on each other. The uncertainty of a sum is the root of the sum of the squares. It does not hold the uncertainty of Cp or the error of the assumption.
