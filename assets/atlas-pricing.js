/* Atlas prices on readark.eu: the one place to set them (English and Turkish pages both read this file).
   null = not decided yet; the page then shows "Price coming soon" / "Fiyat yakında".
   A number is the monthly price in `currency`, e.g. 12 or 12.5 (individual: per person, business: per seat).
   Checkout itself is priced in Paddle (PADDLE_PRICE_SEAT in the Atlas licensing service); keep the two in step. */
window.ATLAS_PRICES = {
  currency: "EUR",
  individual: null,
  business: null
};

(function () {
  var p = window.ATLAS_PRICES || {};
  var locale = document.documentElement.lang === "tr" ? "tr-TR" : "en-IE";
  var els = document.querySelectorAll("[data-price]");
  for (var i = 0; i < els.length; i++) {
    var el = els[i];
    var v = p[el.getAttribute("data-price")];
    if (typeof v !== "number" || !(v >= 0)) continue;
    var whole = Math.round(v) === v;
    el.textContent = new Intl.NumberFormat(locale, {
      style: "currency", currency: p.currency || "EUR",
      minimumFractionDigits: whole ? 0 : 2, maximumFractionDigits: 2
    }).format(v);
    var plan = el.closest(".plan");
    if (plan) plan.classList.add("has-price");
  }
})();
