/* a kind's page: type a name and the list keeps only the funds that match, as the search box does (site/search_static.js); and put
   the list in another order. Without a script the whole list stands in the order of our score. */
(function(){
var A=[].slice,p=document.querySelector('[data-fd-find]'),box=document.getElementById('funds');if(!box)return;
if(p){p.hidden=false;
var R=A.call(box.querySelectorAll('[data-n]')),i=p.querySelector('input'),o=p.querySelector('output'),folds=A.call(box.querySelectorAll('details')),heads=A.call(box.querySelectorAll('.fd-g,.fd-th'));
i.addEventListener('input',function(){
 var F=window.aeFind;if(!F)return;var q=F.ask(i.value),on=q.t.join('').length>1,hit=[],from='';
 var pick=function(q,z){return R.filter(function(r){return F.fits(r.hay||(r.hay=F.hay(r.dataset.n)),q,z)})};
 if(on){hit=pick(q);if(!hit.length)hit=pick(q,true);
  for(var k=0;!hit.length&&k<q.t.length;k++){hit=R.filter(function(r){return q.t[k].length>1&&F.ask(r.dataset.h).t[0]===q.t[k]});if(hit.length)from=hit[0].dataset.h}}      /* no such name: that house's funds of this kind */
 R.forEach(function(r){r.hidden=on&&hit.indexOf(r)<0});
 box.classList.toggle('fd-q',on);heads.forEach(function(h){h.hidden=on});
 folds.forEach(function(d){var k=d.querySelectorAll('[data-n]:not([hidden])').length;d.hidden=on&&!k;d.open=on&&k>0});
 A.call(box.querySelectorAll('.fd-lt')).forEach(function(t){t.hidden=on&&!t.querySelector('tr[data-n]:not([hidden])')});
 o.textContent=!on?'':from?'No fund here has that name. '+(hit.length===1?'This one is':'These are')+' from '+from+'.':hit.length?hit.length+(hit.length===1?' fund':' funds'):'No fund here has that name. The search at the top of the page looks in every kind.'})}
var s=box.querySelector('[data-fd-sort]');if(!s)return;s.hidden=false;
var T=A.call(box.querySelectorAll('.fd-lt'));T.forEach(function(t){t.rows0=A.call(t.tBodies[0].rows)});
s.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var k=b.dataset.k;
 A.call(s.querySelectorAll('button')).forEach(function(x){x.setAttribute('aria-pressed',x===b)});
 T.forEach(function(t){t.dataset.by=k;var v=function(r){var x=parseFloat(r.dataset[k]);return isNaN(x)?Infinity:k==='fall'?x:-x};
  var L=k==='score'?t.rows0:t.rows0.slice().sort(function(a,b){var x=v(a),y=v(b);return x===y?0:x-y});L.forEach(function(r){t.tBodies[0].appendChild(r)})})});
})();
