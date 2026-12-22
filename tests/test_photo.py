"""Tests of the photographs (chb.figlib.photo) and of the check of their records (F009).

    uv run pytest tests/test_photo.py
"""

from __future__ import annotations

import os
import shutil

import pytest
import yaml
from PIL import Image

from chb import figs
from chb.figlib import Fig, make, photo
from chb.figlib.tikz import Canvas

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORD = {"what": "A disc", "source": "https://example.org/disc", "author": "A. Person", "licence": "CC BY 4.0",
          "changed": "no", "date_read": "2026-12-22", "scale": {"from": [0, 0], "to": [300, 0], "length": "30 mm"}}


def put(folder, size=(600, 400), end=".jpg", exif=None, **change) -> str:
    """A photograph in `folder` with a record; a field that is None is left out."""
    os.makedirs(folder, exist_ok=True)
    Image.new("RGB", size, (90, 120, 150)).save(os.path.join(folder, "disc" + end), **({"exif": exif} if exif else {}))
    path = os.path.join(folder, "disc.yaml")
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump({k: v for k, v in (RECORD | change).items() if v is not None}, f)
    return path


def get(tmp_path, **kw) -> photo.Photo:
    path = put(tmp_path, **kw)
    assert photo.faults(path) == []
    return photo.Photo(path[:-5] + ".jpg", 600, 400, RECORD | kw, *photo._scale((RECORD | kw)["scale"]))


@pytest.mark.parametrize("change, words", [
    ({"author": None}, "the field author is missing"),
    ({"changed": None}, "the field changed is missing"),
    ({"photographer": "x"}, "photographer is not known"),
    ({"source": "Wikimedia"}, "the address of the page"),
    ({"source": "own"}, "the date when it was made"),
    ({"date_read": "yesterday"}, "no date"),
    ({"licence": "CC BY-ND 4.0"}, "not one that the book can take"),
    ({"licence": "CC BY"}, "with its own version"),
    ({"licence": "CC BY-SA 4.0", "changed": "cut at the left"}, "licence_of_change"),
    ({"scale": "a coin"}, "none: <the reason>"),
    ({"scale": {"from": [0, 0], "to": [300, 0], "length": "30 inches"}}, "no number with one of the units"),
    ({"scale": {"from": [5, 5], "to": [5, 5], "length": "3 mm"}}, "one point"),
    ({"scale": {"from": [0, 0], "to": [900, 0], "length": "3 mm"}}, "not in the picture"),
    ({"size": (3000, 20)}, "pixels wide"),
])
def test_a_fault_of_a_record(tmp_path, change, words):
    assert any(words in msg for msg in photo.faults(put(tmp_path, **change))), photo.faults(put(tmp_path, **change))


def test_good_records(tmp_path):
    for change in ({}, {"source": "own", "date": "2026-12-22"}, {"licence": "public domain"}, {"licence": "CC0 1.0"},
                   {"scale": "none: no ruler in the picture"},
                   {"licence": "CC BY-SA 4.0", "changed": "cut", "licence_of_change": "CC BY-SA 4.0"}):
        assert photo.faults(put(tmp_path, **change)) == []


def test_the_place_and_the_turn_in_the_exif(tmp_path):
    e = Image.Exif()
    e[photo.GPS] = {1: "N", 2: (10.0, 0.0, 0.0)}
    assert any("the place where it was made" in m for m in photo.faults(put(tmp_path, exif=e)))
    e = Image.Exif()
    e[0x0112] = 6
    assert any("turned" in m for m in photo.faults(put(tmp_path, exif=e)))


def test_f009_a_picture_and_its_record(handbook):
    from chb.book import Book
    from chb.check import check

    root = handbook({})
    folder = os.path.join(root, "photos")
    put(folder)
    assert [d for d in check(Book(root), web_pages=False) if d.code == "F009"] == []
    shutil.copy(os.path.join(folder, "disc.jpg"), os.path.join(folder, "alone.jpg"))
    open(os.path.join(folder, "lost.yaml"), "w").write(yaml.safe_dump(RECORD))
    open(os.path.join(folder, "film.gif"), "wb").write(b"x")
    got = {(d.path, d.level) for d in check(Book(root), web_pages=False) if d.code == "F009"}
    assert got == {("photos/alone.jpg", "fault"), ("photos/lost.yaml", "fault"), ("photos/film.gif", "fault")}


# ------------------------------------------------------------------------------------------------- the page
def test_the_places_and_the_bar(tmp_path):
    c = Canvas()
    p = photo.show(c, get(tmp_path), width=6, at=(1, 2))          # 100 pixels for 1 cm, 10 pixels for 1 mm
    assert p.p((0, 0)) == pytest.approx((1, 2)) and p.p((600, 400)) == pytest.approx((7, -2))
    with pytest.raises(ValueError, match="not in the picture"):
        p.p((601, 0))
    bar = next(it for it in c.items if it["kind"] == "path")
    assert bar["pts"][1][0] - bar["pts"][0][0] == pytest.approx(2)            # 20 mm are 200 pixels
    text = [it["text"] for it in c.items if it["kind"] == "label"]
    assert text == [r"$20\ \mathrm{mm}$", "Photograph: A. Person, CC BY 4.0"]


@pytest.mark.parametrize("most, length", [(99, 5), (100, 10), (240, 20), (500, 50), (9, 0.5)])
def test_a_bar_has_a_round_length(tmp_path, most, length):
    assert photo.bar_length(get(tmp_path), most) == pytest.approx(length)


def test_the_bar_that_a_writer_asks_for(tmp_path):
    p = get(tmp_path)
    c = Canvas()
    photo.show(c, p, width=6, bar="5 mm", credit=False)
    assert [it["text"] for it in c.items if it["kind"] == "label"] == [r"$5\ \mathrm{mm}$"]
    for bar, words in (("5 nm", "the scale of the record is in mm"), ("90 mm", "longer than the picture")):
        with pytest.raises(ValueError, match=words):
            photo.show(Canvas(), p, width=6, bar=bar)
    with pytest.raises(ValueError, match="needs a scale"):
        photo.show(Canvas(), get(tmp_path, scale="none: a drawing"), width=6, bar="5 mm")


def test_a_small_picture_is_not_drawn_large(tmp_path):
    with pytest.raises(ValueError, match="at most 8.5 cm wide"):
        photo.show(Canvas(), get(tmp_path), width=9)


def test_share_alike_goes_on_to_the_figure(tmp_path):
    p = get(tmp_path, licence="CC BY-SA 3.0")
    assert p.credit == "Photograph: A. Person, CC BY-SA 3.0, with labels CC BY-SA 3.0"


def test_the_figure_depends_on_the_picture_and_its_record(tmp_path):
    put(tmp_path / "photos")
    folder = tmp_path / "figs" / "P1"
    os.makedirs(folder)
    code = ('from chb.figlib import figure, photo\n\n\n@figure("a", kind="photograph")\ndef a(c):\n'
            '    photo.show(c, photo.read("photos/disc"), width=4)\n')
    (folder / "a.py").write_text(code)
    p = figs.scan(str(folder / "a.py"), "P1")[0]
    assert figs.data_files(p) == ["photos/disc.jpg", "photos/disc.yaml"]
    assert "includegraphics" in make(figs._load(p.path, "P1")[1]["a"])
    os.remove(tmp_path / "photos" / "disc.jpg")
    with pytest.raises(ValueError, match="needs one picture"):
        make(figs._load(p.path, "P1")[1]["a"])


def test_a_language_keeps_the_picture_and_the_name_of_the_licence(tmp_path):
    from chb.figlib import i18n

    tikz = make(Fig("a", lambda c: photo.show(c, get(tmp_path), width=5.5), size=(2.6, 2.2)))
    new = i18n.decimal_comma(tikz)
    assert "CC BY 4.0" in new and [x for x in new.split("\n") if "includegraphics" in x] == [
        x for x in tikz.split("\n") if "includegraphics" in x]
    assert i18n.decimal_comma(r"\node at (0,0) {4.0 mm};").endswith("{4,0 mm};")


@pytest.mark.skipif(not (shutil.which("tectonic") and shutil.which("pdftocairo")), reason="needs tectonic")
def test_the_svg_has_the_picture(tmp_path):
    p = get(tmp_path)
    tikz = make(Fig("a", lambda c: photo.show(c, p, width=5), size=(2.6, 2.2)))
    assert figs.compile_tikz("P1", [("a", tikz)], str(tmp_path)) == []
    assert "data:image/" in open(tmp_path / "a.svg", encoding="utf-8").read()
