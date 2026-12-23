"""`chb check --merged BASE` (chb/merged.py): what a branch and main break together, before the merge."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import tempfile

import pytest

from chb.__main__ import main

pytestmark = pytest.mark.skipif(not shutil.which("git"), reason="git is not installed")
ONE, TWO = "content/Y1-counting/01-small-numbers/02-pairs.md", "content/Y2-adding/01-sums/notes.md"
SAME = "\n::: example ex:same\nTwo hands make a pair.\n:::\n"


def git(root, *a):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                          capture_output=True, text=True).stdout


def add(rel, text):
    def change(root):
        with open(os.path.join(root, rel), "a", encoding="utf-8") as f:
            f.write(text)
    return change


@pytest.fixture
def clash(handbook, capsys):
    """clash(theirs, mine, base): the exit code and the output, with `theirs` on main and `mine` on the branch."""
    def run(theirs, mine, base=lambda root: None):
        root = handbook()
        shutil.rmtree(os.path.join(root, ".git"), ignore_errors=True)
        git(root, "init", "-q", "-b", "main")
        base(root)
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "one")
        for branch, change in (("work", mine), ("main", theirs)):
            git(root, "switch", "-q", *(["-c"] if branch == "work" else []), branch)
            change(root)
            git(root, "add", "-A")
            git(root, "commit", "-q", "--allow-empty", "-m", branch)
        git(root, "switch", "-q", "work")
        head = git(root, "rev-parse", "HEAD")
        capsys.readouterr()
        try:
            code = main(["check", "--root", root, "--merged", "main"])
        finally:
            assert git(root, "rev-parse", "HEAD") == head and git(root, "status", "--porcelain") == ""
        got = capsys.readouterr()
        return code, got.out, got.err
    return run


def test_two_equal_labels_of_two_branches(clash):
    code, out, err = clash(add(TWO, SAME), add(ONE, SAME))
    assert code == 1 and "R001 fault: the label ex:same is defined twice" in out and err.startswith("1 faults")
    code, out, _ = clash(add(TWO, SAME), add(ONE, SAME.replace("same", "other")))
    assert code == 0 and out == ""


def test_a_label_that_goes_away_while_main_uses_it(clash):
    def rename(root):
        p = os.path.join(root, ONE)
        s = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write(s.replace("ex:shoes", "ex:socks"))
    code, out, _ = clash(add(TWO, "\nSee @ex:shoes for more.\n"), rename)
    assert code == 1 and f"{TWO}:" in out and "R002 fault" in out


def test_one_concept_with_two_homes(clash):
    new = "- id: heap\n  term: heap\n  home: Y1/01-small-numbers/02-pairs\n"
    code, out, _ = clash(add("concepts/Y.yaml", ""), add("concepts/Z.yaml", new), add("concepts/Y.yaml", new))
    assert code == 1 and "S003" in out and "defined twice" in out


def test_a_fault_of_main_does_not_stop(clash):
    def base(root):
        add(ONE, SAME)(root)
        add(TWO, SAME)(root)
    code, out, err = clash(lambda root: None, add(ONE, "\nOne more line.\n"), base)
    assert code == 0 and "R001 fault already on main" in out and "1 already there" in err


def test_a_fault_of_main_stays_one_when_its_line_numbers_move(clash):
    new = "- id: heap\n  term: heap\n  home: Y1/01-small-numbers/02-pairs\n"

    def base(root):
        add("concepts/Y.yaml", new)(root)
        add("concepts/Z.yaml", new)(root)

    def longer(root):
        p = os.path.join(root, "concepts/Y.yaml")
        s = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write("# One more line.\n" + s)
    code, out, _ = clash(lambda root: None, longer, base)
    assert code == 0 and "S003 fault already on main" in out


def test_a_new_clash_stops_also_when_main_has_a_fault(clash):
    def base(root):
        add(ONE, SAME)(root)
        add(TWO, SAME)(root)
    new = SAME.replace("same", "new")
    code, out, _ = clash(add(TWO, new), add(ONE, new), base)
    assert code == 1 and "R001 fault: the label ex:new" in out
    assert "R001 fault already on main: the label ex:same" in out


def test_the_folder_goes_away_after_a_kill(clash, tmp_path_factory, monkeypatch):
    here = tmp_path_factory.mktemp("folders")
    monkeypatch.setattr(tempfile, "tempdir", str(here))
    before = signal.getsignal(signal.SIGTERM)

    def kill(self):
        assert os.listdir(here)
        os.kill(os.getpid(), signal.SIGTERM)
    monkeypatch.setattr("chb.book.Book.collect", kill)
    with pytest.raises(SystemExit) as e:
        clash(add(TWO, SAME), add(ONE, SAME))
    assert e.value.code == 128 + signal.SIGTERM and os.listdir(here) == []
    assert signal.getsignal(signal.SIGTERM) == before


def test_a_conflict_names_the_file(clash):
    with pytest.raises(SystemExit) as e:
        clash(add(ONE, "\nTheir line.\n"), add(ONE, "\nMy line.\n"))
    assert "conflict in " + ONE in str(e.value)
