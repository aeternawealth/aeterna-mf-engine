"""Tests for the rebalance tool: tax lots, exemption, grandfathering, exit loads, lock-ins, glide path, profiles,
overlap, and three synthetic clients. Run: python -m pytest tests/test_rebalance.py -q"""
from datetime import date, timedelta

import pytest

from rebalance import config as C, data as D, plan as P, tax as T
from rebalance.cas import Holding, Portfolio

TODAY = date(2026, 11, 12)


# ------------------------------------------------------------------ tax lots
def test_fifo_consumes_oldest_first():
    lots = T.lots_fifo([
        {"date": date(2024, 1, 1), "units": 10, "amount": 1000},
        {"date": date(2024, 6, 1), "units": 10, "amount": 1200},
        {"date": date(2025, 1, 1), "units": -15, "amount": -1800},
    ])
    assert len(lots) == 1 and lots[0].date == date(2024, 6, 1)
    assert lots[0].units == pytest.approx(5) and lots[0].cost == pytest.approx(120)


def _tx(d, units, amount, nav, ty):
    return {"date": d, "units": units, "amount": amount, "nav": nav, "type": ty}


def _lots(lots):
    return [(l.date, round(l.units, 3), round(l.units * l.cost, 2)) for l in lots]


def test_sip_bounce_reversal_cancels_its_own_purchase():
    """A bounced SIP instalment is reversed a few days later. The reversal undoes that instalment, not the oldest lot.

    2 Jan 2024 buy 100 u @ 10 = 1,000; 5 Feb 2024 SIP 50 u @ 12 = 600; 9 Feb 2024 reversal -50 u, -600;
    5 Mar 2024 SIP 40 u @ 15 = 600.
    Right: lots 2 Jan (100 u, 1,000) and 5 Mar (40 u, 600): 140 units costing 1,000 + 600 = 1,600.
    The old code took the 50 units out of the 2 Jan lot: 2 Jan (50 u, 500), 5 Feb (50 u, 600), 5 Mar (40 u, 600),
    the same 140 units but costing 1,700, with a lot dated on a purchase that never happened."""
    w = []
    lots = T.lots_fifo([
        _tx(date(2024, 1, 2), 100, 1000, 10, "PURCHASE"),
        _tx(date(2024, 2, 5), 50, 600, 12, "PURCHASE_SIP"),
        _tx(date(2024, 2, 9), -50, -600, 12, "REVERSAL"),
        _tx(date(2024, 3, 5), 40, 600, 15, "PURCHASE_SIP"),
    ], warnings=w)
    assert _lots(lots) == [(date(2024, 1, 2), 100, 1000), (date(2024, 3, 5), 40, 600)]
    assert sum(l.units * l.cost for l in lots) == pytest.approx(1600)
    assert w == []                                   # an exact match needs no warning


def test_purchase_reversal_after_dividend_reinvestment():
    """The reversal follows an IDCW reinvestment. The nearest earlier row (the reinvestment, 10 u) does not match the
    reversal's units and amount; the 15 Mar purchase (100 u, 2,500) does, so that is the one cancelled.

    Right: 10 Jan 2023 (200 u, 4,000) and 20 Mar 2024 reinvestment (10 u, 250).
    Old code: 10 Jan 2023 (100 u, 2,000), 15 Mar 2024 (100 u, 2,500), 20 Mar 2024 (10 u, 250)."""
    lots = T.lots_fifo([
        _tx(date(2023, 1, 10), 200, 4000, 20, "PURCHASE"),
        _tx(date(2024, 3, 15), 100, 2500, 25, "PURCHASE"),
        _tx(date(2024, 3, 20), 10, 250, 25, "DIVIDEND_REINVEST"),
        _tx(date(2024, 3, 22), -100, -2500, 25, "REVERSAL"),
    ])
    assert _lots(lots) == [(date(2023, 1, 10), 200, 4000), (date(2024, 3, 20), 10, 250)]


def test_partial_purchase_reversal():
    """Part of a purchase is reversed (80 of 200 units, at the same NAV 12.5). The purchase lot shrinks; the older lot is
    untouched.

    1 Apr 2024 buy 300 u @ 10 = 3,000; 1 Jun 2024 buy 200 u @ 12.5 = 2,500; 4 Jun 2024 reversal -80 u, -1,000.
    Right: 1 Apr (300 u, 3,000) and 1 Jun (200 - 80 = 120 u, 2,500 - 1,000 = 1,500, still 12.5 a unit)."""
    w = []
    lots = T.lots_fifo([
        _tx(date(2024, 4, 1), 300, 3000, 10, "PURCHASE"),
        _tx(date(2024, 6, 1), 200, 2500, 12.5, "PURCHASE"),
        _tx(date(2024, 6, 4), -80, -1000, 12.5, "REVERSAL"),
    ], warnings=w)
    assert _lots(lots) == [(date(2024, 4, 1), 300, 3000), (date(2024, 6, 1), 120, 1500)]
    assert lots[1].cost == pytest.approx(12.5)
    assert len(w) == 1 and "partial" in w[0].lower()


def test_redemption_reversal_restores_the_sold_units():
    """A rejected redemption is reversed. Both rows drop out, so the later redemption is matched FIFO as if the first never
    happened.

    1 Jan 2022 buy 100 u @ 10; 1 Jan 2023 buy 100 u @ 20; 1 Mar 2025 redeem 60 u; 3 Mar 2025 reversal +60 u;
    1 Apr 2025 redeem 120 u: 100 u from the 2022 lot, 20 u from the 2023 lot.
    Right: one lot, 1 Jan 2023, 80 u costing 80 x 20 = 1,600.
    Old code: the reversal became a new lot (3 Mar 2025, 60 u @ 30) and the lots left were 2023 (20 u) and 2025 (60 u)."""
    lots = T.lots_fifo([
        _tx(date(2022, 1, 1), 100, 1000, 10, "PURCHASE"),
        _tx(date(2023, 1, 1), 100, 2000, 20, "PURCHASE"),
        _tx(date(2025, 3, 1), -60, -1800, 30, "REDEMPTION"),
        _tx(date(2025, 3, 3), 60, 1800, 30, "REVERSAL"),
        _tx(date(2025, 4, 1), -120, -3840, 32, "REDEMPTION"),
    ])
    assert _lots(lots) == [(date(2023, 1, 1), 80, 1600)]


def test_unmatched_reversal_is_flagged_not_guessed_silently():
    """No purchase matches the reversal by units and amount or by NAV: it is taken from the nearest earlier purchase
    with enough units, at that purchase's own cost per unit, and a warning says the lot dates need checking."""
    w = []
    lots = T.lots_fifo([
        _tx(date(2024, 1, 1), 100, 1000, 10, "PURCHASE"),
        _tx(date(2024, 2, 1), 50, 600, 12, "PURCHASE"),
        _tx(date(2024, 2, 9), -30, -450, 15, "REVERSAL"),
    ], warnings=w)
    assert _lots(lots) == [(date(2024, 1, 1), 100, 1000), (date(2024, 2, 1), 20, 240)]
    assert len(w) == 1 and "check" in w[0].lower()


def test_reversal_of_purchase_on_the_same_day():
    lots = T.lots_fifo([
        _tx(date(2024, 1, 1), 100, 1000, 10, "PURCHASE"),
        _tx(date(2024, 5, 6), 40, 600, 15, "PURCHASE_SIP"),
        _tx(date(2024, 5, 6), -40, -600, 15, "REVERSAL"),
    ])
    assert _lots(lots) == [(date(2024, 1, 1), 100, 1000)]


# ------------------------------------------------------------------ reading a CAS
def _demat(mfs, equities=()):
    return {"statement_period": {"from": "01-Nov-2026", "to": "30-Nov-2026"}, "file_type": "NSDL",
            "investor_info": {"name": "Sample Investor", "email": "", "address": "", "mobile": ""},
            "accounts": [{"name": "NSDL Demat Account", "type": "NSDL", "dp_id": "IN300000", "client_id": "10000000",
                          "folios": 0, "balance": "0", "owners": [{"name": "Sample Investor", "PAN": "ABCDE1234F"}],
                          "equities": list(equities), "mutual_funds": list(mfs), "bonds": []}],
            "nps": None, "parse_warnings": []}


def test_demat_cas_reads_fund_holdings_with_a_clear_warning():
    """An NSDL/CDSL CAS lists holdings in accounts[], not folios[]. It used to come back as 0 holdings with no warning."""
    from rebalance import cas
    d = _demat([{"name": "PARAG PARIKH FLEXI CAP FUND - DIRECT PLAN - GROWTH", "isin": "INF879O01027", "amfi": "122639",
                 "balance": "100.000", "nav": "90.0000", "value": "9000.00", "avg_cost": "60.0000", "total_cost": "6000.00"},
                {"name": "SAMPLE LIQUID FUND - GROWTH", "isin": "INF000TEST09", "balance": "2.000", "nav": "3000.0000",
                 "value": "6000.00"}],
               equities=[{"name": "SAMPLE LTD", "isin": "INE000A01010", "num_shares": "10", "price": "100", "value": "1000"}])
    p = cas.portfolio_from_casparser(d)
    assert len(p.holdings) == 2 and p.pan_masked == "ABCDE****F" and p.as_of == date(2026, 11, 30)
    h = p.holdings[0]
    assert h.units == pytest.approx(100) and h.value == pytest.approx(9000) and h.invested == pytest.approx(6000)
    assert not h.exact_lots and len(h.lots) == 1 and h.lots[0].date is None and h.lots[0].cost == pytest.approx(60)
    text = " ".join(p.warnings)
    assert "demat CAS" in text and "no purchase dates" in text and "CAMS" in text
    assert "1 share" in text                                 # shares listed in the demat CAS are named, not dropped silently
    assert "SAMPLE LIQUID FUND" in text and "no purchase cost" in text


def test_demat_cas_without_funds_is_refused_with_what_to_send():
    from rebalance import cas
    with pytest.raises(ValueError, match="(?s)NSDL demat CAS.*detailed CAS.*inception"):
        cas.portfolio_from_casparser(_demat([], equities=[{"name": "X", "isin": "INE000A01010", "num_shares": "1",
                                                            "price": "1", "value": "1"}]))


def test_summary_cas_says_so():
    from rebalance import cas
    d = {"statement_period": {"from": "01-Jan-1990", "to": "30-Nov-2026"}, "cas_type": "SUMMARY", "file_type": "CAMS",
         "investor_info": {"name": "Sample Investor"},
         "folios": [{"folio": "1", "amc": "A", "PAN": "ABCDE1234F", "schemes": [
             {"scheme": "Sample Flexi Cap Fund - Regular Plan - Growth", "isin": "INF000TEST01", "open": "0", "close": "10",
              "valuation": {"date": "2026-11-30", "nav": "50", "value": "500", "cost": "300"}, "transactions": []}]}]}
    p = cas.portfolio_from_casparser(d)
    assert len(p.holdings) == 1 and p.holdings[0].lots[0].cost == pytest.approx(30)
    text = " ".join(p.warnings)
    assert "summary CAS" in text and "carried in from before" not in text


def test_cas_with_no_units_left_warns():
    from rebalance import cas
    d = {"statement_period": {"from": "01-Jan-1990", "to": "30-Nov-2026"}, "cas_type": "DETAILED", "file_type": "CAMS",
         "investor_info": {"name": "Sample Investor"}, "folios": []}
    p = cas.portfolio_from_casparser(d)
    assert p.holdings == [] and any("no units" in w.lower() for w in p.warnings)


def test_unknown_cas_shape_is_refused():
    from rebalance import cas
    with pytest.raises(ValueError):
        cas.portfolio_from_casparser({"statement_period": {"to": "30-Nov-2026"}})


def test_short_and_long_term_split():
    lots = [T.Lot(TODAY - timedelta(days=500), 10, 100), T.Lot(TODAY - timedelta(days=100), 10, 100)]
    sc = T.sell(lots, 20, TODAY, 150, cls="equity", category="Flexi Cap")
    assert sc.lt_gain == pytest.approx(500) and sc.st_gain == pytest.approx(500)
    assert sc.load == pytest.approx(10 * 150 * 0.01)        # only the young lot pays the 1% exit load


def test_grandfathering():
    lot = [T.Lot(date(2017, 6, 1), 10, 50)]
    # cost becomes the 31 Jan 2018 NAV (80) when the sale price is above it
    assert T.sell(lot, 10, TODAY, 100, grandfather_nav=80).lt_gain == pytest.approx(200)
    # ... and the sale price when that is lower: no gain, no loss
    assert T.sell(lot, 10, TODAY, 70, grandfather_nav=80).lt_gain == pytest.approx(0)
    # units bought after 31 Jan 2018 are not grandfathered
    assert T.sell([T.Lot(date(2018, 3, 1), 10, 50)], 10, TODAY, 100, grandfather_nav=80).lt_gain == pytest.approx(500)


def test_ltcg_exemption_and_cess():
    sc = T.SaleCost(lt_gain=200_000)
    t = T.tax_due(sc, "equity", 0.3, exempt_left=125_000)
    assert t["exempt_used"] == pytest.approx(125_000)
    assert t["tax"] == pytest.approx(75_000 * 0.125 * 1.04)
    # the next sale in the same financial year has no exemption left
    assert T.tax_due(T.SaleCost(lt_gain=50_000), "equity", 0.3, exempt_left=0)["tax"] == pytest.approx(50_000 * 0.125 * 1.04)


def test_short_term_loss_offsets_long_term_gain():
    t = T.tax_due(T.SaleCost(st_gain=-30_000, lt_gain=200_000), "equity", 0.3, exempt_left=125_000)
    assert t["tax"] == pytest.approx((170_000 - 125_000) * 0.125 * 1.04)


def test_financial_year_boundary():
    assert T.fy_start(date(2027, 3, 31)) == date(2026, 4, 1)
    assert T.fy_start(date(2027, 4, 1)) == date(2027, 4, 1)


def test_exit_load_windows():
    young = [T.Lot(TODAY - timedelta(days=20), 10, 10)]
    assert T.sell(young, 10, TODAY, 10, category="Arbitrage").load == pytest.approx(100 * 0.0025)
    assert T.sell([T.Lot(TODAY - timedelta(days=40), 10, 10)], 10, TODAY, 10, category="Arbitrage").load == 0
    assert T.sell([T.Lot(TODAY - timedelta(days=400), 10, 10)], 10, TODAY, 10, category="Mid Cap").load == 0


def test_elss_lock_in():
    sc = T.sell([T.Lot(TODAY - timedelta(days=700), 10, 10)], 10, TODAY, 12, category="ELSS")
    assert sc.locked_units == pytest.approx(10)
    assert T.sell([T.Lot(TODAY - timedelta(days=1200), 10, 10)], 10, TODAY, 12, category="ELSS").locked_units == 0


def test_new_debt_is_slab_whatever_the_holding():
    sc = T.sell([T.Lot(date(2023, 6, 1), 10, 10)], 10, TODAY, 13, cls="debt", category="Short Term")
    assert sc.st_gain == pytest.approx(30) and sc.lt_gain == 0
    assert T.tax_due(sc, "debt", 0.3, 125_000)["tax"] == pytest.approx(30 * 0.3 * 1.04)


def test_unknown_dates_bracket_the_cost():
    sc = T.sell([T.Lot(None, 10, 100)], 10, TODAY, 150, category="Mid Cap")
    assert sc.unknown_gain == pytest.approx(500) and sc.load_undated == pytest.approx(15)
    hi = T.tax_due(sc, "equity", 0.3, 125_000, unknown_as="ST")["tax"]
    lo = T.tax_due(sc, "equity", 0.3, 125_000, unknown_as="LT")["tax"]
    assert hi == pytest.approx(500 * 0.2 * 1.04) and lo == 0


def test_cheaper_on_is_the_long_term_date():
    d = TODAY - timedelta(days=300)
    assert T.cheaper_on([T.Lot(d, 10, 100)], TODAY, 150) == d + timedelta(days=366)
    assert T.cheaper_on([T.Lot(d, 10, 200)], TODAY, 150) is None      # a lot at a loss has no reason to wait


# ------------------------------------------------------------------ profile and glide
def test_capacity_caps_attitude():
    assert P.Client(risk_attitude="very_aggressive", risk_capacity="moderate").profile == "moderate"
    assert P.Client(risk_attitude="conservative", risk_capacity="very_aggressive").profile == "conservative"


def test_glide_path():
    assert P.glide(None, "aggressive") == C.MAX_EQUITY["aggressive"]
    assert P.glide(3, "very_aggressive") == pytest.approx(0.30)
    assert P.glide(4, "very_aggressive") == pytest.approx(0.40)
    assert P.glide(20, "moderate") == C.MAX_EQUITY["moderate"]
    assert P.glide(2, "moderate") < P.glide(6, "moderate")


def test_overlap_is_a_share():
    w = D.weights()
    if len(w) < 2:
        pytest.skip("no portfolio data")
    a, b = list(w)[:2]
    o = D.overlap(a, b)
    assert 0 <= o <= 1 and o == pytest.approx(D.overlap(b, a))
    assert D.overlap(a, a) == pytest.approx(min(1.0, w[a].sum()), rel=1e-6)


# ------------------------------------------------------------------ synthetic clients
def _holding(row, value, days_old=800):
    nav = float(row["nav_latest"])
    units = value / nav
    return Holding(name=row["name"], plan=row["plan_type"], units=units, nav=nav, value=value, invested=value * 0.8,
                   lots=[T.Lot(TODAY - timedelta(days=days_old), units, nav * 0.8)], code=int(row["code"]), fund=row,
                   exact_lots=True, source="test")


def _pick(category, tier, plan="Regular", n=0):
    f = D.funds()
    rows = f[(f.category == category) & (f.tier == tier) & (f.plan_type == plan) & f.nav_latest.notna()].sort_values("score", ascending=False)
    if len(rows) <= n:
        pytest.skip(f"no {tier} {category} fund in the data")
    return rows.iloc[n]


def _port(hs):
    return Portfolio("Test", "", TODAY, hs, "test")


def test_conservative_retiree_three_years_out():
    hs = [_holding(_pick("Small Cap", "A+"), 2_000_000), _holding(_pick("Flexi Cap", "A+"), 2_000_000)]
    c = P.Client(goal="retirement", target_today=5_000_000, target_year=2029, sip=20_000, risk_attitude="moderate",
                 risk_capacity="conservative", slab=0.3)
    p = P.build(_port(hs), c)
    assert p.profile == "conservative"
    assert p.target.get("small", 0) == 0
    assert sum(v for k, v in p.target.items() if k in C.EQUITY_BUCKETS) == pytest.approx(0.30)
    assert all(b not in ("small",) for f, a, b in p.sip)                    # no new money into small caps
    assert any(t["bucket"] in ("parked", "debt") for t in p.theses)          # the shift to safety is explained


def test_aggressive_thirty_year_old():
    hs = [_holding(_pick("Mid Cap", "A+"), 300_000), _holding(_pick("Large & Mid Cap", "A+"), 300_000)]
    c = P.Client(goal="growth", sip=50_000, risk_attitude="aggressive", risk_capacity="aggressive", slab=0.3)
    p = P.build(_port(hs), c)
    assert sum(a for f, a, b in p.sip) == pytest.approx(50_000)
    assert all(a >= C.MIN_SIP_PER_FUND and a % C.SIP_ROUND == 0 for f, a, b in p.sip)
    assert all(f["tier"] in C.NEW_MONEY_TIERS for f, a, b in p.sip)
    assert len({f["amc"] for f, a, b in p.sip}) == len(p.sip)              # one fund house per new-money fund
    assert not any(v.action == "exit" for v in p.verdicts)                   # nothing sound gets sold


def test_messy_sixteen_fund_portfolio():
    spec = [("Small Cap", "A+", 0), ("Small Cap", "C", 0), ("Small Cap", "C", 1), ("Mid Cap", "A+", 0), ("Mid Cap", "C", 0),
            ("Mid Cap", "B", 0), ("Flexi Cap", "C", 0), ("Flexi Cap", "B", 0), ("Flexi Cap", "A", 0), ("Large & Mid Cap", "C", 0),
            ("Large & Mid Cap", "A+", 0), ("Multi Cap", "B", 0), ("Large Cap", "B", 0), ("Large Cap", "C", 0),
            ("Arbitrage", "A", 0), ("Arbitrage", "A", 1)]
    hs = []
    for cat, tier, n in spec:
        hs.append(_holding(_pick(cat, tier, n=n), 1_000_000 if cat == "Arbitrage" else 200_000, days_old=200 if tier == "C" else 900))
    c = P.Client(goal="growth", sip=50_000, risk_attitude="very_aggressive", risk_capacity="very_aggressive", slab=0.3)
    p = P.build(_port(hs), c)
    v = {x.h.code: x for x in p.verdicts}
    for h, (cat, tier, n) in zip(hs, spec):
        if tier == "C":
            assert v[h.code].action == "exit", h.name
        if tier in ("A+", "A") and cat != "Arbitrage":
            assert v[h.code].action in ("add", "hold"), h.name
    # a C fund bought 200 days ago has a short-term gain and a 1% exit load: it waits until that is cheaper
    for x in p.verdicts:
        if x.action == "exit" and x.when.startswith("now") and not any(code == "R4" for code, _ in x.reasons):
            assert x.cost_high <= C.SELL_COST_OK * x.sell_value, x.h.name
        if x.action == "exit" and x.h.lots[0].date and (TODAY - x.h.lots[0].date).days < 365:
            assert not x.when.startswith("now"), (x.h.name, x.when)
    funds_after = {x.h.code for x in p.verdicts if x.action in ("add", "hold", "stop")} | {int(f["code"]) for f, a, b in p.sip}
    assert len(funds_after) <= 10
    assert sum(a for f, a, b in p.deploy) > 1_500_000                          # the parked money is put to work


def test_old_units_sold_now_young_units_later():
    row = _pick("Mid Cap", "C")
    nav = float(row["nav_latest"])
    old = T.Lot(TODAY - timedelta(days=900), 1000 / nav * 100, nav * 0.7)
    young = T.Lot(TODAY - timedelta(days=90), 1000 / nav * 100, nav * 0.9)
    h = Holding(name=row["name"], plan=row["plan_type"], units=old.units + young.units, nav=nav, value=(old.units + young.units) * nav,
                invested=0, lots=[old, young], code=int(row["code"]), fund=row, exact_lots=True)
    p = P.build(_port([h, _holding(_pick("Flexi Cap", "A+"), 2_000_000)]),
                P.Client(sip=20_000, risk_attitude="aggressive", risk_capacity="aggressive"))
    v = next(x for x in p.verdicts if x.h.code == h.code)
    assert v.action == "exit" and v.when.startswith("now for")
    assert v.sell_now == pytest.approx(old.units * nav)
    assert (young.date + timedelta(days=366)).strftime("%d %b %Y") in v.when
