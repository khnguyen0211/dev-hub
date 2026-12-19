/* dev-hub developer guide: theme and language switches, section tracking, search over sections, copy buttons,
   diagram zoom, mobile menu. No dependency; works from file:// and offline. */
(function () {
  "use strict";
  var doc = document.documentElement;
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var store = {
    get: function (k, d) { try { return localStorage.getItem(k) || d; } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode: keep it in memory */ } }
  };

  /* ---- theme: light, dark or the system's ---- */
  var media = window.matchMedia("(prefers-color-scheme: dark)");
  function applyTheme(pref) {
    var dark = pref === "dark" || (pref === "system" && media.matches);
    doc.setAttribute("data-theme", dark ? "dark" : "light");
    doc.setAttribute("data-theme-pref", pref);
    $$("[data-theme-set]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.themeSet === pref)); });
  }
  $$("[data-theme-set]").forEach(function (b) {
    b.addEventListener("click", function () { store.set("dh-guide-theme", b.dataset.themeSet); applyTheme(b.dataset.themeSet); });
  });
  media.addEventListener("change", function () { applyTheme(doc.getAttribute("data-theme-pref") || "system"); });
  applyTheme(doc.getAttribute("data-theme-pref") || "system");

  /* ---- language: EN or VI ---- */
  var search = $("[data-search]");
  var placeholders = { en: "Search the guide…", vi: "Tìm trong tài liệu…" };
  function applyLang(lang) {
    doc.setAttribute("data-lang", lang);
    doc.setAttribute("lang", lang);
    $$("[data-lang-set]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.langSet === lang)); });
    if (search) { search.placeholder = placeholders[lang]; search.setAttribute("aria-label", placeholders[lang]); }
    updateCrumb();
    if (search && search.value) { filter(search.value); }
  }
  $$("[data-lang-set]").forEach(function (b) {
    b.addEventListener("click", function () { store.set("dh-guide-lang", b.dataset.langSet); applyLang(b.dataset.langSet); });
  });

  /* ---- where am I: active section and sub-heading in the rail, crumb in the top bar ---- */
  var sections = $$("main > section");
  var subheads = $$("main h3[id]");
  var current = { sec: null, sub: null };
  function visibleText(el) {
    var lang = doc.getAttribute("data-lang");
    var clone = el.cloneNode(true);
    $$('[lang]:not([lang="' + lang + '"])', clone).forEach(function (n) { n.remove(); });
    $$(".tier", clone).forEach(function (n) { n.remove(); });
    return clone.textContent.replace(/\s+/g, " ").trim();
  }
  function updateCrumb() {
    var crumb = $("[data-crumb]");
    if (!crumb || !current.sec) { return; }
    var title = $("h2", current.sec);
    var text = title ? visibleText(title) : "";
    if (current.sub) { text += "  /  " + visibleText(current.sub); }
    crumb.textContent = text;
  }
  function track() {
    var line = window.innerHeight * 0.28;
    var sec = sections[0], sub = null;
    sections.forEach(function (s) { if (s.getBoundingClientRect().top <= line) { sec = s; } });
    subheads.forEach(function (h) { if (sec.contains(h) && h.getBoundingClientRect().top <= line) { sub = h; } });
    if (sec !== current.sec || sub !== current.sub) {
      current = { sec: sec, sub: sub };
      $$(".nav-sec").forEach(function (li) { li.classList.toggle("active", $("[data-sec]", li).getAttribute("href") === "#" + sec.id); });
      $$("[data-sub]").forEach(function (a) { a.classList.toggle("active", !!sub && a.getAttribute("href") === "#" + sub.id); });
      updateCrumb();
      var active = $(".nav-sec.active");
      var rail = $("[data-rail]");
      if (active && rail && !rail.classList.contains("searching")) {
        var r = active.getBoundingClientRect(), rr = rail.getBoundingClientRect();
        if (r.top < rr.top || r.bottom > rr.bottom) { active.scrollIntoView({ block: "nearest" }); }
      }
    }
    $("[data-top]").classList.toggle("show", window.scrollY > 900);
  }
  var ticking = false;
  window.addEventListener("scroll", function () {
    if (!ticking) { ticking = true; requestAnimationFrame(function () { ticking = false; track(); }); }
  }, { passive: true });

  /* ---- search: keeps the sections and sub-headings whose text holds every word ---- */
  var index = null;
  function buildIndex() {
    index = {};
    sections.forEach(function (s) { index[s.id] = { en: null, vi: null, el: s }; });
  }
  function textOf(id) {
    var lang = doc.getAttribute("data-lang");
    if (!index[id][lang]) { index[id][lang] = visibleText(index[id].el).toLowerCase(); }
    return index[id][lang];
  }
  function filter(q) {
    if (!index) { buildIndex(); }
    var words = q.toLowerCase().split(/\s+/).filter(Boolean);
    var rail = $("[data-rail]");
    rail.classList.toggle("searching", words.length > 0);
    $$(".nav-sec").forEach(function (li) {
      var id = $("[data-sec]", li).getAttribute("href").slice(1);
      var hit = words.every(function (w) { return textOf(id).indexOf(w) >= 0; });
      li.classList.toggle("hidden", words.length > 0 && !hit);
      $$("[data-sub]", li).forEach(function (a) {
        var h = document.getElementById(a.getAttribute("href").slice(1));
        var block = h ? sectionSlice(h) : "";
        a.parentNode.classList.toggle("hidden", words.length > 0 && !words.every(function (w) { return block.indexOf(w) >= 0; }));
      });
    });
    $$(".nav-group").forEach(function (g) { g.classList.toggle("hidden", !$(".nav-sec:not(.hidden)", g)); });
  }
  function sectionSlice(h) {
    var parts = [visibleText(h)];
    for (var n = h.nextElementSibling; n && n.tagName !== "H3"; n = n.nextElementSibling) { parts.push(visibleText(n)); }
    return parts.join(" ").toLowerCase();
  }
  if (search) {
    search.addEventListener("input", function () { filter(search.value); });
    search.addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        var first = $(".nav-subs li:not(.hidden) a", $(".nav-sec:not(.hidden)")) || $(".nav-sec:not(.hidden) [data-sec]");
        if (first) { first.click(); }
      } else if (e.key === "Escape") { search.value = ""; filter(""); search.blur(); }
    });
  }
  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement !== search && !/input|textarea/i.test(document.activeElement.tagName)) {
      e.preventDefault(); if (search) { search.focus(); }
    }
  });

  /* ---- copy buttons on code blocks ---- */
  $$(".code").forEach(function (block) {
    var cap = $(".cap", block);
    if (!cap) { return; }
    var btn = document.createElement("button");
    btn.type = "button"; btn.className = "copy"; btn.textContent = "copy";
    btn.addEventListener("click", function () {
      var text = $("pre", block).innerText;
      var done = function () { btn.textContent = "copied"; btn.classList.add("done"); setTimeout(function () { btn.textContent = "copy"; btn.classList.remove("done"); }, 1400); };
      if (navigator.clipboard) { navigator.clipboard.writeText(text).then(done, function () { selectText($("pre", block)); }); }
      else { selectText($("pre", block)); }
    });
    cap.appendChild(btn);
  });
  function selectText(el) { var r = document.createRange(); r.selectNodeContents(el); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }

  /* ---- diagram zoom ---- */
  var dialog = $("[data-zoom-dialog]");
  $$("[data-zoom]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var svg = $(".dgm", btn.parentNode).cloneNode(true);
      svg.removeAttribute("id");
      var body = $("[data-zoom-body]");
      body.innerHTML = ""; body.appendChild(svg);
      var cap = $("figcaption", btn.parentNode);
      if (cap) { body.appendChild(cap.cloneNode(true)); }
      dialog.showModal();
    });
  });
  $("[data-zoom-close]").addEventListener("click", function () { dialog.close(); });
  dialog.addEventListener("click", function (e) { if (e.target === dialog) { dialog.close(); } });

  /* ---- mobile menu and back to top ---- */
  $("[data-menu]").addEventListener("click", function () { document.body.classList.toggle("menu-open"); });
  $("[data-scrim]").addEventListener("click", function () { document.body.classList.remove("menu-open"); });
  $$(".rail a").forEach(function (a) { a.addEventListener("click", function () { document.body.classList.remove("menu-open"); }); });
  $("[data-top]").addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });

  applyLang(doc.getAttribute("data-lang") || "en");
  track();
})();
