/* Stillprice event tracking. No cookies, no PII beyond what the visitor types into the price-alert box.
   Events (all driven by data attributes):
     partner_click        <a data-track-event="partner_click" data-track-app="gorgias" data-track-link="affiliate|official|shopify_listing">
     calculator_interact  <div data-track-event="calculator_interact" data-track-app="free-calculator"> (input/change inside, debounced)
     price_alert_signup   <form data-price-alert data-track-event="price_alert_signup" data-track-app="gorgias" data-track-scope="app|comparison|calculator">
     badge_copy           <button data-track-event="badge_copy" data-track-app="gorgias" data-track-variant="dark|light" data-copy-code="...">
     receipt_download     fired via window.stillpriceTrack on Real Bill Receipt PNG download
     receipt_copy         fired via window.stillpriceTrack on Real Bill Receipt share text copy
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


  // badge_copy: one-click copy for the Pricing Verified by Stillprice embed snippet.
  function watchBadgeCopy(btn) {
    btn.addEventListener("click", function () {
      var code = btn.getAttribute("data-copy-code") || "";
      var box = closest(btn, ".badge-embed");
      var pre = box && box.querySelector("code.badge-code");
      if (pre && code) pre.textContent = code;
      var msg = box && box.querySelector(".badge-msg");
      function done(ok) {
        if (msg) msg.textContent = ok ? "Copied embed HTML." : "Select the HTML snippet above to copy.";
        if (ok) {
          send("badge_copy", {
            app: clip(btn.getAttribute("data-track-app") || "badge", 80),
            variant: clip(btn.getAttribute("data-track-variant") || "dark", 20)
          });
        }
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(code).then(function () { done(true); }, function () { done(false); });
      } else {
        try {
          var ta = document.createElement("textarea");
          ta.value = code; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
          document.body.appendChild(ta); ta.select();
          var ok = document.execCommand("copy");
          document.body.removeChild(ta);
          done(!!ok);
        } catch (e) { done(false); }
      }
    });
  }

  // /verified-badge: the app picker swaps the embed snippet, copy buttons and preview links.
  function initBadgePicker() {
    var sel = document.getElementById("vb-app");
    if (!sel) return;
    var box = closest(sel, ".badge-embed");
    function apply() {
      var opt = sel.options[sel.selectedIndex];
      if (!opt) return;
      var dark = opt.getAttribute("data-dark") || "";
      var light = opt.getAttribute("data-light") || "";
      var url = opt.getAttribute("data-url") || "";
      var pre = box && box.querySelector("code.badge-code");
      if (pre) pre.textContent = dark;
      var btns = box ? box.querySelectorAll('button[data-track-event="badge_copy"]') : [];
      for (var i = 0; i < btns.length; i++) {
        btns[i].setAttribute("data-copy-code", btns[i].getAttribute("data-track-variant") === "light" ? light : dark);
        btns[i].setAttribute("data-track-app", sel.value);
      }
      if (box) box.setAttribute("data-badge-app", sel.value);
      var dest = document.getElementById("vb-dest");
      if (dest && url) { dest.setAttribute("href", url); dest.textContent = url; }
      var links = [document.getElementById("vb-link-dark"), document.getElementById("vb-link-light")];
      for (var j = 0; j < links.length; j++) if (links[j] && url) links[j].setAttribute("href", url);
      var msg = box && box.querySelector(".badge-msg");
      if (msg) msg.textContent = "";
    }
    sel.addEventListener("change", apply);
    apply();
  }

  function init() {
    var calcs = document.querySelectorAll('[data-track-event="calculator_interact"]');
    for (var i = 0; i < calcs.length; i++) watchCalc(calcs[i]);
    var forms = document.querySelectorAll("form[data-price-alert]");
    for (var j = 0; j < forms.length; j++) watchForm(forms[j]);
    var copies = document.querySelectorAll('button[data-track-event="badge_copy"]');
    for (var k = 0; k < copies.length; k++) watchBadgeCopy(copies[k]);
    initBadgePicker();
    // No-JS fallback lands back on the page with ?alert=ok|error
    try {
      var q = new URLSearchParams(location.search).get("alert");
      var m = document.querySelector("form[data-price-alert] .pa-msg");
      if (q && m) { m.textContent = q === "ok" ? "Done. We will email you when this changes." : "That did not work. Check the email address and try again."; m.className = "pa-msg " + (q === "ok" ? "ok" : "bad"); if (q === "ok") send("price_alert_signup", { app: "noscript" }); }
    } catch (e) {}
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
