"""Pages added in December 2026 after comparing the site with other tender services: contracts coming up for
renewal, free tools (tender search, bid or no bid, tender readiness check) and the homepage "what's open for my
trade" finder. All figures come from the same daily feed as the rest of the site."""
from __future__ import annotations

import html
import json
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
                    + [b.money(r.get("value")), ends, html.escape(content.friendly(r["holder"])) if r.get("holder") else "More than one firm"])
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
        'The free plan sends three open tenders every Monday.</span></div><a class="btn" href="/#start">Start free</a></div>')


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
            open_link = f'/tenders/{b.category_slug(c)}/{b.slug(reg)}/'
            put(rpath, f"{label} contracts ending soon {where}",
                f"{n:,} public-sector {label.lower()} contracts {where} end in the next 18 months. The buyer, value, end date and current contractor for each.",
                b.HEADER + '<main id="main" class="doc wide">' + content.trail(crumbs_r)
                + f'<h1>{html.escape(label)} contracts ending soon {html.escape(where)}</h1>'
                f'<p class="lede dark">{n:,} public-sector {html.escape(label.lower())} contracts {html.escape(where)} worth £10,000 or more end in the next 18 months'
                + (f', and the {len(shown)} ending soonest are below' if n > len(shown) else '') + f'. Counted on {updated_text}.</p>'
                + _renewal_table(b, shown, False)
                + f'<p><a href="{open_link}">{html.escape(label)} tenders open now {html.escape(where)}</a></p>'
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
        d = out / path.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(b.page(base, cfg, path, f"{title} | Noticehawk", desc, body))
        paths.append(path)

    tools = [("/tools/tender-search/", "Free tender search", "Search every open construction, maintenance and cleaning tender by word, buyer or place. No sign-up."),
             ("/tools/bid-or-no-bid/", "Bid or no bid calculator", "Ten yes or no questions that tell you whether a tender is worth your time."),
             ("/tools/tender-readiness-check/", "Tender readiness check", "Tick off the documents public buyers ask for and see what you still need."),
             ("/renewals/", "Contracts coming up for renewal", "Public contracts ending in the next 18 months, with who holds each one.")]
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
                     "d": r.get("days"), "u": r["url"]})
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
        '<div class="cta-box"><div><strong>Have the right ones sent to you.</strong><span>Three matching tenders every Monday, free.</span></div>'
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
