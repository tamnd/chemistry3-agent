"""Dark mode leaves a figure alone when its colours are those of the things (docs/figures.md)."""

import os
import shutil

import pytest
from test_reader import LAYOUT, ROOT, page

from chb import figs
from chb.__main__ import main

PROGRAM = """from chb.figlib import figure
{line}

@figure("z0-glass", kind="{kind}", alt="A glass.")
def glass(c):
    pass
"""


@pytest.mark.parametrize("kind, line, real", [
    ("apparatus", "", True),
    ("photograph", "", True),
    ("three-views", "", True),
    ("particles", "", True),
    ("graph", "", False),
    ("graph", 'COLOURS = "real"', True),
    ("apparatus", 'COLOURS = "drawn"', False),
    ("graph", '# COLOURS = "real"', False),
])
def test_the_program_says_if_its_colours_are_real(tmp_path, kind, line, real):
    path = tmp_path / "z0-glass.py"
    path.write_text(PROGRAM.format(kind=kind, line=line))
    assert [p.real for p in figs.scan(str(path), "Z0")] == [real]


@pytest.mark.skipif(not shutil.which("pandoc"), reason="needs pandoc")
def test_the_reader_marks_a_figure_with_real_colours(tmp_path):
    from PIL import Image
    root = str(tmp_path / "handbook")
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns("build", ".cache"))
    folder = os.path.join(root, "figs", "Z0")
    for f in os.listdir(folder):
        if f.startswith("z0-pairs.") and not f.endswith((".py", ".yaml")):
            os.remove(os.path.join(folder, f))
    program = os.path.join(folder, "z0-pairs.py")
    with open(program, "a", encoding="utf-8") as f:
        f.write('\n\nCOLOURS = "real"\n')
    Image.new("RGB", (60, 30), (30, 30, 90)).save(os.path.join(folder, "z0-pairs.png"), dpi=(300, 300))
    s = tmp_path / "site"
    (s / "shell" / "layout").mkdir(parents=True)
    (s / "shell" / "layout" / "page.html").write_text(LAYOUT)
    assert main(["site", "pages", "--site", str(s), "--root", root, "--downloads", "no", "--lang", "en"]) == 0
    p = page(s / "site" / "read", "z0/parity")
    assert p.count('data-colours="real"') == p.count('data-fig="z0-pairs"') >= 1
