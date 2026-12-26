/* the tax pages: the sums on the deduction pages (the same as `worked` in tax.py), and the box that turns a 1961 section number into the 2025 one */
(function(){
var el=document.querySelector('[data-old]');if(!el)return;
var i=el.querySelector('input'),out=el.querySelector('[data-hit]'),first=out.innerHTML,key=function(s){return s.toLowerCase().replace(/section|sec\.?|[\s().-]/g,'')},
 rows=[].map.call(el.querySelectorAll('tbody tr'),function(r){var c=r.children;return{k:key(c[0].textContent),o:c[0].textContent,n:c[1].textContent,h:c[2].innerHTML,w:c[2].textContent.toLowerCase()}});
i.addEventListener('input',function(){var q=key(i.value),w=i.value.toLowerCase().trim();if(!q){out.innerHTML=first;return}
 var hit=rows.filter(function(r){return r.k===q});if(!hit.length)hit=rows.filter(function(r){return r.k.indexOf(q)===0||(w.length>2&&r.w.indexOf(w)>=0)});
 out.innerHTML=hit.slice(0,6).map(function(r){return '<p><b>'+r.o+'</b> is now <b>'+(/^\d/.test(r.n)?'section ':'')+r.n+'</b>. '+r.h+'</p>'}).join('')||'<p>Not in our list. The new Act has 536 sections, and we list the ones a family meets.</p>'})})();
(function(){
if(!window.KT||!document.querySelector('[data-calc^="tx-"]'))return;
var min=Math.min,max=Math.max,I=KT.inr,put=function(o,extra){var r={};for(var k in o)r[k]=I(o[k]);return{out:r,short:I(o.tax)}},sv=function(n,v){return n*v.slab/100*1.04};
KT.calc('tx-cap',function(v,el){var L=+el.closest('[data-limit]').dataset.limit||Infinity,n=min(v.a,L);return put({n:n,over:v.a-n,tax:sv(n,v)})});
KT.calc('tx-ill',function(v){var m=min(v.a,+v.lim),n=max(0,m-v.b);return put({m:m,b:v.b,n:n,tax:sv(n,v)})});
KT.calc('tx-health',function(v){var x=min(v.a,+v.s1),y=min(v.b,+v.s2);return put({x:x,y:y,n:x+y,tax:sv(x+y,v)})});
KT.calc('tx-hra',function(v){var t2=max(0,v.c-v.a/10),t3=v.a*v.city/100,n=min(v.b,t2,t3);return put({t1:v.b,t2:t2,t3:t3,n:n,rest:v.b-n,tax:sv(n,v)})});
KT.calc('tx-rent',function(v){var t2=v.a/4,t3=max(0,v.c-v.a/10),n=min(6e4,t2,t3);return put({t1:6e4,t2:t2,t3:t3,n:n,tax:sv(n,v)})});
KT.calc('tx-emp',function(v){return put({n:v.a*.14,old:v.a*.1,tax:sv(v.a*.14,v)})});
KT.calc('tx-flat',function(v){return put({n:+v.n,tax:sv(+v.n,v)})});
KT.calc('tx-gift',function(v){var n=v.a*v.part/100;return put({n:n,tax:sv(n,v)})});
KT.calc('tx-std',function(v){var n=min(v.a,75e3),o=min(v.a,5e4);return put({n:n,old:o,tax:sv(n,v),oldtax:sv(o,v)})});
KT.calc('tx-rebate',function(v){var S=[[4e5,0],[8e5,.05],[12e5,.1],[16e5,.15],[2e6,.2],[24e5,.25],[Infinity,.3]],lo=0,t=0;S.forEach(function(s){t+=max(0,min(v.a,s[0])-lo)*s[1];lo=s[0]});
 var a=v.a<=12e5?0:min(t,v.a-12e5);return put({before:t,off:t-a,cess:a*.04,tax:a*1.04})})})();
