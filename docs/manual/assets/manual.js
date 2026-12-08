/* Spektrafilm Darkroom for Capture One: user manual navigation (Polish edition).
   Works from file:// without a server: the chapter list lives here, the search index in search-index.js. */
(function () {
  "use strict";

  var MANUAL_VERSION = "wydanie 1.8.0 (4 grudnia 2026): panel NativePanel 01CE0176, renderer 066CCE21, oraz eksperymentalne panele dla Capture One 16.9.2 i Capture One 22";

  var CHAPTERS = [
    { file: "index.html", num: "", title: "Start", blurb: "Dla kogo jest manual i jak go czytać" },
    { file: "01-idea.html", num: "1", title: "Jak myśleć o Spektrafilm", blurb: "Scena, klisza, papier zamiast suwaków" },
    { file: "02-szybki-start.html", num: "2", title: "Szybki start", blurb: "Pierwsze zdjęcie w dziesięciu krokach" },
    { file: "03-przygotowanie-c1.html", num: "3", title: "Przygotowanie w Capture One", blurb: "Co zostawić w C1, a co oddać filmowi" },
    { file: "04-klisze-papiery.html", num: "4", title: "Klisze i papiery", blurb: "Charakter profili i sprawdzone pary" },
    { file: "05-ekspozycja-kontrast.html", num: "5", title: "Ekspozycja i kontrast", blurb: "Naświetlenie kliszy i odbitki, gamma, preflash" },
    { file: "06-kolor.html", num: "6", title: "Kolor", blurb: "Filtracja, DIR, adaptacja, bazy i starzenie" },
    { file: "07-optyka.html", num: "7", title: "Optyka", blurb: "Halacja, rozproszenie, filtry dyfuzyjne" },
    { file: "08-ziarno.html", num: "8", title: "Ziarno", blurb: "Modele ziarna i dopasowanie do rozmiaru" },
    { file: "09-wykonczenie.html", num: "9", title: "Wykończenie", blurb: "Krzywe, skaner, geometria, papier i ramka" },
    { file: "10-narzedzia.html", num: "10", title: "Narzędzia pracy", blurb: "Cofanie, wersje, presety, porównania" },
    { file: "11-eksport.html", num: "11", title: "Eksport", blurb: "Formaty, przestrzenie barw, wsad, LUT" },
    { file: "12-przepisy.html", num: "12", title: "Przepisy", blurb: "Gotowe scenariusze krok po kroku" },
    { file: "13-problemy.html", num: "13", title: "Problemy i ograniczenia", blurb: "Objaw, przyczyna, rozwiązanie" },
    { file: "14-slownik.html", num: "14", title: "Słownik", blurb: "Pojęcia ciemniowe i techniczne" },
    { file: "15-zrodla.html", num: "15", title: "Źródła i licencje", blurb: "Skąd pochodzi wiedza i kod" },
    { file: "16-uruchamianie.html", num: "16", title: "Uruchamianie i dane", blurb: "Skrót, foldery, kopie zapasowe, aktualizacje" },
    { file: "17-sciaga.html", num: "17", title: "Ściąga", blurb: "Najważniejsze kontrolki na jednej stronie" }
  ];

  var here = (location.pathname.split("/").pop() || "index.html");
  var current = CHAPTERS.findIndex(function (c) { return c.file === here; });

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (key) {
      if (key === "text") node.textContent = attrs[key];
      else node.setAttribute(key, attrs[key]);
    });
    (children || []).forEach(function (child) { if (child) node.appendChild(child); });
    return node;
  }

  function fold(text) {
    return (text || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ł/g, "l");
  }

  /* ---------- Theme ---------- */

  function storedTheme() {
    try { return localStorage.getItem("spektrafilm-manual-theme"); } catch (e) { return null; }
  }
  function applyTheme(theme) {
    if (theme === "light" || theme === "dark") document.documentElement.setAttribute("data-theme", theme);
    else document.documentElement.removeAttribute("data-theme");
  }
  applyTheme(storedTheme());

  function effectiveTheme() {
    var set = document.documentElement.getAttribute("data-theme");
    if (set) return set;
    return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  /* ---------- Sidebar ---------- */

  function buildSidebar() {
    var sidebar = document.querySelector(".sidebar");
    if (!sidebar) return;
    sidebar.textContent = "";
    var brand = el("a", { class: "brand", href: "index.html" }, [
      el("strong", { text: "Spektrafilm Darkroom" }),
      el("span", { text: "Manual użytkownika" })
    ]);
    var toggle = el("button", { class: "nav-toggle", type: "button", "aria-expanded": "false", text: "Rozdziały i wyszukiwanie" });
    toggle.addEventListener("click", function () {
      var open = sidebar.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });

    var input = el("input", { type: "search", id: "manual-search", placeholder: "Szukaj funkcji lub pojęcia", "aria-label": "Szukaj w manualu", autocomplete: "off" });
    var results = el("ul", { class: "search-results", id: "manual-search-results", "aria-live": "polite" });
    var search = el("div", { class: "search", role: "search" }, [input, results]);
    wireSearch(input, results);

    var list = el("ol", { class: "chapters" });
    CHAPTERS.forEach(function (chapter, index) {
      var link = el("a", { href: chapter.file }, [
        el("span", { class: "num", text: chapter.num }),
        el("span", { text: chapter.title })
      ]);
      if (index === current) link.setAttribute("aria-current", "page");
      list.appendChild(el("li", {}, [link]));
    });

    var theme = el("button", { class: "theme-switch", type: "button" });
    function labelTheme() {
      theme.textContent = effectiveTheme() === "dark" ? "Jasny motyw (papier)" : "Ciemny motyw (ciemnia)";
    }
    labelTheme();
    theme.addEventListener("click", function () {
      var next = effectiveTheme() === "dark" ? "light" : "dark";
      applyTheme(next);
      try { localStorage.setItem("spektrafilm-manual-theme", next); } catch (e) { /* storage unavailable */ }
      labelTheme();
    });

    var body = el("div", { class: "nav-body" }, [search, el("nav", { "aria-label": "Rozdziały" }, [list]), theme]);
    sidebar.appendChild(brand);
    sidebar.appendChild(toggle);
    sidebar.appendChild(body);
  }

  /* ---------- Search ---------- */

  function wireSearch(input, results) {
    var index = (window.MANUAL_INDEX || []).map(function (entry) {
      return { entry: entry, text: fold(entry.t + " " + (entry.k || "") + " " + (entry.s || "")) , title: fold(entry.t) };
    });
    function render() {
      var query = fold(input.value.trim());
      results.textContent = "";
      if (query.length < 2) return;
      var words = query.split(/\s+/);
      var hits = index.filter(function (item) {
        return words.every(function (w) { return item.text.indexOf(w) >= 0; });
      }).sort(function (a, b) {
        return (b.title.indexOf(words[0]) === 0) - (a.title.indexOf(words[0]) === 0);
      }).slice(0, 25);
      if (!hits.length) {
        results.appendChild(el("li", {}, [el("a", { href: "13-problemy.html", text: "Brak wyników. Zobacz rozdział o problemach albo słownik." })]));
        return;
      }
      hits.forEach(function (item) {
        results.appendChild(el("li", {}, [el("a", { href: item.entry.u }, [
          document.createTextNode(item.entry.t),
          el("small", { text: item.entry.s || "" })
        ])]));
      });
    }
    input.addEventListener("input", render);
    input.addEventListener("keydown", function (event) {
      if (event.key === "Escape") { input.value = ""; render(); }
      if (event.key === "Enter") {
        var first = results.querySelector("a");
        if (first) location.href = first.getAttribute("href");
      }
    });
  }

  /* ---------- Test strip ---------- */

  function buildStrip() {
    var strip = document.querySelector(".test-strip");
    if (!strip) return;
    strip.textContent = "";
    var steps = CHAPTERS.slice(1);
    var list = el("ol", { "aria-label": "Rozdziały jako pasek próbny" });
    steps.forEach(function (chapter, i) {
      var density = Math.round(6 + (i / (steps.length - 1)) * 88);
      var link = el("a", { href: chapter.file, title: chapter.num + ". " + chapter.title, style: "--density:" + density + "%" }, [
        el("span", { class: "visually-hidden", text: "Rozdział " + chapter.num + ": " + chapter.title })
      ]);
      if (CHAPTERS[current] === chapter) link.setAttribute("aria-current", "page");
      list.appendChild(el("li", {}, [link]));
    });
    strip.appendChild(list);
    var position = current > 0 ? "Rozdział " + CHAPTERS[current].num + " z " + steps.length : "Pasek próbny: każdy krok to rozdział";
    strip.appendChild(el("div", { class: "caption" }, [
      el("span", { text: position }),
      el("span", { text: current > 0 ? CHAPTERS[current].title : "od jasnego do ciemnego, od podstaw do szczegółów" })
    ]));
  }

  /* ---------- Page table of contents ---------- */

  function slug(text) {
    return fold(text).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 60);
  }

  function buildToc() {
    var aside = document.querySelector(".page-toc");
    var main = document.querySelector("main");
    if (!aside || !main) return;
    var heads = Array.prototype.slice.call(main.querySelectorAll("h2, .control > h3"));
    heads.forEach(function (h) { if (!h.id) h.id = slug(h.textContent); });
    if (heads.length < 2) { aside.remove(); return; }
    var list = el("ol");
    var links = heads.map(function (h) {
      var a = el("a", { href: "#" + h.id, text: h.textContent });
      list.appendChild(el("li", { class: h.tagName === "H2" ? "" : "sub" }, [a]));
      return a;
    });
    aside.textContent = "";
    aside.appendChild(el("h2", { text: "Na tej stronie" }));
    aside.appendChild(list);
    if ("IntersectionObserver" in window) {
      var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          links.forEach(function (a) { a.classList.toggle("active", a.getAttribute("href") === "#" + entry.target.id); });
        });
      }, { rootMargin: "0px 0px -75% 0px" });
      heads.forEach(function (h) { observer.observe(h); });
    }
  }

  /* ---------- Pager and colophon ---------- */

  function buildPager() {
    var pager = document.querySelector(".pager");
    if (!pager || current < 0) return;
    pager.textContent = "";
    var prev = CHAPTERS[current - 1];
    var next = CHAPTERS[current + 1];
    if (prev) pager.appendChild(el("a", { class: "prev", href: prev.file, rel: "prev" }, [el("small", { text: "Poprzedni" }), el("span", { text: (prev.num ? prev.num + ". " : "") + prev.title })]));
    if (next) pager.appendChild(el("a", { class: "next", href: next.file, rel: "next" }, [el("small", { text: "Następny" }), el("span", { text: next.num + ". " + next.title })]));
    var colophon = document.querySelector(".colophon");
    if (colophon && !colophon.textContent.trim()) colophon.textContent = "Opisuje wersję: " + MANUAL_VERSION + ".";
  }

  /* ---------- Figures ---------- */

  function wireFigures() {
    Array.prototype.forEach.call(document.querySelectorAll("img[data-local]"), function (img) {
      img.addEventListener("error", function () {
        var box = el("div", { class: "missing", text: "Brak ilustracji: " + img.getAttribute("src") });
        img.replaceWith(box);
      });
    });
    Array.prototype.forEach.call(document.querySelectorAll(".compare"), function (figure) {
      var range = figure.querySelector("input[type=range]");
      if (!range) return;
      function update() { figure.style.setProperty("--split", range.value + "%"); }
      range.addEventListener("input", update);
      update();
    });
  }

  function buildMap() {
    var map = document.querySelector(".chapter-map");
    if (!map) return;
    map.textContent = "";
    CHAPTERS.slice(1).forEach(function (chapter) {
      map.appendChild(el("li", {}, [el("a", { href: chapter.file }, [
        el("span", { class: "num", text: chapter.num }),
        el("span", {}, [el("strong", { text: chapter.title }), el("span", { text: chapter.blurb })])
      ])]));
    });
  }

  function init() {
    buildMap();
    buildSidebar();
    buildStrip();
    buildToc();
    buildPager();
    wireFigures();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
