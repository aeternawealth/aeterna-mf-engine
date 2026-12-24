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
    assert wb.sheetnames == ["Summary", "112A", "All lots", "IDCW (other sources)", "Notes"]
    rows_112a = [r for r in wb["112A"].iter_rows(min_row=2, values_only=True) if r[0] in ("BE", "AE")]
    assert rows_112a == [("AE", "INNOTREQUIRD", "CONSOLIDATED", None, None, 30_000, 10_000, 10_000, 0, None, 0, 0, 10_000,
                          20_000)]                          # the 1000 long-term units: 1000 x 30 sold, 1000 x 10 cost
    assert wb["All lots"].max_row == 4


def test_older_years_refused():
    with pytest.raises(ValueError):
        G.from_casparser(_cas([]), "2023-24")


# ------------------------------------------------------------------ helpers for the CA-engine tests below
def _cg():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("cg", Path(__file__).resolve().parents[1] / "tools" / "cg_statement.py")
    cg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cg)
    return cg


def _scheme_d(name, isin, txs):
    """like _scheme, with a description per row: (date, amount, units, nav, type, description)"""
    from casparser.types import TransactionData
    bal, out = Dec(0), []
    for d, amt, units, nav, ty, desc in txs:
        if units is not None:
            bal += Dec(str(units))
        out.append(TransactionData(date=d, description=desc, amount=Dec(str(amt)), units=None if units is None else Dec(str(units)),
                                   nav=None if nav is None else Dec(str(nav)), balance=bal, type=ty, dividend_rate=None))
    return {"scheme": name, "rta_code": "X", "rta": "CAMS", "isin": isin, "open": Dec(0), "close": bal,
            "close_calculated": bal, "valuation": {"date": date(2026, 3, 31), "nav": Dec(30), "value": bal * 30},
            "transactions": out}


# ------------------------------------------------------------------ 1. reversals in the gains statement
def test_bounced_sip_leaves_no_phantom_lot_in_the_gains():
    """casparser nets purchases per day and ignores a negative purchase on a day with no purchase, so a SIP reversed on a
    later day stayed in its FIFO queue as a phantom lot. The gains statement now cancels the pair first.

    2 Jan 2023 buy 100 u @ 10; 5 Jan 2023 SIP 50 u @ 11, reversed 10 Jan 2023; 1 Feb 2024 buy 100 u @ 20;
    2 Jun 2025 redeem 150 u @ 30. FIFO: 100 u from 2 Jan 2023, then 50 u from 1 Feb 2024.
    Gains: 100 x (30 - 10) = 2,000 and 50 x (30 - 20) = 500, both long term (over 12 months): 2,500.
    With the phantom lot the second slice was 50 x (30 - 11) = 950, so the total was overstated at 2,950."""
    s = _scheme_d("ITI Flexi Cap Fund - Regular Plan - Growth", "INF000TEST01", [
        (date(2023, 1, 2), 1000, 100, 10, "PURCHASE", "Purchase"),
        (date(2023, 1, 5), 550, 50, 11, "PURCHASE_SIP", "SIP Purchase Instalment 1"),
        (date(2023, 1, 10), -550, -50, 11, "REVERSAL", "SIP Purchase - Reversal (insufficient balance)"),
        (date(2024, 2, 1), 2000, 100, 20, "PURCHASE", "Purchase"),
        (date(2025, 6, 2), -4500, -150, 30, "REDEMPTION", "Redemption"),
        (date(2025, 6, 2), 0.45, None, None, "STT_TAX", "STT Paid"),
    ])
    st = G.from_casparser(_cas([s]), "2025-26")
    got = sorted((r.purchase_date, float(r.units), round(r.gain, 2)) for r in st.rows)
    assert got == [(date(2023, 1, 2), 100.0, 2000.0), (date(2024, 2, 1), 50.0, 500.0)]
    assert round(st.totals()["equity_lt"]["gain"]) == 2_500


# ------------------------------------------------------------------ 2. demat and summary CAS
def test_gains_refuse_a_demat_cas_with_what_to_send():
    d = {"statement_period": {"from": "01-Nov-2026", "to": "30-Nov-2026"}, "file_type": "CDSL",
         "investor_info": {"name": "Sample Investor", "email": "", "address": "", "mobile": ""}, "accounts": []}
    with pytest.raises(ValueError, match="(?s)CDSL demat CAS.*no transaction.*CAMS.*inception"):
        G.from_casparser(d, "2025-26")


def test_gains_refuse_a_summary_cas():
    from casparser.types import CASData
    cas = CASData(statement_period={"from_": "01-Jan-1990", "to": "31-Mar-2026"},
                  investor_info={"name": "Sample Investor", "email": "", "address": "", "mobile": ""},
                  cas_type="SUMMARY", file_type="CAMS", folios=[])
    with pytest.raises(ValueError, match="summary CAS"):
        G.from_casparser(cas, "2025-26")


# ------------------------------------------------------------------ 3. Schedule 112A, AY 2026-27
# sha256 of the official templates as shipped in the AY 2026-27 utilities (ITR-2 V1.3 `CSV_112A.csv`, 954 bytes;
# ITR-3 V1.2 `CSV_112A and 115AD.csv`, 563 bytes), taken from the GitHub mirror of the utilities.
ITR2_TEMPLATE_SHA256 = "d7e7d21cdf3a3b10d3d4324471dc36bcc2b1d3f46d6530e003860f47222e5296"
ITR3_TEMPLATE_SHA256 = "79a7ab8d0e382410e6e6764ce83f7bfea92c31c145433900fbd084110de86462"


def _rows_for_112a():
    def r(name, isin, cls, bought, sold, units, cost, sale, fmv=None):
        return G.classify(G.Realised(name, "111", isin, cls, bought, sold, units, cost, sale, fmv_nav=fmv))
    ppfas = "Parag Parikh Flexi Cap Fund - Regular Plan - Growth"
    return [
        r(ppfas, "INF879O01019", "equity", date(2017, 6, 1), date(2025, 9, 10), 1234.567, 25_000.00, 45_678.98, 24.0565),
        r(ppfas, "INF879O01019", "equity", date(2017, 9, 1), date(2025, 9, 10), 200.0, 6_000.00, 7_400.00, 24.0565),
        r(ppfas, "INF879O01019", "equity", date(2017, 12, 1), date(2025, 9, 10), 100.0, 1_500.00, 2_200.00, 24.0565),
        r("Bandhan Large & Mid Cap Fund - Regular Plan - Growth", "INF194K01RT7", "equity", date(2020, 3, 2),
          date(2025, 9, 10), 500.0, 10_000.25, 18_500.00),
        r("ITI Flexi Cap Fund - Regular Plan - Growth", "INF000TEST01", "equity", date(2024, 1, 15), date(2026, 2, 2),
          300.5, 9_000.00, 11_118.50),
        # never in 112A: short-term equity, a gold fund of funds and an overseas fund that casparser would call equity
        # (STT charged), and a debt fund
        r("ITI Flexi Cap Fund - Regular Plan - Growth", "INF000TEST01", "equity", date(2025, 5, 1), date(2026, 2, 2),
          10.0, 300.00, 370.00),
        r("ICICI Prudential Gold ETF FoF - Growth", "INF109K01TL6", "equity", date(2023, 2, 10), date(2026, 3, 5),
          1000.0, 16_000.00, 26_000.00),
        r("ICICI Prudential US Bluechip Equity Fund - Growth", "INF109K01TX1", "equity", date(2020, 1, 1),
          date(2025, 10, 1), 100.0, 3_000.00, 7_000.00),
        r("HDFC Corporate Bond Fund - Growth Option", "INF179K01DC2", "debt", date(2023, 6, 1), date(2026, 1, 5),
          100.0, 2_500.00, 3_000.00),
    ]


def test_112a_rows_hand_checked():
    """Schedule 112A for AY 2026-27 (FY 2025-26), computed the way the ITR utility's own sheet formulas compute it
    (ROUND(units,4) x ROUND(price,4), rounded to the rupee; col 9 = min(6, 11); col 7 = max(8, 9)).

    Lot 1, bought 1 Jun 2017 (BE): 1,234.567 u, cost 25,000, sold for 45,678.98, NAV on 31 Jan 2018 24.0565.
      col 5 = 45,678.98 / 1,234.567 = 37.0000 (4 decimals); col 6 = round(1,234.567 x 37) = round(45,678.979) = 45,679
      col 11 = round(1,234.567 x 24.0565) = round(29,699.361) = 29,699; col 9 = min(45,679, 29,699) = 29,699
      col 7 = max(25,000, 29,699) = 29,699; col 13 = 29,699 + 0; col 14 = 45,679 - 29,699 = 15,980
    Lot 2 (BE, cost above FMV): col 6 = 7,400; col 11 = round(200 x 24.0565 = 4,811.3) = 4,811; col 9 = 4,811;
      col 7 = max(6,000, 4,811) = 6,000; col 14 = 1,400
    Lot 3 (BE, sold below FMV): col 6 = 2,200; col 11 = round(2,405.65) = 2,406; col 9 = min(2,200, 2,406) = 2,200;
      col 7 = max(1,500, 2,200) = 2,200; col 14 = 0
    AE (bought after 31 Jan 2018), one consolidated row: col 6 = round(18,500 + 11,118.50 = 29,618.50) = 29,619;
      col 8 = 10,000.25 + 9,000 = 19,000.25; col 7 = 19,000; col 14 = 29,619 - 19,000 = 10,619
    Total col 14 = 15,980 + 1,400 + 0 + 10,619 = 27,999. The lot-by-lot gains add to
    15,979.62 + 1,400 + 0 + 8,499.75 + 2,118.50 = 27,997.87; the 1.13 difference is the rupee rounding the schedule
    requires (col 7 of lot 1 29,699.36 -> 29,699; AE cost 19,000.25 -> 19,000; AE sale 29,618.50 -> 29,619; lot 1 sale
    45,678.98 -> 45,679)."""
    st = G.Statement("Sample Investor", "ABCDE****F", "2025-26", _rows_for_112a())
    s = G.schedule_112a(st)
    be = [x for x in s.rows if x["1a"] == "BE"]
    ae = [x for x in s.rows if x["1a"] == "AE"]
    assert len(be) == 3 and len(ae) == 1 and s.rows[-1] is ae[0]          # BE rows first, one AE row last
    b = be[0]
    assert (b["2"], b["3"], b["4"], b["5"]) == ("INF879O01019", "Parag Parikh Flexi Cap Fund Regular Plan Growth",
                                                Dec("1234.5670"), Dec("37.0000"))
    assert [b[k] for k in ("6", "7", "8", "9", "10", "11", "12", "13", "14")] == [
        45_679, 29_699, Dec("25000.0000"), 29_699, Dec("24.0565"), 29_699, Dec(0), 29_699, 15_980]
    assert [(x["6"], x["7"], x["9"], x["11"], x["14"]) for x in be[1:]] == [(7_400, 6_000, 4_811, 4_811, 1_400),
                                                                            (2_200, 2_200, 2_200, 2_406, 0)]
    a = ae[0]
    assert (a["2"], a["3"], a["4"], a["5"], a["10"]) == ("INNOTREQUIRD", "CONSOLIDATED", None, None, None)
    assert (a["6"], a["7"], a["8"], a["9"], a["11"], a["13"], a["14"]) == (29_619, 19_000, Dec("19000.2500"), 0, 0, 19_000, 10_619)
    assert sum(x["14"] for x in s.rows) == 27_999
    assert s.warnings == []
    left_out = " ".join(s.excluded)
    assert "Gold ETF FoF" in left_out and "US Bluechip" in left_out
    assert "HDFC Corporate Bond" not in left_out          # never a 112A candidate: no warning needed


def test_112a_csv_matches_the_ay_2026_27_template(tmp_path):
    import hashlib
    cg = _cg()
    st = G.Statement("Sample Investor", "ABCDE****F", "2025-26", _rows_for_112a())
    p = tmp_path / "112A.csv"
    cg.write_112a_csv(st, p)
    raw = p.read_bytes()
    head, rest = raw[:raw.index(b"\r\n", raw.index(b"(Col 14)")) + 2], raw[raw.index(b"\r\n", raw.index(b"(Col 14)")) + 2:]
    assert hashlib.sha256(head).hexdigest() == ITR2_TEMPLATE_SHA256        # header identical to the template, byte for byte
    lines = rest.split(b"\r\n")
    assert lines[-1] == b"" and b"" not in lines[:-1]                      # CRLF after every row, no blank rows
    assert b"\n" not in rest.replace(b"\r\n", b"") and b'"' not in rest     # the utility splits on CRLF and commas only
    rows = [l.decode("ascii").split(",") for l in lines[:-1]]
    assert all(len(r) == 14 for r in rows)
    assert rows[0] == ["BE", "INF879O01019", "Parag Parikh Flexi Cap Fund Regular Plan Growth", "1234.567", "37", "45679",
                       "29699", "25000", "29699", "24.0565", "29699", "0", "29699", "15980"]
    assert rows[-1] == ["AE", "INNOTREQUIRD", "CONSOLIDATED", "", "", "29619", "19000", "19000.25", "0", "", "0", "0",
                        "19000", "10619"]
    assert len(rows) == 4                                                  # gold FoF, overseas, short-term and debt left out
    cg.write_112a_csv(st, tmp_path / "itr3.csv", itr="ITR-3")
    raw3 = (tmp_path / "itr3.csv").read_bytes()
    assert hashlib.sha256(raw3[:raw3.index(b"\r\n") + 2]).hexdigest() == ITR3_TEMPLATE_SHA256
    assert raw3[raw3.index(b"\r\n") + 2:] == rest                          # same rows under either header


def test_112a_csv_only_for_ay_2026_27(tmp_path):
    cg = _cg()
    for fy in ("2024-25", "2026-27"):
        with pytest.raises(ValueError, match="2025-26"):
            cg.write_112a_csv(G.Statement("X", "", fy, []), tmp_path / f"{fy}.csv")


def test_112a_grandfathered_lot_without_fmv_is_left_for_the_filer():
    """A lot bought before 1 Feb 2018 whose 31 Jan 2018 NAV is unknown: column 10 stays blank so the utility stops on it
    (it never invents an FMV), and a warning names the scheme."""
    r = G.classify(G.Realised("Sample Equity Fund - Growth", "1", "INF000TEST05", "equity", date(2016, 5, 2),
                              date(2025, 7, 1), 10.0, 100.0, 300.0))
    s = G.schedule_112a(G.Statement("X", "", "2025-26", [r]))
    assert s.rows[0]["10"] is None and s.rows[0]["7"] == 100
    assert any("Sample Equity Fund" in w and "31 Jan 2018" in w for w in s.warnings)


def test_overseas_and_gold_funds_are_never_equity():
    """funds.json files the overseas equity funds under Sectoral/Thematic with tax 'equity'; they are not equity-oriented
    (less than 65% in Indian equity), so the gains statement taxes them as 'other' and keeps them out of 111A/112A."""
    for name in ("ICICI Prudential US Bluechip Equity Fund - Regular Plan - Growth",
                 "Motilal Oswal S&P 500 Index Fund - Regular Plan - Growth",
                 "Nippon India Japan Equity Fund - Growth", "Franklin Asian Equity Fund - Growth",
                 "ICICI Prudential Gold ETF FoF - Growth", "Kotak Global Innovation Fund of Fund - Growth"):
        cls, how = G.tax_class_for(name, casparser_type="EQUITY")
        assert cls == "other", (name, cls, how)
    assert G.tax_class_for("ICICI Prudential Equity Arbitrage Fund - Growth")[0] == "equity"


# ------------------------------------------------------------------ 4. IDCW (dividends), income from other sources
def test_idcw_schedule_by_financial_year(tmp_path):
    """IDCW paid out or reinvested is income from other sources in the year it is paid, not a capital gain.

    FY 2025-26: 12 Jun 2025 paid out 6,000 with TDS 600 shown on the same day (10%); 20 Dec 2025 reinvested 625
    (36.765 u at 17). Total 6,625, TDS 600. Advance-tax periods: up to 15 Jun 6,000; 16 Dec to 15 Mar 625.
    The 25 Mar 2025 payout (1,000) is FY 2024-25 and stays out of this statement."""
    s = _scheme_d("Sample Equity Fund - Regular Plan - IDCW", "INF000TEST07", [
        (date(2024, 1, 2), 100_000, 10_000, 10, "PURCHASE", "Purchase"),
        (date(2025, 3, 25), 1_000, None, None, "DIVIDEND_PAYOUT", "IDCW Paid @ Rs.0.10 per unit"),
        (date(2025, 6, 12), 6_000, None, None, "DIVIDEND_PAYOUT", "IDCW Paid @ Rs.0.60 per unit"),
        (date(2025, 6, 12), 600, None, None, "TDS_TAX", "*** TDS on IDCW ***"),
        (date(2025, 12, 20), 625, 36.765, 17, "DIVIDEND_REINVEST", "IDCW Reinvestment @ Rs.0.0625 per unit"),
    ])
    st = G.from_casparser(_cas([s]), "2025-26")
    assert [(d.date, d.kind, d.amount, d.tds) for d in st.dividends] == [
        (date(2025, 6, 12), "Paid out", 6_000.0, 600.0), (date(2025, 12, 20), "Reinvested", 625.0, 0.0)]
    t = st.dividend_totals()
    assert t["amount"] == 6_625 and t["tds"] == 600 and t["q"] == [6_000, 0, 0, 625, 0]
    assert st.rows == []                                        # no capital gain from an IDCW
    out = tmp_path / "cg.xlsx"
    _cg().write(st, out)
    from openpyxl import load_workbook
    ws = load_workbook(out)["IDCW (other sources)"]
    vals = [c for row in ws.iter_rows(values_only=True) for c in row if c is not None]
    assert 6_625 in vals and 600 in vals and "Sample Equity Fund - Regular Plan - IDCW" in vals


def test_demat_cas_as_casparser_returns_it():
    """the same check on casparser's own NSDLCASData model, dumped the way rebalance.cas.read_cas dumps it"""
    from casparser.types import NSDLCASData
    from rebalance import cas
    m = NSDLCASData(statement_period={"from_": "01-Nov-2026", "to": "30-Nov-2026"}, file_type="CDSL",
                    investor_info={"name": "Sample Investor", "email": "", "address": "", "mobile": ""},
                    accounts=[{"name": "CDSL Demat Account", "type": "CDSL", "dp_id": "", "client_id": "1200000000000000",
                               "folios": 1, "balance": "9000", "owners": [{"name": "Sample Investor", "PAN": "ABCDE1234F"}],
                               "equities": [], "bonds": [],
                               "mutual_funds": [{"name": "PARAG PARIKH FLEXI CAP FUND - REGULAR PLAN - GROWTH",
                                                 "isin": "INF879O01019", "balance": "100", "nav": "90", "value": "9000",
                                                 "total_cost": "6000"}]}])
    p = cas.portfolio_from_casparser(m.model_dump(by_alias=True, mode="json"))
    assert [(h.name, h.units, h.invested, h.exact_lots) for h in p.holdings] == [
        ("PARAG PARIKH FLEXI CAP FUND - REGULAR PLAN - GROWTH", 100.0, 6000.0, False)]
    assert "CDSL demat CAS" in p.warnings[0]
    with pytest.raises(ValueError, match="CDSL demat CAS"):
        G.from_casparser(m, "2025-26")
