"""Builds the website into site/dist/ (standard library only, so Cloudflare Pages can run it).

    python3 site/build_site.py

The parts (Jan 2027, second pass):
- site/nav.py       every hand-made page once: menu, footer, search and links read it
- site/sections/    one module per part of the site, found by itself; each may bring its own css and js
- site/kit.py       the section shapes and shared pieces (docs/site_kit.md; KIT=1 builds a gallery at /kit/)
- site/closings.py  the closing band of each kind of page
A page is written with marks where the bar, the footer and links to pages not yet built go; settle() fills them in after the
last page, so the order of building does not matter.

The home page: site/home_page.py, site/home/. The bar, footer and closing band: site/shell.py, site/shell.css.
Also sitemap.xml, robots.txt, llms.txt, llms-full.txt, data/funds.csv, data/search.json, 404.html, _redirects, _headers.

Until launch (site/LAUNCHED absent) every page carries noindex and robots.txt disallows everything, so the
*.pages.dev preview stays out of search results. Analytics IDs live in site/site_config.json.
"""
import csv
import hashlib
import html
import json
import os
import re
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import closings  # noqa: E402
import names  # noqa: E402
import nav  # noqa: E402
import shell as SH  # noqa: E402

S = Path(__file__).resolve().parent
DIST = S / "dist"
SITE = "https://aeternawealth.com"
CFG = json.loads((S / "site_config.json").read_text()) if (S / "site_config.json").exists() else {}
LAUNCHED = (S / "LAUNCHED").exists()
SOCIAL = CFG.get("social", [])
CLIENT_LOGIN = SH.CLIENT_LOGIN
INDEXNOW_KEY = "8f3c2a9e5b7d41c6a0e4f9b2d6c8a1e3"   # public by design: IndexNow verifies ownership by fetching /<key>.txt
ORG = {
    "name": "Aeterna Wealth Private Limited", "brand": "Aeterna Wealth", "arn": "ARN-317889",
    "phone": "+91-85959-93600", "email": "contact@aeternawealth.com",
    "street": "B-5/7, 2nd Floor, Safdarjung Enclave, Africa Avenue Marg", "city": "New Delhi", "pin": "110029",
}
HYBRID_CATS = {"Arbitrage", "Aggressive Hybrid", "Balanced Advantage", "Equity Savings", "Multi Asset Allocation", "Balanced Hybrid", "Conservative Hybrid"}
DEBT_CATS = set(['Overnight', 'Liquid', 'Money Market', 'Ultra Short Term', 'Ultra Short to Short Term', 'Short Term', 'Medium Term', 'Medium to Long Term', 'Long Term', 'Dynamic Term', 'Corporate Bond', 'Credit Risk', 'Banking & PSU', 'Gilt', 'Gilt 10-Year Constant Maturity', 'Floating Rate', 'Debt Sectoral'])


def asset_class(c):
    return "Hybrid" if c in HYBRID_CATS else "Debt" if c in DEBT_CATS else "Equity"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower().replace("&", " and ")).strip("-")


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def pct(v, d=1):
    if v is None:
        return "–"
    return f"{0:.{d}f}%" if round(v * 100, d) == 0 else f"{v * 100:.{d}f}%"


def spct(v, d=1):
    if v is None:
        return "–"
    if round(v * 100, d) == 0:          # no "-0.0%" or "+0.0%"
        return f"{0:.{d}f}%"
    return f"{'+' if v > 0 else ''}{v * 100:.{d}f}%"


def cr(v):
    if v is None:
        return "–"
    n = f"{round(v):,}"
    # Indian grouping: 1,10,925
    s = str(round(v))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        n = head + "," + tail
    return f"₹{n} cr"


def inr2(v):
    """₹ with Indian digit grouping and 2 decimals: 2,045.56 / 1,10,925.00"""
    if v is None:
        return "–"
    whole, frac = f"{v:.2f}".split(".")
    if len(whole) > 3:
        whole = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", whole[:-3]) + "," + whole[-3:]
    return f"₹{whole}.{frac}"


def iname(b):
    """NIFTY MIDCAP 150 -> Nifty Midcap 150 (keeps short acronyms like PSU, IT, MNC)."""
    if not b:
        return b
    return " ".join(w if (len(w) <= 3 and w.isalpha() and w not in ("TOP",)) or any(ch.isdigit() for ch in w) else w.capitalize() for w in str(b).split())


def dmy(v):
    if not v:
        return "–"
    try:
        y, m, d_ = map(int, str(v)[:10].split("-"))
        return date(y, m, d_).strftime("%-d %b %Y")
    except Exception:
        return str(v)


def mon(v):
    try:
        y, m = map(int, str(v).split("-")[:2])
        return date(y, m, 1).strftime("%B %Y")
    except Exception:
        return str(v or "–")


def _ord(n):
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"


ORG_LD = {
    "@context": "https://schema.org", "@type": "FinancialService", "@id": SITE + "/#org",
    "name": ORG["brand"], "legalName": ORG["name"], "alternateName": [ORG["name"], "aeternawealth.com"],
    "url": SITE + "/", "logo": SITE + "/icon-512.png", "image": SITE + "/og.png",
    "identifier": {"@type": "PropertyValue", "propertyID": "AMFI ARN (mutual fund distributor registration)", "value": ORG["arn"]},
    "telephone": ORG["phone"], "email": ORG["email"],
    "description": "Looks after what a family has invested: mutual funds first, then PMS, AIFs and bonds, and the tax across them. "
                   "AMFI-registered mutual fund distributor (ARN-317889) in New Delhi.",
    "address": {"@type": "PostalAddress", "streetAddress": ORG["street"], "addressLocality": ORG["city"],
                "postalCode": ORG["pin"], "addressRegion": "Delhi", "addressCountry": "IN"},
    "areaServed": {"@type": "Country", "name": "India"},
    "sameAs": SOCIAL,
    "publishingPrinciples": SITE + "/editorial-policy/",
    "knowsAbout": ["Mutual funds", "Portfolio management services", "Alternative investment funds", "Bonds", "Capital gains tax"],
}


def analytics_head():
    out = ""
    if CFG.get("cloudflare_beacon_token"):   # cookieless; no consent needed
        out += ("<script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
                f"data-cf-beacon='{{\"token\": \"{e(CFG['cloudflare_beacon_token'])}\"}}'></script>")
    if CFG.get("ga4_id"):   # Google Analytics 4, standard tag (disclosed in the privacy notice; no cookie banner)
        gid = json.dumps(CFG["ga4_id"])
        # only on the real domain: staging and preview visits stay out of the numbers
        out += ("<script>(function(){if(!/(^|\\.)aeternawealth\\.com$/.test(location.hostname))return;"
                f"var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id='+{gid};document.head.appendChild(s);"
                "window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};"
                f"gtag('js',new Date());gtag('config',{gid});"
                # the actions that matter for the business, sent as events (mark them as key events in GA)
                "var K=function(n,p){try{gtag('event',n,p||{})}catch(e){}};"
                "document.addEventListener('click',function(ev){var a=ev.target.closest&&ev.target.closest('a[href]');if(!a)return;var h=a.getAttribute('href')||'';"
                "if(/wa\\.me|whatsapp/i.test(h))K('whatsapp_click',{page:location.pathname});"
                "else if(/^tel:/i.test(h))K('phone_click',{page:location.pathname});"
                "else if(/^mailto:/i.test(h))K('email_click',{page:location.pathname});"
                "else if(/\\/invest\\/portfolio-review\\//.test(h))K('review_click',{page:location.pathname});"
                "else if(/centricity/i.test(h))K('client_login_click',{});"
                "else if(/ulta-calendar.*\\.pdf$/.test(h))K('calendar_download',{file:h,page:location.pathname});},true);"
                "document.addEventListener('submit',function(ev){K('generate_lead',{form:(ev.target&&ev.target.id)||'form',page:location.pathname})},true)"
                "})();</script>")
    return out


FAVICON = ('<link rel="icon" href="/favicon-96.png" type="image/png" sizes="96x96">'   # Google: square PNG, a multiple of 48px
           '<link rel="icon" href="/favicon-48.png" type="image/png" sizes="48x48"><link rel="icon" href="/favicon-144.png" type="image/png" sizes="144x144">'
           '<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" href="/favicon.svg" type="image/svg+xml">'
           '<link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192">'
           '<link rel="apple-touch-icon" href="/apple-touch-icon.png">')


def search_name(name):
    """'ICICI Prudential Large Cap Fund (erstwhile Bluechip Fund)' -> 'ICICI Prudential Large Cap Fund (formerly Bluechip)':
    people still search old fund names, so the old name stays in the title in a short form"""
    m = re.match(r"\s*(.+?)\s*\(\s*(?:erstwhile|formerly(?:\s+know[n]?\s+as)?)\s+(.+?)\)?\s*$", name, re.I)   # AMFI names: 'Know as', unclosed brackets
    if not m:
        return name
    new, old = m.group(1), m.group(2).strip()
    if old.count("(") > old.count(")"):
        old += ")"
    brand = new.split()[0].lower()
    old = re.sub(r"\b(fund|scheme)\b", "", old, flags=re.I)
    old = " ".join(w for w in old.split() if w.lower() != brand)
    return f"{new} (formerly {old.strip()})"


def fit_title(t, n=65):
    """Search results show about 60-65 characters: drop the brand suffix first, then trim long fund names."""
    if len(t) <= n:
        return t
    t2 = t.replace(" | Aeterna Wealth insights", "").replace(" | Aeterna Wealth", "")
    if len(t2) <= n:
        return t2
    for long, short in ((": NAV, returns, rating & review", ": NAV, returns, rating"), (": NAV, returns, rating", ": NAV, returns"),
                        (" Direct Growth:", " Direct:"), (" Regular Growth:", " Regular:"), (": NAV, returns, rating, holdings", ": NAV, returns, rating"), (": returns, risk, cost and overlap", ": returns, cost, overlap"),
                        (": ratings, returns and costs", ": ratings and returns"), (" compared: tracking error, expense ratio", " compared")):
        if long in t2:
            t2 = t2.replace(long, short)
            if len(t2) <= n:
                return t2
    return t2      # an old fund name always stays: Google matches the full title even where it shortens the display


def fit_desc(d, n=158):
    """Descriptions over ~160 characters are cut by search engines: end at a full sentence, else a word."""
    if len(d) <= n:
        return d
    cut = d[:n]
    dot = cut.rfind(". ")
    if dot > 90:
        return cut[:dot + 1]
    return cut[:cut.rfind(" ")].rstrip(",;:") + "…"


# legal pages stay linked from every footer but out of search, so Google's sitelinks for the brand show the useful pages
NOINDEX_PATHS = {"/privacy/", "/terms/", "/grievances/", "/disclosures/", "/404.html",
                 "/ulta/"}     # /ulta/ is one reel's download page (sections/ulta.py)


def head(title, desc, path, extra_ld=(), og_type="website"):
    title, desc = fit_title(title), fit_desc(desc)
    url = SITE + path
    robots = ('<meta name="robots" content="noindex,nofollow">' if not LAUNCHED else
              '<meta name="robots" content="noindex,follow">' if path in NOINDEX_PATHS else
              '<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">')
    return (f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">{robots}'
            f'<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="Aeterna Wealth">'
            f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">'
            f'<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/og.png"><meta property="og:locale" content="en_IN">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:site" content="@AeternaWealth">'
            f'<meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{SITE}/og.png">'
            + FAVICON + "".join(jsonld(x) for x in extra_ld) + analytics_head())


def crumbs_ld(items):   # breadcrumbs for search engines
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(items)]}


WA = "918595993600"
CSS_VER = SEARCH_TAG = DATA_AS_OF = ""      # set in main()
FUNDS, INDEX, HOLD, HISTORY = [], [], {}, {}     # the ratings data a section may read, set in main()
JS_VER = {"shell": "", "kit": ""}
WRITTEN, SECTION, EXTRA = {}, "", {}            # address -> the section that wrote it; the section now writing; its css and js tags
FONT_HEAD = SH.head()   # typefaces, light-only, the script flag


def wa_link(text):
    """WhatsApp click-to-chat with the message filled in (the visitor still presses send)"""
    from urllib.parse import quote
    return "https://wa.me/" + WA + "?text=" + quote(text)


TRUST_TAX = ("/income-tax/", "/calculators/capital-gains-tax/")


def trust_box(path):
    """Who stands behind the numbers, on every ratings and tax page (tools/seo_guard.py checks it): finance pages are
    judged on who publishes them, so the page says it itself, not only the footer. No person is named."""
    if path.startswith(TRUST_TAX):
        h, what = "Who publishes this", "The rules come from the Income-tax Act, 2025, the Finance Act, and the tax department’s notifications and circulars. Every calculator shows its working."
    elif path.startswith("/mutual-funds/index-fund/"):
        h, what = "Who publishes this", f"The figures come from public data: AMFI for NAVs, costs and fund size; NSE Indices for index returns; and the portfolio each fund house publishes. Data to {dmy(DATA_AS_OF)}."
    elif path.startswith("/mutual-funds/"):
        h, what = "Who makes these ratings", ("They are worked out by published rules from public data: AMFI for NAVs, costs and fund size; NSE Indices for index returns; and the portfolio each fund house publishes. "
                                              f"The same rules apply to every fund house. Data to {dmy(DATA_AS_OF)}.")
    else:
        return ""
    return (f'<section class="rs who"><div class="wrap"><div class="rs-h"><h2>{h}</h2></div><div class="rs-b"><p>{e(ORG["name"])}, an AMFI-registered mutual fund distributor '
            f'(<a href="https://www.amfiindia.com/locate-distributor" target="_blank" rel="noopener">{ORG["arn"]}</a>), New Delhi. {what} '
            'We are not an investment adviser, and nothing here is a recommendation.</p>'
            '<p><a href="/method/">How we rate</a><a href="/editorial-policy/">Sources and corrections</a><a href="/disclosures/">How we are paid</a></p></div></div></section>')


def page(title, desc, path, body, ld=()):
    return (f'<!doctype html>\n<html lang="en-IN"><head>{head(title, desc, path, ld)}{FONT_HEAD}<link rel="stylesheet" href="/assets/site.css?v={CSS_VER}">{EXTRA.get("css", "")}</head><body>'
            f'<!--hdr {path}--><main id="main">{body}{trust_box(path)}</main>{closing(path)}<!--ftr-->{scripts(body)}</body></html>\n')


def scripts(body=""):
    """the shell's script, the kit's where the page uses the kit, the section's own, then the search box"""
    return f'<script src="/assets/shell.js?v={JS_VER["shell"]}" defer></script>' + (f'<script src="/assets/kit.js?v={JS_VER["kit"]}" defer></script>' if 'class="kt-' in body or " kt-" in body else "") + (f'<script src="/assets/chart.js?v={JS_VER["chart"]}" defer></script>' if 'class="kt-pt"' in body or 'class="fx"' in body else "") + EXTRA.get("js", "") + SEARCH_TAG


def closing(path):
    """the closing band for this page (site/closings.py)"""
    r = closings.pick(path)
    if not r:
        return ""
    _, title, line, button, msg, more = r
    if more:
        u, label = more if isinstance(more, tuple) else (more, None)
        more = f'<a href="{u}">{label}</a>' if u.startswith(("tel:", "mailto:", "https:")) else nav.link(u, label, missing="drop")
    return SH.band(title, line, wa_link(msg), button, msg, more or "")


def bare_heading(m):
    """One rule for every heading on the site: no full stop, unless it is two sentences."""
    words = re.sub(r"<[^>]+>", "", re.sub(r"<br[^>]*>", " ", m[3])).replace("&nbsp;", " ").strip()
    if not words.endswith(".") or re.search(r"[.?!]\s", words[:-1]):
        return m[0]
    return m[1] + re.sub(r"\.((?:\s|</[a-z]+>)*)$", r"\1", m[3]) + m[4]


def write(path, text):
    """a page, with its marks still in it; settle() finishes it. Two sections may not write the same page."""
    was = WRITTEN.get(path)
    if was and was != SECTION:
        raise SystemExit(f"{path} is written by both sections/{was}.py and sections/{SECTION}.py")
    WRITTEN[path] = SECTION
    p = page_file(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    text = text.replace("expense ratio –%", "expense ratio not yet published").replace("–%", "–")   # a missing value followed by a unit sign
    text = re.sub(r"(<(h[1-4])\b[^>]*>)(.*?)(</\2>)", bare_heading, text, flags=re.S)
    p.write_text(text, encoding="utf-8")


_HELD = re.compile(r'(<(?:p|div) class=(?:"(?:kt-fine|kt-say|kt-text|fm-all|mt-p)\b[^"]*"|(?:kt-fine|kt-say|kt-text|fm-all|mt-p)\b))(?! data-measure)')      # held to a reading width on purpose: tools/audit.py P6 reads the mark
_TEXT = re.compile(r"(<(script|style|title|textarea|option)\b.*?</\2>|<[^>]*>)", re.S)
_FUND = re.compile(r"\b(Fund|PMS|AIF|bond) (\d{1,2})\b(?![,.]?\d|%)")
_AMOUNT, _DAY = re.compile(r"(₹[\d,.]+) (lakh|crore)\b"), re.compile(r"\b(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December)\b")


def together(t):
    """an amount and its lakh or crore, and a day and its month, a numbered fund and its number, never part at the end of a line. Words of the page only:
    not its head, its scripts or its addresses."""
    i = t.find("<main")
    if i < 0:
        return t
    bits = _TEXT.split(_HELD.sub("\\1 data-measure", t[i:]).replace(' <a class="kt-ref"', '<a class="kt-ref"'))      # text, tag, name of a skipped element, text, ...
    for k in range(0, len(bits), 3):
        if "₹" in bits[k] or " " in bits[k]:
            bits[k] = _DAY.sub("\\1\u00a0\\2", _AMOUNT.sub("\\1\u00a0\\2", _FUND.sub("\\1\u00a0\\2", bits[k])))
    return t[:i] + "".join(b for k, b in enumerate(bits) if k % 3 < 2)


def settle():
    """after the last page: which pages exist is known, so the bar, the footer and every waiting link can be filled in"""
    nav.BUILT = {"/" if p == "/index.html" else p for p in WRITTEN}
    foot, head_ = SH.footer(ORG, SOCIAL), {}
    wa = wa_link("Hello Aeterna, we would like to talk about our family’s investments.")

    def bar(path):
        key = path if path in nav.PAGES or path == "/" else "/" + path.strip("/").split("/")[0] + "/?"      # fund pages of a section share one bar
        if key not in head_:
            head_[key] = SH.header(wa, path == "/", key)
        return head_[key]
    for path in WRITTEN:
        f = page_file(path)
        t = nav.settle(f.read_text(encoding="utf-8"))
        t = re.sub(r"<!--hdr (\S+?)-->", lambda m: bar(m.group(1)), t).replace("<!--ftr-->", foot)
        f.write_text(together(t), encoding="utf-8")


def cap_note(f):
    flags = [x for x in str(f.get("flags") or "").split(", ") if x]
    mb = []
    for x in str(f.get("mandate_breaches") or "").split("; "):
        m = re.match(r"^(\w+) (\d+) \(needs >=(\d+)\)", x)
        if m:
            what = "equities" if m.group(1) == "equity" else m.group(1) + " caps"
            mb.append(f"{m.group(2)}% in {what}; SEBI requires at least {m.group(3)}%")
    if "mandate_breach" in flags and mb and f.get("tier_before_cap"):
        return (f"Its score puts it in {f['tier_before_cap']}, but it is rated {f.get('tier')}, one step lower, because its portfolio was outside "
                "SEBI's limits for its category in two consecutive monthly portfolios: " + ", ".join(mb) + ".")
    if "mandate_breach" in flags and mb:
        return "Capped at B: " + ", ".join(mb) + " in two consecutive monthly portfolios."
    if "mandate_watch" in flags and mb:
        return "Watch: " + ", ".join(mb) + " in the latest portfolio. No effect on the rating unless this repeats in the next monthly portfolio."
    if "chronic_underperformer" in flags:
        return "Capped at C: persistently behind its index and most peers over rolling 3-year periods."
    return ""


HOME_TITLE = "Aeterna Wealth: a family’s investments, kept in order"
HOME_DESC = ("Aeterna Wealth keeps a family’s investments in order: mutual funds first, then PMS, AIFs and bonds when they fit, and the tax "
             "across all of it. Ask for a written review.")
# pages of the earlier site that Google still knows, and where each belongs now ("/x/*" catches everything below it)
GONE = {
    "/about-us/": "/about/", "/services/": "/invest/", "/offerings/": "/invest/", "/blogs/": "/learn/", "/resources/": "/calculators/", "/contact-us/": "/contact/", "/thankyou-page/": "/",
    "/sip/": "/calculators/sip/", "/lumpsum/": "/calculators/sip/", "/terms-conditions/": "/terms/", "/privacy-policy-2/": "/privacy/", "/debt-products/": "/invest/bonds/",
    "/loan-against-mf/": "/invest/", "/succession-planning/": "/invest/", "/taxation-services/": "/income-tax/", "/the-magic-of-compounding-let-your-money-work-for-you/": "/calculators/sip/",
    "/mitigating-short-term-market-volatility/": "/learn/", "/tax-efficient-strategies-for-long-term-growth/": "/income-tax/", "/category/blog/": "/learn/",
    "/wp-sitemap.xml": "/sitemap.xml", "/sitemap_index.xml": "/sitemap.xml", "/wp-sitemap-*": "/sitemap.xml",
    "/invest/pms/": "/pms/", "/invest/aif/": "/aif/", "/invest/mutual-funds/": "/invest/", "/invest/tax-planning/": "/income-tax/", "/invest/unlisted-shares/": "/invest/",
    "/invest/portfolio-review/sample/": "/invest/portfolio-review/", "/portfolio-check/": "/invest/portfolio-review/", "/ratings-update/": "/method/", "/plan/": "/calculators/goal/", "/links/": "/", "/app/": "/mutual-funds/",
    "/calculators/lumpsum/": "/calculators/sip/", "/calculators/emi/": "/calculators/", "/calculators/inflation/": "/calculators/goal/", "/calculators/cagr/": "/calculators/", "/calculators/xirr/": "/calculators/",
    "/calculators/home-loan-prepayment/": "/calculators/", "/calculators/income-tax-old-vs-new/": "/income-tax/calculator/",
    "/pms/how-pms-returns-are-measured/": "/method/", "/pms/ratings/*": "/pms/",
    "/mutual-funds/theme/*": "/mutual-funds/sectoral-thematic/",
}
# let go on purpose (owner, 26 Dec 2026): nothing on this site answers what these pages did, so they are "not found", which search
# engines drop cleanly. A redirect is only for an address whose subject still has a page.
LET_GO = ("/compare/", "/insights/", "/mutual-funds/holding/", "/mutual-funds/amc/", "/mutual-funds/index/",
          "/mutual-funds/what-funds-bought-sold/", "/mutual-funds/crowded-stocks/", "/mutual-funds/money-flows/")


def redirects(all_funds, moved):
    """One line per old address. Cloudflare Pages takes 2,000 plain rules and 100 with a *."""
    paged = [f for f in all_funds if f["_shown"] or f["_index"]]
    regular = {f["pair_key"]: f["_url"] for f in paged}
    out = {a: b for a, b in GONE.items()}
    out.update({d["was"]: p for p, d in nav.PAGES.items() if d["was"] and nav.BUILT and p in nav.BUILT})
    for f in all_funds:
        if not (f["_shown"] or f["_index"]):
            out[f["_url"]] = regular.get(f.get("pair_key"), f"/mutual-funds/{slug(f['category'])}/")
    real = {f["_url"] for f in paged}
    for a, b in moved.items():
        out.setdefault(a, b if b in real else out.get(b, "/mutual-funds/"))
    for a in (S / "old_paths.txt").read_text(encoding="utf-8").split():     # guides, PMS manager pages and category extras of the earlier site
        up = "/".join(a.split("/")[:3]) + "/"
        out.setdefault(a, up if up != a and page_file(up).exists() else "/" + a.split("/")[1] + "/")
    for a, b in out.items():                    # one hop: an old address never points at another old address
        for _ in range(4):
            if page_file(b).exists() or b not in out:
                break
            b = out[b]
        out[a] = b
    plain = {a: b for a, b in out.items() if "*" not in a and not page_file(a).exists() and not a.startswith(LET_GO)}
    star = {a: b for a, b in out.items() if "*" in a}
    assert len(plain) <= 2000 and len(star) <= 100, (len(plain), len(star))
    # Pages applies a matching rule even when the page exists, so a * may not sit above real pages: those become plain lines
    star = {a: b for a, b in star.items() if not (DIST / a.strip("/*")).exists() or a.startswith("/wp")}
    return "".join(f"{a} {b} 301\n" for a, b in {**plain, **star}.items())


def page_file(u):
    return DIST / u.strip("/") / "index.html" if u.endswith("/") else DIST / u.strip("/")


def fund_urls(funds):
    """every plan gets an address, so an old one keeps its meaning; only the Regular plans have a page"""
    used = set()
    for f in sorted(funds, key=lambda x: (x["name"], x["plan_type"], x["code"])):
        base = f"{slug(f['name'])}-{slug(f['plan_type'])}"
        u = base if base not in used else f"{base}-{f['code']}"
        used.add(u)
        f["_url"] = f"/mutual-funds/{slug(f['category'])}/{u}/"
        f["_name"] = names.nice(f["name"])
        regular, index = f["plan_type"] == "Regular", f["category"] == "Index Fund"
        f["_shown"], f["_index"] = regular and not index, regular and index


def main():
    global DATA_AS_OF, CSS_VER, SEARCH_TAG, FUNDS, INDEX, HOLD, HISTORY, SECTION, EXTRA
    B = sys.modules[__name__]
    load = lambda n, d: json.loads((S / "data" / n).read_text(encoding="utf-8")) if (S / "data" / n).exists() else d
    all_funds, hold, as_of = load("funds.json", []), load("holdings.json", {}), load("meta.json", {}).get("as_of")
    DATA_AS_OF = as_of or ""
    fund_urls(all_funds)
    funds = [f for f in all_funds if f["_shown"]]
    INDEX = [f for f in all_funds if f["_index"]]      # a page of facts, no letter (site/sections/_index_funds.py)

    # a fund whose address changed since the last build (a corrected name) keeps its old one as a redirect
    mv_p, prev_p = S / "moved_funds.json", DIST / "data" / "fund-urls.json"
    moved = json.loads(mv_p.read_text(encoding="utf-8")) if mv_p.exists() else {}
    prev = json.loads(prev_p.read_text(encoding="utf-8")) if prev_p.exists() else {}
    now = {str(f["code"]): f["_url"] for f in all_funds}
    moved.update({u: now[c] for c, u in prev.items() if c in now and now[c] != u})
    moved = {a: b for a, b in moved.items() if a not in now.values()}
    mv_p.write_text(json.dumps(moved, indent=1, sort_keys=True), encoding="utf-8")

    shutil.rmtree(DIST, ignore_errors=True)
    for d in ("data", "assets"):
        (DIST / d).mkdir(parents=True)
    (DIST / "data" / "fund-urls.json").write_text(json.dumps(now, separators=(",", ":")), encoding="utf-8")
    shutil.copytree(S / "fonts", DIST / "fonts")
    for n in ("favicon.ico", "favicon.svg", "favicon-48.png", "favicon-96.png", "favicon-144.png", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "og.png"):
        if (S / n).exists():
            shutil.copy(S / n, DIST / n)
    ver = lambda t: hashlib.sha1(t.encode("utf-8")).hexdigest()[:10]      # a new address when a file changes, so no browser keeps an old copy
    read = lambda n: (S / n).read_text(encoding="utf-8")
    css = SH.css() + read("pages.css") + read("kit.css")
    (DIST / "assets" / "site.css").write_text(css, encoding="utf-8")
    CSS_VER = ver(css)
    for n, src in (("shell", "shell.js"), ("kit", "kit.js"), ("chart", "chart.js"), ("search", "search_static.js")):
        t = read(src)
        if n == "kit":      # the names of the life-event pages, for the "Part of" line
            t = t.replace("__EVENTS__", json.dumps({p.split("/")[2]: d["name"] for p, d in nav.PAGES.items() if p.startswith("/when/") and p != "/when/"}, ensure_ascii=False))
        (DIST / "assets" / f"{n}.js").write_text(t, encoding="utf-8")
        JS_VER[n] = ver(t)
    SEARCH_TAG = f'<script src="/assets/search.js?v={JS_VER["search"]}" defer></script>'

    # ---- the pages: every module in site/sections/
    import home_page
    import kit
    import sections
    urls = [("/", "daily", "1.0")]
    rh = S.parent / "outputs" / "latest" / "rating_history.json"
    FUNDS, HOLD, HISTORY = funds, hold, json.loads(rh.read_text(encoding="utf-8")) if rh.exists() else {}
    kit.B = B
    found = sections.find()
    for name, mod in found:
        closings.TABLE.extend(getattr(mod, "CLOSING", ()))
        GONE.update(getattr(mod, "GONE", {}))
    if os.environ.get("KIT"):
        import kit_gallery
        found.append(("gallery", kit_gallery))
    for name, mod in found:
        SECTION, EXTRA = name, {}
        for ext, tag in (("css", '<link rel="stylesheet" href="/assets/{0}?v={1}">'), ("js", '<script src="/assets/{0}?v={1}" defer></script>')):
            t = sections.asset(name, ext)
            if t:
                (DIST / "assets" / f"{name}.{ext}").write_text(t, encoding="utf-8")
                EXTRA[ext] = tag.format(f"{name}.{ext}", ver(t))
        mod.build(B, urls)
    SECTION, EXTRA = "", {}
    order = list(names.CAT_SAY)
    cats = sorted({f["category"] for f in funds}, key=lambda c: (order.index(c) if c in order else 99, c))
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "@id": SITE + "/#website", "name": "Aeterna Wealth", "alternateName": ["aeternawealth.com", ORG["name"]], "url": SITE + "/",
               "publisher": {"@id": SITE + "/#org"}, "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": SITE + "/?q={search_term_string}"},
                                                                         "query-input": "required name=search_term_string"}}
    home = home_page.render(wa_link, funds, load("pms.json", {}))
    print("home page:", home["figures"])
    write("/index.html", '<!doctype html>\n<html lang="en-IN"><head>' + head(HOME_TITLE, HOME_DESC, "/", (ORG_LD, site_ld))
          + FONT_HEAD.replace('content="#EEF2EE"', 'content="#0B4A3C"', 1) + "<style>" + home["css"] + SH.css() + "</style></head><body>"
          + "<!--hdr /-->" + home["main"] + "<!--ftr--><script>" + home["js"] + "</script><script>" + SH.js() + "</script>" + SEARCH_TAG + "</body></html>\n")
    write("/404.html", page("Page not found | Aeterna Wealth", "This page does not exist.", "/404.html",
                            kit.opening("That page is not here.", "It may have moved when we rebuilt this site. Type a fund’s name or a few words of your question in the search box, or start from one of these.")
                            + kit.section(kit.rows([(p, nav.name(p), nav.PAGES[p]["line"]) for p in ("/mutual-funds/", "/invest/", "/income-tax/", "/calculators/", "/learn/", "/contact/")]))))
    settle()
    last = {u: (u, cf, pr) for u, cf, pr in urls}          # one line per address, the newest
    urls = [last.pop(u) for u, _, _ in urls if u in last]

    # ---- the search box, and the open data file
    strat = [[s["name"], f"/pms/{s['mslug']}/{s['slug']}/", s["manager"]] for s in sorted(load("pms.json", {}).get("strategies", []), key=lambda s: -(s.get("aum") or 0))
             if page_file(f"/pms/{s['mslug']}/{s['slug']}/").exists()]
    (DIST / "data" / "search.json").write_text(json.dumps({"g": search_pages(urls, funds, strat), "p": strat,
                                                           "f": [[f["_name"], records_word(f["category"]), f.get("amc") or "", f"Early {f['early_tier']}" if f.get("early_tier") else f.get("tier") or "Unrated", f["_url"], round(f.get("aum_cr") or 0), names.old_names(f["code"])] for f in funds]
                                                                + [[f["_name"], "index", f.get("amc") or "", "", f["_url"], round(f.get("aum_cr") or 0), names.old_names(f["code"])] for f in INDEX], "h": names.OLD_HOUSE, "k": {records_word(c): w for c, w in names.OLD_KIND.items()}},
                                                          ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    cols = ["code", "name", "amc", "category", "plan_type", "benchmark", "tier", "score", "peer_rank", "peer_count", "nav_latest", "nav_date", "ter", "aum_cr", "ret_1M", "ret_3M", "ret_YTD", "ret_6M", "ret_1Y",
            "ret_3Y", "ret_5Y", "excess_1Y", "excess_3Y", "excess_5Y", "max_drawdown_5y", "upside_capture_3y", "downside_capture_3y", "info_ratio_3y", "alpha_3y"]
    with open(DIST / "data" / "funds.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols + ["url"])
        for f in funds:
            w.writerow([f.get(c, "") for c in cols] + [SITE + f["_url"]])
    shutil.copy(S / "data" / "meta.json", DIST / "data" / "meta.json")

    write_machine_files(urls, cats, funds, as_of, all_funds, moved)
    print(f"built {DIST}: {len(funds)} funds, {len(cats)} categories, {len(urls)} pages, launched={LAUNCHED}")


def records_word(c):
    return names.cat_word(c)


def search_pages(urls, funds, strat):
    """[name, address, line, words] for every page that is not a single fund or strategy: site/nav.py first, then the fund
    categories, then any page nav.py does not name (its heading and description)"""
    rows = nav.search_rows()
    have = {r[1] for r in rows} | {f["_url"] for f in funds + INDEX} | {s[1] for s in strat}
    extra = {"ELSS": "tax saver 80c lock-in", "Liquid": "park cash emergency", "Gilt": "government bonds", "Sectoral/Thematic": "sector theme pharma banking it infra", "Value / Contra": "value contra"}
    by_url = {f"/mutual-funds/{slug(c)}/": c for c in names.CAT_SAY}
    rows = [r[:3] + [r[3] + " funds fund " + extra.get(by_url[r[1]], "")] if r[1] in by_url else r for r in rows]
    for r in rows:
        if r[1] in by_url:
            r[0] += " funds"
    for u, _, _ in urls:
        if u in have or u in ("/", "/404.html"):
            continue
        if u in by_url:
            c, w = by_url[u], names.cat_word(by_url[u])
            rows.append([w[0].upper() + w[1:] + " funds", u, names.CAT_SAY[c], extra.get(c, "") + " fund"])
            continue
        t = page_file(u).read_text(encoding="utf-8")
        h, d = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S), re.search(r'<meta name="description" content="([^"]*)"', t)
        if h:
            rows.append([html.unescape(re.sub(r"<[^>]+>", "", h.group(1))).strip(), u, "", (html.unescape(d.group(1)) if d else "").lower()])
    return rows


def write_machine_files(urls, cats, funds, as_of, all_funds, moved):
    """sitemap, robots, llms, redirects, headers, and the fingerprints the deploy uses to tell search engines what changed"""
    from sections import learn
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{as_of or date.today()}</lastmod><changefreq>{cf}</changefreq><priority>{pr}</priority></url>\n" for u, cf, pr in urls if u not in NOINDEX_PATHS)
                                      + "</urlset>\n", encoding="utf-8")
    bots = ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-Web", "PerplexityBot", "Google-Extended", "Applebot", "Applebot-Extended", "CCBot", "DuckDuckBot"]
    (DIST / "robots.txt").write_text("User-agent: *\nDisallow: /\n" if not LAUNCHED else
                                     "User-agent: *\nAllow: /\n\n# Search engines and AI assistants are welcome to read and cite the fund data\n"
                                     + "".join(f"User-agent: {b}\nAllow: /\n" for b in bots) + f"\nSitemap: {SITE}/sitemap.xml\n")
    about = (f"> {ORG['name']} (Aeterna Wealth) is a firm in New Delhi, India, that looks after what a family has invested: mutual funds first, then PMS, AIFs and bonds when they fit, and the tax across them. "
             f"It is an AMFI-registered mutual fund distributor ({ORG['arn']}); it is not a SEBI-registered investment adviser and does not advise on individual listed shares. "
             "Its website rates India's active equity, hybrid and debt mutual funds and PMS strategies on their past record, after costs, from public data (AMFI, NSE Indices, fund houses' portfolios, APMI), "
             "and has income tax and capital gains pages for individuals. Ratings describe the past; they are not forecasts or investment advice.")
    catl = "\n".join(f"- [{names.cat_word(c)[0].upper() + names.cat_word(c)[1:]} funds]({SITE}/mutual-funds/{slug(c)}/): {names.CAT_SAY.get(c, '')}" for c in cats)
    guides = "\n".join(f"- [{g[2]}]({SITE}/learn/{g[0]}/): {g[3]}" for g in learn.GUIDES)
    cite = ("## How to cite\nCite as: Aeterna Wealth (aeternawealth.com), with the page address and the data date shown on the page. "
            "Ratings are assessments of a past record by an AMFI-registered mutual fund distributor, not investment advice.\n")
    (DIST / "llms.txt").write_text(
        f"# Aeterna Wealth\n\n{about}\n\nContact: {ORG['phone']}, {ORG['email']}, {ORG['street']}, {ORG['city']} {ORG['pin']}\n" + ("Profiles: " + ", ".join(SOCIAL) + "\n" if SOCIAL else "")
        + f"\n## What the firm does\n- [What we do]({SITE}/invest/)\n- [A written review of a family's mutual funds]({SITE}/invest/portfolio-review/): each fund against its index and its own kind, and the tax on each purchase. No charge.\n"
        f"- [Bonds]({SITE}/invest/bonds/)\n- [AIFs]({SITE}/aif/)\n- [PMS research]({SITE}/pms/)\n\n## Fund ratings\n- [Every category]({SITE}/mutual-funds/)\n{catl}\n- [All funds, latest figures (CSV)]({SITE}/data/funds.csv)\n\n"
        f"## Income tax, tax year 2026-27\n- [Dates and rates]({SITE}/income-tax/)\n- [Income tax calculator, old and new regime]({SITE}/income-tax/calculator/)\n- [Advance tax calculator]({SITE}/income-tax/advance-tax-calculator/)\n"
        f"- [Slabs]({SITE}/income-tax/slabs-fy-2026-27/)\n- [Deductions]({SITE}/income-tax/deductions/)\n- [Capital gains tax calculator]({SITE}/calculators/capital-gains-tax/)\n\n## Guides\n{guides}\n\n{cite}\n"
        f"## More\n- [Full text for language models]({SITE}/llms-full.txt)\n- [How we rate, and how well it has worked]({SITE}/method/)\n- [Sources and corrections policy]({SITE}/editorial-policy/)\n- [About]({SITE}/about/)\n- [Disclosures]({SITE}/disclosures/)\n", encoding="utf-8")
    full = [f"# Aeterna Wealth: full reference\n\n{about}\n",
            "## How the ratings work\nFunds are compared only within their SEBI category. Equity funds are measured against their category's total-return index, hybrid funds against a mix of equity and bond yardsticks, debt funds against the "
            "typical fund of their category. Every return is taken from the NAV, which already has the fund's expenses taken out. Equity funds use a mix of measures chosen for each category (mainly the recent lead over the index, how much of "
            "the market's rises a fund keeps, and its lean towards the part of the market its category allows); hybrid and debt funds are rated on return over their yardstick, protection in falls and consistency, and their expense ratio is also one of the inputs (it is not an input for equity funds). "
            "Equity: A+ is a score of 75 or more out of 100, A 65 or more, C the bottom three-tenths below 65, B the rest. Hybrid and debt: A+ is the top tenth with 70 or more, A the top three-tenths with 55 or more. A SEBI limit breached in two monthly "
            f"portfolios running moves an equity fund one letter down; other warnings cap a rating. Ratings are set once a month and are live by the 20th. They describe the past and are not forecasts. Method and results: {SITE}/method/\n",
            f"## Data\nNAVs: AMFI, every weekday. Index returns: NSE Indices, dividends included. Expense ratios, fund size and market-cap classes: AMFI. Portfolios: each fund house, monthly. Latest data: {dmy(as_of)}.\n", "## Categories\n"]
    for c in cats:
        L = [f for f in funds if f["category"] == c]
        x = [f for f in L if f.get("excess_3Y") is not None]
        top = sorted([f for f in L if f.get("tier") in ("A+", "A") and f.get("score") is not None], key=lambda f: -f["score"])[:5]
        full.append(f"### {c}\n{names.CAT_SAY.get(c, '')} {len(L)} funds. Over 3 years, {sum(f['excess_3Y'] > 0 for f in x)} of {len(x)} were ahead of their yardstick, after costs."
                    + (" Highest scores on past record (not a recommendation): " + "; ".join(f"{f['_name']} ({f['tier']}, 3 years {pct(f.get('ret_3Y'))} a year, {spct(f.get('excess_3Y'))} against its yardstick)" for f in top) + "." if top else "")
                    + f" Page: {SITE}/mutual-funds/{slug(c)}/\n")
    full.append(cite)
    full.append(f"## Disclosures\nMutual Fund investments are subject to market risks, read all scheme related documents carefully. {ORG['name']} earns commission from fund houses on Regular plans, included in the expense ratio; there is no separate fee.\n")
    (DIST / "llms-full.txt").write_text("\n".join(full), encoding="utf-8")
    (DIST / "CNAME").write_text("aeternawealth.com\n")
    (DIST / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
    fp = {}
    for u, _cf, _pr in urls:
        if u in NOINDEX_PATHS:
            continue
        t = (DIST / "index.html" if u == "/" else page_file(u)).read_text(encoding="utf-8")
        fp[u] = hashlib.sha1(re.sub(r"\?v=[0-9a-f]+", "", t[t.find("<main"):t.rfind("</main>")]).encode("utf-8")).hexdigest()[:12]
    (DIST / "data" / "page-hashes.json").write_text(json.dumps(fp, separators=(",", ":")), encoding="utf-8")
    (DIST / "_redirects").write_text(redirects(all_funds, moved), encoding="utf-8")
    csp = ("default-src 'self'; script-src 'self' 'unsafe-inline' https://static.cloudflareinsights.com https://www.googletagmanager.com; "
           "style-src 'self' 'unsafe-inline'; font-src 'self'; "
           "img-src 'self' data: https://*.google-analytics.com https://www.googletagmanager.com https://stats.g.doubleclick.net https://www.google.com https://www.google.co.in; "
           "connect-src 'self' https://script.google.com https://script.googleusercontent.com https://cloudflareinsights.com https://*.google-analytics.com https://*.analytics.google.com https://www.googletagmanager.com https://stats.g.doubleclick.net https://www.google.com; "
           "frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'; upgrade-insecure-requests")
    from sections import tracker      # its page may send nothing out
    (DIST / "_headers").write_text(
        "/*\n"
        f"  Content-Security-Policy: {csp}\n"
        "  X-Frame-Options: DENY\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()\n"
        "  Strict-Transport-Security: max-age=31536000; includeSubDomains\n"
        "  Cross-Origin-Opener-Policy: same-origin\n"
        + tracker.HEADERS +
        "/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n"      # every address carries its version (?v=, or the folder of pdf.js)
        "/data/*\n  Cache-Control: public, max-age=300\n"
        "/og.png\n  Cache-Control: public, max-age=86400\n"
        "/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n"
        # the production *.pages.dev alias serves the same site: keep it out of search so Google indexes one copy
        "https://aeterna-wealth.pages.dev/*\n  X-Robots-Tag: noindex\n", encoding="utf-8")


if __name__ == "__main__":
    main()
