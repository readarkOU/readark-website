/* readark — shared behaviour: language, nav state, mobile menu, scroll reveal */
(function () {
  /* Language: the EN/TR switch (a.lang) stores the choice in atlas_lang, the same cookie
     the Atlas pages on atlas.readark.eu read (so it is written for the whole readark.eu domain). Without that cookie, a browser whose first language
     is Turkish is sent from an English page to its Turkish copy; never the other way. */
  var sw = document.querySelector("a.lang[hreflang]");
  if (sw) {
    var hasChoice = false;
    try { hasChoice = /(?:^|;\s*)atlas_lang=/.test(document.cookie); } catch (e) {}
    var pref = String((navigator.languages && navigator.languages[0]) || navigator.language || "").toLowerCase();
    /* Coming from a Turkish page (or no cookies at all) means the EN choice could not be stored: stay. */
    var fromTr = /\/tr\//.test(document.referrer) || navigator.cookieEnabled === false;
    if (!hasChoice && !fromTr && document.documentElement.lang === "en" && sw.hreflang === "tr" && pref.indexOf("tr") === 0) {
      location.replace(sw.href + location.hash);
      return;
    }
    sw.addEventListener("click", function () {
      try {
        var dom = /(^|\.)readark\.eu$/.test(location.hostname) ? "; Domain=readark.eu" : "";
        /* the older host-only cookie (before atlas.readark.eu) would shadow the shared one: drop it */
        if (dom) document.cookie = "atlas_lang=; Path=/; Max-Age=0";
        document.cookie = "atlas_lang=" + sw.hreflang + "; Path=/; Max-Age=31536000; SameSite=Lax" + dom +
          (location.protocol === "https:" ? "; Secure" : "");
      } catch (e) {}
      if (location.hash) sw.href = sw.href.split("#")[0] + location.hash;
    });
  }

  var nav = document.getElementById("nav");
  var toggle = document.getElementById("nav-toggle");
  var links = document.getElementById("nav-links");

  function onScroll() {
    if (!nav) return;
    nav.classList.toggle("is-scrolled", window.scrollY > 8);
  }
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  if (toggle && nav && links) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    links.addEventListener("click", function (e) {
      if (e.target.tagName === "A") {
        nav.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  var year = document.getElementById("year");
  if (year) year.textContent = String(new Date().getFullYear());

  var items = document.querySelectorAll(".reveal");
  if (!("IntersectionObserver" in window)) {
    items.forEach(function (el) { el.classList.add("is-visible"); });
    return;
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-visible");
        io.unobserve(entry.target);
      }
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });
  items.forEach(function (el) { io.observe(el); });
})();
