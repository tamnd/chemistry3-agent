/* The two hands of carvone in space. The places are those of docs/figures/examples/structures/carvone-r.yaml: the
   conformer of least energy of 20 by ETKDGv3 and MMFF94 of RDKit, a model and not a measurement. The (S) molecule is
   its mirror image. chbSpace.fit turns one onto the other for the smallest distances of the C and O atoms. */
chbFigure("carvone", (function () {
  var S = chbSpace;
  var R = { atoms: [
    ["C", 3.423, -0.694, -0.081], ["C", 1.944, -0.515, 0.05], ["C", 1.085, -1.515, 0.307], ["C", -0.406,
    -1.358, 0.394], ["C", -0.909, -0.056, -0.259], ["C", -0.046, 1.12, 0.216], ["C", 1.417, 0.877, -0.089],
    ["O", 2.174, 1.802, -0.376], ["C", -2.415, 0.116, -0.054], ["C", -3.291, -0.811, -0.86], ["C", -2.977,
    1.034, 0.752], ["H", 3.72, -1.739, 0.061], ["H", 3.951, -0.095, 0.669], ["H", 3.761, -0.386, -1.076],
    ["H", 1.467, -2.524, 0.449], ["H", -0.865, -2.219, -0.106], ["H", -0.702, -1.406, 1.45], ["H", -0.747,
    -0.142, -1.345], ["H", -0.351, 2.038, -0.301], ["H", -0.132, 1.284, 1.296], ["H", -3.144, -1.85, -0.551],
    ["H", -3.055, -0.726, -1.926], ["H", -4.355, -0.581, -0.741], ["H", -2.397, 1.732, 1.346], ["H", -4.057,
    1.118, 0.846]
  ], bonds: [
    [0, 1, 1], [1, 2, 2], [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 6, 1], [6, 1, 1], [6, 7, 2], [4, 8, 1], [8, 9,
    1], [8, 10, 2], [0, 11, 1], [0, 12, 1], [0, 13, 1], [2, 14, 1], [3, 15, 1], [3, 16, 1], [4, 17, 1], [5,
    18, 1], [5, 19, 1], [9, 20, 1], [9, 21, 1], [9, 22, 1], [10, 23, 1], [10, 24, 1]
  ] };
  // The mirror stands between the two, so x changes its sign.
  var L = { atoms: R.atoms.map(function (a) { return [a[0], -a[1], a[2], a[3]]; }), bonds: R.bonds };
  var FIT = S.fit(R, L, function (symbol) { return symbol !== "H"; });

  function heavy(m) {
    return { atoms: m.atoms.filter(function (a) { return a[0] !== "H"; }),
      bonds: m.bonds.filter(function (b) { return m.atoms[b[0]][0] !== "H" && m.atoms[b[1]][0] !== "H"; }) };
  }

  function name(x, letter) {
    return '<text class="lab" x="' + x + '" y="202" text-anchor="middle">(<tspan class="it">' + letter +
      "</tspan>)-carvone</text>";
  }

  return {
    view: "0 0 420 210",
    drag: { x: "turn", y: "tilt" },
    model: function (v) { return { misfit: FIT.misfit, say: v.show ? "fit" : "mirror" }; },
    draw: function (v, m, t) {
      var o = { turn: v.turn, tilt: v.tilt, cx: 210, cy: 98, scale: 19 };
      if (v.show) {
        o = Object.assign(o, { cy: 105, scale: 26 });
        return S.paint(S.molecule(heavy(R), o, t.f2).concat(
          S.molecule(heavy(FIT.molecule), Object.assign({ ghost: true }, o), t.f2)));
      }
      return '<line class="ref" x1="210" y1="10" x2="210" y2="190"/>' +
        S.paint(S.molecule(R, Object.assign({}, o, { cx: 105 }), t.f2)) +
        S.paint(S.molecule(L, Object.assign({}, o, { cx: 315, turn: -v.turn }), t.f2)) +
        name(105, "R") + name(315, "S");
    },
  };
})());
