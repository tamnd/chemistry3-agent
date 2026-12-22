# Copies and ports

`chb` starts as a copy of a named release of `phb`, the toolchain of Physics 3.0. After the copy the two tools are separate programs in separate repositories. This file says what was copied, what is different, and how a fix moves between them.

## The copy

| chb | From | Commit | Date |
| --- | --- | --- | --- |
| 0.0.1 | `phb` 0.1.7 of tamnd/physics3-agent | 6142648 | 2026-12-22 |

The names were changed by one program over all files: `phb` to `chb`, `PHB` to `CHB`, `physics3` to `chemistry3`, `PHYSICS3` to `CHEMISTRY3`, and `Physics 3.0` to `Chemistry 3.0`. References to issues of the physics repositories keep the physics name.

## What is different

| Part | In phb | In chb |
| --- | --- | --- |
| Shelves | 12 shelves of physics | 12 shelves of chemistry: S, F, P, Q, A, I, O, B, M, E, T, X (`cover.py`, `i18n/*/strings.yaml`, `site/gen.py`) |
| Covers | Motifs of physics | Motifs of chemistry; the shelves F and B keep theirs, the gas speeds of T moved to P, and the crystals of C moved to M |
| Roadmap | Fields `math3` and `physh` | Fields `math3`, `phys3` and `cas`, with the checks of the pages, the titles and the 80 sections of Chemical Abstracts |
| Blocks | "Physics blocks" | "Science blocks", the same kinds with the same rule codes |
| Labs | The kits `phone`, `maker`, `optics` and `extras`; the rules H001 to H003 | The six kits of the chemistry plan, the supervised lab, the materials and the pictograms of a lab (`hazards.py`), and the rules H004 to H008 |
| Computed examples | The inputs of the block and the constants (N001 to N005) | Also the values of a reaction from a thermodynamic table (`thermo.py`, N006 to N008) |
| Moving figures | `orbit`, `projectile`, `gnomons` | `fade` (a dye that fades, in three views) and `titration` (a weak acid and a strong base) in place of the first two; `gnomons` stays in the test handbook |

## A fix that comes from phb or mhb

1. Look at the releases of `phb` and `mhb` once a month, and when a fault appears here that a sister may have fixed.
2. Take one fix for each pull request. Name the pull request of the sister project in the description.
3. Copy the test with the fix. A fix with no test does not come over.
4. Add a line to the table below.

A fix that is made here and that helps the sisters gets an issue in their repositories, with a link to the pull request.

## Ports

| Date | From | What | Pull request here |
| --- | --- | --- | --- |
