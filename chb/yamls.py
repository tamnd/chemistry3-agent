"""PyYAML with the parser of libyaml, about ten times faster than the parser in Python. A check of one volume reads more
than 4,000 YAML texts, so this is a good part of its time.

A module of chb writes `from . import yamls as yaml` in place of `import yaml`. safe_load() and compose() give what
PyYAML gives; tests/test_yamls.py compares them. When libyaml finds a fault, the parser in Python reads the text again:
its messages and marks are the ones that chb has always printed. The marks at the end of a node, and its style, can be
other ones, and chb uses neither. Without libyaml all is as before."""

from __future__ import annotations

import io

import yaml
from yaml import MappingNode, Node, SafeLoader, ScalarNode, SequenceNode, YAMLError

__all__ = ["MappingNode", "Node", "SafeLoader", "ScalarNode", "SequenceNode", "YAMLError", "compose", "safe_load"]
_FAST = getattr(yaml, "CSafeLoader", None)


def _read(what, stream):
    text = stream.read() if hasattr(stream, "read") else stream
    if _FAST is not None:
        try:
            return what(text, Loader=_FAST)
        except (YAMLError, ValueError):         # ValueError: a date such as 2026-02-30, or a letter with no UTF-8 form
            pass
    if isinstance(text, str) and hasattr(stream, "name"):       # the name of the file is in the message of a fault
        text = io.StringIO(text)
        text.name = stream.name
    return what(text, Loader=SafeLoader)


def safe_load(stream):
    """yaml.safe_load."""
    return _read(yaml.load, stream)


def compose(stream):
    """yaml.compose: the tree of the nodes, with the lines."""
    return _read(yaml.compose, stream)
