/* Charts a visitor can read with a finger or a mouse. (1) Every line drawing made by kit.py: point at it for that month's figures.
   (2) The fund's own chart (.fx): daily prices, a choice of period, drag to measure between two days, set beside another fund.
   Without a script the drawing underneath stays as it is. Data: /data/fund/<code>.json, written by site/sections/funds.py. */
(function(){
var d=document,NS='http://www.w3.org/2000/svg',all=function(s,r){return [].slice.call((r||d).querySelectorAll(s))},DAY=864e5,esc=function(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
function el(n,a,t){var e=d.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(t!=null)e.textContent=t;return e}

/* ---- (1) drawings from the kit */
all('.kt-pt').forEach(function(q){
 var box=q.parentNode,P=JSON.parse(q.dataset.p),n=P.at.length-1,tip=d.createElement('div'),cur=-1;tip.className='kt-tip';tip.hidden=true;box.appendChild(tip);box.classList.add('live');box.tabIndex=0;
 function svg(){return all('svg',box).filter(function(s){return s.clientWidth||s.getBoundingClientRect().width})[0]}
 function show(i){var s=svg(),g=s&&s.querySelector('.kt-h');if(!g)return;i=Math.max(0,Math.min(n,i));cur=i;var a=g.dataset.g.split(' ').map(Number),X=a[0]+(a[1]-a[0])*i/n;g.textContent='';
  g.appendChild(el('line',{x1:X,x2:X,y1:a[2],y2:a[3],stroke:'#10221C','stroke-width':1}));
  P.s.forEach(function(r){var v=r.v[i];if(v==null)return;var f=a[6]?Math.log(v/a[4])/Math.log(a[5]/a[4]):(v-a[4])/((a[5]-a[4])||1);g.appendChild(el('circle',{cx:X,cy:a[3]-(a[3]-a[2])*f,r:6,fill:r.c,stroke:'#EEF2EE','stroke-width':2}))});
  tip.innerHTML='<b>'+esc(P.at[i])+'</b>'+P.s.map(function(r){return r.t[i]==null?'':'<span><i style="background:'+r.c+'"></i>'+esc(r.n)+' <b>'+esc(r.t[i])+'</b></span>'}).join('');tip.hidden=false;
  var b=box.getBoundingClientRect(),m=s.getScreenCTM(),x=X*m.a+m.e-b.left,w=tip.offsetWidth;tip.style.left=Math.max(0,Math.min(b.width-w,x+(x>b.width/2?-w-14:14)))+'px'}
 function hide(){tip.hidden=true;cur=-1;all('.kt-h',box).forEach(function(g){g.textContent=''})}
 function at(e){var s=svg(),g=s.querySelector('.kt-h').dataset.g.split(' '),m=s.getScreenCTM();show(Math.round((((e.clientX-m.e)/m.a)-g[0])/(g[1]-g[0])*n))}
 box.addEventListener('pointermove',at);box.addEventListener('pointerdown',at);box.addEventListener('pointerleave',hide);box.addEventListener('blur',hide);
 box.addEventListener('keydown',function(e){if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();show(cur<0?n:cur+(e.key==='ArrowRight'?1:-1))}})});

/* ---- (2) the fund's chart */
var rupee=function(v,k){return'₹'+v.toLocaleString('en-IN',{minimumFractionDigits:k,maximumFractionDigits:k})};
var got={},get=function(u){return got[u]||(got[u]=fetch(u).then(function(r){if(!r.ok)throw 0;return r.json()}))};
var fmtDay=function(t){return new Date(t).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})},fmtMon=function(t){return new Date(t).toLocaleDateString('en-IN',{month:'short',year:'numeric',timeZone:'UTC'})};
var pct=function(x){return(x<0?'−':'+')+Math.abs(x*100).toFixed(1)+'%'},money=function(v,k){return v>=1e7?'₹'+(v/1e7).toFixed(2)+' crore':'₹'+(v/1e5).toFixed(k==null?2:k)+' lakh'};
/* one line of [day, value]: month-ends first, then every day we have */
function line(j){var out=[],M=j.m,D=j.d,t0=Infinity;if(D){var t=Date.parse(D.s+'T00:00:00Z');t0=t;D.d.forEach(function(g,i){t+=g*DAY;out.push([t,D.v[i]])})}
 var pre=[];if(M){var y=+M.s.slice(0,4),m=+M.s.slice(5);M.v.forEach(function(v,i){var t=i===M.v.length-1&&M.e?Date.parse(M.e+'T00:00:00Z'):Date.UTC(y,m+i,0);if(v!=null&&t<t0)pre.push([t,v])})}
 return pre.concat(out)}
function before(A,t){var lo=0,hi=A.length-1,r=-1;while(lo<=hi){var k=(lo+hi)>>1;if(A[k][0]<=t){r=k;lo=k+1}else hi=k-1}return r}
var PER=[['1M','1 month',1],['6M','6 months',6],['1Y','1 year',12],['3Y','3 years',36],['5Y','5 years',60],['10Y','10 years',120],['All','All',0]];
function begin(box){
 var c=box.dataset,G0=[],A,Y,O=null,oname='',per,nav=false,sel=null,pick=null,still=box.querySelector('.fx-still');
 Promise.all([get('/data/fund/'+c.code+'.json'),c.index?get('/data/fund/index-'+c.index+'.json').catch(function(){return null}):null]).then(function(r){
  A=line(r[0]);Y=r[0].y?line({m:r[0].y,d:r[1]&&r[1].d}):null;if(A.length<8)return;
  var last=A[A.length-1][0],span=(last-A[0][0])/DAY,P=PER.filter(function(p){return !p[2]||span>=p[2]*30.4-6});per=(P.filter(function(p){return p[0]===(c.per||'5Y')})[0]||P.filter(function(p){return p[0]==='3Y'})[0]||P[P.length-1])[0];
  var ui=d.createElement('div');ui.className='fx-ui';
  ui.innerHTML='<div class="fx-top"><div class="kt-seg fx-per" role="group" aria-label="Period">'+P.map(function(p){return'<button type="button" data-p="'+p[0]+'"><span class="w">'+p[1]+'</span><span class="n">'+p[0]+'</span></button>'}).join('')+'</div>'+
   '<div class="kt-seg fx-view" role="group" aria-label="Show"><button type="button" data-v="0">₹10 lakh put in</button><button type="button" data-v="1">Price (NAV)</button></div></div>'+
   '<div class="fx-read" aria-live="polite"></div><div class="fx-plot" tabindex="0" role="application" aria-label="Price chart. Left and right arrows move from day to day."></div>'+
   '<div class="fx-foot"><p class="fx-tip"></p>'+(c.group?'<label class="fx-with">Set beside <select><option value="">another fund of its kind</option></select></label>':'')+'</div>';
  still.replaceWith(ui);var plot=ui.querySelector('.fx-plot'),read=ui.querySelector('.fx-read'),hint=ui.querySelector('.fx-tip'),s2=ui.querySelector('select');
  if(s2)get('/data/fund/group-'+c.group+'.json').then(function(L){G0=L;L.forEach(function(x){if(String(x[0])!==c.code)s2.add(new Option(x[1],x[0]))})}).catch(function(){s2.parentNode.remove()});
  function range(){var p=PER.filter(function(x){return x[0]===per})[0],from=A[0][0],e=new Date(last);
   if(p[2]){from=Date.UTC(e.getUTCFullYear(),e.getUTCMonth()-p[2],1);from=Math.min(from+(e.getUTCDate()-1)*DAY,Date.UTC(e.getUTCFullYear(),e.getUTCMonth()-p[2]+1,0))}
   if(O&&O[0][0]>from)from=O[0][0];if(!p[2]&&Y&&Y[0][0]>from)from=Y[0][0];
   return Math.max(from,A[0][0])}
  function cut(L,from,sp){var i=before(L,from),S=L.slice(Math.max(0,i),before(L,last)+1);   /* nothing later than the fund's own last price */
   if(sp>1200)S=S.filter(function(q,k){return k===0||k===S.length-1||new Date(q[0]).getUTCMonth()!==new Date(S[k+1][0]).getUTCMonth()});
   else if(sp>400)S=S.filter(function(q,k){return k===0||k===S.length-1||Math.floor((q[0]/DAY+4)/7)!==Math.floor((S[k+1][0]/DAY+4)/7)});return S}
  function draw(){
   var W=Math.max(280,plot.clientWidth),ph=W<620,H=ph?300:400,from=range(),sp=(last-from)/DAY,z=ph?14:14.5,L=[{n:'This fund',c:'#0B4A3C',w:3,S:cut(A,from,sp)}];
   if(Y&&!nav){var yi=before(Y,from),yc=cut(Y,from,sp);if(yi>=0&&yc.length>2)L.push({n:c.bench,c:'#7C8E85',w:2,S:yc})}
   if(O&&!nav)L.push({n:oname,c:'#B9770B',w:2.5,S:cut(O,from,sp)});
   L.forEach(function(l){l.b=l.S[0][1];l.f=function(v){return nav?v:1e6*v/l.b}});
   var V=[].concat.apply([],L.map(function(l){return l.S.map(function(q){return l.f(q[1])})})),lo=Math.min.apply(0,V),hi=Math.max.apply(0,V),pad=(hi-lo)*.06||hi*.01;lo-=pad;hi+=pad;
   var raw=(hi-lo)/(ph?3:4),mag=Math.pow(10,Math.floor(Math.log10(raw))),st=[1,2,2.5,5,10].map(function(k){return k*mag}).filter(function(v){return v>=raw})[0],
    u=nav?1:1e5,dec=Math.max(0,Math.min(3,Math.ceil(-Math.log10(st/u)-1e-9)+(Math.abs(st/mag-2.5)<.01&&st/u<10?1:0))),lab=function(v){return nav?rupee(v,dec):'₹'+(v/1e5).toFixed(dec)+(ph?'L':' lakh')},G=[];
   for(var g=Math.ceil(lo/st)*st;g<=hi;g+=st)G.push(g);
   var x0=Math.max.apply(0,G.map(function(g){return lab(g).length}))*z*.55+12,x1=W-6,y0=10,y1=H-32,X=function(t){return x0+(t-from)/(last-from)*(x1-x0)},Yy=function(v){return y1-(v-lo)/(hi-lo)*(y1-y0)};
   var o=G.map(function(g){return'<path d="M'+x0.toFixed(0)+' '+Yy(g).toFixed(1)+'H'+x1+'" stroke="#CBD5CE"/><text x="'+(x0-10)+'" y="'+(Yy(g)+5).toFixed(1)+'" text-anchor="end">'+lab(g)+'</text>'}).join('');
   var T=[],a=new Date(from),n=ph?3:6,mo=sp/30.4,every=[1,2,3,6,12,24,36,60].filter(function(k){return mo/k<=n})[0]||60;
   if(sp<45){for(var k=0;k<=3;k++)T.push([from+k*(last-from)/3,new Date(from+k*(last-from)/3).toLocaleDateString('en-IN',{day:'numeric',month:'short',timeZone:'UTC'})])}
   else for(var q=new Date(Date.UTC(a.getUTCFullYear(),a.getUTCMonth()+1,1));+q<last;q=new Date(Date.UTC(q.getUTCFullYear(),q.getUTCMonth()+1,1)))if((q.getUTCFullYear()*12+q.getUTCMonth())%every===0)T.push([+q,every>=12?String(q.getUTCFullYear()):fmtMon(+q)]);
   o+=T.map(function(t,k){var x=X(t[0]),an=x<x0+26?'start':x>x1-26?'end':'middle';return'<text x="'+x.toFixed(1)+'" y="'+(H-8)+'" text-anchor="'+an+'">'+t[1]+'</text>'}).join('');
   o+='<rect class="band" y="'+y0+'" height="'+(y1-y0)+'" fill="#F2B321" opacity=".28" width="0"/>';
   o+=L.slice().reverse().map(function(l){return'<path d="M'+l.S.map(function(q){return X(Math.max(q[0],from)).toFixed(1)+' '+Yy(l.f(q[1])).toFixed(1)}).join('L')+'" fill="none" stroke="'+l.c+'" stroke-width="'+l.w+'" stroke-linejoin="round"/>'}).join('')+'<g class="dot"></g>';
   plot.innerHTML='<svg width="'+W+'" height="'+H+'" viewBox="0 0 '+W+' '+H+'" font-size="'+z+'" fill="#55665E">'+o+'</svg>';
   all('.fx-per button',ui).forEach(function(b){b.setAttribute('aria-pressed',b.dataset.p===per)});all('.fx-view button',ui).forEach(function(b){b.setAttribute('aria-pressed',(b.dataset.v==='1')===nav)});
   var dot=plot.querySelector('.dot'),band=plot.querySelector('.band'),K=L[0].S,unit=sp>1200?'month':sp>400?'week':'day';
   function val(l,t){var i=before(l.S,t);return i<0?null:l.S[i][1]}
   function say(t,t0){var head=t0!=null?fmtDay(t0)+' to '+fmtDay(t):(sp>1200&&t!==last&&t<last-1100*DAY?fmtMon(t):fmtDay(t));
    read.innerHTML='<b class="fx-day">'+head+'</b>'+L.map(function(l){var v=val(l,t),b=t0!=null?val(l,t0):l.b;return v==null?'':'<span><i style="background:'+l.c+'"></i><em>'+esc(l.n)+'</em> <b>'+(nav?rupee(v,2):money(1e6*v/b))+'</b> '+(pct(v/b-1))+'</span>'}).join('')}
   function mark(t){dot.textContent='';if(t==null)return;dot.appendChild(el('line',{x1:X(t),x2:X(t),y1:y0,y2:y1,stroke:'#10221C'}));L.forEach(function(l){var v=val(l,t);if(v!=null)dot.appendChild(el('circle',{cx:X(t),cy:Yy(l.f(v)),r:5.5,fill:l.c,stroke:'#EEF2EE','stroke-width':2}))})}
   function rest(){pick=null;mark(null);if(sel){band.setAttribute('x',X(sel[0]));band.setAttribute('width',X(sel[1])-X(sel[0]));say(sel[1],sel[0])}else{band.setAttribute('width',0);say(last)}
    hint.innerHTML=sel?'<button type="button" class="fx-clear">Clear the stretch</button>':matchMedia('(hover:hover)').matches?'Point at a '+unit+' for its figures. Drag to measure between two '+unit+'s.':'Slide a finger along the line for any '+unit+'.'}
   function near(e){var r=plot.getBoundingClientRect(),t=from+(e.clientX-r.left-x0)/(x1-x0)*(last-from),i=Math.max(0,before(K,t));if(i<K.length-1&&K[i+1][0]-t<t-K[i][0])i++;return Math.max(from,K[i][0])}
   var down=null;
   plot.onpointerdown=function(e){if(e.pointerType==='mouse'){down=near(e);sel=null;plot.setPointerCapture(e.pointerId)}pick=near(e);mark(pick);say(pick)};
   plot.onpointermove=function(e){var t=near(e);pick=t;mark(t);if(down!=null&&Math.abs(X(t)-X(down))>6){var a=Math.min(t,down),b=Math.max(t,down);band.setAttribute('x',X(a));band.setAttribute('width',X(b)-X(a));say(b,a)}else if(!sel)say(t)};
   plot.onpointerup=function(e){if(down==null)return;var t=near(e);if(Math.abs(X(t)-X(down))>6)sel=[Math.min(t,down),Math.max(t,down)];down=null;rest()};
   plot.onpointerleave=plot.onpointercancel=function(){if(down==null)rest()};
   plot.onkeydown=function(e){if(e.key!=='ArrowLeft'&&e.key!=='ArrowRight')return;e.preventDefault();var i=pick==null?K.length-1:before(K,pick)+(e.key==='ArrowRight'?1:-1);i=Math.max(0,Math.min(K.length-1,i));pick=Math.max(from,K[i][0]);mark(pick);say(pick)};
   plot.onblur=rest;hint.onclick=function(e){if(e.target.closest('.fx-clear')){sel=null;rest()}};rest()}
  ui.addEventListener('click',function(e){var b=e.target.closest('.kt-seg button');if(!b)return;if(b.dataset.p)per=b.dataset.p;else nav=b.dataset.v==='1';sel=null;draw()});
  if(s2)s2.addEventListener('change',function(){var v=s2.value;sel=null;join(v);if(!v){O=null;draw();return}get('/data/fund/'+v+'.json').then(function(j){O=line(j);oname=s2.selectedOptions[0].text;nav=false;draw()})});
  /* the second fund's returns and letter join the table under the chart */
  function join(code){var t=box.parentNode.querySelector('.fd-ret');if(!t)return;all('.fd-two2',t).forEach(function(x){x.remove()});t.classList.remove('with');var x=G0.filter(function(r){return String(r[0])===code})[0];if(!x||!code)return;t.classList.add('with');
   var N={'1 month':0,'3 months':1,'6 months':2,'1 year':3,'3 years':4,'5 years':5},put=function(tr,tag,html){var z=d.createElement(tag);z.className='n fd-two2';z.innerHTML=html;tr.insertBefore(z,tr.children[2])};
   put(t.tHead.rows[0],'th',esc(x[1]));all('tbody tr',t).forEach(function(tr){put(tr,'td',x[3][N[tr.cells[0].textContent]]||'–')});
   var r=t.tBodies[0].insertRow(0),n=t.tHead.rows[0].cells.length;r.className='fd-two2';r.innerHTML='<th scope="row">Letter</th><td class="n"><b>'+esc(c.tier)+'</b></td><td class="n">'+esc(x[2])+'</td>'+new Array(n-2).join('<td></td>')}
  var w=0;draw();new ResizeObserver(function(){if(plot.clientWidth!==w){w=plot.clientWidth;draw()}}).observe(plot);
 }).catch(function(){})}
var F=all('.fx');if(!F.length)return;
if(!window.IntersectionObserver)F.forEach(begin);else{var io=new IntersectionObserver(function(E){E.forEach(function(e){if(e.isIntersecting){io.unobserve(e.target);begin(e.target)}})},{rootMargin:'600px'});F.forEach(function(f){io.observe(f)})}
})();
