"""Aeterna Tax: /income-tax/ hub, the full calculator and the slab page (FY 2026-27).

The rules live once, in site/tax_engine.js (loaded by the calculator, run by tests/test_tax_engine.py with node).
The slab tables below are printed from the same numbers; the test checks they agree with the engine.
Section numbers are the 1961-Act ones people search for; the Income-tax Act, 2025 keeps the limits under new numbers.
"""
import json
import shutil
from pathlib import Path

from company import lead, links, opening, para, put, tab, ul
from records import crumbs, sect

FY, AY, CHECKED = "2026-27", "2027-28", "25 December 2026"
NEW = [(0, 4e5, 0), (4e5, 8e5, 5), (8e5, 12e5, 10), (12e5, 16e5, 15), (16e5, 20e5, 20), (20e5, 24e5, 25), (24e5, None, 30)]
OLD = {"Below 60": [(0, 2.5e5, 0), (2.5e5, 5e5, 5), (5e5, 10e5, 20), (10e5, None, 30)],
       "60 to 79 (senior citizen)": [(0, 3e5, 0), (3e5, 5e5, 5), (5e5, 10e5, 20), (10e5, None, 30)],
       "80 and above (super senior citizen)": [(0, 5e5, 0), (5e5, 10e5, 20), (10e5, None, 30)]}

FIELDS = [  # id, label, group, default, hint
    ("age", "Your age on 31 March 2027", "You", "<60", [("<60", "Below 60"), ("60-79", "60 to 79"), ("80+", "80 or above")]),
    ("resident", "Residential status", "You", "1", [("1", "Resident in India"), ("0", "Non-resident (NRI)")]),
    ("salary", "Gross salary or pension, before any deduction", "Salary", 1500000, "Include allowances, bonus and taxable perquisites"),
    ("basic", "Basic pay + DA (for HRA and employer NPS)", "Salary", 600000, ""),
    ("hraRecd", "HRA received", "Salary", 0, ""),
    ("rent", "Rent you pay in a year", "Salary", 0, ""),
    ("metro", "You live in", "Salary", "0", [("0", "Other city"), ("1", "Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Pune or Ahmedabad")]),
    ("profTax", "Professional tax paid", "Salary", 2500, "Old regime only, up to ₹2,500"),
    ("employerNPS", "Employer's contribution to your NPS", "Salary", 0, "Allowed in both regimes: 14% of basic + DA in the new, 10% in the old"),
    ("selfInterest", "Home-loan interest, home you live in", "House property", 0, "Old regime only, up to ₹2 lakh"),
    ("letRent", "Rent received from a let-out property", "House property", 0, ""),
    ("municipal", "Municipal tax paid on it", "House property", 0, ""),
    ("letInterest", "Home-loan interest on the let-out property", "House property", 0, ""),
    ("business", "Business or professional income (net profit)", "Other income", 0, "For presumptive 44ADA, enter 50% of receipts"),
    ("interestSav", "Savings account interest", "Other income", 10000, ""),
    ("interestFD", "FD, RD and bond interest", "Other income", 0, ""),
    ("dividends", "Dividends", "Other income", 0, "At your slab; 20% for a non-resident"),
    ("otherIncome", "Other income (gifts above ₹50,000, family pension and the like)", "Other income", 0, ""),
    ("stcg111A", "Short-term gains: equity funds and listed shares (held 12 months or less)", "Capital gains", 0, "Taxed at 20%"),
    ("ltcg112A", "Long-term gains: equity funds and listed shares (held over 12 months)", "Capital gains", 0, "12.5% above ₹1.25 lakh"),
    ("ltcgOther", "Long-term gains: property, gold, unlisted shares, listed bonds", "Capital gains", 0, "12.5%, without indexation"),
    ("stcgSlab", "Gains taxed at your slab: debt funds, unlisted bonds, short-term gains on property and gold", "Capital gains", 0, ""),
    ("vda", "Crypto and other virtual digital assets (gain)", "Capital gains", 0, "Flat 30%, no losses set off"),
    ("lottery", "Lottery, game-show and online-game winnings", "Capital gains", 0, "Flat 30%"),
    ("c80", "80C: EPF, PPF, ELSS, life insurance, home-loan principal, school fees", "Deductions (old regime)", 150000, "Up to ₹1.5 lakh"),
    ("nps1b", "Your own NPS contribution, 80CCD(1B)", "Deductions (old regime)", 0, "Up to ₹50,000, over and above 80C"),
    ("d80self", "Health insurance for self, spouse, children, 80D", "Deductions (old regime)", 25000, "Up to ₹25,000 (₹50,000 if you are a senior)"),
    ("d80parents", "Health insurance for parents, 80D", "Deductions (old regime)", 0, ""),
    ("parentsSenior", "Parents' age", "Deductions (old regime)", "1", [("1", "60 or above (limit ₹50,000)"), ("0", "Below 60 (limit ₹25,000)")]),
    ("e80", "Education-loan interest, 80E", "Deductions (old regime)", 0, "No upper limit"),
    ("g80", "Donations, 80G (eligible amount after the 50% or 100% rule)", "Deductions (old regime)", 0, ""),
    ("u80", "Disability, 80U or 80DD", "Deductions (old regime)", 0, "₹75,000, or ₹1.25 lakh for severe disability"),
    ("otherDed", "Other deductions", "Deductions (old regime)", 0, ""),
]


def _inp(B, f):
    i, label, _g, d, h = f
    if isinstance(h, list):
        return (f"<label class='field'><span>{B.e(label)}</span><select id='{i}'>"
                + "".join(f"<option value='{k}'{' selected' if k == d else ''}>{B.e(t)}</option>" for k, t in h) + "</select></label>")
    return (f"<label class='field'><span>{B.e(label)}</span><input type='number' inputmode='numeric' id='{i}' min='0' step='1000' value='{d}'>"
            + (f"<small>{B.e(h)}</small>" if h else "") + "</label>")


def _form(B):
    groups, out = [], []
    for f in FIELDS:
        if f[2] not in groups:
            groups.append(f[2])
    for k, g in enumerate(groups):
        out.append(f"<details class='grpd'{' open' if k < 2 else ''}><summary>{B.e(g)}</summary><div class='stack'>"
                   + "".join(_inp(B, f) for f in FIELDS if f[2] == g) + "</div></details>")
    return "".join(out)


def slabs(S):
    L = lambda x: "₹" + (f"{x / 1e5:g} lakh" if x else "0")
    return tab(("Taxable income", "Rate"), [(f"{L(lo)} to {L(hi)}" if hi else f"Above {L(lo)}", f"{r}%") for lo, hi, r in S]).replace("rt words", "rt fig")


def slab_sections():
    return (sect("New regime", slabs(NEW), note="The default, for every age.")
            + "".join(sect(f"Old regime, {k[0].lower() + k[1:]}" if not k[0].isdigit() else f"Old regime, age {k}", slabs(v)) for k, v in OLD.items()))


COMMON = [
    ("Rebate", "New regime: no tax if taxable income is up to ₹12 lakh (rebate up to ₹60,000), with relief just above it. Old regime: no tax up to ₹5 lakh (rebate up to ₹12,500). Residents only. In the new regime the rebate does not cover tax on capital gains at special rates; in the old regime it covers all but the 12.5% tax on equity funds and listed shares. We count those gains towards the ₹12 lakh, as the Act is worded; the tax department's return utility for 2025-26 did not, so your final tax can be lower."),
    ("Standard deduction", "₹75,000 in the new regime, ₹50,000 in the old, for salaried people and pensioners."),
    ("Surcharge", "10% of the tax above ₹50 lakh of income, 15% above ₹1 crore, 25% above ₹2 crore, and 37% above ₹5 crore in the old regime only (the new regime stops at 25%). The 25% and 37% lines count only income other than dividends and capital gains taxed at 12.5% or 20%, and the surcharge on the tax on those never exceeds 15%. Marginal relief applies at each step."),
    ("Cess", "4% health and education cess on the tax and surcharge."),
    ("Capital gains", "Equity funds and listed shares: 20% short term, 12.5% long term above ₹1.25 lakh a year, counted after any unused basic exemption. Other long-term gains: 12.5% without indexation. Debt funds purchased from April 2023: your slab rate."),
]

FAQ = [
    ("Which tax regime is better for me in FY 2026-27?", "The new regime is lower for most people because of its wider slabs and the ₹12 lakh rebate. The old regime wins only with large deductions: at a ₹15 lakh salary, more than about ₹5.5 lakh beyond the standard deduction; at ₹25 lakh and above, about ₹8 lakh. The calculator compares both for your own numbers."),
    ("Is income up to ₹12 lakh tax-free?", "In the new regime, yes, for residents with taxable income up to ₹12 lakh, through the rebate. For salaried people that means a salary up to ₹12.75 lakh after the ₹75,000 standard deduction. Capital gains taxed at special rates are not covered by the rebate."),
    ("What deductions are allowed in the new regime?", "The standard deduction (₹75,000), your employer's NPS contribution (up to 14% of basic and DA), and deductions within house property for a let-out home. 80C, 80D, HRA and home-loan interest on a self-occupied home are not allowed."),
    ("Do senior citizens get a higher exemption?", "Only in the old regime: ₹3 lakh at 60 to 79 and ₹5 lakh at 80 and above, for residents. The new regime has one set of slabs for every age. Seniors also get a ₹50,000 deduction for deposit interest under 80TTB and a ₹50,000 health insurance limit under 80D in the old regime."),
    ("How are NRIs taxed?", "On income earned or received in India, at the same slabs, except dividends, which are taxed at 20% or the lower rate in a tax treaty. NRIs do not get the rebate, the higher exemption for seniors, 80TTB, or the use of the unused basic exemption against capital gains."),
    ("What changed with the Income-tax Act, 2025?", "It replaced the 1961 Act from 1 April 2026. It keeps the rates and limits, renumbers the sections, and replaces the old 'previous year' and 'assessment year' with a single tax year: tax year 2026-27 is 1 April 2026 to 31 March 2027, what used to be FY 2026-27 / AY 2027-28. Returns for it are due by 31 July 2027, or 31 August 2027 with business income and no audit."),
    ("What is not included in this calculator?", "Agricultural income, HUFs, firms and companies, alternative minimum tax, foreign tax credits, clubbing of income, set-off of brought-forward losses and the 20% indexed choice for land and buildings, lower treaty rates for NRIs and some rare deductions. If any apply to you, have the result checked."),
    ("When is the last date to save tax for FY 2026-27?", "31 March 2027 for investments and payments that count (80C, 80D, NPS). The return is due by 31 July 2027, or 31 August 2027 with business income and no audit, and advance tax instalments fall on 15 June, 15 September, 15 December and 15 March."),
]

RUN_JS = r"""
const $=s=>document.querySelector(s),inr=v=>(v<0?'− ':'')+'₹'+Math.round(Math.abs(v||0)).toLocaleString('en-IN');
const IDS=__IDS__;
function read(){const p={};for(const i of IDS){const el=$('#'+i);if(!el)continue;p[i]=el.tagName==='SELECT'?el.value:+el.value||0}
 p.resident=p.resident!=='0';p.metro=p.metro==='1';p.parentsSenior=p.parentsSenior==='1';return p}
function row(k,a,b,cls){return `<tr${cls?` class="${cls}"`:''}><td class="l">${k}</td><td class="num">${a}</td><td class="num">${b}</td></tr>`}
function run(){const p=read(),{N,O,best,saving}=txBoth(p);
 $('#txOut').innerHTML=`<div><span>New regime</span><b>${inr(N.payable)}</b></div><div><span>Old regime</span><b>${inr(O.payable)}</b></div><div><span>${saving?'Lower: '+(best==='new'?'new':'old')+' regime':'Same either way'}</span><b>${saving?'saves '+inr(saving):'–'}</b></div>`;
 const R=[['Gross income',inr(N.gross),inr(O.gross)],['Standard deduction',inr(N.std),inr(O.std)],['HRA exemption','–',inr(O.hra)],['House property income (loss)',inr(N.hp),inr(O.hp)],
  ['Deductions',inr(N.ded),inr(O.ded)],['Taxable income at slab rates',inr(N.normal),inr(O.normal)],['Income at special rates (capital gains, crypto)',inr(N.special),inr(O.special)],
  ['Tax at slab rates',inr(N.tN),inr(O.tN)],['Tax at special rates',inr(N.tSpecial),inr(O.tSpecial)],['Rebate',N.reb?'− '+inr(N.reb):'–',O.reb?'− '+inr(O.reb):'–'],
  ['Surcharge',inr(N.sur),inr(O.sur)],['Cess, 4%',inr(N.cess),inr(O.cess)],['Tax payable',inr(N.payable),inr(O.payable)],
  ['Tax as a share of taxable income',(N.eff*100).toFixed(1)+'%',(O.eff*100).toFixed(1)+'%'],['Tax a month',inr(N.payable/12),inr(O.payable/12)]];
 $('#txTbl').innerHTML=`<table><thead><tr><th class="l">FY __FY__</th><th>New regime</th><th>Old regime</th></tr></thead><tbody>${R.map((r,i)=>row(...r,i===12?'tot':'')).join('')}</tbody></table>`;
 $('#txDed').innerHTML=O.D.length?'Counted in the old regime: '+O.D.map(([k,v])=>`${k} ${inr(v)}`).join(', '):'';
 // what could lower the tax
 const T=[],room=Math.max(0,150000-Math.min(p.c80,150000));
 if(room>0){const O2=txCompute({...p,c80:150000},'old'),s=O.payable-O2.payable;
  if(s>0)T.push(O2.payable<N.payable?`Filling 80C with another ${inr(room)} (for example in an <a href="/mutual-funds/elss/">ELSS fund</a>) would cut old-regime tax by ${inr(s)} and make the old regime the lower one.`:`Another ${inr(room)} in 80C would cut old-regime tax by ${inr(s)}, but the new regime would still be lower, so it would save you nothing.`)}
 if(!p.nps1b){const O3=txCompute({...p,nps1b:50000},'old'),s=O.payable-O3.payable;if(s>0&&O3.payable<N.payable)T.push(`₹50,000 in NPS under 80CCD(1B) would save ${inr(s)} in the old regime.`)}
 if(p.salary>0&&!p.employerNPS&&p.basic>0){const k=Math.round(.14*p.basic),N4=txCompute({...p,employerNPS:k},'new'),s=N.payable-N4.payable;if(s>0)T.push(`If your employer offers NPS, routing ${inr(k)} of your pay into it (14% of basic + DA) would save ${inr(s)} in the new regime too.`)}
 if(p.ltcg112A<125000)T.push(`You can book ${inr(125000-p.ltcg112A)} more of long-term gains on equity funds this year tax-free, by redeeming and investing again before 31 March. <a href="/learn/capital-gains-tax-on-mutual-funds/">How it works</a>.`);
 $('#txTips').innerHTML=T.length?'<h3>Ways to pay less</h3><ul class="pl">'+T.map(t=>`<li>${t}</li>`).join('')+'</ul>':'';}
document.querySelectorAll('#txForm input,#txForm select').forEach(el=>el.addEventListener('input',run));run();
"""

def qa(B, faq):
    return '<div class="qa">' + "".join(f"<h3>{B.e(q)}</h3><p>{B.e(a)}</p>" for q, a in faq) + "</div>"


def app_ld(B, name, path, desc):
    return {"@context": "https://schema.org", "@type": "WebApplication", "name": f"{name} by Aeterna Wealth", "url": B.SITE + path, "applicationCategory": "FinanceApplication", "operatingSystem": "Any",
            "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}, "publisher": {"@id": B.SITE + "/#org"}, "description": desc}


def rules(B):
    return '<ul class="pl">' + "".join(f"<li><b>{B.e(k)}.</b> {B.e(x)}</li>" for k, x in COMMON) + "</ul>"


HOME_ = ("Tax", "/income-tax/")


def tax_pages(B, urls):
    S = Path(__file__).resolve().parent
    eng = (S / "tax_engine.js").read_text(encoding="utf-8")
    import hashlib
    v = hashlib.sha1(eng.encode()).hexdigest()[:10]
    (B.DIST / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(S / "tax_engine.js", B.DIST / "assets" / "tax-engine.js")
    js = RUN_JS.replace("__IDS__", json.dumps([f[0] for f in FIELDS])).replace("__FY__", FY)

    path = "/income-tax/calculator/"
    desc = (f"Free income tax calculator for tax year {FY} under the Income-tax Act, 2025: salary, HRA, house property, business, "
            "capital gains and every deduction, old and new regime side by side, for residents, NRIs and senior citizens.")
    body = opening("Old regime or new?", f"Fill in what applies to you and leave the rest at zero. Your tax for tax year {FY} appears in both regimes, with what would lower it.", (HOME_,))
    body += f"""<div class="wrap"><div class="tool" id="txForm"><div>{_form(B)}</div>
<div class="stack stay"><div class="out" id="txOut"></div><div id="txTips"></div><div class="tablewrap" id="txTbl" tabindex="0"></div><p class="note" id="txDed"></p></div></div>
<noscript><p class="note">This calculator needs JavaScript; the rules below show the method.</p></noscript></div>"""
    body += sect("How it is worked out", '<ol class="st"><li>Income under each head: salary after the standard deduction (and HRA and professional tax in the old regime), house property, business, capital gains, and the rest.</li>'
                 "<li>Deductions come off income taxed at slab rates, most of them in the old regime only. They never reduce gains taxed at their own rates.</li>"
                 "<li>Slab income is taxed at the slabs; capital gains, crypto and winnings at their own rates. A resident whose slab income is below the exemption limit uses the unused part against capital gains.</li>"
                 "<li>Then the rebate, the surcharge with its relief, and the 4% cess.</li></ol>")
    body += sect("The rules it uses", rules(B), note=f'Under the Income-tax Act, 2025, checked {CHECKED}. Deductions are shown by the names people know, such as 80C. <a href="/income-tax/slabs-fy-2026-27/">The slabs</a>')
    body += sect("Questions people ask", qa(B, FAQ))
    body += f'<script src="/assets/tax-engine.js?v={v}"></script><script>{js}</script>'
    put(B, urls, path, f"Income tax calculator {FY}: old vs new regime", desc, body, "Income tax calculator", "0.9", (HOME_,), (app_ld(B, f"Income tax calculator {FY}", path, desc),))

    import tax_deductions as TD
    TD.deduction_pages(B, urls, {}, v)
    import tax_advance as TA
    TA.advance_page(B, urls, v)

    body = opening("What are the slabs?", "In the new regime, which applies unless you choose the old one, a resident pays nothing on income up to ₹12 lakh, or ₹12.75 lakh of salary. The old regime keeps its slabs and its deductions.", (HOME_,),
                   f'<p class="ro-go"><a class="act" href="{path}">Work out your tax</a></p>')
    body += slab_sections() + sect("Rebate, surcharge, cess and gains", rules(B), note=f"Checked {CHECKED}.") + sect("Questions people ask", qa(B, FAQ[1:2] + FAQ[3:6]))
    put(B, urls, "/income-tax/slabs-fy-2026-27/", f"Income tax slabs {FY}: new and old regime", f"Income tax slab rates for tax year {FY}: the new regime, the old regime for every age, the ₹12 lakh rebate, surcharge, cess and capital gains rates.",
        body, f"Slabs {FY}", "0.8", (HOME_,))
    hub(B, urls)


def hub(B, urls):
    dates = [("15 March 2027", "Last instalment of advance tax. By now, all of the year’s tax is paid."), ("31 March 2027", "Last day to use this year’s ₹1,25,000 of tax-free gain, and for old-regime savings such as ELSS and PPF. For the years before: last day to correct the FY 2025-26 return, with a fee of ₹1,000 or ₹5,000, and to file an updated return for FY 2021-22."), ("31 July 2027", "Last day to file the return, if you have no business income."), ("31 August 2027", "The same, with business or professional income and no audit."), ("31 December 2027", "Last day for a late return, or to correct one without a fee.")]
    body = opening("Tax is mostly a matter of dates.", "What you pay on an investment depends on when you purchased it, when you redeem it, and which side of 31 March that falls. These pages are for tax year 2026-27, the first under the Income-tax Act, 2025.")
    body += '<div class="wrap">' + links([("/income-tax/calculator/", "Old regime or new?", "Your tax in both, side by side: salary, rent, business, capital gains, deductions."), ("/calculators/capital-gains-tax/", "What is the tax on this gain?", "Funds, bonds and unlisted shares."),
                                          ("/learn/capital-gains-tax-on-mutual-funds/", "How are mutual funds taxed?", "The rates, the one-year line, and what a SIP does to it."), ("/income-tax/advance-tax-calculator/", "How much advance tax, and by when?", "The four dates, what to pay next, and the interest if you are late."),
                                          ("/income-tax/slabs-fy-2026-27/", "What are the slabs?", "Both regimes, every age, with the rebate and surcharge."), ("/income-tax/deductions/", "What can I deduct?", "80C, 80D, HRA, home loan, NPS: the limit, and the regime it needs.")]) + "</div>"
    body += sect("Dates to remember", tab(("By", "What"), dates).replace('class="rt words"', 'class="rt words dates"'), note=f"Under current rules, checked {CHECKED}. The department sometimes extends a date.")
    body += sect("How investments are taxed", tab(("", "Held a short time", "Held longer"), (("Equity funds and listed shares", "20%, up to 12 months", "12.5% above ₹1,25,000 a year"), ("Debt funds purchased from 1 April 2023", "At your slab", "At your slab"), ("Hybrid funds that are neither, and gold funds that invest in gold ETFs", "At your slab, up to 24 months", "12.5%"), ("Gold ETFs, listed bonds", "At your slab, up to 12 months", "12.5%"), ("Unlisted bonds and debentures", "At your slab", "At your slab"), ("PMS", "As if you held each share yourself", "The same"))) + '<p class="rs-n">Before surcharge and the 4% cess.</p>')
    put(B, urls, "/income-tax/", "Income tax and capital gains, tax year 2026-27", "Income tax for tax year 2026-27 under the Income-tax Act, 2025: both regimes compared, slabs, deductions, advance tax dates, and how funds, bonds and PMS are taxed.", body, "Tax", "0.9")
