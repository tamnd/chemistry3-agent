"""What stays on one page of the PDF, the widths of the columns, the figures that wait for the next page, and the entry
of a work with the sentence of one chapter (`uses`)."""
from __future__ import annotations

import re
import shutil
import subprocess

import pytest

from chb import codestyle, latex
from chb.book import Book
from chb.paths import asset
from chb.refs import Refs

pandoc = pytest.mark.skipif(not shutil.which("pandoc"), reason="needs pandoc")
tex = pytest.mark.skipif(not all(shutil.which(t) for t in ("tectonic", "pdftotext")),
                         reason="needs tectonic and poppler")


# ------------------------------------------------------------------ works cited
RECORD = """key: pub2026
type: misc
authors: [PubChem]
title: PubChem
year: 2026
url: https://example.org
note: %s
"""


def record(tmp_path, note="The names and the numbers of the substances", more=""):
    (tmp_path / "pub2026.yaml").write_text(RECORD % note + more, encoding="utf-8")
    refs = Refs(str(tmp_path))
    return refs, refs.get("pub2026")


def test_an_entry_prints_the_sentence_of_its_own_chapter(tmp_path):
    refs, r = record(tmp_path, more="uses:\n  P1/08: The covalent radii\n  P2/03: The density of ethanol.\n")
    assert refs.check(r) == []
    assert r.cite(None, "P1/08").endswith("of the substances. The covalent radii.")
    assert r.cite(None, "P2/03").endswith("of the substances. The density of ethanol.")
    assert r.cite(None, "P1/09").endswith("of the substances.") and r.cite() == r.cite(None, "P1/09")


@pytest.mark.parametrize("note, more, line, words", [
    ("For P1, Chapter 8, the radii", "", 7, "'For P1, Chapter 8'"),
    ("The radii", "uses:\n  P1/8: The radii\n", 9, "P1/8 in uses is not a volume and a chapter"),
    ("The radii", "uses:\n  P1/08:\n", 9, "no sentence for P1/08"),
    ("The radii", "uses: P1/08\n", 8, "uses is not a map")])
def test_a_note_of_one_chapter_and_a_wrong_use_are_warnings(tmp_path, note, more, line, words):
    refs, r = record(tmp_path, note, more)
    rows = refs.check(r)
    assert len(rows) == 1 and rows[0][0] == line and words in rows[0][1]


# ------------------------------------------------------------------ tables
LONG = "a cell with so many words that they take more than one line in a table of the book"


def widths(out: str) -> list[float]:
    return [float(x) for x in re.findall(r"\\real\{([\d.]+)\}", out)]


@pandoc
def test_the_columns_follow_the_text_when_the_dashes_are_equal():
    a, b = widths(latex.pandoc_latex(f"| n | words |\n|---|---|\n| 1 | {LONG} |\n| 2 | {LONG} |\n"))[:2]
    assert a < 0.2 and b > 0.8 and a + b == pytest.approx(1, abs=0.01)
    chosen = widths(latex.pandoc_latex(f"| n | words |\n|---|------|\n| 1 | {LONG} |\n"))[:2]
    assert chosen == pytest.approx([1 / 3, 2 / 3], abs=0.01)


def rows(n: int) -> str:
    return "| a | b |\n|---|---|\n" + "".join(f"| r{i} | x |\n" for i in range(n))


@pandoc
def test_a_reference_in_a_cell_does_not_break():
    out = latex.pandoc_latex("| A | B |\n| --- | --- |\n| see [Section 8.1](#x) | [the last section](#y) |\n")
    assert "Section~8.1" in out and "the last section" in out


def test_a_short_table_has_no_page_break_and_a_long_one_keeps_two_rows():
    short = latex.pandoc_latex(rows(12))
    assert short.count(r"\\*") == 11 and r"\chbneedlines{" in short
    long = latex.pandoc_latex(rows(30))
    assert long.count(r"\\*") == 2 and r"r0 & x \\*" in long and r"r28 & x \\*" in long


@pandoc
def test_the_room_is_asked_for_before_the_heading_and_the_line_over_a_table():
    out = latex.pandoc_latex("## Radii\n\n### Two groups\n\nThe radii in pm:\n\n" + rows(3))
    assert out.index(r"\chbneedlines") < out.index(r"\chbsection") < out.index(r"\chbsubsection")
    assert out.count(r"\chbneedlines") == 1
    out = latex.pandoc_latex("## Radii\n\n" + "Many words. " * 40 + "\n\n" + rows(3))
    assert out.index(r"\chbsection") < out.index("Many words") < out.index(r"\chbneedlines")


# ------------------------------------------------------------------ boxes
@pandoc
def test_two_items_of_a_check_stay_together_at_each_end():
    """The lines of a short item stay together. Only a long one in the middle, as item 3, may break."""
    items = "".join(f"{i}. Item {i}.{' Many more words.' * 30 * (i == 3)}\n" for i in range(1, 7))
    out = latex.pandoc_latex(f'::: {{.check .box title="Check" latex-env="chbcheck"}}\n{items}:::\n')
    marks = re.findall(r"\\chbline(?:skeep|sfree)|\\chbitem(?:keep|free)|Item \d", out)
    kept, free = r"\chblineskeep", r"\chblinesfree"
    assert marks == [kept, "Item 1", r"\chbitemkeep", kept, "Item 2", r"\chbitemfree", free, "Item 3",
                     kept, "Item 4", kept, "Item 5", r"\chbitemkeep", kept, "Item 6"]


@pandoc
def test_the_start_of_a_lab_is_measured_up_to_its_safety_box():
    lab = ('::: {.lab .box title="Lab" latex-env="chblab"}\nOpen.\n\n%s\n\nRest.\n:::\n')
    safety = '::: {.safety latex-env="chbsafety"}\nGlasses.\n:::'
    out = latex.pandoc_latex(lab % safety)
    trial = out[out.index(r"\begin{chbmeasure}"):out.index(r"\end{chbmeasure}")]
    assert "Open." in trial and "Glasses." in trial and "Rest." not in trial
    assert out.count("Glasses.") == 2 and "chbmeasure" not in latex.pandoc_latex(lab % "No danger.")


# ------------------------------------------------------------------ pages
HEAD = "\\documentclass[10pt,twoside,openany]{book}\n"
YOUNG = "\\documentclass[14pt,twoside,openany]{extbook}\n"      # a volume of the level elementary


def top(head: str = HEAD) -> str:
    return (head + "\\RequirePackage{xcolor}\n\\definecolor{chbaccent}{HTML}{0F766E}\n\\usepackage{chemistry3}\n"
            + ("\\usepackage{chemistry3-child}\n" if head == YOUNG else "") + "\\begin{document}\n")


def pages(tmp_path, body: str, head: str = HEAD) -> list[str]:
    for f in ("chemistry3.sty", "chemistry3-child.sty"):
        shutil.copy(asset("tex", f), tmp_path)
    (tmp_path / "chbcode.tex").write_text(codestyle.latex(), encoding="utf-8")
    (tmp_path / "t.tex").write_text(top(head) + body + "\n\\end{document}\n", encoding="utf-8")
    r = subprocess.run(["tectonic", "-X", "compile", "--keep-logs", "t.tex"], cwd=tmp_path, capture_output=True,
                       text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    log = (tmp_path / "t.log").read_text(encoding="utf-8", errors="replace")
    assert "Overfull \\vbox" not in log and "another form" not in log
    return subprocess.run(["pdftotext", "-layout", "t.pdf", "-"], cwd=tmp_path, capture_output=True,
                          text=True).stdout.split("\f")


def on(book: list[str], words: str) -> int:
    return next(i for i, p in enumerate(book) if words in p)


def figure(n: int) -> str:                      # a missing file prints a box of 1.2 in with its name
    return f"\\chbfig{{none{n}.pdf}}{{{n}}}{{Caption{n}.}}{{fig:x{n}}}\n\n"


@tex
def test_the_text_goes_on_under_a_figure_that_does_not_fit(tmp_path):
    book = pages(tmp_path, "Top.\\par\\vspace*{480pt}\n" + figure(1) + "After the first.\n\n" + figure(2)
                 + "After the second.\n\n\\chbsection{1}{Next section}{s}\nIts text.\n")
    assert on(book, "After the first") == on(book, "After the second") == on(book, "Top.") == 0
    assert on(book, "Caption1.") == on(book, "Caption2.") == 1
    assert book[1].index("Caption1.") < book[1].index("Caption2.") < book[1].index("Next section")


@tex
def test_a_listing_does_not_run_over_the_foot_under_figures_that_waited(tmp_path):
    code = "```go\n" + "\n".join(f"line{i} := {i}" for i in range(25)) + "\n```\n"
    book = pages(tmp_path, "Top.\\par\\vspace*{480pt}\n" + "".join(map(figure, (1, 2, 3))) + "After.\n\n"
                 + latex.pandoc_latex(code) + "\nLast.\n")
    assert on(book, "Caption1.") == on(book, "Caption3.") < on(book, "line0 ") == on(book, "line24 ")


@tex
@pytest.mark.parametrize("n", [5, 60])
def test_a_table_under_a_figure_that_waited_keeps_the_foot_free(tmp_path, n):
    """longtable took the whole page as its room, and the text after the table ran over the foot."""
    book = pages(tmp_path, "Top.\\par\\vspace*{480pt}\n" + "".join(map(figure, (1, 2, 3))) + "After.\n\n"
                 + latex.pandoc_latex(rows(n)) + "\n" + "Many more words. " * 900)
    assert on(book, "Caption1.") == on(book, "Caption3.") == 1 and on(book, "r0 ") == (n == 5)
    assert [on(book, f"r{i} ") for i in range(n)] == sorted(on(book, f"r{i} ") for i in range(n))


@tex
def test_two_headings_do_not_stand_alone_at_the_foot(tmp_path):
    body = "".join(f"\\clearpage Top.\\par\\vspace*{{{gap}pt}}\n\\chbsection{{}}{{Notes{gap}}}{{a{gap}}}\n"
                   f"\\chbsubsection{{History{gap}}}{{b{gap}}}\n" + f"Text{gap} of it. " + "More words. " * 60 + "\n\n"
                   for gap in range(340, 500, 10))
    book = pages(tmp_path, body)
    for gap in range(340, 500, 10):
        assert on(book, f"Notes{gap}") == on(book, f"Text{gap}"), gap


@tex
def test_a_heading_after_an_example_under_a_heading_may_begin_a_page(tmp_path):
    """The example took the place of the state after a heading, which stayed on. After a figure further down there was
    then no page break, so a heading right after the figure ran over the foot of the page (E1 Chapter 8, 17.6 pt)."""
    gaps = range(340, 520, 5)
    body = "".join(f"\\clearpage\\chbsubsection{{Grams{gap}}}{{a{gap}}}\n\\begin{{chbrem}}\nExample{gap}.\n\n"
                   f"\\end{{chbrem}}\n\nAfter.\\par\\vspace*{{{gap}pt}}\n" + figure(gap) +
                   f"\\chbsubsection{{Builder{gap}}}{{b{gap}}}\nText{gap} of it. " + "More words. " * 60 + "\n\n"
                   for gap in gaps)
    book = pages(tmp_path, body)
    for gap in gaps:
        assert on(book, f"Builder{gap}") == on(book, f"Text{gap}"), gap
    moved = [on(book, f"Builder{gap}") - on(book, f"Example{gap}") for gap in gaps]
    assert moved[0] == 0 and moved[-1] == 1         # the gaps go over the place where the heading does not fit


def lab(c: int, n: int, gap: int, first: str = "Open.\n\n") -> str:
    """A lab under `gap` pt of the page, with a safety box of n lines. Its words are C<c>L<line>x."""
    return (f"\\clearpage Top.\\par\\vspace*{{{gap}pt}}\n\\begin{{chblab}}{{Lab}}\n{first}"
            "\\begin{chbsafety}{Safety}\n"
            + "".join(f"C{c}L{i}x line.\\par\n" for i in range(n)) + "\\end{chbsafety}\n\nRest.\n\\end{chblab}\n\n")


def below(tmp_path, words: list[str]) -> list[str]:
    """The words that are not printed in the text area of a page of t.pdf."""
    out = subprocess.run(["pdftotext", "-bbox", "t.pdf", "-"], cwd=tmp_path, capture_output=True, text=True).stdout
    foot = float(re.search(r'<page width="[\d.]+" height="([\d.]+)"', out)[1]) - 0.95 * 72 + 4
    y = {w: float(at) for at, w in re.findall(r'yMax="([\d.-]+)">(C\d+L\d+x)<', out)}
    return [w for w in words if y.get(w, 9999) > foot]


@tex
@pytest.mark.parametrize("head", [HEAD, YOUNG])
def test_a_long_safety_box_in_a_lab_loses_no_line(tmp_path, head):
    """A box in a box has no page break: the last lines of a safety box higher than the page were not printed."""
    firsts = "Open.\n\n", "\\chbboxmeta{Home lab}\n"
    cases = [(n, gap, first) for n in (10, 28, 32, 36, 40, 48, 120) for gap in (0, 200, 400) for first in firsts]
    book = pages(tmp_path, "".join(lab(c, *x) for c, x in enumerate(cases)), head)
    assert len(book) > len(cases)
    lost = [cases[c] for c, n in enumerate(x[0] for x in cases) if below(tmp_path, [f"C{c}L{i}x" for i in range(n)])]
    assert lost == []
    log = (tmp_path / "t.log").read_text(encoding="utf-8", errors="replace")
    assert len(re.findall(r"^chbsafety ", log, re.M)) == len(cases) and latex.lost_lines(log) == ""


def tall(c: int, n: int, m: int) -> str:
    """A box with n lines, then a piece of m lines that cannot break, then 9 lines."""
    line = [f"C{c}L{i}x line" for i in range(n + m + 9)]
    return ("\\begin{chbpitfall}{Pit}\n" + "".join(x + ".\\par\n" for x in line[:n]) + "\\begin{minipage}{5cm}"
            + "\\\\\n".join(line[n:n + m]) + "\\end{minipage}\\par\n" + "".join(x + ".\\par\n" for x in line[n + m:])
            + "\\end{chbpitfall}\n")


@tex
def test_a_box_under_the_figures_that_waited_loses_no_line(tmp_path):
    """The figures go to the top of the next page. A box that moved to that page and has no room there moves on."""
    cases = [((), 200), ((300,), 360), ((420,), 160), ((420,), 320), ((250, 200), 320), ((250, 200), 480),
             ((400, 400), 0), ((400, 400), 280), ((400, 400), 480)]
    body = ""
    for c, (figs, gap) in enumerate(cases * 2):
        body += f"\\clearpage Top.\\par\\vspace*{{{gap}pt}}\n" + "".join(
            f"\\begin{{figure}}[!ht]\\rule{{1cm}}{{{h}pt}}\\end{{figure}}\n" for h in figs) + "Words.\\par\n"
        body += tall(c, 12, 22) if c < len(cases) else lab(c, 20, 0).split("\\vspace*{0pt}\n")[1]
    pages(tmp_path, body + "Words after the last box.")
    k = len(cases)
    lost = [cases[c % k] for c in range(2 * k)
            if below(tmp_path, [f"C{c}L{i}x" for i in range(43 if c < k else 20)])]
    assert lost == []
    assert latex.lost_lines((tmp_path / "t.log").read_text(encoding="utf-8", errors="replace")) == ""


@tex
def test_a_safety_box_over_the_foot_of_the_page_stops_the_build(tmp_path):
    """The box as it was before, in one piece: the check of the log finds it, and compile_pdf() fails."""
    body = lab(0, 20, 0) + lab(1, 60, 0).replace("{chbsafety}", "{chbsafetywhole}").replace(
        "\\end{chbsafetywhole}", "\\chbsafetyend\\end{chbsafetywhole}")
    shutil.copy(asset("tex", "chemistry3.sty"), tmp_path)
    (tmp_path / "chbcode.tex").write_text(codestyle.latex(), encoding="utf-8")
    (tmp_path / "main.tex").write_text(top() + body + "\n\\end{document}\n", encoding="utf-8")
    info = latex.compile_pdf(None, None, str(tmp_path), record=False)
    assert info["ok"] is False and info["error"].count("a safety box runs over the foot of page") == 1


@tex
def test_a_box_with_a_piece_higher_than_the_page_stops_the_build(tmp_path):
    pages(tmp_path, tall(0, 12, 60) + "\n\n" + tall(1, 12, 22))
    text = latex.lost_lines((tmp_path / "t.log").read_text(encoding="utf-8", errors="replace"))
    assert text.count("a box runs") == 1 and "over the foot of page" in text


@tex
def test_a_box_that_fits_when_its_space_shrinks_is_no_fault(tmp_path):
    """The space between the paragraphs of a full page shrinks. Then all lines are printed, and the build goes on."""
    body = ("\\clearpage Top.\\par\n\\begin{chbpitfall}{Pit}\nC0L0x line.\\par\\nobreak"
            "\\rule{1cm}{.6\\textheight}\\par\\nobreak\\vskip.4\\textheight minus.2\\textheight"
            "\\nobreak C0L1x line.\\par\n"
            + "".join(f"C0L{i}x line.\\par\n" for i in range(2, 9)) + "\\end{chbpitfall}\n")
    pages(tmp_path, body)
    assert below(tmp_path, [f"C0L{i}x" for i in range(9)]) == []
    assert latex.lost_lines((tmp_path / "t.log").read_text(encoding="utf-8", errors="replace")) == ""


def test_a_stray_sign_of_tikz_is_no_empty_box():
    assert latex.missing_letters("Missing character: There is no ; in font nullfont!\n") == []


# ------------------------------------------------------------------ books for young readers
def test_only_the_level_elementary_has_the_style_for_children(handbook):
    book = Book(handbook())
    vol = book.volumes[0]
    vol.level = "high"
    plain = latex.main_tex(book, vol, "0.1.0", "2026-12-14")
    assert plain.startswith("\\documentclass[10pt,twoside,openany]{book}\n") and "child" not in plain
    vol.level = "elementary"
    young = latex.main_tex(book, vol, "0.1.0", "2026-12-14")
    assert young.replace("[14pt,twoside,openany]{extbook}", "[10pt,twoside,openany]{book}").replace(
        "\\usepackage{chemistry3-child}\n", "").replace("Y1, elementary}", "Y1, high}") == plain
    vol.lang = "vi"
    assert "\\renewcommand\\chbchildspread{1.2}" in latex.main_tex(book, vol, "0.1.0", "2026-12-14")


@pandoc
def test_a_table_in_larger_type_has_fewer_letters_on_a_line():
    table = f"| n | words |\n|---|---|\n| Mendeleev | {LONG} |\n"
    assert widths(latex.pandoc_latex(table, line=latex.YOUNG_LINE))[0] > widths(latex.pandoc_latex(table))[0]


@tex
def test_in_a_book_for_children_a_figure_goes_with_the_words_before_it(tmp_path):
    body = "".join(f"\\clearpage Top.\\par\\vspace*{{{gap}pt}}\nMiddle.\n\nLook{gap} at it.\n\n"
                   + figure(gap) + f"After{gap}.\n\n\\begin{{chbexercise}}Task{gap}.\n\n" + figure(gap + 1)
                   + f"\\chbsolrefs{{Answer{gap}}}\\end{{chbexercise}}\n" for gap in range(200, 480, 20))
    book = pages(tmp_path, body, YOUNG)
    for gap in range(200, 480, 20):
        assert on(book, f"Look{gap} ") == on(book, f"Caption{gap}.") <= on(book, f"After{gap}."), gap
        assert on(book, f"Task{gap}.") == on(book, f"Caption{gap + 1}.") == on(book, f"Answer{gap}"), gap


@tex
def test_the_page_of_the_answer_stands_on_the_page_of_its_exercise(tmp_path):
    gaps = range(400, 540, 4)
    body = "".join(f"\\clearpage Top.\\par\\vspace*{{{gap}pt}}\nMiddle.\n\n"
                   f"Task{gap}, first line.\\\\Last{gap} line.\n\n"
                   f"\\chbsolrefs{{Answer{gap}}}\n" for gap in gaps)
    book = pages(tmp_path, body)
    assert [gap for gap in gaps if on(book, f"Last{gap} ") != on(book, f"Answer{gap}")] == []


@tex
def test_a_work_cited_that_begins_with_a_digit_keeps_it(tmp_path):
    titles = ["1911 Encyclopedia Britannica", "0.9 percent sodium chloride", "7 rules"]
    body = "\\begin{chbrefs}\n" + "\n\n".join(f"\\phantomsection\\label{{r{i}}}{t}. " + "word " * 40
                                              for i, t in enumerate(titles)) + "\n\\end{chbrefs}\n"
    text = pages(tmp_path, body)[0]
    assert [t for t in titles if t not in text] == []
    assert re.search(r"^ {2,}word", text, re.M)          # the lines after the first one stand further in
