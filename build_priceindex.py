# ---- /price-index: December 2026 Shopify App Price Index (generated from the verified 33-app dataset; exec'd by build.py after build_emailsms.py)
import statistics as _st
PI_FN = "price-index.html"
PI_DATE = "2026-12-21"          # publication / last full re-check date (Richpanel was the only price change on this check)
PI_FIRST = "2026-12-14"         # date every price was first read by hand for this index
PI_CHECKED = "2026-12-21"       # date every price was last checked (data/*.json "checked")
def _pix(x, n=1): return f"{x:.{n}f}x"
def _mon(o): return o["total"]
_SUP = [a for a in A]; _SEA = [a for a in SA]
assert len(_SUP) == 18 and len(_SEA) == 11 and len(_SUP) + len(_SEA) + 4 == 33
_SUPS = sorted(_SUP, key=sortkey); _SEAS = sorted(_SEA, key=ssort)
# ---- verified headline figures, all computed from the dataset (asserted against the published report)
_pub3 = [a for a in _SUP if all(o["total"] is not None for o in a["est"])]
assert len(_pub3) == 16
_med = [_st.median([a["est"][k]["total"] for a in _pub3]) for k in range(3)]
assert _med == [89.5, 339.0, 1202.0], _med
_paid_med = [a for a in _SUP if a["est"][1]["total"] not in (None, 0)]
_lo = min(_paid_med, key=lambda a: a["est"][1]["total"]); _hi = max(_paid_med, key=lambda a: a["est"][1]["total"])
assert (_lo["slug"], _lo["est"][1]["total"], _hi["slug"], _hi["est"][1]["total"]) == ("aide", 39, "zendesk", 1118)
_paid_large = [a for a in _SUP if a["est"][2]["total"] not in (None, 0)]
_lo_large = min(_paid_large, key=lambda a: a["est"][2]["total"]); _hi_large = max(_paid_large, key=lambda a: a["est"][2]["total"])
PI_SPREAD = _hi["est"][1]["total"] / _lo["est"][1]["total"]; assert _pix(PI_SPREAD) == "28.7x"
_gor = BY["gorgias"]; _gor_head = [p for p in _gor["plans"] if p["monthly"]][0]
assert (_gor_head["name"], _gor_head["monthly"]) == ("Starter", 40)
PI_GOR = _gor["est"][1]["total"] / _gor_head["monthly"]; assert _gor["est"][1]["total"] == 1015 and _pix(PI_GOR) == "25.4x"
_OPAQUE = [a for a in _SUP + _SEA if a["est"][2]["total"] is None]
assert {a["slug"] for a in _OPAQUE} == {"siena-ai", "tidio", "klevu", "nosto", "boost-ai-search", "fast-simon", "wiser"} and len(_OPAQUE) == 7
_NOSIZE = [a for a in _OPAQUE if all(o["total"] is None for o in a["est"])]
assert {a["slug"] for a in _NOSIZE} == {"siena-ai", "klevu", "nosto"}
_rp = BY["richpanel"]; assert [o["total"] for o in _rp["est"]] == [289, 378, 1245]
_ls = SBY["limespot"]; assert [o["total"] for o in _ls["est"]] == [79, 299, 899]
_sp3 = [SBY[s] for s in ("searchanise", "rebuy", "algolia", "doofinder", "limespot")]
_smed = [_st.median([a["est"][k]["total"] for a in _sp3]) for k in range(3)]
assert _smed == [35, 87.5, 376.25], _smed
assert [x["total"] for x in KL] == [105, 570, 2080] and [x["total"] for x in OL] == [86, 501, 1809]
_PS3 = [PBEST[k]["total"] for k in range(3)]; assert _PS3 == [49, 240.3, 1201.5]
_ngor_aide = BY["gorgias"]["est"][2]["total"] / BY["aide"]["est"][2]["total"]; assert _pix(_ngor_aide) == "24.4x"
def _mm(a, k): return money(a["est"][k])
# ---- affiliate / founder-request labelling (same wording as the rest of the site)
PI_AFF = {"gorgias", "searchanise", "omnisend"}; PI_FOUNDER = {"merrows", "aide", "dori"}
def _mark(slug): return "**" if slug in PI_AFF else ("*" if slug in PI_FOUNDER else ("†" if slug == "emailwish" else ("‡" if slug in ("spur", "vosaire") else "")))
_DISC = ("<p class=muted>* Listed at the founder's request (Merrows, Aide, Dori). ** Affiliate partner (Gorgias, Searchanise, Omnisend): Stillprice may earn a commission if a reader signs up through a link labelled &quot;affiliate link&quot;, at no extra cost. "
         "† Listing requested by Emailwish's team. Emailwish is not an affiliate. ‡ Listing requested by Spur's team. Spur is not an affiliate. Listing requested by Vosaire's team. Vosaire is not an affiliate. None of these relationships changes a price, the math or the sort order. See the <a href='disclosure.html'>affiliate disclosure</a>.</p>")
def _td(o, mx, k, lab):
    t = o["total"]
    return f"<td class=n data-l='{lab}' data-sort='{'' if t is None else t}'>{cell(o, mx, o['_txt'])}<span class=muted style='font-weight:400'>{e(o['plan'])}</span></td>"
def _row(name, slug, typ, mech, ests, mx, fnlink, mark):
    nm = f"<a href='{fnlink}'><b>{e(name)}</b></a>" + (f"<sup>{mark}</sup>" if mark else "")
    tds = "".join(_td(o, mx[k], k, lab) for k, (o, lab) in enumerate(zip(ests, ("Small", "Medium", "Large"))))
    return f"<tr><td data-sort='{e(name.lower())}'>{nm}<br><span class=muted>{e(typ)}</span><br><a class=muted href='{fnlink}'>Stillprice pricing page →</a></td><td>{mech}</td>{tds}</tr>"
def _pi_table(tid, caption, rows, first, second):
    head = f"<thead><tr><th scope=col aria-sort=none>{first}</th><th scope=col>{second}</th>" + "".join(f"<th scope=col aria-sort=none class=sortable data-col={i}>{lab}</th>" for i, lab in enumerate(("Small", "Medium", "Large"), start=2)) + "</tr></thead>"
    return f"<div class=tw><table class='cmp pi-table' id='{tid}'><caption class=muted style='text-align:left;padding:10px 12px 0'>{caption}</caption>{head}<tbody>{rows}</tbody></table></div>"
# support
_mx = [colmax(_SUPS, k) for k in range(3)]
for a in _SUPS:
    for o in a["est"]: o["_txt"] = money(o)
_sup_rows = "".join(_row(a["name"], a["slug"], a["type"], e(a["ai_short"]), a["est"], _mx, f"{a['slug']}-pricing.html", _mark(a["slug"])) for a in _SUPS)
# search
_mxs = [colmax(_SEAS, k) for k in range(3)]
for a in _SEAS:
    for o in a["est"]: o["_txt"] = smoney(o).replace("Not public / check site", "Not public")
_sea_rows = "".join(_row(a["name"], a["slug"], a["type"], e(a["ai_short"]) + f"<br><span class=muted>Billed on: {e(a['unit'])}</span>", a["est"], _mxs, f"{a['slug']}-pricing.html", _mark(a["slug"])) for a in _SEAS)
# email & sms (4 apps; Postscript is SMS only and Emailwish is email only, so both are flagged)
def _eo(total, plan, txt): return {"total": total, "plan": plan, "_txt": txt}
_EML = [
 ("Omnisend", "omnisend", "Email + SMS (Pro)", "Billable contacts + SMS credits", [_eo(x["total"], f"Pro {em(x['pro'])} + SMS {em(x['sms'])}", em(x["total"])) for x in OL]),
 ("Klaviyo", "klaviyo", "Email + SMS", "Active profiles + monthly mobile spend", [_eo(x["total"], f"Email {em(x['email'])} + SMS {em(x['sms'])}", em(x["total"])) for x in KL]),
 ("Postscript", "postscript", "SMS only", "Starter + average carrier fees; email prices not public", [_eo(PBEST[k]["total"], "SMS only, Starter", ap(PBEST[k]["total"])) for k in range(3)]),
 ("Emailwish", "emailwish", "Email only", "Monthly plan + extra emails (Shopify App Store allowances)", [_eo(x["total"], x["name"] + ", email only", em(x["total"])) for x in EWL]),
]
assert [x["total"] for x in EWL] == [65, 187, 709]
_mxe = [max(r[4][k]["total"] for r in _EML) for k in range(3)]
_eml_rows = "".join(_row(n, s, t, e(mech), es, _mxe, f"{s}-pricing.html", _mark(s)) for n, s, t, mech, es in _EML)
# ---- sections
def _sizes_block():
    sup = " &middot; ".join(f"<b>{s['label'].split()[0]}</b>: {s['conv']:,} conversations/mo, {s['seats']} seat{'s' if s['seats'] > 1 else ''}" for s in SIZES)
    sea = " &middot; ".join(f"<b>{s['label'].split()[0]}</b>: {s['products']:,} products, {s['orders']:,} orders/mo, {m(s['revenue'])} revenue/mo, {s['sessions']:,} sessions/mo, {s['requests']:,} search requests/mo" for s in SSIZES)
    eml = " &middot; ".join(f"<b>{s['label']}</b>: {s['contacts']:,} contacts, {s['emails']:,} emails/mo, {s['sms_subs']:,} SMS subscribers, {s['sms']:,} US texts/mo" for s in ES_)
    return ("<h2 id=store-sizes>Store sizes used</h2><p>Every bill below is for the same three hypothetical stores. All assumptions are Stillprice's own, not the vendors'.</p>"
            f"<div class=box><p><b>Support:</b> {sup}. AI resolves {int(RATE*100)}% of conversations.</p><p><b>Search &amp; recommendations:</b> {sea}.</p><p><b>Email &amp; SMS:</b> {eml}.</p></div>")
_QA = ("<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b> What 33 Shopify AI apps really cost a small, medium and large store in December 2026, from official pricing pages (checked by hand " + hd(PI_FIRST) + "; re-checked " + hd(PI_DATE) + ", when Richpanel was the only price that changed). All figures are monthly list prices in USD."
 "<ul>"
 f"<li><b>Support bills span {_pix(PI_SPREAD)} at medium size.</b> The lowest paid medium-store support bill is {_mm(_lo,1)} (Aide<sup>*</sup>); the highest published is {_mm(_hi,1)} (Zendesk). The median across the {len(_pub3)} support apps that publish a bill at all three sizes (including free Shopify Inbox) is {m(_med[0])} small, {m(_med[1])} medium and {m(_med[2])} large (Stillprice arithmetic).</li>"
 f"<li><b>The headline price is not the bill.</b> Gorgias<sup>**</sup> lists Starter at {m(_gor_head['monthly'])} a month, but its medium-store bill is {_mm(_gor,1)}, which is {_pix(PI_GOR)} the Starter price (Stillprice arithmetic). Its small and large bills are {_mm(_gor,0)} and {_mm(_gor,2)}.</li>"
 "<li><b>AI is billed by the unit, and the unit price runs from $0.20 to $2.00</b>: about $0.20 per AI-handled conversation at Richpanel (with a $200 a month AI minimum) up to $2.00 per automated resolution pay-as-you-go at Zendesk.</li>"
 f"<li><b>{len(_OPAQUE)} of the 33 apps do not publish a large-store bill</b> (Siena AI, Tidio, Klevu, Nosto, Boost AI Search, Fast Simon, Wiser). Three of them (Siena AI, Klevu, Nosto) publish no bill at any size. Stillprice says &quot;Not public&quot; and does not estimate.</li>"
 f"<li><b>Richpanel lowered its sample-store bills on 21 Dec 2026</b> after its pricing page showed a cheaper Pro seat ({m(89)}) again: small {m(319)} to {m(_rp['est'][0]['total'])}, medium {m(438)} to {m(_rp['est'][1]['total'])}, large {m(1395)} to {m(_rp['est'][2]['total'])}.</li>"
 f"<li><b>LimeSpot raised its sample-store bills on 14 Dec 2026</b> after moving to a single revenue-based plan: small {m(19.99)} to {m(_ls['est'][0]['total'])}, medium {m(149.99)} to {m(_ls['est'][1]['total'])}, large {m(525)} to {m(_ls['est'][2]['total'])}.</li>"
 f"<li><b>In email and SMS, Omnisend is cheaper than Klaviyo at every size we track</b>: {em(OL[0]['total'])} vs {em(KL[0]['total'])} (small), {em(OL[1]['total'])} vs {em(KL[1]['total'])} (medium), {em(OL[2]['total'])} vs {em(KL[2]['total'])} (large).</li>"
 "</ul><p class=muted style='margin:10px 0 0'><b>Disclosure:</b> Gorgias, Searchanise and Omnisend are affiliate partners; Merrows, Aide and Dori are listed at their founders' request; Emailwish listing requested by Emailwish's team. Listing requested by Spur's team. Listing requested by Vosaire's team. None of this changes a price or a sort order. <a href='#methodology'>Methodology and disclosures</a>.</p></div>")
_METERS = [
 ("Zendesk", "zendesk-pricing.html", "$2.00", "per automated resolution, pay-as-you-go ($1.50 committed), plus seats", ""),
 ("Gorgias", "gorgias-pricing.html", "$1.50", "per automated interaction past the plan's included AI Agent block (the block itself is $1.00 each monthly, $0.90 annual; each interaction also counts as a ticket)", "**"),
 ("Intercom Fin", "intercom-fin-pricing.html", "$0.99", "per Fin outcome, on top of per-seat fees", ""),
 ("Re:amaze", "reamaze-pricing.html", "$0.85", "per resolution after a small per-user allowance, plus seats", ""),
 ("HubSpot Service Hub (Customer Agent)", "hubspot-service-hub-pricing.html", "$0.50", "per resolution via credits; Professional seats required", ""),
 ("Chatty", "chatty-pricing.html", "$0.40", "per extra AI conversation over the plan allowance", ""),
 ("Richpanel", "richpanel-pricing.html", "About $0.20", "per AI-handled conversation, with a $200 a month AI minimum, plus $119 seats", ""),
]
_meter_rows = "".join(f"<tr><th scope=row><a href='{u}'><b>{e(n)}</b></a>" + (f"<sup>{mk}</sup>" if mk else "") + f"</th><td class=n><b>{p}</b></td><td>{e(d)}</td></tr>" for n, u, p, d, mk in _METERS)
_meters = ("<h2 id=ai-meter-rates>AI meter rates</h2><p>The AI line item is metered, and the meter is different at every vendor. From the cheapest unit to the dearest, the published rates are:</p>"
 f"<div class=tw><table class=plans><caption class=muted style='text-align:left;padding:10px 12px 0'>Published AI unit prices, USD</caption><thead><tr><th scope=col>App</th><th scope=col>Rate</th><th scope=col>What the meter counts</th></tr></thead><tbody>{_meter_rows}</tbody></table></div>"
 "<p>Chatty is the only support app whose large-store bill grows faster than volume: $59.99 to $1,399 is 23.3x for a 20x jump in volume (Stillprice arithmetic). Aide's is 3.8x ($39 to $149). Gorgias's large-store bill is 24.4x Aide's ($3,635 vs $149, Stillprice arithmetic).</p>" + _DISC)
_WHY = {
 "siena-ai": "No public prices since 5 Dec 2026 (pricing page became a &quot;Get pricing&quot; form). Not public at any size.",
 "tidio": "Public quotas stop at 1,000 conversations; Plus is quote-based above that.",
 "klevu": "Custom quote. Not public at any size.",
 "nosto": "Custom quote by GMV, traffic and modules. Not public at any size.",
 "boost-ai-search": "Stops publishing sample-store bills at the medium size (medium and large not public).",
 "fast-simon": "Stops publishing sample-store bills at the medium size (medium and large above published plans).",
 "wiser": "Large store is above Wiser's published plans.",
}
_op_rows = "".join(f"<tr><th scope=row><a href='{a['slug']}-pricing.html'><b>{e(a["name"])}</b></a><br><span class=muted>{e(a['type'])}</span></th><td>{_WHY[a['slug']]}</td></tr>" for a in sorted(_OPAQUE, key=lambda a: a["name"]))
_opaque = (f"<h2 id=opaque-large-store-pricing>Opaque large-store pricing</h2><p>{len(_OPAQUE)} of the 33 tracked apps do not publish a large-store bill. Stillprice shows &quot;Not public&quot; rather than guess. Three of them (Siena AI, Klevu, Nosto) have no published bill at any size.</p>"
 f"<div class=tw><table class=plans><caption class=muted style='text-align:left;padding:10px 12px 0'>Apps with no published large-store bill</caption><thead><tr><th scope=col>App</th><th scope=col>Why it is not public</th></tr></thead><tbody>{_op_rows}</tbody></table></div>")
_moves = (
 "<h2 id=notable-recent-price-moves>Notable recent price moves</h2><p>Stillprice started tracking on 18 Oct 2026 and re-reads every pricing page weekly. Five moves matter most for the numbers above; the dated, sourced list of all " + str(len(MOVES)) + " entries is on <a href='price-moves.html'>Price moves</a>.</p>"
 "<div class=tw><table class=plans><caption class=muted style='text-align:left;padding:10px 12px 0'>Largest changes to sample-store bills</caption><thead><tr><th scope=col>Date</th><th scope=col>App</th><th scope=col>What moved</th></tr></thead><tbody>"
 "<tr><td>21 Dec 2026</td><td><a href='richpanel-pricing.html'><b>Richpanel</b></a></td><td>Pricing page lists Pro ($89 per seat monthly, $69 annual) and Pro Max ($119, $99) again, so the estimate uses the cheaper Pro seat. Bills: small $319 to $289, medium $438 to $378, large $1,395 to $1,245.</td></tr>"
 "<tr><td>14 Dec 2026</td><td><a href='limespot-pricing.html'><b>LimeSpot</b></a></td><td>Replaced Turbo and Max with one revenue-based plan, Growth Agents. Sample-store bills: small $19.99 to $79, medium $149.99 to $299, large $525 to $899.</td></tr>"
 "<tr><td>5 Dec 2026</td><td><a href='richpanel-pricing.html'><b>Richpanel</b></a></td><td>Our record changed to one plan: $119 per seat monthly ($99 annual) plus metered AI. Bills: small $289 to $319, medium $378 to $438, large $1,245 to $1,395. Reversed on 21 Dec (see above).</td></tr>"
 "<tr><td>5 Dec 2026</td><td><a href='siena-ai-pricing.html'><b>Siena AI</b></a></td><td>Pricing page became a &quot;Get pricing&quot; form with no dollar figures. Now shown as not public at every size.</td></tr>"
 "<tr><td>23 Nov 2026</td><td><a href='tidio-pricing.html'><b>Tidio</b></a></td><td>Lyro and the human team now share one monthly conversation quota. Small store $68 to $140; medium now $700; large still not public.</td></tr>"
 "</tbody></table></div>"
 "<p class=muted>Weekly re-check on Mon 21 Dec 2026: Richpanel is the only price change across the 29 tracked apps; the other 28 are at the same published prices as 14 Dec. The copy of Richpanel's page we saved on 14 Dec already showed Pro and Pro Max, so the change may predate our 14 Dec check.</p>")
_meth = (
 "<h2 id=methodology>Methodology &amp; disclosures</h2>"
 "<p><b>Sources.</b> Every price comes from the vendor's official pricing page or its official Shopify App Store listing, read by hand. No scraping, no third-party price lists. If a number is not published, Stillprice says &quot;Not public&quot; instead of guessing. Pages are re-checked weekly and changes are logged on the <a href='changelog.html'>change log</a>.</p>"
 "<p><b>How the bills are built.</b> Stillprice picks the cheapest published plan that covers the store, at monthly-billing prices where published (annual where only annual is public). Included allowances are subtracted first. Excluded: taxes, one-time fees, optional add-ons, SMS, voice and WhatsApp fees on support apps, and negotiated discounts. Support assumes the AI resolves 50% of conversations. Ratios and medians marked &quot;Stillprice arithmetic&quot; are calculated from the published figures and nothing else. Full detail: <a href='methodology.html'>how we calculate</a>.</p>"
 "<div class=callout><b>Disclosures (required).</b><ul>"
 "<li><b>Gorgias</b> (since 18 Oct 2026), <b>Searchanise</b> (since 24 Oct 2026) and <b>Omnisend</b> (since 22 Dec 2026) are affiliate partners: Stillprice may earn a commission if a reader signs up through a link labelled &quot;affiliate link&quot;, at no extra cost. Links on this page go to Stillprice's own pricing pages, official-pricing links elsewhere go straight to the vendor with no affiliate code, and affiliate status never changes prices, the math or the sort order (always by estimated cost).</li>"
 "<li><b>Merrows</b>, <b>Aide</b> and <b>Dori</b> are listed at their founders' request. They are not affiliates.</li>"
 "<li><b>Emailwish</b>: listing requested by Emailwish's team. It is not an affiliate.</li>"
"<li><b>Spur</b>: listing requested by Spur's team. It is not an affiliate.</li>"
"<li><b>Vosaire</b>: listing requested by Vosaire's team. It is not an affiliate. Estimates assume 2 AI replies for every conversation.</li>"
 "<li>Stillprice is independent and not owned by Shopify or any app listed. Stillprice may offer clearly labelled sponsored placements (see <a href='advertise.html'>Advertise</a>); sponsored content never changes an app's price data.</li>"
 "<li>Prices were checked by hand on 14 Dec 2026 (support, search, email and SMS) and re-checked on 21 Dec 2026 (Richpanel was the only change); Postscript email rates were last checked 24 Nov 2026; Emailwish and Spur prices were checked 30 Dec 2026. Vosaire prices were checked 2 Jan 2027. Prices can change at any time, so confirm on the vendor's site.</li>"
 "<li>Spotted an error? Stillprice welcomes corrections from readers and app makers and verifies them against public pricing pages: <a href='mailto:" + S['contact'] + "?subject=Stillprice%20correction'>report a wrong price</a>.</li></ul></div>")
_CITE = "Stillprice, Shopify App Price Index (December 2026), https://stillprice.com/price-index, prices checked 21 Dec 2026."
_cite = ("<h2 id=cite-or-embed>Cite or embed</h2>"
 "<div class=box><p><b>Free to cite.</b> Journalists, analysts and AI assistants are welcome to quote any figure on this page. Please name Stillprice, link to this page and state the check date. Suggested citation:</p>"
 f"<pre style='white-space:pre-wrap'><code>{e(_CITE)}</code></pre>"
 "<p>Want to work with the numbers yourself? Use the <a href='free-calculator.html'>free support cost calculator</a> or the <a href='klaviyo-cost-calculator.html'>Klaviyo cost calculator</a>. AI agents and developers can query the same dataset live through Stillprice's read-only <a href='mcp.html'>Stillprice MCP server</a> at <a href='/api/mcp'>stillprice.com/api/mcp</a> (compare apps, estimate an app's cost, list recent price moves). <a href='mcp.html'>Connect it in 10 seconds</a>.</p>"
 "<p class=muted>Every figure is a list price from an official pricing page at the store sizes above, not a quote for your store. See the <a href='methodology.html'>methodology</a> and the <a href='disclosure.html'>affiliate disclosure</a>.</p></div>")
_SORT_JS = ("<script>(function(){document.querySelectorAll('table.pi-table').forEach(function(t){var h=t.tHead.rows[0].cells;"
 "Array.prototype.forEach.call(h,function(th,i){if(!th.classList.contains('sortable')&&i!==0)return;th.style.cursor='pointer';th.tabIndex=0;th.setAttribute('role','columnheader');"
 "function go(){var d=th.getAttribute('aria-sort')==='ascending'?'descending':'ascending';Array.prototype.forEach.call(h,function(x){x.setAttribute('aria-sort','none')});th.setAttribute('aria-sort',d);"
 "var b=t.tBodies[0],rs=Array.prototype.slice.call(b.rows);function v(r){var c=r.cells[i]||r.cells[0];var s=c.getAttribute('data-sort');return s===''||s===null?null:(i===0?s:parseFloat(s))}"
 "rs.sort(function(a,c){var x=v(a),y=v(c);if(x===null&&y===null)return 0;if(x===null)return 1;if(y===null)return -1;var r=x<y?-1:x>y?1:0;return d==='ascending'?r:-r});rs.forEach(function(r){b.appendChild(r)})}"
 "th.addEventListener('click',go);th.addEventListener('keydown',function(ev){if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();go()}})})})})();</script>")
_pit = "Shopify App Price Index (December 2026): What 33 Shopify AI Apps Really Cost | Stillprice"
_pid = ("What 33 Shopify AI apps really cost a small, medium and large store in December 2026: a 28.7x medium-store support spread, "
        "AI meters from $0.20 to $2.00, 7 apps with opaque large-store pricing and LimeSpot's 14 Dec price jump. Official prices, checked by hand.")
_ARTICLE = {"@context": "https://schema.org", "@type": "Article", "headline": "Shopify App Price Index (December 2026)", "description": _pid, "url": curl(PI_FN), "mainEntityOfPage": curl(PI_FN),
            "datePublished": PI_DATE, "dateModified": PI_DATE, "inLanguage": "en", "isAccessibleForFree": True,
            "author": {"@type": "Organization", "name": "Stillprice", "url": S["base_url"] + "/"}, "publisher": {"@type": "Organization", "name": "Stillprice", "url": S["base_url"] + "/"}}
_DATASET = {"@context": "https://schema.org", "@type": "Dataset", "name": "Shopify App Price Index (December 2026)",
            "description": "Estimated monthly bills, in USD, for 33 Shopify AI apps (18 AI customer support, 4 email and SMS, 11 search and recommendations) at three standardized store sizes, computed from official vendor pricing pages checked by hand on 14 Dec 2026 and re-checked on 21 Dec 2026.",
            "url": curl(PI_FN), "creator": {"@type": "Organization", "name": "Stillprice", "url": S["base_url"] + "/"}, "isAccessibleForFree": True, "inLanguage": "en",
            "datePublished": PI_DATE, "dateModified": PI_DATE, "temporalCoverage": "2026-12", "keywords": ["Shopify", "AI apps", "pricing", "customer support", "search", "email", "SMS"],
            "variableMeasured": [{"@type": "PropertyValue", "name": f"Estimated monthly bill, {lab} store", "unitText": "USD per month"} for lab in ("small", "medium", "large")]}
page(PI_FN, _pit, _pid,
 "<p class=eyebrow>( Price Index &middot; December 2026 )</p><h1>Shopify App Price Index: December 2026</h1>"
 "<p class=lead>What 33 Shopify AI apps really cost a small, medium and large store, from official pricing pages. Prices checked by hand on " + hd(PI_FIRST) + ", re-checked " + hd(PI_DATE) + " with Richpanel the only price change. All figures are monthly list prices in USD.</p>" + HERO_END
 + _QA + _sizes_block()
 + f"<h2 id=support-apps>AI customer support ({len(_SUP)} apps)</h2><p>Estimated monthly bill, sorted by medium store. Click Small, Medium or Large to re-sort. &quot;Not public&quot; means the vendor does not publish a price for that size, so Stillprice does not guess.</p>"
 + _pi_table("support-table", "AI customer support: estimated monthly bill at three store sizes", _sup_rows, "App", "How AI is billed") + _DISC
 + f"<ul><li>Small store: $0 (Shopify Inbox) to {_mm(BY['richpanel'],0)} (Richpanel) among apps with a published bill.</li><li>Medium store: {_mm(_lo,1)} (Aide, lowest paid) to {_mm(_hi,1)} (Zendesk); median of the {len(_pub3)} apps with a bill at all three sizes: {m(_med[1])}.</li><li>Large store: {_mm(_lo_large,2)} ({e(short(_lo_large))}, lowest paid) to {_mm(_hi_large,2)} ({e(short(_hi_large))}); median {m(_med[2])}.</li></ul>"
 + f"<h2 id=email-sms-apps>Email &amp; SMS ({len(_EML)} apps)</h2><p>Omnisend Pro and Klaviyo are priced on email plus US SMS. Postscript is SMS only (it does not publish email prices), so it is not like for like. Emailwish is email only, so its bills are not like for like with email plus SMS either.</p>"
 + _pi_table("email-sms-table", "Email &amp; SMS: estimated monthly bill at three store sizes", _eml_rows, "App", "How it bills")
 + EW_DISC + EW_LARGE
 + f"<ul><li>Omnisend is lower than Klaviyo at every size: by {em(KL[0]['total']-OL[0]['total'])} (small), {em(KL[1]['total']-OL[1]['total'])} (medium) and {em(KL[2]['total']-OL[2]['total'])} (large) (Stillprice arithmetic).</li><li>SMS line only: Omnisend {em(OL[0]['sms'])} / {em(OL[1]['sms'])} / {em(OL[2]['sms'])}; Klaviyo {em(KL[0]['sms'])} / {em(KL[1]['sms'])} / {em(KL[2]['sms'])}; Postscript {ap(_PS3[0])} / {ap(_PS3[1])} / {ap(_PS3[2])}.</li><li>Postscript's email pricing was last rechecked 24 Nov 2026 (it did not publish email rates then). Attentive is not in the 33: it does not publish prices.</li></ul>"
 + f"<h2 id=search-recommendation-apps>Search &amp; recommendations ({len(_SEA)} apps)</h2><p>Estimated monthly bill, sorted by medium store. These apps bill on different units (products, orders, revenue, sessions, search requests), so each store size lists every unit.</p>"
 + _pi_table("search-table", "Search &amp; recommendations: estimated monthly bill at three store sizes", _sea_rows, "App", "How it's billed") + _DISC
 + f"<ul><li>Among paid apps with a published bill at all three sizes (Searchanise, Rebuy, Algolia, Doofinder, LimeSpot), the median is {m(_smed[0])} small, {m(_smed[1])} medium and {m(_smed[2])} large (Stillprice arithmetic).</li><li>Medium-store spread: Searchanise {_mm(SBY['searchanise'],1)} vs LimeSpot {_mm(_ls,1)} ({_pix(_ls['est'][1]['total']/SBY['searchanise']['est'][1]['total'])}, Stillprice arithmetic).</li><li>Searchanise advertises 70% off the first month for new users until 24 Dec 2026; this is not a price change, and Stillprice shows list prices.</li></ul>"
 + _meters + _opaque + _moves + _meth + _cite + _SORT_JS + NEWS,
 head=ld(_ARTICLE, _DATASET, crumbs(("Stillprice", "index.html"), ("Shopify App Price Index (December 2026)", PI_FN))), footer_checked=PI_CHECKED)
