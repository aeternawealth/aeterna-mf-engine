/* The search box, on every page: funds, PMS strategies and pages, from /data/search.json (site/build_site.py).
   Opened by the bar's search button, the ratings page's box, or the / key (site/shell.py); ?q= opens it with a search. */
(function(){
  var D=null,loading=false;
  var esc=function(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
  var TC={'A+':'t-ap','A':'t-a','B':'t-b','C':'t-c'};
  var tier=function(t){return '<span class="tier '+(TC[t]||'t-u')+'">'+esc(t&&t!=='Unrated'?t:'–')+'</span>'};
  var o,q,res;
  function build(){
    o=document.createElement('div');o.className='overlay';o.id='srch';o.hidden=true;
    o.setAttribute('role','dialog');o.setAttribute('aria-modal','true');o.setAttribute('aria-label','Search');
    o.innerHTML='<div class="palette"><input id="srchQ" type="search" placeholder="A fund, a fund house or a page…" autocomplete="off" aria-label="Search"><div class="res" id="srchRes"></div></div>';
    document.body.appendChild(o);q=o.querySelector('#srchQ');res=o.querySelector('#srchRes');
    o.addEventListener('click',function(e){if(e.target===o)close()});
    q.addEventListener('input',function(){draw(q.value)});
    q.addEventListener('keydown',function(e){
      var as=[].slice.call(res.querySelectorAll('a')),i=-1;as.forEach(function(a,j){if(a.getAttribute('aria-selected')==='true')i=j});
      if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();if(!as.length)return;i=(i+(e.key==='ArrowDown'?1:-1)+as.length)%as.length;
        as.forEach(function(a,j){a.setAttribute('aria-selected',j===i)});as[i].scrollIntoView({block:'nearest'})}
      else if(e.key==='Enter'){var a=as[i>=0?i:0];if(a){e.preventDefault();location.href=a.getAttribute('href')}}
      else if(e.key==='Escape')close()});
  }
  function load(){if(D||loading)return;loading=true;
    fetch('/data/search.json').then(function(r){return r.json()}).then(function(d){D=d;if(o&&!o.hidden)draw(q.value)})
    .catch(function(){loading=false;res.innerHTML='<p class="msg">Search could not load. <a href="/mutual-funds/">See every fund, by category</a>.</p>'})}
  function draw(v){
    var t=v.toLowerCase().trim().split(/\s+/).filter(Boolean),has=function(h){h=h.toLowerCase();return t.every(function(w){return h.indexOf(w)>=0})};
    if(!D){res.innerHTML='<p class="msg">Loading…</p>';return}
    var isP=function(p){return / \(PMS\)$/.test(p[0])};
    var pm=t.length?D.p.filter(function(p){return isP(p)&&has(p[0]+' '+p[2])}).slice(0,6):[];
    var pg=D.p.filter(function(p){return !isP(p)&&(!t.length||has(p[0]+' '+p[2]))}).slice(0,t.length?4:8);
    var fs=t.length?D.f.filter(function(f){return has(f[0]+' '+f[2]+' '+f[1])})
      .sort(function(a,b){return b[5]-a[5]}).slice(0,10):[];
    var ext=function(h){return /^http/.test(h)?' target="_blank" rel="noopener"':''};
    if(pm.length)fs=fs.slice(0,4);
    res.innerHTML=(pm.length?'<div class="grp">PMS strategies</div>'+pm.map(function(p){return '<a href="'+p[1]+'"><span>'+esc(p[0].replace(/ \(PMS\)$/,''))+'</span><small>'+esc(p[2])+'</small></a>'}).join(''):'')
      +(fs.length?'<div class="grp">Mutual funds</div>'+fs.map(function(f){return '<a href="'+f[4]+'"><span style="min-width:0"><span style="display:block">'+esc(f[0])+'</span><small>'+esc(f[1].charAt(0).toUpperCase()+f[1].slice(1))+'</small></span>'+tier(f[3])+'</a>'}).join(''):'')
      +(pg.length?'<div class="grp">Pages</div>'+pg.map(function(p){return '<a href="'+p[1]+'"'+ext(p[1])+'><span>'+esc(p[0])+'</span><small>'+esc(p[2])+'</small></a>'}).join(''):'')
      ||'<p class="msg">No match. Try a fund house, like HDFC, or a kind of fund, like small cap.</p>';
  }
  function open(){if(!o)build();o.hidden=false;q.value='';draw('');load();setTimeout(function(){q.focus()},10)}
  function close(){if(o){o.hidden=true;q.blur()}}
  window.aeSearch=open;
  try{var u=new URLSearchParams(location.search).get('q');if(u!=null){open();q.value=u;draw(u);var w=setInterval(function(){if(D){clearInterval(w);draw(q.value)}},60)}}catch(e){}
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&o&&!o.hidden)close()});
})();
