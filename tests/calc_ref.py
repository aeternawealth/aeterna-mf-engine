"""Reference maths for the calculators in calculators.md. Pure functions + the test cases. Run: python3 calc_ref.py
Input to the site build (port to site/calc.js); not itself part of the repository."""
import json, subprocess, statistics as st
from datetime import date
from pathlib import Path
H = json.loads((Path(__file__).parent / 'market_n500_tri.json').read_text()); X = H['v']; T = len(X)
MON = [f"{1995 + i // 12}-{i % 12 + 1:02d}" for i in range(T)]
mr = lambda r: (1 + r / 100) ** (1 / 12) - 1
def p(x): return round(x, 2) if isinstance(x, float) else x
def show(name, **k): print(name, {a: p(b) for a, b in k.items()})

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

# 3 education: c1 = one year's cost today (own currency), n yrs to start, Y yrs, f fee rise, fx, d rupee fall, r before, r2 during
def edu(c1, n, Y, f, fx, d, r, r2, have=0):
    bills = [c1 * fx * ((1 + f / 100) * (1 + d / 100)) ** (n + k) for k in range(Y)]
    need = sum(b / (1 + r2 / 100) ** k for k, b in enumerate(bills)); gap = max(0, need - have * (1 + r / 100) ** n)
    return bills, need, gap / sip(1, 12 * n, r)[0]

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

# 6 lump sum at once or over k months; waiting money earns q; compared H months after the start
def spread(k, H_, q=6):
    res = []
    for t in range(T - H_):
        a = X[t + H_] / X[t]; b = sum((1 / k) * (1 + mr(q)) ** j * X[t + H_] / X[t + j] for j in range(k)); res.append((a, b, MON[t]))
    return res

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

# 12 property; tax engine for slab, rebate, surcharge
def engine(p_, r112=.125):
    js = "const e=require('/home/user/aeterna-mf-engine/site/tax_engine.js');e.TAXRULES.r112=%s;console.log(e.txCompute(%s,'new').payable)" % (r112, json.dumps(p_))
    return int(subprocess.check_output(['node', '-e', js]))
CII = {2001:100,2002:105,2003:109,2004:113,2005:117,2006:122,2007:129,2008:137,2009:148,2010:167,2011:184,2012:200,2013:220,2014:240,2015:254,2016:264,2017:272,2018:280,2019:289,2020:301,2021:317,2022:331,2023:348,2024:363,2025:376,2026:384}
def prop(sale, cost, fy, exp=0, income=0, bonds=0, old=True):
    g = sale - exp - cost; gi = sale - exp - cost * CII[2026] / CII[fy]; b = min(bonds, 5e6)
    base = engine({'otherIncome': income}); a = engine({'otherIncome': income, 'ltcgOther': max(0, g - b)}) - base
    i = engine({'otherIncome': income, 'ltcgOther': max(0, gi - b)}, .20) - base if old else None
    return g, gi, a, i
def bond_equiv(rate_taxed, rate_bond, s, y=5):   # tax rate saved on each rupee; what after-tax return elsewhere equals the bond
    end = (1 + rate_bond * (1 - s)) ** y; return ((end / (1 - rate_taxed)) ** (1 / y) - 1) * 100

# 14 PMS fees. returns list; fixed %, share %, hurdle %, costs %, gst. SEBI Annexure 4A order: all on the year's opening value
def pms(C, rets, fix, share, hurdle, cost=0., gst=.18):
    v = hwm = C; fees = 0; rows = []
    for r in rets:
        gross = v * (1 + r / 100); m = v * fix / 100; o = v * cost / 100
        pf = share / 100 * max(0, gross - hwm * (1 + hurdle / 100)); t = o + (m + pf) * (1 + gst); v = gross - t; fees += t; hwm = max(hwm, v); rows.append(round(v))
    return v, fees, rows

if __name__ == '__main__':
    print('--1 SIP')
    for a in ((25000, 120, 10, 0), (25000, 180, 10, 10), (50000, 240, 8, 5)):
        b, i = sip(*a); v, pt = sip_hist(a[0], a[1], a[3]); k = v.index(min(v))
        show(a, value=b, put=i, windows=len(v), low=min(v), low_start=MON[k], p10=pct(v, .1), mid=pct(v, .5), p90=pct(v, .9), high=max(v), high_start=MON[v.index(max(v))], below_put=sum(x < pt for x in v), reached=sum(x >= b for x in v))
    v, pt = sip_hist(25000, 60); show('5y 25k', n=len(v), below=sum(x < pt for x in v), low=min(v), mid=pct(v, .5), high=max(v), put=pt)
    v, pt = sip_hist(25000, 36); show('3y 25k', n=len(v), below=sum(x < pt for x in v), low=min(v), mid=pct(v,.5))
    print('--2 goal')
    for a in ((2500000, 144, 7, 10, 0, 0), (2500000, 144, 7, 10, 500000, 10), (10000000, 60, 6, 7, 6000000, 0)):
        fv, hv, nd, s = goal(*a); v, _ = sip_hist(s, a[1], a[5]); ok = [x + a[4] * X[t + a[1]] / X[t] >= fv for t, x in enumerate(v)]
        show(a, fv=fv, hv=hv, need=nd, sip=s, windows=len(ok), reached=sum(ok))
        s3 = goal(*a[:3], a[3] - 3, *a[4:])[3]; show('  if 3 pts lower', sip=s3)
    print('--3 education')
    for a in ((500000, 10, 4, 8, 1, 0, 10, 7, 0), (60000, 8, 4, 4, 93, 3, 10, 7, 2000000), (30000, 1, 1, 0, 100, 0, 0, 0, 0)):
        b, nd, s = edu(*a); print(a, [round(x) for x in b], 'need', round(nd), 'sip', round(s, 2), 'TCS', [round(max(0, x - 1e6) * .02) for x in b])
    print('--4 retire')
    for a in ((100000, 15, 30, 6, 10, 8, 0, 5000000, 0), (150000, 20, 30, 6, 10, 8, 30000, 0, 10), (100000, 1, 10, 0, 0, 0, 0, 0, 0)):
        w, c, s = retire(*a); show(a, first_month=w, corpus=c, sip=s, multiple=c / (w * 12))
    print('--5 last')
    for a in ((3e7, 100000, 6, .5, 7, 2, 30), (3e7, 150000, 6, .5, 7, 2, 30), (1e7, 60000, 6, .3, 7, 2, 25), (3e7,125000,6,.5,7,2,30),(3e7,100000,6,.5,7,0,30),(3e7,100000,6,.0,7,2,30)):
        o = last_hist(*a); d = [x for x in o if x[0] is not None]; f = min(d) if d else None
        show(a, paths=len(o), lasted=len(o) - len(d), earliest=(f[0], f[2]) if f else None, mid_left=st.median(x[1] for x in o))
    show('steady 1cr 60k 6% 8% 30y', out=last_steady(1e7, 60000, 6, 8, 30)[0]); show('steady 1.2L 10k 0 0', out=last_steady(120000, 10000, 0, 0, 5)[0])
    show('steady 1cr 40k 6 8 30', left=last_steady(1e7, 40000, 6, 8, 30)[1], out=last_steady(1e7, 40000, 6, 8, 30)[0])
    print('--6 spread')
    for a in ((6, 12), (12, 36), (3, 60), (6,36)):
        r = spread(*a); w = sum(x[0] > x[1] for x in r); l1 = min(r); l2 = min(r, key=lambda x: x[1]); d = sorted(r, key=lambda x: x[0] - x[1])
        show(a, n=len(r), at_once_ahead=w, mid1=st.median(x[0] for x in r) , mid2=st.median(x[1] for x in r), low1=l1[0], low1at=l1[2], low2=l2[1], low2at=l2[2], bestspread=(round(d[0][1]-d[0][0],3),d[0][2]), bestonce=(round(d[-1][0]-d[-1][1],3),d[-1][2]))
    print('--7 fd'); 
    for a in ((1e6, 5, 6.75, 7, .312, .312), (1e6, 5, 6.75, 6.75, .312, 0), (5e6, 3, 7.25, 7, .312, .208), (5e6,10,6.75,7,.39,.312)):
        F, D, a1, a2, be = fd_debt(*a); show(a, fd=F, fund=D, fd_pa=a1, fund_pa=a2, breakeven=be)
    print('--8 bond')
    for a in ((100, 9, 1, date(2026, 12, 28), date(2029, 12, 28), .312), (98.5, 9.5, 12, date(2027, 1, 15), date(2029, 6, 30), .312), (108, 10, 1, date(2027, 1, 15), date(2028, 10, 15), .312),(95,7,2,date(2027,1,15),date(2031,1,15),.312)):
        q = bond(*a); show(a[:3] + (str(a[3]), str(a[4])), accrued=round(q[0], 4), pay=round(q[1], 4), current=q[2], ytm=q[3], after=q[4])
    print('--9 wait')
    for a in ((1000000, 200000, 1, 3, 125000, .208, .13, 3), (5000000, 1500000, 1, 2, 125000, .208, .13, 2), (1000000, -50000, 1, 3, 125000, .208, .13, 3)):
        q = wait(*a); show(a, now=q[0], later_flat=q[1], saved=q[2], fall=q[3], times=q[4], of=q[5])
    print('--10 cg'); print(cg(lteq=300000), cg(st20=200000, lteq=400000, stl=250000), cg(lteq=500000, ltoth=1000000, ltl=300000), cg(sslab=300000), cg(st20=100000,ltl=50000))
    print('--11 harvest')
    b = cg(lteq=0); print('A room 125000, tax later avoided', 125000 * .13, 'units to redeem for V=20L G=6L', 2000000 * 125000 / 600000)
    x0 = cg(st20=200000, lteq=300000); x1 = cg(st20=200000, lteq=300000, stl=150000); print('B before', x0, 'after ST loss 1.5L', x1, 'saved', x0[0] - x1[0])
    for inc, g in ((0, 525000), (300000, 225000), (0, 600000)): print('C resident new regime income', inc, 'LT eq gain', g, 'tax', engine({'otherIncome': inc, 'ltcg112A': g}))
    print('--12 property'); print(prop(25000000, 8000000, 2012, 250000, 2000000)); print(prop(25000000, 8000000, 2012, 250000, 2000000, 5000000)); print(prop(9000000, 7000000, 2016, 0, 0)); print(prop(9000000,3000000,2005,0,1000000))
    show('bond equiv 13% / 14.95%', a=bond_equiv(.13, .0525, .312), b=bond_equiv(.1495, .0525, .3588))
    print('--13'); js = "const fs=require('fs');const h=fs.readFileSync('/home/user/aeterna-mf-engine/site/calc.js','utf8');const C=new Function(h.slice(h.indexOf('/* CALC-START'),h.indexOf('/* CALC-END'))+';return CALC')();for(const o of [{P:5e6,rate:8,years:15,extra:20000,r:10},{P:5e6,rate:8,years:15,extra:0,lump:1e6,r:10},{P:8e6,rate:8.5,years:20,extra:25000,r:10,ded:true,slab:30}]){const x=C.prepay(o);console.log(JSON.stringify(o),Math.round(x.emi),'closed',x.A.closed,'intA',Math.round(x.A.interest),'intB',Math.round(x.B.interest),'A',Math.round(x.A.net),'B',Math.round(x.B.net),'be',C.prepayBreakeven(o).toFixed(2))}"
    print(subprocess.check_output(['node', '-e', js], text=True))
    def lump_be(n, be):  # share of n-month SIP windows beating be% a year
        rm = mr(be); u = sip(1, n, be)[0]; v, _ = sip_hist(1, n); return sum(x > u for x in v), len(v)
    print('15y SIP windows above 9%', lump_be(180, 9))
    print('--14 pms'); print(pms(5e6, [20], 2, 20, 10, 2, 0), pms(5e6, [-20], 2, 20, 10, 2, 0), pms(5e6, [20, -10, 15], 0, 20, 8), pms(5e6, [20, -10, 15], 2.5, 0, 0), pms(5e6, [20, -10, 15], 1.5, 15, 10), pms(5e6, [20, -10, 15, 10, 12], 2.5, 0, 0)[:2])
