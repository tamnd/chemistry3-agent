"""The files of a registry of the handbook that is one file or a folder: `constants` is constants.yaml or
constants/*.yaml, and `quantities` is quantities.yaml or quantities/*.yaml (docs/content-format.md of the handbook,
section 6). A folder with small files lets two writers work at the same time. The entries of all the files are one
registry, so an entry that is in two files is a fault of the check that reads them.
"""

from __future__ import annotations

import glob
import os


def files(root: str, name: str) -> list[str]:
    """The files of the registry `name`, as paths from `root` with /: <name>.yaml first, then <name>/*.yaml in the
    order of their names. Empty when the handbook has none."""
    out = [f"{name}.yaml"] if os.path.isfile(os.path.join(root, f"{name}.yaml")) else []
    return out + [f"{name}/{os.path.basename(p)}" for p in sorted(glob.glob(os.path.join(root, name, "*.yaml")))]
