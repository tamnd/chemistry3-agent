"""`chb substances --compare`: each record against the public records that its `sources` name.

- D012: a value of the record that its public record does not have.

| Source | Compared | Terms |
| --- | --- | --- |
| PubChem | the formula, the charge, the InChIKey, and the CAS number among the synonyms | only compared, never copied |
| ChEBI | the formula and the InChIKey | CC BY 4.0 |
| Wikidata | the InChIKey, the CAS number, and the numbers of PubChem and ChEBI | CC0 |
| COD | the formula of the crystal structure | CC0 |
| Annex VI of CLP, on EUR-Lex | the CAS number, the signal word, the pictograms, the statements | reuse with source |

A difference is a fault, until a person looks at it and writes the reason in `differs` of the record. A public record
that has no value to compare is a listed item. The requests ask for many records at once, wait between two requests, and
name no person. A CAS number that PubChem does not list is only a warning, because its synonyms come from many
depositors.
"""

from __future__ import annotations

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
TRIES = 5
CLP_TEXT = "02008R1272-20260701"        # the consolidated text of the CLP Regulation that the records cite
CLP_URL = f"http://publications.europa.eu/resource/celex/{CLP_TEXT}"
PUBCHEM = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/"
CHEBI = "https://www.ebi.ac.uk/chebi/backend/api/public/compounds/?chebi_ids="
WIKIDATA = "https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&props=claims&ids="
# the properties of an item of Wikidata
PROPERTIES = dict(zip(("inchikey", "cas", "pubchem", "chebi"), "P235 P231 P662 P683".split(), strict=True))
COD = "https://www.crystallography.net/cod/"
_STATEMENT = re.compile(r"EUH\d{3}[A-Z]?|H\d{3}(?:i|FD|Fd|Df|fd|D|F|d|f)?")


class CompareError(RuntimeError):
    """A source gives no answer."""


def fetch(url: str, data: dict | None = None, headers: dict | None = None) -> bytes:
    """The answer of a source. It waits before each request, and longer after an error or when the source asks."""
    body = urllib.parse.urlencode(data).encode() if data else None
    wait, last = PAUSE, ""
    for _ in range(TRIES):
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, data=body, headers={"User-Agent": AGENT, **(headers or {})})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (400, 401, 403, 404):
                break
            after = e.headers.get("Retry-After", "")
            wait = min(max(5 * wait, int(after) if after.isdigit() else 0), 120)
        except OSError as e:
            last, wait = str(e), min(5 * wait, 120)
    raise CompareError(f"{url[:120]} gives no answer: {last}")


def batches(items: list, size: int):
    for k in range(0, len(items), size):
        yield items[k:k + size]


# ------------------------------------------------------------------ the sources: {number: values}

def pubchem(ids: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for part in batches(ids, 80):
        cids = {"cid": ",".join(part)}
        rows = json.loads(fetch(PUBCHEM + "property/MolecularFormula,InChIKey,Charge/JSON", cids))
        for x in rows["PropertyTable"]["Properties"]:
            out[str(x["CID"])] = {"atoms": atoms_of(x["MolecularFormula"]), "charge": x["Charge"],
                                  "inchikey": {x["InChIKey"]}, "cas": set()}
        for x in json.loads(fetch(PUBCHEM + "synonyms/JSON", cids))["InformationList"]["Information"]:
            if str(x["CID"]) in out:
                out[str(x["CID"])]["cas"] = {s for s in x.get("Synonym", ()) if re.fullmatch(r"\d+-\d\d-\d", s)}
    return out


def chebi(ids: list[str]) -> dict[str, dict]:
    out = {}
    for part in batches(ids, 40):
        for i, x in json.loads(fetch(CHEBI + ",".join(part))).items():
            d = x.get("data") or {}
            c, key = d.get("chemical_data") or {}, (d.get("default_structure") or {}).get("standard_inchi_key")
            f = c.get("formula")
            out[i.removeprefix("CHEBI:")] = {"atoms": atoms_of(f or "") or None,
                                             "inchikey": {key} if key else set()}
    return out


def wikidata(ids: list[str]) -> dict[str, dict]:
    def values(x, p):
        snaks = [c["mainsnak"] for c in x.get("claims", {}).get(p, ()) if c.get("rank") != "deprecated"]
        return {s["datavalue"]["value"] for s in snaks if "datavalue" in s}

    out = {}
    for part in batches(ids, 50):
        for i, x in json.loads(fetch(WIKIDATA + "|".join(part)))["entities"].items():
            if "missing" not in x:
                out[i] = {k: values(x, p) for k, p in PROPERTIES.items()}
    return out


def cod(ids: list[str]) -> dict[str, dict]:
    out = {}
    for i in ids:
        text = fetch(f"{COD}{i}.cif").decode("utf-8", "replace")
        m = re.search(r"^_chemical_formula_sum\s+(?:'([^']*)'|(\S+))", text, re.M)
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
        index = re.sub(r"\s", "", c[0])
        if not re.fullmatch(r"\d{3}-\d{3}-[\dX]{2}-[\dX]", index):
            continue
        found = set(_STATEMENT.findall(c[7])) | set(re.findall(r"EUH\d{3}[A-Z]?", c[8]))
        out[index] = {"cas": set(re.findall(r"\d+-\d\d-\d(?!\d)", c[3])), "statements": found,
                      "pictograms": set(re.findall(r"GHS\d\d", c[6])),
                      "signal": "danger" if "Dgr" in c[6] else "warning" if "Wng" in c[6] else None}
    return out


def clp_text(path: str) -> str:
    """The consolidated text from the file `path`; without the file, from EUR-Lex (28 MB), kept at `path` if given."""
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    raw = fetch(CLP_URL, headers={"Accept": "text/html", "Accept-Language": "eng"})
    if path:
        with open(path, "wb") as f:
            f.write(raw)
    return raw.decode("utf-8")


# ------------------------------------------------------------------ the comparison

def compare(records: list[Substance], diags, clp: str = "", only: tuple[str, ...] = ()) -> dict[str, int]:
    """D012 on each record and each of its sources; the number of compared records of each source. `only` names the
    sources to ask (all when empty)."""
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
            table = annex(clp_text(clp))
            _missing_entries(records, table, diags)
        else:
            table = {"pubchem": pubchem, "chebi": chebi, "wikidata": wikidata, "cod": cod}[name](ids)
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
    """A record with `clp: none` whose CAS number is in an entry of Annex VI. The entry can be for another form, as a
    powder; then the reason stands in `differs`."""
    by_cas: dict[str, list[str]] = {}
    for i, x in table.items():
        for c in x["cas"]:
            by_cas.setdefault(c, []).append(i)
    for s in records:
        have = by_cas.get(s["cas"] or "", [])
        if s.ghs.get("clp") == "none" and have and "clp" not in s.differs:
            diags.fault(s.path, s.at("ghs"), 1, "D012", f"{s.id}: Annex VI has the CAS number {s['cas']} in "
                        f"{' and '.join(have)}, and the record has `clp: none`",
                        "give the entry, or write in `differs: {clp: \"...\"}` why it is not for this form")
        elif s.ghs.get("clp") == "none" and not have and "clp" in s.differs:
            diags.fault(s.path, s.at("differs"), 1, "D012", f"{s.id}: `differs` names clp, and Annex VI has no entry "
                        "with the CAS number")


def _same(a: dict[str, int], b: dict[str, int], ratio: bool) -> bool:
    """The same atoms, or for a crystal structure the same ratio of the atoms."""
    if a == b or not ratio:
        return a == b
    return set(a) == set(b) and len({a[k] / b[k] for k in a}) == 1


def _show(atoms: dict[str, int]) -> str:
    return "".join(f"{k}{'' if v == 1 else v}" for k, v in atoms.items())


def _words(x) -> str:
    return x if isinstance(x, str) else ", ".join(sorted(x)) if x else "none"
