(function () {
  var html = document.documentElement;
  var tailles = ["text-sm", "text-md", "text-lg", "text-xl"];
  var idx = 1;
  try {
    idx = Number(localStorage.getItem("tailleIdx") || 1);
    if (localStorage.getItem("lecture") === "1") html.classList.add("lecture");
    if (localStorage.getItem("contraste") === "1") html.classList.add("contraste");
    if (localStorage.getItem("falc") === "1") html.classList.add("falc");
  } catch (e) {}
  function appliquer() {
    tailles.forEach(function (t) { html.classList.remove(t); });
    html.classList.add(tailles[idx] || "text-md");
    document.querySelectorAll("[data-lecture]").forEach(function (b) {
      b.setAttribute("aria-pressed", html.classList.contains("lecture") ? "true" : "false");
    });
    document.querySelectorAll("[data-contraste]").forEach(function (b) {
      b.setAttribute("aria-pressed", html.classList.contains("contraste") ? "true" : "false");
    });
    document.querySelectorAll("[data-falc]").forEach(function (b) {
      b.setAttribute("aria-pressed", html.classList.contains("falc") ? "true" : "false");
    });
  }
  appliquer();
  document.querySelectorAll("[data-reduire]").forEach(function (b) {
    b.addEventListener("click", function () {
      if (idx > 0) idx -= 1;
      try { localStorage.setItem("tailleIdx", String(idx)); } catch (e) {}
      appliquer();
    });
  });
  document.querySelectorAll("[data-agrandir]").forEach(function (b) {
    b.addEventListener("click", function () {
      if (idx < tailles.length - 1) idx += 1;
      try { localStorage.setItem("tailleIdx", String(idx)); } catch (e) {}
      appliquer();
    });
  });
  function bascule(classe, cle) {
    html.classList.toggle(classe);
    try { localStorage.setItem(cle, html.classList.contains(classe) ? "1" : "0"); } catch (e) {}
    appliquer();
  }
  document.querySelectorAll("[data-lecture]").forEach(function (b) {
    b.addEventListener("click", function () { bascule("lecture", "lecture"); });
  });
  document.querySelectorAll("[data-contraste]").forEach(function (b) {
    b.addEventListener("click", function () { bascule("contraste", "contraste"); });
  });
  document.querySelectorAll("[data-falc]").forEach(function (b) {
    b.addEventListener("click", function () { bascule("falc", "falc"); });
  });
  var bouton = document.querySelector("[data-menu]");
  var menu = document.getElementById("mobile-menu");
  if (bouton && menu) {
    bouton.addEventListener("click", function () {
      var ouvert = menu.classList.toggle("open");
      bouton.setAttribute("aria-expanded", ouvert ? "true" : "false");
      bouton.setAttribute("aria-label", ouvert ? "Fermer le menu" : "Ouvrir le menu");
    });
  }
  document.querySelectorAll("[data-filtres]").forEach(function (b) {
    var cible = document.getElementById(b.getAttribute("aria-controls") || "");
    if (!cible) return;
    b.addEventListener("click", function () {
      var ouvert = cible.classList.toggle("open");
      b.setAttribute("aria-expanded", ouvert ? "true" : "false");
    });
  });
  document.querySelectorAll("[data-video]").forEach(function (b) {
    b.addEventListener("click", function (ev) {
      ev.preventDefault();
      var id = b.getAttribute("data-video") || "";
      if (!/^[A-Za-z0-9_-]{6,20}$/.test(id)) return;
      var cadre = document.createElement("iframe");
      cadre.src = "https://www.youtube-nocookie.com/embed/" + id;
      cadre.title = b.getAttribute("data-titre") || "Vidéo";
      cadre.allow = "accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
      cadre.allowFullscreen = true;
      b.replaceWith(cadre);
    });
  });
})();
