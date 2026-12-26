"""The firm's own pages (Jan 2027): what we do, your review, bonds, AIFs, about, contact, how we rate, disclosures, the
policies; and the reading pages: guides and calculators. All in the pattern of site/records.py: the answer first, then a
question on the left and its answer on the right. The firm speaks as "we"; no one is named or pictured."""
import json

import records as RC
from records import crumbs, facts, sect

WA_TALK = "Hello Aeterna, we would like to talk about our family's investments."
WA_REVIEW = "Hello Aeterna, we would like a written review of our family's mutual funds."


def lead(t):
    return f'<p class="rs-l">{t}</p>'


def para(*t):
    return '<div class="tx">' + "".join(x if x.startswith("<") else f"<p>{x}</p>" for x in t) + "</div>"


def ul(*t):
    return '<ul class="pl">' + "".join(f"<li>{x}</li>" for x in t) + "</ul>"


def tab(head, rows):
    """plain table; the first column is the row's name"""
    h = "".join(f'<th scope="col">{x}</th>' for x in head)
    r = "".join("<tr>" + "".join((f'<th scope="row">{c}</th>' if i == 0 else f"<td>{c}</td>") for i, c in enumerate(x)) + "</tr>" for x in rows)
    return f'<table class="rt words{" four" if len(head) > 3 else ""}"><thead><tr>{h}</tr></thead><tbody>{r}</tbody></table>'


def opening(h1, say, crumb=(), extra=""):
    return f'<div class="wrap ro">{crumbs(crumb) if crumb else ""}<h1>{h1}</h1><p class="ro-a">{say}</p>{extra}</div>'


def go(B, text, label, more=""):
    return f'<p class="ro-go"><a class="act" href="{B.e(B.wa_link(text))}" target="_blank" rel="noopener">{label}</a>{more}</p>'


def put(B, urls, path, title, desc, body, name, pr="0.7", parent=(), ld=()):
    B.write(path, B.page(title + " | Aeterna Wealth", desc, path, body, ld=(B.crumbs_ld([("Home", "/"), *parent, (name, path)]), *ld)))
    urls.append((path, "monthly", pr))


# ------------------------------------------------------------------ what we do
def what_we_do(B, urls):
    body = opening("Everything a family holds, looked after by one team.", "We put it on one page, give every rupee a job, and then look after it all year. Mutual funds come first. The rest comes in when the sum and the purpose call for it.")
    body += sect("Mutual funds", lead("For almost every family, this is most of the page.") + para(
        "We rate every active fund against its index and against its own kind, after costs. New money goes only to funds rated A+ or A, one fund from each fund house, so that no single house decides your outcome.",
        "Then we check every fund you hold each month. A fund that slips is not dropped in a panic: we look at how long you have held it, what the tax would be, and which dates make it smaller.",
        '<p><a href="/mutual-funds/">Look up a fund</a></p>'), id_="funds", note="From ₹500 a month.")
    body += sect("PMS", lead("A manager runs a portfolio of shares in your own name.") + para(
        "It makes sense when it does something your funds do not. We read what managers report each month, measure each strategy after its fees, and arrange the few that fit.", '<p><a href="/pms/">PMS research</a></p>'), id_="pms", note="From ₹50 lakh, SEBI’s minimum.")
    body += sect("AIFs", lead("Private companies, private credit, property, and strategies a mutual fund cannot run.") + para(
        "The money is usually locked in for years and is asked for in instalments. We arrange it, track what has been paid in, and keep the next instalment ready.", '<p><a href="/aif/">How AIFs work</a></p>'), id_="aifs", note="From ₹1 crore for most investors.")
    body += sect("Bonds", lead("Known interest, and the money back on a known date.") + para(
        "For college fees, a house, or income to live on. We set out the interest, the date, the risk and the tax before you decide.", '<p><a href="/invest/bonds/">How we use bonds</a></p>'), id_="bonds", note="From about ₹10,000 for many listed bonds.")
    body += sect("Deposits, PPF and the rest", para("They stay where they are. We put them on your page and watch the dates, because a page without them is not the whole picture. We earn nothing on these."), id_="rest")
    body += sect("Tax", lead("The same change can cost ₹15,875 or nothing. Often only the dates differ.") + para(
        "Before anything is redeemed, we work out the tax on it, purchase by purchase. Near the end of March we look at what gain can be taken free of tax that year.", '<p><a href="/income-tax/">Tax pages and calculators</a></p>'), id_="tax")
    body += sect("What we do not do", ul("Tips on single shares.", "Insurance policies sold as investments.", "Anything you have not agreed to. An order is placed only when you say yes.", "Hold your money. It goes from your bank to the fund house, in your own name."))
    put(B, urls, "/invest/", "What we do: funds, PMS, AIFs, bonds and the tax on them", "One team for a family's mutual funds, PMS, AIFs, bonds and the tax across them: arranged for a purpose, checked every month, changed only with your yes.", body, "What we do", "0.9")


def review(B, urls):
    rows = [("Flexi Cap Fund 1", "₹9,30,000", "A+", "Add", "New money goes here each month."), ("Mid Cap Fund 1", "₹5,40,000", "A", "Keep", "Ahead of its index over three years."),
            ("Small Cap Fund 1", "₹3,60,000", "B", "Keep", "Held. It gets no new money."), ("Large Cap Fund 2", "₹6,00,000", "C", "Review", "Redeem in two parts, March and April, so that no tax falls due."),
            ("Hybrid Fund 1", "₹2,50,000", "B", "Keep", "Held. No nominee is recorded: fill it in."), ("Tax Saver Fund 1", "₹1,80,000", "B", "Keep", "Locked in until February 2028. Look again then."),
            ("Corporate Bond Fund 1", "₹4,50,000", "A", "Keep", "It suits money needed in 2030.")]
    tr = "".join(f'<tr><th scope="row"><a>{n}</a><small>{w}</small></th><td class="ph">{v}</td><td class="t">{RC.tick_label(t)}</td><td class="t"><b>{m}</b></td></tr>' for n, v, t, m, w in rows).replace("<a>", "").replace("</a>", "")
    sample = ('<table class="lt rv"><thead><tr><th scope="col">Holding</th><th scope="col" class="ph">Value</th><th scope="col" class="t">Rating</th><th scope="col" class="t">Marked</th></tr></thead><tbody>' + tr + "</tbody></table>"
              '<p class="rs-n">A made-up family’s mutual funds, ₹33,10,000 in all. Funds are numbered, not named.</p>')
    body = opening("Your family’s investments, reviewed in writing.", "Send us the statement that lists every mutual fund in your name. Our team reads every fund and every purchase, and writes down what to keep, what to change, and when. There is no charge.",
                   extra=go(B, WA_REVIEW, "Ask for a review", '<a href="#statement">How to get the statement</a>'))
    body += sect("What the first page looks like", sample, note="Each fund carries a mark, and each mark carries its reason.")
    body += sect("What the tax page looks like", lead("Large Cap Fund 2 has ₹2,10,000 of gain in it. Only the dates change.") + tab(("", "Tax"), (("Redeem it all today", "₹15,875"), ("Redeem it all on 13 March, when every unit is a year old", "₹10,625"), ("Part before 31 March, the rest after", "₹0"))).replace("rt words", "rt fig")
                 + '<p class="rs-n">₹70,000 of the gain is on units not yet a year old, taxed at 20%. The rest is taxed at 12.5%, after the first ₹1,25,000 of each tax year. Before the 4% cess, and with no other gains in either year.</p>')
    body += sect("What we look at", ul("Each fund against its index and its own kind, after costs.", "Each purchase: what is long-term, what is not yet, and the date that changes.", "Two funds that do the same job.", "How much sits with one fund house.", "Nominees, KYC, and folios that should be joined.", "What the money is for, and when you will need it."))
    body += sect("How to get the statement", '<ol class="st"><li>Open <a href="https://www.camsonline.com/Investors/Statements/Consolidated-Account-Statement" target="_blank" rel="noopener">camsonline.com</a> and choose the CAMS + KFintech consolidated statement.</li>'
                 "<li>Choose “Detailed”, from the beginning to today, with zero-balance folios left out.</li><li>Enter the email your funds are registered with, your PAN, and a password you make up.</li><li>It reaches your email within minutes. Send it to us on WhatsApp or by email, and the password separately.</li></ol>"
                 '<p class="rs-n">Each person in the family asks for their own. For shares, bonds, a PMS or an AIF, send the last statement you have.</p>', id_="statement", note="It is called a CAS, a consolidated account statement. It is free.")
    body += sect("What happens to it", para(f'It is opened only to write your review. It is not shared, and your PAN is masked on every page we send. If you do not become a client, we delete it within 30 days. We never ask for a bank password, a card number or an OTP. <a href="/privacy/">Privacy</a>'))
    body += sect("And then?", para("We go through it together, on a call or in person. Act on all of it, part of it or none of it. If you would like us to look after it from then on, we do, and the page is written again each June and December.", "Fund houses pay us a commission on Regular plans, included in each fund’s expense ratio. You pay us no separate fee."))
    put(B, urls, "/invest/portfolio-review/", "A written review of your family's mutual funds", "Send your family's consolidated statement. We review every fund against its index, work out the tax on every purchase, and write down what to keep, what to change and when. No charge.", body, "Your review", "0.9", (("What we do", "/invest/"),))


def bonds(B, urls):
    body = opening("A bond is money with a date on it.", "It pays a known rate of interest and returns the money on a known day, if the borrower pays. That makes it right for a fee, a house, or income to live on.", (("What we do", "/invest/"),),
                   go(B, "Hello Aeterna, we would like to talk about bonds.", "Ask us about bonds"))
    body += sect("Who borrows?", tab(("Borrower", "What to know"), (("The Government of India", "The lowest risk of not being paid. Also open to you directly, at RBI Retail Direct."), ("State governments", "A little more interest than the Government of India."),
                                                                     ("Companies owned by the government", "Higher interest; the price moves with rates like any other."), ("Private companies and lenders", "The most interest, and the only group where the borrower’s health is the main question. Look at the rating, and at why the interest is high."))))
    body += sect("What can go wrong?", ul("<b>The borrower does not pay.</b> A rating is an opinion and can be cut. We spread the money across borrowers.", "<b>You need the money early.</b> When interest rates rise, prices fall, and longer bonds fall more. Matching the date to the need removes most of this.", "<b>No one wants to purchase it from you.</b> Many company bonds trade rarely. Plan to hold to the end."))
    body += sect("How is it taxed?", tab(("What you receive", "Tax"), (("Interest", "Added to your income, at your slab"), ("Gain on a listed bond, held over 12 months", "12.5%"), ("Gain on a listed bond, held 12 months or less", "At your slab"), ("Gain on an unlisted bond or a market-linked debenture", "At your slab, however long you hold it")))
                 + '<p class="rs-n">Tax year 2026-27, before surcharge and the 4% cess.</p>')
    body += sect("A bond or a debt fund?", para("A bond gives you a date and a rate if you hold it to the end. A debt fund spreads the money over many borrowers and can be redeemed on any working day, but it promises neither. For one known date we lean to bonds; for money that may be needed any time, to funds."))
    body += sect("What do we do?", para("You tell us the date and the sum. We set out the borrower, the rating, the interest dates, what you receive in hand after tax, and what we earn on it. The bond is held in your own demat account. We put its dates on your page, and ask you what the money is for before it returns."))
    put(B, urls, "/invest/bonds/", "Bonds in India: how they work, the risks and the tax", "What a bond pays, who borrows, what can go wrong, how interest and gains are taxed in 2026-27, and when a bond fits better than a debt fund.", body, "Bonds", "0.8", (("What we do", "/invest/"),))


def aif(B, urls):
    body = opening("Can this money be locked in for years?", "That is the first question for an alternative investment fund. If the answer is yes, an AIF can reach what a mutual fund cannot: private companies, private credit, property, and long-short strategies.", (), go(B, "Hello Aeterna, we would like to talk about AIFs.", "Ask us about AIFs"))
    body += sect("The three kinds", tab(("SEBI’s category", "What it does", "How long"), (("I", "Young companies, small businesses, infrastructure", "Usually 7 to 10 years"), ("II", "Private equity, private credit, property. The largest group", "Usually 5 to 8 years"), ("III", "Listed shares with more freedom: long-short, derivatives, borrowing", "Often open; some lock in"))))
    body += sect("How does the money go in?", para("You commit a sum, say ₹1 crore. The fund asks for it in parts, over two to four years, as it finds investments. Each request has a last date, and missing it can cost you.", "So the uncalled part must be somewhere safe and ready. We keep it on your page and put it aside before each request."))
    body += sect("Fund, PMS or AIF?", tab(("", "Mutual fund", "PMS", "AIF"), (("From", "₹500", "₹50 lakh", "₹1 crore"), ("You own", "Units", "The shares", "Units"), ("Results published", "Every day", "Every month", "Not by fund"), ("Money back", "Any working day", "As shares are sold", "When the fund returns it"), ("Tax on the manager’s trades", "Nothing until you redeem", "Yours, each year", "I and II: yours. III: paid by the fund"))))
    body += sect("Why do we not rate them?", para("No one publishes results for a single AIF. Averages come out twice a year, by category. A ranking made from that would be guesswork, so we do not make one."))
    body += sect("What we ask before you commit", ul("What have the manager’s earlier funds returned in cash, not on paper?", "The fees: the yearly charge, the profit share, and the return it must cross first.", "When does the money come back, and what happens if the fund runs late?", "How much of your money is already hard to reach?", "What do we earn on it? We tell you before you commit."))
    put(B, urls, "/aif/", "AIFs in India: how they work, the lock-in, fees and tax", "The three SEBI categories of alternative investment fund, how the money is called in, how AIFs compare with mutual funds and PMS, and what to ask before committing.", body, "AIFs", "0.8")


def about(B, urls):
    O, e = B.ORG, B.e
    body = opening("We are the people a family calls about its money.", "Most families do not need more investments. They need the ones they have put in order, and someone who keeps them that way.")
    body += sect("What we believe", para("A family’s money is spread over apps, banks, folders and memories. No one sees all of it, so decisions wait. The first useful thing is a page with everything on it.",
                                         "After that, most months need no action. The work is to know which month does, and to say so in time."))
    body += sect("How we work", ul("<b>One team</b> does all of it: the funds, the paperwork and the tax. You are not passed around.", "<b>By rules we publish.</b> A fund is rated by the same method for every fund house, and the method is on this site, with where it falls short.", "<b>In writing.</b> What we suggest, why, on what date, and what the tax will be.", "<b>On your word.</b> Nothing is placed until you say yes.")
                 + '<p class="rs-n"><a href="/method/">How we rate funds</a></p>')
    body += sect("How we are paid", para("Fund houses pay us a commission on Regular plans, included in each fund’s expense ratio. You pay us no separate fee. For bonds, PMS and AIFs the provider pays us, and we tell you the amount before you invest.", '<p><a href="/disclosures/">Disclosures</a></p>'))
    body += sect("If we closed tomorrow", para("Your investments would be exactly where they are. They are in your own name, and statements come to you from the fund houses’ own registrars."))
    body += sect("The company", facts([("Name", e(O["name"])), ("Registered as", f"AMFI-registered Mutual Fund Distributor, {O['arn']}"), ("Office", f"{e(O['street'])}, {e(O['city'])} {e(O['pin'])}"), ("Check it", '<a href="https://www.amfiindia.com/locate-distributor" target="_blank" rel="noopener">AMFI’s register</a>')]))
    put(B, urls, "/about/", "About us: who we are and how we work", "Aeterna Wealth looks after what a family has invested: funds, PMS, AIFs, bonds and the tax across them, by published rules, in writing, from New Delhi.", body, "About us", "0.8")


def contact(B, urls):
    O, e = B.ORG, B.e
    tel = O["phone"].replace("-", "")
    body = opening("Talk to us.", "Tell us what you hold, or that it is all in a savings account. We reply within one working day.", (), go(B, WA_TALK, "Start on WhatsApp", f'<a href="tel:{tel}">Call {O["phone"].replace("-", " ")}</a>'))
    body += sect("What helps", ul("What the money is for, and when you will need it.", "Roughly how much, and where it sits today.", 'If you hold mutual funds, <a href="/invest/portfolio-review/#statement">the statement that lists all of them</a>.'))
    body += sect("Reach us", facts([("Phone and WhatsApp", f'<a href="tel:{tel}">{O["phone"].replace("-", " ")}</a>'), ("Email", f'<a href="mailto:{O["email"]}">{O["email"]}</a>'), ("Office", f"{e(O['street'])}, {e(O['city'])} {e(O['pin'])}"), ("Hours", "Monday to Saturday, 10 am to 7 pm")]))
    body += sect("Already with us?", para(f'Your holdings and statements are in your account. <a href="{B.CLIENT_LOGIN}" target="_blank" rel="noopener">Client login</a>'))
    body += sect("Something went wrong?", para('Tell us first; we reply within two working days. If you are still not satisfied, here is <a href="/grievances/">who to write to next</a>.'))
    put(B, urls, "/contact/", "Contact us", f"Talk to Aeterna Wealth on WhatsApp or phone, {O['phone']}, by email, or at our office in Safdarjung Enclave, New Delhi.", body, "Contact", "0.7")


def method(B, urls):
    bt = json.loads((B.S / "model_backtest.json").read_text(encoding="utf-8"))
    pc = lambda v: "–" if v is None else f"{round(v * 100)}%"
    rows, ap, al = [], [], []
    for c, d in bt["categories"].items():
        P = d["post"]
        rows.append((B.e(c), *(pc(P["tiers"].get(t)) for t in ("A+", "A", "B", "C")), pc(P.get("all_1y"))))
        ap.append(P["tiers"].get("A+")); al.append(P.get("all_1y"))
    avg = lambda L: sum(x for x in L if x is not None) / max(1, sum(x is not None for x in L))
    body = opening("How we rate, and how well it has worked.", "The same rules for every fund house, from public data, after costs. Here they are, including where they fall short.")
    body += sect("What we compare", ul("<b>Like with like.</b> A small cap fund only with small cap funds.", "<b>Against the right index</b>, with dividends counted. Hybrid funds, against a mix of shares and bonds in their own proportions. Debt funds, against the typical fund of their category.", "<b>After costs.</b> Returns come from the NAV, which already has the fund’s expenses taken out. We do not score a fund on its expense ratio.", "<b>Only with enough history.</b> Three years; one year for overnight, liquid and money market funds."))
    body += sect("What we measure", tab(("Kind of fund", "What decides the score"), (("Equity", "Mostly its lead over the index in the last 1 to 12 months, how much of the market’s rises it keeps, and its lean towards the part of the market its category allows. The mix is chosen for each category. When the index is below its 200-day average, half the score looks at which funds recover first."),
                                                                                         ("Hybrid", "Return over its yardstick, protection when markets fall, and how steady the lead is."), ("Arbitrage", "Return over its index, steadiness and size. To be rated A, it must also beat the typical liquid fund after tax."), ("Debt", "Return over the typical fund, how steady it is, and what happened on its bad days."))))
    body += sect("What the letters mean", tab(("Rating", "Equity funds", "Hybrid and debt funds"), (("A+", "75 or more out of 100", "Top tenth of its group, 70 or more, and ahead of its yardstick over three years"), ("A", "65 or more", "Top three-tenths, 55 or more, and ahead on at least one long measure"), ("B", "The middle", "The middle"), ("C", "The bottom three-tenths, below 65", "The bottom three-tenths, or held back by a warning")))
                 + '<p class="rs-n">A fund whose portfolio is outside SEBI’s limits for its category in two monthly portfolios running moves one letter down, and its page says so. A sharp one-day fall in a debt fund, well below its category, keeps it at B or lower.</p>')
    body += sect("Did it work?", lead(f"In the year after a rating, {pc(avg(ap))} of A+ equity funds beat their index. Of all equity funds, {pc(avg(al))} did.") + tab(("Ahead of its index a year later", "A+", "A", "B", "C", "All"), rows).replace("rt words four", "rt num6")
                 + f'<p class="rs-n">We went back month by month over {B.e(bt["periods"]["post"].replace(" - ", " to "))}, rated funds using only what was known on each date, including funds that later closed, and looked at the next twelve months. The rules were chosen after seeing this history, so the figures flatter them a little. '
                 "When large companies led the market, A+ funds in several categories trailed. Earlier tests over three years ahead found no reliable link. A rating tells you about the record so far. It is a reason to look, not a promise.</p>")
    body += sect("When do ratings change?", para("Once a month, on the 16th, after fund houses have published their portfolios. NAVs and returns on this site are updated every weekday morning; the letters stay as last set."), id_="dates")
    body += sect("PMS", para("Each strategy is measured after all fees, against the index its returns follow most closely, and ranked with strategies like it. We look at its lead over that index, how steady the lead has been, and its falls. It needs a long enough record and ₹75 crore of assets.",
                            "PMS ratings change once a quarter, and a strategy must move clearly past a line before its letter changes. A strategy that clients are leaving quickly is held back sooner.", '<p><a href="/pms/">PMS research</a></p>'), id_="pms")
    body += sect("What we do not know", ul("When a fund manager leaves, until we read about it.", "The health of each borrower inside a debt fund. We see it only when the price moves.", "What happens next."))
    put(B, urls, "/method/", "How we rate mutual funds and PMS: method and results", "What Aeterna Wealth's fund and PMS ratings measure, what A+, A, B and C mean, when they change, and how funds rated A+ did over the following year.", body, "How we rate", "0.7")


def policies(B, urls, legal):
    O, e = B.ORG, B.e
    body = opening("Where our numbers come from.", "Who publishes this site, how a figure gets on to it, and how to tell us when one is wrong.")
    body += sect("Who publishes it", para(f"{e(O['name'])}, an AMFI-registered mutual fund distributor ({O['arn']}, on <a href='https://www.amfiindia.com/locate-distributor' target='_blank' rel='noopener'>AMFI’s register</a>), {e(O['street'])}, {e(O['city'])} {O['pin']}. We are not a SEBI-registered investment adviser. Ratings describe a past record; they are not a forecast or a recommendation."))
    body += sect("The sources", tab(("Figure", "From"), (("NAVs, expense ratios, fund size", "AMFI, the mutual fund industry’s association (NAV history through mfapi.in)"), ("Index returns, dividends included", "NSE Indices"), ("What a fund holds", "The portfolio each fund house publishes by the 10th of the next month"), ("PMS returns and assets", "APMI, the portfolio managers’ association, monthly"), ("Tax rules", "The Income-tax Act, 2025, the Finance Act, and notifications and circulars of the tax department"))))
    body += sect("How they are checked", ul("Every figure is worked out by the same code from the same sources, so it can be repeated.", "Before each update goes live, checks run over the data and the pages: prices that stopped, funds that merged, portfolios that do not add up, missing values, broken links. If one fails, the update is not published.", "A portfolio that looks wrong is held back, and the fund is shown without it."))
    body += sect("When they change", para('NAVs and returns, every weekday morning. Ratings, once a month on the 16th. PMS figures, monthly; PMS ratings, each quarter. Every page shows the date of its data. <a href="/method/">How we rate</a>'))
    body += sect("Corrections", para(f"Write to <a href='mailto:{O['email']}'>{O['email']}</a> or WhatsApp {e(O['phone'].replace('-', ' '))} with the page and what looks wrong. We reply within one working day. We fix the source or the rule, so the correction reaches every page that uses it."))
    body += sect("How we are paid", para("Fund houses pay us a commission on Regular plans, included in the expense ratio; there is no separate fee. Commission is not part of any rating. <a href='/disclosures/'>Disclosures</a>"))
    put(B, urls, "/editorial-policy/", "Sources and corrections policy", "Where Aeterna Wealth's fund ratings and tax figures come from, how they are checked, when they change, and how to report an error.", body, "Sources and corrections", "0.5")
    import re
    for sl, (h1, html_) in legal.items():      # disclosures, privacy, terms, grievances: the text is in site/legal.py
        parts = re.split(r"<h2([^>]*)>(.*?)</h2>", html_.strip())
        b = opening(h1 + ".", parts[0].strip().removeprefix("<p>").removesuffix("</p>") if parts[0].strip() else f"{e(O['name'])}, {O['arn']}.")
        for i in range(1, len(parts), 3):
            idm = re.search(r'id="([^"]+)"', parts[i])
            b += sect(parts[i + 1], '<div class="tx">' + parts[i + 2] + "</div>", id_=idm.group(1) if idm else "")
        put(B, urls, f"/{sl}/", h1, f"{h1} of {O['name']}, AMFI-registered mutual fund distributor ({O['arn']}).", b, h1, "0.3")


# ------------------------------------------------------------------ calculators
CALC_KEEP = {"sip": ("What could a monthly amount grow to?", "SIP calculator"), "goal": ("How much a month for a date you have in mind?", "Goal calculator"), "swp": ("How long will the money last?", "Monthly income (SWP) calculator"),
             "capital-gains-tax": ("What is the tax on this gain?", "Capital gains tax calculator")}


def calculators(B, urls, calcs, js, calc_js):
    e, by = B.e, {c["id"]: c for c in calcs}
    for i, (q, name) in CALC_KEEP.items():
        c, path = by[i], f"/calculators/{i}/"
        body = (f'<div class="wrap ro">{crumbs([("Calculators", "/calculators/")])}<h1>{q}</h1><p class="ro-a">{name}. {c["intro"]}</p></div>'
                f'<div class="wrap"><div class="tool" id="calc"><div class="stack">{c["inputs"]()}</div><div class="stack stay"><div class="out" id="cOut"></div><p id="cTxt"></p><div class="cc" id="cChart"></div></div></div>'
                '<div class="tablewrap" id="cTbl" tabindex="0"></div><noscript><p class="note">This calculator needs JavaScript; the example below shows the method.</p></noscript></div>'
                + sect("How it is worked out", f'<div class="tx"><p>{c["how"]}</p></div>') + sect("An example", f'<div class="tx">{c["example"]()}</div>')
                + sect("Questions people ask", '<div class="qa">' + "".join(f"<h3>{e(a)}</h3><p>{e(b)}</p>" for a, b in c["faq"]) + "</div>", note="" if i == "capital-gains-tax" else "The return is an assumption you choose. Funds do not promise one, and it can be negative.")
                + f"<script>{calc_js}{js}{c['js']};run();</script>")
        ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": f"{name} by Aeterna Wealth", "url": B.SITE + path, "applicationCategory": "FinanceApplication", "operatingSystem": "Any",
              "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}, "publisher": {"@id": B.SITE + "/#org"}, "description": c["desc"]}
        put(B, urls, path, c["title"].split(" | ")[0].replace(" (2025-26 rules)", ""), c["desc"], body.replace("bought", "purchased"), name, "0.8", (("Calculators", "/calculators/"),), (ld,))
    li = [(f"/calculators/{i}/", q, n) for i, (q, n) in CALC_KEEP.items()] + [("/income-tax/calculator/", "Which tax regime is lower for me?", "Income tax calculator"), ("/income-tax/advance-tax-calculator/", "How much advance tax, and by when?", "Advance tax calculator")]
    body = opening("Work it out yourself.", "Six questions families ask us, with the working shown. Nothing you type leaves your browser.") + '<div class="wrap">' + links(li) + "</div>"
    put(B, urls, "/calculators/", "Calculators: SIP, goal, monthly income, capital gains and income tax", "Free calculators for India with the working shown: SIP growth, a goal's monthly amount, monthly income, capital gains tax, income tax and advance tax.", body, "Calculators", "0.8")


def links(items):
    """[(address, title, line)] as a list of rows"""
    return '<ul class="lk">' + "".join(f'<li><a href="{u}"><b>{t}</b><span>{d}</span></a></li>' for u, t, d in items) + "</ul>"


def guides():
    """the know-how guides, for llms.txt: (address, question, answer). They are written in site/sections/learn.py"""
    from sections import learn
    return [(g[0], g[2], g[3]) for g in learn.GUIDES]


def build(B, urls, as_of, legal, calcs, js, calc_js):
    """legal: {address: (title, html)}; calcs, js, calc_js: site/calcs.py and site/calc.js"""
    for f in (what_we_do, review, bonds, aif, about, contact, method):
        f(B, urls)
    policies(B, urls, legal)
    calculators(B, urls, calcs, js, calc_js)
