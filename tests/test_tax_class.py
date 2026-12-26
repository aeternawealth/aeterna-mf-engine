"""Overseas equity funds are not equity-oriented for tax, whatever AMFI category they sit in (Dec 2026 fix)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import config as C  # noqa: E402


def test_overseas_funds_are_taxed_as_other():
    for cat, name in [("Index Fund", "ICICI Prudential NASDAQ 100 Index Fund - Direct Plan - Growth"),
                      ("Index Fund", "Motilal Oswal S&P 500 Index Fund - Regular Plan Growth"),
                      ("Sectoral/Thematic", "ICICI Prudential US Bluechip Equity Fund - Growth"),
                      ("Sectoral/Thematic", "Nippon India Taiwan Equity Fund - Direct Plan - Growth"),
                      ("Sectoral/Thematic", "Nippon India Japan Equity Fund - Growth"),
                      ("Sectoral/Thematic", "Franklin Asian Equity Fund - Growth"),
                      ("Sectoral/Thematic", "Aditya Birla Sun Life International Equity Fund - Growth")]:
        assert C.tax_class(cat, name) == "other", name


def test_indian_equity_and_mixed_funds_keep_their_class():
    assert C.tax_class("Large Cap", "HDFC Large Cap Fund - Growth") == "equity"
    assert C.tax_class("Index Fund", "UTI Nifty 50 Index Fund - Growth") == "equity"
    assert C.tax_class("Sectoral/Thematic", "SBI Banking & Financial Services Fund - Growth") == "equity"
    assert C.tax_class("Index Fund", "Edelweiss MSCI India Domestic & World Healthcare 45 Index Fund") == "equity"
    assert C.tax_class("Flexi Cap", "Bandhan Flexi Cap Fund - Growth") == "equity"   # 'Bandhan' must not hit \bus\b
    assert C.tax_class("Balanced Hybrid", "Some Balanced Hybrid Fund") == "other"
    assert C.tax_class("Liquid", "Some Liquid Fund") == "debt"


def test_no_indian_equity_fund_on_the_live_list_is_reclassified():
    """Every fund name the rule catches on the current list is one that invests abroad."""
    import json
    path = Path(__file__).resolve().parents[1] / "site" / "data" / "funds.json"
    if not path.exists():
        return
    caught = {f["name"] for f in json.loads(path.read_text()) if f["tax"] == "equity"
              and C.tax_class(f["category"], f["name"]) == "other"}
    abroad = ("NASDAQ", "S&P 500", "US ", "Taiwan", "Japan", "Asian", "International", "China", "Global", "World")
    assert all(any(k.lower() in n.lower() for k in abroad) for n in caught), caught
