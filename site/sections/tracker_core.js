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
T.steady=function(x,n){var v=new Array(n+1).fill(0),f=new Array(n+1).fill(0),a=x.on?Math.min(T.month(x.on),n):null,c=x.cost>0?x.cost:x.value;
 if(a==null)return{value:v,flow:f,undated:true};
 a=Math.max(a,0);f[a]=c;for(var t=a;t<=n;t++)v[t]=n===a?x.value:c*Math.pow(x.value/c,(t-a)/(n-a));return{value:v,flow:f}};

/* into and out: what went in and what came out, each holding by itself, so the total is the sum of the rows */
T.add=function(rows,n){var z=function(){return new Array(n+1).fill(0)},v=z(),f=z(),i=z(),o=z();rows.forEach(function(r){for(var t=0;t<=n;t++){v[t]+=r.value[t];f[t]+=r.flow[t];if(r.flow[t]>0)i[t]+=r.flow[t];else o[t]-=r.flow[t]}});return{value:v,flow:f,into:i,out:o}};
T.sum=function(a,i,j){var s=0;for(var t=i==null?0:i;t<=(j==null?a.length-1:j);t++)s+=a[t];return s};
T.running=function(f){var s=0;return f.map(function(x){return s+=x})};

/* money at a fixed rate a year, compounded monthly (a deposit) */
T.fixed=function(rate,n){var a=[];for(var t=0;t<=n;t++)a.push(100*Math.pow(1+rate/100,t/12));return a};

/* the yearly return of money that went in at different times. now: years from January 2008 to the newest price day.
   lead: a month whose sum was there at its end (what a shorter range opens with), not put in during it */
T.xirr=function(f,value,now,lead){var k=[],s=0;for(var t=0;t<f.length;t++)if(f[t]){k.push([Math.max(0,now-(t+(t===lead?1:.5))/12),f[t]]);s+=Math.abs(f[t])}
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
