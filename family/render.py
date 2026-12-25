"""The family page as HTML.

- page(family): one self-contained file (typefaces embedded, no outside request at all).
- sample_fragment(): (html, css) of the made-up family for the website, every class starting fp-. It reads the copy built
  by `python run_family.py --sample`, so the website's build needs nothing installed; tests check that copy is current.

Only this module knows HTML. It imports nothing outside the standard library until a family is given to it."""
from __future__ import annotations

import base64
import html
import re
from pathlib import Path

from . import config as C
from .money import ESTIMATED, INCOMPLETE, Figure, inr, joined, long_date, month_year, short, words

HERE = Path(__file__).resolve().parent
FONTS = HERE.parent / "site" / "fonts"
SAMPLE = HERE / "sample" / "fragment.html"
MARK = ('<svg class="fp-mk" viewBox="0 0 233 226" aria-hidden="true"><path d="M0 0H137V43H43V137H0Z" fill="#1C1A17"/>'
        '<path d="M185 0H233V137H145V226H0V185H90V88H185Z" fill="#0B4A3C"/></svg>')
TEL, TEL_HREF = "+91 85959 93600", "+918595993600"


def e(s) -> str:
    return html.escape(str(s), quote=True)


def fig(s) -> str:
    """escape a finding's title and mark its figure"""
    return re.sub(r"\[\[(.+?)\]\]", r'<span class="fp-n">\1</span>', e(s))


def money(f: Figure) -> str:
    return e(words(f))


def _nb(s) -> str:
    return f'<span class="fp-nb">{s}</span>'


def day(d) -> str:
    return f"{d.day} {long_date(d).split()[1][:3]} {d.year}"


def fold(title, body, cls="", small="", amount="") -> str:
    """one line that opens. Works without a script; everything is open on paper"""
    return (f'<details class="fp-d{" " + cls if cls else ""}"><summary><span class="fp-st">{title}</span>{f"<em>{amount}</em>" if amount else ""}'
            f'{f"<small>{small}</small>" if small else ""}</summary><div class="fp-db">{body}</div></details>')


def rows(pairs) -> str:
    return '<ul class="fp-rows">' + "".join(f"<li><span>{a}</span><b>{b}</b></li>" for a, b in pairs) + "</ul>"


def tel(n) -> str:
    return f'<a href="tel:{e(re.sub(r"[^+0-9]", "", n))}">{e(n)}</a>'


# ------------------------------------------------------------------ the first screen
def _net_words(fam) -> tuple:
    """(what the figure is, the figure)"""
    v, word = fam.net
    if v is None:
        return "Together", "not known"
    lead = {"exact": "about", "about": "about", "at least": "at least", "at most": "at most", "so far": "so far"}[word]
    if fam.is_net_worth:
        return f"What the family has, less what it owes: {lead}", short(v)
    return f"Investments we have seen: {lead}", short(v)


def _opening(fam, H, fs) -> str:
    from .findings import headline, next_sitting
    label, big = _net_words(fam)
    owned, owed = fam.owned, fam.owed
    usable, _due, _own = fam.usable()
    lines = []
    if owed.value and owned.value is not None:
        lines.append(f"It has {short(owned.value)} and owes {short(owed.value)}.")
    if usable.value:
        lines.append(f"<b>{short(usable.value)}</b> can be in the bank in a week.")
    first = fs[:C.FIRST_SCREEN]
    if first:
        head = {1: "One thing to do", 2: "Two things to do", 3: "Three things to do first"}[len(first)]
        todo = f'<ol class="fp-fs">{"".join(map(_finding, first))}</ol>'
    elif headline(fam, fs) == "clear":
        head, todo = "Nothing needs doing.", "<p>We went through every holding and found nothing that needs a decision today.</p>"
    else:
        head, todo = "We cannot say yet.", "<p>Nothing stands out in what we hold, but some of it is missing. The last part of this page names the papers we need.</p>"
    near = [x for x in events(fam) if x[1] and x[4] in ("in", "out")]
    nxt = f"<p><b>Next date.</b> {long_date(near[0][1])}: {e(_low1(near[0][2]))}</p>" if near else ""
    sit = f"<p><b>We next sit down</b> in {month_year(next_sitting(fam))}. Call us: {tel(TEL)}</p>"
    title = f"The {e(fam.name)} family" if fam.name else "The family"
    made = '<p class="fp-made">A second made-up family.</p>' if fam.made_up else ""
    return (f'<div class="fp-open"><div class="fp-in"><div class="fp-say"><p class="fp-firm">{MARK}<span>Aeterna Wealth, for this family only</span></p>'
            f'<{H[1]} class="fp-h1">{title}</{H[1]}>{made}<p class="fp-total"><span>{e(label)}</span><strong>{e(big)}</strong></p>'
            f'{"".join(f"<p class=fp-line>{x}</p>" for x in lines)}<p class="fp-small fp-when">Prepared on {long_date(fam.on)}.</p></div>'
            f'<div class="fp-todo"><{H[2]}>{head}</{H[2]}>{todo}<div class="fp-next">{nxt}{sit}</div></div></div></div>')


def _low1(t) -> str:
    return t[:1].lower() + t[1:] if t.startswith(("Premium", "Instalment", "Payment")) else t


# ------------------------------------------------------------------ what needs attention
NUM = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")


def _n(x) -> str:
    return NUM[x] if x < len(NUM) else str(x)


def _finding(f) -> str:
    body = (rows((e(a), e(b)) for a, b in f.rows) if f.rows else "") + f"<p>{e(f.why)}</p><p><b>What we would do.</b> {e(f.do)}</p>" + (f'<p class="fp-as">{e(f.basis)}</p>' if f.basis else "")
    return f'<li class="fp-f" data-f="{f.key}">{fold(fig(f.title), body, small=e(f.by))}</li>'


def _attention(fam, fs, H) -> str:
    """what comes after the three on the first screen"""
    rest = fs[C.FIRST_SCREEN:]
    if not rest:
        return ""
    now, later = rest[:C.SHOW_NEXT], rest[C.SHOW_NEXT:]
    n = len(now)
    more = fold(f"{_n(len(later)).capitalize()} smaller {'thing' if len(later) == 1 else 'things'} that can wait", f'<ol class="fp-fs">{"".join(map(_finding, later))}</ol>', "fp-more") if later else ""
    return (f'<section class="fp-sec fp-two fp-flow"><div class="fp-in"><div><{H[2]}>{_n(n).capitalize()} more {"thing" if n == 1 else "things"} to settle.</{H[2]}>'
            f'<p class="fp-lead2"><span class="fp-scr">Open one to see why. </span>Nothing is done until you say yes.</p></div>'
            f'<div><ol class="fp-fs">{"".join(map(_finding, now))}</ol>{more}</div></div></section>')


# ------------------------------------------------------------------ if one of us is not here
STEPS = (
    ("Call us before you fill in any form.", "Nothing has to be decided about the investments yet, and nothing has to be redeemed."),
    ("Have the death registered, and ask for ten copies of the certificate.", "Almost every claim needs one."),
    ("Do not use their login, card or UPI from that day.", "Use your own account and the joint one."),
    ("Ask us and the bank to stop their instalments into funds.", "Keep paying the loan and the health cover."),
    ("Claim the life cover, then what the employer holds.", "Ask the employer about the provident fund, the insurance that comes with it, gratuity and pension."),
    ("Then claim the accounts, the funds and the shares.", f"Once the papers are complete, a bank has {C.BANK_DAYS} days, and a fund house or a depository {C.FUND_DAYS}."),
    ("Last, their tax return for the year.", "Whoever inherits files it, by the usual date."),
)


def _held_as(i) -> str:
    return {"either or survivor": "either of you can use it", "anyone or survivor": "any of you can use it"}.get(i.held_as, i.held_as)


def _gone_lines(fam, p) -> list:
    """what the family finds, and what it does with it, if this person is not here"""
    from .findings import ready_items
    mine = [i for i in fam.items if p.key in i.owners and i.counts]
    out = []
    stay = [q for q in fam.adults() if q.key != p.key and not q.own_line]
    # what the ones left behind can use the same day: their own ready money, and a joint account either may use
    ready = [i for i in ready_items(fam) if i.value and ((p.key not in i.owners and all(fam.person(k).key in {q.key for q in stay} for k in i.owners))
                                                        or (i.kind == "savings" and p.key in i.owners and len(i.owners) > 1 and "survivor" in i.held_as))]
    if stay and not p.own_line:
        v = sum(i.value for i in ready)
        txt = f"{inr(v)} in {joined([i.name for i in ready])}." if ready else "Nothing that we have seen. Open an account now that either of you can use."
        if ready and fam.monthly_expenses:
            m = int(v / fam.monthly_expenses)
            txt += f" At today’s spending that lasts about {_n(m)} month{'' if m == 1 else 's'}."
        out.append((f"{joined([q.name for q in stay])} can use at once", txt))
    joint = [i for i in mine if len(i.owners) > 1 and i.block != "owed"]
    if joint:
        out.append(("Held jointly", "; ".join(f"{i.name}, with {joined([fam.person(k).name for k in i.owners if k != p.key])}" + (f" ({_held_as(i)})" if i.held_as else " (how it is held: not known)") for i in joint)
                    + ". A death certificate moves a fund or a deposit to the other holder. A home follows the will or the law."))
    alone = [i for i in mine if len(i.owners) == 1 and i.block not in ("owed", "lent") and i.kind not in ("home", "gold", "business")]
    by: dict = {}
    for i in alone:
        if i.nominee and i.nominee_name and not i.nominee_late:
            kin = next((q.name for q in fam.people if q.key == i.nominee_name.split()[0].lower()), i.nominee_name)
            by.setdefault(kin, []).append(i)
    for who, xs in by.items():
        f = fam.add(xs)
        out.append((f"Paid to {who}, the nominee", f"{words(f)[:1].upper() + words(f)[1:]}: {joined(list(dict.fromkeys(i.name for i in xs)))}."))
    loose = [i for i in alone if i.nominee is False or i.nominee_late]
    if loose:
        out.append(("No valid nominee", f"{joined([i.name for i in loose])}. " + ("Set this right now, while it is one form." if p.minor(fam.on) is False else "")))
    ask = [i for i in alone if (i.nominee is None or (i.nominee and not i.nominee_name))]
    if ask:
        out.append(("Nominee not known", f"{joined([i.name for i in ask])}."))
    things = [i for i in mine if len(i.owners) == 1 and i.kind in ("home", "gold", "business")]
    if things:
        out.append(("By will or law", f"{joined([i.name for i in things])}."))
    life = [c for c in fam.cover if c.who == p.key and c.kind in ("life", "accident")]
    out.append(("Life cover", " ".join(f"{c.name}: {inr(c.amount) if c.amount else 'amount not known'}{f', until {long_date(c.until)}' if c.until else ''}{f', paid to {c.nominee}' if c.nominee else ''}. {c.where + '.' if c.where else ''}" for c in life)
                or "None that we have seen."))
    owes = [i for i in mine if i.block == "owed"]
    if owes:
        out.append(("Still to be paid", " ".join(f"{i.name}: {words(i.held)}{f', {inr(i.next_amount)} a month' if i.next_amount else ''}. Tell the lender, and ask if the loan is insured." for i in owes)))
    inc = [(w, a, t) for k, w, a, t in fam.income if k == p.key]
    if inc:
        out.append(("Monthly money", " ".join(f"{w}{f', {inr(a)}' if a else ''}{f': {t[:1].lower() + t[1:]}' if t else ''}." for w, a, t in inc)))
    out.append(("The will", "Not made yet." if p.will is False else "We do not know if there is one." if p.will is None else
                (f"Names {p.will_to}. " if p.will_to else "") + f"{p.will_where or 'We do not know where it is'}."))
    return out


def _gone(fam, H) -> str:
    ps = fam.adults()
    if not ps:
        return ""
    steps = "".join(f"<li><b>{e(a)}</b> {e(b)}</li>" for a, b in STEPS)
    call = [("Aeterna Wealth", "anything on this page", TEL)] + fam.contacts
    health = [c for c in fam.cover if c.kind == "health"]
    seen: dict = {}
    for c in health:
        seen.setdefault((c.name, c.amount, c.until, c.where), []).append(fam.person(c.who).name)
    cover = "".join(f'<p class="fp-small">Health cover: {e(n)}, {inr(a) if a else "amount not known"}, for {e(joined(w))}{f", renews by {long_date(u)}" if u else ""}. {e(p + "." if p else "")}</p>' for (n, a, u, p), w in seen.items())
    people = "".join(fold(f"If {e(p.name)} is not here", '<dl class="fp-dl">' + "".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in _gone_lines(fam, p)) + "</dl>", "fp-one") for p in ps)
    return (f'<section class="fp-sec fp-two fp-flow fp-gone"><div class="fp-in"><div><{H[2]}>If something happens to one of you.</{H[2]}>'
            f'<p class="fp-lead2">Written for whoever is left to do it. Print this sheet and keep it where the family can find it.</p></div><div>'
            + fold("What to do, in this order", f'<ol class="fp-steps">{steps}</ol>') +
            fold("Whom to call", '<ul class="fp-rows fp-call">' + "".join(f"<li><span>{e(w)}<small>{e(x[:1].upper() + x[1:])}</small></span><b>{tel(n) if n else 'number not known'}</b></li>" for w, x, n in call) + "</ul>" + cover)
            + people + '<p class="fp-small">A nominee receives the money and holds it for the heirs. The will, or the law, says whose it is.</p></div></div></section>')


# ------------------------------------------------------------------ the pile: what the money is made of, in proportion
PILE_H, ROW, GAP, LEAST = 420, 38, 6, 3


def _pile(fam) -> str:
    kinds = {k: f for k, f in fam.by_kind().items() if C.KINDS[k][1] == "money"}
    parts = fam.parts()
    total = sum(p.value or 0 for p in parts) or 1
    h = max(PILE_H if len(kinds) > 4 else 60 * len(kinds), ROW * len(kinds))
    room = h - GAP * (len(kinds) - 1) - sum(22 for f in kinds.values() if f.value is None)
    order = {b: n for n, b in enumerate(C.STEPS)}
    slabs = []
    for k, f in kinds.items():
        mine = sorted((p for p in parts if p.item.kind == k and p.value), key=lambda p: (order[p.bucket], -p.value))
        sheets = [(p.bucket, max(LEAST, p.value / total * room)) for p in mine]
        slabs.append([k, f, sheets, sum(x for _, x in sheets) if sheets else 22.0])
    over = sum(s[3] for s in slabs) + GAP * (len(slabs) - 1) - h          # the least heights can push past the edge
    if over > 0 and slabs:
        big = max(slabs, key=lambda s: s[3])
        if big[3] > over:
            r = (big[3] - over) / big[3]
            big[2], big[3] = [(b, x * r) for b, x in big[2]], big[3] - over
        else:
            h += over
    y, at = 0.0, []
    for s in slabs:
        at.append(y)
        y += s[3] + GAP
    # labels sit beside their slab, moved only as far as needed to stay apart
    want = [a + s[3] / 2 - ROW / 2 for a, s in zip(at, slabs)]
    pos, low = [], 0.0
    for w in want:
        pos.append(max(w, low))
        low = pos[-1] + ROW
    top = h - ROW
    for i in range(len(pos) - 1, -1, -1):
        pos[i] = min(pos[i], top)
        top = pos[i] - ROW
    out, lines, labels, n = [], [], [], 0
    for (k, f, sheets, sh), a, lab in zip(slabs, at, pos):
        inner = ""
        for b, x in sheets:
            n += 1
            inner += f'<i class="fp-s fp-{b}" style="height:{x:.1f}px;margin-left:{(n * 7) % 5}px;margin-right:{(n * 3) % 5}px"></i>'
        out.append(f'<div class="fp-slab{"" if sheets else " fp-none"}" style="top:{a:.1f}px;height:{sh:.1f}px">{inner}</div>')
        m, lm = a + sh / 2, lab + ROW / 2
        lines.append(f'<path d="M0 {m:.1f}H7L19 {lm:.1f}H28"/>')
        v = "not known" if f.value is None else {INCOMPLETE: "at least ", ESTIMATED: "about "}.get(f.state, "") + short(f.value)
        labels.append(f'<li style="top:{lab:.1f}px"><b>{e(C.KINDS[k][0])}</b><span>{e(v)}</span></li>')
    return (f'<div class="fp-pile" style="height:{h:.0f}px"><div class="fp-slabs" aria-hidden="true">{"".join(out)}</div>'
            f'<svg class="fp-ties" viewBox="0 0 28 {h:.0f}" width="28" height="{h:.0f}" aria-hidden="true">{"".join(lines)}</svg><ul class="fp-labels">{"".join(labels)}</ul></div>')


def _has(fam, H) -> str:
    """the sum: money, home and jewellery, what is owed, what is left"""
    def line(label, f, sign=""):
        return (label, ("" if f.value is None or f.state == "exact" else {ESTIMATED: "about ", INCOMPLETE: "at least "}[f.state]) + (sign + inr(f.value) if f.value is not None else "not known"))
    money_, things, lent, owed = (fam.block(b) for b in ("money", "things", "lent", "owed"))
    out = [line("Money and investments", fam.add(money_))] if money_ else []
    if things:
        out.append(line("Home, land and jewellery", fam.add(things)))
    elif fam.told.get("home"):
        out.append(("Home and land", "none"))
    if lent:
        out.append(line("Money owed to you", fam.add(lent)))
    if owed:
        out.append(line("Loans", fam.add(owed), "less "))
    elif fam.told.get("loans"):
        out.append(("Loans", "none"))
    v, word = fam.net
    ends = {"exact": "", "about": "about ", "at least": "at least ", "at most": "at most ", "so far": "so far "}[word]
    last = "What is left" if fam.is_net_worth else "Investments we have seen"
    tab = rows((e(a), _nb(e(b))) for a, b in out) + f'<p class="fp-sum"><span>{last}</span><b>{e(ends + inr(v)) if v is not None else "not known"}</b></p>'
    puts, now, n, rest = fam.put_in()
    grew = (f"<p>In {_n(n)} holding{'' if n == 1 else 's'} we know what was put in: {inr(puts)}. They are worth {inr(now)} now, {inr(abs(now - puts))} {'more' if now >= puts else 'less'}. "
            f"{f'For the other {inr(rest)} we do not know.' if rest > 1 else ''}</p>") if n else ""
    out_ = [i for i in fam.items if not i.counts]
    note = f"<p>Not counted: {e(joined([i.name for i in out_]))}, which you do not expect back.</p>" if out_ else ""
    key = "".join(f'<li><i class="fp-s fp-{b}"></i>{t}</li>' for b, t in C.STEPS.items() if any(p.bucket == b and p.value for p in fam.parts()))
    head = "What the family has." if fam.is_net_worth else "What we have seen."
    return (f'<section class="fp-sec fp-two fp-side"><div class="fp-in"><div><{H[2]}>{head}</{H[2]}>{tab}<div class="fp-small fp-grew">{grew}{note}'
            f'<p>Life and health cover are not in any total. These are values before any tax.</p></div></div>'
            f'<div>{_pile(fam)}<ul class="fp-key" aria-label="How soon the money can be reached">{key}</ul></div></div></section>')


# ------------------------------------------------------------------ how soon
def _reach(fam, H) -> str:
    by = fam.by_reach()
    if not by:
        return ""
    usable, due, own = fam.usable()
    head = f"{words(usable)[:1].upper() + words(usable)[1:]} could be in your bank within a week." if usable.value else "We see no money that could be in your bank within a week."
    say = ""
    if due:
        say += f"That is after {inr(due)} already promised in the next 30 days. "
    if own:
        say += "It leaves out what is not yours to use: " + joined([f"{p.name}’s {words(f)}" for p, f in own]) + "."
    names = {"today": "Your own savings.", "week": "A fund with no lock-in, or a listed share, once redeemed.", "weeks": "A PMS, and anything past its date that we have not yet seen in the bank. There is no fixed day.",
             "cond": "A deposit broken early usually earns less. A policy, PPF, EPF or NPS pays only part, or only for some reasons.", "date": "Locked until the date shown, or with no date on our papers."}
    cols = ""
    for b, (f, ps) in by.items():
        got: dict = {}
        for p in ps:
            got.setdefault(C.KINDS[p.item.kind][0] if b in ("today", "week") else p.item.name + (f"|{id(p)}" if p.on else ""), []).append(p)
        lis = []
        for name, xs in sorted(got.items(), key=lambda kv: (kv[1][0].on is None, kv[1][0].on or fam.horizon, -sum(p.value or 0 for p in kv[1]))):
            from .money import add_up
            f1, p = add_up((x.value, x.item.state) for x in xs), xs[0]
            partly = " (part of it)" if len(xs) == 1 and p.value is not None and p.item.value and p.value < p.item.value - 1 else ""
            when = f"<small>{'was due ' if b == 'weeks' else ''}{long_date(p.on)}</small>" if p.on and b not in ("today", "week") else ""
            lis.append((f"{e(name.split('|')[0])}{partly}{when}", money(f1)))
        cols += "<li>" + fold(f'<i class="fp-s fp-{b}"></i>{C.STEPS[b]}', rows(lis) + f"<p class='fp-small'>{names[b]}</p>", amount=money(f)) + "</li>"
    goals = [(e(g.name) + (f"<small>{month_year(g.when)}</small>" if g.when else ""), inr(g.amount) if g.amount else "amount not decided") for g in fam.goals]
    goals = f'<div class="fp-for"><{H[3]}>What you have told us it is for</{H[3]}>{rows(goals)}</div>' if goals else ""
    return (f'<section class="fp-sec fp-two fp-flow"><div class="fp-in"><div><{H[2]}>{_figwrap(head)}</{H[2]}><p class="fp-lead2">{e(say)}</p>{goals}</div>'
            f'<div><ol class="fp-fs fp-steps5">{cols}</ol></div></div></section>')


def _figwrap(s) -> str:
    return re.sub(r"(₹[\d,.]+)", r'<span class="fp-nb">\1</span>', e(s))


# ------------------------------------------------------------------ the year ahead
def events(fam) -> list:
    """[(first day of the month, date or None, sentence, rupees in (+) or out (-) or None, kind)] in date order. A loan's
    monthly instalment is said once beside the list, not twelve times in it"""
    from datetime import date
    out = []
    for i in fam.items:
        if i.kind != "loan" and i.block == "money" and i.matures and fam.on <= i.matures <= fam.horizon:
            out.append((i.matures, f"{i.name} matures ({fam.who(i)})" + ("." if i.maturity_value else ", with the interest still to come."), i.maturity_value or i.value, "in"))
        if i.kind != "loan" and i.next_date and fam.on <= i.next_date <= fam.horizon:
            out.append((i.next_date, f"{'Instalment' if i.kind == 'aif' else 'Premium' if i.kind == 'insurance' else 'Payment'} for {i.name} ({fam.who(i)}).",
                        -i.next_amount if i.next_amount else None, "out"))
    for g in fam.goals:
        if g.when and fam.on <= g.when <= fam.horizon:
            out.append((g.when, f"{g.name}.", -g.amount if g.amount else None, "out"))
    for c in {(c.name, c.kind, c.until) for c in fam.cover if c.until and fam.on <= c.until <= fam.horizon}:
        out.append((c[2], f"{c[0]} ({c[1]} cover) is to be renewed.", None, "note"))
    for p in fam.people:
        d = p.turns_18()
        if d and fam.on <= d <= fam.horizon:
            out.append((d, f"{p.name} turns 18. The folios need {p.name}’s own PAN and KYC, and instalments stop until then.", None, "note"))
    for m in fam.months:
        y, n = m.year, m.year + 1
        for mm, d, t in ((3, 15, f"Advance tax for {y - 1}-{str(y)[2:]}, last part."), (3, 31, f"Tax year {y - 1}-{str(y)[2:]} closes, and its gain room with it."),
                         (6, 15, f"Advance tax for {y}-{str(n)[2:]}, first part."), (7, 31, f"Tax return for {y - 1}-{str(y)[2:]}, without business income."),
                         (8, 31, f"Tax return for {y - 1}-{str(y)[2:]}, business, no audit."),
                         (9, 15, f"Advance tax for {y}-{str(n)[2:]}, second part."), (12, 15, f"Advance tax for {y}-{str(n)[2:]}, third part."),
                         (12, 31, f"Last day for a late return for {y - 1}-{str(y)[2:]}.")):
            if m.month == mm and date(y, mm, d) >= fam.on:
                out.append((date(y, mm, d), t, None, "tax"))
        if m.month in (6, 12) and m > fam.on:
            out.append((m, "We sit down together.", None, "sit"))
    return sorted(((d.replace(day=1), None if k == "sit" else d, t, a, k) for d, t, a, k in out), key=lambda x: (x[0], x[1] is None, x[1] or x[0]))


def _year(fam, H) -> str:
    ev, ms = events(fam), fam.months
    top = {m: sum(a for mm, _, _, a, _ in ev if mm == m and a and a > 0) for m in ms}
    low = {m: -sum(a for mm, _, _, a, _ in ev if mm == m and a and a < 0) for m in ms}
    big = max([*top.values(), *low.values(), 1])
    H1 = 84
    up, dn = max(top.values()) / big * H1, max(low.values()) / big * H1
    draw = ""
    if big > 1:
        cells = ""
        for m in ms:
            a, b = top[m] / big * H1, low[m] / big * H1
            sit = any(mm == m and k == "sit" for mm, _, _, _, k in ev)
            cells += (f'<div><div class="fp-up" style="height:{up + 24:.0f}px">{f"<em>{short(top[m])}</em><i style=height:{a:.0f}px></i>" if a else ""}</div>'
                      f'<b{" class=fp-sit" if sit else ""}>{long_date(m).split()[1][:3]}</b>'
                      f'<div class="fp-dn" style="height:{dn + 24:.0f}px">{f"<i style=height:{b:.0f}px></i><em>{short(low[m])}</em>" if b else ""}</div></div>')
        draw = (f'<div class="fp-draw"><div class="fp-months" style="grid-template-columns:repeat({len(ms)},minmax(0,1fr))" aria-hidden="true">{cells}</div>'
                '<p class="fp-small">Above the months, money that comes back. Below, money to be paid. In the filled months we sit down together.</p></div>')

    def lis(xs):
        out = ""
        for m, d, t, a, k in xs:
            when = day(d) if d else f"{long_date(m).split()[1][:3]} {m.year}"
            out += f'<li{" class=fp-soft" if k == "tax" else ""}><i>{when}</i><span>{e(t)}</span><b>{("Comes back " if a > 0 else "To pay ") + inr(abs(a)) if a else ""}</b></li>'
        return f'<ul class="fp-ahead">{out}</ul>'
    main = [x for x in ev if x[4] != "tax"]
    first, rest = main[:3], main[3:]
    tax = [x for x in ev if x[4] == "tax"]
    emi = [i for i in fam.items if i.kind == "loan" and i.next_amount]
    say = (f"Besides this, {joined([f'{inr(i.next_amount)} a month goes to {i.name}' for i in emi])}, counted in what the family spends." if emi else "")
    inn, out = sum(top.values()), sum(low.values())
    head = ("The year ahead: " + " and ".join(filter(None, [f"{inr(inn)} comes back" if inn else "", f"{inr(out)} is to be paid" if out else ""])) + ".") if inn or out else "The year ahead."
    body = (lis(first) if first else "<p>No dates on our papers.</p>") + (fold(f"{_n(len(rest)).capitalize()} more date{'' if len(rest) == 1 else 's'}", lis(rest)) if rest else "") + \
        fold("Tax dates, for those they apply to", lis(tax) + '<p class="fp-small">No advance tax is due from someone aged 60 or more who has no business income. The department sometimes moves a date.</p>')
    return (f'<section class="fp-sec fp-two fp-flow"><div class="fp-in"><div><{H[2]}>{_figwrap(head)}</{H[2]}><p class="fp-lead2">{e(say)}</p></div><div>{draw}{body}</div></div></section>')


# ------------------------------------------------------------------ since the last page
def _since(fam, H) -> str:
    from .history import changes
    c = changes(fam)
    if not c:
        return (f'<section class="fp-sec fp-two fp-flow"><div class="fp-in"><{H[2]}>What changed.</{H[2]}><div><p>This is the first page we have made for you. The next one will say what changed, '
                'and how much of it was growth and how much was money you added.</p></div></div></section>')
    d = c["now"] - c["then"]
    lines = [(e(w), _nb(("plus " if v > 0 else "less ") + inr(abs(v)))) for _, w, v in c["lines"]]
    tab = rows([(f"On {long_date(c['on'])}", inr(c["then"])), *lines]) + f'<p class="fp-sum"><span>On {long_date(fam.on)}</span><b>{inr(c["now"])}</b></p>'
    fixed = "".join(f"<p class='fp-small'>{long_date(on) + ': ' if on else ''}{e(t)}</p>" for on, t in fam.corrections)
    growth = next((v for k, _, v in c["lines"] if k == "growth"), 0.0)
    say = f"Of this, {inr(abs(growth))} is {'growth' if growth >= 0 else 'a fall'} on what you held. The rest is money added or taken out, loans, estimates and corrections." if growth else ""
    head = f"{'Up' if d >= 0 else 'Down'} {inr(abs(d))} since {month_year(c['on'])}."
    return (f'<section class="fp-sec fp-two fp-flow"><div class="fp-in"><div><{H[2]}>{_figwrap(head)}</{H[2]}><p class="fp-lead2">{e(say)}</p></div>'
            f'<div>{fold("How it adds up", tab + fixed)}</div></div></section>')


# ------------------------------------------------------------------ people and holdings
def _people(fam, H) -> str:
    from rebalance import config as RC
    from rebalance import tax as T
    out = ""
    for keys, f, items in fam.by_owner():
        ps = [fam.person(k) for k in keys]
        name = ps[0].name if len(ps) == 1 else f"{joined([p.name for p in ps])}, jointly"
        rel = ps[0].relation if len(ps) == 1 else ""
        kinds = []
        for k, (label, *_x) in C.KINDS.items():
            vs = [i for i in items if i.kind == k]
            if vs:
                kinds.append((e(label), ("less " if k == "loan" else "") + money(fam.add(vs))))
        facts = []
        if len(ps) == 1:
            p, g = ps[0], fam.gain_room(ps[0])
            if p.died:
                facts.append(f"Died on {long_date(p.died)}. These are still in {p.name}’s name.")
            elif p.minor(fam.on):
                t = p.turns_18()
                facts.append(f"Under 18{f' until {long_date(t)}' if t else ''}. A child’s folio cannot have a nominee, and a child’s gains count with a parent’s.")
            elif g is not None:
                facts.append(f"Tax-free gain still open this tax year: not known, at most {inr(g['limit'])}." if g["used"] is None else
                             f"Tax-free gain still open until 31 March {T.fy_start(fam.on).year + 1}: {inr(g['left'])} of {inr(g['limit'])}" + ("." if g["known"] else ", if none was taken elsewhere."))
        no = [i.name for i in items if i.nominee is False and fam.nominee_due(i)]
        if no:
            facts.append(f"No nominee: {joined(no)}.")
        out += "<li>" + fold(e(name), rows(kinds) + "".join(f"<p>{e(x)}</p>" for x in facts), small=e(rel[:1].upper() + rel[1:]), amount=money(f)) + "</li>"
    return (f'<section class="fp-sec fp-two fp-flow fp-three"><div class="fp-in"><div><{H[2]}>Person by person.</{H[2]}><p class="fp-small">What is held jointly is counted once, on its own line. Loans are listed inside, not taken off. '
            f'Gain rule checked on {long_date(RC.TAX_CHECKED)}.</p></div><ol class="fp-fs">{out}</ol></div></section>')


def _facts(fam, i, mk) -> str:
    """the middle column of a holding's row: rating and mark for a fund, terms for the rest"""
    out = []
    if i.kind == "fund":
        plain = "Direct plan" if i.direct else ""
        if i.fund is not None:
            from .findings import rank_line
            m, tier = mk[i.same_fund_key], str(i.fund.get("tier") or "")
            rated = f"<b>{e(tier)}</b>, {e(rank_line(i.fund))}." if tier in ("A+", "A", "B", "C") and not i.index else "" if i.index else "Not rated yet."
            kind = " ".join(filter(None, [plain + "." if plain else "", "Index fund." if i.index else ""]))
            out.append(" ".join(filter(None, [kind, rated])))
            out.append(f'<span class="fp-do fp-{m.word.lower()}">{m.word}.</span>{f'<span class="fp-kl"> {e(m.line)}</span>' if tier in ("A+", "A", "B") and m.word == "Keep" else " " + e(m.line)}')
        else:
            out.append((plain + ". " if plain else "") + "Not in our fund data, so not rated.")
    elif i.kind == "loan":
        out.append(f"{i.rate:g}% a year. " if i.rate else "")
        if i.next_amount:
            out.append(f"{inr(i.next_amount)} a month{f', until {long_date(i.matures)}' if i.matures else ''}.")
    else:
        terms = ", ".join(filter(None, [f"{i.rate:g}% a year" if i.rate else "", f"{'until' if i.matures >= fam.on else 'reached its date on'} {long_date(i.matures)}" if i.matures else ""]))
        if terms:
            out.append(terms[:1].upper() + terms[1:] + ".")
        if i.next_date:
            out.append(f"Next: {inr(i.next_amount) + ' ' if i.next_amount else ''}on {long_date(i.next_date)}.")
    if i.ret.rate is not None:
        if i.ret.yearly:
            r = i.ret.rate * 100
            out.append((f"{inr(i.invested)} put in. " if i.invested else "") + f"{'Grew' if r >= 0 else 'Fell'} {abs(r):.1f}% a year.")
        elif i.invested and i.value is not None:
            g = i.value - i.invested
            out.append(f"{inr(i.invested)} put in, under a year ago. {'Up' if g >= 0 else 'Down'} {inr(abs(g))}.")
    elif i.invested:
        out.append(f"{inr(i.invested)} put in." + (" Return not known." if i.kind == "fund" else ""))
    if i.held_as:
        out.append(f"Held {e(i.held_as)}." if i.held_as.startswith("both") else f"Held as {e(i.held_as)}.")
    return "<br> ".join(x for x in out if x)


def _nominee_cell(fam, i) -> str:
    p = fam.person(i.owners[0])
    if p.minor(fam.on) is True or p.huf:
        return "None needed" if p.huf else "Under 18: none allowed"
    if i.kind in ("loan", "lent") or (i.nominee is None and i.kind in C.NO_NOMINEE):
        return "By the will" if i.kind in ("home", "gold", "business") else ""
    if i.nominee is False:
        cell = '<span class="fp-miss">Missing</span>'
    elif i.nominee is None:
        cell = "Not&nbsp;known"
    else:
        cell = e(i.nominee_name) or "Yes, name not known"
        if i.nominee_late:
            cell = f'<span class="fp-miss">{cell}</span>'
    if p.will and p.will_to and i.nominee_name and p.will_to.lower() not in i.nominee_name.lower() and not i.nominee_late:
        cell += f"<small>Will: {e(p.will_to)}</small>"
    return cell


def _holdings(fam, mk, H) -> str:
    out = ""
    for k, f in fam.by_kind().items():
        body = ""
        xs = sorted((i for i in fam.items if i.kind == k), key=lambda i: -(i.value or 0))
        for i in xs:
            src = "your estimate" if i.state == ESTIMATED else C.KINDS[k][4]
            when = f"{day(i.as_of)}, {src}" if i.as_of and i.value is not None else "no value on our papers"
            seen = f" <small>We saw it {day(i.paper_seen)}</small>" if i.paper_seen else ""
            nom = _nominee_cell(fam, i)
            body += (f'<tr><th scope="row">{e(i.name)}<small>{e(fam.who(i))}</small></th><td class="fp-v">{money(i.held)}<small>{when}</small></td>'
                     f'<td>{_facts(fam, i, mk)}</td><td data-l="Nominee">{nom}</td><td data-l="Paper">{e(i.where or "Not known")}{seen}</td></tr>')
        out += "<li>" + fold(e(C.KINDS[k][0]) + (f"<i>{len(xs)}</i>" if len(xs) > 1 else ""),
                             '<table class="fp-t"><thead><tr><th scope="col">Holding</th><th scope="col" class="fp-v">Value</th><th scope="col">What we know</th>'
                             f'<th scope="col">Nominee</th><th scope="col">Where the paper is</th></tr></thead><tbody>{body}</tbody></table>', cls="fp-one" if len(xs) == 1 else "", amount=("less " if k == "loan" else "") + money(f)) + "</li>"
    from .findings import _iso
    note = f"Fund ratings are ours, as on {long_date(_iso(fam.book.ratings_as_of()))}. They compare each fund with its own kind and describe the past. " if any(i.kind == "fund" for i in fam.items) else ""
    return (f'<section class="fp-sec fp-hold"><div class="fp-in"><{H[2]}>Every holding, its nominee, and where the paper is.</{H[2]}><ol class="fp-fs">{out}</ol><p class="fp-small">{note}</p></div></section>')


def _record(fam, H) -> str:
    from .findings import unseen
    out = ""
    xs = unseen(fam)
    if xs:
        out += fold(f"{_n(len(xs)).capitalize()} thing{'' if len(xs) == 1 else 's'} we could not see", f'<ul class="fp-un">{"".join(f"<li>{e(x)}</li>" for x in xs)}</ul>')
    if fam.decisions:
        lis = "".join(f"<li>{long_date(on) + ': ' if on else ''}<b>{e(w)}</b> {e(y)} {e(a)}</li>" for on, w, y, a in fam.decisions)
        out += fold("What we decided together, and why", f'<ul class="fp-un">{lis}</ul>')
    if not out:
        return ""
    return (f'<section class="fp-sec fp-two fp-flow"><div class="fp-in"><div><{H[2]}>What we could not see, and what we decided.</{H[2]}><p class="fp-small">A figure we do not have is left out and named here. It is never counted as nought.</p></div>'
            f'<div>{out}</div></div></section>')


FOOT = ('<footer class="fp-foot"><div class="fp-in"><p><b>This page is yours, whether or not you stay with us.</b> {saved}Questions: ' + f'<a href="tel:{TEL_HREF}">{TEL}</a>' + ', contact@aeternawealth.com</p>'
        '<p>Aeterna Wealth Private Limited, AMFI-registered Mutual Fund Distributor, <span class="fp-nb">ARN-317889</span>. '
        'Fund houses pay us a commission on Regular plans, included in each fund’s expense ratio. You pay us no separate fee. For bonds, PMS and AIFs the provider pays, and we tell you the amount before you invest.</p>'
        '<p>Mutual fund investments are subject to market risks. Read all scheme related documents carefully. Past returns do not promise future ones. Values come from the statements and papers the family gave us.</p></div></footer>')


def fragment(fam, level: int = 1, opened: bool = False, saved: str = "") -> str:
    """the page's content. `level` is the heading level of its title (1 on its own page, 2 inside a page of the website);
    `opened` opens every fold, for paper"""
    from . import findings as F
    H = {n: f"h{level + n - 1}" for n in (1, 2, 3)}
    mk, fs = F.marks(fam), F.find(fam)
    since = _since(fam, H)
    sheet = _gone(fam, H)                       # on paper it is the last sheet, to take out and keep
    parts = [_opening(fam, H, fs), _attention(fam, fs, H), since if opened else sheet, _has(fam, H), _reach(fam, H), _year(fam, H), "" if opened else since, _people(fam, H), _holdings(fam, mk, H), _record(fam, H)]
    foot = FOOT.replace("{saved}", saved) if level == 1 else ""
    out = f'<div class="fp">{"".join(parts)}{sheet if opened else ""}{foot}</div>'
    return out.replace("<details class", "<details open class") if opened else out


# ------------------------------------------------------------------ whole files
def css() -> str:
    return (HERE / "family.css").read_text(encoding="utf-8")


def font_css() -> str:
    """the site's two typefaces, embedded, so the file never asks the internet for anything"""
    lat = "U+0000-00FF,U+2000-206F,U+2122,U+2190-2193,U+2212,U+2215"
    out = ""
    for fam, name, rng, wght, extra in (("Archivo", "archivo", lat, "400 700", "font-stretch:80% 100%;"), ("Archivo", "archivo-rupee", "U+20B9", "400 700", "font-stretch:80% 100%;"),
                                        ("Newsreader", "newsreader", lat, "400 500", ""), ("Newsreader", "newsreader-rupee", "U+20B9", "400 500", "")):
        p = FONTS / f"{name}.v1.woff2"
        if p.exists():
            out += (f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{wght};{extra}src:url(data:font/woff2;base64,{base64.b64encode(p.read_bytes()).decode()}) "
                    f"format('woff2');unicode-range:{rng}}}")
    return out


CSP = ("<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src data:; img-src data:; "
       "base-uri 'none'; form-action 'none'\">")
HEAD = ('<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' + CSP +
        '<meta name="referrer" content="no-referrer"><meta name="robots" content="noindex,nofollow,noarchive"><meta name="color-scheme" content="only light">')
# the folds are opened for paper, then closed again
PRINT_JS = ("<script>addEventListener('beforeprint',function(){document.querySelectorAll('details').forEach(function(d){d.dataset.was=d.open?1:'';d.open=true})});"
            "addEventListener('afterprint',function(){document.querySelectorAll('details').forEach(function(d){d.open=!!d.dataset.was})})</script>")


# only in the locked form: go back to the passphrase, by hand or after ten minutes out of sight
AGAIN = ("<button class=\"fp-again\" onclick=\"location.reload()\">Lock again</button><script>(function(){var t;addEventListener('visibilitychange',function(){"
         "clearTimeout(t);if(document.hidden)t=setTimeout(function(){location.reload()},600000)})})()</script>")
SAVED = "If you print it or save it after opening, that copy is not locked. "


def page(fam, locked: bool = False, paper: bool = False) -> str:
    """the whole file. `locked`: the copy that goes inside the lock. `paper`: every fold open, for the PDF"""
    title = "The family’s page"
    foot = f"@media print{{@page{{@bottom-left{{content:\"{_css_text((fam.name + ' family, ' if fam.name else '') + long_date(fam.on))}\"}}}}}}"
    return (f'<!doctype html><html lang="en-IN"><head>{HEAD}<title>{title}</title><style>{font_css()}'
            f'html{{-webkit-text-size-adjust:100%}}body{{margin:0;background:#EEF2EE}}@media print{{body{{background:#fff}}}}{css()}{foot}</style></head><body>'
            f'{fragment(fam, opened=paper, saved=SAVED if locked else "")}{AGAIN if locked else ""}{PRINT_JS}</body></html>')


def _css_text(s) -> str:
    return re.sub(r"[^\w ,.’-]", "", s)


def sample_fragment() -> tuple[str, str]:
    """(html, css) of the made-up family, for a page of the website. Its title is an h2; there is no outer page, no script
    and no footer."""
    return SAMPLE.read_text(encoding="utf-8"), css()
