"""HEAD ANALYST'S FINAL CANDIDATE. Self-contained: needs lab.py, nav_me.csv.gz and tri_me.csv.gz only. No fitted weights, no v8 inside, one recipe for every category.
Every input is a 0..1 rank inside the SEBI group that month; 36 months of NAV needed; an unknown input counts as the middle (0.5).
  mom    return over the fund's own index, 3 and 6 months, half each
  style  out-of-favour style: minus the average monthly return over up to 5 years (at least 18 months) that the fund's style leans explain;
         leans (market, small, mid, value, momentum, quality, low volatility) are learnt only on the 36 months BEFORE each month
  value  lean to NIFTY500 Value 50 over NIFTY 500, last 36 months
  small  lean to NIFTY Smallcap 250 over NIFTY 500, last 36 months
Letters have a door in and a door out (DOOR). A fund of a weak house cannot be RAISED to A or A+; a letter it already holds stays."""
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, LAB)
import numpy as np, pandas as pd, lab
W = dict(mom=25, style=25, value=25, small=25)
DOOR = dict(ap=(.90, .75), a=(.85, .40), c=(.20, .40)); HOUSE = (.30, .40)
STY = dict(small="NIFTY SMALLCAP 250", mid="NIFTY MIDCAP 150", val="NIFTY500 VALUE 50", mom="NIFTY500 MOMENTUM 50", qual="NIFTY500 QUALITY 50", lowvol="NIFTY500 LOW VOLATILITY 50")
KEY = ["month", "peer_group"]; _c = {}

def _load(f):
    d = pd.read_csv(os.path.join(LAB, f), index_col=0, parse_dates=True); d.index = d.index.to_period("M"); return d[~d.index.duplicated(keep="last")]

def _solve(X, y, lam):
    """ridge with a free intercept; lam is per month of data"""
    xm, ym = X.mean(0), y.mean(); b = np.linalg.solve((X - xm).T @ (X - xm) + lam * len(y), (X - xm).T @ (y - ym)); return ym - xm @ b, b

def features(P):
    nav, tri = _load("nav_me.csv.gz"), _load("tri_me.csv.gz"); nav = nav.reindex(tri.index); L = lambda s: np.log(s).diff(); S = lambda s: s.pct_change(fill_method=None)
    m = L(tri["NIFTY 500"]); X = np.c_[m.values, np.c_[tuple((L(tri[v]) - m).values for v in STY.values())]]; T = len(m)
    n5 = S(tri["NIFTY 500"]); Z = np.c_[n5.values - .005, np.c_[tuple((S(tri[v]) - n5).values for v in STY.values())]]
    lamX = np.eye(7) * .0001; lamZ = np.diag([0] + [.00002] * 6); out = []
    for code, bm in P.groupby("code").benchmark.first().items():
        p = nav[str(code)]; e = (L(p) - L(tri[bm])).values; y = S(p).values - .005; ab = np.full(T, np.nan); a60 = np.full(T, np.nan); se = np.full(T, np.nan)
        okx = ~np.isnan(e) & ~np.isnan(X).any(1); okz = ~np.isnan(y) & ~np.isnan(Z).any(1)
        for i in range(18, T):
            w = np.arange(max(0, i - 36), i); w = w[okx[w]]
            if len(w) >= 18 and okx[i]: ab[i] = e[i] - X[i] @ _solve(X[w], e[w], lamX)[1]
            w = np.arange(max(0, i - 59), i + 1); w = w[okz[w]]
            if len(w) >= 36:
                a, b = _solve(Z[w], y[w], lamZ); r = y[w] - Z[w] @ b - a; a60[i] = a * 12; se[i] = np.sqrt((r ** 2).sum() / max(1, len(w) - 8)) * 12 / len(w) ** .5
        E = pd.Series(e); sty = (E - ab).rolling(60, min_periods=18).mean()
        out.append(pd.DataFrame(dict(code=code, month=tri.index.astype(str), tot3=E.rolling(3, min_periods=2).mean(), tot6=E.rolling(6, min_periods=5).mean(), sty=sty, a60=a60, se60=se)))
    return P[["code", "month"]].merge(pd.concat(out), on=["code", "month"], how="left").set_index(P.index)

def legs(P):
    if _c.get("P") is not P:
        X = features(P); ok = P.age_m >= 36; r = lambda s: lab.rank(P, s.where(ok)).fillna(.5)
        d = X.a60 - X.a60.groupby([P.month, P.peer_group]).transform("mean"); h = (d * .02 ** 2 / (.02 ** 2 + X.se60 ** 2)).groupby([P.month, P.amc]).transform("mean")
        _c.update(P=P, X=X, house=lab.rank(P, h), L=dict(mom=(r(X.tot3) + r(X.tot6)) / 2, style=r(-X.sty), value=r(P.b_val), small=r(P.b_small)))
    return _c["L"]

def make(P, w=None):
    w = w or W; L = legs(P); return (sum(L[k] * v for k, v in w.items()) / sum(w.values())).where(P.age_m >= 36)

def weak_house(P, on=None, off=None):
    """house in the lowest 30% of the category on 5-year style-free skill, pooled over all its active equity funds and pulled to zero for noise; released above 40%"""
    on, off = on or HOUSE[0], off or HOUSE[1]; legs(P); Q = lab.wide(P, _c["house"]); prev = np.zeros(Q.shape[1], bool); o = np.zeros(Q.shape)
    for i, x in enumerate(Q.values): prev = np.where(np.isnan(x), prev, np.where(prev, x <= off, x <= on)); o[i] = prev
    return lab.back(P, pd.DataFrame(o, index=Q.index, columns=Q.columns)).fillna(0) > 0

def letters(P, s=None, block=True, ap=None, a=None, c=None):
    ap, a, c = ap or DOOR["ap"], a or DOOR["a"], c or DOOR["c"]; s = make(P) if s is None else s; g = s.groupby([P.month, P.peer_group])
    Q = lab.wide(P, g.rank(pct=True) - .5 / g.transform("count")); B = lab.wide(P, (weak_house(P) if block is True else block).astype(float)).reindex_like(Q).fillna(0).values > 0 if block is not False else np.zeros(Q.shape, bool)
    prev = np.full(Q.shape[1], np.nan); out = np.full(Q.shape, np.nan)
    for i, x in enumerate(Q.values):
        first = np.select([x >= ap[0], x >= a[0], x <= c[0]], [3, 2, 0], 1).astype(float); first = np.where(B[i], np.minimum(first, 1), first); z = np.where(np.isnan(prev), first, prev)
        z = np.where((z == 3) & (x < ap[1]), 2, z); z = np.where((z == 2) & (x < a[1]), 1, z); z = np.where((z == 0) & (x > c[1]), 1, z)
        z = np.where((z <= 1) & (x >= a[0]) & ~B[i], 2, z); z = np.where((z == 2) & (x >= ap[0]) & ~B[i], 3, z); z = np.where((z >= 1) & (x <= c[0]), 0, z)
        z = np.where(np.isnan(x), np.nan, z); out[i] = z; prev = np.where(np.isnan(z), prev, z)
    return lab.back(P, pd.DataFrame(out, index=Q.index, columns=Q.columns)).map({0: "C", 1: "B", 2: "A", 3: "A+"})

if __name__ == "__main__": P = lab.panel(); lab.report(make(P), "head analyst's candidate", letters(P), P)
