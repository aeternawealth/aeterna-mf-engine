/* The same fourteen papers, laid out four ways. Scrolling moves them from one layout to the next.
   Only transform and opacity change while scrolling, so the browser never lays out or repaints a paper on the way:
   each paper is a point (.s) carrying its handwritten face (.raw), a plain row that stretches (.bx) and its words. */
(function(){
 var paper=false,story=document.getElementById("story"),stage=document.getElementById("stage");if(!story)return;
 var S=[].slice.call(stage.querySelectorAll(".s")),caps=[].slice.call(stage.querySelectorAll(".cap")),
  sheet=stage.querySelector(".onepage"),jobs=[].slice.call(stage.querySelectorAll(".job")),beats=[].slice.call(stage.querySelectorAll(".beat")),ml=[].slice.call(stage.querySelectorAll(".mline i")),yl=[].slice.call(stage.querySelectorAll(".yl li")),MO=[-1,2,5,11],DO=[0,2,4,7],bt=-1,
  P=S.map(function(s){var x=document.createElement("i");x.className="bx";x.innerHTML='<i class="ln"></i>';s.insertBefore(x,s.firstChild);
   return{s:s,x:x,raw:s.querySelector(".raw"),b:s.querySelector("b"),em:s.querySelector("em"),st:s.querySelector(".st")}}),
  tint=document.createElement("i"),ttl=sheet.querySelector("span"),ask=sheet.querySelector("i"),
  made=stage.querySelector(".made"),D0=0,flat=false,T0=0,span=0,cur=-1,run=0,t1=0,dir=0,y1=0,
  // the story's own clock: three moves with a rest around each, then an opening and three stops in the year (home.css sets its length)
  Z=[[.1,.5],[.95,1.35],[1.8,2.2]],Y0=2.2,YS=.38,END=Y0+4*YS,MOVE=1.5,
  still=matchMedia("(prefers-reduced-motion: reduce)"),N=S.length,K=[],W,H,phone,last=-1;
 tint.className="tint";sheet.insertBefore(tint,sheet.firstChild);
 // desktop scatter: x, y as a share of the free area, then the tilt
 var SD=[[.47,.135,-4],[.80,.115,5],[.625,.235,3],[.445,.335,-5],[.655,.395,4],[.83,.285,-6],[.82,.46,-3],[.475,.505,5],[.655,.565,-4],[.425,.665,6],[.84,.625,5],[.635,.725,-3],[.465,.86,-4],[.79,.80,-6]];
 var SP=[[.00,.01,-4],[.52,.00,4],[.27,.105,-3],[-.03,.20,5],[.55,.165,4],[.30,.285,-4],[.60,.33,5],[-.02,.375,-5],[.33,.455,4],[.62,.505,-4],[.02,.56,4],[.36,.615,-5],[.60,.72,4],[.06,.745,-3]];
 function measure(){
  // a phone held sideways is too short for the story, and paper cannot scroll: show it as plain text instead
  flat=innerHeight<480||paper;document.documentElement.classList.toggle("flat",flat);
  if(flat){caps.forEach(function(e){e.removeAttribute("style");e._o=undefined;e.inert=false});stage.classList.remove("in-year","in-jobs","rows");last=-1;return}
  W=stage.clientWidth;H=stage.clientHeight;phone=W<820;K=[[],[],[],[]];
  var gut=parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--gut")),g=Math.max(gut,(W-1280)/2+gut),R=W-g,i,top0;
  // the sheet starts on the page's first third, as the sections below do; on a tablet it leaves the words a little more
  var fx=phone?g:W<1200?g+(R-g)*.42:g+(R-g+96)/3,sh=(fx-g)/(R-g);
  // 0 scatter
  var c0=caps[0].getBoundingClientRect(),st=stage.getBoundingClientRect().top;
  top0=phone?c0.bottom-st+22+54:0;
  for(i=0;i<N;i++){var a=(phone?SP:SD)[i],w=phone?Math.min(172,W*.44):Math.max(188,Math.min(238,W*.186)),h=phone?58:82;
   K[0].push(phone?{x:12+a[0]*(W-24-0),y:top0+a[1]*(H-top0>380?1.1:1)*(H-top0-20),w:w,h:h,r:a[2]}:{x:g+(.84-(.84-a[0])*(.84-sh)/.42)*(R-g)-10,y:(a[1]*.84+.17)*(Math.min(H,1080)-40)+8,w:w,h:h,r:a[2]})}
  // 1 one page
  var fw=R-fx,ty=phone?caps[1].offsetHeight+caps[1].offsetTop+20:Math.max(40,H*.07),head=phone?40:60,
   rh=Math.floor(Math.min(phone?(W<600?38:50):Math.min(60,Math.max(46,H*.051)),(H-ty-head-(phone?44:54))/N)),pad=phone?14:28;
  sheet.style.cssText="left:"+(fx-(phone?8:0))+"px;top:"+ty+"px;width:"+(fw+(phone?16:0))+"px;height:"+(head+rh*N+(phone?10:18))+"px";
  // the words beside the sheet: as tall as it, and one column gap short of it
  if(!phone)[["--cw",fx-g-(W<1200?32:48)],["--ty",ty],["--by",H-ty-head-rh*N-18]].forEach(function(v){stage.style.setProperty(v[0],Math.round(v[1])+"px")});
  for(i=0;i<N;i++)K[1].push({x:fx+(phone?pad-8:pad),y:ty+head+i*rh,w:fw-(phone?pad*2-16:pad*2),h:rh,r:0});
 D0=phone?top0-54-ty:Math.max(0,118-ty);
  // 2 three jobs
  var n=[0,0,0],gap=phone?0:16,cw=phone?fw:(fw-gap*2)/3,j,y2=phone?caps[2].offsetHeight+caps[2].offsetTop+16:ty+56,
   bh=phone?Math.min(33,(H-y2-3*34-40)/N):Math.min(64,(H-y2-50)/10),off=[0,0,0];
  if(phone){off[1]=34+bh+6;off[2]=off[1]+34+bh*3+6}
  jobs.forEach(function(e,q){e.style.cssText=phone?"left:"+g+"px;top:"+(y2+off[q]+6)+"px;width:"+fw+"px":"left:"+(fx+q*(cw+gap))+"px;top:"+ty+"px;width:"+cw+"px"});
  for(i=0;i<N;i++){j=+S[i].dataset.job;K[2].push(phone?{x:g,y:y2+off[j]+34+n[j]*bh,w:fw,h:bh-3,r:0}:{x:fx+j*(cw+gap),y:y2+6+n[j]*bh,w:cw,h:bh-6,r:0});n[j]++}
  // 3 the year: the same page again, one line at a time
  var y3=phone?caps[3].offsetHeight+caps[3].offsetTop+16:ty+head,r3=phone?Math.floor(Math.min(W<600?38:50,(H-y3-28)/N)):rh;
  for(i=0;i<N;i++)K[3].push({x:fx-(phone?8:0),y:y3+i*r3,w:fw+(phone?16:0),h:r3,r:0});
  // whole pixels at rest, then centres; and where each paper's words sit in every layout
  K.forEach(function(k){k.forEach(function(o){var x=Math.round(o.x),y=Math.round(o.y);o.w=Math.round((o.x+o.w-x)/2)*2;o.h=Math.round(o.h);o.x=x+o.w/2;o.y=y+Math.round(o.h/2)})});
  [sheet,tint,ttl,ask,made].concat(caps,jobs).forEach(function(e){e._o=undefined});      // styles are written afresh after a measure
  P.forEach(function(p){p.b.style.maxWidth="none";[p.s,p.x,p.raw,p.b,p.em].forEach(function(e){e._o=e._t=undefined})});
  // three columns are narrow: every name takes the same narrower cut, then the same smaller size, until the longest fits
  function fit(){return Math.min.apply(0,P.map(function(p,i){return(K[2][i].w-20)/(p.b.offsetWidth+1)}))}
  stage.classList.remove("tight");var nn=1;if(!phone&&fit()<1){stage.classList.add("tight");nn=Math.max(.8,Math.min(1,fit()))}
  stage.style.setProperty("--jw",phone?"100vw":Math.floor((K[2][0].w-20)/nn)+"px");
  var M=P.map(function(p){return{b:p.b.offsetWidth+1,bh:p.b.offsetHeight,em:p.em.offsetWidth,eh:p.em.offsetHeight,st:p.st.offsetWidth}});
  P.forEach(function(p,i){var m=M[i],k=[K[0][i],K[1][i],K[2][i],K[3][i]],py=phone?12:28,bw=Math.min(m.b,k[1].w-m.em-12,k[3].w-2*py-m.st-12,phone?k[2].w-24-m.em-12:1e4);
   p.b.style.maxWidth=Math.ceil(bw)+"px";
   k.forEach(function(o,q){var pad=[14,0,phone?12:10,py][q],two=q===2&&!phone,h=m.bh*nn+3+m.eh;
    o.n=two?nn:1;o.bx=-o.w/2+pad;o.by=two?-Math.round(h/2):-Math.round(m.bh/2);
    o.ex=two?o.bx:o.w/2-pad-m.em;o.ey=two?o.by+Math.round(m.bh*nn)+3:-Math.round(m.eh/2)});
   p.w=k[1].w;p.h=k[1].h;p.ew=m.em;p.x.style.cssText="width:"+p.w+"px;height:"+p.h+"px;left:"+-p.w/2+"px;top:"+-Math.round(p.h/2)+"px";
   p.raw.style.width=k[0].w+"px";p.raw.style.height=k[0].h+"px";p.raw.style.left=-k[0].w/2+"px";p.raw.style.top=-Math.round(k[0].h/2)+"px";
   p.st.style.right=-(k[3].w/2-py)+"px"});
  var r0=story.getBoundingClientRect();T0=r0.top+scrollY;span=r0.height-H;
  last=-1;cur=aim();draw(cur)}
 // Where the scroll says the story should be. A move is only started by the scroll: past its first few pixels it plays
 // to the end (or back to the start), so a scene is never left half done.
 function aim(){
  var t=span>0?Math.min(1,Math.max(0,(scrollY-T0)/span))*END:0;
  for(var i=0;i<3;i++){var a=Z[i][0],b=Z[i][1],u=(t-a)/(b-a);
   if(u>0&&u<1)return dir>0?(u<.06?t:b):dir<0?(u>.94?t:a):u<.5?a:b}
  return t}
 function op(el,v){v=v<.02?0:+v.toFixed(3);if(el._o===v)return;if(!el._o!==!v||el._o===undefined)el.style.visibility=v?"visible":"hidden";el._o=v;el.style.opacity=v}
 function mv(el,v){if(el._t!==v){el._t=v;el.style.transform=v}}
 function ease(t){return t<0?0:t>1?1:t*t*(3-2*t)}
 function draw(t){
  var q=0,k=0,i; // 0..3 with rests
  for(i=0;i<3;i++)q+=Math.min(1,Math.max(0,(t-Z[i][0])/(Z[i][1]-Z[i][0])));
  if(t>=Y0)k=Math.min(3,Math.floor((t-Y0)/YS+1e-6));
  if(still.matches)q=Math.round(q);
  if(k!==bt){bt=k;beats.forEach(function(e,n){e.classList.toggle("on",n===k)});ml.forEach(function(e,n){e.classList.toggle("on",n===MO[k]);e.classList.toggle("past",n<MO[k])});yl.forEach(function(e,n){e.classList.toggle("on",n===DO[k]-1);e.classList.toggle("past",n<DO[k]-1)});
   S.forEach(function(e){var n=+e.dataset.b;e.classList.toggle("now",k===1&&n===2);e.classList.toggle("done",n<=DO[k])});stage.classList.toggle("sit",k===2)}
  if(q===last)return;last=q;
  var a=Math.min(2,Math.floor(q)),f=q-a,i;
  for(i=0;i<N;i++){var e=ease((f-i/N*.4)/.6),A=K[a][i],B=K[a+1][i],p=P[i],g=a+e,m=function(k){return(A[k]+(B[k]-A[k])*e).toFixed(2)},
    // a paper is carried across at its own size; it becomes a row only once the writing on it has gone
    z=a?e:ease((e-.3)/.7),w=A.w+(B.w-A.w)*z,h=A.h+(B.h-A.h)*z,c=g<.38?0:g<.78?(g-.38)/.4:1,
    // on the way to the first page the words keep to the edges of the paper as it widens
    bx=a?m("bx"):(14*(1-e)-w/2).toFixed(2),ex=a?m("ex"):(w/2-14*(1-e)-p.ew).toFixed(2);
   mv(p.s,"translate("+m("x")+"px,"+m("y")+"px) rotate("+m("r")+"deg)");
   mv(p.x,"scale("+(w/p.w).toFixed(4)+","+(h/p.h).toFixed(4)+")");
   op(p.x,Math.min(1,g*6));op(p.raw,g<1?Math.max(0,Math.min(1,1-(e-.12)*3.4)):0);
   mv(p.b,"translate("+bx+"px,"+m("by")+"px) scale("+(A.n+(B.n-A.n)*e).toFixed(4)+")");mv(p.em,"translate("+ex+"px,"+m("ey")+"px)");
   op(p.b,c);op(p.em,g>2?Math.max(0,1-(g-2)*2.5):c)}
  var v=1-ease(q/.9);sheet.style.transform="translateY("+(v*D0).toFixed(1)+"px) rotate("+(-1.6*v).toFixed(2)+"deg)";op(tint,v);op(ask,Math.max(0,1-4*(1-v)));op(ttl,q>2.6?0:ease((q-.55)/.3));
  caps.forEach(function(c,k){var d=Math.abs(q-k);op(c,Math.max(0,1-d*(k?2.1:3)));c.inert=d>.3});
  op(sheet,q<1?1:q<2?1-ease((q-1)*2.4):phone?0:ease((q-2.5)*2.2));
  jobs.forEach(function(e){op(e,q<1?0:q<2?ease((q-1.5)*2):1-ease((q-2)*3))});
  op(made,ease((q-.7)*3));
  stage.classList.toggle("in-year",q>2.6);stage.classList.toggle("in-jobs",q>1.55&&q<2.6);stage.classList.toggle("rows",q>.6&&q<1.15||q>2.8)}
 // Each move takes MOVE seconds however fast the page is scrolled. Rests pass quickly, and it hurries only when the
 // scroll is already more than a scene ahead.
 function step(now){run=0;if(flat)return;
  var to=aim(),dt=Math.min(50,Math.max(0,now-t1))/1000,gap=Math.abs(to-cur),i,v=cur>=Y0?.8:3,m=(cur+(to>cur?.001:-.001));t1=now;
  for(i=0;i<3;i++)if(m>Z[i][0]&&m<Z[i][1])v=(Z[i][1]-Z[i][0])/MOVE;
  if(gap>1)v=Math.max(v,gap/.55);
  cur=still.matches||gap<=v*dt||scrollY>T0+span+H||scrollY<T0-H?to:cur+(to>cur?1:-1)*v*dt;
  draw(cur);if(cur!==to)run=requestAnimationFrame(step)}
 function on(){var d=scrollY-y1;if(Math.abs(d)>6){dir=d>0?1:-1;y1=scrollY}if(!run&&!flat){t1=performance.now();run=requestAnimationFrame(step)}}
 addEventListener("scroll",on,{passive:true});var rz;addEventListener("resize",function(){if(!flat&&phone&&stage.clientWidth===W&&Math.abs(stage.clientHeight-H)<2)return;clearTimeout(rz);rz=setTimeout(measure,60)});
 [["beforeprint",true],["afterprint",false]].forEach(function(e){addEventListener(e[0],function(){paper=e[1];measure()})});
 measure();if(document.fonts&&document.fonts.ready)document.fonts.ready.then(measure);
})();
