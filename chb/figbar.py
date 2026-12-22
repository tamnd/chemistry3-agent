"""The figure bar: the figures of each chapter, by page and by kind, against the bar of the level (F004, F008).

The bar is the table "The figure bar" of docs/plan/roadmap/levels.md of the handbook. `chb figs --count` prints the
count of each chapter, and `chb check` gives F004 for a chapter under the bar: a warning in a draft volume, a fault in a
complete one. This module counts what a program can count:

- the figures: each figure block of the chapter, without the solutions, which the book prints in an appendix;
- the figures for each page (elementary to undergraduate) or for each 450 or 600 words (graduate, research). For each
  page it is a mean over the pages of the text: the opening, the sections and the labs. The pages of the problems, the
  answers, the summary and the notes do not count, and neither do their figures. The pages come from the builds as for
  the page budget (budget.text_pages_of), else from the budget of the chapter;
- the pages of the text with no figure, only from a build of the same source. They are a fault of the bar only at the
  elementary and middle levels. At the levels above, a page whose worked example or derivation goes on from the page
  before may have none, and only a reader sees that, so there the count prints them as information;
- the moving figures: each name of interactive= on a figure or a simulation that is a folder of the registry, and
  each figure of the kind molecule-3d;
- the kinds of figlib/kinds.py, from the programs (figs.Program.kind). F008 names a figure with no kind.

It does not count what needs a reader: a figure for each main idea, main result, experiment or data set, the opening
picture (S002 finds a missing one), the "zoom in" of an elementary chapter, and the key data of a graduate or research
chapter. Nor does it judge the "about one for each 350 words" of the high school and undergraduate levels (the count
prints the words for each figure), and it does not count the problems with a figure.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass, field

from . import budget, figs, interactive
from .content import _line_of
from .figlib.kinds import KINDS

NO_KIND = "no kind"
MOVES = re.compile(r"^:::+\s*(?:figure|simulation)\b[^\n{]*\{(?:[^}\n]*\s)?interactive=([\w-]+)", re.M)
NOT_WORDS = re.compile(r"^```.*?^```|\$\$.*?\$\$|\$[^$\n]*\$|\{[^{}\n]*\}|^:::+.*?$", re.M | re.S)
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")


@dataclass(frozen=True)
class Bar:
    per_page: float = 0                  # figures for each page of the text, as a mean
    each: bool = False                   # and at least one on each page of the text
    words: int = 0                       # at least one figure for each so many words
    moving: int = 0                      # moving or 3D figures in each chapter
    kinds: tuple[tuple[str, ...], ...] = ()      # each chapter has a figure of one kind of each group

    def __str__(self) -> str:
        parts = [f"{self.per_page:g} for each page of the text as a mean"] if self.per_page else [
            f"1 for each {self.words} words"]
        if self.each:
            parts.append("1 on each page of the text")
        if self.moving:
            parts.append(f"{self.moving} moving")
        return ", ".join(parts + [" or ".join(g) for g in self.kinds])


BARS = {
    "elementary": Bar(per_page=1, each=True, moving=1),
    "middle": Bar(per_page=1, each=True, moving=1, kinds=(("three-views",),)),
    "high": Bar(per_page=1, moving=3, kinds=(("three-views",), ("energy-profile", "graph"), ("apparatus",))),
    "undergraduate": Bar(per_page=1, moving=3, kinds=(("three-views",),)),
    "graduate": Bar(words=450, kinds=(("map",),)),
    "research": Bar(words=600, kinds=(("map",),)),
}


@dataclass
class Count:
    """The figures of a chapter, or of the front or the back matter (chapter 0)."""
    volume: str
    chapter: int
    title: str
    figures: int = 0
    pages: int = 0
    pages_from: str = ""                 # "build" (counted, or scaled by the words) or "budget"
    text_figures: int = 0                # the figures of the text: the opening, the sections and the labs
    text_pages: int = 0
    how: str = ""                        # where the pages of the text come from, in words, for the message
    bare: list[int] | None = None        # the pages of the text with no figure, from a build of the same source
    words: int = 0
    moving: int = 0
    planned: int = 0                     # moving figures that have no folder in interactive/ yet
    kinds: dict[str, int] = field(default_factory=dict)


def words(text: str) -> int:
    """The words of the prose: no code, no mathematics, no attributes and no line that opens a block."""
    return len(WORD.findall(NOT_WORDS.sub(" ", text)))


def _figures(files) -> int:
    """The figure blocks that name a program."""
    return sum(bool(figs.FIGNAME.search(m.group(2))) for f in files for m in figs.FIGURE.finditer(f.body))


def count_files(root: str, code: str, num: int, title: str, files, kinds: dict[str, str]) -> Count:
    """The figures in the Markdown files. kinds gives the kind of each program of the volume."""
    c = Count(code, num, title)
    known, moves, solid = interactive.names(root), set(), 0
    for f in files:
        c.words += words(f.body)
        moves |= set(MOVES.findall(f.body))
        for m in figs.FIGURE.finditer(f.body):
            name = figs.FIGNAME.search(m.group(2))
            if not name:
                continue                 # S004 of the converter
            c.figures += 1
            kind = kinds.get(name.group(1), "")
            kind = kind if kind in KINDS else NO_KIND
            c.kinds[kind] = c.kinds.get(kind, 0) + 1
            solid += kind == "molecule-3d" and not re.search(r"(?:^|\s)interactive=", m.group(2))
    c.moving = len(moves & known) + solid
    c.planned = len(moves - known)
    return c


def count(root: str, vol, codes: list[str], programs: list[figs.Program] | None = None) -> list[Count]:
    """The count of each written chapter of the volume, then of its front and back matter when they have a figure."""
    kinds = {p.name: p.kind for p in (figs.programs(root, vol.code) if programs is None else programs)}
    builds, _ = budget.counts(root, vol.code)
    wpp = budget.per_page(root, vol.code, codes)
    out = []
    for ch in vol.chapters:
        c = count_files(root, vol.code, ch.num, ch.title, ch.files, kinds)
        known = builds.get(str(ch.num), [])
        pages, how, built = budget.pages_of(ch, known, wpp)
        if not built:
            pages, how = ch.budget, "the budget"
        c.pages, c.pages_from = max(1, round(pages)) if built else ch.budget, "build" if built else "budget"
        text, c.how = budget.text_pages_of(ch, known, pages, how)
        c.text_pages = max(1, round(text)) if text else 0
        c.text_figures = _figures(ch.text_files)
        c.bare = budget.bare_pages(ch, known)
        out.append(c)
    for title, files in (("front matter", vol.front), ("back matter", vol.back)):
        c = count_files(root, vol.code, 0, title, files, kinds)
        if c.figures:
            out.append(c)
    return out


def _n(n: int, what: str) -> str:
    return f"{n} {what}{'' if n == 1 else 's'}"


def _list(pages: list[int]) -> str:
    return ", ".join(map(str, pages[:12])) + (" and more" if len(pages) > 12 else "")


def short(c: Count, bar: Bar) -> list[str]:
    """What the chapter lacks to meet the bar of its level, in words; nothing when it meets the bar."""
    out = []
    if bar.per_page:
        need = math.ceil(c.text_pages * bar.per_page)
        if c.text_figures < need:
            out.append(f"{_n(c.text_figures, 'figure')} on {_n(c.text_pages, 'page')} of the text ({c.how}), and the "
                       f"bar is {need}")
        if c.bare and bar.each:
            out.append(f"no figure on {_n(len(c.bare), 'page')} of the text in the last build ({_list(c.bare)})")
    if bar.words and c.figures < (need := c.words // bar.words):
        out.append(f"{_n(c.figures, 'figure')} in {_n(c.words, 'word')}, and the bar is {need}")
    if c.moving < bar.moving:
        planned = f" and {c.planned} planned" if c.planned else ""
        out.append(f"{_n(c.moving, 'moving figure')}{planned}, and the bar is {bar.moving}")
    out += [f"no figure of the kind {' or '.join(g)}" for g in bar.kinds if not any(c.kinds.get(k) for k in g)]
    return out


def check(root: str, vol, codes: list[str], diags):
    """F004 for each chapter under the bar of its level, and F008 for each figure program with no kind."""
    programs = figs.programs(root, vol.code)
    bar = BARS.get(vol.level)
    for ch, c in zip(vol.chapters, count(root, vol, codes, programs) if bar else [], strict=False):
        if lacks := short(c, bar):
            say = diags.warn if vol.draft else diags.fault
            say(ch.yaml_rel, _line_of(root, ch.yaml_rel, "budget"), 1, "F004",
                f"chapter {ch.num} is under the figure bar of the level {vol.level}: " + "; ".join(lacks),
                "chb figs --count prints the count of each chapter")
    for p in programs:
        rel = p.source(root).split(":")[0]
        if not p.kind:
            diags.warn(rel, p.line, 1, "F008", f"the figure {p.name} has no kind",
                       'add kind="graph" (or another kind of docs/figures.md) to @figure, or a line KIND = "graph" to '
                       "a tikz() or draw() program")
        elif p.kind not in KINDS:
            diags.fault(rel, p.line, 1, "F008", f"the figure {p.name} has the kind {p.kind}, which is not one of "
                        f"{', '.join(KINDS)}")


# ---------------------------------------------------------------------------------------------------- the command
HEAD = ("Ch.", "Title", "Figures", "Pages", "In text", "Text pages", "Per page", "Bare", "Words/fig.", "Move", "Bar")


def _row(c: Count, bar: Bar | None) -> tuple[str, ...]:
    star = "" if c.pages_from == "build" else "*"
    pages, text = (f"{n}{star}" if n else "-" for n in (c.pages, c.text_pages))
    inside = str(c.text_figures) if c.text_pages else "-"
    move = f"{c.moving}" + (f" (+{c.planned})" if c.planned else "")
    met = "-" if not c.chapter or bar is None else "under" if short(c, bar) else "met"
    return (str(c.chapter or "-"), c.title, str(c.figures), pages, inside, text,
            f"{c.text_figures / c.text_pages:.2f}" if c.text_pages else "-",
            "-" if c.bare is None else str(len(c.bare)), str(round(c.words / c.figures)) if c.figures else "-", move,
            met)


def total(cs: list[Count], vol) -> Count:
    """The count of the whole volume. The pages are those of the chapters."""
    out = Count(vol.code, 0, "the volume", bare=None)
    for c in cs:
        out.figures += c.figures
        out.pages += c.pages
        out.text_figures += c.text_figures
        out.text_pages += c.text_pages
        out.words += c.words
        out.moving += c.moving
        out.planned += c.planned
        for k, n in c.kinds.items():
            out.kinds[k] = out.kinds.get(k, 0) + n
    out.pages_from = "build" if all(c.pages_from == "build" for c in cs if c.chapter) else "budget"
    return out


def _kinds(c: Count) -> str:
    order = [*KINDS, NO_KIND]
    return ", ".join(f"{k} {c.kinds[k]}" for k in sorted(c.kinds, key=order.index)) or "none"


def table(root: str, vol, codes: list[str]) -> str:
    """The figures of the volume as text: a row for each chapter, the kinds, and what is under the bar."""
    bar = BARS.get(vol.level)
    cs = count(root, vol, codes)
    rows = [HEAD, *(_row(c, bar) for c in cs), _row(total(cs, vol), None)]
    wide = [max(len(r[i]) for r in rows) for i in range(len(HEAD))]
    left = (0, 1, len(HEAD) - 1)
    out = [f"{vol.code} {vol.title} ({vol.level}{', draft' if vol.draft else ''}). The bar of a chapter: {bar}."]
    out += ["  ".join(x.ljust(w) if i in left else x.rjust(w) for i, (x, w) in enumerate(zip(r, wide, strict=True)))
            .rstrip() for r in rows]
    if any(c.pages_from == "budget" for c in cs if c.chapter):
        out.append("* pages of the budget, because no build counted the chapter")
    out.append("Kinds:")
    out += [f"  {c.chapter or c.title}: {_kinds(c)}" for c in cs]
    if len(cs) > 1:
        out.append(f"  the volume: {_kinds(total(cs, vol))}")
    if bar:
        lacks = [(c.chapter, x) for c in cs if c.chapter for x in short(c, bar)]
        if bare := [c for c in cs if c.bare and bar.per_page and not bar.each]:
            out.append("Pages of the text with no figure, for the reader. Each must go on with a worked example or a "
                       "derivation from the page before:")
            out += [f"  {c.chapter}: {', '.join(map(str, c.bare))}" for c in bare]
        out += (["Under the bar:"] + [f"  {n}: {x}" for n, x in lacks]) if lacks else []
    programs, used = figs.programs(root, vol.code), figs.uses(root, vol.code)
    for what, names in (("Figures with no kind", [p.name for p in programs if p.kind not in KINDS]),
                        ("Figures that no text uses", [p.name for p in programs if p.name not in used])):
        if names:
            out.append(f"{what}: {', '.join(names)}")
    return "\n".join(out)


def as_json(root: str, vols, codes: list[str]) -> str:
    """The counts of the volumes as JSON, a list with an object for each volume."""
    out = []
    for vol in vols:
        bar, cs = BARS.get(vol.level), count(root, vol, codes)
        rows = [{**asdict(c), "under": short(c, bar) if bar and c.chapter else []} for c in cs]
        out.append({"volume": vol.code, "level": vol.level, "draft": vol.draft,
                    "bar": asdict(bar) if bar else None, "chapters": rows,
                    "no_kind": [p.name for p in figs.programs(root, vol.code) if p.kind not in KINDS]})
    return json.dumps(out, ensure_ascii=False, indent=1)
