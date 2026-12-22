"""Matplotlib in the style of the book, for plots that TikZ draws badly (many points, heat maps, data).

    @figure("p1-heights", size=(WIDE, 2.4), backend="mpl")
    def heights(fig):
        ax = fig.add_subplot()
        ax.plot(xs, ys)          # several series take the series colours, in order

A figure with one main curve draws it with color=mpl.accent() and uses no series colours.

The fonts are the Libertinus fonts of the book when the machine has them (the Tectonic cache or the system), and
the math is mathtext with the Libertinus look ("custom" math fonts). The output is deterministic: no dates in the
PDF and SVG, and a fixed hash salt for the ids of the SVG.
"""

from __future__ import annotations

import contextlib
import functools
import os
import tempfile

from . import style


def accent() -> str:
    """The accent of the volume as a matplotlib colour."""
    return "#" + style.accent()


FONTS = ("LibertinusSerif-Regular.otf", "LibertinusSerif-Italic.otf", "LibertinusSerif-Bold.otf",
         "LibertinusMath-Regular.otf")


@functools.cache
def fetch_fonts() -> None:
    """Bring the fonts of the book into the cache of Tectonic, once in a process, with a document of four letters. On
    a new computer (each run on GitHub) the plots are drawn before the first TikZ picture, and matplotlib would take
    a font of its own for them. With no tectonic, or no network, nothing happens."""
    if all(style.font(f) for f in FONTS):
        return
    from .. import figs, tools

    with tempfile.TemporaryDirectory() as tmp, contextlib.suppress(tools.MissingTool, OSError):
        with open(os.path.join(tmp, "f.tex"), "w", encoding="utf-8") as f:
            f.write("\\documentclass{article}\n" + figs.FONT
                    + "\\begin{document}a \\textit{b} \\textbf{c} $x$\\end{document}\n")
        tools.run(["tectonic", "-X", "compile", "f.tex"], cwd=tmp, capture_output=True)


def setup(code: str | None = None):
    """Set the rc parameters of matplotlib to the style of the book (and of volume `code` for the accent)."""
    import matplotlib

    matplotlib.use("Agg")
    from cycler import cycler
    from matplotlib import font_manager, rcParams

    if code:
        style.use_volume(code)
    family = "serif"
    fetch_fonts()
    for f in FONTS:
        path = style.font(f)
        if path:
            font_manager.fontManager.addfont(path)
            family = "Libertinus Serif"
    ink = "#" + style.INK
    rcParams.update({
        "font.family": family, "font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8,
        "legend.fontsize": 8, "axes.titlesize": 9,
        "mathtext.fontset": "custom", "mathtext.rm": family, "mathtext.it": f"{family}:italic",
        "mathtext.bf": f"{family}:bold",
        "text.color": ink, "axes.labelcolor": ink, "axes.edgecolor": ink, "xtick.color": ink, "ytick.color": ink,
        "axes.linewidth": style.AXIS, "xtick.major.width": style.AXIS, "ytick.major.width": style.AXIS,
        "xtick.major.size": 3, "ytick.major.size": 3, "lines.linewidth": style.CURVE,
        "axes.spines.top": False, "axes.spines.right": False,
        "grid.color": "#" + style.LIGHT, "grid.linewidth": style.GRID,
        "axes.prop_cycle": cycler(color=["#" + c for c in style.SERIES]),
        "svg.hashsalt": "chemistry3", "svg.fonttype": "path", "pdf.fonttype": 42,
        "savefig.dpi": style.DPI, "figure.dpi": 100,
    })


def new(width: float, height: float):
    """A matplotlib Figure of width x height inches, with the layout fitted to the size."""
    from matplotlib.figure import Figure

    return Figure(figsize=(width, height), layout="constrained")


def save(fig, base: str):
    """Write base.pdf and base.svg, with no dates, so that two runs give the same bytes."""
    fig.savefig(base + ".pdf", metadata={"CreationDate": None, "ModDate": None, "Producer": None})
    fig.savefig(base + ".svg", metadata={"Date": None, "Creator": None})
