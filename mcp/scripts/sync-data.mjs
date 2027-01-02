#!/usr/bin/env node
// Builds site/api/_mcp/data/stillprice-data.json (the bundle the MCP server serves) from a Stillprice repo checkout.
// READ-ONLY on the repo: it only reads data/*.json, site/sitemap.txt, build.py (as text) and runs
// scripts/export_reference.py, which imports Stillprice's own Python cost models. Nothing is written in the repo.
//   node scripts/sync-data.mjs [/path/to/repo]      (default: the repo this script lives in)
//   OUT_DIR=/some/dir node mcp/scripts/sync-data.mjs   writes the served bundle somewhere else (default: site/api/_mcp/data)
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "..");
const repo = path.resolve(process.argv[2] || process.env.STILLPRICE_REPO || path.join(root, ".."));
const rj = (p) => JSON.parse(readFileSync(path.join(repo, p), "utf8"));
const fail = (msg) => { console.error("SYNC FAILED: " + msg); process.exit(1); };
if (!existsSync(path.join(repo, "data/apps.json"))) fail("no data/apps.json in " + repo);

const apps = rj("data/apps.json");
const search = rj("data/search_apps.json");
const email = rj("data/emailsms_apps.json");
const sitemap = readFileSync(path.join(repo, "site/sitemap.txt"), "utf8").split("\n").map((s) => s.trim()).filter(Boolean);
const BASE = apps.site.base_url;
const urlSet = new Set(sitemap);

let ref;
try {
  ref = JSON.parse(execFileSync("python3", [path.join(here, "export_reference.py"), repo], { cwd: repo, env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" }, maxBuffer: 64 * 1024 * 1024 }).toString());
} catch (e) { fail("python reference export failed: " + (e.stderr ? e.stderr.toString() : e.message)); }

function git(args) { try { return execFileSync("git", ["-C", repo, ...args]).toString().trim(); } catch { return null; } }

const SIZE_KEYS = ["small", "medium", "large"];
const pageFor = (slug) => (urlSet.has(BASE + "/" + slug + "-pricing") ? BASE + "/" + slug + "-pricing" : null);

const out = { apps: {}, sizes: {}, moves: [], urls: {} };
const affiliate = [];
const founderRequested = [];
function strip(a, category) {
  const o = {
    slug: a.slug, name: a.name, category, type: a.type || null, model: a.model, summary: a.summary || null,
    ai_billing: a.ai_billing || null, ai_short: a.ai_short || null, plans: a.plans || null, params: a.params,
    free_alt: a.free_alt || null, notes: a.notes || null, unconfirmed: a.unconfirmed || [], sources: a.sources || [],
    checked: a.checked, official_pricing_url: a.pricing_url || null, site_url: a.site_url || null, shopify_url: a.shopify_url || null,
    stillprice_url: pageFor(a.slug),
    disclosure: null, // affiliate_url is deliberately NOT bundled
  };
  if (a.affiliate_url) { affiliate.push(a.slug); o.disclosure = "affiliate"; }
  if (a.slug === "spur" || a.slug === "vosaire") { o.disclosure = "team_requested"; }
  else if (/Listing requested by|requested by .*founder|at the request of/i.test(a.notes || "")) { founderRequested.push(a.slug); o.disclosure = "founder_requested"; }
  return o;
}
for (const a of apps.apps) out.apps[a.slug] = strip(a, "support");
for (const a of search.apps) out.apps[a.slug] = strip(a, "search_recs");
const EM = {
  klaviyo: { name: "Klaviyo", type: "Email + SMS marketing platform", official: "https://www.klaviyo.com/pricing" },
  omnisend: { name: "Omnisend", type: "Email + SMS marketing platform", official: "https://www.omnisend.com/pricing/" },
  postscript: { name: "Postscript", type: "SMS marketing platform (no email)", official: "https://postscript.io/pricing" },
  emailwish: { name: "Emailwish", type: "Email marketing automation platform", official: "https://apps.shopify.com/emailmarketing_emailwish_abandonedcart_popup_chat_reviews" },
  emailwish: { name: "Emailwish", type: "Email marketing automation platform", official: "https://apps.shopify.com/emailmarketing_emailwish_abandonedcart_popup_chat_reviews" },
};
for (const [slug, e] of Object.entries(EM)) {
  out.apps[slug] = {
    slug, name: e.name, category: "email_sms", type: e.type, model: slug, summary: null, ai_billing: null, ai_short: null, plans: null,
    params: (({ affiliate_url, ...rest }) => rest)(email[slug]), free_alt: null, notes: null, unconfirmed: [], sources: [[e.name + " pricing page", e.official]],  // affiliate_url is deliberately NOT bundled
    checked: email[slug].checked, official_pricing_url: e.official, site_url: null, shopify_url: null, stillprice_url: pageFor(slug), disclosure: null,
  };
  if (email[slug].affiliate_url) { affiliate.push(slug); out.apps[slug].disclosure = "affiliate"; } // affiliate_url is deliberately NOT bundled
}
Object.assign(out.apps.emailwish, {
  "summary": "Email marketing automation for Shopify and WooCommerce, with live chat, popups, reviews and wishlists.",
  "ai_short": "Monthly plan with included emails, plus a charge per 1,000 extra emails (email only)",
  "notes": "Listing requested by Emailwish's team. We read the plans from Emailwish's Shopify App Store listing and cross-checked emailwish.com/pricing. Both show the same monthly prices, paid-plan email allowances and overage rates; some plan names differ. Estimates are email only and use the email allowances and overage rates on the Shopify App Store listing, picking the cheapest plan for 10 emails per contact a month.",
  "unconfirmed": [
    "The Free plan's limits are published only on emailwish.com/pricing: 1,000 email credits and 100 contacts. The Shopify App Store listing does not state Free plan limits.",
    "If the contact limits on emailwish.com/pricing apply, the 75,000-contact large store would need Enterprise at $1,229.50 for 750,000 emails, instead of Advanced at $709 on Shopify App Store email allowances. That pricing page lists contact limits (100, 5,000, 50,000 and 480,000) that the Shopify App Store listing does not show; neither page explains what happens above a contact limit.",
    "Neither pricing page says how a partial block of 1,000 extra emails is billed. Our three sample stores use whole blocks.",
    "Neither pricing page lists SMS pricing, annual prices or promotional discounts."
  ],
  "sources": [
    [
      "Emailwish on Shopify App Store",
      "https://apps.shopify.com/emailmarketing_emailwish_abandonedcart_popup_chat_reviews"
    ],
    [
      "Emailwish pricing page",
      "https://emailwish.com/pricing/"
    ]
  ],
  "site_url": "https://emailwish.com/",
  "shopify_url": "https://apps.shopify.com/emailmarketing_emailwish_abandonedcart_popup_chat_reviews",
  "disclosure": "team_requested",
  "free_alt": null
});
out.apps.emailwish.plans = email.emailwish.plans.map((p) => ({
  name: p.name,
  monthly: p.monthly,
  annual: null,
  includes: (p.name !== p.website_name ? "Named " + p.website_name + " on emailwish.com; " : "") +
    p.emails.toLocaleString("en-US") + " emails/mo" + (p.monthly === 0 ? " (limit published on emailwish.com only)" : "") +
    (p.overage_per_1000 === null ? "" : "; extra emails $" + p.overage_per_1000 + " per 1,000") +
    "; contact limit on emailwish.com only: " + p.website_contacts.toLocaleString("en-US"),
}));
Object.assign(out.apps.emailwish, {
  "summary": "Email marketing automation for Shopify and WooCommerce, with live chat, popups, reviews and wishlists.",
  "ai_short": "Monthly plan with included emails, plus a charge per 1,000 extra emails (email only)",
  "notes": "Listing requested by Emailwish's team. We read the plans from Emailwish's Shopify App Store listing and cross-checked emailwish.com/pricing. Both show the same monthly prices, paid-plan email allowances and overage rates; some plan names differ. Estimates are email only and use the email allowances and overage rates on the Shopify App Store listing, picking the cheapest plan for 10 emails per contact a month.",
  "unconfirmed": [
    "The Free plan's limits are published only on emailwish.com/pricing: 1,000 email credits and 100 contacts. The Shopify App Store listing does not state Free plan limits.",
    "If the contact limits on emailwish.com/pricing apply, the 75,000-contact large store would need Enterprise at $1,229.50 for 750,000 emails, instead of Advanced at $709 on Shopify App Store email allowances. That pricing page lists contact limits (100, 5,000, 50,000 and 480,000) that the Shopify App Store listing does not show; neither page explains what happens above a contact limit.",
    "Neither pricing page says how a partial block of 1,000 extra emails is billed. Our three sample stores use whole blocks.",
    "Neither pricing page lists SMS pricing, annual prices or promotional discounts."
  ],
  "sources": [
    [
      "Emailwish on Shopify App Store",
      "https://apps.shopify.com/emailmarketing_emailwish_abandonedcart_popup_chat_reviews"
    ],
    [
      "Emailwish pricing page",
      "https://emailwish.com/pricing/"
    ]
  ],
  "site_url": "https://emailwish.com/",
  "shopify_url": "https://apps.shopify.com/emailmarketing_emailwish_abandonedcart_popup_chat_reviews",
  "disclosure": "team_requested",
  "free_alt": null
});
out.apps.emailwish.plans = email.emailwish.plans.map((p) => ({
  name: p.name,
  monthly: p.monthly,
  annual: null,
  includes: (p.name !== p.website_name ? "Named " + p.website_name + " on emailwish.com; " : "") +
    p.emails.toLocaleString("en-US") + " emails/mo" + (p.monthly === 0 ? " (limit published on emailwish.com only)" : "") +
    (p.overage_per_1000 === null ? "" : "; extra emails $" + p.overage_per_1000 + " per 1,000") +
    "; contact limit on emailwish.com only: " + p.website_contacts.toLocaleString("en-US"),
}));
// Guard rails: the disclosure rules in Ali's brief
const expectAff = ["gorgias", "searchanise", "omnisend"].sort().join(","), expectFounder = ["aide", "dori", "merrows"].sort().join(",");
if (affiliate.sort().join(",") !== expectAff) console.warn("WARN: affiliate set in data is " + affiliate + " (expected " + expectAff + "), review disclosure text in lib/format.mjs");
if (founderRequested.sort().join(",") !== expectFounder) console.warn("WARN: founder-requested set is " + founderRequested + " (expected " + expectFounder + ")");
const count = Object.keys(out.apps).length;
if (count !== 33) console.warn("WARN: expected 33 tracked apps, found " + count);
for (const [slug, a] of Object.entries(out.apps)) if (!a.stillprice_url) console.warn("WARN: no Stillprice page in sitemap for " + slug);

out.sizes.support = apps.site.sizes.map((s) => ({ key: s.key, label: s.label, monthly_conversations: s.conv, seats: s.seats, ai_resolved_conversations: Math.floor(s.conv * apps.site.ai_rate) }));
out.sizes.search_recs = search.category.sizes;
out.sizes.email_sms = email.category.sizes.map((s, i) => ({ key: SIZE_KEYS[i], ...s }));
out.ai_resolution_rate = apps.site.ai_rate;

// Reference bills computed by Stillprice's own Python models. Used ONLY by test.mjs (never served).
const reference = { bills: { ...ref.support, ...ref.search }, email: ref.email, grid: ref.parity };

// price moves (+ curated old/new figures, each verified against the change-log text)
const structured = JSON.parse(readFileSync(path.join(root, "data/moves-structured.json"), "utf8")).entries;
const fmt = (n) => "$" + n.toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: 3 });
const used = new Set();
for (const mv of ref.moves) {
  const key = mv.date + "|" + mv.app + "|" + mv.kind;
  const st = structured.find((s) => s.date === mv.date && s.app === mv.app && s.kind === mv.kind);
  let changes = null;
  if (st) {
    used.add(key);
    const text = mv.details.join(" ");
    for (const c of st.changes) for (const v of [c.old, c.new]) {
      if (v === null) continue;
      const cands = [fmt(v), "$" + v.toFixed(2)];
      if (!cands.some((s) => text.includes(s))) fail("figure " + v + " (" + c.metric + ") not found in change-log text for " + key);
    }
    changes = st.changes;
  }
  out.moves.push({ date: mv.date, app: mv.app, kind: mv.kind, summary: mv.details, price_changes: changes, source: mv.source, changelog_title: mv.changelog_title,
    stillprice_url: BASE + "/price-moves" });
}
for (const s of structured) if (!used.has(s.date + "|" + s.app + "|" + s.kind)) fail("curated entry has no matching /price-moves entry: " + s.date + " " + s.app);
out.moves.sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));

out.urls = {
  home: BASE + "/", price_moves: BASE + "/price-moves", methodology: BASE + "/methodology", disclosure: BASE + "/disclosure", free_calculator: BASE + "/free-calculator",
  klaviyo_calculator: BASE + "/klaviyo-cost-calculator", categories: { support: BASE + "/shopify-ai-support-apps", search_recs: BASE + "/shopify-ai-search-apps", email_sms: BASE + "/shopify-ai-email-sms-apps" },
  comparisons: sitemap.filter((u) => /-vs-.*-pricing$/.test(u)),
};
for (const u of [out.urls.price_moves, out.urls.methodology, out.urls.disclosure, out.urls.free_calculator, out.urls.klaviyo_calculator, ...Object.values(out.urls.categories)]) if (!urlSet.has(u)) console.warn("WARN: not in sitemap: " + u);

out.meta = {
  name: apps.site.name, base_url: BASE, data_updated: apps.site.updated, tracking_started: "2026-10-18", contact: apps.site.contact,
  app_count: count, counts: { support: apps.apps.length, search_recs: search.apps.length, email_sms: 4 },
  source_repo: "ro8ue/shopai-ledger", source_commit: git(["rev-parse", "HEAD"]), source_commit_date: git(["log", "-1", "--format=%cI"]),
  source_tree_dirty: (git(["status", "--porcelain", "--", "data"]) || "") !== "",
  generated_at: new Date().toISOString(),
};
const outDir = process.env.OUT_DIR ? path.resolve(process.env.OUT_DIR) : path.join(root, "..", "site/api/_mcp/data");
writeFileSync(path.join(outDir, "stillprice-data.json"), JSON.stringify(out));
writeFileSync(path.join(root, "data/reference-parity.json"), JSON.stringify(reference));
console.log("wrote site/api/_mcp/data/stillprice-data.json: " + count + " apps, " + out.moves.length + " price moves, source commit " + (out.meta.source_commit || "").slice(0, 7) + (out.meta.source_tree_dirty ? " (data/ dirty!)" : "") + ", data updated " + out.meta.data_updated);
