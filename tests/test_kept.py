"""chb/kept.py: the results that the checks keep, and the limit of ~/.cache/chb.

    uv run pytest tests/test_kept.py
"""

from __future__ import annotations

import os
import time

import pytest

from chb import check, figs, interactive, kept
from chb.diag import Diags


def test_read_and_write(monkeypatch):
    assert kept.read("x", "abcd") is None
    kept.write("x", "abcd", {"a": 1})
    assert kept.read("x", "abcd") == {"a": 1}
    monkeypatch.setenv("CHB_NO_CHECK_CACHE", "1")
    assert kept.read("x", "abcd") is None
    kept.write("x", "ef", 1)
    monkeypatch.delenv("CHB_NO_CHECK_CACHE")
    assert kept.read("x", "ef") is None
    with open(os.path.join(check.check_store(), "x", "ab", "abcd.json"), "w") as f:
        f.write('{"a":')        # a file that was cut off counts as no result
    assert kept.read("x", "abcd") is None


def put(path, size: int, age: float):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"x" * size)
    t = time.time() - age
    os.utime(path, (t, t))


def test_the_limit(tmp_path, monkeypatch):
    base = tmp_path / "chb"
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setenv("CHB_CACHE_MB", "2.5")
    big = 1_000_000
    for name, age in (("aa/old", 9000), ("bb/new", 5000)):
        put(base / "figs" / name / "fig.pdf", big, 99999)       # the time of the folder counts, not of the file
        os.utime(base / "figs" / name, (time.time() - age,) * 2)
    put(base / "check" / "cc" / "ccc.json", big, 8000)
    put(base / "tex" / "dd" / "ddd.tex", big, 6000)
    put(base / "tex" / "dd" / "ddd.log", 10, 99999)             # the pair counts as its newer file
    put(base / "books" / "k" / "main.pdf", big, 99999)
    assert kept.trim() >= 2 * big
    assert not (base / "figs/aa/old").exists() and not (base / "check/cc/ccc.json").exists()
    assert (base / "figs/bb/new/fig.pdf").exists() and (base / "tex/dd/ddd.log").exists()
    assert (base / "books/k/main.pdf").exists()                 # they have a rule of their own
    monkeypatch.setenv("CHB_CACHE_MB", "0.1")
    assert kept.trim() == 0                                     # not again in the same half hour
    os.utime(base / "tex/dd/ddd.tex")
    assert kept.trim(now=True) >= big
    assert (base / "tex/dd/ddd.tex").exists() and not (base / "figs/bb/new").exists()   # in use a moment ago
    monkeypatch.setenv("CHB_CACHE_MB", "0")
    assert kept.trim(now=True) == 0


def test_an_entry_that_lost_its_files_is_filled_again(tmp_path):
    """A clean-up that deletes files left 25,000 empty folders, and chb took each for a stored drawing."""
    key = "ab" + "0" * 62
    base = str(tmp_path / "y1-a")
    put(base + ".pdf", 10, 0)
    d = os.path.join(figs.store_dir(), "ab", key)
    os.makedirs(d)
    with open(os.path.join(d, "alt.txt"), "w") as f:
        f.write("old")
    assert not figs.from_store(base, key)
    figs.to_store(base, key)
    assert sorted(os.listdir(d)) == ["fig.pdf"]
    os.remove(base + ".pdf")
    assert figs.from_store(base, key) and os.path.exists(base + ".pdf")


GOOD = 'inputs:\n  - {key: a, min: 0, max: 9, step: 1, start: 3}\nchecks:\n  - {in: {a: 3}, out: {x: 6}}\n'
JS = ('chbFigure("good", {view: "0 0 1 1", model: function (v) { return {x: v.a * 2}; }, '
      'draw: function () { return ""; }});\n')


@pytest.mark.skipif(interactive.shutil.which("node") is None, reason="needs Node")
def test_the_checks_of_the_models_are_kept(handbook, monkeypatch):
    root = handbook({"interactive/good/figure.yaml": GOOD, "interactive/good/figure.js": JS})

    class Book:
        pass
    Book.root = root
    runs = []
    real = interactive.check_models
    monkeypatch.setattr(interactive, "check_models", lambda figs: runs.append(sorted(figs)) or real(figs))

    def moving() -> list[str]:
        out = Diags()
        check._moving(Book, out)
        return [d.msg for d in out]
    assert moving() == moving() == [] and runs == [["good"]]
    path = os.path.join(root, "interactive/good/figure.js")
    with open(path, "w") as f:
        f.write(JS.replace("* 2", "* 3"))
    for _ in range(2):          # a fault is never kept: the model runs at each check
        assert moving() == ["good: check 1: x is 9, not 6"]
    assert len(runs) == 3
    with open(path, "w") as f:
        f.write(JS)
    assert moving() == [] and len(runs) == 3
    monkeypatch.setattr(interactive.shutil, "which", lambda *a, **k: None)
    assert check._models_key(root, {}) == ""       # no Node: nothing is kept


def test_the_key_of_the_models(handbook):
    root = handbook({"interactive/good/figure.yaml": GOOD, "interactive/good/figure.js": JS})
    if interactive.shutil.which("node") is None:
        pytest.skip("needs Node")
    one = check._models_key(root, {})
    with open(os.path.join(root, "interactive/good/part.js"), "w") as f:
        f.write("1")
    two = check._models_key(root, {})
    assert len({one, two, ""}) == 3
