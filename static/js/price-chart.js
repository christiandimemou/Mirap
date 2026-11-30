/* P04 — Historique des prix d'un produit (souhaitable) */
(function () {
  "use strict";
  var el = document.getElementById("price-chart");
  var data = document.getElementById("price-history");
  if (!el || !data || typeof Chart === "undefined") return;
  var series = JSON.parse(data.textContent);
  var labels = Array.from(new Set(series.flatMap(function (s) { return s.points.map(function (p) { return p.x; }); }))).sort();
  new Chart(el, {
    type: "line",
    data: {
      labels: labels.map(function (d) { return d.split("-").reverse().join("/"); }),
      datasets: series.map(function (s) {
        var byDate = {};
        s.points.forEach(function (p) { byDate[p.x] = p.y; });
        return { label: s.label, borderColor: s.color, backgroundColor: s.color, spanGaps: true, tension: 0.2,
                 data: labels.map(function (d) { return byDate[d] === undefined ? null : byDate[d]; }) };
      })
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      scales: { y: { ticks: { callback: function (v) { return v.toLocaleString("fr-FR") + " F"; } } } },
      plugins: { legend: { position: "bottom" } }
    }
  });
})();
