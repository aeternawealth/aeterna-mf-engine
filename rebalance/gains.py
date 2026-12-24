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

Supported: sales from 1 Apr 2024 (FY 2024-25) on. Rules last checked: rebalance.config.TAX_CHECKED.
Privacy: nothing is written to disk here; the PAN is masked as soon as it is read."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from dateutil.relativedelta import relativedelta

from . import config as C
from . import data as D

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
        d = self.sale_date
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


def tax_class_for(scheme: str, isin: str = "", casparser_type: str = "") -> tuple[str, str]:
    """(tax class, how it was decided). Our fund data first; then the scheme name; then casparser's STT test."""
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
class Statement:
    investor: str
    pan_masked: str
    fy: str
    rows: list
    warnings: list = field(default_factory=list)
    classified_by: dict = field(default_factory=dict)   # scheme -> how its tax class was decided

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


def from_casparser(data, fy: str) -> Statement:
    """build the statement for FY 'YYYY-YY' from casparser's parsed CAS (CASData or dict)"""
    from casparser.analysis.gains import CapitalGainsReport, IncompleteCASError
    from casparser.types import CASData
    from .cas import mask_pan

    y0 = int(fy[:4])
    if y0 < FIRST_FY:
        raise ValueError(f"FY {fy}: only sales from FY {FIRST_FY}-{str(FIRST_FY + 1)[2:]} on are supported")
    if isinstance(data, dict):
        data = CASData(**data)
    info = data.investor_info
    pan = next((f.PAN for f in data.folios if getattr(f, "PAN", None)), "")
    try:
        rep = CapitalGainsReport(data)
    except IncompleteCASError:
        raise ValueError("This CAS starts after the first purchase in some folios (opening balance not zero). Download a "
                         "detailed CAS with the period set from inception (CAMS: 'Detailed', from 01-Jan-1990).") from None
    st = Statement(investor=getattr(info, "name", "") or "", pan_masked=mask_pan(pan), fy=fy, rows=[])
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
        if how.startswith("unknown") or how == "name" or how.startswith("STT"):
            st.warnings.append(f"{s}: tax class decided by {how}. Confirm the fund's equity share.")
    if not st.rows:
        st.warnings.append(f"No redemptions or switches out in FY {fy}.")
    return st


def from_cas_pdf(path, password: str, fy: str) -> Statement:
    import casparser
    return from_casparser(casparser.read_cas_pdf(str(path), password, output="dict"), fy)
