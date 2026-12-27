"""/portfolio-tracker/: a family's funds and everything else it owns, on one page that lives on the visitor's own phone.

Who opens it: someone with funds in three or four places who has never seen them together. After a minute they should know what
they put in, what it became, and what they really own underneath.

- Nothing typed here reaches us. There is no account. The page loads no visitor counter, and its own rule (HEADERS, put into _headers by
  build_site.py) stops the browser from sending anything to anyone. Price lists are fetched by category, never by fund, so
  even the request does not say what someone holds.
- Sums: tracker_core.js (no page in it; tests/test_tracker.py checks it against Python). Page: tracker.js. Data: data/t/, written here.
- The example family and its funds are made up: each fund runs near the middle fund of a real category and holds 45 of the companies
  that category owns. Never a real fund's name."""
import hashlib
import json
import re
import statistics

import kit as K
import names
import nav

PATH = "/portfolio-tracker/"
ORDER = 70
file_ = lambda c: re.sub(r"[^a-z0-9]+", "-", c.lower()).strip("-")      # a category's file name, as site/build_series.py writes it
SHARES = {"Arbitrage": 0, "Equity Savings": 35, "Balanced Advantage": 50}      # part of the fund that moves with shares (engine/config.py's composites)
HEADERS = ("/portfolio-tracker/*\n"
           "  ! Content-Security-Policy\n"
           "  Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; "
           "frame-ancestors 'none'; base-uri 'self'; form-action 'none'; object-src 'none'; upgrade-insecure-requests\n"
           "  ! Referrer-Policy\n  Referrer-Policy: no-referrer\n")
SAMPLE = {  # category, name, and how far this made-up fund runs from the middle fund of its category, % a year: some better, one worse, as in any family
    "x1": ("Flexi Cap", "Flexi Cap Fund 1", 1.8), "x2": ("Large Cap", "Large Cap Fund 1", -.4), "x3": ("Mid Cap", "Mid Cap Fund 1", 1.6), "x4": ("Small Cap", "Small Cap Fund 1", 1.5), "x5": ("Corporate Bond", "Corporate Bond Fund 1", 0)}
FAMILY = {"v": 1, "people": [{"id": "p1", "name": "Rajiv"}, {"id": "p2", "name": "Sunita"}], "items": [
    {"id": "a", "kind": "fund", "code": "x1", "own": ["p1"], "flows": [{"t": "sip", "amt": 15000, "from": "2015-04", "up": 5}]},
    {"id": "b", "kind": "fund", "code": "x2", "own": ["p2"], "flows": [{"t": "sip", "amt": 10000, "from": "2014-01", "to": "2022-12"}]},
    {"id": "c", "kind": "fund", "code": "x3", "own": ["p2"], "flows": [{"t": "sip", "amt": 10000, "from": "2017-06"}]},
    {"id": "d", "kind": "fund", "code": "x4", "own": ["p1", "p2"], "flows": [{"t": "one", "amt": 200000, "on": "2020-04"}, {"t": "sip", "amt": 5000, "from": "2020-07"}]},
    {"id": "e", "kind": "fund", "code": "x5", "own": ["p1"], "flows": [{"t": "one", "amt": 800000, "on": "2018-03"}, {"t": "out", "amt": 300000, "on": "2023-06"}]},
    {"id": "f", "kind": "share", "name": "HDFC Bank", "key": "040A", "own": ["p1"], "value": 420000, "cost": 260000, "on": "2016-08"},
    {"id": "g", "kind": "property", "name": "The flat", "own": ["p1", "p2"], "value": 13500000, "cost": 7800000, "on": "2014-09"},
    {"id": "h", "kind": "gold", "name": "Gold", "own": ["p2"], "value": 1150000, "cost": 420000, "on": "2013-11"},
    {"id": "i", "kind": "pf", "name": "Provident fund", "own": ["p1"], "value": 1800000, "cost": 350000, "on": "2013-04"},
    {"id": "j", "kind": "deposit", "name": "Fixed deposit", "own": ["p2"], "value": 620000, "cost": 500000, "on": "2023-08"},
    {"id": "k", "kind": "loan", "name": "Home loan", "own": ["p1", "p2"], "value": 4200000}]}
CLOSING = ((PATH, "Rather not type it all in?", "Send us the one statement that lists every fund in your name. Our team reads it and writes back what we find, free.", "Ask for a review",
            "Hello Aeterna, I would rather send my statement than type everything in. Please write a review for us.", ("/invest/portfolio-review/#statement", "How to get the statement")),)


def trim(v):
    """[first month with a price, prices from there]"""
    s = next((i for i, x in enumerate(v) if x), None)
    return [s, v[s:]] if s is not None else None


def sound(series, funds):
    """the price records fit to draw rupees from, and what was left out, by name.
    A plan that keeps falling behind its own twin carries the prices of an option that pays money out: left out.
    A record with a hole in it, or with a jump its category cannot explain, begins after the last such month.
    A fall that both plans show is real and stays (Bank of India Credit Risk, June 2019)."""
    good, notes, name = {}, [], {str(f["code"]): f"{f['name']} ({f['plan_type']})" for f in funds}
    move = lambda v, t: v[t] / v[t - 1] - 1 if v[t] and v[t - 1] else None
    twins = {}
    for f in funds:
        if f.get("pair_key"):
            twins.setdefault(f["pair_key"], []).append(str(f["code"]))
    for cat, nav_ in series.items():
        n = max(map(len, nav_.values()))
        mid = [None] + [(statistics.median(x) if len(x) > 4 else None) if (x := [m for v in nav_.values() if (m := move(v, t)) is not None]) else None for t in range(1, n)]
        good[cat] = {}
        for code, v in nav_.items():
            if code not in name or not trim(v):
                continue
            twin = next((nav_[c] for p in twins.values() if code in p for c in p if c != code and c in nav_), None)
            behind = [t for t in range(1, n) if twin and move(v, t) is not None and move(twin, t) is not None and move(v, t) - move(twin, t) < -.02]
            if len(behind) > 1:
                notes.append(f"{name[code]}: left out, falls behind its twin plan in {len(behind)} months, as an option that pays money out does")
                continue
            a = trim(v)[0]
            hole = max((t + 1 for t in range(a, n) if not v[t]), default=a)
            jump = max((t for t in range(1, n) if (m := move(v, t)) is not None and mid[t] is not None and abs(mid[t]) < .1 and abs(m - mid[t]) > .3 and not (twin and move(twin, t) is not None and abs(m - move(twin, t)) < .02)), default=a)
            b = max(hole, jump, a)
            if b > a:
                notes.append(f"{name[code]}: begins {2008 + b // 12}-{b % 12 + 1:02d}, not {2008 + a // 12}-{a % 12 + 1:02d} ({'a hole in the record' if hole >= jump else 'a jump its category does not explain'})")
            if b < n:
                good[cat][code] = [None] * b + v[b:]
    return good, notes


def falls(level):
    """the deep falls of the Nifty 500 (dividends counted), month end to month end: each as the path from the high until it came back"""
    out, top = [], 0
    for i in range(1, len(level)):
        if level[i] >= level[top]:
            low = min(range(top, i + 1), key=lambda t: level[t])
            if level[low] / level[top] < .72:
                out.append({"y": 1995 + (top + 1) // 12, "path": [round(level[t] / level[top], 4) for t in range(top, i)] + [1]})
            top = i
    return out


def sample(B, series, funds, company, hold, key):
    """five made-up funds. Price: the middle month-by-month return of the category's Regular plans. Companies: 45 of those the category holds"""
    nav_, last, inside = {}, {}, {}
    for code, (cat, _, more) in SAMPLE.items():
        mine = [f for f in funds if f["category"] == cat and f["plan_type"] == "Regular"]
        ser = series[file_(cat)]
        rows = [ser[str(f["code"])] for f in mine if str(f["code"]) in ser]
        level, start = [10.0], 48                                  # from January 2012
        for t in range(start + 1, len(rows[0])):
            r = [v[t] / v[t - 1] for v in rows if v[t] and v[t - 1]]
            level.append(round(level[-1] * statistics.median(r) * (1 + more / 100) ** (1 / 12), 4))
        nav_[code] = [start, level]
        now = [B.LAST["nav"][str(f["code"])][1] / ser[str(f["code"])][-1] for f in mine if str(f["code"]) in B.LAST["nav"] and ser.get(str(f["code"])) and ser[str(f["code"])][-1]]
        last[code] = round(level[-1] * statistics.median(now), 4)
        if cat == "Corporate Bond":
            continue
        tot = {}
        for f in mine:
            for isin, _n, w in hold.get(f.get("pair_key"), []):
                k = key(isin)
                if k in company:
                    tot[k] = tot.get(k, 0) + w
        big = sorted(tot, key=tot.get, reverse=True)[:110]
        pick = sorted(big, key=lambda k: int(hashlib.sha1((code + k).encode()).hexdigest()[:6], 16) / (tot[k] ** .7))[:45]      # larger ones are likelier, never certain
        s = sum(tot[k] ** .8 for k in pick)
        inside[code] = {k: round(96 * tot[k] ** .8 / s, 2) for k in pick}
    return {"nav": nav_, "last": last, "w": inside, "funds": {c: [n, cat] for c, (cat, n, _) in SAMPLE.items()}, "state": FAMILY}


def data(B):
    """data/t/: base (index levels, the falls), last (the newest prices, daily), funds (the list to search), nav-<category>, weights, sample"""
    from family.lookthrough import company_key
    from sections.calculators import market
    out = B.DIST / "data" / "t"
    out.mkdir(parents=True)
    put = lambda n, o: (out / f"{n}.json").write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    read = lambda p: json.loads((B.S / "data" / p).read_text(encoding="utf-8"))
    bench, B.LAST = read("series/bench.json"), read("series/last.json")
    company, hold, funds, series = read("companies.json"), read("holdings.json"), read("funds.json"), {}
    months = bench["months"]
    assert months[0] == "2008-01" and len(months) > 220, "the month list has moved: tracker_core.js counts from January 2008"
    m500 = market()
    tri = {k: trim(v) for k, v in bench["tri"].items() if trim(v)}
    tri["NIFTY 500"] = [0, [round(x, 2) for x in m500[156:]]]      # market() begins in January 1995
    assert len(tri["NIFTY 500"][1]) == len(months)
    for f in funds:
        c = file_(f["category"])
        if c not in series:
            series[c] = read(f"series/{c}.json")["nav"]
    series, left = sound(series, funds)
    if left:
        print(f"tracker: {len(left)} price records shortened or left out\n  " + "\n  ".join(left))
    for c, v in series.items():
        put(f"nav-{c}", {k: trim(x) for k, x in v.items() if trim(x)})
    pairs = {p: i for i, p in enumerate(sorted({f["pair_key"] for f in funds if f.get("pair_key")}))}
    url = {str(f["code"]): f for f in B.FUNDS + B.INDEX}
    rows = []
    for f in funds:
        code = str(f["code"])
        s = trim(series[file_(f["category"])].get(code) or [])
        if not s or code not in B.LAST["nav"]:
            continue
        w = sum(x[2] for x in hold.get(f.get("pair_key"), []))
        part = SHARES.get(f["category"], 0 if f["asset_class"] == "Debt" else round(min(100, w)) if w > 20 else 95 if f["asset_class"] == "Equity" else 60)
        own = url.get(code, {})
        letter = f"Early {f['early_tier']}" if f.get("early_tier") else f.get("tier") or ""
        rows.append([code, re.sub(r"\s*\(\s*(formerly|erstwhile)\b.*$", "", own.get("_name") or names.nice(f["name"]), flags=re.I), file_(f["category"]), f["category"], f["plan_type"][0], letter if own in B.FUNDS else "",
                     own.get("_url", "") if own in B.FUNDS or own in B.INDEX else "", pairs.get(f.get("pair_key"), -1), f.get("benchmark") or "", s[0], part, 1 if f["category"] in SHARES else 0, f.get("peer_rank") and int(f["peer_rank"]), f.get("peer_count") and int(f["peer_count"])])
    put("funds", rows)
    keys = {k: i for i, k in enumerate(company)}
    W = {}
    for p, lines in hold.items():
        if p not in pairs:
            continue
        w = {}
        for isin, _n, x in lines:
            k = company_key(isin)
            if k in keys and x > 0:
                w[keys[k]] = w.get(keys[k], 0) + x
        W[pairs[p]] = [n for i, x in w.items() for n in (i, round(x * 100))]
    put("weights", {"c": [[k, *v] for k, v in company.items()], "w": W, "month": B.json_meta["holdings_month"]})
    put("last", {"day": B.LAST["as_of"], "nav": {c: v[1] for c, v in B.LAST["nav"].items()}, "tri": {k: v[1] for k, v in B.LAST["tri"].items()}})
    put("base", {"n": len(months), "tri": tri, "falls": falls(m500)})
    put("sample", sample(B, series, funds, company, hold, company_key))
    return rows, W, months


def app(B):
    """the icon on the phone: its manifest, and the worker that lets the page open without a signal"""
    d = B.DIST / PATH.strip("/")
    d.mkdir(parents=True, exist_ok=True)
    (d / "app.webmanifest").write_text(json.dumps({"name": "Aeterna portfolio tracker", "short_name": "Aeterna", "id": PATH, "start_url": PATH, "scope": PATH, "display": "standalone", "background_color": "#0B4A3C", "theme_color": "#0B4A3C",
                                                   "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}]}), encoding="utf-8")
    (d / "sw.js").write_text((B.S / "sections" / "tracker_sw.js").read_text(encoding="utf-8"), encoding="utf-8")


def build(B, urls):
    B.json_meta = json.loads((B.S / "data" / "meta.json").read_text(encoding="utf-8"))
    rows, W, months = data(B)
    app(B)
    core = (B.S / "sections" / "tracker_core.js").read_text(encoding="utf-8")
    v = hashlib.sha1(core.encode()).hexdigest()[:10]
    (B.DIST / "assets" / "tracker-core.js").write_text(core, encoding="utf-8")
    B.EXTRA = {**B.EXTRA, "js": f'<script src="/assets/tracker-core.js?v={v}" defer></script>' + B.EXTRA["js"]}
    L = nav.link
    stage = ('<section class="tk-stage" id="journey"><div class="wrap"><div class="tk-top"><h1>See your money’s whole journey</h1><p class="tk-lead">Every fund, for everyone in the family, from the first rupee to today.</p></div>'
             '<div id="tk-stage" aria-live="off"><p class="tk-wait">Drawing the journey. If nothing appears, this page needs JavaScript to be on in your browser.</p></div></div></section><div id="tk-rest"></div>')
    how = K.aside("How the sums are done", (
        "<p>You tell the page how much you put in and when. It takes each fund’s own price for every month since then, works out the units, and follows them to the newest price. The index gets exactly the same rupees in the same months, with its dividends counted.</p>"
        "<p>We know the month, not the day, so a figure can differ a little from your statement. The statement is right.</p>"
        f"<p>What sits inside each fund comes from the portfolio its fund house publishes every month. {len(W):,} funds are open to look into today, and amounts in companies are close, not exact, because managers trade between two portfolios.</p>"
        f"<p>{L('/editorial-policy/', 'Where our figures come from')}</p>"), id="how")
    where = K.aside("Where your list is kept", (
        "<p>On this phone or computer, in this browser, and nowhere else. There is no account, and we cannot see it. This page counts no visits and is not allowed to send anything out.</p>"
        "<p>It leaves only if you send it: a backup you save, a list you copy, or a question you ask us on WhatsApp. If you clear the browser or lose the phone without a backup, we cannot bring it back.</p>"))
    qa = K.section(K.qa((
        ("Is it free?", "Yes. There is nothing to pay and nothing to unlock."),
        ("Do I need my statement?", "No. The amount and the month of each SIP or lump sum are enough. Your bank’s SMS or the fund’s app will have them."),
        ("Can I follow the whole family?", "Yes. Give each thing an owner, or two when it is held jointly. A joint holding is counted once in the family’s total."),
        ("What else can I add?", "Shares, deposits, provident fund, gold, a flat or land, bonds, PMS and AIFs, insurance, cash, and loans. You type what they are worth, because no public price list covers them."),
        ("Can I keep it on my phone like an app?", "Yes. Use Keep it, above, and it opens from its own icon, even without a signal."),
        ("How does Aeterna earn from this?", f"It does not, from the page. If you later invest through us, fund houses pay us a commission. {L('/how-we-are-paid/', 'How we are paid')}"))), "Questions people ask", id="questions")
    desc = "Follow every mutual fund and SIP from the first rupee: what you put in, what it became, the same money in the Nifty 500, and the companies you own inside. For one person or a family. No login."
    ld = ({"@context": "https://schema.org", "@type": "WebApplication", "name": "Aeterna portfolio tracker", "url": B.SITE + PATH, "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}, "provider": {"@id": B.SITE + "/#org"}},)
    K.put(B, urls, PATH, "Portfolio tracker: mutual funds, SIPs and net worth", desc, stage + how + where + qa, pr="0.9", ld=ld, freq="daily")
    f = B.page_file(PATH)
    t = f.read_text(encoding="utf-8")
    counter = B.analytics_head()
    if counter:
        assert counter in t
        t = t.replace(counter, "")                      # no visitor counter where a family's list is open
    t = re.sub(r'<meta name="theme-color"[^>]*>', '<meta name="theme-color" content="#0B4A3C">', t, count=1)
    t = t.replace("</head>", f'<link rel="manifest" href="{PATH}app.webmanifest"><meta name="apple-mobile-web-app-title" content="Aeterna"><meta name="mobile-web-app-capable" content="yes"></head>', 1)
    f.write_text(t, encoding="utf-8")
