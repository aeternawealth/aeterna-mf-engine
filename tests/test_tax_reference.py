"""A second income tax calculation for tax year 2026-27, written from the Act and not from site/tax_engine.js, and compared
with it over thousands of made-up cases. If the two differ, one of them has misread the law: find out which.

Sources: Income-tax Act, 2025 (sections named below) and the Finance Act, 2026 (section 3 and First Schedule, Part III).
Readings the Act leaves open, taken the same way in both:
- the unused basic exemption is measured against slab-rate income and used once across all gains (s.196(2), 197(2), 198(3)
  each describe it for one kind of gain only), in the order 196, 198, 197;
- "tax on Rs 50 lakh / 1 crore / 2 crore / 5 crore" for marginal relief leaves out the highest-taxed income first;
- the part of slab tax that belongs to a resident's dividends is taken at the average rate;
- in the old regime, crypto and winnings carry the same surcharge rate as salary (Paragraph F);
- the rebate above Rs 12 lakh compares all the tax, tax on equity gains included, with the income above Rs 12 lakh
  (s.156(2)(b): "the income-tax payable on such total income"); s.198(7) only bars taking the rebate from the tax on
  those gains, which s.156(3) already ensures;
- "total income" in the Rs 12 lakh test includes gains taxed at special rates (s.198(7): "where the total income ...
  includes any long-term capital gains"). The department's ITR-2 utility for 2025-26 (V1.5) leaves them out, a lower tax;
- after the unused basic exemption, the first Rs 1.25 lakh of equity gains is still free: s.198(3)(b) taxes the balance
  "at the rate as referred to in sub-section (2)", which is 12.5% on gains "exceeding Rs 125000". The same utility agrees;
- a house-property loss beyond slab income comes off gains in the order 196, 197, 198.
Income and tax are not rounded to Rs 10.
"""
import json
import random
import shutil
import subprocess
from fractions import Fraction as F
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
L, CR = 100_000, 10_000_000


def slab_tax(x, regime, age):
    """s.202(1); First Schedule, Part III, Paragraph A (I), (II), (III), in the fixed-sum form the Schedule uses."""
    x = F(x)
    if regime == "new":
        rows = [(24 * L, 300_000, 30), (20 * L, 200_000, 25), (16 * L, 120_000, 20), (12 * L, 60_000, 15), (8 * L, 20_000, 10), (4 * L, 0, 5)]
    else:
        rows = {"<60": [(10 * L, 112_500, 30), (5 * L, 12_500, 20), (250_000, 0, 5)],
                "60-79": [(10 * L, 110_000, 30), (5 * L, 10_000, 20), (3 * L, 0, 5)],
                "80+": [(10 * L, 100_000, 30), (5 * L, 0, 20)]}[age]
    for floor, fixed, pct in rows:
        if x > floor:
            return fixed + (x - floor) * pct / 100
    return F(0)


def total_income(c, regime):
    """Income by the way it is taxed: slab, dividends inside slab, s.196, s.197, s.198, s.194 (30%), s.207 (NRI dividends)."""
    g = lambda k: F(c.get(k, 0))
    new, resident = regime == "new", c.get("resident", True)
    senior = resident and c.get("age", "<60") != "<60"                                           # s.2(100)
    pay = g("salary")
    salary = pay - min(pay, 75_000 if new else 50_000)                                           # s.19(1), Sl. 2
    if not new:
        base, hra, rent = g("basic"), g("hraRecd"), g("rent")                                    # Sch. III, Sl. 11; rule 279
        relief = max(F(0), min(hra, rent - base / 10, base * (50 if c.get("metro") else 40) / 100)) if rent and hra else F(0)
        salary = max(F(0), salary - min(relief, pay) - min(g("profTax"), 2500))
    house = max(F(0), g("letRent") - g("municipal")) * 70 / 100 - g("letInterest")               # s.21, 22
    if not new:
        house -= min(g("selfInterest"), 2 * L)                                                   # s.22(2); barred by s.202(2)(a)(v)
    if house < 0:
        house = F(0) if new else max(house, F(-2 * L))                                           # s.202(2)(b)(ii); s.109(1)(b)
    div = g("dividends")
    pool = salary + house + g("business") + g("interestSav") + g("interestFD") + g("otherIncome") + g("stcgSlab") + (div if resident else 0)
    s196, s197, s198 = g("stcg111A"), g("ltcgOther"), g("ltcg112A")
    if pool < 0:                                                                                 # s.109(1): loss against gains
        loss, pool = -pool, F(0)
        k = min(loss, s196); s196 -= k; loss -= k
        k = min(loss, s197); s197 -= k; loss -= k
        s198 -= min(loss, s198)
    wage = g("basic") or pay
    chapter8 = min(g("employerNPS"), wage * (14 if new else 10) / 100)                           # s.124(1), (2)
    if not new:
        chapter8 += min(g("c80"), 150_000) + min(g("nps1b"), 50_000)                             # s.123, 124(3)
        chapter8 += min(g("d80self"), 50_000 if senior else 25_000)                              # s.126
        chapter8 += min(g("d80parents"), 50_000 if c.get("parentsSenior") else 25_000)
        chapter8 += g("e80") + g("g80") + g("otherDed") + (g("u80") if resident else 0)          # s.129, 133, 127/154
        chapter8 += min(g("interestSav") + g("interestFD"), 50_000) if senior else min(g("interestSav"), 10_000)   # s.153
    slab = max(F(0), pool - chapter8)                                                            # s.122(2), 196(4), 197(5), 198(6)
    return dict(slab=slab, div=min(div, slab) if resident else F(0), s196=s196, s197=s197, s198=s198,
                s194=g("vda") + g("lottery"), s207=F(0) if resident else div)


def income_tax(i, regime, age, resident, index=None):
    """Tax before surcharge, split into what carries at most 15% surcharge and the rest."""
    tot = sum(i.values()) - i["div"]
    st = slab_tax(i["slab"], regime, age if resident else "<60")
    free = {"new": 4 * L, "old": {"<60": 250_000, "60-79": 3 * L, "80+": 5 * L}[age if resident else "<60"]}[regime]
    spare = max(F(0), free - i["slab"]) if resident else F(0)
    a = max(F(0), i["s196"] - spare); spare = max(F(0), spare - i["s196"])                       # s.196(2)
    b0 = max(F(0), i["s198"] - 125_000)
    b = max(F(0), b0 - spare); spare = max(F(0), spare - b0)                                     # s.198(2), (3)
    spare_197 = spare
    d = max(F(0), i["s197"] - spare)                                                             # s.197(2)
    d20 = max(F(0), i["s197"] - index - spare_197) / 5 if index is not None and resident else None   # s.197(3): 20% of the gain with indexed costs
    ta, tb, td, tv, tn = a / 5, b / 8, d / 8, i["s194"] * 3 / 10, i["s207"] / 5
    td = td if d20 is None else min(td, d20)                                                     # the excess is ignored; total income is not touched
    allowed = F(0)                                                                               # s.156, 198(7)
    if resident:
        reducible = st + ta + td + tv + tn
        if regime == "old":
            allowed = min(reducible, F(12_500)) if tot <= 5 * L else F(0)
        elif tot <= 12 * L:
            allowed = min(st, F(60_000))
        else:
            allowed = min(st, max(F(0), reducible + tb - (tot - 12 * L)))
    share = i["div"] / i["slab"] if i["slab"] else F(0)
    soft = ta + tb + td + tn + st * share
    return tot, st + ta + tb + td + tv + tn - allowed, soft


def with_surcharge(i, regime, age, resident, index=None):
    tot, tax, soft = income_tax(i, regime, age, resident, index)
    other = tot - i["div"] - i["s207"] - i["s196"] - i["s197"] - i["s198"]
    if other > 5 * CR and regime == "old":
        pct = 37
    elif other > 2 * CR:
        pct = 25
    elif tot > CR:
        pct = 15
    elif tot > 50 * L:
        pct = 10
    else:
        pct = 0
    return tot, tax + max(F(0), tax - soft) * pct / 100 + soft * min(pct, 15) / 100, tax


def trim(i, to):
    """The same person with total income of exactly `to`."""
    i = dict(i)
    over = sum(i.values()) - i["div"] - to
    for k in ("slab", "s194", "s196", "s207", "s197", "s198"):
        k_cut = min(over, i[k]); i[k] -= k_cut; over -= k_cut
    i["div"] = min(i["div"], i["slab"])
    return i


def payable(c, regime):
    age, resident = c.get("age", "<60"), c.get("resident", True)
    i = total_income(c, regime)
    index = F(c.get("ltcgOther", 0) - c["ltcgIndexed"]) if "ltcgIndexed" in c else None         # how much indexing adds to the costs
    tot, full, tax = with_surcharge(i, regime, age, resident, index)
    steps = [s for s in ((50 * L, CR, 2 * CR, 5 * CR) if regime == "old" else (50 * L, CR, 2 * CR)) if tot > s]
    if steps:                                                                                    # Paragraph F, Table 2; s.3(13)
        ceiling = with_surcharge(trim(i, steps[-1]), regime, age, resident, index)[1] + tot - steps[-1]
        full = max(tax, min(full, ceiling))
    return full * 104 / 100                                                                      # s.3(16): cess


def cases(n, seed):
    R = random.Random(seed)
    money = lambda hi: R.randrange(0, int(hi) // 100 + 1) * 100
    size = [6 * L, 15 * L, 60 * L, 130 * L, 260 * L, 700 * L]
    edges = [5 * L, 12 * L, 50 * L, CR, 2 * CR, 5 * CR]
    out = []
    for _ in range(n):
        s, c = R.choice(size), dict(age=R.choice(["<60", "<60", "60-79", "80+"]), resident=R.random() < .75, metro=R.random() < .5, parentsSenior=R.random() < .5)
        for k, p in dict(salary=.6, business=.2, interestSav=.3, interestFD=.4, dividends=.35, otherIncome=.1, stcgSlab=.2, stcg111A=.35,
                         ltcg112A=.4, ltcgOther=.35, vda=.12, lottery=.08).items():
            if R.random() < p:
                c[k] = money(s * R.choice([.02, .2, 1]))
        if c.get("ltcgOther") and R.random() < .4:             # land or a building, with its costs indexed
            c["ltcgIndexed"] = c["ltcgOther"] * R.randrange(0, 11) // 10
        if c.get("salary"):
            c["basic"] = c["salary"] * 4 // 10
            for k, hi, p in (("hraRecd", c["basic"] / 2, .4), ("rent", c["basic"], .4), ("employerNPS", c["basic"] / 5, .3), ("profTax", 3000, .4)):
                if R.random() < p:
                    c[k] = money(hi)
        for k, hi, p in (("letRent", 12 * L, .2), ("municipal", L, .1), ("letInterest", 12 * L, .2), ("selfInterest", 4 * L, .3), ("c80", 2 * L, .5), ("nps1b", 80_000, .3),
                         ("d80self", 70_000, .4), ("d80parents", 70_000, .3), ("e80", 2 * L, .1), ("g80", L, .1), ("u80", 125_000, .05), ("otherDed", 50_000, .05)):
            if R.random() < p:
                c[k] = money(hi)
        if R.random() < .35:                                   # sit close to a line, where relief matters
            key = R.choice(["salary", "otherIncome" if "ltcgIndexed" in c else "ltcgOther", "stcg111A", "ltcg112A", "interestFD", "dividends", "vda"])
            c[key] = 0
            i = total_income(c, "new"); have = sum(i.values()) - i["div"]
            c[key] = max(0, int(R.choice(edges) + R.choice([-1, 1]) * money(L * R.choice([.1, 1, 5])) - have))
        out.append(c)
    return out


def node(js):
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_engine_agrees_with_the_act():
    cs = cases(6000, 2027)
    got = node("const T=require('./site/tax_engine.js');const C=" + json.dumps(cs)
               + ";console.log(JSON.stringify(C.map(p=>[T.txCompute(p,'new').payable,T.txCompute(p,'old').payable])))")
    bad = []
    for c, g in zip(cs, got):
        for reg, v in zip(("new", "old"), g):
            want = payable(c, reg)
            if abs(want - v) > 1:                              # the engine rounds the answer and each deduction to the rupee
                bad.append((reg, float(want), v, c))
    assert not bad, f"{len(bad)} differ, for example {bad[:3]}"


ACT = [  # worked by hand from the Act: inputs, regime, payable
    # Rs 1.5 cr salary + Rs 1 cr gain: other income 1.4925 cr, under 2 cr, so 15% on all. (4,057,500 + 1,234,375) x 1.15 x 1.04
    (dict(salary=15_000_000, ltcg112A=10_000_000), "new", 6_329_083),
    # other income 2.1925 cr, past 2 cr: slab tax 9,157,500; 31.32% of it (2,868,442) is on dividends, at 15%; 25% on the rest
    (dict(salary=22_000_000, dividends=10_000_000), "new", 11_606_432),
    # Rs 10 lakh property gain and nothing else: (10 - 4) lakh x 12.5% x 1.04; a non-resident gets no Rs 4 lakh
    (dict(ltcgOther=1_000_000), "new", 78_000),
    (dict(ltcgOther=1_000_000, resident=False), "new", 130_000),
    # old regime: (4.5 - 2.5) lakh x 12.5% = 25,000, less rebate 12,500
    (dict(ltcgOther=450_000), "old", 13_000),
    # and none against tax on listed shares: (4.5 - 1.25 - 2.5) lakh x 12.5%
    (dict(ltcg112A=450_000), "old", 9_750),
    # NRI dividends: 20% of the gross
    (dict(dividends=1_000_000, resident=False), "new", 208_000),
    (dict(dividends=1_000_000), "new", 0),
    # Rs 50.1 lakh, all a property gain: tax on 50 lakh 575,000 + 10,000 above it
    (dict(ltcgOther=5_010_000), "new", 608_400),
    # Rs 12.1 lakh with Rs 20,000 of 20% gains: tax 59,000... capped at the 10,000 above Rs 12 lakh (s.156(2)(b))
    (dict(otherIncome=1_190_000, stcg111A=20_000), "new", 10_400),
    # Rs 12.25 lakh: slab tax 25,000 + (3.75 - 1.25) lakh x 12.5% = 56,250; rebate 25,000, down to the slab-tax cap (s.156(3))
    (dict(otherIncome=850_000, ltcg112A=375_000), "new", 32_500),
    # Rs 5.25 lakh of equity gains only: less Rs 4 lakh unused exemption, less the Rs 1.25 lakh taxed at nil
    (dict(ltcg112A=525_000), "new", 0),
    # old regime, home-loan loss of 2 lakh against a gain of 10 lakh: (10 - 2 - 2.5) x 12.5%
    (dict(ltcgOther=1_000_000, selfInterest=200_000), "old", 71_500),
]


def test_worked_cases():
    got = node("const T=require('./site/tax_engine.js');const C=" + json.dumps([[c, r] for c, r, _ in ACT]) + ";console.log(JSON.stringify(C.map(([p,r])=>T.txCompute(p,r).payable)))")
    for (c, r, want), g in zip(ACT, got):
        ref = payable(c, r)
        assert abs(ref - g) <= 1, (c, r, float(ref), g)
        assert abs(g - want) <= 1, (c, r, g, want)


def interest(T, gains, paid, presumptive, months):
    """s.424, 425: each gain is left out of the instalments before it if payments from its own window on cover it and later gains."""
    if T < 10_000:
        return F(0)
    gains, paid = [F(x) for x in gains], [F(x) for x in paid]
    excused = [sum(paid[j:]) >= sum(gains[j:]) for j in range(5)]
    rows = [(3, 100, 100, 1)] if presumptive else [(0, 15, 12, 3), (1, 45, 36, 3), (2, 75, 75, 3), (3, 100, 100, 1)]
    out = F(0)
    for w, need, enough, pct in rows:
        due_on = T - sum(gains[j] for j in range(w + 1, 5) if excused[j])
        have = sum(paid[:w + 1])
        if have * 100 < due_on * enough:
            short = due_on * need / 100 - have
            out += (short // 100 * 100) * pct / 100
    if sum(paid) * 10 < T * 9:
        out += (T - sum(paid)) // 100 * 100 * months / 100
    return out


def test_advance_tax_interest_agrees():
    R, cs = random.Random(425), []
    for _ in range(3000):
        T = R.randrange(5_000, 2_000_000)
        cut = sorted(R.randrange(0, T + 1) for _ in range(5))
        gains = [0] * 5 if R.random() < .2 else [cut[0], cut[1] - cut[0], cut[2] - cut[1], cut[3] - cut[2], cut[4] - cut[3]]
        paid = [R.choice([0, 0, R.randrange(0, T // 2 + 1)]) for _ in range(5)]
        if R.random() < .4:
            paid[R.choice([3, 4])] += max(0, T - sum(paid))
        cs.append([T, paid, dict(gains=gains, presumptive=R.random() < .2, months=R.randrange(1, 6))])
    got = node("const T=require('./site/tax_engine.js');const C=" + json.dumps(cs) + ";console.log(JSON.stringify(C.map(([t,p,o])=>T.txAdvance(t,p,o).interest)))")
    bad = [(c, float(w), g) for c, g in zip(cs, got) if abs((w := interest(c[0], c[2]["gains"], c[1], c[2]["presumptive"], c[2]["months"])) - g) > F(51, 100)]
    assert not bad, f"{len(bad)} differ, for example {bad[:3]}"


def test_gain_after_an_instalment_date():
    run = lambda t, p, o: node(f"const T=require('./site/tax_engine.js');console.log(JSON.stringify(T.txAdvance({t},{json.dumps(p)},{json.dumps(o)}).interest))")
    assert run(200_000, [0, 0, 0, 200_000], {}) == 8_100                                   # 900 + 2,700 + 4,500
    assert run(200_000, [0, 0, 0, 200_000], {"gains": [0, 0, 0, 200_000]}) == 0            # a February gain, paid by 15 March
    assert run(200_000, [0, 0, 0, 0, 200_000], {"gains": [0, 0, 0, 200_000]}) == 2_000     # paid 31 March: March instalment missed
    assert run(200_000, [0, 0, 0, 0, 200_000], {"gains": [0, 0, 0, 0, 200_000]}) == 0      # a gain after 15 March, paid by 31 March
    assert run(200_000, [0, 0, 0, 0], {"gains": [0, 0, 0, 200_000]}) == 18_100             # never paid: the relief is lost
