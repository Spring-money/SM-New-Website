"""The pricing page and every price shown elsewhere on the site. All prices, plan limits, comparison rows and the two
display switches (SHOW_ROLLOUT_TAGS, SHOW_COMPETITOR) live in _pricing.json."""
import json, os
from html import escape
from _shell import ROOT, GIT

with open(os.path.join(ROOT, "_pricing.json"), encoding="utf-8") as f:
    DATA = json.load(f)
C, TIERS, COMPARISON = DATA["config"], DATA["tiers"], DATA["comparison"]
SHOW_MARKET, SHOW_ROLLOUT = C["SHOW_COMPETITOR"], C["SHOW_ROLLOUT_TAGS"]
PLAN_KEYS = ["base", "growth", "growthPlus", "enterprise"]

def inr(n):
    s = str(int(round(n)))
    head, tail = s[:-3], s[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join(parts + [tail])

def market_year(aum):
    """Same rule as marketYear() in pricing.js."""
    return C["MARKET_FLAT"] + sum((min(aum, hi) - lo) * per_cr for lo, hi, per_cr in C["MARKET_SLABS"] if aum > lo)

# A price edit must not leave the comparison table or the benchmark behind.
_text = json.dumps(COMPARISON, ensure_ascii=False)
for _n in (C["BASE_MIN"], C["GROWTH_YEAR"] / 12, C["PLUS_YEAR"] / 12, C["ENT_YEAR"] / 12, C["BRANDED_APP_GROWTH"], C["EXTRA_SEAT_YEAR"] / 12,
           C["GROWTH_YEAR"] * (1 - C["YEARLY_DISCOUNT"]), C["PLUS_YEAR"] * (1 - C["YEARLY_DISCOUNT"])):
    assert inr(_n) in _text, f"{inr(_n)} is in config but not in the comparison rows of _pricing.json"
for _aum, _price in DATA["marketBenchmarkAnnualByAumCr"].items():
    assert market_year(int(_aum)) == _price, f"market benchmark at {_aum} Cr"

GROWTH_M, PLUS_M, ENT_M = inr(C["GROWTH_YEAR"] / 12), inr(C["PLUS_YEAR"] / 12), inr(C["ENT_YEAR"] / 12)
OFF = f'{C["YEARLY_DISCOUNT"]:.0%}'
ESCALATION = f'{C["PLUS_ESCALATION"]:.0%}'
PRICE_ANSWER = (f'Manthan has four plans. Base is {inr(C["BASE_MIN"])} a year or 1 bps (0.01%) of AUM a year, whichever is higher. '
                f'Growth is {GROWTH_M} a month and Growth Plus is {PLUS_M} a month, both flat. Enterprise starts at {ENT_M} a month. '
                f'Growth Plus list price rises {ESCALATION} a year. Prices exclude GST.')

# ------------------------------------------------------------------ plan cards
def flat_price(year):
    offer = year * (1 - C["YEARLY_DISCOUNT"])
    return (f'<div data-bill="yearly"><p class="px-price"><s><span class="sr">List price </span>{inr(year / 12)}</s> <b><span class="sr">Offer price </span>{inr(offer / 12)}</b> <span>a month</span></p>'
            f'<p class="px-sub">Flat. {inr(offer)} billed yearly with the offer.</p></div>'
            f'<div data-bill="monthly" hidden><p class="px-price"><b>{inr(year / 12)}</b> <span>a month</span></p>'
            '<p class="px-sub">Flat, billed monthly. No AUM-linked charges.</p></div>')

def plan(i, price, features, cta, trial="", pick=False):
    aum, clients = (r[PLAN_KEYS[i]] for r in COMPARISON[0]["rows"])
    low = lambda s: s[0].lower() + s[1:]
    fit = f"AUM {aum} · {low(clients)} clients" if i < 3 else f"AUM or AUA {low(aum)} · {low(clients)} clients"
    return (f'<article class="px-plan{" pick" if pick else ""}">' + ('<span class="px-tag">Most complete</span>' if pick else "")
            + f'<h2 class="h3-serif">{TIERS[i]}</h2><p class="px-fit">{fit}</p>{price}<ul>' + "".join(f"<li>{x}</li>" for x in features) + "</ul>"
            + (f'<p class="px-trial">{trial}</p>' if trial else "")
            + f'<a class="btn {"btn-primary" if pick else "btn-ghost"}" href="{GIT}">{cta}</a></article>')

def plans():
    return (plan(0, f'<div><p class="px-price"><b>{inr(C["BASE_MIN"])}</b> <span>a year</span></p><p class="px-sub">or 1 bps of AUM a year, whichever is higher. Billed yearly.</p></div>',
        ["Client records, onboarding, KYC, e-sign and risk profiling", "Mutual fund accounts, orders, SIPs and mandates", "RTA reconciliation, CAS imports and valuations",
         "Client reports, calculators and mutual fund research", "Investor portal and the common Manthan mobile app", "CRM with 50 active leads a month", "3 AI seats, standard usage"],
        "Start with Base", "Growth features free for your first 3 months")
      + plan(1, flat_price(C["GROWTH_YEAR"]),
        ["Everything in Base, on dedicated hosting", "Equity: stock portfolios, imports, operations and reports", "Advice Centre, goal planning and client reviews",
         "Task Centre, Meeting Centre and AI meeting transcripts", "Scheduled transactions: SIP Desk and SIP Recovery", "Full CRM, chat, email and SMS",
         "Brokerage, fee invoicing, HRMS and business reports", "5 AI seats at 3× usage", "Opt in for a custom-made mobile app"],
        "Choose Growth", "Growth Plus features free for your first 3 months")
      + plan(2, flat_price(C["PLUS_YEAR"]),
        ["Everything in Growth", "Tax optimiser, insurance gap and asset buckets", "Adviser productivity and the rules builder", "WhatsApp and call campaigns, unlimited leads",
         "Household graph, NRI desk and your own onboarding design", "All asset classes, sub-brokers and multi-city", "Spring Sense for your investors; 15 AI seats at 5× usage",
         "Custom-made mobile app included", "Integrations, 200 customisation hours, priority support"],
        "Choose Growth Plus", pick=True)
      + plan(3, f'<div><p class="px-price"><span>from</span> <b>{ENT_M}</b> <span>a month</span></p><p class="px-sub">Final price depends on scope, infrastructure and contract.</p></div>',
        ["Everything in Growth Plus", "Dedicated or self-hosted deployment", "Firm-specific planning extensions", "Unlimited AI seats and usage (fair use)", "Dedicated relationship manager", "Contract-specific SLAs"],
        "Talk to us"))

def bps_example(aum):
    fee = aum * C["BASE_PER_CR"]
    note = f"1 bps is {inr(fee)}, so the minimum applies" if fee < C["BASE_MIN"] else f"1 bps of ₹{aum} Cr"
    return f'<div><small>AUM ₹{aum} Cr</small><b>{inr(max(fee, C["BASE_MIN"]))}</b><small>{note}</small></div>'

# ------------------------------------------------------------------ flat-pricing band
def band_chart(lo, hi):
    """Price change against AUM, drawn at build time. pricing.js only adds the hover tooltip."""
    pts = [(a, (market_year(a) / market_year(lo) - 1) * 100) for a in (lo + (hi - lo) * i / 7 for i in range(8))]
    top = pts[7][1]
    W, H, L, R, T, B = 400, 220, 54, 100, 16, 32
    pw, ph = W - L - R, H - T - B
    peak = -(-top // 50) * 50 if SHOW_MARKET else 50
    x = lambda i: round(L + pw * i / 7, 1)
    y = lambda v: round(T + ph - ph * v / peak, 1)
    g = ""
    for v in range(0, int(peak) + 1, 50):
        g += f'<line class="grid" x1="{L}" x2="{L + pw}" y1="{y(v)}" y2="{y(v)}"/><text x="{L - 8}" y="{y(v) + 4}" text-anchor="end">{"+" if v else ""}{v}%</text>'
    g += f'<text x="{L}" y="{H - 8}">₹{lo} Cr</text><text x="{L + pw}" y="{H - 8}" text-anchor="end">₹{hi} Cr</text>'
    if SHOW_MARKET:
        line = " ".join(f"{x(i)},{y(m)}" for i, (a, m) in enumerate(pts))
        g += (f'<polygon class="mkt-area" points="{line} {x(7)},{y(0)}"/><polyline class="mkt" points="{line}"/><circle class="mkt-dot" cx="{x(7)}" cy="{y(top)}" r="4"/>'
              f'<text class="lb" x="{x(7) + 10}" y="{y(top) + 1}">AUM-linked</text><text x="{x(7) + 10}" y="{y(top) + 17}">+{top:.0f}%</text>')
    g += (f'<line class="us" x1="{x(0)}" x2="{x(7)}" y1="{y(0)}" y2="{y(0)}"/><circle class="us-dot" cx="{x(7)}" cy="{y(0)}" r="4"/>'
          f'<text class="lb" x="{x(7) + 10}" y="{y(0) - 5}">Manthan</text><text x="{x(7) + 10}" y="{y(0) + 11}">0%</text><line class="xh" y1="{T}" y2="{T + ph}" visibility="hidden"/>')
    for i, (a, m) in enumerate(pts):
        tip = f"AUM ₹{a:.0f} Cr|Manthan: 0%" + (f"|AUM-linked: +{m:.0f}%" if SHOW_MARKET else "")
        g += f'<rect class="hit" data-x="{x(i)}" data-y="{y(m if SHOW_MARKET else 0)}" data-tip="{tip}" x="{round(x(i) - pw / 14, 1)}" y="{T}" width="{round(pw / 7, 1)}" height="{ph}"/>'
    label = "Line chart: Manthan price stays flat at 0%" + (" while AUM-linked pricing rises" if SHOW_MARKET else "") + f" as AUM grows from {lo} to {hi} crore"
    return f'<div class="px-chart" data-chart><svg viewBox="0 0 {W} {H}" role="img" aria-label="{label}">{g}</svg><div class="px-tip" hidden></div></div>'

def flat_card(name, lo, hi, year):
    rise = round((market_year(hi) / market_year(lo) - 1) * 100)
    them = (f'<div><small><i class="mkt"></i>AUM-linked platforms</small><b>+{rise}%</b><span>Price rises with every crore added</span></div>' if SHOW_MARKET else "")
    bps_lo, bps_hi = (year / (a * C["BASE_PER_CR"]) for a in (lo, hi))
    return f'''<article class="px-flat"><h3 class="serif">On {name}</h3><p class="px-fit">Your book grows from ₹{lo} Cr to ₹{hi} Cr</p>
      <div class="px-duel"><div class="us"><small><i></i>Manthan price change</small><b>0%</b><span>{inr(year / 12)} a month at both ends</span></div>{them}</div>
      <h4>Change in annual platform price as AUM grows</h4>{band_chart(lo, hi)}
      <div class="px-bars"><p>What you pay Manthan per rupee managed keeps falling</p>
        <div><span>At ₹{lo} Cr</span><i style="width:100%"></i><b>{bps_lo:.1f} bps</b><span>At ₹{hi} Cr</span><i style="width:{bps_hi / bps_lo:.0%}"></i><b>{bps_hi:.1f} bps</b></div></div></article>'''

# ------------------------------------------------------------------ comparison
ROLL = '<span class="px-roll">Rolling out</span>'

def cell(v, i):
    cls = ' class="gp"' if i == 2 else ""
    if v is True:
        return f'<td{cls}><span class="px-yes" aria-hidden="true"></span><span class="sr">Included</span></td>'
    if v is False:
        return f'<td{cls}><span aria-hidden="true">–</span><span class="sr">Not included</span></td>'
    return f"<td{cls}>{escape(v)}</td>"

def comparison():
    aum = COMPARISON[0]["rows"][0]
    head = "".join(f'<th scope="col"{" class=gp" if i == 2 else ""}>{t}<small>{aum[PLAN_KEYS[i]]}</small></th>' for i, t in enumerate(TIERS))
    body = ""
    for s in COMPARISON:
        body += f'<tbody><tr class="grp"><th colspan="5" scope="colgroup"><span>{escape(s["section"])}</span></th></tr>'
        for r in s["rows"]:
            d = r["description"] or ""
            tag = " " + ROLL if SHOW_ROLLOUT and r["status"] == "rollout" else ""
            body += (f'<tr data-t="{escape((r["feature"] + " " + d + " " + s["section"]).lower())}"><th scope="row">{escape(r["feature"])}{tag}' + (f"<small>{escape(d)}</small>" if d else "") + "</th>"
                     + "".join(cell(r[k], i) for i, k in enumerate(PLAN_KEYS)) + "</tr>\n")
        body += "</tbody>"
    n = sum(len(s["rows"]) for s in COMPARISON)
    legend = f"<p>{ROLL} Being released in stages. Ask us for current availability.</p>" if SHOW_ROLLOUT else ""
    return f'''<div id="px-compare" hidden>
      <div class="px-tools"><div class="field"><label for="px-find" class="sr">Find a feature</label><input type="search" id="px-find" placeholder="Find a feature, for example CRM or SIP"></div>
        <p id="px-count" role="status">{n} features in {len(COMPARISON)} sections</p>{legend}</div>
      <div class="px-table" role="region" aria-label="Detailed comparison" tabindex="0"><table><thead><tr><th scope="col">Feature</th>{head}</tr></thead>
{body}</table></div></div>'''

# ------------------------------------------------------------------ calculator
def number(id_, label, hint, lo, hi, val):
    return (f'<div class="field"><label for="px-{id_}">{label}</label><span class="hint" id="px-{id_}-h">{hint}</span>'
            f'<input type="number" id="px-{id_}" aria-describedby="px-{id_}-h" min="{lo}" max="{hi}" step="1" value="{val}" inputmode="numeric"></div>')

def slider(id_, label, hint, val):
    return (f'<div class="field"><label for="px-{id_}">{label}: <output for="px-{id_}">{val}%</output></label><span class="hint" id="px-{id_}-h">{hint}</span></div>'
            f'<input class="range" type="range" id="px-{id_}" aria-describedby="px-{id_}-h" min="0" max="60" step="1" value="{val}" style="--p:{val / 60:.1%}">')

def radios(name, legend, opts, on):
    return (f'<fieldset><legend>{legend}</legend><div class="radio-row">'
            + "".join(f'<label><input type="radio" name="px-{name}" value="{v}"{" checked" if v == on else ""}> {t}</label>' for v, t in opts) + "</div></fieldset>")

def calculator():
    seats, recs = C["SEAT_MAX"], C["REC_MAX"]
    steps = [
        ("Your book", "Your book today", "Assets under management or advice, and the clients you serve.",
         [number("aum", "AUM or AUA (₹ Cr)", "Total assets you manage or advise on", 1, 5000, 80), number("clients", "Number of clients", "Investors you actively serve", 1, 50000, 400)]),
        ("Growth", "How fast you expect to grow", "We compound these each year for five years.",
         [slider("aumG", "AUM growth a year", "Net new assets plus market growth", 25), slider("cliG", "Client growth a year", "Net new clients", 15)]),
        ("Team and AI", "Your team and AI use", "Who needs AI assistance, and how many client meetings you record.",
         [number("seats", "Team members who need an AI seat", f'Base includes {seats[0]}, Growth {seats[1]}, Growth Plus {C["PLUS_SEATS"]}', 1, 200, 4),
          number("recs", "AI meeting transcripts a month", f"Meetings turned into minutes by AI. Growth includes {recs[1]}, Growth Plus {recs[2]}", 0, 2000, 10)]),
        ("Products and reach", "What you offer, and where", "The products you transact in and how your practice is organised.",
         [radios("assets", "Asset classes you need", [("0", "Mutual funds only"), ("1", "Mutual funds and equity"), ("2", "All asset classes")], "1"),
          radios("network", "Sub-brokers or offices in several cities?", [("0", "No"), ("1", "Yes")], "0")]),
        ("Brand and billing", "Your brand and how you pay", f"The yearly offer is {OFF} off Growth and Growth Plus for a limited period.",
         [radios("app", "Custom-made mobile app in your own brand?", [("0", "No, the common Manthan app is fine"), ("1", "Yes")], "0"),
          radios("billing", "Billing", [("yearly", "Yearly"), ("monthly", "Monthly")], "yearly")]),
    ]
    tabs = "".join(f'<button type="button"{" aria-current=step" if i == 0 else ""}>{i + 1} {t}</button>' for i, t in enumerate([s[0] for s in steps] + ["Your cost"]))
    panes = "".join(f'<div class="px-pane"{" hidden" if i else ""}><h3 class="serif" tabindex="-1">{h}</h3><p>{p}</p><div class="px-fields">' + "".join(f"<div>{f}</div>" for f in fs) + "</div></div>"
                    for i, (_, h, p, fs) in enumerate(steps))
    cfg = {k: v for k, v in C.items() if SHOW_MARKET or not k.startswith(("COMPETITOR", "MARKET"))}
    return f'''<div class="px-calc" id="px-calc"><div class="px-steps" role="group" aria-label="Calculator steps">{tabs}</div>
      {panes}
      <div class="px-pane" hidden><h3 class="serif" tabindex="-1" data-r="title">Your cost</h3><p data-r="sub"></p>
        <div class="px-totals" data-r="totals"></div><div class="px-why"><b>How we got here</b><ul data-r="why"></ul></div>
        <div class="px-result"><div class="px-years" role="region" aria-label="Cost year by year" tabindex="0"><table data-r="years"></table></div>
          <div class="px-line"><h4>Annual cost as your book grows</h4><p class="px-key" data-r="key"></p><div class="px-chart" data-chart><svg viewBox="0 0 400 250" role="img" aria-label="Line chart of annual cost over five years"></svg><div class="px-tip" hidden></div></div></div></div>
        <p class="fine" data-r="note"></p></div>
      <div class="px-nav"><button type="button" class="btn btn-ghost" data-go="-1" hidden>Back</button><button type="button" class="btn btn-primary" data-go="1">Next</button></div></div>
    <script type="application/json" id="px-config">{json.dumps({"config": cfg, "tiers": TIERS}, ensure_ascii=False)}</script>'''

# ------------------------------------------------------------------ page
def pricing_body():
    lo, mid, hi = C["AUM_MAX"]
    lede = "Your growth does not increase the price of the platform." + (" With AUM-linked pricing, every crore you add raises the bill." if SHOW_MARKET else "")
    note = f"Percentages show the change in annual list price between the two AUM points, within one plan and before the {ESCALATION} annual escalation on Growth Plus."
    if SHOW_MARKET:
        note += " The AUM-linked line is illustrative and uses slab rates publicly listed by a widely used platform in December 2026. It compares how prices move with AUM, not the price levels or what each plan includes."
    return f'''  <section class="page-hero px-hero"><div class="hero-bg" aria-hidden="true"></div><div class="wrap"><p class="who">Manthan pricing</p>
    <h1>Pricing built to enable your growth, not to tax it.</h1>
    <p class="lede">Four plans. Flat pricing from Growth upward, so adding clients and assets inside a plan never adds to your bill.</p>
    <div class="px-bill"><div class="toggle" role="group" aria-label="Billing period"><button type="button" data-billing="monthly" aria-pressed="false">Monthly</button><button type="button" data-billing="yearly" aria-pressed="true">Yearly</button></div>
      <p class="px-offer">Limited-period offer: {OFF} off Growth and Growth Plus on yearly billing</p></div></div></section>

  <section class="px-plans-sec" id="plans"><div class="wrap"><div class="px-plans">{plans()}</div>
    <p class="fine">Prices exclude GST. Third-party charges (for example SMS, WhatsApp, exchange and data providers) may apply and are shared with you before you sign up. Growth Plus list price rises {ESCALATION} a year.</p></div></section>

  <section class="section tint"><div class="wrap px-bps"><div><span class="eyebrow">How Base is priced</span><h2>1 bps is {inr(C["BASE_PER_CR"])} a year for every ₹1 Cr you manage.</h2>
      <p class="muted">A basis point (bps) is 0.01%. Base costs 1 bps of your AUM a year, with a minimum of {inr(C["BASE_MIN"])}.</p></div>
    <div class="px-ex">{bps_example(10)}{bps_example(50)}{bps_example(100)}</div></div></section>

  <section class="section sense-sec" id="flat-pricing"><div class="wrap"><div class="section-head"><p class="who">Flat pricing for bigger books</p><h2>Grow inside a plan and the bill stays where it was.</h2><p class="lede">{lede}</p></div>
    <div class="px-flats">{flat_card(TIERS[1], lo, mid, C["GROWTH_YEAR"])}{flat_card(TIERS[2], mid, hi, C["PLUS_YEAR"])}</div>
    <p class="px-note">{note}</p></div></section>

  <section class="section" id="compare"><div class="wrap"><div class="px-cmp-head"><div><span class="eyebrow">Detailed comparison</span><h2>Every module, plan by plan.</h2></div>
      <button type="button" class="btn btn-primary" id="px-toggle" aria-expanded="false" aria-controls="px-compare">Show detailed comparison</button></div>
    {comparison()}</div></section>

  <section class="section tint" id="calculator"><div class="wrap"><span class="eyebrow">Cost calculator</span><h2>See your total cost over 1, 3 and 5 years.</h2>
    <p class="lede" style="margin-top:12px">Tell us about your practice in five short steps. We project the plan you would be on each year as your book grows.</p>
    {calculator()}</div></section>

  <section class="cta"><div class="wrap"><div class="cta-box"><h2>Not sure which plan fits? We will work it out with you.</h2><div class="hero-actions"><a class="btn btn-primary" href="{GIT}">Get in touch</a></div></div></div></section>
  <noscript><style>#px-compare {{ display: block !important; }} #px-toggle, .px-tools .field, .px-bill, #calculator {{ display: none; }}</style></noscript>
  <script src="pricing.js" defer></script>
'''

def pricing_summary():
    """The pricing block on /manthan."""
    tiles = [(TIERS[0], inr(C["BASE_MIN"]), "a year, or 1 bps of AUM if higher"), (TIERS[1], GROWTH_M, "a month, flat"), (TIERS[2], PLUS_M, "a month, flat"), (TIERS[3], "from " + ENT_M, "a month")]
    return f'''  <section class="section tint" id="pricing"><div class="wrap"><div class="section-head reveal"><span class="eyebrow">Pricing</span><h2>Pricing built to enable your growth, not to tax it.</h2>
      <p class="lede">Four plans. Flat pricing from Growth upward, so adding clients and assets inside a plan never adds to your bill.</p></div>
    <div class="px-ex four">{"".join(f"<div><small>{t}</small><b>{p}</b><small>{n}</small></div>" for t, p, n in tiles)}</div>
    <div class="hero-actions"><a class="btn btn-primary" href="pricing.html">See plans and pricing</a><a class="tlink" href="pricing.html#calculator">Estimate your cost</a></div>
    <p class="fine">List prices, excluding GST.</p></div></section>
'''
