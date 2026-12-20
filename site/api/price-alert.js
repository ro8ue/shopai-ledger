// POST /api/price-alert  (Vercel Node serverless function, CommonJS)
// Body (JSON or form-encoded): { email, app, page, scope?, website? }  ("website" is a honeypot and must stay empty)
//
// Storage is whichever of these env vars exist (all optional, can be combined):
//   PRICE_ALERT_WEBHOOK_URL  every signup is POSTed here as JSON (Zapier, Make, Google Apps Script, Buttondown/Sheets proxy...)
//   RESEND_API_KEY           every signup is emailed to PRICE_ALERT_TO (default ali@stillprice.com) via Resend,
//                            from PRICE_ALERT_FROM (default "Stillprice <alerts@stillprice.com>", must be a verified Resend sender)
// Every signup is also written to the function log as one JSON line: {"type":"price_alert_signup",...}
// Vercel keeps runtime logs only briefly on the free plan, so set one of the env vars above for durable storage.

const EMAIL_RE = /^[^\s@]{1,64}@[^\s@]{1,255}\.[^\s@]{2,}$/;
const SLUG_RE = /^[a-z0-9][a-z0-9-]{0,79}$/i;
const SCOPES = new Set(["app", "comparison", "calculator", "category", "site"]);
const ALLOWED_HOSTS = /^(?:(?:www\.)?stillprice\.com|[a-z0-9-]+\.vercel\.app|localhost(?::\d+)?)$/i;

function parseBody(req) {
  const b = req.body;
  if (b && typeof b === "object" && !Buffer.isBuffer(b)) return b;
  if (typeof b === "string" && b.trim()) {
    try { return JSON.parse(b); } catch (e) { return Object.fromEntries(new URLSearchParams(b)); }
  }
  return {};
}

function wantsHtml(req) {
  const accept = String(req.headers.accept || "");
  const type = String(req.headers["content-type"] || "");
  return accept.includes("text/html") && !accept.includes("application/json") && type.includes("application/x-www-form-urlencoded");
}

function respond(req, res, status, payload, pagePath) {
  if (wantsHtml(req)) {
    const dest = (pagePath && pagePath.startsWith("/") && !pagePath.startsWith("//") ? pagePath.split("?")[0] : "/") + "?alert=" + (payload.ok ? "ok" : "error");
    res.statusCode = 303;
    res.setHeader("Location", dest);
    return res.end();
  }
  res.statusCode = status;
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  res.setHeader("Cache-Control", "no-store");
  return res.end(JSON.stringify(payload));
}

async function postJson(url, body, headers, timeoutMs) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), timeoutMs || 5000);
  try {
    const r = await fetch(url, { method: "POST", headers: Object.assign({ "Content-Type": "application/json" }, headers || {}), body: JSON.stringify(body), signal: ctrl.signal });
    return { ok: r.ok, status: r.status };
  } finally { clearTimeout(t); }
}

module.exports = async function handler(req, res) {
  if (req.method === "OPTIONS") { res.statusCode = 204; res.setHeader("Allow", "POST, OPTIONS"); return res.end(); }
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST, OPTIONS");
    return respond(req, res, 405, { ok: false, error: "Use POST." });
  }

  const body = parseBody(req);
  const pagePath = typeof body.page === "string" ? body.page.trim() : "";

  // Reject cross-site posts (browsers always send Origin on fetch POST; curl and no-JS posts may omit it).
  const origin = req.headers.origin;
  if (origin) {
    let host = "";
    try { host = new URL(origin).host; } catch (e) { /* invalid */ }
    if (!ALLOWED_HOSTS.test(host)) return respond(req, res, 403, { ok: false, error: "Forbidden." }, pagePath);
  }

  // Honeypot: pretend success so bots do not retry.
  if (body.website) return respond(req, res, 200, { ok: true }, pagePath);

  const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
  const app = typeof body.app === "string" ? body.app.trim() : "";
  const scope = typeof body.scope === "string" && SCOPES.has(body.scope) ? body.scope : "app";

  if (!EMAIL_RE.test(email) || email.length > 254) return respond(req, res, 400, { ok: false, error: "Enter a valid email address.", field: "email" }, pagePath);
  if (!SLUG_RE.test(app)) return respond(req, res, 400, { ok: false, error: "Missing or invalid app.", field: "app" }, pagePath);
  if (!pagePath || pagePath.length > 200 || !pagePath.startsWith("/") || pagePath.startsWith("//") || /[\s<>"']/.test(pagePath)) {
    return respond(req, res, 400, { ok: false, error: "Missing or invalid page.", field: "page" }, pagePath);
  }

  const record = {
    type: "price_alert_signup",
    email,
    app: app.toLowerCase(),
    scope,
    page: pagePath,
    at: new Date().toISOString(),
    ua: String(req.headers["user-agent"] || "").slice(0, 160),
    ref: String(req.headers.referer || "").slice(0, 200)
  };
  console.log(JSON.stringify(record));

  const hook = process.env.PRICE_ALERT_WEBHOOK_URL;
  const resendKey = process.env.RESEND_API_KEY;
  const configured = Boolean(hook || resendKey);
  const jobs = [];
  if (hook) jobs.push(postJson(hook, record).then((r) => ({ via: "webhook", ok: r.ok, status: r.status })));
  if (resendKey) {
    jobs.push(postJson("https://api.resend.com/emails", {
      from: process.env.PRICE_ALERT_FROM || "Stillprice <alerts@stillprice.com>",
      to: [process.env.PRICE_ALERT_TO || "ali@stillprice.com"],
      reply_to: email,
      subject: "Price alert signup: " + record.app,
      text: ["New price-alert signup", "", "Email: " + email, "App/page: " + record.app + " (" + scope + ")", "Page: https://stillprice.com" + pagePath, "At: " + record.at].join("\n")
    }, { Authorization: "Bearer " + resendKey }).then((r) => ({ via: "resend", ok: r.ok, status: r.status })));
  }
  const results = await Promise.all(jobs.map((j) => j.catch((err) => ({ ok: false, error: String(err && err.message || err).slice(0, 120) }))));
  for (const r of results) if (!r.ok) console.error(JSON.stringify({ type: "price_alert_delivery_failed", via: r.via, status: r.status, error: r.error, app: record.app }));

  // Fail loudly if the owner configured a destination and every one of them failed, so the visitor can retry.
  if (configured && results.every((r) => !r.ok)) {
    return respond(req, res, 502, { ok: false, error: "We could not save that just now. Please try again in a minute." }, pagePath);
  }
  return respond(req, res, 200, { ok: true }, pagePath);
};
