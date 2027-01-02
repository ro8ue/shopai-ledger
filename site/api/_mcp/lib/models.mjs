// Cost models. Faithful ports of Stillprice's own calc.py (support), calc_search.py (search & recommendations) and the
// Klaviyo / Omnisend / Postscript maths used by build_emailsms.py and site/klaviyo-calc.js (email & SMS).
// Every function takes the app's "params" object straight from data/*.json. Nothing here carries a price of its own.
// scripts/export_reference.py runs the original Python models and test.mjs checks this port against them
// (3 sample sizes x 29 apps, plus a grid of ~1,600 support and search inputs).

export function fmtMoney(x) {
  const s = x.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return "$" + (s.endsWith(".00") ? s.slice(0, -3) : s);
}
const m = fmtMoney;
const n = (x) => x.toLocaleString("en-US");
const plural = (k, w) => (k > 1 ? w + "s" : w);
const cheapest = (opts) => opts.filter((o) => o.total !== null).reduce((a, b) => (b.total < a.total ? b : a));

// ---------------------------------------------------------------- support (conversations, seats, AI-resolved)
const SUPPORT = {
  gorgias(p, conv, seats, ai) {
    const opts = p.plans.map(([name, base, tix, over, inclAi]) => {
      const extraT = Math.max(0, conv - tix), extraAi = Math.max(0, ai - inclAi);
      const t = base + extraT * over + extraAi * p.ai_unit;
      return { total: t, plan: name, math: [
        name + " plan " + m(base) + "/mo (includes " + n(tix) + " tickets, " + inclAi + " AI interactions)",
        "Tickets: " + n(conv) + " (AI-handled ones count as tickets too) → " + n(extraT) + " over × " + m(over) + " = " + m(extraT * over),
        "AI interactions: " + n(ai) + " − " + inclAi + " included = " + n(extraAi) + " × " + m(p.ai_unit) + " = " + m(extraAi * p.ai_unit)] };
    });
    const o = cheapest(opts);
    o.math.push("Cheapest plan at this size: " + o.plan + ", for " + m(o.total) + "/mo in total. Above your included AI allowance, Gorgias lists " + m(p.ai_overage_note) + " per interaction.");
    return o;
  },
  tidio(p, conv) {
    for (const [cap, price, name] of p.shared) {
      if (conv <= cap) return { total: price, plan: name + " (" + n(cap) + " conversations)", math: [
        "Lyro and your team share one quota: all " + n(conv) + " conversations count, AI and human together",
        "Smallest quota that fits: " + n(cap) + " conversations on " + name + " → " + m(price) + "/mo (monthly billing; annual billing is 2 months free)",
        "Total " + m(price) + "/mo"] };
    }
    const top = p.shared[p.shared.length - 1];
    return { total: null, plan: "Plus (quote)", math: [
      "Needs about " + n(conv) + " conversations a month, AI and human together.",
      "Tidio's public quotas stop at " + n(top[0]) + " conversations (" + m(top[1]) + "/mo). Above that, Plus is from " + m(p.plus_from) + "/mo plus usage, and the usage rates are not public. Not public, check site."] };
  },
  intercom(p, conv, seats, ai) {
    const s = seats * p.seat, f = ai * p.fin;
    return { total: s + f, plan: "Essential × " + seats + " " + plural(seats, "seat") + " + Fin", math: [
      "Seats: " + seats + " × " + m(p.seat) + " (monthly) = " + m(s), "Fin outcomes: " + n(ai) + " × " + m(p.fin) + " = " + m(f),
      "Total " + m(s + f) + "/mo. Outcomes can exceed full resolutions, since a handoff via a Fin workflow also counts."] };
  },
  zendesk(p, conv, seats, ai) {
    const s = seats * p.seat, inc = seats * p.incl_per_seat, ex = Math.max(0, ai - inc), u = ex * p.payg;
    return { total: s + u, plan: "Suite Team × " + seats + " + pay-as-you-go resolutions", math: [
      "Seats: " + seats + " × " + m(p.seat) + " (monthly) = " + m(s), "Automated resolutions: " + n(ai) + " − " + inc + " included = " + n(ex) + " × " + m(p.payg) + " = " + m(u),
      "Total " + m(s + u) + "/mo. With committed resolutions at " + m(p.committed) + ": " + m(s + ex * p.committed) + "/mo."] };
  },
  hubspot(p, conv, seats, ai) {
    const s = seats * p.seat, ex = Math.max(0, ai - p.incl_res), u = ex * p.unit;
    return { total: s + u, plan: "Professional × " + seats + " " + plural(seats, "seat"), math: [
      "Seats: " + seats + " × " + m(p.seat) + " (monthly) = " + m(s),
      "Resolutions: " + n(ai) + " − ~" + p.incl_res + " covered by 3,000 included credits = " + n(ex) + " × " + m(p.unit) + " = " + m(u),
      "Total " + m(s + u) + "/mo, plus " + m(p.onboarding) + " one-time onboarding."] };
  },
  free() { return { total: 0, plan: "Free", math: ["Free app, no usage fee listed. $0/mo."] }; },
  richpanel(p, conv, seats) {
    const s = seats * p.seat, use = conv * p.per_conv, a = Math.max(p.ai_min, use);
    return { total: s + a, plan: seats + " helpdesk " + plural(seats, "seat") + " + AI meter", math: [
      "Seats: " + seats + " × " + m(p.seat) + " (monthly) = " + m(s),
      "AI: " + n(conv) + " AI-handled conversations × ~" + m(p.per_conv) + " = " + m(use) + "; minimum " + m(p.ai_min) + " → " + m(a),
      "Total ≈ " + m(s + a) + "/mo (approximate: AI cost depends on tokens)."] };
  },
  reamaze(p, conv, seats, ai) {
    const s = seats * p.seat, inc = seats * p.incl_per_seat, ex = Math.max(0, ai - inc), u = ex * p.unit;
    return { total: s + u, plan: "Basic × " + seats + " " + plural(seats, "user"), math: [
      "Users: " + seats + " × " + m(p.seat) + " = " + m(s), "AI resolutions: " + n(ai) + " − " + inc + " included = " + n(ex) + " × " + m(p.unit) + " = " + m(u), "Total " + m(s + u) + "/mo"] };
  },
  freshdesk(p, conv, seats) {
    const s = seats * p.seat, packs = Math.ceil(conv / p.pack_size), u = packs * p.pack;
    return { total: s + u, plan: "Growth × " + seats + " (annual) + session packs", math: [
      "Seats: " + seats + " × " + m(p.seat) + " (annual billing) = " + m(s),
      "AI sessions: " + n(conv) + " AI-handled conversations → " + packs + " packs × " + m(p.pack) + " = " + m(u), "Total " + m(s + u) + "/mo"] };
  },
  zipchat(p, conv) {
    for (const [name, price, cap] of p.plans) {
      if (conv <= cap) return { total: price, plan: name, math: [n(conv) + " conversations fits " + name + " (~" + n(cap) + " conversations) → " + m(price) + "/mo (monthly billing)"] };
    }
    return { total: p.scale_plus_annual, plan: "Scale Plus (annual)", math: [
      n(conv) + " conversations exceeds Scale (~2,500). Scale Plus covers ~6,000 → " + m(p.scale_plus_annual) + "/mo billed annually (monthly-billing price not public)."] };
  },
  siena(p, conv, seats, ai) {
    if (p.platform == null) return { total: null, plan: "Quote only", math: [
      "Siena no longer publishes prices. Its pricing page is a quote form (Siena OS per ticket, your agents, deployment), with no dollar figures. Not public, check site."] };
    const u = ai * p.unit;
    return { total: p.platform + u, plan: "Platform + automation pack", math: [
      "Platform fee " + m(p.platform), "Automated tickets: " + n(ai) + " × " + m(p.unit) + " = " + m(u), "Total " + m(p.platform + u) + "/mo + support/implementation (not public)"] };
  },
  chatty(p, conv) {
    const opts = p.plans.map(([name, price, cap]) => {
      const ex = Math.max(0, conv - cap), t = price + ex * p.unit;
      return { total: t, plan: name, math: [name + " " + m(price) + " includes " + n(cap) + " AI conversations; " + n(ex) + " extra × " + m(p.unit) + " = " + m(ex * p.unit) + " → " + m(t)] };
    });
    const o = cheapest(opts); o.math.push("Cheapest plan at this size: " + o.plan + ", for " + m(o.total) + "/mo in total"); return o;
  },
  helpcenter(p, conv) {
    const opts = p.plans.map(([name, price, cap, over]) => {
      const ex = Math.max(0, conv - cap), t = price + ex * over;
      return { total: t, plan: name, math: [name + " " + m(price) + " includes " + n(cap) + " tickets; " + n(ex) + " extra × " + m(over) + " = " + m(ex * over) + " → " + m(t)] };
    });
    const o = cheapest(opts); o.math.push("Cheapest plan at this size: " + o.plan + ", for " + m(o.total) + "/mo in total (no AI agent, AI FAQs only)"); return o;
  },
  aide(p, conv) {
    const opts = [];
    for (const row of p.plans) {
      const [name, price, included] = row; const overRate = row.length > 3 ? row[3] : 0; const overCap = row.length > 4 ? row[4] : 0;
      const extra = Math.max(0, conv - included), extraCost = extra * overRate;
      if (extra === 0) { opts.push({ total: price, plan: name, math: [n(conv) + " conversations, assuming at least one AI reply each, fits " + name + " (" + n(included) + " AI replies/mo included) → " + m(price) + "/mo (monthly billing, no seat fees)"] }); continue; }
      if (!overRate || extraCost > overCap + 1e-9) continue;
      const total = price + extraCost;
      opts.push({ total, plan: name, math: [name + " " + m(price) + "/mo includes " + n(included) + " AI replies",
        n(conv) + " conversations, assuming at least one AI reply each → " + n(extra) + " extra × " + m(overRate) + " = " + m(extraCost),
        "Total " + m(price) + " + " + m(extraCost) + " = " + m(total) + "/mo (monthly billing, no seat fees). Extra replies cap at " + m(overCap) + "/mo, then AI pauses."] });
    }
    if (!opts.length) return { total: null, plan: "Above published paid caps", math: ["This many AI replies is above the published paid plans and their extra reply caps."] };
    const o = cheapest(opts);
    if (opts.length > 1) o.math = [...o.math, "Cheapest plan at this size: " + o.plan + ", for " + m(o.total) + "/mo in total"];
    return o;
  },
  dori(p, conv) {
    // Dori bills per AI reply; Dori's published average is 1.6 AI replies per chat.
    const ratio = p.replies_per_chat, replies = Math.round(conv * ratio * 1e6) / 1e6;
    const lead = n(conv) + " conversations × " + ratio + " AI replies per chat (Dori's published average) = " + n(replies) + " AI replies";
    for (const [name, price, included] of p.plans) {
      if (replies <= included) return { total: price, plan: name, math: [lead,
        n(replies) + " AI replies fits " + name + " (" + n(included) + " AI replies/mo included) → " + m(price) + "/mo (monthly billing, flat plan, no overage, no seat fees)"] };
    }
    const top = p.plans[p.plans.length - 1];
    return { total: null, plan: "Enterprise (custom)", math: [lead + ", above " + top[0] + " (" + n(top[2]) + " AI replies/mo). Enterprise is a custom flat price. Not public, check site."] };
  },
  vosaire(p, conv) {
    const ratio = p.replies_per_chat, replies = Math.round(conv * ratio * 1e6) / 1e6;
    const lead = n(conv) + " conversations × " + ratio + " AI replies per conversation (Stillprice assumption for every conversation) = " + n(replies) + " AI replies";
    for (const [name, price, included] of p.plans) {
      if (replies <= included) return { total: price, plan: name, math: [lead,
        n(replies) + " AI replies fits " + name + " (" + n(included) + " AI replies/mo included) → " + m(price) + "/mo (monthly billing, plan price only, no seat fees; excludes Meta's WhatsApp fees)"] };
    }
    const top = p.plans[p.plans.length - 1];
    return { total: null, plan: "Above published plans", math: [lead + ", above " + top[0] + " (" + n(top[2]) + " AI replies/mo). According to Vosaire's team, Pro is Vosaire's largest Shopify plan today."] };
  },
  merrows(p, conv) {
    const credits = conv, opts = [];
    for (const [name, price, included, overRate] of p.plans) {
      const extra = Math.max(0, credits - included);
      if (extra === 0) { opts.push({ total: price, plan: name, math: [n(conv) + " chat or email conversations at 1 credit each = " + n(credits) + " credits, which fits " + name + " (" + n(included) + " credits/mo included) → " + m(price) + "/mo (monthly billing, no seat fees, chat and email only)"] }); continue; }
      if (!overRate) continue;
      const extraCost = extra * overRate, total = price + extraCost;
      opts.push({ total, plan: name, math: [name + " " + m(price) + "/mo includes " + n(included) + " credits",
        n(conv) + " chat or email conversations at 1 credit each = " + n(credits) + " credits → " + n(extra) + " extra × " + m(overRate) + " = " + m(extraCost),
        "Total " + m(price) + " + " + m(extraCost) + " = " + m(total) + "/mo (monthly billing, no seat fees, chat and email only)."] });
    }
    if (!opts.length) return { total: null, plan: "Above published paid plans", math: ["This volume is above the published paid plans. Enterprise is quoted."] };
    const o = cheapest(opts);
    if (opts.length > 1) o.math = [...o.math, "Cheapest plan at this size: " + o.plan + ", for " + m(o.total) + "/mo in total"];
    return o;
  },
  spur(p, conv, seats) {var opts=[];for(var i=0;i<p.plans.length;i++){var r=p.plans[i],name=r[0],price=r[1],included=r[2],inclSeats=r[3],missing=Math.max(0,conv-included),packs=Math.ceil(missing/p.credit_pack);if(packs>p.max_packs)continue;var disc=0;for(var j=0;j<p.bulk_discounts.length;j++){if(packs>=p.bulk_discounts[j][0]){disc=p.bulk_discounts[j][1];break;}}var cc=Math.round((packs*p.credit_pack_price*(1-disc)+1e-9)*100)/100,es=Math.max(0,seats-inclSeats),sc=es*p.extra_seat,t=Math.round((price+cc+sc)*100)/100;var lines=[name+' '+m(price)+'/mo includes '+n(included)+' AI credits and '+inclSeats+' user seats',n(conv)+' conversations × 1 AI reply = '+n(conv)+' AI credits; AI actions and images not included'];lines.push(packs?n(missing)+' credits over → '+n(packs)+' pack'+(packs===1?'':'s')+' of '+n(p.credit_pack)+' × '+m(p.credit_pack_price)+(disc?' less '+Math.round(disc*100)+'% bulk discount':'')+' = '+m(cc):'Fits the included monthly AI credits');lines.push(es?'Extra user seats: '+es+' × '+m(p.extra_seat)+' = '+m(sc):seats+' user seat'+(seats===1?'':'s')+': included');lines.push('Total '+m(t)+'/mo (monthly billing, excludes WhatsApp message charges)');opts.push({total:t,base:price,extra:Math.round((cc+sc)*100)/100,extraLabel:'Extra AI credits and user seats',plan:name,math:lines});}if(!opts.length)return {total:null,base:null,extra:null,extraLabel:'Not confirmed',plan:'Above published credit calculator',math:[n(conv)+' conversations need more extra AI credits than Spur\'s published calculator shows (up to '+n(p.max_packs*p.credit_pack)+'). Not confirmed, check site.']};var o=cheapest(opts);o.math.push('Cheapest plan at this size: '+o.plan+', for '+m(o.total)+'/mo in total');return o;} ,
};
// data/apps.json "model" -> function (the JSON uses "intercom" and "hubspot" for these two)
export function supportBill(app, conv, seats, ai) {
  const fn = SUPPORT[app.model];
  if (!fn) throw new Error("No cost model for " + app.slug + " (" + app.model + ")");
  return fn(app.params, conv, seats, ai);
}
export const aiInteractions = (conv, ratePct) => Math.floor((conv * ratePct) / 100 + 1e-9);

// ---------------------------------------------------------------- search & recommendations
const LAB = { products: "products", sessions: "monthly sessions", orders: "orders/mo", revenue: "revenue/mo", requests: "search requests/mo" };
const sf = (metric, v) => (metric === "revenue" ? m(v) : n(v));
const SEARCH = {
  free() { return { total: 0, plan: "Free", math: ["Free app, no usage fee. $0/mo (your Shopify plan is a separate cost)."] }; },
  tiered(p, s) {
    const k = p.metric, v = s[k];
    for (const [name, price, cap] of p.plans) {
      if (v <= cap) return { total: price, plan: name, math: ["Your store: " + sf(k, v) + " " + LAB[k], "Cheapest plan that covers it: " + name + " (up to " + sf(k, cap) + " " + LAB[k] + "), " + m(price) + "/mo on monthly billing."] };
    }
    const top = p.plans[p.plans.length - 1];
    return { total: null, plan: "Above published plans", math: ["Your store: " + sf(k, v) + " " + LAB[k],
      "The largest published plan, " + top[0] + ", stops at " + sf(k, top[2]) + " " + LAB[k] + " (" + m(top[1]) + "/mo). Above that it's a custom quote. Not public, check site."] };
  },
  algolia(p, s) {
    const r = s.requests, ex = Math.max(0, r - p.incl), u = (ex / 1000) * p.unit, ub = (ex / 1000) * p.unit_basic;
    const ru = Math.round(u * 100) / 100, rub = Math.round(ub * 100) / 100;
    const lines = ["Search requests: " + n(r) + " − " + n(p.incl) + " included = " + n(ex) + " extra", (ex / 1000).toLocaleString("en-US", { maximumFractionDigits: 0 }) + "K × " + m(p.unit) + " per 1K = " + m(ru) + "/mo (Grow Plus, with AI ranking/synonyms)"];
    if (s.products !== undefined) lines.push("Records: " + n(s.products) + " products fit within the " + n(p.records_incl) + " included records (variants/replicas can add more)");
    lines.push("Keyword-only Grow would be " + m(rub) + "/mo. Developer/integration time not included.");
    return { total: ru, plan: "Grow Plus (pay as you go)", math: lines };
  },
  limespot(p, s) {
    const rev = s.revenue;
    for (const [cap, price] of p.agents) {
      if (cap === null || rev <= cap) {
        const band = cap === null ? "over " + m(p.agents[p.agents.length - 2][0]) : "up to " + m(cap);
        return { total: price, plan: "Growth Agents", math: ["Your store: " + m(rev) + " revenue/mo", "Growth Agents, " + band + " revenue/30 days: " + m(price) + "/mo (priced on revenue, monthly billing)."] };
      }
    }
    throw new Error("no LimeSpot band");
  },
  quote(p, s, i) { return { total: p.totals[i], plan: p.plans[i], math: [p.msgs[i]] }; },
};
export function searchBill(app, store, sizeIndex) {
  const fn = SEARCH[app.model];
  if (!fn) throw new Error("No cost model for " + app.slug + " (" + app.model + ")");
  return fn(app.params, store, sizeIndex);
}
// Which store inputs a search app needs. quote-model apps (Boost, Klevu, Nosto) cannot be estimated for arbitrary stores.
export function searchNeeds(app) {
  switch (app.model) {
    case "free": return [];
    case "tiered": return [app.params.metric];
    case "algolia": return ["requests"];
    case "limespot": return ["revenue"];
    default: return null;
  }
}

// ---------------------------------------------------------------- email & SMS (mirrors site/klaviyo-calc.js)
const em = (x) => {
  if (x === null || x === undefined) return "Not public";
  const r = Math.round(x * 100) / 100;
  return Math.abs(r - Math.round(r)) < 1e-9 ? "$" + Math.round(r).toLocaleString("en-US") : "$" + r.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
};
export const EMAIL_PROFILE_TIERS = [2500, 15000, 75000];

export function klaviyoBill(K, profiles, texts, plan, sender) {
  const ratio = sender === "shortcode" ? K.us_shortcode_ratio : K.us_tollfree_ratio;
  const emailPlan = plan === "marketing" ? K.marketing_plan[String(profiles)] : K.email_plan[String(profiles)];
  let sms, smsNote;
  if (texts <= 0) { sms = 0; smsNote = "No SMS selected ($5 of mobile messages included in paid Email plan)."; }
  else {
    const need = Math.ceil(texts * ratio);
    const tiers = K.sms_spend_tiers_used.concat(K.sms_spend_examples.map((x) => [x[1], x[0]])).sort((a, b) => a[0] - b[0]);
    const t = tiers.find((x) => x[0] >= need);
    if (t) { sms = t[1]; smsNote = n(texts) + " US texts × " + ratio + " = " + n(need) + " credits → " + em(t[1]) + "/mo spend tier (up to " + n(t[0]) + " credits, carrier fees included)."; }
    else { sms = null; smsNote = n(texts) + " US texts × " + ratio + " = " + n(need) + " credits, above the highest verified spend tier we track (" + n(tiers[tiers.length - 1][0]) + " credits). Check Klaviyo's official calculator."; }
  }
  const label = plan === "marketing" ? "Marketing" : "Email";
  return { total: sms === null ? null : emailPlan + sms, plan: "Klaviyo " + label + (texts > 0 ? " + US SMS" : ""), math: [
    label + " plan at " + n(profiles) + " active profiles: " + em(emailPlan) + "/mo", smsNote, "AI add-ons (beyond $10/mo Composer & 10 Customer Agent resolutions) not included."] };
}
export function omnisendBill(O, profiles, texts) {
  let ot = O.tiers_used[0];
  for (const t of O.tiers_used) if (t[0] <= profiles) ot = t;
  const emailCost = texts > 0 ? ot[2] : ot[1];
  const planName = texts > 0 ? "Pro (required for SMS)" : "Standard (email only)";
  let sms = 0, smsNote = "No SMS selected.";
  if (texts > 0) {
    let rate = O.sms_rates[0][1];
    for (let step = 0; step < 4; step++) {
      const spend = texts * rate; let nr = O.sms_rates[0][1];
      for (const r of O.sms_rates) if (spend >= r[0]) nr = r[1];
      rate = nr;
    }
    const raw = texts * rate; sms = Math.round(raw);
    smsNote = n(texts) + " US texts × $" + rate + " = " + em(raw) + " (rounded to " + em(sms) + "; carrier fees not stated).";
  }
  return { total: emailCost + sms, plan: "Omnisend " + planName + (texts > 0 ? " + US SMS" : ""), math: [planName + " at " + n(profiles) + " contacts: " + em(emailCost) + "/mo", smsNote, "List price (excludes 30% first-3-months intro promo)."] };
}
export function postscriptBill(P, texts) {
  if (texts <= 0) return { total: 0, plan: "No SMS selected", math: ["No SMS selected. Postscript is SMS only and does not publish email pricing."] };
  const out = ["Starter", "Growth", "Professional"].map((nm) => {
    const [base, rate, floor] = P.plans[nm];
    const msg = texts * rate, carrier = texts * P.carrier_sms;
    return { plan: nm, base, rate, floor, msg, carrier, total: Math.round(Math.max(floor, base + msg + carrier) * 100) / 100 };
  }).sort((a, b) => a.total - b.total);
  const b = out[0];
  const note = b.plan + ": " + em(b.base) + " base + " + n(texts) + " × $" + b.rate + " (" + em(b.msg) + ") + " + n(texts) + " × $" + P.carrier_sms + " avg US carrier (" + em(b.carrier) + ")" + (b.floor > 0 && b.total === b.floor ? " → " + em(b.floor) + " minimum" : "") + ".";
  return { total: b.total, plan: "Postscript " + b.plan + " (SMS only, no email)", math: [note, "Postscript does not publish email pricing, so this is SMS only (not like-for-like with Klaviyo + email).", "Optional AI Plan is +$" + P.ai_plan + "/mo extra."] };
}

// Emailwish: email only, on the Shopify App Store email allowances. The Free plan's limits come from emailwish.com.
export function emailwishBill(E, profiles, emails) {
  const opts = [];
  for (const p of E.plans) {
    const extra = Math.max(0, emails - p.emails);
    if (extra && p.overage_per_1000 === null) continue;
    if (p.monthly === 0 && profiles > p.website_contacts) continue;
    const rate = p.overage_per_1000 || 0;
    const ec = Math.round(extra * rate / 1000 * 100) / 100;
    const total = Math.round((p.monthly + ec) * 100) / 100;
    const label = p.name === p.website_name ? p.name : p.name + " (" + p.website_name + ")";
    const money = (x) => fmtMoney(x);
    const math = extra
      ? [label + ": " + money(p.monthly) + "/mo includes " + n(p.emails) + " emails",
         n(emails) + " emails - " + n(p.emails) + " included = " + n(extra) + " extra emails × $" + rate + " per 1,000 = " + money(ec),
         "Total: " + money(p.monthly) + " + " + money(ec) + " = " + money(total) + "/mo (email only)"]
      : [n(emails) + " emails fits " + label + " (" + n(p.emails) + " emails/mo included): " + money(total) + "/mo (email only)"];
    opts.push({ total, plan: "Emailwish " + label + " (email only)", math });
  }
  opts.sort((a, b) => a.total - b.total);
  return opts[0];
}
