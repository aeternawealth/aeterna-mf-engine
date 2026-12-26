"""Works out every figure of our own printed in the know-how section (site/sections/learn.py) and writes site/data/knowhow.json.

    python tools/knowhow_figures.py            works them out and writes the file
    python tools/knowhow_figures.py --check    works them out and says what no longer agrees with the file

Frozen at END, so a printed figure cannot move under the words around it. To renew: change END, run, read every guide again.
Sources in the repo: audit/live (month-end NAVs, ratings as they stood each month), site/data/series (debt funds),
site/data/holdings.json (portfolios of HOLD), site/data/pms.json (APMI),
data/fund_facts/fund_facts.json (exit loads as filed with AMFI; the counts are kept as they are when that file is absent or newer). Growth option, Regular plans, so after the fund's
expenses and before the investor's tax and exit load. "Typical" is the middle fund's return each month, joined up."""
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site/data/knowhow.json"
LIVE, SITE = ROOT / "audit/live", ROOT / "site/data"
END, HOLD = "2026-11", "2026-11"
LIQUID_0 = .006                              # the liquid series begins at the end of January 2008; that one month is assumed
KINDS = ["Large Cap", "Large & Mid Cap", "Mid Cap", "Small Cap", "Flexi Cap", "Multi Cap", "Focused", "ELSS", "Value / Contra", "Dividend Yield"]
EXAMPLE = 112098          # the fund drawn on "Your fund is behind": four years in the lower half, and rated A+ by us in December 2026
SIDE = (100376, 106821, 110599, 111709)      # closed or side options of a scheme, not the plan people hold
END_P = pd.Period(END, "M")


def r(x, n=4):
    return round(float(x), n)


def load():
    nav = pd.read_csv(LIVE / "nav_me.csv.gz", index_col=0, parse_dates=True)
    nav.index, nav.columns = nav.index.to_period("M"), nav.columns.astype(int)
    f = pd.read_csv(LIVE / "funds.csv").set_index("code")
    f["cat"] = f.category.replace({"Value": "Value / Contra", "Contra": "Value / Contra"})
    eq = f[(f.plan_type == "Regular") & f.cat.isin(KINDS) & f.index.isin(nav.columns) & ~f.index.isin(SIDE)]
    return nav.loc[:END, eq.index], eq


def regular():
    return {str(x["code"]) for x in json.loads((SITE / "funds.json").read_text()) if x["plan_type"] == "Regular"}


def series(kind, codes):
    d = json.loads((SITE / f"series/{kind}.json").read_text())
    n = pd.DataFrame(d["nav"], index=pd.PeriodIndex(d["months"], freq="M")).astype(float).loc[:END]
    return n[[c for c in n if c in codes]]


# ---------------------------------------------------------------- equity funds
def held(nav):
    """money put in once, every fund, every start month: how it stood after 1 to 10 years"""
    out = {}
    for y in (1, 3, 5, 7, 10):
        n, v = 12 * y, []
        for c in nav:
            s = nav[c].dropna().values
            v.append((s[n:] / s[:-n]) ** (1 / y) - 1 if len(s) > n else [])
        a = np.concatenate(v)
        out[y] = dict(n=len(a), below=r((a < 0).mean()), under7=r((a < .07).mean()), tenth=r(np.quantile(a, .1)), mid=r(np.median(a)))
    return out


def decade(nav, eq):
    """the funds that finished ten years in the top quarter of their kind: how many of the ten years they spent in the lower half"""
    ends = [END_P - 12 * i for i in range(10, -1, -1)]
    years, quarter, eg = [], 0, None
    for c, g in eq.groupby("cat"):
        X = nav[g.index]
        a = (X.loc[END_P] / X.loc[END_P - 120]).dropna()
        if len(a) < 8:
            continue
        place = X.loc[ends, a.index].pct_change(fill_method=None).iloc[1:].rank(axis=1, ascending=False)
        n = place.notna().sum(axis=1)
        for k in a.index[a.rank(ascending=False) <= np.ceil(len(a) / 4)]:
            p = place[k] / n
            years.append(int((p > .5).sum()))
            quarter += int((p > .75).any())
            if k == EXAMPLE:
                eg = dict(kind=c, end=int(a.rank(ascending=False)[k]), of=len(a), places=[int(x) for x in place[k]], n=[int(x) for x in n], from_=[str(e) for e in ends])
    return dict(funds=len(years), years={i: years.count(i) for i in range(0, 11)}, mid=int(np.median(years)), two=sum(1 for y in years if y >= 2), quarter=quarter, example=eg)


def after_bad(nav, eq, since="2015-01"):
    """funds in the bottom quarter of their kind over a year: how many were in the top half over the next"""
    hit = tot = 0
    for _, g in eq.groupby("cat"):
        X = nav[g.index]
        p, q, n = (X / X.shift(12)).rank(axis=1, pct=True, ascending=False), (X.shift(-12) / X).rank(axis=1, pct=True, ascending=False), X.notna().sum(axis=1)
        for t in p.loc[since:].index:
            if n[t] >= 10 and t + 12 <= END_P:
                w = pd.DataFrame({"p": p.loc[t], "q": q.loc[t]}).dropna()
                w = w[w.p > .75]
                hit, tot = hit + int((w.q <= .5).sum()), tot + len(w)
    return dict(n=tot, top=r(hit / tot))


def rated(nav, eq, since="2020-04"):
    """the next twelve months of a fund we would have rated A+ or C, and of last year's first-placed fund: share that finished in the top half of its kind"""
    x = pd.read_csv(LIVE / "rated_v8.csv.gz", low_memory=False)
    x = x[(x.plan_type == "Regular") & x.code.isin(eq.index)].copy()
    x["cat"], x["t"] = x.code.map(eq.cat), pd.PeriodIndex(x.month, freq="M")
    f12 = nav.shift(-12) / nav
    x["f"] = [f12.at[t, c] if t in f12.index else np.nan for t, c in zip(x.t, x.code)]
    x = x.dropna(subset=["f"])
    g = x.groupby(["t", "cat"])
    x["place"], x["last"], x["n"] = g.f.rank(pct=True, ascending=False), g.mom_12m.rank(ascending=False), g.f.transform("size")
    x = x[(x.n >= 10) & (x.t >= since)]
    top = lambda w: r((w.place <= .5).mean())
    return dict(first=top(x[x["last"] == 1]), ap=top(x[x.tier == "A+"]), a=top(x[x.tier == "A"]), b=top(x[x.tier == "B"]), c=top(x[x.tier == "C"]), from_=str(x.t.min()), to=str(x.t.max() + 12), n=int((x.tier == "A+").sum()))


def typical(nav):
    return nav.pct_change(fill_method=None).loc["2006-05":].median(axis=1)


def falls(nav, eq, m):
    p = pd.concat([pd.Series([1.0], index=[m.index[0] - 1]), (1 + m).cumprod()]) * 100
    out = dict(start=str(p.index[0]), values=[round(v, 2) for v in p], months=[str(t) for t in p.index])
    # 10,000 a month from the month after the top of December 2007 until the typical fund was back there
    T = m.loc["2008-01":"2010-10"]
    v, low, paid_low = 0, 0, 0
    for i, x in enumerate(T, 1):
        v = (v + 10000) * (1 + x)
        if str(T.index[i - 1]) == "2009-02":
            low, paid_low = v, 10000 * i
    out["sip"] = dict(paid=10000 * len(T), worth=round(v), low=round(low), paid_low=paid_low, months=len(T))
    # those who left at the bottom and came back a year later
    y = (1 + m.loc["2009-03":"2010-02"]).prod() - 1
    out["year_after"] = r(y)
    back = {}
    for c, (a, b) in {"2008": ("2007-12", "2009-03"), "2020": ("2020-01", "2020-03")}.items():
        lows = []
        for k in nav:
            s = nav[k].loc[a:b]
            if s.notna().all():
                lows.append((s / s.cummax() - 1).min())
        back[c] = dict(funds=len(lows), mid=r(np.median(lows)))
    out["funds"] = back
    return out


# ---------------------------------------------------------------- one sum, or parts
def parts(m, liquid):
    T, out = m.loc["2007-12":].index, {}
    cur = {}
    for k in (6, 12):
        rows = []
        for i in range(len(T) - 12):
            w = T[i + 1:i + 13]
            once, e, wait = 1.0, 0.0, 1.0
            for j, t in enumerate(w):
                if j < k:
                    mv = wait / (k - j)
                    wait, e = wait - mv, e + mv
                once, e, wait = once * (1 + m[t]), e * (1 + m[t]), wait * (1 + liquid[t])
            rows.append((once - 1, e + wait - 1))
        a = np.array(rows)
        bad = a[a[:, 0] < -.1]
        worst = int(a[:, 0].argmin())
        cur[k] = dict(n=len(a), ahead=r((a[:, 0] > a[:, 1]).mean()), lead=r((a[:, 0] - a[:, 1]).mean()), worst_once=r(a[:, 0].min()), worst=r(a[:, 1].min()), worst_from=str(T[worst + 1]),
                      same_start=r(a[worst, 1]), bad=len(bad), bad_once=r(bad[:, 0].mean()), bad_parts=r(bad[:, 1].mean()))
    return cur


# ---------------------------------------------------------------- what the next fund adds
def overlap(eq_kinds=("Large Cap", "Large & Mid Cap", "Mid Cap", "Small Cap", "Flexi Cap", "Multi Cap", "Focused", "ELSS", "Value", "Contra", "Dividend Yield")):
    F = {x["pair_key"]: x for x in json.loads((SITE / "funds.json").read_text()) if x["plan_type"] == "Regular" and x["category"] in eq_kinds}
    H, D, name = json.loads((SITE / "holdings.json").read_text()), {}, {}
    for k, v in H.items():
        if k in F and F[k].get("holdings_month") == HOLD:
            d = {}
            for i, n, w in v:
                if i and i.startswith("INE"):
                    d[i], name[i] = d.get(i, 0) + w, n
            if sum(d.values()) > 60:
                D[k] = d
    kind, ks = {k: F[k]["category"] for k in D}, sorted(D)
    ov = lambda a, b: sum(min(w, b.get(i, 0)) for i, w in a.items())
    P = {}
    for a, b in itertools.combinations(ks, 2):
        P.setdefault(" x ".join(sorted((kind[a], kind[b]))), []).append(ov(D[a], D[b]))
    want = ("Large Cap x Large Cap", "Flexi Cap x Large Cap", "Flexi Cap x Flexi Cap", "Mid Cap x Mid Cap", "Small Cap x Small Cap", "Large Cap x Small Cap")
    rng = np.random.default_rng(7)
    by = {c: [k for k in ks if kind[k] == c] for c in sorted(set(kind.values()))}
    draw = lambda cs: [by[c][i] for c in dict.fromkeys(cs) for i in rng.choice(len(by[c]), cs.count(c), replace=False)]

    def look(sets):
        o = []
        for s in sets:
            w = {}
            for k in s:
                for i, x in D[k].items():
                    w[i] = w.get(i, 0) + x / len(s)
            o.append((len(w), sum(sorted(w.values(), reverse=True)[:10])))
        a = np.median(np.array(o), axis=0)
        return dict(companies=int(round(a[0])), ten=r(a[1], 1))
    N, nxt = 2000, {}
    for n in (1, 3, 5, 10, 15):
        z = []
        for _ in range(N):
            s = [ks[i] for i in rng.choice(len(ks), n + 1, replace=False)]
            have = set().union(*(D[k] for k in s[:-1]))
            z.append(sum(w for i, w in D[s[-1]].items() if i in have) / sum(D[s[-1]].values()))
        nxt[n] = r(np.median(z), 3)
    return dict(funds=len(D), pairs={k: r(np.median(P[k]), 0) for k in want}, next=nxt,
                alike=look([draw(["Large Cap", "Large Cap", "Flexi Cap", "Flexi Cap", "ELSS"]) for _ in range(N)]), mixed=look([draw(["Large Cap", "Flexi Cap", "Mid Cap", "Small Cap", "ELSS"]) for _ in range(N)]))


# ---------------------------------------------------------------- money out
def income(m, liquid, start, rate, share=.5, rise=.06):
    """1 crore, share in the typical equity fund, the rest in the typical liquid fund, evened up once a year; rate a year taken monthly, raised by rise"""
    T = m.index[m.index >= pd.Period(start, "M")]
    e, d, pay, low, path = 1e7 * share, 1e7 * (1 - share), rate * 1e7 / 12, 1e7, [1e7]
    for j, t in enumerate(T):
        if j and j % 12 == 0:
            pay, tot = pay * (1 + rise), e + d
            e, d = tot * share, tot * (1 - share)
        tot = e + d
        if tot < pay:
            return dict(out=str(t), path=[round(x) for x in path])
        k = 1 - pay / tot
        e, d = e * k * (1 + m[t]), d * k * (1 + liquid[t])
        path.append(e + d)
        low = min(low, e + d)
    return dict(left=round(e + d), low=round(low), pay=round(pay), path=[round(x) for x in path])


def fee(m, liquid):
    """25,000 a month for ten years; in the second family everything moves to a liquid fund in equal steps over the last three"""
    def run(end, glide):
        T, e, d, path = pd.period_range(end=end, periods=120, freq="M"), 0, 0, [0]
        for j, t in enumerate(T):
            left = 120 - j
            if glide and left <= 36:
                mv = e / left
                e, d = e - mv, d + mv + 25000
            else:
                e += 25000
            e, d = e * (1 + m[t]), d * (1 + liquid[t])
            path.append(round(e + d))
        return path
    ends = pd.period_range("2018-01", END, freq="M")
    a, b = [run(x, False)[-1] for x in ends], [run(x, True)[-1] for x in ends]
    return dict(stay=run("2020-03", False), move=run("2020-03", True), stay_jan=run("2020-01", False)[-1], ends=len(ends), mean_stay=round(np.mean(a)), mean_move=round(np.mean(b)), low_stay=min(a), low_move=min(b), high_stay=max(a), high_move=max(b))


def debt(codes):
    """every 12 months ending January 2017 to END: how often a fund of each kind ended lower"""
    out = {}
    for k in ("overnight", "liquid", "money-market", "ultra-short-term", "corporate-bond", "banking-psu", "short-term", "gilt", "credit-risk", "long-term"):
        n = series(k, codes)
        y = (n / n.shift(12) - 1).loc["2017-01":]
        v = y.where(y.abs() < .6).values.ravel()
        v = v[~np.isnan(v)]
        out[k] = dict(n=len(v), below=r((v < 0).mean()), mid=r(np.median(v)), worst=r(v.min()))
    return out


def pms(nav, eq):
    """equity portfolio managers with every month of three years: how closely each moved with the middle fund of the nearest kind of mutual fund"""
    S = [s for s in json.loads((SITE / "pms.json").read_text())["strategies"] if s["type"] == "Equity" and s["service"] == "D"]
    M = pd.DataFrame({s["id"]: pd.Series(s["r"], index=pd.PeriodIndex(s["months"], freq="M")) for s in S}).sort_index().loc["2023-12":END].dropna(axis=1) / 100
    R = nav.pct_change(fill_method=None).loc["2023-12":END]
    mid = pd.DataFrame({c: R[g.index].median(axis=1) for c, g in eq.groupby("cat")})
    r2 = pd.Series({k: (mid.corrwith(M[k]) ** 2).max() for k in M})
    y = lambda x: (1 + x).prod() ** (1 / 3) - 1
    a, b = y(M), y(R.dropna(axis=1))
    return dict(n=len(r2), like=r((r2 >= .9).mean()), own=r((r2 < .7).mean()), pms=[r(a.quantile(q)) for q in (.1, .9)], funds=[r(b.quantile(q)) for q in (.1, .9)], n_funds=len(b))


def elss(nav, eq):
    v = []
    for c in eq.index[eq.cat == "ELSS"]:
        s = nav[c].dropna().values
        v.append((s[36:] / s[:-36]) ** (1 / 3) - 1 if len(s) > 36 else [])
    a = np.concatenate(v)
    return dict(n=len(a), funds=int((eq.cat == "ELSS").sum()), below=r((a < 0).mean()), mid=r(np.median(a)))


DAY = {"day": 1, "month": 30.4, "year": 365, "yr": 365}
FACTS = ROOT / "data/fund_facts/fund_facts.json"
DEBT = ("Dynamic Term", "Corporate Bond", "Banking & PSU", "Short Term", "Money Market", "Ultra Short Term", "Ultra Short to Short Term", "Floating Rate", "Gilt", "Medium Term", "Medium to Long Term", "Long Term", "Gilt 10-Year Constant Maturity")


def load_of(text):
    """an exit load as filed: (highest rate in %, last day it can apply), (0, 0) for none, None when it cannot be read"""
    t = (text or "").lower().replace("one year", "1 year").replace("one month", "1 month").replace("twelve", "12")
    if not t.strip():
        return None
    if re.match(r"\W*(nil|no exit load|not applicable|na)\b", t) and not re.search(r"\d", t.split(".")[0][:200]):
        return 0, 0
    days = [int(n) * DAY[u] for n, u in re.findall(r"(\d+)\s*(?:\(\w+\))?\s*-?\s*(day|month|year|yr)", t)]
    rate = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*%", t) if float(x) <= 3] or [float(x) for x in re.findall(r"allotment\s*[-–]\s*(\d(?:\.\d+)?),", t)]
    return (max(rate), round(max(days))) if rate and days else None


def exit_loads(old=None):
    """how many Regular-plan funds of each group charge what, for how long; ELSS has no load but a lock"""
    d = json.loads(FACTS.read_text()) if FACTS.exists() else {}
    if old and d.get("as_of") != old["as_of"]:
        return old
    kinds = {}
    for x in json.loads((SITE / "funds.json").read_text()):
        if x["plan_type"] == "Regular":
            kinds.setdefault(x["category"], []).append(load_of(d["funds"].get(x["pair_key"], {}).get("exit_load")))
    take = lambda *cs: [v for c in cs for v in kinds.get(c, []) if v]
    e, a, c, o = take(*(k for k in KINDS if k != "ELSS")), take("Arbitrage"), take("Credit Risk"), take(*DEBT)
    n = lambda v, f: sum(1 for x in v if f(*x))
    return dict(as_of=d["as_of"], equity=dict(n=len(e), year=n(e, lambda r, t: r == 1 and 300 < t <= 366), half=n(e, lambda r, t: r and 100 < t <= 200), short=n(e, lambda r, t: r and t <= 100), nil=n(e, lambda r, t: not r), two=n(e, lambda r, t: t > 366)),
                arbitrage=dict(n=len(a), some=n(a, lambda r, t: r), quarter=n(a, lambda r, t: r == .25)), credit=dict(n=len(c), year=n(c, lambda r, t: r == 1 and 300 < t <= 366)), debt=dict(n=len(o), nil=n(o, lambda r, t: not r)))


def work():
    nav, eq = load()
    codes = regular()
    m = typical(nav)
    liquid = series("liquid", codes).pct_change(fill_method=None).median(axis=1)
    liquid[pd.Period("2008-01", "M")] = LIQUID_0
    y = {s: income(m, liquid, s, .05) for s in ("2008-01", "2009-03")}      # money put in on the last day of the month before: the top, and the bottom
    tab = {f"{w:.2f}": {s: {k: v for k, v in income(m, liquid, s, w).items() if k != "path"} for s in y} for w in (.04, .05, .06, .07)}
    return json.loads(json.dumps(dict(end=END, open=int((eq.status == "open").sum()), closed=int((eq.status == "closed").sum()), held=held(nav), decade=decade(nav, eq), after_bad=after_bad(nav, eq), rated=rated(nav, eq),
                falls=falls(nav, eq, m), parts=parts(m, liquid), overlap=overlap(), income=dict(paths=y, table=tab, all_equity={k: v for k, v in income(m, liquid, "2008-01", .05, 1).items() if k != "path"}),
                fee=fee(m, liquid), debt=debt(codes), pms=pms(nav, eq), elss=elss(nav, eq), loads=exit_loads(json.loads(OUT.read_text()).get("loads") if OUT.exists() else None))))


def differ(a, b, at=""):
    """what is not the same in two results, as [(where, old, new)]"""
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted({*a, *b}) for x in differ(a.get(k), b.get(k), f"{at}/{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in differ(p, q, f"{at}/{i}")]
    same = abs(a - b) <= 1e-6 * max(1, abs(a)) if isinstance(a, (int, float)) and isinstance(b, (int, float)) else a == b
    return [] if same else [(at, a, b)]


if __name__ == "__main__":
    new = work()
    if "--check" in sys.argv:
        bad = differ(json.loads(OUT.read_text()), new)
        print("\n".join(f"{w}: {o} -> {n}" for w, o, n in bad[:40]) or "every figure agrees")
        sys.exit(bool(bad))
    OUT.write_text(json.dumps(new, separators=(",", ":")) + "\n")
    print({k: (v if k not in ("falls", "income", "fee") else "...") for k, v in new.items()})
