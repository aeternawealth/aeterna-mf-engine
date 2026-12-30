"""/portfolio-tracker/: the sums, against a second calculation written here from scratch, on the real price lists; and what the page may never do."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
CORE = ROOT / "site" / "sections" / "tracker_core.js"
FLOWS = [{"t": "sip", "amt": 10000, "from": "2016-04", "to": "2022-09", "up": 10}, {"t": "one", "amt": 250000, "on": "2018-01"}, {"t": "out", "amt": 180000, "on": "2024-06"}]


def node(js):
    r = subprocess.run(["node", "-e", f"const T=require({json.dumps(str(CORE))});console.log(JSON.stringify((()=>{{{js}}})()))"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def mi(s):
    y, m = map(int, s.split("-")[:2])
    return (y - 2008) * 12 + m - 1


def cash():
    """{month: rupees} worked out one payment at a time"""
    out, t, k = {}, mi("2016-04"), 0
    while t <= mi("2022-09"):
        out[t] = out.get(t, 0) + 10000 * 1.1 ** (k // 12)
        t, k = t + 1, k + 1
    out[mi("2018-01")] = out.get(mi("2018-01"), 0) + 250000
    out[mi("2024-06")] = out.get(mi("2024-06"), 0) - 180000
    return out


@pytest.fixture(scope="module")
def prices():
    j = json.loads((ROOT / "site" / "dist" / "data" / "t" / "nav-flexi-cap.json").read_text()) if (ROOT / "site" / "dist" / "data" / "t").exists() else pytest.skip("site not built")
    first, v = next((a, v) for a, v in j.values() if a <= mi("2016-03") and len(v) + a >= mi("2026-10"))
    return [None] * first + [float(x) for x in v]


def test_units_value_and_return(prices):
    n = len(prices)
    last = prices[-1] * 1.013
    p = prices + [last]
    units, put = 0.0, 0.0
    f = cash()
    for t, x in sorted(f.items()):
        units += x / ((p[t - 1] + p[t]) / 2)
        put += x
    now = n / 12 + .8 / 12
    got = node(f"""const n={n};const p=T.prices({{s:0,v:{json.dumps(prices)}}},['',{last}],n);const f=T.flows({json.dumps(FLOWS)},n,0);const h=T.hold(f,p);
      return {{units:h.units,value:h.value[n],put:T.sum(h.flow),r:T.xirr(h.flow,h.value[n],{now}),years:T.years(h).reduce((s,y)=>s+y.made,0)}}""")
    assert got["units"] == pytest.approx(units, rel=1e-9)
    assert got["value"] == pytest.approx(units * last, rel=1e-9)
    assert got["put"] == pytest.approx(put, rel=1e-9)
    assert got["years"] == pytest.approx(units * last - put, rel=1e-6), "the years must add up to the whole gain"
    # the rate found makes every payment, grown at it, equal today's value
    grown = sum(x * (1 + got["r"]) ** (now - (t + .5) / 12) for t, x in f.items())
    assert grown == pytest.approx(units * last, rel=1e-6)


def test_nothing_comes_out_that_is_not_there():
    got = node("const h=T.hold([100,-500,0],[10,10,10]);return [h.value,h.flow,h.units]")
    assert got == [[100, 0, 0], [100, -100, 0], 0]


def test_a_year_that_doubles_is_100_percent():
    r = node("const f=new Array(14).fill(0);f[0]=100;return T.xirr(f,200,12.5/12)")
    assert r == pytest.approx(1.0, abs=1e-6)


def test_a_stop_and_a_start_are_both_counted():
    f = node("return T.flows([{t:'sip',amt:5,from:'2008-03',to:'2008-05'}],8,0)")
    assert f == [0, 0, 5, 5, 5, 0, 0, 0, 0]


def test_a_fall_is_found_with_its_way_back():
    f = node("return T.falls([100,120,90,100,121,130,117],{value:[1,1,1,1,1,1,1],flow:[0,0,0,0,0,0,0]},.08)")
    assert [(x["top"], x["low"], x["back"], round(x["by"], 3)) for x in f] == [(1, 2, 4, -.25), (5, 6, None, -.1)]


def test_overlap_and_look_through():
    got = node("""const W={a:{x:50,y:30},b:{x:20,z:60}};const I=T.inside([{key:'a',name:'A',value:1000},{key:'b',name:'B',value:500}],[{key:'x',name:'X',value:70}],W);
      return {o:T.overlap(W.a,W.b),l:I.list.map(c=>[c.key,c.value]),rest:I.rest,seen:I.seen}""")
    assert got["o"] == [20, 1]
    assert got["l"] == [["x", 670], ["y", 300], ["z", 300]]
    assert got["seen"] + got["rest"] == pytest.approx(1570)


def test_boxes_fill_the_picture():
    b = node("return T.boxes([40,30,20,6,3,1],0,0,300,200)")
    assert [round(w * h) for _, _, w, h in b] == [24000, 18000, 12000, 3600, 1800, 600]
    assert all(x >= -1e-6 and y >= -1e-6 and x + w <= 300.001 and y + h <= 200.001 for x, y, w, h in b)


@pytest.fixture(scope="module")
def page():
    p = ROOT / "site" / "dist" / "portfolio-tracker" / "index.html"
    if not p.exists():
        pytest.skip("site not built")
    return p.read_text()


def test_the_page_counts_no_one_and_sends_nothing(page):
    assert "googletagmanager" not in page and "gtag(" not in page and "clarity" not in page.lower()
    code = (ROOT / "site" / "sections" / "tracker.js").read_text()
    assert not re.search(r"sendBeacon|XMLHttpRequest|WebSocket|method:\s*['\"]POST", code)
    head = (ROOT / "site" / "dist" / "_headers").read_text()
    rule = head[head.index("/portfolio-tracker/"):][:900]
    assert "connect-src 'self'" in rule


def test_the_example_is_made_up():
    s = json.loads((ROOT / "site" / "dist" / "data" / "t" / "sample.json").read_text()) if (ROOT / "site" / "dist" / "data" / "t" / "sample.json").exists() else pytest.skip("site not built")
    assert all(re.fullmatch(r"[A-Z][A-Za-z ]+ Fund \d", v[0]) for v in s["funds"].values()), s["funds"]


def test_every_fund_has_prices(page):
    t = ROOT / "site" / "dist" / "data" / "t"
    funds, last = json.loads((t / "funds.json").read_text()), json.loads((t / "last.json").read_text())
    lists = {}
    lost = [f[0] for f in funds if f[0] not in lists.setdefault(f[2], json.loads((t / f"nav-{f[2]}.json").read_text()) if f[2] not in lists else lists[f[2]])]
    assert not lost, f"{len(lost)} of {len(funds)} funds have no price list: {lost[:5]}"
    assert sum(f[0] in last["nav"] for f in funds) > .97 * len(funds)


def test_everything_out_leaves_nothing_and_the_index_may_go_below():
    got = node("const p=[10,20,20,20];const f=T.flows([{t:'one',amt:100,on:'2008-01'},{t:'out',all:1,on:'2008-03'}],3,0);const h=T.hold(f,p);return [h.value,h.flow,T.hold(h.flow,[10,10,10,10],true).value[3]]")
    assert got == [[100, 200, 0, 0], [100, 0, -200, 0], -100]


def test_a_real_loss_is_never_hidden_and_a_false_one_is():
    from sections.tracker import sound
    n = 30
    calm = [100 * 1.005 ** t for t in range(n)]
    crash = [v * (.5 if t >= 12 else 1) for t, v in enumerate(calm)]
    paying = [v * .95 ** (t // 10) for t, v in enumerate(calm)]
    s = {"x": {"1": crash, "2": crash[:], "3": crash[:], "4": calm, "5": paying, "6": calm, "7": calm, "8": calm}}
    f = [{"code": c, "name": c, "plan_type": "Regular", "pair_key": p} for c, p in (("1", "a"), ("2", "a"), ("3", ""), ("4", "b"), ("5", "b"), ("6", ""), ("7", ""), ("8", ""))]
    good, left = sound(s, f)
    assert good["x"]["1"] == crash, "both plans fell: real"
    assert good["x"]["3"][:12] == [None] * 12, "one plan alone, its category calm: not trusted"
    assert "5" not in good["x"] and "4" in good["x"] and len(left) == 2


def test_the_yearly_return_is_on_exact_days():
    """10,000 on 11 January 2021 worth 20,000 on 29 December 2026: 2,178 days at 365 to the year"""
    r = node("return T.rate([[13.03,10000,'2021-01-11']],20000,18.99,'2026-12-29')")
    assert abs(r - (2 ** (365 / 2178) - 1)) < 1e-6


def test_a_price_on_a_few_days_is_called_a_guide(prices):
    """a share purchased once in 2021 and priced again only today: the months between are not known, and the page must know that"""
    got = node("""const s={u:10,p:300,tx:[['2021-01-11',1000,10]]},n=227,h=T.real(s,null,n,n+.9);
      const full=T.real(s,{s:0,v:Array.from({length:n+1},(_,i)=>100+i)},n,n+.9);return [!!h.thin,!!full.thin,Math.round(h.value[n])]""")
    assert got == [True, False, 3000]


def test_every_etf_is_found_by_its_symbol(page):
    """a trades file has the ISIN and the same broker's holdings only the symbol: without this list an ETF was counted twice"""
    seen = json.loads((ROOT / "site" / "data" / "share_prices.json").read_text(encoding="utf-8"))["sym"]
    assert seen["NIFTYBEES"] == "INF204KB14I2" and seen["GOLDBEES"] == "INF204KB17I5" and len(seen) > 250


def join(js):
    path = json.dumps(str(ROOT / "site" / "sections" / "tracker_join.js"))
    r = subprocess.run(["node", "-e", f"""const R=require({json.dumps(str(ROOT / "site" / "sections" / "tracker_files.js"))}),D=require({path});
const row=(isin,u,o)=>Object.assign({{isin,name:isin,u,p:10,v:10*u,c:0,day:'',tx:[],kind:'share'}},o),file=(id,p,day,rows,o)=>Object.assign({{id,p,kind:'dep',day,at:day,full:true,acs:[],rows}},o);
const P={{was:{{}},acts:{{}},px:{{}},stop:{{}},day:'',from:''}},who=[{{id:'a'}},{{id:'b'}}],sum=f=>D.all(f,who,P,{{}}).items.filter(x=>x.s.u>0).map(x=>x.p+' '+x.key+' '+x.s.u).sort();
console.log(JSON.stringify((()=>{{{js}}})()))"""], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_the_newest_statement_decides_whatever_order_the_files_come_in():
    """one demat account in two people's files: the older file was winning when it was chosen first, with shares long gone"""
    got = join("""const old=()=>file('1','a','2026-11-30',[row('INE1',800,{ac:'X'}),row('INE2',5,{ac:'X'}),row('INE3',7,{ac:'Y'})]),now=()=>file('2','b','2026-12-21',[row('INE1',1000,{ac:'X'})]);
return [sum([old(),now()]),sum([now(),old()])]""")
    assert got[0] == got[1] == ["a INE3 7", "b INE1 1000"]


def test_the_older_file_still_gives_its_dates():
    got = join("""const o=file('1','a','2026-11-30',[row('INF1',80,{fo:'9',fund:true,kind:'fund',tx:[['2020-01-05',800,80,'p']]})],{kind:'cas'}),w=file('2','b','2026-12-21',[row('INF1',100,{fo:'9',fund:true,kind:'fund',tx:[['2026-12-05',200,20,'p']]})],{kind:'cas'});
return D.all([o,w],who,P,{}).items.map(x=>[x.p,x.s.u,x.s.tx.length])""")
    assert got == [["b", 100, 2]]


def test_two_lists_from_one_broker():
    """the newer takes the older one's place, unless the person says they are two accounts"""
    got = join("""const h=(id,u,o)=>file(id,'a','',[row('INE1',u)],Object.assign({kind:'hold',broker:'zerodha',full:false,at:'2026-12-0'+id},o));
return [sum([h('1',100),h('2',50)]),sum([h('1',100,{two:1}),h('2',50)])]""")
    assert got == [["a INE1 50"], ["a INE1 150"]]
