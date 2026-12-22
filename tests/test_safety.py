"""Tests of the safety check (chb/safety.py and chb/hazards.py, H001 to H008), in English and in Vietnamese.

    uv run pytest tests/test_safety.py
"""

from __future__ import annotations

import os
import textwrap

import pytest
import yaml
from conftest import BASE
from test_blocks import END, FALL, FALL_TEXT, HOME, PHYS, VI_END, VI_FALL, md_of, vietnamese

from chb import hazards, safety
from chb.book import Book
from chb.check import check
from chb.content import source_hash

LAB = 27        # the line of the lab in FALL
SAFETY = 30     # the line of its safety block
GOOD = HOME
PLAIN = "{kind=home kit=kitchen materials=none}"


def lab(body: str = "Film a ball on a ramp with the phone.", attrs: str = GOOD,
        warning: str | None = "Keep the ramp low.") -> str:
    """FALL with this lab: its text, its attributes and the start of its safety block (None: no safety block)."""
    text = FALL_TEXT.replace("Film a ball on a ramp with the phone.", body).replace(GOOD, attrs)
    if warning is None:
        return text.replace(f"    ::: safety\n    Keep the ramp low. {END}\n    :::\n", "")
    return text.replace("Keep the ramp low.", warning)


def h(root: str, lang: str = "en") -> list[tuple[str, str, int, str]]:
    """The H diagnostics as (code, path, line, message)."""
    book = Book(root, lang) if lang != "en" else Book(root)
    return sorted((d.code, d.path, d.line, d.msg) for d in check(book) if d.code.startswith("H"))


def test_a_lab_with_its_safety_block_and_an_adult_is_clean(handbook):
    assert h(handbook(PHYS)) == []


def test_h001_a_home_lab_needs_a_safety_block(handbook):
    assert h(handbook({**PHYS, FALL: lab(warning=None)})) == [
        ("H001", FALL, LAB, "the lab lab:ramp is a home lab with no safety block")]


@pytest.mark.parametrize("kind", ["activity", "data", "reproduction"])
def test_h001_the_other_labs_need_none(handbook, kind):
    assert h(handbook({**PHYS, FALL: lab(attrs=f"{{kind={kind} adult=true}}", warning=None)})) == []


@pytest.mark.parametrize("kind", ["home", "activity"])
def test_h001_an_empty_safety_block(handbook, kind):
    root = handbook({**PHYS, FALL: lab(attrs=f"{{kind={kind} materials=none adult=true}}",
                                        warning="$x$ [@euclid300]").replace(END, "")})
    assert h(root) == [("H001", FALL, SAFETY, "the safety block of the lab lab:ramp is empty")]


@pytest.mark.parametrize("body, why", [
    ("Roll a marble down the ramp.", "'marble' (small parts)"),
    ("Cut the card with scissors.", "'scissors' (sharp tool)"),
    ("Warm the ramp with hot water.", "'hot water' (heat)"),
    ("Light a candle beside the ramp.", "'candle' (heat)"),
    ("Put a battery near a bowl of water.", "'water' and 'battery' (water and electricity)"),
    ("Put an LED in the water.", "'water' and 'LED' (water and electricity)"),
])
def test_h002_with_an_adult(handbook, body, why):
    root = handbook({**PHYS, FALL: lab(body, PLAIN)})
    assert h(root) == [("H002", FALL, LAB, f"the lab lab:ramp in an elementary volume names {why}, so the reader "
                                            "does it with an adult")]
    root = handbook({**PHYS, FALL: lab(body, GOOD)})
    assert h(root) == []


def test_h002_a_word_in_the_safety_block(handbook):
    root = handbook({**PHYS, FALL: lab(attrs=PLAIN, warning="Do not use a knife.")})
    assert [x[:3] for x in h(root)] == [("H002", FALL, LAB)]


def test_h002_words_that_are_not_a_hazard(handbook):
    """A whole word only, LED only in capitals, and no word in the mathematics or in a reference."""
    for body in ("The water led the ball down.", "The marbled card is wet.", "Water: $marble$ [@euclid300]."):
        assert h(handbook({**PHYS, FALL: lab(body, PLAIN)})) == [], body


@pytest.mark.parametrize("level, kind, n", [
    ("middle", "home", 1), ("high", "home", 0), ("research", "home", 0), ("elementary", "data", 0),
    ("elementary", "reproduction", 0), ("elementary", "activity", 1)])
def test_h002_only_in_young_volumes_and_hands_on_labs(handbook, level, kind, n):
    vol = BASE["content/Y1-counting/volume.yaml"].replace("level: elementary", f"level: {level}")
    root = handbook({**PHYS, "content/Y1-counting/volume.yaml": vol,
                     FALL: lab("Roll a marble down the ramp.", f"{{kind={kind} kit=kitchen data=x materials=none}}",
                               "Wear safety glasses.")})
    assert [x[0] for x in h(root)] == ["H002"] * n


@pytest.mark.parametrize("body, word, thing", [
    ("Plug the lamp into the wall socket.", "wall socket", "mains electricity"),
    ("Clean the ramp with caustic soda.", "caustic soda", "a strong acid or base"),
    ("Heat the ball with a blowtorch.", "blowtorch", "a flame beyond a candle"),
    ("Time the steam of a pressure cooker.", "pressure cooker", "a pressure vessel"),
    ("Use the americium of a detector.", "americium", "a radioactive source"),
    ("Then look at the Sun.", "look at the Sun", "the Sun through optics or with the eye"),
])
def test_h003_what_a_lab_never_uses(handbook, body, word, thing):
    root = handbook({**PHYS, FALL: lab(body)})
    assert h(root) == [("H003", FALL, LAB, f"the lab lab:ramp uses '{word}': a lab never uses {thing}")]


def test_h003_a_warning_in_the_safety_block_and_a_data_lab(handbook):
    assert h(handbook({**PHYS, FALL: lab(warning="Never use the wall socket.")})) == []
    root = handbook({**PHYS, FALL: lab("Read the log of the wall socket.", "{kind=data data=grid}", warning=None)})
    assert h(root) == []


@pytest.mark.parametrize("body, a, b, why", [
    ("Warm the rubbing alcohol over a candle.", "rubbing alcohol", "candle", "the vapour of rubbing alcohol burns"),
    ("Put a battery in salt water.", "battery", "salt water", "electrolysis of salt water gives chlorine"),
    ("Put baking soda in a sealed bottle.", "Baking soda", "sealed bottle", "a gas in a closed vessel can burst it"),
])
def test_h003_two_things_together(handbook, body, a, b, why):
    root = handbook({**PHYS, FALL: lab(body)})
    assert h(root) == [("H003", FALL, LAB, f"the lab lab:ramp uses '{a.lower()}' and '{b}': {why}")]


@pytest.mark.parametrize("word, thing", [("bleach", "chlorine bleach"), ("oven cleaner", "a cleaning product"),
                                         ("acetone", "an organic solvent"), ("sulfuric acid", "a strong acid or base")])
def test_h003_what_a_chemistry_lab_never_uses(handbook, word, thing):
    root = handbook({**PHYS, FALL: lab(f"Take some {word}.")})
    assert h(root) == [("H003", FALL, LAB, f"the lab lab:ramp uses '{word}': a lab never uses {thing}")]


def test_the_words_of_the_handbook(handbook):
    root = handbook({**PHYS, FALL: lab("Spin a yo-yo on the ramp."),
                     "safety/en.yaml": "never:\n  a toy that flies: [yo-yo]\n"})
    assert h(root) == [("H003", FALL, LAB, "the lab lab:ramp uses 'yo-yo': a lab never uses a toy that flies")]


def test_the_words_of_chb_in_each_language():
    for lang in ("en", "vi"):
        w = safety.words(lang, "/nonexistent")
        assert set(w.adult) == {"heat", "sharp tool", "small parts", "glass"}
        assert w.water and w.electricity
        assert set(w.never) == set(safety.words("en", "/nonexistent").never)
        assert set(w.together) == set(safety.words("en", "/nonexistent").together)
        assert all(len(sides) == 2 and all(sides) for sides in w.together.values())
        assert set(w.box) == {"glasses", "waste", "emergency"} and all(w.box.values())


def test_a_translation_takes_its_own_words(handbook):
    """chb check --lang vi checks the Vietnamese labs with the Vietnamese words."""
    body = textwrap.dedent(FALL_TEXT).split("---\n", 2)[2]
    body = body.replace("Balls roll down a slope", "Bi lăn xuống dốc").replace(END, VI_END)
    root = vietnamese(handbook(PHYS), body)
    assert h(root, "vi") == []
    vi_lab = LAB + 4
    root = vietnamese(root, body.replace("adult=true", "").replace("Film a ball on a ramp with the phone.",
                                                                   "Thả một viên bi lăn trên dốc."))
    assert [x[:3] for x in h(root, "vi")] == [("H002", VI_FALL, vi_lab)]
    root = vietnamese(root, body.replace("Film a ball on a ramp with the phone.", "Cắm đèn vào ổ cắm điện."))
    assert h(root, "vi") == [("H003", VI_FALL, vi_lab, "the lab lab:ramp uses 'ổ cắm điện': a lab never uses "
                                                       "mains electricity")]
    # an English word in the Vietnamese text is not a Vietnamese word
    root = vietnamese(root, body.replace("adult=true", "").replace("Film a ball on a ramp with the phone.",
                                                                   "Roll a marble."))
    assert h(root, "vi") == []


# ------------------------------------------------------------------ H004 to H006: the materials and the safety box

MATERIALS = """
    water:
      name: {en: water, vi: nước}
      words: {vi: [cốc nước]}
      kit: kitchen
      limits: {elementary: {amount: 2 L}}
    salt:
      name: {en: salt, vi: muối ăn}
      kit: kitchen
      limits: {elementary: {amount: any}}
    vinegar:
      name: {en: vinegar, vi: giấm}
      kit: kitchen
      limits: {elementary: {amount: 100 mL, concentration: 5 %}, high: {amount: 250 mL, concentration: 5 %}}
    epsom-salt:
      name: {en: Epsom salt, vi: muối Epsom}
      kit: pharmacy
      limits: {middle: {amount: 50 g}}
    iodine-tincture:
      name: {en: iodine tincture, vi: cồn iốt}
      kit: pharmacy
      limits: {middle: {amount: 10 drops}}
    hydrogen-peroxide:
      name: {en: hydrogen peroxide, vi: oxy già}
      kit: pharmacy
      adult: true
      limits: {middle: {amount: 50 mL, concentration: 3 %}}
    washing-soda:
      name: {en: washing soda, vi: soda giặt}
      kit: pharmacy
      limits: {middle: {amount: 20 g}}
      ghs: [GHS07]
      source: a test
      looked: 2026-12-22
"""
GLASSES = "Wear safety glasses. Keep the ramp low."


def level(name: str) -> dict:
    vol = BASE["content/Y1-counting/volume.yaml"].replace("level: elementary", f"level: {name}")
    if name == "undergraduate":
        vol = vol.replace("level: undergraduate", "level: undergraduate\n        year: 1")
    return {"content/Y1-counting/volume.yaml": vol}


def home(handbook, body: str, materials: str, at: str = "middle", kit: str = "kitchen,pharmacy", more: str = "",
         ghs: str = "", warning: str = GLASSES, kind: str = "home") -> list[str]:
    """The H messages of a lab with these materials in a volume of the level `at`."""
    text = lab(body, f'{{kind={kind} kit={kit} materials="{materials}" {more}}}', warning)
    if ghs:
        text = text.replace("    ::: safety\n", f"    ::: safety {{ghs={ghs}}}\n")
    root = handbook({**PHYS, **level(at), FALL: text, "style/materials.yaml": MATERIALS})
    return [f"{code} {msg}" for code, _, _, msg in h(root)]


@pytest.mark.parametrize("body, materials, at", [
    ("Mix the vinegar with water.", "vinegar 100 mL 5 %, water 1 L", "middle"),
    ("Mix $100$ mL of 5 % vinegar with \\qty{0.5}{L} of water.", "vinegar 0.1 L 5%, water 1 L", "elementary"),
    ("Pour the vinegar.", "vinegar 250 mL 5 %", "high"),
    ("Pour the vinegar.", "vinegar 250 mL 5 %", "undergraduate"),
    ("Weigh the Epsom salt.", "epsom-salt 50 g", "middle"),      # it is not salt
    ("Taste nothing. Weigh the salt.", "salt", "middle"),
])
def test_h004_materials_of_the_list(handbook, body, materials, at):
    assert home(handbook, body, materials, at, "kitchen" if at == "elementary" else "kitchen,pharmacy") == []


@pytest.mark.parametrize("body, materials, at, msg", [
    ("Stir it.", "", "middle", "is a home lab that does not say what it uses"),
    ("Stir it.", "borax 5 g", "middle", "uses borax, which is not on the allowed list"),
    ("Stir it.", "vinegar 200 mL 5 %", "middle", "uses 200 mL of vinegar, but the most for a middle volume is 100 mL"),
    ("Stir it.", "vinegar 1 L 5 %", "high", "uses 1 L of vinegar, but the most for a high volume is 250 mL"),
    ("Stir it.", "vinegar 50 mL 25 %", "high", "uses 25 % of vinegar, but the most for a high volume is 5 %"),
    ("Stir it.", "vinegar 50 mL", "middle", "does not give the concentration of vinegar as the allowed list"),
    ("Stir it.", "vinegar 5 %", "middle", "does not give the amount of vinegar as the allowed list does, in mL"),
    ("Stir it.", "epsom-salt 50 mL", "middle", "does not give the amount of epsom-salt as the allowed list does, in g"),
    ("Stir it.", "epsom-salt 50 g 2 %", "middle", "gives a concentration of epsom-salt, but the allowed list has none"),
    ("Stir it.", "iodine-tincture 40 drops", "middle",
     "uses 40 drops of iodine-tincture, but the most for a middle volume is 10 drops"),
    ("Pour the vinegar on the salt.", "vinegar 50 mL 5 %", "middle",
     "the text of the lab lab:ramp names 'salt', but materials= does not list salt"),
    ("Pour 500 mL of vinegar.", "vinegar 50 mL 5 %", "middle",
     "the text of the lab lab:ramp uses 500 mL of 'vinegar', but materials= gives 50 mL"),
    ("Pour $500$ mL of white vinegar.", "vinegar 50 mL 5 %", "middle", "uses 500 mL of 'vinegar'"),
    ("Pour the vinegar (25 %).", "vinegar 50 mL 5 %", "middle", "uses 25 % of 'vinegar', but materials= gives 5 %"),
    ("Pour the $25\\%$ vinegar.", "vinegar 50 mL 5 %", "middle", "uses 25 % of 'vinegar'"),
])
def test_h004_a_planted_unsafe_material(handbook, body, materials, at, msg):
    d = home(handbook, body, materials, at)
    assert len(d) == 1 and d[0].startswith("H004 ") and msg in d[0], d


def test_h004_a_strong_solution_of_a_material_for_an_adult(handbook):
    """The classic mistake: hydrogen peroxide of 30 percent in place of 3 percent."""
    d = home(handbook, "Pour the hydrogen peroxide.", "hydrogen-peroxide 50 mL 30 %")
    assert d == ["H002 the lab lab:ramp in a middle volume names hydrogen-peroxide (style/materials.yaml), so the "
                 "reader does it with an adult",
                 "H004 the lab lab:ramp uses 30 % of hydrogen-peroxide, but the most for a middle volume is 3 %"]
    d = home(handbook, "Pour 50 mL of 3 % hydrogen peroxide.", "hydrogen-peroxide 50 mL 3 %", more="adult=true")
    assert d == []


def test_h004_the_kits_keep_to_their_levels(handbook):
    d = home(handbook, "Weigh it.", "epsom-salt 5 g", "elementary")
    assert d == ["H004 the lab lab:ramp in an elementary volume uses the kit pharmacy, which starts at the level "
                 "middle",
                 "H004 the lab lab:ramp uses epsom-salt, which the allowed list does not give for an elementary volume"]
    d = home(handbook, "Weigh it.", "epsom-salt 5 g", kit="kitchen")
    assert d == ["H004 the lab lab:ramp uses epsom-salt of the kit pharmacy, which its kit= does not name"]


def test_h004_an_activity_names_its_materials_too(handbook):
    assert home(handbook, "Smell nothing. Roll it.", "none", kind="activity") == []
    d = home(handbook, "Pour the vinegar.", "none", kind="activity")
    assert d == ["H004 the text of the lab lab:ramp names 'vinegar', but materials= does not list vinegar"]


def test_h004_a_handbook_with_no_list(handbook):
    root = handbook({**PHYS, "style/materials.yaml": None})
    assert h(root) == [("H004", FALL, LAB, "the lab lab:ramp is a home lab, and the handbook has no "
                                           "style/materials.yaml")]


def test_h004_and_h007_take_no_allowance(handbook):
    text = lab("Stir it.", '{kind=home kit=kitchen materials="borax 5 g" adult=true}')
    text = text.replace("    ::: lab", "    <!-- chb:allow H004 the borax is old -->\n    ::: lab")
    root = handbook({**PHYS, FALL: text})
    d = [(x.code, x.line, x.msg) for x in check(Book(root))]
    assert ("H004", LAB + 1, "the lab lab:ramp uses borax, which is not on the allowed list") in d
    assert ("S004", LAB, "no chb:allow comment allows H004") in d


@pytest.mark.parametrize("entry, msg", [
    ("sugar: {name: {vi: đường}, kit: kitchen, limits: {middle: {amount: 5 g}}}", "the entry sugar has no name"),
    ("sugar: {name: {en: sugar}, kit: garage, limits: {middle: {amount: 5 g}}}", "the kit of sugar must be one of"),
    ("sugar: {name: {en: sugar}, kit: kitchen}", "the entry sugar has no limits"),
    ("sugar: {name: {en: sugar}, kit: kitchen, limits: {adult: {amount: 5 g}}}", "the limits of sugar name `adult`"),
    ("sugar: {name: {en: sugar}, kit: kitchen, limits: {middle: {amount: 5 spoons}}}", "has the amount `5 spoons`"),
    ("sugar: {name: {en: sugar}, kit: kitchen, limits: {middle: {concentration: 5 %}}}", "must have an amount"),
    ("sugar: {name: {en: sugar}, kit: kitchen, limits: {middle: {amount: 5 %}}}", "has the amount `5 %`"),
    ("sugar: {name: {en: sugar}, kit: kitchen, limits: {middle: {amount: 5 g}}, color: white}", "the key `color`"),
    ("acid: {name: {en: acid}, kit: kitchen, limits: {middle: {amount: 5 g}}, ghs: [GHS05], source: x, "
     "looked: 2026-12-22}", "acid has the pictogram GHS05, so it is not a material for a home lab"),
    ("acid: {name: {en: acid}, kit: kitchen, limits: {middle: {amount: 5 g}}, ghs: [GHS07]}", "need their source"),
    ("sugar: {name: {en: sugar}, kit: kitchen, limits: {middle: {amount: 5 g}}, buy: {en: A shop.}}",
     "the buy of sugar must have a text in each language, as buy: {en: ..., vi: ...}"),
    ("sugar: {name: {en: sugar}, kit: kitchen, limits: {middle: {amount: 5 g}}, disposal: {en: The bin., vi: ''}}",
     "the disposal of sugar must have a text in each language"),
    ("sugar: {name: {en: sugar}, kit: kitchen, limits: {middle: {amount: 5 g}}, disposal: The bin.}",
     "the disposal of sugar must have a text in each language"),
    ("- sugar", "must be a mapping from a slug to an entry"),
    ("sugar: {name: [", "is not YAML"),
])
def test_h004_the_form_of_the_allowed_list(handbook, entry, msg):
    root = handbook({"style/materials.yaml": "\n" + entry + "\n"})
    d = h(root)
    assert len(d) == 1 and d[0][:2] == ("H004", "style/materials.yaml") and d[0][2] >= 1 and msg in d[0][3], d
    assert hazards.materials(root).items == {}


def test_where_to_buy_a_material_and_how_to_throw_it_away(handbook):
    root = handbook({"style/materials.yaml": """
        sugar:
          name: {en: sugar, vi: đường}
          kit: kitchen
          limits: {elementary: {amount: 100 g}}
          buy: {en: A food shop., vi: Cửa hàng thực phẩm.}
          disposal: {en: Down the sink with water., vi: Đổ xuống bồn rửa với nước.}
        water:
          name: {en: water, vi: nước}
          kit: kitchen
          limits: {elementary: {amount: 2 L}}
    """})
    assert h(root) == []
    got = hazards.materials(root).items
    assert got["sugar"].buy == {"en": "A food shop.", "vi": "Cửa hàng thực phẩm."}
    assert got["sugar"].disposal["vi"] == "Đổ xuống bồn rửa với nước."
    assert got["water"].buy == got["water"].disposal == {}


@pytest.mark.parametrize("drop, msg", [
    ("Throw away the tape.", "how to throw things away"),
    ("If something goes wrong, call the emergency number.", "what to do if something goes wrong"),
    ("Wear safety glasses.", "to wear safety glasses"),
])
def test_h005_what_the_safety_block_says(handbook, drop, msg):
    text = lab(attrs=GOOD, warning=GLASSES).replace(drop, "")
    assert h(handbook({**PHYS, **level("middle"), FALL: text})) == [
        ("H005", FALL, SAFETY, f"the safety block of the lab lab:ramp does not say {msg}")]


def test_h006_the_pictograms_of_the_materials(handbook):
    d = home(handbook, "Weigh it.", "washing-soda 5 g")
    assert d == ["H006 the materials of the lab lab:ramp have the pictograms GHS07, which no safety block shows"]
    assert home(handbook, "Weigh it.", "washing-soda 5 g", ghs="GHS07") == []
    assert home(handbook, "Weigh it.", "washing-soda 5 g", ghs="GHS07,GHS06") == [
        "H006 the lab lab:ramp shows the pictogram GHS06: a material with it is not for a lab at home"]
    d = home(handbook, "Weigh it.", "washing-soda 5 g", ghs="GHS07,skull")
    assert d == ["H006 `skull` is not a pictogram of the GHS, which has the codes GHS01 to GHS09"]


def test_the_book_prints_the_materials_and_the_pictograms(handbook):
    text = lab("Weigh it.", '{kind=home kit=pharmacy materials="washing-soda 2.5 g, iodine-tincture 1 drop"}', GLASSES)
    text = text.replace("    ::: safety\n", "    ::: safety {ghs=GHS07}\n")
    root = handbook({**PHYS, **level("middle"), FALL: text, "style/materials.yaml": MATERIALS})
    md = md_of(root)
    assert "[Materials: washing soda (2.5 g), iodine tincture (1 drop)]{.boxmeta" in md
    assert "[Pictograms: exclamation mark (GHS07)]{.boxmeta" in md
    md = book_vi(root, text)
    assert "[Nguyên liệu: soda giặt (2,5 g), cồn iốt (1 giọt)]{.boxmeta" in md
    assert "[Hình đồ cảnh báo: dấu chấm than (GHS07)]{.boxmeta" in md


def book_vi(root: str, text: str) -> str:
    vietnamese(root, textwrap.dedent(text).split("---\n", 2)[2])
    book = Book(root, "vi")
    return book.markdown(book.volume("Y1"))[0]


def test_h004_the_words_and_the_decimal_comma_of_a_translation(handbook):
    attrs = '{kind=home kit=kitchen materials="vinegar 0.05 L 5 %"}'
    root = handbook({**PHYS, **level("middle"), FALL: lab("Pour it.", attrs, GLASSES),
                     "style/materials.yaml": MATERIALS})
    body = textwrap.dedent(lab("Pour it.", attrs, "Đeo kính bảo hộ.").replace(END, VI_END)).split("---\n", 2)[2]
    vietnamese(root, body.replace("Pour it.", "Rót 0,05 L giấm 5% vào cốc."))
    assert h(root, "vi") == []
    vietnamese(root, body.replace("Pour it.", "Rót 0,5 L giấm 25% vào cốc nước."))
    assert [x[3] for x in h(root, "vi")] == [
        "the text of the lab lab:ramp names 'cốc nước', but materials= does not list water",
        "the text of the lab lab:ramp uses 0.5 L of 'giấm', but materials= gives 0.05 L",
        "the text of the lab lab:ramp uses 25 % of 'giấm', but materials= gives 5 %"]


# ------------------------------------------------------------------ the supervised lab

SUPERVISED = "{kind=supervised data=juice-titration}"


def supervised(handbook, at: str = "high", ghs: str = " {ghs=GHS05}", attrs: str = SUPERVISED, body: str = "") -> list:
    text = lab(body or "The class finds how much hydrochloric acid neutralises the base.", attrs, "Keep it off skin.")
    text = text.replace(END, "").replace("    ::: safety\n", f"    ::: safety{ghs}\n")
    return h(handbook({**PHYS, **level(at), FALL: text}))


def test_a_supervised_lab_may_use_what_a_home_lab_may_not(handbook):
    assert supervised(handbook) == [] and supervised(handbook, "undergraduate", " {ghs=none}") == []


def test_a_supervised_lab_and_its_level_and_box(handbook):
    assert supervised(handbook, "middle") == [
        ("H004", FALL, LAB, "the lab lab:ramp in a middle volume is a supervised lab, which starts at the level high")]
    assert supervised(handbook, ghs="") == [
        ("H006", FALL, SAFETY, "the safety block of the lab lab:ramp gives no pictograms")]
    root = handbook({**PHYS, **level("high"), FALL: lab(attrs=SUPERVISED, warning=None)})
    assert h(root) == [("H001", FALL, LAB, "the lab lab:ramp is a supervised lab with no safety block")]


# ------------------------------------------------------------------ H007: the restricted list

SETS = "content/Y1-counting/01-small-numbers/notes.md"
NOTES = """
    ---
    title: Notes
    ---

    The history of explosives is long.
"""


def test_h007_a_subject_of_the_restricted_list_needs_a_review(handbook):
    root = handbook({SETS: NOTES})
    assert h(root) == [("H007", SETS, 5, "'explosives' is on the restricted list (explosives), and the file has no "
                                         "safety review")]
    now = source_hash(open(os.path.join(root, SETS), "rb").read())
    review = f"- {{file: {SETS}, classes: [explosives], hash: '{now}', pull: 7, date: 2026-12-22}}\n"
    root = handbook({SETS: NOTES, "style/reviews.yaml": review})
    assert h(root) == []
    root = handbook({SETS: NOTES + "\n    A new sentence.\n", "style/reviews.yaml": review})
    assert h(root) == [("H007", SETS, 5, "'explosives' is on the restricted list (explosives), and the file changed "
                                         "since its safety review")]


@pytest.mark.parametrize("rel, text", [
    ("figs/Y1/y1-dots.py", "# an explosive figure\n"),
    ("sims/Y1/fall/README.md", "An explosive program.\n"),
    ("data/Y1/rates/table.csv", "name,rate\nexplosive,1\n"),
    ("examples/Y1/sum/sum.go", "package sum // explosive\n"),
])
def test_h007_figures_data_and_programs(handbook, rel, text):
    d = h(handbook({**PHYS, rel: text}))
    assert [x[:2] for x in d] == [("H007", rel)], d


def test_h007_a_translation_takes_its_own_words(handbook):
    root = handbook(PHYS)
    body = textwrap.dedent(FALL_TEXT).split("---\n", 2)[2].replace(END, VI_END)
    vietnamese(root, body.replace("Balls roll down a slope", "Lịch sử của chất nổ"))
    d = h(root, "vi")
    assert [x[:2] for x in d] == [("H007", VI_FALL)] and "'chất nổ'" in d[0][3]


def test_h007_a_handbook_with_no_restricted_list(handbook):
    d = [x for x in check(Book(handbook({"style/restricted.yaml": None}))) if x.code == "H007"]
    assert [(x.level, x.path) for x in d] == [("warning", "style/restricted.yaml")]


@pytest.mark.parametrize("word, text", [
    ("thuỷ ngân", "một nhiệt kế thủy ngân"), ("thủy ngân", "Thuỷ ngân là một kim loại"), ("hoá học", "HÓA HỌC"),
    ("sức khỏe", "tốt cho sức khoẻ"), ("ma tuý", "chất ma túy"),
])
def test_a_word_has_two_places_for_its_tone(word, text):
    assert safety._pattern(word).search(text)
    assert not safety._pattern(word).search("thuy ngan, hoa hoc, suc khoe, ma tuy")


@pytest.mark.parametrize("files, msg", [
    ({"style/restricted.yaml": "\nx: {name: {en: x}, words: {en: [x-y]}, how: no}\n"}, "only names and words"),
    ({"style/restricted.yaml": "\nx: {name: {en: x}}\n"}, "the class x has no words"),
    ({"style/reviews.yaml": "\n- {file: content/series.yaml, classes: [explosives]}\n"}, "a review has file, classes"),
    ({"style/reviews.yaml": f"\n- {{file: {SETS}, classes: [poems], hash: 'aaaaaaaa', pull: 7, date: 2026-12-22}}\n"},
     "names the class poems, which is not in style/restricted.yaml"),
    ({"style/reviews.yaml": "\n- {file: no.md, classes: [explosives], hash: 'aaaaaaaa', pull: 7, date: 2026-12-22}\n"},
     "the review names no.md, which does not exist"),
])
def test_h007_the_form_of_the_files(handbook, files, msg):
    d = h(handbook(files))
    assert len(d) == 1 and d[0][0] == "H007" and msg in d[0][3], d


# ------------------------------------------------------------------ H008: an order to the reader outside a lab

def record(name: str, formula: str, kit: str = "none", kind: str = "ionic", **more) -> dict:
    return {"id": name.replace(" ", "-"), "names": {"en": name, **more}, "formula": formula, "kind": kind, "kit": kit,
            "ghs": {"clp": "none"}}


SHELF = [record("aluminium", "Al", kind="metal"), record("silver nitrate", "AgNO3"),
         record("dinitrogen tetroxide", "N2O4", kind="molecular"), record("permanganate", "MnO4^-", kind="ion"),
         record("acetic acid", "CH3COOH", kind="molecular", common=["ethanoic acid"]),
         record("sucrose", "C12H22O11", kit="kitchen", kind="molecular"), record("hydrogen", "H2", kind="molecular")]
TOOTHPICKS = """
    toothpicks:
      name: {en: toothpicks, vi: tăm}
      words: {en: [toothpick, toothpicks]}
      kit: models
      adult: true
      limits: {middle: {amount: 50 pieces}}
"""


def shelf() -> dict:
    """The substances of these tests, one file for each letter, and the allowed list with toothpicks."""
    files = {f"substances/{a}.yaml": "\n" + yaml.safe_dump([r for r in SHELF if r["id"][0] == a])
             for a in {r["id"][0] for r in SHELF}}
    return {**files, "style/materials.yaml": MATERIALS + TOOTHPICKS}


def said(handbook, text: str, after: str = "") -> list[tuple[int, str]]:
    """The H008 warnings (line, message) of a page with this paragraph before its lab, and this one after it."""
    page = FALL_TEXT.replace("    A stone falls,", f"    {text}\n\n    A stone falls,") + f"\n    {after}\n"
    found = [d for d in check(Book(handbook({**PHYS, **shelf(), FALL: page}))) if d.code == "H008"]
    assert all(d.level == "warning" and d.path == FALL for d in found)
    return [(d.line, d.msg.split("(")[1].split(")")[0]) for d in found]


@pytest.mark.parametrize("text, what", [      # the safety reader of the handbook held these sentences
    ("Put a piece of aluminium into a solution with copper ions, and copper metal grows on it.", "put ... aluminium"),
    ("Seal pure $\\ce{N2O4}$ into a bulb. Its volume stays the same now.", "seal ... \\ce{N2O4}"),
    ("You may weigh them, boil them and burn them, and you will find no difference.", "you may boil it"),
    ("Hang a clean copper wire into a clear solution of silver nitrate.", "hang ... silver nitrate"),
    ("Drop hydrogen peroxide into a violet solution of permanganate with some acid.", "drop ... hydrogen peroxide"),
    ("Test it on a model of clay and toothpicks if you doubt it.", "test ... toothpicks"),
    ("Take eight balls of clay for the carbons and seven toothpicks for the bonds.", "take ... toothpicks"),
    ("It is easy. Then carefully pour the [silver nitrate]{.idx} into a glass.", "pour ... silver nitrate"),
])
def test_h008_an_order_outside_a_lab(handbook, text, what):
    assert said(handbook, text) == [(5, what)]


@pytest.mark.parametrize("text", [
    "The teacher hangs a clean copper wire into a clear solution of silver nitrate.",
    "Take one mole of ethanoic acid as a gas, with nothing around it, and pull each molecule apart.",
    "Take acetic acid as nothing but a weak acid.",
    "Put these six into the order of their boiling points: ethanol, acetic acid, silver nitrate.",
    "Put a spoon of sucrose into a glass of cold water and do not stir.",         # a kitchen substance
    "Add salt and vinegar to the water.",                                         # materials that ask for no care
    "Add hydrogen to both sides.",                                                # atoms on paper
    "Heat drives the dinitrogen tetroxide apart.",                                # a noun
    "Put the silver nitrate of @fig:dots beside the other one.",
    "Test the aluminium in your mind.",                                           # only with a material of the list
    "Take toothpicks as an example.",
    "| Put a piece of aluminium into it | 3 |",
    "<!-- chb:allow H008 the words of an old book -->\n    Put a piece of aluminium into it.",
])
def test_h008_no_order(handbook, text):
    assert said(handbook, text) == []


def test_h008_a_lab_is_its_place(handbook):
    root = handbook({**PHYS, **shelf(), FALL: lab("Put a piece of aluminium into the glass.")})
    assert [x for x in h(root) if x[0] == "H008"] == []


def test_h008_a_safety_box_or_a_lab_is_enough_for_a_material_and_not_for_a_substance(handbook):
    picks = "Test it on a model of clay and toothpicks."
    metal = "Put a piece of aluminium into the glass."
    assert said(handbook, f"{picks} The box of @lab:ramp has the rest.") == []
    assert said(handbook, "A stone.", after=picks) == []
    assert [w for _, w in said(handbook, f"{metal} The box of @lab:ramp has the rest.")] == ["put ... aluminium"]
    assert [w for _, w in said(handbook, "A stone.", after=metal)] == ["put ... aluminium"]


def test_h008_a_language_with_no_words_for_it(handbook):
    assert safety.words("vi", handbook(PHYS)).order == {}
