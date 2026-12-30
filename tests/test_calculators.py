"""The calculators: the maths (site/calc.js) against tests/calc_ref.py, the words and forms (site/sections/calculators.js) on
awkward input, and the pages as printed. Needs node, as the site's build does."""
import json
import random
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "site"), str(ROOT / "tests")]
import calc_ref as R  # noqa: E402

NOW = "2026-12-25"


def node(expr, data=()):
    js = ("const C=require('./site/calc.js');global.CALC=C;Object.assign(global,require('./site/tax_engine.js'));const CX=require('./site/sections/calculators.js');"
          "const {X,D}=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(" + expr + "))")
    r = subprocess.run(["node", "-e", js], input=json.dumps({'X': R.X, 'D': data}), capture_output=True, text=True, cwd=ROOT)
    assert not r.returncode, r.stderr
    return json.loads(r.stdout)


def views(runs, now=NOW):
    return node(f"D.map(([n,v])=>CX.V[n](v,{{X,now:{json.dumps(now)}}}))", runs)


def near(a, b, tol=.01):
    assert a == pytest.approx(b, abs=tol, rel=1e-9)


def text(h):
    return re.sub(r"<[^>]+>", " ", h)


# ---------------------------------------------------------------- the maths
def test_sip():
    cases = [(25000, 120, 10, 0), (25000, 180, 10, 10), (50000, 240, 8, 5), (0, 36, 13, 25), (500, 300, 2, 0), (1e7, 60, 13, 25)]
    for c, g in zip(cases, node(f"{json.dumps(cases)}.map(a=>{{const s=C.sip(...a);return [s.bal,s.put]}})")):
        near(g[0], R.sip(*c)[0]), near(g[1], R.sip(*c)[1])
    assert round(R.sip(25000, 120, 10)[0]) == 5036440
    for m, n, s in ((25000, 120, 0), (25000, 180, 10), (25000, 60, 0)):
        want = R.sip_hist(m, n, s)[0]
        got = node(f"C.sipPast(X,{m},{n},{s})")
        assert len(got) == len(want) and all(abs(a - b) < .01 for a, b in zip(got, want))


def test_goal_and_retirement():
    for c in ((2500000, 144, 7, 10, 0, 0), (2500000, 144, 7, 10, 500000, 10), (10000000, 60, 6, 7, 6000000, 0), (100000, 24, 0, 2, 500000, 0)):
        g = node(f"C.goal(...{json.dumps(c)})")
        for a, b in zip((g["fv"], g["hv"], g["need"], g["sip"]), R.goal(*c)):
            near(a, b)
    for c in ((100000, 15, 30, 6, 10, 8, 0, 5000000, 0), (150000, 20, 30, 6, 10, 8, 30000, 0, 10), (100000, 1, 10, 0, 0, 0, 0, 0, 0)):
        g = node(f"C.retire(...{json.dumps(c)})")
        for a, b in zip((g["w"], g["sum"], g["sip"]), R.retire(*c)):
            near(a, b)


def test_how_long_it_lasts():
    for c, lasted in (((3e7, 100000, 6, .5, 7, 2, 30), 379), ((3e7, 125000, 6, .5, 7, 2, 30), 195), ((3e7, 150000, 6, .5, 7, 2, 30), 82), ((1e7, 60000, 6, .3, 7, 2, 25), 5)):
        got, want = node(f"C.lastPast(X,...{json.dumps(c)})"), R.last_hist(*c)
        assert [g["dead"] for g in got] == [w[0] for w in want] and all(abs(g["left"] - w[1]) < 1 for g, w in zip(got, want))
        assert len(got) == 382 and sum(g["dead"] is None for g in got) == lasted
    # the path drawn ends where the count says it does
    p = node("[155,0].map(t=>[C.lastPath(X,3e7,125000,6,.5,7,2,30,t),C.lastPast(X,3e7,125000,6,.5,7,2,30)[t]])")
    for path, end in p:
        assert (path[-1] == 0) == (end["dead"] is not None) and len(path) == 31
        near(path[-1], end["left"] / 1.06 ** 30, 1)


def test_monthly_income_leads_with_the_wider_count():
    """the 23 starts with thirty real years behind them share almost the same years: 20 of 23 flatters the plan, so every start comes first"""
    v = {**opening()["income"], "c": 30000000, "w": 125000}
    a, all_, none = views([("income", v), ("income", {**v, "w": 25000, "e": "100"}), ("income", {**v, "y": 40})])
    every = R.last_hist(3e7, 125000, 6, .5, 7, 2, 30)
    own = every[:len(R.X) - 1 - 360 + 1]
    assert len(own) == 23 and sum(w[0] is None for w in own) == 20 and len(every) == 382 and sum(w[0] is None for w in every) == 195
    s = text(a["sent"])
    assert "half in shares" in s and "195 of 382" in s and "about half" in s and "At worst it ran out after" in s and "20 of 23" not in s and a["short"] == "Lasted in 195 of 382, half in shares"
    assert "assumption" in a["draw"] and a["led"].index("Every start") < a["led"].index("Real years only") and "flatters" in a["past"]
    assert "all in shares" in all_["short"] and "No start since 1995 has" in none["past"] and "Real years" not in none["led"]


def test_retirement_when_savings_are_enough():
    v = opening()["retire"]
    for h, grown in ((50000000, "₹20,88,62,408"), (20000000, "₹8,35,44,963")):
        g = views([("retire", {**v, "h": h})])[0]
        assert grown in g["led"] and "Left over" in g["led"] and "gets there" in g["sent"], h


def test_retirement_already_begun():
    s = text(views([("retire", {**opening()["retire"], "a": 60, "m": 60000})])[0]["sent"])
    assert re.sub(r"\s+", " ", s).strip().startswith("To draw ₹60,000 a month until 90, rising with prices")


def test_goal_opens_at_a_return_that_fits_the_date():
    v = {k: x for k, x in opening()["goal"].items() if k != "r"}
    near_, five, far, own = views([("goal", {**v, "gy": 2029, "gm": 10}), ("goal", {**v, "gy": 2030, "gm": 11}), ("goal", {**v, "gy": 2038}), ("goal", {**v, "gy": 2029, "gm": 10, "r": 10})])
    assert "return is 6%" in text(near_["note"]) and "because" in near_["note"] and "return is 7%" in text(five["note"]) and not far["note"]
    assert "Try 6%" in text(own["note"])
    assert node("[1,12,35,36,59,60,144].map(CX.goalRate)") == [6, 6, 6, 7, 7, 7, 10] and node("[84,85].map(CX.goalRate)") == [7, 10]
    low = views([("goal", {**v, "gy": 2038, "r": 3})])[0]
    assert "Return 1% a year lower" in low["more"]          # it never drops under 2%, so it says by how much it did


def test_a_home_asks_for_your_share():
    v = {k: x for k, x in opening()["goal"].items() if k not in "r"}
    home, whole, course = views([("goal", {**v, "k": "ho-6", "p": 10000000, "i": 6, "gy": 2033}), ("goal", {**v, "k": "ho-6", "p": 10000000, "i": 6, "gy": 2033, "dp": 100}), ("goal", {**v, "gy": 2033})])
    assert "Your 25% will be about" in text(home["sent"]).replace("  ", " ") and "₹25,00,000" in home["led"] and "It will cost" in whole["sent"] and "Your share" not in course["led"]
    assert "about 7%" in home["out"]["why"] and "seven years" in home["note"]
    for y in range(2028, 2060):                             # the last date on the drawing always has its name
        assert f">Dec {y}<" in views([("goal", {**v, "gy": y})])[0]["draw"], y


def test_rent_says_what_it_needs():
    o = opening()["tax"]
    a, b, c = views([("tax", {**o, "rent": 360000}), ("tax", {**o, "rent": 360000, "basic": 1000000}), ("tax", {**o, "rent": 360000, "basic": 1000000, "hraRecd": 400000})])
    assert "Add basic pay and HRA to count your rent" in a["out"]["rentneed"] and "(HRA) you receive" in b["out"]["rentneed"] and c["out"]["rentneed"] == ""
    assert "On a salary of" in text(views([("tax", o)])[0]["sent"])


def test_property_left_by_family():
    """cost and years follow the earlier owner; inflation is counted from the year it came, and the courts' way is told beside it"""
    v = {**opening()["property"], "p": 8000000, "b": 2000000, "y": "2005", "inc": 2000000}
    own, fam, late = views([("property", v), ("property", {**v, "got": "fam", "yc": "2019"}), ("property", {**v, "got": "fam", "yc": "2025"})])
    way = lambda y, ix: R.prop(8000000, 2000000, y, 0, 2000000, 0, 0, ix, True, 0, 2026)
    n = lambda g: int(re.sub(r"\D", "", g["short"]))
    assert abs(n(own) - way(2005, True)) <= 1 and abs(n(fam) - way(2019, True)) <= 1 and abs(n(late) - way(2025, False)) <= 1
    assert "earlier owner paid" in fam["out"]["lb"] and "What the earlier owner paid" in fam["led"] and "Courts" in fam["tips"] and own["short"].replace("Tax ", "") in fam["tips"] and "Courts" not in own["tips"]


def test_prepaying_one_sum_is_set_against_one_sum():
    v = {**opening()["prepay"], "m": 0, "o": 1000000}
    g = views([("prepay", v)])[0]
    L = node("C.prepayLevel({P:5e6,rate:8,years:15,extra:0,once:1e6,r:10})")
    H = [R.X[t + 180] / R.X[t] for t in range(len(R.X) - 180)]
    assert f"Of the {len(H)} stretches of 15 years" in g["past"] and f"since 1995, {sum(h > (1 + L / 100) ** 15 for h in H)} earned" in g["past"]
    assert "today" in text(views([("prepay", {**v, "o": 5000000})])[0]["sent"])


def test_prepaying_too_little_to_matter():
    """never "1 year in place of 1 year" """
    for y in (1, 3, 15):
        t = text(views([("prepay", {**opening()["prepay"], "y": y, "m": 100})])[0]["sent"])
        assert not re.search(r"in\s+(\d+ years?)\s+in place of\s+\1 ", t), t
    assert "last month" in text(views([("prepay", {**opening()["prepay"], "y": 1, "m": 100})])[0]["sent"])


def test_small_things_said_plainly():
    o = opening()
    b, w, t, s = views([("bond", {**o["bond"], "c": 0}), ("wait", {**o["wait"], "m": 18}), ("tax", {**o["tax"], "employerNPS": 200000}), ("sip", o["sip"])])
    assert "in 1 payment<" in b["led"] and "twelve months" in w["sent"] and "basic pay too" in t["tips"] and "highest start" in s["draw"]
    from sections import calculators as P
    src = Path(P.__file__).read_text(encoding="utf-8") + json.dumps([b, w, t, s])
    assert not re.search(r"\b[Bb]est\b", src)


def test_deposit_or_fund():
    for c in ((1e6, 5, 6.75, 7, .312, .312), (1e6, 5, 6.75, 6.75, .312, 0), (5e6, 3, 7.25, 7, .312, .208), (5e6, 10, 6.75, 7, .39, .312)):
        g = node(f"C.fd(...{json.dumps(c)})")
        for a, b in zip((g["fd"], g["fund"], g["fdPa"], g["fundPa"], g["level"]), R.fd_debt(*c)):
            near(a, b)


def test_bond():
    D = date
    for c in ((100, 9, 1, D(2026, 12, 28), D(2029, 12, 28), .312), (98.5, 9.5, 12, D(2027, 1, 15), D(2029, 6, 30), .312), (108, 10, 1, D(2027, 1, 15), D(2028, 10, 15), .312), (95, 7, 2, D(2027, 1, 15), D(2031, 1, 15), .312), (90, 0, 1, D(2027, 1, 15), D(2027, 8, 31), .208)):
        g = node("C.bond(%s,%s,%s,'%s','%s',%s)" % c)
        for a, b in zip((g["acc"], g["cost"], g["run"], g["gross"], g["net"]), R.bond(*c)):
            near(a, b, .001)


def test_redeem_or_wait():
    for V, G, load, m in ((1e6, 2e5, 1, 3), (5e6, 1.5e6, 1, 2), (1e6, -5e4, 1, 3), (1e6, 9e5, 0, 11)):
        g, w = node(f"C.wait({V},{G},{load},{m},125000,.208,.13,X)"), R.wait(V, G, load, m, 125000, months=m)
        for a, b in zip((g["now"], g["later"], g["saved"], g["room"] * 100, g["hit"], g["of"]), w):
            near(a, b)


def test_loan():
    """against a month-by-month run written here; the level return is where the two paths meet"""
    for P, rate, years, extra, once in ((5e6, 8, 15, 20000, 0), (5e6, 8, 15, 0, 1e6), (8e6, 8.5, 20, 25000, 0), (3e5, 9, 2, 0, 5e5)):
        g = node(f"(o=>({{...C.prepay(o),level:C.prepayLevel(o)}}))({{P:{P},rate:{rate},years:{years},extra:{extra},once:{once},r:10}})")
        i, n = rate / 1200, years * 12
        emi = P * i * (1 + i) ** n / ((1 + i) ** n - 1)
        near(g["emi"], emi)
        bal, k, paid = max(0, P - once), 0, 0.0
        while bal > .01:
            paid += bal * i
            bal = max(0, bal * (1 + i) - emi - extra)
            k += 1
        assert g["A"]["closed"] == k
        near(g["A"]["interest"], paid, 1), near(g["B"]["interest"], emi * n - P, 1)
        if P == 5e6:
            assert round(g["level"], 2) == (9.00 if extra else 8.94)


def test_set_off():
    """the page tries every order the law allows; it is never worse than the reference's fixed one, and never below a full search on a grid"""
    rnd = random.Random(7)
    cases = [dict(lteq=300000), dict(st20=200000, lteq=400000, stl=250000), dict(lteq=500000, ltoth=1000000, ltl=300000), dict(sslab=300000), dict(st20=100000, ltl=50000)]
    cases += [{k: rnd.randrange(0, 9) * 75000 for k in ("st20", "sslab", "lteq", "ltoth", "stl", "ltl")} for _ in range(60)]
    L = []
    for c in cases:
        row = [dict(kind="s20", gain=c.get("st20", 0)), dict(kind="slab", gain=c.get("sslab", 0)), dict(kind="lteq", gain=c.get("lteq", 0), long=True), dict(kind="ltoth", gain=c.get("ltoth", 0), long=True)]
        L.append([row, 3000000, "new", c.get("stl", 0), c.get("ltl", 0)])
    for c, g in zip(cases, node(f"{json.dumps(L)}.map(a=>CX.gainsTax(...a))")):
        want = R.cg(**c)
        assert g["tax"] <= want[0] + 10, c                 # the engine rounds to ₹10
        assert abs(g["n"]["stl"] + g["n"]["ltl"] - want[1] - want[2]) < 1, c
        if len(c) < 4:
            assert abs(g["tax"] - want[0]) <= 10, c


def test_holding_periods():
    lot = lambda *a: node("CX.lot(...%s)" % json.dumps(a))
    a = lot("eq", "2025-12-10", "2026-12-10", 100, 200, 0)
    assert not a["long"] and a["from"] == "2026-12-11"      # exactly twelve months is still short term
    assert lot("eq", "2025-12-10", "2026-12-11", 100, 200, 0)["long"]
    assert lot("debt", "2023-04-01", "2026-12-11", 100, 200, 0)["never"] and lot("debt", "2023-03-31", "2026-12-11", 100, 200, 0)["long"]
    assert lot("eq", "2015-01-01", "2026-12-11", 100, 500, 300)["gain"] == 200 and lot("eq", "2015-01-01", "2026-12-11", 100, 250, 300)["gain"] == 0
    assert lot("eq", "2015-01-01", "2026-12-11", 400, 250, 300)["gain"] == -150
    assert "err" in lot("eq", "", "2026-12-11", 1, 2, 0) and "err" in lot("eq", "2026-12-12", "2026-12-11", 1, 2, 0) and lot("eq", "2020-01-01", "2027-04-01", 1, 2, 0)["out"]


PROP = [  # what is typed over price, paid, year, and the tax (worked outside this repository, 26 December 2026)
    (dict(p=25000000, b=8000000, y="2012", x=250000, inc=2000000), 2277288),
    (dict(p=6000000, b=5000000, y="2020", inc=0, res="0"), 130000),                     # an NRI has no rebate and no unused exemption
    (dict(p=6000000, b=5000000, y="2020", inc=0), 0),
    (dict(p=25000000, b=8000000, y="2012", x=250000, inc=2000000, bd=5000000), 1081288),  # surcharge follows the whole gain, s.197(3)
    (dict(p=14000000, b=4000000, y="2012", inc=1500000), 1511380),
    (dict(p=10000000, b=3000000, y="2012", inc=0), 878592),
    (dict(p=10000000, b=6000000, y="2012", inc=1100000), 57200),                        # nothing on the gain, but the rebate goes
    (dict(p=10500000, b=10000000, y="2024", inc=2000000), 0),                           # April to 22 July 2024 keeps the older way
    (dict(p=10500000, b=10000000, y="2024b", inc=2000000), 65000),
    (dict(p=20000000, b=4000000, y="2005", im=2000000, iy="2015", inc=2000000), None),   # improvements are indexed from their own year
    (dict(p=20000000, b=4000000, y="2005", im=2000000, iy="2015", inc=2000000, hm=3000000), None),
]


def test_gains_residence_and_missing_amounts():
    v = {**opening()["gains"], "inc": 0}
    here, nri, blank = views([("gains", v), ("gains", {**v, "res": "0"}), ("gains", {**v, "g1": 0})])
    assert here["short"] == "Tax ₹0" and nri["short"] == "Tax ₹29,250"
    assert "Put in what you received" in blank["out"]["l1"] and "Loss" not in blank["out"]["l1"] and "₹6,00,000" not in blank["led"]


def test_an_unused_exemption_has_its_row():
    """a gain with ₹0 of tax says why, and the rows add up to the tax"""
    one = {**opening()["gains"], "n": 1, "inc": 0}
    a, slab, b = views([("gains", {**one, "a1": "gold", "p1": "2022-01-10", "g1": 900000}), ("gains", {**one, "a1": "debt", "p1": "2025-01-10", "g1": 1400000}), ("gains", {**one, "a1": "gold", "p1": "2022-01-10", "g1": 1400000})])
    assert a["short"] == "Tax ₹0" and "not used by other income" in a["led"] and "−₹3,00,000" in a["led"] and "exemption unused" in text(a["sent"])
    assert slab["short"] == "Tax ₹0" and "−₹4,00,000" in slab["led"] and "rebate" in slab["led"]
    assert "₹4,00,000 at 12.5%" in b["led"] and "₹50,000" in b["led"] and b["short"] == "Tax ₹52,000"
    assert "not used by other income" not in views([("gains", opening()["gains"])])[0]["led"]
    home = views([("property", {**opening()["property"], "p": 6000000, "b": 5700000, "y": "2024b", "inc": 0})])[0]
    assert home["short"] == "Tax ₹0" and "not used by other income" in home["led"]


def test_property():
    base = dict(k="home", x=0, im=0, iy="2015", bd=0, hm=0, res="1")
    got = views([("property", {**base, **c}) for c, _ in PROP])
    for (c, want), g in zip(PROP, got):
        r = R.prop(c["p"], c["b"], int(c["y"][:4]), c.get("x", 0), c["inc"], c.get("bd", 0), c.get("hm", 0), c["y"] != "2024b", c.get("res") != "0", c.get("im", 0), int(c.get("iy", 2026)))
        shown = int(re.sub(r"\D", "", re.search(r"Tax ₹([\d,]+)", g["short"]).group(1)))
        assert abs(shown - r) <= 1 and (want is None or abs(shown - want) <= 1), (c, shown, r, want)
    assert "₹38,48,173" in got[9]["led"] and "rebate on your other income goes" in text(got[6]["tips"])
    assert "Only ₹50 lakh" in views([("property", {**base, **PROP[0][0], "bd": 9000000})])[0]["tips"]


# ---------------------------------------------------------------- what people type
def test_typed_amounts():
    want = {"25 lakh": 2500000, "25,00,000": 2500000, "₹ 2.5 cr": 25000000, "40k": 40000, "Rs. 12,50,000/-": 1250000, "": 0, "0": 0, ".5 lac": 50000, "-5000": -5000, "1.2 crores": 12000000, "abc": None, "12..5": None, "5 lakh 3": None,
            "Rs. 3,00,00,000": 30000000, "Rs 40,000": 40000, "INR 5 lakh": 500000, "2 crore 50 lakh": 25000000, "1 crore and 20 lakhs": 12000000, "10 lak": 1000000, "₹ 1,25,000 only": 125000, "50 lakh 2 crore": None, "8.5 %": 8.5, "12 years": 12, "25 lakhs.": 2500000, "10 apples": None, "5 lakh?": None}
    kit = (ROOT / "site" / "kit.js").read_text(encoding="utf-8")
    parse = kit[kit.index("function parse(t)"):kit.index("/* says beside a box")]
    want[""] = None                                         # the pages read an empty box as nothing
    assert node(f"(()=>{{{parse};return {json.dumps(list(want))}.map(parse)}})()") == list(want.values())
    assert "function parse" not in (ROOT / "site" / "sections" / "calculators.js").read_text(encoding="utf-8")   # one reader, not two


def opening():
    from sections import calculators as P
    P.EX["goal"].update(gy=2038, gm=11)
    return {n: {**({f"{k}{i}": "" for i in range(1, 9) for k in "apdcgf"} if n == "gains" else {}), **v} for n, v in P.EX.items()}


def test_awkward_input_never_breaks_a_page():
    """zero, blank, negative, huge, and pairs of them, in every box of every page: a plain sentence, no broken figure"""
    runs = []
    for n, v in opening().items():
        keys = [k for k in v if not isinstance(v[k], str) or v[k] == ""]
        if n in ("tax", "advance"):
            keys += ["rent", "basic", "ltcg112A", "stcg111A", "vda", "letInterest", "c80", "axP0", "axP3", "axG4", "business"]
        years = {"y", "n", "gy", "gm", "m"} if n in ("sip", "goal", "income", "fd", "prepay", "wait", "gains") else set()
        for k in keys:
            if k in years and k != "m" or (n == "wait" and k == "m") or (n == "retire" and k in "atu"):
                continue
            small = k in ("i", "r", "s", "q", "k", "l", "f", "d", "e") or n == "bond"
            for x in ((0, 13) if small else (0, "", -500000, 1e12)):
                runs.append((n, {**v, k: x}))
        runs.append((n, {**v, **{k: 0 for k in keys if k not in years and not (n == "retire" and k in "atu") and k != "p" or n in ("property",)}}))
    runs += [("retire", {**opening()["retire"], "a": 70}), ("retire", {**opening()["retire"], "a": 60}), ("retire", {**opening()["retire"], "u": 60}), ("goal", {**opening()["goal"], "gy": 2026, "gm": 3}), ("goal", {**opening()["goal"], "gy": 2027, "gm": 3}),
             ("goal", {**opening()["goal"], "h": 99999999}), ("bond", {**opening()["bond"], "mt": "2026-01-01"}), ("bond", {**opening()["bond"], "pd": ""}), ("sip", {"m": 25000, "y": 25, "r": 2, "s": 0, "i": 0, "d": 10}), ("sip", {"m": 25000, "y": 3})]
    for (n, v), r in zip(runs, views(runs)):
        s = json.dumps(r, ensure_ascii=False)
        assert not re.search(r"NaN|undefined|Infinity|null|\[object", s), (n, v, s[:400])
        assert text(r["sent"]).strip() and r["short"] and r["ask"].startswith("Hello Aeterna"), (n, v)


def test_advance_tax_page():
    v = opening()["advance"]
    a = views([("advance", v)])[0]
    assert "₹1,27,200" in a["sent"] and "15 March 2027" in a["sent"] and a["out"]["due1"] == "₹57,240"
    assert "up to date" in views([("advance", {**v, "axP0": 19080, "axP1": 38160, "axP2": 38160, "axP3": 31800})])[0]["sent"]
    assert "does not pay advance tax" in views([("advance", {**v, "age": "60-79"})])[0]["sent"]
    assert "have passed" in views([("advance", v)], "2027-03-20")[0]["sent"] and "15 June 2026" in views([("advance", v)], "2026-05-02")[0]["sent"]


def test_advance_tax_more_deducted_than_owed():
    """the figure typed is shown as typed, and the difference comes back"""
    v = {**opening()["advance"], "interestFD": 100000}
    owed = 31200
    a, paid, biz = views([("advance", {**v, "axTDS": owed + 40800}), ("advance", {**v, "axTDS": 0, "axP2": owed + 5000}), ("advance", {**v, "axTDS": owed + 40800, "business": 1})])
    assert "₹40,800" in a["sent"] and "claim back" in a["sent"] and "31 July 2027" in a["sent"] and "₹72,000" in a["led"] and a["short"] == "₹40,800 to claim back"
    assert "₹5,000" in paid["sent"] and "₹36,200" in paid["led"] and "31 August 2027" in biz["sent"]


def test_income_tax_page():
    v = {**opening()["tax"], "salary": 2500000}
    new, gain = views([("tax", v), ("tax", {**v, "salary": 1100000, "ltcg112A": 300000})])
    assert "₹3,19,800" in new["sent"] and "₹2,49,600" in new["sent"] and "₹8,00,000" in new["tips"]
    assert "₹66,950" in gain["led"] and "rebate is lost" in gain["tips"]


# ---------------------------------------------------------------- the pages as printed
def test_folds_say_what_they_are_set_at():
    o = opening()
    f = node("D.map(([n,v])=>CX.FOLD[n](v))", [(n, o[n]) for n in ("retire", "property", "income", "wait")])
    assert "10% until you stop, 8% after" in f[0] and "Costs ₹0" in f[1] and "₹20 lakh" in f[1] and "2% a year worse" in f[2] and "₹1,25,000" in f[3]
    if (DIST / "calculators/retirement/index.html").exists():
        for p in ("retirement", "property-sale", "monthly-income", "sip", "fd-or-debt-fund", "prepay-or-invest", "redeem-or-wait", "bond-yield", "goal"):
            assert re.search(r'<summary><span>[^<]+<small data-slot="fold">[^<]{12,}</small>', (DIST / "calculators" / p / "index.html").read_text(encoding="utf-8")), p


def test_sliders_that_begin_at_zero_can_be_used():
    import kit as K
    at = lambda v, hi=1000000000: int(re.search(r'max="1000" value="(\d+)"', K.field("h", "Saved", v, 0, hi))[1])
    assert at(0) == 0 and at(1000000000) == 1000 and 300 < at(100000) < 400 and 550 < at(2500000) < 620   # ₹1 lakh is not crushed at the left end


PAGES = {"tax": "income-tax/calculator", "advance": "income-tax/advance-tax-calculator", "sip": "calculators/sip", "goal": "calculators/goal", "income": "calculators/monthly-income", "gains": "calculators/capital-gains-tax", "retire": "calculators/retirement",
         "property": "calculators/property-sale", "falls": "calculators/how-much-could-it-fall", "fd": "calculators/fd-or-debt-fund", "prepay": "calculators/prepay-or-invest", "bond": "calculators/bond-yield", "wait": "calculators/redeem-or-wait"}
DIST = ROOT / "site" / "dist"


@pytest.mark.skipif(not (DIST / "calculators/monthly-income/index.html").exists(), reason="the site has not been built")
def test_pages():
    assert "/calculators/swp/ /calculators/monthly-income/ 301" in re.sub(r" +", " ", (DIST / "_redirects").read_text())
    for name, path in PAGES.items():
        h = (DIST / path / "index.html").read_text(encoding="utf-8")
        assert f'data-calc="{name}"' in h and re.search(r'class="kt-sent">[^<]*<', h), path
        for lo, hi in re.findall(r'data-kind="pct" data-lo="([\d.]+)" data-hi="([\d.]+)".{0,60}Return', h):
            assert float(hi) <= 13, path                   # AMFI's ceiling for an assumed return
        ids = re.findall(r'<(?:input|select)[^>]* id="([^"]+)"', h)
        assert len(ids) == len(set(ids)), path
        for i in re.findall(r'data-slot="([^"]+)"></', h):
            assert re.fullmatch(r"l[4-8]|s\d|note|tips|draw|more|past|rentneed", i), (path, i)
    from sections import calculators as P
    for p, own in (("tax", {"salary"}), ("advance", {"salary", "axTDS", "interestFD"})):
        h = (DIST / PAGES[p] / "index.html").read_text(encoding="utf-8")
        filled = {i for i, v in re.findall(r'<input id="([^"]+)" data-x="money"[^>]* value="([^"]*)"', h) if v != "0"}
        assert filled == own, p                            # nothing is deducted that nobody entered
        assert all(f'id="{f[0]}"' in h for g in P.GROUPS for f in g[2])


HUB = """
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage(),bad=[];p.on('pageerror',e=>bad.push(''+e));
await p.goto(process.argv[2]+'/calculators/');const s=()=>p.textContent('.kt-sent');await p.click('#m');await p.keyboard.type('40000');await p.waitForTimeout(200);
console.log(JSON.stringify({bad,said:await s(),box:await p.inputValue('#m')}));await b.close()})().catch(e=>{console.error(e);process.exit(1)})
"""


@pytest.mark.skipif(not (DIST / "calculators/index.html").exists(), reason="the site has not been built")
def test_the_short_calculator_on_the_hub_answers(tmp_path):
    """It has no fold and no box for prices; the words on the fold once stopped the whole script here."""
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    if not (Path(root) / "playwright").exists():
        pytest.skip("playwright for node is not here")
    import functools
    import http.server
    import os
    import threading

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DIST)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        (tmp_path / "t.js").write_text(HUB)
        r = subprocess.run(["node", str(tmp_path / "t.js"), f"http://127.0.0.1:{srv.server_port}"], capture_output=True, text=True,
                           env={**os.environ, "NODE_PATH": root}, timeout=120)
    finally:
        srv.shutdown()
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["bad"] == [] and d["box"] == "40000" and "₹40,000 a month" in d["said"], d   # a click takes the sample number whole
