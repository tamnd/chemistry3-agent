/* The orbitals of hydrogen from n = 1 to n = 3, exact and with the nucleus at rest. Each dot is one place of the
   electron, drawn from the square of the orbital (chbSpace.cloud); the colour is the sign of the orbital. The graph is
   r^2 R^2, the chance to find the electron at the distance r. */
chbFigure("orbital", (function () {
  var S = chbSpace, RY = 13.605693122990, DOTS = 700;
  var LIST = [], NAMES = { "0 0": "", "1 0": "z", "1 1": "x", "1 -1": "y", "2 0": "z²", "2 1": "xz", "2 -1": "yz",
    "2 2": "x²−y²", "2 -2": "xy" };
  [1, 2, 3].forEach(function (n) {
    for (var l = 0; l < n; l++) {
      (l === 0 ? [0] : l === 1 ? [0, 1, -1] : [0, 1, -1, 2, -2]).forEach(function (m) { LIST.push([n, l, m]); });
    }
  });
  var SCALE = [0, 20, 8, 4.4];       // pixels for a Bohr radius, by n
  var BAR = [0, 2, 5, 10];           // the scale bar, in Bohr radii
  var FAR = [0, 6, 16, 28];          // the end of the graph
  var made = {};

  function axes(o, t) {
    // the axes of the atom: x toward the reader, y to the right, z up
    return [["x", [0, 0, 1]], ["y", [1, 0, 0]], ["z", [0, 1, 0]]].map(function (a) {
      var p = S.place(a[1].map(function (x) { return -92 * x / o.scale; }), o, true);
      var q = S.place(a[1].map(function (x) { return 92 * x / o.scale; }), o, true);
      var w = S.place(a[1].map(function (x) { return 101 * x / o.scale; }), o, true);
      return S.line([p.x, p.y], [q.x, q.y], "tick", t.f2) + '<text class="lab it" x="' + t.f2(w.x) + '" y="' +
        t.f2(w.y + 4) + '" text-anchor="middle">' + a[0] + "</text>";
    }).join("");
  }

  function graph(n, l, t) {
    var X = 258, Y = 160, W = 124, H = 104, vi = t.lang === "vi", pts = [], top = 0, i, y = [];
    for (i = 0; i <= 140; i++) {
      var r = FAR[n] * i / 140, f = Math.pow(r * S.radial(n, l, r), 2);
      y.push(f);
      top = Math.max(top, f);
    }
    y.forEach(function (f, j) { pts.push(t.f2(X + W * j / 140) + "," + t.f2(Y - H * f / top)); });
    var out = '<line class="axis" x1="' + X + '" y1="' + Y + '" x2="' + (X + W + 6) + '" y2="' + Y + '"/>' +
      '<line class="axis" x1="' + X + '" y1="' + Y + '" x2="' + X + '" y2="' + (Y - H - 10) + '"/>' +
      '<polyline class="path" points="' + pts.join(" ") + '"/>' +
      '<text class="num" x="' + X + '" y="' + (Y - H - 16) + '">' +
      (vi ? "xác suất theo khoảng cách" : "chance at each distance") + "</text>" +
      '<text class="num" x="' + (X + W + 6) + '" y="' + (Y + 29) + '" text-anchor="end"><tspan class="it">r</tspan>' +
      ' / <tspan class="it">a</tspan>₀</text>';
    [1, 2].forEach(function (k) {
      var at = k * FAR[n] / 2, x = X + W * k / 2;
      out += '<line class="tick" x1="' + x + '" y1="' + Y + '" x2="' + x + '" y2="' + (Y + 4) + '"/>' +
        '<text class="num" x="' + x + '" y="' + (Y + 15) + '" text-anchor="middle">' + at + "</text>";
    });
    return out;
  }

  return {
    view: "0 0 400 225",
    drag: { x: "turn", y: "tilt" },
    model: function (v) {
      var q = LIST[v.k - 1], n = q[0], l = q[1];
      return { E: -RY / (n * n), mean: (3 * n * n - l * (l + 1)) / 2, spheres: n - l - 1, planes: l,
        name: n + "spd".charAt(l), say: "spd".charAt(l) };
    },
    draw: function (v, m, t) {
      var q = LIST[v.k - 1], n = q[0], l = q[1];
      var o = { turn: v.turn, tilt: v.tilt, cx: 118, cy: 112, scale: SCALE[n] };
      var dots = made[v.k] = made[v.k] || S.cloud(n, l, q[2], DOTS);
      var cloud = dots.map(function (d) {
        var p = S.place([d[1], d[2], d[0]], o, true);
        return { z: p.z, svg: '<circle class="speck ' + (d[3] > 0 ? "plus" : "minus") + '" cx="' + t.f2(p.x) + '" cy="' +
          t.f2(p.y) + '" r="1.7"/>' };
      });
      var bar = BAR[n] * SCALE[n];
      return axes(o, t) + S.paint(cloud) +
        '<text class="lab" x="10" y="20">' + m.name + '<tspan class="sub it" dy="3">' + NAMES[l + " " + q[2]] +
        "</tspan></text>" +
        '<line class="line" x1="10" y1="213" x2="' + (10 + bar) + '" y2="213"/><text class="num" x="' + (15 + bar) +
        '" y="216.5">' + BAR[n] + ' <tspan class="it">a</tspan>₀</text>' + graph(n, l, t) +
        '<circle class="speck plus" cx="178" cy="213" r="2.4"/><text class="num" x="184" y="216.5">+</text>' +
        '<circle class="speck minus" cx="202" cy="213" r="2.4"/><text class="num" x="208" y="216.5">−</text>';
    },
  };
})());
