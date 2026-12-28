/* Many made-up families, each with a truth worked out here from their trades alone, and the files those trades would have printed. The list must equal the truth, in any order of files. node join_cases.mjs <how many> */
import {createRequire} from 'node:module';const D=createRequire(import.meta.url)('../site/sections/tracker_join.js');
let seed=7;const rnd=()=>(seed=(seed*1103515245+12345)%2147483648)/2147483648,int=(a,b)=>a+Math.floor(rnd()*(b-a+1)),pick=a=>a[int(0,a.length-1)];
const S=['INE009A01021','INE002A01018','INE040A01034','INE154A01025'],OLD='INE239A01016',NEW='INE239A01024';
const P={day:'2026-12-24',from:'2018-01-01',px:Object.fromEntries([...S,NEW].map((i,k)=>[i,100*(k+1)])),was:{[OLD]:NEW},acts:{[S[0]]:[['2024-06-10',2,2]],[NEW]:[['2024-01-05',10]],[S[1]]:[['2022-03-03',5],['2025-05-05',1.5,1.5]]},stop:{}};
const today=i=>P.was[i]||i,date=()=>`${int(2019,2026)}-${String(int(1,12)).padStart(2,'0')}-${String(int(1,28)).padStart(2,'0')}`,grown=(i,d)=>(P.acts[today(i)]||[]).reduce((f,a)=>a[0]>d?f*a[1]:f,1),at=(i,d)=>i===NEW&&d<'2024-01-05'?OLD:i;
const shuffle=a=>a.map(x=>[rnd(),x]).sort((p,q)=>p[0]-q[0]).map(x=>x[1]);
let bad=[],N=+process.argv[2]||400;
for(let n=0;n<N;n++){const brokers=pick([['zerodha'],['zerodha','groww']]),T=[];
 for(const b of brokers)for(const i of shuffle([...S,NEW]).slice(0,int(1,4))){let u=0;/* u in today's shares; every trade a whole number of that day's */
  for(const d of Array.from({length:int(1,7)},date).sort()){const g=grown(i,d),sell=u>0&&rnd()<.45,k=30*int(1,5),q=sell?-Math.min(u,rnd()<.4?u:k*g):k*g;u+=q;T.push({b,i,d,u:q/g})}}
 const held=(d,b)=>{const o={};T.filter(t=>t.d<=d&&(!b||t.b===b)).forEach(t=>{const k=t.i+'|'+t.b;o[k]=(o[k]||0)+t.u*grown(t.i,t.d)/grown(t.i,d)});return Object.entries(o).filter(x=>x[1]>1e-6).map(([k,u])=>({isin:at(k.split('|')[0],d),ac:'A'+k.split('|')[1],u}))};
 const row=(x,d)=>({isin:x.isin,name:x.isin,ac:x.ac,fo:'',u:x.u,p:P.px[today(x.isin)]*grown(x.isin,d),v:0,c:0,day:d}),files=[],id=()=>files.length;
 const stmt=d=>files.push({id:id(),p:'a',kind:'dep',all:true,full:true,acs:brokers.map(b=>'A'+b),day:d,rows:held(d).map(x=>row(x,d))});
 const books=(b,lo,hi)=>{const g={};T.filter(t=>t.b===b&&t.d>=lo&&t.d<=hi).forEach(t=>{const i=at(t.i,t.d);(g[i]=g[i]||[]).push([t.d,Math.sign(t.u)*Math.round(Math.abs(t.u)*P.px[t.i]*grown(t.i,t.d)*100)/100,t.u,''])});files.push({id:id(),p:'a',kind:'book',broker:b,full:true,day:'',at:'2026-12-27',rows:Object.keys(g).map(i=>({isin:i,name:i,u:0,p:0,v:0,c:0,day:'',tx:g[i].sort((p,q)=>p[0]<q[0]?-1:1)}))})};
 const mode=int(0,4);
 if(mode===0){stmt('2026-12-24');if(rnd()<.6)stmt(date())}
 if(mode===1)brokers.forEach(b=>{for(let y=2019;y<2027;y++)books(b,y+'-01-01',y+(rnd()<.4?1:0)+'-12-31')});
 if(mode===2){stmt(pick(['2025-10-31','2026-03-31','2023-12-31']));if(rnd()<.5)stmt('2023-10-31');brokers.forEach(b=>books(b,'2019-01-01','2026-12-31'))}
 if(mode===3){stmt('2026-11-30');stmt('2026-12-24');brokers.forEach(b=>{if(rnd()<.7)books(b,'2019-01-01','2026-12-31')})}
 if(mode===4)brokers.forEach(b=>{files.push({id:id(),p:'a',kind:'hold',broker:b,full:true,day:'2026-12-24',at:'2026-12-24',rows:held('2026-12-24',b).map(x=>({...row(x,'2026-12-24'),ac:''}))});if(rnd()<.6)books(b,'2019-01-01','2026-12-31')});
 const want={};held('2026-12-24').forEach(x=>want[x.isin]=(want[x.isin]||0)+x.u);T.filter(t=>t.d>'2026-12-24').forEach(t=>{if(mode===1||mode===2||mode===3||mode===4)want.skip=1});if(want.skip)continue;
 for(let r=0;r<2;r++){const got={};D.all(shuffle(JSON.parse(JSON.stringify(files))),[{id:'a'}],P).items.forEach(x=>{if(x.s.u>1e-6)got[x.isin]=(got[x.isin]||0)+x.s.u});
  const keys=new Set([...Object.keys(want),...Object.keys(got)]),off=[...keys].filter(k=>Math.abs((want[k]||0)-(got[k]||0))>.6);if(off.length){bad.push({n,mode,brokers:brokers.length,off:off.map(k=>[k,want[k]||0,got[k]||0])});break}}}
console.log(JSON.stringify({cases:N,bad:bad.length,modes:[0,1,2,3,4].map(m=>bad.filter(b=>b.mode===m).length),first:bad.slice(0,4)}));
