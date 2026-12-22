"""`chb substances --compare`: each record against the public records that its `sources` name.

- D012: a value of the record that its public record does not have.

| Source | Compared | Terms |
| --- | --- | --- |
| PubChem | the formula, the charge, the InChIKey, and the CAS number among the synonyms | only compared, never copied |
| ChEBI | the formula and the InChIKey | CC BY 4.0 |
| Wikidata | the InChIKey, the CAS number, and the numbers of PubChem and ChEBI | CC0 |
| COD | the formula of the crystal structure | CC0 |
| Annex VI of CLP, in Cellar | the CAS number, the signal word, the pictograms, the statements | reuse with source |

A difference is a fault, until a person looks at it and writes the reason in `differs` of the record. A public record
that has no value to compare is a listed item. A CAS number that PubChem does not list is only a warning, because its
synonyms come from many depositors.

chb reads only addresses that the robots file of the site leaves open for tools, and waits as long as the file asks:
PubChem at `/rest/pug_view/` and not at `/rest/pug/`, and Wikidata at `/wiki/Special:EntityData/` and not at `/w/`.
Cellar is the store of the Publications Office of the European Union for people and for machines, and its robots file
(https://op.europa.eu/robots.txt) leaves `/resource/` open; the pages of EUR-Lex ask for a person, so chb does not read
them. PubChem and Wikidata give one record for each request. The answers are kept in $XDG_CACHE_HOME/chb/sources (or
~/.cache/chb/sources), so a second run asks only for the records that it does not have. `--fresh` asks for each record
again. The requests name no person.
"""

from __future__ import annotations

import gzip
import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from . import formula as chem
from .substances import Substance
from .verify import atoms_of

AGENT = "Mozilla/5.0 (compatible; research-script)"
PAUSE = 1.0         # seconds between two requests
# the sites whose robots file asks for a longer pause (Crawl-delay), read on 2026-12-22; Cellar names no pause, but its
# file is large
PAUSES = {"pubchem.ncbi.nlm.nih.gov": 5.0, "www.ebi.ac.uk": 10.0, "publications.europa.eu": 5.0}
TRIES = 5
CLP_TEXT = "02008R1272-20260701"        # the consolidated text of the CLP Regulation that the records cite
CLP_URL = f"http://publications.europa.eu/resource/celex/{CLP_TEXT}"
CLP_PAGE = f"https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:{CLP_TEXT}"      # for a person
PUBCHEM = "https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{}/JSON?heading=Names+and+Identifiers"
CHEBI = "https://www.ebi.ac.uk/chebi/backend/api/public/compounds/?chebi_ids="
WIKIDATA = "https://www.wikidata.org/wiki/Special:EntityData/{}.json"
# the properties of an item of Wikidata
PROPERTIES = dict(zip(("inchikey", "cas", "pubchem", "chebi"), "P235 P231 P662 P683".split(), strict=True))
COD = "https://www.crystallography.net/cod/{}.cif"
_STATEMENT = re.compile(r"EUH\d{3}[A-Z]?|H\d{3}(?:i|FD|Fd|Df|fd|D|F|d|f)?")


class CompareError(RuntimeError):
    """A source gives no answer."""


class NoRecord(CompareError):
    """A source has no record with this number."""


def fetch(url: str, headers: dict | None = None) -> bytes:
    """The answer of a source. It waits before each request, and longer after an error or when the source asks."""
    wait, last = PAUSES.get(urllib.parse.urlsplit(url).hostname or "", PAUSE), ""
    for _ in range(TRIES):
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT, **(headers or {})})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (400, 404):
                raise NoRecord(f"{url[:120]} gives no answer: {last}") from None
            if e.code in (401, 403):
                break
            after = e.headers.get("Retry-After", "")
            wait = min(max(5 * wait, int(after) if after.isdigit() else 0), 120)
        except OSError as e:
            last, wait = str(e), min(5 * wait, 120)
    raise CompareError(f"{url[:120]} gives no answer: {last}")


def batches(items: list, size: int):
    for k in range(0, len(items), size):
        yield items[k:k + size]


# ------------------------------------------------------------------ the cache

def kept_at(name: str, i: str) -> str:
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(base, "chb", "sources", name, f"{i}.gz")


def kept(name: str, i: str) -> bytes | None:
    """The answer that an earlier run kept, or None."""
    try:
        with gzip.open(kept_at(name, i)) as f:
            return f.read()
    except (OSError, EOFError):     # not there, or cut short
        return None


def keep(name: str, i: str, raw: bytes) -> None:
    path = kept_at(name, i)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(f"{path}.{os.getpid()}", "wb") as f:
        f.write(raw)
    os.replace(f"{path}.{os.getpid()}", path)


def one_by_one(name: str, url: str, ids: list[str], fresh: bool):
    """(number, answer) for each number that the source has, with one request for each answer that is not kept."""
    for i in ids:
        raw = None if fresh else kept(name, i)
        if raw is None:
            try:
                raw = fetch(url.format(i))
            except NoRecord:
                continue
            keep(name, i, raw)
        yield i, raw


# ------------------------------------------------------------------ the sources: {number: values}

def pubchem(ids: list[str], fresh: bool = False) -> dict[str, dict]:
    """The part "Names and Identifiers" of each compound. The formula and the key are the ones that PubChem computes.
    The CAS numbers are those of "CAS" and "Depositor-Supplied Synonyms", so not those of "Removed Synonyms"."""
    out = {}
    for i, raw in one_by_one("pubchem", PUBCHEM, ids, fresh):
        record = json.loads(raw)["Record"]
        own = {x["ReferenceNumber"] for x in record.get("Reference", ()) if x.get("SourceName") == "PubChem"}
        found: dict[str, list[tuple[bool, str]]] = {}
        todo = list(record.get("Section", ()))
        while todo:
            s = todo.pop()
            todo += s.get("Section", ())
            for x in s.get("Information", ()):
                found.setdefault(s["TOCHeading"], []).extend(
                    (x.get("ReferenceNumber") in own, v["String"]) for v in x["Value"].get("StringWithMarkup", ()))
        formula = next((v for mine, v in found.get("Molecular Formula", ()) if mine), "")
        m = re.search(r"([+-])(\d*)$", formula)
        names = [v for k in ("CAS", "Depositor-Supplied Synonyms") for _, v in found.get(k, ())]
        out[i] = {"atoms": atoms_of(formula) or None, "charge": int(m[1] + (m[2] or "1")) if m else 0,
                  "inchikey": {v for mine, v in found.get("InChIKey", ()) if mine},
                  "cas": {v for v in names if re.fullmatch(r"\d+-\d\d-\d", v)}}
    return out


def chebi(ids: list[str], fresh: bool = False) -> dict[str, dict]:
    got = {} if fresh else {i: raw for i in ids if (raw := kept("chebi", i)) is not None}
    for part in batches([i for i in ids if i not in got], 40):
        for i, x in json.loads(fetch(CHEBI + ",".join(part))).items():
            got[i.removeprefix("CHEBI:")] = raw = json.dumps(x).encode()
            keep("chebi", i.removeprefix("CHEBI:"), raw)
    out = {}
    for i, raw in got.items():
        d = json.loads(raw).get("data") or {}
        c, key = d.get("chemical_data") or {}, (d.get("default_structure") or {}).get("standard_inchi_key")
        out[i] = {"atoms": atoms_of(c.get("formula") or "") or None, "inchikey": {key} if key else set()}
    return out


def wikidata(ids: list[str], fresh: bool = False) -> dict[str, dict]:
    def values(x, p):
        snaks = [c["mainsnak"] for c in (x.get("claims") or {}).get(p, ()) if c.get("rank") != "deprecated"]
        return {s["datavalue"]["value"] for s in snaks if "datavalue" in s}

    out = {}
    for i, raw in one_by_one("wikidata", WIKIDATA, ids, fresh):
        x = json.loads(raw)["entities"].get(i)
        if x is not None:       # an item that was joined to another one answers with the number of that item
            out[i] = {k: values(x, p) for k, p in PROPERTIES.items()}
    return out


def cod(ids: list[str], fresh: bool = False) -> dict[str, dict]:
    out = {}
    for i, raw in one_by_one("cod", COD, ids, fresh):
        m = re.search(r"^_chemical_formula_sum\s+(?:'([^']*)'|(\S+))", raw.decode("utf-8", "replace"), re.M)
        out[i] = {"atoms": atoms_of((m[1] or m[2]).replace(" ", "")) if m else None}
    return out


def annex(text: str) -> dict[str, dict]:
    """Table 3 of Annex VI in the HTML of the consolidated text, by index number."""
    out = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", text, re.S):
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 10:
            continue
        c = [html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", x.replace("</p>", " ")))).strip() for x in cells]
        index = re.sub(r"[►▼][A-Z]+\d*|◄|\s", "", c[0])       # without the marks of an amendment or a correction
        if not re.fullmatch(r"\d{3}-\d{3}-[\dX]{2}-[\dX]", index):
            continue
        found = set(_STATEMENT.findall(c[7])) | set(re.findall(r"EUH\d{3}[A-Z]?", c[8]))
        name = re.sub(r"\s*\[[^]]*\]$", "", c[1].split(";")[0]).lower()
        out[index] = {"name": name, "cas": set(re.findall(r"\d+-\d\d-\d(?!\d)", c[3])), "statements": found,
                      "pictograms": set(re.findall(r"GHS\d\d", c[6])),
                      "signal": "danger" if "Dgr" in c[6] else "warning" if "Wng" in c[6] else None}
    return out


def clp_text(path: str, fresh: bool = False) -> str:
    """The consolidated text from the file `path`; without the file, from the cache or from Cellar (28 MB). It is
    written to `path` if given. Cellar has the text only as XHTML, and answers 404 to a request for `text/html`. When
    the answer is not the text, chb asks no more: a person can save the page of EUR-Lex to a file."""
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    raw = None if fresh else kept("clp", CLP_TEXT)
    if raw is None:
        try:
            raw = fetch(CLP_URL, headers={"Accept": "application/xhtml+xml", "Accept-Language": "eng"})
            if not annex(raw.decode("utf-8", "replace")):
                raise CompareError(f"{CLP_URL} gives a page without Table 3 of Annex VI")
        except CompareError as e:
            raise CompareError(f"{e}. Open {CLP_PAGE} in a browser, save the page as clp.html, and run the command "
                               "with `--clp clp.html`") from None
        keep("clp", CLP_TEXT, raw)
    if path:
        with open(path, "wb") as f:
            f.write(raw)
    return raw.decode("utf-8")


# ------------------------------------------------------------------ the comparison

def compare(records: list[Substance], diags, clp: str = "", only: tuple[str, ...] = (),
            fresh: bool = False) -> dict[str, int]:
    """D012 on each record and each of its sources; the number of compared records of each source. `only` names the
    sources to ask (all when empty). `fresh` leaves the kept answers aside."""
    want = {name: [(s, s.source_ids[name]) for s in records if name in s.source_ids]
            for name in ("pubchem", "chebi", "wikidata")}
    want["cod"] = [(s, str(s["cod"])) for s in records if s["cod"] is not None]
    want["clp"] = [(s, s.ghs["clp"]) for s in records if s.ghs.get("clp") not in (None, "none")]
    count = {}
    for name, rows in want.items():
        if only and name not in only or not rows and not (name == "clp" and records):
            continue
        ids = sorted({i for _, i in rows})
        if name == "clp":
            table = annex(clp_text(clp, fresh))
            _missing_entries(records, table, diags)
        else:
            table = {"pubchem": pubchem, "chebi": chebi, "wikidata": wikidata, "cod": cod}[name](ids, fresh)
        count[name] = len(rows)
        for s, i in rows:
            _one(s, name, i, table.get(i), diags)
    return count


def _one(s: Substance, name: str, i: str, there: dict | None, diags) -> None:
    at = s.at({"cod": "cod", "clp": "ghs"}.get(name, "sources"))
    where = f"{name} {i}"
    found: list[str] = []
    if there is None:
        found.append(f"{where} has no record")
    else:
        try:
            atoms = {k: int(v) for k, v in chem.composition(s["formula"]).items() if v}
            charge = chem.charge(s["formula"])
        except chem.FormulaError:
            atoms = charge = None           # a polymer, or a formula that D002 has as a fault
        if "atoms" in there and atoms is not None:
            if there["atoms"] is None:
                diags.listed(s.path, at, 1, "D012", f"{s.id}: {where} has no formula to compare")
            elif not _same(atoms, there["atoms"], name == "cod"):
                found.append(f"{where} has the atoms {_show(there['atoms'])}, and the record has {s['formula']}")
        if "charge" in there and charge is not None and there["charge"] != charge:
            found.append(f"{where} has the charge {there['charge']}, and the record has {charge}")
        if "inchikey" in there and s["inchikey"]:
            if not there["inchikey"]:
                diags.listed(s.path, at, 1, "D012", f"{s.id}: {where} has no InChIKey to compare")
            elif s["inchikey"] not in there["inchikey"]:
                found.append(f"{where} has the key {' or '.join(sorted(there['inchikey']))}, and the record has "
                             f"{s['inchikey']}")
        if "cas" in there and s["cas"] and s["cas"] not in there["cas"]:
            has = " or ".join(sorted(there["cas"])[:6])
            msg = f"{where} has {'the CAS number ' + has if has else 'no CAS number'}, and the record has {s['cas']}"
            if name == "pubchem" and name not in s.differs:
                diags.warn(s.path, at, 1, "D012", f"{s.id}: {msg}")
            elif not has:
                diags.listed(s.path, at, 1, "D012", f"{s.id}: {where} is an entry with no CAS number")
            else:
                found.append(msg)
        for other in ("pubchem", "chebi"):
            mine = s.source_ids.get(other)
            if there.get(other) and mine and mine not in there[other]:
                found.append(f"{where} has {other}:{' or '.join(sorted(there[other]))}, and the record has {mine}")
        if "statements" in there:
            for k in ("signal", "pictograms", "statements"):
                mine, theirs = s.ghs.get(k), there[k]
                if (set(mine or ()) if k != "signal" else mine) != theirs:
                    found.append(f"{where} has the {k} {_words(theirs)}, and the record has {_words(mine)}")
    if found and name not in s.differs:
        for msg in found:
            diags.fault(s.path, at, 1, "D012", f"{s.id}: {msg}", f"when the record is right, write the reason in "
                        f"`differs: {{{name}: \"...\"}}`")
    elif name in s.differs and not found:
        diags.fault(s.path, s.at("differs"), 1, "D012", f"{s.id}: `differs` names {name}, and {where} agrees with the "
                    "record")


def _missing_entries(records: list[Substance], table: dict[str, dict], diags) -> None:
    """A record with `clp: none` whose CAS number or name is in an entry of Annex VI. The entry can be for another
    form, as a powder; then the reason stands in `differs`. The name counts also when the number is another one:
    sulfur has one number for the element and one for the molecule of eight atoms."""
    by_cas: dict[str, list[str]] = {}
    by_name: dict[str, list[str]] = {}
    for i, x in table.items():
        by_name.setdefault(x["name"], []).append(i)
        for c in x["cas"]:
            by_cas.setdefault(c, []).append(i)
    for s in records:
        if s.ghs.get("clp") != "none":
            continue
        have = by_cas.get(s["cas"] or "", [])
        names = {n.lower() for n in (s.names.get("en"), s.names.get("iupac"), *(s.names.get("common") or [])) if n}
        same = [i for n in sorted(names) for i in by_name.get(n, []) if i not in have]
        if (have or same) and "clp" not in s.differs:
            what = f"the CAS number {s['cas']} in {' and '.join(have)}" if have else \
                f"the name of {s.id} in {' and '.join(same)}, with another CAS number"
            diags.fault(s.path, s.at("ghs"), 1, "D012", f"{s.id}: Annex VI has {what}, and the record has `clp: none`",
                        "give the entry, or write in `differs: {clp: \"...\"}` why it is not for this form")
        elif not have and not same and "clp" in s.differs:
            diags.fault(s.path, s.at("differs"), 1, "D012", f"{s.id}: `differs` names clp, and Annex VI has no entry "
                        "with the CAS number or the name")


def _same(a: dict[str, int], b: dict[str, int], ratio: bool) -> bool:
    """The same atoms, or for a crystal structure the same ratio of the atoms."""
    if a == b or not ratio:
        return a == b
    return set(a) == set(b) and len({a[k] / b[k] for k in a}) == 1


def _show(atoms: dict[str, int]) -> str:
    return "".join(f"{k}{'' if v == 1 else v}" for k, v in atoms.items())


def _words(x) -> str:
    return x if isinstance(x, str) else ", ".join(sorted(x)) if x else "none"
