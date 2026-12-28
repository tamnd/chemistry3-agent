"""`chb check --changed-since BASE`: the faults that a pull request did not make.

Two pull requests that are each green can break main together: one changes a helper of the figures, the other brings a
picture that the old helper drew. From then on each open pull request was red for a fault that is not its own. With
this option the check still reads the whole book and prints each fault, and a fault that BASE has too is printed as
"already on main" and does not make the exit code red.

A fault counts, and stops the check, when one of these is true:

- its file is in a volume that the pull request changes (content/<volume>/, figs/<volume>/, data/<volume>/,
  i18n/<language>/<volume>/ and so on), or the pull request changes the file itself;
- the pull request changes EDITION: another version of chb, or another pin, can give new faults everywhere;
- BASE does not have the same fault. The check does not guess that from the names of the files: it checks BASE again,
  in a folder of its own, for the volumes of the faults that are left. So a removed label that another volume uses, or
  a change of style/, refs/, quantities/ or a helper that breaks another volume, stops the pull request.

BASE is checked only when a fault is left, so a pull request on a good main takes no more time. Main itself and a
release run `chb check` without the option.
"""

from __future__ import annotations

import dataclasses
import json
import os
import re
import subprocess
import sys
import tempfile

from .diag import FAULT, ON_MAIN, Diag, Diags
from .gitsync import GitError, git


def changed(root: str, base: str) -> set[str]:
    """The files that differ between the last common commit with `base` and the working tree: the commits, the edits
    with no commit, and the new files. A moved file gives its old and its new name."""
    out: set[str] = set()
    for cmd in (("diff", "--name-only", "--no-renames", "-z", f"{base}...HEAD"),
                ("diff", "--name-only", "--no-renames", "-z", "HEAD"),
                ("ls-files", "--others", "--exclude-standard", "-z")):
        out.update(x for x in git(root, *cmd).split("\0") if x)
    return out


def volume_of(path: str, codes: set[str]) -> str:
    """The volume that a file belongs to: a folder P1 or P1-<slug> of its path, or ""."""
    for part in path.split("/")[:-1]:
        if part.split("-")[0] in codes:
            return part.split("-")[0]
    return ""


# What a new drawing said of an old picture (F003, check._old_picture). It hangs on the run and not on the picture: on
# the seconds that are left for drawings, or on the name of a temporary folder.
_DRAWN = re.compile(r"\. (?:Drawn again now, the picture is another one"
                    r"|chb could not draw it again to compare): .*", re.S)


def _key(d: Diag, root: str) -> tuple[str, str, str]:
    """What makes two faults the same: not the line, which moves when the text before it changes, and not what a new
    drawing said of an old picture."""
    msg = _DRAWN.sub("", d.msg) if d.code == "F003" else d.msg
    return d.path, d.code, msg.replace(os.path.realpath(root), "").replace(root, "")


def faults_of(root: str, base: str, volumes: str, options: list[str]) -> set[tuple[str, str, str]]:
    """The faults that `chb check` of this chb gives for the commit `base`, checked out in a folder of its own."""
    with tempfile.TemporaryDirectory(prefix="chb-base-") as tmp:
        there = os.path.join(os.path.realpath(tmp), "base")
        git(root, "worktree", "add", "-q", "--detach", there, git(root, "merge-base", base, "HEAD"))
        try:
            env = {**os.environ, "PYTHONPATH": os.pathsep.join(
                [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("PYTHONPATH", "")])}
            r = subprocess.run([sys.executable, "-m", "chb", "check", "--root", there, "--volume", volumes,
                                "--format", "json", *options], capture_output=True, text=True, env=env)
            return {_key(Diag(**d), there) for d in json.loads(r.stdout) if d["level"] == FAULT}
        finally:
            git(root, "worktree", "remove", "--force", there)


def mark(root: str, diags: Diags, base: str, codes: set[str], options: list[str] | None = None) -> Diags:
    """The diagnostics, where a fault that `base` has too, and that is not in a volume that the change touches, has
    the level ON_MAIN. When BASE cannot be checked, each fault counts."""
    try:
        files = changed(root, base)
    except GitError as e:
        raise SystemExit(f"chb: --changed-since {base}: {e}") from None
    mine = {volume_of(f, codes) for f in files} - {""}

    def other(d: Diag) -> bool:
        return d.level == FAULT and d.path not in files and volume_of(d.path, codes) not in mine

    left = [d for d in diags if other(d)]
    if not left or "EDITION" in files:
        return diags
    where = {volume_of(d.path, codes) for d in left}
    try:
        old = faults_of(root, base, "all" if "" in where else ",".join(sorted(where)), options or [])
    except (GitError, OSError, ValueError, TypeError, KeyError) as e:
        print(f"chb: {base} could not be checked, so each fault counts: {e}", file=sys.stderr)
        return diags
    out = Diags(dataclasses.replace(d, level=ON_MAIN) if other(d) and _key(d, root) in old else d for d in diags)
    out.allowed = getattr(diags, "allowed", [])
    return out
