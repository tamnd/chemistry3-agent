# Changelog

All notable changes to chemistry3-agent are in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The periodic table with any property as steps of one colour, and glassware in section with its size from the capacity and its level from the volume: the vessels, a burette on its stand and a simple distillation.
- The kits of chemistry: `kit=kitchen`, `pharmacy`, `measuring`, `light`, `electric` or `models`, or more than one with commas. They take the place of the kits of physics. A lab uses a kit only from the level of the kit on.
- The supervised lab: `kind=supervised` with `data=`, a safety block and its pictograms, in volumes from high school on.
- The materials of a lab, `materials="vinegar 100 mL 5 %, baking-soda 10 g"` or `materials=none`, and the pictograms of a safety block, `ghs=GHS02,GHS07`. The book prints both in its language.
- `chb/hazards.py` reads `style/materials.yaml` (the allowed materials, with the largest amount and the strongest concentration for each level), `style/restricted.yaml` (the restricted list) and `style/reviews.yaml` (the safety reviews) of the handbook.
- H004: a home lab with a material that the allowed list does not give at this level, in this amount or in this concentration, and a text that names a material or a quantity that the lab does not list.
- H005: a home lab whose safety block does not say how to throw things away, whom to call, or, from middle school on, to wear safety glasses.
- H006: a safety block without the pictograms of the materials.
- H007: a text, a figure, a data set or a program that names a subject of the restricted list and has no safety review of its present version.

### Changed

- H001 asks for a safety block in a supervised lab too. H002 also reads glass and the materials that need an adult. H003 also finds chlorine bleach, cleaning products, organic solvents, mercury, and three pairs that are dangerous together.
- A home lab must give `materials=`. A handbook that has home labs needs `style/materials.yaml`.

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
