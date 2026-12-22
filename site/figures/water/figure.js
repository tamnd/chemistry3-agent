/* Water in space. The places are the experimental geometry of the NIST CCCBDB, r(OH) 0.958 angstroms and the angle
   104.4776 degrees (reference 1979Hoy/Bun); the record is docs/figures/examples/structures/water.yaml. */
chbFigure("water", (function () {
  var S = chbSpace;
  var WATER = { atoms: [["O", 0, 0.1173, 0], ["H", -0.7572, -0.4692, 0], ["H", 0.7572, -0.4692, 0]],
    bonds: [[0, 1, 1], [0, 2, 1]] };

  // The angle at a between b and c, in degrees, from the first n coordinates.
  function angle(a, b, c, n) {
    var dot = 0, bb = 0, cc = 0;
    for (var k = 0; k < n; k++) {
      dot += (b[k] - a[k]) * (c[k] - a[k]);
      bb += (b[k] - a[k]) * (b[k] - a[k]);
      cc += (c[k] - a[k]) * (c[k] - a[k]);
    }
    return Math.acos(Math.max(-1, Math.min(1, dot / Math.sqrt(bb * cc)))) * 180 / Math.PI;
  }

  return {
    view: "0 0 320 200",
    drag: { x: "turn", y: "tilt" },
    model: function (v) {
      var p = WATER.atoms.map(function (a) { return a.slice(1); });
      var q = p.map(function (x) { return S.view(x, v.turn, v.tilt); });
      // the share of the plane of the molecule that the page shows
      var facing = Math.abs(Math.cos(v.turn * Math.PI / 180) * Math.cos(v.tilt * Math.PI / 180));
      var edge = Math.abs(Math.cos(v.turn * Math.PI / 180)) < 1e-9 || Math.abs(Math.cos(v.tilt * Math.PI / 180)) < 1e-9;
      return { angle: angle(p[0], p[1], p[2], 3), seen: angle(q[0], q[1], q[2], 2),
        length: Math.hypot(p[1][0] - p[0][0], p[1][1] - p[0][1], p[1][2] - p[0][2]),
        say: edge ? "edge" : facing > 1 - 1e-9 ? "flat" : "turned" };
    },
    draw: function (v, m, t) {
      return S.paint(S.molecule(WATER, { turn: v.turn, tilt: v.tilt, cx: 160, cy: 92, scale: 100 }, t.f2));
    },
  };
})());
