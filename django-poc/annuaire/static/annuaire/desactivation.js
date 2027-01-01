(function () {
  var champ = document.getElementById("jeton-desact");
  if (!champ) return;
  var brut = (window.location.hash || "").replace(/^#/, "");
  if (/^[a-f0-9]{32}$/.test(brut)) {
    champ.value = brut;
  }
})();
