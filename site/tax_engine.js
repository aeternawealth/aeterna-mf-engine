/* Aeterna income tax engine: individuals, FY 2026-27 (AY 2027-28), old and new regimes.
   Rules last checked 25 Dec 2026 against the text of the Income-tax Act, 2025 and the Finance Act, 2026. Section numbers
   below (s.) are the 2025 Act; FA26 is the Finance Act, 2026.
   One source of truth: the calculator page loads this file; tests/test_tax_engine.py runs it with node and
   tests/test_tax_reference.py compares it with a separate Python calculation written from the Act.
   All amounts in rupees a year. Not covered: agricultural income, HUFs, firms, AMT, foreign tax credit, clubbing,
   rounding of income and tax to ₹10.
   ltcgIndexed: only when all of ltcgOther is a resident's gain on land or a building acquired before 23 July 2024: the same gain
   with its costs indexed. s.197(3) then ignores the tax at 12.5% beyond 20% of that gain; total income keeps the whole gain. */
const TAXRULES={fy:'2026-27',checked:'25 Dec 2026',
 newSlabs:[[4e5,0],[8e5,.05],[12e5,.10],[16e5,.15],[20e5,.20],[24e5,.25],[null,.30]],
 oldSlabs:{'<60':[[2.5e5,0],[5e5,.05],[10e5,.20],[null,.30]],'60-79':[[3e5,0],[5e5,.05],[10e5,.20],[null,.30]],'80+':[[5e5,0],[10e5,.20],[null,.30]]},
 sur:[[5e7,.37],[2e7,.25],[1e7,.15],[5e6,.10]],cess:.04,
 stdNew:75000,stdOld:50000,rebNew:[12e5,60000],rebOld:[5e5,12500],ltcgEx:125000,
 r111A:.20,r112A:.125,r112:.125,r112ix:.20,rVDA:.30,rLottery:.30,rDivNR:.20,surGainCap:.15};

function txSlabTax(x,S){let t=0,lo=0;for(const [hi,r] of S){const top=hi==null?x:Math.min(x,hi);if(top>lo)t+=(top-lo)*r;if(hi==null||x<=hi)break;lo=hi}return t}
const n0=v=>Math.max(0,+v||0);

function txHRA(p){/* HRA exemption, old regime: least of HRA received, rent paid minus 10% of salary, 50% or 40% of salary; salary = basic + DA.
   p.metro: the eight 50% cities from 1 Apr 2026 (Income-tax Rules, 2026, rule 279): Delhi, Mumbai, Kolkata, Chennai,
   Bengaluru, Hyderabad, Pune, Ahmedabad. */
 const s=n0(p.basic),h=n0(p.hraRecd),r=n0(p.rent);if(!h||!r)return 0;
 return Math.max(0,Math.min(h,r-.1*s,(p.metro?.5:.4)*s))}

function txBase(p,regime,cut){/* cut: rupees of income to leave out, for marginal relief at a surcharge threshold */
 cut=cut||0;const R=TAXRULES,res=p.resident!==false,age=p.age||'<60',NEW=regime==='new',L=[];
 // salary
 const sal=n0(p.salary),std=sal>0?Math.min(sal,NEW?R.stdNew:R.stdOld):0;
 const hra=NEW?0:Math.min(txHRA(p),sal);
 const ptax=NEW?0:Math.min(n0(p.profTax),2500);
 const salInc=Math.max(0,sal-std-hra-ptax);
 // house property
 const letRent=n0(p.letRent),munic=n0(p.municipal),nav=Math.max(0,letRent-munic);
 const letInc=nav*.7-n0(p.letInterest);                 // 30% standard deduction, less interest on the let-out home
 const selfInt=NEW?0:Math.min(n0(p.selfInterest),200000);
 let hp=letInc-selfInt;
 if(hp<0)hp=NEW?0:Math.max(hp,-200000);                 // loss: none set off in the new regime; up to 2 lakh in the old
 // other heads at slab rates
 const biz=n0(p.business),oth=n0(p.interestSav)+n0(p.interestFD)+(res?n0(p.dividends):0)+n0(p.otherIncome)+n0(p.stcgSlab);
 const heads=salInc+hp+biz+oth,gtiNormal=Math.max(0,heads);
 // special-rate income
 let s111A=n0(p.stcg111A),l112A=n0(p.ltcg112A),l112=n0(p.ltcgOther),vda=n0(p.vda),lot=n0(p.lottery),
  divNR=res?0:n0(p.dividends);                          // s.207(1): a non-resident's dividends, 20% of the gross amount
 let left=Math.max(0,-heads);                           // s.109(1): a house-property loss (old regime) beyond slab income comes off gains
 const off=v=>{const k=Math.min(left,v);left-=k;return v-k};
 s111A=off(s111A);l112=off(l112);l112A=off(l112A);
 let special=s111A+l112A+l112+vda+lot+divNR;
 // deductions (chapter VIA; the new Act keeps the same limits under new section numbers)
 let ded=0;const D=[];const add=(k,v)=>{v=Math.max(0,Math.round(v));if(v){ded+=v;D.push([k,v])}};
 const empNPS=Math.min(n0(p.employerNPS),(NEW?.14:.10)*n0(p.basic||p.salary));
 add('Employer NPS, 80CCD(2)',empNPS);
 if(!NEW){
  add('80C (EPF, PPF, ELSS, insurance, principal)',Math.min(n0(p.c80),150000));
  add('NPS, 80CCD(1B)',Math.min(n0(p.nps1b),50000));
  const sen=res&&age!=='<60';                            // s.2(100): a senior citizen is resident in India
  add('Health insurance, 80D (self and family)',Math.min(n0(p.d80self),sen?50000:25000));
  add('Health insurance, 80D (parents)',Math.min(n0(p.d80parents),p.parentsSenior?50000:25000));
  add('Education loan interest, 80E',n0(p.e80));
  add('Donations, 80G (eligible amount)',n0(p.g80));
  if(res)add('Disability, 80U/80DD',n0(p.u80));           // s.127, 154: residents only
  if(sen)add('Deposit interest, 80TTB',Math.min(n0(p.interestSav)+n0(p.interestFD),50000));
  else add('Savings interest, 80TTA',Math.min(n0(p.interestSav),10000));
  add('Other deductions',n0(p.otherDed));
 }
 ded=Math.min(ded,gtiNormal);                           // deductions do not reduce special-rate gains
 let normal=Math.max(0,gtiNormal-ded);
 // marginal relief needs the tax on a smaller income: leave out the highest-taxed income first (the Act does not say which)
 const drop=v=>{const k=Math.min(cut,v);cut-=k;return v-k};
 normal=drop(normal);lot=drop(lot);vda=drop(vda);s111A=drop(s111A);divNR=drop(divNR);l112=drop(l112);l112A=drop(l112A);
 special=s111A+l112A+l112+vda+lot+divNR;
 const ixGain=res&&p.ltcgIndexed!=null?Math.max(0,n0(p.ltcgIndexed)-(n0(p.ltcgOther)-l112)):null;   // what came off the gain above comes off this too
 const total=normal+special,div=res?Math.min(n0(p.dividends),normal):divNR;
 // tax on normal income
 const S=NEW?R.newSlabs:R.oldSlabs[res?age:'<60'];      // higher old-regime exemption for seniors is for residents only
 let tN=txSlabTax(normal,S);
 // s.196(2), 198(3), 197(2): a resident's unused basic exemption comes off 111A, then 112A, then other long-term gains
 const exLimit=S[0][0];let gap=res?Math.max(0,exLimit-normal):0;
 const use=v=>{const k=Math.min(gap,v);gap-=k;return v-k};
 const t111=use(s111A)*R.r111A,t112A=use(Math.max(0,l112A-R.ltcgEx))*R.r112A,ixTax=ixGain==null?Infinity:Math.max(0,ixGain-gap)*R.r112ix,at112=use(l112)*R.r112,t112=Math.min(at112,ixTax),
  tVDA=vda*R.rVDA,tLot=lot*R.rLottery,tDiv=divNR*R.rDivNR;
 const tSpecial=t111+t112A+t112+tVDA+tLot+tDiv;
 // rebate, s.156 (residents only). s.198(7): never taken from tax on 112A gains
 let reb=0;
 if(res){
  if(NEW){// s.156(2), (3): never more than the tax at slab rates. Above ₹12 lakh: all the tax, 112A included, beyond the income above ₹12 lakh
   reb=total<=R.rebNew[0]?Math.min(tN,R.rebNew[1]):Math.min(tN,Math.max(0,tN+tSpecial-(total-R.rebNew[0])))}
  else if(total<=R.rebOld[0])reb=Math.min(tN+tSpecial-t112A,R.rebOld[1])}  // s.156(1): against all other tax
 let tax=Math.max(0,tN+tSpecial-reb);
 return {regime,gross:sal+letRent+biz+oth+special,salInc,hp,gtiNormal,ded,D,normal,special,total,tN,tSpecial,t111,t112A,t112,tVDA,tLot,tDiv,div,reb,tax,hra,std,cg:s111A+l112A+l112,indexed:ixTax<at112};
}

function txSur(b,regime){/* surcharge before marginal relief. FA26 s.3(12)(b) Table Sl. 10 (new regime); First Schedule, Part III,
   Paragraph F, Table 1 Sl. 1 (old): 10% above ₹50 lakh and 15% above ₹1 crore of total income; 25% above ₹2 crore and, old
   regime only, 37% above ₹5 crore of income other than dividends and gains under s.196, 197 and 198. Tax on those dividends
   and gains never carries more than 15%; for dividends taxed at slab it is taken at the average slab rate. */
 const own=b.total-b.cg-b.div;
 const r=own>5e7&&regime!=='new'?.37:own>2e7?.25:b.total>1e7?.15:b.total>5e6?.10:0;
 const capped=b.t111+b.t112A+b.t112+b.tDiv+(b.tDiv||!b.normal?0:b.tN*Math.min(1,b.div/b.normal));
 return Math.max(0,b.tax-capped)*r+capped*Math.min(r,TAXRULES.surGainCap)}

function txCompute(p,regime){
 const R=TAXRULES,b=txBase(p,regime);let sur=txSur(b,regime);
 /* marginal relief (FA26 s.3(13); Paragraph F, Table 2): tax plus surcharge may exceed the same at the threshold by no more
    than the income above it. The thresholds are of total income, so crossing ₹2 crore of other income in a year that already
    has large gains brings no relief: that jump is in the law. */
 const row=R.sur.find(([th,r])=>b.total>th&&(regime!=='new'||r<.37));
 if(row){const at=txBase(p,regime,b.total-row[0]);
  sur=Math.max(0,Math.min(sur,at.tax+txSur(at,regime)+(b.total-row[0])-b.tax))}
 const preCess=b.tax+sur,cess=preCess*R.cess,payable=Math.round(preCess+cess);
 return {...b,sur,cess,preCess,payable,eff:b.total?payable/b.total:0};
}

function txBoth(p){const N=txCompute(p,'new'),O=txCompute(p,'old');return {N,O,best:O.payable<N.payable?'old':'new',saving:Math.abs(N.payable-O.payable)}}
function txAdvance(T,paid,o){/* advance tax for the year, s.403 to 408, 424, 425. T = tax for the year less TDS/TCS; paid = amounts
   paid in each window [by 15 Jun, 16 Jun-15 Sep, 16 Sep-15 Dec, 16 Dec-15 Mar, 16-31 Mar (optional)]; o.presumptive: presumptive
   business or profession (all by 15 Mar); o.exempt: resident aged 60+ with no business income; o.months: months after March
   until the balance is paid (default 4, July); o.gains: the part of T that is tax on capital gains, dividends and winnings, by the
   same five windows in which they arose.
   Interest is 1% a month (3 months for each of the first three instalments, 1 for March) on the shortfall rounded down to
   ₹100; none for June or September if 12% / 36% was paid. Tax on a gain, dividend or winning that arose after an instalment
   date is left out of that instalment if it is paid in full by the instalments that remain or by 31 March (s.425(4)).
   If less than 90% was paid by 31 March (s.408(3), 424): 1% a month on the unpaid tax from April until it is paid. */
 o=o||{};T=Math.max(0,Math.round(+T||0));paid=(paid||[]).map(n0);while(paid.length<5)paid.push(0);
 const r100=x=>Math.floor(Math.max(0,x)/100)*100,liable=T>=10000&&!o.exempt;
 const pct=o.presumptive?[0,0,0,1]:[.15,.45,.75,1],tol=o.presumptive?[0,0,0,1]:[.12,.36,.75,1];
 const g=[0,1,2,3,4].map(i=>n0(o.gains&&o.gains[i]));
 // tax on gains of window j, and of later windows, must be covered by what was paid from window j on (₹1 for rounding)
 const ok=g.map((_,j)=>{const sum=a=>a.slice(j).reduce((x,y)=>x+y,0);return sum(paid)+1>=Math.min(T,sum(g))});
 const due=[],plan=[],cum=[],int=[];let c=0;
 for(let i=0;i<5;i++){c+=paid[i];cum.push(c);if(i===4)break;
  let later=0,all=0;for(let j=i+1;j<5;j++){all+=g[j];if(ok[j])later+=g[j]}
  const base=Math.max(0,T-later);
  due.push(Math.round(pct[i]*base));plan.push(Math.round(pct[i]*Math.max(0,T-all)));
  int.push(liable&&pct[i]>0&&c<tol[i]*base?r100(pct[i]*base-c)*.01*(i<3?3:1):0)}
 const months=o.months==null?4:o.months,late=liable&&cum[4]<.9*T?r100(T-cum[4])*.01*months:0;
 return {T,liable,due,plan,cum,int,late,interest:Math.round(int.reduce((a,b)=>a+b,0)+late)}}
if(typeof module!=='undefined')module.exports={TAXRULES,txCompute,txBoth,txHRA,txSlabTax,txAdvance};
