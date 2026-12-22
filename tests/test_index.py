"""Tests of the appendix Index and of its checks.

    uv run pytest
"""

from __future__ import annotations

import unicodedata
from collections import Counter

from chb import index
from chb.book import Book

SETS = "content/Y1-counting/01-small-numbers/01-sets.md"
PAIRS = "content/Y1-counting/01-small-numbers/02-pairs.md"

TEXT = """An **Euler path** walks each edge once, and a number is the product of its **prime factors**. The **for**
word and **Positivity.** are not terms.

::: theorem thm:circle (The unit circle)
The point lies on the **unit circle** of the plane.
:::

::: algorithm alg:sum
1. **for** $i = 0, \\dots, n$ **do**
:::

| Symbol | Meaning |
|---|---|
| **x** | not a term |

```text
**code** is not a term
```

Root vectors are in [root vector]{.idx key="root!vector"} and [factorization]{.idx}. A **cheat**{.noidx} and
[**cheat two**]{.noidx} stay out.

### Joins

Paths meet at a **root**. Roots are where the **prime factor** of one number meets the next. Two paths in the
**unit circle** again.
"""


def test_hits_of_a_line():
    hs = index.hits("A **Euler path** and `**code**` and $**x**$ and **Positivity.** and [it]{.idx key=\"a!b\"}.")
    assert [(h.kind, h.text, h.key) for h in hs] == [("term", "Euler path", ""), ("mark", "it", "a!b")]
    assert index.hits("**Root vector** first")[0].start and not index.hits("a **root**")[0].start
    assert not index.is_term("for") and not index.is_term("$x$") and not index.is_term("A piece vanishes")
    assert index.plain("[x]{.idx key=\"a!b\"} **y**{.noidx} [**z**]{.noidx}") == "x **y** **z**"
    assert index.key("**Euler** paths of length $n$,") == "euler paths of length"


def test_words_of_chemistry_are_terms():
    # one word that a chapter defines in bold; "yield" was once refused as a word of pseudocode
    for w in ("yield", "Yield", "base", "salt", "solution", "mole", "phase", "state", "bond", "shell", "period",
              "group", "order", "rate", "work", "heat", "system", "cell", "charge", "acid", "ion", "element"):
        assert index.is_term(w), w
    assert [h.text for h in index.hits("The **yield** is what you get, **not** what you want.")] == ["yield"]


def test_the_words_of_stress_are_those_of_the_language():
    # "hydrocarbon no" is a saturated hydrocarbon, and "an toàn" is safe
    assert [h.text for h in index.hits("Một hydrocarbon **no**, **không** vòng, và **an toàn**.", "vi")] == \
        ["no", "an toàn"]
    assert not index.hits("It is **no** term, and **an atom** has its article.")
    assert not index.is_term(unicodedata.normalize("NFD", "không"), "vi")
    assert index.name_hit("An toàn", "vi").text == "An toàn" and index.name_hit("An atom").text == "atom"


def test_display_keeps_proper_names():
    case = Counter({"root": 5, "^Euler": 4, "euler": 0})
    assert index.display("Root vector", True, case) == "root vector"
    assert index.display("Euler path", True, case) == "Euler path"
    assert index.display("Root vector", False, case) == "Root vector"


def page(title: str, body: str) -> str:
    return f"---\ntitle: {title}\n---\n\n{body}\n"


def convert(handbook, sets: str, pairs: str = "Pairs."):
    root = handbook({SETS: page("Sets", sets), PAIRS: page("Pairs", pairs)})
    book = Book(root)
    md, _, conv = book.markdown(book.volume("Y1"))
    return md, conv


def test_places_entries_and_appendix(handbook):
    md, c = convert(handbook, TEXT)
    assert "{.idx key" not in md and "{.idx}" not in md and "noidx" not in md
    assert "**cheat**" in md and "**cheat two**" in md
    assert "An []{#idx-0}**Euler path**" in md
    assert "and []{#idx-5}factorization." in md
    texts = [(p.kind, p.text, p.section) for p in c.index]
    assert texts == [("term", "Euler path", "1.1"), ("term", "prime factors", "1.1"),
                     ("name", "unit circle", "1.1"), ("term", "unit circle", "1.1"),
                     ("mark", "root vector", "1.1"), ("mark", "factorization", "1.1"),
                     ("term", "root", "1.1"), ("term", "prime factor", "1.1"), ("term", "unit circle", "1.1")]
    es = index.entries(c.index, c.case)
    assert set(es) == {"euler path", "prime factor", "unit circle", "root", "factorization"}
    assert len(es["prime factor"].places) == 2   # the plural folds
    assert set(es["root"].subs) == {"vector"}
    app = md[md.index("# Index {#index}"):]
    assert r"\chbidx{unit circle}{\chbpages{thm-circle,idx-3,idx-8}{thm-circle,idx-3,idx-8}}" in app
    assert r"\chbidxsub{vector}{\chbpages{}{idx-4}}" in app
    assert r"\chbidxletter{E}" in app and app.index(r"\chbidx{Euler path}") < app.index(r"\chbidx{prime factor}")
    assert "factorization [1.1](#idx-5)" in app
    assert "\n\n&emsp;vector [1.1](#idx-4)\n" in app   # a sub-entry stands to the right of its entry


def test_checks_twice_and_early(handbook):
    _, c = convert(handbook, "The unit circle comes later. A **root** here.",
                   "A **root** again, and the **unit circle**.")
    tw = index.twice(c.index)
    assert [[p.section for p in ps] for ps in tw] == [["1.1", "1.2"]]
    ea = index.early(c.index, c.prose)
    assert [(d.text, u.section) for d, u in ea] == [("unit circle", "1.1")]
    assert (c.index[0].path, c.index[0].line) == (SETS, 5)
