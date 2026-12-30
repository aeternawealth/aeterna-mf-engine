/* The sums behind /portfolio-tracker/: no page, no drawing, nothing sent anywhere. tests/test_tracker.py runs this file in node
   and checks it against a second calculation in Python.

   Time is a list of month ends, plus one last point: the newest price day. Money put in during a month is priced at the average of
   the month end before it and its own month end, which is close to a purchase in the middle of the month. The index gets the same
   money at the same moments. A month is a number: months since January 2008 is 0. */
(function(root){
"use strict";
var T={};
T.month=function(s){return s?(+s.slice(0,4)-2008)*12+(+s.slice(5,7))-1:null};
T.name=function(i){return (2008+Math.floor(i/12))+'-'+('0'+(i%12+1)).slice(-2)};

/* one price at every point of time. p={s:first month,v:[month ends]}, last=[day,price], n=index of the newest point */
T.prices=function(p,last,n){var a=new Array(n+1).fill(null);for(var i=0;i<p.v.length&&p.s+i<n;i++)a[p.s+i]=p.v[i]||null;
 /* a missing month end inside the record takes the one before it */
 for(i=p.s+1;i<n;i++)if(a[i]==null&&a[i-1]!=null)a[i]=a[i-1];
 a[n]=last?last[1]:a[n-1];return a};
T.first=function(a){for(var i=0;i<a.length;i++)if(a[i]!=null)return i;return a.length};
function deal(a,t){var b=t?a[t-1]:null;return a[t]==null?null:b==null?a[t]:(a[t]+b)/2}
T.deal=deal;

/* what was put in (+) and taken out (−) each month, up to the month of the newest price. flows: {t:'sip',amt,from,to,up} {t:'one',amt,on} {t:'out',amt,on}, or {t:'out',all:1,on} for everything that was there */
T.flows=function(list,n,start,upto){if(upto==null||upto>n)upto=n;var f=new Array(n+1).fill(0);(list||[]).forEach(function(x){
  if(!(x.amt>0)&&!x.all)return;
  if(x.t==='sip'){var a=T.month(x.from),b=x.to?Math.min(T.month(x.to),upto):upto;if(a==null)return;
   for(var t=Math.max(a,start||0);t<=b;t++)f[t]+=x.amt*Math.pow(1+(x.up||0)/100,Math.floor((t-a)/12))}
  else{var o=T.month(x.on);if(o==null||o>n)return;f[Math.max(o,start||0)]+=x.t==='out'?(x.all?-Infinity:-x.amt):x.amt}});return f};

/* units held and value at every point; nothing can be taken out that is not there. free: it can (the index beside a fund that did better) */
T.hold=function(f,price,free){var u=0,out={value:[],flow:[],units:0};for(var t=0;t<price.length;t++){var d=deal(price,t),x=f[t];
  if(x&&d){var du=x/d;if(!free&&u+du<0){x=-u*d;du=-u}u+=du}else x=0;
  out.flow.push(x);out.value.push(price[t]==null?0:u*price[t])}out.units=u;return out};

/* something whose price we do not have: worth `cost` in month `on` and `value` now. The road between is drawn at one steady rate */
T.steady=function(x,n){/* a year without what was paid gives no line: a flat one would invent a past */var v=new Array(n+1).fill(0),f=new Array(n+1).fill(0),a=x.on?Math.min(T.month(x.on),n):null,c=x.cost;
 if(a==null||!(c>0))return{value:v,flow:f,undated:true};
 a=Math.max(a,0);f[a]=c;for(var t=a;t<=n;t++)v[t]=n===a?x.value:c*Math.pow(x.value/c,(t-a)/(n-a));return{value:v,flow:f}};

/* into and out: what went in and what came out, each holding by itself, so the total is the sum of the rows */
T.add=function(rows,n){var z=function(){return new Array(n+1).fill(0)},v=z(),f=z(),i=z(),o=z(),w=z();rows.forEach(function(r){for(var t=0;t<=n;t++){v[t]+=r.value[t];f[t]+=r.flow[t];if(r.into){i[t]+=r.into[t];o[t]+=r.out[t];w[t]+=r.sw[t]}else if(r.flow[t]>0)i[t]+=r.flow[t];else o[t]-=r.flow[t]}});
 /* money switched from one fund to another is neither put in nor taken out. What finds no other half here came from, or went to, somewhere we cannot see */
 for(var t=0;t<=n;t++)if(Math.abs(w[t])>1){if(w[t]>0)i[t]+=w[t];else o[t]-=w[t]}
 return{value:v,flow:f,into:i,out:o}};

/* ---- entries read from a statement: real units on real days. [day, rupees, units, kind]
   kind: '' in or out, s switched, r an entry undone, d units given (reinvested, bonus), g received as a gift or an inheritance, o already there, p paid out, x duty */
var place=function(day,now){return Math.max(0,Math.min(now,T.month(day)+(+day.slice(8,10))/31))};
/* a switch leaves one fund a day or two before it reaches the next: both halves are put on the day it left, so no month end finds the money missing */
T.switches=function(lists){var out=[],days=function(d){return Date.parse(d)/864e5};lists.forEach(function(l){l.forEach(function(t){if(t[3]==='s'&&t[2]<0)out.push(t)})});
 return lists.map(function(l){return l.map(function(t){if(t[3]!=='s'||!(t[2]>0))return t;var m=out.filter(function(o){var k=days(t[0])-days(o[0]);return k>0&&k<=7&&Math.abs(-o[1]-t[1])<=Math.max(10,t[1]*.02)})[0];return m?[m[0],t[1],t[2],'s']:t})})};
/* prices known only on the days of the entries: a steady line between them */
T.path=function(a,n,now){a=a.slice().sort(function(p,q){return p[0]-q[0]});var out=[],j=0;if(!a.length)return new Array(n+1).fill(0);for(var t=0;t<=n;t++){var x=t===n?now:t+1;while(j<a.length-1&&a[j+1][0]<=x)j++;var p=a[j],q=a[j+1];out.push(x<=p[0]||!q?p[1]:p[1]*Math.pow(q[1]/p[1],(x-p[0])/(q[0]-p[0])))}return out};
/* a holding whose file has no dates: what was paid, and the month its owner remembers as the beginning. The money is taken to have gone in a little every month.
   Where we have the fund's own prices, early or late months weigh more, until the same rupees make exactly the units held. Null when nothing fits */
T.guess=function(s,from,price,n,now){if(!(s.cost>0&&s.u>0&&s.p>0))return null;var a=Math.max(0,Math.min(from,n)),k=[],L,t,find=function(f,lo,hi){var x=f(lo),y=f(hi);if(!(x*y<=0))return null;for(var i=0;i<80;i++){var m=(lo+hi)/2;if(f(m)*x<=0)hi=m;else{lo=m}}return(lo+hi)/2};
 if(price&&(price[n]==null||Math.abs(price[s.day?Math.min(n,Math.floor(place(s.day,now))):n]/s.p-1)>.25))price=null;if(price)a=Math.max(a,T.first(price));var begin=function(x){a=x;k=[];for(t=a;t<=n;t++)k.push(t);L=k.length};begin(a);
 var out=function(w,p){var W=w.reduce(function(q,x){return q+x},0);return k.map(function(t,i){var c=s.cost*w[i]/W;return[T.name(t)+'-15',c,c/p[i],'']})},units=function(w,p){return out(w,p).reduce(function(q,x){return q+x[2]},0)};

 if(L===1&&!price)return[[T.name(a)+'-15',s.cost,s.u,'']];
 var tilt=function(z){return k.map(function(_,i){return Math.exp(z*(i/Math.max(1,L-1)-.5))})};
 /* memory is kind: if the average price was never seen since that year, it began earlier. The latest year that fits is taken; if none does, nothing is drawn */
 if(price){for(var f=T.first(price);;){var P=k.map(function(t){return deal(price,t)||price[t]}),z=find(function(z){return units(tilt(z),P)-s.u},-40,40);if(z!=null)return out(tilt(z),P);if(a<=f)return null;begin(Math.max(f,a-3))}}
 var road=function(g){return k.map(function(_,i){return s.p*Math.exp(g*(1-i/(L-1)))})},g=find(function(g){return units(tilt(0),road(g))-s.u},-9,9);return g==null?null:out(tilt(0),road(g))};
/* a statement that begins in the middle: what the units already there had cost, so that the average cost at the end is the one it prints. Null when it prints none */
T.opening=function(s,tx){if(!(s.cost>0)||!tx.length||tx[0][3]!=='o')return null;var run=function(c0){var u=0,c=0;tx.forEach(function(t,i){if(t[2]<0){c*=u>0?Math.max(0,1+t[2]/u):0}else if(!i)c+=c0;else if(t[3]!=='d'&&t[3]!=='p'&&t[3]!=='x')c+=Math.max(0,t[1]);u+=t[2]});return c},a=run(0),k=run(1)-a,c=k>1e-6?(s.cost-a)/k:0;return c>0?c:null};
/* s: what the files say {u units now, p price, day, tx, loose}. price: our own month ends for this fund, or null. now: months since January 2008 to the newest price day */
T.real=function(s,price,n,now){var z=function(){return new Array(n+1).fill(0)},h={value:z(),flow:z(),into:z(),out:z(),sw:z(),units:s.u,cash:[],lots:[]},tx=s.tx,a=[],k=[];
 tx.forEach(function(t){if(t[1]&&t[2]&&t[3]!=='o')a.push([place(t[0],now),Math.abs(t[1]/t[2])])});if(s.p>0)a.push([s.day?place(s.day,now):now,s.p]);if(s.q&&!price){a=a.filter(function(x){return x[0]<now-.001});a.push([Math.min(now,s.q.day?place(s.q.day,now):now),s.q.p])}
 var own=T.path(a,n,now);
 /* the statement is the judge: if our prices are another option's, or were counted in other units, they are not used */
 if(price){a.forEach(function(x){var d=T.on(price,x[0],n,now);if(d)k.push(Math.abs(d/x[1]-1))});k.sort(function(p,q){return p-q});if(k.length&&k[k.length>>1]>.3)price=null}
 var P=own.map(function(p,t){return price&&price[t]!=null?price[t]:p});h.price=P;h.own=!price;
 /* a price on a few days only: the line between them is a guide, not what the market did in those months */
 if(!price&&tx.length){var seen={},m0=Math.floor(place(tx[0][0],now)),k0=0;a.forEach(function(x){var m=Math.floor(x[0]);if(!seen[m]){seen[m]=1;k0++}});h.thin=n-m0>2&&k0<(n-m0)*.5}h.now=s.u*P[n];
 if(!tx.length){h.undated=true;h.value[n]=0;return h}
 if(s.loose>0)tx=[[tx[0][0],0,s.loose,'o']].concat(tx);
 var have=tx.reduce(function(q,t){return q+t[2]},0);if(have-s.u>Math.max(.01,.002*s.u))tx=tx.concat([[s.day||T.name(n)+'-28',0,s.u-have,'g']]);
 var old=T.opening(s,tx),du=z();tx.forEach(function(t){var x=place(t[0],now),m=Math.min(n,Math.floor(x)),c=t[1],q=t[3];if(q==='d'||q==='p'&&!c)c=0;else if(q==='p')c=-Math.abs(c);else if(!c||q==='o'||q==='g'){var i=price&&deal(price,m);c=t[2]*(i||T.path(a,0,x)[0]||0)}
  du[m]+=t[2];if(q==='o'&&old!=null&&t===tx[0]){h.into[m]+=old;h.began=true;h.flow[m]+=c;h.cash.push([x/12,c,t[0]]);h.lots.push([x,c,1]);return}if(!c)return;h.flow[m]+=c;h.cash.push([x/12,c,t[0]]);h.lots.push([x,c,price&&!s.rough&&(q===''||q==='r')&&t[1]&&t[2]?Math.max(.7,Math.min(1.4,Math.abs(t[1]/t[2])/(T.on(price,x,n,now)||Infinity)))||1:1]);if(q==='s')h.sw[m]+=c;else if(q==='r'?c<0:c>0)h.into[m]+=c;else h.out[m]-=c});
 var u=0;for(var t=0;t<n;t++){u+=du[t];if(Math.abs(u)<5e-4)u=0;h.value[t]=Math.max(0,u)*P[t]}h.value[n]=h.now;return h};
/* a price between two month ends */
T.on=function(p,x,n,now){var m=Math.min(n,Math.floor(x)),a=m?p[m-1]:null,b=p[m],r=m===n?(now>n?(x-n)/(now-n):1):x-m;return b==null?0:a==null?b:a*Math.pow(b/a,Math.max(0,Math.min(1,r)))};
/* the same rupees in an index, month by month: how many units of it they purchase. We have the index at month ends only. On a day in between it is taken to stand as far off its
   own line as the fund stood off its line that day (its price is printed in the statement), so an index fund comes out level with its index. follow: for a fund of shares */
T.units=function(h,ix,n,now,follow){var u=new Array(n+1).fill(0);if(h.lots)h.lots.forEach(function(l){var p=T.on(ix,l[0],n,now);if(p)u[Math.min(n,Math.floor(l[0]))]+=l[1]/(p*(follow?l[2]:1))});else h.flow.forEach(function(f,t){var p=f&&deal(ix,t);if(p)u[t]+=f/p});return u};
/* the yearly return on exact days, 365 to the year as XIRR counts. day: the day the value is of */
T.rate=function(cash,value,now,day){return T.xirr(null,value,now,null,cash.map(function(c){return[Math.max(0,day&&c[2]?(Date.parse(day)-Date.parse(c[2]))/864e5/365:now-c[0]),c[1]]}))};
T.sum=function(a,i,j){var s=0;for(var t=i==null?0:i;t<=(j==null?a.length-1:j);t++)s+=a[t];return s};
T.running=function(f){var s=0;return f.map(function(x){return s+=x})};

/* money at a fixed rate a year, compounded monthly (a deposit) */
T.fixed=function(rate,n){var a=[];for(var t=0;t<=n;t++)a.push(100*Math.pow(1+rate/100,t/12));return a};

/* the yearly return of money that went in at different times. now: years from January 2008 to the newest price day.
   lead: a month whose sum was there at its end (what a shorter range opens with), not put in during it */
T.xirr=function(f,value,now,lead,exact){var k=exact||[],s=k.reduce(function(a,x){return a+Math.abs(x[1])},0);if(!exact)for(var t=0;t<f.length;t++)if(f[t]){k.push([Math.max(0,now-(t+(t===lead?1:.5))/12),f[t]]);s+=Math.abs(f[t])}
 if(!k.length||!s)return null;
 var g=function(r){var x=-value;for(var i=0;i<k.length;i++)x+=k[i][1]*Math.pow(1+r,k[i][0]);return x};
 var a=-.99,b=10,ga=g(a),gb=g(b);if(ga*gb>0)return null;
 for(var i=0;i<90;i++){var m=(a+b)/2,gm=g(m);if(ga*gm<=0){b=m}else{a=m;ga=gm}}return(a+b)/2};

/* each month's return with the money put in taken out of it, chained from 100 */
T.curve=function(h){var c=[],x=null,v=h.value,f=h.flow;for(var t=0;t<v.length;t++){var b=t?v[t-1]:0,base=b+f[t]/2;
  if(x==null){if(v[t]>0)x=100*(base>0?v[t]/f[t]:1);c.push(x);continue}
  if(base>0&&v[t]>0)x*=1+(v[t]-b-f[t])/base;c.push(x)}return c};

/* the falls of 8% or more from a high: where they began, the bottom, when the high came back (null: not yet), rupees lost */
T.falls=function(c,h,least){var out=[],top=null,low=null,i=T.first(c);for(var t=i;t<=c.length;t++){
  var end=t===c.length;
  if(!end&&(top==null||c[t]>=c[top])){if(low!=null)out.push([top,low,t]);top=t;low=null;continue}
  if(end){if(low!=null)out.push([top,low,null]);break}
  if(low==null||c[t]<c[low])low=t}
 return out.map(function(x){var g=0;for(var t=x[0]+1;t<=x[1];t++)g+=h.value[t]-h.value[t-1]-h.flow[t];return{top:x[0],low:x[1],back:x[2],by:c[x[1]]/c[x[0]]-1,rupees:g}}).filter(function(x){return x.by<=-(least||.08)})};

/* calendar years: put in, and what the market added or took */
T.years=function(h){var y={},i=T.first(h.flow.map(function(x){return x||null}));for(var t=i;t<h.value.length;t++){var k=2008+Math.floor(t/12),r=y[k]=y[k]||{y:k,put:0,made:0,months:{}};
  var g=h.value[t]-(t?h.value[t-1]:0)-h.flow[t];r.put+=h.flow[t];r.made+=g;r.end=h.value[t];r.months[t%12]=g}
 return Object.keys(y).map(function(k){return y[k]})};

/* ---- looking inside. W: {fund:{company:weight in %}} */
T.overlap=function(a,b){var s=0,n=0;for(var k in a)if(b[k]){s+=Math.min(a[k],b[k]);n++}return[Math.min(100,s),n]};
T.pairs=function(funds,W){var out=[];for(var i=0;i<funds.length;i++)for(var j=i+1;j<funds.length;j++){var a=W[funds[i].key],b=W[funds[j].key];if(!a||!b||funds[i].key===funds[j].key)continue;
  var o=T.overlap(a,b);out.push({a:funds[i],b:funds[j],by:o[0],n:o[1]})}return out.sort(function(x,y){return y.by-x.by})};
/* funds: [{key,name,value,shut}], shares: [{key,name,value}] -> companies, largest first; what could be seen and what could not */
T.inside=function(funds,shares,W){var m={},seen=0,shut=[],rest=0;
 funds.forEach(function(f){var w=W[f.key];if(!w||f.shut){shut.push(f);return}var in_=0;
  for(var k in w){var r=f.value*w[k]/100;in_+=r;(m[k]=m[k]||{key:k,value:0,via:[]}).value+=r;m[k].via.push([f.name,r])}
  seen+=in_;rest+=Math.max(0,f.value-in_)});
 shares.forEach(function(s){var k=s.key||'own:'+s.name;(m[k]=m[k]||{key:k,name:s.name,value:0,via:[]}).value+=s.value;m[k].via.push(['Your own shares',s.value]);seen+=s.value});
 var list=Object.keys(m).map(function(k){m[k].via.sort(function(a,b){return b[1]-a[1]});return m[k]}).sort(function(a,b){return b.value-a.value});
 return{list:list,seen:seen,rest:rest,shut:shut}};

/* boxes whose areas are the amounts (squarified). rows: numbers, largest first. -> [x,y,w,h] */
T.boxes=function(v,X,Y,Wd,Ht){var tot=v.reduce(function(a,b){return a+b},0),out=[],i=0,x=X,y=Y,w=Wd,h=Ht;if(!tot)return out;var k=Wd*Ht/tot;
 while(i<v.length){var side=Math.min(w,h),row=[],s=0,best=Infinity,j=i;
  while(j<v.length){var a=v[j]*k,ns=s+a,lo=Math.min(row.length?row[row.length-1]:a,a),hi=row.length?row[0]:a,worst=Math.max(side*side*hi/(ns*ns),ns*ns/(side*side*lo));
   if(worst>best)break;best=worst;row.push(a);s=ns;j++}
  var t=s/side,p=0;row.forEach(function(a){var l=a/t;out.push(w<h?[x+p,y,l,t]:[x,y+p,t,l]);p+=l});
  if(w<h){y+=t;h-=t}else{x+=t;w-=t}i=j}return out};
root.TrackerCore=T;if(typeof module!=='undefined')module.exports=T;
})(typeof window!=='undefined'?window:globalThis);
