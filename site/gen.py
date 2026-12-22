#!/usr/bin/env python3
"""Write the computed parts of the pages of the shell (shell/**/*.html).

Each part sits between two markers, <!-- gen:NAME --> and <!-- /gen:NAME -->,
in any page of the shell (Figures 1 and 2 are on /about/ and /vi/about/,
Table 1 on /map/ and /vi/map/), and this script replaces the text between
them. Each part must be in some page. Run it after a change to the data
below; it is safe to run again (the output is the same).

    chb site gen [--site DIR]            write the parts into the pages of DIR/shell/
    chb site gen --check [--site DIR]    fail when a page of DIR/shell/ is not current
    python3 gen.py [--check] [DIR]       the same without chb (DIR defaults to $CHEMISTRY3_SITE, else .)

Parts (each NAME also has the Vietnamese part NAME-vi):
  fade, fade-readout             Figure 1: a dye that fades, in three views
  titration, titration-readout   Figure 2: the pH when a base is added to acetic acid
  shelf-map                      Table 1: the volumes planned at each level, by shelf

The figures are the states that the page shows when JavaScript is off. The
moving figures fade and titration of site/figures/ (figures.js, chb/interactive.py)
draw them with the same rules when the reader moves them; the readouts carry
the keys, the decimals and the sentences that figures.js fills in.
"""

from __future__ import annotations

import math
import os
import re
import sys
from pathlib import Path

# The checkout of the site: the first argument that is not an option, else $CHEMISTRY3_SITE, else the current folder.
_ARG = next((a for a in sys.argv[1:] if not a.startswith("-")), "")
ROOT = Path(_ARG or os.environ.get("CHEMISTRY3_SITE") or ".").resolve()
SHELL = ROOT / "shell"

LANGS = ("en", "vi")


def num(x: float, digits: int, lang: str) -> str:
    """A number with a fixed count of decimals and the decimal mark of the language."""
    s = f"{x:.{digits}f}"
    return s.replace(".", ",") if lang == "vi" else s


# ---------------------------------------------------------------- fade

# Figure 1, the three views of a violet dye that loses its colour in a strong
# excess of base. The base is in excess, so each dye particle has the same
# chance to react in each second, and the concentration follows
#     c / c0 = 2^(-t / T),
# with the half-life T. The figure shows the same moment three times: the
# beaker, 100 particles, and the curve. Each particle gets a lifetime from the
# exponential distribution, -T log2(u), with u from a small random generator
# with a fixed seed, so the crowd follows the curve and is never exactly on it.
FT10 = 10  # the time in tenths of a half-life that the page shows without JavaScript
FW, FH = 360, 186  # the viewBox
FN = 100  # particles
FSEED = 2148
FBX, FBY, FBW, FBH = 112, 36, 92, 116  # the box of the particles
FX0, FY0, FSX, FSY = 240, 152, 21, 100  # the origin of the graph, pixels for a half-life and for c = c0


def f2(x: float) -> str:
    return f"{x:.2f}"


def fade_particles() -> list[tuple[float, float, float]]:
    """The place in the box and the lifetime, in half-lives, of each particle."""
    x = FSEED
    u = []
    for _ in range(3 * FN):
        x = x * 16807 % 2147483647  # the generator of Park and Miller; its products are exact in JavaScript too
        u.append(x / 2147483647)
    out = []
    for i in range(FN):
        cx = FBX + FBW * (i % 10 + 0.5 + 0.44 * (u[3 * i] - 0.5)) / 10
        cy = FBY + FBH * (i // 10 + 0.5 + 0.56 * (u[3 * i + 1] - 0.5)) / 10
        out.append((cx, cy, -math.log2(u[3 * i + 2])))
    return out


def fade_state(t10: int) -> tuple[float, float, int]:
    """The time in half-lives, the part of the dye that is left in per cent, and the number of particles left."""
    t = t10 / 10
    return t, 100 * 2.0**-t, sum(1 for p in fade_particles() if p[2] > t)


def fade_curve() -> str:
    return " ".join(f"{f2(FX0 + i / 10 * FSX)},{f2(FY0 - FSY * 2.0 ** (-i / 10))}" for i in range(51))


def fade_steps(t: float) -> str:
    """The count of the particles until the time t, as a staircase."""
    y = FY0 - FSY
    pts = [f"{f2(FX0)},{f2(y)}"]
    n = FN
    for life in sorted(p[2] for p in fade_particles()):
        if life > t:
            break
        x = FX0 + life * FSX
        n -= 1
        pts.append(f"{f2(x)},{f2(FY0 - FSY * (n + 1) / FN)}")
        pts.append(f"{f2(x)},{f2(FY0 - FSY * n / FN)}")
    pts.append(f"{f2(FX0 + t * FSX)},{f2(FY0 - FSY * n / FN)}")
    return " ".join(pts)


def fade_body(t10: int) -> str:
    """The parts of the figure that change with the time."""
    t, pct, _ = fade_state(t10)
    out = [f'<rect class="dye" x="17" y="66" width="68" height="85" rx="5" fill-opacity="{f2(0.9 * pct / 100)}"/>']
    for cx, cy, life in fade_particles():
        kind = "dye" if life > t else "gone"
        out.append(f'<circle class="{kind}" cx="{f2(cx)}" cy="{f2(cy)}" r="3.2"/>')
    out.append(f'<polyline class="steps" points="{fade_steps(t)}"/>')
    out.append(f'<circle class="dot" cx="{f2(FX0 + t * FSX)}" cy="{f2(FY0 - FSY * pct / 100)}" r="3.4"/>')
    return "\n".join(out)


FADE_TEXT = {
    "en": {
        "title": "Figure 1: a dye that fades, in three views, after one half-life",
        "desc": (
            "On the left, a beaker with a violet liquid at half of its first colour. In the middle, a box with one "
            "hundred particles: about half are violet and the others are empty rings, mixed without a pattern. On "
            "the right, a curve that starts at 100 per cent and falls to 50, 25 and 12.5 per cent at one, two and "
            "three half-lives. A staircase, the count of the violet particles, stays close to the curve. A dot marks "
            "the present time."
        ),
        "views": ("what you see", "what the particles do", "what we write"),
        "axis": "half-lives",
    },
    "vi": {
        "title": "Hình 1: một chất màu phai dần, dưới ba góc nhìn, sau một chu kỳ bán huỷ",
        "desc": (
            "Bên trái là một cốc chất lỏng màu tím, còn một nửa độ đậm ban đầu. Ở giữa là một hộp có một trăm hạt: "
            "khoảng một nửa màu tím, các hạt còn lại là vòng tròn rỗng, xen lẫn không theo quy luật nào. Bên phải là "
            "một đường cong bắt đầu ở 100 phần trăm và giảm còn 50, 25 và 12,5 phần trăm sau một, hai và ba chu kỳ "
            "bán huỷ. Một đường bậc thang, số hạt màu tím đếm được, luôn ở gần đường cong. Một chấm đánh dấu thời "
            "điểm hiện tại."
        ),
        "views": ("điều ta thấy", "điều các hạt làm", "điều ta viết"),
        "axis": "chu kỳ bán huỷ",
    },
}


def fade_frame(lang: str) -> str:
    """The parts of the figure that stay: the words, the box and the axes."""
    t = FADE_TEXT[lang]
    out = [
        f'<text class="lab" x="{x}" y="18" text-anchor="middle">{w}</text>'
        for x, w in zip((51, 158, 294), t["views"], strict=True)
    ]
    out.append(f'<rect class="box" x="{FBX}" y="{FBY}" width="{FBW}" height="{FBH}" rx="3"/>')
    out.append(f'<line class="axis" x1="{FX0}" y1="{FY0}" x2="{FX0 + 5 * FSX + 6}" y2="{FY0}"/>')
    out.append(f'<line class="axis" x1="{FX0}" y1="{FY0}" x2="{FX0}" y2="{FY0 - FSY - 10}"/>')
    for i in range(1, 6):
        x = FX0 + i * FSX
        out.append(f'<line class="tick" x1="{x}" y1="{FY0}" x2="{x}" y2="{FY0 + 4}"/>')
        out.append(f'<text class="num" x="{x}" y="{FY0 + 15}" text-anchor="middle">{i}</text>')
    for pct in (50, 100):
        y = FY0 - pct
        out.append(f'<line class="tick" x1="{FX0 - 4}" y1="{y}" x2="{FX0}" y2="{y}"/>')
        out.append(f'<text class="num" x="{FX0 - 6}" y="{y + 4}" text-anchor="end">{pct}%</text>')
    out.append(f'<text class="num" x="{FX0 + 5 * FSX + 6}" y="{FY0 + 28}" text-anchor="end">{t["axis"]}</text>')
    out.append(f'<polyline class="ref" points="{FX0},{FY0 - 50} {FX0 + FSX},{FY0 - 50} {FX0 + FSX},{FY0}"/>')
    out.append(f'<polyline class="path" points="{fade_curve()}"/>')
    return "\n".join(out)


FADE_GLASS = (
    '<line class="level" x1="16" y1="66" x2="86" y2="66"/>'
    '<path class="glass" d="M12,36 Q16,37 16,42 L16,145 Q16,152 23,152 L79,152 Q86,152 86,145 L86,36"/>'
)


def fade_svg(lang: str = "en", t10: int = FT10) -> str:
    t = FADE_TEXT[lang]
    fid = "fig1" if lang == "en" else "fig1vi"
    return "\n".join(
        [
            f'<svg class="fig-svg fig-fade" viewBox="0 0 {FW} {FH}" role="img" '
            f'aria-labelledby="{fid}-title {fid}-desc">',
            f'<title id="{fid}-title">{t["title"]}</title>',
            f'<desc id="{fid}-desc">{t["desc"]}</desc>',
            fade_frame(lang),
            fade_body(t10),
            FADE_GLASS,
            "</svg>",
        ]
    )


FADE_SAY = {
    "en": {
        "start": "All the dye is still there.",
        "one": "After one half-life, half of the dye is left.",
        "whole": "After {t} half-lives, one part in {d} is left.",
        "between": "Each half-life takes half of what is left. Nobody can say which particle is next.",
    },
    "vi": {
        "start": "Toàn bộ chất màu vẫn còn.",
        "one": "Sau một chu kỳ bán huỷ, còn lại một nửa chất màu.",
        "whole": "Sau {t} chu kỳ bán huỷ, còn lại một phần {d}.",
        "between": "Mỗi chu kỳ bán huỷ lấy đi một nửa phần còn lại. Không ai nói được hạt nào là hạt tiếp theo.",
    },
}


def says(texts: dict[str, str]) -> str:
    """The sentences of a readout as the attributes data-say-KEY of its .ro-say (site/figures/figures.js)."""
    return "".join(f' data-say-{k}="{v}"' for k, v in texts.items())


def fade_say(t10: int) -> str:
    return "start" if t10 == 0 else "one" if t10 == 10 else "whole" if t10 % 10 == 0 else "between"


def fade_readout(lang: str = "en", t10: int = FT10) -> str:
    t, pct, n = fade_state(t10)
    say = FADE_SAY[lang][fade_say(t10)].format(t=num(t, 1, lang), d=round(2**t))
    left = "particles left" if lang == "en" else "số hạt còn lại"
    return (
        '<p class="readout" aria-live="polite">'
        f'<span class="ro-eq"><var>t</var> = <span class="ro-v" data-key="t" data-digits="1">{num(t, 1, lang)}</span> '
        "<var>T</var><sub>½</sub></span> "
        f'<span class="ro-eq"><var>c</var>/<var>c</var><sub>0</sub> = '
        f'<span class="ro-v" data-key="pct" data-digits="1">{num(pct, 1, lang)}</span>%</span> '
        f'<span class="ro-eq">{left} = <span class="ro-v" data-key="n" data-digits="0">{n}</span></span> '
        f'<span class="ro-say"{says(FADE_SAY[lang])}>{say}</span></p>'
    )


# ---------------------------------------------------------------- titration

# Figure 2. A burette adds V millilitres of sodium hydroxide, 0.100 mol/L, to
# 25.0 mL of acetic acid, 0.100 mol/L. The pH at each volume is the solution of
# the balance of the charges, with no approximation other than ideal solutions:
#     [H+] + [Na+] = [OH-] + [A-],   [A-] = C Ka / (Ka + [H+]).
# The left side minus the right side falls when the pH rises, so bisection
# always finds the one root.
TV = 12.5  # the volume in mL that the page shows without JavaScript: half of the way to the equivalence point
TVA, TC = 25.0, 0.100  # mL of acid, and mol/L of both solutions
TKA, TKW = 10**-4.76, 1e-14
TX0, TY0, TSX, TSY = 36, 182, 6.6, 11  # the origin, pixels for 1 mL and for 1 unit of pH
TW, TH = 320, 218
TINT = (8.2, 10.0)  # the range in which phenolphthalein turns from colourless to pink


def titration_ph(v: float) -> float:
    ca, cb = TC * TVA / (TVA + v), TC * v / (TVA + v)
    lo, hi = 0.0, 14.0
    for _ in range(60):
        ph = (lo + hi) / 2
        h = 10**-ph
        if h + cb - TKW / h - ca * TKA / (TKA + h) > 0:
            lo = ph
        else:
            hi = ph
    return (lo + hi) / 2


def titration_curve() -> str:
    """The curve, with more points near the equivalence point, where it is steep."""
    hundredths = [*range(0, 2400, 25), *range(2400, 2600, 4), *range(2600, 4001, 25)]
    return " ".join(f"{f2(TX0 + n / 100 * TSX)},{f2(TY0 - titration_ph(n / 100) * TSY)}" for n in hundredths)


def pink(ph: float) -> float:
    """The strength of the pink of phenolphthalein, from 0 to 1."""
    return min(1.0, max(0.0, (ph - TINT[0]) / (TINT[1] - TINT[0])))


def titration_body(v: float) -> str:
    ph = titration_ph(v)
    x, y = TX0 + v * TSX, TY0 - ph * TSY
    return "\n".join(
        [
            f'<polyline class="ref" points="{TX0},{f2(y)} {f2(x)},{f2(y)} {f2(x)},{TY0}"/>',
            f'<circle class="dot" cx="{f2(x)}" cy="{f2(y)}" r="3.8"/>',
            f'<path class="pink" d="M255,144 L279,144 L290,170 Q291,174 287,174 L247,174 Q243,174 244,170 Z" '
            f'fill-opacity="{f2(0.8 * pink(ph))}"/>',
        ]
    )


TITR_TEXT = {
    "en": {
        "title": "Figure 2: the titration curve of acetic acid with sodium hydroxide",
        "desc": (
            "The pH against the volume of base, from 0 to 40 millilitres. The curve starts near pH 2.9, rises slowly "
            "through a flat part around pH 4.8, jumps up at 25 millilitres and levels off near pH 12. A dot is at 12.5 "
            "millilitres and pH 4.76. A pink band marks pH 8.2 to 10, where the indicator changes colour; the jump "
            "goes through it. A small flask shows the colour of the solution."
        ),
        "x": "base added (mL)",
    },
    "vi": {
        "title": "Hình 2: đường chuẩn độ acetic acid bằng sodium hydroxide",
        "desc": (
            "Độ pH theo thể tích base, từ 0 đến 40 mililit. Đường cong bắt đầu gần pH 2,9, tăng chậm qua một đoạn "
            "phẳng quanh pH 4,8, nhảy vọt ở 25 mililit rồi đi ngang gần pH 12. Một chấm ở 12,5 mililit và pH 4,76. Một "
            "dải màu hồng đánh dấu pH từ 8,2 đến 10, nơi chất chỉ thị đổi màu; bước nhảy đi qua dải này. Một bình nhỏ "
            "cho thấy màu của dung dịch."
        ),
        "x": "thể tích base đã thêm (mL)",
    },
}


def titration_frame(lang: str) -> str:
    top, bottom = TY0 - TINT[1] * TSY, TY0 - TINT[0] * TSY
    out = [
        f'<rect class="band" x="{TX0}" y="{f2(top)}" width="{f2(40 * TSX)}" height="{f2(bottom - top)}"/>',
        f'<line class="axis" x1="{TX0}" y1="{TY0}" x2="{f2(TX0 + 40 * TSX + 6)}" y2="{TY0}"/>',
        f'<line class="axis" x1="{TX0}" y1="{TY0}" x2="{TX0}" y2="{TY0 - 14 * TSY - 6}"/>',
    ]
    for ml in (0, 10, 20, 30, 40):
        x = TX0 + ml * TSX
        out.append(f'<line class="tick" x1="{f2(x)}" y1="{TY0}" x2="{f2(x)}" y2="{TY0 + 4}"/>')
        out.append(f'<text class="num" x="{f2(x)}" y="{TY0 + 16}" text-anchor="middle">{ml}</text>')
    for ph in (2, 4, 6, 8, 10, 12, 14):
        y = TY0 - ph * TSY
        out.append(f'<line class="tick" x1="{TX0 - 4}" y1="{y}" x2="{TX0}" y2="{y}"/>')
        out.append(f'<text class="num" x="{TX0 - 7}" y="{y + 4}" text-anchor="end">{ph}</text>')
    out.append(f'<text class="num" x="{f2(TX0 + 40 * TSX + 6)}" y="{TY0 + 31}" text-anchor="end">'
               f'{TITR_TEXT[lang]["x"]}</text>')
    out.append(f'<text class="num" x="{TX0 + 7}" y="{TY0 - 14 * TSY + 2}" text-anchor="start">pH</text>')
    out.append(f'<polyline class="path" points="{titration_curve()}"/>')
    return "\n".join(out)


TITR_GLASS = (
    '<line class="level" x1="255" y1="144" x2="279" y2="144"/>'
    '<path class="glass" d="M259,114 L275,114 M261,114 L261,130 L244,170 Q243,174 247,174 L287,174 '
    'Q291,174 290,170 L273,130 L273,114"/>'
)


def titration_svg(lang: str = "en", v: float = TV) -> str:
    t = TITR_TEXT[lang]
    fid = "fig2" if lang == "en" else "fig2vi"
    return "\n".join(
        [
            f'<svg class="fig-svg fig-titration" viewBox="0 0 {TW} {TH}" role="img" '
            f'aria-labelledby="{fid}-title {fid}-desc">',
            f'<title id="{fid}-title">{t["title"]}</title>',
            f'<desc id="{fid}-desc">{t["desc"]}</desc>',
            titration_frame(lang),
            titration_body(v),
            TITR_GLASS,
            "</svg>",
        ]
    )


TITR_SAY = {
    "en": {
        "acid": "Only the weak acid and water.",
        "buffer": "A buffer: the acid and its base are together, and the pH moves slowly.",
        "half": "Half of the acid has reacted, and the pH is the pKa of the acid.",
        "end": "The equivalence point: all the acid has reacted, and the solution is basic, not neutral.",
        "base": "The base is in excess, and it alone sets the pH.",
    },
    "vi": {
        "acid": "Chỉ có acid yếu và nước.",
        "buffer": "Một dung dịch đệm: acid và base liên hợp cùng có mặt, và pH thay đổi chậm.",
        "half": "Một nửa lượng acid đã phản ứng, và pH bằng pKa của acid.",
        "end": "Điểm tương đương: toàn bộ acid đã phản ứng, và dung dịch có tính base, không trung tính.",
        "base": "Base dư, và chỉ mình nó quyết định pH.",
    },
}


def titration_say(v: float) -> str:
    if v == 0:
        return "acid"
    if v == TVA / 2:
        return "half"
    return "buffer" if v < TVA else "end" if v == TVA else "base"


def titration_readout(lang: str = "en", v: float = TV) -> str:
    return (
        '<p class="readout" aria-live="polite">'
        f'<span class="ro-eq"><var>V</var> = <span class="ro-v" data-key="V" data-digits="1">{num(v, 1, lang)}</span>'
        " mL</span> "
        '<span class="ro-eq">pH = <span class="ro-v" data-key="pH" data-digits="2">'
        f"{num(titration_ph(v), 2, lang)}</span></span> "
        f'<span class="ro-say"{says(TITR_SAY[lang])}>{TITR_SAY[lang][titration_say(v)]}</span></p>'
    )


# ---------------------------------------------------------------- shelf map

LEVELS = ["elementary", "middle", "high", "undergraduate", "graduate", "research"]
LEVEL_NAMES = {
    "en": ["Elementary", "Middle", "High", "Undergraduate", "Graduate", "Research"],
    "vi": ["Tiểu học", "Trung học cơ sở", "Trung học phổ thông", "Đại học", "Sau đại học", "Nghiên cứu"],
}

# Shelf letter, then the name and the short subject in each language.
SHELVES = [
    (
        "S",
        {
            "en": ("School chemistry", "From the kitchen to the olympiads"),
            "vi": ("Hoá học phổ thông", "Từ nhà bếp đến các kỳ thi Olympic"),
        },
    ),
    (
        "F",
        {
            "en": ("Foundations and methods", "Measurement, safety, mathematics, programming, data, history"),
            "vi": ("Nền tảng và phương pháp", "Đo lường, an toàn, toán, lập trình, dữ liệu, lịch sử"),
        },
    ),
    (
        "P",
        {
            "en": ("Physical chemistry", "Thermodynamics, kinetics, spectroscopy, surfaces, electrochemistry"),
            "vi": ("Hoá lý", "Nhiệt động lực học, động hoá học, phổ học, bề mặt, điện hoá"),
        },
    ),
    (
        "Q",
        {
            "en": (
                "Quantum, theoretical and computational chemistry",
                "Electronic structure, simulation, machine learning",
            ),
            "vi": ("Hoá học lượng tử, lý thuyết và tính toán", "Cấu trúc electron, mô phỏng, học máy"),
        },
    ),
    (
        "A",
        {
            "en": (
                "Analytical chemistry and measurement",
                "Separation, spectroscopy, mass spectrometry, crystallography, sensors",
            ),
            "vi": ("Hoá học phân tích và đo lường", "Tách chất, quang phổ, khối phổ, tinh thể học, cảm biến"),
        },
    ),
    (
        "I",
        {
            "en": ("Inorganic chemistry", "The elements, complexes, organometallic compounds, solids"),
            "vi": ("Hoá học vô cơ", "Các nguyên tố, phức chất, hợp chất cơ kim, chất rắn"),
        },
    ),
    (
        "O",
        {
            "en": ("Organic chemistry", "Structure, mechanism, synthesis, natural products"),
            "vi": ("Hoá học hữu cơ", "Cấu trúc, cơ chế, tổng hợp, sản phẩm tự nhiên"),
        },
    ),
    (
        "B",
        {
            "en": (
                "Biochemistry, chemical biology and medicinal chemistry",
                "Proteins, enzymes, nucleic acids, metabolism, drugs",
            ),
            "vi": ("Hoá sinh, sinh học hoá học và hoá dược", "Protein, enzyme, nucleic acid, chuyển hoá, thuốc"),
        },
    ),
    (
        "M",
        {
            "en": ("Polymers and materials", "Polymers, colloids, solids, surfaces, nanomaterials"),
            "vi": ("Polymer và vật liệu", "Polymer, chất keo, chất rắn, bề mặt, vật liệu nano"),
        },
    ),
    (
        "E",
        {
            "en": ("Environment, Earth, food and everyday life", "Air, water, soil, rocks, food, space"),
            "vi": ("Môi trường, Trái Đất, thực phẩm và đời sống", "Không khí, nước, đất, đá, thực phẩm, vũ trụ"),
        },
    ),
    (
        "T",
        {
            "en": (
                "Technology, catalysis, energy and industry",
                "Industrial reactions, batteries, catalysts, nuclear chemistry",
            ),
            "vi": (
                "Công nghệ, xúc tác, năng lượng và công nghiệp",
                "Phản ứng công nghiệp, pin, xúc tác, hoá học hạt nhân",
            ),
        },
    ),
    (
        "X",
        {
            "en": ("Frontiers", "Research programs that join shelves"),
            "vi": ("Biên giới nghiên cứu", "Các hướng nghiên cứu nối nhiều kệ sách"),
        },
    ),
]

# The number of volumes planned for each level and shelf, from the catalogue
# of the roadmap (docs/plan/roadmap/tools/catalogue.py of chemistry3-handbook, 248 volumes).
COUNTS = {
    "elementary": {"S": 6},
    "middle": {"S": 6},
    "high": {"S": 13},
    "undergraduate": {"F": 7, "P": 10, "Q": 2, "A": 3, "I": 3, "O": 5, "B": 5, "M": 3, "E": 4, "T": 6},
    "graduate": {"F": 8, "P": 9, "Q": 6, "A": 8, "I": 6, "O": 9, "B": 10, "M": 9, "E": 8, "T": 12},
    "research": {"F": 1, "P": 7, "Q": 8, "A": 7, "I": 6, "O": 7, "B": 12, "M": 12, "E": 8, "T": 13, "X": 9},
}

TABLE_TEXT = {
    "en": {
        "caption": "Volumes planned on each shelf at each level: {total} in all.",
        "shelf": "Shelf",
        "volumes": "Volumes",
        "all": "All shelves",
    },
    "vi": {
        "caption": "Số tập theo kế hoạch trên mỗi kệ ở mỗi bậc: tổng cộng {total} tập.",
        "shelf": "Kệ sách",
        "volumes": "Số tập",
        "all": "Tất cả các kệ",
    },
}


def bucket(n: int) -> int:
    for i, top in enumerate((1, 4, 9, 14), start=1):
        if n <= top:
            return i
    return 5


def shelf_map_table(lang: str = "en") -> str:
    t = TABLE_TEXT[lang]
    total = sum(sum(v.values()) for v in COUNTS.values())
    out = [
        '<table class="shelf-map">',
        f'<caption><span class="fig-n">{"Table" if lang == "en" else "Bảng"} 1.</span> '
        f'{t["caption"].format(total=total)}</caption>',
        "<thead><tr>",
        f'<th scope="col" class="corner">{t["shelf"]}</th>',
    ]
    for name in LEVEL_NAMES[lang]:
        out.append(f'<th scope="col" class="lv"><span>{name}</span></th>')
    out.append(f'<th scope="col" class="tot"><span>{t["volumes"]}</span></th>')
    out.append("</tr></thead>")
    out.append("<tbody>")
    for code, names in SHELVES:
        name, subject = names[lang]
        row = sum(COUNTS[lv].get(code, 0) for lv in LEVELS)
        out.append(
            f'<tr><th scope="row"><span class="code">{code}</span> '
            f'<span class="name">{name}</span><span class="subj">{subject}</span></th>'
        )
        for lv in LEVELS:
            n = COUNTS[lv].get(code, 0)
            if n:
                out.append(f'<td><span class="dot d{bucket(n)}">{n}</span></td>')
            else:
                out.append('<td class="nil"><span class="vh">0</span></td>')
        out.append(f'<td class="tot">{row}</td></tr>')
    out.append("</tbody>")
    out.append(f'<tfoot><tr><th scope="row">{t["all"]}</th>')
    for lv in LEVELS:
        out.append(f"<td>{sum(COUNTS[lv].values())}</td>")
    out.append(f'<td class="tot">{total}</td></tr></tfoot>')
    out.append("</table>")
    return "\n".join(out)


# ---------------------------------------------------------------- write


def replace(text: str, name: str, body: str) -> tuple[str, bool]:
    pat = re.compile(rf"(<!-- gen:{name} -->)(.*?)(<!-- /gen:{name} -->)", re.S)
    if not pat.search(text):
        return text, False
    return pat.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", text), True


def pages() -> list[Path]:
    """The pages of the shell, without the templates of the builder."""
    return sorted(p for p in SHELL.rglob("*.html") if "layout" not in p.relative_to(SHELL).parts)


def parts() -> dict[str, str]:
    out = {}
    for lang in LANGS:
        sfx = "" if lang == "en" else "-vi"
        out[f"fade{sfx}"] = fade_svg(lang)
        out[f"fade-readout{sfx}"] = fade_readout(lang)
        out[f"titration{sfx}"] = titration_svg(lang)
        out[f"titration-readout{sfx}"] = titration_readout(lang)
        out[f"shelf-map{sfx}"] = shelf_map_table(lang)
    return out


def main() -> int:
    found: set[str] = set()
    stale: list[Path] = []
    all_parts = parts()
    for page in pages():
        text = page.read_text()
        new = text
        for name, body in all_parts.items():
            new, hit = replace(new, name, body)
            if hit:
                found.add(name)
        if new != text:
            stale.append(page)
            if "--check" not in sys.argv:
                page.write_text(new)
                print(f"wrote {page.relative_to(ROOT)}")
    lost = [n for n in all_parts if n not in found]
    if lost:
        print(f"no page of {SHELL} has the marker gen:{', gen:'.join(lost)}")
        return 1
    if "--check" in sys.argv:
        if stale:
            print(f"{', '.join(str(p.relative_to(ROOT)) for p in stale)} not current: run chb site gen")
            return 1
        print("the computed parts of shell/ are current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
