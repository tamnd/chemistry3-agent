"""Tests of `chb release` that need neither GitHub nor a TeX build: the stable names, the states and the notes.

    uv run pytest tests/test_release.py
"""

from __future__ import annotations

from types import SimpleNamespace

from chb.__main__ import main
from chb.release import NOTES, notes, short_changes, stable_name, status


def vol(written: int, planned: int):
    return SimpleNamespace(code="S11", slug="expressions-and-equations", title="Expressions and Equations",
                           chapters=[object()] * written, planned=["x"] * planned)


def test_stable_name_has_no_version():
    assert stable_name(vol(12, 0)) == "S11-expressions-and-equations"


def test_status():
    assert status(vol(12, 0)) == "complete"
    assert status(vol(8, 3)) == "draft, 8 of 11 chapters"


def test_notes_link_each_file():
    rows = [{"code": "S11", "title": "Expressions and Equations", "name": "S11-expressions-and-equations",
             "state": "complete", "pages": 236, "figures": 158, "exercises": 233, "pdf": "a.pdf", "epub": "a.epub"}]
    text = notes("v0.1.0", "2abe01c6a2ca0000", "0.1.3", rows, "tamnd/chemistry3-handbook")
    assert "releases/download/v0.1.0/S11-expressions-and-equations.pdf" in text
    assert "releases/download/v0.1.0/S11-expressions-and-equations.epub" in text
    assert "| S11 Expressions and Equations | complete | 236 | 158 | 233 |" in text
    assert "Built from 2abe01c6a2ca with chb 0.1.3." in text
    assert "—" not in text and "–" not in text


def test_a_long_list_of_changes_is_short_in_the_notes():
    repo = "tamnd/chemistry3-handbook"
    assert short_changes("**Added**\n\n- One chapter.", "v0.1.2", repo) == "**Added**\n\n- One chapter."
    safety = [f"- Safety rule {k}." for k in range(3)]
    added = [f"- Chapter {k} of a volume, with its figures, its problems and its labs." for k in range(3000)]
    fixed = ["- A sign.", "- Breaking: a label has another name,\n  and this line belongs to it."]
    changes = "\n".join(["**Safety**", "", *safety, "", "**Added**", "", *added, "", "**Fixed**", "", *fixed])
    text = notes("v0.1.2", "2abe01c6a2ca0000", "0.1.18", [], repo, changes=changes)
    assert "This release has 3005 changes." in text
    assert "https://github.com/tamnd/chemistry3-handbook/blob/v0.1.2/CHANGELOG.md" in text
    assert all(x in text for x in safety)
    shown = text.count("- Chapter ")
    assert 50 < shown < 200 and f"- and {3000 - shown} more" in text
    assert text.index("- Breaking: a label has another name,\n  and this line belongs to it.") < text.index("- A sign.")
    assert len(text) < 14_000


def test_notes_are_never_longer_than_github_takes():
    rows = [{"code": "P1", "title": "T" * 500, "name": "P1-x", "state": "complete", "pdf": "a.pdf"}] * 300
    text = notes("v0.1.2", "2abe01c6a2ca0000", "0.1.18", rows, "tamnd/chemistry3-handbook")
    assert len(text) <= NOTES
    assert text.endswith("Built from 2abe01c6a2ca with chb 0.1.18.\n") and "is left out" in text


def test_release_needs_a_tag():
    assert main(["release"]) == 2


def test_notes_give_the_state_of_each_language():
    rows = [{"code": "Z0", "title": "Even and Odd", "name": "Z0-even-and-odd", "state": "complete", "pdf": "a.pdf"}]
    whole = {"current": 0, "stale": 0, "draft": 19, "missing": 0, "behind": 0, "total": 19, "faults": 0}
    part = {"current": 0, "stale": 1, "draft": 5, "missing": 13, "behind": 2, "total": 19, "faults": 0}
    langs = [{"tag": "vi", "name": "Tiếng Việt", "state": "active",
              "rows": [{"code": "Z0", "title": "Chẵn và lẻ", "name": "Z0-even-and-odd-vi", "translation": whole,
                        "pdf": "b.pdf", "epub": "b.epub"},
                       {"code": "Z1", "title": "Z1", "name": "Z1-x-vi", "translation": part}]},
             {"tag": "ja", "name": "日本語", "state": "planned", "rows": []}]
    text = notes("v0.2.0", "2abe01c6a2ca0000", "0.2.0", rows, "tamnd/chemistry3-handbook", langs)
    assert "Tiếng Việt (vi): active." in text
    assert ("| Z0 Chẵn và lẻ | draft, not reviewed | 19 of 19 | "
            "[PDF](https://github.com/tamnd/chemistry3-handbook/releases/download/v0.2.0/"
            "Z0-even-and-odd-vi.pdf)") in text
    assert "| Z1 Z1 | not included: 13 missing, 1 stale, 2 behind the English text | 6 of 19 |  |" in text
    assert "日本語 (ja): planned, not in this release." in text
    assert "—" not in text and "–" not in text


def test_a_release_with_a_whole_translation(tmp_path, monkeypatch):
    """A dry run on a copy of the test handbook where Vietnamese is active and Z0 is whole in it: the release adds
    Z0-even-and-odd-vi.pdf and .epub. Needs pandoc and tectonic."""
    import os
    import shutil
    import subprocess

    import pytest
    if shutil.which("pandoc") is None or shutil.which("tectonic") is None:
        pytest.skip("needs pandoc and tectonic")
    from chb import languages
    from chb.book import Book
    from chb.content import source_hash
    root = str(tmp_path / "h")
    shutil.copytree(os.path.join(os.path.dirname(__file__), "..", "testdata", "handbook"), root)
    vi = languages.language("vi", root)
    for rel in languages.sources(Book(root).volume("Z0")):
        p = os.path.join(root, languages.translated(vi, rel))
        if os.path.exists(p):
            continue
        en = open(os.path.join(root, rel), encoding="utf-8").read()
        meta = f"source: {rel}\nsource_hash: {source_hash(en)}\ntranslator: t\nreviewed_by: \"\"\n"
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if rel.endswith(".yaml"):
            text = meta + en
        else:
            head, body = en.split("---\n", 2)[1:]
            text = "---\n" + head + meta + "---\n" + body
        open(p, "w", encoding="utf-8").write(text)
    own = open(languages.path(), encoding="utf-8").read()
    os.makedirs(os.path.join(root, "i18n"), exist_ok=True)
    open(os.path.join(root, "i18n", "languages.yaml"), "w", encoding="utf-8").write(
        own.replace("state: planned", "state: active", 1))
    assert languages.language("vi", root).state == "active"
    for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
        subprocess.run(["git", "-C", root, *args], check=True)
    assert main(["release", "v9.9.9", "--root", root, "--volume", "Z0", "--dry-run"]) == 0
    out = os.path.join(root, ".cache", "release", "9.9.9")
    names = set(os.listdir(out))
    assert {"Z0-even-and-odd.pdf", "Z0-even-and-odd-vi.pdf", "Z0-even-and-odd-vi.epub"} <= names
    text = open(os.path.join(out, "NOTES.md"), encoding="utf-8").read()
    assert "| Z0 Chẵn và lẻ | draft, not reviewed | 23 of 23 |" in text


def _handbook(tmp_path, vi_active: bool = False) -> tuple[str, str]:
    """A git checkout of the test handbook, with Vietnamese active when vi_active: its root and its commit."""
    import os
    import shutil
    import subprocess
    root = str(tmp_path / "h")
    shutil.copytree(os.path.join(os.path.dirname(__file__), "..", "testdata", "handbook"), root)
    open(os.path.join(root, ".gitignore"), "w").write(".cache/\nbuild/\n__pycache__/\n")
    if vi_active:
        from chb import languages
        own = open(languages.path(), encoding="utf-8").read()
        os.makedirs(os.path.join(root, "i18n"), exist_ok=True)
        open(os.path.join(root, "i18n", "languages.yaml"), "w", encoding="utf-8").write(
            own.replace("state: planned", "state: active", 1))
    for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
        subprocess.run(["git", "-C", root, *args], check=True)
    commit = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    return root, commit


def test_a_release_check_is_stored_and_taken_again(tmp_path, monkeypatch):
    """The store of release checks: the key is the commit, the version and the files of chb, the language and the
    volumes. A second check of the same key runs nothing."""
    import os

    import chb
    from chb import check as check_mod
    from chb import release
    from chb.diag import Diag
    monkeypatch.setenv("CHB_CHECK_DIR", str(tmp_path / "store"))
    runs = []

    def job(root, lang, codes):
        runs.append((lang, codes))
        return {"diags": [Diag("content/x.md", 3, 1, "W001", "warning", "m").json()],
                "allowed": [{"path": "content/x.md", "line": 2, "codes": ["U003"], "reason": "r", "used": 1}]}
    monkeypatch.setattr(release, "_check_job", job)
    a, b = "a" * 40, "b" * 40
    first = release.release_checks("/nowhere", a, [("en", None)])["en"]
    assert runs == [("en", None)] and first[0].code == "W001" and first.allowed[0].codes == ("U003",)
    f = release.stored_check_path(a, "en", None)
    assert os.path.isfile(f) and a in f and chb.__version__ in os.path.basename(f)
    again = release.release_checks("/nowhere", a, [("en", None)])["en"]
    assert len(runs) == 1 and again == first and again.allowed == first.allowed
    release.release_checks("/nowhere", b, [("en", None)])                   # another commit
    release.release_checks("/nowhere", a, [("vi", ["Z0"])])                 # another language
    release.release_checks("/nowhere", a, [("vi", ["Z0", "Z1"])])           # other volumes
    assert len(runs) == 4
    release.release_checks("/nowhere", a, [("vi", ["Z0"])])
    assert len(runs) == 4
    release.release_checks("/nowhere", a, [("en", None)], store=False)      # not clean: the store is not read
    assert len(runs) == 5
    monkeypatch.setattr(check_mod, "check_builder_hash", lambda: "f" * 64)  # a changed chb of the same version
    release.release_checks("/nowhere", a, [("en", None)])
    assert len(runs) == 6
    monkeypatch.setattr(chb, "__version__", "9.9.9")                        # another version
    release.release_checks("/nowhere", a, [("en", None)])
    assert len(runs) == 7
    g = release.stored_check_path(a, "en", None)
    open(g, "w").write("{")                                                 # a broken file is checked again
    release.release_checks("/nowhere", a, [("en", None)])
    assert len(runs) == 8
    open(g, "w").write(open(g).read().replace(a, b))                        # a file of another commit too
    release.release_checks("/nowhere", a, [("en", None)])
    assert len(runs) == 9


def test_the_checks_of_a_release_run_at_the_same_time(tmp_path, monkeypatch):
    """English and Vietnamese check in two processes at once, and give what `chb check` gives."""
    import os

    from chb import release
    from chb.book import Book
    from chb.check import check
    monkeypatch.setenv("CHB_CHECK_DIR", str(tmp_path / "store"))
    root, commit = _handbook(tmp_path)
    got = release.release_checks(root, commit, [("en", None), ("vi", ["Z0"])], store=False)
    pids = {got["en"].pid, got["vi"].pid}
    assert len(pids) == 2 and os.getpid() not in pids
    assert sorted(map(str, got["en"])) == sorted(map(str, check(Book(root, "en"), None)))
    assert sorted(map(str, got["vi"])) == sorted(map(str, check(Book(root, "vi"), ["Z0"])))
    assert got["en"].allowed == check(Book(root, "en"), None).allowed


def test_the_check_stage_stores_the_checks_for_the_release(tmp_path, monkeypatch, capsys):
    """`chb release vX --stage check` (scripts/prebuild.sh) checks English and each active language and stores the
    results; the release of the same commit then takes them. A checkout that is not clean stores nothing."""
    import os

    from chb import release
    monkeypatch.setenv("CHB_CHECK_DIR", str(tmp_path / "store"))
    monkeypatch.delenv("CHB_NO_CHECK_CACHE", raising=False)
    root, commit = _handbook(tmp_path, vi_active=True)
    from chb.book import Book
    vols = [v for v in Book(root).volumes if v.code == "Z0"]
    plan = release.check_plan(root, vols)
    assert plan == [("en", None), ("vi", ["Z0"])]
    assert main(["release", "v9.9.9", "--root", root, "--volume", "Z0", "--stage", "check"]) == 0
    err = capsys.readouterr().err
    assert "check --lang en, vi at the same time" in err and "are stored" in err
    for lang, codes in plan:
        assert os.path.isfile(release.stored_check_path(commit, lang, codes))
    assert main(["release", "v9.9.9", "--root", root, "--volume", "Z0", "--stage", "check"]) == 0
    err = capsys.readouterr().err
    assert "check --lang en: the stored result" in err and "check --lang vi: the stored result" in err
    assert "at the same time" not in err
    open(os.path.join(root, "notes.txt"), "w").write("x")                    # not clean: no store
    assert main(["release", "v9.9.9", "--root", root, "--volume", "Z0", "--stage", "check"]) == 0
    err = capsys.readouterr().err
    assert "are not stored" in err and "the stored result" not in err and "done, not stored" in err
