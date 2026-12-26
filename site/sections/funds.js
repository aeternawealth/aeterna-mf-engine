/* type a name, and the list on a kind's page keeps only the funds that match (without a script the whole list stands) */
(function(){
var p=document.querySelector('[data-fd-find]');if(!p)return;p.hidden=false;
var box=p.closest('section'),R=[].slice.call(box.querySelectorAll('[data-n]')),i=p.querySelector('input'),o=p.querySelector('output'),folds=[].slice.call(box.querySelectorAll('details')),heads=[].slice.call(box.querySelectorAll('.fd-g,.fd-th'));
i.addEventListener('input',function(){
 var q=i.value.toLowerCase().trim().split(/\s+/).filter(Boolean),on=q.join('').length>1,n=0;
 R.forEach(function(r){var hit=!on||q.every(function(w){return r.dataset.n.indexOf(w)>=0});r.hidden=!hit;if(on&&hit)n++});
 box.classList.toggle('fd-q',on);heads.forEach(function(h){h.hidden=on});
 folds.forEach(function(d){var k=d.querySelectorAll('[data-n]:not([hidden])').length;d.hidden=on&&!k;d.open=on&&k>0});
 [].forEach.call(box.querySelectorAll('.fd-lt'),function(t){t.hidden=on&&!t.querySelector('tr[data-n]:not([hidden])')});
 o.textContent=!on?'':n?n+(n===1?' fund':' funds'):'No fund here has that name. Try the search at the top of the page.'});
})();
