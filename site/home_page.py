"""The home page (Jan 2027, fourth design): "Nothing you hold changes without a reason."

One promise, then the thing a family receives: a written review of everything it holds, in which ten of eleven
investments are left alone. After it the same review carried forward: its steps on a calendar, its tax worked out
three ways, the five reasons that may change a portfolio, where the money is held, what the firm measured this month,
and the firm's particulars with one action.

Where every figure comes from (nothing is typed in):
- fund plans, fund houses, the data date, portfolios read: site/data/funds.json and site/data/meta.json;
- the revision dates and the counts of funds that moved: outputs/latest/revision_report.md;
- the size of each group in the sample review: rated Regular plans per peer group in funds.json;
- the tax example: the rates in rebalance/config.py (the rebalance tool's), checked against the copy.
A figure whose source is missing or stale drops its line; the page never prints a blank, 'nan' or an old number.

The family in the review is made up and the page says so; its funds are unnamed ("Flexi Cap Fund 1").

The page has its own one-line header (logo, four links, light or dark, Client login, the one action): nothing under
the logo. The site's shared header and footer stay in the document for the app's other views (#ratings, #compare) and
show only there (site/home/home.css, html.hx-off).

Voice: the firm's ("we"). No person is named and no profession is mentioned; never the words signed, signature or seal.
"""
import json
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from rebalance.config import TAX, TAX_CHECKED  # noqa: E402  (one source for capital-gains rates: the rebalance tool's)

RATED = ("A+", "A", "B", "C")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
NUMW = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
REVISION_DAYS = (11, 16)        # ratings are revised on the 11th and, for late portfolios, the 16th (AGENTS.md)
FONT_VER = "v1"                 # site/fonts/<name>.v1.woff2: /fonts/ is cached for a year, so a re-cut font gets a new name
WA_TEXT = "Hello Aeterna, we would like a written review of what our family holds."
AMFI_REGISTER = "https://www.amfiindia.com/locate-distributor"

# ------------------------------------------------------------------ the sample family (made up; arithmetic checked in sample())
SAMPLE_PREPARED = date(2026, 12, 25)
SAMPLE_YEAR = 2027
MONTHLY = 50_000
# name, value, rating, rank wanted, peer group, mark, note under the name, text beside the mark, shown on a phone before "Show all"
MF = [
    ("Flexi Cap Fund 1", 3_840_000, "A+", 3, "Flexi Cap", "Add", "", "Your {monthly} a month goes here from January.", True),
    ("Large Cap Fund 1", 2_410_000, "A", 6, "Large Cap", "Keep", "", "", False),
    ("Large Cap Fund 2", 600_000, "C", 24, "Large Cap", "Review", "In the bottom 30% of its group",
     "Redeem in two parts, March and April {year}, so that no tax falls due.", True),
    ("Mid Cap Fund 1", 2_160_000, "A", 5, "Mid Cap", "Keep", "", "", False),
    ("Mid Cap Fund 2", 1_120_000, "B", 13, "Mid Cap", "Keep", "", "A fund rated B is held. It gets no new money.", False),
    ("Small Cap Fund 1", 1_490_000, "B", 11, "Small Cap", "Keep", "", "", False),
    ("Corporate Bond Fund 1", 1_800_000, "A", 4, "Corporate Bond", "Keep", "", "", False),
]
OTHER = [  # group, what it is, the not-rated wording, rows
    ("Bonds", "Loans to a company or a government body. They pay interest and return the money on a fixed date.",
     "We do not rate bonds", [("Government company bond 1", 2_000_000), ("Company bond 1", 1_500_000)]),
    ("PMS", "A portfolio management service: a manager runs a portfolio of shares held in your own name.",
     "Not rated in this review", [("Multi cap strategy 1", 6_200_000)]),
    ("AIF", "An alternative investment fund: a pooled fund for larger sums, usually locked in for several years.",
     "We do not rate AIFs", [("Private equity fund 1", 6_400_000)]),
]
# The tax example: Rs 6 lakh out of the fund under review (Large Cap Fund 2), in tax year 2026-27.
REDEEM, GAIN_LT, GAIN_ST = 600_000, 140_000, 70_000
NEW_UNITS_BOUGHT = date(2026, 3, 12)
TAX_YEAR_END = date(2027, 3, 31)


# ------------------------------------------------------------------ formatting
def inr(v):
    """Rs with Indian digit grouping, no decimals: ₹1,40,000"""
    s = str(int(round(v)))
    if len(s) > 3:
        s = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:]
    return "₹" + s


def crore(v):
    """₹2.95 crore"""
    return f"₹{v / 1e7:.2f}".rstrip("0").rstrip(".") + " crore"


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def long_date(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def pct(x):
    return f"{x * 100:g}%"


def _date(s):
    try:
        return date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def _int(v):
    return int(v) if isinstance(v, (int, float)) and v == v and v > 0 else None


# ------------------------------------------------------------------ figures read at build time
def peer_sizes(funds):
    """rated Regular plans in each peer group: the 'of N' in the sample review's ranks"""
    out = {}
    for f in funds:
        if f.get("plan_type") == "Regular" and f.get("tier") in RATED and f.get("peer_group"):
            out[f["peer_group"]] = out.get(f["peer_group"], 0) + 1
    return out


def revision(text):
    """(date, rated, up, down) from outputs/latest/revision_report.md; each None if the report does not say"""
    d = n = up = down = None
    m = re.search(r"^# Ratings revision, (\d{1,2} [A-Z][a-z]+ \d{4})", text or "", re.M)
    if m:
        try:
            d = datetime.strptime(m.group(1), "%d %B %Y").date()
        except ValueError:
            d = None
    m = re.search(r"(\d+) rated funds; (\d+) moved up a rating, (\d+) moved down", text or "")
    if m:
        n, up, down = (int(x) for x in m.groups())
    return d, n, up, down


def earlier_revision(rev_d, repo=ROOT):
    """The month's first revision (the 11th) when the report is from the second (the 16th or later). If the repository's
    history reaches back that far and holds no 'Monthly ratings <date>' commit, the run did not happen: None."""
    if rev_d is None or rev_d.day < REVISION_DAYS[1]:
        return None
    first = date(rev_d.year, rev_d.month, REVISION_DAYS[0])
    try:
        log = subprocess.run(["git", "-C", str(repo), "log", "--format=%s", f"--since={first - timedelta(days=3)}"],
                             capture_output=True, text=True, timeout=20)
        shallow = subprocess.run(["git", "-C", str(repo), "rev-parse", "--is-shallow-repository"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return first
    if log.returncode != 0 or shallow.returncode != 0 or shallow.stdout.strip() != "false":
        return first                                # no history to ask (the deploy's checkout is shallow): the schedule stands
    return first if f"Monthly ratings {first.isoformat()}" in log.stdout else None


def next_revision(d):
    """the next 11th or 16th after a date"""
    while True:
        d += timedelta(days=1)
        if d.day in REVISION_DAYS:
            return d


def figures(funds, meta, rev_text, repo=ROOT):
    """Everything the page reads from the data. A value that cannot be read is None, and its line is left out."""
    meta = meta or {}
    as_of = _date(meta.get("as_of"))
    n_plans = len(funds) or None
    if n_plans and _int(meta.get("n_funds")) and meta["n_funds"] != n_plans:
        print(f"WARNING home page: funds.json has {n_plans} plans, meta.json says {meta['n_funds']}")
    n_amc = len({f.get("amc") for f in funds if f.get("amc")}) or None
    n_port = _int((meta.get("holdings_coverage") or {}).get("with_holdings"))
    hm = re.fullmatch(r"(\d{4})-(\d{2})", str(meta.get("holdings_month") or ""))
    port_month = (int(hm.group(1)), int(hm.group(2))) if hm and 1 <= int(hm.group(2)) <= 12 else None
    rev_d, rev_n, rev_up, rev_down = revision(rev_text)
    if rev_d and not (as_of and 0 <= (as_of - rev_d).days <= 31):
        rev_d = None                                   # an old report, or one that cannot be set against the data date: say nothing of it
    if rev_d is None:
        rev_n = rev_up = rev_down = None
    # the portfolios a revision reads are the month before it; any other month in meta.json is not this revision's
    port_ok = bool(rev_d and port_month and (rev_d.year * 12 + rev_d.month) - (port_month[0] * 12 + port_month[1]) == 1)
    return {"as_of": as_of, "n_plans": n_plans, "n_amc": n_amc,
            "n_port": n_port if port_ok else None, "port_month": MONTHS[port_month[1] - 1] if port_ok else None,
            "rev_date": rev_d, "rev_n": rev_n, "rev_up": rev_up, "rev_down": rev_down,
            "first_rev": earlier_revision(rev_d, repo), "next_rev": next_revision(as_of) if as_of else None,
            "peers": peer_sizes(funds)}


# ------------------------------------------------------------------ the sample and its tax
def band(tier, n):
    """the ranks a rating allows in a group of n (the tier rules: A+ top 10%, A top 30%, C bottom 30%, B between)"""
    ok = [r for r in range(1, n + 1) if
          (tier == "A+" and r / n <= .10) or (tier == "A" and .10 < r / n <= .30) or (tier == "B" and .30 < r / n < .70) or (tier == "C" and r / n >= .70)]
    return ok


def sample_rank(tier, want, n):
    """The sample fund's rank in a real group of n: the rank written above when the rating allows it there, else the
    nearest rank that does. None if the group is missing or too small to hold that rating (the page then shows the
    rating alone)."""
    if not n:
        return None
    ok = band(tier, n)
    return min(ok, key=lambda r: abs(r - want)) if ok else None


def sample(peers):
    """The made-up family's holdings with their totals; the copy's figures are checked here."""
    mf_total = sum(x[1] for x in MF)
    total = mf_total + sum(v for g in OTHER for _, v in g[3])
    n_hold = len(MF) + sum(len(g[3]) for g in OTHER)
    reviews = [x for x in MF if x[5] == "Review"]
    adds = [x for x in MF if x[5] == "Add"]
    assert (total, mf_total, n_hold) == (29_520_000, 13_420_000, 11), (total, mf_total, n_hold)
    assert len(reviews) == 1 and reviews[0][2] == "C" and reviews[0][1] == REDEEM        # "Ten stay as they are. One fund is rated C"
    assert len(adds) == 1 and adds[0][2] == "A+"                                         # "goes to one fund rated A+"
    assert all((m == "Add") == (t == "A+") and (m == "Review") == (t == "C") for _, _, t, _, _, m, *_ in MF)
    rows = [{"name": name, "value": v, "tier": tier, "group": pg, "mark": mark, "note": note,
             "do": do.format(monthly=inr(MONTHLY), year=SAMPLE_YEAR), "shown": shown,
             "rank": sample_rank(tier, want, peers.get(pg)), "of": peers.get(pg)} for name, v, tier, want, pg, mark, note, do, shown in MF]
    return {"rows": rows, "mf_total": mf_total, "total": total, "n": n_hold, "review": reviews[0][0], "add": adds[0][0],
            "keep_into": next(x[0] for x in MF if x[4] == reviews[0][4] and x[5] == "Keep")}


def tax_example():
    """Three ways to take the money out, from the rebalance tool's rates; the copy's figures are checked here."""
    t = TAX["equity"]
    allow, st, lt = t["ltcg_exempt"], t["stcg"], t["ltcg"]
    gain = GAIN_LT + GAIN_ST
    a_st, a_lt = round(GAIN_ST * st), round(max(0, GAIN_LT - allow) * lt)
    a = a_st + a_lt
    b = round(max(0, gain - allow) * lt)
    c_now = min(allow, gain)
    c_next = gain - c_now
    c = round(max(0, c_now - allow) * lt) + round(max(0, c_next - allow) * lt)
    lt_from = NEW_UNITS_BOUGHT + timedelta(days=t["lt_days"] + 1)
    # the figures the copy rests on (owner-checked, Dec 2026); a rate change must update the copy as well
    assert (a_st, a_lt, a, b, c) == (14_000, 1_875, 15_875, 10_625, 0), (a_st, a_lt, a, b, c)
    assert lt_from == date(2027, 3, 13) and lt_from <= TAX_YEAR_END, lt_from
    assert c_next <= allow, "the second part no longer fits inside the next year's tax-free amount"
    if date.today() > TAX_YEAR_END:
        print("WARNING home page: the sample review and its tax example are for tax year 2026-27; update site/home_page.py")
    return {"allow": allow, "st": st, "lt": lt, "gain": gain, "a_st": a_st, "a_lt": a_lt, "a": a, "b": b, "c": c, "lt_from": lt_from,
            "c_now": c_now, "c_next": c_next, "saving": a - c, "over_a": GAIN_LT - allow, "over_b": gain - allow,
            "cess": TAX["cess"], "checked": TAX_CHECKED}


def strip_pos(d):
    """where a date falls on the tax strip (five months, December to April), in % of its width"""
    first = date(TAX_YEAR_END.year - 1, 12, 1)
    k = (d.year - first.year) * 12 + d.month - first.month
    days = (date(d.year + d.month // 12, d.month % 12 + 1, 1) - date(d.year, d.month, 1)).days
    return round((k + (d.day - 1) / days) * 20, 1)


# ------------------------------------------------------------------ markup
LOGO = ('<svg viewBox="0 0 233 226" aria-hidden="true"><path d="M0 0H137V43H43V137H0Z" fill="var(--logo-a)"/>'
        '<path d="M185 0H233V137H145V226H0V185H90V88H185Z" fill="var(--logo-b)"/></svg>')
NAV = (("/mutual-funds/", "Fund records"), ("/income-tax/", "Tax"), ("/learn/", "Guides"), ("/about/", "About"))   # real, indexable pages (tools/link_audit.py)
FOOT_NAV = NAV[:3] + (("/method/", "How we rate funds"), ("/ratings-update/", "This month’s revisions"), ("/about/", "About"),
                      ("/disclosures/", "Disclosures"), ("/grievances/", "Grievances"), ("/privacy/", "Privacy"))
MARK = {"Add": '<b class="hx-mk hx-add">Add</b>', "Keep": '<span class="hx-mk">Keep</span>', "Review": '<b class="hx-mk hx-rev">Review</b>',
        "Held": '<span class="hx-mk">Held</span>'}
RATING_LINE = "A rating is a track record, not a forecast."


def holdings_rows(s):
    rows = [f'<tr class="hx-grp"><th scope="row">Mutual funds</th><td class="hx-v hx-num">{inr(s["mf_total"])}</td>'
            f'<td class="hx-gl" colspan="2">{NUMW[len(s["rows"])].capitalize()} funds, each rated against the others of its kind.</td></tr>']
    for r in s["rows"]:
        sub = f'<span class="hx-sub">{r["note"]}</span>' if r["note"] else ""
        rank = f' {ordinal(r["rank"])} of {r["of"]}' if r["rank"] else ""
        rows.append(f'<tr class="{"hx-chg" if r["shown"] else "hx-k"}"><th scope="row">{r["name"]}{sub}</th><td class="hx-v hx-num">{inr(r["value"])}</td>'
                    f'<td class="hx-rt hx-num"><b>{r["tier"]}</b>{rank}</td>'
                    f'<td class="hx-do">{MARK[r["mark"]]}{" " + r["do"] if r["do"] else ""}</td></tr>')
    for gname, gloss, nr, items in OTHER:
        rows.append(f'<tr class="hx-grp"><th scope="row">{gname}</th><td class="hx-v hx-num">{inr(sum(v for _, v in items))}</td>'
                    f'<td class="hx-gl" colspan="2">{gloss}</td></tr>')
        for name, v in items:
            rows.append(f'<tr class="hx-k"><th scope="row">{name}</th><td class="hx-v hx-num">{inr(v)}</td>'
                        f'<td class="hx-rt hx-none">{nr}</td><td class="hx-do">{MARK["Held"]}</td></tr>')
    return "\n".join(rows), sum(1 for r in rows if 'class="hx-k"' in r)


def year_row(title, text, marks, cls=""):
    ms = "".join(f'<i class="hx-m hx-{c}" style="grid-column:{a}/{b}"></i>' for a, b, c in marks)
    return (f'<div class="hx-yr-row{" " + cls if cls else ""}" role="listitem"><p class="hx-yr-what"><b>{title}</b> {text}</p>'
            f'<div class="hx-yr-track" aria-hidden="true">{ms}</div></div>')


def work_log(fg):
    """'What we measured this month': dated entries, newest first. An entry whose figures are missing is left out."""
    items = []
    if fg["as_of"] and fg["n_plans"] and fg["n_amc"]:
        items.append((fg["as_of"], f"Prices and returns for {fg['n_plans']:,} fund plans from {fg['n_amc']} fund houses, as on every working day."))
    if fg["rev_date"]:
        moved = (f"Of {fg['rev_n']} rated funds that invest in shares, {fg['rev_up']} moved up a rating and {fg['rev_down']} moved down, each with its reason."
                 if fg["rev_n"] and fg["rev_up"] is not None and fg["rev_down"] is not None else "")
        if fg["first_rev"]:
            late = f": {fg['n_port']} read for {fg['port_month']}" if fg["n_port"] and fg["port_month"] else ""
            items.append((fg["rev_date"], f"Ratings revised again, for portfolios that arrived late{late}. {moved}".strip()))
            month = f" their {fg['port_month']} portfolios" if fg["port_month"] else " their monthly portfolios"
            items.append((fg["first_rev"], f"Ratings revised, after fund houses published{month}."))
        else:
            read = (f" their {fg['port_month']} portfolios: {fg['n_port']} read" if fg["n_port"] and fg["port_month"] else " their monthly portfolios")
            items.append((fg["rev_date"], f"Ratings revised, after fund houses published{read}. {moved}".strip()))
    items.sort(key=lambda x: x[0], reverse=True)
    return "\n".join(f"   <li><b>{long_date(d)}</b><span>{t}</span></li>" for d, t in items)


def faq():
    """The one question the page prints with its answer (also the page's FAQ structured data)."""
    return [("Do we have to move our investments to you?",
             "No. The review is yours to keep. If you ask us to look after the investments, they stay in your name, and nothing changes unless you say so.")]


def render(B, funds, meta=None, revision_md="", repo=ROOT):
    """The page's parts: 'top' (skip link and header, before the site's own header), 'view' (the app's data-view="home"),
    'bottom' (footer and the phone bar, after the site's footer), 'faq_ld' and 'figures' (printed by the build)."""
    e, O = B.e, B.ORG
    fg = figures(funds, meta, revision_md, repo)
    s, tx = sample(fg["peers"]), tax_example()
    wa, login = e(B.wa_link(WA_TEXT)), e(B.CLIENT_LOGIN)
    phone = O["phone"].replace("-", " ")
    hold, n_folded = holdings_rows(s)
    nav = "".join(f'<a href="{u}">{t}</a>' for u, t in NAV)
    mon = "JFMAMJJASOND"
    months_head = "".join(f'<span><b>{MONTHS[i][:3]}</b><i>{mon[i]}</i></span>' for i in range(12))
    Y, lt_from = SAMPLE_YEAR, tx["lt_from"]
    assert lt_from.year == Y and lt_from.month == 3 and TAX_YEAR_END.year == Y
    part1 = f"{lt_from.day} to {TAX_YEAR_END.day} March"
    review, add, into = s["review"], s["add"], s["keep_into"]
    b_fund = next(r["name"] for r in s["rows"] if r["tier"] == "B")
    # the year's track has 24 half-month columns: January = 1-2, the second half of March = 6, April = 7-8
    year = "\n".join([
        year_row(f"Your {inr(MONTHLY)} a month", f"goes to {add}, rated A+, from January.", [(1, 25, "bar")]),
        year_row(f"{review}, rated C,", f"is redeemed in two parts: {part1}, then April. Tax {inr(tx['c'])}.", [(6, 7, "pt"), (7, 9, "pt")]),
        year_row(f"{b_fund}, rated B,", "is held all year. Nothing is redeemed, and it gets no new money.", [(1, 25, "held")], "hx-quiet"),
        year_row("The written review", "is prepared again in June and in December.", [(11, 13, "pt"), (23, 25, "pt")]),
    ])
    p_today, p_lt = strip_pos(SAMPLE_PREPARED), strip_pos(lt_from)      # the 31 March line is at 80% of the strip
    p_apr = strip_pos(date(Y, 4, 15)) - 0.3
    log = work_log(fg)
    nxt = f" The next revision is on {long_date(fg['next_rev'])}." if fg["next_rev"] else ""
    work = (f"""<section class="hx-work" aria-labelledby="hx-work-h">
 <div class="hx-wrap">
  <h2 id="hx-work-h">What we measured this month.</h2>
  <ol class="hx-log">
{log}
  </ol>
  <p class="hx-work-foot">{RATING_LINE}{nxt} <a href="/ratings-update/">What changed this month</a> <a href="/method/">How we rate funds</a></p>
 </div>
</section>
""" if log else "")
    qa = faq()
    top = f"""<div class="hx hx-top">
<a class="hx-skip" href="#hx-main">Skip to the page</a>
<header class="hx-head">
 <div class="hx-wrap">
  <a class="hx-brand" href="/" aria-label="Aeterna Wealth, home">{LOGO}<span>Aeterna Wealth</span></a>
  <nav class="hx-nav" aria-label="Main">{nav}</nav>
  <button class="hx-theme" type="button" data-hx-theme aria-label="Switch between light and dark"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M12 3.5a8.5 8.5 0 0 1 0 17Z" fill="currentColor"/></svg></button>
  <a class="hx-btn hx-line hx-login" href="{login}">Client login</a>
  <a class="hx-ask" href="{wa}">Ask for a review</a>
  <details class="hx-menu">
   <summary>Menu</summary>
   <div class="hx-menu-sheet">{nav}<a href="{wa}">Ask for a review</a><button type="button" data-hx-theme>Light or dark</button></div>
  </details>
 </div>
</header>
</div>"""
    view = f"""<div data-view="home" class="hx" id="hx-main" tabindex="-1">

<section class="hx-hero" aria-labelledby="hx-h1">
 <div class="hx-wrap">
  <h1 id="hx-h1">Nothing you hold changes <br>without a reason.</h1>
  <div class="hx-hero-foot">
   <p class="hx-say">We look after everything a family has invested, by rules we write down.</p>
   <div class="hx-act">
    <a class="hx-btn hx-fill" href="{wa}" data-hx-cta>Ask for a review</a>
    <p class="hx-note">No charge. The button opens WhatsApp.</p>
   </div>
  </div>
 </div>
</section>

<section class="hx-doc" id="review" aria-labelledby="hx-doc-h">
 <div class="hx-wrap">
  <article class="hx-sheet">
   <header class="hx-doc-head">
    <h2 id="hx-doc-h">Review of a family’s investments</h2>
    <p>Prepared {long_date(SAMPLE_PREPARED)}. This is a sample: the family is made up and the funds are unnamed. A real review names each one.</p>
   </header>
   <p class="hx-doc-short">You hold {crore(s['total'])} in {NUMW[s['n']]} investments. {NUMW[s['n'] - 1].capitalize()} stay as they are. One fund is rated C, and redeeming it in two parts means no tax falls due. Your monthly investment goes to one fund rated A+.</p>

   <h3 class="hx-doc-h">What you hold, and how each fund is marked</h3>
   <p class="hx-doc-key" data-measure>We rate mutual funds A+, A, B or C by where each fund’s record stands among funds of its kind. {RATING_LINE} Bonds, PMS and AIFs are set out here so that everything is in one place; this review does not rate them.</p>
   <table class="hx-hold" id="hx-hold">
    <thead><tr><th scope="col">Holding</th><th scope="col" class="hx-v">Value today</th><th scope="col">Our rating, and rank among its kind</th><th scope="col">Marked</th></tr></thead>
    <tbody>
{hold}
    </tbody>
    <tfoot><tr><th scope="row">Everything</th><td class="hx-v hx-num">{inr(s['total'])}</td><td></td><td></td></tr></tfoot>
   </table>
   <p class="hx-fold"><span>{NUMW[n_folded].capitalize()} more are kept or held as they are.</span> <button type="button" data-hx-fold aria-controls="hx-hold" aria-expanded="false">Show all {NUMW[s['n']]}</button></p>

   <h3 class="hx-doc-h">What to do, in order</h3>
   <ol class="hx-order">
    <li><b class="hx-when">January {Y}</b><span>Your {inr(MONTHLY)} a month goes to {add}.</span><span class="hx-cost hx-num">Tax {inr(0)}</span></li>
    <li><b class="hx-when">{part1} {Y}</b><span>Redeem the part of {review} that carries {inr(tx['c_now'])} of gain.</span><span class="hx-cost hx-num">Tax {inr(tx['c'])}</span></li>
    <li><b class="hx-when">April {Y}</b><span>Redeem the rest, and put both amounts into {into}.</span><span class="hx-cost hx-num">Tax {inr(tx['c'])}</span></li>
    <li><b class="hx-when">June {Y}</b><span>We prepare the review again.</span><span class="hx-cost"></span></li>
   </ol>
  </article>
 </div>
</section>

<section class="hx-year" aria-labelledby="hx-yr-h">
 <div class="hx-wrap">
  <h2 id="hx-yr-h">The same family’s {Y}, month by month.</h2>
  <div class="hx-yr">
   <div class="hx-yr-head" aria-hidden="true"><div class="hx-yr-months">{months_head}<em class="hx-flag">{TAX_YEAR_END.day} March <small>the tax year ends</small></em></div></div>
   <div class="hx-yr-rows" role="list">
{year}
   </div>
  </div>
  <div class="hx-slip">
   <p class="hx-big">When a fund’s rating slips, your money does not move that month.</p>
   <p>A fund that falls to B is held. A fund that falls to C is reviewed, and its tax and exit charge (a fee some funds take on money withdrawn within a year) are worked out before anything is redeemed.</p>
  </div>
 </div>
</section>

<section class="hx-tax" aria-labelledby="hx-tax-h" data-hx-reveal>
 <div class="hx-wrap">
  <div class="hx-tax-top">
   <h2 id="hx-tax-h">Same fund, same money, {inr(tx['saving'])} less tax.</h2>
   <p>The family wants {inr(REDEEM)} out of {review}. Of its {inr(tx['gain'])} of gain, {inr(GAIN_ST)} is on the part purchased on {long_date(NEW_UNITS_BOUGHT)}.</p>
  </div>
  <div class="hx-ways">
   <div class="hx-ways-head" aria-hidden="true"><div class="hx-strip-months"><span>Dec</span><span>Jan</span><span>Feb</span><span>Mar</span><span>Apr</span><em class="hx-flag">{TAX_YEAR_END.day} March</em></div></div>
   <div class="hx-way">
    <div class="hx-way-say"><h3>All of it today</h3><p>{inr(GAIN_ST)} of the gain is under a year old and taxed at {pct(tx['st'])}. Of the rest, {inr(tx['over_a'])} is above the yearly tax-free {inr(tx['allow'])} and taxed at {pct(tx['lt'])}.</p></div>
    <div class="hx-strip" aria-hidden="true"><i class="hx-dot" style="left:{p_today}%"></i></div>
    <p class="hx-amt hx-num">{inr(tx['a'])}</p>
   </div>
   <div class="hx-way">
    <div class="hx-way-say"><h3>All of it on {long_date(lt_from)}</h3><p>By then every part is over a year old. {inr(tx['over_b'])} is above the tax-free amount and taxed at {pct(tx['lt'])}.</p></div>
    <div class="hx-strip" aria-hidden="true"><i class="hx-dot" style="left:{p_lt}%"></i></div>
    <p class="hx-amt hx-num">{inr(tx['b'])}</p>
   </div>
   <div class="hx-way hx-zero">
    <div class="hx-way-say"><h3>In two parts, either side of {TAX_YEAR_END.day} March</h3><p>{inr(tx['c_now'])} of gain before the tax year ends and {inr(tx['c_next'])} after it. Each fits inside its own year’s tax-free amount.</p></div>
    <div class="hx-strip" aria-hidden="true"><i class="hx-seg" style="left:{p_lt}%;width:{round(80 - 1.1 - p_lt, 1):g}%"></i><i class="hx-dot" style="left:{p_apr:g}%"></i></div>
    <p class="hx-amt hx-num">{inr(tx['c'])}</p>
   </div>
  </div>
  <p class="hx-fine" data-measure>Assumes no other gains from funds that invest in shares in either year. Before cess, a {pct(tx['cess'])} charge added to income tax. Redeeming today would usually also carry the fund’s exit charge on the newer part. Rates as last checked on {long_date(tx['checked'])}.</p>
 </div>
</section>

<section class="hx-rules" aria-labelledby="hx-rules-h">
 <div class="hx-wrap">
  <div class="hx-rules-l">
   <h2 id="hx-rules-h">Five reasons can change what you hold.</h2>
   <p>New money goes to funds rated A or A+.</p>
  </div>
  <div class="hx-rules-r">
   <ol>
    <li>One part of your money has outgrown its share.</li>
    <li>The date you need the money is nearer.</li>
    <li>Two funds are doing the same job.</li>
    <li>The reason we held a fund no longer holds.</li>
    <li>A tax-free gain is there to be taken this year.</li>
   </ol>
   <p class="hx-not"><span>Not on the list</span> <s>The fund did badly last year.</s></p>
  </div>
 </div>
</section>

<section class="hx-safe" aria-labelledby="hx-safe-h">
 <div class="hx-wrap">
  <h2 id="hx-safe-h">Your money is never with us.</h2>
  <div class="hx-safe-two">
   <p>Every investment is held in your own name by the fund house or manager that runs it, and we act only on your instruction. If we closed tomorrow, it would all be exactly where it is.</p>
   <p>Fund houses pay us a trail commission on Regular plans, the plans offered through distributors. It is included in each fund’s expense ratio, the yearly charge inside the fund, and you pay us no separate fee.</p>
  </div>
 </div>
</section>

{work}
<section class="hx-firm" aria-labelledby="hx-firm-h">
 <div class="hx-wrap">
  <div class="hx-qa">
   <h2 id="hx-firm-h">{e(qa[0][0])}</h2>
   <p class="hx-ans" data-measure>{e(qa[0][1])}</p>
   <div class="hx-act">
    <a class="hx-btn hx-fill" href="{wa}" data-hx-cta>Ask for a review</a>
    <p class="hx-note">The review carries no charge. Already with us? <a href="{login}">Client login</a></p>
   </div>
  </div>
  <div class="hx-firm-two">
   <div class="hx-firm-say">
    <p>One team does the work and answers you. It measures the funds, prepares your review and works out the tax, purchase by purchase.</p>
    <p>Mutual funds first. Bonds, PMS and AIFs when they fit, arranged through our platform partner; we tell you how we are paid before you invest.</p>
   </div>
   <address>
    <b>{e(O['name'])}</b><br>
    AMFI-registered Mutual Fund Distributor, <span class="hx-nw">{e(O['arn'])}</span>. <a href="{AMFI_REGISTER}">Check it on AMFI’s register</a><br>
    {e(O['street'])}, <span class="hx-nw">{e(O['city'])} {e(O['pin'])}</span><br>
    <a href="tel:{e(O['phone'].replace('-', ''))}">{e(phone)}</a>, phone and WhatsApp<br>
    <a href="mailto:{e(O['email'])}">{e(O['email'])}</a>
   </address>
  </div>
 </div>
</section>
</div>"""
    bottom = f"""<div class="hx hx-bottom">
<footer class="hx-foot">
 <div class="hx-wrap">
  <nav aria-label="More">{"".join(f'<a href="{u}">{t}</a>' for u, t in FOOT_NAV)}</nav>
  <p>{e(O['name'])} is an AMFI-registered Mutual Fund Distributor, {e(O['arn'])}, and earns commission from fund houses on Regular plans, included in the expense ratio. Mutual fund investments are subject to market risks; read all scheme related documents carefully. {RATING_LINE} The sample review is an illustration with made-up amounts.</p>
 </div>
</footer>
<div class="hx-askbar" data-hx-askbar hidden><a class="hx-btn hx-fill" href="{wa}">Ask for a review</a></div>
</div>"""
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}
    shown = {k: (v.isoformat() if isinstance(v, date) else v) for k, v in fg.items() if k != "peers"}
    shown["ranks"] = {r["name"]: f"{r['rank']} of {r['of']}" if r["rank"] else None for r in s["rows"]}
    shown["sample"] = {"total": s["total"], "mutual_funds": s["mf_total"], "holdings": s["n"]}
    shown["tax"] = {k: tx[k] for k in ("a", "b", "c")}
    return {"top": top, "view": view, "bottom": bottom, "faq_ld": faq_ld, "figures": shown}
