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
/* site/kit.js writes "Ahead of ..." and "Behind ..." over the dots of its chart: here they stand above the plot and under it, clear of them */
(function(){
var box=document.querySelector('[data-scatter] .kt-scp');if(!box||!window.MutationObserver)return;
function clear(){var v=box.querySelector('svg');if(!v||v.dataset.o)return;v.dataset.o=1;var add=32,h=+v.getAttribute('height'),w=v.viewBox.baseVal.width,T=[].slice.call(v.querySelectorAll('text')),H=T.filter(function(t){return t.classList.contains('halo')});
 H.forEach(function(t){if(/^Ahead/.test(t.textContent))t.setAttribute('y',16);else{var bot=+t.getAttribute('y')+8;T.forEach(function(x){var y=+x.getAttribute('y');if(x!==t&&y>bot+10)x.setAttribute('y',y+add)});t.setAttribute('y',bot+27);v.setAttribute('height',h+add);v.setAttribute('viewBox','0 0 '+w+' '+(h+add))}})}
new MutationObserver(clear).observe(box,{childList:true});clear()})();
/* a fund's chart opens on three years, the stretch its heading speaks of */
(function(){
var f=document.querySelector('.fx[data-per]');if(!f||!window.MutationObserver)return;
var m=new MutationObserver(function(){var b=f.querySelector('.fx-ui [data-p="'+f.dataset.per+'"]');if(f.querySelector('.fx-ui')){m.disconnect();if(b)b.click()}});m.observe(f,{childList:true,subtree:true})})();
