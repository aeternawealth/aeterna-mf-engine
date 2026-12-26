"""Read a client's holdings.

- read_cas(): CAMS / KFintech consolidated account statement (PDF, password-protected) via `casparser`. A detailed CAS
  gives every transaction, so tax lots are exact; a summary CAS or an NSDL/CDSL demat CAS gives holdings only (one
  undated lot each, with a warning saying what to send instead). A demat CAS with no fund units is refused.
- read_export(): a broker's holdings sheet (e.g. Groww's "Mutual_Funds_*.xlsx"). Has no purchase dates, so each
  holding becomes one lot with an unknown date and the tax shown is a range.

Privacy: the PAN is masked as soon as it is read, nothing is written to disk here, and the password is never stored."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

import pandas as pd

from . import data as D
from .tax import Lot, lots_fifo


@dataclass
class Holding:
    name: str
    plan: str
    units: float
    nav: float
    value: float
    invested: float
    lots: list = field(default_factory=list)
    folio: str = ""
    code: int | None = None
    isin: str = ""
    fund: object = None          # the funds.json row (pandas Series) or None
    exact_lots: bool = False
    source: str = ""

    @property
    def category(self):
        return None if self.fund is None else self.fund["category"]

    @property
    def bucket(self):
        return "other" if self.fund is None else self.fund["bucket"]


@dataclass
class Portfolio:
    investor: str
    pan_masked: str
    as_of: date
    holdings: list
    source: str
    warnings: list = field(default_factory=list)

    @property
    def value(self):
        return sum(h.value for h in self.holdings)


def mask_pan(pan: str | None) -> str:
    p = str(pan or "").strip().upper()
    return p[:5] + "****" + p[-1] if re.fullmatch(r"[A-Z]{5}\d{4}[A-Z]", p) else ("" if not p else "****")


def _finish(hs: list[Holding], warnings: list) -> list[Holding]:
    for h in hs:
        f = D.match(h.name, h.plan, code=h.code)
        h.fund = f
        if f is None:
            warnings.append(f"Not matched to our fund data: {h.name}. It is kept in the totals but not rated.")
        else:
            h.code = int(f["code"])
            h.plan = f["plan_type"]
    return hs


DEMAT_TYPES = ("NSDL", "CDSL")
SEND_INSTEAD = ("For exact purchase dates and costs send the detailed CAS from CAMS (camsonline.com) or KFintech "
                "(mfs.kfintech.com), statement type 'Detailed', period from inception (e.g. 01-Jan-1990), covering "
                "units held in folios; for units held in a demat account, the broker's holdings or tax P&L statement "
                "with purchase dates.")


def cas_kind(d: dict) -> str:
    """'demat' (NSDL/CDSL: holdings by demat account, no transactions), 'summary' or 'detailed' (CAMS/KFintech),
    or 'unknown'"""
    ft = str(d.get("file_type") or "").upper()
    if "accounts" in d or ft in DEMAT_TYPES:
        return "demat"
    if "folios" not in d:
        return "unknown"
    return "summary" if str(d.get("cas_type") or "").upper() == "SUMMARY" else "detailed"


def _as_of(d: dict) -> date:
    end = (d.get("statement_period") or {}).get("to")
    d1 = pd.to_datetime(end, dayfirst=True, errors="coerce")
    if pd.isna(d1):     # tax and exit loads run from this date: never guess it
        raise ValueError(f"This statement's end date could not be read ({end!r}), so holding periods cannot be worked out. " + SEND_INSTEAD)
    return d1.date()


def read_cas(path, password: str) -> Portfolio:
    import casparser
    d = casparser.read_cas_pdf(str(path), password, output="dict")
    if not isinstance(d, dict):            # casparser 1.5 returns its CASData / NSDLCASData model for output="dict"
        d = d.model_dump(by_alias=True, mode="json")
    return portfolio_from_casparser(d)


def portfolio_from_casparser(d: dict) -> Portfolio:
    """the Portfolio from casparser's parsed CAS (as a dict). Never returns an empty portfolio without saying why."""
    kind = cas_kind(d)
    if kind == "demat":
        return _from_demat(d)
    if kind == "unknown":
        raise ValueError("This file was read but is not a CAMS/KFintech or NSDL/CDSL statement (no folios or demat "
                         "accounts in it). " + SEND_INSTEAD)
    info = d.get("investor_info") or {}
    as_of = _as_of(d)
    hs, warns, pan = [], [], ""
    summary = kind == "summary"
    if summary:
        warns.append("This is a summary CAS: it lists holdings only, with no transactions, so purchase dates are unknown "
                     "and tax and exit loads are shown as a range. Cost per unit is taken from the CAS's cost value. "
                     + SEND_INSTEAD)
    for fo in d.get("folios", []):
        pan = pan or fo.get("PAN") or ""
        for s in fo.get("schemes", []):
            close = float(s.get("close") or 0)
            if close <= 1e-6:
                continue
            v = s.get("valuation") or {}
            txs = [{"date": pd.to_datetime(t["date"]).date(), "units": t.get("units"), "nav": t.get("nav"),
                    "amount": t.get("amount"), "type": t.get("type")} for t in s.get("transactions", []) if t.get("units")]
            notes = []
            lots = lots_fifo(txs, warnings=notes)
            warns.extend(f"{s['scheme']}: {n}" for n in notes)
            held = sum(l.units for l in lots)
            open_bal = float(s.get("open") or 0)
            exact = abs(held - close) < max(0.01, 0.001 * close)
            if not exact:
                # summary CAS: no transactions at all; detailed CAS: the statement starts after the first purchase,
                # so the opening balance has no dates
                gap = close - held
                if gap > 0:
                    lots.insert(0, Lot(None, gap, float(v.get("cost") or 0) / close if close else 0))
                if not summary:
                    warns.append(f"{s['scheme']}: {gap:.3f} units carried in from before the statement period (opening "
                                 f"balance {open_bal:.3f}); their purchase dates are unknown. A CAS from inception fixes "
                                 f"this.")
            name = s["scheme"]
            plan = "Direct" if re.search(r"\bdirect\b", name, re.I) else "Regular"
            hs.append(Holding(name=name, plan=plan, units=close, nav=float(v.get("nav") or 0), value=float(v.get("value") or 0),
                              invested=float(v.get("cost") or sum(l.units * l.cost for l in lots)), lots=lots,
                              folio=str(fo.get("folio", "")), code=s.get("amfi"), isin=s.get("isin") or "",
                              exact_lots=exact, source="CAS"))
    if not hs:
        warns.append("No units held on the statement date: every folio in this CAS is empty or fully redeemed. If the "
                     "client still holds funds, check the statement period and that the CAS covers both CAMS and "
                     "KFintech folios.")
    return Portfolio(investor=info.get("name", ""), pan_masked=mask_pan(pan), as_of=as_of, holdings=_finish(hs, warns),
                     source="CAS", warnings=warns)


def _from_demat(d: dict) -> Portfolio:
    """NSDL/CDSL CAS: mutual fund holdings by demat account. A holdings snapshot only: no transactions, so each holding
    becomes one undated lot at the cost the statement shows (if any). Shares, bonds and NPS are listed in the warnings,
    not reviewed. Refuses (ValueError) when the statement holds no mutual funds."""
    depository = str(d.get("file_type") or "").upper()
    depository = depository if depository in DEMAT_TYPES else "NSDL/CDSL"
    an = "an" if depository.startswith("N") else "a"
    info = d.get("investor_info") or {}
    accounts = d.get("accounts") or []
    pan = next((o.get("PAN") for a in accounts for o in (a.get("owners") or []) if o.get("PAN")), "")
    mfs = [(a, m) for a in accounts for m in (a.get("mutual_funds") or [])]
    n_eq = sum(len(a.get("equities") or []) for a in accounts)
    n_bond = sum(len(a.get("bonds") or []) for a in accounts)
    nps = d.get("nps") or {}
    others = [f"{n} {w}{'' if n == 1 else 's'}" for n, w in ((n_eq, "share"), (n_bond, "bond")) if n]
    if nps and nps.get("schemes"):
        others.append("NPS holdings")
    held = [(a, m) for a, m in mfs if float(m.get("balance") or 0) > 1e-6]
    if not held:
        listed = f" It lists {', '.join(others)} but" if others else " It"
        raise ValueError(f"This is {an} {depository} demat CAS (a depository statement).{listed} holds no mutual fund units, "
                         f"and it has no transaction history, so it cannot be used for this review or for capital gains. "
                         + SEND_INSTEAD)
    warns = [f"This is {an} {depository} demat CAS: it lists holdings only, with no purchase dates (no transaction "
             f"history), so tax and exit loads are shown as a range and capital gains cannot be computed from it. "
             + SEND_INSTEAD]
    if others:
        warns.append(f"The demat CAS also lists {', '.join(others)}: not included (this review covers mutual funds only).")
    hs = []
    for a, m in held:
        units, nav, value = float(m["balance"]), float(m.get("nav") or 0), float(m.get("value") or 0)
        name = m.get("name") or m.get("isin") or "Unnamed fund"
        total = m.get("total_cost")
        avg = m.get("avg_cost")
        cost = float(total) / units if total not in (None, "") else (float(avg) if avg not in (None, "") else None)
        if cost is None:
            warns.append(f"{name}: the demat CAS shows no purchase cost, so the tax on selling it is shown as nil; it may "
                         f"not be. Get the cost from the broker's holdings statement.")
            cost = nav
        plan = "Direct" if re.search(r"\bdirect\b", name, re.I) else "Regular"
        hs.append(Holding(name=name, plan=plan, units=units, nav=nav, value=value, invested=cost * units,
                          lots=[Lot(None, units, cost)], folio=str(m.get("folio") or a.get("client_id") or ""),
                          code=m.get("amfi"), isin=m.get("isin") or "", exact_lots=False, source=f"{depository} demat CAS"))
    return Portfolio(investor=info.get("name", ""), pan_masked=mask_pan(pan), as_of=_as_of(d), holdings=_finish(hs, warns),
                     source=f"{depository} demat CAS", warnings=warns)


def read_export(path) -> Portfolio:
    """Groww-style holdings sheet: a header row with 'Scheme Name' ... 'Units', 'Invested Value', 'Current Value'."""
    raw = pd.read_excel(path, header=None)
    hdr = next(i for i in range(len(raw)) if "Scheme Name" in [str(x).strip() for x in raw.iloc[i]])
    df = raw.iloc[hdr + 1:].copy()
    df.columns = [str(c).strip() for c in raw.iloc[hdr]]
    df = df[df["Scheme Name"].notna() & pd.to_numeric(df["Units"], errors="coerce").notna()]
    name = ""
    pan = ""
    for i in range(hdr):
        row = [str(x).strip() for x in raw.iloc[i]]
        if row[0] == "Name":
            name = row[1]
        if row[0] == "PAN":
            pan = row[1]
    m = re.search(r"(\d{2})-(\d{2})-(\d{4})\.xls", str(path))
    as_of = date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else date.today()
    hs = []
    for _, r in df.iterrows():
        units, inv, val = float(r["Units"]), float(r["Invested Value"]), float(r["Current Value"])
        nm = str(r["Scheme Name"])
        plan = "Direct" if re.search(r"\bdirect\b", nm, re.I) else "Regular"
        hs.append(Holding(name=nm, plan=plan, units=units, nav=val / units if units else 0, value=val, invested=inv,
                          lots=[Lot(None, units, inv / units if units else 0)], folio=str(r.get("Folio No.", "")),
                          source=str(r.get("Source", ""))))
    warns = ["This statement has no purchase dates, so tax and exit loads are shown as a range (all short-term vs all "
             "long-term). A CAS from camsonline.com gives exact figures."]
    return Portfolio(investor=name, pan_masked=mask_pan(pan), as_of=as_of, holdings=_finish(hs, warns), source="holdings export",
                     warnings=warns)


def read(path, password: str | None = None) -> Portfolio:
    p = str(path).lower()
    if p.endswith(".pdf"):
        if not password:
            raise ValueError("a CAS PDF needs its password")
        return read_cas(path, password)
    return read_export(path)
