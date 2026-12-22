# Change notes

Each pull request adds one small file to this folder, and nobody edits `CHANGELOG.md` by hand. So two pull requests never change the same line. The release joins the files ([CONTRIBUTING.md](../CONTRIBUTING.md#release)).

The name of the file is the number of the issue or the pull request, or the name of the branch: `31.md` or `p2-plan.md`. It has small letters, digits, dots and hyphens. The file has one line for each change:

```markdown
- Added: `chb table periodic`, the periodic table with any property as steps of one colour.
- Fixed: The caption of a wide figure stays inside the page in the PDF.
- Changed: Breaking: The option `--volume` of `chb build` is `--vol` now.
```

| Kind | Use it for |
| --- | --- |
| `Safety` | a change to the safety check, the hazard data or the safety box |
| `Added` | something new |
| `Changed` | something that is different now |
| `Fixed` | an error that is gone |
| `Removed` | something that is no longer there |

Write for a person who uses `chb`, in one or two short sentences. Say "Breaking:" when a command, an option, a form of the source or a data file changes in a way that breaks old text.

`python scripts/changes.py check` reads the files. In CI the same script fails when a pull request has no note, or when it edits `CHANGELOG.md`. The updates of dependabot need no note.
