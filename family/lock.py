"""Lock a finished page behind a passphrase. The result is one HTML file that opens in any browser: the family types the
passphrase and the browser decrypts the page on their own device. Nothing is sent anywhere.

AES-256-GCM; the key comes from the passphrase by PBKDF2-SHA256 with 600,000 rounds; salt and IV are random for every file.
The page is padded before it is encrypted, so the file's size says little about how much a family holds. A lost
passphrase cannot be recovered: make the page again."""
from __future__ import annotations

import base64
import json
import os
import secrets
import unicodedata

ROUNDS = 600_000
LEAST_LENGTH = 14
PAD = 65_536


class WrongPassphrase(ValueError):
    pass


def tidy(passphrase: str) -> str:
    """the same tidying as in the browser: a phone's keyboard may add a space at the end or compose letters differently"""
    return unicodedata.normalize("NFKC", passphrase).strip()


def make_passphrase() -> str:
    """six pieces that can be read out over the phone, e.g. 'tora-mibu-...': about 75 bits, from the system's generator"""
    c, v = "bdfghjkmnprstvz", "aeiou"
    return "-".join("".join(secrets.choice(c) + secrets.choice(v) for _ in range(2)) for _ in range(6))


def _key(passphrase: str, salt: bytes, rounds: int) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=rounds).derive(tidy(passphrase).encode("utf-8"))


def seal(page: str, passphrase: str) -> dict:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if len(tidy(passphrase)) < LEAST_LENGTH:
        raise ValueError(f"The passphrase needs at least {LEAST_LENGTH} characters. Four or more unrelated words work well.")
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


SHELL = """<!doctype html><html lang="en-IN"><head>{head}<title>A private page from Aeterna Wealth</title><style>
body{margin:0;min-height:100vh;display:grid;align-items:center;background:#0B4A3C;color:#F1F6F2;font:400 18px/1.5 Archivo,Arial,"Helvetica Neue",sans-serif}
main{width:min(460px,100% - 40px);margin:0 auto;padding:40px 0 80px}
svg{width:40px;height:40px;padding:8px;background:#F6FAF7;border-radius:3px}
h1{font:400 38px/1.08 Newsreader,Georgia,"Times New Roman",serif;letter-spacing:-.025em;margin:28px 0 14px}
p{margin:0 0 14px;color:#BBD2C7}label{display:block;margin:30px 0 8px}
input{width:100%;box-sizing:border-box;height:54px;padding:0 14px;font:inherit;border:0;border-radius:3px;background:#FBFDFB;color:#10221C}
button{font:inherit;font-weight:600;border:0;border-radius:3px;height:54px;padding:0 26px;margin-top:12px;background:#F2B321;color:#10221C;cursor:pointer}
button:disabled{opacity:.6}:focus-visible{outline:3px solid #F2B321;outline-offset:3px}
.show{display:flex;gap:10px;align-items:center;margin:12px 0 4px;font-size:16px}.show input{width:20px;height:20px;accent-color:#F2B321}
#msg{min-height:3em;margin-top:18px;color:#F1F6F2}.small{font-size:14px}</style></head><body><main>
<svg viewBox="0 0 233 226" aria-hidden="true"><path d="M0 0H137V43H43V137H0Z" fill="#1C1A17"/><path d="M185 0H233V137H145V226H0V185H90V88H185Z" fill="#0B4A3C"/></svg>
<h1>This page is locked.</h1><p>It was prepared by Aeterna Wealth for one family. Type the passphrase we gave you.</p>
<noscript><p><b>This preview cannot unlock the page.</b> Save the file, then open it in a browser such as Chrome or Safari.</p></noscript>
<form id="f"><label for="p">Passphrase</label><input id="p" type="password" autocomplete="off" autocapitalize="none" autocorrect="off" spellcheck="false" required>
<label class="show"><input id="s" type="checkbox">Show what I type</label><button id="b">Open the page</button><p id="msg" role="alert"></p></form>
<p class="small">The page opens on this device. Nothing you type is sent anywhere. If the passphrase does not work, call us on +91 85959 93600.</p>
</main><script type="application/json" id="box">{box}</script><script>
(function(){var f=document.getElementById('f'),p=document.getElementById('p'),b=document.getElementById('b'),m=document.getElementById('msg'),
box=JSON.parse(document.getElementById('box').textContent);
function bytes(s){var r=atob(s),a=new Uint8Array(r.length);for(var i=0;i<r.length;i++)a[i]=r.charCodeAt(i);return a}
document.getElementById('s').onchange=function(){p.type=this.checked?'text':'password'};
f.onsubmit=async function(ev){ev.preventDefault();
if(!(window.crypto&&crypto.subtle)){m.textContent='This app cannot unlock the page. Save the file, then open it in Chrome or Safari.';return}
b.disabled=true;m.textContent='Opening. This takes a few seconds.';var html;
try{var raw=await crypto.subtle.importKey('raw',new TextEncoder().encode(p.value.normalize('NFKC').trim()),'PBKDF2',false,['deriveKey']);
var key=await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:bytes(box.salt),iterations:box.rounds},raw,{name:'AES-GCM',length:256},false,['decrypt']);
html=new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes(box.iv)},key,bytes(box.data)))}
catch(e){m.textContent='That passphrase does not open this page. Check for a missing letter or dash, and try again.';b.disabled=false;p.focus();p.select();return}
p.value='';document.open();document.write(html);document.close()}})();
</script></body></html>
"""


def lock(page: str, passphrase: str) -> str:
    """the locked file: a plain shell and the encrypted page. No name, fund or figure is outside the encryption."""
    from .render import HEAD
    return SHELL.replace("{head}", HEAD).replace("{box}", json.dumps(seal(page, passphrase)))
