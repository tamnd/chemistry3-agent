"""The rules of `chb check`: the code, the level and the meaning of each rule, in one place.

`chb rules` prints this list as the tables of docs/quality.md of the handbook, section 1. `chb rules --check
docs/quality.md` tells whether the tables of the file are the tables of this list, and `chb check` gives the warning
S010 when they differ. A test of chemistry3-agent keeps this list and the codes of the checks the same: each code that a
check gives is in the list, and each rule of the list that is not `planned` is a code that a check gives.

The level is the level of the diagnostic: fault, warning, or listed (a fault does not let the check pass; a warning
and a listed item do). "planned" is a rule of the handbook that chb does not check yet.
"""

from __future__ import annotations

import dataclasses
import os
import sys

FAULT, WARNING, LISTED, PLANNED = "fault", "warning", "listed", "planned"


@dataclasses.dataclass(frozen=True)
class Rule:
    code: str
    level: str      # fault, warning, listed or planned; "fault, warning" when the rule gives both
    meaning: str    # one line of plain English


FAMILIES = (
    ("S", "Structure"),
    ("R", "Labels and references"),
    ("C", "Concepts and notation"),
    ("U", "Units, quantities and constants"),
    ("N", "Computed examples"),
    ("Q", "Formulas and equations"),
    ("D", "Substance records"),
    ("L", "Lean"),
    ("E", "Exercises"),
    ("F", "Figures"),
    ("W", "Style"),
    ("B", "Budgets"),
    ("I", "Translations"),
    ("P", "The web reader"),
    ("X", "Code listings"),
    ("K", "Science blocks"),
    ("H", "Safety"),
    ("M", "Molecules and mechanisms"),
)

RULES = (
    Rule("S001", FAULT, "Each volume, chapter and section file exists as `series.yaml`, `volume.yaml` and "
         "`chapter.yaml` list it, and nothing else is in content/"),
    Rule("S002", FAULT, "Each chapter has the parts of its anatomy ([writing.md](writing.md), section 3); the opening "
         "has a figure, then the list of goals. A missing part is a warning in a draft volume"),
    Rule("S003", FAULT, "The front matter and the YAML files (volumes, chapters, concepts, notation, languages, "
         "`lean/book.json`) parse and match their schemas"),
    Rule("S004", FAULT, "Only the Markdown forms of [content-format.md](content-format.md): no raw HTML or LaTeX, no "
         "footnote, no image, no page break, and each block is known and closed"),
    Rule("S005", FAULT, "One paragraph is one line; no tab, no trailing space, and a final newline"),
    Rule("S006", FAULT, "Each `$` opens or closes inline math as pandoc reads it, so that the page prints no "
         "dollar sign"),
    Rule("S007", FAULT, "No curly quote in the braces of pandoc attributes, as `{.idx sub=“...”}`, which pandoc "
         "prints as text"),
    Rule("S008", FAULT, "solutions.md has nothing outside its solution, hint and answer blocks but headings and "
         "comments, because the build drops it"),
    Rule("S009", PLANNED, "Math uses only the commands of the MathML table"),
    Rule("S010", WARNING, "The tables of the rules in docs/quality.md are the list of chb (`chb rules`)"),
    Rule("S011", FAULT, "No bare bar in the inline math of a row of a pipe table, which GitHub reads as the end of "
         "the cell: write `\\lvert` and `\\rvert`, or `\\mid`"),
    Rule("S012", FAULT, "Math has no character that KaTeX does not take with the strict settings of the site, as the µ "
         "of `\\mathrm{µF}` or the arrow of `\\text{A → B}`: write `\\mu` and `\\to`, put words in `\\text{...}` and a "
         "unit in `\\qty`"),
    Rule("S013", FAULT, "Math uses only commands that both KaTeX and the LaTeX of the PDF know, the macros of chb "
         "(`\\qty`, `\\unit`, `\\const`, `\\ce`) and the macros of the notation registry"),
    Rule("S014", FAULT, "No double-encoded UTF-8: UTF-8 that was read as cp1252 or Latin-1 and written again, as "
         "the two characters U+00C3 U+00B4 for \"ô\" (a lone U+00C3, a Vietnamese capital letter, is no fault)"),
    Rule("S015", WARNING, "The summary of a chapter has at least one item (a list item or a paragraph) for each "
         "section of the chapter"),

    Rule("R001", FAULT, "Each label is unique in the book and has the prefix of its kind"),
    Rule("R002", FAULT, "Each `@label` exists, and a solution, a hint or an answer names an exercise or a check"),
    Rule("R003", FAULT, "A released label is not removed (the list of released labels is in "
         "`.chb/labels-released.txt`)"),
    Rule("R004", WARNING, "Each figure is referenced in the text before it appears"),
    Rule("R005", "fault, warning", "Each citation key exists in `refs/` and stands in brackets (fault); each "
         "record is cited (warning)"),
    Rule("R006", "fault, warning", "Each record of `refs/` parses, has the name of its file and has no `--` and no "
         "dash in a field that is printed (fault), and has a title, a year, the authors, a way to find the work and "
         "only the fields of the schema, a `note` for every chapter, no key of another record in a `note` and a "
         "chapter in each key of `uses` (warning)"),
    Rule("R007", FAULT, "The word before the colon of an `@label` and of a `{#label}` is a kind of label"),
    Rule("R010", WARNING, "In a draft volume, an `@label` that names no label yet: an open reference"),
    Rule("R011", WARNING, "No kind word right before a reference that prints it again, as \"Theorem @thm:x\""),

    Rule("C001", FAULT, "Each bold term is the term of a concept whose home is that section"),
    Rule("C002", "fault, warning", "Each concept homed in a volume has its bold term at its home and is in the "
         "`concepts` of its chapter; a home that is not written yet is a warning"),
    Rule("C003", FAULT, "No concept used with `[[...]]` before its home in the reading order, unless marked forward"),
    Rule("C004", PLANNED, "The prerequisites of a chapter in the text match the concept graph"),
    Rule("C005", FAULT, "The concept graph has no cycle, and each prerequisite concept exists"),
    Rule("C006", FAULT, "A volume uses only concepts from itself and its prerequisite volumes (forward references "
         "excepted), and no reference names a Link section"),
    Rule("C007", "fault, warning", "Each symbol in the symbol table of a chapter is in the notation registry, and each "
         "new symbol of the chapter is in its table (fault); a symbol of the registry has a macro (warning)"),
    Rule("C008", FAULT, "A symbol is not used with two meanings in one scope (from the registry)"),
    Rule("C009", LISTED, "Open promises: forward references to concepts with no home"),

    Rule("U001", FAULT, "Each entry of `quantities/` has a symbol, a name, a dimension, a unit of that dimension "
         "and a home, once for each home"),
    Rule("U002", FAULT, "Each symbol of a checked formula is in `quantities/` or `constants/`"),
    Rule("U003", FAULT, "The sides of each relation and the terms of each sum have the same dimension"),
    Rule("U004", FAULT, "The argument of exp, log, sin and the other functions, and each exponent, is a pure number"),
    Rule("U005", FAULT, "Each `\\qty{value}{unit}` has a number and a unit of SI symbols, and each `\\unit{unit}` a "
         "unit of SI symbols"),
    Rule("U006", FAULT, "Each entry of `constants/` has a symbol, a name, a value, an uncertainty or `exact`, an "
         "SI unit, a source and a version"),
    Rule("U007", FAULT, "Each `\\const{key}` names a constant of `constants/`, with no option or a number of "
         "digits or `full`"),
    Rule("U008", FAULT, "A number typed by hand is not the value of a constant of `constants/`"),
    Rule("U009", WARNING, "Each quantity of another volume whose letter stands in the formulas has a row in the table "
         "of quantities, or the notation gives the letter another meaning there"),

    Rule("N001", FAULT, "Each printed result of an example or an estimate can be computed from the inputs of its "
         "block"),
    Rule("N002", FAULT, "Each printed result of an example is the computed one at the printed precision"),
    Rule("N003", FAULT, "Each printed result of an estimate is within a factor of 3 of the computed one"),
    Rule("N004", WARNING, "A printed value with = of a symbol that the block computed, in the same unit, that is not "
         "the computed value is a new value of the symbol, marked with an allow, and not a wrong restatement"),
    Rule("N005", WARNING, "A printed result of an example that is the computed one is also the value of the numbers of "
         "the page in the same relation, at the printed precision; in the solutions and the labs, a side with only "
         "numbers gives the printed value after it"),

    Rule("N006", FAULT, "Each printed ΔH°, ΔS°, ΔG° and K of a reaction, and each value of a species, is the one that "
         "the thermodynamic table of the volume gives, at the printed precision; so is its printed uncertainty"),
    Rule("N007", FAULT, "chb can compute each of these values: the block has the balanced equation with the states, "
         "the table has the species, and another temperature has a stated assumption"),
    Rule("N008", FAULT, "Each file of `thermo/` has a name, a source, a version, a date, a temperature, the pressure "
         "1 bar and species with values that agree, and `thermo:` of `volume.yaml` names one of the files"),

    Rule("Q001", FAULT, "Each `\\ce{...}` parses as a formula or an equation (the syntax is in docs/formulas.md of "
         "chemistry3-agent)"),
    Rule("Q002", FAULT, "Each equation has the same atoms on both sides, with the coefficients that balance it in the "
         "message, and a nuclear equation has the same sum of the mass numbers"),
    Rule("Q003", FAULT, "Each equation has the same charge on both sides, and a nuclear equation the same sum of the "
         "atomic numbers"),
    Rule("Q004", FAULT, "An oxidation number that a formula states, `\\overset{+7}{Mn}` or `Fe^{III}`, is the one that "
         "the rules give"),

    Rule("D001", FAULT, "A file of `substances/` has the records of one letter in the order of their ids, and each "
         "record has the fields and the values of `substances/README.md`"),
    Rule("D002", FAULT, "The formula of a substance parses, its SMILES parses, and the two have the same atoms and the "
         "same charge"),
    Rule("D003", FAULT, "The InChIKey and the CAS number of a substance have the right form and check digit, and no "
         "two records share one, or a public record or a crystal structure. Two forms of a solid may share an InChIKey "
         "when their `cod` numbers differ"),
    Rule("D004", FAULT, "The hazards of a substance have the day of the look and the index number of the entry in "
         "Annex VI of the CLP Regulation, with a right check digit. The statements exist, and the pictograms and the "
         "signal word fit them"),
    Rule("D005", FAULT, "A substance with `restricted: true` has `kit: none`, and a substance whose name is in "
         "`style/restricted.yaml` has the mark"),
    Rule("D006", FAULT, "A substance has an English and a Vietnamese name. An element has its Vietnamese name of "
         "`elements.yaml`, and a compound or an ion has the English name of each element"),
    Rule("D007", FAULT, "A metal, a network solid and a coordination compound have the number of a crystal structure, "
         "`cod`"),
    Rule("D008", FAULT, "`elements.yaml` has the 118 elements, with the numbers, the names and the abridged atomic "
         "weights that chb computes with"),
    Rule("D010", FAULT, "The formula, the charge, the molar mass and the InChIKey that RDKit computes from the SMILES "
         "are those of the record (only in `chb substances --verify`)"),
    Rule("D011", "fault, listed", "OPSIN reads the systematic name as the structure of the record (only in `chb "
         "substances --verify --opsin`); a name that OPSIN does not read is listed"),
    Rule("D012", "fault, warning, listed", "The public records of `sources`, the crystal structure and the entry of "
         "Annex VI have the values of the record, or `differs` has the reason (only in `chb substances --compare`); a "
         "CAS number that PubChem does not have is a warning, and a source with no value is listed"),

    Rule("L001", "fault, warning", "Each formal statement has a tie in `book.json` or a reason `lean=\"none: ...\"`: "
         "a warning when there is neither, a fault for an empty reason or for a tie and a reason"),
    Rule("L002", "fault, warning", "Each tie names a label of a matching kind in its volume: a warning when the label "
         "does not exist, a fault for the wrong kind or volume"),
    Rule("L003", FAULT, "At the school and undergraduate levels, each tied declaration has a complete proof and "
         "only the three standard axioms"),
    Rule("L004", WARNING, "At the graduate and research levels, a statement-only tie (`def ... : Prop`)"),
    Rule("L005", "fault, warning", "`lean/book.json` is clean and comes from the commit pinned in `EDITION`, with the "
         "same Lean and Mathlib; a pin that is still pending is a warning"),
    Rule("L006", "fault, warning", "Each Lean box names a tied label (fault; a warning while there is no "
         "`lean/book.json`); a section with tied formal statements has a box, at each level but elementary (warning)"),

    Rule("E001", PLANNED, "Each chapter has at least 15 exercises, at least 3 at each of the levels 1 to 3"),
    Rule("E002", FAULT, "A problem has at most one answer, one solution and one hint"),
    Rule("E003", PLANNED, "No answer inside the text of an exercise"),
    Rule("E004", PLANNED, "Each Lean exercise has its statement in the library `Exercises` and its solution in "
         "`Solutions` of chemistry3-lean"),
    Rule("E005", FAULT, "Each problem has an answer in `solutions.md`; a problem of level 1 or 2 has a solution, "
         "and a problem of level 3 has a hint (a problem with no answer is a warning until chb v0.2.0)"),
    Rule("E006", FAULT, "The `sim=` of a problem names a simulation in `sims/<code>/<name>/`"),
    Rule("E007", WARNING, "At least two problems of a chapter give one view (what you see, the particles, the symbols) "
         "and ask for another, with the mark `views=true` (a chapter with fewer than 15 problems is not complete)"),

    Rule("F001", FAULT, "Each `fig=` names a figure program that exists"),
    Rule("F002", PLANNED, "Each figure program is used in the text"),
    Rule("F003", "fault, warning", "The picture beside each figure program comes from the program as it is now, "
         "and its record has the labels of the figure blocks of the text; with `--lang`, the picture of the language "
         "comes from the program and from its sidecar as they are now (the `sidecar` hash of its record). A picture "
         "with an old hash whose program still draws it is F010. A picture "
         "with no record of its program, or a picture of a language with no hash of its sidecar, is a warning"),
    Rule("F004", "fault, warning", "Each chapter meets the figure bar of its level ([plan/roadmap/levels.md]"
         "(plan/roadmap/levels.md)): the figures for its pages (at graduate and research level, for its words), a "
         "figure on each page of the last build, the moving figures and the kinds that each chapter must have; a "
         "warning in a draft volume, a fault in a complete one"),
    Rule("F005", PLANNED, "Text in a figure uses only symbols of the notation registry"),
    Rule("F006", WARNING, "Each figure has alt text: `alt=` on the block, or the alt of its program; in a translation, "
         "the sidecar of the program translates it (a warning until M1 is released in v0.5.0, then a fault)"),
    Rule("F007", FAULT, "Each label of a figure prints at 8.9 pt or more in the PDF (9 pt as drawn), and the tick "
         "numbers of a picture with no other text at 7.9 pt or more (8 pt as drawn): a picture that is wider than the "
         "place of its block (`width=` times the text block of 5.35 in) is set at that width, and its text shrinks "
         "with it; with `--lang`, the pictures of the language. The pictures of "
         "`figs/<code>/small-labels.yaml` are allowed until their program changes; an entry that holds no more is a "
         "warning"),
    Rule("F008", "fault, warning", "Each figure program gives the kind of its figure, for the count of `chb figs "
         "--count` (a warning), and the kind is one of the list of chb (fault)"),
    Rule("F009", FAULT, "Each photograph of `photos/` has a record beside it: what it shows, its source, author and "
         "licence, what was changed, the date when the source was read, and its scale; a changed picture under CC "
         "BY-SA has its own licence"),
    Rule("F010", WARNING, "The record of a picture is old, but its drawing is right: the hash of the program, its "
         "helpers and its data files is another one than the record has, and the program, drawn again, gives the same "
         "picture. Another picture, or a program that cannot run, is F003"),

    Rule("W001", FAULT, "No em dash, no en dash, no ellipsis character, and no `--` in prose, which pandoc prints as "
         "a dash"),
    Rule("W002", FAULT, "No word of the banned list"),
    Rule("W003", WARNING, "No sentence longer than 35 words"),
    Rule("W004", WARNING, "The passive voice in at most 25 percent of the sentences of a file"),
    Rule("W005", WARNING, "No word of the list of informal words (\"a lot\", \"kind of\", \"stuff\")"),
    Rule("W006", WARNING, "No word that the banned list bans in one sense only, used in that sense"),
    Rule("W007", PLANNED, "Spelling against a word list of US English plus the words of the registries"),
    Rule("W008", WARNING, "No subscript such as `S_4` in a box title outside `$...$` and backticks, because the PDF "
         "prints the underscore"),
    Rule("W009", WARNING, "In English a large number has a comma between its groups from 10,000 on (`14,400`, and "
         "`14{,}400` in mathematics), and a number of four digits has no mark (`1300`)"),

    Rule("B001", "fault, warning", "Pages of a chapter against its budget: a warning at 10 percent over; a fault at 25 "
         "percent over, from the pages of a build"),
    Rule("B002", "fault, warning", "Pages of a volume against its budget, by the same rule"),

    Rule("I001", "fault, warning", "A translated file has the structure, the references and the front matter of its "
         "English file; a difference is a warning when the file is behind English"),
    Rule("I002", WARNING, "The bold term at the home of a concept is the term or a form of the language in the "
         "registry, and a concept reference has a term in the language"),
    Rule("I003", FAULT, "The strings of a language agree with the English strings"),
    Rule("I004", FAULT, "No word of the banned list of the language"),
    Rule("I005", FAULT, "The text of a translation is in Unicode NFC"),
    Rule("I006", WARNING, "Each label of a figure of a translated volume is in the sidecar of its program, and each "
         "entry of a sidecar is a label of its figures"),
    Rule("I007", FAULT, "A unit name in a translation has the written form of the language (chb/i18n/<folder>/"
         "units.yaml): in Vietnamese culông, niutơn, héc, kilô-, micrô-, not coulomb, newton, hertz, kilo-, micro-"),
    Rule("I008", WARNING, "A number in the prose of a translation has the decimal mark of the language: in Vietnamese "
         "1,176, not 1.176 (chb/i18n/<folder>/numbers.yaml)"),

    Rule("P001", FAULT, "The web reader makes the pages of each volume, in English and in each language of the site"),
    Rule("P002", FAULT, "The blurb of a volume in the plan (\"Why read it.\") is one the site can show: paired `$`, "
         "closed braces, TeX only inside `$...$`, and no dash"),

    Rule("X001", FAULT, "A Go listing names `file=` and `region=` of a file in `examples/`, and is a copy of that "
         "region"),

    Rule("K001", "fault, warning", "The evidence of a law names an experiment or a lab that exists (fault); a law with "
         "no evidence is a warning"),
    Rule("K002", FAULT, "An experiment cites its source"),
    Rule("K003", FAULT, "A simulation names its program with `sim=`, and `sims/<code>/<name>/` has `main.go`, a "
         "test and a `README.md`"),
    Rule("K004", FAULT, "A misconception refers to the section or the lab that settles it"),
    Rule("K005", FAULT, "A state of a question is in a research volume, has a date and cites its sources"),
    Rule("K006", "fault, warning", "The `interactive=` of a figure or a simulation names a moving figure of the "
         "registry `site/figures/` of chb or of `interactive/` of the handbook (a name that is not there yet is a "
         "warning until M1 is released, and the page shows the still picture), and each folder of `interactive/` "
         "holds a `figure.yaml` and a `figure.js` that pass their checks (fault)"),
    Rule("K007", PLANNED, "A model lists its assumptions, and a section tests it"),
    Rule("K008", PLANNED, "The test of each simulation passes"),
    Rule("K009", PLANNED, "An experiment names its data source when the reader uses the data"),
    Rule("K010", FAULT, "A reaction has an equation with an arrow, in `\\ce{}`"),
    Rule("K011", "fault, warning", "Each species of a reaction has a record in `substances/` with its atoms and its "
         "charge, or `intermediates=` names it (fault); a handbook with no records gives one warning for each volume"),
    Rule("K012", FAULT, "A mechanism has steps, from its record in `mechanisms/` or from the equations of its text, "
         "and they add up to an equation of its reaction"),
    Rule("K013", FAULT, "A mechanism cites its evidence, or refers to an experiment or a lab"),
    Rule("K014", FAULT, "A substance has a record in `substances/`"),
    Rule("H001", FAULT, "A home lab and a supervised lab have a `::: safety` block, and a safety block has text"),
    Rule("H002", FAULT, "In an elementary or a middle volume, an activity or a home lab with heat, a sharp tool, small "
         "parts, glass, water and electricity, or a material that the allowed list marks `adult: true` has "
         "`adult=true` (With an adult)"),
    Rule("H003", FAULT, "An activity or a home lab uses nothing from the never list of "
         "`docs/plan/41-experiments.md` (mains, strong acids, chlorine bleach, organic solvents, pressure vessels and "
         "others) and no pair that is dangerous together (alcohol and a flame, electrolysis and salt water, a gas and "
         "a closed vessel)"),
    Rule("H004", FAULT, "A home lab names its materials (`materials=`), and each one is on the allowed list "
         "`style/materials.yaml` at the level of the volume, in the amount, the concentration and the kit of the "
         "list; the text names no other material of the list and no larger quantity; the kits and a supervised lab "
         "keep to their levels. No `chb:allow` comment allows it"),
    Rule("H005", FAULT, "The safety block of a home lab says how to throw things away and names the poison centre or "
         "the emergency number, and from middle school on it asks for safety glasses"),
    Rule("H006", FAULT, "A safety block shows the pictograms of the materials of its lab (`ghs=GHS02,GHS07`); a home "
         "lab shows none that is not for a home; a supervised lab gives its pictograms or `ghs=none`"),
    Rule("H007", "fault, warning", "A file that names a class of `style/restricted.yaml` has a safety review of this "
         "version in `style/reviews.yaml` (fault); a handbook has a restricted list (warning). No `chb:allow` comment "
         "allows the fault"),
    Rule("H008", WARNING, "Outside a lab, no sentence tells the reader to do something with a substance or a material "
         "that asks for care, unless the page or the paragraph has a safety box or a lab for it (only in English)"),

    Rule("M001", FAULT, "Each record of `structures/` is a molecule that chb can draw: the SMILES has the formula and "
         "the charge of the record, the lines and the dots have all the valence electrons, each formal charge is "
         "right, and the places of the atoms show the hands and the sides of the SMILES"),
    Rule("M002", FAULT, "The arrows of each state of a record of `mechanisms/` start at electrons and give the next "
         "state: the same atoms, bonds, lone pairs and charges"),
)

DOC = "docs/quality.md"
BEGIN = "<!-- chb rules: begin. `chb rules` writes this part; do not change it by hand. -->"
END = "<!-- chb rules: end -->"


def by_code() -> dict[str, Rule]:
    return {r.code: r for r in RULES}


def markdown() -> str:
    """The tables of the rules, one for each family, between the two marks."""
    out = [BEGIN]
    for letter, name in FAMILIES:
        rows = [r for r in RULES if r.code.startswith(letter)]
        out += ["", f"### {name} ({letter})", "", "| Code | Check | Level |", "| --- | --- | --- |"]
        out += [f"| {r.code} | {r.meaning} | {r.level} |" for r in rows]
    return "\n".join(out + ["", END])


def part(text: str) -> str | None:
    """The part of a file between the two marks, with the marks, or None."""
    i, j = text.find(BEGIN), text.find(END)
    return text[i:j + len(END)] if 0 <= i < j else None


def add_parser(sub, common) -> None:
    p = sub.add_parser("rules", parents=[common], help="print the table of the rules of chb check")
    p.add_argument("--check", default="", metavar="FILE", help="tell whether the tables of FILE (as docs/quality.md "
                   "of the handbook) are the tables of chb; exit 1 when they differ")
    p.add_argument("--write", default="", metavar="FILE", help="write the tables into FILE, between the two marks")


def cmd_rules(args) -> int:
    want = markdown()
    path = args.check or args.write
    if not path:
        print(want)
        return 0
    if not os.path.isabs(path) and args.root:
        path = os.path.join(args.root, path)
    text = open(path, encoding="utf-8").read()
    have = part(text)
    if have is None:
        print(f"chb: {path} has no part between the marks {BEGIN} and {END}", file=sys.stderr)
        return 1
    if args.write:
        if have != want:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text.replace(have, want))
            print(f"chb: wrote the rules into {path}")
        return 0
    if have != want:
        print(f"chb: the tables of {path} differ from the rules of chb; run chb rules --write {args.check}",
              file=sys.stderr)
        return 1
    print(f"chb: the tables of {path} are the rules of chb")
    return 0
