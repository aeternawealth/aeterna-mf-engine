"""Aeterna Tax: /income-tax/ hub, the slabs and the deduction pages (FY 2026-27).

The rules live once, in site/tax_engine.js (also behind site/sections/calculators.py, run by tests/test_tax_engine.py with node).
The slab tables below are printed from the same numbers; the test checks they agree with the engine.
Section numbers are the 1961-Act ones people search for; the Income-tax Act, 2025 keeps the limits under new numbers.
"""
import hashlib
import shutil
from pathlib import Path

from company import lead, links, opening, para, put, tab, ul
from records import crumbs, sect

FY, AY, CHECKED = "2026-27", "2027-28", "25 December 2026"
NEW = [(0, 4e5, 0), (4e5, 8e5, 5), (8e5, 12e5, 10), (12e5, 16e5, 15), (16e5, 20e5, 20), (20e5, 24e5, 25), (24e5, None, 30)]
OLD = {"Below 60": [(0, 2.5e5, 0), (2.5e5, 5e5, 5), (5e5, 10e5, 20), (10e5, None, 30)],
       "60 to 79 (senior citizen)": [(0, 3e5, 0), (3e5, 5e5, 5), (5e5, 10e5, 20), (10e5, None, 30)],
       "80 and above (super senior citizen)": [(0, 5e5, 0), (5e5, 10e5, 20), (10e5, None, 30)]}

def slabs(S):
    L = lambda x: "₹" + (f"{x / 1e5:g} lakh" if x else "0")
    return tab(("Taxable income", "Rate"), [(f"{L(lo)} to {L(hi)}" if hi else f"Above {L(lo)}", f"{r}%") for lo, hi, r in S]).replace("rt words", "rt fig")


def slab_sections():
    return (sect("New regime", slabs(NEW), note="The default, for every age.")
            + "".join(sect(f"Old regime, {k[0].lower() + k[1:]}" if not k[0].isdigit() else f"Old regime, age {k}", slabs(v)) for k, v in OLD.items()))


COMMON = [
    ("Rebate", "New regime: no tax if taxable income is up to ₹12 lakh (rebate up to ₹60,000), with relief just above it. Old regime: no tax up to ₹5 lakh (rebate up to ₹12,500). Residents only. In the new regime the rebate does not cover tax on capital gains at special rates; in the old regime it covers all but the 12.5% tax on equity funds and listed shares. We count those gains towards the ₹12 lakh, as the Act is worded; the tax department's return utility for 2025-26 did not, so your final tax can be lower."),
    ("Standard deduction", "₹75,000 in the new regime, ₹50,000 in the old, for salaried people and pensioners."),
    ("Surcharge", "10% of the tax above ₹50 lakh of income, 15% above ₹1 crore, 25% above ₹2 crore, and 37% above ₹5 crore in the old regime only (the new regime stops at 25%). The 25% and 37% lines count only income other than dividends and capital gains taxed at 12.5% or 20%, and the surcharge on the tax on those never exceeds 15%. Marginal relief applies at each step."),
    ("Cess", "4% health and education cess on the tax and surcharge."),
    ("Capital gains", "Equity funds and listed shares: 20% short term, 12.5% long term above ₹1.25 lakh a year, counted after any unused basic exemption. Other long-term gains: 12.5% without indexation. Debt funds purchased from April 2023: your slab rate."),
]

FAQ = [
    ("Is income up to ₹12 lakh tax-free?", "In the new regime, yes, for residents with taxable income up to ₹12 lakh, through the rebate. For salaried people that means a salary up to ₹12.75 lakh after the ₹75,000 standard deduction. Capital gains taxed at special rates are not covered by the rebate."),
    ("Do senior citizens get a higher exemption?", "Only in the old regime: ₹3 lakh at 60 to 79 and ₹5 lakh at 80 and above, for residents. The new regime has one set of slabs for every age. Seniors also get a ₹50,000 deduction for deposit interest under 80TTB and a ₹50,000 health insurance limit under 80D in the old regime."),
    ("How are NRIs taxed?", "On income earned or received in India, at the same slabs, except dividends, which are taxed at 20% or the lower rate in a tax treaty. NRIs do not get the rebate, the higher exemption for seniors, 80TTB, or the use of the unused basic exemption against capital gains."),
    ("What changed with the Income-tax Act, 2025?", "It replaced the 1961 Act from 1 April 2026. It keeps the rates and limits, renumbers the sections, and replaces the old 'previous year' and 'assessment year' with a single tax year: tax year 2026-27 is 1 April 2026 to 31 March 2027, what used to be FY 2026-27 / AY 2027-28. Returns for it are due by 31 July 2027, or 31 August 2027 with business income and no audit."),
]


def qa(B, faq):
    return '<div class="qa">' + "".join(f"<h3>{B.e(q)}</h3><p>{B.e(a)}</p>" for q, a in faq) + "</div>"


def rules(B):
    return '<ul class="pl">' + "".join(f"<li><b>{B.e(k)}.</b> {B.e(x)}</li>" for k, x in COMMON) + "</ul>"


HOME_ = ("Tax", "/income-tax/")


def tax_pages(B, urls):
    S = Path(__file__).resolve().parent
    eng = (S / "tax_engine.js").read_text(encoding="utf-8")
    v = hashlib.sha1(eng.encode()).hexdigest()[:10]
    (B.DIST / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(S / "tax_engine.js", B.DIST / "assets" / "tax-engine.js")

    import tax_deductions as TD
    TD.deduction_pages(B, urls, {}, v)

    body = opening("What are the slabs?", "In the new regime, which applies unless you choose the old one, a resident pays nothing on income up to ₹12 lakh, or ₹12.75 lakh of salary. The old regime keeps its slabs and its deductions.", (HOME_,),
                   f'<p class="ro-go"><a class="act" href="/income-tax/calculator/">Work out your tax</a></p>')
    body += slab_sections() + sect("Rebate, surcharge, cess and gains", rules(B), note=f"Checked {CHECKED}.") + sect("Questions people ask", qa(B, FAQ))
    put(B, urls, "/income-tax/slabs-fy-2026-27/", f"Income tax slabs {FY}: new and old regime", f"Income tax slab rates for tax year {FY}: the new regime, the old regime for every age, the ₹12 lakh rebate, surcharge, cess and capital gains rates.",
        body, f"Slabs {FY}", "0.8", (HOME_,))
    hub(B, urls)


def hub(B, urls):
    dates = [("15 March 2027", "Last instalment of advance tax. By now, all of the year’s tax is paid."), ("31 March 2027", "Last day to use this year’s ₹1,25,000 of tax-free gain, and for old-regime savings such as ELSS and PPF. For the years before: last day to correct the FY 2025-26 return, with a fee of ₹1,000 or ₹5,000, and to file an updated return for FY 2021-22."), ("31 July 2027", "Last day to file the return, if you have no business income."), ("31 August 2027", "The same, with business or professional income and no audit."), ("31 December 2027", "Last day for a late return, or to correct one without a fee.")]
    body = opening("Tax is mostly a matter of dates.", "What you pay on an investment depends on when you purchased it, when you redeem it, and which side of 31 March that falls. These pages are for tax year 2026-27, the first under the Income-tax Act, 2025.")
    body += '<div class="wrap">' + links([("/income-tax/calculator/", "Old regime or new?", "Your tax in both, side by side: salary, rent, business, capital gains, deductions."), ("/calculators/capital-gains-tax/", "What is the tax on this gain?", "Funds, bonds and unlisted shares."),
                                          ("/learn/capital-gains-tax-on-mutual-funds/", "How are mutual funds taxed?", "The rates, the one-year line, and what a SIP does to it."), ("/income-tax/advance-tax-calculator/", "How much advance tax, and by when?", "The four dates, what to pay next, and the interest if you are late."),
                                          ("/income-tax/slabs-fy-2026-27/", "What are the slabs?", "Both regimes, every age, with the rebate and surcharge."), ("/income-tax/deductions/", "What can I deduct?", "80C, 80D, HRA, home loan, NPS: the limit, and the regime it needs.")]) + "</div>"
    body += sect("Dates to remember", tab(("By", "What"), dates).replace('class="rt words"', 'class="rt words dates"'), note=f"Under current rules, checked {CHECKED}. The department sometimes extends a date.")
    body += sect("How investments are taxed", tab(("", "Held a short time", "Held longer"), (("Equity funds and listed shares", "20%, up to 12 months", "12.5% above ₹1,25,000 a year"), ("Debt funds purchased from 1 April 2023", "At your slab", "At your slab"), ("Hybrid funds that are neither, and gold funds that invest in gold ETFs", "At your slab, up to 24 months", "12.5%"), ("Gold ETFs, listed bonds", "At your slab, up to 12 months", "12.5%"), ("Unlisted bonds and debentures", "At your slab", "At your slab"), ("PMS", "As if you held each share yourself", "The same"))) + '<p class="rs-n">Before surcharge and the 4% cess.</p>')
    put(B, urls, "/income-tax/", "Income tax and capital gains, tax year 2026-27", "Income tax for tax year 2026-27 under the Income-tax Act, 2025: both regimes compared, slabs, deductions, advance tax dates, and how funds, bonds and PMS are taxed.", body, "Tax", "0.9")
