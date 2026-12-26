"""The kit: the section shapes and shared pieces every page is composed from (Jan 2027). What each is for, when not to use it
and an example: docs/site_kit.md. See them all: KIT=1 python3 site/build_site.py, then /kit/. Styles: kit.css. Script: kit.js.

Everything returns a string of HTML. Text arguments are HTML (write &amp; yourself); addresses go through nav.link().
A page is an opening, then sections of different shapes, joined and given to put()."""
import html
import json
import math
import textwrap
import re
from datetime import date

import nav

B = None          # build_site, set before the sections run
MARK = '<svg class="mk" viewBox="0 0 233 226" aria-hidden="true"><path d="M0 0H137V43H43V137H0Z" fill="#1C1A17"/><path d="M185 0H233V137H145V226H0V185H90V88H185Z" fill="#0B4A3C"/></svg>'


def esc(t):
    return html.escape(str(t), quote=True)


def _c(*names):
    return " ".join(n for n in names if n)


def _id(i):
    return f' id="{i}"' if i else ""


# ================================================================ the page
def put(B, urls, path, title, desc, body, pr="0.8", ld=(), freq="monthly"):
    """writes a page: title and description for search results (the brand is added to the title), breadcrumbs from site/nav.py"""
    crumb = [("Home", "/"), *nav.parents(path), (nav.PAGES.get(path, {}).get("name", title), path)]
    B.write(path, B.page(title + " | Aeterna Wealth", desc, path, body, ld=(B.crumbs_ld(crumb), *ld)))
    urls.append((path, freq, pr))


def say(text, label, cls="act"):
    """a button that opens WhatsApp with `text` written in. One in the opening, at most one more on the page."""
    return f'<a class="{cls}" href="{esc(B.wa_link(text))}" target="_blank" rel="noopener">{label}</a>'


# ================================================================ openings
def crumbs(path):
    up = nav.parents(path) if path else []
    return ('<nav class="cr" aria-label="You are here">' + "".join(nav.link(u, n, missing="drop") for n, u in up) + "</nav>" if up else "") + '<p class="kt-part" data-part hidden></p>'


def opening(h1, line="", kind="question", path="", actions="", facts=(), slips=(), figure="", meta=""):
    """The first screen. line: the opening sentence (Newsreader). path: this page, for the way back up.
    kind="question"  a large question and its answer; facts [(name, value)] stand at the right (hub and service pages)
    kind="said"      the family's own words on slips at the right (event pages). slips: [slip(...), ...]
    kind="finding"   the finding itself, across the whole width, with its drawing right under it (ratings, method)
    kind="answer"    a smaller question, a large answer, one quiet line of meta (guides, tax rules)
    kind="tool"      question and sentence on one line, so the calculator is on the first screen"""
    h, p = f"<h1>{h1}</h1>", f'<p class="kt-say">{line}</p>' if line else ""
    act = f'<div class="kt-go">{actions}</div>' if actions else ""
    m = f'<p class="kt-meta">{meta}</p>' if meta else ""
    fx = '<dl class="kt-of">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in facts) + "</dl>" if facts else ""
    top = crumbs(path)
    if kind == "said":
        inner = f'<div class="kt-ol">{top}{h}{p}{act}{m}</div><div class="kt-slips">{"".join(slips)}</div>'
    elif kind == "finding":
        inner = f'{top}{h}{figure}<div class="kt-o2">{p}<div>{fx}{act}{m}</div></div>'
    elif kind == "tool":
        inner = f"{top}<div class=kt-o1>{h}{p}</div>"
    elif kind == "answer":
        inner = f"{top}{h}{p}{m}{act}{figure}"
    else:
        inner = f'{top}<div class="kt-o1{" has" if fx else ""}"><div>{h}{p}{act}{m}</div>{fx}</div>{figure}'
    return f'<div class="wrap kt-o kt-o-{kind}">{inner}</div>'


def slip(text, kind="msg"):
    """a scrap from the homepage: what a family says or holds, before we touch it. kind: msg, note, paper, stub.
    Only in a "said" opening or beside a sheet that puts it in order; never for our own words."""
    return f'<p class="kt-slip k-{kind}">{text}</p>'


# ================================================================ sections: eight shapes
def section(body, title="", line="", id="", shape="plain", cls=""):
    """The frame of every section: a heading across the page, an optional sentence beside it, then the body."""
    hd = f'<div class="kt-hd"><h2>{title}</h2>{f"<p>{line}</p>" if line else ""}</div>' if title else ""
    return f'<section class="{_c("kt-s", "kt-s-" + shape, cls)}"{_id(id)}><div class="wrap">{hd}{body}</div></section>'


def aside(title, body, note="", id=""):
    """S1. Heading in 4 columns, text in 8. Definitions and short notes. Two a page at most, never next to each other."""
    tb = body.startswith(('<table class="kt-tb', '<table class="kt-led'))      # a table brings its own line
    return (f'<section class="kt-s kt-s-aside"{_id(id)}><div class="wrap"><div class="kt-ah{" tb" if tb else ""}"><h2>{title}</h2>{f"<p>{note}</p>" if note else ""}</div><div class="kt-ab">{body}</div></div></section>')


def wide(title, fig, line="", id=""):
    """S2. One drawing or table across all 12 columns."""
    return section(fig, title, line, id, "wide")


_NOTE = re.compile(r"\s*\[\[(.+?)\]\]", re.S)


def reading(parts, contents=True, title="", id=""):
    """S3. The reading page: contents at the left (sticky), text of 65 characters, side notes at the right.
    parts: [(id, heading, html)]. Write a side note inside its sentence: <p>Text.[[The note.]] More text.</p>
    On a phone the note opens under its paragraph; without a script it is always there. Notes under 40 words."""
    n, out = 0, ""

    def para(m):
        nonlocal n
        notes = []

        def one(x):
            nonlocal n
            n += 1
            notes.append((n, x.group(1)))
            return f'<a class="kt-ref" id="r{n}" href="#n{n}" role="doc-noteref" aria-label="Note {n}">{n}</a>'
        text = _NOTE.sub(one, m.group(0))
        if not notes:
            return m.group(0)
        return f'<div class="kt-p">{text}<div class="kt-notes">' + "".join(f'<p class="kt-note" id="n{i}" role="note"><b>{i}</b> {t}</p>' for i, t in notes) + "</div></div>"
    for i, h, body in parts:
        out += f'<section id="{i}">' + (f"<h2>{h}</h2>" if h else "") + re.sub(r"<p\b[^>]*>(?:(?!</p>).)*</p>", para, body, flags=re.S) + "</section>"
    toc = ""
    if contents and len(parts) > 2:
        li = "".join(f'<li><a href="#{i}">{h}</a></li>' for i, h, _ in parts if h)
        toc = f'<nav class="kt-toc" aria-label="On this page" data-toc><details open data-fold><summary>On this page</summary><ol>{li}</ol></details></nav>'
    return section(f'<div class="kt-read{"" if toc else " no-toc"}">{toc}<div class="kt-text">{out}</div></div>', title, "", id, "read")


def ref(n):
    """the small number in a sheet that its margin note answers"""
    return f'<a class="kt-ref" href="#s{n}" aria-label="Note {n}">{n}</a>'


def sheet(title, body, notes=(), total="", foot="", id="", heading="", line="", row=False):
    """S4. A document you could hold: white paper with the mark, a title and a total. notes: [text, ...] in the margin
    beside their lines when there are three or more, in a row under the sheet when there are one or two, or when row=True,
    numbered 1, 2, 3; put ref(1) where the first belongs. Only for papers: a review page, a letter, an account.
    Never for a link or a topic."""
    few = row or len(notes) < 3
    nt = f'<ol class="kt-mar{" row" if few else ""}{" three" if few and len(notes) > 2 else ""}">' + "".join(f'<li id="s{i + 1}"><b>{i + 1}</b><p>{t}</p></li>' for i, t in enumerate(notes)) + "</ol>" if notes else ""
    s = (f'<article class="kt-sheet" aria-label="{esc(re.sub("<[^>]+>", "", title))}"><header>{MARK}<h3>{title}</h3>{f"<b>{total}</b>" if total else ""}</header>{body}'
         + (f"<footer>{foot}</footer>" if foot else "") + "</article>")
    return section(f'<div class="kt-paper{" has" if not few else ""}"{"" if few else " data-notes"}>{s}{nt}</div>', heading, line, id, "sheet")


def spine(steps, title="", line="", rail="", name="The steps", id=""):
    """S5. Things done in order, on a line of dates. steps: [dict(when="This week", title="", body="", now=True,
    ways=[(title, html), ...])]. `now` fills the dot; `ways` are alternatives, joined by "or". The list of steps stays
    at the left; rail: more for that column (papers to find). Only for a real sequence."""
    li, idx = "", ""
    for i, s in enumerate(steps, 1):
        ways = s.get("ways") or ()
        w = '<div class="kt-ways">' + "".join(('<p class="or">or</p>' if k else "") + f"<div><h4>{t}</h4>{b}</div>" for k, (t, b) in enumerate(ways)) + "</div>" if ways else ""
        li += (f'<li id="step-{i}"{" class=now" if s.get("now") else ""}><p class="wn">{s["when"]}</p><div class="kt-st"><h3>{s["title"]}</h3>{s.get("body", "")}{w}</div></li>')
        idx += f'<li><a href="#step-{i}">{s["title"]}</a></li>'
    side = f'<aside class="kt-rail"><details open data-fold><summary>{name}</summary><ol>{idx}</ol></details>{rail}</aside>'
    return section(f'<div class="kt-spine">{side}<ol class="kt-steps" data-spine>{li}</ol></div>', title, line, id, "spine")


def ledger(rows, caption="", head=(), note=""):
    """S6. The working, as an account. rows: [(label, amount, kind)] or (label, (a, b), kind) with head=("", "New", "Old").
    kind: "" plain, "less" taken off (the minus is added), "sum" a line drawn above, "total" the answer. Goes inside a section, a sheet or a calculator."""
    body = ""
    for r in rows:
        label, amt, kind = (*r, "")[:3]
        amts = amt if isinstance(amt, (tuple, list)) else (amt,)
        if kind == "less":
            amts = ["−" + a if a.startswith("₹") and a != "₹0" else a for a in amts]
        body += f'<tr{f" class={chr(34)}{kind}{chr(34)}" if kind else ""}><th scope="row">{label}</th>' + "".join(f'<td data-h="{esc(re.sub("<[^>]+>", "", str(h)))}">{a}</td>' if len(amts) > 2 else f"<td>{a}</td>" for a, h in zip(amts, (*head[1:], *[""] * 9))) + "</tr>"
    hd = "<thead><tr>" + "".join(f'<th scope="col">{h}</th>' if h else "<td></td>" for h in head) + "</tr></thead>" if head else ""
    n = max((len(r[1]) for r in rows if isinstance(r[1], (tuple, list))), default=1)      # three amounts or more: on a phone the label takes its own line
    return (f'<table class="kt-led{f" many{' four' if n > 3 else ''}{chr(34)} style={chr(34)}--n:{n}" if n > 2 else ""}">{f"<caption>{caption}</caption>" if caption else ""}{hd}<tbody>{body}</tbody></table>' + (f'<p class="kt-fine">{note}</p>' if note else ""))


def pair(left, right, title="", line="", id=""):
    """S7. Two facing halves with one rule between: fits and does not, before and after, ours and yours.
    left, right: (heading, html or [points])."""
    def half(h, b):
        b = '<ul class="kt-pts">' + "".join(f"<li>{x}</li>" for x in b) + "</ul>" if isinstance(b, (list, tuple)) else b
        return f"<div><h3>{h}</h3>{b}</div>"
    return section(f'<div class="kt-pair">{half(*left)}{half(*right)}</div>', title, line, id, "pair")


def statement(text, source="", id=""):
    """S8. One finding, alone, large. hl() may mark the words that the drawing marks in yellow. At most one a page."""
    return f'<section class="kt-s kt-s-one"{_id(id)}><div class="wrap"><p class="kt-one">{text}</p>{f"<p class=kt-fine>{source}</p>" if source else ""}</div></section>'


def consequence(title, line, body, fine="", id=""):
    """The dark green band: the moment of consequence (tax changing, money locked in, what can go wrong). One a page at most."""
    return (f'<section class="kt-dark"{_id(id)}><div class="wrap"><h2>{title}</h2>{f"<p class=kt-say>{line}</p>" if line else ""}{body}{f"<p class=kt-fine>{fine}</p>" if fine else ""}</div></section>')


# ================================================================ pieces that go inside sections
def hl(t):
    """the yellow marker: the point of this page. The same thing is yellow in the drawing."""
    return f"<mark>{t}</mark>"


def act_by(d, title, text, link=""):
    """Something the reader must do by a date. The filled date means exactly that and nothing else. d: a date, or a text like "Today"."""
    when = f'<b>{d.day}<small>{d.strftime("%B")}</small></b>' if isinstance(d, date) else f'<b class="w">{d}</b>'
    return f'<div class="kt-act">{when}<div><h3>{title}</h3><p>{text}</p>{f"<p>{link}</p>" if link else ""}</div></div>'


def figures(rows, note=""):
    """Key figures on one ruled line: [(figure, what it is)], three to five. Facts about the subject, never about us."""
    return '<dl class="kt-fig">' + "".join(f"<div><dt>{t}</dt><dd>{v}</dd></div>" for v, t in rows) + "</dl>" + (f'<p class="kt-fine">{note}</p>' if note else "")


def table(head, rows, caption="", num=(), key="", fit=False, note="", cls=""):
    """A table. The first column names the row. num: the columns that hold figures (0 is the first).
    On a phone each row becomes a small block with the column names beside the values; fit=True keeps it a table
    (three or four narrow columns). key: caption for the first column on a phone is never needed: it is the row's name.
    A row may be (cells, "cls"): "sep" draws a heavy line above, "tot" makes a total, "me" marks it yellow."""
    num = set(num)
    plain = lambda x: re.sub("<[^>]+>", "", str(x))
    long = len(head) > 2 and any(len(plain(x)) > 74 for r in rows for x in (r[0] if len(r) == 2 and isinstance(r[0], (tuple, list)) else r)[1:])     # sentences, not figures
    th = "".join(f'<th scope="col" role="columnheader"{" class=n" if i in num else ""}>{h or "<span class=vh>Item</span>"}</th>' for i, h in enumerate(head))
    out = ""
    for r in rows:
        r, c = r if len(r) == 2 and isinstance(r[0], (tuple, list)) else (r, "")
        tds = "".join((f'<th scope="row" role="rowheader">{x}</th>' if i == 0 else f'<td role="cell" data-h="{esc(re.sub("<[^>]+>", "", str(head[i])))}"{" class=n" if i in num else ""}>{x}</td>') for i, x in enumerate(r))
        out += f'<tr role="row"{f" class={chr(34)}{c}{chr(34)}" if c else ""}>{tds}</tr>'
    return (f'<table class="{_c("kt-tb", "fit" if fit else "fold two" if len(head) == 2 else "fold long" if long else "fold", cls)}" role="table">{f"<caption>{caption}</caption>" if caption else ""}<thead role="rowgroup"><tr role="row">{th}</tr></thead><tbody role="rowgroup">{out}</tbody></table>'
            + (f'<p class="kt-fine">{note}</p>' if note else ""))


def answers(groups):
    """The contents page whose right edge holds the answers. groups: [(heading, [(address, question, answer), ...])];
    a third part, one line with the finding, folds that group's list under it on a phone.
    A row shows only if its page is in the build, a group only if one of its rows does."""
    out = ""
    for h, rows, *line in groups:
        li = "".join(nav.when(p, f"<li>{nav.link(p, f'<b>{q}</b><i></i><span>{a}</span>')}</li>") for p, q, a in rows)
        out += nav.when("|".join(r[0] for r in rows), f'<div class="kt-ang"><h3>{h}</h3>{fold(line[0], f"<ul>{li}</ul>") if line else f"<ul>{li}</ul>"}</div>')
    return f'<div class="kt-ans">{out}</div>'


def rows(items):
    """plain rows of links: [(address, name, one line)]. For three to eight places to go; answers() is better when there is an answer."""
    return '<ul class="kt-rows">' + "".join(nav.when(p, f"<li>{nav.link(p, f'<b>{n}</b><span>{t}</span>')}</li>") for p, n, t in items) + "</ul>"


def qa(items):
    """questions people really ask, answers in view: [(question, html)]. Not a dumping ground: three to six."""
    return '<div class="kt-qa">' + "".join(f"<div><h3>{q}</h3>{a if a.startswith('<') else f'<p>{a}</p>'}</div>" for q, a in items) + "</div>"


def more(label, body):
    """a fold, closed: long tables and rare cases. Never a warning, a cost, a tax rule or a source."""
    return f'<details class="kt-more"><summary>{label}</summary><div>{body}</div></details>'


def fold(finding, body):
    """Secondary detail that stands open on a wide screen and folds on a phone under one line that gives its finding. Without a
    script it stays open. Never a warning, a cost, a tax rule or a source."""
    return f'<details class="kt-fold" open><summary><span>{finding}</span></summary>{body}</details>'


def plate(amount, what, facts, checked="", source=""):
    """The rule plate at the top of a tax rule: the figure, what it is, then who, which regime, last date, section (with the
    1961 number). facts: [(name, value)]. checked: "24 December 2026". source: (name, address) of the primary text."""
    src = f'<a href="{esc(source[1])}" target="_blank" rel="noopener">{source[0]}</a>' if source else ""
    ft = " ".join(x for x in (f"Checked {checked}." if checked else "", src) if x)
    return (f'<div class="kt-plate"><div class="am"><b>{amount}</b><p>{what}</p></div><dl>' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in facts) + f"</dl>{f'<p class=kt-fine>{ft}</p>' if ft else ''}</div>")


def sources(items, changed=(), method=""):
    """Where the figures come from: items [(name, address, "read 24 Dec 2026")]; changed [("12 Jan 2027", "what changed")], newest first."""
    a = '<h2>Sources</h2><ul>' + "".join(f'<li><a href="{esc(u)}"{" target=_blank rel=noopener" if u.startswith("http") else ""}>{n}</a>{f"<span>{d}</span>" if d else ""}</li>' for n, u, d in items) + "</ul>"
    b = '<div><h2>What changed</h2><dl>' + "".join(f"<div><dt>{d}</dt><dd>{t}</dd></div>" for d, t in changed) + "</dl></div>" if changed else ""
    c = f"<h2>How we worked it out</h2>{method if method.startswith('<') else f'<p>{method}</p>'}" if method else ""
    if len(re.sub(r"<[^>]+>", "", method)) > 260 and method.count("<p") < 2 and len(items) < 4:      # a long method would leave the other two thirds empty: it takes them, in two columns
        head, text = c.split("</h2>", 1)
        return f'<section class="kt-s kt-s-src"><div class="wrap"><div class="kt-src"><div>{a}</div><div class="w">{head}</h2><div class="how">{text}</div>{b}</div></div></div></section>'
    left, right = (c + b, a) if c or b else ("<h2>Sources</h2>", a.replace("<h2>Sources</h2>", ""))
    return f'<section class="kt-s kt-s-src"><div class="wrap"><div class="kt-src"><div>{left}</div><div class="w">{right}</div></div></div></section>'


def nexts(work=None, why=None, then=None):
    """The three links of a page, in fixed roles, each (address, words, reason). work: a calculator. why: a guide or the method.
    then: the next page in the job. Chosen by hand, with the reason. Put it last."""
    out = "".join(nav.when(x[0], f'<li><p>{role}</p>{nav.link(x[0], x[1])}<span>{x[2]}</span></li>') for role, x in (("Work it out", work), ("Why", why), ("Next", then)) if x)
    return f'<section class="kt-s kt-s-nx"><div class="wrap"><ul class="kt-nx">{out}</ul></div></section>'


def on_path(path, event, step, label=None):
    """a link out of an event page to a guide or calculator; that page then says "Part of: <event>, step 2" at its top.
    event: "/when/property-sold/"."""
    return nav.link(f"{path}?path={event.strip('/').split('/')[-1]}.{step}", label if label is not None else nav.name(path))


def part_of(event, step):
    """the same line written in for good, on a page that has one usual home. Goes in opening(meta=...)."""
    return f"Part of: {nav.link(f'{event}#step-{step}', nav.name(event))}, step {step}"


# ================================================================ drawings. Each is drawn three times (wide, middle, phone) and the right one shows.
INK, INK2, GREY, TEAL, YEL, RULE = "#10221C", "#42544C", "#8A9A91", "#0B4A3C", "#F2B321", "#CBD5CE"


def figure(body, caption="", label="", data="", cls=""):
    """The frame of a drawing. caption: one sentence that says what it shows. label: the same for a screen reader (needed when
    the caption does not say it). data: a table() with the figures, folded under the drawing."""
    return (f'<figure class="{_c("kt-dr", cls)}">{f"<figcaption>{caption}</figcaption>" if caption else ""}<div class="kt-dv" role="img" aria-label="{esc(re.sub("<[^>]+>", "", label or caption))}">{body}</div>'
            + (f'<div class="kt-dt">{more("The same figures as a table", data)}</div>' if data else "") + "</figure>")


def _three(draw, sizes=((1152, 420), (720, 380), (350, 300))):
    return "".join(f'<svg class="{c}" viewBox="0 0 {w} {h}" aria-hidden="true">{draw(w, h, c == "s")}</svg>' for c, (w, h) in zip("lms", sizes))


def _t(x, y, s, a="start", c=INK2, b=False, z=15):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" fill="{c}" font-size="{z}"{" font-weight=" + chr(34) + "600" + chr(34) if b else ""}>{s}</text>'


def _ticks(lo, hi, n=4):
    span = (hi - lo) or 1
    step = 10 ** math.floor(math.log10(span / n))
    step *= next(k for k in (1, 2, 2.5, 5, 10) if span / (step * k) <= n)
    v, out = math.ceil(lo / step - 1e-9) * step, []
    while v <= hi + step * 1e-6:
        out.append(round(v, 10))
        v += step
    return out


def _few(x, n, s):
    """the words under an axis: on a phone only the first, the one nearest the middle, and the last"""
    return x if not s or len(x) < 4 else (x[0], min(x[1:-1], key=lambda t: abs(t[0] - n / 2)), x[-1])


def _spread(ys, gap, lo=None, hi=None):
    """push labels apart so that none overlap, and keep them all between lo and hi"""
    o = sorted(range(len(ys)), key=lambda i: ys[i])
    y = [ys[i] for i in o]
    for i in range(1, len(y)):
        y[i] = max(y[i], y[i - 1] + gap)
    back = sum(y) / len(y) - sum(ys) / len(ys) if y else 0
    y = [v - back for v in y]
    if y and hi is not None and y[-1] > hi:
        y = [v - (y[-1] - hi) for v in y]
    if y and lo is not None and y[0] < lo:
        y = [v + lo - y[0] for v in y]
    return [y[o.index(i)] for i in range(len(ys))]


def _live(at, series):
    """What a drawing says when it is pointed at (site/chart.js). at: the name of each position, usually a month. series: [(name, colour, values, words)]"""
    q = json.dumps({"at": list(at), "s": [{"n": n, "c": c, "v": [v if v is None else round(v, 4) for v in vs], "t": ts} for n, c, vs, ts in series]}, ensure_ascii=False, separators=(",", ":"))
    return f'<i class="kt-pt" hidden data-p="{esc(q)}"></i>'


def _spot(*g):
    """where chart.js sets the marker: left, right, top, bottom, lowest value, highest value, 1 if the scale is by ratio"""
    return f'<g class="kt-h" data-g="{" ".join(f"{z:.5g}" for z in g)}"></g>'


def letters(rows):
    """A fund's letter, month by month: a dot for each month on one of four lines. rows: [(month's name, letter, words when pointed at)]."""
    L4, col = ["C", "B", "A", "A+"], {"A+": "#0B4A3C", "A": "#4C9A83", "B": "#8D9E95", "C": "#C06F47"}
    v, n = [L4.index(r[1]) for r in rows], len(rows) - 1

    def draw(w, h, s):
        z, L, R, top, bot = 14 if s else 15, 34 if s else 44, w - 12, 18, h - 44
        X, Y = lambda i: L + (R - L) * i / n, lambda k: bot - (bot - top) * k / 3
        o = "".join(f'<path d="M{L} {Y(k):.1f}H{R}" stroke="{RULE}"/>' + _t(0, Y(k) + 5, t, c=INK, b=True, z=z) for k, t in enumerate(L4))
        o += f'<path d="M{X(0):.1f} {Y(v[0]):.1f}' + "".join(f"H{(X(i) + X(i - 1)) / 2:.1f}V{Y(v[i]):.1f}" for i in range(1, n + 1)) + f'H{X(n):.1f}" fill="none" stroke="{GREY}" stroke-width="1.5"/>'
        o += "".join(f'<circle cx="{X(i):.1f}" cy="{Y(k):.1f}" r="{4.5 if s else 6}" fill="{col[L4[k]]}"/>' for i, k in enumerate(v))
        o += _t(X(0), h - 10, rows[0][0], z=z) + _t(X(n), h - 10, rows[-1][0], "end", z=z)
        return o + _spot(L, R, top, bot, 0, 3, 0)
    return _three(draw, ((1152, 250), (720, 240), (350, 230))) + _live([r[0] for r in rows], [("Rated", "#F2B321", v, [r[2] for r in rows])])


def lines(series, x, fmt=str, zero=False, mark=None, at=None, over=False):
    """Lines over time, named at their right ends. series: [(name, [values], "main" | "quiet" | "mark")], at most four.
    x: [(position, words)] for the axis. fmt: value -> text. mark: (position, words) sets one yellow point on the first series.
    at: the name of every position; with it the drawing answers when pointed at.
    over: on a phone the names stand above the drawing, and the lines take the whole width."""
    vals = [v for _, vs, _ in series for v in vs if v is not None]
    lo, hi = (min(0, min(vals)) if zero else min(vals)), max(vals)
    n = max(len(vs) for _, vs, _ in series) - 1
    col = {"main": (TEAL, 3), "quiet": (GREY, 2), "mark": ("#C78F0C", 3)}

    def draw(w, h, s):
        tk = _ticks(lo, hi, 3 if s else 4)
        L = max(len(fmt(t)) for t in tk) * (7.4 if s else 8.2) + 10
        up = over and s
        R = w - 6 if up else w - max(max(len(nm) for nm, _, _ in series) * (7 if s else 8), max(len(fmt(vs[-1])) for _, vs, _ in series) * 9.5) - 14
        top, bot, z = 16 + 22 * len(series) * up, h - 34, 14 if s else 15
        X, Y = lambda i: L + (R - L) * i / n, lambda v: bot - (bot - top) * (v - lo) / ((hi - lo) or 1)
        o = "".join(f'<path d="M{L:.0f} {Y(t):.1f}H{R:.0f}" stroke="{RULE}" stroke-width="1"/>' + _t(L - 10, Y(t) + 5, fmt(t), "end", "#55665E", z=z) for t in tk)
        for i, t in _few(x, n, s):
            o += _t(X(i), h - 8, t, "start" if i == 0 else "end" if i == n else "middle", "#55665E", z=z)
        yy = _spread([Y(vs[-1]) for _, vs, _ in series], 38, 20, h - 24)
        for (nm, vs, k), ly in list(zip(series, yy))[::-1]:
            c, sw = col[k]
            st = max(1, len(vs) // (90 if s else 260))
            pts = [(i, v) for i, v in enumerate(vs) if v is not None and (i % st == 0 or i == n)]
            o += f'<path d="M{"L".join(f"{X(i):.1f} {Y(v):.1f}" for i, v in pts)}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linejoin="round"/>'
            if up:
                y0 = 14 + 22 * [n for n, _, _ in series].index(nm)
                o += f'<path d="M0 {y0 - 5}H18" stroke="{c}" stroke-width="{sw + 1}"/>' + _t(26, y0, f'{nm}: <tspan font-weight="600" fill="{INK}">{fmt(vs[-1])}</tspan>', z=z + 1)
                continue
            o += _t(R + 12, ly - 2, fmt(vs[-1]), b=True, c=INK if k != "quiet" else INK2, z=z + 2) + _t(R + 12, ly + 15, nm, z=z)
        if mark:
            i, t = mark
            cx, cy, wd = X(i), Y(series[0][1][i]), len(t) * (7.6 if s else 8.2)
            run = [(X(k), Y(v)) for _, vs, _ in series for k, v in enumerate(vs) if v is not None]
            run += [((a + c) / 2, (b + d) / 2) for (a, b), (c, d) in zip(run, run[1:]) if 0 < c - a < 60]
            # above or below, right or left: wherever the words cross the fewest lines and stay inside the drawing
            def cost(p):
                x0, base = (cx + 14 if p[0] > 0 else cx - 14 - wd), cy + p[1]
                return sum(x0 - 4 < a < x0 + wd + 4 and base - z - 2 < b < base + 7 for a, b in run) + 999 * (x0 < L or x0 + wd > R or base - z < 0 or base > bot - 4), p[2]
            near = 1 if cx < (L + R) / 2 else -1
            dx, dy, _ = min(((near, -14, 0), (near, 24, 1), (-near, -14, 2), (-near, 24, 3), (near, -34, 4), (near, 42, 5), (-near, -34, 6), (-near, 42, 7)), key=cost)
            o += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="8" fill="{YEL}" stroke="{INK}" stroke-width="1.5"/>' + _t(cx + 14 * dx, cy + dy, t, "end" if dx < 0 else "start", INK, True, z)
        return o + _spot(L, R, top, bot, lo, hi, 0)
    return _three(draw) + (_live(at, [(nm, col[k][0], vs, [None if v is None else fmt(v) for v in vs]) for nm, vs, k in series]) if at else "")


def range_band(lo, mid, hi, x, fmt=str, names=("one in ten did worse", "typical", "one in ten did better"), low=False):
    """How a sum could turn out, in place of one smooth promise: a line graph with three named lines, the typical one heavy.
    lo, mid, hi: the values at each step; names: what each line is, worst first. low=True: the flatter one that fits inside a calculator."""
    n, top_v, low_v = len(mid) - 1, max(hi), min(0, min(lo))

    def draw(w, h, s):
        tk = _ticks(low_v, top_v, 3 if s else 4)
        z = 14 if s or low else 15
        nms = [textwrap.wrap(a, max(8, len(a) // 2 + 1)) if s else [a] for a in names]     # on a phone the names take two rows and the axis its words, so the lines have room
        L = 2 if s else max(len(fmt(t)) for t in tk) * (7.6 if z == 14 else 8.2) + 10
        R = w - max(max(len(t) for a in nms for t in a) * (6.9 if z == 14 else 7.6), max(len(fmt(v[-1])) for v in (lo, mid, hi)) * 8.8) - 14
        X, Y = lambda i: L + (R - L) * i / n, lambda v: h - 34 - (h - 54) * (v - low_v) / ((top_v - low_v) or 1)
        o = "".join(f'<path d="M{L:.0f} {Y(t):.1f}H{R:.0f}" stroke="{RULE}"/>' + ("" if s else _t(L - 10, Y(t) + 5, fmt(t), "end", "#55665E", z=z)) for t in tk)
        for vs, c, sw in ((hi, "#7FA594", 2), (lo, "#7FA594", 2), (mid, TEAL, 3.5)):
            o += f'<path d="M{"L".join(f"{X(i):.1f} {Y(v):.1f}" for i, v in enumerate(vs))}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linejoin="round"/>'
        for i, t in _few(x, n, s):
            o += _t(X(i), h - 8, t, "start" if i == 0 else "end" if i == n else "middle", "#55665E", z=z)
        yy = _spread([Y(hi[-1]), Y(mid[-1]), Y(lo[-1])], 60 if s else 38)
        for y, v, nm in zip(yy, (hi[-1], mid[-1], lo[-1]), nms[::-1]):
            o += _t(R + 12, y - 1, fmt(v), b=True, c=INK, z=z + 2) + "".join(_t(R + 12, y + 16 + 16 * i, t, z=z) for i, t in enumerate(nm))
        return o
    return _three(draw, ((1152, 340), (600, 250), (350, 250))) if low else _three(draw)


def deep_falls(vals, least=.15):
    """Every fall of `least` or more, high to high: [(high, low, back again or None, depth)], as positions in vals."""
    out, hi, lo = [], 0, 0
    for i, v in enumerate(vals):
        if v >= vals[hi] or i == len(vals) - 1:
            lo = i if v < vals[lo] else lo
            if 1 - vals[lo] / vals[hi] >= least:
                out.append((hi, lo, i if v >= vals[hi] else None, 1 - vals[lo] / vals[hi]))
            if v >= vals[hi]:
                hi = lo = i
        elif v < vals[lo]:
            lo = i
    return out


def _span(n):
    """75 months -> 6 years 3 months"""
    y, m = divmod(n, 12)
    return " ".join(f"{k} {w}{'' if k == 1 else 's'}" for k, w in ((y, "year"), (m, "month")) if k) if n >= 12 else f"{n} month{'' if n == 1 else 's'}"


def falls(vals, x, fmt=str, name="", least=.15, names=None, at=None):
    """One line over the whole period, with the ground lost in each big fall filled in yellow and its depth written under it.
    vals: month-end values. x: [(position, words)]. least: the smallest fall to mark. names: {position of the low: words}.
    The scale is by ratio, so a fall of half looks the same in any year."""
    n, lo_v, hi_v, big = len(vals) - 1, min(vals), max(vals), deep_falls(vals, least)

    def draw(w, h, s):
        z = 14 if s else 15
        lg = math.log
        room = (h - (136 if s else 112)) / (lg(hi_v / lo_v) or 1)      # as many round sums as leave space for words between their rules
        round_ = ([m * 10 ** e for e in range(-2, 12) for m in ms if lo_v <= m * 10 ** e <= hi_v] for ms in ((1, 1.5, 2, 3, 5, 7), (1, 2, 5), (1,)))
        tk = next((t for t in round_ if len(t) > 1 and all(room * lg(b / a) >= 64 for a, b in zip(t, t[1:]))), None) or [10 ** e for e in range(-2, 12) if lo_v <= 10 ** e <= hi_v] or _ticks(lo_v, hi_v, 3)
        L, R = max(len(fmt(t)) for t in tk) * (7.4 if s else 8.2) + 10, w - max(len(fmt(vals[-1])) * 9.4, len(name) * (7 if s else 8)) - 14
        X, Y = lambda i: L + (R - L) * i / n, lambda v: h - 84 - (h - (136 if s else 112)) * lg(v / lo_v) / lg(hi_v / lo_v)
        R = w - 4 if s else R
        o = "".join(f'<path d="M{L:.0f} {Y(t):.1f}H{R:.0f}" stroke="{RULE}"/>' + _t(L - 10, Y(t) + 5, fmt(t), "end", "#55665E", z=z) for t in tk)
        for i, t in (x if not s or len(x) < 5 else x[::2]):
            o += _t(X(i), h - 8, t, "start" if i == 0 else "end" if i == n else "middle", "#55665E", z=z)
        for a, _, b, _ in big:
            top, end = Y(vals[a]), X(n)
            if b:                                  # the yellow stops where the line crosses the old high, not at the month after
                y0, y1 = Y(vals[b - 1]), Y(vals[b])
                end = X(b - 1) + (X(b) - X(b - 1)) * ((y0 - top) / (y0 - y1) if y0 > y1 else 1)
            low = "L".join(f"{X(i):.1f} {Y(vals[i]):.1f}" for i in range(a, b or n + 1))
            o += f'<path d="M{low}L{end:.1f} {top:.1f}H{X(a):.1f}Z" fill="{YEL}"/>'
        o += f'<path d="M{"L".join(f"{X(i):.1f} {Y(v):.1f}" for i, v in enumerate(vals))}" fill="none" stroke="{TEAL}" stroke-width="{2 if s else 2.5}" stroke-linejoin="round"/>'
        over = min([Y(vals[-1])] + [Y(vals[a]) for a, _, b, _ in big if b is None])      # on a phone the name of the line stands above it, and above the yellow of a fall that has not ended
        o += _t(R + 12, Y(vals[-1]) - 2, fmt(vals[-1]), b=True, c=INK, z=z + 2) + _t(R + 12, Y(vals[-1]) + 15, name, z=z) if not s else _t(R, over - 26, fmt(vals[-1]), "end", INK, True, z + 2) + _t(R, over - 9, name, "end", z=z)
        # The words of a fall go under the line, as near its low as they fit: never on the line, an axis rule or each other. The deepest
        # chooses first. A fall with no room keeps its depth alone, then nothing: the table has them all.
        put, end = [], (R + 6 if not s else R, Y(vals[-1]) - 20, w, Y(vals[-1]) + 22)
        for a, l, b, d in sorted(big, key=lambda f: -f[3])[:4 if s else 99]:
            t, nm = f"−{d * 100:.0f}%", (names or {}).get(l, "")
            sub = nm if s else ", ".join(q for q in (nm, _span(b - a) + " to get back" if b else "not back yet") if q)
            for sb in dict.fromkeys((sub, nm, "")):
                wd, tall, best = max(len(t) * 11, len(sb) * 7.6) / 2 + 4, 24 if sb else 6, None
                for k in range(-12, 13):
                    cx = min(max(X(l) + k * wd / 6, L + wd), w - wd)
                    i0, i1 = max(0, math.floor((cx - wd - L) / (X(1) - L))), min(n, math.ceil((cx + wd - L) / (X(1) - L)))
                    cy = max([Y(vals[l])] + [Y(v) for v in vals[i0:i1 + 1]]) + 24
                    for _ in range(12):
                        box = (cx - wd, cy - 18, cx + wd, cy + tall)
                        hit = [p[3] for p in put + [end] if box[0] < p[2] and p[0] < box[2] and box[1] < p[3] and p[1] < box[3]] + [Y(q) for q in tk if box[1] < Y(q) < box[3]]
                        if not hit:
                            break
                        cy = max(hit) + 20
                    if not hit and box[3] < h - 24 and (best is None or abs(cx - X(l)) * .6 + cy < best[0]):
                        best = (abs(cx - X(l)) * .6 + cy, cx, cy, box)
                if best and best[2] - Y(vals[l]) < 130:
                    _, cx, cy, box = best
                    put.append(box)
                    if cy - Y(vals[l]) > 44:           # far from its low: a thin rule joins the two, straight down where the line leaves room
                        o += f'<path d="M{X(l):.1f} {Y(vals[l]) + 5:.1f}L{min(max(X(l), cx - len(t) * 5), cx + len(t) * 5):.1f} {cy - 17:.1f}" stroke="{INK2}" stroke-width="1"/>'
                    o += _t(cx, cy, t, "middle", INK, True, z + 3) + (_t(cx, cy + 18, sb, "middle", z=z) if sb else "")
                    break
        return o + _spot(L, R, h - 84 - (h - (136 if s else 112)), h - 84, lo_v, hi_v, 1)
    return _three(draw, ((1152, 520), (720, 420), (350, 340))) + (_live(at, [(name, TEAL, vals, [fmt(v) for v in vals])]) if at else "")


def flows(rows, out="You pay in", back="You get back", mark=None, note=""):
    """The life of a sum of money, year by year: two plain columns a year, what you pay in and what comes back, standing on one line.
    rows: [(year or name, out, back)], numbers in one unit. mark: the row whose payment is yellow, with note beside it. On a phone it runs down the page."""
    big = max(max(a, b) for _, a, b in rows) or 1

    def draw(w, h, s):
        cw, y0, o = w / len(rows), h - 34, ""
        for i, (nm, a, b) in enumerate(rows):
            two, bw = bool(a and b), min(cw * .36, 62)
            x = (i + .5) * cw - (bw + 2 if two else bw / 2)
            for v, c in ((a, YEL if i == mark else "#9DB8AC"), (b, TEAL)):
                if v:
                    t = (y0 - 26) * v / big
                    o += f'<rect x="{x:.1f}" y="{y0 - t:.1f}" width="{bw:.1f}" height="{t:.1f}" fill="{c}"/>' + _t(x + bw / 2, y0 - t - 8, f"{v:g}", "middle", INK, True, 16)
                    x += bw + 4
            o += _t((i + .5) * cw, h - 8, nm, "middle", z=15)
        return o + f'<path d="M0 {y0}H{w}" stroke="{INK}" stroke-width="1.5"/>'
    key = f'<p class="kt-fk"><span><i></i>{out}</span><span class="b"><i></i>{back}</span></p>'
    svg = "".join(f'<svg class="{c}" viewBox="0 0 {w} {h}" aria-hidden="true">{draw(w, h, False)}</svg>' for c, w, h in (("l", 1152, 360), ("m", 720, 320)))
    z_ = lambda v: "" if v else " z"
    ph = "".join(f'<li{" class=me" if i == mark else ""}><b>{nm}</b><i class="o{z_(a)}" style="--w:{a / big:.3f}"></i><em>{f"{a:g}" if a else ""}</em><i class="b{z_(b)}" style="--w:{b / big:.3f}"></i><em>{f"{b:g}" if b else ""}</em></li>' for i, (nm, a, b) in enumerate(rows))
    n = f'<p class="kt-ring">{note}</p>' if note else ""
    return f'{key}{svg}<ol class="s kt-fl"><li class="h"><b></b><span>{out}</span><span>{back}</span></li>{ph}</ol>{n}'


def bars(rows, mark=None):
    """Bars with their figures: [(name, value, words)], value a number, words what is printed. mark: the row that is the point (yellow). A nought has no bar."""
    big = max(abs(v) for _, v, _ in rows) or 1
    return '<ul class="kt-bars">' + "".join(f'<li{" class=me" if i == mark else ""}><span>{n}</span><i{" class=z" if not v else ""} style="--w:{abs(v) / big:.4f}"></i><b>{t}</b></li>' for i, (n, v, t) in enumerate(rows)) + "</ul>"


def year_line(marks, start=None, end=None, today=None):
    """The dates of a year in order, left to right (down the page on a phone, or when there are more than six): [(date, title, words)].
    Dates gone by are quiet, today is the yellow mark, the next one is the filled date. start and end are not drawn; dates outside them are left out."""
    today = today or date.today()
    marks = [m for m in sorted(marks) if (not start or m[0] >= start) and (not end or m[0] <= end)]
    nxt = next((m[0] for m in marks if m[0] >= today), None)
    li, now = "", f'<li class="today"><b>Today</b><span>{today.day} {today.strftime("%B")}</span></li>'
    for d, t, words_ in marks:
        if d == nxt and now:
            li, now = li + now, ""
        li += f'<li{" class=now" if d == nxt else " class=past" if d < today else ""}><b>{d.day} <small>{d.strftime("%B")}</small></b><div>{t}<span>{words_}</span></div></li>'
    return f'<ol class="kt-yl{"" if len(marks) < 7 else " long"}">{li}{now}</ol>'


# ================================================================ many funds at once
_K = {"A+": "ap", "A": "a", "B": "b", "C": "c"}


def strip(marks, me=None, words="funds", line=None):
    """Every fund of a kind in order of score, as one bar in the colours of its ratings: [(letter, name, address)], best first. Each fund is
    an equal part of it and a link. me: the position to light in yellow, with its place written above. data-n carries the name, for a box that finds
    yours (kit.js: data-find). line: the sentence above it; the heading over it must be about the ratings, for that is what it shows."""
    n = len(marks)
    li = "".join(f'<a class="k-{_K.get(t, "u")}{" me" if i == me else ""}" href="{u}" data-n="{esc(nm.lower())}" title="{esc(nm)}" tabindex="-1" aria-label="{esc(nm)}"></a>' for i, (t, nm, u) in enumerate(marks))
    cnt = {t: c for t in _K if (c := sum(1 for m in marks if m[0] == t))}
    big = "".join(f'<span style="flex:{c}"><b class="l-{_K[t]}">{t}</b></span>' for t, c in cnt.items()) + (f'<span style="flex:{n - sum(cnt.values())}"></span>' if n > sum(cnt.values()) else "")
    key = "".join(f'<span><i class="k-{_K[t]}"></i>{c} rated <b>{t}</b></span>' for t, c in cnt.items())
    at = f'<b class="at" style="--p:{(me + .5) / n:.4f}"><span>{_ord(me + 1)} of {n}</span></b>' if me is not None else '<b class="at" hidden><span></span></b>'
    said = line if line is not None else f"All {n} {words}, highest score at the left."
    return f'<div class="kt-strip" data-strip data-words="{words}"><p class="hd">{said}</p><div class="bar">{at}<div class="ms">{li}</div><div class="ls" aria-hidden="true">{big}</div></div><p class="kt-key">{key}</p></div>'


def find_box(label="Type your fund", hint=""):
    """the box that lights a fund in the strip() that follows it"""
    return f'<label class="kt-find"><span class="vh">{label}</span><input type="search" data-find autocomplete="off" placeholder="{esc(label)}"><output>{hint}</output></label>'


def _ord(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def scatter(rows, x, ys, y_zero="its index", groups=True, open_group=None, note=""):
    """Every fund on one chart. rows: [dict(name, url, tier, group, kind, x=14.2, y=(5.8, 2.1))]; x: (name of the axis, "%");
    ys: [("3 years", "ahead of its yardstick, points a year"), ("1 year", ...)]. Filter by group and kind, hover or tap for a
    fund, click to open it, arrow keys to walk. The figures come from the table folded above it, which is all there is
    without a script. The corners say what a place on the chart means, so nobody has to
    read the axes first. x[2], if given: the words for its two ends, else ("Calmer", "Bigger swings"). Dots past the edge of the scale are rings at the edge."""
    tr = "".join(f'<tr data-x="{r["x"]:.2f}" data-y="{"|".join("" if v is None else f"{v:.2f}" for v in r["y"])}" data-g="{esc(r.get("group", ""))}" data-k="{esc(r.get("kind", ""))}" data-t="{_K.get(r.get("tier"), "u")}">'
                 f'<th scope="row"><a href="{r["url"]}">{esc(r["name"])}</a></th><td>{r.get("tier") or ""}</td>' + "".join(f"<td>{'' if v is None else f'{v:+.1f}'.replace('-', '−')}</td>" for v in r["y"]) + f'<td>{r["x"]:.1f}</td></tr>' for r in rows)
    gs = list(dict.fromkeys(r.get("group", "") for r in rows)) if groups else []
    seg = lambda nm, opts, cur: f'<span class="kt-seg" role="group" aria-label="{nm}">' + "".join(f'<button type="button" data-{nm}="{esc(v)}" aria-pressed="{"true" if v == cur else "false"}">{t}</button>' for v, t in opts) + "</span>"
    og = open_group or (gs[0] if gs else "")
    tools = (seg("group", [(g, g) for g in gs] + [("", "All")], og) if len(gs) > 1 else "") + (seg("y", [(str(i), y[0]) for i, y in enumerate(ys)], "0") if len(ys) > 1 else "")
    if len({r.get("kind") for r in rows}) > 1:
        tools += '<label class="kt-sel"><span class="vh">Kind</span><select data-kind><option value="">Every kind</option></select></label>'
    key = "".join(f'<span><i class="k-{k}"></i>{t}</span>' for t, k in _K.items())
    tb = f'<table class="kt-tb fit"><thead><tr><th scope="col">Fund</th><th scope="col">Rating</th>{"".join(f"<th scope=col>{y[0]}</th>" for y in ys)}<th scope="col">{x[0]}</th></tr></thead><tbody>{tr}</tbody></table>'
    return (f'<div class="kt-sc" data-scatter data-xname="{esc(x[0])}" data-xunit="{esc(x[1])}" data-xends="{esc("|".join(x[2] if len(x) > 2 else ("Calmer", "Bigger swings")))}" data-ynames="{esc("|".join(y[1] for y in ys))}" data-zero="{esc(y_zero)}" data-open="{esc(og)}">'
            f'<details class="kt-more"><summary>The same funds as a table</summary><div>{tb}</div></details><div class="kt-sct">{tools}<output></output><p class="kt-key">{key}</p></div><div class="kt-scp" tabindex="0" role="application" aria-label="Chart of funds. Arrow keys move between funds, Enter opens one."></div><div class="kt-scr" aria-live="polite"></div>'
            f'{f"<p class=kt-fine>{note}</p>" if note else ""}</div>')


# ================================================================ calculators
def field(id, label, value, lo, hi, kind="money", step=None, hint="", why=""):
    """One input: type it ("25 lakh" and "2.5 cr" are understood) or slide it. kind: money, pct, years, num.
    Money slides on a curve, so small sums are not crushed at the left end; one that may be nothing has 0 at the very end.
    why: "reason for the lowest|reason for the highest", said under the box when a number outside them is typed."""
    pre, post = ("₹", "") if kind == "money" else ("", {"pct": "%", "years": "years"}.get(kind, ""))
    shown = _group(value) if kind == "money" else f"{value:g}"
    st = step or (1 if kind != "pct" else .5)
    low = lo or 1000                                        # the curve begins here; the same in kit.js
    pos = round(1000 * (math.log(value / low) / math.log(hi / low) if kind == "money" else (value - lo) / (hi - lo))) if value >= (low if kind == "money" else lo) else 0
    return (f'<div class="kt-f" data-kind="{kind}" data-lo="{lo}" data-hi="{hi}" data-step="{st}"{f" data-why={chr(34)}{esc(why)}{chr(34)}" if why else ""}><label for="{id}">{label}</label>'
            f'<span class="kt-i">{f"<i>{pre}</i>" if pre else ""}<input id="{id}" type="text" inputmode="decimal" autocomplete="off" value="{shown}">{f"<i>{post}</i>" if post else ""}</span>'
            f'<input type="range" min="0" max="1000" value="{pos}" style="--p:{pos / 10}%" aria-label="{esc(label)}, slider" tabindex="-1">{f"<small>{hint}</small>" if hint else ""}</div>')


def choice(id, label, options, cur, hint=""):
    """Two or three choices as buttons, more as a list. options: [(value, words)]"""
    if len(options) <= 3:
        b = "".join(f'<label><input type="radio" name="{id}" value="{v}"{" checked" if v == cur else ""}><span>{t}</span></label>' for v, t in options)
        return f'<fieldset class="kt-f kt-ch" data-id="{id}"><legend>{label}</legend><div>{b}</div>{f"<small>{hint}</small>" if hint else ""}</fieldset>'
    o = "".join(f'<option value="{v}"{" selected" if v == cur else ""}>{t}</option>' for v, t in options)
    return f'<div class="kt-f kt-sl"><label for="{id}">{label}</label><select id="{id}">{o}</select>{f"<small>{hint}</small>" if hint else ""}</div>'


def day(id, label, value, hint=""):
    """a date to choose. value: "2026-03-12" """
    return f'<div class="kt-f kt-sl"><label for="{id}">{label}</label><input type="date" id="{id}" value="{value}">{f"<small>{hint}</small>" if hint else ""}</div>'


def out(key, value):
    """a figure in the sentence or the working that the script rewrites. value: the worked example's own, so the page is right without a script"""
    return f'<b data-o="{key}">{value}</b>'


def calc(name, inputs, sentence, short, working="", drawing="", leaves_out="", detail="", ask=None, ask_under="inputs"):
    """The calculator. Everything fits one screen at 1280 by 900 with up to four inputs and a ledger of eight lines.
    name: its key in the script. inputs: [field(...), ...]. sentence: the answer, a sentence with out() figures in it.
    short: the answer alone, kept in view on a phone. working: a ledger(). drawing: a figure's body, or an empty
    '<div data-draw></div>' for the script. leaves_out: "tax and exit load". detail: rare inputs, folded.
    ask: (button, message) for WhatsApp with their own figures in it; the script rewrites it. ask_under: "inputs" or "answer",
    whichever column is the shorter, so that the two end together.
    The script: KT.calc("sip", function (v, el) { return {out: {...}, short: "", ask: ""} }) in the section's js."""
    a = ""
    if ask:
        a = f'<div class="kt-ask"><p data-asktext>{esc(ask[1])}</p><a href="{esc(B.wa_link(ask[1]))}" data-asklink target="_blank" rel="noopener">{ask[0]}</a></div>'
    return (f'<div class="wrap"><div class="kt-calc" data-calc="{name}"><div class="kt-left"><form class="kt-in" onsubmit="return false">{"".join(inputs)}{more("More detail", detail) if detail else ""}{f"<p class=kt-fine>Leaves out {leaves_out}.</p>" if leaves_out else ""}</form>{a if ask_under == "inputs" else ""}</div>'
            f'<div class="kt-out"><div class="kt-ans1" id="answer"><p class="kt-eg" data-eg>An example, until you put in your own figures</p><p class="kt-sent">{sentence}</p></div><div class="kt-res">{drawing}{working}</div>{a if ask_under != "inputs" else ""}</div>'
            f'<p class="vh" aria-live="polite" data-live></p><div class="kt-stick" data-stick hidden><span data-short>{short}</span><a href="#answer">See the answer</a></div></div></div>')


def _group(n):
    s = str(int(round(n)))
    return re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", s[:-3]) + "," + s[-3:] if len(s) > 3 else s


def inr(n):
    """₹ with Indian commas: ₹1,40,000"""
    return ("−" if n < 0 else "") + "₹" + _group(abs(n))


def words(n):
    """₹47.6 lakh, ₹2.1 crore"""
    a = abs(n)
    return ("−" if n < 0 else "") + "₹" + (f"{a / 1e7:.2f} crore" if a >= 1e7 else f"{a / 1e5:.2f} lakh" if a >= 1e5 else _group(a)).replace(".00", "")
