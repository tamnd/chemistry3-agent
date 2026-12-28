"""`chb check --changed-since BASE` (chb/onmain.py): a fault that main has too does not stop a pull request."""

from __future__ import annotations

import os
import shutil
import subprocess

import pytest

from chb import check, onmain, redraw
from chb.__main__ import main
from chb.diag import Diag, Diags

pytestmark = pytest.mark.skipif(not shutil.which("git"), reason="git is not installed")
DOTS, ROWS = "figs/Y1/y1-dots.py", "figs/Y2/y2-rows.py"


def git(root, *a):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                   capture_output=True)


def commit(root):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "one")


def add(root, rel, text):
    os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
    with open(os.path.join(root, rel), "a", encoding="utf-8") as f:
        f.write(text)


@pytest.fixture
def pull(handbook, capsys, monkeypatch):
    """pull(base, change): the exit code and the lines of the check of a pull request, `change` on a main with
    `base`. Both take the root of the handbook."""
    monkeypatch.setattr(redraw, "_USED", 0.0)       # the seconds of the tests before

    def run(base, change, *options):
        root = handbook()
        shutil.rmtree(os.path.join(root, ".git"), ignore_errors=True)      # of the call before
        git(root, "init", "-q", "-b", "main")
        base(root)
        commit(root)
        git(root, "switch", "-q", "-c", "work")
        change(root)
        commit(root)
        capsys.readouterr()
        code = main(["check", "--root", root, "--changed-since", "main", *options])
        got = capsys.readouterr()
        left = subprocess.run(["git", "-C", root, "worktree", "list"], capture_output=True, text=True).stdout
        assert len(left.splitlines()) == 1         # the folder of main is gone
        return code, got.out, got.err
    return run


def nothing(root):
    pass


def old_dots(root):
    add(root, DOTS, "# a change\n")


def text_of_y2(root):
    add(root, "content/Y2-adding/01-sums/notes.md", "\nThe sign for minus is as old.\n")


def test_a_stale_picture_of_another_volume_does_not_stop_the_pull_request(pull):
    code, out, err = pull(old_dots, text_of_y2)
    assert code == 0, out + err
    assert f"{DOTS}:1:1: F003 fault already on main: " in out          # it is printed
    assert "0 faults" in err and "1 fault already on main" in err
    code, out, _ = pull(nothing, text_of_y2)
    assert code == 0 and "on main" not in out


def test_the_form_of_github(pull):
    code, out, _ = pull(old_dots, text_of_y2, "--format", "github")
    assert code == 0 and "::error" not in out
    assert f"::warning file={DOTS},line=1,col=1,title=F003 already on main::" in out


def test_a_stale_picture_of_the_own_volume_stops_it(pull):
    code, out, _ = pull(nothing, lambda r: add(r, ROWS, "# a change\n"))
    assert code == 1 and f"{ROWS}:1:1: F003 fault: " in out
    # also when it is on main, because the pull request works on the volume
    code, out, _ = pull(lambda r: add(r, ROWS, "# a change\n"), text_of_y2)
    assert code == 1 and f"{ROWS}:1:1: F003 fault: " in out


def test_a_removed_label_with_a_reference_from_another_volume_stops_it(pull):
    def change(root):
        p = os.path.join(root, "content/Y1-counting/01-small-numbers/01-sets.md")
        s = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write(s.replace("thm:three", "thm:four"))
        p = os.path.join(root, "content/Y1-counting/01-small-numbers/02-pairs.md")
        s = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write(s.replace("thm:three", "thm:four"))
    code, out, _ = pull(nothing, change)
    assert code == 1
    assert [x for x in out.splitlines() if x.startswith("content/Y2-adding/01-sums/01-two-sets.md")
            and "R002 fault: " in x], out


def test_a_changed_shared_file_stops_it(pull):
    """A data file that a program of another volume reads: main has no fault, so the fault is of the change."""
    def base(root):
        from conftest import pictures
        add(root, "data/common/dots.csv", "1\n")
        add(root, DOTS, 'FILE = "data/common/dots.csv"\n')
        pictures(root)
    code, out, _ = pull(base, lambda r: add(r, "data/common/dots.csv", "2\n"))
    assert code == 1 and f"{DOTS}:1:1: F003 fault: " in out
    # the same picture was old on main before: the pull request did not make the fault
    code, out, _ = pull(lambda r: (base(r), old_dots(r)), lambda r: add(r, "data/common/dots.csv", "2\n"))
    assert code == 0 and f"{DOTS}:1:1: F003 fault already on main: " in out


def test_a_new_edition_counts_each_fault(pull):
    code, out, _ = pull(old_dots, lambda r: add(r, "EDITION", "python: \"3.14\"\n"))
    assert code == 1 and f"{DOTS}:1:1: F003 fault: " in out


def test_an_old_picture_is_one_fault_whatever_its_new_drawing_says():
    """The check of main runs in a process of its own. When one of the two checks has no seconds left for drawings, its
    message ends in another way, and the old fault of main counted as a new one."""
    def fault(end: str) -> Diag:
        found = redraw.Found("figs/P2/a.svg", {}, {}, **end)
        diags = Diags()
        check._old_picture(diags, "content/P2-x/a.md", 3, "the picture is older than its program", found, "P2")
        return diags[0]

    one, two, three = (fault(e) for e in ({"other": "a label is red"}, {"unknown": "the 60 seconds are over"},
                                          {"unknown": "no file /tmp/chb-x1/a.svg"}))
    assert len({one.msg, two.msg, three.msg}) == 3
    assert onmain._key(one, "/r") == onmain._key(two, "/r") == onmain._key(three, "/r")
    assert onmain._key(one, "/r")[2].endswith("older than its program")


def test_an_unknown_base_is_an_error(handbook):
    root = handbook()
    git(root, "init", "-q")
    commit(root)
    with pytest.raises(SystemExit, match="--changed-since nowhere"):
        main(["check", "--root", root, "--changed-since", "nowhere"])


def test_the_volume_of_a_file():
    from chb.onmain import volume_of
    codes = {"P1", "P2"}
    assert volume_of("content/P1-matter/01-atoms/index.md", codes) == "P1"
    assert volume_of("i18n/vi/P2-reactions/01-a/notes.md", codes) == "P2"
    assert volume_of("i18n/vi/figs/P1/x.yaml", codes) == volume_of("data/P1/x.csv", codes) == "P1"
    assert volume_of("refs/p1.yaml", codes) == volume_of("figs/P9/x.py", codes) == volume_of("P1", codes) == ""
