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


# ================================================================ the front page
# Who opens it: somebody with a tax worry and no idea how urgent it is. After a minute they know the next date, and which page is
# about their family. The drawing says why the page exists: the same rupee owes very different tax.
def hub(urls):
    d0, what = nav.next_dates(1)[0]
    c = T.CESS
    ways = [("Interest on a deposit, rent or a bonus", 1e5 * .30 * c), ("Gain on a debt fund purchased after March 2023", 1e5 * .30 * c), ("Gain on shares or equity funds held for a year or less", 1e5 * T.EQ_SHORT * c),
            ("Gain on a flat, land or gold held for more than two years", 1e5 * T.LONG * c), ("Gain on shares or equity funds held for more than a year", 1e5 * T.LONG * c),
            (f"The same gain, inside the year’s first {R(T.EXEMPT)}", 0), ("Interest on a PPF account", 0), ("Money left in a will, or given by a parent", 0)]
    groups = [
        ("Something is changing hands", [
            (CG, "We are redeeming shares, funds, gold or bonds", "12.5%, 20% or your slab. The time you held it decides"),
            (PR, "A flat or a plot is being sold", "12.5%, or 20% after inflation. You pay the lower"),
            (GI, "Family is giving us money, or has left it to us", "Nothing on receiving it. The later gain is taxed")]),
        ("Money that comes every year", [
            (SL, "What do we pay on our income?", "Nothing up to ₹12 lakh, for a resident"),
            (ID, "The bank has already deducted tax", "10%, which is seldom all of it"),
            (DE, "What can we deduct?", "Three things in the new regime, sixteen in the old"),
            (NR, "We live abroad, or are moving back", "Often too much is deducted. A return brings it back")]),
        ("Work it out", [
            (CALC, "Old regime or new?", "Both, side by side"),
            (ADV, "How much advance tax, and by when?", "Four dates, and the interest if one is missed"),
            ("/calculators/capital-gains-tax/", "What is the tax on this gain?", "By what it is, and when you purchased it"),
            ("/calculators/property-sale/", "What is the tax on this property?", "Both ways, and what a house or bonds would save"),
            (DR, "We have missed a date", "What it costs, and what can still be filed")])]
    new = K.table(["", "Until March 2026", "Now"], [
        ("Gold bonds purchased on the exchange", "Nothing to pay at maturity", "The gain is taxed. Only those who subscribed at issue, and hold to maturity, still pay nothing"),
        ("Shares a company takes back", "The whole sum taxed as a dividend", "Taxed as a gain, after your cost"),
        ("Interest on money borrowed to invest", "Came off dividends, up to 20% of them", "Does not come off"),
        ("Return for a small business, no audit", "31 July", "31 August"),
        ("Correcting a return already filed", "To 31 December", "To 31 March, with a fee after December"),
        ("Tax collected on money sent abroad for study or treatment", "5% above ₹10 lakh a year", "2% above ₹10 lakh a year"),
        ("Purchasing property from somebody abroad", "The purchaser needed a tax deduction number", "A PAN is enough for a resident family, from 1 October 2026"),
        ("House rent allowance at half of basic pay", "Four cities", "Eight: Bengaluru, Hyderabad, Pune and Ahmedabad were added")], cls="tx-new")
    tb = K.table(["1961 Act", "2025 Act", "What it is"], [(a, b, L(u, t) if u else t) for a, b, t, u in T.SECTIONS], fit=True, cls="tx-old")
    find = ('<div class="tx-find" data-old><label for="old">Type the number you know</label><input id="old" type="search" autocomplete="off" placeholder="80C, 54EC, 112A"><div aria-live="polite" data-hit>'
            f'<p><b>80C</b> is now <b>section 123</b>. {L(DE + "section-80c/", "PF, PPF, ELSS, insurance")}</p></div>' + K.more(f"All {len(T.SECTIONS)} numbers", tb) + "</div>")
    body = (
        K.opening("Tax is mostly a matter of dates.", f"The next one is {day(d0)}, {what}. These pages are for tax year {T.YEAR}, the first under the Income-tax Act, 2025.", "question", HOME,
                  figure=K.year_line(T.ahead(6)))
        + K.section(K.answers(groups), "What is happening in your family?", "The short answer stands beside each. The page has the rest.", "families")
        + K.section(K.bars([(n, v, R(v)) for n, v in ways], 0), "₹1 lakh can owe ₹31,200, or nothing", "The same ₹1 lakh, received eight ways by someone in the 30% slab. With the 4% cess, before any surcharge.", "same", cls="tx-bars")
        + K.wide("What changed this year", new, "The first year of the Income-tax Act, 2025. Most rates stayed where they were. These did not.", "changed")
        + K.aside("The section you know has a new number", find, "Notices for years up to 2025-26 still carry the old ones.", "numbers")
        + sources("act", "fa", "memo", "portal", method="The next date is worked out each time the site is built. The department sometimes extends one; we change it here when it does.")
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
        ("Debt funds purchased since, unlisted bonds, market-linked debentures", "No time is long enough", S, S, "76 (50AA)"),
        ("Crypto", "Time does not count", "30%", "30%, and no loss comes off", "194 (115BBH)"),
        ("A PMS", "As if you held each share yourself", "The same", "The same", "")], cls="tx-rates",
        note="Before the 4% cess and any surcharge. Equity funds are those with at least 65% in listed Indian shares, and debt funds those with more than 65% in debt and money market paper. If you were given the investment or inherited it, the earlier owner’s time counts as yours.")
    both = [("₹3 lakh, on an equity fund", "Redeemed at 11 months", g["eq_short"], "Redeemed at 13 months", g["eq_long"]),
            ("₹6 lakh, on an equity fund held for years", "All of it in March", g["one_march"], "Half in March, half in April", g["two_marches"]),
            ("₹5 lakh, on gold", "Held for 23 months", g["gold_short"], "Held for 25 months", g["gold_long"]),
            ("₹3 lakh, on a debt fund held for three years", "Purchased in June 2023", g["debt_new"], "Purchased in June 2022", g["debt_old"]),
            ("₹9.2 lakh, on 100 grams of gold bonds, at maturity", "Purchased on the exchange", g["sgb"], "Subscribed at issue", 0)]
    two = K.table(["The gain", "One way", "Tax", "The other way", "Tax"], [(a, b, R(x), c, f"<b>{R(y)}</b>") for a, b, x, c, y in both], num=(2, 4), cls="tx-both", note="For someone in the 30% slab, with cess, no surcharge and no other gains in the year.")
    order = K.ledger([("Short gain", ("₹1,00,000", "₹1,00,000"), ""), ("Long gain", ("₹4,00,000", "₹4,00,000"), ""), ("₹2,00,000 loss used on", ("long gain", "short gain first"), ""),
                      ("Tax", (R(g["loss_last"]), R(g["loss_first"])), "total")], head=("", "One way", "The other"))
    late = K.bars([("Return filed by 31 July", g["on_time"], R(g["on_time"])), ("Return filed in August", g["too_late"], R(g["too_late"]))], 1)
    ask = [("Does the ₹12 lakh rebate cover a gain?", f"<p>No, and a gain can cost you the rebate. On a salary of ₹11 lakh there is no tax. Add a long-term equity gain of ₹3 lakh and the total passes ₹12 lakh: as the Act is worded, the year’s tax is {R(g['rebate_lost'])}, not {R(g['eq_long'])}. For 2025-26 the department’s own return form left such gains out of the ₹12 lakh, so check before you pay.</p>"),
           ("My mother has no other income. Does she pay?", f"Perhaps not. A resident can use the unused part of the ₹4 lakh exemption against gains. With the {R(T.EXEMPT)} added, a long-term equity gain of ₹5,25,000 is free of tax for her in the new regime. Someone who lives abroad cannot do this."),
           ("We have held these shares since before 2018.", "For equity shares and funds, the rise up to 31 January 2018 is not taxed. Your cost is what you paid, or the price on that day if it was higher, up to what you now receive."),
           ("The company took back our shares.", f"Since April 2026 that is a gain again. On ₹5 lakh received for listed shares that cost ₹2 lakh, held for three years, the tax is {R(g['buyback'])}. Promoters pay more."),
           ("What comes off the gain?", "Brokerage and the costs of the transfer. Securities transaction tax does not. Nor do 80C and the other deductions reduce a gain taxed at 12.5% or 20%."),
           ("One coin is up, another is down.", f"Each stands alone. A gain of ₹2 lakh on one and a loss of ₹1.5 lakh on another leaves tax on the whole ₹2 lakh: {R(g['coins'])}.")]
    body = (
        K.opening("How much of a gain goes in tax?", "Nothing, 12.5%, 20%, or your slab rate. What you held and for how long decides it, and so, sometimes, does the week you choose.", "answer", CG,
                  actions=K.say("Hello Aeterna, we may redeem ____. What would the tax be?", "Ask before you redeem"), meta=f"Tax year {T.YEAR}. Rates checked {T.CHECKED}.")
        + K.wide("Find what you hold", rates, "Four rates cover all of it. The line in yellow is the one most families use.", "rates")
        + K.wide("The same gain, two bills", two, "Nothing here is a trick. The law draws lines by date, and a family can stand on either side of most of them.", "both")
        + K.pair((f"The first {R(T.EXEMPT)}", ["Free of tax each year, for each person, on shares, equity funds, REITs and InvITs held for more than a year.", "One amount for all of them together. It is not one for each fund.", "What you do not use by 31 March is gone. It does not carry over.", "It does not apply to gold, property, bonds, or foreign and unlisted shares."]),
                 ("Losses", ["A loss on something held briefly comes off any gain.", "A loss on something held long comes off long-term gains only.", "Neither comes off salary, rent or business income.", "What is left waits for eight years, if the return was on time."]), "What brings the figure down", id="less")
        + K.aside("The order is worth money", f"<p>Two gains on shares and a loss, all in one year. A short-term loss may be set against either gain. Set against the one taxed at 20% first, it saves {R(g['loss_last'] - g['loss_first'])} more, because the long gain already has {R(T.EXEMPT)} free.</p>" + order, "The same three figures, used in a different order.")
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
        ("What catches people", "Two houses count instead of one only if the gain is ₹2 crore or less, and only once in a lifetime", "Not open if you own more than one other house that day. Another house purchased within two years undoes it", "Six months is short, and the interest is taxed"),
        (("A gain of ₹40 lakh", f"A flat for ₹30 lakh. Tax {R(1000000 * cess)}, not {R(4000000 * cess)}", f"Land for ₹60 lakh, a house for ₹45 lakh. Tax {R(1000000 * cess)}, not {R(4000000 * cess)}", f"₹40 lakh in bonds. Tax ₹0, not {R(4000000 * cess)}"), "tot")], cls="tx-ways",
        note="The house must be in India. What you have not spent by the date of your return goes into a Capital Gains Account at a bank before you file. All three are open to those who live abroad.")
    parts = [
        ("cost", "What counts as cost", "<p>The price, stamp duty and registration, and what you spent on improving it, not on repairs. Interest already claimed on a home loan does not count twice.[[For property from before April 2001 you may use its value on 1 April 2001 instead, up to the registered value of that day.]]</p>"),
        ("stamp", "When the registered value is higher than the price", "<p>If the value for stamp duty is more than 110% of the price, you are taxed on that value, whatever you were paid. For a price of ₹1 crore and a registered value of ₹1.08 crore, the price stands. At ₹1.15 crore, tax is worked out on ₹1.15 crore.[[If the agreement came before the deed and part of the price had come through the bank by then, the value on the day of the agreement may be used.]]</p>"),
        ("left", "When it was inherited or given", f"<p>What the earlier owner paid is your cost, and the years they held it count as yours. For the 20% way, the Act counts inflation only from the year it became your own, which often leaves 12.5% as the lower one. {L(GI, 'An inherited plot, worked out')}.</p>"),
        ("two", "When two people own it", "<p>Each reports a share of the gain, in the proportion they paid for it, and each has a separate ₹50 lakh limit for bonds. A name added to the deed out of affection, with no money behind it, does not split the gain.</p>"),
        ("soon", "When you held it for 24 months or less", "<p>The gain is added to your income and taxed at your slab rate. There is no 12.5%, no house relief and no bonds.</p>"),
        ("kept", "What the purchaser keeps back", f"<p>1% of the price or of the registered value, whichever is higher, once either reaches ₹50 lakh for the whole property. It is not a tax on top: it is counted in your return. If the owner lives abroad, far more is kept back, and on the whole price. {L(NR, 'What is deducted, and how to lower it')}.</p>")]
    body = (
        K.opening("12.5%, or 20% after inflation?", "Whichever is lower, if you live in India and the property was yours before 23 July 2024. For everyone else, and for everything purchased since, it is 12.5% of the gain.", "answer", PR,
                  meta=f"Tax year {T.YEAR}, for property held for more than 24 months. Checked {T.CHECKED}." + nav.when("/when/property-sold/", f" Is there a deed ahead? {L('/when/property-sold/', 'One flat, with its six dates')}"))
        + K.wide("Which one is lower for you", line, "The rise in price decides, not the size of the property.", "which")
        + K.section('<div class="tx-two"><div>' + led + f"</div><div><p>A flat purchased in 2010-11 for ₹20 lakh, with a price of ₹60 lakh now. It has gone up three times. The line for its year is {times(2010):.1f} times, so 20% after inflation is lower, by {R(a - b)}.</p><p>Had the price been ₹1 crore, five times the cost, 12.5% would have been the lower one.</p></div></div>", "The same flat, both ways")
        + K.wide("Three ways to pay less", ways, "Each asks for something. They can be used together on one property.", "relief")
        + K.reading(parts, title="What else changes the figure", id="more")
        + sources("act: sections 72, 73, 78, 82, 85, 86, 90, 197 and 393", "cii", method="Before any surcharge. Relief is worked out on the plain gain, as we read section 197(3).")
        + K.nexts(("/calculators/property-sale/", nav.name("/calculators/property-sale/"), "Your price, your year, your dates."), ("/learn/gain-on-a-house/", nav.name("/learn/gain-on-a-house/"), "When paying the tax is the better choice."),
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
    new, old = share()
    draw = K.figure(K.lines([("New regime", new, "main"), ("Old regime", old, "quiet")], [(0, "₹5 lakh"), (10, "₹15 lakh"), (20, "₹25 lakh"), (30, "₹35 lakh"), (45, "₹50 lakh")], lambda v: f"{v:.1f}%".replace(".0%", "%"), zero=True),
                    "Tax as a share of salary, if the only deduction is the standard one. The gap between the lines is what 80C, rent and the rest have to make up.", label="Tax as a share of salary from 5 lakh to 50 lakh: the new regime is lower at every salary when nothing else is deducted")
    rows = [(K.words(s), R(n), R(o), f"{R(d)}") for s, n, o, d in salaries()]
    at = K.table(["Salary", "New", "Old", "Old wins above"], rows, num=(1, 2, 3), fit=True, note="Tax below 60 on salary alone, with cess and surcharge. The last column is what you must deduct before the old regime is the lower one, to the nearest ₹5,000. It comes on top of the ₹50,000 standard deduction: 80C, health cover, rent, home-loan interest and NPS together.")
    ages = K.table(["Taxable income", "Below 60", "60 to 79", "80 and above"], [("Up to ₹2.5 lakh", "Nil", "Nil", "Nil"), ("₹2.5 lakh to ₹3 lakh", "5%", "Nil", "Nil"), ("₹3 lakh to ₹5 lakh", "5%", "5%", "Nil"), ("₹5 lakh to ₹10 lakh", "20%", "20%", "20%"), ("Above ₹10 lakh", "30%", "30%", "30%")], num=(1, 2, 3), fit=True)
    edge = K.table(["Taxable income", "Tax"], [(R(x), R(tax(otherIncome=x))) for x in (1200000, 1210000, 1250000, 1275000)], num=(1,), fit=True)
    sur = K.table(["Total income above", "New regime", "Old regime"], [("₹50 lakh", "10%", "10%"), ("₹1 crore", "15%", "15%"), ("₹2 crore", "25%", "25%"), ("₹5 crore", "25%", "37%")], num=(1, 2), fit=True)
    ask = [("Do senior citizens pay less?", f"In the old regime, yes. The first ₹3 lakh is free at 60, and ₹5 lakh at 80, for residents. The new regime has one set of slabs for every age. {L(DE, 'Two deductions')} are also larger after 60, and both need the old regime."),
           ("How do I choose the old regime?", "In the return, each year, if you have no business income. Someone with business income who leaves the new regime can come back to it once, and after that it is for good."),
           ("We live abroad. Is it the same?", f"The slabs are. The rebate is not for you, nor the higher limits by age, nor the use of an unused exemption against gains. {L(NR, 'Tax for those who live abroad')}."),
           ("Is a gain on funds in these slabs?", f"Mostly not. Gains on shares, equity funds, property and gold have their own rates, and the rebate does not cover them. {L(CG, 'The rate for each')}."),
           ("What is a tax year?", "1 April to 31 March, called by one name since April 2026. Tax year 2026-27 is what used to be financial year 2026-27 and assessment year 2027-28.")]
    body = (
        K.opening("What does this year’s income pay?", "In the new regime a resident pays nothing on income up to ₹12 lakh, or ₹12.75 lakh if it is salary. Above that, each slice pays its own rate. The whole is not taxed at the top one.", "answer", SL,
                  actions=f'<a class="act" href="{CALC}">Work out your own</a>', meta=f"Tax year {T.YEAR}. The Budget of 2026 left the slabs as they were. Checked {T.CHECKED}.")
        + K.section('<div class="tx-two"><div>' + led + f"</div><div><p>This is the new regime, which applies unless you choose the old one. It is the same at every age.</p><p>A salary of ₹25 lakh, less the ₹75,000 standard deduction, leaves ₹24.25 lakh to tax. Only the last ₹25,000 of it is taxed at 30%. The bill is {R(total * T.CESS)}, which is {total * T.CESS / 25000:.1f}% of the salary.</p></div></div>", "The new regime, slice by slice", id="new")
        + K.wide("Is the old regime worth it?", draw + at, "Only with large deductions, and the figure is larger than most people expect.", "which")
        + K.aside("The old regime, by age", ages + "<p>A resident with taxable income up to ₹5 lakh pays nothing here either, through a rebate of up to ₹12,500.</p>", "For residents. Someone living abroad has the first column at any age.")
        + K.section('<div class="tx-two"><div><h3>Just above ₹12 lakh</h3><p>The rebate is up to ₹60,000 and stops at ₹12 lakh. So that a small rise does not cost you ₹62,400, tax just above the line is held to the amount by which you crossed it, plus cess. The help ends at about ₹12.7 lakh.</p>' + edge
                    + '</div><div><h3>Above ₹50 lakh</h3><p>A surcharge is added to the tax, not to the income. On gains taxed at 12.5% or 20%, and on dividends, it never goes above 15%, and there is relief just above each line.</p>' + sur + "</div></div>", "Two lines worth knowing", id="lines", cls="tx-even")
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
    led = K.ledger([("Interest in the year", (R(d["interest"]),) * 3, ""), ("Tax it owes", tuple(R(x) for x in d["owed"]), ""), ("Kept back by the bank", (R(d["tds"]),) * 3, "less"),
                    ("Still to pay, or to come back", (f"{R(-left[0])} back", R(left[1]), R(left[2])), "total")], head=("", "No tax due", "20% slab", "30% slab"))
    tds = K.table(["What you are paid", "Kept back", "Once it passes, in a year"], [
        ("Interest from a bank or post office", "10%", "₹50,000, or ₹1,00,000 from the age of 60"), ("Interest on bonds, and from companies or anyone else", "10%", "₹10,000"), ("Dividends", "10%", "₹10,000"),
        ("A fund’s payout, if you chose the payout plan", "10%", "₹10,000"), ("Redeeming a fund, for a resident", "Nothing", "The tax is yours to pay"), ("Payouts from REITs and InvITs", "10%", "The first rupee"),
        ("Rent, when a family pays it", "2%", "₹50,000 in any month"), ("A life policy, on the part that is taxed", "2%", "₹1,00,000"), ("The price of a property", "1%", "₹50 lakh"), ("Crypto", "1%", "₹50,000 or ₹10,000, by who pays")],
        cls="tx-tds", note="For residents. Without your PAN it is 20%. Interest on government securities has nothing kept back, except on savings bonds such as the floating rate ones.")
    ask = [("Can we split deposits between banks?", "The limit applies to each bank, so less may be kept back. The tax does not change. All of it goes in your return."),
           ("Tax was kept back but does not show.", "Ask whoever paid you to correct their statement. Your return can only take credit for what has reached your PAN."),
           ("My deposit pays at the end. When is it taxed?", "The bank keeps tax back each year on the interest it adds, though you have not touched it. Report it year by year, or the figures will not match."),
           ("We borrowed to purchase the shares.", "Until March 2026 the interest could reduce your dividends, up to 20% of them. For income since April 2026 nothing comes off dividends or fund payouts."),
           ("Money sent abroad had tax collected.", "Above ₹10 lakh in a year the bank collects 2% for study or treatment and 20% for most other things, investing included. A tour package has 2% from the first rupee. Fees paid from an education loan have none. It is not a cost: it counts towards your own tax for the year."),
           ("Is a life policy’s money taxed?", "Not if the yearly premium stayed within 10% of the cover. For policies since April 2023, the premiums of all of them together must also be within ₹5 lakh a year. What is paid on a death is free of tax.")]
    body = (
        K.opening("The bank took 10%. Is that all of it?", "Seldom. Interest is taxed at your slab rate, and the 10% is only a first payment. In the 30% slab you owe twice as much again. If you owe nothing, all of it comes back.", "answer", ID,
                  meta=f"Tax year {T.YEAR}. Rates and limits checked {T.CHECKED}.")
        + K.section(led + '<p class="kt-fine">A deposit of ₹20 lakh at 7%, with cess, before surcharge. The slab is that of your other income.</p>', "One deposit, three families", "The bank keeps back the same sum from all of them.", "one")
        + K.statement(f"What is kept back is a payment towards the tax. {K.hl('It is not the tax.')}", "If ₹10,000 or more is left to pay for the year, it is due in four parts as advance tax, not with the return. A resident of 60 or more, with no business income, is excused from that.")
        + K.wide("What is kept back, and from what", tds, "The limit decides whether they deduct. It does not decide whether you owe.", "rates")
        + K.pair(("How interest is taxed", ["At your slab rate, from a bank, a bond, a company or a friend.", "In the old regime ₹10,000 of savings interest comes off. From 60, it is ₹50,000 of all bank and post office interest.", "PPF interest is free of tax. So is an NRE account’s, for someone living abroad."]),
                 ("How dividends are taxed", ["At your slab rate, from shares and from a fund’s payout plan alike.", "Nothing comes off them, not even interest on a loan.", "A REIT or InvIT payout has several parts: rent and interest at your slab, a dividend that may or may not be taxed, and your own capital coming back. Its yearly statement gives the split."]), "Two kinds of income, one slab")
        + K.aside("If you owe no tax at all", "<p>Give the bank a declaration, and it keeps nothing back. It is one form now, in place of 15G and 15H, under section 393(6). Give it in April, to each bank, each year.</p>"
                  "<p><b>From the age of 60</b> you may give it whenever your tax for the year comes to nothing.</p><p><b>Below 60</b> there is a second test: the interest and dividends themselves must be within the exemption, which is ₹4 lakh in the new regime.</p>"
                  "<p>If you missed it, the tax is not lost. File a return and it is refunded.</p>", "A false declaration is an offence, so do the sum first.")
        + K.section(K.qa(ask), "Questions behind the statement")
        + sources("act: sections 92, 93, 153, 393, 394 and Schedule II", "fa: borrowing to invest, tax collected on money sent abroad", method="The deposit is simple interest for one year at 7%, a round figure, not a rate on offer.")
        + K.nexts((ADV, "Advance tax calculator", "What is left to pay, by which date."), ("/learn/debt-funds-or-fixed-deposits/", nav.name("/learn/debt-funds-or-fixed-deposits/"), "Why the year the tax falls in matters."), (DE + "section-80ttb/", "Deposit interest from the age of 60", "₹50,000 off, in the old regime.")))
    put(urls, ID, f"TDS on FD interest and dividends {T.YEAR}: rates, limits", f"10% is kept back from bank interest above ₹50,000 a year, or ₹1,00,000 from the age of 60. What you still owe at each slab, and the declaration that stops it.", body)


# ================================================================ dates and returns
# Who opens it: somebody who has missed a date, or fears it. The worry: a penalty of unknown size. After a minute they know the size,
# in rupees, and that nearly everything can still be put right, at a price that rises each year.
def missed(tax_=100000, months_late=5):
    """what waiting costs on tax_ that was never paid: return due 31 July, filed and paid on 31 December. s.423, 424, 425, 428"""
    c = tax_ * .15 * .03 + tax_ * .45 * .03 + tax_ * .75 * .03 + tax_ * .01
    return dict(tax=tax_, defer=round(c), unpaid=round(tax_ * .01 * 9), late=round(tax_ * .01 * months_late), fee=5000, all=round(c + tax_ * .01 * (9 + months_late) + 5000))


def dates(urls):
    m, today, y = missed(), date.today(), 2026
    ahead = K.table(["By", "What", "More"], [(day(a), b, c) for a, b, c in T.ahead()], cls="tx-dates")
    # the life of one return, that of April 2025 to March 2026
    stops = [(date(y, 7, 31), "The return was due", "<p>31 August for a business without an audit. For those with an audit it was extended this year, to 21 November.</p>"),
             (date(y, 12, 31), "A late return", "<p>A fee of ₹5,000, or ₹1,000 if income is within ₹5 lakh, and interest of 1% a month on unpaid tax. Losses on investments can no longer be carried forward. A mistake in a return already filed can be corrected without a fee.</p>"),
             (date(y + 1, 3, 31), "A correction, with a fee", "<p>For a return that was filed. The same ₹5,000 or ₹1,000. It is new this year: until now, corrections ended in December.</p>")]
    for k, (pct, _) in enumerate(T.UPDATED):
        words = "<p>An updated return, for those who left income out or never filed. The tax and interest due, and a quarter more.</p>" if not k else f"<p>The tax and interest, and {pct}% more.</p>"
        stops.append((date(y + 2 + k, 3, 31), f"An updated return, {pct}% extra", words + (f"<p>On ₹1,00,000 of tax and interest, {R(1000 * pct)} on top.</p>" if k in (0, 3) else "") + ("<p>After this day the year is closed to you.</p>" if k == 3 else "")))
    now = next((i for i, s in enumerate(stops) if s[0] >= today), len(stops) - 1)
    steps = [dict(when=day(a), title=b, body=c, now=i == now) for i, (a, b, c) in enumerate(stops)]
    led = K.ledger([("Tax that was never paid", R(m["tax"]), ""), ("Interest for four missed instalments", R(m["defer"]), ""), ("Interest from April to December, 1% a month", R(m["unpaid"]), ""), ("Interest for the late return, 1% a month", R(m["late"]), ""), ("The late fee", R(m["fee"]), ""),
                    ("What waiting cost", R(m["all"]), "total")])
    inst = K.table(["By", "Paid so far", "Interest if you are short"], [("15 June", "15%", "3% of the gap"), ("15 September", "45%", "3% of the gap"), ("15 December", "75%", "3% of the gap"), ("15 March", "100%", "1% of the gap")], num=(1,), fit=True)
    ask = [("Must we file if no tax is due?", "Yes, if your income before deductions and before the reliefs for a house or bonds is above the exemption. An ordinarily resident person with an account or shares abroad must file whatever the income. And it is worth filing for a refund, or to carry a loss forward."),
           ("What can an updated return not do?", "It cannot lower your tax, claim a refund or make one larger. It can only add."),
           ("I made a gain in February. Have I missed instalments?", f"No. For gains and dividends that come late in the year, pay in the instalments left, or by 31 March, and no interest is charged for the earlier ones. {L(ADV, 'Work out yours')}."),
           ("Is the date ever extended?", "Often enough that people wait for it, and not often enough to rely on. An extended date for the return does not stop the interest on unpaid tax from April."),
           ("What should we have ready?", "The bank’s interest certificates, the yearly statement from each fund house or registrar, the gain on anything redeemed, and the annual information statement from the tax portal. Compare the last with your own papers before you file.")]
    if today <= date(2026, 12, 31):
        ask.insert(2, ("We have something abroad we never reported.", "There is a one-time scheme for small cases, and the tax portal says it closes on 31 December 2026. Assets up to ₹5 crore that came from income already taxed, or earned while you lived abroad, can be declared for a fee of ₹1 lakh. Get help this week."))
    d0, what = nav.next_dates(1)[0]
    body = (
        K.opening("What is due next, and what does it cost to be late?", f"Next is {day(d0)}, {what}. Nearly everything can be put right after its date, at a price that rises with each year.", "answer", DR,
                  meta=f"Dates from today on, for tax years 2025-26 and 2026-27. Checked {T.CHECKED}.")
        + K.wide("The dates ahead", ahead, "The department sometimes extends one. We change it here when it does.", "ahead")
        + K.spine(steps, "One return, and how long it can be put right", "The return for April 2025 to March 2026. The filled mark is where it stands today.", name="Last day for", id="late")
        + K.consequence("₹1,00,000 of tax, left until December.", "Nothing was paid in advance. The return was due on 31 July, and went in with the tax on 31 December.", led, "Interest under sections 423, 424 and 425, and the fee under section 428 (234A, 234B, 234C and 234F of the 1961 Act). Income above ₹5 lakh.", "cost")
        + K.aside("Tax is paid in four parts", inst + "<p>This is advance tax. It applies if ₹10,000 or more is left after what others keep back for you. A resident of 60 or more with no business income pays with the return instead.</p>", "12% by June and 36% by September are enough to avoid interest.")
        + K.section(K.qa(ask), "Before you file")
        + sources("act: sections 111, 121, 263, 267, 404 to 408 and 423 to 428", "fa: sections 5, 66 and 68, and the scheme for assets abroad", "portal: closing date of the scheme for assets abroad", method="The updated return dates are 12, 24, 36 and 48 months after the year that follows the tax year. The interest is worked out month by month from the sections shown.")
        + K.nexts((ADV, "Advance tax calculator", "Your own four figures."), (ID, "Interest, dividends and TDS", "What has been paid for you already."), (HOME, "What is happening in your family?", "The page for each case.")))
    put(urls, DR, f"Income tax return dates {T.YEAR}, and what delay costs", f"Every date to March 2028, how long a return can still be corrected, and the bill for waiting: {R(m['all'])} on ₹1,00,000 of tax left until December.", body)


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
