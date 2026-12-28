/* Chemistry 3.0: the runtime of the moving figures (site/figures/ of tamnd/chemistry3-agent).
   Each moving figure is a folder with figure.yaml (the inputs, the readout and the words) and figure.js, which
   calls chbFigure(name, {view, model, draw}). chb writes the controls and the readout into the page from
   figure.yaml, and the page loads this file and the figure.js of each of its moving figures. This file joins them:
   it reads the inputs, calls model and draw, writes the readout and shows the controls. With JavaScript off, the
   page shows the still picture of the figure, as the PDF does. In Node, require() gives the figures and their
   models to the tests of chb.
   A figure with data-sim="<code>" (sim: in figure.yaml) runs the WebAssembly bundle of a volume (chb/wasm.py). It
   starts when it comes near the screen: this file loads wasm_exec.js and the bundle named in the meta tags
   chb-wasm-exec and chb-wasm-<code>, and the bundle calls chbSimReady(code) when its chbSim objects are ready. When
   the bundle does not load, the figure keeps the still picture. */
(function (root) {
  "use strict";

  var figures = {};
  var ready = false;

  // A number with a fixed count of decimals and the decimal mark of the page; null is the infinite value. A negative
  // number has the true minus sign (U+2212), not the hyphen, and a number that rounds to zero has no sign.
  function num(x, digits, comma) {
    if (x === null || x === undefined) return "∞";
    var s = Number(x).toFixed(digits);
    if (s.charAt(0) === "-") s = /[1-9]/.test(s) ? "\u2212" + s.slice(1) : s.slice(1);
    return comma ? s.replace(".", ",") : s;
  }

  // A number of the readout or of a sentence below the figure, with a mark between the groups of three from 10,000 on, as
  // in the books: a comma in English, a narrow space in Vietnamese. The labels in a drawing keep num(), which a figure
  // may group by itself.
  function say(x, digits, comma) {
    return num(x, digits, comma).replace(/^(\u2212?)(\d{5,})/, function (all, sign, n) {
      return sign + n.replace(/\B(?=(\d{3})+$)/g, comma ? "\u202f" : ",");
    });
  }

  // A coordinate of the SVG, with two decimals.
  function f2(x) { return Number(x).toFixed(2); }

  // A text of figure.yaml with {key} for the values of the model `m`, or of the inputs `v` when the model has no such key.
  function fill(text, m, v, digits, comma) {
    return text.replace(/\{([A-Za-z_][A-Za-z0-9_]*)\}/g, function (all, key) {
      if (!(key in m) && !(key in v)) return all;
      var x = key in m ? m[key] : v[key];
      if (typeof x !== "number") return String(x);
      return say(x, key in digits ? digits[key] : Number.isInteger(x) ? 0 : 2, comma);
    });
  }

  // A sentence as HTML: the marks <i>, <em>, <b>, <var>, <sub> and <sup> are marks, and all else is text.
  function rich(text) {
    return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/&lt;(\/?(?:i|em|b|var|sub|sup))&gt;/g, "<$1>");
  }

  // The picture that the figure draws in: a new SVG in place of the still picture.
  function stage(fig, name, spec) {
    var still = fig.querySelector("svg.fig-img, svg.fig-svg, img[data-fig]");
    var title = fig.getAttribute("data-alt") || "";   // a figure with no still picture (a simulation) has data-alt
    if (still) {
      var t = still.querySelector("title");
      title = still.getAttribute("alt") || (t ? t.textContent : "");
    }
    var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "fig-svg fig-live-svg fig-" + name);
    svg.setAttribute("viewBox", spec.view);
    svg.setAttribute("role", "img");
    if (title) svg.setAttribute("aria-label", title);
    if (still) still.parentNode.replaceChild(svg, still);
    else fig.insertBefore(svg, fig.firstChild);
    return svg;
  }

  // A picture that turns (drag: {x: key, y: key} of the figure) also follows the pointer: half a degree of the slider
  // for each pixel. A finger that moves up or down still scrolls the page. The sliders do the same with the keyboard.
  function drag(svg, inputs, keys, render) {
    var last = null, held = {};
    svg.classList.add("fig-drag");
    function move(key, by) {
      inputs.forEach(function (input) {
        if (!by || input.getAttribute("data-key") !== key) return;
        var low = Number(input.min), high = Number(input.max), x = held[key] + by / 2;
        // a full circle goes round, and a shorter range stops at its ends
        if (high - low === 360) x = low + ((x - low) % 360 + 360) % 360;
        held[key] = Math.min(high, Math.max(low, x));
        input.value = held[key];
      });
    }
    svg.addEventListener("pointerdown", function (e) {
      if (e.button) return;
      last = [e.clientX, e.clientY];
      inputs.forEach(function (input) { held[input.getAttribute("data-key")] = Number(input.value); });
      svg.setPointerCapture(e.pointerId);
    });
    svg.addEventListener("pointermove", function (e) {
      if (!last) return;
      move(keys.x, e.clientX - last[0]);
      if (e.pointerType !== "touch") move(keys.y, e.clientY - last[1]);
      last = [e.clientX, e.clientY];
      render();
    });
    ["pointerup", "pointercancel"].forEach(function (name) {
      svg.addEventListener(name, function () { last = null; });
    });
  }

  function start(fig) {
    var name = fig.getAttribute("data-figure");
    var spec = figures[name];
    if (!spec || fig.getAttribute("data-live") || !fig.querySelector(".fig-controls")) return;
    fig.setAttribute("data-live", "1");
    var host = fig.closest("[lang]") || document.documentElement;
    var lang = host.getAttribute("lang") || "en";
    var comma = lang === "vi";
    var inputs = Array.prototype.slice.call(fig.querySelectorAll(".fig-controls input[data-key]"));
    var readout = fig.querySelector(".readout");
    var cells = readout ? Array.prototype.slice.call(readout.querySelectorAll(".ro-v[data-key]")) : [];
    var say = readout ? readout.querySelector(".ro-say") : null;
    var digits = {};
    cells.forEach(function (c) { digits[c.getAttribute("data-key")] = Number(c.getAttribute("data-digits") || 0); });
    var first = inputs.map(function (input) { return input.value; });
    var svg = stage(fig, name, spec);
    var tools = { num: function (x, d) { return num(x, d, comma); }, f2: f2, lang: lang };

    function render() {
      var v = {};
      inputs.forEach(function (input) { v[input.getAttribute("data-key")] = Number(input.value); });
      var m = spec.model(v);
      svg.innerHTML = spec.draw(v, m, tools);
      cells.forEach(function (c) {
        var key = c.getAttribute("data-key");
        c.textContent = say(m[key], digits[key], comma);
      });
      if (say) {
        var text = m.say ? say.getAttribute("data-say-" + m.say) : null;
        say.innerHTML = text ? rich(fill(text, m, v, digits, comma)) : "";
      }
      var said = readout ? readout.textContent.replace(/\s+/g, " ").trim() : "";
      inputs.forEach(function (input) { input.setAttribute("aria-valuetext", said || input.value); });
    }

    inputs.forEach(function (input) { input.addEventListener("input", render); });
    if (spec.drag) drag(svg, inputs, spec.drag, render);
    var reset = fig.querySelector(".fig-reset");
    if (reset) {
      reset.addEventListener("click", function () {
        inputs.forEach(function (input, i) { input.value = first[i]; });
        render();
      });
    }
    fig.querySelectorAll(".fig-controls, .fig-help, .readout").forEach(function (el) { el.hidden = false; });
    fig.classList.add("live");
    render();
  }

  // The bundles of the simulations, by code: a promise each, made when a figure first needs it.
  var bundles = {};
  var waiting = {};       // the resolve function of each bundle that has not yet called chbSimReady
  var exec = null;        // the promise of wasm_exec.js
  var watch = null;       // the IntersectionObserver of the figures with a bundle
  var held = typeof Map === "function" ? new Map() : null;   // the figures of each element that watch watches

  function meta(name) {
    var m = document.querySelector('meta[name="chb-wasm-' + name + '"]');
    return m ? m.getAttribute("content") : null;
  }

  function script(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = src;
      s.onload = resolve;
      s.onerror = function () { reject(new Error(src + " does not load")); };
      document.head.appendChild(s);
    });
  }

  function bundle(code) {
    if (bundles[code]) return bundles[code];
    var url = meta(code);
    var js = meta("exec");
    if (!url || !js || typeof WebAssembly !== "object" || typeof fetch !== "function") {
      bundles[code] = Promise.reject(new Error("no bundle " + code));
      return bundles[code];
    }
    exec = exec || script(js);
    bundles[code] = exec.then(function () {
      return new Promise(function (resolve, reject) {
        waiting[code] = resolve;
        var go = new root.Go();
        fetch(url).then(function (r) {
          if (!r.ok) throw new Error(url + ": " + r.status);
          return r.arrayBuffer();
        }).then(function (b) {
          return WebAssembly.instantiate(b, go.importObject);
        }).then(function (r) {
          go.run(r.instance).then(function () { reject(new Error("the bundle " + code + " stops")); }, reject);
        }).catch(reject);
      });
    });
    return bundles[code];
  }

  function load(fig) {
    bundle(fig.getAttribute("data-sim")).then(function () { start(fig); }, function () { /* the still picture */ });
  }

  // A figure with a bundle starts when it comes within 300px of the screen, or at once with no IntersectionObserver.
  // The figure of a simulation is hidden until it starts (figures.css), so the box around it is watched.
  function later(fig) {
    if (!fig.getAttribute("data-sim")) return start(fig);
    if (typeof IntersectionObserver !== "function" || typeof Map !== "function") return load(fig);
    var target = fig.offsetParent === null && fig.parentNode ? fig.parentNode : fig;
    watch = watch || new IntersectionObserver(function (seen) {
      seen.forEach(function (e) {
        if (!e.isIntersecting) return;
        watch.unobserve(e.target);
        (held.get(e.target) || []).forEach(load);
        held.delete(e.target);
      });
    }, { rootMargin: "300px" });
    var figs = held.get(target) || [];
    if (figs.indexOf(fig) < 0) figs.push(fig);
    held.set(target, figs);
    watch.observe(target);
  }

  function startAll(name) {
    var sel = name ? 'figure[data-figure="' + name + '"]' : "figure[data-figure]";
    document.querySelectorAll(sel).forEach(later);
  }

  function chbFigure(name, spec) {
    figures[name] = spec;
    if (ready) startAll(name);
  }

  root.chbFigure = chbFigure;
  if (typeof module === "object" && module.exports) {
    module.exports = { figures: figures, num: num, f2: f2, fill: fill, rich: rich };
    return;
  }
  root.chbSimReady = function (code) {
    if (waiting[code]) waiting[code]();
    delete waiting[code];
  };
  // The script of each figure runs after this one (defer keeps the order), so the figures start when the page is
  // ready; a figure script that comes later starts its own figures.
  function init() {
    if (ready) return;
    ready = true;
    startAll();
  }
  if (document.readyState === "complete") init();
  else {
    document.addEventListener("DOMContentLoaded", init);
    window.addEventListener("load", init);
  }
})(typeof window !== "undefined" ? window : globalThis);
