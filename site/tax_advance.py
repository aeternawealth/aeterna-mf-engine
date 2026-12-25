"""Advance tax calculator: /income-tax/advance-tax-calculator/ (tax year 2026-27).

The year's tax comes from the full engine (site/tax_engine.js, txBoth); the instalments and interest from txAdvance in
the same file, tested in tests/test_tax_engine.py. No section numbers are shown: the new Act's numbers go up only from the
tax department's official mapping.
"""
import json

FY, CHECKED = "2026-27", "25 December 2026"
DUE = [("2026-06-15", "15 June 2026", 15), ("2026-09-15", "15 September 2026", 45), ("2026-12-15", "15 December 2026", 75), ("2027-03-15", "15 March 2027", 100)]

FAQ = [
    ("Who has to pay advance tax?",
     "Anyone whose tax for the year, after TDS and TCS, comes to ₹10,000 or more: salaried people with rent, interest, capital gains "
     "or freelance income that TDS does not cover, professionals, business owners, investors and NRIs with Indian income. "
     "Residents aged 60 or more with no business or professional income are exempt."),
    ("What are the due dates for tax year 2026-27?",
     "15 June 2026 (15% of the year's tax), 15 September 2026 (45%), 15 December 2026 (75%) and 15 March 2027 (100%). The percentages are "
     "cumulative: by each date, that share of the year's tax should have been paid in total."),
    ("What if I pay late or too little?",
     "Interest of 1% a month on the shortfall. For each of the first three instalments it runs for 3 months, and for the March "
     "instalment 1 month. There is no interest for June if you paid at least 12% of the year's tax, or for September if you paid at least "
     "36%. If less than 90% is paid by 31 March, a further 1% a month runs from April on the unpaid tax until you pay it."),
    ("I have a presumptive business or profession. When do I pay?",
     "If you declare income on a presumptive basis (a share of turnover or receipts), the whole advance tax is due in one instalment "
     "by 15 March 2027. Paying earlier is allowed."),
    ("What if I redeem funds or shares during the year?",
     "Capital gains and dividends often cannot be estimated in advance. If one arises after an instalment date, no interest is charged for the "
     "earlier instalments as long as the tax on it is paid in the instalments that remain, or by 31 March if it comes after 15 March."),
    ("My employer deducts TDS. Do I still need to pay?",
     "Only if TDS falls short of your total tax by ₹10,000 or more, which usually happens when you have rent, interest, capital gains or "
     "other income besides salary. Enter that income and your expected TDS above to see."),
    ("How do I pay advance tax?",
     "Online on the income tax e-filing portal, through e-Pay Tax, choosing 'Advance tax' as the type of payment and tax year 2026-27, "
     "by net banking, UPI, card or at a bank. Keep the challan receipt; you enter it in your return."),
]

FIELDS_X = [  # advance-tax inputs, shown above the income form
    ("axRegime", "Regime you will file under", [("lower", "Whichever is lower"), ("new", "New regime"), ("old", "Old regime")]),
    ("axSal", "Does your employer deduct tax from your salary?", [("1", "Yes: count it as paid"), ("0", "No")]),
    ("axTDS", "Other TDS and TCS for the year (bank interest, rent, property sale and so on)", 0),
    ("axPres", "Business or profession on a presumptive basis?", [("0", "No"), ("1", "Yes (pay it all by 15 March)")]),
    ("axP0", "Advance tax paid up to 15 June 2026", 0),
    ("axP1", "Paid 16 June to 15 September", 0),
    ("axP2", "Paid 16 September to 15 December", 0),
    ("axP3", "Paid 16 December to 15 March", 0),
    ("axP4", "Paid 16 to 31 March", 0),
    ("axG1", "Of the year’s capital gains, dividends and winnings: how much came 16 June to 15 September?", 0),
    ("axG2", "How much came 16 September to 15 December?", 0),
    ("axG3", "How much came 16 December to 15 March?", 0),
    ("axG4", "How much came 16 to 31 March?", 0),
    ("axMon", "If anything is left after March, when will you pay it?", [("4", "With the return, by 31 July 2027"), ("1", "In April 2027"), ("2", "In May 2027"), ("3", "In June 2027")]),
]

JS = r"""
const $=s=>document.querySelector(s),inr=v=>'₹'+Math.round(Math.max(0,v||0)).toLocaleString('en-IN');
const IDS=__IDS__,DUE=__DUE__;
function val(i){const el=$('#'+i);return !el?0:el.tagName==='SELECT'?el.value:+el.value||0}
function read(){const p={};for(const i of IDS)p[i]=val(i);p.resident=p.resident!=='0';p.metro=p.metro==='1';p.parentsSenior=p.parentsSenior==='1';return p}
function run(){const p=read(),{N,O}=txBoth(p),reg=val('axRegime'),R=reg==='old'?O:reg==='new'?N:(O.payable<N.payable?O:N);
 const S={};for(const i of ['age','resident','salary','basic','hraRecd','rent','metro','profTax','employerNPS','selfInterest','c80','nps1b','d80self','d80parents','parentsSenior','e80','g80','u80','otherDed'])S[i]=p[i];
 const salTDS=val('axSal')==='1'&&+p.salary>0?txCompute(S,R===N?'new':'old').payable:0;
 const tax=R.payable,T=Math.max(0,tax-salTDS-val('axTDS')),pres=val('axPres')==='1',exempt=p.resident&&p.age!=='<60'&&!(+p.business>0);
 const paid=[0,1,2,3,4].map(i=>Math.max(0,+val('axP'+i)||0)),months=+val('axMon');
 // tax on gains, dividends and winnings (s.425(4)): the tax they add, split by when they came; whatever is not dated counts as before 15 June
 const GF=['stcg111A','ltcg112A','ltcgOther','stcgSlab','vda','lottery','dividends'],G=GF.reduce((a,i)=>a+Math.max(0,+p[i]||0),0),P0={...p};GF.forEach(i=>P0[i]=0);
 const gTax=G?Math.min(T,Math.max(0,tax-txCompute(P0,R===N?'new':'old').payable)):0,came=[1,2,3,4].map(i=>Math.max(0,+val('axG'+i)||0)),dated=came.reduce((a,b)=>a+b,0),per=G?gTax/Math.max(G,dated):0;
 const gains=[Math.max(0,G-dated)*per,...came.map(v=>v*per)],opt={presumptive:pres,exempt,months,gains};
 const A=txAdvance(T,paid,opt);
 const today=new Date().toISOString().slice(0,10);let k=DUE.findIndex(d=>today<=d[0]);if(pres&&k>=0)k=3;
 // interest already run up: past windows as entered, the rest paid on time
 let fill=paid.slice();if(k>=0)for(let i=k;i<4;i++){const need=A.plan[i]-fill.slice(0,i+1).reduce((a,b)=>a+b,0);if(need>0)fill[i]+=need}
 if(k>=0)fill[4]+=Math.max(0,T-fill.reduce((a,b)=>a+b,0)); // the rest, on gains after 15 March, by 31 March
 const B=txAdvance(T,fill,opt),Z=txAdvance(T,paid.map((v,i)=>k<0||i<k?v:(i===k?v:0)),opt);
 const regName=R===N?'new':'old';
 let head;
 if(!A.liable)head=`<div><span>Tax for the year (${regName} regime)</span><b>${inr(tax)}</b></div><div><span>After TDS and TCS</span><b>${inr(T)}</b></div><div><span>Advance tax</span><b>Nothing due</b></div>`;
 else{const nx=k<0?null:Math.max(0,A.plan[k]-A.cum[k]);
  head=`<div><span>Tax for the year (${regName} regime)</span><b>${inr(tax)}</b></div><div><span>Advance tax for the year, after TDS${salTDS?' (salary TDS '+inr(salTDS)+')':''}</span><b>${inr(T)}</b></div>`+
   (k<0?`<div><span>All instalments are past</span><b>${inr(Math.max(0,T-A.cum[4]))} left</b></div>`:`<div><span>Pay by ${DUE[k][1]}</span><b>${inr(nx)}</b></div>`)}
 $('#axOut').innerHTML=head;
 let note='';
 if(exempt&&T>=10000)note='You are a resident aged 60 or more with no business income, so you need not pay advance tax. Pay the tax before you file your return.';
 else if(!A.liable)note=T>0?`Your tax after TDS is under ₹10,000, so no advance tax is due. Pay ${inr(T)} before you file your return.`:'TDS covers your tax: nothing more to pay.';
 $('#axNote').innerHTML=note;
 $('#axTbl').hidden=$('#axInt').hidden=!A.liable;$('#axNote').hidden=!note;
 if(!A.liable)return
 const rows=DUE.map((d,i)=>{const pc=pres?(i<3?0:100):d[2],left=Math.max(0,A.plan[i]-A.cum[i]);
  return `<tr${i===k?' class="now"':''}><td class="l">${d[1].replace(/(\d+) (\w{3})\w* (20\d\d)/,'$1 $2 $3')}<small>${pc}% of the tax${i===k?', next':''}</small></td><td class="num">${inr(A.plan[i])}</td><td class="num">${inr(A.cum[i])}</td><td class="num">${inr(left)}</td></tr>`}).join('');
 $('#axTbl').innerHTML=`<table><thead><tr><th class="l">Due date</th><th>Due</th><th>Paid</th><th>Short</th></tr></thead><tbody>${rows}</tbody></table>`;
 const I=[];
 if(B.interest>0)I.push(`Interest already owed for missed instalments, even if you pay the rest on time: <b>${inr(B.interest)}</b>. It is paid with the balance tax.`);
 else I.push('No interest so far: you are on time.');
 if(k>=0&&Z.interest>B.interest)I.push(`If you pay nothing more until you file in July, interest would come to about <b>${inr(Z.interest)}</b>.`);
 if(A.interest>0&&k<0)I.push(`Interest on what you have entered: <b>${inr(A.interest)}</b>.`);
 if(k>=0&&T-A.plan[3]>1&&T>A.cum[4])I.push(`Pay <b>${inr(Math.min(T-A.plan[3],T-A.cum[4]))}</b> more by 31 March 2027, on the income that came after 15 March.`);
 if(G&&!dated&&(B.interest>0||A.interest>0))I.push('Your gains and dividends are counted as if they came before 15 June. Enter when they came: no interest is charged for the dates before that, if the tax on them is then paid on time.');
 $('#axInt').innerHTML=I.map(t=>`<p>${t}</p>`).join('');}
document.querySelectorAll('#axForm input,#axForm select').forEach(el=>el.addEventListener('input',run));run();
"""


def advance_page(B, urls, v):
    import tax_pages as TP
    from company import opening, put, tab
    from records import sect
    e = B.e

    def xin(f):
        i, label, d = f
        if isinstance(d, list):
            return f"<label class='field'><span>{e(label)}</span><select id='{i}'>" + "".join(f"<option value='{k}'>{e(t)}</option>" for k, t in d) + "</select></label>"
        return f"<label class='field'><span>{e(label)}</span><input type='number' inputmode='numeric' id='{i}' min='0' step='1000' value='{d}'></label>"

    js = JS.replace("__IDS__", json.dumps([f[0] for f in TP.FIELDS])).replace("__DUE__", json.dumps([[a, b, c] for a, b, c in DUE])).replace("__FY__", FY)
    path = "/income-tax/advance-tax-calculator/"
    desc = (f"Free advance tax calculator for tax year {FY}: your tax in either regime, the instalments due on 15 June, 15 September, "
            "15 December and 15 March, what to pay next, and the interest if you are late.")
    body = opening("How much advance tax, and by when?", "Enter the year’s income and what you have paid so far. You see what to pay next, by which date, and any interest.", (TP.HOME_,))
    body += f"""<div class="wrap"><div class="tool" id="axForm"><div><details class='grpd' open><summary>Advance tax</summary><div class='stack'>{''.join(xin(f) for f in FIELDS_X)}</div></details>{TP._form(B)}</div>
<div class="stack stay"><div class="out" id="axOut"></div><p id="axNote"></p><div class="tablewrap" id="axTbl" tabindex="0"></div><div class="tx" id="axInt"></div></div></div>
<noscript><p class="note">This calculator needs JavaScript; the rules below show the method.</p></noscript></div>"""
    body += sect("The four dates", tab(("Pay by", "Share of the year’s tax, in all"), [(b, f"{c}%") for _, b, c in DUE]).replace("rt words", "rt fig"),
                 note="On a presumptive basis, all of it by 15 March 2027. Residents aged 60 or more with no business income do not pay advance tax.")
    body += sect("How it is worked out", '<ol class="st"><li>Your tax for the year in the regime you choose, as in the <a href="/income-tax/calculator/">income tax calculator</a>.</li>'
                 "<li>TDS and TCS come off. If your employer deducts tax, the tax on your salary alone counts as paid. If ₹10,000 or more is left, advance tax applies.</li>"
                 "<li>What you have paid is compared with what was due by each date. Tax on a gain, dividend or winning that came after a date is left out of that date.</li>"
                 "<li>Interest is 1% a month on what is short: three months for each of the June, September and December dates, one for March. Nothing for June if 12% was paid, or for September if 36%. If less than 90% is paid by 31 March, 1% a month runs from April until it is paid.</li></ol>",
                 note=f"Under the Income-tax Act, 2025, checked {CHECKED}.")
    body += sect("Questions people ask", TP.qa(B, FAQ))
    body += f'<script src="/assets/tax-engine.js?v={v}"></script><script>{js}</script>'
    put(B, urls, path, f"Advance tax calculator {FY}: dates, instalments, interest", desc, body, "Advance tax calculator", "0.9", (TP.HOME_,), (TP.app_ld(B, f"Advance tax calculator {FY}", path, desc),))
