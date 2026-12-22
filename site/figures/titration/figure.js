/* The titration of 25.0 mL of acetic acid, 0.100 mol/L, with sodium hydroxide, 0.100 mol/L. The pH at each volume V
   solves the balance of the charges, [H+] + [Na+] = [OH-] + [A-] with [A-] = C Ka / (Ka + [H+]), by bisection. The
   band is the range of phenolphthalein, pH 8.2 to 10. titration_svg and titration_ph in site/gen.py draw and compute
   the same; tests/test_interactive.py compares them. */
chbFigure("titration", (function () {
  var VA = 25, C = 0.1, KA = Math.pow(10, -4.76), KW = 1e-14, LOW = 8.2, HIGH = 10;
  var X0 = 36, Y0 = 182, SX = 6.6, SY = 11, W = 320, H = 218;

  function pH(v) {
    var ca = C * VA / (VA + v), cb = C * v / (VA + v), lo = 0, hi = 14;
    for (var i = 0; i < 60; i++) {
      var p = (lo + hi) / 2, h = Math.pow(10, -p);
      if (h + cb - KW / h - ca * KA / (KA + h) > 0) lo = p;
      else hi = p;
    }
    return (lo + hi) / 2;
  }

  // The curve, with more points near the equivalence point, where it is steep.
  function curve(f2) {
    var pts = [];
    for (var n = 0; n <= 4000; n += n >= 2400 && n < 2600 ? 4 : 25) {
      pts.push(f2(X0 + n / 100 * SX) + "," + f2(Y0 - pH(n / 100) * SY));
    }
    return pts.join(" ");
  }

  function frame(t) {
    var f2 = t.f2, out = [
      '<rect class="band" x="' + X0 + '" y="' + f2(Y0 - HIGH * SY) + '" width="' + f2(40 * SX) + '" height="' +
        f2((Y0 - LOW * SY) - (Y0 - HIGH * SY)) + '"/>',
      '<line class="axis" x1="' + X0 + '" y1="' + Y0 + '" x2="' + f2(X0 + 40 * SX + 6) + '" y2="' + Y0 + '"/>',
      '<line class="axis" x1="' + X0 + '" y1="' + Y0 + '" x2="' + X0 + '" y2="' + (Y0 - 14 * SY - 6) + '"/>',
    ];
    [0, 10, 20, 30, 40].forEach(function (ml) {
      var x = f2(X0 + ml * SX);
      out.push('<line class="tick" x1="' + x + '" y1="' + Y0 + '" x2="' + x + '" y2="' + (Y0 + 4) + '"/>');
      out.push('<text class="num" x="' + x + '" y="' + (Y0 + 16) + '" text-anchor="middle">' + ml + "</text>");
    });
    [2, 4, 6, 8, 10, 12, 14].forEach(function (p) {
      var y = Y0 - p * SY;
      out.push('<line class="tick" x1="' + (X0 - 4) + '" y1="' + y + '" x2="' + X0 + '" y2="' + y + '"/>');
      out.push('<text class="num" x="' + (X0 - 7) + '" y="' + (y + 4) + '" text-anchor="end">' + p + "</text>");
    });
    out.push('<text class="num" x="' + f2(X0 + 40 * SX + 6) + '" y="' + (Y0 + 31) + '" text-anchor="end">' +
      (t.lang === "vi" ? "thể tích base đã thêm (mL)" : "base added (mL)") + "</text>");
    out.push('<text class="num" x="' + (X0 + 7) + '" y="' + (Y0 - 14 * SY + 2) + '" text-anchor="start">pH</text>');
    out.push('<polyline class="path" points="' + curve(f2) + '"/>');
    return out.join("");
  }

  return {
    view: "0 0 " + W + " " + H,
    model: function (v) {
      return { V: v.V, pH: pH(v.V),
        say: v.V === 0 ? "acid" : v.V === VA / 2 ? "half" : v.V < VA ? "buffer" : v.V === VA ? "end" : "base" };
    },
    draw: function (v, m, t) {
      var x = t.f2(X0 + m.V * SX), y = t.f2(Y0 - m.pH * SY);
      var pink = Math.min(1, Math.max(0, (m.pH - LOW) / (HIGH - LOW)));
      return frame(t) +
        '<polyline class="ref" points="' + X0 + "," + y + " " + x + "," + y + " " + x + "," + Y0 + '"/>' +
        '<circle class="dot" cx="' + x + '" cy="' + y + '" r="3.8"/>' +
        '<path class="pink" d="M255,144 L279,144 L290,170 Q291,174 287,174 L247,174 Q243,174 244,170 Z" ' +
        'fill-opacity="' + t.f2(0.8 * pink) + '"/>' +
        '<line class="level" x1="255" y1="144" x2="279" y2="144"/>' +
        '<path class="glass" d="M259,114 L275,114 M261,114 L261,130 L244,170 Q243,174 247,174 L287,174 ' +
        'Q291,174 290,170 L273,130 L273,114"/>';
    },
  };
})());
