"""Small results that the checks keep on this computer, and the limit of the folder ~/.cache/chb.

read() and write() keep one JSON value under check_store()/<kind>/ by a key. The key must hash the content of
everything that the result depends on, and chb itself (check.check_builder_hash()). A caller keeps only a result that is
sure: after a doubt (no Node, a drawing that failed) it keeps nothing, and the next check computes it again.
CHB_NO_CHECK_CACHE=1 reads and writes nothing.

trim() keeps ~/.cache/chb small: it removes the entries that no run used for the longest time until the folder has at
most $CHB_CACHE_MB (LIMIT_MB; 0 is no limit). The books and the state of `chb publish` have rules of their own and stay.
"""

from __future__ import annotations

import collections
import contextlib
import json
import os
import shutil
import time

LIMIT_MB = 600
EVERY = 1800            # seconds between two runs of trim() on one computer
YOUNG = 1200            # an entry that a run used in the last 20 minutes stays: a check can read it now


def on() -> bool:
    return os.environ.get("CHB_NO_CHECK_CACHE", "") in ("", "0")


def _file(kind: str, key: str) -> str:
    from .check import check_store
    return os.path.join(check_store(), kind, key[:2], f"{key}.json")


def read(kind: str, key: str):
    """The value kept under the key, or None."""
    if not on():
        return None
    f = _file(kind, key)
    try:
        with open(f, encoding="utf-8") as fh:
            value = json.load(fh)
        os.utime(f)             # in use: trim() keeps it
        return value
    except (OSError, ValueError):
        return None


def write(kind: str, key: str, value) -> None:
    """Keep the value. A failure to write (a full disk) is no fault: the next check computes it again."""
    if not on():
        return
    f = _file(kind, key)
    tmp = f"{f}.{os.getpid()}.tmp"
    try:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(value, fh)
        os.replace(tmp, f)
    except OSError:
        with contextlib.suppress(OSError):
            os.remove(tmp)


def top() -> str:
    return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "chb")


def _size(path: str) -> int:
    try:
        st = os.lstat(path)
    except OSError:
        return 0
    return getattr(st, "st_blocks", 0) * 512 or st.st_size


def _used(path: str) -> float:
    try:
        return os.stat(path).st_mtime
    except OSError:
        return 0.0


def entries(base: str) -> list[tuple[float, int, list[str]]]:
    """(the time of the last use, the bytes, the paths) of each entry of the caches in `base`: a folder of figs/, and
    in the other folders the files that differ only in their extension, as the .tex and the .log of one part."""
    out = []
    figs = os.path.join(base, "figs")
    for d in sorted(os.listdir(figs)) if os.path.isdir(figs) else []:
        sub = os.path.join(figs, d)
        for n in os.listdir(sub) if os.path.isdir(sub) else []:
            p = os.path.join(sub, n)
            with contextlib.suppress(OSError):
                out.append((_used(p), sum(_size(os.path.join(p, x)) for x in os.listdir(p)), [p]))
    for kind in ("check", "tex", "wasm", "pandoc", "web"):
        for d, _, names in os.walk(os.path.join(base, kind)):
            group = collections.defaultdict(list)
            for n in names:
                group[n.split(".")[0]].append(os.path.join(d, n))
            for paths in group.values():
                out.append((max(map(_used, paths)), sum(map(_size, paths)), sorted(paths, reverse=True)))
    return out


def trim(now: bool = False) -> int:
    """Remove the oldest entries over the limit, at most once in EVERY seconds (`now`: in any case). The bytes
    removed."""
    base = top()
    mark = os.path.join(base, ".trimmed")
    if not os.path.isdir(base) or not now and time.time() - _used(mark) < EVERY:
        return 0
    try:
        limit = float(os.environ.get("CHB_CACHE_MB") or LIMIT_MB) * 1e6
        with open(mark, "w"):           # first, so that another check does not start the same work
            pass
    except (OSError, ValueError):
        return 0
    if limit <= 0:
        return 0
    found = sorted(entries(base), key=lambda e: e[0])
    left, gone = sum(size for _, size, _ in found), 0
    for used, size, paths in found:
        if left - gone <= limit or time.time() - used < YOUNG:
            break
        for p in paths:
            with contextlib.suppress(OSError):
                if os.path.isdir(p):        # renamed first: a drawing is there whole, or not at all
                    old = os.path.join(os.path.dirname(p), ".old-" + os.path.basename(p))
                    os.rename(p, old)
                    shutil.rmtree(old, ignore_errors=True)
                else:
                    os.remove(p)
        gone += size
    return gone
