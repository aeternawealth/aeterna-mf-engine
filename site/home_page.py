"""The home page (Jan 2027, "We keep a family's investments in order"): a family's fourteen scattered papers become one
page, then three jobs, then a year. Then the reader's next questions in the order they come: is my money safe and who are
you, can I look up a fund I hold (the button opens the site's own search), and what if I am only starting out. Then what we
look after, the written review, one tax example, a month's calendar, and one question.

The copy is site/home/home.html, its styles home.css, its scroll story home.js. The bar and the footer are the site's
(site/shell.py). Night mode does not exist.

What is filled in at build time, so it cannot go stale:
- the ranks in the sample review: the rank has to be one its rating allows in the real group of that size (funds.json, pms.json);
- the number of PMS strategies read: pms.json;
- the tax example is checked against the rates in rebalance/config.py (the rebalance tool's) and shows when they were checked.

The family is made up and the page says so; its funds are numbered, never named. The firm speaks as "we"; no person is
named; never the words signed, signature or seal.
"""
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from rebalance.config import TAX, TAX_CHECKED  # noqa: E402  (one source for capital-gains rates)

HERE = Path(__file__).resolve().parent / "home"
RATED = ("A+", "A", "B", "C")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
WA_START = "Hello Aeterna, we would like to start investing."
WA_REVIEW = "Hello Aeterna, we would like a written review of what our family holds."
WA_PAGE = "Hello Aeterna, please make one page of everything I own. I will send you what I have."

# the sample review's rated rows: key, rating, the rank wanted, the group
SAMPLE = (("flexi", "A+", 3, "Flexi Cap"), ("mid", "A", 5, "Mid Cap"), ("small", "B", 11, "Small Cap"), ("large", "C", 24, "Large Cap"),
          ("corp", "A", 4, "Corporate Bond"), ("pms", "A", 21, "PMS"))
# the family's fourteen investments, by job (the story's three columns); the totals printed in home.html are checked against these
KEPT = {"Savings account": 3_400_000}
DATED = {"Fixed deposit": 600_000, "Government company bond 1": 500_000, "Corporate Bond Fund 1": 450_000}
YEARS = {"Equity PMS 1": 5_800_000, "Private credit AIF 1": 4_200_000, "Provident fund (PPF)": 940_000, "Flexi Cap Fund 1": 720_000,
         "Flexi Cap Fund 1, folio 2": 210_000, "Large Cap Fund 2": 600_000, "Mid Cap Fund 1": 540_000, "Small Cap Fund 1": 360_000,
         "Hybrid Fund 1": 250_000, "Tax Saver Fund 1": 180_000}
SAVINGS = (2_000_000, 800_000, 600_000)           # the savings account: the AIF in May, to invest, for emergencies (as in the sample review)
STARTER = (800_000, 1_400_000, 1_800_000)        # "Only starting out?": the three parts of Rs 40 lakh
GAIN_LT, GAIN_ST = 140_000, 70_000               # the gain in Large Cap Fund 2
NEW_UNITS_BOUGHT = date(2026, 3, 12)


def inr(v):
    """Rs with Indian digit grouping: ₹1,40,000"""
    s = str(int(round(v)))
    if len(s) > 3:
        s = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:]
    return "₹" + s


def grouped(n):
    return inr(n)[1:]


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def long_date(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def peer_sizes(funds, pms=None):
    """rated Regular plans in each peer group, and the larger PMS equity group: the 'of N' in the sample's ranks"""
    out = {}
    for f in funds:
        if f.get("plan_type") == "Regular" and f.get("tier") in RATED and f.get("peer_group"):
            out[f["peer_group"]] = out.get(f["peer_group"], 0) + 1
    g = {}                                       # as listed on /pms/: discretionary strategies that carry a rating
    for s in (pms or {}).get("strategies", []):
        if s.get("group") == "Equity" and s.get("service") == "D" and s.get("months") and s.get("rank") and s.get("tier") in RATED:
            g[s["peer_group"]] = g.get(s["peer_group"], 0) + 1
    if g:
        out["PMS"] = max(g.values())
    return out


def sample_rank(tier, want, n):
    """The sample fund's rank in a real group of n: the rank wanted when the rating allows it there, else the nearest that
    does (A+ top 10%, A top 30%, C bottom 30%, B between). None if the group is missing or too small to hold that rating."""
    ok = [r for r in range(1, (n or 0) + 1) if
          (tier == "A+" and r / n <= .10) or (tier == "A" and .10 < r / n <= .30) or (tier == "B" and .30 < r / n < .70) or (tier == "C" and r / n >= .70)]
    return min(ok, key=lambda r: abs(r - want)) if ok else None


def tax_example():
    """Three ways to take Large Cap Fund 2 out: all now, all once every unit is a year old, or in two tax years."""
    t = TAX["equity"]
    allow, st, lt, gain = t["ltcg_exempt"], t["stcg"], t["ltcg"], GAIN_LT + GAIN_ST
    return {"now": round(GAIN_ST * st + max(0, GAIN_LT - allow) * lt), "year_old": round(max(0, gain - allow) * lt),
            "two_parts": round(max(0, min(allow, gain) - allow) * lt + max(0, gain - min(allow, gain) - allow) * lt),
            "from": NEW_UNITS_BOUGHT + timedelta(days=t["lt_days"] + 1)}


def check(page):
    """The copy's own figures: totals add up and the tax follows current law. A rate change must change the copy too."""
    total = sum(sum(d.values()) for d in (KEPT, DATED, YEARS))
    for v in (total, *(sum(d.values()) for d in (KEPT, DATED, YEARS)), sum(STARTER), *STARTER):
        assert inr(v) in page, f"home page: {inr(v)} is not in the copy"
    assert sum(SAVINGS) == KEPT["Savings account"]
    for v in SAVINGS:
        assert f'<i style="flex:{v // 100_000}"></i>' in page and f"<b>{inr(v)}</b>" in page, f"home page: the savings split has no {inr(v)}"
    assert len(KEPT) + len(DATED) + len(YEARS) == 14 == len(re.findall(r'<li class="s ', page))
    for d in (KEPT, DATED, YEARS):
        for n, v in d.items():
            assert f"<b>{n}</b><em>{inr(v)}</em>" in page.replace("\u00a0", " "), f"home page: {n} is not {inr(v)}"
    tx = tax_example()
    assert (tx["now"], tx["year_old"], tx["two_parts"]) == (15_875, 10_625, 0), tx
    assert tx["from"] == date(2027, 3, 13), tx
    return total, tx


def render(wa_link, funds, pms=None):
    """{'main': the page between the bar and the footer, 'css', 'js', 'figures'}"""
    page = (HERE / "home.html").read_text(encoding="utf-8")
    total, tx = check(page)
    peers = peer_sizes(funds, pms)
    fill, ranks = {}, {}
    for key, tier, want, group in SAMPLE:
        r = sample_rank(tier, want, peers.get(group))
        ranks[key] = f"{ordinal(r)} of {peers[group]}" if r else None
        fill["rank_" + key] = f"<span>{ranks[key]}</span>" if r else ""      # no group to read: the rating stands alone
    n_pms = (pms or {}).get("n_all")
    page = page.replace("{{n_pms}} strategies", f"{grouped(n_pms)} strategies" if n_pms else "every strategy")
    chk = TAX_CHECKED if isinstance(TAX_CHECKED, date) else date.fromisoformat(str(TAX_CHECKED))
    fill.update(tax_checked=long_date(chk), wa_start=wa_link(WA_START).replace("&", "&amp;"), wa_review=wa_link(WA_REVIEW).replace("&", "&amp;"),
                wa_page=wa_link(WA_PAGE).replace("&", "&amp;"))
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m.group(1)], page)
    return {"main": page, "css": (HERE / "home.css").read_text(encoding="utf-8"), "js": (HERE / "home.js").read_text(encoding="utf-8"),
            "figures": {"total": total, "ranks": ranks, "n_pms": n_pms, "tax": {k: tx[k] for k in ("now", "year_old", "two_parts")}, "tax_checked": chk.isoformat()}}
