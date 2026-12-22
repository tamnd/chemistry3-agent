/* Benzene in space with one of its six pi orbitals. The places are the experimental geometry of the NIST CCCBDB,
   r(CC) 1.397 and r(CH) 1.084 angstroms with angles of 120 degrees (reference 1966Herzberg). The orbitals come from
   the method of Hückel (chbSpace.ring): the radius of the balls above and below an atom follows its coefficient, and
   the colour is the sign. The balls are signs of the size and not the true shape of the orbital. */
chbFigure("benzene", (function () {
  var S = chbSpace, CC = 1.397, CH = 1.084, LOBE = 0.95;
  var RING = S.ring(6);
  var BENZENE = (function () {
    var atoms = [], bonds = [], k, a;
    for (k = 0; k < 12; k++) {
      a = (-30 + 60 * k) * Math.PI / 180;
      var r = k < 6 ? CC : CC + CH;
      atoms.push([k < 6 ? "C" : "H", r * Math.cos(a), 0, -r * Math.sin(a)]);
    }
    for (k = 0; k < 6; k++) bonds.push([k, (k + 1) % 6, 1], [k, k + 6, 1]);
    return { atoms: atoms, bonds: bonds };
  })();

  // The energies on the right, with the orbital of the slider marked. Energy goes up.
  function levels(k, t) {
    var f2 = t.f2, out = [];
    out.push('<line class="axis" x1="300" y1="186" x2="300" y2="18"/><path class="vel" d="M297,20 L303,20 L300,13 Z"/>');
    out.push('<text class="lab it" x="292" y="22" text-anchor="end">E</text>');
    out.push('<line class="ref" x1="300" y1="100" x2="372" y2="100"/><text class="num it" x="376" y="103.5">α</text>');
    RING.forEach(function (o, i) {
      var y = 100 + 34 * o.x, two = o.nodes === 1 || o.nodes === 2;
      var x = 336 + (two ? (i % 2 ? -17 : 17) : 0);
      out.push('<line class="' + (i === k - 1 ? "path" : "line") + '" x1="' + (x - 13) + '" y1="' + f2(y) + '" x2="' +
        (x + 13) + '" y2="' + f2(y) + '"/>');
      if (i < 3) {
        [-4, 4].forEach(function (d) {
          out.push('<path class="line" d="M' + (x + d) + "," + f2(y + d * 1.75) + " v" + -d * 3.5 + " m-2.5," +
            (d > 0 ? 4 : -4) + " l2.5," + (d > 0 ? -4 : 4) + " l2.5," + (d > 0 ? 4 : -4) + '"/>');
        });
      }
    });
    return out.join("");
  }

  return {
    view: "0 0 390 210",
    drag: { x: "turn", y: "tilt" },
    model: function (v) {
      var o = RING[v.k - 1];
      return { x: Math.round(o.x), electrons: v.k <= 3 ? 2 : 0, nodes: o.nodes,
        say: ["all", "pair", "empty", "top"][o.nodes] };
    },
    draw: function (v, m, t) {
      var o = { turn: v.turn, tilt: v.tilt, cx: 140, cy: 105, scale: 35 }, out = S.molecule(BENZENE, o, t.f2);
      RING[v.k - 1].c.forEach(function (c, i) {
        var a = BENZENE.atoms[i], r = LOBE * Math.sqrt(3) * Math.abs(c);
        if (!c) return;
        [1, -1].forEach(function (side) {
          var p = S.place([a[1], side * (r + 0.1), a[3]], o);
          out.push({ z: p.z, svg: '<circle class="lobe ' + (side * c > 0 ? "plus" : "minus") + '" cx="' + t.f2(p.x) +
            '" cy="' + t.f2(p.y) + '" r="' + t.f2(r * o.scale * p.f) + '"/>' });
        });
      });
      return S.paint(out) + levels(v.k, t);
    },
  };
})());
