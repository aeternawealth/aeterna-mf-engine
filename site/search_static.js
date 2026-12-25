/* The search box, on every page: pages first, then funds and PMS strategies, from /data/search.json (site/build_site.py; the
   everyday words of each page are in site/nav.py). Opened by the bar's button, the phone menu's field, or the / key;
   ?q= opens it with a search. Forgives a small slip in spelling. */
(function(){
  var D=null,loading=false,o,q,res,back;
  var esc=function(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
  var TC={'A+':'t-ap','A':'t-a','B':'t-b','C':'t-c'},SKIP={a:1,an:1,the:1,my:1,me:1,i:1,is:1,are:1,to:1,of:1,on:1,'in':1,'for':1,and:1,or:1,how:1,what:1,do:1,does:1,'with':1,should:1,can:1,we:1,our:1,you:1,much:1,from:1,mein:1,ka:1,ki:1,ke:1,hai:1};
  var START=['/when/','/invest/portfolio-review/','/mutual-funds/','/income-tax/calculator/','/income-tax/capital-gains/','/calculators/','/learn/','/how-we-are-paid/','/contact/'];
  var norm=function(s){return String(s).toLowerCase().replace(/[’']/g,'').replace(/(\d),(?=\d)/g,'$1').replace(/[^a-z0-9.₹]+/g,' ').trim()};
  var toks=function(s){return norm(s).split(' ').filter(Boolean)};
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
      d.g.forEach(function(r){r.n=toks(r[0]);r.w=toks(r[3]);r.l=toks(r[2])});d.f.forEach(function(r){r.h=' '+norm(r[0]+' '+r[2]+' '+r[1])});d.p.forEach(function(r){r.h=' '+norm(r[0]+' '+r[2]+' pms')});
      D=d;if(o&&!o.hidden)draw(q.value)})
    .catch(function(){loading=false;res.innerHTML='<p class="msg">Search could not load. <a href="/mutual-funds/">See every fund, by category</a>.</p>'})}
  // one letter wrong, missing, extra or swapped (two in long words)
  function off(a,b,max){if(Math.abs(a.length-b.length)>max)return false;var p=[],r=[],i,j,pp;for(j=0;j<=b.length;j++)p[j]=j;
    for(i=1;i<=a.length;i++){r=[i];var low=i;for(j=1;j<=b.length;j++){r[j]=Math.min(p[j]+1,r[j-1]+1,p[j-1]+(a[i-1]!==b[j-1]));if(pp&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])r[j]=Math.min(r[j],pp[j-2]+1);if(r[j]<low)low=r[j]}if(low>max)return false;pp=p;p=r}
    return p[b.length]<=max}
  function hit(w,L,full,fuzzy){var best=0;for(var i=0;i<L.length;i++){var x=L[i];if(x===w||x===w+'s'||w===x+'s')return full;if(w.length>1&&x.indexOf(w)===0)best=Math.max(best,full*.7);else if(w.length>3&&x.indexOf(w)>0)best=Math.max(best,full*.35);
      else if(fuzzy&&w.length>3&&x.length>3&&!/\d/.test(w)&&off(w,x,w.length>7?2:1))best=Math.max(best,full*.4)}return best}
  function pages(t,fuzzy){var out=[],need=t.length>3?t.length-1:t.length;
    D.g.forEach(function(r,i){var s=0,n=0;t.forEach(function(w){var h=Math.max(hit(w,r.n,10,fuzzy),hit(w,r.w,r[2]?8:3,fuzzy),hit(w,r.l,4,fuzzy));if(h){n++;s+=h}});if(n>=need&&s)out.push([s/t.length+n+(r.n.length===t.length?1.5:0)-i*.004,r])});
    var top=Math.max.apply(null,out.map(function(x){return x[0]}));return out.filter(function(x){return x[0]>top*.45}).sort(function(a,b){return b[0]-a[0]}).map(function(x){return x[1]})}
  function rows(L,t,fuzzy){return L.filter(function(r){return t.every(function(w){return r.h.indexOf(' '+w)>=0||(w.length>3&&r.h.indexOf(w)>=0)||(fuzzy&&w.length>3&&r.h.split(' ').some(function(x){return x.length>3&&off(w,x,w.length>7?2:1)}))})})}
  function draw(v){
    if(!D){res.innerHTML='<p class="msg">Loading…</p>';return}
    var all=toks(v),t=all.filter(function(w){return!SKIP[w]});if(!t.length)t=all;
    var g,f=[],p=[];
    if(!t.length)g=START.map(function(u){return D.g.filter(function(r){return r[1]===u})[0]}).filter(Boolean);
    else{g=pages(t);f=rows(D.f,t);p=rows(D.p,t);
      if(!g.length&&!f.length&&!p.length){g=pages(t,true);f=rows(D.f,t,true);p=rows(D.p,t,true);
        if(!g.length&&!f.length&&!p.length&&t.length>1){t=t.filter(function(w){return w.length>3});if(t.length){g=pages(t,true);f=rows(D.f,t,true);p=rows(D.p,t,true)}}}
      // a fund house's name with nothing else means its funds; a kind of fund lists the kind first
      f.sort(function(a,b){return b[5]-a[5]});g=g.slice(0,f.length?5:8);f=f.slice(0,g.length?8:14);p=p.slice(0,f.length?3:8)}
    var G=g.length?'<div class="grp">'+(t.length?'Pages':'Often looked for')+'</div>'+g.map(function(r){return '<a href="'+r[1]+'"><span><b>'+esc(r[0])+'</b><small>'+esc(r[2])+'</small></span></a>'}).join(''):'',
      F=f.length?'<div class="grp">Mutual funds</div>'+f.map(function(r){return '<a href="'+r[4]+'"><span><b>'+esc(r[0])+'</b><small>'+esc(r[1].charAt(0).toUpperCase()+r[1].slice(1))+'</small></span><span class="tier '+(TC[r[3]]||'t-u')+'">'+esc(TC[r[3]]?r[3]:'–')+'</span></a>'}).join(''):'',
      P=p.length?'<div class="grp">PMS strategies</div>'+p.map(function(r){return '<a href="'+r[1]+'"><span><b>'+esc(r[0])+'</b><small>'+esc(r[2])+'</small></span></a>'}).join(''):'';
    res.innerHTML=G+F+P||'<p class="msg">Nothing here by that name. Try one plain word, like flat, retire or HDFC. Or <a href="https://wa.me/918595993600?text='+encodeURIComponent('Hello Aeterna, a question: '+v)+'" target="_blank" rel="noopener">ask us on WhatsApp</a>.</p>';
    res.scrollTop=0}
  function open(){if(!o)build();back=document.activeElement;o.hidden=false;document.documentElement.classList.add('sopen');q.value='';draw('');load();q.focus()}
  function close(){if(o){o.hidden=true;document.documentElement.classList.remove('sopen');q.blur();if(back&&back.focus)back.focus()}}
  window.aeSearch=open;
  try{var u=new URLSearchParams(location.search).get('q');if(u!=null){open();q.value=u;draw(u);var w=setInterval(function(){if(D){clearInterval(w);draw(q.value)}},60)}}catch(e){}
})();
