"""The works cited: refs/<key>.yaml, one file for each work.

    key: axler2024
    type: book            # book | article | inproceedings | thesis | report | standard | software | web | chapter
    authors: [Sheldon Axler]
    last_names: []        # the last names, when they are not the last words of the authors
    title: Linear Algebra Done Right
    edition: 4
    publisher: Springer
    school: ""            # the university of a thesis
    year: 2024
    venue: ""             # the journal or the proceedings of an article; journal and booktitle are other names for it
    volume: ""
    number: ""            # the issue, printed after the volume
    pages: ""
    doi: ""
    url: ""
    isbn: ""
    note: ""              # one sentence on what the reader gets from the work, printed in each chapter that cites it
    uses:                 # what one chapter takes from the work, printed in that chapter alone
      P1/08: The covalent radii and the electron affinities.

These fields are allowed and not printed: series (the series of a book), address (of the publisher), version and
commit (of software), accessed (the date a web page was read) and open (the work is free to read). `chb check` warns
on any other field (R006), on a chapter of uses in another form than P1/08, and on a note that speaks of one chapter
("For P1, Chapter 8, ..."), because a note is printed in every chapter that cites the work.

Pandoc prints two hyphens as an en dash and three as an em dash, and the site has no dash: `chb check` gives a fault
for them in a field that is printed (R006). A report number as ECN-W--12-040 has one hyphen there. In a doi and a url
they stay as they are.

A citation in the text is [@axler2024], [@axler2024, Chapter 3] or [@axler2024; @strang2023]. It prints as
"[Axler 2024, Chapter 3]" and links to the entry in the works cited at the end of the chapter.
"""

from __future__ import annotations

import glob
import os
import re
from dataclasses import dataclass, field

from . import yamls as yaml

CITE = re.compile(r"\[@([A-Za-z][A-Za-z0-9_+-]*)((?:\s*;\s*@[A-Za-z][A-Za-z0-9_+-]*)*)(?:,\s*([^\]]+))?\]")


def _ordinal(n, s=None) -> str:
    """4th, or in another language the form of its strings (cite.ordinal)."""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return str(n)
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return _strings(s)("cite.ordinal", number=n, suffix=suf)


def _strings(s=None):
    """The strings of the book, or English."""
    if s is not None:
        return s
    from .strings import Strings
    global _ENGLISH
    if _ENGLISH is None:
        _ENGLISH = Strings("en")
    return _ENGLISH


_ENGLISH = None


_SUFFIX = re.compile(r"(?<= )(?P<name>\S+?)(?:,? (?:Jr|Sr|II|III|IV)| V)\.?$")
_BODY = re.compile(r"\b(?:Agency|Administration|Association|Authority|Bureau|Commission|Committee|Consortium|Council|"
                   r"Department|Foundation|Institute|Laboratory|Ministry|Organi[sz]ation|Program|Society|Survey|"
                   r"University)\b")


def _last(name: str) -> str:
    """The last name of an author as the short form has it: Porco of John A. Porco Jr., and the whole name of an
    organisation, as U.S. Geological Survey. An entry with another last name gives last_names."""
    name = _SUFFIX.sub(r"\g<name>", name.strip())
    if "," in name:
        return name.split(",")[0].strip()
    parts = name.split()
    # keep particles with the last name: de Bruijn, van der Waerden, do Carmo
    for i, p in enumerate(parts[:-1]):
        if p in ("de", "van", "von", "der", "do", "da", "di", "le", "la") and i > 0:
            return " ".join(parts[i:])
    if _BODY.search(name):
        return name
    return parts[-1] if parts else name


FIELDS = frozenset(("key", "type", "authors", "last_names", "title", "edition", "publisher", "school", "year",
                    "venue", "journal", "booktitle", "volume", "number", "pages", "doi", "url", "isbn", "note",
                    "uses", "series", "address", "version", "commit", "accessed", "open"))


PRINTED = ("authors", "last_names", "title", "edition", "publisher", "school", "year", "venue", "journal", "booktitle",
           "volume", "number", "pages", "note", "uses")
_USE = re.compile(r"[A-Z]\d{0,2}/\d\d")                     # the key of uses: a volume and a chapter, P1/08
_ONE_CHAPTER = re.compile(r"\b(?:[Ff]or|[Ii]n) [A-Z]\d{1,2}, Chapters? \d+")
_KEY = re.compile(r"\b[a-z][a-z-]+\d{4}[a-z]*\b")
_DASH = re.compile("-{2,}|[\u2013\u2014]")


@dataclass
class Ref:
    key: str
    data: dict = field(default_factory=dict)
    path: str = ""

    def get(self, k: str) -> str:
        v = self.data.get(k)
        return "" if v is None else str(v).strip()

    @property
    def authors(self) -> list[str]:
        a = self.data.get("authors") or []
        return [str(x) for x in (a if isinstance(a, list) else [a])]

    @property
    def short(self) -> str:
        """Axler 2024; Hardy and Wright 2008; Graham et al. 1994."""
        return self.short_in()

    def short_in(self, s=None) -> str:
        """The short form in the words of the strings `s` of a book (English when None)."""
        w = _strings(s)
        a = self.authors
        # an entry may give the last names when the rule of _last cannot find them
        last = [str(x) for x in (self.data.get("last_names") or [])]
        last += [_last(x) for x in a[len(last):]]
        if not a:
            who = self.get("publisher") or self.key
        elif len(a) == 1:
            who = last[0]
        elif len(a) == 2:
            who = w("cite.two", first=last[0], second=last[1])
        else:
            who = w("cite.many", first=last[0])
        y = self.get("year")
        return f"{who} {y}".strip()

    def use(self, chapter: str) -> str:
        """What the chapter "P1/08" takes from the work: its line of `uses`, or nothing."""
        uses = self.data.get("uses")
        return str(uses.get(chapter) or "").strip() if isinstance(uses, dict) else ""

    def cite(self, s=None, chapter: str = "") -> str:
        """The entry in a list of references, in Markdown, in the words of the strings `s` (English when None), with
        the note of the work and what the chapter "P1/08" takes from it."""
        w = _strings(s)
        d = self.get
        a = self.authors
        who = w("cite.two", first=", ".join(a[:-1]), second=a[-1]) if len(a) > 1 else (a[0] if a else "")
        title = d("title")
        t = d("type") or "article"
        parts = [who + "." if who else ""]
        if t in ("book", "thesis", "report", "standard", "software"):
            parts.append(f"*{title}*.")
            if d("edition"):
                parts.append(w("cite.edition", ordinal=_ordinal(d("edition"), w)))
            if t == "thesis" and d("school"):
                parts.append(w("cite.thesis", school=d("school")))
            pub = d("publisher")
            parts.append(", ".join(x for x in (pub, d("year")) if x) + ".")
        else:
            parts.append(f"{title}.")
            venue = d("venue") or d("journal") or d("booktitle")
            if venue:
                v = f"*{venue}*"
                if d("volume"):
                    v += f" {d('volume')}"
                    if d("number"):
                        v += f"({d('number')})"
                if d("pages"):
                    v += f", {d('pages')}"
                parts.append(v + f", {d('year')}." if d("year") else v + ".")
            elif d("year"):
                parts.append(d("year") + ".")
        if d("doi"):
            shown = d("doi").replace("--", "\\-\\-")              # pandoc makes an en dash of two hyphens
            parts.append(f"[doi:{shown}](https://doi.org/{d('doi')}).")
        elif d("url"):
            parts.append(f"<{d('url')}>.")
        for text in (d("note"), self.use(chapter)):
            if text:
                parts.append(text if text.endswith(".") else text + ".")
        return " ".join(p for p in parts if p)


class Refs:
    def __init__(self, root: str):
        self.root = root
        self.refs: dict[str, Ref] = {}
        self.errors: list[str] = []
        for p in sorted(glob.glob(os.path.join(root, "*.yaml"))):
            key = os.path.basename(p)[:-5]
            try:
                data = yaml.safe_load(open(p, encoding="utf-8")) or {}
            except yaml.YAMLError as e:
                self.errors.append(f"{p}: {e}")
                continue
            if str(data.get("key") or key) != key:
                self.errors.append(f"{p}: the key {data.get('key')} is not the name of the file")
            self.refs[key] = Ref(key, data, p)

    def __contains__(self, k: str) -> bool:
        return k in self.refs

    def get(self, k: str) -> Ref | None:
        return self.refs.get(k)

    def check(self, r: Ref) -> list[tuple[int, str]]:
        """The problems of a record, each with its line in the file (1 when it has none)."""
        out = []
        for k in ("title", "year"):
            if not r.get(k):
                out.append((1, f"{r.key}: no {k}"))
        if not r.authors and r.get("type") not in ("standard", "software", "web"):
            out.append((1, f"{r.key}: no authors"))
        if not (r.get("doi") or r.get("url") or r.get("isbn") or r.get("publisher")):
            out.append((1, f"{r.key}: no doi, url, isbn or publisher"))
        lines = open(r.path, encoding="utf-8").read().split("\n") if r.path else []
        for k in r.data:
            if str(k) not in FIELDS:
                line = next((n for n, ln in enumerate(lines, 1) if ln.startswith(f"{k}:")), 1)
                out.append((line, f"{r.key}: the field {k} is not in the schema of refs/, so chb does not print it"))
        uses = r.data.get("uses")
        top = next((n for n, ln in enumerate(lines, 1) if ln.startswith("uses:")), 1)
        if uses is not None and not isinstance(uses, dict):
            out.append((top, f"{r.key}: uses is not a map from a chapter to a sentence, as P1/08: The radii."))
        for k, v in uses.items() if isinstance(uses, dict) else ():
            line = next((n for n, ln in enumerate(lines, 1) if ln.strip().startswith(f"{k}:")), top)
            if not _USE.fullmatch(str(k)):
                out.append((line, f"{r.key}: {k} in uses is not a volume and a chapter with two digits, as P1/08"))
            elif not isinstance(v, str) or not v.strip():
                out.append((line, f"{r.key}: uses has no sentence for {k}"))
        for k in ("note", "uses"):
            texts = [r.get(k)] if k == "note" else [str(v) for v in uses.values()] if isinstance(uses, dict) else []
            for key in dict.fromkeys(w for t in texts for w in _KEY.findall(t) if w in self.refs):
                head = next((n for n, ln in enumerate(lines, 1) if ln.startswith(f"{k}:")), 1)
                line = next((n for n, ln in enumerate(lines, 1) if n >= head and key in ln), head)
                out.append((line, f"{r.key}: the {k} prints the key {key} as it stands; write "
                                  f"{self.refs[key].short}"))
        m = _ONE_CHAPTER.search(r.get("note"))
        if m:
            line = next((n for n, ln in enumerate(lines, 1) if ln.startswith("note:")), 1)
            out.append((line, f"{r.key}: the note says {m.group(0)!r}, and each chapter that cites the work prints the "
                              "note; put this part under uses, as P1/08: The radii."))
        return out

    def dashes(self, r: Ref) -> list[tuple[int, str]]:
        """The printed fields of a record with two hyphens or a dash, each with its line in the file."""
        lines = open(r.path, encoding="utf-8").read().split("\n") if r.path else []
        out = []
        for k in PRINTED:
            v = r.data.get(k)
            if isinstance(v, dict):
                v = list(v.values())
            text = "\n".join(map(str, v)) if isinstance(v, list) else str(v or "")
            m = _DASH.search(text)
            if not m:
                continue
            top = next((n for n, ln in enumerate(lines, 1) if ln.startswith(f"{k}:")), 1)
            rest = range(top + 1, len(lines) + 1)        # up to the next field
            end = next((n for n in rest if re.match(r"[^\s#-]", lines[n - 1])), len(lines) + 1)
            line = next((n for n in range(top, end) if m.group(0) in lines[n - 1]), top)
            out.append((line, f"the field {k} has {m.group(0)!r}, which prints as a dash"))
        return out
