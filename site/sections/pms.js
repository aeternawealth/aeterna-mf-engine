/* the front page of the PMS ratings: find a strategy by name, and one group at a time (without a script every list stands) */
(function(){
var A=[].slice,p=document.querySelector('[data-pm-find]');if(!p)return;
var links=A.call(document.querySelectorAll('a[data-n]')),i=p.querySelector('input'),o=p.querySelector('ul');p.hidden=false;
i.addEventListener('input',function(){
 var q=i.value.toLowerCase().trim().split(/\s+/).filter(Boolean);o.textContent='';if(q.join('').length<2)return;
 var hit=links.filter(function(a){return q.every(function(w){return a.dataset.n.indexOf(w)>=0})});
 hit.sort(function(a,b){return !a.dataset.t-!b.dataset.t});
 hit.slice(0,8).forEach(function(a){var l=document.createElement('li'),b=document.createElement('a'),s=document.createElement('span'),m=a.parentNode.querySelector('small');b.href=a.getAttribute('href');b.textContent=a.textContent;if(m)b.appendChild(m.cloneNode(true));
  s.textContent=(a.dataset.t?a.dataset.t+', ':'')+a.dataset.p;l.appendChild(b);l.appendChild(s);o.appendChild(l)});
 if(hit.length!==hit.slice(0,8).length||!hit.length){var l=document.createElement('li'),t=document.createElement('p');t.textContent=hit.length?'And '+(hit.length-8)+' more. Type a little more of the name.':'We have no strategy by that name. Try the manager’s name, or ask us.';l.appendChild(t);o.appendChild(l)}
});
var tabs=document.querySelector('.pm-tabs'),G=A.call(document.querySelectorAll('.pm-g'));tabs.hidden=false;tabs.parentNode.classList.add('pm-on');
function show(id){G.forEach(function(g){g.classList.toggle('off',g.id!==id)});A.call(tabs.children).forEach(function(b){b.setAttribute('aria-pressed',b.dataset.pm===id)})}
tabs.addEventListener('click',function(e){if(e.target.dataset.pm)show(e.target.dataset.pm)});
var h=location.hash.slice(1);show(G.some(function(g){return g.id===h})?h:G[0].id);
/* site/kit.js says "fund" under the chart; here they are strategies */
var sc=document.querySelector('[data-scatter]');
function say(){A.call(sc.querySelectorAll('output,.kt-scr span')).forEach(function(x){var t=x.textContent.replace(/\bfund(s?)\b/g,'strateg$1').replace(/strategs/g,'strategies').replace(/strateg\b/g,'strategy');if(t!==x.textContent)x.textContent=t});
 var v=sc.querySelector('svg');if(v)A.call(v.querySelectorAll('text')).forEach(function(t){var w=v.viewBox.baseVal.width,b=t.getBBox();if(b.x+b.width>w+1&&t.getAttribute('text-anchor')==='middle')t.setAttribute('x',w-b.width/2)})}
if(sc&&window.MutationObserver){new MutationObserver(say).observe(sc,{childList:true,subtree:true});say()}
})();
/* site/kit.js writes "Ahead of ..." and "Behind ..." over the dots of its chart: here they stand above the plot and under it, clear of them */
(function(){
var box=document.querySelector('[data-scatter] .kt-scp');if(!box||!window.MutationObserver)return;
function clear(){var v=box.querySelector('svg');if(!v||v.dataset.o)return;v.dataset.o=1;var add=32,h=+v.getAttribute('height'),w=v.viewBox.baseVal.width,T=[].slice.call(v.querySelectorAll('text')),H=T.filter(function(t){return t.classList.contains('halo')});
 H.forEach(function(t){if(/^Ahead/.test(t.textContent))t.setAttribute('y',16);else{var bot=+t.getAttribute('y')+8;T.forEach(function(x){var y=+x.getAttribute('y');if(x!==t&&y>bot+10)x.setAttribute('y',y+add)});t.setAttribute('y',bot+27);v.setAttribute('height',h+add);v.setAttribute('viewBox','0 0 '+w+' '+(h+add))}})}
new MutationObserver(clear).observe(box,{childList:true});clear()})();
