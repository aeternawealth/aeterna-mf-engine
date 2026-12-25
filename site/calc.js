/* CALC-START: all calculator maths, pure functions, tested by tests/calculators.test.mjs */
const CALC={
 // yearly (CAGR) return -> equivalent monthly rate: (1+r)^(1/12)-1, so 12 months compound to exactly r
 mrate:r=>Math.pow(1+r/100,1/12)-1,
 // monthly SIP, instalment at the start of each month; step-up raises the instalment once a year
 sip(m,yrs,r,step=0){const rm=CALC.mrate(r);let bal=0,inv=0,amt=m;const rows=[];
  for(let mo=1;mo<=yrs*12;mo++){bal=(bal+amt)*(1+rm);inv+=amt;if(mo%12===0){rows.push({y:mo/12,inv,val:bal});amt*=1+step/100}}return {bal,inv,rows}},
 lump:(a,yrs,r)=>a*Math.pow(1+r/100,yrs),
 // goal: cost in today's money grown by inflation; existing savings grown at the return; SIP covers the rest
 goal(target,yrs,inf,r,have=0){const fv=target*Math.pow(1+inf/100,yrs),hv=have*Math.pow(1+r/100,yrs),need=Math.max(0,fv-hv);
  const rm=CALC.mrate(r),N=yrs*12,sip=rm?need/(((Math.pow(1+rm,N)-1)/rm)*(1+rm)):need/N;return {fv,hv,need,sip,lump:need/Math.pow(1+r/100,yrs)}},
 // loan EMI, bank convention: annual rate / 12, monthly rests on the reducing balance
 emi(P,rate,years){const i=rate/1200,n=Math.round(years*12);const e=i?P*i*Math.pow(1+i,n)/(Math.pow(1+i,n)-1):P/n;
  let bal=P;const rows=[];let yi=0,yp=0;for(let k=1;k<=n;k++){const int=bal*i,pr=e-int;bal-=pr;yi+=int;yp+=pr;if(k%12===0||k===n){rows.push({y:Math.ceil(k/12),interest:yi,principal:yp,balance:Math.max(0,bal)});yi=yp=0}}
  return {emi:e,total:e*n,interest:e*n-P,rows}},
 // SWP: withdrawal at the start of each month (raised yearly by `rise`%), balance grows monthly at the equivalent of r
 swp(corpus,w,r,rise=0,years=30){const rm=CALC.mrate(r);let bal=corpus,amt=w,out=0,lasted=null;const rows=[];
  for(let mo=1;mo<=years*12;mo++){if(bal<=0){break}const take=Math.min(amt,bal);bal-=take;out+=take;if(take<amt&&lasted==null)lasted=mo;bal*=1+rm;
   if(bal<=1e-9&&lasted==null)lasted=mo;if(mo%12===0){rows.push({y:mo/12,inv:out,val:Math.max(0,bal)});amt*=1+rise/100}}
  return {bal:Math.max(0,bal),withdrawn:out,lastedMonths:lasted,rows}},
 infl:(a,yrs,i)=>({future:a*Math.pow(1+i/100,yrs),today:a/Math.pow(1+i/100,yrs)}),
 // capital-gains tax: Finance (No. 2) Act 2024 defaults; long term means held MORE than `lt` months
 TAXR:{eq:{n:'Equity mutual funds (65%+ equity)',lt:12,st:'rate',ex:true},debt:{n:'Debt mutual funds (bought from 1 Apr 2023)',lt:null,st:'slab'},lbond:{n:'Listed bonds and debentures',lt:12,st:'slab'},unl:{n:'Unlisted shares',lt:24,st:'slab'}},
 tax({asset,months,gain,slab,stcg=20,ltcg=12.5,exempt=125000,cess=4}){const a=CALC.TAXR[asset],g=Math.max(0,gain),lt=a.lt!=null&&months>a.lt;
  const rate=lt?ltcg:(a.st==='slab'?slab:stcg),taxable=lt&&a.ex?Math.max(0,g-exempt):g;return {lt,rate,taxable,tax:taxable*rate/100*(1+cess/100)}},
 // CAGR: the steady yearly rate that turns `start` into `end` over `years` (years may be fractional)
 cagr(start,end,years){if(!(start>0)||!(end>0)||!(years>0))return null;return (Math.pow(end/start,1/years)-1)*100},
 // XIRR: flows [{d:'YYYY-MM-DD', a:amount}], money in negative, money out (or today's value) positive; actual/365 days,
 // solved by bisection on NPV (no guess needed). Returns % a year, or null when it can't be solved.
 xirr(flows){const f=flows.filter(x=>x&&x.d&&isFinite(x.a)&&x.a!==0).map(x=>({t:Date.parse(x.d+'T00:00:00Z'),a:+x.a})).filter(x=>isFinite(x.t)).sort((p,q)=>p.t-q.t);
  if(f.length<2||!f.some(x=>x.a<0)||!f.some(x=>x.a>0))return null;const t0=f[0].t,npv=r=>f.reduce((s,x)=>s+x.a/Math.pow(1+r,(x.t-t0)/864e5/365),0);
  let lo=-0.9999,hi=100;if(npv(lo)*npv(hi)>0)return null;for(let k=0;k<300;k++){const m=(lo+hi)/2;if(npv(lo)*npv(m)<=0)hi=m;else lo=m}return (lo+hi)/2*100},
 // home loan: prepay with `extra` a month (and `lump` today) or invest them at `r`% a year. The EMI stays the same, so
 // prepaying shortens the loan; after it closes, EMI + extra are invested. Wealth is compared at the original end date
 // after long-term equity tax on the investments (sold once at the end). Optional old-regime deduction on interest
 // (section 24(b), self-occupied, up to ₹2 lakh a year): the yearly tax saved is invested too.
 prepay({P,rate,years,extra=0,lump=0,r,ded=false,slab=30,cess=4,ltcg=12.5,exempt=125000}){
  const i=rate/1200,n=Math.round(years*12),emi=CALC.emi(P,rate,years).emi,rm=CALC.mrate(r);
  const sim=pre=>{let bal=P,pot=0,put=0,paidInt=0,yInt=0,closed=null;const rows=[];
   if(pre)bal=Math.max(0,P-lump);else{pot=lump;put=lump}
   if(bal<=0)closed=0;
   for(let k=1;k<=n;k++){let cash=emi+extra;
    if(bal>0){const it=bal*i;paidInt+=it;yInt+=it;const pay=Math.min(bal+it,pre?cash:emi);bal=bal+it-pay;cash-=pay;if(bal<=0.01){bal=0;if(closed==null)closed=k}}
    pot=pot*(1+rm)+cash;put+=cash;
    if(k%12===0||k===n){if(ded&&yInt>0){const save=Math.min(yInt,200000)*slab/100*(1+cess/100);pot+=save;put+=save}yInt=0;
     rows.push({y:Math.ceil(k/12),bal,pot,eq:P-bal+pot})}}
   const gain=Math.max(0,pot-put),tax=Math.max(0,gain-exempt)*ltcg/100*(1+cess/100);
   return {bal,pot,put,interest:paidInt,closed,tax,net:pot-tax,rows}};
  return {emi,A:sim(true),B:sim(false)}},
 // the investment return at which investing and prepaying end level (bisection; null if one side always wins in 0-30%)
 prepayBreakeven(o){const d=r=>{const x=CALC.prepay({...o,r});return x.B.net-x.A.net};let lo=0,hi=30;
  if(d(lo)>=0)return 0;if(d(hi)<0)return null;for(let k=0;k<60;k++){const m=(lo+hi)/2;if(d(m)>=0)hi=m;else lo=m}return (lo+hi)/2}
};
/* CALC-END */
