"""Pages added in December 2026 after comparing the site with other tender services: contracts coming up for
renewal, free tools (tender search, bid or no bid, tender readiness check) and the homepage "what's open for my
trade" finder. All figures come from the same daily feed as the rest of the site."""
from __future__ import annotations

import html
import json
import re
from datetime import date
from pathlib import Path

import content

MIN_ROWS = 3


def _ends(iso: str) -> str:
    d = date.fromisoformat(iso[:10])
    return f"{d:%B %Y}"


def _renewal_table(b, rows: list[dict], show_region: bool) -> str:
    head = ["Contract", "Buyer"] + (["Region"] if show_region else []) + ["Value", "Ends", "Held by"]
    body = []
    for r in rows:
        ends = _ends(r["ends"]) + (" (can be extended)" if r.get("extension") else "")
        body.append([f'<a href="{html.escape(r["url"], quote=True)}" rel="noopener">{html.escape(b.tidy_title(r["title"]))}</a>',
                     html.escape(content.friendly(r["buyer"]))]
                    + ([html.escape(r["region"])] if show_region else [])
                    + [b.money(r.get("value")), ends, firm_cell(r["holder"]) if r.get("holder") else "More than one firm"])
    return content.table(head, body, nums=(len(head) - 3,))


WHY = ('<h2 class="sub">Why contract end dates matter</h2>'
       '<p>Most public contracts for ongoing work are put back out to tender before they end. If you know a contract '
       'near you ends next year, you can find out who holds it, get the paperwork ready, and speak to the buyer '
       'before the tender is published. Firms that start then have months to prepare. Firms that start when the '
       'notice appears have a few weeks.</p>'
       '<p>Each line below comes from the buyer\'s own published award notice, which you can open to check. An end '
       'date is the date the buyer stated when the contract was awarded: some contracts are extended, and some are '
       'not put back out to tender.</p>')
PAID = ('<div class="cta-box"><div><strong>Get the contracts ending in your regions, in your alert.</strong>'
        '<span>Paid plans list renewals for your trade and regions every week, from £29 a month with a 14-day free trial. '
        'The free plan sends up to 10 open tenders every Monday.</span></div><a class="btn" href="/#start">Start free</a></div>')


def write_renewals(b, base: str, cfg: dict, out: Path, stats: dict, updated_text: str) -> list[str]:
    data = stats.get("renewals") or {}
    rows = [r for r in data.get("rows") or [] if r.get("category") in b.CATEGORY_LABELS and r.get("url", "").startswith("https://")]
    counts = {(c["category"], c["region"]): int(c["n"]) for c in data.get("counts") or [] if c.get("category") in b.CATEGORY_LABELS}
    if len(rows) < 10:
        return []
    paths: list[str] = []

    def put(path: str, title: str, desc: str, body: str, crumbs: list[tuple[str, str]]) -> None:
        d = out / path.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        head = content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, crumbs)})
        (d / "index.html").write_text(b.page(base, cfg, path, f"{title} | Noticehawk", desc[:300], body, head))
        paths.append(path)

    total = sum(counts.values())
    by_cat: dict[str, list] = {}
    for r in rows:
        by_cat.setdefault(r["category"], []).append(r)
    cat_total = {c: sum(n for (cc, _), n in counts.items() if cc == c) for c in by_cat}
    cats = sorted(by_cat, key=lambda c: -cat_total[c])
    chips = "".join(f'<li><a href="/renewals/{b.category_slug(c)}/">{html.escape(b.CATEGORY_LABELS[c])}<span>{cat_total[c]:,}</span></a></li>' for c in cats)
    soonest = sorted((r for r in rows if (r.get("value") or 0) >= 50000), key=lambda r: r["ends"])[:30]
    crumbs = [("Home", "/"), ("Contracts coming up for renewal", "/renewals/")]
    put("/renewals/", "Public contracts coming up for renewal: construction and maintenance",
        f"{total:,} UK public-sector construction and building maintenance contracts end in the next 18 months. See which, who holds them and when, by type of work and region.",
        b.HEADER + '<main id="main" class="doc wide">' + content.trail(crumbs)
        + '<h1>Public contracts coming up for renewal</h1>'
        f'<p class="lede dark">{total:,} UK public-sector construction and building maintenance contracts worth £10,000 or more '
        f'end in the next 18 months. Counted on {updated_text} from published award notices.</p>'
        '<h2 class="sub">By type of work</h2><ul class="chips links">' + chips + '</ul>' + WHY
        + '<h2 class="sub">Ending soonest, £50,000 and over</h2>' + _renewal_table(b, soonest, True) + PAID + '</main>', crumbs)
    for c in cats:
        label = b.CATEGORY_LABELS[c]
        cpath = f"/renewals/{b.category_slug(c)}/"
        by_region: dict[str, list] = {}
        for r in by_cat[c]:
            by_region.setdefault(r["region"], []).append(r)
        regions = sorted((reg for reg, rr in by_region.items() if len(rr) >= MIN_ROWS), key=lambda reg: -counts.get((c, reg), 0))
        rchips = "".join(f'<li><a href="{cpath}{b.slug(reg)}/">{html.escape(reg)}<span>{counts.get((c, reg), len(by_region[reg])):,}</span></a></li>' for reg in regions)
        crumbs_c = crumbs + [(label, cpath)]
        put(cpath, f"{label} contracts coming up for renewal",
            f"{cat_total[c]:,} UK public-sector {label.lower()} contracts end in the next 18 months: the buyer, the value, the end date and who holds each one.",
            b.HEADER + '<main id="main" class="doc wide">' + content.trail(crumbs_c)
            + f'<h1>{html.escape(label)} contracts coming up for renewal</h1>'
            f'<p class="lede dark">{cat_total[c]:,} UK public-sector {html.escape(label.lower())} contracts worth £10,000 or more end in the next 18 months. Counted on {updated_text}.</p>'
            + (f'<h2 class="sub">By region</h2><ul class="chips links">{rchips}</ul>' if rchips else "")
            + '<h2 class="sub">Ending soonest</h2>' + _renewal_table(b, sorted(by_cat[c], key=lambda r: r["ends"])[:40], True)
            + WHY + PAID + '</main>', crumbs_c)
        for reg in regions:
            n = counts.get((c, reg), len(by_region[reg]))
            where = b.place_phrase(reg)
            rpath = f"{cpath}{b.slug(reg)}/"
            crumbs_r = crumbs_c + [(reg, rpath)]
            shown = by_region[reg]
            open_link = list_path(b, c, reg)
            open_text = (f'{label} tenders open now {where}' if open_link.count('/') == 4 else
                         f'All tenders open now {where}' if open_link != '/tenders/' else 'All open tenders')
            put(rpath, f"{label} contracts ending soon {where}",
                f"{n:,} public-sector {label.lower()} contracts {where} end in the next 18 months. The buyer, value, end date and current contractor for each.",
                b.HEADER + '<main id="main" class="doc wide">' + content.trail(crumbs_r)
                + f'<h1>{html.escape(label)} contracts ending soon {html.escape(where)}</h1>'
                f'<p class="lede dark">{n:,} public-sector {html.escape(label.lower())} contracts {html.escape(where)} worth £10,000 or more end in the next 18 months'
                + (f', and the {len(shown)} ending soonest are below' if n > len(shown) else '') + f'. Counted on {updated_text}.</p>'
                + _renewal_table(b, shown, False)
                + f'<p><a href="{open_link}">{html.escape(open_text)}</a></p>'
                + WHY + PAID + '</main>', crumbs_r)
    return paths


# ---------- free tools ----------

BID_QUESTIONS = [
    ("Have you done this type of work, at about this size, in the last three years?", 3),
    ("Can you name two clients who would give a reference for similar work?", 2),
    ("Is the contract value no more than about half your yearly turnover?", 2),
    ("Do you already hold the insurance levels and accreditations the tender asks for?", 3),
    ("Is the work close enough to deliver without extra travel or lodging costs?", 1),
    ("Do you have the people and time to start on the stated date?", 2),
    ("Do you have at least two weeks before the deadline to write the bid?", 2),
    ("Is price worth half or more of the marks, or are you confident on the quality questions?", 1),
    ("Is this an open competition, not a framework you would need to be on already?", 2),
    ("Would you still want this contract at the price you would need to bid to win it?", 2),
]
READY_ITEMS = [
    ("Public liability insurance certificate, in date", "Insurance"),
    ("Employers' liability insurance certificate, in date", "Insurance"),
    ("Professional indemnity insurance, if you design or advise", "Insurance"),
    ("Last two years of accounts, filed", "Money"),
    ("A health and safety policy, signed and dated in the last year", "Health and safety"),
    ("A health and safety accreditation (for example an SSIP member scheme)", "Health and safety"),
    ("Accident and incident records for the last three years", "Health and safety"),
    ("An equality and diversity policy", "Policies"),
    ("An environmental policy", "Policies"),
    ("A modern slavery statement or policy", "Policies"),
    ("A quality policy or a written way of checking your work", "Policies"),
    ("Three written examples of similar contracts, with values and dates", "Experience"),
    ("Two referees who have agreed to be contacted", "Experience"),
    ("CVs or qualifications for the people who would run the job", "Experience"),
    ("A registration on the Central Digital Platform (Find a Tender)", "Registration"),
]


def write_tools(b, base: str, cfg: dict, out: Path, stats: dict, pages: list[dict], start: str) -> list[str]:
    paths = []

    def put(path: str, title: str, desc: str, body: str) -> None:
        if path.startswith("/tools/") and path != "/tools/":
            body = body.replace("</main>", b.bid_box(cfg) + "</main>", 1)
        d = out / path.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(b.page(base, cfg, path, f"{title} | Noticehawk", desc, body))
        paths.append(path)

    tools = [("/tools/tender-search/", "Free tender search", "Search every open construction, maintenance and cleaning tender by word, buyer or place. No sign-up."),
             ("/tools/bid-or-no-bid/", "Bid or no bid calculator", "Ten yes or no questions that tell you whether a tender is worth your time."),
             ("/tools/tender-readiness-check/", "Tender readiness check", "Tick off the documents public buyers ask for and see what you still need."),
             ("/tools/bid-pricing-worksheet/", "Bid pricing worksheet", "Build a tender price from labour, materials, overheads and profit, and see your margin."),
             ("/renewals/", "Contracts coming up for renewal", "Public contracts ending in the next 18 months, with who holds each one."),
             ("/bid-writing/", "Tender answers written for you", "Not free, but no subscription: send the questions and your evidence, and get written answers within 2 working days."),
             ("/widget/", "Tender list for your website", "A free, live list of open tenders for your trade body, network or local business site.")]
    put("/tools/", "Free tools for firms bidding for public work",
        "Free tools for small firms bidding for UK public-sector work: tender search, a bid or no bid calculator, a tender readiness check and contracts coming up for renewal.",
        b.HEADER + '<main id="main" class="doc"><h1>Free tools for firms bidding for public work</h1>'
        '<p class="lede dark">No sign-up and no cost. Built for small building, maintenance and cleaning firms.</p><ul class="tool-list">'
        + "".join(f'<li><a href="{p}"><strong>{html.escape(t)}</strong><span>{html.escape(d)}</span></a></li>' for p, t, d in tools)
        + '</ul></main>' + start)

    rows = []
    for r in stats.get("listings") or []:
        if not (r.get("url") or "").startswith(b.NOTICE_PREFIXES) or r.get("category") not in b.CATEGORY_LABELS:
            continue
        rows.append({"t": b.tidy_title(r.get("title")), "b": content.friendly(r.get("buyer") or ""), "r": r.get("region") or "",
                     "p": r.get("place") or "", "c": b.CATEGORY_LABELS[r["category"]], "v": b.money(r.get("value")),
                     "d": r.get("days"), "u": LINKS["tender"].get(r["url"], r["url"]), "k": ", ".join(r.get("checks") or []).lower()})
    seen, unique = set(), []
    for r in rows:
        if r["u"] not in seen:
            seen.add(r["u"])
            unique.append(r)
    (out / "tools").mkdir(exist_ok=True)
    (out / "tools" / "tenders.json").write_text(json.dumps(unique, ensure_ascii=False, separators=(",", ":")))
    put("/tools/tender-search/", "Free tender search: open construction, maintenance and cleaning tenders",
        f"Search {len(unique):,} open UK public-sector construction, building maintenance and cleaning tenders by word, buyer or place. Free, with no sign-up.",
        b.HEADER + '<main id="main" class="doc wide"><h1>Free tender search</h1>'
        f'<p class="lede dark">Search {len(unique):,} open UK public-sector construction, building maintenance and cleaning tenders. Free, with no sign-up.</p>'
        '<form class="quick" id="tsearch" role="search" onsubmit="return false"><label for="ts-q">Search by word, buyer or place</label>'
        '<div class="quick-row"><input id="ts-q" type="search" placeholder="For example: roof, school, Kent, housing" autocomplete="off">'
        '<select id="ts-sort" aria-label="Sort by"><option value="d">Closing soonest</option><option value="n">Newest match first</option></select></div>'
        '<p class="fine" id="ts-count" role="status" aria-live="polite"></p></form>'
        '<div class="tablebox light"><table class="rows"><thead><tr><th scope="col">Tender</th><th scope="col">Buyer</th>'
        '<th scope="col">Value</th><th scope="col">Closes</th></tr></thead><tbody id="ts-rows"></tbody></table></div>'
        '<noscript><p>This search needs JavaScript. You can <a href="/tenders/">browse tenders by region and type of work</a> instead.</p></noscript>'
        '<div class="cta-box"><div><strong>Have the right ones sent to you.</strong><span>Up to 10 matching tenders every Monday, free.</span></div>'
        '<a class="btn" href="/#start">Start free</a></div></main><script src="/tools.js" defer></script>')

    qs = "".join(f'<fieldset class="yn" data-w="{w}"><legend>{i}. {html.escape(q)}</legend>'
                 f'<label><input type="radio" name="q{i}" value="1"> Yes</label><label><input type="radio" name="q{i}" value="0"> No</label></fieldset>'
                 for i, (q, w) in enumerate(BID_QUESTIONS, 1))
    put("/tools/bid-or-no-bid/", "Bid or no bid calculator for public tenders",
        "A free bid or no bid calculator: ten yes or no questions that show whether a public-sector tender is worth a small firm's time.",
        b.HEADER + '<main id="main" class="doc"><h1>Bid or no bid calculator</h1>'
        '<p class="lede dark">Writing a bid takes days. Answer ten questions about a tender to see whether it is worth yours.</p>'
        f'<form id="bidcalc" onsubmit="return false">{qs}</form>'
        '<div class="result" id="bid-result" role="status" aria-live="polite" hidden></div>'
        '<p class="fine">This is a guide, not a guarantee. The questions carrying most weight are recent similar work and holding the insurance '
        'and accreditations asked for, because buyers usually mark those pass or fail.</p>'
        '<p><a href="/guides/winning-public-sector-work-small-construction-firms/">How smaller firms choose the right tenders</a></p></main>'
        + start + '<script src="/tools.js" defer></script>')

    groups: dict[str, list[str]] = {}
    for text, g in READY_ITEMS:
        groups.setdefault(g, []).append(text)
    items = "".join(f'<fieldset class="ticks-col"><legend>{html.escape(g)}</legend>'
                    + "".join(f'<label><input type="checkbox"> <span>{html.escape(t)}</span></label>' for t in ts) + '</fieldset>'
                    for g, ts in groups.items())
    put("/tools/tender-readiness-check/", "Tender readiness check: are you ready to bid for public work?",
        "A free tender readiness check: tick off the documents UK public buyers ask for, and see what to get in place before you bid.",
        b.HEADER + '<main id="main" class="doc"><h1>Tender readiness check</h1>'
        '<p class="lede dark">Public buyers ask for much the same paperwork every time. Tick what you already have.</p>'
        f'<form id="ready" onsubmit="return false">{items}</form>'
        '<div class="result" id="ready-result" role="status" aria-live="polite"></div>'
        '<p><a href="/guides/tender-paperwork-checklist/">The full tender paperwork checklist, and when each document is needed</a></p></main>'
        + start + '<script src="/tools.js" defer></script>')

    def money_row(key: str, label: str, hint: str, pct: bool = False) -> str:
        unit = '<span class="unit">%</span>' if pct else '<span class="unit lead">£</span>'
        return (f'<label class="ws-row" for="ws-{key}"><span><strong>{html.escape(label)}</strong><small>{html.escape(hint)}</small></span>'
                f'<span class="ws-in{" pct" if pct else ""}">{unit}<input id="ws-{key}" inputmode="decimal" autocomplete="off" placeholder="0"></span></label>')
    put("/tools/bid-pricing-worksheet/", "Bid pricing worksheet: build a tender price",
        "A free bid pricing worksheet for small firms: add labour, materials, subcontractors and site costs, set overheads and profit, and see your tender price and margin.",
        b.HEADER + '<main id="main" class="doc"><h1>Bid pricing worksheet</h1>'
        '<p class="lede dark">Build a tender price from your costs up, so the figure you submit covers your overheads and leaves the profit you want. Nothing you type leaves your device.</p>'
        '<form id="pricing" onsubmit="return false"><fieldset class="ticks-col"><legend>Your costs for the whole contract</legend>'
        + '<label class="ws-row" for="ws-hours"><span><strong>Labour hours</strong><small>All staff, for the whole contract</small></span>'
          '<span class="ws-in"><input id="ws-hours" inputmode="decimal" autocomplete="off" placeholder="0"></span></label>'
        + money_row("rate", "Cost per labour hour", "Wages plus employer National Insurance, pension and holiday pay")
        + money_row("materials", "Materials", "Include waste and delivery")
        + money_row("subs", "Subcontractors", "Quotes from the firms you would use")
        + money_row("plant", "Plant, hire and site costs", "Scaffolding, skips, welfare, permits, travel")
        + '</fieldset><fieldset class="ticks-col"><legend>Your overheads and profit</legend>'
        + money_row("overhead", "Overheads", "Office, vehicles, insurance, as a share of the costs above", pct=True)
        + money_row("profit", "Profit", "Added on top of costs and overheads", pct=True)
        + money_row("risk", "Risk allowance", "For unknowns the documents leave to you", pct=True)
        + '</fieldset></form><div class="result" id="pricing-result" role="status" aria-live="polite"></div>'
        '<h2>Before you submit the price</h2><ul>'
        '<li>Check whether the buyer wants prices with or without VAT, and for the first year or the whole term.</li>'
        '<li>If staff transfer to you under TUPE, use their actual pay and terms from the tender documents. See <a href="/answers/what-is-tupe-in-a-tender/">what TUPE means in a tender</a>.</li>'
        '<li>Look at what similar contracts were awarded for: <a href="/renewals/">contracts coming up for renewal</a> show the current value and holder.</li>'
        '<li>Not sure the tender is worth pricing at all? Try the <a href="/tools/bid-or-no-bid/">bid or no bid calculator</a>.</li></ul></main>'
        + start + '<script src="/tools.js" defer></script>')

    labels = sorted({r["c"] for r in unique})
    regions = sorted({r["r"] for r in unique if r["r"]})
    wslug = lambda x: re.sub(r"[^a-z0-9]+", "-", x.lower().replace("&", "and")).strip("-")  # the same rule as widget.js
    opts = lambda xs: "".join(f'<option value="{html.escape(wslug(x), quote=True)}">{html.escape(x)}</option>' for x in xs)
    put("/widget/", "Free tender list for your website",
        "Add a free, live list of open public-sector construction, maintenance and cleaning tenders to your website. Choose a trade and region and copy one line of code.",
        b.HEADER + '<main id="main" class="doc"><h1>A free tender list for your website</h1>'
        '<p class="lede dark">For trade bodies, business networks, councils and suppliers whose members or customers bid for public work. '
        'Choose a trade and a region, copy the code, and your page shows the open tenders, updated every day.</p>'
        f'<form class="quick" id="widget-form" data-site="{html.escape(cfg["site_url"], quote=True)}" onsubmit="return false"><div class="quick-row">'
        f'<select id="wg-trade" aria-label="Type of work"><option value="">All types of work</option>{opts(labels)}</select>'
        f'<select id="wg-region" aria-label="Region"><option value="">All regions</option>{opts(regions)}</select></div></form>'
        '<h2>Preview</h2><div id="wg-preview"></div>'
        '<h2>Code to copy</h2><textarea id="wg-code" class="code" rows="6" readonly aria-label="Code to copy"></textarea>'
        '<p><button class="btn" id="wg-copy" type="button">Copy the code</button> <span class="fine" id="wg-msg" role="status" aria-live="polite"></span></p>'
        '<p class="fine">Free to use on any website. Each tender links to its official notice. Contains public sector information licensed under the Open Government Licence v3.0.</p></main>'
        '<script src="/tools.js" defer></script>')
    embed = out / "widget" / "embed"
    embed.mkdir(parents=True, exist_ok=True)
    (embed / "index.html").write_text(
        '<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex"><title>Open tenders | Noticehawk</title><style>'
        'body{margin:0;font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:#0F1B2D;background:#fff;font-size:14px;line-height:1.4}'
        'h1{font-size:15px;margin:0;padding:12px 14px;background:#0F1B2D;color:#fff}ul{list-style:none;margin:0;padding:0}'
        'li{padding:10px 14px;border-bottom:1px solid #DDE1E7}li a{color:#0F1B2D;font-weight:600;text-decoration:none}li a:hover{text-decoration:underline}'
        'small{display:block;color:#6B7280;margin-top:2px}p{margin:0;padding:10px 14px;font-size:13px}p a{color:#0F1B2D;font-weight:600}'
        '</style></head><body><h1 id="h">Open tenders</h1><ul id="l"></ul>'
        f'<p><a id="more" href="{html.escape(cfg["site_url"], quote=True)}/tenders/" target="_blank" rel="noopener">See every open tender on Noticehawk</a></p>'
        '<script src="/widget.js"></script></body></html>')
    return paths


def finder(b, pages: list[dict]) -> str:
    """The homepage "what's open for my trade" box: pick a type of work and a region, see the count and go to the list."""
    pairs = {f'{p["category"]}|{p["region"]}': [len(p["rows"]), p["path"]] for p in pages
             if p["category"] and p["region"] and not p.get("place") and not p.get("closing")}
    cats = sorted({k.split("|")[0] for k in pairs}, key=lambda c: b.CATEGORY_LABELS[c])
    regions = sorted({k.split("|")[1] for k in pairs})
    if not pairs:
        return ""
    return ('<div class="finder" id="finder" data-pairs="' + html.escape(json.dumps(pairs), quote=True) + '">'
            '<strong>See what is open for your trade</strong><div class="quick-row">'
            '<select id="f-work" aria-label="Type of work"><option value="">Type of work</option>'
            + "".join(f'<option value="{c}">{html.escape(b.CATEGORY_LABELS[c])}</option>' for c in cats)
            + '</select><select id="f-region" aria-label="Region"><option value="">Region</option>'
            + "".join(f'<option value="{html.escape(r, quote=True)}">{html.escape(r)}</option>' for r in regions)
            + '</select></div><p id="f-out" role="status" aria-live="polite">Pick both to see how many tenders are open today.</p></div>'
            '<script src="/tools.js" defer></script>')


# ---------- pay-per-bid writing ----------

def write_bid(b, base: str, cfg: dict, out: Path) -> list[str]:
    """The bid writing page with its order form, and the customer's private order page."""
    price, pay, api = int(cfg.get("bid_price") or 0), cfg.get("bid_payment_link") or "", cfg.get("bid_url") or ""
    if not (price and api):
        return []
    is_open = bool(pay)
    form = (
        f'<form id="bid-form" class="doc-form work-form" data-api="{html.escape(api, quote=True)}" data-pay="{html.escape(pay, quote=True)}" novalidate>'
        '<label for="b-name">Your business name</label><input id="b-name" name="business_name" type="text" autocomplete="organization" maxlength="160" required>'
        '<label for="b-email">Your email address</label><input id="b-email" name="email" type="email" autocomplete="email" required>'
        '<p class="hint">We send your answers here.</p>'
        '<label for="b-title">Which tender is it?</label><input id="b-title" name="tender_title" type="text" maxlength="300" placeholder="Roof repairs, Hill Primary School" required>'
        '<label for="b-url">Link to the tender notice <span class="opt">(optional)</span></label><input id="b-url" name="tender_url" type="url" maxlength="500" placeholder="https://www.find-tender.service.gov.uk/Notice/...">'
        '<label for="b-deadline">When does the tender close?</label><input id="b-deadline" name="deadline" type="date" required>'
        '<p class="hint">We need at least 3 days before it closes.</p>'
        '<label for="b-files">The tender documents and your own documents</label><input id="b-files" name="files" type="file" multiple accept=".pdf,.docx,.xlsx,.txt">'
        '<p class="hint">The questions and scoring guide from the buyer, plus anything that shows what your firm has done: past bids, case studies, policies, accreditation certificates. '
        'PDF, Word, Excel or text. Up to 8 files of 5 MB each.</p>'
        '<label for="b-questions">The questions to answer <span class="opt">(if they are not in a file)</span></label><textarea id="b-questions" name="questions" rows="6" maxlength="60000" placeholder="Paste each question with its word limit and marks."></textarea>'
        '<label for="b-evidence">About your firm and your past work <span class="opt">(if it is not in a file)</span></label><textarea id="b-evidence" name="evidence" rows="6" maxlength="120000" '
        'placeholder="Similar contracts you have done, with the client, value and dates. Staff, qualifications, accreditations, insurance."></textarea>'
        '<label for="b-notes">Anything else we should know <span class="opt">(optional)</span></label><textarea id="b-notes" name="notes" rows="3" maxlength="4000"></textarea>'
        '<input name="website" type="text" tabindex="-1" autocomplete="off" hidden>'
        '<label class="check"><input id="b-agree" name="agree" type="checkbox" required><span>The documents are mine to share, and I agree to the <a href="/terms/#bid-writing">terms for bid writing</a> '
        'and to my documents being read by AI to write the answers, as set out in the <a href="/privacy/">privacy notice</a>.</span></label>'
        + (f'<button class="btn" type="submit">Continue to payment: £{price}</button>' if is_open else
           '<button class="btn" type="submit">Send, and tell me when it opens</button>')
        + '</form><p id="bid-msg" role="status" aria-live="polite"></p>')
    opening = ('' if is_open else '<p class="result"><strong>Opening shortly.</strong> Send your tender now and we will email you the moment payment opens. Nothing is charged until then.</p>')
    body = (b.HEADER + '<main id="main" class="doc"><h1>Tender answers written for you</h1>'
            f'<p class="lede dark">Send us the tender questions and what your firm has done. We write the answers, to the buyer\'s word limits and scoring, '
            f'from your own evidence. £{price} a tender. No subscription.</p>' + opening +
            '<p class="price-help"><strong>Need help with the price?</strong> We write the answers, not the price. '
            'Try our free <a href="/tools/bid-pricing-worksheet/">bid pricing worksheet</a> to build it up from labour, materials, overheads and profit.</p>'
            '<h2>How it works</h2><ol>'
            '<li><strong>Send the tender.</strong> Upload the buyer\'s questions and scoring guide, and anything that shows your past work.</li>'
            f'<li><strong>Pay once.</strong> £{price} by card, with no VAT added and nothing recurring.</li>'
            '<li><strong>Get your answers within 2 working days.</strong> Read them online, copy them, or download them as a Word document.</li></ol>'
            '<h2>What you get</h2><ul>'
            '<li>A written answer to every quality question, up to 10 questions, kept inside each word limit.</li>'
            '<li>Each answer built around what the buyer says it will score, using your own contracts, people and policies as the evidence.</li>'
            '<li>A list of anything the buyer asks for that your documents did not cover, so you can add it before you submit.</li>'
            '<li><strong>On a paid plan?</strong> Written bids are included once your first payment has been taken: 1 a month on Basic, 5 on Professional and 20 on Premium. '
            'Order with the email address on your account and we will email you a link to confirm, with nothing to pay.</li></ul>'
            '<h2>Send your tender</h2>' + form +
            '<div class="disclosure" id="know"><h2>What you should know</h2><ul>' '<li><strong>The answers are written by AI</strong>, then checked a second time against the buyer\'s scoring guide. No experience is invented: where your evidence does not cover a question, we say so and ask.</li>' '<li><strong>You stay in charge of the bid.</strong> Read every answer, correct anything that is not right, and check whether the buyer asks you to declare the use of AI.</li>' '<li><strong>We do not price the work or submit the bid.</strong> Our <a href="/tools/bid-pricing-worksheet/">bid pricing worksheet</a> helps with the price.</li>' '<li><strong>If we cannot write the answers from what you sent, you get a full refund.</strong></li>' '<li>Your documents are used only for your order and deleted 30 days after we deliver.</li></ul></div>'
            '<p class="fine">Not sure the tender is worth bidding for? Try the free <a href="/tools/bid-or-no-bid/">bid or no bid calculator</a> first.</p></main>'
            '<script src="/bid.js" defer></script>')
    d = out / "bid-writing"
    d.mkdir(parents=True, exist_ok=True)
    ld = content.ld_script({"@context": "https://schema.org", "@type": "Service", "name": "Tender bid writing",
        "serviceType": "Bid writing", "provider": {"@type": "Organization", "name": "Noticehawk", "url": cfg["site_url"]},
        "areaServed": "GB", "url": cfg["site_url"] + "/bid-writing/",
        "description": "Written answers to public tender questions for small construction, maintenance and cleaning firms, back within 2 working days.",
        "offers": {"@type": "Offer", "price": str(price), "priceCurrency": "GBP"}})
    (d / "index.html").write_text(b.page(base, cfg, "/bid-writing/", "Tender bid writing for small firms, £" + str(price) + " a bid | Noticehawk",
        f"Send the tender questions and your evidence, and get written answers back within 2 working days. £{price} a tender, no subscription.", body, ld))
    (d / "order").mkdir(exist_ok=True)
    (d / "order" / "index.html").write_text(b.page(base, cfg, "/bid-writing/order/", "Your bid writing order | Noticehawk", "Your bid writing order.",
        b.HEADER + f'<main id="main" class="doc" data-api="{html.escape(api, quote=True)}"><h1 id="order-h">Your order</h1>'
        '<div id="order" aria-live="polite"><p>Loading.</p></div></main><script src="/bid.js" defer></script>', '<meta name="robots" content="noindex">'))
    return ["/bid-writing/"]


def write_check(b, base: str, cfg: dict, out: Path) -> list[str]:
    """The one-off tender check page with its order form, and the customer's private order page."""
    price, pay, api = int(cfg.get("check_price") or 0), cfg.get("check_payment_link") or "", cfg.get("bid_url") or ""
    if not (price and pay and api):
        return []
    form = (
        f'<form id="bid-form" class="doc-form work-form" data-kind="check" data-api="{html.escape(api, quote=True)}" data-pay="{html.escape(pay, quote=True)}" novalidate>'
        '<label for="b-name">Your business name</label><input id="b-name" name="business_name" type="text" autocomplete="organization" maxlength="160" required>'
        '<label for="b-email">Your email address</label><input id="b-email" name="email" type="email" autocomplete="email" required>'
        '<p class="hint">We send your check here.</p>'
        '<label for="b-title">Which tender is it?</label><input id="b-title" name="tender_title" type="text" maxlength="300" placeholder="Roof repairs, Hill Primary School" required>'
        '<label for="b-url">Link to the tender notice</label><input id="b-url" name="tender_url" type="url" maxlength="500" placeholder="https://www.find-tender.service.gov.uk/Notice/...">'
        '<p class="hint">The official notice page. Or upload the tender documents below.</p>'
        '<label for="b-deadline">When does the tender close?</label><input id="b-deadline" name="deadline" type="date" required>'
        '<label for="b-files">The tender documents <span class="opt">(optional, but they make the check much better)</span></label><input id="b-files" name="files" type="file" multiple accept=".pdf,.docx,.xlsx,.txt">'
        '<p class="hint">Instructions to tenderers, the specification, the scoring guide. PDF, Word, Excel or text. Up to 8 files of 5 MB each.</p>'
        '<label for="b-evidence">About your firm</label><textarea id="b-evidence" name="evidence" rows="6" maxlength="120000" '
        'placeholder="Turnover, insurance cover (public liability, employer\'s liability, professional indemnity), accreditations, staff numbers, and similar contracts you have done."></textarea>'
        '<p class="hint">The check measures the tender against only what you tell us here. We never assume you have something you did not say.</p>'
        '<label for="b-notes">Anything else we should know <span class="opt">(optional)</span></label><textarea id="b-notes" name="notes" rows="3" maxlength="4000"></textarea>'
        '<input name="website" type="text" tabindex="-1" autocomplete="off" hidden>'
        '<label class="check"><input id="b-agree" name="agree" type="checkbox" required><span>The documents are mine to share, and I agree to the <a href="/terms/#bid-writing">terms</a> '
        'and to my documents being read by AI to write the check, as set out in the <a href="/privacy/">privacy notice</a>.</span></label>'
        f'<button class="btn" type="submit">Continue to payment: £{price}</button>'
        '</form><p id="bid-msg" role="status" aria-live="polite"></p>')
    body = (b.HEADER + '<main id="main" class="doc"><h1>Tender check: should you bid?</h1>'
            f'<p class="lede dark">A written check of one tender, back within 1 working day: what the buyer asks for, how your firm measures up, '
            f'what to find out first, and whether it is worth bidding. £{price}, once. No subscription.</p>'
            '<h2>What you get</h2><ul>'
            '<li><strong>What the buyer asks for.</strong> Turnover, insurance levels, accreditations, TUPE, site visits, form of contract, retentions and how the bid is scored, as far as the documents say.</li>'
            '<li><strong>How your firm measures up.</strong> Each requirement marked Met, Not shown or Looks short against what you tell us. We never assume you have something you did not say.</li>'
            '<li><strong>What to find out first.</strong> Up to five questions to put to the buyer before you spend time on the bid.</li>'
            '<li><strong>Who usually wins.</strong> Where we hold the buyer\'s or area\'s award history: the usual winners and typical contract values.</li>'
            '<li><strong>Our view.</strong> Worth bidding, worth bidding if you close the gaps, or probably not.</li></ul>'
            '<h2>How it works</h2><ol>'
            '<li><strong>Send the tender.</strong> A link to the notice, and the documents if you have them.</li>'
            f'<li><strong>Pay once.</strong> £{price} by card, with no VAT added and nothing recurring.</li>'
            '<li><strong>Read your check within 1 working day.</strong> Online, and we email you when it is ready.</li></ol>'
            '<p class="price-help"><strong>Decided to bid?</strong> We can <a href="/bid-writing/">write the answers for you</a>, included in every paid plan or £'
            + str(int(cfg.get("bid_price") or 0)) + ' a tender. Pricing it yourself? Use the free <a href="/tools/bid-pricing-worksheet/">bid pricing worksheet</a>.</p>'
            '<h2>Send your tender</h2>' + form +
            '<div class="disclosure"><h2>What you should know</h2><ul>'
            '<li><strong>The check is written by AI</strong> from the documents and what you tell us. It is a view to help you decide, not advice, and the official notice is the authority on every detail.</li>'
            '<li><strong>If we cannot check it</strong> from what you send, we tell you what is missing or refund you in full.</li></ul></div>'
            '<p class="fine">Prefer to judge it yourself? Try the free <a href="/tools/bid-or-no-bid/">bid or no bid calculator</a>.</p></main>'
            '<script src="/bid.js" defer></script>')
    d = out / "tender-check"
    d.mkdir(parents=True, exist_ok=True)
    ld = content.ld_script({"@context": "https://schema.org", "@type": "Service", "name": "Tender check",
        "serviceType": "Tender review", "provider": {"@type": "Organization", "name": "Noticehawk", "url": cfg["site_url"]},
        "areaServed": "GB", "url": cfg["site_url"] + "/tender-check/",
        "description": "A written check of one public tender for a small construction, maintenance or cleaning firm: requirements, fit and whether to bid.",
        "offers": {"@type": "Offer", "price": str(price), "priceCurrency": "GBP"}})
    (d / "index.html").write_text(b.page(base, cfg, "/tender-check/", f"Tender check for small firms, £{price} | Noticehawk",
        f"A written check of one public tender: what the buyer asks for, how your firm measures up and whether to bid. £{price}, back within 1 working day.", body, ld))
    (d / "order").mkdir(exist_ok=True)
    (d / "order" / "index.html").write_text(b.page(base, cfg, "/tender-check/order/", "Your tender check | Noticehawk", "Your tender check.",
        b.HEADER + f'<main id="main" class="doc" data-api="{html.escape(api, quote=True)}"><h1 id="order-h">Your tender check</h1>'
        '<div id="order" aria-live="polite"><p>Loading.</p></div></main><script src="/bid.js" defer></script>', '<meta name="robots" content="noindex">'))
    return ["/tender-check/"]


# ---------- links between tenders, firms and buyers ----------
# Filled once at the start of a build so that any page can link a tender, a firm or a buyer to its own page.
LINKS: dict[str, dict] = {"tender": {}, "supplier": {}, "buyer": {}}


def firm_key(name: str) -> str:
    return re.sub(r"[\s,.]*\b(limited|ltd|plc|llp)\b\.?\s*$", "", re.sub(r"\s+", " ", (name or "").strip().lower()))


def valid_suppliers(stats: dict) -> list[dict]:
    firms = [s for s in stats.get("suppliers") or []
             if s.get("name") and s.get("number") and len([r for r in s.get("rows") or [] if str(r.get("url", "")).startswith("https://")]) >= 3]
    return firms if len(firms) >= 20 else []


def valid_tenders(b, stats: dict) -> list[dict]:
    return [t for t in stats.get("tenders") or []
            if t.get("id") and t.get("title") and t.get("buyer") and t.get("deadline") and t.get("category") in b.CATEGORY_LABELS
            and str(t.get("url", "")).startswith(b.NOTICE_PREFIXES)]


def tender_path(b, t: dict) -> str:
    name = re.sub(r"[^a-z0-9]+", "-", b.tidy_title(t["title"]).lower()).strip("-")[:70].strip("-") or "tender"
    return f"/tender/{name}-{t['id']}/"


SPECIALISM_PAGES: set[str] = set()   # the specialisms with a page in this build, so firm pages only link to those


def setup_links(b, stats: dict) -> None:
    for d in LINKS.values():
        d.clear()
    for t in valid_tenders(b, stats):
        LINKS["tender"][t["url"]] = tender_path(b, t)
    for s in valid_suppliers(stats):
        LINKS["supplier"].setdefault(firm_key(s["name"]), f"/suppliers/{supplier_slug(s)}/")
    buyers = [x for x in stats.get("buyers") or [] if x.get("name") and int(x.get("awards") or 0) >= 8]
    LINKS["buyer"].update(content.buyer_slugs(b, buyers))
    import specialisms                      # here, not at the top: that module imports this one
    SPECIALISM_PAGES.clear()
    SPECIALISM_PAGES.update(s["slug"] for s in specialisms.valid(stats))


def firm_cell(name: str) -> str:
    """A firm's name, linked to its page when it has one."""
    path, shown = LINKS["supplier"].get(firm_key(name)), html.escape(firm_name(name))
    return f'<a href="{path}">{shown}</a>' if path else shown


def buyer_cell(name: str) -> str:
    path, shown = LINKS["buyer"].get(content.buyer_key(name)), html.escape(content.friendly(name))
    return f'<a href="{path}">{shown}</a>' if path else shown


# ---------- firms that win public work ----------

def firm_name(raw: str) -> str:
    """A company name in ordinary capitals, keeping initials such as C.L.C. in capitals."""
    return re.sub(r"(?<=\.)[a-z](?=\.)", lambda m: m.group(0).upper(), content.friendly(raw))


def supplier_slug(s: dict) -> str:
    name = re.sub(r"[^a-z0-9]+", "-", firm_name(s["name"]).lower().replace("&", "and")).strip("-")[:60].strip("-")
    return f"{name}-{s['number'].lower()}"


# Google listed few of the supplier pages with only a handful of contracts and judged them too alike (Search Console,
# Dec 2026: most "crawled, not indexed" pages were these). Firms with fewer contracts keep their page, unindexed.
# TO REVIEW (asked for by the owner on 25 Dec 2026): the pages gained contracts ending, size and pace, specialist work
# and rival firms on 25 Dec 2026. Once Search Console shows how Google treats the richer pages (mid-January 2027 at the
# earliest), decide whether to lower this to 5: about 400 more firms have 5 to 7 contracts. See docs/to-review.md.
SUPPLIER_INDEX_MIN = 8


def write_suppliers(b, base: str, cfg: dict, out: Path, stats: dict, updated_text: str, start: str) -> list[str]:
    """One page per limited company with three or more public contracts awarded to it alone in the last three years."""
    firms = valid_suppliers(stats)
    if not firms:
        return []
    paths: list[str] = []
    label = lambda c: b.CATEGORY_LABELS.get(c, "")

    def put(path: str, title: str, desc: str, body: str, crumbs: list, extra: dict | None = None, index: bool = True) -> None:
        d = out / path.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        head = content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, crumbs)})
        if extra:
            head += content.ld_script(extra)
        if not index:      # kept for readers and links, but not offered to search engines or the sitemap
            head += '<meta name="robots" content="noindex, follow">'
        (d / "index.html").write_text(b.page(base, cfg, path, f"{title} | Noticehawk", desc[:300], body, head))
        if index:
            paths.append(path)

    home = [("Home", "/"), ("Who wins public work", "/suppliers/")]
    for s in firms:
        name, path = firm_name(s["name"]), f"/suppliers/{supplier_slug(s)}/"
        rows = [r for r in s["rows"] if str(r.get("url", "")).startswith("https://")]
        cats = [c for c in s.get("categories") or [] if label(c["name"])]
        regions, buyers = s.get("regions") or [], s.get("buyers") or []
        work = ", ".join(label(c["name"]).lower() for c in cats[:3]) or "construction and maintenance"
        where = regions[0]["name"] if regions else ""
        total = b.money(s.get("total")) if (s.get("total") or 0) >= 1000 else ""
        table = content.table(
            ["Contract", "Buyer", "Value", "Awarded", "Ends"],
            [[f'<a href="{html.escape(r["url"], quote=True)}" rel="noopener">{html.escape(b.tidy_title(r["title"]))}</a>',
              buyer_cell(r["buyer"]), b.money(r.get("value")), _ends(r["awarded"]), _ends(r["ends"]) if r.get("ends") else ""]
             for r in rows], nums=(2,))
        ending_rows = [r for r in s.get("ending_rows") or [] if str(r.get("url", "")).startswith("https://")]
        ending_html = ""
        if ending_rows:
            ending_html = ('<h2 class="sub">Contracts ending soon</h2>'
                           '<p>Held by this firm and due to end in the next 18 months. Most public contracts are put out to tender again, often several months before the end date.</p>'
                           + content.table(["Contract", "Buyer", "Value", "Ends"],
                                           [[f'<a href="{html.escape(r["url"], quote=True)}" rel="noopener">{html.escape(b.tidy_title(r["title"]))}</a>',
                                             buyer_cell(r["buyer"]), b.money(r.get("value")), _ends(r["ends"])] for r in ending_rows], nums=(2,)))
        years = sorted((int(y), int(n)) for y, n in (s.get("years") or {}).items() if str(y).isdigit())
        size_html = ""
        if s.get("median") and len(years) >= 1:
            size_html = ('<h2 class="sub">Size and pace</h2><p>'
                         + f'The typical contract was worth {b.money(s["median"])}'
                         + (f', and the largest {b.money(s["largest"])}' if (s.get("largest") or 0) > (s.get("median") or 0) else '') + '. '
                         + 'By year of award: ' + ", ".join(f'{n} in {y}' for y, n in years) + '.</p>')
        specs = [x for x in s.get("specialisms") or [] if x.get("slug") and x.get("label")]
        spec_html = ('<h2 class="sub">Specialist work</h2><ul class="chips links">' + "".join(
            f'<li><a href="/contracts/{html.escape(x["slug"])}/">{html.escape(x["label"])}<span>{int(x["n"])}</span></a></li>'
            for x in specs if x["slug"] in SPECIALISM_PAGES) + '</ul>') if any(x["slug"] in SPECIALISM_PAGES for x in specs) else ''
        rivals = [x for x in s.get("rivals") or [] if firm_key(x.get("name") or "") in LINKS["supplier"]]
        rival_html = ('<h2 class="sub">Firms that win similar work from the same buyers</h2><ul>' + "".join(
            f'<li>{firm_cell(x["name"])}: {int(x["n"])} {"contract" if int(x["n"]) == 1 else "contracts"} from '
            f'{int(x["buyers"])} of the same {"buyer" if int(x["buyers"]) == 1 else "buyers"}</li>' for x in rivals) + '</ul>') if rivals else ''
        top = cats[0]["name"] if cats else None
        same = (f'<a href="{list_path(b, top)}">open {html.escape(label(top).lower())} tenders</a>' if top and list_path(b, top) != "/tenders/" else '<a href="/tenders/">open tenders</a>')
        lede = (f'{html.escape(name)} has been awarded {s["n"]} public-sector contracts on its own in the last three years'
                + (f', worth {total} in total' if total else '') + f'. Mostly {html.escape(work)}'
                + (f', most often in {html.escape(("the " if where.split()[0] in ("North", "South", "East", "West") else "") + where)}' if where else '')
                + f'. Counted on {updated_text} from published award notices.')
        body = (b.HEADER + '<main id="main" class="doc wide">' + content.trail(home + [(name, path)])
                + f'<h1>{html.escape(name)}: public contracts won</h1><p class="lede dark">{lede}</p>'
                + '<div class="facts">'
                + f'<div><b>{s["n"]}</b><span>contracts in three years</span></div>'
                + (f'<div><b>{total}</b><span>total value</span></div>' if total else '')
                + f'<div><b>{len(buyers)}{"+" if len(buyers) >= 6 else ""}</b><span>public buyers</span></div>'
                + (f'<div><b>{s["ending"]}</b><span>ending in the next 18 months</span></div>' if s.get("ending") else '') + '</div>'
                + '<h2 class="sub">Most recent contracts</h2>' + table
                + ending_html + size_html
                + (('<h2 class="sub">Who it works for</h2><ul>' + "".join(
                    f'<li>{buyer_cell(x["name"])}: {x["n"]} {"contract" if x["n"] == 1 else "contracts"}</li>' for x in buyers) + '</ul>'
                    + (f'<p class="fine">And {int(s["buyer_count"]) - len(buyers)} more {"buyer" if int(s["buyer_count"]) - len(buyers) == 1 else "buyers"} with fewer contracts.</p>'
                       if int(s.get("buyer_count") or 0) > len(buyers) else '')) if buyers else '')
                + (('<h2 class="sub">Type of work</h2><ul class="chips links">' + "".join(
                    f'<li><a href="{list_path(b, c["name"])}">{html.escape(label(c["name"]))}<span>{c["n"]}</span></a></li>' for c in cats) + '</ul>') if cats else '')
                + spec_html + rival_html
                + f'<h2 class="sub">Bidding for the same work</h2><p>These contracts were all advertised publicly, and most will be put out to tender again when they end. '
                  f'See {same}, or the <a href="/renewals/">contracts coming up for renewal</a>.</p>'
                + f'<p class="fine">Company number {html.escape(s["number"])}, as given in the award notices. Only contracts awarded to this company alone are counted: places on frameworks and shared awards are left out, '
                  'so the firm may have won more. Contains public sector information licensed under the Open Government Licence v3.0. '
                  'If anything here is wrong, write to hello@noticehawk.co.uk and we will correct it.</p></main>' + start)
        put(path, f"{name}: public sector contracts won",
            f"{name} has won {s['n']} public-sector contracts in the last three years" + (f", worth {total}" if total else "") + f": {work}. See each contract, the buyer, the value and when it ends.",
            body, home + [(name, path)], index=s["n"] >= SUPPLIER_INDEX_MIN)

    by_cat: dict[str, list] = {}
    for s in firms:
        cats = [c["name"] for c in s.get("categories") or [] if label(c["name"])]
        if cats:
            by_cat.setdefault(cats[0], []).append(s)
    item = lambda s: (f'<li><a href="/suppliers/{supplier_slug(s)}/">{html.escape(firm_name(s["name"]))}</a> '
                      f'<span class="fine">{s["n"]} contracts' + (f', {b.money(s["total"])}' if (s.get("total") or 0) >= 1000 else '') + '</span></li>')
    sections = "".join(f'<h2 class="sub" id="{b.category_slug(c)}">{html.escape(label(c))}</h2><ul class="cols">' + "".join(item(s) for s in sorted(ss, key=lambda s: -s["n"])) + '</ul>'
                       for c, ss in sorted(by_cat.items(), key=lambda kv: -len(kv[1])))
    jump = "".join(f'<li><a href="#{b.category_slug(c)}">{html.escape(label(c))}<span>{len(ss)}</span></a></li>' for c, ss in sorted(by_cat.items(), key=lambda kv: -len(kv[1])))
    put("/suppliers/", "Who wins public construction, maintenance and cleaning contracts",
        f"{len(firms):,} firms that have each won three or more UK public-sector construction, maintenance or cleaning contracts in the last three years: what they won, from whom and for how much.",
        b.HEADER + '<main id="main" class="doc wide">' + content.trail(home)
        + '<h1>Who wins public work</h1>'
        f'<p class="lede dark">{len(firms):,} firms have each been awarded three or more UK public-sector construction, maintenance or cleaning contracts on their own in the last three years. '
        f'See what each one won, from whom and for how much. Counted on {updated_text} from published award notices.</p>'
        '<ul class="chips links">' + jump + '</ul>' + sections
        + '<p class="fine">Listed by the type of work each firm wins most. Only limited companies named with a company number in the award notice are shown. '
          'Contains public sector information licensed under the Open Government Licence v3.0.</p></main>' + start, home)
    return paths


# ---------- a page for every tender ----------

def _day(iso: str) -> str:
    d = date.fromisoformat(str(iso)[:10])
    return f"{d.day} {d:%B %Y}"


def _excerpt(text: str, limit: int = 700) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    stop = max(cut.rfind(". "), cut.rfind("; "))
    return (cut[:stop + 1] if stop > limit * 0.5 else cut[:cut.rfind(" ")]) + " …"


def write_tenders(b, base: str, cfg: dict, out: Path, stats: dict, pages: list[dict], start: str) -> list[str]:
    """One page per tender: open ones, and those closed in the last 60 days so links and search results keep working."""
    tenders = valid_tenders(b, stats)
    paths: list[str] = []
    today = date.fromisoformat(str(stats["generated_at"])[:10])
    by_place = {(p["category"], p["region"]): p for p in pages if not p.get("place")}
    # County and council pages that exist in this build: (slug, work type or None) -> page. Only these are linked.
    areas = {(b.slug(p["place"]), p["category"]): p for p in pages if p.get("place")}
    # The same tender is sometimes published more than once (a new notice, a correction). Each copy keeps its page so
    # links work, but points search engines at one: the copy with the latest closing date, newest first.
    same: dict[tuple, str] = {}
    for t in sorted(tenders, key=lambda x: (str(x.get("deadline") or ""), str(x.get("published") or "")), reverse=True):
        same.setdefault((t["buyer"], b.tidy_title(t["title"]).lower()), tender_path(b, t))
    for t in tenders:
        path, title, buyer = tender_path(b, t), b.tidy_title(t["title"]), content.friendly(t["buyer"])
        main_copy = same[(t["buyer"], title.lower())]
        label = b.CATEGORY_LABELS[t["category"]]
        cat_path = list_path(b, t["category"])
        closes = date.fromisoformat(str(t["deadline"])[:10])
        days = (closes - today).days
        is_open = bool(t.get("open")) and days >= 0
        where = ", ".join(x for x in dict.fromkeys([t.get("council"), t.get("county"), t.get("region")]) if x)
        value = b.money(t.get("value")) if (t.get("value") or 0) > 0 else ""
        facts = [("Closes", _day(t["deadline"]) + (f" ({days} day{'' if days == 1 else 's'} left)" if is_open else " (closed)")),
                 ("Value", value or "Not stated"), ("Buyer", buyer_cell(t["buyer"])), ("Where", html.escape(where) or "Not stated"),
                 ("Type of work", f'<a href="{cat_path}">{html.escape(label)}</a>'), ("Published", _day(t["published"]) if t.get("published") else "")]
        if t.get("lots") and int(t["lots"]) > 1:
            facts.append(("Lots", f"{int(t['lots'])}: you can bid for one or more"))
        if t.get("method"):
            facts.append(("Procedure", html.escape(t["method"])))
        notes = (["The buyer has marked this as suitable for smaller firms."] if t.get("sme") else []) + (
            [f"Check before you bid: {html.escape(', '.join(t['checks']).lower())}."] if t.get("checks") else [])
        excerpt = _excerpt(t.get("excerpt") or "")
        listing = by_place.get((t["category"], t.get("region")))
        more = [(f"More {label.lower()} tenders" + (f" in {t['region']}" if listing else ""), listing["path"] if listing else cat_path)]
        region_page = by_place.get((None, t.get("region")))
        if region_page:
            more.append((f"All open tenders in {t['region']}", region_page["path"]))
        # Link to the county or council page this tender sits in (people search "<work> contracts <county>").
        for raw in (t.get("county"), t.get("council")):
            area = (raw or "").split(",")[0].strip()
            if area and (b.slug(area), None) in areas:
                more.append((f"All open construction tenders and contracts in {area}", areas[(b.slug(area), None)]["path"]))
                work_area = areas.get((b.slug(area), t["category"]))
                if work_area:
                    more.append((f"{label} tenders and contracts in {area}", work_area["path"]))
                break
        if LINKS["buyer"].get(content.buyer_key(t["buyer"])):
            more.append((f"What {buyer} buys and who wins", LINKS["buyer"][content.buyer_key(t["buyer"])]))
        import specialisms                      # here, not at the top: that module imports this one
        more += [(f"{lab} contracts: who buys and who wins", p) for lab, p in specialisms.for_title(stats, t["title"])]
        renewals = f"/renewals/{b.category_slug(t['category'])}/"
        more += ([(f"{label} contracts coming up for renewal", renewals)] if (out / renewals.strip("/") / "index.html").exists() else []) + [
                 ("Is it worth bidding? Two-minute calculator", "/tools/bid-or-no-bid/")]
        crumbs = [("Home", "/"), ("Browse tenders", "/tenders/"), (label, cat_path), (title, path)]
        closed_note = ("" if is_open else f'<p class="result"><strong>This tender has closed.</strong> Bids were due by {_day(t["deadline"])}. '
                       f'See <a href="{cat_path}">open {html.escape(label.lower())} tenders</a>.</p>')
        body = (b.HEADER + '<main id="main" class="doc wide">' + content.trail(crumbs[:-1]) + f'<h1>{html.escape(title)}</h1>' + closed_note
                + f'<p class="lede dark">{html.escape(buyer)} {"is inviting" if is_open else "invited"} bids for this {html.escape(label.lower())} contract'
                + (f' in {html.escape(where.split(", ")[0])}' if where else '') + (f', worth {value}' if value else '')
                + (f'. Bids close on {_day(t["deadline"])}.' if is_open else '.') + '</p>'
                + f'<p class="top-actions"><a class="btn outline" href="{html.escape(t["url"], quote=True)}" rel="noopener">Official notice</a>'
                + (' <a href="#bid-box">Get this bid written</a>' if is_open and days >= 4 else '') + '</p>'
                + '<dl class="facts-list">' + "".join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in facts if v) + '</dl>'
                + "".join(f'<p class="note">{n}</p>' for n in notes)
                + (f'<h2 class="sub">What the buyer says</h2><blockquote class="notice">{html.escape(excerpt)}</blockquote>' if len(excerpt) >= 60 else '')
                + f'<p><a class="btn dark" href="{html.escape(t["url"], quote=True)}" rel="noopener">{"Read the full notice and bid" if is_open else "Read the official notice"}</a></p>'
                + (b.bid_box(cfg, {"title": title, "url": t["url"], "deadline": t["deadline"]}) + b.price_box() if is_open else '')
                + '<p class="fine">The link goes to the official notice, where the documents and the way to bid are set out. Contains public sector information licensed under the Open Government Licence v3.0.</p>'
                + ('<h2 class="sub">Get tenders like this by email</h2>' + b.quick_signup(cfg, listing, f"{label} tenders in {t['region']}") if is_open and listing else '')
                + '<h2 class="sub">On a paid plan</h2><p>Subscribers also see how well this tender suits their firm, scored out of 100, how bids will be judged, '
                  'the contract length, where the documents are kept and what each bid needs. <a href="/#pricing">See the plans</a>, or have the '
                  '<a href="/bid-writing/">answers written for you</a>.</p>'
                + '<h2 class="sub">Related</h2><ul>' + "".join(f'<li><a href="{p}">{html.escape(text)}</a></li>' for text, p in more) + '</ul></main>'
                + ('' if is_open and listing else start))
        desc = (f"{buyer} tender: {title}. " + (f"Worth {value}. " if value else "") + (f"Bids close {_day(t['deadline'])}. " if is_open else f"Closed {_day(t['deadline'])}. ")
                + f"{label} contract" + (f" in {where.split(', ')[0]}" if where else "") + ": what the buyer asks for and where to bid.")
        d = out / path.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        head = content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, crumbs)})
        (d / "index.html").write_text(b.page(base, cfg, path, f"{title[:80]}: {buyer[:40]} tender | Noticehawk", desc[:300], body, head,
                                              canonical=main_copy if main_copy != path else None))
        paths.append(path)
    return paths


# ---------- the figures: who wins public construction work ----------

def _year_link(stats: dict) -> str:
    import yearly                           # here, not at the top: that module imports this one
    y = yearly.valid(stats)
    return (f'<p>For one calendar year at a fixed address, see <a href="{yearly.path_for(int(y["year"]))}">UK public construction contracts in {int(y["year"])}: the year in figures</a>.</p>'
            if y else '')


def write_report(b, base: str, cfg: dict, out: Path, stats: dict, updated_text: str, start: str) -> list[str]:
    r = stats.get("report") or {}
    if int(r.get("contracts") or 0) < 500:
        return []
    pct = lambda k: f"{int(r[k])}%"
    n = lambda k: f"{int(r[k]):,}"
    period = f"{_day(r['from'])} to {_day(r['to'])}"
    cats = [c for c in r.get("by_category") or [] if c["category"] in b.CATEGORY_LABELS]
    cat_table = content.table(["Type of work", "Contracts", "Typical value", "Under £250,000"],
                              [[f'<a href="{list_path(b, c["category"])}">{html.escape(b.CATEGORY_LABELS[c["category"]])}</a>',
                                f'{int(c["n"]):,}', b.money(c["median"]), f'{int(c["under_250k"])}%'] for c in cats], nums=(1, 2, 3))
    reg_table = content.table(["Region", "Contracts", "Typical value"],
                              [[html.escape(x["region"]), f'{int(x["n"]):,}', b.money(x["median"])] for x in r.get("by_region") or []], nums=(1, 2))
    tender_part = ""
    if int(r.get("tenders") or 0) >= 200 and r.get("median_days"):
        tender_part = (f'<h2>How long firms get to bid</h2><p>Across {n("tenders")} tenders published since {_day(r["tenders_from"])}, the typical time from '
                       f'publication to deadline was <strong>{int(r["median_days"])} days</strong>. {pct("under_21_days")} gave less than three weeks.'
                       + (f' Where the buyer said either way, {pct("sme")} were marked suitable for smaller firms.' if r.get("sme") else '') + '</p>')
    path = "/reports/who-wins-public-construction-work/"
    crumbs = [("Home", "/"), ("Who wins public construction work: the figures", path)]
    body = (b.HEADER + '<main id="main" class="doc wide">' + content.trail(crumbs)
            + '<h1>Who wins public construction work: the figures</h1>'
            f'<p class="lede dark">UK public bodies reported {n("contracts")} construction, building maintenance and cleaning contracts as awarded in the last year, '
            f'worth {b.money(r["value"])}. Most were small, and most of the firms that won one had not won another all year.</p>'
            f'<p class="fine">Covers {period}. Updated every day from published award notices; this page was built on {updated_text}.</p>'
            '<div class="facts">'
            f'<div><b>{b.money(r["median"])}</b><span>typical contract value</span></div>'
            f'<div><b>{pct("under_250k")}</b><span>of contracts were under £250,000</span></div>'
            f'<div><b>{n("firms")}</b><span>different firms won a contract on their own</span></div>'
            f'<div><b>{pct("one_win_firms")}</b><span>of those firms won exactly one</span></div></div>'
            '<h2>Most public contracts are small</h2>'
            f'<p>The typical contract was worth {b.money(r["median"])}. {pct("under_100k")} were under £100,000, {pct("under_250k")} under £250,000 and {pct("under_1m")} under £1 million. '
            'The large schemes that make the news are a small part of what is bought.</p>'
            '<h2>The work is spread widely</h2>'
            f'<p>{n("firms")} different firms were awarded a contract on their own. {pct("one_win_firms")} of them won exactly one, and those single wins made up {pct("to_one_win_firms")} of all contracts. '
            f'At the other end, {n("firms_5plus")} firms won five or more, taking {pct("to_5plus")} of contracts between them. '
            'See <a href="/suppliers/">the firms that win most often</a>.</p>'
            + tender_part
            + f'<h2>What comes back to the market next</h2><p>{n("ending")} current contracts worth £10,000 or more reach their end date in the next 12 months'
            + (f', worth {b.money(r["ending_value"])} between them' if r.get("ending_value") else '')
            + '. Most will be put out to tender again. See <a href="/renewals/">contracts coming up for renewal</a>, with who holds each one.</p>'
            '<h2>By type of work</h2>' + cat_table + '<h2>By region</h2>' + reg_table
            + '<h2>How these figures are worked out</h2><ul>'
            '<li>The source is award notices published on Find a Tender, Contracts Finder and Public Contracts Scotland, for work we classify as construction, building maintenance or cleaning.</li>'
            '<li>Contracts worth between £1,000 and £50 million are counted. Framework agreements, where the stated value is a ceiling for many firms, are left out.</li>'
            '<li>"Typical" means the median: half of contracts were worth more and half less.</li>'
            '<li>Firms are counted where a contract was awarded to one named supplier. Public bodies do not have to publish every small contract, so the smallest work is under-counted.</li></ul>'
            f'<h2>Using these figures</h2><p>You are welcome to quote them. Please credit Noticehawk and link to this page: {html.escape(cfg["site_url"])}{path}. '
            'For a breakdown by region or trade, write to hello@noticehawk.co.uk.</p>' + _year_link(stats) + '</main>' + start)
    d = out / path.strip("/")
    d.mkdir(parents=True, exist_ok=True)
    head = content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, crumbs)})
    (d / "index.html").write_text(b.page(
        base, cfg, path, "Who wins public construction work: the figures | Noticehawk",
        f"{n('contracts')} UK public construction, maintenance and cleaning contracts in a year: {pct('under_250k')} were under £250,000 and {pct('one_win_firms')} of winning firms won just one. Updated daily.",
        body, head))
    return [path]


LISTS: set[str] = set()      # the tender list pages this build makes, so links only point at lists that exist


def list_path(b, category: str | None = None, region: str | None = None) -> str:
    """The closest tender list that exists: trade and region, then trade, then region, then all tenders."""
    tries = []
    if category and region:
        tries.append(f"/tenders/{b.category_slug(category)}/{b.slug(region)}/")
    if category:
        tries.append(f"/tenders/{b.category_slug(category)}/")
    if region:
        tries.append(f"/tenders/{b.slug(region)}/")
    return next((p for p in tries if p in LISTS), "/tenders/")



# ---- Which e-tendering portals buyers use (from the tenders whose documents we open) ----
OWN = "The buyer's own website, email or form"


def write_portals(b, base: str, cfg: dict, out: Path, stats: dict, updated_text: str, start: str) -> list[str]:
    p = stats.get("portals") or {}
    rows = [x for x in p.get("portals") or [] if x.get("name") and int(x.get("tenders") or 0) > 0]
    checked = int(p.get("checked") or 0)
    if checked < 200 or len(rows) < 5:
        return []
    path = "/reports/tender-portals/"
    named = [x for x in rows if x["name"] != OWN]
    top3 = sum(int(x["tenders"]) for x in named[:3])
    share = round(100 * top3 / checked)
    own = next((x for x in rows if x["name"] == OWN), None)
    table = ('<div class="table-wrap"><table class="data"><thead><tr><th>Portal</th><th>Tenders</th><th>Buyers</th>'
             '<th>Buyers using it, most tenders first</th></tr></thead><tbody>'
             + "".join(f'<tr><td data-label="Portal"><strong>{html.escape(x["name"])}</strong></td>'
                       f'<td data-label="Tenders">{int(x["tenders"]):,}</td><td data-label="Buyers">{int(x["buyers"]):,}</td>'
                       f'<td data-label="Buyers using it">{", ".join(buyer_cell(n) for n in (x.get("top") or [])[:6])}</td></tr>'
                       for x in rows) + '</tbody></table></div>')
    crumbs = [("Home", "/"), ("Which tender portals buyers use", path)]
    body = (b.HEADER + '<main id="main" class="doc wide">' + content.trail(crumbs)
            + '<h1>Which tender portals UK buyers use for construction work</h1>'
            + f'<p class="lede dark">Find a Tender and Contracts Finder advertise public contracts, but the documents and the bid itself '
              f'usually sit on a separate e-tendering portal, and each portal has its own supplier registration. Of the {checked:,} '
              f'construction, building maintenance and cleaning tenders whose documents we have opened since {_day(p["since"])}, '
              f'this is where they were run. Updated {html.escape(updated_text)}.</p>'
            + '<div class="facts"><div><b>' + f'{share}%' + '</b><span>run on the three busiest portals: '
            + html.escape(", ".join(x["name"] for x in named[:3])) + '</span></div>'
            + f'<div><b>{len(named)}</b><span>named portals in use</span></div>'
            + (f'<div><b>{round(100 * int(own["tenders"]) / checked)}%</b><span>run from the buyer\'s own website, by email or by form</span></div>' if own else '')
            + '</div>'
            + table
            + '<h2>What this means if you bid</h2><ul>'
              '<li>Register on the busiest portals before you need them. Signing up as a supplier is free, but some ask for company '
              'details and documents, and it is easy to run short of time once a tender is open.</li>'
              '<li>A notice on Find a Tender or Contracts Finder tells you which portal to use. Our tender pages link to the official '
              'notice, where the portal and the way to bid are set out.</li>'
              '<li>Smaller buyers such as parish and town councils often take bids by email or through their own website, so read '
              'each notice for how to respond.</li></ul>'
            + '<h2>How these figures are made</h2><ul>'
              '<li>They come from the tender documents we open to write our tender pages, so they cover most open construction, '
              'maintenance and cleaning tenders but not every one.</li>'
              '<li>Portals that are versions of the same system are counted together, for example ProContract and Proactis.</li></ul>'
            + f'<h2>Using these figures</h2><p>You are welcome to quote them. Please credit Noticehawk and link to this page: '
              f'{html.escape(cfg["site_url"])}{path}.</p>'
            + '<p><a href="/tenders/">Browse open construction tenders</a> · '
              '<a href="/reports/who-wins-public-construction-work/">Who wins public construction work: the figures</a></p></main>' + start)
    d = out / path.strip("/")
    d.mkdir(parents=True, exist_ok=True)
    head = content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, crumbs)})
    (d / "index.html").write_text(b.page(
        base, cfg, path, "Which tender portals UK buyers use for construction work | Noticehawk",
        f"Where UK public construction, maintenance and cleaning tenders are actually run: {share}% on "
        f"{', '.join(x['name'] for x in named[:3])}. Counts and buyers for every portal, updated daily.", body, head))
    return [path]


# ---- Subcontract work board: a page for each live post, and the posts shown wherever they are relevant ----
WORK_BANDS = {"under_10k": "Under £10,000", "10k_50k": "£10,000 to £50,000", "50k_250k": "£50,000 to £250,000",
              "250k_1m": "£250,000 to £1 million", "over_1m": "Over £1 million"}


def work_posts(stats: dict) -> list[dict]:
    need = ("id", "title", "company", "region", "category", "apply_by", "description", "how_to_apply")
    return [p for p in stats.get("posted") or [] if all(p.get(k) for k in need)]


def work_path(p: dict) -> str:
    """Same rule as work.js, so the live board links to the same page."""
    name = re.sub(r"[^a-z0-9]+", "-", p["title"].lower()).strip("-")[:70].strip("-") or "work"
    return f"/subcontract-work/{name}-{str(p['id'])[:8]}/"


def _work_where(p: dict) -> str:
    return f"{p['town']}, {p['region']}" if p.get("town") else p["region"]


def work_cards(b, posts: list[dict], full: bool = False) -> str:
    out = []
    for p in posts:
        bits = [_work_where(p), b.CATEGORY_LABELS.get(p["category"]), WORK_BANDS.get(p.get("value_band") or ""), "prices by " + _day(p["apply_by"])]
        first = p["description"].split("\n")[0].strip()
        out.append('<div class="mail-item work-item"><div>'
                   f'<a href="{work_path(p)}"><strong>{html.escape(p["title"])}</strong></a>'
                   f'<p>{html.escape(p["company"])}</p><p>{html.escape(" | ".join(x for x in bits if x))}</p>'
                   + (f'<p class="why">{html.escape(first[:220] + ("…" if len(first) > 220 else ""))}</p>' if full else '')
                   + '</div></div>')
    return "".join(out)


def work_block(b, stats: dict, region: str | None = None, heading: str = "h2") -> str:
    """Live board posts for a region (or everywhere), for the home page and the tender lists. Empty when there are none."""
    posts = [p for p in work_posts(stats) if not region or p["region"] == region][:3]
    if not posts:
        return ""
    title = f"Subcontract work posted in {region}" if region else "On the board now"
    return (f'<{heading} class="sub">{html.escape(title)}</{heading}><div class="mail">{work_cards(b, posts)}</div>'
            '<p class="fine">Posted by the contractor named, who wants prices. Free to read and to reply. '
            '<a href="/subcontract-work/">See the board</a> or <a href="/post-work/">post work free</a>.</p>')


def write_work(b, base: str, cfg: dict, out: Path, stats: dict, pages: list[dict], start: str) -> list[str]:
    paths = []
    by_place = {(p["category"], p["region"]): p for p in pages if not p.get("place")}
    for p in work_posts(stats):
        path, label, where = work_path(p), b.CATEGORY_LABELS.get(p["category"], "Construction"), _work_where(p)
        how = p["how_to_apply"]
        if how.startswith("https://"):
            reply = f'<a class="btn dark" href="{html.escape(how, quote=True)}" rel="noopener nofollow">Reply on the contractor\'s site</a>'
        else:
            from urllib.parse import quote
            reply = (f'<a class="btn dark" href="mailto:{html.escape(how, quote=True)}?subject={quote(p["title"] + " (seen on Noticehawk)")}">'
                     f'Email {html.escape(how)}</a>')
        facts = [("Posted by", html.escape(p["company"]) + (f' (company no. {html.escape(p["company_number"])})' if p.get("company_number") else "")),
                 ("Where", html.escape(where)), ("Type of work", html.escape(label)),
                 ("Rough value", WORK_BANDS.get(p.get("value_band") or "", "")), ("Prices wanted by", _day(p["apply_by"])),
                 ("Posted", _day(p["posted"]) if p.get("posted") else "")]
        more = [("All subcontract work on the board", "/subcontract-work/")]
        listing = by_place.get((None, p["region"]))
        if listing:
            more.append((f"Open public tenders in {p['region']}", listing["path"]))
        both = by_place.get((p["category"], p["region"]))
        if both:
            more.append((f"{label} tenders in {p['region']}", both["path"]))
        more.append(("Post your own work free", "/post-work/"))
        crumbs = [("Home", "/"), ("Subcontract work", "/subcontract-work/"), (p["title"], path)]
        body = (b.HEADER + '<main id="main" class="doc wide">' + content.trail(crumbs[:-1]) + f'<h1>{html.escape(p["title"])}</h1>'
                + f'<p class="lede dark">{html.escape(p["company"])} wants prices for this work in {html.escape(where)} by {_day(p["apply_by"])}. '
                  'Reply to them directly; Noticehawk takes no fee and no commission.</p>'
                + '<dl class="facts-list">' + "".join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in facts if v) + '</dl>'
                + '<h2 class="sub">What the contractor says</h2>'
                + "".join(f'<p>{html.escape(para.strip())}</p>' for para in p["description"].split("\n") if para.strip())
                + f'<p>{reply}</p>' + b.price_box("quote")
                + '<p class="fine">This post was written by the contractor named. We review each post, but we do not vet the contractor or the terms. '
                  'Make your own checks before you price or start work.</p>'
                + (f'<h2 class="sub">Get public tenders in {html.escape(p["region"])} by email</h2>'
                   + b.quick_signup(cfg, listing, f"construction tenders in {p['region']}") if listing else '')
                + b.bid_box(cfg, None, "Bidding for public tenders too?")
                + '<h2 class="sub">Related</h2><ul>' + "".join(f'<li><a href="{u}">{html.escape(t)}</a></li>' for t, u in more) + '</ul>'
                + '<section class="start listing-start" id="start"><div class="wrap">' + start + '</div></section></main>')
        desc = (f"Subcontract work in {where}: {p['title']}. Posted by {p['company']}, who wants prices by {_day(p['apply_by'])}. "
                "Free to read and to reply; no fee or commission.")
        d = out / path.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        head = content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, crumbs)})
        (d / "index.html").write_text(b.page(base, cfg, path, f"{p['title'][:80]} | Subcontract work | Noticehawk", desc[:300], body, head))
        paths.append(path)
    return paths


def write_ai(b, base: str, cfg: dict, out: Path) -> list[str]:
    """Explains the free MCP connector that lets an AI assistant search the open tenders."""
    url = cfg.get("mcp_url") or ""
    if not url:
        return []
    body = (b.HEADER + '<main id="main" class="doc"><h1>Search tenders from your AI assistant</h1>'
            '<p class="lede dark">Add Noticehawk to Claude, ChatGPT or any assistant that supports connectors, then ask it for open tenders in plain English. Free, no account, no sign-up.</p>'
            '<h2>Connect it</h2><ol>'
            '<li>Open your assistant\'s settings and find <strong>Connectors</strong> (or Integrations), then choose to add a custom connector.</li>'
            f'<li>Paste this address: <code>{html.escape(url)}</code></li>'
            '<li>Name it Noticehawk and save. No sign-in is asked for.</li></ol>'
            '<h2>Ask it things like</h2><ul>'
            '<li>Roofing tenders in Yorkshire closing in the next month under £200,000</li>'
            '<li>Cleaning contracts from councils in the North West that suit smaller firms</li>'
            '<li>What is Noticehawk and how do I get these scored by email?</li></ul>'
            '<h2>What it can and cannot do</h2><ul>'
            '<li><strong>It searches the open tenders on this site</strong>, from Find a Tender, Contracts Finder and Public Contracts Scotland, and links to the official notice.</li>'
            '<li><strong>It reads only.</strong> It has no access to accounts, and it cannot send or change anything.</li>'
            '<li><strong>Scores, personal matching and written help are not in the connector.</strong> For those, <a href="/#start">start free</a>, or try a <a href="/tender-check/">tender check</a>.</li>'
            '<li>Check the official notice before you bid. The assistant reads our list, and the notice is the authority.</li></ul></main>')
    d = out / "ai-assistants"
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(b.page(base, cfg, "/ai-assistants/", "Search UK tenders from Claude or ChatGPT | Noticehawk",
        "Add the free Noticehawk connector to your AI assistant and search open UK construction, maintenance and cleaning tenders in plain English.", body))
    return ["/ai-assistants/"]
