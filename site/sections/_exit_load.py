"""A fund's exit load in one plain sentence, from the words its fund house filed with AMFI (data/fund_facts/fund_facts.json).
First the words that do not change what a holder pays are set aside: dates, first in first out, switches inside a scheme, reinvested
units, the right to change the load. A sentence is written only when what is left holds one rate and one period, or two that follow
each other, and at most one free share. Anything else is shown in the fund house's own words with its spacing mended, never guessed."""
import json
import re
from collections import Counter
from datetime import date
from functools import lru_cache
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "data" / "fund_facts" / "fund_facts.json"
NUM = {"one": 1, "two": 2, "three": 3, "six": 6, "twelve": 12, "eighteen": 18}
DAY = {"day": 1, "month": 30, "year": 365}


@lru_cache(1)
def held():
    return json.loads(FILE.read_text(encoding="utf-8"))["funds"] if FILE.exists() else {}


@lru_cache(1)
def _vocab():
    """how often each word is used in all the filings: what a pair of words run together is split by"""
    return Counter(w for r in held().values() for w in re.findall(r"[a-z]+", str(r.get("exit_load") or "").lower()))


def _split(m):
    """'suchlimits' -> 'such limits', when the filings use both words often and hardly ever the two together"""
    w, V = m.group(0), _vocab()
    if len(w) < 5 or V[w.lower()] > 8:
        return w
    small = {"of", "on", "in", "to", "be", "or", "by", "if", "is", "no"}
    cut = [(min(V[w[:i].lower()], V[w[i:].lower()]), i) for i in range(2, len(w) - 1) if all(V[x.lower()] >= 12 and (len(x) > 2 or x.lower() in small) for x in (w[:i], w[i:]))]
    return f"{w[:max(cut)[1]]} {w[max(cut)[1]:]}" if cut else w


def words(t):
    """the filing's own words: bullets and long dashes made plain, and a space put back where two words ran together"""
    t = re.sub(r"\s*[•●▪·]\s*|(?<=\s)\?(?=\s)", " ", str(t))
    t = re.sub(r"(?<=[a-z]{2})\.(?=[A-Z][a-z]|NIL)", ". ", t)                                 # allotment.Any
    t = re.sub(r"(?<=[A-Za-z]{2}):(?=[\dA-Z])", ": ", t)                                     # load:2.00%
    t = re.sub(r"(?<=\d)(?=(?:days?|months?|years?)\b)|(?<=%)(?=[A-Za-z])|(?<=\w\))(?=[A-Za-z\d]{2})|(?<=[a-z]{2}\))(?=[a-z])|(?<=[a-z]{2})(?=\([A-Za-z])", " ", t)
    t = re.sub(r"(?<=[a-z]{2})(?=[A-Z][a-z]{3})|(?<=\bI\.)(?=[A-Z][a-z])|(?<=\bII\.)(?=[A-Z][a-z])|(?<=\b[Dd]ay)(?=\d)", " ", t)
    t = re.sub(r"[A-Za-z]{5,}", _split, t)
    return re.sub(r"\s+", " ", t.replace("—", "-")).strip().strip(";,").rstrip(".").rstrip() + "."


_ON = r"(?:\d{1,2}(?:st|nd|rd|th)?[-/ ]?\w+[-/ ]\d{2,4}|[A-Za-z]{3,9}\.? \d{1,2},? ?\d{4})"
_FIFO = r"first[ -]in,? ?first[ -]out"
ASIDE = [re.compile(x, re.I) for x in (          # words that do not change what someone who redeems pays
    rf"o? ?the [“\"]?{_FIFO} ?\(FIFO\)[”\"]? logic will be applied while selecting the units for redemption", r"o? ?waiver of exit load is calculated for each inflow transaction separately on FIFO basis and not on the total units through multiple inflows",
    r"o? ?the load free units from purchases made subsequent to the initial purchase will be available only after redeeming all units from the initial purchase", r"\*this no load redemption limit is applicable.*$",
    r"further, exit load will be waived on intra-?scheme[^.;]*", r"\bno (?:exit )?load (?:\(if any\) )?(?:will|shall) be (?:charged|chargeable|applicable)[^.]*?(?:switch|IDCW|dividend|bonus|reinvest|allotted on account)[^.]*", r"(?:exit load is )?not applicable for segregated portfolios?",
    r"the exit load set forth above is subject to change[^.]*", r"the (?:trustees?|AMC)(?: ?/ ?AMC)? (?:reserves|shall have a|shall not charge)[^.]*", r"the investor is requested[^.]*", r"any exit load charged[^.]*?scheme\b", r"units issued on reinvestment[^.]*?exit load\b",
    r"if there is change in control[^.]*?nil exit load", r"(?:a switch-?out or a )?withdrawal under SWP may also attract an exit load like any redemption", r"please refer the .*$", r"\*in terms of SEBI circular.*?20\d\d, no entry load[^.]*?20\d\d",
    r"\((?:subject to|compulsory)? ?lock-in[^()]*\)", r"however, the scheme has lock-in period of 3 years", r"the investment in the scheme shall be locked in for a period of 3 years[^.]*", r"the above load shall also be applicable for all systematic[^.]*",
    rf"\(?\b(?:exit load )?(?:w\. ?e\. ?f\.?|effective),? ?:? ?{_ON}\)?,? ?[:-]?", r"\(for each purchase including SIP/STP-in registered\)", r"\bentry load ?\*? ?: ?(?:nil|n\.?a\.?)\b",
    rf"generally, the exit load will be calculated on {_FIFO}[^.]*", rf"\(?redemption of units would be ?done on {_FIFO} ?(?:basis)? ?(?:\(FIFO\))?\)? ?:?", rf"\(?(?:on )?(?:{_FIFO} \(?)?FIFO\)? basis\)?,?")]


def _days(n, u):
    return 365 * n // 12 if u == "month" and n % 12 == 0 else DAY[u] * n


NO = "This fund charges no exit load."
GRADED = "From 0.0070% on the first day down to 0.0045% on the sixth. Nothing from the seventh day."
_SPAN = r"\b(\d+|one|two|three|six|twelve|eighteen)[ -]?(?:calendar )?(day|month|year)s?\b"


def _spans(t):
    return [(NUM.get(n.lower()) or int(n), u.lower()) for n, u in re.findall(_SPAN, t, re.I)]


def _long(s):
    return f"{s[0]} {s[1]}{'' if s[0] == 1 else 's'}"


def plain(t):
    """one or two sentences, or None when the filing does not come down to a rate and a period"""
    t = words(t)
    for x in ASIDE:
        t = x.sub(" ", t)
    t = re.sub(r"\s+", " ", t).strip(" .;,-") + "."
    if re.fullmatch(r"(nil|no exit load|not applicable|exit load ?[:-]? ?nil|n\.?a\.?)\W*", t, re.I):
        return NO
    small = [x for x in map(float, re.findall(r"\b(0\.00\d+)", t)) if x]
    if small:                                                    # liquid funds: SEBI's six steps, a day each
        return GRADED if small == [.0070, .0065, .0060, .0055, .0050, .0045] and all(re.search(rf"\b{d}(?:st|nd|rd|th)?\b", t) for d in range(1, 7)) and not re.search(r"\d{2,} ?day|month|year", t, re.I) else None
    swp = re.fullmatch(r"(?:I\. ?)?for investors who have opted for SWP under the plan ?: ?(.*?)(?:II\. ?)?other redemptions ?: ?for investors who have not opted for SWP[^:]*:(.*)", t, re.I)
    if swp:                                                      # the free share is for a withdrawal plan only; everyone else pays the plain load
        a, b = _one(swp[1]), _one(swp[2])
        return f"{b[0]} If you have set up a withdrawal plan (SWP), the first {a[1]:g}% of the units are free." if a and b and a[1] and not b[1] and a[2] == b[2] else None
    two = _steps(t)
    if two:
        return two
    x = _one(t)
    return x and x[0]


def _steps(t):
    """2% to one date and 1% from there to a second: only when the filing says where the second begins"""
    end = r"(?:on or before|within|up ?to)"
    m = re.search(rf"after {_SPAN} but (?:{end}|before) {_SPAN}", t, re.I)
    S = sorted(set(_spans(t)), key=lambda s: _days(*s))
    pct = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?) ?%", t)]
    rates, free = [p for p in pct if 0 < p <= 3], {p for p in pct if 5 <= p <= 50}
    if not m or len(S) != 2 or len(rates) != 2 or rates[0] <= rates[1] or len(free) > 1 or [p for p in pct if p > 3 and p not in free | {100 - x for x in free}] or BLOCK.search(t):
        return None
    a, b = S
    if _spans(m.group(0)) != [a, b] or not re.search(rf"\b(?:nil|no exit load)\b[^.%]*?after {b[0]} {b[1]}|after {b[0]} {b[1]}[^.%]*?\bnil\b", t, re.I) or not re.search(rf"{end} {a[0]} {a[1]}", t, re.I):
        return None
    if free and not re.search(r"without any exit load|: ?nil|\bnil - if \d+%", t, re.I) or not free and re.search(r"limit|excess|remaining", t, re.I):
        return None
    return f"{rates[0]:g}% of what you redeem within {_long(a)} of purchase, and {rates[1]:g}% from then to {_long(b)}. Nothing after that." + (f" The first {free.pop():g}% of the units are free." if free else "")


BLOCK = re.compile(r"opted for|control|w\.? ?e\.? ?f|except|other than|lock|maturity|segregat|different|waive", re.I)


def _one(t):
    """(sentence, free share or None, (rate, days)) for one rate and one period, else None"""
    if BLOCK.search(t):
        return None
    spans = _spans(t)
    if not spans or max(_days(*s) for s in spans) - min(_days(*s) for s in spans) > 1:
        return None
    pct = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?) ?%", t)]
    rates, free = {p for p in pct if 0 < p <= 3}, {p for p in pct if 5 <= p <= 50}
    rest = {p for p in pct if p > 50} - {100 - p for p in free}
    if len(rates) != 1 or len(free) > 1 or rest or [p for p in pct if 3 < p < 5]:
        return None
    if not free and re.search(r"limit|excess|remaining|up ?to \w+ per", t, re.I) or free and not re.search(r"nil|no exit load|without|free", t, re.I):
        return None
    r, fr = rates.pop(), free.pop() if free else None
    return f"{r:g}% of what you redeem within {_long(spans[0])} of purchase" + (f", after the first {fr:g}% of the units, which are free" if fr else "") + ". Nothing after that.", fr, (r, _days(*spans[0]))


def of(f, today):
    """(sentence or None, the filing's words, date filed, old) for a fund of funds.json; None when no filing is held"""
    r = held().get(f.get("pair_key") or "")
    if not r or not r.get("exit_load") or not r.get("filed_on"):
        return None
    if not re.search(r"\b(nil|load|redeem\w*|redemption|switch\w*|exit\w*|day 1)\b", r["exit_load"], re.I):      # another field's words in this box
        return None
    d = date.fromisoformat(r["filed_on"][:10])
    return plain(r["exit_load"]), words(r["exit_load"]), d, (today - d).days > 365
