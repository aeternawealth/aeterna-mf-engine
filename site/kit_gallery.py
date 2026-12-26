"""/kit/: every piece of the kit with content like the real thing. Built only with KIT=1; never linked, never in the sitemap.

    KIT=1 python3 site/build_site.py && python3 -m http.server 8130 -d site/dist   ->  http://localhost:8130/kit/

Read the code beside the page: each block is a working example of the call. The family, its sums and its funds are made up."""
import json
import random
from datetime import date
from pathlib import Path

import kit as K
import nav

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = "Made-up figures, to show the piece."


def build(B, urls):
    e = nav.link
    b = ""
    # ---------------------------------------------------------------- the five openings
    b += K.opening("A flat has been sold.", "Keep the tax aside first. It falls due on the next advance tax date, and nothing else is urgent. The rest of the money can wait somewhere safe while you decide.",
                   "said", "/when/property-sold/", actions=K.say("Hello Aeterna, we have sold a flat and would like to know what comes first.", "Tell us what has happened") + e("/calculators/property-sale/", "Work out the tax"),
                   slips=[K.slip("Papa’s flat is sold. The money came today, all of it, into the savings account"), K.slip("Tax?? By when", "note"), K.slip("The bank has called twice about a plan", "msg"), K.slip("Sale deed, 14 March. Original in the steel almirah", "stub")])
    b += K.section(K.act_by("Today", "Keep the sale deed and the purchase deed together", "You will need both, and the bills for any work on the flat.")
                   + K.act_by(date(2027, 3, 15), "Pay the last instalment of advance tax", "The gain on the flat counts as this year’s income. Set the sum aside today, in a liquid fund or a separate account.", e("/income-tax/advance-tax-calculator/", "Work out the instalment")))
    b += K.spine([dict(when="This week", title="Put the money where it can wait", now=True, body="<p>A savings account pays little and tempts everyone who can see the balance. A liquid fund or a short deposit holds it while you decide. Keep the tax apart from the rest.</p>"),
                  dict(when="By 15 March", title="Work out the tax", body="<p>The gain is the price you received, less what the flat cost and what you spent on improving it.</p>" + K.ledger([("Price received", "₹1,40,00,000"), ("Purchase in 2011", "₹52,00,000", "less"), ("Improvements, with bills", "₹8,00,000", "less"), ("Gain", "₹80,00,000", "sum"), ("Tax at 12.5%, before cess", "₹10,00,000", "total")]) + "<p>" + K.on_path("/calculators/property-sale/", "/when/property-sold/", 2, "Work out your own") + "</p>"),
                  dict(when="Within six months", title="Decide where the gain goes", body="<p>Two ways keep some or all of the gain from tax. They can be used together.</p>",
                       ways=[("Bonds named in the Act", "<p>Up to a fixed sum, locked for five years, at a modest rate.</p>"), ("Another house", "<p>Purchased or built within the time the law gives, in your own name.</p>")]),
                  dict(when="After that", title="Give every rupee a job", body="<p>What is left goes into three parts: money kept ready, money with a date, and money for the years ahead.</p>")],
                 "In this order, by these dates.", "Most of the worry is about doing everything at once. Only two of these have a last date.",
                 rail="<div><h4>Papers to find</h4><ul><li>Purchase deed</li><li>Bills for improvements</li><li>The buyer’s TDS certificate</li></ul></div>".replace("buyer", "purchaser"))
    b += K.consequence("One flat, three choices, three tax bills.", "The gain is the same. What changes is whether it is reinvested, and by when.",
                       K.bars([("Nothing reinvested", 1000000, "₹10,00,000"), ("₹50 lakh into bonds within six months", 375000, "₹3,75,000"), ("Another house within the time allowed", 0, "₹0")], mark=2), SAMPLE + " Before surcharge and cess.")
    b += K.wide("One flat, four ways", K.ledger([("Gain", ("₹1,40,00,000", "₹90,00,000", "₹40,00,000", "₹0"), ""), ("Bonds, locked for five years", ("₹0", "₹50,00,000", "₹50,00,000", "₹0"), ""), ("Tax", ("₹21,21,860", "₹13,74,360", "₹5,91,240", "₹0"), "total")], head=("", "Pay it", "Bonds", "A house", "Both")))
    b += K.pair(("What we do", ["Work out the tax, and the last date for each choice.", "Say where the money waits, and for how long.", "Write the page that gives every rupee a job."]),
                ("What your CA or lawyer does", ["Files the return that reports the sale.", "Checks the title and the deed.", "Answers any letter from the department."]), "Who does what")
    b += K.nexts(("/calculators/property-sale/", "What is the tax, and what does reinvesting save?", "Put in your own dates and prices."), ("/learn/gain-on-a-house/", "Why there are two ways out", "And who can use each."), ("/when/money-in-the-bank/", "What to do with the rest", "Now that the tax is set aside."))

    # question
    b += K.opening("Can this money be locked in for years?", "That is the first question for an alternative investment fund. If the answer is yes, an AIF can reach what a mutual fund cannot: private companies, private credit and property.", "question", "/invest/aifs/",
                   actions=K.say("Hello Aeterna, we are looking at an AIF.", "Ask us about AIFs"), facts=[("Least amount", "₹1 crore, for most investors"), ("Usual life", "5 to 10 years"), ("Money goes in", "In instalments, when called")])
    b += K.wide("You pay in for four years, and wait for the rest", K.figure(K.flows([(f"Year {i + 1}", a, z) for i, (a, z) in enumerate(((25, 0), (30, 0), (30, 5), (15, 10), (0, 30), (0, 45), (0, 50), (0, 25)))], mark=2, note="<b>In year three</b> a large payment falls due before much has come back. Keep that money somewhere safe and ready."),
                "₹1 crore promised to one fund, in ₹ lakh. It is not paid on one day, and it does not come back on one day.", data=K.table(("Year", "You pay in", "You get back"), [(1, 25, 0), (2, 30, 0), (3, 30, 5), (4, 15, 10), (5, 0, 30), (6, 0, 45), (7, 0, 50), (8, 0, 25)], num=(1, 2), fit=True)), SAMPLE)
    b += K.pair(("It fits when", ["This is money you will not need for ten years.", "The rest of the family’s page is already in order.", "You can meet an instalment at ten days’ notice."]), ("It does not when", ["A house, a wedding or a fee falls inside those years.", "This would be more than a fifth of what you own.", "You need to know its value every day."]), "Who it suits")
    b += K.statement("A manager’s last fund returned " + K.hl("61 paise in cash") + " for every rupee it says it earned.", "Ask for the cash figure, not the value on paper. " + SAMPLE)
    b += K.aside("What we check before we bring one to you", K.table(("What", "Why it matters"), [("Cash returned by earlier funds", "Values on paper are the manager’s own estimate."), ("The fee, in rupees, in a good year and a bad one", "The profit share is taken only above a set return."), ("What happens if the fund runs late", "Many ask for one or two more years.")]), "We say no to most of them.")

    # finding
    r = random.Random(7)
    marks = [("A+", f"Flexi Cap Fund {i + 1}", "#") if i < 4 else ("A", f"Flexi Cap Fund {i + 1}", "#") if i < 11 else ("B", f"Flexi Cap Fund {i + 1}", "#") if i < 26 else ("C", f"Flexi Cap Fund {i + 1}", "#") for i in range(37)]
    b += K.opening("We rate 11 of 37 flexi cap funds A or A+.", "Flexi cap funds may hold companies of any size. The manager decides, so the difference between two of them is mostly the manager.", "finding", "/mutual-funds/flexi-cap/",
                   figure=K.find_box("Type your fund, for example 21") + K.strip(marks, words="funds"), facts=[("Compared with", "Nifty 500, dividends included"), ("Data to", "24 December 2026")])
    b += K.section(K.figures([("26 of 37", "ahead of the index over three years, after costs"), ("14.3%", "a year, the typical fund over three years"), ("−18.8%", "the typical deepest fall"), ("₹4.4 lakh", "between the strongest and the weakest, on ₹10 lakh over three years")], SAMPLE))
    pts = []
    for g, kinds, n, mu in (("Equity", ("Large cap", "Flexi cap", "Mid cap", "Small cap"), 150, 14.5), ("Hybrid", ("Aggressive hybrid", "Balanced advantage"), 50, 9), ("Debt", ("Corporate bond", "Gilt"), 40, 2.4)):
        for i in range(n):
            z = r.gauss(0, 1)
            pts.append(dict(name=f"{(k := r.choice(kinds))} Fund {i + 1}", url="#", tier="A+" if z > 1.3 else "A" if z > .6 else "C" if z < -.7 else "B", group=g, kind=k, x=max(.4, r.gauss(mu, mu / 9)), y=(z * 3.1 + 1 if g == "Equity" else z * 1.2, z * 5 + r.gauss(0, 4) if g == "Equity" else z * 2 + r.gauss(0, 1))))
    b += K.wide("Every fund on one chart", K.scatter(pts, ("How much it swings in a year", "%"), [("3 years", "ahead of its index, points a year"), ("1 year", "ahead of its index, points")], note=SAMPLE), "Each dot is a fund. Its colour is our rating.")
    n5 = json.load(open(ROOT / "data" / "manual" / "nifty500_tri_monthly.json")); v5 = [v / n5["v"][59] * 10000 for v in n5["v"][59:]]   # from December 1999
    yr = {m: str(1999 + (m + 11) // 12) for _, m, _, _ in K.deep_falls(v5, .2)}
    b += K.wide("Every big fall since 2000, and the climb back", K.figure(K.falls(v5, [(m, str(2000 + m // 12)) for m in range(1, len(v5), 60)], K.words, "Nifty 500", .2, yr), "₹10,000 put into India’s 500 largest companies in December 1999, dividends included. Yellow is the time spent below the old high.", data=K.table(["Lowest in", "Fall", "Time going down", "Time coming back"], [[yr[l], f"−{d * 100:.0f}%", K._span(l - a), K._span(e - l) if e else "not yet"] for a, l, e, d in K.deep_falls(v5, .2)], num=(1, 2, 3))))
    fund, idx = [100.0], [100.0]
    for i in range(84):
        m = r.gauss(.011, .04)
        idx.append(idx[-1] * (1 + m))
        fund.append(fund[-1] * (1 + m + r.gauss(.0022, .008)))
    b += K.wide("What ₹10,000 became", K.figure(K.lines([("This fund", [v * 100 for v in fund], "main"), ("Its index", [v * 100 for v in idx], "quiet")], [(0, "2020"), (24, "2022"), (48, "2024"), (72, "2026")], K.inr, mark=(48, "The lead was made here")), "Seven years, dividends included."), SAMPLE)

    # answer: a guide
    b += K.opening("How many mutual funds are enough?", "For most families, three to five. After the fifth, the next fund mostly holds " + K.hl("companies you already own") + ".", "answer", "/learn/how-many-mutual-funds-should-i-own/", meta="Updated 24 December 2026. Rests on 326 funds. Seven minutes.",
                   figure=K.figure(K.bars([("The second fund", 61, "61%"), ("The third", 44, "44%"), ("The fourth", 36, "36%"), ("The fifth", 31, "31%"), ("The sixth", 26, "26%")], mark=4), "How much of each new fund is companies that the others do not hold."))
    b += K.reading([("why", "Why the next one adds so little", "<p>There are about 750 listed companies a large fund can hold in size.[[The top 750 by market value, from AMFI’s list of June 2026. A fund may hold others, in small amounts.]] Every flexi cap fund chooses from the same shelf, and most choose the same forty names first.</p><p>So the second fund changes your portfolio, the third changes it a little, and the ninth changes the number of statements you receive.</p>"),
                    ("family", "In a family’s figures", "<p>The Rao family held seventeen funds. We laid them side by side and counted the companies.[[Made up, as every family on this site is. The method is the one we use in a review.]]</p>" + K.ledger([("Funds held", "17"), ("Companies in all of them together", "412"), ("Held by six funds or more", "58"), ("Share of the money in those 58", "71%", "total")], "What seventeen funds came to") + "<p>Six funds would have held the same companies in nearly the same amounts.</p>"),
                    ("exception", "When more is right", "<p>When the money has different dates. The fund for a fee in 2030 is not the fund for retirement, and it should not be counted with it.</p>" + K.table(("The money", "How many", "Of what kind"), [("Kept ready", "1", "Liquid"), ("With a date", "1 or 2", "Bond funds that end near the date"), ("For the years ahead", "3 to 5", "Equity, from different fund houses")])),
                    ("wrong", "Where we could be wrong", "<p>We count companies, not how alike they behave. Two funds with different companies in the same industry still fall together.</p>")])
    b += K.sources([("SEBI circular on scheme categories", "https://www.sebi.gov.in/", "read 24 December 2026"), ("Fund houses’ monthly portfolios", nav.PAGES and "/editorial-policy/", "November 2026")], [("24 December 2026", "First published in this form.")], "Each month we read every fund’s portfolio and count the overlap, by weight, between funds of the same kind.")

    # tax rule
    b += K.section(K.plate("₹1,25,000", "of long-term gain on equity, free of tax, each tax year, for each person.", [("Who", "Everyone, resident or not"), ("Which regime", "Both"), ("Last date", "31 March, and it cannot be carried over"), ("Section", "198 of the 2025 Act, 112A of the 1961 Act")], "24 December 2026", ("Income-tax Act, 2025", "https://www.incometax.gov.in/")), "A rule plate")
    b += K.wide("What falls due this tax year", K.figure(K.year_line([(date(2026, 6, 15), "Advance tax", "15% paid by this day"), (date(2026, 9, 15), "Advance tax", "45% by this day"), (date(2026, 12, 15), "Advance tax", "75% by this day"), (date(2027, 3, 15), "Advance tax", "All of it by this day"), (date(2027, 3, 31), "The year ends", "Last day for the ₹1,25,000")], date(2026, 4, 1), date(2027, 3, 31)), label="The tax year from April to March with five dates"))
    # contents with answers
    b += K.section(K.answers([("Putting money in", [("/learn/how-to-choose-a-mutual-fund/", "How do you choose a mutual fund?", "by what it does in a bad year"), ("/learn/sip-vs-lump-sum/", "All at once, or month by month?", "at once, 213 of 371 times"), ("/learn/debt-funds-or-fixed-deposits/", "Where should three-year money sit?", "not in shares")]),
                              ("Taking money out", [("/learn/stp-and-swp/", "How do savings become a monthly income?", "from the liquid part first"), ("/learn/mutual-fund-exit-load/", "What does it cost to leave a fund?", "often 1%, for a year")])]), "What are you trying to do?", "Each question with its answer beside it. Open one for the reason.")
    b += K.section(K.rows([("/calculators/sip/", "What could a monthly amount become?", "₹10,000 a month, fifteen years, and a range in place of a promise."), ("/calculators/goal/", "How much a month for a date?", "The sum, the date, and what to put aside.")]), "Rows of links", shape="rows")
    b += K.section(K.table(("Instrument", "Held a short time", "Held longer"), [("Equity funds", "20%, up to 12 months", "12.5% above ₹1,25,000 a year"), ("Listed bonds", "At your slab, up to 12 months", "12.5%"), (("Deposits", "At your slab", "At your slab"), "sep"), (("Gold", "At your slab, up to 24 months", "12.5%"), "me")], note="Tax year 2026-27, before surcharge and cess. The yellow row is the one this page is about."), "A table that folds on a phone")
    b += K.sheet("The family’s investments", K.table(("Holding", "Value", "Rating", "Marked"), [("Flexi Cap Fund 1", "₹9,30,000", "A+", "Add" + K.ref(1)), ("Mid Cap Fund 1", "₹5,40,000", "A", "Keep"), ("Large Cap Fund 2", "₹6,00,000", "C", K.hl("Review") + K.ref(2)), ("Hybrid Fund 1", "₹2,50,000", "B", "Keep. No nominee is recorded." + K.ref(3))], num=(1,)),
                 ["Two folios of the same fund became one. New money for the years ahead goes here.", "Redeemed in two parts, March and April, because the tax year ends on 31 March.", "One form, filled in online. It takes ten minutes and saves a family months."], "₹23,20,000", "Page 1 of 10. A made-up family.", heading="The first page", line="It is meant to be read aloud at a table.")
    # calculator
    P, N, R = 25000, 15, 11
    i = (1 + R / 100) ** (1 / 12) - 1
    fv = P * ((1 + i) ** (N * 12) - 1) / i * (1 + i)
    b += K.opening("What could a monthly amount become?", "Choose a return you could live with being wrong about. Nobody can promise one.", "tool", "/calculators/sip/")
    b += K.calc("kit-sip", [K.field("m", "Each month", P, 500, 1000000), K.field("y", "For", N, 1, 40, "years"), K.field("r", "Return a year", R, 2, 13, "pct", .5), K.choice("up", "Raise it each year?", [("0", "No"), ("5", "By 5%"), ("10", "By 10%")], "0")],
                f'{K.out("m", K.inr(P))} a month for {K.out("y", str(N))} years could become about <mark>{K.out("fv", K.words(fv))}</mark>. Of that, {K.out("own", K.words(P * N * 12))} is your own.', K.words(fv),
                K.ledger([("What you put in", K.out("own2", K.inr(P * N * 12))), ("What it could earn", K.out("gain", K.inr(fv - P * N * 12))), ("In all", K.out("all", K.inr(fv)), "total"), ("In today’s money, if prices rise 6% a year", K.out("real", K.inr(fv / 1.06 ** N)))], "The working"),
                K.figure("<div data-draw>" + K.range_band([0] + [P * 12 * k * (1.02 ** (k / 2)) for k in range(1, N + 1)], [0] + [P * 12 * k * (1.12556 ** (k / 2)) for k in range(1, N + 1)], [0] + [P * 12 * k * (1.165 ** (k / 2)) for k in range(1, N + 1)], [(0, "Today"), (5, "5 years"), (10, "10"), (15, "15")], lambda v: K.words(v).replace("₹0", "0"), ("one in ten did worse", "typical", "one in ten did better"), low=True) + "</div>", label="The range of outcomes over fifteen years"),
                "tax and exit load", ask=("Ask us about this", f"Hello Aeterna, we can put aside {K.inr(P)} a month for {N} years. Where should it go?"))
    b += "<div class=wrap>" + K.more("Year by year", K.table(("Year", "Put in", "Could be"), [(k, K.inr(P * 12 * k), K.inr(P * ((1 + i) ** (k * 12) - 1) / i * (1 + i))) for k in (1, 5, 10, 15)], num=(1, 2), fit=True)) + "</div>"
    b += K.section(K.qa([("Does a longer time always help?", "It narrows the range of what has happened. It has never removed the chance of a poor one."), ("Why does the page not promise 12%?", "Because no one can. Move the slider and see how much of the answer it decides."), ("What if we stop for a year?", "The money already there keeps working. The final sum falls by more than the missed amounts.")]), "Questions people ask")
    b += '<script>addEventListener("DOMContentLoaded",function(){KT.calc("kit-sip",function(v){var i=Math.pow(1+v.r/100,1/12)-1,f=0,own=0,m=v.m;for(var k=0;k<v.y*12;k++){if(k&&k%12===0)m*=1+v.up/100;f=(f+m)*(1+i);own+=m}return{out:{m:KT.inr(v.m),y:String(v.y),fv:KT.words(f),own:KT.words(own),own2:KT.inr(own),gain:KT.inr(f-own),all:KT.inr(f),real:KT.inr(f/Math.pow(1.06,v.y))},short:KT.words(f),ask:"Hello Aeterna, we can put aside "+KT.inr(v.m)+" a month for "+v.y+" years. Where should it go?"}})})</script>'
    B.write("/kit/", B.page("The kit", "Every piece of the kit.", "/kit/", b).replace('content="index,follow,max-snippet:-1,max-image-preview:large"', 'content="noindex,nofollow"'))
