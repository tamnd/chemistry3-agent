/* A violet dye that loses its colour in an excess of base, in three views: the beaker, 100 particles and the curve.
   The concentration is c / c0 = 2^(-t / T) with the half-life T. Each particle has its own lifetime, -T log2(u),
   with u from a small random generator with a fixed seed, so the count of the particles follows the curve and is
   never exactly on it. fade_svg and fade_state in site/gen.py draw and compute the same; tests/test_interactive.py
   compares them. */
chbFigure("fade", (function () {
  var W = 360, H = 186, N = 100, SEED = 2148;
  var BX = 112, BY = 36, BW = 92, BH = 116;    // the box of the particles
  var X0 = 240, Y0 = 152, SX = 21, SY = 100;   // the origin of the graph, pixels for a half-life and for c = c0

  var parts = (function () {
    var x = SEED, u = [], out = [], i;
    for (i = 0; i < 3 * N; i++) {
      x = x * 16807 % 2147483647;
      u.push(x / 2147483647);
    }
    for (i = 0; i < N; i++) {
      out.push({
        x: BX + BW * (i % 10 + 0.5 + 0.44 * (u[3 * i] - 0.5)) / 10,
        y: BY + BH * (Math.floor(i / 10) + 0.5 + 0.56 * (u[3 * i + 1] - 0.5)) / 10,
        life: -Math.log2(u[3 * i + 2]),
      });
    }
    return out;
  })();
  var lives = parts.map(function (p) { return p.life; }).sort(function (a, b) { return a - b; });

  function frame(t) {
    var vi = t.lang === "vi", out = [];
    [[51, vi ? "điều ta thấy" : "what you see"], [158, vi ? "điều các hạt làm" : "what the particles do"],
      [294, vi ? "điều ta viết" : "what we write"]].forEach(function (w) {
      out.push('<text class="lab" x="' + w[0] + '" y="18" text-anchor="middle">' + w[1] + "</text>");
    });
    out.push('<rect class="box" x="' + BX + '" y="' + BY + '" width="' + BW + '" height="' + BH + '" rx="3"/>');
    out.push('<line class="axis" x1="' + X0 + '" y1="' + Y0 + '" x2="' + (X0 + 5 * SX + 6) + '" y2="' + Y0 + '"/>');
    out.push('<line class="axis" x1="' + X0 + '" y1="' + Y0 + '" x2="' + X0 + '" y2="' + (Y0 - SY - 10) + '"/>');
    [1, 2, 3, 4, 5].forEach(function (i) {
      var x = X0 + i * SX;
      out.push('<line class="tick" x1="' + x + '" y1="' + Y0 + '" x2="' + x + '" y2="' + (Y0 + 4) + '"/>');
      out.push('<text class="num" x="' + x + '" y="' + (Y0 + 15) + '" text-anchor="middle">' + i + "</text>");
    });
    [50, 100].forEach(function (pct) {
      var y = Y0 - pct;
      out.push('<line class="tick" x1="' + (X0 - 4) + '" y1="' + y + '" x2="' + X0 + '" y2="' + y + '"/>');
      out.push('<text class="num" x="' + (X0 - 6) + '" y="' + (y + 4) + '" text-anchor="end">' + pct + "%</text>");
    });
    out.push('<text class="num" x="' + (X0 + 5 * SX + 6) + '" y="' + (Y0 + 28) + '" text-anchor="end">' +
      (vi ? "chu kỳ bán huỷ" : "half-lives") + "</text>");
    out.push('<polyline class="ref" points="' + X0 + "," + (Y0 - 50) + " " + (X0 + SX) + "," + (Y0 - 50) + " " +
      (X0 + SX) + "," + Y0 + '"/>');
    var pts = [];
    for (var i = 0; i <= 50; i++) pts.push(t.f2(X0 + i / 10 * SX) + "," + t.f2(Y0 - SY * Math.pow(2, -i / 10)));
    out.push('<polyline class="path" points="' + pts.join(" ") + '"/>');
    return out.join("");
  }

  // The count of the particles until the time h, as a staircase.
  function steps(h, f2) {
    var n = N, pts = [f2(X0) + "," + f2(Y0 - SY)];
    for (var i = 0; i < lives.length && lives[i] <= h; i++) {
      var x = f2(X0 + lives[i] * SX);
      n -= 1;
      pts.push(x + "," + f2(Y0 - SY * (n + 1) / N), x + "," + f2(Y0 - SY * n / N));
    }
    pts.push(f2(X0 + h * SX) + "," + f2(Y0 - SY * n / N));
    return pts.join(" ");
  }

  return {
    view: "0 0 " + W + " " + H,
    model: function (v) {
      var h = v.t10 / 10;
      return { t: h, pct: 100 * Math.pow(2, -h), n: lives.filter(function (x) { return x > h; }).length,
        d: Math.round(Math.pow(2, h)),
        say: v.t10 === 0 ? "start" : v.t10 === 10 ? "one" : v.t10 % 10 === 0 ? "whole" : "between" };
    },
    draw: function (v, m, t) {
      var out = [frame(t)];
      out.push('<rect class="dye" x="17" y="66" width="68" height="85" rx="5" fill-opacity="' +
        t.f2(0.9 * m.pct / 100) + '"/>');
      parts.forEach(function (p) {
        out.push('<circle class="' + (p.life > m.t ? "dye" : "gone") + '" cx="' + t.f2(p.x) + '" cy="' + t.f2(p.y) +
          '" r="3.2"/>');
      });
      out.push('<polyline class="steps" points="' + steps(m.t, t.f2) + '"/>');
      out.push('<circle class="dot" cx="' + t.f2(X0 + m.t * SX) + '" cy="' + t.f2(Y0 - SY * m.pct / 100) +
        '" r="3.4"/>');
      out.push('<line class="level" x1="16" y1="66" x2="86" y2="66"/>');
      out.push('<path class="glass" d="M12,36 Q16,37 16,42 L16,145 Q16,152 23,152 L79,152 Q86,152 86,145 L86,36"/>');
      return out.join("");
    },
  };
})());
