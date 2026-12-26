"""A fund's exit load in one plain sentence, from the words its fund house filed with AMFI (data/fund_facts/fund_facts.json).
A sentence is written only when the filing holds one rate, one period and at most one free share. Anything else is shown in the
fund house's own words, never guessed."""
import json
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "data" / "fund_facts" / "fund_facts.json"
NUM = {"one": 1, "two": 2, "three": 3, "six": 6, "twelve": 12, "eighteen": 18}
DAY = {"day": 1, "month": 30, "year": 365}


@lru_cache(1)
def held():
    return json.loads(FILE.read_text(encoding="utf-8"))["funds"] if FILE.exists() else {}


def words(t):
    """the filing's own words, with its bullets and long dashes made plain"""
    t = re.sub(r"\s*[•●▪·]\s*|(?<=\s)\?(?=\s)", " ", str(t))
    return re.sub(r"\s+", " ", t.replace("—", "-")).strip().strip(";,").rstrip(".") + "."


def _days(n, u):
    return 365 * n // 12 if u == "month" and n % 12 == 0 else DAY[u] * n


def plain(t):
    """one sentence, or None when the filing does not come down to one rate and one period"""
    t = words(t)
    if re.fullmatch(r"(nil|no exit load|not applicable|exit load ?[:-]? ?nil|n\.?a\.?)\W*", t, re.I):
        return "This fund charges no exit load."
    if len(re.findall(r"\bday \d", t, re.I)) >= 6:
        r = [float(x) for x in re.findall(r"(0\.00\d+) ?%", t)]
        if [x for x in r if x] == [.0070, .0065, .0060, .0055, .0050, .0045]:
            return "From 0.0070% on the first day down to 0.0045% on the sixth. Nothing from the seventh day."
        return None
    if re.search(r"opted for|control|w\.?e\.?f|except|other than|lock|maturity|segregat|different|waive", t, re.I):
        return None
    spans = [(NUM.get(n.lower()) or int(n), u.lower()) for n, u in re.findall(r"\b(\d+|one|two|three|six|twelve|eighteen)[ -]?(day|month|year)s?\b", t, re.I)]
    if not spans or max(_days(*s) for s in spans) - min(_days(*s) for s in spans) > 1:
        return None
    pct = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?) ?%", t)]
    rates, free = {p for p in pct if 0 < p <= 3}, {p for p in pct if 5 <= p <= 50}
    rest = {p for p in pct if p > 50} - {100 - p for p in free}
    if len(rates) != 1 or len(free) > 1 or rest or [p for p in pct if 3 < p < 5]:
        return None
    if not free and re.search(r"limit|excess|remaining|up ?to \w+ per", t, re.I) or free and not re.search(r"nil|no exit load|without|free", t, re.I):
        return None
    n, u = spans[0]
    return (f"{rates.pop():g}% of what you redeem within {n} {u}{'' if n == 1 else 's'} of purchase" + (f", after the first {free.pop():g}% of the units, which are free" if free else "") + ". Nothing after that.")


def of(f, today):
    """(sentence or None, the filing's words, date filed, old) for a fund of funds.json; None when no filing is held"""
    r = held().get(f.get("pair_key") or "")
    if not r or not r.get("exit_load") or not r.get("filed_on"):
        return None
    if not re.search(r"\b(nil|load|redeem\w*|redemption|switch\w*|exit\w*|day 1)\b", r["exit_load"], re.I):      # another field's words in this box
        return None
    d = date.fromisoformat(r["filed_on"][:10])
    return plain(r["exit_load"]), words(r["exit_load"]), d, (today - d).days > 365
