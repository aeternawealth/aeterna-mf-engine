"""The tax pages: /income-tax/ and everything under it but the two calculators. Facts and their dates: site/tax_facts.py. Law: the
Income-tax Act, 2025, with the 1961 number beside the new one, because that is what people search for. Every worked figure comes
from the engine behind the calculators or a line of arithmetic here, and is worked again in tests/test_tax_pages.py."""
import json
import shutil
from datetime import date
from functools import lru_cache
from pathlib import Path

import kit as K
import nav
import tax_facts as T
import tax_rules as RU
from sections.when import engine, tax

B = None
ROOT = Path(__file__).resolve().parents[2]
R, L = K.inr, nav.link
HOME = "/income-tax/"
CG, PR, SL, ID, DR, GI, NR, DE, CALC, ADV = (HOME + x + "/" for x in ("capital-gains", "property", "slabs-fy-2026-27", "interest-dividends-tds", "dates-and-returns", "gifts-and-inheritance", "nri", "deductions", "calculator", "advance-tax-calculator"))

CLOSING = (
    (HOME, "Is there a date on your mind?", "Tell us what is due, or what you plan to redeem. We tell you what can be done before then.", "Tell us the date",
     "Hello Aeterna, we have a tax question. What is due is ____, and the date is ____.", None),
    (CG, "Before you redeem, shall we try it both ways?", "Send the statement. We work out the tax lot by lot, on this side of 31 March and the other.", "Try it both ways",
     "Hello Aeterna, we may redeem ____. Can you work out the tax this year and next?", None),
    (PR, "What did it cost, and in which year?", "Those two and the price are enough. We send back both sums, and what a house or bonds would change.", "Send the three figures",
     "Hello Aeterna, a property was purchased in ____ for ₹____, and the price now is ₹____.", None),
    (SL, "Your salary has slabs. Your investments have dates.", "Tell us what you hold beside the salary. That is where a family can still change the tax.", "Tell us what you hold",
     "Hello Aeterna, our income is about ₹____ a year. Besides that we hold:", None),
    (ID, "Is most of it in deposits?", "Tell us how much, in whose name, and when it is needed. We show you what is left after tax, there and elsewhere.", "Tell us about the deposits",
     "Hello Aeterna, we have about ₹____ in deposits, in the name of ____. What is left after tax?", None),
    (DR, "Have you missed one?", "Say which year, and what was left out. We work out the gains, and tell you what whoever files your return will need.", "Tell us which year",
     "Hello Aeterna, we have missed a tax date. The year is ____, and what was left out is ____.", None),
    (DE, "Which regime are you in?", "Tell us your salary and what you put away each year. We tell you whether any of this still counts for you.", "Tell us the two figures",
     "Hello Aeterna, our salary is about ₹____ a year, and we put away ₹____. Which regime is lower?", None),
    (GI, "Before you give it, or divide it, shall we look?", "Tell us who is giving, who receives, and what it is. We tell you whose tax it becomes.", "Tell us who and what",
     "Hello Aeterna, ____ is passing to ____ in our family. Whose tax does it become?", None),
    (NR, "Living abroad? Tell us which country.", "We will tell you whether we can help.", "Tell us which country",
     "Hello Aeterna, we live in ____, and in India we have:", None),
)


def day(d):
    return f"{d.day} {d:%B %Y}"


def sources(*items, method="", changed=()):
    """items: "act: sections 196 to 198" or a key of tax_facts.SRC"""
    out = []
    for i in items:
        k, _, more = i.partition(": ")
        n, u = T.SRC[k]
        out.append((n + (f": {more}" if more else ""), u, ("a copy, " if "taxguru" in u else "") + T.READ))
    foot = f"<p>General information for tax year {T.YEAR}, checked on {T.CHECKED}. Your own case may differ, so ask before you act.</p>"
    return K.sources(out, changed, (f"<p>{method}</p>" if method else "") + foot)


def put(urls, path, title, desc, body, pr="0.8"):
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc, "mainEntityOfPage": B.SITE + path, "dateModified": date.fromisoformat("2026-12-25").isoformat(),
          "author": {"@id": B.SITE + "/#org"}, "publisher": {"@id": B.SITE + "/#org"}, "inLanguage": "en-IN"}
    K.put(B, urls, path, title, desc, body, pr, (ld,))


# each deduction is found in the search box by its number and by the words people use for it
FIND = {"section-80c": "epf ppf elss lic life insurance tuition fees principal sukanya nsc tax saver investment proof section 123", "section-80ccd-1b": "80ccd nps own 50000 pension national pension system", "section-80ccd-2": "80ccd nps employer corporate pension 14%",
        "section-80d": "mediclaim health insurance premium parents senior citizen checkup", "section-80ddb": "cancer dialysis illness treatment medical", "section-80u": "disability disabled divyang", "section-80dd": "disabled dependent child parent disability",
        "section-80e": "education loan student loan interest", "section-80g": "donation charity ngo pm cares receipt 10be", "hra-exemption": "hra house rent allowance rent receipt landlord pan metro 50%", "section-80gg": "rent without hra self employed form 10ba",
        "section-24b-home-loan-interest": "24 24b home loan housing loan interest emi 80ee 80eea let out", "section-80tta": "80tta savings account bank interest 10000", "section-80ttb": "80ttb senior citizen fd interest 50000",
        "standard-deduction": "form 16 salary pension 75000 50000", "section-87a-rebate": "87a rebate 12 lakh 12.75 zero tax"}
for _d in RU.RULES:
    if DE + _d["slug"] + "/" not in nav.PAGES:
        nav._p(DE + _d["slug"] + "/", _d["name"] + ("" if _d["slug"] in ("standard-deduction", "section-87a-rebate") else ", the deduction"), _d["h1"], _d["old"].lower().replace("(", " ").replace(")", " ") + " deduction " + FIND[_d["slug"]])


# ================================================================ the front page
# Who opens it: somebody with a tax worry and no idea how urgent it is. After a minute they know the next date, and which page is
# about their family. The drawing says why the page exists: the same rupee owes very different tax.
def dates_ahead(n):
    """the next date in the left four columns, the ones after it at the right, a line each"""
    (d, t, words), *rest = T.ahead(n)
    li = "".join(f"<li><b>{day(x)}</b><span><strong>{a}.</strong> {w}</span></li>" for x, a, w in rest)
    return (f'<div class="tx-next"><div class="nx"><p>Next</p><b>{d.day}<small>{d:%B %Y}</small></b><h2>{t}</h2><p>{words}</p></div><div><p>After that</p><ol>{li}</ol>'
            f'<p>{L(DR, "Every date, and what being late costs")}</p></div></div>')


# the words people type for a section, beside its number and its name in tax_facts.SECTIONS
ALSO = {"10(13A)": "hra rent allowance", "16": "salary pension", "17": "perquisites perks car esop", "24": "24b emi housing loan interest", "45": "capital gains", "46A": "buyback", "48": "indexation capital gains", "49": "inherited gift cost", "50AA": "debt mutual fund mld",
        "50C": "stamp duty circle rate", "54": "property flat reinvest", "54EC": "capital gain bonds rec nhai", "54F": "shares to house reinvest", "55": "grandfathering", "56(2)(x)": "gift marriage relatives", "57": "family pension", "60 to 64": "clubbing wife minor child", "70": "set off", "71": "set off",
        "74": "carry forward", "80C": "epf lic tuition fees home loan principal sukanya nsc tax saver", "80CCD(1B)": "nps pension 50000", "80CCD(2)": "nps employer pension", "80D": "mediclaim health insurance parents premium", "80DD": "disabled dependent", "80DDB": "cancer dialysis illness", "80E": "student loan",
        "80EE": "housing loan", "80EEA": "affordable housing loan", "80EEB": "electric car ev", "80G": "donation charity pm cares", "80GG": "rent no hra", "80TTA": "savings account bank interest", "80TTB": "senior citizen fd interest", "80U": "disability", "87A": "rebate 12 lakh", "90": "dtaa", "111A": "stcg shares",
        "112": "ltcg property gold", "112A": "ltcg shares equity mutual fund", "115BAC": "new regime slab", "115BBH": "bitcoin vda", "139": "itr filing return belated revised", "139(8A)": "itr-u updated", "148": "notice reassessment", "148A": "notice", "143": "intimation scrutiny notice", "142(1)": "notice", "154": "rectification",
        "156": "notice demand", "192": "form 16 salary tds", "194A": "fd bank interest tds", "194": "dividend tds", "194-IA": "property tds 1% flat", "194-IB": "rent tds", "195": "nri tds", "197": "nri lower deduction form 13", "197A": "15g 15h", "206C": "tcs lrs foreign remittance abroad", "208": "advance tax", "211": "advance tax due dates",
        "234F": "late fee itr", "285BB": "ais 26as"}


def hub(urls):
    d0, what = nav.next_dates(1)[0]
    c = T.CESS
    ways = [("Interest on a deposit, rent or a bonus", 1e5 * .30 * c), ("Gain on a debt fund purchased after March 2023", 1e5 * .30 * c), ("Gain on shares or equity funds held for a year or less", 1e5 * T.EQ_SHORT * c),
            ("Gain on a flat, land or gold held for more than two years", 1e5 * T.LONG * c), ("Gain on shares or equity funds held for more than a year", 1e5 * T.LONG * c),
            (f"The same gain, inside the year’s first {R(T.EXEMPT)}", 0), ("Interest on a PPF account", 0), ("Money left in a will, or given by a parent", 0)]
    groups = [
        ("Something is changing hands", [
            (CG, "We are redeeming shares, funds, gold or bonds<small>Capital gains tax: LTCG, STCG, 112A</small>", "12.5%, 20% or your slab, by how long you held it"),
            (PR, "A flat or a plot is being sold<small>Property sale tax: 54, 54EC, 54F, indexation</small>", "12.5%, or 20% after inflation. You pay the lower"),
            (GI, "Family is giving us money, or has left it to us<small>Gift and inheritance tax</small>", "Nothing on receiving it. The later gain is taxed")]),
        ("Money that comes every year", [
            (SL, "What do we pay on our income?<small>Income tax slabs, 87A rebate</small>", "Nothing up to ₹12 lakh, for a resident"),
            (ID, "The bank has already deducted tax<small>TDS on FD interest and dividends, 15G, 15H</small>", "10%, which is seldom all of it"),
            (DE, "What can we deduct?<small>80C, 80D, HRA, NPS, home loan</small>", "Three things in the new regime, sixteen in the old"),
            (NR, "We live abroad, or are moving back<small>NRI tax, TDS refund</small>", "Too much is often deducted. A return brings it back")]),
        ("Work it out", [
            (CALC, "Old regime or new?<small>Income tax calculator</small>", "Both, side by side"),
            (ADV, "How much advance tax, and by when?<small>Advance tax calculator</small>", "Four dates, and the interest if one is missed"),
            ("/calculators/capital-gains-tax/", "What is the tax on this gain?<small>Capital gains calculator</small>", "By what it is, and when you purchased it"),
            ("/calculators/property-sale/", "What is the tax when a property is sold?<small>Property sale tax calculator</small>", "Both ways, and what a house or bonds would save"),
            (DR, "We have missed a date<small>ITR filing, belated and updated returns, 234F</small>", "What it costs, and what can still be filed")])]
    new = K.table(["", "Until March 2026", "Now"], [
        ("Gold bonds purchased on the exchange", "Nothing to pay at maturity", "The gain is taxed. Only those who subscribed at issue, and hold to maturity, still pay nothing"),
        ("Shares a company takes back", "The whole sum taxed as a dividend", "Taxed as a gain, after your cost"),
        ("Interest on money borrowed to invest", "Came off dividends, up to 20% of them", "Does not come off"),
        ("Return for a small business, no audit", "31 July", "31 August"),
        ("Correcting a return already filed", "To 31 December", "To 31 March, with a fee after December"),
        ("Tax collected on money sent abroad for study or treatment", "5% above ₹10 lakh a year", "2% above ₹10 lakh a year"),
        ("Tax collected on a tour abroad", "5% up to ₹10 lakh, 20% above", "2%, from the first rupee"),
        ("Purchasing property from somebody abroad", "The purchaser needed a tax deduction number", "A PAN is enough for a resident family, from 1 October 2026"),
        ("House rent allowance at half of basic pay", "Four cities", "Eight: Bengaluru, Hyderabad, Pune and Ahmedabad were added")], cls="tx-new")
    tb = K.table(["1961 Act", "2025 Act", "What it is"], [(a, b, L(u, t) if u else t) for a, b, t, u in T.SECTIONS], fit=True, cls="tx-old")
    find = ('<div class="tx-find" data-old data-also="' + K.esc(json.dumps(ALSO)) + '"><label for="old">Type the number, or a word</label><input id="old" type="search" autocomplete="off" placeholder="80C, HRA, rent, NPS"><div aria-live="polite" data-hit>'
            f'<p><b>80C</b> is now <b>section 123</b>. {L(DE + "section-80c/", "PF, PPF, ELSS, insurance")}</p></div>' + K.more(f"All {len(T.SECTIONS)} numbers", tb) + "</div>")
    body = (
        K.opening("Tax is mostly a matter of dates.", f"The next one is {day(d0)}, {'the last day to claim a refund if you have not filed' if refund_day(d0) else what}. These pages are for tax year {T.YEAR}, the first under the Income-tax Act, 2025.", "question", HOME,
                  figure=dates_ahead(6))
        + K.section(K.answers(groups), "What is happening in your family?", "The short answer comes with each. The page has the rest.", "families", "contents")
        + K.section(K.bars([(n, v, R(v)) for n, v in ways], 0), "₹1 lakh can owe ₹31,200, or nothing", "The same ₹1 lakh, received eight ways by someone in the 30% slab. With the 4% cess, before any surcharge.", "same", cls="tx-bars")
        + K.wide("What changed this year", new, "The first year of the Income-tax Act, 2025. Most rates stayed where they were. These did not.", "changed")
        + K.aside("The section you know has a new number", find, "Notices for years up to 2025-26 still carry the old ones.", "numbers")
        + sources("act", "fa", "memo", "rule279", "portal", method="The next date is worked out each time the site is built. The department sometimes extends one; we change it here when it does.")
        + K.nexts((CALC, "Income tax calculator", "Your year in both regimes, line by line."), ("/learn/capital-gains-tax-on-mutual-funds/", nav.name("/learn/capital-gains-tax-on-mutual-funds/"), "The one-year line, and what a SIP does to it."),
                  (DR, "Every date, and what delay costs", "Late, corrected and updated returns.")))
    put(urls, HOME, f"Income tax {T.YEAR}: next date, rates, what changed", f"The next tax date, what ₹1 lakh owes when it is interest, a gain or a gift, what changed on 1 April 2026, and the new number of every old section, for tax year {T.YEAR}.", body, "0.9")


# ================================================================ capital gains
# Who opens it: somebody about to redeem, or who already has. The worry: a figure they cannot check, and a mistake they could have
# avoided. After a minute they have the rate for what they hold, and know that the week and the order can change the tax.
@lru_cache
def gains():
    """tax on worked gains, with cess and no surcharge: {name: rupees}"""
    c, x = T.CESS, T.EXEMPT
    eq = lambda g: round(max(0, g - x) * T.LONG * c)
    g = dict(eq_short=round(300000 * T.EQ_SHORT * c), eq_long=eq(300000), one_march=eq(600000), two_marches=2 * eq(300000), debt_old=round(300000 * T.LONG * c), debt_new=round(300000 * .3 * c),
             sgb=round(100 * (14000 - 4800) * T.LONG * c), gold_short=round(500000 * .3 * c), gold_long=round(500000 * T.LONG * c),
             loss_first=eq(400000 - 100000), loss_last=round(100000 * T.EQ_SHORT * c) + eq(400000 - 200000), on_time=eq(800000 - 500000), too_late=eq(800000), buyback=eq(300000), coins=round(200000 * .3 * c))
    g["rebate_lost"], g["alone"] = tax(salary=1100000, ltcg112A=300000), tax(ltcg112A=400000 + x)
    return g


def capital(urls):
    g = gains()
    S = "At your slab"
    rates = K.table(["What you hold", "Held longer than", "Up to then", "After that", "Section (1961 Act)"], [
        (("Listed shares, equity and arbitrage funds, listed REITs and InvITs", "12 months", "20%", f"<b>12.5%</b> above {R(T.EXEMPT)} a year", "196, 198 (111A, 112A)"), "me"),
        ("Gold ETFs, listed bonds", "12 months", S, "12.5%", "197 (112)"),
        ("Gold, jewellery and gold funds. Unlisted and foreign shares. Hybrid funds that are neither equity nor debt", "24 months", S, "12.5%", "197 (112)"),
        ("A flat, a house, land", "24 months", S, f"12.5%, or 20% after inflation if that is lower. {L(PR, 'Which applies')}", "197 (112)"),
        ("Debt funds purchased before April 2023", "24 months", S, "12.5%", "197 (112)"),
        ("Debt funds purchased since, unlisted bonds, market-linked debentures", "No time is long&nbsp;enough", S, S, "76 (50AA)"),
        ("Crypto", "Time does not count", "30%", "30%, and no loss comes off", "194 (115BBH)"),
        ("A PMS", "As if you held each share yourself", "The same", "The same", "")], cls="tx-rates",
        note="Before the 4% cess and any surcharge. Equity funds are those with at least 65% in listed Indian shares, and debt funds those with more than 65% in debt and money market paper. If you were given the investment or inherited it, the earlier owner’s time counts as yours. Gold bonds are free of tax only for the first subscriber, at maturity: since April 2026 an early redemption with the RBI is taxed.")
    both = [("₹3 lakh, on an equity fund", "Redeemed at 11 months", g["eq_short"], "Redeemed at 13 months", g["eq_long"]),
            ("₹6 lakh, on an equity fund held for years", "All of it in March", g["one_march"], "Half in March, half in April", g["two_marches"]),
            ("₹5 lakh, on gold", "Held for 23 months", g["gold_short"], "Held for 25 months", g["gold_long"]),
            ("₹3 lakh, on a debt fund redeemed this year", "Purchased in June 2023", g["debt_new"], "Purchased in June 2022", g["debt_old"]),
            ("₹9.2 lakh, on 100 grams of gold bonds, at maturity", "Purchased on the exchange", g["sgb"], "Subscribed at issue", 0)]
    two = K.table(["The gain", "One way", "Tax", "The other way", "Tax"], [(a, b, R(x), c, f"<b>{R(y)}</b>") for a, b, x, c, y in both], num=(2, 4), cls="tx-both", note="For someone in the 30% slab, with cess, no surcharge and no other gains in the year.")
    order = K.ledger([("Short gain", ("₹1,00,000", "₹1,00,000"), ""), ("Long gain", ("₹4,00,000", "₹4,00,000"), ""), ("₹2,00,000 loss used on", ("long gain", "short gain first"), ""),
                      ("Tax", (R(g["loss_last"]), R(g["loss_first"])), "total")], head=("", "One way", "The other"))
    late = K.bars([("Return filed by 31 July", g["on_time"], R(g["on_time"])), ("Return filed in August", g["too_late"], R(g["too_late"]))], 1)
    ask = [("Does the ₹12 lakh rebate cover a gain?", f"<p>No, and a gain can cost you the rebate. On a salary of ₹11 lakh there is no tax. Add a long-term equity gain of ₹3 lakh and the total passes ₹12 lakh: as the Act is worded, the year’s tax is {R(g['rebate_lost'])}, not {R(g['eq_long'])}. For 2025-26 the department’s own return form left such gains out of the ₹12 lakh, so check before you pay.</p>"),
           ("My mother has no other income. Does she pay?", f"Perhaps not. A resident can use the unused part of the ₹4 lakh exemption against gains. With the {R(T.EXEMPT)} added, a long-term equity gain of ₹5,25,000 is free of tax for her in the new regime. Someone who lives abroad cannot do this."),
           ("I trade in futures and options, or within the day.", "That is business income, not a capital gain. It is taxed at your slab, after costs such as brokerage. A loss on futures and options can be set against other income of the year except salary, and carried forward for eight years. A loss on shares purchased and sold on the same day goes only against the same kind of profit, for four years. It needs the return for business income, ITR-3."),
           ("We have held these shares since before 2018.", "For equity shares and funds, the rise up to 31 January 2018 is not taxed. Your cost is what you paid, or the price on that day if it was higher, up to what you now receive."),
           ("The company took back our shares.", f"Since April 2026 that is a gain again. On ₹5 lakh received for listed shares that cost ₹2 lakh, held for three years, the tax is {R(g['buyback'])}. Promoters pay more, and in an unlisted company that includes anyone with over 10%."),
           ("What comes off the gain?", "Brokerage and the costs of the transfer. Securities transaction tax does not. Nor do 80C and the other deductions reduce a gain taxed at 12.5% or 20%."),
           ("One coin is up, another is down.", f"Each stands alone. A gain of ₹2 lakh on one and a loss of ₹1.5 lakh on another leaves tax on the whole ₹2 lakh: {R(g['coins'])}.")]
    body = (
        K.opening("How much of a gain goes in tax?", "Nothing, 12.5%, 20%, or your slab rate. What you held and for how long decides it, and so, sometimes, does the week you choose.", "answer", CG,
                  actions=K.say("Hello Aeterna, we may redeem ____. What would the tax be?", "Ask before you redeem"), meta=f"Tax year {T.YEAR}. Rates checked {T.CHECKED}.")
        + K.wide("Find what you hold", rates, "Four rates cover all of it. The line in yellow is the one most families use.", "rates")
        + K.wide("The same gain, two bills", two, "Nothing here is a trick. The law draws lines by date, and a family can stand on either side of most of them.", "both")
        + K.pair((f"The first {R(T.EXEMPT)}", ["Free of tax each year, for each person, on shares, equity funds, REITs and InvITs held for more than a year.", "One amount for all of them together. It is not one for each fund.", "What you do not use by 31 March is gone. It does not carry over.", "It does not apply to gold, property, bonds, or foreign and unlisted shares."]),
                 ("Losses", ["A loss on something held briefly comes off any gain.", "A loss on something held long comes off long-term gains only.", "Neither comes off salary, rent or business income.", "What is left waits for eight years, if the return was on time."]), "What brings the figure down", id="less")
        + K.section(f'<div class="tx-two"><div>{order}</div><div><p>Two gains on shares and a loss, all in one year. A short-term loss may be set against either gain. Set against the one taxed at 20% first, it saves {R(g['loss_last'] - g['loss_first'])} more, because the long gain already has {R(T.EXEMPT)} free.</p></div></div>', "The order is worth money", "The same three figures, used in a different order.")
        + K.consequence("A loss you report late is lost.", "A long-term loss of ₹5 lakh this year, and a gain of ₹8 lakh the next. The tax on that gain:", late, "Income-tax Act, 2025, sections 111 and 121 (74 and 80 of the 1961 Act). Both gains on equity funds held for more than a year. 31 July is the date for a family with no business income.", "late")
        + K.section(K.qa(ask), "Cases that surprise people")
        + sources("act: sections 2(101), 67 to 76, 90, 108 to 111, 194 to 198", "fa: gold bonds and shares a company takes back", method="Each tax figure is the rate on the gain, after the ₹1,25,000 where it applies, with 4% cess. The two that depend on other income come from the engine behind our calculators.")
        + K.nexts(("/calculators/capital-gains-tax/", nav.name("/calculators/capital-gains-tax/"), "Your dates and amounts."), ("/learn/capital-gains-tax-on-mutual-funds/", nav.name("/learn/capital-gains-tax-on-mutual-funds/"), "What a SIP does to the one-year line."),
                  (PR, "A flat or a plot", "Two ways to work it out, and three ways to pay less.")))
    put(urls, CG, f"Capital gains tax {T.YEAR}: the rate for every investment", f"Shares, funds, gold, bonds, property and crypto in one table: how long to hold, the rate, the {R(T.EXEMPT)} a year, losses, and the same gain taxed two ways.", body, "0.9")


# ================================================================ property
# Who opens it: an owner with an offer in hand, or a son or daughter doing the sum for a parent. The worry: paying lakhs more than
# they must. After a minute they know which of the two rates is theirs, and what each of the three reliefs asks. The story of one
# flat, date by date, is /when/property-sold/; this page is the rule.
def times(year):
    """price divided by cost at which 12.5% of the plain gain equals 20% of the indexed one"""
    return (T.INDEXED * T.CII[T.NOW] / T.CII[year] - T.LONG) / (T.INDEXED - T.LONG)


def two_rates(price, cost, year):
    """(tax at 12.5%, tax at 20% after indexing), with cess"""
    return round((price - cost) * T.LONG * T.CESS), round((price - cost * T.CII[T.NOW] / T.CII[year]) * T.INDEXED * T.CESS)


def fy(y):
    return f"{y}-{(y + 1) % 100:02d}"


def prop(urls):
    a, b = two_rates(6000000, 2000000, 2010)
    idx = round(2000000 * T.CII[T.NOW] / T.CII[2010])
    pick = (2001, 2005, 2010, 2015, 2018, 2020, 2022, 2023)
    line = K.figure(K.bars([(f"Purchased in {fy(y)}", times(y), f"{times(y):.1f} times") for y in pick], 2),
                    "Take today’s price and divide it by what you paid. If the answer is more than the figure here, 12.5% is the lower tax. If it is less, 20% after inflation is.",
                    data=K.table(["Purchased in", "Price index", "20% is lower if the price is less than", "On ₹10 lakh paid"], [(fy(y), T.CII[y], f"{times(y):.2f} times the cost", K.words(round(times(y) * 1e6, -4))) for y in range(2001, 2025)], num=(1, 2, 3), fit=True,
                                 note=f"The index for {fy(T.NOW)} is {T.CII[T.NOW]}. For property from before April 2001, begin with 2001-02 and its value on 1 April 2001. The last line covers purchases up to 22 July 2024."))
    led = K.ledger([("Price", ("₹60,00,000", "₹60,00,000"), ""), ("What it cost in 2010-11", ("₹20,00,000", "₹20,00,000"), "less"), ("Added for inflation, 384 over 167", ("₹0", R(idx - 2000000)), "less"),
                    ("Gain", ("₹40,00,000", R(6000000 - idx)), "sum"), ("Tax, with cess", (R(a), R(b)), "total")], head=("", "12.5%", "20%"))
    cess = T.LONG * T.CESS
    ways = K.table(["", "House for a house", "House for anything else", "Bonds"], [
        ("Section (1961 Act)", "82 (54)", "86 (54F)", "85 (54EC)"),
        ("What you gave up", "A house or flat held for more than 24 months", "Land, a shop, gold, shares: any long-term asset that is not a house", "Land or a building held for more than 24 months"),
        ("What must go in", "The gain", "The whole price, after costs. Part of it frees the same part of the gain", "The gain, up to ₹50 lakh across this tax year and the next"),
        ("By when", "Purchased from a year before to two years after, or built within three", "The same", "Six months"),
        ("The most it can free", "₹10 crore", "₹10 crore", "₹50 lakh"),
        ("Keep it for", "Three years", "Three years", "Five years. A loan against the bonds ends the relief"),
        ("What catches people", "Two houses count instead of one only if the gain is ₹2 crore or less, and only once in a lifetime", "Not open if you own more than one other house that day. Another house purchased within two years, or built within three, undoes it", "Six months is short, and the interest is taxed"),
        (("A gain of ₹40 lakh", f"A flat for ₹30 lakh. Tax {R(1000000 * cess)}, not {R(4000000 * cess)}", f"Land for ₹60 lakh, a house for ₹45 lakh. Tax {R(1000000 * cess)}, not {R(4000000 * cess)}", f"₹40 lakh in bonds. Tax ₹0, not {R(4000000 * cess)}"), "tot")], cls="tx-ways",
        note="The house must be in India. For the two house reliefs, what is not yet spent goes into a Capital Gains Account at a bank before you file, and never after the date your return is due, usually 31 July. Filing late does not move that date. All three are open to those who live abroad.")
    parts = [
        ("cost", "What counts as cost", "<p>The price, stamp duty and registration, and what you spent on improving it, not on repairs. Interest already claimed on a home loan does not count twice.[[For property from before April 2001 you may use its value on 1 April 2001 instead, up to the registered value of that day.]]</p>"),
        ("stamp", "When the registered value is higher than the price", "<p>If the value for stamp duty is more than 110% of the price, you are taxed on that value, whatever you were paid. For a price of ₹1 crore and a registered value of ₹1.08 crore, the price stands. At ₹1.15 crore, tax is worked out on ₹1.15 crore.[[If the agreement came before the deed and part of the price had come through the bank by then, the value on the day of the agreement may be used.]]</p>"),
        ("left", "When it was inherited or given", f"<p>What the earlier owner paid is your cost, and the years they held it count as yours. For the 20% way, the Act’s words count inflation only from the year it became your own. Courts read the same words in the 1961 Act as the earlier owner’s year. If the price has risen by less than the figure for that year, ask before you pay. {L(GI, 'An inherited plot, worked out')}.</p>"),
        ("two", "When two people own it", "<p>Each reports a share of the gain, in the proportion they paid for it, and each has a separate ₹50 lakh limit for bonds. A name added to the deed out of affection, with no money behind it, does not split the gain.</p>"),
        ("soon", "When you held it for 24 months or less", "<p>The gain is added to your income and taxed at your slab rate. There is no 12.5%, no house relief and no bonds.</p>"),
        ("kept", "What the purchaser keeps back", f"<p>1% of the price or of the registered value, whichever is higher, once either reaches ₹50 lakh for the whole property. It is not a tax on top: it is counted in your return. If the owner lives abroad, far more is kept back, and on the whole price. {L(NR, 'What is deducted, and how to lower it')}.</p>")]
    body = (
        K.opening("12.5%, or 20% after inflation?", "Whichever is lower, if you live in India and the property was yours before 23 July 2024. For everyone else, and for everything purchased since, it is 12.5% of the gain.", "answer", PR,
                  meta=f"Tax year {T.YEAR}, for property held for more than 24 months. Checked {T.CHECKED}." + nav.when("/when/property-sold/", f" Is there a deed ahead? {L('/when/property-sold/', 'One flat, with its six dates')}"))
        + K.wide("Which one is lower for you", line, "The rise in price decides, not the size of the property.", "which")
        + K.section('<div class="tx-two"><div>' + led + f"</div><div><p>A flat purchased in 2010-11 for ₹20 lakh, with a price of ₹60 lakh now. It has gone up three times. The line for its year is {times(2010):.1f} times, so 20% after inflation is lower, by {R(a - b)}.</p><p>Had the price been ₹1 crore, five times the cost, 12.5% would have been the lower one.</p></div></div>", "The same flat, both ways")
        + K.wide("Three ways to pay less", ways, "Each asks for something. Bonds can be used beside either house relief.", "relief")
        + K.reading(parts, title="What else changes the figure", id="more")
        + sources("act: sections 72, 73, 78, 82, 85, 86, 90, 197 and 393", "cii", method="Before any surcharge. Relief is worked out on the plain gain, as we read section 197(3).")
        + K.nexts(("/calculators/property-sale/", nav.name("/calculators/property-sale/"), "Your price, your year, your dates."), (CG, "Tax on investments", "If the money goes into funds, shares or gold next."),
                  ("/when/property-sold/", nav.name("/when/property-sold/"), "What to do, in order, from the deed onwards.")))
    put(urls, PR, f"Capital gains tax on property {T.YEAR}: 12.5% or 20%?", "Which rate is lower for the year you purchased, why 4.5 times the cost is the line for 2010, and sections 54, 54F and 54EC side by side under their new numbers.", body, "0.9")


# ================================================================ slabs
# Who opens it: anyone with a payslip or a pension. The worry: whether they are paying more than they need to. After a minute they
# see their own salary's tax in both regimes, and how much in deductions the old one would need.
@lru_cache
def salaries():
    """[(salary, new, old with nothing deducted, deductions beyond the standard one at which the old regime is no higher)]"""
    js = ("(()=>{const t=(p,r)=>T.txCompute(p,r).payable;return [10e5,1275000,15e5,18e5,20e5,25e5,30e5,50e5,1e7].map(s=>{const n=t({salary:s},'new');let a=0,b=s;"
          "for(let i=0;i<50;i++){const m=(a+b)/2;t({salary:s,otherDed:m},'old')<=n?b=m:a=m}return [s,n,t({salary:s},'old'),b]})})()")
    return [(s, n, o, -(-round(d) // 5000) * 5000) for s, n, o, d in engine(js)]


@lru_cache
def share():
    """tax as a share of salary, both regimes, salaries of 5 to 50 lakh a lakh at a time"""
    return [[round(100 * v, 2) for v in s] for s in engine("['new','old'].map(r=>Array.from({length:46},(_,i)=>(i+5)*1e5).map(s=>T.txCompute({salary:s},r).payable/s))")]


def slices(taxable):
    """[(from, to or None, rate, tax on that slice)] of the new regime"""
    return [(lo, hi, r, max(0, min(taxable, hi or taxable) - lo) * r / 100) for lo, hi, r in T.NEW]


def slabs(urls):
    lakh = lambda x: f"{x / 1e5:g}"
    cut = slices(2425000)
    total = sum(x[3] for x in cut)
    band = lambda lo, hi: f"₹{lakh(lo)} lakh to ₹{lakh(hi)} lakh" if hi and lo else f"Up to ₹{lakh(hi)} lakh" if hi else f"Above ₹{lakh(lo)} lakh"
    led = K.table(["Taxable income", "Rate", "On ₹25 lakh of salary"], [(band(lo, hi), f"{r}%" if r else "Nil", R(x)) for lo, hi, r, x in cut] + [(("With 4% cess", "", R(total * T.CESS)), "tot")], num=(1, 2), fit=True)
    new, old = share()   # the empty character in the labels: the kit allows a % sign less room than it takes
    draw = K.figure(K.lines([("New regime", new, "main"), ("Old regime", old, "quiet")], [(0, "₹5 lakh"), (10, "₹15 lakh"), (20, "₹25 lakh"), (30, "₹35 lakh"), (45, "₹50 lakh")], lambda v: "\u200b" + f"{v:.1f}%".replace(".0%", "%"), zero=True, at=[f"A salary of ₹{5 + i} lakh" for i in range(len(new))]),
                    "Tax as a share of salary, if the only deduction is the standard one. The gap between the lines is what 80C, rent and the rest have to make up.", label="Tax as a share of salary from 5 lakh to 50 lakh: the new regime is lower at every salary when nothing else is deducted")
    rows = [(K.words(s), R(n), R(o), f"₹{d / 1e5:g} lakh") for s, n, o, d in salaries()]
    at = K.table(["Salary", "New", "Old", "Break-even"], rows, num=(1, 2, 3), fit=True, note="Tax below 60 on salary alone, with cess and surcharge. The last column is what you must deduct before the old regime is the lower one, rounded up to the next ₹5,000. Above it, the old one wins. It comes on top of the ₹50,000 standard deduction: 80C, health cover, rent, home-loan interest and NPS together.")
    ages = K.table(["Taxable income", "Below 60", "60 to 79", "80 and above"], [("Up to ₹2.5 lakh", "Nil", "Nil", "Nil"), ("₹2.5 lakh to ₹3 lakh", "5%", "Nil", "Nil"), ("₹3 lakh to ₹5 lakh", "5%", "5%", "Nil"), ("₹5 lakh to ₹10 lakh", "20%", "20%", "20%"), ("Above ₹10 lakh", "30%", "30%", "30%")], num=(1, 2, 3), fit=True)
    edge = K.table(["Taxable income", "Tax"], [(R(x), R(tax(otherIncome=x))) for x in (1200000, 1210000, 1250000, 1275000)], num=(1,), fit=True)
    sur = K.table(["Total income above", "New regime", "Old regime"], [("₹50 lakh", "10%", "10%"), ("₹1 crore", "15%", "15%"), ("₹2 crore", "25%", "25%"), ("₹5 crore", "25%", "37%")], num=(1, 2), fit=True)
    ask = [("Do senior citizens pay less?", f"In the old regime, yes. The first ₹3 lakh is free at 60, and ₹5 lakh at 80, for residents. The new regime has one set of slabs for every age. {L(DE, 'Two deductions')} are also larger after 60, and both need the old regime."),
           ("How do I choose the old regime?", "In a return filed on time, each year, if you have no business income. A late return cannot choose it. Someone with business income chooses it by the due date, can come back to the new regime once, and after that it is for good."),
           ("We live abroad. Is it the same?", f"The slabs are. The rebate is not for you, nor the higher limits by age, nor the use of an unused exemption against gains. {L(NR, 'Tax for those who live abroad')}."),
           ("Is a gain on funds in these slabs?", f"Mostly not. Gains on shares, equity funds, property and gold have their own rates, and the rebate does not cover them. {L(CG, 'The rate for each')}."),
           ("What is a tax year?", "1 April to 31 March, called by one name since April 2026. Tax year <span class=tx-nw>2026-27</span> is what used to be financial year 2026-27 and assessment year 2027-28.")]
    body = (
        K.opening("What does this year’s income pay?", "In the new regime a resident pays nothing on income up to ₹12 lakh, or ₹12.75 lakh if it is salary. Above that, each slice pays its own rate. The whole is not taxed at the top one.", "answer", SL,
                  actions=f'<a class="act" href="{CALC}">Work out your own</a>', meta=f"Tax year {T.YEAR}. The Budget of 2026 left the slabs as they were. Checked {T.CHECKED}.")
        + K.section(f'<div class="tx-cols"><p>This is the new regime, which applies unless you choose the old one. It is the same at every age.</p><p>A salary of ₹25 lakh, less the ₹75,000 standard deduction, leaves ₹24.25 lakh to tax. Only the last ₹25,000 of it is taxed at 30%. The bill is {R(total * T.CESS)}, which is {total * T.CESS / 25000:.1f}% of the salary.</p></div>' + led, "The new regime, slice by slice", id="new")
        + K.wide("Is the old regime worth it?", draw + at, "Only with large deductions, and the figure is larger than most people expect.", "which")
        + K.section(ages + '<p class="kt-fine">A resident with taxable income up to ₹5 lakh pays nothing here either, through a rebate of up to ₹12,500.</p>', "The old regime, by age", "For residents. Someone living abroad has the first column at any age.")
        + K.section('<div class="tx-two"><div><h3>Just above ₹12 lakh</h3><p>The rebate is up to ₹60,000 and stops at ₹12 lakh. So that a small rise does not cost you ₹62,400, tax just above the line is held to the amount by which you crossed it, plus cess. The help ends at about ₹12.7 lakh.</p>' + edge
                    + '</div><div><h3>Above ₹50 lakh</h3><p>A surcharge is added to the tax, not to the income. On gains taxed at 12.5% or 20%, and on dividends, it never goes above 15%, and they do not count towards the ₹2 crore and ₹5 crore lines. There is relief just above each line.</p>' + sur + "</div></div>", "Two lines worth knowing", id="lines", cls="tx-even")
        + K.section(K.qa(ask), "Questions we are asked")
        + sources("act: sections 156 and 202", "fa: rates and surcharge, First Schedule", method="Every tax figure comes from the engine behind our calculator, and is worked again by hand in our tests.")
        + K.nexts((CALC, "Income tax calculator", "Rent, a home loan, gains: both regimes on your own figures."), (DE + "section-87a-rebate/", "The rebate", "Who gets it, and what it does not cover."), (DE, "What can be deducted", "The limit of each, and the regime it needs.")))
    put(urls, SL, f"Income tax slabs {T.YEAR}: both regimes, every age", f"Tax on salaries from ₹10 lakh to ₹1 crore in both regimes for {T.YEAR}, and how much you must deduct before the old one is lower: ₹5,45,000 at ₹15 lakh.", body, "0.9")


# ================================================================ interest, dividends, TDS
# Who opens it: a depositor, often retired, looking at a statement with tax taken off. The worry: is it too much, or will more be
# asked for. After a minute they know which of the two it is for them, and the one paper that stops it.
@lru_cache
def deposit():
    """₹20 lakh at 7%: the interest, the 10% kept back, and the tax at three slabs with cess"""
    i = 140000
    return dict(interest=i, tds=i // 10, owed=[round(i * r * T.CESS) for r in (0, .20, .30)])


def interest(urls):
    d = deposit()
    left = [x - d["tds"] for x in d["owed"]]
    led = K.table(["Slab", "Tax owed", "Kept back", "Left"], [(n, R(x) if x else "Nil", R(d["tds"]), f"<b>{R(y) if y > 0 else R(-y) + ' back'}</b>") for n, x, y in zip(("No tax due", "20% slab", "30% slab"), d["owed"], left)], num=(1, 2, 3), fit=True)
    tds = K.table(["What you are paid", "Kept back", "Above, in a year"], [
        ("Interest from a bank or post office", "10%", "₹50,000, or ₹1,00,000 from the age of 60"), ("Interest on bonds, and from companies or anyone else", "10%", "₹10,000"), ("Dividends", "10%", "₹10,000"),
        ("A fund’s payout, if you chose the payout plan", "10%", "₹10,000"), ("Redeeming a fund, for a resident", "Nothing", "The tax is yours to pay"), ("Payouts from REITs and InvITs", "10%", "From the first rupee"),
        ("Rent, when a family pays it", "2%", "₹50,000 in any month"), ("A life policy, on the part that is taxed", "2%", "₹1,00,000"), ("The price of a property", "1%", "From ₹50 lakh, on all of it"), ("Crypto", "1%", "₹50,000 or ₹10,000, by who pays")],
        cls="tx-tds", note="For residents. Without your PAN it is 20%. Interest on government securities has nothing kept back, except on savings bonds such as the floating rate ones.")
    ask = [("Can we split deposits between banks?", "The limit applies to each bank, so less may be kept back. The tax does not change. All of it goes in your return."),
           ("Tax was kept back but does not show.", "Ask whoever paid you to correct their statement. Your return can only take credit for what has reached your PAN."),
           ("My deposit pays at the end. When is it taxed?", "The bank keeps tax back each year on the interest it adds, though you have not touched it. Report it year by year, or the figures will not match."),
           ("We borrowed to purchase the shares.", "Until March 2026 the interest could reduce your dividends, up to 20% of them. For income since April 2026 nothing comes off dividends or fund payouts."),
           ("Money sent abroad had tax collected.", "Above ₹10 lakh in a year the bank collects 2% for study or treatment and 20% for most other things, investing included. A tour package has 2% from the first rupee. Fees paid from an education loan have none. It is not a cost: it counts towards your own tax for the year."),
           ("Is a life policy’s money taxed?", "Not if the yearly premium stayed within 10% of the cover, or 20% for policies of April 2003 to March 2012. All premiums together must also be within ₹2.5 lakh a year for unit-linked policies since February 2021, and ₹5 lakh for others since April 2023. What is paid on a death is free of tax.")]
    body = (
        K.opening("The bank took 10%. Is that all of it?", "Seldom. Interest is taxed at your slab rate, and the 10% is only a first payment. In the 30% slab you owe twice as much again. If you owe nothing, all of it comes back.", "answer", ID,
                  meta=f"Tax year {T.YEAR}. Rates and limits checked {T.CHECKED}.")
        + K.section(led + f'<p class="kt-fine">{R(d["interest"])} of interest in the year, on ₹20 lakh at 7%. With cess, before surcharge. The slab is that of your other income.</p>', "One deposit, three families", "The bank keeps back the same sum from all of them.", "one")
        + K.statement(f"What is kept back is a payment towards the tax. {K.hl('It is not the tax.')}", "If ₹10,000 or more is left to pay for the year, it is due in four parts as advance tax, not with the return. A resident of 60 or more, with no business income, is excused from that.")
        + K.wide("What is kept back, and from what", tds, "The limit decides whether they deduct. It does not decide whether you owe.", "rates")
        + K.pair(("How interest is taxed", ["At your slab rate, from a bank, a bond, a company or a friend.", "In the old regime ₹10,000 of savings interest comes off. From 60, it is ₹50,000 of all bank and post office interest.", "PPF interest is free of tax. So is an NRE account’s, for someone living abroad."]),
                 ("How dividends are taxed", ["At your slab rate, from shares and from a fund’s payout plan alike.", "Nothing comes off them, not even interest on a loan.", "A REIT or InvIT payout has several parts: rent and interest at your slab, a dividend that may or may not be taxed, and your own capital coming back. Its yearly statement gives the split."]), "Two kinds of income, one slab")
        + K.section('<div class="tx-cols">' + "<p>Give the bank a declaration, and it keeps nothing back. It is one form now, in place of 15G and 15H, under section 393(6). Give it in April, to each bank, each year.</p>"
                  "<p><b>From the age of 60</b> you may give it whenever your tax for the year comes to nothing.</p><p><b>Below 60</b> there is a second test: the interest and dividends themselves must be within the exemption, which is ₹4 lakh in the new regime.</p>"
                  "<p><b>From 75</b>, with only a pension and interest from the bank that pays it, that bank can work out your whole tax on a declaration, and you need not file.</p><p>If you missed it, the tax is not lost. File a return by 31 December after the year ends, and it is refunded.</p></div>", "If you owe no tax at all", "A false declaration is an offence, so do the sum first.")
        + K.section(K.qa(ask), "Questions behind the statement")
        + sources("act: sections 92, 93, 153, 393, 394 and Schedule II", "fa: borrowing to invest, tax collected on money sent abroad", method="The deposit is simple interest for one year at 7%, a round figure, not a rate on offer.")
        + K.nexts((ADV, "Advance tax calculator", "What is left to pay, by which date."), ("/learn/debt-funds-or-fixed-deposits/", nav.name("/learn/debt-funds-or-fixed-deposits/"), "Why the year the tax falls in matters."), (DE + "section-80ttb/", "Deposit interest from the age of 60", "₹50,000 off, in the old regime.")))
    put(urls, ID, f"TDS on FD interest and dividends {T.YEAR}: rates, limits", f"10% is kept back from bank interest above ₹50,000 a year, or ₹1,00,000 from the age of 60. What you still owe at each slab, and the declaration that stops it.", body)


# ================================================================ dates and returns
# Who opens it: somebody who has missed a date, or fears it. The worry: a penalty of unknown size. After a minute they know the size,
# in rupees, and that nearly everything can still be put right, at a price that rises each year.
def refund_day(d):
    """31 December: the last day for a late return, and so for a refund by one. s.263(4), 263(6)(c)(iii); 139(4), 139(8A) of 1961"""
    return (d.month, d.day) == (12, 31)


def missed(tax_=100000, months_late=5):
    """what waiting costs on tax_ that was never paid: return due 31 July, filed and paid on 31 December. s.423, 424, 425, 428"""
    c = tax_ * .15 * .03 + tax_ * .45 * .03 + tax_ * .75 * .03 + tax_ * .01
    return dict(tax=tax_, defer=round(c), unpaid=round(tax_ * .01 * 9), late=round(tax_ * .01 * months_late), fee=5000, all=round(c + tax_ * .01 * (9 + months_late) + 5000))


def dates(urls):
    m, today, y = missed(), date.today(), 2026
    ahead = K.table(["By", "What is due"], [(day(a), f"<b>{b}.</b> {c}") for a, b, c in T.ahead()], cls="tx-dates")
    # the life of one return, that of April 2025 to March 2026
    stops = [(date(y, 7, 31), "The return was due", "<p>31 August for a business without an audit. For those with an audit it was extended this year, to 21 November.</p>"),
             (date(y, 12, 31), "A late return", "<p>A fee of ₹5,000, or ₹1,000 if income is within ₹5 lakh, and interest of 1% a month on unpaid tax. The old regime is closed to a late return, so 80C, rent and home-loan interest are lost with it, and losses can no longer be carried forward.</p><p>It is also the last day to claim a refund if you have not filed. After it you need the department’s leave, on an application that explains the delay. A return already filed can be corrected without a fee until this day.</p>"),
             (date(y + 1, 3, 31), "A correction, with a fee", "<p>For a return that was filed. The same ₹5,000 or ₹1,000. It is new this year: until now, corrections ended in December.</p>")]
    for k, (pct, _) in enumerate(T.UPDATED):
        words = "<p>An updated return, for those who left income out or never filed. The tax and interest due, and a quarter more.</p>" if not k else f"<p>The tax and interest, and {pct}% more.</p>"
        stops.append((date(y + 2 + k, 3, 31), f"An updated return, {pct}% extra", words + (f"<p>On ₹1,00,000 of tax and interest, {R(1000 * pct)} on top.</p>" if k in (0, 3) else "") + ("<p>After this day the year is closed to you.</p>" if k == 3 else "")))
    now = next((i for i, s in enumerate(stops) if s[0] >= today), len(stops) - 1)
    steps = [dict(when=day(a), title=b, body=c, now=i == now) for i, (a, b, c) in enumerate(stops)]
    led = K.ledger([("Tax that was never paid", R(m["tax"]), ""), ("Interest for four missed instalments", R(m["defer"]), ""), ("Interest from April to December, 1% a month", R(m["unpaid"]), ""), ("Interest for the late return, 1% a month", R(m["late"]), ""), ("The late fee", R(m["fee"]), ""),
                    ("What waiting cost", R(m["all"]), "total")])
    inst = K.table(["By", "Paid so far", "If you are short"], [("15 June", "15%", "3% of the gap"), ("15 September", "45%", "3% of the gap"), ("15 December", "75%", "3% of the gap"), ("15 March", "100%", "1% of the gap")], num=(1,), fit=True, cls="tx-inst")
    ask = [("Must we file if no tax is due?", "Yes, if your income before deductions and before the reliefs for a house or bonds is above the exemption. An ordinarily resident person with an account or shares abroad must file whatever the income. Large deposits, much spent on foreign travel or electricity, or a larger sum of tax kept back can also make it compulsory. And it is worth filing for a refund, or to carry a loss forward."),
           ("What can an updated return not do?", "It cannot lower your tax, claim a refund or make one larger. It can only add. It costs 10% more again if a notice reopening the year came first. If you never filed, do not wait for a later date: interest runs each month."),
           ("I made a gain in February. Have I missed instalments?", f"No. For gains and dividends that come late in the year, pay in the instalments left, or by 31 March, and no interest is charged for the earlier ones. {L(ADV, 'Work out yours')}."),
           ("Is the date ever extended?", "Often enough that people wait for it, and not often enough to rely on. An extended date for the return does not stop the interest on unpaid tax from April."),
           ("What should we have ready?", "The bank’s interest certificates, the yearly statement from each fund house or registrar, the gain on anything redeemed, and the annual information statement from the tax portal. Compare the last with your own papers before you file.")]
    if today <= date(2026, 12, 31):
        ask.insert(2, ("We have something abroad we never reported.", "There is a one-time scheme, and the last day to declare is 31 December 2026. Assets up to ₹5 crore, from income already taxed here or earned while you lived abroad, need a fee of ₹1 lakh. Income never taxed, and assets it paid for, can be declared up to ₹1 crore in all, for 60% of their value. Payment comes later, after an order. Get help this week."))
    d0, what = nav.next_dates(1)[0]
    lead = f"{day(d0)} is the last day to claim a refund for April {d0.year - 1} to March {d0.year}, if you have not filed. After it you can still report income and pay, but not ask for money back." if refund_day(d0) else f"Next is {day(d0)}, {what}. Nearly everything can be put right after its date, at a price that rises with each year."
    body = (
        K.opening("What is due next, and what does it cost to be late?", lead, "answer", DR,
                  meta=f"Dates from today on, for tax years 2025-26 and 2026-27. Checked {T.CHECKED}.")
        + K.wide("The dates ahead", ahead, "The department sometimes extends one. We change it here when it does.", "ahead")
        + K.spine(steps, "One return, and how long it can be put right", "The return for April 2025 to March 2026. The filled mark is where it stands today.", name="The stops", id="late")
        + K.consequence("₹1,00,000 of tax, left until December.", "Nothing was paid in advance. The return was due on 31 July, and went in with the tax on 31 December.", led, "Interest under sections 423, 424 and 425, and the fee under section 428 (234A, 234B, 234C and 234F of the 1961 Act). Income above ₹5 lakh.", "cost")
        + K.section('<div class="tx-two"><div>' + inst + "</div><div><p>This is advance tax. It applies if ₹10,000 or more is left after what others keep back for you. A resident of 60 or more with no business income pays with the return instead.</p><p>12% by June and 36% by September are enough to avoid interest.</p></div></div>", "Tax is paid in four parts")
        + K.section(K.qa(ask), "Before you file")
        + sources("act: sections 111, 121, 202(4), 263, 267, 404 to 408 and 423 to 428", "fa: sections 5, 6, 66, 68 and 130 to 139", "faq: last day 31 December 2026, and the two rates", method="The updated return dates are 12, 24, 36 and 48 months after the year that follows the tax year. The interest is worked out month by month from the sections shown.")
        + K.nexts((ADV, "Advance tax calculator", "Your own four figures."), (ID, "Interest, dividends and TDS", "What has been paid for you already."), (HOME, "What is happening in your family?", "The page for each case.")))
    put(urls, DR, f"Income tax return dates {T.YEAR}, and what delay costs", f"Every date to March 2028, how long a return can still be corrected, and the bill for waiting: {R(m['all'])} on ₹1,00,000 of tax left until December.", body)


# ================================================================ gifts and inheritance
# Who opens it: a son sent money by his father, a widow, a couple splitting savings. The worry: a tax notice for a kindness. After a
# minute they know that family money is not taxed on arrival, which way round it is, and whose tax its earnings become.
def given(sum_=2000000, rate=.07):
    """₹20 lakh handed over and put in a deposit at 7%: the year's interest, and the tax on it at the giver's 30% slab"""
    i = sum_ * rate
    return dict(interest=round(i), giver=round(i * .30 * T.CESS))


def plot():
    """An inherited plot. Purchased in 1995 for ₹2 lakh, worth ₹5 lakh on 1 April 2001, came to a daughter in 2019, price ₹45 lakh now.
    (12.5% on the gain, 20% with the index from the year it became hers, which is how section 72(8) reads)"""
    return two_rates(4500000, 500000, 2019)


def gifts(urls):
    g, (low, high) = given(), plot()
    no, yes = "No tax", "<b>Taxed</b>"
    who = K.table(["", "They give to you", "You give to them"], [("Husband or wife", no, no), ("Parents, grandparents, and your in-laws", no, no), ("Children, grandchildren, and their husbands or wives", no, no), ("Brother or sister, and their husband or wife", no, no),
                  ("Uncle or aunt, by blood or marriage", no, yes), ("Nephew or niece", yes, no), ("Cousins", yes, yes), ("Friends, and anyone else", yes, yes)], cls="tx-who",
                  note="Taxed means that the one who receives pays, at their slab, and only if such gifts pass ₹50,000 in the year. The giver pays nothing. A wedding gift to the couple is free from anyone, and so is whatever comes by a will or inheritance.")
    earns = K.table(["You give it to", "Whose tax", "Tax this year"], [("Your husband or wife", "Yours", f"<b>{R(g['giver'])}</b>"), ("Your son’s wife", "Yours", f"<b>{R(g['giver'])}</b>"), ("A child under 18", "The parent who earns more", f"<b>{R(g['giver'])}</b>"), ("A grown-up child with no other income", "Theirs", "Nil"), ("A parent with no other income", "Theirs", "Nil")], num=(2,), fit=True)
    led = K.ledger([("Price today", R(4500000), ""), ("Its value on 1 April 2001", R(500000), "less"), ("The gain", R(4000000), "sum"), ("Tax at 12.5%, with cess", R(low), "total")])
    ask = [("Can a flat be sold to family at a low price?", "If the registered value is more than 10% above the price, and more than ₹50,000 above it, the difference is income of whoever receives it. For a registered value of ₹1 crore, a price of ₹92 lakh passes. A price of ₹85 lakh makes ₹15 lakh taxable. Between relatives on the list this does not apply to the one receiving, but the giver’s own gain is still worked on the registered value."),
           ("Does a gift of shares or fund units cost anything?", f"Not on the day. Whoever receives them takes over your cost and your dates, so the gain waits for them. {L(CG, 'What each gain then pays')}."),
           ("Is there a tax on the estate itself?", "No. Nothing is due because someone has died. Their income up to that day still needs a return, filed by the family. After it, the income belongs to whoever inherits."),
           ("Can it be given in cash?", "Not ₹2 lakh or more from one person in a day, or for one occasion. Section 186 forbids receiving it, from family too. Send it through the bank."),
           ("Is a family account, an HUF, worth opening?", "For ancestral property, or gifts from outside meant for the whole family, it can be. It has slabs of its own and an exemption of its own on equity gains. For moving your own money it does nothing: what a member puts in is still taxed as that member’s.")]
    body = (
        K.opening("Is money from family taxed?", "Not when it arrives from a close relative, by a will, or at your wedding. What it earns later is taxed, and sometimes the tax stays with the one who gave it.", "answer", GI,
                  meta=f"Tax year {T.YEAR}. Law checked {T.CHECKED}.")
        + K.wide("Who can give to whom", who, "The list runs one way for some. An uncle can give to a nephew. The nephew cannot give back so freely.", "who")
        + K.pair(("₹50,000 from friends, in all", "<p>Nothing is taxed. The limit is for the year, and for all of them together, not for each.</p>"),
                 ("₹60,000 from friends, in all", "<p>All ₹60,000 is taxed, not the ₹10,000 above the line. The same holds for gold, shares or a flat given for nothing, at its value.</p>"), "One rupee over the line, and the whole is taxed")
        + K.section(f'<div class="tx-two"><div>{earns}</div><div><p>You are in the 30% slab. You give ₹20 lakh, and it goes into a deposit at 7%. The interest is {R(g["interest"])} a year.</p>'
                    "<p>Giving it to your husband or wife changes nothing. The Act treats the interest as still yours. Giving it to a parent or a grown-up child does move the tax, because it is then their money. They may keep it.</p>"
                    "<p>What a child under 18 earns by their own work or talent stays the child’s.</p></div></div>", "Whose tax does it become?", id="whose")
        + K.consequence("A plot, inherited in 2019.", "A father purchased it in 1995 for ₹2 lakh. By 1 April 2001 it was worth ₹5 lakh. It came to his daughter in 2019, and the price today is ₹45 lakh.", led,
                        f"Nothing was due in 2019. The earlier owner’s cost and years count as hers, and for anything from before April 2001 the value on that day may be used as the cost. The other way, 20% with indexation counted from 2019, comes to {R(high)}. Courts under the 1961 Act counted from the earlier owner’s year, which here gives {R(two_rates(4500000, 500000, 2001)[1])}. Either way 12.5% is the lower. Sections 72 and 73 (48, 49 and 55 of the 1961 Act).", "heir")
        + K.aside("Four lines to write down", "<ol><li>Who gave it, to whom, and how you are related.</li><li>The date, and the bank entry.</li><li>What it cost them, and when they purchased it.</li><li>That it is a gift, not a loan.</li></ol><p>Both of you sign one page. Land or a flat needs a registered gift deed, and stamp duty that differs by state.</p>", "Nobody asks on the day. Somebody may ask in five years.")
        + K.section(K.qa(ask), "Questions families ask")
        + sources("act: sections 70, 72, 73, 78, 92, 99 and 186, and Schedule III", method="Before surcharge, in the new regime. In the old regime ₹1,500 a year of each child’s income is left out. The deposit rate is a round figure, not one on offer.")
        + K.nexts((PR, "Tax on property", "If what you inherited is a flat or land."), ("/when/someone-has-died/", "Someone has died", "What to do first, and what can wait."), (CG, "Tax on investments", "If it is shares, funds or gold.")))
    put(urls, GI, "Tax on gifts and inheritance: who can give what to whom", "Money from close family is not taxed on receipt. Above ₹50,000 a year from anyone else, all of it is. Who counts as a relative, and whose income it becomes.", body)


# ================================================================ living abroad
# Who opens it: someone in Dubai or New Jersey with a flat, an NRO account and a statement showing 30% gone. The worry: is it lost, and
# is their salary there taxed here too? After a minute they know what India taxes, and which deductions come back.
def abroad():
    """Kept back and owed, for a non-resident with no other Indian income. ₹3 lakh of each; then a property at ₹1.5 crore with a gain
    of ₹60 lakh: 12.5% with 15% surcharge on the whole price, against 12.5% with 10% surcharge on the gain. No exemption is set against gains."""
    x = 300000
    return dict(x=x, nro=(round(x * .30 * T.CESS), 0), equity=(round(x * .20 * T.CESS),) * 2, dividend=(round(x * .20 * T.CESS),) * 2,
                flat=(round(15000000 * .125 * 1.15 * T.CESS), round(6000000 * .125 * 1.10 * T.CESS)))


def nri(urls):
    a = abroad()
    back = lambda k: f"<b>{R(a[k][0] - a[k][1])}</b>" if a[k][0] > a[k][1] else "Nil"
    kept = K.table(["₹3 lakh of", "Kept back", "Owed", "Back"], [(n, R(a[k][0]), R(a[k][1]) if a[k][1] else "Nil", back(k)) for n, k in (("Interest in an NRO account", "nro"), ("Gain on equity funds held a year or less", "equity"), ("Dividends", "dividend"))], num=(1, 2, 3), fit=True)
    rate = K.table(["Income in India", "Kept back"], [("Gain on what was held long enough", "12.5%"), ("Gain on listed shares and equity funds held a year or less", "20%"), ("Dividends, and a fund’s payout", "20%"), ("Interest in an NRO account, and rent, from the first rupee", "30%"), ("Gain on debt funds from April 2023 on, and on property held two years or less", "30%"), ("Interest in an NRE account, which is free of tax", "Nothing")], num=(1,), fit=True,
                   note="Cess of 4% is added, and surcharge on large sums. A tax treaty with your country may bring a rate down. The payer will want a certificate of residence from that country first.")
    led = K.ledger([("Kept back on the whole price of ₹1,50,00,000", R(a["flat"][0]), ""), ("Tax on the gain of ₹60,00,000", R(a["flat"][1]), "less"), ("Yours, and out of reach until a return is processed", R(a["flat"][0] - a["flat"][1]), "total")])
    ask = [("Is our salary abroad taxed in India?", "Not while you are a non-resident, unless you worked here for it or were paid here. Nor if you are resident only by the 120 days, or only because no country taxes you. You are then resident but not ordinarily resident, and India taxes what you earn or receive here, and a business run from here."),
           ("Do we have to file a return?", f"If your income here is above ₹4 lakh in the new regime, yes. Below that, file when tax was kept back, for it is the only way to have it refunded. {L(DR, 'The dates')}."),
           ("What do residents have that we do not?", "The rebate that makes ₹12 lakh free of tax. The higher exemptions of the old regime from 60. The use of an unused exemption against a gain. And the 20% rate with indexation on property from before 23 July 2024."),
           ("Can we use the reliefs for a house or bonds?", f"Yes, all three, on the same terms and dates as a resident. {L(PR, 'What each one asks for')}."),
           ("How much can we take out of India?", "From an NRO account, up to USD 1 million in a financial year, once the tax is paid. That includes the price of a property and what you inherit. An NRE account has no such limit."),
           ("Does our purchaser, or tenant, need a TAN?", "Not since 1 October 2026, if they are a resident individual or an HUF. Their PAN is enough. A company still needs one, and so does a tenant who pays you rent: 30% is kept back from it, whatever the amount.")]
    body = (
        K.opening("We live abroad. What does India tax?", "What you earn here, and nothing you earn there. But more is often kept back than you owe, and only a return brings it home.", "answer", NR,
                  meta=f"Tax year {T.YEAR}. Law checked {T.CHECKED}.")
        + K.section('<div class="tx-two"><div>' + kept + "</div><div><p>Suppose this is your only income in India for the year.</p><p>On interest, 30% goes from the first rupee. Yet the first ₹4 lakh of ordinary income is free of tax in the new regime, for you too. All of it comes back.</p>"
                    "<p>Gains and dividends are different. They have rates of their own, and for a non-resident no exemption is set against them. What was kept back is what you owe.</p></div></div>", "Three sums, three answers", id="back")
        + K.consequence("The sale of a flat takes the largest bite.", "The price is ₹1.5 crore and the gain ₹60 lakh. Unless you act first, the purchaser keeps back tax on the price, not on the gain.", led,
                        "12.5% of the price with 15% surcharge and 4% cess, against 12.5% of the gain with 10% surcharge and 4% cess. A flat held for more than two years, with no other income here. Sections 197, 393(2) and 395 (112, 195 and 197 of the 1961 Act).", "flat")
        + K.aside("Ask for the certificate first", "<p>The tax department can certify a lower rate, worked on your real gain. Apply on the tax portal once the price is agreed, and well before the money moves. It covers only what is paid after it is issued.</p><p>If it is too late for that, the return for the year brings the rest back.</p>", "Section 395, which was 197.")
        + K.wide("What is kept back, and from what", rate, "Ask each payer for the certificate of what they kept. Your return needs it.", "rates")
        + K.pair(("You are a resident this year if", ["You were in India for 182 days or more, from April to March.", "Or for 60 days or more, and 365 or more in the four years before.", "Or you are an Indian citizen with more than ₹15 lakh of income here, and no country taxes you as its own. A salary earned abroad is still not taxed here: see below."]),
                 ("The 60 days do not count against you if", ["You are a citizen, and left this year for a job abroad.", "You are a citizen or of Indian origin, live abroad and came on a visit. With more than ₹15 lakh of income here, the limit for you is 120 days in place of 60."]), "Which are you? Count the days", "It is decided afresh each year, by days and not by passport.", id="days")
        + K.aside("If you are moving back", "<p>For the first two years, and sometimes a third, most people are resident but <b>not ordinarily resident</b>. What you earn abroad is then still outside Indian tax, unless it comes from a business run from here.</p><p>It holds if you were a non-resident in nine of the ten years before, or were in India for 729 days or fewer in the seven before. It is the time to bring order to what you hold there.</p>", "Two years, worked from the nine in ten. The days decide the third.")
        + K.section(K.qa(ask), "Asked from abroad")
        + sources("act: sections 5, 6, 70, 197, 207, 393(2) and 395, and Schedule IV", "fa: section 87, no TAN for an individual", "rbi: up to USD 1 million a financial year", method="The new regime, with no other income in India.")
        + K.nexts((CALC, "Income tax calculator", "Choose non-resident, and enter what you have here."), (PR, "Tax on property", "The reliefs, and their dates."), (DR, "Dates and returns", "A refund has a last day too.")))
    put(urls, NR, f"NRI tax in India {T.YEAR}: TDS, refunds and residency", f"On ₹3 lakh of NRO interest {R(a['nro'][0])} is kept back and all of it can come back. TDS rates for NRIs, the sale of a flat, and the days that make you resident.", body)


# ================================================================ deductions
# Who opens them: an employee with a form from HR, usually in January. The worry: am I missing something, or saving in the wrong place
# only for tax. After a minute they know the limit, whether their regime allows it at all, and what it is worth in rupees.
def saved(count, slab=30):
    return round(count * slab / 100 * T.CESS)


def worked(d):
    """the calculator's opening figures for one rule, the same sums as site/sections/tax.js: {name: number}"""
    a, b, c = ((d.get(k) or ("", 0))[1] for k in "abc")
    k = d["calc"]
    if k == "cap":
        n = min(a, d["limit"] or a)
        return dict(n=n, over=a - n, tax=saved(n))
    if k == "ill":      # s.128(3): what was paid back comes off the deduction, not off the bill
        m = min(a, d["limit"])
        return dict(m=m, b=b, n=max(0, m - b), tax=saved(max(0, m - b)))
    if k == "health":
        x, y = min(a, 25000), min(b, 50000)
        return dict(x=x, y=y, n=x + y, tax=saved(x + y))
    if k == "hra":
        n = max(0, min(b, c - a // 10, a // 2))
        return dict(t1=b, t2=max(0, c - a // 10), t3=a // 2, n=n, rest=b - n, tax=saved(n))
    if k == "rent":
        n = max(0, min(60000, a // 4, c - a // 10))
        return dict(t1=60000, t2=a // 4, t3=max(0, c - a // 10), n=n, tax=saved(n))
    if k == "emp":
        return dict(n=round(a * .14), old=round(a * .10), tax=saved(round(a * .14)))
    if k == "flat":
        return dict(n=75000, tax=saved(75000))
    if k == "gift":
        return dict(n=a // 2, tax=saved(a // 2))
    if k == "std":
        return dict(n=min(a, 75000), old=min(a, 50000), tax=saved(min(a, 75000)), oldtax=saved(min(a, 50000)))
    before = sum(max(0, min(a, hi or a) - lo) * r / 100 for lo, hi, r in T.NEW)
    after = 0 if a <= 1200000 else min(before, a - 1200000)
    return dict(before=round(before), off=round(before - after), cess=round(after * .04), tax=round(after * T.CESS))


def sums(d):
    """one rule's calculator"""
    w, k = worked(d), d["calc"]
    o = lambda n: K.out(n, R(w[n]))
    slab = K.choice("slab", "Your top slab, old regime", [("5", "5%"), ("20", "20%"), ("30", "30%")], "30")
    f = lambda key, i: K.field(i, d[key][0], *d[key][1:])
    tax_row = ("Tax it saves, with cess", o("tax"), "total")
    saves = f"and saves about <mark>{o('tax')}</mark> of tax"
    if k == "cap":
        ins = [f("a", "a")] + [slab]
        s, led = f"{o('n')} of it counts, {saves}.", [("Counts", o("n"), ""), ("Above the limit, saves nothing" if d["limit"] else "Left out", o("over"), ""), tax_row][:: 1 if d["limit"] else 2]
    elif k == "ill":
        ins = [f("a", "a"), f("b", "b"), K.choice("lim", "Age of the patient", [(str(d["limit"]), "Below 60"), (str(d["age"]), "60 or more")], str(d["limit"])), slab]
        s, led = f"{o('n')} counts, {saves}.", [("The bill, up to the limit", o("m"), ""), ("Paid back to you", "−" + o("b"), "less"), ("Counts", o("n"), "sum"), tax_row]
    elif k == "health":
        old = [("50000", "Yes"), ("25000", "No")]
        ins = [f("a", "a"), K.choice("s1", "Is one of you 60 or more?", old, "25000"), f("b", "b"), K.choice("s2", "Is a parent 60 or more?", old, "50000"), slab]
        s, led = f"{o('n')} counts, {saves}.", [("For you", o("x"), ""), ("For your parents", o("y"), ""), ("Counts", o("n"), "sum"), tax_row]
    elif k == "hra":
        ins = [f("a", "a"), f("b", "b"), f("c", "c"), K.choice("city", "Where you live", [("50", "One of the eight cities"), ("40", "Elsewhere")], "50"), slab]
        s, led = f"{o('n')} of your HRA is free of tax, {saves}.", [("HRA received", o("t1"), ""), ("Rent, less 10% of basic pay", o("t2"), ""), ("Half of basic pay, or 40%", o("t3"), ""), ("The smallest is free of tax", o("n"), "sum"), ("The rest is taxed", o("rest"), ""), tax_row]
    elif k == "rent":
        ins = [f("a", "a"), f("c", "c"), slab]
        s, led = f"{o('n')} counts, {saves}.", [("₹5,000 a month", o("t1"), ""), ("A quarter of your income", o("t2"), ""), ("Rent, less a tenth of your income", o("t3"), ""), ("The smallest counts", o("n"), "sum"), tax_row]
    elif k == "emp":
        ins = [f("a", "a"), K.choice("slab", "Your top slab, new regime", [(str(x), f"{x}%") for x in (5, 10, 15, 20, 25, 30)], "30")]
        s, led = f"Up to {o('n')} a year can go into NPS this way. In the new regime that {saves[4:]}.", [("New regime, 14%", o("n"), ""), ("Old regime, 10% outside government", o("old"), ""), ("Tax it saves in the new regime, with cess", o("tax"), "total")]
    elif k == "flat":
        ins = [K.choice("n", "The certificate says", [("75000", "40% to 79%"), ("125000", "80% or more")], "75000"), slab]
        s, led = f"{o('n')} counts, {saves}.", [("Comes off your income", o("n"), ""), tax_row]
    elif k == "gift":
        ins = [f("a", "a"), K.choice("part", "Who received it", [("50", "A charity"), ("100", "A fund allowed in full")], "50"), slab]
        s, led = f"{o('n')} of it counts, {saves}.", [("Counts", o("n"), ""), tax_row]
    elif k == "std":
        ins = [f("a", "a"), K.choice("slab", "Your top slab", [(str(x), f"{x}%") for x in (5, 10, 15, 20, 25, 30)], "30")]
        s, led = f"{o('n')} comes off in the new regime, and is worth about <mark>{o('tax')}</mark>.", [("New regime", o("n"), ""), ("Worth, with cess", o("tax"), ""), ("Old regime", o("old"), ""), ("Worth, with cess", o("oldtax"), "")]
    else:
        ins = [f("a", "a")]
        s, led = f"The tax is <mark>{o('tax')}</mark> in the new regime, for a resident with no gains.", [("Tax by the slabs", o("before"), ""), ("The rebate, and the help just above ₹12 lakh", "−" + o("off"), "less"), ("Cess, 4%", o("cess"), ""), ("Tax to pay", o("tax"), "total")]
    leaves = "surcharge" + (", and the cap at a tenth of your income" if k == "gift" else "")
    return f'<div data-limit="{d["limit"]}">' + K.calc("tx-" + k, ins, s, R(w["tax"]), K.ledger(led, "The working"), leaves_out=leaves) + "</div>"


def rules(urls):
    names = {d["slug"]: d for d in RU.RULES}
    for d in RU.RULES:
        path, both = DE + d["slug"] + "/", d["regime"] == RU.BOTH
        now = d["new"] if d["new"].startswith("Sch") else "Section " + d["new"]
        plate = K.plate(d.get("amount") or R(d["limit"]), d["plate"], [("Regime", f"<b>{d['regime']}</b>"), ("For whom", d["who"]), ("By when", d["by"]), ("In the 2025 Act", f"{now}, which was {d['old']}")])
        parts = [K.opening(d["h1"], d["line"], "answer", path, meta=f"Tax year {T.YEAR}. Checked {T.CHECKED}."),
                 K.section(plate, "The rule on one plate" if both else "The rule, if you are in the old regime", "" if both else f"The new regime applies unless you choose the old one. {L(SL + '#which', 'See which is lower')}.", "rule"),
                 K.section("", "What it is worth to you", "A saving at your top slab, in rupees.", "sum", cls="tx-sum") + sums(d),
                 K.pair(("What counts", d["yes"]), ("What does not", d["no"]), "What to put in, and leave out", id="counts")]
        if d.get("table"):
            h, rows, title = d["table"]
            parts.append(K.wide(title, K.table(h, rows)))
        parts += [K.aside("Keep this", f"<p>{d['keep']}</p>", "In case anyone asks."), K.section(K.qa(d["ask"]), "Also asked"),
                  sources("act: " + (d["new"] if d["new"].startswith("Sch") else "section " + d["new"]), *(("rule279",) if d["slug"] == "hra-exemption" else ()), *(("fa: section 38, interest from before the home was ready",) if d["new"] == "22" else ()), method="The saving is what counts, at your top slab, with 4% cess. If the deduction takes you into a lower slab, it is a little less."),
                  K.nexts((CALC, "Income tax calculator", "Every deduction together, in both regimes."), (DE, "All the deductions", "The limit of each."), (DE + d["next"][0] + "/", names[d["next"][0]]["name"], d["next"][1]))]
        put(urls, path, d["title"], d["desc"], "".join(parts), "0.7")
    row = lambda slug, q, a: (DE + slug + "/", q, a)
    sal, usual = 1500000, 225000
    new, old = tax(salary=sal), tax_old(sal - 50000 - usual)
    led = K.ledger([("80C, filled", R(150000), ""), ("Your own NPS", R(50000), ""), ("Health cover for the family", R(25000), ""), ("Deducted in all", R(usual), "sum"), ("Tax in the old regime", R(old), ""), ("Tax in the new regime, with none of it", R(new), "total")])
    body = (K.opening("What still comes off your income?", "In the new regime, almost nothing beyond the standard deduction and your employer’s NPS. The long list belongs to the old regime, and has to be large to win.", "answer", DE,
                      actions=f'<a class="act" href="{CALC}">Try it with your figures</a>', meta=f"Tax year {T.YEAR}. Checked {T.CHECKED}.")
            + K.section(K.answers([
                ("In both regimes", [row("standard-deduction", "The standard deduction", "₹75,000 new, ₹50,000 old"), row("section-80ccd-2", "Your employer’s NPS, 80CCD(2)", "14% of basic pay in the new"), row("section-87a-rebate", "The rebate, 87A", "No tax up to ₹12 lakh")]),
                ("Old regime: what you put away", [row("section-80c", "PF, PPF, ELSS and insurance, 80C", "₹1.5 lakh"), row("section-80ccd-1b", "Your own NPS, 80CCD(1B)", "₹50,000 more"), row("section-80tta", "Savings interest, 80TTA", "₹10,000"), row("section-80ttb", "Deposit interest from 60, 80TTB", "₹50,000")]),
                ("Old regime: your home", [row("hra-exemption", "Rent, with HRA", "The smallest of three sums"), row("section-80gg", "Rent, without HRA, 80GG", "Up to ₹60,000"), row("section-24b-home-loan-interest", "Home-loan interest, 24(b)", "₹2 lakh. A let home, in both")]),
                ("Old regime: health and family", [row("section-80d", "Health cover, 80D", "₹25,000 to ₹1 lakh"), row("section-80ddb", "A serious illness, 80DDB", "₹40,000, or ₹1 lakh from 60"), row("section-80u", "Your own disability, 80U", "₹75,000 or ₹1.25 lakh"), row("section-80dd", "A dependant’s, 80DD", "₹75,000 or ₹1.25 lakh"), row("section-80e", "Education-loan interest, 80E", "No limit, for 8 years"), row("section-80g", "Donations, 80G", "Half, or all")])]), "Sixteen, by regime", "The limit comes with each. The page has the sum.", "all", "contents")
            + K.consequence("The usual three are not enough.", "A salary of ₹15 lakh, with 80C, NPS and health cover all filled to the limit.", led, f"Below 60, with cess. At this salary the old regime wins only when such deductions pass ₹5.45 lakh. Rent or a home loan usually has to be among them.", "enough")
            + K.aside("Before you save only for tax", "<p>Something locked for years to save tax once is a poor bargain if the regime you are in does not count it. Check the regime first. Then ask whether you would hold it without the deduction.</p>"
                      f"<p>The regime is chosen each year, in a return filed on time, if you have no business income. {L(SL + '#which', 'What the old regime needs at your salary')}.</p>", "January is when most of these are purchased in a hurry.")
            + K.section(K.qa([("We have a loan on an electric car.", "Up to ₹1.5 lakh a year of its interest comes off, in the old regime, if the loan was sanctioned from April 2019 to March 2023. It is section 132, which was 80EEB."), ("What is the last day?", "31 March 2027 for what you pay or put away. The regime itself can be chosen when you file, by 31 July."), ("My employer already used the new regime.", "That only decides what is kept back each month. You can still choose the old one in your return, if you file by 31 July, and have the difference refunded."),
                              ("Are the numbers different now?", f"Yes, since April 2026. 80C is section 123 of the new Act, and 80D is 126. The limits did not change. {L(HOME, 'Look up any other')}.")]), "Asked every January")
            + sources("act: sections 19, 22, 123 to 134, 153, 154, 156 and 202, and Schedules III and XV", method="Every sum is worked again in our tests.")
            + K.nexts((CALC, "Income tax calculator", "Both regimes, with all of these in it."), (SL, "Slabs, and the break-even", "What each salary needs before the old one wins."), (CG, "Tax on investments", "Where dates matter more than deductions.")))
    put(urls, DE, f"Income tax deductions {T.YEAR}: 80C, 80D, HRA, NPS", f"Sixteen deductions with the limit of each and the regime it needs. At ₹15 lakh of salary, the old regime wins only when they pass ₹5.45 lakh.", body)


def tax_old(taxable):
    """the old regime's tax below 60 on a plain income above ₹5 lakh, with cess"""
    return round(sum(max(0, min(taxable, hi or taxable) - lo) * r / 100 for lo, hi, r in T.OLD["<60"]) * T.CESS)


def build(b, urls):
    global B
    B = b
    (B.DIST / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "site/tax_engine.js", B.DIST / "assets/tax-engine.js")
    hub(urls)
    capital(urls)
    prop(urls)
    slabs(urls)
    interest(urls)
    dates(urls)
    gifts(urls)
    nri(urls)
    rules(urls)
