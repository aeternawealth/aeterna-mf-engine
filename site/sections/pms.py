"""PMS ratings: /pms/ and a page for each strategy whose manager decides (in search results only when site/index_release.json lists it).
Ratings come from tools/pms_build.py (docs/thesis_pms_ratings.md) in site/data/pms.json; nothing is rated here.
Pages carry no registration number for this business and no platform names (AGENTS.md, "PMS ratings")."""
import json
import re
from collections import Counter

import closings
import kit as K
import nav
from sections import products as P
from sections.funds import standing

B = None
GROUPS = (("Large and multi cap", "large-and-multi-cap", "Larger companies, or a mix of sizes"), ("Mid and small cap", "mid-and-small-cap", "Smaller companies, wider swings"),
          ("Hybrid and multi-asset", "hybrid", "Shares with bonds, gold or cash"), ("Debt", "debt", "Bonds and other loans"))
RATED = ("A+", "A", "B", "C")
CLS = {"A+": "ap", "A": "a", "B": "b", "C": "c"}
TOP = 8                                           # shown in each group before the fold
LOOK = {"alpha": "Lead over its index, allowing for how much risk it took", "ir": "How steady that lead was", "hit_m": "Months ahead of the index", "hit_12m": "One-year stretches ahead of the index", "half_min": "Ahead in both halves of its record",
        "down_capture": "How little it lost in months the index fell", "vol": "How calm the ride was", "rel_dd": "Its deepest fall, against the index’s", "ex_ann": "Lead over a typical high-quality bond fund", "sortino": "Return for each unit of loss", "max_dd": "Its deepest fall"}
WEIGHTS = {"Equity": {"alpha": 20, "ir": 15, "hit_m": 15, "hit_12m": 10, "half_min": 10, "down_capture": 10, "vol": 10, "rel_dd": 10},      # as W_EQUITY and the others in tools/pms_build.py
           "Hybrid and multi-asset": {"alpha": 20, "ir": 15, "hit_12m": 15, "sortino": 15, "rel_dd": 15, "down_capture": 10, "vol": 10},
           "Debt": {"ex_ann": 25, "sortino": 20, "ir": 15, "hit_12m": 15, "max_dd": 15, "vol": 10}}
e, ok = K.esc, lambda *v: all(isinstance(x, (int, float)) and x == x for x in v)


def pc(v, d=1):
    return f"{v:.{d}f}%".replace("-", "−")


def sg(v, d=1):
    t = f"{abs(v):.{d}f}"
    return t if not float(t) else ("+" if v > 0 else "−") + t


def firm(s):
    s = re.sub(r"\bL(?:mi|imi?|im|mt)ted\b", "Limited", s).replace("Interrmediates", "Intermediates")       # slips in the source, put right on the page
    t = re.sub(r"(?i)\s*\(formerly.*?\)|\b(private|pvt\.?|public) (limited|ltd\.?)\b|\b(llp|limited|ltd\.?)\b", "", s).strip(" ,.")
    return " ".join(w.upper() if w.upper() in ("ICICI", "HDFC", "UTI", "SBI", "NJ", "PMS", "LIC", "ASK", "JM", "IIFL", "DSP", "PGIM", "BNP") else w for w in t.split())


def yard(s):
    """(what it is measured against, a short word for it)"""
    y = ((s.get("yard") or {}).get("name") or "").replace(" TRI", "")
    if s["group"] == "Equity" and y:
        return f"the {y}", "its index"
    if not y:
        return "", "its yardstick"
    y = re.sub(r" \+ 0% .*|^0% [^+]*\+ ", "", y)
    y = y.replace("median high-quality bond fund", "typical high-quality bond fund")
    return ("a " + y if s["group"] == "Debt" else "the " + y if " + " not in y else "a mix of " + y.replace(" + ", " and ").replace("100% ", "")), "its yardstick"


def crore(v):
    return B.cr(v).replace(" cr", " crore")


def ahead(v, noun):
    t = f"{abs(v):.1f}"
    return f"level with {noun}" if not float(t) else f"{t} points a year {'ahead of' if v > 0 else 'behind'} {noun}"


def letter(t):
    return f'<span class="g g-{CLS[t]}">{t}</span>' if t in RATED else '<span class="g g-u">Not rated</span>'


def url(s):
    return f"/pms/{s['mslug']}/{s['slug']}/"


def lead(s):
    a, y = (s.get("apmi") or {}).get("r3y"), (s.get("yr") or {}).get("r3y")
    return a - y if ok(a, y) else None


def name(s):
    return re.sub(r"\s*\((?i:formerly)[^)]*\)", "", s["name"]).strip()


# ================================================================ one strategy
def after(m, k=1):
    y, n = int(m[:4]), int(m[5:7]) - 1 + k
    return f"{y + n // 12}-{n % 12 + 1:02d}"


def stretches(ms):
    """the months a manager reported, as unbroken stretches: [(first, one past the last)] into the list"""
    cut = [0] + [i for i in range(1, len(ms)) if after(ms[i - 1]) != ms[i]] + [len(ms)]
    return list(zip(cut, cut[1:]))


def missing(ms):
    """the months between the first and the last with no report, in words"""
    out = [(after(ms[a - 1]), after(ms[a], -1)) for a, _ in stretches(ms)[1:]]
    w = [P.month(a) if a == b else f"{P.month(a)} to {P.month(b)}" for a, b in out]
    return " and ".join([", ".join(w[:-1]), w[-1]] if len(w) > 1 else w)


def drawn(s):
    """the longest stretch without a missing month, the latest of equals. A line never crosses a month nobody reported."""
    return max(stretches(s["months"]), key=lambda t: (t[1] - t[0], t[0]))


def grown(rates, start=50.0):
    v = [start]
    for x in rates:
        v.append(v[-1] * (1 + x / 100))
    return v


def growth(s):
    """(drawing, heading, a line on months left out): ₹50 lakh in it and in what it is measured against, over the same calendar months"""
    a, z = drawn(s)
    r, b, ms = s["r"][a:z], (s.get("b") or [])[a:z], s["months"][a:z]
    if len(r) < 13 or not ok(*r):
        return "", "", ""
    vals = [grown(r)] + ([grown(b)] if len(b) == len(r) and ok(*b) else [])
    ser = [("This strategy", vals[0], "main")] + ([(yard(s)[1].capitalize(), vals[1], "quiet")] if len(vals) > 1 else [])
    say, short = lambda v: f"₹{round(v, 1):g} lakh", lambda m: f"{P.month(m)[:3]} ’{m[2:4]}"
    mid = [(i + 1, str(int(m[:4]) + 1)) for i, m in enumerate(ms) if m.endswith("-12") and .22 < (i + 1) / len(ms) < .8]
    mid = mid if any(.4 < i / len(ms) < .62 for i, _ in mid) else []                     # a phone has room for one between the ends
    x = [(0, short(ms[0])), *mid, (len(ms), short(ms[-1]))]
    draw = re.sub(r'viewBox="0 0 (\d+) (\d+)"', lambda v: f'viewBox="0 -18 {v[1]} {int(v[2]) + 18}"', K.lines(ser, x, say, at=["At the start"] + [P.month(m) for m in ms], over=True))      # room above for the name of a line that ends at the top
    whole = z == len(s["months"])
    head = f"₹50 lakh, from {P.month(ms[0])}" if whole else f"₹50 lakh, {P.month(ms[0])} to {P.month(ms[-1])}"
    note = f"We have no report for {missing(s['months'])}. The lines cover {P.month(ms[0])} to {P.month(ms[-1])}, the longest stretch without a gap." if len(stretches(s["months"])) > 1 else ""
    return K.figure(draw, label=f"₹50 lakh from {P.month(ms[0])} to {P.month(ms[-1])} became {say(vals[0][-1])}" + (f", and {say(vals[1][-1])} in {yard(s)[0]}" if len(vals) > 1 else "")), head, note


def deepest(rates, parts):
    """the deepest fall in %, inside unbroken stretches only"""
    low = 0.0
    for a, z in parts:
        top = 1.0
        for v in grown(rates[a:z], 1.0):
            top = max(top, v)
            low = min(low, v / top - 1)
    return abs(low) * 100


def years_ahead(s):
    """share of one-year stretches ahead of the yardstick, each of twelve months in a row"""
    w = [grown(s["r"][i:i + 12], 1)[-1] > grown(s["b"][i:i + 12], 1)[-1] for a, z in stretches(s["months"]) for i in range(a, z - 11)]
    return sum(w) / len(w) if len(w) >= 6 else None


def apart(s, D):
    """the manager's own three-year figure against its monthly figures for the same 36 months, in points a year; None if a month is missing"""
    a, z = stretches(s["months"])[-1]
    own = (s.get("apmi") or {}).get("r3y")
    return (grown(s["r"][z - 36:z], 1)[-1] ** (1 / 3) - 1) * 100 - own if z - a >= 36 and s["months"][-1] == D["as_of"] and ok(own) else None


def strategy(D, s, peers, urls):
    path, nm, house, A, Y, m = url(s), name(s), firm(s["manager"]), s.get("apmi") or {}, s.get("yr") or {}, s.get("m") or {}
    t, (y, short), d = s.get("tier") if s.get("tier") in RATED else None, yard(s), lead(s)
    rows, n = [], len(peers)
    grp = (s.get("peer_group") or s.get("style_group") or s["group"])
    if t:
        st = standing(t, bool(s.get("flag"))) if n > 4 else f"Only {n} strategies of its kind are rated, too few for a place to mean much"
        rows.append(("If you hold it", f"{st}. " + {"C": "A C is not an instruction to leave. Look first at the tax, and at the exit load in your agreement.", "B": "A B is not an instruction either way. Look first at what this money is for, and when you will need it."}.get(
            t, f"An {t} is not an instruction to add to it. Look first at what else you hold, and when you will need this money.")))
    else:
        why = "It has the record. Its first rating comes at the next quarterly review." if s.get("pending") else (str(s.get("why_unrated") or "Its record is too short, or it is too small, to judge fairly").rstrip(".") + ".")
        rows.append(("Why not", e(why)))
    if ok(A.get("r3y")):
        rows.append(("Over three years", f"{pc(A['r3y'])} a year after fees" + (f", {ahead(d, e(y))}." if ok(d) else ".")))
    elif ok(A.get("r1y")):
        rows.append(("Over one year", f"{pc(A['r1y'])} after fees" + (f", {f'{abs(A['r1y'] - Y['r1y']):.1f} points {'ahead of' if A['r1y'] >= Y['r1y'] else 'behind'} {e(y)}'}." if ok(Y.get("r1y")) and y else ".")))
    if s.get("flag"):
        rows.append(("Held at B", e(s["flag"].replace("Assets shrinking: c", "C").rstrip(".")) + "."))
    elif t in ("A+", "A") and ok(d) and d <= 0:
        rows.append(("Its letter", f"It dates from the {P.month(D['review'])} review. Letters are looked at again at the next one, with figures to {P.month(D['next_review'])}."))
    big = (f'<div class="pm-at"><p class="pm-key">{nav.link("/pms/#how", "Our rating, from A+ to C")}</p><p class="pm-l g-{CLS[t]}"><span class="vh">Rated </span>{t}</p><p class="pm-pl">{K.hl(f'{K._ord(s["place"])} of {n}')} rated {e(grp.lower())} strategies</p>'
           f'<p class="pm-dt">Letter set on figures to {P.month(D["review"])}<br>Next review: figures to {P.month(D["next_review"])}</p></div>' if t else f'<p class="pm-no">Not rated{" yet" if s.get("pending") or re.search("record|months|short|small|crore", str(s.get("why_unrated") or "record")) else ""}</p>')
    top = (f'<div class="wrap kt-o pm-o"><nav class="cr" aria-label="You are here">{nav.link("/pms/", "All PMS ratings")}</nav><h1>{e(nm)}</h1><p class="pm-sub">{e(grp)}, from {e(house)}{f", {crore(s["aum"])}" if ok(s.get("aum")) else ""}</p>'
           f'<div class="pm-two">{big}<dl>' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in rows) + f'</dl><p class="kt-fine">{P.NOT_VERIFIED.format(P.month(D["as_of"]))} It is not a forecast or a recommendation.</p></div></div>')
    rt = [(lab, pc(A[k]), pc(Y[k]) if ok(Y.get(k)) else "–", sg(A[k] - Y[k]) if ok(Y.get(k)) else "–") for k, lab in (("r1y", "1 year"), ("r2y", "2 years, a year"), ("r3y", "3 years, a year"), ("r5y", "5 years, a year")) if ok(A.get(k))]
    Yn = "Index" if s["group"] == "Equity" else "Yardstick"
    tbl = K.table(["Period", "This strategy", Yn, "Difference"], rt, num=(1, 2, 3), fit=True, cls="pm-rt") if rt else ""
    if ok(A.get("r5y")) and len(s["months"]) < 60:
        tbl += f'<p class="kt-fine">The five-year return is the manager’s own figure, as reported to APMI. Our month-by-month record begins in {P.month(s["months"][0])}, so we cannot check the years before it.</p>'
    g, head_, gap = growth(s)
    parts, since, off = stretches(s["months"]), P.month(s["months"][0]), apart(s, D)
    span = (int(s["months"][-1][:4]) - int(s["months"][0][:4])) * 12 + int(s["months"][-1][5:7]) - int(s["months"][0][5:7]) + 1
    notes = f'<p class="kt-fine pm-gap">{gap}</p>' if gap else ""
    if g and off is not None and abs(off) > 1:
        tbl += '<p class="kt-fine">The line adds up the manager’s monthly figures. The table uses the longer returns the manager reports. The two do not match here, and we do not know why.</p>'
    ret = K.section(g + notes + tbl, head_ or "Its returns so far", f"Measured against {e(y)}" + {"Equity": ", which its returns follow most closely.", "Debt": ", as every debt strategy is."}.get(s["group"], ", the blend its returns follow most closely.") if y else "", "returns") if g or tbl else ""
    why = ""
    if t and s.get("pct"):
        W = WEIGHTS[s["group"]]
        L = [(LOOK[k] if s["group"] == "Equity" else LOOK[k].replace("the index’s", "its yardstick’s").replace("the index", "its yardstick").replace("its index", "its yardstick"), f"{s['pct'][k] * w:.1f}", str(w)) for k, w in W.items() if ok(s["pct"].get(k))]
        why = K.section(K.table(["What we look at", "Points", "Out of"], L + [(("Score", f"{s['score']:.1f}", "100"), "tot")], num=(1, 2), fit=True, cls="pm-why"), f"Why {'an' if t[0] == 'A' else 'a'} {t}?", f"The points move every month, the letter once a quarter. {nav.link('/method/#pms', 'How we rate')}", "why")
    pts = []
    if len(parts) > 1 and ok(m.get("max_dd")):                # a fall or a year that runs across a missing month is not a fact
        m = {**m, "max_dd": deepest(s["r"], parts), "bench_dd": deepest(s["b"], parts), "hit_12m": years_ahead(s)}
    if ok(m.get("max_dd")):
        pts.append(f"Its deepest fall, month end to month end, was {pc(abs(m['max_dd']), 2 if s['group'] == 'Debt' else 0)}." + (f" {short.capitalize()} fell {pc(abs(m['bench_dd']), 2 if s['group'] == 'Debt' else 0)} at its worst." if ok(m.get("bench_dd")) else ""))
    if s["group"] == "Equity" and ok(m.get("down_capture"), m.get("up_capture")) and m["down_capture"] >= 0:
        pts.append(f"In months when the index fell, it lost ₹{m['down_capture'] * 100:.0f} for every ₹100 the index lost. In months when the index rose, it gained ₹{m['up_capture'] * 100:.0f} for every ₹100.")
    if ok(m.get("hit_12m")):
        pts.append(f"It was ahead of {short} in {m['hit_12m'] * 100:.0f} of every 100 one-year stretches.")
    cal = [(yy, c) for yy, c in sorted((s.get("cal") or {}).items()) if ok(c.get("r"))]
    mon = lambda x: P.month(x)[:3]
    ct = K.table(["Year", "This strategy", Yn, "Difference"], [(yy + ("" if c["n"] == 12 else f", {c['n']} months" if int(c["to"][5:7]) - int(c["from"][5:7]) + 1 != c["n"] else f", {mon(c['from'])} to {mon(c['to'])}"), pc(c["r"]), pc(c["b"]) if ok(c.get("b")) else "–", sg(c["r"] - c["b"]) if ok(c.get("b")) else "–") for yy, c in cal], num=(1, 2, 3), fit=True, cls="pm-rt") if len(cal) > 1 else ""
    falls = K.aside("When markets fell", '<ul class="kt-pts">' + "".join(f"<li>{x}</li>" for x in pts) + "</ul>" + (K.more("Year by year", ct) if ct else ""), id="falls") if pts else (K.section(ct, "Year by year", id="falls") if ct else "")
    near = ""
    if t:
        i = s["place"] - 1
        part = peers[max(0, min(i - 2, n - 5)):][:5]
        near = "<div><h3>Beside it, by score</h3><ul class='nl pm-nl'>" + "".join(f'<li{" class=me" if q is s else ""}>' + (f"<b>{e(name(q))}<small>{e(firm(q['manager']))}</small></b>" if q is s else f'<a href="{url(q)}">{e(name(q))}<small>{e(firm(q["manager"]))}</small></a>') + letter(q["tier"]) + "</li>" for q in part) + "</ul></div>"
    fx = [("Portfolio manager", e(house)), ("Size", crore(s["aum"]) if ok(s.get("aum")) else ""), ("Monthly record", f"{len(s['months'])} of {span} months, from {since}" if span != len(s["months"]) else f"From {since}"), ("Measured against", e(y[0].upper() + y[1:]) if y else "")]
    dl = '<div>' + ('<h3>The plain facts</h3>' if near else "") + '<dl class="pm-fx">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in fx if b) + "</dl></div>"
    also = K.section(f'<div class="pm-end{"" if near else " no"}">{near}{dl}</div>', "Its neighbours, and the facts" if near else "The plain facts", id="facts")
    row = (path, "Thinking about this one?", "Tell us the sum, what it is for, and what you already hold. We look at whether it adds something to that.", "Ask us about it",
           f"Hello Aeterna, we are looking at {nm} from {house}. The sum is ₹____, and it is for ____.", ("/invest/pms/", "How a PMS works"))
    title = f"{nm}, {house}"
    head = title if len(title) <= 60 else f"{nm}, {house.split()[0]}" if len(nm) <= 45 else nm[:45].rsplit(" ", 1)[0].rstrip(" ,-&(/") + f", {house.split()[0]}"      # never the strategy without its manager
    desc = f"{head}: " + (f"rated {t}, {K._ord(s['place'])} of {n} in its group. " if t else "not rated yet. ") + (f"{pc(A['r3y'])} a year over three years, after fees. " if ok(A.get("r3y")) else "") + "Its record, falls and the points behind its score."
    if path not in RELEASE:
        B.NOINDEX_PATHS.add(path)
    closings.TABLE.append(row)
    K.put(B, urls, path, f"{head} PMS: rating and returns", desc, f'<div class="pm">{top}{ret}{why}{falls}{also}</div>' + K.nexts(None, ("/invest/pms/", "How a PMS works", "Fees, tax, and what we ask you first."), ("/pms/", "All PMS ratings", "Every strategy, in its group.")), "0.4")
    closings.TABLE.pop()


# ================================================================ all of them
# Who opens it: someone with a strategy's name in hand, or a sum and no name. The worry: which of these is any good?
# After a minute they have found theirs and its place, or seen the strongest of each kind and how far apart the ends are.
def out_of_step(s, L, review):
    """a few words for a row whose letter is below that of a strategy just under it"""
    at = lambda q: RATED.index(q["tier"])
    if not any(at(q) < at(s) for q in L[s["place"]:s["place"] + 3]):
        return ""
    return "Held at B: clients took out over 30% of the money in a year" if "took out" in str(s.get("flag")) else f"Letter set on {P.month(review).split()[0]} figures, before it moved here"


def group_table(L, equity, all_, review):
    r = []
    for s in L:
        d, odd = lead(s), out_of_step(s, all_, review)
        r.append((f'<a href="{url(s)}" data-n="{e((name(s) + " " + firm(s["manager"])).lower())}" data-h="{e(firm(s["manager"]))}" data-t="{s["tier"]}" data-p="{K._ord(s["place"])} of {s["n"]}">{e(name(s))}</a><small>{e(firm(s["manager"]))}</small>{f"<small>{odd}</small>" if odd else ""}', letter(s["tier"]),
                  pc(s["apmi"]["r1y"]) if ok(s["apmi"].get("r1y")) else "–", pc(s["apmi"]["r3y"]) if ok(s["apmi"].get("r3y")) else "–", sg(d) if ok(d) else "–"))
    return K.table(["Strategy", "Rating", "1 year", "3 years, a year", "Against index" if equity else "Against yardstick"], r, num=(2, 3, 4), fit=True, cls="pm-lt")


def hub(D, S, G, urls):
    n_rated, upto = sum(len(L) for L in G.values()), P.month(D["as_of"])
    tabs = '<div class="pm-tabs" role="group" aria-label="Kind of strategy" hidden>' + "".join(f'<button type="button" data-pm="{i}" aria-pressed="{"true" if k == 0 else "false"}">{g.split(' and multi-a')[0]}</button>' for k, (g, i, _) in enumerate(GROUPS)) + "</div>"
    lists = ""
    for g, i, line in GROUPS:
        L = G[g]
        c = Counter(s["tier"] for s in L)
        lists += (f'<section class="pm-g" id="{i}"><h3>{g}</h3><p>{line}. {len(L)} rated: ' + ", ".join(f"{c[t]} {letter(t)}" for t in RATED if c[t]) + f"</p>{group_table(L[:TOP], g in ('Large and multi cap', 'Mid and small cap'), L, D['review'])}"
                  + (K.more(f"The other {len(L) - TOP}", group_table(L[TOP:], g in ("Large and multi cap", "Mid and small cap"), L, D["review"])) if len(L) > TOP else "") + "</section>")
    pts = [dict(name=name(s), url=url(s), tier=s["tier"], group=s["peer_group"], x=s["m"]["vol"], y=(lead(s), s["apmi"]["r1y"] - s["yr"]["r1y"] if ok(s["apmi"].get("r1y"), s["yr"].get("r1y")) else None))
           for g in ("Large and multi cap", "Mid and small cap") for s in G[g] if ok(lead(s), s["m"].get("vol"))]
    chart = K.scatter(pts, ("How much its value swings", "%"), [("3 years", "ahead of its index, points a year"), ("1 year", "ahead of its index over the year, points")]).replace("<th scope=\"col\">Fund</th>", '<th scope="col">Strategy</th>').replace("The same funds as a table", "The same strategies as a table").replace("Chart of funds. Arrow keys move between funds", "Chart of strategies. Arrow keys move between them")
    sp = [(g, P.pms_spread(g)) for g, _, _ in GROUPS[:2]]
    apart = K.table(["₹50 lakh became", "Weakest tenth, at most", "The middle", "Strongest tenth, at least"], [(g, P.lakh(x["low"]), P.lakh(x["mid"]), K.hl(P.lakh(x["top"])) if k == 0 else P.lakh(x["top"])) for k, (g, x) in enumerate(sp)], num=(1, 2, 3), cls="pm-ap", note="After fees, over the three years to " + upto + ". Strategies that closed on the way are not in the count.")
    nr = sorted((s for s in S if s.get("tier") not in RATED), key=lambda s: name(s).lower())
    names = K.more(f"The {len(nr)} not rated yet", '<ul class="nl two">' + "".join(f'<li><a href="{url(s)}" data-n="{e((name(s) + " " + firm(s["manager"])).lower())}" data-h="{e(firm(s["manager"]))}" data-t="" data-p="Not rated">{e(name(s))}</a></li>' for s in nr) + "</ul>")
    find = '<div class="pm-find" data-pm-find hidden><label><svg class="ic" aria-hidden="true" viewBox="0 0 256 256" fill="currentColor"><path d="M229.66,218.34l-50.07-50.06a88.11,88.11,0,1,0-11.31,11.31l50.06,50.07a8,8,0,0,0,11.32-11.32ZM40,112a72,72,0,1,1,72,72A72.08,72.08,0,0,1,40,112Z"/></svg><span class="vh">Type a strategy or a manager</span><input type="search" autocomplete="off" placeholder="Type a strategy or a manager"></label><ul aria-live="polite"></ul></div>'
    body = (
        '<div class="pm">' + K.opening("Find the manager worth your ₹50 lakh.", f"India’s portfolio managers run {D['n_all']:,} strategies. We measure them after fees, each against the index it follows most closely, and rate those with a long enough record.", "question", "/pms/", actions=find,
                  facts=[("Money with portfolio managers", f"₹{D['aum_all'] / 1e5:.2f} lakh crore"), ("Strategies you can look up", str(len(S))), ("Rated", str(n_rated)), ("Figures to", upto)])
        + K.section(tabs + lists, "The strongest records", "In order of this month’s score. The letter moves only once a quarter, so a few sit out of step.", "groups")
        + K.section(apart, f"Choosing well was worth {K.words(round((sp[0][1]['top'] - sp[0][1]['low']) / 1e5) * 1e5)}", "Same sum, same three years, same kind of shares. This is why we measure all of them.", "apart")
        + K.wide(f"All {len(pts)} that hold shares, on one chart", chart, "Higher is further ahead of its index. Further left is a calmer ride.", "chart")
        + K.aside("How a letter is earned", "<p>Seventy points of every hundred are for skill: the lead over the index, how steady it was, and whether it showed in both halves of the record. Thirty are for care: how little was lost when markets fell.</p>"
                  f"<p>To be rated, a strategy needs a reported three-year return, at least 24 monthly figures and ₹100 crore. It stays until it falls below ₹75 crore. Letters are set four times a year; the next review uses figures to {P.month(D['next_review'])}. {nav.link('/method/#pms', 'How we rate')}</p><p>If you invest through us, the portfolio manager pays us. We tell you the amount before you invest, and it plays no part in the letter. {nav.link('/how-we-are-paid/', 'How we are paid')}</p>{names}", id="how")
        + K.aside("Where the figures come from", f'<p>{P.NOT_VERIFIED.format(upto)}</p><p>A rating describes the record so far. It is not a forecast or a recommendation. The source is the monthly reports of APMI, the association of portfolio managers.</p>', id="source")
        + K.nexts(None, ("/invest/pms/", "How a PMS works", "Fees, tax, and what we ask you first."), ("/learn/pms-vs-mutual-funds/", "A PMS, or more mutual funds?", "The same money both ways.")) + "</div>")
    K.put(B, urls, "/pms/", "PMS ratings and returns in India, after fees", f"{n_rated} portfolio management strategies rated after fees, each against the index it follows. Look up a manager, see the strongest records, and how far apart they are.", body, "0.9")


def build(b, urls):
    global B, RELEASE
    B = P.B = b
    RELEASE = set(json.loads((B.S / "index_release.json").read_text(encoding="utf-8"))["pages"])
    D = json.loads((B.S / "data" / "pms.json").read_text(encoding="utf-8"))
    S = [s for s in D["strategies"] if s.get("service") == "D" and s.get("months")]
    G = {}
    for g, _, _ in GROUPS:
        G[g] = sorted((s for s in S if s.get("peer_group") == g and s.get("tier") in RATED), key=lambda s: s["rank"])      # one waiting for its first review has a rank but no letter
        for i, s in enumerate(G[g]):
            s["place"], s["n"] = i + 1, len(G[g])
    hub(D, S, G, urls)
    for s in S:
        strategy(D, s, G.get(s.get("peer_group"), []), urls)
    print(f"PMS: {len(S)} strategy pages, {sum(map(len, G.values()))} rated")
