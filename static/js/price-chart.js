/* P04 — Historique des prix d'un produit : courbe SVG en escalier, sans bibliothèque externe.
   Un prix reste en vigueur jusqu'à sa mise à jour suivante ; la dernière valeur est prolongée
   jusqu'à aujourd'hui. Repère vertical + info-bulle (prix en vigueur à la date survolée),
   clavier : ← →. Le tableau sous le graphique donne toutes les valeurs. */
(function () {
  "use strict";
  var box = document.getElementById("price-chart");
  var dataEl = document.getElementById("price-history");
  if (!box || !dataEl) return;
  var data = JSON.parse(dataEl.textContent);
  var t = JSON.parse(document.getElementById("price-i18n").textContent);
  var SVG = "http://www.w3.org/2000/svg";
  var DAY = 86400000;
  var nf = new Intl.NumberFormat(t.locale, { maximumFractionDigits: 0 });
  var df = new Intl.DateTimeFormat(t.locale, { day: "numeric", month: "short", year: "numeric" });
  var mf = new Intl.DateTimeFormat(t.locale, { month: "short", year: "numeric" });
  var root = box.parentNode;
  if (getComputedStyle(root).position === "static") root.style.position = "relative";

  function css(name) { return getComputedStyle(box).getPropertyValue(name).trim(); }
  function el(name, attrs, parent) {
    var n = document.createElementNS(SVG, name);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }
  function day(iso) { var p = iso.split("-"); return Date.UTC(+p[0], +p[1] - 1, +p[2]); }
  function fcfa(v) { return nf.format(v) + " FCFA"; }

  var series = data.series.map(function (s, i) {
    return { name: s.name, slot: i + 1, points: s.points.map(function (p) { return { x: day(p.x), y: p.y }; }) };
  });
  var single = series.length === 1;
  var today = day(data.today);

  // Prix en vigueur à une date donnée (dernier prix publié à cette date)
  function priceAt(s, x) {
    var v = null;
    s.points.forEach(function (p) { if (p.x <= x) v = p.y; });
    return v;
  }
  // Dates « utiles » pour le survol : chaque changement de prix + aujourd'hui
  var stops = [];
  series.forEach(function (s) { s.points.forEach(function (p) { if (stops.indexOf(p.x) < 0) stops.push(p.x); }); });
  if (stops.indexOf(today) < 0) stops.push(today);
  stops.sort(function (a, b) { return a - b; });

  var tip = document.createElement("div");
  tip.className = "viz-tooltip";
  tip.setAttribute("aria-hidden", "true");
  root.appendChild(tip);

  function niceRange(min, max) {
    var span = Math.max(1, max - min), raw = span / 4;
    var p = Math.pow(10, Math.floor(Math.log10(raw))), n = raw / p;
    var step = (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
    var lo = Math.max(0, Math.floor(min / step) * step - step), hi = Math.ceil(max / step) * step + step;
    return { lo: lo, hi: hi, step: step };
  }

  function draw() {
    box.textContent = "";
    var W = box.clientWidth, H = box.clientHeight || 300;
    var m = { top: 12, right: 20, bottom: 30, left: 80 };
    var pw = Math.max(10, W - m.left - m.right), ph = H - m.top - m.bottom;
    var all = [];
    series.forEach(function (s) { s.points.forEach(function (p) { all.push(p.y); }); });
    var r = niceRange(Math.min.apply(null, all), Math.max.apply(null, all));
    var x0 = Math.min(stops[0], today - 30 * DAY), x1 = today;
    if (x1 - x0 < 30 * DAY) x0 = x1 - 30 * DAY;
    var x = function (v) { return m.left + (v - x0) / (x1 - x0) * pw; };
    var y = function (v) { return m.top + ph - (v - r.lo) / (r.hi - r.lo) * ph; };
    var ink = css("--viz-text-2"), grid = css("--viz-grid"), axis = css("--viz-axis"), surface = css("--viz-surface");

    var svg = el("svg", { width: W, height: H, viewBox: "0 0 " + W + " " + H, role: "img",
                          "aria-label": box.getAttribute("aria-label") || "" }, box);
    svg.style.display = "block";

    // Grille + graduations rondes (axe des prix non nul : c'est une courbe, pas des barres)
    for (var v = r.lo; v <= r.hi + 1e-6; v += r.step) {
      if (v > r.lo) el("line", { x1: m.left, x2: m.left + pw, y1: y(v), y2: y(v), stroke: grid, "stroke-width": 1 }, svg);
      var lab = el("text", { x: m.left - 8, y: y(v), "text-anchor": "end", "dominant-baseline": "middle", fill: ink, "font-size": 11 }, svg);
      lab.textContent = nf.format(v);
    }
    el("line", { x1: m.left, x2: m.left + pw, y1: m.top + ph, y2: m.top + ph, stroke: axis, "stroke-width": 1 }, svg);

    // Axe du temps : un repère par mois, espacés pour ne pas se chevaucher
    var months = [], d = new Date(x0);
    var cur = Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1);
    while (cur <= x1) { months.push(cur); var c = new Date(cur); cur = Date.UTC(c.getUTCFullYear(), c.getUTCMonth() + 1, 1); }
    var every = Math.max(1, Math.ceil(months.length / Math.max(1, Math.floor(pw / 80))));
    months.forEach(function (mo, i) {
      if (i % every) return;
      var tx = el("text", { x: x(mo), y: m.top + ph + 18, "text-anchor": "middle", fill: ink, "font-size": 11 }, svg);
      tx.textContent = mf.format(new Date(mo));
    });

    // Courbes en escalier, prolongées jusqu'à aujourd'hui ; marqueur à chaque changement de prix
    series.forEach(function (s) {
      var color = single ? css("--viz-accent") : css("--viz-series-" + s.slot);
      var dpath = "";
      s.points.forEach(function (p, i) {
        dpath += (i ? " H" + x(p.x) + " V" + y(p.y) : "M" + x(p.x) + "," + y(p.y));
      });
      dpath += " H" + x(today);
      el("path", { d: dpath, fill: "none", stroke: color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
      s.points.forEach(function (p) {
        el("circle", { cx: x(p.x), cy: y(p.y), r: 4, fill: color, stroke: surface, "stroke-width": 2 }, svg);
      });
      s.color = color;
    });

    // Interaction
    var cross = el("line", { y1: m.top, y2: m.top + ph, stroke: axis, "stroke-width": 1, visibility: "hidden" }, svg);
    var dots = series.map(function (s) { return el("circle", { r: 5, fill: s.color, stroke: surface, "stroke-width": 2, visibility: "hidden" }, svg); });
    var hit = el("rect", { x: m.left, y: m.top, width: pw, height: ph, fill: "transparent", tabindex: 0,
                           "aria-label": box.getAttribute("aria-label") || "" }, svg);
    hit.style.outline = "none";
    var current = -1;

    function show(at) {
      var cx = x(at);
      cross.setAttribute("x1", cx); cross.setAttribute("x2", cx); cross.setAttribute("visibility", "visible");
      tip.textContent = "";
      var title = document.createElement("p");
      title.className = "viz-tooltip__title";
      title.textContent = at === today ? df.format(new Date(at)) + " (" + t.today + ")" : df.format(new Date(at));
      tip.appendChild(title);
      series.forEach(function (s, k) {
        var val = priceAt(s, at);
        dots[k].setAttribute("visibility", val === null ? "hidden" : "visible");
        if (val === null) return;
        dots[k].setAttribute("cx", cx); dots[k].setAttribute("cy", y(val));
        var row = document.createElement("div");
        row.className = "viz-tooltip__row";
        var key = document.createElement("span");
        key.className = "viz-key"; key.style.background = s.color;
        var strong = document.createElement("strong");
        strong.textContent = fcfa(val);
        var name = document.createElement("span");
        name.className = "viz-tooltip__name"; name.textContent = s.name;
        row.appendChild(key); row.appendChild(strong); row.appendChild(name);
        tip.appendChild(row);
      });
      var b = box.getBoundingClientRect(), rr = root.getBoundingClientRect();
      tip.style.opacity = 1;
      var left = b.left - rr.left + cx + 14;
      if (left + tip.offsetWidth > root.clientWidth) left = b.left - rr.left + cx - tip.offsetWidth - 14;
      tip.style.left = Math.max(0, left) + "px";
      tip.style.top = (b.top - rr.top + m.top) + "px";
    }
    function hide() {
      cross.setAttribute("visibility", "hidden");
      dots.forEach(function (dd) { dd.setAttribute("visibility", "hidden"); });
      tip.style.opacity = 0;
    }
    function nearest(px) {
      var best = 0, dist = Infinity;
      stops.forEach(function (s, i) { var dd = Math.abs(x(s) - px); if (dd < dist) { dist = dd; best = i; } });
      return best;
    }
    hit.addEventListener("pointermove", function (evt) {
      current = nearest(evt.clientX - svg.getBoundingClientRect().left);
      show(stops[current]);
    });
    hit.addEventListener("pointerleave", hide);
    hit.addEventListener("blur", hide);
    hit.addEventListener("focus", function () { current = stops.length - 1; show(stops[current]); });
    hit.addEventListener("keydown", function (evt) {
      if (evt.key !== "ArrowLeft" && evt.key !== "ArrowRight") return;
      evt.preventDefault();
      current = Math.max(0, Math.min(stops.length - 1, current + (evt.key === "ArrowRight" ? 1 : -1)));
      show(stops[current]);
    });
  }

  draw();
  var timer;
  if (window.ResizeObserver) new ResizeObserver(function () { clearTimeout(timer); timer = setTimeout(draw, 120); }).observe(box);
})();
