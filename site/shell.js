/* The bar and its menu, on every page (HTML in site/shell.py). Wide screens: a label opens its sheet on hover (after 120ms)
   or click; Esc closes it and gives focus back. Narrow: the bar grows, groups open in place. */
(function(){
var d=document,h=d.querySelector(".hdr"),s=d.getElementById("story"),b=h.querySelector(".mbtn"),m=d.getElementById("menu"),stuck=!s,
 wide=matchMedia("(min-width:1200px)"),groups=[].slice.call(m.querySelectorAll(".mg")),on=null,tm=0,byHover=0;
// with a script the labels are buttons; without one they stay links
var labels=[].map.call(h.querySelectorAll(".ml"),function(a){var x=d.createElement("button");x.type="button";x.className="ml";x.innerHTML=a.innerHTML;x.dataset.m=a.dataset.m;
 x.setAttribute("aria-expanded","false");x.setAttribute("aria-controls","m-"+a.dataset.m);if(a.hasAttribute("aria-current"))x.setAttribute("aria-current","true");a.replaceWith(x);return x});
function open(v){clearTimeout(tm);h.classList.toggle("open",v);d.documentElement.classList.toggle("mopen",v&&!wide.matches);b.setAttribute("aria-expanded",v);b.setAttribute("aria-label",v?"Close menu":"Menu");
 if(!v){on=null;labels.forEach(function(x){x.setAttribute("aria-expanded","false")});groups.forEach(function(g){g.classList.remove("on");g.open=false})}}
function show(k,hover){clearTimeout(tm);if(on===k)return;on=k;byHover=hover?Date.now():0;
 groups.forEach(function(g){var y=g.id==="m-"+k;g.classList.toggle("on",y);g.open=y});labels.forEach(function(x){x.setAttribute("aria-expanded",x.dataset.m===k)});h.classList.add("open")}
labels.forEach(function(x){
 x.addEventListener("click",function(){var k=x.dataset.m;if(on===k&&Date.now()-byHover>500)open(false);else{show(k);byHover=0}});
 x.addEventListener("pointerenter",function(e){if(e.pointerType!=="mouse")return;clearTimeout(tm);tm=setTimeout(function(){show(x.dataset.m,true)},on?60:120)});
 x.addEventListener("keydown",function(e){if((e.key==="Tab"&&!e.shiftKey||e.key==="ArrowDown")&&on===x.dataset.m){var f=d.querySelector("#m-"+on+" a,#m-"+on+" button");if(f){e.preventDefault();f.focus()}}
  if(e.key==="ArrowRight"||e.key==="ArrowLeft"){var n=labels[(labels.indexOf(x)+(e.key==="ArrowRight"?1:-1)+labels.length)%labels.length];e.preventDefault();n.focus();if(on)show(n.dataset.m)}})});
m.addEventListener("keydown",function(e){if(e.key!=="Tab"||!wide.matches||!on)return;var L=[].slice.call(d.querySelectorAll("#m-"+on+" a,#m-"+on+" button")),i=L.indexOf(d.activeElement),lab=labels.filter(function(x){return x.dataset.m===on})[0];
 if(e.shiftKey&&i===0){e.preventDefault();lab.focus()}else if(!e.shiftKey&&i===L.length-1){e.preventDefault();open(false);(labels[labels.indexOf(lab)+1]||h.querySelector(".sb")).focus()}});
h.addEventListener("pointerleave",function(e){if(e.pointerType==="mouse"&&on&&wide.matches){clearTimeout(tm);tm=setTimeout(function(){open(false)},250)}else clearTimeout(tm)});
h.addEventListener("pointerover",function(e){if(e.pointerType==="mouse"&&on&&!e.target.closest(".ml"))clearTimeout(tm)});
h.addEventListener("focusout",function(e){if(on&&wide.matches&&e.relatedTarget&&!h.contains(e.relatedTarget))open(false)});
b.addEventListener("click",function(){open(!h.classList.contains("open"))});
groups.forEach(function(g){g.addEventListener("toggle",function(){if(!wide.matches&&g.open){var w=m.querySelector(".mgs");groups.forEach(function(o){if(o!==g)o.open=false});w.scrollTo({top:g.offsetTop-w.offsetTop,behavior:"smooth"})}})});
d.addEventListener("click",function(e){if(!h.contains(e.target)&&h.classList.contains("open"))open(false)});
wide.addEventListener("change",function(){open(false)});
// the home page: a plain bar on green, then the floating one once the story has passed
if(s){var f=function(){var v=s.getBoundingClientRect().bottom<=90;if(v===stuck&&h.classList.contains("stuck")===v){if(!stuck&&scrollY>120&&h.classList.contains("open")&&!d.documentElement.classList.contains("mopen"))open(false);return}stuck=v;open(false);h.classList.toggle("stuck",v)};
addEventListener("scroll",f,{passive:true});addEventListener("resize",f);f()}
function find(){open(false);if(window.aeSearch)window.aeSearch()}
d.addEventListener("keydown",function(e){if(e.key==="Escape"&&h.classList.contains("open")){var k=on;open(false);(k&&wide.matches?labels.filter(function(x){return x.dataset.m===k})[0]:b).focus()}
if(e.key==="/"&&!/input|textarea|select/i.test((d.activeElement||{}).tagName||"")){e.preventDefault();find()}});
[].forEach.call(d.querySelectorAll("[data-srch]"),function(x){x.addEventListener("click",find)});
})();
