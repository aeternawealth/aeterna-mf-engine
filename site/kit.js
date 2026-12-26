/* The kit's behaviour (site/kit.py). Every piece works without it; this adds: notes beside their line, the contents list that
   follows the reader, the strip that finds a fund, the chart of every fund, calculators, and the "Part of" line. */
(function(){
var d=document,all=function(s,r){return [].slice.call((r||d).querySelectorAll(s))},esc=function(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
/* ---- figures */
function group(n){var s=String(Math.round(Math.abs(n)));return s.length>3?s.slice(0,-3).replace(/(\d)(?=(\d\d)+$)/g,'$1,')+','+s.slice(-3):s}
function inr(n){return(n<0?'−':'')+'₹'+group(n)}
function words(n){var a=Math.abs(n),t=a>=1e7?(a/1e7).toFixed(2)+' crore':a>=1e5?(a/1e5).toFixed(2)+' lakh':group(a);return(n<0?'−':'')+'₹'+t.replace('.00','')}
/* what people type or paste: "25 lakh", "Rs. 12,50,000/-", "₹2.5 cr", "2 crore 50 lakh", "40k". Empty or unreadable: null */
function parse(t){t=String(t==null?'':t).toLowerCase().replace(/−/g,'-').replace(/rupees?|\brs\.?|rs\.|^\s*(rs?|inr)|inr\b|only|\band\b|\/-|years?|yrs?|months?|[₹,\s%]/g,'').replace(/\.$/,'');
 var U='c(?:r|ro|ror|rore)?s?|l(?:a|ak|akh|ac)?s?|k|th(?:ousand)?',neg=t[0]==='-',b=neg?t.slice(1):t,n='(?:\\d+\\.?\\d*|\\.\\d+)';
 if(new RegExp('^'+n+'$').test(b))return neg?-b:+b;if(!new RegExp('^(?:'+n+'(?:'+U+'))+$').test(b))return null;
 var s=0,last=Infinity;(b.match(new RegExp(n+'(?:'+U+')','g'))).forEach(function(p){var v=parseFloat(p),w=p.replace(/[\d.]/g,'')[0],u=w==='c'?1e7:w==='l'?1e5:1e3;if(u>=last)s=NaN;last=u;s+=v*u});return isNaN(s)?null:Math.round((neg?-s:s)*100)/100}
/* says beside a box that it could not be read: the answer waits until it can be, never the old one. say: other words for the
   same place, when the number was read but is past what the page works with */
function unread(i,bad,say){var f=i.closest('.kt-f')||i.closest('label')||i.parentNode,m=f.querySelector('.kt-unread');if(!bad){i.removeAttribute('aria-invalid');if(m)m.remove();return}
 if(say)i.removeAttribute('aria-invalid');else i.setAttribute('aria-invalid','true');if(!m){m=d.createElement('small');m.className='kt-unread';m.setAttribute('role','status');f.appendChild(m)}
 m.style.cssText='grid-column:1/-1;color:var('+(say?'--ink':'--bad')+')';m.textContent=say||'We could not read this. Type it like 25 lakh or 25,00,000.'}
/* a tap or a tab into a box takes the whole number, so that typing replaces it */
function whole(i){var fresh=false;i.addEventListener('focus',function(){fresh=true;i.select()});i.addEventListener('mouseup',function(e){if(fresh&&i.selectionStart===i.selectionEnd){e.preventDefault();i.select()}fresh=false});i.addEventListener('keydown',function(){fresh=false})}
/* ---- calculators: KT.calc("sip", function (v, el) { return {out:{key:"text"}, short:"", ask:"", then:fn} }) */
var calcs={};
function start(el,fn){
 var form=el.querySelector('.kt-in'),live=el.querySelector('[data-live]'),stick=el.querySelector('[data-stick]'),sent=el.querySelector('.kt-ans1'),tm,q=new URLSearchParams(location.search);
 var F=all('.kt-f[data-kind]',form).map(function(f){var i=f.querySelector('.kt-i input'),r=f.querySelector('[type=range]'),k=f.dataset.kind,lo=+f.dataset.lo,hi=+f.dataset.hi,st=+f.dataset.step,
   lg=k==='money',low=lo||1000,why=(f.dataset.why||'').split('|'),o={id:i.id,v:parse(i.value)||0};   // low: where the money curve begins; 0 sits at its very end (the same in kit.py)
  var toPos=function(v){v=Math.max(lo,Math.min(hi,v));return 1000*(lg?Math.max(0,Math.log(Math.max(v,1)/low)/Math.log(hi/low)):(v-lo)/(hi-lo))},
   nice=function(v){if(!lg)return Math.round(v/st)*st;var p=Math.pow(10,Math.floor(Math.log10(v))-1);return Math.round(v/(p*(v/p<20?1:5)))*(p*(v/p<20?1:5))},
   slide=function(){var p=toPos(o.v);r.value=p;r.style.setProperty('--p',p/10+'%')},show=function(){i.value=k==='money'?group(o.v):+o.v.toFixed(2)},
   // the number the page works with, and what to say when that is not the one typed. What was typed stays in the box
   use=function(x){var u=function(n){return k==='pct'?n+'%':k==='years'?n+(n===1?' year':' years'):k==='money'?'₹'+group(n):String(n)};if(k==='money')return x<0?[0,'We start at ₹0.']:why[1]&&x>hi?[hi,'We stop at '+u(hi)+'. '+why[1]]:[x,''];
    if(x<lo)return [lo,'We start at '+u(lo)+'. '+(why[0]||'The answer uses that.')];if(x>hi)return [hi,'We stop at '+u(hi)+'. '+(why[1]||'The answer uses that.')];if(k!=='pct'&&st>=1&&x%1)return [Math.round(x),'We count in whole '+(k==='years'?'years':'numbers')+'. The answer uses '+Math.round(x)+'.'];return [x,'']};
  if(q.has(i.id)){var z=parse(q.get(i.id));if(z!=null){o.v=use(z)[0];show();slide()}}
  whole(i);var wait;i.addEventListener('input',function(){var x=parse(i.value);clearTimeout(wait);if(x==null&&i.value.trim())wait=setTimeout(function(){o.bad=i.value;unread(i,true);run()},900);if(x!=null){var y=use(x);o.bad='';unread(i,false);if(y[1])wait=setTimeout(function(){unread(i,true,y[1])},900);o.v=y[0];slide();run()}});
  i.addEventListener('blur',function(){clearTimeout(wait);if(parse(i.value)==null&&i.value.trim()){o.bad=i.value;unread(i,true);run();return}o.bad='';var x=parse(i.value),y=use(x==null?o.v:x);unread(i,!!y[1],y[1]);o.v=y[0];if(!y[1])show();slide();run()});
  r.addEventListener('input',function(){var p=r.value/1000;o.v=lg&&!lo&&!+r.value?0:nice(lg?low*Math.pow(hi/low,p):lo+(hi-lo)*p);o.v=Math.max(lo,Math.min(hi,o.v));clearTimeout(wait);o.bad='';unread(i,false);show();r.style.setProperty('--p',p*100+'%');run()});return o});
 // the line that says the figures are an example goes when somebody gives their own
 var eg=el.querySelector('[data-eg]'),mine=function(e){if(e.isTrusted&&eg){eg.remove();eg=null}};form.addEventListener('input',mine);form.addEventListener('change',mine);
 var others=function(v){all('.kt-ch',form).forEach(function(f){var c=f.querySelector(':checked');v[f.dataset.id]=c&&c.value});all('.kt-sl select,.kt-sl input,.kt-in input[type=checkbox]',form).forEach(function(x){v[x.id]=x.type==='checkbox'?x.checked:x.value})};
 form.addEventListener('change',function(e){if(!e.target.closest('.kt-f[data-kind]'))run()});
 function run(){var v={},bad=F.filter(function(o){return o.bad});F.forEach(function(o){v[o.id]=o.v});others(v);if(bad.length)v.unread=bad[0].bad;var r=fn(v,el)||{};   // v.unread: what was typed and could not be read
  for(var k in r.out||{})all('[data-o="'+k+'"]',el).forEach(function(x){x.textContent=r.out[k]});
  if(r.short!=null)all('[data-short]',el).forEach(function(x){x.textContent=r.short});
  if(r.ask){all('[data-asktext]',el).forEach(function(x){x.textContent=r.ask});all('[data-asklink]',el).forEach(function(x){x.href=x.href.split('?')[0]+'?text='+encodeURIComponent(r.ask)})}
  if(r.then)r.then();clearTimeout(tm);tm=setTimeout(function(){live.textContent=el.querySelector('.kt-sent').textContent},900)}
 run();clearTimeout(tm);
 if(stick&&window.IntersectionObserver){var on={a:true,c:false},f=function(){stick.hidden=on.a||!on.c};
  new IntersectionObserver(function(e){on.a=e[e.length-1].isIntersecting;f()},{rootMargin:'-70px 0px 0px'}).observe(sent);new IntersectionObserver(function(e){on.c=e[e.length-1].isIntersecting;f()}).observe(form)}}
window.KT={inr:inr,words:words,group:group,parse:parse,unread:unread,whole:whole,esc:esc,calc:function(n,fn){calcs[n]=fn;all('[data-calc="'+n+'"]').forEach(function(el){start(el,fn)})}};
/* ---- "Part of: A property is being sold, step 2", when the reader came from an event page */
var EV=__EVENTS__,pm=(new URLSearchParams(location.search).get('path')||'').match(/^([a-z-]+)\.(\d)$/);
if(pm&&EV[pm[1]])all('[data-part]').slice(0,1).forEach(function(p){p.innerHTML='Part of: <a href="/when/'+pm[1]+'/#step-'+pm[2]+'">'+esc(EV[pm[1]])+'</a>, step '+pm[2];p.hidden=false});
/* ---- notes stand beside their line; none covers another */
function place(){all('.kt-text').forEach(function(t){var low=0;all('.kt-notes',t).forEach(function(n){n.style.marginTop='';if(innerWidth<820)return;var refs=all('.kt-ref',n.parentNode),y=(refs[0]||n).getBoundingClientRect().top+scrollY-4,top=n.getBoundingClientRect().top+scrollY,go=Math.max(y,low);n.style.marginTop=go-top+'px';low=go+n.scrollHeight+6})});
 all('[data-notes]').forEach(function(p){var m=p.querySelector('.kt-mar');if(!m)return;var L=all('li',m),free=innerWidth>960;m.style.height='';L.forEach(function(l){l.style.position='';l.style.top=''});if(!free)return;
  var T=m.getBoundingClientRect().top,low=0;L.map(function(l){var r=p.querySelector('.kt-sheet .kt-ref[href="#'+l.id+'"]');return r?r.getBoundingClientRect().top-T-2:low}).forEach(function(y,i){var l=L[i],hh=l.offsetHeight;y=Math.max(y,low);l.style.position='absolute';l.style.top=y+'px';low=y+hh});m.style.height=low+'px'})}
all('.kt-text .kt-ref').forEach(function(a){a.addEventListener('click',function(e){if(innerWidth>=820)return;e.preventDefault();var n=d.getElementById(a.getAttribute('href').slice(1)),v=n.classList.toggle('open');a.setAttribute('aria-expanded',v)})});
if(d.querySelector('.kt-notes,[data-notes]')){place();addEventListener('resize',place);if(d.fonts)d.fonts.ready.then(place)}
/* ---- the contents list and the path list mark where the reader is */
[['[data-toc] a','.kt-text>section'],['.kt-rail ol a','.kt-steps>li']].forEach(function(p){var A=all(p[0]),S=all(p[1]);if(!A.length||!window.IntersectionObserver)return;var f=function(){var k=-1;S.forEach(function(s,i){if(s.getBoundingClientRect().top<innerHeight*.4)k=i});
 A.forEach(function(a){if(k>=0&&a.getAttribute('href')==='#'+S[k].id)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')})};var w=0;addEventListener('scroll',function(){if(!w)w=requestAnimationFrame(function(){w=0;f()})},{passive:true});f()});
if(innerWidth<1152)all('[data-fold]').forEach(function(x){x.open=false});
/* ---- type a fund, and it lights up in the strip */
function ord(n){var t=n%100;return n+(t>10&&t<21?'th':['th','st','nd','rd'][n%10]||'th')}
all('[data-find]').forEach(function(i){var st=d.querySelector('[data-strip]');if(!st)return;var ms=all('.ms a',st),at=st.querySelector('.at'),o=i.parentNode.querySelector('output'),hint=o.innerHTML;
 i.addEventListener('input',function(){var q=i.value.toLowerCase().trim().split(/\s+/).filter(Boolean),hit=q.length&&q.join('').length>1?ms.filter(function(a){return q.every(function(w){return a.dataset.n.indexOf(w)>=0})}):[];
  ms.forEach(function(a){a.classList.toggle('lit',hit.length>0&&hit.length<12&&hit.indexOf(a)>=0)});at.hidden=hit.length!==1;
  if(hit.length===1){var k=ms.indexOf(hit[0]);at.style.setProperty('--p',(k+.5)/ms.length);at.firstChild.textContent=ord(k+1)+' of '+ms.length;o.innerHTML='<a href="'+hit[0].getAttribute('href')+'">'+esc(hit[0].title)+'</a>'}
  else o.innerHTML=!q.length?hint:hit.length?hit.length+' match'+(hit.length<5?': '+hit.map(function(a){return '<a href="'+a.getAttribute('href')+'">'+esc(a.title)+'</a>'}).join(', '):'. Type a little more.'):'No '+st.dataset.words.replace(/s$/,'')+' here has that name.'})});
/* ---- every fund on one chart */
all('[data-scatter]').forEach(function(el){
 var P=all('tbody tr',el).map(function(r){var a=r.querySelector('a');return{n:a.textContent,u:a.getAttribute('href'),x:+r.dataset.x,y:r.dataset.y.split('|').map(function(v){return v===''?null:+v}),g:r.dataset.g,k:r.dataset.k,t:r.dataset.t}}),
  box=el.querySelector('.kt-scp'),info=el.querySelector('.kt-scr'),cnt=el.querySelector('.kt-sct output'),sel=el.querySelector('select[data-kind]'),g=el.dataset.open||'',yi=0,kind='',cur=null,V=[],yn=el.dataset.ynames.split('|'),css=getComputedStyle(d.documentElement),C={ap:css.getPropertyValue('--d-ap'),a:css.getPropertyValue('--d-a'),b:css.getPropertyValue('--d-b'),c:css.getPropertyValue('--d-c'),u:'#CFD6D1'},T={ap:'A+',a:'A',b:'B',c:'C',u:'Not rated'};
 var sg=function(v){return(v>0?'+':v<0?'−':'')+Math.abs(v).toFixed(1)};
 function kinds(){if(!sel)return;var K={};P.forEach(function(p){if(!g||p.g===g)K[p.k]=1});sel.innerHTML='<option value="">Every kind</option>'+Object.keys(K).sort().map(function(k){return '<option>'+esc(k)+'</option>'}).join('');kind=''}
 function quant(a,q){a=a.slice().sort(function(x,y){return x-y});return a[Math.max(0,Math.min(a.length-1,Math.round(q*(a.length-1))))]}
 function draw(){
  if(!box.clientWidth)return;var W=box.clientWidth,H=W<560?Math.round(W*1.12)+32:Math.min(560,Math.round(W*.46))+32,ph=W<560,L=ph?34:52,R=W-8,top=ph?44:34,bot=H-(ph?98:94),r=ph?4.5:5.5,z=ph?14:15,ends=el.dataset.xends.split('|');
  V=P.filter(function(p){return(!g||p.g===g)&&(!kind||p.k===kind)&&p.y[yi]!=null});if(!V.length){box.innerHTML='';info.innerHTML='<span>No fund here has that long a record.</span>';cnt.textContent='';return}
  var xs=V.map(function(p){return p.x}),ys=V.map(function(p){return p.y[yi]}),few=V.length<60,x0=quant(xs,few?0:.005),x1=quant(xs,few?1:.985),y0=Math.min(0,quant(ys,few?0:.01)),y1=Math.max(0,quant(ys,few?1:.99)),px=(x1-x0||1)*.05,py=(y1-y0||1)*.08;x0=Math.max(0,x0-px);x1+=px;y0-=py;y1+=py;
  var X=function(v){return L+(R-L)*(Math.max(x0,Math.min(x1,v))-x0)/(x1-x0)},Y=function(v){return bot-(bot-top)*(Math.max(y0,Math.min(y1,v))-y0)/(y1-y0)},tick=function(a,b,n){var s=Math.pow(10,Math.floor(Math.log10((b-a)/n)));s*=[1,2,2.5,5,10].filter(function(k){return(b-a)/(s*k)<=n})[0];var o=[];for(var v=Math.ceil(a/s)*s;v<=b+1e-9;v+=s)o.push(+v.toFixed(6));return o};
  var tx=function(x,y,s,a,c,b){return '<text x="'+x+'" y="'+y+'" text-anchor="'+(a||'start')+'" font-size="'+z+'" fill="'+(c||'#55665E')+'"'+(b?' font-weight="600"':'')+'>'+s+'</text>'};
  var halo=function(t){return t.replace('<text','<text class="halo"')},past=false;var o='';tick(y0,y1,ph?4:5).forEach(function(v){o+='<path d="M'+L+' '+Y(v)+'H'+R+'" stroke="'+(v?'#CBD5CE':'#10221C')+'" stroke-width="'+(v?1:1.5)+'"/>'+tx(L-8,Y(v)+5,v?sg(v).replace('.0',''):'0','end',v?'':'#10221C')});
  tick(x0,x1,ph?4:7).forEach(function(v){o+=tx(X(v),bot+56,v+el.dataset.xunit,'middle')});
  o+=tx(ph?0:L-44,16,/points a year/.test(yn[yi])?'Points a year':/points/.test(yn[yi])?'Points':esc(yn[yi].charAt(0).toUpperCase()+yn[yi].slice(1)),'start')+tx(L,H-6,esc(ends[0]))+tx(R,H-6,esc(ends[1]),'end')+tx((L+R)/2,ph?H-24:H-6,esc(el.dataset.xname),'middle','#10221C',true);
  V.forEach(function(p){p.px=X(p.x);p.py=Y(p.y[yi]);var out=p.x>x1||p.x<x0||p.y[yi]>y1||p.y[yi]<y0;past=past||out;o+='<circle cx="'+p.px.toFixed(1)+'" cy="'+p.py.toFixed(1)+'" r="'+r+'" '+(out?'fill="#EEF2EE" stroke-width="2" stroke="'+C[p.t]+'"':'fill="'+C[p.t]+'" stroke="#EEF2EE" stroke-width="1"')+'/>'});
  if(Y(0)-top>60)o+=halo(tx(R,16,'Ahead of '+esc(el.dataset.zero),'end','#10221C',true));if(bot-Y(0)>40)o+=halo(tx(R,bot+27,'Behind '+esc(el.dataset.zero),'end','#10221C',true));
  box.innerHTML='<svg viewBox="0 0 '+W+' '+H+'" height="'+H+'">'+o+'<circle class="hit" r="'+(r+4)+'" fill="#F2B321" stroke="#10221C" stroke-width="2" style="display:none"/></svg>';cnt.textContent=V.length+' funds';V.sort(function(a,b){return a.px-b.px});cur=null;
  info.innerHTML='<span>'+(matchMedia('(hover:hover)').matches?'Point at a dot for its figures. Click to open the fund.':'Tap a dot for its figures.')+(past?' A ring at the edge is a fund past the end of the scale.':'')+'</span>'}
 function pick(p){if(!p||p===cur)return;cur=p;var h=box.querySelector('.hit');h.style.display='';h.setAttribute('cx',p.px);h.setAttribute('cy',p.py);info.innerHTML='<a href="'+p.u+'">'+esc(p.n)+'</a><span>Rated '+T[p.t]+'</span><span>'+(p.y[yi]<0&&/^ahead of /.test(yn[yi])?Math.abs(p.y[yi]).toFixed(1)+' '+esc(yn[yi].replace('ahead of','behind')):sg(p.y[yi])+' '+esc(yn[yi]))+'</span><span>'+esc(el.dataset.xname)+' '+p.x.toFixed(1)+el.dataset.xunit+'</span>'}
 function near(e){var b=box.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top,m=null,best=1e9;V.forEach(function(p){var q=(p.px-x)*(p.px-x)+(p.py-y)*(p.py-y);if(q<best){best=q;m=p}});return best<2500?m:null}
 box.addEventListener('pointermove',function(e){if(e.pointerType==='mouse')pick(near(e))});
 box.addEventListener('click',function(e){var p=near(e);if(!p)return;if(window.PointerEvent&&e.pointerType&&e.pointerType!=='mouse')pick(p);else location.href=p.u});
 box.addEventListener('keydown',function(e){if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();var i=V.indexOf(cur);pick(V[Math.max(0,Math.min(V.length-1,i+(e.key==='ArrowRight'?1:-1)))])}else if(e.key==='Enter'&&cur)location.href=cur.u});
 all('.kt-seg button',el).forEach(function(b){b.addEventListener('click',function(){all('button',b.parentNode).forEach(function(x){x.setAttribute('aria-pressed',x===b)});if('group' in b.dataset){g=b.dataset.group;kinds()}else yi=+b.dataset.y;draw()})});
 if(sel)sel.addEventListener('change',function(){kind=sel.value;draw()});var w=box.clientWidth;kinds();draw();new ResizeObserver(function(){if(box.clientWidth!==w){w=box.clientWidth;draw()}}).observe(box)});
/* ---- detail that folds on a phone. A link to something inside opens it, and so does printing */
(function(){var f=all('.kt-fold');if(!f.length)return;var m=matchMedia('(max-width:639px)');function set(){f.forEach(function(x){x.open=!m.matches})}
function to(id){var s=id&&d.getElementById(id);if(!s)return;var o=s.closest('.kt-fold');if(o)o.open=true;all('.kt-fold',s.closest('section')||s).slice(0,1).forEach(function(x){x.open=true})}
set();m.addEventListener('change',set);to(location.hash.slice(1));d.addEventListener('click',function(e){var a=e.target.closest('a[href^="#"]');if(a)to(a.getAttribute('href').slice(1))});
addEventListener('beforeprint',function(){f.forEach(function(x){x.open=true})});addEventListener('afterprint',set)})();
})();
