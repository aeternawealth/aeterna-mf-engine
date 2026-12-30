"""When something happens: /when/ and a page for each event. Facts are from primary texts, listed with their dates at the foot of
each page; every figure a page works out is worked again in tests/test_when_figures.py."""
import json
import re
import subprocess
from datetime import date
from functools import lru_cache
from math import prod
from pathlib import Path
from statistics import median

import kit as K
import nav

B = None
ROOT = Path(__file__).resolve().parents[2]
READ = "read 25 December 2026"
CHECKED = "25 December 2026"
TEL = "+918595993600"
PHONE = "+91 85959 93600"
WA_DEATH = "Hello Aeterna, my husband has died and I do not know what we have."

CLOSING = (
    ("/when/someone-has-died/", "Would it help to talk it through?",
     f'Send this, or call <a href="tel:{TEL}">{PHONE}</a>. You will not be asked to decide anything.', "WhatsApp us", WA_DEATH, None),
    ("/when/money-in-the-bank/", "Before you say yes to anyone, tell us where it came from.",
     "We go through what to keep for tax, by which date, and how long the rest can wait. We do not discuss one family with another.", "Tell us what has come",
     "Hello Aeterna, ₹____ has come into my account from ____. What should I keep for tax?", None),
    ("/when/property-sold/", "Is there a date for the deed?",
     "Tell us the price, the year it was purchased and the day of the deed. We go through both ways of working out the tax with you, and which dates are yours.", "Send us the figures",
     "Hello Aeterna, we are selling a property. Price ₹____, purchased in ____ for ₹____. The deed is on ____.", None),
    ("/when/retiring/", "What do you spend in a month?", "Send that, what you have, and any pension or rent. We talk through which money pays for which year.", "Send three figures",
     "Hello Aeterna, I am retiring in ____. We will have about ₹____ and need ₹____ a month.", None),
    ("/when/leaving-your-bank/", "You can ask without moving anything.", "Tell us who has your funds now. We tell you what would move, what would stay, and what to check on the way.", "Ask what it involves",
     "Hello Aeterna, my funds are with ____ now. I would like to know what moving them involves.", None),
    ("/when/company-shares/", "How much of it is one company?", "A rough figure will do. We talk through which lots to look at first, and what a limit would mean for you.", "Ask about your shares",
     "Hello Aeterna, about ____% of what we own is in my employer’s shares. What are our choices?", None),
    ("/when/studying-abroad/", "Which year does it begin?", "Tell us the country, the course and the year. We talk through the fee dates, and when each part of the money should be ready.", "Tell us the course",
     "Hello Aeterna, our child may study abroad from ____. The course costs about ____ a year today.", None),
    ("/when/", "Is yours not on the list?", "Say it in your own words. A few lines are enough, and we reply within one working day.", "Tell us what has happened",
     "Hello Aeterna, something has happened and I am not sure what to do first: ____", None),
)


# ================================================================ figures. The tests work these again from the rules.
@lru_cache
def engine(js):
    """runs site/tax_engine.js, the engine behind the calculators: engine("T.txCompute({...},'new').payable")"""
    r = subprocess.run(["node", "-e", f"const T=require('./site/tax_engine.js');console.log(JSON.stringify({js}))"], capture_output=True, text=True, check=True, cwd=ROOT)
    return json.loads(r.stdout)


def tax(**p):
    return engine(f"T.txCompute({json.dumps(p)},'new').payable")


def later(finding, html, title=""):
    """a whole section that a phone folds under its title and one line; on a wide screen and on paper it is simply the section (when.css)"""
    title = title or re.search(r"<h2[^>]*>(.*?)</h2>", html, re.S)[1]
    return f'<details class="wh-later"><summary><b>{title}</b><span>{finding}</span></summary>{html}</details>'


@lru_cache
def three_crore():
    """the printing business: price 3 crore, book net worth 60 lakh, 18 lakh earned from April to the day it was sold, 18 December 2026"""
    f = dict(price=30000000, worth=6000000, earned=1800000)
    f["gain"] = f["price"] - f["worth"]
    f["all"], f["usual"] = tax(business=f["earned"], ltcgOther=f["gain"]), tax(business=f["earned"])
    f["paid"] = f["usual"] * 75 // 100                         # the June, September and December instalments on the usual income
    f["due"] = f["all"] - f["paid"]
    f["late"] = engine(f"T.txAdvance({f['all']},[{f['usual'] * .15},{f['usual'] * .3},{f['usual'] * .3},0,0],{{gains:[0,0,0,{f['all'] - f['usual']},0]}}).interest")
    f["left"] = f["price"] - f["due"]
    f["home"], f["course"] = 2400000, 4000000
    f["long"] = f["left"] - f["home"] - f["course"]
    f["dividend"] = tax(dividends=10000000)
    f["bonus"], f["bonus_tax"] = 1200000, tax(salary=4000000) - tax(salary=2800000)
    return f


CII = {2001: 100, 2003: 109, 2010: 167, 2022: 331, 2026: 384}       # cost inflation index, financial year beginning April


@lru_cache
def flat():
    """a flat, price 1.5 crore, deed 15 January 2027, purchased in May 2003 for 8 lakh; the owner has a salary of 20 lakh, taxed by the employer"""
    usual, c = tax(salary=2000000), dict(price=15000000, cost=800000, spent=200000, tds=150000)
    c["gain"] = c["price"] - c["spent"] - c["cost"]
    extra = lambda g: tax(salary=2000000, ltcgOther=g) - usual
    c["indexed"] = round(c["price"] - c["spent"] - c["cost"] * CII[2026] / CII[2003])

    def lower(relief):
        """s.197(3) with s.82 and s.85: the relief comes off the gain in each way, and the lower tax is paid. Surcharge follows total
        income, which keeps the plain gain. Returns (tax, the gain taxed in the way that won, that way, tax the 12.5% way)"""
        plain, idx = max(0, c["gain"] - relief), max(0, c["indexed"] - relief)
        total = 2000000 - 75000 + plain
        cut = max(0, plain * .125 - idx * .2) * (1 + (.15 if total > 1e7 else .10 if total > 5e6 else 0)) * 1.04
        t = extra(plain)
        return round(t - cut), idx if cut else plain, "20%, indexed" if cut else "12.5%", t
    c["pay_way"], c["bond_way"], c["part_way"], c["nil_way"] = (lower(x) for x in (0, 5000000, 10000000, 12000000))
    c["pay"], c["bonds"], c["part"] = c["pay_way"][0], c["bond_way"][0], c["part_way"][0]
    c["march"] = c["pay"] - c["tds"]
    c["late"] = engine(f"T.txAdvance({c['march']},[0,0,0,0,0],{{gains:[0,0,0,{c['march']},0]}}).interest")
    c["rates"] = [rates(c["price"] - c["spent"], cost, y) for y, cost in ((2003, 800000), (2010, 5000000))]
    return c


@lru_cache
def parents():
    """a flat that was the parents': purchased in 1994 for 4 lakh, worth 12 lakh on 1 April 2001, left to a daughter in 2022. Price, costs of the
    sale, deed and salary as in flat(). Her cost is the 2001 value, and the years count from 1994, so the gain is long term"""
    c = dict(price=15000000, spent=200000, paid=400000, cost=1200000)
    c["gain"] = c["price"] - c["spent"] - c["cost"]
    c["tax"] = tax(salary=2000000, ltcgOther=c["gain"]) - tax(salary=2000000)
    _, _, c["plain"], c["indexed"] = rates(c["price"] - c["spent"], c["cost"], 2001)
    c["indexed_2022"] = rates(c["price"] - c["spent"], c["cost"], 2022)[3]
    return c


def rates(net, cost, year):
    """the two ways of s.197(3), before surcharge and cess: (year, cost, tax at 12.5% of the plain gain, tax at 20% after indexing the cost)"""
    return year, cost, round((net - cost) * .125), round((net - cost * CII[2026] / CII[year]) * .2)


@lru_cache
def median_months(kind):
    """the middle monthly return of every fund of a kind, Regular plans, from February 2008"""
    codes = {str(f["code"]) for f in json.loads((ROOT / "site/data/funds.json").read_text()) if f["plan_type"] == "Regular"}
    d = json.loads((ROOT / f"site/data/series/{kind}.json").read_text())
    nav, n = [v for k, v in d["nav"].items() if k in codes], len(d["months"])
    while not any(v[n - 1] for v in nav):
        n -= 1
    return d["months"][:n], [median(v[i] / v[i - 1] - 1 for v in nav if v[i] and v[i - 1]) for i in range(1, n)]


# NAVs of the same funds on 31 December 2007 and 31 January 2008, from AMFI's history. The site's series begins at the end of January 2008,
# after shares had already lost about a sixth of their value, so a test that begins there would leave out the worst month.
JAN08 = {"flexi-cap": {"100313": (34.7053, 28.3018), "102252": (44.3479, 36.8882), "100476": (78.64, 66.9), "101762": (223.324, 188.42), "101922": (50.12, 41.7),
                       "105875": (15.307, 12.271), "103166": (307.06, 253.93), "100669": (48.02, 41.42), "103215": (23.08, 19.78), "100520": (213.0372, 184.4446)},
         "corporate-bond": {"100528": (26.757, 27.609), "100789": (11.9231, 11.9954), "100856": (16.528, 16.6202), "103178": (28.979, 29.9176), "106177": (10.3647, 10.5309)}}


@lru_cache
def whole(kind):
    """median_months with January 2008 in front: (months from December 2007, returns)"""
    m, r = median_months(kind)
    return ["2007-12"] + m, [median(b / a - 1 for a, b in JAN08[kind].values())] + r


@lru_cache
def drawdown(share, first=100000, start=20000000, rise=.06):
    """what is left at each month's end when a couple begins at the end of December 2007: `first` a month, raised every year, from flexi cap funds
    (share) and corporate bond funds, brought back to that split once a year. Returns (months, values)"""
    months, eq = whole("flexi-cap")
    bd = whole("corporate-bond")[1]
    e, d, take, out = start * share, start * (1 - share), first, [start]
    for k, (re_, rb) in enumerate(zip(eq, bd)):
        total = e + d
        if k and k % 12 == 0:
            take, e, d = take * (1 + rise), total * share, total * (1 - share)
        left = max(0, 1 - take / total) if total else 0
        e, d = e * left * (1 + re_), d * left * (1 + rb)
        out.append(e + d)
    return months, out


def lasts(first, ret, start=20000000, rise=.06, other=0, other_rise=0):
    """whole years a sum lasts at a steady return after tax: `first` a month, raised every year, less any other income, taken at the start of each month"""
    m, k = (1 + ret) ** (1 / 12), 0
    while start >= first - other:
        start, k = (start - first + other) * m, k + 1
        if k % 12 == 0:
            first, other = first * (1 + rise), other * (1 + other_rise)
    return k // 12


@lru_cache
def moving():
    """84 lakh in funds, 31 lakh of it gain, all held over a year; other income a pension of 14 lakh"""
    return dict(worth=8400000, gain=3100000, tax=tax(salary=1400000, ltcg112A=3100000) - tax(salary=1400000))


@lru_cache
def stretches():
    """every stretch of 1, 3 and 5 years since the end of 2007, for the middle flexi cap fund: {years: (how many, how many lost money, the worst)}"""
    eq, out = whole("flexi-cap")[1], {}
    for y in (1, 3, 5):
        x = [prod(1 + v for v in eq[i:i + 12 * y]) - 1 for i in range(len(eq) - 12 * y + 1)]
        out[y] = (len(x), sum(1 for v in x if v < 0), min(x))
    return out


@lru_cache
def course():
    """a two-year course from August 2030, 40 lakh a year at today's prices, the cost in rupees rising 7% a year; and the tax collected on sending it"""
    collected = lambda each: sum(max(0, x - 1000000) * 2 // 100 for x in each)
    a, b = round(4000000 * 1.07 ** 4), round(4000000 * 1.07 ** 5)
    return dict(a=a, b=b, all=a + b, one=collected([4000000]), two=collected([2000000, 2000000]))


@lru_cache
def shares():
    """1 crore of an employer's foreign shares in 1.6 crore; 30 lakh to raise; salary 35 lakh. New lot: 5 months, gain 2 lakh. Old lot: over 24 months, gain 14 lakh"""
    base = tax(salary=3500000)
    return dict(new=tax(salary=3500000, stcgSlab=200000) - base, old=tax(salary=3500000, ltcgOther=1400000) - base)


@lru_cache
def record():
    """what our own data says about liquid funds"""
    fs = [x for x in json.loads((ROOT / "site/data/funds.json").read_text()) if x["peer_group"] == "Liquid" and x["plan_type"] == "Regular" and x.get("ret_3Y") is not None and x.get("ret_1Y") is not None]
    y = sorted(x["ret_1Y"] for x in fs)
    return dict(n=len(fs), bad=sum(1 for x in fs if x.get("neg_months_3y")), lo=y[0], mid=(y[len(y) // 2] + y[(len(y) - 1) // 2]) / 2, hi=y[-1])


def tax_foot():
    return f'<p class="kt-fine">General information for tax year 2026-27, checked on {CHECKED}. Your own case may differ, so ask before you act.</p>'


def call(label="Call us", cls="act"):
    return f'<a class="{cls}" href="tel:{TEL}">{label}</a>'


def beside(sheet, title):
    """a sheet whose notes stand in one list at its side under their own heading, not each at its line"""
    return sheet.replace('<div class="kt-paper has" data-notes>', '<div class="kt-paper has">').replace('<ol class="kt-mar">', f'<div class="wh-why"><h3>{title}</h3><ol class="kt-mar">').replace("</ol></div></div></section>", "</ol></div></div></div></section>")


# ================================================================ someone has died
# Who opens it: a widow, or the son or daughter helping her, days or weeks after. The worry: that something will be lost, and that
# somebody will take advantage. After a minute they know that nothing about the money is urgent, the two dates that exist, and that a
# bank statement and a phone call are enough to begin.
def died(B, urls):
    p, today = "/when/someone-has-died/", date.today()
    rows = [("Within 21 days", "<b>Register the death.</b> A hospital reports it for you. After a death at home, the family tells the local registrar. Ask for several copies of the certificate: every office wants one. If the 21 days have gone it can still be done, with a small late fee, and after a month with the registrar’s permission."),
            ("This week", "<b>Ask whether there was accident cover,</b> if it was an accident: on his bank card, his salary account or a loan. Some insurers must be told quickly. The government’s accident cover on a bank account asks for the claim within 30 days, if you can."),
            ("When you feel able", "<b>Tell his bank, in writing.</b> Any branch has to take your papers and give you a receipt. Keep his loan instalments and the insurance on the house and car paid."),
            ("When you find a policy", "<b>Tell the insurer.</b> It has 15 days from hearing of the death to settle, or 45 if it needs to investigate."),
            ("After six months", "<b>PPF and post office accounts with no nominee.</b> Up to ₹5 lakh can then be paid without a court paper.")]
    if today <= date(2026, 12, 31):
        rows.append(("By 31 December 2026", "<b>His return for the year to March 2026,</b> only if he had not filed it. Whoever does his tax can file it for you. If the day is missed, it can usually still be put right later, at a cost."))
    if today <= date(2027, 7, 31):
        rows.append(("By 31 July 2027", "<b>The return for his last year,</b> if he died on or after 1 April 2026 and had income to report. After a death from April 2027 it falls due a year later. With business income it is 31 August, and 31 October if the books are audited."))
    rows.append(("No date", "<b>His funds, shares, deposits and locker.</b> The rules give the bank 15 days and the fund house 21, once your papers are complete. They give you no last day."))
    dates = K.table(["When", "What"], rows, cls="wh-dates")

    st = K.table(["Date", "Entry", "Amount"], [
        ("5 Nov", f"Mutual fund instalment, by standing order {K.ref(1)}", "−₹25,000"),
        ("2 Nov", f"Home loan instalment {K.ref(2)}", "−₹42,000"),
        ("30 Sep", f"Interest on fixed deposit {K.ref(3)}", "₹61,250"),
        ("12 Aug", f"Life insurance premium {K.ref(4)}", "−₹48,600"),
        ("28 Jul", f"Dividend {K.ref(5)}", "₹1,840"),
        ("1 Apr", f"Locker rent {K.ref(6)}", "−₹5,900")], num=(2,), fit=True)
    find = K.sheet("His savings account, last twelve months", st, notes=(
        "He held mutual funds, and money is still going in each month. The fund house or the bank can stop it when you ask.",
        "There is a loan. Ask the lender one thing first: was his life insured with it? If so, the insurer may clear it.",
        "There is a deposit at this bank. Ask whether it names a nominee. After a death a deposit can be closed early with no penalty, though a joint one may need the heirs to agree.",
        "There is a policy. The insurer’s name is in the entry, and that is enough to begin a claim.",
        "He held shares, so there is a demat account somewhere.",
        "There is a locker at this branch."),
        foot="A made-up account. Every bank words its entries in its own way.", heading="Do not know what he had? Begin with one bank statement.",
        line="If your name is on the account you can ask for it today. If not, ask the branch what it needs to see. A year is enough: almost everything a person owns leaves a mark at the bank once in twelve months.", id="find")

    who = K.table(["Who is asking", "Nominee, or “either or survivor”", "Neither"], [
        ("The bank, for accounts and deposits", "Its claim form, the death certificate, and proof of who you are and where you live. No court paper, no indemnity and no guarantor, whatever the amount. A joint account counts here only if it says “either or survivor”, “former or survivor” or the like.",
         "A joint account without those words belongs in this column. Below ₹15 lakh in all (₹5 lakh at a co-operative bank), with no will and no dispute: also an indemnity, a letter of no objection from the other heirs, and a legal heir certificate or a declaration by someone who knows the family. From there up: a succession certificate, or a legal heir certificate with more papers and perhaps a guarantor. If there is a will, the bank may ask for probate."),
        ("The bank, for the locker", "The same papers. The locker is opened and listed in front of two witnesses.", "Similar papers. No court paper, if nobody in the family objects."),
        ("Each mutual fund house", "Joint holder: a copy of the death certificate, nothing else. Nominee: a request form, the death certificate and the fund statement.",
         "Up to ₹10 lakh at that fund house: also an indemnity, and one affidavit from all the heirs or a family settlement deed, before a notary. Above it: a succession certificate, or the affidavit and the indemnity with a will or a legal heir certificate."),
        ("The demat account, for shares", "The same as for funds, with the new holder’s demat details.", "The same as for funds, but the simpler papers go up to ₹30 lakh."),
        ("The insurer", "Its claim form, the policy and the death certificate. It tells you if it needs more.", "The legal heirs claim. Ask the insurer for its list in writing."),
        ("PPF, post office, senior citizens’ scheme", "The scheme’s form, the passbook and the death certificate. A wife who is the joint holder or only nominee can keep a senior citizens’ account running, if she could have opened one herself, the two of you did not each have your own, and her total stays within ₹30 lakh.",
         "Up to ₹5 lakh: the simpler papers, from six months after the death. Above it: probate, a succession certificate or a legal heir certificate."),
        ("His employer", "Ask for one written list: provident fund, gratuity, unused leave, group life cover, family pension.", "The same list, and the paper each one needs.")],
        cls="wh-who", note="Several websites still print the older limits. These are from RBI’s directions of September 2025, in force since March 2026, and SEBI’s circular of 23 July 2026, in force since August 2026. A bank may set its own limit higher.")

    each = K.table(["Where", "Held", "Nominee", "What they ask for"], [
        ("First fund house", "₹6 lakh", "You", "Form, death certificate, statement"),
        ("Second fund house", "₹8 lakh", "Nobody", "Also the indemnity and the heirs’ affidavit"),
        ("Third fund house", "₹14 lakh", "Nobody", "Also a will or a legal heir certificate, with the indemnity")], num=(1,), note="A made-up family. Had the last two held ₹9 lakh and ₹9 lakh, no will or certificate would be asked for at either, though together they come to ₹18 lakh.")

    body = (
        '<div class="wh-quiet">'
        + K.opening("Nothing has to be decided this week.", "We are sorry. If someone in your family has died, the money will wait for you. A few papers have a date. Here are those dates, who asks for which paper, and what you can leave alone.",
                    "question", p, actions=call() + K.say(WA_DEATH, "WhatsApp us") + "<p class=wh-no>You will not be asked to decide anything.</p>",
                    facts=(("Has a date", "The death certificate, any accident cover, and later his tax return"), ("To begin", "One bank statement and one phone call"), ("Can wait", "Every decision about where the money goes")),
                    meta="We have written “his” and “he”. The rules are the same for a wife, a mother or a child.")
        + K.wide("What does have a date", dates, id="dates")
        + find
        + later("Open this when you are ready to claim. A nominee needs few papers. Without one, the amount decides.", K.section(who, "Who asks for which paper", "Two questions decide it: is there a nominee or a survivor clause, and how much is held there. Look in the passbook or on the deposit receipt for the words “either or survivor”. Every office asks for the death certificate.", "papers", "wide", "wh-p2"))
        + later("₹9 lakh each at two fund houses needs fewer papers than ₹18 lakh at one.", K.wide("The limit is counted at each place, not on the total", each, "It can save a family one certificate.", "each"))
        + later("In bank accounts, funds and shares, a nominee receives and the heirs own.", K.pair(("A nominee", ["Is the person the bank or fund house pays.", "Holds bank money, funds and shares for the heirs. RBI and SEBI both say so in as many words. At a bank, that goes for a joint holder who survives too.", "<b>Life insurance is different.</b> When the nominee is a wife, husband, parent or child, the Insurance Act gives the money itself to that person. Courts have not agreed on what the other heirs may then ask for. See a lawyer before you divide it or give it up."]),
                 ("The heirs", ["Own what he left. Who they are depends on his will or, without one, on the law your family follows.", "Joint holders come first: a nominee is paid only when every joint holder has died.", "If the family does not agree, a lawyer comes before any form. We cannot settle that, and neither can the bank."]),
                 "In bank accounts, funds and shares, a nominee receives and the heirs own", id="nominee"), "The nominee, and the heirs")
        + later("One last return, up to the day he died. Life insurance and what you inherit are not taxed.", K.section('<div class="wh-cols">'
                  "<p><b>His last return.</b> It covers his income up to the day he died. An heir files it, after registering on the income tax site as his representative with his PAN, the death certificate and proof of being an heir.</p>"
                  "<p><b>After that day</b> the income belongs to whoever now owns the money, and goes in their return.</p>"
                  "<p><b>Not taxed:</b> life insurance paid because of a death, and what you inherit. When you redeem his funds one day, the tax is worked out from his purchase price and his purchase date, so keep his old statements.</p>"
                  "<p><b>One caution.</b> His unpaid tax is paid out of what he left. An heir who gives it all away while tax is still due can be asked for it personally, up to the value given away. Settle his tax first, then divide.</p></div>" + tax_foot(), "His tax, and yours", id="tax"))
        + K.pair(("Leave alone for now", ["His funds and shares. Transfer them first. What to keep is a later question.", "The bank account his income comes into. Once it is closed, money sent to it goes back.", "His card, PIN and net banking, even to pay his bills. The claim is the way to that money.", "A loan you were about to clear, until the lender says whether his life was insured.", "Dividing jewellery, cash or property, until you know what he owed."]),
                 ("Say no to", ["Anyone who asks for an OTP, a PIN or a password. That includes us.", "Anyone who says it must be decided this week. That includes us.", "A form with blanks in it.", "A new policy or fund offered at the counter where you came to claim. From 1 January 2027 RBI requires a commercial bank to have your clear consent, and it may not make one product a condition of another.", "A caller who wants a fee to release his money."]),
                 "What to leave alone, and who to refuse", id="refuse")
        + K.section(K.qa([("What we do", "We look at his mutual funds with you: which fund houses hold them, who is named, and what each one asks for. You can ask us about the rest of this page too. If you want to talk about where the money goes after that, you tell us when."),
                          ("What needs somebody else", "Wills, disputes and court papers need a lawyer. Bank, insurance and post office claims are made by the family at their counters. The table above says what to carry."),
                          ("Accounts nobody remembers", 'RBI’s <a href="https://udgam.rbi.org.in" target="_blank" rel="noopener">UDGAM</a> site searches many banks for deposits nobody has claimed. MITRA, on the MF Central site, does the same for mutual fund accounts left untouched for ten years.')]), "What we can do, and what we cannot", id="ask")
        + later("RBI, SEBI, IRDAI and the Income-tax Act, with the day we read each.", K.sources((("RBI, settlement of claims of deceased customers of banks, Directions 2025", "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12901&Mode=0", f"26 September 2025, {READ}"),
                     ("SEBI, transmission of securities, circular of 23 July 2026", "https://www.sebi.gov.in/sebi_data/attachdocs/jul-2026/1784869499027.pdf", READ),
                     ("IRDAI, master circular on protection of policyholders’ interests", "https://irdai.gov.in/document-detail?documentId=5625829", f"5 September 2024, {READ}"),
                     ("RBI, how banks may offer other companies’ products", "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13485&Mode=0", f"15 June 2026, {READ}"),
                     ("Senior Citizens’ Savings Scheme and small savings claims: State Bank of India’s published answers", "https://sbi.bank.in/web/faq-s/faq-scss", READ),
                     ("Insurance Act, 1938: section 39(7), as amended in 2015", "https://www.advocatekhoj.com/library/bareacts/insurance/39.php", f"a copy, {READ}"),
                     ("Pradhan Mantri Suraksha Bima Yojana, claims procedure", "https://www.kotak.com/content/dam/Kotak/form/Revised-claim-procedure-PMSBY.pdf", f"10 June 2021, a bank’s copy, {READ}"),
                     ("RBI, questions on the UDGAM site", "https://www.rbi.org.in/Scripts/FAQDisplay.aspx?Id=166", READ),
                     ("Government of Delhi, registration of births and deaths", "https://des.delhi.gov.in/des/frequently-asked-questions-faq", READ),
                     ("Income-tax Act, 2025: sections 73, 263 and 302, Schedule II", "https://www.incometaxindia.gov.in/", READ)),
                    method="The rules for banks, funds, shares and tax we have read in the original. The senior citizens’ scheme and PPF lines come from the scheme’s own notification and State Bank of India’s published answers. We found no official page we could open for provident fund and employer’s insurance amounts, so we print none."), "Sources, and how we worked it out")
        + K.nexts(("/calculators/capital-gains-tax/", "Tax on a gain", "For the day you redeem something he left."), ("/learn/nominee-or-heir/", "Is a nominee an heir?", "What to set up now, so that the next person has less to do."),
                  ("/income-tax/gifts-and-inheritance/", "Gifts and inheritance", "What is taxed later, when something he left is redeemed or sold as property."))
        + B.trust_box("/income-tax/")
        + f'<p class="wrap wh-paper">From aeternawealth.com/when/someone-has-died/, checked on {CHECKED}. Aeterna Wealth, {PHONE}. The sources are listed on the page.</p></div>')
    K.put(B, urls, p, "When someone has died: what to do first, and what can wait", "What has a date after a death in the family, which papers each bank, fund house and insurer asks for, the 2026 claim limits, and what to leave alone.", body, "0.7")


# ================================================================ money in the bank
# Who opens it: a man of about fifty whose business or property money has just come. Three bankers have called. The worry: tax, and
# being rushed. After a minute he knows it has a kind and an owner, that most of the tax is due on 15 March, and that it can wait safely.
WA_MONEY = "Hello Aeterna, ₹____ has come into my account from ____. What should I keep for tax?"


def money(B, urls):
    from sections.products import pms_spread          # products.py reads this module, so it is asked for here
    p, f, r, R, pm = "/when/money-in-the-bank/", three_crore(), record(), K.inr, pms_spread()
    kinds = K.table(["Where it came from", "What is taxed", "First thing to do"], [
        ("A business, sold whole", "The price less its net worth, worked out by the tax rules. 12.5% if you ran it for more than three years.", "Ask who will work out the net worth. A report on it has to be filed."),
        ("Shares of your own private company, sold", "The price less what the shares cost you. 12.5% if you held them for more than 24 months, your slab rate if less. The ₹1,25,000 a year that is free on listed shares does not apply.", "Get the fair value of the shares in writing. If your price is below it, the tax is worked out on that value."),
        ("A customer paid a large bill", "Only your profit on it. Suppliers, salaries and GST come out first.", "List what is owed out of it. Much of it may already be spoken for."),
        ("A flat or land was sold", "The gain, usually at 12.5%.", nav.link("/when/property-sold/", "The dates start from the day of the deed")),
        ("A dividend from your own company", "All of it, at your slab rate.", "Check the tax the company took off before paying."),
        ("A loan from your own company", "It can be taxed as if it were a dividend.", "Ask before the money is spent. The papers matter."),
        ("A gift, or an inheritance", "Nothing when it comes from a relative or by inheritance. Later income from it is taxed as yours. On a gift from a husband or wife, it is taxed as the giver’s.", "Keep the letter, the will or the claim papers."),
        ("A life insurance claim, after a death", "Usually nothing.", "Keep the claim letter. Nothing has to be invested this month, whoever is calling."),
        ("Land taken by the government", "Usually nothing on the compensation, under the 2013 land law. Interest for a late payment is taxed.", "Keep the award, and ask how much of the sum is interest."),
        ("A bonus", "All of it, but your employer has usually taken the tax off.", "Look at the payslip, not the bank entry.")], cls="wh-kind")
    whose = ("<p><b>Yours.</b> You pay the tax in your own return, and you may invest it or spend it as you like.</p>"
             f"<p><b>Your company’s.</b> The company pays the tax and invests in its own name, after a board resolution. Money the business will not need for some months can wait in a liquid fund in the company’s name. The family can spend it only when it is paid out as salary or dividend, and that is taxed again. On a dividend of ₹1 crore, someone with no other income pays {R(f['dividend'])}.</p>"
             "<p><b>The HUF’s.</b> It has its own PAN and its own return, and the karta invests in its name. The money belongs to the whole family, not to the karta alone.</p>")
    led = K.ledger([("Price received", R(f["price"]), ""), (f"Net worth, by the tax rules {K.ref(1)}", R(f["worth"]), "less"), ("Gain", R(f["gain"]), "sum"),
                    (f"Tax on the year, the gain and ₹18 lakh of business income together {K.ref(2)}", R(f["all"]), ""),
                    (f"Already paid by 15 December {K.ref(3)}", R(f["paid"]), "less"), ("To pay by 15 March 2027", R(f["due"]), "total")])
    led2 = K.ledger([("Price received", R(f["price"]), ""), ("Tax to pay by 15 March 2027", R(f["due"]), "less"), ("What is his to keep", R(f["left"]), "sum"),
                     ("Two years of running the house, at ₹1 lakh a month", R(f["home"]), "less"), ("His daughter’s course, from July 2028", R(f["course"]), "less"),
                     ("Money nobody needs for ten years", R(f["long"]), "total")])
    wait = K.table(["Where", "Who stands behind it", "When it comes back", "Good for"], [
        ("Savings account", "The bank. Deposit insurance covers ₹5 lakh.", "The same day", "This month’s spending"),
        ("Fixed deposit ending before 15 March", "The bank, with the same ₹5 lakh", "On its date. Earlier, with less interest", "The tax"),
        ("Treasury bill", "The Government of India", "On its date, within a year. Earlier, at the day’s price", "The tax, and money with a date"),
        ("Liquid mutual fund", "Short loans to banks, companies and the government. Not insured.", "Usually the next working day", "The rest, while you think")],
        note=f"We looked at the {r['n']} liquid funds with a three-year record, Regular plans. {'Not one has had' if not r['bad'] else str(r['bad']) + ' of them have had'} a losing month in those three years. In the past year they returned between {r['lo'] * 100:.1f}% and {r['hi'] * 100:.1f}%, and the middle one {r['mid'] * 100:.1f}%. That is the past, and it can change. A deposit stays with your bank; we keep it on your page.")
    act = K.act_by(date(2027, 3, 15), f"Pay {R(f['due'])}", "The business was sold on 18 December, after the third instalment of advance tax. So the tax on the gain is due with the last one, on 15 March, and there is no interest for the instalments that came before the sale of the business.") if date.today() <= date(2027, 3, 15) else ""
    bonus = K.ledger([("Bonus", R(f["bonus"]), ""), ("Tax the employer took off", R(f["bonus_tax"]), "less"), ("What reached the bank", R(f["bonus"] - f["bonus_tax"]), "total")])
    body = (
        K.opening("The money has come. Let it sit for a week.", "First find out what kind of money it is, and what tax it owes. Then give it a safe place to wait. Where it should go comes third, whoever is calling.",
                  "said", p, actions=K.say(WA_MONEY, "Tell us what has come") + call("Or call today", ""),
                  slips=(K.slip("₹3,00,00,000 credited to your account, 18 December", "stub"), K.slip("Sir, a special rate for you, only till Friday."), K.slip("Is all of this mine?", "note")))
        + K.wide("What kind of money is it?", kinds, "Ten kinds of money look the same in a bank statement. The tax on them runs from nothing to more than a third of the whole.")
        + later("The name on the account decides who is taxed: you, your company or the HUF.", K.section(f'<div class="wh-three">{whose}</div>', "Whose money is it?", "The name on the account decides who is taxed, and in whose name it can be invested.", "whose"))
        + K.sheet("A printing business, sold whole on 18 December 2026", led, notes=(
            "Assets less loans came to ₹60 lakh on that day. Machines go in at their value for tax, and any revaluation is left out, so this can differ from the balance sheet. A report on it has to be filed. He had run the business since 2009, so the gain is long term. The price is assumed to be no lower than the value the tax rules give the business.",
            "New regime, resident, no other income. The gain is taxed at 12.5%. Surcharge and cess are in the figure.",
            f"Three instalments on the {R(f['usual'])} he would have owed without the sale of the business."),
            total=K.words(f["price"]), foot="A made-up owner, aged 52. Tax worked with the same engine as our calculators.", id="worked", heading="₹3 crore, worked through", line=f"Of every ₹100 that came in, about ₹{f['due'] / f['price'] * 100:.0f} is not his.")
        + (K.section(act, "", "", "march", "act") if act else "")
        + K.consequence("What if he remembers the tax in July?", f"It costs {R(f['late'])} in interest.", "<p>Miss 15 March and the last day of March, and the rule that spared him the earlier instalments no longer helps. Interest then runs on all of them, and at 1% a month from April until he pays.</p>", "Worked for payment in July 2027 with his return. Income-tax Act, 2025, sections 424 and 425.")
        + K.aside("If part of it is for a house", "<p>Ask before 15 March, and before the money is spent. The law has a relief when the price of something other than a house goes into one house in India. Whether it covers a business sold whole depends on the facts, so it is not in the sums above. If it does, the tax could be lower.</p>", "It may reduce this tax.", "house")
        + later("A deposit, a Treasury bill or a liquid fund. At any one bank only ₹5 lakh is insured.", K.wide("Where it can wait safely", wait, f"With ₹3 crore in one bank, ₹5 lakh is insured and ₹2.95 crore rests on the bank itself. That is no reason to panic about a sound bank. It is a reason not to leave it all in one place for a year.", "wait"))
        + K.section('<div class="wh-two flip"><div>' + led2 + "</div><div><p>Only now is there a question about investing, and it is about the last line.</p><p>That money can go into equity funds in parts, over months. A portfolio manager needs at least ₹50 lakh in one account, and an alternative fund usually ₹1 crore, so both are open to him. "
                    f"With a portfolio manager, the choice is what matters. ₹50 lakh put in three years ago became at least ₹{pm['top'] / 1e5:.1f} lakh with the strongest tenth of the {pm['n']} large and multi cap strategies we rate, and at most ₹{pm['low'] / 1e5:.1f} lakh with the weakest, after fees. {nav.link('/invest/pms/', 'How we choose')}</p><p class=\"kt-fine\">As managers report it, not verified by SEBI. Past performance may or may not be sustained in future.</p>"
                    "<p>Your money never passes through us. It goes from your bank to the fund house, manager or platform.</p></div></div>", "Then, where it goes", "The dates come first. What is left after them is the money that can grow.", "goes", "goes")
        + later("A bank now needs your clear consent, and may call only between 9 and 7. Four questions to ask every caller, us too.", K.pair(("What a commercial bank must do from 1 January 2027", ["Check that a product suits you before offering it.", "Have your clear consent. It may not tie one product to another.", "Call only between 9 in the morning and 7 in the evening, unless you agree otherwise, and visit only if you say yes.", "Refund all you paid if it is shown that you were given the wrong product. Complain within 30 days of getting the papers, unless that product’s own regulator sets another limit."]),
                 ("What to ask anyone who calls, us included", ["What are you paid if I say yes, and by whom?", "If I need the money in six months, what do I get back?", "Who owes me this money, if something goes wrong?", "Will you put that in writing?"]),
                 "Three bankers have called", id="calls"))
        + later("The employer has already taken the tax. ₹8.26 lakh reaches the bank.", K.section('<div class="wh-side"><div>' "<p>She earns ₹28 lakh, and the bonus takes her to ₹40 lakh. The tax has gone before the money arrives, so nothing more is due in March unless she has other income. If the family has no reserve, six months of spending comes first. An expensive loan comes next. What is left can go in over a year.</p></div><div>" + bonus + "</div></div>" + tax_foot(), "A smaller one: a bonus of ₹12 lakh", "Here the bank entry is already after tax."))
        + K.sources((("Income-tax Act, 2025, with the Finance Act, 2026: sections 2(40), 2(101), 72, 77, 79, 86, 99, 197, 403 to 408, 424 and 425", "https://www.incometaxindia.gov.in/", READ),
                     ("Deposit Insurance and Credit Guarantee Corporation, questions and answers", "https://www.dicgc.org.in/faqs", READ),
                     ("RBI, how banks may offer other companies’ products", "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13485&Mode=0", f"15 June 2026, {READ}"),
                     ("Our own ratings of liquid funds and portfolio managers", "/method/", f"data to {B.dmy(B.DATA_AS_OF)}")),
                    method="The tax is worked for the whole year with the sale of the business and once without it, using the engine behind our income tax calculator. Fund figures are recounted each time the site is built. Returns of portfolio managers are after fees, and those that closed during the three years are not in the count.")
        + K.nexts(("/income-tax/advance-tax-calculator/", "Advance tax calculator", "Put in your own receipt and see what is due on 15 March."),
                  ("/learn/sip-vs-lump-sum/", "All at once, or month by month?", "What spreading it has done in the past, and what it cost."),
                  ("/invest/pms/", "Portfolio managers", "What ₹50 lakh gets you there, and when it adds something."))
        + B.trust_box("/income-tax/"))
    K.put(B, urls, p, "A large sum in the bank: what to do first, tax and a safe place", "₹3 crore has come in. What kind of money it is, whose it is, the tax due on 15 March 2027 worked out, where it can wait safely, and only then where it goes.", body)


# ================================================================ a property
# Who opens it: an owner with a buyer found, or the deed just done. The worry: how much goes in tax, and which date is missed first.
# After a minute they know the tax is on the gain, the ways to handle it, and which date is theirs.
WA_PROPERTY = "Hello Aeterna, we are selling a property. Price ₹____, purchased in ____ for ₹____. The deed is on ____."


def prop(B, urls):
    p, f, R = "/when/property-sold/", flat(), K.inr
    (y1, c1, a1, b1), (y2, c2, a2, b2) = f["rates"]
    steps = [
        dict(when="15 January 2027", title="The deed", now=True, body=f"<p>The buyer keeps back 1% for tax and pays you the rest: {R(f['tds'])} on ₹1.5 crore. It must show against your PAN. This applies from a price of ₹50 lakh, or a registered value of ₹50 lakh.</p>"),
        dict(when="15 March 2027", title="Advance tax", body=f"<p>For a deed on 15 January the whole tax is due by this date: {R(f['march'])}, after the 1%. If you will use bonds or a house, decide before this date and pay on what is left. <b>If you are 60 or more and have no business income, skip this date.</b></p>"),
        dict(when="15 July 2027", title="Bonds, six months from the deed", body="<p>Up to ₹50 lakh of the gain, in bonds of NHAI, REC or another issuer the government has named. The money is locked for five years.</p>"),
        dict(when="31 July 2027", title="Your return", body="<p>If the money is for a house you have not found yet, whatever is unspent goes into a capital gains account at a bank by this date, before you file. Leave it in your savings account and the relief is lost.</p>"),
        dict(when="15 January 2029", title="Another house, purchased", body="<p>Two years from the deed. One purchased up to a year before the deed counts too. It must be in India. When the gain is ₹2 crore or less you may choose two houses instead of one, once in a lifetime.</p>"),
        dict(when="15 January 2030", title="Or built", body="<p>Three years from the deed for a house you construct. What is still in the account that day is taxed.</p>")]
    find = "<div class=wh-find><p><b>Papers to find now</b></p><p>The deed by which it became yours, bills for work done on it, the broker’s bill, the registered value of the area, and the PAN of every owner.</p></div>"
    way = lambda x: (R(x[1]), x[2], R(x[0]))
    ways = K.table(["What the owner does", "Gain still taxed", "Lower way", "Tax on it", "What it asks of him"], [
        ("Pays the tax", *way(f["pay_way"]), "Nothing. The money is free from that day."),
        ("Puts ₹50 lakh in the bonds", *way(f["bond_way"]), "₹50 lakh locked for five years. A loan against the bonds brings the tax back."),
        ("Purchases a house for ₹1 crore", *way(f["part_way"]), "Kept for three years, or the relief is taken back."),
        ("Purchases a house for ₹1.20 crore or more", *way(f["nil_way"]), "The same three years, and most of the money is in property again.")], num=(1, 3), cls="wh-ways",
        note=f"With a house, the 20% way wins: the house comes off a gain that inflation has already made smaller, {R(f['indexed'])} in place of {R(f['gain'])}. That is our reading of sections 82 and 197(3), and we have found no official example. Read the other way, the third row is {R(f['part_way'][3])} and it takes a house of ₹1.40 crore to owe nothing. Have whoever files your return confirm it before you choose the house.")
    when = K.table(["Your deed", "The tax is due"], [
        ("Any day, if you are 60 or more in that tax year, live in India and have no business income", "<b>With your return, by 31 July.</b> You owe no advance tax, so 15 March and its interest are not for you."),
        ("1 April to 15 December", "<b>In parts,</b> from the next of 15 June, 15 September and 15 December. All of it by 15 March."),
        ("16 December to 15 March", "<b>15 March.</b>"),
        ("16 to 31 March", "<b>31 March.</b>")], cls="wh-kind")
    led = K.ledger([("Price of the flat", R(f["price"]), ""), ("Broker and legal cost of the sale", R(f["spent"]), "less"), ("What it cost in 2003", R(f["cost"]), "less"), ("Gain", R(f["gain"]), "total")])
    h = parents()
    four = ('<div class="wh-four"><p>A flat in Dwarka, purchased in 2003 for ₹8 lakh. The owner is 52 and salaried. What he does with the gain, and the tax:</p><ul>'
            + "".join(f"<li><span>{n}</span><b>{R(f[k][0])}</b></li>" for n, k in (("Pays the tax", "pay_way"), ("₹50 lakh in the bonds", "bond_way"), ("A house for ₹1 crore", "part_way"), ("A house for ₹1.20 crore or more", "nil_way")))
            + "</ul><p class=kt-fine>The two lines with a house follow our reading of the law. Have whoever files your return confirm it before you choose the house.</p></div>")
    keep = K.ledger([("Price of the flat", R(f["price"]), ""), ("Broker and legal cost of the sale", R(f["spent"]), "less"), ("Tax, if he only pays it", R(f["pay"]), "less"), ("What is his to keep", R(f["price"] - f["spent"] - f["pay"]), "total")])
    led3 = K.ledger([("Price of the flat", R(h["price"]), ""), ("Broker and legal cost of the sale", R(h["spent"]), "less"), ("Its value on 1 April 2001", R(h["cost"]), "less"), ("Gain", R(h["gain"]), "sum"), ("Tax at 12.5%", R(h["tax"]), "total")])
    low = lambda a, b: (R(a) + (" (lower)" if a < b else ""), R(b) + (" (lower)" if b < a else ""))
    two = K.table(["Purchased", "12.5% of the plain gain", "20% after raising the cost for inflation"], [
        (f"In {y1}, for {K.words(c1)}", *low(a1, b1)), (f"In {y2}, for {K.words(c2)}", *low(a2, b2))], num=(1, 2),
        note="Same price, same costs, before surcharge and cess. The price index was 109 in 2003-04 and 167 in 2010-11, and is 384 this year. Only for residents, on property acquired before 23 July 2024. For everyone else it is 12.5%.")
    body = (
        K.opening("A flat is being sold. How much of it do you keep?", "Most of it. The tax is on the gain, not on the price, and bonds or another house can bring it down. Six dates follow the deed. Which of them is yours depends on the day of the deed and on your age.",
                  "answer", p, actions=K.say(WA_PROPERTY, "Tell us about the property"), meta="Property held for more than 24 months. If you held it for less, the gain is taxed at your slab rate and there is no relief for bonds or a house.",
                  figure='<p class="wh-was"><b>Was it your parents’ flat?</b> Your cost is what they paid, or its value on 1 April 2001 if they had it before then. <a href="#inherited">See one worked out</a></p>')
        + K.spine(steps, "Six dates, starting with the deed", "Here the deed is on 15 January 2027. Four of the six move with yours. 15 March and 31 July follow the tax year.", rail=find, name="The dates")
        + K.wide("Your deed, and the day the tax is due", when, "Look for your line. For many who have retired, it is the first.", "due")
        + K.section(four + K.fold("The gain, the rates, and what each one asks", '<div class="wh-two rev"><div><p>A flat in Dwarka, purchased in 2003. Its owner is 52 and earns a salary of ₹20 lakh, and his employer takes care of the tax on that.</p><p>Four things he can do with the gain are below. The law lets him work out the tax in two ways and pay the lower. The tax shown is what the flat adds to his year, with surcharge and cess.</p></div><div>' + led + "</div></div>" + ways), "₹1.5 crore, worked four ways", "He need not choose only one. Bonds and a house can be used together.", "worked", "goes")
        + K.section(f'<div class="wh-two flip"><div>{keep}</div><div><p>The tax waits too, until 15 March: in a deposit that ends before that day. Nothing else has to be decided this month.</p>'
                    f'<p>At any one bank only ₹5 lakh is insured, so the rest can wait in more than one place: a deposit, a Treasury bill, a liquid fund.</p><p>{nav.link("/when/money-in-the-bank/#wait", "Where it can wait safely")}</p></div></div>', "What is left, and where it can wait", id="left")
        + later(f"The same price, a cost from 2001, and tax of {R(h['tax'])}.", K.section(f'<div class="wh-two rev"><div><p>A father purchased a flat in 1994 for {K.words(h["paid"])}. On 1 April 2001 it was worth {K.words(h["cost"])}. He left it to his daughter in 2022, and she is selling it now, at the same price and on the same day as the flat above.</p>'
                    f'<p>Her cost is the value in 2001, because he had the flat before then. It cannot be more than the registered value of that day. His years count as hers, so the gain is long term although she has had the flat for less than five years.</p>'
                    f'<p>The 20% way raises {K.words(h["cost"])} to {K.words(h["cost"] * CII[2026] // CII[2001])}, 384 over 100. Before surcharge and cess it comes to {R(h["indexed"])}, against {R(h["plain"])} at 12.5%. Counted only from 2022, it is higher still. She pays 12.5%.</p></div><div>{led3}'
                    '<p class="kt-fine">She earns a salary of ₹20 lakh, like the owner above. Tax with surcharge and cess. Income-tax Act, 2025, sections 72, 73 and 197.</p></div></div>'
                    '<p class="wh-heirs"><b>Did it come to two or three of you?</b> Each has a share of the gain, a return, and a ₹50 lakh limit for bonds. Papers to find: their deed, the will or the family’s settlement, and a registered valuer’s report of the value in 2001.</p>',
                    "If it was your parents’ flat", "The same sum, with an older cost.", "inherited"))
        + K.consequence("Nobody reminds you of 15 March.", f"He is 52, so it applies to him. If he misses it and pays in July with his return, the interest on this flat is {R(f['late'])}.",
                        "<p>Gains after 15 December are due with the last instalment of advance tax. Pay in full by then, or at the latest by 31 March, and the earlier instalments are forgiven. After that, interest runs on all of them.</p>", "Income-tax Act, 2025, sections 408, 424 and 425. Worked for the owner who pays the tax. Section 403(3) spares a resident of 60 or more with no business income.")
        + later("For a flat of 2003 the plain way is lower. For one of 2010 it is the other.", K.aside("Two ways to work out the tax. You pay the lower", two, "An old purchase is not always better off with the inflation route. The size of the rise decides."))
        + K.pair(("Before the deed", ["Compare the price with the registered value. If that value is more than 110% of your price, you are taxed on it, whatever you were paid.", "Take the money through the bank, before or on the day of the agreement, so that the agreement’s date can count.", "If it came to you by will or as a gift, your cost is what the earlier owner paid, with later improvements. If it has been in the family since before April 2001, its value on 1 April 2001 can be used.", "If the flat has two real owners, each has a gain, a return and a ₹50 lakh limit for bonds.", "If the owner lives abroad, the buyer has to keep back far more than 1%. Tell us before the deed."]),
                 ("After it", ["Keep the gain apart from the rest of the money, in its own deposit.", "Money that will become a house within two years stays out of shares and equity funds. The date is fixed; the market is not.", "Check that the 1% has reached your tax account before you file.", "If you use bonds, do it in the first five months. The last week is when forms go wrong."]),
                 "Easy to get right, costly to forget")
        + later("The house rule looks at the whole price, not only the gain.", K.section('<div class="wh-three">' "<p>The house rule changes. For anything other than a house, the law looks at the whole price and asks how much of <em>that</em> went into a home.</p>"
                  "<p>A plot goes for ₹45 lakh, with a gain of ₹40 lakh. The family puts ₹36 lakh into a house. That is 80% of the price, so 80% of the gain is free of tax, and ₹8 lakh is taxed. Had it been a house, ₹36 lakh would have covered ₹36 lakh of gain, and only ₹4 lakh would be taxed.</p>"
                  "<p>You lose this one if you already own more than one other house on that day, or if you purchase a second new house within two years, or build one within three.</p></div>" + tax_foot(), "If it was land or a shop", "A smaller case, and a different sum."))
        + later("Your return, the deed and the bonds each need somebody else.", K.section(K.qa([("What we do", "We go through this page with you, with your own figures and dates, and look after what is left to invest."),
                          ("What others do", "Whoever files your return confirms the tax. A lawyer for the deed. Your bank for the capital gains account. The bond issuer, directly or through your bank or broker, for the tax-saving bonds. Bond rates change, so ask on the day.")]), "Who does what"))
        + K.sources((("Income-tax Act, 2025: sections 2(101), 72, 73, 78, 82, 85, 86, 197, 393, 403, 408 and 425", "https://www.incometaxindia.gov.in/", READ),
                     ("Finance Act, 2026: return dates, section 66", "https://www.incometaxindia.gov.in/", READ),
                     ("Gazette, cost inflation index for 2026-27: 384", "https://egazette.gov.in/WriteReadData/2026/274522.pdf", f"15 July 2026, {READ}"),
                     ("Gazette, cost inflation index for earlier years: 100, 109 and 167", "https://egazette.gov.in/WriteReadData/2017/176464.pdf", f"5 June 2017, {READ}")),
                    method="The tax is the owner’s whole tax for the year with the gain, less his tax without it, from the engine behind our calculators. The 20% way uses the cost raised by the price index. In each row the relief comes off the gain in both ways, and the lower tax is shown.")
        + K.nexts(("/calculators/property-sale/", "Tax when a property is sold", "Your price, your year of purchase, your dates."),
                  ("/income-tax/property/", "Tax on a flat or land", "The rates, the relief and the forms, rule by rule."),
                  ("/income-tax/nri/", "The owner lives abroad", "What the buyer has to keep back, and how it is refunded."))
        + B.trust_box("/income-tax/"))
    K.put(B, urls, p, "Property sale: the tax, the dates, and what you keep", "A ₹1.5 crore flat worked four ways: pay the tax, use bonds, or purchase another house. Six dates that start with the deed, and which of them is yours.", body)


# ================================================================ retiring
# Who opens it: a couple a few months either side of the last salary, or their son. The worry: that it runs out, or that they choose
# wrongly in the first month. After a minute they know that ₹1 lakh from ₹2 crore is too much, what makes it last, and what to do first.
WA_RETIRE = "Hello Aeterna, I am retiring in ____. We will have about ₹____ and need ₹____ a month."


def retire(B, urls):
    p, R, cr = "/when/retiring/", K.inr, lambda v: f"₹{v / 1e7:.2f} crore"
    (m, mix), less = drawdown(.4), drawdown(.4, 75000)[1]
    al, no = drawdown(1)[1], drawdown(0)[1]
    now, now2 = (round(x * 1.06 ** ((len(m) - 2) // 12)) for x in (100000, 75000))
    left, left2 = mix[-1] / now / 12, less[-1] / now2 / 12
    say = lambda y: {1: "about a year", 4: "about four years", 15: "about 15 years"}.get(round(y), f"about {round(y)} years")
    month = lambda t: date(int(t[:4]), int(t[5:]), 1).strftime("%B %Y")
    last, gone = month(m[-1]), next((month(t) for t, v in zip(m, al) if v <= 0), None)
    assert gone, "the all-in-shares line no longer runs out: rewrite the sentence"
    v, fell = 1, 1
    for x in whole("flexi-cap")[1][:24]:
        v *= 1 + x
        fell = min(fell, v)
    end = f"{say(left)} left"
    fig = K.figure(K.lines([("₹1 lakh", [x / 1e7 for x in mix], "main"), ("₹75,000", [x / 1e7 for x in less], "quiet")],
                           [(m.index(f"{y}-12"), str(y)) for y in (2007, 2011, 2015, 2019, 2023)], fmt=lambda x: f"₹{x:.1f} cr", zero=True, mark=(len(mix) - 1, end), at=[f"{date(int(q[:4]), int(q[5:7]), 1):%B %Y}" for q in m[:len(mix)]]),
                   "₹2 crore at the end of 2007, with ₹1 lakh or ₹75,000 a month taken out, raised by 6% every year. What was left at each month’s end.")
    years = K.table(["Taken in the first month", "At 7% a year", "At 8%", "At 9%"], [(R(x), *(f"{lasts(x, y)} years" for y in (.07, .08, .09))) for x in (60000, 75000, 100000)], num=(1, 2, 3), fit=True,
                    note="From ₹2 crore, raised by 6% every year. A steady return after tax, which no market gives. Use it to see how much the first figure matters.")
    c = [("₹1 lakh a month, from today", lasts(100000, .08), 58), ("₹75,000 a month instead", lasts(75000, .08), 58),
         ("Work two more years and leave the ₹2 crore alone", lasts(100000 * 1.06 ** 2, .08, 20000000 * 1.08 ** 2), 60),
         ("₹30,000 of it from a pension that stays the same", lasts(100000, .08, other=30000), 58), ("₹30,000 of it from rent that rises with prices", lasts(100000, .08, other=30000, other_rise=.06), 58)]
    change = K.table(["He is 60, she is 58", "It lasts", "She is then"], [((x, f"{n} years", str(age + n)), "me" if not i else "") for i, (x, n, age) in enumerate(c)], num=(1, 2), fit=True,
                     note="₹2 crore, at a steady 8% a year after tax, with spending rising 6% a year.")
    comes = K.table(["What arrives", "Tax on it", "Check"], [
        ("Provident fund", "Nothing, after five years of continuous service. The yearly interest on your own payments above ₹2.5 lakh a year is taxed", "Add up the years with earlier employers, if you moved the balance each time"),
        ("Gratuity", "Nothing for government staff. For others, free up to a limit the government sets", "Ask your employer for the working"),
        ("Pay for unused leave", "The same: free for government staff, up to a limit for others", "The limit is for your whole working life"),
        ("Pension taken as a lump sum", "Free for government staff. For others, a third is free if you also got gratuity, and half if you did not", "The monthly pension that remains is taxed as salary"),
        ("NPS lump sum", "Free up to 60% of the total", "If you were not in government service you may now take up to 80%, or all of it up to ₹8 lakh. Only 60% is free of tax. The rest pays you a pension, which is taxed")], cls="wh-kind")
    pots = K.ledger([(f"Two years of spending, in deposits and liquid funds {K.ref(1)}", R(1800000), ""), (f"Senior citizens’ savings scheme, in his name {K.ref(2)}", R(3000000), ""),
                     (f"Years three to seven, in high-quality bond funds {K.ref(3)}", R(7200000), ""), (f"The years after that, in equity funds {K.ref(4)}", R(8000000), ""), ("Total", R(20000000), "total")])
    body = (
        K.opening("You are retiring. How much can you take each month?", f"From ₹2 crore, ₹1 lakh a month is too much for two long lives. A couple who began at the end of 2007, just before shares lost {(1 - fell) * 100:.0f}% of their value, would now draw {R(now)} a month and have {cr(mix[-1])} left. That is {say(left)} of spending.",
                  "finding", p, figure=fig, actions=K.say(WA_RETIRE, "Tell us your three figures"),
                  meta=f"To {last}. Worked from the middle flexi cap and corporate bond fund of each month, Regular plans, after expenses and before tax. Only ten flexi cap and five corporate bond funds go back to 2007, and funds that have since closed are not in it. The past is not a promise.")
        + K.section('<div class="wh-three">' f"<p><b>₹75,000 a month</b> in the same funds, over the same years, leaves {cr(less[-1])}. That is {say(left2)} of spending, not {say(left).replace('about ', '')}. The first figure made the difference.</p>"
                  f"<p><b>Both held four parts in ten in shares,</b> brought back to that share once a year. After the fall, that yearly step moved money out of bonds and into shares while they were low.</p>"
                  f"<p><b>Either end did worse</b> at ₹1 lakh. All in shares, the money ran out in {gone}. With none in shares, {cr(no[-1])} is left, {say(no[-1] / now / 12)} of spending.</p></div>", "What the lines say")
        + K.wide("What makes it last longer", change, "One of them may live past 90. ₹1 lakh a month does not reach that far.", "longer")
        + later("At 8% a year, ₹1 lakh a month lasts 20 years and ₹60,000 lasts 40.", K.wide("How long ₹2 crore lasts", years, "The first month’s figure decides more than the return does."))
        + K.consequence(f"₹1 lakh today is {K.words(round(100000 * 1.06 ** 20))} a month in twenty years.", "That is only prices rising at 6% a year, with nothing new in the shopping bag.",
                        "<p>A deposit, a pension and the senior citizens’ scheme pay the same rupees every year. They are good for the first part of the money. Something else has to do the rising.</p>")
        + K.sheet("The first page for a couple of 60 and 58", pots, notes=(
            "₹75,000 a month for 24 months. When shares fall, the house runs from here and nothing is redeemed in a hurry.",
            "The most one person can put in is ₹30 lakh. She can open her own when she is 60. It pays every quarter, at a rate fixed on the day you open it.",
            "This refills the first line. It moves a little, and rarely by much.",
            "Four tenths of the money, the same share as in the drawing above."),
            total="₹2 crore", foot="A made-up couple with no pension and no loan, who have settled on ₹75,000 a month. At 8% a year it lasts 29 years.", heading="Where each rupee waits for its year", line="Each part has a job and a date. That is easier to live with than a list of products.", id="page")
        + later("Most of it is free of tax up to a limit. From NPS, 60% is.", K.section(comes, "What arrives in the last month, and what is taxed", "Ask for each figure in writing. Your employer deducts tax on what it thinks is taxable.", "comes", "wide"))
        + K.pair(("In the first month", ["Do nothing with the lump sum except keep it safe. Your bank will call. It can wait.", "Write down what you spend, for the last six months, from the bank statement.", "Once you are 60 and have no business income, you owe no advance tax. What is due is paid with your return.", "Put both names, and a nominee, on every account.", "Check your health cover. The employer’s usually ends with the job."]),
                 ("Easily regretted", ["Clearing a small home loan with money you need for the first two years.", "Lending to family out of the first two lines of the page.", "A policy with a long lock-in, offered as a pension.", "Moving everything to one name to save tax. When a husband or wife is given money, the income on it is usually still taxed on the giver."]),
                 "Slow is safe here", id="first")
        + K.aside("If a pension covers most of the month", "<p>Then the savings have another job. They pay for a hospital bill, a wedding, a new roof, and for the one who is left with a smaller family pension.</p><p>Keep two years of the gap, and the money for illness, in deposits. What nobody will touch for seven years or more can be in funds, in a smaller part than you had while working. If the pension covers everything and you sleep well, leaving it all in deposits is a fair choice too.</p>", "The page above is for a couple with no pension.", "pension")
        + later("You need three figures: what they have, what they spend, and what comes in.", K.aside("If you are the son or daughter reading this", "<p>Sit with them and the bank statement for an hour. You need three figures: what they have, what they spend, and what comes in without touching savings, such as a pension or rent.</p><p>If ₹60,000 of a ₹90,000 month is covered by pension and rent, savings have to find ₹30,000, and the whole page above changes. ₹60 lakh can then do what would otherwise take ₹1.8 crore.</p>" + tax_foot(), "A smaller case than the one above."))
        + K.sources((("Income-tax Act, 2025: sections 19 and 99, Schedule II and Schedule XI", "https://www.incometaxindia.gov.in/", READ),
                     ("Senior Citizens’ Savings Scheme, 2019: State Bank of India’s published answers", "https://sbi.bank.in/web/faq-s/faq-scss", READ),
                     ("PFRDA, exits and withdrawals under NPS, as last amended on 20 July 2026", "https://www.pfrda.org.in/regulatory-framework/regulations", READ),
                     ("Monthly NAVs of flexi cap and corporate bond funds, from AMFI", "/method/", f"to {last}")),
                    method="The first month is January 2008. At the start of each month the amount is taken from both parts. What stays earns that month’s middle return. Once a year the amount goes up by 6% and the split is brought back to 40 and 60. Limits for gratuity and leave are set by notification, and we print none because we could not open the current ones.")
        + K.nexts(("/calculators/monthly-income/", "How long the money will last", "Your own sum and your own month, in good years and bad."),
                  ("/learn/stp-and-swp/", "How do savings become a monthly income?", "Which part pays which year, and how it is set up."),
                  ("/invest/deposits-and-schemes/", "Deposits and schemes", "What each one pays, and how you get out."))
        + B.trust_box("/income-tax/"))
    K.put(B, urls, p, "Retiring: how much a month, and what to do first", "₹2 crore, ₹1 lakh or ₹75,000 a month, begun just before the 2008 fall: what was left, and what makes it last. What is taxed when you retire, and a first page for a couple.", body)


# ================================================================ leaving a bank or an app
# Who opens it: someone whose banker has changed three times, or an app user who wants a person. The worry: tax, a gap, an awkward
# conversation. After a minute they know nothing is redeemed, nobody's permission is needed, and that it takes about two weeks.
WA_LEAVE = "Hello Aeterna, my funds are with ____ now. I would like to know what moving them involves."


def leave(B, urls):
    p, R, f = "/when/leaving-your-bank/", K.inr, moving()
    what = K.table(["What you have", "What happens to it"], [
        ("Mutual funds through a bank or another distributor", "One form for each fund house. The units, the purchase dates and the cost stay as they are. Only the name of the firm looking after them changes. Units held in a demat account follow a different process, so ask before you fill in anything."),
        ("Mutual funds you hold direct, on an app", "Leave them. Moving to a plan that comes through a distributor counts as redeeming, and the gain is taxed. We put them on your page as they are."),
        ("Shares in a demat account", "They stay there. A page about your money needs only the statement."),
        ("Deposits, the savings account, the locker", "They stay with your bank. Keep the account, because your monthly instalments are paid from it."),
        ("Insurance", "Stays with the insurer. Nothing changes. Do not stop a policy because you are changing banks."),
        ("A portfolio manager", "Stays with the manager, under your agreement. Read the exit fee before you end anything."),
        ("A loan against your units", "Clear it or keep it, but ask the lender first. Units pledged to a lender cannot be redeemed until it lets them go.")], cls="wh-kind")
    steps = K.table(["Day", "What you see"], [
        ("The day you decide", "You fill in the form for each fund house. Your old bank does not have to agree, and does not have to be told."),
        ("Next working day", "An SMS says that a change has been asked for. If you did not ask for it, you have three days to object."),
        ("Eleven working days or so later", "The change is made. You, the old firm and the new one each get an email."),
        ("The next statement", "Check three things: the new name on every folio, the same number of units, and every monthly instalment still going through.")], cls="wh-dates")
    cost = K.ledger([("Funds held", (R(f["worth"]), R(f["worth"])), ""), ("Gain that is taxed now", ("₹0", R(f["gain"])), ""), ("Tax", ("₹0", R(f["tax"])), "less"), ("Still invested the next day", (R(f["worth"]), R(f["worth"] - f["tax"])), "total")],
                    head=("", "The form", "Redeem, and start again"), note="A made-up couple: ₹84 lakh in 17 funds, ₹31 lakh of it gain, all held for more than a year, and a pension of ₹14 lakh. Exit loads, and days out of the market, would come on top.")
    letter = ("<p>Dear ____,</p><p>I am looking again at who takes care of our investments. Could you please answer these in writing?</p><ol><li>When did you last review everything we hold, and may I see it?</li>"
              "<li>Why this fund, and not another of the same kind?</li><li>What would you redeem today, and why have we kept it?</li><li>What do you or your bank earn each year from what we hold?</li>"
              "<li>If your job changes, who picks up the phone?</li></ol><p>Thank you.</p>")
    why = ("A review leaves a paper behind. If there is none, you have learned something.", "The answer should say what else was looked at, and why it was passed over.", "Somebody who knows your funds has a view on each one, and can say it in a line.",
           "On a regular plan the fund house pays them a commission. You may ask how much.", "Bankers move on. You want to know who will still have your papers.")
    body = (
        K.opening("Leave your bank. Keep every fund.", "Changing who looks after your funds costs nothing and takes about two weeks. You do not redeem anything, so there is no tax and no day out of the market. Your old bank’s permission is not needed. Before you move, ask it five questions. It may answer them well.",
                  "question", p, actions=K.say(WA_LEAVE, "Ask what moving involves"), facts=(("Tax", "₹0"), ("Units redeemed", "Not one"), ("How long", "About two weeks"), ("Letter from the old bank", "Not needed")))
        + beside(K.sheet("Five questions for whoever has them now", letter, why, total='<button type="button" class="wh-copy" data-copy hidden>Copy the letter</button>', foot="Copy it, change it, send it. It works on us too.", heading="First, give them a fair chance", line="A good banker answers this in a day. If yours does, stay. You will have a better banker for having asked.", id="letter"), "Why ask each one")
        + K.wide("What moves, and what stays", what, "Most of what you own does not move at all.")
        + K.aside("Do not redeem in order to move", cost, f"If someone tells you to redeem first and invest again with them, this is the bill: {R(f['tax'])}.", "cost")
        + K.wide("The two weeks, day by day", steps, "", "days")
        + K.pair(("If you were given something you did not understand", ["From 1 January 2027 a commercial bank must check that a product suits you and have your clear consent.", "If you complain and it is shown that you were wrongly given the product, the bank refunds all you paid and makes good the loss under its own policy.", "Complain within 30 days of getting the papers, unless that product’s regulator allows longer. Write to the bank first, and keep the acknowledgement."]),
                 ("What we gain, so that you know", ["We earn commission from fund houses on the funds we look after. It is part of the fund’s expenses.", "On units moved to us, the fund house pays us nothing for the first twelve months. After that it pays the lower of our rate and the old firm’s.", "So for a year we work for the next decision, and you can see whether you like it. You can move again the same way."]),
                 "Both sides of it, in plain words", id="paid")
        + K.section(K.qa([("Should everything move together?", "No. Move one fund house first, and look at the next statement. When the units and the instalments are right, send the rest."),
                          ("Will my banker be upset?", "He may call. You can say that you wanted one page for everything, in writing. The account stays open."),
                          ("What if I have only ₹6 lakh in three funds?", "The same form and the same two weeks. With three funds you could also do nothing: write the five questions, and see who answers."),
                          ("Is anything lost if I wait?", "Usually not. Do not move in the week when you need the money, or while a redemption is going through.")]), "What people worry about", id="ask")
        + K.sources((("AMFI master circular for distributors, 14 January 2026, chapter 6", "https://www.amfiindia.com/uploads/AMFI_Master_Cicular_for_MF_Ds_3c7f5ee44f.pdf", READ),
                     ("RBI, how banks may offer other companies’ products", "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13485&Mode=0", f"15 June 2026, {READ}"),
                     ("Income-tax Act, 2025: section 198, tax on equity funds", "https://www.incometaxindia.gov.in/", READ)),
                    method="The tax is the couple’s tax for the year with the gain, less their tax without it, from the engine behind our calculators.")
        + K.nexts(("/calculators/redeem-or-wait/", "Redeem now, or wait", "For the one or two funds that should go in the end."),
                  ("/learn/how-many-mutual-funds-should-i-own/", "How many funds are enough?", "Seventeen funds often hold the same companies."),
                  ("/invest/portfolio-review/", "Your review, in writing", "What we write once we can see everything."))
        + B.trust_box("/income-tax/"))
    K.put(B, urls, p, "Leaving your bank or app: move your funds with no tax", "How to change who looks after your mutual funds: no redemption, no tax, no letter from the old bank. The two weeks day by day, and what does not move.", body)


# ================================================================ mostly company shares
# Who opens it: a manager whose employer's shares have become most of what the family owns. The worry: tax, and loyalty. After a minute
# they know how to see the size of it, that the newest shares often go first, and which form lists them.
WA_SHARES = "Hello Aeterna, about ____% of what we own is in my employer’s shares. What are our choices?"


def company(B, urls):
    p, R, f = "/when/company-shares/", K.inr, shares()
    fresh = ("<h3>Why the new ones carry so little gain</h3><p>Tax comes twice, on two days. When shares vest, their value that day is added to your salary and taxed. That value then becomes your cost.</p>"
             "<p>So shares that vested last month have almost no gain left to tax, whatever they were worth when they were promised. The old ones carry years of it.</p>"
             "<p>A simple habit follows: on each vesting day, decide about that lot. Selling it then costs little or no further tax.</p>")
    half = K.table(["If the share halves", "The family has", "It has lost"], [
        ("₹1 crore of ₹1.6 crore is in it", "₹1.1 crore", "31% of everything"),
        ("₹24 lakh of ₹1.6 crore is in it", "₹1.48 crore", "8% of everything")], num=(1, 2), note="And if the company is in trouble, the salary may be too.")
    led = K.ledger([("Raised", ("₹30,00,000", "₹30,00,000"), ""), ("Gain in it", ("₹2,00,000", "₹14,00,000"), ""), ("Rate", ("Slab, 30%", "12.5%"), ""), ("Tax", (R(f["new"]), R(f["old"])), "total")],
                   head=("", "Shares received 5 months ago", "Shares received 3 years ago"), note="Tax includes cess. Foreign shares, a salary of ₹35 lakh, new regime. A made-up case, worked with the engine behind our calculators.")
    kinds = K.table(["Your shares", "Long term after", "Tax then", "Before that"], [
        ("Listed in India", "12 months", "12.5%, after the first ₹1.25 lakh of gains in the year", "20%"),
        ("Listed abroad", "24 months", "12.5%, with no ₹1.25 lakh", "Your slab rate"),
        ("Not listed anywhere", "24 months", "12.5%, with no ₹1.25 lakh", "Your slab rate")], cls="wh-kind")
    body = (
        K.opening("Most of what you own is one company.", "It pays your salary, and it holds your savings. You need not leave it. You need to decide how much of the family’s money it should hold, and sell the rest a little at a time.",
                  "question", p, actions=K.say(WA_SHARES, "Ask about your shares"), facts=(("First", "Work out the share of the whole"), ("Often the lowest tax", "The newest shares, not the oldest"), ("Every year", "List foreign shares in your return")))
        + K.aside("See the size of it", half, "Add up everything except the house you live in.")
        + K.statement(f"If your company gave you this money today as cash, would you put all of it into one share?", "Whatever your answer, holding on is the same decision, made quietly every year.")
        + K.section(f'<div class="wh-side"><div>{fresh}</div><div>{led}</div></div>', "Which shares to sell first", "Most people begin with the oldest, because the rate is lower. The rate is only half of it. The gain is the other half.", "lots", "cost")
        + K.wide("Where the shares are listed decides the date", kinds, "Look up yours before you fix a day.")
        + K.pair(("What a plan looks like", ["A limit, as a share of everything you own, written down by both of you.", "Each new lot: kept if you are under the limit, sold if your employer’s shares are already over it.", "The old lots over two or three tax years, so that one year does not carry it all.", "Days when your company does not allow you to deal, marked in the diary first."]),
                 ("What catches people", ["Foreign shares go in the return every year, even in a year you do nothing. The list runs from January to December.", "Shares promised but not vested are not yours yet. Leave them out of the total.", "A loan taken to pay the tax at vesting, with the shares as the hope of repayment.", "Gains after 15 December. The tax on them is due by 15 March.", "Shares of American companies. If the holder dies with more than $60,000 of them, the family has to file an estate tax return in the United States, even if nobody lives there."]),
                 "Decide once, in writing", id="plan")
        + K.section(K.qa([("Will you tell me if the share will rise?", "No. Nobody can, and we do not have a view on your employer. This page is about how much, in what order, and what comes after."),
                          ("What if it is only ₹8 lakh?", "Then look at the share of the whole. ₹8 lakh in a family total of ₹40 lakh is a fifth. That is a question for each vesting day, and no reason to hurry."),
                          ("Where does the money go next?", "The same order as any other sum: the tax, the dates you know of, then money for later. Those funds should not simply hold the same company again. Every fund publishes what it holds each month, so it can be checked.")]), "Three questions we expect", id="ask")
        + K.section(tax_foot(), "", "", "", "act")
        + K.sources((("Income-tax Act, 2025: sections 2(101), 17, 196, 197, 198 and 263", "https://www.incometaxindia.gov.in/", READ),
                     ("IRS, nonresidents with US assets and estate tax returns", "https://www.irs.gov/individuals/international-taxpayers/some-nonresidents-with-us-assets-must-file-estate-tax-returns", READ)),
                    method="The tax is the year’s tax with the gain, less the year’s tax without it. Which day’s exchange rate applies to foreign shares is set in the 2026 rules, which we have not been able to open, so the case is in rupees throughout.")
        + K.nexts(("/calculators/capital-gains-tax/", "Tax on a gain", "Your own lot, with your own dates."),
                  ("/income-tax/capital-gains/", "Tax on investments", "The rate for each kind of share, and how long you must hold it."),
                  ("/when/money-in-the-bank/", "Once the money is in the bank", "What it owes, and where it waits."))
        + B.trust_box("/income-tax/"))
    K.put(B, urls, p, "When most of your money is in your employer’s shares", "RSUs and ESOPs that have become most of what a family owns: how to see the size, which shares to sell first, the tax worked out, and the yearly list.", body)


# ================================================================ studying abroad
# Who opens it: parents with a child in the last years of school or the first of college. The worry: a fee in dollars that rises twice. After a minute they know what
# it may cost by then, that the money leaves shares three years before, and how to send it with less tax held up.
WA_STUDY = "Hello Aeterna, our child may study abroad from ____. The course costs about ____ a year today."


def study(B, urls):
    p, R, c, z = "/when/studying-abroad/", K.inr, course(), stretches()
    cost = K.table(["", "Today", "On the day"], [("First year, August 2030", "₹40,00,000", R(c["a"])), ("Second year, August 2031", "₹40,00,000", R(c["b"])), (("Both years", "₹80,00,000", R(c["all"])), "tot")], num=(1, 2), fit=True,
                   note="7% a year in rupees: say 4% for the fee and 3% for the rupee. Both are guesses. Put in your own, and keep them apart, because they do not move together.")
    chance = K.figure(K.bars([(f"{y} year{'s' if y > 1 else ''}", z[y][1] / z[y][0], f"{z[y][1]} of {z[y][0]}") for y in (1, 3, 5)], mark=0),
                      f"How often the middle flexi cap fund lost money, by how long it was held, since the end of 2007")
    dates = K.table(["Before the first fee", "Where the money is"], [
        ("Five years or more", "<b>Mostly equity funds.</b> There is time for a bad year to pass."),
        ("Four to three years", "<b>One year’s fee moves out,</b> into bond funds and deposits. It moves on a date you fixed, whatever the market did that week."),
        ("Two years", "<b>The second year’s fee moves out too.</b>"),
        ("One year", "<b>The first fee is in deposits or a liquid fund,</b> ending before the date on the invoice."),
        ("The month before", "<b>The sending bank has your papers:</b> PAN, the offer letter, the invoice, and the form for sending money abroad.")], cls="wh-dates")
    limit = ("<h3>How much can be sent</h3><p>For most courses the limit is enough. RBI lets each resident send up to $2,50,000 in a financial year, from April to March. That covers fees, living costs and everything else that person sends abroad.</p>"
             "<p>Each parent has a separate limit. The limit starts again on 1 April, which helps when one fee falls in March and the next in August.</p>")
    send = K.table(["₹40 lakh of fees in a year", "Tax collected"], [("One parent sends it all", R(c["one"])), ("Each parent sends half", R(c["two"])), ("It is paid from an education loan", "₹0")], num=(1,), fit=True,
                    note="2% on what each person sends above ₹10 lakh in a financial year, for education, from 1 April 2026. The ₹10 lakh is one allowance for everything that person sends abroad in the year, not a separate one for fees. No tax is collected on money borrowed from a bank or another approved lender for the course.")
    body = (
        K.opening("The fee date will not move for the market.", f"So the money has to leave shares before the date, and not on it. A course that costs ₹80 lakh today may cost {K.words(c['all'])} by the time it is paid.",
                  "said", p, actions=K.say(WA_STUDY, "Tell us the course and the year"),
                  slips=(K.slip("Papa, the deposit is due by 1 May.", "msg"), K.slip("Tuition, year 1. Payable in US dollars.", "paper"), K.slip("But she has only just begun college.", "note")))
        + K.aside("What it may cost by then", cost, "She is in the first year of a four-year degree now. The master’s abroad would begin in August 2030.", "cost")
        + K.wide("Why three years, and not one", chance + f'<p class="kt-fine">The worst single year took {abs(z[1][2]) * 100:.0f}% away. The worst three years took {abs(z[3][2]) * 100:.0f}%. Worked from the middle return of each month, Regular plans, after expenses. Funds that have since closed are not in it, and the past is not a promise.</p>', f"Held for one year, it lost money in {z[1][1]} of {z[1][0]} stretches. Held for three, in {z[3][1]} of {z[3][0]}.", "why")
        + K.section(dates, "The money by date", "Put these in the diary now. On the day, nobody feels like moving money out of a rising market.", "dates", "dates")
        + K.section(f'<div class="wh-side"><div>{limit}</div><div>{send}</div></div>', "Sending it", "The bank collects some tax when money goes abroad. It counts towards your own tax and comes back through your return, but only then.", "send", "cost")
        + K.pair(("Your savings, or a loan", ["Interest on an education loan is a deduction for eight years, in the old tax regime only. There is no upper limit on it.", "A loan leaves your retirement money alone. That matters more after fifty than the interest does.", "Many families use both: savings for the first year, a loan for the second, decided once the first year has gone well."]),
                 ("If the plan changes", ["The place may not come, or a scholarship may. Keep the money in your name, so that it can become something else.", "A course in India costs less and falls due later. Nothing has been lost by being early.", "Two children: work out two separate sets of dates. The second is usually the one that is forgotten."]),
                 "Two things to talk about at home", id="talk")
        + K.aside("A smaller one: a semester for ₹9 lakh", "<p>If the parent has sent nothing else abroad and stays below ₹10 lakh for the year, the bank collects no tax. The fee is ten months away, so the money goes into a deposit that ends a week before it is due. That is the whole plan. Shares have no part in it.</p>" + tax_foot(), "Not every plan needs four years.")
        + K.sources((("RBI, questions on the Liberalised Remittance Scheme", "https://www.rbi.org.in/Scripts/FAQView.aspx?Id=115", READ),
                     ("Income-tax Act, 2025: sections 129 and 394, with the Finance Act, 2026, section 85", "https://www.incometaxindia.gov.in/", READ),
                     ("Monthly NAVs of flexi cap funds, from AMFI", "/method/", "since December 2007")),
                    method="A stretch begins at every month’s end, so they overlap. The tax collected is worked on the part above ₹10 lakh for each person.")
        + K.nexts(("/calculators/goal/", "How much a month, for a date", "Put in the cost of the course and the year of the first fee."),
                  ("/learn/money-for-a-date/", "Will the fee be there on the day?", "How money with a date on it is kept."),
                  ("/invest/bonds/", "Bonds", "Money back on a known day, for a fee with a date."))
        + B.trust_box("/income-tax/"))
    K.put(B, urls, p, "A child studying abroad: what it costs and when to move money", "What an ₹80 lakh course may cost by 2030, when the money should leave shares, how often one, three and five years lost money, and the tax collected on sending.", body)


# ================================================================ the front page of the section
def hub(B, urls):
    p, today = "/when/", date.today()
    say = (("/when/money-in-the-bank/", "A large sum has come, and three bankers have called.", "find out what tax it owes, and by which date."),
           ("/when/property-sold/", "The flat is being sold, and the deed is next month.", "agree the 1% that the buyer keeps back, before the deed."),
           ("/when/retiring/", "My last salary is in March.", "write down what you spend in a month."),
           ("/learn/how-to-choose-a-mutual-fund/#first-time", "We have only fixed deposits and LIC.", "keep them. See what a fund is, and how small a start can be."),
           ("/invest/portfolio-review/", "My husband always handled it. Now I do.", "ask for the one statement that lists every fund in a name."),
           ("/learn/money-for-a-date/", "College fees are a few years away.", "write down the year. It decides where the money waits."),
           ("/when/leaving-your-bank/", "Our bank manager has changed again, or never stops calling.", "ask five questions. You may not need to move."),
           ("/when/company-shares/", "Nearly everything we have is my company’s shares.", "work out the share of the whole."),
           ("/when/studying-abroad/", "She wants to study abroad.", "put the fee dates in the diary, and count back three years."),
           ("/when/someone-has-died/", "My father has died, and I do not know what he had.", "nothing has to be decided this week. Ask for one bank statement."),
           ("/income-tax/nri/", "I live abroad, and my parents are here.", "see what is deducted from money in India, and how it comes back."))
    li = "".join(nav.when(u, f'<li>{nav.link(u, f"<b>{q}</b><span>First: {a}</span>")}</li>') for u, q, a in say)
    due = [(date(2027, 3, 15), "Tax on a gain made after 15 December, unless you are 60 or more with no business income", "/when/money-in-the-bank/", "A large sum"), (date(2027, 3, 31), "The same, for a gain made after 15 March", "/when/property-sold/", "A property"),
           (date(2027, 4, 1), "A new year’s limit for sending money abroad", "/when/studying-abroad/", "Studying abroad"), (date(2027, 7, 31), "The return, and the bank account for a gain not yet spent on a house", "/when/property-sold/", "A property")]
    rows = [(d.strftime("%-d %B %Y"), t, nav.link(u, n)) for d, t, u, n in due if d >= today]
    rows += [("21 days", "To register a death", nav.link("/when/someone-has-died/", "Someone has died")), ("Six months from the deed", "For the tax-saving bonds after a property is sold", nav.link("/when/property-sold/", "A property"))]
    body = (
        K.opening("What has happened?", "Most families do not come to us for a product. Something has happened, and there is money in it. Find the line that sounds like yours.", "question", p)
        + f'<section class="kt-s kt-s-say"><div class="wrap"><ul class="wh-say">{li}</ul></div></section>'
        + K.wide("The dates that do not wait", K.table(["By", "What", "More on it"], rows, cls="wh-due"), "Nearly everything else can.")
        + K.aside("The order is the same every time", "<p><b>What is it, and whose?</b> The same ₹50 lakh can owe a lot of tax or none, depending on where it came from and whose name it belongs to.</p>"
                  "<p><b>What has a date?</b> The tax, the fee, the claim, the notice period. We write them down first.</p><p><b>Where does it wait?</b> Somewhere dull and safe, until the first two are answered.</p>"
                  "<p><b>Then, what is it for?</b> By now the sum left to invest is smaller and clearer than the one that arrived. Choosing funds is the short part.</p>", "Four questions, and investing is the last.")
        + K.pair(("What we do", ["Go through the tax and the dates with you, before any money moves.", "Arrange mutual funds, portfolio managers, AIFs and bonds, when there is a reason to.", "Look at deposits, policies and property along with them, so that nothing is left out."]),
                 ("Who else you may need", ["A lawyer, for a deed, a will or a dispute.", "Whoever files your return, to confirm the tax.", "Your bank, for the account, the locker and the claim at its counter."]),
                 "Who does what")
        + K.nexts(("/calculators/", "Calculators", "Put in your own sum and your own date."), ("/how-we-are-paid/", "How we are paid", "Who pays us, and where you can see it."), ("/start/", "When you message us", "Five steps, and you can stop at any of them."))
        + B.trust_box("/income-tax/"))
    K.put(B, urls, p, "When something happens: a sum, a sale of property, a retirement, a death", "Start with the line that sounds like your family: money has come, a flat is being sold, a last salary, a change of bank, or a death. What to do first in each.", body)


def build(b, urls):
    global B
    B = b
    died(b, urls)
    money(b, urls)
    prop(b, urls)
    retire(b, urls)
    leave(b, urls)
    company(b, urls)
    study(b, urls)
    hub(b, urls)
