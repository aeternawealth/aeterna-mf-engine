"""The shell every page shares: head tags for the typefaces, the menu bar, the footer and the closing band.
Styles are in site/shell.css. The home page (site/home_page.py) uses the same functions, so the menu cannot drift.

The bar has six labels (site/nav.py MENU); each opens a contents sheet that hangs from the bar. Below 1200px the bar itself
grows into the phone menu, with the same groups opening in place. One set of HTML serves both. Without JavaScript the labels
are plain links to each section's front page. Every entry is a page in this build (tools/link_audit.py checks). Client login
is for existing clients; "Talk to us" is the one action."""
import html
import json
from pathlib import Path

import nav
import owner_facts as OF

HERE = Path(__file__).resolve().parent
MARK = ('<svg class="mk" viewBox="0 0 233 226" aria-hidden="true"><path d="M0 0H137V43H43V137H0Z" fill="#1C1A17"/>'
        '<path d="M185 0H233V137H145V226H0V185H90V88H185Z" fill="#0B4A3C"/></svg>')   # the logo's own colours, never recoloured
# icons: Phosphor (MIT, site/fonts/LICENSE-Phosphor.txt)
_I = '<svg class="ic%s" aria-hidden="true" viewBox="0 0 256 256" fill="currentColor"><path d="%s"/></svg>'
LIST = _I % (" ol", "M224,128a8,8,0,0,1-8,8H40a8,8,0,0,1,0-16H216A8,8,0,0,1,224,128ZM40,72H216a8,8,0,0,0,0-16H40a8,8,0,0,0,0,16ZM216,184H40a8,8,0,0,0,0,16H216a8,8,0,0,0,0-16Z")
CLOSE = _I % (" cl0", "M205.66,194.34a8,8,0,0,1-11.32,11.32L128,139.31,61.66,205.66a8,8,0,0,1-11.32-11.32L116.69,128,50.34,61.66A8,8,0,0,1,61.66,50.34L128,116.69l66.34-66.35a8,8,0,0,1,11.32,11.32L139.31,128Z")
FIND = _I % ("", "M229.66,218.34l-50.07-50.06a88.11,88.11,0,1,0-11.31,11.31l50.06,50.07a8,8,0,0,0,11.32-11.32ZM40,112a72,72,0,1,1,72,72A72.08,72.08,0,0,1,40,112Z")

CLIENT_LOGIN = "https://onedigital.centricity.co.in/"
FONTS = "".join(f'<link rel="preload" href="/fonts/{n}.v1.woff2" as="font" type="font/woff2" crossorigin>' for n in ("archivo", "newsreader"))


def _face(fam, name, rng, wght, extra=""):
    return (f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{wght};{extra}font-display:swap;"
            f"src:url(/fonts/{name}.v1.woff2) format('woff2');unicode-range:{rng}}}")


_LAT = "U+0000-00FF,U+2000-206F,U+2122,U+2190-2193,U+2212,U+2215"
FONT_CSS = (_face("Archivo", "archivo", _LAT, "400 700", "font-stretch:80% 100%;") + _face("Archivo", "archivo-rupee", "U+20B9", "400 700", "font-stretch:80% 100%;")
            + _face("Newsreader", "newsreader", _LAT, "400 500") + _face("Newsreader", "newsreader-rupee", "U+20B9", "400 500"))


def head():
    """typefaces, the light-only instruction and the script flag; goes in every <head>"""
    return ('<meta name="color-scheme" content="only light"><meta name="theme-color" content="#EEF2EE">' + FONTS + "<style>" + FONT_CSS + "</style>"
            "<script>document.documentElement.classList.add('js')</script>")


def css():
    return (HERE / "shell.css").read_text(encoding="utf-8")


def _a(u):
    return f'href="{html.escape(u, quote=True)}"'


EVERY = {"do": "Everything we do", "ratings": "Every kind of fund", "tax": "All of tax", "calc": "All calculators", "know": "All of know-how", "firm": "About the firm"}


def _group(key, label, front, cols, side):
    """one label's contents: the open sheet on a desktop, a group that opens in place on a phone"""
    out = ""
    for title, w, paths in cols:
        li = "".join(f"<li><a {_a(nav.resolve(p))}><b>{'Something else' if p == '/when/' else nav.name(p)}</b><span>{nav.PAGES[p]['line']}</span></a></li>" for p in paths if nav.resolve(p))
        if li:
            out += f'<div class="mcol{" w2" if w == 2 else ""}"><p>{title}</p><ul>{li}</ul></div>'
    if side == "date":
        (d, what), = nav.next_dates(1)
        out += f'<div class="mside"><p>Next date</p><p class="mdate"><b>{d.day}<small>{d.strftime("%B")}</small></b><span>{what[0].upper() + what[1:]}.</span></p></div>'
    if side == "office":
        out += ('<div class="mside w2"><p>Reach us</p><p class="moff"><a href="tel:+918595993600">+91 85959 93600</a><span>Phone and WhatsApp, Monday to Saturday, 10 am to 7 pm</span></p>'
                '<p class="moff"><b>B-5/7, 2nd Floor, Safdarjung Enclave</b><span>Africa Avenue Marg, New Delhi 110029</span></p></div>')
    if side == "find":
        out += f'<div class="mside find1"><button type="button" data-srch>{FIND}Find your fund by name</button></div>'
    return (f'<details class="mg" id="m-{key}" name="mg"><summary><b>{label}</b><span>{nav.PAGES[front]["line"]}</span></summary>'
            f'<div class="mc">{out}</div><p class="mall"><a {_a(front)}>{EVERY[key]}</a></p></details>')


def header(wa, home=False, path=""):
    """wa: the WhatsApp address behind "Talk to us". path: the page it stands on, to mark the section and the page."""
    here = nav.section(path)
    bar = "".join(f'<a class="ml" {_a(front)} data-m="{k}"{" aria-current=true" if k == here else ""}>{t}</a>' for k, t, front, _, _ in nav.MENU)
    groups = "".join(_group(*m) for m in nav.MENU)
    if path and path != "/":
        groups = groups.replace(f'<a href="{path}">', f'<a href="{path}" aria-current="page">')
    return (f'<a class="skip" href="#main">Skip to the page</a><header class="hdr site {"home" if home else "stuck"}"><div class="in">'
            f'<a class="brand" href="/" aria-label="Aeterna Wealth home">{MARK}<b>Aeterna Wealth</b></a><nav aria-label="Main">{bar}</nav>'
            f'<button class="sb" type="button" data-srch aria-label="Search pages and funds">{FIND}</button>'
            f'<a class="lg" {_a(CLIENT_LOGIN)} target="_blank" rel="noopener">Client login</a>'
            f'<a class="talk" {_a(wa)} target="_blank" rel="noopener">Talk to us</a>'
            f'<button class="mbtn" type="button" aria-expanded="false" aria-controls="menu" aria-label="Menu">{LIST}{CLOSE}</button></div>'
            f'<div class="menu" id="menu"><button class="mfind" type="button" data-srch>{FIND}Find a page or a fund</button><a class="mhelp" href="/when/someone-has-died/">Someone in the family has died</a><div class="mgs">{groups}</div>'
            f'<div class="mfoot"><a class="m1" {_a(wa)} target="_blank" rel="noopener">WhatsApp</a><a href="tel:+918595993600">Call</a><a {_a(CLIENT_LOGIN)} target="_blank" rel="noopener">Client login</a></div></div></header><div class="dim"></div>')


def js():
    return (HERE / "shell.js").read_text(encoding="utf-8")


def footer(org, social=()):
    e = html.escape
    name = lambda u: "LinkedIn" if "linkedin" in u else "Instagram" if "instagram" in u else "X" if "x.com" in u else "YouTube" if "youtube" in u else u
    soc = "".join(f'<a href="{e(u)}" target="_blank" rel="noopener me">{name(u)}</a>' for u in social)
    cols, seen = "", ({m[2] for m in nav.MENU} - {"/about/"}) | {"/disclosures/"}
    for key, label, front, groups, _ in nav.MENU:
        # the first of each group in turn, up to eight, then the front page that lists the rest: the menu holds every one
        mine = [p for i in range(9) for _, _, ps in groups for p in ps[i:i + 1] if nav.resolve(p) and p not in seen]
        few = mine if len(mine) < 10 else mine[:8]
        seen |= set(few)
        li = "".join(f'<li><a href="{nav.resolve(p)}">{"All PMS ratings" if p == "/pms/" else nav.name(p) + (" PMS" if p.startswith("/pms/") else "")}</a></li>' for _, _, ps in groups for p in ps if p in few)
        if len(few) < len(mine):
            li += f'<li class="evr"><a href="{front}">{EVERY[key]}</a></li>'
        cols += f'<div><h2><a href="{front}">{label}</a></h2><ul>{li}</ul></div>'
    phone, tel = org["phone"].replace("-", " "), org["phone"].replace("-", "")
    who = OF.line("CIN {}.", OF.CIN) + " " + OF.line("Registered office: {}.", OF.REGISTERED_OFFICE)
    who += " " + OF.line("Queries and grievances: {}, {}, {}.", OF.GRIEVANCE_NAME, OF.GRIEVANCE_PHONE or phone, OF.GRIEVANCE_EMAIL or org["email"])
    who += " " + OF.line("Registered with APMI as a distributor of portfolio management services, {}.", OF.APRN)
    legal = " ".join(f'<a href="{p}">{nav.name(p)}</a>' for p in ("/disclosures/", "/grievances/", "/privacy/", "/terms/") if nav.resolve(p))
    return (f'<footer class="ft site"><div class="in"><div class="co"><p class="nm">{e(org["name"])}<span>AMFI-registered Mutual Fund Distributor, {e(org["arn"])}</span></p>'
            f'<address>{e(org["street"]).replace(", Africa", ",<br>Africa")},<br>{e(org["city"])} {e(org["pin"])}</address><p class="ways"><a href="tel:{e(tel)}">{e(phone)}</a><a href="mailto:{e(org["email"])}">{e(org["email"])}</a></p>'
            f'<p class="soc">{soc}</p></div><div class="cols">{cols}</div>'
            f'<div class="legal"><p class="risk">Mutual Fund investments are subject to market risks, read all scheme related documents carefully.</p>'
            f'<p>We distribute Regular plans and earn commission from fund houses, included in the scheme’s expense ratio. Ratings describe a past record and are not a forecast or a recommendation.</p>'
            + (f"<p>{' '.join(who.split())}</p>" if who.strip() else "") + f'<p class="lgl">{legal}</p></div></div></footer>')


def band(title, text, wa, label, msg="", more=""):
    """the closing band. msg: the WhatsApp message, shown as the reader will send it. more: a second link, as HTML."""
    m = f'<div class="msg"><p data-wa-text>{html.escape(msg)}</p></div>' if msg else ""
    return (f'<section class="ask-band" aria-label="Talk to us"><div class="in"><div><h2>{title}</h2><p>{text}</p></div>'
            f'<div class="say">{m}<div class="go"><a data-wa {_a(wa)} target="_blank" rel="noopener">{label}</a>{more}</div><p class="how">Opens WhatsApp with these words. Change them, then send.</p></div></div></section>')
