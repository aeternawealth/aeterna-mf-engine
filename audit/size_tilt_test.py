"""Size tilt in the equity ratings (Dec 2026): keep it, drop it, or replace it with return after size?

The live v8 model gives about 15% of an equity fund's score to its size tilt (how much it moves with small and mid caps
over its benchmark, from weekly returns). A check on the backtest panel showed that tilt helped when small caps went on
to beat large caps and hurt when large caps led: a market bet, not manager skill. This script tests three versions on
the same live-engine backtest as the v8 comparison (audit/live/rated_v8.csv.gz: the production engine's measures
at every month-end since 2015, Regular and Direct, closed funds included):

  current   v8 as live (size tilt in every category model and in the after-a-fall model)
  A         size tilt removed; its weight spread over the other inputs (percentile weights renormalise)
  C         size-neutral: the current score with its size bet taken out of every input, by regressing it within the
            peer group on the fund's small and mid cap tilt and keeping the residual (plus the group's mean score)
  B         size tilt replaced, at the same weight, by return after size: the intercept of a 36-month regression of the
            fund's monthly return over its benchmark on (Smallcap 250 - benchmark) and (Midcap 150 - benchmark),
            a year. A fund gets credit only for what it earned beyond what its size mix alone would have earned.

Outcome: return relative to the benchmark TRI over the next 12 and 36 months (closed funds earn the benchmark after
their last NAV). Tiers as live: A+ at a score of 75, A at 65. Results by period (before / after COVID), by which
segment led the next 12 months (Smallcap 250 vs Nifty 50), and by category.

    python audit/size_tilt_test.py      -> audit/size_tilt_results.csv, prints the tables
"""
import sys
import warnings

warnings.filterwarnings("ignore")
sys.path.insert(0, ".")
import numpy as np
import pandas as pd

from engine import config as C

L = "audit/live/"
G = ["month", "peer_group", "plan_type"]
SIZE = ("style_small", "style_mid", "style_n50")

M = pd.read_csv(L + "rated_v8.csv.gz", low_memory=False)
M = M[M.category.isin(C.EQUITY_CATEGORIES) & M.score.notna()].reset_index(drop=True)
M["t"] = pd.PeriodIndex(M.month, freq="M").to_timestamp("M")
M = M[M.groupby(G).code.transform("size") >= 5].reset_index(drop=True)
M["fall"] = M.market_mode.eq("after a fall")

nav = pd.read_csv(L + "nav_me.csv.gz", index_col=0, parse_dates=True)
tri = pd.read_csv(L + "tri_me.csv.gz", index_col=0, parse_dates=True)
nav.index = nav.index.to_period("M").to_timestamp("M")
tri.index = tri.index.to_period("M").to_timestamp("M")
fund_b = M.groupby("code").benchmark.agg(lambda x: x.mode().iloc[0])
END = tri.index.max()

# ---------------------------------------------------------------- outcomes
rel = {}
for c, b in fund_b.items():
    if str(c) not in nav or b not in tri:
        continue
    s = nav[str(c)] / tri[b]
    last = s.last_valid_index()
    r = s.loc[:last].ffill().reindex(tri.index).ffill()
    r[tri.index > tri[b].last_valid_index()] = np.nan
    rel[c] = r
REL = pd.DataFrame(rel)


def fwd(h):
    f = REL.shift(-h) / REL - 1
    f[f.index > END - pd.DateOffset(months=h)] = np.nan
    return f.stack().rename(f"fwd_{h}")


F = pd.concat([fwd(12), fwd(36)], axis=1)
F.index.names = ["t", "code"]
M = M.merge(F.reset_index(), on=["t", "code"], how="left")
M["period"] = np.where((M.t >= "2018-06-01") & (M.t <= "2020-02-29"), "pre", np.where(M.t >= "2020-04-01", "post", "other"))
lead = (tri["NIFTY SMALLCAP 250"].shift(-12) / tri["NIFTY SMALLCAP 250"]) - (tri["NIFTY 50"].shift(-12) / tri["NIFTY 50"])
M["regime"] = M.t.map(lambda t: "small caps led" if lead.get(t, np.nan) > 0 else "large caps led" if lead.get(t, np.nan) < 0 else "unknown")

# ---------------------------------------------------------------- return after size (option B)
mret = nav.pct_change()
tret = tri.pct_change()
sm, md = tret["NIFTY SMALLCAP 250"], tret["NIFTY MIDCAP 150"]
alpha = {}
for c, b in fund_b.items():
    if str(c) not in mret or b not in tret:
        continue
    y = (mret[str(c)] - tret[b])
    d = pd.concat([y, sm - tret[b], md - tret[b]], axis=1, keys=["y", "s", "m"]).dropna()
    out = {}
    v = d.values
    idx = d.index
    for i in range(35, len(d)):
        w = v[i - 35:i + 1]
        A = np.column_stack([np.ones(36), w[:, 1], w[:, 2]])
        coef, *_ = np.linalg.lstsq(A, w[:, 0], rcond=None)
        out[idx[i]] = coef[0] * 12
    alpha[c] = pd.Series(out, dtype=float)
AL = pd.DataFrame(alpha).stack().rename("alpha_size")
AL.index.names = ["t", "code"]
M = M.merge(AL.reset_index(), on=["t", "code"], how="left")
print(f"panel: {len(M)} fund-months, {M.code.nunique()} funds, {M.month.min()}..{M.month.max()}; "
      f"return after size known for {M.alpha_size.notna().mean():.0%}", flush=True)

# ---------------------------------------------------------------- engine percentiles and scores
P = {}
for s in set(sum([list(C.v8_protocol(c)) for c in C.EQUITY_CATEGORIES], [])) | set(C.rebound("Flexi Cap")) | {"alpha_size"}:
    if s not in M:
        continue
    x = pd.to_numeric(M[s], errors="coerce")
    n = x.groupby([M[g] for g in G]).transform("count")
    r = x.groupby([M[g] for g in G]).rank(pct=True, method="average")
    P[s] = ((r * n - .5) / n * 100).where(n > 1, np.where(x.notna(), 50.0, np.nan))


def score(proto):
    num = pd.Series(0.0, index=M.index)
    den = pd.Series(0.0, index=M.index)
    tot = 0
    for m, (_pl, w, hib) in proto.items():
        if m not in P or w <= 0:
            continue
        p = P[m] if hib else 100 - P[m]
        ok = p.notna()
        num[ok] += p[ok] * w
        den[ok] += w
        tot += w
    return (num / den).where(den >= .5 * tot)


def variant(proto, how):
    if how == "current":
        return proto
    w = sum(v[1] for k, v in proto.items() if k in SIZE)
    p = {k: v for k, v in proto.items() if k not in SIZE}
    if how == "B" and w:
        p["alpha_size"] = ("Return after size", w, True)
    return p


GR = lambda x: x.groupby([M[g] for g in G]).rank(pct=True) * 100


def model_score(how):
    s = pd.Series(np.nan, index=M.index)
    for c in C.EQUITY_CATEGORIES:
        m = M.category == c
        if not m.any():
            continue
        if c in C.V8_ENSEMBLE:
            x = sum(GR(score(variant(p, how))) for p in C.V8_ENSEMBLE[c]) / len(C.V8_ENSEMBLE[c])
        else:
            x = score(variant(C.v8_protocol(c), how))
        reb = score(variant(C.rebound(c), how))
        x = x.where(~M.fall, (x + reb) / 2)     # market mode: half the after-a-fall criteria
        s[m] = x[m]
    return s


def tiers(s):
    return pd.Series(np.where(s >= C.V8_APLUS, "A+", np.where(s >= C.V8_A, "A", "B/C")), index=M.index).where(s.notna())


def stats(d):
    ap, top = d[d.tt == "A+"], d[d.tt.isin(["A+", "A"])]
    return pd.Series({"A+ ahead after 1y": (ap.fwd_12.dropna() > 0).mean(), "A+ ahead after 3y": (ap.fwd_36.dropna() > 0).mean(),
                      "A+ excess 1y": ap.fwd_12.mean(), "A/A+ ahead after 1y": (top.fwd_12.dropna() > 0).mean(),
                      "all funds ahead after 1y": (d.fwd_12.dropna() > 0).mean(), "A+ fund-months": int(ap.fwd_12.notna().sum())})


def neutral(s):
    """the score's size bet removed: within each peer group and month, the residual of the score on small and mid tilt"""
    x = pd.DataFrame({"s": s, "a": M.style_small, "b": M.style_mid}).join(M[G])
    out = pd.Series(np.nan, index=M.index)
    for _, g in x.dropna().groupby(G):
        if len(g) < 5:
            out[g.index] = g.s
            continue
        A = np.column_stack([np.ones(len(g)), g.a - g.a.mean(), g.b - g.b.mean()])
        coef, *_ = np.linalg.lstsq(A, g.s.values, rcond=None)
        out[g.index] = g.s.values - A[:, 1:] @ coef[1:]
    out = out.where(s.notna(), np.nan).fillna(s)
    # same spread of scores as the current model (each fund takes the current score held at its rank), so the
    # 75 / 65 cuts give as many A+ and A places and the comparison is like for like
    res = pd.Series(np.nan, index=M.index)
    for _, ix in M[s.notna()].groupby(G).groups.items():
        cur = np.sort(s[ix].values)
        res[ix] = cur[out[ix].rank(method="first").astype(int).values - 1]
    return res


RES = []
for how in ("current", "A", "B", "C"):
    s = neutral(model_score("current")) if how == "C" else model_score(how)
    d = M.assign(tt=tiers(s))
    RES.append(stats(d).rename((how, "all", "all")))
    for k in ("period", "regime"):
        for v, g in d.groupby(k):
            if v in ("other", "unknown"):
                continue
            RES.append(stats(g).rename((how, k, v)))
    for c, g in d.groupby("category"):
        RES.append(stats(g).rename((how, "category", c)))
    M[f"tier_{how}"] = d.tt
R = pd.DataFrame(RES)
R.index = pd.MultiIndex.from_tuples(R.index, names=["model", "split", "group"])
R.to_csv("audit/size_tilt_results.csv")
pd.set_option("display.width", 200)
for split in ("all", "period", "regime"):
    print(f"\n== {split}")
    print(R.xs(split, level="split").round(3).to_string())
print("\n== A+ ahead after 1 year, by category")
print(R.xs("category", level="split")["A+ ahead after 1y"].unstack(0).round(3).to_string())
last = M[M.t == M.t.max()]
print(f"\nlatest month {M.t.max():%Y-%m}: funds whose tier differs from current -> " + ", ".join(
      f"{h}: {(last[f'tier_{h}'] != last.tier_current).sum()}" for h in ("A", "B", "C")) + f" of {last.tier_current.notna().sum()}")
mv = last[(last.tier_A != last.tier_current) & last.tier_current.notna()][["category", "name", "plan_type", "tier_current", "tier_A"]] if "name" in last else \
    last[(last.tier_A != last.tier_current) & last.tier_current.notna()][["category", "code", "plan_type", "tier_current", "tier_A"]]
mv.sort_values(["plan_type", "category"]).to_csv("audit/size_tilt_movers_A.csv", index=False)
