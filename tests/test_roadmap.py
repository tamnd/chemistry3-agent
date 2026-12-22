"""Tests of `chb roadmap` (chb/roadmap.py) against the Python prototype of the plan.

testdata/roadmap-prototype/ has tools/catalogue.py and tools/regen.py of docs/plan/roadmap/ in
tamnd/chemistry3-handbook (2026-12-22), as they are. Each test makes a plan folder with them, runs the prototype and
chb on the same files, and compares the outputs and the exit codes.

    uv run pytest tests/test_roadmap.py
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

import pytest

from chb import roadmap
from chb.__main__ import main

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROTO = os.path.join(HERE, "testdata", "roadmap-prototype")
GEN = ["coverage", "graph", "paths", "phases"]       # the plan files with a generated block, as in the handbook


def make(root, edit=None) -> str:
    """A plan folder in root: the prototype, a shelf file for each shelf, and the files with generated blocks.
    `edit(text)` changes the text of catalogue.py."""
    plan = os.path.join(root, "docs", "plan", "roadmap")
    os.makedirs(os.path.join(plan, "tools"), exist_ok=True)
    for name in ("catalogue.py", "regen.py"):
        shutil.copy(os.path.join(PROTO, name), os.path.join(plan, "tools", name))
    if edit:
        p = os.path.join(plan, "tools", "catalogue.py")
        with open(p, encoding="utf-8") as f:
            text = edit(f.read())
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
    cat = roadmap.Plan(plan)
    for sh, name in cat.files.items():
        with open(os.path.join(plan, name), "w", encoding="utf-8") as f:
            f.write(f"# {cat.shelves[sh]}\n\nThe plans of the volumes.\n")
    for name in GEN:
        with open(os.path.join(plan, f"{name}.md"), "w", encoding="utf-8") as f:
            f.write(f"# {name.capitalize()}\n\nThe text.\n\n<!-- gen:{name} -->\nold\n<!-- /gen -->\n\nThe end.\n")
    with open(os.path.join(plan, "volumes.md"), "w", encoding="utf-8") as f:
        f.write("# All volumes\n")
    return plan


def proto(plan: str, *args: str, script: str = "catalogue.py") -> tuple[str, int]:
    r = subprocess.run([sys.executable, os.path.join(plan, "tools", script), *args], capture_output=True,
                       text=True, timeout=120)
    return r.stdout, r.returncode


def proto_check(plan: str) -> tuple[str, int]:
    """What the three scripts print, one after the other, and 1 when one fails."""
    outs = [proto(plan, "check"), proto(plan, "coverage"), proto(plan, "--check", script="regen.py")]
    return "".join(o for o, _ in outs), 1 if any(c for _, c in outs) else 0


def chb(capsys, *args: str) -> tuple[str, int]:
    capsys.readouterr()
    code = main(["roadmap", *args])
    return capsys.readouterr().out, code


@pytest.fixture(autouse=True)
def _no_sisters(monkeypatch, tmp_path_factory):
    none = str(tmp_path_factory.mktemp("sisters") / "none.yaml")
    monkeypatch.setenv("MATH3_ROADMAP", none)
    monkeypatch.setenv("PHYSICS3_ROADMAP", none)


def test_the_same_output_as_the_three_scripts(tmp_path, capsys):
    plan = make(tmp_path)
    want = proto_check(plan)
    assert want[1] == 1 and want[0].endswith("stale: volumes.md, coverage.md, graph.md, paths.md, phases.md\n")
    assert chb(capsys, "check", "--plan", plan) == want
    assert chb(capsys, "check", "--root", str(tmp_path)) == want


def test_regen_writes_what_the_prototype_writes(tmp_path, capsys):
    plan = make(tmp_path / "a")
    other = make(tmp_path / "b")
    assert chb(capsys, "regen", "--plan", plan) == (
        "updated: volumes.md, coverage.md, graph.md, paths.md, phases.md\n", 0)
    assert proto(other, script="regen.py")[1] == 0
    for name in ["volumes", *GEN]:
        a = open(os.path.join(plan, f"{name}.md"), encoding="utf-8").read()
        assert a == open(os.path.join(other, f"{name}.md"), encoding="utf-8").read(), name
        assert "The end." in a or name == "volumes"
    out, code = proto_check(plan)
    assert (out, code) == chb(capsys, "check", "--plan", plan)
    assert code == 0 and out.startswith("ok\n248 volumes 99200 pages\nCounter({") and out.endswith("stale: none\n")
    assert chb(capsys, "regen", "--plan", plan) == ("updated: none\n", 0)


@pytest.mark.parametrize("cmd", roadmap.CMDS)
def test_each_command_prints_what_the_prototype_prints(tmp_path, capsys, cmd):
    plan = make(tmp_path)
    assert chb(capsys, "print", cmd, "--plan", plan) == proto(plan, cmd)


def data_line(code: str, change):
    """An edit of catalogue.py: change(fields) on the DATA line of the volume code."""
    def edit(text: str) -> str:
        m = re.search(rf"^{code}\|.*$", text, re.M)
        return text[:m.start()] + "|".join(change(m.group(0).split("|"))) + text[m.end():]
    return edit


def setf(i: int, value: str):
    return lambda f: f[:i] + [value] + f[i + 1:]


@pytest.mark.parametrize("edit, fault", [
    (data_line("S3", setf(5, "S1,S99")), "S3: unknown S99"),
    (data_line("S5", setf(5, "S3,S8")), "S5: S8 higher level"),
    (data_line("S7", setf(5, "S3,S5,S6")), "S7: S3 redundant"),
    (data_line("S1", setf(4, "900")), "S1: 900 pages outside 120 to 200"),
    (data_line("S2", setf(1, "What Things Are Made Of")), "title twice: What Things Are Made Of"),
    (data_line("P1", setf(8, "")), "P1: no CA section"),
    (data_line("P1", setf(8, "65,81")), "P1: CA section 81 unknown"),
    (lambda t: re.sub(r"^S2\|.*\n", "", t, flags=re.M), "S: codes not consecutive or not in order"),
    (lambda t: re.sub(r"^(S2\|.*\n)", r"\1\1", t, flags=re.M), "duplicate code"),
])
def test_the_faults_of_the_catalogue(tmp_path, capsys, edit, fault):
    plan = make(tmp_path, edit=edit)
    want = proto(plan, "check")
    assert want[1] == 1 and fault in want[0].split("\n")
    assert chb(capsys, "print", "check", "--plan", plan) == want


def test_a_budget_from_the_drafts(tmp_path, capsys):
    """A volume with a budget from its built drafts may leave the range of its level, and only then has the entry."""
    def edit(pages: str):
        change = data_line("S1", setf(4, pages))
        return lambda text: change(text) + '\nPAGES_FROM_DRAFTS = {"S1": "the drafts have this size"}\n'
    outside = chb(capsys, "print", "check", "--plan", make(tmp_path / "a", edit=edit("900")))
    assert outside[1] == 0 and "S1:" not in outside[0]
    inside = chb(capsys, "print", "check", "--plan", make(tmp_path / "b", edit=edit("150")))
    assert inside[1] == 1 and "S1: no budget from drafts needed" in inside[0].split("\n")


def test_a_later_year(tmp_path, capsys):
    """A volume of year 1 cannot need a volume of a later year."""
    late = next(v["code"] for v in roadmap.Plan(make(tmp_path / "a")).vols if v.get("year") == 3)
    plan = make(tmp_path / "b", edit=data_line("P1", setf(5, late)))
    want = proto(plan, "check")
    assert want[1] == 1 and f"P1: {late} later year" in want[0].split("\n")
    assert chb(capsys, "print", "check", "--plan", plan) == want


def test_a_cycle(tmp_path, capsys):
    """The check names the cycle, and the reading order stops at it."""
    plan = make(tmp_path, edit=data_line("S1", setf(5, "S3")))
    want = proto(plan, "check")
    assert want[1] == 1 and "cycle S1->S3->S1" in want[0]
    assert chb(capsys, "print", "check", "--plan", plan) == want
    out, code = chb(capsys, "check", "--plan", plan)
    assert code == 1 and out.startswith(want[0])


@pytest.mark.parametrize("env, field, prefix, name", [("MATH3_ROADMAP", 6, "math3", "Math 3.0"),
                                                       ("PHYSICS3_ROADMAP", 7, "physics3", "Physics 3.0")])
def test_the_codes_of_a_sister_project(tmp_path, capsys, monkeypatch, env, field, prefix, name):
    file = tmp_path / "roadmap.yaml"
    file.write_text("volumes:\n  - code: S6\n    level: elementary\n  - code: N1\n    level: graduate\n",
                    encoding="utf-8")
    monkeypatch.setenv(env, str(file))
    plan = make(tmp_path, edit=lambda t: data_line("S6", setf(field, "S6"))(data_line("P1", setf(field, "N1,S9"))(t)))
    want = proto(plan, "check")
    lines = want[0].split("\n")
    assert f"P1: {prefix}:N1 higher level" in lines and f"P1: {prefix}:S9 not in {name}" in lines
    assert f"S6: {prefix}:S6 not in {name}" not in lines
    assert chb(capsys, "print", "check", "--plan", plan) == want


def test_a_sister_project_that_is_not_there(tmp_path, capsys):
    assert main(["roadmap", "print", "check", "--plan", make(tmp_path)]) == 0
    err = capsys.readouterr().err
    assert "no Math 3.0 catalogue found" in err and "no Physics 3.0 catalogue found" in err


def test_the_coverage_of_chemical_abstracts(tmp_path, capsys):
    """Each section has a graduate and a research volume, or a reason. An exception that is not needed is a fault."""
    out, code = chb(capsys, "print", "coverage", "--plan", make(tmp_path / "a"))
    assert code == 0 and out.count("\n| ") >= 80 and "- CA 50 Propellants and Explosives, research: " in out
    plan = make(tmp_path / "b", edit=lambda t: t.replace('(50,"research")', '(1,"research")'))
    want = proto(plan, "check")
    assert want[1] == 1 and "CA 50 Propellants and Explosives: no research volume" in want[0]
    assert "CA 1: research exception not needed" in want[0]
    assert chb(capsys, "print", "check", "--plan", plan) == want


def test_the_command_line(tmp_path, capsys):
    assert main(["roadmap", "check", "--plan", str(tmp_path)]) == 1
    assert "chb roadmap: no catalogue" in capsys.readouterr().err
    plan = make(tmp_path)
    assert main(["roadmap", "print", "--plan", plan]) == 2
    assert "give one of check, yaml" in capsys.readouterr().err
    (tmp_path / "docs" / "plan" / "roadmap" / "tools" / "catalogue.py").write_text("DATA = ''\n", encoding="utf-8")
    assert main(["roadmap", "check", "--plan", plan]) == 1
    assert "has no SHELVES, FILES, PAGES, CAS_NAMES, CAS_GROUPS, EXCEPTIONS, PATHS" in capsys.readouterr().err
