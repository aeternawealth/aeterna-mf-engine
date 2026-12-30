"""Know-how: /learn/ and its guides. Each answers one question people ask, in the first two lines, then shows why.
Figures of our own are worked out by tools/knowhow_figures.py and frozen in site/data/knowhow.json; the sums below are worked again
in tests/test_learn.py. To add a guide: a function that returns its body, a row in GUIDES, a line in site/nav.py."""
import json
from datetime import date
from functools import lru_cache
from pathlib import Path

import kit as K
import nav
import tax_facts

ROOT = Path(__file__).resolve().parents[2]
F = json.loads((ROOT / "site/data/knowhow.json").read_text())
UPDATED, READ = date(2026, 12, 25), "read 25 December 2026"
CHECKED = tax_facts.CHECKED
R, W = K.inr, K.words
ACT = "https://www.incometaxindia.gov.in/"
CESS, LT, ST, FREE = 1.04, .125, .20, 125000
pc = lambda x, d=0: f"{x * 100:.{d}f}%"
MONTH = lambda t: date(int(t[:4]), int(t[5:]), 1).strftime("%b %Y")
N_FUNDS = F["open"] + F["closed"]


# ================================================================ sums. tests/test_learn.py works each one again, another way
def long_tax(gain, free=FREE):
    """tax on a year's long-term gain from equity funds, with cess, no surcharge"""
    return max(0, gain - free) * LT * CESS


def harvest(monthly, years, use, ret=.12):
    """an instalment a month for some years, then everything redeemed: the tax. use: every March but the last, units with 1,25,000 of
    long-term gain are redeemed and the money put straight back. Units go out oldest first"""
    i, lots = (1 + ret) ** (1 / 12) - 1, []                       # lots: [worth, cost, months held]
    for t in range(1, years * 12 + 1):
        lots.append([monthly, monthly, 0])
        for x in lots:
            x[0], x[2] = x[0] * (1 + i), x[2] + 1
        if use and t % 12 == 0 and t < years * 12:
            room, back = FREE, 0
            for x in lots:
                gain = x[0] - x[1]
                if x[2] > 12 and room > 0 and gain > 0:
                    k = min(1, room / gain)
                    back, room = back + x[0] * k, room - gain * k
                    x[0], x[1] = x[0] * (1 - k), x[1] * (1 - k)
            lots = [x for x in lots if x[0] > .01] + [[back, back, 0]]
    lng, sht = (sum(x[0] - x[1] for x in lots if (x[2] > 12) == k) for k in (True, False))
    return dict(worth=round(sum(x[0] for x in lots)), long=round(lng), tax=round(long_tax(lng) + sht * ST * CESS))


def instalments(n=26, monthly=25000, ret=.12):
    """n monthly instalments redeemed together: the part held over a year, and the part that is not"""
    i = (1 + ret) ** (1 / 12) - 1
    old, new = [monthly * (1 + i) ** k for k in range(n, 12, -1)], [monthly * (1 + i) ** k for k in range(min(n, 12), 0, -1)]
    g = lambda v: sum(v) - monthly * len(v)
    return dict(old=len(old), new=len(new), old_worth=round(sum(old)), new_worth=round(sum(new)), old_gain=round(g(old)), new_gain=round(g(new)), tax=round(long_tax(g(old)) + g(new) * ST * CESS))


LOTS = (("March 2022", 200000, 360000, True), ("August 2024", 300000, 390000, True), ("February 2026", 200000, 215000, False), ("October 2026", 200000, 204000, False))


def leave_now():
    """four purchases in one fund, all redeemed on 25 December 2026; and one at a time, each after its own year, on the same values"""
    load = [0 if old else worth * .01 for _, _, worth, old in LOTS]
    gain = [worth - cost - x for (_, cost, worth, _), x in zip(LOTS, load)]
    first = long_tax(gain[0])
    return dict(load=[round(x) for x in load], gain=[round(x) for x in gain], long=round(long_tax(gain[0] + gain[1])), short=round((gain[2] + gain[3]) * ST * CESS),
                all=round(sum(load) + long_tax(gain[0] + gain[1]) + (gain[2] + gain[3]) * ST * CESS), first=round(first), wait=round(first + long_tax(gain[1])))


def manager(ret=.12, start=5000000, years=5):
    """50 lakh for five years. A fund: tax once, at the end. A manager who takes every profit within the year, and one who takes it after a year.
    The 1,25,000 is taken as used elsewhere; tax is paid out of the money. need: what each must earn to leave the same as the fund"""
    fund = start * (1 + ret) ** years
    fund -= (fund - start) * LT * CESS
    end = lambda rate, x: start * (1 + x * (1 - rate * CESS)) ** years
    need = lambda rate: ((fund / start) ** (1 / years) - 1) / (1 - rate * CESS)
    return dict(fund=round(fund), busy=round(end(ST, ret)), patient=round(end(LT, ret)), need_busy=need(ST), need_patient=need(LT))


def deposit(start=2000000, ret=.065, years=3, slab=.30):
    """the same rate in a deposit, where interest is added every quarter and taxed every year, and in a debt fund, taxed at the end: as on /calculators/fd-or-debt-fund/"""
    t, real = slab * CESS, (1 + ret / 4) ** 4 - 1
    return dict(real=real, fd=round(start * (1 + real * (1 - t)) ** years), fund=round(start + start * ((1 + ret) ** years - 1) * (1 - t)))


def drawn(start=10000000, monthly=60000, ret=.07):
    """a year of monthly withdrawals from a debt fund: how much of what came out was gain"""
    worth, cost, gain = start, start, 0
    for _ in range(12):
        worth *= (1 + ret) ** (1 / 12)
        k = monthly / worth
        gain, cost, worth = gain + monthly - cost * k, cost * (1 - k), worth - monthly
    return dict(gain=round(gain), left=round(worth), out=monthly * 12)


def course(today=2500000, years=15, rise=.08, ret=.11):
    """what a course will cost, and the monthly amount that gets there, paid at the start of each month"""
    then, j, n = today * (1 + rise) ** years, (1 + ret) ** (1 / 12) - 1, years * 12
    return dict(then=round(then), monthly=round(then * j / ((1 + j) ** n - 1) / (1 + j)))


def waiting(part=1000000, parts=6, ret=.065):
    """gain made in the liquid fund by parts that move out one a month"""
    return round(sum(part * ((1 + ret) ** (k / 12) - 1) for k in range(parts)))


@lru_cache
def old_regime():
    """{salary: deductions, on top of the standard one, from which the old regime's tax is the lower}, from the engine behind our calculators"""
    import subprocess
    js = ("const T=require('./site/tax_engine.js'),p=(o,r)=>T.txCompute(o,r).payable,o={};for(const s of [1500000,2000000,2500000]){const n=p({salary:s},'new');"
          "let d=0;while(p({salary:s,g80:d},'old')>n)d+=1000;o[s]=d}o.new20=p({salary:2000000},'new');o.old20=p({salary:2000000,c80:150000},'old');o.near12=p({salary:1250000,ltcg112A:125000},'new');console.log(JSON.stringify(o))")
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, cwd=ROOT).stdout)


# ================================================================ pieces of this section
def meta(minutes, rests=""):
    return f"Updated {CHECKED}. {minutes} minutes to read.{' ' + rests if rests else ''}"


def wrong(points, title="Where we could be wrong"):
    return K.section('<ul class="kt-pts lr-wrong">' + "".join(f"<li>{x}</li>" for x in points) + "</ul>", title, "", "wrong", "wrong")


OURS = (f"Month-end NAVs of {N_FUNDS} equity funds, {F['open']} still open and {F['closed']} closed, from April 2006 to November 2026: growth option, Regular plans, so after the fund’s expenses and before your tax and exit load. "
        "Ten kinds of diversified equity fund; no theme or sector funds. The typical fund is the middle one each month, joined up.")
LIMITS = "Most funds that closed or merged before 2018 are missing, which makes the past look a little better than it was."
NAV_SRC = ("NAV history published by AMFI", "https://www.amfiindia.com/", "to 30 November 2026")
ACT_SRC = lambda s: (f"Income-tax Act, 2025: {s}", ACT, READ)
FIRST = (("25 December 2026", "First published."),)
REWRITTEN = (("25 December 2026", "Written again from the start, with our own figures."), ("6 November 2026", "First published."))
TAX_NOTE = f'<p class="kt-fine">Tax year 2026-27, for a resident, with 4% cess and no surcharge. Checked on {CHECKED}. General information; ask about your own case before you act.</p>'


def bars(rows, mark, caption, label="", data="", cls=""):
    return K.figure(K.bars(rows, mark), caption, label, data, cls)


def places(eg):
    """one fund's place among its kind, year by year: a line, first at the top, the years in the lower half marked"""
    n, P = eg["n"][0], eg["places"]
    yrs = [int(x[:4]) for x in eg["from_"][1:]]

    def draw(w, h, s):
        z = 14 if s else 15
        L, Rr, top, bot = (34 if s else 60), w - (14 if s else 30), 26, h - 62
        X, Y = lambda i: L + (Rr - L) * i / (len(P) - 1), lambda p: top + (bot - top) * (p - 1) / (n - 1)
        mid = Y((n + 1) / 2)
        o = f'<path d="M{L - 20} {mid:.1f}H{w}" stroke="{K.INK2}" stroke-width="1" stroke-dasharray="4 4"/>'
        o += K._t(X(6.6), mid - 9, "upper" if s else "upper half", "middle", "#55665E", z=z) + K._t(X(6.6), mid + 21, "lower" if s else "lower half", "middle", "#55665E", z=z)
        o += f'<path d="M{"L".join(f"{X(i):.1f} {Y(p):.1f}" for i, p in enumerate(P))}" fill="none" stroke="{K.TEAL}" stroke-width="3" stroke-linejoin="round"/>'
        for i, p in enumerate(P):
            low = p > n / 2
            o += f'<circle cx="{X(i):.1f}" cy="{Y(p):.1f}" r="{6 if s else 8}" fill="{K.YEL if low else K.TEAL}" stroke="{K.INK if low else K.TEAL}" stroke-width="1.5"/>'
            o += K._t(X(i), Y(p) + (24 if low else -14), K._ord(p) if not s else str(p), "middle", K.INK, True, z)
            if not s or i % 3 == 0:
                o += K._t(X(i), h - 6, str(yrs[i]), "middle", "#55665E", z=z)
        return o
    return K._three(draw, ((1152, 380), (720, 340), (350, 300)))


# ================================================================ 1. choosing a fund
# Opens it: someone with an app's list of "top funds" and some money. Worry: choosing wrong. After a minute: sorts the money by date, and
# knows why last year's list is a weak guide and what to look at.
def choose(B):
    h, r = F["held"], F["rated"]
    yr = lambda y: f"{y} year{'s' if int(y) > 1 else ''}"
    risk = bars([(f"Held for {yr(y)}", h[y]["below"], pc(h[y]["below"], 0 if y == "1" else 1) if y != "10" else "under 0.1%") for y in h], 0,
                "How often money put into an equity fund was worth less at the end than at the start. Every fund, every starting month since April 2006.",
                data=K.table(["Held for", "Worth less than you put in", "Grew less than 7% a year", "Typical, a year"], [(yr(y), pc(v["below"], 2 if y == "10" else 1), pc(v["under7"], 1), pc(v["mid"], 1)) for y, v in h.items()], num=(1, 2, 3)))
    led = K.table(["The money", "Needed", "Where it waits"], [
        (f"₹3,00,000 for school fees {K.ref(1)}", "February 2028", "A liquid fund, or a deposit ending that month"),
        (f"₹5,00,000 for a car {K.ref(2)}", "In about four&nbsp;years", "Debt funds of good quality"),
        (f"₹10,00,000 with no plan yet {K.ref(3)}", "Not before 2038", "Two equity funds of different kinds")])
    look = K.table(["Look at", "A good sign", "A reason to pause"], [
        ("Its lead over its index", "Ahead in most periods, by a little", "One huge year, and little around it"),
        ("The falls", "It lost less than its own kind, or no more", "It fell further each time"),
        ("Its place among its kind", "In the upper half more often than not", "You are shown only its return, never its place"),
        ("What it owns", "Companies its name would lead you to expect", "A large cap fund full of smaller companies"),
        ("Who runs it", "The person who made the record is still there", "The record belongs to someone who has left")], cls="lr-t3")
    nxt = bars([("Rated A+ by us", r["ap"], pc(r["ap"])), ("First of its kind last year", r["first"], pc(r["first"])), ("Rated C by us", r["c"], pc(r["c"]))], 0,
               f"How many finished the next twelve months in the upper half of their kind. {date(2020, 4, 1).strftime('%B %Y')} to November 2026.")
    return (K.opening("How do you choose a mutual fund?", "Start with the day you will need the money. That decides the kind of fund, and the kind decides how bad a bad year can be. The fund’s name comes last.", "answer", "/learn/how-to-choose-a-mutual-fund/",
                      meta=meta(5, f"Rests on {N_FUNDS} equity funds since 2006."))
            + K.section(K.qa([
                ("What is it, in one line?", "Many people’s money is put together, and a manager invests it in shares, bonds or both. You own units of it in your own name, and their price is printed every working day."),
                ("Can I lose money?", "Yes, for a while, and in a bad year a lot. The first chart on this page shows how often. That is why money you need soon stays in the bank."),
                ("Should I break my fixed deposits or stop my LIC policy?", "No. Deposits are for emergencies and for dates that are near. A policy stopped early usually pays back less than you put in, so ask the branch for its surrender value and its paid-up value before you decide anything."),
                ("How small can I begin?", "₹500 a month in many funds. You can stop, raise or redeem at any time in most of them. Begin with a sum you would not miss, and watch it for a year."),
                ("What do I need?", "A PAN, an Aadhaar and a bank account in your own name. We do the form with you, on a call or at our office."),
                ("What is a SIP?", "An instruction to your bank to put the same sum into a fund on the same day each month. It is a way of paying in, not a different kind of fund.")]), "Never put money in a fund before?", "Six questions first. The rest of this page can wait.", "first-time")
            + K.wide("Why the date comes first", risk, "One year in an equity fund has lost money about one time in four. Seven years, about one time in two hundred.")
            + K.sheet("The Mehtas’ ₹18 lakh", led, notes=("Fourteen months away. A fall in shares could take the fee with it, and the school will not wait.", "A car can wait six months, so a little movement is all right. A large fall is not.", "Twelve years is long enough to sit through a bad stretch and still come out ahead. It has been so far."),
                      total="₹18,00,000", foot="A made-up family.", heading="Three dates, three kinds of fund", line="The Mehtas asked which fund to choose. The useful question was when they would need the money.")
            + K.wide("Now, which fund of that kind?", look, "Compare a fund with its index and with funds like it. Never with a deposit, or a friend’s fund.")
            + K.section(
                      f'<p class="lr-say">It is a better guess than closing your eyes, and a weaker one than it looks. Of the funds that led their kind over a year, {pc(r['first'])} finished the next year in the upper half. One year shows what the market liked that year.</p>' + nxt
                      + f'<p class="kt-fine">{r["n"]:,} monthly A+ ratings, using only what was known on each date. The rules were chosen after seeing this history, so the figures flatter them. {nav.link("/method/", "How we rate, and where it falls short")}</p>', "Why not the one that came first last year?", "A rating looks at more than one number. It is still about the past.")
            + K.pair(("You can ignore", ["A low NAV. A ₹10 unit and a ₹1,000 unit both grow by the same percentage.", "“New fund offer.” A new fund has no record to look at.", "The number of stars, until you know what they count."]),
                     ("Ask before you invest", ["Is the fund house different from the ones you already use?", "Does it do a job none of your other funds does?", "What would make you leave it? Write that down on day one."]))
            + wrong(["A fund can pass every check here and still have three poor years. Good ones often do.", LIMITS, "India’s last twenty years were good ones for shares. The next twenty may be slower."])
            + K.sources((NAV_SRC, ("Our own ratings, month by month", "/method/", "April 2020 to November 2026")), REWRITTEN, OURS + " Money is put in once, at each month’s end, and looked at one to ten years later. The stretches overlap.")
            + K.nexts(("/calculators/sip/", "What could a monthly amount become?", "In a good stretch, and in a bad one."), ("/learn/when-to-sell-a-mutual-fund/", "Your fund is behind. Wait, or redeem?", "What the good ones looked like in their bad years."),
                      ("/learn/how-many-mutual-funds-should-i-own/", "How many funds are enough?", "The second fund is a different question from the first.")))


# ================================================================ 2. how many
# Opens it: the family with twelve to twenty-five funds. Worry: that tidying costs tax, or that they hold a mess. After a minute: the sixth
# fund adds little, kinds matter more than the count, and stopping instalments is free.
def many(B):
    o = F["overlap"]
    n, a, m, P = o["next"], o["alike"], o["mixed"], o["pairs"]
    fig = bars([(f"The {t} fund", n[k], pc(n[k])) for k, t in (("1", "2nd"), ("3", "4th"), ("5", "6th"), ("10", "11th"), ("15", "16th"))], 2,
               "How much of each new equity fund goes into companies you already hold.", "Bars that lengthen from 26% for the second fund to 89% for the sixteenth.")
    ten = lambda x: W(round(4000000 * x / 100, -4))
    sets = K.table(["₹40 lakh in five funds", "Two large cap, two flexi cap, one tax-saving", "Large, flexi, mid, small cap, one tax-saving"], [
        ("Different companies", str(a["companies"]), str(m["companies"])), ("Money in the ten largest", ten(a["ten"]), ten(m["ten"])), ("In a fall", "Moves like large companies do", "Falls further, and can take longer to return")], cls="lr-t3")
    pairs = bars([(t, P[k], f"{P[k]:.0f}%") for k, t in (("Large Cap x Large Cap", "Two large cap funds"), ("Flexi Cap x Large Cap", "A large cap and a flexi cap"), ("Flexi Cap x Flexi Cap", "Two flexi cap funds"), ("Mid Cap x Mid Cap", "Two mid cap funds"),
                                                         ("Small Cap x Small Cap", "Two small cap funds"), ("Large Cap x Small Cap", "A large cap and a small cap"))], 0, "How much of two funds is the same companies in the same amounts.")
    job = K.table(["What the money is for", "Funds"], [("This year’s spending and surprises", "One liquid fund"), ("Fees, a wedding, a down payment: anything with a date", "One or two debt funds"), (f"The years far ahead {K.ref(1)}", "Two to four equity funds, no two of a kind"), ((f"The whole list {K.ref(2)}", "Four to seven"), "tot")])
    steps = [dict(when="This week", title="Stop new money into the ones you will not keep", now=True, body="<p>Only the instalments stop. Nothing is redeemed, so there is no tax and no exit load.</p>"),
             dict(when="This month", title="Give every fund a job", body="<p>Write it beside the name. The funds with nothing written beside them are your list.</p>"),
             dict(when="Before 31 March", title="Let the first few go", body=f"<p>Start with the ones carrying little gain or a loss. {nav.link('/learn/tax-free-gains-each-year/', 'Up to ₹1,25,000 of long-term gain')} a person is free of tax each year.</p>"),
             dict(when="After 1 April", title="The next few", body="<p>A new tax year, a new ₹1,25,000. Two years is usually enough to get from twenty to seven.</p>")]
    return (K.opening("How many mutual funds are enough?", f"Four to seven for most families, if no two do the same job. Once you hold five equity funds, about {pc(n['5'])} of the money in a sixth goes into companies you already own.", "answer", "/learn/how-many-mutual-funds-should-i-own/",
                      figure=fig, meta=meta(5, f"Rests on what {o['funds']} equity funds held in November 2026."))
            + K.wide("Same number of funds, two different results", sets, "Which funds you hold matters more than how many.")
            + K.wide("Which pairs repeat each other?", pairs, "India has only a hundred large companies to choose from. It has hundreds of small ones.")
            + K.sheet("A list where every fund has a job", job, notes=("A second small cap fund mostly holds different companies, so two can make sense. A second large cap fund rarely does.", "Fifteen funds are hard to watch. One weak one can sit among them for years before anybody notices."), foot="An outline, before anything is known about the family.", heading="What does a full set look like?")
            + K.spine(steps, "You have twenty. What now?", "A good fund that is one too many is not a problem. There is no prize for reaching seven by Friday.", name="In this order")
            + K.section(K.qa([("How do I check two of my funds?", "Take each company both funds hold, note the smaller of its two weights, and add those up. That is the overlap. Since February 2026 SEBI has asked each fund house to publish it every month, but only between its own funds."),
                              ("Is one fund enough?", "For a first ₹5 lakh, yes. One flexi cap fund holds about sixty companies. A second one is there in case the first fund’s manager is wrong for a few years."),
                              ("Three folios of the same fund?", "That is one fund with three sets of papers. Ask the registrar to join them. No units are redeemed.")]), "Three things people ask next")
            + wrong(["Overlap counts companies, and nothing else. Two banks fall together even when they have different names.", f"The {o['funds']} portfolios are from one month. The figures move a little each month, and rarely by much.", "The sixth fund’s share is a middle figure, from two thousand sets of funds drawn by lot. Yours may be better or worse."])
            + K.sources((("Portfolios published by fund houses for November 2026", "/method/", "Regular plans, equity shares only"), ("SEBI, categories of mutual fund schemes: overlap and how it is measured", "https://www.sebi.gov.in/legal/circulars/feb-2026/categorization-and-rationalization-of-mutual-fund-schemes_99983.html", f"26 February 2026, {READ}")),
                        REWRITTEN, "Overlap is measured the way SEBI’s circular sets out. For the drawing we drew sets of funds by lot, two thousand times for each length of list, and took the middle result.")
            + K.nexts(("/calculators/redeem-or-wait/", "Redeem now, or wait", "For each fund on your list of those to go."), ("/learn/when-to-sell-a-mutual-fund/", "Your fund is behind. Wait, or redeem?", "Before you let one go for a bad year."),
                      ("/invest/portfolio-review/sample/", "See a list put in order", "A made-up family’s review, every page of it.")))


# ================================================================ 3. all at once, or in parts
# Opens it: a bonus, a matured deposit, or a flat's money in the bank. Worry: it falls the week after. After a minute: what spreading has cost
# and saved, and six dates to do it on.
def once(B):
    a, b, S = F["parts"]["6"], F["parts"]["12"], 6000000
    after = lambda x: round(S * (1 + x), -4)
    fig = bars([("All at once", after(a["worst_once"]), W(after(a["worst_once"]))), ("In six monthly parts", after(a["same_start"]), W(after(a["same_start"]))), ("In twelve monthly parts", after(b["same_start"]), W(after(b["same_start"])))], 1,
                "What ₹60 lakh was worth a year later, for someone who began at the end of December 2007, the worst of all the months we could test.")
    lead, spare = round(S * a["lead"], -3), round(S * (a["bad_parts"] - a["bad_once"]), -4)
    led = K.ledger([(f"Average year, all {a['n']} starting months: spreading left you with less by", R(lead), ""), (f"The {a['bad']} starts followed by a fall of more than a tenth: it left you with more by", R(spare), "total")], note="On ₹60 lakh, after twelve months. Money that waits is in the typical liquid fund.")
    tx = waiting()
    steps = [dict(when="Day 1", title="All ₹60 lakh into a liquid fund", now=True, body="<p>Not the savings account. It earns while it waits, and it usually comes back the next working day.</p>"),
             dict(when="The same day", title="Write down six dates", body="<p>The fifth of each month, ₹10 lakh each time. Give the instruction once, so that nobody has to decide six times.</p>"),
             dict(when="Months 1 to 6", title="Let it run", body=f"<p>Each transfer is a small redemption from the liquid fund. In all, about {R(round(tx, -2))} of gain is taxed at your slab: roughly {R(round(tx * .312, -2))} in the 30% slab.</p>"),
             dict(when="Month 7", title="Finished", body="<p>If prices have fallen by then, four or five of your six parts went in lower. If they have risen, you were in from the first month.</p>")]
    return (K.opening("All at once, or month by month?", "If it comes from your salary, invest it as you earn it. If it is already in the bank, spread it over about six months. That has cost little on average, and it takes the edge off the worst start.", "question", "/learn/sip-vs-lump-sum/",
                      facts=(("All at once was ahead after a year", f"{pc(a['ahead'])} of the time"), ("By, on average", f"₹{a['lead'] * 100:.1f} on every ₹100"), ("In the worst year it left you", f"₹{100 * (1 + a['worst_once']):.0f} of ₹100")), meta=meta(4, f"Rests on {a['n']} starting months since the end of 2007."))
            + K.wide("The worst month to begin", fig, "Going in slowly did not avoid the fall of 2008. It left more money to go in after it.")
            + K.section(f'<div class="lr-two"><div>{led}</div><div><p>Think of the first line as the price and the second as what it pays for. Most years you give up a little. About one start in fourteen, it is worth several times what it cost.</p><p>The people it helps most are the ones who would stop investing for good after a bad first year. If you know you would not, going in at once is a fair choice.</p></div></div>', "What it costs, and what it saves", "", "price", "goes")
            + K.spine(steps, "How ₹60 lakh goes in", "Six parts of ₹10 lakh. The dates are fixed before the first one.", name="The six months")
            + K.consequence("The mistake is stopping halfway.", "In month three prices are lower, the news is bad, and the next transfer feels foolish.", "<p>That is the transfer the whole plan was made for. If you would cancel it, put less into shares at the start. A smaller amount that goes in beats a larger one that does not.</p>")
            + K.pair(("Go in at once when", ["It is going into debt or liquid funds. There is little to spread.", "It came out of the market last week and is going back.", "It is a small part of what you already have in shares: a tenth or less."]),
                     ("Take longer when", ["It is most of what you own. Nine to twelve months is reasonable.", "You have never held shares before. Learn what a 10% fall feels like on a small part.", "Some of it has a date within five years. That part does not go into shares at all."]))
            + wrong([f"{a['n']} starting months sound like many, but they hold only one 2008. If the next twenty years have two, spreading will look better than it does here. If they have none, worse.", "We looked at one year after the start. Over ten years the first six months matter very little."])
            + K.sources((NAV_SRC,), REWRITTEN, OURS + " Waiting money earns the return of the typical liquid fund, Regular plans. Every start from the end of December 2007 to the end of November 2025. The liquid fund’s return for January 2008 is taken as 0.6%, because our record of liquid funds starts at the end of that month.")
            + K.nexts(("/calculators/sip/", "What could a monthly amount become?", "If your money does come from a salary."), ("/learn/when-the-market-falls/", "What do you do when the market falls?", "Read it before the first transfer, not after the fourth."),
                      ("/when/money-in-the-bank/", "A large sum has arrived", "The tax and the safe place come before the six dates.")))


# ================================================================ 4. PMS or funds
# Opens it: someone with 50 lakh or more whom a manager has called. Worry: being flattered into something that is the same thing. After a
# minute: the test is whether it differs from the funds, the hurdle tax sets, and eight questions.
def pms(B):
    p, t = F["pms"], manager()
    like, own = round(p["n"] * p["like"]), round(p["n"] * p["own"])
    fig = bars([("At least partly its own way", p["n"] - like, f"{p['n'] - like}"), ("Almost like a mutual fund", like, f"{like}")], 0, "How closely each strategy followed the nearest kind of mutual fund, month by month, over the three years to November 2026.",
               data=K.table(["Group", "Strategies", "What it means"], [("Clearly its own", str(own), "The middle fund of the nearest kind explains less than seven tenths of its monthly ups and downs"), ("Partly its own", str(p["n"] - like - own), "Between seven and nine tenths"), ("Almost like a fund", str(like), "Nine tenths or more")]))
    diff = K.table(["", "Mutual fund", "Portfolio manager"], [
        ("You can begin with", "₹500", "₹50 lakh, by SEBI’s rule"), ("What you hold", "Units of the fund", "The shares themselves, in a demat account in your name"), ("When the manager exits a share", "No tax for you", "Your gain or loss, in your return for that year"),
        ("Most in one company", "A tenth of the fund", "Whatever your agreement allows"), ("Cash, when little is worth owning", "An equity fund must stay at least 65% invested in shares, and many kinds at least 80%", "As much as your agreement allows"), ("A company you do not want", "It is in the fund or it is not", "You can ask for it to be left out"), ("How you see it", "One NAV a day, the full portfolio every month", "Your own statement, trade by trade"), ("A year, over three years: the weakest tenth and the strongest", f"Below {pc(p['funds'][0], 1)}, above {pc(p['funds'][1], 1)}", f"Below {pc(p['pms'][0], 1)}, above {pc(p['pms'][1], 1)}")], cls="lr-t3")
    led = K.table(["₹50 lakh for five years at 12% a year", "After all tax", "To match the fund, it must earn"], [("A fund, redeemed at the end", W(t["fund"]), "12%"), ("A manager who holds each share for over a year", W(t["patient"]), pc(t["need_patient"], 1)), ("A manager who takes every profit within the year", W(t["busy"]), pc(t["need_busy"], 1))], num=(1, 2),
                  note="Tax at 12.5% and 20% with cess, no surcharge, taken out of the money each year. The ₹1,25,000 that is free each year is assumed used elsewhere.")
    ask = K.table(["Ask", "Listen for"], [
        (f"What do I own here that my funds do not have? {K.ref(1)}", "Names of companies, and why a fund could not hold them"), ("Which index do your returns follow most closely?", "The honest one, not the easiest to beat"), ("What was the return after every fee, year by year?", "Each year, not one figure since the start"),
        ("Is the person who made this record still here?", "A yes, and since when"), (f"How long do you keep a share? {K.ref(2)}", "It decides your tax"), ("How much would have gone in tax last year, for me?", "A sum in rupees"),
        ("How many clients left last year?", "A number"), ("What do I pay to leave in year one, two and three?", "The page of the agreement that says it")], cls="lr-ask")
    return (K.opening("A PMS, or more mutual funds?", "A portfolio manager has room that a fund does not: more than a tenth of your money in one company, a large part held in cash, a company you object to left out. It is worth having when yours uses that room, and when the money is a further sum and not the first.", "answer", "/learn/pms-vs-mutual-funds/",
                      meta=meta(5, "Rests on returns reported to APMI, after fees and before your tax."))
            + K.wide("What a manager may do for you", diff, "Look twice at the last row. The strongest did better than the strongest funds and the weakest did worse, so the choice of manager matters more here.")
            + K.section(fig + "<div class=lr-cols><p>About three in four moved at least partly in their own way.</p><p>The rest moved almost like an ordinary kind of mutual fund, which you may already hold. That is what the first of the eight questions below is for.</p></div>", "Do they use the room?", f"{p['n']} equity strategies with a three-year record.")
            + K.section(f'<div class="lr-two"><div>{led}</div><div><p>A fund pays no tax when it changes what it holds. You pay once, when you redeem, and until then the unpaid tax goes on earning for you.</p><p>With a portfolio manager the shares are yours, so each profit is yours to declare that year. A manager who takes every profit within the year starts each one about a point and a half behind the fund. Patience costs far less: ask how long they hold.</p></div></div>', "The tax comes every year", "In a fund you decide when the tax falls. With a portfolio manager, the manager does.", "tax", "goes")
            + K.sheet("Before you invest in a PMS", ask, notes=("If the answer is a list of large banks and software companies, you own them already.", "If this is much longer than two years, tax is a small matter."), foot="Print it, or send it to them before you meet.", heading="Eight questions for the manager", line="Good managers have answered them many times. Take the answers in writing.")
            + K.pair(("It fits when", ["Your funds are in order and this is a further sum, not the first one.", "It holds fewer companies, or smaller ones, than a fund could.", "You can watch it fall behind for two years and stay."]),
                     ("Stay with funds when", ["₹50 lakh is most of what you have. The rule sets the least a manager may accept. It does not tell you what is sensible for you.", "You would need the money on a date.", "The answer to the first question was “a more personal service”."]))
            + wrong(["Three years is a short record, and these three were unusual ones: a strong year, then two dull ones.", "Strategies that closed are missing, so the group looks better than it was.", "A strategy’s return is the average of its clients. Yours can differ, because you joined on another day."])
            + K.sources((("APMI, monthly reports of portfolio managers", "https://www.apmiindia.org/", "December 2023 to November 2026"), ("SEBI (Portfolio Managers) Regulations, 2020: least amount of ₹50 lakh", "https://www.sebi.gov.in/", READ), ("SEBI, categories of mutual fund schemes: least amounts in shares", "https://www.sebi.gov.in/legal/circulars/feb-2026/categorization-and-rationalization-of-mutual-fund-schemes_99983.html", f"26 February 2026, {READ}"), ACT_SRC("sections 196 and 198")),
                        REWRITTEN, "Each strategy’s monthly returns were set beside the middle fund of each of ten kinds of equity fund, and we kept the kind it followed most closely.")
            + K.nexts(("/calculators/how-much-could-it-fall/", "How much could it fall?", "In rupees, before the money goes in."), ("/method/", "How we rate portfolio managers", "Which index each one is measured against, and why."), ("/pms/", "Look up a strategy", "Its record after fees, beside the index it follows.")))


# ================================================================ 5. a fund that is behind
# Opens it: someone with a fund in red. Worry: am I a fool to wait, or a fool to go. After a minute: a bad year is normal even for the good
# ones; five questions that tell the two cases apart.
def behind(B):
    d, eg = F["decade"], F["decade"]["example"]
    fig = K.figure(places(eg), f"One large cap fund’s place among {eg['n'][0]}, each year to November. The yellow years are the ones it spent in the lower half.", label=f"Places by year: {', '.join(K._ord(p) for p in eg['places'])}. Over the ten years together it came {K._ord(eg['end'])}.")
    ab = F["after_bad"]
    test = K.table(["The question", "Mid Cap Fund 1", "Mid Cap Fund 2"], [
        ("Behind what?", "3 points behind its kind over a year", "3 points behind its kind over a year"), (f"Same manager? {K.ref(1)}", "Yes, eight years", "Left in May"), (f"Still the fund you chose? {K.ref(2)}", "Yes", "No. Outside SEBI’s limits two months running"),
        (f"Behind in rises and in&nbsp;falls? {K.ref(3)}", "Only in the rise", "In both"), ("Do you still need this kind?", "Yes", "Yes"), (("Decision", "Keep. Look again in June", "Leave, in two parts"), "tot")], cls="lr-t3")
    g = 1000000
    tax1, tax2 = long_tax(g), 2 * long_tax(g / 2)
    led = K.ledger([("Gain, held over a year", (R(g), R(g)), ""), ("Free of tax", (R(FREE), R(2 * FREE)), "less"), ("Tax", (R(round(tax1)), R(round(tax2))), "total")], head=("", "All in March", "Half in March, half in April"))
    return (K.opening("Your fund is behind. Wait, or redeem?", f"One bad year is not a reason to leave. This fund had four of them, and still finished {K._ord(eg['end'])} of {eg['of']} over ten years. Leave when the reason you chose it has gone.", "answer", "/learn/when-to-sell-a-mutual-fund/",
                      figure=fig, meta=meta(4, f"Rests on {N_FUNDS} equity funds."))
            + K.statement(f"Of the {d['funds']} funds that finished highest over ten years, {K.hl('every one')} spent at least a year in the lower half of its kind. Four years out of ten was typical.", f"The top quarter of each kind over the ten years to November 2026. {d['quarter']} of the {d['funds']} had a year in the bottom quarter.")
            + K.aside("And after a very bad year?", f"<p>Of the funds that finished a year in the bottom quarter of their kind, {pc(ab['top'])} were in the upper half the year after. That is close to an even chance.</p><p>So the bad year by itself tells you little, in either direction. Patience is not a reason to stay, and being annoyed is not a reason to go. You have to look at why.</p>", "Slightly under half came back.")
            + K.sheet("Two funds, both 3 points behind", test, notes=("The record belongs to whoever made it. When that person goes, you are holding a new fund under an old name.", "A mid cap fund that has filled up with large companies is no longer doing its job. We show this on a fund’s page when it happens.", "Behind in a rise can be caution. Behind in a rise and in a fall is not a style."), foot="Made-up funds.", heading="The same shortfall, two answers", line="Five questions, ten minutes. Do them once a year and not on a bad day.")
            + K.section(f'<div class="lr-two"><div>{led}</div><div><p>If it is time to leave, look at the calendar first. A tax year ends on 31 March, and each one brings its own ₹1,25,000 of tax-free gain.</p><p>Also check that every purchase has completed a year. Before that the gain is taxed at 20%, and many equity funds keep 1%.</p></div></div>', "Leaving costs less in two parts", f"On ₹10 lakh of gain, waiting a few weeks for half of it saves {R(round(tax1 - tax2))}.", "leave", "goes")
            + K.pair(("Good reasons to redeem", ["You need the money, or will within three years.", "The fund is no longer the fund you chose.", "It does the same job as another one you hold."]), ("Poor reasons", ["The market has fallen. Your fund fell with it.", "Another fund did better last year.", "It is in red, and you want to stop seeing it."]))
            + wrong(["The leading funds are easy to find once the ten years are over. Nobody could have named all of them in 2016.", "Some funds in the lower half stay there for good. Our figure says a bad year is common among the good ones. It does not say a bad year is a good sign.", LIMITS])
            + K.sources((NAV_SRC, ACT_SRC("section 198")), REWRITTEN, OURS + " Years run from December to November. Only funds with the full ten years, in kinds with eight or more of them.")
            + K.nexts(("/calculators/capital-gains-tax/", "The tax if you leave", "With your own dates."), ("/learn/mutual-fund-exit-load/", "What does it cost to leave a fund?", "Purchase by purchase, load and tax together."), ("/mutual-funds/", "Look up your fund", "Its place among its kind, and any warning on it.")))


# ================================================================ 6. the 1,25,000
# Opens it: someone who has read "tax harvesting" in February. Worry: missing a trick, or doing it wrongly. After a minute: how, how much it
# is really worth, and when to leave it alone.
def free_gain(B):
    a, b, most = harvest(25000, 10, False), harvest(25000, 10, True), round(FREE * LT * CESS)
    steps = [dict(when="In February", title="Add up what you have already used", now=True, body="<p>The ₹1,25,000 covers all your long-term gains on shares and equity funds in the year, together. Redeemed something in July? That counts.</p>"),
             dict(when="By 19 March", title="Redeem units with that much gain in them", body="<p>Units more than twelve months old. The oldest go first, and they usually hold the most gain, so a small redemption is enough.</p>"),
             dict(when="When the money arrives", title="Put it back", body="<p>The same day, into the same fund if you like it. The law has no waiting period. You will be out of the market for two or three days.</p><p>These are new units, so a new twelve months begins. Until it is over, any gain on them is taxed at 20% and the exit load may apply again. Do not do this with money you will need within a year.</p>"),
             dict(when="In July", title="Show it in your return", body="<p>The gain goes in even though the tax on it is nothing.</p>")]
    led = K.ledger([("Worth after ten years", (R(a["worth"]), R(b["worth"])), ""), ("Gain left to tax", (R(a["long"]), R(b["long"])), ""), ("Tax at the end", (R(a["tax"]), R(b["tax"])), "total")], head=("", "Left alone", "Used each March"),
                   note="₹25,000 a month at 12% a year. The 12% is an assumption, to show the sum. No market pays it steadily. The same money throughout. The purchase cost has moved up, and the year has begun again.")
    return (K.opening("How do you use the ₹1,25,000 each year?", f"Redeem enough equity fund units each March to take ₹1,25,000 of long-term gain, and put the money straight back. No tax is due, and your purchase cost moves up. It is worth up to {R(most)} a person a year.", "answer", "/learn/tax-free-gains-each-year/", meta=meta(4, "Tax year 2026-27."))
            + K.section(K.plate("₹1,25,000", "of long-term gain on shares and equity funds, free of tax", [("Who", "Each person, in each tax year"), ("Which regime", "Both"), ("Last day", "31 March. What is unused does not carry over"), ("Section", "198 of the 2025 Act, 112A of the 1961 Act")], CHECKED, ("Income-tax Act, 2025", ACT)), "", "", "rule")
            + K.consequence("Stop here if your income is near ₹12 lakh.", "In the new regime no tax is due up to ₹12 lakh of total income. The Act can be read two ways, and we found no ruling that settles it.",
                            f"<div class=lr-read><p><b>Read strictly,</b> the gain counts towards the ₹12 lakh even when no tax falls on it. A salary of ₹12,50,000 and a gain of ₹1,25,000 would then cost {R(old_regime()['near12'])} on the salary, to save {R(most)}.</p>"
                            "<p><b>Read the other way,</b> such gains are left out of the count, and nothing is due.</p><p>We plan on the strict reading. Keep salary, interest and gains together at ₹12 lakh or less, or leave the gain alone. In the old regime the same question comes up at ₹5 lakh.</p></div>", "Income-tax Act, 2025, sections 156 and 198.")
            + K.spine(steps, "Once a year, in this order", "Last-day redemptions can miss the NAV they need. Leave a week.", name="The four steps")
            + K.section(f'<div class="lr-two"><div>{led}</div><div><p>Ten years of doing this saves about {W(round(a["tax"] - b["tax"], -4))} here. That is worth half an hour each March.</p><p>It is also less than you may have read. The headline figure is {R(most)} a year, but some of what you save now you would have been able to use at the end anyway.</p></div></div>', "What it is worth over ten years", "", "worth", "goes")
            + K.pair(("Leave it alone when", ["The units are under a year old. The gain is then taxed at 20%, and there may be an exit load.", "You are leaving the fund anyway. Use the ₹1,25,000 for that.", "You have a loss to use. Set it against the gain first; that may already bring the tax to nothing.", "It is an ELSS inside its three years."]),
                     ("Ask first when", ["You are an NRI. The fund house deducts tax before paying you.", "You need the redeemed units as security for a loan."]),
                     "When the trick does not fit")
            + K.aside("Two people, two allowances", "<p>If your wife has invested her own money, she has her own ₹1,25,000, and so does a son or daughter over 18.</p><p>Giving her units so that she can use her allowance does not work. When a husband, a wife or a son’s wife is given money, the gain on it is added back to the giver’s income. A gift to your parents or to an adult child is theirs, and so is the gain. A gift is a real one: the money is no longer yours.</p>" + TAX_NOTE, "It goes by whose money it was.")
            + (K.section(K.act_by(date(2027, 3, 19), "Give the redemption by this day", "It is a Friday. It leaves time for two market holidays, and for the money to go back in, before the tax year ends."), "", "", "march", "act") if date.today() <= date(2027, 3, 19) else "")
            + wrong(["The rate or the limit can change in any Budget. The one on 1 February 2027 will apply from the next tax year, or from the day it says.", "If the market jumps in the two or three days you are out, that can cost more than the tax you saved. It can also go the other way."])
            + K.sources((ACT_SRC("section 198 for the rate and the limit, section 99 for gifts, section 156 for the rebate"),), FIRST, "We ran the instalments month by month, twice: once untouched, and once redeeming ₹1,25,000 of gain at the end of every twelfth month but the last. Tax at 12.5% above ₹1,25,000, and 20% on units under a year old, with cess.")
            + K.nexts(("/calculators/capital-gains-tax/", "The tax on your own gain", "It shows how much of the ₹1,25,000 is left."), ("/learn/capital-gains-tax-on-mutual-funds/", "How are mutual funds taxed?", "Every kind of fund, on one page."), ("/learn/mutual-fund-exit-load/", "What does it cost to leave a fund?", "If the fund itself is the problem."))
            + B.trust_box("/income-tax/"))


# ================================================================ 7. when the market falls
# Opens it: anybody, on the worst day. Worry: it will all go. After a minute: one question, a drawing of how it went before, and permission to do nothing.
def fall(B):
    f = F["falls"]
    s, v, mo = f["sip"], f["values"], f["months"]
    big = K.deep_falls(v, .2)
    mn = lambda i: date(int(mo[i][:4]), int(mo[i][5:]), 1).strftime("%B %Y")
    names = {l: mo[l][:4] if mo[l][:4] != "2009" else "2008-09" for _, l, _, _ in big}
    data = K.table(["From", "Lowest at", "Fall", "Back at the old high"], [(mn(a), mn(l), "−" + pc(d), f"{mn(b)}, after {K._span(b - a)}") for a, l, b, d in big], num=(2,))
    fig = K.figure(K.falls(v, [(i, m[:4]) for i, m in enumerate(mo) if m[5:] == "01" and int(m[:4]) % 4 == 0], lambda x: R(x * 1000), "November 2026", .2, names, [mn(i) for i in range(len(v))]),
                   "₹1,00,000 in the typical equity fund since April 2006, after the fund’s expenses. Yellow is the time spent below the old high, for every fall of a fifth or more.", data=data)
    led = K.ledger([("Paid in by February 2009, the lowest point", R(s["paid_low"]), ""), ("What it was worth that day", R(s["low"]), ""), ("Paid in by October 2010, when the fund was back at its old high", R(s["paid"]), "sum"), ("What it was worth then", R(s["worth"]), "total")], note="₹10,000 a month, begun in January 2008, right after the top.")
    letter = (f"<p>To ourselves, for the next fall. {K.ref(1)}</p><ol><li>The money we need before ______ is not in shares. It is in ______.</li><li>Our instalments go on. They are ₹______ a month.</li><li>We hold ____% in shares. If it drops below ____%, we move some across, once, on the first of the next month.</li>"
              "<li>We do not decide anything on a day when it is in the headlines.</li><li>Before we redeem, we both agree, and we call ______ first.</li></ol>")
    pr = 5000000 * .72
    return (K.opening("What should you do when the market falls?", "Ask one question: do you need any of this money within three years? If not, do nothing today. Bigger falls than most people have seen were made good. After the worst, in 2008, the typical fund was back in under three years, and the index took over six.", "answer", "/learn/when-the-market-falls/",
                      figure=fig, meta=meta(4, f"Rests on {N_FUNDS} equity funds since 2006."))
            + K.section(K.qa([("Is any of it needed within three years?", "Fees, a wedding, a house: that part should not be in shares. Move it, even now. It was in the wrong place last month too. New money is different: if its date is within five years, do not start it in shares."),
                              ("Is it all of them, or only your fund?", f"If every fund of its kind is down by about as much, it is the market. If yours is far below the rest, {nav.link('/learn/when-to-sell-a-mutual-fund/', 'that is another question')}."),
                              ("Have your plans changed?", "If the date and the need are what they were in calm weather, so is the plan.")]), "Three questions for today", "They take one minute. Then close the app.")
            + K.section(f'<div class="lr-two"><div>{led}</div><div><p>This family had the worst luck there is: their first instalment went in at the top. After fourteen months a third of their money seemed to have gone.</p><p>They kept paying. The fund only had to come back to where it began for them to be {R(s["worth"] - s["paid"])} ahead, because most of their units were purchased on the way down and up again.</p><p>Someone who stopped in February 2009 missed the next twelve months, in which the typical fund nearly doubled.</p></div></div>', "What the instalments did", "The monthly amount matters most in the months it feels worst.", "sip", "goes")
            + K.pair(("The Sens", ["₹50 lakh in equity funds. ₹10 lakh of it for a course in eighteen months.", f"A fall like 2020’s takes it to {W(pr)}. The fee is still ₹10 lakh.", f"They redeem at the bottom. {W(pr - 1000000)} is left to recover."]), ("The Iyers", ["The same ₹50 lakh, but the ₹10 lakh moved to a liquid fund a year earlier.", f"Their ₹40 lakh of shares falls to {W(4000000 * .72)}.", "They pay the fee from the liquid fund and touch nothing else. All of it is there for the way back."]),
                     "Two families, one fall", "They held the same funds. One of them had looked at the dates first.")
            + K.sheet("Our own rules for the next fall", f'<div class="lr-letter">{letter}</div>', notes=("Fill in the blanks on a quiet Sunday. Put it where you will both find it.",), heading="Write this now, while it is calm", line="Almost every bad decision in a fall is made in a hurry, and alone.")
            + K.aside("Is there anything worth doing?", "<p><b>Put the mix back.</b> If you wanted six parts in ten in shares and now have five, move a part across. That is purchasing lower, by rule and not by courage.</p><p><b>Use a loss.</b> If a fund you meant to leave is now worth less than you paid, redeeming it gives you a loss to set against other gains. File your return on time, and what is unused carries forward for eight years.</p>", "Two things, and neither is urgent.")
            + wrong([f"The deepest fall here rests on {f['funds']['2008']['funds']} funds that are still in our record. Those that did not survive it are missing.", "The typical fund was back in 2 years 10 months. The Nifty 500 index, dividends included, took 6 years 3 months: it came within 4% of its old high in October 2010, fell again, and passed it only in March 2014. Many single funds took well over four years. Plan on the longer figure.", "In other countries shares have taken much longer than three years to come back. India’s record is short.", "These are month-end figures. On the worst day it looked worse than this."])
            + K.sources((NAV_SRC, ACT_SRC("sections 108 and 111, losses")), FIRST, OURS + " The scale of the drawing goes by ratio, so that a fall of half looks the same in any year.")
            + K.nexts(("/calculators/how-much-could-it-fall/", "How much could yours fall?", "Every large fall since 1995, in your rupees."), ("/learn/sip-vs-lump-sum/", "All at once, or month by month?", "If you have money waiting to go in."), ("/learn/money-for-a-date/", "Will the fee be there on the day?", "How the Iyers’ ₹10 lakh came to be in the right place.")))


# ================================================================ 8. nominee or heir
# Opens it: a husband of fifty after a friend's death, or a wife who has asked. Worry: that the family cannot get at the money, or fights over it.
# After a minute: a nominee receives, an heir owns; three names, not ten; and what to check this evening.
def nominee(B):
    rows = [(f"His two oldest mutual fund folios {K.ref(1)}", "His father, who died in 2019", "Name his wife"), (f"His demat account {K.ref(2)}", "His brother", "Decide who, and make the will say the same"), ("Her mutual funds", "Her husband", "Nothing to do"),
            (f"Three folios held jointly {K.ref(3)}", "Nobody", "Add one, with both&nbsp;agreeing"), (f"Four fixed deposits {K.ref(4)}", "His wife", "Nothing to do"), (f"Their daughter’s folio. She is 15 {K.ref(5)}", "Not allowed", "Put a date in the diary for her eighteenth&nbsp;birthday")]
    who = K.table(["Mr Rao dies without a will. His demat account holds ₹40 lakh", "Receives the shares", "Owns them"], [("His brother, the nominee", "All of it", "Nothing"), ("His wife", "Nothing yet", "₹10 lakh"), ("His son and his daughter", "Nothing yet", "₹10 lakh each"), ("His mother", "Nothing yet", "₹10 lakh")], cls="lr-t3",
                  note="Under the Hindu Succession Act, 1956, sections 8 and 10: the widow, each child and the mother take one share each. Other families follow other laws. With a will, the will decides.")
    steps = [dict(when="First half hour", title="List every account", now=True, body="<p>Funds, demat, bank accounts, deposits, locker, provident fund, PPF, NPS, insurance. For each: whose name, who is the nominee.</p>"),
             dict(when="Next half hour", title="Correct the names online", body="<p>For funds and demat you need the nominee’s name and how you are related, nothing more. No witness. You can change it as often as you like, and they must send you an acknowledgement each time.</p>"),
             dict(when="Before bed", title="Write one page for your wife or husband", body="<p>What there is, where the papers are, whom to call. No passwords on it.</p>"),
             dict(when="This month", title="See a lawyer about a will", body="<p>Two pages are enough for most families. Give the will and the nominations the same names.</p>")]
    return (K.opening("Is a nominee an heir?", "No. A nominee receives your investments so that they are not stuck. Your will, or the law where there is no will, decides who owns them. For funds and shares you can now name up to three nominees. Many websites still say ten.", "question", "/learn/nominee-or-heir/",
                      facts=(("Mutual funds and demat, since 1 September 2026", "Up to 3 nominees"), ("Bank deposits, since 1 November 2025", "Up to 4"), ("A folio in a child’s name", "No nominee allowed")), meta=meta(5))
            + K.wide("Who receives, and who owns", who, "Mr Rao opened his demat account before he was married, and named his brother.")
            + K.consequence("“Nomination process therefore does not override the succession laws.”", "The Supreme Court, 14 December 2023. The case was about shares and mutual funds, and nominees who believed they had become the owners.", "<p>A nominee who keeps the money can be taken to court by the heirs. A brother and a widow should not have to find that out from each other.</p>", "Shakti Yezdani v. Jayanand Jayant Salgaonkar, 2023 INSC 1076, paragraph 46.")
            + K.sheet("The Raos’ list, on one evening", K.table(["What they hold", "Nominee now", "What to do"], rows, cls="lr-t3"), notes=("Common in folios opened before marriage. With no living nominee, the family needs more papers.", "It is legal to name a brother. It is unkind to leave him explaining to your wife why the shares came to him.",
                      "In a joint folio the other holder comes first. A nominee is optional, and matters if both die together.", "A bank allows up to four names for a deposit, together or one after another.", "A folio held for a child cannot have a nominee. When she turns 18 it has to be changed into her own name before anything else can be done with it."),
                      foot="A made-up family.", heading="What a family usually finds", line="Six lines. Three of them need doing something about.")
            + K.spine(steps, "Put it right in an evening", "", name="One evening")
            + K.section(K.qa([("Life insurance is different", "If you name your parents, wife, husband or children as nominees on your own life policy, the law treats the money as theirs. Name anybody else, and they hold it for your heirs."),
                              ("What if I name nobody?", "A new account in one name must either have a nominee or carry your written choice not to have one. Without a nominee the family needs more papers, and above ₹10 lakh at one fund house, or ₹30 lakh in a demat account, a will or a paper from a court or an authority."),
                              ("Can I name a child?", "Yes. Give the date of birth. Until the child is 18 a guardian receives the money."),
                              ("How is it divided among three?", "By the percentages you write. If you write none, equally.")]), "Four questions that follow", "", "more")
            + wrong(["We do not write wills and we are not lawyers. Which succession law applies to your family, and to property that came down from grandparents, is a question for one.", "Old rules sit in many places. If a form still has room for ten names, it is an old form."])
            + K.sources((("SEBI, nomination in demat accounts and mutual fund folios: circular 12676", "https://nsdl.com/nsdl/2026-08/32%20SEBI%20Circular%20dated%2029%20May%202026.pdf", f"29 May 2026, in force 1 September 2026, {READ}"),
                         ("Supreme Court, 2023 INSC 1076", "https://api.sci.gov.in/supremecourt/2017/3101/3101_2017_7_1501_49073_Judgement_14-Dec-2023.pdf", f"14 December 2023, {READ}"),
                         ("SEBI, transmission of securities: papers and limits", "https://www.sebi.gov.in/sebi_data/attachdocs/jul-2026/1784869499027.pdf", f"23 July 2026, {READ}"),
                         ("AMFI’s nomination form: none where the holder is a minor", "https://www.amfiindia.com/uploads/Nomination_Form_Format_Sep_2026_ab1877c0b1.pdf", "September 2026"),
                         ("Ministry of Finance, nominations in bank accounts", "https://pib.gov.in/PressReleasePage.aspx?PRID=2181734", f"October 2025, {READ}"),
                         ("Hindu Succession Act, 1956, section 10", "https://www.advocatekhoj.com/library/bareacts/hindusuccession/10.php", f"a copy, {READ}"), ("Insurance Act, 1938, section 39", "https://www.advocatekhoj.com/library/bareacts/insurance/39.php", f"a copy, {READ}")), FIRST)
            + K.nexts(("/income-tax/gifts-and-inheritance/", "Is what they receive taxed?", "Not on the day. The gain later is."), ("/when/someone-has-died/", "When someone has died", "Which office asks for which paper, and what can wait."), ("/invest/portfolio-review/", "Your review, in writing", "It checks the nominee on every folio.")))


# ================================================================ 9. tax on funds
# Opens it: anyone about to redeem, or filling a return. Worry: how much, and have I got the date wrong. After a minute: finds the kind and
# the date in one table and the rate beside it.
def tax(B):
    s = instalments()
    kinds = K.table(["Your fund", "Held", "Tax on the gain"], [
        ("<b>Equity funds</b>, arbitrage funds, and hybrids with 65% or more in Indian shares", "Up to 12 months", "20%"), (("", "Over 12 months", "12.5%, after the first ₹1,25,000 of the year"), "lr-more"),
        ("<b>Debt funds</b>, units purchased on or after 1 April 2023", "Any length of time", "Your slab rate"), (("<b>Debt funds</b>, units purchased before that", "Up to 24 months", "Your slab rate"), ""), (("", "Over 24 months", "12.5%"), "lr-more"),
        (("<b>Everything between</b>: other hybrids, foreign shares, gold through a fund of funds", "Up to 24 months", "Your slab rate"), ""), (("", "Over 24 months", "12.5%"), "lr-more")], cls="lr-kinds",
        note="Add 4% cess, and a surcharge if your total income is above ₹50 lakh. Gold and silver ETFs on the exchange become long term after 12 months.")
    led = K.ledger([(f"First {s['old']} instalments, over a year old: gain {K.ref(1)}", R(s["old_gain"]), ""), (f"Last {s['new']} instalments, not yet a year old: gain {K.ref(2)}", R(s["new_gain"]), ""), ("Tax on the older part, inside the ₹1,25,000", "₹0", "sum"), (f"Tax on the newer part, 20% and cess {K.ref(3)}", R(s["tax"]), "total")])
    return (K.opening("How are mutual funds taxed?", "Only when you redeem, and only on the gain. For an equity fund it is 20% within a year and 12.5% after that, with the first ₹1,25,000 of long-term gain free each tax year. Most debt funds are taxed at your slab.", "answer", "/learn/capital-gains-tax-on-mutual-funds/", meta=meta(5, "Tax year 2026-27, Income-tax Act, 2025."))
            + K.wide("Find your fund, then your date", kinds, "What the fund holds decides the row. The day you purchased decides the line.")
            + K.sheet("A monthly instalment, redeemed after two years", led, notes=("Units leave in the order they came. Each instalment has its own date and its own year.", "To the tax rules these are separate purchases, some of them only a month old.", f"Had the family redeemed only the first {s['old']}, the tax would be nothing. The other {s['new']} complete their year one month at a time."),
                      total=R(s["old_worth"] + s["new_worth"]), foot=f"{s['old'] + s['new']} instalments of ₹25,000 in an equity fund, growing at an even 12% a year for the example.", heading="A SIP is many purchases", line="This is where most people get the date wrong.")
            + K.reading([
                ("switch", "Does a switch count as redeeming?", "<p>Yes. From one fund to another, or from one plan of a fund to another, the first is redeemed and the second purchased. Tax is due and the year begins again. If two funds are merged by the fund house, it does not count, and your old dates carry over.[[Section 70 of the Income-tax Act, 2025, for units exchanged when schemes merge.]]</p>"),
                ("dividend", "What about the “dividend” option?", "<p>Now called IDCW. It is your own money coming back to you, and all of it is taxed at your slab in the year you get it. Someone in the 30% slab who does not need the cash usually does better in the growth option, where the tax waits until you redeem.[[Above ₹10,000 a year from one fund house, 10% is deducted before it reaches you. Claim it in your return.]]</p>"),
                ("loss", "Can a loss help?", "<p>A loss on units held for a short time can be set against any capital gain of the year. A loss on units held long can be set only against long-term gains. Neither can be used against salary or rent.</p><p>What is left over carries forward for eight tax years, but only if you file that year’s return by its due date. People lose this more often than they lose the money.[[Sections 108, 111 and 121.]]</p>"),
                ("old", "Units from before February 2018", "<p>For equity funds held since then, your cost is not what you paid. It is usually the value on 31 January 2018, if that was higher, so the gain of the earlier years is not taxed. Your capital gains statement from CAMS or KFintech already does this. Check that it has.[[The cost cannot be taken higher than the price you redeem at. Section 90.]]</p>"),
                ("return", "Where does it go in the return?", "<p>Ask CAMS and KFintech for the capital gains statement; one request covers most fund houses. The tax department’s own list often shows the whole amount you redeemed. That is not your gain. File from the statement.</p>")])
            + K.pair(("Three ways to pay less", [nav.link("/learn/tax-free-gains-each-year/", "Use the ₹1,25,000") + " each year instead of saving it all for one.", "Split a large redemption across 31 March. If your income is near ₹12 lakh in the new regime, " + nav.link("/learn/tax-free-gains-each-year/", "read this first") + ".", "Let a purchase finish its year. A few weeks can turn 20% into 12.5%."]),
                     ("Three that go wrong", ["Giving units to your husband or wife to redeem. The gain comes back to you.", "Staying in a poor fund for years to avoid a tax that would have been small.", "Forgetting advance tax. If more than ₹10,000 is due for the year, it has dates."]))
            + wrong(["A hybrid fund’s row depends on what it held over the year, and the fund house tells you which it is. The name does not.", "Surcharge is not in the sum above. NRIs have tax deducted before they are paid, and other rules besides."])
            + K.sources((ACT_SRC("sections 70, 72, 76, 90, 99, 108, 111, 121, 196, 197 and 198"),), REWRITTEN, "The instalment example is worked month by month. The rates are read from the Act and not from another website.")
            + K.nexts(("/calculators/capital-gains-tax/", "Work out your own", "Type the dates and the amounts."), ("/learn/mutual-fund-exit-load/", "What does it cost to leave a fund?", "The exit load, on top of the tax."), ("/income-tax/advance-tax-calculator/", "Is advance tax due?", "The next date, and the amount."))
            + B.trust_box("/income-tax/"))


# ================================================================ 10. ELSS
# Opens it: a salaried person in January, asked for proof of investments. Worry: losing tax by not investing before 31 March. After a minute: in the new
# regime there is nothing to lose; in the old one, whether the limit is already full.
def elss(B):
    o, e = old_regime(), F["elss"]
    fig = bars([(f"Salary of ₹{int(s) // 100000} lakh", o[s], W(o[s])) for s in ("1500000", "2000000", "2500000")], 1, "The deductions and exempt allowances, such as house rent, that you need on top of the standard deduction before the old regime’s tax is lower.")
    led = K.ledger([("The limit for the year", "₹1,50,000", ""), (f"Provident fund, taken from the salary {K.ref(1)}", "₹86,400", "less"), ("Life insurance premium", "₹24,000", "less"), ("Room left for a tax-saving fund", "₹39,600", "total"), ("Tax saved by filling it, in the 30% slab", R(round(39600 * .312)), "")])
    return (K.opening("Is a tax-saving fund worth it?", "In the new tax regime it saves no tax at all. In the old one it saves up to ₹46,800, but only if your provident fund and insurance have not already filled the ₹1,50,000 limit. First find out which regime you are in.", "answer", "/learn/elss-tax-saving-mutual-funds/",
                      actions=nav.link("/income-tax/calculator/", "Compare the two regimes with your own figures", missing="drop"), meta=meta(4, "Tax year 2026-27."))
            + K.wide("Does the old regime still suit you?", fig, f"At ₹20 lakh, ₹1,50,000 of tax-saving funds alone leaves the old regime’s tax {R(o['old20'] - o['new20'])} higher. It takes a home loan, rent and health cover as well.")
            + K.sheet("How much room is left?", led, notes=(f"Look at the payslip before the fund. Many salaried people find that the limit is nearly full by itself.",), foot="A made-up employee on the old regime, basic pay ₹60,000 a month. The limit covers provident fund, PPF, insurance premiums, school fees, home loan principal and tax-saving funds together.", heading="If you are on the old regime, do this sum first")
            + K.aside("What the three years mean", f"<p>Each purchase is locked for three years from its own date. If you invest monthly, the instalment of March 2027 is free in March 2030, and April’s a month later.</p><p>Three years is also short for shares. In our record of {e['funds']} tax-saving funds since 2006, about one three-year stretch in twenty ended below where it began. When the lock opens, you are free to stay.</p>", "The lock ends on a day. The reason to hold may not.")
            + K.pair(("You hold one, and are in the new regime", ["Nothing is lost. Treat it as an equity fund and judge it like any other.", "Stop the instalment if its only purpose was the deduction. A flexi cap fund does the same work without the lock.", "Do not redeem in a hurry on the day the lock opens. Check the gain first."]),
                     ("You are choosing one now", ["Invest monthly through the year. A lump sum in the last week of March goes in at whatever price that week has.", "Hold one fund, or two. Five of them, one from each year, is a common mess.", "Leave a few days before 31 March. The money has to reach the fund house by then."]), "Two different readers")
            + K.section(K.qa([("Can I change regime every year?", "With a salary, yes, when you file. With business income, you can go back to the new one once and then stay."), ("Does the employer’s form decide it?", "No. The form fixes what is deducted from your pay. You choose finally in the return, filed by the due date."), ("What if I miss 31 March?", "You lose that year’s deduction and nothing else. Money invested in April counts for the year that has just begun."), ("Is there tax when I redeem?", "Yes, as for any equity fund: 12.5% on long-term gain above ₹1,25,000 in the year.")]), "Asked every January")
            + wrong(["The bars are for one person with a salary and no other income. Rent, a home loan or parents over sixty can change the answer, so use your own figures.", "Governments have been moving people to the new regime for six years. A deduction can be cut in any Budget."])
            + K.sources((ACT_SRC("section 123 and Schedule XV for the deduction, section 202 for the new regime"), NAV_SRC), REWRITTEN, "The bars come from the engine behind our income tax calculator, which works out both regimes and raises the deductions until the old one is lower. Tax saved is 31.2% of the amount, the 30% slab with cess.")
            + K.nexts(("/income-tax/calculator/", "Old regime or new?", "Both, side by side."), ("/learn/how-many-mutual-funds-should-i-own/", "How many funds are enough?", "If you have one tax-saving fund from every year."), ("/mutual-funds/elss/", "Tax-saving funds, rated", "Each beside its own kind."))
            + B.trust_box("/income-tax/"))


# ================================================================ 11. leaving a fund
# Opens it: someone about to press redeem. Worry: hidden charges. After a minute: load and tax go purchase by purchase, oldest first, and waiting for the youngest
# units is what saves money.
def leave(B):
    t = leave_now()
    cell = lambda i: (LOTS[i][0], R(LOTS[i][2]), R(LOTS[i][2] - LOTS[i][1]))
    sheet = K.table(["Purchased", "Worth today", "Gain", "Exit load", "Tax rate"], [(*cell(0), "Nothing", "12.5%"), (*cell(1), "Nothing", "12.5%"), (f"{cell(2)[0]} {K.ref(1)}", *cell(2)[1:], R(t["load"][2]), "20%"), (f"{cell(3)[0]} {K.ref(2)}", *cell(3)[1:], R(t["load"][3]), "20%")], num=(1, 2, 3, 4))
    led = K.ledger([("Exit load on the two young purchases", R(sum(t["load"])), ""), ("Tax on the two old ones, above ₹1,25,000", R(t["long"]), ""), ("Tax on the two young ones", R(t["short"]), ""), ("To leave completely today", R(t["all"]), "total")])
    x = F["loads"]
    q = x["equity"]
    usual = K.table(["Kind of fund", "Exit load"], [
        ("Equity, not tax-saving", f"Of {q['n']} funds, {q['year']} charge 1% for up to a year. {q['half'] + q['short']} stop sooner, most within three months. {q['nil']} charge nothing, and {q['two']} charge for two years"),
        ("Arbitrage", "Usually 0.25%, for 7 to 30 days"), ("Liquid", "At most ₹7 on a lakh, in the first six days only"), ("Overnight", "No load"), ("Credit risk", "Usually 1% for a year"), ("Other debt funds", f"{x['debt']['nil']} of {x['debt']['n']} have no load"),
        ("Tax-saving (ELSS)", "No load, but you cannot leave for three years"), ("Life cycle funds, new in 2026", "3% in the first year, 2% in the second, 1% in the third, by SEBI’s rule")], cls="lr-t2",
        note="From the documents fund houses filed with AMFI, December 2026. Some let a tenth of the units or more leave free.")
    return (K.opening("What does it cost to leave a fund?", "Two things: the exit load, if your units are still inside its period, and tax on the gain. Fewer than half of equity funds now charge 1% for a full year. Many stop after one to three months, and one in ten charges nothing. The oldest units go first.", "answer", "/learn/mutual-fund-exit-load/", meta=meta(4, "Tax year 2026-27."))
            + K.sheet("Flexi Cap Fund 1: one fund, four purchases", sheet, notes=("Ten months old. In February the load is gone and the rate drops from 20% to 12.5%.", "Two months old. Almost no gain, but the load is on the whole amount and not on the gain."), total=R(sum(x[2] for x in LOTS)), foot="A made-up holding on 25 December 2026, in a fund that charges 1% for a year.", heading="Look at the purchases, not the fund")
            + K.section(f'<div class="lr-two"><div>{led}</div><div><p>The same family can also leave in order. The first purchase goes now, for {R(t["first"])} of tax. The second goes in April, inside the new year’s ₹1,25,000. The last two follow as each completes twelve months.</p><p>If the values stayed as they are, the whole exit would cost {R(t["wait"])}. They will not stay as they are, so this is worth doing for a fund that is merely unneeded. For one that has gone wrong, pay and go.</p></div></div>', f"{R(t['all'])} today, or {R(t['wait'])} by October 2027", "Same fund, same money, different days.", "cost", "goes")
            + K.wide("What funds charge now", usual, "It is taken from the amount before it reaches you, so you may never see it named.")
            + K.section(K.qa([("I want ₹3 lakh, not all of it. Which units go?", "The oldest, always. You cannot choose. Here the March 2022 units cover it, so there is no load."), ("Does switching avoid it?", "No. A switch is a redemption and a new purchase, with the load and the tax. Some fund houses waive the load between their own funds; the tax stays."),
                              ("How do I find my own fund’s load?", "Open the scheme summary document on AMFI’s site, or the fund house’s own page, and read the line “Exit load”. Then check your transaction slip, because the load that applies is the one in force when you invested. Other websites are often out of date."), ("How do I find my dates?", "Your account statement lists every purchase. For a SIP, count twelve months from each instalment."), ("Is the tax taken out as well?", "Not for a resident. You are paid the amount after the load, and you pay the tax yourself, as advance tax or with your return. An NRI is paid after tax."), ("Is the load ever worth paying?", "Yes. 1% once is small beside money you need on Monday, or a fund you no longer trust.")]), "Before you press redeem")
            + wrong(["Loads change. Ours are from documents filed by December 2026. Read your own fund’s before you act.", "The slower way assumes the value stays the same. One poor month can cost more than the tax it saves."])
            + K.sources((ACT_SRC("sections 196 and 198"), ("Scheme summary documents, filed with AMFI", "https://www.amfiindia.com/", "to 26 December 2026"), ("SEBI, life cycle funds and their exit load", "https://www.sebi.gov.in/legal/circulars/feb-2026/categorization-and-rationalization-of-mutual-fund-schemes_99983.html", f"26 February 2026, {READ}")), REWRITTEN, "The load is taken off before the gain is worked out. Tax at 12.5% above ₹1,25,000 and 20%, with cess and no surcharge.")
            + K.nexts(("/calculators/redeem-or-wait/", "Redeem now, or wait", "Your purchase date, and what waiting saves."), ("/learn/capital-gains-tax-on-mutual-funds/", "How are mutual funds taxed?", "Debt funds and hybrids follow other rules."), ("/learn/when-to-sell-a-mutual-fund/", "Should you leave at all?", "Five questions, before the sum."))
            + B.trust_box("/income-tax/"))


# ================================================================ 12. a monthly income
# Opens it: someone retired or about to, or their child. Worry: running out. After a minute: the starting date matters more than the fund, a figure to begin
# with, and what to do in a bad year.
def monthly(B):
    I, d = F["income"], drawn()
    a, b = I["paths"]["2008-01"], I["paths"]["2009-03"]
    cr = lambda v: f"₹{v / 1e7:.2f} crore"
    pad = [None] * (len(a["path"]) - len(b["path"])) + b["path"]
    n, both = len(a["path"]) - 1, f'{cr(a["left"])} left, or {cr(b["left"])}'
    left = lambda v: W(v["left"]) if "left" in v else f"Gone, {MONTH(v['out'])}"
    fig = K.figure(K.lines([("from Jan 2008", [x / 1e7 for x in a["path"]], "main"), ("from Mar 2009", [x and x / 1e7 for x in pad], "quiet")], [(i, str(2008 + (i // 12))) for i in range(0, n, 48)] , lambda v: f"₹{v:.1f} cr" if v else "₹0", zero=True, at=[f"{date(2008 + i // 12, i % 12 + 1, 1):%B %Y}" for i in range(n + 1)]),
                   "₹1 crore, half in equity funds. ₹41,667 a month taken out, raised by 6% every year. What was left.", data=K.table(["Taken in the first year", "From January 2008", "From March 2009"], [(f"{float(k) * 100:.0f}% ({R(round(float(k) * 1e7 / 12))} a month)", *(left(v[s]) for s in ("2008-01", "2009-03"))) for k, v in I["table"].items()], num=(1, 2)))
    rate = K.table(["Taken a month", "From Jan 2008", "From Mar 2009"], [(R(round(float(k) * 1e7 / 12)), left(v["2008-01"]), left(v["2009-03"])) for k, v in I["table"].items()], num=(1, 2), fit=True, note="What was left of ₹1 crore in November 2026. The monthly sums are 4%, 5%, 6% and 7% a year, raised by 6% each year. Before tax.")
    pots = K.table(["", "Holds", "What fills it"], [("Ready money", "Two to three years of what you draw, in liquid and short-dated debt funds", "The second line, once a year"), ("Steady money", "Four or five years more, in good-quality debt funds", "Equity funds, after a good year only"), ("Growing money", "The rest, in equity funds", "Nothing. It is left alone in a bad year")], cls="lr-t3")
    led = K.ledger([("Paid to you in the first year, ₹60,000 a month", R(d["out"]), ""), ("Of that, your own money coming back", R(d["out"] - d["gain"]), "less"), ("Gain, taxed at your slab", R(d["gain"]), "total")], note=f"₹1 crore in a debt fund, taken to earn 7%. {W(d['left'])} is still there at the end of the year.")
    return (K.opening("How do savings become a monthly income?", "Keep two or three years of spending in steady funds, have a fixed sum paid from there each month, and refill it from equity after good years. How much you can take depends heavily on a date nobody chooses: the one you begin on.", "answer", "/learn/stp-and-swp/",
                      figure=fig, meta=meta(5, "Worked from the typical equity and liquid fund, after the fund’s expenses, before tax."))
            + K.statement(f"Fourteen months between them. The same funds, the same withdrawals. {K.hl(both)}.", "The first family put its money in at the end of December 2007, at the top. The second did so at the end of February 2009, at the bottom. Neither could have known.")
            + K.wide("So how much is safe to take?", rate, "At 4% both lasted, with plenty over. At 7% the unlucky family ran out in its nineteenth year.")
            + K.section('<div class="lr-cols">' + f"<p>Begin near 4% of the money in the first year. That is about ₹33,000 a month from each ₹1 crore. If you are past seventy, or have a pension, there is room for more.</p><p>All of it in equity is not the way to more income. Begun at the same top, at 5%, it had fallen to {W(I['all_equity']['low'])} by February 2009, fourteen months in, with the monthly sum still going out.</p><p>Nineteen years is all the record there is. Someone retiring at 60 should plan for thirty. {nav.link("/when/retiring/", "Our page for a couple about to retire")} works from ₹2 crore with four parts in ten in shares, and points the same way: ₹75,000 a month left a great deal over, ₹1 lakh did not.</p></div>", "Our reading of it", "Careful on purpose.")
            + K.wide("How it is set up", pots, "The monthly payment is called an SWP, a systematic withdrawal plan. Moving money between funds on a fixed day is an STP, a transfer plan.")
            + K.section(f'<div class="lr-two"><div>{led}</div><div><p>Each payment is a small redemption, and only the gain inside it is taxed. In the first year that is very little.</p><p>It does not stay so. The gain in each payment grows every year, and after ten years about half of it can be gain. Interest from a deposit is taxed in full from the first year. Over a long life the two come closer than the first year suggests.</p></div></div>', "The tax starts low and rises", "", "tax", "goes")
            + K.pair(("Once a year, look at", ["What you drew, against what is left. Above 6%, slow down.", "Whether ready money still covers two years.", "The mix. Bring it back to where you set it."]), ("After a year when shares fell", ["Skip that year’s 6% rise. You keep the saving for good, because every later rise is worked on the smaller sum.", "Do not refill from equity. That is what the ready money is for.", "Change nothing else. Look again in a year."]), "One hour a year")
            + wrong(["We used even rises of 6% a year. Hospital bills do not rise evenly.", "The liquid fund stands for all the steady money here. A better mix of debt funds would have left a little more.", "Tax is not in the drawing. For someone in the 30% slab it would leave less.", LIMITS])
            + K.sources((NAV_SRC, ACT_SRC("sections 76 and 198")), REWRITTEN, OURS + " Withdrawals come from both halves in proportion at the start of each month, and the halves are made equal again once a year. The liquid fund’s return for January 2008 is taken as 0.6%, because our record of liquid funds starts at the end of that month.")
            + K.nexts(("/calculators/monthly-income/", "How long will yours last?", "Your own sum, in good years and bad."), ("/learn/debt-funds-or-fixed-deposits/", "Where should three-year money sit?", "What to use for the ready money."), ("/when/retiring/", "You are retiring", "The papers, the tax and the first month.")))


# ================================================================ 13. three-year money
# Opens it: a deposit holder whose deposit matures. Worry: safety, and being told that funds are far better on tax. After a minute: the tax difference is small; the
# difference is certainty against reach; and which kinds have lost money.
def three(B):
    d, D = deposit(), F["debt"]
    names = (("liquid", "Liquid"), ("corporate-bond", "Corporate bond"), ("banking-psu", "Banking and PSU"), ("ultra-short-term", "Ultra short term"), ("short-term", "Short term"), ("credit-risk", "Credit risk"), ("gilt", "Gilt"), ("long-term", "Long term"))
    fig = bars([(t, D[k]["below"], "never" if not D[k]["below"] else pc(D[k]["below"], 1)) for k, t in names], 7, "How often a fund of each kind was worth less after twelve months than at the start. Every fund open today, every twelve months since January 2016.",
               data=K.table(["Kind of fund", "Worth less after a year", "Typical year", "Worst year of any fund"], [(t, pc(D[k]["below"], 1), pc(D[k]["mid"], 1), pc(D[k]["worst"], 1).replace("-", "−")) for k, t in names], num=(1, 2, 3)))
    led = K.ledger([("Put in", ("₹20,00,000", "₹20,00,000"), ""), ("Rate, the same for both", ("6.5% a year", "6.5% a year"), ""), ("Interest is added", ("Every quarter", "In the price, daily"), ""), ("Taxed", ("Every year", "Once, at the end"), ""), ("After tax, in the 30% slab", (R(d["fd"]), R(d["fund"])), "total")], head=("", "Fixed deposit", "Debt fund"))
    tb = K.table(["", "Fixed deposit", "Debt fund"], [("What you know on day one", "The rate and the last rupee", "What it holds. The return can only be guessed"), ("If the borrower fails", "Insured to ₹5 lakh a person at each bank, interest included", "The loss is shared by everyone in the fund"), ("If you need it early", "Usually a lower rate", "Usually the next few working days, at that day’s NAV"), ("Tax falls", "Every year, even if you have not been paid", "Only when you redeem"), ("Fits", "A date and an amount that cannot move", "A date that may move, or income you want taxed later")], cls="lr-t3")
    return (K.opening("Where should three-year money sit?", f"In a deposit if the date and the amount are fixed. In a good debt fund if either may change. After tax the two are almost level: at 6.5% on ₹20 lakh, they end three years within about {R(round(abs(d['fund'] - d['fd']), -2))} of each other.", "answer", "/learn/debt-funds-or-fixed-deposits/", meta=meta(4, "Tax year 2026-27, and eleven years of debt funds."))
            + K.section(f'<div class="lr-two"><div>{led}</div><div><p>You may be told that a fund saves a lot of tax. It did, for units purchased before April 2023. For new money the rate is your slab in both.</p><p>What is left is that the fund’s tax waits, and over three years a deposit makes that up: with interest added every quarter, 6.5% is really {d["real"] * 100:.2f}% a year. Waiting is worth more over ten years, or if your slab will be lower when you redeem, say after retiring.</p></div></div>', "The tax, worked out", "", "tax", "goes")
            + K.wide("Can a debt fund lose money?", fig, "Some kinds can. For this money, stay with the ones near the top.")
            + K.wide("What really differs", tb, "Certainty on one side, freedom to leave on the other.")
            + K.aside("What the names mean", "<p><b>Liquid, ultra short, short term</b> say how long the loans run. The longer they run, the more the price moves when interest rates change.</p><p><b>Corporate bond, banking and PSU</b> say who has borrowed: strong companies, banks, government-owned firms.</p><p><b>Credit risk</b> means weaker borrowers who pay more. <b>Gilt and long term</b> mean safe borrowers and very long loans, so the price swings. Neither is for money with a date in it.</p>", "Match the name to your date.")
            + K.sheet("₹20 lakh for a wedding in December 2029", K.table(["Part", "Where", "Why"], [("₹10,00,000", f"Two deposits, at two banks, ending October 2029 {K.ref(1)}", "The hall and the caterer cannot wait"), ("₹7,00,000", f"A corporate bond fund, moved to a liquid fund in early 2029 {K.ref(2)}", "The jewellery can be ordered in any month"), ("₹3,00,000", "A liquid fund", "Advances, whenever they are asked for")], cls="lr-t3"), notes=("₹5 lakh in each, so the insurance covers the money put in. Interest above that is not covered.", "The last year is the wrong time to carry even a small swing."), total="₹20,00,000", foot="A made-up family. We keep track of deposits on your page; they stay with your bank.", heading="Most families need a little of both")
            + wrong(["The two returns will not be equal. Some years deposits pay more, some years funds do.", "Debt funds that failed and were wound up are missing from our record, so the true risk is higher than the bars show, most of all in credit risk.", "Tax rules for debt funds have changed more than once since 2014. They may again."])
            + K.sources((ACT_SRC("section 76, for units from 1 April 2023"), ("Deposit insurance: ₹5 lakh for each depositor at each bank", "https://www.dicgc.org.in/faqs", READ), ("Month-end NAVs of debt funds, from AMFI", "https://www.amfiindia.com/", "January 2016 to November 2026")), FIRST, "Regular plans, growth option, funds open today, before the investor’s tax. Stretches overlap. The tax sum uses 31.2%, the 30% slab with cess.")
            + K.nexts(("/calculators/fd-or-debt-fund/", "Fixed deposit or debt fund?", "Your amount, your years and your slab."), ("/method/", "How we rate debt funds", "And what a sudden fall does to a rating."), ("/invest/bonds/", "Bonds", "If you know the exact month you need the money."))
            + B.trust_box("/income-tax/"))


# ================================================================ 14. money for a date
# Opens it: parents five to fifteen years from a college fee. Worry: it will not be there. After a minute: a monthly figure, and the reason to begin moving out three years before.
def dated(B):
    f = F["fee"]
    c, lo, hi = course(), course(rise=.06), course(rise=.10)
    l = lambda v: [x / 1e5 for x in v]
    fig = K.figure(K.lines([("moved out", l(f["move"]), "main"), ("stayed in", l(f["stay"]), "mark")], [(0, "2010"), (60, "2015"), (120, "2020")], lambda v: f"₹{v:.0f} lakh" if v else "₹0", zero=True, at=[f"{date(2010 + (i + 3) // 12, (i + 3) % 12 + 1, 1):%B %Y}" for i in range(len(f["move"]))]),
                   "Two families put ₹25,000 a month into equity funds from April 2010, for a fee due at the end of March 2020. In April 2017 one of them began moving to a liquid fund.")
    way = K.table(["Time left", "New instalments go to", "What moves", "In shares, about"], [("More than 3 years", "Equity funds", "Nothing", "All of it"), ("3 years", "A liquid or short-term fund", "The first of 36 equal steps", "All, falling"), ("2 years", "The same", "One step a month", "Two thirds"), ("1 year", "The same", "One step a month", "One third"), (("The month of the fee", "Stop", "Nothing left to move", "Nothing"), "tot")], cls="lr-t4")
    led = K.ledger([("The course today", "₹25,00,000", ""), ("In fifteen years, rising 8% a year", R(c["then"]), "sum"), ("Each month from now, at 11% a year", R(round(c["monthly"], -2)), "total")], note=f"If fees rise 6% a year it is {R(round(lo['monthly'], -2))} a month, and at 10%, {R(round(hi['monthly'], -2))}. Both the 11% and the rise are assumptions.")
    return (K.opening("Will the fee be there on the day?", f"Only if it leaves the market before the day comes. In March 2020 two families with the same instalments had {W(f['move'][-1])} and {W(f['stay'][-1])}. The first had begun moving its money out three years earlier.", "answer", "/learn/money-for-a-date/",
                      figure=fig, meta=meta(4, "Worked from the typical equity and liquid fund of each month."))
            + K.section(f'<div class="lr-two"><div>{led}</div><div><p>The monthly figure comes first, because time does more than the choice of fund. The same course begun five years later needs more than twice as much each month.</p><p>If the figure is too large today, begin with what you can and raise it when your salary rises. A tenth more each year makes a large difference.</p></div></div>', "How much a month?", "", "much", "goes")
            + K.wide("Then, the last three years", way, "In each step the money left in shares is divided by the months left. Give the instruction once. This is for money that has been growing for years. New money with a date under five years away should not start in shares.")
            + K.section(K.figures([(W(f["mean_stay"]), "average, staying in shares"), (W(f["mean_move"]), "average, moving out"), (W(f["low_stay"]), "worst, staying in shares"), (W(f["low_move"]), "worst, moving out")],
                                  f"The same ₹30 lakh of instalments, for {f['ends']} different fee dates from January 2018 to November 2026."), "What it costs to be sure", "Moving out gives up some of the average. It is the price of knowing the figure, and a fee is a figure you need to know.", "price")
            + K.pair(("If the date can move", ["A house, a car, a long holiday: you can wait out a bad year.", "Begin moving two years before, or keep a third in shares until the end.", "Decide now how long you would wait."]), ("If it cannot", ["A college, a visa, a wedding hall.", "Three years, every month, whatever the news says.", "Keep the first year’s fee in a liquid fund before the first form is filled in."]))
            + K.aside("In whose name?", "<p>Usually yours. A fund in a child’s name can be used only for the child, stops when the child turns 18 until the papers are changed, and until then its gains are added to a parent’s income anyway.</p><p>In your own name you can use the money for whichever child needs it first.</p>", "Parent’s or child’s.")
            + wrong(["March 2020 was an unkind month to choose, and we chose it on purpose. In most months the family that stayed in shares had more.", "Tax on the thirty-six moves is not counted. Spread over three or four tax years, much of the gain can pass inside each year’s ₹1,25,000.", "A fee abroad rises with the rupee as well. Seven or eight per cent a year may be too little for that."])
            + K.sources((NAV_SRC, ACT_SRC("section 99, income of a minor child")), FIRST, OURS + " The second family’s instalments also go to the liquid fund in the last three years. Before tax on each move.")
            + K.nexts(("/calculators/goal/", "How much a month for your date?", "Your own cost, year and rise in price."), ("/learn/debt-funds-or-fixed-deposits/", "Where should three-year money sit?", "Where each step goes."), ("/when/studying-abroad/", "A child is going abroad to study", "The rupee, the tax on sending it, and the dates.")))


# ================================================================ the list. (address, function, question, answer for the hub and llms.txt, group, title, description, first published)
OLD, NEW = "2026-11-06", UPDATED.isoformat()
GUIDES = (
    ("how-to-choose-a-mutual-fund", choose, "How do you choose a mutual fund?", "By the day you need the money. One year in equity has lost money one time in four; seven years, one in two hundred.", "in", "How to choose a mutual fund: start with the date", "The day you need the money decides the kind of fund. How often equity funds lost money over 1, 3, 5 and 7 years, and five things to check in a fund.", OLD),
    ("sip-vs-lump-sum", once, "All at once, or month by month?", f"Over about six months. At once was ahead {pc(F['parts']['6']['ahead'])} of the time, by little; the worst year took more than half.", "in", "SIP or lump sum: what 216 starting months show", "If the money is already in the bank, spread it over about six months. What that has cost on average since 2007, what it saved, and six dates to do it on.", OLD),
    ("debt-funds-or-fixed-deposits", three, "Where should three-year money sit?", f"A deposit if nothing can move, a good debt fund if it may. At the same rate, tax leaves them within about {R(round(abs(deposit()['fund'] - deposit()['fd']), -2))} on ₹20 lakh.", "in", "Debt fund or fixed deposit for three-year money", "After tax, ₹20 lakh ends three years almost level in both. How often each kind of debt fund has lost money over a year, and when a deposit fits better.", NEW),
    ("how-many-mutual-funds-should-i-own", many, "How many funds are enough?", f"Four to seven. {pc(F['overlap']['next']['5'])} of a sixth equity fund is companies you already own.", "hold", "How many mutual funds should you own?", "Four to seven for most families. Worked from the portfolios of equity funds in November 2026: what the next fund adds, which pairs repeat, how to cut down.", OLD),
    ("when-to-sell-a-mutual-fund", behind, "Your fund is behind. Wait, or redeem?", "Every one of the leading funds of ten years had a year in the lower half. Leave when the reason you chose it has gone.", "hold", "When to redeem a mutual fund that is behind", "The leading funds of the last ten years spent about four of them in the lower half of their kind. Five questions that tell a bad year from a real warning.", OLD),
    ("when-the-market-falls", fall, "What do you do when the market falls?", "Nothing, unless you need the money within three years. After the worst fall the typical fund was back in 2 years 10 months, the index in 6 years 3 months.", "hold", "What to do when the stock market falls", "Every fall of a fifth or more since 2006, how long the way back took, what monthly instalments did in 2008, and three questions to ask on the day.", NEW),
    ("mutual-fund-exit-load", leave, "What does it cost to leave a fund?", f"{R(leave_now()['all'])} on one ₹11.69 lakh holding today, or {R(leave_now()['wait'])} if it leaves in order.", "out", "Exit load on mutual funds, and the tax with it", "What 275 equity funds charge when you leave, and for how long, with the tax. One fund with four purchases, worked out line by line.", OLD),
    ("stp-and-swp", monthly, "How do savings become a monthly income?", "Begin near ₹33,000 a month from each ₹1 crore, with two or three years of spending kept out of shares.", "out", "SWP: a monthly income from mutual funds", "₹1 crore, ₹41,667 a month, begun at the top of 2007 and at the bottom of 2009: what was left. How much to take, how to set it up, and how it is taxed.", OLD),
    ("money-for-a-date", dated, "Will the fee be there on the day?", f"If it leaves shares over the last three years. In March 2020 that meant {W(F['fee']['move'][-1])} against {W(F['fee']['stay'][-1])}.", "out", "Saving for a college fee: when to leave the market", "Two families, the same SIP, a fee due in March 2020: ₹56 lakh and ₹40 lakh. How much to save each month, and how to move it out over the last three years.", NEW),
    ("pms-vs-mutual-funds", pms, "A PMS, or more mutual funds?", "A PMS, if it does something your funds do not. About three in four do, at least in part.", "large", "PMS or mutual funds: how different is a PMS?", f"Of {F['pms']['n']} PMS strategies, about three in four went at least partly their own way. What a manager may do that a fund may not, the tax, and eight questions.", OLD),
    ("capital-gains-tax-on-mutual-funds", tax, "How are mutual funds taxed?", "Equity: 20% within a year, then 12.5% above ₹1,25,000. Most debt funds: your slab.", "tax", "Tax on mutual funds, tax year 2026-27", "Every kind of fund in one table for tax year 2026-27: 20%, 12.5% or your slab. A SIP worked instalment by instalment, switches, losses and older units.", OLD),
    ("tax-free-gains-each-year", free_gain, "How do you use the ₹1,25,000 each year?", f"Redeem and put back each March. It is worth up to {R(round(FREE * LT * CESS))} a person a year.", "tax", "Tax harvesting: using the ₹1.25 lakh each year", "Take ₹1,25,000 of long-term equity gain each March and put the money back. What it saves over ten years, worked out, the four steps, and when not to.", NEW),
    ("elss-tax-saving-mutual-funds", elss, "Is a tax-saving fund worth it?", "In the new regime it saves nothing. In the old one, up to ₹46,800, if the limit is not already full.", "tax", "ELSS funds: do they still save tax in 2026-27?", "In the new regime an ELSS saves no tax. In the old one, up to ₹46,800. How large your deductions must be before the old regime wins, and the three-year lock.", OLD),
    ("nominee-or-heir", nominee, "Is a nominee an heir?", "No. A nominee receives, an heir owns. Since September 2026 a fund folio takes up to three names, not ten.", "family", "Nominee or legal heir: who owns the investments?", "A nominee receives the money; the will or the law decides who owns it. The 2026 SEBI rule of three nominees, what the Supreme Court said, and what to check.", NEW),
)
# under each question on the hub: the words most people use for it
COMMON = {"how-to-choose-a-mutual-fund": "Which mutual fund to invest in", "sip-vs-lump-sum": "SIP or lump sum", "debt-funds-or-fixed-deposits": "FD or debt fund", "how-many-mutual-funds-should-i-own": "Too many funds, overlap", "when-to-sell-a-mutual-fund": "When to exit a fund",
          "when-the-market-falls": "Market crash", "mutual-fund-exit-load": "Exit load", "stp-and-swp": "SWP and STP", "money-for-a-date": "Child’s education, a goal with a date", "pms-vs-mutual-funds": "PMS or mutual funds", "capital-gains-tax-on-mutual-funds": "LTCG and STCG on mutual funds",
          "tax-free-gains-each-year": "Tax harvesting", "elss-tax-saving-mutual-funds": "ELSS, 80C", "nominee-or-heir": "Nominee and legal heir"}
GROUPS = (("in", "Putting money in"), ("hold", "Looking after what you hold"), ("out", "Taking it out"), ("large", "A larger sum"), ("tax", "The tax"), ("family", "The family’s papers"))

CLOSING = (
    ("/learn/how-to-choose-a-mutual-fund/", "What is the money for, and when?", "Tell us those two things and the amount. We write back with the kind of fund, and why.", "Tell us the date", "Hello Aeterna, I have ₹____ to invest. I will need it in ____.", None),
    ("/learn/sip-vs-lump-sum/", "Is the money already in the bank?", "Tell us how much and where it came from. We send back the six dates.", "Tell us the sum", "Hello Aeterna, ₹____ is in my bank account and I do not want to put it in on the wrong day.", None),
    ("/learn/debt-funds-or-fixed-deposits/", "Is a deposit about to mature?", "Send the date and the amount, and what the money is for. We tell you if leaving it there is the better answer.", "Send the date", "Hello Aeterna, a deposit of ₹____ matures on ____. The money is for ____.", None),
    ("/learn/how-many-mutual-funds-should-i-own/", "How many do you have?", "Send your statement. We mark the ones that repeat each other, and what it would cost to let them go.", "Send your list", "Hello Aeterna, I have ____ mutual funds and I think some of them are the same.", None),
    ("/learn/when-to-sell-a-mutual-fund/", "Which fund is worrying you?", "Send its name and when you invested. We answer the five questions for it.", "Name the fund", "Hello Aeterna, my fund ____ has been behind for ____. Should I wait?", None),
    ("/learn/when-the-market-falls/", "Would you rather talk about it?", "Call or write, on the bad day too. Especially on the bad day.", "Write to us", "Hello Aeterna, the market has fallen and I would like to talk before I do anything.", None),
    ("/learn/mutual-fund-exit-load/", "Do you have a fund to leave?", "Send the statement. We list each purchase with its load, its tax and the day it becomes free.", "Send the statement", "Hello Aeterna, I want to leave ____. What will it cost, and does waiting help?", None),
    ("/learn/stp-and-swp/", "How much do you spend in a month?", "Send that and what you have. We work out how it would have gone from a bad starting year.", "Send two figures", "Hello Aeterna, we need ₹____ a month and have about ₹____.", None),
    ("/learn/money-for-a-date/", "What is the date?", "Tell us the year, today’s cost and what you have put aside. We write out the monthly sum and the way out.", "Tell us the year", "Hello Aeterna, we need about ₹____ for ____ in the year ____.", None),
    ("/learn/pms-vs-mutual-funds/", "Has a manager given you a presentation?", "Send it. We tell you which mutual fund it most resembles, if any.", "Send it to us", "Hello Aeterna, I have been offered a PMS called ____. How different is it from what I hold?", None),
    ("/learn/capital-gains-tax-on-mutual-funds/", "Are you about to redeem something?", "Ask before you press the button. After it, the date is fixed.", "Ask first", "Hello Aeterna, I am about to redeem ₹____ from ____. What will the tax be?", None),
    ("/learn/tax-free-gains-each-year/", "Would you like it done by 19 March?", "Send your statement in February. We work out which units, and how many.", "Ask us in time", "Hello Aeterna, please work out how I can use my ₹1,25,000 this year.", None),
    ("/learn/elss-tax-saving-mutual-funds/", "Not sure which regime you are in?", "Send your payslip with the name and numbers covered. We tell you how much room is left, if any.", "Ask us", "Hello Aeterna, do I still need a tax-saving fund this year?", None),
    ("/learn/nominee-or-heir/", "Shall we go through the names with you?", "Send your fund statement. We list the nominee on every folio and help you change the wrong ones.", "Check the names", "Hello Aeterna, I would like to check the nominees on our investments.", None),
)


# ================================================================ the front page
# Opens it: a referred family looking us over, or someone back for one answer. After a minute: they have the answer without opening the page, and know we do our own work.
def hub(B, urls):
    d = F["decade"]
    big = K.bars([(f"{y} of the 10 years", c, f"{c} fund{'s' if c != 1 else ''}") for y, c in ((int(k), v) for k, v in d["years"].items()) if c], [int(k) for k, v in d["years"].items() if v].index(d["mid"]))
    body = (K.opening("What people ask us, and what we found.", "The answer comes with each question. Open one if you want to see how we got there.", "question", "/learn/")
            + K.section(K.answers([(t, [(f"/learn/{g[0]}/", f"{g[2]}<small>{COMMON[g[0]]}</small>", g[3]) for g in GUIDES if g[4] == k]) for k, t in GROUPS]), "", "", "questions", "contents")
            + K.wide("Good funds spend years looking ordinary", K.figure(big, f"The {d['funds']} equity funds that finished highest over ten years, by how many of those years each spent in the lower half of its kind."), f"One finding from our own record. {nav.link('/learn/when-to-sell-a-mutual-fund/', 'What it means for a fund you are cross with')}.")
            + K.aside("How we work these out", f"<p>Our figures come from {N_FUNDS} equity funds month by month since 2006, the portfolios fund houses publish, and the reports of portfolio managers. Tax is read from the Income-tax Act, 2025. Each page says what its figures rest on and where they could mislead you.</p><p>{nav.link('/editorial-policy/', 'Sources, checks and corrections')}</p>", "Written and checked by our team in New Delhi.")
            + K.nexts(("/calculators/", "Rather work it out?", "Monthly sums, a date, an income, the tax on a gain."), ("/method/", "How we rate funds", "The rules, and how well they have done."), ("/when/", "Something has happened", "If you came because of an event and not a question.")))
    K.put(B, urls, "/learn/", "Know-how: plain answers on funds, tax and family money", "Fourteen questions families ask, each with its answer beside it: how many funds, when to leave one, SIP or lump sum, PMS, tax, monthly income and nominees.", body, "0.8")


def build(B, urls):
    for sl, fn, q, _, _, title, desc, first in GUIDES:
        path = f"/learn/{sl}/"
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": q, "description": desc, "datePublished": first, "dateModified": UPDATED.isoformat(), "inLanguage": "en-IN", "author": {"@id": B.SITE + "/#org"},
              "publisher": {"@id": B.SITE + "/#org"}, "image": B.SITE + "/og.png", "mainEntityOfPage": B.SITE + path}
        K.put(B, urls, path, title, desc, fn(B), "0.8", (ld,))
    hub(B, urls)
