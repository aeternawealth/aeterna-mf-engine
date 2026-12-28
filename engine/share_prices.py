"""Closing prices of shares, ETFs, REITs, gold bonds and government bonds, and the splits and bonuses that change how many a person holds.

    python -m engine.share_prices            the trading days since the last run
    python -m engine.share_prices --backfill every split and bonus since 2018 again (about 4,900 small files, 30 minutes)

Source: NSE's own daily files, two a day. The bhavcopy has the close and the ISIN of everything traded; PR<day>.zip has the notice of every
corporate action, with its ex-date. What a notice says is believed only when the price moved by the same multiple that day, and a share
whose ISIN changed without a notice is found by comparing the days.
  data/nse/actions.csv         one row per action: ex-date, symbol, ISIN before and after, how many shares one became, what the price did
  site/data/share_prices.json  what the portfolio tracker reads: day, px, acts, stop, was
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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
ACTIONS, OUT, FROM = ROOT / "data" / "nse" / "actions.csv", ROOT / "site" / "data" / "share_prices.json", D.date(2018, 1, 1)
NSE = "https://nsearchives.nseindia.com/"
HEAD = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", "Referer": "https://www.nseindia.com/"}
SHARES = ("EQ", "BE", "SM", "ST", "BZ")                          # the first series a symbol trades in is the one that counts
SERIES = SHARES + ("RR", "IV", "GB", "GS", "SG", "TB")           # company bonds are left out: too thinly traded for one day's price to be a value
COLS = ["ex_date", "symbol", "isin_before", "isin", "kind", "factor", "price_moved", "ok", "notice"]
KEEP = 45                                                        # days a price stays after the last trade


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
    return f and closes(next(iter(f.values())), d)


def notices(d):
    f = fetch(f"archives/equities/bhavcopy/pr/PR{d:%d%m%y}.zip")
    return f and read_notices(next(t for n, t in f.items() if re.match(r"bc\d", n)))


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
    """{(symbol, ex-date, notice)} of the actions that change what a holder has"""
    out = set()
    for r in csv.DictReader(io.StringIO(text)):
        r = {(k or "").strip(): v.strip() if isinstance(v, str) else "" for k, v in r.items()}
        e = date_(r.get("EX_DT")) or date_(r.get("RECORD_DT"))
        if r.get("SERIES") in SHARES and e and meaning(r.get("PURPOSE", ""))[0]:
            out.add((r["SYMBOL"], e, r["PURPOSE"]))
    return out


def meaning(t):
    """(what it is, how many shares one share becomes). A notice cut short says what it is but not how many: 0"""
    t = " ".join(t.upper().split())
    if re.search(r"NCRPS|BONUS DEBT|BONUS DEB\b|BONUS PREF", t):
        return "", 1                                             # paid in bonds or preference shares: the shares stay as they are
    n, k, f = r"(\d+(?:\.\d+)?)", [], 1
    if re.search(r"\bBON(US)?\b|\bBONUS", t):
        m = re.search(r"BON(?:US)?\D*?" + n + r"\s*:\s*" + n, t)
        k.append("bonus"), (f := f * (1 + float(m[1]) / float(m[2])) if m and float(m[2]) else 0)
    if re.search(r"SPL(I)?T|SUB.?DIV|CNSL|CONSO", t) and not re.search(r"SPL DIV", t):
        m = re.search(r"(?:SPL|SUB|CNSL|CONSO)[^\d]*" + n + r"[^\d]*TO[^\d]*" + n, t)
        k.append("consolidation" if re.search("CNSL|CONSO", t) else "split"), (f := f * float(m[1]) / float(m[2]) if m and float(m[2]) else 0)
    if re.search(r"MERGE|AMALG|SCHEME OF|SCH OF|CAP(ITAL)? ?RED|SPIN", t):
        return "restructured", 0
    return " and ".join(k), f if k else 1


# ---------------------------------------------------------------- check
def agrees(f, moved):
    """the price fell by the multiple the notice gives. A small bonus is lost in a day's ordinary movement, so it only has to be near"""
    return f > 0 and moved is not None and .7 < moved / f < 1.4 and (.75 < f < 1.4 or abs(moved / f - 1) < abs(moved - 1))


def near(day_of, sym, d, step):
    """the share's first price on or after a day (step 1), or its last one before it (step -1), within twelve days"""
    for i in range(0 if step > 0 else 1, 13):
        q = (day_of(d + D.timedelta(i * step)) or {}).get(sym)
        if q:
            return q


def settle(new, day_of):
    """the rows of actions.csv for the notices whose ex-date has passed. day_of(d) gives a day's closes, or None.
    ok: 1 the price proves it, 0 only a newer statement can say, - announced for that day and it did not happen"""
    days, rows = {}, []
    for sym, e, text in new:
        kind, f = meaning(text)
        days.setdefault((e, sym), {}).setdefault((kind, round(f, 6)), text)
    for (e, sym), kinds in sorted(days.items()):
        a, b = near(day_of, sym, e, 1), near(day_of, sym, e, -1)
        moved = b[1] / a[1] if a and b else None
        shares = {k: t for k, t in kinds.items() if k[0] != "restructured"}
        if len(shares) == 1 and moved and not next(iter(shares))[1]:                   # cut short by NSE: the price says which of the usual multiples it was
            (kind, _), text = shares.popitem()
            shares[kind, usual(moved)] = text
        whole = 1
        for _, f in shares:                                                            # a bonus and a split on one day move the price together
            whole *= f
        proved, void = agrees(whole, moved), bool(moved) and not .67 < whole < 1.5 and .75 < moved < 1.34
        for (kind, f), text in [*shares.items(), *((k, t) for k, t in kinds.items() if k[0] == "restructured")]:
            ok = 0 if kind == "restructured" else 1 if proved else "-" if void else 0
            rows.append(dict(zip(COLS, [str(e), sym, b[0] if b else "", a[0] if a else "", kind, f or "", round(moved, 3) if moved else "", ok, text])))
    return rows


def usual(moved):
    return min((2, 5, 10, 2.5, 4, 20, .1, .2, .5), key=lambda x: abs(moved / x - 1))


def unannounced(days, day_of, rows):
    """a share whose ISIN changed with no notice in NSE's file (Shriram Finance's split of January 2025): the price says what happened"""
    known, last, out = {}, {}, []
    for r in rows:
        known.setdefault(r["symbol"], []).append(D.date.fromisoformat(r["ex_date"]))
    for d in days:
        for sym, (isin, px, s) in (day_of(d) or {}).items():
            was = last.get(sym)
            if s in SHARES and was and was[0] != isin and isin[:3] == was[0][:3] == "INE" and not any(was[2] < e <= d for e in known.get(sym, [])):
                moved = was[1] / px
                f = 1 if .75 < moved < 1.34 else usual(moved)
                out.append(dict(zip(COLS, [str(d), sym, was[0], isin, "new isin", f, round(moved, 3), int(f == 1 or agrees(f, moved)), "no notice"])))
            last[sym] = (isin, px, d)
    return out


# ---------------------------------------------------------------- publish
def load():
    rows = list(csv.DictReader(ACTIONS.open(encoding="utf-8"))) if ACTIONS.exists() else []
    return rows, json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"day": "", "px": {}}


def publish(rows, day, px):
    """acts: {isin now: [[ex-date, shares one share became]]}, stop: {isin now: [ex-date]} where only a newer statement can say what is held, was: {old isin: isin now}"""
    seen, uniq = set(), []
    for r in sorted(rows, key=lambda r: (r["ex_date"], r["symbol"], str(r["ok"]) != "1", r["kind"], r["notice"])):
        k = (r["ex_date"], r["symbol"], r["kind"], str(r["factor"]))
        if k not in seen:
            seen.add(k), uniq.append(r)
    ACTIONS.parent.mkdir(parents=True, exist_ok=True)
    with ACTIONS.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader(), w.writerows(uniq)
    was = {r["isin_before"]: r["isin"] for r in uniq if r["isin_before"] and r["isin"] and r["isin_before"] != r["isin"]}

    def now(i):
        for _ in range(9):
            if i not in was:
                return i
            i = was[i]
        return i
    px = {i: v for i, v in px.items() if now(i) == i}            # the old ISIN's last price is in the old shares
    acts, stop = {}, {}
    for r in uniq:
        i = now(r["isin"] or r["isin_before"])
        if i in px:
            if str(r["ok"]) == "1":
                acts.setdefault(i, []).append([r["ex_date"], float(r["factor"])])
            elif str(r["ok"]) == "0":
                stop.setdefault(i, []).append(r["ex_date"])
    old = {i: now(i) for i in was if now(i) != i and now(i) in px}
    OUT.write_text(json.dumps({"day": str(day), "from": str(FROM), "px": dict(sorted(px.items())), "acts": acts, "stop": stop, "was": old}, separators=(",", ":")), encoding="utf-8")
    return len(px), sum(map(len, acts.values())), sum(map(len, stop.values()))


def run(backfill=False, today=None):
    today = today or D.datetime.now(D.timezone(D.timedelta(hours=5.5))).date()
    rows, last = load()
    cache = {}

    def day_of(d):
        if d not in cache:
            try:
                cache[d] = bhav(d) if d.weekday() < 6 and d <= today else None    # Saturdays: NSE has held a few sessions
            except (ValueError, RuntimeError) as e:
                cache[d] = print(f"FAIL share prices: {e}")
        return cache[d]
    begin = FROM if backfill or not last["day"] else D.date.fromisoformat(last["day"]) + D.timedelta(1)
    days = [begin + D.timedelta(i) for i in range((today - begin).days + 1)]
    days = [d for d in days if d.weekday() < 6]
    with ThreadPoolExecutor(6) as ex:
        found = set().union(*(n for n in ex.map(notices, days) if n)) if days else set()
        got = [d for d in days[-15:] if day_of(d)]
        if not got:
            late = (today - D.date.fromisoformat(last["day"])).days if last["day"] else 99
            print(f"share prices: nothing new since {last['day']}" + (f"\nFAIL share prices: {late} days old" if late > 6 else ""))
            return
        day = got[-1]
        todo = {x for x in found if FROM <= x[1] <= day}
        if backfill:
            rows = []
            list(ex.map(day_of, days))
    fresh = settle(todo, day_of)
    fresh += unannounced(days if backfill else [begin - D.timedelta(1), *got], day_of, rows + fresh)
    px = {} if backfill else {i: v if isinstance(v, list) else [v, last["day"]] for i, v in last["px"].items()}
    before = {i: v[0] for i, v in px.items()}
    for d in got:
        px.update({i: [p, str(d)] for i, p, _ in cache[d].values()})
    px = {i: v[0] if v[1] == str(day) else v for i, v in px.items() if (day - D.date.fromisoformat(v[1])).days <= KEEP}
    split = {r["isin"] for r in fresh}
    move = [abs(v / before[i] - 1) for i, v in px.items() if not isinstance(v, list) and i in before and i not in split]
    if move and statistics.median(move) > .12:
        raise SystemExit(f"FAIL share prices: the median price moved {statistics.median(move):.0%} by {day}; nothing published")
    n, a, s = publish(rows + fresh, day, px)
    print(f"share prices of {day}: {n} (last run had {len(before)}); {a} splits and bonuses, {s} restructured or unproved; new today: {len(fresh)}")
    for r in fresh if not backfill else []:
        print("  ", r["ex_date"], r["symbol"], r["notice"], "x", r["factor"], "price moved", r["price_moved"], {"1": "", "-": "it did not happen"}.get(str(r["ok"]), "NOT PROVED: the statement's price stays"))
    if before and n < .9 * len(before):
        print(f"FAIL share prices: {n} prices against {len(before)} last time")


if __name__ == "__main__":
    run("--backfill" in sys.argv)
