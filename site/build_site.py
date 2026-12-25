"""Builds the website into site/dist/ (standard library only, so Cloudflare Pages can run it).

    python3 site/build_site.py

One small site (Jan 2027), every page drawn from one pattern:
- /                                     the home page                         site/home_page.py, site/home/
- /mutual-funds/, /<category>/, /<fund>/ fund ratings, Regular plans          site/records.py
- /pms/, /pms/<manager>/<strategy>/      PMS research                         site/pms_records.py
- /invest/, /aif/, /learn/, /calculators/, /about/, /method/ and the policies site/company.py
- /income-tax/                          tax pages and calculators            site/tax_*.py
The bar, footer and closing band: site/shell.py. Styles: site/shell.css + site/pages.css.
Also sitemap.xml, robots.txt, llms.txt, llms-full.txt, data/funds.csv, data/search.json, 404.html, _redirects, _headers.

Until launch (site/LAUNCHED absent) every page carries noindex and robots.txt disallows everything, so the
*.pages.dev preview stays out of search results. Analytics IDs live in site/site_config.json.
"""
import csv
import hashlib
import html
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import names  # noqa: E402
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
                "else if(/centricity/i.test(h))K('client_login_click',{});},true);"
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
NOINDEX_PATHS = {"/privacy/", "/terms/", "/grievances/", "/disclosures/", "/404.html"}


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
CSS_VER = SEARCH_TAG = HEADER = DATA_AS_OF = ""      # set in main()
FONT_HEAD = SH.head()   # typefaces, light-only, the script flag


def wa_link(text):
    """WhatsApp click-to-chat with the message filled in (the visitor still presses send)"""
    from urllib.parse import quote
    return "https://wa.me/" + WA + "?text=" + quote(text)


def site_header(home=False):
    """the menu bar (site/shell.py)"""
    return SH.header(wa_link("Hello Aeterna, we would like to talk about our family's investments."), home)


def footer():
    return SH.footer(ORG, SOCIAL)


TRUST_TAX = ("/income-tax/", "/calculators/capital-gains-tax/")


def trust_box(path):
    """Who stands behind the numbers, on every ratings and tax page (tools/seo_guard.py checks it): finance pages are
    judged on who publishes them, so the page says it itself, not only the footer. No person is named."""
    if path.startswith(TRUST_TAX):
        h, what = "Who publishes this", "The rules come from the Income-tax Act, 2025, the Finance Act, and the tax department’s notifications and circulars. Every calculator shows its working."
    elif path.startswith("/mutual-funds/"):
        h, what = "Who makes these ratings", ("They are worked out by published rules from public data: AMFI for NAVs, costs and fund size; NSE Indices for index returns; and the portfolio each fund house publishes. "
                                              f"The same rules apply to every fund house. Data to {dmy(DATA_AS_OF)}.")
    else:
        return ""
    return (f'<section class="rs who"><div class="wrap"><div class="rs-h"><h2>{h}</h2></div><div class="rs-b"><p>{e(ORG["name"])}, an AMFI-registered mutual fund distributor '
            f'(<a href="https://www.amfiindia.com/locate-distributor" target="_blank" rel="noopener" style="margin:0;padding:0">{ORG["arn"]}</a>), New Delhi. {what} '
            'We are not an investment adviser, and nothing here is a recommendation.</p>'
            '<p><a href="/method/">How we rate</a><a href="/editorial-policy/">Sources and corrections</a><a href="/disclosures/">How we are paid</a></p></div></div></section>')


def page(title, desc, path, body, ld=()):
    return (f'<!doctype html>\n<html lang="en-IN"><head>{head(title, desc, path, ld)}{FONT_HEAD}<link rel="stylesheet" href="/assets/site.css?v={CSS_VER}"></head><body>'
            f'{HEADER}<main id="main">{body}{trust_box(path)}</main>{closing(path)}{footer()}{SEARCH_TAG}{SH.JS}</body></html>\n')


def closing(path):
    """One question and one action at the foot of every page: the home page's own ending, matched to what the page is about.
    The legal pages have none."""
    if path in NOINDEX_PATHS or path in ("/editorial-policy/", "/contact/", "/invest/portfolio-review/"):
        return ""
    sample = ("/invest/portfolio-review/", "What the review looks like")
    if path.startswith("/pms/"):
        return SH.band("Is a PMS right for this money?", "Tell us what the money is for and what you already hold. We tell you whether a PMS adds something your funds do not.",
                       wa_link("Hello Aeterna, we would like to talk about PMS."), "Ask us", ("/pms/", "All PMS research"))
    if path.startswith("/income-tax/") or path == "/calculators/capital-gains-tax/":
        return SH.band("Would the dates change your tax?", "When you redeem often matters as much as what you redeem. Send us your holdings and we work out the tax, purchase by purchase.",
                       wa_link("Hello Aeterna, we have a question about tax on our investments."), "Ask us", sample)
    if path.startswith("/calculators/"):
        return SH.band("A number is a start. Who looks after it?", "Tell us what the money is for and when you need it. We write your first page and look after it all year.",
                       wa_link("Hello Aeterna, we would like to start investing."), "Talk to us", sample)
    if path.startswith(("/mutual-funds/", "/method/")):
        return SH.band("Which of these are in your almirah?", "Send us the statement that lists every mutual fund in your name. We review each fund against its index and its peers, and write down what to keep, what to change and when.",
                       wa_link("Hello Aeterna, we would like a written review of our family's mutual funds."), "Ask for a review", sample)
    return SH.band("What is in your almirah?", "A lot of things, or only a savings account. Tell us, and we put it on one page.",
                   wa_link("Hello Aeterna, we would like to talk about our family's investments."), "Talk to us", sample)


def write(path, text):
    p = DIST / path.lstrip("/")
    if path.endswith("/"):
        p = p / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    text = text.replace("expense ratio –%", "expense ratio not yet published").replace("–%", "–")   # a missing value followed by a unit sign
    p.write_text(text, encoding="utf-8")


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
    "/pms/how-pms-returns-are-measured/": "/method/", "/pms/ratings/*": "/pms/", "/compare/*": "/mutual-funds/", "/insights/*": "/mutual-funds/",
    "/mutual-funds/holding/*": "/mutual-funds/", "/mutual-funds/amc/*": "/mutual-funds/", "/mutual-funds/index-fund/*": "/mutual-funds/", "/mutual-funds/index/*": "/mutual-funds/", "/mutual-funds/theme/*": "/mutual-funds/sectoral-thematic/",
    "/mutual-funds/what-funds-bought-sold/": "/mutual-funds/", "/mutual-funds/crowded-stocks/": "/mutual-funds/", "/mutual-funds/money-flows/": "/mutual-funds/",
}


def redirects(all_funds, moved):
    """One line per old address. Cloudflare Pages takes 2,000 plain rules and 100 with a *."""
    regular = {f["pair_key"]: f["_url"] for f in all_funds if f["_shown"]}
    out = {a: b for a, b in GONE.items()}
    for f in all_funds:
        if not f["_shown"] and f["category"] != "Index Fund":
            out[f["_url"]] = regular.get(f.get("pair_key"), f"/mutual-funds/{slug(f['category'])}/")
    real = {f["_url"] for f in all_funds if f["_shown"]}
    for a, b in moved.items():
        out.setdefault(a, b if b in real else out.get(b, "/mutual-funds/"))
    for a in (S / "old_paths.txt").read_text(encoding="utf-8").split():     # guides, PMS manager pages and category extras of the earlier site
        up = "/".join(a.split("/")[:3]) + "/"
        out.setdefault(a, up if up != a and page_file(up).exists() else "/" + a.split("/")[1] + "/")
    plain = {a: b for a, b in out.items() if "*" not in a and not page_file(a).exists()}
    star = {a: b for a, b in out.items() if "*" in a}
    assert len(plain) <= 2000 and len(star) <= 100, (len(plain), len(star))
    # Pages applies a matching rule even when the page exists, so a * may not sit above real pages: those become plain lines
    star = {a: b for a, b in star.items() if not (DIST / a.strip("/*")).exists() or a.startswith("/wp")}
    return "".join(f"{a} {b} 301\n" for a, b in {**plain, **star}.items())


def page_file(u):
    return DIST / u.strip("/") / "index.html" if u.endswith("/") else DIST / u.strip("/")


def fund_urls(funds):
    """every plan gets an address, so an old one keeps its meaning; only the Regular plans of active funds have a page"""
    used = set()
    for f in sorted(funds, key=lambda x: (x["name"], x["plan_type"], x["code"])):
        base = f"{slug(f['name'])}-{slug(f['plan_type'])}"
        u = base if base not in used else f"{base}-{f['code']}"
        used.add(u)
        f["_url"] = f"/mutual-funds/{slug(f['category'])}/{u}/"
        f["_name"] = names.nice(f["name"])
        f["_shown"] = f["plan_type"] == "Regular" and f["category"] != "Index Fund"


def main():
    global DATA_AS_OF, HEADER, CSS_VER, SEARCH_TAG
    B = sys.modules[__name__]
    load = lambda n, d: json.loads((S / "data" / n).read_text(encoding="utf-8")) if (S / "data" / n).exists() else d
    all_funds, hold, as_of = load("funds.json", []), load("holdings.json", {}), load("meta.json", {}).get("as_of")
    DATA_AS_OF = as_of or ""
    fund_urls(all_funds)
    funds = [f for f in all_funds if f["_shown"]]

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
    css, sj = SH.css() + (S / "pages.css").read_text(encoding="utf-8"), (S / "search_static.js").read_text(encoding="utf-8")
    (DIST / "assets" / "site.css").write_text(css, encoding="utf-8")
    (DIST / "assets" / "search.js").write_text(sj, encoding="utf-8")
    CSS_VER, SEARCH_TAG, HEADER = ver(css), f'<script src="/assets/search.js?v={ver(sj)}" defer></script>', site_header()

    # ---- the pages
    import calcs, company, home_page, legal, pms_records, records, tax_pages  # noqa: E401
    urls = [("/", "daily", "1.0")]
    rh = S.parent / "outputs" / "latest" / "rating_history.json"
    cats = records.build(B, funds, hold, urls, as_of, json.loads(rh.read_text(encoding="utf-8")) if rh.exists() else {}, S / "data")
    pms_records.build(B, urls)
    company.build(B, urls, as_of, legal.texts(ORG), calcs.CALCS, calcs.JS_RT, (S / "calc.js").read_text(encoding="utf-8"))
    tax_pages.tax_pages(B, urls)
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "@id": SITE + "/#website", "name": "Aeterna Wealth", "alternateName": ["aeternawealth.com", ORG["name"]], "url": SITE + "/",
               "publisher": {"@id": SITE + "/#org"}, "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": SITE + "/?q={search_term_string}"},
                                                                         "query-input": "required name=search_term_string"}}
    home = home_page.render(wa_link, funds, load("pms.json", {}))
    print("home page:", home["figures"])
    write("/index.html", '<!doctype html>\n<html lang="en-IN"><head>' + head(HOME_TITLE, HOME_DESC, "/", (ORG_LD, site_ld))
          + FONT_HEAD.replace('content="#EEF2EE"', 'content="#0B4A3C"', 1) + "<style>" + home["css"] + SH.css() + "</style></head><body>"
          + site_header(home=True) + home["main"] + footer() + "<script>" + home["js"] + "</script>" + SH.JS + SEARCH_TAG + "</body></html>\n")
    write("/404.html", page("Page not found | Aeterna Wealth", "This page does not exist.", "/404.html",
                            company.opening("That page is not here.", "It may have moved when we rebuilt this site. Try a fund’s name in the search box, or one of these.")
                            + '<div class="wrap">' + company.links([("/mutual-funds/", "Fund ratings", "Every equity, hybrid and debt fund"), ("/invest/", "What we do", "Funds, PMS, AIFs, bonds and the tax on them"), ("/income-tax/", "Tax", "Pages and calculators"), ("/contact/", "Talk to us", "We reply within one working day")]) + "</div>"))

    # ---- search on the page, and the open data file
    pages = [[t, u, d] for u, t, d in search_pages()]
    strat = [[s["name"] + " (PMS)", f"/pms/{s['mslug']}/{s['slug']}/", s["manager"]] for s in sorted(load("pms.json", {}).get("strategies", []), key=lambda s: -(s.get("aum") or 0))
             if page_file(f"/pms/{s['mslug']}/{s['slug']}/").exists()]
    (DIST / "data" / "search.json").write_text(json.dumps({"f": [[f["_name"], records.cat_word(f["category"]), f.get("amc") or "", f.get("tier") or "Unrated", f["_url"], round(f.get("aum_cr") or 0)] for f in funds],
                                                           "p": pages + strat}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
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


def search_pages():
    """what the search box offers besides funds: the menu's pages, the tax pages, calculators, guides and categories"""
    import company
    import records
    out = [(u, t, d) for u, t, d, _ in SH.MENU]
    out += [("/income-tax/calculator/", "Income tax calculator", "Old and new regime, side by side"), ("/income-tax/advance-tax-calculator/", "Advance tax calculator", "What to pay by each date"),
            ("/income-tax/slabs-fy-2026-27/", "Income tax slabs", "Tax year 2026-27"), ("/income-tax/deductions/", "Deductions", "80C, 80D, HRA, home loan, NPS")]
    out += [(f"/calculators/{i}/", n, q) for i, (q, n) in company.CALC_KEEP.items()]
    out += [(f"/learn/{g[0]}/", g[1], "Guide") for g in company.guides()]
    out += [("/invest/bonds/", "Bonds", "How they work, the risks and the tax"), ("/aif/", "AIFs", "Alternative investment funds"), ("/method/", "How we rate", "The rules, and how well they worked"), ("/contact/", "Contact", "Phone, WhatsApp, email, office"),
            ("/disclosures/", "Disclosures", "The commission we earn")]
    for c, d in records.CAT_SAY.items():
        if page_file(f"/mutual-funds/{slug(c)}/").exists():
            w = records.cat_word(c)
            out.append((f"/mutual-funds/{slug(c)}/", w[0].upper() + w[1:] + " funds", d))
    return out


def write_machine_files(urls, cats, funds, as_of, all_funds, moved):
    """sitemap, robots, llms, redirects, headers, and the fingerprints the deploy uses to tell search engines what changed"""
    import company
    import records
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
    catl = "\n".join(f"- [{records.cat_word(c)[0].upper() + records.cat_word(c)[1:]} funds]({SITE}/mutual-funds/{slug(c)}/): {records.CAT_SAY.get(c, '')}" for c in cats)
    guides = "\n".join(f"- [{g[1]}]({SITE}/learn/{g[0]}/): {g[2]}" for g in company.guides())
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
            "the market's rises a fund keeps, and its lean towards the part of the market its category allows); hybrid and debt funds are rated on return over their yardstick, protection in falls and consistency. "
            "Equity: A+ is a score of 75 or more out of 100, A 65 or more, C the bottom three-tenths below 65, B the rest. Hybrid and debt: A+ is the top tenth with 70 or more, A the top three-tenths with 55 or more. A SEBI limit breached in two monthly "
            f"portfolios running moves an equity fund one letter down; other warnings cap a rating. Ratings are set once a month, on the 16th. They describe the past and are not forecasts. Method and results: {SITE}/method/\n",
            f"## Data\nNAVs: AMFI, every weekday. Index returns: NSE Indices, dividends included. Expense ratios, fund size and market-cap classes: AMFI. Portfolios: each fund house, monthly. Latest data: {dmy(as_of)}.\n", "## Categories\n"]
    for c in cats:
        L = [f for f in funds if f["category"] == c]
        x = [f for f in L if f.get("excess_3Y") is not None]
        top = sorted([f for f in L if f.get("tier") in ("A+", "A") and f.get("score") is not None], key=lambda f: -f["score"])[:5]
        full.append(f"### {c}\n{records.CAT_SAY.get(c, '')} {len(L)} funds. Over 3 years, {sum(f['excess_3Y'] > 0 for f in x)} of {len(x)} were ahead of their yardstick, after costs."
                    + (" Highest scores on past record (not a recommendation): " + "; ".join(f"{f['_name']} ({f['tier']}, 3 years {pct(f.get('ret_3Y'))} a year, {spct(f.get('excess_3Y'))} against its yardstick)" for f in top) + "." if top else "")
                    + f" Page: {SITE}/mutual-funds/{slug(c)}/\n")
    full.append(cite)
    full.append(f"## Disclosures\nMutual fund investments are subject to market risks; read all scheme-related documents carefully. {ORG['name']} earns commission from fund houses on Regular plans, included in the expense ratio; there is no separate fee.\n")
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
    (DIST / "_headers").write_text(
        "/*\n"
        f"  Content-Security-Policy: {csp}\n"
        "  X-Frame-Options: DENY\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()\n"
        "  Strict-Transport-Security: max-age=31536000; includeSubDomains\n"
        "  Cross-Origin-Opener-Policy: same-origin\n"
        "/assets/*\n  Cache-Control: public, max-age=3600\n"
        "/data/*\n  Cache-Control: public, max-age=300\n"
        "/og.png\n  Cache-Control: public, max-age=86400\n"
        "/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n"
        # the production *.pages.dev alias serves the same site: keep it out of search so Google indexes one copy
        "https://aeterna-wealth.pages.dev/*\n  X-Robots-Tag: noindex\n", encoding="utf-8")


if __name__ == "__main__":
    main()
