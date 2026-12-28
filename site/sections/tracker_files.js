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
R.cas=function(L){var out={kind:'cas',name:'',from:'',to:'',funds:[],bad:0,rows:0},cur=null,head=null,holder='',names={},wait=0,m;
 var close=function(){head=[]};
 L.forEach(function(l,i){var s=l.s;
  if(!out.from&&(m=s.match(new RegExp(DAY+'\\s+To\\s+'+DAY,'i')))){out.from=R.date(m[1]);out.to=R.date(m[2])}
  if(!out.name&&/e-?mail\s*id/i.test(s)){var at=l.it.filter(function(o){return/e-?mail/i.test(o.s)})[0];for(var j=i+1;at&&j<Math.min(L.length,i+5);j++){var c=L[j].it.filter(function(o){return near(o.x,at.x,8)&&/^[A-Za-z][A-Za-z .']{3,50}$/.test(o.s.trim())})[0];if(c){out.name=c.s.trim();break}}}
  if((m=s.match(/Folio\s+No\s*[:.]\s*(\d[\d\/ ]*)/i))&&!/^\d{1,2}[-\s]*[A-Za-z]{3}/.test(s)){head=[];holder='';wait=2;cur=null;return}
  if(wait){wait--;if(!holder&&/^[A-Z][A-Za-z .'&-]{4,60}$/.test(s)&&/ /.test(s)&&!/\b(Date|Transaction|Amount|Units|Registrar|Nominee|Fund)\b/.test(s))holder=s}
  if(m=s.match(/Opening\s+Unit\s+Balance\s*:?\s*([\d,.]+)/i)){if(head){cur=scheme(head);head=null;if(cur){cur.open=R.num(m[1])||0;cur.bal=cur.open;cur.who=holder;if(holder)names[holder]=(names[holder]||0)+1;out.funds.push(cur)}else out.bad++}return}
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
 if(!out.name)out.name=Object.keys(names).sort(function(a,b){return names[b]-names[a]})[0]||'';return out};
var CODE=/^\s*(?=[A-Z0-9 ]{0,40}[A-Z])[A-Z0-9]+(?: [A-Z0-9]+)*-/i,MARK=/Registrar\s*:|Advisor\s*:|ISIN\s*:|\bARN-?\d+\b|\bINA\d+\b|\b(?:CAMS|KFINTECH|KFIN|KARVY)\b/i;
function scheme(h){var k=-1;for(var i=0;i<h.length;i++)if(CODE.test(h[i])&&!/^\s*ARN/i.test(h[i])){k=i;break}
 if(k<0)return null;var part=[h[k]];for(i=k+1;i<h.length&&i<k+5;i++)if(MARK.test(h[i])||/(ISIN|Registrar|Advisor)\s*:\s*[A-Z0-9]{0,11}\s*$/i.test(h[i-1])||(/\(\s*Advisor\s*:[^)]*$/i.test(h[i-1])))part.push(h[i]);
 var all=part.join(' ');if(!/Registrar|ISIN/i.test(all))return null;
 var isin='',c=all.toUpperCase().match(/INF[0-9A-Z]{9}/g)||[];c.forEach(function(x){if(!isin&&R.isin(x))isin=x});
 if(!isin){var a=all.toUpperCase().match(/ISIN\s*:\s*(INF[0-9A-Z]{0,8})\b/);if(a)(all.toUpperCase().match(/\b[0-9A-Z]{1,9}\b/g)||[]).forEach(function(x){if(!isin&&R.isin(a[1]+x))isin=a[1]+x})}
 var n=all.replace(CODE,'').replace(/[-\s]*\(\s*Advisor\s*:[^)]*\)/i,'').replace(/[-\s]*ISIN\s*:\s*INF[A-Z0-9]*/i,'').replace(/\s*(\(\s*Advisor\s*:|Registrar\s*:?|Nominee\s+\d|\bARN-?\d+\b|\bINA\d+\b|\b(?:CAMS|KFINTECH|KFIN|KARVY)\b).*$/i,'').replace(/\((formerly|erstwhile|(non-?)?demat).*?(\)|$)/ig,'').replace(/\s+/g,' ').replace(/[^A-Za-z0-9)]+$/,'').trim();
 return{isin:isin,name:n,open:0,close:null,nav:0,navd:'',value:0,cost:0,tx:[]}}

/* ---------------------------------------------------------------- NSDL and CDSL, and any statement that lists ISINs beside units, a price and a value */
R.held=function(L,kind){var out={kind:kind||'held',name:'',to:'',held:[],bad:0,total:0,unread:[]},all=L.map(function(l){return l.s}).join('\n'),m;
 if(m=all.match(/(?:to|as\s+on)\s*:?\s*(\d{1,2}[-\/][A-Za-z0-9]{2,3}[-\/]\d{4})/i))out.to=R.date(m[1]);
 if(m=all.match(/([A-Z][A-Za-z .']{3,50}?)\s*\(\s*PAN\s*:/))out.name=m[1].trim();
 var folio=kind==='summary',stop=false,rows=[],pages={};
 L.forEach(function(l,i){var s=l.s;(pages[l.page]=pages[l.page]||[]).push(l);
  var it=l.it.map(function(o){return o.s.replace(/[\u00ad\u0002\ufffe]/g,'-').trim()}),found=[];
  if(/statement\s+of\s+transactions?|transactions?\s+(details|statement|for\s+the\s+period)/i.test(s))stop=true;
  if(/demat\s+account|holding\s+statement|holdings?\s+as\s+(on|of)/i.test(s))stop=false;
  if(kind!=='summary'){if(/mutual\s+fund\s+(folios|units\s+held)/i.test(s)||/folio\s+no/i.test(s)){folio=true;stop=false}else if(/(DP\s*(ID|Name)|BO\s*ID)\s*:/i.test(s))folio=false}
  l.it.forEach(function(o,j){(it[j].toUpperCase().match(/\bIN[A-Z0-9]{9}\d\b/g)||[]).forEach(function(x){if(R.isin(x))found.push([x,o])});
   /* an ISIN too long for its cell goes on underneath */
   var h=it[j].match(/^(IN[A-Z0-9]{3,10})-?$/);if(h&&h[1].length<12)for(var k=i+1;k<Math.min(L.length,i+4)&&L[k].page===l.page&&l.y-L[k].y<16;k++)L[k].it.forEach(function(p){var y=h[1]+p.s.trim().split(/\s/)[0];if(near(p.x,o.x,7)&&y.length===12&&R.isin(y)&&!found.length)found.push([y,o])})});
  if(!stop)found.forEach(function(f){rows.push({isin:f[0],y:l.y,page:l.page,folio:folio,x:f[1].x})})});
 rows.forEach(function(r){var mine=rows.filter(function(q){return q.page===r.page}),nums=[],words=[];
  pages[r.page].forEach(function(l){if(Math.abs(l.y-r.y)>24)return;var best=mine.reduce(function(b,q){return Math.abs(q.y-l.y)<Math.abs(b.y-l.y)-.01?q:b},mine[0]);if(best!==r&&best.y!==r.y)return;
   l.it.forEach(function(o){o.s.trim().split(/\s+/).forEach(function(w,k){var n=R.num(w);if(n!=null&&near(l.y,r.y,7.5))nums.push([o.x+k*.01,n,l.y])});if(/[A-Za-z]{2}/.test(o.s)&&!/^IN[A-Z0-9]*\d/.test(o.s.trim())&&!/\btotal\b/i.test(l.s)&&!(near(o.x,r.x,7)&&r.isin.slice(-o.s.trim().length)===o.s.trim())&&l.y<=r.y+7.5)words.push(o)})});
  nums.sort(function(a,b){return a[0]-b[0]});var v=nums.map(function(x){return Math.abs(x[1])}),t=[];
  for(var a=0;a<v.length;a++)for(var b=a+1;b<v.length;b++)for(var c=b+1;c<v.length;c++)if(v[a]>0&&v[b]>0&&v[c]>0&&near(v[a]*v[b],v[c],Math.max(.03,v[c]*2e-5,v[a]*6e-5)))t.push([a,b,c]);
  if(!t.length){if(v.some(function(x){return x>0})){out.bad++;out.unread.push(clean(words.sort(function(p,q){return q.y-p.y||p.x-q.x}).map(function(o){return o.s.trim()}).join(' '))||r.isin)}return}
  t.sort(function(p,q){return q[2]-p[2]||q[1]-p[1]});var z=t[0],u=v[z[0]],val=v[z[2]],cost=0;
  t.forEach(function(q){if(q[2]<z[1]&&near(v[q[0]],u,1e-6))cost=v[q[2]]});
  if(!cost)for(c=0;c<v.length;c++)if(c!==z[2]&&c!==z[0]&&c!==z[1])for(a=0;a<v.length;a++)if(a!==c&&a>z[2]&&v[a]>1&&v[c]>1&&near(Math.abs(val-v[c]),v[a],.02))cost=v[c];
  if(!cost&&kind==='summary'&&z[0]>0)cost=v[z[0]-1];
  var name=words.sort(function(p,q){return q.y-p.y||p.x-q.x}).map(function(o){return o.s.trim()}).join(' ').replace(/\s+/g,' ');
  out.held.push({isin:r.isin,name:clean(name),u:u,p:v[z[1]],v:val,c:cost,folio:r.folio||cost>0})});
 out.total=out.held.reduce(function(s,h){return s+h.v},0);
 /* the statement prints its own total: ours should be somewhere on its pages */
 out.agrees=(all.match(/\d[\d,]*\.\d\d\b/g)||[]).some(function(x){return near(R.num(x),out.total,Math.max(1,out.total*1e-5))});
 /* NPS counts only by its own rows (NPS TRUST ..., units, price). "Portfolio Value" beside the word NPS is, on the first page, the value of everything */
 var nps=0;Object.keys(pages).forEach(function(k){var P=pages[k],at=[],off=false;P.forEach(function(l,i){if(/statement\s+of\s+transactions?/i.test(l.s))off=true;if(/holding\s+statement/i.test(l.s))off=false;if(!off&&/\bNPS\s+TRUST\b/i.test(l.s))at.push(i)});
  at.forEach(function(i,j){var g=[];for(var q=Math.max(0,i-1);q<P.length&&q<(j+1<at.length?at[j+1]-1:i+5);q++)if(Math.abs(P[q].y-P[i].y)<30&&!/portfolio\s+value|total/i.test(P[q].s))P[q].it.forEach(function(o){o.s.trim().split(/\s+/).forEach(function(w,e){if(/\.\d{2,}$/.test(w)&&R.num(w)!=null)g.push([o.x+e*.01,Math.abs(R.num(w))])})});
   g.sort(function(a,b){return a[0]-b[0]});if(g.length>1)nps+=g[0][1]*g[1][1]})});
 if(nps>0){out.nps=(all.match(/Portfolio\s+Value[^\d]{0,12}[\d,]+\.\d+/gi)||[]).map(function(s){return R.num(s.match(/[\d,]+\.\d+$/)[0])}).filter(function(v){return near(v,nps,Math.max(1,nps*.005))})[0]||Math.round(nps*100)/100}return out};
function clean(s){return s.replace(/^[A-Z0-9]{2,8}-(?=[A-Z])/,'').replace(/\b(CAMS|KFINTECH|KFIN|\d{1,2}-[A-Z][a-z]{2}-\d{4})\b/g,'').replace(/\b(ARN-?\d*|DIRECT|NOT AVAILABLE|MF[A-Z]{4}\d+)\b/g,'').replace(/\b(EQUITY SHARES?|EQ|NEW|FV|F\.V\.|RS\.?|RE\.?|FACE VALUE|AFTER|SPLIT|OF)\b.*$/,'').replace(/[#@*]/g,'').replace(/\s+/g,' ').trim().slice(0,60)}

/* what a PDF is, from its words */
R.pdf=function(L){var s=L.slice(0,400).map(function(l){return l.s}).join('\n');if(!s.trim())return{kind:'none',why:'This PDF is a picture, so there are no words in it to read. Use the file that came by email, not a scan.'};
 var all=L.map(function(l){return l.s}).join('\n');
 if(/Opening\s+Unit\s+Balance/i.test(all))return R.cas(L);
 var h=R.held(L,/NSDL|CDSL|Central\s+Depository|Demat\s+Account/i.test(s)?'demat':/consolidated\s+account\s+summary|closing\s+unit|unit\s+balance/i.test(s)?'summary':'held');
 if(h.held.length||h.nps)return h;return{kind:'none',why:/consolidated/i.test(s)?'This statement lists nothing that is held today. Ask for the detailed one, from the beginning.':'We could not find any funds or shares in this file.'}};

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
