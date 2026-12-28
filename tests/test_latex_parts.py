"""Tests of pandoc on the parts of a volume: the parts join to the LaTeX of one run on the whole volume, and the
store of the parts runs pandoc only for a part that changed.

    uv run pytest tests/test_latex_parts.py
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess

import pytest

from chb import codestyle, latex
from chb.paths import asset

VOLUME = """# Preface {#sec:preface}

Words before the chapters, with $x_i$ and a list:

1. one
2. two

# Motion {#ch:motion num="1"}

::: {.theorem latex-env="chbtheorem"}
A box with a heading of level 1 inside it, which is no cut:

# Inside {#sec:inside}
:::

```python
# a comment that looks like a heading
x = 1
```

~~~
# again
~~~

## Speed {#sec:speed num="1.1"}

Text with a note.^[A note in the chapter.]

| a | b |
|---|---|
| 1 | 2 |

# Forces {#ch:forces num="2"}

Text of chapter 2, *in italic*, with `code` and a [link](#sec:speed).
"""


RUN = subprocess.run          # the tests below count the runs of subprocess.run in chb.latex


def whole(md: str) -> str:
    """The LaTeX of one run of pandoc on all of `md`, as phb 0.1.0 made it."""
    cmd = ["pandoc", *latex.PANDOC_LATEX, "--lua-filter", asset("filters", "chb.lua"),
           "--syntax-highlighting=" + codestyle.theme()]
    return RUN(cmd, input=md, capture_output=True, text=True, check=True).stdout


def test_the_parts_join_to_the_volume():
    parts = latex.chapter_parts(VOLUME)
    assert "".join(parts) == VOLUME
    assert [p.split("\n", 1)[0] for p in parts] == ["# Preface {#sec:preface}", '# Motion {#ch:motion num="1"}',
                                                    '# Forces {#ch:forces num="2"}']
    assert latex.chapter_parts("") == [] and latex.chapter_parts("text\n") == ["text\n"]


@pytest.mark.parametrize("extra", ["\n[home]: https://chemistry3.tamnd.com\n", "\nA note.[^n]\n\n[^n]: The note.\n",
                                   "\n(@) An example.\n", "\nSee [Forces].\n", "\nSee [forces][].\n",
                                   "\nSee [the next chapter][Forces].\n", "\nSee [FORCES]\n"])
def test_what_pandoc_reads_across_the_volume_keeps_it_whole(extra):
    assert latex.chapter_parts(VOLUME + extra) == [VOLUME + extra]


@pytest.mark.parametrize("extra", ["\nSee [Forces](#ch:forces).\n", "\nSee [Forces]{.smallcaps}.\n"])
def test_a_link_with_its_target_does_not_keep_the_volume_whole(extra):
    assert len(latex.chapter_parts(VOLUME + extra)) == 3


@pytest.mark.skipif(not shutil.which("pandoc"), reason="needs pandoc")
def test_the_latex_of_the_parts_is_the_latex_of_the_volume(monkeypatch):
    """The same bytes as one run on the whole volume, from the store too; the store runs pandoc for a changed part
    only."""
    runs: list[str] = []

    def count(cmd, **k):
        if "pandoc" in cmd and "input" in k:          # not pandoc --version
            runs.append(k.get("input", "").split("\n", 1)[0])
        return RUN(cmd, **k)

    monkeypatch.setattr(latex.subprocess, "run", count)
    want = whole(VOLUME)
    assert latex.pandoc_latex(VOLUME) == want
    assert sorted(runs) == sorted(p.split("\n", 1)[0] for p in latex.chapter_parts(VOLUME))
    runs.clear()
    assert latex.pandoc_latex(VOLUME) == want and runs == []                # all from the store
    changed = VOLUME.replace("Text of chapter 2", "The text of chapter 2")
    assert latex.pandoc_latex(changed) == whole(changed)
    assert runs == ['# Forces {#ch:forces num="2"}']
    assert latex.pandoc_latex("") == whole("")


@pytest.mark.skipif(not shutil.which("pandoc"), reason="needs pandoc")
def test_the_warnings_of_pandoc_come_from_the_store_too(monkeypatch):
    md = "# One {#a}\n\nText.\n\n# Two {#b}\n\n## Twice {#c}\n\n## Twice again {#c}\n"
    want = whole(md)
    first: list[str] = []
    assert latex.pandoc_latex(md, first) == want
    assert first and "Duplicate identifier" in first[0]
    again: list[str] = []
    monkeypatch.setattr(latex.subprocess, "run", lambda *a, **k: pytest.fail("pandoc ran"))
    assert latex.pandoc_latex(md, again) == want and again == first


TABLE = "| a | b |\n|---|--:|\n| 1 | $x$ |\n"


@pytest.mark.skipif(not shutil.which("pandoc"), reason="needs pandoc")
@pytest.mark.parametrize("div", ['{.lab .box title="A lab" latex-env="chblab"}', '{.proof latex-env="chbproof"}',
                                 '{.stmt .law latex-env="chblaw"}', '{.stmt .reaction latex-env="chbreaction"}'])
def test_a_table_in_a_box_is_a_tabular_with_its_last_rule(div):
    """A longtable in a breakable tcolorbox lost its last rule, and the page ended after it."""
    out = whole(f"::: {div}\n{TABLE}:::\n")
    assert "longtable" not in out and "\\endhead" not in out and "\\endlastfoot" not in out
    assert "\\begin{tabular}{@{}lr@{}}\n\\toprule" in out
    assert "1 & \\(x\\) \\\\\n\\bottomrule\n\\end{tabular}\n\\end{center}" in out


@pytest.mark.skipif(not shutil.which("pandoc"), reason="needs pandoc")
def test_which_tables_stay_a_longtable():
    box = '::: {.lab .box title="A lab" latex-env="chblab"}\n%s:::\n'
    assert "\\begin{longtable}" in whole(TABLE)                                        # not in a box
    assert "\\begin{longtable}" in whole('::: {.stmt latex-env="chbthm"}\n' + TABLE + ":::\n")
    assert "\\begin{longtable}" in whole(box % (TABLE + "| 2 | 3 |\n" * 30))            # it can need two pages
    assert "\\begin{longtable}" in whole(box % TABLE.replace("1", "1^[A note.]"))       # a tabular prints no note
    wide = whole(box % ("| a | b |\n|----|----|\n| " + "word " * 20 + "| " + "word " * 20 + "|\n\nTable: The words\n"))
    assert "\\begin{tabular}{@{}\n  >{\\raggedright" in wide and "{The words\\par}" in wide


@pytest.mark.skipif(not all(shutil.which(t) for t in ("pandoc", "tectonic", "pdftotext")),
                    reason="needs pandoc, tectonic and poppler")
@pytest.mark.parametrize("gap", [500, 510])
def test_the_lines_under_the_title_of_a_box_stay_with_its_text(gap, tmp_path):
    """The page ended after the kit of a lab: the title and one grey line stood alone at its foot."""
    shutil.copy(asset("tex", "chemistry3.sty"), tmp_path)
    (tmp_path / "chbcode.tex").write_text(codestyle.latex(), encoding="utf-8")
    (tmp_path / "t.tex").write_text("\\documentclass[10pt,twoside,openany]{book}\n\\RequirePackage{xcolor}\n"
                                    "\\definecolor{chbaccent}{HTML}{0F766E}\n\\usepackage{chemistry3}\n\\begin{document}\n"
                                    f"\\noindent Top.\\par\\vspace*{{{gap}pt}}\n"
                                    "\\begin{chblab}{Lab}\n\\chbboxmeta{Kit}\n\n\\chbboxmeta{Materials}\n\n"
                                    + "Words of the lab. " * 60 + "\n\\end{chblab}\n\\end{document}\n",
                                    encoding="utf-8")
    r = RUN(["tectonic", "t.tex"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    pages = RUN(["pdftotext", "-layout", "t.pdf", "-"], cwd=tmp_path, capture_output=True, text=True).stdout.split("\f")
    kit = next(p for p in pages if "Kit" in p)
    assert "Materials" in kit and "Words of the lab" in kit


@pytest.mark.skipif(not all(shutil.which(t) for t in ("tectonic", "pdftotext")), reason="needs tectonic and poppler")
def test_a_picture_and_its_caption_are_on_one_page(tmp_path):
    """The page ended after the picture, and the caption stood at the top of the next one (#44)."""
    shutil.copy(asset("tex", "chemistry3.sty"), tmp_path)
    (tmp_path / "chbcode.tex").write_text(codestyle.latex(), encoding="utf-8")
    gaps = range(400, 500, 4)                       # one of them ends the page between the picture and its caption
    body = "".join(f"\\clearpage\\noindent Top.\\par\\vspace*{{{g}pt}}\n"
                   f"\\chbfig{{none{g}.pdf}}{{{g}}}{{Caption{g} starts. {'Many more words. ' * 12}}}{{fig:x{g}}}\n\n"
                   for g in gaps)                   # a missing file prints a box with its name
    (tmp_path / "t.tex").write_text("\\documentclass[10pt,twoside,openany]{book}\n\\RequirePackage{xcolor}\n"
                                    "\\definecolor{chbaccent}{HTML}{0F766E}\n\\usepackage{chemistry3}\n"
                                    "\\begin{document}\n" + body + "\\end{document}\n", encoding="utf-8")
    r = RUN(["tectonic", "t.tex"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    pages = RUN(["pdftotext", "-layout", "t.pdf", "-"], cwd=tmp_path, capture_output=True, text=True).stdout.split("\f")
    for g in gaps:
        page = next(p for p in pages if f"none{g}.pdf" in p)
        assert f"Caption{g} starts" in page, g


def test_the_runs_at_once_follow_chb_pandoc_jobs(monkeypatch):
    monkeypatch.delenv("CHB_PANDOC_JOBS", raising=False)
    monkeypatch.delenv("CHB_JOBS", raising=False)
    assert latex.pandoc_jobs() == max(1, os.cpu_count() or 1)
    monkeypatch.setenv("CHB_JOBS", "3")
    assert latex.pandoc_jobs() == 3
    monkeypatch.setenv("CHB_PANDOC_JOBS", "2")
    assert latex.pandoc_jobs() == 2


VI = ["Hydrogen dời nhà", "Trà", "à", "Nước và", "chỗ ở", "số lẻ", "Đã xảy ra"]


@pytest.mark.skipif(not shutil.which("pandoc"), reason="needs pandoc")
@pytest.mark.parametrize("locale", ["en_US.UTF-8", "C.UTF-8", "C"])
def test_a_heading_keeps_the_last_byte_of_its_last_letter(locale, monkeypatch):
    """On macOS with a UTF-8 locale %s of Lua takes the byte A0 for a space, and "nhà" lost half of its last letter."""
    monkeypatch.setenv("LC_ALL", locale)
    md = "".join(f"## {t} {{#sec:h{i}}}\n\nText.\n\n::: {{.lab .box title=\"{t}\" latex-env=\"chblab\"}}\nx\n:::\n\n"
                 for i, t in enumerate(VI))
    out = whole(md)
    assert latex.broken_words(out) == [] and all(out.count(t) >= 2 for t in VI)
    page = RUN(["pandoc", "-f", "markdown-auto_identifiers-raw_tex", "-t", "html5", "--lua-filter",
                asset("filters", "site.lua")], input=md, capture_output=True, text=True, check=True).stdout
    assert latex.broken_words(page) == [] and all(page.count(t) >= 1 for t in VI)


def test_a_filter_has_no_class_of_letters_or_spaces():
    """%s, %a, %w and their like depend on the locale; a pattern on text names its signs. %d is the same everywhere."""
    for name in ("chb.lua", "site.lua", "blocks.lua"):
        for n, line in enumerate(open(asset("filters", name), encoding="utf-8"), 1):
            code = line.split("--")[0].replace("tostring(given):gsub(\"%s\"", "").replace("chbs%a*ection", "")
            assert not re.search(r"%[acglpsuwxACGLPSUWX]", code), f"{name}:{n}: {line}"


def test_a_broken_letter_is_found():
    assert latex.broken_words("Hydrogen dời nh\ufffd\n") == ["Hydrogen dời nh\ufffd"]
    assert latex.broken_words("Hydrogen dời nhà") == []
    assert latex.broken_words("the sign \ufffd", source="the sign `\ufffd`") == []         # the page shows it


def test_a_letter_in_code_that_the_font_for_code_does_not_have():
    """The Vietnamese PDF of a volume stopped at the letter ố between backticks."""
    if not latex.cmap("DejaVuSans.ttf"):
        pytest.skip("the fonts of tectonic are not here")
    before, after = r"chữ \texttt{số ê\}ẻ} trong số", r"chữ \texttt{s\chbfb{H}{ố} ê\}\chbfb{H}{ẻ}} trong số"
    assert latex.code_letters(before) == after
    block = "\\begin{Highlighting}[]\n\\CommentTok{\\# tấm}\n\\end{Highlighting} tấm"
    assert latex.code_letters(block) == block.replace("tấm}", r"t\chbfb{H}{ấ}m}")
    assert latex.code_letters(r"\texttt{\chbfb{A}{⌊}}") == r"\texttt{\chbfb{A}{⌊}}"
