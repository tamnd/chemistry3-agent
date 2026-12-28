"""The LaTeX and the PDF of a volume.

The Markdown of the volume goes through pandoc with filters/chb.lua to body.tex. Then the fixes for XeTeX: fallback
fonts for the characters that the main fonts lack, braces round bare scripts, break points in long names, and an empty
group at the start of each script. main.tex sets the words, the teal accent and the metadata of the volume and inputs
body.tex, and Tectonic makes the PDF.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import threading
import time
import unicodedata

from . import budget, codestyle
from .book import Book
from .content import Volume
from .cover import cover_png, level_name
from .fonts import Fallback, cmap
from .paths import asset
from .util import book_accent, tex

PANDOC_LATEX = ["-f", "markdown-auto_identifiers-raw_tex", "-t", "latex", "--columns=50",
                "--top-level-division=chapter", "--wrap=preserve"]


def pandoc_latex(md: str, log: list[str] | None = None, line: float | None = None) -> str:
    """The LaTeX of the Markdown of a volume. The warnings of pandoc go to `log`, else to the standard output.
    `line` is the width of a table in em of its type, when the type is not that of the 10 pt books.

    Pandoc runs on each part of the volume (chapter_parts) at the same time, pandoc_jobs() at a time, and the parts
    join to the same bytes as one run on the whole volume gives. Each part goes to a store (pandoc_part), so a
    build after a change of one chapter runs pandoc on that chapter only."""
    parts = chapter_parts(md)
    if len(parts) > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(min(len(parts), pandoc_jobs())) as pool:
            got = list(pool.map(lambda p: pandoc_part(p, line), parts))
    else:
        got = [pandoc_part(p, line) for p in parts]
    warnings = "\n".join(w for _, w in got if w)
    if warnings:
        if log is None:
            print(warnings[:2000])
        else:
            log.append(warnings[:2000])
    tex_ = "\n\n".join(t for t, _ in got if t)     # pandoc puts a blank line between two blocks
    return tex_ + "\n"


def pandoc_jobs() -> int:
    """The runs of pandoc at once for the parts of a volume: $CHB_PANDOC_JOBS, else $CHB_JOBS, else the cores."""
    for name in ("CHB_PANDOC_JOBS", "CHB_JOBS"):
        v = os.environ.get(name, "").strip()
        if v.isdigit() and int(v) > 0:
            return int(v)
    return max(1, os.cpu_count() or 1)


# A part starts at a heading of level 1 outside code and outside a div. What pandoc reads across the whole document
# makes the volume one part: a reference link or a note defined apart from its use, an example list (@), and a
# heading that a link names by its text (implicit_header_references).
_FENCE_LINE = re.compile(r"^(`{3,}|~{3,})")
_DIV_LINE = re.compile(r"^(:{3,})\s*(\S?)")
_WHOLE = re.compile(r"^ {0,3}\[[^\]\n]+\]:|\(@[\w-]*\)", re.M)
_HEADING_TEXT = re.compile(r"^#{1,6} +(.*?)(?: +\{[^{}]*\})? *$", re.M)


# a text in brackets that is not a link with a target or a span: `[text]`, `[text][]`, and the label of `[words][text]`
_BRACKETS = re.compile(r"\[([^\[\]\n]+)\](?:\[\])?(?![(\[{])")


def _label(text: str) -> str:
    """A text as pandoc matches a label: without emphasis and code marks, its spaces as one, in any case."""
    return " ".join(re.sub(r"[*_`]", "", text).split()).casefold()


def names_a_heading(md: str) -> bool:
    """True if a link in `md` names a heading by its text only (implicit_header_references of pandoc): `[text]`,
    `[text][]` or `[words][text]`. A link with a target, `[text](#id)`, and a span, `[text]{.c}`, do not."""
    heads = {_label(t) for t in _HEADING_TEXT.findall(md) if t}
    return any(_label(t) in heads for t in _BRACKETS.findall(md))


def chapter_parts(md: str) -> list[str]:
    """The Markdown of a volume cut before each heading of level 1 (a chapter, a file of the front or back matter or
    an appendix) that is outside fenced code and outside a fenced div. The parts join to `md`. A volume with a
    construct that pandoc reads across the document stays one part (_WHOLE)."""
    if _WHOLE.search(md) or names_a_heading(md):
        return [md]
    return cut_parts(md)


def cut_parts(md: str) -> list[str]:
    """The Markdown of a volume cut before each heading of level 1 outside fenced code and outside a fenced div,
    with no check of what pandoc reads across the document. The parts join to `md`."""
    lines = md.splitlines(keepends=True)
    cuts, fence, depth, blank = [], "", 0, True
    for i, ln in enumerate(lines):
        if fence:
            if ln.startswith(fence[0] * len(fence)) and not ln.strip().strip(fence[0]):
                fence = ""
        elif m := _FENCE_LINE.match(ln):
            fence = m.group(1)
        elif m := _DIV_LINE.match(ln):
            depth = depth + 1 if m.group(2) else max(0, depth - 1)
        elif depth == 0 and blank and i and ln.startswith("# "):
            cuts.append(i)
        blank = not ln.strip()
    bounds = [0, *cuts, len(lines)]
    return ["".join(lines[a:b]) for a, b in zip(bounds, bounds[1:], strict=False) if a < b]


def pandoc_store() -> str:
    """The LaTeX of each part, in the store of the HTML of pandoc (reader.pandoc_store()), which all the clones on
    the computer share."""
    from .reader import pandoc_store as html_store
    return os.path.join(html_store(), "latex")


def pandoc_part(md: str, line: float | None = None) -> tuple[str, str]:
    """The LaTeX of one part, without its last newline, and the warnings of pandoc. The key of the store is the
    Markdown, the command, the filter, the theme of the code, the version of pandoc and `line`, when it is given."""
    from .reader import pandoc_version
    lua = asset("filters", "chb.lua")
    cmd = [*PANDOC_LATEX, "--lua-filter", lua, "--syntax-highlighting=" + codestyle.theme()]
    h = hashlib.sha256(pandoc_version().encode() + b"\0" + "\0".join(PANDOC_LATEX).encode() + b"\0")
    for f in (lua, codestyle.theme()):
        h.update(open(f, "rb").read() + b"\0")
    if line:
        cmd += ["-V", f"chbline={line}"]
        h.update(f"chbline={line}".encode() + b"\0")
    h.update(md.encode())
    key = h.hexdigest()
    path = os.path.join(pandoc_store(), key[:2], key[2:40])
    try:
        tex_ = open(path + ".tex", encoding="utf-8").read()
        warn = open(path + ".log", encoding="utf-8").read() if os.path.exists(path + ".log") else ""
        os.utime(path + ".tex")          # in use: the prune keeps it
        return tex_, warn
    except OSError:
        pass
    if not md.strip():
        return "", ""
    r = subprocess.run([*nice(), "pandoc", *cmd], input=md, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("pandoc failed:\n" + r.stderr[-4000:])
    tex_, warn = r.stdout.removesuffix("\n"), r.stderr.strip()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for ext, text in ((".log", warn), (".tex", tex_)):      # the .tex last: it marks the entry as whole
            if text or ext == ".tex":
                tmp = f"{path}{ext}.{os.getpid()}.{threading.get_ident()}"
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write(text)
                os.replace(tmp, path + ext)
    except OSError:
        pass                    # a full disk: the next build runs pandoc again
    return tex_, warn


def nice() -> list[str]:
    """The prefix that runs a tool of the build at a low priority: the books build in parallel beside other work."""
    return ["nice", "-n", "10"] if shutil.which("nice") else []


def copyright_text(book: Book, vol: Volume, version: str, date: str) -> list[str]:
    """The paragraphs of the back of the title page, as plain text. The EPUB uses the same ones."""
    s, se = book.s, book.series
    pre = ", ".join(f"{c} {t}".strip() for c, t in ((c, (book.volume(c).title if book.volume(c) else "")) for c in
                                            vol.prerequisites))
    return [s("book.line", series=se.title, volume=s("book.volume", code=vol.code), title=vol.title,
              edition=s("book.edition", version=version)),
            s("book.copyright", year=date[:4], author=se.author, license=se.license),
            s("book.prerequisites", list=pre) if pre else s("book.no_prerequisites"),
            s("book.built", date=date, version=version)] + translation_notes(book, vol)


def translation_notes(book: Book, vol: Volume) -> list[str]:
    """In a translated volume: a note when a reviewer has not read the translation yet, and in a draft build a note
    on the files that stay English or follow an older English text."""
    t, s = vol.translation, book.s
    if book.lang is None or not t:
        return []
    out = []
    if t.get("draft") or t.get("stale"):
        out.append(s("i18n.unreviewed"))
    if t.get("missing"):
        out.append(s("i18n.incomplete", missing=t["missing"], total=t["total"]))
    if t.get("behind") or t.get("stale"):
        out.append(s("i18n.behind", count=t.get("behind", 0) + t.get("stale", 0)))
    return out


# The settings of main.tex for each language other than English. Vietnamese writes words of one syllable, and a
# syllable is never split at the end of a line: no hyphenation, and more stretch between words instead. Libertinus
# Serif Bold Italic lacks Ơ, ơ, Ư and ư, so the bold italic (bold terms in the italic body of a theorem) is the
# Semibold Italic of Libertinus 7.051, which chb ships in tex/ under the SIL Open Font License.
LANG_TEX = {
    "vi": r"""\setmainfont{LibertinusSerif}[Extension=.otf,UprightFont=*-Regular,ItalicFont=*-Italic,
  BoldFont=*-Bold,BoldItalicFont=*-SemiboldItalic,Scale=1.0,Numbers=Proportional]
\lefthyphenmin=62 \righthyphenmin=62 \emergencystretch=3em
\AtBeginDocument{\lefthyphenmin=62 \righthyphenmin=62 }
""",
}
LANG_FILES = {"vi": ["LibertinusSerif-SemiboldItalic.otf"]}
# the letters of each language that the text fonts have, though the mono font lacks some: not sent to a fallback font,
# so that they keep the bold and the italic of the text around them
VIETNAMESE = "".join(chr(o) for o in [*range(0xC0, 0x1B1), *range(0x1EA0, 0x1EFA)]
                     if unicodedata.category(chr(o)).startswith("L"))
LANG_LETTERS = {"vi": VIETNAMESE}


YOUNG_LINE = 28.9      # the 38.5 em of filters/chb.lua in the \small of the class option 14pt, 12 pt for 9 pt


def young(vol: Volume) -> bool:
    """True for a book that an adult reads with a child: larger type, and the style tex/chemistry3-child.sty."""
    return vol.level == "elementary"


def main_tex(book: Book, vol: Volume, version: str, date: str, draft: bool = False) -> str:
    """The main file of the book. A draft (chb build --draft) has the same preamble and no cover, title page,
    copyright page or contents."""
    s, se = book.s, book.series
    title, series, author = tex(vol.title), tex(se.title), tex(se.author)
    volume = tex(s("book.volume", code=vol.code))
    edition = tex(s("book.edition", version=version))
    copy = r"\par ".join(tex(p) for p in copyright_text(book, vol, version, date))
    meta = (f"pdftitle={{{series}, {volume}: {title}}},pdfauthor={{{author}}},pdfsubject={{{title}}},"
            f"pdfkeywords={{{series}, {vol.code}, {tex(vol.level)}}},pdflang={{{s.lang}}}")
    front = "" if draft else (
        rf"""\chbcover{{cover.png}}
\chbtitlepage{{{series}}}{{{volume}}}{{{title}}}{{{author}}}{{{edition}\enspace·\enspace {tex(date)}}}
\chbcopyright{{{copy}}}
\tableofcontents
""")
    size, cls = ("14pt", "extbook") if young(vol) else ("10pt", "book")
    child = "\\usepackage{chemistry3-child}\n" if young(vol) else ""
    if child and vol.lang == "vi":      # two marks over one letter, as in ế and ộ, need more room between the lines
        child += "\\renewcommand\\chbchildspread{1.2}\n"
    return rf"""\documentclass[{size},twoside,openany]{{{cls}}}
\RequirePackage{{xcolor}}
\definecolor{{chbaccent}}{{HTML}}{{{book_accent(vol.code)}}}
\usepackage{{chemistry3}}
{child}{LANG_TEX.get(vol.lang, "")}\renewcommand\chbcontentsname{{{tex(s("book.contents"))}}}
\renewcommand\chbfigurename{{{tex(s("kind.figure"))}}}
\renewcommand\chbfigmissing{{{tex(s("figure.missing"))}}}
\renewcommand\chbpageword{{{tex(s("book.page"))}}}
\renewcommand\chbvolumeline{{{volume}\enspace·\enspace {title}}}
\hypersetup{{{meta}}}
\begin{{document}}
\frontmatter
{front}\mainmatter
\input{{body.tex}}
\end{{document}}
"""


_TT = re.compile(r"\\texttt\{((?:[^{}]|\{\})*)\}")


def _breaks(t: str) -> str:
    t = re.sub(r"(\\_|\.|/)(?=.)", r"\1\\allowbreak{}", t)
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", r"\\allowbreak{}", t)   # CamelCase file names


_CODE = re.compile(r"\\texttt(?=\{)|\\begin\{(Highlighting|chbverbatim)\}")
_WRAPPED = re.compile(r"(\\chbfb\{\w\}\{[^{}]*\})|([^\x00-\x7f])")


def code_letters(tex: str) -> str:
    """Give each letter in code that the font for code does not have, as the Vietnamese ố, to DejaVu Sans. The text
    fonts have all letters of a language (LANG_LETTERS), so Fallback leaves them alone, and DejaVu Sans Mono printed an
    empty box."""
    mono, sans = cmap("DejaVuSansMono.ttf"), cmap("DejaVuSans.ttf")

    def letter(m: re.Match) -> str:
        c = m[2]
        return m[0] if m[1] or ord(c) in mono or ord(c) not in sans else f"\\chbfb{{H}}{{{c}}}"

    out, i = [], 0
    while m := _CODE.search(tex, i):
        end = tex.find(f"\\end{{{m[1]}}}", m.end()) if m[1] else _argument_end(tex, m.end())
        if end < 0:
            break
        out += [tex[i:m.end()], _WRAPPED.sub(letter, tex[m.end():end])]
        i = end
    return "".join(out) + tex[i:]


def _argument_end(tex: str, i: int) -> int:
    """The index after the brace that closes the group opened at tex[i], or -1; `\\{` and `\\}` are letters."""
    depth = 0
    for m in re.finditer(r"\\.|[{}]", tex[i:], re.S):
        depth += {"{": 1, "}": -1}.get(m[0], 0)
        if depth == 0:
            return i + m.end()
    return -1


_HREF = re.compile(r"(\\href\{(?:[^{}]|\\[{}])*\})\{((?:[^{}\\]|\\[#_&%])*)\}")


def break_names(tex: str) -> str:
    """Let a long name or path break across lines: after each `_`, `.` and `/`, and inside CamelCase, in inline code
    and in the text of a link. Without this, a Lean name such as Matrix.rank_mul_le_left_of_isUnit runs into the
    margin."""
    tex = _TT.sub(lambda m: r"\texttt{" + _breaks(m[1]) + "}", tex)
    tex = _HREF.sub(lambda m: m[1] + "{" + _breaks(m[2]) + "}", tex)
    # \url and the target of \href print their argument as it is, so a break there would print as text
    return _URL_OR_PATH.sub(lambda m: m[0] if m[1] else _breaks(m[0]), tex)


_PATH = r"(?<![\\{\w/])[A-Z][A-Za-z0-9]*(?:/[A-Z][A-Za-z0-9]*)+(?![\w}])"
_URL_OR_PATH = re.compile(r"(\\(?:url|href)\{(?:[^{}\\]|\\.)*\})|" + _PATH)


_BARE_SCRIPT = re.compile(r"(?<!\\)([_^])(\\(?:math[a-z]+|operatorname\*?|text[a-z]*|boldsymbol)\{[^{}]*\})")


def brace_scripts(tex: str) -> str:
    """Repair math that KaTeX accepts and XeTeX with unicode-math does not: `x_\\mathcal{R}` becomes
    `x_{\\mathcal{R}}`, and `\\not\\leadsto` becomes `\\centernot\\leadsto`."""
    tex = _BARE_SCRIPT.sub(r"\1{\2}", tex)
    # amssymb's \triangle is a macro, not a math character: `Q_\triangle` gives "Missing { inserted"
    tex = re.sub(r"(?<!\\)([_^])(\\triangle)(?![a-zA-Z])", r"\1{\2}", tex)
    # a prime, then a subscript, then a superscript: KaTeX allows it, TeX sees a double superscript
    tex = _PRIME_SUB_SUP.sub(_prime_sub_sup, tex)
    # unicode-math sets \mathrm in the text font, which has no math Greek: `\mathrm{k\Omega}` (a unit) loses its Ω.
    # The Greek letter goes outside, upright from the math font (\symup; \mathup is the text font too).
    tex = _MATHRM_GREEK.sub(lambda m: (r"\mathrm{" + m[1] + "}" if m[1] else "") + r"\symup{" + "\\" + m[2] + "}", tex)
    # \mathsf is the sans serif text font, and \Theta is the italic letter U+1D6E9 of mathematics, which that font
    # does not have: the dimension of temperature was an empty box. The letter itself is in the font.
    tex = _MATHSF_GREEK.sub(lambda m: r"\mathsf{" + _CAPITALS[m[1]] + "}", tex)
    # unicode-math's \not looks for a negated character; ↝ has none and XeTeX dies ("bad native font flag"),
    # and before a group, as in the negated "|~" \not\mathrel{|\!\sim}, it gives "Missing { inserted"
    tex = re.sub(r"\\not\s*\\mathrel\{([^{}]*)\}", lambda m: r"\centernot{\mathrel{" + m[1] + "}}", tex)
    # the same crash with amssymb's \rhd, \lhd, \unrhd and \unlhd, which are not unicode-math characters
    return re.sub(r"\\not\s*\\(leadsto|rhd|lhd|unrhd|unlhd)(?![a-zA-Z])", r"\\centernot\\\1", tex)


_GREEK = ("alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi pi rho sigma "
          "tau upsilon phi varphi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega").split()
_CAPITALS = {"Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ",
             "Upsilon": "Υ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω"}
_MATHSF_GREEK = re.compile(r"\\mathsf\{\s*\\(" + "|".join(_CAPITALS) + r")\s*\}")
_MATHRM_GREEK = re.compile(r"\\mathrm\{([^{}\\]*)\\(" + "|".join(_GREEK) + r")\s*\}")


_PRIME_SUB_SUP = re.compile(r"(\\[a-zA-Z]+|[A-Za-z0-9)\]}])('+)(_(?:\{[^{}]*\}|\\?[A-Za-z0-9]+))(?=\^)")
_BIG_OPS = {r"\sum", r"\prod", r"\coprod", r"\bigcup", r"\bigcap", r"\bigoplus", r"\int", r"\oint"}


def _prime_sub_sup(m: re.Match) -> str:
    base, primes, sub = m.groups()
    if base in _BIG_OPS:   # Σ'' with limits: amsmath's \sideset
        return r"\sideset{}{" + primes + "}" + base + sub
    return base + primes + sub + "{}"


# Control sequences that stand alone after _ or ^, with no argument: the Greek letters and other symbols.
_SCRIPT_SYMBOLS = set(_GREEK) | set(("varpi varsigma varrho varkappa digamma ell hbar imath jmath infty emptyset "
                                     "varnothing times circ cdot bullet star ast natural sharp flat vee wedge perp "
                                     "exists forall pm mp le ge leq geq partial nabla prime dagger ddagger top bot")
                                    .split())
_SCRIPT = re.compile(r"(?<!\\)([_^])\s*(?:\{(?!\{\})|\\([A-Za-z]+)|([^\s{}\\&$%#^_']))")
_MATH_OR_CODE = re.compile(r"(\\begin\{Verbatim\}.*?\\end\{Verbatim\})|(?<!\\)\\\((.*?)\\\)|(?<!\\)\\\[(.*?)\\\]", re.S)


def _guard_script(m: re.Match) -> str:
    op, cmd, ch = m.groups()
    if cmd is not None:
        return op + "{{}\\" + cmd + "}" if cmd in _SCRIPT_SYMBOLS else m[0]
    return op + "{{}" + (ch + "}" if ch is not None else "")


def guard_scripts(tex: str) -> str:
    """Start each subscript and superscript in mathematics with an empty group: `x_i` becomes `x_{{}i}`.

    When a script starts with a character, XeTeX with an OpenType math font makes a glyph node to find the math
    kerning of the script, and does not release it (make_scripts in xetex-math.c). Each script then keeps about seven
    words of main memory to the end of the run. A long volume can have 400000 scripts, and Tectonic, with a fixed main
    memory of 5000000 words, then stops. After an empty group XeTeX makes no glyph node.
    The empty group adds no space in a script, and only the small OpenType kerning of the script is lost."""
    return _MATH_OR_CODE.sub(lambda m: m[0] if m[1] else _SCRIPT.sub(_guard_script, m[0]), tex)


def _math_hats(m: re.Match) -> str:
    s = m.group(0)
    return re.sub(r"([A-Za-z])\u0302", r"\\hat{\1}", s) if "\u0302" in s else s


_AUX = ("main.aux", "main.toc", "main.out")


def _aux_state(outdir: str) -> tuple:
    state = []
    for f in _AUX:
        p = os.path.join(outdir, f)
        state.append(open(p, "rb").read() if os.path.exists(p) else None)
    return tuple(state)


def run_tex(outdir: str, max_passes: int = 5, seed: str = ""):
    """Run XeTeX one pass per tectonic process until the aux, toc and bookmark files are stable.

    Within one process tectonic keeps XeTeX's cache of glyph boxes from pass to pass, keyed by font number.
    Once the contents fill in, later passes load the fonts in another order, and a small font can get the
    boxes of a large one: a line with a 7 pt cross-reference got the height of a 54 pt chapter number.
    A fresh process for every pass has no such cache.

    With `seed` (a folder), the run starts from the aux, toc and bookmark files that the last good build of the
    volume left there, and leaves its own there. A volume with a small change then needs one pass, or two, in place
    of three: the passes still go on until the files are stable, so the result is the same."""
    for f in _AUX:
        p = os.path.join(outdir, f)
        if seed and os.path.exists(os.path.join(seed, f)):
            shutil.copyfile(os.path.join(seed, f), p)
        elif os.path.exists(p):
            os.remove(p)
    passes = 0
    while True:
        before = _aux_state(outdir)
        r = subprocess.run([*nice(), "tectonic", "-X", "compile", "--keep-logs", "--keep-intermediates", "-r", "0",
                            "main.tex"], cwd=outdir, capture_output=True, text=True)
        passes += 1
        if r.returncode or _aux_state(outdir) == before or passes >= max_passes:
            break
    if seed and r.returncode == 0:
        try:            # each file whole: another run may read the seed at the same time
            os.makedirs(seed, exist_ok=True)
            for f in _AUX:
                if os.path.exists(os.path.join(outdir, f)):
                    tmp = os.path.join(seed, f".{f}.{os.getpid()}.{threading.get_ident()}")
                    shutil.copyfile(os.path.join(outdir, f), tmp)
                    os.replace(tmp, os.path.join(seed, f))
        except OSError:
            pass        # the seed is a help: the next build makes all its passes
    toc = os.path.join(outdir, "main.toc")
    toc = open(toc, encoding="utf-8", errors="replace").read() if os.path.exists(toc) else ""
    aux = os.path.join(outdir, "main.aux")       # the page of each figure (\chbfigpage of chemistry3.sty)
    if os.path.exists(aux):
        toc += "\n" + "\n".join(budget.figure_marks(open(aux, encoding="utf-8", errors="replace").read()))
    for f in os.listdir(outdir):   # the intermediates are not part of the build
        if f.startswith("main.") and f not in ("main.tex", "main.pdf", "main.log", "main.epub"):
            os.remove(os.path.join(outdir, f))
    return r, passes, toc


_LOST = re.compile(r"Missing character: There is no (.+?) (?:\((U\+[0-9A-Fa-f]+)\) )?in font (.+?)!")
_SHIPPED = re.compile(r"(?<![\w\]\\])\[(\d+)(?=[\]\s{<])")


FOOT = 0.95 * 72.27 * 65536        # the lower margin of chemistry3.sty, in sp


def lost_lines(log: str) -> str:
    """The boxes that run over the foot of the page, as a message, or "". Such a box loses lines in print or covers the
    footer, and a reader does not see that a safety rule is missing. chemistry3.sty writes two kinds of lines into the
    log: \\chbsafetyend the page and the height of the last line of each safety box over the lower edge, and
    \\tcb@setbox the page of a part of any box that is higher than its room."""
    safety = [p for p, y in re.findall(r"^chbsafety (-?\d+) (-?\d+)", log, re.M) if int(y) < FOOT - 4 * 65536]
    boxes = re.findall(r"^chbboxover (-?\d+) ([\d.]+)pt", log, re.M)
    out = [f"a safety box runs over the foot of page {p}: its last lines are lost in print" for p in safety]
    out += [f"a box runs {float(h):.0f} pt over the foot of page {p}: lines of it are covered or lost"
            for p, h in boxes]
    return "\n".join(out)


def missing_letters(log: str) -> list[dict]:
    """The letters that the reader of the PDF sees as an empty box, from the text of main.log: for each letter and
    font, the count of the lines of XeTeX and the number of the last page that was ready at the first one, so the
    letter is on the next page or soon after. XeTeX breaks a line of its log after 79 characters."""
    out: dict[tuple[str, str], dict] = {}
    page, last = "", 0
    for m in re.finditer("Missing character: ", log):
        found = _LOST.match(log[m.start():m.start() + 600].replace("\n", ""))
        if not found or found[3] == "nullfont":     # TikZ sets a stray sign of a path in no font, and prints nothing
            continue
        for p in _SHIPPED.finditer(log, last, m.start()):
            page = p[1]
        last = m.start()
        letter, code, font = found[1], found[2] or "", found[3].split(":")[0]
        row = out.setdefault((letter, font), {"letter": letter, "code": code, "font": font, "count": 0,
                                              "after_page": page})
        row["count"] += 1
    return list(out.values())


BROKEN = "\N{REPLACEMENT CHARACTER}"       # what a reader sees in place of a letter that lost a byte


def broken_words(text: str, source: str = "") -> list[str]:
    """The places of a text where a letter is broken, each with a few signs around it. None when the Markdown that the
    text is from has the sign itself, as a page on the codes of letters can."""
    if BROKEN in source:
        return []
    return [" ".join(text[max(0, m.start() - 30):m.end() + 10].split()) for m in re.finditer(BROKEN, text)]


def broken_pages(pdf: str) -> list[int]:
    """The pages of a finished PDF whose text has a broken letter, from pdftotext. A figure can give one too, when its
    font does not say which letter a sign is, so the build only warns."""
    try:
        out = subprocess.run(["pdftotext", "-enc", "UTF-8", pdf, "-"], capture_output=True, timeout=300).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [n for n, page in enumerate(out.decode("utf-8", "replace").split("\f"), 1) if BROKEN in page]


def missing_text(letters: list[dict]) -> str:
    """The rows of missing_letters() as lines for the report of a build."""
    return "\n".join(f"the font {x['font']} has no {x['letter']}" + (f" ({x['code']})" if x["code"] else "")
                     + f", so the PDF has an empty box: {x['count']} times"
                     + (f", the first after page {x['after_page']}" if x["after_page"] else "") for x in letters)


def cover(book: Book, vol: Volume, outdir: str, version: str) -> bytes:
    """Draw cover.png into outdir, and give back the bytes of the same cover with @VERSION@ in place of the version,
    for the key of the book (bookstore.output_key): the edition is the only text of the cover that a release
    changes."""
    import tempfile
    s = book.s
    args = (vol, book.series.title, book.series.author, s("book.volume", code=vol.code))
    cover_png(*args, s("book.edition", version=version), os.path.join(outdir, "cover.png"), level=level_name(s, vol))
    with tempfile.TemporaryDirectory() as tmp:
        p = cover_png(*args, s("book.edition", version="@VERSION@"), os.path.join(tmp, "c.png"),
                      level=level_name(s, vol))
        return open(p, "rb").read()


def prepare(book: Book, vol: Volume, md: str, outdir: str, version: str, date: str,
            log: list[str] | None = None, draft: bool = False) -> tuple[dict, dict]:
    """Write the LaTeX source of a volume into outdir: body.tex (pandoc and the fixes for XeTeX), main.tex, the
    style files and the cover. Give back the info for the report, and the sources for the key of the book
    (bookstore.output_key), with the version and the date left out of main.tex and of the cover. A draft (one
    chapter, chb build --draft) has no cover."""
    os.makedirs(outdir, exist_ok=True)
    t0 = time.time()
    open(os.path.join(outdir, "body.md"), "w").write(md)
    body = pandoc_latex(md, log, YOUNG_LINE if young(vol) else None)
    # a long Lean term in a code block: let fvextra break it at any character
    body = body.replace("\\begin{verbatim}", "\\begin{Verbatim}[breaklines=true,breakanywhere=true,fontsize=\\small]")
    body = body.replace("\\end{verbatim}", "\\end{Verbatim}")
    broken = broken_words(body, md)
    t1 = time.time()
    fb = Fallback(keep=LANG_LETTERS.get(vol.lang, ""))
    body = fb.apply(body)
    body = brace_scripts(body)
    body = break_names(body)
    body = code_letters(body)
    # ⧺ (concatenation) is absent from Libertinus Math; in mathematics it is drawn as two overlapping plus signs
    body = re.sub(r"(?<!\}\{)⧺", lambda m: r"\mathbin{+\mkern-10mu+}", body)
    # the outer joins ⟕ ⟖ ⟗ are absent from Libertinus Math; in mathematics they come from STIX Two Math
    body = re.sub(r"(?<!\}\{)([⟕⟖⟗])", lambda m: r"\mathbin{\text{\chbfbC " + m.group(1) + "}}", body)
    # so is the diamond operator ⋄ (\diamond, U+22C4); as a bare subscript (the diamond norm, `\|X\|_\diamond`)
    # the replacement needs braces, or TeX stops with "Missing { inserted"
    body = re.sub(r"(?<!\\)([_^])\s*\\diamond(?![a-zA-Z])", lambda m: m.group(1) + r"{\text{\chbfbC ⋄}}", body)
    body = re.sub(r"\\diamond(?![a-zA-Z])", lambda m: r"\mathbin{\text{\chbfbC ⋄}}", body)
    # a combining circumflex (U+0302) after a letter in mathematics, as in N̂, has no glyph there: it is \hat
    body = re.sub(r"\\\((.*?)\\\)|\\\[(.*?)\\\]", _math_hats, body, flags=re.S)
    body = guard_scripts(body)
    code = codestyle.latex()
    open(os.path.join(outdir, "body.tex"), "w").write(body)
    open(os.path.join(outdir, "main.tex"), "w").write(main_tex(book, vol, version, date, draft))
    for f in ("chemistry3.sty", "chemistry3-child.sty") if young(vol) else ("chemistry3.sty",):
        shutil.copy(asset("tex", f), outdir)
    open(os.path.join(outdir, "chbcode.tex"), "w").write(code)
    for f in LANG_FILES.get(vol.lang, []):
        shutil.copy(asset("tex", f), outdir)
    parts = {"tex/body.tex": body, "tex/main.tex": main_tex(book, vol, "@VERSION@", "@DATE@", draft),
             "tex/chbcode.tex": code, "tex/files": ",".join(LANG_FILES.get(vol.lang, [])),
             "cover": b"" if draft else cover(book, vol, outdir, version)}
    info = {"pandoc_s": round(t1 - t0, 1), "missing_glyphs": dict(sorted(fb.missing.items(), key=lambda x: -x[1]))}
    if broken:
        info["broken_letters"] = broken
    return info, parts


def compile_pdf(book: Book, vol: Volume, outdir: str, seed: str = "", record: bool = True) -> dict:
    """Run tectonic on the source that prepare() wrote: main.pdf, its pages, and the page counts for the budget
    check (not with `record=False`: a draft has one chapter)."""
    info: dict = {}
    t2 = time.time()
    r, passes, toc = run_tex(outdir, seed=seed)
    info["tectonic_s"] = round(time.time() - t2, 1)
    info["passes"] = passes
    info["ok"] = r.returncode == 0
    if r.returncode:
        info["error"] = (r.stdout + r.stderr)[-6000:]
    logp = os.path.join(outdir, "main.log")
    if os.path.exists(logp):
        with open(logp, encoding="utf-8", errors="replace") as f:
            log = f.read()
        if lost := missing_letters(log):
            info["missing_letters"] = lost
        if text := lost_lines(log):
            info["ok"] = False
            info["error"] = "\n".join(x for x in (info.get("error"), text) if x)
    pdfp = os.path.join(outdir, "main.pdf")
    if os.path.exists(pdfp):
        info["pdf"] = pdfp
        if n := pdf_pages(pdfp):
            info["pages"] = n
        if found := broken_pages(pdfp):
            info["broken_pages"] = found
        if record and r.returncode == 0 and info.get("pages") and vol.lang == "en":
            budget.record(book.root, vol, toc, info["pages"])   # for the budget check (B001, B002)
    return info


def build(book: Book, vol: Volume, md: str, outdir: str, version: str, date: str, pdf: bool = True,
          seed: str = "") -> dict:
    """prepare() and, with `pdf`, compile(): the LaTeX source and the PDF of a volume in outdir."""
    info, _ = prepare(book, vol, md, outdir, version, date)
    if pdf:
        info.update(compile_pdf(book, vol, outdir, seed))
    return info


def pdf_pages(path: str) -> int:
    """The number of pages of a PDF: from `pdfinfo` of poppler, else from the page objects in the file, else 0."""
    try:
        out = subprocess.run(["pdfinfo", path], capture_output=True, text=True, timeout=60).stdout
        for line in out.splitlines():
            if line.startswith("Pages:"):
                return int(line.split()[-1])
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    try:
        data = open(path, "rb").read()
    except OSError:
        return 0
    return len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", data))
