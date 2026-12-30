/* Many files -> one list of what each person holds, for /portfolio-tracker/. No page, no network: tests/test_tracker_join.py runs it in node.
   Every file is kept as it was read, and the list is worked out from all of them each time, so the order they came in changes nothing,
   a file can be taken out again, and nothing is counted from two of them.
   What is one thing: a folio is one folio and a demat account one account, whichever file names it.
   What is newer: of two files about the same folios or accounts, the later one is the whole truth; what it no longer lists is gone.
   A share's ISIN and its count are put in today's terms first (P: data/t/shares.json, engine/share_prices.py). */
(function(root){
"use strict";
var D={},R=root.TrackerFiles||(typeof require!=='undefined'?require('./tracker_files.js'):null);
var days=function(d){return Date.parse(d)/864e5},same=function(a,b){return Math.abs(a-b)<=Math.max(.01,.005*Math.max(Math.abs(a),Math.abs(b)))},sum=function(a,f){return a.reduce(function(s,x){return s+f(x)},0)};
var byDay=function(p,q){return p[0]<q[0]?-1:p[0]>q[0]?1:(q[3]==='o')-(p[3]==='o')};

/* ---------------------------------------------------------------- names */
var words=function(s){return String(s||'').toLowerCase().replace(/[^a-z ]/g,' ').replace(/^\s*(mr|mrs|ms|dr|smt|shri)\s+/,'').trim().split(/\s+/).filter(Boolean)};
/* one person, written two ways: Rahul K Sharma, RAHUL KUMAR SHARMA, R K Sharma. Not Priya Shah and Priya Mehta */
D.same=function(a,b){a=words(a);b=words(b);if(!a.length||!b.length)return false;if(a.join(' ')===b.join(' '))return true;if(a.length<2||b.length<2)return false;if(a.length>b.length){var t=a;a=b;b=t}
 var eq=function(x,y){return x===y||x.length===1&&y[0]===x||y.length===1&&x[0]===y},j=1;if(!eq(a[0],b[0])||a[a.length-1]!==b[b.length-1])return false;
 for(var i=1;i<a.length-1;i++){while(j<b.length-1&&!eq(a[i],b[j]))j++;if(j>=b.length-1)return false;j++}return true};
/* the things and accounts a file names, to tell whose it is when it carries no name */
D.marks=function(rows){var m={};rows.forEach(function(r){m['i'+(r.isin||r.name)]=1;if(r.fo)m['f'+r.fo]=1;if(r.ac)m['a'+r.ac]=1});return m};
D.alike=function(a,b){var k=0,n=0;for(var x in a){if(x[0]==='i'){n++;if(b[x])k++}else if(b[x])return 1}return n?k/n:0};

/* ---------------------------------------------------------------- what R read -> files, one for each person in it.
   kind: cas (funds, with entries), dep (NSDL, CDSL, or any list of holdings by ISIN), hold and book (a broker's holdings, a broker's trades) */
var FROM=[['zerodha',/quantity available|cur\. val(\||$)|trade[ _]id\|order[ _]id\|order[ _]execution/],['upstox',/freeze qty|trade num\|trade time/],['groww',/average buy price\|buy value|exchange order id\|execution|^scheme name\|(amc\|category|transaction type)/],['angel',/unsettled quantity|ipft charges/],['icici',/% change over prev|stt paid\/not paid/],['dhan',/mtf pledge|oth\. charges/]];
var hash=function(s){for(var i=0,h=7;i<s.length;i++)h=(h*31+s.charCodeAt(i))|0;return'x'+(h>>>0).toString(36)};
D.broker=function(sig){var b=FROM.filter(function(q){return q[1].test(sig||'')})[0];return b?b[0]:hash(sig||'')};
/* folio and account numbers are only compared, so what is kept of them is a mark that cannot be read back into one */
D.files=function(r,at){var one=function(who,kind,rows,more){var f={kind:kind,who:who||'',from:r.from||'',day:r.to||'',at:at||'',said:r.said||0,got:0,rows:rows};for(var k in more)f[k]=more[k];if(kind!=='book')f.got=sum(rows,function(w){return w.v||0})+(r.nps||0);return f};
 if(r.kind==='cas'){var by={},k=[];r.funds.forEach(function(f){var w=f.who||r.name||'';if(!by[w]){by[w]=[];k.push(w)}by[w].push({isin:f.isin||'',name:f.name,fo:f.fo?hash(f.fo):'',dm:f.dm?1:0,u:f.close,p:f.nav||0,v:f.value||f.close*(f.nav||0),c:f.cost||0,day:f.navd||r.to,tx:(f.open>0?[[r.from||f.tx[0]&&f.tx[0][0]||r.to,0,f.open,'o']]:[]).concat(f.tx)})});
  return k.map(function(w){return one(w,'cas',by[w],{said:k.length>1?0:r.said||0,full:!r.bad})})}
 if(r.held)return[one(r.name,'dep',r.held.map(function(h){return{isin:h.isin||'',name:h.name,fo:h.fo?hash(h.fo):'',ac:h.ac?hash(h.ac):'',fund:h.folio?1:0,u:h.u,p:h.p,v:h.v,c:h.c||0,day:r.to,tx:[]}}),{all:!!r.all,acs:(r.acs||[]).map(hash),full:r.said?!!r.agrees:!r.bad,nps:r.nps||0,short:r.short||0})];
 var b=D.broker(r.sig),g={},rows=[];r.rows.forEach(function(w){var k=w.isin||w.sym||w.name,o=g[k]||(rows.push(g[k]={isin:w.isin||'',name:w.name,sym:w.sym||'',u:0,p:0,v:0,c:0,day:r.to||'',tx:[]}),g[k]);if(w.tx){o.tx.push(w.tx);return}o.u+=w.u;o.v+=w.v||0;o.c+=w.c||0;o.p=w.p||o.p;if(!w.p&&w.avg&&!o.p)o.avg=w.avg});
 rows.forEach(function(o){o.tx.sort(byDay)});return[one('',r.kind==='trades'?'book':'hold',rows,{broker:b,full:true})]};

/* ---------------------------------------------------------------- entries */
/* the same entry in two files of one source (statements that overlap) is one entry; two equal entries in one file are two */
D.join=function(a,b){if(!a)return b.slice();if(!b)return a.slice();var from=function(x){return x.length&&x[0][3]==='o'?x[0][0]:''},oa=from(a),ob=from(b);
 /* the statement that goes back further is the one that knows how it began */
 if(ob&&(!oa||oa<=ob))b=b.slice(1);else if(oa)a=a.slice(1);
 var key=function(t){return t[0]+'|'+t[1].toFixed(2)+'|'+t[2].toFixed(3)+'|'+t[3]},n={},out=a.slice();a.forEach(function(t){var k=key(t);n[k]=(n[k]||0)+1});b.forEach(function(t){var k=key(t);if(n[k]>0)n[k]--;else out.push(t)});return out.sort(byDay)};
var net=function(tx,day){return sum(tx||[],function(t){return!day||t[0]<=day?t[2]:0})};

/* ---------------------------------------------------------------- one person's files -> {items, gone, clash} */
/* files that speak of the same folios or accounts are one series: the later one takes the place of the earlier */
function series(F,ids){var G=[];F.forEach(function(f){var mine=ids(f),hit=G.filter(function(g){return!mine.length||!g.ids.length||mine.some(function(i){return g.ids.indexOf(i)>=0})}),g={ids:mine,f:[f]};hit.forEach(function(h){g.ids=g.ids.concat(h.ids);g.f=g.f.concat(h.f);G.splice(G.indexOf(h),1)});G.push(g)});
 G.forEach(function(g){g.f.sort(function(a,b){return when(a)<when(b)?-1:when(a)>when(b)?1:0})});return G.map(function(g){return g.f})}
var when=function(f){return f.day||f.at||''};
D.person=function(files,P,keep){P=P||{was:{},acts:{},px:{},stop:{},day:'',from:''};keep=keep||{};var I={},order=[],gone=[],clash=[];
 var now=function(r){return r.isin?P.was[r.isin]||r.isin:'n:'+(r.key||r.sym||r.name).toLowerCase()};
 /* how many of today's shares one share of that day has become. A bonus reaches a demat account after the day the price falls, so a statement of that very day is without it */
 var grown=function(i,day,paper){return(P.acts[i]||[]).reduce(function(f,a){return a[0]>day?f*a[1]:paper&&a[0]===day&&a[2]>1?f*a[2]:f},1)};
 var item=function(r){var k=now(r),x=I[k];if(!x){x=I[k]={key:k,c:[],f:[],d:[],h:[],b:{},rows:[]};order.push(k)}x.rows.push(r);return x};
 var put=function(r,f,paper){var i=now(r),day=r.day||when(f),g=r.isin?grown(i,day,paper):1;return{r:r,file:f,u:r.u*g,p:r.p>0?r.p/(r.isin?grown(i,day):1):0,avg:r.avg>0?r.avg/g:0,c:r.c||0,day:day,dated:!!(r.day||f.day),fo:r.fo,ac:r.ac,dm:r.dm,g:g,tx:txs(r,true),raw:r.tx||[],old:r.isin&&r.isin!==i&&!(P.acts[i]||[]).some(function(a){return a[0]>day})}};
 var txs=function(r,grow){var i=now(r);return(r.tx||[]).map(function(t){return r.isin&&grow?[t[0],t[1],t[2]*grown(i,t[0]),t[3]]:t})};
 /* the newest word on every folio or account. at: which list it goes to. id: what makes two rows the same row */
 var newest=function(S,at,id,paper,pick){var last=S[S.length-1],seen={};S.forEach(function(f){f.rows.filter(pick||function(){return true}).forEach(function(r){var k=now(r)+'|'+id(r),q=put(r,f,paper);q.id=k;if(seen[k]){if(seen[k].file===f){q.u+=seen[k].u;q.c+=seen[k].c;q.tx=q.tx.concat(seen[k].tx).sort(byDay);q.raw=q.raw.concat(seen[k].raw).sort(byDay)}else{q.tx=D.join(seen[k].tx,q.tx);q.raw=D.join(seen[k].raw,q.raw)}}seen[k]=q})});
  Object.keys(seen).forEach(function(k){var q=seen[k],x=item(q.r);if(q.file!==last&&last.full&&when(last)>when(q.file)&&q.u>0&&(!last.has||last.has(q.r))){if(!keep[k]){gone.push({id:k,r:q.r,u:q.u,v:q.u*q.p,day:when(last)});q.u=0;q.c=0;q.day=when(last);q.left=true}else gone.push({id:k,r:q.r,u:q.u,v:q.u*q.p,day:when(last),kept:true})}x[at].push(q)})};
 var K=function(k){return files.filter(function(f){return f.kind===k})},fo=function(r){return r.fo||''},ac=function(r){return r.ac||''};
 series(K('cas'),function(f){return f.rows.map(fo).filter(Boolean)}).forEach(function(S){newest(S,'c',fo)});
 var dep=series(K('dep'),function(f){return(f.acs||[]).concat(f.rows.map(ac)).filter(Boolean).concat(f.rows.map(fo).filter(Boolean).map(function(x){return'f'+x}))});
 dep.forEach(function(S){newest(S,'f',fo,true,function(r){return r.fund});newest(S,'d',ac,true,function(r){return!r.fund})});
 var heads=dep.map(function(S){return S[S.length-1]}).sort(function(a,b){return a.day<b.day?1:-1}),whole=heads.filter(function(f){return f.all})[0],first=heads[0];
 /* a broker's newest list replaces its older one, shares by shares and funds by funds */
 var bs={},isFund=function(r){return/^INF/.test(r.isin)||r.kind==='fund'};K('hold').forEach(function(f){[true,false].forEach(function(c){if(!f.rows.some(function(r){return isFund(r)===c}))return;(bs[f.broker+c]=bs[f.broker+c]||{c:c,f:[]}).f.push(f)})});
 for(var k in bs)(function(b){b.f.sort(function(p,q){return when(p)<when(q)?-1:1});var last=b.f[b.f.length-1],o={};for(var z in last)o[z]=last[z];newest(b.f,'h',function(){return last.broker},false,function(r){return isFund(r)===b.c})})(bs[k]);
 var books={};K('book').forEach(function(f){(books[f.broker]=books[f.broker]||[]).push(f)});
 for(k in books){var all={};books[k].forEach(function(f){f.rows.forEach(function(r){var j=now(r),a=all[j];if(!a){a=all[j]={r:r,tx:null,raw:null};item(r)}else item(r);a.tx=D.join(a.tx,txs(r,true));a.raw=D.join(a.raw,txs(r,false))})});for(var j in all)I[j].b[k]=all[j]}
 /* is a broker's account one the statements already cover? A consolidated statement covers every demat account; any other, when it lists half of what the broker does */
 var covers={},live={};order.forEach(function(j){var x=I[j];x.h.forEach(function(q){(live[q.file.broker]=live[q.file.broker]||{})[j]=1});for(var b in x.b)if(net(x.b[b].tx,first&&first.day)>0)(live[b]=live[b]||{})[j]=1;for(b in x.b)live[b]=live[b]||{}});
 for(k in live)(function(b){var n=Object.keys(live[b]),hit=n.filter(function(j){return I[j].d.length||I[j].f.length||I[j].c.length}).length;covers[b]=!!whole||heads.length+K('cas').length>0&&hit>=n.length/2})(k);
 var accounts={};heads.forEach(function(f){f.rows.forEach(function(r){if(!r.fund)accounts[r.ac||'?']=1});(f.acs||[]).forEach(function(a){accounts[a]=1})});var single=Object.keys(accounts).length<2&&Object.keys(covers).filter(function(b){return covers[b]}).length===1;
 var items=order.map(function(j){return settle(I[j],{covers:covers,whole:whole,first:first,single:single,clash:clash,P:P})}).filter(Boolean);
 /* NPS has no ISIN: the newest statement's figure */
 var nps=heads.filter(function(f){return f.nps>0}).sort(function(a,b){return b.nps-a.nps})[0];return{items:items,gone:gone,clash:clash,nps:nps?{v:nps.nps,day:nps.day}:null}};

/* ---------------------------------------------------------------- one thing one person holds: every source's word on it -> what is really there.
   {u units, p price in the file, day of it, cost, tx entries, net their sum, loose units nobody gave a date for, q {p, day} NSE's close, split} */
function settle(x,C){var P=C.P,part=[],use=function(q,tx,raw){part.push({q:q,u:q.u,c:q.c,tx:tx||[],raw:raw||[]});if(!q.left)q.r.used=true},late=function(a,b){return days(b.day)-days(a.day)},f=x.f.slice(),d=x.d.slice(),left=[];
 /* a folio in the fund statement and in the depository's: the fund statement, unless it is more than forty days behind */
 x.c.forEach(function(c){var i=f.map(function(q){return q.fo&&q.fo===c.fo}).indexOf(true);if(i<0)i=f.map(function(q){return(!q.fo||!c.fo)&&same(q.u,net(c.tx,q.day)+(c.u-net(c.tx)))}).indexOf(true);if(i<0){left.push(c);return}var q=f.splice(i,1)[0];if(late(c,q)>40){var g=q.u-net(c.tx);use(q,Math.abs(g)>.002*Math.max(q.u,1)?c.tx.concat([[q.day,0,g,'g']]):c.tx,c.raw)}else use(c,c.tx,c.raw)});
 /* units of a fund held in demat can be in both kinds of statement too */
 var dU=sum(d,function(q){return q.u});left.forEach(function(c){var then=net(c.tx,d[0]&&d[0].day)+(c.u-net(c.tx));if(d.length&&(c.dm||same(then,dU)&&dU>0)){var newer=d.reduce(function(a,q){return q.day>a.day?q:a},d[0]);if(late(c,newer)>0){d.forEach(function(q,i){use(q,i?[]:c.tx,i?[]:c.raw)})}else use(c,c.tx,c.raw);d=[]}else use(c,c.tx,c.raw)});
 f.forEach(function(q){use(q)});d.forEach(function(q){use(q)});
 var said=part.length>0||false,paper=part.slice(),pU=sum(part,function(o){return o.u}),pDay=part.reduce(function(m,o){return o.q.day>m?o.q.day:m},''),stmt=pDay||(C.whole||C.first||{}).day||'',mine={},add=[],more=0,inn=[],inr=[],tell=null,fund=x.rows.some(function(r){return/^INF/.test(r.isin)||r.kind==='fund'});
 x.h.forEach(function(h){(mine[h.file.broker]=mine[h.file.broker]||{}).h=h});for(var b in x.b)(mine[b]=mine[b]||{}).b=x.b[b];
 for(b in mine){var h=mine[b].h,t=mine[b].b,since=function(day){return t&&day?t.tx.filter(function(q){return q[0]>day}):[]};
  if(!C.covers[b]){/* an account the statements do not speak of: it stands by itself */
   if(h)add.push({q:h,u:Math.max(0,h.u+(h.dated?net(since(h.day)):0)),c:h.c,tx:t?t.tx:[],raw:t?t.raw:[]});else add.push({q:null,u:Math.max(0,net(t.tx)),c:0,tx:t.tx,raw:t.raw});if(h)h.r.used=true;continue}
  if(t){inn=inn.concat(t.tx);inr=inr.concat(t.raw)}
  if(h&&!said){/* the statement does not list it: purchased since, or gone since. A list that is newer counts */
   if(fund||h.day>stmt){add.push({q:h,u:h.u,c:h.c,tx:t?t.tx:[],raw:t?t.raw:[]});h.r.used=true;inn=[];inr=[]}else if(h.u>0)C.clash.push({x:x,r:h.r,a:0,aday:stmt,b:h.u,bday:h.day,dated:h.dated,use:0});continue}
  if(h&&!same(h.u,pU+(h.day>stmt?net(since(stmt).filter(function(q){return q[0]<=h.day})):0))){var win=C.single&&h.file.day&&h.day>stmt;tell={x:x,r:h.r,a:pU,aday:stmt,b:h.u,bday:h.day,dated:!!h.file.day,broker:b};if(win){paper.forEach(function(o){o.u=0});if(paper[0]){paper[0].u=h.u;paper[0].day=h.day}h.r.used=true;tell.use=h.u;C.clash.push(tell);continue}tell.use=pU;if(h.u>pU||C.single)C.clash.push(tell)}
  if(t&&stmt)more+=net(since(stmt))}
 if(!said&&!C.first&&inn.length&&!add.length){add.push({q:null,u:Math.max(0,net(inn)),c:0,tx:inn,raw:inr});inn=[];inr=[];more=0}
 if(!said&&C.first&&inn.length&&!add.length){/* a statement that does not list it, and trades older than the statement: it is no longer there */
  var after=Math.max(0,net(inn,'')-net(inn,stmt));add.push({q:null,u:after,c:0,tx:inn,raw:inr});inn=[];inr=[];more=0}
 part=part.concat(add);if(!part.length&&!inn.length)return null;
 var tx=[],raw=[];part.forEach(function(o){tx=tx.concat(o.tx);raw=raw.concat(o.raw)});var own=tx.length>0;if(inn.length&&!own){tx=inn;raw=inr}tx=tx.slice().sort(byDay);raw=raw.slice().sort(byDay);
 var u=Math.max(0,sum(part,function(o){return o.u})+more),qs=part.filter(function(o){return o.q}).map(function(o){return o.q}),q=qs.slice().sort(function(a,b){return(b.dated-a.dated)||(a.day<b.day?1:-1)})[0],cost=sum(part,function(o){return o.c}),isin=x.key.slice(0,2)==='n:'?'':x.key;
 if(!cost)x.h.forEach(function(h){cost=Math.max(cost,h.c)});if(u<5e-4)u=0;
 var s={seen:qs.length>0,u:u,p:q?q.p:0,day:q&&q.dated?q.day:'',cost:cost,tx:tx,net:net(tx),loose:0,at:q?q.day:''};
 if(!s.p){var l=tx.filter(function(t){return t[2]&&t[1]}).slice(-1)[0];if(l){s.p=Math.abs(l[1]/l[2]);if(!s.day)s.day=l[0];s.last=true}else if(q&&q.avg){s.p=q.avg;s.last=true;s.paid=true}}
 /* a file that had already counted a split into its old entries */
 if(tx.length&&u>0&&!same(s.net,u)&&same(net(raw),u)){s.tx=tx=raw;s.net=net(raw)}
 var known=isin&&(P.px[isin]!=null||P.acts[isin]);
 if(tx.length&&u>0&&!same(u,s.net)){var r=s.net>0?u/s.net:0;/* more shares than were purchased, by a clean multiple, and no price list to say why: a split or a bonus */
  if(!known&&!fund&&!(own&&part.some(function(o){return!o.tx.length&&o.u>0}))&&[2,3,4,5,10,1.5,1.25,1.2,20].some(function(k){return Math.abs(r/k-1)<.004})){s.tx=tx.map(function(t){return[t[0],t[1],t[2]*r,t[3]]});s.net=u}else if(u>s.net)s.loose=u-Math.max(0,s.net)}else if(!tx.length)s.loose=u;
 var g=part.reduce(function(m,o){return o.q&&o.u>0?Math.max(m,o.q.g):m},1);if(g!==1){s.u=u=Math.floor(u+.01);s.split=g;s.was=u/g}
 price(s,isin,qs.filter(function(q){return q.u>0}),x,P,fund);
 return{key:x.key,isin:isin,rows:x.rows,s:s}}
/* NSE's latest close, where it is the price of the same thing. After a demerger or a merger only a newer statement can say what is held, so the file's own price stays */
function price(s,isin,qs,x,P,fund){if(!isin)return;var c=P.px[isin],pd=Array.isArray(c)?c[1]:P.day,p=Array.isArray(c)?c[0]:c,stop=P.stop[isin]||[];if(!(p>0)||x.rows.some(function(r){return r.code}))return;
 if(qs.some(function(q){return q.old||stop.some(function(d){return d>q.day})})){s.stop=true;return}
 var first=s.tx[0]&&s.tx[0][0]||'9';if(!s.seen){if(first<P.from)return;if(stop.some(function(d){return d>first}))s.apart=stop.filter(function(d){return d>first})[0]}
 var name=x.rows[0].name||'';if(!fund&&R.kind(isin,name)==='bond'&&!(P.trust||[]).some(function(t){return t===isin})&&s.p>0&&!s.last&&Math.abs(Math.log(p/s.p))>.7){s.odds=true;return}
 if(!s.day||pd>s.day){s.q={p:p,day:pd};delete s.paid}}

/* ---------------------------------------------------------------- the whole family. files: [{id, p (whose), kind, ...}].
   A folio or a demat account named in two people's files is one account: the newest statement says whose it is and what is in it, whichever file came first */
D.all=function(files,people,P,keep){var own={},twice=[],out={items:[],gone:[],clash:[],nps:[],twice:twice},paper=function(f){return f.kind==='cas'||f.kind==='dep'};
 var ids=function(f){return f.rows.map(at).concat(f.acs?f.acs.map(function(a){return'a'+a}):[]).filter(Boolean)},at=function(r){return r.fo?'f'+r.fo:r.ac?'a'+r.ac:''},thing=function(r){return P&&P.was[r.isin]||r.isin||r.name};
 files.forEach(function(f){f.rows.forEach(function(r){delete r.used})});
 files.slice().sort(function(a,b){return paper(b)-paper(a)||(when(a)<when(b)?1:when(a)>when(b)?-1:0)}).forEach(function(f){ids(f).forEach(function(i){if(!own[i])own[i]={p:f.p,f:f,has:{}};if(own[i].p===f.p)f.rows.forEach(function(r){if(at(r)===i)own[i].has[thing(r)]=1})})});
 var F=[];files.forEach(function(f){var away={},g={},far=function(i){return i&&own[i].p!==f.p};for(var k in f)g[k]=f[k];if(f.two)g.broker=f.broker+'#'+f.id;
  g.rows=f.rows.filter(function(r){var i=at(r);if(!far(i))return true;if(!paper(f)&&!own[i].has[thing(r)])return true;twice.push({r:r,p:f.p,by:own[i].p});if(paper(f))(away[own[i].p]=away[own[i].p]||[]).push(r);return false});
  if(f.acs)g.acs=f.acs.filter(function(a){return!far('a'+a)});if(g.rows.length||g.acs&&g.acs.length||g.nps>0||!f.rows.length){if(f.rows.length&&!g.rows.length)g.full=false;F.push(g)}
  /* the older file still gives its dates to the person who has the account now */
  for(var q in away){var z={};for(k in g)z[k]=g[k];z.p=q;z.rows=away[q];z.acs=away[q].map(function(r){return r.ac}).filter(function(x,i,l){return x&&l.indexOf(x)===i});z.nps=0;F.push(z)}});
 people.forEach(function(p){var mine=F.filter(function(f){return f.p===p.id});if(!mine.length)return;var o=D.person(mine,P,keep);o.items.forEach(function(x){x.p=p.id;out.items.push(x)});if(o.nps)out.nps.push({p:p.id,v:o.nps.v,day:o.nps.day});['gone','clash'].forEach(function(k){o[k].forEach(function(g){g.p=p.id;out[k].push(g)})})});return out};
root.TrackerJoin=D;if(typeof module!=='undefined')module.exports=D;
})(typeof window!=='undefined'?window:globalThis);
