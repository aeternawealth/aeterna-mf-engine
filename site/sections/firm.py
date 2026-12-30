"""The firm: /about/, /start/, /how-we-are-paid/, /contact/ and the policy pages.

Who opens each, what they are worried about, and what they know after 60 seconds:
- /about/            sent by a friend; "is this real, and who are they?"; the register to check, the work we do, whom we turn away.
- /start/            often the first page they see; "what have I let myself in for?"; the five steps, and what we never ask for.
- /how-we-are-paid/  "what is the catch?"; who pays, how much in rupees, and where their own statement prints it.
- /contact/          ready to write; "what do I say?"; a first message, a number, a door.
Facts only the owner has are in site/owner_facts.py and show here once filled. The commission example is AMFI's own figure
(tools/commission_average.py). The AMFI register was read on REG_READ; a test fails when the registration runs out."""
import json
import shutil
from datetime import date

import closings
import home_page as HP
import kit as K
import nav
import owner_facts as OF
import shell as SH
from sections import review as RV

ARN_FROM, ARN_TO, REG_READ = date(2025, 1, 6), date(2028, 1, 5), "25 December 2026"
AMFI = "https://www.amfiindia.com/locate-distributor"
UPDATED = "25 December 2026"
STATEMENT = "/invest/portfolio-review/#statement"
SAMPLE = "/invest/portfolio-review/sample/"
CODE = ("AMFI Master Circular for distributors, 14 January 2026", "https://www.amfiindia.com/uploads/AMFI_Master_Cicular_for_MF_Ds_3c7f5ee44f.pdf")
SEBI_MF = ("SEBI Master Circular for Mutual Funds, 20 March 2026", "https://www.sebi.gov.in/sebi_data/attachdocs/mar-2026/1774024028162.pdf")
SEBI_PMS = ("SEBI Master Circular for Portfolio Managers, 16 July 2025", "https://www.apmiindia.org/storagebox/images/Circulars/Master%20Circular%20for%20Portfolio%20Managers%20-%2016th%20July'25.pdf")

CLOSING = (
    ("/about/", "Give us half an hour.", "You will know by the end of it whether we are your people.", "Talk to us",
     "Hello Aeterna, we have read about your firm and would like half an hour to talk about our family’s money.", ("/start/", "What happens after you message")),
    ("/how-we-are-paid/", "Ask us anything about this.", "What we earn on anything you hold, or are thinking of.", "Ask us what we earn",
     "Hello Aeterna, what would you earn if we invest in ____?", ("/start/", "What happens after you message")),
)

# the first line is the hardest part: (what it is about, the message)
FIRST = (
    ("It is all in a savings account.", "Hello Aeterna, almost everything we have is in a savings account. Where do we start?"),
    ("We have too many funds.", "Hello Aeterna, we have a lot of mutual funds and do not know which ones matter. Can you look at them?"),
    ("I have a few SIPs I have not looked at in years.", "Hello Aeterna, I have a few SIPs I have not looked at in years. Are they still right for us, and what should I send you?"),
    ("A large sum has come in.", "Hello Aeterna, a large sum has come into our account and we do not want to hurry. What comes first?"),
    ("We are selling a property.", "Hello Aeterna, we are selling a property. What will the tax be, and which dates are ours?"),
    ("We are about to redeem something.", "Hello Aeterna, before we redeem an investment, what will the tax be, and does the date matter?"),
    ("My father has always handled this.", "Hello Aeterna, my father has always looked after the family’s investments. We need help to understand what there is."),
    ("Someone in the family has died.", "Hello Aeterna, someone in our family has died and we do not know what investments there are. What should we do first?"),
)


# ---------------------------------------------------------------- shared pieces
def dl(rows, cls="fm-dl"):
    return f'<dl class="{cls}">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in rows if b) + "</dl>"


def out(url, label):
    return f'<a href="{K.esc(url)}" target="_blank" rel="noopener">{label}</a>'


def reach(B):
    O = B.ORG
    phone, tel = O["phone"].replace("-", " "), O["phone"].replace("-", "")
    return {"phone": phone, "tel": tel, "call": f'<a href="tel:{tel}">{phone}</a>', "mail": f'<a href="mailto:{O["email"]}">{O["email"]}</a>', "office": f'{O["street"]}, {O["city"]} {O["pin"]}'.replace("B-5/7", "<span class=fm-nb>B-5/7</span>")}


def d(x):
    return f"{x.day} {x.strftime('%B %Y')}"


def register(B, also=""):
    """how to check us, beside what AMFI's page answers. also: a line under the three steps"""
    row = dl([("ARN", "317889"), ("ARN Holder’s Name", "AETERNA WEALTH PRIVATE LIMITED"), ("ARN Valid From", ARN_FROM.strftime("%d %b %Y")), ("ARN Valid Till", ARN_TO.strftime("%d %b %Y")), ("City", "New Delhi, 110029")], "fm-row")
    return (f'<div class="fm-reg"><div><ol class="fm-how"><li>Open {out(AMFI, "AMFI’s register")}. AMFI is the mutual fund industry’s own association, and it keeps the list of everyone allowed to distribute funds.</li>'
            "<li>Type <b>317889</b> in the search box.</li><li>One line comes back. The name and the dates should match the ones here.</li></ol>" + also + "</div>"
            f'<div class="fm-ans"><p>What the register answers</p>{row}<p class="kt-fine">Read on {REG_READ}. An ARN is a distributor’s registration number.</p></div></div>')


def family_page():
    """the first page of what a family receives: the home page's made-up family, its figures read from site/home_page.py"""
    H = {**HP.KEPT, **HP.DATED, **HP.YEARS}
    funds = [k for k in H if "Fund" in k and "fund (PPF)" not in k]
    review = "Large Cap Fund 2"
    rest = sum(H[k] for k in funds if k != review)
    rows = [("Savings account", H["Savings account"], "₹8,00,000 of it goes into funds, a little each week", ""), (review, H[review], K.hl("Redeem in two parts, 19 March and 5 April. Tax: ₹0") + K.ref(2), "In one go today, the tax would be " + K.inr(RV.tax_now()["now"])),
            ("Six other funds", rest, "Keep. One nominee was left blank: add it" + K.ref(3), ""), ("Equity PMS 1", H["Equity PMS 1"], "Nothing needed", ""), ("Private credit AIF 1", H["Private credit AIF 1"], "₹20,00,000 to pay in May. Kept ready", ""),
            ("Provident fund (PPF)", H["Provident fund (PPF)"], "Nothing needed", ""), ("Fixed deposit", H["Fixed deposit"], "Matures in August. We ask in July what it is for next", ""), ("Government company bond 1", H["Government company bond 1"], "Comes back in September", "")]
    total = sum(v for _, v, _, _ in rows)
    if total != sum(H.values()) or len(funds) != 8:      # seven funds, one of them in two folios
        raise SystemExit("the family page on /about/ does not match site/home_page.py")
    body = '<ul class="fm-fam">' + "".join(f"<li><b>{n}</b><span>{K.inr(v)}</span><p>{w}{f'<small>{x}</small>' if x else ''}</p></li>" for n, v, w, x in rows) + "</ul>"
    return K.sheet("Everything the family owns" + K.ref(1), body, ("Fourteen investments, from apps, a bank and a steel almirah. Now there is one total.", "What to do, on which date, and what the tax will be. Nothing happens until you say yes.", "The gaps in the paperwork, found before anyone needs them."),
                   K.inr(total), foot="A made-up family. Funds are numbered, not named, and every figure is an example. " + nav.link(SAMPLE, "Read their whole review", missing="drop"), heading="This is what you get from us.", id="page", row=True)


def put(B, urls, path, title, desc, body, og="og-firm.png", **kw):
    """a page with its own picture for WhatsApp and other previews (drawn by sections/firm_og.html)"""
    if path in closings.NONE:       # nothing dark follows: leave room above the footer
        body += '<div class="fm-end"></div>'
    K.put(B, urls, path, title, desc, body, **kw)
    f = B.page_file(path)
    f.write_text(f.read_text(encoding="utf-8").replace(B.SITE + "/og.png", f"{B.SITE}/{og}"), encoding="utf-8")


# ---------------------------------------------------------------- /about/
def people():
    """who runs the firm, then the team, as the owner gives the facts: how many, what each does, what they did before."""
    run = OF.line("Aeterna Wealth is run by {}, {}.", *OF.RUN_BY)
    size = OF.line("There are {} of us.", OF.TEAM_SIZE)
    text = " ".join(x for x in (run and f"{run} When you write or call, it is our own team that replies.", size, OF.TEAM_EXPERIENCE or "", OF.WHO_REPLIES or "") if x)
    work = '<ul class="kt-pts">' + "".join(f"<li>One of us {w}.</li>" for w in OF.TEAM_WORK) + "</ul>" if OF.TEAM_WORK else ""
    return K.aside("Who looks after it", (f"<p>{text}</p>" if text else "") + work) if text or work else ""


def about(B, urls):
    R, pms = reach(B), json.loads((B.S / "data" / "pms.json").read_text(encoding="utf-8"))["n_all"]
    body = K.opening("We look after what a family owns, and the tax on it.",
                     "We are one team, in New Delhi. We put all of it on one page, say what needs doing and by when, and then see that it is done.",
                     "question", "/about/", actions=K.say(CLOSING[0][4], "Talk to us") + f'<a href="tel:{R["tel"]}">Call {R["phone"]}</a>',
                     facts=[("Where", "Safdarjung Enclave, New Delhi"), ("To begin with us", "No minimum"), ("Registered", '<a class="fm-nb" href="#check">ARN-317889</a>, with AMFI'),
                            ("How we are paid", nav.link("/how-we-are-paid/", "By commission. No separate fee")), ("After you write", nav.link("/start/", "A reply within one working day"))])
    L = nav.link
    body += people()
    body += family_page()
    body += K.section(register(B, f'<p class="fm-also">You can also read {L("/method/", "how we rate a fund")} and {L("/editorial-policy/", "where our numbers come from")}.</p>'), "Check us in half a minute.", "Do the same with anyone who offers to look after your money.", id="check")
    body += K.section(dl([(L("/mutual-funds/", "Mutual funds"), "Every folio, in every name."), (f'{L("/invest/pms/", "PMS")} and {L("/invest/aifs/", "AIFs")}', "When they do something your funds do not."),
                          (f'{L("/invest/bonds/", "Bonds")} and deposits', "And what each is for once it comes back."), ("The cash", "That has been lying in savings by accident."), (L("/income-tax/", "The tax"), "On all of it."),
                          ("The paperwork", f'KYC, nominees, a changed bank account, {L("/when/someone-has-died/", "units to be claimed")}.'), ("The memory", "What you hold, and why, written so that anyone at home could pick it up tomorrow.")], "fm-dl two fm-all"), "Hand all of it to one office.")
    when = (("Every month", f"We read the figures of {K._group(len(B.FUNDS))} funds and {K._group(pms)} PMS strategies. {K.hl('By the 20th')}, each fund you hold is checked against our latest ratings."),
            ("January to March", "Which gains to take free of tax before 31 March, and what is better left until April."), ("April to July", "Last year’s gains go into your return. We look at them with you."),
            ("June", "The yearly review. We go through everything with you, and write it down again."), ("December", "A shorter check: what has changed, and what is worth doing before 31 March."))
    body += K.section('<dl class="fm-cal">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in when) + "</dl>", "Our year, for your money", "Most months need nothing from you. The work goes on.")
    body += K.pair(("Come to us if", ["The family’s money is in six places and no one has the whole list.", "A property is sold, someone retires, or a large sum comes in.", "You want the reason, and the tax, before you say yes."]),
                   ("We say no to", ["Tips on shares, and quick trades.", "A promise of returns. Nobody can keep one.", "Insurance as an investment."]), "Whom we suit", id="who-we-suit")
    photo = ""
    if OF.OFFICE_PHOTO:
        shutil.copy(B.S / OF.OFFICE_PHOTO[0], B.DIST / OF.OFFICE_PHOTO[0])
        photo = f'<img class="fm-ph" src="/{OF.OFFICE_PHOTO[0]}" alt="{K.esc(OF.OFFICE_PHOTO[1])}" loading="lazy">'
    body += K.section(photo + dl([("Name", B.ORG["name"]), ("Directors", OF.DIRECTORS), ("Incorporated", OF.INCORPORATED), ("CIN", OF.CIN), ("Registered office", OF.REGISTERED_OFFICE),
                                               ("Registration", f"AMFI-registered Mutual Fund Distributor, <span class=fm-nb>ARN-317889</span>, valid from {d(ARN_FROM)} to {d(ARN_TO)}"), ("Office", R["office"]), ("Hours", "Monday to Saturday, 10 am to 7 pm"),
                                               ("Phone and WhatsApp", R["call"]), ("Email", R["mail"])], "fm-dl two"), "The company", "Name, registration, office and hours.", "company")
    body += K.consequence("Your money never passes through us.", "It makes this journey without us.",
                          '<ol class="fm-way"><li><b>Your bank</b><span>You approve each payment yourself.</span></li><li><b>The fund house, manager or platform</b><span>It invests the money, and sends you the statement.</span></li>'
                          "<li><b>Your own name</b><span>What you hold stays yours, and so does the page we write.</span></li></ol>")
    body += K.nexts(("/calculators/", "Calculators", "Put in your own sum and your own date."), ("/method/", "How we rate", "The rules, and where they could be wrong."), ("/invest/portfolio-review/", "Your review, in writing", "What to send us, and what comes back."))
    put(B, urls, "/about/", "About us: who we are and how to check us", "One team in New Delhi for a family’s investments, wealth and tax. The page you get, our year, whom we suit, and how to check our registration, ARN-317889.", body, pr="0.9", ld=(B.ORG_LD,))


# ---------------------------------------------------------------- /start/
CHAT = (("you", "Hello. Our neighbour gave us your number. Some of it is in savings, and there are old funds. Where do we start?"),
        ("us", "Glad you wrote. Three questions. What is the money for? When will you need it? And where is it today?"),
        ("you", "My daughter’s college, in 2030. The rest, honestly, we have never decided."),
        ("us", "That is enough to begin with. No papers yet. When can we call you?"))


def starters(B):
    li = "".join(f'<li><a href="{K.esc(B.wa_link(m))}" target="_blank" rel="noopener"><b>{t}</b><span>{m}</span></a></li>' for t, m in FIRST)
    return f'<ul class="fm-say">{li}</ul>'


def start(B, urls):
    R, L = reach(B), nav.link
    hello = "Hello Aeterna, we were given your name and would like to talk about our family’s investments."
    chat = "".join(f'<p class="{w}"><span class="vh">{"The family" if w == "you" else "Our team"}: </span>{t}</p>' for w, t in CHAT)
    body = ('<div class="wrap kt-o kt-o-said fm-st"><div class="kt-ol">' + K.crumbs("/start/") + "<h1>You message us. Then what?</h1>"
            '<p class="kt-say">We are Aeterna Wealth, an office in New Delhi that looks after families’ investments and the tax on them. Here is what happens, before you send a word.</p>'
            f'<div class="kt-go">{K.say(hello, "Message us on WhatsApp")}<a href="tel:{R["tel"]}">Call {R["phone"]}</a></div>'
            + dl([("Who replies", OF.WHO_REPLIES or "Our own team, within one working day"), ("Registered", f"<span class=fm-nb>ARN-317889</span>, with AMFI. {L('/about/#check', 'Check us in half a minute')}"), ("What you pay us", f"Nothing for the call or the review. {L('/how-we-are-paid/', 'How we are paid')}"),
                  ("The least you can begin with", "We have no minimum")], "fm-four")
            + f'</div><figure class="fm-chat"><div>{chat}</div><figcaption>An example. The family is made up.</figcaption></figure></div>')
    body += K.spine([
        dict(when="First", now=True, title="A reply within one working day", body="<p>Three questions: what the money is for, when you need it, and where it is today. Answer them in a line each, or say that you would rather talk.</p>"),
        dict(when="Then", title="A talk, on the phone or at our office", body="<p>About half an hour, and no papers yet. We ask who depends on this money, what is coming up in the family, and how large a fall you could sit through. We write your answers down.</p>"),
        dict(when="When you are ready", title="You send what you have", body=f"<p>For mutual funds, one free statement lists every fund in your name: {L(STATEMENT, 'how to get it')}. For everything else, the last statement you can find, or a list typed on WhatsApp. Send it messy. Sorting it is our part.</p>"
             "<p>Send its password separately.</p>"),
        dict(when="When it is ready", title="The review, in writing", body=f"<p>{OF.line('It takes about {} working days. ', OF.REVIEW_DAYS)}It says what to keep, what to change, when, and what the tax will be. If nothing needs to change, it says that.</p><p>We go through it together, line by line. {L(SAMPLE, 'See a full sample', missing='drop')}</p>"),
        dict(when="After that", title="You decide", body="<p>There is no last date for an answer.</p>", ways=[
            ("We look after it from here", "<p>You approve every order yourself, on your own phone. Each month we check your funds. Each June we write the review again, and in December we do a shorter check.</p>"),
            ("You keep the review", "<p>Act on it yourself, or on part of it, or put it in a drawer. It is yours, and we send no bill.</p>")])],
        "Five steps, and you can stop at any of them.", rail='<div class="fm-never"><h4>What we never ask for</h4><ul><li>An OTP</li><li>A bank password or a card number</li><li>Money in our own account</li><li>A decision the same day</li></ul></div>', name="The five steps", id="steps")
    body += K.section(K.qa([
        ("Is it too little, or too untidy?", "It is not too little. We have no minimum, and a first monthly investment is a good place to begin. Only PMS and AIFs have one, set by SEBI. Untidy is normal too, and sorting it is our part."),
        ("Do I have to move everything to you?", f"No. It can stay where it is, Direct plans too. {L('/how-we-are-paid/#direct', 'What we do with them')}"),
        ("Will you keep calling?", "Tell us how you like to be reached: WhatsApp, phone or email. If you would rather not hear from us, say so."),
        ("Who sees my papers?", f"Only the people here who are working on them. We do not discuss one family with another. {L('/privacy/', 'What we keep, and for how long')}"),
        ("Can my wife, husband or father join the talk?", "Please ask them to. The page is written for the person who does not handle the money."),
        ("I live abroad.", (OF.TAKES_NRI and "We look after families living abroad. Tell us which country, and we will find an hour that suits you.") or "Tell us which country, and we will tell you whether we can help."),
    ]), "What people ask before they write")
    send = "https://wa.me/?text=" + __import__("urllib.parse", fromlist=["quote"]).quote(f"This is the office I told you about. It says what happens when we message them: {B.SITE}/start/")
    body += K.section(starters(B) + f'<p class="fm-fwd">Deciding this with someone at home? {out(send, "Send them this page")}.</p>', "Which of these sounds like you?", "Tap one. WhatsApp opens with the words already written. Change them, then send.", id="say")
    body += K.nexts((STATEMENT, "Get your statement", "Four steps, and it is free."), ("/how-we-are-paid/", "How we are paid", "Who pays us, and where you can see it."), (SAMPLE, "Read a whole review", "Ten pages, for a made-up family."))
    put(B, urls, "/start/", "What happens when you message us", "An office in New Delhi that looks after families’ investments and tax. A reply in one working day, a talk, a written review. What we ask, and what we never ask.", body, "og-start.png", pr="0.9")


# ---------------------------------------------------------------- /how-we-are-paid/
# for people who hold Direct plans: fact, no comparison
DIRECT = ("Leave your Direct plans where they are. We put them on your page and look at them the same way, and no one pays us for that. What you invest through us is in Regular plans, and there the fund house pays a commission.")


def rupees(c, eg=1_000_000):
    """type a sum, see a year's commission at AMFI's average. The script in firm.js does the same sum"""
    r = lambda v, k: K.inr(int(v * k / 100 / (s := 10 if v * k < 100_000 else 100) + .5) * s)
    rows = K.table(["Invested for the year", "Commission, about"], [(K.inr(v), r(v, c["rate"])) for v in (100_000, 1_000_000, 10_000_000)], num=(1,), fit=True)
    return (f'<div class="fm-2 fm-rs" data-rs="{c["rate"]},{c["low"]},{c["high"]}"><div class="fm-tx"><form class="kt-in" onsubmit="return false"><div class="kt-f"><label for="rs">What you would have in funds</label><span class="kt-i"><i>₹</i><input id="rs" type="text" autocomplete="off" value="{K._group(eg)}"></span><small>Type 5 lakh, or 2 crore</small></div></form>'
            f'<p class="kt-sent" aria-live="polite">The fund house would pay about <b data-a>{r(eg, c["rate"])}</b> for the year. For most distributors it is between <b data-b>{r(eg, c["low"])}</b> and <b data-c>{r(eg, c["high"])}</b>.</p></div>'
            f"<div>{rows}<p>For that you get your funds chosen with you, one page of everything you hold, a review each June and a shorter check in December, the tax worked out before you redeem, the family’s nominees kept right, and a person who picks up the phone.</p></div></div>")


def paid(B, urls):
    c, L = json.loads((B.S / "data" / "commission.json").read_text(encoding="utf-8")), nav.link
    yr = c["year"][:4] + "-" + c["year"][-2:]
    hold = 1_000_000
    earn = round(hold * c["rate"] / 100, -2)
    lakh_crore = f"{c['assets_crore'] / 1e5:.2f}"
    rng = lambda f, on: OF.line(f" On {on} it is between {{}} and {{}} a year.", *f) if f else ""
    body = K.opening("Our pay comes from the fund house. You pay no separate fee.", "You should never have to wonder how the people across the table earn a living. Here is who pays, and where you can see it.", "question", "/how-we-are-paid/",
                     facts=[("Who pays", "The fund house, by a commission inside the fund’s running costs"), ("What you pay us", "No separate fee"), ("Where your money goes", "From your bank to the fund house, in your name"),
                            ("Where you see it", '<a href="#check">Your own fund statement, in rupees</a>')])
    led = K.ledger([(f"Paid to {K._group(c['distributors'])} distributors in {yr}", f"₹{K._group(c['paid_crore'])} crore"), ("On the money they looked after, on average that year", f"₹{lakh_crore} lakh crore"),
                    ("So, on every ₹100, for one year", f"{c['rate'] * 100:.0f} paise", "sum"), ("On ₹10,00,000 held for the year", f"about {K.inr(earn)}", "total")])
    body += K.section(f'<div class="fm-2"><div class="fm-tx"><p>On a mutual fund, the commission is a small share of what your investment is worth, paid each year for as long as you stay. It sits inside the fund’s expense ratio, so the value you see each day is already after it.</p>'
                      f"<p>It rises and falls with your investment. When you leave, it stops.</p><p>This is not our own rate. It is the average for the distributors that AMFI lists, from AMFI’s own table, with GST included. Eight in ten of them were paid between {c['low'] * 100:.0f} paise and ₹{c['high']:.2f} on every ₹100.</p>"
                      f"<p><b>The rate differs from fund to fund. Ask us for it before you invest.</b>{rng(OF.COMMISSION_FUNDS, 'the funds we suggest')}</p></div><div>{led}</div></div>", "How much is that in rupees?", id="rupees")
    body += K.section(rupees(c), "Now with your own figure", "At the industry’s average rate. It is not a bill: the fund house pays it.", id="yours")
    body += K.section(K.table(("What you hold", "Who pays", "Where you see it"), [
        ("Mutual funds", "The fund house, each year, for as long as you stay." + rng(OF.COMMISSION_FUNDS, "the funds we suggest"), "On your statement, twice a year"),
        ("PMS", "The portfolio manager, year by year, out of the fee it receives." + rng(OF.COMMISSION_PMS, "a PMS"), "Ask us before you invest"),
        ("AIFs", "The AIF’s manager." + rng(OF.COMMISSION_AIF, "an AIF"), "Ask us before you invest"),
        ("Bonds, and anything else", "It depends on the product." + rng(OF.COMMISSION_BONDS, "a bond"), "Ask us before you invest"),
        ("Direct plans you already hold", "No one.", "No commission is paid")]), "Who pays, on what", "Ask us for the amount on any product before you invest.")
    body += K.aside("Do you hold Direct plans?", f'<p class="fm-big">{DIRECT}</p>', id="direct")
    decide = (("What the money is for", "A daughter’s college and a retirement need different things, even in the same family."), ("The date you need it", "Money for next year and money for 2040 do not belong in the same fund."),
              ("The tax", "What it costs to move from where you are, and whether another month changes it."), ("The rating", f"Worked out from public numbers, by rules anyone can read. Commission is not one of them. {L('/method/', 'How we rate')}"))
    body += K.section('<ol class="fm-4">' + "".join(f"<li><h3>{a}</h3><p>{b}</p></li>" for a, b in decide) + "</ol>", "What decides a suggestion", "Four things, in this order.")
    body += K.spine([dict(when="April and October", title="Find the half-yearly statement", now=True, body="<p>If you hold mutual funds, a consolidated account statement for the half year must be sent to you by the 21st of the month that follows it: April, or October. It usually comes by email.</p>"),
                     dict(when="In it", title="Look for the commission paid to your distributor", body="<p>It is printed for each fund, in rupees, before the distributor’s own tax and costs. The fund house reports that number.</p>"),
                     dict(when="Any day", title="Ask us about a line you do not follow", body="<p>Send us a photograph of it.</p>")], "Check it without us.", "The rules make the fund houses tell you.", name="Where to look", id="check")
    body += K.aside("Coming to us from someone else?", "<p>One form moves a fund into our care. You keep the same units, the same folio and the same purchase dates. Nothing is redeemed, so there is no tax.</p>"
                    "<p>Under the industry’s rules, a fund house may pay commission on those units to the new distributor only after 12 months. That changes nothing for you.</p><p>You can change your distributor at any time by writing to the fund house.</p>", id="moving")
    body += K.sources([(f"AMFI: commission paid to distributors, {yr}", c["url"], "Our own addition of every line, 25 December 2026"), (SEBI_MF[0], SEBI_MF[1], "Paras 11.5 (commission), 15.7.4 (your statement), 15.9.1 (leaving)"),
                       (CODE[0], CODE[1], "Para 6.1 (changing distributor), code of conduct 4(c) and 4(f)"), (SEBI_PMS[0], SEBI_PMS[1], "Paras 2.4.1.2 and 2.4.1.3")],
                      method=f"The average is all the commission in AMFI’s table divided by all the average assets in it. The table covers the distributors large enough to be listed, and {yr} is the latest year AMFI has put up.")
    body += K.nexts((STATEMENT, "Get your statement", "Four steps. It lists every fund you hold."), ("/method/", "How we rate", "Commission is not one of the rules."), ("/start/", "When you message us", "Five steps, and you can stop at any of them."))
    put(B, urls, "/how-we-are-paid/", "How we are paid, and where you can see it", "Our pay is a commission from the fund house on Regular plans. You pay no separate fee. What decides a suggestion, and where your statement prints the sum.", body, pr="0.8")


# ---------------------------------------------------------------- /contact/
def contact(B, urls):
    R, L = reach(B), nav.link
    first = "Hello Aeterna, we would like to talk about our family’s investments."
    body = K.opening("Talk to us.", "Tell us what you hold, or that it is all in a savings account. There is no minimum. We reply within one working day.", "question", "/contact/",
                     actions=K.say(first, "Start on WhatsApp") + f'<a href="tel:{R["tel"]}">Call {R["phone"]}</a>',
                     facts=[("Phone and WhatsApp", R["call"]), ("Email", R["mail"]), ("Office", "B-5/7, Safdarjung Enclave, New Delhi"), ("Hours", "Monday to Saturday, 10 am to 7 pm")])
    pick = lambda i, label, opts: K.choice(i, label, [(v, t) for t, v in opts], opts[0][1])
    form = (pick("fw", "What is it about?", [("Our investments", "our family’s investments"), ("Funds we already hold", "the mutual funds we already hold"), ("Money lying in the bank", "money that is lying in the bank"), ("A property or a business sold", "money from a property or a business we have sold"),
                                             ("Retiring", "retiring, and a monthly income"), ("A child’s education", "a child’s education"), ("PMS or AIFs", "a PMS or an AIF"), ("Tax on an investment", "the tax on an investment"), ("A death in the family", "investments left by someone in our family who has died")])
            + pick("fs", "Roughly how much?", [("Say later", ""), ("Just starting, or a monthly sum", "a small sum each month to begin with"), ("Under ₹5 lakh", "under ₹5 lakh"), ("₹5 lakh to ₹25 lakh", "between ₹5 lakh and ₹25 lakh"), ("₹25 lakh to ₹1 crore", "between ₹25 lakh and ₹1 crore"), ("₹1 crore to ₹5 crore", "between ₹1 crore and ₹5 crore"), ("Above ₹5 crore", "above ₹5 crore")])
            + pick("fh", "How should we reply?", [("WhatsApp", ""), ("By phone", "Please call me on this number."), ("In person", "We would like to come to your office.")]))
    body += K.section(f'<div class="fm-mk" data-first><form class="kt-in" onsubmit="return false">{form}</form><div class="fm-out"><p data-t aria-live="polite">{first}</p>{K.say(first, "Send it on WhatsApp")}<p class="kt-fine">Opens WhatsApp with these words. Change them, then send. Nothing you choose here is kept by this site.</p></div></div>',
                      "Not sure how to begin?", "Three choices write the first message for you.", id="first")
    maps = "https://www.google.com/maps/search/?api=1&query=" + "B-5%2F7+Safdarjung+Enclave+New+Delhi+110029"
    body += K.pair(("Come and see us", f'<p class="fm-ad">{B.ORG["street"].replace(", Safdarjung", ",<br>Safdarjung").replace(", Africa", ",<br>Africa")},<br>{B.ORG["city"]} {B.ORG["pin"]}</p><p>{out(maps, "Open in Google Maps")}</p><p>Tell us before you come, so that the right person is in and has read what you sent. Not in Delhi? We do the same work over a call.</p>'),
                   ("Before you send papers", ["Send a statement by email or WhatsApp, and its password separately.", "Never send an OTP, a card number or a bank password. We do not need them, and no one who asks for them is from here.", "Send another person’s statement only if they have agreed.", L("/privacy/", "What we keep, and for how long")]))
    body += K.section(K.qa([
        ("Already with us?", f"Your holdings and statements are behind {out(SH.CLIENT_LOGIN, 'Client login')}. It opens our investment platform, which another company runs, so the address and the look change."),
        ("Living abroad?", (OF.TAKES_NRI and "Tell us which country, and an hour that suits you.") or "Tell us which country, and we will tell you whether we can help."),
        ("Something went wrong?", f"Tell us first. We reply within two working days. {L('/grievances/', 'Whom to write to, and who comes next')}"),
        ("Finding this site hard to use?", "Tell us which page and what happened, by phone, WhatsApp or email, and we will give you the same information another way.")]), "If you are looking for something else")
    body += K.nexts((STATEMENT, "Get your statement", "The one paper worth having ready."), ("/about/", "Who we are, and how to check us", "Our registration, our work, and whom we turn away."), ("/start/", "What happens after you message", "Five steps, and you can stop at any of them."))
    ld = {**B.ORG_LD, "openingHoursSpecification": {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], "opens": "10:00", "closes": "19:00"}}
    put(B, urls, "/contact/", "Contact us: WhatsApp, phone or our office", f"Talk to Aeterna Wealth on WhatsApp or phone, {R['phone']}, by email, or at our office in Safdarjung Enclave, New Delhi. We reply within one working day.", body, pr="0.8", ld=(ld,))


# ---------------------------------------------------------------- the policy pages: a reading column, and one home for each legal line
CALC = lambda why: ("/calculators/", "Calculators", why)
PAID = ("/how-we-are-paid/", "How we are paid", "Who pays us, and where you can see it.")
NEXT = {"/disclosures/": (CALC("Put in your own sum and your own date."), PAID, ("/method/", "How we rate", "The rules behind each letter.")),
        "/editorial-policy/": (CALC("They run on the same figures and rules."), ("/method/", "How we rate", "The rules behind each letter."), ("/about/", "About us", "Who we are, and how to check us.")),
        "/privacy/": ((STATEMENT, "Get your statement", "What to send, and how to send its password."), ("/start/", "When you message us", "What we ask for, and what we never ask."), ("/grievances/", "Grievances", "Whom to write to if something went wrong.")),
        "/terms/": (CALC("They use the figures you enter."), ("/editorial-policy/", "Our sources", "Where each figure comes from."), ("/disclosures/", "Disclosures", "What we are registered as, and what we earn."))}


def policy(B, urls, path, h1, line, parts, desc, title=None, pr="0.3", extra=""):
    body = K.opening(h1, line, "answer", path, meta=f"Last updated {UPDATED}.") + K.reading(parts) + extra + K.nexts(*NEXT[path])
    put(B, urls, path, title or nav.name(path), desc, body, pr=pr)


def officer():
    return (f"{OF.GRIEVANCE_NAME}, Grievance Officer" if OF.GRIEVANCE_NAME else "Grievance Officer")


def visits(cfg):
    """what the privacy page says about counting visits: only the counters this build loads (site/site_config.json)"""
    if not cfg.get("ga4_id"):
        return ("This website sets no cookies for counting visits. " + ("Cloudflare Web Analytics counts them without any." if cfg.get("cloudflare_beacon_token") else "Our host, Cloudflare, keeps totals of pages opened."),)
    return (("We use Cloudflare Web Analytics, which sets no cookies, and Google Analytics, which does. " if cfg.get("cloudflare_beacon_token") else "We use Google Analytics, which sets cookies. ")
            + "They are named <code>_ga</code> and <code>_ga_*</code> and hold a random number. We count the pages visited, the kind of device, the city, and how you reached us. You can block or delete cookies in your browser.",)


def policies(B, urls):
    _t = json.loads((B.S / "method_results.json").read_text(encoding="utf-8"))["windows"]
    R, L, P = reach(B), nav.link, lambda *t: "".join(x if x.startswith("<") else f"<p>{x}</p>" for x in t)
    gr_mail, gr_tel = OF.GRIEVANCE_EMAIL or R["mail"], OF.GRIEVANCE_PHONE or R["call"]
    if OF.GRIEVANCE_EMAIL:
        gr_mail = f'<a href="mailto:{gr_mail}">{gr_mail}</a>'

    # disclosures: the only page that says what we are not
    houses = [("fund-houses", "Fund houses we work with", K.table(("Fund house", "SEBI registration"), OF.FUND_HOUSES, fit=True))] if OF.FUND_HOUSES else []
    policy(B, urls, "/disclosures/", "What we are registered as, what we earn, and what our ratings are.", "Everything we are bound to tell you, in one place.", [
        ("registration", "Registration", P(f"{B.ORG['name']} is an AMFI-registered Mutual Fund Distributor, <span class=fm-nb>ARN-317889</span>, valid from {d(ARN_FROM)} to {d(ARN_TO)}. You can check it on {out(AMFI, 'AMFI’s register')}.",
                                           "We are not registered with SEBI as an investment adviser or a research analyst. What we tell you is limited to the products we distribute. You may also consider products we do not offer.",
                                           OF.line("For portfolio management services we are registered with APMI, {}.", OF.APRN) or "<!-- -->")),
        ("commission", "Commission on mutual funds", P("You invest in Regular plans through us. The fund house pays a commission each year for as long as you stay invested, and that is what we earn. It is included in the fund’s expense ratio, and the value you see each day is already after it. You pay us no separate fee.",
                                                       "The commission is a share of what your investment is worth, so it rises and falls with it. Rates differ between funds and fund houses. Ask us for the rate on any fund before you invest. Your consolidated account statement for each half year shows the commission paid, in rupees.",
                                                       L("/how-we-are-paid/", "How we are paid, with a worked sum"))),
        *houses,
        ("pms", "PMS and AIFs", P("The portfolio manager, or the AIF’s manager, pays the commission. Ask us for the amount on any product before you invest. The least investment is ₹50 lakh for a PMS and ₹1 crore for most AIFs.",
                                  "These are not guaranteed. They can lose value, may be hard to leave for years, and cost more to run than mutual funds do. Read the disclosure document or the private placement memorandum before you invest.")),
        ("bonds", "Bonds", P("An order for a bond goes through a SEBI-registered bond platform or stockbroker, in your own demat account. A bond can lose value when interest rates rise, can be hard to leave early, and depends on the borrower paying. A credit rating is an opinion and no guarantee. Ask us what we earn on a bond before you invest.")),
        ("ratings", "Ratings and data", P(f"Our ratings and figures are worked out from public data: AMFI, NSE Indices, APMI and the fund houses’ own disclosures, by the rules on {L('/method/', 'our method page')}. They describe a past record. They are not a forecast, or a recommendation to purchase, hold or redeem anything.",
                                          f"In our test of the equity rules, {_t['post']['A+'] * 100:.0f} of every 100 A+ ratings given from 2020 to 2025 were ahead of their index a year later, against {_t['post']['all'] * 100:.0f} for any letter. From 2018 to 2020 it was {_t['pre']['A+'] * 100:.0f} against {_t['pre']['all'] * 100:.0f}. Over three years there was no reliable link. {L('/method/', 'Every year of the test')}", "Data can carry errors or arrive late, so check the scheme documents before you invest.")),
        ("risk", "Risk", P("Mutual Fund investments are subject to market risks, read all scheme related documents carefully. Past performance may or may not be sustained in future."))],
        "Registration, commission, PMS, AIFs, bonds, and what our ratings mean: the disclosures of Aeterna Wealth Private Limited, ARN-317889.")

    # sources and corrections
    fix = K.table(("Corrected on", "What was wrong", "If you used it"), [
        ("25 December 2026", "HRA pages and the income tax calculator treated four cities as metros. For tax year 2026-27 there are eight: Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Pune and Ahmedabad.", "Work out your HRA again if you live in one of the last four."),
        ("25 December 2026", "The income tax calculator charged a non-resident’s dividends at slab rates. The rate is 20%, or lower under a tax treaty.", "Run it again if you live abroad and receive Indian dividends."),
        ("25 December 2026", "The calculator was wrong in some rare cases: surcharge on very large incomes made up mostly of gains, and gains set against an unused basic exemption.", "Run it again if either is your case."),
        ("November 2026", "The return of the middle liquid fund, which we measure other funds against, was 1.2% a year too high. Weekend interest had been counted twice.", "Look at the fund’s rating again. Every rating since then uses the right figure.")])
    policy(B, urls, "/editorial-policy/", "Where our numbers come from.", "From the people who publish them first. We take no rating or opinion from another website, and no fund house can pay to be included, rated or shown.", [
        ("publisher", "Who publishes this site", P(f"{B.ORG['name']}, {R['office']}. AMFI-registered Mutual Fund Distributor, <span class=fm-nb>ARN-317889</span>, which you can check on {out(AMFI, 'AMFI’s register')}.")),
        ("sources", "The sources", K.table(("Figure", "From"), [("Fund prices, expense ratios, fund size", "AMFI, the mutual fund industry’s association. The history of prices comes through mfapi.in, which repeats AMFI’s"), ("Index returns, dividends included", "NSE Indices"), ("What a fund holds", "The portfolio each fund house must publish by the 10th of the next month"),
                                                                ("PMS returns and assets", "APMI, the portfolio managers’ association, monthly"), ("Tax rules", "The Income-tax Act, 2025, the Finance Act, and the tax department’s notifications and circulars")])),
        ("checks", "How they are checked", P("Every figure is worked out by the same code from the same sources, so it can be repeated. The same rules apply to every fund house.",
                                              "Before each update goes live, checks run over the data and the pages: prices that stopped, funds that merged, portfolios that do not add up, missing values, broken links. If one fails, the update does not go out.",
                                              "A portfolio that looks wrong is held back, and the fund is shown without it until a correct one arrives.")),
        ("dates", "When they change", P("Fund prices and returns, every weekday morning. Fund ratings, once a month, live by the 20th. PMS figures each month, and PMS ratings each quarter. Every page of figures carries the date of its data.")),
        ("corrections", "What we have corrected", P("Mistakes that changed an answer on this site, newest first.", fix)),
        ("report", "Tell us when something is wrong", P(f"Write to {R['mail']} or message {R['call']} with the page and what looks wrong. We reply within one working day. We correct the source or the rule, so the correction reaches every page that uses it, and we list it here.")),
        ("paid", "How we are paid", P(f"We earn commission from fund houses on Regular plans, included in the expense ratio. You pay us no separate fee. Commission is no part of any rating. {L('/how-we-are-paid/', 'How we are paid')}"))],
        "Where Aeterna Wealth’s fund ratings and tax figures come from, how they are checked, when they change, and the mistakes we have corrected.", "Sources and corrections policy", "0.5")

    # grievances
    body = K.opening("Something went wrong? Tell us first.", "Say what happened, and we will put it right or tell you plainly why we cannot. If we do not settle it, here is who comes next.", "question", "/grievances/",
                     actions=K.say("Hello Aeterna, something has gone wrong and I want to tell you about it.", "Message us") + f'<a href="tel:{R["tel"]}">Call {R["phone"]}</a>',
                     facts=[("We reply", "Within 2 working days"), ("We aim to settle it", "Within 21 days"), ("A complaint about your data", "Settled within one month")])
    body += K.spine([
        dict(when="First", now=True, title="Write or call", body=f"<p>{officer()}, {gr_mail}, {gr_tel}, Monday to Saturday, 10 am to 7 pm. Tell us your name, the investment and what happened. You do not need to send your PAN.</p>"),
        dict(when="If we do not settle it", title="Write to the fund house, or to the PMS or AIF manager", body="<p>They answer for how their product is distributed. Quote <span class=fm-nb>ARN-317889</span>. Their address for complaints is in the scheme’s documents and on their website.</p>"),
        dict(when="After their answer", title="SEBI SCORES", body=f"<p>If their answer does not settle it, lodge a complaint against them on SEBI’s portal, {out('https://scores.sebi.gov.in', 'scores.sebi.gov.in')}.</p>"),
        dict(when="If it is still open", title="Online dispute resolution", body=f"<p>You can go to conciliation, and then arbitration, at {out('https://smartodr.in', 'smartodr.in')}.</p>")],
        "Four steps, in this order.", name="Who comes next", id="next")
    body += K.aside("Who we are", dl([("Name", B.ORG["name"]), ("Registration", "AMFI-registered Mutual Fund Distributor, <span class=fm-nb>ARN-317889</span>"), ("Office", R["office"])]))
    body += K.nexts(("/about/#check", "Check our registration", "Half a minute, on AMFI’s own register."), ("/privacy/", "Privacy", "What we keep about you, and for how long."), ("/contact/", "Contact", "WhatsApp, phone, email or our office."))
    put(B, urls, "/grievances/", "Grievances: if something went wrong", "How to complain to Aeterna Wealth, how soon we reply, and who to go to next: the fund house, SEBI SCORES, and online dispute resolution.", body, pr="0.3")

    # privacy
    policy(B, urls, "/privacy/", "What we keep about you, and for how long.", "Only what you send us, and only for the work you asked for.", [
        ("receive", "What we receive", P("What you send us by WhatsApp, phone or email: your name, contact details, message, and any statement you choose to share.", "This website has no upload form and no sign-up. What you type into a calculator, or choose on the contact page, stays in your browser.", "The same is true of the portfolio tracker. The statements you choose there are opened by the page, in your own browser, and are not uploaded. Your list is kept in that browser, the page counts no visits, and we see your list only if you send it to us.")),
        ("use", "What we use it for", P("To answer you, to write your review and your family’s page, to carry out what you ask us to, and to meet our legal duties, such as KYC when you invest.")),
        ("statements", "Statements", P("We open them only to do the work you asked for. We keep an enquiry for up to 3 years. Client records are kept as long as the law requires. You can ask us to delete your papers.")),
        ("sees", "Who else sees it", P("Fund houses, their registrars, managers and platforms, when you invest and only as needed. Companies that run our email, messaging, hosting and visitor counts. An authority, when the law requires it.", "We never give your data to anyone for money, and this site shows no ads.")),
        ("protect", "How we protect it", P("Only the people on our team working for you may open your papers. Your PAN is masked in what we write, and a family’s page is sent as a locked file.")),
        ("visits", "Counting visits", P(*visits(B.CFG))),
        ("choices", "Your choices", P(f"Ask us to show, correct or delete what we hold, or withdraw your consent, by writing to {R['mail']}. We settle it within one month.")),
        ("questions", "Questions and complaints", P(f"{officer()}, {gr_mail}, {gr_tel}. {B.ORG['name']}, {R['office']}."))],
        "What Aeterna Wealth receives from you, what we use it for, who else sees it, how long we keep it, and how to have it corrected or deleted.")

    # terms
    policy(B, urls, "/terms/", "The rules of using this site.", "By using this website you agree to these terms. There are six, and they are short.", [
        ("information", "This is general information", P("The fund data, ratings, guides and calculators here are general information. They are not investment, tax or legal advice, or a recommendation to purchase, redeem or hold any product. Calculators use the figures you enter, and actual returns will differ.")),
        ("accuracy", "Accuracy", P("The data comes from public sources (AMFI, NSE Indices, APMI, fund houses) and is processed automatically. We work to keep it correct and current, but do not guarantee that it is complete, accurate or timely. Check the scheme documents and the fund house before investing.")),
        ("use", "Using our figures", P("You may quote our figures with a link to aeternawealth.com. Do not present them as your own, or suggest that we endorse your product.")),
        ("links", "Links to other sites", P("Links to other sites, such as fund houses, or the company that runs our investment platform behind Client login, are there for convenience. We are not responsible for their content.")),
        ("liability", "Liability", P("To the extent the law allows, we are not liable for any loss that comes from using this site or relying on its content.")),
        ("law", "Law", P("These terms are governed by the laws of India. The courts in New Delhi have jurisdiction."))],
        "The terms of using aeternawealth.com: general information, accuracy, quoting our figures, links, liability and the law that applies.")


def build(B, urls):
    for n in ("og-firm.png", "og-start.png"):
        shutil.copy(B.S / "sections" / n, B.DIST / n)
    about(B, urls)
    start(B, urls)
    paid(B, urls)
    contact(B, urls)
    policies(B, urls)
