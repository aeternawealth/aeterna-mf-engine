"""Fund facts as filed with AMFI: managers and their start dates, exit load, launch date, minimum amounts (scheme
summary documents), and riskometer, official benchmark and daily fund size (AMFI's fund performance feed).

    python -m engine.fund_facts                 # list, fetch what changed, parse, check, publish
    python -m engine.fund_facts --offline       # parse the stored copies again

Writes data/fund_facts/fund_facts.json (one dated file, keyed by pair_key) and files.csv (one row per summary document).
Raw documents stay outside git in data/raw/ssd/<id>_<date filed>.xml, one copy per filing.

A blank stays blank: a field the fund house left empty, or whose text cannot be read without guessing, is null and is
counted as missing. Launch dates are for display only and go into no score. Benchmark and riskometer come from the
performance feed only, because summary documents still name old benchmarks.

The document reader (the label map, _pairs, _row, _json_pairs, read) is adapted from captn3m0/india-mutual-funds-info, src/ssd.py:

  Copyright Abhay Rana
  Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
  documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
  rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to
  permit persons to whom the Software is furnished to do so, subject to the following conditions:
  The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
  Software.
  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
  WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
  COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
  OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import html
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from email.utils import parsedate_to_datetime

import pandas as pd

from . import config as C
from .extras import _aum_key
from .ingest import _session

OUT = C.DATA / "fund_facts"
RAW = C.RAW / "ssd"
LIST_PAGE = "https://www.amfiindia.com/otherdata/scheme-details"
LIST_URL = "https://www.amfiindia.com/api/populate-scheme?MF_ID={}"
SSD_URL = "https://portal.amfiindia.com/spages/SSD_{}.xml"
NOT_OURS = re.compile(r"\betf\b|\bindex\b|fund of funds?|\bfof\b|fixed maturity|\bfmp\b|\bseries\b|interval|fixed term|capital protection|\bbees\b", re.I)
MANIFEST = ["scheme_id", "amc", "name", "url", "file_date", "sha256", "size", "fetched"]


# ---------------------------------------------------------------- list and fetch
def list_documents(s) -> list[dict]:
    """Every scheme AMFI's own scheme-details page offers, one row per summary document."""
    page = s.get(LIST_PAGE, timeout=60).text.replace('\\"', '"')
    houses = dict(re.findall(r'"mf_id":"(\d+)","mf_name":"([^"]+)"', page))
    if len(houses) < 40:
        raise RuntimeError(f"AMFI's scheme-details page lists only {len(houses)} fund houses")
    out = []
    for mf, amc in houses.items():
        r = s.get(LIST_URL.format(mf), timeout=60)
        r.raise_for_status()
        out += [dict(scheme_id=int(x["scheme_id"]), amc=amc.strip(), name=x["scheme_name"].strip()) for x in r.json()
                if not NOT_OURS.search(x["scheme_name"])]
        time.sleep(0.4)
    return out


def load_manifest() -> dict[int, dict]:
    p = OUT / "files.csv"
    return {int(r["scheme_id"]): r for r in csv.DictReader(p.open(encoding="utf-8"))} if p.exists() else {}


def raw_path(row: dict):
    return RAW / f"{row['scheme_id']}_{row['file_date']}.xml"


def fetch_documents(s, docs: list[dict], log=print) -> tuple[dict[int, dict], dict[int, str]]:
    """Download documents that are new or refiled (Last-Modified). Returns (manifest, {scheme_id: why it failed})."""
    RAW.mkdir(parents=True, exist_ok=True)
    man, failed = load_manifest(), {}

    def one(d):
        old = man.get(d["scheme_id"])
        url = SSD_URL.format(d["scheme_id"])
        time.sleep(0.5)                                    # two workers: about three requests a second
        h = s.head(url, timeout=60)
        if h.status_code != 200:
            return d, None, f"HTTP {h.status_code}"
        filed = parsedate_to_datetime(h.headers["last-modified"]).date().isoformat() if h.headers.get("last-modified") else None
        if not filed:
            return d, None, "no file date"
        if old and old["file_date"] == filed and raw_path(old).exists():
            return d, {**old, **d}, None
        r = s.get(url, timeout=60)
        if r.status_code != 200:
            return d, None, f"HTTP {r.status_code}"
        if len(r.content) < 512 or b"<html" in r.content[:500].lower():
            return d, None, f"not a document ({len(r.content)} bytes)"
        row = dict(**d, url=url, file_date=filed, sha256=hashlib.sha256(r.content).hexdigest(), size=len(r.content), fetched=date.today().isoformat())
        raw_path(row).write_bytes(r.content)
        return d, row, None

    with ThreadPoolExecutor(2) as ex:
        jobs = [ex.submit(one, d) for d in docs]
        for d, j in zip(docs, jobs):
            try:
                _, row, why = j.result()
            except Exception as e:
                row, why = None, type(e).__name__
            if row:
                man[d["scheme_id"]] = row
            else:
                failed[d["scheme_id"]] = why
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "files.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, MANIFEST, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(man[k] for k in sorted(man))
    log(f"  summary documents: {len(docs)} listed, {len(docs) - len(failed)} in hand, {len(failed)} missing")
    return man, failed


# ---------------------------------------------------------------- read one document
CELLS = {"cell", "table-cell"}
LABELS = {k: re.compile(v) for k, v in {        # over the label with everything but letters and digits removed
    "isins": r"^isins?", "amfi_codes": r"^amficodes?", "name": r"^(fund|scheme)name$",
    "launch": r"^allotmentdate", "exit_load": r"^exitload", "manager_names": r"^fundmanager([ivx]+|\d*)name$",
    "manager_from": r"^fundmanager([ivx]+|\d*)fromdate$", "min_lumpsum": r"^minimumapplicationamount(ifapplicable)?$",
    "min_additional": r"^minimumadditionalamount(ifapplicable)?$", "sip_amount": r"^(?:sipswpstpdetails)?minimumamount$"}.items()}


def _local(el):
    import lxml.etree
    return lxml.etree.QName(el).localname if isinstance(el.tag, str) else ""


def _flat(el):
    t = " ".join("".join(el.itertext()).split())
    return html.unescape(html.unescape(t)).strip()                       # many are escaped twice


def _pairs(el):
    """(label, value) pairs from any of the layouts fund houses upload: tagged records or label/value rows."""
    kids = [c for c in el if isinstance(c.tag, str)]
    if _local(el) == "Class" and el.get("name"):
        yield el.get("name"), _flat(el)
    elif len(kids) >= 15 and sum(len(c) == 0 for c in kids) > len(kids) * 0.8:
        for c in kids:
            if len(c):
                yield from _pairs(c)
            else:
                yield _local(c), _flat(c)
    elif 1 <= len(kids) < 15 and all(len(c) == 0 or _local(c).lower() in CELLS for c in kids):
        tagged = [(_local(c), _flat(c)) for c in kids if _field(_local(c))[0] in ("isins", "amfi_codes")]
        yield from tagged or _row([_flat(c) for c in kids])
    else:
        for c in kids:
            yield from _pairs(c)


def _field(label):
    key = re.sub(r"[^a-z0-9]", "", label.lower())
    for f, rx in LABELS.items():
        m = rx.search(key)
        if m:
            return f, (m.group(1) or "") if f.startswith("manager_") else ""
    return None, ""


def _row(cells):
    cells = [c for c in cells if c]
    if cells and re.fullmatch(r"\d+(\.0)?", cells[0]):
        cells = cells[1:]
    if len(cells) >= 2:
        yield cells[0], " ".join(cells[1:])


def _json_pairs(node):
    if isinstance(node, dict):
        values = list(node.values())
        if all(not isinstance(v, (dict, list)) for v in values):
            yield from _row(["" if v is None else str(v).strip() for v in values])
        for v in values:
            yield from _json_pairs(v)
    elif isinstance(node, list):
        for v in node:
            yield from _json_pairs(v)


def read(raw: bytes) -> dict:
    """Canonical field -> text of one document. Managers come as {number: text} where each has a row of its own."""
    import lxml.etree
    if raw.lstrip(b"\xef\xbb\xbf \r\n\t")[:1] in (b"{", b"["):
        found = _json_pairs(json.loads(raw.decode("utf-8-sig")))
    else:
        root = lxml.etree.fromstring(raw, lxml.etree.XMLParser(recover=True, resolve_entities=False, no_network=True, huge_tree=True))
        found = []
        if root is not None:                                                # one record per manager (SBI), else rows and tags
            records = [r for r in root.iter() if {"Name", "FundManagerFromDate"} <= {_local(c) for c in r}]
            for n, r in enumerate(records, 1):
                c = {_local(x): _flat(x) for x in r}
                found += [(f"Fund Manager {n} Name", c["Name"]), (f"Fund Manager {n} From Date", c["FundManagerFromDate"])]
            found += list(_pairs(root))
    out = {"manager_names": {}, "manager_from": {}}
    for label, value in found:
        f, n = _field(label)
        if not f or not value:
            continue
        if f.startswith("manager_"):
            out[f].setdefault(n, value)
        elif f == "amfi_codes":
            out[f] = out.get(f, "") + " " + value
        else:
            out.setdefault(f, value)
    slashes = _slash_reader([out.get("launch", ""), *out["manager_from"].values()])
    out["manager_from"] = {k: slashes(v) for k, v in out["manager_from"].items()}
    if "launch" in out:
        out["launch"] = slashes(out["launch"])
    out["isins"] = sorted(set(re.findall(r"\bIN[A-Z0-9]{9}\d\b", raw.decode("utf-8", "replace").upper())))
    runs = [r for r in re.findall(r"\d+", out.get("amfi_codes", "")) if len(r) % 6 == 0]
    out["amfi_codes"] = sorted({int(r[i:i + 6]) for r in runs for i in range(0, len(r), 6) if r[i] == "1"})
    return out


def _slash_reader(texts):
    """Rewrites 9/11/2023 as 2023-09-11 where the document shows it writes the month first (a time stamp from a US-style
    export, or another date that is only valid that way). Without that, a two-digit 01/04/2024 is day first as everywhere
    in India, and an unpadded 1/12/2009 stays unread: it could be either."""
    rx = re.compile(r"(?<![\d/.-])(\d{1,2})/(\d{1,2})/((?:19|20)\d\d)(?!\d)(\s+\d{1,2}:\d\d:\d\d\s*[AP]M)?", re.I)
    found = [m for t in texts for m in rx.finditer(t)]
    us = any(m[4] or int(m[2]) > 12 for m in found) and not any(int(m[1]) > 12 for m in found)

    def one(m):
        a, b = int(m[1]), int(m[2])
        if us:
            return f"{m[3]}-{a:02d}-{b:02d}"
        return m[0] if a > 12 or a == b or (len(m[1]) == 2 and len(m[2]) == 2) else "(day or month first unclear)"
    return lambda t: rx.sub(one, t)


# ---------------------------------------------------------------- text to facts: unreadable means None, never a guess
MONTHS = {m: i % 12 + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
_MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
_S = r"[\s\-.,/'’]*"
DATE = re.compile(rf"""(?P<iso>(?:19|20)\d\d-\d\d-\d\d)(?:T[\d:.]+)?
    |(?<!\d)(?P<d1>\d{{1,2}})\s*(?:st|nd|rd|th)?{_S}(?P<m1>{_MON}){_S}(?P<y1>(?:19|20)\d\d|\d\d)(?!\d)
    |(?<![a-z])(?P<m2>{_MON}){_S}(?P<d2>\d{{1,2}})\s*(?:st|nd|rd|th)?{_S}(?P<y2>(?:19|20)\d\d)(?!\d)
    |(?<!\d)(?P<d3>\d{{1,2}})[-/.](?P<m3>\d{{1,2}})[-/.](?P<y3>(?:19|20)\d\d|\d\d)(?!\d)""", re.I | re.X)
MONTH_ONLY = re.compile(rf"(?<![a-z]){_MON}{_S}((?:19|20)\d\d)(?!\d)|(?<![\d/])(\d{{1,2}})/((?:19|20)\d\d)(?!\d)", re.I)      # 'Since Feb 2020', '10/2025'
INCEPTION = re.compile(r"since\s+(the\s+)?(inception|launch)|(?<!since )\binception\b", re.I)
ROLE = re.compile(r"\b(chief|officer|head|manager|managers|managing|fixed|income|equity|equities|debt|overseas|foreign|securities|investments?|portion|"
                  r"associate|senior|assistant|co|arbitrage|commodit\w+|gold|silver|dedicated|research|analyst|portfolio|component|international|"
                  r"primary|cio|hybrid|market|derivatives?|deputy|president|vice|dealer|lead|backup|reits?|invits?|gsec|for|of|the|with|from|since|"
                  r"w\.?e\.?f|both|plans?|scheme|fund|assets?|stocks?|global|allocation|as|on|not|applicable|na|nil)\b", re.I)
NAME = re.compile(r"(?:[A-Z][\w.'’\-]*)(?:\s+(?:da|de|van|[A-Z][\w.'’\-]*)){1,2}\.?")          # four words or more: two names run together
TITLE = re.compile(r"^\W*(?:(?:mr|ms|mrs|miss|dr|shri|smt|ca)\b[\s.]*)+|^mr\.?(?=[a-z]+ )", re.I)


def dates(text: str) -> list[tuple[int, int, str]]:
    """(start, end, ISO date) of each date, day first; 'YYYY-MM' where only a month is given."""
    out = []
    for m in DATE.finditer(text or ""):
        g = m.groupdict()
        if g["iso"]:
            y, mo, d = map(int, g["iso"].split("-"))
        else:
            k = "1" if g["d1"] else "2" if g["d2"] else "3"
            y, d = int(g["y" + k]), int(g["d" + k])
            mo = int(g["m3"]) if k == "3" else MONTHS[g["m" + k][:3].lower()]
            y += 2000 if y < 60 else 1900 if y < 100 else 0
        try:
            out.append((m.start(), m.end(), date(y, mo, d).isoformat()))
        except ValueError:
            pass
    if not out:
        for m in MONTH_ONLY.finditer(text or ""):
            mo = MONTHS[m.group(1)[:3].lower()] if m.group(1) else int(m.group(3))
            if 1 <= mo <= 12:
                out.append((m.start(), m.end(), f"{m.group(2) or m.group(4)}-{mo:02d}"))
    if not out and re.fullmatch(r"\s*[2-5]\d{4}(\.0)?\s*", text or ""):     # an Excel day number
        out.append((0, len(text), date.fromordinal(693594 + int(float(text))).isoformat()))
    return out


def names(text: str) -> list[str] | None:
    """Manager names in the order filed; None if any part is neither a name nor a description of a role."""
    t = re.sub(r"\([^()]*\)|\([^()]*$", " ", text or "")
    t = re.sub(r"(?:\bF|FM|fund manager)\s*-?\s*\d+\s*[-:.–)]*|\b\d+[.)](?!\d)|\b(?:equity|debt|overseas\w*|commodity|gold|foreign\w*)[a-z ]{0,20}(?::|\s[-–]\s)", ";", t, flags=re.I)
    t = re.sub(r"(?<!^)(?=\b(?:Mr|Ms|Mrs|Miss|Dr|Shri|Smt)\b)", ";", t)
    out = []
    for part in re.split(r"[;,/|&\n•]|\band\b|\s[-–]\s", t):
        p = " ".join(TITLE.sub("", part).split()).strip(" -–.:*#\"'")
        if not p or ROLE.search(p):
            continue
        if not NAME.fullmatch(p):
            return None
        if p not in out:
            out.append(p)
    return out or None


def _norm(s):
    return re.sub(r"[^a-z]+", " ", s.lower()).strip()


def managers(doc: dict, launch: str | None) -> list[dict] | None:
    """[{name, from}]. A date is attached only where the document ties it to the manager: its own numbered row, the
    name or 'FM 2' beside it, or two lists of equal length in the same order. Otherwise 'from' is None."""
    out = []
    for k, v in doc["manager_names"].items():
        who = names(v)
        if who is None:
            if k and not re.search(r"[a-z]{3}", ROLE.sub("", v), re.I):
                continue                                                                      # 'Not applicable', '-'
            return None
        out += [{"name": n, "from": d} for n, d in zip(who, _start_dates(who, doc["manager_from"].get(k, ""), launch))]
    return out or None


def _start_dates(who: list[str], t: str, launch: str | None) -> list[str | None]:
    if len(who) == 1:
        return [_one_date(t, launch)]
    marks, low = [], t.lower()                                                                # (start, end, manager)
    for i, n in enumerate(who):
        rx = r"[\s.]+".join(re.escape(w) for w in _norm(n).split())
        hit = list(re.finditer(rx, low)) or list(re.finditer(rf"\b{re.escape(_norm(n).split()[-1])}\b", low))
        marks += [(m.start(), m.end(), i) for m in hit[:2]]
    if not marks:                                                                             # 'FM 1, 2 - 16-01-2021'
        t = re.sub(r"\bFM\s*(\d)\s*[,&]\s*(\d)\s*[-–:]\s*((?:(?!FM)[^,;])+)", r"FM \1 - \3; FM \2 - \3", t, flags=re.I)
        marks = [(m.start(), m.end(), int(m.group(1)) - 1) for m in re.finditer(r"FM\s*-?\s*(\d+)", t, re.I)]
    got = [None] * len(who)
    if not marks:
        seq = sorted([(a, d) for a, _, d in dates(t)] + [(m.start(), launch) for m in INCEPTION.finditer(t)])
        return [d for _, d in seq] if len(seq) == len(who) else got
    marks.sort()
    first = min([d[0] for d in dates(t)] + [m.start() for m in INCEPTION.finditer(t)] or [0])
    ahead = first < marks[0][0]                                                               # '14/03/2022 (Mr. X)'
    shared = r"\W*(and|&)\W*(mr|ms|mrs|dr)?\W*"                                               # 'A and B - 1 February 2023'
    for j, (a, b, i) in enumerate(marks):
        if i >= len(who) or sum(m[2] == i for m in marks) != 1:
            continue
        before = t[marks[j - 1][1] if j else 0:a]
        got[i] = _one_date(before if ahead else t[b:marks[j + 1][0] if j + 1 < len(marks) else len(t)], launch)
        if j and re.fullmatch(shared, before, re.I):
            k = marks[j - 1][2]
            if ahead:
                got[i] = got[k]
            elif got[k] is None:
                got[k] = got[i]
    return got


def _one_date(text: str, launch: str | None) -> str | None:
    d = {x[2] for x in dates(text)}
    if len(d) == 1:
        return d.pop()
    return launch if not d and INCEPTION.search(text or "") else None


def launch_date(text: str) -> str | None:
    d = sorted({x[2] for x in dates(text)})
    return d[0] if len(d) == 1 or (d and re.search(r"\bplan\b", text, re.I)) else None          # one per plan: the first


def exit_load(text: str) -> str | None:
    t = re.sub(r"^\W*(entry load\s*[:\-–]?\s*(nil|n\.?a\.?|not applicable)\W*)?(exit load\s*[:\-–]\s*)?", "", " ".join((text or "").split()), flags=re.I).strip()
    if re.fullmatch(r"\W*nil\W*", t, re.I):
        return "Nil"
    return t if re.search(r"\bnil\b|%|lock", t, re.I) else None


def _amounts(text: str) -> set[float]:
    t = re.sub(r"(?i)(in\s+)?multiples?\s+of\s*(rs?|re|inr|₹)?[.,\s]*[\d,.]+|[\d,.]+\s*(monthly\s+|quarterly\s+)?(instal|units?|months?|years?|days?)\w*", " ", text or "")
    out = set()
    for m in re.finditer(r"(?<!\d)(?<!\d\.)(\d[\d,]*)(\.\d+)?(?!\s*%)", t):
        v = float(m.group(1).replace(",", "") + (m.group(2) or ""))
        if v >= 1:
            out.add(v)
    return out


def amount(text: str) -> float | None:
    """The one figure given; where options differ, the growth option's."""
    a = _amounts(text)
    if len(a) > 1:
        a = {float((x or y).replace(",", "")) for x, y in
             re.findall(r"growth[^\d;,]{0,25}(\d[\d,]*)|(\d[\d,]*)\s*\(growth", text, re.I)}
    return a.pop() if len(a) == 1 else None


def sip_minimum(text: str) -> float | None:
    """The monthly SIP minimum: the figure beside 'monthly', or the only figure given for SIPs."""
    v = _sip(text or "")
    return v if v and 10 <= v <= 25000 else None                                               # '100,100,500' is a list, not a figure


def _sip(t: str) -> float | None:
    if re.match(r"\W*(sip|swp|stp)\W+(and\W+)?(sip|swp|stp)\b", t, re.I):                    # one figure for all three
        return amount(t)
    m = re.search(r"\bsip\b(.*?)(\bs+[wt][pa]p?\b|\bstep|\bflex|\bfixed|\bchh?oti|$)", t, re.I | re.S)
    if not m and re.search(r"\b(swp|stp)\b", t, re.I):
        return None
    part = m.group(1) if m else t
    a = _amounts(part)
    if len(a) == 1:
        return a.pop()
    every = r"(?:daily|weekly|fortnightly|quarterly|half[- ]?yearly|yearly|annual\w*|and|[,&/\s])*"
    before = re.findall(rf"(\d[\d,]*)\s+(?:\(?for\s+{every})?\b(?:monthly|msip)", part, re.I)   # '500 for daily, weekly & monthly'
    after = re.findall(rf"\b(?:monthly|msip)\b{every}[=:\-–]?\s*(?:rs\.?|₹)?\s*(\d[\d,]*)", part, re.I)   # 'Weekly, Monthly & Quarterly: 500'
    m = {float(x.replace(",", "")) for x in before or after}
    return m.pop() if len(m) == 1 else None


# ---------------------------------------------------------------- performance feed
PERF_FIELDS = ["schemeName", "benchmark", "riskometerScheme", "riskometerBenchmark", "navDate", "navRegular", "navDirect", "dailyAUM", "specialCharAum",
               "return1YearRegular", "return1YearDirect", "return3YearRegular", "return3YearDirect", "return5YearRegular", "return5YearDirect"]


def save_performance(rows: list[dict]):
    """A dated copy of AMFI's fund performance feed, from the rows engine/extras.py downloads once a month for fund size."""
    day = max(datetime.strptime(x["navDate"], "%d-%b-%Y").date() for x in rows if x.get("navDate"))
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"performance_{day}.json.gz"
    p.write_bytes(gzip.compress(json.dumps([{k: x.get(k) for k in PERF_FIELDS} for x in rows], ensure_ascii=False).encode(), 9, mtime=0))
    return p


def load_performance() -> tuple[str | None, dict[str, dict]]:
    """(date, {name key: row}) of the newest stored copy. Names that occur twice are left out: they cannot be told apart."""
    files = sorted(OUT.glob("performance_*.json.gz"))
    if not files:
        return None, {}
    out, twice = {}, set()
    for x in json.loads(gzip.decompress(files[-1].read_bytes())):
        k = _aum_key(x["schemeName"])
        twice |= {k} & out.keys()
        out[k] = x
    return files[-1].name[12:22], {k: x for k, x in out.items() if k not in twice}


# ---------------------------------------------------------------- join, check, publish
STALE_DAYS = 180
FIELDS = ["managers", "manager_dates", "launch_date", "exit_load", "min_lumpsum", "min_sip", "benchmark", "riskometer", "aum_cr"]


def _key(amc: str, name: str) -> tuple[str, str]:
    return re.sub(r"[^a-z]", "", str(amc).lower().replace("mutual fund", "")), _aum_key(name)


def _document_for(funds: pd.DataFrame, man: dict, docs: dict) -> dict[str, tuple[int, str]]:
    """pair_key -> (scheme_id, how it was matched). AMFI's current list name first, then the scheme codes and ISINs inside
    the document; the newest filing wins where a scheme has several (old plans kept as separate schemes)."""
    by_name, by_code, by_isin = {}, {}, {}
    for i in sorted(docs, key=lambda i: man[i]["file_date"]):
        by_name[_key(man[i]["amc"], man[i]["name"])] = i
        by_code.update(dict.fromkeys(docs[i]["amfi_codes"], i))
        by_isin.update(dict.fromkeys(docs[i]["isins"], i))
    out = {}
    for pk, g in funds.groupby("pair_key"):
        n = by_name.get(_key(g["amc"].iloc[0], g["name"].iloc[0]))
        c = next((by_code[x] for x in g["code"] if x in by_code), None)
        s = next((by_isin[x] for x in g["isin"] if x in by_isin), None)
        if n is not None:
            out[pk] = (n, "name")
        elif c is not None or s is not None:
            out[pk] = (c, "code") if c is not None else (s, "isin")
    return out


def build(funds: pd.DataFrame, man: dict, failed: dict | None = None, today: date | None = None, log=print) -> dict:
    """funds: code, isin, name, amc, pair_key, plan_type, tier, first_nav (one row per plan)."""
    today = today or date.today()
    docs, unread = {}, {}
    for i, row in man.items():
        p = raw_path(row)
        if not p.exists():
            continue
        try:
            docs[i] = read(p.read_bytes())
        except Exception as e:
            unread[i] = type(e).__name__
    match = _document_for(funds, man, docs)
    day, perf = load_performance()
    out, dropped = {}, []
    for pk, g in funds.groupby("pair_key"):
        r = dict.fromkeys(FIELDS)
        r.pop("manager_dates")
        r["name"] = g["name"].iloc[0]
        if pk in match:
            i, how = match[pk]
            d, filed = docs[i], man[i]["file_date"]
            launch = launch_date(d.get("launch", ""))
            who = managers(d, launch)
            first = g["first_nav"].min() if "first_nav" in g else None
            if launch and (launch > filed or (isinstance(first, str) and pd.Timestamp(launch) > pd.Timestamp(first) + pd.Timedelta(days=10))):
                dropped.append(f"{r['name']}: launch date {launch} is after its first NAV ({first}) or the filing ({filed})")
                launch = None
            for m in who or []:
                if m["from"] and (m["from"] > (pd.Timestamp(filed) + pd.Timedelta(days=45)).strftime("%Y-%m-%d") or (launch and m["from"][:7] < (pd.Timestamp(launch) - pd.Timedelta(days=100)).strftime("%Y-%m"))):
                    dropped.append(f"{r['name']}: {m['name']} from {m['from']}, but the fund was launched {launch} and the document filed {filed}")
                    m["from"] = None
            r.update(managers=who, launch_date=launch, exit_load=exit_load(d.get("exit_load")), min_lumpsum=amount(d.get("min_lumpsum")),
                     min_sip=sip_minimum(d.get("sip_amount")), filed_on=filed, stale=(today - date.fromisoformat(filed)).days > STALE_DAYS,
                     source=man[i]["url"], matched_by=how)
        x = perf.get(_aum_key(r["name"]))
        if x:
            r.update(benchmark=x["benchmark"] or None, riskometer=x["riskometerScheme"] or None, benchmark_riskometer=x["riskometerBenchmark"] or None,
                     aum_cr=float(x["dailyAUM"]) if x["dailyAUM"] else None, performance_date=day)
        out[pk] = r
    rated = {pk for pk, g in funds.groupby("pair_key") if g["tier"].isin(["A+", "A", "B", "C", "Watch"]).any()}
    comp = {}
    for f in FIELDS:
        ok = (lambda r: bool(r["managers"]) and all(m["from"] for m in r["managers"])) if f == "manager_dates" else (lambda r, f=f: r[f] is not None)
        miss = sorted(out[pk]["name"] for pk in rated if not ok(out[pk]))
        comp[f] = dict(expected=len(rated), received=len(rated) - len(miss), missing=miss)
        log(f"  {f}: expected {len(rated)}, received {len(rated) - len(miss)}, missing {len(miss)}")
    old = sorted(((out[pk]["filed_on"], out[pk]["name"]) for pk in rated if out[pk].get("stale")))
    log(f"  documents: {sum(pk in match for pk in rated)} of {len(rated)} rated funds; {len(old)} filed over {STALE_DAYS} days ago; {len(unread)} unreadable")
    log(f"  {len(dropped)} dates left blank because the document contradicts itself or our NAV history")
    return dict(as_of=today.isoformat(), performance_date=day,
                sources=dict(documents="Scheme summary documents, as filed with AMFI on each fund's filed_on date", performance="AMFI fund performance, performance_date"),
                completeness=comp, no_document=sorted(out[pk]["name"] for pk in rated if pk not in match),
                stale=[f"{n} ({d})" for d, n in old], blanked=dropped, unreadable={man[i]["name"]: w for i, w in unread.items()},
                not_served=sum(v == "HTTP 404" for v in (failed or {}).values()),          # closed schemes AMFI still lists
                failed={str(k): v for k, v in (failed or {}).items() if v != "HTTP 404"}, funds=out)


def run(offline=False, log=print) -> dict:
    from .ingest import build_universe, fill_plan_option, parse_navall
    navall = parse_navall((C.RAW / "NAVAll.txt").read_text(encoding="utf-8"))
    u = build_universe(fill_plan_option(navall, (C.RAW / "SchemeData.csv").read_text(encoding="utf-8")))
    u = u[u["category"] != "Index Fund"]
    r = pd.read_csv(C.OUT / "latest" / "rankings.csv", usecols=["pair_key", "plan_type", "tier", "age_years", "nav_date"], low_memory=False)
    r["first_nav"] = (pd.to_datetime(r["nav_date"]) - pd.to_timedelta((r["age_years"] * 365.25).round(), unit="D")).dt.strftime("%Y-%m-%d")
    u = u.merge(r[["pair_key", "plan_type", "tier", "first_nav"]], on=["pair_key", "plan_type"], how="left")
    man, failed = load_manifest(), {}
    if not offline:
        s = _session()
        man, failed = fetch_documents(s, list_documents(s), log)
    out = build(u, man, failed, log=log)
    (OUT / "fund_facts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    run(offline="--offline" in sys.argv)
