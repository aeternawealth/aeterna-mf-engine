"""Tax lots and the cost of selling: FIFO lots, short/long-term gains, the yearly LTCG exemption, grandfathering
(units bought on or before 31 Jan 2018), exit loads and the ELSS lock-in. Rules: config.TAX."""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from . import config as C


@dataclass
class Lot:
    date: date | None        # None = unknown purchase date (holdings exports without transactions)
    units: float
    cost: float              # per unit, incl. stamp duty


@dataclass
class Slice:
    """part of a lot sold"""
    lot_date: date | None
    units: float
    basis: float             # per unit, after grandfathering
    proceeds: float
    gain: float
    days: int | None
    term: str                # "ST", "LT" or "?" (date unknown)
    load: float
    locked: bool             # ELSS units still in their 3-year lock-in


@dataclass
class SaleCost:
    slices: list = field(default_factory=list)
    proceeds: float = 0.0
    load: float = 0.0
    load_undated: float = 0.0     # part of `load` on lots with no purchase date (charged only in the short-term case)
    st_gain: float = 0.0
    lt_gain: float = 0.0
    unknown_gain: float = 0.0
    locked_units: float = 0.0

    @property
    def gain(self):
        return self.st_gain + self.lt_gain + self.unknown_gain


def fy_start(d: date) -> date:
    return date(d.year if d.month >= 4 else d.year - 1, 4, 1)


def tax_class(fund) -> str:
    t = None if fund is None else fund.get("tax")
    return t if t in ("equity", "debt", "other") else "equity"


@lru_cache(maxsize=1)
def _load_overrides() -> dict:
    p = Path(__file__).with_name("exit_loads.csv")
    if not p.exists():
        return {}
    with open(p) as fh:
        return {int(r["code"]): {"pct": float(r["pct"]), "days": int(r["days"])} for r in csv.DictReader(fh)}


def exit_load(code, category) -> dict:
    try:
        o = _load_overrides().get(int(code))
    except (TypeError, ValueError):
        o = None
    return o or C.EXIT_LOAD_BY_CATEGORY.get(category, C.EXIT_LOAD_DEFAULT)


def years_on(d: date, n: int, *, leap_to_march: bool = False) -> date:
    """the same day n calendar years later; 29 February becomes 28 February (or 1 March)"""
    try:
        return d.replace(year=d.year + n)
    except ValueError:
        return date(d.year + n, 3, 1) if leap_to_march else date(d.year + n, 2, 28)


def long_term_from(cls: str, lot_date: date) -> date:
    """the first day units bought on lot_date are long-term: held for MORE than 12 (or 24) calendar months. A count of 365
    days is one day early whenever the year holds a 29 February. The same rule as gains.classify."""
    return years_on(lot_date, C.TAX[cls]["lt_years"]) + timedelta(days=1)


def elss_free_on(lot_date: date) -> date:
    """the first day an ELSS purchase can be redeemed: three calendar years on"""
    return years_on(lot_date, C.ELSS_LOCK_YEARS, leap_to_march=True)


def sell(lots: list[Lot], units: float, on: date, nav: float, *, cls: str = "equity", category: str = "",
         code=None, grandfather_nav: float | None = None) -> SaleCost:
    """sell `units` first-in-first-out from `lots` (not modified) at `nav` on date `on`"""
    out = SaleCost()
    load = exit_load(code, category)
    elss = category == "ELSS"
    left = units
    for lot in sorted(lots, key=lambda l: (l.date is None, l.date or date.max)):
        if left <= 1e-9:
            break
        u = min(lot.units, left)
        left -= u
        days = (on - lot.date).days if lot.date else None
        basis = lot.cost
        if (cls == "equity" and lot.date and lot.date <= C.TAX["equity"]["grandfather_date"] and grandfather_nav):
            basis = max(lot.cost, min(grandfather_nav, nav))
        if days is None:
            term = "?"
        else:
            term = "LT" if on >= long_term_from(cls, lot.date) else "ST"
        if cls == "debt" and lot.date and lot.date >= C.TAX["debt"]["slab_from"]:
            term = "ST"                     # slab rate whatever the holding period
        ld = u * nav * load["pct"] if (days is None and load["pct"] > 0) or (days is not None and days < load["days"]) else 0.0
        locked = bool(elss and (days is None or on < elss_free_on(lot.date)))
        s = Slice(lot.date, u, basis, u * nav, u * (nav - basis), days, term, ld, locked)
        out.slices.append(s)
        out.proceeds += s.proceeds
        out.load += ld
        if days is None:
            out.load_undated += ld
        if locked:
            out.locked_units += u
        if term == "ST":
            out.st_gain += s.gain
        elif term == "LT":
            out.lt_gain += s.gain
        else:
            out.unknown_gain += s.gain
    return out


def tax_due(sc: SaleCost, cls: str, slab: float, exempt_left: float, unknown_as: str = "ST") -> dict:
    """tax on one sale (incl. cess). Losses: short-term offsets short- then long-term gains; long-term offsets long-term.
    `unknown_as` decides how lots with no purchase date are treated (report both to bracket the cost)."""
    st, lt = sc.st_gain, sc.lt_gain
    if unknown_as == "ST":
        st += sc.unknown_gain
    else:
        lt += sc.unknown_gain
    if st < 0:
        lt += st
        st = 0.0
    lt_taxable, used = lt, 0.0
    if cls == "equity":
        if lt > 0:
            used = min(lt, exempt_left)
            lt_taxable = lt - used
        rate_st, rate_lt = C.TAX["equity"]["stcg"], C.TAX["equity"]["ltcg"]
    elif cls == "debt":
        rate_st, rate_lt = slab, C.TAX["debt"]["ltcg_old"]
    else:
        rate_st, rate_lt = slab, C.TAX["other"]["ltcg"]
    tax = max(st, 0) * rate_st + max(lt_taxable, 0) * rate_lt
    tax *= 1 + C.TAX["cess"]
    return {"tax": tax, "exempt_used": used, "st_gain": st, "lt_gain": lt}


def cheaper_on(lots: list[Lot], on: date, nav: float, *, cls: str = "equity", category: str = "", code=None) -> date | None:
    """the date by which every lot with a gain is past all its cost steps (long-term status, exit-load window, ELSS
    lock-in): from then on the whole holding is cheap to sell. None if that is already true."""
    load = exit_load(code, category)
    last = None
    for l in lots:
        if not l.date or nav <= l.cost:
            continue
        steps = [l.date + timedelta(days=load["days"]) if load["days"] else None]
        if not (cls == "debt" and l.date >= C.TAX["debt"]["slab_from"]):
            steps.append(long_term_from(cls, l.date))
        if category == "ELSS":
            steps.append(elss_free_on(l.date))
        d = max((x for x in steps if x), default=None)
        if d and d > on and (last is None or d > last):
            last = d
    return last


def mature_units(lots: list[Lot], on: date, *, cls: str = "equity", category: str = "", code=None) -> float:
    """units already past their exit-load window, long-term and out of any lock-in (cheap to sell now)"""
    load = exit_load(code, category)
    u = 0.0
    for l in lots:
        if not l.date:
            continue
        d = (on - l.date).days
        lt = cls == "debt" and l.date >= C.TAX["debt"]["slab_from"] or on >= long_term_from(cls, l.date)
        if d >= load["days"] and lt and not (category == "ELSS" and on < elss_free_on(l.date)):
            u += l.units
    return u


# Transaction types as casparser names them. A row typed REVERSAL undoes an earlier row: negative units undo a purchase
# (a bounced SIP instalment, a dishonoured cheque), positive units undo a redemption (a rejected redemption).
PURCHASE_TYPES = {"PURCHASE", "PURCHASE_SIP", "SWITCH_IN", "SWITCH_IN_MERGER", "DIVIDEND_REINVEST"}
SALE_TYPES = {"REDEMPTION", "SWITCH_OUT", "SWITCH_OUT_MERGER"}
UNITS_TOL = 0.0015            # a CAS prints units to 3 decimals
AMOUNT_TOL = 0.015            # and amounts to 2


def _f(x) -> float:
    try:
        return float(x or 0)
    except (TypeError, ValueError):
        return 0.0


def _kind(t: dict) -> str:
    v = t.get("type")
    return str(getattr(v, "value", v) or "").upper()


def match_reversals(txs: list[dict]) -> tuple[set, list, list]:
    """Pair every REVERSAL row with the row it undoes, within one scheme of one folio.

    `txs`: [{date, units, amount, nav, type}]. Returns (drop, reduce, warnings):
    - drop: indices of rows to remove (an exact pair: the reversal and the row it undoes);
    - reduce: [(target, reversal, pro_rata)]: the target row keeps `target.units + reversal.units` units; its amount
      becomes `target.amount + reversal.amount` (pro_rata False) or is scaled with the units (pro_rata True); the
      reversal row is dropped too (it is in `drop`);
    - warnings: plain-language notes for anything not matched exactly.

    The row undone is the nearest earlier (or same-day) row of the opposite kind, not yet undone, chosen in this order:
    1. same units and amount (to the CAS's printed precision): the usual case, a bounced SIP or a rejected redemption;
    2. same NAV and more units than the reversal: a partial reversal, the row shrinks by the reversal's units and amount;
    3. purchase reversals only: any earlier purchase with enough units, at that purchase's own cost per unit, with a
       warning that the lot dates need checking.
    A redemption reversal with no match stays as it is (a purchase-like row, as casparser treats it), with a warning."""
    order = sorted(range(len(txs)), key=lambda i: (txs[i]["date"], i))
    rem_u = {i: _f(txs[i].get("units")) for i in order}
    rem_a = {i: _f(txs[i].get("amount")) for i in order}
    drop: set = set()
    reduce: list = []
    warns: list = []
    for i in order:
        t = txs[i]
        if _kind(t) != "REVERSAL" or abs(rem_u[i]) < 1e-9:
            continue
        u, a, nav, day = rem_u[i], rem_a[i], _f(t.get("nav")), t["date"]
        undo_sale = u > 0

        def candidate(j):
            if j == i or j in drop or txs[j]["date"] > day or _kind(txs[j]) == "REVERSAL":
                return False
            k = _kind(txs[j])
            if undo_sale:
                return rem_u[j] < -1e-9 and (k in SALE_TYPES or not k)
            return rem_u[j] > 1e-9 and (k in PURCHASE_TYPES or not k)

        cands = sorted((j for j in order if candidate(j)), key=lambda j: (txs[j]["date"], j), reverse=True)
        what = "redemption" if undo_sale else "purchase"
        when = f"{day:%d %b %Y}" if hasattr(day, "strftime") else str(day)
        exact = next((j for j in cands if abs(rem_u[j] + u) <= UNITS_TOL and abs(rem_a[j] + a) <= AMOUNT_TOL), None)
        if exact is not None:
            drop.update((i, exact))
            continue
        same_nav = next((j for j in cands if nav and abs(_f(txs[j].get("nav")) - nav) <= 0.00011
                         and abs(rem_u[j]) > abs(u) + UNITS_TOL), None)
        if same_nav is not None:
            reduce.append((same_nav, i, False))
            drop.add(i)
            rem_u[same_nav] += u
            rem_a[same_nav] += a
            j = txs[same_nav]["date"]
            warns.append(f"partial reversal on {when} ({abs(u):,.3f} units) taken off the {what} of "
                         f"{j:%d %b %Y} at the same NAV.")
            continue
        enough = None if undo_sale else next((j for j in cands if rem_u[j] >= abs(u) - UNITS_TOL), None)
        if enough is not None:
            reduce.append((enough, i, True))
            drop.add(i)
            old = rem_u[enough]
            rem_u[enough] += u
            rem_a[enough] *= rem_u[enough] / old
            j = txs[enough]["date"]
            warns.append(f"reversal on {when} ({abs(u):,.3f} units, amount {abs(a):,.2f}) matches no purchase by units, "
                         f"amount or NAV; taken off the nearest earlier purchase ({j:%d %b %Y}). Check the lot dates "
                         f"against the RTA statement.")
            continue
        if undo_sale:
            warns.append(f"reversal on {when} adds back {u:,.3f} units but matches no redemption; kept as units bought "
                         f"that day. Check against the RTA statement.")
        else:
            warns.append(f"reversal on {when} removes {abs(u):,.3f} units but matches no purchase with enough units; "
                         f"treated as a sale (oldest units first). Check the lot dates against the RTA statement.")
    return drop, reduce, warns


def cancel_reversals(transactions: list[dict], warnings: list | None = None) -> list[dict]:
    """the transactions with every matched reversal applied (copies; the input is not changed). See match_reversals."""
    drop, reduce, warns = match_reversals(transactions)
    out = {i: dict(t) for i, t in enumerate(transactions)}
    for target, rev, pro_rata in reduce:
        t, r = out[target], transactions[rev]
        u0 = _f(t.get("units"))
        t["units"] = u0 + _f(r.get("units"))
        t["amount"] = _f(t.get("amount")) * (t["units"] / u0) if pro_rata else _f(t.get("amount")) + _f(r.get("amount"))
    for i in sorted(drop):
        out.pop(i, None)
    if warnings is not None:
        warnings.extend(warns)
    return [out[i] for i in sorted(out)]


def lots_fifo(transactions: list[dict], warnings: list | None = None) -> list[Lot]:
    """build open lots from transactions [{date, units, nav, amount, type}]: purchases add a lot, redemptions consume
    the oldest units first, and a REVERSAL cancels the row it undoes (match_reversals) instead of being sold FIFO.
    Notes on reversals that did not match exactly are appended to `warnings`."""
    lots: list[Lot] = []
    txs = cancel_reversals(transactions, warnings)
    for t in sorted(txs, key=lambda t: t["date"]):
        u = float(t.get("units") or 0)
        if abs(u) < 1e-9:
            continue
        if u > 0:
            amt = float(t.get("amount") or 0)
            cost = (amt / u) if amt > 0 else float(t.get("nav") or 0)
            lots.append(Lot(t["date"], u, cost))
        else:
            need = -u
            while need > 1e-6 and lots:
                if lots[0].units <= need + 1e-6:
                    need -= lots[0].units
                    lots.pop(0)
                else:
                    lots[0].units -= need
                    need = 0
    return [l for l in lots if l.units > 1e-6]
