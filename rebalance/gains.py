"""Realised capital gains on mutual funds for one financial year, from a CAMS/KFintech CAS: the statement a CA needs for
the capital gains schedule of an income-tax return.

casparser matches every redemption to its purchase lots (FIFO, stamp duty in the cost, STT kept apart). This module
re-classifies each matched lot under the rules in force on the sale date, because casparser's own classification still
uses the pre-2023 debt rules (3-year holding, indexation) and tells funds apart only by whether STT was charged:

- equity-oriented funds (65%+ Indian equity, incl. arbitrage and ELSS): long term if held more than 12 months.
  Short term 15% (sold before 23 Jul 2024) or 20%; long term 10% or 12.5%, above the yearly exemption. Units bought on
  or before 31 Jan 2018 are grandfathered: cost = max(cost, min(value at the 31 Jan 2018 NAV, sale value)).
- debt funds (65%+ debt) bought on or after 1 Apr 2023: short term at the slab rate whatever the holding period.
- everything else (debt bought before 1 Apr 2023, hybrids with 35-65% equity, gold, overseas fund of funds):
  sold on or after 23 Jul 2024, long term if held more than 24 months, 12.5% without indexation; sold before it,
  long term after 36 months, 20% with indexation.

Also built here:
- purchase and redemption reversals are cancelled against the row they undo before casparser matches lots
  (rebalance.tax.match_reversals): casparser ignores a purchase reversal booked on a later day than the purchase, which
  left the bounced instalment in its FIFO queue as a phantom lot;
- Schedule 112A rows in the AY 2026-27 upload layout (schedule_112a; the CSV itself is written by
  tools/cg_statement.py);
- IDCW (dividends) paid out or reinvested, with any TDS shown, by financial year: income from other sources, not
  capital gains.

A summary CAS or an NSDL/CDSL demat CAS has no transaction history: both are refused with a message saying what to send.

Supported: sales from 1 Apr 2024 (FY 2024-25) on. Rules last checked: rebalance.config.TAX_CHECKED.
Privacy: nothing is written to disk here; the PAN is masked as soon as it is read."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from dateutil.relativedelta import relativedelta

from . import config as C
from . import data as D
from .plan import inr

CUTOFF = date(2024, 7, 23)            # Finance (No. 2) Act 2024: new rates and holding periods for transfers on/after
DEBT_SLAB_FROM = date(2023, 4, 1)     # debt units bought on/after: slab rate whatever the holding period
GRANDFATHER = date(2018, 1, 31)
FIRST_FY = 2024                       # FY 2024-25

HEADS = {   # key: (label, section under the Income-tax Act, 1961)
    "equity_st": ("Short-term gains, equity-oriented funds", "111A"),
    "equity_lt": ("Long-term gains, equity-oriented funds", "112A"),
    "slab_st": ("Short-term gains taxed at the slab rate", "50AA / normal"),
    "lt_125": ("Long-term gains, other funds, 12.5% without indexation", "112"),
    "lt_20_idx": ("Long-term gains, other funds, 20% with indexation", "112"),
}
QUARTERS = ("Up to 15 Jun", "16 Jun to 15 Sep", "16 Sep to 15 Dec", "16 Dec to 15 Mar", "16 Mar to 31 Mar")


@dataclass
class Realised:
    scheme: str
    folio: str
    isin: str
    tax_class: str            # equity | debt | other
    purchase_date: date
    sale_date: date
    units: float
    cost: float               # purchase value incl. stamp duty
    sale_value: float
    stt: float = 0.0
    fmv_nav: float | None = None     # NAV on 31 Jan 2018 (grandfathering), if known
    indexed_cost: float | None = None   # casparser's indexed cost, used only for 20%-with-indexation sales
    head: str = ""
    basis: float = 0.0        # cost the gain is computed on (after grandfathering / indexation)
    gain: float = 0.0
    note: str = ""

    @property
    def days(self) -> int:
        return (self.sale_date - self.purchase_date).days

    @property
    def quarter(self) -> int:
        return _quarter(self.sale_date)


def _quarter(d: date) -> int:
    """advance-tax period of a date (index into QUARTERS)"""
    md = (d.month, d.day)
    if (4, 1) <= md <= (6, 15):
        return 0
    if (6, 16) <= md <= (9, 15):
        return 1
    if (9, 16) <= md <= (12, 15):
        return 2
    if md >= (12, 16) or md <= (3, 15):
        return 3
    return 4


def fy_label(d: date) -> str:
    y = d.year if d.month >= 4 else d.year - 1
    return f"{y}-{str(y + 1)[2:]}"


def classify(r: Realised) -> Realised:
    """fill head, basis and gain for one matched lot"""
    new = r.sale_date >= CUTOFF
    r.basis = r.cost
    if r.tax_class == "equity":
        lt = r.sale_date > r.purchase_date + relativedelta(years=1)
        r.head = "equity_lt" if lt else "equity_st"
        if lt and r.purchase_date <= GRANDFATHER:
            if r.fmv_nav:
                fmv = r.fmv_nav * r.units
                r.basis = max(r.cost, min(fmv, r.sale_value))
                r.note = f"Grandfathered: 31 Jan 2018 NAV {r.fmv_nav:,.4f}"
            else:
                r.note = "Bought before 1 Feb 2018 but the 31 Jan 2018 NAV was not found: actual cost used. Check."
    elif r.tax_class == "debt" and r.purchase_date >= DEBT_SLAB_FROM:
        r.head = "slab_st"
        r.note = "Debt fund bought on or after 1 Apr 2023: slab rate whatever the holding period"
    else:
        years = 2 if new else 3
        lt = r.sale_date > r.purchase_date + relativedelta(years=years)
        if not lt:
            r.head = "slab_st"
        elif new:
            r.head = "lt_125"
        else:
            r.head = "lt_20_idx"
            if r.indexed_cost:
                r.basis = r.indexed_cost
            else:
                r.note = "Indexed cost not available: actual cost used. Check."
    r.gain = r.sale_value - r.basis
    return r


_DEBT = re.compile(r"conservative hybrid|liquid|overnight|money market|gilt|bond|debt|duration|credit risk|banking (and|&) psu|floater|"
                   r"ultra short|low duration|short term|medium term|long term|target maturity|crisil|sdl|g-sec|psu", re.I)
_OTHER = re.compile(r"gold|silver|fund of funds?|fof|overseas|international|global|nasdaq|us equity|feeder|"
                    r"multi asset|balanced hybrid", re.I)
_EQUITY = re.compile(r"arbitrage|elss|tax saver|equity savings|balanced advantage|dynamic asset|aggressive hybrid", re.I)
# Never equity-oriented, whatever our fund data or casparser says: gold and silver funds, funds of funds, and funds
# that invest overseas (less than 65% in Indian equity). Our fund data files the overseas equity funds under
# Sectoral/Thematic with tax "equity", and casparser calls any fund that charged STT "EQUITY" (it put a gold FoF into
# its own 112A CSV). "Global" and "World" alone are not here: they also appear in the names of funds that invest in
# India (e.g. SBI Magnum Global Fund, which holds Indian MNC shares) or partly in India (Edelweiss MSCI India Domestic
# & World Healthcare 45 Index). Global and world funds of funds are caught by "fund of funds" / "FoF"; any other fund
# with these words that is taxed as equity gets a warning to confirm its Indian equity share (_CHECK_OVERSEAS).
_NOT_EQUITY = re.compile(r"\bgold\b|\bsilver\b|fund of funds?|\bfof\b|overseas|international|nasdaq|"
                         r"s\s*&\s*p\s*500|\bu\.?s\.?\b|\busa\b|america|feeder|\basian?\b|\bchina\b|japan|taiwan|"
                         r"hang\s*seng|europe|emerging market|\bfang\b", re.I)
_CHECK_OVERSEAS = re.compile(r"\bglobal\b|\bworld\b", re.I)


def tax_class_for(scheme: str, isin: str = "", casparser_type: str = "") -> tuple[str, str]:
    """(tax class, how it was decided). Gold, silver, funds of funds and overseas funds first ('other'); then our fund
    data; then the scheme name; then casparser's STT test."""
    if _NOT_EQUITY.search(scheme):
        return "other", "name (gold, silver, fund of funds or overseas: not equity-oriented)"
    row = D.match(scheme)
    if row is not None and row.get("tax") in ("equity", "debt", "other"):
        return row["tax"], "fund data"
    if _EQUITY.search(scheme):
        return "equity", "name"
    if _OTHER.search(scheme):
        return "other", "name"
    if _DEBT.search(scheme):
        return "debt", "name"
    if str(casparser_type).upper() == "EQUITY":
        return "equity", "STT charged on redemption"
    return "other", "unknown: treated as other. Check."


@dataclass
class Dividend:
    """an IDCW payout or reinvestment as the CAS shows it (income from other sources)"""
    scheme: str
    folio: str
    isin: str
    date: date
    kind: str                 # "Paid out" | "Reinvested"
    amount: float             # as printed in the CAS
    tds: float = 0.0          # TDS row on the same day in the same scheme, if the CAS shows one

    @property
    def fy(self) -> str:
        return fy_label(self.date)

    @property
    def quarter(self) -> int:
        return _quarter(self.date)


@dataclass
class Statement:
    investor: str
    pan_masked: str
    fy: str
    rows: list
    warnings: list = field(default_factory=list)
    classified_by: dict = field(default_factory=dict)   # scheme -> how its tax class was decided
    dividends: list = field(default_factory=list)       # Dividend rows paid in this financial year

    def dividend_totals(self) -> dict:
        t = {"amount": 0.0, "tds": 0.0, "q": [0.0] * 5}
        for x in self.dividends:
            t["amount"] += x.amount
            t["tds"] += x.tds
            t["q"][x.quarter] += x.amount
        return t

    def totals(self) -> dict:
        t = {k: {"sale": 0.0, "cost": 0.0, "gain": 0.0, "q": [0.0] * 5} for k in HEADS}
        for r in self.rows:
            x = t[r.head]
            x["sale"] += r.sale_value
            x["cost"] += r.basis
            x["gain"] += r.gain
            x["q"][r.quarter] += r.gain
        return t

    def split_by_cutoff(self) -> dict:
        """equity gains before / on-or-after 23 Jul 2024 (FY 2024-25 only: the rates differ)"""
        out = {}
        for k in ("equity_st", "equity_lt"):
            out[k] = (sum(r.gain for r in self.rows if r.head == k and r.sale_date < CUTOFF),
                      sum(r.gain for r in self.rows if r.head == k and r.sale_date >= CUTOFF))
        return out


def _txn_type(t) -> str:
    v = getattr(t, "type", None)
    return str(getattr(v, "value", v) or "").upper()


def _cancel_reversals(data):
    """casparser's CASData with every REVERSAL applied to the row it undoes (rebalance.tax.match_reversals), and the
    notes on reversals that did not match exactly. Units and amounts stay Decimal, as casparser keeps them."""
    from .tax import match_reversals
    notes, folios = [], []
    for fo in data.folios:
        schemes = []
        for sc in fo.schemes:
            txs = list(sc.transactions)
            if not any(_txn_type(t) == "REVERSAL" for t in txs):
                schemes.append(sc)
                continue
            views = [{"date": t.date, "units": t.units, "amount": t.amount, "nav": t.nav, "type": _txn_type(t)} for t in txs]
            drop, reduce, warns = match_reversals(views)
            new = dict(enumerate(txs))
            for target, rev, pro_rata in reduce:
                t, r = new[target], txs[rev]
                units = t.units + r.units
                amount = ((t.amount * units / t.units).quantize(Decimal("0.01")) if pro_rata else t.amount + r.amount)
                new[target] = t.model_copy(update={"units": units, "amount": amount})
            for i in drop:
                new.pop(i, None)
            notes.extend(f"{sc.scheme}: {w}" for w in warns)
            schemes.append(sc.model_copy(update={"transactions": [new[i] for i in sorted(new)]}))
        folios.append(fo.model_copy(update={"schemes": schemes}))
    return data.model_copy(update={"folios": folios}), notes


def dividends_from_cas(data) -> tuple[list, list]:
    """every IDCW payout and reinvestment in the CAS (all years), with the TDS row the CAS shows on the same day in the
    same scheme; and (date, note) pairs for TDS rows not linked to an IDCW (e.g. TDS on a redemption for a
    non-resident)."""
    out, notes = [], []
    for fo in data.folios:
        for sc in fo.schemes:
            divs, tds = [], {}
            for t in sc.transactions:
                k = _txn_type(t)
                if k in ("DIVIDEND_PAYOUT", "DIVIDEND_REINVEST"):
                    divs.append(Dividend(scheme=sc.scheme, folio=fo.folio, isin=sc.isin or "", date=t.date,
                                         kind="Paid out" if k == "DIVIDEND_PAYOUT" else "Reinvested",
                                         amount=float(t.amount or 0)))
                elif k == "TDS_TAX":
                    tds[t.date] = tds.get(t.date, 0.0) + float(t.amount or 0)
            for day, amt in tds.items():
                same = [x for x in divs if x.date == day]
                if same:
                    same[0].tds += amt
                else:
                    notes.append((day, f"{sc.scheme}: TDS of {inr(amt)} on {day:%d %b %Y} is not on an IDCW day (TDS on "
                                       f"a redemption?). Check Form 26AS."))
            out.extend(divs)
    return sorted(out, key=lambda x: (x.date, x.scheme)), notes


DEMAT_REFUSED = ("This is {an} {dep} demat CAS (a depository statement): it lists holdings only, with no transaction "
                 "history, so capital gains cannot be computed from it. Send the detailed CAS from CAMS "
                 "(camsonline.com) or KFintech (mfs.kfintech.com), statement type 'Detailed', period from inception "
                 "(e.g. 01-Jan-1990); for units held in a demat account, the broker's tax P&L statement.")
SUMMARY_REFUSED = ("This is a summary CAS: it lists holdings only, with no transactions, so capital gains cannot be "
                   "computed from it. Download the detailed CAS (CAMS: 'Detailed', period from 01-Jan-1990).")


def from_casparser(data, fy: str) -> Statement:
    """build the statement for FY 'YYYY-YY' from casparser's parsed CAS (CASData or dict)"""
    from casparser.analysis.gains import CapitalGainsReport, IncompleteCASError
    from casparser.types import CASData
    from .cas import mask_pan

    y0 = int(fy[:4])
    if y0 < FIRST_FY:
        raise ValueError(f"FY {fy}: only sales from FY {FIRST_FY}-{str(FIRST_FY + 1)[2:]} on are supported")
    if isinstance(data, dict):
        demat, ft = "accounts" in data, data.get("file_type")
    else:                                   # casparser's NSDLCASData has accounts; CASData has folios
        demat, ft = hasattr(data, "accounts"), getattr(data, "file_type", "")
    ft = str(getattr(ft, "value", ft) or "").upper()
    if demat or ft in ("NSDL", "CDSL"):
        dep = ft if ft in ("NSDL", "CDSL") else "NSDL/CDSL"
        raise ValueError(DEMAT_REFUSED.format(an="an" if dep.startswith("N") else "a", dep=dep))
    if isinstance(data, dict):
        data = CASData(**data)
    if str(getattr(data.cas_type, "value", data.cas_type)).upper() == "SUMMARY":
        raise ValueError(SUMMARY_REFUSED)
    info = data.investor_info
    pan = next((f.PAN for f in data.folios if getattr(f, "PAN", None)), "")
    data, rev_notes = _cancel_reversals(data)
    try:
        rep = CapitalGainsReport(data)
    except IncompleteCASError:
        raise ValueError("This CAS starts after the first purchase in some folios (opening balance not zero). Download a "
                         "detailed CAS with the period set from inception (CAMS: 'Detailed', from 01-Jan-1990).") from None
    st = Statement(investor=getattr(info, "name", "") or "", pan_masked=mask_pan(pan), fy=fy, rows=[])
    st.warnings.extend(rev_notes)
    for name, err in rep.errors:
        st.warnings.append(f"{name}: {err}")
    for g in rep.gains:
        if g.fy != f"FY{fy}":
            continue
        cls, how = tax_class_for(g.fund.scheme, g.fund.isin, g.fund.type)
        st.classified_by[g.fund.scheme] = how
        idx = None
        if g.sale_date < CUTOFF and cls != "equity":
            try:
                idx = float(g.coa)
            except Exception:
                idx = None
        r = Realised(scheme=g.fund.scheme, folio=g.fund.folio, isin=g.fund.isin or "", tax_class=cls,
                     purchase_date=g.purchase_date, sale_date=g.sale_date, units=float(g.units),
                     cost=float(g.acquisition_value), sale_value=float(g.sale_value), stt=float(g.stt or 0),
                     fmv_nav=float(g.fmv_nav) if g.fmv_nav else None, indexed_cost=idx)
        st.rows.append(classify(r))
    for s, how in st.classified_by.items():
        if how.startswith("unknown") or how.startswith("name") or how.startswith("STT"):
            st.warnings.append(f"{s}: tax class decided by {how}. Confirm the fund's equity share.")
        elif _CHECK_OVERSEAS.search(s) and any(r.scheme == s and r.tax_class == "equity" for r in st.rows):
            st.warnings.append(f"{s}: taxed as an equity-oriented fund, but the name suggests overseas holdings. Confirm "
                               f"it holds at least 65% in Indian equity before filing it under 111A/112A.")
    if not st.rows:
        st.warnings.append(f"No redemptions or switches out in FY {fy}.")
    divs, div_notes = dividends_from_cas(data)
    st.dividends = [x for x in divs if x.fy == fy]
    st.warnings.extend(n for day, n in div_notes if fy_label(day) == fy)
    return st


# ------------------------------------------------------------------ Schedule 112A (AY 2026-27 upload layout)
# Layout and rules from the AY 2026-27 ITR-2 utility V1.3 / ITR-3 utility V1.2 (template CSV_112A.csv, the HelpCSV
# sheet, and the utility's own import macro and sheet formulas), taken from a GitHub mirror of the utilities
# (naimesharena/incometax). RE-CHECK AGAINST incometax.gov.in BEFORE A FIRM FILES WITH IT.
# - 14 columns, no column 1b (1b existed only in the AY 2025-26 layout).
# - 1a: BE = acquired on or before 31 Jan 2018 (one row per lot, with ISIN, name, units, sale price and the 31 Jan 2018
#   FMV per unit); AE = acquired after: ONE consolidated row, ISIN INNOTREQUIRD, name CONSOLIDATED, columns 4, 5 and 10
#   blank, column 6 = total sale value, column 8 = total cost.
# - Amounts in columns 6, 7, 9, 11, 13, 14 are whole rupees; units, prices, cost (8), FMV per unit (10) and expenditure
#   (12) take up to 4 decimals. The utility computes col 6 = ROUND(ROUND(4,4) x ROUND(5,4), 0) for BE rows,
#   col 11 = ROUND(ROUND(4,4) x ROUND(10,4), 0), col 9 = ROUND(MIN(6, 11), 0), col 7 = ROUND(MAX(8, 9), 0),
#   col 13 = ROUND(7 + 12, 0), col 14 = 6 - 13; the same arithmetic is used here so the upload reproduces our figures.
# - Names: letters, digits and spaces only (no special characters), at most 125 characters.
# - Only equity-oriented fund units (and STT-paid listed shares, which a CAS does not hold) belong in 112A: long-term
#   rows of tax class "equity" whose name is not a gold/silver fund, fund of funds or overseas fund.
SCHEDULE_112A_FY = "2025-26"
_Q4 = Decimal("0.0001")


def _q4(x) -> Decimal:
    return Decimal(str(x)).quantize(_Q4, rounding=ROUND_HALF_UP)


def _rupees(x) -> int:
    """round to the rupee as Excel's ROUND does (halves away from zero)"""
    return int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def clean_112a_name(name: str) -> str:
    n = re.sub(r"\s*&\s*", " and ", str(name))
    n = re.sub(r"[^A-Za-z0-9 ]+", " ", n)
    return re.sub(r"\s+", " ", n).strip()[:125].strip()


@dataclass
class Schedule112A:
    rows: list                 # dicts keyed "1a", "2" ... "14", in the template's column order
    excluded: list = field(default_factory=list)    # lots kept out of 112A, and why
    warnings: list = field(default_factory=list)


def schedule_112a(st: Statement) -> Schedule112A:
    """Schedule 112A rows for the statement's long-term equity-oriented fund lots (see the notes above)"""
    out = Schedule112A(rows=[])
    lots = []
    for r in st.rows:
        if r.head != "equity_lt":
            continue
        if r.tax_class != "equity" or _NOT_EQUITY.search(r.scheme):
            out.excluded.append(f"{r.scheme} (sold {r.sale_date:%d %b %Y}): not an equity-oriented fund (gold, silver, "
                                f"fund of funds or overseas), so not in Schedule 112A. Report it under section 112.")
            continue
        lots.append(r)
    be = [r for r in lots if r.purchase_date <= GRANDFATHER]
    ae = [r for r in lots if r.purchase_date > GRANDFATHER]
    zero4 = Decimal(0)
    for r in sorted(be, key=lambda x: (x.scheme, x.sale_date, x.purchase_date)):
        units = _q4(r.units)
        price = _q4(r.sale_value / r.units) if r.units else zero4
        c6 = _rupees(units * price)
        c8 = _q4(r.cost)
        c10 = _q4(r.fmv_nav) if r.fmv_nav else None
        c11 = _rupees(units * c10) if c10 is not None else 0
        c9 = max(0, min(c6, c11))
        c7 = _rupees(max(zero4, c8, Decimal(c9)))
        isin = r.isin.upper() if re.fullmatch(r"IN[0-9A-Z]{10}", (r.isin or "").upper()) else "INNOTAVAILAB"
        if c10 is None:
            out.warnings.append(f"{r.scheme}: units bought {r.purchase_date:%d %b %Y} (before 1 Feb 2018) but the NAV on "
                                f"31 Jan 2018 was not found. Column 10 is left blank for the filer to enter; until then "
                                f"the cost used is the actual cost.")
        if isin == "INNOTAVAILAB":
            out.warnings.append(f"{r.scheme}: no ISIN in the CAS; INNOTAVAILAB entered. Add the ISIN before filing.")
        out.rows.append({"1a": "BE", "2": isin, "3": clean_112a_name(r.scheme), "4": units, "5": price, "6": c6, "7": c7,
                         "8": c8, "9": c9, "10": c10, "11": c11, "12": zero4, "13": c7, "14": c6 - c7})
    if ae:
        c6 = _rupees(sum(Decimal(str(r.sale_value)) for r in ae))
        c8 = _q4(sum(Decimal(str(r.cost)) for r in ae))
        c7 = _rupees(c8)
        out.rows.append({"1a": "AE", "2": "INNOTREQUIRD", "3": "CONSOLIDATED", "4": None, "5": None, "6": c6, "7": c7,
                         "8": c8, "9": 0, "10": None, "11": 0, "12": zero4, "13": c7, "14": c6 - c7})
    gain = sum(r.gain for r in lots)
    total = sum(x["14"] for x in out.rows)
    if abs(total - gain) > len(out.rows):
        out.warnings.append(f"Schedule 112A balance {inr(total)} differs from the lot-by-lot gains {inr(gain)} by more "
                            f"than rupee rounding. Check before filing.")
    return out


def from_cas_pdf(path, password: str, fy: str) -> Statement:
    import casparser
    return from_casparser(casparser.read_cas_pdf(str(path), password, output="dict"), fy)
