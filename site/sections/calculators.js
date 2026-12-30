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
/* ---- pieces, in the kit's own HTML */
function ledger(rows,head){return '<table class="kt-led">'+(head?'<thead><tr>'+head.map(h=>h?'<th scope="col">'+h+'</th>':'<td></td>').join('')+'</tr></thead>':'')+'<tbody>'+rows.filter(Boolean).map(r=>{const [l,a,k]=r,A=[].concat(a);
 return '<tr'+(k?' class="'+k+'"':'')+'><th scope="row">'+l+'</th>'+A.map(x=>'<td>'+(k==='less'&&x[0]==='₹'&&x!=='₹0'?'−':'')+x+'</td>').join('')+'</tr>'}).join('')+'</tbody></table>'}
function table(head,rows,fit){return '<table class="kt-tb '+(fit?'fit':'fold')+'" role="table"><thead role="rowgroup"><tr role="row">'+head.map((h,i)=>'<th scope="col" role="columnheader"'+(i?' class="n"':'')+'>'+h+'</th>').join('')+'</tr></thead><tbody role="rowgroup">'
 +rows.map(r=>'<tr role="row">'+r.map((x,i)=>i?'<td role="cell" class="n" data-h="'+head[i]+'">'+x+'</td>':'<th scope="row" role="rowheader">'+x+'</th>').join('')+'</tr>').join('')+'</tbody></table>'}
const INK='#10221C',INK2='#42544C',GREY='#55665E',TEAL='#0B4A3C',YEL='#F2B321',RULE='#CBD5CE';
const tx=(x,y,s,o={})=>'<text x="'+x.toFixed(1)+'" y="'+y.toFixed(1)+'" text-anchor="'+(o.a||'start')+'" fill="'+(o.c||INK2)+'" font-size="'+(o.z||14)+'"'+(o.b?' font-weight="600"':'')+'>'+s+'</text>',
 ln=(x,y,X,Y,c=RULE,w=1,d)=>'<path d="M'+x.toFixed(1)+' '+y.toFixed(1)+'L'+X.toFixed(1)+' '+Y.toFixed(1)+'" stroke="'+c+'" stroke-width="'+w+'"'+(d?' stroke-dasharray="'+d+'"':'')+' fill="none"/>';
/* drawings: only forms everyone reads. bars: [[name, value, words]]; me: the row that is the point, in yellow */
const bars=(rows,me)=>{const big=Math.max(...rows.map(r=>r[1]))||1;return '<ul class="kt-bars">'+rows.map(([n,v,t],i)=>'<li'+(i===me?' class="me"':'')+'><span>'+n+'</span><i style="'+(v>0?'--w:'+(v/big).toFixed(4):'width:0')+'"></i><b>'+t+'</b></li>').join('')+'</ul>'};
/* one graph over time, in two sizes (beside the inputs, and on a phone), each line named at its end.
   series: [[values, name, words, 'main'|'quiet']]; xs: [[position, words]]; mark: [series, position, words] in yellow */
function graph(label,series,xs,mark){const n=Math.max(...series.map(q=>q[0].length))-1,hi=Math.max(...series.flatMap(q=>q[0]))||1,one=(w,h,s)=>{const z=s?14:15,tk=ticks(hi,3),L=Math.max(...tk.map(t=>(t?W(t):'0').length))*(s?7:7.6)+8,R=w-Math.max(...series.map(q=>Math.max(q[1].length*(s?7.2:7.9),q[2].length*8.6)))-12,bot=h-26,X=i=>L+(R-L)*i/n,Y=v=>bot-(bot-18)*v/hi;let t='';
  tk.forEach(v=>t+=ln(L,Y(v),R,Y(v),v?RULE:INK,v?1:1.5)+tx(L-8,Y(v)+5,v?W(v):'0',{a:'end',c:GREY,z}));let free=1e9;xs.slice().reverse().forEach(([i,a])=>{const g=a.length*z*.56,l=X(i)-(i===0?0:i===n?g:g/2);if(l+g<free){t+=tx(X(i),h-6,a,{a:i===0?'start':i===n?'end':'middle',c:GREY,z});free=l-10}});
  const st=Math.max(1,Math.floor(n/(s?80:160)));series.forEach(([q,,,k])=>{const o=[];q.forEach((v,i)=>{if(i%st===0||i===q.length-1)o.push(X(i).toFixed(1)+' '+Y(v).toFixed(1))});t+='<path d="M'+o.join('L')+'" fill="none" stroke="'+(k==='quiet'?'#8A9A91':TEAL)+'" stroke-width="3" stroke-linejoin="round"/>'});
  const named=series.filter(q=>q[1]&&q[0].length-1===n),ys=apart(named.map(q=>Y(q[0][q[0].length-1])),48,20,bot-12);named.forEach((q,i)=>{if(q[1]&&q[0].length-1===n)t+=tx(R+10,ys[i],q[2],{b:1,c:INK,z:z+2})+tx(R+10,ys[i]+20,q[1],{z})});
  if(mark){const [q,i,a,under]=mark,x=X(i),y=Y(series[q][0][i]),aw=a.length*z*.52,off=s?36:48,left=!(series[q][0][i]>hi*.02)&&x-off-aw>L,e=left||x+14+aw>w;t+='<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="7" fill="'+YEL+'" stroke="'+INK+'" stroke-width="1.5"/>'+(a?tx(x+(left?-off:e?-13:13),y+(under?24:-11),a,{a:e?'end':'start',c:INK,b:1,z}).replace('<text ','<text stroke="#EDF1EE" stroke-width="5" paint-order="stroke" '):'')}return t};
 return '<div class="kt-dv" role="img" aria-label="'+label.replace(/<[^>]+>/g,'').replace(/"/g,'')+'"><svg class="l m" viewBox="0 0 552 236" aria-hidden="true">'+one(552,236,false)+'</svg><svg class="s" viewBox="0 0 350 230" aria-hidden="true">'+one(350,230,true)+'</svg></div>'}
function ticks(hi,n){const st=(k=>[1,2,2.5,5,10].map(m=>m*k).find(s=>hi/s<=n))(Math.pow(10,Math.floor(Math.log10(hi/n))));const o=[];for(let v=0;v<=hi*1.0001;v+=st)o.push(v);return o}
const apart=(ys,gap,lo,hi)=>{const o=ys.map((y,i)=>i).sort((a,b)=>ys[a]-ys[b]),r=[];let p=-1e9;o.forEach(i=>{r[i]=p=Math.max(ys[i],p+gap,lo)});let q=hi;o.slice().reverse().forEach(i=>{r[i]=q=Math.min(r[i],q);q-=gap});return r},
 yearsAxis=(Y,now)=>{const st=Y<=6?1:Y<=12?2:Y<=25?5:10,o=[[0,now||'Today']];for(let y=st;y<Y;y+=st)if(Y-y>=st*.7)o.push([y,pl(y,'year')]);o.push([Y,pl(Y,'year')]);return o.length>5?o.filter((x,i)=>i%2===0||i===o.length-1):o};
const V={},clean=x=>Math.max(0,isFinite(x)?+x:0);

/* ================================================================ 1. a monthly amount */
V.sip=(v,c)=>{const m=clean(v.m),n=Math.round(v.y)*12,g=v.s||0,r=v.r==null?10:v.r,inf=v.i==null?6:v.i,late=Math.min(Math.round(v.d||0),v.y-1),S=CALC.sip(m,n,r,g),real=S.bal/Math.pow(1+inf/100,n/12);
 if(!m)return {sent:'Put in an amount you could set aside each month.',draw:'',led:'',short:'Put in an amount',more:'',past:'',ask:'Hello Aeterna, how much should we put aside each month?'};
 const H=CALC.sipPast(c.X,m,n,g),lo=Math.min(...H),hi=Math.max(...H),mid=quant(H,.5),il=H.indexOf(lo),ih=H.indexOf(hi),below=H.filter(x=>x<S.put).length,over=H.filter(x=>x>=S.bal).length,e=(k,x)=>[k,W(x),(x<S.bal?'−':'+')+W(Math.abs(x-S.bal))];
 const alt=[['As above',W(S.bal),'']];if(r>2)alt.push(e('Return '+P(Math.min(3,r-2))+' a year lower',CALC.sip(m,n,Math.max(2,r-3),g).bal));if(g<25)alt.push(e('Raise the amount '+P(g+5)+' each year',CALC.sip(m,n,r,g+5).bal));alt.push(e(late?'Begin '+pl(late,'year')+' later, same last day':'Begin a year later, same last day',CALC.sip(m,n-12*(late||1),r,g).bal));alt.push(e('One more year',CALC.sip(m,n+12,r,g).bal));
 return {sent:B(I(m))+' a month for '+B(pl(n/12,'year'))+(g?', raised '+B(P(g))+' each year,':'')+' is '+B(W(S.put))+' put in. If it earns '+B(P(r))+' a year, it becomes '+HL(W(S.bal))+'.',
  draw:bars([['You put in',S.put,W(S.put)],['At '+P(r)+' a year',S.bal,W(S.bal)],['The past: lowest start',lo,W(lo)],['The past: middle',mid,W(mid)],['The past: highest start',hi,W(hi)]],1)
   +'<p class="cx-read">The past is this same plan in Indian shares, begun in each of '+H.length+' months since 1995. '+(below?below:'No plan')+' ended below the money put in.</p>',
  led:ledger([['You put in',I(S.put)],['Growth, at the return you chose',I(S.bal-S.put)],['In all',I(S.bal),'total'],['In today’s money, if prices rise '+P(inf)+' a year',I(real)]]),
  more:table(['If','It becomes','Difference'],alt,true),
  past:'<p>Of '+H.length+' starting months, the lowest was '+mon(il)+': '+W(lo)+' on '+W(S.put)+' put in. The middle one ended at '+W(mid)+'. The highest began in '+mon(ih)+': '+W(hi)+'. The return you chose, '+P(r)+', was matched or passed by '+over+' of them.</p>',
  short:W(S.bal)+' in '+pl(n/12,'year'),
  ask:'Hello Aeterna, we can put aside '+I(m)+' a month for '+pl(n/12,'year')+(g?', raising it '+P(g)+' a year':'')+'. Where should it go?'}};

/* ================================================================ 2. a price on a date */
/* the return a date can bear, until the visitor types one, by the page's own table (Where does the money wait?): under three years,
   three to seven, over seven */
const goalRate=n=>n<36?6:n<=84?7:10,goalWhy=n=>n<36?'Under three years away: deposits and short-term debt funds, about 6%.':n<=84?'Three to seven years away: mostly debt, a part in shares, about 7%.':'Over seven years away: mostly shares, about 10%, moving out before the date.';
V.goal=(v,c)=>{const N=c.now.split('-').map(Number),n=(v.gy-N[0])*12+(+v.gm-(N[1]-1)),own=/^ho/.test(v.k||'')?clean(v.dp==null?25:v.dp)/100:1,full=clean(v.p),price=full*own,r=v.r==null?goalRate(n):v.r,when=MN[v.gm]+' '+v.gy,have=clean(v.h),g=v.s||0;
 const stop=(t,s)=>({sent:t,draw:'',led:'',short:s,more:'',note:'',past:'',ask:'Hello Aeterna, we need money for a date and would like help with it.'});
 if(!full)return stop('Put in what it would cost today.','Put in a price');if(!price)return stop('Put in the share you will pay yourselves.','Put in your share');if(n<1)return stop('That month has passed. Choose one ahead of us.','Choose a later month');
 const G=CALC.goal(price,n,v.i,r,have,g),short=n<12,A=short?CALC.goal(price,n,v.i,0,have,0):G,dr=Math.min(3,r-2),L=CALC.goal(price,n,v.i,r-dr,have,g),a=Math.ceil(A.sip);
 const sv=[],co=[];{let b=have;const rm=CALC.mrate(short?0:r);for(let k=0;k<=n;k++){sv.push(b);co.push(price*Math.pow(1+v.i/100,k/12));b=(b+A.sip*Math.pow(1+(short?0:g)/100,Math.floor(k/12)))*(1+rm)}}
 const enough=A.need<=0;
 const yr=n>=24,xs=(yr?yearsAxis(Math.floor(n/12)).map(([y,t])=>[y*12,t]).filter(x=>n-x[0]>=6):[[0,'Today']]).concat([[n,MN[v.gm].slice(0,3)+' '+v.gy]]);   // the last date always has its name
 const pic=graph((own<1?'Your share of the price':'The price')+' rises to '+W(A.fv)+' by '+when+'; the savings grow to meet it',[[co,own<1?'Your share':'The price',W(A.fv),'quiet'],[sv,'Your savings',W(sv[n])]],xs,enough?null:[1,n,'']);
 const alt=[];if(!enough&&!short){const e=(k,x)=>[k,I(Math.ceil(x)),(x<A.sip?'−':'+')+I(Math.abs(Math.ceil(x)-a))];alt.push(['As above',I(a),''],...(dr>0?[e('Return '+P(dr)+' a year lower',L.sip)]:[]),e('Prices rise 2% a year faster',CALC.goal(price,n,v.i+2,r,have,g).sip),e('A year later',CALC.goal(price,n+12,v.i,r,have,g).sip),e('A tenth of today’s price already saved',CALC.goal(price,n,v.i,r,have+price*.1,g).sip))}
 let past='';if(n>=84&&n<=300&&!enough){const H=CALC.sipPast(c.X,A.sip,n,g),ok=H.filter((x,t)=>x+have*c.X[t+n]/c.X[t]>=A.fv).length;past='<p>Had it all gone into Indian shares, '+I(a)+' a month would have reached the price in '+ok+' of '+H.length+' starting months since 1995. That counts what has happened. It is not a chance of success.</p>'}
 const it=own<1?'Your '+P(own*100)+' will be about ':'It will cost about ';
 return {out:{why:goalWhy(n)},sent:enough?it+B(W(A.fv))+' in '+B(when)+'. What you have already saved '+HL('is enough')+' at that return, with '+W(A.hv-A.fv)+' over.':
   short?'That is '+B(pl(n,'month'))+' away. Keep it in the bank or a liquid fund, and put aside '+HL(I(a))+' a month.':
   it+B(W(A.fv))+' in '+B(when)+'. Put aside '+HL(I(a))+' a month'+(g?', raised '+B(P(g))+' each year':'')+'.'+(dr>0?' If returns are '+P(dr)+' a year lower, it takes '+B(I(Math.ceil(L.sip)))+'.':''),
  draw:pic,led:ledger([['Price today',I(full)],own<1?['Your share, '+P(own*100)+'. The rest is a loan',I(price)]:null,[(own<1?'That share in ':'Price in ')+when+', rising '+P(v.i)+' a year',I(A.fv)],have?['What you have saved, grown to that day',I(A.hv),'less']:null,have?['To be met',I(A.need),'sum']:null,enough?null:['Each month, for '+span(n),I(a),'total']]),
  more:alt.length?table(['If','Each month','Difference'],alt,true):'',past,
  note:short||enough||n>84?'':(k=>'<p>'+(r<=k?'The return is '+P(r)+' because':P(r)+' is a lot to ask when')+' the date is '+(n<36?'less than three years':'three to seven years')+' away. Money needed that soon should wait '+(n<36?'':'mostly ')+'in deposits and debt funds, which pay about that. Shares can be down on the day: of 323 five-year monthly plans in Indian shares begun since 1995, 18 ended below the money put in.'+(r>k?' Try '+P(k)+'.':'')+'</p>')(goalRate(n)),
  short:enough?'Already enough':I(a)+' a month',ask:'Hello Aeterna, we need '+W(price)+' in today’s money by '+when+(have?' and have '+W(have)+' saved':'')+'. The page says '+I(a)+' a month. Can you look at it with us?'}};

/* ================================================================ 3. living from it */
V.income=(v,c)=>{const C=clean(v.c),w=clean(v.w),Y=Math.round(v.y),e=+v.e/100,rise=v.i,q='Hello Aeterna, we have about '+W(C)+' and need '+I(w)+' a month for '+pl(Y,'year')+'. Can you look at this with us?';
 if(!C||!w)return {sent:!C?'Put in the money you would live from.':'Put in what you would take each month.',draw:'',led:'',short:'Put in both sums',more:'',past:'',ask:q};
 if(C<w)return {sent:'That is less than one month’s withdrawal.',draw:'',led:'',short:'Less than one month',more:'',past:'',ask:q};
 const run=x=>{const H=CALC.lastPast(c.X,C,x,rise,e,v.q,v.k,Y),d=H.map((h,i)=>[h.dead,i]).filter(h=>h[0]!=null).sort((a,b)=>a[0]-b[0]);const own=H.slice(0,Math.max(0,H.length-12*Y+1));return {H,ok:H.length-d.length,n:H.length,first:d[0],real:own.length,held:own.filter(h=>h.dead==null).length}},R=run(w),yrs=12*w/C*100,end=t=>t+1+12*Y>c.X.length;
 const steady=!e,F=R.first,amt=[Math.round(w*.8/500)*500,w,Math.round(w*1.2/500)*500],T=[run(amt[0]),R,run(amt[2])],rank=R.H.map((h,i)=>[h.dead==null?1e9:h.dead,h.left,i]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]),path=i=>CALC.lastPath(c.X,C,w,rise,e,v.q,v.k,Y,i),bad=rank[0],mid=rank[rank.length>>1],pb=path(bad[2]),pm=path(mid[2]),left=pm[Y],gone=bad[0]<1e9,
  pic=graph('The money left each year, in today’s money: from the lowest start and from the middle one',steady?[[pb,'Steady return',W(pb[Y])]]:[[pm,'Middle start',W(pm[Y])],[pb,gone?'':'Lowest start',gone?'':W(pb[Y]),'quiet']],yearsAxis(Y,'0'),gone?[steady?0:1,Math.ceil(bad[0]/12),'runs out']:null)
   +'<p class="cx-read">What is left each year, in today’s money.'+(steady?'':' Green is the middle one of all '+R.n+' starts; grey is the lowest, '+mon(bad[2]+1)+(gone?', gone after '+span(bad[0]):'')+'. A start that has not had '+Y+' years yet meets the years from 1995 over again after '+mon(c.X.length-1)+'. That is an assumption.')+'</p>';
 // the wide count leads: the starts with every year on record behind them overlap almost wholly, and flatter the plan
 const rows=+v.e===100?'all in shares':+v.e===50?'half in shares':v.e+'% in shares',part=R.ok/R.n,about=R.ok===R.n||!R.ok?'':part>=.95?', nearly all of them':part>.45&&part<.55?', about half':part<.05?', very few of them':', about '+Math.round(part*10)+' in 10',asked=B(I(w))+' a month from '+B(W(C))+(rise?', raised '+B(P(rise))+' a year,':'');
 return {sent:steady?(F?'Taking '+B(I(w))+' a month'+(rise?', raised '+B(P(rise))+' a year':'')+', '+B(W(C))+' lasts '+HL(span(F[0]))+' at a steady '+P(v.q)+'.':'Taking '+B(I(w))+' a month'+(rise?', raised '+B(P(rise))+' a year':'')+', '+B(W(C))+' '+HL('lasts all '+Y+' years')+' at a steady '+P(v.q)+'.'):
   'With '+rows+', '+asked+' lasted '+pl(Y,'year')+' in '+HL(R.ok+' of '+R.n)+' starts since 1995'+about+'.'+(F?' At worst it ran out after '+B(span(F[0]))+'.':''),
  draw:pic,
  led:'<table class="kt-tb fit cx-three"><thead><tr><th scope="col">If you take</th>'+(steady?'<th scope="col" class="n">It lasted</th>':'<th scope="col" class="n">Every start</th>'+(R.real?'<th scope="col" class="n">Real years only</th>':''))+'<th scope="col" class="n">Soonest it ran out</th></tr></thead><tbody>'+amt.map((x,i)=>'<tr'+(i===1?' class="me"':'')+'><th scope="row">'+I(x)+'</th>'+(steady?'<td class="n">'+(T[i].first?'no':'yes')+'</td>':'<td class="n">'+T[i].ok+'&nbsp;of&nbsp;'+T[i].n+'</td>'+(R.real?'<td class="n">'+T[i].held+'&nbsp;of&nbsp;'+T[i].real+'</td>':''))+'<td class="n">'+(T[i].first?span(T[i].first[0]).replace(/ (months?)$/,'&nbsp;$1'):'never')+'</td></tr>').join('')+'</tbody></table>',
  more:'',past:(steady?'':'<p>'+(R.real?'Only '+pl(R.real,'start')+' '+(R.real===1?'has':'have')+' '+pl(Y,'real year')+' behind '+(R.real===1?'it':'them')+', and the money lasted in '+R.held+'. That count flatters: they began within '+span(R.real)+' of each other and share almost all the same years, so read them as one stretch of history and not as '+R.real+' separate tests. ':'No start since 1995 has had '+Y+' years yet. ')+'To test the other '+(R.n-R.real)+' too, this page sends them round again from January 1995 when the record ends. Nobody knows what those years will bring.</p>')+'<p>In the first year you take '+P(yrs)+' of the money. '+(steady?'With nothing in shares there is one path, the same whenever you begin.':'In the middle case, '+(left>0?W(left)+' in today’s money was left after '+Y+' years.':'nothing was left after '+Y+' years.')
    +(F?' The soonest it ran out was after '+span(F[0])+', beginning in '+mon(F[1]+1)+(end(F[1])?', carrying on from January 1995 once the record ended':'')+'.':''))+'</p>',
  short:steady?(F?'Lasts '+span(F[0]):'Lasts all '+Y+' years'):'Lasted in '+R.ok+' of '+R.n+', '+rows,ask:q}};

/* ================================================================ 4. tax on gains, with losses */
const AS={eq:['Equity fund, listed share',12,'s20','lteq'],debt:['Debt fund',24,'slab','ltoth'],gold:['Gold or foreign-share fund, some hybrids',24,'slab','ltoth'],listed:['Listed bond, gold or silver ETF',12,'slab','ltoth'],ubond:['Unlisted or market-linked bond',null,'slab',null],unl:['Unlisted or foreign share',24,'slab','ltoth'],metal:['Gold, silver, jewellery',24,'slab','ltoth'],vda:['Crypto',null,'vda',null]};
/* one line: how long it was held, how it is taxed, the gain */
function lot(a,p,d,cost,got,f){const A=AS[a]||AS.eq,ok=/^\d{4}-\d\d-\d\d$/;if(!ok.test(p)||!ok.test(d))return {err:'Put in both dates.'};if(d<p)return {err:'The second date is before the first.'};
 const never=A[1]==null||(a==='debt'&&p>='2023-04-01'),from=never?null:CALC.iso(CALC.day(CALC.addMonths(p,A[1]))+1),long=!never&&d>=from;let base=cost;
 if(a==='eq'&&p<'2018-02-01'&&f>0)base=Math.max(cost,Math.min(f,got));return {gain:got-base,long,kind:long?A[3]:A[2],from:long?null:from,never,name:A[0],base,out:d<'2026-04-01'||d>'2027-03-31'}}
const RATE={s20:'20%',slab:'your slab rate',lteq:'12.5%',ltoth:'12.5%',vda:'30%'};
function gainsTax(L,inc,reg,bs,bl,resident=true){const g={s20:0,slab:0,lteq:0,ltoth:0};let vda=0,st=bs,lt=bl;L.forEach(x=>{if(x.kind==='vda')vda+=Math.max(0,x.gain);else if(x.gain>=0)g[x.kind]+=x.gain;else if(x.long)lt-=x.gain;else st-=x.gain});
 const base=txCompute({otherIncome:inc,resident},reg).payable,tax=n=>txCompute({otherIncome:inc,resident,stcg111A:n.s20,ltcg112A:n.lteq,ltcgOther:n.ltoth,stcgSlab:n.slab,vda},reg).payable-base,perm=a=>a.length<2?[a]:a.flatMap((x,i)=>perm(a.filter((_,j)=>j!==i)).map(r=>[x,...r]));
 let best=null;const O=st>0?perm(['slab','s20','ltoth','lteq']):[undefined],Q=lt>0?perm(['ltoth','lteq']):[undefined];for(const q of Q)for(const o of O){const n=CALC.setoff(g,st,lt,TAXRULES.ltcgEx,o,q),t=tax(n);if(!best||t<best.tax)best={tax:t,n}}
 return {g,st,lt,vda,tax:best.tax,n:best.n,plain:tax(g)}}
V.gains=(v,c)=>{const L=[];for(let i=1;i<=+v.n;i++){const x=lot(v['a'+i],v['p'+i],v['d'+i],clean(v['c'+i]),clean(v['g'+i]),clean(v['f'+i]));x.i=i;if(!x.err&&!clean(v['g'+i]))x.err='Put in what you received. This line is left out until then.';L.push(x)}
 const out={},say=x=>x.err?x.err:x.out?'Not in this tax year (1 April 2026 to 31 March 2027). Left out.':(x.gain<0?'Loss ':'Gain ')+B(I(Math.abs(x.gain)))+(x.kind==='vda'?', at 30%':(x.long?', long term':', short term')+(x.gain>0?', at '+RATE[x.kind]:''))+(x.from&&x.gain>0?'. Long term from '+dmy(x.from):'');
 for(let i=1;i<=8;i++)out['l'+i]=L[i-1]?say(L[i-1]):'';
 const K=L.filter(x=>!x.err&&!x.out),inc=clean(v.inc),reg=v.reg==='old'?'old':'new',resident=v.res!=='0',bs=clean(v.bs),bl=clean(v.bl),R=gainsTax(K,inc,reg,bs,bl,resident),n=R.n,made=R.g.s20+R.g.slab+R.g.lteq+R.g.ltoth+R.vda,lossUsed=R.st+R.lt-n.stl-n.ltl,free=Math.min(TAXRULES.ltcgEx,n.lteq),carry=n.stl+n.ltl;
 // what is under the year's first slab is free, and gains fill it when other income does not: the engine takes them in this order
 const whole=txCompute({otherIncome:inc+n.slab,resident,stcg111A:n.s20,ltcg112A:n.lteq,ltcgOther:n.ltoth,vda:R.vda},reg),first=(reg==='new'?TAXRULES.newSlabs:TAXRULES.oldSlabs['<60'])[0][0],mine=txCompute({otherIncome:inc,resident},reg);
 let gap=resident?Math.max(0,first-mine.normal):0;const under=x=>{const k=Math.min(gap,x);gap-=k;return x-k},due={slab:under(n.slab),s20:under(n.s20),lteq:under(n.lteq-free),ltoth:under(n.ltoth)},cover=n.slab+n.s20+n.lteq-free+n.ltoth-due.slab-due.s20-due.lteq-due.ltoth,spared=Math.round(whole.reb-mine.reb),toTax=made-lossUsed-free-cover;
 // one later date that lowers it, inside the same tax year
 let tip='';{let b=null;K.forEach(x=>{if(!x.from||x.gain<=0||x.from>'2027-03-31')return;const k={eq:'lteq'}[v['a'+x.i]]||'ltoth',t=gainsTax(K.map(y=>y===x?{...x,long:true,kind:k}:y),inc,reg,bs,bl,resident).tax;if(R.tax-t>100&&(!b||t<b.t))b={t,x}});
  if(b)tip='<p>Redeem line '+b.x.i+' on or after '+B(dmy(b.x.from))+' in place of '+dmy(v['d'+b.x.i])+', at the same value, and the tax falls by '+B(I(R.tax-b.t))+'.</p>'}
 if(!resident&&made>0)tip+='<p>For an NRI there is no rebate and no unused exemption to set against a gain. Tax is taken off before you are paid, and counts towards this.</p>';
 if(resident&&R.tax>0&&made>0&&txCompute({otherIncome:inc},reg).reb>0){const own=txCompute({otherIncome:inc+n.slab},reg).payable;if(!own&&txCompute({otherIncome:inc,stcg111A:n.s20,ltcg112A:n.lteq,ltcgOther:n.ltoth,stcgSlab:n.slab},reg).reb<1)tip+='<p>These gains take your total income past the rebate’s limit, so tax on your other income begins too. It is counted here, as the Act is worded. The tax department’s own return form for 2025-26 did not count gains, so your final tax can be lower.</p>'}
 if(carry>0)tip+='<p>'+B(I(carry))+' of loss is not used. It carries forward for eight tax years, if the return is filed on time.</p>';
 const saved=R.plain-R.tax;
 return {out,sent:!made&&!(R.st+R.lt)?'Put in a date, a cost and what you received.':'Tax on '+(K.length>1?'all of it':'this')+': '+HL(I(R.tax))+'.'+(saved>0?' Your '+(R.st+R.lt>=1e5?W(R.st+R.lt)+' ':'')+'loss saves '+B(I(saved))+'.':R.tax===0&&made?' '+(cover?'Your other income leaves '+B(I(cover))+' of the year’s exemption unused, and the gain fills it.':free&&!n.s20&&!n.slab&&!n.ltoth?'Up to ₹1,25,000 of long-term gain on equity is free each year.':spared>0?'The rebate covers it.':''):''),
  draw:!made?'':bars([['Gains',made,I(made)],['Left to tax',toTax,I(toTax)],['Tax',R.tax,I(R.tax)]],2),led:ledger([['Gains',I(made)],lossUsed?['Losses set against them',I(lossUsed),'less']:null,free?['Long-term equity gain that is free, up to ₹1,25,000',I(free),'less']:null,cover?['Your exemption for the year, not used by other income',I(cover),'less']:null,['Gain to be taxed',I(toTax),'sum'],
    due.s20?['Short-term on equity, '+I(due.s20)+' at 20%',I(due.s20*.2)]:null,due.lteq>0?['Long-term on equity, '+I(due.lteq)+' at 12.5%',I(due.lteq*.125)]:null,due.ltoth?['Other long-term, '+I(due.ltoth)+' at 12.5%',I(due.ltoth*.125)]:null,due.slab?['At your slab rate, '+I(due.slab),'with your income']:null,spared>0?['The rebate for a smaller income',I(spared),'less']:null,R.vda?['Crypto, '+I(R.vda)+' at 30%',I(R.vda*.3)]:null,
    ['Tax, with cess'+(inc+made>5e6?' and any surcharge':''),I(R.tax),'total']]),
  more:tip,short:'Tax '+I(R.tax),ask:'Hello Aeterna, we have gains of '+W(made)+(R.st+R.lt?' and losses of '+W(R.st+R.lt):'')+' this year. The page says tax of '+I(R.tax)+'. Can the dates lower it?'}};

/* ================================================================ income tax: the form both pages share */
const DED=['c80','nps1b','d80self','d80parents','e80','g80','u80','otherDed'],GAIN=['stcg111A','ltcg112A','ltcgOther','stcgSlab','vda','lottery'];
function person(v){const p={};['salary','basic','hraRecd','rent','profTax','employerNPS','selfInterest','letRent','municipal','letInterest','business','interestSav','interestFD','dividends','otherIncome',...GAIN,...DED].forEach(k=>p[k]=clean(v[k]));
 p.age=v.age;p.resident=v.resident!=='0';p.metro=v.metro==='1';p.parentsSenior=v.parentsSenior==='1';return p}
/* the total of each folded group, shown on its own line */
function sums(p){const s=(...k)=>k.reduce((a,x)=>a+p[x],0),w=x=>x?W(x):'';return {rentneed:p.rent&&!(p.basic&&p.hraRecd)?'Add '+(p.basic?'the rent allowance (HRA) you receive':p.hraRecd?'basic pay':'basic pay and HRA')+' to count your rent. It counts in the old regime.':'',s1:p.hraRecd||p.rent||p.employerNPS||p.profTax?'filled in':'',s2:p.letRent||p.selfInterest||p.letInterest?'filled in':'',s3:w(s('interestSav','interestFD','dividends','business','otherIncome')),s4:w(s(...GAIN)),s5:w(s(...DED))}}
V.tax=(v,c)=>{const p=person(v),{N,O,best,saving}=txBoth(p),win=best==='new'?N:O,lose=best==='new'?O:N,inc=N.gross;
 const base={...p,hraRecd:0,rent:0,profTax:0,selfInterest:0};DED.forEach(k=>base[k]=0);const old=x=>txCompute({...base,otherDed:x},'old').payable,auto=txCompute(base,'old').ded,mine=O.hra+Math.min(p.profTax,2500)*(p.salary?1:0)+Math.min(p.selfInterest,200000)+Math.max(0,O.ded-auto);
 // the deductions at which the two regimes cost the same
 let cross=null;const top=txCompute(base,'old').gtiNormal;if(N.payable>0&&old(top)<=N.payable){let lo=0,hi=top;if(old(0)<=N.payable)cross=0;else{for(let k=0;k<40;k++){const m=(lo+hi)/2;if(old(m)>N.payable)lo=m;else hi=m}cross=hi}}
 const pic=!inc||(!N.payable&&!O.payable)?'':bars([['New regime',N.payable,I(N.payable)],['Old regime',O.payable,I(O.payable)]],best==='new'?0:1);
 const r2=(l,f,k)=>[l,[f(N),f(O)],k],row=(l,f,k,force)=>force||f(N)||f(O)?r2(l,x=>I(f(x)),k):null;
 const T=[];
 if(inc){const g=GAIN.slice(0,3).reduce((a,k)=>a+p[k],0);
  if(g&&N.total>TAXRULES.rebNew[0]&&p.resident){const w={...p};GAIN.slice(0,3).forEach(k=>w[k]=0);const w0=txCompute(w,'new'),own=N.payable-w0.payable-(N.t111+N.t112A+N.t112)*1.04;if(w0.reb>0&&own>1000)T.push('Your gains take total income past ₹12 lakh, so the new regime’s rebate is lost: '+B(I(own))+' more, beside the tax on the gains. The Act counts gains towards the ₹12 lakh; the tax department’s own return form for 2025-26 did not, so your final tax can be lower.')}
  if(p.employerNPS&&p.salary&&!p.basic)T.push('Put in basic pay too. Employer’s NPS is free only up to 14% of basic pay (10% in the old regime); without it, this page counts the share of your whole salary, which can be too much.');
  if((p.hraRecd||p.rent)&&!p.basic)T.push('Put in basic pay too. The rent allowance cannot be worked out without it.');
  if(cross>0&&mine<cross&&best==='new')T.push('The old regime needs '+B(I(Math.ceil((cross-mine)/1000)*1000))+' more in deductions before it costs less.');else if(cross>0&&best==='old')T.push('The old regime stays lower while your deductions are above '+B(I(Math.ceil(cross/1000)*1000))+'.');else if(cross==null&&N.payable===0&&O.payable>0)T.push('The new regime already comes to nothing. No deduction can improve on it.');
  if(best==='old'){const k=150000-Math.min(p.c80,150000),s=k?O.payable-txCompute({...p,c80:150000},'old').payable:0;if(s>0)T.push('There is room for '+I(k)+' more under 80C (section 123). It would save '+B(I(s))+'.')}
  if(p.salary&&p.basic&&!p.employerNPS){const k=Math.round(.14*p.basic),s=N.payable-txCompute({...p,employerNPS:k},'new').payable;if(s>0)T.push('If your employer pays '+I(k)+' of your salary into NPS (14% of basic pay), the new regime falls by '+B(I(s))+'. That money is locked until you retire.')}}
 return {out:sums(p),sent:!inc?'Put in your salary, or any other income, to begin.':!N.payable&&!O.payable?'On '+B(W(inc))+' of income there is '+HL('no tax')+' in either regime.':!saving?'On an income of '+B(W(inc))+', both regimes come to the same: '+HL(I(N.payable))+' for the year.':
   'On '+(p.salary&&inc===p.salary?'a salary':'an income')+' of '+B(W(inc))+', the '+HL(best+' regime')+' costs you less: '+B(I(win.payable))+' for the year. The '+(best==='new'?'old':'new')+' one costs '+B(I(saving))+' more.',
  draw:pic,led:!inc?'':ledger([row('Income',x=>x.gross,'',1),row('Standard deduction',x=>x.std,'less'),row('Rent allowance, tax-free part',x=>x.hra,'less'),p.profTax&&p.salary?['Professional tax',['₹0',I(Math.min(p.profTax,2500))],'less']:null,(()=>{const d=x=>x.gross-x.std-x.hra-(x===O&&p.salary?Math.min(p.profTax,2500):0)-x.gtiNormal-x.special;return Math.abs(d(N))+Math.abs(d(O))>1?['Off house property',[I(d(N)),I(d(O))],'less']:null})(),row('Other deductions',x=>x.ded,'less'),
    row('Taxed at slab rates',x=>x.normal,'sum',1),row('Taxed at rates of their own',x=>x.special),row('Tax at slab rates',x=>x.tN,'',1),row('Tax on gains, crypto, winnings',x=>x.tSpecial),row('Rebate',x=>x.reb,'less'),row('Surcharge',x=>x.sur),row('Cess, 4%',x=>x.cess),row('Tax for the year',x=>x.payable,'total',1),
    ['Share of your income',[P(inc?N.payable/inc*100:0),P(inc?O.payable/inc*100:0)]]],['','New regime','Old regime']),
  tips:T.length?'<ul class="cx-tips">'+T.map(t=>'<li>'+t+'</li>').join('')+'</ul>':'',short:!inc?'Put in your income':'New '+I(N.payable)+', old '+I(O.payable),
  ask:'Hello Aeterna, our income this year is about '+W(inc)+'. The page says '+I(N.payable)+' in the new regime and '+I(O.payable)+' in the old. Can the dates on our investments lower it?'}};

/* ================================================================ advance tax */
const DUE=[['2026-06-15',15],['2026-09-15',45],['2026-12-15',75],['2027-03-15',100]];
V.advance=(v,c)=>{const p=person(v),{N,O}=txBoth(p),R=v.axRegime==='old'?O:v.axRegime==='new'?N:O.payable<N.payable?O:N,reg=R===N?'new':'old',S={...p};['letRent','municipal','letInterest','business','interestSav','interestFD','dividends','otherIncome',...GAIN].forEach(k=>S[k]=0);
 const salTDS=v.axSal==='1'&&p.salary>0?txCompute(S,reg).payable:0,tax=R.payable,T=Math.max(0,tax-salTDS-clean(v.axTDS)),all5=[0,1,2,3,4].reduce((a,i)=>a+clean(v['axP'+i]),0),back=Math.round(salTDS+clean(v.axTDS)+all5-tax),pres=v.axPres==='1',exempt=p.resident&&p.age!=='<60'&&!(p.business>0),paid=[0,1,2,3,4].map(i=>clean(v['axP'+i])),months=+v.axMon||4;
 // tax on gains, dividends and winnings, split by when they came; what is not dated counts as before 15 June
 const GF=[...GAIN,'dividends'],G=GF.reduce((a,i)=>a+p[i],0),P0={...p};GF.forEach(i=>P0[i]=0);const gTax=G?Math.min(T,Math.max(0,tax-txCompute(P0,reg).payable)):0,came=[1,2,3,4].map(i=>clean(v['axG'+i])),dated=came.reduce((a,b)=>a+b,0),per=G?gTax/Math.max(G,dated):0,
  opt={presumptive:pres,exempt,months,gains:[Math.max(0,G-dated)*per,...came.map(x=>x*per)]},A=txAdvance(T,paid,opt);
 let k=DUE.findIndex(d=>c.now<=d[0]);if(pres&&k>=0)k=3;const sum=a=>a.reduce((x,y)=>x+y,0);
 const fill=paid.slice();if(k>=0){for(let i=k;i<4;i++){const need=A.plan[i]-sum(fill.slice(0,i+1));if(need>0)fill[i]+=need}fill[4]+=Math.max(0,T-sum(fill))}
 const F=txAdvance(T,fill,opt),Z=txAdvance(T,paid.map((x,i)=>k<0||i<=k?x:0),opt),next=k<0?Math.max(0,T-A.cum[4]):Math.max(0,A.plan[k]-A.cum[k]),day=k<0?'':dmy(DUE[k][0]),out=sums(p),live=A.liable;
 DUE.forEach((d,i)=>{const pc=pres?(i<3?0:100):d[1];out['q'+i]=pc+'%';out['due'+i]=live?I(A.plan[i]):'₹0';const s=Math.max(0,A.plan[i]-A.cum[i]);out['sh'+i]=!live||!s?'<span>met</span>':k>=0&&i>k?I(s):B(I(s))});
 // four plain bars, one for each date; the next one is the point
 const four=(w,h,s)=>{const z=s?14:15,bw=w/4,top=T?h-46:0,mx=Math.max(1,...A.plan);return DUE.map((d,i)=>{const x=i*bw,hh=top*A.plan[i]/mx,on=i===k;return '<rect x="'+x.toFixed(1)+'" y="'+(h-22-hh).toFixed(1)+'" width="'+(bw-(s?10:22)).toFixed(1)+'" height="'+hh.toFixed(1)+'" fill="'+(on?YEL:'#5E897A')+'"/>'+tx(x,h-29-hh,(s?W:I)(A.plan[i]),{b:on,c:INK,z})+tx(x,h-5,s?dmy(d[0],false).replace(/( [A-Z][a-z]{2})[a-z]+/,'$1'):dmy(d[0],false),{c:on?INK:GREY,b:on,z})}).join('')+ln(0,h-22,w-(s?10:22),h-22,INK,1.5)},
  pic=!live?'':'<div class="kt-dv" role="img" aria-label="What should be paid in all by each of the four dates"><svg class="l m" viewBox="0 0 552 124" aria-hidden="true">'+four(552,124,false)+'</svg><svg class="s" viewBox="0 0 350 124" aria-hidden="true">'+four(350,124,true)+'</svg></div>';
 const N2=[];if(live){if(F.interest>0)N2.push('Interest for the dates already missed: '+B(I(F.interest))+', even if the rest is paid on time. It goes in with the last of the tax.');else if(k>=0)N2.push('No interest so far.');
  if(k>=0&&Z.interest>F.interest)N2.push('Pay nothing more until '+(months===4?'July':['','April','May','June'][months])+' and the interest comes to about '+B(I(Z.interest))+'.');
  if(k>=0&&T-A.plan[3]>1&&T>A.cum[4])N2.push('Then '+B(I(Math.min(T-A.plan[3],T-A.cum[4])))+' by 31 March 2027, on what came after 15 March.');
  if(G&&!dated&&F.interest>0)N2.push('Your gains are counted as if they came before 15 June. Say when they came, under Gains: there is no interest for the dates before that.')}
 // more has been deducted or paid than the year owes: it comes back only through the return
 const file='31 '+(p.business>0?'August':'July')+' 2027',refund=back>0&&(!T||A.cum[4]>=T);
 const reason=exempt&&T>=1e4?'A resident of 60 or more with no business income '+HL('does not pay advance tax')+'. Pay '+B(I(T))+' before you file the return.':!T?(tax?'Tax already deducted covers the year. There is '+HL('nothing more to pay')+'.':'There is '+HL('no tax')+' on this income.'):'After tax already deducted, '+B(I(T))+' is left. Under ₹10,000 there is '+HL('no advance tax')+'; pay it before you file the return.';
 return {out,sent:refund?'There is '+B('nothing more to pay')+'. '+HL(I(back))+' to claim back in your return, by '+B(file)+'.':!live?reason:k<0?(next?'All four dates have passed. '+HL(I(next))+' is still to be paid.':'All four dates have passed, and the '+HL('year’s tax is paid')+'.'):next?'Pay '+HL(I(next))+' by '+B(day)+'.'+(A.cum[k]||A.plan[k]<T?' That is '+(pres?100:DUE[k][1])+'% of the year’s tax'+(A.cum[k]?', less what you have paid':'')+'.':' It is all of this year’s advance tax.'):'You are '+HL('up to date')+' until '+B(day)+'.',
  draw:pic,led:ledger([['Tax for the year, '+reg+' regime',I(tax)],salTDS?['Tax your employer deducts from salary',I(salTDS),'less']:null,clean(v.axTDS)?['Other tax already deducted',I(clean(v.axTDS)),'less']:null,refund&&all5?['Advance tax you have paid',I(all5),'less']:null,refund?['To claim back',I(back),'total']:[live?'To be paid in advance':'Left to pay',I(T),'total']]),
  tips:N2.length?'<ul class="cx-tips">'+N2.map(t=>'<li>'+t+'</li>').join('')+'</ul>':'',short:refund?I(back)+' to claim back':!live?'No advance tax':next?I(next)+(day?' by '+day.replace(' 2027','').replace(' 2026',''):' to pay'):'Up to date',
  ask:refund?'Hello Aeterna, the page says '+I(back)+' of tax should come back to us. Can you check it with us?':'Hello Aeterna, the page says we should pay '+(live&&next?I(next)+(day?' of advance tax by '+day:''):'no advance tax')+'. Can you check it with us?'}};
/* ================================================================ enough to stop working */
V.retire=(v,c)=>{const n=Math.round(v.t)-Math.round(v.a),Y=Math.round(v.u)-Math.round(v.t),S=clean(v.m),O=clean(v.o||0),H=clean(v.h),q='Hello Aeterna, we spend about '+I(S)+' a month, want to stop work at '+v.t+' and have '+W(H)+' saved. Can you look at this with us?',
  stop=(t,s)=>({sent:t,draw:'',led:'',more:'',short:s,ask:q});if(n<0)return stop('The age you stop at is behind you. Put in your age today for both, if you have stopped already.','Check the ages');if(Y<1)return stop('Plan for at least a year after you stop.','Check the ages');
 if(O>=S)return stop('Your other income covers the spending. '+HL('Nothing more is needed')+' for daily life, if that income rises with prices.','Covered');
 const f=(d={})=>CALC.retire(S,n,Y,d.i==null?v.i:d.i,d.r==null?v.r:d.r,d.q==null?v.q:d.q,O,H,v.s||0),R=f(),done=R.gap<=0,grown=H*Math.pow(1+v.r/100,n),dr=Math.min(3,v.r-2),rm=CALC.mrate(v.r),c2=CALC.mrate(v.q),bal=[H];let b=H,a=R.sip;for(let k=0;k<12*n;k++){if(k&&k%12===0)a*=1+(v.s||0)/100;b=(b+a)*(1+rm);if((k+1)%12===0)bal.push(b)}
 b=Math.max(R.sum,bal[n]);if(!n)bal[0]=b;let w=R.w;for(let k=0;k<12*Y;k++){if(k&&k%12===0)w*=1+v.i/100;b=(b-w)*(1+c2);if((k+1)%12===0)bal.push(Math.max(0,b))}
 const e=(k,x)=>[k,W(x.sum),n?I(Math.ceil(x.sip)):W(x.gap)],xs=[[0,'Age '+v.a],[n,'Age '+v.t],[n+Y,'Age '+v.u]].filter((x,i)=>i!==1||(n>=(n+Y)*.2&&Y>=(n+Y)*.2));
 return {sent:(n?B(I(S-O))+' a month today will be '+B(I(R.w))+' when you are '+v.t+'. To draw that':'To draw '+B(I(S-O))+' a month')+' until '+v.u+', rising with prices, takes about '+HL(W(R.sum))+(done?'. What you have saved '+HL('gets there')+(grown>R.sum?', with '+B(W(grown-R.sum))+' over':'')+'.':n?': '+B(I(Math.ceil(R.sip)))+' a month from now.':'. You have '+B(W(H))+'.'),
  draw:graph('Savings rise until you stop work at '+v.t+' and are drawn down to nothing by '+v.u,[[bal,done?'left at '+v.u:'at '+v.u,W(bal[n+Y])]],xs,[0,n,W(bal[n])+' at '+v.t,true]),
  led:ledger([['Spending in the first month, prices up '+P(v.i)+' a year',I(R.w)],['Needed on the day you stop',I(R.sum),'sum'],H?['Your savings, grown to that day',I(grown),'less']:null,done&&grown>R.sum?['Left over',I(grown-R.sum),'total']:['Still to be built',I(R.gap)],n&&!done?['Each month until then',I(Math.ceil(R.sip)),'total']:null]),
  more:table(['If','You need',n?'A month from now':'Short today'],[e('As above',R),e('Prices rise 1% a year faster',f({i:v.i+1})),e('Return after you stop is 1% lower',f({q:v.q-1})),n&&dr>0?e('Return before is '+P(dr)+' lower',f({r:v.r-dr})):null,n?(()=>{const x=CALC.retire(S,n+2,Math.max(1,Y-2),v.i,v.r,v.q,O,H,v.s||0);return e('Stop two years later',x)})():null].filter(Boolean),true),
  short:W(R.sum)+(n&&!done?', '+I(Math.ceil(R.sip))+' a month':''),ask:q}};

/* ================================================================ a property is sold */
V.property=(v,c)=>{const price=clean(v.p),paid=clean(v.b),imp=clean(v.im),costs=clean(v.x),inc=clean(v.inc),typed=clean(v.bd),bd=Math.min(5e6,typed),hm=Math.min(1e8,clean(v.hm)),fam=v.got==='fam',from=+String(v.y).slice(0,4),y=fam?Math.max(from,+String(v.yc||v.y).slice(0,4)):from,iy=Math.max(from,+v.iy),home=v.k==='home',resident=v.res!=='0',late=x=>/b/.test(String(x))||+String(x).slice(0,4)>2024,old=resident&&!late(fam?v.yc||v.y:v.y),out={lb:fam?'What the earlier owner paid, with stamp duty':'What you paid, with stamp duty',ly:fam?'They paid in the tax year':'Paid in the tax year'},q='Hello Aeterna, we may sell a property for '+W(price)+'. ';
 if(!price)return {out,sent:'Put in the price.',draw:'',led:'',tips:'',short:'Put in the price',ask:q+'Can you help us plan the tax and the money?'};
 const net=Math.max(1,price-costs),into=(g,h)=>home?Math.min(g,h):g*Math.min(1,h/net),own=txCompute({otherIncome:inc,resident},'new');
 // the whole gain is income; with indexation only the tax on it is held down (section 197(3)), and the engine keeps the lower
 const go=(b,h,y0=y,old0=old)=>{const off=g=>Math.min(g,into(g,h)+b),z=CALC.property({price,paid,y:y0,imp,iy,costs},off),at=ix=>{const p={otherIncome:inc,ltcgOther:z.a,resident};if(ix)p.ltcgIndexed=z.b;return txCompute(p,'new')},T=at(old0);
  return {...z,T,idx:T.indexed,tax:T.payable-own.payable,flat:at(false).payable-own.payable}};
 const R=go(bd,hm),none=go(0,0),F=go(5e6,hm),idx=R.idx,up=k=>CALC.CII[2026]/CALC.CII[k],g=Math.max(0,idx?R.indexed:R.plain),h=Math.min(g,into(g,hm)),left=idx?R.b:R.a,loss=R.plain<=0,more=!bd&&R.tax-F.tax>999;
 const cover=resident&&!loss?Math.min(left,Math.max(0,TAXRULES.newSlabs[0][0]-own.normal)):0;   // the year's exemption, where other income leaves some
 const rows=[];if(bd||hm)rows.push(['With nothing put back',none.tax]);rows.push([idx?'12.5%, on the gain as it is':'At 12.5%',R.flat]);if(idx)rows.push(['20%, cost raised by the index',R.tax]);if(more)rows.push([(idx?'The lower one, w':'W')+'ith ₹50 lakh in bonds',F.tax]);
 const T=[],beside=R.tax-R.T.t112*1.04,reb=own.reb>0&&R.T.reb<own.reb-1;
 if(typed>5e6)T.push('Only ₹50 lakh can go into these bonds. The rest is not counted.');
 if(!loss&&beside>999&&(reb||R.T.sur>0))T.push('The whole gain counts in your income for the year'+(idx?', though the older method taxes only part of it':'')+', so '+[reb?'the rebate on your other income '+(R.T.reb?'shrinks':'goes'):'',R.T.sur>0?'a surcharge begins':''].filter(Boolean).join(' and ')+'. '+B(I(beside))+' of the tax comes from that.'+(reb?' The tax department’s own return form for 2025-26 did not count gains against the rebate, so your final tax can be lower.':''));
 if(!resident&&!loss)T.push('For an NRI there is no indexation, no rebate and no unused exemption to set against the gain.');
 // given or left by family: the earlier owner's cost and years. The Act's words count inflation from the year it became your own; courts have counted from the earlier owner's year
 if(fam&&!loss){T.push('The earlier owner’s cost counts as yours, and so do their years. If it came to them from family too, go back to the last person who paid.');
  if(resident&&!late(v.y)){const c=go(bd,hm,from,true);if(R.tax-c.tax>999)T.push('This counts inflation from the year it came to you, as the Act’s words do. Courts have read the same words as the earlier owner’s year. That way the tax is '+B(I(c.tax))+'. Ask whoever files your return before you use it.')}}
 const paidRow=(n,x,k)=>[n+(idx?', raised '+dec(up(k),2)+' times':''),I(idx?x*up(k):x),'less'];
 return {out,sent:loss?'There is '+HL('no gain')+', so no tax.':'Tax on the gain: '+HL(I(R.tax))+(old?', by the '+(idx?'older method, with indexation':'newer method, at 12.5%'):'')+'.'+(more?' ₹50 lakh in capital gain bonds within six months would bring it to '+B(I(F.tax))+'.':(bd||hm)&&none.tax-R.tax>0?' What you put back saves '+B(I(none.tax-R.tax))+'.':''),
  draw:loss||rows.length<2||!rows.some(r=>r[1])?'':bars(rows.map(r=>[r[0],r[1],I(r[1])]),rows.length-1),
  led:ledger([['Price',I(price)],costs?['Costs of the sale',I(costs),'less']:null,paidRow(fam?'What the earlier owner paid':'What you paid',paid,y),imp?paidRow('Improvements',imp,iy):null,['Gain',I(g),'sum'],h?['Free: put into a home',I(h),'less']:null,bd?['Free: put into bonds',I(Math.min(bd,g-h)),'less']:null,cover?['Your exemption for the year, not used by other income',I(cover),'less']:null,['Taxed at '+(idx?'20%':'12.5%'),I(left-cover)],['Tax, with cess'+(R.T.sur>0?' and surcharge':''),I(R.tax),'total']]),
  tips:T.length?'<ul class="cx-tips">'+T.map(t=>'<li>'+t+'</li>').join('')+'</ul>':'',
  short:'Tax '+I(R.tax),ask:q+(fam?'It came to us from family, who':'We')+' paid '+W(paid)+' in '+from+'-'+String(from+1).slice(2)+'. The page says tax of '+I(R.tax)+'. Can you help us plan it, and where the money goes?'}};

/* ================================================================ how much could it fall */
V.falls=(v,c)=>{const C=clean(v.c),e=+v.e/100,L=CALC.falls(c.X,.2).map(f=>({...f,loss:C*e*f.depth})).sort((a,b)=>b.depth-a.depth),w=L[0],yr=f=>String(1995+Math.floor(f.low/12)),q='Hello Aeterna, we have about '+W(C)+', '+v.e+'% of it in shares. Is that right for us?';
 if(!C)return {sent:'Put in what you have invested.',draw:'',led:'',short:'Put in an amount',ask:q};if(!e)return {sent:'With nothing in shares, falls like these pass you by. Deposits and bonds carry other risks: a rate that lags prices, and a borrower who may not pay.',draw:'',led:'',short:'Nothing in shares',ask:q};
 return {sent:B(W(C))+' with '+B(v.e+'%')+' in Indian shares would have shown '+HL(W(C-w.loss))+' at the worst month since 1995, a fall of '+B(W(w.loss))+'.',
  draw:'<p class="cx-read">The same money at the lowest month of each big fall:</p>'+bars(L.slice().sort((a,b)=>a.low-b.low).map(f=>[mons(f.low),f.loss,'−'+W(f.loss)]),L.slice().sort((a,b)=>a.low-b.low).indexOf(w)),
  led:ledger([['In shares',I(C*e)],['Fall in Indian shares, '+mon(w.top)+' to '+mon(w.low),P(-w.depth*100,0)],['Lost on paper at the lowest',I(w.loss),'less'],['Left',I(C-w.loss),'total'],['Time until the old high came back',w.back==null?'not yet':span(w.back-w.top)]]),
  short:'Down '+W(w.loss)+' at worst',ask:q}};

/* ================================================================ a deposit or a debt fund */
V.fd=(v,c)=>{const p=clean(v.p),Y=Math.round(v.y),s=+v.s/100,s2=+v.s2/100,F=CALC.fd(p||1,Y,v.f,v.d,s,s2),ok=F.fundPa>F.fdPa,q='Hello Aeterna, we have '+W(p)+' for '+pl(Y,'year')+'. Deposit, or debt fund?';
 return {sent:'After tax, the deposit pays '+B(P(F.fdPa,2))+' a year. A debt fund needs to earn '+HL(P(F.level,2))+' a year to match it.',
  draw:bars([['The deposit’s rate',v.f,P(v.f,2)],['What it pays after tax',F.fdPa,P(F.fdPa,2)],['What the fund must earn',F.level,P(F.level,2)]],2),
  led:!p?'':ledger([['Put in',I(p)],['Deposit, after tax each year',I(F.fd)],['Debt fund at '+P(v.d,2)+', taxed at the end',I(F.fund)],[ok?'The fund is ahead by':'The deposit is ahead by',I(Math.abs(F.fund-F.fd)),'total']]),
  short:'Fund must earn '+P(F.level,2),ask:q}};

/* ================================================================ prepay, or invest */
V.prepay=(v,c)=>{const o={P:clean(v.p),rate:v.l,years:Math.round(v.y),extra:clean(v.m),once:clean(v.o||0),r:v.r},n=o.years*12,q='Hello Aeterna, we owe '+W(o.P)+' on a home loan at '+P(v.l,2)+' and have '+[o.extra?I(o.extra)+' a month':'',o.once?W(o.once)+' now':''].filter(Boolean).join(' and ')+' to spare. Prepay, or invest?';
 if(!o.P)return {sent:'Put in what you still owe.',draw:'',led:'',past:'',short:'Put in the loan',ask:q};if(!o.extra&&!o.once)return {sent:'Put in what you could spare, each month or once.',draw:'',led:'',past:'',short:'Put in an amount',ask:'Hello Aeterna, should we prepay our home loan?'};
 const R=CALC.prepay(o),L=CALC.prepayLevel(o),bal=(e,once)=>{let b=Math.max(0,o.P-once);const a=[b];for(let k=1;k<=n;k++){b=Math.max(0,b*(1+o.rate/1200)-R.emi-e);if(b<1)b=0;if(k%12===0)a.push(b)}return a},A=bal(o.extra,o.once),Bn=bal(0,0),done=R.A.closed||0;
 let past='';if(L!=null&&n>=84&&n<=300){const goal=o.extra*CALC.sip(1,n,L).bal+o.once*Math.pow(1+L/100,o.years),H=CALC.sipPast(c.X,o.extra,n).map((x,t)=>x+o.once*c.X[t+n]/c.X[t]),k=H.filter(x=>x>goal).length;past='<p>'+(o.extra?'Of the '+H.length+' plans like this one, '+(o.once?'a sum on the first day and an amount each month':'an amount each month')+' for '+pl(o.years,'year')+', begun':'A single sum has a different record from monthly amounts. Of the '+H.length+' stretches of '+pl(o.years,'year')+' begun')+' in Indian shares since 1995, '+k+' earned more than '+P(L)+' a year before tax. Those years had good stretches that may not come again.</p>'}
 return {sent:(done>=n?'The loan still ends in its last month, and prepaying saves '+HL(W(R.B.interest-R.A.interest))+' of interest.':'Prepaying ends the loan '+(done?'in '+HL(span(done)):HL('today'))+' in place of '+B(pl(o.years,'year'))+' and saves '+B(W(R.B.interest-R.A.interest))+' of interest.')+(L!=null?' Investing comes out ahead only if it earns more than '+B(P(L))+'&nbsp;a&nbsp;year.':''),
  draw:graph('What you still owe: prepaying clears the loan '+(done?'after '+span(done):'today'),[[Bn,'','','quiet'],[A.slice(0,Math.ceil(done/12)+1),'','']],yearsAxis(o.years),[1,Math.ceil(done/12),done?span(done):'today'])+'<p class="cx-read">What you still owe. Grey is the loan as it runs now; green, with the extra paid in.</p>',
  led:ledger([['Your monthly payment (EMI)',I(R.emi)],['Interest from here, as it runs now',I(R.B.interest)],['Interest if you prepay',I(R.A.interest)],['After '+pl(o.years,'year')+': prepay, then invest',W(R.A.net)],['After '+pl(o.years,'year')+': invest from today at '+P(v.r),W(R.B.net)]]),past,
  short:done>=n?'Saves '+W(R.B.interest-R.A.interest)+' of interest':done?'Clear in '+span(done):'Clear today',ask:q}};

/* ================================================================ what a bond pays */
V.bond=(v,c)=>{const ok=/^\d{4}-\d\d-\d\d$/,cl=v.p,q='Hello Aeterna, we are looking at a bond: '+P(v.c,2)+' coupon, price '+dec(cl,2)+', maturing '+(ok.test(v.mt)?dmy(v.mt):'____')+'. What should we ask before we put money in?',stop=t=>({sent:t,draw:'',led:'',short:'Check the dates',ask:q});
 if(!ok.test(v.pd)||!ok.test(v.mt))return stop('Put in both dates.');if(v.mt<=v.pd)return stop('The bond matures before you pay for it. Check the dates.');
 const R=CALC.bond(cl,v.c,+v.f,v.pd,v.mt,+v.s/100),over=cl-100,face=clean(v.fc),k=face/100,tot=R.rows.reduce((a,x)=>a+x.in,0),tax=R.rows.reduce((a,x)=>a+x.tax,0);
 return {sent:'The coupon says '+B(P(v.c,2))+'. At this price it pays '+B(P(R.gross,2))+' a year until '+dmy(v.mt)+(+v.s?', and '+HL(P(R.net,2))+' after tax':'')+'.'+(over>.005?' '+B('₹'+dec(over,2))+' of every ₹'+dec(cl,2)+' never comes back.':''),
  draw:bars([['What the coupon says',v.c,P(v.c,2)],['What it pays at this price',R.gross,P(R.gross,2)],['After your tax',R.net,P(R.net,2)]],2),
  led:!k?'':ledger([['For '+W(face)+' of the bond, you pay',I(R.cost*k)],['of which, interest earned before you came',I(R.acc*k)],['You receive, in '+pl(R.rows.filter(x=>x.in>0).length,'payment'),I(tot*k)],['Tax along the way',I(tax*k),'less'],['Left to you, above what you paid',I((tot-tax-R.cost)*k),'total']]),
  short:P(R.net,2)+' a year after tax',ask:q}};

/* ================================================================ redeem now, or wait */
V.wait=(v,c)=>{const eq=v.k==='eq',val=clean(v.v),cost=clean(v.b),G=val-cost,m=Math.round(v.m),s=eq?.208:+v.s/100,R=CALC.wait(val,G,v.l,m,eq?clean(v.ex):0,s,.13,eq?c.X:null),out=val*v.l/100,t1=val-out-R.now,t2=val-R.later,q='Hello Aeterna, we hold something worth '+W(val)+', purchased for '+W(cost)+', that turns long term in '+pl(m,'month')+'. Redeem now, or wait?';
 if(!val)return {sent:'Put in what it is worth now.',draw:'',led:'',past:'',short:'Put in its value',ask:q};
 if(eq&&m>12)return {sent:'An equity fund or listed share turns long term after '+HL('twelve months')+', so the wait is never longer. Put in 12 or fewer.',draw:'',led:'',past:'',short:'Twelve months at most',ask:'Hello Aeterna, should we redeem something now, or wait until it is long term?'};
 const loss=G<=0,pay=R.saved>0,room=R.room*100;
 return {sent:loss?'It stands at a loss, so waiting saves '+(out?'only the exit load of '+HL(I(out)):HL('no tax'))+'. A short-term loss is worth more than a long-term one: it can be set against any gain.':!pay?'Waiting saves '+HL('nothing')+': at your rate, the tax now is no higher than the tax later.':
   'Waiting '+B(pl(m,'month'))+' saves '+HL(I(R.saved))+'. If the value falls more than '+B(P(room))+' in that time, the saving is gone.',
  draw:loss||!pay?'':bars([['Tax and exit load now',t1+out,I(t1+out)],['Tax if you wait',t2,I(t2)]],0),
  led:ledger([['Its value now',I(val)],['Gain',I(G)],['You keep, redeeming now',I(R.now)],['You keep, waiting, at the same value',I(R.later)],['Difference',I(R.saved),'total']]),
  past:eq&&!loss&&pay?'<p>Indian shares fell by more than '+P(room)+' in '+R.hit+' of '+R.of+' spells of '+pl(m,'month')+' since 1995. A single fund can fall further than the whole market.</p>':'<p>There is no record here of how often this kind of holding falls. Ask what could move its price before the date.</p>',
  short:loss?'At a loss':pay?'Waiting saves '+I(R.saved):'No gain in waiting',ask:q}};
/* ================================================================ what the closed fold is set at, said on the fold */
const FOLD={sip:v=>'Prices rise '+P(v.i)+' a year'+(+v.d?', begun '+pl(+v.d,'year')+' later':''),
 goal:v=>(clean(v.h)?W(clean(v.h)):'Nothing')+' saved so far, '+(v.s?'raised '+P(v.s)+' a year':'the same amount each year'),
 income:v=>(+v.e?(+v.e===50?'Half':v.e+'%')+' in shares, '+P(v.k)+' a year worse than their past; ':'')+P(v.q)+' on the rest',
 retire:v=>'Return: '+P(v.r)+' until you stop, '+P(v.q)+' after. Pension or rent: '+I(clean(v.o)),
 property:v=>'Costs '+I(clean(v.x))+', other income '+W(clean(v.inc))+', '+(clean(v.bd)||clean(v.hm)?W(clean(v.bd)+clean(v.hm))+' put back':'nothing put back'),
 fd:v=>'Debt fund return, a guess: '+P(v.d,2),prepay:v=>'If you invest: '+P(v.r)+' a year, a guess',bond:v=>'You would hold '+W(clean(v.fc)),
 wait:v=>v.k==='eq'?I(clean(v.ex))+' of this year’s free gain still unused':'Your slab: '+P(+v.s/1.04)+', with cess '+P(+v.s)};
return {V,FOLD,goalRate,W,I,grp,lot,gainsTax,MN};
})();
if(typeof module!=='undefined')module.exports=CX;

/* ================================================================ on the page */
if(typeof document!=='undefined')(function(){
'use strict';
var el=document.querySelector('[data-calc]'),name=el&&el.dataset.calc;if(!el||!CX.V[name]||!window.KT)return;
var all=function(s,r){return [].slice.call((r||document).querySelectorAll(s))},form=el.querySelector('.kt-in'),src=document.getElementById('n500'),t=new Date(),pad=function(x){return('0'+x).slice(-2)},
 ctx={X:src?JSON.parse(src.textContent):null,now:t.getFullYear()+'-'+pad(t.getMonth()+1)+'-'+pad(t.getDate())},touched=false;
var num=function(t){return String(t==null?'':t).trim()===''?0:KT.parse(t)};   // one reader of amounts, the kit's; an empty box means nothing
/* our own small boxes ([data-x]): commas, "25 lakh", empty means nothing */
var small=all('[data-x]',el),named=function(){return all('input[id],select[id]',el).concat(all('.kt-ch input[type=radio]',el))};
function val(i){return i.dataset.x==='money'?Math.max(0,num(i.value)||0):i.value}
/* the address: only what differs from the page as it opens. It stays after the #, so it is never sent to us */
var first={};named().forEach(function(i){var k=i.type==='radio'?i.name:i.id;if(i.type!=='radio'||i.checked)first[k]=i.value});
/* sale costs opened at ₹2,50,000 until 26 December 2026. A link now always names them, so one that does not is an old one */
if(name==='property')first.x='';if(name==='goal')first.dp='';
var raw=function(i){return i.dataset.x==='money'||(i.closest('.kt-i'))?String(Math.round((num(i.value)||0)*100)/100):i.value},h=location.hash.slice(1),given=h.indexOf('=')>0?new URLSearchParams(h):null;
if(given&&name==='property'&&!given.has('x'))given.set('x','250000');
if(given&&name==='goal'&&!given.has('dp'))given.set('dp','100');   // nor did a home ask for your own share
if(given){named().forEach(function(i){var k=i.type==='radio'?i.name:i.id;if(!given.has(k))return;var x=given.get(k);if(i.type==='radio')i.checked=i.value===x;else if(i.tagName==='SELECT'){if(all('option',i).some(function(o){return o.value===x}))i.value=x}
  else if(i.type==='date'){if(/^\d{4}-\d\d-\d\d$/.test(x))i.value=x}else if(num(x)!=null)i.value=i.dataset.x==='money'?CX.grp(Math.max(0,num(x))):x})}
function address(){var q=new URLSearchParams();named().forEach(function(i){var k=i.type==='radio'?i.name:i.id;if(i.type==='radio'&&!i.checked)return;var a=raw(i),b=first[k];if(i.type!=='date'&&i.tagName!=='SELECT'&&i.type!=='radio'&&b!=='')b=String(num(b)||0);if(a!==b)q.set(k,a)});var s=q.toString();return location.pathname+location.search+(s?'#'+s:'')}
/* lines that can be added and removed (capital gains) */
var LN=all('[data-line]',el),cnt=el.querySelector('#n'),add=el.querySelector('[data-add]');
function lines(){if(!cnt)return;var n=Math.max(1,Math.min(LN.length,+cnt.value||1));LN.forEach(function(l,i){l.hidden=i>=n;var f=l.querySelector('[data-old]');if(f)f.hidden=!(l.querySelector('[data-k=a]').value==='eq'&&l.querySelector('[data-k=p]').value&&l.querySelector('[data-k=p]').value<'2018-02-01');l.querySelector('[data-del]').hidden=n<2});add.hidden=n>=LN.length}
if(cnt){add.addEventListener('click',function(){cnt.value=+cnt.value+1;lines();var l=LN[cnt.value-1],p=LN[cnt.value-2];['a','p','d'].forEach(function(k){l.querySelector('[data-k='+k+']').value=p.querySelector('[data-k='+k+']').value});changed();l.querySelector('select').focus()});
 LN.forEach(function(l,i){l.querySelector('[data-del]').addEventListener('click',function(){for(var j=i;j<LN.length-1;j++)all('[data-k]',LN[j]).forEach(function(f){f.value=LN[j+1].querySelector('[data-k='+f.dataset.k+']').value});all('[data-k]',LN[LN.length-1]).forEach(function(f){if(f.type!=='date'&&f.tagName!=='SELECT')f.value='0'});cnt.value=+cnt.value-1;lines();changed();add.focus()})})}
function run(kv){lines();var v={},bad=kv.unread;for(var k in kv)v[k]=kv[k];
 all('.kt-f[data-kind]',form).forEach(function(f){var id=f.querySelector('.kt-i input').id,k=f.dataset.kind;if(k==='money')v[id]=Math.max(0,v[id])});   // the kit keeps every other number inside its limits, and says so
 all('[data-x],[type=hidden]',el).forEach(function(i){if(i.id)v[i.id]=val(i);if(i.dataset.x==='money'&&!i.closest('[hidden]')){var no=num(i.value)==null;KT.unread(i,no);if(no&&bad==null)bad=i.value}});
 var came=el.querySelector('[data-came]');if(came)came.hidden=v.got!=='fam';
 var KEYS=['draw','led','tips','more','past','note'],slot=function(k,h){all('[data-slot="'+k+'"]').forEach(function(x){x.innerHTML=h})};
 if(bad!=null){KEYS.forEach(function(k){slot(k,'')});el.querySelector('.kt-sent').innerHTML='We could not read “'+KT.esc(bad)+'”. Type it like 25 lakh or 25,00,000, and the answer comes back.';return {short:'Check one amount',ask:'Hello Aeterna, could you work something out with us?'}}
 if(CX.FOLD[name]&&el.querySelector('[data-slot=fold]'))slot('fold',CX.FOLD[name](v));var r=CX.V[name](v,ctx);KEYS.forEach(function(k){if(r[k]!=null)slot(k,r[k])});for(var o in r.out||{})all('[data-slot="'+o+'"]').forEach(function(x){x.innerHTML=r.out[o]});
 el.querySelector('.kt-sent').innerHTML=r.sent;if(touched)history.replaceState(null,'',address());return {short:r.short,ask:r.ask}}
KT.calc(name,run);
if(given){var eg=el.querySelector('[data-eg]');if(eg)eg.remove()}   // a link carries somebody's own figures
if(given)all('.kt-i input',form).forEach(function(i){i.dispatchEvent(new Event('blur'))});
function changed(){touched=true;form.dispatchEvent(new Event('change'))}
small.forEach(function(i){var wait;i.addEventListener('input',function(){clearTimeout(wait);if(i.dataset.x==='money'&&num(i.value)==null)wait=setTimeout(changed,900);else changed()});
 if(i.dataset.x==='money'){KT.whole(i);i.addEventListener('blur',function(){clearTimeout(wait);if(num(i.value)!=null)i.value=CX.grp(val(i));else changed()})}});
/* the example's income must never stay under a visitor's own figures: it clears at the first box they fill */
var eg_=(name==='tax'||name==='advance')&&!location.search?['salary','interestFD','axTDS'].map(function(k){return el.querySelector('#'+k)}).filter(Boolean):[],start_=eg_.map(function(i){return i.value});
function clear_(e){if(!e.isTrusted||!eg_.length||e.target.tagName==='SELECT')return;eg_.forEach(function(i,k){if(i!==e.target&&i.value===start_[k])i.value=''});eg_=[]}
form.addEventListener('input',function(e){clear_(e);touched=true},true);form.addEventListener('change',function(){touched=true},true);
/* an emptied box that may be nothing means nothing */
all('.kt-f[data-kind=money][data-lo="0"] .kt-i input',form).forEach(function(i){i.addEventListener('blur',function(){if(i.value.trim()===''){i.value='0';i.dispatchEvent(new Event('input',{bubbles:true}))}},true)});
/* the goal's date sets the return, until the visitor sets it */
var ret=el.querySelector('#r'),own=given&&given.has('r'),auto=false;if(name==='goal'&&ret){all('input',ret.closest('.kt-f')).forEach(function(i){i.addEventListener('input',function(){if(!auto)own=true})});
 var fit=function(){var home=el.querySelector('[data-home]');if(home)home.hidden=!/^ho/.test((el.querySelector('[name=k]:checked,select#k')||{}).value||'');if(own)return;var n=(el.querySelector('#gy').value-t.getFullYear())*12+(+el.querySelector('#gm').value-t.getMonth());auto=true;ret.value=CX.goalRate(n);ret.dispatchEvent(new Event('input',{bubbles:true}));auto=false};
 ['#gm','#gy'].forEach(function(s){el.querySelector(s).addEventListener('change',fit)});if(given)fit()}
/* the goal's kind sets its price rise */
var kind=el.querySelector('#k'),rise=el.querySelector('#i');if(name==='goal'&&kind)kind.addEventListener('change',function(){fit();rise.value=kind.value.split('-')[1];rise.dispatchEvent(new Event('input',{bubbles:true}));rise.dispatchEvent(new Event('blur'))});
/* a link that opens the page with these figures */
var ask=el.querySelector('.kt-ask');if(ask&&navigator.clipboard){var b=document.createElement('button');b.type='button';b.className='cx-copy';b.textContent='Copy a link to these figures';b.onclick=function(){navigator.clipboard.writeText(location.origin+address()).then(function(){b.textContent='Copied. Anyone with the link sees these figures.';setTimeout(function(){b.textContent='Copy a link to these figures'},3500)})};ask.appendChild(b)}
})();
