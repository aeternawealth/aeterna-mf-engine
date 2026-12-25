"""Every tunable number of the family page. Fund rules (ratings, overlap, tax, lock-ins) are not here: they come from
rebalance/config.py, so the page and the written review cannot disagree."""

# kind -> (heading, how the money is reached, days before a figure counts as old)
#   now: within days; date: on its maturity date (unknown when no date is given); fund: see model.reach
KINDS = {
    "savings": ("Savings accounts", "now", 60),
    "fund": ("Mutual funds", "fund", 60),
    "share": ("Shares", "now", 60),
    "pms": ("PMS", "now", 120),
    "gold": ("Gold", "now", 400),
    "fd": ("Fixed deposits", "date", 400),
    "bond": ("Bonds", "date", 400),
    "aif": ("AIFs", "date", 200),
    "insurance": ("Insurance policies with savings", "date", 400),
    "ppf": ("PPF", "date", 400),
    "epf": ("EPF", "date", 400),
    "nps": ("NPS", "date", 200),
    "other": ("Everything else", "date", 400),
}
ALIASES = {
    "savings account": "savings", "bank": "savings", "current account": "savings", "cash": "savings",
    "mutual fund": "fund", "mf": "fund", "shares": "share", "stock": "share", "stocks": "share", "equity": "share",
    "fixed deposit": "fd", "deposit": "fd", "term deposit": "fd", "recurring deposit": "fd", "rd": "fd",
    "bonds": "bond", "gold bond": "bond", "sgb": "bond", "ncd": "bond", "provident fund": "epf", "pf": "epf",
    "public provident fund": "ppf", "sukanya": "other", "nsc": "other", "scss": "other", "post office": "other", "policy": "insurance",
    "insurance policy": "insurance", "ulip": "insurance", "jewellery": "gold",
}
ALREADY_READY = ("Overnight", "Liquid", "Money Market", "Ultra Short Term", "Ultra Short to Short Term", "Arbitrage")

# finding thresholds
COMPANY_MAX = 0.05            # one company above this share of everything the family owns
EMERGENCY_MONTHS = 6          # months of expenses kept ready
IDLE_MIN = 0.02               # idle cash is mentioned only above this share of the total ...
IDLE_MIN_RS = 100_000         # ... and above this many rupees
GAIN_MIN_RS = 10_000          # gain room is mentioned only when at least this much long-term gain is there to take
SHOW_FIRST = 7                # findings shown first; the rest fold behind them
# funds whose share positions are partly hedged: seeing through them would count a company more than once
HEDGED = ("Arbitrage", "Equity Savings", "Balanced Advantage")
