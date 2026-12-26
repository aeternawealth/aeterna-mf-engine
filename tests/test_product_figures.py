"""The worked figures on /invest/ pages, each worked here a second way, by hand."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
from sections import products as P  # noqa: E402


def test_family_adds_up():
    assert P.TOTAL == 40_500_000 == sum(v for _, v in P.WHEN)
    assert P.CALLS == 10_000_000 - 4_500_000 and P.CALLS < P.FAMILY[0][1]


def test_tax():
    assert round(P.gain_tax(1_000_000, 400_000)) == round((109_375 + 80_000) * 1.04) == 196_950
    assert round(P.gain_tax(400_000)) == 35_750 and round(2 * P.gain_tax(200_000)) == 19_500
    assert round(P.in_hand(75_000)) == 51_600 and round(800_000 * P.SLAB / 100) == 249_600


def test_returns_bring_the_payments_back_to_nought():
    aif, b = [y - x for _, x, y in P.AIF_LIFE], P.bond()
    assert sum(x for _, x, _ in P.AIF_LIFE) == 100
    for flows, r in ((aif, P.irr(aif)), ([-1_020_000] + [75_000] * 4 + [1_075_000], b["yield"]), ([-1_020_000] + [51_600] * 4 + [1_051_600], b["after"])):
        assert abs(sum(v / (1 + r) ** i for i, v in enumerate(flows))) < max(map(abs, flows)) * 1e-6


def test_insured():
    assert P.insured([(n, {"A": v}) for n, v in P.DEPOSITS]) == 1_500_000
    assert P.insured([(n, {"A": v / 2, "B": v / 2}) for n, v in P.DEPOSITS]) == 3_000_000


def test_spread_is_a_tenth_from_each_end():
    s = P.pms_spread()
    d = json.loads((ROOT / "site/data/pms.json").read_text())
    r = sorted(5_000_000 * (1 + x["apmi"]["r3y"] / 100) ** 3 for x in d["strategies"] if x.get("service") == "D" and x.get("peer_group") == "Large and multi cap" and x.get("tier"))
    assert len(r) == s["n"]
    for edge, beyond in ((s["top"], sum(v > s["top"] + 1 for v in r)), (s["low"], sum(v < s["low"] - 1 for v in r))):
        assert beyond / len(r) <= .11 and edge in r


def test_aif_years_and_the_familys_liquid_fund():
    assert int(P.AIF_LIFE[-1][0]) - int(P.AIF_LIFE[0][0]) == 7
    assert f"₹{P.CALLS // 100000} lakh kept for the AIF" in P.FAMILY[0][2]


def test_rules_read_in_the_primary_texts():
    """each checked on 26 December 2026 in the text the page links to; a change here needs the text read again"""
    t = (ROOT / "site/sections/products.py").read_text(encoding="utf-8")
    for words in ("within three months of receiving the benefits", "5 years, then 3 at a time", "after 6 years, 5 from age 70, 4 from age 80", "or 40% for government staff",
                  "At the end 60% of it is free of tax", "on set dates after the fifth year", "2.5% a year on the sum first put in", "purchased at the original issue and hold to the last day",
                  "it lasts three years", "begin on 1 April 2027. The ₹50 lakh minimum stays", "In the first year of an extension it is 1% again"):
        assert words in t, words
