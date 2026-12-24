"""Free templates for the documents small firms are asked to write when they bid: /templates/ and one page each.

Each page says when buyers ask for the document, gives the template as text to copy or download as a Word file, and
lists what makes a filled-in version score well. Square brackets mark what the firm must replace. The wording is ours:
nothing here is copied from a buyer's or a scheme's own documents.
"""
from __future__ import annotations

import html
from pathlib import Path

import content

UPDATED = "2026-12-24"

T = [
 {"slug": "tender-cover-letter", "name": "Tender cover letter",
  "title": "Tender cover letter template for construction firms",
  "desc": "A free tender cover letter template for construction, maintenance and cleaning firms: what to put in it, what to leave out, and a version to copy or download.",
  "when": "Some buyers ask for a covering letter with the bid, and many firms send one anyway. It is rarely scored, so keep it to one page. Its job is to confirm what you are bidding for, that your bid is complete and how long your price stands, and to give the buyer one named contact.",
  "use": ["Check the tender documents first: if they say what the letter must contain, or give a form of tender to sign instead, follow that exactly.",
          "Do not repeat your quality answers or make claims that are not backed up in the bid itself.",
          "Never put your price in the letter unless the buyer asks for it there. Price usually goes on a separate form."],
  "text": """[Your company name]
[Address] | [Phone] | [Email]
[Company number] | [VAT number, if registered]

[Date]

[Buyer's name]
[Buyer's address]

Tender reference: [reference number]
Contract: [contract title exactly as the buyer writes it]
[Lot number and name, if the contract is in lots]

Dear [name given in the tender documents, or "Sir or Madam"],

We are pleased to submit our tender for the contract above.

Our submission contains:
- [the completed form of tender]
- [our answers to the quality questions]
- [the completed pricing document]
- [the supporting documents asked for: insurance certificates, accreditation, policies]

We confirm that:
- we have read and accept the terms and conditions in the tender documents [or: we have set out our clarifications in the place provided]
- our tender remains open for acceptance for [number] days from the closing date, as the tender documents require
- the information in our tender is accurate to the best of our knowledge
- we have not discussed our price with any other bidder

[One or two sentences on why you suit this contract: similar work you do now, for whom and where. Keep to facts you evidence in the bid.]

Our contact for this tender is [name, job title], on [phone] and [email].

Yours faithfully,

[Signature]
[Name]
[Job title, with authority to sign for the company]""",
  "good": ["It uses the buyer's own reference and contract title, so it cannot be misfiled.",
           "It lists what is enclosed, which doubles as your own last check that nothing is missing.",
           "It is signed by someone with authority to commit the company."]},
 {"slug": "method-statement", "name": "Method statement",
  "title": "Method statement template for construction tenders",
  "desc": "A free method statement template for construction and maintenance tenders, with the headings buyers mark against and notes on what to write under each.",
  "when": "Buyers ask for a method statement when they want to know how you will actually do the work: the order of the job, who does it, how you keep people safe and how you check the quality. In a tender it is usually a scored quality answer with a word limit, so write it for this contract, not as a general company document.",
  "use": ["Read the question and the scoring guide first, and use the buyer's own headings where they give them.",
          "Write about this site and this job: access, occupants, working hours, the buyer's stated risks.",
          "Stay inside the word limit. Words over the limit are usually not read."],
  "text": """METHOD STATEMENT

Contract: [contract title and reference]
Prepared by: [name, job title]     Date: [date]     Version: [number]

1. Scope of work
[What you will do, in two or three sentences, using the buyer's description. Say what is not included if that matters.]

2. Location and site conditions
[Address or area. Access, parking and deliveries. Whether the building is occupied, and by whom: pupils, tenants, patients, staff.]

3. Programme and working hours
[Start date and duration. Working hours. The order of the work, phase by phase. How you will fit around the building's use, for example school holidays or tenant appointments.]

4. People and supervision
[Who manages the contract and who supervises on site, with their qualifications and cards (for example SMSTS, SSSTS, CSCS). Number of operatives and trades. Which parts, if any, go to subcontractors and how you check them.]

5. How the work will be done
[Step by step, in order. For each step: what is done, with what plant, equipment and materials, and by whom.]

6. Health and safety
[The main hazards of this job and the controls for each, referring to your risk assessments. Permits needed (hot works, work at height, confined spaces). Asbestos information you will ask for before starting. Welfare and first aid arrangements. What happens in an emergency.]

7. Protecting occupants and the public
[Segregation, signage, safeguarding checks where needed (for example DBS for schools), dust and noise control, keeping exits clear.]

8. Environment and waste
[How waste is separated, stored and removed, and by which licensed carrier. Control of dust, noise and spills.]

9. Quality checks
[Who inspects the work, at what stages, against what standard. How defects are recorded and put right. What you hand over at the end: certificates, warranties, manuals.]

10. Communication
[Your named contact. How often you report progress and how. How you tell occupants about noisy or disruptive work. How complaints are handled.]""",
  "good": ["It names real people, real plant and real timings for this job.",
           "Every risk the buyer mentions in the tender documents is answered somewhere.",
           "It says how you will check your own work, not only how you will do it."]},
 {"slug": "risk-assessment-and-method-statement", "name": "Risk assessment and method statement (RAMS)",
  "title": "RAMS template: risk assessment and method statement",
  "desc": "A free RAMS template for small construction and maintenance firms: a risk assessment table and a short method statement to fill in for each job.",
  "when": "RAMS is the pair of documents most clients and main contractors ask for before you start on site, and many buyers ask for a sample with a tender. The risk assessment lists what could cause harm and what you do about it. The method statement sets out the safe order of work. Employers must assess risks by law, and those with five or more employees must write down the significant findings.",
  "use": ["Fill one in for each job. A generic RAMS that could describe any site is the most common reason they are sent back.",
          "Walk the site, or study the drawings and the client's information, before you write it.",
          "Brief the people doing the work and get them to sign that they have read it. Review it if the job changes."],
  "text": """RISK ASSESSMENT AND METHOD STATEMENT (RAMS)

Company: [name]                  Job: [title and address]
Client: [name]                   Dates of work: [from - to]
Prepared by: [name, job title]   Date: [date]     Review date: [date]

PART 1 - RISK ASSESSMENT

Rate each risk before and after your controls: Low, Medium or High.

Activity | Hazard | Who could be harmed | Risk before | Controls in place | Risk after | Who checks
[Access to roof] | [Fall from height] | [Operatives, people below] | [High] | [Scaffold with edge protection erected by a competent contractor and inspected weekly; exclusion zone below; no work in high winds] | [Low] | [Site supervisor]
[Drilling into walls] | [Disturbing asbestos] | [Operatives, occupants] | [High] | [Asbestos survey obtained and read before starting; stop work and report if suspect material is found] | [Low] | [Site supervisor]
[Next activity] | [...] | [...] | [...] | [...] | [...] | [...]

Hazards to consider for most jobs: work at height, asbestos, electricity and buried services, manual handling, dust and silica, noise and vibration, plant and vehicles, slips and trips, hazardous substances (COSHH), fire and hot works, lone working, members of the public, weather.

PART 2 - METHOD STATEMENT

1. Description of the work: [what, where, how long]
2. Supervision and competence: [supervisor's name and qualifications; operatives' cards and training]
3. Sequence of work: [numbered steps, in order, from arriving on site to leaving it clean]
4. Plant, tools and materials: [list, with inspection or test dates where they apply]
5. Personal protective equipment: [what is worn for which task]
6. Permits and isolations: [hot works, work at height, electrical isolation, confined spaces]
7. Protecting others: [barriers, signs, segregation from occupants and the public]
8. Emergency arrangements: [first aider, first aid kit, nearest A&E, fire assembly point, what to do if work must stop]
9. Waste: [how it is stored and removed]

PART 3 - BRIEFING RECORD

I have read and understood this RAMS and will work to it.
Name | Signature | Date""",
  "good": ["The controls are specific enough that a supervisor could check them on site.",
           "It reflects the client's own information: the asbestos register, site rules, hours of work.",
           "Everyone doing the work has signed the briefing record."],
  "note": "This is a starting structure, not health and safety advice. The Health and Safety Executive publishes free guidance and example risk assessments at hse.gov.uk."},
 {"slug": "social-value-statement", "name": "Social value statement",
  "title": "Social value statement template for small firms",
  "desc": "A free social value statement template for tenders: a commitments table, a delivery plan and reporting, sized for a small construction, maintenance or cleaning firm.",
  "when": "Many public tenders now carry a scored social value question, often worth around a tenth of the marks. Buyers want specific commitments for this contract, sized to its value and length, with a way to check you delivered them. A short, measurable plan from a small firm usually beats a long list of good intentions.",
  "use": ["Answer the theme the buyer asks about. If they name outcomes or measures, use their words.",
          "Offer only what you can deliver on a contract of this size, and say who is responsible for it.",
          "Give numbers and dates. Leave out company-wide policies unless the question asks for them."],
  "text": """SOCIAL VALUE STATEMENT

Contract: [contract title and reference]
Company: [name]          Prepared by: [name, job title]          Date: [date]

1. Our commitments for this contract

Commitment | Number | By when | Who is responsible | How we will show it
[Local people employed on the contract, living within (distance or area)] | [2] | [Month 1] | [Contracts manager] | [Postcode records]
[Apprentice or trainee weeks on this contract] | [26 weeks] | [Year 1] | [Director] | [Training provider records]
[Share of contract spend with suppliers in (area)] | [40%] | [Each quarter] | [Buyer] | [Supplier invoices]
[Work experience placements for (school or college)] | [2 one-week placements] | [Year 1] | [Site supervisor] | [School confirmation]
[Hours volunteered or work donated to (named community group)] | [16 hours] | [Year 1] | [Director] | [Group's confirmation]
[Waste diverted from landfill] | [90%] | [Each quarter] | [Site supervisor] | [Waste transfer notes]

2. How we will deliver them
[For each commitment, two or three sentences: who you will work with (name the college, supplier or group if you can), when it starts, and what you already do that shows you can deliver it.]

3. What we do already
[Short facts with numbers: where your staff live, apprentices trained in the last three years, local suppliers used, any accreditation such as the real Living Wage.]

4. Reporting
We will report progress against each commitment to [the contract manager] every [quarter], with the evidence listed above, and agree corrective action if any commitment falls behind.

5. Named lead
[Name, job title, phone, email]""",
  "good": ["Every commitment has a number, a date and a named person.",
           "The commitments are in proportion to the contract: a £60,000 job cannot carry three apprentices.",
           "It says how the buyer can check delivery."],
  "more": [("Social value in public construction tenders: what buyers ask for and how it is scored", "/guides/social-value-in-construction-tenders/")]},
 {"slug": "capability-statement", "name": "Capability statement",
  "title": "Capability statement template for contractors",
  "desc": "A free capability statement template for contractors: a two-page company profile buyers and main contractors can read in a minute, to copy or download.",
  "when": "A capability statement is a one or two page summary of what your firm does, for whom, and what proves it. Send it when you meet a buyer, apply to an approved contractor list, introduce yourself to a main contractor or answer a request for a company profile. It is the page people keep, so every line should be a fact.",
  "use": ["Keep it to two pages. Lead with the work you most want more of.",
          "Use figures: turnover band, staff, contract values, years, response times.",
          "Update the insurance and accreditation dates whenever they change. Out-of-date certificates are the first thing a buyer notices."],
  "text": """[COMPANY NAME]
[One line: what you do, for whom and where. For example: "Roofing repairs and replacement for schools and housing providers across Kent and Sussex."]

ABOUT US
[Three or four sentences. When the firm started, who owns and runs it, how many people it employs directly, where it is based and the area it covers.]

WHAT WE DO
- [Service 1, with typical job size]
- [Service 2]
- [Service 3]
- [Out-of-hours or emergency cover, if you offer it, with response times]

WHO WE WORK FOR
[Client types and three to five named clients, with their permission.]

RECENT CONTRACTS
[Client] - [what you did] - [value] - [dates]
[Client] - [what you did] - [value] - [dates]
[Client] - [what you did] - [value] - [dates]

OUR PEOPLE
[Directly employed staff and trades. Key qualifications and cards: SMSTS, SSSTS, CSCS, NVQ levels, Gas Safe, NICEIC, asbestos awareness. DBS-checked staff if you work in schools or homes.]

ACCREDITATIONS AND MEMBERSHIPS
[For example: CHAS or another SSIP scheme, Constructionline level, ISO 9001 / 14001 / 45001, TrustMark, trade body. Give certificate numbers and expiry dates.]

INSURANCE
Public liability: £[amount]     Employer's liability: £[amount]     Professional indemnity: £[amount, if held]
Insurer and renewal date: [details]

COMPANY DETAILS
Company number: [number]     VAT number: [number]     Turnover: £[amount or band]
Registered office: [address]

CONTACT
[Name, job title] | [Phone] | [Email] | [Website]""",
  "good": ["A buyer can see in ten seconds what you do and where.",
           "Past contracts carry a client, a value and a date.",
           "Insurance levels and accreditation are stated, because they decide whether you can be considered at all."],
  "more": [("The paperwork buyers ask for: a checklist", "/guides/tender-paperwork-checklist/"),
           ("Health and safety accreditations buyers accept", "/guides/health-and-safety-accreditations-for-tenders/")]},
 {"slug": "contract-case-study", "name": "Contract case study",
  "title": "Case study template for tenders: past contract examples",
  "desc": "A free case study template for tenders: how to write up a past contract as evidence of experience, with the headings evaluators look for.",
  "when": "Almost every tender asks for two or three examples of similar contracts from the last three to five years. Evaluators score them on how closely they match the work being bought and on whether you show a result. Keep a small library of these and adapt the closest ones for each bid.",
  "use": ["Pick examples closest to this contract in type of work, value and kind of client, even if they are not your biggest.",
          "Ask the client before you name them or give a referee.",
          "Put numbers on the result: finished on time, defects at handover, satisfaction scores, repeat work."],
  "text": """CASE STUDY: [short title, for example "Roof replacement at an occupied primary school"]

Client: [name]                          Location: [town, county]
Contract value: £[amount]               Dates: [start] to [finish]
Form of contract: [for example JCT Minor Works, NEC4, purchase order]
Our role: [main contractor / subcontractor to (name)]
Referee: [name, job title, email, phone - with their permission]

What the client needed
[Two or three sentences: the problem, the building, any constraints such as occupied premises, fixed dates or a tight budget.]

What we did
[The work itself, in order. Team size and who supervised. Which parts were done by your own staff.]

Challenges and how we handled them
[One or two real difficulties - weather, asbestos found, access, change of scope - and exactly what you did about each.]

Results
- Finished [on time / (number) days early] and [on budget / £(amount) under]
- [Number] defects at handover, all closed within [number] days
- [Health and safety record: for example no reportable accidents]
- [Client feedback, a score or a short quote with permission]
- [Repeat work or an extension that followed]

Why it is relevant to this tender
[One or two sentences linking it to the contract you are bidding for: same type of building, same kind of work, similar value, same way of working.]""",
  "good": ["It matches the tender: similar work, value and client type.",
           "It states a measurable result, not only that the job was done.",
           "It ends by saying why it is relevant, so the evaluator does not have to work it out."]},
 {"slug": "clarification-question", "name": "Clarification question",
  "title": "Tender clarification question template",
  "desc": "A free template for asking a buyer a clarification question during a tender: how to word it, where to send it and what to check first.",
  "when": "If something in the tender documents is unclear, missing or looks wrong, you can ask the buyer. Questions normally go through the tender portal's message system before a set deadline, and the buyer usually shares the question and answer with every bidder, without naming who asked.",
  "use": ["Check the clarification deadline on day one. It is often a week or more before the tender closes.",
          "Read the documents and the published questions and answers first, in case it has been answered.",
          "Ask one question per message, give the document and clause, and keep anything commercially sensitive about your own bid out of it."],
  "text": """Subject: Clarification question - [tender reference] - [contract title]

Tender reference: [reference]
Lot: [number and name, if any]
Document and clause: [for example "Specification, section 4.2, page 17"]

Question:
[Quote the words that are unclear, then ask the question in one or two sentences.]

[If it helps: "We read this as (your interpretation). Please confirm, or advise the correct reading."]

Why it matters to our bid:
[One sentence, for example "It affects the quantity we price for" or "It decides which accreditation certificate we submit".]

Thank you.
[Name, job title]
[Company]
[Email and phone]

Common things worth asking about
- Quantities, drawings or schedules that do not agree with each other
- Whether TUPE applies and when staff information will be issued
- Site visit dates, access and parking
- Whether an equivalent accreditation is accepted
- Whether prices should include or exclude VAT, and how inflation is treated
- Word limits, and whether attachments count towards them""",
  "good": ["It points to the exact document and clause.",
           "It can be answered in a sentence.",
           "It does not reveal how you plan to bid."]},
 {"slug": "tender-feedback-request", "name": "Tender feedback request",
  "title": "Tender feedback request template: asking why you lost",
  "desc": "A free template for asking a public buyer for feedback on a tender you did not win, and what to do with the answer.",
  "when": "For most contracts above the thresholds, a public buyer must send every bidder an assessment summary before it publishes the award notice, showing your scores and how they compare with the winner's. Below the thresholds there is no such duty, and the feedback you receive can be thin. In either case you can ask for more, and most buyers will answer a short, polite request.",
  "use": ["Send it within a few days of the result, to the contact named in the award letter or through the portal.",
          "Ask for specifics you can act on. Do not argue the result in the same message.",
          "Keep the answers with your bid records, and change your standard answers where the same weakness comes up twice."],
  "text": """Subject: Request for feedback - [tender reference] - [contract title]

Dear [name],

Thank you for letting us know the outcome of the tender above. We were unsuccessful on this occasion and would like to improve our future bids to [buyer's name].

We would be grateful for feedback on the following:

1. Our score for each quality question, and the score of the winning tender for the same question, if you are able to share it.
2. For the questions where we lost most marks, what a stronger answer would have included.
3. How our price compared with the winning tender and with the range of prices received.
4. Whether any part of our submission was unclear, incomplete or missing.
5. Whether you expect similar work to be tendered in the next 12 months, and how we can make sure we hear about it.

A short written reply or a ten-minute call would both be very welcome.

Thank you for your time.

Yours sincerely,
[Name, job title]
[Company]
[Email and phone]""",
  "good": ["It is short and asks for things the buyer can answer from its scoring sheets.",
           "It asks what a better answer would look like, not only for the scores.",
           "It ends by asking about future work, which keeps the relationship open."],
  "more": [("How public sector tenders are scored", "/guides/how-tenders-are-scored/")]},
]

COPY_JS = ('<script>document.querySelectorAll("[data-copy]").forEach(function(b){b.addEventListener("click",function(){'
           'var t=document.getElementById(b.getAttribute("data-copy")).textContent;'
           'function done(){var o=b.textContent;b.textContent="Copied";setTimeout(function(){b.textContent=o},1600)}'
           'if(navigator.clipboard){navigator.clipboard.writeText(t).then(done)}else{var r=document.createRange();'
           'r.selectNodeContents(document.getElementById(b.getAttribute("data-copy")));var s=getSelection();s.removeAllRanges();s.addRange(r);'
           'document.execCommand("copy");done()}})});</script>')
STYLE = ('<style>pre.template{white-space:pre-wrap;word-break:break-word;font:14px/1.6 ui-monospace,Menlo,Consolas,monospace;'
         'background:#fff;border:1px solid var(--line);border-left:3px solid var(--amber);border-radius:8px;padding:18px 20px;margin:12px 0 10px}'
         '.template-actions{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 22px}</style>')


def word_file(t: dict) -> str:
    """The template as a file Word opens: plain HTML with a .doc name."""
    return ('<html><head><meta charset="utf-8"><title>' + html.escape(t["name"]) + '</title></head>'
            '<body style="font-family:Calibri,Arial,sans-serif;font-size:11pt">'
            + "".join(f"<p>{html.escape(line) or '&nbsp;'}</p>" for line in t["text"].split("\n")) + '</body></html>')


def write(b, base: str, cfg: dict, out: Path) -> list[str]:
    hub = [("Home", "/"), ("Free tender templates", "/templates/")]
    paths = []
    for t in T:
        path = f"/templates/{t['slug']}/"
        d = out / "templates" / t["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{t['slug']}-template.doc").write_text(word_file(t))
        crumbs = hub + [(t["name"], path)]
        others = [o for o in T if o["slug"] != t["slug"]]
        more = (t.get("more") or []) + [("Writing a tender response that scores well", "/guides/writing-a-tender-response-that-scores-well/")]
        body = (b.HEADER + STYLE + '<main id="main" class="doc">' + content.trail(crumbs)
                + f'<h1>{html.escape(t["title"])}</h1>'
                + f'<p class="lede dark">{html.escape(t["when"])}</p>'
                + '<h2>How to use it</h2><ul>' + "".join(f"<li>{html.escape(x)}</li>" for x in t["use"]) + '</ul>'
                + '<h2>The template</h2><p class="fine">Replace everything in square brackets, and delete the lines that do not apply.</p>'
                + f'<pre class="template" id="tpl">{html.escape(t["text"])}</pre>'
                + '<div class="template-actions"><button type="button" class="btn dark" data-copy="tpl">Copy the template</button>'
                + f'<a class="btn outline" href="{path}{t["slug"]}-template.doc" download>Download as a Word file</a></div>'
                + '<h2>What a good one does</h2><ul>' + "".join(f"<li>{html.escape(x)}</li>" for x in t["good"]) + '</ul>'
                + (f'<p class="fine">{html.escape(t["note"])}</p>' if t.get("note") else '')
                + '<h2>Related</h2><ul>' + "".join(f'<li><a href="{p}">{html.escape(x)}</a></li>' for x, p in more)
                + "".join(f'<li><a href="/templates/{o["slug"]}/">{html.escape(o["name"])} template</a></li>' for o in others[:4]) + '</ul>'
                + '<p class="fine">Free to use and adapt for your own bids. It is a starting point, not legal or health and safety advice: the tender documents always come first.</p>'
                + '</main>' + COPY_JS)
        ld = content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, crumbs)}) + content.ld_script({
            "@context": "https://schema.org", "@type": "Article", "headline": t["title"], "description": t["desc"], "dateModified": UPDATED,
            "author": {"@type": "Organization", "name": "Noticehawk"}, "publisher": {"@type": "Organization", "name": "Noticehawk"}})
        (d / "index.html").write_text(b.page(base, cfg, path, f"{t['title']} | Noticehawk", t["desc"], body, ld))
        paths.append(path)
    items = "".join(f'<li><a href="/templates/{t["slug"]}/">{html.escape(t["name"])}</a><br><span class="muted">{html.escape(t["desc"])}</span></li>' for t in T)
    d = out / "templates"
    (d / "index.html").write_text(b.page(
        base, cfg, "/templates/", "Free tender templates for construction firms | Noticehawk",
        "Free templates for the documents small construction, maintenance and cleaning firms write when they bid: cover letter, method statement, RAMS, social value, capability statement and more.",
        b.HEADER + '<main id="main" class="doc">' + content.trail(hub) + '<h1>Free tender templates</h1>'
        '<p class="lede dark">The documents small construction, maintenance and cleaning firms are asked to write when they bid for public work, '
        'as templates to copy or download. Each one says when buyers ask for it and what a good version does.</p>'
        f'<ul class="guides">{items}</ul>'
        '<p>Want the answers written for you? See <a href="/bid-writing/">bid writing</a>. Deciding whether to bid at all? Try the free '
        '<a href="/tools/bid-or-no-bid/">bid or no bid calculator</a>.</p></main>',
        content.ld_script({"@context": "https://schema.org", **content.crumbs_ld(cfg, hub)})))
    return ["/templates/"] + paths
