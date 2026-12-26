"""The dated tax facts of the site, once. The tax pages (site/sections/tax.py) print them, tests/test_tax_pages.py works the
examples from them, and tools/audit.py fails when the day in CHECK_BY has passed: open the source again, correct the value,
move the day. Read from the text of the Income-tax Act, 2025 as amended by the Finance Act, 2026, unless the line says otherwise."""
from datetime import date

YEAR, CHECKED, READ = "2026-27", "25 December 2026", "read 25 December 2026"

# what to open again, and by when: (what, where it is written, last day it may stand unchecked)
CHECK_BY = {
    "rates": ("Rates, slabs, rebate and limits", "Income-tax Act, 2025, and the Finance Act of the year. A Finance Bill comes on 1 February", date(2027, 4, 1)),
    "cii": ("The cost inflation index for the new year", "CBDT notification under s.72(8)", date(2027, 4, 1)),
    "dates": ("Return dates, and any extension", "s.263(1), s.408, CBDT circulars, incometax.gov.in", date(2027, 3, 1)),
    "tds": ("TDS and TCS rates and limits", "s.393, s.394 and the Finance Act of the year", date(2027, 4, 1)),
    "hra": ("Cities where half of basic pay counts for HRA", "rule 279, Income-tax Rules, 2026, as shown on the department's site", date(2027, 4, 1)),
    "money_abroad": ("US$1 million a year out of India", "RBI Master Direction, Remittance of Assets, updated 29 June 2026", date(2027, 6, 29)),
}


def stale(today=None):
    """[(what, where, day)] past the day by which somebody had to look again"""
    t = today or date.today()
    return [v for v in CHECK_BY.values() if t > v[2]]


SRC = {
    "act": ("Income-tax Act, 2025 (Act 30 of 2025)", "https://www.incometaxindia.gov.in/"),
    "fa": ("Finance Act, 2026 (Act 4 of 2026)", "https://www.incometaxindia.gov.in/"),
    "memo": ("Budget 2026: memorandum explaining the changes", "https://www.indiabudget.gov.in/doc/memo.pdf"),
    "cii": ("Cost inflation index 2026-27: 384 (CBDT notification 85/2026)", "https://taxguru.in/income-tax/cost-inflation-index-fy-2026-27-notified-384-cbdt-notification-85-2026.html"),
    "rbi": ("RBI Master Direction: Remittance of Assets", "https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=10197"),
    "faq": ("The tax portal’s answers on the 2026 scheme for assets abroad", "https://www.incometax.gov.in/iec/foportal/newdownloads/form1/of%20fast-ds-faq"),
    "rule279": ("Income-tax Rules, 2026, rule 279: the eight cities", "https://www.incometaxindia.gov.in/"),
    "portal": ("The income tax portal", "https://www.incometax.gov.in/iec/foportal/"),
}

# ---------------------------------------------------------------- figures
CESS = 1.04
EXEMPT = 125000                          # s.198(2): equity gains a year without tax
EQ_SHORT, LONG, INDEXED = .20, .125, .20      # s.196, s.197 and 198, s.197(3)
CII = dict(zip(range(2001, 2027), (100, 105, 109, 113, 117, 122, 129, 137, 148, 167, 184, 200, 220, 240, 254, 264, 272, 280, 289, 301, 317, 331, 348, 363, 376, 384)))
NOW = 2026
NEW = [(0, 4e5, 0), (4e5, 8e5, 5), (8e5, 12e5, 10), (12e5, 16e5, 15), (16e5, 20e5, 20), (20e5, 24e5, 25), (24e5, None, 30)]      # s.202
OLD = {"<60": [(0, 2.5e5, 0), (2.5e5, 5e5, 5), (5e5, 10e5, 20), (10e5, None, 30)], "60-79": [(0, 3e5, 0), (3e5, 5e5, 5), (5e5, 10e5, 20), (10e5, None, 30)], "80+": [(0, 5e5, 0), (5e5, 10e5, 20), (10e5, None, 30)]}
HRA_CITIES = "Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Pune or Ahmedabad"
UPDATED = ((25, "within 12 months"), (50, "12 to 24 months"), (60, "24 to 36 months"), (70, "36 to 48 months"))      # s.267(5), after the year that follows the tax year

# ---------------------------------------------------------------- dates: (day, what, words, where to read more). Kept in order; the pages drop those gone by.
DATES = (
    (date(2026, 12, 31), "Late return, last day", "For April 2025 to March 2026. The last day to claim a refund if you have not filed, and to correct a filed return without a fee."),
    (date(2027, 3, 15), "Advance tax, last part", "All of the year’s tax, less what was deducted for you."),
    (date(2027, 3, 31), "The tax year ends", "This year’s ₹1,25,000 of tax-free gain, and old-regime savings. Also the last day to correct the 2025-26 return, with a fee, or to update the 2021-22 one."),
    (date(2027, 6, 15), "Advance tax, 15%", "The first part for 2027-28."),
    (date(2027, 7, 31), "The return", "For 2026-27, if you have no business income."),
    (date(2027, 8, 31), "The return, with a business", "Business or professional income, and no audit."),
    (date(2027, 9, 15), "Advance tax, 45%", "The second part for 2027-28."),
    (date(2027, 10, 31), "The return, audited", "Where the accounts must be audited."),
    (date(2027, 12, 15), "Advance tax, 75%", "The third part for 2027-28."),
    (date(2027, 12, 31), "Late return, last day", "For 2026-27. The last day to claim a refund if you have not filed, and to correct a filed return without a fee."),
    (date(2028, 3, 31), "Last correction", "Of the 2026-27 return, with a fee."),
)


def ahead(n=None, today=None):
    t = today or date.today()
    return [d for d in DATES if d[0] >= t][:n]


# ---------------------------------------------------------------- the 1961 number, the 2025 number, what it is, our page on it
_D = "/income-tax/deductions/"
_CG, _PR, _GI, _NR, _ID, _DR, _SL = ("/income-tax/" + x + "/" for x in ("capital-gains", "property", "gifts-and-inheritance", "nri", "interest-dividends-tds", "dates-and-returns", "slabs-fy-2026-27"))
SECTIONS = (
    ("10(13A)", "Schedule III, line 11", "House rent allowance", _D + "hra-exemption/"), ("16", "19", "Standard deduction on salary", _D + "standard-deduction/"), ("17", "17", "What counts as a perquisite", ""),
    ("24", "22", "Home-loan interest", _D + "section-24b-home-loan-interest/"), ("45", "67", "Gains are taxed when you transfer", _CG), ("46A", "69", "A company takes back its shares", _CG), ("47", "70", "What is not a transfer", _CG),
    ("48", "72", "How a gain is worked out", _CG), ("49", "73", "Your cost for what you were given or left", _GI), ("50AA", "76", "Debt funds and unlisted bonds", _CG), ("50C", "78", "Registered value of property", _PR),
    ("50CA", "79", "Fair value of unlisted shares", _CG), ("54", "82", "A house for a house", _PR), ("54B", "83", "Farm land for farm land", _PR), ("54EC", "85", "Bonds after a property sale", _PR), ("54F", "86", "A house for any other asset", _PR),
    ("55", "90", "Values of April 2001 and January 2018", _CG), ("56(2)(x)", "92", "Gifts", _GI), ("57", "93", "What comes off other income", _ID), ("60 to 64", "96 to 99", "Income counted as yours", _GI),
    ("70", "108", "Losses against gains", _CG), ("71", "109", "Losses against other income", _CG), ("74", "111", "Gains losses carried forward", _CG), ("80", "121", "A loss needs a return on time", _CG),
    ("80C", "123", "PF, PPF, ELSS, insurance", _D + "section-80c/"), ("80CCD(1B)", "124(3)", "Your own NPS", _D + "section-80ccd-1b/"), ("80CCD(2)", "124(1) and (2)", "Your employer’s NPS", _D + "section-80ccd-2/"),
    ("80D", "126", "Health insurance", _D + "section-80d/"), ("80DD", "127", "A dependant with a disability", _D + "section-80dd/"), ("80DDB", "128", "Treatment of listed illnesses", _D + "section-80ddb/"), ("80E", "129", "Education-loan interest", _D + "section-80e/"),
    ("80EE", "130", "Home loans of 2016-17", _D + "section-24b-home-loan-interest/"), ("80EEA", "131", "Home loans of 2019 to 2022", _D + "section-24b-home-loan-interest/"), ("80EEB", "132", "Electric vehicle loans of 2019 to 2023", _D),
    ("80G", "133", "Donations", _D + "section-80g/"), ("80GG", "134", "Rent without an allowance", _D + "section-80gg/"), ("80TTA", "153", "Savings interest", _D + "section-80tta/"), ("80TTB", "153", "Deposit interest from 60", _D + "section-80ttb/"),
    ("80U", "154", "Your own disability", _D + "section-80u/"), ("87A", "156", "The rebate", _D + "section-87a-rebate/"), ("89", "157", "Relief for arrears of pay", ""), ("90", "159", "Tax treaties", _NR), ("91", "160", "Credit without a treaty", ""),
    ("111A", "196", "Equity held for a year or less", _CG), ("112", "197", "Other long-term gains", _CG), ("112A", "198", "Equity held longer", _CG), ("115A", "207", "Dividends to those abroad", _NR), ("115BAC", "202", "The new regime", _SL),
    ("115BBE", "195", "Unexplained income", ""), ("115BBH", "194", "Crypto", _CG), ("139", "263", "The return", _DR), ("139(8A)", "263(6)", "The updated return", _DR), ("140B", "267", "Extra tax on an updated return", _DR), ("142(1)", "268", "A request for papers", ""),
    ("143", "270", "Checking and scrutiny", ""), ("148", "280", "A year reopened", ""), ("148A", "281", "Notice before reopening", ""), ("154", "287", "Correcting a plain mistake", ""), ("156", "289", "A demand", ""), ("192", "392", "TDS on salary", ""),
    ("194A", "393", "TDS on interest", _ID), ("194", "393", "TDS on dividends", _ID), ("194-IA", "393", "TDS on property", _PR), ("194-IB", "393", "TDS on rent", _ID), ("195", "393(2)", "TDS on payments abroad", _NR), ("197", "395", "A lower TDS certificate", _NR),
    ("197A", "393(6)", "The declaration that no tax is due", _ID), ("206C", "394", "TCS", _ID), ("208", "404", "Who pays advance tax", _DR), ("211", "408", "Advance tax dates", _DR), ("234A", "423", "Interest on a late return", _DR), ("234B", "424", "Interest on advance tax not paid", _DR),
    ("234C", "425", "Interest on a late instalment", _DR), ("234F", "428", "The late fee", _DR), ("270A", "439", "Penalty", ""), ("285BB", "510", "The annual information statement", _DR),
)
