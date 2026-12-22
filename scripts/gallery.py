"""Draw the gallery of the figure library: every example in docs/figures/examples/ as a small PNG in docs/figures/,
and the page docs/figures/gallery.md with each picture and its program.

    uv run python scripts/gallery.py          # needs tectonic, pdftocairo and pdfseparate

An example file with the labels in Vietnamese, docs/figures/examples/vi/<file>.yaml, also gives each of its pictures in
that language, <name>.vi.png. The form of the file is the one of chb/figlib/i18n.py.

The PNGs are 8-bit palette images at 150 dpi, each less than 60 KB.
"""

from __future__ import annotations

import glob
import inspect
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from chb import figs  # noqa: E402
from chb.figlib import i18n, make  # noqa: E402

OUT = os.path.join(ROOT, "docs", "figures")
DPI = 150
LIMIT = 60_000


def png(pdf: str, dest: str):
    """Rasterise one page, trim the white margin and keep a palette image (small, and the same each run)."""
    from PIL import Image

    stem = dest[:-4]
    subprocess.run(["pdftocairo", "-png", "-r", str(DPI), "-singlefile", pdf, stem], check=True)
    figs.trim(dest, pad=10)
    im = Image.open(dest).convert("RGB").quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=0)
    im.save(dest, optimize=True)


def sidecar(path: str) -> str:
    """The file with the Vietnamese labels of a file of examples."""
    folder, name = os.path.split(path)
    return os.path.join(folder, "vi", name[:-3] + ".yaml")


def main() -> int:
    pages = []
    failed = 0
    for path in sorted(glob.glob(os.path.join(OUT, "examples", "*.py"))):
        code = re.search(r'^CODE = "(\w+)"', open(path).read(), re.M).group(1)
        mod, registered = figs._load(path, code)
        items = [(name, make(f)) for name, f in registered.items()]
        side = sidecar(path)
        if os.path.exists(side):
            words = i18n.load(side)
            for name, tikz in list(items):
                left = [x for x in i18n.labels(tikz, words) if x not in words]
                if left:
                    raise SystemExit(f"{os.path.relpath(side, ROOT)}: no entry for {left} of {name}")
                items.append((name + ".vi", i18n.decimal_comma(i18n.translate(tikz, words))))
        with tempfile.TemporaryDirectory() as tmp:
            bad = figs.compile_tikz(code, items, tmp)
            failed += len(bad)
            for name, _ in items:
                if name not in bad:
                    png(os.path.join(tmp, name + ".pdf"), os.path.join(OUT, name + ".png"))
        pages.append((path, mod, registered))
    write_page(pages)
    big = [p for p in glob.glob(os.path.join(OUT, "*.png")) if os.path.getsize(p) > LIMIT]
    for p in big:
        print(f"{os.path.relpath(p, ROOT)}: {os.path.getsize(p)} bytes, more than {LIMIT}", file=sys.stderr)
    n = sum(len(r) for *_, r in pages)       # an example counts once, in one language or in two
    print(f"{n} examples drawn, {failed} failed")
    return 1 if failed or big else 0


def write_page(pages):
    out = ["# Gallery of the figure library", "",
           "Each picture is drawn by the program under it. The programs are in docs/figures/examples/, and"
           " `uv run python scripts/gallery.py` draws them again. The rules and the API are in"
           " [figures.md](../figures.md).", ""]
    for path, mod, registered in pages:
        out += [f"## {os.path.basename(path)}", "", (mod.__doc__ or "").strip().split("\n")[0], ""]
        for name, f in registered.items():
            doc = re.sub(r"(?<!\n)\n(?!\n)", " ", inspect.getdoc(f.fn) or "")      # one paragraph is one line
            src = inspect.getsource(f.fn)
            src = re.sub(r'\n    """.*?"""\n', "\n", src, count=1, flags=re.S)
            out += [f"### {name}", "", doc, "", f"![{name}]({name}.png)", ""]
            if os.path.exists(sidecar(path)):
                out += ["In Vietnamese:", "", f"![{name} in Vietnamese]({name}.vi.png)", ""]
            out += ["```python", src.rstrip(), "```", ""]
    open(os.path.join(OUT, "gallery.md"), "w").write("\n".join(out))


if __name__ == "__main__":
    sys.exit(main())
