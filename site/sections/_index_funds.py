"""Index funds: /mutual-funds/index-fund/ (every fund by the index it follows), a page for each index with two funds or more, and a
page for each fund (Regular plans). Information only: no letter, no score, no place, no order but the alphabet, and no fund set
beside another in words. site/sections/funds.py calls build() once it has read the prices.

An index's return is shown only where we hold its total-return history (NSE). BSE and foreign indexes have none we may use, so
their funds stand without one: the engine sets those beside the middle fund of the group, which is not the index."""
import re

import kit as K

from . import _fund_data as D

F = None      # site/sections/funds.py, for its small words and its shared sections
HUB = "/mutual-funds/index-fund/"
FIX = {"NIFTY": "NIFTY 50", "NIFTY CAPITAL MARKET": "NIFTY CAPITAL MARKETS"}
KINDS = (("broad", "The market, by size of company", "Hundreds of the largest companies, or one layer of them"),
         ("sector", "One industry or one theme", "Banks, IT, defence and others"),
         ("rule", "Shares picked by a rule", "Equal weights, momentum, value, quality, low volatility"),
         ("abroad", "Shares listed abroad", ""))


def index_of(f):
    """the index a fund follows, one spelling for each, though fund houses write it in several"""
    n = f.get("benchmark") or re.sub(r"^(?:Index: )?\W*(?:(?:KOTAK|MF|INDIA)\s+(?=BSE|NIFTY))?", "", str(f.get("peer_group") or ""))
    return FIX.get(n, n)


def nice(ix):
    up = {"BSE", "IT", "PSU", "EV", "REITS", "MSCI", "NASDAQ", "S&P"}
    low = {"AND", "EX"}
    w = [z if z in up else z.lower() if z in low else re.sub(r"^NIFTY", "Nifty", z) if re.match(r"NIFTY\d", z) else re.sub(r"[A-Za-z]+", lambda m: m.group(0).capitalize(), z) for z in ix.split()]
    return re.sub(r"Ex-Bank", "ex-Bank", " ".join(w))


def kind(ix):
    if re.search(r"NASDAQ|S&P 500", ix):
        return "abroad"
    if re.search(r"MOMENTUM|QUALITY|VALUE|VOLATILITY|ALPHA|EQUAL WEIGHT|SHARIAH", ix):
        return "rule"
    broad = r"(NIFTY|BSE)( TOP \d+)?( NEXT)?( (LARGEMIDCAP|MIDCAP|SMALLCAP|MICROCAP|MIDSMALLCAP|SENSEX|TOTAL MARKET))?( NEXT)?( \d+)?|NIFTY500 MULTICAP 50:25:25"
    return "broad" if re.fullmatch(broad, ix) else "sector"


def index_return(L, h):
    """the index's own return over a period, from any of its funds priced on the latest day; None where we hold no history of it"""
    v = [f["ret_" + h] - f["excess_" + h] for f in L if f.get("benchmark") and F.ok(f.get("ret_" + h), f.get("excess_" + h)) and str(f.get("nav_date"))[:10] == str(F.B.DATA_AS_OF)[:10]]
    return F.med(v)


def gap(d):
    return "level with it" if abs(d) < .0005 else f"{F.pts(d)} {'below' if d < 0 else 'above'} it"


def under(top, hub=False):
    """the way back up: Fund ratings, Index funds. A fund's own index is linked beside its name"""
    up = [("/mutual-funds/", "Fund ratings"), *([] if hub else [(HUB, "Index funds")])]
    return top.replace('<p class="kt-part"', '<nav class="cr" aria-label="You are here">' + "".join(f'<a href="{u}">{n}</a>' for u, n in up) + '</nav><p class="kt-part"', 1)


def page_fund(f, ix, home, x, index):
    B, e, ok, pc = F.B, F.e, F.ok, F.pc
    nm, nmx, bench = F.split_name(f["_name"])[0], nice(ix), bool(f.get("benchmark"))
    size = F.crore(f["aum_cr"]) if ok(f.get("aum_cr")) else ""
    yrs = int(f.get("age_years") or 0)
    line = f"It holds the shares of the {e(nmx)}, in the index’s own proportions."
    facts = [("Follows", f'<a href="{home}">{e(nmx)}</a>' if home else e(nmx)), ("Fund house", e(F.house(f))), ("Price (NAV)", f"{B.inr2(f.get('nav_latest'))} on {B.dmy(f.get('nav_date'))}")]
    facts += [("Size", size)] if size else []
    facts += [("Running for", f"{yrs} year{'s' if yrs != 1 else ''}" if yrs else "Under a year")]
    top = K.opening(e(nm), line, "question", facts=facts, meta="We do not rate index funds. This page sets out the facts.")
    top = under(top)

    rows, young = [], not ok(f.get("ret_1Y"))
    for k, lab in ((("1M", "1 month"), ("3M", "3 months"), ("6M", "6 months")) if young else (("1Y", "1 year"), ("3Y", "3 years"), ("5Y", "5 years"))):
        r, d = f.get("ret_" + k), f.get("excess_" + k)
        if ok(r):
            rows.append([lab, f"<b>{pc(r)}</b>", *([pc(r - d) if ok(d) else "–", F.sg(d) if ok(d) else "–"] if bench else [])])
    ret = ""
    if rows:
        note = ("It is under a year old, so these are plain returns, not a year’s." if young else "Returns for three and five years are a year.") + f" Regular plan, growth, to {B.dmy(f.get('nav_date') or B.DATA_AS_OF)}, after the fund’s own expenses, before your tax and any exit load."
        note += " The index counts dividends and has no expenses. Source: AMFI and NSE Indices." if bench else f" We hold no history of the {e(nmx)} that counts dividends, so it is not shown beside the fund. Source: AMFI."
        tb = K.table(["Over", "Fund", *(["Index", "Difference"] if bench else [])], rows, num=range(1, 4 if bench else 2), fit=True, cls="fd-ret", note=note + " Past performance may or may not be sustained in future.")
        fig, v, y = "", x.nav, x.yard if bench else None
        if v and sum(z is not None for z in v) >= 3:
            i0 = max(F.tail(v, 37), F.tail(y, 37)) if y else F.tail(v, 37)
            ms = x.months[i0:]
            if len(ms) >= 3:
                a = [10 * z / v[i0] for z in v[i0:]]
                b = [10 * z / y[i0] for z in y[i0:]] if y else None
                name = nmx if len(nmx) < 17 else "Its index"
                fig = K.figure(K.lines([("This fund", a, "main"), *([(name, b, "quiet")] if b else [])], F.axis(ms), lambda z: f"₹{z:g} lakh" if abs(z * 100 - round(z * 100)) < 1e-6 else F.lakh(z)),
                               f"₹10 lakh put in at the end of {D.mname(ms[0], True)}: {F.lakh(a[-1])} in this fund" + (f", {F.lakh(b[-1])} in the {e(nmx)}." if b else "."))
            fig = F.live_chart(f, x, fig, name if fig and y else "", pick=False)
        r3 = f.get("ret_3Y")
        head = f"₹10 lakh put in three years ago is now {F.lakh(10 * (1 + r3) ** 3)}" if ok(r3) else "How has it done so far?"
        ret = K.wide(head, fig + tb, "", "returns")

    near, td, te = "", f.get("tracking_diff_1y"), f.get("tracking_err_1y")
    if bench and ok(td, te):
        near = K.section(K.figures([(gap(td / 100).replace(" it", ""), f"the {e(nmx)}, over one year. This is the tracking difference: the fund’s return less the index’s, after the fund’s expenses"),
                                    (f"{te:.2f}%", "the tracking error: how much that difference moved about from day to day, as a yearly figure. The nearer to zero, the steadier")]),
                         "How closely does it follow?", "An index fund is meant to give the index’s return, less its expenses.", "close")
    falls = ""
    if x.nav and (got := F.fall_line(x.nav, x.months, .10, "This fund")):
        svg, big, ms, least = got
        a, lo, b, d = max(big, key=lambda z: z[3])
        cap = f"₹10 lakh since {D.mname(ms[0], True)}. Yellow is the time below an old high, in every fall of {least * 100:.0f}% or more. The deepest, {pc(d, 0)}, ended in {D.mname(ms[lo], True)}."
        falls = K.section('<div class="fd-gap">' + K.figure(svg, cap, data=K.table(["Lowest in", "Fall", "Months down", "Months back"], [(D.mname(ms[l_], True), pc(d_, 0), str(l_ - a_), str(b_ - l_) if b_ else "not yet") for a_, l_, b_, d_ in big[::-1]], num=(1, 2, 3), fit=True))
                          + '<p class="kt-fine">From month-end prices, so falls inside a month were deeper.</p></div>', "What was it like when markets fell?", "An index fund falls as far as its index does.", "falls")
    fx = [("Expense ratio", f"{f['ter']:.2f}% a year" if ok(f.get("ter")) else ""), ("Plan", "Regular, growth"), ("AMFI code", str(f["code"])), ("Size", size + (f"<small>{e(f['aum_asof'])}</small>" if size and f.get("aum_asof") else ""))]
    dl = '<dl class="fd-fx">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in fx if b) + "</dl>"
    body = top + ret + near + F.before(f.get("tax"), "ELSS" if re.search(r"ELSS|tax saver", f["name"], re.I) else f["category"], f) + F.fund_owns(f, x) + falls + K.section(dl, "The plain facts", id="facts") + K.nexts(F.WORK, None, F.REVIEW)
    r = f"{pc(f['ret_1Y'])} over a year. " if ok(f.get("ret_1Y")) else ""
    F.put(f["_url"], f"{B.search_name(f['_name'])}: NAV and returns", f"{nm} follows the {nmx}. {r}Its returns, how closely it follows, what it owns, tax and exit load.",
          body, [("Index funds", HUB), (nm, f["_url"])], "0.5", index)


def page_index(ix, L, path, x):
    B, e, ok, pc = F.B, F.e, F.ok, F.pc
    nmx, bench = nice(ix), any(f.get("benchmark") for f in L)
    L = sorted(L, key=lambda f: f["_name"].lower())
    R = [(w, index_return(L, h)) for h, w in (("1Y", "The index, one year"), ("3Y", "Three years"), ("5Y", "Five years"))]
    facts = [("Funds that follow it", str(len(L)))] + [(w, pc(v) + ("" if h == 0 else " a year")) for h, (w, v) in enumerate(R) if v is not None]
    top = K.opening(f"{e(nmx)} index funds", f"{len(L)} funds hold the shares of this index, each in the index’s own proportions.", "question", facts=facts, meta="We do not rate index funds. The funds stand in alphabetical order.")
    top = under(top)
    note = f"Regular plans, growth, to {B.dmy(B.DATA_AS_OF)}, after the funds’ expenses, before your tax and any exit load. Three-year returns are a year." + (" The difference is the fund’s last year less the index’s. The index counts dividends and has no expenses. Source: AMFI and NSE Indices." if bench else " Source: AMFI.") + " Past performance may or may not be sustained in future."
    rows = "".join(f'<tr><th scope="row"><a href="{f["_url"]}">{e(F.split_name(f["_name"])[0])}</a></th><td>{pc(f["ret_1Y"]) if ok(f.get("ret_1Y")) else "New"}</td>'
                   + (f'<td class="ph">{F.sg(f["excess_1Y"]) if ok(f.get("excess_1Y")) else "–"}</td>' if bench else "") + f'<td>{pc(f["ret_3Y"]) if ok(f.get("ret_3Y")) else "–"}</td><td class="ph">{F.crore(f["aum_cr"]) if ok(f.get("aum_cr")) else "–"}</td></tr>' for f in L)
    tb = f'<table class="lt fd-lt"><thead><tr><th scope="col" class="l">Fund</th><th scope="col">1 year</th>{"<th scope=col class=ph>Difference</th>" if bench else ""}<th scope="col">3 years</th><th scope="col" class="ph">Size</th></tr></thead><tbody>{rows}</tbody></table><p class="kt-fine">{note}</p>'
    owns = ""
    if big := max((f for f in L if B.HOLD.get(f.get("pair_key")) and f.get("n_stocks")), key=lambda f: f.get("aum_cr") or 0, default=None):
        x.hold = B.HOLD[big["pair_key"]]
        owns = F.fund_owns(big, x).replace("What does it own?", f"What is in the {e(nmx)}?").replace("Its portfolio at", f"Read from the largest fund that follows it, {e(F.split_name(big['_name'])[0])}, at")
    F.put(path, f"{nmx} index funds: all {len(L)}, with returns", f"{len(L)} funds follow the {nmx}. Each with its returns, size and what it owns, to {B.dmy(B.DATA_AS_OF)}." + (f" The index gave {pc(R[0][1])} over a year." if R[0][1] is not None else ""),
          top + K.wide(f"The {len(L)} funds", tb, "", "funds") + owns + K.nexts(F.WORK, None, F.REVIEW), [("Index funds", HUB), (nmx, path)], "0.6", True)


def build(fm, base, L):
    global F
    F = fm
    B, G = F.B, {}
    for f in L:
        F.same_day(f, base.bench, {})
        G.setdefault(index_of(f), []).append(f)
    home = {ix: f"{HUB}{B.slug(ix)}/" for ix, v in G.items() if len(v) > 1}
    x = F.Ctx()
    x.__dict__.update(base.__dict__)
    x.peers = []
    for ix, v in G.items():
        for f in v:
            if not f.get("benchmark") and ix in base.tri:      # the engine did not know the index by this spelling, and set the fund beside others
                f["benchmark"], f["tracking_diff_1y"], f["tracking_err_1y"] = ix, None, None
                late = str(f.get("nav_date"))[:10] != str(B.DATA_AS_OF)[:10]
                for h in ("1M", "3M", "6M", "1Y", "3Y", "5Y"):
                    own = index_return([p for p in v if p is not f], h)
                    f["excess_" + h] = f["ret_" + h] - own if F.ok(f.get("ret_" + h)) and own is not None and not late else None
        x.yard = base.tri.get(ix)
        if ix in home:
            page_index(ix, v, home[ix], x)
        for f in v:
            x.nav, x.hold, x.yard = base.navs.get(f["code"]), B.HOLD.get(f.get("pair_key")) or [], base.tri.get(f.get("benchmark"))
            page_fund(f, ix, home.get(ix), x, F.ok(f.get("ret_1Y")))
    groups = []
    for k, h, line in KINDS:
        r = sorted(((ix, v) for ix, v in G.items() if kind(ix) == k), key=lambda z: (-len(z[1]), z[0]))
        if r:
            groups.append((h, [(home.get(ix) or v[0]["_url"], F.e(nice(ix)), (f"{len(v)} funds" if len(v) > 1 else "1 fund")) for ix, v in r], f"{len(r)} index{'es' if len(r) != 1 else ''}"))
    top = K.opening("Which index does your fund follow?", "An index fund holds the shares on a published list and nothing else. Find the list, and the funds that follow it stand under it.", "question", "",
                    facts=[("Index funds", str(len(L))), ("Indexes they follow", str(len(G))), ("Prices to", B.dmy(B.DATA_AS_OF))], meta="We do not rate index funds. These pages set out the facts.")
    top = under(top, hub=True)
    body = top + K.section(K.answers(groups), "By index", "The most followed stand first.", "kinds", "plain", "fd-kinds") + K.nexts(F.WORK, None, F.REVIEW)
    F.put(HUB, f"Index funds in India: {len(L)} funds by index", f"{len(L)} index funds under the {len(G)} indexes they follow, from the Nifty 50 to single industries. Returns, size and holdings, to {B.dmy(B.DATA_AS_OF)}.", body, [("Index funds", HUB)], "0.6", True)
    print(f"index funds: {len(L)} fund pages, {len(home)} index pages, {len(G)} indexes")
