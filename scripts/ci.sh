#!/usr/bin/env bash
# The checks of chemistry3-agent. CI runs this script, and each pull request runs it on a developer host first.
# Steps: lint with ruff, the change notes (against the commit in CHANGES_BASE, when it is set), the tests, the text rules on the Markdown and YAML files, and the build of the test volume.
set -euo pipefail
cd "$(dirname "$0")/.."

uv sync --locked --extra structures --extra plots --extra browser
uv run ruff check .
uv run python scripts/changes.py check ${CHANGES_BASE:+--base "$CHANGES_BASE"}
uv run pytest -q
uv run python scripts/style.py
if [ -d testdata/handbook/content ]; then
  uv run chb check --root testdata/handbook
  uv run chb build --root testdata/handbook --volume Z0 --out build
fi
echo "ci: all checks passed"
