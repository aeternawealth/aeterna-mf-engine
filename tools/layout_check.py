"""Opens the built pages in a real browser: says what a script can find wrong, and saves pictures a person can read.

    python tools/layout_check.py                        every hand-made page and a sample of the template pages, 1280, 768 and 390 wide
    python tools/layout_check.py --only /when/ /kit/    only addresses that start with these
    python tools/layout_check.py --shots DIR            also saves each page at 1440, 768 and 390, cut into screens (three phone screens to a picture)
    python tools/layout_check.py --base http://localhost:8765    a site already being served, in place of site/dist

A clean run is where looking starts, not where it ends: .claude/skills/design-review/SKILL.md is the test a page has to pass.

Flags, per page and width:
  overlap      two pieces of text, in the page or in a drawing, printed over each other
  svg-clipped  words of a drawing that run out of it
  small-text   text drawn under 14px (a drawing's text counts at the size it is really shown)
  contrast     text under 4.5 to 1 against what is behind it (3 to 1 when it is large)
  tap-size     on a phone, something to press that is under 44px high and has no room around it (links inside a sentence are exempt)
  half-empty   two columns where one ends and leaves more than 320px of nothing beside the other
  off-line     a second column that starts on none of the shared lines (a third, the middle, two thirds: --col and --half, site/pages.css)
  short-table  a table that stops well before the edge of its column, with nothing beside it
  gap          more than 175px down the page with nothing in it
  widow        a heading whose last line is one short word
  broken       a picture or a typeface that did not load, a script error, or "undefined", "NaN", "None" in the text
  wide-table   a table wider than the box it is in, at any width (a ledger of four columns on a phone)
  off-screen   an element that runs past the right edge of the screen (outside scroll boxes)
  ragged-left  a heading, paragraph or card whose left edge is off the column its siblings share
  clipped      a heading, button, label or link whose text is cut off
  cramped      a table cell squeezed under 44px wide on desktop
  cell-display a table cell that is no longer a table cell (a class with its own display), so its column has come apart;
               rows that are deliberately restacked on a phone (the row is not a table row either) are exempt
  phone-scroll a chart or table that needs sideways scrolling on a phone (390px); section menus are exempt
Exit code 1 if anything is flagged.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "site" / "dist"


def pages(only=()):
    """Every hand-made page, read from the build itself so that none can be forgotten, and the template pages most likely to
    break: the longest and shortest names, the fullest and the emptiest, and one from every fifth category and firm."""
    built = sorted("/" + str(p.parent.relative_to(DIST)).strip(".") + "/" for p in DIST.rglob("index.html"))
    built = [u.replace("//", "/") for u in built]
    size = {u: (DIST / u.strip("/") / "index.html").stat().st_size for u in built}
    template = lambda u: u.count("/") > 3 and u.startswith(("/mutual-funds/", "/pms/"))
    out = [u for u in built if not template(u) and size[u] > 3000]     # not redirect stubs
    for top in ("/mutual-funds/", "/pms/"):
        T = [u for u in built if template(u) and u.startswith(top)]
        for key in (lambda u: len(u.split("/")[-2]), size.get):
            o = sorted(T, key=key)
            out += o[:2] + o[-2:]
        first = {}
        for u in T:
            first.setdefault(u.split("/")[2], u)
        out += list(first.values())[::5]
    return [u for u in dict.fromkeys(out) if not only or any(u.startswith(o) and (o != "/" or u == "/") for o in only)]


JS = r"""async () => {
  for (let y = 0; y < document.body.scrollHeight; y += 400) { scrollTo(0, y); await new Promise(r => setTimeout(r, 30)); }
  scrollTo(0, 0); await new Promise(r => setTimeout(r, 900));
  document.querySelectorAll('.sr').forEach(e => e.classList.add('in'));
  const W = innerWidth, out = [], seen = new Set();
  const say = (k, e, x) => { const t = (e.innerText || e.getAttribute('aria-label') || e.tagName).trim().replace(/\s+/g, ' ').slice(0, 60); const key = k + t; if (!seen.has(key)) { seen.add(key); out.push([k, t, x]); } };
  const vis = e => { const s = getComputedStyle(e); return s.display !== 'none' && s.visibility !== 'hidden' && e.checkVisibility() && e.getBoundingClientRect().width > 0; };
  const inScroll = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const s = getComputedStyle(p); if (/(auto|scroll|hidden)/.test(s.overflowX)) return true; } return false; };
  const main = document.querySelector('main') || document.body;
  for (const t of main.querySelectorAll('table')) { if (!vis(t) || inScroll(t)) continue; const p = t.parentElement, b = p.getBoundingClientRect(), s = getComputedStyle(p), edge = b.right - parseFloat(s.paddingRight) - parseFloat(s.borderRightWidth); let r = t.getBoundingClientRect().right; for (const c of t.querySelectorAll('td,th')) if (vis(c)) r = Math.max(r, c.getBoundingClientRect().right); if (r > edge + 3) say('wide-table', t.querySelector('th') || t, `${Math.round(r - edge)}px past its box`); }
  if (W > 1000) for (const t of main.querySelectorAll('.tablewrap')) if (vis(t) && t.scrollWidth > t.clientWidth + 2) say('wide-table', t.querySelector('th') || t, `${t.scrollWidth}px in ${t.clientWidth}px`);
  for (const e of main.querySelectorAll('*')) { if (!vis(e) || inScroll(e) || e.closest('.wa-float,svg')) continue; const r = e.getBoundingClientRect(); if (r.right > W + 1 && r.width < W * 3) say('off-screen', e, `right edge ${Math.round(r.right)}px`); }
  for (const e of main.querySelectorAll('h1,h2,h3,.act,button,summary,th')) { if (!vis(e)) continue; const s = getComputedStyle(e); if (s.overflow !== 'visible' || s.textOverflow === 'ellipsis') { if (e.scrollWidth > e.clientWidth + 2 && !/ellipsis/.test(s.textOverflow)) say('clipped', e, `${e.scrollWidth} > ${e.clientWidth}`); } }
  for (const w of main.querySelectorAll('.wrap, .rs-b, .rs-h, .tx, .stack, section > div')) {
    const ws = getComputedStyle(w); if (/(flex|grid)/.test(ws.display)) continue;
    const kids = [...w.children].filter(k => vis(k) && !/^(SCRIPT|STYLE|NAV|BR|SPAN|A|B|I|EM|SMALL|SVG)$/i.test(k.tagName) && getComputedStyle(k).position === 'static' && getComputedStyle(k).float === 'none');
    if (kids.length < 2) continue;
    const L = w.getBoundingClientRect().left + parseFloat(ws.paddingLeft) + parseFloat(ws.borderLeftWidth);
    for (const k of kids) { const s = getComputedStyle(k); if (s.textAlign === 'center' || s.marginLeft === 'auto' || /inline/.test(s.display) || k.tagName === 'LI' || k.matches('.paper')) continue; const d = k.getBoundingClientRect().left - L; if (Math.abs(d) > 1.5 && Math.abs(d) < 60) say('ragged-left', k, `${Math.round(d)}px off the column`); }
  }
  if (W < 500) for (const e of main.querySelectorAll('*')) { if (!vis(e) || e.closest('nav')) continue; const s = getComputedStyle(e); if (/(auto|scroll)/.test(s.overflowX) && e.scrollWidth > e.clientWidth + 4 && (e.querySelector('table,svg'))) say('phone-scroll', e.querySelector('th,caption') || e, `${e.scrollWidth}px in ${e.clientWidth}px`); }
  if (W > 1000) for (const td of main.querySelectorAll('td')) { if (!vis(td) || !td.innerText.trim()) continue; const r = td.getBoundingClientRect(); if (r.width < 44 && td.innerText.trim().length > 4) say('cramped', td, `${Math.round(r.width)}px`); }
  for (const c of document.querySelectorAll('main td, main th')) { if (!vis(c)) continue; const row = c.parentElement; if (getComputedStyle(row).display !== 'table-row') continue; const d = getComputedStyle(c).display; if (d !== 'table-cell') say('cell-display', c, `${d}, class "${c.className}"`); }
  for (const g of document.querySelectorAll('main thead, main tbody')) { if (!vis(g)) continue; const d = getComputedStyle(g).display, t = getComputedStyle(g.closest('table')).display; if (t === 'table' && !/^table-/.test(d)) say('cell-display', g, `${g.tagName} is ${d}`); if (t !== 'table' && getComputedStyle(g.querySelector('tr') || g).display === 'table-row') say('cell-display', g, `table is ${t}`); }
  // ---- text over text, text out of its drawing, too small, too faint
  const texts = [], tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), px = v => parseFloat(v) || 0;
  const seen2 = e => { for (let p = e; p; p = p.parentElement) { const s = getComputedStyle(p); if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity < .1 || s.position === 'fixed' || s.clipPath !== 'none' && p.getBoundingClientRect().width < 3 || p.matches('.menu,.vh,.palette,.hdr,[aria-hidden=true]:not(svg)')) return false; } return e.checkVisibility(); };   // a fold that the wide page lays open counts as open
  while (tw.nextNode()) { const n = tw.currentNode, e = n.parentElement; if (!n.data.trim() || /^(SCRIPT|STYLE|NOSCRIPT|OPTION|TITLE)$/.test(e.tagName) || !seen2(e)) continue; const g = document.createRange(); g.selectNodeContents(n); for (const r of g.getClientRects()) if (r.width > 1 && r.height > 1) texts.push([e, r, n.data.trim()]); }
  const rgb = c => { const m = c.match(/[\d.]+/g); return m ? m.map(Number) : [0, 0, 0, 0]; }, lum = c => { const f = c.slice(0, 3).map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
  const back = e => { for (let p = e; p; p = p.parentElement) { const s = getComputedStyle(p); if (s.backgroundImage !== 'none') return null; const c = rgb(s.backgroundColor); if (c.length === 3 || c[3] > .95) return c; if (c[3] > .05) return null; } return [255, 255, 255]; };
  for (const e of new Set(texts.map(t => t[0]))) {
    const s = getComputedStyle(e), svg = e.closest('svg'), k = svg && e.getScreenCTM ? e.getScreenCTM().a : 1, size = px(s.fontSize) * k, t = e.textContent.trim().slice(0, 40);
    if (size < 13.6 && t.length > 1) say('small-text', e, `"${t}" ${size.toFixed(1)}px`);
    if (svg) continue; const bg = back(e); if (!bg) continue; const fg = rgb(s.color); if (fg.length > 3 && fg[3] < .95) continue;
    const a = lum(fg), b = lum(bg), c = (Math.max(a, b) + .05) / (Math.min(a, b) + .05), big = size >= 24 || size >= 18.6 && +s.fontWeight >= 640;
    if (c < (big ? 3 : 4.5) - .05) say('contrast', e, `${c.toFixed(1)} to 1`);
  }
  const cell = new Map(), hit = new Set();
  texts.forEach((t, i) => { const r = t[1]; for (let y = Math.floor((r.top + scrollY) / 60); y <= Math.floor((r.bottom + scrollY) / 60); y++) { if (!cell.has(y)) cell.set(y, []); cell.get(y).push(i); } });
  for (const L of cell.values()) for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) {
    const [e, r, a] = texts[L[i]], [f, q, b] = texts[L[j]]; if (e === f || hit.has(a + b)) continue;
    const pad = e.closest('svg') ? .22 : .16, dx = Math.min(r.right, q.right) - Math.max(r.left, q.left), dy = Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top), h = Math.min(r.height, q.height);
    if (dx > 3 && dy > 2 * pad * h + 1) { hit.add(a + b); out.push(['overlap', a.slice(0, 34), `over "${b.slice(0, 34)}"`]); }
  }
  for (const [e, r, t] of texts) { const v = e.closest('svg'); if (!v) continue; const b = v.getBoundingClientRect(); if (r.left < b.left - 3 || r.right > b.right + 3 || r.top < b.top - 4 || r.bottom > b.bottom + 4) say('svg-clipped', e, `"${t.slice(0, 40)}"`); }
  // ---- things to press
  if (W < 500) for (const e of document.querySelectorAll('main a[href], main button, main input:not([type=range]), main select, main summary, .ask-band a, .ft a')) {
    if (!vis(e) || !seen2(e)) continue; const r = e.getBoundingClientRect(); if (r.height >= 43 || r.height < 2 || e.matches('[tabindex="-1"], .kt-ref')) continue;
    const own = e.innerText || '', inline = getComputedStyle(e).display === 'inline' && e.parentElement.innerText.trim().length > own.trim().length + 3; if (inline) continue;
    if (e.closest('label') && e.closest('label').getBoundingClientRect().height >= 42) continue;
    scrollTo({ top: r.top + scrollY - 400, behavior: 'instant' }); const q = e.getBoundingClientRect(), x = q.left + Math.min(q.width / 2, 60), m = (q.top + q.bottom) / 2;
    const free = y => { const z = document.elementFromPoint(x, y), o = z && z.closest('a,button,input,select,summary'); return !o || o === e || e.contains(o); };
    if (r.height < 24 || !(free(m - 21) && free(m + 21))) say('tap-size', e, `${Math.round(r.width)} x ${Math.round(r.height)}px`);
  }
  // ---- side by side, but the first lines are not level: neither the tops of the capitals, nor the lines they stand on, nor the edge of a card or the line it hangs from
  if (W > 1000) for (const g of main.querySelectorAll('*')) {
    const s = getComputedStyle(g); if (!/grid|flex/.test(s.display) || !vis(g) || /center|baseline/.test(s.alignItems) || g.closest('svg,button,a,form,label,table,dl,.stage,.kt-mar')) continue;
    const K = [...g.children].filter(k => vis(k) && k.offsetWidth > 150 && k.offsetHeight > 24 && !k.matches('.kt-mar') && !/absolute|fixed/.test(getComputedStyle(k).position)); if (K.length !== 2) continue;
    const [a, b] = K.map(k => k.getBoundingClientRect()); if (b.left < a.right - 2 || Math.abs(a.top - b.top) > 60) continue;
    const first = k => { const v = texts.filter(t => k.contains(t[0]) && !t[0].closest('svg')).sort((p, q) => p[1].top - q[1].top)[0], q = getComputedStyle(k), c = k.getBoundingClientRect(); const f = v && px(getComputedStyle(v[0]).fontSize), line = x => px(getComputedStyle(x).borderTopWidth) > 0, hung = line(k) || k.querySelector('textarea') || (k.firstElementChild && (line(k.firstElementChild) || (k.firstElementChild.firstElementChild && line(k.firstElementChild.firstElementChild)))); return v && { m: [v[1].bottom - .9 * f, v[1].bottom - .21 * f], t: v[2], box: hung || q.backgroundColor !== 'rgba(0, 0, 0, 0)' || k.querySelector('svg') ? c.top : null }; };
    const [p, q] = K.map(first); if (!p || !q) continue;
    const off = Math.min(Math.abs(p.m[0] - q.m[0]), Math.abs(p.m[1] - q.m[1]), p.box !== null ? Math.abs(p.box - q.m[0]) - 4 : 1e9, q.box !== null ? Math.abs(q.box - p.m[0]) - 4 : 1e9);
    if (off > 6) say('not-level', K[1], `${Math.round(off)}px from "${p.t.slice(0, 30)}", class "${g.className}"`);
  }
  // ---- one column long finished while its neighbour runs on
  if (W > 1000) for (const g of main.querySelectorAll('*')) {
    const s = getComputedStyle(g); if (!/grid|flex/.test(s.display) || !vis(g) || g.closest('svg')) continue; const K = [...g.children].filter(k => vis(k) && k.innerText && k.innerText.trim() && getComputedStyle(k).position !== 'absolute').map(k => [k, k.getBoundingClientRect()]);
    if (K.length !== 2 || Math.abs(K[0][1].top - K[1][1].top) > 60 || K[0][1].right > K[1][1].left + 2) continue;
    const deep = k => { let b = 0; for (const c of k.querySelectorAll('*')) if (vis(c) && c.children.length === 0) b = Math.max(b, c.getBoundingClientRect().bottom); return b || k.getBoundingClientRect().bottom; }, d = [deep(K[0][0]), deep(K[1][0])], gap = Math.abs(d[0] - d[1]);
    const short = K[d[0] < d[1] ? 0 : 1][0]; if (gap > 320 && short.getBoundingClientRect().width > 200 && !/sticky/.test(getComputedStyle(short).position + (short.firstElementChild ? getComputedStyle(short.firstElementChild).position : ''))) say('half-empty', short, `${Math.round(gap)}px of nothing below it`);
  }
  // ---- the shared column lines, tables that stop short, and empty stretches (the home page has its own story and its own check by eye)
  if (W > 1000 && location.pathname !== '/') {
    for (const g of main.querySelectorAll('.wrap *, .wrap, .ask-band .in')) {
      const s = getComputedStyle(g); if (s.display !== 'grid' || !vis(g) || g.closest('svg,li,a,dl,form,figure,.kt-sheet,.kt-p,.kt-calc .kt-out,details')) continue;
      const w = (g.closest('.wrap') || g), ws = getComputedStyle(w), L = w.getBoundingClientRect().left + parseFloat(ws.paddingLeft), C = w.clientWidth - parseFloat(ws.paddingLeft) - parseFloat(ws.paddingRight);
      const K = [...g.children].filter(k => vis(k) && !/absolute|fixed/.test(getComputedStyle(k).position)); if (K.length !== 2) continue;
      const [a, b] = K.map(k => k.getBoundingClientRect()); if (b.left < a.right || a.height < 60 || b.height < 60 || b.right - a.left < C * .9) continue;
      const x = b.left - L, ok = [(C + 48) / 3, (C + 48) / 2, (C + 48) * 2 / 3].some(v => Math.abs(x - v) < 4) || g.matches('.kt-pair,.kt-act'); if (!ok) say('off-line', K[1], `starts ${Math.round(x)}px in, class "${g.className}"`);
    }
    for (const t of main.querySelectorAll('table')) { if (!vis(t) || t.closest('.kt-sheet,.kt-calc,.kt-dark')) continue; let c = t; while (c.parentElement && !c.matches('.wrap') && !(/grid|flex/.test(getComputedStyle(c.parentElement).display) && (c !== t || getComputedStyle(c.parentElement).gridTemplateColumns.split(' ').length > 1))) c = c.parentElement; const cs = getComputedStyle(c); let room = c.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight); for (let q = t.parentElement; q && q !== c.parentElement; q = q.parentElement) { const n = +getComputedStyle(q).columnCount; if (n > 1) { room = (room - 48 * (n - 1)) / n; break; } }   /* text set in columns: the room is one column */ const tw0 = t.getBoundingClientRect().width; if (tw0 < room - 90) say('short-table', t.querySelector('th') || t, `${Math.round(tw0)}px in a column of ${Math.round(room)}px`); }
    const mr = main.getBoundingClientRect(), spans = [...texts.filter(t => main.contains(t[0])).map(t => [t[1].top, t[1].bottom, t[2]]), ...[...main.querySelectorAll('svg,img,input,button,canvas,.kt-bars i')].filter(vis).map(e => { const r = e.getBoundingClientRect(); return [r.top, r.bottom, e.tagName]; })].sort((a, b) => a[0] - b[0]);
    let low = spans.length ? spans[0][1] : 0, was = ''; for (const [a, b, t] of spans) { if (a - low > 175) out.push(['gap', t.slice(0, 50), `${Math.round(a - low)}px empty above it`]); if (b > low) { low = b; was = t; } }
  }
  for (const h of main.querySelectorAll('h1,h2')) { if (!vis(h)) continue; const g = document.createRange(), it = document.createTreeWalker(h, NodeFilter.SHOW_TEXT), q = []; while (it.nextNode()) { const re = /\S+/g; let m; while (m = re.exec(it.currentNode.data)) { g.setStart(it.currentNode, m.index); g.setEnd(it.currentNode, m.index + m[0].length); q.push([g.getBoundingClientRect().top, m[0]]); } }
    if (q.length < 4) continue; const last = Math.max(...q.map(x => x[0])), L = q.filter(x => last - x[0] < 8); if (L.length === 1 && Math.min(...q.map(x => x[0])) < last - 8 && L[0][1].length < 8) say('widow', h, `last line: "${L[0][1]}"`); }
  // ---- what did not arrive
  for (const i of document.images) if (i.complete && !i.naturalWidth && i.loading !== 'lazy') say('broken', i, 'picture: ' + i.src);
  document.fonts.forEach(f => { if (f.status === 'error') out.push(['broken', f.family, 'typeface did not load']); });
  for (const [e, r, t] of texts) if (/\b(undefined|NaN|nan|null)\b|^None$|\[object|\{\{|.₹$/.test(t)) say('broken', e, `"${t.slice(0, 50)}"`);
  return out;
}"""


def look(args):
    """one page at one width: its findings, and its pictures"""
    base, u, w, shots = args
    pg = look.browser.new_page(viewport={"width": w, "height": 844 if w == 390 else 1000 if w < 1000 else 900}, reduced_motion="reduce", has_touch=w == 390)
    err = []
    pg.on("pageerror", lambda e: err.append(["broken", "script", str(e)[:90]]))
    pg.on("console", lambda m: err.append(["broken", "console", m.text[:90]]) if m.type == "error" and "ERR_" not in m.text else None)
    try:
        pg.goto(base + u, wait_until="load", timeout=60000)
        res = pg.evaluate(JS) if w != 1440 else []
        if shots:
            pictures(pg, w, shots / (u.strip("/").replace("/", "_") or "home"))
    except Exception as ex:   # a page that will not load is itself a finding
        res = [["load", str(ex)[:80], ""]]
    pg.close()
    return u, w, res + (err if w != 1440 else [])


def pictures(pg, w, to):
    """the page as a visitor scrolls it, screen by screen, at its real size"""
    from io import BytesIO

    from PIL import Image
    to.parent.mkdir(parents=True, exist_ok=True)
    h, total = pg.viewport_size["height"], pg.evaluate("document.documentElement.scrollHeight")
    cut = []
    for y in range(0, max(1, total - 90), h - 90):
        pg.evaluate(f"scrollTo({{top:{y},behavior:'instant'}})")
        pg.wait_for_timeout(450)
        cut.append(Image.open(BytesIO(pg.screenshot())))
    side = 3 if w < 500 else 1
    for i in range(0, len(cut), side):
        row = Image.new("RGB", (side * w + 14 * (side - 1), h), "#888")
        for k, im in enumerate(cut[i:i + side]):
            row.paste(im, (k * (w + 14), 0))
        row.save(f"{to}-{w}-{i // side + 1:02d}.png")


def _start():
    play = sync_playwright().start()
    try:
        look.browser = play.chromium.launch()
    except Exception:   # a pre-installed browser (cloud sessions)
        look.browser = play.chromium.launch(executable_path=str(Path("/opt/pw-browsers/chromium").resolve()), args=["--headless", "--no-sandbox"])


def main():
    import argparse
    import socket
    import subprocess
    import time
    from multiprocessing import Pool
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--only", nargs="*", default=())
    ap.add_argument("--shots", type=Path)
    ap.add_argument("--port", default="", help="else any free one, so two checks at once never read each other's build")
    a = ap.parse_args()
    srv, base = None, a.base
    if not base:   # serve site/dist ourselves
        if not a.port:
            with socket.socket() as k:
                k.bind(("", 0))
                a.port = str(k.getsockname()[1])
        srv = subprocess.Popen([sys.executable, "-m", "http.server", a.port], cwd=DIST, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        base = f"http://localhost:{a.port}"
    work = [(base, u, w, a.shots if w != 1280 else None) for u in pages(a.only) for w in ((1440,) if a.shots else ()) + (1280, 768, 390)]
    bad = 0
    with Pool(4, _start) as pool:
        for u, w, res in pool.imap(look, work, chunksize=2):
            for k, t, x in res[:14]:
                print(f"{w:>4} {u:<62} {k:<12} {t} ({x})", flush=True)
            if len(res) > 14:
                print(f"{w:>4} {u:<62} and {len(res) - 14} more", flush=True)
            bad += len(res)
        pool.terminate()
    if srv:
        srv.terminate()
    print(f"\n{len(work)} views, {bad} findings")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
