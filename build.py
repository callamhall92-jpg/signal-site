"""Builds the static site into dist/ from the templates and the live public figures."""
from __future__ import annotations

import hashlib
import html
from types import SimpleNamespace
import json
import re
import shutil
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from string import Template

import content
import extras
import glossary
import specialisms
import tender_templates
import yearly

ROOT = Path(__file__).parent
CATEGORY_LABELS = {
    "new_build": "New build", "refurbishment": "Refurbishment",
    "repairs_maintenance": "Repairs and maintenance", "mechanical_electrical": "Mechanical and electrical",
    "roofing": "Roofing", "groundworks_civils": "Groundworks and civils",
    "design_professional": "Design and professional services",
    "cleaning_contract": "Contract cleaning", "cleaning_communal": "Communal cleaning",
    "cleaning_window": "Window and exterior cleaning", "cleaning_specialist": "Specialist cleaning", "other": "Other",
}
NOTICE_PREFIXES = ("https://www.find-tender.service.gov.uk/", "https://www.contractsfinder.service.gov.uk/",
                   "https://www.publiccontractsscotland.gov.uk/")

FAQ = [
    ("What is Noticehawk?",
     "Email alerts of UK public-sector tenders built for small construction, building maintenance and cleaning firms, sorted by trade, "
     "filtered to your regions and type of work and scored out of 100 for how well each suits a smaller firm. "
     "The free plan sends up to 10 scored tenders every Monday and a Thursday top-up; paid plans send every match, with new ones each weekday."),
    ("Where do the tenders come from?",
     "From the official notice services: Find a Tender, Contracts Finder and Public Contracts Scotland. "
     "We check them every day and link each alert to the official notice."),
    ("How is the score worked out?",
     "A fixed points table: how closely the work matches construction, maintenance and cleaning, the contract value, "
     "the days left to bid, and whether the buyer has split it into lots or marked it suitable for smaller firms. "
     "Every tender is scored the same way."),
    ("What kinds of work are covered?",
     "New build, refurbishment, repairs and maintenance, mechanical and electrical, roofing, "
     "groundworks and civils, design and professional services, and four kinds of cleaning: contract, communal, "
     "window and exterior, and specialist."),
    ("Does Noticehawk help with the bid?",
     "Yes. On paid plans, AI assist reads each notice and any documents the buyer has published, and gives you the key dates, "
     "what the buyer asks for (insurance, accreditations, turnover, how bids are scored) and a checklist of what to have ready. "
     "You can paste your draft answers to see what is missing, and a full AI review with a score is coming soon. "
     "We can also write the answers for you from your own evidence: 1, 5 or 20 tenders a month are included in the paid plans, "
     "or it is £149 a tender with no subscription. You check the answers and submit the bid through the buyer's own portal."),
    ("What is in each plan?",
     "The table under the plans on this page lists every feature against every plan, from Free to Premium."),
    ("Can I post work for subcontractors?",
     "Yes, free. Contractors can post a package of work on the subcontract board and firms reply to them directly. "
     "There is no fee and no commission."),
    ("What does it cost?",
     "The Free plan sends up to 10 tenders every Monday for one region and one type of work. "
     "Paid plans start at £29 a month, or £290 for a year, and can be cancelled at any time. Every paid plan starts with 14 days "
     "free: we take your card, charge nothing for 14 days and email you 3 days before the first payment. No VAT is added to our prices. "
     "Bid writing is included in paid plans, or £149 a tender on its own."),
    ("Are the scores for my business or a typical one?",
     "Both. Every tender starts with a score for a typical smaller firm. On paid plans you can add the contract sizes you take on, "
     "your base postcode and how far you travel, what you specialise in and what you never take, and your scores, the order of "
     "your tenders and what we send change to match. Each change is explained on the tender."),
    ("Which parts of the UK do you cover?",
     "All four nations for contracts on Find a Tender, plus Contracts Finder for England and Public Contracts Scotland. "
     "Smaller contracts published only on Sell2Wales or eTendersNI are not yet included. The table on this page shows it by nation."),
]


# Every feature against every plan. Y and N render as a tick and a dash. Kept in step with the plan
# entitlements in the database and with the welcome emails.
PLAN_NAMES = ["Free", "Basic", "Professional", "Premium"]
Y, N = True, False
PLAN_MATRIX = [
    ("Price a month, no VAT added", ["£0", "£29", "£79", "£149"]),
    ("Or for a year, two months free", ["", "£290", "£790", "£1,490"]),
    ("First 14 days free: cancel before the end and pay nothing", [N, Y, Y, Y]),
    ("Cancel any time, no contract", [Y, Y, Y, Y]),
    ("Regions", ["1", "1", "3", "All"]),
    ("Types of work", ["1", "1", "3", "All"]),
    ("Matching tenders in the Monday alert", ["Up to 10", "All", "All", "All"]),
    ("A Thursday email with new matches (up to 5 on Free)", [Y, Y, Y, Y]),
    ("New matches by email each weekday", [N, Y, Y, Y]),
    ("Score out of 100 and the reason for it", [Y, Y, Y, Y]),
    ("Our short read and what to check first", [N, Y, Y, Y]),
    ("Your tenders online, filtered by county, council or distance", [N, Y, Y, Y]),
    ("Scores tuned to your business: contract size, travel distance, specialisms and work to leave out", [N, Y, Y, Y]),
    ("A second email address, so a colleague gets the alerts too", [N, Y, Y, Y]),
    ("Newly awarded contracts near you each week, for subcontract work", ["1", "3", "6", "All"]),
    ("Shortlist with deadline reminders", [N, Y, Y, Y]),
    ("AI assist: key dates and a checklist for each bid", [N, Y, Y, Y]),
    ("Draft check: paste your answers and see what is missing", [N, Y, Y, Y]),
    ("Tender answers written for you each month, after your first payment", [N, "1", "5", "20"]),
    ("AI assist: the buyer's stated requirements (insurance, accreditations, turnover, scoring)", [N, N, Y, Y]),
    ("AI review of your written bid, with a score", [N, N, "Soon", "Soon"]),
    ("Where each tender's documents are kept, and the portal account you need", [N, Y, Y, Y]),
    ("\"Good first bid\" markers and add-to-calendar links", [Y, Y, Y, Y]),
    ("Who each buyer usually awards to, and who wins locally", [N, N, Y, Y]),
    ("Who won the tenders we sent you, and for how much", [Y, Y, Y, Y]),
    ("Planned tenders before they are advertised", [N, N, Y, Y]),
    ("Contracts coming up for renewal, picked for your area in your alerts", [N, Y, Y, Y]),
    ("Spreadsheet download", [N, N, Y, Y]),
    ("Follow buyers wherever they tender", [N, N, N, "10"]),
    ("Keyword watch list", [N, N, N, "10"]),
    ("Competitor watch list", [N, N, N, "5"]),
    ("Monthly market report for your area", [N, N, N, Y]),
    ("Guides by email, and the subcontract work board", [Y, Y, Y, Y]),
]


# Headings that break the plan table into sections: the row label each section starts at.
PLAN_GROUPS = {
    "Price a month, no VAT added": "Price",
    "Regions": "Your alerts",
    "Shortlist with deadline reminders": "Deciding and bidding",
    "Who each buyer usually awards to, and who wins locally": "Knowing your market",
    "Guides by email, and the subcontract work board": "On every plan",
}
PLAN_PRICES = ["£0", "£29/mo", "£79/mo", "£149/mo"]


def tick_grid(cols: list, rows: list, pick: int, corner: str, wide: bool = False, missing: str = "Not included") -> str:
    """The standard comparison table: things to compare across the top, one feature per row, a tick or a dash in each cell.
    cols: (name, line under the name, link or None). rows: (label, note or None, values), or a string for a section heading.
    A value is True (tick), False or None (dash, read out as `missing`), or text. `pick` is the column to highlight."""
    def cell(v, k: int) -> str:
        cls = ' class="pick"' if k == pick else ""
        if v is True:
            return f'<td{cls}><span class="tick" aria-hidden="true">✓</span><span class="sr">Yes</span></td>'
        if v is False or v is None:
            shown = f'<small>{html.escape(missing)}</small>' if wide else f'<span class="sr">{html.escape(missing)}</span>'
            return f'<td{cls}><span class="dash" aria-hidden="true">–</span>{shown}</td>'
        return f'<td{cls}><span class="txt">{html.escape(v)}</span></td>'

    def top(k: int, col) -> str:
        name, sub, link = col[:3]
        short = col[3] if len(col) > 3 else None
        text = (f'<span class="long">{html.escape(name)}</span><span class="short" aria-hidden="true">{html.escape(short)}</span>'
                if short else html.escape(name))
        label = f'<a href="{html.escape(link, quote=True)}" rel="noopener">{text}</a>' if link else text
        cls = ' class="pick"' if k == pick else ""
        return f'<th scope="col"{cls}>{label}{f"<small>{html.escape(sub)}</small>" if sub else ""}</th>'

    body = []
    for row in rows:
        if isinstance(row, str):
            body.append(f'<tr class="group"><th scope="colgroup" colspan="{len(cols) + 1}">{html.escape(row)}</th></tr>')
            continue
        label, note, values = row
        body.append(f'<tr><th scope="row">{html.escape(label)}{f"<small>{html.escape(note)}</small>" if note else ""}</th>'
                    + "".join(cell(v, k) for k, v in enumerate(values)) + "</tr>")
    head = "".join(top(k, c) for k, c in enumerate(cols))
    hint = '<p class="swipe" aria-hidden="true">Swipe sideways to see every service</p>' if wide else ""
    return (f'{hint}<div class="compare-box{" wide" if wide else ""}"><table class="compare{" wide" if wide else ""}">'
            f'<thead><tr><th scope="col">{html.escape(corner)}</th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')


def compare_table() -> str:
    short = {"Professional": "Pro", "Premium": "Prem"}
    cols = [(name, price, None, short.get(name)) for name, price in zip(PLAN_NAMES, PLAN_PRICES)]
    rows = []
    for label, values in PLAN_MATRIX:
        if label in PLAN_GROUPS:
            rows.append(PLAN_GROUPS[label])
        rows.append((label, None, [v if v != "" else False for v in values]))
    return tick_grid(cols, rows, pick=PLAN_NAMES.index("Professional"), corner="What you get")


# How Noticehawk compares with other services, feature by feature. A tick only where the service's own website said so
# when we checked; None means we did not find it there, which is not the same as the service not having it.
# name, line under the name, link, then one value per row of RIVAL_ROW_LABELS.
RIVAL_ROW_LABELS = [
    ("Free alerts sent to you", "not only a trial"),
    ("Construction, maintenance and cleaning only", "nothing from other industries"),
    ("Sorted by trade", "roofing, electrical, cleaning and so on"),
    ("Scored for fit", "how well each tender suits your firm"),
    ("Requirements read for you", "insurance, accreditations, how it is scored"),
    ("Contracts coming up for renewal", "end dates of current contracts"),
    ("Who won, and buyer award history", None),
    ("Subcontract work board", "packages posted by main contractors"),
    ("Pay monthly", "no yearly contract needed"),
    ("Tender answers written for you", "from your own evidence"),
]
NOTICEHAWK_COL = ("Noticehawk", "Free, or from £29 a month", "/#pricing", [Y, Y, Y, Y, Y, Y, Y, Y, Y, Y])
# Services aimed at small trade firms.
RIVALS_TRADE = [
    NOTICEHAWK_COL,
    ("BidTrowel", "Free, or £4.99 a month", "https://bidtrowel.co.uk/", [Y, "Trades and facilities", Y, Y, Y, Y, Y, None, Y, Y]),
    ("ContractSpotter", "From £19.99 a month", "https://contractspotter.co.uk/", ["Free tools only", "Ten trades", Y, None, Y, Y, Y, None, Y, None]),
    ("Tenderheron", "Free, or from £29 a month", "https://tenderheron.co.uk/", [Y, "Several sectors", Y, Y, Y, None, None, None, Y, "Starter pack"]),
    ("TenderHawk", "Free, or from £19 a month", "https://tenderhawk.co.uk/find-government-contracts-uk", [Y, "All sectors", None, Y, None, Y, Y, None, Y, None]),
    ("TenderWorthy", "Free weekly list, or £49 a month", "https://tenderworthy.co.uk/pricing/", [Y, "All sectors", None, None, Y, None, None, None, Y, None]),
    ("Supply2Gov", "Free local area, or from £25 a month", "https://www.supply2govtenders.co.uk/pricing/", [Y, "All sectors", None, None, None, None, None, None, Y, None]),
]
# The official portals and services for every kind of supplier.
RIVALS_GENERAL = [
    NOTICEHAWK_COL,
    ("Official portals", "Free", "https://www.find-tender.service.gov.uk/Search", [Y, "All sectors", None, None, None, None, Y, None, "Free", None]),
    ("D3 Tenders", "Free", "https://d3tenders.com/alerts", [Y, "All sectors", None, None, None, None, Y, None, "Free", None]),
    ("Tender Radar", "£30 a month", "https://tender-radar.co.uk/pricing", ["30-day trial", "All sectors", None, Y, None, Y, Y, None, Y, None]),
    ("BidSkim", "From £79 a month", "https://bidskim.com/pricing", ["One free report", "All sectors", None, Y, Y, Y, Y, None, Y, None]),
    ("TenderNation", "Free, or from £29 a month (£49 after a year)", "https://tendernation.io/pricing", ["1 saved alert", None, None, Y, Y, None, Y, None, Y, "AI drafts"]),
    ("Stotles", "Free tier, or from £99 a month", "https://stotles.com/pricing", [Y, "All sectors", None, Y, None, Y, Y, None, None, None]),
    ("BidStats", "Free tier, or £294 a year", "https://alpha-app.bidstats.uk/pricing", ["Free search", "All sectors", None, None, None, Y, Y, None, "Yearly only", None]),
    ("OpenOpps", "Free plan, or from £120 a user a month", "https://openopps.com/how-to-buy-a-tender-alert-service/", [Y, "All sectors, worldwide", None, None, None, None, Y, None, Y, None]),
    ("Constructionline Marketplace", "Price not published", "https://www.constructionline.co.uk/marketplace/find/premium-leads/", [None, "Construction", Y, None, None, None, None, Y, None, None]),
    ("Tenders Direct", "Price not published", "https://www.tendersdirect.co.uk/", ["7-day trial", "All sectors", None, None, None, Y, Y, None, None, None]),
]


def rival_grid(services: list) -> str:
    rows = [(label, note, [s[3][i] for s in services]) for i, (label, note) in enumerate(RIVAL_ROW_LABELS)]
    return tick_grid([s[:3] for s in services], rows, pick=0, corner="Service", wide=True, missing="Not listed")


NATIONS = [
    ("England", "Find a Tender and Contracts Finder", "Nothing we know of: both services are read in full."),
    ("Scotland", "Find a Tender and Public Contracts Scotland", "Small contracts let by invitation (Quick Quotes) are never published, so no service can show them."),
    ("Wales", "Find a Tender", "Smaller contracts published only on Sell2Wales are not yet included. Its data feed is out of service; we add it when it returns."),
    ("Northern Ireland", "Find a Tender", "Smaller contracts published only on eTendersNI are not included. It offers no data feed."),
]


def coverage_table(stats: dict) -> str:
    cov = stats.get("coverage") or []
    open_by = {n: sum(int((c.get("nations") or {}).get(n, 0)) for c in cov) for n, _, _ in NATIONS}
    rows = "".join(
        f'<tr><td data-label="Nation"><strong>{n}</strong></td><td data-label="Sources read">{html.escape(src)}</td>'
        f'<td data-label="Open tenders now">{open_by[n] if cov else ""}</td><td data-label="What is missing">{html.escape(gap)}</td></tr>'
        for n, src, gap in NATIONS)
    checked = ""
    seen = [(c["name"], c["checked"]) for c in cov if c.get("checked")]
    if seen:
        def when(ts: str) -> str:
            d = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return f"{d.day} {d:%B} at {d:%H:%M}"
        checked = '<p class="fine">Last read: ' + "; ".join(f"{html.escape(n)}, {when(t)}" for n, t in seen) + " (UTC). A framework or dynamic market is a route to work, not a guarantee of any.</p>"
    return ('<div class="tablebox light"><table class="stack"><thead><tr><th>Nation</th><th>Sources read</th><th>Open tenders now</th><th>What is missing</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>{checked}')


def money(value) -> str:
    if value is None or float(value) < 500:      # buyers sometimes enter £0 or £1 as a placeholder
        return "Not stated"
    value = float(value)
    for limit, div, unit in ((1e9, 1e9, "bn"), (1e6, 1e6, "m"), (1e3, 1e3, "k")):
        if value >= limit:
            n = value / div
            return f"£{n:.1f}".rstrip("0").rstrip(".") + unit if n < 100 else f"£{n:.0f}{unit}"
    return f"£{value:.0f}"


def sample_rows(rows: list[dict]) -> str:
    out = []
    for r in rows[:5]:
        url = r.get("url") or ""
        if not url.startswith(NOTICE_PREFIXES):
            continue
        score = int(r["score"])
        note = (r.get("reason") or "").split(";")[-1].strip().capitalize()
        place = " · ".join(x for x in (r.get("region"), CATEGORY_LABELS.get(r.get("category"), "")) if x)
        days = int(r["days"])
        out.append(
            f'<tr><td><span class="score{" high" if score >= 80 else ""}">{score}</span></td>'
            f'<td><a href="{html.escape(url, quote=True)}" rel="noopener">{html.escape(r["title"])}</a>'
            f'<small>{html.escape(place)}</small></td>'
            f'<td class="muted">{html.escape(r.get("buyer") or "")}</td>'
            f'<td class="num" data-label="Value">{money(r.get("value"))}</td>'
            f'<td class="num" data-label="Closes in">{days} day{"" if days == 1 else "s"}</td></tr>')
    if not out:
        out.append('<tr><td colspan="5" class="muted">This week\'s examples are being refreshed.</td></tr>')
    return "\n".join(out)


def chips(items: list[dict], labels: dict | None = None, links: dict | None = None) -> str:
    out = []
    for i in items:
        text = f'{html.escape((labels or {}).get(i["name"], i["name"]))}<span>{int(i["n"])}</span>'
        href = (links or {}).get(i["name"])
        out.append(f'<li><a href="{href}">{text}</a></li>' if href else f"<li>{text}</li>")
    return "\n".join(out)


REGIONS = ["East Midlands", "East of England", "London", "North East", "North West", "Northern Ireland",
           "Scotland", "South East", "South West", "Wales", "West Midlands", "Yorkshire and the Humber"]
WORK_TYPES = ["repairs_maintenance", "refurbishment", "new_build", "mechanical_electrical", "roofing",
              "groundworks_civils", "design_professional",
              "cleaning_contract", "cleaning_communal", "cleaning_window", "cleaning_specialist"]
CLEANING = ("cleaning_contract", "cleaning_communal", "cleaning_window", "cleaning_specialist")


def work_options() -> str:
    """The type-of-work drop-down: building trades, then the four kinds of cleaning grouped under one heading."""
    opt = lambda w: f'<option value="{w}">{html.escape(CATEGORY_LABELS[w])}</option>'
    return ("".join(opt(w) for w in WORK_TYPES if w not in CLEANING)
            + '<optgroup label="Cleaning">' + "".join(opt(w) for w in CLEANING) + "</optgroup>")


def pay_links(cfg: dict) -> dict:
    """Plan buttons go to Stripe checkout once sign-ups are open; before that, to the early-access box."""
    links = cfg.get("payment_links") or {}
    out = {}
    for key, product in (("pay_basic", "construction_basic"), ("pay_pro", "construction_pro"),
                         ("pay_premium", "construction_premium")):
        url = links.get(product) if cfg.get("signup_open") else None
        out[key] = html.escape(url, quote=True) if url else "#start"
    # A year paid up front costs ten months: shown under each plan button when the links are set.
    yearly = cfg.get("annual_links") or {}
    for key, product, price in (("year_basic", "construction_basic", "£290"), ("year_pro", "construction_pro", "£790"),
                                ("year_premium", "construction_premium", "£1,490")):
        url = yearly.get(product) if cfg.get("signup_open") else None
        out[key] = (f'<p class="yearly">or <a href="{html.escape(url, quote=True)}">{price} a year</a>, two months free</p>' if url else "")
    return out


def start_block(cfg: dict, rates: list | None = None, region: str | None = None, chosen_work: str | None = None) -> str:
    email = html.escape(cfg["contact_email"])
    if not cfg.get("signup_open"):
        return (
            '<div><h2>Free accounts open shortly.</h2>'
            '<p>Up to 10 tenders every Monday for your region and your kind of work, free. '
            'Paid plans add the full scored list.</p></div>'
            f'<div class="card"><strong>Want to be first in?</strong>'
            f'<span>Email us with your region and the work you do, and we will set you up on day one.</span>'
            f'<a class="btn dark" style="text-align:center" href="mailto:{email}?subject=Noticehawk%20early%20access">Email {email}</a>'
            '<span class="fine">We never sell or share your details.</span></div>')
    regions = "".join(f"<option>{html.escape(r)}</option>" for r in REGIONS)
    rates_attr = html.escape(json.dumps({r["region"] + "|" + r["category"]: float(r["per_week"]) for r in (rates or [])}), quote=True)
    work = work_options()
    return (
        '<div><h2>Start with up to 10 tenders every Monday, free.</h2>'
        '<p>Pick your region and the work you do. Upgrade any time for the full scored list.</p></div>'
        f'<form class="card" id="signup" action="{html.escape(cfg["signup_url"], quote=True)}" method="post" novalidate '
        f'data-rates="{rates_attr}" data-region="{html.escape(region or "", quote=True)}" data-work="{html.escape(chosen_work or "", quote=True)}">'
        '<label for="s-email">Work email</label>'
        '<input id="s-email" name="email" type="email" autocomplete="email" required>'
        '<label for="s-company">Company name or number <span class="fine">(optional)</span></label>'
        '<input id="s-company" name="company" type="text" autocomplete="organization" maxlength="160">'
        '<p class="fine" id="s-company-note" aria-live="polite"></p>'
        '<div class="pair">'
        f'<div><label for="s-region">Region</label><select id="s-region" name="region" required><option value="">Choose</option>{regions}</select></div>'
        f'<div><label for="s-work">Main type of work</label><select id="s-work" name="work" required><option value="">Choose</option>{work}</select></div>'
        '</div>'
        '<label for="s-heard">How did you find us? <span class="fine">(optional)</span></label>'
        '<select id="s-heard" name="heard_from"><option value="">Choose</option>'
        '<option value="search">Google or another search engine</option><option value="chatgpt">ChatGPT</option>'
        '<option value="other_ai">Another AI assistant (Claude, Copilot, Perplexity, Gemini)</option>'
        '<option value="linkedin">LinkedIn</option><option value="our_email">An email from us</option>'
        '<option value="recommended">Someone recommended it</option><option value="other">Somewhere else</option></select>'
        '<p class="fine" id="s-rate" aria-live="polite"></p>'
        '<div class="trap" aria-hidden="true"><label for="s-website">Leave this empty</label>'
        '<input id="s-website" name="website" type="text" tabindex="-1" autocomplete="off"></div>'
        '<label class="check"><input name="product_updates" type="checkbox">'
        '<span>Yes, send me a helpful guide every couple of weeks, and the odd note about paid plans. Optional. Your tender alerts come either way.</span></label>'
        '<label class="check"><input name="partner_opt_in" type="checkbox">'
        '<span>Send me offers from selected partners, such as bid writers and insurers. Optional.</span></label>'
        '<button class="btn dark" type="submit">Start free</button>'
        '<p class="msg" id="signup-msg" role="status" aria-live="polite"></p>'
        '<span class="fine">We never sell or share your details. See the <a href="/privacy/">privacy notice</a>.</span>'
        '</form><script src="/signup.js" defer></script>')


def slug(name: str) -> str:
    return "".join(ch if ch.isalnum() else "-" for ch in name.lower()).strip("-").replace("--", "-")


def category_slug(category: str) -> str:
    return slug(CATEGORY_LABELS[category])


HEADER = ('<div class="night"><header><div class="wrap"><a class="brand" href="/"><i aria-hidden="true"></i>Noticehawk</a>'
          '<button type="button" class="menu-btn" aria-expanded="false" aria-controls="site-menu"><span aria-hidden="true"></span>Menu</button><nav class="main" id="site-menu" aria-label="Main"><a href="/this-week/">This week</a><a href="/tenders/">Browse tenders</a><a href="/renewals/">Renewals</a><a href="/bid-writing/">Bid writing</a><a href="/tools/">Free tools</a><a href="/guides/">Guides</a><a class="m-only" href="/how-it-works/">How it works</a><a class="m-only" href="/frameworks/">Open frameworks</a><a class="m-only" href="/subcontract-work/">Subcontract work</a><a href="/#pricing">Pricing</a><a href="/login/">Sign in</a>'
          '<a class="btn small" href="/#start">Start free</a></nav></div></header><script>(function(){var h=document.querySelector("header");function fit(){if(h)document.documentElement.style.setProperty("--head-h",h.offsetHeight+"px")}fit();addEventListener("resize",fit);var b=document.querySelector(".menu-btn"),n=document.getElementById("site-menu");if(!b||!n)return;function set(o){n.classList.toggle("open",o);b.setAttribute("aria-expanded",String(o))}b.addEventListener("click",function(e){e.stopPropagation();set(!n.classList.contains("open"))});n.addEventListener("click",function(e){if(e.target.closest("a"))set(false)});document.addEventListener("click",function(e){if(!n.contains(e.target))set(false)});document.addEventListener("keydown",function(e){if(e.key==="Escape")set(false)})})();</script><noscript><style>nav.main{display:flex!important;position:static!important}.menu-btn{display:none!important}</style></noscript></div>')


def listing_pages(stats: dict) -> list[dict]:
    """One page per work type, per region and per pairing that has at least one open tender."""
    rows = [r for r in (stats.get("listings") or [])
            if (r.get("url") or "").startswith(NOTICE_PREFIXES) and r.get("category") in CATEGORY_LABELS and r.get("region") in REGIONS]
    rows.sort(key=lambda r: (int(r["days"]), r["title"]))      # soonest deadline first
    pages = []
    for cat in WORK_TYPES:
        hits = [r for r in rows if r["category"] == cat or cat in (r.get("also") or [])]
        if hits:
            pages.append({"path": f"/tenders/{category_slug(cat)}/", "category": cat, "region": None, "rows": hits})
    for region in REGIONS:
        hits = [r for r in rows if r["region"] == region]
        if hits:
            pages.append({"path": f"/tenders/{slug(region)}/", "category": None, "region": region, "rows": hits})
        for cat in WORK_TYPES:
            both = [r for r in hits if r["category"] == cat or cat in (r.get("also") or [])]
            if both:
                pages.append({"path": f"/tenders/{category_slug(cat)}/{slug(region)}/", "category": cat, "region": region, "rows": both})
    # Closing in the next 14 days, UK-wide and per region: fresh every day, and what someone ready to bid looks for.
    soon = [r for r in rows if int(r["days"]) <= CLOSING_DAYS]
    if soon:
        pages.append({"path": "/tenders/closing-soon/", "category": None, "region": None, "closing": True, "rows": soon})
        for region in REGIONS:
            hits = [r for r in soon if r["region"] == region]
            if hits:
                pages.append({"path": f"/tenders/closing-soon/{slug(region)}/", "category": None, "region": None,
                              "closing": True, "home_region": region, "closing_region": region, "rows": hits})
    # County and council areas with enough open tenders to be worth a page ("Construction tenders in Kent").
    by_place: dict[str, list[dict]] = {}
    for r in rows:
        if r.get("place"):
            by_place.setdefault(place_name(r["place"]), []).append(r)
    for name, hits in sorted(by_place.items()):
        if len(hits) >= PLACE_MIN:
            home = max(REGIONS, key=lambda g: sum(1 for r in hits if r["region"] == g))
            pages.append({"path": f"/tenders/in/{slug(name)}/", "category": None, "region": None, "place": name,
                          "home_region": home, "rows": hits})
            # Each type of work in that area with enough of its own ("Roofing tenders in Kent"): searchers look for
            # "<work> contracts <county>" far more than for a county on its own.
            for cat in WORK_TYPES:
                both = [r for r in hits if r["category"] == cat or cat in (r.get("also") or [])]
                if len(both) >= PLACE_MIN:
                    pages.append({"path": f"/tenders/in/{slug(name)}/{category_slug(cat)}/", "category": cat, "region": None,
                                  "place": name, "home_region": home, "rows": both})
    return pages


PLACE_MIN = 3
CLOSING_DAYS = 14


def place_name(raw: str) -> str:
    """'Kingston upon Hull, City of' -> 'Kingston upon Hull'; 'Bristol, City of' -> 'Bristol'."""
    return raw.split(",")[0].strip()


def place_phrase(region: str) -> str:
    return f"in {region}" if region in ("London", "Wales", "Scotland", "Northern Ireland", "Yorkshire and the Humber") else f"in the {region}"


def listing_title(page: dict) -> str:
    if page.get("place"):
        work = CATEGORY_LABELS[page["category"]] if page.get("category") else "Construction"
        return f"{work} tenders and contracts in {page['place']}"
    if page.get("closing"):
        where = place_phrase(page["closing_region"]) if page.get("closing_region") else "in the UK"
        return f"Construction tenders closing soon {where}"
    work = CATEGORY_LABELS[page["category"]] if page["category"] else "Construction"
    return f"{work} tenders" + (f" {place_phrase(page['region'])}" if page["region"] else " in the UK")


def search_title(page: dict) -> str:
    """The title shown in search results. Searchers type "<work> contracts <region>" ("maintenance contracts north east"),
    so work-type and region pages say "tenders and contracts" there; the page heading stays as it is. Kept to what a
    result shows (60 characters): where that does not fit, the plain title is used."""
    plain = listing_title(page)
    if len(plain) > 60:
        plain = plain.replace("Design and professional services", "Design and professional", 1)
    if page.get("place") or page.get("closing") or " tenders" not in plain:
        return plain
    fuller = plain.replace(" tenders", " tenders and contracts", 1)
    return fuller if len(fuller) <= 60 else plain


def work_note(r: dict, page_category: str | None) -> str | None:
    """On an all-work page, the tender's type of work; on a type-of-work page, only when it is there as an extra."""
    if not page_category:
        return CATEGORY_LABELS.get(r["category"])
    if r["category"] != page_category and r["category"] in CATEGORY_LABELS:
        return f'{CATEGORY_LABELS[r["category"]]}, includes {CATEGORY_LABELS[page_category].lower()}'
    return None


def good_first_bid(r: dict) -> bool:
    """A smaller single contract with time left to bid; the same test the email alerts use, less what only they know."""
    v = r.get("value")
    return bool(v and 5000 <= float(v) <= 150000 and int(r["days"]) >= 10
                and not re.search(r"framework|dynamic (market|purchasing)|\bDPS\b", r["title"], re.I))


def price_box(what: str = "bid") -> str:
    """The free pricing worksheet, offered wherever a firm is about to price a tender or a subcontract package."""
    return ('<aside class="bid-box price-box" aria-label="Pricing help"><div><strong>Need help with the price?</strong>'
            f'<p>Build your {what} up from labour, materials, overheads and profit with our free pricing worksheet. No sign-up.</p></div>'
            '<a class="btn outline" href="/tools/bid-pricing-worksheet/">Open the pricing worksheet</a></aside>')


# The day the figures were counted. Closing dates are judged against it, so a build matches its own data.
BUILD_DAY = [date.today()]


def bid_box(cfg: dict, tender: dict | None = None, head: str | None = None, price: bool = False) -> str:
    """The bid writing offer, as a box with its own button. With a tender, the order form opens already filled in for it.
    Empty when bid writing is not on sale, or the tender closes too soon for us to take it."""
    if not (cfg.get("bid_price") and cfg.get("bid_url")):
        return ""
    cost, link, title, button = int(cfg["bid_price"]), "/bid-writing/", head or "No time to write the bid?", "Get a bid written"
    check_link = ""
    if tender:
        try:
            left = (date.fromisoformat(str(tender.get("deadline"))[:10]) - BUILD_DAY[0]).days
        except ValueError:
            return ""
        if left < 4:                     # we need 3 clear days before it closes
            return ""
        from urllib.parse import urlencode
        link += "?" + urlencode({"tender": str(tender.get("title") or "")[:200], "notice": tender.get("url") or "",
                                 "closes": str(tender["deadline"])[:10]}) + "#bid-form"
        title, button = "Want this bid written for you?", "Get this bid written"
        if cfg.get("check_price") and cfg.get("check_payment_link"):
            check_link = "/tender-check/?" + urlencode({"tender": str(tender.get("title") or "")[:200], "notice": tender.get("url") or "",
                                                         "closes": str(tender["deadline"])[:10]}) + "#bid-form"
    return (f'<aside class="bid-box"{' id="bid-box"' if tender else ''} aria-label="Bid writing"><div>'
            f'<strong>{title}</strong><p>Send us the buyer\'s questions and what your firm has done. We write the answers, to the word limits '
            f'and scoring, within 2 working days. £{cost} a tender with no subscription, or included in every paid plan.</p>'
            + (f'<p class="also">Not sure it is worth bidding? <a href="{html.escape(check_link, quote=True)}">Get a £{int(cfg["check_price"])} tender check</a> first.</p>' if check_link else '')
            + ('<p class="also">Pricing it yourself? Use our free <a href="/tools/bid-pricing-worksheet/">pricing worksheet</a>.</p>' if price else '')
            + f'</div><a class="btn dark" href="{html.escape(link, quote=True)}">{button}</a></aside>')


def fill_prompts(out: Path, cfg: dict, stats: dict) -> int:
    """A last pass over the built site: any page about tenders, buyers, renewals or winning work that is missing the
    sign-up form, the bid writing offer or pricing help gets it, at the end of its content. The rules are the ones
    audit.py checks, so a new kind of page is covered as soon as it is listed there."""
    import audit
    cats = {category_slug(c): c for c in WORK_TYPES}
    regions = {slug(r): r for r in REGIONS}
    changed = 0
    for f in out.rglob("index.html"):
        rel = "/" + str(f.relative_to(out)).replace("index.html", "")
        k = audit.kind(rel)
        need = {name for name, _ in audit.NEEDS.get(k, [])}
        if not need:
            continue
        h = f.read_text()
        end = h.rfind("</main>")
        if end < 0 or 'name="robots" content="noindex"' in h:
            continue
        main = h[h.find("<main"):h.rfind("<footer")]
        if k == "tender" and "Read the full notice and bid" not in main:
            continue                                   # closed: nothing left to bid for or price
        add = ""
        has_bid, has_price = audit.BID[1](main), audit.PRICE[1](main)
        if audit.BID[0] in need and not has_bid:
            add += bid_box(cfg, price=audit.PRICE[0] in need and not has_price)
        elif audit.PRICE[0] in need and not has_price:
            add += price_box()
        if audit.SIGNUP[0] in need and not audit.SIGNUP[1](main) and 'id="start"' not in h:
            parts = rel.strip("/").split("/")
            work = next((cats[p] for p in parts if p in cats), None)
            region = next((regions[p] for p in parts if p in regions), None)
            add += ('<section class="start listing-start" id="start"><div class="wrap">'
                    + start_block(cfg, stats.get("rates"), region, work) + '</div></section>')
        if add:
            f.write_text(h[:end] + add + h[end:])
            changed += 1
    return changed


def quick_signup(cfg: dict, page: dict, title: str) -> str:
    """One-field sign-up above the tender list. The page already says which region and type of work the visitor
    wants, so the only thing left to ask for is an email address. Pages that fix only one of the two point to the
    full form further down instead."""
    if not cfg.get("signup_open"):
        return ""
    region, work = page["region"] or page.get("home_region"), page["category"]
    what = html.escape(title[0].lower() + title[1:])
    if not (region and work):
        return (f'<p class="quick-link"><a class="btn dark" href="#start">Get these by email, free</a> '
                '<span class="fine">The best 10 every Monday. No card needed.</span></p>')
    return (
        f'<form class="quick" id="quick-signup" action="{html.escape(cfg["signup_url"], quote=True)}" method="post" novalidate '
        f'data-region="{html.escape(region, quote=True)}" data-work="{html.escape(work, quote=True)}">'
        f'<label for="q-email">Get {what} by email, free</label>'
        '<div class="quick-row"><input id="q-email" name="email" type="email" autocomplete="email" placeholder="Work email" required>'
        '<button class="btn dark" type="submit">Send me these</button></div>'
        '<div class="trap" aria-hidden="true"><label for="q-website">Leave this empty</label>'
        '<input id="q-website" name="website" type="text" tabindex="-1" autocomplete="off"></div>'
        '<p class="fine">The best 10 every Monday. No card needed, and one click to stop. '
        'We never sell or share your details. <a href="/privacy/">Privacy</a>.</p>'
        '<p class="msg" id="quick-msg" role="status" aria-live="polite"></p></form>')


STATS: dict = {}   # the feed for the build in hand, for blocks that listing pages share


def render_listing(page: dict, pages: list[dict], cfg: dict, updated_text: str, rates: list | None = None) -> tuple[str, str]:
    rows, title = page["rows"], listing_title(page)
    shown = rows[:12]
    body_rows = "\n".join(
        f'<tr><td><a href="{html.escape(extras.LINKS["tender"].get(r["url"], r["url"]), quote=True)}" rel="noopener">{html.escape(r["title"])}</a>'
        f'<small>{html.escape(" · ".join(x for x in (None if page["region"] else r["region"], work_note(r, page["category"])) if x))}</small>'
        + ('<small class="first-bid">Good first bid</small>' if good_first_bid(r) else "")
        + (f'<small class="checks">Check: {html.escape(", ".join(r["checks"]).lower())}</small>' if r.get("checks") else "") + '</td>'
        f'<td class="muted">{html.escape(r.get("buyer") or "Not stated")}</td>'
        f'<td class="num" data-label="Value">{money(r.get("value"))}</td>'
        f'<td class="num" data-label="Closes in">{int(r["days"])} day{"" if int(r["days"]) == 1 else "s"}</td></tr>' for r in shown)
    n = len(rows)
    more = (f'<p class="more">Showing the {len(shown)} closing soonest of {n}. Subscribers get every one, scored for a firm their size.</p>'
            if n > len(shown) else "")
    def related(label, items):
        links = "".join(f'<li><a href="{p["path"]}">{html.escape(text)}<span>{len(p["rows"])}</span></a></li>' for text, p in items)
        return f'<h2 class="sub">{label}</h2><ul class="chips links">{links}</ul>' if links else ""
    if page.get("closing"):
        rel = related("Closing soon by region", [(p["closing_region"], p) for p in pages
                                                 if p.get("closing_region") and p is not page])
    elif page.get("place"):
        home = page["home_region"]
        rel = related(f"By type of work in {page['place']}",
                      [(CATEGORY_LABELS[p["category"]], p) for p in pages
                       if p.get("place") == page["place"] and p["category"] and p is not page])
        if page["category"]:
            rel += related(f"{CATEGORY_LABELS[page['category']]} tenders in other areas",
                           [(p["place"], p) for p in pages if p.get("place") and p["category"] == page["category"]
                            and p.get("place") != page["place"]])
        rel += related(f"Other areas {place_phrase(home)}",
                       [(p["place"], p) for p in pages if p.get("place") and not p["category"]
                        and p.get("home_region") == home and p.get("place") != page["place"]])
        rel += related("Whole region", [(p["region"], p) for p in pages
                                        if p["region"] == home and not p["category"] and not p.get("place")])
    elif page["category"] and page["region"]:
        rel = related(f"{CATEGORY_LABELS[page['category']]} tenders in other regions",
                      [(p["region"], p) for p in pages if p["category"] == page["category"] and p["region"] and p is not page])
        rel += related(f"Other work {place_phrase(page['region'])}",
                       [(CATEGORY_LABELS[p["category"]], p) for p in pages if p["region"] == page["region"] and p["category"] and p is not page])
    elif page["category"]:
        rel = related("By region", [(p["region"], p) for p in pages if p["category"] == page["category"] and p["region"]])
    else:
        rel = related("By type of work", [(CATEGORY_LABELS[p["category"]], p) for p in pages if p["region"] == page["region"] and p["category"]])
    crumbs = [("Home", "/"), ("Tenders", "/tenders/")]
    if page.get("place") and page["category"]:
        crumbs.append((f"Construction tenders and contracts in {page['place']}", f"/tenders/in/{slug(page['place'])}/"))
    elif page["category"] and page["region"]:
        crumbs.append((CATEGORY_LABELS[page["category"]], f"/tenders/{category_slug(page['category'])}/"))
    crumbs.append((title, page["path"]))
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": cfg["site_url"] + path} for i, (name, path) in enumerate(crumbs)]},
        {"@type": "ItemList", "name": title, "numberOfItems": n, "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": r["title"], "url": r["url"]} for i, r in enumerate(shown)]}]}
    iso = datetime.strptime(updated_text, "%d %B %Y").strftime("%Y-%m-%d")
    ld["@graph"].append({"@type": "CollectionPage", "name": title, "url": cfg["site_url"] + page["path"], "dateModified": iso})
    head = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"
    trail = " › ".join(f'<a href="{path}">{html.escape(name)}</a>' for name, path in crumbs[:-1])
    body = (HEADER + '<main id="main" class="doc wide">'
            f'<p class="trail">{trail}</p><h1>{html.escape(title)}</h1>'
            + (f'<p class="lede dark">{n} public-sector tender{"" if n == 1 else "s"} close{"s" if n == 1 else ""} in the next '
               f'{CLOSING_DAYS} days, as of {updated_text}. If you are ready to bid, these are the ones to look at now; '
               'each links to the official notice and its documents.</p>' if page.get("closing") else
               f'<p class="lede dark">{n} open public-sector tender{"" if n == 1 else "s"} on {updated_text}, '
               f'checked daily against the official notice services. The next closes in {int(rows[0]["days"])} days.</p>')
            + quick_signup(cfg, page, title)
            + '<div class="tablebox light"><table class="rows"><thead><tr><th scope="col">Tender</th><th scope="col">Buyer</th>'
            f'<th scope="col">Value</th><th scope="col">Closes</th></tr></thead><tbody>{body_rows}</tbody></table></div>'
            + ('<p class="fine"><span class="first-bid">Good first bid</span> marks a smaller contract with at least 10 days left to bid: '
               'a sensible first public tender for a firm that has not bid before.</p>' if any(good_first_bid(r) for r in shown) else "")
            + f'<p class="fine">Last updated <time datetime="{iso}">{updated_text}</time>. Closing dates and values come from the official notice; open it to check before you bid.</p>'
            + bid_box(cfg, price=True) + f'{more}' + (extras.work_block(SimpleNamespace(CATEGORY_LABELS=CATEGORY_LABELS), STATS, page["region"]) if page["region"] else "")
            + '<section class="start listing-start" id="start"><div class="wrap">'
            + start_block(cfg, rates, page["region"] or page.get("home_region"), page["category"]).replace(
                "<h2>Start with up to 10 tenders every Monday, free.</h2>",
                f"<h2>Get {html.escape(title[0].lower() + title[1:])} by email, free.</h2>")
            + f'</div></section>{rel}</main>')
    return body, head


PART_LABELS = [("fit", "Fit with your work"), ("value", "Contract size"), ("time", "Time to bid"),
               ("sme", "Suits smaller firms"), ("detail", "Detail in the notice")]


def closing_text(days: int) -> str:
    return f"closes in {days} day{'' if days == 1 else 's'}"


def example_alert(stats: dict, updated_text: str) -> str:
    """A subscriber email laid out as it arrives, using this week's live sample tenders."""
    cards = []
    for r in (stats.get("sample") or [])[:4]:
        url = r.get("url") or ""
        if not url.startswith(NOTICE_PREFIXES):
            continue
        parts = r.get("parts") or {}
        line = " · ".join(f"{label} {parts[k][0]}/{parts[k][1]}" for k, label in PART_LABELS if k in parts)
        missing = parts.get("missing") or []
        meta = " | ".join(x for x in (r.get("region"), CATEGORY_LABELS.get(r.get("category"), ""), money(r.get("value")),
                                      closing_text(int(r["days"]))) if x)
        cards.append(
            '<div class="mail-item"><span class="score high">' + str(int(r["score"])) + '</span><div>'
            f'<a href="{html.escape(url, quote=True)}" rel="noopener">{html.escape(r["title"])}</a>'
            f'<p>{html.escape(r.get("buyer") or "Buyer not stated")}</p><p>{html.escape(meta)}</p>'
            f'<p class="why">{html.escape(r.get("reason") or "")}</p>'
            + (f'<p class="why">{html.escape(line)}</p>' if line else "")
            + (f'<p class="check"><strong>Check first:</strong> Not stated in the notice: {html.escape(", ".join(missing))}.</p>' if missing else "")
            + '<p class="remind">AI assist: what this bid needs · Remind me before this closes</p></div></div>')
    if not cards:
        cards.append('<p>This week\'s example is being refreshed.</p>')
    return (HEADER + '<main id="main" class="doc"><h1>What a Noticehawk alert looks like</h1>'
            f'<p class="lede dark">This is the Monday email a paying subscriber receives, filled with real tenders open on {updated_text}. '
            'Yours contains only your regions and your type of work.</p>'
            '<div class="mail"><div class="mail-head"><strong>Noticehawk</strong>'
            f'<span>{len(cards)} tenders for you this week</span></div>' + "".join(cards)
            + '<div class="mail-foot">You are on the Professional plan. Change your regions and work types, or unsubscribe, from any email.</div></div>'
            '<h2>What each part means</h2><ul>'
            '<li><strong>The score</strong> is out of 100. <a href="/how-it-works/">How it is worked out</a>.</li>'
            '<li><strong>The points line</strong> shows where the score came from, so you can see at a glance why a tender ranks where it does.</li>'
            '<li><strong>Check first</strong> flags anything the notice leaves out and anything that should give you pause, such as a short deadline.</li>'
            '<li><strong>Remind me</strong> adds the tender to your shortlist. You get a reminder seven days and two days before it closes.</li>'
            '</ul><p>Free accounts get up to 10 scored tenders every Monday, plus a Thursday top-up when new ones match. Paid alerts also list contracts coming up for renewal, '
            'and Professional and Premium add newly awarded contracts near you.</p>'
            '<div class="cta-box"><div><strong>Get this for your region.</strong><span>Up to 10 tenders every Monday free, no card needed.</span></div>'
            '<a class="btn" href="/#start">Start free</a></div></main>')


def weekly_digest(stats: dict, updated_text: str, cfg: dict) -> tuple[str, str]:
    """The ten most interesting tenders published in the last week, with links to the official notices."""
    rows = [r for r in (stats.get("digest") or []) if (r.get("url") or "").startswith(NOTICE_PREFIXES)][:10]
    body_rows = "\n".join(
        f'<tr><td><a href="{html.escape(r["url"], quote=True)}" rel="noopener">{html.escape(r["title"])}</a>'
        f'<small>{html.escape(" · ".join(x for x in (r.get("region"), CATEGORY_LABELS.get(r.get("category"), "")) if x))}</small></td>'
        f'<td class="muted">{html.escape(r.get("buyer") or "Not stated")}</td>'
        f'<td class="num" data-label="Value">{money(r.get("value"))}</td>'
        f'<td class="num" data-label="Closes in">{int(r["days"])} days</td></tr>' for r in rows)
    if not rows:
        body_rows = '<tr><td colspan="4" class="muted">This week\'s list is being put together.</td></tr>'
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Construction tenders worth a look this week",
          "numberOfItems": len(rows), "itemListElement": [
              {"@type": "ListItem", "position": i + 1, "name": r["title"], "url": r["url"]} for i, r in enumerate(rows)]}
    head = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"
    body = (HEADER + '<main id="main" class="doc wide"><h1>Construction tenders worth a look this week</h1>'
            f'<p class="lede dark">The {len(rows) or "ten"} highest-scoring UK public-sector construction and building maintenance tenders '
            f'published in the last week, as of {updated_text}. Each links to its official notice.</p>'
            '<div class="tablebox light"><table class="rows"><thead><tr><th scope="col">Tender</th><th scope="col">Buyer</th>'
            f'<th scope="col">Value</th><th scope="col">Closes in</th></tr></thead><tbody>{body_rows}</tbody></table></div>'
            '<p class="more">This list is the same for everyone. Subscribers get the tenders for their own regions and type of work, with a score for each. '
            '<a href="/example-alert/">See an example alert</a>.</p>'
            '<div class="cta-box"><div><strong>Get your own list every Monday.</strong>'
            '<span>Up to 10 every Monday free, or every matching tender with a score out of 100 from £29 a month.</span></div>'
            '<a class="btn" href="/#start">Start free</a></div>'
            '<p><a href="/tenders/">Browse all open tenders by region and type of work</a></p></main>')
    return body, head


# The guides, in the order listed on /guides/. New guides are added to guides.json by the guide desk (claude/guide_desk.md).
_GUIDE_DATA = json.loads((ROOT / "guides.json").read_text())["guides"]
GUIDES = [(g["slug"], g["title"], g["description"]) for g in _GUIDE_DATA]
GUIDE_DATES = {g["slug"]: g["date"] for g in _GUIDE_DATA}
GUIDE_CTA = ('<div class="cta-box"><div><strong>Get the tenders for your region and type of work every Monday.</strong>'
             '<span>Up to 10 every Monday free, or every matching tender scored out of 100, with AI assist to show what each bid needs, from £29 a month. <a href="/#compare">What each plan includes</a>.</span></div>'
             '<a class="btn" href="/#start">Start free</a></div>')


HOME_GUIDES = [
    ("winning-public-sector-work-small-construction-firms", "How small construction firms win public-sector work",
     "Choosing tenders you can win, what to have ready, and how to use buyers' feedback."),
    ("tender-paperwork-checklist", "The paperwork buyers ask for",
     "The insurance, health and safety and financial documents to have ready before a tender lands."),
    ("writing-a-tender-response-that-scores-well", "Writing a tender response that scores well",
     "How tenders are marked, and how to answer quality, price and social value questions."),
]


def guide_cards() -> str:
    return "\n".join(f'<a class="guide-card" href="/guides/{s_}/"><h3>{html.escape(t)}</h3><p>{html.escape(d)}</p>'
                     '<span>Read the guide</span></a>' for s_, t, d in HOME_GUIDES)


def write_guides(base: str, cfg: dict, out: Path, insight: bool) -> list[str]:
    paths = []
    (out / "guides").mkdir()
    for slug_, title, desc in GUIDES:
        body = Template((ROOT / "templates" / "guides" / f"{slug_}.html").read_text()).substitute(header=HEADER, cta=GUIDE_CTA, rival_grid_trade=rival_grid(RIVALS_TRADE), rival_grid_general=rival_grid(RIVALS_GENERAL))
        body = body.replace("</main>", bid_box(cfg) + "</main>", 1)
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc,
              "dateModified": GUIDE_DATES.get(slug_, "2026-11-16"), "author": {"@type": "Organization", "name": "Noticehawk"},
              "publisher": {"@type": "Organization", "name": "Noticehawk"}}
        head = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"
        (out / "guides" / slug_).mkdir()
        (out / "guides" / slug_ / "index.html").write_text(page(base, cfg, f"/guides/{slug_}/", f"{title} | Noticehawk", desc, body, head))
        paths.append(f"/guides/{slug_}/")
    items = "".join(f'<li><a href="/guides/{s_}/">{html.escape(t)}</a><br><span class="muted">{html.escape(d)}</span></li>' for s_, t, d in GUIDES)
    items = ('<li><a href="/glossary/">Procurement glossary</a><br>'
             '<span class="muted">What the terms in a tender mean, where you meet them and what to do.</span></li>') + items
    items = ('<li><a href="/templates/">Free tender templates</a><br>'
             '<span class="muted">Cover letter, method statement, RAMS, social value statement, capability statement and more, to copy or download.</span></li>') + items
    if insight:
        items = ('<li><a href="/insights/">Monthly market reports</a><br>'
                 '<span class="muted">Construction contracts awarded by public bodies each month: values, types of work, buyers and winners.</span></li>'
                 '<li><a href="/buyers/">Public buyers</a><br>'
                 '<span class="muted">What each busy public buyer awards, the firms that win most often, and what is open now.</span></li>') + items
    body = (HEADER + '<main id="main" class="doc"><h1>Guides for construction firms bidding for public work</h1>'
            f'<ul class="guides">{items}</ul>{GUIDE_CTA}</main>')
    (out / "guides" / "index.html").write_text(page(base, cfg, "/guides/", "Guides to public-sector construction tenders | Noticehawk",
                                                    "Plain-English guides to finding and winning UK public-sector construction and maintenance tenders.", body))
    (out / "guides.json").write_text(json.dumps({"guides": _GUIDE_DATA}, ensure_ascii=False))
    return ["/guides/"] + paths


ANSWERS = json.loads((Path(__file__).parent / "answers.json").read_text())["answers"]


def _md(text: str) -> str:
    """**bold** in an answer paragraph, everything else escaped."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(text))


def write_answers(base: str, cfg: dict, out: Path, rates: list | None) -> list[str]:
    """Short pages that answer one question each, the answer first: what search engines and AI assistants quote."""
    paths = []
    (out / "answers").mkdir()
    for a in ANSWERS:
        path = f"/answers/{a['slug']}/"
        ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{
            "@type": "Question", "name": a["q"],
            "acceptedAnswer": {"@type": "Answer", "text": a["short"] + " " + " ".join(re.sub(r"\*\*", "", b) for b in a["body"])}}]}
        head = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"
        links = "".join(f'<li><a href="{html.escape(u, quote=True)}">{html.escape(t)}</a></li>' for t, u in a["links"])
        others = "".join(f'<li><a href="/answers/{o["slug"]}/">{html.escape(o["q"])}</a></li>' for o in ANSWERS if o is not a)
        body = (HEADER + '<main id="main" class="doc">'
                '<p class="trail"><a href="/">Home</a> › <a href="/answers/">Questions</a></p>'
                f'<h1>{html.escape(a["q"])}</h1><p class="lede dark">{html.escape(a["short"])}</p>'
                + "".join(f"<p>{_md(b)}</p>" for b in a["body"])
                + f'<h2 class="sub">Read next</h2><ul>{links}</ul>'
                + '<section class="start listing-start" id="start"><div class="wrap">' + start_block(cfg, rates) + '</div></section>'
                + f'<h2 class="sub">Other questions</h2><ul>{others}</ul></main>')
        (out / "answers" / a["slug"]).mkdir()
        (out / "answers" / a["slug"] / "index.html").write_text(page(base, cfg, path, f"{a['q']} | Noticehawk", a["short"][:155], body, head))
        paths.append(path)
    index = (HEADER + '<main id="main" class="doc"><h1>Questions about public-sector tenders</h1>'
             '<p class="lede dark">Short, plain answers for small construction, maintenance and cleaning firms.</p><ul>'
             + "".join(f'<li><a href="/answers/{a["slug"]}/">{html.escape(a["q"])}</a></li>' for a in ANSWERS)
             + '</ul><p>For longer reads, see the <a href="/guides/">guides</a>.</p></main>')
    (out / "answers" / "index.html").write_text(page(base, cfg, "/answers/", "Questions about public-sector tenders | Noticehawk",
                                                     "Short, plain answers about finding and winning public-sector contracts.", index))
    return ["/answers/"] + paths


def json_ld(cfg: dict) -> str:
    site = cfg["site_url"]
    graph = [
        {"@type": "Organization", "@id": f"{site}/#org", "name": "Noticehawk", "url": site,
         "email": cfg["contact_email"], "logo": f"{site}/favicon.svg",
         "description": "Tender alerts built for small UK construction, building maintenance and cleaning firms."},
        {"@type": "WebSite", "@id": f"{site}/#site", "url": site, "name": "Noticehawk",
         "publisher": {"@id": f"{site}/#org"}, "inLanguage": "en-GB"},
        {"@type": "Service", "name": "Noticehawk tender alerts", "provider": {"@id": f"{site}/#org"},
         "areaServed": "GB", "serviceType": "Public-sector tender alerts for construction and building maintenance",
         "offers": [{"@type": "Offer", "name": n, "price": p, "priceCurrency": "GBP"}
                    for n, p in (("Free", "0"), ("Basic", "29"), ("Professional", "79"), ("Premium", "149"))]},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
    ]
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{data}</script>'


def analytics(cfg: dict, head_extra: str) -> str:
    """Cookie-free visit counting on public pages only.

    Account pages (marked noindex) carry a personal link in their address, so they are never measured.
    """
    token = cfg.get("analytics_token")
    if not token or "noindex" in head_extra:
        return ""
    # A device switched off with ?team=on (our own phones and laptops) is not counted.
    beacon = json.dumps(json.dumps({"token": token}))
    return ('<script>(function(){var off=false;try{var t=new URLSearchParams(location.search).get("team");'
            'if(t==="on")localStorage.setItem("nh_team","1");if(t==="off")localStorage.removeItem("nh_team");'
            'off=localStorage.getItem("nh_team")==="1";}catch(e){}if(off)return;var s=document.createElement("script");s.defer=true;'
            's.src="https://static.cloudflareinsights.com/beacon.min.js";s.setAttribute("data-cf-beacon",' + beacon + ');'
            'document.head.appendChild(s);})();</script>')


_ASSET = re.compile(r'(href|src)="/([a-z]+\.(?:css|js))"')
_ASSET_VERSIONS: dict[str, str] = {}


def _versioned(match) -> str:
    """Add a short fingerprint to our own stylesheet and scripts, so browsers and Cloudflare
    fetch the new file as soon as it changes instead of showing a cached old one."""
    name = match.group(2)
    if name not in _ASSET_VERSIONS:
        f = ROOT / "static" / name
        _ASSET_VERSIONS[name] = hashlib.sha256(f.read_bytes()).hexdigest()[:10] if f.exists() else ""
    v = _ASSET_VERSIONS[name]
    return f'{match.group(1)}="/{name}{"?v=" + v if v else ""}"'


def short_title(title: str) -> str:
    """Search results show about 60 characters; Google adds the site name itself, so drop ours when it would cut the title."""
    title = title.strip()
    if len(title) > 60 and title.endswith(" | Noticehawk"):
        return title[: -len(" | Noticehawk")]
    return title


def short_description(d: str, limit: int = 158) -> str:
    """Keep descriptions inside what search results show: end on a full sentence where we can, else on a whole word."""
    d = " ".join(d.split())
    if len(d) <= limit:
        return d
    cut = d[:limit]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    if end >= 90:
        return cut[: end + 1]
    return cut[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:-–") + "…"


def page(base: str, cfg: dict, path: str, title: str, description: str, body: str, head_extra: str = "",
         canonical: str | None = None) -> str:
    out = Template(base).substitute(
        title=html.escape(short_title(title)), description=html.escape(short_description(description), quote=True),
        canonical=cfg["site_url"] + (canonical or path), head_extra=head_extra, body=body, email=html.escape(cfg["contact_email"]),
        analytics=analytics(cfg, head_extra))
    return _ASSET.sub(_versioned, out)


# Readable titles: the buyer's reference codes and procedure markers dropped (same rules as the alert emails).
_MARKER = re.compile(r"^\s*(\(?\s*(itt|rfq|rfp|itq|eoi|pin|tender)\s*\)?\s*[-:–—]\s*|\(\s*(itt|rfq|rfp|itq)\s*\)\s*)", re.I)
# A leading code: one token with a digit, then a separator; or a token with four or more digits, then a space.
_CODE_SEP = re.compile(r"^\s*(?!(?:19|20)\d\d(?:[-/]\d{2,4})?\s)[A-Za-z]*[A-Za-z0-9/._-]*\d[A-Za-z0-9/._-]*\s*[-:–—]\s+")
_CODE_LONG = re.compile(r"^\s*(?!(?:19|20)\d\d(?:[-/]\d{2,4})?\s)[A-Za-z0-9/._-]*\d{4,}[A-Za-z0-9/._-]*\s+")
_TRAIL = re.compile(r"\s*\(\s*[A-Z0-9][A-Z0-9 /._-]*\d[A-Z0-9 /._-]*\)\s*$")


def tidy_title(title: str | None) -> str:
    if not title:
        return title or ""
    out = title.strip()
    for _ in range(3):
        before = out
        out = _MARKER.sub("", out)
        out = _CODE_SEP.sub("", out)
        out = _CODE_LONG.sub("", out)
        if out == before:
            break
    out = _TRAIL.sub("", out).strip(" -–—:")
    return out if len(out) >= 8 else title.strip()


def build(stats: dict, cfg: dict, out: Path, previous: set[str] | None = None) -> None:
    stats = {**stats, **{k: [{**r, "title": tidy_title(r.get("title")), **({"buyer": content.friendly(r["buyer"])} if r.get("buyer") else {})}
                             for r in (stats.get(k) or [])] for k in ("sample", "listings", "digest")}}
    try:
        BUILD_DAY[0] = date.fromisoformat(str(stats.get("generated_at"))[:10])
    except ValueError:
        BUILD_DAY[0] = date.today()
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "static", out)
    base = (ROOT / "templates" / "base.html").read_text()
    updated = datetime.fromisoformat(stats["generated_at"]).astimezone(timezone.utc)
    updated_text = f"{updated.day} {updated:%B %Y}"
    pages = listing_pages(stats)
    home = Template((ROOT / "templates" / "home.html").read_text()).substitute(
        open_count=f'{int(stats["open_count"]):,}', value_total=money(stats["value_total"]),
        closing_14=f'{int(stats["closing_14"]):,}', updated=updated_text,
        sample_rows=sample_rows(stats.get("sample") or []),
        region_chips=chips(stats.get("regions") or [], None, {p["region"]: p["path"] for p in pages if p["region"] and not p["category"]}),
        category_chips=chips(stats.get("categories") or [], CATEGORY_LABELS, {p["category"]: p["path"] for p in pages if p["category"] and not p["region"] and not p.get("place")}),
        start_block=start_block(cfg, stats.get("rates")),
        bid_box=bid_box(cfg),
        bid_price=int(cfg.get("bid_price") or 0),
        board_posts=extras.work_block(SimpleNamespace(CATEGORY_LABELS=CATEGORY_LABELS), stats, None, "h3"),
        finder=extras.finder(SimpleNamespace(CATEGORY_LABELS=CATEGORY_LABELS), pages),
        bid_line=(f'We write your tender answers from your own evidence: included in every paid plan (1, 5 or 20 a month), or £{int(cfg["bid_price"])} a tender with no subscription. '
                  '<a href="/bid-writing/">How bid writing works</a>.' if cfg.get("bid_price") and cfg.get("bid_url") else ""),
        fourth_stat=(lambda n: f'<div><b>{n:,}</b><span><a href="/renewals/">contracts end in the next 18 months</a></span></div>' if n
                     else '<div><b>Daily</b><span>checked against the official UK notice services</span></div>')(
            sum(int(c["n"]) for c in (stats.get("renewals") or {}).get("counts") or [] if c.get("category") in CATEGORY_LABELS)),
        **pay_links(cfg),
        guide_cards=guide_cards(), compare_table=compare_table(), coverage_table=coverage_table(stats),
        hero_note=("Up to 10 tenders every Monday for your region, free. No card needed." if cfg.get("signup_open")
                   else "Free accounts open shortly: up to 10 tenders every Monday for your region, no card needed."),
        faq_html="\n".join(f"<div><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>" for q, a in FAQ))
    (out / "index.html").write_text(page(
        base, cfg, "/", "Noticehawk: construction and cleaning tender alerts, free",
        f"{int(stats['open_count']):,} open UK public-sector construction tenders, scored for smaller firms "
        "and sent by email each week. Free for up to 10 tenders every Monday.",
        home, json_ld(cfg)))
    for name, title, description in (
            ("privacy", "Privacy notice | Noticehawk", "How Noticehawk collects, uses and protects personal data."),
            ("terms", "Terms of service | Noticehawk", "The terms that apply to the Noticehawk tender alert service.")):
        body = Template((ROOT / "templates" / f"{name}.html").read_text()).substitute(email=html.escape(cfg["contact_email"]))
        (out / name).mkdir()
        (out / name / "index.html").write_text(page(base, cfg, f"/{name}/", title, description, body))
    how = Template((ROOT / "templates" / "how-it-works.html").read_text()).substitute(
        header=HEADER, email=html.escape(cfg["contact_email"]), coverage_table=coverage_table(stats))
    (out / "how-it-works").mkdir()
    (out / "how-it-works" / "index.html").write_text(page(
        base, cfg, "/how-it-works/", "How Noticehawk works: sources, checks and scoring | Noticehawk",
        "Where Noticehawk's tenders come from, how often they are checked, how changed and withdrawn notices are handled, and how each score out of 100 is worked out.", how))
    (out / "example-alert").mkdir()
    (out / "example-alert" / "index.html").write_text(page(
        base, cfg, "/example-alert/", "Example tender alert email | Noticehawk",
        "See the weekly email a Noticehawk subscriber receives: scored construction tenders with the points behind each score and what to check first.",
        example_alert(stats, updated_text)))
    helpers = SimpleNamespace(bid_box=bid_box, price_box=price_box, HEADER=HEADER, CATEGORY_LABELS=CATEGORY_LABELS, NOTICE_PREFIXES=NOTICE_PREFIXES, money=money,
                              slug=slug, tidy_title=tidy_title, page=page, category_slug=category_slug, place_phrase=place_phrase,
                              quick_signup=quick_signup, firm_cell=extras.firm_cell, REGIONS=REGIONS)
    extras.setup_links(helpers, stats)
    extras.LISTS.clear()
    extras.LISTS.update(p["path"] for p in pages)
    STATS.clear()
    STATS.update(stats)
    made = content.write(helpers, base, cfg, out, stats, pages, updated_text)
    insight = made["insights"]
    digest_body, digest_head = weekly_digest(stats, updated_text, cfg)
    if made["weekly"]:
        digest_body = digest_body.replace(
            '<p><a href="/tenders/">Browse all open tenders by region and type of work</a></p>',
            '<h2 class="sub">New this week by region</h2><ul class="chips links">'
            + "".join(f'<li><a href="{p}">{html.escape(t)}</a></li>' for t, p in made["weekly"])
            + '</ul><p><a href="/tenders/">Browse all open tenders by region and type of work</a></p>')
    (out / "this-week").mkdir(exist_ok=True)
    (out / "this-week" / "index.html").write_text(page(
        base, cfg, "/this-week/", "Construction tenders worth a look this week | Noticehawk",
        f"The highest-scoring UK public-sector construction and building maintenance tenders published in the last week, updated {updated_text}.",
        digest_body, digest_head))
    guide_paths = write_guides(base, cfg, out, bool(insight)) + write_answers(base, cfg, out, stats.get("rates"))
    guide_paths += extras.write_renewals(helpers, base, cfg, out, stats, updated_text)
    guide_paths += extras.write_tools(helpers, base, cfg, out, stats, pages, start_block(cfg, stats.get("rates")))
    guide_paths += extras.write_bid(helpers, base, cfg, out)
    guide_paths += extras.write_check(helpers, base, cfg, out)
    guide_paths += extras.write_ai(helpers, base, cfg, out)
    supplier_paths = extras.write_suppliers(helpers, base, cfg, out, stats, updated_text, start_block(cfg, stats.get("rates")))
    guide_paths += supplier_paths
    tender_paths = extras.write_tenders(helpers, base, cfg, out, stats, pages, start_block(cfg, stats.get("rates")))
    guide_paths += extras.write_work(helpers, base, cfg, out, stats, pages, start_block(cfg, stats.get("rates")))
    guide_paths += tender_paths + extras.write_report(helpers, base, cfg, out, stats, updated_text, start_block(cfg, stats.get("rates")))
    guide_paths += specialisms.write(helpers, base, cfg, out, stats, updated_text)
    guide_paths += tender_templates.write(helpers, base, cfg, out)
    guide_paths += glossary.write(helpers, base, cfg, out)
    guide_paths += yearly.write(helpers, base, cfg, out, stats, updated_text, start_block(cfg, stats.get("rates")))
    guide_paths += extras.write_portals(helpers, base, cfg, out, stats, updated_text, start_block(cfg, stats.get("rates")))
    simple = ('<div class="night"><header><div class="wrap"><a class="brand" href="/"><i aria-hidden="true"></i>Noticehawk</a>'
              '</div></header></div><main id="main" class="doc"><h1>{h}</h1><p>{p}</p><p><a class="btn dark" href="/">Back to the homepage</a></p></main>')
    (out / "welcome").mkdir()
    (out / "welcome" / "index.html").write_text(page(
        base, cfg, "/welcome/", "Welcome | Noticehawk", "Your Noticehawk subscription is set up.",
        simple.format(h="You're in.", p="Thank you. Your subscription is set up and a receipt is on its way from Stripe. "
                      "If you have not chosen your regions and type of work yet, we will email you a link to do it. "
                      "Your first alert arrives on the Monday after that."), '<meta name="robots" content="noindex">'))
    (out / "copy").mkdir()
    (out / "copy" / "index.html").write_text(page(
        base, cfg, "/copy/", "Alert copies | Noticehawk", "Confirm or stop copies of Noticehawk tender alerts.",
        '<div class="night"><header><div class="wrap"><a class="brand" href="/"><i aria-hidden="true"></i>Noticehawk</a>'
        f'</div></header></div><main id="main" class="doc" data-api="{html.escape(cfg["preferences_url"], quote=True)}">'
        '<div id="c-ok" hidden><h1>You\'re confirmed.</h1><p>You will now get a copy of the tender alerts for this account: the full list on Monday, and new matches on weekdays. Every copy has a link to stop them.</p></div>'
        '<div id="c-stop" hidden><h1>Stop these copies?</h1><p>You will no longer be sent copies of these tender alerts. The account holder keeps theirs.</p>'
        '<p><button class="btn dark" id="c-go" type="button">Stop the copies</button></p></div>'
        '<div id="c-done" hidden><h1>Stopped.</h1><p>You will not be sent any more copies, and your address has been removed from the account.</p></div>'
        '<div id="c-bad" hidden><h1>That link did not work.</h1><p>It may already have been used, or the account holder has changed the address. '
        f'Email <a href="mailto:{html.escape(cfg["contact_email"])}">{html.escape(cfg["contact_email"])}</a> and we will sort it out.</p></div>'
        '<p><a class="btn outline" href="/">About Noticehawk</a></p></main><script src="/copy.js" defer></script>', '<meta name="robots" content="noindex">'))
    (out / "confirmed").mkdir()
    (out / "confirmed" / "index.html").write_text(page(
        base, cfg, "/confirmed/", "Email confirmed | Noticehawk", "Your Noticehawk email address is confirmed.",
        '<div class="night"><header><div class="wrap"><a class="brand" href="/"><i aria-hidden="true"></i>Noticehawk</a>'
        '</div></header></div><main id="main" class="doc">'
        '<div id="ok"><h1>You\'re confirmed.</h1><p>Your free tender alerts are switched on. '
        'The first one arrives on Monday, with up to 10 tenders for your region and type of work.</p></div>'
        '<div id="bad" hidden><h1>That link did not work.</h1><p>It may have been copied incompletely. '
        f'Sign up again from the homepage, or email <a href="mailto:{html.escape(cfg["contact_email"])}">{html.escape(cfg["contact_email"])}</a> and we will sort it out.</p></div>'
        '<p><a class="btn dark" href="/">Back to the homepage</a></p></main>'
        '<script>if(new URLSearchParams(location.search).get("status")){document.getElementById("ok").hidden=true;'
        'document.getElementById("bad").hidden=false}</script>', '<meta name="robots" content="noindex">'))
    for p in pages:
        body, head = render_listing(p, pages, cfg, updated_text, stats.get("rates"))
        target = out / p["path"].strip("/")
        target.mkdir(parents=True, exist_ok=True)
        title = search_title(p)
        (target / "index.html").write_text(page(
            base, cfg, p["path"], f"{title} | Noticehawk",
            f"{len(p['rows'])} open {title[0].lower() + title[1:]}, updated {updated_text}. Buyer, value and closing date for each, with a link to the official notice.",
            body, head))
    open_now = int(stats.get("open_count") or 0)
    newest = sorted((t for t in stats.get("tenders") or [] if t.get("open") and t.get("published")),
                    key=lambda t: (str(t["published"]), str(t["id"])), reverse=True)[:10]
    newest_html = ('<h2 class="sub">Newest construction tenders</h2><ul class="newest">' + "".join(
        f'<li><a href="{extras.tender_path(helpers, t)}">{html.escape(tidy_title(t["title"]))}</a>'
        f'<span>{html.escape(content.friendly(t["buyer"]))}'
        + (f' · {html.escape(t["region"])}' if t.get("region") else '')
        + (f' · {money(t["value"])}' if (t.get("value") or 0) > 0 else '')
        + f' · closes {extras._day(t["deadline"])}</span></li>' for t in newest) + '</ul>' + ('<p><a href="/reports/tender-portals/">Which tender portals buyers use</a></p>' if (out / "reports" / "tender-portals" / "index.html").exists() else '')) if newest else ''
    hub_faq = [
        ("Where are UK construction tenders published?",
         "Public bodies in England must publish contracts over set values on Find a Tender, and many publish smaller ones on "
         "Contracts Finder or their own portals. Scotland, Wales and Northern Ireland each have their own portals. Noticehawk brings "
         "the construction, building maintenance and cleaning tenders from these together on one page, updated daily."),
        ("Are construction tenders free to see and bid for?",
         "Yes. Public-sector tenders are free to read and to bid for: the buyer's documents are on the official notice, and there is "
         "no fee to submit a bid. Browsing them here is free too, with no sign-up."),
        ("Can a small firm win construction tenders?",
         "Yes. Most public construction contracts are small: in the last year the typical contract was worth well under £250,000, and "
         "thousands of different firms won one. Councils, housing associations, schools and NHS trusts all buy repairs, maintenance "
         "and refurbishment from local firms."),
        ("How do I get construction tenders sent to me?",
         "Sign up free and choose your region and type of work. Noticehawk emails up to 10 matching tenders every Monday, and paid "
         "plans send every match with a score out of 100.")]
    faq_html = ('<h2 class="sub">Construction tenders: common questions</h2><div class="faq">'
                + "".join(f'<div><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in hub_faq) + '</div>')
    hub_ld = content.ld_script({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in hub_faq]})
    index_body = (HEADER + '<main id="main" class="doc wide"><h1>Construction tenders</h1>'
                  f'<p class="lede dark">{open_now:,} UK public-sector construction, building maintenance and cleaning tenders open on {updated_text}, '
                  'from councils, housing associations, schools, the NHS and central government. Free to browse, by type of work, region and county.</p>'
                  '<form class="quick" action="/tools/tender-search/" method="get" role="search"><label for="tq">Search every open tender</label>'
                  '<div class="quick-row"><input id="tq" name="q" type="search" placeholder="For example: roof, school, Kent"><button class="btn dark" type="submit">Search</button></div></form>'
                  '<h2 class="sub">By type of work</h2>'
                  '<p class="fine">A tender that covers more than one type of work, such as a refurbishment that includes a new roof, '
                  'is listed under each, so these add up to more than the number of tenders.</p><ul class="chips links">'
                  + "".join(f'<li><a href="{p["path"]}">{html.escape(CATEGORY_LABELS[p["category"]])}<span>{len(p["rows"])}</span></a></li>' for p in pages if p["category"] and not p["region"] and not p.get("place"))
                  + '</ul><h2 class="sub">By region</h2><ul class="chips links">'
                  + "".join(f'<li><a href="{p["path"]}">{html.escape(p["region"])}<span>{len(p["rows"])}</span></a></li>' for p in pages if p["region"] and not p["category"])
                  + '</ul><h2 class="sub">Closing in the next 14 days</h2><ul class="chips links">'
                  + "".join(f'<li><a href="{p["path"]}">{html.escape(p.get("closing_region") or "Whole UK")}<span>{len(p["rows"])}</span></a></li>'
                            for p in pages if p.get("closing"))
                  + '</ul><h2 class="sub">By county and council area</h2><ul class="chips links">'
                  + "".join(f'<li><a href="{p["path"]}">{html.escape(p["place"])}<span>{len(p["rows"])}</span></a></li>'
                            for p in sorted((p for p in pages if p.get("place") and not p["category"]), key=lambda p: p["place"]))
                  + '</ul>' + specialisms.hub_links(stats) + newest_html + faq_html + '<div class="cta-box"><div><strong>Get your tenders by email every Monday.</strong>'
                  '<span>Up to 10 every Monday free, or every matching tender with a score out of 100 from £29 a month.</span></div>'
                  '<a class="btn" href="/#start">Start free</a></div></main>')
    (out / "tenders").mkdir(exist_ok=True)
    (out / "tenders" / "index.html").write_text(page(
        base, cfg, "/tenders/", f"Construction tenders UK: {open_now:,} open now, free to browse | Noticehawk",
        f"{open_now:,} open UK construction, building maintenance and cleaning tenders, updated daily. Browse by type of work, region "
        "and county, free with no sign-up, or get them by email every Monday.", index_body, hub_ld))
    (out / "preferences").mkdir()
    (out / "preferences" / "index.html").write_text(page(
        base, cfg, "/preferences/", "Your regions and work types | Noticehawk", "Choose the tenders Noticehawk sends you.",
        HEADER + '<main id="main" class="doc"><h1>Your regions and work types</h1>'
        '<p id="pref-intro">Loading your choices…</p>'
        f'<form id="prefs" hidden data-api="{html.escape(cfg["preferences_url"], quote=True)}">'
        '<fieldset><legend>Regions <span class="fine" id="region-limit"></span></legend><div class="ticks" id="regions">'
        + "".join(f'<label><input type="checkbox" name="regions" value="{html.escape(r)}"><span>{html.escape(r)}</span></label>' for r in REGIONS)
        + '</div></fieldset><fieldset><legend>Types of work <span class="fine" id="trade-limit"></span></legend><div class="ticks" id="trades">'
        + "".join(f'<label><input type="checkbox" name="trades" value="{w}"><span>{html.escape(CATEGORY_LABELS[w])}</span></label>' for w in WORK_TYPES)
        + '</div></fieldset>'
        '<fieldset id="fit" hidden><legend>Contract size</legend>'
        '<p class="fine">Tell us what you take on and your scores will reflect your firm, not a typical small one.</p>'
        '<label for="min_value">Smallest contract worth bidding for</label>'
        '<select id="min_value"><option value="">Any size</option><option value="10000">£10,000</option><option value="25000">£25,000</option><option value="50000">£50,000</option><option value="100000">£100,000</option><option value="250000">£250,000</option></select>'
        '<label for="max_value">Largest contract you would take on</label>'
        '<select id="max_value"><option value="">Any size</option><option value="100000">£100,000</option><option value="250000">£250,000</option><option value="500000">£500,000</option><option value="1000000">£1 million</option><option value="2000000">£2 million</option><option value="5000000">£5 million</option></select></fieldset>'
        '<fieldset id="profile" hidden><legend>Your business</legend>'
        '<p class="fine">The more we know about your firm, the better the scores and the order of your tenders match it. All of this is optional.</p>'
        '<label for="base_postcode">Your base postcode</label>'
        '<input id="base_postcode" type="text" autocomplete="postal-code" placeholder="e.g. TN9 1AA" maxlength="8">'
        '<label for="max_miles">How far you travel for work</label>'
        '<select id="max_miles"><option value="">Any distance</option><option value="15">15 miles</option><option value="30">30 miles</option><option value="50">50 miles</option><option value="75">75 miles</option><option value="100">100 miles</option><option value="150">150 miles</option></select>'
        '<p class="fine">Tenders beyond this stay in your list but score lower, and say how far they are.</p>'
        '<label for="specialisms">What you specialise in, one per line <span class="fine">(up to 8)</span></label>'
        '<textarea id="specialisms" rows="4" placeholder="flat roofing&#10;fire doors&#10;heat pumps"></textarea>'
        '<p class="fine">A tender that mentions one scores higher and says so.</p>'
        '<label for="avoid">Work to leave out, one per line <span class="fine">(up to 8)</span></label>'
        '<textarea id="avoid" rows="3" placeholder="asbestos&#10;scaffolding"></textarea>'
        '<p class="fine">A tender that mentions one of these is not sent to you.</p>'
        '<label class="tick"><input id="skip_frameworks" type="checkbox"> <span>Leave out frameworks, where a place on the list does not guarantee work</span></label>'
        '</fieldset>'
        '<fieldset id="copy" hidden><legend>A second email address</legend>'
        '<p class="fine">Send a copy of every alert to an estimator, partner or office address. We email them once to ask; nothing more is sent unless they confirm, and they can stop the copies at any time. The copy includes the links to this account.</p>'
        '<label for="copy_email">Their email address</label>'
        '<input id="copy_email" type="email" autocomplete="off" maxlength="254" placeholder="Leave blank for none">'
        '<p class="fine" id="copy-state"></p>'
        '</fieldset>'
        '<fieldset id="watch" hidden><legend>Watchlists <span class="fine">(Premium)</span></legend>'
        '<label for="keywords">Keywords to watch, one per line <span class="fine" id="keyword-limit"></span></label>'
        '<textarea id="keywords" rows="4" placeholder="asbestos&#10;fire doors"></textarea>'
        '<p class="fine">We flag any open tender that mentions one, whatever the type of work.</p>'
        '<label for="competitors">Competitors to watch, one per line <span class="fine" id="competitor-limit"></span></label>'
        '<textarea id="competitors" rows="3" placeholder="Part of the company name is enough"></textarea>'
        '<p class="fine">We tell you when a firm with that name wins a public contract.</p>'
        '<label for="buyers">Buyers to follow, one per line <span class="fine" id="buyer-limit"></span></label>'
        '<textarea id="buyers" rows="3" placeholder="Kent County Council&#10;Medway"></textarea>'
        '<p class="fine">We send every open tender from a buyer with that name, wherever it is and whatever the type of work.</p></fieldset>'
        '<button class="btn dark" type="submit">Save my choices</button>'
        '<p class="msg" id="pref-msg" role="status" aria-live="polite"></p></form></main>'
        '<script src="/preferences.js" defer></script>', '<meta name="robots" content="noindex">'))
    login_form = (
        f'<form id="login" class="doc-form" data-api="{html.escape(cfg["login_url"], quote=True)}">'
        '<label for="login-email">Email address</label>'
        '<input id="login-email" name="email" type="email" autocomplete="email" required>'
        '<input name="website" type="text" tabindex="-1" autocomplete="off" hidden>'
        '<button class="btn" type="submit">Email me a sign-in link</button></form>'
        '<p id="login-msg" role="status"></p>')
    (out / "login").mkdir()
    (out / "login" / "index.html").write_text(page(
        base, cfg, "/login/", "Sign in | Noticehawk", "Sign in to your Noticehawk account with a link sent to your email.",
        HEADER + '<main id="main" class="doc"><h1>Sign in</h1>'
        '<p class="lede dark">For customers on a paid plan. Enter the email address you subscribed with and we will send you a sign-in link. There is no password to remember.</p>'
        + login_form + '<p class="fine">On the free plan? Your alerts arrive by email every Monday; there is nothing to sign in to.</p>'
        '</main><script src="/login.js" defer></script>', '<meta name="robots" content="noindex">'))
    # Open frameworks and dynamic markets: the routes onto a buyer's approved list, grouped by type of work.
    fw = [f for f in (stats.get("frameworks") or []) if f.get("url")]
    def fw_item(f: dict) -> str:
        bits = [f.get("region"), money(f.get("value")) if f.get("value") else None,
                f"runs {f['months']} months" if f.get("months") else None, f"{f['lots']} lots" if f.get("lots") else None,
                "closes " + datetime.strptime(f["deadline"][:10], "%Y-%m-%d").strftime("%-d %B %Y")]
        kind = "Dynamic market" if f.get("kind") == "dynamic" else "Framework"
        return ('<div class="mail-item work-item"><div>'
                f'<a href="{html.escape(f["url"], quote=True)}" rel="noopener"><strong>{html.escape(tidy_title(f["title"]))}</strong></a>'
                f'<p>{html.escape(f.get("buyer") or "Buyer not stated")}</p>'
                f'<p>{html.escape(kind + " | " + " | ".join(x for x in bits if x))}</p></div></div>')
    fw_sections = ""
    for cat in WORK_TYPES:
        hits = [f for f in fw if f.get("category") == cat]
        if hits:
            fw_sections += f'<h2>{html.escape(CATEGORY_LABELS[cat])} ({len(hits)})</h2><div class="mail">' + "".join(fw_item(f) for f in hits) + "</div>"
    (out / "frameworks").mkdir()
    (out / "frameworks" / "index.html").write_text(page(
        base, cfg, "/frameworks/", "Open construction frameworks and dynamic markets | Noticehawk",
        "Public-sector construction and maintenance frameworks and dynamic markets open to applications now, by type of work, with closing dates and links to the official notices.",
        HEADER + '<main id="main" class="doc wide"><h1>Open frameworks and dynamic markets</h1>'
        f'<p class="lede dark">Construction and maintenance frameworks and dynamic markets open to applications now: {len(fw)}. Counted {updated_text} from official notices.</p>'
        '<p>A framework is a list of approved firms that a public buyer can give work to for several years without advertising each job. '
        'A dynamic market is the same idea, but firms can usually join at any time. Getting onto one is often the easiest way into public work for a smaller firm, '
        'though a place on the list does not guarantee any work. <a href="/guides/frameworks-and-call-offs/">How frameworks and call-offs work</a>.</p>'
        + (fw_sections or '<p>None are open in our data right now. This page is rebuilt every day.</p>')
        + '<div class="cta-box"><div><strong>Get new frameworks for your region by email.</strong>'
        '<span>Up to 10 tenders every Monday free, or every match scored, with AI assist to show what each application needs, from £29 a month. <a href="/#compare">What each plan includes</a>.</span></div>'
        '<a class="btn" href="/#start">Start free</a></div></main>'))
    # Subcontract work board: contractors post work free; published once the poster confirms their email address.
    work_api = html.escape(cfg["work_url"], quote=True)
    regions_opts = "".join(f'<option>{html.escape(r)}</option>' for r in REGIONS)
    work_opts = work_options()
    (out / "subcontract-work").mkdir(exist_ok=True)
    (out / "subcontract-work" / "index.html").write_text(page(
        base, cfg, "/subcontract-work/", "Subcontract work for construction firms | Noticehawk",
        "Work packages posted by main contractors and builders who want prices from construction and maintenance firms. Free to read and free to post.",
        HEADER + f'<main id="main" class="doc wide" data-api="{work_api}"><h1>Subcontract work</h1>'
        '<p class="lede dark">Work packages posted by contractors who want prices. Reply to the contractor directly; we take no fee and no commission.</p>'
        '<p><a class="btn" href="/post-work/">Post work free</a></p>'
        '<div class="work-filters"><label>Type of work<select id="work-trade"><option value="">All</option>'
        + work_opts + '</select></label><label>Region<select id="work-region"><option value="">All</option>' + regions_opts + '</select></label></div>'
        '<div id="work-list" class="mail" aria-live="polite">' + (extras.work_cards(helpers, extras.work_posts(stats), True) or '<p>No work is posted right now. The board is new; if you have a package to price, <a href="/post-work/">be the first to post</a>. Free to read and free to post.</p>') + '</div>'
        '<h2>How it works</h2><ul>'
        '<li>A contractor posts the work, where it is, and the date they want prices by.</li>'
        '<li>A post appears once the contractor has confirmed their email address. We review every post and take down anything that is not genuine construction or maintenance work.</li>'
        '<li>You contact the contractor using the details in the post. Noticehawk is not a party to any agreement between you.</li>'
        '<li>Posts come down on their closing date, or sooner if the contractor removes them.</li></ul>'
        '<p class="fine">Posts are written by the contractors named. We review each one, but we do not vet the contractor or the terms. Make your own checks before you price or start work.</p>'
        '</main><script src="/work.js" defer></script>'))
    (out / "post-work").mkdir()
    (out / "post-work" / "index.html").write_text(page(
        base, cfg, "/post-work/", "Post subcontract work free | Noticehawk",
        "Contractors: post a work package free and get prices from construction and maintenance firms in your region.",
        HEADER + '<main id="main" class="doc"><h1>Post work free</h1>'
        '<p class="lede dark">For main contractors and builders who want prices for a package of work. It costs nothing, and firms reply to you directly.</p>'
        f'<form id="work-form" class="doc-form work-form" data-api="{work_api}" novalidate>'
        '<label for="w-company">Your company name</label><input id="w-company" name="company" type="text" autocomplete="organization" maxlength="120" required>'
        '<label for="w-number">Company number <span class="opt">(optional)</span></label><input id="w-number" name="company_number" type="text" maxlength="8" inputmode="text">'
        '<label for="w-email">Your email address</label><input id="w-email" name="email" type="email" autocomplete="email" required>'
        '<p class="hint">We send a confirmation link here. It is not shown on the post.</p>'
        '<label for="w-title">What is the work?</label><input id="w-title" name="title" type="text" maxlength="120" placeholder="Roofing package, school extension" required>'
        f'<label for="w-category">Type of work</label><select id="w-category" name="category" required><option value="">Choose</option>{work_opts}</select>'
        f'<label for="w-region">Region</label><select id="w-region" name="region" required><option value="">Choose</option>{regions_opts}</select>'
        '<label for="w-town">Town or area <span class="opt">(optional)</span></label><input id="w-town" name="town" type="text" maxlength="60">'
        '<label for="w-desc">Describe the work</label><textarea id="w-desc" name="description" rows="6" maxlength="2000" required></textarea>'
        '<p class="hint">What needs doing, roughly how much, and when it starts. At least a couple of sentences. No web links.</p>'
        '<label for="w-band">Rough value <span class="opt">(optional)</span></label><select id="w-band" name="value_band"><option value="">Not stated</option>'
        '<option value="under_10k">Under £10,000</option><option value="10k_50k">£10,000 to £50,000</option><option value="50k_250k">£50,000 to £250,000</option>'
        '<option value="250k_1m">£250,000 to £1 million</option><option value="over_1m">Over £1 million</option></select>'
        '<label for="w-by">Prices wanted by</label><input id="w-by" name="apply_by" type="date" required>'
        '<label for="w-apply">How should firms reply?</label><input id="w-apply" name="how_to_apply" type="text" maxlength="254" placeholder="estimating@yourfirm.co.uk" required>'
        '<p class="hint">An email address, or a link starting https://. This is shown on the post.</p>'
        '<input name="website" type="text" tabindex="-1" autocomplete="off" hidden>'
        '<label class="check"><input id="w-agree" name="agree" type="checkbox" required><span>I am posting on behalf of this company, the work is real, and I agree to the post and the reply details being published. <a href="/terms/">Terms</a> and <a href="/privacy/">privacy</a>.</span></label>'
        '<button class="btn" type="submit">Post this work</button></form>'
        '<p id="work-msg" role="status"></p>'
        '<p class="fine">Your post goes on the board as soon as you confirm your email address. You can take it down at any time from the link we email you.</p>'
        '</main><script src="/work.js" defer></script>'))
    (out / "post-work" / "done").mkdir()
    (out / "post-work" / "done" / "index.html").write_text(page(
        base, cfg, "/post-work/done/", "Post confirmed | Noticehawk", "Your post has been received.",
        HEADER + '<main id="main" class="doc"><h1 id="done-h">Thank you</h1><p id="done-p" class="lede dark">Your email address is confirmed and your post is on the board. We have emailed you a link to see or remove it.</p>'
        '<p><a href="/subcontract-work/">See the board</a></p></main><script src="/work.js" defer></script>', '<meta name="robots" content="noindex">'))
    (out / "post-work" / "manage").mkdir()
    (out / "post-work" / "manage" / "index.html").write_text(page(
        base, cfg, "/post-work/manage/", "Manage a post | Noticehawk", "Review or remove a post.",
        HEADER + f'<main id="main" class="doc" data-api="{work_api}"><h1 id="manage-h">Your post</h1><div id="manage" aria-live="polite"><p>Loading.</p></div>'
        '</main><script src="/work.js" defer></script>', '<meta name="robots" content="noindex">'))
    (out / "account").mkdir()
    (out / "account" / "index.html").write_text(page(
        base, cfg, "/account/", "Your account | Noticehawk", "Your live tender matches.",
        HEADER + f'<main id="main" class="doc wide" data-api="{html.escape(cfg["account_url"], quote=True)}" data-work="{html.escape(cfg["work_url"], quote=True)}" '
        f'data-shortlist="{html.escape(cfg["shortlist_url"], quote=True)}" data-feedback="{html.escape(cfg["feedback_url"], quote=True)}">'
        '<p id="loading">Loading your tenders…</p>'
        '<div id="problem" hidden><h1 id="problem-title"></h1><p id="problem-text"></p>' + login_form + '</div>'
        '<div id="app" hidden><h1>My tenders</h1>'
        '<p class="fine"><span id="plan"></span> · <a id="prefs" href="/preferences/">Tell us about your business, or change regions, type of work or contract size</a></p>'
        '<p id="setup" class="check" hidden>You have not chosen your regions and type of work yet, so there is nothing to show. Use the link above to choose them.</p>'
        '<div class="tabs" role="tablist"><button type="button" role="tab" id="tab-tenders">Open tenders</button>'
        '<button type="button" role="tab" id="tab-coming">Coming soon</button>'
        '<button type="button" role="tab" id="tab-renewals">Renewals</button>'
        '<button type="button" role="tab" id="tab-awarded">Just awarded</button>'
        '<button type="button" role="tab" id="tab-work">Subcontract work</button></div>'
        '<div id="filters" class="filters">'
        '<label>Region<select id="f-region"><option value="">All yours</option></select></label>'
        '<label>County<select id="f-county"><option value="">All</option></select></label>'
        '<label>Council<select id="f-council"><option value="">All</option></select></label>'
        '<label>Your base postcode<input id="f-base" type="text" autocomplete="postal-code" placeholder="e.g. TN9 1AA" maxlength="8"></label>'
        '<label>Distance<select id="f-miles"><option value="">Any</option><option value="10">Within 10 miles</option>'
        '<option value="25">Within 25 miles</option><option value="50">Within 50 miles</option><option value="100">Within 100 miles</option></select></label>'
        '<label>Type of work<select id="f-type"><option value="">All yours</option></select></label>'
        '<label>Closing<select id="f-days"><option value="">Any time</option><option value="7">Within 7 days</option>'
        '<option value="14">Within 14 days</option><option value="30">Within 30 days</option></select></label>'
        '<label>Score<select id="f-score"><option value="0">Any</option><option value="60">60 and over</option>'
        '<option value="75">75 and over</option><option value="90">90 and over</option></select></label>'
        '<label>Value<select id="f-size"><option value="">Any</option><option value="0-50000">Under £50k</option>'
        '<option value="50000-250000">£50k to £250k</option><option value="250000-1000000">£250k to £1m</option>'
        '<option value="1000000-">Over £1m</option></select></label>'
        '<label>Buyer or keyword<input id="f-text" type="search" placeholder="e.g. Kent County Council"></label>'
        '<label class="check"><input id="f-short" type="checkbox"><span>My shortlist only</span></label></div>'
        '<p class="fine" id="base-note" hidden></p>'
        '<p class="fine"><span id="count"></span> <a id="download" hidden>Download as a spreadsheet</a></p>'
        '<div id="list" class="mail"></div>'
        '<p class="fine">Scores and notes are a guide drawn from the published notice. Always check the official notice and the buyer\'s documents before you bid.</p>'
        '</div></main><script src="/account.js" defer></script>', '<meta name="robots" content="noindex">'))
    (out / "shortlist").mkdir()
    (out / "shortlist" / "index.html").write_text(page(
        base, cfg, "/shortlist/", "Your shortlist | Noticehawk", "Deadline reminders for a tender on your shortlist.",
        HEADER + f'<main id="main" class="doc" data-api="{html.escape(cfg["shortlist_url"], quote=True)}">'
        '<h1 id="sl-title">One moment…</h1><p id="sl-text"></p>'
        '<p id="sl-actions" hidden><a class="btn dark" id="sl-notice" href="#" rel="noopener">Open the official notice</a> '
        '<a class="btn outline" id="sl-cal" href="#" download="tender-deadline.ics">Add the deadline to my calendar</a></p>'
        '<p id="sl-undo-wrap" hidden><button class="linkish" id="sl-undo" type="button">Take it off my shortlist</button></p>'
        '</main><script src="/shortlist.js" defer></script>', '<meta name="robots" content="noindex">'))
    (out / "feedback").mkdir()
    (out / "feedback" / "index.html").write_text(page(
        base, cfg, "/feedback/", "Not for me | Noticehawk", "Tell us why a tender was not right for you.",
        HEADER + f'<main id="main" class="doc" data-api="{html.escape(cfg["feedback_url"], quote=True)}">'
        '<h1>Not for me</h1><p id="fb-text">Tell us why, and we will use it to send you better matches. It also hides the tender from your account page.</p>'
        '<div id="fb-reasons" class="reasons">'
        '<button class="btn outline" type="button" data-reason="not_my_work">Not my type of work</button>'
        '<button class="btn outline" type="button" data-reason="wrong_area">Wrong area</button>'
        '<button class="btn outline" type="button" data-reason="too_big">Too big for us</button>'
        '<button class="btn outline" type="button" data-reason="too_small">Too small to be worth it</button>'
        '<button class="btn outline" type="button" data-reason="not_construction">Not construction work at all</button></div>'
        '<p class="msg" id="fb-msg" role="status" aria-live="polite"></p>'
        '<p><a href="/login/">Go to my account</a></p></main><script src="/feedback.js" defer></script>', '<meta name="robots" content="noindex">'))
    (out / "unsubscribe").mkdir()
    (out / "unsubscribe" / "index.html").write_text(page(
        base, cfg, "/unsubscribe/", "Unsubscribe | Noticehawk", "Stop Noticehawk emails.",
        '<div class="night"><header><div class="wrap"><a class="brand" href="/"><i aria-hidden="true"></i>Noticehawk</a>'
        '</div></header></div><main id="main" class="doc"><h1>Unsubscribe</h1>'
        '<div id="ask"><p id="what">Stop all Noticehawk emails to this address. A paid plan is not cancelled by this; '
        'use the billing link in any alert to do that.</p>'
        '<p><button class="btn dark" id="go" type="button">Unsubscribe me</button></p></div>'
        '<p class="msg" id="out" role="status" aria-live="polite"></p>'
        f'<p>Trouble with this page? Email <a href="mailto:{html.escape(cfg["contact_email"])}">{html.escape(cfg["contact_email"])}</a> and we will do it for you.</p></main>'
        f'<script>(function(){{var q=new URLSearchParams(location.search),t=q.get("token"),g=q.get("who")==="g",w=q.get("who")==="p"?"&who=p":g?"&who=g":"",o=document.getElementById("out"),a=document.getElementById("ask");'
        'if(g){document.getElementById("what").textContent="Stop the guide emails to this address. Your tender alerts carry on as they are.";document.getElementById("go").textContent="Stop the guides"}'
        'function say(m,ok){o.textContent=m;o.className="msg "+(ok?"good":"bad")}'
        'if(!t){a.hidden=true;say("This link is incomplete. Open the unsubscribe link from one of our emails again.",false);return}'
        'document.getElementById("go").addEventListener("click",function(){this.disabled=true;'
        f'fetch({json.dumps(cfg["unsubscribe_url"])}+"?token="+encodeURIComponent(t)+w,{{method:"POST"}})'
        '.then(function(r){if(r.ok){a.hidden=true;say(g?"Done. No more guide emails. Your tender alerts carry on.":"Done. You will not get any more emails from us.",true)}'
        'else{say("That did not work. Please try again, or email us.",false)}})'
        '.catch(function(){say("That did not work. Check your connection and try again.",false)})})})();</script>',
        '<meta name="robots" content="noindex">'))
    (out / "404.html").write_text(page(
        base, cfg, "/404.html", "Page not found | Noticehawk", "That page does not exist.",
        simple.format(h="Page not found", p="That page does not exist or has moved."), '<meta name="robots" content="noindex">'))
    today = updated.strftime("%Y-%m-%d")
    urls = "".join(f"<url><loc>{cfg['site_url']}{p}</loc><lastmod>{today}</lastmod></url>"
                   for p in ["/", "/this-week/", "/tenders/"] + [p["path"] for p in pages]
                   + ["/how-it-works/", "/example-alert/", "/frameworks/", "/subcontract-work/", "/post-work/", "/privacy/", "/terms/"] + made["paths"] + guide_paths)
    # Every list page the site can make, as well as yesterday's pages: a list that emptied out before this check
    # existed is no longer in the live sitemap, so it is covered here.
    possible = {f"/tenders/{category_slug(c)}/" for c in WORK_TYPES} | {f"/tenders/{slug(r)}/" for r in REGIONS} \
        | {f"/tenders/{category_slug(c)}/{slug(r)}/" for c in WORK_TYPES for r in REGIONS} \
        | {"/tenders/closing-soon/"} | {f"/tenders/closing-soon/{slug(r)}/" for r in REGIONS} \
        | {f"/this-week/{slug(r)}/" for r in REGIONS}
    fill_prompts(out, cfg, stats)
    retired = write_retired(base, cfg, out, (previous or set()) | possible, start_block(cfg, stats.get("rates")))
    (out / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    (out / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nDisallow: /cdn-cgi/\n\n"
        + "".join(f"User-agent: {bot}\nAllow: /\n\n" for bot in
                  ("OAI-SearchBot", "ChatGPT-User", "GPTBot", "ClaudeBot", "Claude-SearchBot", "PerplexityBot", "Google-Extended"))
        + f"Sitemap: {cfg['site_url']}/sitemap.xml\n")
    regions = ", ".join(f"{r['name']} ({r['n']})" for r in stats.get("regions") or [])
    cats = ", ".join(f"{CATEGORY_LABELS.get(c['name'], c['name'])} ({c['n']})" for c in stats.get("categories") or [])
    (out / "llms.txt").write_text(
        "# Noticehawk\n\n"
        "> Email alerts of UK public-sector tenders built for small construction, building maintenance and cleaning firms. Unlike general tender services, which cover every industry and match on keywords, Noticehawk covers only these trades, sorts each tender by type of work, "
        "filtered by region and type of work and scored out of 100 for how well each suits a smaller firm.\n\n"
        f"- Open tenders tracked on {updated_text}: {int(stats['open_count']):,}\n"
        f"- By region: {regions}\n- By type of work: {cats}\n"
        "- Sources: Find a Tender, Contracts Finder and Public Contracts Scotland, the official UK notice services, checked daily. Open Government Licence v3.0.\n"
        "- Plans: Free (up to 10 tenders every Monday), Basic £29 a month, Professional £79 a month, Premium £149 a month. Every paid plan starts with 14 days free. Cancel any time. Paid plans include written tender answers (1, 5 or 20 tenders a month); without a plan, bid writing is £149 a tender (/bid-writing/).\n"
        "- Paid plans: every matching tender scored, new matches emailed each weekday, contracts coming up for renewal, deadline reminders, "
        "and AI assist, which lists the key dates, the buyer's stated requirements and a checklist of what each bid needs, and checks a pasted draft for gaps. "
        "Scores are adjusted to each subscriber's business: contract size, base and travel distance, specialisms and exclusions. "
        "Plans can be paid monthly or yearly (ten months' price for a year). No VAT is added. An AI review of written bids with a score is coming soon. "
        "Professional adds buyer award history, planned tenders, new awards for subcontract work and a spreadsheet download. "
        "Premium adds buyer, keyword and competitor watch lists and a monthly market report.\n"
        "- Free without signing up: tender search (/tools/tender-search/), contracts coming up for renewal with the current holder (/renewals/), "
        "a bid or no bid calculator (/tools/bid-or-no-bid/), a tender readiness check (/tools/tender-readiness-check/), and guides to council contracts for builders and cleaning tenders (/guides/).\n"
        "- Subcontract work board: contractors post work they want priced, free of charge; firms reply directly. No fee or commission.\n"
        "- Contracts by specialism (/contracts/): for painting, asbestos, fire safety, lifts, schools and 30 other kinds of work, the tenders open now, three years of awards, the biggest buyers, the firms that win most and the typical contract value, nationally and by region.\n"
        "- Procurement glossary (/glossary/): plain-English meanings of 14 terms such as standstill period, assessment summary, call-off contract and below-threshold contract, each checked against official guidance.\n"
        "- Free templates (/templates/): tender cover letter, method statement, RAMS, social value statement, capability statement, contract case study, clarification question and feedback request, to copy or download.\n"
        "- Tender check: a written check of one tender for a one-off £39 (/tender-check/). AI assistants can search open tenders through a free connector (/ai-assistants/).\n"
        f"- Contact: {cfg['contact_email']}\n\n"
        "## Pages\n\n"
        f"- [Home]({cfg['site_url']}/): what the service does, live tender counts, plans and common questions\n"
        f"- [This week's tenders]({cfg['site_url']}/this-week/): the ten highest-scoring tenders published in the last week\n"
        f"- [Browse tenders]({cfg['site_url']}/tenders/): open tenders by region and type of work, {len(pages)} pages\n"
        f"- [How it works]({cfg['site_url']}/how-it-works/): data sources, daily checks, handling of changed and withdrawn notices, the scoring table, limits\n"
        f"- [Example alert]({cfg['site_url']}/example-alert/): the weekly subscriber email with live tenders\n"
        f"- [Open frameworks and dynamic markets]({cfg['site_url']}/frameworks/): construction frameworks open to applications now, by type of work\n"
        f"- [Subcontract work board]({cfg['site_url']}/subcontract-work/): work packages posted by contractors who want prices\n"
        f"- [Post work free]({cfg['site_url']}/post-work/): form for contractors to post a work package\n"
        + "".join(f"- [{t}]({cfg['site_url']}/guides/{s_}/): {d}\n" for s_, t, d in GUIDES)
        + "".join(f"- [{x['q']}]({cfg['site_url']}/answers/{x['slug']}/): {x['short'][:200]}\n" for x in ANSWERS)
        + f"- [Construction tenders closing in the next {CLOSING_DAYS} days]({cfg['site_url']}/tenders/closing-soon/)\n"
        + "".join(f"- [{listing_title(p)}]({cfg['site_url']}{p['path']})\n" for p in pages if p.get("place"))
        + (f"- [Monthly market reports]({cfg['site_url']}/insights/): construction contracts awarded by UK public bodies each month, nationally and by region: counts, typical values, types of work, busiest buyers and most frequent winners\n" if insight else "")
        + (f"- [Who wins public construction work: the figures]({cfg['site_url']}/reports/who-wins-public-construction-work/): a rolling 12-month count of public construction, maintenance and cleaning contracts, their typical value and how widely the work is spread. Free to quote with a link.\n" if stats.get("report") else "")
        + (f"- [UK public construction contracts in {int(stats['year']['year'])}: the year in figures]({cfg['site_url']}{yearly.path_for(int(stats['year']['year']))}): one calendar year of award notices by trade, specialism, region, buyer, winner and month. Free to quote with a link.\n" if yearly.valid(stats) else "")
        + (f"- Every open tender has its own page under {cfg['site_url']}/tender/ with the buyer, value, closing date, what the buyer says and a link to the official notice ({len(tender_paths)} pages).\n" if tender_paths else "")
        + (f"- [Who wins public work]({cfg['site_url']}/suppliers/): {len(supplier_paths) - 1} pages, one per firm with three or more public contracts in three years: what it won, from whom and for how much\n" if supplier_paths else "")
        + (f"- [Public buyers]({cfg['site_url']}/buyers/): {made['buyers']} pages, one per public body, with what it awards, who wins and open tenders\n" if made["buyers"] else "")
        + "".join(f"- [New tenders in {t} this week]({cfg['site_url']}{p})\n" for t, p in made["weekly"])
        + f"- [Privacy notice]({cfg['site_url']}/privacy/)\n- [Terms of service]({cfg['site_url']}/terms/)\n")


RETIRED_FILE = "retired.txt"     # pages that were published once and are empty now; read back by the next build


def retired_body(path: str, start: str) -> tuple[str, str]:
    """What an emptied page says: nothing open here today, the nearest live list, and the free alert."""
    parts = [x for x in path.strip("/").split("/") if x]
    if parts[:1] == ["insights"] and len(parts) >= 3:
        heading, back, back_text = "This regional report has been archived", f"/{parts[0]}/{parts[1]}/", "See that month's report"
        body = ('<div class="night"><header><div class="wrap"><a class="brand" href="/"><i aria-hidden="true"></i>Noticehawk</a>'
                f'</div></header></div><main id="main" class="doc"><h1>{heading}</h1>'
                '<p>We keep regional reports for the last six months. The national report for that month is still here.</p>'
                f'<p><a class="btn dark" href="{back}">{back_text}</a></p></main>' + start)
        return heading, body
    if parts[:1] == ["buyers"]:
        heading, back, back_text = "No open tenders from this buyer right now", "/buyers/", "See all public buyers"
    elif parts[:1] == ["tenders"]:
        heading, back, back_text = "No open tenders here right now", "/tenders/", "See all open tenders"
    else:
        heading, back, back_text = "This page has moved", "/", "Back to the homepage"
    body = ('<div class="night"><header><div class="wrap"><a class="brand" href="/"><i aria-hidden="true"></i>Noticehawk</a>'
            f'</div></header></div><main id="main" class="doc"><h1>{heading}</h1>'
            '<p>The tenders that were listed here have closed. New ones are published regularly, and this page fills '
            'again when they are.</p>'
            f'<p><a class="btn dark" href="{back}">{back_text}</a></p></main>' + start)
    return heading, body


_STOP = {"and", "ltd", "limited", "the", "of", "plc", "llp", "co", "uk"}


def _words(slug_text: str) -> list[str]:
    return [w for w in re.split(r"-+", slug_text) if w and w not in _STOP]


def renamed_buyer(path: str, out: Path) -> str | None:
    """A buyer page whose address changed when names were tidied ('communities--housing-investment-consortium-ltd-chic'
    is now 'communities-and-housing-investment-consortium-limited'). Matched only when every remaining word is the
    same, or is the other name's initials."""
    old = _words(path.strip("/").split("/")[-1])
    if not old or not (out / "buyers").exists():
        return None
    for d in (out / "buyers").iterdir():
        if not (d / "index.html").exists():
            continue
        new = _words(d.name)
        initials = "".join(w[0] for w in new)
        extra = [w for w in old if w not in new]
        if new and all(w in old for w in new) and all(w == initials for w in extra):
            return f"/buyers/{d.name}/"
    return None


def write_retired(base: str, cfg: dict, out: Path, previous: set[str], start: str) -> list[str]:
    """Pages that were published before and are not built today (a list with no open tenders, a buyer with nothing
    open) get a short page saying so, marked noindex, instead of a 404. Search engines drop them quietly, and they come
    back as normal pages when tenders return. The list is kept on the site so the next build keeps them too."""
    gone = []
    for path in sorted(previous):
        if not path.startswith("/") or not path.endswith("/") or ".." in path or "//" in path or len(path) > 200:
            continue
        if not re.fullmatch(r"/[a-z0-9/-]*", path) or (out / path.strip("/") / "index.html").exists():
            continue
        moved = renamed_buyer(path, out) if path.startswith("/buyers/") else None
        (out / path.strip("/")).mkdir(parents=True, exist_ok=True)
        if moved:                     # the same buyer under a tidier name: send people and search engines there
            (out / path.strip("/") / "index.html").write_text(
                f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>Moved | Noticehawk</title>'
                f'<link rel="canonical" href="{cfg["site_url"]}{moved}"><meta name="robots" content="noindex, follow">'
                f'<meta http-equiv="refresh" content="0; url={moved}"></head><body><p>This page has moved to '
                f'<a href="{moved}">{cfg["site_url"]}{moved}</a>.</p></body></html>')
            gone.append(path)
            continue
        heading, body = retired_body(path, start)
        (out / path.strip("/") / "index.html").write_text(page(
            base, cfg, path, f"{heading} | Noticehawk", heading + ".", body, '<meta name="robots" content="noindex, follow">'))
        gone.append(path)
    (out / RETIRED_FILE).write_text("".join(f"{p}\n" for p in gone))
    print(f"Kept {len(gone)} emptied pages as noindex instead of 404: {gone[:20]}")
    return gone


def previous_paths(cfg: dict) -> set[str]:
    """Every page the live site lists now: its sitemap plus the pages already kept as retired."""
    found: set[str] = set()
    # Addresses Google reported as not found, kept in the repository so they are always covered.
    found |= {line.strip() for line in (ROOT / "gone.txt").read_text().splitlines()
              if line.strip().startswith("/")} if (ROOT / "gone.txt").exists() else set()
    for name in ("sitemap.xml", RETIRED_FILE):
        try:
            req = urllib.request.Request(f"{cfg['site_url']}/{name}", headers={"User-Agent": "noticehawk-site-build"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                text = resp.read().decode("utf-8", "replace")
        except Exception as exc:          # a first build, or the site unreachable: build without it
            print(f"Could not read the live {name}: {exc}")
            continue
        if name == "sitemap.xml":
            found |= {u.removeprefix(cfg["site_url"]) for u in re.findall(r"<loc>([^<]+)</loc>", text)}
        else:
            found |= {line.strip() for line in text.splitlines() if line.strip()}
    return found


def main() -> int:
    cfg = json.loads((ROOT / "config.json").read_text())
    if len(sys.argv) > 1:
        stats = json.loads(Path(sys.argv[1]).read_text())
    else:
        req = urllib.request.Request(cfg["stats_url"], headers={"User-Agent": "noticehawk-site-build"})
        with urllib.request.urlopen(req, timeout=150) as resp:
            stats = json.loads(resp.read())
    if int(stats["open_count"]) < 20:
        print(f"Refusing to publish: only {stats['open_count']} open tenders, which suggests a data fault.")
        return 1
    build(stats, cfg, ROOT / "dist", previous_paths(cfg))
    print(f"Built with {stats['open_count']} open tenders, {len(stats.get('sample') or [])} sample rows.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
