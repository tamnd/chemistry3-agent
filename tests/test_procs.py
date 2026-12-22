"""Tests of chb/procs.py: the parts of a check in processes side by side give the result of one process."""

from __future__ import annotations

import json
import os
import shutil

import pytest
from conftest import make

from chb import procs
from chb.book import Book
from chb.check import run_checks


def test_the_results_have_the_order_of_the_parts(monkeypatch):
    monkeypatch.setenv("CHB_CHECK_JOBS", "3")
    here = os.getpid()
    parts = [lambda i=i: (i, os.getpid()) for i in range(12)]
    got = procs.run(parts, sizes=[i % 5 for i in range(12)])
    assert [i for i, _ in got] == list(range(12))
    assert here not in {p for _, p in got}
    monkeypatch.setenv("CHB_CHECK_JOBS", "1")
    assert {p for _, p in procs.run(parts)} == {here}


def test_a_part_whose_process_died_runs_again_here(monkeypatch):
    monkeypatch.setenv("CHB_CHECK_JOBS", "2")
    here = os.getpid()

    def dies():
        if os.getpid() != here:
            os._exit(9)
        return "here"

    assert procs.run([lambda: 1, dies, lambda: 3]) == [1, "here", 3]


def test_the_error_of_a_part_is_the_error_of_the_check(monkeypatch):
    monkeypatch.setenv("CHB_CHECK_JOBS", "2")
    with pytest.raises(ZeroDivisionError):
        procs.run([lambda: 1, lambda: 1 / 0])


def test_a_mac_uses_one_process(monkeypatch):
    monkeypatch.delenv("CHB_CHECK_JOBS")
    monkeypatch.setattr("sys.platform", "darwin")
    assert procs.jobs() == 1


FAULTS = {
    "content/Y1-counting/01-small-numbers/02-pairs.md": "---\ntitle: Pairs\n---\n\nThis is very simple. See @sec:none "
                                                        "and [@nobody2000].\n",
    "content/Y2-adding/01-sums/01-two-sets.md": "---\ntitle: Two sets\n---\n\nThis is very simple. See @sec:none, "
                                                "@sec:pairs and $\\qty{1}{furlong}$.\n",
    "structures/bad.yaml": "name: bad\n",
}


@pytest.mark.parametrize("codes", [None, ["Y2"]])
@pytest.mark.parametrize("web", [False, True])
def test_a_check_in_processes_gives_the_same_list(tmp_path, monkeypatch, codes, web):
    if web:
        if not shutil.which("pandoc"):
            pytest.skip("needs pandoc")
        monkeypatch.delenv("CHB_NO_WEB")
    monkeypatch.setenv("CHB_NO_CHECK_CACHE", "1")
    root = make(tmp_path, FAULTS)
    if web:
        os.remove(os.path.join(root, "figs", "Y1", "y1-dots.svg"))     # P001: the reader has no picture
    lists = []
    for n in ("1", "4"):
        monkeypatch.setenv("CHB_CHECK_JOBS", n)
        monkeypatch.setenv("CHB_WEB_DIR", str(tmp_path / f"web{n}"))
        got = run_checks(Book(root), codes, web)
        lists.append((json.dumps([d.json() for d in got]), [str(a) for a in got.allowed]))
    assert lists[0] == lists[1]
    seen = {d["code"] for d in json.loads(lists[0][0])}
    assert {"W002", "R002"} <= seen and len(seen) > 3
    assert not web or codes or "P001" in seen
