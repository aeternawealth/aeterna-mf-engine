"""The research pages, drawn from one pattern (Jan 2027): the ratings hub, one page per category, one per fund (Regular plan),
the PMS hub and one page per PMS strategy.

A person who opens a fund's page is asking "I hold this, or someone suggested it. Is it doing its job?" So the page answers
that first, in a sentence and in the line-up: every fund in the group as one mark, best rank on the left, this one in yellow.
Then: did it beat its index, what happened when markets fell, what it owns, how its rating has moved, and what we do about it.
Nothing here decides a rating; it only prints what the engine wrote to site/data."""
import json
import re

import names

RATED = ("A+", "A", "B", "C")
WORD = {"A+": "one of the strongest records in its group", "A": "a strong record for its group", "B": "in line with its group", "C": "behind most of its group"}
CLS = {"A+": "ap", "A": "a", "B": "b", "C": "c"}
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONL = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
FAMILY = (("Equity", "Own shares. For money you can leave for years."), ("Hybrid", "Mix shares, bonds and gold, or hedge the shares."), ("Debt", "Lend money. For what has a date on it, or must stay steady."))
B = None            # build_site, set by build()


def ok(*v):
    return all(isinstance(x, (int, float)) and x == x for x in v)


def p1(v, d=1):
    return f"{v * 100:.{d}f}%".replace("-", "−") if ok(v) else ""


def ahead(v, noun="its index", d=1):
    """+0.034 -> '3.4 points ahead of its index'"""
    if abs(v) < 0.0005:
        return f"level with {noun}"
    return f"{abs(v) * 100:.{d}f} points {'ahead of' if v > 0 else 'behind'} {noun}"


def signed(v, d=1):
    s = f"{abs(v) * 100:.{d}f}"
    return ("+" if v > 0 else "−") + s if float(s) else s


def mname(m, long=False):
    return f"{(MONL if long else MON)[int(m[5:7]) - 1]} {m[:4]}"


def tick_label(tier):
    return f'<span class="g g-{CLS.get(tier, "u")}">{tier if tier in RATED else "Not rated"}</span>'


def med(v):
    v = sorted(x for x in v if ok(x))
    return (v[len(v) // 2] + v[(len(v) - 1) // 2]) / 2 if len(v) >= 5 else None


# ------------------------------------------------------------------ the line-up
def lineup(peers, me=None, name=lambda x: x["_name"], url=lambda x: x["_url"], caption=True):
    """peers: rated members in rank order. Marks are links; a reader with no pointer has the list on the category page."""
    n = len(peers)
    if n < 3:
        return ""
    marks, bands = [], []
    for i, x in enumerate(peers):
        k = x is me
        marks.append(f'<i class="k-{CLS[x["tier"]]}{" me" if k else ""}"></i>' if k or caption is False else
                     f'<a href="{url(x)}" tabindex="-1" class="k-{CLS[x["tier"]]}" title="{B.e(name(x))}: {i + 1} of {n}, rated {x["tier"]}"></a>')
        if bands and bands[-1][0] == x["tier"]:
            bands[-1][1] += 1
        else:
            bands.append([x["tier"], 1])
    pos = next((i for i, x in enumerate(peers) if x is me), None)
    tag = f'<b class="at" style="--p:{(pos + .5) / n:.4f}"><span>{B._ord(pos + 1)} of {n}</span></b>' if pos is not None else ""
    scale = "".join(f'<span style="flex:{c}">{t if c / n > .045 else ""}</span>' for t, c in bands) if caption else ""
    if caption and len(bands) > len({t for t, _ in bands}):      # letters that overlap by score (PMS: they move only at a quarterly review) get a key instead
        scale = "".join(f'<span><i class="k-{CLS[t]}"></i>{t}: {sum(x["tier"] == t for x in peers)}</span>' for t in RATED if any(x["tier"] == t for x in peers))
        cls = "lu-k"
    else:
        cls = "lu-s"
    return (f'<div class="lu{"" if caption else " sm"}" aria-hidden="true">{tag}<div class="lu-m">{"".join(marks)}</div>'
            + (f'<div class="{cls}">{scale}</div>' if caption else "") + "</div>")


# ------------------------------------------------------------------ growth of Rs 10,000: one drawing for every width (labels are HTML)
def growth(months, a, b, an, bn, cap=60):
    """a, b: values by month (None before the start). Drawn over the last five years, or since both began."""
    idx = [i for i in range(len(months)) if ok(a[i]) and (b is None or ok(b[i]))]
    if len(idx) < 13:
        return ""
    idx = idx[-(cap + 1):]
    if idx[-1] - idx[0] != len(idx) - 1:          # a gap: keep the unbroken run at the end
        k = len(idx) - 1
        while k and idx[k] - idx[k - 1] == 1:
            k -= 1
        idx = idx[k:]
        if len(idx) < 13:
            return ""
    A = [10000 * a[i] / a[idx[0]] for i in idx]
    C = [10000 * b[i] / b[idx[0]] for i in idx] if b else None
    allv = A + (C or [])
    lo, hi = min(allv), max(allv)
    step = next(s for s in (1000, 2000, 5000, 10000, 20000, 50000) if (hi - lo) / s <= 4)
    y0, y1 = (int(lo // step)) * step, (int(-(-hi // step))) * step
    X = lambda k: 1000 * k / (len(idx) - 1)
    Y = lambda v: 300 * (1 - (v - y0) / (y1 - y0))
    path = lambda V: "M" + "L".join(f"{X(k):.1f} {Y(v):.1f}" for k, v in enumerate(V))
    grid = "".join(f'<span style="top:{Y(v) / 3:.2f}%"><em>{B.inr2(v).split(".")[0]}</em></span>' for v in range(y0, y1 + 1, step))
    ms = [months[i] for i in idx]
    yrs = [(k, m[:4]) for k, m in enumerate(ms) if m[5:] == "01" and .02 < k / len(ms) < .95]
    if len(yrs) < 2:
        yrs = [(0, mname(ms[0])), (len(ms) - 1, mname(ms[-1]))]
    ax = "".join(f'<span style="left:{X(k) / 10:.2f}%">{t}</span>' for k, t in yrs)
    rnd = lambda v: B.inr2(round(v, -1)).split(".")[0]
    data = json.dumps({"m": [mname(m) for m in ms], "a": [round(v) for v in A], "b": [round(v) for v in C] if C else None}, separators=(",", ":"))
    ends = sorted([(Y(A[-1]) / 3, "f", rnd(A[-1]))] + ([(Y(C[-1]) / 3, "y", rnd(C[-1]))] if C else []))
    if len(ends) == 2 and ends[1][0] - ends[0][0] < 9:
        mid = (ends[0][0] + ends[1][0]) / 2
        ends = [(mid - 4.5, *ends[0][1:]), (mid + 4.5, *ends[1][1:])]
    end = "".join(f'<b class="{c}" style="top:{y:.2f}%">{t}</b>' for y, c, t in ends)
    alt = f"₹10,000 put in at the end of {mname(ms[0], True)} was {rnd(A[-1])} by {mname(ms[-1], True)}" + (f"; {bn}, {rnd(C[-1])}" if C else "")
    return (f'<figure class="gr" data-gr=\'{data}\'><figcaption>{B.e(alt)}.</figcaption><div class="gr-k"><span class="f">{B.e(an)}</span>'
            + (f'<span class="y">{B.e(bn[0].upper() + bn[1:])}</span>' if C else "") + '<output></output></div>'
            f'<div class="gr-b"><div class="gr-g">{grid}</div><svg viewBox="0 0 1000 300" preserveAspectRatio="none" aria-hidden="true">'
            + (f'<path class="y" d="{path(C)}"/>' if C else "") + f'<path class="f" d="{path(A)}"/></svg><i class="gr-c"></i>{end}</div><div class="gr-x">{ax}</div></figure>')


def sect(title, body, id_="", note=""):
    return (f'<section class="rs"{f' id="{id_}"' if id_ else ''}><div class="wrap"><div class="rs-h"><h2>{title}</h2>{f"<p>{note}</p>" if note else ""}</div>'
            f'<div class="rs-b">{body}</div></div></section>') if body else ""


def facts(rows):
    return '<dl class="fx">' + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows if v) + "</dl>"


def points(rows):
    """[(figure, sentence)]: a figure and what it means"""
    return '<ul class="pt">' + "".join(f"<li><b>{a}</b><span>{t}</span></li>" for a, t in rows) + "</ul>" if rows else ""


def crumbs(items):
    return '<nav class="cr" aria-label="You are here">' + "".join(f'<a href="{u}">{t}</a>' for t, u in items) + "</nav>"


# ------------------------------------------------------------------ rating history: a cell a month
def history(h):
    """h: [[month, tier, ...]] oldest first"""
    h = [x for x in h if x[1] in RATED]
    if len(h) < 6:
        return "", ""
    h = h[-36:]
    run = 1
    while run < len(h) and h[-run - 1][1] == h[-1][1]:
        run += 1
    n = {t: sum(1 for x in h if x[1] == t) for t in RATED}
    since = (f"Rated {h[-1][1]} in {'every one' if run == len(h) else 'each'} of the last {run} months." if run > 1 else
             f"Rated {h[-1][1]} this month, {h[-2][1]} the month before.")
    good = n["A+"] + n["A"]
    line = f"{since} Over {len(h)} months it was rated A or A+ in {good if good else 'none'}."
    cells = "".join(f'<li class="k-{CLS[x[1]]}" title="{mname(x[0])}: {x[1]}"><span>{x[1]}</span></li>' for x in h)
    return line, (f'<ol class="hi" aria-hidden="true">{cells}</ol><p class="hi-x" aria-hidden="true"><span>{mname(h[0][0])}</span><span>{mname(h[-1][0])}</span></p>')


# ------------------------------------------------------------------ one fund
FLAG = {"chronic_underperformer": "It has trailed its index in most three-year periods.", "risk_without_reward": "It fell more than its index in bad months and was not paid for it.",
        "recent_underperformance": "It has trailed its index in the last year.", "turnaround_unproven": "Its recent lead is not long enough yet to make up for a weak longer record.",
        "closet_indexer": "It holds close to what the index holds, without beating it.", "credit_event": "It had a sharp one-day fall, well below its category, in the last five years.",
        "deep_drawdown": "Its worst fall was much deeper than its group’s.", "mandate_breach": "Its last two portfolios were outside SEBI’s limits for its category."}


def yardstick(f):
    L = f.get("bench_label")
    if L:
        return "the typical fund in its category" if L.startswith("the median") else "a mix of " + re.sub(r"^\s*", "", L).replace(" + ", " and ")
    return f"the {B.iname(f['benchmark'])} index" if f.get("benchmark") else "the typical fund in its category"


def cat_word(c):
    return {"ELSS": "tax-saving (ELSS)", "Banking & PSU": "banking and PSU"}.get(c, c.replace("/", " and ").replace(" & ", " and ").lower())


def group_word(f):
    g = f.get("peer_group") or f["category"]
    return (g.split(": ", 1)[1].lower().replace("esg", "ESG") + " theme" if g.startswith("Thematic") else cat_word(g)) + " funds"


def fund_page(f, peers, twins, hold, hist, series, bench):
    e, nm = B.e, f["_name"]
    c, path, tier = f["category"], f["_url"], f.get("tier")
    rated = tier in RATED
    fam = B.asset_class(c)
    ys, gw = yardstick(f), group_word(f)
    short = "its index" if f.get("benchmark") and not f.get("bench_label") else "its yardstick" if f.get("bench_label") and not f["bench_label"].startswith("the median") else "the typical fund"
    n = len(peers)
    rk = next((i + 1 for i, x in enumerate(peers) if x is f), None)
    r3, e3, r1, e1 = f.get("ret_3Y"), f.get("excess_3Y"), f.get("ret_1Y"), f.get("excess_1Y")
    M = lambda k: med([x.get(k) for x in peers])

    # the answer
    if rated:
        say = f"Rated {tier}: {WORD[tier]}."
        if ok(r3, e3):
            say += f" Over three years it returned {p1(r3)} a year, {ahead(e3, short)}."
    elif "stale" in str(f.get("gate") or ""):
        say = "Not rated: its price has stopped updating, so the scheme may have merged or closed."
    else:
        say = "Not rated yet. We wait for three years of history before judging a fund." if c not in ("Overnight", "Liquid", "Money Market") else "Not rated yet. We wait for a year of history before judging a fund like this."
    sub = f"{e(cat_word(c)[0].upper() + cat_word(c)[1:])} fund from {e(re.sub(r' Mutual Fund$', '', f.get('amc') or '', flags=re.I))}"
    if ok(f.get("age_years")):
        a = f["age_years"]
        sub += f", {'under a year' if a < 1 else f'{int(a)} year' + ('s' if int(a) != 1 else '')} old"
    if ok(f.get("aum_cr")):
        sub += f", {B.cr(f['aum_cr'])}"
    big = f'<p class="bigt g-{CLS[tier]}"><span class="vh">Rating </span>{tier}</p>' if rated else ""
    lu = lineup(peers, f) if rated else ""
    lucap = f'<p class="lu-c">All {n} rated {e(gw)}, the highest score on the left. <a href="/mutual-funds/{B.slug(c)}/">See the list</a></p>' if lu else ""
    top = (f'<div class="wrap ro">{crumbs([("Fund ratings", "/mutual-funds/"), (e(cat_word(c)[0].upper() + cat_word(c)[1:]) + " funds", f"/mutual-funds/{B.slug(c)}/")])}'
           f'<div class="ro-g"><div><h1>{e(nm)}</h1><p class="ro-s">{sub}</p><p class="ro-a">{say}</p></div>{big}</div>{lu}{lucap}</div>')

    # did it beat its index
    rows = ""
    for h, lab in (("1Y", "1 year"), ("3Y", "3 years, a year"), ("5Y", "5 years, a year")):
        r, x = f.get("ret_" + h), f.get("excess_" + h)
        if not ok(r):
            continue
        m = M("ret_" + h)
        rows += (f'<tr><th scope="row">{lab}</th><td><b>{p1(r)}</b></td><td>{p1(r - x) if ok(x) else "–"}</td><td class="{"up" if ok(x) and x > 0 else "dn" if ok(x) else ""}">{signed(x) if ok(x) else "–"}</td>'
                 f'<td class="ph">{p1(m) if m is not None else "–"}</td></tr>')
    yh = "Index" if short == "its index" else "Yardstick" if short == "its yardstick" else "Typical fund"
    tbl = (f'<table class="rt"><thead><tr><th><span class="vh">Period</span></th><th scope="col">This fund</th><th scope="col">{yh}</th><th scope="col">Difference</th><th scope="col" class="ph">Middle of group</th></tr></thead><tbody>{rows}</tbody></table>'
           if rows else "")
    g = ""
    if series:
        months, nav = series
        bv = bench.get(f.get("benchmark")) if f.get("benchmark") and not f.get("bench_label") else None
        g = growth(months, nav, bv, nm, B.iname(f["benchmark"]) if bv else "")
    q1 = {"its index": "Has it beaten its index?", "its yardstick": "Has it beaten its yardstick?"}.get(short, "Has it done better than its group?")
    n1 = f"Its yardstick is {e(ys)}. Every return here is after the fund’s own costs."
    s1 = sect(q1, (g + tbl) if (g or tbl) else "", note=n1)

    # bad months
    pts = []
    dc, uc, md = f.get("downside_capture_3y"), f.get("upside_capture_3y"), M("downside_capture_3y")
    if fam in ("Equity", "Hybrid") and c != "Arbitrage":
        dd, mdd, yr = (f.get("max_drawdown_5y"), M("max_drawdown_5y"), 5) if ok(f.get("max_drawdown_5y")) else (f.get("max_drawdown_3y"), M("max_drawdown_3y"), 3)
        if ok(dd):
            pts.append((p1(abs(dd), 0), f"Its deepest fall in {'five' if yr == 5 else 'three'} years, from a high to the low that followed" + (f". The middle fund in its group fell {p1(abs(mdd), 0)}." if mdd else ".")))
        if ok(dc):
            t = "In months when the index fell, " + (f"it lost ₹{dc:.0f} for every ₹100 the index lost" if dc >= 0 else "it gained")
            pts.append((f"{dc:.0f}%" if dc >= 0 else "0%", t + (f"; the middle fund, ₹{md:.0f}." if md and dc >= 0 else ".")))
        if ok(uc):
            pts.append((f"{uc:.0f}%", f"In months when the index rose, it gained ₹{uc:.0f} for every ₹100."))
        if ok(f.get("hist3y_worst"), f.get("hist3y_best"), f.get("hist3y_pos")) and (f.get("hist3y_n") or 0) >= 50:
            pts.append((f"{p1(f['hist3y_worst'], 0)} to {p1(f['hist3y_best'], 0)}", f"What any three years gave, a year, since {B.mon(str(f['hist3y_from'])[:7])}. {p1(f['hist3y_pos'], 0)} of those periods made money."))
        ttl = "What happened when markets fell?"
    else:
        if ok(f.get("worst_day_3y")):
            pts.append((p1(f["worst_day_3y"], 2), "Its worst single day in three years."))
        if ok(f.get("max_drawdown_3y")):
            pts.append((p1(abs(f["max_drawdown_3y"]), 2), "Its deepest fall in three years, from a high to the low that followed."))
        if ok(f.get("neg_months_3y")):
            pts.append((p1(f["neg_months_3y"], 0), "Of the last 36 months, the share that ended in a loss."))
        if ok(f.get("roll1y_hit_rate")):
            pts.append((p1(f["roll1y_hit_rate"], 0), f"Of all one-year periods, the share in which it was ahead of {'its index' if c == 'Arbitrage' else 'the typical fund'}."))
        ttl = "Has it been steady?"
    s2 = sect(ttl, points(pts))

    # what it owns
    own = ""
    if hold and c != "Arbitrage" and fam != "Debt":
        L, Mi, Sm = f.get("large_pct"), f.get("mid_pct"), f.get("small_pct")
        bits = []
        if ok(f.get("n_stocks"), f.get("top10_pct")):
            bits.append(f"{int(f['n_stocks'])} shares; the ten largest are {f['top10_pct']:.0f}% of the money")
        if f.get("top_sector") and ok(f.get("top_sector_pct")):
            bits.append(f"{e(str(f['top_sector']).lower() if not str(f['top_sector']).isupper() else f['top_sector'])} is the largest sector, at {f['top_sector_pct']:.0f}%")
        lead = f'<p class="rs-l">{". ".join(b[0].upper() + b[1:] for b in bits)}.</p>' if bits else ""
        mix = ""
        if fam == "Equity" and ok(L, Mi, Sm) and L + Mi + Sm > 50:
            rest = max(0, 100 - L - Mi - Sm)
            parts = [("Large companies", L, "a"), ("Mid-sized", Mi, "b"), ("Small", Sm, "c"), ("Cash and other", rest, "d")]
            parts = [x for x in parts if x[1] >= .5]
            mix = ('<div class="mx" aria-hidden="true">' + "".join(f'<i class="m-{k}" style="flex:{v:.1f}"></i>' for _, v, k in parts) + '</div><ul class="mx-k">'
                   + "".join(f'<li><i class="m-{k}"></i>{t} <b>{v:.0f}%</b></li>' for t, v, k in parts) + "</ul>")
        big_ = max(t[2] for t in hold[:10])
        li = "".join(f'<li><span>{e(names.clean_name(re.sub(r"(?i)^ *(eq|equity) *[-:] *", "", str(t[1]))))}</span><i style="--w:{t[2] / big_:.3f}"></i><b>{t[2]:.1f}%</b></li>' for t in hold[:10])
        own = lead + mix + f'<ol class="ho">{li}</ol>'
    s3 = sect("What does it own?", own, note=f"Its ten largest holdings at the end of {mname(str(f['holdings_month']), True)}." if own and f.get("holdings_month") else "")

    # the rating over time
    line, strip = history(hist)
    why = [FLAG[x.strip()] for x in str(f.get("flags") or "").split(",") if x.strip() in FLAG]
    cn = B.cap_note(f)
    extra = (f'<p class="rs-n">{" ".join(why)}</p>' if why else f'<p class="rs-n">{cn}</p>' if cn else "")
    s4 = sect("How has its rating moved?", f'<p class="rs-l">{line}</p>{strip}{extra}' if line else (f'{extra}' if extra else ""),
              note="One mark a month. Months before November 2026 are worked out with today’s rules, using only what was known then." if line else "")

    # what we do
    hold3 = c == "ELSS"
    d = {"A+": "If you hold it, it stays. In this category, new money goes to funds rated A+.",
         "A": "If you hold it, it stays. New money in this category goes to a fund rated A+.",
         "B": "If you hold it, there is no hurry. It gets no new money, and " + ("we look at it when the three-year lock-in on each purchase ends." if hold3 else "we look at it again once you have held it for a year, with the tax worked out first."),
         "C": "If you hold it, we plan the move: " + ("each purchase is locked in for three years, so it is redeemed as those end." if hold3 else "how much, on which dates, and what the tax will be. Often it is done in parts, across two tax years.")}
    tx = {"equity": "Taxed as shares: 20% on gains within a year; after a year, 12.5% on what is above ₹1.25 lakh in a tax year.",
          "debt": "Gains are added to your income and taxed at your slab, however long you hold it.",
          "other": "After two years, gains are taxed at 12.5%; before that, at your slab."}.get(f.get("tax"), "")
    do = f'<p class="rs-l">{d.get(tier, "We do not put new money into a fund we cannot rate.")}</p>' + (f'<p class="rs-n">{tx}{" Units bought in this fund are locked in for three years." if hold3 else ""}</p>' if tx else "")
    s5 = sect("What would we do?", do.replace("bought", "purchased"), note="How our own review rule reads this rating. Your dates and your tax decide the rest.")

    ft = [("NAV", f"{B.inr2(f.get('nav_latest'))} on {B.dmy(f.get('nav_date'))}"), ("Fund size", f"{B.cr(f['aum_cr'])}, {f.get('aum_asof', '')}" if ok(f.get("aum_cr")) else ""),
          ("Expense ratio", f"{f['ter']:.2f}% a year" if ok(f.get("ter")) else ""), ("Yardstick", e(ys[0].upper() + ys[1:])), ("Plan", "Regular, growth"), ("AMFI code", str(f["code"])),
          ("Fund house", e(f.get("amc") or "")), ("Score", f"{f['score']:.0f} of 100" if rated and ok(f.get("score")) else "")]
    s6 = sect("The facts", facts(ft))
    near = [x for x in peers if x is not f][:5] if rated and rk and rk > 5 else [x for x in peers if x is not f][:5]
    s7 = sect(f"The strongest {e(gw)}", '<ul class="nl">' + "".join(f'<li><a href="{x["_url"]}">{e(x["_name"])}</a>{tick_label(x["tier"])}</li>' for x in near) + f'</ul><p class="rs-n"><a href="/mutual-funds/{B.slug(c)}/">All {e(cat_word(c))} funds</a></p>' if near else "")
    desc = f"{nm}: " + (f"rated {tier}, {B._ord(rk)} of {n} {gw}. " if rated and rk else "") + (f"3-year return {p1(r3)} a year, {ahead(e3, short)}. " if ok(r3, e3) else "") + "Returns, falls, holdings and rating history."
    ld = B.crumbs_ld([("Home", "/"), ("Fund ratings", "/mutual-funds/"), (cat_word(c).capitalize() + " funds", f"/mutual-funds/{B.slug(c)}/"), (nm, path)])
    B.write(path, B.page(f"{B.search_name(nm)}: rating, returns and holdings | Aeterna Wealth", desc, path, top + s1 + s2 + s3 + s4 + s5 + s6 + s7 + (JS if g else ""), ld=(ld,)))


# ------------------------------------------------------------------ one category
CAT_SAY = {"Large Cap": "At least 80% in India’s 100 largest companies.", "Mid Cap": "At least 65% in the 101st to 250th largest companies.", "Small Cap": "At least 65% in companies below the 250 largest.",
           "Large & Mid Cap": "At least 35% in large companies and 35% in mid-sized ones.", "Multi Cap": "At least a quarter each in large, mid-sized and small companies.",
           "Flexi Cap": "Large, mid-sized or small: the manager decides.", "Focused": "No more than 30 shares, so each one matters.", "Value / Contra": "Shares the manager thinks are priced too low.",
           "Dividend Yield": "Companies that pay out more of their profit.", "ELSS": "Shares, with a three-year lock-in and the old regime’s deduction.", "Sectoral/Thematic": "One industry or one idea. The widest gap between the best and the worst.",
           "Aggressive Hybrid": "About two-thirds shares, one-third bonds.", "Balanced Advantage": "Moves between shares and bonds as prices change.", "Multi Asset Allocation": "Shares, bonds and gold in one fund.",
           "Balanced Hybrid": "Shares and bonds, near half each.", "Equity Savings": "A third in shares; the rest hedged or in bonds.", "Conservative Hybrid": "Mostly bonds, up to a quarter in shares.", "Arbitrage": "Shares held against futures: steady like a deposit, taxed like shares."}
CAT_SAY.update({"Overnight": "Money lent for one day at a time.", "Liquid": "Loans of up to 91 days. For cash you may need this month.", "Money Market": "Loans of up to a year.", "Ultra Short Term": "Loans of three to six months, on average.",
                "Ultra Short to Short Term": "Loans of six months to a year, on average.", "Short Term": "Loans of one to three years, on average.", "Medium Term": "Loans of three to four years, on average.",
                "Medium to Long Term": "Loans of four to seven years, on average.", "Long Term": "Loans of more than seven years, on average.", "Dynamic Term": "The manager lengthens or shortens the loans as rates change.",
                "Corporate Bond": "At least 80% lent to the highest-rated companies.", "Credit Risk": "Lends to weaker companies for more interest. The risk is a borrower who cannot pay.", "Banking & PSU": "At least 80% lent to banks and public companies.",
                "Gilt": "Lent to the government. No default risk; the price still moves with rates.", "Gilt 10-Year Constant Maturity": "Government bonds of ten years, always.", "Floating Rate": "Loans whose interest moves with the market.", "Debt Sectoral": "Lends within one sector."})


def list_table(fs, start=1, debt=False):
    """the group's funds, best rank first, with a line where the rating changes"""
    out, last, i = [], None, start
    for f in fs:
        t = f.get("tier") if f.get("tier") in RATED else "u"
        cl = f' class="nw"' if last is not None and t != last else ""
        last = t
        x = f.get("excess_3Y")
        fall = f.get("max_drawdown_5y") if ok(f.get("max_drawdown_5y")) else f.get("max_drawdown_3y")
        out.append(f'<tr{cl}><td class="n">{i if t != "u" else ""}</td><th scope="row"><a href="{f["_url"]}">{B.e(f["_name"])}</a></th><td class="t">{tick_label(f.get("tier"))}</td>'
                   f'<td class="ph">{p1(f.get("ret_1Y")) or "–"}</td><td>{p1(f.get("ret_3Y")) or "–"}</td><td class="{"up" if ok(x) and x > 0 else "dn" if ok(x) else ""}">{signed(x) if ok(x) else "–"}</td>'
                   f'<td class="ph">{p1(abs(fall), 1 if debt else 0) if ok(fall) else "–"}</td></tr>')
        i += t != "u"
    return "".join(out)


def table(body, against):
    return (f'<table class="lt"><thead><tr><th class="n"><span class="vh">Rank</span></th><th scope="col">Fund</th><th scope="col" class="t">Rating</th><th scope="col" class="ph">1 year</th><th scope="col">3 years</th>'
            f'<th scope="col"><span class="ph">Against {against}</span><span class="po">Against</span></th><th scope="col" class="ph">Deepest fall</th></tr></thead><tbody>{body}</tbody></table>')


def category_page(c, fs, groups, as_of):
    e, path = B.e, f"/mutual-funds/{B.slug(c)}/"
    fam = B.asset_class(c)
    w = cat_word(c)
    rated = [f for f in fs if f.get("tier") in RATED]
    w3 = [f for f in rated if ok(f.get("excess_3Y"))]
    beat = sum(1 for f in w3 if f["excess_3Y"] > 0)
    f0 = rated[0] if rated else fs[0]
    ys = yardstick(f0)
    typical = ys.startswith("the typical")
    say = CAT_SAY.get(c, "")
    if len(w3) >= 5 and not typical and c != "Sectoral/Thematic":
        say += f" Over three years, {beat} of {len(w3)} were ahead of {ys}, after costs."
    elif c == "Sectoral/Thematic" and w3:
        say += f" Over three years, {beat} of {len(w3)} were ahead of the index for their theme, after costs."
    body = f'<div class="wrap ro">{crumbs([("Fund ratings", "/mutual-funds/")])}<h1>{e(w[0].upper() + w[1:])} funds</h1><p class="ro-a">{say}</p>'
    single = len(groups) == 1
    if not single:
        body += '<p class="jump">' + "".join(f'<a href="#{B.slug(g)}">{e(g.split(": ")[-1])}</a>' for g, _ in groups) + "</p>"
    body += "</div>"
    for g, L in groups:
        R = sorted([f for f in L if f.get("tier") in RATED], key=lambda f: (f.get("peer_rank") or 999, -(f.get("score") or 0)))
        U = sorted([f for f in L if f.get("tier") not in RATED], key=lambda f: f["_name"].lower())
        ag = "typical fund" if typical else "yardstick" if f0.get("bench_label") else "index"
        head = "" if single else f'<h2 id="{B.slug(g)}">{e(g.split(": ")[-1])}</h2>'
        un = ""
        if U:
            un = f'<details class="un"><summary>{len(U)} not rated yet: under three years of history, or too little data</summary><ul class="nl two">' + "".join(f'<li><a href="{f["_url"]}">{e(f["_name"])}</a></li>' for f in U) + "</ul></details>"
        body += f'<section class="rl"><div class="wrap">{head}{lineup(R) if single else ""}{table(list_table(R, debt=fam == "Debt"), ag) if R else ""}{un}</div></section>'
    note = (f"Returns are a year, after costs, to {B.dmy(as_of)}. “Against” is the difference from {e(ys) if c != 'Sectoral/Thematic' else 'the index for the theme'}, in points a year over three years. "
            "Funds are in the order of our score, which describes the past; it is not a forecast. <a href=\"/method/\">How we rate</a>")
    body += f'<div class="wrap"><p class="lt-n">{note}</p></div>'
    a = [f["_name"] for f in rated if f["tier"] == "A+"][:2]
    desc = f"{len(rated)} {w} funds rated on their record: returns after costs, difference from {ys}, and the deepest fall. Data to {B.dmy(as_of)}."
    ld = B.crumbs_ld([("Home", "/"), ("Fund ratings", "/mutual-funds/"), (w.capitalize() + " funds", path)])
    B.write(path, B.page(f"{w[0].upper() + w[1:]} funds in India, rated | Aeterna Wealth", desc, path, body, ld=(ld,)))


# ------------------------------------------------------------------ the hub
def hub(cats, by, as_of):
    e = B.e
    nr = sum(1 for c in cats for f in by[c] if f.get("tier") in RATED)
    na = sum(len(by[c]) for c in cats)
    body = (f'<div class="wrap ro"><h1>Is the fund you hold doing its job?</h1><p class="ro-a">We measure {na:,} funds against the right index and against each other, after costs. {nr:,} have a long enough record to rate.</p>'
            '<button class="find" type="button" data-srch><svg class="ic" aria-hidden="true" viewBox="0 0 256 256" fill="currentColor"><path d="M229.66,218.34l-50.07-50.06a88.11,88.11,0,1,0-11.31,11.31l50.06,50.07a8,8,0,0,0,11.32-11.32ZM40,112a72,72,0,1,1,72,72A72.08,72.08,0,0,1,40,112Z"/></svg>'
            '<span>Type a fund’s name</span></button></div>')
    for fam, txt in FAMILY:
        L = [c for c in cats if B.asset_class(c) == fam]
        rows = ""
        for c in L:
            R = sorted([f for f in by[c] if f.get("tier") in RATED], key=lambda f: ("A+ABC".index(f["tier"]) if f["tier"] != "A" else 1.5, f.get("peer_rank") or 999))
            R = sorted(R, key=lambda f: RATED.index(f["tier"]))
            w = cat_word(c)
            rows += (f'<li><a href="/mutual-funds/{B.slug(c)}/"><b>{e(w[0].upper() + w[1:])}</b><span>{e(CAT_SAY.get(c, ""))}</span>'
                     f'{lineup(R, caption=False) or "<i></i>"}<em>{len(by[c])} funds</em></a></li>')
        body += sect(f"{fam} funds", f'<ul class="cl">{rows}</ul>', id_=fam.lower(), note=txt)
    key = "".join(f'<li><b class="g g-{CLS[t]}">{t}</b><span>{s}</span></li>' for t, s in (("A+", "Among the strongest records in its group. The only funds that get new money."), ("A", "Strong. If you hold it, it stays."),
                                                                                              ("B", "In line with its group. No new money, no hurry."), ("C", "Behind most of its group. We plan the way out, with the tax.")))
    body += sect("What the letters mean", f'<ul class="ky">{key}</ul><p class="rs-n">Each fund is compared only with funds of its own kind. Ratings describe the record so far; they are not a forecast. <a href="/method/">How we rate</a></p>')
    B.write("/mutual-funds/", B.page("Mutual fund ratings in India: every category | Aeterna Wealth", f"{nr:,} equity, hybrid and debt funds rated on their record, after costs, against the right index and their own group. Data to {B.dmy(as_of)}.",
                                     "/mutual-funds/", body, ld=(B.crumbs_ld([("Home", "/"), ("Fund ratings", "/mutual-funds/")]),)))


JS = """<script>[].forEach.call(document.querySelectorAll("[data-gr]"),function(f){var d=JSON.parse(f.dataset.gr),b=f.querySelector(".gr-b"),c=f.querySelector(".gr-c"),o=f.querySelector("output"),n=d.m.length-1;
var r=function(v){return "\\u20b9"+v.toLocaleString("en-IN")};
function at(e){var q=b.querySelector("svg").getBoundingClientRect(),k=Math.max(0,Math.min(n,Math.round((e.clientX-q.left)/q.width*n)));c.style.left=(q.left-b.getBoundingClientRect().left+q.width*k/n)+"px";c.style.opacity=1;
o.textContent=d.m[k]+": "+r(d.a[k])+(d.b?" against "+r(d.b[k]):"")}
b.addEventListener("pointermove",at);b.addEventListener("pointerdown",at);b.addEventListener("pointerleave",function(){c.style.opacity=0;o.textContent=""})})</script>"""


def build(b, funds, hold, urls, as_of, rh, data_dir):
    """funds: the Regular plans of active funds only"""
    global B
    B = b
    by, S_ = {}, {}
    for f in funds:
        by.setdefault(f["category"], []).append(f)
    for p in (data_dir / "series").glob("*.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        if p.stem == "bench":
            bench, bmonths = d["tri"], d["months"]
        elif "nav" in d and "months" in d:
            for c, v in d["nav"].items():
                S_[int(c)] = (d["months"], v)
    order = list(CAT_SAY)
    cats = sorted(by, key=lambda c: (order.index(c) if c in order else 99, c))
    hub(cats, by, as_of)
    urls.append(("/mutual-funds/", "daily", "0.9"))
    for c in cats:
        gr = {}
        for f in by[c]:
            gr.setdefault(f.get("peer_group") or c, []).append(f)
        groups = sorted(gr.items(), key=lambda x: ("Other" in x[0], -len(x[1])))
        category_page(c, by[c], groups if c == "Sectoral/Thematic" else [(c, by[c])], as_of)
        urls.append((f"/mutual-funds/{B.slug(c)}/", "daily", "0.8"))
        for g, L in groups:
            peers = sorted([f for f in L if f.get("tier") in RATED], key=lambda f: (f.get("peer_rank") or 999, -(f.get("score") or 0)))
            for f in L:
                sr = S_.get(f["code"])
                if sr and sr[0] != bmonths:
                    pos = {m: i for i, m in enumerate(sr[0])}
                    sr = (bmonths, [sr[1][pos[m]] if m in pos else None for m in bmonths])
                fund_page(f, peers, None, hold.get(f.get("pair_key")) or [], rh.get(str(f["code"])) or [], sr, bench)
                urls.append((f["_url"], "daily", "0.6"))
    return cats
