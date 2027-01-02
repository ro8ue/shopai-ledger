import json, html, pathlib, re
from calc import MODELS, m
R = pathlib.Path(__file__).parent
O = R / "site"; O.mkdir(exist_ok=True)
D = json.load(open(R / "data/apps.json")); S = D["site"]; A = D["apps"]; e = html.escape
SIZES = S["sizes"]; RATE = S["ai_rate"]; BY = {a["slug"]: a for a in A}
def hd(iso):
    try:
        y, mth, d = iso.split("-")
        return f"{int(d)} {['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][int(mth)-1]} {y}"
    except Exception:
        return iso
def faq_html(items):
    return "<h2>FAQ</h2><div class=faq>" + "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in items) + "</div>"
for a in A:
    a["est"] = [MODELS[a["model"]](a["params"], s["conv"], s["seats"], int(s["conv"] * RATE)) for s in SIZES]
# Search & recommendations category (data/search_apps.json, calc_search.py)
from calc_search import MODELS as SMODELS
SD = json.load(open(R / "data/search_apps.json")); SC = SD["category"]; SA = SD["apps"]; SSIZES = SC["sizes"]; SBY = {a["slug"]: a for a in SA}
for a in SA:
    a["est"] = [SMODELS[a["model"]](a["params"], s, i) for i, s in enumerate(SSIZES)]
SLAND = SC["slug"] + ".html"
SUPPORT = "shopify-ai-support-apps.html"
def money(o): return "Not public" if o["total"] is None else m(o["total"])
def link(a): return a["pricing_url"]
def colmax(apps, k): return max([x["est"][k]["total"] for x in apps if x["est"][k]["total"]] or [1])
def cell(o, mx, txt):
    if o["total"] is None: return f"<span class='tag np'>{txt}</span>"
    return f"{txt}<span class=bar style='--w:{max(0, min(100, round(o['total'] / mx * 100)))}%'></span>"

CSS = (R / "design.css").read_text()  # edit design.css, not style.css (style.css is generated)
HERO_END = "<!--/hero-->"

NAV = [(SUPPORT, "Support apps"), (SLAND, "Search & recommendations"), ("shopify-ai-email-sms-apps.html", "Email & SMS"), ("essays.html", "Essays"), ("/stack-audit", "Stack Audit")]
def ld(*objs): return "".join('<script type="application/ld+json">' + json.dumps(o) + "</script>" for o in objs)
def curl(fn):  # clean absolute URL for a generated page file name
    return S["base_url"] + "/" + ("" if fn == "index.html" else fn[:-5] if fn.endswith(".html") else fn)
# Internal links use clean URLs (vercel.json cleanUrls): 'gorgias-pricing.html#x' -> '/gorgias-pricing#x', 'index.html' -> '/'.
_INT = re.compile(r"""href=(['"])(?![a-z][a-z0-9+.-]*:|/|#)([a-z0-9][a-z0-9-]*)\.html(#[^'"]*)?\1""")
def clean_links(h): return _INT.sub(lambda m: f"href={m[1]}/{'' if m[2] == 'index' else m[2]}{m[3] or ''}{m[1]}", h)
def crumbs(*items):  # BreadcrumbList from (name, page file name) pairs
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": curl(f)} for i, (n, f) in enumerate(items)]}
def webpage(fn, title, desc, modified):
    return {"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc, "url": curl(fn), "dateModified": modified, "inLanguage": "en", "isPartOf": {"@type": "WebSite", "name": "Stillprice", "url": S["base_url"] + "/"}, "publisher": {"@type": "Organization", "name": "Stillprice", "url": S["base_url"] + "/"}}
def itemlist(name, apps, fn_of):
    return {"@context": "https://schema.org", "@type": "ItemList", "name": name, "numberOfItems": len(apps), "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": curl(fn_of(a)), "name": a["name"]} for i, a in enumerate(apps)]}
PAGES = []
LOGO = """<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="0.5" y="0.5" width="23" height="23" rx="4" fill="none" stroke="currentColor" stroke-opacity=".35"/><rect x="5" y="6" width="14" height="2" rx="1" fill="currentColor"/><rect x="5" y="11" width="9" height="2" rx="1" fill="currentColor"/><rect x="5" y="16" width="11.5" height="2" rx="1" fill="currentColor" fill-opacity=".55"/></svg>"""
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Mono:wght@400;700&family=Playfair+Display:ital,wght@1,400;1,500&display=swap">'
# ---- Analytics: Vercel Web Analytics (Hobby free tier, 50k events/month, no overage billing)
# plus Umami Cloud (cookieless, no banner). Empty UMAMI_ID skips only the Umami snippet.
VERCEL_ANALYTICS = (
    '<script>window.va = window.va || function () { (window.vaq = window.vaq || []).push(arguments); };</script>'
    '<script defer src="/_vercel/insights/script.js"></script>')
UMAMI_ID = "ef83573c-dc05-416b-8ade-a59229995cc7"
ANALYTICS = VERCEL_ANALYTICS + ("" if not UMAMI_ID else (
    f'<script defer src="https://cloud.umami.is/script.js" data-website-id="{UMAMI_ID}" data-domains="stillprice.com" data-exclude-search="true"></script>'
    # Outbound clicks: rel=sponsored links count as "affiliate-click", every other external link as "outbound-click".
    '<script>document.addEventListener("click",function(ev){var a=ev.target.closest&&ev.target.closest("a[href]");if(!a||a.host===location.host||!/^https?:/.test(a.href))return;'
    'var r=(a.getAttribute("rel")||"").indexOf("sponsored")>-1;var d={dest:a.host,url:a.href.slice(0,300),page:location.pathname,label:(a.textContent||"").trim().slice(0,80)};'
    'if(window.umami&&umami.track)umami.track(r?"affiliate-click":"outbound-click",d);},true);</script>'))

# ---- Honest verdicts (human written opinion; every number comes from data/*.json). Affiliate status never changes these.
VERDICTS = {
 "gorgias-pricing.html": dict(app="Gorgias", aff=True,
  suits="Stores that live in email and social tickets and want orders, returns and refunds handled in one helpdesk. Gorgias bills by tickets, not seats, so a big team on modest volume does fine.",
  over="Small and medium stores that mostly need chat. On our numbers a medium store pays about $1,015 a month on Pro. Zipchat costs $300 at the same volume. Chatty's Plus plan is $199 with 1,000 AI conversations, which covers it. Of the Gorgias bill, $465 is AI overage: 500 AI interactions, minus the 190 included, at $1.50 each. The Pro card itself is $550 (Helpdesk $360 + AI Agent $190).",
  gotchas=["Every AI interaction also counts as a helpdesk ticket, so automation eats into your ticket allowance too.","Past the included allowance the plan cards charge $1.50 per automated interaction. The FAQ rates of $1.00 monthly and $0.90 annual are the price of the included AI Agent block, not the overage.","Annual cards with AI Agent are Basic $77, Pro $471 and Advanced $1,227. Get your quote in writing.","Advanced ($1,430 a month with AI Agent) is sold through a demo. You cannot just click to buy it."],
  bottom="Good product, often poor value at or below about 1,000 conversations a month. We earn a commission if you sign up through our link. That does not change this verdict."),
 "gorgias-alternatives.html": dict(app="Gorgias alternatives", aff=False,
  suits="If you need a real helpdesk, HubSpot, Richpanel, Re:amaze and Intercom Fin land between $378 and $573 a month for our medium store. All four are below Gorgias at $1,015. If you only need chat with AI, Zipchat is $300 at the same volume, far less than Gorgias. Chatty is $199 on Plus, which includes 1,000 AI conversations.",
  over="Anyone paying for a full helpdesk when Shopify Inbox would do. Inbox is free and now has an AI agent. On our numbers Zendesk is the priciest published bill: about $1,118 medium and $4,295 for a large one. Siena AI no longer publishes prices.",
  gotchas=["Seat based tools (Intercom, Zendesk, HubSpot, Re:amaze, Freshdesk, Richpanel) get expensive fast as your team grows.","Chat only tools (Zipchat, Chatty, Shopify Inbox) do not handle email tickets, so they are not a like for like swap.","Tidio's public prices stop at 1,000 conversations a month (Plus above that is a quote), so we cannot rank it for large stores."],
  bottom="Price the job you actually have. Most small stores are buying more helpdesk than they use."),
 "searchanise-pricing.html": dict(app="Searchanise", aff=True,
  suits="Most small and medium catalogs. You pay by product count only, and searches are unlimited, so a traffic spike or Black Friday does not raise the bill. On our numbers that is $19 for a small store, $39 for a medium store and $139 for a large one.",
  over_label="Who doesn't need to pay.",
  over="Stores with up to 25 products, which fit the free plan. Also stores that only need filters, synonyms and boosts, which Shopify Search & Discovery does for $0.",
  gotchas=["Tiers jump with catalog size: at 7,501 products you move from $39 to $89.","Bigger plans add support hours and a dedicated server, not better core search. Do not upgrade for features.","Annual billing saves up to 17%. The monthly figures on this page are the higher ones."],
  bottom="Fair value and the most predictable paid bill in the search category. We earn a commission if you sign up through our link. That does not change this verdict."),
 "rebuy-vs-limespot-pricing.html": dict(app="Rebuy vs LimeSpot", aff=False,
  suits="LimeSpot replaced its Turbo and Max tables with one plan, Growth Agents, priced on revenue: $79 for our small store, $299 medium and $899 large. Rebuy publishes order-volume prices: about $35 small, $69 medium and $264 large for Search & Collections (checked 15 Nov 2026).",
  over="Anyone still comparing Rebuy on the old $534 a month Platform One figure. We did not find that package on Rebuy's public page. Its Search & Collections order tiers are public: $35 small, $69 medium and $264 large on our numbers (checked 15 Nov 2026). At 10,000 or more orders a month, Rebuy still says to talk to sales.",
  gotchas=["LimeSpot now prices on revenue only, so a store with few orders but high revenue pays more than it did on Turbo.","LimeSpot's Shopify listing says its price starts at $79.","When we checked, Rebuy's Shopify App Store page showed 'not currently available' from our location."],
  bottom="Rebuy is cheaper than LimeSpot at all three of our store sizes: $35 vs $79 small, $69 vs $299 medium and $264 vs $899 large. Neither app pays us."),
 "klevu-alternatives.html": dict(app="Klevu alternatives", aff=False,
  suits="Klevu and Searchspring (Athos Commerce) are quote only annual plans, built for enterprise merchandising teams. If you want a known bill, Searchanise ($39), Algolia (about $87.50) and Doofinder ($186) all publish prices for our medium store.",
  over="Small and mid stores signing an annual Athos contract for search they could get from a published plan, or from the free Shopify Search & Discovery.",
  gotchas=["Athos bills separately from your Shopify invoice, on an annual plan.","Algolia and Doofinder count search requests, and search as you type sends one per keystroke, so busy months cost more.","Doofinder's Shopify App Store prices ($61, $186, $436) are higher than its own website prices ($49, $149, $349)."],
  bottom="Get a quote only after you have priced two published alternatives. We earn a commission from Searchanise, one of the apps listed. That does not change this verdict."),
}
def verdict(fn):
    v = VERDICTS.get(fn)
    if not v: return ""
    g = "".join(f"<li>{e(x)}</li>" for x in v["gotchas"])
    over_lab = v.get("over_label", "Who overpays, and why.")
    return (f"<div class='box verdict'><p class=eyebrow style='color:inherit;opacity:.6;margin:0 0 6px'>( Our verdict )</p><h2 style='margin-top:0'>Honest take: {e(v['app'])}</h2>"
            f"<p><b>Who it suits.</b> {e(v['suits'])}</p><p><b>{e(over_lab)}</b> {e(v['over'])}</p><p><b>Gotchas.</b></p><ul>{g}</ul><p><b>Bottom line.</b> {e(v['bottom'])}</p>"
            "<p class=muted style='font-size:14px'>Opinion, written by a person. Numbers come from the estimates on this site. <a href='principles.html'>Affiliate status never changes a verdict.</a></p></div>")
AUDIT_CTA = (
    "<div class='box audit-cta'><h2>Get a written Stack Audit</h2>"
    "<p>We review the support and search apps in your Shopify store and send you a written report "
    "within 48 hours of getting your complete details. It is usually $149 one time. "
    "For the first requests the fee is waived, and you do not need a call, a store login or a card.</p>"
    "<p><a class='btn' href='/stack-audit'>Request a free Stack Audit <span class=arr>→</span></a></p></div>"
)

def wants_audit_cta(fn):
    if fn == "stack-audit.html":
        return False
    return (
        fn.endswith("-pricing.html")
        or fn.endswith("-alternatives.html")
        or fn in (SUPPORT, SLAND, "shopify-ai-email-sms-apps.html",
                  "index.html", "free-calculator.html", "klaviyo-cost-calculator.html", "essays.html")
    )

def wants_best_value(fn):
    if fn in ("stack-audit.html", "index.html", "free-calculator.html", "essays.html"):
        return False
    return (
        fn.endswith("-pricing.html")
        or fn.endswith("-alternatives.html")
        or fn in (SUPPORT, SLAND, "shopify-ai-email-sms-apps.html")
    )

def insert_after_first_table(rest, chunk):
    if not chunk:
        return rest
    m = re.search(r"</table>(?:\s*</div>){1,2}", rest, re.I)
    if m:
        return rest[:m.end()] + chunk + rest[m.end():]
    return rest + chunk


def related_links_box(fn):
    """Compact internal cross-link strip inside <main> for every app, comparison, and alternatives page."""
    if fn == "shopify-sms-marketing-cost-per-text.html":
        return ("<nav class='box related-links' aria-label='Related Stillprice guides'><p><b>Keep comparing:</b> <a href='shopify-ai-email-sms-apps.html'>Shopify AI email &amp; SMS apps</a> · "
                "<a href='klaviyo-vs-omnisend-pricing.html'>Klaviyo vs Omnisend</a> · <a href='klaviyo-vs-postscript-pricing.html'>Klaviyo vs Postscript</a> · <a href='omnisend-vs-postscript-pricing.html'>Omnisend vs Postscript</a> · "
                "<a href='klaviyo-cost-calculator.html'>Klaviyo cost calculator</a> · <a href='price-moves.html'>Dated price moves</a></p></nav>")
    if not (fn.endswith("-pricing.html") or fn.endswith("-alternatives.html")):
        return ""
    email_slugs = {"klaviyo", "omnisend", "postscript", "emailwish"}
    email_vs = [("klaviyo", "omnisend"), ("klaviyo", "postscript"), ("omnisend", "postscript"), ("klaviyo", "emailwish")]
    slug = fn[:-13] if fn.endswith("-pricing.html") else fn[:-18]
    if "-vs-" in slug:
        parts = slug.split("-vs-", 1)
        is_email = parts[0] in email_slugs or parts[1] in email_slugs
        is_search = (parts[0] in SBY or parts[1] in SBY) and not is_email
        if is_email:
            hub = ("Shopify AI email & SMS apps", "shopify-ai-email-sms-apps.html")
            calc = ("Klaviyo cost calculator", "klaviyo-cost-calculator.html")
            vs_links = [(f"{x.title()} vs {y.title()}", cslug(x, y)) for x, y in email_vs if cslug(x, y) != fn][:2]
        elif is_search:
            hub = ("Shopify AI search & recommendation apps", SLAND)
            calc = ("AI support cost calculator", "free-calculator.html")
            vs_links = [(f"{sshort(SBY[x])} vs {sshort(SBY[y])}", cslug(x, y)) for x, y in SCOMPS if (parts[0] in (x, y) or parts[1] in (x, y)) and cslug(x, y) != fn][:3]
            if not vs_links:
                vs_links = [(f"{sshort(SBY[x])} vs {sshort(SBY[y])}", cslug(x, y)) for x, y in SCOMPS[:2]]
        else:
            hub = ("Shopify AI support apps", SUPPORT)
            calc = ("Free AI support calculator", "free-calculator.html")
            vs_links = [(f"{short(BY[x])} vs {short(BY[y])}", cslug(x, y)) for x, y in COMPS if (parts[0] in (x, y) or parts[1] in (x, y)) and cslug(x, y) != fn][:3]
            if not vs_links:
                vs_links = [(f"{short(BY[x])} vs {short(BY[y])}", cslug(x, y)) for x, y in COMPS[:2]]
    else:
        is_email = slug in email_slugs
        is_search = slug in SBY and not is_email
        if is_email:
            hub = ("Shopify AI email & SMS apps", "shopify-ai-email-sms-apps.html")
            calc = ("Klaviyo cost calculator", "klaviyo-cost-calculator.html")
            vs_links = [(f"{x.title()} vs {y.title()}", cslug(x, y)) for x, y in email_vs if slug in (x, y)][:2]
        elif is_search:
            hub = ("Shopify AI search & recommendation apps", SLAND)
            calc = ("AI support cost calculator", "free-calculator.html")
            vs_links = [(f"{sshort(SBY[x])} vs {sshort(SBY[y])}", cslug(x, y)) for x, y in SCOMPS if slug in (x, y)][:3]
            if not vs_links:
                vs_links = [(f"{sshort(SBY[x])} vs {sshort(SBY[y])}", cslug(x, y)) for x, y in SCOMPS[:2]]
        else:
            hub = ("Shopify AI support apps", SUPPORT)
            calc = ("Free AI support calculator", "free-calculator.html")
            vs_links = [(f"{short(BY[x])} vs {short(BY[y])}", cslug(x, y)) for x, y in COMPS if slug in (x, y)][:3]
            if not vs_links:
                vs_links = [(f"{short(BY[x])} vs {short(BY[y])}", cslug(x, y)) for x, y in COMPS[:2]]
    links = [f"<a href='{hub[1]}'>{e(hub[0])}</a>"]
    links += [f"<a href='{href}'>{e(lab)}</a>" for lab, href in vs_links]
    _alt_names = {"klaviyo": "Klaviyo", "omnisend": "Omnisend", "postscript": "Postscript"}
    for k in slug.split("-vs-"):
        if f"{k}-alternatives.html" == fn: continue
        if is_email and k in _alt_names: links.append(f"<a href='{k}-alternatives.html'>{_alt_names[k]} alternatives</a>"); break
        if is_search and k in SALTS: links.append(f"<a href='{k}-alternatives.html'>{e(sshort(SBY[k]))} alternatives</a>"); break
        if not is_email and not is_search and k in ALTS: links.append(f"<a href='{k}-alternatives.html'>{e(short(BY[k]))} alternatives</a>"); break
    if is_email: links.append("<a href='shopify-sms-marketing-cost-per-text.html'>SMS cost per text</a>")
    links.append(f"<a href='{calc[1]}'>{e(calc[0])}</a>")
    links.append("<a href='price-moves.html'>Dated price moves</a>")
    return "<nav class='box related-links' aria-label='Related Stillprice guides'><p><b>Keep comparing:</b> " + " · ".join(links) + "</p></nav>"

def disclosure_note(fn, rest):
    """Required disclosures: Gorgias, Searchanise and Omnisend (affiliates), Merrows, Aide and Dori (listed at the founder's request).
    Added to every app, comparison, alternatives and hub page that names one of them without already disclosing it."""
    if not (fn.endswith("-alternatives.html") or (fn.endswith("-pricing.html") and "-vs-" in fn) or fn in (SUPPORT, SLAND, "shopify-ai-email-sms-apps.html")):
        return ""
    txt = html.unescape(re.sub(r"<[^>]+>", " ", rest))
    out = []
    aff = [n for n in ("Gorgias", "Searchanise", "Omnisend") if re.search(rf"\b{n}\b", txt)]
    if aff and not re.search(r"commission|is an affiliate|affiliate partner|affiliate app", txt, re.I):
        out.append(f"{' and '.join(aff)} {'is an affiliate app' if len(aff) == 1 else 'are affiliate apps'} for us: we may earn a commission if you sign up through a link labelled &quot;affiliate link&quot;, at no extra cost to you. Official pricing links go straight to the vendor, and affiliate status never changes a price, a verdict or a sort order. <a href='disclosure.html'>Affiliate disclosure</a>.")
    fnd = [n for n in ("Merrows", "Aide", "Dori") if re.search(rf"\b{n}\b", txt)]
    if fnd and not re.search(r"founder", txt, re.I):
        out.append(f"{fnd[0] if len(fnd) == 1 else ', '.join(fnd[:-1]) + ' and ' + fnd[-1]} {'is' if len(fnd) == 1 else 'are'} listed at {'its' if len(fnd) == 1 else 'their'} founder{'' if len(fnd) == 1 else 's'}' request, not as {'an affiliate' if len(fnd) == 1 else 'affiliates'}. We check every number on {'its' if len(fnd) == 1 else 'their'} own pricing page ourselves.")
    if re.search(r"\bEmailwish\b", txt, re.I) and "Listing requested by Emailwish's team" not in txt:
        out.append("Listing requested by Emailwish's team. Emailwish is not an affiliate. We check every number on its official pricing pages ourselves.")
    if re.search(r"\bSpur\b", txt, re.I) and "Listing requested by Spur's team" not in txt:
        out.append("Listing requested by Spur's team. Spur is not an affiliate. We check every number on its official pricing pages ourselves.")
    if re.search(r"\bVosaire\b", txt, re.I) and "Listing requested by Vosaire's team" not in txt:
        out.append("Listing requested by Vosaire's team. Vosaire is not an affiliate. We check every number on its official pricing pages ourselves.")
    return "".join(f"<p class=muted><b>Disclosure:</b> {o}</p>" for o in out)

def page(fn, title, desc, body, head="", footer_checked=None, og_image=None):
    PAGES.append(fn)
    url = curl(fn)
    og = og_image or (S["base_url"] + "/og-default.jpg")
    nav = "".join(f'<a href="{h}"' + (' aria-current="page"' if h == fn else "") + f'>{t}</a>' for h, t in NAV)
    news = NEWS in body; body = body.replace(NEWS, "")
    hero, sep, rest = body.partition(HERO_END)
    if not sep: hero, rest = "", body
    rest = alert_box(fn) + verdict(fn) + rest
    extras = ""
    if wants_best_value(fn):
        extras += best_value_html(fn)
    if wants_audit_cta(fn):
        extras += AUDIT_CTA
    if extras:
        rest = insert_after_first_table(rest, extras)
    rel_nav = related_links_box(fn)
    rest += disclosure_note(fn, hero + rest + rel_nav)
    if fn != "index.html" and not (fn.endswith("-alternatives.html") or (fn.endswith("-pricing.html") and "-vs-" in fn) or fn in (SUPPORT, SLAND, "shopify-ai-email-sms-apps.html", "price-index.html")):
        _ewtxt = html.unescape(re.sub(r"<[^>]+>", " ", hero + rest + rel_nav))
        if re.search(r"Emailwish", re.sub(r"<script.*?</script>", " ", hero + rest + rel_nav, flags=re.S), re.I) and "Emailwish's team" not in _ewtxt and "Emailwish's team" not in _ewtxt.replace("&#x27;", "'"):
            rest += "<p class=muted><b>Disclosure:</b> Listing requested by Emailwish's team. Emailwish is not an affiliate.</p>"
        if re.search(r"\bSpur\b", re.sub(r"<script.*?<\/script>", " ", hero + rest + rel_nav, flags=re.S), re.I) and "Spur's team" not in _ewtxt:
            rest += "<p class=muted><b>Disclosure:</b> Listing requested by Spur's team. Spur is not an affiliate.</p>"
        if re.search(r"\bVosaire\b", re.sub(r"<script.*?<\/script>", " ", hero + rest + rel_nav, flags=re.S), re.I) and "Listing requested by Vosaire's team" not in _ewtxt:
            rest += "<p class=muted><b>Disclosure:</b> Listing requested by Vosaire's team. Vosaire is not an affiliate.</p>"
    if fn == "vosaire-pricing.html":
        _vt = html.unescape(re.sub(r"<[^>]+>", " ", hero + rest + rel_nav))
        _vd = []
        if re.search(r"\bGorgias\b", _vt):
            _vd.append("Gorgias is an affiliate partner of Stillprice.")
        if re.search(r"\bSearchanise\b", _vt):
            _vd.append("Searchanise is an affiliate partner of Stillprice.")
        if re.search(r"\bOmnisend\b", _vt):
            _vd.append("Omnisend is an affiliate partner of Stillprice.")
        _vf = [n for n in ("Merrows", "Aide", "Dori") if re.search(rf"\b{n}\b", _vt)]
        if _vf:
            _vd.append((", ".join(_vf[:-1]) + " and " + _vf[-1] if len(_vf) > 1 else _vf[0]) + " " + ("are listed at their founders' request." if len(_vf) > 1 else "is listed at its founder's request."))
        if _vd:
            rest += "<p class=muted><b>Disclosure:</b> " + " ".join(_vd) + "</p>"
    if rel_nav:
        rest = rest + rel_nav
    if fn != "index.html":
        hero = re.sub(r"<h1>(.*?): (.*?)</h1>", r"<h1>\1: <em>\2</em></h1>", hero, count=1)
        if "essay-hero-media" in hero:
            hero = f'<section class="hero essay-has-image">{hero}</section>' if hero else ""
        else:
            hero = f'<section class="hero"><div class="wrap">{hero}</div></section>' if hero else ""
    def _sec(m):
        t=re.sub(r"<[^>]+>","",m.group(2)).replace("&amp;","&")
        ws=[x.strip(":,.?") for x in t.split()]
        if len(ws)>5:
            ws=[x for x in ws if x!="&"][:3]
            while len(ws)>1 and ws[-1].lower() in ("the","a","of","and","to","for","vs","in","on","next","what","how"): ws.pop()
        w=" ".join(ws).upper().replace('"',"")
        return f'<h2{m.group(1)} data-sec="{e(w)}">{m.group(2)}</h2>'
    rest = re.sub(r"<h2([^>]*)>(.*?)</h2>", _sec, rest)
    _eb=lambda s: re.sub(r'(<p class=\W?eyebrow\W?[^>]*>)\(\s*(.*?)\s*\)(</p>)', r"\1\2\3", s)
    hero, rest = _eb(hero), _eb(rest)
    hero, rest = tag_links(hero), tag_links(rest)
    (O / fn).write_text(clean_links(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="google-site-verification" content="JHZv0niTmEJr6Eywzr3X6kB2OFSl9WHrn6igGEJn2Qw" />
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Stillprice"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{og}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="What Shopify AI apps really cost. Stillprice."><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{og}">
<meta name="theme-color" content="#E6E3DC"><link rel="icon" href="favicon.svg" type="image/svg+xml">
{FONTS}<link rel="stylesheet" href="style.css">{head}<script defer src="table-sizes.js"></script><script defer src="track.js"></script>{ANALYTICS}</head><body>
<header class="top"><div class="wrap"><a class="logo" href="index.html" aria-label="Stillprice home"><span>stillprice</span></a><nav class="main" aria-label="Main">{nav}</nav><a class="btn light sm" href="{'#newsletter' if news else 'index.html#newsletter'}">Subscribe</a></div></header>
{hero}<main class="wrap">{rest}</main>{_eb(NEWS) if news else ""}
<footer class="site"><div class="wrap"><div><a class="logo" href="index.html"><span>stillprice</span></a><p class="colophon">Stillprice is independent and not owned by Shopify or any app listed. Some links are affiliate links, and they never change a verdict. Prices are in USD, checked by hand on the date shown, and can change at any time. Always confirm on the vendor's site.</p></div>
<div class="links"><a href="gorgias-alternatives.html">Gorgias alternatives</a><a href="principles.html">Our principles</a><a href="price-moves.html">Price moves</a><a href="price-index.html">Price Index</a><a href="mcp.html">MCP server</a><a href="methodology.html">How we calculate</a><a href="disclosure.html">Affiliate disclosure</a><a href="privacy.html">Privacy</a><a href="terms.html">Terms</a><a href="changelog.html">Change log</a><a href="free-calculator.html">Free cost calculator</a><a href="https://stillprice.substack.com/subscribe">Weekly email signup</a><a href="advertise.html">Advertise / get listed</a><a href="verified-badge.html">Pricing Verified badge</a><a href="mailto:{S['contact']}?subject=Stillprice%20correction">Report a wrong price</a></div>
<div class="base"><span>Prices checked {hd(footer_checked or S['updated'])}</span><a href="#">Back to top ↑</a></div></div></footer></body></html>"""))

# Newsletter: Substack signup (stillprice.substack.com) inside the cream .news .embed card.
NEWS = """<section class="news" id="newsletter"><div class="wrap"><div><p class="eyebrow">( The Ledger )</p><h2>The Ledger, Mondays and Thursdays</h2>
<p>What AI apps really cost Shopify stores: the ledger on Mondays and an essay on Thursdays.</p><div class="perks"><span>Free</span><span>Mondays + Thursdays</span><span>Unsubscribe anytime</span></div></div>
<div class="embed" id="newsletter-embed"><p class="eyebrow" style="margin:0 0 14px">Free · Mondays and Thursdays</p><p style="margin:0 0 22px;font-size:16px">Price changes, new fees and the real monthly bill for Shopify AI apps. The ledger every Monday, the essay every Thursday.</p><p style="margin:0"><a class="btn light" href="https://stillprice.substack.com/subscribe">Subscribe on Substack <span class=arr>→</span></a><a class="btn ghost" href="https://stillprice.substack.com">Read past issues</a></p></div></div></section>"""

sizes_html = '<div class="sizes">' + "".join(f"<span><b>{s['label']}</b>: {s['conv']:,} support conversations/mo, {s['seats']} agent seat{'s' if s['seats']>1 else ''}</span>" for s in SIZES) + f"<span>AI resolves {int(RATE*100)}% of conversations</span></div>"
def flag(a): return f'<span class="tag free">Free option overlaps</span>' if a.get("free_alt") and a["model"] != "free" else ('<span class="tag free">Free</span>' if a["model"] == "free" else "")
def conf(a): return '<span class="tag">Prices confirmed</span>' if not a["unconfirmed"] else '<span class="tag warn">Partly confirmed</span>'

def size_controls():
    return ("<div class='size-compare' data-selected-size='medium'><div class='size-switch' role='group' aria-label='Store size'>"
            + "".join(f"<button type='button' data-size-select='{name.lower()}' aria-pressed='{str(name == 'Medium').lower()}'>{name}</button>" for name in ("Small", "Medium", "Large"))
            + "</div><p class='size-note'>Estimated monthly cost. Rows sorted by medium store.</p>")

def table(apps):
    rows = "".join(f"<tr><td><a href='{x['slug']}-pricing.html'><b>{e(x['name'])}</b></a><br><span class=muted>{e(x['type'])}</span><br>{flag(x)}</td><td>{e(x['ai_short'])}</td>"
                   + "".join(f"<td class=n data-size='{SIZES[k]['label'].split()[0].lower()}' data-l='{SIZES[k]['label'].split()[0]}'>{cell(o, colmax(apps, k), money(o))}<span class=muted style='font-weight:400'>{e(o['plan'])}</span></td>" for k, o in enumerate(x["est"])) + f"<td class='muted ck'>{x['checked']}</td></tr>" for x in apps)
    return (size_controls() + "<div class=tw><table class=cmp><thead><tr><th scope=col>App</th><th scope=col>How AI is billed</th>" + "".join(f"<th scope=col data-size='{s['label'].split()[0].lower()}'>{s['label']}<br><span style='font-weight:400'>{s['conv']:,} conv/mo</span></th>" for s in SIZES)
            + f"<th scope=col>Checked</th></tr></thead><tbody>{rows}</tbody></table></div></div>")

def sortkey(a):
    t = a["est"][1]["total"]; return (t is None, t if t is not None else 0)
ordered = sorted(A, key=sortkey)

def _join(xs): return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
VOSAIRE_TEAM_SECTION = "<h2 id='vosaire-helpdesk'>Vosaire as a helpdesk, and billing details from Vosaire's team</h2><p>According to Vosaire's team, Vosaire also works as a helpdesk. When a shopper asks for a person, the AI hands the chat to the store's team, who reply from a shared inbox or from a link in their email. A store can add up to 20 team members at no extra cost, and replies written by the team don't use AI replies.</p><ul><li>Vosaire charges no seat fees. Meta charges its own WhatsApp fees directly to the store; our estimates exclude those fees.</li><li>Order updates, back-in-stock messages and cart reminders don't use AI replies.</li><li>Unused AI replies don't carry over. The count resets on the 1st of each month.</li><li>Pro, with 15,000 AI replies, is Vosaire's largest Shopify plan today.</li></ul>"
def cost_sentence(nm, a, fmt, html=True, billing=True):  # shared "costs X a month for a small store..." line; never renders a missing price as if it were an amount
    E_ = e if html else (lambda t: t)
    labels = ["a small store", "a medium store", "a large store"]
    known = [(labels[i], o) for i, o in enumerate(a["est"]) if o["total"] is not None]
    missing = [labels[i] for i, o in enumerate(a["est"]) if o["total"] is None]
    if known:
        parts = [f"{fmt(o)} a month for {l}" if k == 0 else f"{fmt(o)} for {l}" for k, (l, o) in enumerate(known)]
        out = f"On our assumptions, {E_(nm)} costs {_join(parts)}."
        if missing: out += f" The price for {_join(missing)} is not public, so we do not estimate it."
        return out
    paid = [x["monthly"] for x in a.get("plans", []) if x.get("monthly")]
    out = f"We do not estimate a monthly bill for {E_(nm)}, because the bill for our sample stores is not public."
    if paid: out += f" Paid plans start at {m(min(paid))} a month."
    if billing and a.get("ai_short"): out += f" How it bills: {E_(a['ai_short'])}."
    return out
def _lc(t): return t[0].lower() + t[1:] if t.startswith(("On our", "We do not")) else t
COMPS = [("gorgias", "tidio"), ("gorgias", "intercom-fin"), ("zendesk", "gorgias"), ("intercom-fin", "zendesk"), ("tidio", "shopify-inbox"), ("gorgias", "richpanel"), ("gorgias", "reamaze"), ("gorgias", "freshdesk"), ("richpanel", "reamaze"), ("gorgias", "chatty"), ("gorgias", "zipchat"), ("gorgias", "aide"), ("gorgias", "merrows"), ("gorgias", "dori"), ("gorgias", "spur"), ("gorgias", "vosaire"), ("tidio", "chatty"), ("tidio", "reamaze"), ("zendesk", "freshdesk"),
         ("gorgias", "shopify-inbox"), ("gorgias", "hubspot-service-hub"), ("tidio", "intercom-fin"), ("tidio", "zipchat"), ("zendesk", "hubspot-service-hub"), ("zendesk", "richpanel")]
ALTS = ["gorgias", "tidio", "zendesk", "intercom-fin"]
def vs_btns(*apps):  # official pricing links stay clean; affiliate is a separate labelled rel=sponsored button
    return "<p>" + "".join(f"<a class=btn href='{e(a['pricing_url'])}' rel='nofollow noopener' target='_blank'>{e(a['_n'])} official pricing</a>" + (f"<a class='btn alt' href='{e(a['affiliate_url'])}' rel='sponsored noopener' target='_blank'>Try {e(a['_n'])} (affiliate link)</a>" if a.get("affiliate_url") else "") for a in apps) + "</p>"
def cslug(x, y): return f"{x}-vs-{y}-pricing.html"
def short(a): return a["name"].split(" (")[0]

# ---- search category helpers
def sfmt(k, v): return m(v) if k == "revenue" else f"{v:,}"
ssizes_html = '<div class="sizes">' + "".join(f"<span><b>{s['label']}</b>: {s['products']:,} products, {s['orders']:,} orders/mo, {m(s['revenue'])} revenue/mo, {s['sessions']:,} sessions/mo, {s['requests']:,} search requests/mo</span>" for s in SSIZES) + "</div>"
def sflag(a): return '<span class="tag free">Free</span>' if a["model"] == "free" else '<span class="tag free">Free option overlaps</span>'
def sconf(a): return '<span class="tag">Prices confirmed</span>' if not a["unconfirmed"] else ('<span class="tag warn">Quote only</span>' if all(o["total"] is None for o in a["est"]) else '<span class="tag warn">Partly confirmed</span>')
def smoney(o): return "Not public / check site" if o["total"] is None else m(o["total"])
def ssort(a):
    t = a["est"][1]["total"]; return (t is None, t if t is not None else 0, a["est"][0]["total"] is None)
sordered = sorted(SA, key=ssort)
def stable(apps):
    rows = "".join(f"<tr><td><a href='{x['slug']}-pricing.html'><b>{e(x['name'])}</b></a><br><span class=muted>{e(x['type'])}</span><br>{sflag(x)}</td><td>{e(x['ai_short'])}<br><span class=muted>Billed on: {e(x['unit'])}</span></td>"
                   + "".join(f"<td class=n data-size='{SSIZES[k]['label'].split()[0].lower()}' data-l='{SSIZES[k]['label'].split()[0]}'>{cell(o, colmax(apps, k), smoney(o))}<span class=muted style='font-weight:400'>{e(o['plan'])}</span></td>" for k, o in enumerate(x["est"])) + f"<td class='muted ck'>{x['checked']}</td></tr>" for x in apps)
    return (size_controls() + "<div class=tw><table class=cmp><thead><tr><th scope=col>App</th><th scope=col>How it's billed</th>" + "".join(f"<th scope=col data-size='{s['label'].split()[0].lower()}'>{s['label']}<br><span style='font-weight:400'>{s['products']:,} products · {s['orders']:,} orders</span></th>" for s in SSIZES)
            + f"<th scope=col>Checked</th></tr></thead><tbody>{rows}</tbody></table></div></div>")
SCOMPS = [("searchanise", "boost-ai-search"), ("rebuy", "limespot"), ("doofinder", "algolia"), ("doofinder", "searchanise"), ("searchanise", "fast-simon"), ("searchanise", "shopify-search-discovery"), ("rebuy", "wiser"), ("searchanise", "algolia"), ("searchanise", "rebuy"), ("limespot", "wiser"),
          ("searchanise", "klevu"), ("algolia", "boost-ai-search"), ("fast-simon", "boost-ai-search"), ("doofinder", "fast-simon"), ("rebuy", "nosto"), ("limespot", "nosto")]
SALTS = ["searchanise", "klevu", "boost-ai-search", "rebuy", "limespot", "nosto"]
def sshort(a): return {"shopify-search-discovery": "Shopify Search & Discovery", "searchanise": "Searchanise", "boost-ai-search": "Boost", "fast-simon": "Fast Simon", "wiser": "Wiser", "limespot": "LimeSpot", "rebuy": "Rebuy", "klevu": "Klevu", "nosto": "Nosto"}.get(a["slug"], a["name"])

# ---- Price-alert capture + click tagging (assets/track.js reads these data attributes; POSTs go to site/api/price-alert.js)
AFFILIATES = {a["affiliate_url"]: a["slug"] for a in list(A) + list(SA) if a.get("affiliate_url")}
_OMNI = json.load(open(R / "data/emailsms_apps.json"))["omnisend"]
if _OMNI.get("affiliate_url"): AFFILIATES[_OMNI["affiliate_url"]] = "omnisend"  # Omnisend (Impact), approved 22 Dec 2026
_OFFICIAL = {}
for _a in list(A) + list(SA):
    for _k in ("pricing_url", "site_url", "shopify_url"):
        if _a.get(_k): _OFFICIAL.setdefault(_a[_k], _a["slug"])
_OFFICIAL.setdefault("https://apps.shopify.com/emailmarketing_emailwish_abandonedcart_popup_chat_reviews", "emailwish")
_OFFICIAL.setdefault("https://emailwish.com/pricing/", "emailwish")
_EMAIL_SMS_NAMES = {"klaviyo": "Klaviyo", "omnisend": "Omnisend", "postscript": "Postscript", "emailwish": "Emailwish"}
def alert_app_name(slug):
    if slug in SBY: return sshort(SBY[slug])
    if slug in BY: return short(BY[slug])
    return _EMAIL_SMS_NAMES.get(slug)
CALC_PAGES = {"free-calculator.html", "klaviyo-cost-calculator.html"}
CATEGORY_PAGES = {"shopify-ai-support-apps.html", "shopify-ai-search-apps.html", "shopify-ai-email-sms-apps.html", "price-moves.html", "shopify-sms-marketing-cost-per-text.html"}
def alert_kind(fn):
    """(app slug for the signup, line shown, scope) or None when the page gets no capture box."""
    if fn in CALC_PAGES: return fn[:-5], "Get emailed when these prices change.", "calculator"
    if fn in CATEGORY_PAGES: return fn[:-5], "Get emailed when these prices change.", "category"
    if fn.endswith("-alternatives.html") or (fn.endswith("-pricing.html") and "-vs-" in fn):
        return fn[:-5], "Get emailed when these prices change.", "comparison"
    if fn.endswith("-pricing.html"):
        slug = fn[:-len("-pricing.html")]
        name = alert_app_name(slug)
        assert name, f"no app name for price-alert box on {fn}"
        return slug, f"Get emailed the day {name} changes pricing.", "app"
    return None
def alert_box(fn):
    k = alert_kind(fn)
    if not k: return ""
    slug, line, scope = k
    path = "/" + fn[:-5]
    return (f"<form class='alert-bar' data-price-alert data-track-event='price_alert_signup' data-track-app='{e(slug)}' data-track-scope='{scope}' action='/api/price-alert' method='post' novalidate>"
            f"<label for=pa-email>{e(line)}</label>"
            f"<input id=pa-email name=email type=email required placeholder='you@store.com' autocomplete=email aria-label='Email address'>"
            f"<input type=hidden name=app value='{e(slug)}'><input type=hidden name=page value='{e(path)}'><input type=hidden name=scope value='{scope}'>"
            f"<input class=pa-hp type=text name=website tabindex=-1 autocomplete=off aria-hidden=true>"
            f"<button class='btn light sm' type=submit>Notify me</button><span class=pa-msg role=status aria-live=polite></span></form>")
_ANCHOR = re.compile(r"<a ([^>]*?)href=(['\"])(https?://[^'\"]+)\2([^>]*)>")
def tag_links(h):
    """Add partner_click data attributes to affiliate links (sponsored) and to the vendor buttons (official / Shopify listing)."""
    def sub(mm):
        pre, q, url, post = mm.groups()
        attrs = pre + " " + post
        if "data-track-event" in attrs: return mm.group(0)
        host = (re.match(r"https?://([^/:?#]+)", url).group(1)).lower()
        if url in AFFILIATES: ty, app = "affiliate", AFFILIATES[url]
        elif "sponsored" in attrs: ty, app = "affiliate", host
        elif re.search(r"\bbtn\b", attrs) and "nofollow" in attrs and not host.endswith("stillprice.com") and "substack.com" not in host:
            ty = "shopify_listing" if host == "apps.shopify.com" else "official"
            app = _OFFICIAL.get(url) or host
        else: return mm.group(0)
        return f"<a {pre}href={q}{url}{q}{post} data-track-event='partner_click' data-track-link='{ty}' data-track-app='{e(app)}'>"
    return _ANCHOR.sub(sub, h)
AFF_NOTE = ("<p class=muted>Our affiliate link opens {nm}'s own site, so a sign-up there is credited to us. Installing straight from the Shopify App Store may not be. "
            "The price is the same either way and the <a href='disclosure.html'>affiliate disclosure</a> applies.</p>")

def vendor_badge_box(slug, name, fn):
    page_url = curl(fn)
    dark_src = S["base_url"] + "/badges/pricing-verified.svg"
    light_src = S["base_url"] + "/badges/pricing-verified-light.svg"
    dark_snip = f'<a href="{page_url}" target="_blank" rel="noopener"><img src="{dark_src}" alt="Pricing Verified by Stillprice" width="240" height="56"></a>'
    light_snip = f'<a href="{page_url}" target="_blank" rel="noopener"><img src="{light_src}" alt="Pricing Verified by Stillprice" width="240" height="56"></a>'
    return (
        f"<details class='badge-embed' data-badge-app='{e(slug)}'>"
        f"<summary>For vendors: Embed the Pricing Verified by Stillprice badge for {e(name)}</summary>"
        f"<div class='badge-embed-body'>"
        f"<p class=muted>Show merchants that {e(name)}'s published Shopify pricing is independently audited on Stillprice. Free for every listed app — no sponsorship or affiliate relationship required.</p>"
        f"<div class='badge-previews'>"
        f"<div class='badge-preview-tile'><span>Dark badge</span><a href='{e(page_url)}'><img src='/badges/pricing-verified.svg' alt='Pricing Verified by Stillprice' width='240' height='56' loading='lazy'></a></div>"
        f"<div class='badge-preview-tile light-surface'><span>Light badge</span><a href='{e(page_url)}'><img src='/badges/pricing-verified-light.svg' alt='Pricing Verified by Stillprice' width='240' height='56' loading='lazy'></a></div>"
        f"</div>"
        f"<pre class='badge-code-wrap'><code class='badge-code'>{e(dark_snip)}</code></pre>"
        f"<div class='badge-actions'>"
        f"<button type='button' class='btn sm' data-track-event='badge_copy' data-track-app='{e(slug)}' data-track-variant='dark' data-copy-code='{e(dark_snip)}'>Copy dark badge HTML</button>"
        f"<button type='button' class='btn alt sm' data-track-event='badge_copy' data-track-app='{e(slug)}' data-track-variant='light' data-copy-code='{e(light_snip)}'>Copy light badge HTML</button>"
        f"<span class='badge-msg' role='status' aria-live='polite'></span>"
        f"</div>"
        f"<p class=muted style='margin-top:12px'>Links directly to {e(page_url)}. Want a labelled vendor note or Founding Verified Sponsor placement? See the <a href='verified-badge.html'>Pricing Verified badge page</a> or <a href='advertise.html'>Advertise &amp; vendor tools</a>.</p>"
        f"</div></details>"
    )


# ---- Lowest published bill for your volume (data-backed; affiliate links only for the honest pick)
SEARCH_FILTER_SLUGS = {"shopify-search-discovery", "searchanise", "boost-ai-search", "fast-simon", "doofinder", "algolia", "klevu"}
SEARCH_REC_SLUGS = {"wiser", "limespot", "rebuy", "nosto"}
BV_DISCLOSE = ("<p class=muted>We earn a commission if you sign up through a link labelled "
               '"affiliate link", at no extra cost to you. Affiliate status never changes a verdict. '
               "Read the <a href='disclosure.html'>affiliate disclosure</a>.</p>")

def _bv_name(a):
    slug = a.get("slug", "")
    if slug in SBY:
        return sshort(a)
    if slug in BY:
        return short(a)
    return a["name"]

def _bv_cheapest(apps, idx):
    cands = [a for a in apps if a.get("est") and a["est"][idx]["total"] is not None]
    if not cands:
        return None
    return min(cands, key=lambda a: (a["est"][idx]["total"], a["name"]))

def _bv_buttons(winners, aff_slugs):
    seen, parts, used_aff = set(), [], False
    for a in winners:
        if not a or a.get("slug") in seen:
            continue
        seen.add(a["slug"])
        nm = _bv_name(a)
        parts.append(f"<a class=btn href='{a['slug']}-pricing.html'>See {e(nm)} on Stillprice</a>")
        official = a.get("pricing_url") or a.get("site_url")
        if official:
            parts.append(f"<a class='btn alt' href='{e(official)}' rel='nofollow noopener' target='_blank'>{e(nm)} official pricing</a>")
        if a["slug"] in aff_slugs and a.get("affiliate_url"):
            parts.append(f"<a class='btn alt' href='{e(a['affiliate_url'])}' rel='sponsored noopener' target='_blank'>Try {e(nm)} (affiliate link)</a>")
            used_aff = True
    if not parts:
        return "", False
    return "<p>" + "".join(parts) + "</p>", used_aff

def _bv_box(paragraphs, winners, aff_slugs, extra=""):
    body = "".join(f"<p>{p}</p>" for p in paragraphs if p) + extra
    btns, used_aff = _bv_buttons(winners, aff_slugs)
    if used_aff:
        body += BV_DISCLOSE
    return f"<div class='box best-value'><h2>Lowest published bill for your volume</h2>{body}{btns}</div>"

def _bv_support_category():
    free = next((a for a in A if a["model"] == "free"), None)
    paid = [a for a in A if a["model"] != "free"]
    winners = [free] if free else []
    parts = []
    if free and all(o["total"] == 0 for o in free["est"]):
        parts.append(f"{e(_bv_name(free))} is free at every size we track.")
    paid_bits = []
    for i, s in enumerate(SIZES):
        w = _bv_cheapest(paid, i)
        if not w:
            paid_bits.append((None, f"we do not have a published paid bill for a {s['label'].lower()}"))
            continue
        winners.append(w)
        paid_bits.append((w["slug"], f"{e(_bv_name(w))} is the lowest at {e(money(w['est'][i]))} a month for a {s['label'].lower()} ({s['conv']:,} conversations)"))
    if paid_bits:
        slugs = {s for s, _ in paid_bits if s}
        if len(slugs) == 1 and all(s for s, _ in paid_bits):
            w = next(a for a in winners if a and a["slug"] in slugs)
            sizes_txt = ", ".join(
                f"{e(money(w['est'][i]))} a month for a {s['label'].lower()} ({s['conv']:,} conversations)"
                for i, s in enumerate(SIZES)
            )
            # Oxford comma: a, b and c
            if sizes_txt.count(", ") >= 1:
                head, tail = sizes_txt.rsplit(", ", 1)
                sizes_txt = f"{head} and {tail}"
            parts.append(f"Among paid support apps with a published bill, {e(_bv_name(w))} is the lowest: {sizes_txt}.")
        else:
            parts.append("Among paid support apps with a published bill, " + "; ".join(txt for _, txt in paid_bits) + ".")
    parts.append("Chat-only tools and full helpdesks are not always a like-for-like swap. Apps with no published sample-store bill are left out of the ranking.")
    return _bv_box(parts, winners, aff_slugs=set())

def _bv_search_split(apps=None, include_free=True):
    apps = list(apps or SA)
    filt = [a for a in apps if a["slug"] in SEARCH_FILTER_SLUGS]
    rec = [a for a in apps if a["slug"] in SEARCH_REC_SLUGS]
    free = next((a for a in filt if a["model"] == "free"), None)
    winners, aff, parts = [], set(), []
    if include_free and free and all(o["total"] == 0 for o in free["est"]):
        parts.append(f"{e(_bv_name(free))} is free at every size we track.")
        winners.append(free)
    def _paid_sentence(group, job):
        bits = []
        local = []
        for i, s in enumerate(SSIZES):
            w = _bv_cheapest([a for a in group if a["model"] != "free"], i)
            if not w:
                continue
            local.append(w)
            bits.append(f"{e(_bv_name(w))} is the lowest for a {s['label'].lower()}, at {e(smoney(w['est'][i]))} a month")
            if w.get("affiliate_url"):
                # Honest pick only when it beat, or was the only, published paid bill at that size
                aff.add(w["slug"])
        if not bits:
            return None, []
        sentence = f"Among paid {job} with a published bill, " + ". ".join(bits) + "."
        return sentence, local
    s1, w1 = _paid_sentence(filt, "search and filter apps")
    if s1:
        if any(a["slug"] == "algolia" for a in w1):
            s1 += " Algolia's figure is pay-as-you-go search requests on Grow Plus and leaves out recommendation requests, developer time and connectors."
        parts.append(s1)
        winners.extend(w1)
    s2, w2 = _paid_sentence(rec, "recommendation and upsell apps")
    if s2:
        parts.append(s2)
        winners.extend(w2)
    if not parts:
        return ""
    if filt and rec:
        parts.append("Search and filter apps are not always a like-for-like swap with recommendation tools. Apps with no published sample-store bill are left out of the ranking.")
    else:
        parts.append("Apps with no published sample-store bill are left out of the ranking.")
    return _bv_box(parts, winners, aff)


def _bv_cmp_line(winner, other, tw, to, lab, idx, sizes):
    # For Algolia vs Doofinder at large volume, the published gap is narrow and
    # Algolia's figure leaves costs out, so we do not use a bare "is lower".
    slugs = {winner.get("slug"), other.get("slug")}
    last = idx == len(sizes) - 1
    if slugs == {"algolia", "doofinder"} and last:
        return (f"For a {lab}, {e(_bv_name(winner))} is lower on published prices "
                f"({e(m(tw))} vs {e(m(to))}), before the costs listed in the caveat.")
    return f"{e(_bv_name(winner))} is lower for a {lab} ({e(m(tw))} vs {e(m(to))})."

def _bv_vs(a, b, sizes, unit_note=""):
    lines, winners, aff = [], [], set()
    comparable = 0
    for i, s in enumerate(sizes):
        ta = a["est"][i]["total"]
        tb = b["est"][i]["total"]
        lab = s["label"].lower()
        if ta is None and tb is None:
            lines.append(f"We do not have a published bill for either app for a {lab}.")
        elif ta is None:
            lines.append(f"{e(_bv_name(b))} is the only published bill for a {lab}, at {e(m(tb))} a month.")
            winners.append(b)
        elif tb is None:
            lines.append(f"{e(_bv_name(a))} is the only published bill for a {lab}, at {e(m(ta))} a month.")
            winners.append(a)
        elif ta < tb:
            comparable += 1
            lines.append(_bv_cmp_line(a, b, ta, tb, lab, i, sizes))
            winners.append(a)
            if a.get("affiliate_url"):
                aff.add(a["slug"])
        elif tb < ta:
            comparable += 1
            lines.append(_bv_cmp_line(b, a, tb, ta, lab, i, sizes))
            winners.append(b)
            if b.get("affiliate_url"):
                aff.add(b["slug"])
        else:
            comparable += 1
            lines.append(f"Both come to {e(m(ta))} a month for a {lab}.")
    if not winners and not any("both come" in x.lower() for x in lines):
        return ""
    intro = "On our published bills, " + " ".join(lines)
    if unit_note:
        intro += " " + unit_note
    return _bv_box([intro], winners, aff)

def _bv_lookup(slug):
    if slug in BY:
        return BY[slug]
    if slug in SBY:
        return SBY[slug]
    return None

def _bv_parse_vs(fn):
    if not fn.endswith("-pricing.html") or "-vs-" not in fn:
        return None
    core = fn[: -len("-pricing.html")]
    a, b = core.split("-vs-", 1)
    return a, b

def _bv_email_apps():
    if "KL" not in globals() or "OL" not in globals():
        return None
    def pack(slug, name, totals, official, affiliate=None):
        return dict(slug=slug, name=name, pricing_url=official, affiliate_url=affiliate,
                    est=[{"total": t} for t in totals])
    kl = pack("klaviyo", "Klaviyo", [x["total"] for x in KL], "https://www.klaviyo.com/pricing")
    om = pack("omnisend", "Omnisend", [x["total"] for x in OL], "https://www.omnisend.com/pricing", OM.get("affiliate_url"))
    ps = pack("postscript", "Postscript", [x["Starter"]["total"] for x in PL], "https://postscript.io/pricing")
    om_sms = pack("omnisend", "Omnisend", [x["sms"] for x in OL], "https://www.omnisend.com/pricing", OM.get("affiliate_url"))
    return kl, om, ps, om_sms

def _bv_email_category():
    packed = _bv_email_apps()
    if not packed:
        return ""
    kl, om, ps, _ = packed
    sizes = [{"label": s["label"] + " store"} for s in ES_]
    bits = []
    winners = []
    for i, s in enumerate(sizes):
        # Like for like: Klaviyo Email+SMS vs Omnisend Pro+SMS. Postscript is SMS only.
        if om["est"][i]["total"] < kl["est"][i]["total"]:
            w, oth = om, kl
        else:
            w, oth = kl, om
        winners.append(w)
        bits.append(f"{e(_bv_name(w))} is lower than {e(_bv_name(oth))} for a {s['label'].lower()} ({e(m(w['est'][i]['total']))} vs {e(m(oth['est'][i]['total']))})")
    if len({w["slug"] for w in winners}) == 1:
        w = winners[0]
        oth = kl if w["slug"] == "omnisend" else om
        sizes_txt = ", ".join(
            f"{e(m(w['est'][i]['total']))} vs {e(m(oth['est'][i]['total']))} for a {s['label'].lower()}"
            for i, s in enumerate(sizes)
        )
        if sizes_txt.count(", ") >= 1:
            head, tail = sizes_txt.rsplit(", ", 1)
            sizes_txt = f"{head} and {tail}"
        para = (f"Among email and SMS apps we can compare like for like, {e(_bv_name(w))} is lower than {e(_bv_name(oth))} at every size we track: "
                + sizes_txt + ". Postscript is priced as SMS only, so it is not in that email and SMS total.")
    else:
        para = ("Among email and SMS apps we can compare like for like, " + "; ".join(bits)
                + ". Postscript is priced as SMS only, so it is not in that email and SMS total.")
    return _bv_box([para], winners, aff_slugs={w["slug"] for w in winners if w.get("affiliate_url")})

def best_value_html(fn):
    vs = _bv_parse_vs(fn)
    if vs:
        a, b = vs
        left, right = _bv_lookup(a), _bv_lookup(b)
        if left and right:
            sizes = SIZES if left["slug"] in BY else SSIZES
            note = ""
            if left["slug"] == "algolia" or right["slug"] == "algolia":
                note = "Algolia's figure is pay-as-you-go search requests on Grow Plus and leaves out recommendation requests, developer time and connectors."
            return _bv_vs(left, right, sizes, note)
        packed = _bv_email_apps()
        if packed:
            kl, om, ps, om_sms = packed
            if {a, b} == {"klaviyo", "emailwish"}:
                ke = dict(kl, est=[{"total": x["email"]} for x in KL])
                ew = dict(slug="emailwish", name="Emailwish", pricing_url=EW_SHOPIFY, affiliate_url=None, est=[{"total": x["total"]} for x in EWL])
                return _bv_vs(ke if a == "klaviyo" else ew, ew if a == "klaviyo" else ke, [{"label": s["label"] + " store"} for s in ES_],
                              f"Email only. Emailwish is priced on its Shopify App Store email allowances. If the contact limits on Emailwish's own pricing page apply, the large-store Emailwish bill is {em(EWC[2]['total'])}.")
            email = {"klaviyo": kl, "omnisend": om, "postscript": ps}
            if a in email and b in email:
                if {a, b} == {"omnisend", "postscript"}:
                    # SMS line only, as on the vs page
                    return _bv_vs(om_sms, ps, [{"label": s["label"] + " store"} for s in ES_],
                                  "This is the SMS line only. Omnisend also needs its Pro plan to send SMS. Postscript is priced as SMS only.")
                if {a, b} == {"klaviyo", "postscript"}:
                    sizes = [{"label": s["label"] + " store"} for s in ES_]
                    bits = []
                    for i, s in enumerate(sizes):
                        bits.append(f"{e(m(ps['est'][i]['total']))} vs {e(m(kl['est'][i]['total']))} for a {s['label'].lower()}")
                    sizes_txt = ", ".join(bits)
                    if sizes_txt.count(", ") >= 1:
                        head, tail = sizes_txt.rsplit(", ", 1)
                        sizes_txt = f"{head} and {tail}"
                    para = (f"Postscript's published bill is lower at each size we track: {sizes_txt}. "
                            "These totals are not like-for-like, because Klaviyo includes email plus US SMS "
                            "and Postscript is priced as SMS only.")
                    return _bv_box([para], [ps, kl], aff_slugs=set())
                return _bv_vs(email[a], email[b], [{"label": s["label"] + " store"} for s in ES_])
        return ""
    if fn == SUPPORT or (fn.endswith("-alternatives.html") and fn[:-len("-alternatives.html")] in BY):
        return _bv_support_category()
    if fn == SLAND or (fn.endswith("-alternatives.html") and fn[:-len("-alternatives.html")] in SBY):
        return _bv_search_split()
    if fn == "shopify-ai-email-sms-apps.html" or fn in ("klaviyo-pricing.html", "omnisend-pricing.html", "postscript-pricing.html", "emailwish-pricing.html", "klaviyo-alternatives.html", "omnisend-alternatives.html", "postscript-alternatives.html"):
        return _bv_email_category()
    if fn.endswith("-pricing.html"):
        slug = fn[: -len("-pricing.html")]
        if slug in BY:
            return _bv_support_category()
        if slug in SBY:
            # Show the job this app belongs to, plus the free official option when it is search.
            if slug in SEARCH_REC_SLUGS:
                rec = [a for a in SA if a["slug"] in SEARCH_REC_SLUGS]
                return _bv_search_split(rec, include_free=False)
            return _bv_search_split([a for a in SA if a["slug"] in SEARCH_FILTER_SLUGS])
    return ""
scomp_links = "".join(f"<li><a href='{cslug(x,y)}'>{e(sshort(SBY[x]))} vs {e(sshort(SBY[y]))} pricing</a></li>" for x, y in SCOMPS) + "".join(f"<li><a href='{x}-alternatives.html'>{e(sshort(SBY[x]))} alternatives by real cost</a></li>" for x in SALTS)
cats_html = (f"<div class='grid cats'><a class=card href='{SUPPORT}'><span class=idx>01 · Category</span><span class=go>→</span><b>AI customer support apps</b><p class=muted>{len(A)} helpdesks and AI agents (Gorgias, Tidio, Intercom Fin, Zendesk…) priced by conversations and AI resolutions.</p></a>"
             f"<a class=card href='{SLAND}'><span class=idx>02 · Category</span><span class=go>→</span><b>AI search & recommendation apps</b><p class=muted>{len(SA)} search, filter and recommendation apps (Searchanise, Boost, Doofinder, Rebuy, LimeSpot…) priced by products, orders, revenue or searches.</p></a><a class=card href='shopify-ai-email-sms-apps.html'><span class=idx>03 · Category</span><span class=go>→</span><b>AI email & SMS apps</b><p class=muted>4 email and SMS apps (Klaviyo, Omnisend, Postscript, Emailwish) priced by contacts, emails and texts sent.</p></a></div>")

# ---- essays (data/essays.json); the homepage features the newest published one
ESS = json.load(open(R / "data/essays.json")); ES = sorted(ESS["essays"], key=lambda x: x["iso"], reverse=True); FE = ES[0]
def efn(x): return f"essays-{x['slug']}.html"
featured_html = (f"<div class=box style='margin-top:0'><p class=eyebrow>( Essay · {e(FE['date'])} )</p><h2 style='margin-top:0'><a href='{efn(FE)}'>{e(FE['title'])}</a></h2>"
  f"<p class=lead style='margin:.4em 0'>{e(FE['thesis'])}</p><p class=muted>{e(FE['dek'])}</p>"
  f"<p style='margin:0'><a class='btn' href='{efn(FE)}'>Read the essay <span class=arr>→</span></a> <a href='essays.html'>All essays</a></p></div>")
# ---- home
HL = sorted([a for a in A if a["est"][1]["total"] is not None], key=sortkey)[:7]
_hmx = max(x["est"][1]["total"] for x in HL) or 1
hero_ledger = (f"<aside class=ledger aria-label='Cheapest seven support apps by medium-store cost'><header><span>{SIZES[1]['label']} · {SIZES[1]['conv']:,} conversations/mo</span><span>Est. / mo</span></header><ol>"
  + "".join(f"<li><span>{i+1:02d}</span>{e(short(x))}<b>{money(x['est'][1])}</b><i style='--w:{max(2, round(x['est'][1]['total'] / _hmx * 100))}%'></i></li>" for i, x in enumerate(HL))
  + f"</ol><footer>AI resolves {int(RATE*100)}% of conversations. <a href='{SUPPORT}'>See all {len(A)} support apps →</a><br>Listing requested by Spur's team. Spur is not an affiliate.<br>Listing requested by Vosaire's team. Vosaire is not an affiliate.</footer></aside>")
comp_links = "".join(f"<li><a href='{cslug(x,y)}'>{e(short(BY[x]))} vs {e(short(BY[y]))} pricing</a></li>" for x, y in COMPS)
page("index.html", "Stillprice: Real Monthly Cost of Shopify AI Apps (2026)",
 f"Real monthly cost of {len(A)} AI support apps (Gorgias, Tidio, Intercom Fin, Zendesk…), {len(SA)} search & recommendation apps (Searchanise, Boost, Doofinder, Rebuy…) and 4 email & SMS apps (Klaviyo, Omnisend, Postscript, Emailwish) for Shopify at three store sizes, with the math and dated sources.",
 f"<section class='hero home'><div class=wrap><div><p class=eyebrow>( Shopify AI app pricing · checked {S['updated']} )</p><h1>What Shopify AI apps <em>really cost</em></h1><p class=lead>AI apps bill per resolution, per conversation, per search, per order or by your revenue, so the sticker price rarely matches the invoice. We read every official pricing page by hand and show the estimated monthly bill at three store sizes, with the math.</p>"
 f"<p style='margin:0'><a class='btn light' href='{SUPPORT}'>Compare support apps <span class=arr>→</span></a><a class='btn ghost' href='{SLAND}'>Search & recommendation apps</a></p><p class=hero-sub><a href='https://stillprice.substack.com/subscribe'>The Ledger, Mondays and Thursdays. Subscribe on Substack <span class=arr>→</span></a></p></div>{hero_ledger}</div>"
 f"<div class=wrap><div class=stats><div><b>{len(A)+len(SA)+len([k for k in json.load(open(R / 'data/emailsms_apps.json')) if k != 'category'])}</b><span>Apps tracked</span></div><div><b>3</b><span>Categories</span></div><div><b>3</b><span>Store sizes</span></div><div><b>{S['updated']}</b><span>Last checked</span></div></div></div>"
 f"<div class=ticker><div class=wrap><span>Official pricing pages only</span><span>Read by hand</span><span>Every price dated</span><span>Math shown</span><span>Not public = we don't guess</span></div></div></section>{HERO_END}{featured_html}{cats_html}"
 f"<p class=muted>New: the <a href='price-index.html'>December 2026 Shopify App Price Index</a>, what all {len(A)+len(SA)+4} tracked apps really cost at three store sizes.</p>{NEWS}",
 head=ld({"@context": "https://schema.org", "@type": "WebSite", "name": "Stillprice", "url": S["base_url"] + "/"}))


def _support_scale_html():
    rows = []
    for a in ordered:
        t0, t1, t2 = a["est"][0]["total"], a["est"][1]["total"], a["est"][2]["total"]
        if t0 is None or t2 is None:
            continue
        jump = f"{t2 / t0:.1f}×" if t0 > 0 else "Free"
        rows.append(f"<tr><td><a href='{a['slug']}-pricing.html'><b>{e(short(a))}</b></a></td><td>{e(a['type'])}</td><td class=n>{m(t0)}</td><td class=n>{m(t1) if t1 is not None else 'Not public'}</td><td class=n>{m(t2)}</td><td class=n>{jump}</td></tr>")
    return (
        "<h2>How support costs scale from 200 to 4,000 conversations</h2>"
        "<p class=muted>Volume grows 20× between our small store (200 conversations, 1 seat) and large store (4,000 conversations, 5 seats). Here is how each app with published pricing at both ends actually scales:</p>"
        "<div class=tw><table class=plans><thead><tr><th>App</th><th>Category</th><th>Small (200/mo)</th><th>Medium (1,000/mo)</th><th>Large (4,000/mo)</th><th>20× volume jump</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )

# ---- support category landing
page(SUPPORT, "Shopify AI Support Apps: Real Monthly Cost Compared (2026) | Stillprice",
 f"Compare {len(A)} Shopify AI support apps at three store sizes, with estimated monthly costs, dated sources and the math.",
 f"<h1>What Shopify AI support apps <em>really cost</em></h1><p class=lead>Compare the monthly bill for the same store, using official pricing and the assumptions below.</p>{HERO_END}"
 f"{sizes_html}<p class=muted>Prices checked {hd(S['updated'])}. Monthly billing unless noted. Sorted by medium-store cost. Click an app to see the full plan list and math.</p>{table(ordered)}"
 f"<div class=callout><b>The free option first.</b> <a href='shopify-inbox-pricing.html'>Shopify Inbox</a> is free and now includes an AI agent trained on your catalog and policies. If you only need storefront chat, start there. Paid apps make sense when you need email/social ticketing, order actions, or higher automation.</div>"
 + _support_scale_html() +
 f"<h2>Support pricing comparisons</h2><ul>{comp_links}" + "".join(f"<li><a href='{x}-alternatives.html'>{e(short(BY[x]))} alternatives by real cost</a></li>" for x in ALTS) + "</ul>"
 + (vs_btns({**BY["gorgias"], "_n": "Gorgias"}) + "<p class=muted>Gorgias is an affiliate app for us. Official pricing links go straight to the vendor. The labelled affiliate link is separate, and affiliate status never changes a verdict or the sort order.</p>" if BY["gorgias"].get("affiliate_url") else "") +
 f"<h2>Why the support bill surprises people</h2><div class=grid><div class=card><b>Per-resolution billing</b><p class=muted>Zendesk, Intercom Fin, HubSpot and Re:amaze charge for each conversation the AI closes. Better automation means a bigger AI line on the bill.</p></div><div class=card><b>Per-interaction billing</b><p class=muted>Gorgias plans come with a block of automated interactions. Each one past the block costs $1.50.</p></div><div class=card><b>Per-conversation or per-reply billing</b><p class=muted>Tidio Lyro, Richpanel, Freshdesk and Zipchat count conversations (or messages) the AI touches, resolved or not. Chatty plans include an AI conversation allowance, and each extra AI conversation costs $0.40, up to a spending limit you can set. Merrows bills in credits, charged only when the AI resolves a conversation or hands it to a person.</p></div><div class=card><b>Seats still matter</b><p class=muted>Intercom, Zendesk, HubSpot, Re:amaze, Freshdesk and Richpanel also charge per human agent seat, and HubSpot Professional adds a one-time onboarding fee.</p></div></div>"
 f"{NEWS}",
 head=ld(itemlist("Shopify AI customer support apps", ordered, lambda a: f"{a['slug']}-pricing.html"), crumbs(("Stillprice", "index.html"), ("Support apps", SUPPORT))))

# ---- app pages
def plans_table(a):
    def _ann(p):
        if p["annual"] is not None: return m(p["annual"])
        if p.get("monthly") is not None and "monthly billing only" in (p.get("includes") or "").lower(): return "Monthly only"
        return "n/a"
    rows = "".join(f"<tr><td><b>{e(p['name'])}</b></td><td class=n data-l='Monthly'>{m(p['monthly']) if p['monthly'] is not None else 'n/a'}</td><td class=n data-l='Annual /mo'>{_ann(p)}</td><td>{e(p['includes'])}</td></tr>" for p in a["plans"])
    return f"<div class=tw><table class=plans><thead><tr><th>Plan</th><th>Monthly billing</th><th>Annual (per mo)</th><th>What's included</th></tr></thead><tbody>{rows}</tbody></table></div>"
def est_block(a):
    out = ""
    for s, o in zip(SIZES, a["est"]):
        out += f"<div class=card><b>{s['label']}</b> <span class=muted>({s['conv']:,} conversations, {s['seats']} seat{'s' if s['seats']>1 else ''}, {int(s['conv']*RATE):,} AI-resolved)</span><div class='num{"" if o["total"] is not None else " np"}'>{money(o)}<span class=muted>{'/mo' if o['total'] is not None else ''}</span></div><span class=plan>{e(o['plan'])}</span><ul class=math>" + "".join(f"<li>{e(l)}</li>" for l in o["math"]) + "</ul></div>"
    return f"<div class='grid est'>{out}</div>"
for a in A:
    nm = short(a); rel = [c for c in COMPS if a["slug"] in c]
    rel_html = " · ".join(f"<a href='{cslug(x,y)}'>{e(short(BY[x]))} vs {e(short(BY[y]))}</a>" for x, y in rel) + "".join(f" · <a href='{x}-alternatives.html'>{e(short(BY[x]))} alternatives</a>" for x in ALTS if x == a["slug"])
    others = " · ".join(f"<a href='{o['slug']}-pricing.html'>{e(short(o))}</a>" for o in A if o is not a)
    unc = ("<div class=callout><b>Not confirmed / not public:</b><ul>" + "".join(f"<li>{e(u)}</li>" for u in a["unconfirmed"]) + "</ul>Check the vendor's site for these.</div>") if a["unconfirmed"] else ""
    srcs = "".join(f"<li><a href='{e(u)}' rel='nofollow noopener' target='_blank'>{e(l)}</a> (checked {hd(a['checked'])})</li>" for l, u in a["sources"])
    fa = f"<div class=box><b>Free Shopify alternative:</b> {e(a['free_alt'])} {'<a href=\"shopify-inbox-pricing.html\">See Shopify Inbox pricing</a>.' if a['model']!='free' else ''}</div>" if a.get("free_alt") else ""
    faq = [(f"How much does {nm} cost per month?", cost_sentence(nm, a, money, html=False) + (f" Our small store has {SIZES[0]['conv']} conversations a month." if a['est'][0]['total'] is not None else "") + f" Prices checked {hd(a['checked'])}."),
           (f"How does {nm} charge for AI?", a["ai_billing"])]
    _cheap = [o for o in ordered if o["model"] != "free" and o["est"][1]["total"] is not None][:1]
    _alts = ("<a href='gorgias-alternatives.html'>compare Gorgias alternatives by real cost</a>" if a["slug"] == "gorgias"
             else "<a href='tidio-alternatives.html'>compare Tidio alternatives by real cost</a>" if a["slug"] == "tidio"
             else "see <a href='gorgias-alternatives.html'>all support apps by real cost</a>")
    qa = ("<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Short answer:</b> " + _lc(cost_sentence(nm, a, money)) + " "
          + ("These Shopify prices come from Vosaire's Shopify App Store listing. We assume the AI answers every conversation and sends 2 AI replies per conversation, on monthly billing. " if a["slug"] == "vosaire" else "")
          + (f"For a medium store, the lowest priced paid support app we track is <a href='{_cheap[0]['slug']}-pricing.html'>{e(short(_cheap[0]))}</a> at {money(_cheap[0]['est'][1])}. " if _cheap else "")
          + f"Run your own volume through the <a href='free-calculator.html'>free calculator</a>, or {_alts}.</div>")
    faq.append((f"Is {nm} worth it?", (f"It depends on volume. At {money(a['est'][1])} a month for a medium store on our assumptions, compare it with" if a['est'][1]['total'] is not None else "It depends on volume. The medium-store bill is not public, so compare the published plans with") + f" the other {len(A)-1} support apps we track and check what your own conversation count would cost."))
    page(f"{a['slug']}-pricing.html", f"{nm} Pricing 2026: Real Monthly Cost, Plans & Is It Worth It | Stillprice",
     f"{nm} pricing for Shopify: " + (f"about {money(a['est'][1])}/mo for a medium store on our assumptions." if a["est"][1]["total"] is not None else f"about {money(a['est'][0])}/mo for a small store on our assumptions." if a["est"][0]["total"] is not None else (f"paid plans from {m(min(x['monthly'] for x in a['plans'] if x.get('monthly')))}/mo, " if any(x.get('monthly') for x in a['plans']) else "") + f"{a['ai_short']}. Sample-store bill not public.") + f" Plans, how AI is billed, cheaper alternatives and the math. Checked {a['checked']}.",
     f"<h1>{e(nm)} pricing: what it really costs a Shopify store</h1><p class=lead>{e(a['summary'])}</p><p class=metaline>{conf(a)}{flag(a)}<span class=muted>Price checked {hd(a['checked'])} on {e(nm)}'s official pricing page.</span></p>{HERO_END}{qa}"
     f"<h2>Plans</h2>{plans_table(a)}<h2>How AI usage is billed</h2><p>{e(a['ai_billing'])}</p>"
     + (VOSAIRE_TEAM_SECTION if a['slug'] == 'vosaire' else "")
     + f"<h2>Estimated monthly cost by store size</h2>{est_block(a)}<p class=muted>Assumptions: AI resolves {int(RATE*100)}% of conversations. Monthly billing unless noted. Excludes taxes, add-ons, SMS/voice and phone fees. <a href='methodology.html'>How we calculate</a>.</p>"
     f"{unc}{fa}" + (f"<p class=muted>Note: {e(a['notes'])}</p>" if a["notes"] else "")
     + f"<p><a class=btn href='{e(link(a))}' rel='nofollow noopener' target='_blank'>See {e(nm)}'s official pricing</a>" + (f"<a class='btn alt' href='{e(a['affiliate_url'])}' rel='sponsored noopener' target='_blank'>Try {e(nm)} (affiliate link)</a>" if a.get("affiliate_url") else "") + (f"<a class='btn alt' href='{e(a['shopify_url'])}' rel='nofollow noopener' target='_blank'>Shopify App Store listing</a>" if a.get("shopify_url") and a["shopify_url"] != link(a) and not a.get("affiliate_url") else "") + "</p>" + (AFF_NOTE.format(nm=e(nm)) if a.get("affiliate_url") else "")
     + faq_html(faq)
     + vendor_badge_box(a["slug"], nm, f"{a['slug']}-pricing.html")
     + f"<h2>Sources</h2><ul class=muted>{srcs}</ul>" + (f"<p>Compare: {rel_html.lstrip(' ·')}</p>" if rel_html else "") + f"<p class=muted>Other apps: {others}</p>{NEWS}",
     head=ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in faq]}, webpage(f"{a['slug']}-pricing.html", f"{nm} Pricing 2026: Real Monthly Cost, Plans & Is It Worth It | Stillprice", a["summary"], a["checked"]), crumbs(("Stillprice", "index.html"), ("Support apps", SUPPORT), (f"{nm} pricing", f"{a['slug']}-pricing.html"))),
     footer_checked=a["checked"])

def plain(h): return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", h)).split())
def faq_ld(items): return ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]})
def published_note(na, a, nb, b, labels, totals_a, totals_b):
    """What each vendor actually publishes at our three sizes. Only shown when a bill is missing, so it never repeats a full table."""
    if all(t is not None for t in totals_a + totals_b): return ""
    def one(n, tt):
        have = [l for l, t in zip(labels, tt) if t is not None]
        if not have: return f"{n} does not publish a price we can turn into a monthly bill at any of our three store sizes, so we never guess one."
        if len(have) == len(tt): return f"{n} publishes a monthly bill at all three of our store sizes."
        return f"{n} publishes a monthly bill for the {_join([l.lower() for l in have])} only."
    return f"<h2>What each vendor publishes</h2><p>{e(one(na, totals_a))} {e(one(nb, totals_b))} Where a bill is not public, the table says so and the quick answer does not rank it. Ask the vendor for a quote and run the same volume through it.</p>"
# ---- comparison pages
for x, y in COMPS:
    a, b = BY[x], BY[y]; na, nb = short(a), short(b)
    def _aan(n):
        s = str(int(n)); return "an" if s[:1] == "8" or (len(s) <= 2 and s in ("11", "18")) else "a"
    lines = []
    for s, oa, ob in zip(SIZES, a["est"], b["est"]):
        if oa["total"] is None or ob["total"] is None: lines.append(f"<li><b>{s['label']}:</b> We cannot compare these: one price is not public at this volume.</li>")
        elif oa["total"] == ob["total"]: lines.append(f"<li><b>{s['label']}:</b> same estimated cost ({money(oa)}).</li>")
        else:
            lo, hi, ol, oh = (na, nb, oa, ob) if oa["total"] < ob["total"] else (nb, na, ob, oa)
            diff = oh["total"] - ol["total"]
            lines.append(f"<li><b>{s['label']}:</b> {e(lo)} is lower on our assumptions ({money(ol)} vs {money(oh)}, {_aan(diff)} {m(diff)}/mo difference).</li>")
    rows = "".join(f"<tr><th scope=row>{lab}</th><td>{fa_}</td><td>{fb}</td></tr>" for lab, fa_, fb in [
        ("Type", e(a["type"]), e(b["type"])), ("How AI is billed", e(a.get("ai_short") or a["ai_billing"]), e(b.get("ai_short") or b["ai_billing"])),
        *[(f"{s['label']} ({s['conv']:,} conv)", f"<b>{money(oa)}</b><br><span class=muted>{e(oa['plan'])}</span>", f"<b>{money(ob)}</b><br><span class=muted>{e(ob['plan'])}</span>") for s, oa, ob in zip(SIZES, a["est"], b["est"])],
        ("Free Shopify alternative", e(a.get("free_alt") or "n/a"), e(b.get("free_alt") or "n/a")), ("Checked", a["checked"], b["checked"]),
        ("Details", f"<a href='{x}-pricing.html'>{e(na)} pricing & math</a>", f"<a href='{y}-pricing.html'>{e(nb)} pricing & math</a>")])
    if "vosaire" in (x, y):
        lines.append("<li>Vosaire: Shopify App Store monthly plans, assuming the AI answers every conversation and sends 2 AI replies per conversation (Stillprice assumption): 400, 2,000 and 8,000 AI replies for 200, 1,000 and 4,000 conversations.</li>")
    _v_checked = hd(S['updated'])
    if 'vosaire' in (x, y):
        _v_checked = hd(a['checked']) + ' for ' + na + ' and ' + hd(b['checked']) + ' for ' + nb
    _alt = "gorgias" if "gorgias" in (x, y) else next((q for q in (x, y) if q in ALTS), "gorgias")
    _faq = [(f"Is {na} or {nb} cheaper for a Shopify store?", plain("".join(lines)) + f" Prices checked {_v_checked}."),
            (f"How does {na} bill for AI?", f"{na}: " + (a.get("ai_short") or a["ai_billing"])), (f"How does {nb} bill for AI?", f"{nb}: " + (b.get("ai_short") or b["ai_billing"]))]
    _pub = published_note(na, a, nb, b, [s_["label"] for s_ in SIZES], [o["total"] for o in a["est"]], [o["total"] for o in b["est"]])
    _t = f"{na} vs {nb} Pricing 2026: Which Costs Less for a Shopify Store? | Stillprice"
    _d = f"{na} vs {nb}: how each bills for AI, and the estimated monthly cost for small, medium and large Shopify stores side by side. Prices checked {S['updated']}."
    _v_details = ('<p><b>Vosaire is also a helpdesk</b>, so a store comparing Gorgias and Vosaire is comparing two apps that both offer a helpdesk.</p>' + VOSAIRE_TEAM_SECTION) if 'vosaire' in (x, y) else ''
    _v_lead = " According to Vosaire's team, Vosaire also works as a helpdesk." if 'vosaire' in (x, y) else ''
    page(cslug(x, y), _t, _d,
     f"<h1>{e(na)} vs {e(nb)} pricing</h1><p class=lead>How {e(na)} and {e(nb)} bill for AI, and what each would cost the same Shopify store, using official prices checked {_v_checked}.{_v_lead}</p>{HERO_END}<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Short answer:</b><ul>{''.join(lines)}</ul>Try your own numbers in the <a href='free-calculator.html'>free calculator</a>, or <a href='{_alt}-alternatives.html'>compare {e(short(BY[_alt]))} alternatives by real cost</a>.</div>{sizes_html}"
     f"<div class=tw><table class=vs><thead><tr><th scope=col>Metric</th><th scope=col>{e(na)}</th><th scope=col>{e(nb)}</th></tr></thead><tbody>{rows}</tbody></table></div>{_v_details}<h2>Bottom line on cost</h2><ul>{''.join(lines)}</ul>{_pub}" + vs_btns({**a, "_n": na}, {**b, "_n": nb}) +
     "<p class=muted>Cost is only one factor. Features, channels, integrations and AI quality differ, and your real volume and resolution rate will move these numbers. See the full math on each app's page.</p>" + faq_html(_faq) + NEWS,
     head=ld(webpage(cslug(x, y), _t, _d, S["updated"]), crumbs(("Stillprice", "index.html"), ("Support apps", SUPPORT), (f"{na} vs {nb} pricing", cslug(x, y)))) + faq_ld(_faq))

# ---- Gorgias alternatives
alts = [o for o in ordered if o["slug"] != "gorgias"]
_t = "Gorgias Alternatives 2026: Real Monthly Cost of 12 AI Support Apps for Shopify | Stillprice"
_d = "Gorgias alternatives for Shopify compared on real monthly cost at three store sizes: Tidio, Intercom Fin, Zendesk, HubSpot, Richpanel, Re:amaze, Freshdesk, Zipchat, Chatty, Merrows and Shopify Inbox."
page("gorgias-alternatives.html", _t, _d,
 f"<h1>Gorgias alternatives, compared on real cost</h1><p class=lead>On our assumptions, Gorgias costs about <b>{money(BY['gorgias']['est'][0])}</b> a month for a small store, <b>{money(BY['gorgias']['est'][1])}</b> for a medium store and <b>{money(BY['gorgias']['est'][2])}</b> for a large one (<a href='gorgias-pricing.html'>see the math</a>). Here is how the alternatives compare for the same store.</p>{HERO_END}"
 f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b> On our assumptions, {e('Gorgias')} costs {money(BY['gorgias']['est'][0])} (small), {money(BY['gorgias']['est'][1])} (medium), and {money(BY['gorgias']['est'][2])} (large) a month. Among {len(alts)} alternatives we track, the lowest-priced paid option for a medium store is <a href='{next(o for o in alts if o['model']!='free' and o['est'][1]['total'] is not None)['slug']}-pricing.html'>{e(short(next(o for o in alts if o['model']!='free' and o['est'][1]['total'] is not None)))}</a> at {money(next(o for o in alts if o['model']!='free' and o['est'][1]['total'] is not None)['est'][1])}/mo, and Shopify Inbox is free ($0/mo).</div>" + f"{sizes_html}{table(alts)}<p class=muted>Some of these are full helpdesks, and others (Zipchat, Chatty, Merrows, Shopify Inbox) are chat/AI layers only. Compare like with like. <a href='methodology.html'>How we calculate</a>.</p>"
 + vs_btns({**BY["gorgias"], "_n": "Gorgias"})
 + "<p class=muted>Gorgias is an affiliate app for us. Official pricing links go straight to the vendor. The labelled affiliate link is separate, and affiliate status never changes a verdict or the sort order.</p>"
 + NEWS,
 head=ld(webpage("gorgias-alternatives.html", _t, _d, S["updated"]), crumbs(("Stillprice", "index.html"), ("Support apps", SUPPORT), ("Gorgias alternatives", "gorgias-alternatives.html"))))

# ---- Tidio alternatives
talts = [o for o in ordered if o["slug"] != "tidio"]
_tt = f"Tidio Alternatives 2026: Real Monthly Cost of {len(talts)} AI Support Apps for Shopify | Stillprice"
_td = "Tidio Lyro alternatives for Shopify compared on real monthly cost at three store sizes: Gorgias, Intercom Fin, Zendesk, HubSpot, Richpanel, Re:amaze, Freshdesk, Zipchat, Chatty, Aide, Merrows and Shopify Inbox."
page("tidio-alternatives.html", _tt, _td,
 f"<h1>Tidio alternatives, compared on real cost</h1><p class=lead>On our assumptions, Tidio (with Lyro AI) costs about <b>{money(BY['tidio']['est'][0])}</b> a month for a small store, <b>{money(BY['tidio']['est'][1])}</b> for a medium store, and <b>{money(BY['tidio']['est'][2])}</b> for a large store (<a href='tidio-pricing.html'>see the math</a>). Here is how the alternatives compare for the same store.</p>{HERO_END}"
 f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b> On our assumptions, {e('Tidio')} costs {money(BY['tidio']['est'][0])} (small), {money(BY['tidio']['est'][1])} (medium), and {money(BY['tidio']['est'][2])} (large) a month. Among {len(talts)} alternatives we track, the lowest-priced paid option for a medium store is <a href='{next(o for o in talts if o['model']!='free' and o['est'][1]['total'] is not None)['slug']}-pricing.html'>{e(short(next(o for o in talts if o['model']!='free' and o['est'][1]['total'] is not None)))}</a> at {money(next(o for o in talts if o['model']!='free' and o['est'][1]['total'] is not None)['est'][1])}/mo, and Shopify Inbox is free ($0/mo).</div>" + f"{sizes_html}{table(talts)}<p class=muted>Some of these are full helpdesks, and others (Zipchat, Chatty, Aide, Merrows, Shopify Inbox) are chat or AI layers only. Compare like with like. <a href='methodology.html'>How we calculate</a>.</p>"
 + vs_btns({**BY["tidio"], "_n": "Tidio"})
 + NEWS,
 head=ld(webpage("tidio-alternatives.html", _tt, _td, S["updated"]), crumbs(("Stillprice", "index.html"), ("Support apps", SUPPORT), ("Tidio alternatives", "tidio-alternatives.html"))))


# ---- Zendesk alternatives
zalts = [o for o in ordered if o["slug"] != "zendesk"]
_zt = f"Zendesk Alternatives 2026: Real Monthly Cost of {len(zalts)} AI Support Apps for Shopify | Stillprice"
_zd = "Zendesk AI alternatives for Shopify compared on real monthly cost at three store sizes: Gorgias, Tidio, Intercom Fin, Freshdesk, Re:amaze, Richpanel, Chatty, Zipchat, Aide, Merrows and Shopify Inbox."
page("zendesk-alternatives.html", _zt, _zd,
 f"<h1>Zendesk alternatives, compared on real cost</h1><p class=lead>On our assumptions, Zendesk (with AI agents) costs about <b>{money(BY['zendesk']['est'][0])}</b> a month for a small store, <b>{money(BY['zendesk']['est'][1])}</b> for a medium store, and <b>{money(BY['zendesk']['est'][2])}</b> for a large store (<a href='zendesk-pricing.html'>see the math</a>). Here is how the alternatives compare for the same store.</p>{HERO_END}"
 f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b> On our assumptions, {e('Zendesk')} costs {money(BY['zendesk']['est'][0])} (small), {money(BY['zendesk']['est'][1])} (medium), and {money(BY['zendesk']['est'][2])} (large) a month. Among {len(zalts)} alternatives we track, the lowest-priced paid option for a medium store is <a href='{next(o for o in zalts if o['model']!='free' and o['est'][1]['total'] is not None)['slug']}-pricing.html'>{e(short(next(o for o in zalts if o['model']!='free' and o['est'][1]['total'] is not None)))}</a> at {money(next(o for o in zalts if o['model']!='free' and o['est'][1]['total'] is not None)['est'][1])}/mo, and Shopify Inbox is free ($0/mo).</div>" + f"{sizes_html}{table(zalts)}<p class=muted>Some of these are full helpdesks, and others (Zipchat, Chatty, Aide, Merrows, Shopify Inbox) are chat or AI layers only. Compare like with like. <a href='methodology.html'>How we calculate</a>.</p>"
 + vs_btns({**BY["zendesk"], "_n": "Zendesk"})
 + NEWS,
 head=ld(webpage("zendesk-alternatives.html", _zt, _zd, S["updated"]), crumbs(("Stillprice", "index.html"), ("Support apps", SUPPORT), ("Zendesk alternatives", "zendesk-alternatives.html"))))

# ---- Intercom Fin alternatives
ialts = [o for o in ordered if o["slug"] != "intercom-fin"]
_it = f"Intercom Fin Alternatives 2026: Real Monthly Cost of {len(ialts)} AI Support Apps for Shopify | Stillprice"
_id = "Intercom Fin alternatives for Shopify compared on real monthly cost at three store sizes: Gorgias, Zendesk, Tidio, Freshdesk, Re:amaze, Richpanel, Chatty, Zipchat, Aide, Merrows and Shopify Inbox."
page("intercom-fin-alternatives.html", _it, _id,
 f"<h1>Intercom Fin alternatives, compared on real cost</h1><p class=lead>On our assumptions, Intercom (with Fin AI Agent) costs about <b>{money(BY['intercom-fin']['est'][0])}</b> a month for a small store, <b>{money(BY['intercom-fin']['est'][1])}</b> for a medium store, and <b>{money(BY['intercom-fin']['est'][2])}</b> for a large store (<a href='intercom-fin-pricing.html'>see the math</a>). Here is how the alternatives compare for the same store.</p>{HERO_END}"
 f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b> On our assumptions, {e('Intercom Fin')} costs {money(BY['intercom-fin']['est'][0])} (small), {money(BY['intercom-fin']['est'][1])} (medium), and {money(BY['intercom-fin']['est'][2])} (large) a month. Among {len(ialts)} alternatives we track, the lowest-priced paid option for a medium store is <a href='{next(o for o in ialts if o['model']!='free' and o['est'][1]['total'] is not None)['slug']}-pricing.html'>{e(short(next(o for o in ialts if o['model']!='free' and o['est'][1]['total'] is not None)))}</a> at {money(next(o for o in ialts if o['model']!='free' and o['est'][1]['total'] is not None)['est'][1])}/mo, and Shopify Inbox is free ($0/mo).</div>" + f"{sizes_html}{table(ialts)}<p class=muted>Some of these are full helpdesks, and others (Zipchat, Chatty, Aide, Merrows, Shopify Inbox) are chat or AI layers only. Compare like with like. <a href='methodology.html'>How we calculate</a>.</p>"
 + vs_btns({**BY["intercom-fin"], "_n": "Intercom Fin"})
 + NEWS,
 head=ld(webpage("intercom-fin-alternatives.html", _it, _id, S["updated"]), crumbs(("Stillprice", "index.html"), ("Support apps", SUPPORT), ("Intercom Fin alternatives", "intercom-fin-alternatives.html"))))

def _search_scale_html():
    rows = []
    for a in sordered:
        t0, t1, t2 = a["est"][0]["total"], a["est"][1]["total"], a["est"][2]["total"]
        if t0 is None and t1 is None and t2 is None:
            continue
        rows.append(
            f"<tr><td><a href='{a['slug']}-pricing.html'><b>{e(sshort(a))}</b></a></td>"
            f"<td>{e(a['unit'])}</td>"
            f"<td class=n>{smoney(a['est'][0])}</td>"
            f"<td class=n>{smoney(a['est'][1])}</td>"
            f"<td class=n>{smoney(a['est'][2])}</td></tr>"
        )
    return (
        "<h2>How search &amp; recommendation costs scale across store sizes</h2>"
        "<p class=muted>Billing unit determines which stores overpay. Product-based apps stay flat when traffic spikes; order- and revenue-based apps climb automatically as GMV grows:</p>"
        "<div class=tw><table class=plans><thead><tr><th>App</th><th>Billing unit</th><th>Small store</th><th>Medium store</th><th>Large store</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )

# ---- search & recommendations: category landing
page(SLAND, "Shopify AI Search & Product Recommendation Apps: Real Monthly Cost Compared (2026) | Stillprice",
 f"Real monthly cost of {len(SA)} Shopify AI search, filter and recommendation apps (Searchanise, Boost, Fast Simon, Doofinder, Algolia, Wiser, LimeSpot, Rebuy, Klevu, Nosto) at three store sizes, with the math. Checked {S['updated']}.",
 f"<h1>What Shopify AI search & recommendation apps really cost</h1><p class=lead>Search and recommendation apps bill on completely different things: product count, store visits, keystrokes, orders or revenue. We converted each official price list into one monthly bill for the same three stores.</p>{HERO_END}"
 f"{ssizes_html}<p class=muted>Prices checked {S['updated']} from official pricing pages and Shopify App Store listings. Monthly billing unless noted. Sorted by medium-store cost. \"Not public / check site\" means the vendor doesn't publish a price for that size, so we don't guess.</p>{stable(sordered)}"
 f"<div class=callout><b>The free option first.</b> <a href='shopify-search-discovery-pricing.html'>Shopify Search & Discovery</a> is free. It adds filters, synonyms, product boosts and related-product recommendations, and Shopify says semantic (AI) understanding is built into its online store search. Paid apps earn their keep with big catalogs, merchandising rules, personalization and upsell widgets.</div>"
 + _search_scale_html() +
 f"<h2>Comparisons</h2><ul>{scomp_links}</ul>"
 + (vs_btns({**SBY["searchanise"], "_n": "Searchanise"}) + "<p class=muted>Searchanise is an affiliate app for us. Official pricing links go straight to the vendor. The labelled affiliate link is separate, and affiliate status never changes a verdict or the sort order.</p>" if SBY["searchanise"].get("affiliate_url") else "") +
 "<h2>What each app bills on</h2><div class=grid><div class=card><b>Product count</b><p class=muted>Searchanise: flat price by catalog size, unlimited searches.</p></div><div class=card><b>Sessions or search requests</b><p class=muted>Fast Simon counts store sessions. Doofinder and Algolia count search requests, which with search-as-you-type means keystrokes, so traffic spikes can push you up a plan.</p></div>"
 "<div class=card><b>Orders or revenue</b><p class=muted>Wiser and Rebuy price by monthly orders. Boost (GMV) and LimeSpot price by revenue, so the bill grows as you sell more.</p></div><div class=card><b>Quote only</b><p class=muted>Klevu/Searchspring (Athos Commerce) and Nosto don't publish prices and sell annual plans.</p></div></div>"
 f"<p class=muted>Not all of these do the same job: Wiser, LimeSpot and Rebuy are mainly recommendation/upsell tools, while Searchanise, Boost, Fast Simon, Doofinder and Algolia are mainly search & filter tools. <a href='methodology.html#search'>How we calculate</a>.</p>{NEWS}",
 head=ld(itemlist("Shopify AI search & recommendation apps", sordered, lambda a: f"{a['slug']}-pricing.html"), crumbs(("Stillprice", "index.html"), ("Search & recommendations", SLAND))))

# ---- search app pages
def splans_table(a):
    rows = "".join(f"<tr><td><b>{e(p['name'])}</b></td><td class=n data-l='Monthly'>{m(p['monthly']) if p['monthly'] is not None else 'n/a'}</td><td class=n data-l='Annual /mo'>{m(p['annual']) if p['annual'] is not None else 'n/a'}</td><td>{e(p['includes'])}</td></tr>" for p in a["plans"])
    return f"<div class=tw><table class=plans><thead><tr><th>Plan</th><th>Monthly billing</th><th>Annual (per mo)</th><th>What's included</th></tr></thead><tbody>{rows}</tbody></table></div>"
def sest_block(a):
    out = ""
    for s, o in zip(SSIZES, a["est"]):
        out += f"<div class=card><b>{s['label']}</b> <span class=muted>({s['products']:,} products, {s['orders']:,} orders, {m(s['revenue'])} revenue, {s['sessions']:,} sessions, {s['requests']:,} search requests a month)</span><div class='num{"" if o["total"] is not None else " np"}'>{smoney(o)}<span class=muted>{'/mo' if o['total'] is not None else ''}</span></div><span class=plan>{e(o['plan'])}</span><ul class=math>" + "".join(f"<li>{e(l)}</li>" for l in o["math"]) + "</ul></div>"
    return f"<div class='grid est'>{out}</div>"
for a in SA:
    nm = sshort(a); rel = [c for c in SCOMPS if a["slug"] in c]
    rel_html = " · ".join(f"<a href='{cslug(x,y)}'>{e(sshort(SBY[x]))} vs {e(sshort(SBY[y]))}</a>" for x, y in rel) + "".join(f" · <a href='{x}-alternatives.html'>{e(sshort(SBY[x]))} alternatives</a>" for x in SALTS if x == a["slug"])
    others = " · ".join(f"<a href='{o['slug']}-pricing.html'>{e(sshort(o))}</a>" for o in SA if o is not a)
    unc = ("<div class=callout><b>Not confirmed / not public:</b><ul>" + "".join(f"<li>{e(u)}</li>" for u in a["unconfirmed"]) + "</ul>Check the vendor's site for these.</div>") if a["unconfirmed"] else ""
    srcs = "".join(f"<li><a href='{e(u)}' rel='nofollow noopener' target='_blank'>{e(l)}</a> (checked {hd(a['checked'])})</li>" for l, u in a["sources"])
    fa = (f"<div class=box><b>Free Shopify alternative:</b> {e(a['free_alt'])} <a href='shopify-search-discovery-pricing.html'>See Shopify Search & Discovery pricing</a>.</div>" if a["model"] != "free" else "")
    faq = [(f"How much does {nm} cost per month?", cost_sentence(nm, a, smoney, html=False, billing=False) + f" Prices checked {a['checked']}."),
           (f"How does {nm} charge?", a["ai_billing"])]
    if a["slug"] == "searchanise":
        qa = ("<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Short answer:</b> on our assumptions, Searchanise costs $19 a month for a small store, $39 for a medium store and $139 for a large store. "
              "You pay by product count only, so search traffic does not change the bill. Compare it with the free "
              "<a href='shopify-search-discovery-pricing.html'>Shopify Search & Discovery</a>, or see "
              "<a href='searchanise-alternatives.html'>Searchanise alternatives</a>.</div>")
        plus_note = "<p>Shopify Plus stores pay $49/mo for Basic ($492/year), not $19. These estimates use standard-store prices.</p>"
    else:
        qa = ("<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Short answer:</b> " + _lc(cost_sentence(nm, a, smoney, billing=False)) + " "
              + ({"quote": "It is sold by quote only. ", "free": "It is free. "}.get(a['unit'].lower()) or f"It bills on {e(a['unit'][:1].lower() + a['unit'][1:])}. ") + ("" if a["model"] == "free" else "Compare it with the free <a href='shopify-search-discovery-pricing.html'>Shopify Search & Discovery</a>.") + "</div>")
        plus_note = ""
    page(f"{a['slug']}-pricing.html", f"{nm} Pricing 2026: Plans & Real Monthly Cost for Shopify Stores | Stillprice",
     f"{nm} pricing explained: plans, what it bills on ({a['unit'].lower()}), and the estimated monthly cost for small, medium and large Shopify stores, with the math. Checked {a['checked']}.",
     f"<p class=crumb><a href='{SLAND}'>Search & recommendations</a> › {e(nm)}</p><h1>{e(nm)} pricing: what it really costs a Shopify store</h1><p class=lead>{e(a['summary'])}</p><p class=metaline>{sconf(a)}{sflag(a)}<span class=muted>Price checked {hd(a['checked'])} from the official source.</span></p>{HERO_END}{qa}"
     f"<h2>Plans</h2>{splans_table(a)}<h2>How it's billed</h2><p>{e(a['ai_billing'])}</p>"
     f"<h2>Estimated monthly cost by store size</h2>{sest_block(a)}{plus_note}<p class=muted>Assumptions: monthly billing unless noted. Excludes taxes, add-ons, setup or developer work and negotiated discounts. <a href='methodology.html#search'>How we calculate</a>.</p>"
     f"{unc}{fa}" + (f"<p class=muted>Note: {e(a['notes'])}</p>" if a["notes"] else "")
     + f"<p><a class=btn href='{e(a['pricing_url'])}' rel='nofollow noopener' target='_blank'>See {e(nm)}'s official pricing</a>" + (f"<a class='btn alt' href='{e(a['affiliate_url'])}' rel='sponsored noopener' target='_blank'>Try {e(nm)} (affiliate link)</a>" if a.get("affiliate_url") else "") + (f"<a class='btn alt' href='{e(a['shopify_url'])}' rel='nofollow noopener' target='_blank'>Shopify App Store listing</a>" if a.get("shopify_url") and a["shopify_url"] != a["pricing_url"] and not a.get("affiliate_url") else "") + "</p>" + (AFF_NOTE.format(nm=e(nm)) if a.get("affiliate_url") else "")
     + faq_html(faq)
     + vendor_badge_box(a["slug"], nm, f"{a['slug']}-pricing.html")
     + f"<h2>Sources</h2><ul class=muted>{srcs}</ul>" + (f"<p>Compare: {rel_html.lstrip(' ·')}</p>" if rel_html else "") + f"<p class=muted>Other search & recommendation apps: {others}</p>{NEWS}",
     head=ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in faq]}, webpage(f"{a['slug']}-pricing.html", f"{nm} Pricing 2026: Real Monthly Cost for Shopify | Stillprice", a["summary"], a["checked"]), crumbs(("Stillprice", "index.html"), ("Search & recommendations", SLAND), (f"{nm} pricing", f"{a['slug']}-pricing.html"))),
     footer_checked=a["checked"])

# ---- search comparison pages
for x, y in SCOMPS:
    a, b = SBY[x], SBY[y]; na, nb = sshort(a), sshort(b)
    lines = []
    for s, oa, ob in zip(SSIZES, a["est"], b["est"]):
        if oa["total"] is None or ob["total"] is None: lines.append(f"<li><b>{s['label']}:</b> can't compare exactly, because one price isn't public at this size ({e(na)}: {e(smoney(oa))}, {e(oa['plan'])}; {e(nb)}: {e(smoney(ob))}, {e(ob['plan'])}).</li>")
        elif oa["total"] == ob["total"]: lines.append(f"<li><b>{s['label']}:</b> same estimated cost ({smoney(oa)}).</li>")
        else:
            lo, hi, ol, oh = (na, nb, oa, ob) if oa["total"] < ob["total"] else (nb, na, ob, oa)
            lines.append(f"<li><b>{s['label']}:</b> {e(lo)} is lower on our assumptions ({smoney(ol)} vs {smoney(oh)}, a {m(round(oh['total']-ol['total'],2))}/mo difference).</li>")
    _np = [(n_, o_, k_) for n_, o_, k_ in ((na, a, b), (nb, b, a)) if all(t["total"] is None for t in o_["est"]) and all(t["total"] is not None for t in k_["est"])]
    if len(_np) == 1:  # one app publishes nothing at our sizes: say it once instead of three times
        _n, _o, _k = _np[0]; _kn = nb if _k is b else na
        lines = [f"<li>{e(_n)} does not publish a price we can turn into a monthly bill at any of our three store sizes ({e(_o['est'][0]['plan'].lower())}), so there is no like-for-like comparison. {e(_kn)} costs "
                 + ", ".join(f"{smoney(t)} ({s_['label'].split()[0].lower()})" for s_, t in zip(SSIZES, _k["est"])) + " a month on our assumptions.</li>"]
    rows = "".join(f"<tr><th scope=row>{lab}</th><td>{fa_}</td><td>{fb}</td></tr>" for lab, fa_, fb in [
        ("Type", e(a["type"]), e(b["type"])), ("Billed on", e(a["unit"]), e(b["unit"])), ("How it's billed", e(a["ai_billing"]), e(b["ai_billing"])),
        *[(f"{s['label']}", f"<b>{smoney(oa)}</b><br><span class=muted>{e(oa['plan'])}</span>", f"<b>{smoney(ob)}</b><br><span class=muted>{e(ob['plan'])}</span>") for s, oa, ob in zip(SSIZES, a["est"], b["est"])],
        ("Free Shopify alternative", e(a["free_alt"]), e(b["free_alt"])), ("Checked", a["checked"], b["checked"]),
        ("Details", f"<a href='{x}-pricing.html'>{e(na)} pricing & math</a>", f"<a href='{y}-pricing.html'>{e(nb)} pricing & math</a>")])
    _faq = [(f"Is {na} or {nb} cheaper for a Shopify store?", plain("".join(lines)) + f" Prices checked {hd(S['updated'])}."),
            (f"What does {na} bill on?", f"{na} bills on {a['unit'].lower()}. {a['ai_billing']}"), (f"What does {nb} bill on?", f"{nb} bills on {b['unit'].lower()}. {b['ai_billing']}")]
    _pub = published_note(na, a, nb, b, [s_["label"] for s_ in SSIZES], [o["total"] for o in a["est"]], [o["total"] for o in b["est"]])
    _t = f"{na} vs {nb} Pricing (2026): Real Monthly Cost for Shopify Stores | Stillprice"
    _d = f"{na} vs {nb}: what each bills on, and the estimated monthly cost for small, medium and large Shopify stores side by side. Prices checked {S['updated']}."
    page(cslug(x, y), _t, _d,
     f"<p class=crumb><a href='{SLAND}'>Search & recommendations</a> › Comparison</p><h1>{e(na)} vs {e(nb)} pricing</h1><p class=lead>{e(na)} bills on {e(a['unit'].lower())}; {e(nb)} bills on {e(b['unit'].lower())}. Here's what each would cost the same Shopify store, using official prices checked {S['updated']}.</p>{HERO_END}<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b><ul>{''.join(lines)}</ul></div>{ssizes_html}"
     f"<div class=tw><table class=vs><thead><tr><th scope=col>Metric</th><th scope=col>{e(na)}</th><th scope=col>{e(nb)}</th></tr></thead><tbody>{rows}</tbody></table></div><h2>Bottom line on cost</h2><ul>{''.join(lines)}</ul>{_pub}" + vs_btns({**a, "_n": na}, {**b, "_n": nb}) +
     "<p class=muted>Cost is only one factor. Features, merchandising controls, AI quality and integrations differ, and your real catalog, traffic and orders will move these numbers. See the full math on each app's page.</p>" + faq_html(_faq) + NEWS,
     head=ld(webpage(cslug(x, y), _t, _d, S["updated"]), crumbs(("Stillprice", "index.html"), ("Search & recommendations", SLAND), (f"{na} vs {nb} pricing", cslug(x, y)))) + faq_ld(_faq))

# ---- search alternatives pages
for x in SALTS:
    a = SBY[x]; na = sshort(a); alts = [o for o in sordered if o["slug"] != x]
    ref = " / ".join(f"<b>{smoney(o)}</b> ({s['label'].split()[0].lower()})" for s, o in zip(SSIZES, a["est"]))
    _t = f"{na} Alternatives 2026: Real Monthly Cost of {len(alts)} Shopify AI Search & Recommendation Apps | Stillprice"
    _d = f"{na} alternatives for Shopify compared on real monthly cost at three store sizes: Searchanise, Fast Simon, Doofinder, Algolia, Wiser, LimeSpot, Rebuy, Nosto and the free Shopify Search & Discovery."
    page(f"{x}-alternatives.html", _t, _d,
     f"<p class=crumb><a href='{SLAND}'>Search & recommendations</a> › Alternatives</p><h1>{e(na)} alternatives, compared on real cost</h1><p class=lead>For reference, {e(na)} comes out at {ref} on our assumptions (<a href='{x}-pricing.html'>see the math</a>). Here's how the alternatives price out for the same store.</p>{HERO_END}"
     f"<div class='box quick-answer' role='region' aria-label='Quick answer'><b>Quick answer:</b> On our assumptions, {e(na)} comes out at {ref}. Among {len(alts)} alternatives we track, the lowest-priced paid option for a medium store is <a href='{next(o for o in alts if o['model']!='free' and o['est'][1]['total'] is not None)['slug']}-pricing.html'>{e(sshort(next(o for o in alts if o['model']!='free' and o['est'][1]['total'] is not None)))}</a> at {smoney(next(o for o in alts if o['model']!='free' and o['est'][1]['total'] is not None)['est'][1])}/mo, and <a href='shopify-search-discovery-pricing.html'>Shopify Search &amp; Discovery</a> is free ($0/mo).</div>"
     f"{ssizes_html}{stable(alts)}<p class=muted>Some of these are search & filter apps, and others (Wiser, LimeSpot, Rebuy) focus on recommendations and upsells. Compare like with like. <a href='methodology.html#search'>How we calculate</a>.</p>"
     + (vs_btns({**a, "_n": na}) + f"<p class=muted>{e(na)} is an affiliate app for us. Official pricing links go straight to the vendor. The labelled affiliate link is separate, and affiliate status never changes a verdict or the sort order.</p>" if a.get("affiliate_url") else "")
     + NEWS,
     head=ld(webpage(f"{x}-alternatives.html", _t, _d, S["updated"]), crumbs(("Stillprice", "index.html"), ("Search & recommendations", SLAND), (f"{na} alternatives", f"{x}-alternatives.html"))))

# ---- change log
CL = D.get("changelog") or []
page("changelog.html", "Shopify AI App Price Change Log | Stillprice", "A dated log of pricing and plan changes for Shopify AI apps (customer support, search and product recommendations), updated weekly.",
 "<h1>Price change log</h1><p class=lead>Every pricing or plan change we spot, dated. We re-check every app's official pricing page weekly.</p><!--/hero-->"
 + "".join(f"<div class=box><b>{e(c['date'])}</b>: {e(c['title'])}<ul>" + "".join(f"<li>{e(i)}</li>" for i in c["items"]) + "</ul></div>" for c in CL) + NEWS)


# ---- essays pages
# Optional per-essay hero and og keys in data/essays.json (filenames in assets/essays/).
# To wire a held header later: copy the pngs into assets/essays/ and add "hero" and "og"
# on that essay, then rebuild. The image already carries the title and wordmark, so
# a typographic h1 is visually hidden when a hero is present.
def essay_blocks(ps):
    out = []
    for block in ps:
        s = block.lstrip()
        if s.startswith(("<table", "<div", "<figure", "<ul", "<ol", "<img", "<aside")):
            out.append(block)
        else:
            out.append(f"<p>{block}</p>")
    return "".join(out)
for x in ES:
    secs = "".join((("" if (not h or h == "_intro") else f"<h2>{e(h)}</h2>") + essay_blocks(ps)) for h, ps in x["sections"])
    rel = "".join(f"<li><a href='{u}'>{e(t)}</a></li>" for u, t in x["related"])
    hero_img = f"<div class=essay-hero-media><img src='{e(x['hero'])}' alt='{e(x['title'])}' width='1456' height='816'></div>" if x.get("hero") else ""
    h1_class = " class=sr-only" if x.get("hero") else ""
    wrap_open = "<div class=wrap>" if x.get("hero") else ""
    wrap_close = "</div>" if x.get("hero") else ""
    essay_og = (S["base_url"] + "/" + x["og"]) if x.get("og") else None
    corr = x.get("correction") or ""
    if corr.startswith("Correction, ") and ". " in corr:
        label, rest = corr.split(". ", 1)
        corr_html = f"<div class=callout><b>{e(label)}.</b> {e(rest)}</div>"
    elif corr:
        corr_html = f"<div class=callout>{e(corr)}</div>"
    else:
        corr_html = ""
    page_title = x.get("html_title") or f"{x['title']} | Stillprice Essays"
    page_desc = x.get("description") or x["dek"]
    if x.get("footer_html"):
        footer = x["footer_html"]
    else:
        footer = (f"<div class=callout><b>Prices checked {e(x['checked'])}</b> on official pricing pages, monthly billing. Prices change, so check the linked pages for the latest date. <b>Conflict:</b> {e(x['conflict'])} See our <a href='principles.html'>principles</a> and <a href='disclosure.html'>disclosure</a>.</div>")
    afterword = x.get("afterword") or ""
    substack_line = f"<p class=muted>First sent as an email. <a href='{x['substack']}' rel='noopener'>Read it on Substack</a>.</p>" if x.get("substack") else ""
    page(efn(x), page_title, page_desc,
      f"{hero_img}{wrap_open}<p class=eyebrow>( {e(x['kind'])} · {e(x['date'])} )</p><h1{h1_class}>{e(x['title'])}</h1><p class=lead>{e(x['thesis'])}</p><p class=muted>{e(x['dek'])}</p>{wrap_close}{HERO_END}"
      f"<p class=crumb><a href='essays.html'>Essays</a> / {e(x['title'])}</p>{corr_html}{secs}"
      f"<h2>The numbers behind this essay</h2><ul>{rel}</ul>"
      f"{footer}{afterword}{substack_line}{NEWS}",
      head=ld({"@context": "https://schema.org", "@type": "Article", "headline": x["title"], "datePublished": x["iso"], "publisher": {"@type": "Organization", "name": "Stillprice"}, "url": S["base_url"] + "/" + efn(x)[:-5]}),
      og_image=essay_og)
ess_list = "".join(f"<a class=card href='{efn(x)}'><span class=idx>{e(x['kind'])} · {e(x['date'])}</span><span class=go>→</span><b>{e(x['title'])}</b><p class=muted>{e(x["thesis"])}</p></a>" for x in ES)
# Ledger issues with a "slug" get their own page on the site (essays-<slug>.html), in the essay layout.
# Issues without one stay Substack-only links in the list below.
def lfn(i): return f"essays-{i['slug']}.html"
for i in ESS["issues"]:
    if not i.get("slug"):
        continue
    secs = "".join((("" if (not h or h == "_intro") else f"<h2>{e(h)}</h2>") + essay_blocks(ps)) for h, ps in i["sections"])
    rel = "".join(f"<li><a href='{u}'>{e(t)}</a></li>" for u, t in i["related"])
    ledger_og = (S["base_url"] + "/" + i["og"]) if i.get("og") else None
    disc = i.get("disclosure") or ""
    if disc.startswith("Disclosure:"):
        disc = "<b>Disclosure:</b>" + disc[len("Disclosure:"):]
    footer = (f"<div class=callout><b>Prices checked {e(i['checked'])}</b> on official pricing pages, monthly billing. Prices change, so check the linked pages for the latest date. {disc} See our <a href='principles.html'>principles</a>.</div>")
    page(lfn(i), i.get("html_title") or f"{i['title']} | Stillprice", i["dek"],
      f"<p class=eyebrow>( {e(i.get('kind') or 'Monday Ledger')} · {e(i['date'])} )</p><h1>{e(i['title'])}</h1><p class=lead>{e(i['dek'])}</p>{HERO_END}"
      f"<p class=crumb><a href='essays.html'>Essays</a> / {e(i['title'])}</p>{secs}"
      f"<h2>The numbers behind this issue</h2><ul>{rel}</ul>"
      f"{footer}<p class=muted>First sent as an email. <a href='{i['substack']}' rel='noopener'>Read it on Substack</a>.</p>{NEWS}",
      head=ld({"@context": "https://schema.org", "@type": "Article", "headline": i["title"], "datePublished": i["iso"], "publisher": {"@type": "Organization", "name": "Stillprice"}, "url": S["base_url"] + "/" + lfn(i)[:-5]}),
      og_image=ledger_og)
def issue_link(i):
    if i.get("slug"):
        return f"<a href='{lfn(i)}'>{e(i['title'])}</a> (<a href='{i['substack']}' rel='noopener'>on Substack</a>)"
    return f"<a href='{i['substack']}' rel='noopener'>{e(i['title'])}</a>"
iss_list = "".join(f"<li><b>{e(i['date'])}:</b> {issue_link(i)}. {e(i['dek'])} On the site: <a href='{i['site'][0]}'>{e(i['site'][1])}</a>.</li>" for i in ESS["issues"])
page("essays.html", "Essays: What Shopify AI Apps Really Cost, Argued From the Data | Stillprice",
  "Thesis-driven essays on Shopify AI app pricing, each built on hand-checked official prices and the math on Stillprice.",
  f"<p class=eyebrow>( Essays )</p><h1>Essays: <em>the argument, then the proof</em></h1><p class=lead>Each essay makes one claim about what Shopify AI apps really cost, then shows the dated prices and math behind it. The tables on this site are the evidence.</p>{HERO_END}"
  f"<h2>Essays</h2><div class='grid cats'>{ess_list}</div><h2>Issues of The Ledger</h2><ul>{iss_list}</ul>{NEWS}")

# ---- principles (manifesto)
PRIN = """<p class=eyebrow>( Principles )</p><h1>What we believe: <em>the real bill, shown plainly</em></h1><p class=lead>Pricing pages are built to sell. We are built to show you what you would actually pay.</p><!--/hero-->
<div class=box><h2 style="margin-top:0">What we believe</h2><ul>
<li><b>Pricing pages hide the real cost.</b> AI apps bill per resolution, per conversation, per search, per order or by your revenue. The headline price is rarely the invoice.</li>
<li><b>Your size is what matters.</b> We work out the monthly bill for a small, medium and large store, and we show every line of the math so you can redo it with your own numbers.</li>
<li><b>We write "not public" rather than guess.</b> If a vendor does not publish a price, we say so. A blank is more honest than a made up number.</li>
<li><b>Every price has a date and a source.</b> We read official pricing pages by hand and link them. When a price moves, it goes on the <a href="price-moves.html">price moves</a> page.</li>
<li><b>Depth beats volume.</b> We would rather say something useful about a few apps than publish a hundred thin pages.</li></ul></div>
<div class=box><h2 style="margin-top:0">What we will never do</h2><ul>
<li>Sell a ranking, a verdict or a better number. Sponsored content is always labelled and never touches price data.</li>
<li>Invent prices, reviews, testimonials or traffic numbers.</li>
<li>Hide an affiliate link. Every official pricing link goes straight to the vendor with no affiliate code added, and affiliate links are labelled as such.</li>
<li>Show a launch discount as if it were the list price.</li>
<li>Let AI write our opinions. We use software to fetch pages, spot changes and build the site. Verdicts are written by a person.</li></ul></div>
<div class='box verdict'><h2 style="margin-top:0">The public rule</h2><p><b>Affiliate status never changes a verdict.</b> We earn a commission from some apps (listed on our <a href="disclosure.html">affiliate disclosure</a>). That never changes the prices we show, the math, the sort order or what we say about value. If an app that pays us is poor value at your size, we will tell you.</p></div>
<p>Think we got something wrong? <a href="mailto:%s?subject=Stillprice%%20correction">Email a correction</a> and we will check it against the public pricing page. See also <a href="methodology.html">how we calculate</a>.</p>""" % S["contact"]
page("principles.html", "Our Principles: How Stillprice Shows the Real Cost of Shopify AI Apps | Stillprice", "What Stillprice believes, what we will never do, and our public rule: affiliate status never changes a verdict.", PRIN)
(O / "about.html").write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>About Stillprice</title><link rel="canonical" href="' + S["base_url"] + '/principles"><meta http-equiv="refresh" content="0; url=/principles"><meta name="robots" content="noindex"></head><body><p><a href="/principles">Our principles</a></p></body></html>')

# ---- price moves (real changes and vendor replies, from the changelog in data/apps.json)
MOVES = [
 dict(date="2026-12-21", app="Richpanel", kind="Price change", src=("Richpanel pricing page", "https://www.richpanel.com/pricing"), cl="2026-12-21", title="Richpanel pricing page", items=None),
 dict(date="2026-12-14", app="LimeSpot", kind="Plan change", src=("LimeSpot pricing page", "https://limespot.com/shopify"), cl="2026-12-14", title="LimeSpot replaced", items=None),
 dict(date="2026-12-05", app="Richpanel", kind="Price change", src=("Richpanel pricing page", "https://www.richpanel.com/pricing"), cl="2026-12-05", title="Richpanel moved", items=None),
 dict(date="2026-12-05", app="Siena AI", kind="Prices no longer public", src=("Siena pricing page", "https://www.siena.cx/pricing"), cl="2026-12-05", title="Siena AI took", items=None),
 dict(date="2026-11-30", app="Chatty", kind="Price change", src=("Chatty pricing page", "https://chatty.net/pricing/"), cl="2026-11-30", title="Chatty moved", items=None),
 dict(date="2026-11-23", app="Tidio", kind="Price change", src=("Tidio pricing page", "https://www.tidio.com/pricing/"), cl="2026-11-23", title="Tidio changed", items=None),
 dict(date="2026-11-23", app="Aide", kind="Plan change", src=("Aide pricing page", "https://aide.app/pricing"), cl="2026-11-23", title="Aide closed", items=None),
 dict(date="2026-11-19", app="Chatty", kind="Price change", src=("Chatty on Shopify App Store", "https://apps.shopify.com/chatty"), cl="2026-11-19", title="Chatty changed", items=None),
 dict(date="2026-11-15", app="Richpanel", kind="Price change", src=("Richpanel pricing page", "https://www.richpanel.com/pricing"), cl="2026-11-15", title="Weekly re-check: Richpanel", items=None),
 dict(date="2026-11-15", app="HubSpot Service Hub", kind="Price change", src=("HubSpot pricing page (monthly)", "https://www.hubspot.com/pricing/?term=monthly"), cl="2026-11-15", title="Weekly re-check: HubSpot", items=None),
 dict(date="2026-11-09", app="Gorgias", kind="Methodology correction", src=("Gorgias pricing page", "https://www.gorgias.com/pricing"), cl="2026-11-09", title="Methodology correction", items=None),
 dict(date="2026-11-08", app="Rebuy", kind="Price change", src=("Rebuy pricing page", "https://www.rebuyengine.com/pricing"), cl="2026-11-08", items=[0, 1, 2]),
 dict(date="2026-10-26", app="Helpcenter (SB Helpdesk)", kind="Price change", src=("Shopify App Store listing", "https://apps.shopify.com/helpcenter"), cl="2026-10-26", items=[0, 1]),
 dict(date="2026-10-26", app="Fast Simon", kind="Price change", src=("Shopify App Store listing", "https://apps.shopify.com/instant-search"), cl="2026-10-26", items=[2]),
 dict(date="2026-10-19", app="LimeSpot", kind="Vendor reply", src=("LimeSpot Shopify pricing page", "https://limespot.com/shopify"), cl="2026-10-19", title="LimeSpot", items=None),
 dict(date="2026-10-19", app="Re:amaze", kind="Vendor reply", src=("Re:amaze pricing page", "https://www.reamaze.com/pricing"), cl="2026-10-19", title="Re:amaze", items=None),
]
def _cl(mv):
    for c in CL:
        if c["date"] != mv["cl"]: continue
        if mv.get("title") and not c["title"].startswith(mv["title"]): continue
        if mv["items"] is None: return c["items"]
        if "changed prices" in c["title"]: return [c["items"][i] for i in mv["items"]]
    return []
mv_html = "".join(f"<div class=box><p class=eyebrow style='color:inherit;opacity:.6;margin:0 0 6px'>( {e(mv['kind'])} · {e(mv['date'])} )</p><b>{e(mv['app'])}</b><ul>" + "".join(f"<li>{e(i)}</li>" for i in _cl(mv)) + f"</ul><p class=muted style='font-size:14px'>Source: <a href='{e(mv['src'][1])}' rel='nofollow noopener' target='_blank'>{e(mv['src'][0])}</a></p></div>" for mv in MOVES)
_pmt = "Price Moves: Real Price Changes in Shopify AI Apps, Dated and Sourced | Stillprice"
_pmd = "Every real price change and vendor reply we have on file for Shopify AI support, search and recommendation apps, with dates and sources."
page("price-moves.html", _pmt, _pmd,
 "<p class=eyebrow>( Price moves )</p><h1>Price moves: <em>what changed, and when</em></h1><p class=lead>Real price changes and vendor replies only, each with a date and a source. Weeks where nothing changed are on the full <a href='changelog.html'>change log</a>. For the bills side by side, see the <a href='price-index.html'>December 2026 Shopify App Price Index</a>.</p><!--/hero-->"
 + mv_html + "<p class=muted>Tracking started on 18 Oct 2026, so this list is short for now. We re-read every pricing page weekly. Spotted a move we missed? <a href='mailto:" + S['contact'] + "?subject=Stillprice%20price%20move'>Tell us</a>.</p>" + NEWS,
 head=ld(webpage("price-moves.html", _pmt, _pmd, S["updated"]), crumbs(("Stillprice", "index.html"), ("Price moves", "price-moves.html"))))

# ---- methodology
page("methodology.html", "How We Calculate Shopify AI App Costs | Stillprice", "The store sizes, assumptions and formulas Stillprice uses to estimate the real monthly cost of Shopify AI support, search and recommendation apps.",
 f"""<h1>How we calculate</h1><!--/hero--><div class=box><h2 style="margin-top:0">Sources</h2><ul><li>Every price comes from the vendor's official pricing page or its official Shopify App Store listing, read by hand. No scraping, no third-party price lists.</li>
<li>Each app shows the date we checked it and links the source. If a number isn't published, we say <b>"Not public / check site"</b> instead of guessing.</li><li>We re-check weekly and log changes on the <a href="changelog.html">change log</a>.</li></ul></div>
<div class=box><h2 style="margin-top:0">Support apps: store sizes</h2>{sizes_html}<p>For support apps we size stores by <b>support conversations per month</b>, not orders, because conversations are what these apps bill. Seats are the number of human agents paying for a seat.</p></div>
<div class=box><h2 style="margin-top:0">Assumptions</h2><ul><li><b>AI resolves {int(RATE*100)}% of conversations.</b> Vendors advertise 50–75%+; your rate may be higher or lower, and the cost scales with it.</li>
<li><b>Per-resolution apps</b> (Zendesk, Intercom Fin, HubSpot, Re:amaze) are charged for the resolved {int(RATE*100)}%.</li><li><b>Per-interaction apps</b> (Gorgias): Gorgias plans come with a block of automated interactions. Each one past the block costs $1.50. We count the resolved {int(RATE*100)}% as interactions.</li><li><b>Per-conversation, per-session or per-reply apps</b> (Tidio Lyro, Richpanel, Freshdesk, Zipchat) are charged for every conversation the AI touches, which we assume is all of them.</li><li><b>Merrows</b> bills one credit per chat or email conversation the AI resolves or hands to a person. We assume every conversation is billed, count chat and email only, and pick the cheapest plan once extra credits ($0.45, $0.38 or $0.32 each) are added.</li><li><b>Chatty</b> plans include an AI conversation allowance. Each extra AI conversation is $0.40. We count every conversation as an AI conversation and pick the cheapest plan once extras are added.</li><li><b>Dori</b> bills per AI reply, not per conversation, and has no overage. We do not count one conversation as one AI reply. Dori's pricing page says its average is 1.6 AI replies per chat, so we count 1.6 AI replies per support conversation and pick the cheapest flat plan whose AI reply allowance fits. AI-answered searches also use AI replies and are not included.</li><li><b>Spur</b> bills 1 AI credit per AI reply and 1 more for each AI action or image read. Spur does not publish an average per conversation, so, as with other per-reply apps, we count 1 AI reply for every conversation and no AI actions or images. Extra credits are bought in packs of 1,000 at $12, with the bulk discounts shown in Spur's calculator. We add extra user seats at $15 a month where needed and pick the cheapest plan. WhatsApp message charges are excluded.</li><li><b>Vosaire</b> bills per AI reply. Vosaire told us that each AI answer counts as one reply and a conversation usually uses more than one. Its Shopify App Store listing publishes no average, so we assume 2 AI replies for every conversation and pick the cheapest plan that fits. This is a Stillprice assumption, independent of the 50% AI resolution rate used for other apps. Only the Shopify App Store prices are used. Vosaire's team also told us that Vosaire works as a helpdesk: a store can add up to 20 team members at no extra cost, and team replies, order updates, back-in-stock messages and cart reminders don't use AI replies. There are no seat fees; Meta's WhatsApp fees are charged separately and excluded. Unused AI replies don't carry over and reset on the 1st. Pro, with 15,000 AI replies, is Vosaire's largest Shopify plan today.</li>
<li>Included allowances (e.g. 5 resolutions per agent, 3,000 HubSpot credits) are subtracted first.</li><li>We use <b>monthly-billing</b> prices where published; where only annual prices are public we say so. We pick the cheapest published plan that fits the size.</li>
<li>Excluded: taxes, SMS/voice/WhatsApp fees, optional add-ons (Copilot etc.), one-time fees (shown separately) and negotiated discounts.</li></ul></div>
<div class=box id=search><h2 style="margin-top:0">Search & recommendation apps: store sizes</h2>{ssizes_html}<p>These apps bill on different things, so each store size is described by every unit a vendor bills on: <b>active products</b> (Searchanise), <b>monthly sessions</b>, meaning all store visits (Fast Simon), <b>search requests</b> (Doofinder, Algolia), <b>orders per month</b> (Wiser, Rebuy) and <b>monthly online revenue/GMV</b> (Boost, LimeSpot, Nosto).</p>
<ul><li><b>Search requests</b> assume about 15% of sessions use search and each search session sends about 10 requests (search-as-you-type sends a request per keystroke), so roughly 1.5 requests per session. Your theme and traffic can change this a lot.</li>
<li>We pick the <b>cheapest published plan that covers the store</b> on the app's billing unit, at monthly-billing prices. If the store is above the largest published plan, or the vendor only quotes, we show <b>"Not public / check site"</b>.</li>
<li>Algolia is pay-as-you-go: we price search requests on Grow Plus (its AI tier) and leave out recommendation requests, developer time and connectors.</li>
<li>Excluded: taxes, setup/developer work, optional add-ons (e.g. premium support) and negotiated or annual discounts.</li></ul></div>
<div class=box id=emailsms><h2 style="margin-top:0">Email and SMS apps: store sizes</h2><div class="sizes"><span><b>Small store</b>: 2,500 contacts, 25,000 emails/mo, 500 SMS subscribers, 3,000 US SMS/mo</span><span><b>Medium store</b>: 15,000 contacts, 150,000 emails/mo, 3,000 SMS subscribers, 18,000 US SMS/mo</span><span><b>Large store</b>: 75,000 contacts, 750,000 emails/mo, 15,000 SMS subscribers, 90,000 US SMS/mo</span></div>
<p>Email and SMS apps count two things: <b>contacts</b> (or active profiles) and <b>sends</b>. The three sizes use the same order and revenue anchors as our search and recommendation stores (200 / 1,000 / 4,000 orders a month, $15,000 / $75,000 / $300,000 a month). The contact, email and SMS numbers are our assumptions, not vendor figures.</p>
<ul><li>About <b>10 emails per contact per month</b>, across campaigns and automations. That fits inside Klaviyo's included send capacity (10 emails per profile) and under Omnisend Standard's credit cap (12 emails per contact).</li>
<li>SMS subscribers are about <b>20% of the contact list</b>. Each one gets about <b>6 US texts per month</b>, single-segment SMS, no MMS.</li>
<li>We use monthly list prices in USD and pick the cheapest published plan that covers the contact and send assumptions. We leave out taxes, optional short codes, optional AI add-ons and negotiated discounts. Where a vendor publishes average US carrier fees separately, we add them.</li>
<li><b>Postscript</b> is priced as SMS only. It does not publish email rates (checked 24 Nov 2026), so we show email as "not published" and do not estimate it.</li><li><b>Emailwish</b> is priced as email only, using the email allowances and extra-email rates on its Shopify App Store listing (checked 30 Dec 2026). For each of our three sizes we use 10 emails per contact and pick the cheapest plan, including extra emails at the published rate per 1,000. Emailwish's own pricing page also lists contact limits. If those limits apply, our large store (75,000 contacts) needs Enterprise; see <a href='emailwish-pricing.html#contact-limits'>Emailwish pricing</a>.</li></ul></div>
<p>Spotted an error? <a href="mailto:{S['contact']}?subject=Stillprice%20correction">Email a correction</a>. App makers are welcome to send corrections too, and we'll verify them against your public pricing page.</p>""")

# ---- disclosure
page("disclosure.html", "Affiliate Disclosure | Stillprice", "How Stillprice makes money and how that is kept separate from prices and rankings.",
 """<h1>Affiliate disclosure</h1><!--/hero--><div class=box><p><b>Stillprice earns a commission from some apps.</b> If you sign up through a link labelled "affiliate link", the app maker may pay us, at no extra cost to you. Every "official pricing" link still goes straight to the vendor with no affiliate code added. We do count clicks on outbound vendor buttons, use of the calculators and price-alert signups, using cookieless analytics (Vercel Web Analytics and Umami). The price-alert box stores only the email address you type, the app or page you signed up from, and the date.</p>
<p>Apps we're currently an affiliate of: Gorgias (since 18 Oct 2026), Searchanise (since 24 Oct 2026) and Omnisend (since 22 Dec 2026). This list is updated whenever that changes. Affiliate status never changes the prices we show, the math, or the sort order (always by estimated cost).</p>
<p>Listing requested by Spur's team. Spur is not an affiliate. We read every Spur price on Spur's own pricing page.</p>
<p>Listing requested by Vosaire's team. Vosaire is not an affiliate. We read every Vosaire price on its Shopify App Store listing.</p>
<p>We may also offer clearly-labelled sponsored placements, such as the Founding Verified Sponsor slot on <a href="advertise.html">Advertise</a>. Sponsored content is always marked "Sponsor" or "Sponsored" and never changes an app's prices, math, verdicts, or sort order. Current sponsors: none yet. Any sponsor will be named on this page.</p></div>""")

# ---- privacy and terms (marketplace and directory listings need both URLs)
page("privacy.html", "Privacy Policy | Stillprice", "What Stillprice collects on stillprice.com and through its read-only MCP server, why, who receives it, and how to ask for deletion.",
 """<p class=eyebrow>( Privacy )</p><h1>Privacy policy</h1><p class=lead>Effective 21 Dec 2026. Stillprice is an independent site that publishes hand-checked estimates of public Shopify app prices. It has no user accounts, and you never need to sign in.</p><!--/hero-->
<div class=box><h2 style="margin-top:0">What the website collects</h2><ul>
<li><b>Price-alert signups.</b> If you use a "Get emailed" box, we receive the email address you type, the app or page you signed up from, and the date and time. The server also records your browser's user-agent string and the referring page with that signup. Signups are written to the hosting provider's function log and emailed to Stillprice through Resend, sent from <code>alerts@stillprice.com</code>. We use them only to email you when those prices change.</li>
<li><b>Free calculator unlock.</b> On the <a href="free-calculator.html">free cost calculator</a>, entering an email opens Substack's subscribe page in a new tab with that email filled in, so it goes to Substack under <a href="https://substack.com/privacy" rel="noopener">Substack's privacy policy</a>. Your browser saves only an "unlocked" flag in local storage so the full breakdown stays visible. Stillprice does not receive or store that email itself.</li>
<li><b>Stack Audit requests.</b> The <a href="/stack-audit">Stack Audit</a> form asks for your email and, optionally, your store name or URL, current apps and plans, monthly tickets or chats, product count, current spend, main complaint and constraints. It is sent to Stillprice through FormSubmit, and we use it only to prepare and email your audit.</li>
<li><b>Analytics.</b> We count page views and events such as clicks on outbound vendor buttons, calculator use, price-alert signups, badge copies and receipt downloads, using cookieless analytics (Vercel Web Analytics and Umami). These do not identify you by name.</li>
<li><b>Hosting logs.</b> Like most websites, our host (Vercel) processes technical request data such as IP address, browser type and requested URL to serve and protect the site.</li>
</ul><p>We do not sell personal data, and we do not use it for advertising.</p></div>
<div class=box><h2 style="margin-top:0">The MCP server</h2><p>The Stillprice MCP server at <code>https://stillprice.com/api/mcp</code> is read-only. It needs no authentication, no API key and no account. It answers pricing questions from Stillprice's published data and does not connect to your Shopify store, so it never receives store data. The server code keeps no database and stores no record of your requests or personal information. As with any website, the host processes technical request data to deliver each response. See <a href="mcp.html">the MCP server page</a>.</p></div>
<div class=box><h2 style="margin-top:0">Other services and links</h2><ul>
<li><b>Affiliate links.</b> Some links to Gorgias, Searchanise and Omnisend are affiliate links, labelled as such. If you follow one, that vendor or its affiliate network may record the referral under its own privacy policy. See our <a href="disclosure.html">affiliate disclosure</a>.</li>
<li><b>Substack newsletter.</b> <a href="https://stillprice.substack.com/subscribe" rel="noopener">The Ledger</a> is sent through Substack. If you subscribe, Substack handles your email address under its own privacy policy.</li>
<li><b>Fonts.</b> Pages load fonts from Google Fonts, which receives your browser's request for those files.</li>
</ul></div>
<div class=box><h2 style="margin-top:0">Retention and your choices</h2><p>We keep price-alert signups for as long as you want the alerts, and Stack Audit details for as long as needed to deliver your report and answer follow-up questions. To see, correct or delete the personal data we hold about you, or to stop price alerts, email <a href="mailto:ali@stillprice.com">ali@stillprice.com</a> and we will act on it. For Substack subscriptions, use the unsubscribe link in any issue.</p><p>If this policy changes, we will update this page and its effective date.</p></div>""",
 head=ld(webpage("privacy.html", "Privacy Policy | Stillprice", "What Stillprice collects, why, who receives it, and how to ask for deletion.", "2026-12-21")))

page("terms.html", "Terms of Service | Stillprice", "Terms for using stillprice.com and the read-only Stillprice MCP server: informational pricing estimates, no warranty, fair use and disclosures.",
 """<p class=eyebrow>( Terms )</p><h1>Terms of service</h1><p class=lead>Effective 21 Dec 2026. By using stillprice.com or the Stillprice MCP server, you agree to these terms.</p><!--/hero-->
<div class=box><h2 style="margin-top:0">What Stillprice provides</h2><p>Stillprice publishes independent, hand-checked estimates of public Shopify app pricing, for informational purposes only. Estimates use the assumptions shown on each page and in <a href="methodology.html">how we calculate</a>, and exclude taxes, promotions and custom quotes unless stated.</p></div>
<div class=box><h2 style="margin-top:0">Vendor pricing governs</h2><p>App vendors can change their prices, plans and billing rules at any time. Each figure shows the date it was checked, but it may be out of date afterwards. The vendor's official pricing page, and any contract or invoice you agree with the vendor, governs what you actually pay. Always confirm there before you buy or switch.</p></div>
<div class=box><h2 style="margin-top:0">No warranty or advice</h2><p>Stillprice is provided "as is". We work to keep every figure accurate, but we do not guarantee that it is complete, current or error-free. Nothing on Stillprice is financial, legal, tax or accounting advice, and we are not responsible for decisions you make based on it. To the extent the law allows, Stillprice is not liable for any loss arising from use of the site, its data or the MCP server.</p></div>
<div class=box><h2 style="margin-top:0">Using the MCP server</h2><p>The MCP server at <code>https://stillprice.com/api/mcp</code> is free, public and read-only. Use it fairly: do not overload it with automated traffic, do not try to disrupt it, and do not present Stillprice data as your own or imply that Stillprice, Shopify or any vendor endorses you. Please keep the checked dates, sources and disclosures that come with the data. We may limit or suspend access that breaks these rules. See <a href="mcp.html">the MCP server page</a>.</p></div>
<div class=box><h2 style="margin-top:0">Disclosures</h2><p>Some links are affiliate links, and some apps are listed at their founder's request. These relationships never change a price, a verdict or a sort order. Details are on the <a href="disclosure.html">affiliate disclosure</a> page, and our <a href="privacy.html">privacy policy</a> explains what data we handle.</p></div>
<div class=box><h2 style="margin-top:0">Contact and changes</h2><p>Questions about these terms, or a price you think is wrong: <a href="mailto:ali@stillprice.com">ali@stillprice.com</a>. We may update these terms, and the effective date above shows the latest version.</p></div>""",
 head=ld(webpage("terms.html", "Terms of Service | Stillprice", "Terms for using stillprice.com and the read-only Stillprice MCP server.", "2026-12-21")))

# ---- advertise
_adt = "Advertise, Sponsor or Get Your App Listed | Stillprice"
_add = "App makers: claim a $199/mo Founding Verified Sponsor slot, embed the free Pricing Verified by Stillprice badge, get listed for free, or submit a pricing correction."
page("advertise.html", _adt, _add,
 f"""<p class=eyebrow>( Advertise &amp; listings )</p><h1>Advertise or <em>get your app listed</em></h1><p class=lead>Stillprice is read by Shopify merchants comparing real monthly bills for AI support, search, recommendation, and email &amp; SMS apps.</p><!--/hero-->
<h2>Founding Verified Sponsor: $199/month</h2>
<div class=sponsor-featured>
<p class=eyebrow>Monthly sponsorship · clearly labelled "Sponsor"</p>
<div class=sponsor-price>$199 <span>/ month · month-to-month</span></div>
<p>A limited number of founding slots for Shopify AI app teams that want clearly labelled visibility in front of merchants comparing real monthly bills, without compromising editorial trust. Founding sponsors keep the $199/month rate for as long as their sponsorship runs without a break.</p>
<p><b>What's included</b></p>
<ul>
<li><b>Labelled placement:</b> A clearly labelled "Sponsor" placement on your relevant category hub and head-to-head comparison pages (Support, Search &amp; Recommendations, or Email &amp; SMS).</li>
<li><b>Weekly Ledger mention:</b> A clearly labelled "Sponsor" mention in <em>The Ledger</em>, our weekly newsletter on <a href="https://stillprice.substack.com" rel="noopener">Substack</a>.</li>
<li><b>Pricing Verified badge:</b> The embeddable "Pricing Verified by Stillprice" SVG badge (dark and light) with a direct link to your Stillprice pricing breakdown, plus an optional labelled official vendor note on your app's pricing page.</li>
<li><b>Priority re-checks:</b> When you tell us your published pricing changed, we re-check it first in that week's pass and log the move. The numbers still come only from your official public pricing page.</li>
<li><b>Numbers before you commit:</b> Current traffic and subscriber numbers are shared directly on request. Month-to-month; cancel anytime.</li>
</ul>
<p style="margin-bottom:0"><a class=btn href="mailto:ali@stillprice.com?subject=Stillprice%20Founding%20Verified%20Sponsor%20(%24199%2Fmo)">Ask about a Founding Verified Sponsor slot ($199/mo)</a><a class="btn alt" href="mailto:{S['contact']}?subject=Stillprice%20free%20listing%20%2F%20correction">Request a free listing or correction</a></p>
</div>
<div class=callout><b>Strict editorial independence.</b> Sponsorship never changes an app's prices, math, verdicts, or sort order. Every app on Stillprice is checked on the same hand-checked published numbers, every table is sorted strictly by estimated monthly cost, and every paid placement is clearly labelled "Sponsor" and listed on our <a href="disclosure.html">disclosure</a> page. Sponsorship is month-to-month; cancel anytime. Read our <a href="principles.html">principles</a>.</div>
<h2>Free for every app with public pricing</h2>
<div class=grid><div class=card><b>Free listing</b><p class=muted>Have a Shopify AI support, search, recommendation, or email &amp; SMS app with public pricing? Send us your pricing page URL. We list apps for free whenever the pricing is public.</p></div>
<div class=card><b>Pricing corrections</b><p class=muted>Changed your plans, limits, or overage rates? Send us the updated official page and we will re-check and log the move within a week.</p></div>
<div class=card><b>Embeddable Pricing Verified badge</b><p class=muted>Already listed on Stillprice? Pick your app on the <a href="verified-badge.html">Pricing Verified badge page</a> to copy your free HTML snippet, or expand the vendor badge box on your app's pricing page.</p></div></div>
<h2 id="verified-badge">Free "Pricing Verified by Stillprice" badge</h2>
<p class=muted>Every app with public pricing on Stillprice can embed our lightweight SVG badge on its own pricing page or footer for free, with no sponsorship or affiliate relationship required. The <a href="verified-badge.html">Pricing Verified badge page</a> explains what the badge means and gives you a copyable HTML snippet that links straight back to your verified cost breakdown.</p>
<div class="badge-previews">
<div class="badge-preview-tile"><span>Dark badge (/badges/pricing-verified.svg)</span><img src="/badges/pricing-verified.svg" alt="Pricing Verified by Stillprice" width="240" height="56"></div>
<div class="badge-preview-tile light-surface"><span>Light badge (/badges/pricing-verified-light.svg)</span><img src="/badges/pricing-verified-light.svg" alt="Pricing Verified by Stillprice" width="240" height="56"></div>
</div>
<p><a class="btn alt" href="verified-badge.html">Get your badge snippet</a></p>
<p class=muted>Not listed yet? <a href="mailto:{S['contact']}?subject=Stillprice%20free%20listing">Email us your public pricing page URL</a> and we will verify and add your app for free.</p>""",
 head=ld(webpage("advertise.html", _adt, _add, S["updated"]), crumbs(("Stillprice", "index.html"), ("Advertise", "advertise.html"))))

# ---- free calculator: live in-browser app (assets/calc.js mirrors calc.py) + email gate for the full breakdown
_capps=[dict(slug=a["slug"],name=a["name"],model=a["model"],params=a["params"],pricing_url=a["pricing_url"],checked=a.get("checked",S["updated"]),ai_billing=a.get("ai_billing","")) for a in A]
(O / "calc.js").write_text((R / "assets/calc.js").read_text())
_asof=min(x["checked"] for x in _capps)+" to "+max(x["checked"] for x in _capps)
_fct = "Free AI Support Cost Calculator for Shopify | Stillprice"
_fcd = f"Type in your monthly support conversations and see what {len(_capps)} AI support apps would bill you, cheapest first, with the math. Prices checked by hand."
page("free-calculator.html", _fct, _fcd,
 f"""<p class=eyebrow>( Free calculator )</p><h1>AI support <em>cost calculator</em></h1><p class=lead>Move the slider to your monthly support conversations. See what {len(_capps)} AI support apps would bill you, cheapest first, with the math shown.</p><!--/hero-->
<div class="calc box" data-track-event="calculator_interact" data-track-app="free-calculator"><div class=cin>
<label for=c-conv>Support conversations a month</label><div class=crange><input id=c-slide type=range min=50 max=10000 step=50 value=1000 aria-label="Conversations a month"><input id=c-conv type=number min=1 max=100000 value=1000 inputmode=numeric></div>
<div class=cpair><div><label for=c-seats>Agent seats</label><input id=c-seats type=number min=1 max=100 value=2 inputmode=numeric></div><div><label for=c-rate>Share handled by AI (%)</label><input id=c-rate type=number min=0 max=100 value={int(RATE*100)} inputmode=numeric></div></div></div>
<div id=c-head class=chead></div>
<div id=c-receipt-bar class=receipt-bar><label for=rc-app>Receipt app:</label><select id=rc-app aria-label="Choose app for receipt"></select><button id=rc-download type=button class="btn light sm" data-track-event="receipt_download" data-track-app="free-calculator">Download Real Bill Receipt (PNG)</button><button id=rc-copy type=button class="btn alt sm" data-track-event="receipt_copy" data-track-app="free-calculator">Copy Share Text</button><span id=rc-msg class=receipt-msg role=status aria-live=polite></span></div></div>
<div class="gate box" id=c-gate><h2 style="margin-top:0">Get the full breakdown and the weekly price check</h2><p>Enter your email to see every app's bill with the math, plus the spreadsheet. You will also get The Ledger, our free weekly email on Substack when prices change. Unsubscribe anytime.</p>
<form id=c-form class=cform novalidate><input id=c-email type=email required placeholder="you@store.com" autocomplete=email aria-label="Email"><button class="btn light" type=submit>Show the full breakdown <span class=arr>→</span></button></form><p id=c-err class=muted role=alert></p>
<p class=muted style="font-size:14px">Substack opens in a new tab to confirm your subscription. We never see or share your email beyond that.</p></div>
<div id=c-full><h2>Every app, cheapest first</h2><p class=muted>Tap an app to see the math. List prices, monthly billing unless noted. Prices checked by hand {_asof}. Not public means the vendor does not publish a price at that size.</p><div id=c-rows class=crows></div>
<p style="margin-top:18px"><a class="btn light" href="downloads/Stillprice-AI-Support-Cost-Calculator-LITE.xlsx" data-umami-event="lite-download" download>Download the spreadsheet <span class=arr>→</span></a></p></div>
<p class=muted>Assumes every AI touched conversation is billed (resolution based apps may bill less). Taxes, setup and add-ons not included. Dori bills per AI reply, so its row counts 1.6 AI replies per conversation (Dori's published average), not one reply per conversation; open its row to see the math. Spur bills 1 AI credit per AI reply; its row counts 1 AI reply per conversation, plus any extra user seats, and excludes AI actions, images and WhatsApp message charges. Vosaire bills per AI reply; its row assumes 2 AI replies for every conversation, regardless of the AI resolution percentage. Vosaire's team says there are no seat fees and that replies written by the store's team don't use AI replies; Meta's separate WhatsApp fees are excluded. See <a href="methodology.html">how we calculate</a>. Comparing email &amp; SMS? Try the <a href="klaviyo-cost-calculator.html">Klaviyo cost calculator</a>.</p>
<script>window.SP_APPS={json.dumps(_capps)};</script><script src="receipt.js" defer></script><script src="calc.js" defer></script>
""" + NEWS,
 head=ld({"@context": "https://schema.org", "@type": "WebApplication", "name": "Stillprice AI Support Cost Calculator", "applicationCategory": "BusinessApplication", "operatingSystem": "Web", "url": curl("free-calculator.html"), "description": _fcd, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "publisher": {"@type": "Organization", "name": "Stillprice", "url": S["base_url"] + "/"}}, crumbs(("Stillprice", "index.html"), ("Free calculator", "free-calculator.html"))))

# Stack Audit uses the shared site chrome.
page("stack-audit.html", "Stillprice Stack Audit | Shopify support and search app review",
     "A written review of your Shopify support and search apps. $149 USD regular price, fee waived for these first requests. Report emailed within 48 hours of complete stack details.",
     (R / "templates/stack-audit.html").read_text(),
     head='<link rel="stylesheet" href="stack-audit.css">')
(O / "stack-audit.css").write_text((R / "templates/stack-audit.css").read_text())
# Clean internal links on this page only; preserve shared newsletter/contact links.
_audit_path = O / "stack-audit.html"
_audit = re.sub(r'href="([a-z][a-z0-9-]*)\.html(#[^"]*)?"',
                lambda m: 'href="https://stillprice.com/' + ("" if m[1] == "index" else m[1]) + (m[2] or "") + '"', _audit_path.read_text())
_audit_path.write_text(_audit)

exec(open(R / "build_emailsms.py").read())  # Email & SMS category
exec(open(R / "build_priceindex.py").read())  # /price-index (December 2026 Shopify App Price Index)
exec(open(R / "build_mcp_page.py").read())  # /mcp (human-facing page for the read-only MCP server; needs node to read the tool schemas)
(O / "style.css").write_text(CSS)
(O / "favicon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="2" fill="#141310"/><rect x="7" y="9" width="18" height="2.6" rx="1.3" fill="#E6E3DC"/><rect x="7" y="14.7" width="11.5" height="2.6" rx="1.3" fill="#E6E3DC"/><rect x="7" y="20.4" width="14.5" height="2.6" rx="1.3" fill="#E6E3DC" fill-opacity=".55"/></svg>')
(O / "404.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Not found | Stillprice</title><meta name="robots" content="noindex"><link rel="icon" href="/favicon.svg" type="image/svg+xml">{FONTS}<link rel="stylesheet" href="/style.css">{ANALYTICS}</head><body><section class="hero"><div class="wrap"><p class="eyebrow">( 404 )</p><h1>Page not <em>found</em></h1><p style="margin:0"><a class="btn light" href="/">Go to the Stillprice comparison</a></p></div></section></body></html>')
# ---- /verified-badge: vendor badge page with an app picker
_vb_apps = []
for _p in sorted(O.glob("*-pricing.html")):
    if "-vs-" in _p.name: continue
    _t = _p.read_text()
    _m = re.search(r"data-badge-app='([^']+)'", _t)
    _n = re.search(r"badge for ([^<]*)</summary>", _t)
    if _m and _n:
        _vb_apps.append((_m.group(1), _n.group(1)))
_vb_apps.sort(key=lambda x: html.unescape(x[1]).lower())
assert len(_vb_apps) == 33, len(_vb_apps)
_vb_dark = S["base_url"] + "/badges/pricing-verified.svg"
_vb_light = S["base_url"] + "/badges/pricing-verified-light.svg"
def _vb_snip(slug, src):
    return f'<a href="{S["base_url"]}/{slug}-pricing" target="_blank" rel="noopener"><img src="{src}" alt="Pricing Verified by Stillprice" width="240" height="56"></a>'
_vb_default = "zipchat" if any(s == "zipchat" for s, _ in _vb_apps) else _vb_apps[0][0]
_vb_opts = "".join(
    f'<option value="{e(sl)}" data-url="{S["base_url"]}/{e(sl)}-pricing" data-dark="{e(_vb_snip(sl, _vb_dark))}" data-light="{e(_vb_snip(sl, _vb_light))}"' + (" selected" if sl == _vb_default else "") + f'>{nm}</option>'
    for sl, nm in _vb_apps)
_vb_list = " ".join(f'<a href="{e(sl)}-pricing.html">{nm}</a>' for sl, nm in _vb_apps)
_vbt = "Pricing Verified by Stillprice Badge for App Makers | Stillprice"
_vbd = "Embed the free Pricing Verified by Stillprice badge on your app's pricing page. Pick your app, copy the HTML snippet, and link to your hand-checked Stillprice breakdown."
page("verified-badge.html", _vbt, _vbd,
 f"""<p class=eyebrow>( For app makers )</p><h1>The Pricing Verified <em>badge</em></h1><p class=lead>A free badge for any app listed on Stillprice. It links merchants from your site to your hand-checked pricing breakdown on Stillprice.</p><!--/hero-->
<div class="badge-previews vb-previews">
<div class="badge-preview-tile"><span>Dark badge, on a dark page</span><a id=vb-link-dark href="{S['base_url']}/{_vb_default}-pricing"><img src="/badges/pricing-verified.svg" alt="Pricing Verified by Stillprice" width="240" height="56"></a></div>
<div class="badge-preview-tile light-surface"><span>Light badge, on a light page</span><a id=vb-link-light href="{S['base_url']}/{_vb_default}-pricing"><img src="/badges/pricing-verified-light.svg" alt="Pricing Verified by Stillprice" width="240" height="56"></a></div>
</div>
<p class=muted>Files: <a href="/badges/pricing-verified.svg">pricing-verified.svg</a> (dark) and <a href="/badges/pricing-verified-light.svg">pricing-verified-light.svg</a> (light). Both are 240 × 56 SVG.</p>
<h2>What "Pricing Verified" means</h2>
<ul>
<li><b>Hand-checked against your official pricing page.</b> We read each app's official public pricing page by hand and link it as the source, with the date we checked it.</li>
<li><b>Re-checked weekly.</b> Every listed app's pricing page is read again each week, and changes are logged on <a href="price-moves.html">price moves</a> and the <a href="changelog.html">change log</a>.</li>
<li><b>The same sample-store method as every other app.</b> We price a small, medium and large store with the same assumptions used for every app in the category, and show the math. See <a href="methodology.html">how we calculate</a>.</li>
<li><b>Free for any listed app.</b> The badge costs nothing and needs no sponsorship or affiliate relationship.</li>
<li><b>No pay-for-placement.</b> The badge does not change an app's prices, verdict, or position in any table. Tables are sorted by estimated monthly cost.</li>
</ul>
<p class=muted>The badge says we checked the published prices. It is not an endorsement of an app, and prices can change after the date shown.</p>
<h2>Copy your embed snippet</h2>
<div class="badge-embed vb-picker" data-badge-app="{_vb_default}">
<div class="badge-embed-body" style="margin-top:0;padding-top:0;border-top:0">
<div class="vb-select"><label for=vb-app>Your app</label><select id=vb-app aria-label="Choose your app">{_vb_opts}</select></div>
<p class=muted>The snippet links to <a id=vb-dest href="{S['base_url']}/{_vb_default}-pricing">{S['base_url']}/{_vb_default}-pricing</a>.</p>
<pre class='badge-code-wrap'><code class='badge-code'>{e(_vb_snip(_vb_default, _vb_dark))}</code></pre>
<div class='badge-actions'>
<button type='button' class='btn sm' data-track-event='badge_copy' data-track-app='{_vb_default}' data-track-variant='dark' data-copy-code='{e(_vb_snip(_vb_default, _vb_dark))}'>Copy dark badge HTML</button>
<button type='button' class='btn alt sm' data-track-event='badge_copy' data-track-app='{_vb_default}' data-track-variant='light' data-copy-code='{e(_vb_snip(_vb_default, _vb_light))}'>Copy light badge HTML</button>
<span class='badge-msg' role='status' aria-live='polite'></span>
</div>
<p class=muted style='margin-top:12px'>Paste it into your pricing page or footer. Use the dark badge on dark backgrounds and the light badge on light backgrounds. Please link the badge to your Stillprice pricing page, and do not change the badge image.</p>
</div></div>
<noscript><p class=muted>The app picker needs JavaScript. Each app's pricing page also has its own snippet in the "For vendors" box: {_vb_list}</p></noscript>
<h2>Not listed, or want a custom check?</h2>
<p>If your app is not on Stillprice yet, email <a href="mailto:ali@stillprice.com?subject=Stillprice%20free%20listing">ali@stillprice.com</a> with your public pricing page URL and we will check it and list your app for free. If you want us to check a plan or billing detail that our standard sample stores do not cover, email <a href="mailto:ali@stillprice.com?subject=Stillprice%20custom%20pricing%20check">ali@stillprice.com</a> and tell us what you need.</p>
<p>Want a clearly labelled "Sponsor" placement as well? See the <a href="advertise.html">Founding Verified Sponsor slot</a>.</p>""",
 head=ld(webpage("verified-badge.html", _vbt, _vbd, S["updated"]), crumbs(("Stillprice", "index.html"), ("Advertise", "advertise.html"), ("Pricing Verified badge", "verified-badge.html"))))

(O / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{S['base_url']}/{'' if p=='index.html' else p[:-5]}</loc><lastmod>{S['updated']}</lastmod></url>\n" for p in PAGES) + "</urlset>\n")
(O / "sitemap.txt").write_text("".join(f"{S['base_url']}/{'' if p=='index.html' else p[:-5]}\n" for p in PAGES))
# ---- llms.txt for LLM crawlers
_llms = [
    "# Stillprice",
    "",
    "> Independent pricing directory and cost calculators for Shopify AI apps (Customer Support, Search & Recommendations, and Email & SMS). Every price is read by hand from official vendor pricing pages and computed at three standardized store sizes (Small, Medium, Large) with dated sources and full math.",
    "",
    f"Last updated: {S['updated']}",
    "",
    "## Editorial Rules & Disclosures",
    "- Official pricing links go directly to the vendor with no affiliate code added.",
    "- Current affiliates: Gorgias (since 18 Oct 2026), Searchanise (since 24 Oct 2026) and Omnisend (since 22 Dec 2026). Affiliate status never changes prices, math, verdicts, or sort order.",
    "- Merrows, Aide and Dori were listed at their founders' request and are not affiliates.",
    "- Emailwish listing requested by Emailwish's team. Emailwish is not an affiliate.",
    "- Listing requested by Spur's team. Spur is not an affiliate.",
    "- Listing requested by Vosaire's team. Vosaire is not an affiliate.",
    "- Unpublished prices are marked 'Not public' rather than estimated.",
    "",
    "## Key Hubs & Calculators",
    f"- [Home]({S['base_url']}/): Overview and cheapest seven support apps for a medium store",
    f"- [Shopify AI Support Apps]({S['base_url']}/shopify-ai-support-apps): All {len(A)} support apps compared",
    f"- [Shopify AI Search & Recommendation Apps]({S['base_url']}/shopify-ai-search-apps): All {len(SA)} search and recommendation apps compared",
    f"- [Shopify AI Email & SMS Apps]({S['base_url']}/shopify-ai-email-sms-apps): Klaviyo, Omnisend, Postscript, and Emailwish compared",
    f"- [Free AI Support Cost Calculator]({S['base_url']}/free-calculator): Interactive calculator for {len(A)} support apps",
    f"- [Klaviyo Cost Calculator]({S['base_url']}/klaviyo-cost-calculator): Interactive calculator for Klaviyo vs Omnisend vs Postscript",
    f"- [Essays & The Ledger]({S['base_url']}/essays): Deep-dive pricing analyses and newsletter archive",
    f"- [Price Moves]({S['base_url']}/price-moves): Dated log of verified vendor price changes",
    f"- [Shopify App Price Index (December 2026)]({S['base_url']}/price-index): Real small, medium and large monthly bills for all 33 tracked Shopify AI apps, free to cite",
    f"- [Stillprice MCP Server]({S['base_url']}/mcp): Free, read-only MCP server (endpoint {S['base_url']}/api/mcp, no API key) with verified pricing for {len(A)+len(SA)+4} Shopify apps; connect Claude, Cursor, ChatGPT or any MCP client",
    f"- [Methodology]({S['base_url']}/methodology): Store sizes, assumptions, and formulas",
    f"- [Disclosure]({S['base_url']}/disclosure): Affiliate and editorial independence policy",
    "",
    f"- [Advertise & Vendor Badge]({S['base_url']}/advertise): $199/mo Founding Verified Sponsor slot and free embeddable Pricing Verified by Stillprice SVG badge",
    f"- [Pricing Verified Badge]({S['base_url']}/verified-badge): Free embeddable Pricing Verified by Stillprice SVG badge (dark and light) with a copyable HTML snippet for each listed app",
    "",
    "## Alternatives Pages",
    f"- [Gorgias Alternatives]({S['base_url']}/gorgias-alternatives)",
    f"- [Tidio Alternatives]({S['base_url']}/tidio-alternatives)",
    f"- [Zendesk Alternatives]({S['base_url']}/zendesk-alternatives)",
    f"- [Intercom Fin Alternatives]({S['base_url']}/intercom-fin-alternatives)",
    f"- [Klaviyo Alternatives]({S['base_url']}/klaviyo-alternatives)",
    f"- [Omnisend Alternatives]({S['base_url']}/omnisend-alternatives)",
    f"- [Postscript Alternatives]({S['base_url']}/postscript-alternatives)",
    f"- [Rebuy Alternatives]({S['base_url']}/rebuy-alternatives)",
    f"- [LimeSpot Alternatives]({S['base_url']}/limespot-alternatives)",
    f"- [Nosto Alternatives]({S['base_url']}/nosto-alternatives)",
    f"- [Searchanise Alternatives]({S['base_url']}/searchanise-alternatives)",
    f"- [Klevu Alternatives]({S['base_url']}/klevu-alternatives)",
    f"- [Boost AI Search Alternatives]({S['base_url']}/boost-ai-search-alternatives)",
    "",
    "## AI Support Apps (Small 200 / Medium 1,000 / Large 4,000 conv/mo, 50% AI)",
]
_ik = next(i for i, l in enumerate(_llms) if l.startswith("- [Klaviyo Cost Calculator]"))
_llms.insert(_ik + 1, f"- [Shopify SMS Marketing Cost per Text]({S['base_url']}/shopify-sms-marketing-cost-per-text): Klaviyo vs Omnisend vs Postscript SMS line and cost per 1,000 texts at 3,000 / 18,000 / 90,000 US texts a month")
_ix = next(i for i, l in enumerate(_llms) if l.startswith("## AI Support Apps"))
_llms[_ix:_ix] = (["## Comparison Pages (head-to-head monthly cost at three store sizes)"]
    + [f"- [{short(BY[x])} vs {short(BY[y])} pricing]({S['base_url']}/{cslug(x, y)[:-5]})" for x, y in COMPS]
    + [f"- [{sshort(SBY[x])} vs {sshort(SBY[y])} pricing]({S['base_url']}/{cslug(x, y)[:-5]})" for x, y in SCOMPS]
    + [f"- [{ENAME[x]} vs {ENAME[y]} pricing]({S['base_url']}/{ecs(x, y)[:-5]})" for x, y in ECOMPS] + [""])
for _a in ordered:
    _llms.append(f"- [{_a['name']}]({S['base_url']}/{_a['slug']}-pricing): Small {money(_a['est'][0])}, Medium {money(_a['est'][1])}, Large {money(_a['est'][2])} (checked {_a['checked']})" + (" Listing requested by Spur's team. Spur is not an affiliate." if _a['slug'] == "spur" else (" Listing requested by Vosaire's team. Vosaire is not an affiliate. Assumes 2 AI replies for every conversation. According to Vosaire's team, Vosaire also works as a helpdesk with up to 20 team members at no extra cost and no seat fees; Meta's WhatsApp fees are separate." if _a['slug'] == "vosaire" else "")))
_llms += ["", "## AI Search & Recommendation Apps (Small / Medium / Large store)"]
for _a in sordered:
    _llms.append(f"- [{_a['name']}]({S['base_url']}/{_a['slug']}-pricing): Small {smoney(_a['est'][0])}, Medium {smoney(_a['est'][1])}, Large {smoney(_a['est'][2])} (checked {_a['checked']})")
_llms += [
    "",
    "## AI Email & SMS Apps (Small 2.5k / Medium 15k / Large 75k contacts)",
    f"- [Klaviyo]({S['base_url']}/klaviyo-pricing): Small {em(KL[0]['total'])}, Medium {em(KL[1]['total'])}, Large {em(KL[2]['total'])} (Email + US SMS, checked {K['checked']})",
    f"- [Omnisend]({S['base_url']}/omnisend-pricing): Small {em(OL[0]['total'])}, Medium {em(OL[1]['total'])}, Large {em(OL[2]['total'])} (Pro + US SMS, checked {OM['checked']})",
    f"- [Postscript]({S['base_url']}/postscript-pricing): Small {em(PL[0]['Starter']['total'])}, Medium {em(PL[1]['Starter']['total'])}, Large {em(PL[2]['Starter']['total'])} (SMS only, checked {PS['checked']})",
    f"- [Emailwish]({S['base_url']}/emailwish-pricing): Small {em(EWL[0]['total'])}, Medium {em(EWL[1]['total'])}, Large {em(EWL[2]['total'])} (Email only, checked {EW['checked']}). Large store is {em(EWC[2]['total'])} if the contact limits on Emailwish's own pricing page apply. Listing requested by Emailwish's team.",
    "",
    "## Latest Essays",
]
for _x in ES:
    _llms.append(f"- [{_x['title']}]({S['base_url']}/{efn(_x)[:-5]}) ({_x['date']})")
_LI = [i for i in ESS["issues"] if i.get("slug")]
if _LI:
    _llms += ["", "## Latest Issues of The Ledger on Stillprice"]
    for _i in _LI:
        _llms.append(f"- [{_i['title']}]({S['base_url']}/{lfn(_i)[:-5]}) ({_i['date']}; also on Substack: {_i['substack']})")
(O / "llms.txt").write_text("\n".join(_llms) + "\n")
(O / "robots.txt").write_text(
    "User-agent: GPTBot\nAllow: /\n\n"
    "User-agent: OAI-SearchBot\nAllow: /\n\n"
    "User-agent: ClaudeBot\nAllow: /\n\n"
    "User-agent: PerplexityBot\nAllow: /\n\n"
    "User-agent: Google-Extended\nAllow: /\n\n"
    "User-agent: *\nAllow: /\n\n"
    f"Sitemap: {S['base_url']}/sitemap.xml\n"
    f"Sitemap: {S['base_url']}/sitemap.txt\n"
)
(O / ".nojekyll").write_text("")
print("built", len(PAGES), "pages")

# Shared design assets are sources, not disposable generated output.
import shutil
for asset in ("stillprice-logo-512.png", "table-sizes.js", "track.js", "receipt.js", "og-default.jpg", "hero-statue.jpg"):
    shutil.copyfile(R / "assets" / asset, O / asset)
ess_dir = R / "assets" / "essays"
if ess_dir.is_dir():
    for img in sorted(ess_dir.iterdir()):
        if img.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
            shutil.copyfile(img, O / img.name)
badges_dir = R / "assets" / "badges"
if badges_dir.is_dir():
    out_badges = O / "badges"
    out_badges.mkdir(exist_ok=True)
    for bfile in sorted(badges_dir.iterdir()):
        if bfile.suffix.lower() == ".svg":
            shutil.copyfile(bfile, out_badges / bfile.name)
