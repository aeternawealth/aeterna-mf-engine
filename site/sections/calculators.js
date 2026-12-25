/* The calculators' words and drawings (site/sections/calculators.py lays out the pages; the maths is in site/calc.js and
   site/tax_engine.js). V.name(v, c) takes what was typed and returns the page's changing parts as HTML; it never touches the
   page, so the build runs the same code (site/sections/calc_render.js) and every page is complete without a script.
   c: {X: month-end Nifty 500 total returns from January 1995, now: "2026-12-25"}. The last part joins it to the page. */
var CX=(function(){
'use strict';
/* ---- figures and words */
const grp=n=>{const s=String(Math.round(Math.abs(n)));return s.length>3?s.slice(0,-3).replace(/(\d)(?=(\d\d)+$)/g,'$1,')+','+s.slice(-3):s},
 I=n=>(Math.round(n)<0?'−':'')+'₹'+grp(n),
 dec=(x,d)=>{const t=x.toFixed(d);return d?t.replace(/\.?0+$/,''):t},
 W=n=>{const a=Math.abs(n),s=n<0?'−':'';return s+'₹'+(a>=9999500?(a>=1e10?grp(a/1e7):dec(a/1e7,2))+' crore':a>=99950?dec(a/1e5,a>=1e6?1:2)+' lakh':grp(a))},
 P=(x,d=1)=>dec(x,d).replace('-','−')+'%',
 B=t=>'<b>'+t+'</b>',HL=t=>'<mark><b>'+t+'</b></mark>',
 pl=(n,w)=>n+' '+w+(n===1?'':'s'),
 span=m=>{const y=Math.floor(m/12),r=m%12;return [y?pl(y,'year'):'',r||!y?pl(r,'month'):''].filter(Boolean).join(' ')},
 MN=['January','February','March','April','May','June','July','August','September','October','November','December'],
 mon=i=>MN[i%12]+' '+(1995+Math.floor(i/12)),mons=i=>MN[i%12].slice(0,3)+' '+(1995+Math.floor(i/12)),
 dmy=(s,y=true)=>{const [a,b,c]=s.split('-');return +c+' '+MN[b-1]+(y?' '+a:'')},
 quant=(a,q)=>{const s=a.slice().sort((x,y)=>x-y),i=q*(s.length-1),f=Math.floor(i);return s[f]+(s[Math.min(f+1,s.length-1)]-s[f])*(i-f)};
/* "25 lakh", "2.5 cr", "₹12,50,000", "40k". null: not a number */
function parse(t){t=String(t==null?'':t).toLowerCase().replace(/rs\.?|inr|[₹,\s]|\/-/g,'').replace('−','-');if(t==='')return 0;
 const m=t.match(/^(-?(?:\d+\.?\d*|\.\d+))(crores?|cr|c|lakhs?|lacs?|l|k|thousand)?$/);if(!m)return null;const u=m[2]||'';return +m[1]*(u[0]==='c'?1e7:u[0]==='l'?1e5:u?1e3:1)}
/* ---- pieces, in the kit's own HTML */
function ledger(rows,head){return '<table class="kt-led">'+(head?'<thead><tr>'+head.map(h=>h?'<th scope="col">'+h+'</th>':'<td></td>').join('')+'</tr></thead>':'')+'<tbody>'+rows.filter(Boolean).map(r=>{const [l,a,k]=r,A=[].concat(a);
 return '<tr'+(k?' class="'+k+'"':'')+'><th scope="row">'+l+'</th>'+A.map(x=>'<td>'+(k==='less'&&x[0]==='₹'&&x!=='₹0'?'−':'')+x+'</td>').join('')+'</tr>'}).join('')+'</tbody></table>'}
function table(head,rows,fit){return '<table class="kt-tb '+(fit?'fit':'fold')+'" role="table"><thead role="rowgroup"><tr role="row">'+head.map((h,i)=>'<th scope="col" role="columnheader"'+(i?' class="n"':'')+'>'+h+'</th>').join('')+'</tr></thead><tbody role="rowgroup">'
 +rows.map(r=>'<tr role="row">'+r.map((x,i)=>i?'<td role="cell" class="n" data-h="'+head[i]+'">'+x+'</td>':'<th scope="row" role="rowheader">'+x+'</th>').join('')+'</tr>').join('')+'</tbody></table>'}
const INK='#10221C',INK2='#42544C',GREY='#55665E',TEAL='#0B4A3C',PALE='#9DB8AC',YEL='#F2B321',RULE='#CBD5CE';
const tx=(x,y,s,o={})=>'<text x="'+x.toFixed(1)+'" y="'+y.toFixed(1)+'" text-anchor="'+(o.a||'start')+'" fill="'+(o.c||INK2)+'" font-size="'+(o.z||14)+'"'+(o.b?' font-weight="600"':'')+'>'+s+'</text>',
 ln=(x,y,X,Y,c=RULE,w=1,d)=>'<path d="M'+x.toFixed(1)+' '+y.toFixed(1)+'L'+X.toFixed(1)+' '+Y.toFixed(1)+'" stroke="'+c+'" stroke-width="'+w+'"'+(d?' stroke-dasharray="'+d+'"':'')+' fill="none"/>',
 rc=(x,y,w,h,f)=>'<rect x="'+x.toFixed(1)+'" y="'+y.toFixed(1)+'" width="'+Math.max(0,w).toFixed(1)+'" height="'+Math.max(0,h).toFixed(1)+'" fill="'+f+'"/>';
/* a drawing in two sizes: beside the inputs, and on a phone. label: what it shows, for a screen reader */
function draw(label,f,h=230,hs=h){return '<div class="kt-dv" role="img" aria-label="'+label.replace(/<[^>]+>/g,'').replace(/"/g,'')+'">'+[['l m',640,h,false],['s',350,hs,true]].map(([c,w,H,s])=>'<svg class="'+c+'" viewBox="0 0 '+w+' '+H+'" aria-hidden="true">'+f(w,H,s)+'</svg>').join('')+'</div>'}
function ticks(hi,n){const st=(k=>[1,2,2.5,5,10].map(m=>m*k).find(s=>hi/s<=n))(Math.pow(10,Math.floor(Math.log10(hi/n))));const o=[];for(let v=0;v<=hi*1.0001;v+=st)o.push(v);return o}
const apart=(ys,gap,lo,hi)=>{const o=ys.map((y,i)=>i).sort((a,b)=>ys[a]-ys[b]),r=[];let p=-1e9;o.forEach(i=>{r[i]=p=Math.max(ys[i],p+gap,lo)});let q=hi;o.slice().reverse().forEach(i=>{r[i]=q=Math.min(r[i],q);q-=gap});return r};
/* one upright line for every month a plan could have begun. rules: [[value, name, colour, dash]]; marks: [[index, text]] */
function spells(vals,first,o){return draw(o.label,(w,h,s)=>{const z=s?13:14,R=w-(s?96:128),top=o.marks&&o.marks.length?44:14,bot=h-22,mx=Math.max(...vals,...o.rules.map(r=>r[0]))||1,Y=v=>bot-(bot-top)*v/mx,n=vals.length,X=i=>(i+.5)*R/n,bw=Math.max(.7,R/n*.62);let g='',gy='';
  vals.forEach((v,i)=>{const p='M'+X(i).toFixed(1)+' '+bot+'V'+Y(v).toFixed(1);if(o.bad&&o.bad(v,i))gy+=p;else g+=p});
  let t='<path d="'+g+'" stroke="'+PALE+'" stroke-width="'+bw.toFixed(2)+'"/>'+(gy?'<path d="'+gy+'" stroke="'+YEL+'" stroke-width="'+Math.max(bw,1.4).toFixed(2)+'"/>':'')+ln(0,bot,R,bot,INK,1.5);
  const ry=apart(o.rules.map(r=>Y(r[0])),36,20,bot-14);
  o.rules.forEach((r,i)=>{t+=ln(0,Y(r[0]),R+5,Y(r[0]),r[2],r[3]?2:3,r[3])+tx(R+10,ry[i]+1,r[1],{b:1,c:INK,z:z+1})+tx(R+10,ry[i]+16,r[4],{z:z-.5})});
  (o.marks||[]).forEach(([i,a],k)=>{const x=X(i),e=x>R*.62?'end':x<R*.3?'start':'middle',y=13+k*17;t+=ln(x,y+4,x,Y(vals[i])-1,INK,1)+ln(x,Y(vals[i]),x,bot,TEAL,Math.max(2,bw))+tx(e==='middle'?x:e==='end'?x+3:x-3,y,a,{a:e,c:INK,z})});
  const yr=s?10:5;for(let y=1995;y<2100;y+=yr){const i=(y-1995)*12-first;if(i<0||i>=n)continue;t+=tx(X(i),h-5,y,{a:i<6?'start':X(i)>R-20?'end':'middle',c:GREY,z})}
  return t+'<path class="cx-hit" d="M0 '+top+'V'+bot+'" stroke="'+INK+'" stroke-width="2" style="display:none"/>'},o.h||236,o.hs||230)}
const SEBI='Past performance may or may not be sustained in future and is not a guarantee of any future returns.';
const V={},clean=x=>Math.max(0,isFinite(x)?+x:0);

/* ================================================================ 1. a monthly amount */
V.sip=(v,c)=>{const m=clean(v.m),n=Math.round(v.y)*12,g=v.s,r=v.r,inf=v.i,late=Math.min(Math.round(v.d||0),v.y-1),S=CALC.sip(m,n,r,g),real=S.bal/Math.pow(1+inf/100,n/12);
 if(!m)return {sent:'Put in an amount you could set aside each month.',draw:'',led:'',short:'Put in an amount',more:'',past:'',ask:'Hello Aeterna, how much should we put aside each month?'};
 const H=CALC.sipPast(c.X,m,n,g),lo=Math.min(...H),hi=Math.max(...H),mid=quant(H,.5),il=H.indexOf(lo),ih=H.indexOf(hi),below=H.filter(x=>x<S.put).length,over=H.filter(x=>x>=S.bal).length,e=(k,x)=>[k,W(x),(x<S.bal?'−':'+')+W(Math.abs(x-S.bal))];
 const alt=[['As above',W(S.bal),'']];if(r>2)alt.push(e('Return '+P(Math.min(3,r-2))+' a year lower',CALC.sip(m,n,Math.max(2,r-3),g).bal));if(g<25)alt.push(e('Raise the amount '+P(g+5)+' each year',CALC.sip(m,n,r,g+5).bal));alt.push(e(late?'Begin '+pl(late,'year')+' later, same last day':'Begin a year later, same last day',CALC.sip(m,n-12*(late||1),r,g).bal));alt.push(e('One more year',CALC.sip(m,n+12,r,g).bal));
 return {sent:B(I(m))+' a month for '+B(pl(n/12,'year'))+(g?', raised '+B(P(g))+' each year,':'')+' is '+B(W(S.put))+' put in. If it earns '+B(P(r))+' a year, it becomes '+HL(W(S.bal))+'.',
  draw:spells(H,0,{label:'What the same plan became for each of '+H.length+' starting months since January 1995: lowest '+W(lo)+', middle '+W(mid)+', highest '+W(hi),rules:[[S.bal,W(S.bal),TEAL,'7 5','at '+P(r)+' a year'],[S.put,W(S.put),YEL,0,'you put in']],marks:[[ih,'Best start: '+W(hi)],[il,'Poorest: '+W(lo)]]})
   +'<p class="cx-read" data-read>Each line is one month since 1995 in which the plan could have begun, in Indian shares. '+below+' of '+H.length+' ended below the money put in.</p>',
  led:ledger([['You put in',I(S.put)],['Growth, at the return you chose',I(S.bal-S.put)],['In all',I(S.bal),'total'],['In today’s money, if prices rise '+P(inf)+' a year',I(real)]]),
  more:table(['If','It becomes','Difference'],alt,true),
  past:'<p>Of '+H.length+' starting months, the poorest was '+mon(il)+': '+W(lo)+' on '+W(S.put)+' put in. The middle one ended at '+W(mid)+'. The best began in '+mon(ih)+': '+W(hi)+'. The return you chose, '+P(r)+', was matched or passed by '+over+' of them.</p>',
  short:W(S.bal)+' in '+pl(n/12,'year'),read:{first:0,text:i=>'Begun in '+mon(i)+', it ended at '+W(H[i])+' in '+mon(i+n)+'.',n:H.length},
  ask:'Hello Aeterna, we can put aside '+I(m)+' a month for '+pl(n/12,'year')+(g?', raising it '+P(g)+' a year':'')+'. Where should it go?'}};

/* ================================================================ 2. a price on a date */
V.goal=(v,c)=>{const N=c.now.split('-').map(Number),n=(v.gy-N[0])*12+(+v.gm-(N[1]-1)),price=clean(v.p),r=v.r,when=MN[v.gm]+' '+v.gy,have=clean(v.h),g=v.s||0;
 const stop=(t,s)=>({sent:t,draw:'',led:'',short:s,more:'',note:'',past:'',ask:'Hello Aeterna, we need money for a date and would like help with it.'});
 if(!price)return stop('Put in what it would cost today.','Put in a price');if(n<1)return stop('That month has passed. Choose one ahead of us.','Choose a later month');
 const G=CALC.goal(price,n,v.i,r,have,g),short=n<12,A=short?CALC.goal(price,n,v.i,0,have,0):G,L=CALC.goal(price,n,v.i,Math.max(0,r-3),have,g),a=Math.ceil(A.sip);
 const sv=[],co=[];{let b=have;const rm=CALC.mrate(short?0:r);for(let k=0;k<=n;k++){sv.push(b);co.push(price*Math.pow(1+v.i/100,k/12));b=(b+A.sip*Math.pow(1+(short?0:g)/100,Math.floor(k/12)))*(1+rm)}}
 const enough=A.need<=0,turn=n>48?n-36:null;
 const pic=draw('The price rises to '+W(A.fv)+' by '+when+'; the savings grow to meet it',(w,h,s)=>{const z=s?13:14,R=w-(s?86:104),top=16,bot=h-24,mx=Math.max(A.fv,sv[n]),X=k=>R*k/n,Y=x=>bot-(bot-top)*x/mx,st=Math.max(1,Math.floor(n/90)),pts=q=>{const o=[];for(let k=0;k<n;k+=st)o.push(X(k).toFixed(1)+' '+Y(q[k]).toFixed(1));o.push(X(n).toFixed(1)+' '+Y(q[n]).toFixed(1));return o.join('L')};
   let t='<path d="M0 '+bot+'L'+pts(sv)+'V'+bot+'Z" fill="#BFD5CB"/><path d="M'+pts(co)+'" fill="none" stroke="'+TEAL+'" stroke-width="3"/>'+ln(0,bot,R,bot,INK,1.5);
   t+=tx(0,Y(price)-10,W(price)+' today',{b:1,c:INK,z})+tx(R+9,Y(A.fv)+5,W(A.fv),{b:1,c:INK,z:z+2})+tx(R+9,Y(A.fv)+22,enough?'the price':'price, and',{z:z-1})+(enough?'':tx(R+9,Y(A.fv)+37,'your savings',{z:z-1}));
   if(turn&&!enough){const x=X(turn);t+=ln(x,Y(sv[turn])+4,x,bot,INK,1.5,'3 4')+tx(x-7,bot-10,s?'start moving it to safety':'three years before: start moving it to safety',{a:'end',c:INK,z})}
   return t+tx(0,h-5,'Now',{c:GREY,z})+tx(R,h-5,MN[v.gm].slice(0,3)+' '+v.gy,{a:'end',c:GREY,z})+'<circle cx="'+R+'" cy="'+Y(A.fv)+'" r="7" fill="'+YEL+'" stroke="'+INK+'" stroke-width="1.5"/>'},212,220);
 const alt=[];if(!enough&&!short){const e=(k,x)=>[k,I(Math.ceil(x)),(x<A.sip?'−':'+')+I(Math.abs(Math.ceil(x)-a))];alt.push(['As above',I(a),''],e('Return 3% a year lower',L.sip),e('Prices rise 2% a year faster',CALC.goal(price,n,v.i+2,r,have,g).sip),e('A year later',CALC.goal(price,n+12,v.i,r,have,g).sip),e('A tenth of today’s price already saved',CALC.goal(price,n,v.i,r,have+price*.1,g).sip))}
 let past='';if(n>=84&&n<=300&&!enough){const H=CALC.sipPast(c.X,A.sip,n,g),ok=H.filter((x,t)=>x+have*c.X[t+n]/c.X[t]>=A.fv).length;past='<p>Had it all gone into Indian shares, '+I(a)+' a month would have reached the price in '+ok+' of '+H.length+' starting months since 1995. That counts what has happened. It is not a chance of success.</p>'}
 return {sent:enough?'It will cost about '+B(W(A.fv))+' in '+B(when)+'. What you have already saved '+HL('is enough')+' at that return, with '+W(A.hv-A.fv)+' over.':
   short?'That is '+B(pl(n,'month'))+' away. Keep it in the bank or a liquid fund, and put aside '+HL(I(a))+' a month.':
   'It will cost about '+B(W(A.fv))+' in '+B(when)+'. Put aside '+HL(I(a))+' a month'+(g?', raised '+B(P(g))+' each year':'')+'.'+(r>2?' If returns are 3% a year lower, it takes '+B(I(Math.ceil(L.sip)))+'.':''),
  draw:pic,led:ledger([['Price today',I(price)],['Price in '+when+', rising '+P(v.i)+' a year',I(A.fv)],have?['What you have saved, grown to that day',I(A.hv),'less']:null,['To be met',I(A.need),'sum'],enough?null:['Each month, for '+span(n),I(a),'total']]),
  more:alt.length?table(['If','Each month','Difference'],alt,true):'',past,
  note:short?'':n<60&&!enough?'<p>Under five years, do not count on shares. Of 323 five-year monthly plans begun since 1995 in Indian shares, 18 ended below the money put in. Try a return of 6% or 7% here.</p>':'',
  short:enough?'Already enough':I(a)+' a month',ask:'Hello Aeterna, we need '+W(price)+' in today’s money by '+when+(have?' and have '+W(have)+' saved':'')+'. The page says '+I(a)+' a month. Can you look at it with us?'}};

/* ================================================================ 3. living from it */
V.income=(v,c)=>{const C=clean(v.c),w=clean(v.w),Y=Math.round(v.y),e=+v.e/100,rise=v.i,q='Hello Aeterna, we have about '+W(C)+' and need '+I(w)+' a month for '+pl(Y,'year')+'. Can you look at this with us?';
 if(!C||!w)return {sent:!C?'Put in the money you would live from.':'Put in what you would take each month.',draw:'',led:'',short:'Put in both sums',more:'',past:'',ask:q};
 if(C<w)return {sent:'That is less than one month’s withdrawal.',draw:'',led:'',short:'Less than one month',more:'',past:'',ask:q};
 const run=x=>{const H=CALC.lastPast(c.X,C,x,rise,e,v.q,v.k,Y),d=H.map((h,i)=>[h.dead,i]).filter(h=>h[0]!=null).sort((a,b)=>a[0]-b[0]);return {H,ok:H.length-d.length,n:H.length,first:d[0]}},R=run(w),yrs=12*w/C*100,end=t=>t+1+12*Y>c.X.length,fd=f=>f?span(f[0])+(e?', from '+mons(f[1]+1):''):'never';
 const steady=!e,F=R.first,amt=[w,Math.round(w*1.25/500)*500,Math.round(w*1.5/500)*500],T=[R,run(amt[1]),run(amt[2])],left=quant(R.H.map(h=>h.left),.5)/Math.pow(1+rise/100,Y);
 return {sent:steady?(F?'Taking '+B(I(w))+' a month'+(rise?', raised '+B(P(rise))+' a year':'')+', '+B(W(C))+' lasts '+HL(span(F[0]))+' at a steady '+P(v.q)+'.':'Taking '+B(I(w))+' a month'+(rise?', raised '+B(P(rise))+' a year':'')+', '+B(W(C))+' '+HL('lasts all '+Y+' years')+' at a steady '+P(v.q)+'.'):
   'Taking '+B(I(w))+' a month'+(rise?', raised '+B(P(rise))+' a year':'')+', '+B(W(C))+' lasted '+B(Y+' years')+' in '+HL(R.ok+' of '+R.n)+' starting months since 1995.',
  draw:steady?'':spells(R.H.map(h=>(h.dead==null?12*Y:h.dead)/12),1,{label:'How many years the money lasted for each of '+R.n+' starting months; it lasted all '+Y+' years in '+R.ok,bad:(x,i)=>R.H[i].dead!=null,rules:[[Y,Y+' years',TEAL,'7 5','what you need']],marks:F?[[F[1],'Earliest end: '+span(F[0])]]:[],h:206,hs:210})
    +'<p class="cx-read" data-read>Each line is one starting month, as tall as the years the money lasted. Yellow: it ran out early.</p>',
  led:'<table class="kt-tb fit cx-three"><thead><tr><th scope="col">If you take</th><th scope="col" class="n">It lasted</th><th scope="col" class="n">Soonest it ran out</th></tr></thead><tbody>'+amt.map((x,i)=>'<tr'+(i?'':' class="me"')+'><th scope="row">'+I(x)+'</th><td class="n">'+(steady?(T[i].first?'no':'yes'):T[i].ok+' of '+T[i].n)+'</td><td class="n">'+fd(T[i].first)+'</td></tr>').join('')+'</tbody></table>',
  more:'',past:'<p>In the first year you take '+P(yrs)+' of the money. '+(steady?'With nothing in shares there is one path, the same whenever you begin.':'In the middle case, '+(left>0?W(left)+' in today’s money was left after '+Y+' years.':'nothing was left after '+Y+' years.')
    +(F?' The soonest it ran out was after '+span(F[0])+', beginning in '+mon(F[1]+1)+(end(F[1])?', carrying on from January 1995 once the record ended':'')+'.':''))+'</p>',
  short:steady?(F?'Lasts '+span(F[0]):'Lasts all '+Y+' years'):'Lasted in '+R.ok+' of '+R.n,read:steady?null:{first:1,n:R.n,text:i=>'Begun in '+mon(i+1)+': '+(R.H[i].dead==null?'it lasted all '+Y+' years, with '+W(R.H[i].left/Math.pow(1+rise/100,Y))+' left in today’s money.':'it ran out after '+span(R.H[i].dead)+'.')},ask:q}};

/* ================================================================ 4. tax on gains, with losses */
const AS={eq:['Equity fund, listed share',12,'s20','lteq'],debt:['Debt fund',24,'slab','ltoth'],gold:['Gold or foreign-share fund, some hybrids',24,'slab','ltoth'],listed:['Listed bond, gold or silver ETF',12,'slab','ltoth'],ubond:['Unlisted or market-linked bond',null,'slab',null],unl:['Unlisted or foreign share',24,'slab','ltoth'],metal:['Gold, silver, jewellery',24,'slab','ltoth'],vda:['Crypto',null,'vda',null]};
/* one line: how long it was held, how it is taxed, the gain */
function lot(a,p,d,cost,got,f){const A=AS[a]||AS.eq,ok=/^\d{4}-\d\d-\d\d$/;if(!ok.test(p)||!ok.test(d))return {err:'Put in both dates.'};if(d<p)return {err:'The second date is before the first.'};
 const never=A[1]==null||(a==='debt'&&p>='2023-04-01'),from=never?null:CALC.iso(CALC.day(CALC.addMonths(p,A[1]))+1),long=!never&&d>=from;let base=cost;
 if(a==='eq'&&p<'2018-02-01'&&f>0)base=Math.max(cost,Math.min(f,got));return {gain:got-base,long,kind:long?A[3]:A[2],from:long?null:from,never,name:A[0],base,out:d<'2026-04-01'||d>'2027-03-31'}}
const RATE={s20:'20%',slab:'your slab rate',lteq:'12.5%',ltoth:'12.5%',vda:'30%'};
function gainsTax(L,inc,reg,bs,bl){const g={s20:0,slab:0,lteq:0,ltoth:0};let vda=0,st=bs,lt=bl;L.forEach(x=>{if(x.kind==='vda')vda+=Math.max(0,x.gain);else if(x.gain>=0)g[x.kind]+=x.gain;else if(x.long)lt-=x.gain;else st-=x.gain});
 const base=txCompute({otherIncome:inc},reg).payable,tax=n=>txCompute({otherIncome:inc,stcg111A:n.s20,ltcg112A:n.lteq,ltcgOther:n.ltoth,stcgSlab:n.slab,vda},reg).payable-base,perm=a=>a.length<2?[a]:a.flatMap((x,i)=>perm(a.filter((_,j)=>j!==i)).map(r=>[x,...r]));
 let best=null;const O=st>0?perm(['slab','s20','ltoth','lteq']):[undefined],Q=lt>0?perm(['ltoth','lteq']):[undefined];for(const q of Q)for(const o of O){const n=CALC.setoff(g,st,lt,TAXRULES.ltcgEx,o,q),t=tax(n);if(!best||t<best.tax)best={tax:t,n}}
 return {g,st,lt,vda,tax:best.tax,n:best.n,plain:tax(g)}}
V.gains=(v,c)=>{const L=[];for(let i=1;i<=+v.n;i++){const x=lot(v['a'+i],v['p'+i],v['d'+i],clean(v['c'+i]),clean(v['g'+i]),clean(v['f'+i]));x.i=i;L.push(x)}
 const out={},say=x=>x.err?x.err:x.out?'Not in this tax year (1 April 2026 to 31 March 2027). Left out.':(x.gain<0?'Loss ':'Gain ')+B(I(Math.abs(x.gain)))+(x.kind==='vda'?', at 30%':(x.long?', long term':', short term')+(x.gain>0?', at '+RATE[x.kind]:''))+(x.from&&x.gain>0?'. Long term from '+dmy(x.from):'');
 for(let i=1;i<=8;i++)out['l'+i]=L[i-1]?say(L[i-1]):'';
 const K=L.filter(x=>!x.err&&!x.out),inc=clean(v.inc),reg=v.reg==='old'?'old':'new',bs=clean(v.bs),bl=clean(v.bl),R=gainsTax(K,inc,reg,bs,bl),n=R.n,made=R.g.s20+R.g.slab+R.g.lteq+R.g.ltoth+R.vda,lossUsed=R.st+R.lt-n.stl-n.ltl,free=Math.min(TAXRULES.ltcgEx,n.lteq),carry=n.stl+n.ltl;
 // one later date that lowers it, inside the same tax year
 let tip='';{let b=null;K.forEach(x=>{if(!x.from||x.gain<=0||x.from>'2027-03-31')return;const k={eq:'lteq'}[v['a'+x.i]]||'ltoth',t=gainsTax(K.map(y=>y===x?{...x,long:true,kind:k}:y),inc,reg,bs,bl).tax;if(R.tax-t>100&&(!b||t<b.t))b={t,x}});
  if(b)tip='<p>Redeem line '+b.x.i+' on or after '+B(dmy(b.x.from))+' in place of '+dmy(v['d'+b.x.i])+', at the same value, and the tax falls by '+B(I(R.tax-b.t))+'.</p>'}
 if(R.tax>0&&made>0&&txCompute({otherIncome:inc},reg).reb>0){const own=txCompute({otherIncome:inc+n.slab},reg).payable;if(!own&&txCompute({otherIncome:inc,stcg111A:n.s20,ltcg112A:n.lteq,ltcgOther:n.ltoth,stcgSlab:n.slab},reg).reb<1)tip+='<p>These gains take your total income past the rebate’s limit, so tax on your other income begins too. It is counted here.</p>'}
 if(carry>0)tip+='<p>'+B(I(carry))+' of loss is not used. It carries forward for eight tax years, if the return is filed on time.</p>';
 const rows=K.filter(x=>x.gain),mx=Math.max(1,...rows.map(x=>Math.abs(x.gain))),pic=!rows.length?'':(()=>{ // what each gain is left with after losses and the free part
   const pool={s20:R.g.s20-n.s20,slab:R.g.slab-n.slab,ltoth:R.g.ltoth-n.ltoth,lteq:R.g.lteq-n.lteq,vda:0};let ex=free;const D=rows.map(x=>{if(x.gain<0)return {x,loss:1};let a=Math.min(x.gain,pool[x.kind]);pool[x.kind]-=a;let f=x.kind==='lteq'?Math.min(ex,x.gain-a):0;ex-=f;return {x,a,f,t:x.gain-a-f}});
   const one=(s)=>(w,h)=>{const z=s?13:14,mid=(w-(s?0:8))*(rows.some(x=>x.gain<0)?.42:0),rw=w-mid-2,k=Math.min(rw/mx,(mid||1e9)/mx);let t='';D.forEach((d,i)=>{const y=14+i*42;t+=tx(d.loss?mid-4:mid+4,y,'Line '+d.x.i+(d.loss?': loss '+W(-d.x.gain):': '+[d.a?W(d.a)+' met by the loss':'',d.f?W(d.f)+' free':'',d.t?W(d.t)+' taxed':''].filter(Boolean).join(', ')),{a:d.loss?'end':'start',c:INK,z});
     if(d.loss)t+=rc(mid+d.x.gain*k,y+6,-d.x.gain*k,16,'#D9B9A6');else{let q=mid;[[d.a,'#D9B9A6'],[d.f,'#BFD5CB'],[d.t,YEL]].forEach(([u,f])=>{t+=rc(q,y+6,u*k,16,f);q+=u*k})}});return t+ln(mid,2,mid,h-2,INK,1.5)};
   const h=rows.length*42+2;return '<div class="kt-dv" role="img" aria-label="Each line as a bar: gains to the right, losses to the left, the taxed part in yellow"><svg class="l m" viewBox="0 0 640 '+h+'" aria-hidden="true">'+one(false)(640,h)+'</svg><svg class="s" viewBox="0 0 350 '+h+'" aria-hidden="true">'+one(true)(350,h)+'</svg></div>'})();
 const saved=R.plain-R.tax;
 return {out,sent:!made&&!(R.st+R.lt)?'Put in a date, a cost and what you received.':'Tax on '+(K.length>1?'all of it':'this')+': '+HL(I(R.tax))+'.'+(saved>0?' Your '+(R.st+R.lt>=1e5?W(R.st+R.lt)+' ':'')+'loss saves '+B(I(saved))+'.':R.tax===0&&made?' '+(free&&!n.s20&&!n.slab&&!n.ltoth?'Up to ₹1,25,000 of long-term gain on equity is free each year.':''):''),
  draw:pic,led:ledger([['Gains',I(made)],lossUsed?['Losses set against them',I(lossUsed),'less']:null,free?['Long-term equity gain that is free, up to ₹1,25,000',I(free),'less']:null,['Gain to be taxed',I(made-lossUsed-free),'sum'],
    n.s20?['Short-term on equity, '+I(n.s20)+' at 20%',I(n.s20*.2)]:null,n.lteq-free>0?['Long-term on equity, '+I(n.lteq-free)+' at 12.5%',I((n.lteq-free)*.125)]:null,n.ltoth?['Other long-term, '+I(n.ltoth)+' at 12.5%',I(n.ltoth*.125)]:null,n.slab?['At your slab rate, '+I(n.slab),'with your income']:null,R.vda?['Crypto, '+I(R.vda)+' at 30%',I(R.vda*.3)]:null,
    ['Tax, with cess'+(inc+made>5e6?' and any surcharge':''),I(R.tax),'total']]),
  more:tip,short:'Tax '+I(R.tax),ask:'Hello Aeterna, we have gains of '+W(made)+(R.st+R.lt?' and losses of '+W(R.st+R.lt):'')+' this year. The page says tax of '+I(R.tax)+'. Can the dates lower it?'}};

/* ================================================================ income tax: the form both pages share */
const DED=['c80','nps1b','d80self','d80parents','e80','g80','u80','otherDed'],GAIN=['stcg111A','ltcg112A','ltcgOther','stcgSlab','vda','lottery'];
function person(v){const p={};['salary','basic','hraRecd','rent','profTax','employerNPS','selfInterest','letRent','municipal','letInterest','business','interestSav','interestFD','dividends','otherIncome',...GAIN,...DED].forEach(k=>p[k]=clean(v[k]));
 p.age=v.age;p.resident=v.resident!=='0';p.metro=v.metro==='1';p.parentsSenior=v.parentsSenior==='1';return p}
/* the total of each folded group, shown on its own line */
function sums(p){const s=(...k)=>k.reduce((a,x)=>a+p[x],0),w=x=>x?W(x):'';return {s1:p.hraRecd||p.rent||p.employerNPS||p.profTax?'filled in':'',s2:p.letRent||p.selfInterest||p.letInterest?'filled in':'',s3:w(s('interestSav','interestFD','dividends','business','otherIncome')),s4:w(s(...GAIN)),s5:w(s(...DED))}}
V.tax=(v,c)=>{const p=person(v),{N,O,best,saving}=txBoth(p),win=best==='new'?N:O,lose=best==='new'?O:N,inc=N.gross;
 const base={...p,hraRecd:0,rent:0,profTax:0,selfInterest:0};DED.forEach(k=>base[k]=0);const old=x=>txCompute({...base,otherDed:x},'old').payable,auto=txCompute(base,'old').ded,mine=O.hra+Math.min(p.profTax,2500)*(p.salary?1:0)+Math.min(p.selfInterest,200000)+Math.max(0,O.ded-auto);
 // the deductions at which the two regimes cost the same
 let cross=null;const top=txCompute(base,'old').gtiNormal;if(N.payable>0&&old(top)<=N.payable){let lo=0,hi=top;if(old(0)<=N.payable)cross=0;else{for(let k=0;k<40;k++){const m=(lo+hi)/2;if(old(m)>N.payable)lo=m;else hi=m}cross=hi}}
 const mx=Math.min(top,Math.max(6e5,(cross||0)*1.35,mine*1.25));
 const pic=!inc||(!N.payable&&!O.payable)||mx<1e5?'':draw('Old-regime tax falls as deductions rise; '+(cross?'it meets the new regime at '+I(cross):'it does not meet the new regime'),(w,h,s)=>{const z=s?13:14,R=w-(s?6:8),t0=34,bot=h-24,hiT=Math.max(old(0),N.payable)||1,X=x=>R*x/mx,Y=t=>bot-(bot-t0)*t/hiT;let q=[],o='';for(let k=0;k<=60;k++)q.push(X(mx*k/60).toFixed(1)+' '+Y(old(mx*k/60)).toFixed(1));
   o+=ln(0,bot,R,bot,INK,1.5)+ln(0,Y(N.payable),R,Y(N.payable),TEAL,3)+'<path d="M'+q.join('L')+'" fill="none" stroke="#8A9A91" stroke-width="3"/>';
   const near=Y(old(0))>Y(N.payable)-26;o+=tx(R,Y(N.payable)+(near||Y(N.payable)<bot-60?-9:-9),'New regime '+I(N.payable),{a:'end',b:1,c:INK,z});if(!near)o+=tx(0,Y(old(0))-10,'Old regime, with no deductions '+I(old(0)),{b:1,c:INK2,z});
   const st=ticks(mx,s?3:5);st.forEach((k,i)=>{if(k&&X(k)<R-30)o+=tx(X(k),h-6,W(k),{a:'middle',c:GREY,z})});o+=tx(0,h-6,s?'0':'Deductions: 0',{c:GREY,z});
   if(cross>0&&cross<=mx){const e=X(cross)>R*.6?'end':'start';o+=ln(X(cross),Y(N.payable),X(cross),bot,INK,1,'3 4')+tx(X(cross)+(e==='end'?-9:9),bot-9,'level at '+W(cross),{a:e,c:INK,b:1,z})}
   return o+'<circle cx="'+Math.max(7,X(Math.min(mine,mx))).toFixed(1)+'" cy="'+Y(O.payable>hiT?hiT:O.payable).toFixed(1)+'" r="7" fill="'+YEL+'" stroke="'+INK+'" stroke-width="1.5"/>'+(mine>0?tx(X(mine)+12,Math.max(14,Y(O.payable)-12),'you: '+W(mine),{c:INK,b:1,z}):'')},168,176);
 const r2=(l,f,k)=>[l,[f(N),f(O)],k],row=(l,f,k,force)=>force||f(N)||f(O)?r2(l,x=>I(f(x)),k):null;
 const T=[];
 if(inc){const g=GAIN.slice(0,3).reduce((a,k)=>a+p[k],0);
  if(g&&N.total>TAXRULES.rebNew[0]&&p.resident){const w={...p};GAIN.slice(0,3).forEach(k=>w[k]=0);const w0=txCompute(w,'new'),own=N.payable-w0.payable-(N.t111+N.t112A+N.t112)*1.04;if(w0.reb>0&&own>1000)T.push('Your gains take total income past ₹12 lakh, so the new regime’s rebate is lost: '+B(I(own))+' more, beside the tax on the gains.')}
  if((p.hraRecd||p.rent)&&!p.basic)T.push('Put in basic pay too. The rent allowance cannot be worked out without it.');
  if(cross>0&&mine<cross&&best==='new')T.push('The old regime needs '+B(I(Math.ceil((cross-mine)/1000)*1000))+' more in deductions before it costs less.');else if(cross>0&&best==='old')T.push('The old regime stays lower while your deductions are above '+B(I(Math.ceil(cross/1000)*1000))+'.');else if(cross==null&&N.payable===0&&O.payable>0)T.push('The new regime already comes to nothing. No deduction can improve on it.');
  if(best==='old'){const k=150000-Math.min(p.c80,150000),s=k?O.payable-txCompute({...p,c80:150000},'old').payable:0;if(s>0)T.push('There is room for '+I(k)+' more under 80C (section 123). It would save '+B(I(s))+'.')}
  if(p.salary&&p.basic&&!p.employerNPS){const k=Math.round(.14*p.basic),s=N.payable-txCompute({...p,employerNPS:k},'new').payable;if(s>0)T.push('If your employer pays '+I(k)+' of your salary into NPS (14% of basic pay), the new regime falls by '+B(I(s))+'. That money is locked until you retire.')}}
 return {out:sums(p),sent:!inc?'Put in your salary, or any other income, to begin.':!N.payable&&!O.payable?'On '+B(W(inc))+' of income there is '+HL('no tax')+' in either regime.':!saving?'Both regimes come to the same: '+HL(I(N.payable))+' for the year.':
   'The '+HL(best+' regime')+' costs you less: '+B(I(win.payable))+' for the year. The '+(best==='new'?'old':'new')+' one costs '+B(I(saving))+' more.',
  draw:pic,led:!inc?'':ledger([row('Income',x=>x.gross,'',1),row('Standard deduction',x=>x.std,'less'),row('Rent allowance, tax-free part',x=>x.hra,'less'),p.profTax&&p.salary?['Professional tax',['₹0',I(Math.min(p.profTax,2500))],'less']:null,(()=>{const d=x=>x.gross-x.std-x.hra-(x===O&&p.salary?Math.min(p.profTax,2500):0)-x.gtiNormal-x.special;return Math.abs(d(N))+Math.abs(d(O))>1?['Off house property',[I(d(N)),I(d(O))],'less']:null})(),row('Other deductions',x=>x.ded,'less'),
    row('Taxed at slab rates',x=>x.normal,'sum',1),row('Taxed at rates of their own',x=>x.special),row('Tax at slab rates',x=>x.tN,'',1),row('Tax on gains, crypto, winnings',x=>x.tSpecial),row('Rebate',x=>x.reb,'less'),row('Surcharge',x=>x.sur),row('Cess, 4%',x=>x.cess),row('Tax for the year',x=>x.payable,'total',1),
    ['Share of your income',[P(inc?N.payable/inc*100:0),P(inc?O.payable/inc*100:0)]]],['','New regime','Old regime']),
  tips:T.length?'<ul class="cx-tips">'+T.map(t=>'<li>'+t+'</li>').join('')+'</ul>':'',short:!inc?'Put in your income':'New '+I(N.payable)+', old '+I(O.payable),
  ask:'Hello Aeterna, our income this year is about '+W(inc)+'. The page says '+I(N.payable)+' in the new regime and '+I(O.payable)+' in the old. Can the dates on our investments lower it?'}};

/* ================================================================ advance tax */
const DUE=[['2026-06-15',15],['2026-09-15',45],['2026-12-15',75],['2027-03-15',100]];
V.advance=(v,c)=>{const p=person(v),{N,O}=txBoth(p),R=v.axRegime==='old'?O:v.axRegime==='new'?N:O.payable<N.payable?O:N,reg=R===N?'new':'old',S={...p};['letRent','municipal','letInterest','business','interestSav','interestFD','dividends','otherIncome',...GAIN].forEach(k=>S[k]=0);
 const salTDS=v.axSal==='1'&&p.salary>0?txCompute(S,reg).payable:0,tax=R.payable,T=Math.max(0,tax-salTDS-clean(v.axTDS)),pres=v.axPres==='1',exempt=p.resident&&p.age!=='<60'&&!(p.business>0),paid=[0,1,2,3,4].map(i=>clean(v['axP'+i])),months=+v.axMon||4;
 // tax on gains, dividends and winnings, split by when they came; what is not dated counts as before 15 June
 const GF=[...GAIN,'dividends'],G=GF.reduce((a,i)=>a+p[i],0),P0={...p};GF.forEach(i=>P0[i]=0);const gTax=G?Math.min(T,Math.max(0,tax-txCompute(P0,reg).payable)):0,came=[1,2,3,4].map(i=>clean(v['axG'+i])),dated=came.reduce((a,b)=>a+b,0),per=G?gTax/Math.max(G,dated):0,
  opt={presumptive:pres,exempt,months,gains:[Math.max(0,G-dated)*per,...came.map(x=>x*per)]},A=txAdvance(T,paid,opt);
 let k=DUE.findIndex(d=>c.now<=d[0]);if(pres&&k>=0)k=3;const sum=a=>a.reduce((x,y)=>x+y,0);
 const fill=paid.slice();if(k>=0){for(let i=k;i<4;i++){const need=A.plan[i]-sum(fill.slice(0,i+1));if(need>0)fill[i]+=need}fill[4]+=Math.max(0,T-sum(fill))}
 const F=txAdvance(T,fill,opt),Z=txAdvance(T,paid.map((x,i)=>k<0||i<=k?x:0),opt),next=k<0?Math.max(0,T-A.cum[4]):Math.max(0,A.plan[k]-A.cum[k]),day=k<0?'':dmy(DUE[k][0]),out=sums(p),live=A.liable;
 DUE.forEach((d,i)=>{const pc=pres?(i<3?0:100):d[1];out['q'+i]=pc+'%';out['due'+i]=live?I(A.plan[i]):'₹0';const s=Math.max(0,A.plan[i]-A.cum[i]);out['sh'+i]=!live||!s?'<span>met</span>':k>=0&&i>k?I(s):B(I(s))});
 const pic=!live?'':draw('What should be paid by each of the four dates, and what has been',(w,h,s)=>{const z=s?13:14,bw=w/4,mx=Math.max(T,A.cum[3]),bot=h-22,top=24,H=x=>(bot-top)*x/mx;let o='';DUE.forEach((d,i)=>{const x=i*bw,W1=bw-(s?8:16),a=A.plan[i],q=Math.min(a,A.cum[i]);
   o+=rc(x,bot-H(a),W1,H(a),i<=k||k<0?YEL:'#DCE5DF')+rc(x,bot-H(q),W1,H(q),TEAL)+(i===k?'<path d="M'+x+' '+(bot-H(a)).toFixed(1)+'h'+W1.toFixed(1)+'V'+bot+'H'+x+'Z" fill="none" stroke="'+INK+'" stroke-width="2"/>':'')+tx(x,bot-H(a)-7,s&&T>=1e5?W(a):I(a),{b:i===k,c:INK,z})+tx(x,h-5,(s?dmy(d[0],false).replace(/([A-Z][a-z]{2})[a-z]+/,'$1'):dmy(d[0],false))+(i===k?', next':''),{c:i===k?INK:GREY,b:i===k,z})});return o+ln(0,bot,w,bot,INK,1.5)},150,160);
 const N2=[];if(live){if(F.interest>0)N2.push('Interest for the dates already missed: '+B(I(F.interest))+', even if the rest is paid on time. It goes in with the last of the tax.');else if(k>=0)N2.push('No interest so far.');
  if(k>=0&&Z.interest>F.interest)N2.push('Pay nothing more until '+(months===4?'July':['','April','May','June'][months])+' and the interest comes to about '+B(I(Z.interest))+'.');
  if(k>=0&&T-A.plan[3]>1&&T>A.cum[4])N2.push('Then '+B(I(Math.min(T-A.plan[3],T-A.cum[4])))+' by 31 March 2027, on what came after 15 March.');
  if(G&&!dated&&F.interest>0)N2.push('Your gains are counted as if they came before 15 June. Say when they came, under Gains: there is no interest for the dates before that.')}
 const reason=exempt&&T>=1e4?'A resident of 60 or more with no business income '+HL('does not pay advance tax')+'. Pay '+B(I(T))+' before you file the return.':!T?(tax?'Tax already deducted covers the year. There is '+HL('nothing more to pay')+'.':'There is '+HL('no tax')+' on this income.'):'After tax already deducted, '+B(I(T))+' is left. Under ₹10,000 there is '+HL('no advance tax')+'; pay it before you file the return.';
 return {out,sent:!live?reason:k<0?(next?'All four dates have passed. '+HL(I(next))+' is still to be paid.':'All four dates have passed, and the '+HL('year’s tax is paid')+'.'):next?'Pay '+HL(I(next))+' by '+B(day)+'.'+(A.cum[k]||A.plan[k]<T?' That is '+(pres?100:DUE[k][1])+'% of the year’s tax'+(A.cum[k]?', less what you have paid':'')+'.':' It is all of this year’s advance tax.'):'You are '+HL('up to date')+' until '+B(day)+'.',
  draw:pic,led:ledger([['Tax for the year, '+reg+' regime',I(tax)],salTDS?['Tax your employer deducts from salary',I(salTDS),'less']:null,clean(v.axTDS)?['Other tax already deducted',I(Math.min(clean(v.axTDS),Math.max(0,tax-salTDS))),'less']:null,[live?'To be paid in advance':'Left to pay',I(T),'total']]),
  tips:N2.length?'<ul class="cx-tips">'+N2.map(t=>'<li>'+t+'</li>').join('')+'</ul>':'',short:!live?'No advance tax':next?I(next)+(day?' by '+day.replace(' 2027','').replace(' 2026',''):' to pay'):'Up to date',
  ask:'Hello Aeterna, the page says we should pay '+(live&&next?I(next)+(day?' of advance tax by '+day:''):'no advance tax')+'. Can you check it with us?'}};
/*MORE*/
return {V,parse,W,I,grp,lot,gainsTax,MN};
})();
if(typeof module!=='undefined')module.exports=CX;

/* ================================================================ on the page */
if(typeof document!=='undefined')(function(){
'use strict';
var el=document.querySelector('[data-calc]'),name=el&&el.dataset.calc;if(!el||!CX.V[name]||!window.KT)return;
var all=function(s,r){return [].slice.call((r||document).querySelectorAll(s))},form=el.querySelector('.kt-in'),src=document.getElementById('n500'),t=new Date(),pad=function(x){return('0'+x).slice(-2)},
 ctx={X:src?JSON.parse(src.textContent):null,now:t.getFullYear()+'-'+pad(t.getMonth()+1)+'-'+pad(t.getDate())},touched=false,last=null;
/* our own small boxes ([data-x]): commas, "25 lakh", empty means nothing */
var small=all('[data-x]',el),named=function(){return all('input[id],select[id]',el).concat(all('.kt-ch input[type=radio]',el))};
function val(i){return i.dataset.x==='money'?Math.max(0,CX.parse(i.value)||0):i.value}
/* the address: only what differs from the page as it opens. It stays after the #, so it is never sent to us */
var first={};named().forEach(function(i){var k=i.type==='radio'?i.name:i.id;if(i.type!=='radio'||i.checked)first[k]=i.value});
var raw=function(i){return i.dataset.x==='money'||(i.closest('.kt-i'))?String(Math.round((CX.parse(i.value)||0)*100)/100):i.value},h=location.hash.slice(1),given=h.indexOf('=')>0?new URLSearchParams(h):null;
if(given){named().forEach(function(i){var k=i.type==='radio'?i.name:i.id;if(!given.has(k))return;var x=given.get(k);if(i.type==='radio')i.checked=i.value===x;else if(i.tagName==='SELECT'){if(all('option',i).some(function(o){return o.value===x}))i.value=x}
  else if(i.type==='date'){if(/^\d{4}-\d\d-\d\d$/.test(x))i.value=x}else if(CX.parse(x)!=null)i.value=i.dataset.x==='money'?CX.grp(Math.max(0,CX.parse(x))):x})}
function address(){var q=new URLSearchParams();named().forEach(function(i){var k=i.type==='radio'?i.name:i.id;if(i.type==='radio'&&!i.checked)return;var a=raw(i),b=first[k];if(i.type!=='date'&&i.tagName!=='SELECT'&&i.type!=='radio')b=String(CX.parse(b)||0);if(a!==b)q.set(k,a)});var s=q.toString();return location.pathname+location.search+(s?'#'+s:'')}
/* lines that can be added and removed (capital gains) */
var LN=all('[data-line]',el),cnt=el.querySelector('#n'),add=el.querySelector('[data-add]');
function lines(){if(!cnt)return;var n=Math.max(1,Math.min(LN.length,+cnt.value||1));LN.forEach(function(l,i){l.hidden=i>=n;var f=l.querySelector('[data-old]');if(f)f.hidden=!(l.querySelector('[data-k=a]').value==='eq'&&l.querySelector('[data-k=p]').value&&l.querySelector('[data-k=p]').value<'2018-02-01');l.querySelector('[data-del]').hidden=n<2});add.hidden=n>=LN.length}
if(cnt){add.addEventListener('click',function(){cnt.value=+cnt.value+1;lines();var l=LN[cnt.value-1],p=LN[cnt.value-2];['a','p','d'].forEach(function(k){l.querySelector('[data-k='+k+']').value=p.querySelector('[data-k='+k+']').value});changed();l.querySelector('select').focus()});
 LN.forEach(function(l,i){l.querySelector('[data-del]').addEventListener('click',function(){for(var j=i;j<LN.length-1;j++)all('[data-k]',LN[j]).forEach(function(f){f.value=LN[j+1].querySelector('[data-k='+f.dataset.k+']').value});all('[data-k]',LN[LN.length-1]).forEach(function(f){if(f.type!=='date'&&f.tagName!=='SELECT')f.value='0'});cnt.value=+cnt.value-1;lines();changed();add.focus()})})}
function run(kv){lines();var v={};for(var k in kv)v[k]=kv[k];
 all('.kt-f[data-kind]',form).forEach(function(f){var id=f.querySelector('.kt-i input').id,k=f.dataset.kind;if(k!=='money'){v[id]=Math.max(+f.dataset.lo,Math.min(+f.dataset.hi,v[id]));if(k!=='pct')v[id]=Math.round(v[id])}else v[id]=Math.max(0,v[id])});
 all('[data-x],[type=hidden]',el).forEach(function(i){if(i.id)v[i.id]=val(i);if(i.dataset.x==='money'){var bad=CX.parse(i.value)==null;i.toggleAttribute('aria-invalid',bad)}});
 var r=CX.V[name](v,ctx);last=r;['sent','draw','led','tips','more','past','note'].forEach(function(k){if(r[k]!=null)all('[data-slot="'+k+'"]').forEach(function(x){x.innerHTML=r[k]})});for(var o in r.out||{})all('[data-slot="'+o+'"]').forEach(function(x){x.innerHTML=r.out[o]});
 el.querySelector('.kt-sent').innerHTML=r.sent;if(touched)history.replaceState(null,'',address());return {short:r.short,ask:r.ask}}
KT.calc(name,run);
if(given)all('.kt-i input',form).forEach(function(i){i.dispatchEvent(new Event('blur'))});
function changed(){touched=true;form.dispatchEvent(new Event('change'))}
small.forEach(function(i){i.addEventListener('input',changed);if(i.dataset.x==='money'){i.addEventListener('focus',function(){if(val(i)===0&&i.value==='0')i.select()});i.addEventListener('blur',function(){if(CX.parse(i.value)!=null)i.value=CX.grp(val(i))})}});
form.addEventListener('input',function(){touched=true},true);form.addEventListener('change',function(){touched=true},true);
/* an emptied box that may be nothing means nothing */
all('.kt-f[data-kind=money][data-lo="0"] .kt-i input',form).forEach(function(i){i.addEventListener('blur',function(){if(i.value.trim()===''){i.value='0';i.dispatchEvent(new Event('input',{bubbles:true}))}},true)});
/* the goal's kind sets its price rise */
var kind=el.querySelector('#k'),rise=el.querySelector('#i');if(name==='goal'&&kind)kind.addEventListener('change',function(){rise.value=kind.value.split('-')[1];rise.dispatchEvent(new Event('input',{bubbles:true}));rise.dispatchEvent(new Event('blur'))});
/* a link that opens the page with these figures */
var ask=el.querySelector('.kt-ask');if(ask&&navigator.clipboard){var b=document.createElement('button');b.type='button';b.className='cx-copy';b.textContent='Copy a link to these figures';b.onclick=function(){navigator.clipboard.writeText(location.origin+address()).then(function(){b.textContent='Copied. Anyone with the link sees these figures.';setTimeout(function(){b.textContent='Copy a link to these figures'},3500)})};ask.appendChild(b)}
/* read one line of the drawing, by pointer or arrow keys */
function spell(i){var box=el.querySelector('[data-slot=draw]'),r=last&&last.read,n=r&&r.n;if(!r)return;i=Math.max(0,Math.min(n-1,i));box.dataset.at=i;var p=box.querySelector('[data-read]');if(p)p.textContent=r.text(i);all('svg',box).forEach(function(s){var k=s.querySelector('.cx-hit'),R=s.viewBox.baseVal.width-(s.classList.contains('s')?96:128),x=(i+.5)*R/n;if(k){k.style.display='';k.setAttribute('transform','translate('+x+' 0)')}})}
var box=el.querySelector('[data-slot=draw]');if(box&&last&&last.read){box.tabIndex=0;box.setAttribute('role','group');box.setAttribute('aria-label','The drawing. Arrow keys read one starting month at a time.');
 var pt=function(e){var s=all('svg',box).filter(function(x){return x.getBoundingClientRect().width})[0];if(!s||!last.read)return;var q=s.getBoundingClientRect(),w=s.viewBox.baseVal.width,R=w-(s.classList.contains('s')?96:128),x=(e.clientX-q.left)/q.width*w;if(x<=R+4&&e.clientY>=q.top&&e.clientY<=q.bottom)spell(Math.floor(x/R*last.read.n))};
 box.addEventListener('pointermove',pt);box.addEventListener('pointerdown',pt);box.addEventListener('keydown',function(e){var d={ArrowRight:1,ArrowLeft:-1,PageDown:12,PageUp:-12}[e.key];if(d){e.preventDefault();spell((box.dataset.at?+box.dataset.at:-1)+d)}})}
})();
