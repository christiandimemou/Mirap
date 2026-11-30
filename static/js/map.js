/* P05 — Carte des points de vente (Leaflet + OpenStreetMap) */
(function () {
  "use strict";
  if (typeof L === "undefined") return;

  var TILE = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
  var ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
  var CAMEROON = [5.7, 12.4];

  function icon(color) {
    return L.divIcon({ className: "", html: '<div class="marker-dot" style="background:' + color + '"></div>', iconSize: [18, 18] });
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  // Petite carte de la fiche marché
  var small = document.getElementById("detail-map");
  if (small) {
    var pos = [parseFloat(small.dataset.lat), parseFloat(small.dataset.lng)];
    var m = L.map(small, { scrollWheelZoom: false }).setView(pos, 15);
    L.tileLayer(TILE, { attribution: ATTR, maxZoom: 19 }).addTo(m);
    L.marker(pos, { icon: icon(small.dataset.color) }).addTo(m).bindPopup(esc(small.dataset.title));
  }

  // Carte générale
  var el = document.getElementById("sales-map");
  if (!el) return;
  var points = JSON.parse(document.getElementById("map-points").textContent);
  var t = JSON.parse(document.getElementById("map-i18n").textContent);
  var map = L.map(el).setView(CAMEROON, 6);
  L.tileLayer(TILE, { attribution: ATTR, maxZoom: 19 }).addTo(map);

  var markers = {};
  var bounds = [];
  points.forEach(function (p) {
    var dates = p.end ? p.start + " → " + p.end : p.start;
    var html = "<strong>" + esc(p.title) + "</strong><br>" +
      '<span class="badge badge--type" style="--badge:' + esc(p.color) + '">' + esc(p.type_label) + "</span> " + esc(p.state_label) + "<br>" +
      esc(p.location) + "<br>" + esc(dates) + (p.hours ? " · " + esc(p.hours) : "") + "<br>" +
      '<a href="' + esc(p.url) + '">' + t.details + "</a> · " +
      '<a href="' + esc(p.directions) + '" target="_blank" rel="noopener">' + t.directions + "</a>";
    markers[p.id] = L.marker([p.lat, p.lng], { icon: icon(p.color) }).addTo(map).bindPopup(html);
    bounds.push([p.lat, p.lng]);
  });
  if (bounds.length) map.fitBounds(bounds, { padding: [30, 30], maxZoom: 14 });

  // Lien direct #marche-ID
  var match = location.hash.match(/^#marche-(\d+)$/);
  if (match && markers[match[1]]) {
    map.setView(markers[match[1]].getLatLng(), 15);
    markers[match[1]].openPopup();
  }

  // Géolocalisation (avec l'accord de l'utilisateur)
  var geoBtn = document.querySelector("[data-geolocate]");
  if (geoBtn && navigator.geolocation) {
    geoBtn.addEventListener("click", function () {
      navigator.geolocation.getCurrentPosition(function (pos) {
        var here = [pos.coords.latitude, pos.coords.longitude];
        L.circleMarker(here, { radius: 8, color: "#D4A017", fillOpacity: 0.9 }).addTo(map).bindPopup(t.you).openPopup();
        map.setView(here, 13);
      }, function () { alert(t.geoError); });
    });
  } else if (geoBtn) {
    geoBtn.hidden = true;
  }

  // Bascule carte / liste
  var tabs = document.querySelectorAll("[data-view]");
  var panels = document.querySelectorAll("[data-view-panel]");
  function show(view) {
    tabs.forEach(function (b) { b.setAttribute("aria-selected", String(b.dataset.view === view)); });
    panels.forEach(function (p) { p.hidden = p.dataset.viewPanel !== view; });
    if (view === "map") map.invalidateSize();
  }
  tabs.forEach(function (b) { b.addEventListener("click", function () { show(b.dataset.view); }); });
  // Sur connexion lente, la liste est affichée par défaut
  var conn = navigator.connection;
  show(conn && (conn.saveData || /2g/.test(conn.effectiveType)) ? "list" : "map");
})();
