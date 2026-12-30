"""The calculators: /calculators/... and the two under /income-tax/. One question a page, a worked example already filled in.

- Maths: site/calc.js; income tax: site/tax_engine.js. Words, ledgers and drawings: calculators.js beside this file.
- The build runs that same script once in node (calc_render.js) with each page's opening figures, so the printed page is what a
  visitor's browser would show, and it is complete without a script. EX holds those figures, once.
- tests/test_calculators.py compares the maths with tests/calc_ref.py, a second calculation, and the pages with the script.
Notes: who opens each page, and what they should know after a minute, stand above each page's function."""
import hashlib
import json
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import kit as K
import nav
import tax_facts

ORDER = 60
S = Path(__file__).resolve().parents[1]
CHECKED = tax_facts.CHECKED                                 # one date for every rate on the site
ACT = ("Income-tax Act, 2025", "https://www.incometax.gov.in/iec/foportal/", "tax year 2026-27, read 25 December 2026")
GONE = {"/calculators/swp/": "/calculators/monthly-income/"}
CLOSING = (
    ("/calculators/sip/", "Where should it go?", "The amount is the easy half. Tell us what you hold already and what this money is for.", "Tell us what it is for",
     "Hello Aeterna, we can put aside ₹____ a month. We already hold ____, and this money is for ____.", ("/invest/mutual-funds/", "How we choose funds")),
    ("/calculators/goal/", "Is there more than one date?", "Most families have three or four. We put them on one page, with the money against each.", "Tell us the dates",
     "Hello Aeterna, these are the dates our family needs money for:", ("/start/", "What happens after you message")),
    ("/income-tax/calculator/", "That is the tax on your income. What about your investments?", "There, the date often decides. Tell us what you hold and when you purchased it.", "Check the dates with us",
     "Hello Aeterna, we have worked out our tax for the year. Can the dates on our investments lower it?", ("/calculators/capital-gains-tax/", "Work out the tax on a gain")),
    ("/income-tax/advance-tax-calculator/", "Did a gain bring this on?", "Tell us what was redeemed and when. We work out the tax purchase by purchase, before the date.", "Ask before the date",
     "Hello Aeterna, we have advance tax to pay this year. The income came from:", None),
)

EX = {  # what each page opens with
    "sip": dict(m=10000, y=10, r=10, s=0, i=6, d=0),
    "goal": dict(k="ed-8", dp=25, p=2500000, i=8, r=10, h=0, s=0),                       # the date is twelve years ahead; see goal()
    "income": dict(c=5000000, w=20000, i=6, y=30, e="50", q=7, k=2),
    "gains": dict(n=3, inc=3000000, res="1", reg="new", bs=0, bl=0, a1="eq", p1="2023-06-12", d1="2026-12-10", c1=600000, g1=1000000, f1=0,
                  a2="eq", p2="2026-03-03", d2="2026-12-10", c2=500000, g2=700000, f2=0, a3="eq", p3="2026-02-02", d3="2026-12-10", c3=1000000, g3=750000, f3=0),
    "tax": dict(age="<60", resident="1", salary=1500000),
    "advance": dict(age="<60", resident="1", salary=2500000, interestFD=600000, axTDS=60000, axRegime="lower", axSal="1", axPres="0", axMon="4"),
    "retire": dict(a=45, t=60, u=90, m=50000, h=1000000, i=6, r=10, q=8, o=0, s=0),
    "property": dict(k="home", p=25000000, b=8000000, got="buy", y="2012", yc="2019", im=0, iy="2015", x=0, inc=2000000, bd=0, hm=0, res="1"),
    "falls": dict(c=1000000, e="70"),
    "fd": dict(p=1000000, y=5, f=6.75, d=6.75, s="31.2", s2="31.2"),
    "prepay": dict(p=5000000, l=8, y=15, m=20000, r=10, o=0),
    "bond": dict(p=108, c=10, f="1", pd="2027-01-15", mt="2028-10-15", s="31.2", fc=1000000),
    "wait": dict(k="eq", v=1000000, b=800000, m=3, l=1, ex=125000, s="31.2"),
}
RENDERED = {}


def market():
    """the Nifty 500 total-return index at each month's end, January 1995 to last month: data/manual/ holds the years
    before our own series begins (site/data/series/bench.json, refreshed by site/build_series.py)"""
    old = json.loads((S.parent / "data" / "manual" / "n500_tri_1995_2012.json").read_text(encoding="utf-8"))["v"]
    b = json.loads((S / "data" / "series" / "bench.json").read_text(encoding="utf-8"))
    row = dict(zip(b["months"], b["tri"]["NIFTY 500"]))
    new = [row[m] for m in sorted(row) if m >= "2013-01"]
    while new and new[-1] is None:
        new.pop()
    assert new and None not in new and sorted(row)[-1] >= "2026-11", "a month is missing from the Nifty 500 series"
    return old + new


def render(runs, now, X):
    """[(name, figures)] -> what the page shows, from the script itself"""
    r = subprocess.run(["node", str(S / "sections" / "calc_render.js")], input=json.dumps({"now": now, "X": X, "runs": runs}), capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("the calculators could not be worked out (node is needed to build the site):\n" + r.stderr)
    return json.loads(r.stdout)


# ---------------------------------------------------------------- pieces
# said under a box when a number outside its limits is typed: "for the lowest|for the highest"
RETURN = "Less than that is a savings account.|That is the most fund houses may use in a calculator like this."
SIP_YEARS = "Money needed sooner should not be in shares.|Past that, too few starts in the record have finished."
RISE = "|Past that, few salaries keep up."
PRICES = "|Prices here have not risen faster than that for long."


def slot(name, key, tag="div", cls=""):
    r = RENDERED[name]
    v = r.get(key) if r.get(key) is not None else r.get("out", {}).get(key, "")
    return f'<{tag} data-slot="{key}"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{v}</{tag}>'


def tool(name, inputs, ask, after="", detail="", leaves="", cls="", under="inputs", fold="More detail"):
    """the calculator itself: the kit's, with its changing parts filled by the script's own output. under: "answer" where the inputs are
    the longer column, so that both end together. fold: what the folded inputs are; the script says beside it what they are set at"""
    r = RENDERED[name]
    h = K.calc(name, inputs, r["sent"], r["short"], working=slot(name, "led") + after, drawing=slot(name, "draw"), leaves_out=leaves, detail=detail, ask=(ask, r["ask"]), ask_under=under).replace("<summary>More detail<", f"<summary><span>{fold}{slot(name, 'fold', 'small')}</span><", 1)
    return h.replace('class="kt-calc"', f'class="kt-calc cx-c {cls}"', 1)


def cols(title, body, line=""):
    """a heading across the page and running text in two columns that end together"""
    return K.section(f'<div class="cx-cols">{body}</div>', title, line)


def scripts(B, *names):
    """the maths, before the page's own script. names: calc, tax; "n500" prints the index for the drawings"""
    out = ""
    for n in names:
        if n == "n500":
            out += f'<script type="application/json" id="n500">{json.dumps(B._n500, separators=(",", ":"))}</script>'
            continue
        src, to = {"calc": ("calc.js", "calc.js"), "tax": ("tax_engine.js", "tax-engine.js")}[n]
        (B.DIST / "assets").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(S / src, B.DIST / "assets" / to)
        out += f'<script src="/assets/{to}?v={hashlib.sha1((S / src).read_bytes()).hexdigest()[:10]}" defer></script>'
    return out


def app_ld(B, name, path, desc):
    return {"@context": "https://schema.org", "@type": "WebApplication", "name": f"{name} by Aeterna Wealth", "url": B.SITE + path, "applicationCategory": "FinanceApplication", "operatingSystem": "Any",
            "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}, "publisher": {"@id": B.SITE + "/#org"}, "description": desc}


def put(B, urls, path, title, desc, body, pr="0.8"):
    K.put(B, urls, path, title, desc, body, pr, ld=(app_ld(B, nav.PAGES[path]["name"], path, desc),))


def money(id, label, v=0, hint="", extra=""):
    """a small box in a dense form. Reads "25 lakh"; empty means nothing"""
    return f'<label class="cx-b"{extra}><span>{label}</span><i class="cx-r"><input id="{id}" data-x="money" type="text" inputmode="text" autocomplete="off" value="{K._group(v)}"></i>{f"<small>{hint}</small>" if hint else ""}</label>'


def pick(id, label, options, cur, extra="", k=""):
    o = "".join(f'<option value="{a}"{" selected" if a == cur else ""}>{t}</option>' for a, t in options)
    return f'<label class="cx-b"{extra}><span>{label}</span><select id="{id}" data-x="pick"{k}>{o}</select></label>'


SOURCE_N500 = ("Nifty 500 total-return index, month-end, from January 1995", "https://www.niftyindices.com/reports/historical-data")
PAST = ("<p>“Indian shares” here is the Nifty 500 index with dividends put back, read at each month’s end, with no tax or fund expenses taken out. "
        "The spells overlap. Thirty-two years hold only three separate ten-year stretches, so these are counts of what happened, never odds of what will. "
        "The years before the index was launched were worked out backwards by the index provider. "
        "Past performance may or may not be sustained in future and is not a guarantee of any future returns.</p>")


PAST2 = PAST.replace(" The spells overlap", "</p><p>The spells overlap").replace(" The years before the index", "</p><p>The years before the index")


# ================================================================ income tax
RENT = '<span data-slot="rentneed"></span>'                 # says under the box what else it needs, while it is needed
GROUPS = (
    ("s1", "Rent, basic pay, employer’s NPS", (
        ("basic", "Basic pay and DA", ""), ("hraRecd", "Rent allowance (HRA) received", ""), ("rent", "Rent you pay in the year", RENT),
        ("metro", "You live in", (("0", "Any other city"), ("1", "One of the eight big cities"))), ("profTax", "Professional tax", ""), ("employerNPS", "Employer’s share of your NPS", ""))),
    ("s2", "Home loan, and rent you receive", (
        ("selfInterest", "Loan interest, home you live in", ""), ("letInterest", "Loan interest, home let out", ""), ("letRent", "Rent you receive", ""), ("municipal", "Municipal tax on that home", ""))),
    ("s3", "Interest, dividends, business", (
        ("interestSav", "Savings account interest", ""), ("interestFD", "Deposit and bond interest", ""), ("dividends", "Dividends", ""), ("business", "Business or profession, net", ""), ("otherIncome", "Anything else", ""))),
    ("s4", "Gains on investments and property", (
        ("stcg111A", "Equity funds, listed shares: up to 12 months", ""), ("ltcg112A", "Equity funds, listed shares: over 12 months", ""), ("ltcgOther", "Property, gold, bonds: long term", ""),
        ("stcgSlab", "Debt funds, and other short term", ""), ("vda", "Crypto", ""), ("lottery", "Winnings", ""))),
    ("s5", "Deductions, for the old regime", (
        ("c80", "80C: PF, PPF, ELSS, insurance, fees", ""), ("d80self", "80D: health cover, your family", ""), ("d80parents", "80D: health cover, parents", ""),
        ("parentsSenior", "Your parents are", (("1", "60 or over"), ("0", "Under 60"))), ("nps1b", "80CCD(1B): your own NPS", ""), ("e80", "80E: education loan interest", ""),
        ("g80", "80G: donations that count", ""), ("u80", "80U, 80DD: disability", ""), ("otherDed", "Any other, such as 80DDB", "For 80DDB, take the bill up to ₹40,000, or ₹1 lakh from 60, then less what insurance paid back."))),
)


def tax_form(name, first, extra=None):
    """the dense form of both tax pages: what everyone fills on top, the rest folded, each fold with its total. extra: {group: html}"""
    ex = EX[name]
    out = f'<div class="cx-g">{first}</div>'
    for key, title, fields in GROUPS:
        b = "".join(pick(i, t, h, h[0][0]) if isinstance(h, tuple) else money(i, t, ex.get(i, 0), h) for i, t, h in fields)
        out += (f'<details class="cx-fold" name="cx"><summary>{title}{slot(name, key, "em")}</summary><div class="cx-g">{b}{(extra or {}).get(key, "")}</div></details>')
    return out


WHO = (pick("age", "Age on 31 March 2027", (("<60", "Under 60"), ("60-79", "60 to 79"), ("80+", "80 or over")), "<60"), pick("resident", "For tax, you are", (("1", "Resident in India"), ("0", "Non-resident (NRI)")), "1"))
CITIES = "Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Pune and Ahmedabad"


def income_tax(B, urls):
    """Someone told to pick a regime by payroll, or filing in July. After a minute: which one, how much, and what it would take to change the answer."""
    path = "/income-tax/calculator/"
    body = K.opening("Old regime or new?", "Your tax for 2026-27 in both. Salary, a pension, a business, or all of them: type what applies. The example clears when you begin.", "tool", path)
    body += tool("tax", [tax_form("tax", WHO[0] + WHO[1] + money("salary", "Salary or pension for the year, before any deduction", EX["tax"]["salary"], extra=' style="grid-column:1/-1"'))], "Ask us about this", after=slot("tax", "tips"), cls="cx-dense")
    body += K.section(K.table(("Salary", "Deductions needed", "What that means"), DEDUCTIONS_NEEDED(), num=(1,), note="Under 60, salary only, beside the standard deduction. Worked out with this page’s own engine for tax year 2026-27."),
                      "How much would the old regime need?", "Payroll asks in April. This is the answer for most salaries.")
    body += K.section(K.table(("The rule", "New", "Old"), [("Standard deduction, on salary or pension", "₹75,000", "₹50,000"), ("No tax up to, for a resident", "₹12 lakh", "₹5 lakh"), ("80C, 80D, rent allowance, own home loan", "No", "Yes"),
                    ("Employer’s NPS, share of basic pay", "14%", "10%"), ("Highest surcharge", "25%", "37%")], num=(1, 2), fit=True)
                    + "<div class=cx-cols><p>Both add 4% cess. In both, long-term gains on equity are free up to ₹1,25,000 a year and taxed at 12.5% above that; short-term ones at 20%. "
                    f"The rebate that makes ₹12 lakh free does not cover gains.</p><p>Rent allowance counts half of basic pay in eight cities: {CITIES}. Elsewhere it is 40%.</p>"
                    + f'<p>{nav.link("/income-tax/slabs-fy-2026-27/", "Every slab, at every age")}. {nav.link("/income-tax/deductions/", "What each deduction needs")}.</p></div>', "The rules it uses", f"Tax year 2026-27, checked {CHECKED}.")
    body += K.section(K.qa([
        ("Is income up to ₹12 lakh free of tax?", "In the new regime, for a resident, yes: ₹12.75 lakh if it is salary. A gain can undo it. Salary of ₹11 lakh alone pays nothing; add a ₹3 lakh long-term gain on equity funds and the year’s tax is ₹66,950. That is how the Act reads; the tax department’s return form for 2025-26 was kinder, so the final tax can be lower."),
        ("Can we change regime every year?", "With salary, pension or investments only, yes, each year when you file. With business or professional income you can leave the new regime, come back once, and then you stay."),
        ("Does age still matter?", "Only in the old regime: nothing is taxed up to ₹3 lakh from 60, and up to ₹5 lakh from 80. The new regime has one set of slabs for everyone."),
        ("What does it leave out?", "Farm income, HUFs and companies, foreign tax credit, income clubbed with yours, losses brought forward, treaty rates, and the 20% route with indexation for property.")]), "What people ask us")
    body += K.sources([("Income-tax Act, 2025: sections 19 to 22, 123 to 154, 156, 196 to 198 and 202", "https://www.incometaxindia.gov.in/", f"read {CHECKED}"), ("Finance Act, 2026: section 3 and the First Schedule", "https://www.indiabudget.gov.in/", f"read {CHECKED}")],
                      [(CHECKED, "Surcharge, rebate and the unused exemption corrected against the text of the Act. Every deduction now opens at zero.")],
                      "Each kind of income is added up, deductions come off income taxed at slab rates, gains are taxed at their own rates, then the rebate, the surcharge with its relief, and the cess. The sum is checked against a second calculation written from the Act, over 6,000 made-up cases.")
    body += K.nexts(("/income-tax/advance-tax-calculator/", "How much of it is due, and by when?", "The same figures, against the four dates."), ("/income-tax/deductions/", "What can be deducted?", "The limit of each, and the regime it needs."), ("/calculators/capital-gains-tax/", "What is the tax on a gain?", "With purchase dates, and losses set against it."))
    put(B, urls, path, "Income tax calculator 2026-27: old or new regime", "Income tax calculator for tax year 2026-27 under the Income-tax Act, 2025: salary, rent, gains and every deduction, with old and new regime side by side.",
        body + scripts(B, "tax", "calc"), "0.9")


def DEDUCTIONS_NEEDED():
    """for the table above: at each salary, the old-regime deductions at which the two regimes cost the same, to the next ₹5,000"""
    js = ("const T=require('%s');console.log(JSON.stringify(%s.map(s=>{const n=T.txCompute({salary:s},'new').payable;for(let d=0;d<=2e6;d+=5000)if(T.txCompute({salary:s,otherDed:d},'old').payable<=n)return d;return null})))"
          % (S / "tax_engine.js", json.dumps([s * 100000 for s in (13, 15, 18, 20, 25, 40)])))
    need = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    say = ("A full 80C and a family’s health cover come to ₹1.75 lakh. That is far short.", "A full 80C, health cover and ₹2 lakh of loan interest come to ₹3.75 lakh: not enough alone.", "It usually takes a large rent allowance.", "The same, with a home loan or NPS beside it.",
           "From here up the figure stops rising.", "The same as at ₹25 lakh.")
    return [(f"₹{s} lakh", K.inr(d) if d is not None else "None is enough", t) for s, d, t in zip((13, 15, 18, 20, 25, 40), need, say)]


def advance_tax(B, urls):
    """Someone with interest, rent or a gain beside a salary, in the second week of a due month. After a minute: the amount, the date, the cost of waiting."""
    path = "/income-tax/advance-tax-calculator/"
    ex = EX["advance"]
    first = (WHO[0] + WHO[1] + money("salary", "Salary or pension for the year", ex["salary"]) + pick("axSal", "Is tax deducted from it?", (("1", "Yes"), ("0", "No")), "1")
             + money("axTDS", "Tax deducted on anything else", ex["axTDS"]) + pick("axRegime", "Regime", (("lower", "The lower"), ("new", "New"), ("old", "Old")), "lower"))
    came = ('<p class="cx-sub">If they came after 15 June 2026, how much came in each stretch?</p>' + "".join(money(f"axG{i}", t) for i, t in ((1, "16 June to 15 September"), (2, "16 September to 15 December"), (3, "16 December to 15 March"), (4, "16 to 31 March"))))
    pres = pick("axPres", "Taxed on a share of receipts?", (("0", "No"), ("1", "Yes (presumptive)")), "0")
    rows = "".join(f'<li><b>{t}{slot("advance", f"q{i}", "small")}</b><span><i>Due by then</i>{slot("advance", f"due{i}", "strong")}</span><label><i>Paid{f" since {frm}" if frm else " by then"}</i><span class="cx-r"><input id="axP{i}" data-x="money" type="text" inputmode="text" autocomplete="off" value="0" aria-label="Paid {f"after {frm}, up to " if frm else "by "}{t}"></span></label><span><i>Short</i>{slot("advance", f"sh{i}", "strong")}</span></li>'
                   for i, (t, frm) in enumerate((("15 June 2026", ""), ("15 September", "15 June"), ("15 December", "15 Sept"), ("15 March 2027", "15 Dec"))))
    dates = (f'<ol class="cx-dates" aria-label="The four dates">{rows}</ol>')
    last = f'<div class="cx-g">{money("axP4", "Paid 16 to 31 March")}{pick("axMon", "Anything left will be paid in", (("4", "July 2027, with the return"), ("1", "April 2027"), ("2", "May 2027"), ("3", "June 2027")), "4")}</div>'
    r = RENDERED["advance"]
    body = K.opening("How much advance tax, and by when?", "Tax on interest, rent and gains is paid during the year, on four dates. An empty box means nothing.", "tool", path)
    body += K.calc("advance", [tax_form("advance", first, {"s3": pres, "s4": came}) + f'<details class="cx-fold" name="cx"><summary>Paid after 15 March</summary>{last}</details>'], r["sent"], r["short"],
                   drawing=slot("advance", "draw"), working=dates + slot("advance", "tips") + slot("advance", "led"), ask=("Ask us about this", r["ask"])).replace('class="kt-calc"', 'class="kt-calc cx-c cx-dense"', 1)
    body += K.section(K.table(("Pay by", "Of the year’s tax, in all", "No interest if you had paid"), (("15 June 2026", "15%", "12%"), ("15 September 2026", "45%", "36%"), ("15 December 2026", "75%", "75%"), ("15 March 2027", "100%", "100%")), num=(1, 2)),
                      "The four dates", "On a share of receipts (presumptive), there is one date: all of it by 15 March.")
    body += K.section(K.qa([
        ("Who has to pay it?", "Anyone with ₹10,000 or more of tax left for the year after TDS. A resident of 60 or more with no business income does not."),
        ("My bank has already deducted tax on the deposit.", "At 10%. If your slab is 30%, about two thirds of the tax is still yours to pay, and this is how it is paid."),
        ("What does being late cost?", "1% a month on what was short: three months for each of the first three dates, one for March. If less than 90% is paid by 31 March, 1% a month runs from April until you pay."),
        ("A gain came in February. Am I late for June?", "No. Tax on a gain, a dividend or winnings is not counted for the dates before it came, if it is paid in the dates that remain, or by 31 March."),
        ("Where is it paid?", "On the income tax portal, under e-Pay Tax: choose advance tax and tax year <em class=cx-nw>2026-27</em>. Keep the receipt; its number goes in your return.")]), "What people ask us")
    body += K.sources([("Income-tax Act, 2025: sections 403 to 408, 424 and 425", "https://www.incometaxindia.gov.in/", f"read {CHECKED}"), ("The portal’s e-Pay Tax page", "https://www.incometax.gov.in/iec/foportal/", "where it is paid")],
                      [(CHECKED, "Gains, dividends and winnings are now counted from the date they came.")],
                      "The year’s tax comes from the income tax calculator. Tax already deducted comes off it; if your employer deducts, the tax on your salary alone counts as paid. What is left is set against the four dates.")
    body += K.nexts(("/income-tax/calculator/", "Which regime is lower?", "The full working, side by side."), ("/income-tax/slabs-fy-2026-27/", "What are the slabs?", "Both regimes, with the surcharge."), ("/calculators/capital-gains-tax/", "What is the tax on this gain?", "Before it is redeemed, while the date can still move."))
    put(B, urls, path, "Advance tax calculator 2026-27: dates, amounts, interest", "Advance tax for tax year 2026-27: what to pay by 15 June, 15 September, 15 December and 15 March, what is short, and the interest if you are late.", body + scripts(B, "tax", "calc"), "0.9")


# ================================================================ building
def sip(B, urls):
    """A saver with a figure in mind. After a minute: a steady return is a guess, and here is how uneven the real thing was."""
    path, x = "/calculators/sip/", EX["sip"]
    body = K.opening("What could a monthly amount grow to?", "One return is a guess. So here, too, is what happened from every month since 1995.", "tool", path)
    body += tool("sip", [K.field("m", "Each month", x["m"], 500, 1000000), K.field("y", "For", x["y"], 3, 25, "years", why=SIP_YEARS), K.field("r", "Return a year, your guess", x["r"], 2, 13, "pct", .5, why=RETURN), K.field("s", "Raise it each year by", x["s"], 0, 25, "pct", 1, why=RISE)],
                 "Ask us about this", detail=K.field("i", "Prices rise by, a year", x["i"], 0, 12, "pct", .5, why=PRICES) + K.field("d", "Begin later by", x["d"], 0, 10, "years"), leaves="tax, exit load and fund expenses")
    body += K.section(slot("sip", "more"), "What moves it most?", "The same plan, one thing changed at a time.")
    body += cols("What the past did", slot("sip", "past") + PAST, "Indian shares, January 1995 to last month.")
    body += K.section(K.table(("Length", "Ended below the money put in", "Lowest", "Middle", "Highest"), [(y, f"{lost} of {of}", *p) for y, of, lost, *p in spells_table(B._n500)], num=(1, 2, 3, 4), fit=True, cls="cx-spells", note="Out of every starting month since 1995. The last three columns are returns a year: Nifty 500 with dividends, before tax and fund expenses."),
                      "Does a longer time help?", "It narrowed the range. It never fixed the result.")
    body += K.section(K.qa([("Why does the return stop at 13%?", "That is the most fund houses may use in a calculator like this, under their association’s rules. A plan that needs more than that is a plan that needs changing."),
                            ("What return should we put?", "One you could live with being wrong about. We use 10% for money staying in equity funds for ten years or more, and less for anything shorter."),
                            ("How is it worked out?", "Each instalment goes in at the start of a month and grows at the monthly rate that makes up the yearly one: 10% a year is 0.797% a month. A raise begins with the thirteenth instalment.")]), "What people ask us")
    body += K.sources([(*SOURCE_N500, "to last month"), ("AMFI circular 109 on return figures in calculators, 1 November 2023", "https://www.amfiindia.com/Themes/Theme1/downloads/circulars/SEBI/CU148-AMFI%20BP%20cir%20109%20dt.%2001-Nov-23.pdf", f"read {CHECKED}")])
    body += K.nexts(("/calculators/goal/", "How much a month for a goal?", "The same sum, worked from the other end."), ("/learn/sip-vs-lump-sum/", "Monthly, or all at once?", "When each one makes sense."), ("/mutual-funds/", "Which funds?", "How every fund ranks against its own kind."))
    put(B, urls, path, "SIP calculator: what a monthly amount could grow to", "SIP calculator with yearly increase, today’s money, and what the same plan really became from every starting month since 1995 in Indian shares.", body + scripts(B, "calc", "n500"))


def spells_table(X):
    """for each length: how many monthly plans, how many ended below the money put in, and their yearly returns"""
    def rate(end, n):                                      # the yearly return at which ₹1 a month becomes `end`
        lo, hi = -.9, 3.0
        for _ in range(60):
            mid = (lo + hi) / 2
            m = (1 + mid) ** (1 / 12)
            v = n if abs(m - 1) < 1e-12 else m * (m ** n - 1) / (m - 1)
            lo, hi = (mid, hi) if v < end else (lo, mid)
        return f"{lo * 100:.1f}%".replace("-", "−")
    inv, run = [0.0], 0.0
    for x in X:
        run += 1 / x
        inv.append(run)
    out = []
    for y in (3, 5, 10, 15, 20):
        n = 12 * y
        v = sorted(X[t + n] * (inv[t + n] - inv[t]) for t in range(len(X) - n))
        q = (len(v) - 1) / 2
        out.append((f"{y} years", str(len(v)), str(sum(a < n for a in v)), rate(v[0], n), rate((v[int(q)] + v[-(-len(v) // 2) if len(v) % 2 == 0 else int(q)]) / 2, n), rate(v[-1], n)))
    return out


def goal(B, urls):
    """A parent or a couple with a date. After a minute: today's price is not the price; this much a month, more if returns are poor."""
    path, x = "/calculators/goal/", EX["goal"]
    ys = "".join(f'<option value="{y}"{" selected" if y == x["gy"] else ""}>{y}</option>' for y in range(date.today().year, date.today().year + 41))
    ms = "".join(f'<option value="{i}"{" selected" if i == x["gm"] else ""}>{m}</option>' for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")))
    when = f'<div class="kt-f kt-sl cx-when"><span>Needed in</span><div><select id="gm" aria-label="Month">{ms}</select><select id="gy" aria-label="Year">{ys}</select></div></div>'
    share = K.field("dp", "Your share, without the loan", x["dp"], 10, 100, "pct", 5, why="A bank lends at most nine parts in ten.|").replace('class="kt-f"', 'class="kt-f" data-home hidden', 1)
    kinds = K.choice("k", "What is it for?", (("ed-8", "A child’s course"), ("we-7", "A wedding"), ("ho-6", "A home"), ("ca-5", "A car"), ("ot-6", "Something else")), "ed-8")
    body = K.opening("How much a month for a goal?", "Put in what it costs today. The price then, and the amount each month, follow.", "tool", path)
    body += tool("goal", [kinds, K.field("p", "Price today", x["p"], 100000, 500000000), share, when, K.field("i", "The price rises by, a year", x["i"], 0, 15, "pct", .5, why="|At that rate a price triples in eight years."), K.field("r", "Return a year, your guess", x["r"], 2, 13, "pct", .5, slot("goal", "why", "span"), RETURN)],
                 "Ask us about this", after=slot("goal", "note"), detail=K.field("h", "Saved for it already", 0, 0, 500000000) + K.field("s", "Raise the amount each year by", 0, 0, 25, "pct", 1, why=RISE), leaves="tax and exit load")
    body += K.section(slot("goal", "more"), "What moves it most?", "The same goal, one thing changed at a time.")
    body += cols("What it cannot know", slot("goal", "past") + "<p>The price rise and the return are your guesses, and small changes in them matter more than anything else on this page. College fees and hospital bills have often risen faster than other prices. "
                    "For the last three years before the date, money should leave shares a part at a time, so the return in those years will be lower than the one you typed.</p>")
    body += K.section(K.table(("Needed in", "Where it waits"), (("Under 1 year", "Bank or liquid fund"), ("1 to 3 years", "Deposits, short-term debt funds"), ("3 to 7 years", "Mostly debt, a part in shares"), ("Over 7 years", "Mostly shares, moving out before the date"))), "Where does the money wait?", "The date decides this, before any fund does.")
    body += K.nexts(("/calculators/sip/", "What if we can put aside a different amount?", "The same sum from the other end."), ("/learn/how-many-mutual-funds-should-i-own/", "How many funds does it need?", "Fewer than most people hold."), ("/invest/portfolio-review/", "Is it covered already?", "What you hold may be doing part of the job."))
    put(B, urls, path, "Goal calculator: how much a month for a date", "Goal calculator: put in today’s price and the month you need it. It works out the price on that day and the amount to set aside each month.", body + scripts(B, "calc", "n500"))


# ================================================================ living from it
def monthly_income(B, urls):
    """A couple about to retire with one sum. After a minute: how much is safe is about bad early years, and where comfort ends."""
    path, x = "/calculators/monthly-income/", EX["income"]
    body = K.opening("How long will the money last?", "Put through real years since 1995, good ones first and bad ones first.", "tool", path)
    body += tool("income", [K.field("c", "Money today", x["c"], 500000, 1000000000), K.field("w", "Take each month", x["w"], 5000, 5000000), K.field("i", "Raise it each year by", x["i"], 0, 12, "pct", .5, why=PRICES), K.field("y", "For", x["y"], 5, 40, "years", why="For less than that, keep the money in deposits.|The record itself is only 32 years long.")],
                 "Ask us about this", detail=K.choice("e", "Part in Indian shares", tuple((str(n), f"{n}%") for n in range(0, 101, 10)), "50") + K.field("q", "Return on the rest, a year", x["q"], 2, 9, "pct", .5, why="|Deposits and good bonds seldom pay more.") + K.field("k", "Shares do worse than their past by", x["k"], 0, 5, "pct", .5, why="|Past that, hold fewer shares instead."), leaves="tax on what you redeem, and expenses")
    body += cols("What the lines say", slot("income", "past") + "<p>Two families can earn the same return on average and end far apart. The one that meets a fall in its first years has to redeem more units to draw the same rupees, and those units are gone when prices come back.</p>"
                    "<p>So the rule here is the one we use: each month, take from whichever part has grown past its share. After a fall, that is the steady part, and the shares are left alone.</p>")
    body += K.section(K.qa([("Is there a safe amount?", "No one figure is safe for everyone. On this page’s own sum, half in shares, with later years repeating the record from 1995, taking 4% of the money in the first year and raising it 6% a year lasted thirty years nearly always; taking 6% usually did not. Move the amount and watch the count."),
                            ("Is this an SWP?", "Yes. A systematic withdrawal plan redeems units for a fixed sum each month. Each withdrawal is part your own money and part gain, and only the gain is taxed."),
                            ("What happens to a start in 2015?", "The record ends before thirty years are up, so it carries on from January 1995, as if the same history came round again. That is an assumption, not a record. The column “Real years only” leaves such starts out, but the few that remain began within two years of each other, and they flatter the plan."),
                            ("Why do you put the wider count first?", "Because it is the harder one. The starts with every year on record all began in 1995 and 1996 and share almost the same good years."),
                            ("Why take 2% off the past?", "Because the last thirty years were generous to Indian shares, and a plan for old age should not need them to repeat. You can change it under More detail.")]), "What people ask us")
    body += cols("How the past is used", PAST2, "Indian shares, January 1995 to last month.")
    body += K.sources([(*SOURCE_N500, "to last month")], method="At the start of each month the amount is taken out; what remains earns that month’s return on shares and a steady return on the rest, and the two are brought back to the shares you chose. Prices rise at one steady rate.")
    body += K.nexts(("/calculators/retirement/", "How much is enough to begin with?", "The sum needed on the day you stop."), ("/learn/stp-and-swp/", "How is a monthly income set up?", "Two or three years of spending first, the rest behind it."), ("/when/retiring/", "The first year of retirement", "What to do, in order, with dates."))
    put(B, urls, path, "SWP calculator: how long will the money last?", "Monthly income (SWP) calculator for retirement: tested through every starting month since 1995, with a withdrawal that rises each year.", body + scripts(B, "calc", "n500"))


# ================================================================ before you redeem
ASSETS = (("eq", "Equity fund or listed share"), ("debt", "Debt fund"), ("gold", "Gold or foreign-share fund, some hybrids"), ("listed", "Listed bond, gold or silver ETF"), ("ubond", "Unlisted or market-linked bond"), ("unl", "Unlisted or foreign share"), ("metal", "Gold, silver, jewellery"), ("vda", "Crypto"))


def capital_gains(B, urls):
    """Someone about to redeem several things. After a minute: the tax on all of it together, and whether another date is lower."""
    path, x = "/calculators/capital-gains-tax/", EX["gains"]
    li = ""
    for i in range(1, 9):
        g = lambda k, d: x.get(f"{k}{i}", d)
        dt = lambda k, t: f'<label class="cx-b"><span>{t}</span><input type="date" id="{k}{i}" data-k="{k}" data-x="date" value="{g(k, "2026-12-10" if k == "d" else "2025-01-10")}"></label>'
        m = lambda k, t: money(f"{k}{i}", t, g(k, 0)).replace("<input ", f'<input data-k="{k}" ')
        li += (f'<li data-line="{i}"{"" if i <= x["n"] else " hidden"}><b>{i}</b>{pick(f"a{i}", "What it is", ASSETS, g("a", "eq"), k=" data-k=a")}{dt("p", "Purchased")}{dt("d", "Redeemed")}{m("c", "Cost")}{m("g", "Received")}'
               f'<button type="button" data-del aria-label="Remove line {i}">Remove</button><div class="cx-old" data-old hidden>{m("f", "Its value on 31 January 2018")}</div>{slot("gains", f"l{i}", "p")}</li>')
    form = (f'<input type="hidden" id="n" value="{x["n"]}"><ol class="cx-lines">{li}</ol><div class="cx-row"><button type="button" class="cx-add" data-add>Add another</button>{money("inc", "Your other income this year, after deductions", x["inc"])}'
            f'</div>'
            f'<details class="cx-fold"><summary>NRI, old regime, losses from earlier years</summary><div class="cx-g">{pick("res", "For tax, you are", (("1", "Resident in India"), ("0", "NRI")), "1")}{pick("reg", "Regime", (("new", "New"), ("old", "Old")), "new")}{money("bs", "Short-term loss brought forward")}{money("bl", "Long-term loss brought forward")}</div></details>')
    body = K.opening("What is the tax on this gain?", "Put in everything you redeem this tax year. One exemption and one set of losses cover all of it.", "tool", path)
    body += tool("gains", [form], "Ask us about this", after=slot("gains", "more", cls="cx-tips"), cls="cx-gains", under="answer")
    body += K.section(K.table(("What it is", "Long term after", "Before that", "After that"), (
        ("Equity funds, arbitrage funds, listed shares", "12 months", "20%", "12.5%, above ₹1,25,000 a year"), ("Debt funds purchased from 1 April 2023", "Never", "Your slab", "Your slab"), ("Debt funds purchased earlier", "24 months", "Your slab", "12.5%"),
        ("Gold and foreign-share funds, hybrids that are neither equity nor debt", "24 months", "Your slab", "12.5%"), ("Listed bonds, gold and silver ETFs", "12 months", "Your slab", "12.5%"), ("Unlisted bonds, market-linked bonds", "Never", "Your slab", "Your slab"),
        ("Unlisted shares, foreign shares, gold, jewellery", "24 months", "Your slab", "12.5%"), ("Crypto", "No long term", "30%", "30%, and no loss counts"))), "The rates", "Before the 4% cess, and a surcharge above ₹50 lakh of income. “After 12 months” means one day more than twelve months.")
    body += cols("How a loss is used", "<p>A short-term loss can meet any gain. A long-term loss can meet only a long-term one. The law does not say which gain a loss must meet first, so this page tries every order and keeps the one that leaves the least tax.</p>"
                    "<p>What is left over carries forward for eight tax years, if the return is filed by its due date. No loss can be set against salary, rent or business income.</p>", "Sections 108, 109 and 111 of the Income-tax Act, 2025.")
    body += K.section(K.qa([("Each SIP instalment has its own date?", "Yes. The oldest units go out first, and each instalment turns long term on its own day. Put in the older ones as one line and the newer ones as another, from the fund house’s capital gains statement."),
                            ("We held it before February 2018.", "For equity, the cost can be raised to its value on 31 January 2018, though not above what you receive. A box for that value appears when the purchase date is early enough."),
                            ("It was a gift, or inherited.", "Use the date and cost of the person who first paid for it. Their time counts as yours."),
                            ("And a house or land?", f'It has two methods and its own ways to lower the tax. {nav.link("/calculators/property-sale/", "It has its own page")}.')]), "What people ask us")
    body += K.sources([("Income-tax Act, 2025: sections 2(101), 72, 76, 90, 108 to 111, 194 and 196 to 198", "https://www.incometaxindia.gov.in/", f"read {CHECKED}")],
                      [(CHECKED, "Rebuilt: several investments at once, purchase dates, losses, and your own income in place of one rate.")],
                      "Your year’s tax is worked out twice, with the gains and without them. The difference is the tax on the gains, so the slab, the rebate, the unused exemption and the surcharge are all in it.")
    body += K.nexts(("/income-tax/advance-tax-calculator/", "When is this tax due?", "On the next of four dates after the gain."), ("/learn/capital-gains-tax-on-mutual-funds/", "How are funds taxed?", "The rates, and what a SIP does to the dates."), ("/calculators/redeem-or-wait/", "Redeem now, or wait?", "What a few months save, and what they risk."))
    put(B, urls, path, "Capital gains tax calculator 2026-27: funds, shares, bonds, gold", "Capital gains tax for tax year 2026-27 on several investments at once: purchase dates, losses set off, the ₹1,25,000 exemption and your own slab.", body + scripts(B, "tax", "calc"))



# ================================================================ the rest
SLABS = tuple((x, t) for x, t in (("0", "No tax"), ("5.2", "5%"), ("10.4", "10%"), ("15.6", "15%"), ("20.8", "20%"), ("26", "25%"), ("31.2", "30%")))


def retirement(B, urls):
    """Someone at 45 who has never seen the figure. After a minute: the sum, what it takes a month, and which guess matters most."""
    path, x = "/calculators/retirement/", EX["retire"]
    body = K.opening("How much is enough to retire?", "Start from what your family spends in a month today.", "tool", path)
    body += tool("retire", [f'<div class="cx-three-f">{K.field("a", "Age now", x["a"], 20, 80, "num")}{K.field("t", "Stop at", x["t"], 30, 80, "num")}{K.field("u", "Plan until", x["u"], 60, 105, "num")}</div>', K.field("m", "You spend each month, today", x["m"], 10000, 5000000), K.field("h", "Saved for this so far", x["h"], 0, 1000000000),
                 K.field("i", "Prices rise by, a year", x["i"], 2, 12, "pct", .5, why="Prices have not risen more slowly than that for long." + PRICES)], "Ask us about this", fold="Returns, pension, yearly raise",
                 detail=K.field("r", "Return until you stop", x["r"], 2, 13, "pct", .5, why=RETURN) + K.field("q", "Return after you stop", x["q"], 2, 13, "pct", .5, why=RETURN) + K.field("o", "Pension or rent, a month, in today’s money", 0, 0, 5000000) + K.field("s", "Raise your saving each year by", 0, 0, 25, "pct", 1, why=RISE), leaves="tax, and a large medical bill")
    body += K.section(slot("retire", "more"), "Which guess matters most?", "The same plan, one thing changed at a time.")
    body += cols("Before you trust the figure", "<p>Leave out what will be over by then: school fees, the home loan. Put in what will begin: health cover, help at home. Plan to 90 or beyond, because in a couple one of you may well see it.</p>"
                    f'<p>The return here is the same every year, and that never happens. A bad start does the damage. {nav.link("/calculators/monthly-income/", "Put the same sum through every start since 1995")}.</p>')
    body += K.nexts(("/calculators/monthly-income/", "Would it last through bad years?", "The same sum, through every start since 1995."), ("/when/retiring/", "What happens in the first year?", "The steps, in order."), ("/calculators/goal/", "And the goals before that?", "Fees, a wedding, a home."))
    put(B, urls, path, "Retirement calculator: how much is enough to retire", "Retirement calculator from what your family spends today: the sum needed on the day you stop, the amount to set aside each month, and what changes it.", body + scripts(B, "calc"))


def property_sale(B, urls):
    """A family with a buyer for the flat. After a minute: the tax by the better of two methods, and what six months of bonds would save."""
    path, x = "/calculators/property-sale/", EX["property"]
    fy = lambda a, b: tuple((str(y), f"{y}-{str(y + 1)[2:]}") for y in range(a, b, -1))
    yrs = (("2024b", "2024-25, from 23 July 2024"), ("2024", "2024-25, before 23 July 2024"), *fy(2023, 2000))
    # these two labels follow the answer above them
    named = lambda key, label, h: h.replace(f">{label}</label>", f">{slot('property', key, 'span')}</label>", 1)
    came = K.choice("yc", "It came to you in the tax year", (("2026", "2026-27"), ("2025", "2025-26"), *yrs), x["yc"]).replace('class="kt-f', 'data-came hidden class="kt-f', 1)
    body = K.opening("What is the tax when a property is sold?", "Two methods, and you pay the lower. Then what putting the money back would save.", "tool", path)
    body += tool("property", [K.field("p", "Price", x["p"], 500000, 1000000000), K.choice("got", "How it became yours", (("buy", "I purchased it"), ("fam", "It came from family")), x["got"]), named("lb", "What you paid, with stamp duty", K.field("b", "What you paid, with stamp duty", x["b"], 0, 500000000)), named("ly", "Paid in the tax year", K.choice("y", "Paid in the tax year", yrs, x["y"], "Before April 2001: use its fair value on 1 April 2001, and choose <span style='white-space:nowrap'>2001-02</span>.")), came],
                 "Ask us about this", after=slot("property", "tips"), detail=K.field("bd", "Into capital gain bonds", 0, 0, 5000000) + K.field("hm", "Into another home", 0, 0, 100000000) + K.choice("res", "For tax, you are", (("1", "Resident in India"), ("0", "NRI")), "1") + K.field("im", "Improvements you paid for", 0, 0, 500000000) + K.choice("iy", "Improved in the tax year", fy(2026, 2000), x["iy"], "More than one year: use the one with the most spent. Work done before April 2001 does not count.") + K.choice("k", "It is", (("home", "A home"), ("land", "Land, shop, office")), "home") + K.field("x", "Brokerage and other costs of the sale", x["x"], 0, 100000000) + K.field("inc", "Your other income this year", x["inc"], 0, 500000000),
                 leaves="tax the purchaser deducts, which counts towards this", fold="Bonds, another home, NRI, costs")
    body += K.section(K.table(("What", "By when", "The limit"), (("Capital gain bonds (section 85, once 54EC)", "Within 6 months of the sale", "₹50 lakh across both tax years, held for five years"), ("Another home, ready", "1 year before to 2 years after", "₹10 crore. Two homes, once, if the gain is ₹2 crore or less"), ("Another home, being built", "Within 3 years after", "₹10 crore"),
                      ("Not decided yet", "Before the return is due", "Put the money in a Capital Gains Account at a bank; only then does it count"))), "The dates decide it", "Miss one by a day and the relief is gone.")
    body += cols("Read this before the agreement", "<p>It assumes the property was yours for more than 24 months, counting the years of a family member it came from. Shorter than that, the gain is taxed at your slab. Joint owners each work out their own share.</p>"
                    "<p>The older method, with the cost raised for inflation, is open only to residents, and only for property acquired before 23 July 2024. It cannot be used to make a loss, and it lowers only the tax on the gain: the whole gain still counts in the year’s income, where it can bring a surcharge or end the rebate. For land, a shop or an office, a new home frees the gain in proportion to the money put in, and only if you own no more than one other home.</p>"
                    "<p>If the stamp value is over 10% above your price, tax is worked out on the stamp value. A purchaser deducts 1% from a resident on ₹50 lakh or more, and far more from an NRI, who can ask the tax office for a lower rate first.</p>"
                    "<p>We have read the relief for bonds and a new home as open with either method, and as coming off the gain each way. Ask whoever files your return to confirm it for your case.</p>", f"Tax year 2026-27, checked {CHECKED}.")
    body += K.sources([("Income-tax Act, 2025: sections 82, 85, 86, 89 and 197", "https://www.incometaxindia.gov.in/", f"read {CHECKED}"), ("Cost inflation index <em class=cx-nw>2026-27</em>: 384, notification 85 of 2026", "https://www.incometaxindia.gov.in/", "15 July 2026")],
                      [(CHECKED, "First published.")], "Your year’s tax is worked out with the gain and without it, in the new regime. The difference is shown, so a surcharge is in it.")
    body += K.nexts(("/when/property-sold/", "What happens, week by week?", "From the agreement to the return."), ("/income-tax/advance-tax-calculator/", "When is this tax due?", "On the next of four dates."), ("/calculators/bond-yield/", "What would a bond really pay?", "Its price decides, more than its coupon."))
    put(B, urls, path, "Property sale tax calculator 2026-27: 12.5% or indexation", "Capital gains tax on a property sale in 2026-27: 12.5% or 20% with indexation, whichever is lower, and what bonds or another home would save.", body + scripts(B, "tax", "calc"))


FALLS = "/calculators/how-much-could-it-fall/"
if FALLS not in nav.PAGES:                                 # until nav.py lists it
    nav._p(FALLS, "How much it could fall", "What past falls would have done to your money", "crash fall risk drawdown market fall loss calculator")


def falls(B, urls):
    """Someone who has moved a large sum into funds, or is about to. After a minute: the fall in rupees, before it happens."""
    path, x, X = FALLS, EX["falls"], B._n500
    Z = X[59:]                                             # from December 1999: with the falls before it the names would not fit
    mon = lambda i: f"{date(1999 + (i + 11) // 12, (i + 11) % 12 + 1, 1):%B %Y}"
    big = K.deep_falls(Z, .2)
    span = lambda m: " ".join(f"{n} {w}{'s' if n > 1 else ''}" for n, w in ((m // 12, "year"), (m % 12, "month")) if n)
    body = K.opening("How much could it fall?", "Percentages are easy to agree with. Look at it in rupees first.", "tool", path)
    body += tool("falls", [K.field("c", "What you have invested", x["c"], 100000, 1000000000), K.field("e", "Part of it in Indian shares", int(x["e"]), 0, 100, "pct", 5)], "Ask us about this", leaves="what the rest of your money did meanwhile", cls="cx-dense")
    body += K.wide("Every fall of a fifth or more since 2000", K.figure(K.falls([v / Z[0] * 10000 for v in Z], [(m, str(2000 + m // 12)) for m in (1, 121, 241)], K.words, "Nifty 500", .2, {l: mon(l)[-4:] for _, l, _, _ in big}, [mon(i) for i in range(len(Z))]),
                   "₹10,000 in India’s 500 largest companies, dividends put back. Yellow is the time below the old high.", data=K.table(["Lowest in", "Fall", "Going down took", "Coming back took"], [[mon(l), f"−{d * 100:.0f}%", span(l - a), span(b - l) if b else "not yet"] for a, l, b, d in big], num=(1, 2, 3))))
    body += K.section(K.qa([("Do we need to do anything when it falls?", "Usually less than it feels like. Money needed within three years should not have been in shares in the first place. The rest can wait, and has had to wait years."),
                            ("What if we could not sit through this?", "Then hold less in shares today, while nothing is wrong. Move the part in shares above until the figure in rupees is one you could live with for six years."),
                            ("Your guide says 2 years 10 months. Why over six here?", f"Both are right, for the fall of 2008. {nav.link('/learn/when-the-market-falls/', 'The guide')} follows the typical equity fund still open today, which was back in October 2010. This page follows the index. In October 2010 it stood 4% short of its old high, fell again, and passed it only in March 2014. Funds that closed are not in the first count, so plan on the longer one."),
                            ("Can it fall further?", "Yes. These are month-end figures, so the worst days were lower. A single fund, or smaller companies, can fall more than the whole market. Past performance may or may not be sustained in future and is not a guarantee of any future returns.")]), "What people ask us")
    body += K.sources([(*SOURCE_N500, "to last month")])
    body += K.nexts(("/calculators/monthly-income/", "What if we live from this money?", "A fall in the first years matters most."), ("/calculators/sip/", "And if we are still adding to it?", "The same falls, with money going in each month."), ("/invest/portfolio-review/", "How much of ours is in shares?", "We add it up across every fund."))
    put(B, urls, path, "How much could my investments fall? A calculator in rupees", "Put in your money and the part in shares: what every large fall in the Indian market since 1995 would have done to it, in rupees and in months.", body + scripts(B, "calc", "n500"))


def fd_or_debt(B, urls):
    """A saver with a deposit maturing. After a minute: the deposit is taxed every year, the fund at the end, and the one rate that decides."""
    path, x = "/calculators/fd-or-debt-fund/", EX["fd"]
    body = K.opening("Fixed deposit or debt fund?", "Both are taxed at your slab. The deposit every year; the fund only when you redeem.", "tool", path)
    body += tool("fd", [K.field("p", "Amount", x["p"], 10000, 1000000000), K.field("y", "For", x["y"], 1, 15, "years"), K.field("f", "Deposit rate, a year", x["f"], 3, 10, "pct", .05, why="|Few banks pay that. Ask who is borrowing."), K.choice("s", "Your slab now", SLABS, x["s"]), K.choice("s2", "Your slab when you redeem", SLABS, x["s2"])],
                 "Ask us about this", detail=K.field("d", "Debt fund return, your guess", x["d"], 2, 9, "pct", .25, why="|Good debt funds seldom pay more."), leaves="surcharge, and the tax relief on interest for those over 60", under="answer")
    body += K.section(K.table(("", "Fixed deposit", "Debt fund"), (("The return", "Fixed on the first day", "Not known, and it can fall"), ("Tax", "Every year, on interest earned", "Only when you redeem, on the gain"), ("If a borrower fails", "The bank’s own promise, insured to ₹5 lakh in each bank", "The fund’s value falls that day"), ("Leaving early", "Usually a lower rate", "Any working day; a few have an exit load"))), "What differs, besides the tax?")
    body += K.aside("What it assumes", "<p>Interest is added every quarter and taxed every year, the way banks report it. The fund is the growth option, purchased after 1 April 2023, so its whole gain is taxed at your slab in the year you redeem. Slab rates include the 4% cess.</p>", f"Checked {CHECKED}")
    body += K.nexts(("/calculators/bond-yield/", "And a bond?", "What it pays at its price, after tax."), ("/learn/debt-funds-or-fixed-deposits/", "Which debt fund, if any?", "By when you need the money."), ("/invest/deposits-and-schemes/", "Which deposits and schemes are there?", "Rates, limits and who each one suits."))
    put(B, urls, path, "FD or debt fund calculator: which pays more after tax", "Fixed deposit or debt fund, after tax at your slab: the return a debt fund must earn to match your deposit, for any amount and number of years.", body + scripts(B, "calc"))


def prepay(B, urls):
    """A couple with a bonus and fifteen years of loan left. After a minute: years saved for certain, against the return needed to do better."""
    path, x = "/calculators/prepay-or-invest/", EX["prepay"]
    body = K.opening("Prepay the home loan, or invest?", "Prepaying is certain. Investing has to earn more than one figure to be worth it.", "tool", path)
    body += tool("prepay", [K.field("p", "You still owe", x["p"], 100000, 500000000), K.field("l", "Loan rate", x["l"], 5, 15, "pct", .05), K.field("y", "Years left", x["y"], 1, 30, "years"), K.field("m", "Extra each month", x["m"], 0, 5000000), K.field("o", "Extra once, today", 0, 0, 500000000)],
                 "Ask us about this", detail=K.field("r", "If you invest: return a year, your guess", x["r"], 2, 13, "pct", .5, why=RETURN), leaves="tax relief on the interest, and any change in the rate")
    body += cols("How to think about it", slot("prepay", "past") + "<p>First keep six months of spending, and the EMI, where you can reach it. Money put into a loan is hard to get back in a bad month.</p>"
                    "<p>Then many families do some of each. The certain part lets you sleep, and the invested part has time. If you claim the interest in the old regime, the loan costs you less than its rate, and prepaying is worth a little less than shown.</p>")
    body += cols("How it is worked out", "<p>The EMI stays as it is, so prepaying ends the loan sooner; from then on the EMI and the extra are invested. The other path invests the extra from today. Both are compared on the day the loan would have ended, after 12.5% tax and cess on the gain above ₹1,25,000.</p>" + PAST)
    body += K.nexts(("/calculators/sip/", "What would the extra grow to?", "With what really happened beside it."), ("/income-tax/calculator/", "Does the interest lower our tax?", "Only in the old regime, for a home you live in."), ("/when/money-in-the-bank/", "A bonus has come in. What is first?", "The order we would take it in."))
    put(B, urls, path, "Prepay home loan or invest? A calculator with the break-even", "Prepay the home loan or invest the money: when the loan would end, the interest saved, and the return an investment must earn to do better.", body + scripts(B, "calc", "n500"))


def bond_yield(B, urls):
    """Someone shown a "10% bond". After a minute: what it pays at its price, after tax, and the question to ask before paying."""
    path, x = "/calculators/bond-yield/", EX["bond"]
    small = lambda i, l, v, lo, hi, st: K.field(i, l, v, lo, hi, "pct" if i == "c" else "num", st)
    body = K.opening("What does this bond really pay?", "The coupon is on the label. The price decides what you earn.", "tool", path)
    body += tool("bond", [small("p", "Price for ₹100 of the bond", x["p"], 50, 150, .05), small("c", "Coupon, a year", x["c"], 0, 16, .05), K.choice("f", "Paid", (("1", "Yearly"), ("2", "Twice a year"), ("4", "Quarterly"), ("12", "Monthly")), x["f"]), K.day("pd", "You pay on", x["pd"]), K.day("mt", "It matures on", x["mt"]), K.choice("s", "Your slab", SLABS, x["s"])],
                 "Ask us about this", detail=K.field("fc", "Face value you would hold", x["fc"], 1000, 1000000000), leaves="surcharge, and the chance of not being paid", under="answer", cls="cx-dense")
    body += K.aside("Three questions before you pay", "<ol><li>Is that price with or without the interest already earned? This page wants the price without it.</li><li>Can the company repay early? If it can, work out the yield to that date too. It may be lower.</li><li>Who rated it, when, and what is owed ahead of it? A yield far above a government bond’s is payment for a risk. Find out which.</li></ol>")
    body += cols("How it is worked out", "<p>The yield is the one yearly rate at which every payment, on its own date, is worth what you pay. Every coupon is taxed at your slab, less the interest you paid for on the first day. If ₹100 comes back on a lower price, the difference is taxed at 12.5% when a listed bond is held over a year, and at your slab otherwise.</p>"
                    "<p>If you paid more than ₹100, the page counts no tax relief for the difference. Tax practice on both points varies; ask whoever files your return. Unlisted and market-linked bonds are taxed differently and are not covered.</p>", f"Tax year 2026-27, checked {CHECKED}.")
    body += K.nexts(("/invest/bonds/", "Which bonds, and through whom?", "How a bond is chosen and held."), ("/calculators/fd-or-debt-fund/", "Would a deposit do?", "The same money, after tax."), ("/calculators/monthly-income/", "Is this money for living on?", "How long a sum lasts."))
    put(B, urls, path, "Bond yield calculator: what a bond pays after tax", "Bond yield (YTM) calculator: put in price, coupon and dates to see what a bond really pays a year, before and after tax at your slab.", body + scripts(B, "calc"))


def redeem_or_wait(B, urls):
    """Someone a few months short of a year. After a minute: what waiting saves, and the fall that would undo it."""
    path, x = "/calculators/redeem-or-wait/", EX["wait"]
    body = K.opening("Redeem now, or wait?", "Waiting for long-term tax saves a known sum. The price may not wait with you.", "tool", path)
    body += tool("wait", [K.choice("k", "What it is", (("eq", "Equity fund, share"), ("oth", "Something else")), "eq", "Something else: gold, foreign or unlisted shares, listed bonds. It turns long term after 12 or 24 months. Debt funds purchased from April 2023 never do, so for them waiting saves nothing."), K.field("v", "Worth now", x["v"], 10000, 1000000000), K.field("b", "You paid", x["b"], 0, 1000000000), K.field("m", "Months until it is long term", x["m"], 1, 23, "num", why="At nothing, it is long term already.|Nothing needs more than two years."), K.field("l", "Exit load now", x["l"], 0, 4, "pct", .25)],
                 "Ask us about this", detail=K.field("ex", "Of this year’s ₹1,25,000 free gain, still unused (equity)", x["ex"], 0, 125000, why="|That is all the law gives in a year.") + K.choice("s", "Your slab, if it is something else", SLABS, x["s"]), leaves="surcharge", under="answer")
    body += cols("Before you decide", slot("wait", "past") + "<p>If you want to leave because the fund is poor, the tax is a small reason to stay. If you only need the money, and not this month, waiting is often worth it.</p>"
                    "<p>Long term begins one day after twelve months, or twenty-four. Each SIP instalment has its own date, and the oldest go out first. If the wait crosses 31 March, next year’s ₹1,25,000 is free too, so put in the full amount.</p>")
    body += cols("How the past is used", PAST2, "Indian shares, January 1995 to last month.")
    body += K.nexts(("/calculators/capital-gains-tax/", "What is the exact tax?", "With dates, losses and your own slab."), ("/learn/mutual-fund-exit-load/", "How does an exit load work?", "And when it ends."), ("/invest/portfolio-review/", "Should it go at all?", "We look at each fund you hold."))
    put(B, urls, path, "Redeem now or wait for long-term tax? A calculator", "Redeem now or wait until it is long term: the tax and exit load saved by waiting, and how far the value could fall before the saving is gone.", body + scripts(B, "calc", "n500"))


# ================================================================ the front page
COMMON = {"/calculators/sip/": "SIP calculator", "/calculators/goal/": "Goal calculator", "/calculators/retirement/": "Retirement calculator", FALLS: "Market crash calculator", "/calculators/monthly-income/": "SWP calculator",
          "/calculators/fd-or-debt-fund/": "FD calculator, after tax", "/calculators/bond-yield/": "Bond yield (YTM) calculator", "/calculators/property-sale/": "Property sale tax calculator, indexation, 54EC", "/calculators/prepay-or-invest/": "Home loan prepayment calculator",
          "/calculators/redeem-or-wait/": "Exit load and LTCG calculator", "/calculators/capital-gains-tax/": "Capital gains calculator, LTCG and STCG", "/income-tax/calculator/": "Income tax calculator", "/income-tax/advance-tax-calculator/": "Advance tax calculator"}


def hub(B, urls):
    """Someone with a question and no word for it. After a minute: one answer already seen, and the page for theirs."""
    r = lambda n, k="short": RENDERED[n][k]
    ex = EX["sip"]
    # a line breaks at the colon, between the question and its figure; under each question, the name most people know it by
    keep = lambda rows: [(p, f"{q}<small>{COMMON[p]}</small>", re.sub(r"^([^:]{3,34}:) (.+)$", lambda m: f"<em class=cx-nw>{m[1]}</em> " + (f"<em class=cx-nw>{m[2]}</em>" if len(m[2]) < 32 else m[2]), a)) for p, q, a in rows]
    body = K.opening("What would you like to work out?", "Each one opens with an example already worked. Nothing you type leaves your phone or computer.", "question", "/calculators/")
    body += K.section(K.answers([(g, keep(rows)) for g, rows in [
        ("Building towards something", [("/calculators/sip/", "What could a monthly amount grow to?", "₹10,000 a month, 10 years: ₹20.1 lakh at 10%"), ("/calculators/goal/", "How much a month for a goal?", f"₹25 lakh course, 12 years away: {r('goal')}"), ("/calculators/retirement/", "How much is enough to retire?", f"₹1 lakh a month, from 60 to 90: {r('retire').split(',')[0]}"), (FALLS, "How much could it fall?", f"₹1 crore, 70% in shares: {r('falls').lower()}")]),
        ("Living from it", [("/calculators/monthly-income/", "How long will the money last?", f"₹20,000 a month for 30 years from ₹50 lakh: {r('income')[0].lower() + r('income')[1:]}"), ("/calculators/fd-or-debt-fund/", "Fixed deposit or debt fund?", f"Against 6.75%, the {r('fd')[0].lower() + r('fd')[1:]}"), ("/calculators/bond-yield/", "What does this bond really pay?", f"10% coupon, priced at 108: {r('bond')}")]),
        ("A large sum, or a loan", [("/calculators/property-sale/", "What is the tax when a property is sold?", f"₹80 lakh in 2012, ₹2.5 crore now: {r('property').replace('Tax ', '')}"), ("/calculators/prepay-or-invest/", "Prepay the home loan, or invest?", f"₹20,000 more a month on ₹50 lakh: {r('prepay')[0].lower() + r('prepay')[1:]}")]),
        ("Before you redeem", [("/calculators/redeem-or-wait/", "Redeem now, or wait?", f"Three months early: {r('wait')[0].lower() + r('wait')[1:]}"), ("/calculators/capital-gains-tax/", "What is the tax on this gain?", "Two gains and a loss: " + r("gains").replace("Tax ", ""))]),
        ("The tax year", [("/income-tax/calculator/", "Old regime or new?", f"₹15 lakh salary: {r('tax').split(', old')[0].replace('New', 'new,')}"), ("/income-tax/advance-tax-calculator/", "How much advance tax, and by when?", f"₹6 lakh of interest: {r('advance')}")])]]), shape="contents")
    body += K.wide("Try one here", tool("sip", [K.field("m", "Each month", ex["m"], 500, 1000000), K.field("y", "For", ex["y"], 3, 25, "years", why=SIP_YEARS), K.field("r", "Return a year, your guess", ex["r"], 2, 13, "pct", .5, why=RETURN)], "Ask us about this", leaves="tax, exit load and fund expenses").replace('<div class="wrap">', "<div>", 1))
    body += K.aside("How we build these", "<p>Where the past can answer, we use it: every month-end of Indian shares since January 1995, bad stretches included. Where a guess is needed, it is yours to change, and no return can go above 13%.</p>"
                    f'<p>Every sum is worked out a second time by a separate program before a page goes up. Tax pages carry the date they were last checked. If you find a mistake, tell us; {nav.link("/editorial-policy/", "corrections are printed with their date")}.</p>')
    put(B, urls, "/calculators/", "Calculators: SIP, retirement, SWP, bonds and capital gains tax", "Calculators for Indian families, by the question you have: monthly amounts, retirement, living from savings, property, loans, bonds and tax.", body + scripts(B, "calc", "n500"), "0.9")


PAGES = [income_tax, advance_tax, sip, goal, monthly_income, capital_gains, retirement, property_sale, falls, fd_or_debt, prepay, bond_yield, redeem_or_wait, hub]


def build(B, urls):
    t = date.today()
    B._n500 = market()
    EX["goal"].update(gy=t.year + 12, gm=11)
    names = [n for n in EX]
    RENDERED.update(zip(names, render([(n, {**{f"{k}{i}": "" for i in range(9) for k in "apdcgf" if n == "gains"}, **EX[n]}) for n in names], t.isoformat(), B._n500)))
    for page in PAGES:
        page(B, urls)
