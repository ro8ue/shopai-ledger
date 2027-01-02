"""Cost models. Each returns dict(total, plan, math) for a store size, or total=None if not public."""
import math as M
def m(x):
    s = f"{x:,.2f}"
    return "$" + (s[:-3] if s.endswith(".00") else s)

def cheapest(opts):
    opts = [o for o in opts if o["total"] is not None]
    return min(opts, key=lambda o: o["total"])

def gorgias(p, conv, seats, ai):
    opts = []
    for name, base, tix, over, incl_ai in p["plans"]:
        extra_t = max(0, conv - tix); extra_ai = max(0, ai - incl_ai)
        t = base + extra_t * over + extra_ai * p["ai_unit"]
        lines = [f"{name} plan {m(base)}/mo (includes {tix:,} tickets, {incl_ai} AI interactions)",
                 f"Tickets: {conv:,} (AI-handled ones count as tickets too) → {extra_t:,} over × {m(over)} = {m(extra_t*over)}",
                 f"AI interactions: {ai:,} − {incl_ai} included = {extra_ai:,} × {m(p['ai_unit'])} = {m(extra_ai*p['ai_unit'])}"]
        opts.append(dict(total=t, plan=name, math=lines))
    o = cheapest(opts); o["math"].append(f"Cheapest plan at this size: {o['plan']}, for {m(o['total'])}/mo in total. Above your included AI allowance, Gorgias lists {m(p['ai_overage_note'])} per interaction.")
    return o

def tidio(p, conv, seats, ai):
    for cap, price, name in p["shared"]:
        if conv <= cap:
            return dict(total=price, plan=f"{name} ({cap:,} conversations)",
                math=[f"Lyro and your team share one quota: all {conv:,} conversations count, AI and human together",
                      f"Smallest quota that fits: {cap:,} conversations on {name} → {m(price)}/mo (monthly billing; annual billing is 2 months free)",
                      f"Total {m(price)}/mo"])
    top = p["shared"][-1]
    return dict(total=None, plan="Plus (quote)",
        math=[f"Needs about {conv:,} conversations a month, AI and human together.",
              f"Tidio's public quotas stop at {top[0]:,} conversations ({m(top[1])}/mo). Above that, Plus is from {m(p['plus_from'])}/mo plus usage, and the usage rates are not public. Not public, check site."])

def intercom(p, conv, seats, ai):
    s = seats * p["seat"]; f = ai * p["fin"]
    return dict(total=s+f, plan=f"Essential × {seats} seat{'s' if seats>1 else ''} + Fin",
        math=[f"Seats: {seats} × {m(p['seat'])} (monthly) = {m(s)}", f"Fin outcomes: {ai:,} × {m(p['fin'])} = {m(f)}",
              f"Total {m(s+f)}/mo. Outcomes can exceed full resolutions, since a handoff via a Fin workflow also counts."])

def zendesk(p, conv, seats, ai):
    s = seats * p["seat"]; inc = seats * p["incl_per_seat"]; ex = max(0, ai - inc); u = ex * p["payg"]
    return dict(total=s+u, plan=f"Suite Team × {seats} + pay-as-you-go resolutions",
        math=[f"Seats: {seats} × {m(p['seat'])} (monthly) = {m(s)}", f"Automated resolutions: {ai:,} − {inc} included = {ex:,} × {m(p['payg'])} = {m(u)}",
              f"Total {m(s+u)}/mo. With committed resolutions at {m(p['committed'])}: {m(s + ex*p['committed'])}/mo."])

def hubspot(p, conv, seats, ai):
    s = seats * p["seat"]; ex = max(0, ai - p["incl_res"]); u = ex * p["unit"]
    return dict(total=s+u, plan=f"Professional × {seats} seat{'s' if seats>1 else ''}",
        math=[f"Seats: {seats} × {m(p['seat'])} (monthly) = {m(s)}", f"Resolutions: {ai:,} − ~{p['incl_res']} covered by 3,000 included credits = {ex:,} × {m(p['unit'])} = {m(u)}",
              f"Total {m(s+u)}/mo, plus {m(p['onboarding'])} one-time onboarding."])

def free(p, conv, seats, ai):
    return dict(total=0, plan="Free", math=["Free app, no usage fee listed. $0/mo."])

def richpanel(p, conv, seats, ai):
    s = seats * p["seat"]; use = conv * p["per_conv"]; a = max(p["ai_min"], use)
    return dict(total=s+a, plan=f"{seats} helpdesk seat{'s' if seats>1 else ''} + AI meter",
        math=[f"Seats: {seats} × {m(p['seat'])} (monthly) = {m(s)}", f"AI: {conv:,} AI-handled conversations × ~{m(p['per_conv'])} = {m(use)}; minimum {m(p['ai_min'])} → {m(a)}",
              f"Total ≈ {m(s+a)}/mo (approximate: AI cost depends on tokens)."])

def reamaze(p, conv, seats, ai):
    s = seats * p["seat"]; inc = seats * p["incl_per_seat"]; ex = max(0, ai - inc); u = ex * p["unit"]
    return dict(total=s+u, plan=f"Basic × {seats} user{'s' if seats>1 else ''}",
        math=[f"Users: {seats} × {m(p['seat'])} = {m(s)}", f"AI resolutions: {ai:,} − {inc} included = {ex:,} × {m(p['unit'])} = {m(u)}", f"Total {m(s+u)}/mo"])

def freshdesk(p, conv, seats, ai):
    s = seats * p["seat"]; packs = M.ceil(conv / p["pack_size"]); u = packs * p["pack"]
    return dict(total=s+u, plan=f"Growth × {seats} (annual) + session packs",
        math=[f"Seats: {seats} × {m(p['seat'])} (annual billing) = {m(s)}", f"AI sessions: {conv:,} AI-handled conversations → {packs} packs × {m(p['pack'])} = {m(u)}", f"Total {m(s+u)}/mo"])

def zipchat(p, conv, seats, ai):
    for name, price, cap in p["plans"]:
        if conv <= cap:
            return dict(total=price, plan=name, math=[f"{conv:,} conversations fits {name} (~{cap:,} conversations) → {m(price)}/mo (monthly billing)"])
    return dict(total=p["scale_plus_annual"], plan="Scale Plus (annual)", math=[f"{conv:,} conversations exceeds Scale (~2,500). Scale Plus covers ~6,000 → {m(p['scale_plus_annual'])}/mo billed annually (monthly-billing price not public)."])

def siena(p, conv, seats, ai):
    if p.get("platform") is None:
        return dict(total=None, plan="Quote only",
            math=["Siena no longer publishes prices. Its pricing page is a quote form (Siena OS per ticket, your agents, deployment), with no dollar figures. Not public, check site."])
    u = ai * p["unit"]
    return dict(total=p["platform"] + u, plan="Platform + automation pack",
        math=[f"Platform fee {m(p['platform'])}", f"Automated tickets: {ai:,} × {m(p['unit'])} = {m(u)}", f"Total {m(p['platform']+u)}/mo + support/implementation (not public)"])

def chatty(p, conv, seats, ai):
    opts = []
    for name, price, cap in p["plans"]:
        ex = max(0, conv - cap); t = price + ex * p["unit"]
        opts.append(dict(total=t, plan=name, math=[f"{name} {m(price)} includes {cap:,} AI conversations; {ex:,} extra × {m(p['unit'])} = {m(ex*p['unit'])} → {m(t)}"]))
    o = cheapest(opts); o["math"].append(f"Cheapest plan at this size: {o['plan']}, for {m(o['total'])}/mo in total"); return o

def helpcenter(p, conv, seats, ai):
    opts = []
    for name, price, cap, over in p["plans"]:
        ex = max(0, conv - cap); t = price + ex * over
        opts.append(dict(total=t, plan=name, math=[f"{name} {m(price)} includes {cap:,} tickets; {ex:,} extra × {m(over)} = {m(ex*over)} → {m(t)}"]))
    o = cheapest(opts); o["math"].append(f"Cheapest plan at this size: {o['plan']}, for {m(o['total'])}/mo in total (no AI agent, AI FAQs only)"); return o

MODELS = dict(gorgias=gorgias, tidio=tidio, intercom=intercom, zendesk=zendesk, hubspot=hubspot, free=free, richpanel=richpanel,
              reamaze=reamaze, freshdesk=freshdesk, zipchat=zipchat, siena=siena, chatty=chatty, helpcenter=helpcenter)

def aide(p, conv, seats, ai):
    replies = conv
    opts = []
    for row in p["plans"]:
        name, price, included = row[0], row[1], row[2]
        over_rate = row[3] if len(row) > 3 else 0
        over_cap = row[4] if len(row) > 4 else 0
        extra = max(0, replies - included)
        extra_cost = extra * over_rate
        if extra == 0:
            opts.append(dict(total=price, plan=name, math=[f"{replies:,} conversations, assuming at least one AI reply each, fits {name} ({included:,} AI replies/mo included) → {m(price)}/mo (monthly billing, no seat fees)"]))
            continue
        if not over_rate or extra_cost > over_cap + 1e-9:
            continue
        total = price + extra_cost
        opts.append(dict(total=total, plan=name, math=[
            f"{name} {m(price)}/mo includes {included:,} AI replies",
            f"{replies:,} conversations, assuming at least one AI reply each → {extra:,} extra × {m(over_rate)} = {m(extra_cost)}",
            f"Total {m(price)} + {m(extra_cost)} = {m(total)}/mo (monthly billing, no seat fees). Extra replies cap at {m(over_cap)}/mo, then AI pauses."
        ]))
    if not opts:
        return dict(total=None, plan="Above published paid caps", math=["This many AI replies is above the published paid plans and their extra reply caps."])
    o = cheapest(opts)
    if len(opts) > 1:
        o["math"] = list(o["math"]) + [f"Cheapest plan at this size: {o['plan']}, for {m(o['total'])}/mo in total"]
    return o
MODELS["aide"] = aide

def merrows(p, conv, seats, ai):
    credits = conv  # chat/email only: 1 credit per conversation the AI resolves or hands off; we assume every conversation is billed
    opts = []
    for name, price, included, over_rate in p["plans"]:
        extra = max(0, credits - included)
        if extra == 0:
            opts.append(dict(total=price, plan=name, math=[f"{conv:,} chat or email conversations at 1 credit each = {credits:,} credits, which fits {name} ({included:,} credits/mo included) → {m(price)}/mo (monthly billing, no seat fees, chat and email only)"]))
            continue
        if not over_rate:
            continue  # Free pauses at its allowance, with no overage
        extra_cost = extra * over_rate
        total = price + extra_cost
        opts.append(dict(total=total, plan=name, math=[
            f"{name} {m(price)}/mo includes {included:,} credits",
            f"{conv:,} chat or email conversations at 1 credit each = {credits:,} credits → {extra:,} extra × {m(over_rate)} = {m(extra_cost)}",
            f"Total {m(price)} + {m(extra_cost)} = {m(total)}/mo (monthly billing, no seat fees, chat and email only)."]))
    if not opts:
        return dict(total=None, plan="Above published paid plans", math=["This volume is above the published paid plans. Enterprise is quoted."])
    o = cheapest(opts)
    if len(opts) > 1:
        o["math"] = list(o["math"]) + [f"Cheapest plan at this size: {o['plan']}, for {m(o['total'])}/mo in total"]
    return o
MODELS["merrows"] = merrows

def dori(p, conv, seats, ai):
    # Dori bills per AI reply, not per conversation. Dori's pricing page gives its average as 1.6 AI replies per chat,
    # so each support conversation counts as 1.6 AI replies. Flat plans, no overage: the cheapest plan whose allowance fits.
    ratio = p["replies_per_chat"]
    replies = round(conv * ratio, 6)
    r_txt = f"{replies:,.1f}".rstrip("0").rstrip(".")
    for name, price, included in p["plans"]:
        if replies <= included:
            return dict(total=price, plan=name, math=[
                f"{conv:,} conversations × {ratio} AI replies per chat (Dori's published average) = {r_txt} AI replies",
                f"{r_txt} AI replies fits {name} ({included:,} AI replies/mo included) → {m(price)}/mo (monthly billing, flat plan, no overage, no seat fees)"])
    top = p["plans"][-1]
    return dict(total=None, plan="Enterprise (custom)", math=[
        f"{conv:,} conversations × {ratio} AI replies per chat (Dori's published average) = {r_txt} AI replies, above {top[0]} ({top[2]:,} AI replies/mo). Enterprise is a custom flat price. Not public, check site."])
MODELS["dori"] = dori
def spur(p, conv, seats, ai):
    # Spur bills 1 credit per AI reply plus credits for AI actions and images; no average is published.
    # Count one AI reply for every conversation, as for other per-reply apps.
    opts = []
    excluded = False
    for name, price, included, incl_seats in p["plans"]:
        missing = max(0, conv - included)
        packs = -(-missing // p["credit_pack"])
        if packs > p["max_packs"]:
            excluded = True
            continue
        disc = next((rate for minimum, rate in p["bulk_discounts"] if packs >= minimum), 0)
        credit_cost = round(packs * p["credit_pack_price"] * (1 - disc) + 1e-9, 2) if packs else 0
        extra_seats = max(0, seats - incl_seats)
        seat_cost = extra_seats * p["extra_seat"]
        total = round(price + credit_cost + seat_cost, 2)
        lines = [f"{name} {m(price)}/mo includes {included:,} AI credits and {incl_seats} user seats",
                 f"{conv:,} conversations × 1 AI reply = {conv:,} AI credits; AI actions and images not included"]
        if packs:
            dtxt = f" less {int(round(disc*100))}% bulk discount" if disc else ""
            lines.append(f"{missing:,} credits over → {packs:,} pack{'' if packs == 1 else 's'} of {p['credit_pack']:,} × {m(p['credit_pack_price'])}{dtxt} = {m(credit_cost)}")
        else:
            lines.append("Fits the included monthly AI credits")
        if extra_seats:
            lines.append(f"Extra user seats: {extra_seats} × {m(p['extra_seat'])} = {m(seat_cost)}")
        else:
            lines.append(f"{seats} user seat{'' if seats == 1 else 's'}: included")
        lines.append(f"Total {m(total)}/mo (monthly billing, excludes WhatsApp message charges)")
        opts.append(dict(total=total, plan=name, math=lines))
    if not opts:
        return dict(total=None, plan="Above published credit calculator", math=[f"{conv:,} conversations need more extra AI credits than Spur's published calculator shows (up to {p['max_packs']*p['credit_pack']:,}). Not confirmed, check site."])
    o = cheapest(opts)
    o["math"] = list(o["math"]) + [f"Cheapest plan at this size: {o['plan']}, for {m(o['total'])}/mo in total"]
    return o
MODELS["spur"] = spur
def vosaire(p, conv, seats, ai):
    # Shopify App Store plans are measured in AI replies. Vosaire publishes no average there;
    # Stillprice assumes the AI answers every conversation with 2 replies.
    ratio = p["replies_per_chat"]
    replies = round(conv * ratio, 6)
    c_txt = f"{conv:,}".removesuffix(".0") if isinstance(conv, float) and conv.is_integer() else f"{conv:,}"
    r_txt = f"{replies:,}".removesuffix(".0") if isinstance(replies, float) and replies.is_integer() else f"{replies:,}"
    lead = f"{c_txt} conversations × {ratio} AI replies per conversation (Stillprice assumption for every conversation) = {r_txt} AI replies"
    for name, price, included in p["plans"]:
        if replies <= included:
            return dict(total=price, plan=name, math=[lead,
                f"{r_txt} AI replies fits {name} ({included:,} AI replies/mo included) → {m(price)}/mo (monthly billing, plan price only, no seat fees; excludes Meta's WhatsApp fees)"])
    top = p["plans"][-1]
    return dict(total=None, plan="Above published plans", math=[
        f"{lead}, above {top[0]} ({top[2]:,} AI replies/mo). According to Vosaire's team, Pro is Vosaire's largest Shopify plan today."])
MODELS["vosaire"] = vosaire
