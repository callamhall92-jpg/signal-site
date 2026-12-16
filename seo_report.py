"""Search checks across every built page: titles, descriptions, headings, canonicals, structured data, images.
Prints a summary and examples. Report only; it never fails the build."""
import collections, json, re, sys
from html.parser import HTMLParser
from pathlib import Path


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.desc, self.canonical, self.h1, self.imgs_no_alt, self.ld, self.noindex = "", None, None, 0, 0, [], False
        self._t = self._ld = False
        self.words = 0
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title": self._t = True
        if tag == "meta" and a.get("name") == "description": self.desc = a.get("content") or ""
        if tag == "meta" and a.get("name") == "robots" and "noindex" in (a.get("content") or ""): self.noindex = True
        if tag == "link" and a.get("rel") == "canonical": self.canonical = a.get("href")
        if tag == "h1": self.h1 += 1
        if tag == "img" and not a.get("alt") and a.get("alt") != "": self.imgs_no_alt += 1
        if tag == "script" and a.get("type") == "application/ld+json": self._ld = True
        if tag in ("script", "style"): self._skip += 1

    def handle_endtag(self, tag):
        if tag == "title": self._t = False
        if tag == "script": self._ld = False
        if tag in ("script", "style") and self._skip: self._skip -= 1

    def handle_data(self, d):
        if self._t: self.title += d
        elif self._ld:
            try:
                x = json.loads(d); items = x if isinstance(x, list) else x.get("@graph", [x])
                self.ld += [i.get("@type") for i in items if isinstance(i, dict)]
            except Exception:
                self.ld.append("INVALID")
        elif not self._skip: self.words += len(d.split())


def main(dist):
    dist = Path(dist); pages = {}
    for f in dist.rglob("index.html"):
        p = P(); p.feed(f.read_text(errors="ignore"))
        if p.noindex: continue
        pages["/" + str(f.parent.relative_to(dist)).replace(".", "").strip("/") + "/" if f.parent != dist else "/"] = p
    n = len(pages); issues = collections.defaultdict(list)
    for path, p in pages.items():
        t = p.title.strip()
        if not t: issues["no title"].append(path)
        elif len(t) > 65: issues["title over 65 chars"].append(f"{path} ({len(t)})")
        elif len(t) < 25: issues["title under 25 chars"].append(f"{path} ({t})")
        if not p.desc: issues["no meta description"].append(path)
        elif len(p.desc) > 165: issues["description over 165 chars"].append(f"{path} ({len(p.desc)})")
        elif len(p.desc) < 70: issues["description under 70 chars"].append(path)
        if p.h1 != 1: issues[f"h1 count not 1"].append(f"{path} ({p.h1})")
        if not p.canonical: issues["no canonical"].append(path)
        if p.imgs_no_alt: issues["images without alt"].append(path)
        if "INVALID" in p.ld: issues["invalid JSON-LD"].append(path)
        if not p.ld: issues["no structured data"].append(path)
        if p.words < 200: issues["under 200 words"].append(f"{path} ({p.words})")
    for label, key in (("duplicate titles", "title"), ("duplicate descriptions", "desc")):
        c = collections.defaultdict(list)
        for path, p in pages.items():
            v = (getattr(p, key) or "").strip()
            if v: c[v].append(path)
        for v, ps in c.items():
            if len(ps) > 1: issues[label].append(f"{len(ps)}x {v[:70]!r}: {', '.join(ps[:3])}")
    types = collections.Counter(t for p in pages.values() for t in set(p.ld))
    print(f"SEO REPORT: {n} indexable pages")
    print("structured data types:", dict(types.most_common()))
    for k, v in sorted(issues.items(), key=lambda kv: -len(kv[1])):
        print(f"\n## {k}: {len(v)}")
        for x in v[:12]: print("  ", x)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "dist"))
