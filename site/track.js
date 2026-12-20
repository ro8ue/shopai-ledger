/* Stillprice event tracking. No cookies, no PII beyond what the visitor types into the price-alert box.
   Events (all driven by data attributes):
     partner_click        <a data-track-event="partner_click" data-track-app="gorgias" data-track-link="affiliate|official|shopify_listing">
     calculator_interact  <div data-track-event="calculator_interact" data-track-app="free-calculator"> (input/change inside, debounced)
     price_alert_signup   <form data-price-alert data-track-event="price_alert_signup" data-track-app="gorgias" data-track-scope="app|comparison|calculator">
   Events are forwarded to whichever of window.umami, window.va (Vercel Web Analytics), window.gtag, window.plausible and
   window.dataLayer exist. With none loaded this script does nothing and never throws. */
(function () {
  "use strict";
  var MAX_CALC = 20, calcSent = 0;

  function clip(v, n) { return String(v == null ? "" : v).slice(0, n || 120); }

  function send(name, props) {
    props = props || {};
    props.page = location.pathname;
    try { if (window.umami && typeof window.umami.track === "function") window.umami.track(name, props); } catch (e) {}
    try { if (typeof window.va === "function") window.va("event", { name: name, data: props }); } catch (e) {}
    try { if (typeof window.gtag === "function") window.gtag("event", name, props); } catch (e) {}
    try { if (typeof window.plausible === "function") window.plausible(name, { props: props }); } catch (e) {}
    try { if (Array.isArray(window.dataLayer)) window.dataLayer.push({ event: name, stillprice: props }); } catch (e) {}
  }
  window.stillpriceTrack = send;

  function closest(el, sel) {
    while (el && el.nodeType === 1) { if (el.matches && el.matches(sel)) return el; el = el.parentNode; }
    return null;
  }

  // partner_click: explicit data attributes, with a rel=sponsored fallback so a new affiliate link is never missed.
  document.addEventListener("click", function (ev) {
    var a = closest(ev.target, "a[href]");
    if (!a) return;
    var ev_name = a.getAttribute("data-track-event");
    var sponsored = /(^|\s)sponsored(\s|$)/.test(a.getAttribute("rel") || "");
    if (ev_name !== "partner_click" && !sponsored) return;
    if (!/^https?:/.test(a.href) || a.host === location.host) return;
    send("partner_click", {
      app: clip(a.getAttribute("data-track-app") || a.host, 80),
      link_type: clip(a.getAttribute("data-track-link") || (sponsored ? "affiliate" : "official"), 20),
      dest: clip(a.host, 80),
      label: clip((a.textContent || "").replace(/\s+/g, " ").trim(), 80)
    });
  }, true);

  // calculator_interact: debounced, capped per page view.
  var timers = [];
  function watchCalc(box) {
    var t;
    function fire() {
      if (calcSent >= MAX_CALC) return;
      calcSent++;
      send("calculator_interact", { app: clip(box.getAttribute("data-track-app") || "calculator", 80) });
    }
    function onChange() { clearTimeout(t); t = setTimeout(fire, 800); }
    box.addEventListener("input", onChange);
    box.addEventListener("change", onChange);
  }

  // price_alert_signup: progressive enhancement. The form posts to /api/price-alert and works without JS too.
  function watchForm(form) {
    var msg = form.querySelector(".pa-msg");
    var btn = form.querySelector("button[type=submit]");
    function say(text, bad) {
      if (!msg) return;
      msg.textContent = text;
      msg.className = "pa-msg" + (bad ? " bad" : " ok");
    }
    form.addEventListener("submit", function (ev) {
      if (!window.fetch) return; // native POST fallback
      ev.preventDefault();
      var email = (form.elements.email && form.elements.email.value || "").trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { say("Enter a valid email address.", true); return; }
      if (btn) btn.disabled = true;
      say("Sending...");
      var body = {};
      for (var i = 0; i < form.elements.length; i++) {
        var el = form.elements[i];
        if (el.name) body[el.name] = el.value;
      }
      fetch(form.getAttribute("action") || "/api/price-alert", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify(body)
      }).then(function (r) {
        return r.json().then(function (j) { return { ok: r.ok && j && j.ok, j: j }; }, function () { return { ok: false, j: null }; });
      }).then(function (res) {
        if (res.ok) {
          say("Done. We will email you when this changes.");
          form.setAttribute("data-done", "1");
          send(form.getAttribute("data-track-event") || "price_alert_signup", {
            app: clip(form.getAttribute("data-track-app") || body.app, 80),
            scope: clip(form.getAttribute("data-track-scope") || body.scope, 20)
          });
        } else {
          if (btn) btn.disabled = false;
          say((res.j && res.j.error) || "Something went wrong. Please try again.", true);
        }
      }).catch(function () {
        if (btn) btn.disabled = false;
        say("Network error. Please try again.", true);
      });
    });
  }

  function init() {
    var calcs = document.querySelectorAll('[data-track-event="calculator_interact"]');
    for (var i = 0; i < calcs.length; i++) watchCalc(calcs[i]);
    var forms = document.querySelectorAll("form[data-price-alert]");
    for (var j = 0; j < forms.length; j++) watchForm(forms[j]);
    // No-JS fallback lands back on the page with ?alert=ok|error
    try {
      var q = new URLSearchParams(location.search).get("alert");
      var m = document.querySelector("form[data-price-alert] .pa-msg");
      if (q && m) { m.textContent = q === "ok" ? "Done. We will email you when this changes." : "That did not work. Check the email address and try again."; m.className = "pa-msg " + (q === "ok" ? "ok" : "bad"); if (q === "ok") send("price_alert_signup", { app: "noscript" }); }
    } catch (e) {}
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
