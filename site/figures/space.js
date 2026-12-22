/* Chemistry 3.0: molecules and orbitals that turn (site/figures/ of tamnd/chemistry3-agent).
   A moving figure with `uses: space` in figure.yaml loads this file after figures.js and before its own script. It
   gives chbSpace: the view of a point in space, a molecule as balls and sticks, the best fit of two molecules, the
   orbitals of hydrogen and the orbitals of a ring by the method of Hückel. chb/orbitals.py and chb/figlib/models.py
   compute the same in Python for the still pictures, and tests/test_models.py compares the two.
   In space x goes right, y goes up and z comes toward the reader. Lengths are in angstroms for a molecule and in Bohr
   radii for an orbital. */
(function (root) {
  "use strict";

  // The colours of chb/figlib/elements.py: the ball, and the letter on it.
  var COLOURS = { H: ["#FFFFFF", "#1F2328"], C: ["#43474D", "#FFFFFF"], N: ["#0353C9", "#FFFFFF"],
    O: ["#C30503", "#FFFFFF"], F: ["#B9DF8D", "#1F2328"], P: ["#FFA621", "#1F2328"], S: ["#F9E370", "#1F2328"],
    Cl: ["#5DB77D", "#1F2328"], Br: ["#691310", "#FFFFFF"], I: ["#590674", "#FFFFFF"],
    Be: ["#CBD2DA", "#1F2328"], B: ["#D9CDA9", "#1F2328"], Si: ["#D9CDA9", "#1F2328"], As: ["#D9CDA9", "#1F2328"],
    Se: ["#E9D3E6", "#1F2328"], Xe: ["#E9D3E6", "#1F2328"] };
  var EYE = 14;                       // the distance of the eye from a molecule, for a little perspective

  function radius(symbol) { return symbol === "H" ? 0.25 : 0.36; }

  // A point after a turn about the upright axis and then a tilt toward the reader, both in degrees.
  function view(p, turn, tilt) {
    var a = turn * Math.PI / 180, b = tilt * Math.PI / 180;
    var x = p[0] * Math.cos(a) + p[2] * Math.sin(a), z = p[2] * Math.cos(a) - p[0] * Math.sin(a);
    return [x, p[1] * Math.cos(b) - z * Math.sin(b), p[1] * Math.sin(b) + z * Math.cos(b)];
  }

  // The pieces of a drawing go to the page from back to front.
  function paint(pieces) {
    return pieces.map(function (p, i) { return [p.z, i, p.svg]; })
      .sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; })
      .map(function (p) { return p[2]; }).join("");
  }

  // Where a point in space is on the page. o has the turn, the tilt, the centre cx, cy and the scale in pixels.
  function place(p, o, flat) {
    var q = view(p, o.turn, o.tilt), f = flat ? 1 : EYE / (EYE - q[2]);
    return { x: o.cx + o.scale * f * q[0], y: o.cy - o.scale * f * q[1], z: q[2], f: f };
  }

  function line(a, b, cls, f2) {
    return '<line class="' + cls + '" x1="' + f2(a[0]) + '" y1="' + f2(a[1]) + '" x2="' + f2(b[0]) + '" y2="' +
      f2(b[1]) + '"/>';
  }

  // A molecule {atoms: [[symbol, x, y, z]], bonds: [[i, j, order]]}, with atoms counted from 0, as pieces. A double
  // bond is two lines side by side on the page. ghost draws it in the accent with small balls and no letters.
  function molecule(m, o, f2) {
    var at = m.atoms.map(function (a) { return place([a[1], a[2], a[3]], o); }), out = [];
    var size = m.atoms.map(function (a) { return (o.ghost ? 0.5 : 1) * radius(a[0]); });
    m.bonds.forEach(function (b) {
      var p = m.atoms[b[0]], q = m.atoms[b[1]], d = Math.hypot(q[1] - p[1], q[2] - p[2], q[3] - p[3]);
      var ends = [size[b[0]] / d, 1 - size[b[1]] / d].map(function (s) {
        return place([1, 2, 3].map(function (k) { return p[k] + s * (q[k] - p[k]); }), o);
      });
      var dx = ends[1].x - ends[0].x, dy = ends[1].y - ends[0].y, n = Math.hypot(dx, dy) || 1, gap = 0.09 * o.scale;
      for (var k = 0; k < b[2]; k++) {
        var s = (2 * k - b[2] + 1) * gap / n;
        out.push({ z: (at[b[0]].z + at[b[1]].z) / 2, svg: line([ends[0].x - s * dy, ends[0].y + s * dx],
          [ends[1].x - s * dy, ends[1].y + s * dx], o.ghost ? "stick ghost" : "stick", f2) });
      }
    });
    m.atoms.forEach(function (a, i) {
      var c = COLOURS[a[0]], r = o.scale * at[i].f * size[i], svg;
      svg = '<circle class="atom' + (o.ghost ? " ghost" : "") + '" cx="' + f2(at[i].x) + '" cy="' + f2(at[i].y) +
        '" r="' + f2(r) + '"' + (o.ghost ? "" : ' fill="' + c[0] + '"') + "/>";
      if (!o.ghost && o.scale * size[i] >= 6.5) {        // one rule for the near and the far atoms
        svg += '<text class="symbol" x="' + f2(at[i].x) + '" y="' + f2(at[i].y + 0.36 * 1.2 * r) + '" font-size="' +
          f2(1.2 * r) + '" fill="' + c[1] + '" text-anchor="middle">' + a[0] + "</text>";
      }
      out.push({ z: at[i].z, svg: svg });
    });
    return out;
  }

  // A group of electrons at the point p in the direction of the unit vector d, as a piece: a drop with its two
  // electrons, or with one and a smaller end. The same as `lobe` of chb/figlib/domains.py.
  function lobe(p, d, o, f2, electrons) {
    var one = electrons === 1, width = one ? 0.27 : 0.36, length = 1.15;
    var at = function (s) { return place([0, 1, 2].map(function (k) { return p[k] + s * d[k]; }), o); };
    var tip = at(0.1), end = at(length - width), r = o.scale * end.f * width, path;
    var dx = tip.x - end.x, dy = tip.y - end.y, far = Math.hypot(dx, dy);
    if (far <= 1.02 * r) {                             // the drop points at the reader or away
      path = "M" + f2(end.x - r) + " " + f2(end.y) + "a" + f2(r) + " " + f2(r) + " 0 1 0 " + f2(2 * r) + " 0a" +
        f2(r) + " " + f2(r) + " 0 1 0 " + f2(-2 * r) + " 0Z";
    } else {
      var back = Math.atan2(dy, dx), half = Math.acos(r / far);
      var on = [back + half, back - half].map(function (a) {
        return f2(end.x + r * Math.cos(a)) + " " + f2(end.y + r * Math.sin(a));
      });
      path = "M" + f2(tip.x) + " " + f2(tip.y) + "L" + on[0] + "A" + f2(r) + " " + f2(r) + " 0 1 1 " + on[1] + "Z";
    }
    var across = far > 0.3 * r ? [-dy / far, dx / far] : [1, 0];
    var dots = (one ? [0] : [-1, 1]).map(function (s) {
      return '<circle class="fill-ink" cx="' + f2(end.x + 0.4 * s * r * across[0]) + '" cy="' +
        f2(end.y + 0.4 * s * r * across[1]) + '" r="' + f2(Math.max(1.2, 0.1 * r)) + '"/>';
    });
    return { z: end.z, svg: '<path class="lobe plus" d="' + path + '"/>' + dots.join("") };
  }

  // The mirror image of a molecule in the plane of the page.
  function mirror(m) {
    return { atoms: m.atoms.map(function (a) { return [a[0], a[1], a[2], -a[3]]; }), bonds: m.bonds };
  }

  // The best fit of the molecule b on the molecule a, atom on atom, by a rotation about the common centre (B. K. P.
  // Horn, J. Opt. Soc. Am. A 4, 629 (1987)): the unit quaternion is the eigenvector of the largest eigenvalue of a
  // 4 by 4 matrix, found by the Jacobi method. The atoms where keep(symbol) is false do not count.
  function fit(a, b, keep) {
    var use = a.atoms.map(function (x, i) { return i; }).filter(function (i) { return !keep || keep(a.atoms[i][0]); });
    function centre(m) {
      return [1, 2, 3].map(function (k) {
        return use.reduce(function (s, i) { return s + m.atoms[i][k]; }, 0) / use.length;
      });
    }
    var ca = centre(a), cb = centre(b), S = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], i, j;
    use.forEach(function (n) {
      for (i = 0; i < 3; i++) {
        for (j = 0; j < 3; j++) S[i][j] += (b.atoms[n][i + 1] - cb[i]) * (a.atoms[n][j + 1] - ca[j]);
      }
    });
    var N = [
      [S[0][0] + S[1][1] + S[2][2], S[1][2] - S[2][1], S[2][0] - S[0][2], S[0][1] - S[1][0]],
      [S[1][2] - S[2][1], S[0][0] - S[1][1] - S[2][2], S[0][1] + S[1][0], S[2][0] + S[0][2]],
      [S[2][0] - S[0][2], S[0][1] + S[1][0], S[1][1] - S[0][0] - S[2][2], S[1][2] + S[2][1]],
      [S[0][1] - S[1][0], S[2][0] + S[0][2], S[1][2] + S[2][1], S[2][2] - S[0][0] - S[1][1]]];
    var V = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]];
    for (var sweep = 0; sweep < 60; sweep++) {
      for (var p = 0; p < 3; p++) {
        for (var q = p + 1; q < 4; q++) {
          if (Math.abs(N[p][q]) < 1e-15) continue;
          var t = 0.5 * Math.atan2(2 * N[p][q], N[q][q] - N[p][p]), c = Math.cos(t), s = Math.sin(t), x, y, k;
          for (k = 0; k < 4; k++) { x = N[k][p]; y = N[k][q]; N[k][p] = c * x - s * y; N[k][q] = s * x + c * y; }
          for (k = 0; k < 4; k++) { x = N[p][k]; y = N[q][k]; N[p][k] = c * x - s * y; N[q][k] = s * x + c * y; }
          for (k = 0; k < 4; k++) { x = V[k][p]; y = V[k][q]; V[k][p] = c * x - s * y; V[k][q] = s * x + c * y; }
        }
      }
    }
    var best = 0;
    for (i = 1; i < 4; i++) if (N[i][i] > N[best][best]) best = i;
    var w = V[0][best], u = [V[1][best], V[2][best], V[3][best]];
    var R = [
      [1 - 2 * (u[1] * u[1] + u[2] * u[2]), 2 * (u[0] * u[1] - w * u[2]), 2 * (u[0] * u[2] + w * u[1])],
      [2 * (u[0] * u[1] + w * u[2]), 1 - 2 * (u[0] * u[0] + u[2] * u[2]), 2 * (u[1] * u[2] - w * u[0])],
      [2 * (u[0] * u[2] - w * u[1]), 2 * (u[1] * u[2] + w * u[0]), 1 - 2 * (u[0] * u[0] + u[1] * u[1])]];
    var atoms = b.atoms.map(function (z) {
      var d = [z[1] - cb[0], z[2] - cb[1], z[3] - cb[2]];
      return [z[0]].concat(R.map(function (r, k) { return ca[k] + r[0] * d[0] + r[1] * d[1] + r[2] * d[2]; }));
    });
    var sum = use.reduce(function (acc, n) {
      return acc + [1, 2, 3].reduce(function (v, k) { return v + Math.pow(atoms[n][k] - a.atoms[n][k], 2); }, 0);
    }, 0);
    return { molecule: { atoms: atoms, bonds: b.bonds }, misfit: Math.sqrt(sum / use.length) };
  }

  // -------------------------------------------------------------------------------------------- hydrogen
  function factorial(n) { return n < 2 ? 1 : n * factorial(n - 1); }

  // The radial function R(n, l) of hydrogen at r, in Bohr radii, with the Laguerre polynomial by its recurrence.
  function radial(n, l, r) {
    var x = 2 * r / n, a = 2 * l + 1, k = n - l - 1, p = 1, last = 0, next;
    for (var i = 0; i < k; i++) {
      next = ((2 * i + 1 + a - x) * p - (i + a) * last) / (i + 1);
      last = p;
      p = next;
    }
    return Math.sqrt(Math.pow(2 / n, 3) * factorial(k) / (2 * n * factorial(n + l))) * Math.exp(-x / 2) *
      Math.pow(x, l) * p;
  }

  // The real angular functions on the unit sphere, by l and m, in the axes x, y, z of the atom.
  var ANGULAR = {
    "0 0": function () { return Math.sqrt(1 / (4 * Math.PI)); },
    "1 0": function (x, y, z) { return Math.sqrt(3 / (4 * Math.PI)) * z; },
    "1 1": function (x) { return Math.sqrt(3 / (4 * Math.PI)) * x; },
    "1 -1": function (x, y) { return Math.sqrt(3 / (4 * Math.PI)) * y; },
    "2 0": function (x, y, z) { return Math.sqrt(5 / (16 * Math.PI)) * (3 * z * z - 1); },
    "2 1": function (x, y, z) { return Math.sqrt(15 / (4 * Math.PI)) * x * z; },
    "2 -1": function (x, y, z) { return Math.sqrt(15 / (4 * Math.PI)) * y * z; },
    "2 2": function (x, y) { return Math.sqrt(15 / (16 * Math.PI)) * (x * x - y * y); },
    "2 -2": function (x, y) { return Math.sqrt(15 / (4 * Math.PI)) * x * y; },
  };

  // The radius that holds almost all of the electron: past it the grid of the cloud stops.
  function reach(n) { return 4 * n * n + 8 * n; }

  // Places of the electron, drawn from the square of the function with a fixed seed: [x, y, z, sign] each. The
  // distance comes from the sum of r^2 R^2 on a grid, and the direction is kept with a chance that follows the square
  // of the angular function.
  function cloud(n, l, m, count, seed) {
    var grid = 2000, h = reach(n) / grid, sum = [0], i, f, g = 0, u = seed || 2148, A = ANGULAR[l + " " + m], out = [];
    function next() { u = u * 16807 % 2147483647; return u / 2147483647; }
    for (i = 1; i <= grid; i++) {
      f = Math.pow(i * h * radial(n, l, i * h), 2);
      sum.push(sum[i - 1] + (f + g) / 2);
      g = f;
    }
    while (out.length < count) {
      var want = next() * sum[grid], lo = 0, hi = grid, mid;
      while (hi - lo > 1) {
        mid = (lo + hi) >> 1;
        if (sum[mid] < want) lo = mid;
        else hi = mid;
      }
      var r = h * (lo + (want - sum[lo]) / (sum[hi] - sum[lo])), z, x, y, s, phi, a;
      do {
        z = 2 * next() - 1;
        phi = 2 * Math.PI * next();
        s = Math.sqrt(1 - z * z);
        x = s * Math.cos(phi);
        y = s * Math.sin(phi);
        a = A(x, y, z);
      } while (next() * (2 * l + 1) / (4 * Math.PI) > a * a);
      out.push([r * x, r * y, r * z, a * radial(n, l, r) < 0 ? -1 : 1]);
    }
    return out;
  }

  // -------------------------------------------------------------------------------------------- a ring by Hückel
  // The pi orbitals of a ring of n atoms with one electron and one p orbital each, from the lowest: x of the energy
  // alpha + x beta, the electrons, and the coefficient of each atom.
  function ring(n) {
    var out = [];
    for (var k = 0; k <= n / 2; k++) {
      [Math.cos, Math.sin].forEach(function (f, odd) {
        if (odd && (k === 0 || 2 * k === n)) return;
        var c = [], s = 0, j;
        for (j = 0; j < n; j++) c.push(f(2 * Math.PI * j * k / n));
        c.forEach(function (x) { s += x * x; });
        out.push({ x: 2 * Math.cos(2 * Math.PI * k / n), nodes: k,
          c: c.map(function (x) { return Math.abs(x) < 1e-12 ? 0 : x / Math.sqrt(s); }) });
      });
    }
    return out;
  }

  root.chbSpace = { COLOURS: COLOURS, view: view, place: place, paint: paint, line: line, molecule: molecule,
    lobe: lobe, mirror: mirror, fit: fit, radial: radial, ANGULAR: ANGULAR, cloud: cloud, reach: reach, ring: ring };
  if (typeof module === "object" && module.exports) module.exports = root.chbSpace;
})(typeof window !== "undefined" ? window : globalThis);
