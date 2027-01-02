// Automated test suite:  node test.mjs
// Starts the real server on a random local port and drives it over HTTP with JSON-RPC, exactly like an MCP client.
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { createServer } from "./server.mjs";
import vercelHandler from "../site/api/mcp.mjs";
import { DATA, APPS, sampleBills } from "../site/api/_mcp/lib/data.mjs";
import { supportBill, searchBill, searchNeeds } from "../site/api/_mcp/lib/models.mjs";

const REF = JSON.parse(readFileSync(new URL("./data/reference-parity.json", import.meta.url), "utf8"));
let passed = 0, failed = 0;
const failures = [];
async function t(name, fn) {
  try { await fn(); passed++; console.log("  ok   " + name); }
  catch (e) { failed++; failures.push(name); console.log("  FAIL " + name + "\n       " + String(e && e.message ? e.message : e).split("\n").join("\n       ")); }
}

const server = createServer();
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const URL_ = "http://127.0.0.1:" + server.address().port + "/api/mcp";
const HDR = { "content-type": "application/json", accept: "application/json, text/event-stream" };
let nextId = 1;
async function rpc(method, params, extraHeaders) {
  const res = await fetch(URL_, { method: "POST", headers: { ...HDR, ...(extraHeaders || {}) }, body: JSON.stringify({ jsonrpc: "2.0", id: nextId++, method, params }) });
  return { status: res.status, body: await res.json() };
}
async function call(name, args) {
  const r = await rpc("tools/call", { name, arguments: args });
  assert.equal(r.status, 200); assert.ok(r.body.result, "no result: " + JSON.stringify(r.body));
  return r.body.result;
}
const bill = (res, slug, size) => res.structuredContent.apps.find((a) => a.slug === slug).sample_bills_usd_per_month[size].monthly_usd;
const est = (res, slug) => res.structuredContent.estimates.find((a) => a.slug === slug);
const close = (a, b) => Math.abs(a - b) < 0.005;

console.log("Protocol");
await t("GET discovery/health describes the server and its 3 tools", async () => {
  const res = await fetch(URL_); const j = await res.json();
  assert.equal(res.status, 200); assert.equal(j.status, "ok"); assert.equal(j.name, "stillprice");
  assert.deepEqual(j.tools.map((x) => x.name).sort(), ["compare_shopify_apps", "estimate_app_cost", "get_recent_price_moves"]);
  assert.equal(j.data.apps, 33); assert.equal(j.authentication, "none");
  const root = await fetch(URL_.replace("/api/mcp", "/")); assert.equal(root.status, 200);
  const hz = await fetch(URL_.replace("/api/mcp", "/healthz")); assert.equal(await hz.text(), "ok\n");
});
await t("GET asking only for text/event-stream gets 405 (no SSE stream offered)", async () => {
  const res = await fetch(URL_, { headers: { accept: "text/event-stream" } }); assert.equal(res.status, 405);
});
await t("GET /api/mcp with Accept */* (curl), application/json, no Accept or ?format=json keeps the 200 JSON discovery payload", async () => {
  const BROWSER = "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8";
  for (const [label, url, headers] of [
    ["*/*", URL_, { accept: "*/*" }], ["application/json", URL_, { accept: "application/json" }], ["json before html", URL_, { accept: "application/json, text/html" }],
    ["event-stream + json", URL_, { accept: "application/json, text/event-stream" }], ["no Accept header", URL_, {}],
    ["browser Accept + ?format=json", URL_ + "?format=json", { accept: BROWSER }],
  ]) {
    const res = await fetch(url, { headers, redirect: "manual" }); assert.equal(res.status, 200, label);
    assert.match(res.headers.get("content-type"), /application\/json/, label); assert.match(res.headers.get("vary"), /accept/i, label);
    const j = await res.json(); assert.equal(j.status, "ok", label); assert.equal(j.tools.length, 3, label); assert.equal(j.data.apps, 33, label);
  }
});
await t("GET /api/mcp with Accept text/html,application/xhtml+xml (a browser) gets 302 to /mcp; POST is untouched", async () => {
  for (const accept of ["text/html,application/xhtml+xml", "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8", "text/html, application/json;q=0.5"]) {
    const res = await fetch(URL_, { headers: { accept }, redirect: "manual" });
    assert.equal(res.status, 302, accept); assert.equal(res.headers.get("location"), "/mcp"); assert.match(res.headers.get("vary"), /accept/i);
  }
  const res = await fetch(URL_, { method: "POST", headers: { "content-type": "application/json", accept: "text/html,application/json" }, body: JSON.stringify({ jsonrpc: "2.0", id: 77, method: "ping" }), redirect: "manual" });
  assert.equal(res.status, 200); assert.deepEqual((await res.json()).result, {});
  const g = {}; await vercelHandler({ method: "GET", url: "/api/mcp", headers: { accept: "text/html,application/xhtml+xml", host: "stillprice.com" } }, { writeHead(s, h) { g.status = s; g.headers = h; }, end() { g.ended = true; } });
  assert.equal(g.status, 302); assert.equal(g.headers.location, "/mcp"); assert.ok(g.ended);
});
await t("OPTIONS preflight returns CORS headers", async () => {
  const res = await fetch(URL_, { method: "OPTIONS" }); assert.equal(res.status, 204); assert.equal(res.headers.get("access-control-allow-origin"), "*");
});
await t("initialize handshake: negotiates version, advertises tools, serverInfo, instructions", async () => {
  const r = await rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "test", version: "0" } });
  assert.equal(r.body.jsonrpc, "2.0"); assert.equal(r.body.result.protocolVersion, "2025-06-18");
  assert.ok(r.body.result.capabilities.tools); assert.equal(r.body.result.serverInfo.name, "stillprice");
  assert.match(r.body.result.instructions, /Stillprice/);
  const old = await rpc("initialize", { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "t", version: "0" } }); assert.equal(old.body.result.protocolVersion, "2024-11-05");
  const unknown = await rpc("initialize", { protocolVersion: "1999-01-01" }); assert.ok(["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"].includes(unknown.body.result.protocolVersion));
});
await t("notifications/initialized is accepted with 202 and no body", async () => {
  const res = await fetch(URL_, { method: "POST", headers: HDR, body: JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) });
  assert.equal(res.status, 202); assert.equal(await res.text(), "");
});
await t("ping returns {}", async () => { const r = await rpc("ping"); assert.deepEqual(r.body.result, {}); });
await t("batch requests are answered as an array", async () => {
  const res = await fetch(URL_, { method: "POST", headers: HDR, body: JSON.stringify([{ jsonrpc: "2.0", id: "a", method: "ping" }, { jsonrpc: "2.0", id: "b", method: "tools/list" }, { jsonrpc: "2.0", method: "notifications/initialized" }]) });
  const j = await res.json(); assert.equal(j.length, 2); assert.equal(j[0].id, "a"); assert.equal(j[1].result.tools.length, 3);
});
await t("error handling: parse error, unknown method, unknown tool, bad version header", async () => {
  const bad = await fetch(URL_, { method: "POST", headers: HDR, body: "{nope" }); assert.equal(bad.status, 400); assert.equal((await bad.json()).error.code, -32700);
  assert.equal((await rpc("nope/nothing")).body.error.code, -32601);
  assert.equal((await rpc("tools/call", { name: "delete_everything", arguments: {} })).body.error.code, -32602);
  const v = await fetch(URL_, { method: "POST", headers: { ...HDR, "mcp-protocol-version": "1999-01-01" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "ping" }) }); assert.equal(v.status, 400);
  const put = await fetch(URL_, { method: "DELETE" }); assert.equal(put.status, 405);
});

console.log("tools/list");
let tools;
await t("tools/list returns exactly the 3 read-only tools", async () => {
  const r = await rpc("tools/list"); tools = r.body.result.tools;
  assert.deepEqual(tools.map((x) => x.name), ["compare_shopify_apps", "estimate_app_cost", "get_recent_price_moves"]);
  for (const x of tools) { assert.ok(x.description.length > 80, x.name + " description"); assert.equal(x.annotations.readOnlyHint, true); assert.equal(x.annotations.destructiveHint, false); }
});
function checkSchema(s, path) {
  const types = ["object", "array", "string", "integer", "number", "boolean", "null"];
  assert.ok(s && typeof s === "object", path + " must be an object");
  if (s.type !== undefined) assert.ok(types.includes(s.type), path + " bad type " + s.type);
  if (s.enum) { assert.ok(Array.isArray(s.enum) && s.enum.length, path + " enum"); }
  if (s.type === "object") {
    assert.ok(s.properties && typeof s.properties === "object", path + " needs properties");
    for (const [k, v] of Object.entries(s.properties)) { assert.ok(v.type, path + "." + k + " needs a type"); assert.ok(v.description, path + "." + k + " needs a description"); checkSchema(v, path + "." + k); }
    for (const r of s.required || []) assert.ok(r in s.properties, path + " required " + r + " is not a property");
  }
  if (s.type === "array") { assert.ok(s.items, path + " array needs items"); checkSchema(s.items, path + "[]"); if (s.minItems !== undefined && s.maxItems !== undefined) assert.ok(s.minItems <= s.maxItems); }
  if (s.minimum !== undefined && s.maximum !== undefined) assert.ok(s.minimum <= s.maximum, path + " min<=max");
  if (s.pattern) new RegExp(s.pattern);
}
await t("every inputSchema is valid JSON Schema (object, typed + described properties, sane bounds)", async () => {
  for (const x of tools) { assert.equal(x.inputSchema.type, "object"); checkSchema(x.inputSchema, x.name); JSON.parse(JSON.stringify(x.inputSchema)); }
});

console.log("compare_shopify_apps");
await t("Gorgias vs Zipchat: exact verified bills ($195/$1,015/$3,635 vs $80/$300/$960)", async () => {
  const r = await call("compare_shopify_apps", { apps: ["Gorgias", "Zipchat"] });
  assert.equal(r.isError, false);
  assert.deepEqual(["small", "medium", "large"].map((s) => bill(r, "gorgias", s)), [195, 1015, 3635]);
  assert.deepEqual(["small", "medium", "large"].map((s) => bill(r, "zipchat", s)), [80, 300, 960]);
  const g = r.structuredContent.apps.find((a) => a.slug === "gorgias");
  assert.equal(g.sample_bills_usd_per_month.medium.plan, "Pro");
  assert.ok(g.sample_bills_usd_per_month.medium.how_calculated.join(" ").includes("$465"), "AI overage line");
  assert.equal(g.links.stillprice_page, "https://stillprice.com/gorgias-pricing"); assert.equal(g.links.official_pricing, "https://www.gorgias.com/pricing");
  assert.equal(r.structuredContent.cheapest_published_bill.medium.apps[0], "Zipchat");
  assert.equal(r.structuredContent.comparison_pages[0].url, "https://stillprice.com/gorgias-vs-zipchat-pricing");
  assert.match(g.disclosure, /Affiliate disclosure/); assert.equal(r.structuredContent.apps.find((a) => a.slug === "zipchat").disclosure, null);
  assert.equal(g.last_checked, "2026-12-21"); assert.ok(g.pricing_mechanics.includes("$1.50")); assert.ok(g.caveats.length >= 1);
  assert.match(r.content[0].text, /\| Gorgias \| \$195 \| \$1,015 \| \$3,635 \|/);
  assert.equal(JSON.stringify(r).includes("partner.gorgias"), false, "affiliate URL must never be served");
});
await t("Richpanel (Pro seat, 21 Dec 2026): $289/$378/$1,245", async () => {
  const r = await call("compare_shopify_apps", { apps: ["Richpanel", "Zipchat"] });
  assert.equal(r.isError, false);
  assert.deepEqual(["small", "medium", "large"].map((s) => bill(r, "richpanel", s)), [289, 378, 1245]);
  const rp = r.structuredContent.apps.find((a) => a.slug === "richpanel");
  assert.equal(rp.last_checked, "2026-12-21");
  assert.equal(rp.links.stillprice_page, "https://stillprice.com/richpanel-pricing");
  assert.match(r.content[0].text, /\| Richpanel \| \$289 \| \$378 \| \$1,245 \|/);
});
await t("Klaviyo vs Omnisend: $105/$570/$2,080 vs $86/$501/$1,809", async () => {
  const r = await call("compare_shopify_apps", { apps: ["klaviyo", "Omnisend"] });
  assert.deepEqual(["small", "medium", "large"].map((s) => bill(r, "klaviyo", s)), [105, 570, 2080]);
  assert.deepEqual(["small", "medium", "large"].map((s) => bill(r, "omnisend", s)), [86, 501, 1809]);
  assert.equal(r.structuredContent.comparison_pages[0].url, "https://stillprice.com/klaviyo-vs-omnisend-pricing");
  assert.equal(r.structuredContent.sample_store_definitions.email_sms[2].active_profiles, 75000);
  assert.equal(r.structuredContent.disclosures.length, 1); assert.match(r.structuredContent.disclosures[0], /^Omnisend: Affiliate disclosure/);  // Omnisend affiliate since 22 Dec 2026
  assert.equal(r.structuredContent.apps.find((a) => a.slug === "klaviyo").disclosure, null);
});
await t("Disclosures: Searchanise affiliate, Merrows and Aide founder-requested", async () => {
  const r = await call("compare_shopify_apps", { apps: ["Merrows", "Aide", "Gorgias"] });
  const d = r.structuredContent.disclosures.join("\n");
  assert.match(d, /Gorgias: Affiliate disclosure/); assert.match(d, /Merrows, Aide: Listing disclosure: .*request of its founder/);
  assert.deepEqual(["small", "medium", "large"].map((s) => bill(r, "merrows", s)), [99, 399, 1159]);
  const s = await call("compare_shopify_apps", { apps: ["Searchanise", "Fast Simon"] });
  assert.match(s.structuredContent.disclosures[0], /^Searchanise Search & Filter: Affiliate disclosure/);
});
await t("Search apps incl. LimeSpot (new Growth Agents $79/$299/$899) and Rebuy ($35/$69/$264); quote-only apps are null", async () => {
  const r = await call("compare_shopify_apps", { apps: ["LimeSpot", "Rebuy", "Nosto"] });
  assert.deepEqual(["small", "medium", "large"].map((s) => bill(r, "limespot", s)), [79, 299, 899]);
  assert.deepEqual(["small", "medium", "large"].map((s) => bill(r, "rebuy", s)), [35, 69, 264]);
  assert.deepEqual(["small", "medium", "large"].map((s) => bill(r, "nosto", s)), [null, null, null]);
  assert.equal(r.structuredContent.apps.find((a) => a.slug === "nosto").sample_bills_usd_per_month.small.status, "not_public");
});
await t("Category mode ranks cheapest published bills; fuzzy names and bad input are handled", async () => {
  const r = await call("compare_shopify_apps", { category: "support", store_size: "medium", limit: 3 });
  const meds = r.structuredContent.apps.map((a) => a.sample_bills_usd_per_month.medium.monthly_usd);
  assert.equal(meds.length, 3); assert.deepEqual([...meds].sort((a, b) => a - b), meds);
  const f = await call("compare_shopify_apps", { apps: ["intercom fin", "Zendesk", "re:amaze", "Shopify Inbox", "hubspot"] });
  assert.deepEqual(f.structuredContent.apps.map((a) => a.slug), ["intercom-fin", "zendesk", "reamaze", "shopify-inbox", "hubspot-service-hub"]);
  for (const bad of [{ apps: ["Gorgias"] }, { apps: ["Gorgias", "NotAnApp"] }, {}, { apps: ["a", "b", "c", "d", "e", "f"] }, { category: "crm" }]) { const e = await call("compare_shopify_apps", bad); assert.equal(e.isError, true, JSON.stringify(bad)); assert.match(e.content[0].text, /Input problem/); }
});

console.log("estimate_app_cost");
await t("Gorgias at medium volume (1,000 conv, 2 seats, 50% AI) = $1,015 on Pro with $465 AI overage", async () => {
  const r = await call("estimate_app_cost", { app: "Gorgias", monthly_conversations: 1000, seats: 2, ai_resolution_pct: 50 });
  const g = est(r, "gorgias"); assert.equal(g.estimated_monthly_usd, 1015); assert.equal(g.plan, "Pro");
  assert.ok(g.how_calculated.join("\n").includes("310 × $1.50 = $465")); assert.match(g.disclosure, /Affiliate/);
  const z = await call("estimate_app_cost", { app: "Zipchat", monthly_conversations: 1000 }); assert.equal(est(z, "zipchat").estimated_monthly_usd, 300);
});
await t("Support math off the sample sizes: Gorgias 2,500 conv / 0% AI; Zendesk 1,000 conv 2 seats; Intercom Fin", async () => {
  const gp = DATA.apps.gorgias.params;
  const manual = Math.min(...gp.plans.map(([, base, tix, over, incl]) => base + Math.max(0, 2500 - tix) * over + 0 * gp.ai_unit + Math.max(0, 0 - incl) * gp.ai_unit));
  const r = await call("estimate_app_cost", { app: "gorgias", monthly_conversations: 2500, ai_resolution_pct: 0 });
  assert.equal(est(r, "gorgias").estimated_monthly_usd, manual);
  const zp = DATA.apps.zendesk.params; const ai = 500; const zManual = 2 * zp.seat + Math.max(0, ai - 2 * zp.incl_per_seat) * zp.payg;
  assert.equal(est(await call("estimate_app_cost", { app: "Zendesk", monthly_conversations: 1000, seats: 2 }), "zendesk").estimated_monthly_usd, zManual);
  assert.equal(est(await call("estimate_app_cost", { app: "Intercom Fin", monthly_conversations: 1000, seats: 2 }), "intercom-fin").estimated_monthly_usd, 2 * DATA.apps["intercom-fin"].params.seat + 500 * DATA.apps["intercom-fin"].params.fin);
});
await t("Category ranking for support is sorted cheapest-first with not-public apps last", async () => {
  const r = await call("estimate_app_cost", { category: "support", monthly_conversations: 1000, seats: 2 });
  const e = r.structuredContent.estimates; assert.equal(e.length, 18);
  const priced = e.filter((x) => x.estimated_monthly_usd !== null).map((x) => x.estimated_monthly_usd);
  assert.deepEqual([...priced].sort((a, b) => a - b), priced);
  assert.equal(e[e.length - 1].estimated_monthly_usd, null); assert.equal(est(r, "siena-ai").status, "not_public");
  assert.equal(est(r, "gorgias").estimated_monthly_usd, 1015);
});
await t("Klaviyo vs Omnisend vs Postscript at the medium store (15,000 profiles, 18,000 US texts) = $570 / $501 / $240.30", async () => {
  const r = await call("estimate_app_cost", { category: "email_sms", active_profiles: 15000, monthly_us_sms: 18000 });
  assert.equal(est(r, "klaviyo").estimated_monthly_usd, 570); assert.equal(est(r, "omnisend").estimated_monthly_usd, 501);
  assert.ok(close(est(r, "postscript").estimated_monthly_usd, 240.3));
  assert.ok(est(r, "klaviyo").how_calculated.join(" ").includes("$350") && est(r, "klaviyo").how_calculated.join(" ").includes("$220"));
  const l = await call("estimate_app_cost", { category: "email_sms", active_profiles: 75000, monthly_us_sms: 90000 });
  assert.equal(est(l, "klaviyo").estimated_monthly_usd, 2080); assert.equal(est(l, "omnisend").estimated_monthly_usd, 1809); assert.ok(close(est(l, "postscript").estimated_monthly_usd, 1201.5));
  const s = await call("estimate_app_cost", { category: "email_sms", active_profiles: 2500, monthly_us_sms: 3000 });
  assert.equal(est(s, "klaviyo").estimated_monthly_usd, 105); assert.equal(est(s, "omnisend").estimated_monthly_usd, 86);
});
await t("Email-only (no SMS): Klaviyo Email plan $60 / $350 / $1,070 and Marketing plan; unverified profile counts are refused, not interpolated", async () => {
  const k = async (p, plan) => est(await call("estimate_app_cost", { app: "Klaviyo", active_profiles: p, klaviyo_plan: plan }), "klaviyo").estimated_monthly_usd;
  assert.deepEqual([await k(2500), await k(15000), await k(75000)], [60, 350, 1070]);
  assert.deepEqual([await k(2500, "marketing"), await k(15000, "marketing"), await k(75000, "marketing")], [80, 430, 1275]);
  const bad = await call("estimate_app_cost", { app: "Klaviyo", active_profiles: 5000 }); assert.equal(bad.isError, true); assert.match(bad.content[0].text, /2500, 15000, 75000/);
});
await t("Search apps: Searchanise by products, LimeSpot by revenue, Algolia by requests; missing inputs are explained", async () => {
  assert.equal(est(await call("estimate_app_cost", { app: "Searchanise", products: 5000 }), "searchanise").estimated_monthly_usd, 39);
  assert.equal(est(await call("estimate_app_cost", { app: "LimeSpot", monthly_revenue_usd: 75000 }), "limespot").estimated_monthly_usd, 299);
  assert.equal(est(await call("estimate_app_cost", { app: "Algolia", monthly_search_requests: 60000, products: 5000 }), "algolia").estimated_monthly_usd, 87.5);
  const miss = await call("estimate_app_cost", { app: "LimeSpot", products: 100 }); assert.equal(miss.isError, true); assert.match(miss.content[0].text, /monthly_revenue_usd/);
  const cat = await call("estimate_app_cost", { category: "search_recs", products: 5000, monthly_sessions: 40000, monthly_orders: 1000, monthly_revenue_usd: 75000, monthly_search_requests: 60000 });
  assert.equal(est(cat, "nosto").status, "quote_only"); assert.equal(est(cat, "rebuy").estimated_monthly_usd, 69); assert.equal(est(cat, "shopify-search-discovery").estimated_monthly_usd, 0);
});
await t("Input validation returns isError results, never crashes", async () => {
  for (const bad of [{}, { app: "Gorgias" }, { app: "Gorgias", monthly_conversations: -5 }, { app: "Gorgias", monthly_conversations: "lots" }, { app: "Zzz", monthly_conversations: 5 }, { app: "Klaviyo", category: "support", monthly_conversations: 5 }, { app: "Gorgias", monthly_conversations: 100, ai_resolution_pct: 140 }]) {
    const e = await call("estimate_app_cost", bad); assert.equal(e.isError, true, JSON.stringify(bad));
  }
  assert.equal((await call("estimate_app_cost", null)).isError, true);
});

console.log("get_recent_price_moves");
await t("LimeSpot's 14 Dec 2026 move: small $19.99 -> $79, medium $149.99 -> $299, large $525 -> $899", async () => {
  const r = await call("get_recent_price_moves", { app: "LimeSpot", limit: 1 });
  const mv = r.structuredContent.moves; assert.equal(mv.length, 1);
  assert.equal(mv[0].date, "2026-12-14"); assert.equal(mv[0].app, "LimeSpot"); assert.equal(mv[0].kind, "Plan change");
  const pc = mv[0].price_changes.map((c) => [c.old, c.new]); assert.deepEqual(pc, [[19.99, 79], [149.99, 299], [525, 899]]);
  assert.equal(mv[0].source.url, "https://limespot.com/shopify");
  assert.ok(mv[0].summary.join(" ").includes("$79, up from $19.99")); assert.equal(mv[0].stillprice_url, "https://stillprice.com/price-moves");
  assert.match(r.content[0].text, /\$19\.99 -> \$79/);
});
await t("Log is newest-first, limit/since/app filters work, other moves keep exact figures", async () => {
  const all = (await call("get_recent_price_moves", { limit: 50 })).structuredContent;
  assert.equal(all.count, 16); assert.equal(all.moves[0].date, "2026-12-21"); assert.equal(all.moves[all.moves.length - 1].date, "2026-10-19");
  assert.deepEqual(all.moves.map((m) => m.date), all.moves.map((m) => m.date).sort().reverse());
  assert.equal((await call("get_recent_price_moves", {})).structuredContent.count, 10);
  assert.equal((await call("get_recent_price_moves", { since: "2026-12-01" })).structuredContent.count, 4);
  const rp = (await call("get_recent_price_moves", { app: "richpanel" })).structuredContent.moves;
  assert.equal(rp.length, 3); assert.equal(rp[0].date, "2026-12-21"); assert.deepEqual(rp[0].price_changes.map((c) => [c.old, c.new]), [[119, 89], [319, 289], [438, 378], [1395, 1245]]);
  assert.deepEqual(rp[1].price_changes.slice(1).map((c) => [c.old, c.new]), [[289, 319], [378, 438], [1245, 1395]]);
  const g = (await call("get_recent_price_moves", { app: "Gorgias" })).structuredContent.moves[0];
  assert.equal(g.kind, "Methodology correction"); assert.deepEqual(g.price_changes.map((c) => [c.old, c.new]), [[130, 195], [670, 1015], [2370, 3635]]);
  const sn = (await call("get_recent_price_moves", { app: "Siena AI" })).structuredContent.moves[0]; assert.deepEqual(sn.price_changes.map((c) => c.new), [null, null, null]);
  assert.equal((await call("get_recent_price_moves", { since: "12/01/2026" })).isError, true); assert.equal((await call("get_recent_price_moves", { limit: 0 })).isError, true);
});

await t("Emailwish email-only estimates = $65 / $187 / $709, with listing disclosure and retained Email & SMS sources", async () => {
  for (const [p, want] of [[2500, 65], [15000, 187], [75000, 709]]) {
    const r = await call("estimate_app_cost", { app: "Emailwish", active_profiles: p });
    const e = est(r, "emailwish");
    assert.equal(e.estimated_monthly_usd, want);
    assert.ok(e.disclosure.includes("Emailwish's team"));
  }
  const c = await call("estimate_app_cost", { category: "email_sms", active_profiles: 15000, monthly_us_sms: 18000 });
  assert.equal(est(c, "emailwish").estimated_monthly_usd, 187);
  assert.deepEqual(DATA.apps.emailwish.sources.map((s) => s[1]), ["https://apps.shopify.com/emailmarketing_emailwish_abandonedcart_popup_chat_reviews", "https://emailwish.com/pricing/"]);
  for (const [slug, url] of [["klaviyo", "https://www.klaviyo.com/pricing"], ["omnisend", "https://www.omnisend.com/pricing/"], ["postscript", "https://postscript.io/pricing"]]) {
    assert.ok(DATA.apps[slug].sources.some((s) => s[1] === url), slug + " source retained");
    assert.ok(Array.isArray(DATA.apps[slug].unconfirmed), slug + " unconfirmed field retained");
  }
});
await t("Spur estimates = $39 / $51 / $132 from Spur's website, with its own listing disclosure", async () => {
  const a = DATA.apps.spur;
  assert.deepEqual(sampleBills(a).map((b) => b.total), [39, 51, 132]);
  assert.deepEqual(a.sources.map((s) => s[1]), ["https://www.spurnow.com/en/pricing"]);
  assert.equal(a.official_pricing_url, "https://www.spurnow.com/en/pricing");
  assert.equal(supportBill(a, 5700, 1, 0).total, 97.8);
  assert.equal(supportBill(a, 10700, 1, 0).total, 153);
  assert.equal(supportBill(a, 35001, 1, 0).total, null);
  const r = await call("compare_shopify_apps", { apps: ["Gorgias", "Spur"] });
  const out = JSON.stringify(r.structuredContent);
  assert.ok(out.includes("Spur"));
  assert.ok(out.includes("Spur's team") || out.includes("listing requested by Spur"));
  assert.equal(out.includes("Emailwish's team"), false);
  const e = await call("estimate_app_cost", { app: "Spur", monthly_conversations: 1000, seats: 2 });
  assert.equal(est(e, "spur").estimated_monthly_usd, 51);
});
await t("Vosaire estimates = $15 / $49 / $199 from its Shopify listing, with its own listing disclosure", async () => {
  const a = DATA.apps.vosaire;
  assert.deepEqual(sampleBills(a).map((b) => b.total), [15, 49, 199]);
  assert.deepEqual(a.sources.map((s) => s[1]), ["https://apps.shopify.com/vosaire-ai-chatbot"]);
  assert.equal(a.official_pricing_url, "https://apps.shopify.com/vosaire-ai-chatbot");
  assert.equal(a.params.replies_per_chat, 2);
  for (const [c, want] of [[50, 0], [51, 15], [500, 15], [501, 49], [2500, 49], [2501, 199], [7500, 199], [7501, null]]) {
    assert.equal(supportBill(a, c, 1, 0).total, want);
  }
  const r = await call("compare_shopify_apps", { apps: ["Gorgias", "Vosaire"] });
  const out = JSON.stringify(r.structuredContent);
  assert.ok(out.includes("Listing requested by Vosaire's team"));
  assert.ok(/affiliate/i.test(out));
  assert.equal(out.includes("Spur's team"), false);
  assert.equal(out.includes("Emailwish's team"), false);
  for (const detail of ["Vosaire's team", "helpdesk", "up to 20 team members", "no seat fees", "Meta charges its own WhatsApp fees", "don't carry over", "largest Shopify plan today"]) {
    assert.ok(out.includes(detail), detail);
  }
  assert.equal(a.unconfirmed.length, 1);
  const e = await call("estimate_app_cost", { app: "Vosaire", monthly_conversations: 1000, seats: 2 });
  assert.equal(est(e, "vosaire").estimated_monthly_usd, 49);
});
console.log("Data integrity and parity with Stillprice's Python models");
await t("bundle: 33 apps (18 support / 11 search / 4 email), every app has a Stillprice page, no affiliate URLs", async () => {
  assert.equal(APPS.length, 33);
  const c = {}; for (const a of APPS) c[a.category] = (c[a.category] || 0) + 1; assert.deepEqual(c, { support: 18, search_recs: 11, email_sms: 4 });
  for (const a of APPS) { assert.match(a.stillprice_url, /^https:\/\/stillprice\.com\/[a-z0-9-]+-pricing$/, a.slug); assert.ok(a.checked, a.slug + " checked date"); }
  assert.equal(JSON.stringify(DATA).includes("affiliate_url"), false); assert.equal(JSON.stringify(DATA).includes("partner."), false); assert.equal(JSON.stringify(DATA).includes("your.omnisend.com"), false, "affiliate URL must never be served");
  assert.deepEqual(APPS.filter((a) => a.disclosure === "affiliate").map((a) => a.slug).sort(), ["gorgias", "omnisend", "searchanise"]);
  assert.deepEqual(APPS.filter((a) => a.disclosure === "founder_requested").map((a) => a.slug).sort(), ["aide", "dori", "merrows"]);
  assert.deepEqual(APPS.filter((a) => a.disclosure === "team_requested").map((a) => a.slug).sort(), ["emailwish", "spur", "vosaire"]);
});
await t("all 33 apps x 3 sample stores: JS engine == Stillprice's Python models (exact totals and plans)", async () => {
  let n = 0;
  for (const a of APPS) {
    const mine = sampleBills(a);
    if (a.category === "email_sms") {
      const ref = REF.email; const key = a.slug;
      mine.forEach((b, i) => {
        const want = key === "postscript" ? Math.min(...Object.values(ref.postscript[i]).map((x) => x.total)) : ref[key][i].total;
        assert.ok(close(b.total, want), a.slug + " " + i + ": " + b.total + " vs " + want); n++;
      });
    } else {
      const ref = REF.bills[a.slug]; assert.ok(ref, "no reference for " + a.slug);
      mine.forEach((b, i) => { assert.equal(b.total, ref[i].total, a.slug + " " + i); assert.equal(b.plan, ref[i].plan); assert.deepEqual(b.math, ref[i].math, a.slug + " " + i + " math text"); n++; });
    }
  }
  assert.equal(n, 99);
});
await t("support grid: " + REF.grid.support.length + " (conversations, seats, AI%) points match the Python models", async () => {
  for (const g of REF.grid.support) {
    const a = DATA.apps[g.slug]; const r = supportBill(a, g.conv, g.seats, Math.floor(g.conv * g.rate + 1e-9));
    assert.equal(r.total, g.total, JSON.stringify(g)); assert.equal(r.plan, g.plan, JSON.stringify(g));
  }
});
await t("search grid: " + REF.grid.search.length + " synthetic stores match the Python models", async () => {
  for (const g of REF.grid.search) {
    const a = DATA.apps[g.slug]; const r = searchBill(a, g.store, 0);
    assert.ok(g.total === null ? r.total === null : close(r.total, g.total), g.slug + " " + JSON.stringify(g.store) + ": " + r.total + " vs " + g.total); assert.equal(r.plan, g.plan);
  }
});
await t("published headline numbers from Stillprice's posts are reproduced (Gorgias $550 plan -> $1,015; Zendesk $1,118; HubSpot $420; Chatty $199; Aide $39)", async () => {
  const m = (slug) => sampleBills(DATA.apps[slug])[1].total;
  assert.equal(m("gorgias"), 1015); assert.equal(m("zendesk"), 1118); assert.equal(m("hubspot-service-hub"), 420); assert.equal(m("chatty"), 199); assert.equal(m("aide"), 39); assert.equal(m("zipchat"), 300);
  assert.equal(sampleBills(DATA.apps.tidio)[1].total, 700);
});
await t("bundle is in sync with a local Stillprice checkout (skipped if the repo is absent)", async () => {
  const repo = process.env.STILLPRICE_REPO || fileURLToPath(new URL("..", import.meta.url)).replace(/\/$/, "");
  if (!existsSync(repo + "/data/apps.json")) { console.log("       (repo not found, skipped)"); return; }
  const live = JSON.parse(readFileSync(repo + "/data/apps.json", "utf8"));
  const stale = live.apps.filter((a) => JSON.stringify(a.params) !== JSON.stringify(DATA.apps[a.slug].params) || a.checked !== DATA.apps[a.slug].checked).map((a) => a.slug);
  if (stale.length) console.log("       NOTE: repo data has changed since the last sync for " + stale.join(", ") + ". Run: npm run sync-data");
  assert.equal(live.site.updated === DATA.meta.data_updated || stale.length > 0, true);
});

console.log("Vercel function contract");
await t("api/mcp.mjs default export works as a Vercel (req, res) handler with a pre-parsed body", async () => {
  const out = {};
  const res = { writeHead(s, h) { out.status = s; out.headers = h; }, end(b) { out.body = b; } };
  await vercelHandler({ method: "POST", url: "/api/mcp", headers: { accept: "application/json", host: "stillprice.com" }, body: { jsonrpc: "2.0", id: 9, method: "tools/call", params: { name: "get_recent_price_moves", arguments: { app: "LimeSpot", limit: 1 } } } }, res);
  assert.equal(out.status, 200); const j = JSON.parse(out.body); assert.equal(j.result.structuredContent.moves[0].price_changes[0].new, 79);
  const g = {}; await vercelHandler({ method: "GET", url: "/api/mcp", headers: { accept: "*/*", host: "stillprice.com", "x-forwarded-proto": "https" } }, { writeHead(s) { g.status = s; }, end(b) { g.body = JSON.parse(b); } });
  assert.equal(g.status, 200); assert.equal(g.body.endpoint, "https://stillprice.com/api/mcp");
});

server.close();
console.log("\n" + passed + " passed, " + failed + " failed");
if (failed) { console.log("Failed: " + failures.join("; ")); process.exit(1); }
