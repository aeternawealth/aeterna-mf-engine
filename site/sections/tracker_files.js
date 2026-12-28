/* Reads the files a visitor drops on /portfolio-tracker/: CAMS and KFintech statements, NSDL and CDSL statements, broker tables.
   No page, no network: tests/test_tracker_files.py runs this in node and checks it against casparser (MIT), whose notes on how these
   statements are laid out it follows. The statements carry their own arithmetic (units x price = value, the running balance), and that,
   not where a column stands, decides which number is which. PANs are never read out, passwords never kept. */
(function(root){
"use strict";
var R={};
var MON={jan:1,feb:2,mar:3,apr:4,may:5,jun:6,jul:7,aug:8,sep:9,oct:10,nov:11,dec:12},two=function(x){return('0'+x).slice(-2)};
/* a date as people and brokers write it, day before month -> 2026-04-15 */
R.date=function(s){s=String(s==null?'':s).trim();var m;
 if(m=s.match(/^(\d{4})[-\/](\d{1,2})[-\/](\d{1,2})/))return ok(m[1],m[2],m[3]);
 if(m=s.match(/^(\d{1,2})[-\s\/.]*([A-Za-z]{3})[a-z]*[-\s\/.,]*(\d{4}|\d{2})\b/))return ok(m[3],MON[m[2].toLowerCase()],m[1]);
 if(m=s.match(/^(\d{1,2})[-\/.](\d{1,2})[-\/.](\d{4})/))return ok(m[3],m[2],m[1]);
 if(/^\d{5}(\.\d+)?$/.test(s)){var d=new Date(Date.UTC(1899,11,30)+Math.floor(+s)*864e5);return d.toISOString().slice(0,10)}
 return''};
function ok(y,m,d){y=+y<100?2000+ +y:+y;m=+m;d=+d;return y>1963&&y<2100&&m>=1&&m<=12&&d>=1&&d<=31?y+'-'+two(m)+'-'+two(d):''}
/* 1,23,456.78 and (1,000.00) and .196 ; null when it is not a number */
R.num=function(s){s=String(s==null?'':s).replace(/[₹\s]|^Rs\.?|INR/gi,'');if(!/^\(?[-+]?(\d[\d,]*(\.\d*)?|\.\d+)\)?$/.test(s))return null;var neg=/^\(|^-/.test(s),x=parseFloat(s.replace(/[(),+-]/g,''));return isFinite(x)?(neg?-x:x):null};
/* the last digit of an ISIN is worked out from the rest: a word that looks like one is refused */
R.isin=function(s){if(!/^[A-Z]{2}[A-Z0-9]{9}\d$/.test(s))return false;var d=s.replace(/[A-Z]/g,function(c){return c.charCodeAt(0)-55}),sum=0;for(var i=d.length-1,k=0;i>=0;i--,k++){var x=+d[i];if(k%2){x*=2;if(x>9)x-=9}sum+=x}return sum%10===0};
var near=function(a,b,t){return Math.abs(a-b)<=t};
/* what an ISIN is, and the company's own four letters */
R.kind=function(i,name){if(/^INF/.test(i))return'fund';if(/^IN[E9]/.test(i))return i.slice(7,9)==='01'||i[2]==='9'?'share':'bond';if(/^IN00/.test(i)&&/gold/i.test(name||''))return'gold';return/^IN/.test(i)?'bond':'share'};
R.company=function(i){return/^IN[E9]/.test(i)&&i.slice(7,9)==='01'?i.slice(3,7):/^IN/.test(i)?null:i};

/* ---------------------------------------------------------------- a page's pieces of text -> its lines, top to bottom.
   it: [{s,x,y,w}], y from the foot of the page */
/* what PDF.js hands over, without what is no part of the table: the code stamped down the edge of every CAMS and KFintech page, turned on its
   side, and the Hindi laid over the English */
R.items=function(a){return a.filter(function(o){var t=o.transform;return t&&Math.abs(t[1])<=Math.abs(t[0])}).map(function(o){return{s:(o.str||'').replace(/[\u0900-\u0dff]+/g,' '),x:o.transform[4],y:o.transform[5],w:o.width||0}})};
/* the same words again a hair away (dates printed twice, words drawn with a shadow) are one */
R.lines=function(it,page){var seen={},a=it.filter(function(o){if(!o.s.trim())return false;var q=seen['$'+o.s]=seen['$'+o.s]||[];if(q.some(function(p){return near(p.x,o.x,1.6)&&near(p.y,o.y,1.6)}))return false;q.push(o);return true}).sort(function(p,q){return q.y-p.y||p.x-q.x}),L=[];
 a.forEach(function(o){var l=L[L.length-1];if(l&&near(l.y,o.y,2))l.it.push(o);else L.push({y:o.y,page:page,it:[o]})});
 L.forEach(function(l){l.it.sort(function(p,q){return p.x-q.x});var s='',end=null;l.it.forEach(function(o){if(end!=null&&o.x-end>1.4&&!/\s$/.test(s))s+=' ';s+=o.s;end=Math.max(end||0,o.x+o.w)});l.s=s.replace(/\s+/g,' ').trim()});return L};

/* ---------------------------------------------------------------- CAMS and KFintech, with every purchase and redemption */
var NUM='\\(?-?(?:\\d[\\d,]*\\.\\d+|\\.\\d+)\\)?',TAIL=new RegExp('((?:\\s+'+NUM+'){1,4})\\s*$'),DAY='(\\d{1,2}-[A-Za-z]{3}-\\d{4})';
function what(s,u){s=s.toLowerCase();var div=/(?:div\.|dividend|idcw)/.test(s)&&!/switch|sip|purchase|redempt|systematic/.test(s);
 if(u==null)return/stamp/.test(s)?'x':/\bstt\b|\btds\b|tax/.test(s)?'':div||/payout/.test(s)?'p':'';
 if(/reinvest/.test(s)&&(div||/idcw|div/.test(s)))return'd';if(/revers(?:al|ed)|rejection|dishonou?red|mismatch|insufficient\s+balance|payment\s+not\s+received/.test(s))return'r';
 if(/switch|\bs\s*t\s*p\b|systematic\s+transfer|merger/.test(s))return's';if(/bonus|segregat/.test(s))return'd';if(/gift|transmission/.test(s))return'g';return''}
/* which of the numbers at the end of a row are rupees, units and the price: the running balance settles it */
function cells(v,bal){var t=[],add=function(a,u,b){var want=b==null?0:Math.min(Math.abs(bal+u-b),Math.abs(bal-u-b)),pr=a!=null&&u&&v.length===4?Math.abs(Math.abs(a/u)-v[2])/Math.max(.01,v[2])*.01:0;t.push({a:a,u:u,b:b,e:want+pr})};
 if(v.length===4)add(v[0],v[1],v[3]);if(v.length===3){add(v[0],v[1],v[2]);add(null,v[0],v[2]);add(v[0],v[1],null);t[2].e+=.02}if(v.length===2){add(null,v[0],v[1]);add(v[0],v[1],null);t[1].e+=.02}if(v.length===1)return{a:v[0],u:null,b:null,e:0};
 return t.sort(function(p,q){return p.e-q.e})[0]}
R.cas=function(L){var out={kind:'cas',name:'',from:'',to:'',funds:[],bad:0,rows:0,said:0},cur=null,fo='',sum=0,head=null,holder='',names={},wait=0,m;
 var close=function(){head=[]};
 L.forEach(function(l,i){var s=l.s;
  if(!out.from&&(m=s.match(new RegExp(DAY+'\\s+To\\s+'+DAY,'i')))){out.from=R.date(m[1]);out.to=R.date(m[2])}
  if(!out.name&&/e-?mail\s*id/i.test(s)){var at=l.it.filter(function(o){return/e-?mail/i.test(o.s)})[0];for(var j=i+1;at&&j<Math.min(L.length,i+5);j++){var c=L[j].it.filter(function(o){return near(o.x,at.x,8)&&/^[A-Za-z][A-Za-z .']{3,50}$/.test(o.s.trim())})[0];if(c){out.name=c.s.trim();break}}}
  if((m=s.match(/Folio\s+No\s*[:.]\s*(\d[\d\/ ]*)/i))&&!/^\d{1,2}[-\s]*[A-Za-z]{3}/.test(s)){head=[];holder='';wait=2;cur=null;fo=plain(m[1]);return}
  /* the first page may add everything up */
  if(!out.funds.length&&/portfolio\s+summary/i.test(s))sum=1;if(sum===1&&/^(grand\s+)?total\b/i.test(s)&&(m=s.match(CASH))){sum=2;out.said=R.num(m[m.length-1])}
  if(wait){wait--;if(!holder&&/^[A-Z][A-Za-z .'&-]{4,60}$/.test(s)&&/ /.test(s)&&!/\b(Date|Transaction|Amount|Units|Registrar|Nominee|Fund)\b/.test(s))holder=s}
  if(m=s.match(/Opening\s+Unit\s+Balance\s*:?\s*([\d,.]+)/i)){if(head){cur=scheme(head);head=null;if(cur){cur.open=R.num(m[1])||0;cur.bal=cur.open;cur.who=holder;cur.fo=fo;if(holder)names[holder]=(names[holder]||0)+1;out.funds.push(cur)}else out.bad++}return}
  var foot=false;
  if(cur){if(m=s.match(/Closing\s+Unit\s+Balance\s*:?\s*([\d,.]+)/i)){cur.close=R.num(m[1]);foot=true;close()}
   if(m=s.match(new RegExp('NAV\\s+on\\s+'+DAY+'\\s*:\\s*(?:INR|Rs\\.?)?\\s*([\\d,.]+)','i'))){cur.navd=R.date(m[1]);cur.nav=R.num(m[2]);foot=true}
   if(m=s.match(new RegExp('(?:Valuation|Market\\s+Value)\\s+on\\s+'+DAY+'\\s*:\\s*(?:INR|Rs\\.?)?\\s*([\\d,.]+)','i'))){cur.value=R.num(m[2]);foot=true}
   if(m=s.match(/Total\s+Cost\s+Value\s*:?\s*(?:INR|Rs\.?)?\s*([\d,.]+)/i)){cur.cost=R.num(m[1]);foot=true}}
  if(head){if(!foot)head.push(s);return}
  if(!cur||foot)return;
  if(!(m=s.match(/^(\d{1,2}[-\s]*[A-Za-z]{3}[-\s]*\d{4})\s*(.*)$/)))return;var day=R.date(m[1]),rest=' '+m[2],q=rest.match(TAIL);if(!day||!q)return;
  var text=rest.slice(0,rest.length-q[0].length),v=q[1].trim().split(/\s+/).map(R.num),c=cells(v,cur.bal),a=c.a,u=c.u;if(u==null){var k0=what(text+' '+(L[i+1]&&!TAIL.test(' '+L[i+1].s)?L[i+1].s:''),null);if(a&&k0){out.rows++;cur.tx.push([day,Math.abs(a),0,k0])}return}
  /* brackets now and then only mean "see note": the balance knows the sign */
  if(c.b!=null){if(!near(cur.bal+u,c.b,.006)&&near(cur.bal-u,c.b,.006)){u=-u;if(a!=null)a=-a}if(!near(cur.bal+u,c.b,.006)){out.bad++;/* a line above was lost: the printed balance says how many units it moved, and the day's price what they were worth */cur.tx.push([day,0,c.b-cur.bal-u,'g'])}cur.bal=c.b}else cur.bal+=u;
  var tail=L[i+1]&&L[i+1].page===l.page&&l.y-L[i+1].y<10&&!/^\d{1,2}[-\s]*[A-Za-z]{3}/.test(L[i+1].s)?' '+L[i+1].s:'';
  out.rows++;cur.tx.push([day,a==null?0:Math.abs(a)*(u<0?-1:1),u,what(text+tail,u)])});
 out.funds.forEach(function(f){if(f.close==null)f.close=f.bal;f.whole=near(f.bal,f.close,.006);if(!f.whole){out.bad++;if(f.tx.length)f.tx.push([f.tx[f.tx.length-1][0],0,f.close-f.bal,'g'])}delete f.bal});
 if(!out.said)out.said=Math.round(out.funds.reduce(function(t,f){return t+f.value},0)*100)/100;
 if(!out.name)out.name=Object.keys(names).sort(function(a,b){return names[b]-names[a]})[0]||'';return out};
var CODE=/^\s*(?=[A-Z0-9 ]{0,40}[A-Z])[A-Z0-9]+(?: [A-Z0-9]+)*-/i,MARK=/Registrar\s*:|Advisor\s*:|ISIN\s*:|\bARN-?\d+\b|\bINA\d+\b|\b(?:CAMS|KFINTECH|KFIN|KARVY)\b|\bdemat\s*\)/i;
function scheme(h){var k=-1;for(var i=0;i<h.length;i++)if(CODE.test(h[i])&&!/^\s*ARN/i.test(h[i])){k=i;break}
 if(k<0)return null;var part=[h[k]];for(i=k+1;i<h.length&&i<k+5;i++)if(MARK.test(h[i])||/(ISIN|Registrar|Advisor)\s*:\s*[A-Z0-9]{0,11}\s*$/i.test(h[i-1])||(/\(\s*Advisor\s*:[^)]*$/i.test(h[i-1])))part.push(h[i]);
 var all=part.join(' ');if(!/Registrar|ISIN/i.test(all))return null;
 var isin='',c=all.toUpperCase().match(/INF[0-9A-Z]{9}/g)||[];c.forEach(function(x){if(!isin&&R.isin(x))isin=x});
 if(!isin){var a=all.toUpperCase().match(/ISIN\s*:\s*(INF[0-9A-Z]{0,8})\b/);if(a)(all.toUpperCase().match(/\b[0-9A-Z]{1,9}\b/g)||[]).forEach(function(x){if(!isin&&R.isin(a[1]+x))isin=a[1]+x})}
 var n=all.replace(CODE,'').replace(/[-\s]*\(\s*Advisor\s*:[^)]*\)/i,'').replace(/[-\s]*ISIN\s*:\s*INF[A-Z0-9]*/i,'').replace(/\s*(\(\s*Advisor\s*:|Registrar\s*:?|Nominee\s+\d|\bARN-?\d+\b|\bINA\d+\b|\b(?:CAMS|KFINTECH|KFIN|KARVY)\b).*$/i,'').replace(/\((formerly|erstwhile|(non[-\s]*)?demat).*?(\)|$)/ig,'').replace(/\s+/g,' ').replace(/[^A-Za-z0-9)]+$/,'').trim();
 return{isin:isin,name:n,open:0,close:null,nav:0,navd:'',value:0,cost:0,dm:/\(\s*demat/i.test(all)?1:0,fo:'',tx:[]}}

/* ---------------------------------------------------------------- NSDL and CDSL, and any statement that lists ISINs beside units, a price and a value */
var ISIN=/\bIN[A-Z0-9]{9}\d\b/,CASH=/\d[\d,]*\.\d\d(?!\d)/g,MENU=/demat\s+accounts?\b.*mutual\s+fund\s+folios|mutual\s+fund\s+folios.*demat\s+accounts?\b/i,
 TITLE=/^(equity shares|equities|preference shares|mutual funds(?: units held with the amc)?|corporate bonds|sovereign gold bonds|alternate investment funds?|money market instruments|securiti[sz]ed instruments|government securities|postal saving scheme|national pension system|zero coupon zero principal)\s*(\([A-Z]+\))?$/i;
/* a folio number as every statement would write it: no spaces, no "/0", no zeros in front */
function plain(s){return String(s||'').replace(/\s+/g,'').split('/')[0].replace(/^0+/,'')}
/* the demat account a line names: a BO ID, or a DP ID and a Client ID, which side by side are the same sixteen characters */
function account(s){var m=s.match(/(?:BO\s*ID|DPID)\s*(?:[:\s-]|BO\s*ID|DPID|BO)*([A-Z]{2}\d{6}\s?\d{8}|\d{8}\s?\d{8})\b/i)||s.match(/DP\s*ID\s*:?\s*([A-Z0-9]{8})\b.*?Client\s*ID\s*:?\s*([A-Z0-9]{6,8})\b/i);return m?(m[1]+(m[2]||'')).replace(/\s/g,'').toUpperCase():''}
/* what a column holds, from its head */
function column(s){return/profit|loss|gain|return|reali/i.test(s)?'gain':/average|\bavg/i.test(s)?'avg':/cost|invested/i.test(s)?'cost':/coupon|frequency/i.test(s)?'coupon':/maturity|\bdate\b/i.test(s)?'date':/\bnav\b|price/i.test(s)?'price':/face/i.test(s)?'face':/folio/i.test(s)?'folio':/valu/i.test(s)?'value':/units|shares|bonds|\bbal|quantity|\bno\. of/i.test(s)?'units':''}
/* the heads of a table that begin on this line and may run over the next ones, or null */
function heads(L,i){var l=L[i],it=[],j=i,end=i,q,own=function(o){return o.s.length<45&&(column(o.s)||/isin|security|company|scheme|symbol/i.test(o.s))};if(!l.it.some(own))return null;
 for(;j<L.length&&L[j].page===l.page&&l.y-L[j].y<30&&!ISIN.test(L[j].s)&&!/\d\.\d\d/.test(L[j].s);j++){q=L[j].it.filter(own);if(q.length)end=j+1;it=it.concat(q)}
 var s=it.map(function(o){return o.s}).join(' '),bond=/coupon/i.test(s)&&/maturity|frequency/i.test(s),fund=/folio/i.test(s)&&/\bnav\b|price/i.test(s)&&/valu/i.test(s),C=[];
 if(!bond&&!fund&&!(/isin|company|security|symbol/i.test(s)&&/\bnav\b|price/i.test(s)&&/valu/i.test(s)))return null;
 it.sort(function(a,b){return a.x-b.x}).forEach(function(o){var c=C[C.length-1];if(c&&o.x<c.x2-1){c.s+=' '+o.s;c.x2=Math.max(c.x2,o.x+o.w)}else C.push({s:o.s,x:o.x,x2:o.x+o.w})});
 C.forEach(function(c){c.k=column(c.s)});if(C.some(function(c){return c.x2-c.x>150}))C=[];
 var at=function(k){return C.filter(function(c){return c.k===k}).map(function(c){return c.x})[0]},a=at('cost'),b=at('price');
 return{end:end,bond:bond,fund:fund,cols:C,order:a==null||b==null?'':a<b?'F':'C'}}
/* the head a number stands under */
function off(h,c){return Math.max(0,h.x-c.x2,c.x-h.x2)+Math.abs(h.x+h.x2-c.x-c.x2)/1e3}
function under(T,c){var k='',d=40;(T.cols||[]).forEach(function(h){var g=off(h,c);if(g<d){d=g;k=h.k}});return k}
/* which of a row's numbers are the units, the price, the value and the cost. The value is the printed one; units x price is the check on it, and tells it from the
   cost, which is also units x a price. no: 'none held', 'no value' printed, or 'not read' */
function sums(n,T,isin,kind){var k=n.length,fund=T.f&&!/^IN[^F]/.test(isin),r=null,
  hit=function(a,b,c,loose){if(r||a<0||c>=k||/\.\d{3,}$/.test(n[c].s))return;var v=n[c].v,x=n[a].v*n[b].v;if(v>0&&x>0&&near(x,v,loose?v*.005:Math.max(.03,v*2e-5,n[a].v*6e-5)))r={u:n[a].v,p:loose?v/n[a].v:n[b].v,v:v,c:0,a:a,b:b}},
  head=function(w){var at=-1,d=40,h=(T.cols||[]).filter(function(q){return q.k===w})[0];if(h)n.forEach(function(q,i){var g=off(h,q);if(g<d&&under(T,q)===w){d=g;at=i}});return at},
  /* no sum fits: what stands under Value counts, if the units stand under theirs or are at least of the right size for the price */
  take=function(i,u,c,cost){var p=n[c].v/u,q=c>1&&c-1!==i?n[c-1].v:0;return!(n[c].v>0)?{no:u>0?'no value':'none held'}:u>0&&(T.bond||i>=0&&under(T,n[i])==='units'||!q||near(p,q,q*.25))?{u:u,p:p,v:n[c].v,c:cost||0}:{no:'not read'}};
 if(!k)return{no:'none held'};
 if(fund){if(k>1&&/^\d{1,2}$/.test(n[1].s)&&n[1].x-n[0].x<35){n.splice(1,1);k--}                /* a stray digit of the UCC */
  [0,1].forEach(function(l){if(T.f==='C')hit(0,1,3,l);hit(0,3,4,l);hit(0,1,3,l);hit(0,2,3,l);hit(1,2,3,l)});if(r){r.c=r.b===2?r.a?0:n[1].v:n[2].v;return r}
  hit(0,1,2,0);hit(0,1,2,1);var paid=r&&(T.f==='F'&&k>4||under(T,n[2])==='cost');if(r&&!paid)return r;
  var c=head('value'),i=T.f==='F'?4:k>3?3:2;if(c<0&&T.cols&&T.cols.some(function(h){return h.k==='value'}))return{no:n[0].v>0?'no value':'none held'};
  if(c<0)c=i<k&&(T.f==='F'||!n[1].v||!n[i].v)?i:-1;if(c<1)return{no:'not read'};return take(0,n[0].v,c,paid?n[2].v:0)}
 var z=k-1,h=(T.cols||[]).filter(function(q){return q.k==='value'})[0],c1=head('value'),q=head('units'),u=q>=0&&!T.f?n[q].v:0;
 if(c1>1&&!T.f)z=c1;
 var some=function(e){return e.reduce(function(m,x){return Math.max(m,x.v)},0)},held=u||(z===3?n[1].v:some(n.slice(0,Math.max(1,z-1))));
 if(h&&!T.f&&n[z].x2<h.x-3||/\.\d{3,}$/.test(n[z].s))return{no:some(n.slice(0,z+1))>0?'no value':'none held'};  /* the Value cell is empty */
 if(T.bond)return z>1?take(u?q:z-2,u||n[z-2].v,z):{no:'not read'};
 if(!n[z].v)return{no:held>0?'no value':'none held'};
 for(var a=z-2;a>=0;a--)hit(a,z-1,z,0);for(a=z-3;a>=0;a--)hit(a,z-2,z-1,0);for(a=z-2;a>=0;a--)hit(a,z-1,z,1);
 if(!r&&kind==='held')for(var x=k-1;x>1;x--)for(var b=x-1;b>0;b--)for(a=b-1;a>=0;a--)hit(a,b,x,0);
 if(r){if(kind==='summary'&&r.a>0)r.c=n[r.a-1].v;else if(kind==='held')for(b=r.a+1;b<r.b-1;b++)if(near(r.u*n[b].v,n[b+1].v,Math.max(.03,n[b+1].v*2e-5)))r.c=n[b+1].v;return r}
 if(kind==='summary'&&z>1)return take(z-2,n[z-2].v,z,z>2?n[z-3].v:0);
 return c1===z&&!T.f?take(u?q:-1,held,z):{no:'not read'}}
/* the statement's own figure for everything it covers. Never a sub total, never one table's: a Grand Total counts only where it stands before the holdings, under
   the list of accounts. 0 when none is printed */
function whole(L,kind,to){var first=L.length,nps=L.length,cash=function(s){return(s.match(CASH)||[]).map(R.num)},MONTH=/^([A-Z][a-z]{2})[a-z]*[\s'-]*(\d{4}|\d\d)\b/i,x=0;
 if(kind==='summary'){L.forEach(function(l){var c=/^(grand\s+|portfolio\s+)?total\b/i.test(l.s)?cash(l.s):[];if(c.length)x=c[c.length-1]});return x}
 L.forEach(function(l,i){if(i<nps&&/\bNPS\s+TRUST\b/i.test(l.s))nps=i;if(i<first&&(ISIN.test(l.s)||i===nps))first=i});
 /* beside the words, close to them, or in the row of the statement's own month */
 var by=function(re,end,far){for(var i=0;i<end;i++){var l=L[i],m=l.s.match(re);if(!m||/\bNPS\b|pension/i.test(l.s))continue;var c=cash(m[1]);if(c.length)return c[0];if(!far)continue;
   for(var j=Math.max(0,i-1);j<L.length&&L[j].page===l.page;j++){var s=L[j].s,q=s.match(MONTH);c=cash(s);if(j===i||c.length<1)continue;if(q&&MON[q[1].toLowerCase()]){if(ok(q[2],MON[q[1].toLowerCase()],1).slice(0,7)===to.slice(0,7))return c[0]}else if(c.length===1&&near(l.y,L[j].y,26)&&!/[a-z]{3}/i.test(s))return c[0]}}return 0};
 x=by(/(?:consolidated|total)\s+portfolio\s+valu(?:e|ation)\b(.*)$/i,nps,true);if(x)return x;
 for(var i=0;i<first;i++)if(/\bgrand\s+total\b/i.test(L[i].s)&&cash(L[i].s).length)return Math.max.apply(null,cash(L[i].s));
 for(i=first;i>0&&L[i-1].page>2;)i--;return by(/portfolio\s+valu(?:e|ation)\b(.*)$/i,i,true)}
R.held=function(L,kind){kind=kind||'held';var out={kind:kind,name:'',to:'',held:[],bad:0,total:0,unread:[],none:[],acs:[],all:false,said:0,agrees:false,short:0},all=L.map(function(l){return l.s}).join('\n'),m;
 if(m=all.match(/(?:to|as\s+on)\s*:?\s*(\d{1,2}[-\/][A-Za-z0-9]{2,3}[-\/]\d{4})/i))out.to=R.date(m[1]);
 if(m=all.match(/([A-Z][A-Za-z .']{3,50}?)\s*\(\s*PAN\s*:/))out.name=m[1].trim();
 out.all=kind==='demat'&&L.some(function(l){return l.it.concat(l).some(function(o){return/^\s*((NSDL|CDSL|your)\s+)?consolidated\s+account\s+statement\s*(\(\s*CAS\s*\))?\s*($|[-:|\d]|for\b|as\b)/i.test(o.s)})});
 var T={f:''},stop=false,ac='',full={},rows=[],pages={},nps=[],upto=-1,F=kind==='summary',FOL=/^(\d{4,})(\s*\/\s*\d*)?(\s+(DIRECT|REGULAR|ARN\S*))?$/i,DATE=/^\d{1,2}[-\/]([A-Za-z]{3}|\d{1,2})[-\/]\d{4}$/;
 L.forEach(function(l,i){var s=l.s,P=pages[l.page]=pages[l.page]||[],cash=/\d\.\d\d/.test(s),found=[],id,h;l.bar=false;P.push(l);
  if(!F){
   if(MENU.test(s)&&!cash){l.bar=true;return}                                                   /* the menu along the top of every page */
   if(!/holding/i.test(s)&&/statement\s+of\s+transactions?|transactions?\s+(details|statement|particulars|for\s+the\s+period)|\b(op|cl|opening|closing)\.?\s*bal(ance|\.|\b).*\b(credit|debit)\b/i.test(s)){stop=l.bar=true;return}
   if(/holding\s+statement|holdings?\s+as\s+(on|of)/i.test(s)){stop=false;l.bar=true;T={f:''};return}
   if(/mutual\s+funds?\s+units\s+held\s+as/i.test(s)||!cash&&/^mutual\s+fund\s+folios\s*(\(F\)|$)/i.test(s)){stop=false;l.bar=true;T={f:/units/i.test(s)?'C':'F'};return}
   id=account(/DP\s*ID/i.test(s)&&!/Client/i.test(s)&&L[i+1]?s+' '+L[i+1].s:s);
   if(id&&(!stop||/DP\s*Name\s*:|^\s*(DP\s*ID|BO\s*ID|NSDL|CDSL)/i.test(s))){if(out.acs.indexOf(id)<0)out.acs.push(id);l.bar=true;if(!cash){ac=id;T={f:''};if(!full[id])stop=false}return}
   if(/(NSDL|CDSL)\s+Demat\s+Account/i.test(s)){l.bar=true;if(/holder/i.test(s)){ac='';T={f:''}}return}
   if(/\bgrand\s+total\b/i.test(s)&&!rows.length)ac='';
   if(!cash&&TITLE.test(s)){l.bar=true;T={f:''};return}
   if(!stop&&i>=upto&&(h=heads(L,i))){upto=h.end;T={f:h.fund?h.order||T.f||'F':h.bond?'':T.f,cols:h.cols,bond:h.bond}}
   if(stop||i<upto||/\btotal\b/i.test(s)||/\bISIN\s*:/i.test(s)&&kind==='demat')l.bar=true;
   if(!stop&&/\bNPS\s+TRUST\b/i.test(s))nps.push(l)}
  l.it.forEach(function(o){var w=o.s.replace(/[\u00ad\u0002\ufffe]/g,'-').trim();(w.toUpperCase().match(/\bIN[A-Z0-9]{9}\d\b/g)||[]).forEach(function(x){if(R.isin(x))found.push([x,o])});
   /* an ISIN too long for its cell goes on underneath */
   var h=w.match(/^(IN[A-Z0-9]{3,10})-?$/);if(h&&h[1].length<12)for(var k=i+1;k<Math.min(L.length,i+4)&&L[k].page===l.page&&l.y-L[k].y<16;k++)L[k].it.forEach(function(p){var y=h[1]+p.s.trim().split(/\s/)[0];if(near(p.x,o.x,7)&&y.length===12&&R.isin(y)&&!found.length)found.push([y,o])})});
  if(l.bar&&!F)return;
  /* a fund's line in the folio table, printed without its ISIN */
  if(!found.length&&T.f&&!/\btotal\b/i.test(s)&&l.it.some(function(o){return FOL.test(o.s.trim())})&&l.it.filter(function(o){return/^[\d,]*\.\d+$/.test(o.s.trim())}).length>1)found.push(['',{x:-99}]);
  if(!found.length||kind==='demat'&&l.it.some(function(o){return DATE.test(o.s.trim())})&&(!found[0][0]||R.kind(found[0][0])!=='bond'))return;
  found.forEach(function(f){rows.push({isin:f[0],l:l,k:P.length-1,x:f[1].x,T:T,ac:ac,own:l.it.some(function(o){return FOL.test(o.s.trim())})});if(ac&&!T.f)full[ac]=1})});
 rows=rows.filter(function(r){return r.isin||!rows.some(function(q){return q.isin&&!q.own&&q.l.page===r.l.page&&near(q.l.y,r.l.y,9)})});
 /* which lines belong to a row: between two rows the widest gap parts them, so a long name never runs into the next one */
 var part=function(P,a,b){var j=a+1,g=0,cut=b;for(;j<=b;j++){var d=P[j-1].y-P[j].y;if(P[j].bar)return[j,j];if(d>=g-.5){g=Math.max(g,d);cut=j}}return[cut,cut]};
 rows.forEach(function(r,e){var P=pages[r.l.page],A=rows[e-1],B=rows[e+1],lo=r.k,hi=r.k+1,words=[],n=[],fo='',at=null;
  if(B&&B.l.page===r.l.page){if(B.k>r.k)hi=part(P,r.k,B.k)[0]}else while(hi<P.length&&!P[hi].bar&&P[hi-1].y-P[hi].y<13)hi++;
  if(A&&A.l.page===r.l.page&&A.k<r.k&&!P.slice(A.k+1,r.k).some(function(l){return l.bar}))lo=part(P,A.k,r.k)[0];else while(lo>0&&!P[lo-1].bar&&P[lo-1].y-r.l.y<9)lo--;
  var mine=P.slice(lo,hi),near_=mine.filter(function(l){return near(l.y,r.l.y,7.5)}),fund=r.T.f||kind!=='demat';
  var tail=function(o){var s=o.s.trim();return s&&near(o.x,r.x,7)&&r.isin.slice(-s.length)===s};
  mine.forEach(function(l){l.it.forEach(function(o){var s=o.s.trim();if(/[A-Za-z]{2}/.test(s)&&!/^IN[A-Z0-9]*\d/.test(s)&&!/\.(NSE|BSE)$/.test(s)&&!tail(o)&&!(r.T.bond&&/coupon|date/.test(under(r.T,{x:o.x,x2:o.x+o.w}))))words.push(o)})});
  /* a number under the words of a name is the name's */
  mine.forEach(function(l){l.it.forEach(function(o){if(/^\d{1,4}$/.test(o.s.trim())&&!tail(o)&&words.some(function(p){return p.y>o.y&&near(p.x,o.x,2)})){o.word=true;words.push(o)}})});
  if(fund){near_.forEach(function(l){l.it.forEach(function(o){var q=o.s.trim().match(FOL);if(q&&(!at||o.x<at.x)&&!(under(r.T,{x:o.x,x2:o.x+o.w})==='units')){at=o;fo=q[1]+(q[2]||'')}})});
   if(at&&fo.indexOf('/')<0)mine.forEach(function(l){l.it.forEach(function(o){var s=o.s.trim();if(o!==at&&l.y<=at.y+1&&(/^\d*\/\d+$/.test(s)&&o.x>at.x-3&&o.x<at.x+at.w+25||/^\d+$/.test(s)&&near(o.x,at.x,2))){fo+=s;o.tail=true}})})}
  near_.forEach(function(l){l.it.forEach(function(o){var s=o.s.trim(),w=s.split(/\s+/),q=w.map(function(x){return/^(-{1,2}|N\.?A\.?)$/.test(x)?0:R.num(x)}),a=0,b=w.length;if(o===at||o.tail||tail(o)||o.word)return;
    /* numbers run together with words: only two or more in a row are cells, one alone is part of a name */
    if(/[A-Za-z]{2}/.test(s)&&words.indexOf(o)>=0||ISIN.test(s)){while(b>0&&q[b-1]!=null)b--;a=b;b=w.length;if(b-a<2)return}
    for(;a<b;a++)if(q[a]!=null){var before=w.slice(0,a).join(' ').length,x=o.x+(o.w||0)*(before?before+1:0)/s.length;n.push({s:w[a],v:Math.abs(q[a]),x:x,x2:x+(o.w||0)*w[a].length/s.length})}})});
  n.sort(function(a,b){return a.x-b.x});
  var z=sums(n,r.T,r.isin,kind),name=clean(words.sort(function(p,q){return q.y-p.y||p.x-q.x}).map(function(o){return o.s.trim()}).join(' ').replace(/\s+/g,' '),r.T.f==='C');
  if(z.no==='none held')return;if(z.no){r.no=z.no;r.name=name||r.isin;return}
  var folio=F||!!r.T.f||kind==='held'&&z.c>0;out.held.push({isin:r.isin,name:name,u:z.u,p:z.p,v:z.v,c:z.c,folio:folio,ac:folio?'':r.ac,fo:folio?plain(fo):''})});
 /* what is left out, by name. none: the ones the statement itself prints no value for */
 rows.forEach(function(r){if(!r.no||r.isin&&out.held.some(function(h){return h.isin===r.isin}))return;out.bad++;out.unread.push(r.name);if(r.no==='no value')out.none.push(r.name)});
 out.total=out.held.reduce(function(s,h){return s+h.v},0);
 /* NPS counts only by its own rows (NPS TRUST ..., units, price). "Portfolio Value" beside the word NPS is, on the first page, the value of everything */
 var np=0;nps.forEach(function(l,j){var P=pages[l.page],g=[],nx=nps[j+1];if(l.it.some(function(o){return DATE.test(o.s.trim())}))return;
  P.forEach(function(q,i){if(q.y>l.y+15||l.y-q.y>30||nx&&nx.page===l.page&&q.y<=nx.y+(l.y-nx.y>20?8:0)||/portfolio\s+value|total/i.test(q.s))return;q.it.forEach(function(o){o.s.trim().split(/\s+/).forEach(function(w,e){if(/\.\d{2,}$/.test(w)&&R.num(w)!=null)g.push([o.x+e*.01,Math.abs(R.num(w))])})})});
  g.sort(function(a,b){return a[0]-b[0]});if(g.length>1)np+=g[0][1]*g[1][1]});
 if(np>0)out.nps=(all.match(/Portfolio\s+Value[^\d]{0,12}[\d,]+\.\d+/gi)||[]).map(function(s){return R.num(s.match(/[\d,]+\.\d+$/)[0])}).filter(function(v){return near(v,np,Math.max(1,np*.005))})[0]||Math.round(np*100)/100;
 out.said=whole(L,kind,out.to);var gap=out.said-out.total-(out.nps||0);out.agrees=out.said>0&&near(gap,0,Math.max(1,out.said*1e-5));if(out.said&&!out.agrees)out.short=Math.round(gap*100)/100;return out};
function clean(s,code){return s.replace(code?/^[A-Z0-9]{1,10}\s*-\s*(?=[A-Z])/:/^[A-Z0-9]{2,8}-(?=[A-Z])/,'').replace(/\b(CAMS|KFINTECH|KFIN|\d{1,2}-[A-Z][a-z]{2}-\d{4})\b/g,'').replace(/\b(ARN-?\d*|DIRECT|NOT AVAILABLE|MF[A-Z]{4}\d+)\b/g,'').replace(/\b(EQUITY SHARES?|EQ|FV|F\.V\.|R[SE]\.?\s*\d+|FACE VALUE|AFTER|SPLIT|NEW(?=\s*$|\s+(EQ|F\.?V|R[SE]\b)))(?![A-Z0-9]).*$/,'').replace(/[#@*]/g,'').replace(/\s+/g,' ').replace(/[\s-]+$/,'').trim().slice(0,60)}

/* what a PDF is, from its words */
R.pdf=function(L){var s=L.slice(0,400).map(function(l){return l.s}).join('\n');if(!s.trim())return{kind:'none',why:'This PDF is a picture, so there are no words in it to read. Use the file that came by email, not a scan.'};
 var all=L.map(function(l){return l.s}).join('\n');
 if(/Opening\s+Unit\s+Balance/i.test(all))return R.cas(L);
 var h=R.held(L,/(CAMS|KFIN)CASWS/.test(all)?'summary':/NSDL|CDSL|Central\s+Depository|Demat\s+Account/i.test(s)?'demat':/consolidated\s+account\s+summary|closing\s+unit|unit\s+balance/i.test(s)?'summary':'held');
 if(h.held.length||h.nps)return h;if(h.unread.length)return{kind:'none',why:'We found '+h.unread.slice(0,3).join(', ')+(h.unread.length>3?' and '+(h.unread.length-3)+' more':'')+' in this file, but could not read what '+(h.unread.length>1?'they are':'it is')+' worth.'};return{kind:'none',why:/consolidated/i.test(s)?'This statement lists nothing that is held today. Ask for the detailed one, from the beginning.':'We could not find any funds or shares in this file.'}};

/* ---------------------------------------------------------------- tables: a broker's CSV or Excel file */
R.csv=function(t){t=t.replace(/^\ufeff/,'');var head=t.slice(0,3000),sep=[',','\t',';'].sort(function(a,b){return head.split(b).length-head.split(a).length})[0],rows=[],row=[],c='',q=false;
 for(var i=0;i<t.length;i++){var x=t[i];if(q){if(x==='"'){if(t[i+1]==='"'){c+='"';i++}else q=false}else c+=x}else if(x==='"')q=true;else if(x===sep){row.push(c);c=''}else if(x==='\n'){row.push(c.replace(/\r$/,''));rows.push(row);row=[];c=''}else c+=x}
 if(c||row.length){row.push(c);rows.push(row)}return rows};
var AS={isin:/^isin/,name:/^(scheme\s*name|name of (the )?fund|fund\s*name|stock\s*name|scrip\s*name|company(\s*name)?|security(\s*name)?|instrument(\s*name)?|name|symbol|trading\s*symbol|scrip|stock|scrip\/contract)$/,symbol:/^(symbol|trading\s*symbol|instrument|nse\s*symbol|scrip\s*code)$/,date:/^(trade[_\s]*date|date|order[_\s]*date|transaction[_\s]*date|execution date( and time)?|purchase[_\s]*date|buy[_\s]*date)$/,
 side:/^(trade[_\s]*type|type|side|buy\/sell|order|transaction[_\s]*type|order[_\s]*type|action)$/,u:/^(quantity( available)?|qty\.?|units|balance units|net qty\.?|total quantity|holding quantity|available quantity|free qty\.?|closing units|shares|free holding|(holding|holdings) qty\.?)$/,avg:/^(avg\.? rate|average( buy)? price|avg\.?( cost| price| buy price)?|buy average|average( cost)?|buy price|average nav|purchase price|cost price|avg\.? trading price|(average|avg\.?) cost price)$/,
 cost:/^(invested( value| amount)?|buy value|investment( value| amount)?|total cost|cost value|purchase value|amount invested|holding cost|value at cost)$/,p:/^(ltp|closing price|previous closing price|current price|market price|cmp|last (traded )?price|current nav|nav|close price|price|(current )?market (price|rate)|transaction price|trade price|last traded price|rate)$/,v:/^(current value|cur\.? ?val\.?|closing value|market value|present value|value|valuation|value at market price|current market value)$/,
 amt:/^(amount|trade value|value|net amount|total amount|order value|consideration)$/,status:/^(order[_\s]*status|status)$/,folio:/^folio/,all:/^(current qty\.?|total (qty\.?|quantity))$/,seg:/^segment$/,exp:/^(expiry|expiry[_ ]date|instrument type)$/,sp:/^sell price$/,bq:/^buy qty\.?$/,bv:/^buy value$/,sq:/^sell qty\.?$/,sv:/^sell value$/};
var MORE=/^(quantity pledged.*|locked in|safe keep|(mtf|margin|cusa) pledge)$/,FO=/^(fo|f&o|fut|opt|com|cds|cur|european|american)/i;
R.table=function(sheets){var out=null;sheets.forEach(function(rows){for(var i=0;i<Math.min(rows.length,60);i++){var h=(rows[i]||[]).map(function(c){return String(c==null?'':c).replace(/\((inr|₹|rs\.?|in rs\.?)\)/i,'').replace(/[₹*]/g,'').replace(/\s+/g,' ').trim().toLowerCase()}),at={};
   for(var k in AS)h.some(function(c,j){if(AS[k].test(c)){at[k]=j;return true}});
   if(at.all!=null)at.u=at.all;var pair=at.date!=null&&at.bq!=null&&at.sq!=null,more=at.all!=null?[]:h.map(function(c,j){return MORE.test(c)?j:-1}).filter(function(j){return j>=0});if(pair)at.u=at.bq;
   if(at.u==null||at.isin==null&&at.name==null)continue;var trades=at.date!=null&&(at.side!=null||pair),r=[],get=function(w,k){return at[k]==null?null:w[at[k]]};if(!trades&&at.p==null&&at.v==null&&at.avg==null)continue;
   rows.slice(i+1).forEach(function(w){var u=R.num(get(w,'u')),isin=String(get(w,'isin')||'').trim().toUpperCase(),name=String(get(w,'name')||'').trim(),sym=String(get(w,'symbol')||'').trim().toUpperCase();u=(u||0)+more.reduce(function(s,j){return s+(R.num(w[j])||0)},0);if(!u&&!pair||(!name&&!isin)||/^(sub |grand )?total\b/i.test(name))return;if(!R.isin(isin))isin='';
    var o={isin:isin,name:name,sym:sym,folio:at.folio!=null};
    if(trades&&(FO.test(String(get(w,'seg')||'').trim())||FO.test(String(get(w,'exp')||'').trim())))return;
    if(pair){var day=R.date(get(w,'date'));if(day)[['bq','bv',1],['sq','sv',-1]].forEach(function(k){var q=R.num(get(w,k[0])),v=R.num(get(w,k[1]));if(q)r.push({isin:isin,name:name,sym:sym,folio:false,tx:[day,k[2]*Math.abs(v||0),k[2]*Math.abs(q),'']})});return}
    if(trades){var side=String(get(w,'side')||'').toLowerCase(),st=String(get(w,'status')||'').toLowerCase(),d=R.date(get(w,'date')),p=R.num(get(w,'p')),a=R.num(get(w,'amt'));if(!d||st&&!/execut|complet|success|traded|allot|process/.test(st))return;var out_=/sell|sold|redeem|redempt|withdraw|switch[\s-]*out|^s$/.test(side);if(!out_&&!/buy|bought|purchase|sip|invest|lump|switch[\s-]*in|^b$/.test(side))return;
     if(p==null)p=R.num(get(w,out_?'sp':'avg'));u=Math.abs(u);a=a!=null&&a!==0?Math.abs(a):p?u*p:0;o.tx=[d,out_?-a:a,out_?-u:u,/switch/.test(side)?'s':''];r.push(o);return}
    o.u=Math.abs(u);o.avg=R.num(get(w,'avg'))||0;o.c=R.num(get(w,'cost'))||o.avg*o.u;o.v=R.num(get(w,'v'))||0;o.p=R.num(get(w,'p'))||(o.v?o.v/o.u:0);if(!o.v)o.v=o.p*o.u;if(!o.v&&!o.c)return;r.push(o)});
   if(!r.length)continue;var top=rows.slice(0,i).map(function(w){return(w||[]).join(' ')}).join('\n').match(/(?:\bas\s+on|date\s+of\s+download|report\s+date(?:\s+till)?|\bfor)\s*:?\s*(\d[\d\/-]{7,9})/i);out=out||{to:!trades&&top?R.date(top[1]):'',kind:trades?'trades':'holdings',rows:[],sig:h.filter(Boolean).join('|')};if((out.kind==='trades')===trades){if(!trades){var had={};out.rows.forEach(function(q){had[(q.isin||q.name)+'|'+q.u+'|'+q.c]=1});r=r.filter(function(q){return!had[(q.isin||q.name)+'|'+q.u+'|'+q.c]})}out.rows=out.rows.concat(r)}return}});
 return out||{kind:'none',why:'We could not find a table of holdings or trades in this file. It needs a heading row with the name, the quantity and the price.'}};
/* an Excel file is a zip of small XML files. inflate(bytes) -> Promise(bytes) */
R.unzip=function(buf,inflate){var b=new Uint8Array(buf),v=new DataView(b.buffer,b.byteOffset,b.length),e=b.length-22,f={};while(e>=0&&v.getUint32(e,true)!==0x06054b50)e--;if(e<0)return Promise.reject(Error('zip'));
 var n=v.getUint16(e+10,true),p=v.getUint32(e+16,true),T=new TextDecoder(),big=0;for(var i=0;i<n;i++){if(v.getUint32(p,true)!==0x02014b50)break;var l=v.getUint16(p+28,true);big+=v.getUint32(p+24,true);f[T.decode(b.subarray(p+46,p+46+l))]=[v.getUint16(p+10,true),v.getUint32(p+20,true),v.getUint32(p+42,true)];p+=46+l+v.getUint16(p+30,true)+v.getUint16(p+32,true)}
 if(big>12e7)return Promise.reject(Error('too big'));
 return Promise.resolve({names:Object.keys(f),text:function(k){var x=f[k];if(!x)return Promise.resolve('');var s=x[2]+30+v.getUint16(x[2]+26,true)+v.getUint16(x[2]+28,true),d=b.subarray(s,s+x[1]);return(x[0]?inflate(d):Promise.resolve(d)).then(function(r){return T.decode(r)})}})};
var un=function(s){return s.replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&apos;/g,"'").replace(/&#(x?)([0-9a-f]+);/gi,function(_,h,c){return String.fromCodePoint(parseInt(c,h?16:10))}).replace(/&amp;/g,'&')};
R.xlsx=function(buf,inflate){return R.unzip(buf,inflate).then(function(z){return z.text('xl/sharedStrings.xml').then(function(s){var str=(s.match(/<si\b[\s\S]*?<\/si>|<si\/>/g)||[]).map(function(x){return un((x.replace(/<rPh[\s\S]*?<\/rPh>/g,'').match(/<t\b[^>]*>[\s\S]*?<\/t>/g)||[]).map(function(t){return t.replace(/<[^>]+>/g,'')}).join(''))});
  return Promise.all(z.names.filter(function(k){return/^xl\/worksheets\/[^\/]+\.xml$/.test(k)}).sort().map(function(k){return z.text(k)})).then(function(sh){return sh.map(function(x){return(x.match(/<row\b[\s\S]*?<\/row>/g)||[]).map(function(r){var row=[],j=0;(r.match(/<c\b(?:[^>]*\/>|[\s\S]*?<\/c>)/g)||[]).forEach(function(c){var ref=c.match(/\br="([A-Z]+)/),t=(c.match(/\bt="(\w+)"/)||[])[1],v=c.match(/<v\b[^>]*>([\s\S]*?)<\/v>/),i=c.match(/<is>[\s\S]*<\/is>/);
    if(ref)j=ref[1].split('').reduce(function(a,q){return a*26+q.charCodeAt(0)-64},0)-1;row[j++]=i?un(i[0].replace(/<[^>]+>/g,'')):v?(t==='s'?str[+v[1]]:un(v[1])):''});return row})})})})})};

/* ---------------------------------------------------------------- one list out of many files.
   Each thing keeps what every source said about it: tx (its entries, by source) and held (units, price, day, cost, by source).
   cas: a fund statement. f: folios listed by a depository or a summary. d: a demat account. b...: a broker's file. */
R.facts=function(r){if(r.kind!=='cas')return[{who:r.name||'',list:list(r)}];var by={},k=[];r.funds.forEach(function(f){var w=f.who||r.name||'';if(!by[w]){by[w]=[];k.push(w)}by[w].push(f)});
 return k.map(function(w){return{who:w,list:list({kind:'cas',from:r.from,to:r.to,funds:by[w]})}})};
/* which broker wrote it, from the column heads only it uses. A newer file from one broker takes the place of its older one; files of two brokers add up */
var FROM=[['zerodha',/quantity available|cur\. val(\||$)|trade[ _]id\|order[ _]id\|order[ _]execution/],['upstox',/freeze qty|trade num\|trade time/],['groww',/average buy price\|buy value|exchange order id\|execution|^scheme name\|(amc\|category|transaction type)/],['angel',/unsettled quantity|ipft charges/],['icici',/% change over prev|stt paid\/not paid/],['dhan',/mtf pledge|oth\. charges/]];
R.broker=function(sig){var b=FROM.filter(function(q){return q[1].test(sig||'')})[0];return b?b[0]:''};
function list(r){var F=[],hash=function(s){for(var i=0,h=7;i<s.length;i++)h=(h*31+s.charCodeAt(i))|0;return'b'+(h>>>0).toString(36)};
 var g={},of=function(k,o){return g[k]||(F.push(g[k]={isin:o.isin||'',name:o.name,sym:o.sym||'',tx:{},held:{}}),g[k])};
 if(r.kind==='cas')r.funds.forEach(function(f){var o=of(f.isin||f.name,f);var old=o.held.cas;(o.tx.cas=o.tx.cas||[]).push.apply(o.tx.cas,(f.open>0?[[r.from||f.tx[0]&&f.tx[0][0]||r.to,0,f.open,'o']]:[]).concat(f.tx));o.held.cas=[(old?old[0]:0)+f.close,f.nav,f.navd||r.to,(old?old[3]:0)+(f.cost||0)]});
 else if(r.held)r.held.forEach(function(h){var o=of(h.isin,h),k=h.folio?'f':'d',old=o.held[k];o.held[k]=[(old?old[0]:0)+h.u,h.p,r.to,(old?old[3]:0)+(h.c||0)]});
 else if(r.rows){var s=R.broker(r.sig);s=s?'b.'+s:hash(r.sig);r.rows.forEach(function(w){var o=of(w.isin||w.sym||w.name,w);if(w.tx)(o.tx[s]=o.tx[s]||[]).push(w.tx);else{var old=o.held[s];o.held[s]=[(old?old[0]:0)+w.u,w.p||w.avg,r.to||'',(old?old[3]:0)+(w.c||0)]}})}
 F.forEach(function(o){for(var k in o.tx)o.tx[k].sort(function(a,b){return a[0]<b[0]?-1:a[0]>b[0]?1:0})});return F};
/* the same entry in two files of one source (statements that overlap) is one entry; two equal entries in one file are two */
R.join=function(a,b){if(!a)return b.slice();if(!b)return a.slice();var from=function(x){return x.length&&x[0][3]==='o'?x[0][0]:''},oa=from(a),ob=from(b);
 /* the statement that goes back further is the one that knows how it began */
 if(ob&&(!oa||oa<=ob))b=b.slice(1);else if(oa)a=a.slice(1);
 var key=function(t){return t[0]+'|'+t[1].toFixed(2)+'|'+t[2].toFixed(3)+'|'+t[3]},n={},out=a.slice();a.forEach(function(t){var k=key(t);n[k]=(n[k]||0)+1});b.forEach(function(t){var k=key(t);if(n[k]>0)n[k]--;else out.push(t)});
 return out.sort(function(p,q){return p[0]<q[0]?-1:p[0]>q[0]?1:(q[3]==='o')-(p[3]==='o')})};
R.blend=function(x,y){var o={isin:x.isin||y.isin,name:x.name||y.name,sym:x.sym||y.sym,tx:{},held:{}};[x,y].forEach(function(q){for(var k in q.tx)o.tx[k]=R.join(o.tx[k],q.tx[k]);for(k in q.held)if(!o.held[k]||(q.held[k][2]||'')>=(o.held[k][2]||''))o.held[k]=q.held[k]});return o};
/* what is really there: {u units, p price, day, cost, tx}. loose: units nobody gave a date for */
R.settle=function(o){var K=Object.keys(o.held).concat(Object.keys(o.tx)),B={};
 if(!K.some(function(k){return k[0]!=='b'}))K.forEach(function(k){B[k[1]==='.'?k:'x']=1});B=Object.keys(B);
 if(B.length>1)return B.map(function(b){var q={isin:o.isin,tx:{},held:{}};['tx','held'].forEach(function(w){for(var k in o[w])if((k[1]==='.'?k:'x')===b)q[w][k]=o[w][k]});return R.settle(q)}).reduce(function(a,c){var t=c.seen!==a.seen?c.seen:c.day>a.day;return{seen:a.seen||c.seen,u:a.u+c.u,p:t?c.p||a.p:a.p||c.p,day:t?c.day||a.day:a.day||c.day,cost:a.cost+c.cost,loose:a.loose+c.loose,net:a.net+c.net,tx:a.tx.concat(c.tx).sort(function(p,q){return p[0]<q[0]?-1:p[0]>q[0]?1:0})}});
 var H=o.held,b=Object.keys(H).filter(function(k){return k[0]==='b'}),same=function(p,q){return Math.abs(p-q)<=Math.max(.01,.005*Math.max(p,q))},u=0,p=0,day='',cost=0,src=[],use=function(k){var h=H[k];u+=h[0];cost+=h[3]||0;src.push(k);if((h[2]||'')>=day){p=h[1]||p;day=h[2]||day}};
 var base=H.cas?'cas':H.f?'f':'';if(H.cas&&H.f&&Date.parse(H.f[2])-Date.parse(H.cas[2])>40*864e5)base='f';if(base)use(base);if(H.d&&!(base&&same(H.d[0],H[base][0])))use('d');if(!src.length)b.forEach(use);var late=base==='f'&&H.cas;
 if(!cost)b.forEach(function(k){cost=Math.max(cost,H[k][3]||0)});
 var T=o.tx,tk=T.cas?['cas']:Object.keys(T),tx=[];tk.forEach(function(k){tx=tx.concat(T[k])});tx.sort(function(a,c){return a[0]<c[0]?-1:a[0]>c[0]?1:0});
 var net=tx.reduce(function(s,t){return s+t[2]},0);if(!src.length){u=Math.max(0,net);var l=tx.filter(function(t){return t[2]&&t[1]}).slice(-1)[0];if(l){p=Math.abs(l[1]/l[2]);day=l[0]}}
 /* more shares than were purchased, by a clean multiple: a split or a bonus. The entries are put in today's shares */
 var loose=0,r=net>0?u/net:0;if(tx.length&&!same(u,net)){if(/^IN[E9]/.test(o.isin||'INE')&&[2,3,4,5,10,1.5,1.25,1.2,20].some(function(k){return Math.abs(r/k-1)<.004})){tx=tx.map(function(t){return[t[0],t[1],t[2]*r,t[3]]});net=u}else if(u>net){if(late)tx=tx.concat([[day,0,u-net,'g']]);else loose=u-Math.max(0,net)}}
 else if(!tx.length)loose=u;
 return{seen:!!src.length,u:u,p:p,day:day,cost:cost,tx:tx,loose:loose,net:net}};
/* the same, in today's shares and at NSE's latest close (P: data/t/shares.json, engine/share_prices.py). Splits and bonuses since each entry are counted in.
   Where only a newer statement can say what is held (a demerger, a merger, an ISIN that changed without a reason we know), the file's own price stays */
R.today=function(o,P){var raw=R.settle(o);if(!P||!o.isin)return raw;var i=P.was[o.isin]||o.isin,c=P.px[i],A=P.acts[i]||[],pd=Array.isArray(c)?c[1]:P.day,p=Array.isArray(c)?c[0]:c;if(!(p>0))return raw;
 var by=function(day){return day?A.reduce(function(f,a){return a[0]>day?f*a[1]:f},1):1},put=function(tx){var q={isin:o.isin,name:o.name,tx:{},held:{}},k;for(k in o.held)(function(h,f){q.held[k]=[h[0]*f,h[1]/f,h[2],h[3]]})(o.held[k],by(o.held[k][2]));for(k in o.tx)q.tx[k]=tx?o.tx[k].map(function(t){var f=by(t[0]);return[t[0],t[1],t[2]*f,t[3]]}):o.tx[k];return R.settle(q)};
 var first=Object.keys(o.tx).map(function(k){return o.tx[k].length?o.tx[k][0][0]:'9'}).sort()[0]||'9',day=raw.seen?raw.day:first,s=raw,off=function(q){return Math.abs(q.net-q.u)>Math.max(.01,.005*q.u)};
 if(day&&(o.isin!==i&&!A.some(function(q){return q[0]>day})||raw.seen&&(P.stop[i]||[]).some(function(d){return d>day})||!raw.seen&&day<P.from))return raw;
 if(A.length){s=put(true);if(raw.seen&&s.tx.length&&off(s)){var z=put(false);if(!off(z))s=z}if(Math.abs(s.u-raw.u)>.01){s.split=s.u/raw.u;s.u=Math.floor(s.u+.01)}}
 var kind=R.kind(o.isin,o.name);if((kind==='bond'||kind==='gold')&&s.p>0&&Math.abs(Math.log(p/s.p))>.7)return raw;
 if(!s.day||pd>s.day)s.q={p:p,day:pd};return s};
/* the shape of a statement with everything personal blanked out: only the words every statement prints are kept, each other letter is x and each digit 9.
   What the reader made of it goes on top, as counts. This is how a layout we have never seen reaches us */
var SAID=/^(consolidated|account|statement|summary|email|mail|id|mobile|phone|folio|no|pan|kyc|ok|date|transaction|amount|units?|price|balance|opening|closing|nav|on|inr|rs|total|cost|value|market|valuation|registrar|cams|kfintech|kfin|karvy|advisor|arn|direct|regular|plan|growth|option|idcw|dividend|payout|reinvest(ment|ed)?|isin|inf|ine|purchase|purchases|redemption|sip|systematic|investment|instalment|installment|switch|in|out|to|from|stp|swp|stamp|duty|stt|paid|reversed|reversal|rejection|rejected|nominee|formerly|erstwhile|mutual|fund|funds|scheme|name|code|demat|non|nsdl|cdsl|holdings?|equity|equities|shares?|bonds?|face|quantity|qty|average|avg|avl|current|free|pledged|safekeep|symbol|instrument|trade|type|buy|sell|as|of|the|and|per|sub|page|portfolio|profit|loss|segregated|bonus|merger|transfer|gift|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)$/i;
R.blank=function(s){return s.replace(/[A-Za-z]+/g,function(w){return SAID.test(w)?w:w.replace(/[A-Z]/g,'X').replace(/[a-z]/g,'x')}).replace(/[^\x00-\x7f\u20b9]/g,'?').replace(/\d/g,'9')};
R.report=function(L,r){var top=['kind '+(r&&r.kind)+(r&&r.why?', refused':''),'lines '+L.length];if(r&&r.kind==='cas')top.push('entries '+r.rows+', bad '+r.bad,'dates '+(r.from?'yes':'no')+' '+(r.to?'yes':'no'),r.funds.map(function(f,i){return'fund '+(i+1)+': isin '+(f.isin?'yes':'no')+', entries '+f.tx.length+', opening '+(f.open>0?'yes':'no')+', adds up '+(f.whole?'yes':'no')+', nav '+(f.nav?'yes':'no')+', cost '+(f.cost?'yes':'no')+', value '+(f.value?(Math.abs(f.close*f.nav-f.value)<Math.max(5,f.value*.002)?'agrees':'differs'):'no')}).join('\n'));else if(r&&r.held)top.push('held '+r.held.length+', bad '+r.bad+', total '+(r.agrees?'agrees':'not checked'));else if(r&&r.rows)top.push('rows '+r.rows.length);
 return'AETERNA LAYOUT REPORT\n'+top.join('\n')+'\n\n'+L.slice(0,4000).map(function(l){return l.it?l.page+' '+Math.round(l.y)+' | '+l.it.map(function(o){return Math.round(o.x)+':'+R.blank(o.s)}).join(' | '):R.blank(String(l))}).join('\n')};
root.TrackerFiles=R;if(typeof module!=='undefined')module.exports=R;
})(typeof window!=='undefined'?window:globalThis);
