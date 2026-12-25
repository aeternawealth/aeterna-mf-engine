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
from .money import ESTIMATED, INCOMPLETE, Figure, inr, joined, long_date, month_year, words

HERE = Path(__file__).resolve().parent
FONTS = HERE.parent / "site" / "fonts"
SAMPLE = HERE / "sample" / "fragment.html"
MARK = ('<svg class="fp-mk" viewBox="0 0 233 226" aria-hidden="true"><path d="M0 0H137V43H43V137H0Z" fill="#1C1A17"/>'
        '<path d="M185 0H233V137H145V226H0V185H90V88H185Z" fill="#0B4A3C"/></svg>')
REACH = {"now": "Within days", "year": "Within the year", "later": "On a later date", "unknown": "We do not know when"}


def e(s) -> str:
    return html.escape(str(s), quote=True)


def fig(s) -> str:
    """escape a finding's title and mark its figure"""
    return re.sub(r"\[\[(.+?)\]\]", r'<span class="fp-n">\1</span>', e(s))


def money(f: Figure) -> str:
    return e(words(f))


def _nb(s) -> str:
    return f'<span class="fp-nb">{s}</span>'


# ------------------------------------------------------------------ the pile: what the total is made of, in proportion
PILE_H, ROW, GAP, LEAST = 540, 47, 7, 3


def _pile(fam, idle) -> str:
    kinds = fam.by_kind()
    parts = fam.parts()
    total = sum(p.value or 0 for p in parts) or 1
    h = max(PILE_H, ROW * len(kinds))
    room = h - GAP * (len(kinds) - 1) - sum(22 for f in kinds.values() if f.value is None)
    order = {"now": 0, "year": 1, "later": 2, "unknown": 3}
    slabs = []
    for k, f in kinds.items():
        mine = sorted((p for p in parts if p.item.kind == k and p.value), key=lambda p: (order[p.bucket], -p.value))
        sheets = [(p.bucket, max(LEAST, p.value / total * room)) for p in mine]
        slabs.append([k, f, sheets, sum(x for _, x in sheets) if sheets else 22.0])
    over = sum(s[3] for s in slabs) + GAP * (len(slabs) - 1) - h          # the least heights can push past the edge
    if over > 0:
        big = max(slabs, key=lambda s: s[3])
        r = (big[3] - over) / big[3]
        big[2], big[3] = [(b, x * r) for b, x in big[2]], big[3] - over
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
        note = ""
        if k == "savings" and idle and f.value:
            inner += f'<i class="fp-s fp-idle" style="height:{min(1, idle / f.value) * sh:.1f}px"></i>'
            note = f'<small>{inr(idle)} has no job yet</small>'
        out.append(f'<div class="fp-slab{"" if sheets else " fp-none"}" style="top:{a:.1f}px;height:{sh:.1f}px">{inner}</div>')
        m, lm = a + sh / 2, lab + ROW / 2
        lines.append(f'<path d="M0 {m:.1f}H9L25 {lm:.1f}H36"/>')
        labels.append(f'<li style="top:{lab:.1f}px"><b>{e(C.KINDS[k][0])}</b><span>{money(f)}</span>{note}</li>')
    return (f'<div class="fp-pile" style="height:{h}px"><div class="fp-slabs" aria-hidden="true">{"".join(out)}</div>'
            f'<svg class="fp-ties" viewBox="0 0 36 {h}" width="36" height="{h}" aria-hidden="true">{"".join(lines)}</svg><ul class="fp-labels">{"".join(labels)}</ul></div>')


def _opening(fam, H, idle) -> str:
    t, ds = fam.total, fam.dates()
    n = len(fam.items)
    lead = f"{joined([p.name for p in fam.people])}: {n} holding{'' if n == 1 else 's'}, on one page."
    small = {INCOMPLETE: f"{'One holding has' if t.missing == 1 else f'{t.missing} holdings have'} no value on our papers, so this is the least it can be. ",
             ESTIMATED: "At least one figure in it is an estimate. "}.get(t.state, "")
    if ds:
        small += (f"Every value is as on {long_date(ds[0])}." if ds[0] == ds[1] else
                  f"It adds up figures dated between {long_date(ds[0])} and {long_date(ds[1])}. Each one carries its own date below.")
    label = {INCOMPLETE: "Together, at least", ESTIMATED: "Together, about"}.get(t.state, "Together")
    total = inr(t.value) if t.value is not None else "not known"
    made = '<p class="fp-made">A made-up family. Funds, companies and banks are numbered, not named.</p>' if fam.made_up else ""
    title = "The family’s investments" if fam.made_up or not fam.name else f"The {e(fam.name)} family’s investments"
    key = "".join(f'<li><i class="fp-s fp-{b}"></i>{t}</li>' for b, t in (("now", "within days"), ("year", "within the year"), ("later", "later")))
    return (f'<div class="fp-open"><div class="fp-in"><div class="fp-say"><p class="fp-firm">{MARK}<span>Aeterna Wealth, for this family only</span></p>'
            f'<{H[1]} class="fp-h1">{title}</{H[1]}><p class="fp-lead">{e(lead)}</p>'
            f'<p class="fp-total"><span>{label}</span><strong>{total}</strong></p><p class="fp-small">{e(small)}</p>'
            f'<p class="fp-small">Prepared on {long_date(fam.on)}.</p>{made}</div>'
            f'<div class="fp-draw">{_pile(fam, idle)}<ul class="fp-key" aria-label="How soon the money can be reached">{key}</ul></div></div></div>')


# ------------------------------------------------------------------ how soon
def _reach(fam, H) -> str:
    by = fam.by_reach()
    known = {b: f.value or 0 for b, (f, _) in by.items()}
    tot = sum(known.values()) or 1
    now = by.get("now", (Figure(0.0), []))[0]
    head = f"{words(now)[:1].upper() + words(now)[1:]} could be in the bank within days." if now.value else "None of it can be reached within days."
    cols = ""
    for b, (f, ps) in by.items():
        rows: dict = {}
        for p in ps:
            if b == "now":
                rows.setdefault(C.KINDS[p.item.kind][0], []).append(p)
            else:
                rows[f"{p.item.name}, {len(rows)}"] = [p]
        lines = []
        key = (lambda kv: -sum(p.value or 0 for p in kv[1])) if b == "now" else (lambda kv: kv[1][0].on or fam.horizon)
        for name, xs in sorted(rows.items(), key=key):
            if b == "now":
                v = Figure(sum(p.value or 0 for p in xs), ESTIMATED if any(p.item.state == ESTIMATED for p in xs) else "exact")
                lines.append(f"<li><span>{e(name)}</span><b>{money(v)}</b></li>")
            else:
                p = xs[0]
                partly = " (part of it)" if p.value is not None and p.item.value and p.value < p.item.value - 1 else ""
                when = f"<small>{'from ' if p.item.kind in ('ppf', 'epf', 'nps') else ''}{long_date(p.on)}</small>" if p.on else ""
                lines.append(f"<li><span>{e(p.item.name)}{partly}{when}</span><b>{money(Figure(p.value, p.item.state if p.value is not None else 'unknown'))}</b></li>")
        cols += (f'<div class="fp-col"><{H[3]}><i class="fp-c-{b}"></i>{REACH[b]}</{H[3]}><strong>{money(f)}</strong>'
                 f'<ul>{"".join(lines)}</ul></div>')
    bar = "".join(f'<i class="fp-c-{b}" style="flex:{v / tot * 100:.2f} 1 0"></i>' for b, v in known.items() if v)
    notes = []
    if any(i.kind == "pms" for i in fam.items):
        notes.append("A PMS can take a few weeks to pay out.")
    notes.append("Taking money out early can mean tax, an exit load or a lower rate. This shows what is possible. It does not suggest you should.")
    goals = "".join(f"<li><span>{e(g.name)}{f'<small>{month_year(g.when)}</small>' if g.when else ''}</span><b>{inr(g.amount) if g.amount else 'amount not decided'}</b></li>" for g in fam.goals)
    goals = f'<div class="fp-for"><{H[3]}>What you have told us it is for</{H[3]}><ul>{goals}</ul></div>' if goals else ""
    return (f'<section class="fp-sec"><div class="fp-in"><div class="fp-keep"><{H[2]}>{_figwrap(head)}</{H[2]}><div class="fp-bar" aria-hidden="true">{bar}</div><div class="fp-cols">{cols}</div></div><p class="fp-small">{" ".join(notes)}</p>{goals}</div></section>')


def _figwrap(s) -> str:
    return re.sub(r"(₹[\d,]+)", r'<span class="fp-nb">\1</span>', e(s))


# ------------------------------------------------------------------ what needs attention
NUM = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")


def _finding(f, H) -> str:
    rows = "".join(f"<li><span>{e(a)}</span><b>{e(b)}</b></li>" for a, b in f.rows)
    return (f'<li class="fp-f" data-f="{f.key}"><{H[3]}>{fig(f.title)}</{H[3]}><div class="fp-fb">{f"<ul class=fp-rows>{rows}</ul>" if rows else ""}'
            f'<p>{e(f.why)}</p><p><b>What we would do.</b> {e(f.do)}</p>{f"<p class=fp-as>{e(f.basis)}</p>" if f.basis else ""}</div></li>')


def _attention(fam, fs, H) -> str:
    if not fs:
        return (f'<section class="fp-sec"><div class="fp-in"><{H[2]}>Nothing needs doing.</{H[2]}><p class="fp-lead2">We went through every holding and found nothing that needs a decision '
                f'today. What we could not see is listed further down.</p></div></section>')
    first, rest = fs[:C.SHOW_FIRST], fs[C.SHOW_FIRST:]
    n = len(first)
    head = f"{NUM[n].capitalize()} {'thing needs' if n == 1 else 'things need'} attention."
    more = (f'<details class="fp-more"><summary>{NUM[len(rest)].capitalize() if len(rest) < 13 else len(rest)} smaller {"thing" if len(rest) == 1 else "things"} that can wait</summary>'
            f'<ol class="fp-fs">{"".join(_finding(f, H) for f in rest)}</ol></details>') if rest else ""
    return (f'<section class="fp-sec" id="fp-attention"><div class="fp-in"><{H[2]}>{head}</{H[2]}><p class="fp-lead2">The most pressing comes first. Nothing is done until you say yes.</p>'
            f'<ol class="fp-fs">{"".join(_finding(f, H) for f in first)}</ol>{more}</div></section>')


# ------------------------------------------------------------------ the year ahead
def events(fam) -> list:
    """[(first day of the month, date or None, sentence, rupees in (+) or out (-) or None, kind)] in date order"""
    from datetime import date
    out = []
    for i in fam.items:
        if i.matures and fam.on <= i.matures <= fam.horizon:
            out.append((i.matures, f"{i.name} matures ({fam.who(i)}). A month before, we ask you what it is for next.", i.value, "in"))
        if i.next_date and fam.on <= i.next_date <= fam.horizon:
            out.append((i.next_date, f"{'Instalment' if i.kind == 'aif' else 'Premium' if i.kind == 'insurance' else 'Payment'} for {i.name} ({fam.who(i)}).",
                        -i.next_amount if i.next_amount else None, "out"))
    for g in fam.goals:
        if g.when and fam.on <= g.when <= fam.horizon:
            out.append((g.when, f"{g.name}.", -g.amount if g.amount else None, "out"))
    for m in fam.months:
        for mm, d, t in ((3, 15, "Last instalment of advance tax, if any is due."), (3, 31, "The tax year closes. Gain room not used by today is gone."),
                         (6, 15, "First instalment of advance tax, if any is due."), (7, 31, "Income-tax returns are due, for those with no business income."),
                         (9, 15, "Second instalment of advance tax, if any is due."), (12, 15, "Third instalment of advance tax, if any is due.")):
            if m.month == mm and date(m.year, mm, d) >= fam.on:
                out.append((date(m.year, mm, d), t, None, "tax"))
        if m.month in (6, 12) and date(m.year, m.month, 28) >= fam.on:
            out.append((m, "We sit down together and go through the whole page.", None, "sit"))
    return sorted(((d.replace(day=1), None if k == "sit" else d, t, a, k) for d, t, a, k in out), key=lambda x: (x[0], x[1] is None, x[1] or x[0]))


def _short(v) -> str:
    v = abs(v)
    x, u = (v / 1e7, "crore") if v >= 1e7 else (v / 1e5, "lakh") if v >= 1e5 else (v / 1e3, "thousand")
    return f"₹{x:.1f}".rstrip("0").rstrip(".") + f" {u}"


def _year(fam, H) -> str:
    ev = events(fam)
    ms = fam.months
    top = {m: sum(a for mm, _, _, a, _ in ev if mm == m and a and a > 0) for m in ms}
    low = {m: -sum(a for mm, _, _, a, _ in ev if mm == m and a and a < 0) for m in ms}
    big = max([*top.values(), *low.values(), 1])
    up, dn = max(top.values()) / big * 110, max(low.values()) / big * 110
    draw = ""
    if big > 1:
        cells = ""
        for m in ms:
            a, b = top[m] / big * 110, low[m] / big * 110
            sit = any(mm == m and k == "sit" for mm, _, _, _, k in ev)
            cells += (f'<div><div class="fp-up" style="height:{up + 24:.0f}px">{f"<em>{_short(top[m])}</em><i style=height:{a:.0f}px></i>" if a else ""}</div>'
                      f'<b{" class=fp-sit" if sit else ""}>{long_date(m).split()[1][:3]}</b>'
                      f'<div class="fp-dn" style="height:{dn + 24:.0f}px">{f"<i style=height:{b:.0f}px></i><em>{_short(low[m])}</em>" if b else ""}</div></div>')
        draw = (f'<div class="fp-months" style="grid-template-columns:repeat({len(ms)},minmax(0,1fr))" aria-hidden="true">{cells}</div>'
                '<p class="fp-small fp-mkey">Above the months, money that comes back. Below, money to be paid. In the filled months we sit down together.</p>')
    rows, quiet = "", []
    for m in ms:
        mine = [x for x in ev if x[0] == m]
        if not mine:
            quiet.append(m)
            continue
        lis = "".join(f'<li{" class=fp-soft" if k == "tax" else ""}><i>{f"{d.day} {long_date(d).split()[1][:3]}" if d else ""}</i><span>{e(t)}</span>'
                      f'<b>{("Comes back " if a > 0 else "To pay ") + inr(abs(a)) if a else ""}</b></li>' for _, d, t, a, k in mine)
        rows += f'<li><{H[3]}>{month_year(m)}</{H[3]}><ul>{lis}</ul></li>'
    q = f'<p class="fp-quiet">{joined([month_year(m) if m.year != fam.on.year else month_year(m).split()[0] for m in quiet])}: no dates on our papers.</p>' if quiet else ""
    inn, out = sum(top.values()), sum(low.values())
    head = ("The year ahead: " + " and ".join(filter(None, [f"{inr(inn)} comes back" if inn else "", f"{inr(out)} is to be paid" if out else ""])) + ".") if inn or out else "The year ahead."
    return (f'<section class="fp-sec"><div class="fp-in"><{H[2]}>{_figwrap(head)}</{H[2]}>{draw}<ol class="fp-ahead">{rows}</ol>{q}</div></section>')


# ------------------------------------------------------------------ people and holdings
def _n(x) -> str:
    return NUM[x] if x < len(NUM) else str(x)


def _people(fam, H) -> str:
    rows = ""
    for keys, f, items in fam.by_owner():
        ps = [fam.person(k) for k in keys]
        name = ps[0].name if len(ps) == 1 else f"{joined([p.name for p in ps])}, jointly"
        rel = ps[0].relation if len(ps) == 1 else ""
        rel = rel[:1].upper() + rel[1:]
        kinds = []
        for k, (label, *_x) in C.KINDS.items():
            vs = [i for i in items if i.kind == k]
            if vs:
                known = [i.value for i in vs if i.value is not None]
                kinds.append((sum(known), f"{label} {_nb(inr(sum(known)) if known else 'not known')}"))
        what = "; ".join(t for _, t in sorted(kinds, key=lambda x: -x[0]))
        no, unk = sum(i.nominee is False for i in items), sum(i.nominee is None for i in items)
        nom = "Named on all" if not no and not unk else "; ".join(filter(None, [f"Missing on {_n(no)}" if no else "", f"not known on {_n(unk)}" if unk else ""]))
        nom = nom[:1].upper() + nom[1:]
        room = ""
        if len(ps) == 1:
            p, g = ps[0], fam.gain_room(ps[0])
            if p.minor(fam.on):
                room = "Under 18: counts with a parent’s"
            elif g is None:
                room = "Not known"
            elif g["used"] is None:
                room = f"Not known, up to {inr(g['limit'])}"
            else:
                room = f"{inr(g['left'])}" + ("" if g["known"] else ", if no gain was taken elsewhere")
        rows += (f'<tr><th scope="row">{e(name)}{f"<small>{e(rel)}</small>" if rel else ""}</th><td class="fp-v">{money(f)}</td><td data-l="In">{what}</td>'
                 f'<td data-l="Nominee">{nom}</td><td data-l="Gain room">{e(room)}</td></tr>')
    from rebalance import config as RC
    from rebalance import tax as T
    end = T.fy_start(fam.on).year + 1
    return (f'<section class="fp-sec"><div class="fp-in"><{H[2]}>Person by person.</{H[2]}><div class="fp-paper"><table class="fp-t fp-people"><thead><tr><th scope="col">Who</th><th scope="col" class="fp-v">Holds</th>'
            f'<th scope="col">In</th><th scope="col">Nominee</th><th scope="col">Gain room left</th></tr></thead><tbody>{rows}</tbody>'
            f'<tfoot><tr><th scope="row">The family</th><td class="fp-v">{money(fam.total)}</td><td colspan="3"></td></tr></tfoot></table></div>'
            f'<p class="fp-small">Gain room: long-term gain on shares and equity funds that is still free of tax until 31 March {end}, out of {inr(RC.TAX["equity"]["ltcg_exempt"])} a person. '
            f'Rule checked on {long_date(RC.TAX_CHECKED)}. Money held jointly is counted once, in its own row.</p></div></section>')


def _facts(fam, i, mk) -> str:
    """the middle column of a holding's row: rating and mark for a fund, terms for the rest"""
    out = []
    if i.kind == "fund":
        if i.fund is not None:
            from .findings import rank_line
            m, tier = mk[int(i.fund["code"])], str(i.fund.get("tier") or "")
            rated = f"<b>{e(tier)}</b>, {e(rank_line(i.fund))}" if tier in ("A+", "A", "B", "C") else "Not rated yet"
            out.append(f'{rated}<br><span class="fp-do fp-{m.word.lower()}">{m.word}.</span> {e(m.line)}')
        else:
            out.append("Not in our fund data, so not rated.")
        if i.ret.rate is not None:
            r = i.ret.rate * 100
            out.append((f"Cost {inr(i.invested)}. " if i.invested else "") + f"{'Grew' if r >= 0 else 'Fell'} {abs(r):.1f}% {'a year' if i.ret.yearly else 'in all, over less than a year'}.")
        elif i.invested:
            out.append(f"Cost {inr(i.invested)}. Return not known.")
    else:
        terms = joined(filter(None, [f"{i.rate:g}% a year" if i.rate else "", f"{'until' if i.matures >= fam.on else 'matured on'} {long_date(i.matures)}" if i.matures else ""]), ",").replace(" , ", ", ")
        if terms:
            out.append(terms[:1].upper() + terms[1:] + ".")
        if i.invested:
            out.append(f"{inr(i.invested)} put in.")
        if i.next_date:
            out.append(f"Next: {inr(i.next_amount) + ' ' if i.next_amount else ''}on {long_date(i.next_date)}.")
    return "<br>".join(out)


def _holdings(fam, mk, H) -> str:
    body = ""
    for k, f in fam.by_kind().items():
        body += f'<tbody><tr class="fp-g"><th scope="rowgroup" colspan="1">{e(C.KINDS[k][0])}</th><td class="fp-v">{money(f) if sum(i.kind == k for i in fam.items) > 1 else ""}</td><td colspan="3"></td></tr>'
        for i in sorted((i for i in fam.items if i.kind == k), key=lambda i: -(i.value or 0)):
            nom = {True: "Yes", False: '<span class="fp-miss">Missing</span>', None: "Not&nbsp;known"}[i.nominee]
            body += (f'<tr><th scope="row">{e(i.name)}<small>{e(fam.who(i))}</small></th><td class="fp-v">{money(i.held)}<small>{long_date(i.as_of) if i.as_of and i.value is not None else "no value on our papers"}</small></td>'
                     f'<td>{_facts(fam, i, mk)}</td><td data-l="Nominee">{nom}</td><td data-l="Where">{e(i.where or "Not known")}</td></tr>')
        body += "</tbody>"
    rated = fam.book.ratings_as_of()
    from .findings import _iso
    note = f"Fund ratings are ours, as on {long_date(_iso(rated))}. They compare each fund with its own kind and describe the past. We track the rest and do not mark it." if any(i.kind == "fund" for i in fam.items) else ""
    return (f'<section class="fp-sec"><div class="fp-in"><{H[2]}>Every holding, and where it lives.</{H[2]}><div class="fp-paper"><table class="fp-t fp-all"><thead><tr><th scope="col">Holding</th><th scope="col" class="fp-v">Value</th>'
            f'<th scope="col">What we know</th><th scope="col">Nominee</th><th scope="col">Where it lives</th></tr></thead>{body}</table></div><p class="fp-small">{note}</p></div></section>')


def _unseen(fam, H) -> str:
    from .findings import unseen
    xs = unseen(fam)
    if not xs:
        return ""
    return (f'<section class="fp-sec"><div class="fp-in fp-aside"><div><{H[2]}>What we could not see.</{H[2]}><p class="fp-small">A figure we do not have is left out and named here. It is never counted as nought.</p></div>'
            f'<ul class="fp-un">{"".join(f"<li>{e(x)}</li>" for x in xs)}</ul></div></section>')


FOOT = ('<footer class="fp-foot"><div class="fp-in"><p>Aeterna Wealth Private Limited, AMFI-registered Mutual Fund Distributor, <span class="fp-nb">ARN-317889</span>. '
        'Fund houses pay us a commission on Regular plans, included in each fund’s expense ratio. You pay us no separate fee. For bonds, PMS and AIFs the provider pays, and we tell you the amount before you invest.</p>'
        '<p>Mutual fund investments are subject to market risks. Read all scheme related documents carefully. Past returns do not promise future ones. Values come from the statements and papers the family gave us.</p>'
        '<p>+91 85959 93600, contact@aeternawealth.com</p></div></footer>')


def fragment(fam, level: int = 1) -> str:
    """the page's content. `level` is the heading level of its title (1 on its own page, 2 inside a page of the website)"""
    from . import findings as F
    H = {n: f"h{level + n - 1}" for n in (1, 2, 3)}
    mk, fs = F.marks(fam), F.find(fam)
    parts = [_opening(fam, H, F.idle(fam)), _attention(fam, fs, H), _reach(fam, H), _year(fam, H), _people(fam, H), _holdings(fam, mk, H), _unseen(fam, H)]
    return f'<div class="fp">{"".join(parts)}{FOOT if level == 1 else ""}</div>'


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
# the folded findings are opened for paper, then folded again
PRINT_JS = ("<script>addEventListener('beforeprint',function(){document.querySelectorAll('details').forEach(function(d){d.dataset.was=d.open?1:'';d.open=true})});"
            "addEventListener('afterprint',function(){document.querySelectorAll('details').forEach(function(d){d.open=!!d.dataset.was})})</script>")


def page(fam) -> str:
    title = "The family’s investments"
    return (f'<!doctype html><html lang="en-IN"><head>{HEAD}<title>{title}</title><style>{font_css()}'
            f'html{{-webkit-text-size-adjust:100%}}body{{margin:0;background:#EEF2EE}}@media print{{body{{background:#fff}}}}{css()}</style></head><body>{fragment(fam)}{PRINT_JS}</body></html>')


def sample_fragment() -> tuple[str, str]:
    """(html, css) of the made-up family, for a page of the website. Its title is an h2; there is no outer page, no script
    and no footer."""
    return SAMPLE.read_text(encoding="utf-8"), css()
