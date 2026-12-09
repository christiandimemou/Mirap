/* Statistiques des ventes : courbes SVG sans bibliothèque externe (fonctionne hors connexion).
   - Évolution globale : une série (vert profond), clic sur une période → détail.
   - Évolution par produit : 4 séries max, couleurs fixes par ordre de sélection,
     noms en bout de courbe, clic sur une courbe → statistiques du produit.
   - Ligne verticale qui suit le pointeur, info-bulle (valeur d'abord), clavier : ← → et Entrée.
   Chaque graphique a sa vue tableau dans la page : l'info-bulle n'est jamais le seul accès aux valeurs. */
(function () {
  "use strict";
  var root = document.getElementById("stats-root");
  var dataEl = document.getElementById("stats-data");
  if (!root || !dataEl) return;
  var data = JSON.parse(dataEl.textContent);
  var t = JSON.parse(document.getElementById("stats-i18n").textContent);
  var SVG = "http://www.w3.org/2000/svg";

  // ---------------------------------------------------------------- Filtres
  var period = root.querySelector("[data-period]");
  if (period) {
    period.addEventListener("change", function () {
      root.querySelectorAll("[data-custom-range]").forEach(function (el) { el.hidden = period.value !== "perso"; });
    });
  }
  var boxes = root.querySelectorAll("[data-max4]");
  function limitBoxes() {
    var checked = Array.prototype.filter.call(boxes, function (b) { return b.checked; }).length;
    boxes.forEach(function (b) { b.disabled = !b.checked && checked >= 4; });
  }
  boxes.forEach(function (b) { b.addEventListener("change", limitBoxes); });
  limitBoxes();

  // ---------------------------------------------------------------- Formats
  var nf = new Intl.NumberFormat(t.locale, { maximumFractionDigits: data.metric === "tonnage" ? 1 : 0 });
  var compact = new Intl.NumberFormat(t.locale, { notation: "compact", maximumFractionDigits: 1 });
  function fmt(v) {
    if (data.metric === "montant") return nf.format(v) + " FCFA";
    if (data.metric === "tonnage") return nf.format(v) + " " + t.tonnes;
    return nf.format(v);
  }
  function css(name) { return getComputedStyle(root).getPropertyValue(name).trim(); }
  function el(name, attrs, parent) {
    var node = document.createElementNS(SVG, name);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(node);
    return node;
  }
  // Pas de graduation « rond » (1, 2, 2,5, 5 × 10^n) pour 4 intervalles
  function niceStep(v) {
    if (v <= 0) return 1;
    var raw = v / 4, p = Math.pow(10, Math.floor(Math.log10(raw))), n = raw / p;
    return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
  }

  // ---------------------------------------------------------------- Info-bulle
  var tip = document.createElement("div");
  tip.className = "viz-tooltip";
  tip.setAttribute("aria-hidden", "true");
  root.appendChild(tip); // hérite des couleurs (clair / sombre)

  function showTip(box, x, y, idx, series) {
    tip.textContent = "";
    var title = document.createElement("p");
    title.className = "viz-tooltip__title";
    title.textContent = data.fullLabels[idx] + (idx === data.labels.length - 1 && data.partialLast ? " · " + t.partial : "");
    tip.appendChild(title);
    series.forEach(function (s) {
      var row = document.createElement("div");
      row.className = "viz-tooltip__row";
      var key = document.createElement("span");
      key.className = "viz-key";
      key.style.background = s.color;
      var val = document.createElement("strong");
      val.textContent = fmt(s.values[idx]);
      var name = document.createElement("span");
      name.className = "viz-tooltip__name";
      name.textContent = s.name;
      row.appendChild(key); row.appendChild(val); row.appendChild(name);
      tip.appendChild(row);
    });
    var hint = document.createElement("p");
    hint.className = "viz-tooltip__hint";
    hint.textContent = t.clickDetail;
    tip.appendChild(hint);
    var b = box.getBoundingClientRect(), r = root.getBoundingClientRect();
    var left = b.left - r.left + x + 14, top = b.top - r.top + y - 12;
    tip.style.opacity = 1;
    if (left + tip.offsetWidth > root.clientWidth - 4) left = b.left - r.left + x - tip.offsetWidth - 14;
    tip.style.left = Math.max(0, left) + "px";
    tip.style.top = Math.max(0, top) + "px";
  }
  function hideTip() { tip.style.opacity = 0; }

  // ---------------------------------------------------------------- Courbe
  function lineChart(box, series, opts) {
    box.textContent = "";
    var W = box.clientWidth, H = box.clientHeight || 320;
    var n = data.labels.length;
    var m = { top: 12, right: opts.endLabels ? 128 : 28, bottom: 30, left: 64 };
    var pw = Math.max(10, W - m.left - m.right), ph = H - m.top - m.bottom;
    var step = niceStep(Math.max.apply(null, series.map(function (s) { return Math.max.apply(null, s.values.concat([0])); })));
    var max = step * 4;
    var useCompact = max >= 10000;
    var x = function (i) { return m.left + (n <= 1 ? pw / 2 : i * pw / (n - 1)); };
    var y = function (v) { return m.top + ph - (v / max) * ph; };

    var svg = el("svg", { width: W, height: H, viewBox: "0 0 " + W + " " + H, role: "img",
                          "aria-label": box.getAttribute("aria-label") || "" }, box);
    svg.style.display = "block";
    var text2 = css("--text-secondary"), grid = css("--grid"), axis = css("--axis"), surface = css("--surface-1");

    // Grille horizontale (traits fins, pleins) + graduations
    for (var k = 0; k <= 4; k++) {
      var v = max * k / 4, gy = y(v);
      if (k > 0) el("line", { x1: m.left, x2: m.left + pw, y1: gy, y2: gy, stroke: grid, "stroke-width": 1 }, svg);
      var lab = el("text", { x: m.left - 8, y: gy, "text-anchor": "end", "dominant-baseline": "middle",
                             fill: text2, "font-size": 11 }, svg);
      lab.textContent = useCompact ? compact.format(v) : nf.format(v);
    }
    el("line", { x1: m.left, x2: m.left + pw, y1: y(0), y2: y(0), stroke: axis, "stroke-width": 1 }, svg);

    // Étiquettes de l'axe X sans chevauchement
    var every = Math.max(1, Math.ceil(n / Math.max(1, Math.floor(pw / 64))));
    data.labels.forEach(function (label, i) {
      if (i % every && i !== n - 1) return;
      if (i === n - 1 && i % every && (n - 1) % every < every / 2) return;
      var anchor = i === n - 1 && n > 1 && !opts.endLabels ? "end" : i === 0 && n > 1 ? "start" : "middle";
      var tx = el("text", { x: x(i) + (anchor === "end" ? 6 : anchor === "start" ? -6 : 0), y: m.top + ph + 18,
                            "text-anchor": anchor, fill: text2, "font-size": 11 }, svg);
      tx.textContent = label + (i === n - 1 && data.partialLast ? " *" : "");
    });

    // Séries : aplat 10 % (série unique), trait 2 px, marqueurs 8 px avec anneau du fond
    var dense = n > 24;
    series.forEach(function (s) {
      var pts = s.values.map(function (v, i) { return x(i) + "," + y(v); });
      if (opts.area) {
        el("path", { d: "M" + x(0) + "," + y(0) + " L" + pts.join(" L") + " L" + x(n - 1) + "," + y(0) + " Z",
                     fill: css("--accent-wash"), stroke: "none" }, svg);
      }
      el("polyline", { points: pts.join(" "), fill: "none", stroke: s.color, "stroke-width": 2,
                       "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
      s.values.forEach(function (v, i) {
        var last = i === n - 1 && data.partialLast;
        if (dense && !last) return;
        // Période en cours : point creux (valeur encore incomplète)
        el("circle", { cx: x(i), cy: y(v), r: 4, fill: last ? surface : s.color, stroke: last ? s.color : surface,
                       "stroke-width": 2 }, svg);
      });
    });

    // Noms en bout de courbe (masqués si deux noms se chevauchent : légende + info-bulle suffisent)
    if (opts.endLabels && series.length) {
      var ends = series.map(function (s) { return { y: y(s.values[n - 1]), name: s.name }; })
                       .sort(function (a, b) { return a.y - b.y; });
      var clash = ends.some(function (e, i) { return i && e.y - ends[i - 1].y < 14; });
      if (!clash) ends.forEach(function (e) {
        var lbl = el("text", { x: x(n - 1) + 10, y: e.y, "dominant-baseline": "middle", fill: text2, "font-size": 12 }, svg);
        lbl.textContent = e.name.length > 18 ? e.name.slice(0, 17) + "…" : e.name;
      });
    }

    // Couche d'interaction : repère vertical, points actifs, info-bulle, clic, clavier
    var cross = el("line", { y1: m.top, y2: m.top + ph, stroke: axis, "stroke-width": 1, visibility: "hidden" }, svg);
    var dots = series.map(function (s) {
      return el("circle", { r: 5, fill: s.color, stroke: surface, "stroke-width": 2, visibility: "hidden" }, svg);
    });
    var hit = el("rect", { x: m.left - 8, y: m.top, width: pw + 16, height: ph, fill: "transparent",
                           tabindex: 0, "aria-label": opts.keyboardLabel || "" }, svg);
    hit.style.cursor = "pointer";
    hit.style.outline = "none";
    var current = -1, currentSeries = 0;

    function setIndex(i, py) {
      current = Math.max(0, Math.min(n - 1, i));
      var cx = x(current);
      cross.setAttribute("x1", cx); cross.setAttribute("x2", cx); cross.setAttribute("visibility", "visible");
      var best = 0, bestDist = Infinity;
      series.forEach(function (s, k) {
        var cy = y(s.values[current]);
        dots[k].setAttribute("cx", cx); dots[k].setAttribute("cy", cy); dots[k].setAttribute("visibility", "visible");
        var d = py === undefined ? 0 : Math.abs(cy - py);
        if (d < bestDist) { bestDist = d; best = k; }
      });
      currentSeries = best;
      showTip(box, cx, py === undefined ? y(series[0].values[current]) : py, current, series);
    }
    function clear() {
      cross.setAttribute("visibility", "hidden");
      dots.forEach(function (d) { d.setAttribute("visibility", "hidden"); });
      hideTip();
    }
    function indexAt(evt) {
      var b = svg.getBoundingClientRect(), px = evt.clientX - b.left;
      return { i: n <= 1 ? 0 : Math.round((px - m.left) / (pw / (n - 1))), py: evt.clientY - b.top };
    }
    hit.addEventListener("pointermove", function (evt) { var p = indexAt(evt); setIndex(p.i, p.py); });
    hit.addEventListener("pointerleave", clear);
    hit.addEventListener("blur", clear);
    hit.addEventListener("click", function (evt) { var p = indexAt(evt); setIndex(p.i, p.py); opts.onSelect(current, currentSeries); });
    hit.addEventListener("focus", function () { if (current < 0) setIndex(n - 1); else setIndex(current); });
    hit.addEventListener("keydown", function (evt) {
      if (evt.key === "ArrowRight" || evt.key === "ArrowLeft") {
        evt.preventDefault(); setIndex((current < 0 ? n - 1 : current) + (evt.key === "ArrowRight" ? 1 : -1));
      } else if (evt.key === "ArrowUp" || evt.key === "ArrowDown") {
        evt.preventDefault();
        currentSeries = (currentSeries + (evt.key === "ArrowDown" ? 1 : series.length - 1)) % series.length;
        dots.forEach(function (d, k) { d.setAttribute("r", k === currentSeries ? 6 : 5); });
      } else if (evt.key === "Enter" && current >= 0) {
        opts.onSelect(current, currentSeries);
      }
    });
  }

  // ---------------------------------------------------------------- Rendu
  function build() {
    hideTip();
    var evo = document.getElementById("chart-evolution");
    if (evo) {
      lineChart(evo, [{ name: data.seriesLabel, values: data.values, color: css("--accent") }], {
        area: true,
        keyboardLabel: t.keyboardHelp,
        onSelect: function (i) { window.location.href = data.detailBase + data.buckets[i] + "#detail"; },
      });
    }
    var cmp = document.getElementById("chart-comparison");
    if (cmp && data.compared.length) {
      lineChart(cmp, data.compared.map(function (c, k) {
        return { name: c.name, values: c.values, color: css("--series-" + (k + 1)) };
      }), {
        endLabels: true,
        keyboardLabel: t.keyboardHelpMulti,
        onSelect: function (i, s) {
          window.location.href = data.compared[s].url + "&detail=" + data.buckets[i] + "#detail";
        },
      });
    }
  }
  build();

  var timer;
  function rebuildSoon() { clearTimeout(timer); timer = setTimeout(build, 120); }
  if (window.ResizeObserver) {
    var ro = new ResizeObserver(rebuildSoon);
    ["chart-evolution", "chart-comparison"].forEach(function (id) { var b = document.getElementById(id); if (b) ro.observe(b); });
  } else {
    window.addEventListener("resize", rebuildSoon);
  }
  // Le thème clair / sombre de l'administration redessine avec ses propres couleurs
  new MutationObserver(build).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  if (window.matchMedia) window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", build);
})();
