"""Lock a finished page behind a passphrase, in two forms.

- pdf(): the main one. A password-protected PDF (AES-256, revision 6) that ordinary phone and computer PDF readers open.
- lock(): one HTML file for any browser. The family types the passphrase and the browser decrypts the page on their own
  device. AES-256-GCM; the key comes from the passphrase by PBKDF2-SHA256 with 600,000 rounds; salt and IV are random for
  every file. The page is padded first, so the file's size says little about how much a family holds.

Nothing is sent anywhere. A lost passphrase cannot be recovered: make the page again. The PDF format turns the passphrase
into a key with far less work than the HTML does, so the passphrase itself is made strong enough for both: five words."""
from __future__ import annotations

import base64
import io
import json
import os
import re
import secrets
import unicodedata
from functools import lru_cache
from pathlib import Path

ROUNDS = 600_000
WORDS = 5                 # five of 7,776 words, kept to 32 characters: 59.8 bits. Four would be at most 51.7, short of the 60 we want
LONGEST = 32              # some PDF readers look at no more than this many characters
LEAST_WORDS = 4           # in a passphrase the family chooses itself
PAD = 65_536
_WEAK = set("password passphrase passcode aeterna wealth family login welcome letmein qwerty secret admin india money bank mutual fund one two three four five six "
            "seven eight nine ten zero abc abcd test sample hello open this page the and correct horse battery staple".split())


class WrongPassphrase(ValueError):
    pass


def spaced(passphrase: str) -> str:
    """lower case, one space between words. Dashes count as spaces"""
    return " ".join(re.sub(r"[\s\-\u2010-\u2015]+", " ", unicodedata.normalize("NFKC", passphrase).lower()).split())


def tidy(passphrase: str) -> str:
    """what is really used: capitals, spaces and dashes do not matter. The browser does the same tidying"""
    return spaced(passphrase).replace(" ", "")


@lru_cache(maxsize=1)
def word_list() -> tuple:
    """the EFF's long list of 7,776 easy words"""
    return tuple((Path(__file__).with_name("words.txt")).read_text(encoding="ascii").split())


def make_passphrase() -> str:
    """plain words that can be read out over the phone, chosen by the system's generator"""
    while True:
        got = " ".join(secrets.choice(word_list()) for _ in range(WORDS))
        if "-" not in got and len(got) <= LONGEST and weakness(got) is None:
            return got


def weakness(passphrase: str, known=()) -> str | None:
    """why a chosen passphrase will not do, or None. `known`: words from the family's own file (names, places)"""
    ws = spaced(passphrase).split()
    known = {w for k in known for w in re.findall(r"\w+", str(k).lower()) if len(w) > 2}
    good = {w for w in ws if len(w) >= 3 and not re.search(r"\d", w) and len(set(w)) > 2 and w not in _WEAK and w not in known}
    if len(good) >= LEAST_WORDS and len(tidy(passphrase)) >= 16:
        return None
    if set(ws) & known:
        return "It uses a name or word from the family's own file. Someone who knows them would try that first."
    return f"It is too easy to guess. Use at least {LEAST_WORDS} different, unrelated words, or leave it empty and we make one."


def _key(passphrase: str, salt: bytes, rounds: int) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=rounds).derive(tidy(passphrase).encode("utf-8"))


def seal(page: str, passphrase: str) -> dict:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if why := weakness(passphrase):
        raise ValueError(why)
    data = page.encode("utf-8")
    data += b" " * (-len(data) % PAD)
    salt, iv = os.urandom(16), os.urandom(12)
    b = lambda x: base64.b64encode(x).decode("ascii")
    return {"v": 1, "rounds": ROUNDS, "salt": b(salt), "iv": b(iv), "data": b(AESGCM(_key(passphrase, salt, ROUNDS)).encrypt(iv, data, None))}


def unseal(box: dict, passphrase: str) -> str:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    d = base64.b64decode
    try:
        return AESGCM(_key(passphrase, d(box["salt"]), box["rounds"])).decrypt(d(box["iv"]), d(box["data"]), None).decode("utf-8").rstrip(" ")
    except InvalidTag:
        raise WrongPassphrase("That passphrase does not open this page.") from None


SHELL = r"""<!doctype html><html lang="en-IN"><head>{head}<title>A private page from Aeterna Wealth</title><style>
body{margin:0;min-height:100vh;display:grid;align-items:center;background:#0B4A3C;color:#F1F6F2;font:400 18px/1.5 Archivo,Arial,"Helvetica Neue",sans-serif}
main{width:min(460px,100% - 40px);margin:0 auto;padding:40px 0 80px}
svg{width:40px;height:40px;padding:8px;background:#F6FAF7;border-radius:3px}
h1{font:400 38px/1.08 Newsreader,Georgia,"Times New Roman",serif;letter-spacing:-.025em;margin:28px 0 14px}
p{margin:0 0 14px;color:#BBD2C7}label{display:block;margin:30px 0 8px}
input{width:100%;box-sizing:border-box;height:54px;padding:0 14px;font:inherit;border:0;border-radius:3px;background:#FBFDFB;color:#10221C}
button{font:inherit;font-weight:600;border:0;border-radius:3px;height:54px;padding:0 26px;margin-top:12px;background:#F2B321;color:#10221C;cursor:pointer}
button:disabled{opacity:.6}:focus-visible{outline:3px solid #F2B321;outline-offset:3px}
.show{display:flex;gap:10px;align-items:center;margin:12px 0 4px;font-size:16px}.show input{width:20px;height:20px;accent-color:#F2B321}
#msg{min-height:3em;margin-top:18px;color:#F1F6F2}.small{font-size:16px}</style></head><body><main>
<svg viewBox="0 0 233 226" aria-hidden="true"><path d="M0 0H137V43H43V137H0Z" fill="#1C1A17"/><path d="M185 0H233V137H145V226H0V185H90V88H185Z" fill="#0B4A3C"/></svg>
<h1>This page is locked.</h1><p>It was prepared by Aeterna Wealth for one family. Type the words we gave you.</p>
<noscript><p><b>This preview cannot unlock the page.</b> Save the file, then open it in a browser such as Chrome or Safari.</p></noscript>
<form id="f"><label for="p">Passphrase. Capitals and spaces do not matter.</label><input id="p" type="text" autocomplete="off" autocapitalize="none" autocorrect="off" spellcheck="false" required>
<label class="show"><input id="s" type="checkbox">Hide what I type</label><button id="b">Open the page</button><p id="msg" role="alert"></p></form>
<p class="small">The page opens on this device. Nothing you type is sent anywhere. If the passphrase does not work, call us on +91 85959 93600.</p>
</main><script type="application/json" id="box">{box}</script><script>
(function(){var f=document.getElementById('f'),p=document.getElementById('p'),b=document.getElementById('b'),m=document.getElementById('msg'),
box=JSON.parse(document.getElementById('box').textContent);
function bytes(s){var r=atob(s),a=new Uint8Array(r.length);for(var i=0;i<r.length;i++)a[i]=r.charCodeAt(i);return a}
document.getElementById('s').onchange=function(){p.type=this.checked?'password':'text'};
f.onsubmit=async function(ev){ev.preventDefault();
if(!(window.crypto&&crypto.subtle)){m.textContent='This app cannot unlock the page. Save the file, then open it in Chrome or Safari.';return}
b.disabled=true;m.textContent='Opening. This takes a few seconds.';var html;
try{var raw=await crypto.subtle.importKey('raw',new TextEncoder().encode(p.value.normalize('NFKC').toLowerCase().replace(/[\s\-\u2010-\u2015]+/g,'')),'PBKDF2',false,['deriveKey']);
var key=await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:bytes(box.salt),iterations:box.rounds},raw,{name:'AES-GCM',length:256},false,['decrypt']);
html=new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes(box.iv)},key,bytes(box.data)))}
catch(e){m.textContent='That passphrase does not open this page. Check the spelling of each word, and try again.';b.disabled=false;p.focus();p.select();return}
p.value='';document.open();document.write(html);document.close()}})();
</script></body></html>
"""


def lock(page: str, passphrase: str) -> str:
    """the locked file: a plain shell and the encrypted page. No name, fund or figure is outside the encryption."""
    from .render import HEAD
    return SHELL.replace("{head}", HEAD).replace("{box}", json.dumps(seal(page, passphrase)))


# ------------------------------------------------------------------ the PDF
class NoBrowser(RuntimeError):
    pass


def print_pdf(page: str) -> bytes:
    """the page printed to A4 by Chromium. It is handed over in memory and nothing unlocked is written to disk; every
    request to the outside is refused"""
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        raise NoBrowser("The PDF needs Playwright and Chromium: pip install playwright, then playwright install chromium.") from None
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Error:
            try:
                browser = pw.chromium.launch(channel="chrome")
            except Error:
                raise NoBrowser("No Chromium was found for the PDF. Run: playwright install chromium") from None
        try:
            tab = browser.new_page()
            tab.route(re.compile(r"^(?!data:)"), lambda r: r.abort())
            tab.set_content(page, wait_until="load")
            tab.evaluate("document.fonts.ready.then(() => 0)")
            return tab.pdf(prefer_css_page_size=True, print_background=True)
        finally:
            browser.close()


def encrypt_pdf(raw: bytes, passphrase: str) -> bytes:
    """A PDF reader wants the passphrase exactly as set, so two spellings are set: with single spaces and with none, both in
    small letters"""
    from pypdf import PdfReader, PdfWriter
    if why := weakness(passphrase):
        raise ValueError(why)
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(raw)))
    w.pdf_header = "%PDF-1.7"                # Chromium's file goes through as 1.3, too old to announce this encryption
    w.metadata = {"/Title": "A private page from Aeterna Wealth"}
    w.encrypt(user_password=spaced(passphrase), owner_password=tidy(passphrase), algorithm="AES-256")
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()
