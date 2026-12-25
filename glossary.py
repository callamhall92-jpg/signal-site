"""A glossary of the procurement terms a small firm meets when bidding for public work: /glossary/ and a page per term.

Each page gives the meaning first, then where a small firm meets the term and what to do about it, and, where it states a
rule, names the official page it was checked against (all read on 25 December 2026). Two general definitions
(invitation to tender, CPV code) link to related official reading instead. Terms the /answers/ pages already cover
(dynamic markets, TUPE) are linked to, not repeated.
"""
from __future__ import annotations

import html
from pathlib import Path

import content

CHECKED = "2026-12-25"
G = "https://www.gov.uk/government/publications/procurement-act-2023-guidance-documents-"
CAN = ("Government guidance: contract award notices and standstill", G + "procure-phase/guidance-contract-award-notices-and-standstill-html")
FW = ("Government guidance: frameworks", G + "define-phase/guidance-frameworks-html")
BT = ("Government guidance: below-threshold contracts", G + "define-phase/guidance-below-threshold-contracts-html")
CTP = ("Government guidance: competitive tendering procedures", G + "define-phase/competitive-tendering-procedures-html")
PIPE = ("Government guidance: pipeline notice", G + "plan-phase/guidance-pipeline-notice-html")
CDP = ("Government short guide: how to use the central digital platform",
       "https://www.gov.uk/government/publications/procurement-act-2023-short-guides/buyers-and-suppliers-how-to-use-the-central-digital-platform-the-enhanced-find-a-tender-service-html")
S19 = ("Procurement Act 2023, section 19", "https://www.legislation.gov.uk/ukpga/2023/54/section/19")
LOTS = ("Government guidance: lots", G + "define-phase/guidance-lots-html")

SCORED = ("How public sector tenders are scored", "/guides/how-tenders-are-scored/")
ACT = ("The Procurement Act 2023: what changed for construction firms", "/guides/procurement-act-2023-construction/")
FWG = ("Frameworks and call-offs explained", "/guides/frameworks-and-call-offs/")
FIND = ("How to find UK public-sector construction tenders", "/guides/finding-public-sector-construction-tenders/")
FEEDBACK = ("Tender feedback request template", "/templates/tender-feedback-request/")
CLARIFY = ("Clarification question template", "/templates/clarification-question/")
COVER = ("Tender cover letter template", "/templates/tender-cover-letter/")

T = [
 {"slug": "invitation-to-tender", "term": "Invitation to tender (ITT)",
  "short": "An invitation to tender is the pack of documents a buyer issues asking firms to submit a priced bid for a contract. It sets out the work, the rules of the competition, the questions to answer and how bids will be marked.",
  "meet": "You download it from the buyer's portal after finding the tender notice. A typical pack holds the instructions, the specification and drawings, the contract terms, a pricing document, the quality questions with their word limits and marks, and forms to sign.",
  "do": ["Read the instructions and the scoring section before anything else, and note the clarification deadline and the closing time.",
         "Check the pass or fail requirements (insurance, accreditation, turnover) on day one, before you spend time on answers.",
         "Answer every question in the format asked. A missing form or an answer over the word limit can lose marks or the whole bid."],
  "source": CTP, "related": True, "links": [SCORED, CLARIFY, COVER]},
 {"slug": "tender-notice", "term": "Tender notice",
  "short": "A tender notice is the public advert that starts a competition for a contract. Under the Procurement Act 2023 it is published on the central digital platform, the Find a Tender service, and is the notice that invites firms to bid.",
  "meet": "It is the first thing you see when a contract comes up: who the buyer is, what is being bought, the estimated value, the closing date and where to get the documents. Government guidance refers to it as notice UK4. Smaller contracts get a shorter version called a below-threshold tender notice.",
  "do": ["Use the notice to decide quickly whether the contract suits you: location, value, type of work, deadline.",
         "Follow its link to the buyer's portal and register there to see the full documents.",
         "Do not rely on the notice alone. The detail that decides a bid is in the tender documents."],
  "source": CDP, "links": [FIND, ("Browse open tenders", "/tenders/")]},
 {"slug": "open-procedure", "term": "Open procedure",
  "short": "The open procedure is a single-stage competition in which any firm may submit a tender. The buyer decides the award from that one tender, with no shortlisting stage first.",
  "meet": "It is the usual route for straightforward contracts. The Procurement Act 2023 has two competitive tendering procedures, this one and the competitive flexible procedure, and both start with a tender notice. In an open procedure your pass or fail information and your priced, scored bid go in together.",
  "do": ["Expect one deadline and no second chance: everything the buyer needs must be in the single submission.",
         "Check the conditions of participation first. If you fail one, the rest of the bid is not assessed.",
         "Because anyone can bid, expect more competitors, and put your effort into the highest-weighted questions."],
  "source": CTP, "links": [SCORED, ACT]},
 {"slug": "competitive-flexible-procedure", "term": "Competitive flexible procedure",
  "short": "The competitive flexible procedure is any competitive tendering process other than the single-stage open procedure. The buyer designs it, so it can include shortlisting, several rounds, site visits, presentations or negotiation.",
  "meet": "It replaced the older multi-stage procedures. Larger and more complex contracts tend to use it. The stages, and how many firms go through each, must be set out in the tender notice or the documents, and the buyer can limit the number of firms that take part in later rounds.",
  "do": ["Read how the stages work before you start: what is assessed at each one and how many firms go forward.",
         "Treat the first stage seriously. Firms that do not take part in the first round generally cannot join later.",
         "Plan your time across the whole process. A shortlisting stage followed by a full tender can run for months."],
  "source": CTP, "links": [SCORED, ACT]},
 {"slug": "most-advantageous-tender", "term": "Most advantageous tender (MAT)",
  "short": "The most advantageous tender is the bid that best meets the buyer's published award criteria. Under the Procurement Act 2023 a public contract is awarded to the firm that submits it, which is not necessarily the cheapest.",
  "meet": "The tender documents list the award criteria and their weightings, for example 60 per cent quality and 40 per cent price. Your scores against each are added up, and the highest total wins. The older rules used the phrase most economically advantageous tender (MEAT); the word economically was dropped.",
  "do": ["Find the weightings first and spend your effort where the marks are.",
         "Read the scoring guide for what earns top marks on each question, and write to that.",
         "Price to win on the total, not to be cheapest: a slightly dearer bid with stronger quality answers often wins."],
  "source": S19, "links": [SCORED, ("Writing a tender response that scores well", "/guides/writing-a-tender-response-that-scores-well/")]},
 {"slug": "assessment-summary", "term": "Assessment summary",
  "short": "An assessment summary is the written feedback a buyer must send to every firm whose tender was assessed in a competitive tendering procedure, winners and losers alike, before it publishes the contract award notice.",
  "meet": "You receive it at the end of a tender for a public contract above the thresholds, normally by email or through the portal, and usually on the same day the award notice is published. It is your record of how your bid was marked. Buyers do not have to send one for call-offs from a framework or for below-threshold contracts, though some do.",
  "do": ["Read it as soon as it arrives: the standstill period starts when the contract award notice is published, and it is short.",
         "Compare your marks question by question and note where you dropped most.",
         "If it is thin, ask for more. Keep the answers and improve your standard responses where the same weakness repeats."],
  "source": CAN, "links": [FEEDBACK, SCORED]},
 {"slug": "contract-award-notice", "term": "Contract award notice",
  "short": "A contract award notice is the public notice a buyer publishes to say which firm it intends to award a contract to. Under the Procurement Act 2023 it comes before the contract is signed, and publishing it starts the standstill period.",
  "meet": "It appears on Find a Tender, and government guidance refers to it as notice UK6. It names the winner and the value. It is required for public contracts, including call-offs from frameworks; buyers are encouraged, but not required, to publish one for below-threshold contracts.",
  "do": ["If you bid, check the notice against your assessment summary and the dates it gives.",
         "If you did not bid, use award notices as market information: who wins this kind of work, for whom and at what value.",
         "Note the contract's end date. Most contracts are tendered again, and the award notice tells you when to expect it."],
  "source": CAN, "links": [("Who wins public work", "/suppliers/"), ("Contracts coming up for renewal", "/renewals/"), ("Contracts by specialism", "/contracts/")]},
 {"slug": "standstill-period", "term": "Standstill period",
  "short": "The standstill period is the pause between a buyer announcing who has won a contract and actually signing it. Under the Procurement Act 2023 it is at least eight working days, beginning with the day the contract award notice is published.",
  "meet": "It gives losing bidders time to raise concerns or bring a challenge before the contract is entered into. The mandatory standstill does not apply to call-off contracts under a framework, contracts awarded under a dynamic market, light touch contracts or certain urgent direct awards, though a buyer may choose a voluntary standstill of at least eight working days.",
  "do": ["If you lost and something looks wrong, act inside the standstill: once the contract is signed, the options narrow sharply.",
         "Start with a written question to the buyer. Take legal advice quickly if you are considering a formal challenge.",
         "If you won, do not start work or order materials until the standstill has ended and the contract is signed."],
  "source": CAN, "links": [FEEDBACK, ACT]},
 {"slug": "below-threshold-contract", "term": "Below-threshold contract",
  "short": "A below-threshold contract is a public contract whose value is under the thresholds at which the full procurement rules apply. Lighter rules cover it, and most of the work small firms win from public bodies is of this kind.",
  "meet": "If a buyer advertises one, it must first publish a below-threshold tender notice where the contract is worth at least £12,000 for a central government body, or at least £30,000 for other bodies such as councils, schools and housing providers. These figures include VAT. Below those values, work is often awarded from quotes or approved lists without a public advert.",
  "do": ["Watch for these notices: they are smaller, quicker to bid for and often suit a local firm.",
         "Do not expect the protections of larger tenders. There is no mandatory standstill and no required assessment summary, so ask for feedback yourself.",
         "For the work below the advertising values, get onto buyers' approved contractor lists."],
  "source": BT, "links": [("Where are small council building contracts advertised?", "/answers/where-are-small-council-contracts-advertised/"),
                          ("How do I get on a council's approved contractor list?", "/answers/how-to-get-on-a-council-approved-contractor-list/"), FIND]},
 {"slug": "pipeline-notice", "term": "Pipeline notice",
  "short": "A pipeline notice is advance warning of the contracts a large public buyer plans to tender. Buyers that expect to spend more than £100 million in the coming financial year must publish one for each planned contract worth more than £2 million in the next 18 months.",
  "meet": "Pipeline notices are published on Find a Tender, and government guidance refers to them as notice UK1. They give you months of notice of larger contracts, long before the tender itself. Smaller buyers and smaller contracts are not covered, so a pipeline never shows everything a buyer will buy.",
  "do": ["Use them to plan: get the accreditation, insurance level or case studies a future tender will need while there is still time.",
         "For contracts too big for you, note the likely main contractors and approach them about subcontract packages.",
         "Treat the dates as estimates. Planned tenders slip, change scope or are withdrawn."],
  "source": PIPE, "links": [("Working as a subcontractor on public projects", "/guides/working-as-a-subcontractor-on-public-projects/"), ("Contracts coming up for renewal", "/renewals/")]},
 {"slug": "call-off-contract", "term": "Call-off contract",
  "short": "A call-off contract is an individual contract awarded to a firm that already holds a place on a framework. The framework sets the terms; the call-off is the actual order for work.",
  "meet": "A buyer awards a call-off either through a competitive selection process among the firms on the framework, often called a mini-competition, or without competition where the framework sets out an objective way of choosing the firm, such as taking turns or ranking. The mandatory standstill period and assessment summaries do not apply to call-offs, but a contract award notice is still published. A framework can charge a fee only to firms that win a call-off, as a fixed percentage of its value.",
  "do": ["Before bidding for a framework, find out how call-offs are awarded. A place on a framework guarantees no work.",
         "If call-offs are by mini-competition, be ready to turn bids round in days, not weeks.",
         "Check the fee: it comes out of every call-off you win, so allow for it in your prices."],
  "source": FW, "links": [FWG, ("Frameworks open to bids", "/frameworks/")]},
 {"slug": "open-framework", "term": "Open framework",
  "short": "An open framework is a series of frameworks on substantially the same terms that is reopened to new firms at set points. It can run for up to eight years in total, where an ordinary framework is generally limited to four.",
  "meet": "It was introduced by the Procurement Act 2023. It must be reopened at least once in its first three years and then at least every five years, so a firm that missed the start, or was too small then, gets another chance to join without waiting for the whole arrangement to end.",
  "do": ["If you missed a framework you wanted, check whether it is an open framework and when it next reopens.",
         "Put the reopening date in your diary and prepare your evidence well before it.",
         "If you already hold a place, expect to confirm or refresh your bid at each reopening."],
  "source": FW, "links": [FWG, ("What is a dynamic market in public procurement?", "/answers/what-is-a-dynamic-market/"), ("Frameworks open to bids", "/frameworks/")]},
 {"slug": "lots", "term": "Lots",
  "short": "Lots are the separate parts a buyer divides a contract into so that firms can bid for one part, several or all of them. Each lot is assessed and awarded on its own.",
  "meet": "Contracts are split by trade (roofing, electrical, painting), by area (north, south) or by value band. Before advertising a public contract a buyer must consider whether it could be split into lots, and either do so or give its reasons, which is one of the main ways larger contracts are opened to smaller firms. A buyer may limit how many lots one firm can bid for, and how many it can be awarded; the limit on bidding must be stated in the tender notice.",
  "do": ["Bid for the lots that match your trade, area and capacity. A strong bid for one lot beats thin bids for five.",
         "Check the rules on how many lots you may bid for or win.",
         "Check whether turnover or insurance requirements are set per lot. They are often lower for the smaller lots."],
  "source": LOTS, "links": [("Contracts by specialism", "/contracts/"), FWG]},
 {"slug": "cpv-code", "term": "CPV code",
  "short": "A CPV code is an eight-digit number from the Common Procurement Vocabulary that classifies what a public contract is for. Buyers put one or more on every notice, and tender searches and alerts use them to match contracts to firms.",
  "meet": "You see them on tender and award notices. Codes beginning 45 are construction work, with longer codes for narrower kinds of work. Buyers do not always choose precise codes, so a roofing job can be filed under a general building code, and searching by code alone misses contracts.",
  "do": ["Learn the handful of codes that cover your trade and use them in searches.",
         "Search by keywords as well, because miscoded notices are common.",
         "Or let an alert service match on the title and description as well as the code."],
  "source": CDP, "related": True, "links": [("Browse open tenders by type of work", "/tenders/"), ("Contracts by specialism", "/contracts/"), FIND]},
]


def _desc(text: str) -> str:
    """The first sentence or two that fit a search result, never cut mid-word."""
    out = ""
    for sentence in text.split(". "):
        nxt = (out + " " + sentence.rstrip(".") + ".").strip()
        if len(nxt) > 160:
            break
        out = nxt
    return out or text[:157].rsplit(" ", 1)[0] + "…"


def write(b, base: str, cfg: dict, out: Path) -> list[str]:
    hub = [("Home", "/"), ("Procurement glossary", "/glossary/")]
    paths = []
    for t in T:
        path = f"/glossary/{t['slug']}/"
        crumbs = hub + [(t["term"], path)]
        name, url = t["source"]
        others = [o for o in T if o["slug"] != t["slug"]]
        body = (b.HEADER + '<main id="main" class="doc">' + content.trail(crumbs)
                + f'<h1>{html.escape(t["term"])}: what it means</h1>'
                + f'<p class="lede dark">{html.escape(t["short"])}</p>'
                + f'<h2>Where a small firm meets it</h2><p>{html.escape(t["meet"])}</p>'
                + '<h2>What to do</h2><ul>' + "".join(f"<li>{html.escape(x)}</li>" for x in t["do"]) + '</ul>'
                + '<h2>Read next</h2><ul>' + "".join(f'<li><a href="{p}">{html.escape(x)}</a></li>' for x, p in t["links"]) + '</ul>'
                + (f'<p class="fine">A general definition. Related official reading: <a href="{html.escape(url, quote=True)}" rel="noopener">{html.escape(name)}</a>. '
                   if t.get("related") else
                   f'<p class="fine">Checked on 25 December 2026 against: <a href="{html.escape(url, quote=True)}" rel="noopener">{html.escape(name)}</a>. ')
                + 'This is a plain-English summary for firms in England, Wales and Northern Ireland, not legal advice. Scotland has its own procurement rules.</p>'
                + '<h2>Other terms</h2><ul class="chips links">' + "".join(
                    f'<li><a href="/glossary/{o["slug"]}/">{html.escape(o["term"])}</a></li>' for o in others) + '</ul></main>')
        ld = content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, crumbs)}) + content.ld_script({
            "@context": "https://schema.org", "@type": "DefinedTerm", "name": t["term"], "description": t["short"],
            "inDefinedTermSet": cfg["site_url"] + "/glossary/"})
        d = out / "glossary" / t["slug"]
        d.mkdir(parents=True, exist_ok=True)
        plain = t["term"].split(" (")[0]
        (d / "index.html").write_text(b.page(base, cfg, path, f"{plain}: what it means in a public tender | Noticehawk"
                                              if len(plain) <= 26 else f"{plain}: what it means | Noticehawk", _desc(t["short"]), body, ld))
        paths.append(path)
    items = "".join(f'<li><a href="/glossary/{t["slug"]}/">{html.escape(t["term"])}</a><br><span class="muted">{html.escape(t["short"])}</span></li>' for t in T)
    (out / "glossary" / "index.html").write_text(b.page(
        base, cfg, "/glossary/", "Procurement glossary for small firms | Noticehawk",
        "Plain-English meanings of the public procurement terms small construction, maintenance and cleaning firms meet when they bid, checked against official guidance.",
        b.HEADER + '<main id="main" class="doc">' + content.trail(hub) + '<h1>Procurement glossary</h1>'
        '<p class="lede dark">The terms a small firm meets when bidding for public work, in plain English: what each means, where you will meet it and what to do. '
        'Each page that states a rule names the official guidance it was checked against.</p>'
        f'<ul class="guides">{items}</ul>'
        '<p>See also <a href="/answers/what-is-a-dynamic-market/">what a dynamic market is</a> and <a href="/answers/what-is-tupe-in-a-tender/">what TUPE means in a tender</a>, '
        'the <a href="/guides/">guides</a> and the free <a href="/templates/">tender templates</a>.</p></main>',
        content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, hub)})))
    return ["/glossary/"] + paths
