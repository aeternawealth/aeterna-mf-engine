"""The reader behind the file drop on /portfolio-tracker/, on made-up statements laid out like the real ones (statement_kit.py).
Mutual fund statements are read a second time by casparser, an independent reader; every entry must be the same in both."""
import json
import subprocess
from datetime import date
from pathlib import Path

import pytest

pytest.importorskip("reportlab")
from statement_kit import cams, depository, inr, sheet, sip, summary  # noqa: E402

HERE = Path(__file__).parent
SECTIONS = HERE.parents[0] / "site" / "sections"
FLEXI, LARGE, SMALL, BOND = "INF879O01019", "INF179K01608", "INF204K01HY3", "INF109K01SK0"
SHARES = [("INE002A01018", "RELIANCE INDUSTRIES LIMITED", 120, 1402.5), ("INE040A01034", "HDFC BANK LIMITED", 200, 1001.35), ("INE009A01021", "INFOSYS LIMITED", 1, 1500.0)]


def read(path, password=""):
    r = subprocess.run(["node", str(HERE / "read_statement.mjs"), str(path), password], capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.splitlines()[-1])


def core(js):
    r = subprocess.run(["node", "-e", f"const T=require({json.dumps(str(SECTIONS / 'tracker_core.js'))}),R=require({json.dumps(str(SECTIONS / 'tracker_files.js'))}),D=require({json.dumps(str(SECTIONS / 'tracker_join.js'))});const all=(F,P)=>D.all(F.map((f,i)=>({{full:true,p:'a',id:'f'+i,...f}})),[{{id:'a'}}],P||null).items;console.log(JSON.stringify((()=>{{{js}}})()))"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def funds():
    a = lambda y, m: round(20 * 1.012 ** ((y - 2016) * 12 + m), 4)
    b = lambda y, m: round(500 * 1.01 ** ((y - 2016) * 12 + m), 3)
    c = lambda y, m: round(60 * 1.013 ** ((y - 2020) * 12 + m), 4)
    one = lambda p, d, text, amt: (d, text, amt, round(amt / p(d.year, d.month), 3), p(d.year, d.month))
    return [
        dict(amc="PPFAS Mutual Fund", folio="1234567 / 0", code="PPFG", name="Parag Parikh Flexi Cap Fund - Regular Plan Growth", isin=FLEXI, nav=86.98, cost=5e5,
             rows=sip(a, 60, 10000) + [one(a, date(2021, 2, 3), "Redemption - ELECTRONIC PAYMENT", -50000.0), (date(2021, 2, 3), "*** STT Paid ***", .5, None, None)]),
        dict(amc="HDFC Mutual Fund", folio="7654321 / 44", code="H02", name="HDFC Flexi Cap Fund - Regular Plan - Growth", isin=LARGE, nav=2198.147, wrap=True,
             rows=[one(b, date(2018, 3, 1), "Purchase - Online", 1e7), one(b, date(2018, 4, 2), "SIP Purchase", 5000.0), one(b, date(2018, 4, 6), "SIP Purchase - Rejection - Payment not received", -5000.0),
                   one(b, date(2022, 4, 29), "Switch Out - To Nippon India Small Cap Fund Growth Plan with a long tail INZ1", -4e5)]),
        dict(amc="Nippon India Mutual Fund", folio="40123456789 / 0", code="RSCF GPGP", name="Nippon India Small Cap Fund - Growth Plan", isin=SMALL, nav=180.88,
             rows=[one(c, date(2022, 5, 2), "Switch In - From HDFC Flexi Cap", 4e5), one(c, date(2022, 6, 5), "Lateral Purchase", 199990.0)]),
        dict(amc="ICICI Prudential Mutual Fund", folio="999 / 12", code="P11", name="ICICI Prudential Corporate Bond Fund - Monthly IDCW", isin=BOND, nav=10.41, open=5000,
             rows=[(date(2023, 1, 5), "IDCW Reinvestment @ Rs. 0.2 per unit", 1234.5, 120.0, 10.2875), (date(2023, 4, 5), "IDCW Payout @ 0.5 per unit", 600.0, None, None)])]


@pytest.mark.parametrize("kfin", [False, True])
def test_every_entry_is_the_one_casparser_reads(tmp_path, kfin):
    casparser = pytest.importorskip("casparser")
    p = tmp_path / "cas.pdf"
    held = cams(p, "secret", "MEERA TESTWALA", funds(), kfin=kfin)
    got, ref = read(p, "secret")["read"], casparser.read_cas_pdf(str(p), "secret")
    theirs = [s for f in ref.folios for s in f.schemes]
    assert len(got["funds"]) == len(theirs) == len(held) and got["bad"] == 0
    for a, b, (isin, units, value) in zip(got["funds"], theirs, held):
        assert (a["isin"], a["name"], a["close"], a["value"], a["whole"]) == (isin, b.scheme, units, value, True) and b.isin == isin
        assert [(t[0], t[1], t[2]) for t in a["tx"] if t[2]] == [(str(t.date), float(t.amount), float(t.units)) for t in b.transactions if t.units is not None]
    kinds = {k: sum(t[3] == k for f in got["funds"] for t in f["tx"]) for k in "srdpx"}
    assert kinds == {"s": 2, "r": 1, "d": 1, "p": 1, "x": 60}


def test_the_reader_never_hands_over_a_pan(tmp_path):
    cams(tmp_path / "c.pdf", "secret", "MEERA TESTWALA", funds())
    depository(tmp_path / "n.pdf", "secret", "MEERA TESTWALA", SHARES, [], [])
    for f in ("c.pdf", "n.pdf"):
        t = json.dumps(read(tmp_path / f, "secret"))
        assert "ABCDE1234F" not in t and "ABXXXXXX4F" not in t


@pytest.mark.parametrize("cdsl,shadow", [(False, False), (True, False), (False, True)])
def test_a_demat_statement(tmp_path, cdsl, shadow):
    folios = [(FLEXI, "Parag Parikh Flexi Cap Fund - Regular Plan", "1234567", 20104.921, 40.0, 86.98), (LARGE, "HDFC Flexi Cap Fund - Growth", "7654321", 1156.979, 900.0, 2198.147)]
    tot = depository(tmp_path / "e.pdf", "PAN", "MEERA TESTWALA", SHARES, [("INF204KB17I5", "NIPPON INDIA ETF GOLD BEES", 150.0, 102.99)], folios, [("INE020B08DF6", "REC LIMITED 7.5 NCD", 10.0, 1000.0)], cdsl=cdsl, shadow=shadow)
    r = read(tmp_path / "e.pdf", "PAN")["read"]
    assert r["bad"] == 0 and r["agrees"] and r["to"] == "2026-11-30" and r["name"] == "MEERA TESTWALA"
    assert r["total"] == pytest.approx(sum(tot), abs=.02) and len(r["held"]) == 7, "the list of November's trades is not a holding"
    by = {h["isin"]: h for h in r["held"]}
    assert (by["INE009A01021"]["u"], by["INE009A01021"]["p"], by["INE009A01021"]["name"]) == (1, 1500, "INFOSYS LIMITED")
    assert by[LARGE]["folio"] and by[LARGE]["c"] == pytest.approx(1156.979 * 900, abs=.01) and not by["INF204KB17I5"]["folio"]


def test_the_short_statement(tmp_path):
    summary(tmp_path / "s.pdf", "x", "MEERA TESTWALA", [(FLEXI, "Parag Parikh Flexi Cap Fund - Regular Plan", "91234567", 20104.921, 40.0, 86.98), (LARGE, "HDFC Fund - Series 12", "7654321", 1156.979, 900.0, 2198.147)])
    r = read(tmp_path / "s.pdf", "x")["read"]
    assert r["kind"] == "summary" and r["agrees"] and r["to"] == "2026-12-24"
    assert [(h["isin"], h["u"], h["c"], h["name"]) for h in r["held"]] == [(FLEXI, 20104.921, 804196.84, "Parag Parikh Flexi Cap Fund - Regular Plan"), (LARGE, 1156.979, 1041281.1, "HDFC Fund - Series 12")]


def test_broker_files(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    (tmp_path / "z.csv").write_text("symbol,isin,trade_date,exchange,segment,series,trade_type,auction,quantity,price,trade_id,order_id,order_execution_time\n"
                                    "HDFCBANK,INE040A01034,2022-04-05,NSE,EQ,EQ,buy,false,100,1500.0,3,3,x\nHDFCBANK,INE040A01034,2023-04-05,NSE,EQ,EQ,sell,false,20,1600.0,4,4,x\n")
    (tmp_path / "u.csv").write_text('Trade Date,Trade Time,Scrip Name,ISIN,Exchange,Segment,Side,Quantity,Price,Trade Value,Trade Num\n05-04-2022,10:00,INFOSYS,INE009A01021,NSE,EQ,Buy,10,"1,500.00","15,000.00",1\n')
    (tmp_path / "g.csv").write_text('Name,A Person\n,\nStock name,Symbol,ISIN,Type,Quantity,Value,Exchange,Exchange Order Id,Execution date and time,Order status\n'
                                    'Infosys Ltd,INFY,INE009A01021,BUY,10,"15,000.00",NSE,1,05-04-2022 10:12 AM,Executed\nInfosys Ltd,INFY,INE009A01021,BUY,10,"15,000.00",NSE,2,06-04-2022 10:12 AM,Cancelled\n')
    (tmp_path / "k.csv").write_text('"Instrument","Qty.","Avg. cost","LTP","Invested","Cur. val","P&L","Net chg.","Day chg."\n"INFY",10,1400,1500,14000,15000,1000,7,0\n"",,,,14000,15000,1000,"",""\n')
    w = openpyxl.Workbook()
    for r in ([], ["", "Symbol", "ISIN", "Quantity Available", "Average Price", "Previous Closing Price"], ["", "RELIANCE", "INE002A01018", 120, 1100.5, 1402.5]):
        w.active.append(r)
    w.save(tmp_path / "h.xlsx")
    one = lambda f: read(tmp_path / f)
    z = one("z.csv")["list"][0]
    assert z["now"]["u"] == 80 and z["now"]["tx"] == [["2022-04-05", 150000, 100, ""], ["2023-04-05", -32000, -20, ""]]
    assert one("u.csv")["list"][0]["now"]["tx"] == one("g.csv")["list"][0]["now"]["tx"] == [["2022-04-05", 15000, 10, ""]], "a cancelled order is not a purchase"
    k = one("k.csv")["read"]["rows"]
    assert len(k) == 1 and (k[0]["sym"], k[0]["u"], k[0]["v"], k[0]["c"]) == ("INFY", 10, 15000, 14000)
    h = one("h.xlsx")["list"][0]["now"]
    assert (h["u"], h["p"], h["cost"]) == (120, 1402.5, 132060)
    (tmp_path / "n.csv").write_text("a,b\n1,2\n")
    assert one("n.csv")["read"]["kind"] == "none"


def test_nothing_is_counted_twice():
    got = core("""const row=(u,p,day,tx,o)=>({isin:"INF879O01019",name:"F",fo:"1",ac:"",u,p,v:u*p,c:0,day,tx:tx||[],...o}),e=["2020-02-05",1000,10,""];
      const s=[{kind:"cas",day:"2020-02-28",rows:[row(30,110,"2020-02-28",[["2020-01-05",1000,10,""],e,e])]},{kind:"cas",day:"2020-03-31",rows:[row(39,112,"2020-03-31",[["2020-02-01",0,10,"o"],e,e,["2020-03-05",1000,9,""]])]},{kind:"dep",day:"2020-03-31",rows:[row(39,112,"2020-03-31",[],{fund:1})]}];
      const on=l=>all(l).map(x=>[x.s.u,x.s.tx,x.s.loose]);return [on([s[0],s[0]]),on(s),on([s[2],s[1],s[0]])]""")
    assert [len(x) for x in got] == [1, 1, 1] and got[0][0][0] == 30 and len(got[0][0][1]) == 3
    want = [["2020-01-05", 1000, 10, ""], ["2020-02-05", 1000, 10, ""], ["2020-02-05", 1000, 10, ""], ["2020-03-05", 1000, 9, ""]]
    assert got[1] == got[2] == [[39, want, 0]], "in any order the files are dropped"


def test_a_split_is_not_new_money():
    q = core('''const r=(u,p,day,tx)=>({isin:"INE040A01034",name:"X",ac:"",fo:"",u,p,v:u*p,c:0,day,tx});return all([{kind:"book",broker:"b",day:"",rows:[r(0,0,"",[["2020-01-05",1000,10,""]])]},{kind:"dep",all:true,day:"2026-11-30",rows:[r(50,30,"2026-11-30",[])]}])[0].s''')
    assert q["u"] == 50 and q["tx"] == [["2020-01-05", 1000, 50, ""]] and q["loose"] == 0


def test_the_journey_from_entries():
    """a switch over a month end leaves no hole and is not new money; an undone purchase never happened; income paid out is money out"""
    out = core('''const n=28,now=27.9,a={u:50,p:20,day:"2010-04-20",cost:0,loose:0,tx:[["2009-01-05",1000,100,""],["2009-02-05",500,50,""],["2009-02-07",-500,-50,"r"],["2009-06-29",-600,-50,"s"],["2009-08-01",40,0,"p"]]},
      b={u:60,p:12,day:"2010-04-20",cost:0,loose:0,tx:[["2009-07-02",600,60,"s"]]};const L=T.switches([a.tx,b.tx]);a.tx=L[0];b.tx=L[1];
      const A=T.real(a,null,n,now),B=T.real(b,null,n,now),S=T.add([A,B],n);return {into:T.sum(S.into),out:T.sum(S.out),end:S.value[n],dip:S.value[17]/S.value[16],undated:T.real({u:5,p:10,day:"",cost:3,loose:5,tx:[]},null,n,now).undated}''')
    assert out["into"] == pytest.approx(1000) and out["out"] == pytest.approx(40) and out["end"] == pytest.approx(50 * 20 + 60 * 12) and out["dip"] > .97 and out["undated"] is True


def test_our_price_list_gives_way_to_the_statement():
    got = core('''const n=24,s={u:100,p:10,day:"2009-12-20",cost:0,loose:0,tx:[["2008-02-05",1000,100,""]]};const good=T.real(s,Array.from({length:n+1},(_,t)=>10+t*.05),n,23.8),bad=T.real(s,Array.from({length:n+1},()=>47),n,23.8);return [good.own,good.now,bad.own,bad.now]''')
    assert got == [False, pytest.approx(1120), True, 1000]


def test_holdings_without_dates_are_drawn_from_one_answer():
    """the rough entries cost exactly what was paid and make exactly the units held; a year that cannot be right moves back; a cost that fits no price draws nothing"""
    got = core('''const n=120,now=120.8,p=Array.from({length:n+1},(_,t)=>10*Math.pow(1.01,t)),s=(u,cost,q)=>({u,p:q||p[n],day:"2018-01-20",cost,loose:u,tx:[]});
      const sum=(g,i)=>g&&g.reduce((a,t)=>a+t[i],0),own=(cost,avg)=>s(cost/avg,cost);
      const a=T.guess(own(6e4,22),60,p,n,now),b=T.guess(own(6e4,12),100,p,n,now),c=T.guess(own(6e4,5),60,p,n,now),d=T.guess(s(100,1e4,250),84,null,n,now),e=T.guess(s(100,0,250),84,null,n,now);
      return {a:[sum(a,1),sum(a,2)*22,a[0][0]],b:[sum(b,1),sum(b,2)*12,b[0][0]],c,d:[sum(d,1),sum(d,2),d[0][0]],e}''')
    assert got["a"] == [pytest.approx(6e4), pytest.approx(6e4), "2013-01-15"]
    assert got["b"][:2] == [pytest.approx(6e4), pytest.approx(6e4)] and got["b"][2] < "2010-12"
    assert got["c"] is None and got["e"] is None
    assert got["d"] == [pytest.approx(1e4), pytest.approx(100), "2015-01-15"]


def test_a_statement_that_begins_in_the_middle_keeps_what_was_paid():
    """100 units there at the start, had for 1,000 and worth 3,000 that day; 600 more goes in, a tenth is redeemed. Put in is 1,600, never 3,600"""
    got = core('''const n=24,p=Array.from({length:n+1},()=>30),tx=[["2009-01-01",0,100,"o"],["2009-03-05",600,20,""],["2009-06-05",-360,-12,""]];
      const s=c=>({u:108,p:30,day:"2009-12-20",cost:c,loose:0,tx}),h=T.real(s(1440),p,n,23.8),m=T.real(s(0),p,n,23.8);return [T.sum(h.into),T.sum(h.flow),T.sum(m.into)]''')
    assert got == [pytest.approx(1600), pytest.approx(3240), pytest.approx(3600)]


def test_the_error_report_gives_nothing_away():
    t = core('''const L=[{page:1,y:700,it:[{x:20,s:"MEERA TESTWALA"},{x:300,s:"PAN: ABCDE1234F KYC: OK"}]},{page:1,y:690,it:[{x:20,s:"Email Id: meera@example.com"},{x:75,s:"PPFG-Parag Parikh Flexi Cap Fund - ISIN: INF879O01019"},{x:340,s:"1,23,456.78"}]}];
      return R.report(L,{kind:"cas",rows:1,bad:0,from:"x",to:"y",funds:[{isin:"INF879O01019",tx:[1],open:0,whole:true,nav:86.98,cost:0,value:0}]})''')
    body = t.split("\n\n", 1)[1]
    for word in ("MEERA", "TESTWALA", "meera", "ABCDE", "1234", "Parag", "879", "86.98", "456"):
        assert word not in t
    assert "PAN: XXXXX9999X KYC: OK" in body and "9,99,999.99" in body


BROKERS = '''const inf="INE009A01021",now=(...r)=>{const s=all(r.flatMap(x=>D.files(R.table(x),"2026-12-28")).map(f=>{f.rows.forEach(w=>{w.isin=w.isin||inf});return f}))[0].s;return [s.u,s.p,s.cost,s.loose]};
  const zh=["Symbol","ISIN","Sector","Quantity Available","Quantity Discrepant","Quantity Long Term","Quantity Pledged (Margin)","Quantity Pledged (Loan)","Average Price","Previous Closing Price","Unrealized P&L"],
   z=["INFY",inf,"IT","60","0","60","40","0","1400","1500","10000"],sheet=[["Client ID","X"],["Equity Holdings Statement as on 2026-12-24"],zh,z],console_=[sheet,[["Mutual Funds"]],sheet];
  const ups=[[["ISIN","Scrip Name","Current Qty","Free Qty","Freeze Qty","Pledge Qty","Rate","Valuation"],[inf,"INFOSYS LTD","50","30","0","20","1500","75000"]]];
  const kite=[[["Instrument","Qty.","Avg. cost","LTP","Invested","Cur. val"],["INFY","100","1400","1500","140000","150000"]]];
  const book=[[["symbol","isin","trade_date","exchange","segment","series","trade_type","auction","quantity","price","trade_id","order_id","order_execution_time"],["INFY",inf,"2024-01-05","NSE","EQ","EQ","buy","false","100","1400","1","2","x"],["NIFTYFUT","","2024-01-05","NSE","FO","","buy","false","50","21000","1","2","x"]]];
  const angel=[[["Scrip/Contract","Buy/Sell","Buy Price","Sell Price","Quantity","IPFT Charges","Segment","Date"],["INFOSYS LTD","Buy","1400","0","100","0","Equity","05-01-2024"],["INFOSYS LTD","Sell","0","1500","20","0","Equity","05-06-2024"]]];
  const dhan=[[["Date","Scrip Name","Buy Qty.","Buy Value","Sell Qty.","Sell Value","Oth. Charges"],["05-01-2024","INFOSYS LTD","100","140000","20","30000","0"]]];'''


def test_every_broker_file_counts_each_share_once():
    got = core(BROKERS + '''return {console:now(console_),day:R.table(console_).to,upstox:now(ups),kite:now(kite),book:now(book),fo:R.table(book).rows.length,angel:now(angel).slice(0,2),dhan:now(dhan).slice(0,2),
      same:now(console_,kite),two:now(console_,ups),mixed:now(book,ups),pair:now(book,console_)}''')
    assert got["console"] == [100, 1500, 140000, 100] and got["day"] == "2026-12-24"    # three sheets, one holding, pledged shares in
    assert got["upstox"] == [50, 1500, 0, 50]                                            # all of them, not the free ones
    assert got["kite"][0] == 100 and got["book"][0] == 100 and got["fo"] == 1            # a future is not a share
    assert got["angel"] == [80, 1500] and got["dhan"] == [80, 1500]
    assert got["same"][0] == 100                                                         # Kite and Console are one account
    assert got["two"][0] == 150 and got["mixed"] == [150, 1500, 0, 50]                   # two brokers add up
    assert got["pair"] == [100, 1500, 140000, 0]                                         # one broker's trades explain its holdings


def test_a_lost_line_does_not_spoil_the_fund():
    """one entry unreadable: the printed balance puts its units back, and the fund keeps its dates"""
    got = core('''const L=["01-Jan-1990 To 24-Dec-2026","Folio No: 1 / 0","MEERA TESTWALA","PPFG-Parag Parikh Flexi Cap Fund - ISIN: INF879O01019 Registrar : CAMS","Opening Unit Balance: 0.000",
      "05-Jan-2020 Purchase 1,000.00 100.000 10.0000 100.000","05-Feb-2020 smudged","05-Mar-2020 Purchase 1,000.00 80.000 12.5000 270.000","Closing Unit Balance: 270.000 NAV on 24-Dec-2026: INR 20.0000 Market Value on 24-Dec-2026: INR 5,400.00"];
      const r=R.cas(L.map((s,i)=>({s,page:1,y:700-i*12,it:[{s,x:20,y:700-i*12,w:300}]}))),s=all(D.files(r,''))[0].s;return [r.bad,s.u,s.net,s.loose,s.tx.length]''')
    assert got == [1, 270, 270, 0, 3]


def test_nps_is_counted_by_its_own_rows_only(tmp_path):
    """a CDSL statement says NPS on its first page and then prints the value of everything: that is not an NPS account"""
    folios = [(FLEXI, "Parag Parikh Flexi Cap Fund - Regular Plan", "1234567", 20104.921, 40.0, 86.98)]
    depository(tmp_path / "a.pdf", "PAN", "MEERA TESTWALA", SHARES, [], folios, cdsl=True)
    assert "nps" not in read(tmp_path / "a.pdf", "PAN")["read"]
    depository(tmp_path / "b.pdf", "PAN", "MEERA TESTWALA", SHARES, [], folios, cdsl=True, nps=[("SBI PENSION FUND", "SBI PENSION FUNDS LIMITED", 1000.5, 45.1234), ("SBI PENSION FUND", "SBI PENSION FUNDS LIMITED", 500.25, 30.5)])
    r = read(tmp_path / "b.pdf", "PAN")["read"]
    assert r["nps"] == pytest.approx(1000.5 * 45.1234 + 500.25 * 30.5, abs=.01) and r["agrees"]


def test_many_files_never_make_a_wrong_total():
    """six hundred made-up families: yearly trades files, old and new statements, two brokers, splits, a bonus, an ISIN that changed, things redeemed in between, in any order.
    The list must be exactly what their trades leave"""
    r = subprocess.run(["node", str(HERE / "join_cases.mjs"), "600"], capture_output=True, text=True, timeout=120)
    got = json.loads(r.stdout)
    assert got["cases"] == 600 and got["bad"] == 0, got["first"]


JOIN = '''const P={day:"2026-12-24",from:"2018-01-01",px:{INE669C01036:890.7,INE009A01021:1083.5,INE205A01025:222},was:{INF732E01011:"INF204KB14I2"},acts:{INE669C01036:[["2026-11-30",2,2]],INF204KB14I2:[["2019-12-19",10]]},stop:{INE205A01025:["2026-04-30"]}};
  const r=(isin,u,p,o)=>({isin,name:isin,fo:"",ac:"",u,p,v:u*p,c:0,day:"",tx:[],...o}),dep=(day,rows,o)=>({kind:"dep",all:true,acs:[],day,rows:rows.map(x=>({...x,day})),...o}),cas=(day,rows,o)=>({kind:"cas",day,rows:rows.map(x=>({...x,day})),...o}),
  book=(rows,b)=>({kind:"book",broker:b||"z",day:"",rows}),hold=(rows,o)=>({kind:"hold",broker:"z",day:"",at:"2026-12-28",rows,...o}),F="INF879O01019",T="INE669C01036",I="INE009A01021",N="INF204KB14I2",u=(...f)=>all(f,P).map(x=>[x.isin,x.s.u]);'''


def test_the_cases_that_went_wrong_once():
    got = core(JOIN + '''const sip=[["2025-01-01",5,1000,""],["2026-12-05",5,100,""]],V="INE205A01025";return {
      bonusday:u(dep("2026-11-30",[r(T,1000,950.5)])), before:u(dep("2026-11-27",[r(T,1000,1800)])), after:u(dep("2026-12-01",[r(T,2000,900)])),
      two:u(dep("2026-11-30",[r(F,1000,87),r(F,1000,87,{fo:"11",fund:1})])), demat:u(dep("2026-11-30",[r(F,1000,87)]),cas("2026-12-24",[r(F,1100,87,{fo:"9",dm:1,tx:sip})])),
      folios:u(cas("2026-11-30",[r(F,100,90,{fo:"1"})]),cas("2026-11-30",[r(F,200,90,{fo:"2"})])), accounts:u(dep("2026-11-30",[r(I,100,1,{ac:"1"})],{all:false}),dep("2026-11-30",[r(I,60,1,{ac:"2"})],{all:false})),
      gone:u(dep("2026-10-31",[r(I,100,1000),r(T,1,1)]),dep("2026-11-30",[r(T,1,1)])).filter(x=>x[0]===I), unread:u(dep("2026-10-31",[r(I,100,1000),r(T,1,1)]),dep("2026-11-30",[r(T,1,1)],{full:false})).filter(x=>x[0]===I),
      etf:u(dep("2026-11-30",[r(N,1000,300)]),book([r("INF732E01011",0,0,{tx:[["2019-06-03",120000,100,""]]})])), sold:u(book([r(I,0,0,{tx:[["2023-05-01",1000,100,""]]})]),book([r(I,0,0,{tx:[["2024-05-01",-1500,-100,""]]})])),
      since:u(dep("2026-11-30",[r(I,100,1000)]),book([r(I,0,0,{tx:[["2024-05-01",1000,100,""],["2026-12-10",-600,-60,""]]})])),
      stop:(s=>[s.p,!!s.q,s.stop])(all([dep("2026-03-31",[r(V,100,700)])],P)[0].s), apart:all([book([r(V,0,0,{tx:[["2025-06-10",45000,100,""]]})])],P)[0].s.apart}''')
    T, F, I, N = "INE669C01036", "INF879O01019", "INE009A01021", "INF204KB14I2"
    assert got["bonusday"] == got["before"] == got["after"] == [[T, 2000]]
    assert got["two"] == [[F, 2000]] and got["demat"] == [[F, 1100]] and got["folios"] == [[F, 300]] and got["accounts"] == [[I, 160]]
    assert got["gone"] == [[I, 0]] and got["unread"] == [[I, 100]] and got["etf"] == [[N, 1000]] and got["sold"] == [[I, 0]] and got["since"] == [[I, 40]]
    assert got["stop"] == [700, False, True] and got["apart"] == "2026-04-30"


def test_one_person_written_two_ways():
    got = core('''return [["RAHUL K SHARMA","Rahul Kumar Sharma"],["R K SHARMA","RAHUL SHARMA"],["Mr RAHUL SHARMA","RAHUL KUMAR SHARMA"],["PRIYA SHAH","PRIYA MEHTA"],["ANIL SHAH","ASHA SHAH"],["A","A B"]].map(p=>D.same(...p))''')
    assert got == [True, True, True, False, False, False]


def test_an_index_fund_is_level_with_its_index():
    """money that went in on the worst day of a month: the index gets it that day, not at the month's average"""
    got = core('''const n=24,now=23.8,ix=Array.from({length:n+1},(_,t)=>t<5?100:t===5?80:90+t),p=ix.map(x=>x/5),day=.8*T.on(p,5.72,n,now),h=T.real({u:1000/day,p:p[n],day:"2009-12-24",cost:0,loose:0,tx:[["2008-06-22",1000,1000/day,""]]},p,n,now);
      return [T.sum(T.units(h,ix,n,now,true))*ix[n]/h.now,T.sum(T.units(h,ix,n,now,false))*ix[n]/h.now]''')
    assert got[0] == pytest.approx(1, rel=.002) and got[1] == pytest.approx(.8, rel=.01)


# ---------------------------------------------------------------- the traps in a depository's statement
INFY, HDFC, REL = "INE009A01021", "INE040A01034", "INE002A01018"
ONE, TWO, NSDL = ("12000001", "00000001"), ("12000002", "00000002"), ("IN300000", "10000001")
MENU = [(20, "Demat Accounts"), (120, "Mutual Fund Folios"), (220, "NPS")]
HOLD, MOVES = [(20, "HOLDING STATEMENT AS ON 30-11-2026")], [(20, "STATEMENT OF TRANSACTIONS FOR THE PERIOD FROM 01-11-2026 TO 30-11-2026")]
UNITS = [(20, "MUTUAL FUND UNITS HELD AS ON 30-11-2026")]
FOLIOS = [[(20, "Mutual Fund Folios (F)")], [(20, "ISIN"), (82, "ISIN Description"), (167, "Folio No."), (236, "No. of\nUnits"), (298, "Average\nCost"), (361, "Total Cost"), (426, "Current NAV"), (484, "Current Value"), (555, "Unrealised\nProfit/(Loss)")]]
BONDS = [[(20, "Corporate Bonds (C)")], [(20, "ISIN"), (85, "Company Name"), (186, "Coupon Rate\nFrequency"), (250, "Maturity Date"), (354, "No. of Bonds"), (442, "Face Value"), (520, "Value in")]]


def isin(body):
    d = "".join(str(int(c, 36)) for c in body + "0")
    return body + str(-sum(sum(divmod(int(x) * (1 + i % 2), 10)) for i, x in enumerate(reversed(d))) % 10)


def cover(total, *lines, cdsl=True):
    """the two pages every depository statement opens with"""
    said = [[(400, "Grand Total"), (520, inr(total))]] if total else []
    return [[(200, "Central Depository Services (India) Limited" if cdsl else "NSDL Consolidated Account Statement")], [(60, "Statement for the period from 01-11-2026 to 30-11-2026")]], [
        [(20, "In the single name of")], [(20, "MEERA TESTWALA (PAN:ABXXXXXX4F)")], *[[(20, a), (150, b), (520, inr(v))] for a, b, v in lines], *said]


def account(who):
    if who[0].startswith("IN"):
        return [(20, "NSDL Demat Account"), (200, f"DP ID:{who[0]} Client ID:{who[1]}"), (400, "ACCOUNT HOLDER")]
    return [(20, f"DP Name : SOME BROKER LIMITED BO ID : {who[0]}{who[1]}")]


def share(i, name, u, price, frozen=0, pledged=0, value=None):
    qty = lambda q: inr(q, 3) if q else "--"
    return [28, (20, i), (85, name), (230, inr(u, 3)), (275, qty(frozen)), (320, qty(pledged)), (365, "--"), (410, inr(u - frozen - pledged, 3)), (460, inr(price) if price else "--"), (520, value or (inr(u * price) if price else "--"))]


def folio(i, name, no, u, avg, nav, value=None):
    cost = u * avg
    return [30, (20, i + "\nNOT AVAILABLE"), (82, name), (167, no), (236, inr(u, 3)), (298, inr(avg, 4)), (361, inr(cost)), (426, inr(nav, 4)), (484, value or inr(u * nav)), (555, inr(abs(u * nav - cost)))]


def unit(i, name, no, u, nav, cost, value=None):
    return [24, (20, name), *([(140, i)] if i else []), (200, no), (250, "ARN-1"), (290, inr(u, 3)), (340, inr(nav, 4)), (400, inr(cost)), (460, value or inr(u * nav))]


def shown(tmp_path, *pages):
    sheet(tmp_path / "x.pdf", *pages)
    return read(tmp_path / "x.pdf")["read"]


def test_the_total_is_held_against_the_whole_and_never_a_part(tmp_path):
    """pension money the reader does not know, under a Grand Total: our total equals one account's line and must not be called right"""
    r = shown(tmp_path, *cover(650000, ("NSDL Demat Account", "B DP ID:IN300000 Client ID:10000001", 150000), ("National Pension System", "1 PRAN", 500000), cdsl=False),
              [account(NSDL), [(20, "Equity Shares")], [(20, INFY), (85, "INFOSYS LIMITED"), (230, "5.00"), (310, "100"), (400, "1,500.00"), (520, "1,50,000.00")], [(20, "Sub Total"), (520, "1,50,000.00")]])
    assert (r["total"], r["said"], r["agrees"], r["short"]) == (150000, 650000, False, 500000)
    body = [account(ONE), HOLD, share(INFY, "INFOSYS LIMITED", 100, 1500), [(20, "Grand Total"), (520, "1,50,000.00")]]
    r = shown(tmp_path, *cover(0), body)
    assert (r["said"], r["agrees"], r["short"]) == (0, False, 0), "a total under one table is a sub total, whatever it is called"
    first, second = cover(0)
    for words, said in (("Consolidated Portfolio Value ` 1,50,000.50 as on 30-11-2026", 150000.5), ("Total Portfolio Valuation 1,50,000.00", 150000), ("Portfolio Value ` 1,50,000.00", 150000), ("NPS Portfolio Value ` 1,50,000.00", 0)):
        r = shown(tmp_path, first, [*second, [(20, words)]], body)
        assert (r["said"], r["agrees"]) == (said, said > 0), words
    r = shown(tmp_path, first, [*second, [(20, "Consolidated Portfolio Valuation for Year 2026")], [(20, "OCT 2026"), (200, "1,40,000.00"), (300, "100.00")], [(20, "NOV 2026"), (200, "1,50,000.00"), (300, "10,000.00")]], body)
    assert r["said"] == 150000 and r["agrees"], "the row of the statement's own month"


def test_cost_is_never_the_value(tmp_path):
    bad, off = isin("INF179K0ZZ1"), isin("INF179K0ZZ2")
    r = shown(tmp_path, *cover(87000 + 79000, ("Mutual Fund Folios", "3 Folios", 166000), cdsl=False),
              [*FOLIOS, folio(FLEXI, "Parag Parikh Flexi\nCap Fund", "0001234567/0", 1000, 40, 87), folio(bad, "Some Credit Risk Fund\nSegregated Portfolio 1", "7654321", 50000, 10, 0), folio(off, "Some Other Fund", "7654322", 1000, 90, 80, "79,000.00")])
    assert [(h["name"], h["u"], h["v"], h["c"], h["fo"], h["ac"]) for h in r["held"]] == [("Parag Parikh Flexi Cap Fund", 1000, 87000, 40000, "1234567", ""), ("Some Other Fund", 1000, 79000, 90000, "7654322", "")]
    assert r["agrees"] and r["unread"] == r["none"] == ["Some Credit Risk Fund Segregated Portfolio 1"]


def test_seventeen_bonds_over_two_pages(tmp_path):
    """coupon, maturity, number of bonds, face value and value: no price is printed, and the coupon times the bonds may equal the face value"""
    rows = [[30, (20, isin(f"INE020B08{k:02d}")), (85, f"EXAMPLE BOND\nISSUER LIMITED\nSERIES {k}"), (186, "Once a year"), (222, "10.00"), (250, "05-Mar-2030"), (354, "100"), (442, "1,000.00"), (520, inr(105000 + k))] for k in range(17)]
    empty = [30, (20, isin("INE020B0899")), (85, "EMPTY BOND"), (222, "8.10"), (250, "05-Mar-2030"), (354, "10"), (442, "1,000.00"), (520, "--")]
    total = sum(105000 + k for k in range(17))
    r = shown(tmp_path, *cover(total, ("NSDL Demat Account", "B DP ID:IN300000 Client ID:10000001", total), cdsl=False), [account(NSDL), *BONDS, *rows[:9]], [BONDS[1], *rows[9:], empty])
    assert len(r["held"]) == 17 and r["agrees"] and r["none"] == ["EMPTY BOND"]
    assert [(h["name"], h["u"], h["v"], h["p"]) for h in r["held"][9:11]] == [("EXAMPLE BOND ISSUER LIMITED SERIES 9", 100, 105009, 1050.09), ("EXAMPLE BOND ISSUER LIMITED SERIES 10", 100, 105010, 1050.1)]


def test_a_fund_printed_without_its_isin(tmp_path):
    page = [UNITS, unit(FLEXI, "PP01 - Parag Parikh Flexi Cap", "1234567", 1000, 87, 40000), unit("", "HD01 - HDFC Flexi Cap", "7654321/12", 1000, 200, 90000)]
    r = shown(tmp_path, *cover(287000, ("Mutual Fund Folios", "2 Folios", 287000)), page)
    assert [(h["isin"], h["name"], h["v"], h["c"], h["fo"]) for h in r["held"]] == [(FLEXI, "Parag Parikh Flexi Cap", 87000, 40000, "1234567"), ("", "HDFC Flexi Cap", 200000, 90000, "7654321")] and r["agrees"]
    r = shown(tmp_path, *cover(287000, ("Mutual Fund Folios", "2 Folios", 287000)), [*page[:2], unit("", "HD01 - HDFC Flexi Cap", "7654321", 1000, 2, 90000, "2,00,000.00")])
    assert (r["unread"], r["none"], r["bad"], r["agrees"], r["short"]) == (["HDFC Flexi Cap"], [], 1, False, 200000)


def test_transactions_are_never_holdings(tmp_path):
    move = lambda i, n, *q: [20, (20, i), (85, n), (200, "05-11-2026"), *[(260 + 60 * k, f"{x}.000") for k, x in enumerate(q)]]
    about = [[(20, "Scheme Name : Parag Parikh Flexi Cap Fund"), (300, "Scheme Code : PP01")], [(20, "Folio No : 1234567"), (300, "KYC : YES")], [(20, "ISIN : " + FLEXI), (200, "UCC : 1234567"), (400, "RTA : CAMS")],
             [(20, "05-11-2026"), (100, "SIP Purchase"), (300, "5,000.00"), (360, "86.0000"), (420, "58.140")]]
    r = shown(tmp_path, *cover(277000, ("CDSL Demat Account", "B DP Id:12000001 Client Id:00000001", 190000), ("Mutual Fund Folios", "1 Folios", 87000)), [MENU, *about],
              [MENU, account(ONE), MOVES, move(INFY, "INFOSYS LIMITED", 2, 2, 0, 4), move(REL, "RELIANCE", 50, 0, 50, 0)], [MENU, account(ONE), move(HDFC, "HDFC BANK", 1, 1, 1, 1), move(REL, "RELIANCE", 2, 2, 0, 4), HOLD, share(INFY, "INFOSYS LIMITED", 100, 1500), share(HDFC, "HDFC BANK", 40, 1000)],
              [MENU, UNITS, unit(FLEXI, "PP01 - Parag Parikh Flexi Cap", "1234567", 1000, 87, 40000)],
              [MENU, MOVES, move(HDFC, "HDFC BANK", 50, 50, 0, 100)], [MENU, move(HDFC, "HDFC BANK", 2, 2, 0, 4), [(20, INFY), (85, "INFOSYS"), (260, "3"), (320, "3"), (380, "9")]])
    assert [(h["isin"], h["u"]) for h in r["held"]] == [(INFY, 100), (HDFC, 40), (FLEXI, 1000)]
    assert r["agrees"] and r["bad"] == 0 and r["unread"] == []


def test_each_row_knows_its_account(tmp_path):
    empty = ("12000003", "00000003")
    r = shown(tmp_path, *cover(345000, ("CDSL Demat Account", "A DP Id:12000001 Client Id:00000001", 195000), ("CDSL Demat Account", "B DP Id:12000002 Client Id:00000002", 150000), ("CDSL Demat Account", "C DP Id:12000003 Client Id:00000003", 0)),
              [[(120, "CONSOLIDATED ACCOUNT STATEMENT (CAS) FOR SECURITIES HELD IN DEMAT")], account(ONE), HOLD, share(INFY, "INFOSYS LIMITED", 100, 1500), share(HDFC, "HDFC BANK", 50, 900)], [account(TWO), HOLD, share(INFY, "INFOSYS LIMITED", 100, 1500)], [account(empty), [(20, "No holdings")]])
    assert [(h["isin"], h["ac"], h["folio"], h["fo"]) for h in r["held"]] == [(INFY, "".join(ONE), False, ""), (HDFC, "".join(ONE), False, ""), (INFY, "".join(TWO), False, "")]
    assert r["acs"] == ["".join(ONE), "".join(TWO), "".join(empty)] and r["all"] and r["agrees"]
    r = shown(tmp_path, [[(20, "SOME BROKER, a participant of CDSL")], [(20, "MEERA TESTWALA (PAN:ABXXXXXX4F)")], [(20, "NSDL Demat Account"), (300, "ACCOUNT HOLDERS")], [(20, "SOME BROKER")], [(20, "DP ID: IN300000 Client ID: 10000001")], [(20, "Equity Shares")], share(INFY, "INFOSYS LIMITED", 1, 1500)])
    assert r["acs"] == ["".join(NSDL)] == [r["held"][0]["ac"]] and not r["all"], "one broker's own statement speaks for one account"


def test_rows_that_break_the_pattern(tmp_path):
    """names of three lines, pledged and frozen shares, a zero balance, a share with no price, a fund for the few, a table over a page"""
    aif, gold, right = isin("INF0XYZ0101"), "IN0020200062", isin("INE002A2001")
    rows = [share(INFY, "INFOSYS LIMITED\nLONG NAME OF\nTHREE LINES", 500, 1500, pledged=400), share(HDFC, "HDFC BANK LIMITED", 100, 900, frozen=60), share(gold, "SOVEREIGN GOLD BONDS\n2.50% JUN\n2028", 40, 12000)]
    more = [share(aif, "SOME ALTERNATIVE FUND\nCATEGORY II CLASS A", 1200.5, 1034.55), share(isin("INE020B08Z1"), "ZERO LTD", 0, 100, value="0.00"),
            [28, (20, right), (85, "RIGHTS NOT TAKEN"), *[(x, "--") for x in (230, 275, 320, 365, 410)], (460, "6.29"), (520, "0.00")], share(REL, "UNPRICED LTD", 100, 0)]
    total = 750000 + 90000 + 480000 + 1241977.27
    r = shown(tmp_path, *cover(total, ("CDSL Demat Account", "B DP Id:12000001 Client Id:00000001", total)), [MENU, account(ONE), HOLD, *rows], [MENU, *more])
    assert [(h["name"], h["u"], h["p"]) for h in r["held"]] == [("INFOSYS LIMITED LONG NAME OF THREE LINES", 500, 1500), ("HDFC BANK LIMITED", 100, 900), ("SOVEREIGN GOLD BONDS 2.50% JUN 2028", 40, 12000), ("SOME ALTERNATIVE FUND CATEGORY II CLASS A", 1200.5, 1034.55)]
    assert r["agrees"] and r["unread"] == r["none"] == ["UNPRICED LTD"] and {h["ac"] for h in r["held"]} == {"".join(ONE)}


def test_a_fund_statement_says_where_its_units_sit(tmp_path):
    f = funds()
    f[0]["name"] += " (Demat)"
    f[2]["name"] += " (Non-Demat)"
    held = cams(tmp_path / "c.pdf", "secret", "MEERA TESTWALA", f)
    r = read(tmp_path / "c.pdf", "secret")["read"]
    assert [(x["fo"], x["dm"]) for x in r["funds"]] == [("1234567", 1), ("7654321", 0), ("40123456789", 0), ("999", 0)]
    assert not any("emat" in x["name"] for x in r["funds"]) and r["said"] == pytest.approx(sum(h[2] for h in held), abs=.01)


def test_two_figures_that_touch_are_two(tmp_path):
    """a wide value runs into the gain beside it; the yearly return in the last column must not be taken for the value"""
    row = folio(FLEXI, "Parag Parikh Flexi Cap Fund", "1234567", 1000, 38, 86.98)
    row = [*row[:-2], (484, "86,980.0048,980.00"), (560, "128.89")]
    r = shown(tmp_path, *cover(86980, ("Mutual Fund Folios", "1 Folios", 86980), cdsl=False), [*FOLIOS, row])
    assert [(h["u"], h["v"], h["c"]) for h in r["held"]] == [(1000, 86980, 38000)] and r["agrees"]
