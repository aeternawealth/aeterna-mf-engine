"""What the fund ratings pages and /method/ share: the weights as the engine uses them, a fund's own ledger, this month's
letter changes, and falls worked out from month-end prices. It reads the engine's files and rules and changes none of them."""
import csv
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from engine import config as C  # noqa: E402
from rebalance.config import TAX  # noqa: E402,F401

RATED = ("A+", "A", "B", "C")
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONL = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# ---------------------------------------------------------------- the inputs in plain words. key: (in a table, inside a sentence)
SAY = {
    "mom_1m": ("Lead over the index, last month", "its lead over the index in the last month"),
    "mom_3m": ("Lead over the index, last 3 months", "its lead over the index in the last three months"),
    "mom_6m": ("Lead over the index, last 6 months", "its lead over the index in the last six months"),
    "mom_12m": ("Lead over the index, last 12 months", "its lead over the index in the last twelve months"),
    "upside_capture_3y": ("Share of the market’s rises it kept, 3 years", "how much of the market’s rises it kept"),
    "downside_capture_3y": ("Share of the market’s falls it took, 3 years", "how much of the market’s falls it took"),
    "capture_ratio_3y": ("Rises kept against falls taken, 3 years", "the rises it kept against the falls it took"),
    "info_ratio_3y": ("Steadiness of its lead, 3 years", "how steady its lead was"),
    "beta_3y": ("How strongly it moves with the market, 3 years", "how strongly it moves with the market"),
    "tracking_err_3y": ("How far it strays from the index, 3 years", "how far it strays from the index"),
    "max_drawdown_3y": ("Deepest fall, 3 years", "its deepest fall"),
    "age_years": ("Age (younger scores higher)", "its age, where younger scores higher"),
    "style_small": ("Lean towards small companies", "its lean towards small companies"),
    "style_mid": ("Lean towards mid-sized companies", "its lean towards mid-sized companies"),
    "-style_mid": ("Lean away from mid-sized companies", "its lean away from mid-sized companies"),
    "-style_n50": ("Lean away from the 50 largest companies", "its lean away from the 50 largest companies"),
    "style_val": ("Lean towards lower-priced shares", "its lean towards lower-priced shares"),
    "style_qual": ("Lean towards steady, profitable companies", "its lean towards steady, profitable companies"),
    "roll3y_excess_median": ("Lead in the middle three-year period", "its lead in the middle three-year period"),
    "roll3y_hit_rate": ("Share of three-year periods ahead", "the share of three-year periods it was ahead"),
    "roll1y_excess_median": ("Lead in the middle one-year period", "its lead in the middle one-year period"),
    "roll1y_hit_rate": ("Share of one-year periods ahead", "the share of one-year periods it was ahead"),
    "excess_cagr_3y": ("Lead over three years", "its lead over three years"),
    "vol_3y": ("How little the price moves about, 3 years", "how much its price moves about"),
    "neg_months_3y": ("How few months ended in a loss, 3 years", "how few of its months ended in a loss"),
    "worst_day_3y": ("Worst single day, 3 years", "its worst single day"),
    "ter": ("Expense ratio (lower scores higher)", "its expense ratio"),
    "ter_base": ("Base expense ratio (lower scores higher)", "its expense ratio"),
    "aum_size": ("Size of the fund", "its size"),
}
# the parts of a hybrid, arbitrage or debt score: (in a table, inside a sentence)
PART = {"Return": ("Return", "its return"), "Protection": ("Holding up when markets fall", "how it held up when markets fell"), "Consistency": ("Steadiness", "its steadiness"),
        "Cost": ("Expense ratio", "its expense ratio"), "Size": ("Size of the fund", "its size"), "Credit": ("Bad days and falls", "how it held up on bad days")}


def say(key, higher=True, form=0):
    return SAY.get(key if higher else "-" + key, SAY.get(key, (key, key)))[form]


def proto(cat):
    """{input: (part, weight, higher is better)}, as the engine applies it to this category today"""
    return C.protocol_for("Value" if cat == "Value / Contra" else cat)[1]


def family(cat):
    """equity, hybrid, arbitrage or debt: the four sets of rules"""
    if cat == "Arbitrage":
        return "arbitrage"
    return C.ASSET_CLASS.get(cat, "Equity").lower() if isinstance(C.ASSET_CLASS, dict) and cat in C.ASSET_CLASS else "equity"


def rules(cat, mode="normal"):
    """[(input, weight, higher is better)], biggest first, adding up to 100. After a market fall: half and half."""
    def scaled(p):
        t = sum(w for _, w, _ in p.values())
        return {k: (w * 100 / t, h) for k, (_, w, h) in p.items()}
    w = scaled(proto(cat))
    if mode == "after a fall":
        r = scaled(C.v7_rebound(cat))
        w = {k: (w.get(k, (0, True))[0] / 2 + r.get(k, (0, True))[0] / 2, (w.get(k) or r[k])[1]) for k in [*w, *(k for k in r if k not in w)]}
    return [(k, v, h) for k, (v, h) in w.items()]


def views(cat):
    """multi cap: three separate placings, averaged"""
    return C.V8_ENSEMBLE.get(cat)


# ---------------------------------------------------------------- figures the engine wrote
def num(v):
    try:
        x = float(v)
        return x if x == x else None
    except (TypeError, ValueError):
        return None


def launched():
    """{code: launch date} from AMFI's scheme file"""
    if not launched.got:
        import datetime
        with open(ROOT / "data" / "raw" / "SchemeData.csv", encoding="utf-8", errors="replace") as fh:
            for r in csv.DictReader(fh):
                try:
                    launched.got[int(r["Code"])] = datetime.datetime.strptime(r["Launch Date"].strip(), "%d-%b-%Y").date()
                except (ValueError, AttributeError):
                    continue
    return launched.got


launched.got = {}


def places():
    """{code: {input: percentile in its group}} at the latest rating, equity only"""
    p = ROOT / "outputs" / "rating_history.csv.gz"
    if not p.exists():
        return {}
    out, last = {}, ""
    with gzip.open(p, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["month"] < last:
                continue
            if r["month"] > last:
                out, last = {}, r["month"]
            out[int(float(r["code"]))] = {k[2:]: num(v) for k, v in r.items() if k.startswith("p_") and num(v) is not None}
    return out


def parts():
    """{code: {part: 0 to 100}} at the latest rating"""
    p = ROOT / "outputs" / "ratings_snapshot.csv"
    if not p.exists():
        return {}
    with open(p, encoding="utf-8") as fh:
        return {int(float(r["code"])): {k[7:]: num(v) for k, v in r.items() if k.startswith("pillar_") and num(v) is not None} for r in csv.DictReader(fh)}


def place(p, key, code, peers):
    """(place, joint, how many) of a fund on one input, counted among its own group"""
    vals = [p[x][key] for x in peers if key in p.get(x, {})]
    me = p.get(code, {}).get(key)
    if me is None:
        return None
    return 1 + sum(v > me + 1e-6 for v in vals), sum(abs(v - me) <= 1e-6 for v in vals) > 1, len(vals)


def ledger(f, peers, P, PART_):
    """How this fund's score was reached. {"kind": "inputs"|"views"|"parts", "rows": [...], "adds": bool}
    inputs: (label, sentence form, (place, joint, n), points, out of). views: (label, place). parts: (label, sentence form, 0-100, weight).
    adds: the points add up to the published score within 0.2; where they do not, the page must not print points."""
    cat, code, codes = f["category"], f["code"], [x["code"] for x in peers]
    if family(cat) == "equity":
        mine = P.get(code)
        if not mine:
            return None
        if views(cat) and f.get("market_mode") != "after a fall":
            rows, tot = [], 0
            for nm, v in zip(("Recent lead and rises kept", "Holding up when markets fall", "Quality of what it owns, and rises against falls"), views(cat)):
                sc = {}
                for x in codes:
                    got = [(P[x][k], w) for k, (_, w, _) in v.items() if k in P.get(x, {})]
                    if got:
                        sc[x] = round(sum(a * w for a, w in got) / sum(w for _, w in got), 1)
                if code not in sc:
                    return None
                up, eq = sum(s > sc[code] for s in sc.values()), sum(s == sc[code] for s in sc.values())
                tot += 100 * (len(sc) - up - (eq - 1) / 2 - .5) / len(sc)
                rows.append((nm, (up + 1, eq > 1, len(sc))))
            return {"kind": "views", "rows": rows, "adds": abs(tot / 3 - f["score"]) <= .2}
        got = [(k, w, h) for k, w, h in rules(cat, f.get("market_mode") or "normal") if k in mine]
        if not got:
            return None
        t = sum(w for _, w, _ in got)
        rows = [(say(k, h), say(k, h, 1), place(P, k, code, codes), mine[k] * w / t, w * 100 / t, k) for k, w, h in got]
        return {"kind": "inputs", "rows": rows, "adds": abs(sum(r[3] for r in rows) - f["score"]) <= .2, "full": len(got) == len(rules(cat, f.get("market_mode") or "normal"))}
    mine, w = PART_.get(code) or {}, {}
    for part, x, _ in proto(cat).values():
        w[part] = w.get(part, 0) + x
    got = [(p, x) for p, x in w.items() if p in mine]
    if not got:
        return None
    t = sum(x for _, x in got)
    rows = [(*PART.get(p, (p, p.lower())), mine[p], x * 100 / t, p) for p, x in got]
    return {"kind": "parts", "rows": rows, "adds": abs(sum(r[2] * r[3] / 100 for r in rows) - f["score"]) <= .2}


# ---------------------------------------------------------------- what changed since the last rating
def changes(funds):
    """{"month", "before", "both", "rows": [(fund, was, now)]} from the two latest monthly runs; funds: today's list, so a letter shown here is the letter shown there"""
    runs = sorted(p for p in (ROOT / "outputs").glob("20??-??") if (p / "rankings.csv").exists())
    if len(runs) < 2:
        return None

    def letters(p):
        with open(p / "rankings.csv", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        return {int(float(r["code"])): r["tier"] for r in rows if r.get("tier") in RATED}, (rows[0].get("as_of") or "")[:10] if rows else ""
    (was, before), (_, day), by = letters(runs[-2]), letters(runs[-1]), {f["code"]: f for f in funds if f.get("tier") in RATED}
    both = [c for c in by if c in was]
    rows = [(by[c], was[c], by[c]["tier"]) for c in both if was[c] != by[c]["tier"]]
    return {"month": runs[-1].name, "before": runs[-2].name, "day": day, "day_before": before, "both": len(both), "rows": rows, "was": was}


_BAND = {"top 10%": "top tenth", "bottom 10%": "bottom tenth"}
_WHY = [
    (r"its score went from \d+ to \d+(?: \([^)]*\))?;? ?", ""),
    (r"its category['’]s index fell below its 200-day average, so the after-a-fall criteria now count for half the score", "the market had fallen below its 200-day average, so half the score looked at which funds recover first"),
    (r"its category['’]s index is back above its 200-day average, so the normal criteria apply again", "the market was back above its 200-day average, so the usual measures applied again"),
    (r"a red flag was raised: recent underperformance", "it had trailed its index over the year"), (r"the red flag 'recent underperformance' cleared", "it no longer trailed its index over the year"),
    (r"a red flag was raised: persistent underperformance", "it had trailed its index in most three-year periods"), (r"the red flag 'persistent underperformance' cleared", "it no longer trailed its index in most three-year periods"),
    (r"a red flag was raised: falls more without extra return", "it was falling more than its index without being paid for it"), (r"the red flag 'falls more without extra return' cleared", "it was again being paid for the falls it took"),
    (r"a red flag was raised: deeper falls than peers", "its falls were much deeper than its group’s"), (r"the red flag 'deeper falls than peers' cleared", "its falls were again in line with its group’s"),
    (r"a red flag was raised: portfolio outside SEBI limits", "its portfolio had been outside SEBI’s limits for its category"), (r"the red flag 'portfolio outside SEBI limits' cleared", "its portfolio was back inside SEBI’s limits"),
    (r"a red flag was raised: close to its index", "it held close to what the index holds"), (r"the red flag 'close to its index' cleared", "it no longer held close to what the index holds"),
    (r"a red flag was raised: recent recovery not yet proven", "its recovery was still short"), (r"the red flag 'recent recovery not yet proven' cleared", "its recovery had lasted"),
    (r"(\d+)-month and (\d+)-month returns over the index", r"lead over the index in the last \1 and \2 months"), (r"\b1-month return over the index", "lead over the index in the last month"),
    (r"(\d+)-month return over the index", r"lead over the index in the last \1 months"), (r"share of market rises captured", "share of the market’s rises"), (r"rises captured against falls taken", "rises kept against falls taken"),
    (r"share of market falls taken", "place on the market’s falls it took"), (r"tilt towards small caps", "lean towards small companies"), (r"tilt towards mid caps", "lean towards mid-sized companies"), (r"tilt towards the Nifty 50", "lean away from the 50 largest companies"),
    (r"tilt towards value stocks", "lean towards lower-priced shares"), (r"tilt towards quality stocks", "lean towards steady, profitable companies"), (r"tracking error", "distance from the index"), (r"\bits beta\b", "its movement with the market"), (r"information ratio", "steadiness of its lead"),
    (r"its age ", "its place by age "), (r"the top 10%", "the top tenth"), (r"the bottom 10%", "the bottom tenth"), (r"rated for the first time: it now has enough history", "it now had enough history to be rated"),
]


_RUNG = ["the bottom 10%", "the bottom quarter", "the lower half", "the upper half", "the top quarter", "the top 10%"]


def way(p):
    """which way one part of the engine's note points: 1 up, -1 down, 0 neither (a change of the rules after a market fall)"""
    if m := re.search(r"moved from (the .+?) to (the .+?) of the group", p):
        a, b = _RUNG.index(m[1]), _RUNG.index(m[2])
        return (b > a) - (b < a)
    return 1 if re.search(r" rose within |red flag '.*' cleared", p) else -1 if re.search(r" slipped within |red flag was raised", p) else 0


def reason(t, up):
    """The engine's note on why a letter moved, in the words of these pages. Only what moved the same way as the letter is a reason;
    when nothing did, the others moved. "" when there is no note."""
    if not t:
        return ""
    t = "; ".join(p for p in t.strip().rstrip(".").split("; ") if way(p) in (0, 1 if up else -1))
    if re.fullmatch(r"(?i)its score went from \d+ to \d+(?: \([^)]*\))?|", t):
        return f"Other funds of its kind {'fell behind it' if up else 'moved ahead of it'}."
    s = t.strip().rstrip(".")
    s = s[0].lower() + s[1:]
    for a, b in _WHY:
        s = re.sub(a, b, s, flags=re.I)
    s = s.strip(" ;")
    if not s or re.search(r"red flag|criteria|capped|held back", s):
        return "" if not s or "red flag" in s or "criteria" in s else s[0].upper() + s[1:] + "."
    return ". ".join(x[0].upper() + x[1:] for x in s.split("; ") if x) + "."


# ---------------------------------------------------------------- month-end prices
def mname(m, long=False):
    return f"{(MONL if long else MON)[int(m[5:7]) - 1]} {m[:4]}"


def series(data_dir):
    """(months, {code: [month-end values]}, {index: [values]}), all on the same months; the last value is the latest one"""
    d = json.loads((data_dir / "series" / "bench.json").read_text(encoding="utf-8"))
    months, tri, nav = d["months"], d["tri"], {}
    for p in sorted((data_dir / "series").glob("*.json")):
        s = json.loads(p.read_text(encoding="utf-8"))
        if "months" not in s or "nav" not in s:
            continue
        pos = {m: i for i, m in enumerate(s["months"])}
        for c, v in s["nav"].items():
            nav[int(c)] = v if s["months"] == months else [v[pos[m]] if m in pos else None for m in months]
    end = data_dir / "series" / "last.json"
    if end.exists():                       # the month so far, up to the date the returns run to
        z = json.loads(end.read_text(encoding="utf-8"))
        if z["as_of"][:7] > months[-1]:
            months = [*months, z["as_of"][:7]]
            nav = {c: [*v, (z["nav"].get(str(c)) or [0, None])[1]] for c, v in nav.items()}
            tri = {k: [*v, (z["tri"].get(k) or [0, None])[1]] for k, v in tri.items()}
    return months, nav, tri


def middle(rows, least=5):
    """the typical fund: the middle fund's return each month, joined up"""
    n = max((len(r) for r in rows), default=0)
    out, v = [None] * n, None
    for i in range(1, n):
        g = sorted(r[i] / r[i - 1] for r in rows if r[i] and r[i - 1])
        if len(g) < least:
            continue
        if v is None:
            v, out[i - 1] = 100.0, 100.0
        v *= (g[len(g) // 2] + g[(len(g) - 1) // 2]) / 2
        out[i] = v
    return out


def blend(a, b, w):
    """a mix of two series, brought back to its shares every month"""
    out, v = [None] * len(a), None
    for i in range(1, len(a)):
        if not (a[i] and a[i - 1] and b[i] and b[i - 1]):
            continue
        if v is None:
            v, out[i - 1] = 100.0, 100.0
        v *= w * a[i] / a[i - 1] + (1 - w) * b[i] / b[i - 1]
        out[i] = v
    return out


def falls(v, least=.10):
    """[(top, low, back or None, depth)] by position: every fall of at least `least` from a month-end high"""
    out, top, low = [], None, None
    for i, x in enumerate(v):
        if x is None:
            continue
        if top is None or x >= v[top]:
            if low is not None and 1 - v[low] / v[top] >= least:
                out.append((top, low, i, 1 - v[low] / v[top]))
            top, low = i, None
        elif low is None or x < v[low]:
            low = i
    if low is not None and 1 - v[low] / v[top] >= least:
        out.append((top, low, None, 1 - v[low] / v[top]))
    return out


def rate(v, n):
    """a year, over the last n months"""
    v = [x for x in v]
    return (v[-1] / v[-1 - n]) ** (12 / n) - 1 if len(v) > n and v[-1] and v[-1 - n] else None
