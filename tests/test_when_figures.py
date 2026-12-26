"""The worked figures on /when/ pages, each worked here a second way: from the rates by hand, not through the page's own code."""
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
from sections import when as W  # noqa: E402

DIST = ROOT / "site" / "dist" / "when"
node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")


def page(name):
    p = DIST / name / "index.html"
    if not p.exists():
        pytest.skip("site not built")
    t = p.read_text(encoding="utf-8")
    return t[t.index("<main"):t.index("</main>")]


def regular():
    return {str(f["code"]) for f in json.loads((ROOT / "site/data/funds.json").read_text()) if f["plan_type"] == "Regular"}


@node
def test_three_crore():
    f = W.three_crore()
    # 18 lakh of business income, new regime: 4-8 lakh 5%, 8-12 10%, 12-16 15%, 16-18 20% = 20+40+60+40 = 1,60,000. Gain 2.4 crore at 12.5%.
    assert f["usual"] == round(160000 * 1.04) == 166400
    assert f["all"] == round((160000 + 24000000 * .125) * 1.15 * 1.04)       # surcharge 15% above 1 crore (capped at 15% on such gains), cess 4%
    assert f["due"] == f["all"] - 124800 and f["left"] == 30000000 - f["due"]
    # tax missed: 15 June 15%, 15 September 45%, 15 December 75%, 15 March 100%, each short of what he paid; then April to July at 1% a month
    h = lambda x: x // 100 * 100
    t, late = f["all"], 0
    for share, paid, months in ((.15, 24960, 3), (.45, 74880, 3), (.75, 124800, 3), (1, 124800, 1)):
        late += h(t * share - paid) * .01 * months
    assert abs(f["late"] - (late + h(t - 124800) * .04)) <= 2
    # a dividend of 1 crore: 24 lakh in slabs = 3 lakh, 76 lakh at 30%, surcharge 10%, cess
    assert f["dividend"] == round((300000 + 7600000 * .3) * 1.10 * 1.04)
    assert f["bonus_tax"] == round(1200000 * .3 * 1.04)


@node
def test_flat():
    f = W.flat()
    assert f["gain"] == 14000000 and f["tds"] == f["price"] // 100
    # salary 20 lakh less 75,000: 20+40+60+65 thousand = 1,85,000. Total above 1 crore: surcharge 15% on salary tax too
    usual, extra = 185000 * 1.04, lambda g: (185000 + g * .125) * 1.15 * 1.04 - 185000 * 1.04
    assert abs(f["pay"] - extra(14000000)) <= 1 and abs(f["bonds"] - extra(9000000)) <= 1
    # a house of 1 crore: it comes off the gain in both ways (s.82(1)(i) with s.197(3)). Indexed: 1,48,00,000 less 8,00,000 x 384/109, less 1 crore
    idx = 14800000 - 800000 * 384 / 109
    assert round(idx) == f["indexed"] == 11981651
    assert abs(f["part"] - ((185000 + (idx - 10000000) * .2) * 1.10 * 1.04 - usual)) <= 1 and f["part"] == 472642     # total 59.25 lakh: surcharge 10%
    assert f["part_way"][2].startswith("20%") and abs(f["part_way"][3] - ((185000 + 500000) * 1.10 * 1.04 - usual)) <= 1 and f["part_way"][3] == 591240
    assert f["nil_way"][0] == 0 and idx < 12000000 and [f[k][2] for k in ("pay_way", "bond_way")] == ["12.5%"] * 2
    a, b = f["rates"]
    assert a[2:] == (1750000, round((14800000 - 800000 * 384 / 109) * .2)) and a[2] < a[3]
    assert b[2:] == (1225000, round((14800000 - 5000000 * 384 / 167) * .2)) and b[3] < b[2]
    # the 12.5% way stays the lower one after 50 lakh of bonds, whichever gain the relief is taken from
    assert 9000000 * .125 < (14800000 - 800000 * 384 / 109 - 5000000) * .2
    assert 9000000 * .125 < 9000000 * .2


@node
def test_parents_flat():
    f = W.parents()
    # 1.5 crore less 2 lakh of costs less 12 lakh, its value on 1 April 2001 (not the 4 lakh paid in 1994)
    assert f["gain"] == 15000000 - 200000 - 1200000 == 13600000 and f["paid"] < f["cost"]
    # long term: 12.5%. Salary 20 lakh less 75,000 is 1,85,000 of tax; total income above 1 crore, so surcharge 15% on all of it; cess 4%
    assert f["tax"] == round((185000 + 13600000 * .125) * 1.15 * 1.04 - 185000 * 1.04) == 2062060
    # the other way: 12 lakh x 384/100 = 46,08,000 of cost, 20% of 1,01,92,000. From 2022 (index 331) the cost rises less, so the tax is higher
    assert f["plain"] == 1700000 and f["indexed"] == (14800000 - 4608000) * .2 == 2038400
    assert f["plain"] < f["indexed"] < f["indexed_2022"] == round((14800000 - 1200000 * 384 / 331) * .2)
    t = page("property-sold")
    assert "46.08" in t and all(x in t for x in ('href="#inherited"', 'id="inherited"', "₹20,62,060", "₹20,38,400", "₹1,26,78,140"))      # 1.5 crore - 2 lakh - 21,21,860


def test_retiring():
    m, v = W.drawdown(.4)
    assert m[0] == "2007-12" and m[1] == "2008-01" and len(m) == len(v) and v[0] == 20000000
    # with no return at all, only the withdrawals are left: 12 months of 1 lakh, then 12 of 1.06 lakh
    eq = W.whole
    try:
        W.whole = lambda k: ([f"m{i}" for i in range(25)], [0.0] * 24)
        W.drawdown.cache_clear()
        assert abs(W.drawdown(.4)[1][-1] - (20000000 - 1200000 - 1272000)) < 1
    finally:
        W.whole = eq
        W.drawdown.cache_clear()
    # January 2008 comes from AMFI's NAVs of both days: shares fell by about a sixth, and the end of the month agrees with the site's own series
    series = {k: json.loads((ROOT / f"site/data/series/{k}.json").read_text()) for k in W.JAN08}
    for k, funds in W.JAN08.items():
        assert {c for c, v in series[k]["nav"].items() if v[0] and c in regular()} == set(funds)
    assert all(abs(series["flexi-cap"]["nav"][c][0] / b - 1) < 1e-4 for c, (_, b) in W.JAN08["flexi-cap"].items())
    assert abs(W.whole("flexi-cap")[1][0] + .162145) < 1e-5 and abs(W.whole("corporate-bond")[1][0] - .016035) < 1e-5
    # the two lines of the drawing, worked again: years of spending left
    for first, years in ((100000, 4.4), (75000, 15.2)):
        e, d, take = 8000000., 12000000., first
        for k, (x, y) in enumerate(zip(W.whole("flexi-cap")[1], W.whole("corporate-bond")[1])):
            if k and k % 12 == 0:
                take, e, d = take * 1.06, (e + d) * .4, (e + d) * .6
            cut = take / (e + d)
            e, d = e * (1 - cut) * (1 + x), d * (1 - cut) * (1 + y)
        assert abs(e + d - W.drawdown(.4, first)[1][-1]) < 1
        if m[-1] == "2026-11":
            assert abs((e + d) / take / 12 - years) < .05
    # what makes it last: with rent rising like prices it is a smaller first figure; a flat pension helps less; two more years of work, both sums grown
    assert W.lasts(100000, .08, other=30000, other_rise=.06) == W.lasts(70000, .08) == 32
    assert (W.lasts(100000, .08), W.lasts(75000, .08), W.lasts(100000, .08, other=30000), W.lasts(112360, .08, 23328000)) == (20, 29, 25, 21)
    # years a sum lasts, by adding up the discounted withdrawals: each year costs 1.06/1.08 of the one before
    for first, r in ((60000, .07), (80000, .08), (100000, .09)):
        q, year = (1 + r) ** (-1 / 12), first * sum((1 + r) ** (-k / 12) for k in range(12))
        n, spent = 0, 0
        while spent + year * (1.06 / (1 + r)) ** n <= 20000000:
            spent += year * (1.06 / (1 + r)) ** n
            n += 1
        assert W.lasts(first, r) == n


@node
def test_moving():
    assert W.moving()["tax"] == round((3100000 - 125000) * .125 * 1.04)


@node
def test_shares_and_course():
    f, c, z = W.shares(), W.course(), W.stretches()
    assert (f["new"], f["old"]) == (round(200000 * .3 * 1.04), round(1400000 * .125 * 1.04)) == (62400, 182000)
    assert (c["one"], c["two"]) == (60000, 40000)                       # 2% of 30 lakh; 2% of 10 lakh, twice
    assert abs(c["a"] - 4000000 * 1.31079601) < 1 and abs(c["b"] - 4000000 * 1.4025517307) < 1
    assert z[1][1] > z[3][1] >= z[5][1] and z[1][0] - z[3][0] == 24     # longer stretches: fewer of them, and fewer that lost


def test_every_page_has_its_own_words():
    rows = W.CLOSING
    assert len({r[0] for r in rows}) == len({r[1] for r in rows}) == len({r[4] for r in rows}) == len(rows)


def test_death_page_keeps_its_rules():
    t = page("someone-has-died")
    assert "Nothing has to be decided this week" in t and "<mark" not in t
    assert "WhatsApp us" in t and "You will not be asked to decide anything" in t and 'href="tel:' in t and "That includes us" in t
    assert not re.search(r"\bfree\b|A\+|rating", re.sub(r'<section class="rs who">.*?</section>', "", t, flags=re.S), re.I)


def test_what_must_be_said():
    """facts that a family could lose money or a right without"""
    say = lambda n: re.sub(r"\s+", " ", re.sub("<[^>]+>", "", page(n)))
    death, sale, retiring, money = say("someone-has-died"), say("property-sold"), say("retiring"), say("money-in-the-bank")
    assert "either or survivor" in death and "Life insurance is different." in death and "whether there was accident cover" in death
    assert "60 or more" in sale and "You owe no advance tax" in sale and "₹4,72,642" in sale and "1.20 crore" in sale
    assert "too much for two long lives" in retiring and "up to 80%" in retiring and "Only 60% is free of tax" in retiring
    assert "If part of it is for a house" in money and "beat their index" not in money
    pm = __import__("sections.products", fromlist=["pms_spread"]).pms_spread()                  # the same figures as /invest/pms/
    assert 5e6 < pm["low"] < pm["mid"] < pm["top"] and all(f"₹{pm[k] / 1e5:.1f} lakh" in money for k in ("top", "low"))
