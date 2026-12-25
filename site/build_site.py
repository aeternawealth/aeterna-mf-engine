"""Builds the public website into site/dist/ (standard library only, so Cloudflare Pages can run it).

    python3 site/build_site.py

- index.html: the interactive app (site/app.html) with full <head> SEO: title, description, canonical,
  share preview, structured data (organisation, website search), analytics hooks
- /mutual-funds/                      every category, with links
- /mutual-funds/<category>/            category page: what SEBI requires, all funds (Regular and Direct), FAQ
- /mutual-funds/<category>/<fund>/     one page per fund plan (1,687): rating, returns vs index, risk, holdings
- sitemap.xml, robots.txt, llms.txt, llms-full.txt, data/funds.csv, 404.html, assets/site.css, og.png
- data/*.json copied for the app

Until launch (site/LAUNCHED absent) every page carries noindex and robots.txt disallows everything, so the
*.pages.dev preview stays out of search results. Analytics IDs live in site/site_config.json.
"""
import csv
import html
import json
import sys
import re
import shutil
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import illustrations as ILL   # line illustrations and the page texture

S = Path(__file__).resolve().parent
DIST = S / "dist"
SITE = "https://aeternawealth.com"
CFG = json.loads((S / "site_config.json").read_text()) if (S / "site_config.json").exists() else {}
LAUNCHED = (S / "LAUNCHED").exists()
SOCIAL = CFG.get("social", [])
def aum_label(f):
    """'AUM on 30 Oct 2026' (AMFI month end) or 'Average AUM, Jul–Sep 2026' (quarterly fallback)."""
    a = str(f.get("aum_asof") or "")
    if not a or a == "nan":
        return "AUM"
    return f"Average AUM, {a.replace(' average', '')}" if "average" in a else f"AUM on {a}"


INDEXNOW_KEY = "8f3c2a9e5b7d41c6a0e4f9b2d6c8a1e3"   # public by design: IndexNow verifies ownership by fetching /<key>.txt
ORG = {
    "name": "Aeterna Wealth Private Limited", "brand": "Aeterna Wealth", "arn": "ARN-317889",
    "phone": "+91-85959-93600", "email": "contact@aeternawealth.com",
    "street": "B-5/7, 2nd Floor, Safdarjung Enclave, Africa Avenue Marg", "city": "New Delhi", "pin": "110029",
}
CAT_INFO = {   # what SEBI's categorisation (Oct 2017 circular, multi cap revised 2020) requires
    "Large Cap": "invest at least 80% in large-cap stocks (the 100 largest listed companies by market value)",
    "Mid Cap": "invest at least 65% in mid-cap stocks (companies ranked 101 to 250 by market value)",
    "Small Cap": "invest at least 65% in small-cap stocks (companies ranked 251 and below)",
    "Large & Mid Cap": "invest at least 35% each in large-cap and mid-cap stocks",
    "Multi Cap": "invest at least 25% each in large-cap, mid-cap and small-cap stocks",
    "Flexi Cap": "invest at least 65% in equities, across large, mid and small caps in any mix",
    "Focused": "hold at most 30 stocks, with at least 65% in equities",
    "ELSS": "invest at least 80% in equities, with a three-year lock-in and a tax deduction under the old tax regime",
    "Value / Contra": "follow a value or contrarian strategy, with at least 65% in equities",
    "Dividend Yield": "invest at least 65% in dividend-yielding stocks",
    "Sectoral/Thematic": "invest at least 80% in one sector or theme, such as banking, technology or infrastructure",
    "Index Fund": "track an index such as the Nifty 50 as closely and cheaply as possible",
    "Arbitrage": "invest at least 65% in equities hedged with derivatives, earning the price gap between the cash and futures markets",
    "Aggressive Hybrid": "invest 65% to 80% in equities and the rest in debt",
    "Balanced Advantage": "move between equity and debt as they see fit (dynamic asset allocation), often hedging part of their equity",
    "Equity Savings": "invest at least 65% in equities, much of it hedged with arbitrage, at least 10% in debt",
    "Multi Asset Allocation": "invest at least 10% in each of three asset classes, usually equity, debt and gold",
    "Balanced Hybrid": "invest 40% to 60% in equities and the rest in debt, without arbitrage",
    "Conservative Hybrid": "invest 10% to 25% in equities and 75% to 90% in debt",
    "Overnight": "lend only overnight, in securities maturing the next business day",
    "Liquid": "hold debt and money market securities maturing within about three months",
    "Money Market": "hold money market instruments (treasury bills, certificates of deposit, commercial paper) maturing within a year",
    "Ultra Short Term": "keep the portfolio's duration short, roughly three to six months",
    "Ultra Short to Short Term": "keep the portfolio's duration between ultra short and short, roughly six months to a year (formerly low duration funds)",
    "Short Term": "keep the portfolio's duration at roughly one to three years",
    "Medium Term": "keep the portfolio's duration at roughly three to four years",
    "Medium to Long Term": "keep the portfolio's duration at roughly four to seven years",
    "Long Term": "keep the portfolio's duration above about seven years",
    "Dynamic Term": "change the portfolio's duration freely as their view on interest rates changes",
    "Corporate Bond": "invest at least 80% in the highest-rated corporate bonds (AA+ and above)",
    "Credit Risk": "invest at least 65% in bonds rated below the highest grades, for extra yield",
    "Banking & PSU": "invest at least 80% in bonds of banks, public sector undertakings and public financial institutions",
    "Gilt": "invest at least 80% in government securities, which carry no credit risk",
    "Gilt 10-Year Constant Maturity": "invest at least 80% in government securities, keeping the portfolio's duration near ten years",
    "Floating Rate": "invest mostly in bonds whose interest rate resets with market rates",
    "Debt Sectoral": "lend mainly to one sector, such as financial services (a category new in 2026)",
}
CAT_GUIDES = {   # investor guides (site/learn_pages.py) linked from each category page
    "ELSS": [("elss-tax-saving-mutual-funds", "ELSS: the tax saving and the lock-in"), ("/calculators/income-tax-old-vs-new/", "Old vs new regime: what ELSS saves you"), ("capital-gains-tax-on-mutual-funds", "Tax on fund gains")],
    "Flexi Cap": [("flexi-cap-vs-multi-cap", "Flexi cap vs multi cap"), ("how-many-mutual-funds-should-i-own", "How many funds to own")],
    "Multi Cap": [("flexi-cap-vs-multi-cap", "Flexi cap vs multi cap"), ("how-many-mutual-funds-should-i-own", "How many funds to own")],
    "Large Cap": [("index-funds-vs-active-funds", "Index funds vs active funds"), ("mutual-fund-portfolio-overlap", "Fund overlap")],
    "Index Fund": [("index-funds-vs-active-funds", "Index funds vs active funds")],
    "Mid Cap": [("how-to-choose-a-mutual-fund", "How to choose a fund"), ("when-to-sell-a-mutual-fund", "When to sell a fund")],
    "Small Cap": [("how-to-choose-a-mutual-fund", "How to choose a fund"), ("when-to-sell-a-mutual-fund", "When to sell a fund")],
    "Large & Mid Cap": [("how-to-choose-a-mutual-fund", "How to choose a fund"), ("mutual-fund-portfolio-overlap", "Fund overlap")],
    "Focused": [("how-many-mutual-funds-should-i-own", "How many funds to own")],
    "Value / Contra": [("how-to-choose-a-mutual-fund", "How to choose a fund")],
    "Arbitrage": [("mutual-fund-exit-load", "Exit loads explained"), ("capital-gains-tax-on-mutual-funds", "Tax on fund gains")],
    "Liquid": [("mutual-fund-exit-load", "Exit loads explained")],
}
CAT_PITCH = {   # what the category is for, in plain words
    "Large Cap": "The steadiest part of an equity portfolio: India's 100 largest companies. Beating the index here is hard, which is exactly why a fund's record against the Nifty 100 matters most: the funds that have beaten it consistently stand out.",
    "Mid Cap": "Companies ranked 101 to 250: more room to grow than large caps, and deeper falls along the way. Suits money you will not need for seven years or more. Funds differ widely here, so the choice of fund matters more than in large caps.",
    "Small Cap": "India's smaller listed companies: the highest long-run return potential and the sharpest falls; drops of 30 to 50% have happened. Best built up slowly, for ten-year money, in a fund that can still buy and sell its stocks easily.",
    "Large & Mid Cap": "At least 35% each in large and mid caps: a middle path between the stability of large companies and the growth of mid-sized ones.",
    "Multi Cap": "At least 25% each in large, mid and small caps, so the fund cannot drift into one size of company. A ready-made spread across the market.",
    "Flexi Cap": "The manager can move freely between large, mid and small companies. One good flexi cap fund can be the core of an equity portfolio; the risk is a manager whose style drifts with fashion.",
    "Focused": "At most 30 stocks: high conviction, so results depend heavily on the manager's picks, for better and worse.",
    "ELSS": "Tax-saving equity funds. The three-year lock-in also helps: it is hard to panic-sell in a fall.",
    "Value / Contra": "Funds that buy out-of-favour companies. They can lag for years and then catch up quickly, so they reward patience.",
    "Dividend Yield": "Mostly companies that pay high dividends, which has often made them steadier in falls.",
    "Sectoral/Thematic": "One sector or theme, such as banking, pharma or technology. These show the widest spread of results of any category: a theme can lag for years. Most investors keep them to a small slice.",
    "Index Fund": "Funds that follow an index at low cost. Between funds on the same index, the choice comes down to cost and how closely each one tracks it.",
    "Aggressive Hybrid": "Mostly equity with a debt cushion: a gentler ride than a pure equity fund for five-year-plus money, rebalanced for you. Taxed as equity.",
    "Balanced Advantage": "The fund decides how much equity to hold, buying more when markets are cheap and less when they are expensive. The test is whether it really falls less than the market, which is what we measure.",
    "Equity Savings": "A little equity, a lot of arbitrage and some debt: modest returns with small swings, taxed as equity. Often a better fit than an FD for three-year money in the higher tax slabs.",
    "Multi Asset Allocation": "Equity, debt and gold in one fund, rebalanced for you. Gold tends to rise when equities fall, which steadies the ride. Most of these funds are young, so many are not rated yet.",
    "Balanced Hybrid": "Equity and debt in roughly equal parts, without arbitrage. Only a few funds exist in this category.",
    "Conservative Hybrid": "Mostly debt with a small equity kicker, for investors who want a little more than a debt fund and can accept small falls. Taxed like a debt fund, at your slab rate.",
    "Overnight": "The safest place to park money for a few days: almost no interest-rate or credit risk, and returns close to the RBI's overnight rate. Funds differ mainly in cost.",
    "Liquid": "Where most people keep their emergency fund and short-term cash: returns close to short-term rates, withdrawals usually the next working day. Funds differ in cost and in how careful they are with credit.",
    "Money Market": "A step up from liquid funds for money needed in three months to a year, with slightly higher returns and still very small swings.",
    "Ultra Short Term": "For money needed in three to twelve months. A little more return than a liquid fund; a fund that reaches for yield with weaker bonds can stumble, which is what our credit check looks for.",
    "Ultra Short to Short Term": "For money needed in six months to about a year and a half: still steady, with slightly more interest-rate risk than ultra short funds.",
    "Short Term": "For money needed in one to three years. Rate rises cause small dips; most of the return comes from the interest earned.",
    "Medium Term": "Three-to-four-year duration: more swing when interest rates move. Suits money needed in three years or more.",
    "Medium to Long Term": "Four-to-seven-year duration: noticeable gains when rates fall and dips when they rise.",
    "Long Term": "Long bonds: the most sensitive to interest rates. A bet on rates falling as much as a place to hold money.",
    "Dynamic Term": "The manager decides the duration. Results depend on calling interest rates right, so the spread between funds is wide.",
    "Corporate Bond": "High-quality company bonds: a little more than gilts, with low credit risk. A common core holding for money needed in two years or more.",
    "Credit Risk": "Bonds of lower-rated companies for extra yield. Defaults have hit these funds before; we flag any fund whose NAV has had a sharp one-day fall well below its category, with the date. Most investors keep them small, if at all.",
    "Banking & PSU": "Bonds of banks and government-owned companies: high quality and steady, similar to corporate bond funds.",
    "Gilt": "Government bonds: no credit risk, but prices move with interest rates, sometimes sharply.",
    "Gilt 10-Year Constant Maturity": "Government bonds held near a ten-year duration: a pure interest-rate fund with no credit risk.",
    "Floating Rate": "Bonds whose interest resets with market rates, which softens the impact of rate rises.",
    "Debt Sectoral": "Debt from one sector, such as financial services. A new category, so most funds are too young to rate.",
    "Arbitrage": "A low-risk place to park money for a few months or more. Each stock bought is matched by a futures sale, so returns track short-term interest rates rather than the stock market. Before tax they usually earn a little less than liquid funds; they are taxed as equity, so after tax they often come out ahead for investors in the higher slabs.",
}
ASSET_CLASSES = [   # the three master categories, in site order
    ("Equity", "Funds that own shares: the long-term growth part of a portfolio."),
    ("Hybrid", "Funds that mix equity, debt and gold, or hedge their equity: from aggressive hybrid to arbitrage. Each is measured against a composite of the Nifty 50 and bond or liquid funds in its own proportions."),
    ("Debt", "Funds that lend: from overnight and liquid funds to corporate bond, gilt and credit risk funds. There is no free debt index, so each fund is measured against the median fund of its own category, with a check for any sharp one-day fall well below its category."),
]
HYBRID_CATS = {"Arbitrage", "Aggressive Hybrid", "Balanced Advantage", "Equity Savings", "Multi Asset Allocation", "Balanced Hybrid", "Conservative Hybrid"}
DEBT_CATS = set(['Overnight', 'Liquid', 'Money Market', 'Ultra Short Term', 'Ultra Short to Short Term', 'Short Term', 'Medium Term', 'Medium to Long Term', 'Long Term', 'Dynamic Term', 'Corporate Bond', 'Credit Risk', 'Banking & PSU', 'Gilt', 'Gilt 10-Year Constant Maturity', 'Floating Rate', 'Debt Sectoral'])
def asset_class(c):
    return "Hybrid" if c in HYBRID_CATS else "Debt" if c in DEBT_CATS else "Equity"
# tax assumptions for the after-tax comparison with liquid funds (same as engine/config.py)
TAX_SLAB_TOP, TAX_EQUITY_LTCG = 0.312, 0.13
TAX_TEXT = {"equity": "Taxed as an equity fund: gains on units held over a year at 12.5% beyond ₹1.25 lakh a year; within a year, 20%.",
            "other": "Taxed as a non-equity, non-debt fund: gains on units held over two years at 12.5%; within two years, at your slab rate.",
            "debt": "Taxed at your income-tax slab rate on all gains, however long you hold (more than 65% of the fund is in debt)."}

RET_RANK = {}   # (code, period) -> (rank by return over the index, funds ranked)
RH = {}   # rating history per scheme code, from outputs/latest/rating_history.json (written by the monthly run)
RH_JS = r"""function rhDraw(el){const H=JSON.parse(el.dataset.h),T=['A+','A','B','C','Unrated'],Y={'A+':26,'A':62,'B':98,'C':134,'Unrated':168},CL={'A+':'var(--t-ap)','A':'var(--t-a)','B':'var(--t-b)','C':'var(--t-c)','Unrated':'var(--t-u)'};
 const W=el.clientWidth<560?420:760,L=W<500?66:70,R=14,n=H.length,x=i=>L+(n>1?i/(n-1):.5)*(W-L-R),mo=m=>{const[a,b]=m.split('-');return new Date(+a,+b-1,1).toLocaleDateString('en-IN',{month:'short',year:'2-digit'})};
 let d='';H.forEach((h,i)=>{d+=(i?`H${x(i).toFixed(1)}V${Y[h[1]]}`:`M${x(0).toFixed(1)} ${Y[h[1]]}`)});
 const ticks=[0,Math.round((n-1)/2),n-1].filter((v,i,a)=>a.indexOf(v)===i);
 el.innerHTML=`<svg viewBox="0 0 ${W} 196" role="img" aria-label="Rating each month, ${mo(H[0][0])} to ${mo(H[n-1][0])}">${T.map(t=>`<line x1="${L}" x2="${W-R}" y1="${Y[t]}" y2="${Y[t]}" stroke="var(--rule)"/><text x="${L-8}" y="${Y[t]+4}" text-anchor="end" font-size="12.5" font-family="IBM Plex Mono,monospace" fill="var(--ink-3)">${t}</text>`).join('')}
 ${H.map((h,i)=>h[6]==='after a fall'?`<rect x="${(x(i)-(W-L-R)/Math.max(1,n-1)/2).toFixed(1)}" y="12" width="${((W-L-R)/Math.max(1,n-1)).toFixed(1)}" height="166" fill="var(--brass)" opacity=".18"/>`:'').join('')}
 <path class="rh-line" pathLength="1" d="${d}" fill="none" stroke="var(--teal)" stroke-width="2" stroke-linejoin="round"/>
 ${H.map((h,i)=>`<circle class="rh-dot${h[5]?' ch':''}" cx="${x(i).toFixed(1)}" cy="${Y[h[1]]}" r="${h[5]?6:4}" fill="${CL[h[1]]}" stroke="var(--surface)" stroke-width="1.5" style="--d:${300+i*25}ms"/>`).join('')}
 ${ticks.map(i=>`<text x="${x(i)}" y="190" text-anchor="${i===0?'start':i===n-1?'end':'middle'}" font-size="12" font-family="IBM Plex Mono,monospace" fill="var(--ink-3)">${mo(H[i][0])}</text>`).join('')}
 <line id="rhG" y1="14" y2="176" stroke="var(--ink-3)" stroke-dasharray="3 3" visibility="hidden"/><rect id="rhHit" x="${L-10}" y="0" width="${W-L-R+20}" height="196" fill="transparent"/></svg><div class="rh-tip" id="rhTip" aria-live="polite"></div>`;
 const tip=document.getElementById('rhTip'),g=document.getElementById('rhG'),hit=document.getElementById('rhHit');
 if(H.some(h=>h[6]==='after a fall'))el.insertAdjacentHTML('beforeend','<p class="muted" style="font-size:12.5px;margin-top:6px;display:flex;gap:8px;align-items:center"><span style="display:inline-block;width:14px;height:12px;background:var(--brass);opacity:.35;border-radius:2px"></span>Shaded months: after-a-fall mode. The category\'s index was below its 200-day average, so half the score came from the after-a-fall criteria.</p>');
 const show=i=>{const h=H[i];tip.innerHTML=`<b>${mo(h[0])}</b> <span class="tier-dot" style="background:${CL[h[1]]}"></span>${h[1]==='Unrated'?'Not rated':'Rated '+h[1]+' ('+({'A+':'Leading','A':'Strong','B':'In line','C':'Lagging','Watch':'Under review'}[h[1]]||'')+')'}${h[2]?(h[3]>1?` · ${h[2]} of ${h[3]} in its group`:' · no peers in its group'):''}${h[6]==='after a fall'?' · after-a-fall mode':''}${h[5]?`<span class="rh-why">${h[5]}</span>`:''}`;g.setAttribute('x1',x(i));g.setAttribute('x2',x(i));g.setAttribute('visibility','visible')};
 const at=e=>{const r=hit.getBoundingClientRect();return Math.max(0,Math.min(n-1,Math.round(((e.clientX-r.left)/r.width*(W-L-R+20)-10)/(W-L-R)*(n-1))))};
 hit.addEventListener('pointermove',e=>show(at(e)));hit.addEventListener('pointerdown',e=>show(at(e)));
 let last=-1;H.forEach((h,i)=>{if(h[5])last=i});show(last>=0?last:n-1);g.setAttribute('visibility','hidden')}
document.querySelectorAll('.rh-chart').forEach(rhDraw);"""
EQUITY_ACTIVE = {"Large Cap", "Large & Mid Cap", "Mid Cap", "Small Cap", "Flexi Cap", "Multi Cap", "Focused", "ELSS", "Value / Contra", "Dividend Yield", "Sectoral/Thematic"}
REVIEW_FLAGS = {"mandate_breach": "its portfolio is outside SEBI's limits for the category"}


PC_HTML = r"""<section class="band"><div class="wrap" style="max-width:860px">
<p class="eyebrow">Portfolio check</p><h1>How do your funds rate?</h1>
<p class="lede" style="margin-top:12px">Add the mutual funds you hold. You'll see each one's rating against its category, what our review rule says about it, and where your funds overlap. Nothing you enter leaves your browser.</p>
<div class="card" style="margin-top:22px;position:relative">
 <label for="pcq" style="font-weight:600">Add a fund</label>
 <input id="pcq" type="search" autocomplete="off" placeholder="Type a fund name, e.g. Parag Parikh Flexi" style="width:100%;margin-top:8px;padding:12px 14px;font:inherit;border:1px solid var(--rule);border-radius:8px;background:var(--bg);color:var(--ink)">
 <div id="pcs" role="listbox" style="display:grid;gap:2px;margin-top:6px"></div>
</div>
<div id="pcsum" style="margin-top:22px"></div>
<div id="pclist" style="display:grid;gap:10px;margin-top:12px"></div>
<div id="pcnotes" style="margin-top:16px"></div>
<div class="card" style="margin-top:22px"><b>Want us to go through it with you?</b><p class="muted" style="margin-top:6px">A portfolio review covers costs, overlap, tax on any switch and whether each fund still fits your plan.</p>
<p style="margin-top:12px"><a class="btn primary" id="pcwa" href="https://wa.me/918595993600" target="_blank" rel="noopener">Send my list for a review on WhatsApp</a> <a class="btn" href="/method/">How ratings work</a></p></div>
<p class="muted" style="font-size:12.5px;margin-top:18px">Ratings describe each fund's past record against its category, not a forecast, and are not a recommendation to buy or sell. Aeterna Wealth is an AMFI-registered mutual fund distributor (ARN-317889). Mutual fund investments are subject to market risks; read all scheme-related documents carefully.</p>
</div></section>
<script>
(function(){
var W={"A+":"Leading","A":"Strong","B":"In line","C":"Lagging","Watch":"Under review","Unrated":"Not yet rated"},
 CL={"A+":"t-ap","A":"t-a","B":"t-b","C":"t-c"},D=[],sel=[],K="aw_pc";
function esc(x){return String(x).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function save(){try{localStorage.setItem(K,JSON.stringify(sel))}catch(e){}}
function rv(t,mb){if(t==="A+")return["In the A+ group","New money in this category goes to A+ funds."];
 if(t==="A")return["Keep","Rated A: if you hold it, it stays."];
 if(t==="B"||t==="C")return["Review due after 12 months below A",mb?"Its portfolio has been outside SEBI's limits for its category.":"We look at it once it has been below A for 12 months, when the exit load has ended in almost every equity fund, and weigh the tax first."];
 if(t==="Watch")return["Under review","Something changed at the fund (for example a manager or a merger)."];
 return["Not rated yet","Less than 3 years of history."]}
function draw(){
 var F=sel.map(function(c){return D.find(function(d){return d[0]===c})}).filter(Boolean),cnt={};
 F.forEach(function(d){cnt[d[5]]=(cnt[d[5]]||0)+1});
 document.getElementById("pcsum").innerHTML=F.length?'<h2 style="font-size:24px">Your '+F.length+' fund'+(F.length>1?'s':'')+'</h2><p style="margin-top:6px;font-size:16px">'+["A+","A","B","C","Watch","Unrated"].filter(function(t){return cnt[t]}).map(function(t){return'<b>'+cnt[t]+'</b> '+W[t]}).join(' · ')+'</p>':'<p class="muted">Add funds above to see how they rate.</p>';
 document.getElementById("pclist").innerHTML=F.map(function(d){var r=rv(d[5],d[9]);
  return'<div class="card" style="display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:start"><span class="tier '+(CL[d[5]]||"t-u")+'">'+esc(d[5]==="Unrated"?"–":d[5])+'</span><div style="min-width:0"><a href="'+esc(d[8])+'" style="font-weight:600">'+esc(d[1])+'</a><div class="muted" style="font-size:13px">'+esc(d[2])+' · '+esc(d[3])+(d[6]?' · '+d[6]+' of '+d[7]+' in its group':'')+'</div><div style="font-size:14px;margin-top:4px"><b>'+esc(W[d[5]]||"")+'.</b> '+esc(r[0])+'. '+esc(r[1])+'</div></div><button type="button" data-rm="'+d[0]+'" aria-label="Remove '+esc(d[1])+'" style="background:none;border:0;color:var(--ink-2);font:13px var(--f-body);text-decoration:underline;cursor:pointer;padding:4px">Remove</button></div>'}).join("");
 var n=[],byA={},byC={};F.forEach(function(d){(byA[d[4]]=byA[d[4]]||[]).push(d);if(d[3]!=="Index Fund")(byC[d[3]]=byC[d[3]]||[]).push(d)});
 Object.keys(byA).forEach(function(a){if(byA[a].length>=3)n.push(byA[a].length+" funds from "+esc(a.replace(/ Mutual Fund$/,""))+": one investment team often holds many of the same stocks across its funds, so these may overlap more than their number suggests.")});
 Object.keys(byC).forEach(function(c){if(byC[c].length>=2)n.push(byC[c].length+" funds in "+esc(c)+": funds in one category follow the same index and SEBI rules, so they tend to move together.")});
 if(F.some(function(d){return d[2]==="Regular"}))n.push("Regular plans include a distributor's service, paid out of the plan's expense ratio. Each fund page shows both plans.");
 var wa=document.getElementById("pcwa");if(wa)wa.href="https://wa.me/918595993600?text="+encodeURIComponent("Hello Aeterna, please review my funds:\n"+(F.length?F.map(function(d){return"- "+d[1]+" ("+d[2]+")"}).join("\n"):"(I'll share them on chat)"));
 document.getElementById("pcnotes").innerHTML=n.length?'<div class="card"><b>Worth knowing</b><ul style="margin:8px 0 0;padding-left:20px;display:grid;gap:6px">'+n.map(function(x){return"<li>"+x+"</li>"}).join("")+'</ul></div>':"";
 [].forEach.call(document.querySelectorAll("[data-rm]"),function(b){b.onclick=function(){sel=sel.filter(function(c){return c!==+b.dataset.rm});save();draw()}})}
var q=document.getElementById("pcq"),box=document.getElementById("pcs");
q.addEventListener("input",function(){var t=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);if(!t.length||!D.length){box.innerHTML="";return}
 var ph=t.filter(function(w){return["regular","direct"].indexOf(w)<0}).join(" ");
 var m=D.filter(function(d){var s=(d[1]+" "+d[2]).toLowerCase();return t.every(function(w){return s.indexOf(w)>=0})})
  .map(function(d){var n=d[1].toLowerCase().replace(/&/g,"and");return[(n.indexOf(ph.replace(/&/g,"and"))>=0?0:1),n.length,d]})
  .sort(function(a,b){return a[0]-b[0]||a[1]-b[1]}).map(function(x){return x[2]}).slice(0,8);
 box.innerHTML=m.map(function(d){return'<button type="button" class="btn" style="justify-content:space-between;text-align:left;width:100%" data-add="'+d[0]+'"><span>'+esc(d[1])+' <span class="muted" style="font-size:12.5px">'+esc(d[2])+'</span></span><span class="tier '+(CL[d[5]]||"t-u")+'">'+esc(d[5]==="Unrated"?"–":d[5])+'</span></button>'}).join("")||'<p class="muted" style="font-size:13.5px">No fund matches.</p>';
 [].forEach.call(box.querySelectorAll("[data-add]"),function(b){b.onclick=function(){var c=+b.dataset.add;if(sel.indexOf(c)<0)sel.push(c);save();q.value="";box.innerHTML="";draw();q.focus()}})});
try{sel=JSON.parse(localStorage.getItem(K)||"[]")||[]}catch(e){sel=[]}
fetch("/data/check.json").then(function(r){return r.json()}).then(function(x){D=x;draw()}).catch(function(){document.getElementById("pcsum").innerHTML='<p class="muted">The fund list did not load. Refresh the page to try again.</p>'});
draw()})();
</script>"""


def review_status(f, hist):
    """Where an active equity fund stands under the review rule (Method page, 'How we use the ratings')."""
    if f.get("category") not in EQUITY_ACTIVE:
        return ""
    t, elss = f.get("tier"), f.get("category") == "ELSS"
    wait = "its 3-year lock-in ends" if elss else "you have held it for 12 months"
    flags = [x for x in str(f.get("flags") or "").split(",") if x.strip()]
    hit = [REVIEW_FLAGS[x.strip()] for x in flags if x.strip() in REVIEW_FLAGS]
    below = 0
    for h in reversed(hist or []):
        if h[1] in ("B", "C"): below += 1
        else: break
    since = ""
    if below and hist:
        m = hist[len(hist) - below][0]
        since = f" since {date(int(m[:4]), int(m[5:7]), 1).strftime('%b %Y')} ({below} month{'s' if below > 1 else ''})"
    if hit:
        state, cls, txt = "Review now", "rv-now", f"A red flag brings a review at any time: {'; '.join(hit)}."
    elif t == "A+":
        state, cls, txt = "In the A+ group", "rv-ap", "A score of 75 or more out of 100 against its peer group: the group new money in this category goes to under our review rule."
    elif t == "A":
        state, cls, txt = "Keep", "rv-a", "Rated A: if you hold it, it stays. New money in this category goes to A+ funds."
    elif t in ("B", "C"):
        state, cls, txt = "Review due", "rv-due", (f"Rated {t}{since}. Below A, a fund comes up for review once {wait}"
                                                   + ("" if elss else ", when the exit load has ended in almost every equity fund") + ". We weigh the tax on the gain before replacing it.")
    elif f.get("gate") and "stale" in str(f.get("gate")):
        state, cls, txt = "Review now", "rv-now", "Its NAV has stopped updating: the scheme may have merged or closed."
    else:
        state, cls, txt = "Not rated yet", "rv-new", "Too little history for a rating (3 years), so there is no review signal yet."
    return (f'<div class="card rv {cls}" style="margin-top:16px"><div class="rv-h"><span class="rv-dot"></span><b>Review status: {state}</b></div>'
            f'<p>{txt}</p><p class="muted" style="font-size:12.5px;margin-top:6px">How we use our ratings in client reviews; not a recommendation to buy or sell. Exit loads and tax depend on when you bought, so talk to us before you switch.</p>'
            f'<p style="margin-top:10px"><a href="/method/" class="rv-how">How the review rule works</a></p></div>')


TIER_WORD = {"A+": "A+ (a score of 75 or more)", "A": "A (65 or more)", "B": "B (middle of the peer group)", "C": "C (bottom 30%)"}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower().replace("&", " and ")).strip("-")


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def pct(v, d=1):
    if v is None:
        return "–"
    return f"{0:.{d}f}%" if round(v * 100, d) == 0 else f"{v * 100:.{d}f}%"


def spct(v, d=1):
    if v is None:
        return "–"
    if round(v * 100, d) == 0:          # no "-0.0%" or "+0.0%"
        return f"{0:.{d}f}%"
    return f"{'+' if v > 0 else ''}{v * 100:.{d}f}%"


def num(v, d=2):
    return "–" if v is None else f"{v:.{d}f}"


def cr(v):
    if v is None:
        return "–"
    n = f"{round(v):,}"
    # Indian grouping: 1,10,925
    s = str(round(v))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        n = head + "," + tail
    return f"₹{n} cr"


def inr2(v):
    """₹ with Indian digit grouping and 2 decimals: 2,045.56 / 1,10,925.00"""
    if v is None:
        return "–"
    whole, frac = f"{v:.2f}".split(".")
    if len(whole) > 3:
        whole = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", whole[:-3]) + "," + whole[-3:]
    return f"₹{whole}.{frac}"


def iname(b):
    """NIFTY MIDCAP 150 -> Nifty Midcap 150 (keeps short acronyms like PSU, IT, MNC)."""
    if not b:
        return b
    return " ".join(w if (len(w) <= 3 and w.isalpha() and w not in ("TOP",)) or any(ch.isdigit() for ch in w) else w.capitalize() for w in str(b).split())


def dmy(v):
    if not v:
        return "–"
    try:
        y, m, d_ = map(int, str(v)[:10].split("-"))
        return date(y, m, d_).strftime("%-d %b %Y")
    except Exception:
        return str(v)


def mon(v):
    try:
        y, m = map(int, str(v).split("-")[:2])
        return date(y, m, 1).strftime("%B %Y")
    except Exception:
        return str(v or "–")


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"


ORG_LD = {
    "@context": "https://schema.org", "@type": "FinancialService", "@id": SITE + "/#org",
    "name": ORG["brand"], "legalName": ORG["name"], "alternateName": [ORG["name"], "aeternawealth.com"],
    "url": SITE + "/", "logo": SITE + "/icon-512.png", "image": SITE + "/og.png",
    "identifier": {"@type": "PropertyValue", "propertyID": "AMFI ARN (mutual fund distributor registration)", "value": ORG["arn"]},
    "telephone": ORG["phone"], "email": ORG["email"],
    "description": "AMFI-registered mutual fund distributor (ARN-317889) in Delhi. Rates every Indian mutual fund on its track record "
                   "against its own index and peers, and offers a free portfolio review. Also arranges PMS, AIFs and bonds for families across India.",
    "address": {"@type": "PostalAddress", "streetAddress": ORG["street"], "addressLocality": ORG["city"],
                "postalCode": ORG["pin"], "addressRegion": "Delhi", "addressCountry": "IN"},
    "areaServed": {"@type": "Country", "name": "India"},
    "founder": [{"@type": "Person", "name": "Harshit Aggarwal", "honorificPrefix": "CA", "jobTitle": "Chartered Accountant", "sameAs": ["https://www.linkedin.com/in/harshit-aggarwal/"]},
                {"@type": "Person", "name": "Shantnu Singh Sangwan", "honorificPrefix": "Adv.", "jobTitle": "Advocate", "sameAs": ["https://www.linkedin.com/in/shantnusangwan/"]}],
    "sameAs": SOCIAL,
    "founder": [dict({"@type": "Person", "name": t["name"], "sameAs": [t["linkedin"]]}, **({"jobTitle": t["role"]} if t.get("role") else {}))
                for t in CFG.get("team", [])],
    "publishingPrinciples": SITE + "/editorial-policy/",
    "knowsAbout": ["Mutual funds", "Portfolio management services", "Alternative investment funds", "Bonds",
                   "Unlisted shares", "Tax planning"],
}


def analytics_head():
    out = ""
    if CFG.get("cloudflare_beacon_token"):   # cookieless; no consent needed
        out += ("<script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
                f"data-cf-beacon='{{\"token\": \"{e(CFG['cloudflare_beacon_token'])}\"}}'></script>")
    if CFG.get("ga4_id"):   # Google Analytics 4, standard tag (disclosed in the privacy notice; no cookie banner)
        gid = json.dumps(CFG["ga4_id"])
        # only on the real domain: staging and preview visits stay out of the numbers
        out += ("<script>(function(){if(!/(^|\\.)aeternawealth\\.com$/.test(location.hostname))return;"
                f"var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id='+{gid};document.head.appendChild(s);"
                "window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};"
                f"gtag('js',new Date());gtag('config',{gid});"
                # the actions that matter for the business, sent as events (mark them as key events in GA)
                "var K=function(n,p){try{gtag('event',n,p||{})}catch(e){}};"
                "document.addEventListener('click',function(ev){var a=ev.target.closest&&ev.target.closest('a[href]');if(!a)return;var h=a.getAttribute('href')||'';"
                "if(/wa\\.me|whatsapp/i.test(h))K('whatsapp_click',{page:location.pathname});"
                "else if(/^tel:/i.test(h))K('phone_click',{page:location.pathname});"
                "else if(/^mailto:/i.test(h))K('email_click',{page:location.pathname});"
                "else if(/\\/invest\\/portfolio-review\\//.test(h))K('review_click',{page:location.pathname});"
                "else if(/\\/portfolio-check\\//.test(h))K('portfolio_check_click',{page:location.pathname});"
                "else if(/centricity/i.test(h))K('client_login_click',{});},true);"
                "document.addEventListener('submit',function(ev){K('generate_lead',{form:(ev.target&&ev.target.id)||'form',page:location.pathname})},true)"
                "})();</script>")
    return out


FAVICON = ('<link rel="icon" href="/favicon-96.png" type="image/png" sizes="96x96">'   # Google: square PNG, a multiple of 48px
           '<link rel="icon" href="/favicon-48.png" type="image/png" sizes="48x48"><link rel="icon" href="/favicon-144.png" type="image/png" sizes="144x144">'
           '<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" href="/favicon.svg" type="image/svg+xml">'
           '<link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192">'
           '<link rel="apple-touch-icon" href="/apple-touch-icon.png">')


def search_name(name):
    """'ICICI Prudential Large Cap Fund (erstwhile Bluechip Fund)' -> 'ICICI Prudential Large Cap Fund (formerly Bluechip)':
    people still search old fund names, so the old name stays in the title in a short form"""
    m = re.match(r"\s*(.+?)\s*\(\s*(?:erstwhile|formerly(?:\s+know[n]?\s+as)?)\s+(.+?)\)?\s*$", name, re.I)   # AMFI names: 'Know as', unclosed brackets
    if not m:
        return name
    new, old = m.group(1), m.group(2).strip()
    if old.count("(") > old.count(")"):
        old += ")"
    brand = new.split()[0].lower()
    old = re.sub(r"\b(fund|scheme)\b", "", old, flags=re.I)
    old = " ".join(w for w in old.split() if w.lower() != brand)
    return f"{new} (formerly {old.strip()})"


def fit_title(t, n=65):
    """Search results show about 60-65 characters: drop the brand suffix first, then trim long fund names."""
    if len(t) <= n:
        return t
    t2 = t.replace(" | Aeterna Wealth insights", "").replace(" | Aeterna Wealth", "")
    if len(t2) <= n:
        return t2
    for long, short in ((": NAV, returns, rating & review", ": NAV, returns, rating"), (": NAV, returns, rating", ": NAV, returns"),
                        (" Direct Growth:", " Direct:"), (" Regular Growth:", " Regular:"), (": NAV, returns, rating, holdings", ": NAV, returns, rating"), (": returns, risk, cost and overlap", ": returns, cost, overlap"),
                        (": ratings, returns and costs", ": ratings and returns"), (" compared: tracking error, expense ratio", " compared")):
        if long in t2:
            t2 = t2.replace(long, short)
            if len(t2) <= n:
                return t2
    return t2      # an old fund name always stays: Google matches the full title even where it shortens the display


def fit_desc(d, n=158):
    """Descriptions over ~160 characters are cut by search engines: end at a full sentence, else a word."""
    if len(d) <= n:
        return d
    cut = d[:n]
    dot = cut.rfind(". ")
    if dot > 90:
        return cut[:dot + 1]
    return cut[:cut.rfind(" ")].rstrip(",;:") + "…"


THEME_JS = ('<meta name="theme-color" content="#f6f8f7"><script>try{var t=localStorage.getItem("aw-theme");if(t==="light"||t==="dark"){document.documentElement.setAttribute("data-theme",t);'
            'if(t==="dark")document.querySelector(\'meta[name="theme-color"]\').content="#06100d"}}catch(e){}</script>')   # light by default; the switch in the header remembers a choice


# legal pages stay linked from every footer but out of search, so Google's sitelinks for the brand show the useful pages
NOINDEX_PATHS = {"/privacy/", "/terms/", "/grievances/", "/disclosures/", "/links/"}


def head(title, desc, path, extra_ld=(), og_type="website"):
    title, desc = fit_title(title), fit_desc(desc)
    url = SITE + path
    robots = ('<meta name="robots" content="noindex,nofollow">' if not LAUNCHED else
              '<meta name="robots" content="noindex,follow">' if path in NOINDEX_PATHS else
              '<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">')
    return (f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">{robots}'
            f'<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="Aeterna Wealth">'
            f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">'
            f'<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/og.png"><meta property="og:locale" content="en_IN">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:site" content="@AeternaWealth">'
            f'<meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{SITE}/og.png">'
            + THEME_JS + FAVICON + "".join(jsonld(x) for x in extra_ld) + analytics_head())


def crumbs(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(items)]}


CSS_VER = ""
RANGE_JS = ""   # the range-of-outcomes drawing, taken from the app so both use one copy
MOVED = {}   # old fund address -> new, for redirects (site/moved_funds.json)
SEARCH_TAG = ""   # the on-page search script, set in main() with a content version
_FONTS = Path(__file__).resolve().parent / "fonts"
FONT_HEAD = ("".join(f'<link rel="preload" href="/fonts/{n}.v2.woff2" as="font" type="font/woff2" crossorigin>'
                     for n in ("libre-franklin-latin", "source-serif-4-latin", "source-serif-4-italic-400-latin", "ibm-plex-mono-normal-400-latin"))
             + "<style>" + (_FONTS / "fonts.css").read_text(encoding="utf-8").split("\n", 1)[1].replace("\n", "") + "</style>")   # fonts served from this site
HEADER = ""   # filled in main() from site_header(), so every page and the app (home page) have the same menu
HEADER_LINKS = (("/invest/portfolio-review/", "Free review"), ("/income-tax/", "Tax"), ("/mutual-funds/", "Fund records"),
                ("/learn/", "Guides"), ("/about/", "About"))   # real, indexable pages only (tools/link_audit.py checks)
CLIENT_LOGIN = "https://onedigital.centricity.co.in/"


def site_strip():
    """the registration line above the header, on every page"""
    return (f'<div class="regstrip"><div class="wrap"><span class="rs-co">{e(ORG["name"])}, </span>AMFI-registered Mutual Fund Distributor, '
            f'<span style="white-space:nowrap">{ORG["arn"]}</span></div></div>')


def site_header():
    """The header menu (Jan 2027): five plain links, search, appearance, Client login and WhatsApp. Client login is in the bar
    at every width (clients look for it first); on a phone, search and appearance move into the menu to make room for it.
    Written into the app's HEADER-START/END markers, so the home page and every other page share it."""
    wa = wa_link("Hello Aeterna, I'd like a free written review of my family's mutual funds.")
    links = "".join(f'<a href="{u}">{t}</a>' for u, t in HEADER_LINKS)
    return f"""
  <div class="wrap">
    <a class="brand" href="/" aria-label="Aeterna Wealth home">
      <svg width="32" height="31" viewBox="0 0 233 226" aria-hidden="true"><path d="M0 0H137V43H43V137H0Z" fill="var(--logo-ink)"/><path d="M185 0H233V137H145V226H0V185H90V88H185Z" fill="var(--logo-green)"/></svg>
      <b>Aeterna Wealth</b>
    </a>
    <nav class="main" id="nav" aria-label="Main">{links}<div class="nav-cta"><a class="btn primary" href="{wa}" target="_blank" rel="noopener">WhatsApp us</a><span class="nav-tools"><button class="btn" type="button" data-srch>Search</button><button class="btn" type="button" data-theme-set="light">Light</button><button class="btn" type="button" data-theme-set="dark">Dark</button></span></div></nav>
    <div class="hdr-right">
      <button class="icon-btn" id="srchBtn" type="button" aria-label="Search funds and pages" title="Search ( / )"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg></button>
      <div class="dd" id="ddTheme"><button class="ddbtn icon-btn" type="button" aria-haspopup="true" aria-expanded="false" aria-label="Appearance: dark or light" title="Appearance">
        <svg class="th-moon" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>
        <svg class="th-sun" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></button>
        <div class="ddmenu"><button type="button" data-theme-set="dark">Dark</button><button type="button" data-theme-set="light">Light</button></div></div>
      <a class="btn hdr-login" href="{CLIENT_LOGIN}" target="_blank" rel="noopener" aria-label="Client login"><span class="hl-a">Client login</span><span class="hl-b">Log in</span></a>
      <div class="hdr-cta"><a class="btn primary" href="{wa}" target="_blank" rel="noopener">WhatsApp us</a></div>
      <button class="menu-btn" id="menuBtn" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="nav">Menu</button>
    </div>
  </div>
<script>(function(){{var r=document.documentElement,B=[].slice.call(document.querySelectorAll('[data-theme-set]'));function mark(){{B.forEach(function(b){{b.setAttribute('aria-pressed',b.getAttribute('data-theme-set')===(r.getAttribute('data-theme')||'light'))}})}}B.forEach(function(b){{b.addEventListener('click',function(){{var t=b.getAttribute('data-theme-set');r.setAttribute('data-theme',t);try{{localStorage.setItem('aw-theme',t)}}catch(e){{}}var m=document.querySelector('meta[name="theme-color"]');if(m)m.content=t==='light'?'#f6f8f7':'#06100d';mark();var d=document.getElementById('ddTheme');if(d)d.classList.remove('open')}})}});mark();
[].forEach.call(document.querySelectorAll('[data-srch]'),function(b){{b.addEventListener('click',function(){{var n=document.getElementById('nav'),m=document.getElementById('menuBtn'),s=document.getElementById('srchBtn');if(n)n.classList.remove('open');if(m)m.setAttribute('aria-expanded','false');if(s)s.click()}})}});
[].forEach.call(document.querySelectorAll('nav.main>a[href^="/"]'),function(a){{if(location.pathname.indexOf(a.getAttribute('href'))===0)a.setAttribute('aria-current','page')}})}})();</script>
"""
HEADER_JS = ("<script>(function(){var dd=[].slice.call(document.querySelectorAll('.dd')),n=document.getElementById('nav'),m=document.getElementById('menuBtn');"
             "function shut(x){x.classList.remove('open');var y=x.querySelector('.ddbtn');if(y)y.setAttribute('aria-expanded','false')}"
             "dd.forEach(function(d){var b=d.querySelector('.ddbtn');if(b)b.onclick=function(e){dd.forEach(function(x){if(x!==d)shut(x)});var o=d.classList.toggle('open');b.setAttribute('aria-expanded',o);e.stopPropagation()}});"
             "document.addEventListener('click',function(e){dd.forEach(function(d){if(!d.contains(e.target))shut(d)})});"
             "if(m)m.onclick=function(){var o=n.classList.toggle('open');m.setAttribute('aria-expanded',o)};"
             "var h=(document.querySelector('a.brand')||{}).href||'/',go=function(){if(window.aeSearch)window.aeSearch();else location.href=h.split('#')[0]+'?q='};var s=document.getElementById('srchBtn');if(s)s.onclick=go;"
             "document.addEventListener('keydown',function(e){if(e.key==='/'&&!/input|textarea|select/i.test(document.activeElement.tagName)){e.preventDefault();go()}});"
             "var ac=document.getElementById('addCmp');if(ac)ac.onclick=function(){var c=[];try{c=JSON.parse(localStorage.getItem('aw_cmp')||'[]')}catch(e){}var k=+ac.getAttribute('data-code');if(c.indexOf(k)<0)c.push(k);try{localStorage.setItem('aw_cmp',JSON.stringify(c.slice(-4)))}catch(e){}location.href='/#compare'}})();</script>")


MOTION_JS = ("<script>(function(){if(!('IntersectionObserver' in window)||matchMedia('(prefers-reduced-motion:reduce)').matches)return;"
             "var io=new IntersectionObserver(function(es){es.forEach(function(e){if(!e.isIntersecting)return;var el=e.target;io.unobserve(el);if(el.hasAttribute('data-fig'))fig(el);else el.classList.add('in')})},{rootMargin:'0px 0px -10% 0px'});"
             "function fig(el){var m=el.textContent.match(/^(\\D*)([\\d,]*\\.?\\d+)([\\s\\S]*)$/);if(!m)return;var to=+m[2].replace(/,/g,''),dp=(m[2].split('.')[1]||'').length,t0=performance.now();"
             "(function st(t){var k=Math.min(1,(t-t0)/1100),e=1-Math.pow(1-k,4);el.textContent=m[1]+(to*e).toLocaleString('en-IN',{minimumFractionDigits:dp,maximumFractionDigits:dp})+m[3];if(k<1)requestAnimationFrame(st);else el.textContent=m[0]})(t0)}"
             "[].forEach.call(document.querySelectorAll('main .card,main .tablewrap,main .note,main figure'),function(el){if(el.closest('.sr'))return;if(el.getBoundingClientRect().top>innerHeight*.92){el.classList.add('sr');io.observe(el)}});"
             "[].forEach.call(document.querySelectorAll('main .big-fig'),function(el){if(/^\\D*[\\d,]*\\.?\\d/.test(el.textContent.trim())&&!el.children.length){el.setAttribute('data-fig','');io.observe(el)}});"
             "[].forEach.call(document.querySelectorAll('main a.card'),function(el){el.classList.add('glow')});"
             "if(matchMedia('(hover:hover) and (pointer:fine)').matches)document.addEventListener('pointermove',function(e){var g=e.target.closest&&e.target.closest('.glow');if(!g)return;var r=g.getBoundingClientRect();g.style.setProperty('--mx',(e.clientX-r.left)+'px');g.style.setProperty('--my',(e.clientY-r.top)+'px')},{passive:true})})();</script>")


WA = "918595993600"


def wa_link(text):
    """WhatsApp click-to-chat with the message filled in (the visitor still presses send)"""
    from urllib.parse import quote
    return "https://wa.me/" + WA + "?text=" + quote(text)


WA_FLOAT = ('<a class="wa-float" href="https://wa.me/' + WA + '?text=' + __import__("urllib.parse").parse.quote("Hello Aeterna, I'd like to talk about my investments.")
            + '" target="_blank" rel="noopener" aria-label="Chat with us on WhatsApp"><svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.7.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.2-.4.7-1.4a.5.5 0 0 0 0-.4l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.8 11.9 11.9 0 0 0 4.6 4c1.7.7 2.4.8 3.2.6a2.8 2.8 0 0 0 1.8-1.3 2.3 2.3 0 0 0 .2-1.3c-.1-.1-.3-.2-.5-.3Z"/></svg><span>Chat with us</span></a>')


def footer():
    def label(u):
        return "LinkedIn" if "linkedin" in u else "Instagram" if "instagram" in u else "X" if "x.com" in u else "YouTube" if "youtube" in u else u
    soc = " · ".join('<a href="%s" target="_blank" rel="noopener me">%s</a>' % (e(u), label(u)) for u in SOCIAL)
    return f"""<footer class="site"><div class="wrap"><div class="cols">
 <div class="stack" style="gap:8px"><b style="font:500 18px var(--f-display);color:var(--ink)">{ORG['name']}</b><span>AMFI-registered Mutual Fund Distributor, {ORG['arn']}</span><span>{ORG['street']}, {ORG['city']} {ORG['pin']}</span><span>{ORG['phone'].replace('-', ' ')} · {ORG['email']}</span>{f'<span>{soc}</span>' if soc else ''}</div>
 <div class="stack" style="gap:6px"><b style="color:var(--ink)">Fund data</b><a href="/mutual-funds/">All categories</a><a href="/mutual-funds/amc/">Fund houses</a><a href="/mutual-funds/index-fund/">Index funds</a><a href="/insights/">Insights</a><a href="/mutual-funds/holding/">Funds holding a stock</a><a href="/learn/">Investor guides</a><a href="/pms/">PMS ratings</a><a href="/method/">Method and backtest</a></div>
 <div class="stack" style="gap:6px"><b style="color:var(--ink)">Calculators</b><a href="/plan/">Money Plan</a><a href="/calculators/sip/">SIP calculator</a><a href="/calculators/goal/">Goal planner</a><a href="/calculators/swp/">SWP calculator</a><a href="/calculators/emi/">EMI calculator</a><a href="/calculators/capital-gains-tax/">Capital gains tax</a><a href="/income-tax/calculator/">Income tax calculator</a><a href="/income-tax/">Income tax guides</a></div>
 <div class="stack" style="gap:6px"><b style="color:var(--ink)">Company</b><a href="/invest/portfolio-review/">Free review</a><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/disclosures/">Disclosures</a><a href="/disclosures/#commission">Commission we earn</a><a href="/editorial-policy/">Editorial policy</a><a href="/privacy/">Privacy</a><a href="/terms/">Terms</a><a href="/grievances/">Grievances</a><a href="{CLIENT_LOGIN}" target="_blank" rel="noopener">Client login</a></div>
 </div><p class="cat-links" style="margin:18px 0 0;font-size:13.5px;line-height:2;color:var(--ink-3)"><b style="color:var(--ink-2);font-weight:600">Fund categories:</b> <a href="/mutual-funds/large-cap/">Large Cap</a> · <a href="/mutual-funds/mid-cap/">Mid Cap</a> · <a href="/mutual-funds/small-cap/">Small Cap</a> · <a href="/mutual-funds/large-and-mid-cap/">Large &amp; Mid Cap</a> · <a href="/mutual-funds/multi-cap/">Multi Cap</a> · <a href="/mutual-funds/flexi-cap/">Flexi Cap</a> · <a href="/mutual-funds/focused/">Focused</a> · <a href="/mutual-funds/value-contra/">Value / Contra</a> · <a href="/mutual-funds/dividend-yield/">Dividend Yield</a> · <a href="/mutual-funds/elss/">ELSS</a> · <a href="/mutual-funds/sectoral-thematic/">Sectoral/Thematic</a> · <a href="/mutual-funds/index-fund/">Index funds</a> · <a href="/mutual-funds/arbitrage/">Arbitrage</a> · <a href="/mutual-funds/liquid/">Liquid</a> · <a href="/mutual-funds/corporate-bond/">Corporate Bond</a> · <a href="/mutual-funds/gilt/">Gilt</a> · <b style="color:var(--ink-2);font-weight:600;margin-left:6px">Learn:</b> <a href="/learn/">Investor guides</a></p><p class="disc">{ORG['name']}: AMFI-registered Mutual Fund Distributor, {ORG['arn']}. We earn trail commission from fund houses on Regular plans, included in the expense ratio; there is no separate fee (<a href="/disclosures/#commission">commission we earn</a>). Mutual fund investments are subject to market risks; read all scheme-related documents carefully. Ratings and reviews describe each fund's past record using public data: a track record, not a forecast or a recommendation. Past performance may or may not be sustained in future.</p></div></footer>"""


DATA_AS_OF = ""   # the NAV date of this build, set in main(); shown in the trust box
TRUST_DATA = ("/mutual-funds/", "/compare/", "/insights/")
TRUST_TAX = ("/income-tax/", "/calculators/capital-gains-tax/")


def trust_box(path):
    """'Who makes these ratings': who stands behind the numbers, on every data and tax page (no names, owner's rule).
    Finance pages are judged on who publishes them; this says it on the page itself, not only in the footer."""
    if path.startswith(TRUST_TAX):
        head_, what = "Who publishes this", ("Tax rules are taken from the Income-tax Act, 2025, the Finance Act and CBDT notifications and circulars. "
                                             "Calculators show their working so every figure can be checked.")
    elif path.startswith(TRUST_DATA):
        head_, what = "Who makes these ratings", ("Ratings are computed by published rules from public data: AMFI (NAVs, expense ratios, AUM, market-cap lists), "
                                                  "NSE Indices (total-return indices) and fund houses' monthly portfolio disclosures. The same rules apply to every fund house.")
    else:
        return ""
    upd = f" Data as of {dmy(DATA_AS_OF)}." if DATA_AS_OF else ""
    return ('<section class="band" style="padding:0 0 28px"><div class="wrap"><aside class="card" aria-label="' + head_ + '" style="font-size:14px;line-height:1.55">'
            f'<b style="font:500 17px var(--f-display)">{head_}</b>'
            f'<p class="muted" style="margin:6px 0 0">{e(ORG["name"])}, an AMFI-registered mutual fund distributor '
            f'(<a href="https://www.amfiindia.com/locate-distributor" target="_blank" rel="noopener" style="white-space:nowrap">{ORG["arn"]}</a>), New Delhi. '
            f'{what}{upd} We are not an investment adviser; nothing here is a recommendation to buy or sell.</p>'
            '<p style="margin:8px 0 0"><a href="/method/">How ratings work</a> · <a href="/editorial-policy/">Editorial and corrections policy</a> · '
            '<a href="/disclosures/">How we are paid</a> · <a href="/about/">About us</a></p></aside></div></section>')


def page(title, desc, path, body, ld=()):
    return (f'<!doctype html>\n<html lang="en-IN" data-theme="light"><head>{head(title, desc, path, ld)}'
            + FONT_HEAD +
            '<link rel="stylesheet" href="/assets/site.css?v=' + CSS_VER + '"><style>table.cmp th{white-space:normal;text-transform:none;letter-spacing:0;font:600 14px/1.3 var(--f-body)}table.cmp td{white-space:normal}@media (max-width:600px){table.cmp th,table.cmp td{padding:8px 6px;font-size:13px}}.prose h2{font-size:24px;margin:30px 0 8px}.prose ul{padding-left:20px}[hidden]{display:none!important}' + ILL.TEXTURE + '</style></head><body>'
            f'{HEADER}<main>{body}{trust_box(path)}{review_cta(path)}</main>{footer()}{WA_FLOAT}{SEARCH_TAG}{HEADER_JS}{MOTION_JS}</body></html>\n')


REVIEW_PATHS = ("/mutual-funds/", "/compare/", "/learn/")


def review_cta(path):
    """the free-review prompt on fund, category, comparison and guide pages (the main funnel into a conversation)"""
    if not path.startswith(REVIEW_PATHS) or path in ("/mutual-funds/",):
        return ""
    wa = wa_link("Hello Aeterna, I'd like a free written review of my family's mutual funds. I'll send our CAS (Consolidated Account Statement).")
    return ('<section class="band" style="padding:0 0 36px"><div class="wrap"><div class="card row" style="justify-content:space-between;gap:16px;flex-wrap:wrap;border-left:4px solid var(--teal)">'
            '<div style="flex:1;min-width:240px"><b style="font:500 19px var(--f-display)">Free written review of your family\'s mutual funds</b>'
            '<p class="muted" style="margin:4px 0 0;font-size:14px">Send your CAS. A chartered accountant reviews every fund against its index and peers, '
            'and the tax on each purchase, with what to change, if anything, in what order and when.</p></div>'
            f'<div class="row" style="gap:8px"><a class="btn primary" href="{wa}" target="_blank" rel="noopener">Send your CAS on WhatsApp</a>'
            '<a class="btn" href="/invest/portfolio-review/">How the review works</a></div></div></div></section>')


PEER_MED = {}


def _group(items, key):
    out = {}
    for x in items:
        out.setdefault(key(x), []).append(x)
    return out


def _ord(n):
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _num_ok(*v):
    return all(isinstance(x, (int, float)) and x == x for x in v)


def leaders_story(c, L):
    """'What separates the leaders': medians of A/A+ funds against C funds in one category (Regular and Direct pooled)."""
    if c in ("Index Fund",):
        return ""
    top = [f for f in L if f.get("tier") in ("A+", "A")]
    low = [f for f in L if f.get("tier") == "C"]
    if len(top) < 3 or len(low) < 3:
        return ""
    def med(G, k):
        v = sorted(x[k] for x in G if _num_ok(x.get(k)))
        return v[len(v) // 2] if len(v) >= 3 else None
    lc = c if c == "ELSS" else c.lower()
    fam = asset_class(c).lower()
    rows, said = [], []
    def add(label, k, fmt, line):
        a, b = med(top, k), med(low, k)
        if a is None or b is None:
            return
        rows.append(f"<tr><td class='l'>{label}</td><td class='num'>{fmt(a)}</td><td class='num'>{fmt(b)}</td></tr>")
        t = line(a, b)
        if t:
            said.append(t)
    P0 = lambda v: pct(v, 0)
    add("3-year return vs " + ("benchmark" if fam != "debt" else "category median"), "excess_3Y", spct,
        lambda a, b: f"Over three years the typical A or A+ {lc} fund was {spct(a)} a year against its yardstick; the typical C fund {spct(b)}.")
    add("Share of rolling 3-year periods ahead", "roll3y_hit_rate", P0,
        lambda a, b: f"The leaders were ahead in {pct(a, 0)} of rolling three-year periods, against {pct(b, 0)} for the C funds: the gap is in how often, not just how much." if a - b > 0.1 else None)
    if fam in ("equity", "hybrid"):
        add("Loss in falling months (downside capture)", "downside_capture_3y", lambda v: f"{v:.0f}%",
            lambda a, b: (f"They also held up better when markets fell, losing {a:.0f}% of the index's falls against {b:.0f}%." if a < b - 3
                          else f"They did not fall less: downside capture was {a:.0f}% against {b:.0f}%, so the gap came from the rising months." if a > b + 3 else None))
        add("Gain in rising months (upside capture)", "upside_capture_3y", lambda v: f"{v:.0f}%", lambda a, b: None)
        add("Deepest fall, 5 years", "max_drawdown_5y", lambda v: pct(abs(v)), lambda a, b: None)
    if fam == "equity":
        add("Active share (how far the portfolio is from its index, 0–100%)", "active_share", lambda v: f"{v:.0f}%",
            lambda a, b: f"Their portfolios differed more from the index (active share {a:.0f}% against {b:.0f}%)." if a > b + 5 else
                         f"Leaders did not need to stray further from the index (active share {a:.0f}% against {b:.0f}%)." if a < b - 5 else None)
        add("Stocks held", "n_stocks", lambda v: f"{v:.0f}", lambda a, b: None)
    if len(rows) < 2:
        return ""
    return (f"<h2 style='font-size:24px;margin-top:34px'>What separates the leaders</h2>"
            f"<p style='margin-top:10px'>{len(top)} {e(lc)} plans are rated A or A+ today and {len(low)} are rated C. {e(' '.join(said))} "
            "Since every return here is after costs, these differences are what investors actually received.</p>"
            "<div class='tablewrap' style='margin-top:12px'><table class='cmp' style='width:100%;table-layout:fixed'><thead><tr><th class='l' style='width:56%'>Typical fund (median)</th><th>A+ and A</th><th>C</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table></div>"
            "<p class='muted' style='font-size:12.5px;margin-top:8px'>Regular and Direct plans together. Past record, not a forecast: a fund's rating can change as its record does.</p>")


def nice_index(s):
    return iname(s) if s and s.upper() == s else s


def ret_tiles(f):
    """returns over 1, 3 and 5 years against the yardstick, for the top card of a fund page"""
    T = [(h, f.get("ret_" + h), f.get("excess_" + h)) for h in ("1Y", "3Y", "5Y")]
    T = [t for t in T if _num_ok(t[1])]
    if not T:
        return ""
    lab = {"1Y": "1Y return", "3Y": "3Y return, yearly", "5Y": "5Y return, yearly"}
    yard = "index" if f["category"] not in ("Index Fund",) and asset_class(f["category"]) == "Equity" else "yardstick"
    cells = "".join(
        f"<div><div class='muted' style='font-size:13px'>{lab[h]}</div><div class='mono' style='font-size:20px'>{pct(r)}</div>"
        + (f"<div class='{'pos' if x > 0 else 'neg' if x < 0 else 'muted'}' style='font-size:12.5px'>{spct(x)} vs {yard}</div>" if _num_ok(x) else "")
        + "</div>" for h, r, x in T)
    row = f"<div style='border-top:1px solid var(--rule);padding-top:18px;display:grid;grid-template-columns:repeat({len(T)},minmax(0,1fr));gap:12px'>{cells}</div>"
    # a third row of record figures (what a long rating card next to it would otherwise leave as blank space)
    X = []
    if _num_ok(f.get("rank_3Y"), f.get("peers_3Y")):
        X.append(("3Y rank", f"{int(f['rank_3Y'])}/{int(f['peers_3Y'])}"))
    if f["category"] == "Index Fund":
        if _num_ok(f.get("tracking_diff_1y")):
            X.append(("Tracking difference, 1Y", f"{f['tracking_diff_1y']:+.2f}%"))
        if _num_ok(f.get("tracking_err_1y")):
            X.append(("Tracking error, 1Y", f"{f['tracking_err_1y']:.2f}%"))
    else:
        if _num_ok(f.get("roll3y_hit_rate")):
            X.append(("3Y periods ahead", pct(f["roll3y_hit_rate"], 0)))
        if _num_ok(f.get("max_drawdown_5y")) and asset_class(f["category"]) in ("Equity", "Hybrid"):
            X.append(("Deepest fall, 5Y", pct(abs(f["max_drawdown_5y"]))))
    if X:
        row += (f"<div style='border-top:1px solid var(--rule);padding-top:18px;display:grid;grid-template-columns:repeat({len(X)},minmax(0,1fr));gap:12px'>"
                + "".join(f"<div><div class='muted' style='font-size:13px'>{k}</div><div class='mono' style='font-size:18px;white-space:nowrap'>{v}</div></div>" for k, v in X) + "</div>")
    return row


def fund_story(f):
    """'The record in brief': a plain-English reading of the fund's own numbers against its peers (no forecast, no advice)"""
    name, c, plan = f["_name"], f["category"], f["plan_type"]
    cl = {"ELSS": "ELSS", "Index Fund": "index"}.get(c, c.lower())
    amc = f.get("amc") or "its fund house"
    P = PEER_MED.get((f.get("peer_group") or c, plan), {})
    fam = "index" if c == "Index Fund" else asset_class(c).lower()
    bench = iname(f.get("benchmark"))
    yard = (f.get("bench_label") or (f"the {bench} TRI" if bench else "its benchmark"))
    if yard.startswith("COMPOSITE") or yard.startswith("Composite"):
        yard = "its benchmark"
    p1, p2 = [], []
    age, aum = f.get("age_years"), f.get("aum_cr")
    art = "an" if cl[:1].lower() in "aeiou" else "a"
    p1.append(f"{name} is {art} {cl} fund from {amc}"
              + (f", running for {age:.0f} year{'s' if round(age) != 1 else ''}" if _num_ok(age) and age >= 1 else ", launched less than a year ago")
              + (f", with {cr(aum)} under management" if _num_ok(aum) else "") + f". This is the {plan} plan.")
    r3, e3, r5, e5 = f.get("ret_3Y"), f.get("excess_3Y"), f.get("ret_5Y"), f.get("excess_5Y")
    if fam == "index":
        td, te = f.get("tracking_diff_1y"), f.get("tracking_err_1y")
        idx = bench or nice_index(str(f.get("peer_group") or "").replace("Index:", "").strip())
        if idx and amc and idx.split()[0].lower() == amc.split()[0].lower():
            idx = idx.split(" ", 1)[1] if " " in idx else ""
        ref = "the index" if bench else "the typical fund tracking the same index"
        if _num_ok(td, te) and idx:
            p1.append(f"It aims to match the {idx} index. Over the last year it {'trailed' if td < 0 else 'was ahead of'} {ref} by {abs(td):.2f}% "
                      f"(tracking difference), and its daily returns deviated by {te:.2f}% a year (tracking error).")
    elif _num_ok(r3, e3):
        rel = "ahead of" if e3 > 0.0005 else "behind" if e3 < -0.0005 else "in line with"
        rk = f.get("rank_3Y"), f.get("peers_3Y")
        p1.append(f"Over the last three years it returned {pct(r3)} a year, {rel} {yard}"
                  + (f" by {pct(abs(e3))} a year" if rel != "in line with" else "")
                  + (f", {_ord(rk[0])} of {int(rk[1])} {plan} plans in its group on that measure." if _num_ok(*rk) else "."))
        if _num_ok(r5, e5):
            p1.append(f"Over five years: {pct(r5)} a year, {spct(e5)} a year against the same yardstick.")
    elif _num_ok(f.get("ret_1Y")):
        p1.append(f"Over the last year it returned {pct(f['ret_1Y'])}. It is too young for a three-year record.")
    hit, mh = f.get("roll3y_hit_rate"), P.get("roll3y_hit_rate")
    if fam != "index" and _num_ok(hit):
        tone = (" That is a consistent record." if hit >= 0.7 else " It has lagged more often than it has led." if hit < 0.35 else "")
        p1.append(f"Taking every rolling three-year period, it was ahead of {yard} {pct(hit, 0)} of the time"
                  + (f", against {pct(mh, 0)} for the typical fund in its group." if _num_ok(mh) else ".") + tone)
    dc, uc, md = f.get("downside_capture_3y"), f.get("upside_capture_3y"), P.get("downside_capture_3y")
    if fam in ("equity", "hybrid") and _num_ok(dc, uc):
        p2.append(f"In months when the index fell, it lost {dc:.0f}% as much as the index; in rising months it gained {uc:.0f}% as much"
                  + (f" (the typical fund in its group: {md:.0f}% in falls)." if _num_ok(md) else ".")
                  + (" It has protected better than most in falls." if _num_ok(md) and dc < md - 7 else " It has lost more than most in falling months." if _num_ok(md) and dc > md + 7 else ""))
    dd, mdd = f.get("max_drawdown_5y"), P.get("max_drawdown_5y")
    if fam in ("equity", "hybrid", "index") and _num_ok(dd) and dd < -0.02:
        p2.append(f"Its deepest fall over the last five years was {pct(abs(dd))}" + (f", against {pct(abs(mdd))} for the typical fund in its group." if _num_ok(mdd) else "."))
    if fam == "debt" and _num_ok(f.get("worst_day_3y")):
        p2.append(f"Its worst single day in the last three years was {pct(f['worst_day_3y'], 2)}; steadiness matters more than return in a debt fund.")
    hn, hw, hb, hm, hp = (f.get(k) for k in ("hist3y_n", "hist3y_worst", "hist3y_best", "hist3y_median", "hist3y_pos"))
    if _num_ok(hn, hw, hb, hm, hp) and hn >= 50 and f.get("hist3y_from"):
        p2.append(f"For anyone who held it for any three years since {mon(str(f['hist3y_from'])[:7])}, returns ranged from {pct(hw)} to {pct(hb)} a year, "
                  f"with a middle of {pct(hm)}; {pct(hp, 0)} of those periods made money.")
    n, t10, sec, sp = f.get("n_stocks"), f.get("top10_pct"), f.get("top_sector"), f.get("top_sector_pct")
    if fam == "equity" and _num_ok(n, t10):
        L, M, S = (f.get(k) for k in ("large_pct", "mid_pct", "small_pct"))
        tilt = ""
        if _num_ok(L, M, S):
            big = max((L, "large"), (M, "mid-sized"), (S, "small"))
            tilt = f", leaning towards {big[1]} companies ({L:.0f}% large, {M:.0f}% mid, {S:.0f}% small)"
        p2.append(f"Its latest portfolio holds {int(n)} stocks, {t10:.0f}% in the top ten{tilt}"
                  + (f"; its largest sector is {sec} at {sp:.0f}%." if sec and _num_ok(sp) else "."))
        if _num_ok(f.get("active_share")):
            p2.append(f"{f['active_share']:.0f}% of the portfolio differs from its index (active share).")
    t = f.get("tier")
    if t in ("A+", "A", "B", "C") and _num_ok(f.get("peer_rank"), f.get("peer_count")) and f["peer_count"] >= 3:
        p2.append(f"On our track-record rating it is {t} ({TIER_LABEL.get(t, t).lower()}), {_ord(f['peer_rank'])} of {int(f['peer_count'])} {plan} plans in its group.")
    elif t in (None, "", "Unrated"):
        p2.append("It is not rated yet: a rating needs three years of history (one year for index funds).")
    p2.append("All returns are after the fund's costs. They describe the record so far, not what comes next.")
    return ('<h2 style="margin-top:36px;font-size:26px">The record in brief</h2>'
            + "".join(f'<p style="margin-top:12px;font-size:16px;line-height:1.65">{e(" ".join(x))}</p>' for x in (p1, p2) if x))


FC_VER, SERIES_FILE, BENCH_KEYS = "", {}, set()
FC_CSS = ("<style>.fchart{position:relative;margin-top:14px}.fc-head{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;min-height:34px}"
          ".fc-key{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:var(--ink-2)}.fc-key i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:6px;vertical-align:middle}"
          ".fc-key i.dash{background:repeating-linear-gradient(90deg,var(--ink-3) 0 5px,transparent 5px 9px)}.fc-tabs{display:flex;gap:4px;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;max-width:100%;min-height:34px}.fc-tabs::-webkit-scrollbar{display:none}.fc-tabs button{flex:none}.fc-key{min-height:20px}@media(max-width:640px){.fc-head{min-height:74px;align-content:flex-start}.fc-tabs{width:100%}}"
          ".fc-tabs button{font:500 12.5px var(--f-mono);padding:5px 11px;border:1px solid var(--rule);background:transparent;color:var(--ink-2);border-radius:999px;cursor:pointer;min-height:32px}"
          ".fc-tabs button[aria-pressed=true]{background:var(--teal);border-color:var(--teal);color:var(--on-teal,#fff)}"
          ".fc-plot{height:250px;margin-top:10px;touch-action:pan-y}.fc-plot svg{display:block;overflow:visible}"
          ".fc-wrap{position:relative}.fc-tip{position:absolute;top:2px;pointer-events:none;background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:8px 10px;font-size:12.5px;"
          "box-shadow:0 6px 18px rgba(0,0,0,.14);display:grid;gap:3px;white-space:nowrap;z-index:2}.fc-tip span i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}"
          ".fc-tip em{font-style:normal;color:var(--ink-3);margin-left:6px}.fc-sum{margin:8px 0 0;font-size:14px;min-height:42px}</style>")


def fund_chart(f):
    """the growth-of-₹10,000 chart (site/fundchart.js), drawn from the published month-end series"""
    file = SERIES_FILE.get(int(f["code"]))
    if not file:
        return ""
    bk = f.get("benchmark") if f.get("benchmark") in BENCH_KEYS else ""
    bname = (iname(bk) + " TRI") if bk else ""
    return (FC_CSS + '<h2 style="margin-top:36px;font-size:26px">Growth of ₹10,000</h2>'
            f'<div class="card fchart" data-code="{f["code"]}" data-file="{e(file)}" data-bench="{e(bk)}" data-bname="{e(bname)}" data-name="{e(f["_name"])}">'
            '<div class="fc-head"><div class="fc-key"></div><div class="fc-tabs" role="group" aria-label="Period"></div></div>'
            '<div class="fc-wrap"><div class="fc-plot"></div><div class="fc-tip" hidden></div></div><p class="fc-sum muted"></p></div>'
            '<p class="muted" style="font-size:12.5px;margin-top:8px">Daily NAVs up to 1 year, weekly for 3 years, month-end beyond; the last point is the latest NAV. '
            'Drag across the chart to zoom in. '
            + ("The index is its total-return version (dividends reinvested). " if bk else "")
            + 'Returns are after the fund\'s costs. Past performance does not guarantee future returns.</p>'
            f'<script src="/assets/fundchart.js?v={FC_VER}" defer></script>')


def write(path, text):
    p = DIST / path.lstrip("/")
    if path.endswith("/"):
        p = p / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    text = text.replace("expense ratio –%", "expense ratio not yet published").replace("–%", "–")   # a missing value followed by a unit sign
    p.write_text(text, encoding="utf-8")


TIER_LABEL = {"A+": "Leading", "A": "Strong", "B": "In line", "C": "Lagging", "Watch": "Under review", "Unrated": "Not yet rated"}   # same as TW in app.html


def tier_badge(t, word=False):
    cls = {"A+": "t-ap", "A": "t-a", "B": "t-b", "C": "t-c"}.get(t, "t-u")
    w = TIER_LABEL.get(t, TIER_LABEL["Unrated"])
    b = f'<span class="tier {cls}" title="{e((t + ": " if t in ("A+", "A", "B", "C", "Watch") else "") + w + " in its category")}">{e(t if t and t != "Unrated" else "–")}</span>'
    return f'<span class="row" style="gap:8px;display:inline-flex">{b}<span class="tier-w">{e(w)}</span></span>' if word else b


def cap_note(f):
    flags = [x for x in str(f.get("flags") or "").split(", ") if x]
    mb = []
    for x in str(f.get("mandate_breaches") or "").split("; "):
        m = re.match(r"^(\w+) (\d+) \(needs >=(\d+)\)", x)
        if m:
            what = "equities" if m.group(1) == "equity" else m.group(1) + " caps"
            mb.append(f"{m.group(2)}% in {what}; SEBI requires at least {m.group(3)}%")
    if "mandate_breach" in flags and mb and f.get("tier_before_cap"):
        return (f"Its score puts it in {f['tier_before_cap']}, but it is rated {f.get('tier')}, one step lower, because its portfolio was outside "
                "SEBI's limits for its category in two consecutive monthly portfolios: " + ", ".join(mb) + ".")
    if "mandate_breach" in flags and mb:
        return "Capped at B: " + ", ".join(mb) + " in two consecutive monthly portfolios."
    if "mandate_watch" in flags and mb:
        return "Watch: " + ", ".join(mb) + " in the latest portfolio. No effect on the rating unless this repeats in the next monthly portfolio."
    if "chronic_underperformer" in flags:
        return "Capped at C: persistently behind its index and most peers over rolling 3-year periods."
    return ""


HOME_TITLE = "Aeterna Wealth: mutual funds, bonds and tax for your family"


def home_view(app_body, funds, meta):
    """The home page (Jan 2027, site/home_page.py): "Nothing you hold changes without a reason", a sample written
    review, the year it sets out, its tax worked three ways, the five reasons, where the money is held, what was
    measured this month (from funds.json, meta.json and outputs/latest/revision_report.md) and the firm's particulars.
    It takes the place of the app's home view and brings its own one-line header and short footer, which show with it;
    the app's other views (#ratings, #compare, fund pages) stay on this page under the site's header and footer."""
    import home_page as HP
    rev = S.parent / "outputs" / "latest" / "revision_report.md"
    parts = HP.render(sys.modules[__name__], funds, meta, rev.read_text(encoding="utf-8") if rev.exists() else "")
    print("home page:", parts["figures"])
    a, b = app_body.index("<!-- HOME -->"), app_body.index("<!-- RATINGS -->")
    return app_body[:a] + "<!-- HOME -->\n" + parts["view"] + "\n" + app_body[b:], parts


def main():
    funds = json.loads((S / "data" / "funds.json").read_text())
    meta = json.loads((S / "data" / "meta.json").read_text())
    hold = json.loads((S / "data" / "holdings.json").read_text()) if (S / "data" / "holdings.json").exists() else {}
    ins = json.loads((S / "data" / "insights.json").read_text()) if (S / "data" / "insights.json").exists() else {"items": []}
    as_of = meta.get("as_of")
    global DATA_AS_OF
    DATA_AS_OF = as_of or ""
    if DIST.exists():
        for sub in ("mutual-funds", "assets", "invest", "learn", "calculators", "compare", "insights", "disclosures", "privacy", "terms", "grievances"):
            shutil.rmtree(DIST / sub, ignore_errors=True)
    (DIST / "data").mkdir(parents=True, exist_ok=True)

    # ---- shared stylesheet (the app's own design tokens and components)
    app = (S / "app.html").read_text(encoding="utf-8")
    global HEADER
    hdr = site_header()
    a_, b_ = app.index("<!-- HEADER-START -->"), app.index("<!-- HEADER-END -->")
    app = app[:a_] + "<!-- HEADER-START -->" + hdr + app[b_:]
    app = app.replace("<!-- STRIP -->", site_strip(), 1)
    HEADER = site_strip() + '<header class="site">' + hdr + '</header>'
    global RANGE_JS
    RANGE_JS = app[app.index('function rangeBlock(f){'): app.index('function portfolioBlock(')]
    css = app[app.index("<style>") + 7: app.index("</style>")]
    (DIST / "assets").mkdir(parents=True, exist_ok=True)
    global CSS_VER
    import hashlib
    CSS_VER = hashlib.sha1(css.encode("utf-8")).hexdigest()[:10]   # a new address whenever the styles change, so no browser keeps an old copy
    (DIST / "assets" / "site.css").write_text(css, encoding="utf-8")
    global FC_VER, SERIES_FILE, BENCH_KEYS
    fc = (S / "fundchart.js").read_text(encoding="utf-8")
    FC_VER = hashlib.sha1(fc.encode("utf-8")).hexdigest()[:10]
    global SEARCH_TAG   # on-page search for every static page (the index, search.json, is written after the stock pages)
    _sj = (S / "search_static.js").read_text(encoding="utf-8")
    (DIST / "assets").mkdir(parents=True, exist_ok=True)
    (DIST / "assets" / "search.js").write_text(_sj, encoding="utf-8")
    SEARCH_TAG = f'<script src="/assets/search.js?v={hashlib.sha1(_sj.encode("utf-8")).hexdigest()[:10]}" defer></script>'
    (DIST / "assets" / "fundchart.js").write_text(fc, encoding="utf-8")
    shutil.rmtree(DIST / "fonts", ignore_errors=True)
    shutil.copytree(_FONTS, DIST / "fonts", ignore=shutil.ignore_patterns("*.css"))
    SERIES_FILE, BENCH_KEYS = {}, set()      # fund code -> the /data/series file holding its month-end NAVs
    for sp in sorted((S / "data" / "series").glob("*.json")):
        if sp.stem in ("bench", "last"):
            if sp.stem == "bench":
                BENCH_KEYS = set(json.loads(sp.read_text(encoding="utf-8")).get("tri", {}))
            continue
        for c in json.loads(sp.read_text(encoding="utf-8")).get("nav", {}):
            SERIES_FILE.setdefault(int(c), sp.stem)
    for icon in ("favicon.ico", "favicon.svg", "favicon-48.png", "favicon-96.png", "favicon-144.png", "apple-touch-icon.png", "icon-192.png", "icon-512.png"):
        if (S / icon).exists():
            shutil.copy(S / icon, DIST / icon)
    if (S / "og.png").exists():
        shutil.copy(S / "og.png", DIST / "og.png")
    if (S / "rosette.svg").exists():   # app.html .hero-bg
        shutil.copy(S / "rosette.svg", DIST / "rosette.svg")

    # ---- urls
    used = set()
    for f in sorted(funds, key=lambda x: (x["name"], x["plan_type"], x["code"])):
        base = f"{slug(f['name'])}-{slug(f['plan_type'])}"
        u = base if base not in used else f"{base}-{f['code']}"
        used.add(u)
        f["_url"] = f"/mutual-funds/{slug(f['category'])}/{u}/"
    (DIST / "data").mkdir(parents=True, exist_ok=True)
    if (S / "model_backtest.json").exists():   # the per-category test shown on the Method page
        shutil.copy(S / "model_backtest.json", DIST / "data" / "model-backtest.json")
    # a fund whose address changed since the last build (a tidied or corrected name) gets a permanent redirect from the
    # old address, so links and Google rankings follow it; the map is kept across builds in site/moved_funds.json
    global MOVED
    mv_p = S / "moved_funds.json"
    MOVED = json.loads(mv_p.read_text(encoding="utf-8")) if mv_p.exists() else {}
    prev_p = DIST / "data" / "fund-urls.json"
    prev = json.loads(prev_p.read_text(encoding="utf-8")) if prev_p.exists() else {}
    now = {str(f["code"]): f["_url"] for f in funds}
    for c, old_u in prev.items():
        if c in now and now[c] != old_u:
            MOVED[old_u] = now[c]
    MOVED = {a: (now.get(next((c for c, u in now.items() if u == b), ""), b)) for a, b in MOVED.items() if a not in now.values()}
    mv_p.write_text(json.dumps(MOVED, indent=1, sort_keys=True), encoding="utf-8")
    (DIST / "data" / "fund-urls.json").write_text(json.dumps(now, separators=(",", ":")), encoding="utf-8")
    # portfolio check: a light list of every fund for the /portfolio-check/ page
    chk = [[f["code"], f["name"], f.get("plan_type") or "", f.get("category") or "", f.get("amc") or "", f.get("tier") or "Unrated",
             f.get("peer_rank"), f.get("peer_count"), f["_url"], 1 if "mandate_breach" in str(f.get("flags") or "") else 0] for f in funds]
    (DIST / "data" / "check.json").write_text(json.dumps(chk, separators=(",", ":")), encoding="utf-8")
    # rank by return over the index in each period, within the peer group and plan: what the fund page's returns
    # table shows (the ratings page's period view ranks a blend of return, falls, consistency and cost instead)
    RET_RANK.clear()
    by = {}
    for f in funds:
        for h in ("1M", "3M", "YTD", "6M", "1Y", "3Y", "5Y"):
            if f.get("excess_" + h) is not None:
                by.setdefault((f.get("peer_group"), f.get("plan_type"), h), []).append(f)
    for (pg, pl, h), g in by.items():
        g = sorted(g, key=lambda x: -x["excess_" + h])
        for i, x in enumerate(g):
            RET_RANK[(x["code"], h)] = (1 + sum(1 for y in g[:i] if y["excess_" + h] > x["excess_" + h]), len(g))
    rhp = S.parent / "outputs" / "latest" / "rating_history.json"
    if rhp.exists():
        RH.update(json.loads(rhp.read_text(encoding="utf-8")))
    import build_pages as P
    Bm = sys.modules[__name__]
    for f in funds:
        f["_name"] = P.nice(f["name"])
    by_cat = {}
    for f in funds:
        by_cat.setdefault(f["category"], []).append(f)
    CMP_KEYS = ("ret_1Y", "ret_3Y", "ret_5Y", "vol_3y", "max_drawdown_3y")   # no cost row: returns are already after costs
    cat_med = {}
    for c, lst in by_cat.items():
        for plan in ("Regular", "Direct"):
            sub = [x for x in lst if x.get("plan_type") == plan]
            m = {}
            for k in CMP_KEYS:
                v = sorted(x[k] for x in sub if isinstance(x.get(k), (int, float)))
                m[k] = (v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2) if len(v) >= 5 else None
                m[k + "_n"] = len(v)
            cat_med[(c, plan)] = m
    global PEER_MED
    PEER_MED = {}
    for (pg, plan), lst in _group(funds, lambda x: (x.get("peer_group") or x["category"], x["plan_type"])).items():
        m = {}
        for k in ("roll3y_hit_rate", "downside_capture_3y", "upside_capture_3y", "max_drawdown_5y", "excess_3Y"):
            v = sorted(x[k] for x in lst if isinstance(x.get(k), (int, float)))
            m[k] = v[len(v) // 2] if len(v) >= 5 else None
        PEER_MED[(pg, plan)] = m
    order = ["Large Cap", "Mid Cap", "Small Cap", "Large & Mid Cap", "Multi Cap", "Flexi Cap", "Focused",
             "Value / Contra", "Dividend Yield", "ELSS", "Sectoral/Thematic", "Index Fund",
             "Aggressive Hybrid", "Balanced Advantage", "Multi Asset Allocation", "Balanced Hybrid", "Equity Savings", "Conservative Hybrid", "Arbitrage"]
    cats = [c for c in order if c in by_cat] + sorted(set(by_cat) - set(order))
    urls = [("/", "daily", "1.0"), ("/mutual-funds/", "daily", "0.9"), ("/portfolio-check/", "weekly", "0.8"), ("/ratings-update/", "monthly", "0.5")]

    # ---- extra page sets (calculators, fund houses, index/theme groups, comparisons, insights, legal)
    # monthly shortlists first (site/top_pages.py): comparison pages link to them
    import top_pages as TP
    made_top = TP.build(Bm, by_cat, urls, as_of)
    Bm.MADE_TOP = made_top
    import compare_extra as CX   # year-by-year and market-fall sections (fund and comparison pages)
    import stock_pages as SP      # "mutual funds holding <stock>" (before the comparison pages, which link to them)
    stock_url = SP.build(Bm, funds, hold, urls, as_of)
    Bm.STOCK_URL = stock_url
    import market_pages as MK      # /mutual-funds/crowded-stocks/ and /mutual-funds/money-flows/
    MK.crowded(Bm, funds, hold, urls, stock_url)
    MK.flows(Bm, funds, urls)
    MK.moves(Bm, funds, hold, urls, stock_url)   # /mutual-funds/what-funds-bought-sold/ (rebuilt with each month's portfolios)
    cmp_map = P.compare_pages(Bm, funds, hold, urls, as_of)
    Bm.MADE_YEARS = CX.category_year_pages(Bm, funds, urls, as_of)   # /mutual-funds/<category>/year-by-year/
    made_idx, made_thm = P.group_pages(Bm, funds, urls, as_of)
    P.amc_pages(Bm, funds, urls, as_of)
    P.calculator_pages(Bm, urls, P.calc_js(app))
    import tax_pages as TXP       # /income-tax/: hub, full calculator, slabs (rules in site/tax_engine.js)
    TXP.tax_pages(Bm, urls)
    P.insight_pages(Bm, ins, urls, as_of)
    P.legal_pages(Bm, urls)
    import invest_pages as IP
    IP.invest_pages(Bm, funds, hold, ins, urls)
    import planner_pages as PL
    PL.planner_pages(Bm, urls)
    import learn_pages as LP
    LP.learn_pages(Bm, funds, hold, ins, urls, as_of)
    import trust_pages as TR      # /about/, /method/, /contact/ as real pages
    TR.trust_pages(Bm, funds, urls)
    import pms_pages as PMS       # /pms/ and /aif/ (site/data/pms.json, from tools/pms_build.py)
    PMS.build(Bm, urls)
    import research_pages as RP   # /insights/: data stories and the research hub (after every other page, so it can list them)
    RP.build(Bm, urls, as_of)
    # on-page search for static pages: funds, stocks and pages in one light file (the app has its own search)
    pages = json.loads(re.search(r"const PAGES=(\[.*?\]);", app).group(1).replace("'", '"'))
    pages = [[n, ("/" + h if h.startswith("#") else h), d] for n, h, d in pages]
    pp = S / "data" / "pms.json"   # every PMS strategy with a page is searchable (rated or not), and every manager page
    if pp.exists():
        _pj = json.loads(pp.read_text(encoding="utf-8"))
        for m in _pj.get("managers", []):
            if (DIST / "pms" / m["slug"] / "index.html").exists():
                pages.append([m["name"] + " (PMS manager)", f"/pms/{m['slug']}/", f"PMS manager: all {m['n_all']} strategies reported to APMI"])
        for x in sorted(_pj["strategies"], key=lambda x: -(x.get("aum") or 0)):
            if (DIST / "pms" / x["mslug"] / x["slug"] / "index.html").exists():
                pages.append([x["name"] + " (PMS)", f"/pms/{x['mslug']}/{x['slug']}/", x["manager"]])
            elif x.get("service") == "N":   # non-discretionary: listed (not rated) on the PMS hub
                pages.append([x["name"] + " (PMS)", "/pms/#non-discretionary", "Non-discretionary · " + x["manager"]])
    stocks = json.loads((DIST / "data" / "stocks.json").read_text(encoding="utf-8")) if (DIST / "data" / "stocks.json").exists() else []
    srch = {"f": [[f["name"], f.get("plan_type") or "", f.get("category") or "", f.get("amc") or "", f.get("tier") or "Unrated", f["_url"],
                   round(f["aum_cr"]) if isinstance(f.get("aum_cr"), (int, float)) else 0] for f in funds], "s": stocks, "p": pages}
    (DIST / "data" / "search.json").write_text(json.dumps(srch, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    def hold_name(t):   # a holding on a fund page, tidied, linked to its "funds holding this stock" page when there is one
        nm = SP.clean_name(re.sub(r"(?i)^\s*(eq|equity)\s*[-:]\s*", "", str(t[1])))
        return f'<a href="{stock_url[t[0]]}">{e(nm)}</a>' if t[0] in stock_url else e(nm)
    if (S / "sample_review.html").exists():      # tools/make_sample_review.py: a made-up portfolio's report
        write("/invest/portfolio-review/sample/", (S / "sample_review.html").read_text(encoding="utf-8"))
        urls.append(("/invest/portfolio-review/sample/", "monthly", "0.6"))
    cmp_by = {}
    for (ka, kb), pth in cmp_map.items():
        cmp_by.setdefault(ka, []).append((kb, pth))
        cmp_by.setdefault(kb, []).append((ka, pth))
    name_by_pair = {f.get("pair_key"): f["_name"] for f in funds}

    # ---- fund pages
    tord = {"A+": 0, "A": 1, "B": 2, "C": 3}
    idx_proxy = {}   # index -> the largest fund tracking it whose portfolio we have (all funds on one index hold the same stocks)
    for x in sorted(funds, key=lambda x: -(x.get("aum_cr") or 0)):
        if x["category"] == "Index Fund" and hold.get(x.get("pair_key")) and x.get("peer_group") not in idx_proxy:
            idx_proxy[x.get("peer_group")] = x
    import charts as CH, mf_viz as MV   # interactive charts and the PMS-style visuals on fund and category pages
    PEERS = {}
    for _f in funds:
        PEERS.setdefault((_f.get('peer_group'), _f['plan_type']), []).append(_f)
    for f in funds:
        twin = next((x for x in funds if x.get("pair_key") == f.get("pair_key") and x["code"] != f["code"]), None)
        top = (hold.get(f.get("pair_key")) or [])[:10]
        proxy = None
        if not top and f["category"] == "Index Fund" and idx_proxy.get(f.get("peer_group")):
            proxy = idx_proxy[f.get("peer_group")]
            top = (hold.get(proxy.get("pair_key")) or [])[:10]
        bench = iname(f.get("benchmark")) or "peer median"
        BL = f.get("bench_label")
        bp = BL if BL and BL.startswith("the median") else f"its composite benchmark ({BL})" if BL else f"the {bench} TRI"
        rated = f.get("tier") not in (None, "", "Unrated")
        r3, e3 = f.get("ret_3Y"), f.get("excess_3Y")
        arb = f["category"] == "Arbitrage"
        desc_bits = [f"{f['_name']} {f['plan_type']} Growth: {f['category'].lower()} fund from {f.get('amc', '')}."]
        if rated:
            desc_bits.append(f"Rated {f['tier']} on its track record (#{int(f.get('peer_rank') or 0)} of {int(f.get('peer_count') or 0)} {f['plan_type']} plans)." if (f.get('peer_count') or 0) > 1 else f"The only {f['plan_type']} plan tracking its index, so it has no peers to rank against.")
        if arb and r3 is not None and f.get("liq_cagr_3y") is not None:
            desc_bits.append(f"3-year return {pct(r3)} a year vs {pct(f['liq_cagr_3y'])} for the median liquid fund (before tax).")
        elif r3 is not None and e3 is not None:
            desc_bits.append(f"3-year return {pct(r3)} a year vs {pct(r3 - e3)} for {bp}.")
        desc_bits.append(f"NAV {inr2(f.get('nav_latest'))} on {dmy(f.get('nav_date'))}, holdings and review.")
        desc = " ".join(desc_bits)[:300]
        title = f"{search_name(f['_name'])} {f['plan_type']} Growth: NAV, returns, rating & review | Aeterna Wealth"
        rows = ""
        for h, lab in (("1M", "1 month"), ("3M", "3 months"), ("YTD", "This year so far"), ("6M", "6 months"), ("1Y", "1 year"), ("3Y", "3 years (a year)"), ("5Y", "5 years (a year)")):
            r, x = f.get("ret_" + h), f.get("excess_" + h)
            if r is None and h in ("1M", "3M", "YTD"):
                continue
            rr = RET_RANK.get((f["code"], h))
            rank_s = "%d / %d" % rr if rr else "–"
            idx_s = pct(r - x) if r is not None and x is not None else "–"
            cls = "pos" if (x or 0) > 0 else ("neg" if x is not None else "")
            rows += (f"<tr><td class='l'>{lab}</td><td class='num'>{pct(r)}</td><td class='num'>{idx_s}</td>"
                     f"<td class='num {cls}'>{spct(x)}</td><td class='num'>{rank_s}</td></tr>")
        risk = [("Volatility, 3Y", pct(f.get("vol_3y"))), ("Max fall, 5Y", pct(f.get("max_drawdown_5y"))),
                ("Up capture, 3Y", num(f.get("upside_capture_3y"), 0)), ("Down capture, 3Y", num(f.get("downside_capture_3y"), 0)),
                ("Information ratio, 3Y", num(f.get("info_ratio_3y"))), ("Jensen's alpha, 3Y", spct(f.get("alpha_3y"))),
                ("Beta, 3Y", num(f.get("beta_3y"))), ("Sharpe, 3Y", num(f.get("sharpe_3y"))),
                ("Tracking difference, 1Y", (num(f.get("tracking_diff_1y")) + "%") if f.get("tracking_diff_1y") is not None else "–"),
                ("Tracking error, 1Y", (num(f.get("tracking_err_1y")) + "%") if f.get("tracking_err_1y") is not None else "–")]
        if arb:
            risk = [("Volatility, 3Y (monthly returns)", pct(f.get("vol_3y"), 2)), ("Months with a loss, 3Y", pct(f.get("neg_months_3y"), 0)),
                    ("Max fall, 3Y", pct(f.get("max_drawdown_3y"), 2)), ("Rolling 1-year return vs index, median", spct(f.get("roll1y_excess_median"), 2)),
                    ("Rolling 1-year periods ahead of the index", pct(f.get("roll1y_hit_rate"), 0))]
        risk = "".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in risk if v not in ("–", "–%"))
        hold_html = ("<div class='kv'>" + "".join(f"<div><span>{hold_name(t)}</span><b>{num(t[2], 1)}%</b></div>" for t in top) + "</div>"
                     + (f"<p class='muted' style='font-size:12.5px;margin-top:8px'>Top 10 holdings, {mon(f.get('holdings_month') or meta.get('holdings_month'))} portfolio.</p>" if not proxy else
                      f"<p class='muted' style='font-size:12.5px;margin-top:8px'>This fund's own portfolio file is not in our data yet. Every fund tracking the {e(iname(f.get('benchmark')) or 'same index')} holds the same stocks in nearly the same weights, "
                      f"so these are the top 10 holdings of <a href='{proxy['_url']}'>{e(proxy['_name'])}</a> ({mon(proxy.get('holdings_month') or meta.get('holdings_month'))} portfolio).</p>")) if top else \
            "<p class='muted'>Holdings for this scheme are not available yet; its rating uses the track record only.</p>"
        if arb:
            hold_html = ("<p class='muted'>An arbitrage fund buys shares and sells the same shares in the futures market, so its stock list "
                         "says nothing about its risk; we leave it out. What matters is the return it earns over short-term rates, its costs and its size.</p>")
        liq_html = ""
        if arb:
            lrows = ""
            for y, lab in ((1, "1 year"), (3, "3 years (a year)")):
                fr, lr = f.get(f"ret_{y}Y"), f.get(f"liq_cagr_{y}y")
                if fr is None or lr is None:
                    continue
                fa, la = fr * (1 - TAX_EQUITY_LTCG), lr * (1 - TAX_SLAB_TOP)
                lrows += (f"<tr><td class='l'>{lab}</td><td class='num'>{pct(fr, 2)}</td><td class='num'>{pct(lr, 2)}</td><td class='num {'pos' if fr > lr else 'neg'}'>{spct(fr - lr, 2)}</td>"
                          f"<td class='num'>{pct(fa, 2)}</td><td class='num'>{pct(la, 2)}</td><td class='num {'pos' if fa > la else 'neg'}'>{spct(fa - la, 2)}</td></tr>")
            if lrows:
                liq_html = ("<h2 style='margin-top:36px;font-size:26px'>Against liquid funds</h2>"
                            "<div class='tablewrap' style='margin-top:12px'><table><thead><tr><th class='l'>Period</th><th>Fund</th><th>Median liquid fund</th><th>Difference</th>"
                            "<th>Fund, after tax</th><th>Liquid, after tax</th><th>Difference, after tax</th></tr></thead><tbody>" + lrows + "</tbody></table></div>"
                            "<p class='muted' style='font-size:12.5px;margin-top:8px'>Median of every liquid fund's " + e(f['plan_type']) + " plan (Growth). After tax assumes the 30% slab and a holding of over a year: "
                            "liquid-fund gains taxed at 31.2% (slab plus cess), arbitrage gains at 13% (long-term capital gains plus cess). Surcharge and the ₹1.25 lakh yearly exemption on equity gains are ignored; "
                            "both favour arbitrage further. In a lower slab, or for less than a year (20% plus cess on arbitrage gains), the gap is smaller and can reverse.</p>")
        cn = cap_note(f)
        peers = sorted([x for x in by_cat[f["category"]] if x["plan_type"] == f["plan_type"] and x.get("peer_group") == f.get("peer_group") and x["code"] != f["code"]],
                       key=lambda x: abs((x.get("peer_rank") or 999) - (f.get("peer_rank") or 999)) if rated else -(x.get("aum_cr") or 0))[:6]
        faq = [(f"What is the NAV of {f['_name']} ({f['plan_type']} plan)?", f"{inr2(f.get('nav_latest'))} on {dmy(f.get('nav_date'))} (Growth option)."),
               (f"What is the expense ratio of {f['_name']} ({f['plan_type']})?", f"{num(f.get('ter'), 2)}% a year" + (f"; the {twin['plan_type']} plan's is {num(twin.get('ter'), 2)}%." if twin and twin.get('ter') is not None else "."))]
        if r3 is not None and e3 is not None:
            faq.append((f"What return has {f['_name']} given over 3 years?", f"{pct(r3)} a year ({f['plan_type']} plan) over the 3 years to {dmy(f.get('nav_date'))}, against {pct(r3 - e3)} for {bp}."))
        if f.get("tax") and asset_class(f["category"]) == "Hybrid":
            faq.append((f"How is {f['_name']} taxed?", TAX_TEXT.get(f["tax"], "")))
        if arb:
            faq.append((f"Is {f['_name']} better than a liquid fund?", "Before tax, arbitrage funds usually earn a little less than liquid funds. They are taxed as equity, so for an investor in the 30% slab who holds for over a year, they have usually come out ahead after tax; see the table above. For lower slabs or short holdings the gap narrows."))
            faq.append(("How are arbitrage funds taxed?", "As equity funds: gains on units held over a year are taxed at 12.5% beyond ₹1.25 lakh a year (plus cess); held for a year or less, at 20%. Liquid fund gains are added to your income and taxed at your slab rate."))
        if top and not arb:
            faq.append((f"What does {f['_name']} invest in?", f"Its largest holdings are {', '.join(t[1] for t in top[:3])}" + (f", with {num(f.get('n_stocks'), 0)} stocks in all" if f.get('n_stocks') else "") + f" ({mon(f.get('holdings_month') or meta.get('holdings_month'))} portfolio)."))
        if rated:
            faq.append((f"How is {f['_name']} rated?", (f"{f['tier']}: {int(f.get('peer_rank') or 0)} of {int(f.get('peer_count') or 0)} {f['plan_type']} plans in {f.get('peer_group')}, on its track record." if (f.get('peer_count') or 0) > 1 else f"It is the only {f['plan_type']} plan in its group ({f.get('peer_group')}), so there are no peers to rank it against; the {f['tier']} shown is the neutral middle rating. Judge it on its tracking difference and tracking error.") + " This describes the past and is not a recommendation."))
        cmp_links = "".join(f"<li><a href='{pth}'>{e(f['_name'])} vs {e(name_by_pair.get(k, ''))}</a></li>" for k, pth in cmp_by.get(f.get("pair_key"), []))
        sim = "".join(
            f"<a class='card' href='{x['_url']}' style='display:grid;gap:6px;text-decoration:none;color:inherit;padding:14px 16px'>"
            f"<b style='font-weight:500;color:var(--teal)'>{e(x['_name'])}</b>"
            f"<span class='muted' style='font-size:13.5px;display:flex;gap:8px;align-items:center;flex-wrap:wrap'>{tier_badge(x.get('tier'))}"
            + (f"3Y {pct(x.get('ret_3Y'))} a year · {spct(x.get('excess_3Y'))} vs index" if x.get('ret_3Y') is not None else e(x.get('amc') or ''))
            + "</span></a>" for x in peers)
        more = ((f"<h2 style='font-size:24px;margin-top:36px'>Similar funds</h2><div style='display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px;margin-top:12px'>{sim}</div>" if sim else "")
                + (f"<h2 style='font-size:24px;margin-top:32px'>Compared</h2><ul style='margin-top:10px;line-height:1.9;columns:2 300px;column-gap:32px'>{cmp_links}</ul>" if cmp_links else "")
                + "<h2 style='font-size:24px;margin-top:36px'>Common questions</h2>"
                + "".join(f"<details class='faq'><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq))
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
        twin_btn = ('<a class="btn" href="%s">See %s plan</a>' % (twin["_url"], e(twin["plan_type"]))) if twin else ""
        rate_head = ((": %d of %d in %s" % (int(f.get("peer_rank") or 0), int(f.get("peer_count") or 0), e(f.get("peer_group")))) if (f.get("peer_count") or 0) > 1 else ": no peers in %s" % e(f.get("peer_group"))) if rated else ""
        rate_text = ("The only plan of its type tracking this index, so there is no one to rank it against; it gets the neutral middle rating. Its tracking difference and tracking error below are the measures to judge it on." if (f.get("peer_count") or 0) == 1 else "%s, score %s out of 100. Describes the past, not a forecast." % (TIER_WORD.get(f["tier"], f["tier"]), num(f.get("score"), 1))) if rated \
            else "Not rated yet: a rating needs at least 3 years of history (1 year for index funds)."
        cap_html = ('<p class="flag" style="font-size:13.5px;margin-top:4px">%s</p>' % e(cn)) if cn else ""
        sc = f.get("score")
        if rated and f.get("market_mode") and sc is not None and f.get("tier") in ("A", "B", "C"):   # v8 equity: distance to the next tier
            nxt, cut = ("A+", 75) if f["tier"] == "A" else ("A", 65)
            gap = cut - float(sc)
            if gap > 0:
                cap_html += ('<p class="muted" style="font-size:13px;margin-top:4px">Score %s: %s point%s below %s (%s needs %d).</p>'
                             % (num(sc, 1), num(gap, 1), "" if round(gap, 1) == 1 else "s", nxt, nxt, cut))
        if rated and f.get("market_mode"):   # v7 equity: which criteria the month was rated on, and the 3-year note
            cap_html += ('<p class="muted" style="font-size:13px;margin-top:6px"><span class="mode %s">%s</span> %s</p>'
                         % (("mode-n", "Normal mode", "Rated on the normal criteria for its category.") if f["market_mode"] == "normal" else
                            ("mode-f", "After-a-fall mode", "Its category's index was below its 200-day average on the rating day, so half the score comes from the after-a-fall criteria.")))
            if f.get("behind_index_3y"):
                cap_html += '<p class="muted" style="font-size:13px;margin-top:4px">Behind its index over 3 years, after costs. Shown for information; it does not cap the rating.</p>'
            if (f.get("tier") in ("B", "C") and (f.get("roll3y_hit_rate") or 0) >= .8 and (f.get("excess_5Y") if f.get("excess_5Y") is not None else -1) > .01
                    and (f.get("info_ratio_3y") if f.get("info_ratio_3y") is not None else -1) > .3):
                # the rating leans on the last 1-12 months; a long, steady record against the index is shown beside it
                cap_html += ('<p style="font-size:13.5px;margin-top:6px"><span class="mode mode-n">Strong long record</span> Ahead of its index in %s of rolling '
                             '3-year periods, and %s a year over 5 years. The rating leans on recent months; this record is shown for balance.</p>'
                             % (pct(f["roll3y_hit_rate"], 0), spct(f["excess_5Y"])))
            if f.get("one_month_lead"):
                cap_html += ('<p class="muted" style="font-size:13px;margin-top:4px">Most of its lead over the index in the last 6 months came from one month (%s, %s). '
                             'One large gain can fade; the rating does not adjust for it.</p>' % (e(f["one_month_lead"]), spct(f.get("one_month_gain"))))
        cap_html += (' <a href="/method/" style="font-size:13px">How ratings work</a> · <a href="/ratings-update/" style="font-size:13px">What changed in November 2026</a>'
                     if rated and f.get("market_mode") else "")
        d1 = f.get("nav_chg_1d")
        day_html = (f'<div><div class="muted" style="font-size:13px">1-day change</div><div class="mono {"pos" if d1 > 0 else "neg" if d1 < 0 else ""}" style="font-size:20px">{spct(d1, 2)}</div></div>') if d1 is not None else ""
        flow_html = ""
        if f.get("flow_4q") is not None:
            fr = [(f"Net flow, quarter to {e(f.get('flow_quarter') or '')}", spct(f.get("flow_1q")) + " of AUM"), ("Net flow, last 4 quarters", spct(f.get("flow_4q")) + " of AUM")]
            flow_html = ('<h3 style="margin-top:28px">Money flows</h3><div class="kv" style="margin-top:8px">' + "".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in fr)
                         + '</div><p class="muted" style="font-size:12.5px;margin-top:8px">Estimated from AMFI quarterly average AUM after removing the change in NAV.</p>')
        rh_html = ""
        hh = RH.get(str(f["code"])) or []
        if len(hh) >= 3:
            mo = lambda m: date(int(m[:4]), int(m[5:7]), 1).strftime("%b %Y")
            chg = [h for h in hh if h[5]][::-1][:6]
            def chg_head(p, h):
                rk = f"rank {p[2]} → {h[2]} of {h[3]}" if h[2] and p[2] else ""
                return (f"{e(h[1])}, {rk}" if p[1] == h[1] else f"{e(p[1])} → {e(h[1])}" + (f" ({rk})" if rk else ""))
            items = "".join(f"<li><b>{mo(h[0])}: {chg_head(p, h)}</b>. {e(h[5])}</li>" for h in chg for p in [hh[hh.index(h) - 1]])
            rh_html = (f'<h2 style="margin-top:36px;font-size:26px">Rating history</h2><p class="muted" style="margin-top:8px">The rating at each month-end over the last {len(hh)} months. '
                       'Hover or tap the chart for a month; larger dots mark a change and shaded months were rated in after-a-fall mode. Months before November 2026 are rebuilt with today\'s rules, using only data available at each month-end.</p>'
                       f'<div class="card rh-card" style="margin-top:14px"><div class="rh-chart" data-h="{e(json.dumps(hh, separators=(",", ":")))}"></div></div>'
                       + (f'<h3 style="margin-top:18px;font-size:18px">Recent changes</h3><ul class="rh-list">{items}</ul>' if chg else '<p class="muted" style="margin-top:12px">No change of rating in this period.</p>')
                       + f'<script>{RH_JS}</script>')
        range_html = ""
        if f.get("hist3y_n") and not arb and asset_class(f["category"]) != "Debt":
            rd = {k: f.get(k) for k in ("hist3y_worst", "hist3y_p10", "hist3y_median", "hist3y_p90", "hist3y_best", "hist3y_n", "hist3y_pos", "hist3y_gt7")}
            rd["hist3y_from"] = dmy(f.get("hist3y_from"))
            range_html = ('<div id="rangeBox"></div><script>(function(){const pct=(v,d=1)=>v==null?"–":(v*100).toFixed(d)+"%",dmy=x=>x;' + RANGE_JS
                          + 'document.getElementById("rangeBox").innerHTML=rangeBlock(' + json.dumps(rd) + ')})();</script>')
        # how the fund compares with the typical (median) fund of its category and plan
        cm, crow = cat_med.get((f["category"], f.get("plan_type")), {}), ""
        lab = {"ret_1Y": ("Return, 1 year", "ret"), "ret_3Y": ("Return, 3 years (a year)", "ret"), "ret_5Y": ("Return, 5 years (a year)", "ret"),
               "ter": ("Expense ratio", "ter"), "vol_3y": ("Volatility, 3 years", "risk"), "max_drawdown_3y": ("Worst fall, 3 years", "dd")}
        for k, (name, kind) in lab.items():
            v, mv = f.get(k), cm.get(k)
            if not isinstance(v, (int, float)) or mv is None:
                continue
            if kind == "ter":
                word = "below the median" if v < mv - .005 else "above the median" if v > mv + .005 else "about the median"   # a plain fact, no verdict (owner, 13 Nov)
                fv, fm = num(v, 2) + "%", num(mv, 2) + "%"
            else:
                d = v - mv
                same = abs(d) < (.001 if kind == "ret" else .002)
                word = ("about the same" if same else ("ahead" if d > 0 else "behind") if kind == "ret" else
                        ("steadier" if d < 0 else "more volatile") if kind == "risk" else ("a smaller fall" if d > 0 else "a deeper fall"))
                fv, fm = pct(v, 2), pct(mv, 2)
            crow += f"<tr><td class='l'>{name}</td><td class='num'>{fv}</td><td class='num'>{fm}</td><td class='l'>{word}</td></tr>"
        lc = f["category"].lower()
        cat_html = ((f"<h2 style='margin-top:36px;font-size:26px'>Against other {e(f['category'])} funds</h2>"
                     + (f"<p style='margin-top:8px'>SEBI requires {e(lc)} funds to {e(CAT_INFO[f['category']])}. "
                        f"Here is how this fund compares with the typical (median) {e(f.get('plan_type') or '')} plan among {cm.get('ret_1Y_n', 0)} in the category.</p>"
                        if f['category'] in CAT_INFO else "")
                     + "<div class='tablewrap' style='margin-top:12px'><table><thead><tr><th class='l'>Measure</th><th>This fund</th><th>Typical fund</th><th class='l'>This fund is</th></tr></thead><tbody>"
                     + crow + "</tbody></table></div>") if crow else "")
        # what the plan type means, next to the other plan's cost and return
        plan_html = ""
        if twin:
            if f.get("plan_type") == "Direct":
                plan_html = (f"<p style='margin-top:12px'><b>Direct plan.</b> Bought straight from the fund house, with no distributor. "
                             f"The <a href='{twin['_url']}'>Regular plan</a> holds the same portfolio and comes with a distributor's service.</p>")
            else:
                plan_html = (f"<p style='margin-top:12px'><b>Regular plan.</b> Bought through a distributor, who chooses, reviews and services the investment; "
                             f"the fund house pays the distributor out of the plan's expense ratio, so every return shown here is already after it. "
                             f"The <a href='{twin['_url']}'>Direct plan</a> holds the same portfolio without a distributor.</p>")
        body = MV.CSS + CH.assets() + f"""<section class="band" style="padding-top:28px"><div class="wrap">
<nav aria-label="Breadcrumb" class="muted" style="font-size:13.5px"><a href="/mutual-funds/">Mutual funds</a> › <a href="/mutual-funds/{slug(f['category'])}/">{e(f['category'])}</a> › {e(f['_name'])}</nav>
<div class="eyebrow" style="margin-top:18px">{e(f['category'])} · {e(f['plan_type'])} plan · Growth</div>
<h1 style="font-size:clamp(28px,4vw,42px);margin-top:8px">{e(f['_name'])} ({e(f['plan_type'])})</h1>
<p class="muted" style="margin-top:8px"><a href="/mutual-funds/amc/{slug(f.get('amc') or 'Other')}/">{e(f.get('amc', ''))}</a> · {'benchmark: the median arbitrage fund' if arb and not f.get('benchmark') else ('benchmark: ' + e(BL)) if BL else 'benchmark ' + e(bench) + ' TRI'} · {num(f.get('age_years'), 1)} years old · AMFI code {f['code']}</p>
{f"<p class='note' style='margin-top:12px'><b>Tax:</b> {e(TAX_TEXT.get(f.get('tax'), ''))}</p>" if f.get('tax') and asset_class(f['category']) in ('Hybrid', 'Debt') else ''}
{plan_html}
<div class="row" style="margin-top:16px"><button class="btn primary" type="button" id="addCmp" data-code="{f['code']}">Add to compare</button>{twin_btn}<a class="btn" href="{wa_link(f"Hello Aeterna, I'd like to ask about {f['_name']} ({f['plan_type']} plan).")}" target="_blank" rel="noopener">Ask about this fund on WhatsApp</a></div>
<div class="grid g2" style="margin-top:24px;align-items:stretch">
 <div class="card" style="display:grid;gap:22px;align-content:start"><div class="navbox" style="align-items:flex-start"><div><div class="muted" style="font-size:13px">NAV on {dmy(f.get('nav_date'))}</div><div class="big">{inr2(f.get('nav_latest'))}</div></div>{day_html}<div><div class="muted" style="font-size:13px">Expense ratio</div><div class="mono" style="font-size:20px">{num(f.get('ter'), 2)}%</div>{f"<div class='muted' style='font-size:12px'>fund fee {num(f.get('ter_base'), 2)}%, the rest trading taxes and costs</div>" if arb and f.get('ter_base') is not None else ""}</div><div><div class="muted" style="font-size:13px">{aum_label(f)}</div><div class="mono" style="font-size:20px">{cr(f.get('aum_cr'))}</div></div></div>{ret_tiles(f)}</div>
 <div class="card row" style="gap:18px;align-items:center">{MV.ring(f.get('score'), f.get('tier')) if rated and (f.get('peer_count') or 0) > 1 else ''}<div style="flex:1;min-width:200px"><div>{tier_badge(f.get('tier'), True)}</div><b style="display:block;margin-top:8px">Track-record rating{rate_head}</b><p class="muted" style="font-size:14px;margin-top:4px">{rate_text}</p>{cap_html}</div></div>
</div>
{fund_story(f)}
{review_status(f, RH.get(str(f["code"])))}
{rh_html}
{fund_chart(f)}
{(lambda ch: f"<div class='mv-sec' id='peers-dots'><h2>Against its peers</h2><p class='muted'>Every {e(f['plan_type'])} plan in {e(f.get('peer_group') or f['category'])}: 3-year return over the index (after expenses) against how much it swung. Colour is the rating; up and to the left is better. Hover or tap a dot for its numbers.</p>{ch}</div>" if ch else "")(MV.peer_dots(PEERS.get((f.get('peer_group'), f['plan_type']), []), e, me=f, label=f"{f['_name']} among its peers"))}
<h2 style="margin-top:36px;font-size:26px" id="returns">Returns against the index</h2>
<div class="tablewrap" style="margin-top:12px"><table><thead><tr><th class="l">Period</th><th>Fund</th><th>Index (TRI)</th><th>Difference</th><th>Rank by return</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="muted" style="font-size:12.5px;margin-top:8px">Growth option, point to point to {dmy(f.get('nav_date'))}; periods over a year are annualised (CAGR). Index returns use the total-return index, which includes dividends. Rank by return: among {e(f['plan_type'])} plans in {e(f.get('peer_group') or f['category'])} with a record for the whole period, by return over the index.</p>
{cat_html}
{CX.fund_sections(Bm, f, funds)}
{liq_html}
{range_html}
<div class="grid g2" style="margin-top:36px;align-items:start"><div><h2 style="font-size:26px">Risk</h2><div class="kv" style="margin-top:12px">{risk}</div>{flow_html if risk.count("<div>") <= 4 else ""}</div>
<div><h2 style="font-size:26px">Portfolio</h2><div style="margin-top:12px">{hold_html}</div>{flow_html if risk.count("<div>") > 4 else ""}</div></div>
{more}
<p class="note" style="margin-top:32px">Data as of {dmy(as_of)}: NAVs from AMFI, index data from NSE Indices, portfolios from {e(f.get('amc', 'the fund house'))}'s monthly disclosure. Updated every weekday. Read the scheme documents before investing.</p>
</div></section>"""
        fund_ld = {"@context": "https://schema.org", "@type": "InvestmentFund", "name": f"{f['_name']} - {f['plan_type']} Plan - Growth",
                   "url": SITE + f["_url"], "category": f["category"],
                   "provider": {"@type": "Organization", "name": f.get("amc", "")},
                   "feesAndCommissionsSpecification": f"Total expense ratio {num(f.get('ter'), 2)}% a year",
                   "identifier": {"@type": "PropertyValue", "propertyID": "AMFI scheme code", "value": str(f["code"])},
                   "description": desc}
        write(f["_url"], page(title, desc, f["_url"], body,
                              (fund_ld, faq_ld, crumbs([("Mutual funds", "/mutual-funds/"), (f["category"], f"/mutual-funds/{slug(f['category'])}/"), (f["_name"], f["_url"])]))))
        urls.append((f["_url"], "daily", "0.7" if f.get("tier") in ("A+", "A", "B", "C") and asset_class(f["category"]) in ("Equity", "Hybrid") else "0.5"))

    # ---- category pages
    cat_cards = []
    for c in cats:
        L = by_cat[c]
        lc = c if c == "ELSS" else c.lower()
        reg = [f for f in L if f["plan_type"] == "Regular"]
        e3 = [f for f in reg if f.get("excess_3Y") is not None]
        beat = sum(1 for f in e3 if f["excess_3Y"] > 0)
        bench = iname(next((f.get("benchmark") for f in L if f.get("benchmark")), None))
        CBL = next((f.get("bench_label") for f in L if f.get("bench_label")), None)
        BPH = ("the median fund in their category" if CBL.startswith("the median") else f"their composite benchmark ({CBL})") if CBL else None
        path = f"/mutual-funds/{slug(c)}/"
        r3 = sorted([f for f in reg if f.get("ret_3Y") is not None], key=lambda f: f["ret_3Y"])
        gap_html = ""
        if len(r3) >= 8 and c not in ("Index Fund", "Sectoral/Thematic", "Arbitrage"):
            lo, hi = r3[0], r3[-1]
            gap = 1e6 * ((1 + hi["ret_3Y"]) ** 3 - (1 + lo["ret_3Y"]) ** 3)
            gap_html = (f"<div class='card' style='margin-top:18px'><div class='big-fig'>₹{gap / 1e5:.1f} lakh</div>"
                        f"<p style='margin-top:6px'>The difference, on ₹10 lakh invested three years ago, between the strongest {e(lc if c != 'ELSS' else c)} fund "
                        f"({pct(hi['ret_3Y'])} a year) and the weakest ({pct(lo['ret_3Y'])} a year). Same category, same SEBI rules, same market. "
                        + (f"<b>{beat} of {len(e3)}</b> funds beat {(e(BPH) if BPH else ('the ' + e(bench) + ' total-return index')) if (bench or BPH) else 'their index'} over the same period." if e3 else "")
                        + "</p><p class='muted' style='font-size:12.5px;margin-top:6px'>Regular plans, to the latest NAV. Past returns, not a forecast.</p></div>")
        grp = made_idx if c == "Index Fund" else made_thm if c == "Sectoral/Thematic" else []
        sub = ("<h2 style='font-size:24px;margin-top:30px'>" + ("By index tracked" if c == "Index Fund" else "By theme") + "</h2><div class='row' style='margin-top:12px;gap:8px;flex-wrap:wrap'>"
               + "".join(f"<a class='btn' href='{pth}'>{e(nm)} <span class='muted'>({n})</span></a>" for nm, pth, n in grp) + "</div>") if grp else ""
        tabs = ""
        arbc = c == "Arbitrage"
        if arbc:
            lq = [f for f in reg if f.get("excess_vs_liquid_post_tax_3y") is not None]
            beat_l = sum(1 for f in lq if f["excess_vs_liquid_post_tax_3y"] > 0)
            if lq:
                gap_html = (f"<div class='card' style='margin-top:18px'><div class='big-fig'>{beat_l} of {len(lq)}</div>"
                            f"<p style='margin-top:6px'>arbitrage funds (Regular plans with 3 years of history) beat the median liquid fund over 3 years <b>after tax</b> for an investor in the 30% slab. "
                            f"Before tax, {sum(1 for f in lq if (f.get('excess_vs_liquid_3y') or 0) > 0)} did.</p>"
                            "<p class='muted' style='font-size:12.5px;margin-top:6px'>Liquid-fund gains taxed at 31.2%, arbitrage gains at 13% (held over a year). Past returns, not a forecast.</p></div>")
        for plan in ("Regular", "Direct") if arbc else ():
            P = sorted([f for f in L if f["plan_type"] == plan], key=lambda f: (tord.get(f.get("tier"), 9), -(f.get("score") or -1), f["name"]))
            trs = "".join(f"<tr><td class='fund l'><a href='{f['_url']}'>{e(f['_name'])}</a><small>{e(f.get('amc', ''))} · {num(f.get('age_years'), 1)} yrs</small></td>"
                          f"<td>{tier_badge(f.get('tier'))}</td><td class='num'>{pct(f.get('ret_1Y'), 2)}</td><td class='num'>{pct(f.get('ret_3Y'), 2)}</td>"
                          f"<td class='num {'pos' if (f.get('excess_vs_liquid_post_tax_3y') or 0) > 0 else 'neg' if f.get('excess_vs_liquid_post_tax_3y') is not None else ''}'>{spct(f.get('excess_vs_liquid_post_tax_3y'), 2)}</td>"
                          f"<td class='num'>{num(f.get('ter_base'), 2)}%</td><td class='num'>{num(f.get('ter'), 2)}%</td><td class='num'>{cr(f.get('aum_cr'))}</td></tr>" for f in P)
            tabs += (f"<h2 style='font-size:24px;margin-top:32px'>{plan} plans ({len(P)})</h2><div class='tablewrap' style='margin-top:12px'><table class='ph-t ph-3 ph-6 ph-7 ph-8'><thead><tr><th class='l'>Fund</th><th>Rating</th><th>1Y return</th><th>3Y return</th><th>3Y vs liquid, after tax</th><th>Fund fee</th><th>Expense ratio</th><th>AUM</th></tr></thead><tbody>{trs}</tbody></table></div>")
        if arbc:
            tabs += ("<p class='muted' style='font-size:12.5px;margin-top:10px'><b>3Y vs liquid, after tax</b>: the fund's 3-year return minus the median liquid fund's, both after tax for the 30% slab. "
                     "<b>Fund fee</b>: the base expense ratio the fund house charges. <b>Expense ratio</b>: AMFI's total, which adds brokerage and statutory levies; for arbitrage funds these are mostly "
                     "securities transaction tax on their trades, already reflected in the returns.</p>")
        for plan in ("Regular", "Direct") if not arbc else ():
            P = sorted([f for f in L if f["plan_type"] == plan], key=lambda f: (tord.get(f.get("tier"), 9), -(f.get("score") or -1), f["name"]))
            trs = "".join(f"<tr><td class='fund l'><a href='{f['_url']}'>{e(f['_name'])}</a><small>{e(f.get('amc', ''))} · {num(f.get('age_years'), 1)} yrs</small></td>"
                          f"<td>{tier_badge(f.get('tier'))}</td><td class='num'>{pct(f.get('ret_3Y'))}</td><td class='num {'pos' if (f.get('excess_3Y') or 0) > 0 else 'neg' if f.get('excess_3Y') is not None else ''}'>{spct(f.get('excess_3Y'))}</td>"
                          f"<td class='num'>{num(f.get('ter'), 2)}%</td><td class='num'>{cr(f.get('aum_cr'))}</td></tr>" for f in P)
            tabs += (f"<h2 style='font-size:24px;margin-top:32px'>{plan} plans ({len(P)})</h2><div class='tablewrap' style='margin-top:12px'><table class='ph-t ph-5 ph-6'><thead><tr><th class='l'>Fund</th><th>Rating</th><th>3Y return</th><th>3Y vs index</th><th>Expense ratio</th><th>AUM</th></tr></thead><tbody>{trs}</tbody></table></div>")
        faq = [(f"What does a {lc} fund invest in?", f"SEBI requires {lc} funds to {CAT_INFO.get(c, 'follow their stated mandate')}."),
               ("Arbitrage fund or liquid fund?", "Before tax, liquid funds have usually earned a little more. Arbitrage funds are taxed as equity (12.5% on gains held over a year, beyond ₹1.25 lakh), liquid funds at your slab rate, so for investors in the higher slabs who hold for over a year, arbitrage funds have usually come out ahead after tax. Liquid funds suit money you may need within days; arbitrage funds suit a few months or more."),
               ("How are arbitrage funds rated?", "Against each other, Regular with Regular and Direct with Direct: return over the Nifty 50 Arbitrage index (rolling 1-year and 3-year), consistency (how often they stay ahead, volatility, months with a loss), the fund fee, and size, since a very small fund has fewer trades to spread its costs over. To be rated A or A+, a fund must also have beaten the median liquid fund after tax for a top-slab investor.")] if c == "Arbitrage" else [(f"What does a {lc} fund invest in?", f"SEBI requires {lc} funds to {CAT_INFO.get(c, 'follow their stated mandate')}."),
               (f"How many {lc} funds beat their index over 3 years?",
                f"{beat} of {len(e3)} {lc} funds (Regular plans with 3 years of history) beat {(BPH if BPH else ('the ' + bench + ' total-return index')) if (bench or BPH) else 'their index'} over the 3 years to {dmy(as_of)}." if e3 else "Not enough funds have 3 years of history yet."),
               ("How are these funds rated?", "Each fund is compared only with funds in its category and plan type, on its long-run return over the index, risk-adjusted return, consistency, cost and portfolio. The ratings describe the track record so far; our own backtest found they do not predict future returns.")]
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
        desc = (f"All {len(L)} arbitrage mutual fund plans in India compared: track-record ratings, returns vs liquid funds before and after tax, fund fees and AUM. Updated daily.")[:300] if arbc else \
            (f"All {len(L)} {lc} mutual fund plans in India compared: track-record ratings, 3-year returns vs "
                f"{BPH if BPH else bench + ' TRI' if bench else 'their index'}, expense ratios and AUM. {beat} of {len(e3)} Regular plans beat the index over 3 years. Updated daily.")[:300]
        _mvk, _mvs = MV.category_block(c, L, e, dmy(as_of), (BPH if BPH else ('the ' + bench + ' total-return index')) if (bench or BPH) else ('the median arbitrage fund' if arbc else 'its index'))
        body = MV.CSS + CH.assets() + f"""<section class="band" style="padding-top:28px"><div class="wrap">
<nav aria-label="Breadcrumb" class="muted" style="font-size:13.5px"><a href="/mutual-funds/">Mutual funds</a> › {e(c)}</nav>
<div class="mv-hero"><div><div class="eyebrow" style="margin-top:14px">Mutual fund category · {e(asset_class(c))}</div><h1 style="font-size:clamp(30px,4vw,44px);margin-top:8px">{e(c)} funds in India</h1>
<p class="lede" style="margin-top:12px">{len(L)} plans ({len(reg)} Regular, {len(L) - len(reg)} Direct), rated on their track record against {(e(BPH) if BPH else ('the ' + e(bench) + ' total-return index')) if (bench or BPH) else ('the median arbitrage fund' if arbc else 'their index')}{', liquid funds' if arbc else ''} and their peers. Data as of {dmy(as_of)}.</p>
<p style="margin-top:14px">{e(CAT_PITCH.get(c, ''))} SEBI requires {e(c if c == 'ELSS' else lc)} funds to {e(CAT_INFO.get(c, 'follow their stated mandate'))}.</p></div>{ILL.hero("dots")}</div>
{_mvk}
{MV.nav([("dots", "At a glance"), ("leaders", "What separates the leaders"), ("funds", "Every fund"), ("faq", "Questions")] if _mvs else [("leaders", "What separates the leaders"), ("funds", "Every fund"), ("faq", "Questions")])}
{gap_html}
{_mvs}
<div id="leaders" class="mv-sec" style="margin-top:0">{leaders_story(c, L)}</div>
<div class="row" style="margin-top:16px">{f'<a class="btn primary" href="{made_top[c]}">Top-rated {e(lc)} funds this month</a>' if c in made_top else ''}<a class="btn{' primary' if c not in made_top else ''}" href="/?cat={e(c)}#ratings">Sort and filter interactively</a>{f'<a class="btn" href="{Bm.MADE_YEARS[c]}">Returns year by year</a>' if c in getattr(Bm, "MADE_YEARS", {}) else ''}<a class="btn" href="/#compare">Compare funds</a><a class="btn" href="{wa_link(f"Hello Aeterna, I'd like help choosing a {c} fund.")}" target="_blank" rel="noopener">Ask us on WhatsApp</a></div>
<div id="funds" class="mv-sec" style="margin-top:0">{sub}{tabs}</div>
{(lambda gl: f'<p style="margin-top:24px"><b>Guides:</b> ' + ' · '.join(f'<a href="{g if g.startswith("/") else "/learn/" + g + "/"}">{e(t)}</a>' for g, t in gl) + '</p>' if gl else '')(CAT_GUIDES.get(c, []))}
<h2 style="font-size:24px;margin-top:36px;scroll-margin-top:90px" id="faq">Common questions</h2>{''.join(f'<details class="faq"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faq)}
<p class="note" style="margin-top:28px">Ratings describe past track records and are not a recommendation to buy or sell. Read the scheme documents before investing.</p>
</div></section>"""
        write(path, page(f"{c} mutual funds: top-rated by track record, {mon(as_of[:7]) if as_of else ''}".replace("Index Fund mutual funds", "Index funds").replace("Sectoral/Thematic mutual funds", "Sectoral and thematic funds") + " | Aeterna Wealth", desc, path, body,
                         (faq_ld, crumbs([("Mutual funds", "/mutual-funds/"), (c, path)]))))
        urls.append((path, "daily", "0.8"))
        sub_line = (f"{len(L)} plans · {beat_l} of {len(lq)} beat liquid funds after tax over 3Y" if arbc and lq else
                    f"{len(L)} plans · {beat} of {len(e3)} beat the index over 3Y" if e3 and not arbc else f"{len(L)} plans")
        cat_cards.append((asset_class(c), f"<a class='card stack sol' href='{path}' style='gap:6px;text-decoration:none;color:inherit'><b style='font:500 18px var(--f-display)'>{e(c)}</b><span class='muted' style='font-size:14px'>{sub_line}</span></a>"))

    hub_sections = ""
    for ac, blurb in ASSET_CLASSES:
        cards = [h for a, h in cat_cards if a == ac]
        n_ac = sum(1 for f in funds if asset_class(f["category"]) == ac)
        cnt = f" <span class='muted' style='font-size:16px;font-weight:400'>{n_ac:,} plans</span>" if n_ac else ""
        hub_sections += (f"<h2 id='{ac.lower()}' style='font-size:28px;margin-top:34px;display:flex;align-items:center;gap:12px'>{ILL.icon({'Equity': 'growth', 'Hybrid': 'scale', 'Debt': 'shield'}.get(ac, 'coins'), 44)}<span>{ac} funds{cnt}</span></h2>"
                         f"<p class='muted' style='margin-top:6px'>{e(blurb)}</p>"
                         + (f"<div class='grid g3' style='margin-top:16px'>{''.join(cards)}</div>" if cards else ""))
    body = f"""<section class="band" style="padding-top:28px"><div class="wrap">
{MV.CSS}{CH.assets()}<div class="mv-hero"><div><div class="eyebrow">Mutual fund research</div><h1 style="font-size:clamp(30px,4vw,44px);margin-top:8px">Mutual funds in India, compared</h1>
<p class="lede" style="margin-top:12px">{len(funds):,} plans in {len(cats)} categories, each measured against the right yardstick and against its peers: returns, risk, cost, holdings and a track-record rating. Built from AMFI, NSE Indices and fund-house data, refreshed every weekday; data as of {dmy(as_of)}.</p></div>{ILL.hero("rings")}</div>
{MV.EXPLORER}
{hub_sections}
<div class="card row" style="margin-top:26px;justify-content:space-between;gap:14px;flex-wrap:wrap"><div><b style="font:500 18px var(--f-display)">Rather have us choose for you?</b><p class="muted" style="margin:4px 0 0;font-size:14px">We use this data to pick a small set of funds for your goals and review them every year.</p></div><a class="btn primary" href="/invest/mutual-funds/">Mutual fund investing with Aeterna</a></div>
<h2 style="font-size:24px;margin-top:34px">Top-rated this month</h2><p class="muted" style="margin-top:6px">The funds rated A+ or A in each category, with why, what changed and how much they overlap.</p>
<div class="row" style="margin-top:12px;gap:8px;flex-wrap:wrap">{''.join(f"<a class='btn' href='{pth}'>{e(cc)}</a>" for cc, pth in made_top.items())}</div>
<p style="margin-top:24px">Also: <a href="/mutual-funds/amc/">funds by fund house</a> · <a href="/mutual-funds/index-fund/">index funds by index</a> · <a href="/insights/">insights</a> · <a href="/calculators/">calculators</a></p>
<p class="muted" style="margin-top:10px">Prefer a spreadsheet? Download <a href="/data/funds.csv">all funds as CSV</a>. See <a href="/method/">how the ratings work</a>.</p>
</div></section>"""
    (DIST / "data").mkdir(parents=True, exist_ok=True)
    (DIST / "data" / "dots.json").write_text(json.dumps(MV.dots_data(funds, asset_class), separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    write("/mutual-funds/", page("Every mutual fund in India compared: ratings, returns and costs | Aeterna Wealth",
                                 f"Compare {len(funds):,} Indian mutual fund plans, equity, index and arbitrage funds: track-record ratings, returns vs the right yardstick, risk, expense ratios and holdings. Updated every weekday.",
                                 "/mutual-funds/", body, (crumbs([("Mutual funds", "/mutual-funds/")]),)))

    # ---- the app (home page) with full head
    home_desc = ("Aeterna Wealth looks after a family’s investments by written rules: mutual funds first; bonds, PMS and AIFs when they fit. "
                 "Ask for a free written review.")
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "@id": SITE + "/#website", "name": "Aeterna Wealth", "alternateName": ["aeternawealth.com", ORG["name"]], "url": SITE + "/",
               "publisher": {"@id": SITE + "/#org"},
               "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": SITE + "/?q={search_term_string}"},
                                   "query-input": "required name=search_term_string"}}
    app_body = app.replace('<title>Aeterna Wealth</title>', '', 1).replace('<!-- FONTS -->', FONT_HEAD, 1)
    _t_old = "home:'Aeterna Wealth: Mutual funds, rated and chosen for you'"
    assert _t_old in app_body, "app.html: the home view's title moved"
    app_body = app_body.replace(_t_old, "home:" + json.dumps(HOME_TITLE.replace(" | Aeterna Wealth", "")), 1)   # the app sets document.title per view
    app_body, home = home_view(app_body, funds, meta)
    app_body = re.sub(r'<meta name="description"[^>]*>', '', app_body, count=1)
    app_body = re.sub(r'<meta name="claude:[^>]*>\s*', '', app_body)
    _f0, _f1 = app_body.index('<footer class="site">'), app_body.index('</footer>') + len('</footer>')
    app_body = app_body[:_f0] + footer() + app_body[_f1:]   # one footer for every page
    _h = app_body.index('<div class="regstrip">')   # the app's stylesheet belongs in <head>, not the top of <body>
    app_head, app_body = app_body[:_h], app_body[_h:]
    import home_page as _HP
    # the home page's own two typefaces load first; the app's (FONT_HEAD) are still declared, and load when one of its views is opened
    _pre = "".join(f'<link rel="preload" href="/fonts/{n}.{_HP.FONT_VER}.woff2" as="font" type="font/woff2" crossorigin>' for n in ("stix-two-text-500", "libre-franklin-var"))
    app_head = _pre + re.sub(r'<link rel="preload" href="/fonts/[^>]+>', '', app_head)
    # before the first paint: the script is there (hx-js), and whether the address asks for one of the app's views (hx-off: the site's header, not the home page's)
    _first = ("<script>(function(){var r=document.documentElement;r.classList.add('hx-js');if(/^#(ratings|compare|fund-|tools-)/.test(location.hash))r.classList.add('hx-off');"
              "else{var m=document.querySelector('meta[name=\"theme-color\"]');if(m)m.content='#0b4a3c'}})();</script>")
    index = ('<!doctype html>\n<html lang="en-IN" data-theme="light"><head>'
             + head(HOME_TITLE, home_desc, "/", (ORG_LD, site_ld, home["faq_ld"]))
             + '<style>:root{padding-top:env(safe-area-inset-top);padding-bottom:env(safe-area-inset-bottom)}[hidden]{display:none!important}img{max-width:100%}</style>'
             + app_head + '<style>' + (S / "home" / "home.css").read_text(encoding="utf-8") + '</style>' + _first + '</head><body>\n'
             + home["top"] + "\n" + app_body.replace("</body>", "", 1).replace("</html>", "", 1).rstrip()
             + "\n" + home["bottom"] + '\n<script>' + (S / "home" / "home.js").read_text(encoding="utf-8") + '</script>'
             + '\n</body></html>\n')
    (DIST / "index.html").write_text(index, encoding="utf-8")

    # ---- data for the app + open data
    for fp in (S / "data").rglob("*.json"):
        dst = DIST / "data" / fp.relative_to(S / "data")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(fp, dst)
    # the browser copy of funds.json: drop fields the app never reads and trim float noise (about 13% less to download).
    # The fund pages, the audit and build_series read site/data/funds.json, which keeps everything.
    unused = {"behind_index_3y", "cash_other_pct", "excess_vs_liquid_1y", "excess_vs_liquid_post_tax_1y", "nav_prev_date",
              "one_month_gain", "one_month_lead", "protocol", "roll3y_excess_median", "worst_day_3y"}

    def _slim(k, v):
        if isinstance(v, float):
            return round(v) if k.startswith("aum") else round(v, 2) if k == "age_years" else round(v, 4)
        return v
    (DIST / "data" / "funds.json").write_text(json.dumps([{k: _slim(k, v) for k, v in f.items() if k not in unused} for f in json.loads((S / "data" / "funds.json").read_text())],
                                                         separators=(",", ":")), encoding="utf-8")
    # the home page's copy (Dec 2026): only the fields the home view and search read. The full funds.json (about 600 KB
    # compressed) is fetched only when a visitor opens the ratings, compare or fund views of the app
    lite = ("code", "name", "amc", "category", "plan_type", "tier", "score", "excess_3Y", "ret_3Y", "benchmark", "bench_label", "asset_class", "aum_cr",
            "excess_1M", "ret_1M", "nav_chg_1d", "peer_rank", "peer_count", "peer_group", "gate", "age_years")
    (DIST / "data" / "funds-lite.json").write_text(json.dumps([{k: _slim(k, f.get(k)) for k in lite if f.get(k) is not None}
                                                               for f in json.loads((S / "data" / "funds.json").read_text())], separators=(",", ":")), encoding="utf-8")
    cols = ["code", "name", "amc", "category", "plan_type", "benchmark", "tier", "score", "peer_rank", "peer_count", "nav_latest", "nav_date",
            "ter", "aum_cr", "ret_1M", "ret_3M", "ret_YTD", "ret_6M", "ret_1Y", "ret_3Y", "ret_5Y", "excess_1Y", "excess_3Y", "excess_5Y", "max_drawdown_5y",
            "upside_capture_3y", "downside_capture_3y", "info_ratio_3y", "alpha_3y"]
    with open(DIST / "data" / "funds.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols + ["url"])
        for f in funds:
            w.writerow([f.get(c, "") for c in cols] + [SITE + f["_url"]])

    # ---- /links/: the link in the Instagram (and other social) bio; kept out of search
    L = [("/invest/portfolio-review/", "Free portfolio review", "Send us what you hold; we show how each fund rates"),
         ("/#ratings", "Mutual fund ratings", "Every fund, rated against its index and peers every month"),
         ("/mutual-funds/what-funds-bought-sold/", "What fund managers bought and sold", "This month's buys, sells, new bets and exits"),
         ("/income-tax/advance-tax-calculator/", "Advance tax calculator", "What to pay by each instalment"),
         ("/income-tax/calculator/", "Income tax calculator", "Old vs new regime, tax year 2026-27"),
         ("/plan/", "Money Plan", "How much to invest, and where. Free"),
         ("/mutual-funds/crowded-stocks/", "Crowded stocks", "What mutual funds own most of"),
         ("https://wa.me/918595993600?text=" + "Hi%2C%20I%20found%20you%20on%20Instagram.", "Chat on WhatsApp", ORG["phone"])]
    btn = "".join(f"<a class='card stack' href='{u}' style='gap:2px;text-decoration:none;color:inherit;text-align:center;padding:16px'"
                  + (" target='_blank' rel='noopener'" if u.startswith("http") else "")
                  + f"><b style='font:500 18px var(--f-display)'>{e(t)}</b><span class='muted' style='font-size:13.5px'>{e(d)}</span></a>" for u, t, d in L)
    write("/links/", page("Aeterna Wealth: links", "Aeterna Wealth's most-used pages: fund ratings, free portfolio review, tax calculators and market data.", "/links/",
          "<section class='band' style='padding-top:32px'><div class='wrap' style='max-width:560px'>"
          "<h1 style='font-size:32px;text-align:center'>Aeterna Wealth</h1>"
          f"<p class='lede' style='text-align:center;margin-top:8px'>Mutual funds, rated and chosen with numbers. {e(ORG['arn'])}.</p>"
          f"<div class='stack' style='gap:12px;margin-top:24px'>{btn}</div></div></section>"))

    # ---- sitemap, robots, llms
    today = str(date.today())
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{as_of or today}</lastmod><changefreq>{cf}</changefreq><priority>{pr}</priority></url>\n" for u, cf, pr in urls if u not in NOINDEX_PATHS)
                                      + "</urlset>\n", encoding="utf-8")
    (DIST / "robots.txt").write_text(
        "User-agent: *\nDisallow: /\n" if not LAUNCHED else
        "User-agent: *\nAllow: /\n\n# Search engines and AI assistants are welcome to read and cite the fund data\n"
        + "".join(f"User-agent: {b}\nAllow: /\n" for b in ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-Web",
                                                             "PerplexityBot", "Google-Extended", "Applebot", "Applebot-Extended", "CCBot", "DuckDuckBot"])
        + f"\nSitemap: {SITE}/sitemap.xml\n")
    about = (f"> {ORG['name']} (Aeterna Wealth) is a firm in New Delhi, India, that looks after what a family has invested, by written rules: "
             "mutual funds first, and bonds, PMS and AIFs when they fit. Nothing a family holds is changed without a stated reason, and the tax on a change is worked out first. "
             "It publishes research on portfolio management services (PMS). "
             f"It is an AMFI-registered mutual fund distributor ({ORG['arn']}); it is not a SEBI-registered investment adviser "
             "and does not advise on individual listed shares. Website: aeternawealth.com. Its website compares every Indian equity and index mutual fund using public data from AMFI, NSE Indices and fund houses: track-record ratings, returns against "
             "total-return indices, risk, costs and holdings for every Indian equity and index mutual fund, updated every weekday. "
             "It also publishes, for each listed Indian stock, which mutual fund schemes hold it and which bought or sold it last month, "
             "from the funds' monthly portfolio disclosures; and free income tax calculators for individuals. "
             "Ratings describe past track records and are not forecasts or investment advice.")
    links = "\n".join(f"- [{c} funds]({SITE}/mutual-funds/{slug(c)}/)" for c in cats)
    llms = (f"# Aeterna Wealth\n\n{about}\n\nContact: {ORG['phone']} · {ORG['email']} · {ORG['street']}, {ORG['city']} {ORG['pin']}\n"
            + ("Profiles: " + ", ".join(SOCIAL) + "\n" if SOCIAL else "")
            + f"\n## Free written review\n- [Free review of a family's mutual funds and their tax]({SITE}/invest/portfolio-review/): a chartered accountant reviews every "
            "mutual fund a family holds (each member's CAS) against its index and peers, and the tax on each purchase, in writing, free.\n"
            + f"\n## Fund data\n- [All categories]({SITE}/mutual-funds/)\n{links}\n\n## Downloadable data\n- [All funds, latest metrics (CSV)]({SITE}/data/funds.csv)\n"
            f"- [All funds (JSON)]({SITE}/data/funds.json)\n- [Data dates and sources (JSON)]({SITE}/data/meta.json)\n- [This month's insights (JSON)]({SITE}/data/insights.json)\n\n"
            f"## Market data (from mutual funds' monthly portfolios)\n- [Which mutual funds hold a stock: one page per listed stock]({SITE}/mutual-funds/holding/)\n"
            f"- [What fund managers bought and sold this month]({SITE}/mutual-funds/what-funds-bought-sold/)\n- [Crowded stocks: what funds own most of]({SITE}/mutual-funds/crowded-stocks/)\n"
            f"- [Where the money is going: net flows by category and fund house]({SITE}/mutual-funds/money-flows/)\n- [Fund houses and how tightly each house's funds move together]({SITE}/mutual-funds/amc/)\n\n"
            f"## Income tax (tax year 2026-27)\n- [Income tax calculator, old vs new regime]({SITE}/income-tax/calculator/)\n- [Advance tax calculator]({SITE}/income-tax/advance-tax-calculator/)\n"
            f"- [Tax slabs]({SITE}/income-tax/slabs-fy-2026-27/)\n- [Deductions]({SITE}/income-tax/deductions/)\n\n"
            f"## Tools and guides\n- [Calculators: SIP, lump sum, goal, SWP, EMI, inflation, capital-gains tax]({SITE}/calculators/)\n- [Fund houses]({SITE}/mutual-funds/amc/)\n- [Insights]({SITE}/insights/)\n\n"
            f"## How to cite\nCite as: Aeterna Wealth (aeternawealth.com), with the page address and the data date shown on the page. "
            "Ratings are track-record assessments by an AMFI-registered mutual fund distributor, not investment advice.\n\n"
            f"## More\n- [Full text for language models]({SITE}/llms-full.txt)\n- [Method and backtest]({SITE}/method/)\n- [Editorial and corrections policy]({SITE}/editorial-policy/)\n- [About Aeterna Wealth]({SITE}/about/)\n- [Disclosures]({SITE}/disclosures/)\n- [Privacy]({SITE}/privacy/)\n")
    (DIST / "llms.txt").write_text(llms, encoding="utf-8")
    full = [f"# Aeterna Wealth: full reference\n\n{about}\n",
            "## How the ratings work\nFunds are compared only within their SEBI category and plan type (Regular with Regular, Direct with Direct). "
            "Equity funds are measured against their category's total-return index, hybrid funds against a blend of equity and bond yardsticks, "
            "debt funds against the median fund of their category. Every return is taken from the NAV, which is already net of the fund's expenses. "
            "Equity funds use a model chosen for each category from about 40 tested (mainly recent return over the index, capture of market rises, "
            "and the fund's lean towards the part of the market its category allows); hybrid and debt funds are rated on return over their yardstick, "
            "protection in falls and consistency. Equity tiers: A+ = score of 75 or more out of 100, A = 65 or more, then B and C; hybrid, debt and "
            "index funds: A+ = top 10% with a score of 70+, A = top 30% with 55+. Red flags (a SEBI mandate breach in two consecutive portfolios, "
            "deep drawdowns, closet indexing, credit events in debt funds) cap a fund's rating. Ratings are revised on the 11th and 16th of each month. "
            "They describe past track records and are not forecasts or recommendations. Full method and the published backtest: "
            f"{SITE}/method/\n",
            f"## Data sources and schedule\nNAVs: AMFI (daily). Index data: NSE Indices total-return indices (daily). Expense ratios, AUM and "
            f"market-cap classes: AMFI. Holdings: each fund house's monthly portfolio disclosure (refreshed on the 11th and 16th). Latest data: {dmy(as_of)}.\n",
            "## Categories\n"]
    for c in cats:
        L = by_cat[c]
        reg = [f for f in L if f["plan_type"] == "Regular" and f.get("excess_3Y") is not None]
        beat = sum(1 for f in reg if f["excess_3Y"] > 0)
        top = sorted([f for f in L if f["plan_type"] == "Regular" and f.get("score") is not None], key=lambda f: -f["score"])[:5]
        full.append(f"### {c}\nSEBI rule: {CAT_INFO.get(c, '')}. {len(L)} plans. Over 3 years, {beat} of {len(reg)} Regular plans beat the index. "
                    f"Highest track-record scores (Regular plans; not a recommendation): "
                    + "; ".join(f"{f['_name']} ({f['tier']}, 3Y {pct(f.get('ret_3Y'))} vs index {spct(f.get('excess_3Y'))})" for f in top)
                    + f". Page: {SITE}/mutual-funds/{slug(c)}/\n")
    if ins.get("items"):
        full.append("## This month in numbers\n" + "\n".join(f"- {i['title']}: {i['text']}" for i in ins["items"]) + "\n")
    full.append(f"## Disclosures\nMutual fund investments are subject to market risks; read all scheme-related documents carefully. {ORG['name']} "
                f"earns commission from asset management companies on Regular plans, included in each plan's expense ratio; investors pay no separate fee.\n")
    (DIST / "llms-full.txt").write_text("\n".join(full), encoding="utf-8")

    # ---- portfolio check: the visitor's funds, their ratings and what the review rule says
    write("/portfolio-check/", page("Check your mutual fund portfolio | Aeterna Wealth",
        "Add the funds you hold and see each one's rating in its category, what our review rule says, and where your funds overlap.", "/portfolio-check/",
        PC_HTML))

    # ---- client note on the November 2026 ratings change
    write("/ratings-update/", page("Our fund ratings changed in November 2026 | Aeterna Wealth",
        "Why some well-known equity funds now have a lower rating, and what it means if you hold one.", "/ratings-update/",
        "<section class='band'><div class='wrap prose' style='max-width:760px'>"
        "<p class='eyebrow'>Note for clients · November 2026</p><h1>Our fund ratings changed this month</h1>"
        "<p class='lede' style='margin-top:12px'>If a fund you hold now shows a lower rating, there is nothing you need to do today. Here is what changed and why.</p>"
        "<h2>What changed</h2><p>We tested about 40 ways of rating equity funds on eleven years of real data, with the same code that rates funds on this site, "
        "and kept the one whose top-rated funds most often went on to beat their index. Ratings are now set by score: A+ at 75 out of 100 or more, A at 65 or more, "
        "so a category can have several A+ funds, or none in a given month.</p>"
        "<h2>Why some well-known funds moved down</h2><p>The ratings favour funds that have been ahead of their index in recent months and that keep up when the market rises. "
        "Several large, long-established funds have trailed their index lately, so they rank lower for now. A lower rating describes the recent record against the index. "
        "It is not a view on the fund house, and ratings change month to month.</p>"
        "<h2>If you hold a fund now rated B or C</h2><ul>"
        "<li>No action is needed today. Under our review rule a fund comes up for review only after it has been rated below A for 12 months, by when the exit load has ended in almost every equity fund.</li>"
        "<li>For ELSS funds, a review applies only after the 3-year lock-in.</li>"
        "<li>Before any switch we weigh the tax on your gain and your own plan. We go through this with you in your review.</li></ul>"
        "<h2>New investments</h2><p>Under the same rule, new money in a category goes to the funds rated A+ in that category at the time.</p>"
        "<h2>What the ratings cannot do</h2><p>Ratings describe the past and are not a forecast. In years when large companies lead the market, "
        "funds rated on recent strength have done no better than the rest. We publish these limits, and the full test results, on the "
        "<a href='/method/'>Method page</a>.</p>"
        "<p style='margin-top:20px'><a class='btn' href='/contact/'>Talk to us about your funds</a></p>"
        "<p class='muted' style='font-size:12.5px;margin-top:24px'>Aeterna Wealth is an AMFI-registered mutual fund distributor (ARN-317889), not an investment adviser. "
        "We earn commission from fund houses on Regular plans. Mutual fund investments are subject to market risks; read all scheme-related documents carefully.</p>"
        "</div></section>"))

    # ---- 404 and domain
    write("/404.html", page("Page not found | Aeterna Wealth", "This page does not exist.", "/404.html",
                            "<section class='band'><div class='wrap'><h1>Page not found</h1><p class='lede' style='margin-top:12px'>The page you asked for isn't here. "
                            "Try the <a href='/mutual-funds/'>fund categories</a>, the <a href='/#tools'>calculators</a> or the <a href='/'>home page</a>.</p></div></section>"))
    (DIST / "CNAME").write_text("aeternawealth.com\n")
    (DIST / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
    # content fingerprints of every indexable page, so the deploy tells IndexNow only about pages that changed (Nov 2026:
    # it sent all 3,600 URLs on every deploy, several times a day)
    import hashlib as _h
    fp = {}
    for u, _cf, _pr in urls:
        f = DIST / u.strip("/") / "index.html" if u != "/" else DIST / "index.html"
        if u in NOINDEX_PATHS or not f.exists():
            continue
        t = f.read_text(encoding="utf-8", errors="replace")
        t = t[t.find("<main"):t.rfind("</main>")] if "<main" in t else t
        fp[u] = _h.sha1(re.sub(r"\?v=[0-9a-f]+", "", t).encode("utf-8")).hexdigest()[:12]
    (DIST / "data" / "page-hashes.json").write_text(json.dumps(fp, separators=(",", ":")), encoding="utf-8")
    # 301s from the old WordPress site's genuine pages, so any ranking they earned carries over
    # (its ~1,760 injected spam pages are deliberately left to 404 so search engines drop them)
    old = {"/about-us/": "/about/", "/services/": "/invest/", "/offerings/": "/invest/", "/blogs/": "/insights/", "/resources/": "/calculators/",
           "/contact-us/": "/contact/", "/thankyou-page/": "/", "/sip/": "/calculators/sip/", "/lumpsum/": "/calculators/lumpsum/",
           "/terms-conditions/": "/terms/", "/invest/pms/": "/pms/", "/invest/aif/": "/aif/", "/privacy-policy-2/": "/privacy/", 
           "/debt-products/": "/invest/bonds/", "/loan-against-mf/": "/invest/mutual-funds/", "/succession-planning/": "/invest/",
           "/taxation-services/": "/invest/tax-planning/", "/the-magic-of-compounding-let-your-money-work-for-you/": "/calculators/sip/",
           "/mitigating-short-term-market-volatility/": "/insights/", "/tax-efficient-strategies-for-long-term-growth/": "/invest/tax-planning/",
           "/category/blog/": "/insights/", "/wp-sitemap.xml": "/sitemap.xml", "/sitemap_index.xml": "/sitemap.xml",
           "/wp-sitemap-*": "/sitemap.xml"}  # old sub-sitemaps (wp-sitemap-posts-page-1.xml etc.) still listed as referrers in Search Console
    for a, b in MOVED.items():
        old.setdefault(a, b)
    import build_pages as BPG
    for pth in BPG.removed_index_compare_paths(Bm, funds):
        old.setdefault(pth, "/mutual-funds/index-fund/")
    (DIST / "_redirects").write_text("".join(f"{a} {b} 301\n{a.rstrip('/')} {b} 301\n" if a.endswith("/") else f"{a} {b} 301\n" for a, b in old.items()), encoding="utf-8")
    csp = ("default-src 'self'; script-src 'self' 'unsafe-inline' https://static.cloudflareinsights.com https://www.googletagmanager.com; "
           "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; "
           "img-src 'self' data: https://*.google-analytics.com https://www.googletagmanager.com https://stats.g.doubleclick.net https://www.google.com https://www.google.co.in; "
           "connect-src 'self' https://script.google.com https://script.googleusercontent.com https://cloudflareinsights.com https://*.google-analytics.com https://*.analytics.google.com https://www.googletagmanager.com https://stats.g.doubleclick.net https://www.google.com; "
           "frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'; upgrade-insecure-requests")
    (DIST / "_headers").write_text(
        "/*\n"
        f"  Content-Security-Policy: {csp}\n"
        "  X-Frame-Options: DENY\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()\n"
        "  Strict-Transport-Security: max-age=31536000; includeSubDomains\n"
        "  Cross-Origin-Opener-Policy: same-origin\n"
        "/assets/*\n  Cache-Control: public, max-age=3600\n"
        "/data/*\n  Cache-Control: public, max-age=300\n"
        "/og.png\n  Cache-Control: public, max-age=86400\n"
        "/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n"
        # the production *.pages.dev alias serves the same site: keep it out of search so Google indexes one copy
        "https://aeterna-wealth.pages.dev/*\n  X-Robots-Tag: noindex\n", encoding="utf-8")
    print(f"built {DIST}: {len(funds)} fund pages, {len(cats)} categories, {len(urls)} URLs in sitemap, launched={LAUNCHED}")


if __name__ == "__main__":
    main()
