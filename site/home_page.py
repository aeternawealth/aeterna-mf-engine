"""The home page (Jan 2027, third design): one desk for a family's investments.

The page a family opens after a personal note. It says what the firm looks after (mutual funds, bonds, the tax on
both; PMS as published research only), shows the research itself, and asks for one thing: a free written review.

Nothing on it is mocked. Every number is computed here from site/data/funds.json at build time:
- the opening figure: one dot for every rated actively managed equity fund (Regular plans) with a three-year record,
  placed by its yearly return against its own index. A visitor can find any of those funds by name and read what its
  own page publishes: rating, rank in its group, the three-year figure, and whether it carries a flag;
- the counts in "What the desk looks after";
- the tax example, from the same rates the rebalance tool uses (rebalance/config.py), checked against the copy.

The page names no fund on its own initiative and puts no Add / Keep / Review mark against a named fund: those three
marks are explained in words. verify_lookup() checks every dot against funds.json and stops the build if one differs,
is unrated, or hides a flag. The family in the tax example is made up, and the page says so.

Voice: the firm's ("we", "the desk"). No "I", no co-founder, and never the words signed, signature or seal.
"""
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from rebalance.config import TAX  # noqa: E402  (one source for capital-gains rates: the rebalance tool's)

# The chartered accountant's photo (a 40px round picture beside the one line that names him): put a square file in
# site/ (e.g. site/founder.jpg) and set its name here; build_site.py copies it. Empty = the line stands without a picture.
FOUNDER_PHOTO = ""

ACTIVE_EQUITY = {"Large Cap", "Large & Mid Cap", "Mid Cap", "Small Cap", "Multi Cap", "Flexi Cap", "Focused", "ELSS",
                 "Value / Contra", "Value", "Contra", "Dividend Yield", "Sectoral/Thematic"}
RATED = ("A+", "A", "B", "C")
PICKED = ("A+", "A")                                              # the bright dots
TIER_WORD = {"A+": "leading", "A": "strong", "B": "in line", "C": "lagging"}   # as on each fund's page (build_site.TIER_LABEL)
MARK = {"A+": "Add", "A": "Add", "B": "Keep", "C": "Review"}      # what a written review says, from the fund's rating

# Fund-house websites, where each scheme's SID and KIM are published. Hosts as used by engine/amc_adapters.py.
AMC_SITE = {
    "HDFC Mutual Fund": "https://www.hdfcfund.com/",
    "Nippon India Mutual Fund": "https://mf.nipponindiaim.com/",
    "HSBC Mutual Fund": "https://www.assetmanagement.hsbc.co.in/en/mutual-funds",
    "Axis Mutual Fund": "https://www.axismf.com/",
    "SBI Mutual Fund": "https://www.sbimf.com/",
    "ICICI Prudential Mutual Fund": "https://www.icicipruamc.com/",
    "Kotak Mahindra Mutual Fund": "https://www.kotakmf.com/",
    "Mirae Asset Mutual Fund": "https://www.miraeassetmf.co.in/",
    "Aditya Birla Sun Life Mutual Fund": "https://mutualfund.adityabirlacapital.com/",
    "PPFAS Mutual Fund": "https://amc.ppfas.com/",
    "UTI Mutual Fund": "https://www.utimf.com/",
    "DSP Mutual Fund": "https://www.dspim.com/",
    "Franklin Templeton Mutual Fund": "https://www.franklintempletonindia.com/",
    "Tata Mutual Fund": "https://www.tatamutualfund.com/",
    "Canara Robeco Mutual Fund": "https://www.canararobeco.com/",
    "Motilal Oswal Mutual Fund": "https://www.motilaloswalmf.com/",
    "Invesco Mutual Fund": "https://www.invescomutualfund.com/",
}

# The tax example: one redemption of Rs 6 lakh from one equity fund, in tax year 2026-27.
TAX_YEAR, TAX_YEAR_END = "2026-27", date(2027, 3, 31)
TAX_ACT = "the Income-tax Act, 2025"
GAIN_LT, GAIN_ST, REDEEM = 140_000, 70_000, 600_000
NEW_UNITS_BOUGHT = date(2026, 3, 12)

WA_TEXT = "Hello Aeterna, I'd like a free written review of my family's investments. I'll send our statements."


# ------------------------------------------------------------------ numbers
def _ok(v):
    return isinstance(v, (int, float)) and v == v


def _in_figure(f):
    """a rated actively managed equity Regular plan with a three-year record and a rank in its group"""
    return (f.get("plan_type") == "Regular" and f.get("category") in ACTIVE_EQUITY and f.get("tier") in RATED
            and _ok(f.get("excess_3Y")) and _ok(f.get("peer_rank")) and _ok(f.get("peer_count")) and f.get("_url"))


def short_name(f):
    n = f.get("_name") or f["name"]
    n = re.sub(r"\s*\((?:erstwhile|formerly)[^)]*\)?\s*$", "", n, flags=re.I)
    return re.sub(r"(\w)-\s+", r"\1 ", n).strip()   # 'Axis ELSS- Tax Saver Fund' -> 'Axis ELSS Tax Saver Fund'


def lookup(funds):
    """Every fund in the opening figure, furthest behind its index first. One record per dot, and the only place the
    page takes a fund's figures from:
    code, name, group, rank, of, ex (yearly 3-year return minus its index's, in % to one decimal), raw (the same,
    unrounded, for placing the dot), tier, url, flag (True if the fund carries any flag), amc."""
    rows = [{"code": f["code"], "name": short_name(f), "group": f.get("peer_group") or f["category"],
             "rank": int(f["peer_rank"]), "of": int(f["peer_count"]), "ex": round(f["excess_3Y"] * 100, 1), "raw": f["excess_3Y"],
             "tier": f["tier"], "url": f["_url"], "flag": bool(str(f.get("flags") or "").strip()), "amc": f.get("amc") or ""}
            for f in funds if _in_figure(f)]
    if len(rows) < 50:
        raise ValueError(f"home page: only {len(rows)} rated active equity Regular plans in funds.json")
    rows.sort(key=lambda r: (r["raw"], r["name"]))
    return rows


def verify_lookup(rows, funds):
    """Stop the build unless every fund the page can name says exactly what funds.json (and so the fund's own page) says."""
    by = {f["code"]: f for f in funds}
    seen = set()
    for r in rows:
        f = by.get(r["code"])
        if f is None:
            raise ValueError(f"home page: fund {r['code']} ({r['name']}) is not in funds.json")
        if r["code"] in seen:
            raise ValueError(f"home page: fund {r['code']} appears twice")
        seen.add(r["code"])
        if f.get("plan_type") != "Regular":
            raise ValueError(f"home page: {r['name']} is not a Regular plan")
        if f.get("tier") not in RATED or r["tier"] != f["tier"]:
            raise ValueError(f"home page: {r['name']} shows rating {r['tier']!r}, funds.json has {f.get('tier')!r}")
        if not (_ok(f.get("peer_rank")) and _ok(f.get("peer_count"))) or (r["rank"], r["of"]) != (int(f["peer_rank"]), int(f["peer_count"])):
            raise ValueError(f"home page: {r['name']} shows rank {r['rank']} of {r['of']}, funds.json has {f.get('peer_rank')} of {f.get('peer_count')}")
        if not _ok(f.get("excess_3Y")) or r["ex"] != round(f["excess_3Y"] * 100, 1):
            raise ValueError(f"home page: {r['name']} shows {r['ex']}, funds.json has {f.get('excess_3Y')}")
        if r["flag"] != bool(str(f.get("flags") or "").strip()):
            raise ValueError(f"home page: {r['name']} hides or invents a flag")
        if r["url"] != f.get("_url"):
            raise ValueError(f"home page: {r['name']} links to {r['url']}, its page is {f.get('_url')}")
    return True


def evidence(rows):
    """How the funds in the figure did against their own index over three years."""
    n = len(rows)
    behind = sum(1 for r in rows if r["raw"] < 0)
    return {"n": n, "behind": behind, "ahead": n - behind, "picked": sum(1 for r in rows if r["tier"] in PICKED),
            "picked_ahead": sum(1 for r in rows if r["tier"] in PICKED and r["raw"] >= 0)}


def coverage(funds):
    """What the monthly research covers: Regular plans rated, categories, fund houses."""
    r = [f for f in funds if f.get("plan_type") == "Regular" and f.get("tier") in RATED]
    return {"rated": len(r), "categories": len({f.get("category") for f in r}), "houses": len({f.get("amc") for f in r})}


def tax_example():
    """Three ways to take the money out, from the rebalance tool's rates; the copy's figures are checked here."""
    t = TAX["equity"]
    allow, st, lt = t["ltcg_exempt"], t["stcg"], t["ltcg"]
    a_st, a_lt = round(GAIN_ST * st), round(max(0, GAIN_LT - allow) * lt)
    a = a_st + a_lt
    b = round(max(0, GAIN_LT + GAIN_ST - allow) * lt)
    c_now, c_next = min(allow, GAIN_LT + GAIN_ST), GAIN_LT + GAIN_ST - min(allow, GAIN_LT + GAIN_ST)
    c = round(max(0, c_now - allow) * lt) + round(max(0, c_next - allow) * lt)
    lt_from = NEW_UNITS_BOUGHT + timedelta(days=t["lt_days"] + 1)
    # the figures the page states (owner-checked, Dec 2026); a rate change must update the copy as well
    assert (a_st, a_lt, a, b, c) == (14_000, 1_875, 15_875, 10_625, 0), (a_st, a_lt, a, b, c)
    assert lt_from == date(2027, 3, 13), lt_from
    if date.today() > TAX_YEAR_END:
        print(f"WARNING home page: the tax example is for tax year {TAX_YEAR}; update site/home_page.py")
    return {"allow": allow, "st": st, "lt": lt, "a_st": a_st, "a_lt": a_lt, "a": a, "b": b, "c": c, "lt_from": lt_from,
            "c_now": c_now, "c_next": c_next, "saving": a - c}


# ------------------------------------------------------------------ formatting
def inr(v):
    """Rs with Indian digit grouping, no decimals: 1,40,000"""
    s = str(int(round(v)))
    if len(s) > 3:
        s = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:]
    return "₹" + s


def spc(v, d=1):
    """+5.1% / −0.7% (true minus sign); never −0.0%"""
    x = round(v * 100, d)
    if x == 0:
        return f"{0:.{d}f}%"
    return ("+" if x > 0 else "−") + f"{abs(x):.{d}f}%"


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def dmy(d):
    return d.strftime("%-d %b %Y")


def accountant(founders):
    """('Harshit Aggarwal', 'Chartered Accountant') from trust_pages.FOUNDERS: the one person the page names, once"""
    n, r = founders[0][0], founders[0][1]
    return re.sub(r"^(CA|Adv\.)\s+", "", n), r.split("· ")[-1]


# ------------------------------------------------------------------ the figure
def axis_range(rows):
    """The figure's span in percentage points, in steps of 5, wide enough for all but a handful of funds at each end
    (those sit in the end columns, and the end labels say 'or more')."""
    xs = sorted(r["raw"] * 100 for r in rows)
    k = max(1, round(len(xs) * 0.012))
    lo = min(-5, 5 * int(xs[k] // 5))
    hi = max(5, 5 * int(-(-xs[-k - 1] // 5)))
    return lo, hi


def dot_field(rows, lo, hi, step, across, pitch, vpitch, r, cls):
    """One dot per fund, stacked in columns `step` points wide and `across` dots across. Funds rated A or A+ sit at the foot of each column.
    Returns the SVG (its viewBox is in the same units as pitch)."""
    nb = round((hi - lo) / step)
    cols = [[] for _ in range(nb)]
    for i, row in enumerate(rows):
        b = int((row["raw"] * 100 - lo) // step)
        cols[min(nb - 1, max(0, b))].append(i)
    top = max(-(-len(c) // across) for c in cols)
    w, pad = nb * across * pitch, r + 3
    h = top * vpitch + pad * 2
    base = h - pad
    x0 = (0 - lo) / step * across * pitch
    dots = ""
    for b, col in enumerate(cols):
        col.sort(key=lambda i: (rows[i]["tier"] not in PICKED, rows[i]["raw"]))
        for k, i in enumerate(col):
            cx, cy = (b * across + k % across) * pitch + pitch / 2, base - vpitch / 2 - (k // across) * vpitch
            pk = ' class="p"' if rows[i]["tier"] in PICKED else ""
            dots += f'<circle{pk} data-i="{i}" cx="{cx:g}" cy="{cy:g}" r="{r:g}"/>'
    return (f'<svg class="ax-dots {cls}" viewBox="0 0 {w:g} {h:g}" preserveAspectRatio="xMidYMax meet" aria-hidden="true" focusable="false">'
            f'<line class="ax-zero" x1="{x0:g}" x2="{x0:g}" y1="0" y2="{h:g}"/><line class="ax-base" x1="0" x2="{w:g}" y1="{base + .5:g}" y2="{base + .5:g}"/>'
            f'<g>{dots}</g><circle class="ax-ring" r="{r + 3.2:g}" cx="-99" cy="-99"/></svg>')


def figure(rows, ev, asof):
    lo, hi = axis_range(rows)
    ticks = ""
    for t in range(lo, hi + 1, 5):
        label = "Its index" if t == 0 else f"{'+' if t > 0 else '−'}{abs(t)}%" + (" or below" if t == lo else " or above" if t == hi else "")
        edge = " ax-first" if t == lo else " ax-last" if t == hi else " ax-near" if t in (lo + 5, hi - 5) and t != 0 else ""   # ax-near: dropped on a phone, where it would run into the end label
        ticks += f'<span class="ax-tick{edge}" style="left:{(t - lo) / (hi - lo) * 100:.3f}%">{label}</span>'
    zero = (0 - lo) / (hi - lo) * 100
    alt = (f"{ev['n']:,} actively managed equity funds, one dot each, placed by their yearly return against their own index over three years to "
           f"{dmy(asof)}. {ev['ahead']:,} finished ahead of their index and {ev['behind']:,} behind. Of the {ev['picked']:,} funds rated A or A+, "
           f"{ev['picked_ahead']:,} finished ahead.")
    return (f'<div class="ax-fig" role="img" aria-label="{alt}" style="--zero:{zero:.3f}%">'
            f'<div class="ax-sides" aria-hidden="true"><span>Behind its index <b>{ev["behind"]:,}</b></span><span>Ahead of its index <b>{ev["ahead"]:,}</b></span></div>'
            f'<div class="ax-plot">{dot_field(rows, lo, hi, .5, 2, 12, 11.4, 4.3, "ax-dots-d")}{dot_field(rows, lo, hi, 1, 2, 7, 6.6, 2.7, "ax-dots-p")}</div>'
            f'<div class="ax-ticks" aria-hidden="true">{ticks}</div></div>'), (lo, hi)


def lookup_payload(rows):
    """What the page's script reads: a compact row per dot, in the same order as the dots."""
    amcs = sorted({r["amc"] for r in rows if r["amc"] in AMC_SITE})
    return {"f": [[r["name"], r["group"], r["rank"], r["of"], r["ex"], r["tier"], r["url"], int(r["flag"]),
                   amcs.index(r["amc"]) if r["amc"] in AMC_SITE else -1, r["code"]] for r in rows],
            "amc": [[a, AMC_SITE[a]] for a in amcs], "word": TIER_WORD}


# ------------------------------------------------------------------ markup
ICO_WA = ('<svg class="ax-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.2 3.6c-.5.4-1.3.1-1.3-.6V16A2.5 2.5 0 0 1 4 13.5z" '
          'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M8.5 8.5h7M8.5 11.5h4.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>')


def photo(name):
    """The chartered accountant's picture beside his line: 40px, round, only once the owner supplies it."""
    if not FOUNDER_PHOTO:
        return ""
    return f'<img class="ax-photo" src="/{FOUNDER_PHOTO}" alt="{name}" width="40" height="40" loading="lazy">'


def faqs():
    return [
        ("What does the review cost?",
         "Nothing. The written review and the call are free. If you later invest through us, the fund houses pay us a trail commission on "
         "Regular plans, included in the fund's expense ratio. There is no separate fee, now or later."),
        ("Whose investments can you review?",
         "The whole family's: yours, your spouse's, your parents' and your children's. Send each person's statement and you get one written "
         "review, with each person's tax worked out on its own, since each has their own slab and their own ₹1.25 lakh allowance. "
         "Family members who live abroad are included; for them we also cover the TDS fund houses deduct on redemptions."),
        ("What is a CAS, and how do I get one?",
         "A Consolidated Account Statement lists every mutual fund a person holds, across all fund houses, with each purchase. Request it on "
         "the CAMS or KFintech website: choose the detailed statement, enter the PAN and email, and set a password. It arrives by email "
         "within minutes."),
        ("Do I have to move my money to Aeterna?",
         "No. The review is yours to act on wherever you invest. If you would like us to carry it out, we can: your investments stay in your "
         "own name with each fund house, and we place every transaction only on your instruction."),
        ("Is my data safe?",
         "Your statement stays password-protected and is opened only to prepare your review. We never share it or upload it to a public tool, "
         "your PAN is masked on every page we send, and we delete the file within 30 days unless you become a client. We will never ask for a "
         "bank password, card details or an OTP."),
        ("What happens after the call?",
         "If you want to go ahead, we make the changes with you, in the order and on the dates in your review. After that we look at the "
         "family's investments again every six months, and before every 31 March."),
    ]


def render(B, funds, founders):
    """The home view's markup (the app's data-view="home"), the phone bar, the FAQ structured data and the page's figures."""
    e, O = B.e, B.ORG
    rows = lookup(funds)
    verify_lookup(rows, funds)
    ev, cov, tx = evidence(rows), coverage(funds), tax_example()
    name, role = accountant(founders)
    asof = date.fromisoformat(max(f["nav_date"] for f in funds if f.get("nav_date"))[:10])
    fig, span = figure(rows, ev, asof)
    wa = B.wa_link(WA_TEXT)
    phone = O["phone"].replace("-", " ")
    faq = faqs()
    faq_html = "".join(f"<details><summary>{e(q)}</summary><div class=\"ax-a\"><p>{e(a)}</p></div></details>" for q, a in faq)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    payload = json.dumps(lookup_payload(rows), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    gain = GAIN_LT + GAIN_ST
    html = f"""<div data-view="home" class="ax">
<section class="ax-open" data-hero aria-labelledby="ax-h1">
 <div class="ax-wrap">
  <div class="ax-open-head">
   <h1 id="ax-h1">One desk for your family’s investments.</h1>
   <div class="ax-open-say">
    <p>Mutual funds, bonds, and the tax on both, looked after together. Every month we measure every equity fund in India against its own index, so each fund your family holds has to earn its place.</p>
    <div class="ax-actions"><a class="ax-btn ax-onband" href="#book">Ask for a free review</a><a class="ax-link" href="/method/">How we rate funds</a></div>
   </div>
  </div>
  <div class="ax-research" id="research">
   <p class="ax-fig-say">This is the research. Each dot is one of {ev['n']:,} actively managed equity funds, placed by its yearly return against its own index over the three years to {dmy(asof).replace(" ", "&nbsp;")}. The bright dots are the {ev['picked']:,} we rate A or A+.</p>
   {fig}
   <div class="ax-find">
    <div class="ax-find-field">
     <label for="ax-q">Find a fund your family holds</label>
     <div class="ax-combo"><input id="ax-q" type="search" autocomplete="off" spellcheck="false" placeholder="Start typing a fund’s name" role="combobox" aria-expanded="false" aria-controls="ax-opts" aria-autocomplete="list">
      <ul id="ax-opts" role="listbox" aria-label="Matching funds" hidden></ul></div>
    </div>
    <div class="ax-read" id="ax-read" aria-live="polite">
     <p class="ax-read-idle">Type a name, or touch any dot, to see that fund’s rank in its group, its three-year figure and our rating, as published on its own page.</p>
    </div>
   </div>
   <p class="ax-fig-note">Regular plans with a three-year record; returns are after each fund’s expenses, against its Total Return Index. Ratings are our assessment of each fund’s track record, revised monthly: not a forecast, and not a recommendation. Read the scheme documents (SID and KIM) on the fund house’s website before investing. <a href="/mutual-funds/">Every fund record</a></p>
   <script type="application/json" id="ax-data">{payload}</script>
  </div>
 </div>
</section>

<section class="ax-sec" aria-labelledby="ax-desk-h">
 <div class="ax-wrap">
  <h2 id="ax-desk-h">What the desk looks after</h2>
  <div class="ax-lines">
   <div class="ax-line"><h3>Mutual funds</h3>
    <div><p>Most of our work. Each month we rate {cov['rated']:,} Regular plans in {cov['categories']} categories from {cov['houses']} fund houses, and publish every record. A fund stays in a family’s portfolio on that record, reviewed again every six months.</p>
    <p class="ax-more"><a href="/mutual-funds/">Fund records</a><a href="/method/">The method and its backtest</a></p></div></div>
   <div class="ax-line"><h3>Bonds</h3>
    <div><p>We also help families with bonds. A bond pays a stated rate of interest and returns the money on a set date, if the issuer pays; it suits money that is needed at a known time, or as income.</p>
    <p class="ax-more"><a href="/invest/bonds/">How bonds work, and how they are taxed</a></p></div></div>
   <div class="ax-line"><h3>Tax</h3>
    <div><p>Worked out by a chartered accountant before anything is changed: each purchase, each person’s {inr(tx['allow'])} allowance, the date a gain turns long-term, and the advance tax that follows.</p>
    <p class="ax-more"><a href="/income-tax/">Tax guides and calculators</a></p></div></div>
   <div class="ax-line"><h3>PMS research</h3>
    <div><p>We follow portfolio management strategies month by month from the figures APMI publishes, and rate each against an index of its own style. Research only.</p>
    <p class="ax-more"><a href="/pms/">PMS ratings</a></p></div></div>
  </div>
 </div>
</section>

<section class="ax-sec ax-tint" aria-labelledby="ax-rev-h">
 <div class="ax-wrap">
  <div class="ax-two">
   <h2 id="ax-rev-h">It starts with a written review, free.</h2>
   <p class="ax-lede">Send us the statements for the family. Within 48 hours we send back a written review of every fund and every purchase, with the tax worked out, prepared and checked by a chartered accountant. Then we go through it with you.</p>
  </div>
  <ol class="ax-steps">
   <li><h3>Send each statement</h3><p>Each family member asks CAMS or KFintech for a Consolidated Account Statement. It arrives by email in minutes. Forward it on WhatsApp or email, with the password in a separate message.</p><p class="ax-more"><a href="/invest/portfolio-review/#how-to-get-a-cas">How to get a CAS</a></p></li>
   <li><h3>We write the review</h3><p>Every fund against its index and the funds it competes with. Every purchase sorted for tax: what is long-term, what isn’t yet, and the date that changes.</p></li>
   <li><h3>We go through it together</h3><p>A call of about 30 minutes, at a time that suits you. You decide what, if anything, to change, and when.</p></li>
  </ol>
  <div class="ax-marks-wrap">
   <h3>What a review says about each fund</h3><p class="ax-quiet-p">One of three marks, taken from the fund’s rating on the day. A mark describes the record so far; it is not a forecast.</p>
   <dl class="ax-marks">
    <div><dt>Add</dt><dd>Rated A or A+ in its group. New money can go here.</dd></div>
    <div><dt>Keep</dt><dd>Rated B. Hold it as it is.</dd></div>
    <div><dt>Review</dt><dd>Rated C, or carrying a flag. A second look, with the tax on any change worked out first.</dd></div>
   </dl>
  </div>
  <div class="ax-two ax-tax">
   <div><h3>What the tax working changes</h3>
    <p class="ax-quiet-p">An example, not a client. A family member takes {inr(REDEEM)} out of one equity fund. The units carry {inr(gain)} of gain: {inr(GAIN_LT)} on units held over a year, {inr(GAIN_ST)} on units bought on {dmy(NEW_UNITS_BOUGHT)}.</p></div>
   <div>
    <ul class="ax-ways">
     <li><span class="ax-way">Redeem everything today</span><span class="ax-amt">{inr(tx['a'])}</span><span class="ax-taxbar" style="--w:100%"></span><span class="ax-why">{inr(GAIN_ST)} short-term at {tx['st'] * 100:g}% ({inr(tx['a_st'])}), plus {inr(GAIN_LT - tx['allow'])} long-term at {tx['lt'] * 100:g}% after the {inr(tx['allow'])} allowance ({inr(tx['a_lt'])}).</span></li>
     <li><span class="ax-way">Wait until {dmy(tx['lt_from'])}</span><span class="ax-amt">{inr(tx['b'])}</span><span class="ax-taxbar" style="--w:{tx['b'] / tx['a'] * 100:.1f}%"></span><span class="ax-why">All {inr(gain)} is long-term by then: {inr(gain - tx['allow'])} taxed at {tx['lt'] * 100:g}% after the allowance.</span></li>
     <li><span class="ax-way">Split it across 31 March</span><span class="ax-amt">{inr(tx['c'])}</span><span class="ax-taxbar" style="--w:{tx['c'] / tx['a'] * 100:.1f}%"></span><span class="ax-why">Units carrying {inr(tx['c_now'])} of gain between {dmy(tx['lt_from'])} and {dmy(TAX_YEAR_END)}; the rest ({inr(tx['c_next'])}) in April 2027, under the new year’s allowance.</span></li>
    </ul>
    <p class="ax-foot">Tax on the gain, same fund and same money in each case. Assumes no other equity gains in either year; before surcharge and 4% cess; redeeming today would usually also pay an exit load on the newer units. Rates for tax year {TAX_YEAR} under {TAX_ACT}.</p>
   </div>
  </div>
 </div>
</section>

<section class="ax-sec" aria-labelledby="ax-firm-h">
 <div class="ax-wrap">
  <h2 id="ax-firm-h">The firm</h2>
  <dl class="ax-facts">
   <div><dt>Company</dt><dd>{e(O['name'])}</dd></div>
   <div><dt>Registration</dt><dd>AMFI-registered Mutual Fund Distributor, <span class="ax-nw">{e(O['arn'])}</span></dd></div>
   <div><dt>Office</dt><dd>{e(O['street'])}, {e(O['city'])} {e(O['pin'])}<br><span class="ax-nw">{e(phone)}</span><br><a href="mailto:{e(O['email'])}">{e(O['email'])}</a></dd></div>
   <div><dt>Reviews</dt><dd class="ax-who">{photo(e(name))}<span>Prepared and checked by a chartered accountant. The desk is led by {e(name)}, {e(role)}.</span></dd></div>
   <div><dt>How we are paid</dt><dd>The review is free. When a family invests through us in Regular plans, the fund house pays us a trail commission, already included in the fund’s expense ratio. There is no separate fee. <a href="/disclosures/#commission">Commission we earn</a></dd></div>
   <div><dt>Your money</dt><dd>Stays in your own name with each fund house. We place a transaction only on your instruction.</dd></div>
   <div><dt>Our working</dt><dd>The rating method, its backtest and our corrections policy are published.<span class="ax-more"><a href="/method/">Method</a><a href="/editorial-policy/">Editorial policy</a><a href="/about/">About Aeterna</a></span></dd></div>
  </dl>
 </div>
</section>

<section class="ax-sec ax-tint" aria-labelledby="ax-faq-h">
 <div class="ax-wrap ax-two">
  <h2 id="ax-faq-h">Questions families ask first</h2>
  <div class="ax-faq">{faq_html}</div>
 </div>
</section>

<section class="ax-sec ax-book" id="book" aria-labelledby="ax-book-h">
 <div class="ax-wrap ax-two">
  <div>
   <h2 id="ax-book-h">Ask for the free review</h2>
   <p class="ax-lede">Tell us where to reach you. We’ll message you on WhatsApp within one working day to fix a time and explain how to send the statements.</p>
   <p class="ax-quiet-p">Or write to us directly: <a href="{wa}" target="_blank" rel="noopener">WhatsApp <span class="ax-nw">{e(phone)}</span></a></p>
  </div>
  <div class="ax-slip">
   <form class="ax-form" id="axBook" data-wa="{B.WA}" novalidate>
    <div class="ax-field ax-full"><label for="ax-name">Your name</label><input id="ax-name" name="name" autocomplete="name" required></div>
    <div class="ax-field"><label for="ax-phone">Mobile number</label><input id="ax-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" pattern="\\+?[0-9 ]{{10,16}}" required><div class="ax-hint">We’ll WhatsApp you on this number.</div></div>
    <div class="ax-field"><label for="ax-city">City</label><input id="ax-city" name="city" autocomplete="address-level2"></div>
    <div class="ax-field ax-full"><label for="ax-size">Roughly how much does the family have invested?</label>
     <select id="ax-size" name="size"><option value="">Choose a range</option><option>Under ₹10 lakh</option><option>₹10 lakh to ₹25 lakh</option><option>₹25 lakh to ₹50 lakh</option><option>₹50 lakh to ₹1 crore</option><option>Over ₹1 crore</option><option>Not sure</option></select></div>
    <div class="ax-field ax-full ax-check"><input id="ax-abroad" name="abroad" type="checkbox"><label for="ax-abroad">Someone in the family lives outside India</label></div>
    <div class="ax-hp" aria-hidden="true"><label for="ax-website">Leave this empty</label><input id="ax-website" name="website" tabindex="-1" autocomplete="off"></div>
    <div class="ax-full"><button class="ax-btn ax-primary" type="submit">Ask for a free review</button></div>
    <p class="ax-full ax-small">We use these details only to arrange your review. See our <a href="/privacy/">privacy policy</a>.</p>
   </form>
   <div class="ax-done" role="status" tabindex="-1" hidden><p><b>Thank you<span data-n></span>.</b> <span data-msg></span></p></div>
  </div>
 </div>
</section>
</div>"""
    bar = (f'<div class="ax-bar" aria-label="Ask for a review"><a class="ax-btn ax-primary" href="#book">Ask for a free review</a>'
           f'<a class="ax-btn ax-outline" href="{wa}" target="_blank" rel="noopener" aria-label="WhatsApp us">{ICO_WA}</a></div>')
    figures = {"ev": ev, "coverage": cov, "span": span, "tax": {k: tx[k] for k in ("a", "b", "c")}, "as_of": asof.isoformat()}
    return html, bar, faq_ld, figures
