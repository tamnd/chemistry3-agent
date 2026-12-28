"""The checks of `chb check`.

Each diagnostic has a code of the list of codes, a file, a line and a column. The checks run in these steps:

1. The loader reads series.yaml, volume.yaml, chapter.yaml and the tree (S001, S003), the concept registry
   concepts/*.yaml (S003, C002 for a home that is no section, C005 for the graph) and the notation registry
   notation/registry.yaml (S003, C007, C008).
2. The text rules of style.py run on each Markdown and YAML file under content/ (W001, S004, S005, S014), and the
   prose checks of prose.py on each Markdown file (W002 to W006). S014 (double-encoded UTF-8) runs on the other
   Markdown and YAML files of the handbook too, but the files of the languages that `--lang` checks.
3. The converter reads every volume twice, as the build does, and reports the forms it cannot read (S004), labels with a
   wrong prefix or defined twice (R001), references to no label (R002 in a complete volume; R010, a warning, an open
   reference, in a draft volume, whose label may come with a chapter not written yet), a kind word right before a
   reference that prints it again (R011, a warning), figures that come before the text refers to them (R004), citations
   of works that are not in refs/ (R005), an exercise with two solutions or two hints (E002), figures with no program
   (F001), bold terms that are not at the home of their concept (C001), concepts used before their home (C003) or from a
   volume that is not a prerequisite (C006), references to a Link section (C006), and the promises, forward references
   to concepts with no home (C009, listed).
4. For each volume that the converter read: each concept homed in the volume has its bold term at its home and is
   in the `concepts` of its chapter (C002); each chapter has the parts of its anatomy (S002) and a summary with an
   item for each section (S015), and at least two problems that
   change the view (E007); the pages keep to the budgets (B001, B002); each chapter meets the
   figure bar of its level (F004), and each figure program gives the kind of its figure (F008), as figbar.py counts
   them; each figure program has its picture figs/<code>/<name>.svg beside it, drawn from the program as it is now
   (F003), and set in the PDF so that its labels print at 8.9 pt or more (F007); and
   the Lean checks of lean.py: each formal statement has a tie or a reason (L001), each tie has a proof at the
   levels that need one (L003, L004), and the Lean boxes agree with the ties (L006); and
   each photograph of photos/ has its record, with its source, author, licence and scale (F009); and
   the checks of the science blocks of blocks.py (K001 to K005, K010 to K014): the evidence of a law, the source of an
   experiment, the program of a simulation, the link of a misconception, the date and the sources of a state, and the
   records and the steps of the reactions, mechanisms and substances; and
   the units check of quantities.py (U001 for quantities.yaml, U002 to U004 for the formulas), and the checks of
   constants.py (U005 for \\qty, U006 for constants.yaml, U007 for \\const, U008 for a constant typed by hand),
   the check of the examples and estimates of examples.py (N001 to N005) and of the values that they take from the
   thermodynamic tables of thermo.py (N006 to N008), the check of the formulas and equations of
   chem/check.py (Q001: each \\ce{} parses, Q002 and Q003: the atoms and
   the charge balance, Q004: the stated oxidation numbers), and the safety check of the labs of
   safety.py (H001 to H008): a safety block in each home lab, an adult where the lab needs one, nothing from the
   never list, only the materials of style/materials.yaml, no subject of style/restricted.yaml without its review,
   and no order to the reader outside a lab with a thing that asks for care.
5. A dry run of the web reader of reader.py on the same volumes, in English and in each language of the site, as
   the deploy runs it (P001: a figure that the reader cannot use, or an error of the reader). It needs pandoc, and it
   runs again only for a volume that changed after its last dry run that passed.
6. For the whole series: the tables of symbols of every volume agree with the notation registry (C007, C008), also
   with `--volume`, because a new form of the registry can take the symbols of another volume; each entry of
   lean/book.json names a label of a matching kind (L002), book.json is clean and comes from the pin of EDITION
   (L005), each released label still exists (R003), each record of refs/ is cited (R005, a warning) and keeps to
   the schema of refs.py (R006), the list of languages is well formed (S003), and the
   strings of each language agree with English (I003, in languages.py).

With `--lang` (a book of another language), `check_lang` runs instead: the checks of translation.py on the files of
i18n/<folder>/ (I001 for the structure and the front matter, I004 for a banned word, I005 for text that is not in NFC,
and the text rules W001, S005 and S014), the faults that the converter finds in them (R002), the terms of the concept
registry (I002, a warning), the labels of the figures that no sidecar translates (I006, a warning), the pictures
of the language as their programs and sidecars are now (F003), the size of the labels of the pictures of the
language in print (F007), and the strings (I003), and the dry run of the reader of the language (P001).

A comment `<!-- chb:allow CODE reason -->` (in YAML `# chb:allow CODE reason`) on the line before allows the
diagnostics of that code on its line. The reason is required. `chb check --allowed` lists the allowances. A comment
that allows nothing is a warning (S004). `--lang` does not run the checks of the units (U), the computed examples (N)
and Lean (L), so a translated file can keep the comment of its English file for such a code: the comment is a
warning only when the English file has no chb:allow comment for the code.

The diagnostics come out sorted by file and line. A fault fails the check; a warning does not.
"""

from __future__ import annotations

import contextlib
import dataclasses
import functools
import glob
import json
import math
import os
import re
import sys
from dataclasses import dataclass

from . import (
    blocks,
    budget,
    constants,
    examples,
    figbar,
    kept,
    languages,
    lean,
    md,
    notation,
    procs,
    prose,
    quantities,
    registry,
    safety,
    style,
    thermo,
)
from .book import Book
from .chem import check as chem
from .chem import substances
from .content import _line_of
from .diag import FAULT, WARNING, Diag, Diags

ALLOW = re.compile(r"^\s*(?:<!--|#)\s*chb:allow\s+([A-Z][0-9]{3}(?:\s*,\s*[A-Z][0-9]{3})*)\s*(.*?)\s*(?:-->)?\s*$")
WARNINGS = ("W003", "W004", "W005", "W006", "W008", "W009")
# The families of the codes that only `chb check` gives, on the English files: the units and the constants (U), the
# computed examples (N) and Lean (L) read the mathematics, which a translation keeps from its English file, so
# `chb check --lang` does not run them. A translated file can keep the chb:allow comment of its English file for such
# a code: the language check does not call it a comment that allows nothing, when the English file has the code in a
# chb:allow comment too.
ENGLISH_ONLY = ("U", "N", "L")


@dataclass(frozen=True)
class Allowance:
    path: str
    line: int          # the line of the comment
    codes: tuple[str, ...]
    reason: str
    used: int = 0      # the diagnostics it allowed

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {', '.join(self.codes)} allowed ({self.used}): {self.reason}"


class Part:
    """A part of a check that needs no other part: `do(diags)` adds its diagnostics to the list of its book, and gives
    None or the works that it cites. `size` says about how long it takes, against the other parts."""

    def __init__(self, book: Book, do, size: float = 1):
        self.book, self.do, self.size = book, do, size

    def __call__(self) -> tuple[list[Diag], object]:
        diags = self.book.diags         # the same list that the converter of the book writes to
        mark = len(diags)
        try:
            extra = self.do(diags)
            return diags[mark:], extra
        finally:
            del diags[mark:]


def _run_parts(diags: Diags, parts: list[Part]) -> list[object]:
    """Run the parts in processes side by side (procs.py), and add their diagnostics to `diags` in the order of
    `parts`, so that the result is the same with one process. The second value of each part."""
    done = procs.run(parts, sizes=[p.size for p in parts])
    for found, _ in done:
        diags.extend(found)
    return [extra for _, extra in done]


def _files(book: Book):
    """(path, relative path) of each Markdown and YAML file under content/."""
    base = os.path.join(book.root, "content")
    for d, dirs, files in os.walk(base):
        dirs.sort()
        for name in sorted(files):
            if name.endswith((".md", ".yaml")):
                path = os.path.join(d, name)
                yield path, os.path.relpath(path, book.root).replace(os.sep, "/")


def _style_salt(book: Book) -> bytes:
    """What the style faults of a file depend on beside its text: the code of style.py and prose.py, and the word
    lists (chb/i18n/<lang>/style.yaml and style/banned.yaml of the handbook)."""
    import hashlib
    h = hashlib.sha256()
    for p in (style.__file__, prose.__file__, os.path.join(prose.HERE, "i18n", book.s.lang, "style.yaml"),
              os.path.join(book.root, "style", "banned.yaml")):
        with contextlib.suppress(OSError):
            h.update(p.rsplit(os.sep, 1)[-1].encode() + b"\0" + open(p, "rb").read() + b"\0")
    return h.digest()


STYLE_PART = 400_000      # bytes of text in one part of the style rules, about 2 s


def _style_parts(book: Book) -> list[Part]:
    """The style rules on the files under content/, in groups of files."""
    words = functools.cache(lambda: prose.load_words(book.root, book.s.lang))
    salt = _style_salt(book)
    groups: list[tuple[list[tuple[str, str]], int]] = []
    for path, rel in _files(book):
        size = os.path.getsize(path)
        if not groups or groups[-1][1] + size > STYLE_PART:
            groups.append(([], 0))
        groups[-1] = (groups[-1][0] + [(path, rel)], groups[-1][1] + size)
    return [Part(book, functools.partial(_style, files, words, salt), n / STYLE_PART) for files, n in groups]


def _style(files: list[tuple[str, str]], words, salt: bytes, diags: Diags) -> None:
    """W001 and the faults of prose.py, file by file. The faults of a file are kept in check_store()/style/ by the
    sha256 of its text and of _style_salt(), so a check after a change of one chapter reads the style of that
    chapter only (CHB_NO_CHECK_CACHE=1 reads all again)."""
    import hashlib
    keep = os.environ.get("CHB_NO_CHECK_CACHE", "") in ("", "0")
    top = os.path.join(check_store(), "style")
    for path, rel in files:
        raw = open(path, "rb").read()
        md = rel.endswith(".md")
        k = hashlib.sha256(salt + (b"md" if md else b"yaml") + b"\0" + raw).hexdigest()
        f_ = os.path.join(top, k[:2], k + ".json")
        found = None
        if keep:
            with contextlib.suppress(OSError, ValueError, TypeError):
                found = [style.Fault(**x) for x in json.load(open(f_, encoding="utf-8"))]
                _touch_file(f_)
        if found is None:
            text = raw.decode("utf-8")
            found = style.check_text(text, md)
            if md:
                found += prose.check(text, words())
            with contextlib.suppress(OSError):
                os.makedirs(os.path.dirname(f_), exist_ok=True)
                tmp = f"{f_}.{os.getpid()}"
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump([dataclasses.asdict(x) for x in found], fh)
                os.replace(tmp, f_)
        for f in found:
            add = diags.warn if f.code in WARNINGS else diags.fault
            add(rel, f.line, f.col, f.code, f.message, f.hint)


def _concepts(book: Book, v, conv, diags: Diags):
    """C002: each concept homed in the volume has its bold term at its home, and chapter.yaml lists the concepts
    homed in the chapter."""
    reg = book.concepts
    for c in reg.concepts.values():
        if c.home and c.home.volume == v.code and c.id not in conv.bolded:
            diags.fault(c.path, c.line, 1, "C002", f"the concept {c.id} has no bold term **{c.term_of()}** at its "
                        f"home {c.home_key}", f"write **{c.term_of()}** where {c.home.file} defines it")
    for ch in v.chapters:
        homed = {c.id for c in reg.concepts.values() if c.home and c.home.volume == v.code
                 and c.home.chapter == ch.num}
        for cid in ch.concepts:
            c = reg.get(cid)
            line = _line_of(book.root, ch.yaml_rel, cid)
            if c is None:
                diags.fault(ch.yaml_rel, line, 1, "C002", f"`concepts` names {cid}, which is not in concepts/")
            elif cid not in homed:
                diags.fault(ch.yaml_rel, line, 1, "C002", f"`concepts` names {cid}, whose home is "
                            f"{c.home_key or 'not set'}, not this chapter")
        for cid in sorted(homed - set(ch.concepts)):
            diags.fault(ch.yaml_rel, _line_of(book.root, ch.yaml_rel, "concepts"), 1, "C002",
                        f"the chapter is the home of the concept {cid}, but `concepts` does not list it")


SUMMARY_SKIP = re.compile(r"^(?:#|:::|\||<!--|\$\$|\\\[|\s)")
SUMMARY_BLOCK = re.compile(r"^\$\$[^\n]*?\$\$[ \t]*$|^\$\$.*?^\$\$|^\\\[.*?^\\\]|^(```|~~~).*?^\1|<!--.*?-->",
                           re.S | re.M)


def summary_items(text: str) -> int:
    """The items of a chapter summary before its first heading (## Symbols): each list item and each paragraph, one
    line each (S005). A heading, a fenced block, a table, a comment or display math is no item."""
    n = 0
    head = re.split(r"^## ", text, maxsplit=1, flags=re.M)[0]
    head = SUMMARY_BLOCK.sub("", head)
    for line in head.split("\n"):
        if line.strip() and not SUMMARY_SKIP.match(line):
            n += 1
    return n


def _kinds(book: Book, code: str, diags: Diags, folder: str = ""):
    """R007: the word before the colon of a reference or a label is a kind of label. Else chb prints "@tbl:x" to the
    reader as it stands. With `folder`, the files of that language."""
    base = os.path.join(book.root, *(("i18n", folder) if folder else ("content",)))
    for path in sorted(glob.glob(os.path.join(base, f"{code}-*", "**", "*.md"), recursive=True)):
        with open(path, encoding="utf-8") as f:
            found = list(md.unknown_kinds(f.read()))
        for line, col, word, what in found:
            diags.fault(os.path.relpath(path, book.root).replace(os.sep, "/"), line, col, "R007",
                        f'"{word}:" of this {what} is no kind of label, so the reader sees the {what} as it stands',
                        "write a kind that chb has, as fig, eq, sec or ex; a table has no label: name it in words")


def _summary_length(v, diags: Diags):
    """S015 (a warning): the summary of a chapter has at least one item (a list item or a paragraph) for each
    section of the chapter. A review found a summary of six lines for a chapter of seven sections."""
    for ch in v.chapters:
        if ch.summary is None or not ch.sections:
            continue
        n, m = summary_items(ch.summary.body), len(ch.sections)
        if n < m:
            diags.warn(ch.summary.rel, 1, 1, "S015", f"the summary has {n} item{'s' if n != 1 else ''} for the {m} "
                       "sections of the chapter, fewer than one for each section",
                       "give each section at least one item: its main result, with the conditions under which it "
                       "holds")


FULL_SET, VIEWS = 15, 2     # the problems of a complete chapter, and how many of them change the view


def _views(v, conv, diags: Diags):
    """E007 (a warning): at least two problems of a chapter have the mark views=true. They give one of the three views
    (what you see, the particles, the symbols) and ask for another. A chapter with fewer than 15 problems is not
    complete and gets no warning."""
    for ch in v.chapters:
        if ch.exercises is None:
            continue
        got = [e for e in conv.exercises if e.path == ch.exercises.rel]
        n = sum(e.views for e in got)
        if len(got) >= FULL_SET and n < VIEWS:
            diags.warn(ch.exercises.rel, 1, 1, "E007", f"{n or 'none'} of the {len(got)} problems of the chapter has "
                       f"the mark views=true, and a chapter has at least {VIEWS}",
                       "a problem that gives one view (what you see, the particles, the symbols) and asks for another "
                       "has {views=true} beside its level and its kind")


def _anatomy(v, diags: Diags):
    """S002: a chapter has its opening (index.md) with a figure and then a list of goals, at least one section,
    notes, a summary and exercises. A missing part is a warning in a draft volume, so that a chapter can come to main
    a section at a time, and a fault in a complete one."""
    say = diags.warn if v.draft else diags.fault
    for ch in v.chapters:
        missing = [name for name, f in (("index.md", ch.index), ("notes.md", ch.notes), ("summary.md", ch.summary),
                                        ("exercises.md", ch.exercises)) if f is None]
        if not ch.sections:
            missing.insert(0, "section file")
        if missing:
            say(ch.yaml_rel, 1, 1, "S002", f"chapter {ch.num} has no {', no '.join(missing)}",
                "a chapter has an opening, sections, notes, a summary and exercises")
        if ch.index is None:
            continue
        body = ch.index.body
        fig = re.search(r"^:::+\s*figure\b", body, re.M)
        goals = re.search(r"^(?:[-*+]|\d+\.)\s+\S", body, re.M)
        if not fig:
            diags.fault(ch.index.rel, 1, 1, "S002", "the opening of the chapter has no figure")
        if not goals:
            diags.fault(ch.index.rel, 1, 1, "S002", "the opening of the chapter has no list of goals")
        if fig and goals and goals.start() < fig.start():
            line = ch.index.line0 + body[:goals.start()].count("\n")
            diags.fault(ch.index.rel, line, 1, "S002", "the goals come before the opening figure")


def _moving(book: Book, diags: Diags):
    """K006: each folder of interactive/ is a moving figure with a figure.yaml and a figure.js, and its model passes
    the checks of its figure.yaml (in Node, when the machine has it)."""
    from . import interactive

    if not os.path.isdir(os.path.join(book.root, interactive.FOLDER)):
        return
    mine = set(os.listdir(os.path.join(book.root, interactive.FOLDER)))
    figs, faults = interactive.registry(book.root)
    local = {n: f for n, f in figs.items() if not f.folder.startswith(interactive.shipped())}
    key = _models_key(book.root, local)
    bad = [] if key and kept.read("models", key) == "good" else interactive.check_models(local)
    if key and bad == []:
        kept.write("models", key, "good")
    for msg in faults + (bad or []):
        m = re.match(interactive.FOLDER + r"/([^/:]+)", msg) or re.match(r"([a-z][a-z0-9-]*):", msg)
        if m and m.group(1) not in mine:
            continue        # a fault of a figure that chb ships: the tests of chb catch it
        where = f"{interactive.FOLDER}/{m.group(1)}/figure.yaml" if m else interactive.FOLDER
        diags.fault(where, 1, 1, "K006", msg)


def _models_key(root: str, local: dict) -> str:
    """What the checks of the models depend on: chb, Node, every file of interactive/, and for the figures with sim:
    Go and the Go files of sims/. "" when Node or a Go that a figure needs is missing: then nothing is kept."""
    import hashlib
    import shutil

    from . import interactive, wasm
    sims = sorted({f.sim for f in local.values() if f.sim})
    tools = [shutil.which("node")] + ([wasm.go_cmd()] if sims else [])
    h = hashlib.sha256(check_builder_hash().encode())
    try:
        for t in tools:
            real = os.path.realpath(shutil.which(t or "") or "/dev/null/none")
            st = os.stat(real)
            h.update(f"{real} {st.st_size} {st.st_mtime_ns}\0".encode())
        for code in sims:
            h.update(wasm._key(os.path.join(root, "sims"), code, "").encode() + b"\0")
        for d, dirs, names in os.walk(os.path.join(root, interactive.FOLDER)):
            dirs.sort()
            for n in sorted(names):
                f = os.path.join(d, n)
                data = open(f, "rb").read()
                h.update(f"{os.path.relpath(f, root)} {len(data)}\0".encode() + data)
    except OSError:
        return ""
    return h.hexdigest()


def _molecules(book: Book, diags: Diags):
    """M001: each record of structures/ is a molecule with the formula, the charge and the electrons that it states.
    M002: the arrows of each record of mechanisms/ give its next state."""
    from . import mechanism, molecule

    for top, code, check in (("structures", "M001", molecule.record_faults), ("mechanisms", "M002", mechanism.faults)):
        for rel in registry.files(book.root, top):
            for msg in molecule.read_record(os.path.join(book.root, rel), check)[1]:
                diags.fault(rel, 1, 1, code, msg)


def _photos(book: Book, diags: Diags):
    """F009: each photograph of photos/ has a record with its source, author, licence and scale."""
    from .figlib import photo

    for rel, msg in photo.all_faults(book.root):
        diags.fault(rel, 1, 1, "F009", msg)


def _pictures(book: Book, code: str, diags: Diags):
    """F003: the picture beside each figure program exists and has the sha256 of the program and its helpers. A
    picture with no record (drawn before chb wrote records) gives one warning for the volume, not a fault. So does a
    picture whose record has the legacy hash of mhb 0.2.16 (all the helpers of the folder): it is current, but each
    run of `chb figs` writes it again, so a writer of one volume finds pictures of another volume in the diff. A
    picture (in English or in a language) whose record has other labels than the figure blocks of the text is a
    fault too: it was drawn before its block had a label, and the next run of `chb figs` changes it.

    F010 (a warning): the hash of a picture is old, but its program draws the same picture now (chb/redraw.py)."""
    from . import figs, redraw

    bare, legacy = [], []
    used = figs.uses(book.root, code)
    progs = figs.programs(book.root, code)
    why_of = {p.name: figs.stale(book.root, p) for p in progs}
    again = redraw.look(book.root, [(p, "") for p in progs if why_of[p.name]])
    for p in progs:
        why = why_of[p.name]
        rel = os.path.relpath(p.path, book.root).replace(os.sep, "/")
        if "no record" in why:
            bare.append(rel)
        elif why:
            _old_picture(diags, rel, p.line, why, again.get((p.name, "")), code)
        drift = figs.label_drift(p, used)
        if drift:
            path, old, new = drift[0]
            what = os.path.relpath(path, book.root).replace(os.sep, "/")
            more = f" (and {len(drift) - 1} more of its pictures)" if len(drift) > 1 else ""
            had, has = ", ".join(old) or "none", ", ".join(new) or "none"
            diags.fault(rel, p.line, 1, "F003", f"the record of the picture {what}{more} has the labels {had}, but "
                        f"the figure blocks of the text have {has}", f"run chb figs --volume {code}, and commit the "
                        "pictures")
        legacy += [os.path.relpath(x[0], book.root).replace(os.sep, "/") for x in figs.legacy_pictures(p)]
    if legacy:
        n = len(legacy)
        what = "1 picture of figs/{c}/ has" if n == 1 else f"{n} pictures of figs/{{c}}/ have"
        diags.warn(legacy[0], 1, 1, "F003", what.format(c=code) + " the hash of mhb 0.2.16 in the record, and each run "
                   "of chb figs writes it again", f"run chb figs --rehash --volume {code}, and commit the pictures")
    if bare:
        n = len(bare)
        what = "1 picture of figs/{c}/ has" if n == 1 else f"{n} pictures of figs/{{c}}/ have"
        diags.warn(bare[0], 1, 1, "F003", what.format(c=code) + " no record of the program",
                   f"run chb figs --volume {code}, and commit the pictures")


def _old_picture(diags: Diags, rel: str, line: int, why: str, found, code: str, lang: str = "", name: str = "") -> None:
    """F010 for a picture with an old record and the right drawing, F003 for every other old picture. `found` is what
    redraw.look() says of it, or None when there is no picture to compare."""
    who = f"figure {name}: " if name else ""
    if found is not None and found.same:
        path = "/".join(found.path.replace(os.sep, "/").split("/")[-3:])     # figs/<code>/<name>.svg
        diags.warn(rel, line, 1 if line else 0, "F010", f"{who}the record of the picture {path} is old, but the "
                   "drawing is right: the program draws the same picture now",
                   f"chb figs --renew --volume {code} writes the new record; the daily job on main does it too")
        return
    if found is not None:
        why += f". Drawn again now, the picture is another one: {found.other}" if found.other else \
            f". chb could not draw it again to compare: {found.unknown}"
    diags.fault(rel, line, 1 if line else 0, "F003", who + why, f"run chb figs --volume {code}"
                + (f" --lang {lang}" if lang else "") + ", and commit the picture")


def _label_sizes(book: Book, code: str, diags: Diags, lang=None):
    """F007 (a fault): a figure block that prints the labels of its picture under 8.9 pt, or the tick numbers of a
    picture with no other text under 7.9 pt. The figure library draws each label at 9 pt and each tick number at
    8 pt; the picture is wider than the place that its block gives it (`width=` of the line), and the PDF sets it
    at that width (figs.small_labels). With a language, the blocks of the translation and the pictures of
    the language. The pictures of figs/<code>/small-labels.yaml (figs.small_list) are allowed while their record
    has the hash of the entry and their labels are no smaller than the entry says. The English check warns on an
    entry that holds no more: its picture prints at 8.9 pt or more, or was drawn again."""
    from . import figs

    allowed = figs.small_list(book.root, code)
    suffix, folder = (f".{lang.folder}", f"i18n/{lang.folder}") if lang else ("", "content")
    listed = f"figs/{code}/{figs.SMALL_LIST}"
    for u, rel, wide, size, drawn in figs.small_labels(book.root, code, suffix, folder):
        key = os.path.basename(rel)[:-4]
        entry = allowed.get(key)
        sha = (figs.read_record(os.path.join(book.root, rel)) or {}).get("sha256", "")
        if entry and sha.startswith(entry.sha) and size >= entry.size - 0.05:
            continue
        slot = u.width * figs.LINE_PT
        need = math.ceil(round(wide / figs.LINE_PT * 100, 6)) / 100
        fix = f"set width={need:g} on the block, or " if need <= 1 else ""
        why = f"; {listed} allowed it before the figure was drawn again" if entry else ""
        what = "labels" if drawn == figs.LABEL_PT else "tick numbers"
        least = drawn - figs.SLACK_PT
        shown = f"{size:.1f}" if round(size, 1) < least else f"{size:.2f}"     # not "8.9 pt, under 8.9 pt"
        diags.fault(u.path, u.line, 1, "F007", f"the picture {rel} is {wide:.0f} pt wide, and width={u.width:g} "
                    f"gives it {slot:.0f} pt of the line: its {drawn:g} pt {what} print at {shown} pt, under the "
                    f"least of {least:g} pt{why}", f"{fix}draw the figure {(slot - 4) / 72:.2f} in wide or less "
                    "(the size= of its @figure), and run chb figs")
    if lang is not None or not allowed:
        return
    small: dict[str, float] = {}
    for f in {k.partition(".")[2] for k in allowed}:
        args = (f".{f}", f"i18n/{f}") if f else ("", "content")
        for _, rel, _, size, _ in figs.small_labels(book.root, code, *args):
            key = os.path.basename(rel)[:-4]
            small[key] = min(size, small.get(key, size))
    for key, entry in allowed.items():
        rel = f"figs/{code}/{key}.svg"
        sha = (figs.read_record(os.path.join(book.root, rel)) or {}).get("sha256", "")
        if key not in small:
            why = f"the picture {rel} prints its labels large enough now" if sha else f"no picture {rel}"
        elif not sha.startswith(entry.sha):
            why = f"the picture {rel} was drawn again from another version of its program"
        else:
            continue
        diags.warn(listed, entry.line, 1, "F007", f"the entry {key} holds no more: {why}", "remove the line")


def _blurbs(book: Book, diags: Diags):
    """P002: a blurb of the plan that the site cannot show (catalogue.blurb_faults), found here and not by the check
    of the site at the end of a deploy."""
    from . import catalogue
    for rel, line, msg in catalogue.blurb_faults(book.root):
        diags.fault(rel, line, 0, "P002", f"the blurb of the plan: {msg}",
                    "the site shows Why read it. on the shelf and the volume page; write the math as $...$")


def _released(book: Book, diags: Diags):
    """R003: each label of .chb/labels-released.txt is still defined."""
    rel = ".chb/labels-released.txt"
    p = os.path.join(book.root, rel)
    if not os.path.exists(p):
        return
    for i, ln in enumerate(open(p, encoding="utf-8").read().split("\n"), 1):
        key = ln.split("#")[0].strip()
        if key and key not in book.state.labels:
            diags.fault(rel, i, 1, "R003", f"the released label {key} is gone",
                        "a released label stays: put it back, or keep it on the block that took its place")


def _rules_doc(book: Book, diags: Diags):
    """S010 (warning): the tables of the rules in docs/quality.md, between the marks of rules.py, are the list of the
    rules of chb. A file with no marks is not checked."""
    from . import rules

    p = os.path.join(book.root, rules.DOC)
    if not os.path.exists(p):
        return
    text = open(p, encoding="utf-8").read()
    have = rules.part(text)
    if have is not None and have != rules.markdown():
        diags.warn(rules.DOC, text[:text.find(rules.BEGIN)].count("\n") + 1, 1, "S010",
                   "the tables of the rules differ from the rules of chb", f"run chb rules --write {rules.DOC}")


def _encoding(book: Book, diags: Diags):
    """S014 in the Markdown and YAML files that the text rules of _style() and of the check of a language do not read:
    the registries, refs/, interactive/, docs/, the files of a language in i18n/<folder>/ itself, and the like."""
    for rel in _handbook_files(book.root):
        parts = rel.split("/")
        if not rel.endswith((".md", ".yaml")) or parts[0] == "content" or (parts[0] == "i18n" and len(parts) > 3):
            continue
        try:
            text = open(os.path.join(book.root, rel), encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        for f in style.encoding_faults(text):
            diags.fault(rel, f.line, f.col, f.code, f.message, f.hint)


def _uncited(book: Book, cited: set[str], diags: Diags):
    """R005 (warning): each record of refs/ is cited by the text, an exercise or a chapter.yaml."""
    for v in book.volumes:
        for ch in v.chapters:
            cited.update(ch.sources)
    for key, r in sorted(book.refs.refs.items()):
        if key not in cited:
            diags.warn(os.path.relpath(r.path, book.root).replace(os.sep, "/"), 1, 1, "R005",
                       f"the record {key} is cited nowhere")


def _records(book: Book, diags: Diags):
    """R006: each record of refs/ is YAML whose key is the name of its file, with no dash and no two hyphens in a field
    that is printed (faults), and has a title, a year, the authors and a way to find the work, and only the fields of
    the schema in refs.py (warnings)."""
    for err in book.refs.errors:
        path, _, msg = err.partition(": ")
        diags.fault(os.path.relpath(path, book.root).replace(os.sep, "/"), 1, 1, "R006", msg)
    for _, r in sorted(book.refs.refs.items()):
        for line, msg in book.refs.check(r):
            hint = "the fields are in the docstring of chb/refs.py; journal and booktitle are other names for venue"
            diags.warn(os.path.relpath(r.path, book.root).replace(os.sep, "/"), line, 1, "R006", msg.split(": ", 1)[1],
                       hint if "the field" in msg else "")
        for line, msg in book.refs.dashes(r):
            diags.fault(os.path.relpath(r.path, book.root).replace(os.sep, "/"), line, 1, "R006", msg,
                        "write one hyphen, a comma or a colon: the build of the site stops at a dash")


def allowances(book: Book, diags: Diags, files=None, english=None, unread: tuple[str, ...] = (),
               pictures: bool = True) -> tuple[Diags, list[Allowance]]:
    """Drop the diagnostics that a comment on the line before allows. A comment with no reason is a fault, and a
    comment that allows nothing is a warning. `english` (for the files of a translation) gives the English file of a
    translated file: a comment whose codes are all ENGLISH_ONLY allows nothing in the language check, and it is a
    warning only when the English file has no chb:allow comment for one of its codes. `unread` has the folders of the
    volumes that this check left out: a comment there can allow what only a check of its volume finds. So can a comment
    for one of PICTURE_CODES when the check left out the pictures."""
    texts: dict[str, list[str]] = {}

    def lines(rel: str) -> list[str]:
        if rel not in texts:
            try:
                texts[rel] = open(os.path.join(book.root, rel), encoding="utf-8").read().split("\n")
            except OSError:
                texts[rel] = []
        return texts[rel]

    found: dict[tuple[str, int], Allowance] = {}
    keep = Diags()
    for d in diags:
        ls = lines(d.path) if d.line > 1 else []
        m = ALLOW.match(ls[d.line - 2]) if 1 < d.line <= len(ls) + 1 else None
        codes = tuple(c.strip() for c in m.group(1).split(",")) if m else ()
        if m and d.code in codes and m.group(2) and d.code not in safety.NOT_ALLOWED:
            a = found.get((d.path, d.line - 1)) or Allowance(d.path, d.line - 1, codes, m.group(2))
            found[(d.path, d.line - 1)] = Allowance(a.path, a.line, a.codes, a.reason, a.used + 1)
            continue
        keep.append(d)
    for _, rel in (_files(book) if files is None else files):
        for i, ln in enumerate(lines(rel), 1):
            if "chb:allow" not in ln:
                continue
            m = ALLOW.match(ln)
            if not m:
                keep.fault(rel, i, 1, "S004", "an chb:allow comment needs a code, as <!-- chb:allow W003 reason -->")
            elif not m.group(2):
                keep.fault(rel, i, 1, "S004", "an chb:allow comment needs a reason after the code")
            elif (rel, i) in found:
                continue
            elif never := [c.strip() for c in m.group(1).split(",") if c.strip() in safety.NOT_ALLOWED]:
                keep.fault(rel, i, 1, "S004", f"no chb:allow comment allows {', '.join(never)}",
                           "a material goes in style/materials.yaml, and a safety review in style/reviews.yaml")
            elif rel.startswith(unread):
                continue
            elif not pictures and any(c.strip() in PICTURE_CODES for c in m.group(1).split(",")):
                continue
            elif english is not None and all(c.strip()[0] in ENGLISH_ONLY for c in m.group(1).split(",")):
                en = english(rel)
                theirs = {c.strip() for x in (lines(en) if en else []) if (e := ALLOW.match(x)) and e.group(2)
                          for c in e.group(1).split(",")}
                missing = [c.strip() for c in m.group(1).split(",") if c.strip() not in theirs]
                if missing:
                    keep.warn(rel, i, 1, "S004", f"the chb:allow comment allows nothing: chb check --lang does not "
                              f"give {', '.join(missing)}, and {en or 'the English file'} has no chb:allow comment "
                              f"for {', '.join(missing)}", "remove the comment, or allow the code in the English file")
            else:
                keep.warn(rel, i, 1, "S004", f"the chb:allow comment allows nothing: the next line has no "
                          f"{m.group(1)}")
    return keep, sorted(found.values(), key=lambda a: (a.path, a.line))


# what `chb check --text` leaves out: the checks that read the pictures, the programs that draw them or the page counts
PICTURE_CODES = ("B001", "B002", "F003", "F004", "F007", "F008", "F009", "F010", "I006", "K006", "P001")


def check(book: Book, codes: list[str] | None = None, web_pages: bool = True, pictures: bool = True) -> Diags:
    """The diagnostics of run_checks, from the store of past checks when nothing that the check reads changed since a
    check with the same key (see check_key): the files of the handbook, chb, pandoc, the page counts of the budgets
    and the pictures that the reader takes. CHB_NO_CHECK_CACHE=1 runs the checks in any case."""
    if os.environ.get("CHB_NO_CHECK_CACHE", "") not in ("", "0"):
        return run_checks(book, codes, web_pages, pictures)
    try:
        key = check_key(book, codes, web_pages, pictures)
    except OSError:
        return run_checks(book, codes, web_pages, pictures)
    f = os.path.join(check_store(), key[:2], f"{key}.json")
    try:
        with open(f, encoding="utf-8") as fh:
            data = json.load(fh)
        out = Diags(Diag(**d) for d in data["diags"])
        out.allowed = [Allowance(a["path"], a["line"], tuple(a["codes"]), a["reason"], a["used"])
                       for a in data["allowed"]]
        _touch_file(f)
        print("chb check: nothing that the check reads changed since a check that gave these results; "
              "CHB_NO_CHECK_CACHE=1 checks again", file=sys.stderr)
        return out
    except (OSError, ValueError, KeyError, TypeError):
        pass
    out = run_checks(book, codes, web_pages, pictures)
    try:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        tmp = f"{f}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"diags": [d.json() for d in out],
                       "allowed": [{"path": a.path, "line": a.line, "codes": list(a.codes), "reason": a.reason,
                                    "used": a.used} for a in getattr(out, "allowed", [])]}, fh)
        os.replace(tmp, f)
    except OSError:
        pass
    kept.trim()
    return out


def check_store() -> str:
    """The results of past checks, by key: $CHB_CHECK_DIR, else $XDG_CACHE_HOME/chb/check (~/.cache/chb/check)."""
    return os.environ.get("CHB_CHECK_DIR") or os.path.join(
        os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "chb", "check")


def _handbook_files(root: str) -> list[str]:
    """The files of the handbook that a check reads: those git tracks or would track (not .cache/ nor build/)."""
    import subprocess
    r = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                       capture_output=True)
    if r.returncode == 0:
        return sorted({x for x in r.stdout.decode("utf-8", "surrogateescape").split("\0") if x})
    out = []
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in (".git", ".cache", "build", "node_modules", ".venv")]
        out += [os.path.relpath(os.path.join(d, n), root) for n in names]
    return sorted(out)


@functools.cache
def check_builder_hash() -> str:
    """A hash of chb (each file of the package) and of the version of pandoc: a new chb checks again."""
    import glob
    import hashlib
    import shutil
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    h = hashlib.sha256()
    for f in sorted(glob.glob(os.path.join(here, "**", "*"), recursive=True)):
        if os.path.isfile(f) and "__pycache__" not in f:
            h.update(os.path.relpath(f, here).encode() + b"\0" + open(f, "rb").read())
    if shutil.which("pandoc"):
        h.update(subprocess.run(["pandoc", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
                 .encode())
    return h.hexdigest()


def check_key(book: Book, codes: list[str] | None, web_pages: bool, pictures: bool = True) -> str:
    """What a check reads: chb and pandoc, the arguments, the files of the handbook, the page counts of the budgets
    (budget.py, in the clone and in the shared store), the names of the drawn pictures in .cache/figs/ (the dry run
    of the reader, P001, takes them), and the names of the moving figures (K006)."""
    import glob
    import hashlib
    import shutil
    h = hashlib.sha256()
    web = web_pages and os.environ.get("CHB_NO_WEB", "") in ("", "0") and shutil.which("pandoc") is not None
    for part in (check_builder_hash(), book.lang.tag if book.lang else "", ",".join(codes or ["*"]), str(web),
                 "" if pictures else "text"):
        h.update(part.encode() + b"\0")
    for rel in _handbook_files(book.root):
        p = os.path.join(book.root, rel)
        if os.path.isfile(p):
            h.update(rel.encode() + b"\0" + open(p, "rb").read() + b"\0")
    pages = glob.glob(os.path.join(book.root, ".cache", "pages", "*.json"))
    pages += glob.glob(os.path.join(budget.store_dir(), "*.json"))
    for p in sorted(pages):
        h.update(p.encode() + b"\0" + open(p, "rb").read())
    for p in sorted(glob.glob(os.path.join(book.root, ".cache", "figs", "*", "*"))):
        h.update(os.path.relpath(p, book.root).encode() + b"\0")
    moving = blocks.moving_figures(book.root)   # K006 reads the registry of the moving figures
    h.update(("-" if moving is None else ",".join(sorted(moving))).encode())
    return h.hexdigest()


def _touch_file(p: str) -> None:
    try:
        os.utime(p)
    except OSError:
        pass


def run_checks(book: Book, codes: list[str] | None = None, web_pages: bool = True, pictures: bool = True) -> Diags:
    """All diagnostics of the volumes `codes` (all volumes when None). The loader and the first pass always read the
    whole series, because references cross volumes. The allowances are in the attribute `allowed` of the result.
    A translated book gives the checks of its language instead. With `web_pages` (the default), a dry run of the
    web reader on the volumes (P001). With `pictures=False` the checks of PICTURE_CODES do not run."""
    web_pages = web_pages and pictures
    if book.lang is not None:
        return check_lang(book, codes, web_pages, pictures)
    parts = _style_parts(book)
    all_codes = [v.code for v in book.volumes]
    mark = len(book.diags)
    book.collect()
    qs = quantities.load(book.root, book.diags)
    consts = constants.check_file(book.root, book.diags)
    tables = thermo.load(book.root, book.diags)
    first = book.diags[mark:]               # these come after the diagnostics of the style, in the order of the parts
    del book.diags[mark:]
    parts.append(Part(book, lambda out: out.extend(first)))

    def volume(v, out: Diags) -> set[str]:
        _, _, conv = book.markdown(v)
        _concepts(book, v, conv, out)
        _anatomy(v, out)
        _summary_length(v, out)
        _views(v, conv, out)
        _kinds(book, v.code, out)
        if pictures:
            budget.check(book.root, v, all_codes, out)
            figbar.check(book.root, v, all_codes, out)
            _pictures(book, v.code, out)
            _label_sizes(book, v.code, out)
        lean.check_volume(book, v, conv, out)
        blocks.check_volume(book, v, conv, out)
        quantities.check_volume(book, v, out, qs)
        quantities.check_table(book, v, out, qs)
        constants.check_volume(book, v, out, consts)
        examples.check_volume(book, v, out, qs, tables)
        chem.check_volume(book, v, out)
        safety.check_volume(book, v, conv, out)
        return conv.cited_all

    def rest(out: Diags) -> None:
        # the tables of symbols of every volume, also with `codes`: a new form in notation/registry.yaml can take the
        # symbols of a table in another volume (C007, C008), and the check of all the tables takes less than a second
        for v in book.volumes:
            homes: dict[str, list[str]] = {}
            for c in book.concepts.concepts.values():
                if c.home and c.home.volume == v.code:
                    homes.setdefault(str(c.home.chapter), []).append(c.id)
            notation.check_tables(v, notation.collect(v), book.notation, homes, out)
        lean.check_ties(book, codes, out)
        lean.check_pin(book, out)

    def files(out: Diags) -> None:
        _released(book, out)
        languages.check_strings(book.root, out)
        _blurbs(book, out)

    chosen = [v for v in book.volumes if codes is None or v.code in codes]
    parts += [Part(book, functools.partial(volume, v), 10 * _size(v)) for v in chosen]
    parts.append(Part(book, rest))
    parts += web_parts(book, codes) if web_pages else []
    parts.append(Part(book, files))
    if pictures:
        parts += [Part(book, functools.partial(_moving, book), 5), Part(book, functools.partial(_photos, book))]
    parts += [Part(book, functools.partial(f, book)) for f in (safety.check_files, _molecules, _encoding)]
    cited: set[str] = set().union(*(x for x in _run_parts(book.diags, parts) if x))
    # The registers that every volume shares. A pull request of one volume adds records too, so with `codes` their
    # faults stay in the list; their warnings can belong to any volume, and only the whole check prints them.
    shared = Diags()
    substances.check(book.root, shared)
    _records(book, shared)
    book.diags.extend(d for d in shared if codes is None or d.level == FAULT)
    if codes is None:
        _uncited(book, cited, book.diags)       # a record that another volume cites is not in `cited`
        _rules_doc(book, book.diags)
    unread = tuple(f"{os.path.relpath(v.dir, book.root)}/".replace(os.sep, "/") for v in book.volumes
                   if codes is not None and v.code not in codes)
    stay, allowed = allowances(book, Diags(dict.fromkeys(book.diags)), unread=unread, pictures=pictures)
    out = Diags(sorted(stay, key=lambda d: (d.path, d.line, d.col, d.code, d.msg)))
    out.allowed = allowed
    return out


FIGURE = re.compile(r"^(\w+): the figure (\S+) is not drawn")


WEB = 20        # the dry run of a volume against the text rules of the same volume, in the sizes of the parts


def _size(v) -> float:
    """The text of a volume, in units of 1 MB."""
    return sum(len(f.text) for f in v.files) / 1e6


def web_parts(book: Book, codes: list[str] | None, english: bool = True) -> list[Part]:
    """P001: a dry run of the web reader (reader.py, the step `chb site pages` of a deploy) on the volumes `codes`
    with written chapters, into a temporary folder that it removes. A fault of the reader, as a figure with no
    picture that the reader can use, or an error, is a fault of the check, so that a pull request shows it and not
    the next deploy. The check of English also runs the reader of each language of the site (active or released)
    on its translated volumes, because the deploy writes those pages too; `chb check --lang` runs only its own.
    A dry run that passed leaves its key in web_store(), so the next check runs the reader only on the volumes whose
    Markdown, pictures or strings changed, or on all after a change of chb that shapes the pages (see
    web_builder_hash). With no pandoc on PATH there is no reader and no dry run; CHB_NO_WEB=1 (or `chb check
    --no-web`) skips it too."""
    import shutil

    from . import website

    if os.environ.get("CHB_NO_WEB", "") not in ("", "0") or shutil.which("pandoc") is None:
        return []
    books = [book]
    if english:
        books += [Book(book.root, x.tag) for x in website.site_languages(book.root)]
    parts = []
    for b in books:
        b.collect()
        for v in b.volumes:
            if not v.chapters or (codes is not None and v.code not in codes):
                continue
            if b.lang is not None and v.translation.get("total", 0) <= v.translation.get("missing", 0):
                continue
            parts.append(Part(b, functools.partial(_web_volume, book.root, b, v), WEB * _size(v)))
    return parts


def _web_volume(root: str, b: Book, v, diags: Diags) -> None:
    """The dry run of the reader on one volume (see web_parts)."""
    import shutil
    import tempfile

    from . import reader

    who = f"{b.lang.tag}: " if b.lang is not None else ""
    prefix = f"{b.lang.url}read/" if b.lang is not None else "/read/"
    mark = len(diags)
    key = _web_key(b, v, prefix)
    done = os.path.join(web_store(), key)
    faults = []
    if not os.path.exists(done):
        out = tempfile.mkdtemp(prefix="chb-web-")
        try:
            _, faults = reader.run(b, os.path.join(out, "read"), volumes=v.code, prefix=prefix,
                                   downloads="yes")
        except Exception as e:      # noqa: BLE001 - any error stops `chb site pages`, so it is a fault here
            faults = [f"{v.code}: the reader stops: {type(e).__name__}: {str(e).strip()[:500]}"]
        finally:
            shutil.rmtree(out, ignore_errors=True)
        if not any(not f.startswith("warning:") for f in faults):
            _touch(done)
    else:
        _touch(done)        # in use: the prune of chb publish keeps it
    del diags[mark:]            # the converter ran again: its diagnostics are in the list already
    for f in faults:
        if f.startswith("warning:"):
            continue
        path = (v.yaml_rel if b.lang is None else
                f"i18n/{b.lang.folder}/" + v.yaml_rel.removeprefix("content/"))     # the files of check_lang
        hint = f"run chb site pages --volume {v.code} to see the fault"
        m = FIGURE.match(f)
        if m:
            prog = f"figs/{v.code}/{m.group(2)}.py"
            if b.lang is None and os.path.exists(os.path.join(root, prog)):
                path = prog
            hint = (f"commit the picture figs/{v.code}/{m.group(2)}.svg (or .png) beside the program, "
                    f"drawn with chb figs --volume {v.code}")
        diags.fault(path, 0, 0, "P001", f"{who}the web reader cannot make the pages: {f}", hint)


def web_store() -> str:
    """The folder of the dry runs of the reader that passed, which all the clones on the computer share:
    $CHB_WEB_DIR, else $XDG_CACHE_HOME/chb/web, else ~/.cache/chb/web."""
    if os.environ.get("CHB_WEB_DIR"):
        return os.environ["CHB_WEB_DIR"]
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "chb", "web")


def _web_key(b: Book, v, prefix: str) -> str:
    """What the pages of a volume come from: chb, the Markdown of the volume (with the numbers and the references),
    its pictures, and the strings of the language. A dry run with the same key passed before, so it runs only for
    the volumes that changed."""
    import glob
    import hashlib

    from .__main__ import web_builder_hash
    h = hashlib.sha256()
    for part in (web_builder_hash(), prefix, v.code, b.markdown(v)[0]):
        h.update(part.encode() + b"\0")
    files = glob.glob(os.path.join(b.root, "figs", v.code, "*")) + glob.glob(os.path.join(b.figdir(v), "*"))
    files += [os.path.join(b.root, "i18n", "languages.yaml")]
    if b.lang is not None:
        files += [os.path.join(b.root, "i18n", b.lang.folder, "strings.yaml")]
    for f in sorted(files):
        if os.path.isfile(f):
            h.update(os.path.relpath(f, b.root).encode() + b"\0" + open(f, "rb").read())
    return h.hexdigest()[:32]


def _touch(p: str) -> None:
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").close()
    except OSError:
        pass


def counts(diags: Diags) -> tuple[int, int]:
    return sum(d.level == FAULT for d in diags), sum(d.level == WARNING for d in diags)


def figure_labels(book: Book, v, diags: Diags) -> bool:
    """I006 (a warning): the labels of the figures of a translated volume that its sidecars do not translate, and
    the entries of a sidecar that are no label of its figures (chb/figlib/i18n.py). F003 (a fault): a picture of the
    language beside the program (figs/<code>/<name>.<folder>.svg) that is missing, or drawn from another version of
    its program or of its sidecar (by the hashes in its record, not the file times). A picture whose record has no
    hash of its sidecar (phb 0.1.6 and before) gives one F003 warning for the volume. F010 (a warning): the hashes
    are old and the drawing is right. False when a picture could not be drawn again here (no tectonic, no time):
    then another computer, or the next run, can say something else."""
    from . import figs, redraw

    lang = book.lang
    unsealed: list[str] = []
    report = figs.label_report(book.root, lang.tag, v.code)
    suffix = f".{lang.folder}"
    again = redraw.look(book.root, [(p, suffix) for p, rel, _, _ in report
                                    if os.path.exists(os.path.join(book.root, rel))])
    for p, rel, missing, extra in report:
        if missing:
            shown = ", ".join(f"“{x}”" for x in missing[:8]) + (", ..." if len(missing) > 8 else "")
            n = len(missing)
            diags.warn(rel, 0, 0, "I006", f"figure {p.name}: {n} label{'s' if n != 1 else ''} with no {lang.tag} "
                       f"entry: {shown}", f"map each English label to its translation in {rel}")
        if os.path.exists(os.path.join(book.root, rel)):
            why = figs.stale(book.root, p, suffix)
            if why:
                _old_picture(diags, rel, 0, why, again.get((p.name, suffix)), p.code, lang.tag, p.name)
            elif figs.unsealed(book.root, p, suffix):
                unsealed.append(rel)            # the sidecar: the check of a language keeps the diagnostics of i18n/
        for w in extra:
            diags.warn(rel, _line_of_key(book.root, rel, w), 1, "I006",
                       f"“{w}” is no label of the figures of {os.path.relpath(p.path, book.root)}",
                       "the program changed its labels, or the entry has a typo")
    if unsealed:
        n = len(unsealed)
        what = "1 picture of" if n == 1 else f"{n} pictures of"
        diags.warn(unsealed[0], 1, 1, "F003", f"{what} figs/{v.code}/ in {lang.tag} {'has' if n == 1 else 'have'} no "
                   "hash of the sidecar in the record, so chb cannot tell whether the pictures follow their sidecars",
                   f"run chb figs --rehash --volume {v.code} when the pictures follow their sidecars, else chb "
                   f"figs --volume {v.code} --lang {lang.tag}, and commit the pictures")
    return not any(f.unknown for f in again.values())


_OTHER_FIGS = re.compile(r"""["']\.\.["']\s*,\s*["']([A-Z]\d+)["']""")


def figure_labels_stored(book: Book, v, diags: Diags) -> None:
    """figure_labels, from check_store()/figlabels/ when nothing that it reads changed: chb, the language, and the
    files of figs/<code>/ (the programs, their helpers and the pictures beside them) and of the sidecars,
    i18n/<folder>/figs/<code>/, and the Python files of the folder of another volume that a file of the volume names
    as `os.path.join(..., "..", "D1")` (d3kit.py of D3 imports from D1), and the files of data/, structures/ and so
    on that the programs read (figs.read_files()): two branches with the same figs/ can have other data.
    figure_labels runs every program of the volume: on server1 that was 3 of the 4 minutes of a vi check after an
    edit of one section."""
    import glob
    import hashlib

    from . import figs

    lang = book.lang
    h = hashlib.sha256()
    for part in (check_builder_hash(), lang.tag, lang.folder, v.code):
        h.update(part.encode() + b"\0")
    other: set[str] = set()         # the folders of other volumes that a helper imports from, as D3 from D1
    for d in (os.path.join(book.root, "figs", v.code), os.path.join(book.root, "i18n", lang.folder, "figs", v.code)):
        for top, dirs, names in os.walk(d):
            dirs[:] = sorted(x for x in dirs if x != "__pycache__")
            for n in sorted(names):
                f = os.path.join(top, n)
                with contextlib.suppress(OSError):
                    data = open(f, "rb").read()
                    h.update(os.path.relpath(f, book.root).encode() + b"\0" + data + b"\0")
                    if n.endswith(".py"):
                        other.update(_OTHER_FIGS.findall(data.decode("utf-8", "replace")))
    for c in sorted(other - {v.code}):
        for f in sorted(glob.glob(os.path.join(book.root, "figs", c, "*.py"))):
            with contextlib.suppress(OSError):
                h.update(os.path.relpath(f, book.root).encode() + b"\0" + open(f, "rb").read() + b"\0")
    for rel, sha in figs.read_files(book.root, v.code).items():     # F003 compares the hash of these files too
        h.update(rel.encode() + b"\0" + sha)
    key = h.hexdigest()
    f = os.path.join(check_store(), "figlabels", key[:2], f"{key}.json")
    try:
        with open(f, encoding="utf-8") as fh:
            found = [Diag(**d) for d in json.load(fh)]
        _touch_file(f)
    except (OSError, ValueError, KeyError, TypeError):
        mine = Diags()
        keep = figure_labels(book, v, mine)
        found = list(mine)
        if not keep:
            diags.extend(found)
            return
        with contextlib.suppress(OSError):
            os.makedirs(os.path.dirname(f), exist_ok=True)
            tmp = f"{f}.{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump([d.json() for d in found], fh)
            os.replace(tmp, f)
    diags.extend(found)


def _line_of_key(root: str, rel: str, key: str) -> int:
    try:
        for i, ln in enumerate(open(os.path.join(root, rel), encoding="utf-8"), 1):
            if ln.lstrip("\"'").startswith(key):
                return i
    except OSError:
        pass
    return 0


def check_lang(book: Book, codes: list[str] | None = None, web_pages: bool = True, pictures: bool = True) -> Diags:
    """The checks of a translation (`chb check --lang vi`): the checks of translation.py on the translated files, the
    faults that the converter finds in them (as R002 for a reference to no label), the terms (I002), the science
    blocks (K001 to K006, K010 to K014), the safety check (H001 to H008), and the strings
    of the languages (I003). The diagnostics of the English files are the business of `chb check`."""
    from . import translation

    lang = book.lang
    mark = len(book.diags)
    book.collect()
    first = book.diags[mark:]               # after the diagnostics of translation.check
    del book.diags[mark:]

    def volume(v, out: Diags) -> None:
        _, _, conv = book.markdown(v)
        translation.terms(book, v, conv, out)
        _kinds(book, v.code, out, lang.folder)
        chem.check_volume(book, v, out)             # Q001 to Q004 on the translated files
        blocks.check_volume(book, v, conv, out)     # K001 to K014 on the translated files
        safety.check_volume(book, v, conv, out)     # H001 to H008, with the words of the language
        if pictures and v.translation.get("total", 0) > v.translation.get("missing", 0):
            figure_labels_stored(book, v, out)
            _label_sizes(book, v.code, out, lang)

    parts = [Part(book, lambda out: translation.check(book, lang, codes, out), 5),
             Part(book, lambda out: out.extend(first))]
    parts += [Part(book, functools.partial(volume, v), 10 * _size(v)) for v in book.volumes
              if codes is None or v.code in codes]
    parts.append(Part(book, lambda out: languages.check_strings(book.root, out)))
    parts += web_parts(book, codes, english=False) if web_pages and pictures else []
    _run_parts(book.diags, parts)
    mine = (f"i18n/{lang.folder}/", "chb/i18n/")
    found = Diags(d for d in dict.fromkeys(book.diags)
                  if d.path.startswith(mine) or (d.code == "I007" and d.path.startswith("interactive/")))
    base = f"i18n/{lang.folder}/"
    stay, allowed = allowances(book, found, list(translation.files(book.root, lang)),
                               lambda rel: "content/" + rel.removeprefix(base) if rel.startswith(base) else None,
                               pictures=pictures)
    out = Diags(sorted(stay, key=lambda d: (d.path, d.line, d.col, d.code, d.msg)))
    out.allowed = allowed
    return out
