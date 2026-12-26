"""The year-by-year table on /method/: how often funds rated A+, A, B and C were ahead of their index one year later.

    python tools/method_results.py      writes site/method_results.json

Run it again whenever the test of the equity rules is run again (audit/live/). It reads the letters the present rules would
have given at each month-end (rated_v8.csv.gz), month-end NAVs and total-return indices, and changes nothing in the engine.
A figure is the plain average over the categories (Regular and Direct plans counted apart, then averaged), the same way as
site/model_backtest.json, so the two windows printed beside it are its parts. A fund that closed keeps its last standing."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
L = ROOT / "audit" / "live"
LETTERS = ("A+", "A", "B", "C")
LEFT_OUT = "Dividend Yield"        # too few funds in most months; also left out of model_backtest.json's averages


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
    f = r.shift(-12) / r - 1
    f[f.index > tri.index.max() - pd.DateOffset(months=12)] = np.nan
    f = f.stack().rename("fwd")
    f.index.names = ["t", "code"]
    m = m.merge(f.reset_index(), on=["t", "code"], how="left")
    m = m[m.fwd.notna() & (m.cat != LEFT_OUT)].copy()
    m["ahead"] = m.fwd > 0
    return m


def share(m, by):
    out = {}
    for t in (*LETTERS, "all"):
        x = m if t == "all" else m[m.tier == t]
        out[t] = x.groupby([by, "cat", "plan_type"]).ahead.mean().groupby([by, "cat"]).mean().groupby(by).mean()
    return pd.DataFrame(out)


def main():
    m = table()
    m["y"] = m.t.dt.year
    m["w"] = np.where((m.t >= "2018-06-01") & (m.t <= "2020-02-29"), "pre", np.where(m.t >= "2020-04-01", "post", "x"))
    n = m[m.tier == "A+"].groupby("y").code.nunique()
    y, w = share(m, "y"), share(m, "w")
    d = {"from": f"{m.t.min():%Y-%m}", "to": f"{m.t.max():%Y-%m}", "funds": int(m.code.nunique()), "categories": int(m.cat.nunique()),
         "years": {str(k): {**{c: round(float(v), 4) for c, v in r.items() if v == v}, "n_aplus": int(n.get(k, 0))} for k, r in y.iterrows()},
         "windows": {k: {c: round(float(v), 4) for c, v in w.loc[k].items()} for k in ("pre", "post")}}
    bt = json.loads((ROOT / "site" / "model_backtest.json").read_text(encoding="utf-8"))["categories"]
    for k in ("pre", "post"):          # the two sources must agree, or one of them is out of date
        for t in LETTERS:
            a = float(np.mean([c[k]["tiers"][t] for c in bt.values() if t in c.get(k, {}).get("tiers", {})]))
            assert abs(a - d["windows"][k][t]) < .012, (k, t, a, d["windows"][k][t])
    (ROOT / "site" / "method_results.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
    print(json.dumps(d, indent=1))


if __name__ == "__main__":
    main()
