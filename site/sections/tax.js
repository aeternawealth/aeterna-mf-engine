/* the tax pages: the box that turns a 1961 section number into the 2025 one */
(function(){
var el=document.querySelector('[data-old]');if(!el)return;
var i=el.querySelector('input'),out=el.querySelector('[data-hit]'),first=out.innerHTML,key=function(s){return s.toLowerCase().replace(/section|sec\.?|[\s().-]/g,'')},
 rows=[].map.call(el.querySelectorAll('tbody tr'),function(r){var c=r.children;return{k:key(c[0].textContent),o:c[0].textContent,n:c[1].textContent,h:c[2].innerHTML,w:c[2].textContent.toLowerCase()}});
i.addEventListener('input',function(){var q=key(i.value),w=i.value.toLowerCase().trim();if(!q){out.innerHTML=first;return}
 var hit=rows.filter(function(r){return r.k===q});if(!hit.length)hit=rows.filter(function(r){return r.k.indexOf(q)===0||(w.length>2&&r.w.indexOf(w)>=0)});
 out.innerHTML=hit.slice(0,6).map(function(r){return '<p><b>'+r.o+'</b> is now <b>'+(/^\d/.test(r.n)?'section ':'')+r.n+'</b>. '+r.h+'</p>'}).join('')||'<p>Not in our list. The new Act has 536 sections, and we list the ones a family meets.</p>'})})();
