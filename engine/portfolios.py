"""Monthly fund portfolios: list, fetch, parse, check. One command per step (.claude/skills/data-pipeline).

    python -m engine.portfolios list    --month 2026-11 [--only hdfc,quant]   what each fund house has published
    python -m engine.portfolios fetch   --month 2026-11                       download what we lack; one manifest row per file
    python -m engine.portfolios parse   --month 2026-11                       read the files; one line per portfolio
    python -m engine.portfolios check   --month 2026-11 [--strict]            received against expected, fund by fund
    python -m engine.portfolios collect --month 2026-11 [--strict]            all of the above for whatever is missing

Publishing is the rating run's step (run_monthly.py: collect, load, holdings.analyse).

Sources for a fund, in order:
  site       the fund house's own site, read by our copy of the downloaders (engine/portfolio_open, one file per fund house)
  office     the same downloaders run on an ordinary computer in India (tools/pc_download.py), or a file dropped by hand
             into data/holdings_inbox/<month>/<fund house>/ (PC_SETUP.md)
  published  the parsed copy github.com/captn3m0/india-mutual-funds-info publishes. What we take is saved in our repository.
  otherwise  last month's portfolio with its date (holdings.with_fallback)
Every fund house is asked first at its own site, so nothing depends on the last source.

A fund house is "in" only when every rated equity and hybrid fund of it has arrived and passed the checks.

Files, in data/holdings/<month>/: raw/<fund house>/ (kept out of git), manifest.csv, office_<fund house>.csv.gz and
published_<fund house>.csv.gz (our saved tables). Result: outputs/latest/portfolio_coverage.{md,json}.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime
import gzip
import hashlib
import io
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from . import config as C
from .portfolio_open.amcs import registry
from .portfolio_open.base import month_end, session
from .portfolio_open.parse import parse_file

REPO = "captn3m0/india-mutual-funds-info"
RELEASE = f"https://github.com/{REPO}/releases/download/holdings/{{}}.csv.zst"
MANIFEST = ["amc", "period", "filename", "url", "scheme", "sha256", "size", "fetched", "source"]
COLUMNS = ["scheme", "source", "sheet", "section", "as_on", "name", "isin", "industry_rating", "quantity", "pct_nav"]
SOURCES = ["site", "office", "published"]     # first choice first
RATED = ["A+", "A", "B", "C", "Watch"]
BAND = (98, 102)            # a fund's holdings add to its net assets
BAND_HEDGED = (90, 125)     # hybrids and arbitrage: futures and hedges are printed on both sides
NOTHING = "our reader found nothing for the month on its site"     # never "it has not published": we only know what we read
LATE_DAY = 12               # fund houses publish by the 10th: from this day the summary asks for the office command
HOLD_DIR = C.DATA / "holdings"
INBOX = C.DATA / "holdings_inbox"
OUT = C.OUT / "latest"


def previous_month(today: datetime.date | None = None) -> str:
    return (pd.Period(today or datetime.date.today(), "M") - 1).strftime("%Y-%m")


def _key(name) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


# ------------------------------------------------------------------ list
def list_files(slug: str, month: str) -> list:
    mod, out = registry()[slug], []
    for d in mod.list_disclosures(session(getattr(mod, "IMPERSONATE", None))):
        if d.period == month:
            out.append(d)
        elif d.period < month and getattr(mod, "NEWEST_FIRST", False):
            break
    return out


# ----------------------------------------------------------------- fetch
def valid_file(body: bytes) -> bytes:
    """The bytes of a spreadsheet, or an error: a web page saved as .xls is a failed download."""
    if len(body) < 512:
        raise ValueError(f"not a spreadsheet ({len(body)} bytes)")
    head = body.lstrip()[:2048].lower()
    if head[:1] == b"<" and (b"<html" in head or b"<!doctype html" in head):
        raise ValueError(f"a web page, not a spreadsheet ({len(body)} bytes)")
    return body


def _download(mod, s, d) -> bytes:
    r = s.request(d.method, d.url, headers=d.headers, data=d.data, timeout=180)
    if r.status_code == 403:      # some file hosts take one kind of client only
        r = session(None if getattr(mod, "IMPERSONATE", None) else "chrome").request(d.method, d.url, headers=d.headers, data=d.data, timeout=180)
    r.raise_for_status()
    body = valid_file(r.content)
    return mod.follow(s, d, body) if hasattr(mod, "follow") else body


def _row(slug, month, filename, url, scheme, body, source):
    return {"amc": slug, "period": month, "filename": filename, "url": url, "scheme": scheme, "source": source, "size": len(body),
            "sha256": hashlib.sha256(body).hexdigest(), "fetched": datetime.date.today().isoformat()}


def fetch_site(slug: str, month: str, known: dict) -> tuple[list[dict], list[str]]:
    """Download the files we lack from the fund house's own site: (new manifest rows, problems)."""
    mod, folder, rows, bad = registry()[slug], HOLD_DIR / month / "raw" / slug, [], []
    try:
        files = list_files(slug, month)
    except Exception as e:
        return [], [f"site did not answer: {type(e).__name__}: {str(e)[:140]}"]
    if not files:
        return [], [NOTHING]
    s = session(getattr(mod, "IMPERSONATE", None))
    for d in files:
        path = folder / d.filename
        if (slug, d.filename) in known and path.exists():
            continue
        try:
            body = _download(mod, s, d)
        except Exception as e:
            bad.append(f"{d.filename}: {type(e).__name__}: {str(e)[:120]}")
            continue
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        rows.append(_row(slug, month, d.filename, d.url, d.scheme, body, "site"))
        time.sleep(0.3)
    return rows, bad


def table_path(month: str, slug: str, source: str) -> Path:
    return HOLD_DIR / month / f"{source}_{slug}.csv.gz"


def save_table(month: str, slug: str, source: str, rows: pd.DataFrame) -> bytes:
    """Our own copy, in git, of rows that did not come from the site during this run."""
    p = table_path(month, slug, source)
    p.parent.mkdir(parents=True, exist_ok=True)
    body = gzip.compress(rows[COLUMNS].to_csv(index=False).encode(), mtime=0)     # same rows, same bytes
    p.write_bytes(body)
    return body


def read_published(content: bytes, month: str) -> pd.DataFrame:
    """One month's rows of a published file (it holds every month of the fund house)."""
    import zstandard
    keep = []
    with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(content)) as z:
        for part in pd.read_csv(io.TextIOWrapper(z, encoding="utf-8"), dtype=str, chunksize=200_000, keep_default_na=False):
            lost = set(COLUMNS + ["period"]) - set(part.columns)
            if lost:
                raise ValueError(f"file layout changed: no {', '.join(sorted(lost))}")
            keep.append(part.loc[part["period"] == month, COLUMNS])
    return pd.concat(keep, ignore_index=True) if keep else pd.DataFrame(columns=COLUMNS)


def fetch_published(slug: str, month: str) -> tuple[list[dict], list[str]]:
    """The project's parsed copy of the same files. Never raises: the project may be late, changed or gone."""
    url = RELEASE.format(slug)
    try:
        r = session().get(url, timeout=180)
        if r.status_code == 404:
            return [], ["no published copy"]
        r.raise_for_status()
        rows = read_published(r.content, month)
    except Exception as e:
        return [], [f"published copy: {type(e).__name__}: {str(e)[:120]}"]
    if rows.empty:
        return [], ["the published copy does not have the month yet"]
    body = save_table(month, slug, "published", rows)
    return [_row(slug, month, table_path(month, slug, "published").name, url, "", body, "published")], []


def read_manifest(month: str) -> dict:
    p = HOLD_DIR / month / "manifest.csv"
    if not p.exists():
        return {}
    with open(p, newline="", encoding="utf-8") as f:
        return {(r["amc"], r["filename"]): r for r in csv.DictReader(f)}


def write_manifest(month: str, rows: dict) -> None:
    p = HOLD_DIR / month / "manifest.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST, lineterminator="\n")
        w.writeheader()
        w.writerows(rows[k] for k in sorted(rows))


def fetch(month: str, slugs=None, published=False, log=print) -> dict:
    """Every fund house on its own, in parallel; one failure never stops the rest. Returns {fund house: problems}."""
    slugs = list(slugs if slugs is not None else registry())
    known, problems = read_manifest(month), {}

    def one(slug):
        try:
            return fetch_published(slug, month) if published else fetch_site(slug, month, known)
        except Exception as e:
            return [], [f"{type(e).__name__}: {str(e)[:140]}"]
    with ThreadPoolExecutor(8) as pool:
        for slug, (rows, bad) in zip(slugs, pool.map(one, slugs)):
            known.update({(r["amc"], r["filename"]): r for r in rows})
            if bad:
                problems[slug] = bad
            log(f"  {slug:14s} {len(rows):3d} new" + (f"   {'; '.join(bad[:3])}" + (f" and {len(bad) - 3} more" if len(bad) > 3 else "") if bad else ""))
    write_manifest(month, known)
    return problems


# ----------------------------------------------------------------- parse
def read_files(slug: str, month: str, files: list[Path]) -> tuple[pd.DataFrame, list[str]]:
    """One table from a fund house's spreadsheets, and warnings."""
    parse, rows, used, warn = getattr(registry()[slug], "parse", parse_file), [], set(), []
    for p in files:
        try:
            got = parse(str(p), amc=slug, period=month)
        except Exception as e:
            warn.append(f"cannot read {p.name}: {type(e).__name__}: {str(e)[:100]}")
            continue
        for h in got:
            h.as_on = h.as_on or month_end(month).isoformat()     # an undated sheet: the site lists the file under this month
            rows.append(["" if getattr(h, c) is None else getattr(h, c) for c in COLUMNS])
        if got:
            used.add(p.name)
    if len(used) < len(files) / 2:
        warn.append(f"only {len(used)} of {len(files)} files gave holdings")
    t = pd.DataFrame(rows, columns=COLUMNS).astype(str)
    if len(used) >= 5 and t["scheme"].map(_key).nunique() < len(used) / 2:
        warn.append(f"{len(used)} files share {t['scheme'].map(_key).nunique()} scheme names; names may collide")
    return t, warn


def inbox_files(slug: str, month: str) -> list[Path]:
    """Files dropped by hand: data/holdings_inbox/<month>/<fund house>/, the folder named as we or the fund house write it."""
    names = {_key(slug), _key(registry()[slug].AMC), _key(registry()[slug].AMC.replace("Mutual Fund", ""))}
    folder = INBOX / month
    return sorted(p for d in (folder.iterdir() if folder.exists() else []) if d.is_dir() and _key(d.name) in names
                  for p in d.rglob("*") if p.suffix.lower() in (".xls", ".xlsx", ".xlsm", ".xlsb", ".zip"))


def in_month(as_on: str, month: str) -> bool:
    """A month-end portfolio of this month; the 1st of the next month is how some fund houses print it."""
    d = pd.to_datetime(as_on, errors="coerce")
    if pd.isna(d):
        return False
    p = pd.Period(month)
    return (d.to_period("M") == p and d.day >= 20) or (d.to_period("M") == p + 1 and d.day == 1)


def whole(g: pd.DataFrame) -> float:
    """What a sheet's lines add up to. Sheets print some things twice or badly, so when the plain sum is off we leave out, one after
    the other: a line printed twice and a subtotal of the lines above it; futures, whose cash cover is already in the assets; and the
    net receivables line (Unifi, Nov 2026: a slipped decimal). A sheet with holdings missing still falls short after all of that."""
    g = g[g["w"].notna()]
    label, w = (g["section"] + " " + g["name"]).str.lower(), g["w"].tolist()
    same = g[["name", "isin", "quantity", "w"]]
    again = (same == same.shift()).all(axis=1).tolist()
    for i in range(len(w)):
        again[i] = again[i] or (abs(w[i]) > 0.5 and not g["isin"].iloc[i].strip() and any(abs(sum(w[i - k:i]) - w[i]) < 0.015 for k in range(2, min(i, 6) + 1)))
    keep = pd.Series(True, index=g.index)
    for drop in (None, pd.Series(again, index=g.index), label.str.contains(r"\bfutures?\b|\boptions?\b|derivative"),
                 g["name"].str.contains(r"receivable|payable|net current asset", case=False)):
        keep = keep if drop is None else keep & ~drop
        if BAND[0] <= g["w"][keep].sum() <= BAND[1]:
            return g["w"][keep].sum()
    return g["w"].sum()


def split_portfolios(rows: pd.DataFrame, month: str, amc: str, source: str) -> tuple[list[tuple], list[str]]:
    """Rows of one fund house -> [(titles, holdings, file, fund house)] for holdings.map_to_schemes, and what was dropped.
    The holdings carry their date, their total weight (every line, cash and hedges included) and their source in .attrs."""
    from .holdings import _clean_title, _is_equity_isin
    best, dropped = {}, []
    rows = rows.assign(w=pd.to_numeric(rows["pct_nav"], errors="coerce"))
    for (scheme, file, sheet), g in rows.groupby(["scheme", "source", "sheet"], sort=False):
        as_on = next((x for x in g["as_on"] if x), "")
        if not in_month(as_on, month):
            dropped.append(f"wrong month, dropped: {scheme} ({source} file dated {as_on or 'nowhere'})")
            continue
        df = pd.DataFrame({"isin": g["isin"].str.strip().str.upper(), "security": g["name"].str.strip(),
                           "industry": g["industry_rating"].str.strip(), "weight": g["w"]})
        df = df[df["isin"].str.match(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$", na=False)].dropna(subset=["weight"]).reset_index(drop=True)
        df["is_equity"] = df["isin"].map(_is_equity_isin)
        total = whole(g)
        df.attrs.update(as_on=as_on, total=round(float(total), 2), source=source)
        if _key(scheme) not in best or len(df) > len(best[_key(scheme)][1]):     # one scheme in two files: the fuller one
            best[_key(scheme)] = ([_clean_title(scheme)], df, f"{file}#{sheet}", amc)
    return list(best.values()), dropped


def tables(slug: str, month: str) -> tuple[dict, list[str]]:
    """{source: table} of everything on disk for a fund house."""
    out, warn = {}, []
    raw = HOLD_DIR / month / "raw" / slug
    for source, files in (("site", sorted(raw.glob("*")) if raw.exists() else []), ("office", inbox_files(slug, month))):
        if files:
            out[source], w = read_files(slug, month, files)
            warn += w
    for source in ("office", "published"):
        p = table_path(month, slug, source)
        if p.exists() and source not in out:
            out[source] = pd.read_csv(p, dtype=str, keep_default_na=False)
    return out, warn


def load(month: str, slugs=None, log=print) -> tuple[list[tuple], dict]:
    """Every portfolio on disk for the month: (portfolios, {fund house: warnings})."""
    out, warn = [], {}
    for slug in slugs if slugs is not None else registry():
        try:
            found, w = tables(slug, month)
            for source, t in found.items():
                got, dropped = split_portfolios(t, month, registry()[slug].AMC, source)
                out += got
                w = w + dropped
        except Exception as e:      # one unreadable table never stops the rest
            w = [f"cannot read its files: {type(e).__name__}: {str(e)[:120]}"]
        if w:
            warn[slug] = w
    log(f"  portfolios on disk for {month}: {len(out)} from {len({p[3] for p in out})} fund houses")
    return out, warn


# ----------------------------------------------------------------- check
def weight_ok(total: float, category: str) -> bool:
    lo, hi = BAND_HEDGED if category in C.HYBRID_COMPOSITE or category == "Arbitrage" else BAND
    return lo <= total <= hi


def match(portfolios: list[tuple], universe: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Portfolios matched to our schemes, one each: the best match that passes the weight check, from the first source that
    has it. Returns (matches, {pair_key: why its portfolio was refused})."""
    from .holdings import map_to_schemes
    portfolios = [p for p in portfolios if p[1]["is_equity"].any()]
    cols = ["title", "file", "amc", "score", "pair_key", "holdings", "source", "as_on", "total"]
    if not portfolios:
        return pd.DataFrame(columns=cols), {}
    m = map_to_schemes(portfolios, universe).dropna(subset=["pair_key"]).copy()
    cat = universe.drop_duplicates("pair_key").set_index("pair_key")["category"]
    for c in ("source", "as_on", "total"):
        m[c] = m["holdings"].map(lambda h: h.attrs[c])
    # a sheet matched loosely (0.83) must not stand in for a scheme whose own sheet (1.00) is there but fails
    m = m[m["score"] >= m.groupby("pair_key")["score"].transform("max") - 0.05]
    m["ok"] = [weight_ok(t, cat[k]) for t, k in zip(m["total"], m["pair_key"])]
    refused = {k: f"its weights add to {t:.0f}%" for k, t, ok in zip(m["pair_key"], m["total"], m["ok"]) if not ok}
    m["rank"] = m["source"].map(SOURCES.index)
    m = m[m["ok"]].sort_values(["score", "rank"], ascending=[False, True], kind="stable").drop_duplicates("pair_key")
    return m[cols], {k: v for k, v in refused.items() if k not in set(m["pair_key"])}


def universe() -> pd.DataFrame:
    """The published ratings: which funds exist, and which of them are rated (the ones we expect)."""
    return pd.read_csv(OUT / "rankings.csv", low_memory=False)


def expected(u: pd.DataFrame) -> pd.DataFrame:
    r = u[u["tier"].isin(RATED) & ~u["asset_class"].eq("Debt") & ~u["category"].eq("Index Fund")]
    return r.drop_duplicates("pair_key")[["pair_key", "name", "amc", "category", "asset_class"]]


KINDS = ["Active equity", "Hybrid", "Index", "Debt"]


def every_scheme(portfolios: list[tuple], u: pd.DataFrame, month: str, refused: dict | None = None) -> pd.DataFrame:
    """Every scheme on AMFI's list that was open at the month's end, rated or not, and whether its portfolio is here. Closed schemes
    stay on AMFI's list with an old price, so a price within ten days of the month's end (or later) is what "open" means."""
    from .holdings import map_to_schemes
    end, s = pd.Timestamp(month_end(month)), u.drop_duplicates("pair_key").copy()
    if "nav_date" in s:
        seen = pd.to_datetime(s["nav_date"])
        s = s[(seen >= end - pd.Timedelta(days=10)) & (seen - pd.to_timedelta(s["age_years"].fillna(99) * 365.25, unit="D") <= end)].copy()
    s["kind"] = ["Index" if c == "Index Fund" else a if a in KINDS else "Active equity" for a, c in zip(s["asset_class"], s["category"])]
    got = set(map_to_schemes(portfolios, u)["pair_key"].dropna()) if portfolios else set()
    s["why"] = ["" if k in got and k not in (refused or {}) else (refused or {}).get(k, "not received") for k in s["pair_key"]]
    return s[["pair_key", "name", "amc", "kind", "why"]]


def check(month: str, portfolios: list[tuple], u: pd.DataFrame, notes: dict | None = None, today: datetime.date | None = None) -> dict:
    """Received against expected, fund by fund. A fund house is in only when every rated fund is."""
    want, notes = expected(u), notes or {}
    got, refused = match(portfolios, u)
    src, count = got.set_index("pair_key")["source"], collections.Counter(a for _, a in {(_key(p[0][0]), p[3]) for p in portfolios})
    slug_of = {m.AMC: s for s, m in registry().items()}
    houses = []
    for amc, g in want.groupby("amc"):
        slug = slug_of.get(amc, "")
        n = collections.Counter(src[k] for k in g["pair_key"] if k in src.index)
        missing = [name + (f" ({refused[k]})" if k in refused else "") for k, name in zip(g["pair_key"], g["name"]) if k not in src.index]
        houses.append({"amc": amc, "slug": slug, "expected": len(g), "received": len(g) - len(missing), "in": not missing,
                       "source": " + ".join(f"{s} {n[s]}" if len(n) > 1 else s for s in SOURCES if n[s]) or "none",
                       "missing": missing, "notes": notes.get(slug, [])})
    eq, have = want["asset_class"].ne("Hybrid"), want["pair_key"].isin(src.index)
    every = every_scheme(portfolios, u, month, refused)
    in_ = every["why"].eq("")
    late = (today or datetime.date.today()) >= datetime.date.fromisoformat(f"{pd.Period(month) + 1}-{LATE_DAY}")
    return {"month": month, "late": late, "complete": bool(houses) and all(h["in"] for h in houses),
            "houses_expected": len(houses), "houses_in": sum(h["in"] for h in houses),
            "equity_expected": int(eq.sum()), "equity_received": int((eq & have).sum()),
            "hybrid_expected": int((~eq).sum()), "hybrid_received": int((~eq & have).sum()),
            "schemes_expected": len(every), "schemes_received": int(in_.sum()),
            "schemes": {amc: {k: [int(g[in_[g.index]]["kind"].eq(k).sum()), int(g["kind"].eq(k).sum())] for k in KINDS} for amc, g in every.groupby("amc")},
            "schemes_missing": [f"{n} ({w})" for n, w in every.loc[~in_, ["name", "why"]].values],
            "nothing": [m.AMC for m in registry().values() if not count[m.AMC]],
            "look": [m.AMC for m in registry().values() if not count[m.AMC]] if late else [],
            "others": [{"amc": m.AMC, "portfolios": count[m.AMC], "notes": notes.get(s, [])} for s, m in registry().items() if m.AMC not in set(want["amc"])],
            "office": [h["slug"] for h in houses if not h["in"]] if late else [], "houses": houses}


def to_markdown(c: dict) -> str:
    L = [f"# Fund portfolios for {c['month']}", "",
         f"{'Complete' if c['complete'] else 'NOT complete'}: {c['houses_in']} of {c['houses_expected']} fund houses, "
         f"{c['equity_received']} of {c['equity_expected']} rated equity funds, {c['hybrid_received']} of {c['hybrid_expected']} rated hybrid funds. "
         f"Every scheme, rated or not: {c['schemes_received']} of {c['schemes_expected']}.", ""]
    if c.get("look"):
        L += [f"**Past the {LATE_DAY}th with nothing at all: open the fund house's own page and look.** {', '.join(c['look'])}.", ""]
    if c["office"]:
        L += [f"**Past the {LATE_DAY}th and still short.** On the office computer run "
              f"`python tools/pc_download.py --month {c['month']} --only {','.join(c['office'])}` (PC_SETUP.md).", ""]
    L += ["Source: site = the fund house's own site; office = the office computer or a file dropped by hand; published = the copy at "
          f"github.com/{REPO}. A missing fund keeps its last portfolio, with that month's date.", "",
          "| Fund house | Month | Expected | Received | Source | Missing | Why, or what its own site said |", "|---|---|---|---|---|---|---|"]
    why = lambda h: "" if h["in"] and h["source"] == "site" else "; ".join(re.sub(r"\s+", " ", x).replace("|", "/")[:160] for x in h["notes"][:2])
    houses = sorted(c["houses"], key=lambda h: (h["in"], h["amc"].lower()))
    L += [f"| {h['amc']} | {c['month']} | {h['expected']} | {h['received']} | {h['source']} | {'; '.join(h['missing'])} | {why(h)} |" for h in houses]
    L += ["", "## Every scheme of every fund house: received of open", "", f"| Fund house | {' | '.join(KINDS)} | Nothing came, and why |", "|---|" + "---|" * (len(KINDS) + 1)]
    note = {o["amc"]: "; ".join(o["notes"][:2])[:200].replace("|", "/") for o in c["others"] if not o["portfolios"]}
    L += [f"| {amc} | " + " | ".join(f"{g} of {n}" if n else "" for g, n in (k[x] for x in KINDS)) + f" | {note.get(amc, '')} |"
          for amc, k in sorted(c["schemes"].items(), key=lambda x: x[0].lower())]
    if c["schemes_missing"]:
        L += ["", "Missing:", ""] + [f"- {x}" for x in c["schemes_missing"]]
    return "\n".join(L) + "\n"


def write_coverage(c: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "portfolio_coverage.json").write_text(json.dumps(c, indent=1), encoding="utf-8")
    (OUT / "portfolio_coverage.md").write_text(to_markdown(c), encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(to_markdown(c))


def collect(month: str, slugs=None, everyone=False, log=print, today=None) -> tuple[list[tuple], dict]:
    """Ask the fund houses that are not in yet (`everyone`: all, for the rating run), take the published copy for those still
    short, and check. Returns (portfolios, coverage)."""
    slugs, u, problems = list(slugs if slugs is not None else registry()), universe(), {}
    old = OUT / "portfolio_coverage.json"
    old = json.loads(old.read_text(encoding="utf-8")) if old.exists() else {}
    if old.get("month") == month:       # why a fund house's own site failed, kept while nobody asks it again
        problems = {h["slug"]: h["notes"] for h in old["houses"] if h["source"] != "site"}

    def look():
        portfolios, warn = load(month, log=log)
        return portfolios, check(month, portfolios, u, {s: list(dict.fromkeys(problems.get(s, []) + warn.get(s, []))) for s in registry()}, today)

    def short(c):       # any scheme missing, rated or not, or nothing at all from the fund house
        lacking = {amc for amc, k in c["schemes"].items() if any(g < n for g, n in k.values())}
        lacking_rated = {h["slug"] for h in c["houses"] if not h["in"]}
        return [s for s in slugs if registry()[s].AMC in lacking or registry()[s].AMC in c["nothing"] or s in lacking_rated]
    portfolios, c = look()
    for published in (False, True):
        todo = slugs if everyone and not published else short(c)
        if not todo:
            continue
        log(f"[fetch] {'the published copy' if published else 'own sites'}: {len(todo)} fund houses")
        if not published:
            problems = {s: x for s, x in problems.items() if s not in todo}
        for s, bad in fetch(month, todo, published, log).items():
            problems[s] = problems.get(s, []) + bad
        portfolios, c = look()
    write_coverage(c)
    log(to_markdown(c))
    return portfolios, c


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["list", "fetch", "parse", "check", "collect"])
    ap.add_argument("--month", default=previous_month())
    ap.add_argument("--only", help="fund houses, by the file names in engine/portfolio_open/amcs, e.g. hdfc,quant")
    ap.add_argument("--published", action="store_true", help="fetch: the published copy instead of the fund houses' sites")
    ap.add_argument("--strict", action="store_true", help="check, collect: exit 1 when a rated fund is missing")
    a = ap.parse_args(argv)
    slugs = a.only.split(",") if a.only else list(registry())
    if a.step == "list":
        for s in slugs:
            try:
                files = list_files(s, a.month)
                print(f"{s}: {len(files)} files for {a.month}", *[f"  {d.filename}  {d.url}" for d in files], sep="\n")
            except Exception as e:
                print(f"{s}: FAILED {type(e).__name__}: {str(e)[:160]}")
        return 0
    if a.step == "fetch":
        return 1 if fetch(a.month, slugs, a.published) else 0
    if a.step == "parse":
        got, warn = load(a.month, slugs)
        for t, h, _, amc in got:
            print(f"{h.attrs['as_on']} {h.attrs['total']:7.2f}% {len(h):4d} lines {int(h.is_equity.sum()):4d} shares  {amc}: {t[0][:70]} [{h.attrs['source']}]")
        print(*[f"WARN {s}: {x}" for s, w in warn.items() for x in w], sep="\n")
        return 0
    if a.step == "collect":
        _, c = collect(a.month, slugs)
    else:
        portfolios, warn = load(a.month)
        c = check(a.month, portfolios, universe(), warn)
        write_coverage(c)
        print(to_markdown(c))
    return 1 if a.strict and not c["complete"] else 0


if __name__ == "__main__":
    sys.exit(main())
