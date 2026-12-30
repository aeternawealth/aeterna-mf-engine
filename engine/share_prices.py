"""Closing prices of shares, ETFs, REITs, gold bonds and government bonds, and the splits and bonuses that change how many a person holds.

    python -m engine.share_prices            the trading days since the last run
    python -m engine.share_prices --backfill every split and bonus since 2018 again (about 4,900 small files, 30 minutes)

Source: NSE's own daily files, two a day. The bhavcopy has the close and the ISIN of everything traded; PR<day>.zip has the notices of
corporate actions, with their ex-dates. A day counts only when both are in. What a notice says is believed only when the price moved by the
same multiple that day. An ISIN that changed, or a price that fell by a third or rose by half, without a notice is found by comparing the days.
Every run reads the last weeks again and settles what traded in the last 45 days afresh, so a late file is made good and a daily run ends where a backfill does.
  data/manual/share_actions.csv  splits and bonuses NSE's daily files left out, in NSE's words and with where we read them. Proved by price like
                                 the rest. Any other words are the reason for a fall that was no action. A row over 45 days old needs --backfill
  data/nse/actions.csv           one row per action: ex-date, symbol, ISIN before and after, how many shares one became, what the price did
  data/nse/last_seen.csv         the last trade of shares that have not traded for weeks, so that their next one can be compared with it
  site/data/share_prices.json    what the portfolio tracker reads: day, from, px, acts, stop, was, trust (REITs and InvITs), gold (gold bonds),
                                 sym (ETFs by their symbol: AMFI's list, which names the shares, leaves them out)
The reading of notices follows Chavanni's (MIT, see THIRD_PARTY_NOTICES.md). Where a file is missing the last prices stay, with their own day."""
import csv
import datetime as D
import io
import json
import os
import re
import statistics
import sys
import time
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
ACTIONS, SEEN, HAND = ROOT / "data/nse/actions.csv", ROOT / "data/nse/last_seen.csv", ROOT / "data/manual/share_actions.csv"
OUT, FROM = ROOT / "site/data/share_prices.json", D.date(2018, 1, 1)
NSE = "https://nsearchives.nseindia.com/"
HEAD = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", "Referer": "https://www.nseindia.com/"}
SHARES = ("EQ", "BE", "SM", "ST", "BZ")                          # the first series a symbol trades in is the one that counts
SERIES = SHARES + ("RR", "IV", "GB", "GS", "SG", "TB")           # company bonds are left out: too thinly traded for one day's price to be a value
COLS = ["ex_date", "symbol", "isin_before", "isin", "kind", "factor", "price_moved", "ok", "notice", "traded"]
KEEP, LEAD = 45, 12                                              # days a price stays after the last trade and an action is settled again; days read before those
JUMP, TICKS = 1.5, .10                                           # a fall or rise that needs a reason. In 4.9 million day-to-day moves since 2018, 833 were this large: 638 of them 10 paise or
                                                                 # less on shares under 31 paise (ordinary ticks), about 50 of the rest had no notice. At 1.35 market crashes begin to fill the list


# ---------------------------------------------------------------- fetch
def fetch(url):
    """the CSV files inside one of NSE's zips; None when there is no file for that day (a holiday, or not out yet).
    NSE_FILES names a folder that keeps them, so a change in the reading does not fetch the years again"""
    box = Path(os.environ["NSE_FILES"]) / url.rsplit("/", 1)[-1] if os.environ.get("NSE_FILES") else None
    if box and box.exists():
        return unpack(box.read_bytes()) if box.stat().st_size else None
    for i in range(4):
        try:
            r = requests.get(NSE + url, headers=HEAD, timeout=45)
            if r.status_code == 404:
                if box:
                    box.write_bytes(b"")
                return None
            if r.status_code == 200:
                if len(r.content) < 512 or r.content[:2] != b"PK":
                    raise ValueError(f"{url}: not a zip file")
                if box:
                    box.write_bytes(r.content)
                return unpack(r.content)
            why = f"HTTP {r.status_code}"
        except (requests.RequestException, zipfile.BadZipFile) as e:
            why = type(e).__name__
        time.sleep(3 * (i + 1))
    raise RuntimeError(f"{url}: {why}")


def unpack(b):
    z = zipfile.ZipFile(io.BytesIO(b))
    return {n.rsplit("/", 1)[-1].lower(): z.read(n).decode("utf-8-sig", "replace") for n in z.namelist() if n.lower().endswith(".csv")}


def bhav(d):
    old = f"content/historical/EQUITIES/{d:%Y}/{d:%b}/cm{d:%d%b%Y}bhav.csv.zip"
    f = fetch(old.replace(f"{d:%b}", f"{d:%b}".upper()) if d.year < 2024 else f"content/cm/BhavCopy_NSE_CM_0_0_0_{d:%Y%m%d}_F_0000.csv.zip")
    return closes(next(iter(f.values())), d) if f else None


def notices(d):
    f = fetch(f"archives/equities/bhavcopy/pr/PR{d:%d%m%y}.zip")
    if f and not (text := next((t for n, t in f.items() if re.match(rf"bc{d:%d%m}(20)?{d:%y}\b", n)), "")):
        raise ValueError(f"no notices of {d} in its zip file")
    return read_notices(text) if f else None


def arrived(read, d):
    """what a file says; None when it is not there. One bad file is named and never stops the rest"""
    try:
        return read(d)
    except Exception as e:
        print(f"FAIL share prices: {read.__name__} of {d}: {type(e).__name__} {e}")


# ---------------------------------------------------------------- parse
def closes(text, d):
    """{symbol: (isin, close, series)} of one day; a file that is not that day's, or is cut short, is refused"""
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        g = lambda a, b: (r.get(a) or r.get(b) or "").strip()
        s, isin, px, day = g("SctySrs", "SERIES"), g("ISIN", "ISIN"), g("ClsPric", "CLOSE"), g("TradDt", "TIMESTAMP")
        if date_(day) != d:
            raise ValueError(f"the file of {d} is dated {day}")
        k = g("TckrSymb", "SYMBOL") if s in SHARES else isin
        if s in SERIES and re.fullmatch(r"IN[A-Z0-9]{10}", isin) and float(px or 0) > 0 and (k not in out or SERIES.index(s) < SERIES.index(out[k][2])):
            out[k] = (isin, float(px), s)
    if len(out) < 1500:
        raise ValueError(f"only {len(out)} prices in the file of {d}")
    return out


def date_(s):
    for f in ("%d/%m/%Y", "%Y-%m-%d", "%d-%b-%Y", "%d-%b-%y", "%d-%m-%Y"):
        try:
            return D.datetime.strptime((s or "").strip(), f).date()
        except ValueError:
            pass


def read_notices(text):
    """{(symbol, ex-date, notice)} of the actions that change what a holder has, and of what else makes a price fall (a dividend, rights)"""
    out = set()
    for r in csv.DictReader(io.StringIO(text)):
        r = {(k or "").strip(): v.strip() if isinstance(v, str) else "" for k, v in r.items()}
        e = date_(r.get("EX_DT")) or date_(r.get("RECORD_DT"))
        if r.get("SERIES") in SHARES and e and (meaning(r.get("PURPOSE", ""))[0] or re.search(r"DIV|RIGHTS|BON", r["PURPOSE"].upper())):
            out.add((r["SYMBOL"], e, r["PURPOSE"]))
    return out


def meaning(t):
    """(what it is, how many shares one share becomes). A notice cut short says what it is but not how many: 0"""
    t = " ".join(t.upper().split())
    if re.search(r"NCRPS|BONUS DEBT|BONUS DEB\b|BONUS PREF", t):
        return "", 1                                             # paid in bonds or preference shares: the shares stay as they are
    n, k, f = r"(\d+(?:\.\d+)?)", [], 1
    if re.search(r"\bBON(US)?\b|\bBONUS|ADD ISSUANCE", t):        # an ETF's bonus is an "additional issuance"
        k.append("bonus"), (f := extra(t))
    if re.search(r"SPL(I)?T|SUB.?DIV|CNSL|CONSO", t) and not re.search(r"SPL DIV", t):
        m = re.search(r"(?:SPL|SUB|CNSL|CONSO)[^\d]*" + n + r"[^\d]*TO[^\d]*" + n, t)
        k.append("consolidation" if re.search("CNSL|CONSO", t) else "split"), (f := f * float(m[1]) / float(m[2]) if m and float(m[2]) else 0)
    if re.search(r"MERGE|AMALG|SCHEME OF|SCH OF|CAP(ITAL)? ?RED|SPIN", t):
        return "restructured", 0
    return " and ".join(k), f if k else 1


def extra(t):
    """how many shares one becomes by the bonus alone; 0 when the notice was cut short"""
    m = re.search(r"(?:BON(?:US)?|ISSUANCE)\D*?(\d+(?:\.\d+)?)\s*:\s*(\d+(?:\.\d+)?)", t.upper())
    return 1 + float(m[1]) / float(m[2]) if m and float(m[2]) else 0


# ---------------------------------------------------------------- check
def agrees(f, moved):
    """the price fell by the multiple the notice gives. A small bonus is lost in a day's ordinary movement, so it only has to be near"""
    return f > 0 and moved is not None and .7 < moved / f < 1.4 and (.75 < f < 1.4 or abs(moved / f - 1) < abs(moved - 1))


def usual(moved):
    return min((2, 5, 10, 2.5, 4, 20, .1, .2, .5), key=lambda x: abs(moved / x - 1))


def shares(closes):
    return ((s, isin, px) for s, (isin, px, k) in closes.items() if k in SHARES and isin[7:9] != "20")        # 20: a right to purchase, which lapses in days


def same(a, b):
    return a == b or a[:3] == b[:3] == "INF" or a[:7] == b[:7]   # one company; a fund house may take over another's ETF


def walk(days, notes, last):
    """the rows of actions.csv. days: [(day, closes)] in order, notes: {(symbol, ex-date, notice)}, last: {symbol: (isin, close, day)} before them.
    Each share's trade is set against its trade before, whatever the gap, and under its old symbol if it was renamed"""
    last, due, rows = dict(last), defaultdict(list), []
    held = {w[0]: s for s, w in sorted(last.items(), key=lambda x: x[1][2])}
    for s, e, text in sorted(notes):
        due[s].append((e, text))
    for d, closes in days:
        for sym, isin, px in shares(closes):
            w, old = last.get(sym), held.get(isin, sym)
            if old != sym and (not w or last[old][2] > w[2]):
                w = last[old]
                due[sym] += due.pop(old, [])
            if w and not same(w[0], isin):
                w = None                                         # another company under a used symbol; run() names it
            rows += judge(sym, w, (isin, px, d), [n for n in due.get(sym, ()) if n[0] <= d and (not w or n[0] > w[2])])
            last[sym], held[isin] = (isin, px, d), sym
    for s, notices in due.items():                               # no trade since the ex-date
        rows += judge(s, last.get(s), None, [n for n in notices if s not in last or n[0] > last[s][2]])
    return rows


def judge(sym, b, a, due):
    """what happened to a share between two trades, b before and a after.
    ok: 1 the price proves it, 0 only a newer statement can say, - it did not happen, or a fall has its reason"""
    moved, said = b[1] / a[1] if a and b else None, {}
    row = lambda e, kind, f, ok, text: dict(zip(COLS, [str(e), sym, b[0] if b else "", a[0] if a else "", kind, f or "", round(moved, 3) if moved else "", str(ok), text, str(a[2]) if a else ""]))
    for e, text in sorted(due):                               # a day that was moved: the later one counts
        kind, f = meaning(text)
        said[kind, round(f, 6)] = (e, text)
    acts = {k: n for k, n in said.items() if k[0] not in ("", "restructured") and (k[1] or not any(j[0] == k[0] and j[1] for j in said))}
    if len(both := [k for k in acts if " and " in k[0]]) == 1:   # the bonus and the split in one notice, and again each in its own
        acts = {both[0]: acts[both[0]]}
    if len(acts) == 1 and moved and not next(iter(acts))[1]:     # cut short by NSE: the price says which of the usual multiples it was
        (kind, _), n = acts.popitem()
        acts[kind, usual(moved)] = n
    whole = 1
    for _, f in acts:                                            # a bonus and a split on one day move the price together
        whole *= f
    ok = 1 if agrees(whole, moved) else "-" if moved and not .67 < whole < 1.5 and .75 < moved < 1.34 else 0
    rows = [row(e, kind, f, ok, text) for (kind, f), (e, text) in acts.items()]
    rows += [row(e, kind, "", 0, text) for (kind, _), (e, text) in said.items() if kind == "restructured"]
    if rows or not moved:
        return rows
    if a[0] != b[0]:                                             # Shriram Finance's split of January 2025 had no notice
        f = 1 if .75 < moved < 1.34 else usual(moved)
        return [row(a[2], "new isin", f, int(f == 1 or agrees(f, moved)), "no notice")]
    if (moved >= JUMP or moved <= 1 / JUMP) and abs(a[1] - b[1]) > TICKS + 1e-6:
        why = next((n[1] for (kind, _), n in said.items() if not kind), "")
        return [row(a[2], "fall" if moved > 1 else "rise", "", "-" if why else 0, why or "no notice")]
    return []


def once(rows):
    """one action announced for two days close together (Akshar Spintex, February 2024) is one: the day the price fits better, or the later"""
    sure, day = {}, lambda r: D.date.fromisoformat(r["ex_date"])
    off = lambda r: abs(float(r["price_moved"]) / float(r["factor"]) - 1)
    for r in sorted((r for r in rows if r["ok"] == "1" and r["kind"] != "new isin"), key=day):
        k = (r["symbol"], r["kind"], float(r["factor"]))
        if k in sure and (day(r) - day(sure[k])).days <= 30:
            if off(sure[k]) < off(r):
                r["ok"] = "-"
                continue
            sure[k]["ok"] = "-"
        sure[k] = r
    return rows


def unlinked(seen, now):
    """symbols whose ISIN changed and whose old one does not lead to the new one: units under both would be counted twice"""
    return [f"{s} {i}" for s, isins in seen.items() for i in isins if now(i) != now(isins[-1])]


# ---------------------------------------------------------------- publish
def load():
    read = lambda p: list(csv.DictReader(p.open(encoding="utf-8"))) if p.exists() else []
    last = {r["symbol"]: (r["isin"], float(r["close"]), D.date.fromisoformat(r["day"])) for r in read(SEEN)}
    hand = {(r["symbol"], D.date.fromisoformat(r["ex_date"]), r["notice"]) for r in read(HAND)}
    return read(ACTIONS), last, hand, json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"day": "", "px": {}}


def save(path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols), w.writerows(rows)


def follow(rows):
    """a function from any ISIN to the one it is now"""
    was = {r["isin_before"]: r["isin"] for r in rows if r["isin_before"] and r["isin"] and r["isin_before"] != r["isin"]}

    def now(i):
        for _ in range(9):
            i = was.get(i, i)
        return i
    return was, now


def publish(rows, day, px, series, sym):
    """acts: {isin now: [[ex-date, shares one share became, the bonus's part of it if there was one]]}, stop: {isin now: [ex-date]} where only a newer
    statement can say what is held, was: {old isin: isin now}. The page needs the bonus's part because those shares are credited after the ex-date"""
    rows = sorted(rows, key=lambda r: [r[c] for c in ("ex_date", "symbol", "kind", "notice")])
    save(ACTIONS, COLS, ([r[c] for c in COLS] for r in rows))
    was, now = follow(rows)
    px = {i: v for i, v in sorted(px.items()) if now(i) == i}    # the old ISIN's last price is in the old shares
    days, stop = defaultdict(dict), defaultdict(set)
    for r in rows:
        i = now(r["isin"] or r["isin_before"])
        if i in px and r["ok"] == "1":
            f = float(r["factor"])
            a = days[i].setdefault(r["ex_date"], [1, 1])
            a[0] *= f
            a[1] *= (extra(r["notice"]) or f) if "bonus" in r["kind"] else 1
        elif i in px and r["ok"] == "0":
            stop[i].add(r["ex_date"])
    acts = {i: [[e, round(f, 6), *([round(b, 6)] if b != 1 else [])] for e, (f, b) in a.items()] for i, a in days.items()}
    of = lambda *k: [i for i in px if series[i] in k]
    OUT.write_text(json.dumps({"day": str(day), "from": str(FROM), "px": px, "acts": acts, "stop": {i: sorted(s) for i, s in stop.items()},
                               "was": {i: now(i) for i in was if now(i) != i and now(i) in px}, "trust": of("RR", "IV"), "gold": of("GB"),
                               "sym": {s: i for s, i in sorted(sym.items()) if i in px}}, separators=(",", ":")), encoding="utf-8")
    return len(px), sum(map(len, acts.values())), sum(map(len, stop.values()))


def run(backfill=False, today=None):
    today = today or D.datetime.now(D.timezone(D.timedelta(hours=5.5))).date()
    old, last, hand, was = load()
    before = {i: v[0] if isinstance(v, list) else v for i, v in was["px"].items()}
    span, date = D.timedelta, D.date.fromisoformat
    done = None if backfill or not was["day"] else date(was["day"])
    cut = done - span(KEEP) if done else FROM                    # what traded from here on is settled afresh
    begin = cut - span(LEAD) if done else FROM
    kept = [r for r in old if done and "" < r["traded"] < str(cut)]
    days = [d for i in range((today - begin).days + 1) if (d := begin + span(i)).weekday() < 6]    # Saturdays: NSE has held a few sessions
    with ThreadPoolExecutor(6) as ex:
        closed, told = (dict(zip(days, ex.map(lambda d: arrived(read, d), days))) for read in (bhav, notices))
    for d in days:
        if (closed[d] is None) != (told[d] is None) and (not done or d > done):
            print(f"FAIL share prices: {d} has {'prices and no notices' if closed[d] else 'notices and no prices'}; it does not count until both files are in")
    day = max((d for d in days if closed[d] and told[d] is not None), default=None)
    if not day or done and day < done:
        return print(f"FAIL share prices: NSE's files did not arrive; the prices of {was['day']} stay")
    closed = [(d, closed[d]) for d in days if closed[d] and d <= day]
    notes = hand.union(*filter(None, told.values()), ((r["symbol"], date(r["ex_date"]), r["notice"]) for r in old if done and r not in kept and r["notice"] != "no notice"))
    last = last if done else {}
    fresh = [r for r in walk(closed, {n for n in notes if FROM <= n[1] <= day}, last) if not done or not r["traded"] or r["traded"] >= str(cut)]
    rows = once(kept + fresh)

    px, series, sym, seen, quiet = {}, {}, {}, {s: [w[0]] for s, w in last.items()}, dict(last)
    for d, c in closed:
        for isin, p, k in c.values():
            if d >= day - span(KEEP):
                px[isin], series[isin] = p if d == day else [p, str(d)], k
        for s, isin, p in shares(c):
            if isin.startswith("INF"):
                sym[s] = isin
            if isin not in seen.setdefault(s, []):
                seen[s].append(isin)
            if d < day - span(KEEP):
                quiet[s] = (isin, p, d)
    split = {r["isin"] for r in fresh if not done or r["ex_date"] > str(done)}
    move = [abs(v / before[i] - 1) for i, v in px.items() if not isinstance(v, list) and i in before and i not in split]
    if move and statistics.median(move) > .12:
        raise ValueError(f"the median price moved {statistics.median(move):.0%} by {day}; nothing published")
    n, a, s = publish(rows, day, px, series, sym)
    save(SEEN, ["symbol", "isin", "close", "day"], ([s, *w] for s, w in sorted(quiet.items()) if w[2] < day - span(KEEP + LEAD)))
    row = lambda r: [str(r[c]) for c in COLS]
    known = [row(r) for r in old]
    new = [r for r in fresh if row(r) not in known]
    print(f"share prices of {day}: {n} (last run had {len(before)}); {a} splits and bonuses, {s} restructured or unproved; new or changed: {len(new)}")
    for r in new if done else []:
        print("  ", r["ex_date"], r["symbol"], r["kind"], r["notice"], "x", r["factor"], "price moved", r["price_moved"], {"1": "", "-": "did not happen, or explained"}.get(r["ok"], "NOT PROVED: the statement's price stays"))
        if r["kind"] in ("fall", "rise") and r["ok"] == "0":
            print(f"CHECK share prices: {r['symbol']} moved {r['price_moved']} to 1 by {r['ex_date']} and no notice says why. Look it up at NSE and add it to data/manual/{HAND.name}")
    if lost := unlinked(seen, follow(rows)[1]):
        print(f"FAIL share prices: {len(lost)} old ISINs do not lead to the new one: {', '.join(lost[:20])}")
    if (today - day).days > 6:
        print(f"FAIL share prices: {(today - day).days} days old")
    if before and n < .9 * len(before):
        print(f"FAIL share prices: {n} prices against {len(before)} last time")


def main():
    try:
        run("--backfill" in sys.argv)
    except Exception as e:                                       # said where the run summary sees it
        print(f"FAIL share prices: {type(e).__name__}: {e}; the last prices stay")
        sys.exit(1)


if __name__ == "__main__":
    main()
