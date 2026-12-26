"""Every tunable number of the family page. Fund rules (ratings, overlap, tax, lock-ins) are not here: they come from
rebalance/config.py, so the page and the written review cannot disagree."""

# kind -> (heading, block, when the bank account is credited, days before a figure counts as old, where the value comes from)
# Blocks: money (net worth, and can be used), things (net worth, but not money in reach), lent, owed.
# Steps, on the worst ordinary day: today; week; weeks; cond (at a cost, or under a condition); date (on its date; a holding with
# no date on our papers goes to "unknown").
# A fund with a lock-in and anything past its maturity date are placed by model.reach.
KINDS = {
    "savings": ("Savings accounts", "money", "today", 45, "bank balance"),
    "fund": ("Mutual funds", "money", "week", 45, "fund statement"),
    "share": ("Shares", "money", "week", 45, "statement"),
    "pms": ("PMS", "money", "weeks", 75, "PMS report"),
    "fd": ("Fixed deposits", "money", "cond", 100, "receipt"),
    "bond": ("Bonds", "money", "date", 100, "statement"),
    "aif": ("AIFs", "money", "date", 215, "fund’s report"),
    "insurance": ("Savings policies", "money", "cond", 400, "surrender value"),
    "ppf": ("PPF", "money", "cond", 400, "passbook"),
    "epf": ("EPF", "money", "cond", 400, "passbook"),
    "nps": ("NPS", "money", "cond", 125, "NPS statement"),
    "business": ("Business and unlisted shares", "money", "date", 400, "estimate"),
    "other": ("Everything else", "money", "date", 400, "your papers"),
    "home": ("Home and land", "things", None, 1100, "your estimate"),
    "gold": ("Gold and jewellery", "things", None, 400, "your estimate"),
    "lent": ("Money owed to you", "lent", None, 400, "your word"),
    "loan": ("Loans", "owed", None, 100, "statement"),
}
STEPS = {"today": "Today", "week": "Within a week", "weeks": "Within weeks", "cond": "Early, at a cost", "date": "On a fixed date",
         "unknown": "We do not know"}
ALIASES = {
    "savings account": "savings", "bank": "savings", "current account": "savings", "cash": "savings",
    "mutual fund": "fund", "mf": "fund", "shares": "share", "stock": "share", "stocks": "share", "equity": "share",
    "fixed deposit": "fd", "deposit": "fd", "term deposit": "fd", "recurring deposit": "fd", "rd": "fd",
    "bonds": "bond", "gold bond": "bond", "sgb": "bond", "ncd": "bond", "provident fund": "epf", "pf": "epf",
    "public provident fund": "ppf", "sukanya": "other", "nsc": "other", "scss": "other", "post office": "other", "policy": "insurance",
    "insurance policy": "insurance", "ulip": "insurance", "jewellery": "gold", "jewelry": "gold", "house": "home", "flat": "home", "land": "home",
    "property": "home", "plot": "home", "home loan": "loan", "car loan": "loan", "personal loan": "loan", "overdraft": "loan", "debt": "loan",
    "unlisted": "business", "unlisted shares": "business", "company": "business", "money lent": "lent", "owed to us": "lent",
}
LOAN_WORDS = r"\b(loan|overdraft|emi|mortgage|credit card|borrow\w*|owed to the bank)\b"      # refused under any kind but loan
ALREADY_READY = ("Overnight", "Liquid", "Money Market", "Ultra Short Term", "Ultra Short to Short Term", "Arbitrage")
NO_NOMINEE = ("home", "gold", "lent", "loan", "business")      # asked about only when the sheet says something

# finding thresholds
COMPANY_MAX = 0.05            # one company the family holds shares of, above this share of its money ...
COMPANY_MAX_FUNDS = 0.10      # ... or above this when it comes only through funds
COMPANY_MIN_RS = 100_000      # ... and above this many rupees
EMERGENCY_MONTHS = 6          # months of expenses kept ready
GOAL_YEARS = 3                # a goal this near is money already spoken for
IDLE_MIN = 0.02               # spare cash is mentioned only above this share of the family's money ...
IDLE_MIN_RS = 100_000         # ... and above this many rupees
GAIN_MIN_RS = 10_000          # gain room is mentioned only when at least this much long-term gain is there to take
FIRST_SCREEN = 3              # findings on the first screen
SHOW_NEXT = 4                 # findings listed after those; the rest fold behind one line
ROWS = 6                      # rows in one finding before "and n more"
STATEMENT_FRESH = 45          # a fund statement this many days old still speaks for the tax year so far
# funds whose share positions are partly hedged: seeing through them would count a company more than once
HEDGED = ("Arbitrage", "Equity Savings", "Balanced Advantage")

# Claims after a death. Read at the source on 25 December 2026: RBI's 2025 directions on deceased customers' claims
# (rbi.org.in, notification 12901) and SEBI's circular of 23 July 2026.
CLAIM_CHECKED = "25 December 2026"
BANK_SIMPLE, COOP_SIMPLE, FUND_SIMPLE = 1_500_000, 500_000, 1_000_000
BANK_DAYS, FUND_DAYS = 15, 21
