"""Aeterna MF Engine - configuration: categories, benchmarks, protocols, weights.

Every number the engine produces is computed deterministically in Python from
public data. The weights below are the "house view" and are meant to be
reviewed against the walk-forward backtest (backtest.py) each quarter.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
NAV_DIR = DATA / "nav"
MANUAL = DATA / "manual"          # optional ter.csv / aum.csv / flags.csv dropped by hand or by an agent
OUT = ROOT / "outputs"

NAVALL_URL = "https://portal.amfiindia.com/spages/NAVAll.txt"
SCHEME_MASTER_URL = "https://portal.amfiindia.com/DownloadSchemeData_Po.aspx?mf=0"   # full line names: plan and option
MFAPI_URL = "https://api.mfapi.in/mf/{code}"
TRI_URL = "https://www.niftyindices.com/BackPage/getTotalReturnIndexString"
TRI_LIST_URL = "https://www.niftyindices.com/BackPage/gethistoricaltypeindexdata"
TRI_GROUPS = ["Broad Market Indices", "Sectoral Indices", "Strategy Indices", "Thematic Indices"]
HISTORY_START = "01-Jan-2013"

HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AeternaMFEngine/1.0",
    "Accept": "application/json, text/plain, */*",
}

# ---------------------------------------------------------------------------
# Category normalisation. AMFI uses two naming generations ("Equity Scheme -
# Large Cap Fund" and "Equity Schemes - Large Cap Fund"); we key on keywords.
# Order matters: first match wins.
# ---------------------------------------------------------------------------
CATEGORY_RULES = [
    ("large & mid", "Large & Mid Cap"),
    ("large cap", "Large Cap"),
    ("mid cap", "Mid Cap"),
    ("small cap", "Small Cap"),
    ("multi cap", "Multi Cap"),
    ("flexi cap", "Flexi Cap"),
    ("focused", "Focused"),
    ("elss", "ELSS"),
    ("value", "Value"),
    ("contra", "Contra"),
    ("dividend yield", "Dividend Yield"),
    ("sectoral", "Sectoral/Thematic"),
    ("thematic", "Sectoral/Thematic"),
]
INDEX_CATEGORY_KEYS = ["index funds - equity", "other scheme - index funds"]
# Hybrid categories handled so far (AMFI raw-category keyword -> our category). Debt and the other hybrid
# categories follow; each needs its own yardstick and protocol before it is added.
HYBRID_RULES = [("arbitrage", "Arbitrage"), ("aggressive hybrid", "Aggressive Hybrid"), ("balanced advantage", "Balanced Advantage"),
                ("dynamic asset allocation", "Balanced Advantage"), ("equity savings", "Equity Savings"), ("multi asset", "Multi Asset Allocation"),
                ("conservative hybrid", "Conservative Hybrid"), ("balanced hybrid", "Balanced Hybrid")]
# composite benchmark for each hybrid category: equity leg (Nifty 50 TRI) and its weight; the rest is the median
# bond fund ('bond') or the median liquid fund ('liquid'), per plan type. SEBI's own tier-1 hybrid benchmarks are
# CRISIL indices we cannot use; these composites follow their equity shares.
HYBRID_COMPOSITE = {
    "Aggressive Hybrid": (.65, "bond"), "Balanced Advantage": (.50, "bond"), "Equity Savings": (.35, "liquid"),
    "Multi Asset Allocation": (.60, "bond"), "Balanced Hybrid": (.50, "bond"), "Conservative Hybrid": (.20, "bond"),
}
HYBRID_EQUITY_INDEX = "NIFTY 50"
BOND_CATEGORY_KEYS = ["corporate bond", "banking and psu"]   # AMFI raw categories averaged into the bond-fund yardstick
# Debt funds. SEBI re-categorised debt schemes in 2026 and AMCs are renaming in stages, so AMFI lists both
# "Debt Scheme - Short Duration Fund" and "Income/Debt Oriented Schemes - Short Term Fund". Both map to the new
# names. Order matters: first match wins (e.g. 'ultra short to short term' before 'ultra short').
DEBT_RULES = [("overnight", "Overnight"), ("liquid", "Liquid"), ("money market", "Money Market"),
              ("ultra short to short term", "Ultra Short to Short Term"), ("low duration", "Ultra Short to Short Term"),
              ("ultra short", "Ultra Short Term"),
              ("medium to long", "Medium to Long Term"), ("medium", "Medium Term"),
              ("short", "Short Term"), ("long", "Long Term"),
              ("dynamic", "Dynamic Term"), ("corporate bond", "Corporate Bond"), ("credit risk", "Credit Risk"),
              ("banking and psu", "Banking & PSU"), ("10-year constant maturity", "Gilt 10-Year Constant Maturity"),
              ("10 year", "Gilt 10-Year Constant Maturity"), ("gilt", "Gilt"), ("floating", "Floating Rate"), ("floater", "Floating Rate"),
              ("sectoral", "Debt Sectoral")]
DEBT_CATEGORIES = ["Overnight", "Liquid", "Money Market", "Ultra Short Term", "Ultra Short to Short Term", "Short Term",
                   "Medium Term", "Medium to Long Term", "Long Term", "Dynamic Term", "Corporate Bond", "Credit Risk",
                   "Banking & PSU", "Gilt", "Gilt 10-Year Constant Maturity", "Floating Rate", "Debt Sectoral"]
# money that must not move: compared on steadiness, cost and size; a one-year record is enough to be rated
DEBT_CASH_LIKE = {"Overnight", "Liquid", "Money Market", "Ultra Short Term", "Ultra Short to Short Term"}
DEBT_MIN_HISTORY_YEARS = {"Overnight": 1.0, "Liquid": 1.0, "Money Market": 1.0}
# a single day's fall this far below the category median that day is not interest rates: it is a default or
# downgrade in the portfolio (credit event)
CREDIT_EVENT_DAY = {"cash": -0.004, "duration": -0.008, "long": -0.012}
DEBT_SOVEREIGN = {"Gilt", "Gilt 10-Year Constant Maturity"}
DEBT_LONG = {"Long Term", "Medium to Long Term", "Dynamic Term", "Gilt", "Gilt 10-Year Constant Maturity"}

# how gains are taxed (equity-oriented: 65%+ in Indian shares; 'debt': more than 65% in debt; 'other': in between)
TAX_CLASS = {"Arbitrage": "equity", "Aggressive Hybrid": "equity", "Balanced Advantage": "equity", "Equity Savings": "equity",
             "Multi Asset Allocation": "other", "Balanced Hybrid": "other", "Conservative Hybrid": "debt"}
TAX_CLASS.update({c: "debt" for c in DEBT_CATEGORIES})   # debt funds: gains taxed at the slab rate, however long held
# Funds that invest mainly in shares listed abroad are not equity-oriented for tax (65%+ must be in Indian listed
# equity), whatever their AMFI category: since 23 Jul 2024 they are taxed like 'other' (12.5% after 24 months, slab
# rate before). AMFI files them under Index Funds or Sectoral/Thematic, so the category alone labels them 'equity'.
# Dec 2026: NASDAQ 100, S&P 500, US Bluechip, Taiwan, Japan, Asian and international equity funds were shown as equity.
# A fund that mixes Indian and overseas shares (e.g. "India Domestic & World") is left to its category.
OVERSEAS_EQUITY_NAME = re.compile(
    r"nasdaq|s&p 500|\bus\b|u\.s\.|taiwan|japan|china|hang seng|\basian\b|\basia\b|international|global|world|overseas"
    r"|europe|emerging market|nyse|fang", re.I)
MIXED_INDIA_NAME = re.compile(r"india domestic", re.I)


def tax_class(category: str, name: str) -> str:
    """How a fund's gains are taxed: 'equity', 'other' or 'debt'."""
    cls = TAX_CLASS.get(category, "equity")
    if cls == "equity" and OVERSEAS_EQUITY_NAME.search(name or "") and not MIXED_INDIA_NAME.search(name or ""):
        return "other"
    return cls
# Three master categories for the site: every category maps to one
ASSET_CLASS = {c: "Hybrid" for c in ["Arbitrage", "Aggressive Hybrid", "Balanced Advantage", "Equity Savings",
                                     "Multi Asset Allocation", "Balanced Hybrid", "Conservative Hybrid"]}   # everything else (equity categories, equity index funds) -> "Equity"
ASSET_CLASS.update({c: "Debt" for c in DEBT_CATEGORIES})
LIQUID_CATEGORY_KEY = "liquid fund"     # AMFI raw category of the liquid funds used as the arbitrage yardstick

# Benchmark (Total Return Index) per category - SEBI tier-1 style benchmarks.
CATEGORY_BENCHMARK = {
    "Large Cap": "NIFTY 100",
    "Large & Mid Cap": "NIFTY LARGEMIDCAP 250",
    "Mid Cap": "NIFTY MIDCAP 150",
    "Small Cap": "NIFTY SMALLCAP 250",
    "Multi Cap": "NIFTY500 MULTICAP 50:25:25",
    "Flexi Cap": "NIFTY 500",
    "Focused": "NIFTY 500",
    "ELSS": "NIFTY 500",
    "Value": "NIFTY 500",
    "Contra": "NIFTY 500",
    "Dividend Yield": "NIFTY 500",
    "Sectoral/Thematic": "NIFTY 500",
    "Arbitrage": "NIFTY 50 ARBITRAGE",   # SEBI tier-1 benchmark; falls back to the median arbitrage fund if absent
}

# Thematic sub-buckets so a pharma fund is compared with pharma funds.
THEME_RULES = [
    (["bank", "financial", "finserv", "bfsi"], "Banking & Financials", "NIFTY FINANCIAL SERVICES"),
    (["pharma", "health"], "Pharma & Healthcare", "NIFTY HEALTHCARE INDEX"),
    (["technology", "digital", " it ", "tech"], "Technology", "NIFTY IT"),
    (["infra", "infrastructure"], "Infrastructure", "NIFTY INFRASTRUCTURE"),
    (["consumption", "consumer", "fmcg"], "Consumption", "NIFTY INDIA CONSUMPTION"),
    (["psu", "public sector"], "PSU", "NIFTY PSE"),
    (["mnc"], "MNC", "NIFTY MNC"),
    (["manufactur"], "Manufacturing", "NIFTY INDIA MANUFACTURING"),
    (["business cycle"], "Business Cycle", "NIFTY 500"),
    (["quant"], "Quant / Factor", "NIFTY 500"),
    (["momentum"], "Momentum", "NIFTY 500"),
    (["esg"], "ESG", "NIFTY 500"),
    (["international", "global", "us ", "nasdaq", "overseas"], "International", None),
    (["energy", "power"], "Energy", "NIFTY ENERGY"),
    (["defence"], "Defence", "NIFTY INDIA DEFENCE"),
]
THEME_MIN_PEERS = 4   # below this, thematic funds are ranked in the broad "Other Themes" bucket
THEME_MIN_RATED = 6   # a theme needs >= 6 rated (3Y+) funds per plan to be its own peer group
MERGE_PEER_GROUPS = {"Contra": "Value / Contra", "Value": "Value / Contra"}  # SEBI: an AMC may run a value OR a contra fund - same job

# ---------------------------------------------------------------------------
# Gates & tiers
# ---------------------------------------------------------------------------
MIN_HISTORY_YEARS_ACTIVE = 3.0
MIN_HISTORY_YEARS_INDEX = 1.0
STALE_NAV_DAYS = 10             # NAV older than this vs latest market date -> excluded
# Absolute guard: A+ must have beaten its benchmark on BOTH the recent 3Y CAGR and the median rolling 3Y window;
# A must have beaten it on at least one. Otherwise the tier is capped at B (relative rank alone is not enough).
ABSOLUTE_GUARD = True
TIER_CUTS = [                   # (label, min percentile rank of blended score within peer group, min score)
    ("A+", 0.90, 70),
    ("A", 0.70, 55),
    ("B", 0.30, 0),
    ("C", 0.0, 0),
]

# ---------------------------------------------------------------------------
# Protocols: metric -> (pillar, weight, higher_is_better)
# Weights inside a protocol need not sum to 100; they are renormalised over
# the metrics actually available for that fund (e.g. if TER is missing).
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------- equity: v8, a model per category
# Each entry is metric -> (pillar, weight, higher is better). How it was chosen: docs/history/rating_research.md
# (the production engine at every month-end 2015 to 2026, Regular and Direct, closed funds included). A category has
# its own model only where that did better than the core model by 3 points or more both before and after COVID.
EQUITY_MODEL = "v8"
EQUITY_CATEGORIES = ["Large Cap", "Large & Mid Cap", "Mid Cap", "Small Cap", "Flexi Cap", "Multi Cap", "Focused", "ELSS", "Value", "Contra",
                     "Value / Contra", "Dividend Yield", "Sectoral/Thematic"]


def _size(cat, w):
    """the size tilt for a category: what a manager there can choose (see the Method page)"""
    if cat == "Mid Cap":
        return {"style_small": ("Size tilt", w / 2, True), "style_n50": ("Size tilt", w / 2, False)}
    if cat == "Small Cap":
        return {"style_mid": ("Size tilt", w, False)}          # purity: less drift up into mid caps
    if cat == "Multi Cap":
        return {"style_n50": ("Size tilt", w, False)}          # the free 25%, away from the Nifty 50
    return {"style_small": ("Size tilt", w / 2, True), "style_mid": ("Size tilt", w / 2, True)}


def _core(cat):
    p = {f"mom_{m}m": ("Momentum", 13.75, True) for m in (1, 3, 6, 12)}
    p["upside_capture_3y"] = ("Upside capture", 30, True)
    p.update(_size(cat, 15))
    return p


def rebound(cat):
    """after-a-fall criteria: the funds that rebound first after the category's index has fallen"""
    return {"upside_capture_3y": ("Rebound", 30, True), "beta_3y": ("Rebound", 25, True), "style_val": ("Rebound", 20, True), **_size(cat, 25)}


V8_SMALL = {"mom_1m": ("Momentum", 25, True), "mom_3m": ("Momentum", 25, True), "beta_3y": ("Market exposure", 20, True),
            "age_years": ("Fund size and age", 15, False), **_size("Small Cap", 15)}
V8_QUALITY = {**{f"mom_{m}m": ("Momentum", 11.25, True) for m in (1, 3, 6, 12)}, "upside_capture_3y": ("Upside capture", 20, True),
              "info_ratio_3y": ("Risk-adjusted", 10, True), "capture_ratio_3y": ("Risk-adjusted", 10, True), **_size("Large & Mid Cap", 15)}
V8_MID = {"mom_1m": ("Momentum", 25, True), "mom_3m": ("Momentum", 25, True), "beta_3y": ("Market exposure", 20, True),
          "age_years": ("Fund size and age", 15, False), **_size("Mid Cap", 15)}
V8_FOCUSED = {"tracking_err_3y": ("Conviction", 40, True), **{f"mom_{m}m": ("Momentum", 20, True) for m in (3, 6, 12)}}
# Multi Cap: three views scored separately, each turned into a place in the peer group, and the places averaged
V8_ENSEMBLE = {"Multi Cap": [_core("Multi Cap"),
                             {"downside_capture_3y": ("Defence", 50, False), "max_drawdown_3y": ("Defence", 30, True), "capture_ratio_3y": ("Defence", 20, True)},
                             {"style_qual": ("Quality", 50, True), "capture_ratio_3y": ("Quality", 50, True)}]}
V8_MODEL_NAME = {"Large & Mid Cap": "all-rounder", "Mid Cap": "mid-cap", "Small Cap": "small-cap", "Multi Cap": "momentum and defence",
                 "Focused": "conviction"}
V8_APLUS, V8_A = 75, 65     # v8 tiers: by score, any number of funds (the test: higher hit rates than a fixed top 10%)


def v8_protocol(cat):
    if cat == "Large & Mid Cap": return V8_QUALITY
    if cat == "Mid Cap": return V8_MID
    if cat == "Small Cap": return V8_SMALL
    if cat == "Focused": return V8_FOCUSED
    if cat in V8_ENSEMBLE:     # the merged inputs, for the fund page and the history's reasons; the score is the ensemble
        m = {}
        for p in V8_ENSEMBLE[cat]:
            for k, (pl, w, h) in p.items():
                m[k] = (pl, m.get(k, (pl, 0, h))[1] + w / len(V8_ENSEMBLE[cat]), h)
        return m
    return _core(cat)


MARKET_DAYS = 200        # after-a-fall mode when the category's index is below its 200-day average on the rating date

INDEX_PROTOCOL = {
    "tracking_diff_1y":     ("Tracking", 35, True),   # fund minus index return (negative); closer to 0 better
    "tracking_err_1y":      ("Tracking", 30, False),   # index fund AUM dropped: liquidity matters for ETFs, not index funds
    "tracking_diff_3y":     ("Tracking", 15, True),
    "ter":                  ("Cost", 20, False),
}

# Arbitrage funds (hybrid): cash-futures arbitrage, so returns sit close to short-term rates. They are compared
# with each other on return over the arbitrage index (which has no costs, so most funds trail it), consistency,
# cost and size; the absolute guard for A/A+ is beating the median liquid fund (protocols.assign_tiers).
ARBITRAGE_PROTOCOL = {
    "roll1y_excess_median": ("Return", 25, True),    # median rolling 1-year return over the arbitrage index
    "excess_cagr_3y":       ("Return", 15, True),
    "roll1y_hit_rate":      ("Consistency", 10, True),
    "vol_3y":               ("Consistency", 10, False),   # monthly-return volatility, annualised
    "neg_months_3y":        ("Consistency", 5, False),    # share of months with a negative return
    "ter_base":             ("Cost", 25, False),   # the fund's fee; trading taxes are already in the returns above
    "aum_size":             ("Size", 10, True),           # AUM capped at ARB_AUM_CAP: below it, too few trades to spread costs
}
ARB_AUM_CAP = 5000   # Rs crore; above this, size earns no more credit
# Investors pick arbitrage over liquid funds for tax: liquid-fund gains are taxed at the slab rate, arbitrage gains
# as equity. The liquid comparison that decides A/A+ is after tax for a top-slab investor holding over a year:
# 30% + 4% cess on liquid gains; 12.5% LTCG + 4% cess on arbitrage gains (surcharge and the Rs 1.25 lakh
# exemption ignored, both of which only widen the gap). Before-tax figures are shown as well.
TAX_SLAB_TOP = 0.312
TAX_EQUITY_LTCG = 0.13


# Hybrid funds (other than arbitrage) exist to soften falls: they are compared with peers on return over their
# composite, consistency, how much of the market's falls they took, their worst fall, and the fund fee.
HYBRID_PROTOCOL = {
    "roll3y_excess_median": ("Return", 15, True),
    "roll3y_hit_rate":      ("Return", 10, True),
    "info_ratio_3y":        ("Return", 10, True),
    "downside_capture_3y":  ("Protection", 15, False),
    "max_drawdown_3y":      ("Protection", 10, True),     # negative: closer to 0 is better
    "capture_ratio_3y":     ("Protection", 10, True),
    "roll1y_hit_rate":      ("Consistency", 10, True),
    "ter_base":             ("Cost", 10, False),          # fee; hedging trades' taxes are already in the returns
}


# Debt funds have no free total-return index (SEBI's tier-1 debt benchmarks are CRISIL's), so each fund is
# measured against the median fund of its own category and plan type, day by day. What separates debt funds is
# steadiness, credit discipline and cost: a debt fund's job is to be boring.
DEBT_CASH_PROTOCOL = {
    "roll1y_excess_median": ("Return", 20, True),      # median rolling 1-year return over the category median
    "excess_cagr_3y":       ("Return", 10, True),
    "roll1y_hit_rate":      ("Consistency", 15, True),
    "vol_3y":               ("Consistency", 10, False),
    "worst_day_3y":         ("Credit", 10, True),        # worst single day: negative; closer to 0 is better
    "ter":                  ("Cost", 25, False),
    "aum_size":             ("Size", 10, True),          # capped: liquidity for redemptions, not size for its own sake
}
DEBT_DURATION_PROTOCOL = {
    "roll1y_excess_median": ("Return", 15, True),
    "excess_cagr_3y":       ("Return", 15, True),
    "roll1y_hit_rate":      ("Consistency", 15, True),
    "vol_3y":               ("Consistency", 10, False),
    "max_drawdown_3y":      ("Credit", 10, True),
    "worst_day_3y":         ("Credit", 15, True),
    "ter":                  ("Cost", 20, False),
}
DEBT_CREDIT_PROTOCOL = dict(DEBT_DURATION_PROTOCOL, max_drawdown_3y=("Credit", 15, True), worst_day_3y=("Credit", 20, True),
                            excess_cagr_3y=("Return", 10, True))


def protocol_for(category: str):
    if category in DEBT_CASH_LIKE:
        return "Debt protocol: cash-like", DEBT_CASH_PROTOCOL
    if category == "Credit Risk":
        return "Debt protocol: credit risk", DEBT_CREDIT_PROTOCOL
    if category in DEBT_CATEGORIES:
        return "Debt protocol: duration", DEBT_DURATION_PROTOCOL
    if category in HYBRID_COMPOSITE:
        return "Hybrid protocol", HYBRID_PROTOCOL
    if category == "Arbitrage":
        return "Arbitrage protocol", ARBITRAGE_PROTOCOL
    if category == "Index Fund":
        return "Index protocol", INDEX_PROTOCOL
    if category in EQUITY_CATEGORIES:
        return f"Equity v8: {V8_MODEL_NAME.get(category, 'core')} model", v8_protocol(category)
    raise KeyError(f"no rating rules for the category {category!r}")


CLOSET_INDEX_ACTIVE_SHARE = 50          # default threshold
CLOSET_INDEX_BY_CATEGORY = {"Large Cap": 30}   # large caps structurally hug the index (80% in top 100)


# ---------------------------------------------------------------------------
# Period-wise (horizon) rankings: every fund old enough for the window is ranked.
# 3Y+ is the recommended view; 6M/1Y mostly reflect recent momentum / luck.
# ---------------------------------------------------------------------------
HORIZON_LIST = ["1M", "3M", "YTD", "6M", "1Y", "3Y", "5Y"]
# Funds carrying these long-term red flags get tier "Avoid" and are NOT given period ranks either,
# so a short-term bounce can't push a chronic underperformer to the top of a 6M/1Y table.
HARD_FLAGS = ("chronic_underperformer", "risk_without_reward")
RECOMMENDED_HORIZON = "3Y"


def horizon_protocol(h: str, category: str) -> dict:
    """Period views (v2). Short windows: risk statistics on <= 26 weekly points are noisy, so excess return
    dominates; Sortino dropped everywhere (0.98 rank-correlated with excess return within a peer group)."""
    if category == "Index Fund":
        return {f"excess_{h}": ("Tracking", 45, True), f"te_{h}": ("Tracking", 35, False), "ter": ("Cost", 20, False)}
    if category == "Arbitrage":
        return {f"excess_{h}": ("Return", 60, True), f"hit_{h}": ("Consistency", 15, True), "ter_base": ("Cost", 25, False)}
    if category in DEBT_CATEGORIES:
        return {f"excess_{h}": ("Return", 55, True), f"hit_{h}": ("Consistency", 20, True), "ter": ("Cost", 25, False)}
    # equity and hybrid (Nov 2026, owner's approval): no cost input. Every return here is taken from the NAV, which is
    # already net of the fund's expenses, so the expense ratio would count the same cost twice; its 10 went to return
    # over the benchmark. Index, arbitrage and debt period views keep cost (see docs/thesis_cost_in_ratings.md).
    # 1M has ~4 weekly points: no downside capture or hit rate is possible, so return and the worst fall carry it
    w = {"1M": (80, 0, 0, 20, 0), "3M": (60, 0, 10, 10, 20), "YTD": (60, 0, 10, 10, 20), "6M": (60, 0, 10, 10, 20), "1Y": (50, 10, 10, 10, 20), "3Y": (35, 15, 15, 10, 25), "5Y": (35, 15, 15, 10, 25)}[h]
    p = {f"excess_{h}": ("Return", w[0], True), f"ir_{h}": ("Return", w[1], True),
         f"dcap_{h}": ("Risk", w[2], False), f"mdd_{h}": ("Risk", w[3], True),
         f"hit_{h}": ("Consistency", w[4], True)}
    return {k: v for k, v in p.items() if v[1] > 0}
