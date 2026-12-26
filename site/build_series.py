"""Month-end NAV and index (TRI) series for the website's charts and calculators.

Runs in the GitHub workflows after run_monthly.py, while the NAV and TRI caches (data/nav/, data/raw/tri.csv,
not committed) are on disk. Writes:
  site/data/series/<category-slug>.json  {months:[YYYY-MM...], nav:{code:[nav or null...]}, last:{code:[date, nav]}}
  site/data/series/bench.json            {months:[...], tri:{index name:[level or null...]}, last:{name:[date, level]}}
  site/data/nav/                         daily and weekly points for the fund-page charts
If the caches are missing (e.g. a local run without downloads), it leaves the existing files alone.
"""
import json
import math
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import config as C  # noqa: E402

OUT = ROOT / "site" / "data"
SER = OUT / "series"
START = "2008-01"   # far enough back for 15-year SIPs; keeps files small


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def sig(v, n=6):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    return float(f"{v:.{n}g}")


def face_value_clean(nav: pd.Series) -> pd.Series:
    """Debt NAVs: a one-day move of -40% or +60% is a face-value change (e.g. UTI Liquid, Rs 4,700 to Rs 470 units),
    not a return. Same rule as engine.metrics.debt_clean, but scaled to today's NAV so the chart ends at the real
    current price and the history is restated in today's units."""
    s = nav.dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    r = s.pct_change()
    bad = (r <= -0.4) | (r >= 0.6)
    if not bad.any():
        return s
    r[bad] = 0.0
    c = (1 + r.fillna(0)).cumprod()
    return s.iloc[-1] * c / c.iloc[-1]


def month_end(series: pd.Series, months: pd.PeriodIndex) -> list:
    s = series.dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    m = s.groupby(s.index.to_period("M")).last()
    return [sig(m.get(p)) for p in months]


FINE = OUT / "nav"   # daily and weekly points for the fund-page charts


def _pack(s: pd.Series, base: pd.Timestamp) -> dict:
    """{s: first date, d: day gaps, v: values}: dates as gaps in days keep the files small"""
    days = ((s.index - base).days).tolist()
    return {"s": str(base.date()), "d": [days[0]] + [b - a for a, b in zip(days, days[1:])], "v": [sig(v) for v in s.tolist()]}


def _fine(s: pd.Series, me: pd.Timestamp) -> pd.Series:
    """up to the last month end: weekly points for 3 years, daily for the last 13 months"""
    s = s[s.index <= me].dropna()
    cut = me - pd.DateOffset(months=13)
    wk = s[(s.index > me - pd.DateOffset(years=3)) & (s.index <= cut)].resample("W-FRI").last().dropna()
    return pd.concat([wk, s[s.index > cut]]).sort_index()


def fine_navs(funds, nav_dir, tri, end):
    """site/data/nav/<code>.json (to the last month end; rewritten once a month, so the repository grows little) and
    site/data/nav/recent-<category>.json + recent-bench.json (the days since; small, daily). bench.json for the indices."""
    FINE.mkdir(parents=True, exist_ok=True)
    me = (end.to_period("M") - 1).to_timestamp(how="end").normalize()
    stamp, recent, n = str(me.date()), {}, 0
    for f in funds:
        p = nav_dir / f"{int(f['code'])}.csv"
        if not p.exists():
            continue
        d = pd.read_csv(p, parse_dates=["date"]).set_index("date")["nav"].sort_index()
        d = d[~d.index.duplicated(keep="last")]
        if f.get("asset_class") == "Debt":
            d = face_value_clean(d)
        out = FINE / f"{int(f['code'])}.json"
        h = _fine(d, me)
        if len(h) >= 5:
            old = json.loads(out.read_text()) if out.exists() else {}
            if old.get("u") != stamp:
                out.write_text(json.dumps({"u": stamp, **_pack(h, h.index[0])}, separators=(",", ":")))
                n += 1
        r = d[d.index > me].dropna()
        if len(r):
            recent.setdefault(slug(f["category"]), {})[str(f["code"])] = _pack(r, me)
    for cat, body in recent.items():
        (FINE / f"recent-{cat}.json").write_text(json.dumps({"u": stamp, "nav": body}, separators=(",", ":")))
    benches = sorted({f.get("benchmark") for f in funds if f.get("benchmark") in tri.columns})
    bh, br = {}, {}
    for b in benches:
        s = tri[b].dropna().sort_index()
        h = _fine(s, me)
        if len(h) >= 5:
            bh[b] = _pack(h, h.index[0])
        r = s[s.index > me]
        if len(r):
            br[b] = _pack(r, me)
    bp = FINE / "bench.json"
    if (json.loads(bp.read_text()).get("u") if bp.exists() else None) != stamp:
        bp.write_text(json.dumps({"u": stamp, "tri": bh}, separators=(",", ":")))
    (FINE / "recent-bench.json").write_text(json.dumps({"u": stamp, "tri": br}, separators=(",", ":")))
    print(f"fine NAVs: {n} fund files rewritten (to {stamp}), {len(recent)} recent files")


def main():
    funds = json.loads((OUT / "funds.json").read_text())
    nav_dir = C.NAV_DIR
    tri_p = C.RAW / "tri.csv"
    if not nav_dir.exists() or not any(nav_dir.glob("*.csv")) or not tri_p.exists():
        print("series: NAV/TRI caches not on disk; keeping existing series")
        return 0
    tri = pd.read_csv(tri_p, index_col=0, parse_dates=True)
    end = max(pd.Timestamp(f["nav_date"]) for f in funds if f.get("nav_date"))
    # completed months only: these files change once a month; today's NAVs live in last.json (tiny, daily)
    months = pd.period_range(START, end.to_period("M") - 1, freq="M")
    mlist = [str(p) for p in months]
    SER.mkdir(parents=True, exist_ok=True)

    by_cat, last = {}, {}
    for f in funds:
        p = nav_dir / f"{int(f['code'])}.csv"
        if not p.exists():
            continue
        d = pd.read_csv(p, parse_dates=["date"]).set_index("date")["nav"]
        if f.get("asset_class") == "Debt":
            d = face_value_clean(d)
        by_cat.setdefault(f["category"], {})[str(f["code"])] = month_end(d, months)
        d = d.dropna().sort_index()
        last[str(f["code"])] = [str(d.index[-1].date()), sig(d.iloc[-1])]
    fine_navs(funds, nav_dir, tri, end)
    sizes = {}
    for cat, nav in by_cat.items():
        body = {"months": mlist, "nav": nav}
        path = SER / f"{slug(cat)}.json"
        path.write_text(json.dumps(body, separators=(",", ":")))
        sizes[cat] = path.stat().st_size // 1024

    benches = sorted({f.get("benchmark") for f in funds if f.get("benchmark") in tri.columns})
    btri, blast = {}, {}
    for b in benches:
        s = tri[b].dropna()
        btri[b] = month_end(s, months)
        blast[b] = [str(s.index[-1].date()), sig(s.iloc[-1])]
    (SER / "bench.json").write_text(json.dumps({"months": mlist, "tri": btri}, separators=(",", ":")))
    (SER / "last.json").write_text(json.dumps({"as_of": str(end.date()), "nav": last, "tri": blast}, separators=(",", ":")))

    print("series:", len(by_cat), "categories", sizes, "| bench", len(btri))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:   # never block the data refresh: the charts stay at their last version and tools/audit.py says so (C0)
        import traceback
        traceback.print_exc()
        print("series: FAILED (site keeps the previous series)")
        sys.exit(0)
