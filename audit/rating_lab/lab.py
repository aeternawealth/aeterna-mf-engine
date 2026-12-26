"""The shared rating lab. Every candidate is judged here and nowhere else.

    import sys; sys.path.insert(0, LAB); import lab
    P = lab.panel()                      # 2015-01 on. One row = one fund at one month-end; every feature was known that day
    s = my_score(P)                      # a Series on P.index, higher is better; NaN = not rated
    lab.report(s, "my model")            # prints and returns the scoreboard
    lab.report(s, "x", letters=L)        # L: your own letters ("A+","A","B","C") if you use buffers or gates

    lab.rank(P, "mom_12m")               # 0..1 rank in its peer group that month (higher = larger value)
    lab.smooth(P, s, 6)                  # each fund's score averaged over its last 6 months
    lab.letters(P, s, buffer=.05)        # A+ top 10%, A next 20%, C bottom 30%; an old letter holds until the score is `buffer` past the line
    lab.V8                               # today's model's own scoreboard, already computed

Outcome columns y12,y36,y60 (yearly return over the fund's index) and p12,p36,p60 (over its peer group's median) are the FUTURE. Never use them
as an input. A model fitted to them may only use rows whose outcome had already ended on the rating date (lab.known(P, month, H)).
2011 to 2014 is locked: do not read panel.pkl yourself. Only the head analyst opens it, once."""
import os, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); G = ["month", "peer_group"]
ERAS = {"2015-17": ("2015-01", "2017-12"), "2018-20": ("2018-01", "2020-12"), "2021-25": ("2021-01", "2025-11")}

def panel(unlock=None):
    P = pd.read_pickle(os.path.join(HERE, "panel.pkl"))
    if unlock == "head-analyst-final-exam": return P
    return P[P.month >= "2015-01"].reset_index(drop=True)

def rank(P, c):
    v = P[c] if isinstance(c, str) else c
    return v.groupby([P.month, P.peer_group]).rank(pct=True)

def wide(P, s): return pd.Series(s.values, index=[P.code, pd.PeriodIndex(P.month, freq="M")]).unstack(0).sort_index()

def back(P, W): 
    st = W.stack(); return pd.Series(st.reindex(pd.MultiIndex.from_arrays([pd.PeriodIndex(P.month, freq="M"), P.code])).values, index=P.index)

def smooth(P, s, n):
    return back(P, wide(P, s).rolling(n, min_periods=1).mean()).where(s.notna())

def known(P, month, H):
    """rows whose H-month outcome had ended by `month`: the only rows a fitted model may learn from on that date"""
    return pd.PeriodIndex(P.month, freq="M") + H <= pd.Period(month, "M")

def letters(P, s, buffer=0.0, top=.10, a=.30, c=.30):
    r = s.groupby([P.month, P.peer_group]).rank(pct=True); n = s.groupby([P.month, P.peer_group]).transform("count"); q = r - .5 / n
    if not buffer: return pd.Series(np.select([q.isna(), q >= 1 - top, q >= 1 - a, q <= c], [None, "A+", "A", "C"], "B"), index=P.index).where(q.notna())
    Q = wide(P, q); out = pd.DataFrame(index=Q.index, columns=Q.columns, dtype=object); cuts = [c, 1 - a, 1 - top]; prev = np.full(Q.shape[1], np.nan)
    for i in range(len(Q)):
        x = Q.iloc[i].values; raw = (x[:, None] >= np.array(cuts)).sum(1).astype(float)
        lo = ((x - buffer)[:, None] >= np.array(cuts)).sum(1); hi = ((x + buffer)[:, None] >= np.array(cuts)).sum(1)
        now = np.where(np.isnan(prev), raw, np.clip(prev, lo, hi)); now[np.isnan(x)] = np.nan
        out.iloc[i] = [None if np.isnan(z) else "CBA+"[0:0] + ("C", "B", "A", "A+")[int(z)] for z in now]; prev = np.where(np.isnan(now), prev, now)
    return back(P, out)

def _ic(P, s, y):
    d = pd.DataFrame({"m": P.month, "g": P.peer_group, "s": s, "y": P[y]}).dropna()
    d["n"] = d.groupby(["m", "g"]).s.transform("size"); d = d[d.n >= 8]
    if not len(d): return np.nan
    for k in "sy": d[k] = d.groupby(["m", "g"])[k].rank(); d[k] -= d.groupby(["m", "g"])[k].transform("mean")
    a = d.assign(xy=d.s * d.y, xx=d.s ** 2, yy=d.y ** 2).groupby(["m", "g"])[["xy", "xx", "yy", "n"]].agg({"xy": "sum", "xx": "sum", "yy": "sum", "n": "first"})
    c = a.xy / np.sqrt(a.xx * a.yy); return float((c * a.n).sum() / a.n[c.notna()].sum())

def score(s, letters_=None, P=None, eras=None):
    P = panel() if P is None else P; s = pd.Series(np.asarray(s, float), index=P.index)
    L = letters(P, s) if letters_ is None else pd.Series(np.asarray(letters_, object), index=P.index)
    top = L.isin(["A+", "A"]); o = {}
    def cell(m, t):
        for H in (12, 36, 60):
            y = f"{H // 12}y"; mm = m & P[f"y{H}"].notna()
            if (mm & s.notna()).sum() < 200: continue
            o[f"{t} pick {y}"] = _ic(P[mm], s[mm], f"y{H}"); g = P[mm & top].groupby("month"); 
            o[f"{t} beat index {y}"] = g[f"y{H}"].apply(lambda v: (v > 0).mean()).mean(); o[f"{t} beat peers {y}"] = g[f"p{H}"].apply(lambda v: (v > 0).mean()).mean()
            o[f"{t} over peers {y}"] = g[f"p{H}"].mean().mean(); lo = P[mm & L.eq("C")].groupby("month")[f"p{H}"].mean().mean(); o[f"{t} A minus C {y}"] = o[f"{t} over peers {y}"] - lo
    cell(pd.Series(True, index=P.index), "all")
    for e, (a, b) in (eras or ERAS).items(): cell((P.month >= a) & (P.month <= b), e)
    yr = P[top & P.y12.notna()].groupby(P.month.str[:4]).p12.mean(); o["worst start year over peers 1y"] = yr.min(); o["years ahead of peers"] = f"{(yr > 0).sum()}/{len(yr)}"
    W = wide(P, L.map({"C": 0, "B": 1, "A": 2, "A+": 3}).astype(float))
    for k in (1, 6, 12):
        a, b = W.iloc[:-k].values, W.iloc[k:].values; ok = ~np.isnan(a) & ~np.isnan(b); o[f"A kept {k}m"] = float((b[ok & (a >= 2)] >= 2).mean())
    a, b = W.iloc[:-1].values, W.iloc[1:].values; ok = ~np.isnan(a) & ~np.isnan(b); o["letter changes a fund a year"] = float((a[ok] != b[ok]).mean() * 12)
    o["share rated A+ or A"] = float(top.sum() / L.notna().sum()); o["rows rated"] = int(s.notna().sum()); return o

def report(s, name, letters=None, P=None, eras=None, against=True):
    o = score(s, letters, P, eras); print(f"\n== {name}" + ("   (today's model in brackets)" if against else ""))
    for k, v in o.items():
        b = V8.get(k) if against else None; f = lambda z: z if isinstance(z, (str, int)) or z is None else f"{z:+.3f}" if "pick" in k or "over" in k or "minus" in k else f"{z:.3f}"
        print(f"  {k:34s} {f(v)}" + (f"   ({f(b)})" if b is not None else ""))
    return o

def v8_like(P):
    """today's core recipe rebuilt from the panel's monthly features, so that it can sit the same exam in years the engine never rated"""
    r = lambda c: rank(P, c)
    w = {"mom_1m": 13.75, "mom_3m": 13.75, "mom_6m": 13.75, "mom_12m": 13.75, "up_cap": 30, "b_small": 7.5, "b_mid": 7.5}
    n = sum(r(k).fillna(.5) * v for k, v in w.items()); return (n / 100).where(P.mom_12m.notna())

def _v8():
    P = panel(); return score(P.v8_score, P.v8_tier.where(P.v8_tier.isin(["A+", "A", "B", "C"])), P)
import json
_f = os.path.join(HERE, "v8_scoreboard.json")
if os.path.exists(_f): V8 = json.load(open(_f))
else: V8 = {}; V8 = _v8(); json.dump(V8, open(_f, "w"), indent=1)
