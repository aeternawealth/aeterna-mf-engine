"""Capital gains statement (rebalance/gains.py, tools/cg_statement.py): classification under the rules on the sale
date, FIFO matching through casparser, and the workbook."""
from datetime import date
from decimal import Decimal as Dec

import pytest

pytest.importorskip("casparser")
from rebalance import gains as G  # noqa: E402


def R(cls, bought, sold, cost=100_000.0, sale=150_000.0, units=1000.0, **kw):
    return G.classify(G.Realised("Fund", "1", "", cls, bought, sold, units, cost, sale, **kw))


def test_equity_long_term_after_twelve_months():
    assert R("equity", date(2024, 5, 1), date(2025, 5, 1)).head == "equity_st"     # exactly 12 months: short term
    assert R("equity", date(2024, 5, 1), date(2025, 5, 2)).head == "equity_lt"


def test_grandfathering_uses_lower_of_fmv_and_sale():
    r = R("equity", date(2016, 1, 1), date(2025, 6, 1), cost=50_000, sale=150_000, fmv_nav=120.0)   # FMV 120,000
    assert r.basis == 120_000 and r.gain == 30_000
    r = R("equity", date(2016, 1, 1), date(2025, 6, 1), cost=50_000, sale=100_000, fmv_nav=120.0)   # sale below FMV
    assert r.basis == 100_000 and r.gain == 0
    r = R("equity", date(2016, 1, 1), date(2025, 6, 1), cost=130_000, sale=150_000, fmv_nav=120.0)  # cost above FMV
    assert r.basis == 130_000


def test_new_debt_is_slab_however_long_held():
    assert R("debt", date(2023, 4, 1), date(2026, 3, 1)).head == "slab_st"


def test_old_debt_and_other_long_term_after_24_months_from_cutoff():
    assert R("debt", date(2022, 1, 1), date(2024, 8, 1)).head == "lt_125"         # 31 months, sold after 23 Jul 2024
    assert R("other", date(2023, 9, 1), date(2025, 9, 2)).head == "lt_125"        # hybrid, just over 24 months
    assert R("other", date(2023, 9, 1), date(2025, 8, 31)).head == "slab_st"


def test_before_cutoff_36_months_with_indexation():
    r = R("debt", date(2021, 1, 1), date(2024, 6, 1), indexed_cost=115_000.0)    # 41 months, sold before 23 Jul 2024
    assert r.head == "lt_20_idx" and r.basis == 115_000
    assert R("debt", date(2022, 1, 1), date(2024, 6, 1)).head == "slab_st"        # 29 months: short term then


def test_quarters_follow_advance_tax_dates():
    q = lambda d: R("equity", date(2020, 1, 1), d).quarter
    assert [q(date(2025, 6, 15)), q(date(2025, 6, 16)), q(date(2025, 12, 15)), q(date(2026, 3, 15)), q(date(2026, 3, 16))] == [0, 1, 2, 3, 4]


def _cas(schemes):
    from casparser.types import CASData
    return CASData(statement_period={"from_": "01-Jan-1990", "to": "31-Mar-2026"},
                   investor_info={"name": "Sample Investor", "email": "", "address": "", "mobile": ""},
                   cas_type="DETAILED", file_type="CAMS",
                   folios=[{"folio": "111", "amc": "Sample AMC", "PAN": "ABCDE1234F", "schemes": schemes}])


def _scheme(name, isin, txs):
    from casparser.types import TransactionData
    bal, out = Dec(0), []
    for d, amt, units, nav, ty in txs:
        if units is not None:
            bal += Dec(str(units))
        out.append(TransactionData(date=d, description=ty, amount=Dec(str(amt)), units=None if units is None else Dec(str(units)),
                                   nav=None if nav is None else Dec(str(nav)), balance=bal, type=ty, dividend_rate=None))
    return {"scheme": name, "rta_code": "X", "rta": "CAMS", "isin": isin, "open": Dec(0), "close": bal,
            "close_calculated": bal, "valuation": {"date": date(2026, 3, 31), "nav": Dec(30), "value": bal * 30},
            "transactions": out}


def test_end_to_end_fifo_and_classes(tmp_path):
    eq = _scheme("ITI Flexi Cap Fund - Regular Plan - Growth", "INF000TEST01", [
        (date(2023, 5, 2), 10_000, 1000, 10, "PURCHASE"),
        (date(2025, 3, 3), 20_000, 1000, 20, "PURCHASE_SIP"),
        (date(2025, 9, 10), -45_000, -1500, 30, "REDEMPTION"),     # 1000 long-term units + 500 short-term units
        (date(2025, 9, 10), 0.45, None, None, "STT_TAX"),
    ])
    debt = _scheme("BARODA BNP PARIBAS CORPORATE BOND FUND - Regular Plan - Growth", "INF000TEST02", [
        (date(2023, 6, 1), 100_000, 4000, 25, "PURCHASE"),
        (date(2026, 1, 5), -60_000, -2000, 30, "REDEMPTION"),
    ])
    st = G.from_casparser(_cas([eq, debt]), "2025-26")
    t = st.totals()
    assert st.pan_masked == "ABCDE****F"
    assert round(t["equity_lt"]["gain"]) == 20_000      # 1000 x (30 - 10)
    assert round(t["equity_st"]["gain"]) == 5_000       # 500 x (30 - 20)
    assert round(t["slab_st"]["gain"]) == 10_000        # 2000 x (30 - 25), new debt at slab
    assert t["equity_lt"]["q"][1] == t["equity_lt"]["gain"]   # sold 10 Sep: second quarter
    assert G.from_casparser(_cas([eq, debt]), "2024-25").rows == []

    import importlib.util, sys
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("cg", Path(__file__).resolve().parents[1] / "tools" / "cg_statement.py")
    cg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cg)
    out = tmp_path / "cg.xlsx"
    cg.write(st, out)
    from openpyxl import load_workbook
    wb = load_workbook(out)
    assert wb.sheetnames == ["Summary", "112A", "All lots", "Notes"]
    assert wb["112A"].max_row == 2 and wb["All lots"].max_row == 4


def test_older_years_refused():
    with pytest.raises(ValueError):
        G.from_casparser(_cas([]), "2023-24")
