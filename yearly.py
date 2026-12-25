"""The annual review: one calendar year of public construction, maintenance and cleaning awards at a fixed address.

Unlike the rolling twelve-month report, this page keeps its year, so it can be quoted and linked to. Until the year has
closed, and for a few weeks after while late notices are published, the figures still move and the page says so.
"""
from __future__ import annotations

import html
from datetime import date
from pathlib import Path

import content
import extras

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MIN_NOTICES = 3000


def path_for(year: int) -> str:
    return f"/reports/public-construction-contracts-{year}/"


def valid(stats: dict) -> dict | None:
    y = stats.get("year") or {}
    ok = (int(y.get("notices") or 0) >= MIN_NOTICES and y.get("median") and y.get("year") and y.get("to")
          and len(y.get("by_month") or []) >= 6 and len(y.get("by_category") or []) >= 4 and len(y.get("by_region") or []) >= 6)
    return y if ok else None


def write(b, base: str, cfg: dict, out: Path, stats: dict, updated_text: str, start: str) -> list[str]:
    y = valid(stats)
    if not y:
        return []
    year, to = int(y["year"]), date.fromisoformat(str(y["to"])[:10])
    closed = to >= date(year, 12, 31)
    n = lambda k: f"{int(y[k]):,}"
    pct = lambda k: f"{int(y[k])}%"
    path = path_for(year)
    crumbs = [("Home", "/"), (f"Public construction contracts in {year}", path)]
    months = {int(m["month"]): int(m["n"]) for m in y["by_month"]}
    full = {m: v for m, v in months.items() if closed or m < to.month}        # the month in progress is not compared
    busiest = max(full, key=full.get) if full else None
    cats = [c for c in y["by_category"] if c["category"] in b.CATEGORY_LABELS]
    top_cat, top_region = (cats[0] if cats else None), y["by_region"][0]
    specs = [s for s in y.get("specialisms") or [] if s["slug"] in extras.SPECIALISM_PAGES][:12]
    peak = max(months.values())
    month_rows = [[MONTHS[m - 1] + (" (so far)" if not closed and m == to.month else ""), f"{v:,}",
                   f'<span style="display:inline-block;height:10px;width:{max(2, round(160 * v / peak))}px;background:var(--amber);border-radius:2px"></span>']
                  for m, v in sorted(months.items())]
    period = f"1 January to {to.day} {MONTHS[to.month - 1]} {year}" if not closed else f"the whole of {year}"
    summary = [
        f"UK public bodies published {n('notices')} award notices for construction, building maintenance and cleaning work in {year}"
        + ("" if closed else " so far") + f", from {n('buyers')} different buyers.",
        f"The typical contract was worth {b.money(y['median'])}. {pct('under_100k')} were under £100,000 and {pct('under_250k')} under £250,000; only {pct('over_1m')} were worth £1 million or more.",
        f"{n('firms')} different firms won a contract on their own, and {pct('one_win_firms')} of them won exactly one. {n('firms_5plus')} firms won five or more.",
    ]
    if top_cat:
        summary.append(f"{b.CATEGORY_LABELS[top_cat['category']]} was the most common type of work ({int(top_cat['n']):,} notices), and {top_region['region']} the busiest region ({int(top_region['n']):,}).")
    if busiest:
        summary.append(f"{MONTHS[busiest - 1]} was the busiest month, with {full[busiest]:,} notices.")
    body = (b.HEADER + '<main id="main" class="doc wide">' + content.trail(crumbs)
            + f'<h1>UK public construction contracts in {year}: the year in figures</h1>'
            + f'<p class="lede dark">{html.escape(summary[0])} Most were small, and most of the firms that won one won only one.</p>'
            + f'<p class="fine">Covers {period}, by the date each contract was awarded. Built on {html.escape(updated_text)}. '
            + ('Buyers often publish award notices some weeks after the award, so the last two months will rise, and this page is updated every day.' if not closed or to.year == year else
               'Late notices are still added as buyers publish them.') + '</p>'
            + '<div class="facts">'
            + f'<div><b>{n("notices")}</b><span>award notices</span></div>'
            + f'<div><b>{b.money(y["median"])}</b><span>typical contract value</span></div>'
            + f'<div><b>{pct("under_250k")}</b><span>under £250,000</span></div>'
            + f'<div><b>{n("firms")}</b><span>firms won on their own</span></div></div>'
            + '<h2>The year in five lines</h2><ul>' + "".join(f"<li>{html.escape(s)}</li>" for s in summary) + '</ul>'
            + '<h2>How big the contracts were</h2>'
            + f'<p>Across {n("valued")} awards with a usable value, worth {b.money(y["value"])} between them, the typical contract was {b.money(y["median"])}. '
            + f'{pct("under_100k")} were under £100,000 and {pct("under_250k")} under £250,000. Contracts of £1 million or more were {pct("over_1m")} of the total. '
            + 'The schemes that reach the news are a small part of what public bodies buy.</p>'
            + '<h2>Who won</h2>'
            + f'<p>{n("firms")} different firms were awarded at least one contract on their own. {pct("one_win_firms")} of them won exactly one in the year, and {n("firms_5plus")} won five or more. '
            + 'Public work is spread across thousands of firms, most of them winning occasionally. See <a href="/suppliers/">who wins public work</a> for each firm\'s contracts.</p>'
            + content.table(["Firms named on the most award notices", "Notices", "Value"],
                            [[extras.firm_cell(w["name"]), f'{int(w["n"]):,}', b.money(w["total"]) if (w.get("total") or 0) >= 1000 else ""] for w in y.get("top_winners") or []], nums=(1, 2))
            + '<p class="fine">Contracts awarded to one named firm; shared frameworks with a single ceiling value are left out. Design and engineering consultancies appear because their commissions are counted as construction work.</p>'
            + '<h2>Who bought</h2>'
            + content.table(["Buyers publishing the most award notices", "Notices"],
                            [[extras.buyer_cell(x["name"]), f'{int(x["n"]):,}'] for x in y.get("top_buyers") or []], nums=(1,))
            + '<h2>By type of work</h2>'
            + content.table(["Type of work", "Notices", "Typical value"],
                            [[f'<a href="{extras.list_path(b, c["category"])}">{html.escape(b.CATEGORY_LABELS[c["category"]])}</a>', f'{int(c["n"]):,}',
                              b.money(c["median"]) if c.get("median") else ""] for c in cats], nums=(1, 2))
            + (('<h2>By specialism</h2><p>Counted from the words in each contract title, so a contract can appear under more than one.</p>'
                + content.table(["Specialism", "Notices"],
                                [[f'<a href="/contracts/{s["slug"]}/">{html.escape(s["label"])}</a>', f'{int(s["n"]):,}'] for s in specs], nums=(1,))) if len(specs) >= 5 else '')
            + '<h2>By region</h2>'
            + content.table(["Region", "Notices", "Typical value"],
                            [[html.escape(r["region"]), f'{int(r["n"]):,}', b.money(r["median"]) if r.get("median") else ""] for r in y["by_region"]], nums=(1, 2))
            + '<p class="fine">Typical values for Scotland and Northern Ireland run high because most of what we hold for them is the larger contracts. Their smaller contracts are published on their own national portals, and our history of awards from those portals is far less complete than for England and Wales.</p>'
            + '<h2>Month by month</h2>' + content.table(["Month", "Notices", ""], month_rows, nums=(1,))
            + '<h2>How these figures are worked out</h2><ul>'
              '<li>The source is award notices published on Find a Tender and Contracts Finder, with a small number from Public Contracts Scotland, for work we classify as construction, building maintenance or cleaning.</li>'
              '<li>A notice is counted once in the total, however many lots or firms it names. One whose lots fall under two types of work, or were awarded in two months, appears under each, so those tables add up to slightly more than the total.</li>'
              '<li>Values use awards between £1,000 and £50 million and leave out framework ceilings. "Typical" means the median: half were worth more, half less.</li>'
              '<li>Public bodies do not have to publish every small contract, so the smallest work is under-counted.</li></ul>'
            + f'<h2>Using these figures</h2><p>You are welcome to quote them. Please credit Noticehawk and link to this page: {html.escape(cfg["site_url"])}{path}. '
              'For a breakdown by region or trade, write to hello@noticehawk.co.uk. For the latest twelve months instead of the calendar year, see '
              '<a href="/reports/who-wins-public-construction-work/">who wins public construction work</a>.</p></main>' + start)
    d = out / path.strip("/")
    d.mkdir(parents=True, exist_ok=True)
    head = content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, crumbs)}) + content.ld_script({
        "@context": "https://schema.org", "@type": "Article", "headline": f"UK public construction contracts in {year}: the year in figures",
        "dateModified": date.today().isoformat(), "author": {"@type": "Organization", "name": "Noticehawk"},
        "publisher": {"@type": "Organization", "name": "Noticehawk"}})
    (d / "index.html").write_text(b.page(
        base, cfg, path, f"UK public construction contracts in {year}: the figures | Noticehawk",
        f"{n('notices')} UK public construction, maintenance and cleaning contract awards in {year}: typical value {b.money(y['median'])}, {pct('under_250k')} under £250,000, "
        f"{n('firms')} winning firms. By trade, region, buyer and month.", body, head))
    return [path]
