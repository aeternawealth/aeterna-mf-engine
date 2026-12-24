"""The home page (Jan 2027): the page a warm visitor checks after a personal note from the founder.

It answers four questions in order: what is the review, who signs it, is it serious, how do I book. One offer
(a free written review of the whole family's mutual funds and the tax on them), done by a chartered accountant.
Nothing self-serve.

Every number on the page is computed here from site/data/funds.json at build time:
- the evidence (how many rated active equity Regular plans trailed their total-return index over 3 years),
- the sample review's fund rows (category rank, 3-year excess, and the mark, which follows the fund's tier),
- the tax computation, from the same rates the rebalance tool uses (rebalance/config.py), checked against the
  figures the copy states.
The sample family and its holding amounts are made up, and the page says so.
"""
import json
import math
import re
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from rebalance.config import TAX  # noqa: E402  (one source for capital-gains rates: the rebalance tool's)

# The founder's photo (shown as a 44px round byline picture only): put a square file in site/ (e.g. site/founder.jpg),
# copy it to the built site in build_site.py, and set its name here. Empty = typeset monogram.
FOUNDER_PHOTO = ""
FOUNDER_MONOGRAM = "HA"

ACTIVE_EQUITY = {"Large Cap", "Large & Mid Cap", "Mid Cap", "Small Cap", "Multi Cap", "Flexi Cap", "Focused", "ELSS",
                 "Value / Contra", "Value", "Contra", "Dividend Yield", "Sectoral/Thematic"}
RATED = ("A+", "A", "B", "C")

# The sample family's holdings: well-known funds, made-up amounts (Rs). Fund records are live; if a fund drops out of
# the data, the largest rated Regular plan of the same category takes its place, with the same amount.
SAMPLE = [(101762, 940000), (106235, 620000), (151034, 480000), (112323, 310000), (125494, 560000), (108466, 750000)]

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

MARK = {"A+": "Add", "A": "Add", "B": "Keep", "C": "Review"}   # what a written review says, from the fund's tier

# The tax illustration: one redemption of Rs 6 lakh from one equity fund, in tax year 2026-27.
TAX_YEAR, TAX_YEAR_END = "2026-27", date(2027, 3, 31)
TAX_ACT = "the Income-tax Act, 2025"
GAIN_LT, GAIN_ST, REDEEM = 140_000, 70_000, 600_000
NEW_UNITS_BOUGHT = date(2026, 3, 12)

WA_TEXT = "Hello Aeterna, I'd like a free written review of my family's mutual funds. I'll send our CAS."


# ------------------------------------------------------------------ numbers
def _ok(v):
    return isinstance(v, (int, float)) and v == v


def evidence(funds):
    """Rated active equity Regular plans with a 3-year record: how many trailed their total-return index."""
    r = [f for f in funds if f.get("plan_type") == "Regular" and f.get("category") in ACTIVE_EQUITY
         and f.get("tier") in RATED and _ok(f.get("excess_3Y"))]
    if len(r) < 50:
        raise ValueError(f"home page evidence: only {len(r)} rated active equity Regular plans in funds.json")
    xs = sorted(f["excess_3Y"] for f in r)
    behind = sum(1 for x in xs if x < 0)
    return {"n": len(r), "behind": behind, "ahead": len(r) - behind, "pct": round(100 * behind / len(r)),
            "median": statistics.median(xs), "sorted": xs}


def _usable(f):
    return (f and f.get("plan_type") == "Regular" and f.get("tier") in RATED and _ok(f.get("excess_3Y"))
            and _ok(f.get("peer_rank")) and _ok(f.get("peer_count")) and f.get("amc") in AMC_SITE)


def sample_funds(funds):
    """The sample family's six funds, with live records. Rows come back in review order: Add, Keep, Review."""
    by = {f["code"]: f for f in funds}
    used, rows = set(), []
    for code, amount in SAMPLE:
        f = by.get(code)
        if not _usable(f):
            cat = f.get("category") if f else None
            pool = [x for x in funds if _usable(x) and x["code"] not in used and (cat is None or x.get("category") == cat)]
            f = max(pool, key=lambda x: x.get("aum_cr") or 0) if pool else None
        if f is None:
            continue
        used.add(f["code"])
        rows.append({"f": f, "amount": amount, "mark": MARK[f["tier"]], "rank": int(f["peer_rank"]), "of": int(f["peer_count"]),
                     "ex3": f["excess_3Y"]})
    if len(rows) < 4:
        raise ValueError("home page sample review: fewer than four usable funds")
    order = {"Add": 0, "Keep": 1, "Review": 2}
    rows.sort(key=lambda r: order[r["mark"]])
    return rows


def tax_example():
    """Options A, B and C for the computation, from the rebalance tool's rates; the copy's figures are checked here."""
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
        print(f"WARNING home page: the tax illustration is for tax year {TAX_YEAR}; update site/home_page.py")
    return {"allow": allow, "st": st, "lt": lt, "a_st": a_st, "a_lt": a_lt, "a": a, "b": b, "c": c, "lt_from": lt_from,
            "c_now": c_now, "c_next": c_next, "saving": a - c}


# ------------------------------------------------------------------ formatting
def inr(v):
    """Rs with Indian digit grouping, no decimals: 1,40,000"""
    s = str(int(round(v)))
    if len(s) > 3:
        s = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:]
    return "₹" + s


def lakh(v):
    return f"₹{v / 100000:.2f} lakh"


def spc(v, d=1):
    """+5.1% / −0.7% (true minus sign); never −0.0%"""
    x = round(v * 100, d)
    if x == 0:
        return f"{0:.{d}f}%"
    return ("+" if x > 0 else "−") + f"{abs(x):.{d}f}%"


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def short_name(f):
    n = f.get("_name") or f["name"]
    n = re.sub(r"\s*\((?:erstwhile|formerly)[^)]*\)?\s*$", "", n, flags=re.I)
    return re.sub(r"(\w)-\s+", r"\1 ", n).strip()   # 'Axis ELSS- Tax Saver Fund' -> 'Axis ELSS Tax Saver Fund'


def dmy(d):
    return d.strftime("%-d %b %Y")


def founder(founders):
    """('Harshit Aggarwal', 'Chartered Accountant', linkedin) from trust_pages.FOUNDERS"""
    n, r, u, _ = founders[0]
    return re.sub(r"^(CA|Adv\.)\s+", "", n), r.split("· ")[-1], u


# ------------------------------------------------------------------ markup
ICO_WA = ('<svg class="ax-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.2 3.6c-.5.4-1.3.1-1.3-.6V16A2.5 2.5 0 0 1 4 13.5z" '
          'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M8.5 8.5h7M8.5 11.5h4.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>')
MK = {"Add": '<svg class="ax-mk ax-mk-tick" viewBox="0 0 30 24" aria-hidden="true"><path pathLength="1" d="M3 13.5 10.5 20.5 27 3.5"/></svg>',
      "Keep": '<svg class="ax-mk ax-mk-dash" viewBox="0 0 30 24" aria-hidden="true"><path pathLength="1" d="M6 12.5h18"/></svg>',
      "Review": ('<svg class="ax-mk-circle" viewBox="0 0 100 44" preserveAspectRatio="none" aria-hidden="true">'
                 '<path pathLength="1" d="M14 9C30 2 78 1 92 11c9 7 4 20-14 26-21 6-55 6-69-3C-1 27 3 15 18 8"/></svg>')}
# the Aeterna mark, as in the site header (site/build_site.py site_header): two interlocking L shapes
LOGO_PATHS = '<path d="M0 0H137V43H43V137H0Z" fill="var(--logo-ink)"/><path d="M185 0H233V137H145V226H0V185H90V88H185Z" fill="var(--logo-green)"/>'


def logo_mark(px):
    return f'<svg class="ax-logo" width="{px}" height="{round(px * 226 / 233)}" viewBox="0 0 233 226" aria-hidden="true">{LOGO_PATHS}</svg>'


def guilloche(uid):
    """A security-print border: six sine lines woven across the top edge of a paper (one period, repeated as a pattern)."""
    period, h, amp = 28, 14, 5.2
    lines = ""
    for k in range(6):
        ph = k * math.pi / 3
        pts = " ".join(f"{x},{h / 2 + amp * math.sin(2 * math.pi * x / period + ph):.2f}" for x in range(0, period + 1, 2))
        lines += f'<polyline points="{pts}"/>'
    return (f'<svg class="ax-guil" aria-hidden="true" height="{h}" width="100%"><defs><pattern id="{uid}" width="{period}" height="{h}" patternUnits="userSpaceOnUse">'
            f'<g fill="none" stroke="currentColor" stroke-width=".6">{lines}</g></pattern></defs><rect width="100%" height="{h}" fill="url(#{uid})"/></svg>')


def seal(org_name, arn):
    """The company seal pressed on the sample review: an engraved ring (three out-of-phase waves round a circle), the
    company's name and ARN on the ring, and the mark in the middle."""
    rings = ""
    for k in range(3):
        ph = k * 2 * math.pi / 3
        pts = " ".join(f"{100 + (91 + 5 * math.sin(20 * t + ph)) * math.cos(t):.1f},{100 + (91 + 5 * math.sin(20 * t + ph)) * math.sin(t):.1f}"
                       for t in (math.radians(d) for d in range(0, 360, 3)))
        rings += f'<polygon points="{pts}"/>'
    text = f"{org_name} · {arn} ·".upper()
    return ('<svg class="ax-seal" viewBox="0 0 200 200" aria-hidden="true"><defs><path id="ax-seal-arc" d="M100 100m-67 0a67 67 0 1 1 134 0a67 67 0 1 1-134 0"/></defs>'
            f'<g fill="none" stroke="currentColor"><g stroke-width=".9">{rings}</g><circle cx="100" cy="100" r="82" stroke-width="1.6"/>'
            '<circle cx="100" cy="100" r="78.5" stroke-width=".6"/><circle cx="100" cy="100" r="55" stroke-width=".6"/><circle cx="100" cy="100" r="51.5" stroke-width="1.6"/></g>'
            f'<text fill="currentColor" font-size="11.2" font-weight="600" textLength="412" lengthAdjust="spacing"><textPath href="#ax-seal-arc" textLength="412" lengthAdjust="spacing">{text}</textPath></text>'
            '<g transform="translate(77.5 78.2) scale(.193)" fill="currentColor"><path d="M0 0H137V43H43V137H0Z"/><path d="M185 0H233V137H145V226H0V185H90V88H185Z" opacity=".72"/></g></svg>')


def avatar(name):
    """The founder's byline picture: a 44px round photo, or the typeset monogram until FOUNDER_PHOTO is set."""
    if FOUNDER_PHOTO:
        return f'<img class="ax-avatar ax-photo" src="/{FOUNDER_PHOTO}" alt="{name}" width="44" height="44" loading="lazy">'
    return f'<span class="ax-avatar ax-mono" role="img" aria-label="{name}">{FOUNDER_MONOGRAM}</span>'


def note_for(r):
    if r["ex3"] < 0:
        return f"Behind its index by {spc(r['ex3'])[1:]} a year over three years, and {ordinal(r['rank'])} of {r['of']} in its group."
    return f"Ahead of its index, but {ordinal(r['rank'])} of {r['of']} in its group."


def sample_table(B, rows):
    e = B.e
    body = ""
    for r in rows:
        f, rev = r["f"], r["mark"] == "Review"
        cls = "pos" if r["ex3"] >= 0 else "neg"
        mark = (f'<span class="ax-mark ax-review">{MK["Review"]}Review</span>' if rev else f'<span class="ax-mark">{MK[r["mark"]]}{r["mark"]}</span>')
        tr = '<tr class="ax-has-note">' if rev else "<tr>"
        body += (f'{tr}<td class="c-f"><a class="ax-fn" href="{f["_url"]}">{e(short_name(f))}</a>'
                 f'<span class="ax-cat">{e(f["category"])}, {ordinal(r["rank"])} of {r["of"]}</span>'
                 f'<span class="ax-vline"><span>{lakh(r["amount"])}</span><span class="{cls}">{spc(r["ex3"])} a year vs index</span></span></td>'
                 f'<td class="c-v">{lakh(r["amount"])}</td><td class="c-x {cls}">{spc(r["ex3"])}</td><td class="ax-markcell">{mark}</td></tr>')
        if rev:
            body += f'<tr class="ax-noterow"><td colspan="4"><p class="ax-note ax-tilt">{e(note_for(r))}</p></td></tr>'
    total = sum(r["amount"] for r in rows)
    return ('<table class="ax-wp"><caption class="ax-vh">Sample review: each fund with its category and rank among similar funds, its value, '
            'its 3-year return against its index, and the mark</caption>'
            '<thead><tr><th scope="col">Fund</th><th scope="col">Value</th><th scope="col">3 years<br>vs index</th><th scope="col" class="ax-th-l">Mark</th></tr></thead>'
            f'<tbody>{body}</tbody><tfoot><tr><td>Total, {len(rows)} funds</td><td>{lakh(total)}<span class="ax-dbl" aria-hidden="true"></span></td>'
            '<td class="c-x" colspan="2"></td></tr></tfoot></table>')


def doc_links(B, rows):
    """'Scheme documents (SID and KIM)': each sample scheme, linked to its fund house's website"""
    return ", ".join(f'<a href="{AMC_SITE[r["f"]["amc"]]}" target="_blank" rel="noopener">{B.e(short_name(r["f"]))}</a>' for r in rows)


def faqs():
    return [
        ("What does the review cost?",
         "Nothing. The written review and the call are free. If you later invest through us, the fund houses pay us a trail commission on "
         "Regular plans, included in the fund's expense ratio. There is no separate fee, now or later."),
        ("Whose funds can you review?",
         "The whole family's: yours, your spouse's, your parents' and your children's. Send each person's CAS and you get one written review, "
         "with each person's tax worked out on its own, since each has their own slab and their own ₹1.25 lakh allowance. "
         "Family members who live abroad are included; for them we also cover the TDS fund houses deduct on redemptions."),
        ("What is a CAS, and how do I get one?",
         "A Consolidated Account Statement lists every mutual fund a person holds, across all fund houses, with each purchase. Request it on "
         "the CAMS or KFintech website: choose the detailed statement, enter the PAN and email, and set a password. It arrives by email "
         "within minutes."),
        ("Do I have to move my money to Aeterna?",
         "No. The review is yours to act on wherever you invest. If you would like us to carry it out, we can: your investments stay in your "
         "own name with each fund house, and we place every transaction only on your instruction."),
        ("Is my data safe?",
         "Your CAS stays password-protected and is opened only to prepare your review. We never share it or upload it to a public tool, your "
         "PAN is masked on every page we send, and we delete the file within 30 days unless you become a client. We will never ask for a "
         "bank password, card details or an OTP."),
        ("What happens after the call?",
         "If you want to go ahead, we make the changes with you, in the order and on the dates in your review. After that we look at the "
         "family's funds again every six months, and before every 31 March."),
    ]


def render(B, funds, founders):
    """The home view's markup (the app's data-view="home"), the FAQ structured data and the page's figures."""
    e, O = B.e, B.ORG
    ev, rows, tx = evidence(funds), sample_funds(funds), tax_example()
    name, role, linkedin = founder(founders)
    co_name, co_role, co_url = founder(founders[1:]) if len(founders) > 1 else ("", "", "")
    asof = date.fromisoformat(max(f["nav_date"] for f in funds if f.get("nav_date"))[:10])
    wa = B.wa_link(WA_TEXT)
    phone = O["phone"].replace("-", " ")
    btn_wa = f'<a class="ax-btn ax-primary" href="{wa}" target="_blank" rel="noopener">{ICO_WA}Send your CAS on WhatsApp</a>'
    med = ev["median"]
    med_txt = (f"The typical fund was ahead by {abs(med) * 100:.1f}% a year." if med > 0.0005 else
               f"The typical fund was behind by {abs(med) * 100:.1f}% a year." if med < -0.0005 else "The typical fund roughly matched its index.")
    ev_h = ("Most funds earn their place. Some don’t. A review shows you which are yours." if ev["pct"] < 50 else
            "Many funds trail their index. A review shows you whether yours do.")
    units = "".join('<i class="t"></i>' if x < 0 else "<i></i>" for x in ev["sorted"])
    faq = faqs()
    faq_html = "".join(f"<details><summary>{e(q)}</summary><div class=\"ax-a\"><p>{e(a)}</p></div></details>" for q, a in faq)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    tax_c = (f"Units carrying {inr(tx['c_now'])} of gains between {dmy(tx['lt_from'])} and {dmy(TAX_YEAR_END)}; "
             f"the rest ({inr(tx['c_next'])}) in April 2027, under a new year’s allowance.")
    byline = f'<p class="ax-by">{avatar(e(name))}<span><b>{e(name)}, {e(role)}</b></span></p>'
    html = f"""<div data-view="home" class="ax">
<section class="ax-hero" data-hero aria-labelledby="ax-h1">
 <div class="ax-wrap ax-hero-grid">
  <div class="ax-hero-main">
   <h1 id="ax-h1">A free written review of your family’s mutual funds, and the tax on them.</h1>
   <p class="ax-lede">Send the CAS statements for the family: yours, your spouse’s, your parents’, your children’s. Within 48 hours you get a written review of every fund and every purchase, with the tax worked out. Then we talk it through.</p>
   <div class="ax-actions">{btn_wa}<a class="ax-textlink" href="/invest/portfolio-review/">How the review works</a></div>
   <div class="ax-signed">
    {byline}
    <p class="ax-signed-note">Reads every family’s review himself and signs it. You speak to him, every time.</p>
   </div>
  </div>
  <figure class="ax-doc ax-draw" id="sample">
   <div class="ax-paper">
    {guilloche("ax-g1")}
    <div class="ax-paper-head">
     <span class="ax-paper-brand">{logo_mark(22)}<b>Aeterna Wealth</b></span>
     <span class="ax-paper-title">Written review: every fund</span>
     <span class="ax-redact"><span>Family <i aria-label="name redacted"></i></span><span>PAN <i class="s" aria-label="redacted"></i>1234X</span><span>Prepared {dmy(asof)}</span></span>
     {seal(e(O['name']), O['arn'])}
    </div>
    <div class="ax-paper-body">{sample_table(B, rows)}</div>
    <div class="ax-signoff">
     <div class="ax-signline"><span class="ax-sig" aria-hidden="true">{e(name)}</span><span class="ax-signcap">Reviewed and signed, {dmy(asof)}</span></div>
     <span class="ax-ref">Page 2 of 4</span>
    </div>
   </div>
   <figcaption>A redacted sample. The family and its holdings are made up; every fund record is real, as of {dmy(asof)}. “3 years vs index”: the fund’s yearly return minus its index’s (Total Return Index), after the fund’s expenses; the rank is among similar funds. Add: keep it, and send new money here. Keep: hold as it is. Review: a second look, timed for tax. Marks follow each fund’s track record, not a forecast. Read the scheme documents (SID and KIM) before investing, on each fund house’s website: {doc_links(B, rows)}.</figcaption>
  </figure>
 </div>
</section>

<section class="ax-ruled" aria-labelledby="ax-offer-h">
 <div class="ax-wrap ax-split">
  <div class="ax-split-head">
   <h2 id="ax-offer-h">One review, for the whole family</h2>
   <p class="ax-lede">A chartered accountant reads every fund your family holds, and the tax on it, and writes down what he finds. Within 48 hours of your CAS, then a call. It is free.</p>
   {btn_wa}
  </div>
  <dl class="ax-covers">
   <div><dt>You, your spouse, your parents, your children</dt><dd>Every fund each of you holds, across every fund house, in one written review.</dd></div>
   <div><dt>Each fund against its index and its peers</dt><dd>From the same fund records this site publishes every weekday.</dd></div>
   <div><dt>Each purchase, for tax</dt><dd>What is long-term, what isn’t yet, and the date that changes. Each person’s own slab and allowance.</dd></div>
   <div><dt>What to do, in order</dt><dd>Dated steps with the tax on each, so nothing is redeemed on the wrong day.</dd></div>
   <div><dt>Family abroad</dt><dd>Their Indian funds are covered too, with the TDS fund houses deduct on redemptions.</dd></div>
  </dl>
 </div>
</section>

<section class="ax-ruled" aria-labelledby="ax-how-h">
 <div class="ax-wrap">
  <div class="ax-sec-head"><h2 id="ax-how-h">Three steps</h2><p class="ax-lede">Nothing to fill in, nothing to sign.</p></div>
  <ol class="ax-steps">
   <li class="ax-step"><span class="ax-n" aria-hidden="true">1</span><h3>Send each CAS</h3><p>Each family member requests their Consolidated Account Statement from CAMS or KFintech. It arrives by email in minutes; forward it to us on WhatsApp or email, with the password in a separate message.</p><p class="ax-small"><a href="/invest/portfolio-review/#how-to-get-a-cas">How to get a CAS</a></p></li>
   <li class="ax-step"><span class="ax-n" aria-hidden="true">2</span><h3>A written review within 48 hours</h3><p>Every fund against its index and the funds it competes with. Every purchase sorted for tax: what is long-term, what isn’t yet, and when that changes.</p></li>
   <li class="ax-step"><span class="ax-n" aria-hidden="true">3</span><h3>Then a call</h3><p>About 30 minutes, at a time that suits you. We go through the review, answer your questions, and agree what, if anything, to change and when.</p></li>
  </ol>
 </div>
</section>

<section class="ax-ruled ax-tax" aria-labelledby="ax-tax-h">
 <div class="ax-wrap">
  <div class="ax-tax-grid">
   <div class="ax-tax-main">
    <h2 id="ax-tax-h">The fund is half the question. The tax is the other half.</h2>
    <p class="ax-lede">The right change made on the wrong date can cost more than it gains. Because a chartered accountant does the review, the tax comes worked out.</p>
    <ul class="ax-worklist">
     <li><b>Old or new regime</b><span>Checked against each person’s own income and deductions.</span></li>
     <li><b>The {inr(tx['allow'])} allowance</b><span>Long-term gains on equity funds are tax-free up to {inr(tx['allow'])} a person each tax year. Unused, it lapses on 31 March.</span></li>
     <li><b>Which units, and when</b><span>The date each purchase turns long-term (after 12 months for equity funds), and when exit loads end.</span></li>
     <li><b>Advance tax</b><span>Gains you intend to book are built into your instalments, so there is no interest to pay later.</span></li>
    </ul>
   </div>
   <figure class="ax-paper ax-comp">
    {guilloche("ax-g2")}
    <div class="ax-paper-head"><span class="ax-paper-title">Computation: taking {inr(REDEEM)} out of one equity fund</span><span class="ax-ref">Illustration</span></div>
    <div class="ax-paper-body">
     <div class="ax-line"><span>Gain in the units being redeemed</span><span class="ax-amt">{inr(GAIN_LT + GAIN_ST)}</span><span class="ax-sub">{inr(GAIN_LT)} on units held over a year; {inr(GAIN_ST)} on units bought on {dmy(NEW_UNITS_BOUGHT)}</span></div>
     <div class="ax-opt"><p class="ax-opt-h"><span>A. Redeem everything today</span><span class="ax-amt">{inr(tx['a'])}</span></p><p>{inr(GAIN_ST)} short-term at {tx['st'] * 100:g}% ({inr(tx['a_st'])}), plus {inr(GAIN_LT - tx['allow'])} long-term at {tx['lt'] * 100:g}% after the allowance ({inr(tx['a_lt'])}).</p></div>
     <div class="ax-opt"><p class="ax-opt-h"><span>B. Wait until {dmy(tx['lt_from'])}</span><span class="ax-amt">{inr(tx['b'])}</span></p><p>All {inr(GAIN_LT + GAIN_ST)} is long-term by then: {inr(GAIN_LT + GAIN_ST - tx['allow'])} taxed at {tx['lt'] * 100:g}% after the allowance.</p></div>
     <div class="ax-opt ax-win"><p class="ax-opt-h"><span>C. Split it across 31 March</span><span class="ax-amt">{inr(tx['c'])}<span class="ax-dbl" aria-hidden="true"></span></span></p><p>{tax_c}</p></div>
     <p class="ax-note ax-tilt">Same fund, same money. {inr(tx['saving'])} less tax.</p>
     <p class="ax-foot">Assumes no other equity gains in either year. Before surcharge and 4% cess; option A would usually also pay an exit load on the newer units. Rates for tax year {TAX_YEAR} under {TAX_ACT}.</p>
    </div>
   </figure>
  </div>
 </div>
</section>

<section class="ax-ruled ax-evidence" aria-labelledby="ax-ev-h">
 <div class="ax-wrap ax-ev-grid">
  <div>
   <p class="ax-figure"><span class="ax-bignum">{ev['pct']}%</span><span class="ax-figure-cap">of actively managed equity funds returned less than their own index over three years</span></p>
   <h2 id="ax-ev-h">{ev_h}</h2>
   <p class="ax-lede">Of {ev['n']:,} actively managed equity funds (Regular plans) rated with a three-year record, {ev['behind']:,}, or {ev['pct']}%, returned less than their own index over the last three years. {med_txt}</p>
   <p class="ax-note ax-tilt">A past record, not a forecast.</p>
  </div>
  <div class="ax-ev-fig">
   <div class="ax-units" role="img" aria-label="{ev['n']:,} squares, one per fund; {ev['behind']:,} are marked as behind their index over three years">{units}</div>
   <div class="ax-legend"><span><i class="t"></i>Behind its index: {ev['behind']:,}</span><span><i></i>Ahead of or level with its index: {ev['ahead']:,}</span></div>
   <p class="ax-small ax-muted">One square per fund, ordered from furthest behind its index to furthest ahead. Returns after each fund’s expenses, against its Total Return Index, three years to {dmy(asof)}. <a href="/method/">How we measure</a>.</p>
  </div>
 </div>
</section>

<section class="ax-ruled" aria-label="Who reads your review, and how Aeterna is paid">
 <div class="ax-wrap ax-who-grid">
  <div class="ax-letter">
   <blockquote><p>“Most portfolios I see hold good funds bought for good reasons, and tax nobody planned. I look at both together, because that’s where a family’s money quietly gains or loses.”</p></blockquote>
   {byline}
   <p class="ax-role">Co-founder of {e(O['name'])}{f' with {e(co_name)}, {e(co_role)}' if co_name else ''}. <a href="{linkedin}" target="_blank" rel="noopener">LinkedIn profile</a></p>
  </div>
  <div class="ax-paid">
   <h2>How Aeterna is paid</h2>
   <p>The review is free. If you invest through us in Regular plans, the fund house pays us a trail commission, which is already included in the fund’s expense ratio. You pay no separate fee, now or later.</p>
   <p class="ax-paid-links"><a href="/disclosures/#commission">Commission we earn</a><a href="/about/">About Aeterna</a></p>
  </div>
 </div>
</section>

<section class="ax-ruled" aria-labelledby="ax-faq-h">
 <div class="ax-wrap ax-split">
  <div class="ax-split-head"><h2 id="ax-faq-h">Questions people ask first</h2></div>
  <div class="ax-faq">{faq_html}</div>
 </div>
</section>

<section class="ax-book" id="book" aria-labelledby="ax-book-h">
 <div class="ax-wrap ax-book-grid">
  <div>
   <h2 id="ax-book-h">Book your free review</h2>
   <p class="ax-lede">Tell us where to reach you. We’ll message you on WhatsApp within one working day to fix a time and explain how to send the CAS.</p>
   <ul class="ax-plain">
    <li>Free: the written review and the call</li>
    <li>A chartered accountant works through the tax</li>
    <li>No obligation to invest through us</li>
   </ul>
  </div>
  <div class="ax-slip">
   <h3>Request a call back</h3>
   <p class="ax-small ax-muted">Takes under a minute.</p>
   <form class="ax-form" id="axBook" data-wa="{B.WA}" novalidate>
    <div class="ax-field ax-full"><label for="ax-name">Your name</label><input id="ax-name" name="name" autocomplete="name" required></div>
    <div class="ax-field"><label for="ax-phone">Mobile number</label><input id="ax-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" pattern="\\+?[0-9 ]{{10,16}}" required><div class="ax-hint">We’ll WhatsApp you on this number.</div></div>
    <div class="ax-field"><label for="ax-city">City</label><input id="ax-city" name="city" autocomplete="address-level2"></div>
    <div class="ax-field ax-full"><label for="ax-size">Roughly how much is in mutual funds, across the family?</label>
     <select id="ax-size" name="size"><option value="">Choose a range</option><option>Under ₹10 lakh</option><option>₹10 lakh to ₹25 lakh</option><option>₹25 lakh to ₹50 lakh</option><option>₹50 lakh to ₹1 crore</option><option>Over ₹1 crore</option><option>Not sure</option></select></div>
    <div class="ax-field ax-full ax-check"><input id="ax-abroad" name="abroad" type="checkbox"><label for="ax-abroad">Someone in the family lives outside India</label></div>
    <div class="ax-hp" aria-hidden="true"><label for="ax-website">Leave this empty</label><input id="ax-website" name="website" tabindex="-1" autocomplete="off"></div>
    <div class="ax-full"><button class="ax-btn ax-primary" type="submit">Request a call back</button></div>
    <div class="ax-full ax-or">or</div>
    <div class="ax-full"><a class="ax-btn ax-quiet" href="{wa}" target="_blank" rel="noopener">{ICO_WA}<span>WhatsApp us: <span class="ax-nw">{e(phone)}</span></span></a></div>
    <p class="ax-full ax-small ax-muted">We use these details only to arrange your review. See our <a href="/privacy/">privacy policy</a>.</p>
   </form>
   <div class="ax-done" role="status" tabindex="-1" hidden><p><b>Thank you<span data-n></span>.</b> <span data-msg></span></p></div>
  </div>
 </div>
</section>
</div>"""
    bar = (f'<div class="ax-bar" aria-label="Book a review"><a class="ax-btn ax-primary" href="#book">Book a free review</a>'
           f'<a class="ax-btn ax-quiet" href="{wa}" target="_blank" rel="noopener" aria-label="WhatsApp us">{ICO_WA}</a></div>')
    figures = {"ev": {k: v for k, v in ev.items() if k != "sorted"}, "sample": [(r["f"]["code"], r["mark"], r["rank"], r["of"], round(r["ex3"] * 100, 1)) for r in rows],
               "tax": {k: tx[k] for k in ("a", "b", "c")}}
    return html, bar, faq_ld, figures
