"""Facts only the owner can give. Everything starts as None; a line that needs one appears on the site only once it is
filled in here (the footer in site/shell.py, and any page that uses line()). Never fill one in from a guess.

    import owner_facts as OF
    OF.line("Looking after families since {}.", OF.START_YEAR)   # "" while the fact is missing
"""
CIN = None                   # public company sites say U66301DL2024PTC440019; owner to compare with his certificate, then fill in
REGISTERED_OFFICE = None     # the same sites and AMFI's register say "B-5/7, Safdarjung Enclave, New Delhi 110029"
INCORPORATED = None          # the same sites say "18 December 2024"
START_YEAR = None            # the year the company was incorporated
GRIEVANCE_NAME = None        # the person who answers complaints (footer, /grievances/, /privacy/ only)
GRIEVANCE_PHONE = None       # if not the office number
GRIEVANCE_EMAIL = None       # if not contact@
RUN_BY = ("Harshit Aggarwal", "a Chartered Accountant")   # owner, 26 Dec 2026: may be named. On /about/ only: one line of text, no photograph
DIRECTORS = "Harshit Aggarwal and Shantnu Singh Sangwan"   # owner, 26 Dec 2026. Only in the company's details on /about/
TEAM_SIZE = None             # "six" : how many people work here
TEAM_WORK = ()               # what each does, without names: ("reads the funds and writes the reviews", ...)
TEAM_EXPERIENCE = None       # one sentence, for example "Between us, ... years with ..."
WHO_REPLIES = None           # one sentence: who answers the WhatsApp number
OFFICE_PHOTO = None          # ("office.jpg", "Our door on Africa Avenue Marg"): our own photograph, put in site/, no people in it
FUND_HOUSES = ()             # (name, SEBI registration number) of each fund house we work with (/disclosures/#fund-houses)
APRN = None                  # APMI distributor number, "APRN-....."
COMMISSION_FUNDS = None      # ("0.3%", "1.2%"): the range a year, of what the investment is worth; the other three have the same shape
COMMISSION_PMS = None
COMMISSION_AIF = None
COMMISSION_BONDS = None
REVIEW_DAYS = None           # working days from statement to written review
TAKES_NRI = None             # True or False
ARRANGES = ()                # of "sif", "nps", "loan", "gift-city", "nri-account": what we may say we arrange


def line(text, *facts):
    """the sentence with its facts filled in, or "" if any fact is missing"""
    return text.format(*facts) if facts and all(f is not None for f in facts) else ""
