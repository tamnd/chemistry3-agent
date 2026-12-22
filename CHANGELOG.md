# Changelog

All notable changes to chemistry3-agent are in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The periodic table with any property as steps of one colour, and glassware in section with its size from the capacity and its level from the volume: the vessels, a burette on its stand and a simple distillation.
- `chb figs --count` prints the figures of each chapter, for each page and by kind, the moving ones, and what is under the figure bar of the level. `chb check` gives F004 for a chapter under the bar: a warning in a draft volume, a fault in a complete one. A build now keeps the pages that have a figure, so the count can name the pages with none.
- The kind of a figure: `@figure(..., kind="graph")`, or a line `KIND = "graph"` in the module. The list has 17 kinds, and the record of a picture keeps the kind. A program with no kind is a warning (F008), and one with an unknown kind is a fault.

### Changed

- `chb check --volume` does not say that a `chb:allow` comment allows nothing when the comment is in a volume that it did not check.

## [0.1.0] - 2026-12-22

### Added

- The registries of constants and quantities may be folders: `chb` reads `constants/*.yaml` and `quantities/*.yaml` as well as the single files `constants.yaml` and `quantities.yaml`. A fault names the file of the folder, and an entry in two files is a fault (U001, U006).
- `\ce{...}` for formulas and equations: charges, isotopes, hydrates, states, oxidation numbers, bonds, arrows and conditions. One parser, `chb/chem/formula.py`, gives the value that the PDF, the EPUB, the web pages and the checks use. It also gives the atoms, the charge and the molar mass of a formula, from the standard atomic weights of 2024 of the IUPAC. [docs/formulas.md](docs/formulas.md) has the syntax. The new family of codes Q starts with Q001, a `\ce{...}` that does not parse.
- `chb.figlib.elements`: the colours of the elements, the same in every figure. The sixteen common elements stay apart for the four kinds of sight that the library checks, and each has a mark for a ball that is too small for its symbol. The module also has one colour for each role: positive and negative charge, heat in and heat out, reactant and product.
- `chb.figlib.chem`, the chemistry kit, with its first part: the three views of an event, beakers, gases, liquids and solids with counted particles, and crystals from their lattice. An equation or a reaction that loses an atom is an error.
- The graphs of the chemistry kit, each from its numbers: concentration and time from the rate law, a titration curve from the charge balance, the graph of Arrhenius from rate constants, energy profiles, NMR spectra from shifts and couplings, and the vibration band of a molecule of two atoms from its constants. An energy profile with no source says "drawn, not measured".
- The gallery of the figure library has a second picture of an example in Vietnamese when `docs/figures/examples/vi/` has its labels.
- Two moving figures of chemistry for the site: `fade`, a dye that loses half of its colour in each half-life, and `titration`, the curve of an acid and a base with the colour of the indicator. The accent of the site is teal.

### Changed

- `aq`, `mol`, `mmol` and `bar` in the math of a figure label are not words to translate.
- `site/deploy.sh` gives wrangler only the two Cloudflare keys. Before, each name of the file with the secrets went into the environment of `npx`.

## [0.0.1] - 2026-12-22

### Added

- `chb`, a copy of `phb` 0.1.7, the toolchain of Physics 3.0 in [tamnd/physics3-agent](https://github.com/tamnd/physics3-agent) at commit 6142648. The package, the command, the variables, the TeX names and the style file have new names. The rule codes are the same, so that a fault has the same code in the sister projects. [docs/ports.md](docs/ports.md) says what is different and how a later fix of `phb` comes here.
- The 12 shelves of Chemistry 3.0 in the covers, the strings of both languages and the map of the site, with the counts of the 248 planned volumes.
- Covers for chemistry. Each shelf has its cloth and a motif that is computed: the speeds of a gas, a Morse curve with its levels, a chromatogram, the shape of a complex, a fused aromatic compound with its double bonds, a double helix, a crystal, the temperature of the air, a reaction with and without a catalyst, and the spiral waves of an oscillating reaction. Five school volumes have a picture of their subject, and the others a flask.
- `chb roadmap` reads the catalogue of Chemistry 3.0: the codes of Math 3.0 and of Physics 3.0, the pages of each level, and the 80 sections of Chemical Abstracts with their coverage by level.
