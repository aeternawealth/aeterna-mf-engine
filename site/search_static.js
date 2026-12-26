/* The search box, on every page: pages first, then funds and PMS strategies, from /data/search.json (site/build_site.py; the
   everyday words of each page are in site/nav.py). Opened by the bar's button, the phone menu's field, or the / key;
   ?q= opens it with a search. Spaces and hyphens do not matter, words about the plan are set aside, a fund answers to its old
   names too (data/manual/old_names.csv), and a small slip in spelling is forgiven. window.aeFind is the same matching for the
   name boxes on the ratings pages. tests/test_search.py lists the spellings it must know. */
(function(){
  var D=null,loading=false,o,q,res,back;
  var esc=function(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
  var TC={'A+':'t-ap','A':'t-a','B':'t-b','C':'t-c'},SKIP={a:1,an:1,the:1,my:1,me:1,i:1,is:1,are:1,to:1,of:1,on:1,'in':1,'for':1,and:1,or:1,how:1,what:1,do:1,does:1,'with':1,should:1,can:1,we:1,our:1,you:1,much:1,from:1,mein:1,ka:1,ki:1,ke:1,hai:1};
  var START=['/when/','/invest/portfolio-review/','/mutual-funds/','/income-tax/calculator/','/income-tax/capital-gains/','/calculators/','/learn/','/how-we-are-paid/','/contact/'];
  var PLAN={direct:1,regular:1,growth:1,plan:1,fund:1,funds:1,scheme:1,option:1,idcw:1,dividend:1,mutual:1,mf:1};       // said of the plan, not the fund
  var COMMON={aditya:0,india:1,life:1,sun:1,bank:1,of:1,old:1,one:1,capital:1,asset:1,mutual:1,fund:1,trust:1,the:1,financial:1,finserv:1,prudential:1,investment:1,investments:1,managers:1,management:1};
  var norm=function(s){return String(s).toLowerCase().replace(/[’']/g,'').replace(/\bl ?(&|and|n) ?t\b/g,'lnt').replace(/(\d),(?=\d)/g,'$1').replace(/[^a-z0-9.₹]+/g,' ').replace(/\b(large|mid|small|multi|flexi)cap\b/g,'$1 cap').replace(/\bblue chip/g,'bluechip').trim()};
  var toks=function(s){return norm(s).split(' ').filter(Boolean)};
  var bare=function(s){return toks(s).filter(function(w){return!PLAN[w]}).join('')};
  /* the words of a name, and the same run together with the places where words begin and end */
  function hay(s){var w=toks(s),b={},e={},n=0;w.forEach(function(x){b[n]=1;n+=x.length;e[n]=1});return{w:w,s:w.join(''),b:b,e:e}}
  function has(h,w,fuzzy){if(h.w.some(function(x){return x.indexOf(w)===0}))return true;
    if(w.length>2)for(var i=h.s.indexOf(w);i>=0;i=h.s.indexOf(w,i+1))if(h.b[i]||h.e[i+w.length])return true;
    return!!fuzzy&&w.length>3&&!/\d/.test(w)&&h.w.some(function(x){return x.length>3&&off(w,x,w.length>7?2:1)})}
  /* what is asked for, without the words about the plan; those only break a tie */
  function ask(q){var a=toks(q).filter(function(w){return!SKIP[w]});return{all:a,t:a.filter(function(w){return!PLAN[w]}),x:a.filter(function(w){return PLAN[w]&&w==='growth'||w==='dividend'}),k:bare(q)}}
  function fits(h,q,fuzzy){return q.t.length>0&&q.t.every(function(w){return has(h,w,fuzzy)})}
  function build(){
    o=document.createElement('div');o.className='overlay';o.id='srch';o.hidden=true;
    o.setAttribute('role','dialog');o.setAttribute('aria-modal','true');o.setAttribute('aria-label','Search');
    o.innerHTML='<div class="palette"><div class="pq"><input id="srchQ" type="search" enterkeyhint="go" placeholder="A fund, or what is on your mind" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Search" aria-controls="srchRes"><button type="button">Close</button></div><div class="res" id="srchRes"></div></div>';
    document.body.appendChild(o);q=o.querySelector('#srchQ');res=o.querySelector('#srchRes');
    o.addEventListener('click',function(e){if(e.target===o)close()});o.querySelector('button').addEventListener('click',close);
    q.addEventListener('input',function(){draw(q.value)});
    o.addEventListener('keydown',function(e){
      var as=[].slice.call(res.querySelectorAll('a')),i=-1;as.forEach(function(a,j){if(a.getAttribute('aria-selected')==='true')i=j});
      if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();if(!as.length)return;i=(i+(e.key==='ArrowDown'?1:-1)+as.length)%as.length;
        as.forEach(function(a,j){a.setAttribute('aria-selected',j===i)});as[i].scrollIntoView({block:'nearest'})}
      else if(e.key==='Enter'&&document.activeElement===q){var a=as[i>=0?i:0];if(a){e.preventDefault();location.href=a.getAttribute('href')}}
      else if(e.key==='Tab'){var L=[q,o.querySelector('button')].concat(as),k=L.indexOf(document.activeElement);if(e.shiftKey&&k===0){e.preventDefault();L[L.length-1].focus()}else if(!e.shiftKey&&k===L.length-1){e.preventDefault();q.focus()}}
      else if(e.key==='Escape'){e.stopPropagation();close()}});
  }
  function load(){if(D||loading)return;loading=true;
    fetch('/data/search.json').then(function(r){return r.json()}).then(function(d){
      ready(d);
      D=d;if(o&&!o.hidden)draw(q.value)})
    .catch(function(){loading=false;res.innerHTML='<p class="msg">Search could not load. <a href="/mutual-funds/">See every fund, by category</a>.</p>'})}
  // one letter wrong, missing, extra or swapped (two in long words)
  function off(a,b,max){if(Math.abs(a.length-b.length)>max)return false;var p=[],r=[],i,j,pp;for(j=0;j<=b.length;j++)p[j]=j;
    for(i=1;i<=a.length;i++){r=[i];var low=i;for(j=1;j<=b.length;j++){r[j]=Math.min(p[j]+1,r[j-1]+1,p[j-1]+(a[i-1]!==b[j-1]));if(pp&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])r[j]=Math.min(r[j],pp[j-2]+1);if(r[j]<low)low=r[j]}if(low>max)return false;pp=p;p=r}
    return p[b.length]<=max}
  function hit(w,L,full,fuzzy){var best=0;for(var i=0;i<L.length;i++){var x=L[i];if(x===w||x===w+'s'||w===x+'s')return full;if(w.length>1&&x.indexOf(w)===0)best=Math.max(best,full*.7);else if(w.length>3&&x.indexOf(w)>0)best=Math.max(best,full*.35);
      else if(fuzzy&&w.length>3&&x.length>3&&!/\d/.test(w)&&off(w,x,w.length>7?2:1))best=Math.max(best,full*.4)}return best}
  function pages(D,t,fuzzy){var out=[],need=t.length>3?t.length-1:t.length;
    D.g.forEach(function(r,i){var s=0,n=0;t.forEach(function(w){var h=Math.max(hit(w,r.n,10,fuzzy),hit(w,r.w,r[2]?8:3,fuzzy),hit(w,r.l,4,fuzzy));if(h){n++;s+=h}});if(n>=need&&s)out.push([s/t.length+n+(r.n.length===t.length?1.5:0)-i*.004,r])});
    var top=Math.max.apply(null,out.map(function(x){return x[0]}));return out.filter(function(x){return x[0]>top*.45}).sort(function(a,b){return b[0]-a[0]}).map(function(x){return x[1]})}
  // funds and strategies: the name typed in full first (old names count), then the larger
  function rows(L,q,fuzzy){var out=[];L.forEach(function(r){if(!fits(r.h,q,fuzzy))return;var best=q.x.filter(function(w){return r.names.some(function(n){return has(n.h,w)})}).length*.25;r.names.forEach(function(n,i){
      var s=n.k===q.k?4:n.k.indexOf(q.k)===0?3:fits(n.h,q,fuzzy)?2:0;if(s){s+=q.x.filter(function(w){return has(n.h,w)}).length*.5-(i?.1:0);if(s>best+1e-9){best=s;r.was=i?n.n:''}}});
      if(best<1)r.was='';out.push([best,r])});
    return out.sort(function(a,b){return b[0]-a[0]||(b[1][5]||0)-(a[1][5]||0)}).map(function(x){return x[1]})}
  // the fund house a search names, by a word no other house uses
  function house(t){for(var k=0;k<2;k++)for(var i=0;i<t.length;i++)for(var w in HOUSE)if(HOUSE[w]&&(w===t[i]||(t[i].length>2&&w.indexOf(t[i])===0)||(k&&t[i].length>4&&off(t[i],w,1))))return HOUSE[w];return''}
  function add(w,h){if(COMMON[w]||PLAN[w]||w.length<2)return;HOUSE[w]=HOUSE[w]==null||HOUSE[w]===h?h:0}
  var HOUSE={};
  function ready(d){
    d.g.forEach(function(r){r.n=toks(r[0]);r.w=toks(r[3]);r.l=toks(r[2])});
    var set=function(r,names,more){r.names=names.map(function(n){return{n:n,k:bare(n),h:hay(n)}});r.h=hay(names.join(' ')+' '+more)};
    d.f.forEach(function(r){set(r,[r[0]].concat(r[6]||[]),r[2]+' '+r[1]+' '+(d.k[r[1]]||'')+' '+(d.h[r[2]]||''));toks(r[2]+' '+(d.h[r[2]]||'')).forEach(function(w){add(w,r[2])})});
    d.f.forEach(function(r){(r[6]||[]).forEach(function(n){var w=toks(n)[0];if(HOUSE[w]==null)add(w,r[2])})});       // a house's own old name
    d.p.forEach(function(r){set(r,[r[0]],r[2]+' pms')});return d}
  function find(d,v){
    var q=ask(v),t=q.all.length?q.all:toks(v),o={t:t,g:[],f:[],p:[],from:''};if(!t.length)return o;
    var run=function(z){o.g=pages(d,t,z);o.f=rows(d.f,q,z);o.p=rows(d.p,q,z)};run();
    if(!o.g.length&&!o.f.length&&!o.p.length)run(true);
    if(!o.f.length&&!o.p.length&&(o.from=house(q.t))){                    // no such fund: the house's own, those that share a word first
      var n=function(r){return q.t.filter(function(w){return has(r.h,w)}).length};
      o.f=d.f.filter(function(r){r.was='';return r[2]===o.from}).sort(function(a,b){return n(b)-n(a)||b[5]-a[5]})}
    if(!o.g.length&&!o.f.length&&!o.p.length&&t.length>1){t=o.t=t.filter(function(w){return w.length>3});q={all:t,t:t.filter(function(w){return!PLAN[w]}),x:[],k:t.join('')};if(t.length)run(true)}
    return o}
  function draw(v){
    if(!D){res.innerHTML='<p class="msg">Loading…</p>';return}
    var r=find(D,v),t=r.t,g=r.g,f=r.f,p=r.p;
    if(!t.length)g=START.map(function(u){return D.g.filter(function(r){return r[1]===u})[0]}).filter(Boolean);
    else{g=g.slice(0,f.length?5:8);f=f.slice(0,g.length?8:14);p=p.slice(0,f.length?3:8)}
    var G=g.length?'<div class="grp">'+(t.length?'Pages':'Often looked for')+'</div>'+g.map(function(r){return '<a href="'+r[1]+'"><span><b>'+esc(r[0])+'</b><small>'+esc(r[2])+'</small></span></a>'}).join(''):'',
      F=f.length?'<div class="grp">'+(r.from?'We found no fund by that name. The largest from '+esc(r.from):'Mutual funds')+'</div>'+f.map(function(r){return '<a href="'+r[4]+'"><span><b>'+esc(r[0])+'</b><small>'+esc(r[1].charAt(0).toUpperCase()+r[1].slice(1)+(r.was?', formerly '+r.was:''))+'</small></span><span class="tier '+(TC[r[3]]||'t-u')+'">'+esc(TC[r[3]]||/^Early/.test(r[3])?r[3]:'–')+'</span></a>'}).join(''):'',
      P=p.length?'<div class="grp">PMS strategies</div>'+p.map(function(r){return '<a href="'+r[1]+'"><span><b>'+esc(r[0])+'</b><small>'+esc(r[2])+'</small></span></a>'}).join(''):'';
    res.innerHTML=(r.from?F+G:G+F)+P||'<p class="msg">Nothing here by that name. Try one plain word, like flat, retire or HDFC. Or <a href="https://wa.me/918595993600?text='+encodeURIComponent('Hello Aeterna, a question: '+v)+'" target="_blank" rel="noopener">ask us on WhatsApp</a>.</p>';
    res.scrollTop=0}
  function open(){if(!o)build();back=document.activeElement;o.hidden=false;document.documentElement.classList.add('sopen');q.value='';draw('');load();q.focus()}
  function close(){if(o){o.hidden=true;document.documentElement.classList.remove('sopen');q.blur();if(back&&back.focus)back.focus()}}
  window.aeSearch=open;window.aeFind={ask:ask,hay:hay,fits:fits,ready:ready,find:find};
  try{var u=new URLSearchParams(location.search).get('q');if(u!=null){open();q.value=u;draw(u);var w=setInterval(function(){if(D){clearInterval(w);draw(q.value)}},60)}}catch(e){}
})();
