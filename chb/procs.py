"""Parts of a check side by side, in processes.

`run(parts, jobs)` gives the results of the functions `parts` in their order, as `[p() for p in parts]` does. The
processes are forks of this one, so each has the book that this process read, and only the results come back. That is
fast on Linux, where the check of a pull request runs. On a Mac a fork of a process that used the libraries of the
system can stop with an error, so there the parts run in this process, one after the other.

The result never depends on the number of processes: a part whose process died, or that ended with an error, runs again
in this process, where its error shows as it does without the processes.
"""

from __future__ import annotations

import gc
import multiprocessing
import os
import sys
import threading
import warnings
from collections.abc import Callable, Sequence

_PARTS: Sequence[Callable[[], object]] = ()     # the parts of the run, for the forks


def jobs() -> int:
    """How many processes a check may use: $CHB_CHECK_JOBS, else the cores of the computer on Linux, else 1."""
    n = os.environ.get("CHB_CHECK_JOBS", "")
    if n.isdigit() and int(n) > 0:
        return int(n)
    if not sys.platform.startswith("linux"):
        return 1
    return len(os.sched_getaffinity(0))


def _part(i: int) -> object:
    return _PARTS[i]()


def run(parts: Sequence[Callable[[], object]], n: int = 0, sizes: Sequence[float] = ()) -> list:
    """The result of each part, in the order of `parts`. The parts with the largest `sizes` start first, so that a long
    part does not start last."""
    global _PARTS
    n = min(n or jobs(), len(parts))
    # a fork copies only the thread that calls it: with other threads, a lock that one of them holds stays closed
    if n < 2 or _PARTS or threading.active_count() > 1 or "fork" not in multiprocessing.get_all_start_methods():
        return [p() for p in parts]
    from concurrent.futures import ProcessPoolExecutor
    order = sorted(range(len(parts)), key=lambda i: -(sizes[i] if sizes else 0))
    done: dict[int, object] = {}
    _PARTS = parts
    sys.stdout.flush()
    sys.stderr.flush()
    gc.freeze()         # the forks do not copy the pages of the book when they collect garbage
    try:
        with ProcessPoolExecutor(n, mp_context=multiprocessing.get_context("fork")) as pool:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)     # of a fork with threads: there are none
                futures = {i: pool.submit(_part, i) for i in order}
            for i, f in futures.items():
                try:
                    done[i] = f.result()
                except Exception:       # noqa: BLE001 - the part runs again below, and shows its error
                    continue
    except OSError:         # no more processes on this computer
        pass
    finally:
        gc.unfreeze()
        _PARTS = ()
    return [done[i] if i in done else parts[i]() for i in range(len(parts))]
