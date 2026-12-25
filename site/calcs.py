"""The four calculators kept (Jan 2027): inputs, live script, method, worked example and questions. The maths is in
site/calc.js (tested by tests/calculators.test.mjs); site/company.py lays out the pages."""


def fld(i, label, v, lo, hi, step):
    return (f'<label class="field"><span>{label}</span><span class="slide"><input type="range" id="{i}R" min="{lo}" max="{hi}" step="{step}" '
            f'value="{v}" aria-label="{label}"><input type="number" id="{i}" min="{lo}" max="{hi}" step="{step}" value="{v}" aria-label="{label}"></span></label>')


def sel(i, label, opts, cur):
    return (f'<label class="field"><span>{label}</span><select id="{i}">'
            + "".join(f'<option value="{k}"{" selected" if k == cur else ""}>{t}</option>' for k, t in opts) + "</select></label>")


def mr(r):
    return (1 + r / 100) ** (1 / 12) - 1


def py_sip(m, yrs, r, step=0):
    rm, bal, inv, amt, rows = mr(r), 0.0, 0.0, m, []
    for mo in range(1, yrs * 12 + 1):
        bal = (bal + amt) * (1 + rm)
        inv += amt
        if mo % 12 == 0:
            rows.append((mo // 12, inv, bal))
            amt *= 1 + step / 100
    return rows


def py_emi(P, rate, yrs):
    i, n = rate / 1200, yrs * 12
    return P * i * (1 + i) ** n / ((1 + i) ** n - 1)


def lakh(x):
    return f"₹{x / 1e7:.2f} crore" if abs(x) >= 1e7 else f"₹{x / 1e5:.2f} lakh" if abs(x) >= 1e5 else f"₹{x:,.0f}"


JS_RT = r"""
const $=s=>document.querySelector(s);
const inr=v=>v==null||!isFinite(v)?'–':'₹'+Math.round(v).toLocaleString('en-IN');
const inrS=v=>{if(v==null||!isFinite(v))return'–';const a=Math.abs(v);return a>=1e7?'₹'+(v/1e7).toFixed(2)+' cr':a>=1e5?'₹'+(v/1e5).toFixed(2)+' lakh':inr(v)};
const val=id=>+($('#'+id)?.value||0);
let cFirst=true;
function chart(c){const el=$('#cChart');if(!el)return;if(!c){el.hidden=true;return}el.hidden=false;
 if(c.split){const tot=c.split.reduce((a,x)=>a+Math.max(0,x[1]),0)||1;el.innerHTML=`<div class="cc-split">${c.split.map(([n,v,col])=>`<i style="width:${(Math.max(0,v)/tot*100).toFixed(2)}%;background:${col}"></i>`).join('')}</div><div class="cc-key">${c.split.map(([n,v,col])=>`<span><i style="background:${col}"></i>${n} <b>${inrS(v)}</b></span>`).join('')}</div>`;return}
 const W=Math.max(300,Math.min(640,el.clientWidth||640)),H=W<480?220:250,L=6,R=6,T=14,B=26,n=c.labels.length,mx=Math.max(1,...c.series.flatMap(s=>s.v)),x=i=>L+(n>1?i/(n-1):.5)*(W-L-R),y=v=>T+(H-T-B)*(1-Math.max(0,v)/mx);
 const line=s=>s.v.map((v,i)=>(i?'L':'M')+x(i).toFixed(1)+' '+y(v).toFixed(1)).join(' ');
 const ticks=[0,Math.floor((n-1)/2),n-1].filter((v,i,a)=>a.indexOf(v)===i);
 el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${c.title||'Chart'}">${[.25,.5,.75,1].map(f=>`<line x1="${L}" x2="${W-R}" y1="${y(mx*f)}" y2="${y(mx*f)}" stroke="var(--rule)" stroke-width="1"/>`).join('')}
 <path d="${line(c.series[0])} L${x(n-1)} ${H-B} L${x(0)} ${H-B} Z" fill="var(--teal)" opacity=".13"/>
 ${c.series.map(s=>`<path class="cc-line${cFirst?' draw':''}" pathLength="1" d="${line(s)}" fill="none" stroke="${s.c}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"${s.dash?' stroke-dasharray="5 5"':''}/>`).join('')}
 ${ticks.map(i=>`<text x="${x(i)}" y="${H-7}" text-anchor="${i===0?'start':i===n-1?'end':'middle'}" font-size="12" fill="var(--ink-3)">${c.labels[i]}</text>`).join('')}
 <line id="ccG" y1="${T}" y2="${H-B}" stroke="var(--ink-3)" stroke-width="1" visibility="hidden"/>${c.series.map((s,k)=>`<circle id="ccD${k}" r="4.5" fill="${s.c}" stroke="var(--surface)" stroke-width="1.5" visibility="hidden"/>`).join('')}
 <rect id="ccH" x="0" y="0" width="${W}" height="${H}" fill="transparent"/></svg><div class="cc-key" id="ccK"></div>`;
 const key=i=>{$('#ccK').innerHTML=`<span class="cc-at">${c.labels[i]}</span>`+c.series.map(s=>`<span><i style="background:${s.c}"></i>${s.n} <b>${inrS(s.v[i])}</b></span>`).join('')};key(n-1);
 const h=$('#ccH'),mv=e=>{const r=h.getBoundingClientRect(),i=Math.max(0,Math.min(n-1,Math.round(((e.clientX-r.left)/r.width*W-L)/(W-L-R)*(n-1))));key(i);const g=$('#ccG');g.setAttribute('x1',x(i));g.setAttribute('x2',x(i));g.setAttribute('visibility','visible');
  c.series.forEach((s,k)=>{const d=$('#ccD'+k);d.setAttribute('cx',x(i));d.setAttribute('cy',y(s.v[i]));d.setAttribute('visibility','visible')})};
 h.addEventListener('pointermove',mv);h.addEventListener('pointerdown',mv);h.addEventListener('pointerleave',()=>{key(n-1);$('#ccG').setAttribute('visibility','hidden');c.series.forEach((s,k)=>$('#ccD'+k).setAttribute('visibility','hidden'))});cFirst=false}
function out(pairs,text,head,rows,ch){chart(ch);$('#cOut').innerHTML=pairs.map(([k,v])=>`<div><span>${k}</span><b>${v}</b></div>`).join('');
 $('#cTbl').hidden=!head;$('#cTxt').textContent=text||'';$('#cTbl').innerHTML=head?`<table><thead><tr>${head.map((h,i)=>`<th${i?'':' class="l"'}>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map((c,i)=>`<td class="${i?'num':'l'}">${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`:''}
document.querySelectorAll('#calc input,#calc select').forEach(el=>{el.addEventListener('input',()=>{const id=el.id.replace(/R$/,''),p=el.id.endsWith('R')?$('#'+id):$('#'+id+'R');if(p&&p!==el)p.value=el.value;run()})});
"""

CALCS = [
    {"id": "sip", "name": "SIP calculator", "h1": "SIP calculator",
     "title": "SIP calculator: monthly SIP returns, with step-up | Aeterna Wealth",
     "desc": "Free SIP calculator for India: see what a monthly SIP grows to, with an optional yearly step-up, using monthly compounding at the equivalent of your yearly return. Includes a year-by-year table.",
     "intro": "Enter a monthly amount, a number of years and a return you want to assume. The calculator shows what the SIP could grow to and how much of that is your own money.",
     "inputs": lambda: fld("a", "Monthly SIP (₹)", 10000, 500, 500000, 500) + fld("y", "Years", 15, 1, 40, 1) + fld("r", "Assumed return a year (%)", 12, 1, 20, 0.5) + fld("s", "Step-up every year (%)", 0, 0, 25, 1),
     "js": "function run(){const r=CALC.sip(val('a'),Math.max(1,Math.round(val('y'))),val('r'),val('s'));out([['Money put in',inrS(r.inv)],['Estimated value',inrS(r.bal)],['Estimated gain',inrS(r.bal-r.inv)]],`A SIP of ${inr(val('a'))} a month for ${Math.round(val('y'))} years at ${val('r')}% a year could grow to about ${inrS(r.bal)}, of which ${inrS(r.inv)} is money you put in.`,['Year','Put in','Value'],r.rows.map(x=>[x.y,inrS(x.inv),inrS(x.val)]),{title:'SIP value by year',labels:r.rows.map(x=>'Year '+x.y),series:[{n:'Value',c:'var(--teal)',v:r.rows.map(x=>x.val)},{n:'Put in',c:'var(--brass)',v:r.rows.map(x=>x.inv),dash:1}]})}",
     "how": "Each instalment is invested at the start of the month and grows every month at the monthly equivalent of the yearly return: (1 + r)<sup>1/12</sup> − 1, so 12% a year is 0.949% a month, not 1%. For a fixed SIP this gives FV = P × [((1 + i)<sup>n</sup> − 1) / i] × (1 + i), where P is the monthly amount, i the monthly rate and n the number of months. A step-up raises the instalment once a year.",
     "example": lambda: (lambda rows: "<p>₹10,000 a month at an assumed 12% a year:</p><div class='tablewrap'><table><thead><tr><th class='l'>After</th><th>Put in</th><th>Value</th></tr></thead><tbody>"
                         + "".join(f"<tr><td class='l'>{y} years</td><td class='num'>{lakh(i)}</td><td class='num'>{lakh(v)}</td></tr>" for y, i, v in rows if y in (5, 10, 15, 20, 25)) + "</tbody></table></div>")(py_sip(10000, 25, 12)),
     "faq": [("How is SIP return calculated?", "With monthly compounding: each instalment grows every month at the monthly equivalent of the yearly return, (1 + r)^(1/12) − 1. A fixed SIP's value is P × [((1 + i)^n − 1) / i] × (1 + i)."),
             ("What return should I assume for an equity SIP?", "No return is guaranteed. As a reference from real data, a ₹10,000 monthly SIP over the last 10 years in the middle-ranked flexi cap fund grew at about 13% a year; large cap funds about 11%. Past returns may not repeat; a lower assumption is the safer plan."),
             ("What is a step-up SIP?", "A SIP whose instalment rises once a year, for example by 10%, usually in line with income. It shortens the time needed to reach a goal."),
             ("Is a SIP better than a lump sum?", "A lump sum invested at once grows for longer, so it often ends higher in rising markets. A SIP spreads the purchases over time, which lowers the risk of investing everything at a market high and suits monthly income.")],
     "app": "sip"},
    {"id": "goal", "name": "Goal planner", "h1": "Goal planner: SIP needed for a goal",
     "title": "Goal SIP calculator: monthly SIP needed for education, home or retirement | Aeterna Wealth",
     "desc": "Free goal calculator for India: the monthly SIP or lump sum you need for a goal such as a child's education, a home or retirement, after inflation and what you have already saved.",
     "intro": "Enter what the goal costs in today's money, when you need it, expected inflation and the return you assume.",
     "inputs": lambda: fld("t", "Goal cost today (₹)", 2500000, 100000, 500000000, 100000) + fld("y", "Years to the goal", 12, 1, 40, 1) + fld("i", "Inflation a year (%)", 7, 0, 15, 0.5) + fld("r", "Assumed return a year (%)", 11, 1, 20, 0.5) + fld("h", "Already saved for it (₹)", 0, 0, 100000000, 10000),
     "js": "function run(){const y=Math.max(1,Math.round(val('y'))),G=CALC.goal(val('t'),y,val('i'),val('r'),val('h'));out([['Goal cost then',inrS(G.fv)],['Monthly SIP needed',inr(G.sip)],['Or a lump sum today',inrS(G.lump)]],`At ${val('i')}% inflation, ${inrS(val('t'))} today will cost about ${inrS(G.fv)} in ${y} years. ${G.need>0?`After what you have saved, a SIP of about ${inr(G.sip)} a month at ${val('r')}% would cover it.`:'What you have already saved should cover it at that return.'}`,['Year','Goal cost by then','Your savings'],(()=>{const sp=G.sip>0?CALC.sip(G.sip,y,val('r'),0).rows:[];window._g=[...Array(y)].map((_,k)=>({y:k+1,cost:val('t')*Math.pow(1+val('i')/100,k+1),sav:CALC.lump(val('h'),k+1,val('r'))+(sp[k]?sp[k].val:0)}));return _g.map(x=>[x.y,inrS(x.cost),inrS(x.sav)])})(),{title:'Goal cost and your savings by year',labels:_g.map(x=>'Year '+x.y),series:[{n:'Your savings',c:'var(--teal)',v:_g.map(x=>x.sav)},{n:'Goal cost',c:'var(--brass)',v:_g.map(x=>x.cost),dash:1}]})}",
     "how": "The goal's cost grows by inflation every year. Money already saved grows at the assumed return. The monthly SIP is the amount that, invested at the start of each month at the monthly equivalent of the yearly return, fills the gap exactly.",
     "example": lambda: "<p>A ₹25 lakh education cost 12 years away at 7% inflation will cost about " + lakh(2.5e6 * 1.07 ** 12) + ". At an assumed 11% a year, that needs a monthly SIP of about ₹" + f"{(2.5e6 * 1.07 ** 12) / (((1 + mr(11)) ** 144 - 1) / mr(11) * (1 + mr(11))):,.0f}" + ".</p>",
     "faq": [("How much SIP do I need for my child's education?", "Grow today's cost by education inflation (often 8–10% a year) to the year it is needed, subtract what your savings will grow to, and divide the gap by the SIP growth factor. The calculator does this for you."),
             ("What inflation should I use?", "India's consumer inflation has averaged roughly 5–7% a year over the last two decades; education and healthcare have often risen faster."),
             ("Can I use this for retirement?", "Yes, for the corpus you need on the day you retire. To see how long a corpus lasts once you start withdrawing, use the SWP calculator.")],
     "app": "goal"},
    {"id": "swp", "name": "SWP calculator", "h1": "SWP calculator: how long will my money last?",
     "title": "SWP calculator: monthly withdrawal and retirement income | Aeterna Wealth",
     "desc": "Free SWP calculator for India: how long a corpus lasts with a monthly withdrawal that rises every year with inflation, and what is left at the end.",
     "intro": "Enter your corpus, the monthly amount you want to withdraw, the return you assume and how much the withdrawal should rise each year.",
     "inputs": lambda: fld("c", "Starting corpus (₹)", 10000000, 100000, 500000000, 100000) + fld("w", "Monthly withdrawal (₹)", 60000, 1000, 5000000, 1000) + fld("r", "Assumed return a year (%)", 8, 0, 15, 0.5) + fld("i", "Raise the withdrawal every year by (%)", 6, 0, 12, 0.5) + fld("y", "Years to show", 30, 5, 50, 1),
     "js": "function run(){const y=Math.max(1,Math.round(val('y'))),r=CALC.swp(val('c'),val('w'),val('r'),val('i'),y),l=r.lastedMonths;out([['Money lasts',l==null?`${y}+ years`:`${Math.floor(l/12)} yrs ${l%12} mo`],['Total withdrawn',inrS(r.withdrawn)],['Left at the end',inrS(r.bal)]],l==null?`The corpus supports the withdrawal for all ${y} years, with ${inrS(r.bal)} left.`:`At these numbers the money runs out after ${Math.floor(l/12)} years and ${l%12} months.`,['Year','Withdrawn so far','Corpus left'],r.rows.map(x=>[x.y,inrS(x.inv),inrS(x.val)]),{title:'Corpus left by year',labels:r.rows.map(x=>'Year '+x.y),series:[{n:'Corpus left',c:'var(--teal)',v:r.rows.map(x=>x.val)},{n:'Withdrawn so far',c:'var(--brass)',v:r.rows.map(x=>x.inv),dash:1}]})}",
     "how": "Each withdrawal comes out at the start of the month; what remains grows every month at the monthly equivalent of the yearly return. The withdrawal rises once a year by the rate you choose, to keep up with inflation.",
     "example": lambda: "<p>A ₹1 crore corpus, ₹60,000 a month rising 6% a year, at an assumed 8% a year: see the result above (the calculator opens with these numbers).</p>",
     "faq": [("What is a safe withdrawal rate in India?", "There is no single safe rate. With Indian inflation of 5–7%, withdrawing more than about 4–5% of the corpus in the first year, rising with inflation, risks running out within 25–30 years unless returns are high."),
             ("How is SWP taxed?", "Each withdrawal is treated as a redemption of units; only the gain portion is taxed, as short- or long-term capital gain depending on how long those units were held."),
             ("SWP or dividend (IDCW) option?", "An SWP gives you a fixed, planned amount and is taxed only on gains; IDCW payouts are irregular and fully taxed at your slab rate.")],
     "app": "swp"},
    {"id": "capital-gains-tax", "name": "Capital gains tax calculator", "h1": "Capital gains tax calculator: mutual funds, bonds, unlisted shares",
     "title": "Capital gains tax calculator: LTCG and STCG on mutual funds (2025-26 rules) | Aeterna Wealth",
     "desc": "Free capital gains tax calculator for India: LTCG and STCG on equity and debt mutual funds, listed bonds and unlisted shares under the rules from 23 July 2024 (12.5% LTCG, 20% STCG, ₹1.25 lakh exemption).",
     "intro": "Choose what you are redeeming, how long you have held it and the gain.",
     "inputs": lambda: sel("as", "What are you redeeming?", [("eq", "Equity mutual funds (65%+ equity)"), ("debt", "Debt mutual funds (purchased from 1 Apr 2023)"), ("lbond", "Listed bonds and debentures"), ("unl", "Unlisted shares")], "eq")
     + fld("m", "Months held", 18, 1, 120, 1) + fld("g", "Gain (₹)", 300000, 0, 50000000, 10000) + sel("sl", "Your income-tax slab", [("0", "0%"), ("5", "5%"), ("10", "10%"), ("15", "15%"), ("20", "20%"), ("30", "30%")], "30"),
     "js": "function run(){const T=CALC.tax({asset:$('#as').value,months:val('m'),gain:val('g'),slab:+$('#sl').value});out([['Type',T.lt?'Long term':'Short term'],['Taxable gain',inrS(T.taxable)],['Tax (with 4% cess)',inr(T.tax)]],`Taxed at ${T.rate}%${T.lt&&$('#as').value==='eq'?' on gains above ₹1.25 lakh a year':''}, plus 4% cess. Surcharge is not included.`,null,null,{split:[['You keep',val('g')-T.tax,'var(--teal)'],['Tax',T.tax,'var(--brass)']]})}",
     "how": "Equity mutual funds: long term if held more than 12 months, taxed at 12.5% on gains above ₹1.25 lakh a year; short term at 20%. Debt funds purchased from 1 April 2023: your slab rate, however long you hold. Listed bonds: long term after 12 months at 12.5%. Unlisted shares: long term after 24 months at 12.5%. Short-term gains on bonds and unlisted shares are taxed at your slab. A 4% cess applies; surcharge is ignored.",
     "example": lambda: f"<p>An equity fund held 18 months with a ₹3 lakh gain: (₹3,00,000 − ₹1,25,000) × 12.5% × 1.04 = ₹{175000 * 0.125 * 1.04:,.0f}.</p>",
     "faq": [("What is the LTCG tax on equity mutual funds?", "12.5% on long-term gains (units held more than 12 months) above ₹1.25 lakh in a financial year, plus cess, for sales from 23 July 2024."),
             ("What is the STCG tax on equity mutual funds?", "20% plus cess on gains from units held 12 months or less, for sales from 23 July 2024."),
             ("How are debt mutual funds taxed?", "Units purchased from 1 April 2023 are taxed at your income-tax slab rate whatever the holding period; there is no indexation."),
             ("How are unlisted shares taxed?", "Long term after 24 months, at 12.5% without indexation; short-term gains at your slab rate.")],
     "app": "tax"},
]
