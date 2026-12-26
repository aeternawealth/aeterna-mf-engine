"""Every check on collected portfolios must fail loudly (engine/portfolios.py, .claude/skills/data-pipeline). No network."""
import datetime as dt
import json
import types

import openpyxl
import pandas as pd
import pytest
import zstandard

from engine import holdings as H
from engine import portfolios as P
from engine.portfolio_open.base import Disclosure

M = "2026-11"
BANK, ISINS = "INE040A01034", [f"INE{i:03d}A01011" for i in range(1, 40)]


def sheet(path, scheme, as_on="30 November 2026", weights=None, cash=2.0, futures=0):
    """A SEBI-format monthly portfolio, as fund houses publish it."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append([f"Scheme Name: {scheme}"])
    ws.append([f"Portfolio as on {as_on}"])
    ws.append(["Name of the Instrument", "ISIN", "Industry", "Quantity", "Market value (Rs. in Lakhs)", "% to NAV"])
    ws.append(["Equity & Equity related"])
    for isin, w in zip(ISINS, weights or [4.9] * 20):
        ws.append([f"Company {isin}", isin, "Banks", 1000, w * 10, w])
    ws.append(["TREPS", "", "", "", cash * 10, cash])
    if futures:
        ws.append(["NIFTY December 2026 Future", "", "", "", futures * 10, futures])
    ws.append(["Grand Total", "", "", "", 1000, 100])
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def row(name, category="Small Cap", tier="A", asset="Equity", amc="Union Mutual Fund"):
    return {"pair_key": f"{amc}|{name}".lower(), "name": name, "amc": amc, "category": category, "tier": tier, "asset_class": asset,
            "peer_group": category, "benchmark": "NIFTY 500", "plan_type": "Regular", "code": 1}


FUNDS = ["Union Small Cap Fund", "Union Midcap Fund", "Union Flexi Cap Fund", "Union Large Cap Fund"]
UNI = pd.DataFrame([row(FUNDS[0]), row(FUNDS[1], "Mid Cap"), row(FUNDS[2], "Flexi Cap"), row(FUNDS[3], "Large Cap"),
                    row("Union Arbitrage Fund", "Arbitrage", asset="Hybrid"), row("Union New Fund", "Value", tier="Unrated")])


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "HOLD_DIR", tmp_path / "holdings")
    monkeypatch.setattr(H, "HOLD_DIR", tmp_path / "holdings")
    monkeypatch.setattr(P, "INBOX", tmp_path / "inbox")
    monkeypatch.setattr(P, "OUT", tmp_path / "out")
    return tmp_path


def put(home, name, **k):
    return sheet(home / "holdings" / M / "raw" / "union" / f"{name.replace(' ', '_')}.xlsx", name, **k)


def checked(**k):
    portfolios, notes = P.load(M, ["union"], log=lambda *a: None)
    return P.check(M, portfolios, UNI, notes, **k)


# ------------------------------------------------------------- the file
def test_a_web_page_saved_as_xls_is_refused():
    with pytest.raises(ValueError, match="web page"):
        P.valid_file(b"\n<!DOCTYPE html><html><head><title>Access denied</title>" + b" " * 2000)
    with pytest.raises(ValueError, match="not a spreadsheet"):
        P.valid_file(b"PK")


def test_a_web_page_from_the_site_is_a_named_failure_and_leaves_no_file(home, monkeypatch):
    page = types.SimpleNamespace(status_code=200, content=b"<html>" + b"x" * 5000, raise_for_status=lambda: None)
    monkeypatch.setattr(P, "session", lambda *a: types.SimpleNamespace(request=lambda *a, **k: page))
    monkeypatch.setattr(P, "list_files", lambda s, m: [Disclosure(amc=s, period=m, url="https://x/a.xls")])
    bad = P.fetch(M, ["union"], log=lambda *a: None)
    assert "web page" in bad["union"][0]
    assert not list((home / "holdings").rglob("a.xls")) and P.read_manifest(M) == {}


def test_one_failing_fund_house_does_not_stop_the_rest_and_known_files_are_not_fetched_again(home, monkeypatch):
    asked = []

    def request(method, url, **k):
        asked.append(url)
        return types.SimpleNamespace(status_code=200, content=b"PK" + b"0" * 600, raise_for_status=lambda: None)

    def files(slug, month):
        if slug == "navi":
            raise RuntimeError("likely blocked")
        return [Disclosure(amc=slug, period=month, url=f"https://x/{slug}.xlsx")]
    monkeypatch.setattr(P, "session", lambda *a: types.SimpleNamespace(request=request))
    monkeypatch.setattr(P, "list_files", files)
    for _ in range(2):
        bad = P.fetch(M, ["dsp", "navi", "tata"], log=lambda *a: None)
        assert list(bad) == ["navi"] and "likely blocked" in bad["navi"][0]
    assert sorted(asked) == ["https://x/dsp.xlsx", "https://x/tata.xlsx"]
    assert {k[0] for k in P.read_manifest(M)} == {"dsp", "tata"}


# ------------------------------------------------------------- the fund
def test_a_wrong_month_is_dropped_and_named(home):
    put(home, FUNDS[0], as_on="31 October 2026")
    c = checked()
    assert c["equity_received"] == 0
    assert any("wrong month" in n and "2026-10-31" in n for n in c["houses"][0]["notes"])


def test_in_month():
    assert P.in_month("2026-11-30", M) and P.in_month("2026-11-27", M) and P.in_month("2026-12-01", M)
    assert not any(P.in_month(x, M) for x in ("2026-11-15", "2026-10-31", "2026-12-31", "2025-11-30", "", None))


def test_a_fund_at_60_percent_is_refused_by_name(home):
    put(home, FUNDS[0], weights=[2.9] * 20)
    put(home, FUNDS[1])
    c = checked()
    assert c["equity_received"] == 1 and "Union Small Cap Fund (its weights add to 60%)" in c["houses"][0]["missing"]


def test_futures_listed_on_top_of_the_assets_do_not_fail_a_full_portfolio(home):
    put(home, FUNDS[0], futures=4)
    put(home, FUNDS[1], futures=4, weights=[2.9] * 20)
    assert checked()["equity_received"] == 1


def test_hedged_funds_have_their_own_band():
    assert P.weight_ok(118, "Arbitrage") and not P.weight_ok(60, "Arbitrage")
    assert P.weight_ok(100, "Small Cap") and not P.weight_ok(118, "Small Cap") and not P.weight_ok(97, "Small Cap")


# ------------------------------------------------------- the fund house
def test_half_the_funds_missing_is_not_in(home):
    put(home, FUNDS[0])
    put(home, FUNDS[1])
    c = checked(today=dt.date(2026, 12, 5))
    h = c["houses"][0]
    assert (h["expected"], h["received"], h["in"], c["complete"]) == (5, 2, False, False)
    assert set(h["missing"]) == {*FUNDS[2:], "Union Arbitrage Fund"} and c["office"] == []
    late = checked(today=dt.date(2026, 12, 12))
    assert late["office"] == ["union"] and "tools/pc_download.py --month 2026-11 --only union" in P.to_markdown(late)


def test_in_means_every_rated_fund(home):
    for f in FUNDS + ["Union Arbitrage Fund"]:
        put(home, f)
    c = checked()
    assert c["complete"] and c["houses"][0]["source"] == "site"         # the unrated fund is not waited for


def test_most_files_giving_nothing_is_a_warning(home):
    put(home, FUNDS[0])
    for i in range(4):
        wb = openpyxl.Workbook()
        wb.active.append(["Riskometer"])
        wb.save(home / "holdings" / M / "raw" / "union" / f"risk{i}.xlsx")
    assert "only 1 of 5 files gave holdings" in checked()["houses"][0]["notes"]


# ---------------------------------------------------------- the sources
def published(schemes, month=M, columns=None):
    rows = [{"amc": "union", "period": month, "as_on": "2026-11-30", "scheme": s, "sheet": "S", "section": "Equity", "subsection": "", "name": "X",
             "isin": i, "industry_rating": "Banks", "quantity": "1", "market_value_lakh": "1", "pct_nav": "5", "ytm": "", "source": "u.xlsx"}
            for s in schemes for i in ISINS[:20]]
    return zstandard.compress(pd.DataFrame(rows)[columns or list(rows[0])].to_csv(index=False).encode())


def answer(monkeypatch, status=200, content=b""):
    def get(url, **k):
        def bad():
            if status >= 400:
                raise RuntimeError(f"HTTP {status}")
        return types.SimpleNamespace(status_code=status, content=content, raise_for_status=bad)
    monkeypatch.setattr(P, "session", lambda *a: types.SimpleNamespace(get=get))


def test_the_site_comes_before_the_published_copy_fund_by_fund_and_our_copy_is_saved(home, monkeypatch):
    put(home, FUNDS[0])
    answer(monkeypatch, content=published(FUNDS))
    assert P.fetch(M, ["union"], published=True, log=lambda *a: None) == {}
    assert (home / "holdings" / M / "published_union.csv.gz").exists()
    answer(monkeypatch, 404)                      # the project goes away: what we took stays ours
    c = checked()
    assert c["equity_received"] == 4 and c["houses"][0]["source"] == "site 1 + published 3"


@pytest.mark.parametrize("status, content, why", [(404, b"", "no published copy"), (500, b"", "HTTP 500"), (200, b"junk", "published copy"),
                                                  (200, published(FUNDS, "2026-10"), "does not have the month"),
                                                  (200, published(FUNDS, columns=["period", "scheme"]), "layout changed")])
def test_a_bad_published_copy_never_raises(home, monkeypatch, status, content, why):
    answer(monkeypatch, status, content)
    rows, bad = P.fetch_published("union", M)
    assert rows == [] and why in bad[0]


def test_release_gone_the_rest_completes_and_the_fund_house_keeps_last_month(home, monkeypatch):
    """End to end: Union refuses us and the project is gone. Tata still comes in; Union's funds keep October, dated October."""
    u = pd.concat([UNI, pd.DataFrame([row("Tata Small Cap Fund", amc="Tata Mutual Fund")])], ignore_index=True)
    (home / "out").mkdir()
    u.to_csv(home / "out" / "rankings.csv", index=False)
    october = pd.DataFrame([{"pair_key": u.pair_key[0], "n_stocks": 50, "equity_pct": 97.0, "mandate_ok": 1, "holdings_month": "2026-10"},
                            {"pair_key": u.pair_key[6], "n_stocks": 60, "equity_pct": 96.0, "mandate_ok": 1, "holdings_month": "2026-10"}])
    H.save_cached(october, "2026-10")
    good = sheet(home / "t.xlsx", "Tata Small Cap Fund").read_bytes()

    def files(slug, month):
        if slug == "union":
            raise ConnectionError("refused")
        return [Disclosure(amc=slug, period=month, url="https://x/t.xlsx")]

    def get(url, **k):
        return types.SimpleNamespace(status_code=404)
    monkeypatch.setattr(P, "session", lambda *a: types.SimpleNamespace(
        get=get, request=lambda *a, **k: types.SimpleNamespace(status_code=200, content=good, raise_for_status=lambda: None)))
    monkeypatch.setattr(P, "list_files", files)
    monkeypatch.setattr(H, "load_mcap_list", lambda: None)
    portfolios, c = P.collect(M, ["union", "tata"], log=lambda *a: None, today=dt.date(2026, 12, 19))
    assert not c["complete"] and c["office"] == ["union"]
    assert {h["slug"]: h["in"] for h in c["houses"]} == {"union": False, "tata": True}
    notes = next(h["notes"] for h in c["houses"] if h["slug"] == "union")
    assert any("refused" in n for n in notes) and "no published copy" in notes
    assert json.loads((home / "out" / "portfolio_coverage.json").read_text())["month"] == M
    hold, month = H.with_fallback(H.analyse(M, u, portfolios, "2026-10", log=lambda *a: None), M, log=lambda *a: None)
    when = dict(zip(hold.pair_key, hold.holdings_month))
    assert month == M and when == {"tata mutual fund|tata small cap fund": M, "union mutual fund|union small cap fund": "2026-10"}


def test_a_file_dropped_by_hand_is_used(home):
    sheet(home / "inbox" / M / "Union Mutual Fund" / "anything.xlsx", FUNDS[0])
    sheet(home / "inbox" / M / "Tata" / "t.xlsx", "Tata Small Cap Fund")
    c = checked()
    assert c["equity_received"] == 1 and c["houses"][0]["source"] == "office"


def test_the_office_command_saves_a_small_table_the_next_check_reads(home, monkeypatch):
    from tools import pc_download
    sheet(home / "inbox" / M / "union" / "a.xlsx", FUNDS[0])
    monkeypatch.setattr(P, "list_files", lambda s, m: [])
    assert pc_download.save_tables(M, ["union"]) == ["union"]
    (home / "inbox" / M / "union" / "a.xlsx").unlink()
    assert checked()["houses"][0]["source"] == "office"


def test_the_reason_a_site_failed_stays_in_the_table_on_later_runs(home, monkeypatch):
    (home / "out").mkdir()
    UNI.to_csv(home / "out" / "rankings.csv", index=False)

    def refuse(slug, month):
        raise ConnectionError("refused")
    monkeypatch.setattr(P, "list_files", refuse)
    answer(monkeypatch, content=published(FUNDS + ["Union Arbitrage Fund"]))
    for _ in range(2):          # the second run has nothing to ask
        _, c = P.collect(M, ["union"], log=lambda *a: None)
        assert c["complete"] and "refused" in c["houses"][0]["notes"][0]
    assert "refused" in (home / "out" / "portfolio_coverage.md").read_text()


def test_every_fund_house_has_one_small_file_named_as_we_name_it():
    reg = P.registry()
    assert len(reg) == 55
    amcs = set(pd.read_csv("outputs/latest/rankings.csv", usecols=["amc"])["amc"])
    assert amcs <= {m.AMC for m in reg.values()}


# ------------------------------------------------- mistakes of December 2026, one test each
def lines(*rows):
    return pd.DataFrame([{"section": s, "name": n, "isin": i, "quantity": "", "w": w} for s, n, i, w in rows])


def test_nothing_found_never_says_the_fund_house_has_not_published(home, monkeypatch):
    monkeypatch.setattr(P, "list_files", lambda *a, **k: [])
    _, bad = P.fetch_site("union", M, {})
    assert bad == [P.NOTHING] and "our reader" in bad[0] and "yet" not in bad[0]


def test_carnelian_file_is_known_by_the_name_the_page_gives_it():
    from engine.portfolio_open.amcs import carnelian
    page = r'\"url\":\"/api/documents/file/MP_Fund%20(1).xlsx\",\"x\":1,\"name\":\"Monthly Portfolio Carnelian Liquid Fund November 2026\"'
    assert carnelian.ITEM.findall(page) == [("/api/documents/file/MP_Fund%20(1).xlsx", "Monthly Portfolio Carnelian Liquid Fund November 2026")]


def test_a_date_in_a_note_about_an_old_merger_is_not_the_month():
    from engine.portfolio_open.parse import find_meta
    rows = [["PGIM INDIA MONEY MARKET FUND"], ["(The scheme has 1 segregated portfolio, merged w.e.f. January 22, 2022)"], ["Portfolio Statement as on November 30,2026"]]
    assert find_meta(rows, 3, "x")[1] == dt.date(2026, 11, 30)


def test_a_note_about_another_fund_does_not_change_a_funds_name():
    assert H._clean_title("TATA SHORT TERM FUND (The scheme has 1 segregated portfolio created under Corporate Bond Fund )") == "TATA SHORT TERM FUND"


def test_hedges_subtotals_and_a_slipped_net_line_are_read_and_a_short_sheet_is_not():
    eq = [("Equity", f"Company {i}", "INE", 9.8) for i in range(10)]
    assert P.whole(lines(*eq, ("TREPS", "TREPS", "", 1.9), ("Others", "Net Current Assets", "", -32.1))) == pytest.approx(99.9)
    assert P.whole(lines(*eq, ("Derivatives", "HDFC Bank Future", "", -40), ("TREPS", "TREPS", "", 2))) == pytest.approx(100)
    assert P.whole(lines(*eq[:6], ("TREPS", "TREPS", "", 2), ("Others", "Net Current Assets", "", -5))) < 98


def test_every_open_scheme_is_counted_rated_or_not_and_the_missing_one_named(home):
    for f in FUNDS:
        put(home, f)
    c = checked()
    assert c["schemes"]["Union Mutual Fund"]["Active equity"] == [4, 5]
    assert c["schemes_missing"] == ["Union Arbitrage Fund (not received)", "Union New Fund (not received)"]
    assert "Union New Fund (not received)" in P.to_markdown(c)
