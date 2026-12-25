"""Checks a built site for faults a visitor would hit: links and buttons that lead nowhere, template text left
showing, and pages about a tender or subcontract work that are missing the sign-up, bid writing or pricing help.
Usage: python audit.py [dist]. Prints a report and exits 1 if anything needs fixing.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

SITE = "https://noticehawk.co.uk"


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.ids: list[str] = []
        self.assets: list[str] = []
        self.forms: list[dict] = []
        self.noindex = False
        self.title = ""
        self.description = ""
        self._in_title = False
        self._skip = 0
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        if a.get("name") and tag == "a":
            self.ids.append(a["name"])
        if tag == "a" and "href" in a:
            self.links.append((a["href"] or "", bool(a.get("id"))))
        if tag in ("script", "img") and a.get("src"):
            self.assets.append(a["src"])
        if tag == "link" and a.get("rel") in ("stylesheet", "icon", "manifest", "apple-touch-icon") and a.get("href"):
            self.assets.append(a["href"])
        if tag == "form":
            self.forms.append(a)
        if tag == "meta" and a.get("name") == "robots" and "noindex" in (a.get("content") or ""):
            self.noindex = True
        if tag == "meta" and a.get("name") == "description":
            self.description = a.get("content") or ""
        if tag == "title":
            self._in_title = True
        if tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.text.append(data)


def target(dist: Path, path: str) -> Path | None:
    """The file a site path is served from, or None if there is none."""
    path = unquote(path)
    p = dist / path.lstrip("/")
    if path.endswith("/"):
        p = p / "index.html"
    if p.is_file():
        return p
    if (p / "index.html").is_file():
        return p / "index.html"
    return None


def kind(path: str) -> str:
    parts = [x for x in path.strip("/").split("/") if x]
    if not parts:
        return "home"
    if parts[0] == "tender" and len(parts) == 2:
        return "tender"
    if parts[0] == "subcontract-work" and len(parts) == 2:
        return "board-post"
    if parts[0] == "tenders":
        return "tender-list"
    if parts[0] in ("contracts", "renewals", "frameworks", "this-week", "buyers", "suppliers", "insights", "reports", "example-alert"):
        return parts[0] + ("-item" if len(parts) > 1 else "")
    if parts[0] == "guides" and len(parts) == 2:
        return "guide"
    if parts[0] == "glossary" and len(parts) == 2:
        return "template"
    if parts[0] == "templates" and len(parts) == 2:
        return "template"
    if parts[0] == "tools" and len(parts) == 2:
        return "tool"
    return parts[0]


# What each kind of page must offer. Checked only on pages search engines may show (not noindex).
# Judged on the page's own content (between <main> and the footer), not the menu, which carries these links everywhere.
SIGNUP = ("a sign-up form", lambda h: 'id="signup"' in h or 'id="quick-signup"' in h)
BID = ("the bid writing offer", lambda h: 'class="bid-box"' in h or 'id="bid-writing"' in h)
PRICE = ("pricing help", lambda h: 'href="/tools/bid-pricing-worksheet/"' in h)
NEEDS = {
    "home": [SIGNUP, BID],
    "tender": [SIGNUP, PRICE],           # bid writing is checked separately: it is left off when the tender closes within 4 days
    "board-post": [SIGNUP, BID, PRICE],
    "tender-list": [SIGNUP, BID, PRICE],
    "contracts": [SIGNUP], "contracts-item": [SIGNUP, BID, PRICE],
    "renewals": [SIGNUP], "renewals-item": [SIGNUP, BID],
    "frameworks": [SIGNUP], "frameworks-item": [SIGNUP],
    "this-week": [SIGNUP, BID],
    "buyers": [SIGNUP], "buyers-item": [SIGNUP, BID],
    "suppliers": [SIGNUP], "suppliers-item": [SIGNUP],
    "insights": [SIGNUP], "insights-item": [SIGNUP],
    "reports-item": [SIGNUP],
    "guide": [SIGNUP, BID],
    "tool": [SIGNUP, BID],
    "template": [SIGNUP, BID, PRICE],
    "subcontract-work": [SIGNUP],
    "example-alert": [SIGNUP, BID],
}
LEFTOVER = re.compile(r"\$[a-z_]{3,}\b|\{[a-z_]+\}|\bundefined\b|\bNaN\b|£None|£nan|\[\[|\]\]")


def audit(dist: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = defaultdict(list)
    pages: dict[str, tuple[Page, str]] = {}
    for f in sorted(dist.rglob("*.html")):
        rel = "/" + str(f.relative_to(dist)).replace("index.html", "")
        h = f.read_text(errors="replace")
        p = Page()
        p.feed(h)
        pages[rel] = (p, h)
    ids = {rel: set(p.ids) for rel, (p, _) in pages.items()}

    for rel, (p, h) in pages.items():
        k = kind(rel)
        for dup in sorted({i for i in p.ids if p.ids.count(i) > 1}):
            found["duplicate id on a page"].append(f"{rel} #{dup}")
        if not p.title.strip():
            found["no title"].append(rel)
        if not p.noindex and not p.description.strip() and rel.endswith("/"):
            found["no description"].append(rel)
        words = " ".join(p.text)
        for m in sorted(set(LEFTOVER.findall(words))):
            found["template text showing"].append(f"{rel}: {m}")
        for src in p.assets:
            u = urlsplit(src)
            if u.scheme or src.startswith("//") or src.startswith("data:"):
                continue
            if not target(dist, u.path):
                found["missing file"].append(f"{rel} -> {src}")
        for form in p.forms:
            if form.get("id") in ("signup", "quick-signup") and not (form.get("action") or "").startswith("https://"):
                found["sign-up form with nowhere to send"].append(rel)
            if form.get("id") == "bid-form" and not (form.get("data-api") and form.get("data-pay")):
                found["bid form not connected"].append(rel)
        for href, has_id in p.links:
            if href in ("", "#"):
                if not has_id:              # a link with an id is filled in by the page's script
                    found["empty link"].append(rel)
                continue
            if href.startswith(("mailto:", "tel:", "javascript:")):
                if href.startswith("mailto:") and "@" not in href:
                    found["broken email link"].append(f"{rel} -> {href}")
                continue
            u = urlsplit(href)
            if u.scheme and u.netloc not in ("noticehawk.co.uk", "www.noticehawk.co.uk"):
                continue
            path = u.path or rel
            if not path.startswith("/"):
                path = rel.rsplit("/", 1)[0] + "/" + path
            if path.startswith(("/functions/", "/cdn-cgi/")):
                continue
            t = target(dist, path)
            if not t:
                found["link to a page that does not exist"].append(f"{rel} -> {href}")
                continue
            if u.fragment:
                trel = "/" + str(t.relative_to(dist)).replace("index.html", "")
                if trel in ids and u.fragment not in ids[trel]:
                    found["link to a part of a page that does not exist"].append(f"{rel} -> {href}")
        if p.noindex:
            continue
        main = h[h.find("<main"):h.rfind("<footer")] if "<main" in h else h
        if k == "tender" and "Read the full notice and bid" not in main:
            continue                        # a closed tender: nothing left to price or bid for
        for name, ok in NEEDS.get(k, []):
            if not ok(main):
                found[f"{k} page without {name}"].append(rel)
        if k == "tender" and 'class="bid-box"' not in main:
            m = re.search(r"Bids close (\d+ \w+ \d{4})", h)
            found["open tender page without bid writing (fine if it closes within 4 days)"].append(f"{rel} {m.group(1) if m else ''}")

    sm = dist / "sitemap.xml"
    if sm.exists():
        for loc in re.findall(r"<loc>([^<]+)</loc>", sm.read_text()):
            path = urlsplit(loc).path
            t = target(dist, path)
            if not t:
                found["sitemap lists a page that does not exist"].append(path)
            elif pages.get(path, (Page(),))[0].noindex:
                found["sitemap lists a page marked noindex"].append(path)
    found["_pages"] = [str(len(pages))]
    return found


def main() -> int:
    dist = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    found = audit(dist)
    total = found.pop("_pages")[0]
    soft = {k for k in found if "fine if" in k}
    hard = {k: v for k, v in found.items() if k not in soft}
    print(f"Checked {total} pages.")
    for k, v in sorted(found.items(), key=lambda kv: -len(kv[1])):
        print(f"\n{k}: {len(v)}")
        show = v if "does not exist" in k or "nowhere" in k or "template" in k else v[:12]
        for x in show:
            print("  ", x)
        if len(v) > len(show):
            print(f"   ... and {len(v) - len(show)} more")
    if not found:
        print("No faults found.")
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
