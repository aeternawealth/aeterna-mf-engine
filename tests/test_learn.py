"""Know-how (site/sections/learn.py): our own figures are worked out again from the data, the sums again by another route,
and the rules every guide keeps. If a figure moves, read the guide again before changing the number here."""
import html
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "site"), str(ROOT / "tools")]
import knowhow_figures as K  # noqa: E402
from sections import learn as L  # noqa: E402

near = lambda a, b, by=2: abs(a - b) <= by
i12 = 1.12 ** (1 / 12) - 1


def test_figures_from_the_data():
    """everything in knowhow.json, from audit/live and site/data. The November portfolios are replaced each month: overlap is then left as it was."""
    month = {x.get("holdings_month") for x in json.loads((ROOT / "site/data/funds.json").read_text())}
    if K.HOLD not in month:
        K.overlap = lambda: L.F["overlap"]
    bad = [x for x in K.differ(L.F, K.work()) if not x[0].startswith("/pms") or "2026-11" in json.dumps(x)]
    assert not bad, bad[:8]


def test_words_that_rest_on_a_figure():
    F = L.F
    assert F["decade"]["years"]["0"] == 0                                    # "every one"
    assert F["decade"]["mid"] == 4 and sum(p > 11 for p in F["decade"]["example"]["places"]) == 4   # "this fund had four"
    fund = next(x for x in json.loads((ROOT / "site/data/funds.json").read_text()) if x["code"] == K.EXAMPLE)
    assert fund["tier"] != "C", "we now rate the fund drawn on /learn/when-to-sell-a-mutual-fund/ C: draw another"
    assert .22 < F["held"]["1"]["below"] < .28 and .003 < F["held"]["7"]["below"] < .006            # one in four, one in two hundred
    assert .23 < F["pms"]["like"] < .28 and F["pms"]["own"] < .1    # three in four, at least partly their own
    assert .045 < F["elss"]["below"] < .055                                  # one in twenty
    assert F["rated"]["ap"] > F["rated"]["first"] > .5 > F["rated"]["c"]
    assert .45 < F["after_bad"]["top"] < .5                                  # "slightly under half"
    p, I, q = F["parts"], F["income"], F["loads"]["equity"]
    assert p["6"]["n"] == 216 and 14 < p["6"]["n"] / p["6"]["bad"] < 15       # one start in fourteen
    assert p["6"]["worst_from"] == p["12"]["worst_from"] == "2008-01" and p["6"]["worst_once"] < -.5   # the end of December 2007; more than half
    assert I["table"]["0.07"]["2008-01"] == {"out": "2026-03"}               # "in its nineteenth year"
    assert q["n"] == q["year"] + q["half"] + q["short"] + q["nil"] + q["two"] == 275
    assert q["year"] / q["n"] < .5 and .08 < q["nil"] / q["n"] < .12         # "fewer than half", "one in ten"
    assert F["loads"]["arbitrage"]["quarter"] > 30 and F["loads"]["credit"]["year"] == 9
    assert F["falls"]["year_after"] > .9                                     # "nearly doubled"
    assert .3 < 1 - F["falls"]["sip"]["low"] / F["falls"]["sip"]["paid_low"] < .35   # "a third"
    assert F["fee"]["mean_stay"] > F["fee"]["mean_move"] and F["fee"]["low_move"] > F["fee"]["low_stay"]
    v = dict(zip(F["falls"]["months"], F["falls"]["values"]))
    a, b, c = (v[f"{y + 1}-11"] / v[f"{y}-11"] - 1 for y in (2023, 2024, 2025))
    assert a > .2 and b < .06 and c < .06                                    # "a strong year, then two dull ones"


def test_worst_start():
    """the lump sum from the top of 2007, by hand from the drawing's own figures; and 5% a year taken from half and half, for one year"""
    v = dict(zip(L.F["falls"]["months"], L.F["falls"]["values"]))
    starts = {m: v[f"{int(m[:4]) + 1}{m[4:]}"] / x - 1 for m, x in v.items() if m <= "2025-11"}
    assert min(starts, key=starts.get) == "2007-12" and abs(starts["2007-12"] - L.F["parts"]["6"]["worst_once"]) < 1e-3
    path, peak = L.F["income"]["paths"]["2008-01"]["path"], v["2007-12"]
    assert near(path[1], (1e7 - 5e5 / 12) * (.5 * v["2008-01"] / peak + .5 * 1.006), 300)


def test_harvest():
    """left alone: the closed form of 120 instalments. used: 1,25,000 moves out of the last tax nine times"""
    a, b = L.harvest(25000, 10, False), L.harvest(25000, 10, True)
    worth = 25000 * ((1 + i12) ** 120 - 1) / i12 * (1 + i12)
    young = 25000 * ((1 + i12) ** 12 - 1) / i12 * (1 + i12)
    short = young - 300000
    assert near(a["worth"], worth) and near(a["tax"], (worth - young - 2700000 - 125000) * .13 + short * .208)
    assert a["worth"] == b["worth"]
    assert 0 < a["tax"] - b["tax"] < 9 * 16250


def test_instalments_and_leaving():
    s = L.instalments()
    f = lambda n: 25000 * sum((1 + i12) ** k for k in range(1, n + 1))
    assert near(s["new_worth"], f(12)) and near(s["old_worth"], f(26) - f(12)) and s["old_gain"] < 125000
    assert near(s["tax"], (f(12) - 300000) * .208)
    t = L.leave_now()
    assert t["load"] == [0, 0, 2150, 2040]
    assert near(t["long"], (160000 + 90000 - 125000) * .13) and near(t["short"], (12850 + 1960) * .208)
    assert near(t["all"], 4190 + 16250 + 3080.48) and near(t["wait"], 35000 * .13)
    assert 90000 + 15000 + 4000 < 125000                                     # the rest fits in the next year's limit


def test_act_by_day():
    import datetime
    assert "date(2027, 3, 19)" in Path(L.__file__).read_text() and datetime.date(2027, 3, 19).weekday() == 4


def test_other_sums():
    m = L.manager()
    assert near(m["fund"], 5000000 + 5000000 * (1.12 ** 5 - 1) * .87)
    assert near(m["busy"], 5000000 * (1 + .12 * .792) ** 5) and near(m["patient"], 5000000 * (1 + .12 * .87) ** 5)
    assert near(5000000 * (1 + m["need_busy"] * .792) ** 5, m["fund"], 5)
    d = L.deposit()
    assert near(d["fd"], 2000000 * (1 + (1.01625 ** 4 - 1) * .688) ** 3) and near(d["fund"], 2000000 + 415899.25 * .688)
    c = L.course()
    j, v = 1.11 ** (1 / 12) - 1, 0
    for _ in range(180):
        v = (v + c["monthly"]) * (1 + j)
    assert near(v, c["then"], 300)
    k = 1.11 ** (1 / 12) - 1
    later = 2500000 * 1.08 ** 15 * k / ((1 + k) ** 120 - 1) / (1 + k)
    assert later > 2 * c["monthly"]                                          # "begun five years later, more than twice"
    x = L.drawn()
    assert near(x["left"], 10700000 - 60000 * sum(1.07 ** (n / 12) for n in range(12)), 3) and near(x["gain"], 25778)
    assert 1 - 1 / 1.07 ** 10 > .48                                          # "about half of it can be gain"


def test_deposit_guide_and_calculator_agree():
    """one sum, two pages: interest added every quarter, taxed every year"""
    import calc_ref as C
    d, c = L.deposit(), C.fd_debt(2000000, 3, 6.5, 6.5, .312, .312)
    assert near(d["fd"], c[0]) and near(d["fund"], c[1])


def test_recovery_from_2008_is_told_both_ways():
    """the typical fund on the guide, the index on the calculator; each page gives both figures"""
    import kit
    import calc_ref as C
    fund = max(kit.deep_falls(L.F["falls"]["values"], .2), key=lambda f: f[3])
    index = max(kit.deep_falls(C.X, .2), key=lambda f: f[3])
    says = kit._span(fund[2] - fund[0]), kit._span(index[2] - index[0])
    assert says == ("2 years 10 months", "6 years 3 months") and 1 - C.X[189] / C.X[155] < .04      # October 2010 against December 2007
    for page in ("learn/when-the-market-falls", "calculators/how-much-could-it-fall"):
        f = ROOT / "site" / "dist" / page / "index.html"
        if f.exists():
            s = f.read_text(encoding="utf-8")
            assert says[0] in s and says[1] in s, page


def test_old_regime():
    """tax on a salary of 20 lakh, slab by slab, with cess"""
    o = L.old_regime()
    slabs = lambda x, S: sum(max(0, min(x, hi) - lo) * r for lo, hi, r in S) * 1.04
    N = ((400000, 800000, .05), (800000, 1200000, .10), (1200000, 1600000, .15), (1600000, 2000000, .20), (2000000, 2400000, .25), (2400000, 1e12, .30))
    O = ((250000, 500000, .05), (500000, 1000000, .20), (1000000, 1e12, .30))
    assert near(o["new20"], slabs(1925000, N), 10) and near(o["old20"], slabs(1800000, O), 10)
    assert near(o["near12"], 57500 * 1.04)                                   # 12,50,000 of salary, with 1,25,000 of gain counted
    for s in (1500000, 2000000, 2500000):
        need = o[str(s)]
        assert slabs(s - 50000 - need, O) <= slabs(s - 75000, N) + 10 < slabs(s - 50000 - need + 2000, O) + 20


# ---------------------------------------------------------------- the pages
BUILT = ROOT / "site/dist/learn"


@pytest.mark.parametrize("g", L.GUIDES, ids=lambda g: g[0])
def test_guide_page(g):
    f = BUILT / g[0] / "index.html"
    if not f.exists():
        pytest.skip("site not built")
    s = f.read_text(encoding="utf-8")
    m = re.sub(r'<svg.*?</svg>|<section class="kt-s kt-s-(src|nx)".*?</section>|<section class="rs who.*?</section>', "", s[s.index("<main"):s.index("</main")], flags=re.S)
    n = len(html.unescape(re.sub("<[^>]+>", " ", m)).split())
    assert 560 <= n <= 1200, n
    assert "Where we could be wrong" in m and '"@type": "Article"' in s.replace('"@type":"', '"@type": "')
    assert 115 <= len(g[6]) <= 158, len(g[6])
    shapes = re.findall(r'<section class="(kt-dark|kt-s kt-s-[\w-]+)', m)
    assert len(set(shapes)) >= 4, shapes
    assert not re.search(r"index funds?\b|direct plans?\b|cheaper", m, re.I)


def test_each_has_its_own_closing():
    paths = {f"/learn/{g[0]}/" for g in L.GUIDES}
    assert {c[0] for c in L.CLOSING} == paths
    assert len({c[1] for c in L.CLOSING}) == len({c[4] for c in L.CLOSING}) == len(paths)
