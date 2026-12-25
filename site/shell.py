"""The shell every page shares: head tags for the typefaces, the menu bar, the footer and the closing band.
Styles are in site/shell.css. The home page (site/home_page.py) uses the same functions, so the menu cannot drift.

The menu answers what a visitor comes to ask: what you do, which funds are good, which PMS, my tax, explain this to me,
who are you. Every entry is a real, indexable page (tools/link_audit.py checks). Client login is for existing clients;
"Talk to us" is the one action."""
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MARK = ('<svg class="mk" viewBox="0 0 233 226" aria-hidden="true"><path d="M0 0H137V43H43V137H0Z" fill="#1C1A17"/>'
        '<path d="M185 0H233V137H145V226H0V185H90V88H185Z" fill="#0B4A3C"/></svg>')   # the logo's own colours, never recoloured
# icons: Phosphor (MIT, site/fonts/LICENSE-Phosphor.txt)
_I = '<svg class="ic%s" aria-hidden="true" viewBox="0 0 256 256" fill="currentColor"><path d="%s"/></svg>'
LIST = _I % (" ol", "M224,128a8,8,0,0,1-8,8H40a8,8,0,0,1,0-16H216A8,8,0,0,1,224,128ZM40,72H216a8,8,0,0,0,0-16H40a8,8,0,0,0,0,16ZM216,184H40a8,8,0,0,0,0,16H216a8,8,0,0,0,0-16Z")
CLOSE = _I % (" cl0", "M205.66,194.34a8,8,0,0,1-11.32,11.32L128,139.31,61.66,205.66a8,8,0,0,1-11.32-11.32L116.69,128,50.34,61.66A8,8,0,0,1,61.66,50.34L128,116.69l66.34-66.35a8,8,0,0,1,11.32,11.32L139.31,128Z")
FIND = _I % ("", "M229.66,218.34l-50.07-50.06a88.11,88.11,0,1,0-11.31,11.31l50.06,50.07a8,8,0,0,0,11.32-11.32ZM40,112a72,72,0,1,1,72,72A72.08,72.08,0,0,1,40,112Z")

# address, name, one line for the phone menu, in the desktop bar
MENU = (("/invest/", "What we do", "Mutual funds, PMS, AIFs, bonds", True),
        ("/mutual-funds/", "Fund ratings", "Every equity, hybrid and debt fund", True),
        ("/pms/", "PMS research", "Portfolio managers, after their fees", True),
        ("/invest/portfolio-review/", "Your review", "What a family gets in writing", False),
        ("/income-tax/", "Tax", "Income tax and capital gains, in plain words", True),
        ("/calculators/", "Calculators", "SIP, goals, monthly income, tax", False),
        ("/learn/", "Guides", "The questions we are asked most", True),
        ("/about/", "About us", "Who we are and how we are paid", True))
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


def header(wa, home=False):
    """wa: the WhatsApp address behind "Talk to us"."""
    a = lambda u: f'href="{html.escape(u, quote=True)}"'
    nav = "".join(f"<a {a(u)}>{t}</a>" for u, t, _, bar in MENU if bar)
    big = "".join(f"<li><a {a(u)}><b>{t}</b><span>{s}</span></a></li>" for u, t, s, _ in MENU)
    return (f'<a class="skip" href="#main">Skip to the page</a><header class="hdr site {"home" if home else "stuck"}"><div class="in">'
            f'<a class="brand" href="/" aria-label="Aeterna Wealth home">{MARK}<b>Aeterna Wealth</b></a><nav aria-label="Main">{nav}</nav>'
            f'<button class="sb" type="button" data-srch aria-label="Search funds and pages">{FIND}</button>'
            f'<a class="lg" {a(CLIENT_LOGIN)} target="_blank" rel="noopener">Client login</a>'
            f'<a class="talk" {a(wa)} target="_blank" rel="noopener">Talk to us</a>'
            f'<button class="mbtn" type="button" aria-expanded="false" aria-controls="menu" aria-label="Menu">{LIST}{CLOSE}</button></div>'
            f'<div class="menu" id="menu"><ul>{big}</ul><a class="mlogin" {a(CLIENT_LOGIN)} target="_blank" rel="noopener">Client login</a></div></header>')


JS = """<script>(function(){
var h=document.querySelector(".hdr"),s=document.getElementById("story"),b=h.querySelector(".mbtn"),m=document.getElementById("menu"),on=!s;
function open(v){h.classList.toggle("open",v);b.setAttribute("aria-expanded",v);b.setAttribute("aria-label",v?"Close menu":"Menu")}
if(s){var f=function(){var v=s.getBoundingClientRect().bottom<=90;if(v===on){if(!on&&scrollY>120)open(false);return}on=v;open(false);h.classList.toggle("stuck",v)};
addEventListener("scroll",f,{passive:true});addEventListener("resize",f);f()}
b.addEventListener("click",function(){open(!h.classList.contains("open"))});
document.addEventListener("click",function(e){if(!h.contains(e.target))open(false)});
document.addEventListener("keydown",function(e){if(e.key==="Escape"&&h.classList.contains("open")){open(false);b.focus()}
if(e.key==="/"&&!/input|textarea|select/i.test((document.activeElement||{}).tagName||"")){e.preventDefault();find()}});
function find(){open(false);if(window.aeSearch)window.aeSearch()}
[].forEach.call(document.querySelectorAll("[data-srch]"),function(x){x.addEventListener("click",find)});
[].forEach.call(h.querySelectorAll("nav a"),function(a){if(location.pathname.indexOf(a.getAttribute("href"))===0)a.setAttribute("aria-current","page")});
})();</script>"""

FOOT = (("Funds", (("/mutual-funds/", "Fund ratings"), ("/mutual-funds/large-cap/", "Large cap"), ("/mutual-funds/flexi-cap/", "Flexi cap"), ("/mutual-funds/mid-cap/", "Mid cap"), ("/mutual-funds/small-cap/", "Small cap"),
                   ("/mutual-funds/elss/", "Tax saver (ELSS)"), ("/mutual-funds/aggressive-hybrid/", "Hybrid"), ("/mutual-funds/corporate-bond/", "Corporate bond"), ("/mutual-funds/liquid/", "Liquid"))),
        ("More to invest in", (("/pms/", "PMS research"), ("/aif/", "AIFs"), ("/invest/bonds/", "Bonds"), ("/invest/", "What we do"), ("/method/", "How we rate"), ("/learn/", "Guides"))),
        ("Tax and calculators", (("/income-tax/", "Tax"), ("/income-tax/calculator/", "Income tax calculator"), ("/income-tax/advance-tax-calculator/", "Advance tax calculator"), ("/calculators/capital-gains-tax/", "Capital gains tax"),
                                 ("/calculators/sip/", "SIP calculator"), ("/calculators/goal/", "Goal calculator"), ("/calculators/swp/", "Monthly income (SWP)"))),
        ("The firm", (("/about/", "About us"), ("/invest/portfolio-review/", "Your review"), ("/contact/", "Contact"), ("/disclosures/", "Disclosures"), ("/editorial-policy/", "Sources and corrections"),
                      ("/grievances/", "Grievances"), ("/privacy/", "Privacy"), ("/terms/", "Terms"))))


def footer(org, social=()):
    e = html.escape
    name = lambda u: "LinkedIn" if "linkedin" in u else "Instagram" if "instagram" in u else "X" if "x.com" in u else "YouTube" if "youtube" in u else u
    soc = " &nbsp; ".join(f'<a href="{e(u)}" target="_blank" rel="noopener me">{name(u)}</a>' for u in social)
    cols = "".join(f'<div><h2>{h}</h2><ul>{"".join(f"""<li><a href="{u}">{t}</a></li>""" for u, t in ls)}</ul></div>' for h, ls in FOOT)
    phone = org["phone"].replace("-", " ")
    return (f'<footer class="ft site"><div class="in"><div class="cols"><div class="co"><p class="nm">Aeterna Wealth</p><address>{e(org["street"])},<br>{e(org["city"])} {e(org["pin"])}<br>'
            f'<a href="tel:{e(org["phone"].replace("-", ""))}">{e(phone)}</a><br><a href="mailto:{e(org["email"])}">{e(org["email"])}</a>{f"<br>{soc}" if soc else ""}</address></div>{cols}</div>'
            f'<div class="legal"><p>{e(org["name"])} is an AMFI-registered Mutual Fund Distributor, {e(org["arn"])}. We earn commission from fund houses on Regular plans, included in the expense ratio; there is no separate fee. '
            'Ratings describe a fund’s past record and are not a forecast or a recommendation.</p>'
            '<p>Mutual fund investments are subject to market risks; read all scheme-related documents carefully.</p></div></div></footer>')


def band(title, text, wa, label, more=None):
    m = f'<a href="{more[0]}">{more[1]}</a>' if more else ""
    return (f'<section class="ask-band" aria-label="Talk to us"><div class="in"><div><h2>{title}</h2><p>{text}</p></div>'
            f'<div class="go"><a href="{html.escape(wa, quote=True)}" target="_blank" rel="noopener">{label}</a>{m}</div></div></section>')
