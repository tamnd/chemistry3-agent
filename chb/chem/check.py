r"""The check of the formulas and equations of the text (docs/formulas.md).

- Q001: each `\ce{}` parses. The build prints the LaTeX of the parsed value, so a `\ce{}` that does not parse breaks it.

The check reads the Markdown of each language, because a translation can have its own words over an arrow.
"""

from __future__ import annotations

from . import formula


def check_volume(book, v, diags) -> None:
    """Q001 in the Markdown files of `v`."""
    for f in v.files:
        if not f.rel.endswith(".md") or "\\ce" not in f.body:
            continue
        for u in formula.uses(f.body):
            line = f.line0 + f.body.count("\n", 0, u.start)
            if u.source is None:
                diags.fault(f.rel, line, 1, "Q001", "\\ce needs a formula in braces", "write \\ce{H2O}")
                continue
            try:
                formula.parse(u.source)
            except formula.FormulaError as e:
                diags.fault(f.rel, line, 1, "Q001", f"\\ce{{{' '.join(u.source.split())}}} does not parse: {e}",
                            "docs/formulas.md of chemistry3-agent has the syntax")
