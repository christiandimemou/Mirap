/* P06 — Calendrier : fenêtre de détail au clic sur un jour vert */
(function () {
  "use strict";
  var dataEl = document.getElementById("calendar-data");
  var dialog = document.getElementById("day-dialog");
  if (!dataEl || !dialog) return;
  var days = JSON.parse(dataEl.textContent);
  var t = JSON.parse(document.getElementById("calendar-i18n").textContent);
  var body = document.getElementById("day-dialog-body");
  var title = document.getElementById("day-dialog-title");

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function render(events) {
    return events.map(function (e) {
      var share = "https://wa.me/?text=" + encodeURIComponent(e.title + " " + location.origin + e.url);
      return '<article class="dialog__event">' +
        '<h3>' + esc(e.title) + '</h3>' +
        '<p><strong>' + t.type + ' :</strong> <span class="badge badge--type" style="--badge:' + esc(e.color) + '">' + esc(e.type_label) + '</span></p>' +
        '<p><strong>' + t.place + ' :</strong> ' + esc(e.location) + '</p>' +
        (e.hours ? '<p><strong>' + t.hours + ' :</strong> ' + esc(e.hours) + '</p>' : '') +
        (e.products.length ? '<p><strong>' + t.products + ' :</strong> ' + esc(e.products.join(", ")) + '</p>' : '') +
        '<p><strong>' + t.state + ' :</strong> ' + esc(e.state_label) + '</p>' +
        '<div class="dialog__actions">' +
          '<a class="btn btn--primary" href="' + t.mapUrl + '#marche-' + e.id + '">' + t.map + '</a>' +
          '<a class="btn btn--ghost" href="' + share + '" target="_blank" rel="noopener">' + t.share + '</a>' +
          '<a class="link-arrow" href="' + esc(e.url) + '">' + t.details + ' →</a>' +
        '</div></article>';
    }).join("");
  }

  function open(day, label) {
    var events = days[day] || [];
    if (!events.length) return;
    title.textContent = label;
    body.innerHTML = render(events);
    if (dialog.showModal) dialog.showModal(); else dialog.setAttribute("open", "");
  }

  document.querySelectorAll(".calendar__day").forEach(function (btn) {
    btn.addEventListener("click", function () { open(btn.dataset.day, btn.dataset.label); });
  });
  dialog.querySelector("[data-close]").addEventListener("click", function () { dialog.close(); });
  dialog.addEventListener("click", function (e) { if (e.target === dialog) dialog.close(); });

  // Ouverture directe depuis le mini-calendrier de l'accueil (#jour-AAAA-MM-JJ)
  if (location.hash.indexOf("#jour-") === 0) {
    var btn = document.querySelector('.calendar__day[data-day="' + location.hash.slice(6) + '"]');
    if (btn && window.matchMedia("(min-width: 768px)").matches) btn.click();
  }
})();
