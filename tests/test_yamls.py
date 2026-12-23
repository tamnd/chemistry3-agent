"""chb/yamls.py: the fast reader gives what PyYAML gives, with the same messages."""

from __future__ import annotations

import datetime
import glob
import io
import os

import pytest
import yaml

from chb import yamls

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = sorted(p for d in ("testdata", "chb")
               for p in glob.glob(os.path.join(HERE, d, "**", "*.yaml"), recursive=True))
BAD = ["a: [1, 2", "a: b: c", "- x\n y: 1\n\tz: 2", "a: 'ä\n", "a: *no", "a: \x07", "d: 2026-02-30", "a: &x 1\nb: *y",
       "a:\n  b: 1\n c: 2", "a: 1\n  b: 2", "- a: 1\n   b: 2"]


def nodes(n):
    if isinstance(n, yaml.ScalarNode):
        value = n.value
    elif isinstance(n, yaml.SequenceNode):
        value = [nodes(x) for x in n.value]
    else:
        value = [(nodes(k), nodes(v)) for k, v in n.value] if n else None
    return n and (n.tag, n.start_mark.line, n.start_mark.column, value)


def test_the_same_data_and_the_same_lines():
    assert len(FILES) > 30
    for p in FILES:
        text = open(p, encoding="utf-8").read()
        assert yamls.safe_load(text) == yaml.safe_load(text), p
        assert nodes(yamls.compose(text)) == nodes(yaml.compose(text)), p


@pytest.mark.parametrize("text", BAD)
def test_the_same_message_for_a_fault(text):
    def message(f, x):
        with pytest.raises((yaml.YAMLError, ValueError)) as e:
            f(x)
        return type(e.value), str(e.value)

    def file():
        f = io.StringIO(text)
        f.name = "refs/x.yaml"
        return f
    assert message(yamls.safe_load, text) == message(yaml.safe_load, text)
    assert message(yamls.safe_load, file()) == message(yaml.safe_load, file())


@pytest.mark.parametrize(("text", "data"), [
    ("a: 1\nb: 2\na: 3", {"a": 3, "b": 2}),               # a repeated key: the last one counts, as before
    ("off: x\nno: y\non: z", {False: "y", True: "z"}),     # the words of YAML 1.1
    ("[off, no, yes, on, Off, NO, y, n]", [False, False, True, True, False, False, "y", "n"]),
    ("[1e5, 1.0e5, 1.0e+5, 1E-3, 012, 0x1f, 1_000]", ["1e5", "1.0e5", 1e5, "1E-3", 10, 31, 1000]),
    ("[2026-12-23, '2026-12-23', 2026-12]", [datetime.date(2026, 12, 23), "2026-12-23", "2026-12"]),
    ("[~, null, '', .5, -0.0, .inf]", [None, None, "", 0.5, -0.0, float("inf")]),
])
def test_the_words_that_yaml_changes(text, data):
    assert yamls.safe_load(text) == yaml.safe_load(text) == data
    assert nodes(yamls.compose(text)) == nodes(yaml.compose(text))


def test_without_libyaml(monkeypatch):
    monkeypatch.setattr(yamls, "_FAST", None)
    assert yamls.safe_load(io.StringIO("a: [1, 2.5, yes]")) == {"a": [1, 2.5, True]}
