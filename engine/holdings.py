"""Agent 9 - Holdings analysis.

Input : the month's portfolios, collected and read by engine/portfolios.py
        + AMFI half-yearly market-cap list (data/manual/amfi_mcap.xlsx) for Large/Mid/Small tagging.
Output: one row per scheme portfolio (pair_key, shared by Direct & Regular) with
        concentration, market-cap mix, mandate check, active share, cash, turnover, liquidity.
"""
from __future__ import annotations

import difflib
import functools
import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C

HOLD_DIR = C.DATA / "holdings"

# SEBI categorisation mandates (Oct-2017 circular), on % of total assets
MANDATES = {
    "Large Cap": [("large", ">=", 80)],
    "Mid Cap": [("mid", ">=", 65)],
    "Small Cap": [("small", ">=", 65)],
    "Large & Mid Cap": [("large", ">=", 35), ("mid", ">=", 35)],
    "Multi Cap": [("large", ">=", 25), ("mid", ">=", 25), ("small", ">=", 25)],
    "Flexi Cap": [("equity", ">=", 65)],
    "Focused": [("equity", ">=", 65), ("n_stocks", "<=", 30)],
    "ELSS": [("equity", ">=", 80)],
    "Value": [("equity", ">=", 65)],
    "Contra": [("equity", ">=", 65)],
    "Dividend Yield": [("equity", ">=", 65)],
    "Sectoral/Thematic": [("equity", ">=", 80)],
}


# ----------------------------------------------------------- reading names and ISINs
def _is_equity_isin(isin: str) -> bool:
    if isinstance(isin, str) and len(isin) == 12 and not isin.startswith("IN"):
        return True    # foreign security held by an international fund (stock or overseas fund unit)
    # Indian ISIN: IN + issuer-type(E) + 4 company + 2 security type ('01' = equity shares)
    return isinstance(isin, str) and len(isin) == 12 and isin.startswith("INE") and isin[7:9] == "01"


def _clean_title(t: str) -> str:
    t = re.sub(r"\s+", " ", str(t)).strip()
    m = re.search(r"(?i)portfolio (statement )?of (.+?)( as on| for the|$).*", t)
    if m:
        t = m.group(2)
    t = re.sub(r"(?i)^(scheme name|name of the scheme)\s*[:\-]\s*", "", t)
    t = re.split(r"(?i)\s*[\(\-–]\s*(an open|open[- ]ended|formerly|erstwhile|the scheme has|scheme has)", t)[0]
    return t.strip(" -:")


# ----------------------------------------------------------- mapping sheets -> schemes
def _norm(s: str) -> str:
    s = s.lower()
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"\b(direct|regular|plan|growth|option|idcw|the|scheme|an open ended.*)\b", " ", s)
    return re.sub(r"[^a-z0-9&]+", " ", s).strip()


def _strip_brand(s: str, amc: str) -> str:
    words = [w for w in re.findall(r"[a-z0-9]+", (amc or "").lower()) if w not in ("mutual", "fund", "india")]
    for w in words:
        s = re.sub(rf"\b{w}\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


_MONTHS = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*"


def _title_from_file(fname: str) -> str:
    """'hsbc-small-cap-fund-31-oct-2026.xlsx' -> 'hsbc small cap fund' (for files that hold one portfolio and title
    their sheet with a code such as 'HEMIDF')"""
    s = re.sub(r"\.(xlsx?|xlsm|xlsb|csv)$", "", fname, flags=re.I)
    s = re.sub(r"[_\-.]+", " ", s)
    s = re.sub(rf"\b\d{{1,2}}\s*{_MONTHS}\s*\d{{2,4}}\b|\b{_MONTHS}\s*(?:\d{{1,2}}\s*)?\d{{4}}\b", " ", s, flags=re.I)
    s = re.sub(r"(?i)\b(monthly|portfolio|portfolios|report|disclosure|mp|final)\b|\b\d+\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


_GUARD = ["arbitrage", "hybrid", "balanced", "savings", "debt", "liquid", "etf", "overnight", "multi asset",
          "fund of fund", "fof", "gold", "silver", "retirement", "children", "bond", "gilt", "income", "money market"]


def _cat_words(s: str) -> set:
    """The SEBI-category words in a scheme name or sheet title. Two names that carry different ones are different
    schemes, however similar the rest (Nov 2026: 'Motilal Oswal Midcap Fund' scored 0.87 against 'Motilal Oswal
    Flexi Cap Fund'; 'HSBC Small Cap Fund' 0.84 against 'HSBC Multi Cap Fund')."""
    t = " " + re.sub(r"[^a-z0-9&]+", " ", (s or "").lower()) + " "
    for a_, b_ in (("midcap", "mid cap"), ("smallcap", "small cap"), ("largecap", "large cap"), ("largemid", "large mid"), ("flexicap", "flexi cap"),
                   ("multicap", "multi cap"), ("tax saver", "elss"), ("taxsaver", "elss")):
        t = t.replace(a_, b_)
    out = set()
    if re.search(r" large (and |& ?)?mid", t):
        out.add("large&mid")
        t = re.sub(r" large (and |& ?)?mid( cap)?", " ", t)
    for w in ("large cap", "mid cap", "small cap", "multi cap", "flexi cap", "focused", "value", "contra", "elss",
              "dividend yield", "index"):
        if f" {w} " in t:
            out.add(w)
    return out


@functools.lru_cache(maxsize=None)
def _likeness(a: str, b: str, amc: str) -> float:
    """How alike two scheme names are, with or without the fund house's own name in them."""
    return max(difflib.SequenceMatcher(None, *p).ratio() for p in ((a, b), (_strip_brand(a, amc), _strip_brand(b, amc))))


def map_to_schemes(parsed, universe: pd.DataFrame, cutoff=0.80) -> pd.DataFrame:
    """Match each portfolio (engine/portfolios.py: titles, holdings, file, fund house) to a pair_key, only among the schemes
    of its own fund house. A fund house we do not know matches nothing."""
    base = universe.drop_duplicates("pair_key")[["pair_key", "name", "amc"]].copy()
    base["n"] = base["name"].map(_norm)
    alias_f = C.MANUAL / "scheme_aliases.csv"      # columns: sheet_title, scheme_name  (exact AMFI scheme name)
    aliases = {}
    if alias_f.exists():
        al = pd.read_csv(alias_f)
        nm2pk = dict(zip(base["name"].str.lower().str.strip(), base["pair_key"]))
        aliases = {_norm(t): nm2pk.get(str(n).lower().strip()) for t, n in zip(al.sheet_title, al.scheme_name)}
    rows = []
    per_file = {}
    for _, _, fname, folder in parsed:
        per_file[(folder, fname)] = per_file.get((folder, fname), 0) + 1
    for cands, df, fname, amc in parsed:
        if per_file[(amc, fname)] == 1 and _title_from_file(fname):   # one portfolio per file: its name is a title too
            cands = list(cands) + [_title_from_file(fname)]
        hit = next((aliases[_norm(t)] for t in cands if aliases.get(_norm(t))), None)
        if hit:
            rows.append({"title": cands[0], "file": fname, "amc": None, "score": 1.0, "pair_key": hit, "holdings": df})
            continue
        pool = base[base.amc == amc]
        best = (0.0, None, None)
        for t in cands:
            tn = _norm(t)
            if not tn:
                continue
            same = pool[pool.n == tn]
            for pk, n in zip(*((same if len(same) else pool)[c] for c in ("pair_key", "n"))):     # an exact name needs no search
                r = _likeness(tn, n, amc)
                if r > best[0]:
                    best = (r, pk, t)
        ok = best[0] >= cutoff
        if ok:   # reject hybrid/arbitrage/ETF etc. sheets matched to a similarly named equity fund
            # a former name in brackets does not count: 'Sundaram Focused Fund (Formerly Known as Principal Focused Multicap Fund)'
            tl, nm = (re.sub(r"\((formerly|erstwhile|earlier|ex)\b.*", " ", " ".join(x.lower().split()))
                      for x in (best[2] or "", base.loc[base.pair_key == best[1], "name"].iloc[0]))
            ok = not any(w in tl and w not in nm for w in _GUARD)
            ct, cn = _cat_words(tl), _cat_words(nm)
            ok = ok and not (ct and cn and ct != cn)      # a Midcap sheet never lands on a Flexi Cap fund
        rows.append({"title": best[2] or (cands[0] if cands else ""), "file": fname, "amc": amc,
                     "score": round(best[0], 2), "pair_key": best[1] if ok else None, "holdings": df})
    out = pd.DataFrame(rows)
    # if two sheets claim one scheme, keep the better match
    return out.sort_values("score", ascending=False)


# ----------------------------------------------------------- market-cap list
def load_mcap_list(path: Path | None = None) -> pd.Series | None:
    """AMFI list -> Series ISIN -> 'large'/'mid'/'small'. Columns detected loosely."""
    path = path or (C.MANUAL / "amfi_mcap.xlsx")
    if not path.exists():
        return None
    raw = pd.read_excel(path, header=None)
    h = next(i for i in range(30) if any("isin" in str(v).lower() for v in raw.iloc[i]))
    df = raw.iloc[h + 1:].copy()
    df.columns = [str(c).strip().lower() for c in raw.iloc[h]]
    icol = next(c for c in df.columns if "isin" in c)
    ccol = next((c for c in df.columns if "categor" in c), None)
    rcol = next((c for c in df.columns if "sr" in c or "rank" in c), None)
    if ccol is not None:
        cat = df[ccol].astype(str).str.lower().str.extract(r"(large|mid|small)")[0]
    else:
        rk = pd.to_numeric(df[rcol], errors="coerce")
        cat = pd.cut(rk, [0, 100, 250, 1e9], labels=["large", "mid", "small"]).astype(str)
    s = pd.Series(cat.values, index=df[icol].astype(str).str.strip().str.upper())
    rank = pd.to_numeric(df[rcol], errors="coerce") if rcol else None
    s.attrs["rank"] = pd.Series(rank.values, index=s.index) if rank is not None else None
    return s.dropna()


# ----------------------------------------------------------- metrics
def _check(val, op, lim):
    return val >= lim if op == ">=" else val <= lim


class Top(dict):
    """The top holdings kept in a table's .attrs. pandas copies .attrs in full at every column it reads; this is never changed
    in place, so the copy can be itself (minutes of a monthly run)."""
    def __deepcopy__(self, memo):
        return self


def portfolio_metrics(df: pd.DataFrame, category: str, mcap: pd.Series | None) -> dict:
    eq = df[df.is_equity]
    w = eq.groupby("isin").weight.sum()
    m = {
        "equity_pct": w.sum(),
        "cash_other_pct": max(0.0, 100 - df.weight.sum()) + df[~df.is_equity].weight.sum(),
        "n_stocks": int((w > 0).sum()),
        "top10_pct": w.nlargest(10).sum(),
        "effective_n": 1 / ((w / w.sum()) ** 2).sum() if w.sum() > 0 else np.nan,
    }
    if eq.industry.astype(str).str.len().gt(1).any():
        sec = eq.groupby("industry").weight.sum()
        m["top_sector"] = sec.idxmax()
        m["top_sector_pct"] = sec.max()
    if mcap is not None and len(w):
        cls = w.index.map(lambda i: mcap.get(i, "unclassified"))
        mix = w.groupby(cls).sum()
        for k in ("large", "mid", "small", "unclassified"):
            m[f"{k}_pct"] = float(mix.get(k, 0.0))
        rank = mcap.attrs.get("rank")
        if rank is not None:
            rk = w.index.map(lambda i: rank.get(i, np.nan))
            m["beyond500_pct"] = float(w[(pd.Series(rk, index=w.index) > 500) | pd.isna(rk)].sum())
    # mandate
    rules = MANDATES.get(category, [])
    breaches = []
    for key, op, lim in rules:
        val = m.get("equity_pct") if key == "equity" else m.get("n_stocks") if key == "n_stocks" else m.get(f"{key}_pct")
        # 3-point tolerance: AMFI's cap list changes twice a year (with a 1-month rebalancing window) and
        # month-end classification lags; only a clear shortfall counts as a breach
        tol = 0 if key == "n_stocks" else 3
        if op == ">=" and key in ("large", "mid", "small"):
            # holdings missing from AMFI's list (mostly stocks listed since the list was cut) get the benefit of the
            # doubt: a breach must hold even if all of them counted towards the rule
            val = None if val is None else val + float(m.get("unclassified_pct") or 0)
        if val is not None and not np.isnan(val) and not _check(val + (tol if op == ">=" else -tol), op, lim):
            breaches.append(f"{key} {val:.0f} (needs {op}{lim})")
    m["mandate_ok"] = 0 if breaches else 1
    m["mandate_breaches"] = "; ".join(breaches)
    return m


def active_share(w_f: pd.Series, w_b: pd.Series) -> float:
    a, b = w_f / w_f.sum(), w_b / w_b.sum()
    idx = a.index.union(b.index)
    return 0.5 * (a.reindex(idx, fill_value=0) - b.reindex(idx, fill_value=0)).abs().sum() * 100


def analyse(month: str, universe_with_peers: pd.DataFrame, parsed: list[tuple], prev_month: str | None = None, log=print) -> pd.DataFrame:
    """One row of portfolio measures per fund. `parsed`: the month's portfolios (engine/portfolios.py: load or collect)."""
    from .portfolios import match
    folder = HOLD_DIR / month
    ok, refused = match(parsed, universe_with_peers)
    log(f"  holdings: {len(parsed)} portfolios, {len(ok)} matched to schemes, {len(refused)} refused on their weights")
    if not len(ok):
        return pd.DataFrame()
    folder.mkdir(parents=True, exist_ok=True)
    ok.drop(columns="holdings").to_csv(folder / "_mapping_report.csv", index=False)

    mcap = load_mcap_list()
    meta = universe_with_peers.drop_duplicates("pair_key").set_index("pair_key")
    weights = {pk: h[h.is_equity].groupby("isin").weight.sum() for pk, h in zip(ok.pair_key, ok.holdings)}

    # benchmark proxy portfolios: holdings of index funds tracking each benchmark (median across funds)
    bench_w = {}
    for b, g in meta[meta.category == "Index Fund"].groupby("benchmark"):
        ws = [weights[pk] for pk in g.index if pk in weights]
        if ws:
            bench_w[b] = pd.concat(ws, axis=1).fillna(0).median(axis=1)

    rows = []
    for pk, h, source, as_on in zip(ok.pair_key, ok.holdings, ok.source, ok.as_on):
        cat = meta.at[pk, "category"]
        m = portfolio_metrics(h, cat, mcap)
        m["pair_key"], m["holdings_source"], m["holdings_as_on"] = pk, source, as_on
        b = meta.at[pk, "benchmark"]
        if cat != "Index Fund":
            if isinstance(b, str) and b in bench_w:
                m["active_share"], m["active_share_basis"] = active_share(weights[pk], bench_w[b]), f"vs {b} index funds"
            else:   # peer-average portfolio fallback
                peers = [weights[p] for p in meta.index[(meta.peer_group == meta.at[pk, "peer_group"])] if p in weights and p != pk]
                if len(peers) >= 3:
                    pav = pd.concat(peers, axis=1).fillna(0).mean(axis=1)
                    m["active_share"], m["active_share_basis"] = active_share(weights[pk], pav), "vs peer average"
        rows.append(m)
    out = pd.DataFrame(rows)

    # month-on-month turnover proxy & style drift
    if prev_month and (HOLD_DIR / prev_month / "_weights.csv").exists():
        prev = pd.read_csv(HOLD_DIR / prev_month / "_weights.csv")
        pw = {pk: g.set_index("isin").weight for pk, g in prev.groupby("pair_key")}
        out["turnover_1m"] = out.pair_key.map(lambda pk: active_share(weights[pk], pw[pk]) if pk in pw else np.nan)
        if (HOLD_DIR / prev_month / "holdings_metrics.csv").exists():
            pm = pd.read_csv(HOLD_DIR / prev_month / "holdings_metrics.csv").set_index("pair_key")
            for k in ("large_pct", "mid_pct", "small_pct"):
                if k in out and k in pm:
                    out[f"drift_{k}"] = out[k] - out.pair_key.map(pm[k])
    long = pd.concat([w.rename("weight").reset_index().assign(pair_key=pk) for pk, w in weights.items()])
    long.to_csv(folder / "_weights.csv", index=False)
    # validation: quarantine portfolios that cannot be the scheme's (wrong sheet mapped / partial parse)
    cat = out.pair_key.map(meta["category"])
    nm = out.pair_key.map(meta["name"]).fillna("").str.lower()
    foreign = nm.str.contains("asian|global|international|us |nasdaq|taiwan|japan|china|world|overseas")
    reason = pd.Series("", index=out.index)
    reason[(out.n_stocks < 5)] = "fewer than 5 equity holdings"
    reason[(out.equity_pct < 50) & ~foreign & (reason == "")] = "equity < 50% of NAV for an equity scheme"
    reason[(out.equity_pct > 102) & (reason == "")] = "weights sum > 102% (double-counted rows)"
    out["validation"] = reason.replace("", "ok")
    out.to_csv(folder / "holdings_metrics.csv", index=False)
    bad = set(out.pair_key[out.validation != "ok"])
    out = out[out.validation == "ok"].copy()
    ok = ok[~ok.pair_key.isin(bad)]
    log(f"  holdings validation: {len(bad)} portfolios quarantined")
    top = {}
    for pk, h in zip(ok.pair_key, ok.holdings):
        e = h[h.is_equity].groupby("isin").agg(security=("security", "first"), weight=("weight", "sum"))
        e = e.sort_values("weight", ascending=False)
        top[pk] = [[i, str(n)[:40], round(float(w), 2)] for i, n, w in zip(e.index, e["security"], e["weight"]) if w > 0.05]
    out.attrs["top"] = Top(top)
    import json as _json
    (folder / "_top.json").write_text(_json.dumps(top, separators=(",", ":")))
    out.to_csv(folder / "holdings_valid.csv", index=False)
    return out


def latest_cached_month(before: str | None = None) -> str | None:
    """Most recent month (YYYY-MM) with parsed holdings on disk, optionally strictly before `before`."""
    done = sorted(p.name for p in HOLD_DIR.glob("20??-??") if (p / "holdings_valid.csv").exists())
    if before:
        done = [m for m in done if m < before]
    return done[-1] if done else None


def with_fallback(hold: pd.DataFrame, month: str, log=print, same_month: pd.DataFrame | None = None) -> tuple[pd.DataFrame, str]:
    """Fill funds missing from `month` with their latest earlier parsed portfolio.

    - nothing parsed for `month` (portfolios not published yet, downloads blocked): use the previous month whole
    - some AMCs missing (late publishers, a failed download): carry those funds' previous portfolio forward
    Each row records the month its portfolio is from in `holdings_month`.
    `same_month`: what was already parsed for `month` before this run (a re-run keeps those portfolios).
    Returns (holdings, month the site should show as the holdings month).
    """
    if len(hold):
        hold = hold.copy()
        hold["holdings_month"] = month          # newly parsed portfolios are this month's
    if same_month is not None and len(same_month):
        keep = same_month[~same_month.pair_key.isin(hold.pair_key)] if len(hold) else same_month
        keep = keep.copy()
        if "holdings_month" not in keep.columns:
            keep["holdings_month"] = month
        keep["holdings_month"] = keep["holdings_month"].fillna(month)   # carried-forward rows keep their own month
        if len(keep):
            top = {**same_month.attrs.get("top", {}), **(hold.attrs.get("top", {}) if len(hold) else {})}
            hold = pd.concat([hold, keep], ignore_index=True) if len(hold) else keep.copy()
            hold.attrs["top"] = Top(top)
            log(f"  holdings: kept {len(keep)} portfolios already parsed for {month} that this run did not re-download")
    prev_m = latest_cached_month(before=month)
    if not prev_m:
        return hold, month
    prev = load_cached(prev_m)
    if not len(prev):
        return hold, month
    prev = prev.copy()
    prev["holdings_month"] = prev.get("holdings_month", prev_m)
    if not len(hold):
        log(f"  holdings: nothing parsed for {month}; re-using {len(prev)} portfolios from {prev_m}")
        return prev, prev_m
    carry = prev[~prev.pair_key.isin(hold.pair_key)].copy()
    for c in [c for c in carry.columns if c == "turnover_1m" or c.startswith("drift_")]:
        carry[c] = np.nan   # month-on-month measures are not valid for a carried-forward portfolio
    top = dict(prev.attrs.get("top", {}))
    mine = set(carry.pair_key)
    top = {k: v for k, v in top.items() if k in mine}
    out = pd.concat([hold, carry], ignore_index=True)
    out.attrs["top"] = Top({**top, **hold.attrs.get("top", {})})
    log(f"  holdings: {len(hold)} portfolios from {month}, {len(carry)} carried forward from {prev_m} "
        f"(AMCs not published / not downloaded) -> {len(out)} total")
    return out, month


_FINGERPRINT = ["n_stocks", "top10_pct", "large_pct", "mid_pct", "small_pct", "equity_pct"]


def relabel_copies(hold: pd.DataFrame, month: str) -> pd.DataFrame:
    """Rows labelled `month` that are identical to the fund's portfolio in the previous parsed month are copies carried
    forward (a Nov 2026 re-run relabelled them): give them back their real month, so the two-month mandate rule does
    not count one portfolio twice and pages show the right portfolio date."""
    if not len(hold) or "holdings_month" not in hold.columns:
        return hold
    prev_m = latest_cached_month(before=month)
    if not prev_m:
        return hold
    prev = load_cached(prev_m)
    cols = [c for c in _FINGERPRINT if c in hold.columns and c in prev.columns]
    if not len(prev) or not cols:
        return hold
    pv = prev.drop_duplicates("pair_key").set_index("pair_key")[cols + (["holdings_month"] if "holdings_month" in prev.columns else [])]
    hold = hold.copy()
    n = 0
    for i, r in hold[hold["holdings_month"].fillna(month) == month].iterrows():
        if r["pair_key"] not in pv.index:
            continue
        q = pv.loc[r["pair_key"]]
        same = all((pd.isna(r[c]) and pd.isna(q[c])) or (pd.notna(r[c]) and pd.notna(q[c]) and abs(float(r[c]) - float(q[c])) < 1e-9) for c in cols)
        if same:
            hold.at[i, "holdings_month"] = q["holdings_month"] if "holdings_month" in q and pd.notna(q.get("holdings_month")) else prev_m
            n += 1
    if n:
        hold.attrs["relabelled"] = n
    return hold


_BREACH = re.compile(r"(large|mid|small) (\d+(?:\.\d+)?) \(needs >=(\d+)\)")


def recheck_mandates(hold: pd.DataFrame) -> pd.DataFrame:
    """Re-apply today's mandate rule to portfolios parsed earlier: a market-cap shortfall is kept only if it holds
    with the holdings missing from AMFI's list counted towards the rule (see portfolio_metrics)."""
    if not len(hold) or "mandate_ok" not in hold.columns or "unclassified_pct" not in hold.columns:
        return hold
    hold = hold.copy()
    for i in hold.index[(hold["mandate_ok"] == 0) & hold["mandate_breaches"].notna()]:
        keep = []
        for part in str(hold.at[i, "mandate_breaches"]).split("; "):
            mm = _BREACH.fullmatch(part.strip())
            if mm:
                val = float(hold.at[i, f"{mm.group(1)}_pct"]) if pd.notna(hold.at[i, f"{mm.group(1)}_pct"]) else np.nan
                val += float(hold.at[i, "unclassified_pct"] or 0) if pd.notna(hold.at[i, "unclassified_pct"]) else 0
                if np.isfinite(val) and val + 3 >= float(mm.group(3)):
                    continue
            keep.append(part)
        hold.at[i, "mandate_breaches"] = "; ".join(keep) if keep else np.nan
        hold.at[i, "mandate_ok"] = 0 if keep else 1
    return hold


def add_prev_mandate(hold: pd.DataFrame, month: str) -> pd.DataFrame:
    """mandate_ok_prev = the fund's mandate result in the latest earlier parsed month (NaN if none).
    Rows carried forward from an earlier month are compared with the month before their own portfolio."""
    hold = hold.copy()
    hold["mandate_ok_prev"] = np.nan
    if "mandate_ok" not in hold.columns:
        return hold
    hm = hold["holdings_month"] if "holdings_month" in hold.columns else pd.Series(month, index=hold.index)
    for m in sorted(set(hm.fillna(month))):
        prev_m = latest_cached_month(before=m)
        if not prev_m:
            continue
        prev = recheck_mandates(load_cached(prev_m))
        if not len(prev) or "mandate_ok" not in prev.columns:
            continue
        mp = prev.drop_duplicates("pair_key").set_index("pair_key")["mandate_ok"]
        rows = hm.fillna(month) == m
        hold.loc[rows, "mandate_ok_prev"] = hold.loc[rows, "pair_key"].map(mp)
    return hold


def save_cached(hold: pd.DataFrame, month: str) -> None:
    import json as _json
    folder = HOLD_DIR / month
    folder.mkdir(parents=True, exist_ok=True)
    hold.to_csv(folder / "holdings_valid.csv", index=False)
    (folder / "_top.json").write_text(_json.dumps(hold.attrs.get("top", {}), separators=(",", ":")))


def load_cached(month: str) -> pd.DataFrame:
    """Parsed results of a previous analyse() run (used by the daily refresh; raw AMC files are not kept in git)."""
    import json as _json
    folder = HOLD_DIR / month
    if not (folder / "holdings_valid.csv").exists():
        return pd.DataFrame()
    out = pd.read_csv(folder / "holdings_valid.csv")
    out.attrs["top"] = Top(_json.loads((folder / "_top.json").read_text()) if (folder / "_top.json").exists() else {})
    return out
