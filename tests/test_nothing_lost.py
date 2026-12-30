"""a source that fails must be named, never pass as success"""
from datetime import date

import pandas as pd
import pytest

from rebalance import cas
from run_monthly import missing_plans


def _out(codes, names, plans):
    return pd.DataFrame({"code": codes, "name": names, "plan_type": plans})


def test_a_plan_amfi_still_prices_is_named_when_it_drops_out(tmp_path):
    p = tmp_path / "rankings.csv"
    pd.DataFrame({"code": [1, 2, 3], "name": ["Fund A", "Fund B", "Fund C"], "plan_type": ["Regular", "Direct", "Regular"]}).to_csv(p, index=False)
    navall = pd.DataFrame({"code": [1, 2, 3], "nav_date": pd.to_datetime(["2026-12-24", "2026-12-24", "2026-10-01"])})
    assert missing_plans(navall, _out([1], ["Fund A"], ["Regular"]), p) == ["Fund B (Direct)"]     # C has closed
    assert missing_plans(navall, _out([1, 9], ["Fund A", "Fund B"], ["Regular", "Direct"]), p) == []    # B under a new code
    assert missing_plans(navall, _out([1, 2], ["Fund A", "Fund B"], ["Regular", "Direct"]), p) == []    # the usual day: nothing is missing


def test_a_statement_date_is_never_guessed():
    assert cas._as_of({"statement_period": {"to": "24-Dec-2026"}}) == date(2026, 12, 24)
    with pytest.raises(ValueError):
        cas._as_of({"statement_period": {"to": "??"}})
