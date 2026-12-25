"""Every internal link on the built site: does it land on a real page, directly?

    python tools/link_audit.py [site/dist]

Reports: links to pages that do not exist (404), links that go through a redirect (should point at the final page),
links into a hash view of the home page (/#..., none exist since Jan 2027), and #anchors that are missing on the target page. Exit code 1 if any link is broken.

Menu check (30 Nov 2026): every link in the site header must be a real, indexable page reached directly: no #hash
view, no redirect, no 404, no noindex (except /disclosures/, kept for compliance). Exit code 1 if not.
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

DIST = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "site/dist")


def page_exists(path):
    p = path.split("#")[0].split("?")[0]
    if not p.startswith("/"):
        return True
    f = DIST / p.lstrip("/")
    return (f / "index.html").exists() if p.endswith("/") else f.exists() or (f / "index.html").exists()


def menu_problems(red):
    """The header menu is on every page, so it carries the most internal-link weight: it must point at real pages."""
    out = []
    home = DIST / "index.html"
    if not home.exists():
        return ["no home page built"]
    for src in (home, next(DIST.glob("mutual-funds/*/index.html"), home)):
        s = src.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r'<header class="[^"]*\bsite\b[^"]*"[^>]*>(.*?)</header>', s, re.S)
        if not m:
            out.append(f"{src}: no header"); continue
        for u in re.findall(r'href="([^"]+)"', m.group(1)):
            if u.startswith("http"):
                continue
            if "#" in u:
                out.append(f"{u}: a #hash link (Google ignores everything after #, so it counts as a link to {u.split('#')[0] or '/'})")
            elif u in red or u.rstrip("/") in red:
                out.append(f"{u}: goes through a redirect")
            elif not page_exists(u):
                out.append(f"{u}: no such page")
            elif u not in ("/disclosures/",):
                t = DIST / u.lstrip("/") / "index.html" if u.endswith("/") else None
                if t and t.exists() and re.search(r'<meta name="robots" content="noindex', t.read_text(encoding="utf-8", errors="ignore")):
                    out.append(f"{u}: page is noindex")
    return sorted(set(out))


def main():
    red, shadow = {}, []
    rf = DIST / "_redirects"
    if rf.exists():
        for ln in rf.read_text().splitlines():
            a = ln.split()
            if len(a) >= 2:
                red[a[0]] = a[1]
                if page_exists(a[0]) and "*" not in a[0]:
                    shadow.append(a[0])
                if not page_exists(a[1]):
                    shadow.append(f"{a[0]} -> {a[1]} (no such page)")
    ids = {}
    broken, via, spa, anchors = defaultdict(set), defaultdict(set), defaultdict(set), defaultdict(set)
    pages = list(DIST.rglob("*.html"))
    hrefs = {}
    for f in pages:
        h = f.read_text(encoding="utf-8", errors="ignore")
        rel = "/" + str(f.relative_to(DIST)).replace("index.html", "")
        ids[rel] = set(re.findall(r'\sid=["\']([^"\']+)["\']', h))
        body = re.sub(r"<script\b.*?</script>", "", h, flags=re.S)
        hrefs[rel] = set(re.findall(r'href=["\'](/[^"\'\s]*)["\']', body))
    for src, hs in hrefs.items():
        for u in hs:
            if u.startswith("//"):
                continue
            path, _, frag = u.partition("#")
            path = path.split("?")[0] or "/"
            if path == "/" and frag:
                spa[u].add(src)
                continue
            if path in red or path.rstrip("/") in red:
                via[f"{u} -> {red.get(path) or red.get(path.rstrip('/'))}"].add(src)
                continue
            if not page_exists(path):
                broken[u].add(src)
                continue
            if frag and path.endswith("/") and path in ids and frag not in ids[path] and not frag.startswith(":~"):
                anchors[u].add(src)
    def show(title, d, n=40):
        print(f"\n== {title}: {len(d)} distinct links")
        for u, s in sorted(d.items(), key=lambda x: -len(x[1]))[:n]:
            print(f"  {u}  ({len(s)} pages, e.g. {sorted(s)[0]})")
    print(f"{len(pages)} pages, {sum(len(v) for v in hrefs.values())} internal links")
    show("BROKEN (no such page)", broken)
    show("Through a redirect", via)
    show("Into a hash view of the home page", spa)
    show("Missing #anchor on the target page", anchors)
    print(f"\n== Redirect rules that hide a real page, or lead nowhere: {len(shadow)}", *shadow[:10], sep="\n  ")
    mp = menu_problems(red)
    print(f"\n== Menu (header) links that are not direct, indexable pages: {len(mp)}")
    for x in mp:
        print("  " + x)
    return 1 if broken or mp or via or spa or anchors or shadow else 0


if __name__ == "__main__":
    sys.exit(main())
