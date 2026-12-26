"""A second calculation of everything site/calc.js works out, written on its own in Python from the formulas, so that a mistake in
one shows up against the other. tests/test_calculators.py compares them. X stops at November 2026, so that its counts stay put."""
import json
import subprocess
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
_b = json.loads((ROOT / 'site/data/series/bench.json').read_text())
X = json.loads((ROOT / 'data/manual/n500_tri_1995_2012.json').read_text())['v'] + [v for m, v in sorted(zip(_b['months'], _b['tri']['NIFTY 500'])) if '2013-01' <= m <= '2026-11']
T = len(X)
MON = [f"{1995 + i // 12}-{i % 12 + 1:02d}" for i in range(T)]
mr = lambda r: (1 + r / 100) ** (1 / 12) - 1

# 1 SIP
def sip(m, n, r, step=0, start=None):
    rm, bal, put = mr(r), 0., 0.
    for k in range(n):
        a = m * (1 + step / 100) ** (k // 12); put += a; bal = (bal + a) * (1 + rm)
    return bal, put
def sip_hist(m, n, step=0):
    am = [m * (1 + step / 100) ** (k // 12) for k in range(n)]
    v = [sum(a * X[t + n] / X[t + k] for k, a in enumerate(am)) for t in range(T - n)]
    return v, sum(am)
def pct(v, q):
    s = sorted(v); i = q * (len(s) - 1); f = int(i); return s[f] + (s[min(f + 1, len(s) - 1)] - s[f]) * (i - f)

# 2 goal. n months; step-up; have
def goal(cost, n, inf, r, have=0, step=0):
    fv = cost * (1 + inf / 100) ** (n / 12); hv = have * (1 + r / 100) ** (n / 12); need = max(0, fv - hv)
    unit = sip(1, n, r, step)[0]; return fv, hv, need, need / unit

# 4 retirement corpus: spend today a month, n yrs to retirement, Y yrs in it, inflation, r before, r2 after, other income today's money (rises with inflation)
def retire(spend, n, Y, inf, r, r2, other=0, have=0, step=0):
    w0 = (spend - other) * (1 + inf / 100) ** n; c = mr(r2)
    corpus = sum(w0 * (1 + inf / 100) ** (k // 12) / (1 + c) ** k for k in range(12 * Y))
    gap = max(0, corpus - have * (1 + r / 100) ** n); return w0, corpus, gap / sip(1, 12 * n, r, step)[0]

# 5 how long the money lasts: steady, and through every start month (history as a loop, haircut h points a year on shares)
def last_steady(C, w, inf, r, Y):
    b, a = C, w
    for k in range(12 * Y):
        if k and k % 12 == 0: a *= 1 + inf / 100
        if b < a: return k, 0.             # months fully paid
        b = (b - a) * (1 + mr(r))
    return None, b
def last_hist(C, w, inf, e, dr, h, Y):
    ret = [X[i + 1] / X[i] * (1 - h / 100) ** (1 / 12) - 1 for i in range(T - 1)]; R = len(ret); d = mr(dr); out = []
    for t in range(R):
        b, a, dead = C, w, None
        for k in range(12 * Y):
            if k and k % 12 == 0: a *= 1 + inf / 100
            if b < a: dead = k; b = 0; break
            b = (b - a) * (1 + e * ret[(t + k) % R] + (1 - e) * d)
        out.append((dead, b, MON[t + 1]))
    return out

# 7 FD or debt fund. s = slab incl. cess/surcharge now, s2 = in the year of redemption; FD compounded quarterly, taxed yearly
def fd_debt(P, y, fd, df, s, s2):
    g = (1 + fd / 400) ** 4 - 1; F = P * (1 + g * (1 - s)) ** y; G = P * ((1 + df / 100) ** y - 1); D = P + G * (1 - s2)
    be = ((((F / P - 1) / (1 - s2)) + 1) ** (1 / y) - 1) * 100
    return F, D, ((F / P) ** (1 / y) - 1) * 100, ((D / P) ** (1 / y) - 1) * 100, be

# 8 bond: per 100 face. dates; freq per year; clean price; s slab incl cess; l long-term rate incl cess
def addm(d, m):
    y, mo = divmod(d.month - 1 + m, 12); y += d.year; mo += 1
    for dd in (d.day, 30, 29, 28):
        try: return date(y, mo, min(d.day, dd))
        except ValueError: pass
def bond(clean, coupon, f, settle, mat, s=0., l=.13):
    ds, k = [], 0
    while True:
        d = addm(mat, -k * 12 // f)
        if d <= settle: prev = d; break
        ds.append(d); k += 1
    ds.reverse(); acc = coupon * (settle - prev).days / 365; dirty = clean + acc
    fl = [(d, coupon / f + (100 if d == mat else 0)) for d in ds]
    gain = 100 - clean; lt = (mat - addm(settle, 12)).days > 0; gt = max(0, gain) * (l if lt else s)
    ft = [(d, coupon / f - s * (coupon / f - (acc if i == 0 else 0)) + (100 - gt if d == mat else 0)) for i, d in enumerate(ds)]
    def y(fl_):
        lo, hi = -.9, 5.
        for _ in range(200):
            m = (lo + hi) / 2
            if sum(a / (1 + m) ** ((d - settle).days / 365) for d, a in fl_) > dirty: lo = m
            else: hi = m
        return lo * 100
    return acc, dirty, coupon / clean * 100, y(fl), y(ft)

# 9 redeem now or wait until long term
def wait(V, G, load, left, ex, st_=.208, lt_=.13, months=3):
    C = V - G; A = V * (1 - load / 100); now = A - st_ * max(0, A - C)
    flat = V - lt_ * max(0, V - C - ex)
    v = now if now - C <= ex else (now - lt_ * (C + ex)) / (1 - lt_)
    fall = 1 - v / V; h = [X[t + months] / X[t] - 1 for t in range(T - months)]
    return now, flat, flat - now, fall * 100, sum(r < -fall for r in h), len(h)

# 10/11 capital gains with set-off. st20: equity short; sslab: slab short; lt_eq; lt_oth. losses positive numbers
def cg(st20=0, sslab=0, lteq=0, ltoth=0, stl=0, ltl=0, slab=.312, ex=125000):
    # long-term loss: only against long-term gains, other (no exemption) first; short-term loss: slab, 20%, other LT, equity LT
    u = min(ltl, ltoth); ltoth -= u; ltl -= u; u = min(ltl, max(0, lteq - ex)); lteq -= u; ltl -= u; u = min(ltl, lteq); lteq -= u; ltl -= u
    for key in ('sslab', 'st20', 'ltoth'):
        v = {'sslab': sslab, 'st20': st20, 'ltoth': ltoth}[key]; u = min(stl, v); stl -= u
        if key == 'sslab': sslab -= u
        elif key == 'st20': st20 -= u
        else: ltoth -= u
    u = min(stl, max(0, lteq - ex)); lteq -= u; stl -= u; u = min(stl, lteq); lteq -= u; stl -= u
    tax = st20 * .208 + sslab * slab + ltoth * .13 + max(0, lteq - ex) * .13
    return tax, stl, ltl, max(0, ex - lteq)

# 12 property
CII = {2001:100,2002:105,2003:109,2004:113,2005:117,2006:122,2007:129,2008:137,2009:148,2010:167,2011:184,2012:200,2013:220,2014:240,2015:254,2016:264,2017:272,2018:280,2019:289,2020:301,2021:317,2022:331,2023:348,2024:363,2025:376,2026:384}
def prop(price, paid, y, costs=0, income=0, bonds=0, home=0, old=True, resident=True, imp=0, iy=2026):
    """tax on a home let go in 2026-27, from the Act (tests/test_tax_reference.py), never from the site's engine: the whole gain is
    income; for a resident who acquired it before 23 July 2024 the tax on it is no more than 20% of the gain with indexed costs"""
    from test_tax_reference import payable
    up = lambda k: CII[2026] / CII[k]
    free = lambda g: max(0, g - min(g, home) - min(bonds, 5e6))
    a, b = (free(max(0, price - costs - p - m)) for p, m in ((paid, imp), (paid * up(y), imp * up(iy))))
    me = dict(otherIncome=income, resident=resident)
    return float(payable({**me, "ltcgOther": a, **({"ltcgIndexed": b} if old and resident else {})}, "new") - payable(me, "new"))
