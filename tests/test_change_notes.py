"""Tests of scripts/changes.py on a small repository in a temporary folder: pytest tests/test_change_notes.py"""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import changes  # noqa: E402

LOG = ("# Changelog\n\nThe notes of the next release are in changes/.\n\n"
       "## [0.1.0] - 2026-12-22\n\n### Added\n\n- The first text.\n")


class Changes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        os.mkdir(os.path.join(self.root, "changes"))
        self.write("CHANGELOG.md", LOG)
        self.write("changes/README.md", "The rules.\n")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false",
                 "commit", "-qm", "start")

    def git(self, *args):
        subprocess.run(["git", "-C", self.root, *args], check=True, capture_output=True)

    def write(self, name, text):
        with open(os.path.join(self.root, name), "w", encoding="utf-8") as f:
            f.write(text)

    def text(self, name):
        with open(os.path.join(self.root, name), encoding="utf-8") as f:
            return f.read()

    def check(self, *args):
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code = changes.main(["--root", self.root, "check", *args])
        return code, err.getvalue()

    def join(self, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return changes.main(["--root", self.root, "join", *args])

    def test_a_pull_request_needs_a_note(self):
        self.assertEqual(self.check()[0], 0)
        self.assertIn("no change note", self.check("--base", "HEAD")[1])
        self.write("changes/12.md", "- Added: The records of salts.\n")
        self.assertEqual(self.check("--base", "HEAD"), (0, ""))

    def test_nobody_edits_the_changelog(self):
        self.write("changes/12.md", "- Added: The records of salts.\n")
        for text in (LOG + "- One more.\n", LOG.replace("## [0.1.0]", "## Unreleased\n\n- One more.\n\n## [0.1.0]")):
            self.write("CHANGELOG.md", text)
            self.assertIn("is written by", self.check("--base", "HEAD")[1])

    def test_a_note_has_a_kind_a_name_and_a_full_stop(self):
        for name, text in (("12.md", "The records of salts.\n"), ("12.md", "- New: The records.\n"),
                           ("12.md", "- Added: The records\n"), ("12.md", "\n"),
                           ("My Note.md", "- Added: The records.\n")):
            with self.subTest(name=name, text=text):
                self.write("changes/" + name, text)
                self.assertEqual(self.check()[0], 1)
                os.remove(os.path.join(self.root, "changes", name))

    def test_a_release_joins_the_notes(self):
        self.write("changes/100.md", "- Fixed: A sign.\n- Added: Third.\n")
        self.write("changes/9.md", "- Added: First.\n")
        self.write("changes/salts.md", "- Added: Fourth.\n")
        self.join("0.1.1", "--date", "2026-12-23")
        new = "## [0.1.1] - 2026-12-23\n\n### Added\n\n- First.\n- Third.\n- Fourth.\n\n### Fixed\n\n- A sign.\n\n"
        self.assertEqual(self.text("CHANGELOG.md"), LOG.replace("## [0.1.0]", new + "## [0.1.0]"))
        self.assertEqual(os.listdir(os.path.join(self.root, "changes")), ["README.md"])
        self.assertEqual(self.check("--base", "HEAD"), (0, ""))
        self.write("changes/101.md", "- Added: Late.\n")
        self.assertIn("still there", self.check("--base", "HEAD")[1])

    def test_the_first_release(self):
        self.write("CHANGELOG.md", "# Changelog\n\nThe rules.\n")
        self.write("changes/9.md", "- Added: First.\n")
        self.join("0.1.0", "--date", "2026-12-23")
        self.assertEqual(self.text("CHANGELOG.md"),
                         "# Changelog\n\nThe rules.\n\n## [0.1.0] - 2026-12-23\n\n### Added\n\n- First.\n")

    def test_no_release_twice_and_none_without_notes(self):
        with self.assertRaises(SystemExit):
            self.join("0.1.1")
        self.write("changes/9.md", "- Added: First.\n")
        for version in ("0.1.0", "next"):
            with self.assertRaises(SystemExit):
                self.join(version)


if __name__ == "__main__":
    unittest.main()
