"""The worked figures on /when/ pages, each worked here a second way: from the rates by hand, not through the page's own code."""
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
    assert abs(f["part"] - ((185000 + 500000) * 1.10 * 1.04 - usual)) <= 1    # total 59.25 lakh: surcharge 10%
    a, b = f["rates"]
    assert a[2:] == (1750000, round((14800000 - 800000 * 384 / 109) * .2)) and a[2] < a[3]
    assert b[2:] == (1225000, round((14800000 - 5000000 * 384 / 167) * .2)) and b[3] < b[2]
    # the 12.5% way stays the lower one after 50 lakh of bonds, whichever gain the relief is taken from
    assert 9000000 * .125 < (14800000 - 800000 * 384 / 109 - 5000000) * .2
    assert 9000000 * .125 < 9000000 * .2


def test_retiring():
    m, v = W.drawdown(.4)
    assert m[0] == "2008-01" and len(m) == len(v) and v[0] == 20000000
    # with no return at all, only the withdrawals are left: 12 months of 1 lakh, then 12 of 1.06 lakh
    eq = W.median_months
    try:
        W.median_months = lambda k: ([f"m{i}" for i in range(25)], [0.0] * 24)
        W.drawdown.cache_clear()
        assert abs(W.drawdown(.4)[1][-1] - (20000000 - 1200000 - 1272000)) < 1
    finally:
        W.median_months = eq
        W.drawdown.cache_clear()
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
    assert "Nothing has to be decided this week." in t and "<mark" not in t
    assert 'href="tel:' in t and "That includes us" in t
    assert not re.search(r"\bfree\b|A\+|rating", re.sub(r'<section class="rs who">.*?</section>', "", t, flags=re.S), re.I)
