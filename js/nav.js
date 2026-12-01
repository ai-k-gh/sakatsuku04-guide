(function () {
  var rail = document.querySelector(".rail");
  var current = rail && rail.querySelector("[aria-current='page']");
  if (rail && current) {
    var left = current.offsetLeft - (rail.clientWidth - current.clientWidth) / 2;
    rail.scrollLeft = Math.max(0, left);
  }

  var button = document.querySelector(".menu-btn");
  var sheet = document.getElementById("site-nav");
  if (!button || !sheet) return;

  var panel = sheet.querySelector(".sheet-panel");

  function openNav() {
    sheet.removeAttribute("hidden");
    button.setAttribute("aria-expanded", "true");
    document.body.classList.add("nav-open");
    var close = sheet.querySelector("[data-close-nav]");
    if (close) close.focus();
  }

  function closeNav() {
    sheet.setAttribute("hidden", "");
    button.setAttribute("aria-expanded", "false");
    document.body.classList.remove("nav-open");
    button.focus();
  }

  button.addEventListener("click", function () {
    if (sheet.hasAttribute("hidden")) openNav();
    else closeNav();
  });

  sheet.addEventListener("click", function (event) {
    if (event.target === sheet) closeNav();
  });

  sheet.querySelectorAll("[data-close-nav], a").forEach(function (el) {
    el.addEventListener("click", function () {
      closeNav();
    });
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !sheet.hasAttribute("hidden")) {
      event.preventDefault();
      closeNav();
    }
  });

  if (panel) panel.setAttribute("tabindex", "-1");
})();
