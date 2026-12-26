/* CALC-START: the maths of every calculator, pure functions. No page, no rounding, no words: those are in
   site/sections/calculators.js. Income tax itself is in site/tax_engine.js. tests/test_calculators.py compares each
   function with tests/calc_ref.py, a second calculation in Python.
   X is the month-end Nifty 500 total-return index from January 1995 (site/sections/calculators.py, market()). */
const CALC={
 // a yearly return as a monthly rate: twelve months compound to exactly r
 mrate:r=>Math.pow(1+r/100,1/12)-1,
 // a monthly amount, paid at the start of each of n months, raised by `step`% once a year
 sip(m,n,r,step=0){const rm=CALC.mrate(r);let bal=0,put=0;const rows=[];
  for(let k=0;k<n;k++){const a=m*Math.pow(1+step/100,Math.floor(k/12));put+=a;bal=(bal+a)*(1+rm);if((k+1)%12===0||k===n-1)rows.push({m:k+1,put,val:bal})}return {bal,put,rows}},
 // the same plan begun in every month since 1995: what each one ended at
 sipPast(X,m,n,step=0){const out=[];for(let t=0;t+n<X.length;t++){let v=0;for(let k=0;k<n;k++)v+=m*Math.pow(1+step/100,Math.floor(k/12))*X[t+n]/X[t+k];out.push(v)}return out},
 // the monthly amount that meets a price n months away
 goal(price,n,rise,r,have=0,step=0){const fv=price*Math.pow(1+rise/100,n/12),hv=have*Math.pow(1+r/100,n/12),need=Math.max(0,fv-hv);return {fv,hv,need,sip:n>0?need/CALC.sip(1,n,r,step).bal:need}},
 // the sum needed on the day of retiring, and the monthly amount that gets there. spend, other: a month, in today's money
 retire(spend,n,Y,inf,r,r2,other=0,have=0,step=0){const w=Math.max(0,spend-other)*Math.pow(1+inf/100,n),c=CALC.mrate(r2);let sum=0;
  for(let k=0;k<12*Y;k++)sum+=w*Math.pow(1+inf/100,Math.floor(k/12))/Math.pow(1+c,k);const gap=Math.max(0,sum-have*Math.pow(1+r/100,n));return {w,sum,gap,sip:n>0?gap/CALC.sip(1,12*n,r,step).bal:gap,times:w>0?sum/(12*w):0}},
 // money drawn at the start of each month, raised once a year. dead: months paid in full before it ran out, or null
 last(C,w,rise,Y,ret){let b=C,a=w;for(let k=0;k<12*Y;k++){if(k&&k%12===0)a*=1+rise/100;if(b<a)return {dead:k,left:0};b=(b-a)*(1+ret(k))}return {dead:null,left:b}},
 // the same, begun in every month since 1995. eq: share in Indian shares, 0 to 1; rest: yearly return on the remainder;
 // cut: points a year taken off the shares' past. After the last month on record it carries on from January 1995.
 mix(X,eq,rest,cut){const h=Math.pow(1-cut/100,1/12),d=CALC.mrate(rest),out=[];for(let i=0;i<X.length-1;i++)out.push(eq*(X[i+1]/X[i]*h-1)+(1-eq)*d);return out},
 lastPast(X,C,w,rise,eq,rest,cut,Y){const R=CALC.mix(X,eq,rest,cut);return R.map((_,t)=>CALC.last(C,w,rise,Y,k=>R[(t+k)%R.length]))},
 // one of those starts: what is left after each year, in today's money
 lastPath(X,C,w,rise,eq,rest,cut,Y,t){const R=CALC.mix(X,eq,rest,cut),out=[C];for(let y=1;y<=Y;y++)out.push(CALC.last(C,w,rise,y,k=>R[(t+k)%R.length]).left/Math.pow(1+rise/100,y));return out},
 // every fall of `min` or more in the index: top, lowest point, and the month it was whole again (null: not yet)
 falls(X,min=.2){const out=[];let top=0,low=0;for(let i=1;i<=X.length;i++){if(i===X.length||X[i]>=X[top]){if(1-X[low]/X[top]>=min)out.push({top,low,back:i===X.length?null:i,depth:1-X[low]/X[top]});top=low=i}else if(X[i]<X[low])low=i}return out},
 // a deposit taxed every year against a fund taxed on the way out. s, s2: tax rates now and in the year of redemption
 fd(P,y,R,d,s,s2){const g=Math.pow(1+R/400,4)-1,F=P*Math.pow(1+g*(1-s),y),gain=P*(Math.pow(1+d/100,y)-1),D=P+gain*(1-s2),pa=v=>P>0?(Math.pow(v/P,1/y)-1)*100:0;
  return {fd:F,fund:D,fdGross:P*Math.pow(1+g,y),fundTax:gain*s2,fdPa:pa(F),fundPa:pa(D),level:(Math.pow((Math.pow(1+g*(1-s),y)-1)/(1-s2)+1,1/y)-1)*100}},
 // a loan's monthly payment, the bank's way: yearly rate / 12 on the reducing balance
 emi(P,rate,n){const i=rate/1200;return i?P*i*Math.pow(1+i,n)/(Math.pow(1+i,n)-1):P/n},
 // home loan: pay `extra` a month (and `once` today) into it, or invest them at r. The EMI stays, so prepaying ends the loan
 // sooner and the freed money is invested. Both are compared on the loan's first last day, after 12.5% tax on the gain
 prepay({P,rate,years,extra=0,once=0,r,ltcg=.13,exempt=125000}){const i=rate/1200,n=Math.round(years*12),emi=CALC.emi(P,rate,n),rm=CALC.mrate(r);
  const sim=pre=>{let bal=pre?Math.max(0,P-once):P,pot=pre?Math.max(0,once-P):once,put=pot,int=0,closed=bal<=0?0:null;const rows=[];
   for(let k=1;k<=n;k++){let cash=emi+extra;if(bal>0){const it=bal*i;int+=it;const pay=Math.min(bal+it,pre?cash:emi);bal+=it-pay;cash-=pay;if(bal<=.01){bal=0;if(closed==null)closed=k}}
    pot=pot*(1+rm)+cash;put+=cash;rows.push(pot-bal)}
   const tax=Math.max(0,Math.max(0,pot-put)-exempt)*ltcg;return {interest:int,closed,tax,net:pot-tax,rows}};
  return {emi,n,A:sim(true),B:sim(false)}},
 // the return at which the two end level; null if none between 0 and 30%
 prepayLevel(o){const d=r=>{const x=CALC.prepay({...o,r});return x.B.net-x.A.net};let lo=0,hi=30;if(d(lo)>=0)return 0;if(d(hi)<0)return null;for(let k=0;k<50;k++){const m=(lo+hi)/2;if(d(m)>=0)hi=m;else lo=m}return (lo+hi)/2},
 // dates are "2027-03-15"
 day:s=>Date.parse(s+'T00:00:00Z')/864e5,
 iso:n=>new Date(n*864e5).toISOString().slice(0,10),
 addMonths(s,m){const [y,a,d]=s.split('-').map(Number),t=y*12+a-1+m,Y=Math.floor(t/12),M=t%12,last=new Date(Date.UTC(Y,M+1,0)).getUTCDate();return CALC.iso(Date.UTC(Y,M,Math.min(d,last))/864e5)},
 // a bond per 100 of face value. f: payments a year; clean: price without interest; s: tax rate on interest; l: long-term rate
 bond(clean,c,f,pay,mat,s=0,l=.13){const ds=[];let prev,k=0;for(;;){const d=CALC.addMonths(mat,-k*12/f);if(d<=pay){prev=d;break}ds.unshift(d);k++}
  const acc=c*(CALC.day(pay)-CALC.day(prev))/365,cost=clean+acc,t=d=>(CALC.day(d)-CALC.day(pay))/365,long=mat>CALC.addMonths(pay,12),tax=Math.max(0,100-clean)*(long?l:s);
  const rows=ds.map((d,i)=>{const end=i===ds.length-1,cp=c/f;return {d,in:cp+(end?100:0),tax:s*(cp-(i?0:acc))+(end?tax:0)}});
  const y=net=>{let lo=-.95,hi=5;for(let i=0;i<100;i++){const m=(lo+hi)/2;let v=0;for(const x of rows)v+=(x.in-(net?x.tax:0))/Math.pow(1+m,t(x.d));if(v>cost)lo=m;else hi=m}return lo*100};
  return {acc,cost,run:clean>0?c/clean*100:0,gross:y(false),net:y(true),rows}},
 // redeem now, or when it has become long term. ts, tl: tax rates; ex: exemption left (equity only); X: for how often it fell further
 wait(V,G,load,months,ex,ts=.208,tl=.13,X=null){const C=V-G,A=V*(1-load/100),now=A-ts*Math.max(0,A-C),later=V-tl*Math.max(0,G-ex),v=now-C<=ex?now:(now-tl*(C+ex))/(1-tl),room=V>0?1-v/V:0;let hit=0,of=0,past=[];
  if(X)for(let t=0;t+months<X.length;t++){const r=X[t+months]/X[t]-1;past.push(r);of++;if(r<-room)hit++}return {now,later,saved:later-now,level:v,room,hit,of,past}},
 // gains and losses of one tax year, by the way they are taxed. g: {s20, slab, lteq, ltoth} gains; stl, ltl: losses.
 // first, then: where a short-term loss goes, in order. A long-term loss can only meet a long-term gain. The part of the
 // equity gain that is free anyway is used last. Returns what is left to tax and what carries forward
 setoff(g,stl,ltl,ex=125000,order=['slab','s20','ltoth','lteq'],lorder=['ltoth','lteq']){const n={...g},use={};
  const eat=(loss,ks,tag)=>{const take=(k,cap)=>{const u=Math.min(loss,Math.max(0,cap));n[k]-=u;loss-=u;if(u)use[tag+k]=(use[tag+k]||0)+u};ks.forEach(k=>take(k,k==='lteq'?n.lteq-ex:n[k]));take('lteq',n.lteq);return loss};
  ltl=eat(ltl,lorder,'l:');stl=eat(stl,order,'s:');return {...n,stl,ltl,use}},
 // a property: the gain two ways (12.5% as it is; 20% with cost raised by the government's index)
 CII:{2001:100,2002:105,2003:109,2004:113,2005:117,2006:122,2007:129,2008:137,2009:148,2010:167,2011:184,2012:200,2013:220,2014:240,2015:254,2016:264,2017:272,2018:280,2019:289,2020:301,2021:317,2022:331,2023:348,2024:363,2025:376,2026:384},
 // o: price, paid (with stamp duty) in tax year y, spent on improvements in tax year iy, costs of the sale; off(gain): what a
 // new home or bonds frees. The relief comes off the gain each way
 property({price,paid,y,imp=0,iy=2026,costs=0},off){const up=q=>CALC.CII[2026]/CALC.CII[q],plain=price-costs-paid-imp,indexed=price-costs-paid*up(y)-imp*up(iy);return {plain,indexed,a:Math.max(0,plain-off(Math.max(0,plain))),b:Math.max(0,indexed-off(Math.max(0,indexed)))}}
};
/* CALC-END */
if(typeof module!=='undefined')module.exports=CALC;
