"""The page budgets of the chapters and the volumes (B001, B002).

chapter.yaml and volume.yaml give a budget in pages. The check compares the pages with the budget: a warning at
more than 10 percent over, a fault at more than 25 percent over. Only pages that come from a build can give a fault:
an estimate from the words more than 10 percent over is a warning, because the words of a page vary from volume to
volume (a school chapter with many figures has fewer words on a page).

Each PDF build reads the page where each chapter starts from the table of contents and keeps the pages of each
chapter with a hash of its source and its size in words: in .cache/pages/<code>.json of the handbook, and in a store
of the user that all the clones of the handbook on the computer share ($CHB_PAGES_DIR, else
$XDG_CACHE_HOME/chb/pages, else ~/.cache/chb/pages). So a new clone, a new worktree and the clone of `chb publish` know
the pages of the last build. The check takes the pages of a chapter:

1. counted in a build of the same source, when a build had the same hash of the chapter;
2. else scaled from the last count of the chapter, by its words now and its words at that count: a change of a
   chapter after its build keeps a count that follows the change;
3. else an estimate from the text: its words, with each display and each figure counted as some words, divided by
   the words of a page that the builds measured (of the volume, else of any volume, else PER_PAGE).

The message of the check says which way it took. 1 and 2 can give a fault; 3 gives a warning.

A build also keeps the pages of the chapter that have a figure ("figures"), for the figure bar (figbar.py). They hold
only for the same source, because a change of the text moves the figures. It keeps the pages of the text too ("text"):
the opening, the sections and the labs, to the page where the last section ends.
"""

from __future__ import annotations

import json
import os
import re
import time

from .content import _line_of, source_hash

WARN, FAIL = 1.10, 1.25
DISPLAY, FIGURE = 40, 200       # the words of a display and of a figure, for the estimate
PER_PAGE = 500                  # the words of a page before a build measures them (builds give 450 to 550)
KEEP = 20                       # the counts of each chapter that the store keeps

_ENTRY = re.compile(r"^\\contentsline \{chapter\}\{(.*)\}\{([^{}]*)\}\{[^{}]*\}%?\s*$")
_FIGPAGE = re.compile(r"^\\chbfigpage\s*\{[^{}]*\}\{(\d+)\}\s*$")     # the pages of the chapters are arabic
_TEXTPAGE = re.compile(r"^\\chbtextpage\s*\{(\d+)\}\{(\d+)\}\s*$")       # the page where the text of a chapter ends
_NUM = re.compile(r"\\numberline \{([^{}]*)\}")


def units(ch, files=None) -> int:
    """The size of a chapter (or of some of its files) in words, with each display and each figure counted as some
    words."""
    n = 0
    for f in ch.files if files is None else files:
        n += len(re.findall(r"[^\W_]+", f.body))
        n += DISPLAY * (f.body.count("$$") // 2)
        n += FIGURE * len(re.findall(r"^:::+\s*figure\b", f.body, re.M))
    return n


def chapter_hash(ch) -> str:
    return source_hash("\0".join(f.text for f in ch.files))


def toc_spans(toc: str, total: int) -> dict[str, tuple[int, int]]:
    """The first page of each numbered chapter from main.toc, and its pages: from its first page to the first page of
    the next entry of the contents at the level of chapters, or to the last page of the book."""
    entries = []
    for ln in toc.split("\n"):
        m = _ENTRY.match(ln.strip())
        if m:
            num = _NUM.search(m.group(1))
            entries.append((num.group(1).strip() if num else "", m.group(2).strip()))
    out = {}
    for k, (num, page) in enumerate(entries):
        if not num.isdigit() or not page.isdigit():
            continue
        nxt = next((int(p) for _, p in entries[k + 1:] if p.isdigit()), total + 1)
        out[num] = (int(page), max(nxt - int(page), 1))
    return out


def toc_pages(toc: str, total: int) -> dict[str, int]:
    """The pages of each numbered chapter from main.toc."""
    return {n: pages for n, (_, pages) in toc_spans(toc, total).items()}


def figure_marks(aux: str) -> list[str]:
    """The lines of main.aux that give the page of a figure (\\chbfigpage of tex/chemistry3.sty) or the page where the
    text of a chapter ends (\\chbtextpage)."""
    return [ln for ln in aux.split("\n") if _FIGPAGE.match(ln) or _TEXTPAGE.match(ln)]


def path(root: str, code: str) -> str:
    return os.path.join(root, ".cache", "pages", f"{code}.json")


def store_dir() -> str:
    """The store of the pages that all the clones of the handbook share."""
    d = os.environ.get("CHB_PAGES_DIR")
    if d:
        return d
    return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "chb", "pages")


def _write(p: str, data: dict):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, p)


def record(root: str, vol, toc: str, total: int):
    """Write the pages of a volume after a build: to .cache/pages of the handbook and to the shared store. toc is the
    text of main.toc, with the marks of the figures (figure_marks()) after it; each chapter keeps the numbers of its
    pages that have a figure, from 1, and the number of pages of its text, when there are marks."""
    spans = toc_spans(toc, total)
    figs = sorted({int(m.group(1)) for m in map(_FIGPAGE.match, toc.split("\n")) if m})
    ends = {m.group(1): int(m.group(2)) for m in map(_TEXTPAGE.match, toc.split("\n")) if m}
    now = int(time.time())
    chapters = {}
    for ch in vol.chapters:
        n = str(ch.num)
        if n in spans:
            first, pages = spans[n]
            chapters[n] = {"pages": pages, "units": units(ch), "hash": chapter_hash(ch), "at": now}
            if figs:
                chapters[n]["figures"] = [p - first + 1 for p in figs if first <= p < first + pages]
            if n in ends:
                chapters[n]["text"] = min(max(ends[n] - first + 1, 1), pages)
                chapters[n]["text_units"] = units(ch, ch.text_files)
    data = {"pages": total, "hash": volume_hash(vol), "chapters": chapters}
    _write(path(root, vol.code), data)
    try:
        sp = os.path.join(store_dir(), f"{vol.code}.json")
        st = _load_file(sp)
        for n, c in chapters.items():
            old = [x for x in st.setdefault("chapters", {}).get(n, []) if x.get("hash") != c["hash"]]
            st["chapters"][n] = (old + [c])[-KEEP:]
        vols = [x for x in st.get("volumes", []) if x.get("hash") != data["hash"]]
        st["volumes"] = (vols + [{"pages": total, "hash": data["hash"], "at": now}])[-KEEP:]
        _write(sp, st)
    except OSError:
        pass        # the store is a help; the count in .cache/pages is enough for this clone


def volume_hash(vol) -> str:
    return source_hash("\0".join(chapter_hash(ch) for ch in vol.chapters))


def _load_file(p: str) -> dict:
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _load(root: str, code: str) -> dict:
    return _load_file(path(root, code))


def counts(root: str, code: str) -> tuple[dict[str, list[dict]], list[dict]]:
    """The counts of the chapters (number: counts, the last one last) and of the volume, from .cache/pages and the
    store."""
    local, st = _load(root, code), _load_file(os.path.join(store_dir(), f"{code}.json"))
    chs: dict[str, list[dict]] = {}
    for n, xs in (st.get("chapters") or {}).items():
        chs[n] = [x for x in xs if isinstance(x, dict) and x.get("pages") and x.get("hash")]
    for n, x in (local.get("chapters") or {}).items():
        if isinstance(x, dict) and x.get("pages") and x.get("hash"):
            xs = chs.setdefault(n, [])
            if not any(y.get("hash") == x["hash"] for y in xs):
                xs.append(x)
    for xs in chs.values():
        xs.sort(key=lambda x: x.get("at", 0))
    vols = [x for x in st.get("volumes") or [] if isinstance(x, dict)]
    if local.get("pages") and local.get("hash"):
        vols.append({"pages": local["pages"], "hash": local["hash"]})
    return chs, vols


def per_page(root: str, code: str, codes: list[str]) -> float:
    """The words of a page measured by the builds of the volume, else of any volume, else the default."""
    for c in [code] + [x for x in codes if x != code]:
        chs, _ = counts(root, c)
        last = [xs[-1] for xs in chs.values() if xs]
        u = sum(x.get("units", 0) for x in last)
        p = sum(x.get("pages", 0) for x in last)
        if u and p:
            return u / p
    return PER_PAGE


def pages_of(ch, known: list[dict], wpp: float) -> tuple[float, str, bool]:
    """The pages of a chapter, how the check knows them, and whether they come from a build."""
    h = chapter_hash(ch)
    for k in reversed(known):
        if k.get("hash") == h:
            return float(k["pages"]), "counted in the last build", True
    u = units(ch)
    last = known[-1] if known else None
    if last and last.get("units"):
        return (last["pages"] * u / last["units"],
                f"scaled from the {last['pages']} pages of its last build by its words", True)
    return u / wpp, "estimated from the words", False


def text_pages_of(ch, known: list[dict], pages: float, how: str) -> tuple[float, str]:
    """The pages of the text of a chapter (its opening, sections and labs) and how the count knows them. pages and how
    are those of the whole chapter: they give the text its part by the words when no build counted the text."""
    h, u = chapter_hash(ch), units(ch, ch.text_files)
    for k in reversed(known):
        if k.get("hash") == h and k.get("text"):
            return float(k["text"]), "counted in the last build"
    last = known[-1] if known else None
    if last and last.get("text") and last.get("text_units"):
        return (last["text"] * u / last["text_units"],
                f"scaled from the {last['text']} pages of its last build by its words")
    if ch.text_files == ch.files:
        return pages, how
    return pages * u / max(units(ch), 1), f"{how}, and the part of the text by its words"


def bare_pages(ch, known: list[dict]) -> list[int] | None:
    """The pages of the text of a chapter that have no figure, from a build of the same source, or None."""
    h = chapter_hash(ch)
    k = next((k for k in reversed(known) if k.get("hash") == h and "figures" in k and k.get("text")), None)
    return sorted(set(range(1, int(k["text"]) + 1)) - set(k["figures"])) if k else None


def _judge(diags, rel: str, line: int, code: str, what: str, pages: float, budget: int, how: str,
           built: bool):
    if budget <= 0:
        return
    over = pages / budget
    n = round(pages)
    msg = f"{what} has {n} pages ({how}), {round(100 * (over - 1))}% over its budget of {budget}"
    if over > FAIL and built:
        diags.fault(rel, line, 1, code, msg, "cut, or split the chapter")
    elif over > FAIL:
        diags.warn(rel, line, 1, code, msg, "build the volume to count the pages")
    elif over > WARN:
        diags.warn(rel, line, 1, code, msg)


def check(root: str, vol, codes: list[str], diags):
    """B001 for each chapter of the volume and B002 for the volume."""
    chs, vols = counts(root, vol.code)
    wpp = per_page(root, vol.code, codes)
    total, all_counted = 0.0, bool(vol.chapters)
    for ch in vol.chapters:
        pages, how, built = pages_of(ch, chs.get(str(ch.num), []), wpp)
        all_counted = all_counted and how.startswith("counted")
        total += pages
        _judge(diags, ch.yaml_rel, _line_of(root, ch.yaml_rel, "budget"), "B001", f"chapter {ch.num}", pages,
               ch.budget, how, built)
    h = volume_hash(vol)
    whole = next((x for x in reversed(vols) if x.get("hash") == h), None) if all_counted else None
    if whole:
        total, how, built = float(whole["pages"]), "counted in the last build", True
    else:
        how, built = "estimated from the words", False
    _judge(diags, vol.yaml_rel, _line_of(root, vol.yaml_rel, "budget"), "B002", f"the volume {vol.code}", total,
           vol.budget, how, built)
