"""`chb check --merged BASE`: the clashes between a branch and BASE, seconds before the merge.

Two branches can each be right and clash together: both give a new figure the same label, both make a home for the same
concept, or one takes a label away that the other names. git merges them, because they change other files. This check
makes the merged tree in the store of git (`git merge-tree`), without a change of the branch or of its worktree, and
reads it in a folder of its own:

- the graph of the concepts and the first pass of the converter over the whole series, which has every label (R001);
- the second pass for the volumes that the branch or BASE changed since their last common commit, which has every
  reference.

It gives only the faults with a code R or C and S003 (the fields, and a concept with two homes), as the folder has no
pictures. A fault that BASE has without the branch is printed as already on main and does not stop. The folder has about
40 MB for the handbook, and it goes away also after a fault, Ctrl-C or a `kill` (not after `kill -9`). The check
does not take the place of `chb check`.
"""

from __future__ import annotations

import contextlib
import dataclasses
import os
import re
import signal
import subprocess
import tempfile
import threading

from .diag import FAULT, ON_MAIN, Diag, Diags
from .gitsync import GitError, git

HEAVY = ("figs", "i18n/*/figs", "photos", "sims", "data")       # hundreds of MB, and no label is there


@contextlib.contextmanager
def tidy():
    """SIGTERM and SIGHUP end this process as Ctrl-C does, so that the temporary folder goes away."""
    def stop(number, _frame):
        raise SystemExit(128 + number)

    here = threading.current_thread() is threading.main_thread()       # Python takes a signal only there
    names = [getattr(signal, n) for n in ("SIGTERM", "SIGHUP") if here and hasattr(signal, n)]
    old = {n: signal.signal(n, stop) for n in names}
    try:
        yield
    finally:
        for n, handler in old.items():
            signal.signal(n, handler)


def unpack(root: str, treeish: str, there: str) -> None:
    """The files of a tree without HEAVY, through a pipe, so that the disk never holds them twice."""
    what = [".", *(f":(exclude,glob){x}/**" for x in HEAVY)]
    with subprocess.Popen(["git", "-C", root, "archive", treeish, "--", *what], stdout=subprocess.PIPE) as p:
        subprocess.run(["tar", "-xf", "-", "-C", there], stdin=p.stdout, check=True)
    if p.returncode:
        raise subprocess.CalledProcessError(p.returncode, p.args)


def tree(root: str, base: str) -> str:
    """The tree of the merge of HEAD into `base`. A conflict stops the check with the names of the files."""
    r = subprocess.run(["git", "-C", root, "merge-tree", "--write-tree", "--name-only", "--no-messages", base, "HEAD"],
                       capture_output=True, text=True)
    lines = r.stdout.split("\n")
    if r.returncode == 1:
        raise SystemExit(f"chb: --merged {base}: the branch has a conflict in {', '.join(x for x in lines[1:] if x)}")
    if r.returncode:
        raise SystemExit(f"chb: --merged {base}: {r.stderr.strip()}")
    return lines[0]


def faults(root: str, treeish: str, volumes: set[str]) -> list[Diag]:
    """The faults R, C and S003 of a tree, with the second pass for `volumes`."""
    from .book import Book

    with tempfile.TemporaryDirectory(prefix="chb-merged-") as tmp:
        there = os.path.realpath(tmp)
        unpack(root, treeish, there)
        book = Book(there)
        book.collect()
        for v in book.volumes:
            if v.code in volumes:
                book.markdown(v)
        return [dataclasses.replace(d, msg=d.msg.replace(there + os.sep, ""))
                for d in dict.fromkeys(book.diags) if d.level == FAULT and (d.code[0] in "RC" or d.code == "S003")]


def key(d: Diag) -> tuple[str, str, str]:
    """What makes a fault the same one in two trees: a line number, also one in the message, can move."""
    return d.path, d.code, re.sub(r":\d+", "", d.msg)


def check(root: str, base: str, codes: set[str]) -> Diags:
    """The faults of the merged tree; those that `base` has too have the level ON_MAIN."""
    from .onmain import volume_of

    root = git(root, "rev-parse", "--show-toplevel")
    merged = tree(root, base)
    try:
        fork = git(root, "merge-base", base, "HEAD")
        files = set()
        for side in (base, "HEAD"):
            files.update(git(root, "diff", "--name-only", "--no-renames", "-z", fork, side).split("\0"))
        volumes = {volume_of(f, codes) for f in files} - {""}
        with tidy():
            got = faults(root, merged, volumes)
            old = {key(d) for d in faults(root, base, volumes)} if got else set()
    except (GitError, OSError, subprocess.CalledProcessError) as e:
        raise SystemExit(f"chb: --merged {base}: {e}") from None
    return Diags(dataclasses.replace(d, level=ON_MAIN) if key(d) in old else d for d in got)
