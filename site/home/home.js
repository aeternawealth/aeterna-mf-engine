/* The same twelve papers, laid out four ways. Scrolling moves them from one layout to the next. */
(function(){
 var story=document.getElementById("story"),stage=document.getElementById("stage");if(!story)return;
 var S=[].slice.call(stage.querySelectorAll(".s")),caps=[].slice.call(stage.querySelectorAll(".cap")),
  sheet=stage.querySelector(".onepage"),jobs=[].slice.call(stage.querySelectorAll(".job")),beats=[].slice.call(stage.querySelectorAll(".beat")),ml=[].slice.call(stage.querySelectorAll(".mline i")),MO=[-1,0,2,4,5,7,8,11],bt=-1,
  made=stage.querySelector(".made"),D0=0,flat=false,
  still=matchMedia("(prefers-reduced-motion: reduce)"),N=S.length,K=[],W,H,phone,last=-1;
 // desktop scatter: x, y as a share of the free area, then the tilt
 var SD=[[.47,.135,-4],[.80,.115,5],[.625,.235,3],[.445,.335,-5],[.655,.395,4],[.83,.285,-6],[.82,.46,-3],[.475,.505,5],[.655,.565,-4],[.425,.665,6],[.84,.625,5],[.635,.725,-3],[.465,.86,-4],[.79,.80,-6]];
 var SP=[[.00,.01,-4],[.52,.00,4],[.27,.105,-3],[-.03,.20,5],[.55,.165,4],[.30,.285,-4],[.60,.33,5],[-.02,.375,-5],[.33,.455,4],[.62,.505,-4],[.02,.56,4],[.36,.615,-5],[.60,.72,4],[.06,.745,-3]];
 function measure(){
  // a phone held sideways is too short for the story: show it as plain text instead
  flat=innerHeight<480;document.documentElement.classList.toggle("flat",flat);
  if(flat){caps.forEach(function(e){e.removeAttribute("style");e.inert=false});document.body.classList.remove("in-year","in-jobs");last=-1;return}
  W=stage.clientWidth;H=stage.clientHeight;phone=W<820;K=[[],[],[],[]];
  var gut=parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--gut")),g=Math.max(gut,(W-1280)/2+gut),R=W-g,i,top0;
  // 0 scatter
  var c0=caps[0].getBoundingClientRect(),st=stage.getBoundingClientRect().top;
  top0=phone?c0.bottom-st+22+54:0;
  for(i=0;i<N;i++){var a=(phone?SP:SD)[i],w=phone?Math.min(172,W*.44):Math.max(188,Math.min(238,W*.186)),h=phone?58:82;
   K[0].push(phone?{x:12+a[0]*(W-24-0),y:top0+a[1]*(H-top0>380?1.1:1)*(H-top0-20),w:w,h:h,r:a[2]}:{x:g+a[0]*(R-g)-10,y:(a[1]*.84+.17)*(Math.min(H,880)-40)+8,w:w,h:h,r:a[2]})}
  // 1 one page
  var fx=phone?g:g+(R-g)*.42,fw=R-fx,ty=phone?caps[1].offsetHeight+caps[1].offsetTop+20:Math.max(40,H*.07),head=phone?40:60,
   rh=Math.min(phone?38:46,(H-ty-head-(phone?44:54))/N),pad=phone?14:28;
  sheet.style.cssText="left:"+(fx-(phone?8:0))+"px;top:"+ty+"px;width:"+(fw+(phone?16:0))+"px;height:"+(head+rh*N+(phone?10:18))+"px";
  for(i=0;i<N;i++)K[1].push({x:fx+(phone?pad-8:pad),y:ty+head+i*rh,w:fw-(phone?pad*2-16:pad*2),h:rh,r:0});
 D0=phone?top0-54-ty:Math.max(0,118-ty);
  // 2 three jobs
  var n=[0,0,0],gap=phone?0:16,cw=phone?fw:(fw-gap*2)/3,j,y2=phone?caps[2].offsetHeight+caps[2].offsetTop+16:ty+56,
   bh=phone?Math.min(33,(H-y2-3*34-40)/N):Math.min(64,(H-y2-50)/10),off=[0,0,0];
  if(phone){off[1]=34+bh+6;off[2]=off[1]+34+bh*3+6}
  jobs.forEach(function(e,q){e.style.cssText=phone?"left:"+g+"px;top:"+(y2+off[q]+6)+"px;width:"+fw+"px":"left:"+(fx+q*(cw+gap))+"px;top:"+ty+"px;width:"+cw+"px"});
  for(i=0;i<N;i++){j=+S[i].dataset.job;K[2].push(phone?{x:g,y:y2+off[j]+34+n[j]*bh,w:fw,h:bh-3,r:0}:{x:fx+j*(cw+gap),y:y2+6+n[j]*bh,w:cw,h:bh-6,r:0});n[j]++}
  // 3 the year: the same page again, one line at a time
  var y3=phone?caps[3].offsetHeight+caps[3].offsetTop+16:ty+head,r3=phone?Math.min(38,(H-y3-28)/N):rh;
  for(i=0;i<N;i++)K[3].push({x:fx-(phone?8:0),y:y3+i*r3,w:fw+(phone?16:0),h:r3,r:0});
  last=-1;draw()}
 function ease(t){return t<0?0:t>1?1:t*t*(3-2*t)}
 function draw(){
  if(flat)return;
  var r=story.getBoundingClientRect(),span=r.height-H,p=span>0?Math.min(1,Math.max(0,-r.top/span)):0;
  // each layout rests, then moves on
  var t=p*(3.15+8*.36),q,k=0; // 0..3 with rests
  if(t<.08)q=0;else if(t<.85)q=(t-.08)/.77;else if(t<1.25)q=1;else if(t<2)q=1+(t-1.25)/.75;else if(t<2.4)q=2;else if(t<3.15)q=2+(t-2.4)/.75;else{q=3;k=Math.min(7,Math.floor((t-3.15)/.36))}
  if(still.matches)q=Math.round(q);
  if(k!==bt){bt=k;beats.forEach(function(e,n){e.classList.toggle("on",n===k)});ml.forEach(function(e,n){e.classList.toggle("on",n===MO[k]);e.classList.toggle("past",n<MO[k])});
   S.forEach(function(e){var n=+e.dataset.b;e.classList.toggle("now",n===k&&k<7);e.classList.toggle("done",n<=k)});stage.classList.toggle("sit",k===4)}
  if(q===last)return;last=q;
  var a=Math.min(2,Math.floor(q)),f=q-a,i;
  for(i=0;i<N;i++){var e=ease((f-i/N*.3)/.7),A=K[a][i],B=K[a+1][i],m=function(k){return A[k]+(B[k]-A[k])*e},s=S[i].style;
   s.transform="translate("+m("x").toFixed(1)+"px,"+m("y").toFixed(1)+"px) rotate("+m("r").toFixed(2)+"deg)";s.width=m("w").toFixed(1)+"px";s.height=m("h").toFixed(1)+"px";
   var g=a+e;s.setProperty("--raw",Math.max(0,1-g*2.2));s.setProperty("--cl",g<.5?0:g<1?(g-.5)*2:1);s.setProperty("--flat",g<1?g:g<2?1-(g-1):g-2);
   s.setProperty("--jb",g<1?0:g<2?g-1:1);s.setProperty("--amt",g>2?Math.max(0,1-(g-2)*2.5):1)}
  function op(el,v){el.style.opacity=v;el.style.visibility=v<.02?"hidden":"visible"}
  var v=1-ease(q/.9);sheet.style.transform="translateY("+(v*D0).toFixed(1)+"px) rotate("+(-1.6*v).toFixed(2)+"deg)";sheet.style.setProperty("--v",v);sheet.style.setProperty("--ttl",ease((q-.55)/.3));
  caps.forEach(function(c,k){var d=Math.abs(q-k);op(c,Math.max(0,1-d*(k?2.1:3)));c.inert=d>.3});
  op(sheet,q<1?1:q<2?1-ease((q-1)*2.4):phone?0:ease((q-2.5)*2.2));
  jobs.forEach(function(e){op(e,q<1?0:q<2?ease((q-1.5)*2):1-ease((q-2)*3))});
  op(made,ease((q-.7)*3));
  document.body.classList.toggle("in-year",q>2.6);document.body.classList.toggle("in-jobs",q>1.55&&q<2.6)}
 var tick=0;function on(){if(!tick)tick=requestAnimationFrame(function(){tick=0;draw()})}
 addEventListener("scroll",on,{passive:true});var rz;addEventListener("resize",function(){if(!flat&&phone&&stage.clientWidth===W&&Math.abs(stage.clientHeight-H)<2)return;clearTimeout(rz);rz=setTimeout(measure,60)});
 measure();if(document.fonts&&document.fonts.ready)document.fonts.ready.then(measure);
})();
