/* the front page of the PMS ratings: find a strategy by name, and one group at a time (without a script every list stands) */
(function(){
var A=[].slice,p=document.querySelector('[data-pm-find]');if(!p)return;
var links=A.call(document.querySelectorAll('a[data-n]')),i=p.querySelector('input'),o=p.querySelector('ul');p.hidden=false;
i.addEventListener('input',function(){
 var F=window.aeFind;o.textContent='';if(!F)return;var q=F.ask(i.value),from='';if(q.t.join('').length<2)return;
 var pick=function(q,z){return links.filter(function(a){return F.fits(a.hay||(a.hay=F.hay(a.dataset.n)),q,z)})},hit=pick(q);if(!hit.length)hit=pick(q,true);
 for(var k=0;!hit.length&&k<q.t.length;k++){hit=links.filter(function(a){return q.t[k].length>2&&F.ask(a.dataset.h).t[0]===q.t[k]});if(hit.length)from=hit[0].dataset.h}      /* no such name: that manager's strategies */
 if(from){var w=document.createElement('li'),x=document.createElement('p');x.textContent='We have no strategy by that name. These are from '+from+'.';w.appendChild(x);o.appendChild(w)}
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
