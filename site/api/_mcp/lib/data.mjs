// Loads the bundled Stillprice data and offers lookups + verified sample bills. Read-only.
import bundle from "../data/stillprice-data.json" with { type: "json" };
import { supportBill, searchBill, klaviyoBill, omnisendBill, postscriptBill, emailwishBill, fmtMoney } from "./models.mjs";

export const DATA = bundle;
export const APPS = Object.values(bundle.apps);
export const BY_SLUG = bundle.apps;
export const CATEGORIES = ["support", "email_sms", "search_recs"];
export const CATEGORY_LABEL = { support: "AI customer support", email_sms: "Email & SMS marketing", search_recs: "Search & product recommendations" };
export const SIZE_KEYS = ["small", "medium", "large"];

const norm = (s) => String(s).toLowerCase().replace(/&/g, "and").replace(/[^a-z0-9]+/g, "");
const ALIASES = {
  fin: "intercom-fin", intercom: "intercom-fin", finai: "intercom-fin", hubspot: "hubspot-service-hub", servicehub: "hubspot-service-hub",
  inbox: "shopify-inbox", shopifyinbox: "shopify-inbox", reamaze: "reamaze", sbhelpdesk: "helpcenter", helpdesk: "helpcenter", siena: "siena-ai",
  lyro: "tidio", searchanddiscovery: "shopify-search-discovery", shopifysearch: "shopify-search-discovery", shopifysearchanddiscovery: "shopify-search-discovery",
  boost: "boost-ai-search", boostaisearch: "boost-ai-search", athos: "klevu", athoscommerce: "klevu", instantsearch: "fast-simon", fastsimon: "fast-simon",
  limespot: "limespot", rebuyengine: "rebuy", zendesksuite: "zendesk",
};
const INDEX = [];
for (const a of APPS) {
  const names = new Set([a.slug, a.name, a.name.replace(/\s*\(.*?\)\s*/g, " ")]);
  for (const x of names) INDEX.push([norm(x), a.slug]);
}
export function resolveApp(query, categoryHint) {
  const q = norm(query);
  if (!q) return { error: "Empty app name." };
  const exact = INDEX.filter(([k]) => k === q).map(([, s]) => s);
  if (exact.length) return { app: BY_SLUG[exact[0]] };
  if (ALIASES[q] && BY_SLUG[ALIASES[q]]) return { app: BY_SLUG[ALIASES[q]] };
  let hits = new Set();
  if (q.length >= 3) for (const [k, s] of INDEX) if (k.includes(q) || (k.length >= 4 && q.includes(k))) hits.add(s);
  if (categoryHint) { const f = [...hits].filter((s) => BY_SLUG[s].category === categoryHint); if (f.length) hits = new Set(f); }
  if (hits.size === 1) return { app: BY_SLUG[[...hits][0]] };
  const list = hits.size ? [...hits] : APPS.map((a) => a.slug);
  return { error: (hits.size ? "Ambiguous app name '" : "Unknown app '") + query + "'. " + (hits.size ? "Did you mean: " : "Tracked apps: ") + list.join(", ") + "." };
}

const cache = new Map();
// Stillprice's three sample stores. Returns [{store, total, plan, math}] for small, medium, large.
export function sampleBills(app) {
  if (cache.has(app.slug)) return cache.get(app.slug);
  let bills;
  if (app.category === "support") {
    bills = DATA.sizes.support.map((s) => supportBill(app, s.monthly_conversations, s.seats, s.ai_resolved_conversations));
  } else if (app.category === "search_recs") {
    bills = DATA.sizes.search_recs.map((s, i) => searchBill(app, s, i));
  } else {
    const K = BY_SLUG.klaviyo.params, O = BY_SLUG.omnisend.params, P = BY_SLUG.postscript.params;
    bills = DATA.sizes.email_sms.map((s) => app.slug === "klaviyo" ? klaviyoBill(K, s.contacts, s.sms, "email", "tollfree")
      : app.slug === "omnisend" ? omnisendBill(O, s.contacts, s.sms) : app.slug === "emailwish" ? emailwishBill(app.params, s.contacts, s.emails) : postscriptBill(P, s.sms));
  }
  const out = bills.map((b, i) => ({ size: SIZE_KEYS[i], total: b.total, plan: b.plan, math: b.math }));
  cache.set(app.slug, out);
  return out;
}

export function sizeDefinitions(category) {
  if (category === "support") return DATA.sizes.support.map((s) => ({ size: s.key, monthly_conversations: s.monthly_conversations, seats: s.seats, ai_resolved_conversations: s.ai_resolved_conversations,
    assumption: "AI resolves " + Math.round(DATA.ai_resolution_rate * 100) + "% of conversations" }));
  if (category === "search_recs") return DATA.sizes.search_recs.map((s) => ({ size: s.key, products: s.products, monthly_sessions: s.sessions, monthly_orders: s.orders, monthly_revenue_usd: s.revenue, monthly_search_requests: s.requests }));
  return DATA.sizes.email_sms.map((s) => ({ size: s.key, active_profiles: s.contacts, emails_per_month: s.emails, sms_subscribers: s.sms_subs, us_sms_per_month: s.sms,
    assumption: "about 10 emails per contact a month, SMS subscribers are 20% of the list, 6 single-segment US texts per subscriber a month, toll-free sending, no MMS" }));
}

export const DISCLOSURE_TEXT = {
  affiliate: "Affiliate disclosure: Stillprice earns a commission if you sign up to this app through a Stillprice affiliate link. That never changes the prices shown, the math, or the sort order (always by estimated cost), and Stillprice's official-pricing links carry no affiliate code. https://stillprice.com/disclosure",
  founder_requested: "Listing disclosure: this app is listed on Stillprice at the request of its founder. Stillprice checked every number on the vendor's official pricing page itself.",
  team_requested: "Listing disclosure: listing requested by Emailwish's team. It is not an affiliate. Stillprice checked every number on the vendor's official pricing pages itself.",
};
export function disclosureFor(app) {
  if (app.disclosure === "team_requested" && app.slug === "spur") return "Listing disclosure: listing requested by Spur's team. It is not an affiliate. Stillprice checked every number on the vendor's official pricing pages itself.";
  if (app.disclosure === "team_requested" && app.slug === "vosaire") return "Listing disclosure: Listing requested by Vosaire's team. It is not an affiliate. Stillprice checked every number on the vendor's official pricing pages itself.";
  return app.disclosure ? DISCLOSURE_TEXT[app.disclosure] : null;
 }

export function mechanicsFor(app) {
  if (app.category === "email_sms") {
    const p = app.params;
    if (app.slug === "klaviyo") return "Email is priced by active profiles (Stillprice sample sizes: " + Object.entries(p.email_plan).map(([k, v]) => fmtMoney(v) + " at " + Number(k).toLocaleString("en-US")).join(", ") + " profiles on the Email plan). US SMS is a separate monthly spend tier, with credits at " + p.us_tollfree_ratio + " per US toll-free text. Email-only and Email + SMS bills are both modelled.";
    if (app.slug === "omnisend") return "Standard (email only) or Pro (required for SMS) plans priced by contacts, plus SMS at per-text rates that fall as monthly spend rises (" + p.sms_rates.map((r) => "$" + r[1]).join(" → ") + " per text). Prices are list prices, excluding the 30% first-3-months intro promo.";
    if (app.slug === "emailwish") return "Email only. Each plan includes a monthly number of emails; paid plans charge per 1,000 extra emails: " + p.plans.map((x) => x.name + " " + fmtMoney(x.monthly) + "/mo (" + Number(x.emails).toLocaleString("en-US") + " emails" + (x.overage_per_1000 === null ? "" : ", then $" + x.overage_per_1000 + " per 1,000 extra") + ")").join(", ") + ".";
    return "SMS only (no email). Starter, Growth and Professional plans combine a base fee, a per-message rate ($" + Object.values(p.plans).map((x) => x[1]).join(" / $") + ") and an average US carrier fee of $" + p.carrier_sms + " per text, with a plan minimum where one applies. The optional AI plan is +$" + p.ai_plan + "/mo.";
  }
  return app.ai_short || app.ai_billing || app.summary || null;
}
export function caveatsFor(app) {
  const c = [];
  if (app.slug === "vosaire") c.push("Vosaire also works as a helpdesk. According to Vosaire's team, when a shopper asks for a person, the AI hands the chat to the store's team, who reply from a shared inbox or from a link in their email. A store can add up to 20 team members at no extra cost, and replies written by the team don't use AI replies. There are no seat fees. Meta charges its own WhatsApp fees directly to the store. Order updates, back-in-stock messages and cart reminders don't use AI replies. Unused AI replies don't carry over; the count resets on the 1st of each month. Pro, with 15,000 AI replies, is Vosaire's largest Shopify plan today.");
  if (app.notes) c.push(app.notes);
  if (app.unconfirmed && app.unconfirmed.length) c.push("Not fully confirmed: " + app.unconfirmed.join("; "));
  if (app.free_alt) c.push("Free alternative: " + app.free_alt);
  if (app.category === "email_sms") c.push("Prices are monthly list prices in USD, with no tax, promos or optional AI add-ons.");
  if (app.slug === "postscript") c.push("Postscript is SMS only. Its bill is not like-for-like with Klaviyo or Omnisend email + SMS.");
  if (app.slug === "emailwish") c.push("Emailwish is priced as email only. Its bill is not like-for-like with Klaviyo or Omnisend email + SMS.");
  return c;
}
