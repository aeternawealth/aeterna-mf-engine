"""Fund ratings: /mutual-funds/ (find a fund, the kinds, every fund on one chart, this month's changes), a page for each kind, and
a page for each fund (Regular plans). Nothing here decides a rating. It prints what the engine wrote, and works out place, falls
and years from the same prices. Words about a kind of fund: _fund_kinds.py. Reading the engine's files: _fund_data.py.

No page here tells the reader what to do with a fund: how it stands, why, what it has been like to hold, and what this page
cannot know. Fund pages, and kinds without a reading written by hand, are noindex until they are named in site/index_release.json.

Drawings: line graphs, plain bars and one scatter. Where a place or a mix can be said in a sentence, it is a sentence."""
import json
import re

import closings
import kit as K
import names

from datetime import date, timedelta

from . import _exit_load as LOAD
from . import _fund_data as D
from . import _fund_kinds as W

RATED = D.RATED
B = None
CLOSING = (
    ("/mutual-funds/", "Which of these do you hold?", "Two families with the same fund can need different things: the dates, the tax and the rest of the money decide. Send us the statement and we read all of it together.",
     "Ask us about your funds", "Hello Aeterna, we hold some mutual funds and would like them looked at together.", ("/invest/portfolio-review/", "What the review covers")),
)
WORK = ("/calculators/capital-gains-tax/", "What the tax would be", "Put in what you paid and what it is worth. It works out both sides of the date.")
METHOD = ("/method/", "How we rate, and the test", "The rules for each kind of fund, and every year of the test, the poor ones too.")
REVIEW = ("/invest/portfolio-review/", "All your funds, read together", "Dates, tax and overlap: what a page about one fund cannot see.")


# ================================================================ small words
def ok(*v):
    return all(isinstance(x, (int, float)) and x == x for x in v)


def e(t):
    return B.e(t)


def cap1(s):
    return s[0].upper() + s[1:] if s else s


def pc(v, d=1):
    s = f"{abs(v) * 100:.{d}f}"
    return ("−" if v < 0 and float(s) else "") + s + "%"


def pts(v, d=1):
    """0.034 -> '3.4 points'"""
    s = f"{abs(v) * 100:.{d}f}"
    return f"{s} point{'' if s == '1.0' else 's'}"


def sg(v, d=1):
    s = f"{abs(v) * 100:.{d}f}"
    return (("+" if v > 0 else "−") + s) if float(s) else s


def against(v, noun, year=" a year", d=1):
    return f"level with {noun}" if abs(v) < .5 * 10 ** (-2 - d) else f"{pts(v, d)}{year} {'ahead of' if v > 0 else 'behind'} {noun}"


def crore(v):
    """₹1,219 crore: the word in full, as everywhere else on these pages"""
    return B.cr(v).replace(" cr", " crore")


def med(v):
    v = sorted(x for x in v if ok(x))
    return (v[len(v) // 2] + v[(len(v) - 1) // 2]) / 2 if len(v) >= 5 else None


def lakh(v, d=1):
    return f"₹{v:.{d}f} lakh"


def kind_word(c):
    return W.WORD.get(c, c.replace("/", " and ").replace(" & ", " and ").lower())


def theme(g):
    t = g.split(": ", 1)[1]
    return {"Other Themes": "other theme", "ESG": "ESG", "Banking & Financials": "banking and finance", "Pharma & Healthcare": "pharma and healthcare", "Quant / Factor": "rule-based (quant)"}.get(t, t.lower())


def group_word(f):
    g = f.get("peer_group") or f["category"]
    return (theme(g) if g.startswith("Thematic") else kind_word(g)) + " funds"


def yard(f):
    """what it is measured against, inside a sentence"""
    if f["category"] == "Arbitrage":                  # its index has no monthly history here, so charts show the middle fund
        return "the Nifty 50 Arbitrage index"
    lab = f.get("bench_label")
    if lab and not lab.startswith("the median"):
        mix = re.findall(r"(\d+)% ([^+]+)", lab)
        return "a mix of " + " and ".join(f"{p}% in {'the ' if t.startswith('Nifty') else ''}{t.replace(' TRI', '').strip()}" for p, t in mix)
    return f"the {B.iname(f['benchmark'])}" if f.get("benchmark") and not lab else "the middle fund of its kind"


def yard_short(f):
    if f["category"] == "Arbitrage":
        return "its index"
    lab = f.get("bench_label")
    return "the middle fund" if (lab and lab.startswith("the median")) or not (lab or f.get("benchmark")) else "its yardstick" if lab else "its index"


def split_name(nm):
    """'Sundaram Services Fund (Formerly Known as X)' -> the name, and the old one"""
    m = re.match(r"\s*(.+?)\s*\(\s*(?:erstwhile|formerly(?:\s+known?\s+as)?)[\s:-]*(.+?)\)?\s*$", nm, re.I)
    return (m.group(1), m.group(2).strip()) if m else (nm, "")


def house(f):
    return re.sub(r" Mutual Fund$", "", f.get("amc") or "The fund house", flags=re.I)


def tier_mark(t):
    k = {"A+": "ap", "A": "a", "B": "b", "C": "c"}.get(t, "u")
    return f'<span class="g g-{k}">{t if t in RATED else "Not rated"}</span>'


def put(path, title, desc, body, crumbs, pr, index):
    """writes a page. index=False keeps it out of search results and out of the sitemap; its links are still followed."""
    if not index:
        B.NOINDEX_PATHS.add(path)
    B.write(path, B.page(title + " | Aeterna Wealth", desc, path, body, ld=(B.crumbs_ld([("Home", "/"), ("Fund ratings", "/mutual-funds/"), *crumbs]),)))
    URLS.append((path, "daily", pr))


def place_by(f, key, peers):
    """'3rd of 37' by a figure where more is better"""
    v = [x[key] for x in peers if ok(x.get(key))]
    if not ok(f.get(key)) or len(v) < 3:
        return ""
    return f"{B._ord(1 + sum(x > f[key] + 1e-9 for x in v))} of {len(v)}"


def standing(rank, n):
    """how a place reads, whatever the letter is"""
    r = rank / n
    return "" if n < 5 else "Among the leaders of its group" if r <= .2 else "Ahead of most of its group" if r <= .4 else "In the middle of its group" if r <= .65 else "Behind most of its group"


FLAG = {"chronic_underperformer": "It has trailed its yardstick in most three-year periods.", "risk_without_reward": "It fell more than its yardstick in bad months and was not paid for it.",
        "turnaround_unproven": "Its recent lead is not long enough yet to make up for a weak longer record.", "closet_indexer": "It holds close to what the index holds, without beating it.",
        "credit_event": "It had a sharp one-day fall, well below others of its kind, in the last five years.", "deep_drawdown": "Its worst fall was much deeper than its group’s."}


def raw_letter(f):
    """the letter the score and the place alone would give a hybrid or debt fund (engine/protocols.py, assign_tiers)"""
    p, z = 1 - (f["peer_rank"] - 1) / f["peer_count"], f["score"]
    return next(t for t, least, sc in D.C.TIER_CUTS if p >= least and z >= sc)


def held(f):
    """why the letter is lower than the score alone would give, in a sentence; or nothing"""
    fl = [x.strip() for x in str(f.get("flags") or "").split(",") if x.strip()]
    if "mandate_breach" in fl:
        return e(B.cap_note(f)).replace("SEBI&#x27;s", "SEBI’s")
    if D.family(f["category"]) == "equity" or not f.get("peer_count"):      # for equity funds these are notes; they do not move the letter
        return ""
    raw, t = raw_letter(f), f["tier"]
    if RATED.index(raw) >= RATED.index(t):
        return ""
    s = [FLAG[x] for x in fl if x in (D.C.HARD_FLAGS if t == "C" else FLAG)]
    if s:
        return f"The score alone would make it {raw}. It is held at {t} for this reason. " + " ".join(s)
    if t in ("A", "B") and raw in ("A+", "A"):
        return f"The score alone would make it {raw}. It is held at {t} because it has not been " + ("ahead of the typical liquid fund after tax." if f["category"] == "Arbitrage" else "ahead of its yardstick.")
    return ""


# ================================================================ one fund
class Ctx:
    """what a page needs to know about its group, worked out once"""


def ord_of(pl):
    p, joint, n = pl
    return f"{'joint ' if joint else ''}{B._ord(p)} of {n}"


WHEN = {"mom_1m": "the last month", "mom_3m": "the last three months", "mom_6m": "the last six months", "mom_12m": "the last twelve months"}


def turn(f, led, better):
    """The letter says one thing and the three-year record another: the reason, from the inputs themselves.
    better=True: the record is better than the letter."""
    t = f["tier"]
    if better and held(f):
        return held(f)
    if not led:
        return ""
    far = max if better else min
    if led["kind"] == "inputs":
        r = [x for x in led["rows"] if x[5] in WHEN]
        if r:
            w, mon = sum(x[4] for x in r), "twelve" if any(x[5] == "mom_12m" for x in r) else "three"
            p = far(r, key=lambda x: x[2][0] / x[2][2])
            q = p[2][0] / p[2][2]
            if (q > .5) if better else (q <= .4):
                return f"It is rated {t} all the same, because {w:.0f} of the score’s 100 points rest on the last {mon} months, not on three years. By its lead over {WHEN[p[5]]} it was {ord_of(p[2])}."
        p = (min if better else max)(led["rows"], key=lambda x: x[3] - x[4] / 2)
        return f"It is rated {t} all the same, because three years’ return is not what the score adds up. By {p[1]} it was {ord_of(p[2])}, and that carries {p[4]:.0f} of the 100 points."
    if led["kind"] == "views":
        p = far(led["rows"], key=lambda x: x[1][0] / x[1][2])
        return f"It is rated {t} all the same, because the score is the average of three separate placings. On one of them, {p[0][0].lower() + p[0][1:]}, it was {ord_of(p[1])}."
    p = min(led["rows"], key=lambda x: (x[2] - 50) * x[3] * (1 if better else -1))
    return f"It is rated {t} all the same, because return is only part of the score. For {p[1]} it scored {p[2]:.0f} of 100, and that part carries {p[3]:.0f} of the 100 points."


def next_check(day):
    """the next 16th of a month, the day the letters are looked at"""
    d = max(date.fromisoformat(day[:10]) + timedelta(days=1), date.fromisoformat(str(B.DATA_AS_OF)[:10]))
    d = d.replace(day=16) if d.day <= 16 else (d.replace(day=1) + timedelta(days=32)).replace(day=16)
    return B.dmy(str(d))


def holder(f, rk, n):
    """what the letter means to someone who holds the fund, and what to look at first. It never says what to do."""
    c, t = f["category"], f["tier"]
    st = standing(rk, n)
    head = f"{st} on what we measure." if st else f"Only {n} funds of its kind are rated, too few for a place to mean much."
    if t == "C":
        return f'{head} A C is not an instruction to redeem. Look first at when you purchased it, <a href="#before">{"the lock-in and the tax" if c == "ELSS" else "the tax and the exit load"}</a>.'
    if t == "B":
        return f'{head} A B is not an instruction either way. Look first at what this money is for, and when you will need it.'
    return f'{head} An {t} is not an instruction to add to it. Look first at what else you hold' + (": two funds of a kind often own the same shares." if B.asset_class(c) == "Equity" else ", and when you will need this money.")


def fund_opening(f, x):
    c, tier, rated, n = f["category"], f.get("tier"), f.get("tier") in RATED, len(x.peers)
    nm, old = split_name(f["_name"])
    gw, ys = e(group_word(f)), e(yard(f))
    sub = f"{cap1(e(kind_word(c)))} fund from {e(house(f))}"
    a = f.get("age_years")
    if ok(a):
        sub += ", under a year old" if a < 1 else f", {int(a)} year{'' if int(a) == 1 else 's'} old"
    if ok(f.get("aum_cr")):
        sub += f", {crore(f['aum_cr'])}"
    if old:
        sub += f". Formerly {e(old)}"
    top = f'<nav class="cr" aria-label="You are here"><a href="/mutual-funds/">Fund ratings</a><a href="/mutual-funds/{B.slug(c)}/">{cap1(e(kind_word(c)))} funds</a></nav><h1>{e(nm)}</h1><p class="fd-sub">{sub}.</p>'
    if not rated:
        need = 1 if c in D.C.DEBT_MIN_HISTORY_YEARS else 3
        words = "a year" if need == 1 else "three years"
        if "stale" in str(f.get("gate") or ""):
            why = "Its price has stopped updating, so the scheme may have merged or closed. We do not rate it."
        elif ok(a) and a < need:
            m = max(1, int(a * 12))
            why = f"No letter yet. It is {f'{m} month' + ('' if m == 1 else 's') if a < 2 else 'two years'} old, and we wait for {words} of record before we rate a fund of this kind."
        elif ok(a) and a < need + .2:
            why = f"No letter yet. It had not completed {words} of record when we last checked the letters, on {B.dmy(x.day)}. It joins at the next monthly check."
        else:
            why = f"No letter yet. We do not hold {words} of unbroken record for it."
        stale = "stale" in str(f.get("gate") or "")
        rows = f"<div><dt>Why not</dt><dd>{why}</dd></div>"
        if ok(f.get("ret_1Y")):
            rows += f"<div><dt>So far</dt><dd>{pc(f['ret_1Y'])} over the last year" + (f", {against(f['excess_1Y'], ys, '')}" if ok(f.get("excess_1Y")) else "") + ". One year says little about a fund.</dd></div>"
        if not stale:
            rows += '<div><dt>If you hold it</dt><dd>No letter is not a mark against it. Look first at what this money is for, and when you will need it.</dd></div>'
        dates = "" if stale else f'<p class="fd-dt">Letters last checked {B.dmy(x.day)}<br>Next check {next_check(x.day)}</p>'
        return f'<div class="wrap kt-o fd-o">{top}<div class="fd-two"><div><p class="fd-no">Not rated{"" if stale else " yet"}</p>{dates}</div><dl>{rows}</dl></div></div>'
    r3, e3, rk = f.get("ret_3Y"), f.get("excess_3Y"), int(f.get("peer_rank") or 1)
    place = f"{K.hl(f'{B._ord(rk)} of {n}')} rated {gw}" if n > 4 else f"{B._ord(rk)} of only {n} rated {gw}"
    long_, why = "", ""
    if ok(r3, e3):
        p3 = place_by(f, "ret_3Y", x.peers)
        dd = 2 if B.asset_class(c) == "Debt" or c == "Arbitrage" else 1
        long_ = f"{pc(r3, dd)} a year over three years, {against(e3, ys, d=dd)}" + (f", and {p3} by that return." if p3 else ".")
        up3 = 1 + sum(ok(y.get("ret_3Y")) and y["ret_3Y"] > r3 for y in x.peers)
        if (tier == "C" and e3 >= .0005) or (tier == "B" and up3 <= max(1, n // 5)):
            why = turn(f, x.led, True)
        elif tier in ("A+", "A") and e3 <= -.0005 and c != "Arbitrage":
            why = turn(f, x.led, False)
        z = f.get("excess_vs_liquid_post_tax_3y")
        if c == "Arbitrage" and tier in ("A+", "A") and e3 < 0 and ok(z) and z > 0:
            lead = any(ok(y.get("excess_3Y")) and y["excess_3Y"] > 0 for y in x.peers)
            why = f"The index has no expenses, so {'few' if lead else 'none'} of these funds {'have' if lead else 'has'} kept up with it. The test for an A is the typical liquid fund. After tax, for someone in the 30% slab, this fund kept {pts(z)} a year more."
    why = why or held(f)
    rows = (f"<div><dt>If you hold it</dt><dd>{holder(f, rk, n)}</dd></div>" + (f"<div><dt>Its record</dt><dd>{long_}</dd></div>" if long_ else "")
            + (f"<div><dt>Why {tier}, then</dt><dd>{why}</dd></div>" if why else ""))
    k = {"A+": "ap", "A": "a", "B": "b", "C": "c"}[tier]
    return (f'<div class="wrap kt-o fd-o">{top}<div class="fd-two"><div class="fd-at"><p class="fd-l g-{k}"><span class="vh">Rating </span>{tier}</p><p class="fd-pl">{place}</p>'
            f'<p class="fd-dt">Last checked {B.dmy(x.day)}<br>Next check {next_check(x.day)}</p></div><dl>{rows}</dl>'
            f'<p class="kt-fine">Our rating of its record so far. It is not a forecast, or a recommendation to purchase or redeem.</p></div></div>')


def fund_why(f, x):
    led, t, fam = x.led, f["tier"], D.family(f["category"])
    if not led:
        return ""
    cut = "In equity funds A+ starts at 75, A at 65, and C is the lowest three-tenths." if fam == "equity" else "Here A+ is the top tenth of the group with a score of 70 or more, A the top three-tenths with 55 or more, and C the lowest three-tenths."
    if fam == "arbitrage":
        cut += " A+ must also have beaten the typical liquid fund after tax."
    elif fam != "equity":
        cut += " A and A+ must also be ahead of the yardstick."
    end = f'<p class="kt-fine">{cut} <a href="/method/#{fam}">The rules for this kind of fund</a></p>'
    n, note = len(x.peers), ""
    me = ord_of((int(f["peer_rank"]), False, n)) if f.get("peer_rank") else ""
    if led["kind"] == "inputs":
        hi, lo = max(led["rows"], key=lambda r: r[3] - r[4] / 2), min(led["rows"], key=lambda r: r[3] - r[4] / 2)
        say = (f"What lifts it most is {hi[1]}: {ord_of(hi[2])}." if hi[3] > hi[4] / 2 else "") + (f" What holds it back most is {lo[1]}: {ord_of(lo[2])}." if lo[3] < lo[4] / 2 else "")
        if f.get("market_mode") == "after a fall":
            say += " The market is below its 200-day average, so half the points come from which funds recover first."
        pt = led["adds"]
        rows = [(r[0], ord_of(r[2]), *((f"{r[3]:.1f}", f"{r[4]:.2f}".rstrip("0").rstrip(".")) if pt else ())) for r in led["rows"]]
        rows.append((("Score", me, f"{f['score']:.1f}", "100") if pt else (f"Score {f['score']:.1f} of 100", me), "tot"))
        head = ["What we look at", "Place in its group", *(["Points", "Out of"] if pt else [])]
        note = "" if pt else "The points are not shown, because one of the inputs was missing for this fund."
    elif led["kind"] == "views":
        say = "For multi cap funds we place every fund three times, on three separate questions, and average the places."
        head, rows = ["The question", "Place in its group"], [(a, ord_of(p)) for a, p in led["rows"]] + [((f"Score {f['score']:.1f} of 100", me), "tot")]
    else:
        said = [r for r in led["rows"] if "expense" not in (r[0] + r[1]).lower()]      # the table shows the expense ratio; the sentence never judges it
        hi, lo = max(said, key=lambda r: (r[2] - 50) * r[3]), min(said, key=lambda r: (r[2] - 50) * r[3])
        say = (f"What lifts it most is {hi[1]}." if hi[2] > 50 else "") + (f" What holds it back most is {lo[1]}." if lo[2] < 50 else "")
        pt = led["adds"]
        rows = [(r[0], f"{r[2]:.0f} of 100", *((f"{r[2] * r[3] / 100:.1f}", f"{r[3]:.1f}".rstrip("0").rstrip(".")) if pt else ())) for r in led["rows"]]
        rows.append((("Score", "", f"{f['score']:.1f}", "100") if pt else (f"Score {f['score']:.1f} of 100", ""), "tot"))
        head = ["What we look at", "How it did", *(["Points", "Out of"] if pt else [])]
        note = "" if pt else "The points are not shown, because one of the inputs was missing for this fund."
    tb = K.table(head, rows, num=(1, 2, 3), fit=True, cls="fd-led", note=note)
    notes = [] if held(f) else [FLAG[z.strip()] for z in str(f.get("flags") or "").split(",") if z.strip() in FLAG]
    if notes:
        end = f'<p class="fd-p">Also on its record: {" ".join(z[0].lower() + z[1:] if i == 0 else z for i, z in enumerate(notes))} That did not change the letter.</p>' + end
    tb = K.more(f"The points, input by input: {f['score']:.0f} of 100" if ok(f.get("score")) else "The points, input by input", tb)
    return K.section(tb + end, f"Why {'an' if t[0] == 'A' else 'a'} {t}?", say.strip() or "Each line compares it only with funds of its own kind.", "why", "plain", "fd-why")


def three_years(f, x, ends=None):
    """(heading, line) of the first section: ₹10 lakh after three years, here and beside it. ends: (month, fund, yardstick), for a fund
    whose yardstick is known only at month ends: the chart then begins at one, and the heading must say the same sum as the chart"""
    r3, e3 = f.get("ret_3Y"), f.get("excess_3Y")
    if not ok(r3, e3):
        return "How has it done so far?", f"Measured against {e(yard(f))}." + (" The chart sets it beside the middle fund of its kind." if f["category"] == "Arbitrage" else "")
    g = lambda r: 10 * (1 + r) ** 3
    m, y = med([p.get("ret_3Y") for p in x.peers]), yard_short(f)
    d = 2 if B.asset_class(f["category"]) == "Debt" or f["category"] == "Arbitrage" else 1
    if ends:
        w = "In the middle fund of its kind" if y == "the middle fund" or f["category"] == "Arbitrage" else f"In {y}, {e(yard(f))},"
        return f"₹10 lakh put in at the end of {D.mname(ends[0], True)} is now {lakh(ends[1], d)}", f"{w} it would be {lakh(ends[2], d)}." + (" There is no single index for these funds." if y == "the middle fund" else "")
    if y == "the middle fund":
        t = f"In the middle fund of its kind it would be {lakh(g(r3 - e3), d)}. There is no single index for these funds."
    else:
        t = f"In {y}, {e(yard(f))}, it would be {lakh(g(r3 - e3), d)}." + (f" In the middle fund of its group, {lakh(g(m), d)}." if m is not None else "")
    return f"₹10 lakh put in three years ago is now {lakh(g(r3), d)}", t


def yearly(v, months):
    """{year: return}; the last one may be part of a year"""
    end = {m[:4]: (m, v[i]) for i, m in enumerate(months) if v[i]}
    return {y: val / end[str(int(y) - 1)][1] - 1 for y, (m, val) in end.items() if str(int(y) - 1) in end and end[str(int(y) - 1)][0][5:] == "12"}


def tail(v, n):
    """the first position of the last unbroken run of at most n values"""
    i = len(v)
    while i and v[i - 1] and len(v) - i < n:
        i -= 1
    return i


def axis(ms, step=1):
    ax = [(k, m[:4]) for k, m in enumerate(ms) if m[5:] == "01" and int(m[:4]) % step == 0 and 0 < k < len(ms) - (4 if step == 1 else 8)]
    if len(ax) in ((4, 6) if step == 1 else (6,)):
        ax = ax[1:]
    return ax if len(ax) > 1 else [(0, D.mname(ms[0])), (len(ms) - 1, D.mname(ms[-1]))]


def pack(rows):
    """[(day, value)] as the first day and the days between, a third the size"""
    return {"s": rows[0][0].isoformat(), "d": [0] + [(b[0] - a[0]).days for a, b in zip(rows, rows[1:])], "v": [r[1] for r in rows]}


def daily(*parts):
    """the saved prices (to the last month's end) and the days since, joined"""
    out = {}
    for p in parts:
        if p:
            t = date.fromisoformat(p["s"])
            for g, v in zip(p["d"], p["v"]):
                t += timedelta(days=g)
                out[t] = v
    return sorted(out.items())


def saved(name):
    p = B.S / "data" / "nav" / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def live_chart(f, x, still, bench):
    """The fund's own chart (site/chart.js): every day's price, any period, beside its yardstick or another fund. The still
    drawing stays for a visitor without a script. Writes the prices it reads to /data/fund/."""
    out = B.DIST / "data" / "fund"
    out.mkdir(parents=True, exist_ok=True)

    def monthly(v):
        i = next(k for k, z in enumerate(v) if z is not None)
        return {"s": x.months[i], "e": str(B.DATA_AS_OF), "v": [None if z is None else round(z, 4) for z in v[i:]]}
    c, k = str(f["code"]), B.slug(f["category"])
    q = {"m": monthly(x.nav)}
    if d := daily(saved(c), x.recent.setdefault(k, saved("recent-" + k)).get("nav", {}).get(c)):
        q["d"] = pack(d)
    if x.yard and bench:
        q["y"] = monthly(x.yard)
    (out / f"{c}.json").write_text(json.dumps(q, separators=(",", ":")), encoding="utf-8")
    ix = f["benchmark"] if bench and x.yard is x.tri.get(f.get("benchmark")) else ""
    if ix and ix not in x.sent:
        x.sent.add(ix)
        if d := daily(x.bench[0].get(ix), x.bench[1].get(ix)):
            (out / f"index-{B.slug(ix)}.json").write_text(json.dumps({"d": pack(d)}, separators=(",", ":")), encoding="utf-8")
    g = f.get("peer_group") or f["category"]
    if g not in x.sent:
        x.sent.add(g)
        (out / f"group-{B.slug(g)}.json").write_text(json.dumps(sorted(([p["code"], split_name(p["_name"])[0]] for p in x.all if p["code"] in x.navs), key=lambda z: z[1].lower()), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return (f'<div class="fx" data-code="{c}" data-group="{B.slug(g)}" data-bench="{e(bench)}" data-per="3Y"' + (f' data-index="{B.slug(ix)}"' if ix else "") + f'><div class="fx-still">{still}</div></div>')


def fund_returns(f, x):
    rows, mid = [], yard_short(f) == "the middle fund"
    arb_ = f["category"] == "Arbitrage"
    d2 = 2 if B.asset_class(f["category"]) == "Debt" or arb_ else 1
    young = not ok(f.get("ret_1Y"))
    for k, lab in ((("1M", "1 month"), ("3M", "3 months"), ("6M", "6 months")) if young else (("1Y", "1 year"), ("3Y", "3 years"), ("5Y", "5 years"))):
        r, d = f.get("ret_" + k), f.get("excess_" + k)
        if ok(r):
            m = med([p.get("ret_" + k) for p in x.peers])
            rows.append([lab, f"<b>{pc(r, d2)}</b>", pc(r - d, d2) if ok(d) else "–", sg(d, d2) if ok(d) else "–", *([] if mid else [pc(m, d2) if m is not None else "–"]), place_by(f, "ret_" + k, x.peers) or "–"])
    if not rows:
        return ""
    yh = "Middle fund" if mid else "Index" if yard_short(f) == "its index" else "Yardstick"
    midh = [] if mid else ["Middle fund"]
    tb = K.table(["Over", "Fund", yh, "Against", *midh, "Place"], rows, num=range(1, 7), fit=True, cls="fd-ret" + ("" if mid else " six"),
                 note=f"{'It is under a year old, so these are plain returns, not a year’s.' if young else 'Returns for three and five years are a year.'} Regular plan, growth, to {B.dmy(f.get('nav_date') or B.DATA_AS_OF)}, after the fund’s own expenses, before your tax and any exit load.{' An index has no expenses.' if yard_short(f) == 'its index' else ''} Source: AMFI and NSE Indices. Different plans have a different expense structure. Past performance may or may not be sustained in future.")
    fig, v, y, ends = "", x.nav, x.yard, None
    monthly_ = y is not None and (arb_ or y is not x.tri.get(f.get("benchmark")))
    if v and y:
        k = (38 if monthly_ else 37) if ok(f.get("ret_3Y"), f.get("excess_3Y")) else 61      # the drawing covers the three years its heading speaks of
        i0 = max(tail(v, k), tail(y, k))
        ms = x.months[i0:]
        if len(ms) >= 3:
            a, b = [10 * z / v[i0] for z in v[i0:]], [10 * z / y[i0] for z in y[i0:]]
            if monthly_ and len(ms) == 38:
                ends = ms[0], a[-1], b[-1]
            nm2 = "Middle fund" if mid or arb_ else "Yardstick" if f.get("bench_label") else B.iname(f["benchmark"]) if len(B.iname(f["benchmark"])) < 17 else "Its index"
            fig = K.figure(K.lines([("This fund", a, "main"), (nm2, b, "quiet")], axis(ms), lambda z: f"₹{z:g} lakh" if abs(z * 100 - round(z * 100)) < 1e-6 else lakh(z, d2)),
                           f"₹10 lakh put in at the end of {D.mname(ms[0], True)}: {lakh(a[-1], d2)} in this fund, {lakh(b[-1], d2)} in {'the middle fund of its kind' if arb_ else e(yard(f))}.")
    if v and sum(z is not None for z in v) >= 3:
        fig = live_chart(f, x, fig, nm2 if fig else "")
    fy, by = yearly(v, x.months) if v else {}, yearly(x.yard, x.months) if x.yard else {}
    ys, yy = [k for k in sorted(fy) if k in by][-6:], not mid and not arb_
    yr = ""
    if len(ys) >= 2:
        lab = lambda k: f"{k}, so far" if k == str(B.DATA_AS_OF)[:4] and str(B.DATA_AS_OF)[5:] != "12-31" else k
        yr = K.more("Year by year", K.table(["Year", "This fund", yh if yy else "Middle fund", *(midh if yy else [])], [(lab(k), pc(fy[k], d2), pc(by[k], d2), *([] if not yy else [pc(x.years[k]) if x.years.get(k) is not None else "–"])) for k in ys[::-1]], num=(1, 2, 3), fit=True))
    burst = f'<p class="fd-p">Most of the last year’s lead came in one month, {D.MONL[D.MON.index(f["one_month_lead"][:3])]} {f["one_month_lead"][-4:]}: {pts(f["one_month_gain"])}.</p>' if f.get("one_month_lead") and ok(f.get("one_month_gain")) else ""
    arb = ""
    if f["category"] == "Arbitrage" and ok(f.get("liq_cagr_3y"), f.get("excess_vs_liquid_post_tax_3y"), f.get("ret_3Y")):
        z = f["excess_vs_liquid_post_tax_3y"]
        arb = (f'<p class="fd-p">The index has no expenses, so it is hard for any fund here to beat it. A liquid fund is the fairer test: over three years the typical one gave {pc(f["liq_cagr_3y"], 2)} a year and this fund {pc(f["ret_3Y"], 2)}. '
               f'After tax, for someone in the 30% slab who held for over a year, this fund kept {pts(z)} a year {"more" if z > 0 else "less"}.</p>')
    head, line = three_years(f, x, ends)
    return K.wide(head, fig + tb + arb + burst + yr, line, "returns")


def fall_line(v, months, least, name, unit=1.0):
    """(drawing, falls, first month) for the last ten years of month-end prices, or None if it never fell that far"""
    i0 = tail(v, 121)
    s, ms = [10 * z / v[i0] for z in v[i0:]], months[i0:]
    big = K.deep_falls(s, least)
    near = lambda g: any(b[1] - a[1] < .24 * len(s) for a, b in zip(g, g[1:]))
    while len(big) > 3 or near(big):        # their words would touch: mark only the larger falls
        least = round(least + .01, 2)
        if not (more := K.deep_falls(s, least)):
            break
        big = more
    least = least if K.deep_falls(s, least) else round(least - .01, 2)
    if len(s) < 36 or not big:
        return None
    yrs = {lo: D.mname(ms[lo]) for _, lo, _, _ in big}
    return K.falls(s, axis(ms, 2), lambda z: f"₹{round(z, 1):g} lakh", name, least, yrs, [D.mname(m, True) for m in ms]), big, ms, least


def fund_falls(f, x):
    fam, c = B.asset_class(f["category"]), f["category"]
    M = lambda k: med([p.get(k) for p in x.peers])
    fg = []
    if fam == "Debt" or c == "Arbitrage":
        w, dd = f.get("worst_day_3y"), f.get("max_drawdown_3y")
        if ok(w) and w < -.00005:
            m = M("worst_day_3y")
            fg.append((pc(w, 2), "its worst single day in three years" + (f". The middle fund: {pc(m, 2)}" if m is not None else "")))
        if ok(dd):
            m = M("max_drawdown_3y")
            fg.append((pc(abs(dd), 2) if abs(dd) >= .00005 else "0", "its deepest fall in three years, from a high to the low after it" + (f". The middle fund: {pc(abs(m), 2)}" if m is not None and abs(m) >= .00005 else "")))
        if ok(f.get("neg_months_3y")):
            fg.append((str(round(f["neg_months_3y"] * 36) or 0), "of the last 36 months ended in a loss"))
        if ok(f.get("roll1y_hit_rate")):
            fg.append((f"{f['roll1y_hit_rate'] * 100:.0f} in 100", f"one-year periods in which it was ahead of {'its index' if c == 'Arbitrage' else 'the middle fund'}"))
        z = f.get("worst_rel_day_5y")
        t = f'<p class="fd-p">Its worst day against others of its kind in five years was {B.dmy(f["worst_rel_day_date"])}: {pts(z, 2)} behind the middle fund.</p>' if ok(z) and z < -.0005 and f.get("worst_rel_day_date") else ""
        return K.section(K.figures(fg) + t, "How bad were the bad days?", "These funds are close together when things go well. The bad days tell them apart.", "falls") if len(fg) >= 2 else ""
    k5 = "max_drawdown_5y" if ok(f.get("max_drawdown_5y")) else "max_drawdown_3y"
    y = yard_short(f)
    if ok(f.get(k5)):
        m = M(k5)
        fg.append((pc(abs(f[k5]), 0), f"its deepest fall in {'five' if k5[-2] == '5' else 'three'} years, day by day" + (f". The middle fund: {pc(abs(m), 0)}" if m is not None else "")))
    for k, w in (("downside_capture_3y", "lost"), ("upside_capture_3y", "gained")):
        v, m = f.get(k), M(k)
        if ok(v) and v > 0:
            fg.append((f"₹{v:.0f}", f"what it {w} for every ₹100 {y} {w}, over three years" + (f". The middle fund: ₹{m:.0f}" if m else "")))
    if ok(f.get("hist3y_worst"), f.get("hist3y_pos")) and (f.get("hist3y_n") or 0) >= 150:
        p = f["hist3y_pos"] * 100
        fg.append((pc(f["hist3y_worst"], 0), f"a year: its worst three years since {str(f['hist3y_from'])[:4]}. {'Every three-year period' if p > 99.95 else f'{min(p, 99):.0f} in 100 three-year periods'} ended with a gain"))
    fig = tb = ""
    if x.nav and (got := fall_line(x.nav, x.months, .10 if fam == "Equity" else .05, "This fund")):
        svg, big, ms, least = got
        a, lo, b, d = max(big, key=lambda z: z[3])
        off, say = len(x.months) - len(ms), ""
        if x.yard and x.yard[off + a] and x.yard[off + lo]:
            q = x.yard[off + lo] / x.yard[off + a] - 1
            say = f" In the same months {y} {'fell ' + pc(abs(q), 0) if q < 0 else 'rose ' + pc(q, 0)}."
        cap = f"₹10 lakh since {D.mname(ms[0], True)}. Yellow is the time below an old high, in every fall of {least * 100:.0f}% or more. The deepest, {pc(d, 0)}, ended in {D.mname(ms[lo], True)}.{say}"
        fig = '<div class="fd-gap">' + K.figure(svg, cap, data=K.table(["Lowest in", "Fall", "Months down", "Months back"], [(D.mname(ms[l_], True), pc(d_, 0), str(l_ - a_), str(b_ - l_) if b_ else "not yet") for a_, l_, b_, d_ in big[::-1]], num=(1, 2, 3), fit=True)) + '<p class="kt-fine">From month-end prices, so falls inside a month were deeper.</p></div>'
    return K.section((K.fold(f"{fg[0][0]}: {fg[0][1].split('. ')[0]}", K.figures(fg)) if fg else "") + fig + tb, "What was it like when markets fell?", "", "falls") if fg or fig else ""


def fund_owns(f, x):
    hold = [t for t in x.hold if ok(t[2])]
    if B.asset_class(f["category"]) != "Equity" or not hold:
        return ""
    fg = []
    if ok(f.get("n_stocks"), f.get("top10_pct")):
        fg.append((str(int(f["n_stocks"])), f"shares. The ten largest are {f['top10_pct']:.0f}% of the money"))
    v = [f.get(k) for k in ("large_pct", "mid_pct", "small_pct")]
    if ok(*v) and sum(v) > 50:
        mix = sorted(((z, w) for w, z in zip(("large companies", "mid-sized companies", "small companies"), v) if z >= .5), reverse=True)
        fg.append((f"{mix[0][0]:.0f}%", f"in {mix[0][1]}" + (". Another " + " and ".join(f"{z:.0f}% in {w}" for z, w in mix[1:]) if len(mix) > 1 else "")))
    if f.get("top_sector") and ok(f.get("top_sector_pct")):
        s = re.sub(r"\bfmcg\b", "FMCG", re.sub(r"^it\b", "IT", str(f["top_sector"]).lower().replace(" - ", " "))).replace("&", "and")
        fg.append((f"{f['top_sector_pct']:.0f}%", f"in its largest industry: {e(s)}"))
    if ok(f.get("active_share")) and f.get("benchmark") and not f.get("bench_label"):
        m = med([p.get("active_share") for p in x.peers])
        fg.append((f"{f['active_share']:.0f}%", f"of the money placed differently from {e(yard(f))}" + (f". The middle fund of its group: {m:.0f}%" if m else "")))
    big = max(t[2] for t in hold[:10]) or 1
    li = "".join(f'<li><span>{e(names.clean_name(re.sub(r"(?i)^ *(eq|equity) *[-:] *", "", str(t[1]))))}</span><i style="--w:{t[2] / big:.3f}"></i><b>{t[2]:.1f}%</b></li>' for t in hold[:10])
    mo = str(f.get("holdings_month") or "")[:7]
    first = f'{e(names.clean_name(re.sub(r"(?i)^ *(eq|equity) *[-:] *", "", str(hold[0][1]))))}, {hold[0][2]:.1f}%'
    body = (K.figures(fg) if fg else "") + '<div class="fd-own">' + K.fold(f"The largest: {first}", f'<h3 class="fd-h">The ten largest</h3><ol class="fd-ho">{li}</ol>') + "</div>"
    return K.section(body, "What does it own?", f"Its portfolio at the end of {D.mname(mo, True)}." if mo else "", "owns")


def fund_history(f, x):
    h = [r for r in x.hist if r[1] in RATED][-36:]
    if len(h) < 6:
        was = x.was.get(f["code"])
        if f.get("tier") not in RATED or not was:
            return ""
        a, b = D.mname(x.day_before[:7], True), D.mname(x.day[:7], True)
        t = f"Rated {f['tier']} in both {a} and {b}." if was == f["tier"] else f"Rated {was} in {a} and {f['tier']} in {b}."
        return K.section(f'<p class="fd-lead">{t} Our published letters for this kind of fund begin in November 2026, so there is no longer history to show.</p>', "How has its letter moved?", "", "history")
    good, run = sum(r[1] in ("A+", "A") for r in h), 1
    while run < len(h) and h[-run - 1][1] == h[-1][1]:
        run += 1
    lead = (f"Rated {h[-1][1]} in {'every one' if run == len(h) else 'each'} of the last {run} months." if run > 1 else f"Rated {h[-1][1]} this month, {h[-2][1]} the month before.") + f" Over {len(h)} months it was A or A+ in {good or 'none'}."
    mv = [(D.mname(b[0], True), f"{a[1]} to {b[1]}", f"{B._ord(int(b[2]))} of {int(b[3])}", D.reason(b[5]) or "Its score moved past the line between the two letters.") for a, b in zip(h, h[1:]) if a[1] != b[1]][::-1]
    head = ["Month", "Letter", "Place", "What moved"]
    tb = K.table(head, mv[:3], cls="fd-mv") if mv else ""
    fold = K.more(f"The {len(mv) - 3} change{'s' if len(mv) != 4 else ''} before that", K.table(head, mv[3:], cls="fd-mv")) if len(mv) > 3 else ""
    pic = K.more(f"Every month’s letter, {len(h)} months", K.figure(K.letters([(D.mname(r[0], True), r[1], f"{r[1]}, {B._ord(int(r[2]))} of {int(r[3])}") for r in h]), "Each dot is a month. Higher is better."))
    return K.section(f'<p class="fd-lead">{lead}</p>{pic}{K.fold(f"{len(mv)} change{'s' if len(mv) != 1 else ''} of letter, and what moved", tb + fold) if mv else ""}<p class="kt-fine">Our first published letters are of November 2026. The months before are worked out with today’s rules, using only what was known then.</p>', "How has its letter moved?", "", "history")


def tax_table(cls, c):
    """tax on a gain, by how long it was held, from the same figures our review uses (rebalance/config.py)"""
    t, g = D.TAX, 200_000
    eq, ces = t["equity"], 1 + t["cess"]
    slab = K.inr(g * .30 * ces)
    if cls == "equity":
        rows = [] if c == "ELSS" else [("Held 12 months or&nbsp;less", "20% of the gain", K.inr(g * eq["stcg"] * ces))]
        rows.append(("Held longer than 12 months" if c != "ELSS" else "After the three-year lock-in", "12.5% of what is above ₹1.25 lakh in a tax year", K.inr((g - eq["ltcg_exempt"]) * eq["ltcg"] * ces)))
        note = "The ₹1.25 lakh is for all your shares and equity funds together, not for each fund."
    elif cls == "other":
        rows = [("Held 24 months or&nbsp;less", "Your slab rate", slab), ("Held longer than 24 months", "12.5% of the gain", K.inr(g * t["other"]["ltcg"] * ces))]
        note = "The slab example is for someone in the 30% slab."
    else:
        rows = [("Purchased from 1 April 2023, however long held", "Your slab rate", slab), ("Purchased before that, held longer than 24 months", "12.5% of the gain", K.inr(g * t["debt"]["ltcg_old"] * ces))]
        note = "The slab example is for someone in the 30% slab."
    if B.asset_class(c) == "Hybrid":
        note += " Which rule applies depends on what the fund holds. We go by its category; your capital gains statement has the last word."
    return K.table(["When", "The tax", "On a gain of ₹2 lakh"], rows, num=(2,), cls="fd-tax", note=f"With 4% cess, before any surcharge. {note}")


def exit_load(f):
    """the fund's own exit load where AMFI holds the filing, with its date; else what one is and where to find it"""
    x = LOAD.of(f, date.fromisoformat(str(B.DATA_AS_OF)[:10]))
    if not x:
        return "<b>The exit load.</b> A charge some funds make for leaving early. We do not hold it for this fund. The scheme document on the fund house’s website gives the percentage and the days."
    say, raw, day, old = x
    end = f" As {e(house(f))} filed it with AMFI on {B.dmy(day)}." + (" That is over a year ago, so check it with the fund house." if old else "")
    if not say:                       # a filing that cannot be read for certain is shown, not guessed at
        return f"<b>The exit load.</b> In the fund house’s own words: “{e(raw)}”{end}"
    own = "" if re.fullmatch(r"\W*nil\W*", raw, re.I) else K.more("The fund house’s own words", f"<p>{e(raw)}</p>")
    return f"<b>The exit load.</b> {say}{end}" + ("" if say == LOAD.NO else " Units purchased earlier keep the load of their own day.") + own


def before(cls, c, f):
    p = ["<b>The lock-in.</b> Three years from each purchase, so a monthly plan comes free one instalment at a time."] if c == "ELSS" else []
    p += [exit_load(f),
          "<b>The date of each purchase.</b> A monthly plan is many purchases. Each has its own date for tax and for exit load.",
          "<b>What else you hold.</b> " + ("Whether another of your funds owns the same shares, and what this one was meant to do." if B.asset_class(c) == "Equity" else "What this money is for, and whether something else already does that job.")]
    return K.pair(("The tax, by how long you held", tax_table(cls, c)), ("What to check first", p), "Before you change anything", "", "before")


def fund_page(f, x):
    nm, c, path, rated, n = f["_name"], f["category"], f["_url"], f.get("tier") in RATED, len(x.peers)
    fam, short = B.asset_class(c), split_name(nm)[0]
    x.led = D.ledger(f, x.peers, x.P, x.Q) if rated else None
    p1, p2 = 100 - RESULT["windows"]["post"]["A+"] * 100, 100 - RESULT["windows"]["pre"]["A+"] * 100
    cannot = ["When you purchased it, what the tax would be, and what else you hold. Those decide more than the letter does.",
              "Whether it is a good fund. It is too early to say, and a strong first year is not a record." if not rated else
              "What it will do next. The letter describes the record up to the day it was checked." + (f" In our own test of the equity rules, {p1:.0f} of every 100 A+ ratings from 2020 to 2025 were behind their index a year later, and {p2:.0f} from 2018 to 2020." if fam == "Equity" else " The rules for this kind of fund have not been tested month by month on past years."),
              "Who runs it, and whether that has changed. We do not track fund managers. The fund house’s monthly factsheet names them."]
    if fam == "Equity" and not x.hold:
        cannot.append(f"What it owns. We could not read a portfolio for this fund this month. {e(house(f))} publishes it on its own website every month.")
    elif fam != "Equity":
        cannot.append("What it holds. We read share portfolios, not lists of bonds. The fund house publishes the full list every month.")
    limits = K.aside("What this page cannot tell you", '<ul class="kt-pts">' + "".join(f"<li>{t}</li>" for t in cannot) + "</ul>", id="limits")
    size = crore(f["aum_cr"]) if ok(f.get("aum_cr")) else ""
    if size:
        size += f"<small>{e(f['aum_asof'])}</small>" if f.get("aum_asof") else ""
        size += f"<small>{crore(f['aum_1y_ago_cr'])} a year before</small>" if ok(f.get("aum_1y_ago_cr")) and f["aum_1y_ago_cr"] > 0 else ""
    fx = [("Price (NAV)", f"{B.inr2(f.get('nav_latest'))}<small>{B.dmy(f.get('nav_date'))}</small>"), ("Size", size), ("Expense ratio", f"{f['ter']:.2f}% a year" if ok(f.get("ter")) else ""),
          ("Measured against", e(cap1(yard(f)))), ("Plan", "Regular, growth"), ("Fund house", e(f.get("amc") or "")), ("AMFI code", str(f["code"]))]
    dl = '<dl class="fd-fx">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in fx if b) + "</dl>"
    i = next((k for k, p in enumerate(x.peers) if p is f), None)
    near = x.peers[max(0, min(i - 3, n - 7)):][:7] if i is not None else x.peers[:6]
    nb = '<ul class="nl fd-nl">' + "".join(f'<li{" class=me" if p is f else ""}>' + (f"<b>{e(split_name(p['_name'])[0])}</b>" if p is f else f'<a href="{p["_url"]}">{e(split_name(p["_name"])[0])}</a>') + tier_mark(p["tier"]) + "</li>" for p in near) + f'</ul><p class="fd-all"><a href="/mutual-funds/{B.slug(c)}/" class="fd-all">All {e(kind_word(c))} funds</a></p>'
    head = "The funds on either side of it" if i is not None and n > 7 else "Its group, by score"
    also = K.section(f'<div class="fd-end"><div>{K.fold(head, f"<h3>{head}</h3>{nb}")}</div><div><h3>The plain facts</h3>{dl}</div></div>' if near else dl, "Its neighbours, and the facts" if near else "The plain facts", "", "facts")
    owns = fund_owns(f, x)
    body = fund_opening(f, x) + fund_returns(f, x) + before(f.get("tax"), c, f) + owns + fund_falls(f, x) + (fund_why(f, x) if rated else "") + fund_history(f, x) + limits + also + K.nexts(WORK, METHOD, REVIEW)
    n3 = f" {pc(f['ret_3Y'])} a year over 3 years, {against(f['excess_3Y'], yard_short(f), '')}." if ok(f.get("ret_3Y"), f.get("excess_3Y")) else ""
    desc = f"Rated {f['tier']}, {B._ord(f['peer_rank'])} of {n} {group_word(f)}.{n3} Why, how it fell, and what to check." if rated else f"{short} is not rated yet. Why, what it has done so far, and the facts."
    row = (path, "Do you hold this fund?", "What this page means for you depends on when you purchased it, the tax, and what else you hold. Send us the statement and we read all of it together.", "Ask us about it",
           f"Hello Aeterna, we hold {short} and would like it looked at with our other funds.", ("/invest/portfolio-review/", "What the review covers"))
    closings.TABLE.append(row)            # the message names the fund, so each page has its own row while it is written
    put(path, f"{B.search_name(nm)}: rating and returns", desc, body, [(cap1(kind_word(c)) + " funds", f"/mutual-funds/{B.slug(c)}/"), (nm, path)], "0.6", path in RELEASE)
    closings.TABLE.pop()


# ================================================================ one kind of fund
def finding(c, R):
    """(the heading of a kind's page, the same in a few words for the front page)"""
    w = cap1(kind_word(c)) + " funds"
    w3 = [f for f in R if ok(f.get("ret_3Y"), f.get("excess_3Y"))]
    if len(w3) < 5:
        return w, ""
    lo, hi = min(f["ret_3Y"] for f in w3), max(f["ret_3Y"] for f in w3)
    if B.asset_class(c) == "Debt":
        return f"{w}: between {pc(lo)} and {pc(hi)} a year", f"{pc(lo)} to {pc(hi)} a year"
    if c == "Arbitrage":
        t = [f["excess_vs_liquid_post_tax_3y"] > 0 for f in w3 if ok(f.get("excess_vs_liquid_post_tax_3y"))]
        n = f"all {len(t)}" if all(t) else f"{sum(t)} of {len(t)}"
        return f"{w}: {n} kept more after tax than a liquid fund", f"{cap1(n)} ahead of a liquid fund, after tax"
    k, mix = sum(f["excess_3Y"] > 0 for f in w3), bool(w3[0].get("bench_label"))
    return f"{w}: {k} of {len(w3)} beat their {'yardstick' if mix else 'index'} over three years", f"{k} of {len(w3)} ahead of the {'yardstick' if mix else 'index'}"


def gap(R):
    w3 = [f for f in R if ok(f.get("ret_3Y"))]
    if len(w3) < 5:
        return None
    r, g = sorted(f["ret_3Y"] for f in w3), lambda z: 10 * (1 + z) ** 3
    f0 = next((f for f in w3 if ok(f.get("excess_3Y"))), None)
    return {"lo": g(r[0]), "mid": g(med(r)), "hi": g(r[-1]), "yard": g(f0["ret_3Y"] - f0["excess_3Y"]) if f0 else None, "n": len(r)}


def diff_words(G):
    d = (G["hi"] - G["lo"]) * 1e5
    return lakh(d / 1e5) if d >= 1e5 else K.words(round(d, -3))


def cat_table(R, against_, debt):
    out, last, k = "", None, 2 if debt else 1      # debt funds are close together
    for f in R:
        d = f.get("max_drawdown_5y") if ok(f.get("max_drawdown_5y")) else f.get("max_drawdown_3y")
        x3, (nm, old) = f.get("excess_3Y"), split_name(f["_name"])
        out += (f'<tr data-n="{e(f["_name"].lower())}"{" class=nw" if last and f["tier"] != last else ""}><td class="n">{int(f["peer_rank"]) if f.get("peer_rank") else ""}</td><th scope="row"><a href="{f["_url"]}">{e(nm)}{f"<small>formerly {e(old)}</small>" if old else ""}</a></th><td class="t">{tier_mark(f["tier"])}</td>'
                f'<td class="ph">{pc(f["ret_1Y"], k) if ok(f.get("ret_1Y")) else "–"}</td><td>{pc(f["ret_3Y"], k) if ok(f.get("ret_3Y")) else "–"}</td><td>{sg(x3, k) if ok(x3) else "–"}</td><td class="ph">{pc(f["ret_5Y"], k) if ok(f.get("ret_5Y")) else "–"}</td><td class="ph">{pc(abs(d), 2 if debt else 0) if ok(d) else "–"}</td></tr>')
        last = f["tier"]
    return (f'<table class="lt fd-lt"><thead><tr><th class="n"><span class="vh">Place</span></th><th scope="col">Fund</th><th scope="col" class="t">Letter</th><th scope="col" class="ph">1 year</th><th scope="col">3 years</th>'
            f'<th scope="col"><span class="ph">Against {against_}</span><span class="po">Against</span></th><th scope="col" class="ph">5 years</th><th scope="col" class="ph">Deepest fall</th></tr></thead><tbody>{out}</tbody></table>')


def unrated_fold(U, plain=False):
    li = "".join(f'<li data-n="{e(f["_name"].lower())}"><a href="{f["_url"]}">{e(split_name(f["_name"])[0])}</a>{tier_mark("") if plain else ""}</li>' for f in U)
    if plain:
        return f'<ul class="nl two">{li}</ul>'
    return K.more(f"{len(U)} not rated yet: the record is too short", f'<ul class="nl two">{li}</ul>') if U else ""


def apart(R, c):
    """what separates A and A+ from C: the middle fund of each, side by side"""
    hi, lo = [f for f in R if f["tier"] in ("A+", "A")], [f for f in R if f["tier"] == "C"]
    if min(len(hi), len(lo)) < 5:
        return ""
    y = "the yardstick" if R[0].get("bench_label") else "the index"
    if B.asset_class(c) == "Debt":
        sp = [("Return over three years, a year", "ret_3Y", lambda v: pc(v, 2)), ("Worst single day in three years", "worst_day_3y", lambda v: pc(v, 2)), ("Deepest fall in three years", "max_drawdown_3y", lambda v: pc(abs(v), 2)), ("One-year periods ahead of the middle fund", "roll1y_hit_rate", lambda v: f"{v * 100:.0f} in 100")]
    else:
        sp = [(f"Against {y}, last 12 months, points", "excess_1Y", sg), (f"Against {y}, over three years, points a year", "excess_3Y", sg), (f"Gained when {y} gained ₹100", "upside_capture_3y", lambda v: f"₹{v:.0f}"), (f"Lost when {y} lost ₹100", "downside_capture_3y", lambda v: f"₹{v:.0f}"),
              ("Deepest fall in three years", "max_drawdown_3y", lambda v: pc(abs(v), 2 if c == "Arbitrage" else 0)), ("Shares held", "n_stocks", lambda v: f"{v:.0f}"), (f"Share of the money placed differently from {y}", "active_share", lambda v: f"{v:.0f}%")]
    rows = [(lab, fmt(a), fmt(b)) for lab, k, fmt in sp if (a := med([f.get(k) for f in hi])) is not None and (b := med([f.get(k) for f in lo])) is not None and abs(a) + abs(b) > 0]
    return K.table(["The middle fund of each", f"A or A+ ({len(hi)})", f"C ({len(lo)})"], rows, num=(1, 2), fit=True, cls="fd-ap") if len(rows) >= 3 else ""


def record(c, R, fam):
    """the plain reading that the data writes, true for each kind"""
    out, G = [], gap(R)
    old = [f for f in R if (f.get("hist3y_n") or 0) >= 350 and ok(f.get("hist3y_worst"), f.get("hist3y_pos"))]
    if len(old) >= 5:
        p, w = med([f["hist3y_pos"] for f in old]) * 100, med([f["hist3y_worst"] for f in old])
        out.append(f"We looked at every three-year stretch in the {len(old)} funds with the longest records. In the middle one, {'every stretch' if p > 99.5 else f'{p:.0f} in 100 stretches'} ended with a gain, and the worst {'lost' if w < 0 else 'still made'} {pc(abs(w))} a year.")
    if fam == "Debt" and G:
        m = med([f.get("max_drawdown_3y") for f in R])
        out.append(f"Over the last three years ₹10 lakh became {lakh(G['lo'], 2)} in the weakest fund and {lakh(G['hi'], 2)} in the strongest." + (f" The deepest fall in the middle fund was {pc(abs(m), 2)}." if m is not None and abs(m) >= .0001 else " The middle fund had no fall worth naming."))
    return out


def weights_ledger(c):
    """the rules for this kind, without a fund"""
    if D.views(c):
        return K.ledger([(a, "a third", "") for a in ("Recent lead over the index, and rises kept", "Holding up when markets fall", "Quality of what it owns, and rises against falls")] + [("Score", "the average", "total")], "Three separate placings")
    if D.family(c) == "equity":
        mom, span = [(k, w) for k, w, h in D.rules(c) if k in WHEN], {"mom_1m": "1", "mom_3m": "3", "mom_6m": "6", "mom_12m": "12"}
        ms = [span[k] for k, _ in mom]
        rows = [(f"Lead over the index in the last {', '.join(ms[:-1])} and {ms[-1]} months", f"{sum(w for _, w in mom):g}", "")] if mom else []
        return K.ledger([*rows, *((D.say(k, h), f"{w:g}", "") for k, w, h in D.rules(c) if k not in WHEN), ("Score", "100", "total")])
    t = {}
    for p, w, _ in D.proto(c).values():
        t[p] = t.get(p, 0) + w
    s = sum(t.values())
    return K.ledger([*((D.PART[p][0], f"{w * 100 / s:.0f}", "") for p, w in t.items()), ("Score", "100", "total")])


def tested(c):
    """what the test found for this kind, both windows; equity only"""
    b = RESULT["kinds"].get(c)
    if not b:
        return ""
    row = lambda k, lab: (lab, *("–" if b[k][t] is None else f"{b[k][t] * 100:.0f}" for t in (*RATED, "all")))
    few = " A dash means fewer than 30 ratings, too few to say." if any(b[k][t] is None for k in ("pre", "post") for t in RATED) else ""
    return K.table(["Rated between", "A+", "A", "B", "C", "All"], [row("pre", "June 2018 and February 2020"), row("post", "April 2020 and November 2025")], caption="Of every 100 ratings of this kind, how many were ahead of the index a year later", num=(1, 2, 3, 4, 5), fit=True, cls="fd-test",
                   note=f"Regular plans.{few} The rules were applied to past months using only what was known then. They were chosen after seeing this history, so expect less of the future than the table shows.")


def category_page(c, fs, groups, x):
    path, w, fam = f"/mutual-funds/{B.slug(c)}/", kind_word(c), B.asset_class(c)
    by_score = lambda L: sorted([f for f in L if f.get("tier") in RATED], key=lambda f: (f.get("peer_rank") or 999, -(f.get("score") or 0)))
    waiting = lambda L: sorted([f for f in L if f.get("tier") not in RATED], key=lambda f: f["_name"].lower())
    R, single, debt = by_score(fs), c != "Sectoral/Thematic", fam == "Debt"
    f0, (h1, short), G = (R or fs)[0], finding(c, R), gap(R)
    ys = yard_short(f0)
    ag = "middle fund" if ys == "the middle fund" else "yardstick" if f0.get("bench_label") else "index"
    facts = [("Rated", f"{len(R)} of {len(fs)} funds"), ("Measured against", e(cap1(yard(f0))) if single else "The index for each theme")]
    m3, m5 = med([f.get("ret_3Y") for f in R]), med([f.get("max_drawdown_5y") for f in R])
    if m3 is not None:
        facts.append(("Middle fund, three years", pc(m3) + " a year"))
    if m5 is not None and not debt:
        facts.append(("Its deepest fall, five years", pc(abs(m5), 0)))
    top = K.opening(h1, W.RULE.get(c, ""), "finding", path, facts=facts, meta="Do you hold one? <a href=\"#funds\">Find it in the list</a>" if len(R) > 7 else "")
    para = "".join(f"<p>{t}</p>" for t in (*W.READ.get(c, ()), *record(c, R, fam)))
    s_for = K.aside("What this kind is for" if c in W.READ or not para else "What the record shows", para or f"<p>{'These funds are new as a category' if not R else 'There are few of these funds'}, so there is little record to read.</p>", f"Money that can stay {W.FOR.get(c) or W.FOR[fam]}. That is our rule of thumb, not a rule of SEBI’s.", "for")
    s_gap = ""
    if G and single:
        d = 2 if debt or c == "Arbitrage" else 1
        rows = [["The strongest fund", G["hi"]], ["The middle fund", G["mid"]], ["The weakest fund", G["lo"]]]
        if ag != "middle fund" and G["yard"]:
            rows.append([cap1(yard(f0)) if len(yard(f0)) < 34 else "The yardstick", G["yard"]])
            rows.sort(key=lambda z: -z[1])
        s_gap = K.wide(f"{diff_words(G)} between the strongest and the weakest", K.bars([(e(a), v, lakh(v, d)) for a, v in rows], next(i for i, z in enumerate(rows) if z[0] == "The strongest fund")),
                       "What ₹10 lakh became in three years. " + ("In funds like these the differences are small, and one bad day can undo them." if debt or c == "Arbitrage" else "The same kind of fund, the same rules, the same three years."), "gap")
    mid_note = " The middle fund is the kind’s middle return of each day, joined up. More or fewer than half the funds can be ahead of it." if debt and R else ""
    find = '<p class="fd-find" data-fd-find hidden><label><span class="vh">Type your fund’s name</span><input type="search" autocomplete="off" placeholder="Type your fund’s name"></label><output></output></p>' if len(fs) > 7 else ""
    if single:
        lst = (cat_table(R, ag, debt or c == "Arbitrage") if R else "") + unrated_fold(waiting(fs), not R)
        intro = "" if not R else "In order of our score, highest first." + (" The score is not the three-year return: recent months count for more." if fam == "Equity" and c != "Multi Cap" else "")
    else:
        th = []
        for g, L in groups:
            r = [f for f in L if f.get("tier") in RATED and ok(f.get("excess_3Y"))]
            one = {z["benchmark"] for z in r}
            th.append((f'<a href="#{B.slug(g)}">{e(cap1(theme(g)))}</a>', e(cap1(B.iname(r[0]["benchmark"]))) if len(one) == 1 else "Each its own index", str(sum(f.get("tier") in RATED for f in L)), f"{sum(f['excess_3Y'] > 0 for f in r)} of {len(r)}" if r else "–"))
        lst = K.table(["Theme", "Measured against", "Rated", "Ahead over three years"], th, num=(2, 3), cls="fd-th")
        intro = "Compare a fund only inside its own theme. The last group mixes many themes, so a place in it says less."
        for g, L in groups:
            lst += f'<h3 class="fd-g" id="{B.slug(g)}">{e(cap1(theme(g)))}</h3>{cat_table(by_score(L), "index", False)}{unrated_fold(waiting(L))}'
    if R and not any(f["tier"] == "A+" for f in R):
        intro += " No fund here clears the line for A+ this month. That happens, and the line does not move to fit."
    s_list = K.section(find + lst + (f'<p class="kt-fine">Regular plans, growth. Returns are a year, after each fund’s expenses, to {B.dmy(B.DATA_AS_OF)}. “Against” is points a year over three years, compared with {e(yard(f0)) if single else "the index for the theme"}. Deepest fall is over five years, or three where the fund is younger. Source: AMFI and NSE Indices. Different plans have a different expense structure. Past performance may or may not be sustained in future.{mid_note}</p>' if R else ""),
                       f"All {len(R)} rated funds" if len(R) > 2 else "The funds", intro, "funds")
    ap = apart(R, c) if single else ""
    s_ap = K.section(K.fold("The two funds, side by side", ap), "What separates the letters", "The middle A or A+ fund beside the middle C fund. Where the two columns are close, that is not what decided it.", "apart") if ap else ""
    s_fall = ""
    if not debt and c != "Arbitrage" and single and x.mid and (got := fall_line(x.mid, x.months, .10 if fam == "Equity" else .05, "Typical fund")):
        svg, big, ms, least = got
        a, lo, b, dp = max(big, key=lambda z: z[3])
        off, y = len(x.months) - len(ms), x.yard
        say = f" In the same months {ys.replace('its', 'the')} fell {pc(abs(y[off + lo] / y[off + a] - 1), 0)}." if y and y[off + a] and y[off + lo] and y[off + lo] < y[off + a] else ""
        back = f". It was back at its old high {b - a} months after it began" if b else ", and is not back yet"
        s_fall = K.wide("What a fall looked like", K.figure(svg, f"₹10 lakh in the typical {e(w)} fund since {D.mname(ms[0], True)}. Yellow is the time below an old high, in every fall of {least * 100:.0f}% or more.",
                                                            data=K.table(["Lowest in", "Fall", "Months down", "Months back"], [(D.mname(ms[l_], True), pc(d_, 0), str(l_ - a_), str(b_ - l_) if b_ else "not yet") for a_, l_, b_, d_ in big[::-1]], num=(1, 2, 3), fit=True))
                        + '<p class="kt-fine">Month-end prices of the funds open today, so falls inside a month were deeper, and funds that closed are missing.</p>', f"The deepest fall, to {D.mname(ms[lo], True)}, was {pc(dp, 0)}{back}.{say}", "falls")
    elif debt or c == "Arbitrage":
        w1 = [f["worst_day_3y"] for f in R if ok(f.get("worst_day_3y"))]
        if len(w1) >= 5 and min(w1) < -.0001:
            m = med([f.get("neg_months_3y") for f in R])
            s_fall = K.section(K.figures([(pc(med(w1), 2), "the worst single day in three years, in the middle fund"), (pc(min(w1), 2), "the worst single day in any fund here"), *([(f"{m * 36:.0f}" if m * 36 >= .5 else "0", "of the last 36 months ended in a loss, in the middle fund")] if m is not None else [])]),
                               "How bad were the bad days?", "", "falls")
    tb = tested(c)
    untested = '<p class="fd-p">These rules have not been tested month by month on past years, as the equity rules have. We began publishing letters for this kind in November 2026, and will show here how they did.</p>' if fam != "Equity" else '<p class="fd-p">There are too few of these funds in most past months to test the letters on them alone.</p>'
    s_rule = K.section(f'<div class="fd-rule"><div>{K.fold("What the score is made of", weights_ledger(c))}</div><div>{tb or untested}</div></div>', "How we score this kind",
                       "Each fund earns points by its place among the others. " + ("Its expense ratio is not one of the inputs, because every return here is already after it." if fam == "Equity" else "Its expense ratio is one of the inputs."), "score") if R else ""
    s_lim = K.aside("What the letter cannot tell you", '<ul class="kt-pts"><li>When you purchased the fund, what the tax would be, and what else you hold.</li>'
                    f"<li>What happens next. A letter describes the record up to {B.dmy(x.day)}.</li><li>Whether this kind of fund is right for the money. A fund can lead its kind and still be the wrong kind for a date you cannot move.</li></ul>", id="limits")
    body = top + s_for + s_gap + s_list + s_fall + s_rule + s_ap + s_lim + K.nexts(WORK, METHOD, ("/mutual-funds/", "Every kind of fund", "The other kinds, and all of them on one chart."))
    title = f"{cap1(w)} funds: {f'{len(R)} rated' if R else f'{len(fs)} funds'}, {D.MONL[int(x.day[5:7]) - 1]} {x.day[:4]}"
    dd = 2 if debt or c == "Arbitrage" else 1
    desc = f"{cap1(w)} funds after expenses. " + (f"Over three years: {short[0].lower() + short[1:]}. " if short else "") + (f"₹10 lakh became {lakh(G['lo'], dd)} in the weakest and {lakh(G['hi'], dd)} in the strongest." if G and single else W.RULE.get(c, ""))
    put(path, title, desc, body, [(cap1(w) + " funds", path)], "0.8", c in W.READ or path in RELEASE)
    return short


# ================================================================ the front page of the ratings
def hub(cats, by, shorts, x):
    allf = [f for c in cats for f in by[c]]
    R = [f for f in allf if f.get("tier") in RATED]
    eq = [f for f in R if B.asset_class(f["category"]) == "Equity" and ok(f.get("excess_3Y"))]
    n, ahead_n = {t: sum(f["tier"] == t for f in R) for t in RATED}, sum(f["excess_3Y"] > 0 for f in eq)
    find = ('<button class="find" type="button" data-srch><svg class="ic" aria-hidden="true" viewBox="0 0 256 256" fill="currentColor"><path d="M229.66,218.34l-50.07-50.06a88.11,88.11,0,1,0-11.31,11.31l50.06,50.07a8,8,0,0,0,11.32-11.32ZM40,112a72,72,0,1,1,72,72A72.08,72.08,0,0,1,40,112Z"/></svg>'
            '<span>Type your fund’s name</span></button><noscript><p>Open the kind of fund below. Yours is in its list.</p></noscript>')
    top = K.opening("Is the fund you hold doing its job?", "Type its name. You see how it stands now, how it has done over the years, and why, in figures you can check.", "question", "/mutual-funds/", actions=find,
                    facts=[("Funds we measure", f"{len(allf):,}"), ("With a long enough record to rate", str(len(R))), ("Equity funds ahead of their index over three years", f"{ahead_n} of {len(eq)}"), ("Letters last checked", B.dmy(x.day))])
    def said(k):
        L, m = [f for f in R if B.asset_class(f["category"]) == k and f["category"] != "Arbitrage" and ok(f.get("excess_3Y"))], sum(B.asset_class(c) == k for c in cats)
        return f"{m} kinds, by return over three years" if k == "Debt" else f"{m} kinds. {'Arbitrage aside, ' if k == 'Hybrid' else ''}{sum(f['excess_3Y'] > 0 for f in L)} of {len(L)} funds are ahead of their {'index' if k == 'Equity' else 'yardstick'}"
    kinds = K.section(K.answers([(h, [(f"/mutual-funds/{B.slug(c)}/", cap1(kind_word(c)), shorts.get(c) or f"{len(by[c])} fund{'s' if len(by[c]) != 1 else ''}") for c in cats if B.asset_class(c) == k],
                                  said(k)) for k, h in (("Equity", "Shares, for money you can leave for years"), ("Hybrid", "A mix: shares with bonds or gold, or shares that are hedged"), ("Debt", "Lending, for money with a date on it"))]),
                      "Or open its kind", "Beside each, how it did over three years. Bonds have no single index, so there it is the lowest and the highest return.", "kinds", "plain", "fd-kinds")
    rows, G3 = [], {"Equity": "Shares", "Hybrid": "A mix", "Debt": "Lending"}
    for f in R:
        if ok(f.get("max_drawdown_3y"), f.get("excess_3Y")):
            rows.append(dict(name=split_name(f["_name"])[0], url=f["_url"], tier=f["tier"], group=G3[B.asset_class(f["category"])], kind=cap1(kind_word(f["category"])), x=abs(f["max_drawdown_3y"]) * 100,
                             y=tuple(f[k] * 100 if ok(f.get(k)) else None for k in ("excess_3Y", "excess_1Y", "excess_5Y"))))
    rows.sort(key=lambda r: (list(G3.values()).index(r["group"]), r["kind"], r["name"].lower()))
    chart = K.wide("Every rated fund, on one chart", K.scatter(rows, ("Deepest fall in three years", "%"), [("3 years", "ahead of its yardstick, points a year"), ("1 year", "ahead of its yardstick, points"), ("5 years", "ahead of its yardstick, points a year")], "its yardstick",
                                                               note=f"{len(rows)} funds, after expenses, to {B.dmy(B.DATA_AS_OF)}. Each is measured against its own yardstick: its index, a mix of the Nifty 50 and bond funds, or the middle fund of its kind. An open ring lies beyond the edge of the chart. Funds that closed are missing, which flatters the picture. Past performance may or may not be sustained in future."),
                   "Each dot is a fund. Above the line, it beat its yardstick. Further right, it fell deeper on the way.", "chart")
    T = RESULT["windows"]
    letters = K.section(K.table(["Letter", "Funds", "2020 to 2025", "2018 to 2020"],
                                [(f"{tier_mark(t)}<small>{w}</small>", str(n[t]), f"{T['post'][t] * 100:.0f}", f"{T['pre'][t] * 100:.0f}") for t, w in
                                 (("A+", "Among the leaders of its kind on what we measure"), ("A", "Ahead of most of its kind"), ("B", "In the middle, or held there for a reason its page gives"), ("C", "Behind most of its kind on what we measure"))]
                                + [(("Any letter", str(len(R)), f"{T['post']['all'] * 100:.0f}", f"{T['pre']['all'] * 100:.0f}"), "tot")], num=(1, 2, 3), fit=True, cls="fd-let",
                                note="The last two columns are our own test, on Regular plans of equity funds: of every 100 ratings in those years, how many were ahead of their index a year later. In the earlier years the letters below A+ hardly told funds apart. The hybrid and debt rules have no such test yet. <a href=\"/method/#results\">Every year of the test</a>"),
                        "What the letters mean", "A fund is compared only with funds of its own kind, by the same rules for every fund house.", "letters")
    sp = [(kind_word(c), g) for c in W.READ if c in by and (g := gap([f for f in by[c] if f.get("tier") in RATED]))]
    sp.sort(key=lambda r: r[1]["lo"] - r[1]["hi"])
    gaps = K.wide("The strongest and the weakest, in rupees", K.fold(f"All {len(sp)}, from {e(sp[0][0])} at {diff_words(sp[0][1])} to {e(sp[-1][0])} at {diff_words(sp[-1][1])}", K.bars([(cap1(e(w)), g["hi"] - g["lo"], diff_words(g)) for w, g in sp], 0)) + '<p class="kt-fine">₹10 lakh for three years, rated funds only, after the funds’ expenses, before your tax and any exit load. No one could have known the order three years ago.</p>',
                  f"How far apart ₹10 lakh ended after three years, inside one kind. Among {e(sp[0][0])} funds the strongest made {lakh(sp[0][1]['hi'])} of it and the weakest {lakh(sp[0][1]['lo'])}.", "gap") if sp else ""
    ch, month = x.changes, ""
    if ch:
        rk = {t: i for i, t in enumerate(RATED)}
        up, dn = sum(rk[r[2]] < rk[r[1]] for r in ch["rows"]), sum(rk[r[2]] > rk[r[1]] for r in ch["rows"])
        neq = sum(B.asset_class(r[0]["category"]) == "Equity" for r in ch["rows"])
        lst = lambda L: '<ul class="nl fd-ch">' + "".join(f'<li><a href="{f["_url"]}">{e(split_name(f["_name"])[0])}<small>{cap1(e(kind_word(f["category"])))}</small></a><span>{a} to {b}</span></li>' for f, a, b in L) + "</ul>"
        into, out = [r for r in ch["rows"] if r[2] == "A+"], [r for r in ch["rows"] if r[1] == "A+"]
        rest = sorted([r for r in ch["rows"] if "A+" not in r[1:]], key=lambda r: (cats.index(r[0]["category"]), rk[r[2]], r[0]["_name"].lower()))
        fold = K.more(f"The {len(rest)} changes between A, B and C", '<table class="lt fd-lt"><thead><tr><th scope="col">Fund</th><th scope="col" class="t ph">Kind</th><th scope="col">Was</th><th scope="col">Now</th></tr></thead><tbody>' + "".join(f'<tr><th scope="row"><a href="{f["_url"]}">{e(split_name(f["_name"])[0])}</a></th><td class="t ph">{cap1(e(kind_word(f["category"])))}</td><td>{a}</td><td>{tier_mark(b)}</td></tr>' for f, a, b in rest) + "</tbody></table>")
        k = min(6, len(into) or 6, len(out) or 6)                       # as many on one side as on the other; the rest is folded
        for L in (into, out):
            L.sort(key=lambda r: -(r[0].get("aum_cr") or 0))
        rest2 = lambda L, w: K.more(f"The other {len(L) - k} {w}", lst(L[k:]).replace("nl fd-ch", "nl two fd-ch")) if len(L) > k else ""
        month = (K.pair((f"Into A+: {len(into)}", K.fold("The largest of them", lst(into[:k]))), (f"Out of A+: {len(out)}", K.fold("The largest of them", lst(out[:k]))), f"What changed in {D.MONL[int(ch['month'][5:]) - 1]}",
                        f"On {B.dmy(ch['day'])}, {len(ch['rows'])} of {ch['both']} funds changed letter: {up} up, {dn} down. {neq} were equity funds, whose letters move often because recent months count for more. The largest funds stand first.", "changes")
                 + f'<div class="wrap fd-rest">{rest2(into, "into A+")}{rest2(out, "out of A+")}{fold}<p class="kt-fine">The reason for each equity fund’s change is on its own page. Letters are checked once a month, on the 16th, when the fund houses’ portfolios are in, and are live by the 20th.</p></div>')
    body = top + kinds + chart + letters + gaps + month + K.nexts(WORK, METHOD, REVIEW)
    put("/mutual-funds/", "Mutual fund ratings: find yours, see why", f"{len(R)} equity, hybrid and debt funds rated after expenses, each against its own yardstick and its own kind. {ahead_n} of {len(eq)} equity funds beat their index over 3 years.", body, [], "0.9", True)


def same_day(f, bench):
    """Some fund houses publish a day late. The lead shown then ends the index on the fund's own last price day, as the fund's chart
    does; the letters are the engine's and are not touched."""
    d0, d1, ix = str(f.get("nav_date") or "")[:10], str(B.DATA_AS_OF)[:10], f.get("benchmark")
    if not d0 or d0 >= d1 or yard_short(f) == "the middle fund" or f["category"] in D.C.HYBRID_COMPOSITE or f["category"] == "Arbitrage" or not (v := daily(bench[0].get(ix), bench[1].get(ix))):
        return
    k = (lambda t: [z for q, z in v if q <= date.fromisoformat(t)][-1])
    k = k(d0) / k(d1)
    for h, n in (("1M", 1), ("3M", 1), ("6M", 1), ("1Y", 1), ("3Y", 3), ("5Y", 5)):
        r, x = f.get("ret_" + h), f.get("excess_" + h)
        if ok(r, x):
            f["excess_" + h] = r - ((1 + r - x) * k ** (1 / n) - 1)


# ================================================================ all of it
def build(b, urls):
    global B, URLS, RELEASE, RESULT
    B, URLS = b, urls
    RELEASE = set(json.loads((B.S / "index_release.json").read_text(encoding="utf-8"))["pages"])
    RESULT = json.loads((B.S / "method_results.json").read_text(encoding="utf-8"))
    urls[:] = [u for u in urls if not u[0].startswith("/mutual-funds/")]       # the old pages at these addresses are replaced one for one
    by = {}
    for f in B.FUNDS:
        by.setdefault(f["category"], []).append(f)
    cats = sorted(by, key=lambda c: (W.ORDER.index(c) if c in W.ORDER else 99, c))
    months, nav, tri = D.series(B.S / "data")
    rated = lambda c: [f for f in by.get(c, []) if f.get("tier") in RATED]
    series = lambda L: [nav[f["code"]] for f in L if f["code"] in nav]
    bond, liquid = D.middle(series(rated("Corporate Bond") + rated("Banking & PSU"))), D.middle(series(rated("Liquid")))
    base, ch, shorts = Ctx(), D.changes(B.FUNDS), {}
    base.tri, base.navs, base.recent, base.sent, base.bench = tri, nav, {}, set(), [saved(n).get("tri", {}) for n in ("bench", "recent-bench")]
    for f in B.FUNDS:
        same_day(f, base.bench)
    base.P, base.Q, base.months, base.changes = D.places(), D.parts(), months, ch
    base.was, base.day, base.day_before = (ch["was"], ch["day"], ch["day_before"]) if ch else ({}, str(B.DATA_AS_OF), "")

    def yard_line(f, mid):
        if f["category"] in D.C.HYBRID_COMPOSITE:
            w, k = D.C.HYBRID_COMPOSITE[f["category"]]
            return D.blend(tri["NIFTY 50"], bond if k == "bond" else liquid, w)
        return mid if yard_short(f) == "the middle fund" or f["category"] == "Arbitrage" else tri.get(f["benchmark"])
    for c in cats:
        gr = {}
        for f in by[c]:
            gr.setdefault(f.get("peer_group") or c, []).append(f)
        groups = sorted(gr.items(), key=lambda z: ("Other" in z[0], -len(z[1])))
        x = Ctx()
        x.__dict__.update(base.__dict__)
        x.mid = D.middle(series(rated(c)))
        x.yard = yard_line((rated(c) or by[c])[0], x.mid)
        shorts[c] = category_page(c, by[c], groups, x)
        for g, L in groups:
            x.peers = sorted([f for f in L if f.get("tier") in RATED], key=lambda f: (f.get("peer_rank") or 999, -(f.get("score") or 0)))
            x.mid = D.middle(series(x.peers))
            yv = [yearly(v, months) for v in series(x.peers)]
            x.years = {y: med([z.get(y) for z in yv]) for y in {k for z in yv for k in z}}
            x.all = L
            for f in L:
                x.nav, x.hold, x.hist = nav.get(f["code"]), B.HOLD.get(f.get("pair_key")) or [], B.HISTORY.get(str(f["code"])) or []
                x.yard = yard_line(f, x.mid)
                fund_page(f, x)
    hub(cats, by, shorts, base)
