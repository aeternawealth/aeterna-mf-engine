"""Early letters (engine/early.py): only for young funds, never above A, and no rated fund moves."""
import numpy as np
import pandas as pd

from engine import early


def frame(cat, group, asset):
    n = 20
    d = pd.DataFrame({"code": range(n), "category": cat, "peer_group": group, "plan_type": "Regular", "asset_class": asset, "gate": "ok", "tier": "B", "age_years": 8.0,
                      "score": np.linspace(20, 80, n), "market_mode": "normal", "mandate_ok": 1.0, "mandate_ok_prev": 1.0, "manual_flags": None})
    for k in ("mom_1m", "mom_3m", "mom_6m", "mom_12m", "excess_1M", "excess_3M", "excess_6M", "excess_1Y"):
        d[k] = np.linspace(-.1, .1, n)
    young = d.iloc[[0, 0, 0, 0]].copy()
    young["code"], young["gate"], young["tier"], young["score"] = [100, 101, 102, 103], "track record too short", "Unrated", np.nan
    young["age_years"] = [1.0, 1.0, .3, 1.0]
    for k in [c for c in d if c.startswith(("mom_", "excess_"))]:
        young[k] = [.5, -.5, .5, .5]
    young["mandate_ok"], young["mandate_ok_prev"] = [1, 1, 1, 0], [1, 1, 1, 0]
    return pd.concat([d, young], ignore_index=True)


def letters(o):
    return o.set_index("code").early_tier.loc[[100, 101, 102, 103]].where(lambda s: s.notna(), None).tolist()


def test_equity_and_debt():
    for cat, asset in (("Flexi Cap", "Equity"), ("Short Duration", "Debt"), ("Arbitrage", "Hybrid")):
        d = frame(cat, cat, asset)
        o = early.add(d)
        assert letters(o) == ["A", "C", None, "B"], cat      # the best stops at A; under six months has none; outside SEBI's limits is one lower
        pd.testing.assert_frame_equal(o[d.columns.tolist()], d)      # nothing else changed
        assert o.early_tier[:20].isna().all()


def test_no_view():
    for cat in ("Index Fund", "Aggressive Hybrid"):
        assert letters(early.add(frame(cat, cat, "x"))) == [None] * 4
    d = frame("Flexi Cap", "Flexi Cap", "Equity")
    assert letters(early.add(d[(d.code < 3) | (d.code >= 100)])) == [None] * 4      # too few rated funds
    d["manual_flags"] = d.code.map({100: ["manager_exit"]})
    assert letters(early.add(d))[0] is None


def test_cash_funds_past_the_gate():
    """a year-old liquid fund passes the gate and still has no score: it gets an early letter, not a blank"""
    d = frame("Liquid", "Liquid", "Debt")
    d["gate"] = "ok"
    assert letters(early.add(d)) == ["A", "C", None, "B"]
