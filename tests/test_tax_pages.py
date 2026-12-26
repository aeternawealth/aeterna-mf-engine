"""The tax pages (site/sections/tax.py): every worked figure done here a second way, from the rates by hand, and the page then
checked for the result. Also: each fact has a day to be read again, every old section has one new number, one search a page."""
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
import tax_facts as T  # noqa: E402
from sections import tax as X  # noqa: E402
import tax_rules as RU  # noqa: E402

DIST = ROOT / "site" / "dist" / "income-tax"
node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
L = 100000


def text(name=""):
    p = DIST / name / "index.html"
    if not p.exists():
        pytest.skip("site not built")
    t = p.read_text(encoding="utf-8")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t[t.index("<main"):t.index("</main>")]))


def test_every_fact_has_a_day_to_be_read_again():
    assert T.stale(date(2026, 12, 26)) == []
    assert len(T.stale(date(2030, 1, 1))) == len(T.CHECK_BY)
    assert [d[0] for d in T.DATES] == sorted(d[0] for d in T.DATES)
    old = [s[0] for s in T.SECTIONS]
    assert len(old) == len(set(old))
    new = dict((s[0], s[1]) for s in T.SECTIONS)
    assert (new["80C"], new["54"], new["54EC"], new["54F"], new["112A"], new["111A"], new["87A"], new["139"], new["115BAC"]) == ("123", "82", "85", "86", "198", "196", "156", "263", "202")


def test_index():
    # notified values, 2001-02 to 2026-27
    assert (T.CII[2001], T.CII[2010], T.CII[2017], T.CII[2024], T.CII[2025], T.CII[2026]) == (100, 167, 272, 363, 376, 384) and len(T.CII) == 26


@node
def test_gains():
    g = X.gains()
    assert g["eq_short"] == 3 * L * 208 // 1000 == 62400
    assert g["eq_long"] == (3 * L - 125000) * 13 // 100 == 22750                # 12.5% and 4% cess on it = 13%
    assert g["one_march"] == (6 * L - 125000) * 13 // 100 == 61750 and g["two_marches"] == 45500
    assert g["debt_new"] == 93600 and g["debt_old"] == 39000                      # 3 lakh at 31.2%, at 13%
    assert g["gold_short"] == 156000 and g["gold_long"] == 65000                  # 5 lakh
    assert g["sgb"] == 920000 * 13 // 100 == 119600
    assert g["loss_last"] == 20800 + (2 * L - 125000) * 13 // 100 == 30550        # loss on the long gain: 1 lakh short at 20.8%, 2 lakh long left
    assert g["loss_first"] == (3 * L - 125000) * 13 // 100 == 22750               # loss on the short gain first, 1 lakh of it left for the long
    assert g["on_time"] == 22750 and g["too_late"] == (8 * L - 125000) * 13 // 100 == 87750
    assert g["coins"] == 62400
    # salary 11 lakh less 75,000: 10.25 lakh = 20,000 + 22,500; with the gain the total is 13.25 lakh, so no rebate
    assert g["rebate_lost"] == round(42500 * 1.04) + 22750 == 66950
    assert g["alone"] == 0
    t = text("capital-gains")
    for s in ("₹62,400", "₹22,750", "₹61,750", "₹45,500", "₹93,600", "₹39,000", "₹1,56,000", "₹65,000", "₹1,19,600", "₹30,550", "₹7,800", "₹87,750", "₹66,950", "₹5,25,000"):
        assert s in t, s


def test_property():
    # 60 lakh, cost 20 lakh in 2010-11: 40 lakh x 13%; cost indexed 20 lakh x 384/167 = 45,98,802, gain 14,01,198 x 20.8%
    assert X.two_rates(6000000, 2000000, 2010) == (520000, 291449)
    assert X.two_rates(10000000, 2000000, 2010)[0] < X.two_rates(10000000, 2000000, 2010)[1]       # five times the cost: 12.5% is lower
    for y in range(2001, 2025):                                                                      # at the line the two are equal, on either side they are not
        m = X.times(y)
        assert abs((m - 1) * .125 - (m - 384 / T.CII[y]) * .2) < 1e-9
        a, b = X.two_rates(round(m * 1.02 * 1e7), 10000000, y)
        assert a < b
    t = text("property")
    for s in ("8.6 times", "4.5 times", "1.3 times", "₹2,28,551", "₹1,30,000", "₹5,20,000", "82 (54)", "86 (54F)", "85 (54EC)"):
        assert s in t, s
    assert 40 * 45 / 60 == 30                                                    # land: 45 of 60 lakh in a house frees 30 of the 40 lakh gain


@node
def test_slabs_and_salaries():
    eng = X.engine("T.TAXRULES")
    assert [[hi, round(r * 100)] for hi, r in eng["newSlabs"]] == [[hi, r] for _, hi, r in T.NEW]
    for age, S in T.OLD.items():
        assert [[hi, round(r * 100)] for hi, r in eng["oldSlabs"][age]] == [[hi, r] for _, hi, r in S]

    def by(x, S):
        return sum(max(0, min(x, hi or x) - lo) * r / 100 for lo, hi, r in S)
    for s, new, old, need in X.salaries():
        a, b = by(s - 75000, T.NEW), by(s - 50000, T.OLD["<60"])
        a = 0 if s <= 1275000 else a
        if s < 5000000:
            assert new == round(a * 1.04) and old == round(b * 1.04)
            assert by(s - 50000 - need, T.OLD["<60"]) <= max(a, 12500) + 1        # at that deduction the old one is no higher (up to 5 lakh it is nil by rebate)
    assert dict((s[0], s[3]) for s in X.salaries())[1500000] == 545000
    assert sum(x[3] for x in X.slices(2425000)) == 307500                         # 20 + 40 + 60 + 80 + 100 thousand + 7,500
    t = text("slabs-fy-2026-27")
    for s in ("₹3,19,800", "₹10,400", "₹52,000", "₹74,100", "₹5.45 lakh", "₹8 lakh", "12.8%"):
        assert s in t, s


def test_deposit_and_waiting():
    d = X.deposit()
    assert d["interest"] == 2000000 * 7 // 100 and d["tds"] == 14000 and d["owed"] == [0, 29120, 43680]
    m = X.missed()
    # 3% of 15,000, 45,000 and 75,000, 1% of 1,00,000; nine months from April; five from August; the fee
    assert (m["defer"], m["unpaid"], m["late"], m["all"]) == (450 + 1350 + 2250 + 1000, 9000, 5000, 5050 + 9000 + 5000 + 5000)
    assert "₹29,680" in text("interest-dividends-tds") and "₹15,120" in text("interest-dividends-tds") and "₹24,050" in text("dates-and-returns")


def test_gifts():
    g = X.given()
    assert (g["interest"], g["giver"]) == (140000, 43680)                        # 1,40,000 at 31.2%
    # 45 lakh, cost 5 lakh (April 2001): 40 lakh x 13%; indexed from 2019 (289): cost 6,64,360, gain 38,35,640 x 20.8%
    assert X.plot() == (520000, 797813)
    t = text("gifts-and-inheritance")
    for s in ("₹1,40,000", "₹43,680", "₹5,20,000", "₹7,97,813"):
        assert s in t, s


def test_living_abroad():
    a = X.abroad()
    assert a["nro"] == (93600, 0) and a["equity"] == (62400, 62400) == a["dividend"]
    assert a["flat"] == (2242500, 858000)                                        # 1.5 crore x 14.95%, 60 lakh x 14.3%
    t = text("nri")
    for s in ("₹93,600", "₹62,400", "₹22,42,500", "₹8,58,000", "₹13,84,500"):
        assert s in t, s


@node
def test_deductions():
    """the sixteen sums by hand, and the script gives the same at the same figures"""
    hand = {"section-80c": (150000, 46800), "section-80ccd-1b": (50000, 15600), "section-80ccd-2": (140000, 43680), "section-80d": (75000, 23400), "hra-exemption": (260000, 81120), "section-24b-home-loan-interest": (200000, 62400),
            "section-80e": (120000, 37440), "section-80g": (25000, 7800), "section-80gg": (60000, 18720), "section-80tta": (10000, 3120), "section-80ttb": (50000, 15600), "section-80u": (75000, 23400), "section-80dd": (75000, 23400),
            "section-80ddb": (40000, 12480), "standard-deduction": (75000, 23400), "section-87a-rebate": (None, 20800)}      # 12.2 lakh: 20,000 above the line, and cess
    assert set(hand) == {d["slug"] for d in RU.RULES} and len(hand) == 16
    want, ask = {}, {}
    for d in RU.RULES:
        w = X.worked(d)
        assert (w.get("n"), w["tax"]) == hand[d["slug"]], d["slug"]
        assert w["tax"] and X.R(w["tax"]) in text("deductions/" + d["slug"])
        v = {k: d[k][1] for k in "abc" if d.get(k)}
        v.update({"slab": "30", "s1": "25000", "s2": "50000", "city": "50", "part": "50"}, **({"n": "75000"} if d["calc"] == "flat" else {}))
        want[d["slug"]], ask[d["slug"]] = {k: X.R(x) for k, x in w.items()}, ["tx-" + d["calc"], v, d["limit"]]
    js = (ROOT / "site/sections/tax.js").read_text(encoding="utf-8")
    code = ("const F={},g=n=>{const s=String(Math.round(n));return s.length>3?s.slice(0,-3).replace(/(\\d)(?=(\\d\\d)+$)/g,'$1,')+','+s.slice(-3):s};"
            "globalThis.document={querySelector:q=>q.startsWith('[data-calc')?{}:null};globalThis.window={KT:{inr:n=>'₹'+g(n),calc:(n,f)=>F[n]=f}};globalThis.KT=window.KT;" + js +
            ";const A=" + json.dumps(ask) + ",o={};for(const k in A){const [n,v,l]=A[k];o[k]=F[n](v,{closest:()=>({dataset:{limit:String(l)}})}).out}console.log(JSON.stringify(o))")
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True)
    assert json.loads(out.stdout or "{}") == want, out.stderr[:400]
    # the front page: 15 lakh less 50,000 less 2,25,000 = 12.25 lakh in the old regime
    assert X.tax_old(1225000) == round((12500 + 100000 + 225000 * .3) * 1.04) == 187200 and "₹1,87,200" in text("deductions") and "₹97,500" in text("deductions")


def test_front_page():
    t = text()
    for s in ("₹31,200", "₹20,800", "₹13,000", "Tax is mostly a matter of dates", "80C is now section 123"):
        assert s in t, s


def test_one_search_each_and_sources():
    titles = {}
    for p in sorted(DIST.rglob("index.html")):
        h = p.read_text(encoding="utf-8")
        tt = re.search(r"<title>(.*?)</title>", h).group(1)
        assert tt not in titles, (tt, p, titles[tt])
        titles[tt] = p
        if 'class="kt-src"' in h and "income-tax" in p.parts and "calculator" not in str(p):   # this section's own pages
            d = re.search(r'<meta name="description" content="([^"]*)"', h).group(1)
            assert len(tt.split(" | ")[0]) <= 65 and 100 <= len(d) <= 165, (p, len(tt), len(d))
            assert "checked on 25 December 2026" in h.replace("\u00a0", " ").replace("&nbsp;", " ") and h.count('class="rs who"') == 1
