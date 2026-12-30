"""The written review: how to ask for one, and a whole one to read (Dec 2026).

/invest/portfolio-review/           what to send, what comes back, what happens to holdings on other apps, what we earn
/invest/portfolio-review/sample/    ten pages for the home page's made-up family: the same fourteen investments, ranks, tax and dates
/invest/portfolio-review/family-page/   the family page (package family/), built only when the package family/ is in this repository

The family's figures live in site/home_page.py and are read from there, so the two pages cannot disagree. figures() works out
everything else the review prints; check() stops the build if a sum is off. Marks (Add, Keep, Review) go on mutual funds only;
the PMS, the AIF and the bond are tracked. Nothing is dated after the day the sample was prepared, except the plan itself."""
import itertools
import json
import shutil
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path

import home_page as HP
import kit as K
import nav
from kit import inr

HERE = Path(__file__).resolve().parent
PAGE, SAMPLE, FAMILY = "/invest/portfolio-review/", "/invest/portfolio-review/sample/", "/invest/portfolio-review/family-page/"

WA = "Hello Aeterna, please review what our family holds. It is spread over: "
WA_SAMPLE = "Hello Aeterna, we have read the sample review and would like one for our family. It is spread over: "
CLOSING = ((SAMPLE, "Shall we write yours?", "A rough list is enough to begin. The statement can follow.", "Ask for a review", WA_SAMPLE, (PAGE + "#statement", "How to get the statement")),
           (FAMILY, "Who else in the family knows where it all is?", "Tell us what you remember. We help you find the rest.", "Start our family’s page", "Hello Aeterna, we would like one page with everything our family owns. Here is what I remember:", (PAGE, "How the review works")))

PREPARED, VALUED = date(2026, 12, 22), date(2026, 12, 18)
FUND = "Large Cap Fund 2"
# who holds each of the fourteen
WHO = {"Savings account": "Both", "Fixed deposit": "Kavita", "Government company bond 1": "Anil", "Corporate Bond Fund 1": "Kavita", "Equity PMS 1": "Anil", "Private credit AIF 1": "Anil", "Provident fund (PPF)": "Kavita",
       "Flexi Cap Fund 1": "Anil", "Flexi Cap Fund 1, folio 2": "Anil", FUND: "Kavita", "Mid Cap Fund 1": "Anil", "Small Cap Fund 1": "Anil", "Hybrid Fund 1": "Kavita", "Tax Saver Fund 1": "Anil"}
# the purchases in Large Cap Fund 2: date, cost, worth now. They add up to the home page's gain
LOTS = ((date(2020, 3, 27), 40_000, 136_000), (date(2020, 5, 28), 20_000, 64_000), (HP.NEW_UNITS_BOUGHT, 330_000, 400_000))
FIRST_PART, SECOND_PART = date(2027, 3, 19), date(2027, 4, 5)
WEEKLY, WEEK_FROM, WEEKS = 25_000, date(2027, 2, 4), 32        # Thursdays, as in the home page's calendar
EMERGENCY, CALL = 600_000, 2_000_000
FD_DAY, BOND_DAY = date(2027, 8, 9), date(2027, 9, 15)
COLLEGE, COLLEGE_NEED, COLLEGE_RATE = date(2030, 6, 1), 2_000_000, .05
HYBRID_SHARES = .7
# rows of the fund page the home page does not have: rating, rank wanted, the group
MORE_RANKS = {"hybrid": ("B", 13, "Aggressive Hybrid"), "elss": ("B", 14, "ELSS"), "large1": ("A", 6, "Large Cap")}
SHARED = (("Flexi Cap Fund 1 and Large Cap Fund 2", 43), ("Flexi Cap Fund 1 and Tax Saver Fund 1", 34), ("Large Cap Fund 2 and Tax Saver Fund 1", 31), ("Mid Cap Fund 1 and Small Cap Fund 1", 12), ("Flexi Cap Fund 1 and Mid Cap Fund 1", 9))


def day(d, year=True):
    return HP.long_date(d) if year else f"{d.day} {HP.MONTHS[d.month - 1]}"


def tax_now():
    """the home page's three ways to leave Large Cap Fund 2, as they would be paid: with the cess"""
    t, gain, pay = HP.TAX["equity"], HP.GAIN_LT + HP.GAIN_ST, lambda x: round(x * (1 + HP.TAX["cess"]))
    over = lambda g: max(0, g - t["ltcg_exempt"]) * t["ltcg"]
    return {"now": pay(HP.GAIN_ST * t["stcg"] + over(HP.GAIN_LT)), "year_old": pay(over(gain)), "two_parts": pay(over(min(gain, t["ltcg_exempt"])) + over(gain - t["ltcg_exempt"])), "from": HP.tax_example()["from"]}


def all_holdings():
    return {**HP.KEPT, **HP.DATED, **HP.YEARS}


def figures(funds=(), hold=None, n500=None, pms=None):
    """every number the sample prints that is not simply written down above"""
    H, t = all_holdings(), HP.TAX["equity"]
    f = {"total": sum(H.values()), "n": len(H), "who": {}, "tax": tax_now()}
    for k, v in H.items():
        f["who"][WHO[k]] = f["who"].get(WHO[k], 0) + v
    f["in_shares"] = round(sum(H[k] for k in ("Equity PMS 1", "Flexi Cap Fund 1", "Flexi Cap Fund 1, folio 2", FUND, "Mid Cap Fund 1", "Small Cap Fund 1", "Tax Saver Fund 1")) + H["Hybrid Fund 1"] * HYBRID_SHARES)
    locked = ("Private credit AIF 1", "Provident fund (PPF)", "Tax Saver Fund 1")
    dated = ("Fixed deposit", "Government company bond 1")
    f["reach"] = {"weeks": H["Equity PMS 1"], "dated": sum(H[k] for k in dated), "locked": sum(H[k] for k in locked)}
    f["reach"]["days"] = f["total"] - sum(f["reach"].values())
    # the first part: every unit of the first purchase, then as much of the second as brings the gain to the free amount
    (_, c1, v1), (_, c2, v2), (_, c3, v3) = LOTS
    share = (t["ltcg_exempt"] - (v1 - c1)) / (v2 - c2)
    f["part1"] = v1 + share * v2
    f["part2"] = H[FUND] - f["part1"]
    f["gain2"] = sum(v - c for _, c, v in LOTS) - t["ltcg_exempt"]
    f["load"] = round(v3 * .01)
    f["week_to"] = WEEK_FROM + timedelta(weeks=WEEKS - 1)
    f["invest"] = WEEKLY * WEEKS
    f["dated"] = sum(HP.DATED.values())
    f["college"] = f["dated"] * (1 + COLLEGE_RATE) ** ((COLLEGE - VALUED).days / 365.25)
    f["short"] = COLLEGE_NEED - f["college"]
    peers = HP.peer_sizes(funds, pms)
    f["ranks"] = {k: (tier, HP.sample_rank(tier, want, peers.get(g)), peers.get(g)) for k, (tier, want, g) in {**{a: (b, c, d) for a, b, c, d in HP.SAMPLE}, **MORE_RANKS}.items()}
    if n500:                                    # month ends from January 1995: how far it fell, and the month it was back
        v, y0 = n500["v"], int(n500["from"][:4])
        at = lambda y, m: (y - y0) * 12 + m - 1
        for k, a, b in (("20", at(2020, 1), at(2020, 3)), ("08", at(2007, 12), at(2008, 11))):
            i = next(i for i in range(b, len(v)) if v[i] > v[a])
            f["fall" + k], f["back" + k] = 1 - v[b] / v[a], f"{HP.MONTHS[i % 12]} {y0 + i // 12}"
        f["drop"] = f["in_shares"] * f["fall20"]
    if hold:
        def top(c):
            x = sorted((q for q in funds if q["category"] == c and q["plan_type"] == "Regular" and q.get("aum_cr") and q["pair_key"] in hold), key=lambda q: -q["aum_cr"])[:5]
            return [{r[0]: r[2] for r in hold[q["pair_key"]]} for q in x]
        f["shared"] = statistics.median(sum(min(a[i], b[i]) for i in a.keys() & b.keys()) for a, b in itertools.product(top("Large Cap"), top("Flexi Cap")))
    return f


def check(f):
    H, tx = all_holdings(), f["tax"]
    assert f["total"] == 18_750_000 and f["n"] == 14 == len(WHO) and set(WHO) == set(H)
    assert sum(v for _, _, v in LOTS) == H[FUND]
    lt = sum(v - c for d, c, v in LOTS if (PREPARED - d).days > HP.TAX["equity"]["lt_days"])
    st = sum(v - c for d, c, v in LOTS if (PREPARED - d).days <= HP.TAX["equity"]["lt_days"])
    assert (lt, st) == (HP.GAIN_LT, HP.GAIN_ST), (lt, st)
    assert FIRST_PART >= tx["from"] and FIRST_PART <= date(2027, 3, 31) < SECOND_PART and tx["two_parts"] == 0
    assert HP.KEPT["Savings account"] == EMERGENCY + CALL + f["invest"] and WEEK_FROM.weekday() == 3 and f["week_to"].month == 9
    assert 0 < f["short"] < H["Provident fund (PPF)"]
    assert max(PREPARED, VALUED) <= date(2026, 12, 25)
    return f


# ================================================================ the sample, page by page
def rank(f, k):
    tier, r, n = f["ranks"][k]
    return f'<b class="rv-t">{tier}</b>' + (f"<small>{HP.ordinal(r)} of {n}</small>" if r else "")


def sheet(n, title, body, notes=(), foot="", found=""):
    """one page of the document. The kit numbers notes s1, s2 on every sheet; here each page has its own.
    found: the page in one line. On a phone the page folds under it (review.js); on a laptop, on paper and without a script it is open."""
    if found:
        body = f'<details class="rv-fold" open><summary><span>{found}</span></summary>{body}</details>'
    s = K.sheet(title, body, notes, f"<small>Page {n}</small>", foot, id=f"p{n}", row=True)
    for i in range(1, len(notes) + 1):
        s = s.replace(f'id="s{i}"', f'id="p{n}n{i}"').replace(f'href="#s{i}"', f'href="#p{n}n{i}"')
    return s


def do(word, cls=""):
    return f'<b class="rv-do {cls}">{word}</b>'


PAGES = ("What we found", "Everything, on one page", "How soon, and how far", "Each fund", "The same companies twice", "Tax, purchase by purchase", "College, June 2030", "Papers to put right", "The year ahead", "What we would leave alone")


def seven(f):
    """the seven things to do: when, what, why, the page that explains it"""
    return (("January", "Join the two folios of Flexi Cap Fund 1", "The same SIP was started on two apps. One is enough.", 8),
            ("January", "Name a nominee on Hybrid Fund 1", "It was left blank.", 8),
            ("From 4 February", f"Invest {inr(f['invest'])} of the savings, {inr(WEEKLY)} each Thursday", "It has waited since the flat was sold.", 9),
            ("19 March and 5 April", f"Redeem {FUND}, in two parts", f"It trails its index, and repeats what you own. In two parts the tax is ₹0, against {inr(f['tax']['now'])} today.{K.ref(2)}", 6),
            ("May", f"Pay the AIF’s last instalment, {inr(CALL)}", "Set it aside now, in the bank.", 2),
            ("July", "Decide where the fixed deposit goes", f"It matures on {day(FD_DAY, False)}. College comes three years later.{K.ref(3)}", 7),
            ("September", "Put the bond’s money towards college", f"{inr(HP.DATED['Government company bond 1'])} comes back on {day(BOND_DAY, False)}.", 7))


def p1(f):
    rows = "".join(f'<li><p>{w}</p><div><b>{a}</b><span>{b} <a href="#p{p}">Page {p}</a></span></div></li>' for w, a, b, p in seven(f))
    b = (f'<div class="rv-66"><p class="rv-l">Anil and Kavita, you own fourteen investments, worth {inr(f["total"])}. Seven need something done in 2027. {K.hl("The other seven should be left alone.")}</p>'
         f'<p>We read every purchase in every folio, and the papers you photographed. If you do all seven on these dates, there is no tax to pay on the gains. Nothing is done until you say yes, and you can say yes to some and no to others.{K.ref(1)}</p></div>'
         f'<ol class="rv-seven">{rows}</ol>')
    return sheet(1, PAGES[0], b, ("The whole review is on its first page. A husband or wife who reads only this one can still decide.", "Every line has its date, its reason and its tax. The page named beside it shows the working.",
                                         "Nothing has to be decided today. The first date that matters is 31 March, when the tax year closes."),
                 f"Prepared {day(PREPARED)}. Values as on {day(VALUED)}, from your statements. They move every day.")


def p2(f):
    def group(title, d, extra, mark=""):
        rows = [((title + mark, "", inr(sum(d.values()))), "tot")]
        return rows + [(f"<span class=rv-nm>{k}</span><small>{extra[k]}</small>" if k in extra else k, WHO[k], inr(v)) for k, v in d.items()]
    ex = {"Savings account": f"{inr(EMERGENCY)} for emergencies, {inr(CALL)} for the AIF, {inr(f['invest'])} to invest", "Fixed deposit": f"Matures {day(FD_DAY)}", "Government company bond 1": f"Returns the money {day(BOND_DAY)}",
          "Equity PMS 1": "Ahead of its index over three years, after fees, as its manager reports" + K.ref(2), "Private credit AIF 1": "₹1,00,00,000 promised, ₹80,00,000 paid in, ₹45,00,000 already returned", "Provident fund (PPF)": "Opened in 2014-15",
          "Tax Saver Fund 1": "Locked in until February 2028"}
    b = K.table(("", "Held by", "Value"), group("Kept ready", HP.KEPT, ex, K.ref(1)) + group("For college, June 2030", HP.DATED, ex) + group("For the years ahead", HP.YEARS, ex) + [(("Everything" + K.ref(3), "", inr(f["total"])), "tot")], num=(2,), fit=True, cls="rv-all")
    pool = f"More than half of the page, {round((HP.YEARS['Equity PMS 1'] + HP.YEARS['Private credit AIF 1']) / f['total'] * 100)}%, is with two managers: one PMS and one AIF."
    return sheet(2, PAGES[1], b, ("Every rupee has a job before we discuss any fund. The job decides where money may sit. A fund’s rating comes after that.",
                                  f"{pool} We state it and keep both on your page. Marks such as Keep and Review are for mutual funds only.",
                                  "Not on this page yet: Anil’s provident fund from work, and your insurance. Send the last slip and the policy names, and we add them."),
                 f"In Anil’s name {inr(f['who']['Anil'])}, in Kavita’s {inr(f['who']['Kavita'])}, in both names {inr(f['who']['Both'])}.",
                 found=f"Fourteen investments, {inr(f['total'])}, and what each one is for.")


def p3(f):
    r = f["reach"]
    bars = K.bars([("Within days<small>Savings, and every fund that is not locked</small>", r["days"], inr(r["days"])), ("Within weeks<small>The PMS, once its manager turns it into cash</small>", r["weeks"], inr(r["weeks"])),
                   ("On a date in 2027<small>The deposit and the bond</small>", r["dated"], inr(r["dated"])), ("Later<small>The AIF, the PPF and the tax saver</small>", r["locked"], inr(r["locked"]))])
    b = (f'<div class="rv-66"><div><h4>If you needed the money{K.ref(1)}</h4>{bars}</div><div><h4>If the market fell</h4><p>About {inr(round(f["in_shares"], -5))} of what you own is in shares.{K.ref(2)} From the end of January to the end of March 2020, Indian shares fell {f["fall20"] * 100:.0f}%.{K.ref(3)} '
         f'The same fall today would take {K.hl(f"about {inr(round(f['drop'], -5))}")} off this page. In 2020 the market was back by {f["back20"]}. In 2008 it fell further, {f["fall08"] * 100:.0f}% in eleven months, and took until {f["back08"]}.</p>'
         f"<p>Your emergency money and the AIF’s instalment are both in the bank, so you would not have to redeem anything in a month like that. You told us you could sit through such a fall if you knew this beforehand.</p></div></div>")
    return sheet(3, PAGES[2], b, ("Before we suggest any fund we ask three things: what the money is for, when you need it, and how large a fall you could sit through. Your answers are kept with the review.",
                                  "Seven-tenths of Hybrid Fund 1 counts as shares, and all of the PMS and the equity funds.", "The Nifty 500 index with dividends, at month ends. Source: NSE Indices. Between two month ends it fell further than this."),
                 found=f"{inr(r['days'])} within days. A fall like 2020 would take about {inr(round(f['drop'], -5))}.")


def p4(f):
    H = all_holdings()
    v = lambda k: H[k] + (H["Flexi Cap Fund 1, folio 2"] if k == "Flexi Cap Fund 1" else 0)
    rows = (("Flexi Cap Fund 1", "flexi", "+3.1", do("Add", "add"), "One SIP in place of two, and part of the weekly amount."),
            ("Mid Cap Fund 1", "mid", "+2.4", do("Keep"), "Ahead of its index in most three-year stretches. No need for more."),
            ("Small Cap Fund 1", "small", "+1.1", do("Keep"), "A fund rated B is held. It gets no new money."),
            (FUND, "large", "−1.8", do("Review", "rev"), "Behind its index, and much of what it holds you own elsewhere. Redeem in two parts."),
            ("Hybrid Fund 1", "hybrid", "+1.2", do("Keep"), "Does its job. Fill in the nominee."),
            ("Tax Saver Fund 1", "elss", "+0.7", do("Keep"), "Locked in until February 2028. We look again then."),
            ("Corporate Bond Fund 1", "corp", "+0.4", do("Keep"), "Suits money needed in 2030."))
    t = K.table(("Fund", "Our rating", "Lead a year", "What we would do"), [(f"{n}<small>{inr(v(n))}</small>", rank(f, k).replace("</b>", "</b>" + K.ref(1), 1) if not i else rank(f, k), x + (K.ref(2) if not i else ""), f"{m} {w}") for i, (n, k, x, m, w) in enumerate(rows)], num=(2,), cls="rv-funds")
    tier, r, n = f["ranks"]["large1"]
    b = (t + f'<div class="rv-66"><p><b>One new fund.</b> The money from {FUND}, and {inr(10_000)} of each week’s {inr(WEEKLY)}, goes to Large Cap Fund 1{f", rated {tier}, {HP.ordinal(r)} of {n}" if r else f", rated {tier}"}. It is from a fund house you do not have yet, so no single house decides your result.</p>'
         f'<p><b>Our house rule.</b> New money goes only to funds rated A+ and A. A fund rated B is held. A fund rated C is looked at for leaving, when the tax and the dates allow.{K.ref(3)}</p></div>')
    return sheet(4, PAGES[3], b, ("Letters and ranks compare a fund only with its own kind. The number of funds in each kind is the real one, from this month’s ratings.",
                                  "Points a year ahead of its own index over three years, after expenses. For the bond fund, ahead of the typical fund of its kind.",
                                  f"What the letters mean, and how we tested them: {nav.link('/method/', 'How we rate')}"),
                 "Three-year figures here are made up, like the family. Past performance may or may not be sustained in future.",
                 found="One fund to add to, one to leave, five to keep, and the reason for each.")


def p5(f):
    b = (f'<div class="rv-48"><div><p>We lay the portfolios side by side and count how much two funds share. {K.hl("₹43 of every ₹100")} in {FUND} is money you have already put in the same companies through Flexi Cap Fund 1.{K.ref(1)}</p>'
         "<p>Two funds of different names can be one decision made twice. After this change you hold six equity and hybrid funds, and each has its own job.</p></div>"
         + K.bars([(n, v, f"{v}%") for n, v in SHARED], mark=0) + "</div>")
    real = f"This is common. Take the five largest large cap funds and the five largest flexi cap funds in India: a typical pair shares {f['shared']:.0f}% of its portfolio. We worked that out from the fund houses’ latest monthly portfolios." if f.get("shared") else "This is common between large cap and flexi cap funds."
    return sheet(5, PAGES[4], b, (real,),
                 found=f"₹43 of every ₹100 in {FUND} is in companies you already own.")


def p6(f):
    tx = f["tax"]
    lots = K.table(("Purchased", "Cost", "Worth now", "Gain", "Kind of gain"), [(day(d), inr(c), inr(v), inr(v - c), "Long-term" if (PREPARED - d).days > 365 else f"Short-term until {day(tx['from'] - timedelta(days=1), False)}") for d, c, v in LOTS]
                   + [(("Together", inr(sum(c for _, c, _ in LOTS)), inr(sum(v for *_, v in LOTS)), inr(sum(v - c for _, c, v in LOTS)), ""), "tot")], num=(1, 2, 3), cls="rv-lots")
    ways = K.bars([("Redeem it all today", tx["now"], inr(tx["now"])), (f"Redeem it all on {day(tx['from'], False)} or after", tx["year_old"], inr(tx["year_old"])), ("Part before 31 March, the rest after", 0, "₹0")], mark=2)
    parts = K.table(("What to redeem", day(FIRST_PART), day(SECOND_PART)), (("About how much", inr(round(f["part1"], -3)), inr(round(f["part2"], -3))), ("Gain in it", inr(HP.TAX["equity"]["ltcg_exempt"]), inr(f["gain2"])), ("Tax year", "2026-27", "2027-28"), ("Free of tax that year", inr(125_000), inr(125_000)), (("Tax", "₹0", "₹0"), "tot")), num=(1, 2), fit=True)
    b = (f"<p><b>{FUND}, in Kavita’s name.</b> Three purchases, and each has its own tax.{K.ref(1)}</p>" + lots + f"<div class=rv-66><div><h4>Three ways to leave, and the tax on each</h4>{ways}<p>Leaving today would also cost an exit load of about {inr(f['load'])}, 1% on the units that are not yet a year old.{K.ref(2)}</p></div><div><h4>How we would do it</h4><p>The oldest units leave first, so the first part is small and carries most of the gain.{K.ref(3)}</p>{parts}</div></div>")
    return sheet(6, PAGES[5], b, ("The name on the folio decides this. Kavita has no other equity gains this year. In Anil’s name it would not work: his PMS uses his free amount with its own trades.",
                                  "The scheme’s own document sets the exit load. We read it for each fund. 1% within a year is common for equity funds.",
                                  "We work it out again on the day, at that day’s price. If the rules change in the Budget, the plan changes, and we tell you."),
                 f"Equity funds: 20% on units held up to 12 months, 12.5% after that, with the first ₹1,25,000 of long-term gain free each tax year. Income-tax Act, 2025, sections 196 and 198. The tax shown includes the 4% cess. Checked {day(HP.TAX_CHECKED)}.",
                 found=f"{inr(tx['now'])} if you leave today. ₹0 in two parts.")


def p7(f):
    rows = [(k, inr(v)) for k, v in HP.DATED.items()] + [("Together today", inr(f["dated"]), "sum"), ("By June 2030, growing 5% a year after tax", inr(round(f["college"], -4))), ("What you asked for", inr(COLLEGE_NEED)), ("Still to find", inr(round(f["short"], -4)), "total")]
    b = (f'<div class="rv-66"><div><p>Tara is 14. You asked for {inr(COLLEGE_NEED)} by June 2030, enough to begin the course.</p>'
         + f'<p>You may not need to put aside anything new for it.{K.ref(1)} A PPF account runs for 15 years, and Kavita opened hers in 2014-15. {K.hl("It should be free around the time the fees fall due.")} It holds {inr(HP.YEARS["Provident fund (PPF)"])} today, more than enough for the gap.{K.ref(2)}</p>'
         f"<p>The deposit and the bond both come back in 2027, almost three years early. If nothing is decided, they will lie in the savings account. We will ask you in July, a month before the first.</p></div><div>" + K.ledger(rows) + "</div></div>")
    return sheet(7, PAGES[6], b, ("5% is an assumption to plan with. No one can promise it. We work this page out again every June.", "Ask the bank to print the exact maturity date in the passbook. If it falls after June 2030, we find the gap from your savings, and we have three years to do it."),
                 found=f"{inr(COLLEGE_NEED)} needed, about {inr(round(f['short'], -4))} still to find. The PPF may cover it.")


def p8(f):
    rows = (("Flexi Cap Fund 1", "Two folios, from two apps, one email" + K.ref(1), "Join them. Dates and cost stay as they are, so there is no tax.", "We prepare it, Anil approves"),
            ("Hybrid Fund 1", "Nominee left blank", "Name one. Without it the family can still claim, but with more papers.", "We send the link, Kavita approves"),
            ("Mid Cap Fund 1", "Statements go to an old office email", "Change the email on the folio.", "We prepare it, Anil approves"),
            ("Provident fund (PPF)", "Passbook last updated in 2019", "Have it printed up to date, with the maturity date.", "Kavita, at the bank"),
            ("Government company bond 1", "Paper certificate in Papa’s steel almirah", "Photograph it, and write down where it is kept.", "Anil"),
            ("Fixed deposit", "Receipt found, renewal instruction not known", "Ask the bank not to renew it unasked.", "Kavita, at the bank"))
    b = (K.table(("Investment", "What we found", "To put right", "Who does it"), rows, cls="rv-papers")
         + f"<div class=rv-66><p>The other holdings are in order: a nominee is named, KYC is complete, and the statements reach you.</p><p><b>One bank holds {inr(HP.KEPT['Savings account'])}.</b> Deposit insurance covers ₹5,00,000 for each depositor in each bank.{K.ref(2)} The balance falls as the money is invested and the AIF is paid. By September it is down to {inr(EMERGENCY)}.</p></div>")
    return sheet(8, PAGES[7], b, ("This page is for the one who does not handle the money. Could Kavita find everything from it alone? That is our test.", "Principal and interest together. Money in joint names is counted apart from money in one name. Source: DICGC, read 25 December 2026."),
                 found="Six papers to put right. One nominee is missing.")


def p9(f):
    rows = (("January", "Folios joined, nominee and email put right.", "you"), ("Thursdays, 4 February to " + day(f["week_to"], False), f"{inr(WEEKLY)} a week, {WEEKS} times. {inr(15_000)} to Flexi Cap Fund 1 and {inr(10_000)} to Large Cap Fund 1.{K.ref(1)}", ""),
            ("8 March", f"We call you about {FUND}. Nothing happens without your yes.", "you"), ("19 March", f"The first part is redeemed: about {inr(round(f['part1'], -3))}. It goes to Large Cap Fund 1.", ""), ("31 March", "The tax year closes. We write to you: what changed, and what comes next.", "you"),
            ("5 April", "The rest is redeemed, and goes to the same fund.", ""), ("May", f"The AIF asks for {inr(CALL)}. It is in the bank.", ""), ("June", "The yearly review. We sit down together, and this is written again.", "you"),
            ("July", "We ask what the fixed deposit is for next.", "you"), (day(FD_DAY, False), f"The deposit matures: {inr(HP.DATED['Fixed deposit'])}.", ""), (day(BOND_DAY, False), f"The bond returns {inr(HP.DATED['Government company bond 1'])}.", ""),
            ("December", "A shorter check: what has changed, and what is worth doing before 31 March.", "you"))
    b = (f'<ol class="rv-year">' + "".join(f'<li class="{c}"><b>{d}</b><span>{t}</span></li>' for d, t, c in rows) + "</ol>"
         f'<p class="rv-key"><i></i>You hear from us, or we need you</p><p>Every month, by the 20th, we also check each fund against the new ratings. If one needs a decision, we tell you.{K.ref(2)}</p>')
    return sheet(9, PAGES[8], b, (f"Why {WEEKS} parts? The market could fall the week after {inr(f['invest'])} went in. In parts, no single day decides the price. It could also rise while you wait. That is the cost of it.", "Most months nothing needs doing."),
                 found="Twelve lines, January to December, and the days when we need you.")


def p10(f):
    items = (("Flexi Cap Fund 1", "It is doing what it is there for. The weekly amount joins it, and nothing is redeemed."), ("Mid Cap Fund 1", "Enough of it already. A good fund does not need more money only because it is good."), ("Small Cap Fund 1", "Rated B this month. A middle letter is no reason to pay tax and leave." + K.ref(1)),
             ("Tax Saver Fund 1", "It cannot be redeemed before February 2028."), ("Corporate Bond Fund 1", "It is for a date in 2030, and it suits that date."), ("Equity PMS 1", "Nothing is due. We read the manager’s report each month and keep its figures on your page."),
             ("Provident fund (PPF)", "It is safe where it is, and it may close the gap for college. Page 7."))
    b = ('<p class="rv-l">Leaving something alone is also a decision, so it has a reason too.</p><dl class="rv-left">' + "".join(f"<div><dt>{a}</dt><dd>{t}</dd></div>" for a, t in items) + "</dl>"
         "<div class=rv-need><h4>What we need from you</h4><p>A yes, a no or a not yet against each of the seven lines on page 1. We go through them together, on a call or at our office." + K.ref(2) + "</p></div>")
    return sheet(10, PAGES[9], b, ("Changing a fund has a price: tax, exit load, and days out of the market. A review that changes everything should make you ask why.", "No is a good answer. We write it down with your reason, and look at it again in June."),
                 "A made-up family, and made-up funds. This is an example of our work and not a suggestion to purchase or redeem anything.",
                 found="The seven to leave as they are, each with its reason.")


def entry(f):
    """one entry out of the review, for the page that asks for the statement"""
    tx = f["tax"]
    tier, r, n = f["ranks"]["large"]
    dl = (("What we found", f"It trails its index by 1.8 points a year over three years{f', and is {HP.ordinal(r)} of {n} among large cap funds' if r else ''}. 43% of it repeats Flexi Cap Fund 1.{K.ref(1)}"),
          ("What we would do", f"{do('Review', 'rev')} Redeem about {inr(round(f['part1'], -3))} on {day(FIRST_PART, False)} and the rest on {day(SECOND_PART, False)}.{K.ref(2)}"),
          ("The tax", f"{K.hl('₹0')} this way. {inr(tx['now'])} if all of it were redeemed today."), ("Where it goes", "Large Cap Fund 1, from a fund house you do not have yet."), ("If you say no", "Nothing happens. We ask again in June."))
    return K.sheet(f"{FUND}, {inr(HP.YEARS[FUND])}", '<dl class="rv-entry">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in dl) + "</dl>",
                   ("Each fund is compared with its own index and its own kind, after expenses. Then with everything else you hold.", "The dates come from the purchases. One was made on 12 March 2026, so it is taxed at 20% until it is a year old. The rest of the plan falls either side of 31 March."),
                   foot=f'Every figure is an example. {nav.link(SAMPLE, "Read all ten pages")}', heading="What comes back", line="One fund, out of a review we wrote for a made-up family. Every fund you hold gets this much thought, and a reason in plain words.")


def sample(B, urls, f):
    toc = '<nav class="rv-toc" aria-label="Pages of the review"><ol>' + "".join(f'<li><a href="#p{i}">{t}</a></li>' for i, t in enumerate(PAGES, 1)) + "</ol></nav>"
    b = K.opening("A whole review, ten pages.", "This is what you receive, from the first page to the last. The family is made up. Funds are numbered, not named, and every figure is an example. It is the family from our home page: fourteen investments, two people, and a daughter who starts college in 2030.", "question", SAMPLE,
                  actions=K.say(WA_SAMPLE, "Ask for yours"), facts=(("Written for", "Anil, 48, and Kavita, 46"), ("Prepared", day(PREPARED)), ("Reading time", "About ten minutes")), figure=toc)
    b += p1(f) + p2(f) + p3(f) + p4(f) + p5(f) + p6(f) + p7(f) + p8(f) + p9(f) + p10(f)
    b += nav.when(FAMILY, K.aside("There is a second document", f'<p>The review says what to do. The family page says what there is, where it lives and who to call, for the person who does not handle the money. {nav.link(FAMILY, "Open a sample family page")}</p>'))
    b += K.nexts(work=("/calculators/capital-gains-tax/", "What would your tax be?", "Put in a gain and see it."), why=("/method/", "How we rate a fund", "The rules, and where they fall short."), then=(PAGE + "#statement", "Get your statement", "Four steps, and it is free."))
    K.put(B, urls, SAMPLE, "A sample portfolio review, all ten pages", "Read a whole written review for a made-up family: fourteen investments, each fund with its reason, the tax purchase by purchase, the papers and the dates.", b, "0.8")


def review(B, urls, f):
    msg = ("Hello, can you look at what we have?", "9 funds on one app, about 38 lakh", "3 funds the bank set up, 17 lakh", "My wife has 4 on another app, 11 lakh", "Shares, 14 lakh, on a third", "PF from work, no idea")
    b = K.opening("Send us what you have. We write back.", "Funds on four apps, a few shares, your husband’s or wife’s folios, a provident fund. You get it back as one document: what to keep, what to change, on which date, and what the tax will be. The review is free, and nothing has to move.",
                  "said", PAGE, actions=K.say(WA, "Send us your list") + nav.link(SAMPLE, "Read a whole one first"), slips=['<p class="kt-slip k-msg rv-msg">' + "<br>".join(msg) + "</p>", K.slip("That is enough for us to begin.", "note")])
    b += entry(f)
    b += K.section('<ol class="rv-steps"><li><b>Open <a href="https://www.camsonline.com/Investors/Statements/Consolidated-Account-Statement" target="_blank" rel="noopener">camsonline.com</a></b><span>Choose the CAMS + KFintech consolidated statement.</span></li>'
                   "<li><b>Choose “Detailed”</b><span>From the beginning to today, with zero-balance folios left out.</span></li>"
                   "<li><b>Fill in three things</b><span>The email your funds are registered with, your PAN, and a password you make up.</span></li>"
                   f'<li><b>Send us what arrives</b><span>It comes to your email. Send it on WhatsApp or to <a href="mailto:{B.ORG["email"]}">{B.ORG["email"]}</a>, and the password separately. We never ask for an OTP.</span></li></ol>'
                   '<p class="kt-fine">It is called a CAS, a consolidated account statement, and it is free. It lists your funds on every app and from every bank, because it goes by your PAN. If funds are under two email addresses, ask once for each.</p>',
                   "One statement shows every fund, on every app", "Four steps, on a phone or a laptop.", "statement")
    b += K.wide("What the statement leaves out", K.table(("What you have", "What to send", "If you cannot find it"), (
        ("Your husband’s or wife’s funds", "Their own statement, by the same four steps, if they agree.", "Tell us which apps or banks they used."),
        ("Shares and bonds", "The monthly statement from NSDL or CDSL, or a screenshot of the holdings page.", "The name of the broker."),
        ("Provident fund from work", "The EPF passbook, or the last slip.", "Your best guess. We mark it as a guess."),
        ("PPF and fixed deposits", "A photo of the passbook’s last page, and of each receipt.", "The bank, the amount, the month it matures."),
        ("PMS and AIF", "The last report the manager sent.", "The manager’s name and what you put in."),
        ("Insurance", "The policy’s name and its premium date.", "Leave it for later.")), cls="rv-send"), "Send only what is easy to reach. A list typed in WhatsApp is enough to begin, and we ask for the rest one thing at a time.")
    b += K.pair(("If you leave everything where it is", ["It stays on the same apps, in your name. We put it on your page and review it the same way.", "We earn nothing on it.", "The same goes for Direct plans. " + nav.link("/how-we-are-paid/#direct", "What happens to them", missing="drop")]),
                ("If you invest through us", ["What you invest through us is in Regular plans, and the fund house pays us a commission. It is part of the fund’s expense ratio. You get no bill from us.", "Ask us what we earn on anything you hold, or are thinking of.",
                                              f'You can stop working with us at any time, and the units stay yours. {nav.link("/how-we-are-paid/", "How we are paid", missing="drop")}']),
                "Do I have to move it all to you?", "No. And you should know what we earn either way.", id="stay")
    b += K.section(f'<div class="rv-after"><p class="rv-l">It is a document you can read at home and show to anyone. If nothing needs changing, it says so.</p><div><p>We go through it together, on a call or at our office. Act on all of it, part of it or none of it.</p>'
                   f'<p>If you would like us to look after it from then on, it is written again each June, with a shorter check in December.</p><p>{nav.link("/start/", "What happens from your first message", missing="drop")}</p></div></div>', "You keep the review, whatever you decide")
    b += K.aside("Who sees your papers", f'<p>We open them only to do the work you asked for. You can ask us to delete them. {nav.link("/privacy/", "Privacy")}</p><p><b>We never ask for an OTP, a bank password or a card number.</b> If anyone does so in our name, do not send it, and call us on <a href="tel:{B.ORG["phone"].replace("-", "")}">{B.ORG["phone"].replace("-", " ")}</a>.</p>', id="papers")
    b += K.section(K.qa((("Can we talk first?", f'Yes. Call <a href="tel:{B.ORG["phone"].replace("-", "")}">{B.ORG["phone"].replace("-", " ")}</a>, or bring the papers to our office in Safdarjung Enclave. We go through them with you there, and you take them home.'),
                         ("Can I hide the amounts?", "Yes. The names of the funds are enough to begin. Amounts and dates matter only when we work out the tax, and you can add them then."),
                         ("I have only deposits and an LIC policy.", "Send those. We list what ends when, what it is for, and what a policy would pay today. If they already do the job, we say so."),
                         ("Why is it free?", "We hope some families will ask us to look after things from then on, and that is when we are paid. You need not do anything we suggest, or do it through us."),
                         ("Will you tell me to redeem everything?", "In the sample, one fund out of seven is redeemed. Every change costs something: tax, an exit load, days out of the market. A change has to be worth more than that."),
                         ("Is it worth it if I have only funds?", "Yes. That is where a review finds most: two funds holding the same companies, old folios without a nominee, a date that changes the tax."),
                         ("What will you say about my shares, PMS or AIF?", "We put them on the page, with their dates and how much of your money is in them. What to keep, add or redeem, we say only for mutual funds."))), "Before you send it")
    b += K.nexts(work=("/calculators/capital-gains-tax/", "What would the tax be?", "If you are thinking of redeeming something already."), why=("/learn/how-many-mutual-funds-should-i-own/", "How many funds are enough?", "And what the next one adds."), then=(SAMPLE, "Read the sample review", "All ten pages. Good to forward to whoever decides with you."))
    draft = "Hello Aeterna, please review what our family holds.\nOn one app: \nFrom the bank: \nMy husband’s or wife’s: \nShares: \nProvident fund and deposits: \nWhat the money is for: "
    b += (f'<section class="rv-ask" id="send"><div class="wrap"><div><h2>Write it the way you would say it.</h2><p>Fill in what you remember. Rough figures are fine. Leave the rest blank.</p></div><form data-rv-send onsubmit="return false"><label class="vh" for="rv-m">Your message to us</label>'
          f'<textarea id="rv-m" rows="8" spellcheck="false">{K.esc(draft)}</textarea><div><a class="rv-go" href="{K.esc(B.wa_link(draft))}" target="_blank" rel="noopener">Send on WhatsApp</a><p>What you type stays on this page until you press send in WhatsApp.</p></div></form></div></section>')
    K.put(B, urls, PAGE, "Free portfolio review, in writing: what to send us", "Send a list or your fund statement. We write back what to keep, what to change, on which date and what the tax will be. Nothing has to move to us.", b, "0.9")


# ================================================================ the family page: everything the family owns
def family_sample():
    """(html, css) of the family page's sample, or None while the family package is not in this repository"""
    root = str(HERE.parents[1])
    if root not in sys.path:
        sys.path.insert(0, root)
    if not (HERE.parents[1] / "family" / "render.py").exists():
        return None
    from family import render
    return render.sample_fragment()


def family(B, urls, made):
    html, css = made
    b = K.opening("Everything the family owns, on one private page.", "Who has what, where the papers are, what comes back when, and who to call. We keep it up to date, and it opens only with the family’s own password. The Raos below are a second made-up family, not the one in the sample review.", "question", FAMILY,
                  actions=K.say("Hello Aeterna, we would like one page with everything our family owns. Here is what I remember: ", "Start our family’s page"))
    b += f'<style>{css}</style><section class="rv-family" aria-label="A sample family page"><div class="wrap">{html}</div></section>'
    b += K.nexts(work=(SAMPLE, "Read a sample review", "What we would do, fund by fund, with the tax."), why=("/when/someone-has-died/", "When someone has died", "What to do first, and what can wait."), then=(PAGE, "How the review works", "Send a list, and we write back."))
    K.put(B, urls, FAMILY, "A sample family page: everything you own, in one place", "One private page for the whole family: every holding, where the papers are, the dates ahead and who to call. A sample, for a made-up family.", b, "0.7")


def build(B, urls):
    load = lambda p: json.loads((B.S / p).read_text(encoding="utf-8"))
    pms = load("data/pms.json") if (B.S / "data/pms.json").exists() else {}
    f = check(figures(B.FUNDS, B.HOLD, load("../data/manual/nifty500_tri_monthly.json"), pms))
    review(B, urls, f)
    made = family_sample()
    if made:
        family(B, urls, made)
    sample(B, urls, f)
    og = HERE / "review_og.png"                     # the picture WhatsApp shows when the sample is forwarded: its own first page
    if og.exists():
        shutil.copy(og, B.DIST / "assets" / "review-sample.png")
        for p in (SAMPLE, PAGE):
            t = B.page_file(p)
            t.write_text(t.read_text(encoding="utf-8").replace(f"{B.SITE}/og.png", f"{B.SITE}/assets/review-sample.png"), encoding="utf-8")
