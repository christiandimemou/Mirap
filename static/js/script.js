/* MIRAP — comportements communs (navigation, recherche, filtres, partage, formulaires) */
(function () {
  "use strict";

  // Menu mobile et champ de recherche
  document.querySelectorAll("[data-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = btn.dataset.toggle === "nav"
        ? document.getElementById("main-nav")
        : document.getElementById("header-search");
      var open = btn.getAttribute("aria-expanded") !== "true";
      btn.setAttribute("aria-expanded", String(open));
      if (btn.dataset.toggle === "nav") {
        target.classList.toggle("is-open", open);
      } else {
        target.hidden = !open;
        if (open) target.querySelector("input").focus();
      }
    });
  });

  // Filtres : envoi automatique au changement
  document.querySelectorAll("[data-autosubmit]").forEach(function (el) {
    el.addEventListener("change", function () {
      var form = el.form;
      var page = form.querySelector("[name=page]");
      if (page) page.remove();
      form.submit();
    });
  });

  // Copier le lien
  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.dataset.copy;
      if (navigator.share) {
        navigator.share({ url: text, title: document.title }).catch(function () {});
        return;
      }
      navigator.clipboard && navigator.clipboard.writeText(text).then(function () {
        var label = btn.textContent;
        btn.textContent = "✓";
        setTimeout(function () { btn.textContent = label; }, 1500);
      });
    });
  });

  // Formulaire de contact : champs « signalement » visibles seulement si nécessaire
  document.querySelectorAll("[data-show-when]").forEach(function (block) {
    var parts = block.dataset.showWhen.split("=");
    var select = block.closest("form").querySelector("[name=" + parts[0] + "]");
    if (!select) return;
    function sync() { block.hidden = select.value !== parts[1]; }
    select.addEventListener("change", sync);
    sync();
  });
})();

/* Boutons ronds de défilement rapide (haut / bas de page) */
(function () {
  "use strict";
  var nav = document.querySelector("[data-scroll-nav]");
  if (!nav) return;
  var up = nav.querySelector('[data-scroll="top"]');
  var down = nav.querySelector('[data-scroll="bottom"]');
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var THRESHOLD = 300;

  function update() {
    var y = window.scrollY || window.pageYOffset;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    up.hidden = y < THRESHOLD;                 // visible dès qu'on a défilé
    down.hidden = max < THRESHOLD * 2 || y > max - THRESHOLD;  // masqué près du bas ou sur page courte
  }
  function go(top) {
    window.scrollTo({ top: top, behavior: reduce ? "auto" : "smooth" });
  }
  up.addEventListener("click", function () {
    go(0);
    var skip = document.querySelector(".skip-link");
    if (skip) skip.focus({ preventScroll: true });
  });
  down.addEventListener("click", function () { go(document.documentElement.scrollHeight); });

  var ticking = false;
  window.addEventListener("scroll", function () {
    if (!ticking) { ticking = true; requestAnimationFrame(function () { update(); ticking = false; }); }
  }, { passive: true });
  window.addEventListener("resize", update);
  update();
})();
