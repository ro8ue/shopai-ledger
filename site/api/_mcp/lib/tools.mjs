// The three read-only MCP tools. Every number comes from the bundled Stillprice data via lib/models.mjs.
import { DATA, APPS, BY_SLUG, CATEGORIES, CATEGORY_LABEL, SIZE_KEYS, resolveApp, sampleBills, sizeDefinitions, disclosureFor, mechanicsFor, caveatsFor, DISCLOSURE_TEXT } from "./data.mjs";
import { supportBill, searchBill, searchNeeds, aiInteractions, klaviyoBill, omnisendBill, postscriptBill, emailwishBill, fmtMoney, EMAIL_PROFILE_TIERS } from "./models.mjs";

const BASE = DATA.meta.base_url;
const usd = (x) => (x === null || x === undefined ? "not public" : fmtMoney(x));
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const ANNOT = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false };

class ToolError extends Error {}
const fail = (msg) => { throw new ToolError(msg); };

function intIn(args, key, { min = 0, max = 100000000, required = false, def } = {}) {
  let v = args[key];
  if (v === undefined || v === null) { if (required) fail("Missing required input '" + key + "'."); return def; }
  if (typeof v === "string" && v.trim() !== "" && !Number.isNaN(Number(v))) v = Number(v);
  if (typeof v !== "number" || !Number.isFinite(v)) fail("Input '" + key + "' must be a number.");
  if (v < min || v > max) fail("Input '" + key + "' must be between " + min + " and " + max + ".");
  return v;
}
function categoryArg(args) {
  if (args.category === undefined || args.category === null) return undefined;
  if (!CATEGORIES.includes(args.category)) fail("Unknown category '" + args.category + "'. Use one of: " + CATEGORIES.join(", ") + ".");
  return args.category;
}
function appRef(a) { return { name: a.name, slug: a.slug, category: a.category, type: a.type }; }
function links(a) { return { stillprice_page: a.stillprice_url, official_pricing: a.official_pricing_url, shopify_app_store: a.shopify_url || undefined }; }
function disclosuresFor(apps) {
  const out = [];
  const types = new Set(apps.map((a) => a.disclosure).filter(Boolean));
  for (const t of ["affiliate", "founder_requested", "team_requested"]) if (types.has(t)) {
    if (t === "team_requested") {
      for (const a of apps.filter((a) => a.disclosure === t)) out.push(a.name + ": " + disclosureFor(a));
      continue;
    }
    const who = apps.filter((a) => a.disclosure === t).map((a) => a.name);
    out.push(who.join(", ") + ": " + DISCLOSURE_TEXT[t]);
  }
  return out;
}
const lastChecked = (apps) => apps.map((a) => a.checked).sort().slice(-1)[0];
const comparisonPage = (a, b) => {
  const c = [BASE + "/" + a.slug + "-vs-" + b.slug + "-pricing", BASE + "/" + b.slug + "-vs-" + a.slug + "-pricing"];
  return c.find((u) => DATA.urls.comparisons.includes(u)) || null;
};
const PRICE_NOTE = "Monthly list prices in USD, hand-checked against each vendor's official pricing page; no tax, promos or custom quotes. Where a vendor does not publish a price, the figure is null (not public), never a guess.";

// ================================================================= compare_shopify_apps
const compare = {
  name: "compare_shopify_apps",
  title: "Compare Shopify app pricing",
  description: "Compare 2-5 Shopify apps side by side using Stillprice's verified small / medium / large monthly bills. Pass app names (e.g. ['Gorgias','Zipchat']) or a category ('support' = AI customer support, 'email_sms' = email & SMS marketing, 'search_recs' = search & product recommendations). Returns the real monthly bill for three sample stores, how each app bills (pricing mechanics), caveats, affiliate / listing disclosures, the date each price was last checked, and stillprice.com URLs. Covers 32 apps: 17 support, 11 search & recommendations, 4 email & SMS. Read-only.",
  inputSchema: {
    type: "object",
    properties: {
      apps: { type: "array", items: { type: "string" }, minItems: 2, maxItems: 5, description: "App names or slugs to compare, 2-5 (e.g. 'Gorgias', 'Zipchat', 'Intercom Fin', 'Klaviyo', 'Searchanise'). Fuzzy-matched." },
      category: { type: "string", enum: CATEGORIES, description: "Compare by category. With 'apps' it only disambiguates names. On its own it returns the cheapest published bills in that category." },
      store_size: { type: "string", enum: SIZE_KEYS, description: "Which sample store ranks results when only a category is given. Default 'medium'." },
      limit: { type: "integer", minimum: 2, maximum: 5, description: "With only a category: how many apps to return (2-5, default 5)." },
    },
    additionalProperties: false,
  },
  annotations: { title: "Compare Shopify app pricing", ...ANNOT },
  run(args) {
    const category = categoryArg(args);
    let apps = [];
    if (args.apps !== undefined) {
      if (!Array.isArray(args.apps)) fail("'apps' must be an array of 2-5 app names.");
      if (args.apps.length < 2 || args.apps.length > 5) fail("'apps' needs 2 to 5 names (got " + args.apps.length + ").");
      for (const q of args.apps) {
        if (typeof q !== "string") fail("Every entry in 'apps' must be a string.");
        const r = resolveApp(q, category); if (r.error) fail(r.error);
        if (!apps.includes(r.app)) apps.push(r.app);
      }
      if (apps.length < 2) fail("Those names resolve to the same app. Give 2-5 different apps.");
    } else if (category) {
      const si = Math.max(0, SIZE_KEYS.indexOf(args.store_size || "medium"));
      const limit = intIn(args, "limit", { min: 2, max: 5, def: 5 });
      apps = APPS.filter((a) => a.category === category)
        .filter((a) => sampleBills(a)[si].total !== null)
        .sort((a, b) => sampleBills(a)[si].total - sampleBills(b)[si].total).slice(0, limit);
    } else fail("Provide 'apps' (2-5 names) or a 'category' (" + CATEGORIES.join(", ") + ").");

    const cats = [...new Set(apps.map((a) => a.category))];
    const items = apps.map((a) => {
      const bills = sampleBills(a);
      const o = { ...appRef(a), sample_bills_usd_per_month: {} };
      for (const b of bills) o.sample_bills_usd_per_month[b.size] = { monthly_usd: b.total, plan: b.plan, status: b.total === null ? "not_public" : "published", how_calculated: b.math };
      o.pricing_mechanics = mechanicsFor(a);
      if (a.plans && a.category === "support") o.published_plans = a.plans;
      o.caveats = caveatsFor(a);
      o.disclosure = disclosureFor(a);
      o.last_checked = a.checked;
      o.sources = a.sources.map(([label, url]) => ({ label, url }));
      o.links = links(a);
      return o;
    });
    const cheapest = {};
    SIZE_KEYS.forEach((k, i) => {
      const priced = apps.filter((a) => sampleBills(a)[i].total !== null);
      if (!priced.length) return;
      const min = Math.min(...priced.map((a) => sampleBills(a)[i].total));
      cheapest[k] = { monthly_usd: min, apps: priced.filter((a) => sampleBills(a)[i].total === min).map((a) => a.name) };
    });
    const pages = [];
    for (let i = 0; i < apps.length; i++) for (let j = i + 1; j < apps.length; j++) { const u = comparisonPage(apps[i], apps[j]); if (u) pages.push({ apps: [apps[i].name, apps[j].name], url: u }); }
    const result = {
      apps: items,
      sample_store_definitions: Object.fromEntries(cats.map((c) => [c, sizeDefinitions(c)])),
      cheapest_published_bill: cheapest,
      comparison_pages: pages,
      category_pages: cats.map((c) => DATA.urls.categories[c]),
      disclosures: disclosuresFor(apps),
      data_last_checked: lastChecked(apps),
      note: PRICE_NOTE + (cats.length > 1 ? " These apps are in different categories, so their sample stores are not the same size. Compare within a category where you can." : ""),
      source: "Stillprice (" + BASE + "), independent Shopify app pricing tracker",
    };
    // human-readable summary
    const lines = ["Verified monthly bills (USD) for Stillprice's sample stores, data last checked " + result.data_last_checked + ":", ""];
    lines.push("| App | Small | Medium | Large |", "|---|---|---|---|");
    for (const it of items) { const b = it.sample_bills_usd_per_month; lines.push("| " + it.name + " | " + usd(b.small.monthly_usd) + " | " + usd(b.medium.monthly_usd) + " | " + usd(b.large.monthly_usd) + " |"); }
    lines.push("");
    for (const c of cats) lines.push(CATEGORY_LABEL[c] + " sample stores: " + sizeDefinitions(c).map((s) => cap(s.size) + " = " + Object.entries(s).filter(([k]) => k !== "size" && k !== "assumption").map(([k, v]) => (k === "seats" ? v + (v === 1 ? " seat" : " seats") : v.toLocaleString("en-US") + " " + k.replace(/_/g, " "))).join(", ")).join("; ") + ".");
    for (const it of items) lines.push("- " + it.name + ": " + (it.pricing_mechanics || "") + " " + it.links.stillprice_page);
    for (const p of pages) lines.push("Side-by-side page: " + p.url);
    for (const d of result.disclosures) lines.push(d);
    lines.push(PRICE_NOTE);
    return { structured: result, text: lines.join("\n") };
  },
};

// ================================================================= estimate_app_cost
const SEARCH_INPUTS = { products: "products", sessions: "monthly_sessions", orders: "monthly_orders", revenue: "monthly_revenue_usd", requests: "monthly_search_requests" };
const estimate = {
  name: "estimate_app_cost",
  title: "Estimate real monthly cost of a Shopify app",
  description: "Estimate the REAL monthly bill (not the headline plan price) of a Shopify app, or rank a whole category, for a specific store, using the same verified math as Stillprice's calculators. Support apps (e.g. Gorgias, Zendesk, Tidio, Intercom Fin, Zipchat): give monthly_conversations, optionally seats and ai_resolution_pct. Email & SMS (Klaviyo, Omnisend, Postscript, Emailwish): give active_profiles (2500, 15000 or 75000) and monthly_us_sms. Search & recommendations (Searchanise, Fast Simon, Algolia, LimeSpot, Rebuy, Wiser, Doofinder...): give the metric the app bills on (products, monthly_sessions, monthly_orders, monthly_revenue_usd or monthly_search_requests). Returns the bill, the plan chosen, line-by-line math, assumptions and disclosures. Read-only.",
  inputSchema: {
    type: "object",
    properties: {
      app: { type: "string", description: "One app name or slug, e.g. 'Gorgias', 'Klaviyo', 'Searchanise'. Provide 'app' or 'category'." },
      category: { type: "string", enum: CATEGORIES, description: "Rank every app in this category, cheapest first, for the inputs given. Provide 'app' or 'category'." },
      monthly_conversations: { type: "integer", minimum: 1, description: "Support: customer conversations (tickets/chats) per month." },
      seats: { type: "integer", minimum: 1, description: "Support: helpdesk seats / agents. Default 1." },
      ai_resolution_pct: { type: "number", minimum: 0, maximum: 100, description: "Support: share of conversations the AI resolves, 0-100. Default 50 (Stillprice's assumption)." },
      active_profiles: { type: "integer", enum: EMAIL_PROFILE_TIERS, description: "Email & SMS: active email profiles / contacts. Stillprice has verified tiers for 2500, 15000 and 75000." },
      monthly_us_sms: { type: "integer", minimum: 0, description: "Email & SMS: US text messages sent per month. Default 0 (email only)." },
      klaviyo_plan: { type: "string", enum: ["email", "marketing"], description: "Email & SMS: Klaviyo plan. Default 'email'." },
      sms_sender: { type: "string", enum: ["tollfree", "shortcode"], description: "Email & SMS: Klaviyo US sender type. Default 'tollfree'." },
      products: { type: "integer", minimum: 0, description: "Search: number of products in the catalog." },
      monthly_sessions: { type: "integer", minimum: 0, description: "Search: store sessions per month." },
      monthly_orders: { type: "integer", minimum: 0, description: "Search: orders per month." },
      monthly_revenue_usd: { type: "number", minimum: 0, description: "Search: online store revenue per month in USD." },
      monthly_search_requests: { type: "integer", minimum: 0, description: "Search: on-site search requests per month." },
    },
    additionalProperties: false,
  },
  annotations: { title: "Estimate real monthly cost of a Shopify app", ...ANNOT },
  run(args) {
    let app, category = categoryArg(args);
    if (args.app !== undefined) {
      if (typeof args.app !== "string") fail("'app' must be a string.");
      const r = resolveApp(args.app, category); if (r.error) fail(r.error);
      app = r.app;
      if (category && category !== app.category) fail(app.name + " is in category '" + app.category + "', not '" + category + "'.");
      category = app.category;
    } else if (!category) fail("Provide 'app' (an app name) or 'category' (" + CATEGORIES.join(", ") + ").");
    const targets = app ? [app] : APPS.filter((a) => a.category === category);
    const results = [];
    let assumptions, inputsEcho;

    if (category === "support") {
      const conv = intIn(args, "monthly_conversations", { min: 1, required: true });
      const seats = intIn(args, "seats", { min: 1, max: 100000, def: 1 });
      const pct = intIn(args, "ai_resolution_pct", { min: 0, max: 100, def: 50 });
      const ai = aiInteractions(conv, pct);
      inputsEcho = { monthly_conversations: conv, seats, ai_resolution_pct: pct, ai_resolved_conversations: ai };
      assumptions = ["Monthly billing, list prices, USD.", "AI resolves " + pct + "% of conversations (" + ai.toLocaleString("en-US") + " of " + conv.toLocaleString("en-US") + "). Stillprice's own sample stores assume 50%.", "Seats: " + seats + "."];
      for (const a of targets) { const b = supportBill(a, conv, seats, ai); results.push({ a, total: b.total, plan: b.plan, math: b.math }); }
    } else if (category === "email_sms") {
      const profiles = intIn(args, "active_profiles", { required: true });
      if (!EMAIL_PROFILE_TIERS.includes(profiles)) fail("active_profiles must be one of " + EMAIL_PROFILE_TIERS.join(", ") + ". Stillprice has only verified price tiers for those list sizes, and will not interpolate between them.");
      const texts = intIn(args, "monthly_us_sms", { min: 0, max: 10000000, def: 0 });
      const kPlan = args.klaviyo_plan || "email", sender = args.sms_sender || "tollfree";
      if (!["email", "marketing"].includes(kPlan)) fail("klaviyo_plan must be 'email' or 'marketing'.");
      if (!["tollfree", "shortcode"].includes(sender)) fail("sms_sender must be 'tollfree' or 'shortcode'.");
      inputsEcho = { active_profiles: profiles, monthly_us_sms: texts, klaviyo_plan: kPlan, sms_sender: sender };
      assumptions = ["Monthly list prices in USD, no tax, no promos, no optional AI add-ons.", "US SMS only, no MMS.", "Postscript is SMS only (no email), so it is not like-for-like with Klaviyo / Omnisend.",
        ...(targets.some((a) => a.slug === "emailwish") ? ["Emailwish is email only, priced on its Shopify App Store email allowances at 10 emails per contact a month (Stillprice's assumption)."] : [])];
      for (const a of targets) {
        const size = DATA.sizes.email_sms.find((s) => s.contacts === profiles);
        const b = a.slug === "klaviyo" ? klaviyoBill(BY_SLUG.klaviyo.params, profiles, texts, kPlan, sender) : a.slug === "omnisend" ? omnisendBill(BY_SLUG.omnisend.params, profiles, texts) : a.slug === "emailwish" ? emailwishBill(a.params, profiles, size.emails) : postscriptBill(BY_SLUG.postscript.params, texts);
        results.push({ a, total: b.total, plan: b.plan, math: b.math });
      }
    } else {
      const store = {}, given = {};
      for (const [metric, key] of Object.entries(SEARCH_INPUTS)) { const v = intIn(args, key, { min: 0 }); if (v !== undefined) { store[metric] = v; given[key] = v; } }
      inputsEcho = given;
      assumptions = ["Monthly billing, list prices, USD.", "Your Shopify plan, developer time and any usage the vendor does not publish are not included."];
      for (const a of targets) {
        const need = searchNeeds(a);
        if (need === null) {
          const s = sampleBills(a);
          results.push({ a, total: null, plan: "Quote only", status: "quote_only", math: ["This app assigns its tier from your own data or a sales quote, so Stillprice cannot estimate arbitrary stores.", ...s.map((b, i) => cap(SIZE_KEYS[i]) + " sample store: " + (b.total === null ? "not public" : usd(b.total) + "/mo") + " (" + b.plan + "). " + b.math.join(" "))] });
          continue;
        }
        const missing = need.filter((m) => store[m] === undefined);
        if (missing.length) { results.push({ a, total: null, plan: "Needs input", status: "needs_input", math: ["Needs " + missing.map((m) => SEARCH_INPUTS[m]).join(", ") + " to estimate " + a.name + "."] }); continue; }
        const b = searchBill(a, store, 0); results.push({ a, total: b.total, plan: b.plan, math: b.math });
      }
      if (app && results[0].status === "needs_input") fail(results[0].math[0] + " (" + app.name + " bills on " + searchNeeds(app).map((m) => LABELS[m]).join(", ") + ".)");
    }
    results.sort((x, y) => (x.total === null) - (y.total === null) || (x.total ?? 0) - (y.total ?? 0));
    const out = results.map((r) => ({
      ...appRef(r.a), estimated_monthly_usd: r.total, plan: r.plan,
      status: r.status || (r.total === null ? "not_public" : "estimated"),
      how_calculated: r.math, pricing_mechanics: mechanicsFor(r.a), last_checked: r.a.checked, disclosure: disclosureFor(r.a), links: links(r.a),
    }));
    const all = targets;
    const structured = {
      category, inputs: inputsEcho, estimates: out, assumptions, disclosures: disclosuresFor(all),
      data_last_checked: lastChecked(all), note: PRICE_NOTE, calculator: category === "email_sms" ? DATA.urls.klaviyo_calculator : DATA.urls.free_calculator,
      methodology: DATA.urls.methodology, source: "Stillprice (" + BASE + "), independent Shopify app pricing tracker",
    };
    const lines = ["Estimated real monthly bill (USD) for " + JSON.stringify(inputsEcho) + ", data last checked " + structured.data_last_checked + ":", ""];
    for (const o of out) lines.push("- " + o.name + ": " + (o.estimated_monthly_usd === null ? (o.status === "needs_input" ? "needs more input" : "not public") : usd(o.estimated_monthly_usd) + "/mo") + " (" + o.plan + ")");
    if (out.length === 1) { lines.push("", "How:"); for (const l of out[0].how_calculated) lines.push("  " + l); lines.push(out[0].links.stillprice_page); }
    lines.push("", ...assumptions, ...structured.disclosures, "Your own volume: " + structured.calculator);
    return { structured, text: lines.join("\n") };
  },
};
const LABELS = SEARCH_INPUTS;

// ================================================================= get_recent_price_moves
const moves = {
  name: "get_recent_price_moves",
  title: "Recent Shopify app price moves",
  description: "Return Stillprice's dated /price-moves log, newest first: every real price change, plan change, methodology correction and vendor reply recorded for the 32 tracked Shopify apps since tracking began on 18 Oct 2026. Each entry has the date, app, kind of change, the verbatim change-log text, structured old vs new figures where Stillprice published them (e.g. LimeSpot's 14 Dec 2026 move to Growth Agents: small store $19.99 -> $79), and the source link. Optional filters: app, since (YYYY-MM-DD), limit. Read-only.",
  inputSchema: {
    type: "object",
    properties: {
      limit: { type: "integer", minimum: 1, maximum: 50, description: "Max entries to return, newest first. Default 10." },
      app: { type: "string", description: "Only moves for this app (name or slug, e.g. 'LimeSpot', 'Richpanel')." },
      since: { type: "string", pattern: "^\\d{4}-\\d{2}-\\d{2}$", description: "Only moves on or after this date (YYYY-MM-DD)." },
    },
    additionalProperties: false,
  },
  annotations: { title: "Recent Shopify app price moves", ...ANNOT },
  run(args) {
    const limit = intIn(args, "limit", { min: 1, max: 50, def: 10 });
    let list = DATA.moves;
    let appFilter = null;
    if (args.app !== undefined) {
      if (typeof args.app !== "string") fail("'app' must be a string.");
      const r = resolveApp(args.app); if (r.error) fail(r.error);
      appFilter = r.app;
      const key = (s) => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "");
      list = list.filter((mv) => key(mv.app) === key(r.app.name) || key(mv.app).startsWith(key(r.app.name)) || key(r.app.name).startsWith(key(mv.app)));
    }
    if (args.since !== undefined) {
      if (typeof args.since !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(args.since)) fail("'since' must be a date like 2026-12-01.");
      list = list.filter((mv) => mv.date >= args.since);
    }
    const total = list.length;
    const shown = list.slice(0, limit).map((mv) => ({
      date: mv.date, app: mv.app, kind: mv.kind, summary: mv.summary,
      price_changes: mv.price_changes || undefined, source: mv.source, stillprice_url: mv.stillprice_url,
    }));
    const structured = {
      count: shown.length, total_matching: total, filters: { app: appFilter ? appFilter.name : null, since: args.since || null, limit },
      tracking_started: DATA.meta.tracking_started, data_last_updated: DATA.meta.data_updated,
      moves: shown,
      note: "Real price changes and vendor replies only; weeks where nothing changed are on the full change log. Each price_changes figure is copied from the entry text; null means not public. Prices in USD, checked by hand.",
      full_log: DATA.urls.price_moves, source: "Stillprice (" + BASE + "), independent Shopify app pricing tracker",
    };
    const lines = ["Stillprice price moves, newest first (" + shown.length + " of " + total + "; data updated " + DATA.meta.data_updated + "):", ""];
    for (const mv of shown) {
      lines.push("## " + mv.date + " · " + mv.app + " · " + mv.kind);
      if (mv.price_changes) for (const c of mv.price_changes) lines.push("- " + c.metric + ": " + usd(c.old) + " -> " + usd(c.new) + " (" + c.unit + ")");
      for (const s of mv.summary) lines.push("  " + s);
      lines.push("  Source: " + mv.source.label + " " + mv.source.url, "");
    }
    lines.push("Full log: " + DATA.urls.price_moves);
    return { structured, text: lines.join("\n") };
  },
};

export const TOOLS = [compare, estimate, moves];
export function listTools() { return TOOLS.map(({ name, title, description, inputSchema, annotations }) => ({ name, title, description, inputSchema, annotations })); }
export function callTool(name, args) {
  const t = TOOLS.find((x) => x.name === name);
  if (!t) return null;
  try {
    const r = t.run(args && typeof args === "object" && !Array.isArray(args) ? args : {});
    return { content: [{ type: "text", text: r.text }], structuredContent: r.structured, isError: false };
  } catch (e) {
    if (e instanceof ToolError) return { content: [{ type: "text", text: "Input problem: " + e.message }], isError: true };
    throw e;
  }
}
