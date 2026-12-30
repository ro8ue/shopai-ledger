# Email & SMS category (Klaviyo, Omnisend, Postscript). Executed inside build.py's namespace.
# Every price comes from /workspace/stillprice-emailsms-2026-11/price-sheet.md (official prices
# hand-checked 9 Nov 2026, Option B sizes locked 11 Nov 2026). Totals are computed here and
# asserted against the sheet so a typo cannot slip through.
import json as _json, html as _html
ED = _json.load(open(R / "data/emailsms_apps.json")); EC = ED["category"]; ES_ = EC["sizes"]
ELAND = EC["slug"] + ".html"
ECK = hd(EC["checked"])  # "9 Nov 2026"

def em(x):  # money: $1,070 or $240.30
    if x is None: return "Not public"
    return f"${x:,.0f}" if abs(x - round(x)) < 1e-9 else f"${x:,.2f}"

# ---- Klaviyo
K = ED["klaviyo"]
def k_sms(n):
    need = n * K["us_tollfree_ratio"]
    c, p = min([t for t in K["sms_spend_tiers_used"] if t[0] >= need], key=lambda t: t[1])
    return p, c, need
KL = []
for s in ES_:
    ep = K["email_plan"][str(s["contacts"])]; mp = K["marketing_plan"][str(s["contacts"])]
    sp, cr, need = k_sms(s["sms"])
    KL.append(dict(email=ep, marketing=mp, sms=sp, total=ep + sp, total_mkt=mp + sp, credits=cr, need=need))
assert [x["total"] for x in KL] == [105, 570, 2080], KL
# ---- Omnisend
OM = ED["omnisend"]
OM_AFF = OM.get("affiliate_url")  # labelled "Try Omnisend (affiliate link)" button only; official pricing links never carry it
OM_AFF_BTN = (f"<a class='btn alt' href='{_html.escape(OM_AFF)}' rel='sponsored noopener' target='_blank'>Try Omnisend (affiliate link)</a>" if OM_AFF else "")
OM_NOTE = ("<p class=muted>Omnisend is an affiliate app for us. Official pricing links go straight to the vendor. The labelled affiliate link is separate, "
           "and affiliate status never changes a verdict or the sort order. We have no affiliate deal with Klaviyo or Postscript.</p>")
def o_tier(n):
    return max([t for t in OM["tiers_used"] if t[0] <= n], key=lambda t: t[0])
def o_rate(spend_guess):
    return max([r for r in OM["sms_rates"] if r[0] <= spend_guess], key=lambda r: r[0])[1]
OL = []
for s in ES_:
    t = o_tier(s["contacts"])
    r = 0.009 if s["sms"] * 0.009 < 50 else (0.0085 if s["sms"] * 0.0085 < 1000 else 0.008)
    sms = round(s["sms"] * r, 2)
    OL.append(dict(tier=t[0], standard=t[1], pro=t[2], rate=r, sms=sms, total=round(t[2] + sms, 2)))
assert [x["total"] for x in OL] == [86, 501, 1809], OL
# ---- Postscript (SMS only)
PS = ED["postscript"]
def p_plan(name, n):
    fee, rate, minimum = PS["plans"][name]
    msg = round(n * rate, 2); car = round(n * PS["carrier_sms"], 2); usage = round(msg + car, 2)
    total = round(fee + max(usage, minimum), 2)
    return dict(plan=name, fee=fee, rate=rate, msg=msg, car=car, usage=usage, minimum=minimum, total=total)
PL = [{n: p_plan(n, s["sms"]) for n in PS["plans"]} for s in ES_]
assert [x["Starter"]["total"] for x in PL] == [49, 240.3, 1201.5] and [x["Growth"]["total"] for x in PL] == [137.05, 322.3, 1211.5]
PBEST = [min(x.values(), key=lambda o: o["total"]) for x in PL]

# ---- Emailwish (email only; modelled on the Shopify App Store email allowances)
EW = ED["emailwish"]
EW_SHOPIFY = "https://apps.shopify.com/emailmarketing_emailwish_abandonedcart_popup_chat_reviews"
EW_WEB = "https://emailwish.com/pricing/"
def ew_options(contacts, emails, contact_limits=False):
    opts = []
    for q in EW["plans"]:
        extra = max(0, emails - q["emails"])
        if extra and q["overage_per_1000"] is None: continue
        if (contact_limits or q["monthly"] == 0) and contacts > q["website_contacts"]: continue
        rate = q["overage_per_1000"] or 0
        ec = round(extra * rate / 1000, 2)
        total = round(q["monthly"] + ec, 2)
        label = q["name"] if q["name"] == q["website_name"] else f"{q['name']} ({q['website_name']})"
        if extra:
            math = [f"{label}: {em(q['monthly'])}/mo includes {q['emails']:,} emails",
                    f"{emails:,} emails - {q['emails']:,} included = {extra:,} extra emails × $" + f"{rate:g} per 1,000 = {em(ec)}",
                    f"Total: {em(q['monthly'])} + {em(ec)} = {em(total)}/mo (email only)"]
        else:
            math = [f"{emails:,} emails fits {label} ({q['emails']:,} emails/mo included): {em(total)}/mo (email only)"]
        opts.append(dict(name=q["name"], plan=f"Emailwish {label} (email only)", total=total, base=q["monthly"], extra=extra, extra_cost=ec, math=math))
    return opts
def ew_bill(contacts, emails, contact_limits=False):
    opts = ew_options(contacts, emails, contact_limits)
    return min(opts, key=lambda o: o["total"]) if opts else None
EWL = [ew_bill(s["contacts"], s["emails"]) for s in ES_]
EWC = [ew_bill(s["contacts"], s["emails"], True) for s in ES_]
assert [x["total"] for x in EWL] == [65, 187, 709], EWL
assert [x["total"] for x in EWC] == [65, 187, 1229.5], EWC

def ap(v): return ("about " + em(v)) if abs(v - round(v)) > 1e-9 else em(v)
def esizes():
    return '<div class="sizes">' + "".join(f"<span><b>{s['label']} store</b>: {s['contacts']:,} contacts, {s['emails']:,} emails/mo, {s['sms_subs']:,} SMS subscribers, {s['sms']:,} US texts/mo</span>" for s in ES_) + "</div>"
ESZ = esizes()
ASSUME = ("<p class=muted>Our assumptions, not vendor figures: about 10 emails per contact a month, SMS subscribers are 20% of the list, 6 single-segment US texts per subscriber a month, toll-free sending, no MMS. "
          f"Monthly list prices in USD, no tax, no promos, no optional AI add-ons. Official prices checked {ECK}. <a href='methodology.html#emailsms'>How we calculate</a>.</p>")
HUBLINK = f"<a href='{ELAND}'>All email and SMS apps by real cost</a>"
ECOMPS = [("klaviyo", "omnisend"), ("klaviyo", "postscript"), ("omnisend", "postscript"), ("klaviyo", "emailwish")]
ENAME = {"klaviyo": "Klaviyo", "omnisend": "Omnisend", "postscript": "Postscript", "emailwish": "Emailwish"}
def ecs(x, y): return f"{x}-vs-{y}-pricing.html"
def compare_links(slug=None):
    bits = [f"<a href='{ecs(x, y)}'>{ENAME[x]} vs {ENAME[y]} pricing</a>" for x, y in ECOMPS if slug is None or slug in (x, y)]
    if slug is None or slug == "klaviyo":
        bits += ["<a href='klaviyo-alternatives.html'>Klaviyo alternatives</a>", "<a href='klaviyo-cost-calculator.html'>Klaviyo cost calculator</a>"]
    bits.append("<a href='shopify-sms-marketing-cost-per-text.html'>SMS marketing cost per text</a>")
    return " · ".join(bits)
def ext(u, label): return f"<a href='{e(u)}' rel='nofollow noopener' target='_blank'>{e(label)}</a>"
def vbox(app, suits, over, gotchas, bottom, over_label="Who overpays, and why."):
    g = "".join(f"<li>{x}</li>" for x in gotchas)
    return (f"<div class='box verdict'><p class=eyebrow style='color:inherit;opacity:.6;margin:0 0 6px'>( Our verdict )</p><h2 style='margin-top:0'>Honest take: {e(app)}</h2>"
            f"<p><b>Who it suits.</b> {suits}</p><p><b>{over_label}</b> {over}</p><p><b>Gotchas.</b></p><ul>{g}</ul><p><b>Bottom line.</b> {bottom}</p>"
            "<p class=muted style='font-size:14px'>Opinion, written by a person. Numbers come from the estimates on this site. " + ("Omnisend is an affiliate app for us: we may earn a commission if you sign up through a link labelled &quot;affiliate link&quot;, at no extra cost to you. We have no affiliate deal with Klaviyo or Postscript." if OM_AFF and app.startswith("Omnisend") else ("We have no affiliate deal with Klaviyo or Postscript. Omnisend is an affiliate app for us." if OM_AFF else "We have no affiliate deal with Klaviyo, Omnisend or Postscript.")) + " <a href='principles.html'>Affiliate status never changes a verdict.</a></p></div>")
def card(label, s, total, plan, math):
    return (f"<div class=card><b>{label}</b> <span class=muted>({s['contacts']:,} contacts, {s['emails']:,} emails, {s['sms']:,} US texts a month)</span>"
            f"<div class=num>{total}<span class=muted>/mo</span></div><span class=plan>{e(plan)}</span><ul class=math>" + "".join(f"<li>{x}</li>" for x in math) + "</ul></div>")
def faqp(items): return ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}} for q, a in items]})
def faqh(items): return "<h2>FAQ</h2><div class=faq>" + "".join(f"<details><summary>{e(q)}</summary><p>{a}</p></details>" for q, a in items) + "</div>"
def plans_tbl(head, rows):
    return "<div class=tw><table class=plans><thead><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>"
def srcs(items): return "<h2>Sources</h2><ul class=muted>" + "".join(f"<li>{ext(u, l)} (checked {d})</li>" for l, u, d in items) + "</ul>"
CRUMB = f"<p class=crumb><a href='{ELAND}'>Email & SMS apps</a> › "
def crumbsld(fn, name): return crumbs(("Stillprice", "index.html"), ("Email & SMS apps", ELAND), (name, fn))

# =================== Klaviyo pricing
kc = "".join(card(s["label"] + " store", s, em(k["total"]), f"Email plan + US toll-free SMS spend", [
    f"Email plan at {s['contacts']:,} active profiles: {em(k['email'])}/mo (includes {s['contacts']*10:,} email sends)",
    f"SMS: {s['sms']:,} texts × {K['us_tollfree_ratio']} credits per US toll-free text = {k['need']:,.0f} credits. The cheapest covering spend tier is {em(k['sms'])}/mo ({k['credits']:,} credits)",
    f"Total: {em(k['email'])} + {em(k['sms'])} = <b>{em(k['total'])}</b>",
    f"On the Marketing plan instead: {em(k['marketing'])} + {em(k['sms'])} = {em(k['total_mkt'])}"]) for s, k in zip(ES_, KL))
kfaq = [("How much does Klaviyo cost per month for a Shopify store?", f"On our sample stores, with email and US SMS: {em(KL[0]['total'])} a month for a small store, {em(KL[1]['total'])} for a medium store and {em(KL[2]['total'])} for a large store, on the Email plan. Prices checked {ECK}."),
        ("What is an active profile?", "Klaviyo bills email on active profiles: anyone you can email, whatever their consent status. That includes people who gave an email at checkout without opting in to marketing. Unsubscribed and suppressed profiles do not count."),
        ("Is SMS included in the Klaviyo email plan?", "Only a small allowance. Paid email plans include $5 of mobile messages a month. Anything more is a separate monthly mobile spend that burns down as you send. Unused dollars do not carry over."),
        ("What happened to Klaviyo SMS credits?", "Klaviyo's help center says credits were replaced by dollar-based per-message rates from 13 Jul 2026 for new and free mobile plans. The pricing page calculator still shows spend tiers with a credit count, and the Shopify App Store listing still says credits. We price from the pricing page calculator."),
        ("Does Klaviyo SMS include carrier fees?", "Yes. The pricing page calculator says the price includes carrier fees where applicable.")]
page("klaviyo-pricing.html", "Klaviyo Pricing 2026: Real Monthly Cost, Plans & Is It Worth It | Stillprice",
 f"Klaviyo pricing explained: active profiles, the separate SMS spend, and the estimated monthly cost for small, medium and large Shopify stores, with the math. Checked {ECK}.",
 f"{CRUMB}Klaviyo</p><h1>Klaviyo pricing: what it really costs a Shopify store</h1><p class=lead>Klaviyo bills email by active profiles and SMS as a separate monthly spend. On our sample stores, it is the higher of the two email and SMS apps we track.</p><p class=metaline><span class=tag>Prices confirmed</span><span class=muted>Price checked {ECK} from the official source.</span></p>{HERO_END}"
 + vbox("Klaviyo",
   "Stores that want email, SMS, reviews and a helpdesk from one vendor and are happy to pay for that. Pricing is self-serve up to 150,000 active profiles.",
   f"Stores with a lot of checkout-only contacts. Klaviyo counts anyone it can email, opted in or not. On our numbers a medium store pays {em(KL[1]['total'])} a month ({em(KL[1]['email'])} email plus {em(KL[1]['sms'])} SMS), against {em(OL[1]['total'])} on Omnisend Pro. At the large size SMS is {em(KL[2]['sms'])} of the {em(KL[2]['total'])} bill.",
   ["Active profiles include people who never opted in to marketing. Suppressing profiles you do not email is how you come down a tier.",
    f"SMS is a second monthly spend. A US toll-free text burns {K['us_tollfree_ratio']} credits in the official calculator, and short code burns {K['us_shortcode_ratio']}. A text over 160 characters, or over 70 with an emoji, is billed as more than one segment.",
    f"The Marketing plan, which Klaviyo marks Recommended, costs more for the same profiles: {em(KL[0]['marketing'])}, {em(KL[1]['marketing'])} and {em(KL[2]['marketing'])} at our three sizes, against {em(KL[0]['email'])}, {em(KL[1]['email'])} and {em(KL[2]['email'])} on the Email plan.",
    "The $1 first month on the Marketing plan (up to 5,000 profiles) is a limited-time promo. We use the list price.",
    "AI is mostly extra: the Email card includes $10 of Composer usage (up from $5 on 9 Nov) and 10 Customer Agent resolutions a month. Past that, they are add-ons."],
   f"A capable all-in-one tool, and the bigger bill of the two email and SMS apps we track at all three sizes. Clean your list before you compare quotes, because you pay for every emailable profile.")
 + f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Short answer:</b> on our assumptions, Klaviyo with email and US SMS costs {em(KL[0]['total'])} a month for a small store, {em(KL[1]['total'])} for a medium store and {em(KL[2]['total'])} for a large store. Omnisend Pro with SMS is the lower of the two email and SMS apps we track, at {em(OL[1]['total'])} for the medium store. {HUBLINK}.</div>"
 + "<h2>Plans</h2>" + plans_tbl(["Plan", "Monthly price", "What it covers"], [
   ["<b>Free</b>", "$0", "Up to 250 active profiles and 500 emails a month, $5 of mobile messages a month"],
   ["<b>Email</b>", "From $20 (500 profiles)", "Email, priced by active profiles, with 10 email sends per profile a month. Includes $5 of mobile messages a month"],
   ["<b>Marketing</b> (marked Recommended)", "From $25 (500 profiles)", "Email plus social marketing, reviews and Customer Hub at the same profile tier"],
   ["<b>Custom</b>", "Talk to sales", "Over 150,000 active profiles"]])
 + "<h2>How email is billed</h2><p>Price scales with active profiles: anyone you can email, regardless of consent. Each paid tier includes ten email sends per profile a month. If you go over your tier, Klaviyo moves the account to a plan that fits at the next billing cycle. Our sample stores land exactly on the 2,500, 15,000 and 75,000 profile tiers.</p>"
 + plans_tbl(["Active profiles", "Email sends included", "Email plan", "Marketing plan"], [[f"{s['contacts']:,}", f"{s['emails']:,}", em(k["email"]), em(k["marketing"])] for s, k in zip(ES_, KL)])
 + f"<h2>How SMS is billed</h2><p>SMS, MMS, WhatsApp and RCS sit on a separate mobile plan: a monthly dollar spend that burns down per message. Rates vary by channel and country, and the price includes carrier fees where applicable. In the official calculator, a US toll-free text uses {K['us_tollfree_ratio']} credits and a short code text uses {K['us_shortcode_ratio']}. A US toll-free MMS uses 4.024. Examples from the calculator: $15 buys 1,250 credits, $100 buys 9,847, $500 buys 54,449.</p>"
 + "<h2>How AI is billed</h2><p>Composer (Klaviyo's AI marketing agent) and Customer Agent (AI service replies) come with small allowances on the Free and Email cards and are add-ons beyond that. On 9 Nov the Free and Email cards showed $5 of Composer usage a month. Since 21 Nov they show $10 (still $10 on 30 Nov). We do not add AI usage to the totals below.</p>"
 + f"<h2>Estimated monthly cost by store size</h2><div class='grid est'>{kc}</div>{ASSUME}"
 + f"<p><a class=btn href='https://www.klaviyo.com/pricing' rel='nofollow noopener' target='_blank'>See Klaviyo's official pricing</a><a class='btn alt' href='https://apps.shopify.com/klaviyo-email-marketing' rel='nofollow noopener' target='_blank'>Shopify App Store listing</a></p>"
 + faqh(kfaq)
 + srcs([("Klaviyo pricing page and calculator", "https://www.klaviyo.com/pricing", ECK), ("How Klaviyo pricing works", "https://www.klaviyo.com/platform/how-klaviyo-pricing-works", ECK), ("Klaviyo billing help", "https://help.klaviyo.com/hc/en-us/articles/115000976672", ECK), ("Klaviyo mobile messaging FAQ", "https://help.klaviyo.com/hc/en-us/articles/52952739755931", ECK), ("Shopify App Store listing", "https://apps.shopify.com/klaviyo-email-marketing", ECK)])
 + vendor_badge_box("klaviyo", "Klaviyo", "klaviyo-pricing.html")
 + f"<p>Compare: {compare_links('klaviyo')} · <a href='klaviyo-alternatives.html'>Klaviyo alternatives</a> · <a href='klaviyo-cost-calculator.html'>Klaviyo cost calculator</a></p><p class=muted>Other email and SMS apps: <a href='omnisend-pricing.html'>Omnisend</a> · <a href='postscript-pricing.html'>Postscript SMS</a> · <a href='emailwish-pricing.html'>Emailwish</a> · {HUBLINK}. Klaviyo also sells Customer Agent and a helpdesk. For AI support apps, see <a href='{SUPPORT}'>support apps</a>.</p>{NEWS}",
 head=faqp(kfaq) + ld(crumbsld("klaviyo-pricing.html", "Klaviyo pricing")), footer_checked=EC["checked"])

# =================== Omnisend pricing
oc = "".join(card(s["label"] + " store", s, em(o["total"]), "Pro + US SMS credits", [
    f"Pro at {s['contacts']:,} contacts (tier from {o['tier']:,}): {em(o['pro'])}/mo, unlimited email",
    f"SMS: {s['sms']:,} US texts × ${o['rate']} = {em(o['sms'])}/mo",
    f"Total: {em(o['pro'])} + {em(o['sms'])} = <b>{em(o['total'])}</b>",
    f"Email only on Standard instead: {em(o['standard'])}/mo (no SMS for new paid subscribers)"]) for s, o in zip(ES_, OL))
ofaq = [("How much does Omnisend cost per month for a Shopify store?", f"On our sample stores, with email and US SMS on Pro: {em(OL[0]['total'])} a month for a small store, {em(OL[1]['total'])} for a medium store and {em(OL[2]['total'])} for a large store. Prices checked {ECK}."),
        ("Who counts as a billable contact on Omnisend?", "Subscribers plus non-subscribers who can receive automated messages, such as abandoned cart contacts, customers who bought without subscribing and imports without an opt-in date. Unsubscribed contacts do not count. Your bill can rise while your subscriber count stays flat."),
        ("Can I send SMS on Omnisend Standard?", "Not if you became a paid subscriber on or after 4 May 2026. New paid subscribers can only buy SMS on Pro, as a separate SMS credits subscription."),
        ("Do Omnisend SMS credits expire?", "Yes. Unused credits roll over to the next billing period, then expire after 60 days."),
        ("Is the price on Omnisend's pricing page the price I pay after month three?", "Not always. The page leads with 30% off when you pay three months upfront on your first paid plan. That is a one-time starter price. After that, the regular monthly price applies. We use the regular price.")]
page("omnisend-pricing.html", "Omnisend Pricing 2026: Real Monthly Cost, Plans & Is It Worth It | Stillprice",
 f"Omnisend pricing explained: billable contacts, why SMS needs Pro, and the estimated monthly cost for small, medium and large Shopify stores, with the math. Checked {ECK}.",
 f"{CRUMB}Omnisend</p><h1>Omnisend pricing: what it really costs a Shopify store</h1><p class=lead>Omnisend bills by billable contacts, and SMS is a separate credits subscription that new paid subscribers can only add on Pro. On our sample stores, it is the lower of the two email and SMS apps we track.</p><p class=metaline><span class=tag>Prices confirmed</span><span class=muted>Price checked {ECK} from the official source.</span></p>{HERO_END}"
 + vbox("Omnisend",
   f"Stores that want email and SMS in one place for less. On our numbers Omnisend Pro with SMS is {em(OL[0]['total'])}, {em(OL[1]['total'])} and {em(OL[2]['total'])} a month at our three sizes, below Klaviyo at every size.",
   f"Stores that only need email but pay for Pro. Standard covers email alone for {em(OL[0]['standard'])}, {em(OL[1]['standard'])} and {em(OL[2]['standard'])} at our sizes. The catch: since 4 May 2026 new paid subscribers can only add SMS on Pro, so the moment you want texts, the plan price jumps to {em(OL[0]['pro'])}, {em(OL[1]['pro'])} and {em(OL[2]['pro'])}.",
   ["Billable contacts include non-subscribers who can get automations: checkout without opt-in, abandoned carts and imports without an opt-in date.",
    "Tier edges are sharp. Our small store sits at 2,500 contacts on the $59 Pro tier. From 2,501 contacts the Pro tier is $70.",
    "SMS credits roll over once, then expire after 60 days.",
    "The 30% price for paying three months upfront is a one-time starter offer, not an ongoing discount.",
    "Standard caps email at 12 sends per contact a month. Going over stops campaigns until renewal or upgrade.",
    "The Omnisend pages we checked do not say whether US carrier fees are included in the SMS rate or billed on top. We price the published rate only."],
   "The lowest email and SMS bill we track at all three sample sizes, on Pro. Check your non-subscriber count first, because those contacts are billed too.")
 + f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Short answer:</b> on our assumptions, Omnisend Pro with US SMS costs {em(OL[0]['total'])} a month for a small store, {em(OL[1]['total'])} for a medium store and {em(OL[2]['total'])} for a large store. That is the lowest email and SMS total we track at every size. {HUBLINK}.</div>"
 + "<h2>Plans</h2>" + plans_tbl(["Plan", "Monthly price", "What it covers"], [
   ["<b>Free</b>", "$0", "250 contacts, 500 emails a month, 500 web push notifications"],
   ["<b>Standard</b>", "From $16 (up to 500 contacts)", "Email credits of 12 per contact a month. No SMS for new paid subscribers since 4 May 2026"],
   ["<b>Pro</b>", "From $59 (up to 2,500 contacts)", "Unlimited email (fair use stated on the pricing page), the fuller Omnisend Agent set and SMS through a separate credits subscription"],
   ["<b>Custom</b>", "Contact sales", "A custom number of contacts"]])
 + "<h2>How email is billed</h2><p>Price scales with billable contacts: subscribers plus non-subscribers who can receive automations. Unsubscribed contacts are excluded. Standard gives 12 email credits per contact a month. Pro has no send cap beyond fair use.</p>"
 + plans_tbl(["Contacts", "Tier starts at", "Standard", "Pro"], [[f"{s['contacts']:,}", f"{o['tier']:,}", em(o["standard"]), em(o["pro"])] for s, o in zip(ES_, OL)])
 + "<h2>How SMS is billed</h2><p>SMS is a separate monthly credits subscription. US rates drop as your monthly SMS spend rises: $0.009 per text from $10 to $49.99 of spend, $0.0085 from $50 to $999.99, $0.008 from $1,000 to $9,999.99 and $0.007 from $10,000. Other countries cost more, and MMS goes to US and Canada recipients only. Unused credits roll over once and expire after 60 days.</p>"
 + "<h2>How AI is billed</h2><p>Omnisend's AI tools (Omnisend Agent, AI segment builder, AI subject lines, product recommender, personalized send time) are bundled by plan. Pro gets the fuller Agent Pro set. Standard gets a smaller set, and some Pro features are paid add-ons on Standard. We do not add any add-ons to the totals.</p>"
 + f"<h2>Estimated monthly cost by store size</h2><div class='grid est'>{oc}</div>{ASSUME}"
 + (f"<p><a class=btn href='https://www.omnisend.com/pricing/' rel='nofollow noopener' target='_blank'>See Omnisend's official pricing</a>{OM_AFF_BTN}</p>" + AFF_NOTE.format(nm="Omnisend") + OM_NOTE if OM_AFF else
    f"<p><a class=btn href='https://www.omnisend.com/pricing/' rel='nofollow noopener' target='_blank'>See Omnisend's official pricing</a><a class='btn alt' href='https://apps.shopify.com/omnisend' rel='nofollow noopener' target='_blank'>Shopify App Store listing</a></p>")
 + faqh(ofaq)
 + srcs([("Omnisend pricing page", "https://www.omnisend.com/pricing/", ECK), ("Omnisend pricing plans 2026 (help center)", "https://support.omnisend.com/en/articles/3533018-omnisend-pricing-plans-2026", ECK), ("Manage your Omnisend SMS credits (help center)", "https://support.omnisend.com/en/articles/1832295-manage-your-omnisend-sms-credits-subscription", ECK), ("Shopify App Store listing", "https://apps.shopify.com/omnisend", ECK)])
 + vendor_badge_box("omnisend", "Omnisend", "omnisend-pricing.html")
 + f"<p>Compare: {compare_links('omnisend')} · <a href='omnisend-alternatives.html'>Omnisend alternatives</a> · <a href='klaviyo-cost-calculator.html'>Email &amp; SMS cost calculator</a></p><p class=muted>Other email and SMS apps: <a href='klaviyo-pricing.html'>Klaviyo</a> · <a href='postscript-pricing.html'>Postscript SMS</a> · <a href='emailwish-pricing.html'>Emailwish</a> · {HUBLINK}</p>{NEWS}",
 head=faqp(ofaq) + ld(crumbsld("omnisend-pricing.html", "Omnisend pricing")), footer_checked=EC["checked"])

# =================== Postscript pricing (SMS only)
def pmath(s, p):
    st, gr = p["Starter"], p["Growth"]
    return [f"Starter: $0 platform. Usage {s['sms']:,} × ($0.009 + $0.00435 carrier) = {em(st['usage'])}" + (f", below the $49 minimum spend, so you pay <b>$49</b>" if st["usage"] < 49 else f" = <b>{ap(st['total'])}</b>"),
            f"Growth: $100 + {s['sms']:,} × ($0.008 + $0.00435 carrier) = {ap(gr['total'])}",
            f"Professional: $500 + {s['sms']:,} × ($0.007 + $0.00435 carrier) = {ap(p['Professional']['total'])}",
            "Email: not published, so not included"]
pc = "".join(f"<div class=card><b>{s['label']} store</b> <span class=muted>({s['sms']:,} US texts a month, SMS only)</span><div class=num>{ap(b['total'])}<span class=muted>/mo</span></div><span class=plan>{b['plan']} plan, SMS only</span><ul class=math>" + "".join(f"<li>{x}</li>" for x in pmath(s, p)) + "</ul></div>" for s, p, b in zip(ES_, PL, PBEST))
pfaq = [("How much does Postscript cost a month?", f"For SMS only, on our sample stores: $49 a month for a small store (the Starter minimum spend), {ap(PL[1]['Starter']['total'])} for a medium store and {ap(PL[2]['Starter']['total'])} for a large store, on Starter with average US carrier fees. Prices checked {ECK}."),
        ("What are carrier fees on Postscript?", "Carrier fees are passed through at cost on their own line. The pricing page lists an average US carrier fee of $0.00435 per SMS and $0.00832 per MMS. Real fees vary by carrier."),
        ("Does Postscript charge for incoming replies?", "Some carriers charge for inbound messages, so subscriber replies can cost money. Postscript's help center explains carrier fees in detail."),
        ("Is there a minimum spend on Postscript Starter?", "Yes. Starter has no platform fee but a $49 monthly minimum spend."),
        ("How much does Postscript email cost?", "Postscript does not publish email prices. Its pricing page shows email behind a waitlist (checked 24 Nov 2026), so we do not estimate it.")]
page("postscript-pricing.html", "Postscript SMS Pricing 2026: Real Monthly Cost, Plans & Is It Worth It | Stillprice",
 f"Postscript SMS pricing explained: platform fees, per-message rates, carrier fees and the estimated monthly SMS cost for small, medium and large Shopify stores. Checked {ECK}.",
 f"{CRUMB}Postscript SMS</p><h1>Postscript SMS pricing: what it really costs a Shopify store</h1><p class=lead>Postscript charges a platform fee, a per-message rate and carrier fees on a separate line. It does not publish email prices, so we price SMS only.</p><p class=metaline><span class=tag warn>SMS only. Email not public</span><span class=muted>Price checked {ECK} from the official source. </span></p>{HERO_END}"
 + vbox("Postscript SMS",
   "SMS-first stores that want per-message billing with no profile fees. Starter has no platform fee, only a $49 monthly minimum spend.",
   f"Stores that move to Growth or Professional for features before their volume needs it. On our numbers the Growth platform fee makes the small store's SMS bill {ap(PL[0]['Growth']['total'])} a month, against $49 on Starter. The AI Plan is another $699 a month on top.",
   ["Carrier fees are on top of the message rate. The pricing page uses an average of $0.00435 per US SMS. Real fees vary by carrier.",
    "Some carriers charge for inbound messages, so replies can cost money.",
    "A text over 160 characters, or over 70 with an emoji, is billed as more than one segment.",
    "The Postscript AI Plan (Shopper, Infinity Testing, Brand Center) is $699 a month plus per-message AI rates of $0.003 to $0.30.",
    "A dedicated short code is $750 a month.",
    "Listed rates cover the 50 US states and Canada. We could not verify international rates."],
   f"Priced for SMS-first programs. On the SMS line alone it is not the cheapest of the three apps we track at our sizes: the medium store pays {ap(PL[1]['Starter']['total'])} on Postscript Starter, {em(KL[1]['sms'])} for Klaviyo's SMS spend and {em(OL[1]['sms'])} for Omnisend's SMS credits. We cannot price its email, so we never rank it against email and SMS totals.")
 + f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Short answer:</b> for SMS only, on our assumptions, Postscript costs $49 a month for a small store, {ap(PL[1]['Starter']['total'])} for a medium store and {ap(PL[2]['Starter']['total'])} for a large store, on Starter with average US carrier fees. Email is not published. {HUBLINK}.</div>"
 + "<h2>Plans</h2>" + plans_tbl(["Plan", "Platform fee", "US and Canada SMS / MMS", "Notes"], [
   ["<b>Starter</b>", "$0, with a $49 monthly minimum spend", "$0.009 / $0.045 + carrier fees", "2 opt-in keywords, dedicated toll-free number"],
   ["<b>Growth</b>", "$100/mo", "$0.008 / $0.03 + carrier fees", "Unlimited keywords, live chat and email support"],
   ["<b>Professional</b>", "$500/mo", "$0.007 / $0.024 + carrier fees", "Enhanced analytics, priority support, API"],
   ["<b>Enterprise</b>", "Contact us", "Not listed", "Customer success manager, data warehouse push"],
   ["<b>Postscript AI Plan</b>", "$699/mo", "$0.003 to $0.30 per message, by product and type", "Shopper, Infinity Testing, Brand Center"]])
 + "<h2>How email is billed</h2><p>We cannot say. Postscript markets an email channel, but its pricing page shows email behind a \"Join the Waitlist\" button with no published rate (checked 24 Nov 2026). We show email as not published and do not estimate it.</p>"
 + "<h2>How SMS is billed</h2><p>You pay the plan's platform fee, the plan's per-message rate and carrier fees passed through at cost. The pricing page lists average US carrier fees of $0.00435 per SMS and $0.00832 per MMS. There are no profile fees. New accounts get a $100 credit toward message and carrier fees for the first 30 days.</p>"
 + "<h2>How AI is billed</h2><p>The Postscript AI Plan is a separate $699 a month, with per-message AI rates from $0.003 to $0.30 depending on the product and message type. We do not add it to the totals below.</p>"
 + f"<h2>Estimated monthly SMS cost by store size</h2><p>We pick the cheapest published plan that covers the volume, which is Starter at all three sizes. Growth and Professional are shown in each card.</p><div class='grid est'>{pc}</div>{ASSUME}"
 + f"<p><a class=btn href='https://postscript.io/pricing' rel='nofollow noopener' target='_blank'>See Postscript's official pricing</a><a class='btn alt' href='https://apps.shopify.com/postscript-sms-marketing' rel='nofollow noopener' target='_blank'>Shopify App Store listing</a></p>"
 + faqh(pfaq)
 + srcs([("Postscript pricing page", "https://postscript.io/pricing", ECK), ("Postscript plans overview (help center)", "https://help.postscript.io/en/articles/13563897-postscript-plans-overview", ECK), ("Understanding carrier fees (help center)", "https://help.postscript.io/en/articles/13563901-understanding-carrier-fees", ECK), ("Shopify App Store listing", "https://apps.shopify.com/postscript-sms-marketing", ECK)])
 + vendor_badge_box("postscript", "Postscript", "postscript-pricing.html")
 + f"<p>Compare: {compare_links('postscript')} · <a href='postscript-alternatives.html'>Postscript alternatives</a> · <a href='klaviyo-cost-calculator.html'>Email &amp; SMS cost calculator</a></p><p class=muted>Other email and SMS apps: <a href='klaviyo-pricing.html'>Klaviyo</a> · <a href='omnisend-pricing.html'>Omnisend</a> · <a href='emailwish-pricing.html'>Emailwish</a> · {HUBLINK}</p>{NEWS}",
 head=faqp(pfaq) + ld(crumbsld("postscript-pricing.html", "Postscript SMS pricing")), footer_checked=EC["checked"])

# =================== Emailwish
EWCK = hd(EW["checked"])
EW_DISC = "<p class=muted><b>Disclosure:</b> Listing requested by Emailwish's team. Emailwish is not an affiliate.</p>"
EW_NOTE = ("Listing requested by Emailwish's team. We read every price on Emailwish's Shopify App Store listing ourselves and cross-checked emailwish.com/pricing. "
           "Both list the same monthly prices, paid-plan email allowances and rates for extra emails. Emailwish is not an affiliate app for us.")
EW_CONTACTS = (f"The Shopify App Store listing gives email allowances only. Emailwish's own pricing page also lists contact limits: 100 on Seed (Free), 5,000 on Launch (Beginner), 50,000 on Growth (Advanced) and 480,000 on Enterprise. "
               f"Neither page explains what happens above a contact limit, and Emailwish's {ext('https://emailwish.com/klaviyo-vs-emailwish/', 'own comparison with Klaviyo')} says it bills by the emails you send. "
               f"Our estimates use the Shopify App Store email allowances. Our small and medium stores fit within the website's contact limits too. "
               f"Our large store has {ES_[2]['contacts']:,} contacts, more than the 50,000 listed for Growth (Advanced). If that contact limit applies, the cheapest plan within the website's limits is Enterprise at {em(EWC[2]['total'])}/mo instead of {em(EWL[2]['total'])}/mo. "
               f"That point is unconfirmed: check with Emailwish before you rely on the large-store figure.")
EW_ASSUME = (f"<p class=muted>Our assumptions, not vendor figures: 10 emails per contact a month, the same as for Klaviyo, Omnisend and Postscript: small store {ES_[0]['contacts']:,} contacts and {ES_[0]['emails']:,} emails/mo, "
             f"medium store {ES_[1]['contacts']:,} contacts and {ES_[1]['emails']:,} emails/mo, large store {ES_[2]['contacts']:,} contacts and {ES_[2]['emails']:,} emails/mo. "
             f"We pick the cheapest plan for each email volume, including charges for extra emails, and calculate extra emails at the published rate per 1,000. Monthly list prices in USD, no tax, no promos, email only. "
             f"Emailwish prices checked {EWCK}. <a href='methodology.html#emailsms'>How we calculate</a>.</p>")
EW_LARGE = f"<p class=muted>Large-store note: if the 50,000-contact limit on Emailwish's own pricing page applies to Growth (Advanced), Emailwish for a large store is {em(EWC[2]['total'])}/mo on Enterprise, not {em(EWL[2]['total'])}/mo. Unconfirmed. <a href='emailwish-pricing.html#contact-limits'>Details</a>.</p>"

# =================== vs pages
def lower_line(lab, na, va, nb, vb, note=""):
    if va == vb: return f"<li><b>{lab}:</b> same estimated cost ({ap(va)}).{note}</li>"
    lo, hi, vl, vh = (na, nb, va, vb) if va < vb else (nb, na, vb, va)
    return f"<li><b>{lab}:</b> {lo} is lower on our assumptions ({ap(vl)} vs {ap(vh)}, {em(round(vh - vl, 2))} a month less).{note}</li>"
def vs_tbl(na, nb, rows):
    return f"<div class=tw><table class=vs><thead><tr><th scope=col>Metric</th><th scope=col>{na}</th><th scope=col>{nb}</th></tr></thead><tbody>" + "".join(f"<tr><th scope=row>{l}</th><td>{a}</td><td>{b}</td></tr>" for l, a, b in rows) + "</tbody></table></div>"
def OFF(*ns, affiliate=True):
    # Official pricing buttons stay untracked. When Omnisend is one of the apps and affiliate=True, its separate labelled affiliate button follows its official button.
    bits, has_om = [], False
    for i, (n, u) in enumerate(ns):
        bits.append(f"<a class='btn{' alt' if i else ''}' href='{u}' rel='nofollow noopener' target='_blank'>{n} official pricing</a>")
        if n == "Omnisend" and OM_AFF and affiliate:
            bits.append(OM_AFF_BTN); has_om = True
    if not OM_AFF or not any(n == "Omnisend" for n, _ in ns):
        note = "<p class=muted>We have no affiliate deal with these apps. Official links go straight to the vendor.</p>"
    elif has_om:
        note = OM_NOTE
    else:
        note = "<p class=muted>Omnisend is an affiliate app for us: we may earn a commission if you sign up through a link labelled &quot;affiliate link&quot;, at no extra cost to you. Official pricing links go straight to the vendor, and affiliate status never changes a price, a verdict or a sort order. We have no affiliate deal with Klaviyo or Postscript.</p>"
    return "<p>" + "".join(bits) + "</p>" + note
KU, OU, PU = ("Klaviyo", "https://www.klaviyo.com/pricing"), ("Omnisend", "https://www.omnisend.com/pricing/"), ("Postscript", "https://postscript.io/pricing")
VS = {}
# Klaviyo vs Omnisend
VS[("klaviyo", "omnisend")] = dict(
 lead=f"Both bill email by the people you can reach, and both sell SMS separately. Here is what each would cost the same Shopify store, using official prices checked {ECK}.",
 table=vs_tbl("Klaviyo", "Omnisend", [
  ("Type", "Email + SMS", "Email + SMS (SMS on Pro)"), ("Email billed on", "Active profiles (anyone emailable)", "Billable contacts (subscribers + non-subscribers in automations)"),
  ("SMS billed on", "Separate monthly mobile spend, carrier fees included", "Separate SMS credits subscription, by monthly spend"),
  *[(f"{s['label']}: email + SMS", f"<b>{em(k['total'])}</b><br><span class=muted>Email {em(k['email'])} + SMS {em(k['sms'])}</span>", f"<b>{em(o['total'])}</b><br><span class=muted>Pro {em(o['pro'])} + SMS {em(o['sms'])}</span>") for s, k, o in zip(ES_, KL, OL)],
  *[(f"{s['label']}: email only", em(k["email"]) + " <span class=muted>(Email plan)</span>", em(o["standard"]) + " <span class=muted>(Standard)</span>") for s, k, o in zip(ES_, KL, OL)],
  ("Checked", ECK, ECK), ("Details", "<a href='klaviyo-pricing.html'>Klaviyo pricing & math</a>", "<a href='omnisend-pricing.html'>Omnisend pricing & math</a>")]),
 bottom="".join(lower_line(s["label"] + " store, email + SMS", "Omnisend", o["total"], "Klaviyo", k["total"]) for s, k, o in zip(ES_, KL, OL))
   + "".join(lower_line(s["label"] + " store, email only", "Omnisend", o["standard"], "Klaviyo", k["email"]) for s, k, o in zip(ES_, KL, OL)),
 extra=f"<p>Both apps bill contacts who never opted in to marketing, so both bills can rise while your subscriber count stays flat. On Klaviyo's Marketing plan, which it marks Recommended, the email and SMS totals rise to {em(KL[0]['total_mkt'])}, {em(KL[1]['total_mkt'])} and {em(KL[2]['total_mkt'])}.</p>",
 faq=[("Is Omnisend cheaper than Klaviyo for a Shopify store?", f"On our three sample stores, yes. With email and US SMS, Omnisend Pro costs {em(OL[0]['total'])}, {em(OL[1]['total'])} and {em(OL[2]['total'])} a month, and Klaviyo's Email plan with SMS costs {em(KL[0]['total'])}, {em(KL[1]['total'])} and {em(KL[2]['total'])}. Prices checked {ECK}.")],
 off=OFF(KU, OU))
# Klaviyo vs Postscript
VS[("klaviyo", "postscript")] = dict(
 lead=f"Postscript publishes SMS prices only, so we compare the SMS line like for like and show Postscript's email as not published. Official prices checked {ECK}.",
 table=vs_tbl("Klaviyo", "Postscript", [
  ("Type", "Email + SMS", "SMS (email not published)"), ("How SMS is billed", "Monthly mobile spend tier, carrier fees included", "Platform fee + per-message rate + carrier fees on a separate line"),
  *[(f"{s['label']}: SMS line", f"<b>{em(k['sms'])}</b><br><span class=muted>{s['sms']:,} texts, toll-free</span>", f"<b>{ap(p['Starter']['total'])}</b><br><span class=muted>Starter. Growth: {ap(p['Growth']['total'])}</span>") for s, k, p in zip(ES_, KL, PL)],
  *[(f"{s['label']}: email line", em(k["email"]) + " <span class=muted>(Email plan)</span>", "No public email rate") for s, k in zip(ES_, KL)],
  ("AI", "Composer ($10 a month included, up from $5) and Customer Agent: small allowances, then add-ons", "AI Plan $699/mo + $0.003 to $0.30 per message"),
  ("Checked", ECK, f"{ECK} (email status too)"), ("Details", "<a href='klaviyo-pricing.html'>Klaviyo pricing & math</a>", "<a href='postscript-pricing.html'>Postscript pricing & math</a>")]),
 bottom="".join(lower_line(s["label"] + " store, SMS line", "Klaviyo", k["sms"], "Postscript", p["Starter"]["total"]) for s, k, p in zip(ES_, KL, PL)),
 extra="<p>Klaviyo's SMS line in our totals sits on top of its Email plan, and its price includes carrier fees. Postscript's line uses its published average US carrier fee. Postscript has no profile fees, so a large list with few texts costs Postscript little and Klaviyo a lot. We cannot compare all-in bills, because Postscript does not publish email prices.</p>",
 faq=[("Is Postscript cheaper than Klaviyo for SMS?", f"Not on our sample stores. For the SMS line alone, Klaviyo costs {em(KL[0]['sms'])}, {em(KL[1]['sms'])} and {em(KL[2]['sms'])} a month, and Postscript Starter costs $49, {ap(PL[1]['Starter']['total'])} and {ap(PL[2]['Starter']['total'])} with average carrier fees. Prices checked {ECK}.")],
 off=OFF(KU, PU))
# Omnisend vs Postscript
VS[("omnisend", "postscript")] = dict(
 lead=f"Postscript publishes SMS prices only, so we compare the SMS line like for like. Omnisend's SMS needs a Pro plan for new paid subscribers, so we show that too. Official prices checked {ECK}.",
 table=vs_tbl("Omnisend", "Postscript", [
  ("Type", "Email + SMS (SMS on Pro)", "SMS (email not published)"), ("How SMS is billed", "SMS credits subscription, rate by monthly spend. Carrier fees not stated", "Platform fee + per-message rate + carrier fees on a separate line"),
  *[(f"{s['label']}: SMS line", f"<b>{em(o['sms'])}</b><br><span class=muted>{s['sms']:,} texts × ${o['rate']}</span>", f"<b>{ap(p['Starter']['total'])}</b><br><span class=muted>Starter. Growth: {ap(p['Growth']['total'])}</span>") for s, o, p in zip(ES_, OL, PL)],
  *[(f"{s['label']}: plan needed for SMS", f"Pro {em(o['pro'])}/mo (includes email)", "Starter $0 platform, $49 minimum spend") for s, o in zip(ES_, OL)],
  ("Credits expire", "After 60 days", "Not applicable (usage billing)"),
  ("Checked", ECK, f"{ECK} (email status too)"), ("Details", "<a href='omnisend-pricing.html'>Omnisend pricing & math</a>", "<a href='postscript-pricing.html'>Postscript pricing & math</a>")]),
 bottom="".join(lower_line(s["label"] + " store, SMS line", "Omnisend", o["sms"], "Postscript", p["Starter"]["total"]) for s, o, p in zip(ES_, OL, PL)),
 extra=f"<p>The SMS line is not the whole bill. To send SMS on Omnisend as a new paid subscriber, you need Pro, which is {em(OL[0]['pro'])}, {em(OL[1]['pro'])} and {em(OL[2]['pro'])} a month at our sizes and also covers your email. Postscript Starter has no platform fee. If you only want SMS and keep email elsewhere, add your current email bill to the Omnisend side before you compare. The Omnisend pages we checked do not say whether US carrier fees are included.</p>",
 faq=[("Postscript vs Omnisend: which costs less for SMS?", f"On the SMS line alone, Omnisend's credits cost {em(OL[0]['sms'])}, {em(OL[1]['sms'])} and {em(OL[2]['sms'])} a month on our sample stores, and Postscript Starter costs $49, {ap(PL[1]['Starter']['total'])} and {ap(PL[2]['Starter']['total'])} with average carrier fees. Omnisend also needs its Pro plan for SMS. Prices checked {ECK}.")],
 off=OFF(OU, PU))
# Klaviyo vs Emailwish
VS[("klaviyo", "emailwish")] = dict(
 lead=f"Klaviyo bills email by active profiles. Emailwish plans include a monthly number of emails and charge for extra emails. Here is the email-only cost for the same Shopify store. Klaviyo prices checked {ECK}; Emailwish prices checked {EWCK}.",
 desc=f"Klaviyo vs Emailwish: how each bills email, and the estimated email-only monthly cost for small, medium and large Shopify stores side by side. Emailwish checked {EWCK}; Klaviyo checked {ECK}.",
 table=vs_tbl("Klaviyo", "Emailwish", [
  ("Priced here as", "Email plan", "Email only, based on the Shopify App Store plans"),
  ("Email billed on", "Active profiles (anyone emailable), with 10 email sends per profile", "Monthly emails included, plus a charge per 1,000 extra emails"),
  *[(f"{s['label']}: email only", "<b>" + em(k["email"]) + "</b> <span class=muted>(Email plan)</span>",
     "<b>" + em(x["total"]) + f"</b><br><span class=muted>{e(x['plan'])}</span>") for s, k, x in zip(ES_, KL, EWL)],
  ("Checked", ECK, EWCK), ("Details", "<a href='klaviyo-pricing.html'>Klaviyo pricing & math</a>", "<a href='emailwish-pricing.html'>Emailwish pricing & math</a>")]),
 bottom="".join(lower_line(s["label"] + " store, email only", "Emailwish", x["total"], "Klaviyo", k["email"]) for s, k, x in zip(ES_, KL, EWL)),
 extra=f"<h2>Emailwish contact limits</h2><p>{EW_CONTACTS}</p><p>Need SMS as well? Klaviyo sells it as a separate monthly spend. The Emailwish pricing pages we checked do not list SMS pricing, so this comparison is email only.</p>",
 faq=[("Klaviyo vs Emailwish: which costs less for email?", f"For email only on our assumptions, Emailwish is {em(EWL[0]['total'])}, {em(EWL[1]['total'])} and {em(EWL[2]['total'])} a month and Klaviyo's Email plan is {em(KL[0]['email'])}, {em(KL[1]['email'])} and {em(KL[2]['email'])}, for small, medium and large stores. If Emailwish's website contact limits apply, the large-store Emailwish bill is {em(EWC[2]['total'])}.")],
 assume=ASSUME.replace(f"Official prices checked {ECK}.", f"Klaviyo prices checked {ECK}; Emailwish prices checked {EWCK}."), off=EW_DISC + OFF(KU, ("Emailwish", EW_SHOPIFY)))
for (x, y), v in VS.items():
    na, nb = ENAME[x], ENAME[y]
    _t = f"{na} vs {nb} Pricing 2026: Which Costs Less for a Shopify Store? | Stillprice"
    _d = v.get("desc") or f"{na} vs {nb}: how each bills email and SMS, and the estimated monthly cost for small, medium and large Shopify stores side by side. Prices checked {ECK}."
    page(ecs(x, y), _t, _d,
     f"{CRUMB}Comparison</p><h1>{na} vs {nb} pricing</h1><p class=lead>{v['lead']}</p>{HERO_END}<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b><ul>{v['bottom']}</ul></div>{ESZ}{v['table']}<h2>Bottom line on cost</h2><ul>{v['bottom']}</ul>{v['extra']}{v['off']}{v.get('assume', ASSUME)}{faqh(v['faq'])}"
     f"<p class=muted>More: {compare_links()} · {HUBLINK}</p>{NEWS}",
     head=ld(webpage(ecs(x, y), _t, _d, EC["checked"]), crumbsld(ecs(x, y), f"{na} vs {nb} pricing")) + faqp(v["faq"]), footer_checked=EC["checked"])

# =================== SMS cost-per-text guide (SMS line only, computed from the three apps' published rates above)
SMSFN = "shopify-sms-marketing-cost-per-text.html"
def per1k(total, n): return round(total / n * 1000, 2)
_sms_rows = [("Omnisend", "omnisend-pricing.html", "Credits subscription, rate by monthly spend", [o["sms"] for o in OL], "Needs Pro for new paid subscribers"),
             ("Klaviyo", "klaviyo-pricing.html", "Monthly mobile spend tier, carrier fees included", [k["sms"] for k in KL], "Separate mobile plan"),
             ("Postscript", "postscript-pricing.html", "Starter: per message plus average carrier fees", [p["Starter"]["total"] for p in PL], "SMS only, no email prices published")]
_PSA = PS["carrier_sms"]; _st, _gr, _pr = PS["plans"]["Starter"], PS["plans"]["Growth"], PS["plans"]["Professional"]
_ps_min_texts = _st[2] / (_st[1] + _PSA)
_g_break = (_gr[0] - _st[0]) / (_st[1] - _gr[1]); _p_break = (_pr[0] - _gr[0]) / (_gr[1] - _pr[1])
_cheap_sms = [min(_sms_rows, key=lambda r: r[3][i]) for i in range(3)]
assert [r[0] for r in _cheap_sms] == ["Omnisend"] * 3 and round(_g_break) == 100000 and round(_p_break) == 400000, (_cheap_sms, _g_break, _p_break)
def _sms_cell(r, i): return f"<b>{ap(r[3][i])}</b><br><span class=muted>about {em(per1k(r[3][i], ES_[i]['sms']))} per 1,000 texts</span>"
_sms_tbl = ("<div class=tw><table class=cmp><thead><tr><th scope=col>App</th><th scope=col>How the text is billed</th>" + "".join(f"<th scope=col data-size='{s['label'].lower()}'>{s['label']}<br><span style='font-weight:400'>{s['sms']:,} US texts a month</span></th>" for s in ES_) + "<th scope=col>Checked</th></tr></thead><tbody>"
    + "".join(f"<tr><td><a href='{r[1]}'><b>{r[0]}</b></a><br><span class=muted>{r[4]}</span></td><td>{r[2]}</td>" + "".join(f"<td class=n data-size='{s['label'].lower()}' data-l='{s['label']}'>{_sms_cell(r, i)}</td>" for i, s in enumerate(ES_)) + f"<td class='muted ck'>{ECK}</td></tr>" for r in sorted(_sms_rows, key=lambda r: r[3][1]))
    + "</tbody></table></div>")
_ps_tbl = plans_tbl(["Postscript plan", "Platform fee", "US SMS rate", "Small (3,000 texts)", "Medium (18,000 texts)", "Large (90,000 texts)"],
    [[f"<b>{n}</b>", em(PS["plans"][n][0]) + (f" <span class=muted>(minimum spend {em(PS['plans'][n][2])})</span>" if PS["plans"][n][2] else ""), f"${PS['plans'][n][1]} + ${_PSA} carrier", *[ap(PL[i][n]["total"]) for i in range(3)]] for n in PS["plans"]])
_sfaq = [
 ("How much does SMS marketing cost per text on Shopify?", f"On our sample stores the SMS line comes to about {em(per1k(OL[1]['sms'], ES_[1]['sms']))} per 1,000 US texts on Omnisend, {em(per1k(KL[1]['sms'], ES_[1]['sms']))} on Klaviyo and {em(per1k(PL[1]['Starter']['total'], ES_[1]['sms']))} on Postscript Starter at 18,000 texts a month. These are our computed figures: the SMS line divided by texts sent. Prices checked {ECK}."),
 ("Which app has the cheapest SMS for a Shopify store?", f"On the SMS line alone, Omnisend is the lowest at all three of our sizes ({em(OL[0]['sms'])}, {em(OL[1]['sms'])} and {em(OL[2]['sms'])} a month). The catch is that new paid Omnisend subscribers can only add SMS on Pro, and the Omnisend pages we checked do not say whether carrier fees are included in its rate. Klaviyo is {em(KL[0]['sms'])}, {em(KL[1]['sms'])} and {em(KL[2]['sms'])}, and Postscript Starter is {ap(PL[0]['Starter']['total'])}, {ap(PL[1]['Starter']['total'])} and {ap(PL[2]['Starter']['total'])}."),
 ("Does Klaviyo's SMS price include carrier fees?", "Yes. Klaviyo's pricing page calculator says the price includes carrier fees where applicable. Postscript passes carrier fees through on a separate line, at an average of " + f"${_PSA} per US SMS."),
 ("When does a higher Postscript plan pay off?", f"On the published rates, Growth only beats Starter above about {_g_break:,.0f} US texts a month, and Professional only beats Growth above about {_p_break:,.0f}. Below about {_ps_min_texts:,.0f} texts a month Starter's {em(_st[2])} minimum spend applies, so a small program pays {em(_st[2])} regardless."),
]
page(SMSFN, "Shopify SMS Marketing Cost per Text 2026: Klaviyo vs Omnisend vs Postscript | Stillprice",
 f"What an SMS text really costs a Shopify store on Klaviyo, Omnisend and Postscript: the monthly SMS bill and cost per 1,000 texts at 3,000, 18,000 and 90,000 US texts, with carrier fees. Checked {ECK}.",
 f"{CRUMB}SMS cost per text</p><h1>Shopify SMS marketing cost per text: what Klaviyo, Omnisend and Postscript really charge</h1><p class=lead>Three apps, three ways to bill a text. This is the texting part of the bill only, at the same US volume for all three, with carrier fees handled the way each vendor handles them.</p><p class=metaline><span class=tag>Prices confirmed</span><span class=muted>Prices checked {ECK} from the official sources.</span></p>{HERO_END}"
 f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b><ul>"
 + "".join(f"<li><b>{s['label']} store ({s['sms']:,} US texts a month):</b> Omnisend {em(OL[i]['sms'])}, Klaviyo {em(KL[i]['sms'])}, Postscript Starter {ap(PL[i]['Starter']['total'])}. Omnisend is lowest on the SMS line alone.</li>" for i, s in enumerate(ES_))
 + f"</ul>Omnisend's SMS credits need its Pro plan for new paid subscribers, so compare the whole bill on our <a href='klaviyo-vs-omnisend-pricing.html'>Klaviyo vs Omnisend</a> page before you switch.</div>{ESZ}"
 + "<h2>The SMS line, per month and per 1,000 texts</h2><p>Sorted by the medium store. The per-1,000 figure is our own arithmetic: the SMS line divided by the texts we assume, times 1,000. It is not a vendor-quoted rate.</p>" + _sms_tbl + ASSUME
 + "<h2>How each app bills a text</h2><div class=grid>"
 + f"<div class=card><b>Omnisend</b><p class=muted>US rates fall as your monthly SMS spend rises: $0.009 per text from $10 to $49.99 of spend, $0.0085 from $50 to $999.99, $0.008 from $1,000 to $9,999.99 and $0.007 from $10,000. Credits roll over once and expire after 60 days. The pages we checked do not say whether US carrier fees are included, so we price the published rate only.</p></div>"
 + f"<div class=card><b>Klaviyo</b><p class=muted>A monthly mobile spend that burns down per message. A US toll-free text uses {K['us_tollfree_ratio']} credits and a short code text uses {K['us_shortcode_ratio']}. The price includes carrier fees where applicable. We pick the cheapest spend tier that covers the volume, which is {em(KL[0]['sms'])}, {em(KL[1]['sms'])} and {em(KL[2]['sms'])} at our sizes.</p></div>"
 + f"<div class=card><b>Postscript</b><p class=muted>A platform fee, a per-message rate and carrier fees passed through at cost, averaging ${_PSA} per US SMS on its pricing page. Starter has no platform fee but a {em(_st[2])} monthly minimum spend, which our small store hits: {em(PL[0]['Starter']['usage'])} of usage, so it pays {em(PL[0]['Starter']['total'])}.</p></div></div>"
 + "<h2>Postscript's three plans at the same volume</h2>" + _ps_tbl
 + f"<p>Starter is the cheapest plan at all three of our sizes. On the published rates Growth only wins above about {_g_break:,.0f} US texts a month and Professional above about {_p_break:,.0f}, before counting the features each plan adds. <a href='postscript-pricing.html'>See the Postscript math</a>.</p>"
 + "<h2>What the SMS line leaves out</h2><ul>"
 + f"<li><b>MMS.</b> It costs several times more than SMS. Postscript lists $0.045 per US MMS on Starter, and Klaviyo's calculator uses 4.024 credits for a US toll-free MMS. We assume none.</li>"
 + "<li><b>Segments.</b> A text over 160 characters, or over 70 with an emoji, is billed as more than one segment.</li>"
 + f"<li><b>Dedicated numbers.</b> A dedicated short code is ${PS['short_code']} a month on Postscript.</li>"
 + f"<li><b>AI.</b> Postscript's AI Plan is ${PS['ai_plan']} a month on top of the totals above. None of our figures include AI add-ons.</li>"
 + "<li><b>Inbound replies and other countries.</b> Some carriers charge for inbound messages, and rates outside the US are higher.</li></ul>"
 + OFF(KU, OU, PU, affiliate=False) + faqh(_sfaq)
 + srcs([("Klaviyo pricing page and calculator", "https://www.klaviyo.com/pricing", ECK), ("Omnisend pricing page", "https://www.omnisend.com/pricing/", ECK), ("Manage your Omnisend SMS credits (help center)", "https://support.omnisend.com/en/articles/1832295-manage-your-omnisend-sms-credits-subscription", ECK), ("Postscript pricing page", "https://postscript.io/pricing", ECK), ("Understanding carrier fees (Postscript help center)", "https://help.postscript.io/en/articles/13563901-understanding-carrier-fees", ECK)])
 + f"<p>Compare: {compare_links().replace(' · <a href=' + chr(39) + SMSFN + chr(39) + '>SMS marketing cost per text</a>', '')} · {HUBLINK}</p>{NEWS}",
 head=ld(webpage(SMSFN, "Shopify SMS Marketing Cost per Text 2026: Klaviyo vs Omnisend vs Postscript | Stillprice", "SMS cost per text on Klaviyo, Omnisend and Postscript for Shopify stores.", EC["checked"]), crumbsld(SMSFN, "SMS cost per text")) + faqp(_sfaq), footer_checked=EC["checked"])

# =================== Hub
def hub_row(name, fn, typ, bill, vals, note):
    return f"<tr><td><a href='{fn}'><b>{name}</b></a><br><span class=muted>{typ}</span></td><td>{bill}</td>" + "".join(f"<td class=n data-size='{s['label'].lower()}' data-l='{s['label']}'>{v}</td>" for s, v in zip(ES_, vals)) + f"<td class='muted ck'>{note}</td></tr>"
def hub_head(first):
    return f"<thead><tr><th scope=col>App</th><th scope=col>{first}</th>" + "".join(f"<th scope=col data-size='{s['label'].lower()}'>{s['label']}<br><span style='font-weight:400'>{s['contacts']:,} contacts</span></th>" for s in ES_) + "<th scope=col>Checked</th></tr></thead>"
both = sorted([("Omnisend", "omnisend-pricing.html", "Email + SMS (Pro)", "Billable contacts + SMS credits", [f"<b>{em(o['total'])}</b><br><span class=muted>Pro {em(o['pro'])} + SMS {em(o['sms'])}</span>" for o in OL], ECK, OL[1]["total"]),
               ("Klaviyo", "klaviyo-pricing.html", "Email + SMS", "Active profiles + monthly mobile spend", [f"<b>{em(k['total'])}</b><br><span class=muted>Email {em(k['email'])} + SMS {em(k['sms'])}</span>" for k in KL], ECK, KL[1]["total"])], key=lambda r: r[-1])
t1 = "<div class=tw><table class=cmp>" + hub_head("How it bills") + "<tbody>" + "".join(hub_row(*r[:-1]) for r in both) + "</tbody></table></div>"
t2 = ("<div class=tw><table class=cmp>" + hub_head("SMS line") + "<tbody>"
      + hub_row("Omnisend", "omnisend-pricing.html", "SMS credits (needs Pro)", "Rate by monthly spend", [em(o["sms"]) for o in OL], ECK)
      + hub_row("Klaviyo", "klaviyo-pricing.html", "Mobile spend tier", "Carrier fees included", [em(k["sms"]) for k in KL], ECK)
      + hub_row("Postscript", "postscript-pricing.html", "SMS only. Email not public", "Starter + average carrier fees", [ap(p["Starter"]["total"]) for p in PL], f"{ECK}")
      + "</tbody></table></div>")
hfaq = [("What is the cheapest email and SMS app for a small Shopify store?", f"Of the apps we track, Omnisend Pro with SMS, at {em(OL[0]['total'])} a month for our small store (2,500 contacts, 3,000 US texts). Klaviyo is {em(KL[0]['total'])}. Prices checked {ECK}. Klaviyo's free plan covers up to 250 active profiles, and Omnisend's covers up to 250 contacts."),
        ("How much does SMS marketing cost per message, including carrier fees?", "It depends on the app and the plan. Postscript Starter is $0.009 per US text plus an average carrier fee of $0.00435. Omnisend is $0.009 down to $0.007 per US text by monthly spend. Klaviyo sells monthly spend tiers that include carrier fees, and a US toll-free text uses 1.24 credits."),
        ("What is an SMS segment, and why does an emoji double the cost?", "Texts are billed per segment. A text over 160 characters, or over 70 with an emoji or accented character, is split into several segments, and each one is billed."),
        ("How much does Attentive cost?", "Attentive does not publish prices. Its pricing page says pricing depends on message volume, list size, channels and AI products. We track it as not public and do not estimate it.")]

_em_scale = (
    "<h2>How email &amp; SMS costs scale from 2,500 to 75,000 contacts</h2>"
    "<p class=muted>Contacts and US SMS volume both grow 30× between our small store (2,500 contacts, 3,000 texts) and large store (75,000 contacts, 90,000 texts). Here is the exact published jump:</p>"
    "<div class=tw><table class=plans><thead><tr><th>App &amp; scope</th><th>Small (2.5k / 3k SMS)</th><th>Medium (15k / 18k SMS)</th><th>Large (75k / 90k SMS)</th><th>30× volume jump</th></tr></thead><tbody>"
    f"<tr><td><a href='omnisend-pricing.html'><b>Omnisend</b></a> (Pro + US SMS)</td><td class=n>{em(OL[0]['total'])}</td><td class=n>{em(OL[1]['total'])}</td><td class=n>{em(OL[2]['total'])}</td><td class=n>{OL[2]['total'] / OL[0]['total']:.1f}×</td></tr>"
    f"<tr><td><a href='klaviyo-pricing.html'><b>Klaviyo</b></a> (Email + US SMS)</td><td class=n>{em(KL[0]['total'])}</td><td class=n>{em(KL[1]['total'])}</td><td class=n>{em(KL[2]['total'])}</td><td class=n>{KL[2]['total'] / KL[0]['total']:.1f}×</td></tr>"
    f"<tr><td><a href='postscript-pricing.html'><b>Postscript</b></a> (Starter SMS only + carrier)</td><td class=n>{ap(PL[0]['Starter']['total'])}</td><td class=n>{ap(PL[1]['Starter']['total'])}</td><td class=n>{ap(PL[2]['Starter']['total'])}</td><td class=n>{PL[2]['Starter']['total'] / PL[0]['Starter']['total']:.1f}×</td></tr>"
    "</tbody></table></div>"
)

# =================== Emailwish pricing
EW_EMAIL_ONLY = ("<div class=tw><table class=cmp>" + hub_head("How it bills") + "<tbody>"
 + hub_row("Emailwish", "emailwish-pricing.html", "Email only. Listing requested by Emailwish's team", "Monthly plan + extra emails", [f"<b>{em(x['total'])}</b><br><span class=muted>{e(x['name'])}</span>" for x in EWL], EWCK)
 + hub_row("Omnisend", "omnisend-pricing.html", "Standard, email only", "Billable contacts", [em(o["standard"]) for o in OL], ECK)
 + hub_row("Klaviyo", "klaviyo-pricing.html", "Email plan, email only", "Active profiles", [em(k["email"]) for k in KL], ECK)
 + "</tbody></table></div>")
ewc = "".join(
 f"<div class=card><b>{s['label']} store</b> <span class=muted>({s['contacts']:,} contacts, {s['emails']:,} emails a month)</span>"
 f"<div class=num>{em(x['total'])}<span class=muted>/mo</span></div><span class=plan>{e(x['plan'])}</span><ul class=math>"
 + "".join(f"<li>{e(line)}</li>" for line in x["math"]) + "</ul></div>"
 for s, x in zip(ES_, EWL))
ewfaq = [
 ("How much does Emailwish cost per month for a Shopify store?", f"Emailwish's Shopify App Store listing shows Free at $0, Beginner at $35, Advanced at $100 and Enterprise at $1,000 a month, plus charges for extra emails on paid plans. On our assumptions, email only, that is {em(EWL[0]['total'])}, {em(EWL[1]['total'])} and {em(EWL[2]['total'])} a month for small, medium and large stores. If the contact limits on Emailwish's own pricing page apply, the large store is {em(EWC[2]['total'])} a month. Prices checked {EWCK}."),
 ("Does Emailwish have a free plan?", "Yes. Emailwish's own pricing page lists Seed (Free) with 1,000 email credits a month and 100 contacts. The Shopify App Store listing shows a Free plan but does not state its limits."),
 ("Does Emailwish pricing include SMS?", "Neither the Shopify App Store pricing section nor Emailwish's pricing page lists SMS pricing, so our estimates are for email only.")]
page("emailwish-pricing.html", "Emailwish Pricing 2026: Plans, Email Limits & Real Monthly Cost | Stillprice",
 f"Emailwish pricing explained: Shopify App Store plans, charges for extra emails, and the estimated monthly cost for small, medium and large Shopify stores, with the math. Checked {EWCK}.",
 f"{CRUMB}Emailwish</p><h1>Emailwish pricing: what it really costs a Shopify store</h1><p class=lead>Emailwish combines email automations, live chat, popups, reviews and wishlists. Its paid plans include a monthly number of emails and charge for extra emails.</p><p class=metaline><span class=tag>Prices confirmed</span><span class=muted>Price checked {EWCK} from the official source.</span></p>{HERO_END}"
 + f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Short answer:</b> on our assumptions, Emailwish for email only costs {em(EWL[0]['total'])} a month for a small store, {em(EWL[1]['total'])} for a medium store and {em(EWL[2]['total'])} for a large store. The large-store figure depends on whether Emailwish's <a href='#contact-limits'>contact limits</a> apply. {HUBLINK}.</div>"
 + f"<p class=muted>Note: {e(EW_NOTE)}</p>"
 + vbox("Emailwish",
   "Stores that want email automations, popups, reviews and live chat in one app. Every paid plan on the Shopify App Store listing includes automations and segments, campaigns and prebuilt email series.",
   f"Stores that send far more emails than their plan includes. Our small store sends {ES_[0]['emails']:,} emails, so Beginner is {em(EWL[0]['base'])} plus {em(EWL[0]['extra_cost'])} for extra emails. Count campaigns and automations together.",
   ["Contact limits appear only on Emailwish's own pricing page. What happens above them is unconfirmed.",
    "The Free plan's limits are published only on Emailwish's own pricing page.",
    "The Shopify App Store listing bills recurring and usage-based charges in USD every 30 days.",
    "On Emailwish's own pricing page, A/B testing is marked coming soon."],
   f"For email only, compare Emailwish with Klaviyo's Email plan: {em(EWL[1]['total'])} against {em(KL[1]['email'])} a month for our medium store. If you also send SMS, add the cost of an SMS tool.")
 + "<h2>Plans</h2>" + plans_tbl(["Shopify App Store plan", "Name on emailwish.com", "Monthly price", "Emails included", "Extra emails", "Contact limit (emailwish.com only)"], [
   [f"<b>{q['name']}</b>", q["website_name"], em(q["monthly"]),
    f"{q['emails']:,}/mo" + (" (emailwish.com only)" if q["monthly"] == 0 else ""),
    "Not published" if q["overage_per_1000"] is None else "$" + f"{q['overage_per_1000']:g} per 1,000 emails",
    f"{q['website_contacts']:,}"] for q in EW["plans"]])
 + f"<h2 id='contact-limits'>Where the Shopify App Store and Emailwish's website differ</h2><p>The monthly prices, paid-plan email allowances and extra-email rates match. The Shopify App Store calls the first three plans Free, Beginner and Advanced; Emailwish's website calls them Seed (Free), Launch and Growth. Enterprise has the same name in both.</p><p>{EW_CONTACTS}</p>"
 + "<p>Under the contact limits for Growth and Enterprise, Emailwish's website repeats the extra-email rates. It does not publish a separate price for extra contacts, so we do not estimate one.</p>"
 + "<h2>How email is billed</h2><p>Each paid plan includes a number of emails. After that, Emailwish publishes a rate per 1,000 emails. Neither pricing page says how a partial 1,000 emails is billed; our three sample stores go over by whole thousands.</p>"
 + "<h2>SMS, annual pricing and promotions</h2><p>Neither pricing page lists SMS pricing. Neither shows an annual price or a promotional discount for Emailwish (checked " + EWCK + "). Emailwish's terms mention monthly or annual billing depending on the plan, but do not give prices.</p>"
 + f"<h2>Estimated monthly cost by store size</h2><div class='grid est'>{ewc}</div>{EW_ASSUME}"
 + f"<p><a class=btn href='{EW_SHOPIFY}' rel='nofollow noopener' target='_blank'>Emailwish on the Shopify App Store</a><a class='btn alt' href='{EW_WEB}' rel='nofollow noopener' target='_blank'>Emailwish pricing page</a></p>"
 + faqh(ewfaq)
 + srcs([("Emailwish on the Shopify App Store", EW_SHOPIFY, EWCK), ("Emailwish pricing page", EW_WEB, EWCK), ("Emailwish comparison with Klaviyo", "https://emailwish.com/klaviyo-vs-emailwish/", EWCK), ("Emailwish terms", "https://emailwish.com/toc/", EWCK)])
 + vendor_badge_box("emailwish", "Emailwish", "emailwish-pricing.html")
 + f"<p>Compare: {compare_links('emailwish')} · <a href='klaviyo-cost-calculator.html'>Email &amp; SMS cost calculator</a></p><p class=muted>Other email and SMS apps: <a href='klaviyo-pricing.html'>Klaviyo</a> · <a href='omnisend-pricing.html'>Omnisend</a> · <a href='postscript-pricing.html'>Postscript SMS</a> · <a href='emailwish-pricing.html'>Emailwish</a> · {HUBLINK}</p>{NEWS}",
 head=faqp(ewfaq) + ld(crumbsld("emailwish-pricing.html", "Emailwish pricing")), footer_checked=EW["checked"])

page(ELAND, "What Shopify AI Email and SMS Apps Really Cost | Stillprice",
 f"Compare Klaviyo, Omnisend, Postscript and Emailwish at three Shopify store sizes, with estimated monthly email and SMS costs, dated sources and the math. Checked {ECK}.",
 f"<p class=eyebrow>( Email & SMS apps · checked {ECK} )</p><h1>What Shopify AI email and SMS apps really cost</h1><p class=lead>The AI is the headline. Two quieter things drive the bill: who counts as a billable contact, and how many texts you send. We read every official pricing page by hand and show the monthly bill at three store sizes, with the math.</p>{HERO_END}"
 + f"<p>Prices checked {ECK}. Monthly billing, list prices in USD.</p>{ESZ}"
 + "<h2>Email and SMS together</h2><p>Sorted by the medium store. Postscript is not in this table, because it does not publish email prices.</p>" + t1
 + "<h2>The SMS line, like for like</h2><p>The texting part of the bill only. This is the only place Postscript can be compared fairly.</p>" + t2 + ASSUME
 + "<h2 id='email-only'>Email only</h2><p>Email only, with no SMS, at the same store sizes above. Emailwish is priced on its Shopify App Store email allowances.</p>" + EW_EMAIL_ONLY + EW_LARGE + EW_DISC
 + "<div class=box><b>The free option first.</b> Klaviyo's free plan covers up to 250 active profiles and 500 emails a month. Omnisend's covers 250 contacts and 500 emails. Both are well below our small store. <a href='klaviyo-pricing.html'>Klaviyo pricing</a> · <a href='omnisend-pricing.html'>Omnisend pricing</a></div>"
 + _em_scale
 + f"<h2>Email and SMS pricing comparisons</h2><ul>" + "".join(f"<li><a href='{ecs(x, y)}'>{ENAME[x]} vs {ENAME[y]} pricing</a></li>" for x, y in ECOMPS) + "<li><a href='shopify-sms-marketing-cost-per-text.html'>Shopify SMS marketing cost per text: Klaviyo vs Omnisend vs Postscript</a></li><li><a href='klaviyo-alternatives.html'>Klaviyo alternatives by real cost</a></li><li><a href='omnisend-alternatives.html'>Omnisend alternatives by real cost</a></li><li><a href='postscript-alternatives.html'>Postscript alternatives by real cost</a></li><li><a href='klaviyo-cost-calculator.html'>Interactive Klaviyo vs Omnisend vs Postscript cost calculator</a></li></ul>"
 + "<h2>Why the email and SMS bill surprises people</h2>"
 + "<h3>You pay for contacts you never emailed</h3><p>Klaviyo bills on active profiles, which means anyone you can email, opted in or not. Omnisend bills on billable contacts, which include non-subscribers who can get automations, such as abandoned carts and customers who bought without subscribing. Your bill can rise while your subscriber count stays flat.</p>"
 + f"<h3>SMS is a second bill</h3><p>Klaviyo sells SMS as a monthly mobile spend, Omnisend as a credits subscription (Pro only for new paid subscribers since 4 May 2026) and Postscript per message. At our large store, SMS is {em(KL[2]['sms'])} of Klaviyo's {em(KL[2]['total'])} bill and {em(OL[2]['sms'])} of Omnisend's {em(OL[2]['total'])}.</p>"
 + "<h3>Carrier fees and segments</h3><p>A text over 160 characters, or over 70 with an emoji, is billed as more than one segment. Postscript adds carrier fees on a separate line, and some carriers charge for inbound replies. MMS costs several times more than SMS.</p>"
 + "<h3>Intro prices and promos</h3><p>Omnisend's pricing page leads with 30% off when you pay three months upfront, once. Klaviyo offers a limited-time $1 first month on its Marketing plan. We always use the regular list price.</p>"
 + "<h3>The AI is mostly extra</h3><p>Postscript's AI Plan is $699 a month on top. Klaviyo's Composer and Customer Agent come with small allowances ($10 of Composer usage a month, up from $5 in early November), then cost more. Omnisend's fuller Agent set needs Pro. None of the totals above include AI add-ons.</p>"
 + "<h2>What about Attentive?</h2><p>Attentive does not publish prices. Its " + ext("https://www.attentive.com/pricing", "pricing page") + " says pricing depends on message volume, list size, channels and AI products. It points to a demo. We track it as not public and do not guess.</p>"
 + faqh(hfaq) + NEWS,
 head=faqp(hfaq) + ld(itemlist("Shopify AI email and SMS apps", [{"name": "Klaviyo", "slug": "klaviyo"}, {"name": "Omnisend", "slug": "omnisend"}, {"name": "Postscript", "slug": "postscript"}, {"name": "Emailwish", "slug": "emailwish"}], lambda a: f"{a['slug']}-pricing.html"), crumbs(("Stillprice", "index.html"), ("Email & SMS apps", ELAND))),
 footer_checked=EC["checked"])


# ---- Klaviyo alternatives
_kat = "Klaviyo Alternatives 2026: Real Monthly Cost for Shopify Stores | Stillprice"
_kad = f"Klaviyo alternatives for Shopify compared on real monthly cost at three store sizes: Omnisend (email + US SMS), Postscript (SMS only), and Attentive (quote only). Checked {ECK}."
_ka_rows = "".join([
    hub_row("Omnisend", "omnisend-pricing.html", "Email + SMS", "Contacts + SMS credits (Pro)", [em(o["total"]) for o in OL], "Email + US SMS"),
    hub_row("Emailwish", "emailwish-pricing.html", "Email only", "Monthly plan + extra emails", [em(x["total"]) for x in EWL], "Email only"),
    hub_row("Postscript", "postscript-pricing.html", "SMS (email not public)", "Platform + per text + carrier", [ap(p["Starter"]["total"]) for p in PL], "SMS only"),
    hub_row("Attentive", "shopify-ai-email-sms-apps.html", "Email + SMS", "Quote only", ["Not public", "Not public", "Not public"], "No public prices"),
])
_ka_faq = [
    ("What is the cheapest Klaviyo alternative for Shopify email and SMS?",
     f"Of the email and SMS apps we track with public prices, Omnisend is lower than Klaviyo at every size: {em(OL[0]['total'])} vs {em(KL[0]['total'])} for a small store, {em(OL[1]['total'])} vs {em(KL[1]['total'])} for a medium store, and {em(OL[2]['total'])} vs {em(KL[2]['total'])} for a large store (Email + US SMS). Prices checked {ECK}."),
    ("Can Postscript replace Klaviyo?",
     f"For SMS, yes. Postscript Starter costs $49, {ap(PL[1]['Starter']['total'])}, and {ap(PL[2]['Starter']['total'])} a month across our three store sizes including average US carrier fees. However, Postscript does not publish email pricing, so it is not a like-for-like replacement for Klaviyo's email + SMS bundle."),
    ("Why is Attentive marked Not public?",
     "Attentive does not publish self-serve pricing on its website and directs merchants to a sales demo. Stillprice never guesses unpublished prices."),
]
page("klaviyo-alternatives.html", _kat, _kad,
 f"{CRUMB}Klaviyo alternatives</p><h1>Klaviyo alternatives, compared on real cost</h1>"
 f"<p class=lead>On our assumptions (email + US SMS), Klaviyo costs <b>{em(KL[0]['total'])}</b> a month for a small store, <b>{em(KL[1]['total'])}</b> for a medium store, and <b>{em(KL[2]['total'])}</b> for a large store (<a href='klaviyo-pricing.html'>see the math</a>). Here is how the alternatives we track compare for the same store.</p>{HERO_END}"
 f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b> For email + US SMS, <a href='omnisend-pricing.html'>Omnisend Pro</a> is lower than Klaviyo at every store size: {em(OL[0]['total'])} vs {em(KL[0]['total'])} (small), {em(OL[1]['total'])} vs {em(KL[1]['total'])} (medium), and {em(OL[2]['total'])} vs {em(KL[2]['total'])} (large). For SMS only, <a href='postscript-pricing.html'>Postscript Starter</a> is $49, {ap(PL[1]['Starter']['total'])}, and {ap(PL[2]['Starter']['total'])}.</div>"
 f"{esizes()}{size_controls()}<div class=tw><table class=cmp>{hub_head('App')}<tbody>{_ka_rows}</tbody></table></div></div>"
 f"<p class=muted>Omnisend is like-for-like (email + US SMS on Pro). Postscript is priced as SMS only because its email prices are not published. Attentive is quote-only. Run your own SMS volume in the <a href='klaviyo-cost-calculator.html'>Klaviyo cost calculator</a>, or read <a href='klaviyo-vs-omnisend-pricing.html'>Klaviyo vs Omnisend</a> and <a href='klaviyo-vs-postscript-pricing.html'>Klaviyo vs Postscript</a>.</p>"
 + faqh(_ka_faq) + NEWS,
 head=faqp(_ka_faq) + ld(webpage("klaviyo-alternatives.html", _kat, _kad, EC["checked"]), crumbsld("klaviyo-alternatives.html", "Klaviyo alternatives")),
 footer_checked=EC["checked"])

# ---- Klaviyo cost calculator (uses verified official tiers from data/emailsms_apps.json)
(O / "klaviyo-calc.js").write_text((R / "assets/klaviyo-calc.js").read_text())
_kct = "Klaviyo Cost Calculator for Shopify (2026): Email + US SMS vs Omnisend & Postscript | Stillprice"
_kcd = f"Estimate your monthly Klaviyo bill for email and US SMS using hand-checked official pricing tiers (checked {ECK}), side by side with Omnisend and Postscript."
page("klaviyo-cost-calculator.html", _kct, _kcd,
 f"{CRUMB}Klaviyo cost calculator</p><h1>Klaviyo <em>cost calculator</em></h1>"
 f"<p class=lead>Pick a hand-checked active profile tier and dial in your monthly US SMS volume to compare Klaviyo (Email or Marketing plan) against Omnisend and Postscript, with the exact math shown.</p>{HERO_END}"
 f"""<div class="calc box" data-track-event="calculator_interact" data-track-app="klaviyo-cost-calculator"><div class=cin>
<div class=cpair><div><label for=kc-profiles>Active profiles (hand-checked official tiers)</label><select id=kc-profiles><option value="2500">2,500 active profiles (Small store)</option><option value="15000" selected>15,000 active profiles (Medium store)</option><option value="75000">75,000 active profiles (Large store)</option></select></div>
<div><label for=kc-plan>Klaviyo plan</label><select id=kc-plan><option value="email" selected>Email plan</option><option value="marketing">Marketing plan (Recommended)</option></select></div></div>
<label for=kc-sms style="margin-top:12px;display:block">Monthly US SMS texts</label><div class=crange><input id=kc-slide type=range min=0 max=90000 step=500 value=18000 aria-label="Monthly US SMS texts"><input id=kc-sms type=number min=0 max=90000 step=500 value=18000 inputmode=numeric></div>
<div class=cpair><div><label for=kc-sender>Klaviyo US SMS sender type</label><select id=kc-sender><option value="tollfree" selected>Toll-free (1.24 credits / text)</option><option value="shortcode">Short code (1.101 credits / text)</option></select></div></div></div>
<div id=kc-head class=chead></div>
<div id=kc-receipt-bar class=receipt-bar><button id=kc-rc-download type=button class="btn light sm" data-track-event="receipt_download" data-track-app="klaviyo-cost-calculator">Download Real Bill Receipt (PNG)</button><button id=kc-rc-copy type=button class="btn alt sm" data-track-event="receipt_copy" data-track-app="klaviyo-cost-calculator">Copy Share Text</button><span id=kc-rc-msg class=receipt-msg role=status aria-live=polite></span></div></div>
<h2>Side-by-side breakdown</h2><p class=muted>Tap any app to inspect the exact math. List prices checked by hand {ECK}. Profile tiers are locked to the three official sizes we check weekly because Stillprice never guesses unpublished intermediate tiers.</p>
<div id=kc-rows class=crows></div>
<p class=muted>Assumes 1-segment US SMS (under 160 characters, no emoji). Taxes, MMS, international SMS, and AI add-ons excluded. See <a href="klaviyo-pricing.html">Klaviyo pricing</a>, <a href="klaviyo-alternatives.html">Klaviyo alternatives</a>, and <a href="methodology.html#emailsms">how we calculate email &amp; SMS</a>.</p>
""" + (("<p class=muted>Omnisend is an affiliate app for us: we may earn a commission if you sign up through a link labelled &quot;affiliate link&quot;, at no extra cost to you. Official pricing links go straight to the vendor, and affiliate status never changes a price, a verdict or a sort order. We have no affiliate deal with Klaviyo or Postscript. <a href='disclosure.html'>Affiliate disclosure</a>.</p>") if OM_AFF else "") + f"""
<script>window.SP_EMAILSMS={json.dumps({"klaviyo": K, "omnisend": OM, "postscript": PS, "emailwish": dict(EW, sizes={str(s["contacts"]): s for s in ES_})})};</script><script src="receipt.js" defer></script><script src="klaviyo-calc.js" defer></script>"""
 + NEWS,
 head=ld({"@context": "https://schema.org", "@type": "WebApplication", "name": "Stillprice Klaviyo Cost Calculator", "applicationCategory": "BusinessApplication", "operatingSystem": "Web", "url": curl("klaviyo-cost-calculator.html"), "description": _kcd, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "publisher": {"@type": "Organization", "name": "Stillprice", "url": S["base_url"] + "/"}}, crumbsld("klaviyo-cost-calculator.html", "Klaviyo cost calculator")),
 footer_checked=EC["checked"])


# ---- Omnisend alternatives
_oat = "Omnisend Alternatives 2026: Real Monthly Cost for Shopify Stores | Stillprice"
_oad = f"Omnisend alternatives for Shopify compared on real monthly cost at three store sizes: Klaviyo (email + US SMS), Postscript (SMS only), and Attentive (quote only). Checked {ECK}."
_oa_rows = "".join([
    hub_row("Klaviyo", "klaviyo-pricing.html", "Email + SMS", "Active profiles + mobile spend", [em(k["total"]) for k in KL], "Email + US SMS"),
    hub_row("Emailwish", "emailwish-pricing.html", "Email only", "Monthly plan + extra emails", [em(x["total"]) for x in EWL], "Email only"),
    hub_row("Postscript", "postscript-pricing.html", "SMS (email not public)", "Platform + per text + carrier", [ap(p["Starter"]["total"]) for p in PL], "SMS only"),
    hub_row("Attentive", "shopify-ai-email-sms-apps.html", "Email + SMS", "Quote only", ["Not public", "Not public", "Not public"], "No public prices"),
])
_oa_faq = [
    ("Is Klaviyo more expensive than Omnisend?",
     f"On our three standardized Shopify store sizes, yes. Klaviyo (Email + US SMS) costs {em(KL[0]['total'])}, {em(KL[1]['total'])}, and {em(KL[2]['total'])} a month compared with Omnisend (Pro + US SMS) at {em(OL[0]['total'])}, {em(OL[1]['total'])}, and {em(OL[2]['total'])}. Prices checked {ECK}."),
    ("When does switching from Omnisend to Postscript make sense?",
     f"Postscript only publishes SMS pricing ({ap(PL[0]['Starter']['total'])}, {ap(PL[1]['Starter']['total'])}, and {ap(PL[2]['Starter']['total'])} a month on Starter including average US carrier fees). It fits stores that want a dedicated SMS tool alongside a separate email provider rather than an all-in-one bundle."),
]
page("omnisend-alternatives.html", _oat, _oad,
 f"{CRUMB}Omnisend alternatives</p><h1>Omnisend alternatives, compared on real cost</h1><p class=lead>On our assumptions, Omnisend (Pro + US SMS) costs about <b>{em(OL[0]['total'])}</b> a month for a small store, <b>{em(OL[1]['total'])}</b> for a medium store, and <b>{em(OL[2]['total'])}</b> for a large store (<a href='omnisend-pricing.html'>see the math</a>). Here is how the alternatives compare for the same store.</p>{HERO_END}"
 f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b> On our email + US SMS assumptions, Omnisend Pro ({em(OL[0]['total'])} / {em(OL[1]['total'])} / {em(OL[2]['total'])}) is lower than <a href='klaviyo-pricing.html'>Klaviyo</a> ({em(KL[0]['total'])} / {em(KL[1]['total'])} / {em(KL[2]['total'])}) at all three store sizes. <a href='postscript-pricing.html'>Postscript</a> publishes SMS-only pricing ($49 / {ap(PL[1]['Starter']['total'])} / {ap(PL[2]['Starter']['total'])}); Attentive is quote-only.</div>"
 f"{ESZ}<div class=tw><table class=cmp>" + hub_head("How it bills") + f"<tbody>{_oa_rows}</tbody></table></div>{ASSUME}"
 f"<p><a class=btn href='klaviyo-cost-calculator.html'>Compare in the interactive calculator</a><a class='btn alt' href='{OU[1]}' rel='nofollow noopener' target='_blank'>Omnisend official pricing</a>{OM_AFF_BTN}</p>"
 + (OM_NOTE if OM_AFF else "")
 + faqh(_oa_faq)
 + f"<p class=muted>Compare: <a href='klaviyo-vs-omnisend-pricing.html'>Klaviyo vs Omnisend</a> · <a href='omnisend-vs-postscript-pricing.html'>Omnisend vs Postscript</a> · <a href='klaviyo-alternatives.html'>Klaviyo alternatives</a> · {HUBLINK}</p>{NEWS}",
 head=faqp(_oa_faq) + ld(webpage("omnisend-alternatives.html", _oat, _oad, EC["checked"]), crumbsld("omnisend-alternatives.html", "Omnisend alternatives")),
 footer_checked=EC["checked"])

# ---- Postscript alternatives
_pat = "Postscript Alternatives 2026: Real Monthly Cost for Shopify SMS | Stillprice"
_pad = f"Postscript SMS alternatives for Shopify compared on real monthly cost at three store sizes: Omnisend SMS credits, Klaviyo mobile spend, and Attentive (quote only). Checked {ECK}."
_pa_rows = "".join([
    hub_row("Omnisend (SMS line)", "omnisend-pricing.html", "SMS credits (requires Pro plan)", "Per US text by monthly spend", [em(o["sms"]) for o in OL], "SMS line only"),
    hub_row("Klaviyo (SMS line)", "klaviyo-pricing.html", "Mobile spend tier (carrier incl.)", "Credits per US text", [em(k["sms"]) for k in KL], "SMS line only"),
    hub_row("Attentive", "shopify-ai-email-sms-apps.html", "Email + SMS", "Quote only", ["Not public", "Not public", "Not public"], "No public prices"),
])
_pa_faq = [
    ("What is the cheapest Postscript alternative for Shopify SMS?",
     f"On the SMS line alone, Omnisend SMS credits cost {em(OL[0]['sms'])}, {em(OL[1]['sms'])}, and {em(OL[2]['sms'])} a month across our three sizes (though new paid subscribers also need Omnisend Pro for email). Klaviyo's mobile spend line is {em(KL[0]['sms'])}, {em(KL[1]['sms'])}, and {em(KL[2]['sms'])} including carrier fees, compared with Postscript Starter at {ap(PL[0]['Starter']['total'])}, {ap(PL[1]['Starter']['total'])}, and {ap(PL[2]['Starter']['total'])}. Checked {ECK}."),
    ("Should I bundle SMS with email instead of using Postscript?",
     f"If you already pay for Klaviyo or Omnisend for email, adding SMS there avoids a separate platform fee — compare your exact monthly text volume in our interactive calculator."),
]
page("postscript-alternatives.html", _pat, _pad,
 f"{CRUMB}Postscript alternatives</p><h1>Postscript alternatives, compared on real cost</h1><p class=lead>On our assumptions, Postscript Starter costs about <b>{ap(PL[0]['Starter']['total'])}</b> a month for a small store, <b>{ap(PL[1]['Starter']['total'])}</b> for a medium store, and <b>{ap(PL[2]['Starter']['total'])}</b> for a large store including average US carrier fees (<a href='postscript-pricing.html'>see the math</a>). Here is how the SMS alternatives compare.</p>{HERO_END}"
 f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b> On the US SMS line alone, <a href='omnisend-pricing.html'>Omnisend</a> credits cost {em(OL[0]['sms'])} / {em(OL[1]['sms'])} / {em(OL[2]['sms'])} (requires Pro plan) and <a href='klaviyo-pricing.html'>Klaviyo</a> SMS costs {em(KL[0]['sms'])} / {em(KL[1]['sms'])} / {em(KL[2]['sms'])} (on top of Email), compared with Postscript Starter at {ap(PL[0]['Starter']['total'])} / {ap(PL[1]['Starter']['total'])} / {ap(PL[2]['Starter']['total'])}.</div>"
 f"{ESZ}<div class=tw><table class=cmp>" + hub_head("SMS billing") + f"<tbody>{_pa_rows}</tbody></table></div>{ASSUME}"
 f"<p><a class=btn href='klaviyo-cost-calculator.html'>Compare in the interactive calculator</a><a class='btn alt' href='{PU[1]}' rel='nofollow noopener' target='_blank'>Postscript official pricing</a></p>"
 + faqh(_pa_faq)
 + f"<p class=muted>Compare: <a href='klaviyo-vs-postscript-pricing.html'>Klaviyo vs Postscript</a> · <a href='omnisend-vs-postscript-pricing.html'>Omnisend vs Postscript</a> · <a href='klaviyo-alternatives.html'>Klaviyo alternatives</a> · {HUBLINK}</p>{NEWS}",
 head=faqp(_pa_faq) + ld(webpage("postscript-alternatives.html", _pat, _pad, EC["checked"]), crumbsld("postscript-alternatives.html", "Postscript alternatives")),
 footer_checked=EC["checked"])
