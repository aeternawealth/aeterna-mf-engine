"""Every hand-made page on the site, once (Jan 2027). The bar's menu, the footer, the search box, the "Part of" lines and
the old-address redirects read this file, so names cannot drift. Add a page here before you build it.

- PAGES: address -> name, one plain line, everyday search words, parent, and `was` (the address it replaces).
- MENU: the six labels of the bar, each with its columns. The footer uses the same labels and names in the same order.
- link(path, label): a link that is there only if the page is in this build; when(path, html): the same for any piece of HTML.

A page may link to one that another builder has not built yet. link() and when() leave a mark in the HTML, and
build_site.py settles every mark after the last page is written, so build order does not matter. If the new page is
missing but the page it replaces (`was`) is there, the link goes to that one.

NAV=all python3 site/build_site.py shows the whole menu, built or not (to look at the finished menu; never deploy it)."""
import html
import os
import re
from datetime import date

BUILT = None          # set of addresses in this build; None while pages are still being written (or in a test)
ALL = os.environ.get("NAV") == "all"

PAGES = {}


def _p(path, name, line, words="", parent=None, was=None):
    if parent is None:
        bits = path.strip("/").split("/")
        parent = "/" + "/".join(bits[:-1]) + "/" if len(bits) > 1 else "/"
    PAGES[path] = {"name": name, "line": line, "words": words, "parent": parent, "was": was}


# ---- what we do
_p("/invest/", "What we do", "Everything a family holds, looked after by one team", "services invest investment help wealth money manage portfolio where to invest")
_p("/invest/mutual-funds/", "Mutual funds", "Where almost every family begins", "mf mutual fund sip start investing equity fund")
_p("/invest/pms/", "Portfolio managers (PMS)", "From ₹50 lakh, when it adds something", "pms portfolio management service 50 lakh minimum")
_p("/invest/aifs/", "AIFs", "From ₹1 crore, for money that can wait", "aif alternative investment fund private equity private credit venture 1 crore lock-in", was="/aif/")
_p("/invest/bonds/", "Bonds", "Money back on a known day", "bond debenture ncd gsec government security corporate bond yield coupon interest income")
_p("/invest/deposits-and-schemes/", "Deposits and schemes", "FDs, RBI bonds, small savings, NPS", "fd fixed deposit rd recurring ppf nps scss senior citizen savings scheme sukanya post office kisan rbi floating rate bond epf small savings")
_p("/invest/sif/", "SIFs", "Specialised investment funds, from ₹10 lakh", "sif specialised investment fund long short 10 lakh")
_p("/invest/company-money/", "A company’s spare cash", "Where a business keeps money between uses", "company business corporate treasury surplus current account huf partnership llp trust firm idle cash")
_p("/invest/loan-against-mutual-funds/", "A loan against your funds", "Borrowing without redeeming", "loan against mutual funds lamf pledge lien borrow overdraft securities shares emergency")
_p("/invest/living-abroad/", "Investing while living abroad", "Which accounts, and what is allowed", "nri nre nro fcnr abroad dubai usa uk singapore overseas indian oci repatriation fatca kyc")
_p("/invest/overseas/", "Investing overseas", "Owning companies outside India", "us stocks foreign shares lrs gift city international global nasdaq apple tcs remittance overseas fund")
_p("/invest/portfolio-review/", "Your review, in writing", "What to keep, and what to change", "review portfolio check cas statement too many funds clean up mutual fund overlap analysis second opinion")
_p("/invest/portfolio-review/sample/", "A full sample", "Every page of a made-up family’s review", "sample review example report pdf what do i get")
_p("/invest/portfolio-review/family-page/", "The family page", "Everything a family owns and owes, on one private page", "net worth family balance sheet all investments in one place nominee list assets")
_p("/portfolio-tracker/", "Portfolio tracker", "Your money’s whole journey, from your statements", "portfolio tracker cas statement net worth tracker mutual fund tracker track sip returns xirr overlap family app dashboard compare with nifty")
_p("/start/", "When you message us", "What happens, day by day", "start begin onboarding process kyc how does it work first step join new client")
_p("/when/", "When something happens", "Start with the line that sounds like you", "life event situation what now help")
_p("/when/money-in-the-bank/", "A large sum in the bank", "Where it waits, and what comes first", "large sum lump sum lumpsum bonus idle cash savings account maturity windfall 1 crore 50 lakh where to invest business sale")
_p("/when/retiring/", "Retiring", "Turning savings into a monthly income", "retire retirement pension monthly income senior citizen swp gratuity epf withdrawal provident fund vrs gpf dsop vpf leave encashment government defence family pension")
_p("/when/leaving-your-bank/", "Leaving a bank or an app", "Moving, with no gaps and no tax", "bank relationship manager rm change distributor transfer broker arn switch app wealth manager unhappy move folios")
_p("/when/property-sold/", "A property is being sold", "The tax, the dates, and the money", "property flat house land plot sold sell sale home capital gains 54 54ec bonds tds 194ia registry inherited flat gurgaon noida")
_p("/when/someone-has-died/", "Someone has died", "What to do first, and what can wait", "death died nominee transmission claim inheritance will succession legal heir father mother husband wife passed away joint holder")
_p("/when/company-shares/", "Most of it is company shares", "When one name holds too much", "rsu esop espp employer shares company stock vesting vested startup concentrated google microsoft amazon")
_p("/when/studying-abroad/", "A child is going abroad", "Fees in another currency, on fixed dates", "study abroad education foreign university fees tcs lrs remittance child son daughter usa uk canada education loan")
# ---- ratings
_p("/mutual-funds/", "Fund ratings", "Every active fund, rated each month", "fund rating best fund compare nav returns look up a fund rating change upgrade downgrade what changed this month new rating")
_p("/pms/", "All PMS ratings", "Portfolio managers, after their fees", "pms returns rating portfolio manager performance compare pms")
_p("/pms/large-and-multi-cap/", "Large and multi cap", "Larger companies, or a mix of sizes", "pms large cap multi cap flexi")
_p("/pms/mid-and-small-cap/", "Mid and small cap", "Smaller companies, wider swings", "pms mid cap small cap")
_p("/pms/hybrid/", "Hybrid", "Shares with bonds, gold or cash", "pms hybrid multi asset balanced")
_p("/pms/debt/", "Debt", "Bonds and other loans", "pms debt bond fixed income")
_p("/method/", "How we rate", "The rules, and every year of the test", "method methodology how rating works score a+ rules criteria equity hybrid debt pms backtest accuracy results do ratings work track record corrections mistakes rules changed")
# ---- tax
_p("/income-tax/", "Tax", "Rates, dates, and what to keep", "tax income tax itr return tax year 2026-27 income-tax act 2025 section number old new")
_p("/income-tax/capital-gains/", "Tax on investments", "Funds, shares, bonds and gold", "capital gains ltcg stcg tax shares stocks mutual fund gold sgb crypto long term short term set off loss carry forward buyback reit invit 111a 112 112a debt fund tax grandfathering 31 january 2018 futures options f&o fno intraday trading speculative")
_p("/income-tax/property/", "Tax on a flat or land", "The gain, and the four deadlines", "property flat house land plot sold sell sale capital gains indexation 54 54f 54ec 194ia tds home reinvest")
_p("/income-tax/nri/", "Tax for NRIs", "What is deducted, and refunded", "nri non resident live abroad parents in india dubai abroad nre nro tds refund dtaa double tax treaty 195 197 form 13 10f lower deduction certificate residency rnor returning oci")
_p("/income-tax/gifts-and-inheritance/", "Gifts and inheritance", "Mostly not taxed. The later gain is", "gift inheritance will parents wife children minor clubbing huf inherited stamp duty relative nominee died death 56(2)(x) 50000 marriage legal heir pan of deceased")
_p("/income-tax/foreign-shares-and-esops/", "Foreign shares, RSUs, ESOPs", "Taxed twice, reported every year", "rsu esop espp us stocks foreign shares schedule fa form 67 vesting perquisite black money employer stock")
_p("/income-tax/notices/", "A notice from the department", "Most are a mismatch. Each has a date", "notice 143 139 148 ais tis 26as mismatch demand intimation defective scrutiny income tax letter message")
_p("/income-tax/interest-dividends-tds/", "Interest, dividends and TDS", "What is deducted before it reaches you", "tds interest dividend fd fixed deposit 15g 15h 26as ais savings bank interest deducted 194a 194 194ib form 16a rent tcs lrs refund")
_p("/income-tax/dates-and-returns/", "Dates and returns", "What is due, and what delay costs", "due date last date itr filing return belated revised updated advance tax date late fee 31 july income tax return itr1 itr2 itr3 itr4 itr-1 itr-2 itr-u form 16 e-filing efiling 234a 234b 234c 234f 139 refund penalty missed")
_p("/income-tax/slabs-fy-2026-27/", "Slabs and rebate", "Both regimes, every age", "tax slab slabs rate new regime old regime rebate 87a surcharge cess senior citizen super senior 12 lakh 12.75 lakh 115bac basic exemption limit")
_p("/income-tax/deductions/", "Deductions", "The limit, and the regime it needs", "deduction 80c 80d 80ccd 80e 80g 80gg 80tta 80ttb 80u 80dd 80ddb hra home loan nps save tax saving exemption lta standard deduction form 16 investment proof declaration")
_p("/income-tax/calculator/", "Income tax calculator", "Old regime and new, side by side", "income tax calculator old new regime which is better salary compute take home hra 80c 87a tds on salary form 16")
_p("/income-tax/advance-tax-calculator/", "Advance tax calculator", "How much, by which of four dates", "advance tax calculator instalment 234b 234c 15 march june september december interest 208 211 challan 280 e-pay tax")
# ---- calculators
_p("/calculators/", "Calculators", "Questions we are asked, with the working", "calculator calculate compute formula")
_p("/calculators/sip/", "What a monthly amount becomes", "SIP calculator", "sip calculator monthly investment step up systematic compounding")
_p("/calculators/goal/", "How much a month, for a date", "Goal calculator", "goal calculator target house car wedding marriage")
_p("/calculators/child-education/", "What the course will cost", "Education calculator", "child education cost college fees calculator inflation engineering mba abroad")
_p("/calculators/retirement/", "How much is enough to retire", "Retirement calculator", "retirement calculator corpus fire pension how much")
_p("/calculators/monthly-income/", "How long the money will last", "Monthly income (SWP) calculator", "swp calculator monthly income withdrawal pension systematic withdrawal plan how long will money last", was="/calculators/swp/")
_p("/calculators/lump-sum/", "At once, or over months", "Lump sum calculator", "lump sum lumpsum calculator stp at once spread")
_p("/calculators/fd-or-debt-fund/", "Fixed deposit or debt fund", "After tax, side by side", "fd fixed deposit debt fund calculator after tax compare")
_p("/calculators/how-much-could-it-fall/", "How much could it fall", "Your own money, in the falls that happened", "market crash fall risk calculator drawdown 2008 2020 how much can i lose")
_p("/calculators/bond-yield/", "What this bond really pays", "Bond yield calculator", "bond yield calculator ytm coupon price")
_p("/calculators/redeem-or-wait/", "Redeem now, or wait", "What the date does to the tax", "redeem now wait long term short term one year calculator exit load")
_p("/calculators/capital-gains-tax/", "Tax on a gain", "Capital gains calculator", "capital gains tax calculator ltcg stcg shares fund gain")
_p("/calculators/before-31-march/", "Before 31 March", "Gain you can take free of tax", "tax harvesting 1.25 lakh 125000 exempt 31 march ltcg harvest free gain")
_p("/calculators/property-sale/", "Tax when a property is sold", "The tax, and what reinvesting saves", "property flat house sold sell sale calculator indexation 54 54ec capital gain")
_p("/calculators/prepay-or-invest/", "Prepay the loan, or invest", "Home loan calculator", "home loan prepay prepayment emi invest calculator")
_p("/calculators/pms-fees/", "What a PMS fee leaves you", "Fixed, shared, or both", "pms fee calculator profit share hurdle high water mark")
# ---- know-how
_p("/learn/", "Know-how", "What we have learned, worked out from the record", "guide guides learn article question knowledge")
_p("/learn/how-to-choose-a-mutual-fund/", "How do you choose a mutual fund?", "Past the list of last year’s winners", "choose select pick mutual fund which fund first time beginner never invested new to what is sip what is a mutual fund lic policy ulip endowment insurance only fd kyc start small")
_p("/learn/how-many-mutual-funds-should-i-own/", "How many funds are enough?", "What the next one adds", "how many funds too many overlap diversify number")
_p("/learn/sip-vs-lump-sum/", "All at once, or month by month?", "What each is for", "sip or lump sum lumpsum timing invest at once stagger")
_p("/learn/large-sum/", "A large sum has arrived. What first?", "The first ninety days, in order", "large sum 1 crore lump sum bonus inheritance money arrived windfall")
_p("/learn/debt-funds-or-fixed-deposits/", "Where should three-year money sit?", "Deposits, debt funds and the tax", "fd fixed deposit debt fund short term three years park money safe")
_p("/learn/when-to-sell-a-mutual-fund/", "Your fund is behind. Wait, or redeem?", "When patience is right, and when not", "exit fund redeem underperforming loss switch when to sell fund bad performance")
_p("/learn/when-the-market-falls/", "What do you do when the market falls?", "What past falls did next", "market crash fall correction bear down stop sip panic")
_p("/learn/mutual-fund-exit-load/", "What does it cost to leave a fund?", "Load, tax, and the order units go out", "exit load charge redeem cost fifo")
_p("/learn/clear-up-old-funds/", "Twenty funds. How do you clear up?", "Over two tax years, without a shock", "clean up old funds consolidate merge folios too many")
_p("/learn/read-your-statement/", "What does your statement say?", "A CAS, line by line", "cas statement consolidated account statement cams kfintech nsdl read folio")
_p("/learn/stp-and-swp/", "How do savings become a monthly income?", "Which money pays which year", "swp stp monthly income systematic withdrawal transfer pension retired")
_p("/learn/money-for-a-date/", "Will the fee be there on the day?", "Money with a date on it", "college fee date goal near term education house down payment children kids child son daughter school wedding")
_p("/learn/how-much-to-retire/", "How much is enough to retire on?", "What the past says about thirty years", "retire how much corpus enough 4% rule")
_p("/learn/pms-vs-mutual-funds/", "A PMS, or more mutual funds?", "What ₹50 lakh gets in each", "pms vs mutual fund difference which is better")
_p("/learn/aif-explained/", "What happens to your money in an AIF?", "Called in, held, and returned", "aif drawdown distribution commitment")
_p("/learn/how-bonds-work/", "How does a bond pay?", "And what can go wrong", "bond how work default interest price rate")
_p("/learn/capital-gains-tax-on-mutual-funds/", "How are mutual funds taxed?", "The rates, and the one-year line", "mutual fund tax taxation ltcg stcg equity debt hybrid redemption")
_p("/learn/tax-free-gains-each-year/", "How do you use the ₹1,25,000 each year?", "And when it is not worth it", "tax harvesting 1.25 lakh ltcg exemption every year")
_p("/learn/elss-tax-saving-mutual-funds/", "Is a tax-saving fund worth it?", "It depends on your tax regime", "elss tax saver 80c lock-in three years")
_p("/learn/gain-on-a-house/", "A house is sold. What about the gain?", "Ways to keep it from tax", "house flat property sold gain reinvest 54 54ec bonds")
_p("/learn/nominee-or-heir/", "Is a nominee an heir?", "What every family should set up", "nominee nomination heir will joint holder succession died death")
_p("/learn/claiming-investments-after-a-death/", "How does a family claim investments?", "The papers, case by case", "transmission died death claim nominee papers form folio deceased")
_p("/learn/fund-record/", "The equity fund record", "One page, renewed every January", "data study record equity funds statistics")
# ---- the firm
_p("/about/", "About us", "The office a family calls", "about aeterna wealth company team who are you office arn registration founder")
_p("/how-we-are-paid/", "How we are paid", "By fund houses. Here is how", "commission fee charges cost how do you earn free regular plan brokerage")
_p("/contact/", "Contact", "WhatsApp, phone, or the office", "contact phone number email address office whatsapp call delhi safdarjung map hours")
_p("/disclosures/", "Disclosures", "Commission, registrations, conflicts", "disclosure commission arn amfi registration conflict")
_p("/editorial-policy/", "Our sources", "Where every number comes from", "sources data editorial policy correction mistake")
_p("/grievances/", "Grievances", "If something went wrong", "complaint grievance scores sebi problem")
_p("/privacy/", "Privacy", "What we keep, and for how long", "privacy data delete personal pan")
_p("/terms/", "Terms", "The rules of using this site", "terms conditions legal")

# fund categories the menu names (every category page is found by the search box through names.CAT_SAY)
for _s, _n, _l in (("large-cap", "Large cap", "India’s hundred largest companies"), ("mid-cap", "Mid cap", "The next 150 companies by size"), ("small-cap", "Small cap", "Companies outside the largest 250"),
                   ("flexi-cap", "Flexi cap", "Any size, the manager decides"), ("elss", "Tax saver (ELSS)", "Shares, with a three-year lock"),
                   ("aggressive-hybrid", "Aggressive hybrid", "Two-thirds shares, one-third bonds"), ("balanced-advantage", "Balanced advantage", "Shifts between shares and bonds"),
                   ("multi-asset-allocation", "Multi asset", "Shares, bonds and gold"), ("corporate-bond", "Corporate bond", "Lent to the strongest companies"), ("liquid", "Liquid", "Cash you may need this month")):
    _p(f"/mutual-funds/{_s}/", _n, _l)

# ---- the bar. (key, label, front page, [(heading, width, [addresses])], extra piece at the right)
MENU = (
    ("do", "What we do", "/invest/", (
        ("When something happens", 2, ("/when/money-in-the-bank/", "/when/retiring/", "/when/property-sold/", "/when/leaving-your-bank/", "/when/someone-has-died/", "/when/company-shares/", "/when/studying-abroad/", "/when/")),
        ("Where money can go", 1, ("/invest/mutual-funds/", "/invest/pms/", "/invest/aifs/", "/invest/bonds/", "/invest/deposits-and-schemes/")),
        ("What you get", 1, ("/portfolio-tracker/", "/invest/portfolio-review/", "/invest/portfolio-review/sample/", "/invest/portfolio-review/family-page/", "/start/"))), None),
    ("ratings", "Ratings", "/mutual-funds/", (
        ("Equity funds", 1, ("/mutual-funds/large-cap/", "/mutual-funds/mid-cap/", "/mutual-funds/small-cap/", "/mutual-funds/flexi-cap/", "/mutual-funds/elss/")),
        ("Hybrid and debt funds", 1, ("/mutual-funds/aggressive-hybrid/", "/mutual-funds/balanced-advantage/", "/mutual-funds/multi-asset-allocation/", "/mutual-funds/corporate-bond/", "/mutual-funds/liquid/")),
        ("Portfolio managers", 1, ("/pms/", "/pms/large-and-multi-cap/", "/pms/mid-and-small-cap/", "/pms/hybrid/", "/pms/debt/")),
        ("Behind the letters", 1, ("/method/", "/editorial-policy/"))), "find"),
    ("tax", "Tax", "/income-tax/", (
        ("On what you own", 1, ("/income-tax/capital-gains/", "/income-tax/property/", "/income-tax/foreign-shares-and-esops/", "/income-tax/gifts-and-inheritance/", "/income-tax/nri/")),
        ("On what you earn", 1, ("/income-tax/slabs-fy-2026-27/", "/income-tax/deductions/", "/income-tax/interest-dividends-tds/", "/income-tax/dates-and-returns/", "/income-tax/notices/")),
        ("Work it out", 1, ("/income-tax/calculator/", "/income-tax/advance-tax-calculator/", "/calculators/capital-gains-tax/", "/calculators/before-31-march/"))), "date"),
    ("calc", "Calculators", "/calculators/", (
        ("Building towards something", 1, ("/calculators/sip/", "/calculators/goal/", "/calculators/child-education/", "/calculators/retirement/")),
        ("Living from it", 1, ("/calculators/monthly-income/", "/calculators/bond-yield/", "/calculators/fd-or-debt-fund/")),
        ("A large sum has arrived", 1, ("/calculators/lump-sum/", "/calculators/property-sale/", "/calculators/prepay-or-invest/", "/calculators/pms-fees/")),
        ("Before you redeem", 1, ("/calculators/redeem-or-wait/", "/calculators/capital-gains-tax/", "/calculators/before-31-march/", "/calculators/how-much-could-it-fall/"))), None),
    ("know", "Know-how", "/learn/", (
        ("Putting money in", 1, ("/learn/how-to-choose-a-mutual-fund/", "/learn/sip-vs-lump-sum/", "/learn/debt-funds-or-fixed-deposits/")),
        ("Looking after what you hold", 1, ("/learn/how-many-mutual-funds-should-i-own/", "/learn/when-to-sell-a-mutual-fund/", "/learn/when-the-market-falls/")),
        ("Taking it out, and larger sums", 1, ("/learn/stp-and-swp/", "/learn/large-sum/", "/learn/pms-vs-mutual-funds/")),
        ("Tax, and the family’s papers", 1, ("/learn/capital-gains-tax-on-mutual-funds/", "/learn/tax-free-gains-each-year/", "/learn/nominee-or-heir/"))), None),
    ("firm", "The firm", "/about/", (
        ("Who we are", 1, ("/about/", "/how-we-are-paid/", "/contact/")),
        ("How we work", 1, ("/method/", "/editorial-policy/", "/disclosures/"))), "office"),
)
SECTION = (("/invest/", "do"), ("/when/", "do"), ("/start/", "do"), ("/portfolio-tracker/", "do"), ("/aif/", "do"), ("/mutual-funds/", "ratings"), ("/pms/", "ratings"), ("/method/", "ratings"), ("/income-tax/", "tax"),
           ("/calculators/", "calc"), ("/learn/", "know"), ("/about/", "firm"), ("/how-we-are-paid/", "firm"), ("/contact/", "firm"), ("/disclosures/", "firm"), ("/editorial-policy/", "firm"), ("/grievances/", "firm"),
           ("/privacy/", "firm"), ("/terms/", "firm"))


# ---------------------------------------------------------------- which pages exist
def exists(path):
    if BUILT is None or ALL:
        return True
    return path.split("#")[0].split("?")[0] in BUILT


def resolve(path):
    """the address to use for a page in this build: itself, else the page it replaces, else None"""
    if exists(path):
        return path
    was = PAGES.get(path.split("#")[0].split("?")[0], {}).get("was")
    return was if was and exists(was) else None


def section(path):
    """the menu label a page sits under: 'tax' for /income-tax/property/"""
    return next((k for p, k in SECTION if path.startswith(p)), "")


def name(path):
    return PAGES[path]["name"]


def parents(path):
    """[(name, address)] from the section's front page down to the page above this one"""
    bits = path.strip("/").split("/")
    out, up = [], PAGES.get(path, {}).get("parent") or ("/" + "/".join(bits[:-1]) + "/" if len(bits) > 1 else "/")
    while up and up != "/" and up in PAGES:
        out.append((PAGES[up]["name"], up))
        up = PAGES[up]["parent"]
    return out[::-1]


# ---------------------------------------------------------------- links that wait for the page
def link(path, label=None, cls="", missing="text"):
    """<a> to a page of ours, if the page is in this build. missing="text": the words stay without a link; missing="drop":
    nothing stays. label defaults to the page's name. Use it for every link to a page that another builder makes."""
    assert missing in ("text", "drop")
    base = path.split("#")[0].split("?")[0]
    c = f' class="{cls}"' if cls else ""
    return f'<a data-nav="{missing}" href="{html.escape(path, quote=True)}"{c}>{label if label is not None else PAGES[base]["name"]}</a>'


def when(path, piece):
    """any piece of HTML that belongs on the page only if `path` is in this build (a table row, a list item, a section).
    "/a/|/b/": if either is."""
    return f"<!--if {path}-->{piece}<!--fi {path}-->"


_IF = re.compile(r"<!--if (\S+?)-->(.*?)<!--fi \1-->", re.S)
_A = re.compile(r'<a data-nav="(text|drop)" href="([^"]*)"([^>]*)>(.*?)</a>', re.S)


def settle(text):
    """resolve every link() and when() mark; build_site.py calls it once, after the last page"""
    while "<!--if " in text:
        new = _IF.sub(lambda m: m.group(2) if any(resolve(p) for p in m.group(1).split("|")) else "", text)
        if new == text:
            break
        text = new
    if "data-nav=" not in text:
        return text

    def a(m):
        to = resolve(html.unescape(m.group(2)))
        if to is None:
            return m.group(4) if m.group(1) == "text" else ""
        return f'<a href="{html.escape(to, quote=True)}"{m.group(3)}>{m.group(4)}</a>'
    return _A.sub(a, text)


# ---------------------------------------------------------------- the next tax date, for the menu
DATES = ((3, 15, "the last instalment of advance tax"), (3, 31, "the tax year ends"), (6, 15, "the first instalment of advance tax"), (7, 31, "the return, if you have no business income"),
         (8, 31, "the return, with business income and no audit"), (9, 15, "the second instalment of advance tax"), (12, 15, "the third instalment of advance tax"), (12, 31, "the last day for a late return"))


def next_dates(n=1, today=None):
    """[(date, what is due)] from today on. Rules as on /income-tax/; the builder of that section keeps them checked."""
    t = today or date.today()
    out = [(date(y, m, d), w) for y in (t.year, t.year + 1) for m, d, w in DATES if date(y, m, d) >= t]
    return sorted(out)[:n]


# ---------------------------------------------------------------- the search box
def search_rows():
    """[name, address, line, words]: the pages in this build. The words of a page not built yet go to the nearest page above it."""
    words, rows = {p: [d["words"]] for p, d in PAGES.items()}, []
    for p, d in PAGES.items():
        if resolve(p):
            continue
        up = d["parent"]
        while up in PAGES and not resolve(up):
            up = PAGES[up]["parent"]
        if up not in PAGES or not resolve(up):
            up = next((q for k, _, q, _, _ in MENU if k == section(p) and resolve(q)), None)
        if up:
            words[up] += [d["name"], d["words"]]
    for p, d in PAGES.items():
        to = resolve(p)
        if to:
            rows.append([d["name"], to, d["line"], " ".join(dict.fromkeys(" ".join(words[p]).lower().replace("’", "'").split()))])
    return rows
