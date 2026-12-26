"""THE DECISION: KEEP v8, WITH STEADIER LETTERS. The new model failed the locked 2011-14 exam (exam_candidate.py, exam_result.txt), so this is the fallback fixed beforehand.
make(P)     today's v8 score, untouched, as a 0..1 rank inside the SEBI group (months the engine never rated: lab.v8_like, its monthly rebuild)
letters(P)  a door in and a door out, by position in the group:
  A+ in on reaching the top 6%; held while in the top 30%; then A while in the top 60%; then B
  C  in on falling to the bottom 15%; out on climbing above the bottom 45%
  a fund's first letter uses the midpoint of each pair (A+ top 18%, A top 33%, C bottom 30%).
Corrected after the outsider's attack (verify.py, verify2.py, simple.py hold the checks; the first version is final_v1_before_attack.py):
  a group of fewer than 9 rated funds gets no letters ("group too small to rate"); equal scores share the better place;
  money(P) marks the funds open to new money: A+ or A AND in the top 30% today. The letter says the fund has earned its place; the mark says it is still near the front.
  start= takes the letters on the site before any SEBI cut, so launch moves only funds already past a door."""
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, LAB)
import numpy as np, pandas as pd, lab
MIN = 9; IN = dict(a=.94, ap=.94, c=.15); OUT = dict(a=.40, ap=.70, c=.45)

def make(P):
    v = P.v8_score; rated = v.groupby(P.month).transform("count") > 0
    return lab.rank(P, v.where(rated, lab.v8_like(P)))

def position(P, s=None):
    s = make(P) if s is None else s; g = s.groupby([P.month, P.peer_group]); n = g.transform("count"); return ((n - g.rank(ascending=False, method="min") + .5) / n).where(n >= MIN)

def money(P, L, s=None): return L.isin(["A+", "A"]) & (position(P, s) >= OUT["ap"] - 1e-12)

def letters(P, s=None, enter=None, leave=None, start=None):
    I, O = {**IN, **(enter or {})}, {**OUT, **(leave or {})}; Q = lab.wide(P, position(P, s))
    prev = np.full(Q.shape[1], np.nan) if start is None else start.reindex(Q.columns).values.astype(float); out = np.full(Q.shape, np.nan); up, e = lambda x, k: x >= k - 1e-12, 1e-12
    mid = {k: (I[k] + O[k]) / 2 for k in I}
    for i, x in enumerate(Q.values):
        first = np.select([x >= mid["ap"] - e, x >= mid["a"] - e, x < mid["c"] - e], [3, 2, 0], 1).astype(float); z = np.where(np.isnan(prev), first, prev); new = np.isnan(prev)
        w = np.where((z == 3) & (x < O["ap"] - e), 2, z); w = np.where((w == 2) & (x < O["a"] - e), 1, w); w = np.where((w == 0) & (x >= O["c"] - e), 1, w)
        w = np.where((w <= 1) & (x >= I["a"] - e), 2, w); w = np.where((w == 2) & (x >= I["ap"] - e), 3, w); w = np.where((w >= 1) & (x < I["c"] - e), 0, w)
        z = np.where(new, first, w); z = np.where(np.isnan(x), np.nan, z); out[i] = z; prev = np.where(np.isnan(z), prev, z)
    return lab.back(P, pd.DataFrame(out, index=Q.index, columns=Q.columns)).map({0: "C", 1: "B", 2: "A", 3: "A+"})

if __name__ == "__main__":
    P = lab.panel(); L = letters(P); lab.report(make(P), "KEEP v8, steadier letters", L, P)
    R = P.v8_score.notna() & position(P).notna(); Q = P[R].reset_index(drop=True); LV = P.v8_tier.where(P.v8_tier.isin(["A+", "A", "B", "C"])); M = L.where(money(P, L) | L.isin(["B", "C"]), "B")
    K = [f"all beat peers {y}" for y in ("1y", "3y", "5y")] + [f"{e} beat peers 3y" for e in lab.ERAS] + ["all over peers 1y", "all over peers 3y", "all over peers 5y", "A kept 12m", "letter changes a fund a year", "share rated A+ or A", "worst start year over peers 1y", "all pick 1y", "all pick 3y", "all pick 5y"]
    print("\nSAME ROWS: v8's own rated rows in groups of 9 or more", int(R.sum())); O = {t: lab.score(P.v8_score[R].values, l[R].values, Q) for t, l in (("today", LV), ("doors", L), ("doors, open to new money", M))}
    for k in K: print(k.ljust(34), " ".join(f"{t}: {o[k]:+.4f}" for t, o in O.items()))
