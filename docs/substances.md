# Substance records

The handbook has one record for each substance in `substances/<letter>.yaml`. The file `substances/README.md` there gives the fields. This page says how `chb` checks the records.

## In each pull request

`chb check` reads all records and `elements.yaml`, and gives the codes D001 to D008. The checks need no other program and no network. `chb substances` runs them alone, in less than a second.

The check of the hazards (D004) compares the record with itself: the check digit of the index number, and the pictograms and the signal word that the statements ask for. It was tried on the 4418 entries of Annex VI in the consolidated text of 2026-07-01. It passes on all but 40 of the 4412 entries with statements. The entries that we read among the 40 have an error in print, as a pictogram GSH08, or a pictogram with no statement.

## On a server, when records change

The two other runs need more. RDKit comes from `uv sync --extra structures`. The program `inchi-1` is in `release_artifacts.zip` of [InChI 1.07.5](https://github.com/IUPAC-InChI/InChI/releases/tag/v1.07.5), and the jar is `opsin-cli-2.10.0-jar-with-dependencies.jar` of [OPSIN 2.10.0](https://github.com/dan2097/opsin/releases/tag/opsin-2.10.0), which needs Java.

```sh
chb substances --verify --inchi inchi-1 --opsin opsin-cli-2.10.0-jar-with-dependencies.jar
chb substances --compare --clp clp.html
```

`--verify` computes the formula, the charge, the molar mass and the InChIKey from the SMILES of each record (D010). It gives each systematic name to OPSIN, and compares the structure that OPSIN reads (D011). A name that OPSIN cannot read is a listed item. The names of metals and of single elements are often such names.

`--compare` asks the public records that the field `sources` names (D012), and changes nothing. PubChem has its terms for each depositor, so chb compares with it and copies nothing from it. `--clp` names a file with the text of the CLP Regulation (28 MB); chb writes the file when it does not exist. `--compare pubchem,wikidata` asks only these sources, and `--only water,ethanol` looks only at these records.

The rule for the requests: chb reads only an address that the robots file of the site leaves open for tools, and it waits as long as that file asks.

| Source | Address | Pause | Closed for tools |
| --- | --- | --- | --- |
| PubChem | `/rest/pug_view/`, one compound for each request | 5 seconds | `/rest/pug/` |
| Wikidata | `/wiki/Special:EntityData/<item>.json`, one item for each request | 1 second | `/w/`, `/api/` and the other pages of `/wiki/Special:` |
| ChEBI | `/chebi/backend/api/public/compounds/`, 40 records for each request | 10 seconds | |
| COD | `/cod/<number>.cif`, one structure for each request | 1 second | it has no robots file |
| CLP | `/resource/celex/<number>` of publications.europa.eu, the text in one request, as `application/xhtml+xml` | 1 second | |

We read these files on 2026-12-22. Read them again before you change an address or add a source, and do not go around a closed address with another name of the program. PubChem and Wikidata have about 240 records each, so a first run takes 25 minutes or more.

chb keeps each answer in `$XDG_CACHE_HOME/chb/sources` (or `~/.cache/chb/sources`), and the next run asks only for the records that are not there. An answer in the cache does not get old by itself: `--fresh` asks for each record again. Do not commit the cache, because it holds the full answers.

## When a source differs

Look at the difference. When the record is wrong, correct it. When the source is wrong, or has another form of the substance, write the reason in the record. The difference is then no fault:

```yaml
  differs: {clp: "Annex VI has entries only for the powder: 030-001-00-1 (pyrophoric) and 030-001-01-9 (stabilised)."}
```

The names are `pubchem`, `chebi`, `wikidata`, `cod`, `clp` and `opsin`. When the source agrees with the record later, the entry in `differs` is a fault, so that no old reason stays.
