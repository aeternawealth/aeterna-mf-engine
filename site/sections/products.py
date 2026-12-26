"""What a family can hold through us: /invest/ and a page for each kind. Rules are from primary texts, listed with their dates at the
foot of each page; every figure a page works out is worked again in tests/test_product_figures.py."""
import json
from functools import lru_cache
from pathlib import Path
from statistics import median

import kit as K
import nav
from sections import when as W

B = None
ROOT = Path(__file__).resolve().parents[2]
READ, NEW = W.READ, "read 26 December 2026"
PMS_MC = ("SEBI, Master Circular for Portfolio Managers, 16 July 2025", "https://www.sebi.gov.in/legal/master-circulars/jul-2025/master-circular-for-portfolio-managers_95347.html")
AIF_REG = ("SEBI, Alternative Investment Funds Regulations, amended to 15 October 2026", "https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/1792668513871.pdf")
PMS_2027 = ("SEBI, Portfolio Managers Regulations, 2026, from 1 April 2027", "https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/1791802492923.pdf")
AIF_MC = ("SEBI, Master Circular for Alternative Investment Funds, updated 5 November 2026", "https://www.sebi.gov.in/legal/master-circulars/jun-2026/master-circular-for-alternative-investment-funds-aifs-_101817.html")
ACCRED = ("SEBI, who counts as an accredited investor, 5 November 2026", "https://www.sebi.gov.in/sebi_data/attachdocs/nov-2026/1793874966416.pdf")
MF_MC = ("SEBI, Master Circular for Mutual Funds, 20 March 2026", "https://www.sebi.gov.in/legal/master-circulars/mar-2026/master-circular-for-mutual-funds_100491.html")
RISK_METER = ("SEBI, the Credit Risk-o-Meter, 7 October 2026", "https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/1791436170839.pdf")
RETAIL_DIRECT = ("RBI, questions on Retail Direct", "https://www.rbi.org.in/Scripts/FAQView.aspx?Id=145")
SGB = ("RBI, questions on Sovereign Gold Bonds", "https://www.rbi.org.in/Scripts/FAQView.aspx?Id=109")
FRSB_EARLY = ("State Bank of India, RBI bonds and leaving early", "https://sbi.bank.in/web/personal-banking/investments-deposits/govt-schemes/rbi-bonds")
FRSB = ("RBI, Floating Rate Savings Bonds, 2020 (Taxable)", "https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=11923&Mode=0")
DICGC = ("Deposit Insurance and Credit Guarantee Corporation, questions and answers", "https://www.dicgc.org.in/faqs")
NBFC = ("RBI, deposits with finance companies", "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12958&Mode=0")
SCSS = ("Department of Posts, Senior Citizens’ Savings Scheme as amended on 7 November 2023", "https://utilities.cept.gov.in/dop/pdfbind.ashx?id=9187")
PPF = ("State Bank of India, Public Provident Fund", "https://sbi.bank.in/web/personal-banking/investments-deposits/govt-schemes/ppf")
NPS = ("PFRDA, exit and withdrawal rules as amended in December 2025", "https://www.staffnews.in/wp-content/uploads/2026/07/Exit-and-withdrawal-under-the-NPS-Amendment-regulations-2025.pdf")
ACT = lambda s: (f"Income-tax Act, 2025, with the Finance Act, 2026: sections {s}", "https://www.incometaxindia.gov.in/", READ)
SLAB = 31.2          # the 30% slab with the 4% cess, before any surcharge
NOT_VERIFIED = "Returns as managers report them, after fees, to {}. Performance related information is not verified by SEBI. Past performance may or may not be sustained in future."
OWN_BANK = "Your money never passes through us. It goes from your bank to the fund house, manager or platform."

CLOSING = (
    ("/invest/mutual-funds/", "How many funds do you hold now?", "Send us the statement that lists them all. We tell you what each one is doing there, and where two of them do the same job.", "Send us the statement",
     "Hello Aeterna, please look at our mutual funds together. I will send the statement here.", ("/invest/portfolio-review/sample/", "What comes back")),
    ("/invest/deposits-and-schemes/", "When does the next one mature?", "Tell us the dates you can remember. We put them on one page with everything else the family holds.", "Tell us the dates",
     "Hello Aeterna, these are our deposits and savings schemes, and the dates we remember:", ("/invest/portfolio-review/family-page/", "See the page")),
    ("/invest/pms/", "Is a PMS right for this money?", "Tell us the sum, what it is for, and what you already hold. We come back with the managers worth meeting, and the reason for each.", "Ask us about PMS",
     "Hello Aeterna, we are thinking about a PMS. The sum is ₹____, and it is for ____.", ("/pms/", "Look up a manager")),
    ("/pms/", "Shall we shorten the list for you?", "Tell us the sum, what it is for, and what you already hold. We come back with the few that fit, and the reason for each.", "Ask us about PMS",
     "Hello Aeterna, we are thinking about a PMS. The sum is ₹____, and it is for ____.", ("/invest/pms/", "How a PMS works")),
)


# ================================================================ figures. The tests work these again.
def in_hand(interest):
    """interest after tax for someone in the 30% slab"""
    return interest * (1 - SLAB / 100)


def irr(flows):
    """the yearly return of payments a year apart, minus for money paid in"""
    lo, hi = -.9, 1.0
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if sum(v / (1 + m) ** i for i, v in enumerate(flows)) > 0 else (lo, m)
    return m


def tenths(values):
    """where the strongest tenth begins, the middle, and where the weakest tenth ends"""
    v = sorted(values, reverse=True)
    k = round(len(v) * .1)
    return v[k], median(v), v[-k - 1]


@lru_cache
def pms_spread(group="Large and multi cap", start=5000000):
    """what `start` became in three years with the rated strategies of a group: dict(n, top, mid, low), in rupees"""
    d = json.loads((ROOT / "site/data/pms.json").read_text(encoding="utf-8"))
    r = [s["apmi"]["r3y"] for s in d["strategies"] if s.get("service") == "D" and s.get("peer_group") == group and s.get("tier") and s["apmi"].get("r3y") is not None]
    return dict(zip(("top", "mid", "low"), (start * (1 + x / 100) ** 3 for x in tenths(r))), n=len(r), upto=d["as_of"], every=d["n_all"], rated=sum(1 for s in d["strategies"] if s.get("service") == "D" and s.get("tier")))


@lru_cache
def fund_spread(group="Flexi Cap", start=1000000, years=5):
    d = json.loads((ROOT / "site/data/funds.json").read_text(encoding="utf-8"))
    r = [f[f"ret_{years}Y"] for f in d if f["category"] == group and f["plan_type"] == "Regular" and f.get(f"ret_{years}Y") is not None]
    return dict(zip(("top", "mid", "low"), (start * (1 + x) ** years for x in tenths(r))), n=len(r))


FAMILY = (     # the made-up family of /invest/: what, how much, what for, what happens to it
    ("Mutual funds, nine", 16200000, "Retirement, from 2038, and ₹55 lakh kept for the AIF"), ("A portfolio manager", 6800000, "Retirement, from 2038"), (f"An AIF, ₹1 crore promised {K.ref(1)}", 4500000, "The children, after 2033"),
    ("Four bonds", 4800000, "College, 2027 to 2030"), (f"Bank deposits {K.ref(2)}", 3200000, "Six months of spending, and a car"), ("PPF and NPS", 4100000, "Retirement, from 2038"), (f"Gold bonds {K.ref(3)}", 900000, "Nothing fixed yet"))
TOTAL = sum(a for _, a, _ in FAMILY)
CALLS = 5500000                                              # the part of the AIF not asked for yet, kept in funds that can be redeemed in a day
WHEN = (("In the next twelve months", 3200000 + 1200000), ("When the AIF asks for it", CALLS), ("College, 2028 to 2030", 3600000))
WHEN += (("Nothing planned before 2033", TOTAL - sum(v for _, v in WHEN)),)

AIF_LIFE = (("2027", 25, 0), ("2028", 30, 0), ("2029", 25, 0), ("2030", 20, 0), ("2031", 0, 15), ("2032", 0, 35), ("2033", 0, 50), ("2034", 0, 60))
BOND = dict(face=1000000, price=1020000, rate=7.5, years=5)


def bond():
    b = dict(BOND)
    b["pays"] = b["face"] * b["rate"] / 100
    b["gets"] = in_hand(b["pays"])
    b["yield"] = irr([-b["price"]] + [b["pays"]] * (b["years"] - 1) + [b["pays"] + b["face"]])
    b["after"] = irr([-b["price"]] + [b["gets"]] * (b["years"] - 1) + [b["gets"] + b["face"]])
    return b


def gain_tax(long, short=0):
    """tax on a year's gains from shares or equity funds, with the 4% cess and before any surcharge, nothing else using the ₹1,25,000"""
    return (max(0, long - 125000) * .125 + short * .2) * 1.04


def insured(parts):
    """how much of [(whose, {bank: sum})] deposit insurance covers: ₹5 lakh a bank for each different holder"""
    return sum(min(v, 500000) for _, banks in parts for v in banks.values())


DEPOSITS = (("In his name", 2000000), ("In her name", 1000000), ("In both names", 1000000))


def month(ym):
    y, m = ym.split("-")[:2]
    return f"{'January February March April May June July August September October November December'.split()[int(m) - 1]} {y}"


def lakh(v):
    """₹78.2 lakh"""
    return f"₹{v / 1e5:.1f} lakh"


def put(urls, path, title, desc, body, pr="0.8"):
    K.put(B, urls, path, title, desc, '<div class="pr">' + body + "</div>", pr)


def build(b, urls):
    global B
    B = b
    for page in (hub, pms, aifs, bonds, funds, deposits):
        page(urls)


# ================================================================ everything, by the job the money has
# Who opens it: someone with money in several places, or with a sum and no plan. The worry: do we need all of these, and who keeps track?
# After a minute they know which kind suits which need, where each begins, and that one team watches all of it.
def hub(urls):
    p, w, L = "/invest/", K.words, nav.link
    jobs = K.answers([
        ("For the next year or two", [("/invest/deposits-and-schemes/", "Spending, and anything that goes wrong", "Deposits, ₹5 lakh insured in each bank"), ("/invest/mutual-funds/", "A sum that is waiting to be used", "Liquid funds, usually back in a working day")]),
        ("For a day you already know", [("/invest/bonds/", "College fees, a house, a wedding", "Bonds that end just before it"), ("/when/retiring/", "A monthly income", "Bonds for the near years, funds for the far ones")]),
        ("For ten years and more", [("/invest/mutual-funds/", "Retirement, and the children", "Equity funds, a little every month"), ("/invest/pms/", "₹50 lakh or more, in shares of your own", "A portfolio manager of your own"), ("/invest/aifs/", "₹1 crore or more, that can be away for years", "An AIF")])])
    paper = K.table(["What they hold", "Worth", "What it is for"], [(a, w(v), c) for a, v, c in FAMILY] + [(("Everything", w(TOTAL), ""), "tot")], num=(1,), fit=True, cls="pr-fam")
    bars = K.figure(K.bars([(n, v, w(v)) for n, v in WHEN], mark=1), label="The same money by when it is needed: " + ", ".join(f"{n} {w(v)}" for n, v in WHEN))
    side = K.table(["", "Begins at", "When you can have it back", "Who pays us"], [
        (L("/invest/mutual-funds/", "Mutual funds"), "₹500 in many funds", "Any working day. The money reaches your bank within 3 working days.", "The fund house, by a commission on Regular plans that is included in the expense ratio"),
        (L("/invest/pms/", "Portfolio managers"), "₹50 lakh", "When you ask, once the shares are sold. Leaving in the first three years can carry a charge.", "The manager"),
        (L("/invest/aifs/", "AIFs"), "₹1 crore for most people", "When the fund returns it. Often seven years or more in all.", "The manager"),
        (L("/invest/bonds/", "Bonds"), "₹10,000 for government bonds", "On a date you know from the first day", "It depends on the bond. Ask us before you invest.")], cls="pr-side")
    body = (
        K.opening("Everything a family holds, looked after by one team.", "Start with what the money is for and when you will need it. That usually settles where it should be. We arrange it, and then keep all of it on one page.", "question", p,
                  actions=K.say("Hello Aeterna, here is what our family holds, and what the money is for:", "Tell us what you hold") + L("/invest/portfolio-review/", "Or have your funds reviewed"),
                  facts=[("We arrange", "Mutual funds, portfolio managers, AIFs and bonds"), ("We keep track of", "Deposits, PPF, NPS, gold bonds and the rest"), ("We watch", "The dates and the tax, across all of it")])
        + K.section(jobs, "What is the money for?", "Choose the line that sounds like yours.", "jobs")
        + K.sheet("A family’s page, on one day", paper, notes=(
            f"The AIF has asked for ₹45 lakh so far. The other {w(CALLS)} waits inside the mutual funds, in a liquid fund that can be redeemed when the request comes.",
            "Two deposits, in two banks. One ends in March, and the car is purchased from it.",
            "Purchased years ago through their bank. We keep the dates. Since April 2026 the gain at the end is free of tax only for someone who has held them from the day they were issued."),
            total=w(TOTAL), foot="A made-up family: two parents who work, and two children at school.", id="family", heading="Seven kinds of holding, one page", line="Each line has a purpose beside it. A line without one is where the next conversation starts.", row=True)
        + K.wide("The same money, by when it is needed", bars, f"The bank sees the deposits. The manager sees the shares. Someone has to see that {w(CALLS)} must be ready, at short notice, for an AIF that has not asked yet.", "needed")
        + K.section(side, "The four we arrange", "Each has a page: when it suits, what can go wrong, and an example worked through.", "arrange")
        + K.statement(OWN_BANK)
        + K.aside("And if yours is something else?", "<p>A specialised investment fund. A loan against your funds. Investing overseas, or from overseas. Ask us. We will tell you plainly whether it is something we can help with.</p><p>If an insurance policy is part of what the family has, bring it along, so that the page is complete.</p>", id="else")
        + K.sources([(*PMS_MC, "The ₹50 lakh minimum and the leaving charge, " + READ), (*AIF_REG, "The ₹1 crore minimum, " + NEW), (*MF_MC, "Three working days, " + READ), (*RETAIL_DIRECT, "₹10,000 for government bonds, " + READ)])
        + K.nexts(("/calculators/goal/", "How much a month, for a date", "Put in the sum and the year, and see what it takes."), ("/how-we-are-paid/", "How we are paid", "Who pays us on each of these."), ("/start/", "When you message us", "What happens in the first days.")))
    put(urls, p, "Mutual funds, PMS, AIFs and bonds, by one team", "Which kind of investment suits which need, from ₹500 to ₹1 crore, when the money comes back, and how one team looks after all that a family holds.", body, "0.9")


# ================================================================ portfolio managers
# Who opens it: someone with ₹50 lakh or much more, often told about PMS by a banker or a friend. The worry: is it worth it, and which one?
# After a minute they know what they would own, that the choice of manager is most of the outcome, and what leaving and tax look like.
def pms(urls):
    p, s, R, w = "/invest/pms/", pms_spread(), K.inr, K.words
    upto = month(s["upto"])
    apart = K.figure(K.bars([("Strongest tenth, at least", s["top"], lakh(s["top"])), ("The one in the middle", s["mid"], lakh(s["mid"])), ("Weakest tenth, at most", s["low"], lakh(s["low"]))], mark=0),
                     label=f"₹50 lakh after three years: strongest tenth at least {lakh(s['top'])}, middle {lakh(s['mid'])}, weakest tenth at most {lakh(s['low'])}")
    apart += f'<p class="kt-fine">₹50 lakh put in three years ago, across the {s["n"]} large and multi cap strategies we rate. {NOT_VERIFIED.format(upto)} Strategies that closed on the way are not in the count.</p>'
    share = K.table(["", "Worth at the end", "Share is due on", "At 10%, you pay"], [("Year 1", "₹60 lakh", "₹10 lakh of gain", "₹1,00,000"), ("Year 2", "₹55 lakh", "Nothing", "₹0"), ("Year 3", "₹65 lakh", "₹5 lakh above the old high", "₹50,000")], num=(3,), cls="pr-hwm")
    ex = K.ledger([("Gain on shares held over a year", "₹10,00,000"), ("Free of tax in the year", "₹1,25,000", "less"), ("Taxed at 12.5%", "₹8,75,000", "sum"), ("Tax on it", R(875000 * .125)),
                   ("Gain on shares held a year or less, ₹4,00,000 at 20%", R(400000 * .2)), ("Cess at 4%", R((875000 * .125 + 80000) * .04)), ("Tax for the year, paid by you", R(gain_tax(1000000, 400000)), "total")])
    out = K.spine([
        dict(when="Before anything", title="Read the fee sheet", now=True, body="<p>SEBI makes every manager show you, in rupees, what you would pay on ₹50 lakh if the portfolio rises by a fifth, falls by a fifth, or does not move. We go through it with you.</p>"),
        dict(when="Opening", title="Your own bank and demat account", body="<p>You put in at least ₹50 lakh, in money or in shares you already hold. The shares are held for you by a custodian. There is no fee for joining.</p><p>This is also when you name anything the manager should leave out, such as your employer’s shares.</p>"),
        dict(when="Every month", title="We read what the manager reports", body=f"<p>We measure it after fees against the index the strategy follows most closely. {nav.link('/pms/', 'Every rating is on this site')}.</p>"),
        dict(when="Leaving", title="Take it as money, or as shares", body="<p>The leaving charge can be no more than 3% in the first year, 2% in the second and 1% in the third. After that there is none. On ₹20 lakh taken out in month eight, that is up to ₹60,000. Tax on any gain comes on top.</p>")],
        "How the money goes in, and comes out", "", name="From first day to last", id="steps")
    check = K.qa([("How did it do in the worst months?", "Any strategy looks good in a good year. We look at the deepest fall, how long the way back took, and how it did when its index fell."),
                  ("Is it steady, or was it one great year?", "A three-year return can rest on a few months. We count how often it was ahead over any twelve."),
                  ("How much money does it run?", "A very small strategy may not last. One that has grown fast in small companies may find it harder to move."),
                  ("Is it different from your funds?", "If it holds the same twenty companies, it adds a second set of papers and little else."),
                  ("Does it suit your tax?", "A manager who trades often leaves you with tax each year. That belongs in the choice.")])
    body = (
        K.opening("Your own shares, run by a manager chosen for you.", f"With ₹50 lakh or more, a professional can build a portfolio in your name alone. India has {s['every']:,} strategies to choose from. Finding the right few is our work.", "question", p,
                  actions=K.say("Hello Aeterna, we are thinking about a PMS. The sum is ₹____, and it is for ____.", "Ask us about PMS") + nav.link("/pms/", "Look up a manager"),
                  facts=[("Begins at", "₹50 lakh, SEBI’s minimum"), ("What you own", "The shares themselves, in your own demat account"), ("Strategies we rate", f"{s['rated']}, measured every month"), ("Who pays us", "The manager")])
        + K.wide(f"Two families, the same ₹50 lakh, {w(round((s['top'] - s['low']) / 1e5) * 1e5)} apart.", apart, "Over the same three years, in the same kind of shares, after fees. The difference is the choice of manager.", "apart")
        + K.pair(("It suits you when", ["You have ₹50 lakh for shares, and it is not most of what you own.", "You can leave it for five years, and sit through a fall on the way.", "You want something your mutual funds do not do: fewer companies, or smaller ones, or a different way of choosing.", "You already hold good shares and would like a professional to take them on."]),
                 ("Funds will do the job when", ["The money has a date within five years. Look at bonds first.", "₹50 lakh would be most of your savings.", "You would rather not see fifty small entries in your tax return.", "Your funds already do what the manager proposes. We check that before you decide."]), id="suits")
        + K.section(f"<div class='pr-two r'><div><p>There are two ways to pay a manager, and many offer both: a fixed yearly fee, or a smaller one with a share of the profit.</p><p>The share is owed only on new highs. If the portfolio falls and climbs back, you do not pay twice for the same ground.</p><p class='kt-fine'>The example is SEBI’s own, for ₹50 lakh. The 10% is ours. The fixed fee comes on top.</p></div><div>{share}</div></div>", "What the manager may charge", "", "fees")
        + K.consequence("The shares are yours. So is the tax, every year.", f"The manager took some gains for you this year. The tax is {R(gain_tax(1000000, 400000))}, and it is due whether or not you took any money out.", ex,
                        "Made-up gains, no others in the year, before any surcharge. In a mutual fund the manager’s trades cost you no tax. You pay when you redeem.", "tax")
        + out
        + K.section(check, "What we ask before we bring you a name", "An A rating is where we start. What the money is for decides the rest.", "check")
        + K.pair(("Who pays us?", f"<p>The manager pays us, out of the fee it receives. Ask us before you invest what we earn. {nav.link('/how-we-are-paid/', 'How we are paid')}</p>"),
                 ("What changes in April 2027?", "<p>SEBI’s new rules for portfolio managers begin on 1 April 2027. The ₹50 lakh minimum stays, except for an accredited investor.</p>" + W.tax_foot()), id="paid")
        + K.sources([(*PMS_MC, "The minimum, fees, the share of profit and the leaving charge, " + READ), (*PMS_2027, "The ₹50 lakh minimum stays, " + NEW), ACT("196 to 198"), ("Our ratings, from what managers report each month", "/pms/", f"data to {upto}")],
                    method="We took each rated strategy’s own three-year return, after fees, worked out what ₹50 lakh became, and put the results in order. The strongest tenth begins, and the weakest tenth ends, at the figures shown.")
        + K.nexts(("/pms/", "All PMS ratings", "Type a strategy or a manager and see where it stands."), ("/learn/pms-vs-mutual-funds/", "A PMS, or more mutual funds?", "The same money both ways, with fees and tax."), ("/invest/aifs/", "AIFs", "For money that can be away for longer.")))
    put(urls, p, "PMS in India: how it works, fees, tax and choosing one", f"A portfolio manager runs shares in your own name from ₹50 lakh. What the choice of manager was worth over three years, the fees, the yearly tax and how to leave.", body)


# ================================================================ alternative investment funds
# Who opens it: someone offered private credit, property or a start-up fund. The worry: my money is gone for years, and I will not follow the papers.
# After a minute they know money goes in by calls and comes back late, that tax can come before the money, and who the fund suits.
def aifs(urls):
    p, R, w = "/invest/aifs/", K.inr, K.words
    paid, back = sum(a for _, a, _ in AIF_LIFE), sum(b for _, _, b in AIF_LIFE)
    rate, w_years = irr([b - a for _, a, b in AIF_LIFE]), {7: "seven"}[int(AIF_LIFE[-1][0]) - int(AIF_LIFE[0][0])]
    life = K.figure(K.flows(AIF_LIFE, "Asked for", "Comes back"), label="₹1 crore asked for in four parts from 2027 to 2030, and money coming back from 2031 to 2034")
    life += (f'<div class="pr-text"><p>₹1 crore went in and ₹{back / 100:.1f} crore came back. That sounds like {back - paid}% over {w_years} years. But the last rupee went in three years after the first, so each rupee was away for less time than that. Counted properly it is {rate * 100:.1f}% a year.</p>'
             "<p>Ask any manager for this figure on their earlier funds, and for how much of it has come back as money.</p></div><p class='kt-fine'>In lakhs of rupees. Made-up figures, to show the timing. They are not a forecast, and not every AIF returns more than went in.</p>")
    kinds = K.table(["SEBI’s category", "What it puts money into", "How long", "Who pays the tax"], [
        ("Category I", "Young companies, small businesses, infrastructure", "At least 3 years. Many plan for seven to ten.", "You, on your share, as if the income were your own"),
        ("Category II", "Private companies, loans to businesses, property", "At least 3 years. Many plan for five to eight.", "You, in the same way"),
        ("Category III", "Mostly listed shares, with more freedom: it may bet on falls as well as rises, and borrow to do it", "Some let you leave on set dates. Some are closed for years.", "Usually the fund, before the money reaches you")], cls="pr-kinds")
    steps = K.spine([
        dict(when="The first day", title="You promise a sum", now=True, body="<p>Say ₹1 crore. The agreement is for all of it, and you pay a part. The rest is called the uncalled commitment, and it is a real debt: the fund can ask for it at any time its papers allow.</p>"),
        dict(when="For two to four years", title="The fund asks, and you pay", body="<p>Missing a request can cost you. In categories I and II, if the fund borrows to cover the gap, the cost of that loan is charged to the investor who did not pay.</p><p>We keep track of what has been paid in, and keep the next instalment ready.</p>"),
        dict(when="Every year", title="A report, and a tax statement", body="<p>The fund values what it owns and reports to you. For categories I and II, it also tells you how much income to put in your own return.</p>"),
        dict(when="From about year four", title="Money comes back in parts", body="<p>As the fund’s companies find new owners and loans are repaid. The fund can run late: two more years are allowed if two-thirds of the investors, by value, agree.</p>")],
        "From the promise to the last cheque", "", name="The life of it", id="steps")
    tax = K.ledger([("Interest the fund earned for you in the year", "₹8,00,000"), ("What it paid out to you", "₹0"), (f"Your tax, at the 30% slab with cess", R(800000 * SLAB / 100), "total")])
    join = K.table(["", "What it takes"], [
        ("Most people", "₹1 crore in each fund. Two people of one family can put it in together: you with your husband or wife, a parent, or a son or daughter."),
        ("An accredited investor", "No minimum in SEBI’s rules. Any one of these is enough: an income of ₹2 crore a year. Or ₹7.5 crore of net worth, half of it financial. Or an income of ₹1 crore with ₹5 crore of net worth, half of it financial. Or ₹5 crore in shares, funds and other securities. The fund’s manager or an accreditation agency confirms it, and it lasts three years."),
        ("Someone living outside India", "SEBI counts you as accredited already, with no certificate. A fund may still set its own minimum.")])
    ask = K.qa([("How much of the earlier funds has come back as money?", "A value on paper is the manager’s own estimate. Money in the bank is not."), ("How much of the manager’s own money is in it?", "SEBI asks for at least 2.5% of the fund or ₹5 crore, whichever is lower, in categories I and II. More is better."),
                ("What does it charge, and on what?", "A yearly fee on what you promised, or only on what has been put to work? And what must you earn before the manager takes a share of the profit?"), ("What happens if it runs late?", "Who decides, what is charged in the extra years, and what is left in the fund by then."),
                ("How much of your money is already hard to reach?", "Add up property, the business, locked schemes and other AIFs. The new one comes after that sum, not before it.")])
    body = (
        K.opening("What could your money reach, if it can wait?", "A private company before it is listed. A loan to a growing business. Property, without a flat to look after. An alternative investment fund, or AIF, goes where a mutual fund mostly cannot, and in return it keeps the money for years.", "question", p,
                  actions=K.say("Hello Aeterna, we are looking at an AIF. Here is what else we hold:", "Ask us about AIFs"),
                  facts=[("Begins at", "₹1 crore for most people"), ("Money comes back", "Often after four to ten years, in parts"), ("What we do", "Arrange it, and keep the next instalment ready"), ("Who pays us", "The manager")])
        + K.wide("₹1 crore does not go in on one day", life, "The fund asks for it as it finds places to put it. Until then the money has to be safe, and ready.", "life")
        + K.section(kinds, "Three kinds, by what they do", "", "kinds")
        + K.pair(("It suits you when", ["You can put this money out of mind for eight years or more.", "The rest of the family’s money is already in order, and easy to reach.", "You own plenty of listed shares, and want something that does not move with them each day.", "You have other money to meet each request from the fund."]),
                 ("Something else will do when", ["The money has a date: college, a house, a parent’s care. " + nav.link("/invest/bonds/", "Bonds end on a known day"), "Most of what you own is already property or a business.", "You want a professional to run shares for you, and to be able to leave. " + nav.link("/invest/pms/", "That is a PMS"), "A cheque from the fund in year four is part of your plans."]), id="suits")
        + steps
        + K.consequence("The tax can come before the money.", f"In categories I and II you are taxed on what the fund earns for you, even in a year when it pays you nothing.", tax,
                        "Interest income, tax year 2026-27, before any surcharge. When the fund does pay it out, it is not taxed again. A loss passes to you only if you have held the units for at least 12 months, and business losses stay in the fund.", "tax")
        + K.section(join, "Who can join", "", "join")
        + K.section(ask, "What we ask before we bring you one", "No one publishes results for each AIF, so we do not rate them. We ask, and we read the papers.", "check")
        + K.aside("Who pays us?", f"<p>The AIF’s manager pays us. The fund must tell you about it when you join. Ask us before you invest what we earn. {nav.link('/how-we-are-paid/', 'How we are paid')}</p>" + W.tax_foot(), id="paid")
        + K.sources([(*AIF_REG, "Categories, minimum, time and the manager’s own money, " + NEW), (*AIF_MC, "Missed payments, reports and distribution fees, " + READ), (*ACCRED, READ), ACT("224 and 393")],
                    method=f"The yearly return on the ₹1 crore treats each payment as made once a year, on the same date. Minus 25, 30, 25 and 20, then plus 15, 35, 50 and 60, comes to {rate * 100:.1f}% a year.")
        + K.nexts(("/income-tax/calculator/", "Income tax calculator", "Add the income an AIF reports to you, and see the year’s tax."), ("/learn/pms-vs-mutual-funds/", "A PMS, or more mutual funds?", "If you would rather be able to leave."), ("/invest/bonds/", "Bonds", "Where the part not yet asked for can wait.")))
    put(urls, p, "AIFs in India: how the money goes in, tax and who can join", "From ₹1 crore, asked for in parts and returned over years. How an AIF works, what each category does, tax before the money comes, and what we ask first.", body)


# ================================================================ bonds
# Who opens it: someone with a date (college, a house) or who wants income, tired of deposits. The worry: is it safe, and what will I really get?
# After a minute they know what they get in hand, that the date is the point, and that a higher rate is a higher chance of not being repaid.
FEES = ((2028, 800000), (2029, 850000), (2030, 900000), (2031, 950000))


def bonds(urls):
    p, b, R = "/invest/bonds/", bond(), K.inr
    yrs = [str(2027 + i) for i in range(b["years"] + 1)]
    L_ = lambda v: round(v / 1e5, 1)
    flow = K.figure(K.flows([(yrs[0], L_(b["price"]), 0)] + [(y, 0, L_(b["gets"] + (b["face"] if y == yrs[-1] else 0))) for y in yrs[1:]], "You pay", "You get, after tax"),
                    label=f"{R(b['price'])} paid in {yrs[0]}, {R(b['gets'])} after tax each year, and {R(b['face'])} back in {yrs[-1]}")
    led = K.ledger([("You pay, for a bond with ₹10,00,000 written on it", R(b["price"])), (f"Interest each year, at the {b['rate']}% printed on it", R(b["pays"])), ("Tax on it, at the 30% slab with cess", R(b["pays"] - b["gets"]), "less"), ("In your bank each year", R(b["gets"]), "sum"), (f"On the last day, in {yrs[-1]}", R(b["face"])),
                    (f"What you earn, before tax", f"{b['yield'] * 100:.1f}% a year"), ("What you earn, after tax", f"{b['after'] * 100:.1f}% a year", "total")])
    ladder = K.table(["College fee due", "The bond ends", "It returns"], [(f"July {y}", f"May {y}", R(v)) for y, v in FEES] + [(("All four years", "", R(sum(v for _, v in FEES))), "tot")], num=(2,), fit=True, cls="pr-lad")
    who = K.table(["Who borrows", "How sure is the money", "What to look at"], [
        ("The Government of India", "As sure as it gets in rupees", "Only the date. The price moves on the way, and does not matter if you hold to the end."),
        ("Companies the government owns", "Many carry the highest rating, AAA", "Whether the government stands behind this bond, or only owns the company."),
        ("Strong private companies and lenders", "AAA or AA: SEBI’s scale calls these the lowest and very low credit risk", "The rating, who gave it, and whether it has been cut lately."),
        ("Everyone below that", "A is low risk, BBB is moderate, and BB already means a moderate chance of not being paid", "Why it has to pay so much. And the word “unsecured”, which SEBI now has printed in bold red.")], cls="pr-who")
    risk = K.ledger([("₹20,00,000 with five borrowers, ₹4,00,000 with each", ""), ("One extra point of interest on one of them, for a year", R(400000 * .01)), ("What is lost if that one fails and 40% is recovered", R(400000 * .6), "total")])
    tax = K.table(["What you receive", "The tax"], [("Interest", "Added to your income, at your slab rate"), ("A gain on a listed bond held more than 12 months", "12.5%"), ("A gain on a listed bond held 12 months or less", "At your slab rate"),
                                                                 ("A gain on an unlisted bond, or a market-linked debenture", "At your slab rate, however long you held it"), ("54EC bonds, after a sale of land or a building", "Up to ₹50 lakh of the gain is spared if you invest within 6 months and hold for 5 years. The interest is taxed.")])
    body = (
        K.opening("Money back on a known day.", "College begins in July. The house is paid for in March. A bond pays interest on the way, and returns the money on a date you chose at the start, as long as the borrower pays and cannot repay early.", "question", p,
                  actions=K.say("Hello Aeterna, we need ₹____ on this date: ____. Which bonds would fit?", "Tell us the date"),
                  facts=[("Begins at", "₹10,000 for government bonds"), ("Where it is held", "Your own demat account, or with RBI"), ("How we arrange it", "Through a SEBI-registered bond platform or broker"), ("Who pays us", "It depends on the bond. Ask us before you invest.")])
        + K.section(f'{flow}<div class="pr-two pr-mt"><div><p>The rate printed on the bond is not what you earn. You paid ₹20,000 more than you get back, and the tax takes nearly a third of the interest.</p><p>So the figure to compare is the last line. You know it on the first day, and it does not change if you hold to the end. Put the same line beside a deposit before you choose.</p></div><div>{led}</div></div>',
                    "One bond, from the first day to the last", "In lakhs of rupees. A made-up five-year bond of a government company.", "one", "wide")
        + K.section(f'<div class="pr-two r"><div><p>A daughter begins college in July 2028. The fees rise a little each year. Four bonds, each ending two months before a fee, bring back what is needed, when it is needed.</p><p>What the market does in between makes no difference to the fees. The interest that comes in on the way can be put towards the next one.</p></div><div>{ladder}</div></div>', "Four fees, four bonds", "", "ladder")
        + K.section(who, "Who is borrowing from you?", "Every bond is a loan. The rate is higher where the chance of being repaid is lower.", "who")
        + K.consequence("One point more is not worth a borrower who may not pay.", f"The extra interest is {R(400000 * .01)} a year. The loss, if it comes, is {K.words(400000 * .6)}.", risk, "Made-up figures. What is recovered from a failed borrower varies widely, and can take years.", "wrong")
        + K.aside("Can the borrower repay early?", "<p>Some company bonds allow it. Then the day is the borrower’s to choose, and it is likely to come when rates have fallen and the money earns less elsewhere. We look for this before you invest.</p><p>Some bank bonds have no last day at all. SEBI makes those who offer them warn that the whole sum can be lost. They do not suit money with a date.</p>", id="early")
        + K.pair(("A bond, when", ["You know the day, and the sum.", "You will hold it to the end.", "You want to know today what will arrive."]), ("A debt fund, when", ["The day is not fixed, or you may need the money sooner.", "You would rather not choose borrowers one by one: a fund spreads the money over many.", "You want to pay tax only when you redeem, not on interest each year. " + nav.link("/invest/mutual-funds/", "Mutual funds")]), "A bond, or a debt fund?", id="fund")
        + K.section(tax, "How it is taxed", "", "tax") 
        + K.section('<div class="pr-cols">' "<p>You tell us the date and the sum. We look for bonds that end just before it, and check who borrows, what it is rated, whether anything stands behind the loan, and how easily it could be passed on if plans change.</p><p>The order goes through a SEBI-registered bond platform or broker, and the bond is held in your own demat account. Then its dates go on your page: each interest payment, and the last day.</p>"
                  f"<p>What we are paid depends on the bond. Ask us before you invest. {nav.link('/how-we-are-paid/', 'How we are paid')}</p></div>" + W.tax_foot(), "What we do", id="we")
        + K.sources([(*RISK_METER, READ), (*RETAIL_DIRECT, READ), ACT("2(101), 76, 85, 196 and 197"), ("SEBI, 54EC bonds on bond platforms, 14 August 2026", "https://www.sebi.gov.in/sebi_data/attachdocs/aug-2026/1786705729757.pdf", READ)],
                    method=f"The return is the yearly rate at which {R(b['price'])} today equals every payment that follows. Interest is once a year. The ₹20,000 paid above the face value is a loss on the last day, and no tax relief is counted for it.")
        + K.nexts(("/calculators/goal/", "How much a month, for a date", "If the sum is not there yet."), ("/learn/debt-funds-or-fixed-deposits/", "Debt funds or fixed deposits?", "Where three-year money can sit."), ("/invest/deposits-and-schemes/", "Deposits and schemes", "RBI bonds, senior citizens’ savings and the rest.")))
    put(urls, p, "Bonds in India: what you get in hand, the risk and the tax", "What a bond pays after tax, worked out on ₹10 lakh. Who borrows, what a rating means, how to match bonds to college fees, and a bond against a debt fund.", body)


# ================================================================ mutual funds
# Who opens it: a family with fifteen funds and no idea why, or someone about to begin. The worry: which ones, how many, and what if the market falls?
# After a minute they know that few funds are enough, how far apart good and weak ones ended, and what a bad year looks like in rupees.
KINDS = (("liquid", "Liquid", "Within a year", "Money that is waiting"), ("corporate-bond", "Corporate bond", "In two to four years", "A car, a course, a deposit on a house"),
         ("aggressive-hybrid", "Aggressive hybrid", "In five years or more", "Shares and bonds in one fund"), ("flexi-cap", "Flexi cap", "In seven years or more", "Retirement, the children"), ("small-cap", "Small cap", "In ten years or more", "A small part of the long money"))


@lru_cache
def growth(kind, start=1000000):
    """`start` in the middle fund of a kind, month by month from January 2008: (months, values)"""
    months, r = W.median_months(kind)
    v = [start]
    for x in r:
        v.append(v[-1] * (1 + x))
    return months[:len(v)], v


def deepest(kind):
    """the deepest fall at month ends: (depth, months from the high to back again or None)"""
    f = K.deep_falls(growth(kind)[1], .0005)
    if not f:
        return None
    a, _, b, d = max(f, key=lambda x: x[3])
    return d, b - a if b else None


def fell(kind):
    d = deepest(kind)
    return "No fall, at any month’s end" if not d else f"{d[0] * 100:.{0 if d[0] > .1 else 1}f}%" + (f", and {K._span(d[1])} from the high until it was back" if d[1] else ", and not back yet")


def funds(urls):
    p, s, R, w = "/invest/mutual-funds/", fund_spread(), K.inr, K.words
    apart = K.figure(K.bars([("Strongest tenth, at least", s["top"], lakh(s["top"])), ("The one in the middle", s["mid"], lakh(s["mid"])), ("Weakest tenth, at most", s["low"], lakh(s["low"]))], mark=0),
                     label=f"₹10 lakh after five years: strongest tenth at least {lakh(s['top'])}, middle {lakh(s['mid'])}, weakest tenth at most {lakh(s['low'])}")
    apart += f'<p class="kt-fine">₹10 lakh put in five years ago, across the {s["n"]} flexi cap funds with a five-year record. Regular plans, after costs, before tax, to {B.dmy(B.DATA_AS_OF)}. Past performance may or may not be sustained in future.</p>'
    kinds = K.table(["If you need it", "The kind of fund", "Good for", "Its deepest fall since 2008"], [
        (when, nav.link(f"/mutual-funds/{k}/", name), use, fell(k)) for k, name, when, use in KINDS], cls="pr-kd",
        note="The middle fund of each kind, month end to month end, Regular plans. A single fund can fall further, and a day in the middle of a month can be worse.")
    m, v = growth("flexi-cap")
    yrs = [(i, x[:4]) for i, x in enumerate(m) if x.endswith("-01") and int(x[:4]) % 4 == 0]
    line = K.figure(K.falls(v, yrs, lambda x: f"₹{x / 1e5:.3g} lakh", month(m[-1])[:3] + m[-1][:4].rjust(5), .24, at=[month(q) for q in m]), label=f"₹10 lakh in the middle flexi cap fund from January 2008, with its falls of a quarter or more marked. It was worth {w(v[-1])} at the end.")
    line += f'<p class="kt-fine">₹10 lakh put into the middle flexi cap fund in January 2008, the month a great fall began, and left there. Regular plans, month ends to {month(m[-1])}. It is the past, not a promise.</p>'
    one, two = gain_tax(400000), 2 * gain_tax(200000)
    tax = K.ledger([("Gain", ("₹4,00,000", "₹4,00,000")), ("Free of tax", ("−₹1,25,000", "−₹2,50,000")), ("Taxed at 12.5%", ("₹2,75,000", "₹1,50,000"), "sum"), ("Tax, with the 4% cess", (R(one), R(two)), "total")], head=("", "All in March", "Half in April"))
    move = K.table(["", "What happens", "How long it takes"], [
        ("Putting in", "You approve the order. The money goes from your bank to the fund house, and the units are in your name.", "Units are given at the price of the day the fund house has the money"),
        ("Every month", "A fixed sum leaves your bank on a fixed day. You can stop it when you like.", "Until you say stop"),
        ("Taking out", "You approve it. The money goes only to a bank account in your name.", "Within 3 working days, or 5 for funds that invest mostly overseas. If the fund house is late, it owes you interest at 15% a year"),
        ("Leaving early", "Some funds keep a small part, often 1%, if you leave within a set time. Tax saver funds are locked for 3 years.", "It is in each fund’s papers. We check before you redeem")], cls="pr-mv")
    check = K.qa([("Is it good at its own job?", f"Every active fund in India is measured against its index and its own kind. {nav.link('/mutual-funds/', 'Look up any fund')}. An A rating is where we start. What the money is for decides the rest."),
                  ("Do two of them do the same thing?", "Four large funds often hold the same companies. That is one bet, with four sets of papers."), ("Is too much with one fund house?", "We spread the money, so that one house’s bad spell is not yours."),
                  ("What would changing cost?", "The tax and any leaving charge, worked out for each purchase, before anything moves. Sometimes the answer is to wait for a date.")])
    body = (
        K.opening("A few good funds can carry most of a family’s money.", "Someone who does it all day chooses the shares or the bonds, and you can leave on any working day. The work is in picking the right few, and in knowing when to change one.", "question", p,
                  actions=K.say("Hello Aeterna, please look at our mutual funds together. I will send the statement here.", "Have your funds looked at") + nav.link("/mutual-funds/", "Look up a fund"),
                  facts=[("Begins at", "₹500 in many funds"), ("Active funds we measure", f"{sum(1 for f in B.PLANS):,}, every month" if hasattr(B, "PLANS") else "Every one in India, each month"), ("Your money back", "Within 3 working days"), ("Who pays us", "The fund house, by a commission included in the expense ratio")])
        + K.wide(f"The same ₹10 lakh, {lakh(s['top'] - s['low'])} apart.", apart, "Same kind of fund, same five years. This is what choosing well is worth.", "apart")
        + K.section(kinds, "Which kind, for which money?", "The later you need it, the more of a fall you can wait out.", "kinds")
        + K.wide("What a bad year looks like, and what came after", line, "The yellow is ground lost before the old high came back. Anyone who needed the money in those years was hurt. Anyone who could wait was not.", "falls")
        + K.pair(("Funds suit you when", ["You want one place that can hold money for next month and money for 2045.", "You would like to put in a little every month.", "You want to be able to leave on any working day.", "You would rather pay tax when you redeem than every year."]),
                 ("Look elsewhere when", ["You must know today what will arrive on a date. " + nav.link("/invest/bonds/", "Bonds"), "You have ₹50 lakh or more for shares, and want them in your own name. " + nav.link("/invest/pms/", "Portfolio managers"), "It is the money for this month’s bills. That stays in the bank."]), id="suits")
        + K.section(move, "How the money goes in, and comes out", OWN_BANK, "move")
        + K.consequence(f"The same gain, and {R(one - two)} less tax.", "A family redeems equity funds held for more than a year, with ₹4 lakh of gain in them. Redeem half in March and half in April, and the ₹1,25,000 that is free of tax each year is used twice.", tax, "Tax year 2026-27, before any surcharge, with no other gains. The rates of the next year are taken to be the same.", "tax")
        + K.section(check, "What we look at before we suggest one", "", "check")
        + K.aside("Who pays us?", f"<p>The fund house pays us a commission on Regular plans, included in the expense ratio. You pay us no separate fee. {nav.link('/how-we-are-paid/', 'How we are paid')}</p>" + W.tax_foot(), id="paid")
        + K.sources([(*MF_MC, "Three working days, and the interest if it is late, " + READ), ACT("196 to 198"), ("Prices of every fund, from AMFI", "https://www.amfiindia.com/", f"to {B.dmy(B.DATA_AS_OF)}"), ("How we rate", "/method/", "")],
                    method="The middle fund is found afresh each month from all the funds of that kind on that date. Falls are measured at month ends.")
        + K.nexts(("/calculators/sip/", "What a monthly amount becomes", "With good years and bad ones, not one smooth line."), ("/learn/how-many-mutual-funds-should-i-own/", "How many funds do you need?", "Fewer than most families have."), ("/invest/portfolio-review/", "Your review, in writing", "What to keep, and what to change.")))
    put(urls, p, "Mutual funds for a family: which kind, how many, and tax", f"₹10 lakh in a strong flexi cap fund and a weak one ended {lakh(s['top'] - s['low'])} apart in five years. Which kind suits which need, how far each has fallen, and the tax.", body)


# ================================================================ deposits and schemes
# Who opens it: often the older generation, or the child who manages for them. The worry: is it all safe, and when does each one end?
# After a minute they know what is insured, what each scheme locks, and that we keep the dates though we do not arrange them.
def deposits(urls):
    p, R, w = "/invest/deposits-and-schemes/", K.inr, K.words
    one = [(n, {"A": v}) for n, v in DEPOSITS]
    two = [(n, {"A": v / 2, "B": v / 2}) for n, v in DEPOSITS]
    whole = sum(v for _, v in DEPOSITS)
    cover = K.table(["The deposits", "Amount", "Insured in one bank", "Insured in two banks"], [(n, R(v), R(insured([one[i]])), R(insured([two[i]]))) for i, (n, v) in enumerate(DEPOSITS)] + [(("All of it", R(whole), R(insured(one)), K.hl(R(insured(two)))), "tot")], num=(1, 2, 3), cls="pr-cov",
                    note="Each half is ₹10 lakh or ₹5 lakh, in a second bank. Interest is inside the ₹5 lakh, so in practice a little less than ₹5 lakh is safest. All branches of a bank count as one.")
    what = K.table(["", "Who it is for", "Locked for", "How much", "Tax on what it earns"], [
        ("Bank deposit", "Anyone", "As long as you choose. Leaving early costs some interest.", "No limit. ₹5 lakh insured.", "At your slab rate"),
        ("Senior Citizens’ Savings Scheme", "Age 60 and over. From 55 on retiring, within three months of receiving the benefits.", "5 years, then 3 at a time, each time you ask", "Up to ₹30 lakh each", "At your slab rate"),
        ("RBI floating rate bonds", "Residents and HUFs", "7 years. From age 60 you may leave sooner: after 6 years, 5 from age 70, 4 from age 80, for half of the last six months’ interest. They cannot be passed on, except after a death.", "The rate is the National Savings Certificate’s plus 0.35%, set again each January and July.", "At your slab rate"),
        ("Public Provident Fund (PPF)", "Residents", "15 years, then 5 at a time", "₹500 to ₹1,50,000 a year", "No tax"),
        ("National Pension System (NPS)", "Anyone building a pension", "Until 60, or 15 years in the system. Government staff, until they retire.", "At the end at least 20% goes into a pension for life, or 40% for government staff. If it is ₹8 lakh or less, you may take it all.", "No tax while it grows. At the end 60% of it is free of tax. Anything more you take out, and the pension, is taxed at your slab rate."),
        ("Gold bonds", "Those who already hold them", "8 years. The RBI pays out early on set dates after the fifth year.", "2.5% a year on the sum first put in, and the price of the gold at the end", "The interest, at your slab rate. The gain is free of tax only if you purchased at the original issue and hold to the last day."),
        ("A finance company’s deposit", "Anyone who has checked the company", "1 to 5 years. Nothing back in the first 3 months, except in hardship.", "Not insured", "At your slab rate")], cls="pr-sch", note="The government sets the small savings rates again every three months, so we do not print them here. Ask for the rate on the day you invest.")
    early = K.ledger([("₹30 lakh in the Senior Citizens’ Savings Scheme, closed in month eighteen", ""), ("Kept back: 1.5% of the deposit", R(3000000 * .015), "total")])
    tax = K.ledger([("Interest on ₹10 lakh, at 7% for example", R(70000)), ("Tax, at the 30% slab with cess", R(70000 * SLAB / 100), "less"), ("What stays with you", R(in_hand(70000)), "sum"), ("So the 7% is really", f"{in_hand(7):.1f}%", "total")])
    body = (
        K.opening("The safe money belongs on the page too.", "Deposits, PPF, the Senior Citizens’ scheme, RBI bonds, NPS, old gold bonds. They stay where they are, with your bank or post office. We put them beside everything else, and watch the dates.", "question", p,
                  actions=K.say("Hello Aeterna, these are our deposits and savings schemes, and the dates we remember:", "Tell us what you have"),
                  facts=[("Insured, in each bank", "₹5 lakh for each holder, interest included"), ("What we keep", "The amount, the date, the holder and the nominee"), ("What we ask", "What the money is for, before it returns")])
        + K.section(cover, f"{w(whole)} in one bank. How much is insured?", f"{w(insured(one))}. The same money, in the same names, across two banks: {w(insured(two))}.", "insured")
        + K.section(what, "What each one is, and what it locks", "Seven that most families meet.", "schemes")
        + K.pair(("A deposit does its job when", ["You need the money within two years.", "It is there for a bad month: six months of spending, or more after retirement.", "Someone in the house sleeps better for it. That is a good reason."]),
                 ("It is worth a second look when", ["It renews itself every year and nobody remembers why.", "The money is for ten years away. " + nav.link("/invest/mutual-funds/", "Mutual funds"), "More than ₹5 lakh sits with one small bank, in one name.", "The rate is much higher than at other banks. Ask why."]), id="suits")
        + K.section(f'<div class="pr-two r"><div><p>Interest is added to your income each year, whether it is paid out or left to grow. The bank takes 10% off first once it passes ₹50,000 in the year, or ₹1,00,000 for someone aged 60 or over. If your slab is higher, the rest is still yours to pay.</p></div><div>{tax}</div></div>', "What is left after tax", "", "tax")
        + K.consequence("Before you break one, count what it costs.", f"The scheme takes back all the interest if you close it in the first year, 1.5% of the deposit in the second, and 1% after that. In the first year of an extension it is 1% again.", early, "Sometimes a loan against a bank deposit for a few weeks costs less than breaking it. The bank will tell you both figures.", "early")
        + K.pair(("Is a finance company’s deposit the same thing?", "<p>No. It is a loan to that company, and it is not insured. A finance company may take deposits only for one to five years, and only with a rating of BBB− or better.</p><p>We explain what to check: who the company is, what it is rated, and what its other loans are. Then the date goes on your page.</p>"),
                 ("What we do with these", "<p>The deposit stays with your bank. PPF and the savings schemes stay with your bank or post office. Your NPS stays with its own record keeper. We keep them on your page, with the dates, and explain the rules on taking money out.</p><p>When one is about to end, the question is simple: what is this money for now? Sometimes the answer is another deposit.</p>" + W.tax_foot()), id="we")
        + K.sources([(*DICGC, READ), (*SCSS, NEW), (*PPF, READ), (*FRSB, READ), (*FRSB_EARLY, NEW), (*SGB, NEW), (*NPS, READ), (*NBFC, READ), ACT("70(1)(x) and 393, and Schedule II")]))
    body += K.nexts(("/income-tax/calculator/", "Income tax calculator", "Add the year’s interest and see what it does."), ("/learn/debt-funds-or-fixed-deposits/", "Debt funds or fixed deposits?", "Where three-year money can sit."), ("/invest/portfolio-review/family-page/", "The family page", "Where all of it is written down."))
    put(urls, p, "FDs, PPF, SCSS, RBI bonds and NPS: safety, lock-in, tax", f"How much of {w(whole)} in one bank is insured, what each scheme locks and for how long, what is left after tax, and what breaking one early costs.", body)
