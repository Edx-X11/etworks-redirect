// E_DX Rose (dark) or Rose Dawn (light). Loaded in <head> so the page is painted in the right theme from the start.
// Follows the browser's light/dark setting until the visitor picks; picking the same as the browser goes back to following it.
(function () {
  var root = document.documentElement, KEY = "edx-theme";
  try { var t = localStorage.getItem(KEY); if (t === "light" || t === "dark") root.dataset.theme = t; } catch (e) {}
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: light)") : null;
  function system() { return media && media.matches ? "light" : "dark"; }
  function current() { return root.dataset.theme || system(); }
  function paint() {
    var light = current() === "light";
    document.querySelectorAll(".theme-toggle").forEach(function (b) {
      b.hidden = false;
      b.classList.toggle("is-light", light);
      b.setAttribute("aria-label", light ? "Switch to the dark theme" : "Switch to the light theme");
      b.title = light ? "Rose Dawn (light). Switch to dark" : "E_DX Rose (dark). Switch to light";
    });
  }
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".theme-toggle").forEach(function (b) {
      b.addEventListener("click", function () {
        var next = current() === "light" ? "dark" : "light";
        try {
          if (next === system()) { delete root.dataset.theme; localStorage.removeItem(KEY); }
          else { root.dataset.theme = next; localStorage.setItem(KEY, next); }
        } catch (e) { root.dataset.theme = next; }
        paint();
      });
    });
    paint();
    if (media && media.addEventListener) media.addEventListener("change", paint);
  });
})();
