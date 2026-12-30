"""How we rate: /method/, one page. The weights are read from the engine's own rules (engine/config.py, tools/pms_build.py) and
the results from site/method_results.json, so the page cannot say something the engine does not do.

The house rule, "New money goes only to funds rated A+ or A", is printed here and nowhere else, beside its evidence.

Who opens it: someone who has seen a letter on a fund they hold and doubts it. After a minute they know what a letter is made
of, how often it was right, and in which years it was wrong."""
import ast
import json

import kit as K

from . import _fund_data as D
from . import _fund_kinds as W

CLOSING = (
    ("/method/", "A letter is where we begin", "What matters after it is when you purchased the fund, the tax, and what the money is for. Send us what you hold and we read it together.",
     "Ask how we would read yours", "Hello Aeterna, we have read how you rate funds and would like to ask about the ones we hold.", ("/invest/portfolio-review/", "What the review covers")),
)
RATED = D.RATED
EQ = [("Most kinds", "Flexi Cap"), ("Large and mid", "Large & Mid Cap"), ("Mid cap", "Mid Cap"), ("Small cap", "Small Cap"), ("Focused", "Focused")]
FI = [("Hybrid", "Aggressive Hybrid"), ("Arbitrage", "Arbitrage"), ("Short debt", "Liquid"), ("Longer debt", "Corporate Bond"), ("Credit risk", "Credit Risk")]


def kind(c):
    return W.WORD.get(c, c.replace(" & ", " and ").lower())


def pairs(items):
    return '<dl class="mt-d">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in items) + "</dl>"


def n1(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def in100(v):
    return "–" if v is None else f"{v * 100:.0f}"


def equity_table():
    """what each equity model weighs; the lead over the index in recent months is one row"""
    cols, order = [], []
    for _, c in EQ:
        col = {}
        for k, w, h in D.rules(c):
            key = "lead" if k.startswith("mom_") else D.say(k, h)
            col[key] = col.get(key, 0) + w
            if key not in order:
                order.append(key)
        cols.append(col)
    rows = [("Lead over the index, last 1 to 12 months" if k == "lead" else k, *(n1(c[k]) if k in c else "" for c in cols)) for k in order]
    return K.table(["What we look at", *(a for a, _ in EQ)], [*rows, (("Score", *(n1(sum(c.values())) for c in cols)), "tot")], num=range(1, 6), fit=True, cls="mt-w")


def other_table():
    cols, order = [], ["Return", "Protection", "Consistency", "Credit", "Cost", "Size"]
    for _, c in FI:
        col, p = {}, D.proto(c)
        for part, w, _ in p.values():
            col[part] = col.get(part, 0) + w
        s = sum(col.values())
        cols.append({k: v * 100 / s for k, v in col.items()})
    assert not {k for c in cols for k in c} - set(order), "a part of the score this page does not name"
    rows = [(D.PART[k][0], *(f"{c[k]:.0f}" if k in c else "" for c in cols)) for k in order]
    return K.table(["What we look at", *(a for a, _ in FI)], [*rows, (("Score", *("100" for _ in cols)), "tot")], num=range(1, 6), fit=True, cls="mt-w",
                   note="Parts of 100, rounded, so a column may add to 99 or 101.")


def pms_weights(root):
    out = {}
    for node in ast.parse((root / "tools" / "pms_build.py").read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("W_EQUITY", "W_DEBT", "W_HYBRID"):
            out[node.targets[0].id] = {k: abs(v) for k, v in ast.literal_eval(node.value).items()}
    return out


PMS = {"alpha": "Return beyond what its index and its risk explain", "ex_ann": "Lead over its yardstick, a year", "ir": "Steadiness of its lead", "hit_m": "Share of months ahead", "hit_12m": "Share of twelve-month spells ahead",
       "half_min": "Ahead in both halves of its record", "down_capture": "Share of the index’s falls it took", "vol": "How little it moves about", "rel_dd": "Worst fall, against its index’s", "sortino": "Return for the bad months it took",
       "max_dd": "Worst fall"}


def pms_table(root):
    w = pms_weights(root)
    cols = [w[k] for k in ("W_EQUITY", "W_HYBRID", "W_DEBT")]
    order = list(dict.fromkeys(k for c in cols for k in c))
    return K.table(["What we look at", "Shares", "A mix", "Debt"], [*((PMS[k], *(str(c.get(k, "")) for c in cols)) for k in order), (("Score", *(str(sum(c.values())) for c in cols)), "tot")], num=(1, 2, 3), fit=True, cls="mt-w")


def build(B, urls):
    res = json.loads((B.S / "method_results.json").read_text(encoding="utf-8"))
    yr, post, pre = res["years"], res["windows"]["post"], res["windows"]["pre"]
    bad = [y for y, v in yr.items() if v["A+"] < v["all"]]
    words = "zero one two three four five six seven eight nine ten eleven twelve thirteen".split()
    count = lambda n: words[n] if n < len(words) else str(n)
    listed = lambda L: ", ".join(L[:-1]) + " and " + L[-1] if len(L) > 1 else L[0]
    top = K.opening("How we rate a fund, with every year of the test",
                    f"A letter is good for seeing how a fund’s record so far compares with other funds of its kind. It cannot tell you what the fund will do next, or what you should do with it. In our test of the equity rules on Regular plans, {K.hl(f'{post['A+'] * 100:.0f}&nbsp;of&nbsp;every&nbsp;100')} A+ ratings were ahead of their index a year later from 2020 to 2025, and {in100(pre['A+'])} from 2018 to 2020. For all ratings together it was {in100(post['all'])} and {in100(pre['all'])}. "
                    f"In {count(len(bad))} of the {count(len(yr))} years, {listed(bad)}, the A+ funds did worse than the rest.", "finding", "/method/",
                    facts=[("Letters checked", "Once a month, on the 20th from January 2027"), ("Live on this site", "The same day"), ("The test covers", f"{res['funds']} funds, {res['from'][:4]} to {res['to'][:4]}"), ("Compared with", "Funds of the same kind only")])
    fam = pairs([("The same kind", "A small cap fund is compared only with small cap funds, a liquid fund only with liquid funds. Regular and Direct plans are placed apart."),
                  ("The right yardstick", "Equity funds: the index for their kind, dividends counted. Hybrid funds: a mix of the Nifty 50 and bond funds in the proportion that kind holds. Arbitrage and debt funds: the middle fund of their kind."),
                  ("After expenses", "Every return comes from the fund’s own price, after its expenses are taken out."),
                  ("A long enough record", "Three years. Until then a fund has an <a href=\"#early\">early letter</a> at most, marked as early.")])
    s_same = K.section(fam, "What every fund is measured on", "The same four rules, whichever fund house it comes from.", "same")
    reb = {k: (w, h) for k, (_, w, h) in D.C.rebound("Flexi Cap").items()}
    t = sum(w for w, _ in reb.values())
    fall = ", ".join(f"{D.say(k, h, 1)} ({n1(w * 100 / t)})" for k, (w, h) in reb.items())
    s_eq = K.section(K.fold("Every input, and its points", equity_table()) + K.fold("What the words mean, and what changes after a fall", '<div class="mt-n">'
                     f"<p><b>Most kinds</b> means {listed([kind(c) for c in ('Large Cap', 'Flexi Cap', 'Value / Contra', 'Dividend Yield', 'ELSS', 'Sectoral/Thematic')])} funds. A fund earns each input’s points by its place in its group: first gets nearly all, last gets nearly none.</p>"
                     "<p><b>Multi cap</b> funds are placed three times, on three separate questions: recent lead and rises kept, holding up in falls, and the quality of what they own. The score is the average.</p>"
                     f"<p><b>After a market fall</b>, when the index is below its 200-day average, half the score comes from a second set. For most kinds, out of 100: {fall}.</p>"
                     "<p><b>The expense ratio is not one of the inputs</b> for equity funds. The returns are already after it.</p></div>"), "Equity funds: what the score adds up", "Points out of 100. About half rest on the last twelve months or less, which is why these letters move often.", "equity")
    hy = D.C.HYBRID_COMPOSITE
    mixes = ", ".join(f"{kind(c)} {hy[c][0] * 100:.0f}%" for c in W.ORDER if c in hy)
    cr = D.C.CREDIT_EVENT_DAY
    s_fi = K.section('<span id="arbitrage" class="mt-a"></span><span id="debt" class="mt-a"></span>' + K.fold("Every input, and its points", other_table()) + K.fold("The yardsticks, and the extra tests", '<div class="mt-n">'
                     f"<p><b>Hybrid.</b> The share of the Nifty 50 in each yardstick: {mixes}. The rest is bond funds, or liquid funds for equity savings.</p>"
                     "<p><b>Arbitrage.</b> The yardstick is the middle arbitrage fund, with both plans of every fund counted. For an A+ a fund must have beaten the typical liquid fund after tax, for someone in the 30% slab, over both one year and three.</p>"
                     f"<p><b>Debt.</b> Short debt is overnight, liquid, money market, ultra short, and ultra short to short term funds. A one-day fall far below its kind in the last five years ({abs(cr['cash']) * 100:.1f}% for short debt, {abs(cr['duration']) * 100:.1f}% for longer, {abs(cr['long']) * 100:.1f}% for the longest) keeps a fund at B or lower. Days when all government bonds fell are left out.</p>"
                     "<p><b>The expense ratio is one of the inputs</b> for hybrid, arbitrage and debt funds, as the table shows.</p></div>"), "Hybrid, arbitrage and debt funds", "Their returns sit closer together, so steadiness, falls and the expense ratio count for more.", "hybrid")
    s_let = K.section(K.table(["Letter", "Equity funds", "Hybrid, arbitrage and debt funds"],
                              [("A+", f"{D.C.V8_APLUS} points or more", "The top tenth of its group, with 70 points or more, and ahead of its yardstick"), ("A", f"{D.C.V8_A} points or more", "The top three-tenths, with 55 or more, and ahead on at least one long measure"),
                               ("B", "Everything between", "Everything between"), ("C", f"The lowest three-tenths, below {D.C.V8_A}", "The lowest three-tenths, or held there because it trailed in more than three-quarters of its three-year periods, or fell more than its yardstick without being paid for it")], cls="mt-l")
                      + '<p class="mt-p">There is no fixed number of A+ funds among equity funds. In some months a kind has none. An equity fund whose portfolio sits outside SEBI’s limits for its kind two months running moves one letter down, and its page says so.</p>', "From the score to the letter", "", "letters")
    ys = list(yr)
    fig = K.figure(K.lines([("Rated A+", [yr[y]["A+"] * 100 for y in ys], "main"), ("Any letter", [yr[y]["all"] * 100 for y in ys], "quiet")], [(i, y) for i, y in enumerate(ys) if i % 2 == 0], lambda v: f"{v:.0f}", at=[f"Rated in {y}" for y in ys]),
                   f"Of every 100 equity ratings given in each year, how many were ahead of their index one year later. Regular plans, every month’s rating counted once. Where the dark line is lower, the letter pointed the wrong way: {listed(bad)}.")
    ytab = K.table(["Rated in", *RATED, "Any"], [((y, *(in100(yr[y][t]) for t in RATED), in100(yr[y]["all"])), "me") if y in bad else (y, *(in100(yr[y][t]) for t in RATED), in100(yr[y]["all"])) for y in ys], num=range(1, 6), fit=True, cls="mt-y",
                   caption="Every year of the test", note="Out of 100. Marked: the years in which A+ did worse than the rest.")
    s_res = K.wide("How often was it right?", fig + ytab, f"Better in {count(len(ys) - len(bad))} years of {count(len(ys))}. Worse in {count(len(bad))}.", "results")
    cats = [c for c in W.ORDER if c in res["kinds"]]
    crow = [(kind(c)[0].upper() + kind(c)[1:], *(in100(res["kinds"][c][w][t]) for w in ("post", "pre") for t in ("A+", "C", "all"))) for c in cats]
    crow.append((("All ten kinds", *(in100(w[k]) for w in (post, pre) for k in ("A+", "C", "all"))), "tot"))
    enough = {w: [c for c in cats if res["kinds"][c][w]["A+"] is not None] for w in ("post", "pre")}
    worse = {w: [kind(c) for c in enough[w] if res["kinds"][c][w]["A+"] < res["kinds"][c][w]["all"]] for w in enough}
    few = sorted(((res["kinds"][c]["pre"]["n"]["A+"], kind(c)) for c in cats if c not in enough["pre"]))
    y3, z3 = res["windows_3y"]["post"], res["windows_3y"]["pre"]
    assert len(cats) == 10 and len(enough["post"]) == 10 and not worse["post"] and len(worse["pre"]) > 1 and z3["A+"] < z3["all"] < post["all"], "the words below no longer fit the test"
    s_cat = K.section(K.fold(f"In the later window A+ did better than the rest in all ten kinds. In the earlier one, worse in {count(len(worse['pre']))} of the {count(len(enough['pre']))} with enough ratings", f'<div class="mt-two">{K.table(["", "A+", "C", "Any"], [((r[0][0], *r[0][1:4]), "tot") if isinstance(r[0], tuple) else r[:4] for r in crow], num=(1, 2, 3), fit=True, caption="April 2020 to November 2025")}'
                      f'{K.table(["", "A+", "C", "Any"], [((r[0][0], *r[0][4:7]), "tot") if isinstance(r[0], tuple) else (r[0], *r[4:7]) for r in crow], num=(1, 2, 3), fit=True, caption="June 2018 to February 2020")}</div>')
                      + f'<div class="mt-n"><p>A dash means fewer than 30 ratings, too few to say. In the earlier window A+ had only {few[0][0]} among {few[0][1]} funds and {few[1][0]} among {few[1][1]} funds.</p>'
                      f'<p>In the earlier window A+ funds did worse than the rest of their kind among {listed(worse["pre"])} funds. Those were months when the largest companies led, and the rules lean towards smaller ones, which led in most of the years we tested.</p>'
                      f'<p>Three years after the rating, {in100(y3["A+"])} in 100 A+ ratings were ahead in the later window, against {in100(y3["all"])} for any letter. In the earlier one A+ did worse: {in100(z3["A+"])} against {in100(z3["all"])}.</p></div>', "The same test, kind by kind",
                      "Two stretches of the market. Of every 100 ratings, how many were ahead one year later.", "kinds")
    s_rule = K.section(
                       f'<div class="mt-n"><p>The evidence for it is the test above: of every 100 ratings, {in100(post["A+"])} of the A+ and {in100(post["A"])} of the A were ahead a year later in the later window, against {in100(post["B"])} of the B and {in100(post["C"])} of the C. In the earlier window it was {in100(pre["A+"])}, {in100(pre["A"])}, {in100(pre["B"])} and {in100(pre["C"])}.</p>'
                       f'<p>So a year later A+ was ahead of the rest in both, by less in the earlier one. For A the evidence is thin: in the earlier window an A did no better than a C. And in {listed(bad)} the rule would have pointed the wrong way. It decides where new money may go. It does not decide what happens to a fund you already hold: tax, exit load and dates come first there.</p></div>', "New money goes only to funds rated A+ or A", "Our own rule for the families we work with, and what it rests on.", "rule")
    s_lim = K.aside("What the test cannot show", '<ul class="kt-pts"><li>The rules were chosen after seeing these years. Expect less from the years to come than the tables show.</li>'
                    "<li>One month’s ratings are much like the next month’s, so eleven years hold far fewer separate tests than they seem to.</li>"
                    "<li>The hybrid, arbitrage and debt rules have no test month by month. We say so on their pages.</li>"
                    "<li>Our first published letters are of November 2026. The first full year on the public record ends in November 2027, and will be printed here whatever it shows.</li></ul>", id="limits")
    s_when = K.section(pairs([("Every weekday", "Prices and returns are brought up to date. Letters do not move."), ("By the 10th", "Fund houses publish what each fund held at the end of the month before. Some are late."),
                               ("From the 11th", "We collect what every fund held, from each fund house. What is late, we ask for again until the 19th."), ("The 20th", "We check every fund, and the new letters are live. What changed is listed on the ratings page."),
                               ("Each quarter", "PMS letters are reviewed. Their figures are brought up to date every month, on the 20th.")]), "When do the letters change?", "", "dates")
    s_pms = K.section(K.fold("Every input, and its points", pms_table(B.S.parent)) + '<div class="mt-n"><p>Each strategy is measured after fees, against the index its own returns follow most closely, and placed among strategies like it. A+ is the top tenth with 70 points or more; A the top three-tenths with 55 or more; C the lowest three-tenths. For an A or A+ it must also be ahead of its yardstick over three years.</p>'
                      "<p>At a quarterly review a letter changes only if the strategy has moved five places in a hundred past the line.</p>"
                      "<p>To be rated, a strategy needs ₹100 crore of assets, a reported three-year return and at least 24 monthly figures. Two checks run every month: it loses its letter if its assets fall below ₹75 crore, and one whose clients withdrew more than 30% of the money in a year is held at B.</p>"
                      "<p>The test is short, and took strategies with ₹100 crore or more and two years of record. We could start it in only 13 different months. Of the strategies in the top three-tenths, 64 in 100 were ahead of their index a year later.</p></div>", "PMS strategies", "Portfolio management services, from the monthly reports each one files with APMI.", "pms")
    s_wrong = K.section(pairs([("We do not track fund managers", "When one leaves, the letter does not know. The fund house’s factsheet names them."), ("We do not see inside a bond", "A weak borrower shows only when the price falls. For debt funds that can be too late."),
                                ("Corrected in November 2026", "Our figure for the typical liquid fund was 1.2% a year too high, because weekend interest was counted twice. We rebuilt every middle-fund yardstick."),
                                ("Corrected on this page", "It used to say the expense ratio is never scored. It is, for hybrid, arbitrage and debt funds."),
                                ("Corrected in December 2026", f"Our test used to mix in Direct plans and average the ten kinds, which gave 68 for A+ in the later years and 62 in the earlier ones. It now counts every Regular plan rating once: {in100(post['A+'])} and {in100(pre['A+'])}.")]), "What we miss, and what we got wrong", 'Seen something else? <a href="/editorial-policy/">Tell us, and how we correct it</a>.', "wrong", "plain")
    src = K.sources([("Prices, fund size and expense ratios: AMFI", "https://www.amfiindia.com/", ""), ("Index returns, with dividends: NSE Indices", "https://www.niftyindices.com/", ""), ("PMS returns and assets: APMI", "https://www.apmiindia.org/", "")],
                    method="What each fund holds comes from the portfolio its fund house publishes every month. The same code works out every figure from these sources, so each can be repeated.")
    s_early = K.section(K.table(["How old the fund is", "What its page shows"],
                                [("Under six months", "New, with the month its first letter is due"), ("Six months to three years, equity, debt and arbitrage", "An early letter, A to C, marked as early"),
                                 ("Under three years, hybrid", "No view yet. Early figures told us nothing about these funds"), ("The full record", "A full letter, A+ to C")], cls="mt-l")
                        + K.fold("How an early letter is worked out, and how it did in our test", '<div class="mt-n">'
                        "<p><b>Equity.</b> The same inputs as a full letter, as far as the fund is old enough to have them. Their points are scaled up to 100. For most young funds that is mainly the lead over the index in the last 1, 3, 6 and 12 months.</p>"
                        "<p><b>Debt and arbitrage.</b> The lead over the middle fund in the last 1, 3, 6 and 12 months.</p>"
                        "<p><b>Its place.</b> It is set beside the funds with a full letter, and does not change theirs. It stops at A: young funds that scored high enough for an A+ did no better than those with an A.</p>"
                        "<p><b>The test.</b> Month-ends from December 2011 to November 2025. Equity funds with an early A finished the next year about 10 places in 100 above those with an early C. Of every 100 early letters, 40 to 52 changed within a month, against 33 of the full ones. Only a third matched the letter the fund had at three years. Many young funds that closed are missing from the data, which makes the result look better than it was.</p></div>"),
                        "Funds too young for a full letter", "An early letter is a first look, not a record.", "early")
    body = top + s_same + s_eq + s_fi + s_let + s_early + s_res + s_cat + s_rule + s_lim + s_when + s_pms + s_wrong + src + K.nexts(
        ("/mutual-funds/", "Find your fund", "Its letter, the points behind it, and how it fell."), ("/editorial-policy/", "Where the numbers come from", "The sources, the checks, and how to tell us of a mistake."), ("/invest/portfolio-review/", "All your funds, read together", "What a letter cannot see: dates, tax and overlap."))
    urls[:] = [u for u in urls if u[0] != "/method/"]
    desc = f"What each letter is made of, for equity, hybrid, debt and PMS. {in100(post['A+'])} of 100 A+ equity ratings were ahead a year later. {len(bad)} poor years shown too."
    B.write("/method/", B.page("How we rate mutual funds, and how often it was right | Aeterna Wealth", desc, "/method/", body, ld=(B.crumbs_ld([("Home", "/"), ("How we rate", "/method/")]),)))
    urls.append(("/method/", "monthly", "0.7"))
