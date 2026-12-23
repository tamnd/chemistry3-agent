"""`chb check --merged BASE`: the clashes between a branch and BASE, seconds before the merge.

Two branches can each be right and clash together: both give a new figure the same label, both make a home for the same
concept, or one takes a label away that the other names. git merges them, because they change other files. This check
makes the merged tree in the store of git (`git merge-tree`), without a change of the branch or of its worktree, and
reads it in a folder of its own:

- the graph of the concepts and the first pass of the converter over the whole series, which has every label (R001);
- the second pass for the volumes that the branch or BASE changed since their last common commit, which has every
  reference.

It gives only the faults with a code R or C and S003 (the fields, and a concept with two homes), as the folder has no
pictures. A fault that BASE has without the branch is
printed as already on main and does not stop. It does not take the place of `chb check`.
"""

from __future__ import annotations

import dataclasses
import os
import subprocess
import tempfile

from .diag import FAULT, ON_MAIN, Diag, Diags
from .gitsync import GitError, git

HEAVY = ("figs", "photos", "sims", "data")       # hundreds of MB, and no label is there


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
        there = os.path.join(os.path.realpath(tmp), "book")
        os.mkdir(there)
        tar = os.path.join(tmp, "book.tar")
        git(root, "archive", "-o", tar, treeish, "--", ".", *(f":(exclude){x}" for x in HEAVY))
        subprocess.run(["tar", "-xf", tar, "-C", there], check=True)
        os.remove(tar)
        book = Book(there)
        book.collect()
        for v in book.volumes:
            if v.code in volumes:
                book.markdown(v)
        return [dataclasses.replace(d, msg=d.msg.replace(there + os.sep, ""))
                for d in dict.fromkeys(book.diags) if d.level == FAULT and (d.code[0] in "RC" or d.code == "S003")]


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
        got = faults(root, merged, volumes)
        old = {(d.path, d.code, d.msg) for d in faults(root, base, volumes)} if got else set()
    except (GitError, OSError, subprocess.CalledProcessError) as e:
        raise SystemExit(f"chb: --merged {base}: {e}") from None
    return Diags(dataclasses.replace(d, level=ON_MAIN) if (d.path, d.code, d.msg) in old else d for d in got)
