"""Facts only the owner can give. Everything starts as None; a line that needs one appears on the site only once it is
filled in here (the footer in site/shell.py, and any page that uses line()). Never fill one in from a guess.

    import owner_facts as OF
    OF.line("Looking after families since {}.", OF.START_YEAR)   # "" while the fact is missing
"""
CIN = None                   # "U66190DL20XXPTC......"
REGISTERED_OFFICE = None     # the address on the company's register, if it is not the office in the footer
START_YEAR = None            # the year the company was incorporated
GRIEVANCE_NAME = None        # the person who answers complaints (footer, /grievances/, /privacy/ only)
GRIEVANCE_PHONE = None       # if not the office number
GRIEVANCE_EMAIL = None       # if not contact@
TEAM_SIZE = None
APRN = None                  # APMI distributor number, "APRN-....."
COMMISSION_FUNDS = None      # ("0.3%", "1.2%"): the range a year
COMMISSION_PMS = None
COMMISSION_AIF = None
COMMISSION_BONDS = None
REVIEW_DAYS = None           # working days from statement to written review
TAKES_NRI = None             # True or False
ARRANGES = ()                # of "sif", "nps", "loan", "gift-city", "nri-account": what we may say we arrange


def line(text, *facts):
    """the sentence with its facts filled in, or "" if any fact is missing"""
    return text.format(*facts) if facts and all(f is not None for f in facts) else ""
