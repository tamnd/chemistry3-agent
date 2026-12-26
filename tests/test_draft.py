"""Tests of chb build --draft: a quick PDF of a volume, or of one chapter alone with --chapter N.

    uv run pytest tests/test_draft.py
"""

from __future__ import annotations

import os

import pytest

from chb import bookstore, latex
from chb.__main__ import main
from chb.book import Book


@pytest.fixture
def drafts(monkeypatch):
    """Fake pandoc and tectonic: what prepare() and compile_pdf() get, by the name of the output folder."""
    from chb import fonts, tools
    got: dict = {}

    def prepare(book, v, md, outdir, version, date, log=None, draft=False):
        os.makedirs(outdir, exist_ok=True)
        got[os.path.basename(outdir)] = {"md": md, "draft": draft, "outdir": outdir}
        return {"pandoc_s": 0}, {}

    def compile_pdf(book, v, outdir, seed="", record=True):
        got[os.path.basename(outdir)].update(seed=seed, record=record)
        open(os.path.join(outdir, "main.pdf"), "w").write("pdf")
        return {"ok": True, "pages": 2}

    monkeypatch.setattr(latex, "prepare", prepare)
    monkeypatch.setattr(latex, "compile_pdf", compile_pdf)
    monkeypatch.setattr(tools, "need", lambda names, what="": None)       # no pandoc or tectonic runs
    monkeypatch.setattr(fonts, "ensure_fonts", lambda: None)
    return got


def test_a_draft_builds_one_chapter_with_no_front_matter(handbook, drafts, capsys):
    root = handbook()
    out = os.path.join(root, "out")
    assert main(["build", "--root", root, "--volume", "Y1", "--out", out, "--draft", "--chapter", "1"]) == 0
    got = drafts["Y1-draft-1"]
    assert got["md"].startswith("# Small numbers {") and 'num="1"' in got["md"].split("\n", 1)[0]
    assert "\n# " not in got["md"]                       # the chapter only: no solutions, no index
    assert got["draft"] is True and got["record"] is False
    assert got["outdir"] == os.path.join(out, "Y1-draft-1")
    assert got["seed"] == os.path.join(bookstore.root(), "aux", "Y1-draft-1")
    assert open(os.path.join(out, "Y1-draft-1.pdf")).read() == "pdf"
    assert not [d for d in os.listdir(bookstore.root()) if d != "aux"]      # nothing in the store of books
    assert "chapter 1 (draft)" in capsys.readouterr().err


def test_a_draft_of_all_the_volumes(handbook, drafts):
    """chb build --all --draft, as scripts/ci.sh of the handbook runs it: each volume whole, with no front matter."""
    root = handbook()
    out = os.path.join(root, "out")
    assert main(["build", "--root", root, "--out", out, "--all", "--draft"]) == 0
    assert sorted(drafts) == ["Y1-draft", "Y2-draft"]
    assert all(g["draft"] and not g["record"] for g in drafts.values())
    assert drafts["Y1-draft"]["seed"] == os.path.join(bookstore.root(), "aux", "Y1-draft")
    assert "\n# " in drafts["Y1-draft"]["md"]          # the whole volume: the chapter and the appendices
    assert sorted(f for f in os.listdir(out) if f.endswith(".pdf")) == ["Y1-draft.pdf", "Y2-draft.pdf"]


def test_a_draft_of_a_chapter_needs_one_volume_and_one_of_its_chapters(handbook, capsys):
    root = handbook()
    assert main(["build", "--root", root, "--draft", "--chapter", "1"]) == 2
    assert "give one volume" in capsys.readouterr().err
    assert main(["build", "--root", root, "--volume", "Y1", "--draft", "--chapter", "9"]) == 2
    assert "Y1 has no chapter 9; its chapters are 1" in capsys.readouterr().err


def test_the_main_file_of_a_draft_has_the_preamble_and_no_front_matter(handbook):
    book = Book(handbook())
    book.collect()
    v = book.volumes[0]
    full = latex.main_tex(book, v, "0.1.0", "2026-12-19")
    draft = latex.main_tex(book, v, "0.1.0", "2026-12-19", draft=True)
    for cmd in (r"\chbcover", r"\chbtitlepage", r"\chbcopyright", r"\tableofcontents"):
        assert cmd in full and cmd not in draft
    assert draft.split(r"\begin{document}")[0] == full.split(r"\begin{document}")[0]
    assert r"\input{body.tex}" in draft


LOG = r"""[1
] [2] [17] Overfull \hbox [3.5pt]
Missing character: There is no 𝛩 (U+1D6E9) in font [LibertinusSans-Regular.otf]
/OT:script=latn;language=dflt;!
[18]
Missing character: There is no 𝛩 (U+1D6E9) in font [LibertinusSans-Regular.otf]
/OT:script=latn;language=dflt;!
Missing character: There is no ⏛ in font cmr10!
"""


def test_the_letters_that_a_font_does_not_have():
    """The dimension of temperature was an empty box in five places of six volumes, and only main.log said so."""
    rows = latex.missing_letters(LOG)
    assert [(r["letter"], r["code"], r["font"], r["count"], r["after_page"]) for r in rows] == [
        ("𝛩", "U+1D6E9", "[LibertinusSans-Regular.otf]/OT", 2, "17"), ("⏛", "", "cmr10", 1, "18")]
    assert "2 times, the first after page 17" in latex.missing_text(rows)
    assert latex.missing_letters("[1] [2]\n") == []


def test_the_dimension_of_temperature_is_a_letter_of_the_font():
    from chb import dims, quantities
    tex = quantities.dim_tex(dims.parse_dim("L^2 Theta^-1"))
    assert latex.brace_scripts(tex) == r"\mathsf{L}^{2}\,\mathsf{Θ}^{-1}"
    assert latex.brace_scripts(r"\mathsf{\Theta x}\Theta") == r"\mathsf{\Theta x}\Theta"


def test_a_broken_letter_stops_a_release_and_a_page_of_the_pdf_only_warns(capsys):
    from chb.__main__ import empty_boxes
    info = {"ok": True, "broken_letters": ["dời nh\ufffd"], "broken_pages": [6]}
    empty_boxes(info, "0.1.0")
    assert info["ok"] is False and "a letter is broken in the text: dời nh" in info["error"]
    assert "on page 6" in capsys.readouterr().err
    info = {"ok": True, "broken_pages": [6]}
    empty_boxes(info, "0.1.0")
    assert info["ok"] is True


def test_an_empty_box_is_a_fault_of_a_draft_and_a_release(handbook, drafts, monkeypatch, capsys):
    def compile_pdf(book, v, outdir, seed="", record=True):
        open(os.path.join(outdir, "main.pdf"), "w").write("pdf")
        return {"ok": True, "missing_letters": latex.missing_letters(LOG)}

    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)     # there the warning has the form ::warning::
    monkeypatch.setattr(latex, "compile_pdf", compile_pdf)
    root = handbook()
    run = ["build", "--root", root, "--volume", "Y1", "--formats", "pdf", "--out", os.path.join(root, "out")]
    assert main([*run, "--draft"]) == 1
    assert "has no ⏛" in capsys.readouterr().err
    assert main([*run, "--version", "0.1.0"]) == 1
    assert main([*run, "--version", "draft-2026-12-23"]) == 0
    assert "warning: the font cmr10 has no ⏛" in capsys.readouterr().err
    assert main([*run, "--version", "0.1.0"]) == 1          # the draft is not in the store
