"""`chb substances --verify`: each structure computed again with RDKit and InChI, and each systematic name read.

- D010: the formula, the charge, the molar mass and the InChIKey that RDKit and InChI compute from the SMILES are those
  of the record;
- D011: the structure that OPSIN reads from the systematic name has the InChIKey of the record. A name that OPSIN
  cannot read is a listed item, because OPSIN does not know each name that IUPAC accepts.

RDKit is not a dependency of chb: `uv sync --extra structures` adds it. RDKit has its own copy of the InChI library, and
the records pin InChI 1.07.5, so `--inchi` takes the program inchi-1 of https://github.com/IUPAC-InChI/InChI/releases.
Without it the keys come from the copy in RDKit, and the last lines of the run say which version that is. OPSIN is a
Java program: https://github.com/dan2097/opsin/releases has the file opsin-cli-<version>-jar-with-dependencies.jar for
`--opsin`. The versions of the last run of the handbook are INCHI and OPSIN here.
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile

from . import formula as chem
from .substances import Substance

INCHI = "1.07.5"        # docs/plan/44-numbers-and-data.md of the handbook pins it
OPSIN = "2.10.0"
MASS = 5e-4             # RDKit has older atomic weights than the table of 2024: lithium and lead differ the most


class VerifyError(RuntimeError):
    """The check cannot run: a program is missing or has another version."""


def rdkit():
    """The modules of RDKit that the check uses."""
    try:
        from rdkit import Chem, RDLogger
        from rdkit.Chem import AllChem, Descriptors, inchi, rdMolDescriptors
    except ImportError as e:
        raise VerifyError(f"RDKit is missing ({e}); run `uv sync --extra structures`") from None
    RDLogger.DisableLog("rdApp.*")
    return Chem, AllChem, Descriptors, inchi, rdMolDescriptors


def molecule(smiles: str):
    """The molecule of a SMILES, or None when RDKit does not read it. RDKit allows one bond for bromine and chlorine,
    so for the halogens alone, as in BrF5, the check of the bonds is left out. The formula and the key still count."""
    Chem = rdkit()[0]
    if mol := Chem.MolFromSmiles(smiles):
        return mol
    if (mol := Chem.MolFromSmiles(smiles, sanitize=False)) is None:
        return None
    for problem in Chem.DetectChemistryProblems(mol):
        if problem.GetType() != "AtomValenceException" or \
                mol.GetAtomWithIdx(problem.GetAtomIdx()).GetSymbol() not in ("Cl", "Br", "I"):
            return None
    mol.UpdatePropertyCache(strict=False)
    Chem.SanitizeMol(mol, Chem.SANITIZE_ALL ^ Chem.SANITIZE_PROPERTIES)
    return mol


def keys(mols: list, program: str = "") -> tuple[list[str], str]:
    """The key of the standard InChI of each molecule, an empty text where there is none, and the version of InChI."""
    Chem, AllChem, _, inchi, _ = rdkit()
    if not program:
        return [inchi.MolToInchiKey(m) if m else "" for m in mols], f"{inchi.GetInchiVersion()} of RDKit"
    with tempfile.TemporaryDirectory() as folder:
        names = [os.path.join(folder, x) for x in ("in.sdf", "out.txt", "log.txt", "problems.txt")]
        order = [k for k, m in enumerate(mols) if m]
        with open(names[0], "w", encoding="utf-8") as f:
            for k in order:
                m = Chem.Mol(mols[k])
                AllChem.Compute2DCoords(m)          # the wedges of a molfile need places
                f.write(Chem.MolToMolBlock(m) + "$$$$\n")
        try:
            subprocess.run([os.path.abspath(program), *names, "-Key", "-AuxNone"], capture_output=True, timeout=600)
            log, out = (open(x, encoding="utf-8", errors="replace").read() for x in (names[2], names[1]))
        except (OSError, subprocess.TimeoutExpired) as e:
            raise VerifyError(f"InChI does not run: {e}") from None
    if f"Software {INCHI} " not in log:
        raise VerifyError(f"{program} is not InChI {INCHI}: {log[:80].strip()}")
    found = [""] * len(mols)
    for block in out.split("Structure: ")[1:]:
        if m := re.search(r"^InChIKey=(\S+)", block, re.M):
            found[order[int(block.split()[0].rstrip(".")) - 1]] = m[1]
    return found, INCHI


def verify(records: list[Substance], diags, opsin: str = "", program: str = "") -> tuple[dict[str, int], str]:
    """D010 on each record with a structure, and D011 when `opsin` is the path of the jar: the counts of the run and the
    version of InChI. `program` is the path of inchi-1."""
    Chem, _, Descriptors, _, rd = rdkit()
    some = [s for s in records if isinstance(s["smiles"], str)]
    mols = [molecule(s["smiles"]) for s in some]
    found, version = keys(mols, program)
    n = {"structures": len(some)}
    for s, mol, key in zip(some, mols, found, strict=True):
        def say(msg, s=s):
            diags.fault(s.path, s.at("smiles"), 1, "D010", f"{s.id}: {msg}")

        if mol is None:
            say(f"RDKit does not read the SMILES {s['smiles']}")
            continue
        if key != s["inchikey"]:
            say(f"the structure has the key {key or 'none'}, and the record has {s['inchikey']}")
        try:
            atoms = {k: int(v) for k, v in chem.composition(s["formula"]).items() if v}
            charge, mass = chem.charge(s["formula"]), float(chem.molar_mass(s["formula"]))
        except chem.FormulaError:
            continue            # D002 has the fault
        if (atoms_of(rd.CalcMolFormula(mol)), Chem.GetFormalCharge(mol)) != (atoms, charge):
            say(f"the structure has the formula {rd.CalcMolFormula(mol)}, and the record has {s['formula']}")
        elif abs(Descriptors.MolWt(mol) - mass) > MASS * mass:
            say(f"the structure has the molar mass {Descriptors.MolWt(mol):.3f} g/mol, and the formula {mass:.3f}")
    named = [s for s in some if isinstance(s.names.get("iupac"), str)]
    if not opsin or not named:
        return n, version
    read = read_names([s.names["iupac"] for s in named], opsin)
    found, _ = keys([molecule(x) if x else None for x in read], program)
    n |= {"names": len(named), "names not read": sum(not k for k in found)}
    for s, smiles, key in zip(named, read, found, strict=True):
        name, args = s.names["iupac"], (s.path, s.at("names"), 1, "D011")
        if not key:
            diags.listed(*args, f"{s.id}: OPSIN does not read the name {name}")
        elif key != s["inchikey"] and "opsin" not in s.differs:
            what = "the same atoms and bonds but another geometry or charge" if key[:14] == str(s["inchikey"])[:14] \
                else "another structure"
            diags.fault(*args, f"{s.id}: OPSIN reads the name {name} as {smiles}, {what}")
        elif key == s["inchikey"] and "opsin" in s.differs:
            diags.fault(*args, f"{s.id}: `differs` names opsin, and OPSIN reads the name as the same structure")
    return n, version


def atoms_of(formula: str) -> dict[str, int]:
    """The atoms of a formula that a program or a database writes: C2H3O2- and Ca+2 with a charge at the end, 2Cl.Mg
    with a part for each ion. A formula with a repeating unit, as (S)n.S2, has none."""
    out: dict[str, int] = {}
    for part in re.sub(r"[+-]\d*$", "", formula).split("."):
        m = re.fullmatch(r"(\d*)((?:[A-Z][a-z]?\d*)+)", part)
        if not m:
            return {}
        for e, k in re.findall(r"([A-Z][a-z]?)(\d*)", m[2]):
            out[e] = out.get(e, 0) + int(m[1] or 1) * int(k or 1)
    return out


def read_names(names: list[str], jar: str) -> list[str]:
    """The SMILES that OPSIN reads from each name, or an empty text."""
    try:
        p = subprocess.run(["java", "-jar", jar, "-osmi"], input="\n".join(names) + "\n", capture_output=True,
                           text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise VerifyError(f"OPSIN does not run: {e}") from None
    out = p.stdout.split("\n")[:len(names)]
    if p.returncode or len(out) != len(names):
        raise VerifyError(f"OPSIN gave {len(out)} answers for {len(names)} names: {p.stderr.strip()[-300:]}")
    return [x.strip() for x in out]
