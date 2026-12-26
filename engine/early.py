"""Early letters: a mark for funds too young for a full rating (docs/thesis_early_ratings.md; owner's yes, 26 Dec 2026).

A fund between six months and three years old is placed against the funds of its kind that are already rated. Its letter
is kept in columns of its own (early_tier, early_score); `tier` stays "Unrated", so no rated fund's score, rank or letter
can move and no count, list or review can take an early letter for a full one.

Equity: the inputs of its category's model that exist at its age, their weights scaled up to 100.
Debt and arbitrage: the lead over the middle fund over 1, 3, 6 and 12 months. An early letter never goes above A.
No letter: hybrids (early figures said nothing about them), index funds, funds with fewer than MIN_PEERS rated peers."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from .protocols import _pct, score_group

FROM_YEARS = 0.5
MIN_PEERS = 4
LEADS = ("excess_1M", "excess_3M", "excess_6M", "excess_1Y")
DOWN = {"A": "B", "B": "C", "C": "C"}


def place(v: float, ref: pd.Series, higher_better: bool) -> float:
    """where v would stand among the rated funds, 0 to 100; none of them moves"""
    r = np.sort(pd.to_numeric(ref, errors="coerce").dropna().values)
    if len(r) < 3 or pd.isna(v):
        return np.nan
    lo, hi = np.searchsorted(r, v, "left"), np.searchsorted(r, v, "right")
    p = (lo + .5 * (hi - lo) + .5) / (len(r) + 1) * 100
    return p if higher_better else 100 - p


def _blend(f, rated, proto, keys):
    return float(np.average([place(f[k], rated[k], proto[k][2]) for k in keys], weights=[proto[k][1] for k in keys]))


def _has(f, rated, keys):
    return [k for k in keys if k in rated.columns and not np.isnan(place(f.get(k), rated[k], True))]


def _equity(f, rated, cat):
    p = C.V8_ENSEMBLE[cat][0] if cat in C.V8_ENSEMBLE else C.v8_protocol(cat)
    keys = _has(f, rated, p)
    if not any(k.startswith("mom_") for k in keys):
        return np.nan
    s = _blend(f, rated, p, keys)
    if cat in C.V8_ENSEMBLE:
        s = place(s, score_group(rated, p)["score"], True)
    if rated["market_mode"].eq("after a fall").any():
        rb = C.rebound(cat)
        kk = _has(f, rated, rb)
        if sum(rb[k][1] for k in kk) >= .5 * sum(v[1] for v in rb.values()):
            s = (s + _blend(f, rated, rb, kk)) / 2
    return s


def add(out: pd.DataFrame) -> pd.DataFrame:
    """early_tier and early_score for every young fund that can have one"""
    out = out.copy()
    out["early_tier"], out["early_score"] = None, np.nan
    for (_, _), g in out.groupby(["peer_group", "plan_type"]):
        cat = g["category"].iloc[0]
        rated = g[g["gate"].eq("ok") & g["score"].notna()]
        # a liquid, overnight or money market fund passes the gate at one year, but its score needs nearly three
        young = g[g["gate"].isin(["track record too short", "ok"]) & g["score"].isna() & g["age_years"].between(FROM_YEARS, C.MIN_HISTORY_YEARS_ACTIVE)]
        equity = cat in C.EQUITY_CATEGORIES
        if cat == "Index Fund" or cat in C.HYBRID_COMPOSITE or len(rated) < MIN_PEERS or not len(young):
            continue
        ref = rated["score"] if equity else pd.concat([_pct(rated[k], True) for k in LEADS], axis=1).mean(axis=1)
        ref = np.sort(ref.dropna())
        floor = ref[max(int(np.floor(.3 * len(ref))) - 1, 0)]      # where the lowest three-tenths of the rated funds end
        for i, f in young.iterrows():
            if equity:
                s = _equity(f, rated, cat)
            else:
                keys = _has(f, rated, LEADS)
                s = float(np.mean([place(f[k], rated[k], True) for k in keys])) if keys else np.nan
            if np.isnan(s):
                continue
            t = "A" if s >= C.V8_A else "C" if s <= floor else "B"
            if f.get("mandate_ok") == 0 and f.get("mandate_ok_prev") == 0:      # outside SEBI's limits two months running, as for every fund
                t = DOWN[t]
            if isinstance(f.get("manual_flags"), list):      # a manager's exit, a merger: no letter while that is open
                continue
            out.at[i, "early_tier"], out.at[i, "early_score"] = t, round(s, 1)
    return out
