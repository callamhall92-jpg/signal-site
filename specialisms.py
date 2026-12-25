"""Pages for specialist kinds of work: /contracts/<specialism>/ and /contracts/<specialism>/<region>/.

People search for "<kind of work> contracts <place>" ("painting contracts north west", "asbestos removal tenders").
The eleven types of work on /tenders/ are too broad for that, so these pages cut three years of published award notices
by specialism: what is open now, what was awarded, who buys most, who wins most and what a typical contract is worth.
The figures come ready-made in stats["specialisms"]; the open tenders are picked out here with the same patterns.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import content
import extras
import yearly

# How each specialism reads in the middle of a sentence ("1,240 lift contracts"). Others use the label in lower case.
PHRASE = {
    "heating-and-boilers": "heating and boiler", "windows-and-doors": "window and door", "surfacing-and-roads": "surfacing and road works",
    "lifts": "lift", "kitchens-and-bathrooms": "kitchen and bathroom", "void-properties": "void property",
    "adaptations": "disabled adaptation", "solar-and-renewables": "solar and renewable energy",
    "door-entry-and-cctv": "door entry, CCTV and alarm", "playgrounds": "playground", "water-hygiene": "legionella and water hygiene",
    "electric-vehicle-charging": "electric vehicle charge point", "car-parks": "car park", "bridges-and-structures": "bridge and structure",
    "modular-buildings": "modular and temporary building", "schools": "school building", "hospitals-and-health": "hospital and health building",
    "leisure-centres": "leisure centre and pool", "churches-and-heritage": "heritage and listed building", "gutters-and-rainwater": "gutter and rainwater",
}
BUILDINGS = ("schools", "hospitals-and-health", "leisure-centres", "churches-and-heritage", "car-parks", "void-properties")
MIN_UK, MIN_REGION = 15, 10


def phrase(s: dict) -> str:
    return PHRASE.get(s["slug"], s["label"].lower())


def _rx(pattern: str | None):
    """The database's patterns use \\y for a word boundary; Python calls it \\b."""
    return re.compile(pattern.replace(r"\y", r"\b")) if pattern else None


def valid(stats: dict) -> list[dict]:
    out = [s for s in stats.get("specialisms") or []
           if s.get("slug") and s.get("label") and s.get("rx") and int((s.get("uk") or {}).get("n") or 0) >= MIN_UK]
    return out if len(out) >= 5 else []


def matcher(s: dict):
    yes, no = _rx(s["rx"]), _rx(s.get("not_rx"))
    return lambda title: bool(yes.search(title.lower())) and not (no and no.search(title.lower()))


def for_title(stats: dict, title: str, limit: int = 2) -> list[tuple[str, str]]:
    """(label, path) of the specialism pages a tender title belongs to: used to link tender pages to them."""
    hits = []
    for s in valid(stats):
        if matcher(s)(title or ""):
            hits.append((s["label"], f"/contracts/{s['slug']}/"))
    return hits[:limit]


def _title(*options: str) -> str:
    return next((o for o in options if len(o) <= 60), options[-1])


def _pct(a, b) -> int:
    return round(100 * int(a or 0) / int(b)) if int(b or 0) else 0


def write(b, base: str, cfg: dict, out: Path, stats: dict, updated_text: str) -> list[str]:
    specs = valid(stats)
    if not specs:
        return []
    paths: list[str] = []
    open_all = [t for t in extras.valid_tenders(b, stats) if t.get("open") is not False]
    region_list = lambda region: f"/tenders/{b.slug(region)}/"

    def put(path: str, title: str, desc: str, body: str, crumbs: list, faq: list | None = None) -> None:
        d = out / path.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        head = content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, crumbs)})
        if faq:
            head += content.ld_script({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
        (d / "index.html").write_text(b.page(base, cfg, path, f"{title} | Noticehawk", desc[:300], body, head))
        paths.append(path)

    def open_table(rows: list[dict], show_region: bool) -> str:
        head = ["Tender", "Buyer"] + (["Region"] if show_region else []) + ["Value", "Closes"]
        return content.table(head, [
            [f'<a href="{extras.tender_path(b, t)}">{html.escape(b.tidy_title(t["title"]))}</a>', extras.buyer_cell(t["buyer"])]
            + ([html.escape(t.get("region") or "")] if show_region else [])
            + [b.money(t.get("value")) if t.get("value") else "", extras._day(t["deadline"])]
            for t in rows], nums=(3 if show_region else 2,))

    def award_table(rows: list[dict], show_region: bool) -> str:
        rows = [r for r in rows if str(r.get("url", "")).startswith("https://")]
        head = ["Contract", "Buyer", "Won by"] + (["Region"] if show_region else []) + ["Value", "Awarded"]
        return content.table(head, [
            [f'<a href="{html.escape(r["url"], quote=True)}" rel="noopener">{html.escape(b.tidy_title(r["title"]))}</a>',
             extras.buyer_cell(r["buyer"]), extras.firm_cell(r["supplier"]) if r.get("supplier") else (f'{int(r["firms"])} firms' if int(r.get("firms") or 0) > 1 else "Not named")]
            + ([html.escape(r.get("region") or "")] if show_region else [])
            + [b.money(r.get("value")) if r.get("value") else "", extras._ends(r["awarded"])]
            for r in rows], nums=(4 if show_region else 3,))

    def facts(a: dict, where: str) -> str:
        median = b.money(a.get("median")) if a.get("median") else ""
        return ('<div class="facts">'
                + f'<div><b>{int(a["n"]):,}</b><span>contracts awarded {where}in three years</span></div>'
                + (f'<div><b>{median}</b><span>typical contract (the middle value)</span></div>' if median else '')
                + f'<div><b>{int(a.get("buyer_count") or 0):,}</b><span>public buyers</span></div>'
                + (f'<div><b>{int(a["ending"]):,}</b><span>end in the next 18 months</span></div>' if int(a.get("ending") or 0) else '')
                + '</div>')

    def people(a: dict) -> str:
        buyers, winners = a.get("buyers") or [], a.get("winners") or []
        return ((('<h2 class="sub">Who buys most</h2><ul>' + "".join(
                    f'<li>{extras.buyer_cell(x["name"])}: {x["n"]} {"contract" if x["n"] == 1 else "contracts"}</li>' for x in buyers) + '</ul>') if buyers else '')
                + (('<h2 class="sub">Who wins most</h2><ul>' + "".join(
                    f'<li>{extras.firm_cell(x["name"])}: {x["n"]} contracts' + (f', {b.money(x["total"])}' if (x.get("total") or 0) >= 1000 else '') + '</li>'
                    for x in winners) + '</ul><p class="fine">Counts the notices that name each firm as a winner. Frameworks that give one ceiling value for several firms are left out.</p>') if winners else ''))

    hub = [("Home", "/"), ("Contracts by specialism", "/contracts/")]
    counts: dict[str, int] = {}
    for s in specs:
        slug, label, ph, uk = s["slug"], s["label"], phrase(s), s["uk"]
        hit = matcher(s)
        live = sorted([t for t in open_all if hit(t["title"])], key=lambda t: t["deadline"])
        counts[slug] = len(live)
        regions = {r: a for r, a in (s.get("regions") or {}).items() if r in b.REGIONS and int(a.get("n") or 0) >= MIN_REGION}
        path = f"/contracts/{slug}/"
        crumbs = hub + [(label, path)]
        median = b.money(uk.get("median")) if uk.get("median") else ""
        small = _pct(uk.get("under_100k"), uk.get("valued"))
        top_buyers = [content.friendly(x["name"]) for x in (uk.get("buyers") or [])[:3]]
        faq = [(f"How much are {ph} contracts worth?",
                (f"The typical public-sector {ph} contract awarded in the last three years was worth {median}"
                 + (f", and {small}% of those with a published value were under £100,000" if small else "") + ". "
                 if median else "Values vary widely, and not every award notice gives one. ")
                + f"That is from {int(uk['n']):,} award notices published on Find a Tender and Contracts Finder."),
               (f"Who buys {ph} work in the public sector?",
                f"{int(uk.get('buyer_count') or 0):,} public bodies awarded at least one contract in the last three years"
                + (f". The most frequent were {', '.join(top_buyers[:-1])} and {top_buyers[-1]}" if len(top_buyers) == 3 else "")
                + ". Councils, housing associations, schools, NHS trusts and government departments all buy this work."),
               (f"How do I find {ph} tenders?",
                "Public bodies must advertise contracts above set values on Find a Tender, Contracts Finder, Public Contracts Scotland, "
                "Sell2Wales or eTendersNI. This page lists the ones open today. Noticehawk checks those sources daily and emails the "
                "tenders that match your region and type of work, free, every Monday."),
               (f"Do {ph} contracts come up again?",
                (f"Yes. {int(uk['ending']):,} of the contracts counted here end in the next 18 months, and most will be put out to tender again. "
                 if int(uk.get("ending") or 0) else "Most term contracts are put out to tender again when they end. ")
                + "See the contracts coming up for renewal for the current holder and end date of each.")]
        chips = "".join(f'<li><a href="{path}{b.slug(r)}/">{html.escape(r)}<span>{int(a["n"]):,}</span></a></li>'
                        for r, a in sorted(regions.items(), key=lambda kv: -int(kv[1]["n"])))
        body = (b.HEADER + '<main id="main" class="doc wide">' + content.trail(crumbs)
                + f'<h1>{html.escape(label)} tenders and contracts</h1>'
                + f'<p class="lede dark">UK public bodies awarded {int(uk["n"]):,} {html.escape(ph)} contracts in the last three years'
                + (f', worth {b.money(uk["total"])} in total' if (uk.get("total") or 0) >= 1000 else '') + '. '
                + (f'The typical contract was {median}. ' if median else '')
                + (f'{len(live)} {"is" if len(live) == 1 else "are"} open for bids today. ' if live else '')
                + f'Counted on {html.escape(updated_text)} from published award notices.</p>'
                + facts(uk, "")
                + f'<h2 class="sub" id="open">Open {html.escape(ph)} tenders</h2>'
                + (open_table(live[:20], True) + (f'<p class="fine">Showing the 20 that close soonest of {len(live)}.</p>' if len(live) > 20 else '')
                   if live else
                   f'<p>None open today. They come up often: {int(uk.get("last_year") or 0):,} were awarded in the last 12 months. '
                   '<a href="#start">Get them by email</a> as soon as they are published, or <a href="/tenders/">browse every open tender</a>.</p>')
                + f'<h2 class="sub">Recently awarded</h2>' + award_table(uk.get("recent") or [], True)
                + people(uk)
                + (f'<h2 class="sub">{html.escape(label)} contracts by region</h2><ul class="chips links">{chips}</ul>' if chips else '')
                + '<h2 class="sub">Common questions</h2><div class="faq">'
                + "".join(f'<div><h3>{html.escape(q)}</h3><p>{html.escape(a)}</p></div>' for q, a in faq) + '</div>'
                + '<p>See also <a href="/renewals/">contracts coming up for renewal</a>, <a href="/suppliers/">who wins public work</a> '
                  'and the <a href="/guides/tender-paperwork-checklist/">paperwork buyers ask for</a>.</p>'
                + '<p class="fine">A contract is counted here when its title names this kind of work, so mixed contracts that do not mention it are missed. '
                  'Contains public sector information licensed under the Open Government Licence v3.0.</p></main>')
        put(path, _title(f"{label} tenders and contracts: who buys, who wins", f"{label} tenders and contracts in the UK", f"{label} tenders and contracts"),
            f"{int(uk['n']):,} UK public-sector {ph} contracts awarded in three years"
            + (f", typically {median}" if median else "") + f". See the tenders open now, recent awards, the biggest buyers and the firms that win most.",
            body, crumbs, faq)

        for region, a in regions.items():
            rpath = f"{path}{b.slug(region)}/"
            where = content.in_region(region)
            rlive = [t for t in live if t.get("region") == region]
            rmedian = b.money(a.get("median")) if a.get("median") else ""
            rcrumbs = crumbs + [(region, rpath)]
            others = "".join(f'<li><a href="{path}{b.slug(r)}/">{html.escape(r)}<span>{int(x["n"]):,}</span></a></li>'
                             for r, x in sorted(regions.items(), key=lambda kv: -int(kv[1]["n"])) if r != region)
            rbody = (b.HEADER + '<main id="main" class="doc wide">' + content.trail(rcrumbs)
                     + f'<h1>{html.escape(label)} contracts {html.escape(where)}</h1>'
                     + f'<p class="lede dark">Public bodies {html.escape(where)} awarded {int(a["n"]):,} {html.escape(ph)} contracts in the last three years'
                     + (f', worth {b.money(a["total"])} in total' if (a.get("total") or 0) >= 1000 else '') + '. '
                     + (f'The typical contract was {rmedian}. ' if rmedian else '')
                     + (f'{len(rlive)} {"is" if len(rlive) == 1 else "are"} open for bids today. ' if rlive else '')
                     + f'Counted on {html.escape(updated_text)} from published award notices.</p>'
                     + facts(a, "here ")
                     + f'<h2 class="sub" id="open">Open {html.escape(ph)} tenders {html.escape(where)}</h2>'
                     + (open_table(rlive[:20], False) if rlive else
                        f'<p>None open {html.escape(where)} today'
                        + (f', but <a href="{path}#open">{len(live)} elsewhere in the UK</a>' if live else '')
                        + f'. {int(a.get("last_year") or 0):,} were awarded here in the last 12 months. <a href="#start">Get them by email</a> as soon as they are published, '
                          f'or see <a href="{region_list(region)}">every open tender {html.escape(where)}</a>.</p>')
                     + '<h2 class="sub">Recently awarded</h2>' + award_table(a.get("recent") or [], False)
                     + people(a)
                     + f'<h2 class="sub">Other regions</h2><ul class="chips links"><li><a href="{path}">All of the UK<span>{int(uk["n"]):,}</span></a></li>{others}</ul>'
                     + f'<p>See also <a href="{region_list(region)}">all open tenders {html.escape(where)}</a> and <a href="/renewals/">contracts coming up for renewal</a>.</p>'
                     + '<p class="fine">A contract is counted here when its title names this kind of work and the notice places it in this region. '
                       'Contains public sector information licensed under the Open Government Licence v3.0.</p></main>')
            put(rpath, _title(f"{label} contracts {where}: tenders and winners", f"{label} contracts {where}", f"{label} contracts: {region}"),
                f"{int(a['n']):,} public-sector {ph} contracts awarded {where} in three years"
                + (f", typically {rmedian}" if rmedian else "") + ". See the tenders open now, recent awards, the biggest buyers and the firms that win most.",
                rbody, rcrumbs)

    def group(title: str, rows: list[dict]) -> str:
        return (f'<h2 class="sub">{title}</h2><ul class="chips links">' + "".join(
            f'<li><a href="/contracts/{s["slug"]}/">{html.escape(s["label"])}<span>{int(s["uk"]["n"]):,}</span></a></li>' for s in rows) + '</ul>')

    trades = [s for s in specs if s["slug"] not in BUILDINGS]
    buildings = [s for s in specs if s["slug"] in BUILDINGS]
    total_open = sum(1 for n in counts.values() if n)
    put("/contracts/", "Public contracts by specialism: who buys, who wins",
        f"UK public-sector contracts for {len(specs)} specialist kinds of building work, from painting and asbestos to schools and lifts: open tenders, recent awards, the biggest buyers and the firms that win.",
        b.HEADER + '<main id="main" class="doc wide">' + content.trail(hub)
        + '<h1>Public contracts by specialism</h1>'
        + f'<p class="lede dark">Pick your specialism to see the tenders open now, what was awarded in the last three years, who buys most, who wins most '
          f'and what a typical contract is worth. {len(specs)} kinds of work, counted on {html.escape(updated_text)} from published award notices. '
          'The number beside each is contracts awarded in three years.</p>'
        + group("By trade", trades) + (group("By type of building", buildings) if buildings else '')
        + '<p>Looking for broader lists? <a href="/tenders/">Browse every open tender</a> by type of work, region and county.</p>'
        + (f'<p>For the whole market in one place, see <a href="{yearly.path_for(int(stats["year"]["year"]))}">UK public construction contracts in {int(stats["year"]["year"])}: the year in figures</a>.</p>' if yearly.valid(stats) else '')
        + '<p class="fine">Contains public sector information licensed under the Open Government Licence v3.0.</p></main>', hub)
    return paths


def hub_links(stats: dict) -> str:
    """A row of links for the tenders hub."""
    specs = valid(stats)
    if not specs:
        return ""
    return ('<h2 class="sub">By specialism</h2><ul class="chips links">' + "".join(
        f'<li><a href="/contracts/{s["slug"]}/">{html.escape(s["label"])}</a></li>' for s in specs)
        + '</ul><p class="fine"><a href="/contracts/">All specialisms</a>: open tenders, recent awards, the biggest buyers and the firms that win.</p>')
