"""The year-by-year table on /method/: how often funds rated A+, A, B and C were ahead of their index one year later.

    python tools/method_results.py      writes site/method_results.json

Run it again whenever the test of the equity rules is run again (audit/live/). It reads the letters
the present rules would have given at each month-end (rated_v8.csv.gz), month-end NAVs and total-return indices, and changes
nothing in the engine. Regular plans only, the plans this site rates. Every rating counts once, so "of every 100 ratings" is
exactly that; averaging the ten kinds instead would let a kind with six ratings weigh as much as one with six hundred.
A share resting on fewer than 30 ratings is null, and the page prints a dash. A fund that closed keeps its last standing."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
L = ROOT / "audit" / "live"
LETTERS = ("A+", "A", "B", "C")
LEFT_OUT = "Dividend Yield"        # too few funds in most months
ENOUGH = 30                        # ratings; fewer than this and the share is not printed


def table():
    m = pd.read_csv(L / "rated_v8.csv.gz", low_memory=False)
    m["cat"] = m.category.replace({"Value": "Value / Contra", "Contra": "Value / Contra"})
    m = m[m.score.notna()].copy()
    m["t"] = pd.PeriodIndex(m.month, freq="M").to_timestamp("M")
    m = m[m.groupby(["month", "peer_group", "plan_type"]).code.transform("size") >= 5]
    nav, tri = (pd.read_csv(L / f, index_col=0, parse_dates=True) for f in ("nav_me.csv.gz", "tri_me.csv.gz"))
    for d in (nav, tri):
        d.index = d.index.to_period("M").to_timestamp("M")
    rel = {}
    for c, b in m.groupby("code").benchmark.agg(lambda x: x.mode().iloc[0]).items():
        if str(c) in nav and b in tri:
            s = nav[str(c)] / tri[b]
            r = s.loc[:s.last_valid_index()].ffill().reindex(tri.index).ffill()
            r[tri.index > tri[b].last_valid_index()] = np.nan
            rel[c] = r
    r = pd.DataFrame(rel)
    for name, months in (("ahead", 12), ("ahead3", 36)):
        f = r.shift(-months) / r - 1
        f[f.index > tri.index.max() - pd.DateOffset(months=months)] = np.nan
        f = f.stack().rename(name)
        f.index.names = ["t", "code"]
        m = m.merge(f.reset_index(), on=["t", "code"], how="left")
        m[name] = (m[name] > 0).where(m[name].notna()).astype(float)
    return m[m.ahead.notna() & (m.cat != LEFT_OUT) & (m.plan_type == "Regular")].copy()


def share(m, col="ahead"):
    """{letter: share ahead, "all": ..., "n": {letter: ratings}}; a share on fewer than ENOUGH ratings is None"""
    g = {t: (m if t == "all" else m[m.tier == t])[col].dropna() for t in (*LETTERS, "all")}
    return {**{t: round(float(x.mean()), 4) if len(x) >= ENOUGH else None for t, x in g.items()}, "n": {t: len(x) for t, x in g.items()}}


def main():
    m = table()
    w = {"pre": m[(m.t >= "2018-06-01") & (m.t <= "2020-02-29")], "post": m[m.t >= "2020-04-01"]}
    d = {"plans": "Regular", "from": f"{m.t.min():%Y-%m}", "to": f"{m.t.max():%Y-%m}", "funds": int(m.code.nunique()),
         "years": {str(y): share(x) for y, x in m.groupby(m.t.dt.year)},
         "windows": {k: share(x) for k, x in w.items()}, "windows_3y": {k: share(x, "ahead3") for k, x in w.items()},
         "kinds": {c: {k: share(x[x.cat == c]) for k, x in w.items()} for c in sorted(m.cat.unique())}}
    (ROOT / "site" / "method_results.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
    for k in ("years", "windows", "windows_3y", "kinds"):
        for a, b in d[k].items():
            print(k, a, b)


if __name__ == "__main__":
    main()
