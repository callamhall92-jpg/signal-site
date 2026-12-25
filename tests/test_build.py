import json
from pathlib import Path

import build

ROOT = Path(__file__).parent.parent
STATS = json.loads((ROOT / "tests" / "sample_stats.json").read_text())
CFG = json.loads((ROOT / "config.json").read_text())


def test_money():
    assert build.money(180000) == "£180k"
    assert build.money(1200000) == "£1.2m"
    assert build.money(1234567890) == "£1.2bn"
    assert build.money(950) == "£950"
    assert build.money(None) == "Not stated"


def test_build_writes_every_page(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    out = tmp_path / "dist"
    for f in ("index.html", "privacy/index.html", "terms/index.html", "welcome/index.html", "404.html",
              "robots.txt", "sitemap.xml", "llms.txt", "site.css", "favicon.svg"):
        assert (out / f).exists(), f
    home = (out / "index.html").read_text()
    assert "486" in home and "£1.2bn" in home and "141" in home
    assert "12 November 2026" in home
    assert "London<span>71</span>" in home and "Repairs and maintenance<span>145</span>" in home
    assert "$" not in home.replace("£", "")          # no unfilled placeholders
    assert "application/ld+json" in home and "FAQPage" in home
    assert 'rel="canonical" href="https://noticehawk.co.uk/"' in home


def test_untrusted_text_is_escaped_and_bad_links_dropped(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    home = (tmp_path / "dist" / "index.html").read_text()
    assert "Roof &lt;b&gt;survey&lt;/b&gt;" in home and "<b>survey</b>" not in home
    assert "A &amp; B Trust" in home
    assert "javascript:" not in home and "Bad link" not in home
    assert "1 day<" in home


def test_signups_closed_shows_no_form(tmp_path):
    build.build(STATS, dict(CFG, signup_open=False), tmp_path / "dist")
    home = (tmp_path / "dist" / "index.html").read_text()
    assert "<form" not in home and "<input" not in home
    assert "mailto:hello@noticehawk.co.uk" in home


def test_robots_and_llms(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    robots = (tmp_path / "dist" / "robots.txt").read_text()
    assert "OAI-SearchBot" in robots and "Sitemap: https://noticehawk.co.uk/sitemap.xml" in robots
    assert "Basic £29 a month" in (tmp_path / "dist" / "llms.txt").read_text()


def test_signups_open_shows_the_form(tmp_path):
    build.build(STATS, dict(CFG, signup_open=True), tmp_path / "dist")
    home = (tmp_path / "dist" / "index.html").read_text()
    assert '<form class="card" id="signup"' in home and "functions/v1/lead-form" in home
    assert home.count("<option>") == 12 and 'value="roofing"' in home
    assert 'name="website"' in home and "/signup.js" in home
    assert "open shortly" not in home and "No card needed." in home
    assert (tmp_path / "dist" / "signup.js").exists()


def test_confirmed_page(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    page = (tmp_path / "dist" / "confirmed" / "index.html").read_text()
    assert "You're confirmed." in page and "noindex" in page


def test_unsubscribe_page(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    page = (tmp_path / "dist" / "unsubscribe" / "index.html").read_text()
    assert "Unsubscribe me" in page and "functions/v1/unsubscribe" in page and 'method:"POST"' in page


def test_listing_pages(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    out = tmp_path / "dist"
    for path in ("tenders/index.html", "tenders/roofing/index.html", "tenders/south-east/index.html",
                 "tenders/roofing/south-east/index.html", "tenders/roofing/scotland/index.html",
                 "tenders/refurbishment/east-of-england/index.html"):
        assert (out / path).exists(), path
    empty = (out / "tenders" / "roofing" / "london" / "index.html").read_text()   # no tender: a noindex placeholder, not a list
    assert 'content="noindex, follow"' in empty and "No open tenders here right now" in empty
    assert "/tenders/roofing/london/" not in (out / "sitemap.xml").read_text()
    page = (out / "tenders" / "roofing" / "index.html").read_text()
    assert "<h1>Roofing tenders in the UK</h1>" in page and "2 open public-sector tenders" in page
    assert "Roof repairs &amp; minor &lt;works&gt;" in page and "evil.example" not in page and "Bad link row" not in page
    assert page.index("Roof repairs") < page.index("Flat roof replacement")       # soonest deadline first
    assert "BreadcrumbList" in page and "ItemList" in page
    both = (out / "tenders" / "roofing" / "south-east" / "index.html").read_text()
    assert "<h1>Roofing tenders in the South East</h1>" in both and "/tenders/roofing/scotland/" in both
    assert "Roofing tenders in Scotland" in (out / "tenders" / "roofing" / "scotland" / "index.html").read_text()
    site = (out / "sitemap.xml").read_text()
    assert "/tenders/roofing/south-east/" in site and site.count("<url>") == 7 + 8 + 5 + 3 + 3 + (len(build.GUIDES) - 7) + len(build.ANSWERS) + 1 + 13 + 16 + 3 + 1 + 1 + 7 + 9 + 1 + 15  # 15: the glossary hub and 14 terms; the 1 before it: the annual review; 9: the templates hub and eight templates; 7: the specialisms hub, five specialisms and one region of one of them; the 1 before it: the portals page; 16: supplier pages with 8+ contracts and the list; the last 1: a subcontract board post; 13: four renewals pages, five tools pages, the website tender list, bid writing, the tender check and the AI assistants page; 23: the supplier pages; 3: two tender pages and the figures report; fixed pages, plus one for each guide added since the first seven
    assert 'id="work-form"' in (out / "post-work" / "index.html").read_text() and "/subcontract-work/" in site
    assert 'noindex' in (out / "post-work" / "manage" / "index.html").read_text()
    home = (out / "index.html").read_text()
    assert '<a href="/tenders/south-east/">South East<span>59</span></a>' in home


def test_preferences_page(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    page = (tmp_path / "dist" / "preferences" / "index.html").read_text()
    assert page.count('name="regions"') == 12 and page.count('name="trades"') == 11
    assert "functions/v1/preferences" in page and "noindex" in page and (tmp_path / "dist" / "preferences.js").exists()


def test_shortlist_page(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    page = (tmp_path / "dist" / "shortlist" / "index.html").read_text()
    assert "functions/v1/shortlist" in page and "noindex" in page and "Add the deadline to my calendar" in page
    assert (tmp_path / "dist" / "shortlist.js").exists()
    assert "Shortlist with deadline reminders" in (tmp_path / "dist" / "index.html").read_text()


def test_preferences_page_has_watchlists(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    page = (tmp_path / "dist" / "preferences" / "index.html").read_text()
    assert 'id="watch" hidden' in page and 'id="keywords"' in page and 'id="competitors"' in page
    assert "5 competitors" in (tmp_path / "dist" / "index.html").read_text()


def test_analytics_on_public_pages_only(tmp_path):
    import build
    cfg = {**json.loads((build.ROOT / "config.json").read_text()), "analytics_token": "abc123"}
    stats = json.loads((build.ROOT / "tests" / "sample_stats.json").read_text())
    build.build(stats, cfg, tmp_path)
    assert "cloudflareinsights.com/beacon.min.js" in (tmp_path / "index.html").read_text()
    assert "abc123" in (tmp_path / "privacy" / "index.html").read_text()
    for private in ("preferences", "shortlist", "unsubscribe", "welcome", "confirmed"):
        assert "cloudflareinsights" not in (tmp_path / private / "index.html").read_text(), private
    build.build(stats, {**cfg, "analytics_token": ""}, tmp_path)
    assert "cloudflareinsights" not in (tmp_path / "index.html").read_text()


def test_how_it_works_example_alert_and_weekly_digest(tmp_path):
    import build
    cfg = json.loads((build.ROOT / "config.json").read_text())
    stats = json.loads((build.ROOT / "tests" / "sample_stats.json").read_text())
    build.build(stats, cfg, tmp_path)
    how = (tmp_path / "how-it-works" / "index.html").read_text()
    assert "Contracts Finder" in how and "up to 30 points" in how and "does not write or submit bids" in how.replace("It does", "does")
    alert = (tmp_path / "example-alert" / "index.html").read_text()
    assert "Fit with your work 30/30" in alert and "Not stated in the notice: where the work is" in alert
    week = (tmp_path / "this-week" / "index.html").read_text()
    assert "Flat roof replacement, sports hall" in week and "javascript:" not in week and "Injected" not in week
    sitemap = (tmp_path / "sitemap.xml").read_text()
    assert all(f"/{p}/</loc>" in sitemap for p in ("this-week", "how-it-works", "example-alert"))
    build.build({**stats, "digest": [], "sample": []}, cfg, tmp_path)
    assert "being put together" in (tmp_path / "this-week" / "index.html").read_text()
    assert "being refreshed" in (tmp_path / "example-alert" / "index.html").read_text()


def test_homepage_menu_links_to_the_new_pages(tmp_path):
    import build
    cfg = json.loads((build.ROOT / "config.json").read_text())
    build.build(json.loads((build.ROOT / "tests" / "sample_stats.json").read_text()), cfg, tmp_path)
    home = (tmp_path / "index.html").read_text()
    assert all(f'href="/{p}/"' in home for p in ("this-week", "how-it-works", "example-alert"))


def test_sign_up_form_offers_the_plan_news_opt_out(tmp_path):
    import build
    cfg = {**json.loads((build.ROOT / "config.json").read_text()), "signup_open": True}
    build.build(json.loads((build.ROOT / "tests" / "sample_stats.json").read_text()), cfg, tmp_path)
    home = (tmp_path / "index.html").read_text()
    assert 'name="product_updates" type="checkbox">' in home and 'name="product_updates" type="checkbox" checked' not in home
    assert "product_updates: f.product_updates.checked" in (tmp_path / "signup.js").read_text()
    assert "up to two short emails" in (tmp_path / "privacy" / "index.html").read_text()


def test_preferences_page_offers_followed_buyers(tmp_path):
    import build
    cfg = json.loads((build.ROOT / "config.json").read_text())
    build.build(json.loads((build.ROOT / "tests" / "sample_stats.json").read_text()), cfg, tmp_path)
    assert 'id="buyers"' in (tmp_path / "preferences" / "index.html").read_text()
    assert 'body.buyers = lines("buyers")' in (tmp_path / "preferences.js").read_text()


def test_preferences_page_offers_contract_size(tmp_path):
    import build
    cfg = json.loads((build.ROOT / "config.json").read_text())
    build.build(json.loads((build.ROOT / "tests" / "sample_stats.json").read_text()), cfg, tmp_path)
    page = (tmp_path / "preferences" / "index.html").read_text()
    assert 'id="fit" hidden' in page and '<option value="250000">£250,000</option>' in page
    script = (tmp_path / "preferences.js").read_text()
    assert "body.max_value" in script and "fit_bad_range" in script


def test_login_and_account_pages(tmp_path):
    import build
    cfg = json.loads((build.ROOT / "config.json").read_text())
    build.build(json.loads((build.ROOT / "tests" / "sample_stats.json").read_text()), cfg, tmp_path)
    login = (tmp_path / "login" / "index.html").read_text()
    account = (tmp_path / "account" / "index.html").read_text()
    assert 'data-api="https://wboavagwignktkodqvwa.supabase.co/functions/v1/login"' in login and "noindex" in login
    assert 'id="f-region"' in account and "noindex" in account and "cloudflareinsights" not in account
    assert "/account/</loc>" not in (tmp_path / "sitemap.xml").read_text()
    assert 'href="/login/"' in (tmp_path / "index.html").read_text()
    assert (tmp_path / "account.js").exists() and (tmp_path / "login.js").exists()


def test_guides_are_built_and_listed(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    for slug in ("finding-public-sector-construction-tenders", "procurement-act-2023-construction",
                 "frameworks-and-call-offs", "tender-alert-services-compared"):
        page = (tmp_path / "dist" / "guides" / slug / "index.html").read_text()
        assert "$" not in page.split("<main", 1)[1].split("</main>", 1)[0].replace("£", "")
        assert f"/guides/{slug}/" in (tmp_path / "dist" / "sitemap.xml").read_text()
    assert "/guides/" in (tmp_path / "dist" / "index.html").read_text()


def test_signup_form_carries_weekly_rates(tmp_path):
    cfg = dict(CFG, signup_open=True)
    build.build(dict(STATS, rates=[{"region": "South East", "category": "roofing", "per_week": 0.5}]), cfg, tmp_path / "dist")
    page = (tmp_path / "dist" / "index.html").read_text()
    assert 'data-rates="{&quot;South East|roofing&quot;: 0.5}"' in page and 'id="s-rate"' in page


def test_feedback_page(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    page = (tmp_path / "dist" / "feedback" / "index.html").read_text()
    assert 'data-reason="wrong_area"' in page and "noindex" in page and "/feedback.js" in page
    assert 'data-feedback="https://' in (tmp_path / "dist" / "account" / "index.html").read_text()


def test_plan_buttons_go_to_stripe_only_when_open(tmp_path):
    links = {"construction_basic": "https://buy.stripe.com/b", "construction_pro": "https://buy.stripe.com/p",
             "construction_premium": "https://buy.stripe.com/x"}
    build.build(STATS, dict(CFG, signup_open=True, payment_links=links), tmp_path / "open")
    home = (tmp_path / "open" / "index.html").read_text()
    for url in links.values():
        assert f'href="{url}"' in home
    build.build(STATS, dict(CFG, signup_open=False, payment_links=links), tmp_path / "shut")
    assert "buy.stripe.com" not in (tmp_path / "shut" / "index.html").read_text()


def _content_stats():
    rows = [dict(r) for r in STATS["listings"]]
    region = rows[0]["region"]
    mine = [r for r in rows if r["region"] == region]
    extra = [{**mine[0], "title": f"Extra works package {i}", "url": f"https://www.find-tender.service.gov.uk/Notice/00{i}-2026",
              "buyer": "KENT COUNTY COUNCIL"} for i in range(3)]
    month = {"month": "2026-10-01", "region": None, "awards": 1122, "prev": 1229, "firms": 1347, "median": 256000,
             "with_value": 975, "under_500k": 575,
             "categories": [{"name": "roofing", "n": 85, "median": 313435.9}, {"name": "refurbishment", "n": 192, "median": 241312.5}],
             "regions": [{"name": region, "n": 109}, {"name": "Wales", "n": 102}],
             "buyers": [{"name": "KENT COUNTY COUNCIL", "n": 35}], "winners": [{"name": "ABCA SYSTEMS LIMITED", "n": 19}],
             "largest": [{"title": "CA123 - Highways resurfacing", "buyer": "Sefton Council", "value": 8000000,
                          "url": "https://www.find-tender.service.gov.uk/Notice/096120-2026", "category": "groundworks_civils"}]}
    return {**STATS, "listings": rows + extra, "new_week": [r["url"] for r in extra],
            "market": [month, {**month, "month": "2026-09-01", "awards": 150}],     # September is too thin to publish
            "market_regions": [{**month, "region": region, "awards": 109, "regions": []}],
            "buyers": [{"name": "KENT COUNTY COUNCIL", "region": region, "awards": 40, "median": 55677, "ending_12m": 3,
                        "categories": [{"name": "roofing", "n": 30}], "winners": [{"name": "ROCON CONTRACTORS LIMITED", "n": 9}],
                        "recent": [{"title": "School roof", "date": "2026-11-12", "value": 96883.5, "category": "roofing",
                                    "url": "https://www.contractsfinder.service.gov.uk/Notice/abc"}]}]}, region


def test_market_reports_buyers_and_weekly_round_ups(tmp_path):
    stats, region = _content_stats()
    out = tmp_path / "dist"
    build.build(stats, CFG, out)
    rslug = build.slug(region)
    report = (out / "insights" / "2026-10" / "index.html").read_text()
    assert "UK construction contracts awarded: October 2026" in report and "1,122 construction" in report
    assert 'href="/buyers/kent-county-council/">Kent County Council</a>' in report and "Abca Systems Limited" in report
    assert "CA123" not in report and "Highways resurfacing" in report
    assert not (out / "insights" / "2026-09").exists()
    assert (out / "insights" / "2026-10" / rslug / "index.html").exists()
    assert "October 2026" in (out / "insights" / "index.html").read_text()
    buyer = (out / "buyers" / "kent-county-council" / "index.html").read_text()
    assert "Rocon Contractors Limited" in buyer and "Extra works package 0" in buyer and "3 of these contracts are due to end" in buyer
    assert "How to win work from Kent County Council" in buyer and '"@type": "FAQPage"' in buyer
    assert "Kent County Council tenders and contractors: who wins the work" in buyer
    assert "/guides/getting-paid-on-public-contracts/" in buyer
    week = (out / "this-week" / rslug / "index.html").read_text()
    assert "3 public-sector construction" in week and "Extra works package 2" in week
    assert f"/this-week/{rslug}/" in (out / "this-week" / "index.html").read_text()
    site = (out / "sitemap.xml").read_text()
    for path in ("/insights/2026-10/", f"/insights/2026-10/{rslug}/", "/buyers/kent-county-council/", f"/this-week/{rslug}/"):
        assert path in site
    assert "/buyers/" in (out / "llms.txt").read_text()


def test_no_content_pages_without_data(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    assert not (tmp_path / "dist" / "buyers").exists() and not (tmp_path / "dist" / "insights").exists()


def test_cleaning_is_offered_as_its_own_group(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    home = (tmp_path / "dist" / "index.html").read_text()
    assert '<optgroup label="Cleaning">' in home and 'value="cleaning_window"' in home
    assert build.category_slug("cleaning_window") == "window-and-exterior-cleaning"


def test_tender_list_pages_carry_the_signup_form_preset(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    page = (tmp_path / "dist" / "tenders" / "roofing" / "south-east" / "index.html").read_text()
    assert 'id="signup"' in page and 'data-region="South East" data-work="roofing"' in page


def test_county_and_council_pages(tmp_path):
    import copy
    stats = copy.deepcopy(STATS)
    base = stats["listings"][0]
    stats["listings"] = stats["listings"] + [dict(base, title=f"Job {i}", place=p) for i, p in enumerate(
        ["Kent", "Kent", "Kent", "Kingston upon Hull, City of"] * 3)]
    build.build(stats, CFG, tmp_path / "dist")
    kent = (tmp_path / "dist" / "tenders" / "in" / "kent" / "index.html")
    assert kent.exists() and "Construction tenders and contracts in Kent" in kent.read_text()
    work = build.category_slug(base["category"])
    label = build.CATEGORY_LABELS[base["category"]]
    both = tmp_path / "dist" / "tenders" / "in" / "kent" / work / "index.html"
    assert both.exists() and f"{label} tenders and contracts in Kent" in both.read_text()
    assert f'href="/tenders/in/kent/{work}/"' in kent.read_text()                 # linked from the county page
    assert f'/tenders/in/kent/{work}/' in (tmp_path / "dist" / "sitemap.xml").read_text()
    assert (tmp_path / "dist" / "tenders" / "in" / "kingston-upon-hull" / "index.html").exists()
    index = (tmp_path / "dist" / "tenders" / "index.html").read_text()
    assert "By county and council area" in index and "/tenders/in/kent/" in (tmp_path / "dist" / "sitemap.xml").read_text()
    assert f'href="/tenders/{work}/"' in index and f'href="/tenders/in/kent/{work}/">{label}' not in index   # trade chips stay UK-wide
    assert build.place_name("Bristol, City of") == "Bristol"


def test_closing_soon_pages(tmp_path):
    import copy
    stats = copy.deepcopy(STATS)
    stats["listings"][0]["days"] = 6
    build.build(stats, CFG, tmp_path / "dist")
    page = (tmp_path / "dist" / "tenders" / "closing-soon" / "index.html").read_text()
    assert "Construction tenders closing soon in the UK" in page and "close in the next 14 days" in page or "closes in the next 14 days" in page
    region = slug_dir = build.slug(stats["listings"][0]["region"])
    assert (tmp_path / "dist" / "tenders" / "closing-soon" / region / "index.html").exists()


def test_answer_pages(tmp_path):
    build.build(STATS, CFG, tmp_path / "dist")
    p = (tmp_path / "dist" / "answers" / "what-is-tupe-in-a-tender" / "index.html").read_text()
    assert '"@type": "FAQPage"' in p and "<strong>What to check</strong>" in p and 'id="signup"' in p
    assert "/answers/how-to-find-council-cleaning-contracts/" in (tmp_path / "dist" / "sitemap.xml").read_text()


def test_place_and_closing_pages_together(tmp_path):
    import copy
    stats = copy.deepcopy(STATS)
    stats["listings"] += [dict(stats["listings"][0], title=f"Job {i}", place="Kent", days=5) for i in range(4)]
    build.build(stats, CFG, tmp_path / "dist")
    assert (tmp_path / "dist" / "tenders" / "in" / "kent" / "index.html").exists()


def test_good_first_bid_on_listings():
    assert build.good_first_bid({"value": 80000, "days": 14, "title": "Fence repairs"})
    assert not build.good_first_bid({"value": 80000, "days": 14, "title": "Repairs framework"})
    assert not build.good_first_bid({"value": 800000, "days": 14, "title": "Fence repairs"})
    assert any(v == ["1", "3", "6", "All"] for _, v in build.PLAN_MATRIX)


def test_buyer_names_in_capitals_are_tidied(tmp_path):
    import copy
    stats = copy.deepcopy(STATS)
    stats["listings"][0]["buyer"] = "ALPHA HOUSING (NORTHERN IRELAND) LIMITED"
    build.build(stats, CFG, tmp_path / "dist")
    assert "ALPHA HOUSING" not in (tmp_path / "dist" / "tenders" / "index.html").read_text()
    assert any("Alpha Housing (Northern Ireland) Limited" in p.read_text() for p in (tmp_path / "dist" / "tenders").rglob("index.html"))


def test_quick_signup_above_the_list(tmp_path):
    """A page that fixes both region and type of work asks only for an email, above the tenders."""
    build.build(STATS, CFG, tmp_path / "dist")
    out = tmp_path / "dist"
    both = (out / "tenders" / "roofing" / "south-east" / "index.html").read_text()
    assert 'id="quick-signup"' in both and 'data-region="South East"' in both and 'data-work="roofing"' in both
    assert both.index('id="quick-signup"') < both.index('<table class="rows">') < both.index('id="signup"')
    one = (out / "tenders" / "roofing" / "index.html").read_text()
    assert 'id="quick-signup"' not in one and 'class="quick-link"' in one


def test_pages_that_empty_out_are_kept_not_404(tmp_path):
    """A list page that was live yesterday and has no open tenders today becomes a noindex page, not a 404."""
    gone = {"/tenders/roofing/north-east/", "/buyers/some-closed-council/", "/tenders/in/rutland/"}
    build.build(STATS, CFG, tmp_path / "dist", gone | {"/tenders/roofing/south-east/", "/../etc/", "/a?b/"})
    out = tmp_path / "dist"
    page = (out / "tenders" / "roofing" / "north-east" / "index.html").read_text()
    assert "No open tenders here right now" in page and 'content="noindex, follow"' in page and 'href="/tenders/"' in page
    assert "No open tenders from this buyer right now" in (out / "buyers" / "some-closed-council" / "index.html").read_text()
    kept = set((out / "retired.txt").read_text().split())
    assert gone <= kept and "/tenders/roofing/south-east/" not in kept and "/../etc/" not in kept   # live pages and odd paths left alone
    assert "north-east" not in (out / "sitemap.xml").read_text().split("roofing/")[-1] or "roofing/north-east" not in (out / "sitemap.xml").read_text()
    assert 'content="noindex' not in (out / "tenders" / "roofing" / "south-east" / "index.html").read_text()


def test_renamed_buyer_redirects_and_old_reports_are_archived(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out, set())
    (out / "buyers" / "communities-and-housing-investment-consortium-limited").mkdir(parents=True, exist_ok=True)
    (out / "buyers" / "communities-and-housing-investment-consortium-limited" / "index.html").write_text("x")
    assert build.renamed_buyer("/buyers/communities--housing-investment-consortium-ltd-chic/", out) == \
        "/buyers/communities-and-housing-investment-consortium-limited/"
    assert build.renamed_buyer("/buyers/crown-commercial-service/", out) is None
    heading, body = build.retired_body("/insights/2026-05/west-midlands/", "")
    assert heading == "This regional report has been archived" and 'href="/insights/2026-05/"' in body
    assert "<!--email_off-->" in (out / "index.html").read_text()
    assert "Disallow: /cdn-cgi/" in (out / "robots.txt").read_text()


def test_renewals_tools_and_finder(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out, set())
    idx = (out / "renewals" / "index.html").read_text()
    assert "35 UK public-sector construction and building maintenance contracts" in idx and 'href="/renewals/roofing/"' in idx
    reg = (out / "renewals" / "roofing" / "south-east" / "index.html").read_text()
    assert "<h1>Roofing contracts ending soon in the South East</h1>" in reg and "Apex Roofing" in reg and "More than one firm" in reg
    assert "31 public-sector roofing contracts" in reg and "(can be extended)" in reg
    assert "/renewals/roofing/south-east/" in (out / "sitemap.xml").read_text()
    rows = json.loads((out / "tools" / "tenders.json").read_text())
    assert rows and {"t", "b", "u", "d"} <= set(rows[0]) and len({r["u"] for r in rows}) == len(rows)
    assert 'id="bidcalc"' in (out / "tools" / "bid-or-no-bid" / "index.html").read_text()
    assert 'id="ready"' in (out / "tools" / "tender-readiness-check" / "index.html").read_text()
    home = (out / "index.html").read_text()
    assert 'id="finder"' in home and "roofing|South East" in home and 'href="/renewals/"' in home
    assert 'action="/tools/tender-search/"' in (out / "tenders" / "index.html").read_text()


def test_worksheet_widget_and_checks(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    assert 'id="pricing"' in (out / "tools" / "bid-pricing-worksheet" / "index.html").read_text()
    assert 'id="wg-code"' in (out / "widget" / "index.html").read_text()
    embed = (out / "widget" / "embed" / "index.html").read_text()
    assert "noindex" in embed and "/widget/embed/" not in (out / "sitemap.xml").read_text()
    rows = json.loads((out / "tools" / "tenders.json").read_text())
    assert any(r["k"] == "site visit, split into lots" for r in rows)
    assert any("Check: site visit, split into lots" in p.read_text() for p in (out / "tenders").rglob("index.html"))
    guide = (out / "guides" / "tender-alert-services-compared" / "index.html").read_text()
    assert guide.count('class="compare wide"') == 2 and "BidTrowel" in guide and "ContractSpotter" in guide


def test_bid_writing_page_and_private_order_page(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, dict(CFG, bid_payment_link=""), out)
    page = (out / "bid-writing" / "index.html").read_text()
    assert 'id="bid-form"' in page and "written by AI" in page and "£149 a tender" in page
    assert "tell me when it opens" in page            # no payment link yet, so nothing can be charged
    assert "noindex" in (out / "bid-writing" / "order" / "index.html").read_text()
    site = (out / "sitemap.xml").read_text()
    assert "/bid-writing/</loc>" in site and "/bid-writing/order/" not in site
    opened = tmp_path / "open"
    build.build(STATS, dict(CFG, bid_payment_link="https://buy.stripe.com/test_x"), opened)
    assert "Continue to payment: £149" in (opened / "bid-writing" / "index.html").read_text()
    assert "Tender answers written for you each month" in (out / "index.html").read_text()


def test_supplier_pages(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    index = (out / "suppliers" / "index.html").read_text()
    assert "22 firms have each been awarded three or more" in index and "/suppliers/alpha-roofing-limited-01000000/" in index
    page = (out / "suppliers" / "alpha-roofing-limited-01000000" / "index.html").read_text()
    assert "Alpha Roofing Limited: public contracts won" in page and "Company number 01000000" in page
    assert "https://www.find-tender.service.gov.uk/Notice/0000-2026" in page and "Kent County Council" in page
    assert "most often in the South East" in page and "ending in the next 18 months" in page
    few = dict(STATS, suppliers=STATS["suppliers"][:5])
    build.build(few, CFG, tmp_path / "few")
    assert not (tmp_path / "few" / "suppliers").exists()      # too few to be worth a section


def test_tender_pages_report_and_cross_links(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    pages = sorted(p.name for p in (out / "tender").iterdir())
    assert len(pages) == 2 and pages[0].endswith("-ab12cd34") or pages[1].endswith("-ab12cd34")
    open_page = next((out / "tender" / p / "index.html").read_text() for p in pages if p.endswith("-ab12cd34"))
    assert "Read the full notice and bid" in open_page and "marked this as suitable for smaller firms" in open_page
    assert "Check before you bid: site visit." in open_page and "3: you can bid for one or more" in open_page
    assert STATS["listings"][0]["url"] in open_page                     # the official notice is always one click away
    closed = next((out / "tender" / p / "index.html").read_text() for p in pages if p.endswith("-ef56ab78"))
    assert "This tender has closed." in closed and "Read the official notice" in closed and 'id="quick"' not in closed
    listing_html = " ".join(p.read_text() for p in (out / "tenders").rglob("index.html"))
    assert f'href="/tender/{next(p for p in pages if p.endswith("-ab12cd34"))}/"' in listing_html
    report = (out / "reports" / "who-wins-public-construction-work" / "index.html").read_text()
    assert "9,229 construction, building maintenance and cleaning contracts" in report and "72%" in report and "35 days" in report
    supplier = (out / "suppliers" / "alpha-roofing-limited-01000000" / "index.html").read_text()
    renewals = " ".join(p.read_text() for p in (out / "renewals").rglob("index.html"))
    assert "/tender/" in (out / "sitemap.xml").read_text() and "/reports/who-wins-public-construction-work/" in (out / "sitemap.xml").read_text()
    assert supplier.count("Kent County Council") >= 2 and isinstance(renewals, str)


def test_board_posts_get_a_page_and_show_where_relevant(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    path = "subcontract-work/fit-22-window-door-sets-installation-only-8697d368"
    post = (out / path / "index.html").read_text()
    assert "<h1>Fit 22 window &amp; door sets (installation only)</h1>" in post and "Example Build Limited" in post
    assert "&lt;b&gt;and&lt;/b&gt;" in post and "<b>and</b>" not in post
    assert 'href="mailto:info@example.co.uk?subject=' in post and "8 January 2027" in post
    board = (out / "subcontract-work" / "index.html").read_text()
    assert f'href="/{path}/"' in board and "Loading the board" not in board
    assert f'href="/{path}/"' in (out / "index.html").read_text()
    assert "Subcontract work posted in the South East" in (out / "tenders" / "roofing" / "south-east" / "index.html").read_text() or \
        "Subcontract work posted in South East" in (out / "tenders" / "roofing" / "south-east" / "index.html").read_text()
    assert "Subcontract work posted" not in (out / "tenders" / "roofing" / "scotland" / "index.html").read_text()
    assert f"/{path}/" in (out / "sitemap.xml").read_text()


def test_bid_writing_is_offered_wherever_a_firm_looks_at_a_tender(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    home = (out / "index.html").read_text()
    assert '<a href="/bid-writing/">Bid writing</a>' in home and 'id="bid-writing"' in home and home.count('class="bid-box"') == 1
    assert "We write it for you, from £149" in home and "$bid" not in home
    assert 'class="bid-box"' in (out / "tenders" / "roofing" / "index.html").read_text()
    assert 'class="bid-box"' in (out / "tools" / "bid-or-no-bid" / "index.html").read_text()
    assert 'class="bid-box"' in (out / "guides" / "writing-a-tender-response-that-scores-well" / "index.html").read_text()
    assert "not a bid-writing service" not in (out / "how-it-works" / "index.html").read_text()
    box = build.bid_box(CFG, {"title": "Roof repairs & gutters", "url": "https://www.find-tender.service.gov.uk/Notice/1", "deadline": "2999-01-01"})
    assert "Get this bid written" in box and "tender=Roof+repairs+%26+gutters" in box and "closes=2999-01-01#bid-form" in box
    assert build.bid_box(CFG, {"title": "x", "url": "", "deadline": "2020-01-01"}) == ""        # too late for us to take
    assert build.bid_box({}, None) == ""


def test_bid_writing_page_points_to_the_pricing_worksheet_near_the_top(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    page = (out / "bid-writing" / "index.html").read_text()
    assert "Need help with the price?" in page and page.index("Need help with the price?") < page.index("<h2>How it works</h2>")
    assert (out / "tools" / "bid-pricing-worksheet" / "index.html").exists()


def test_tender_and_board_pages_offer_pricing_help_bid_writing_and_sign_up(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    post = (out / "subcontract-work" / "fit-22-window-door-sets-installation-only-8697d368" / "index.html").read_text()
    assert "Need help with the price?" in post and "/tools/bid-pricing-worksheet/" in post and "Build your quote up" in post
    assert "Bidding for public tenders too?" in post and 'href="/bid-writing/"' in post
    assert "<form" in post                                   # the sign-up
    tender = next(p for p in (out / "tender").iterdir() if 'class="bid-box"' in (p / "index.html").read_text())
    page = (tender / "index.html").read_text()
    assert "Want this bid written for you?" in page and "Need help with the price?" in page and "<form" in page


def test_no_page_has_a_sign_up_button_that_leads_nowhere(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    dead = [str(p.relative_to(out)) for p in out.rglob("index.html")
            if 'href="#start"' in p.read_text() and 'id="start"' not in p.read_text()]
    assert dead == []


def test_the_built_site_passes_the_audit(tmp_path):
    import audit
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    found = audit.audit(out)
    found.pop("_pages")
    # The sample feed has no monthly reports, so the menu's links to them have nothing to point at here.
    dead = [x for x in found.pop("link to a page that does not exist", []) if not x.endswith(("-> /insights/", "-> /buyers/"))]
    soft = [k for k in found if "fine if" in k]
    for k in soft:
        found.pop(k)
    assert dead == [] and dict(found) == {}


def test_tender_page_puts_the_official_notice_at_the_top(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    for p in (out / "tender").iterdir():
        h = (p / "index.html").read_text()
        m = h[h.find("<main"):]
        assert 'class="top-actions"' in m and m.find("Official notice") < m.find("facts-list")
        if 'href="#bid-box"' in m:
            assert 'id="bid-box"' in m


def test_tenders_hub_targets_construction_tenders(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    h = (out / "tenders" / "index.html").read_text()
    assert "<h1>Construction tenders</h1>" in h and "<title>Construction tenders UK:" in h
    assert '"FAQPage"' in h and "Where are UK construction tenders published?" in h
    assert 'class="newest"' in h and 'href="/tender/' in h


def test_portals_page(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    h = (out / "reports" / "tender-portals" / "index.html").read_text()
    assert "<h1>Which tender portals UK buyers use for construction work</h1>" in h
    assert "70%" in h and "In-Tend, Delta eSourcing, ProContract (Proactis)" in h     # 210 of 300
    assert "13%" in h and 'id="signup"' in h
    assert 'href="/reports/tender-portals/"' in (out / "tenders" / "index.html").read_text()
    assert "/reports/tender-portals/" in (out / "sitemap.xml").read_text()


def test_search_titles_and_descriptions_fit():
    assert build.short_title("A" * 50 + " | Noticehawk") == "A" * 50
    assert build.short_title("Short | Noticehawk") == "Short | Noticehawk"
    d = "First sentence here that runs on a fair while to pass ninety characters in length comfortably, yes. " + "word " * 40
    assert build.short_description(d).endswith("yes.")
    assert len(build.short_description("word " * 60)) <= 158 and build.short_description("word " * 60).endswith("…")


def test_bid_writing_has_service_data(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    h = (out / "bid-writing" / "index.html").read_text()
    assert '"@type": "Service"' in h and '"priceCurrency": "GBP"' in h


def test_small_supplier_pages_stay_out_of_search(tmp_path):
    out = tmp_path / "dist"
    build.build(STATS, CFG, out)
    pages = {p.parent.name: p.read_text() for p in (out / "suppliers").glob("*/index.html")}
    small = [h for h in pages.values() if 'content="noindex, follow"' in h]
    assert len(small) == 7 and len(pages) - len(small) == 15


def test_search_titles_say_contracts(tmp_path):
    """Work-type and region pages are titled the way people search ("<work> contracts <region>"); headings are unchanged."""
    import re
    build.build(STATS, CFG, tmp_path / "dist")
    page = (tmp_path / "dist" / "tenders" / "roofing" / "south-east" / "index.html").read_text()
    assert "<h1>Roofing tenders in the South East</h1>" in page
    assert "<title>Roofing tenders and contracts in the South East" in page
    assert "open roofing tenders and contracts in the South East, updated" in page
    long = build.search_title({"category": "design_professional", "region": "Yorkshire and the Humber", "rows": []})
    assert long == "Design and professional tenders in Yorkshire and the Humber"
    assert len(long) <= 60
    assert build.search_title({"closing": True, "closing_region": "Wales", "rows": []}).startswith("Construction tenders closing soon")


def test_specialism_pages(tmp_path):
    stats = json.loads((ROOT / "tests" / "sample_stats.json").read_text())
    out = tmp_path / "dist"
    build.build(stats, CFG, out)
    page = (out / "contracts" / "painting-and-decorating" / "index.html").read_text()
    assert "<title>Painting and decorating tenders and contracts in the UK</title>" in page
    assert "awarded 455 painting and decorating contracts" in page and "FAQPage" in page
    assert "/tender/flat-roof-replacement-sports-hall-" in page                 # the open tender its pattern picks out
    assert 'href="/contracts/painting-and-decorating/south-east/"' in page      # a region with enough awards
    assert not (out / "contracts" / "painting-and-decorating" / "wales").exists()   # four awards: too few for a page
    region = (out / "contracts" / "painting-and-decorating" / "south-east" / "index.html").read_text()
    assert "<h1>Painting and decorating contracts in the South East</h1>" in region and "awarded 40 painting" in region
    main = page[page.find("<main"):page.find("<footer")]
    assert 'class="bid-box"' in main and "/tools/bid-pricing-worksheet/" in main and ('id="signup"' in main or 'id="quick-signup"' in main)
    hub = (out / "contracts" / "index.html").read_text()
    assert hub.count('href="/contracts/') >= 5 and 'href="/contracts/"' in (out / "tenders" / "index.html").read_text()
    tender = next((out / "tender").glob("flat-roof-replacement-sports-hall-*/index.html")).read_text()
    assert "Painting and decorating contracts: who buys and who wins" in tender
    # too few specialisms in the data (an outage, an old database): no pages rather than a thin section
    stats["specialisms"] = stats["specialisms"][:2]
    out2 = tmp_path / "dist2"
    build.build(stats, CFG, out2)
    assert not (out2 / "contracts").exists()


def test_template_pages(tmp_path):
    import tender_templates
    out = tmp_path / "dist"
    build.build(json.loads((ROOT / "tests" / "sample_stats.json").read_text()), CFG, out)
    assert len(tender_templates.T) == 8
    for t in tender_templates.T:
        page = (out / "templates" / t["slug"] / "index.html").read_text()
        main = page[page.find("<main"):page.find("<footer")]
        assert len(t["title"]) <= 60 and 110 <= len(t["desc"]) <= 170, t["slug"]
        assert 'id="tpl"' in main and 'data-copy="tpl"' in main and "[" in t["text"]
        assert (out / "templates" / t["slug"] / f"{t['slug']}-template.doc").read_text().startswith("<html>")
        assert 'class="bid-box"' in main and "/tools/bid-pricing-worksheet/" in main and ('id="signup"' in main or 'id="quick-signup"' in main)
    assert (out / "templates" / "index.html").read_text().count('href="/templates/') >= 8


def test_supplier_pages_show_what_ends_who_competes_and_specialisms(tmp_path):
    stats = json.loads((ROOT / "tests" / "sample_stats.json").read_text())
    out = tmp_path / "dist"
    build.build(stats, CFG, out)
    import extras
    first, other = stats["suppliers"][0], stats["suppliers"][1]
    page = (out / "suppliers" / extras.supplier_slug(first) / "index.html").read_text()
    assert "Contracts ending soon" in page and "Responsive roofing repairs term contract" in page and "September 2027" in page
    assert "typical contract was worth £85k" in page and "3 in 2024, 4 in 2025, 5 in 2026" in page
    assert 'href="/contracts/painting-and-decorating/"' in page and "not-a-page" not in page      # only specialisms with a page
    assert f'href="/suppliers/{extras.supplier_slug(other)}/"' in page and "5 contracts from 2 of the same buyers" in page
    assert "more buyers with fewer contracts" in page
    assert "NOT LISTED" not in page                                                               # a rival without a page is left out
    plain = (out / "suppliers" / extras.supplier_slug(other) / "index.html").read_text()         # older data without the new fields
    assert "Contracts ending soon" not in plain and "Size and pace" not in plain


def test_annual_review(tmp_path):
    stats = json.loads((ROOT / "tests" / "sample_stats.json").read_text())
    out = tmp_path / "dist"
    build.build(stats, CFG, out)
    page = (out / "reports" / "public-construction-contracts-2026" / "index.html").read_text()
    assert "<h1>UK public construction contracts in 2026: the year in figures</h1>" in page
    assert "published 12,660 award notices" in page and "in 2026 so far" in page and "1 January to 25 December 2026" in page
    assert "March was the busiest month, with 1,448 notices" in page and "December (so far)" in page
    assert "68% of them won exactly one" in page and 'href="/contracts/painting-and-decorating/"' in page
    assert "/reports/public-construction-contracts-2026/" in (out / "reports" / "who-wins-public-construction-work" / "index.html").read_text()
    assert "/reports/public-construction-contracts-2026/" in (out / "sitemap.xml").read_text()
    stats["year"]["notices"] = 200          # a thin or broken year: no page, and no link to one
    out2 = tmp_path / "dist2"
    build.build(stats, CFG, out2)
    assert not (out2 / "reports" / "public-construction-contracts-2026").exists()
    assert "public-construction-contracts-2026" not in (out2 / "reports" / "who-wins-public-construction-work" / "index.html").read_text()


def test_glossary_pages(tmp_path):
    import glossary
    out = tmp_path / "dist"
    build.build(json.loads((ROOT / "tests" / "sample_stats.json").read_text()), CFG, out)
    assert len(glossary.T) == 14 and len({t["slug"] for t in glossary.T}) == 14
    for t in glossary.T:
        page = (out / "glossary" / t["slug"] / "index.html").read_text()
        main = page[page.find("<main"):page.find("<footer")]
        assert len(t["short"]) >= 150 and len(t["meet"]) >= 200 and len(t["do"]) == 3, t["slug"]
        assert t["source"][1].startswith(("https://www.gov.uk/", "https://www.legislation.gov.uk/")) and t["source"][1] in main
        assert "DefinedTerm" in page and "not legal advice" in main
        assert ("Related official reading" in main) == bool(t.get("related")) and ("Checked on 25 December 2026" in main) != bool(t.get("related"))
        assert 'class="bid-box"' in main and "/tools/bid-pricing-worksheet/" in main and ('id="signup"' in main or 'id="quick-signup"' in main)
    assert "at least eight working days" in (out / "glossary" / "standstill-period" / "index.html").read_text()
    assert (out / "glossary" / "index.html").read_text().count('href="/glossary/') >= 14


def test_tender_pages_link_to_their_county_pages(tmp_path):
    import copy
    stats = copy.deepcopy(STATS)
    base = stats["listings"][0]
    stats["listings"] = stats["listings"] + [dict(base, title=f"Job {i}", place="Kent") for i in range(3)]
    build.build(stats, CFG, tmp_path / "dist")
    out = tmp_path / "dist"
    work = build.category_slug(base["category"])
    assert (out / "tenders" / "in" / "kent" / work / "index.html").exists()
    page = next((p / "index.html").read_text() for p in (out / "tender").iterdir() if p.name.endswith("-ab12cd34"))
    assert 'href="/tenders/in/kent/"' in page and f'href="/tenders/in/kent/{work}/"' in page
    # no county page in this build: no link
    build.build(STATS, CFG, tmp_path / "dist2")
    page = next((p / "index.html").read_text() for p in (tmp_path / "dist2" / "tender").iterdir() if p.name.endswith("-ab12cd34"))
    assert "/tenders/in/" not in page
