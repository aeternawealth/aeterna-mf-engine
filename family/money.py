"""Rupees, dates and the money-weighted return.

xirr() is adapted from Chavanni (src/chavanni/core/analytics/returns.py, https://github.com/shantanugoel/chavanni):

    MIT License. Copyright (c) 2026 Shantanu Goel
    Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
    documentation files, to deal in the Software without restriction, subject to the above copyright notice and this
    permission notice being included in all copies or substantial portions of the Software. The Software is provided
    "as is", without warranty of any kind. Full text: THIRD_PARTY_NOTICES.md.

What changed here: plain floats, a finer grid of brackets, and a stream with more than one possible answer returns none
(theirs returns the answer nearest 12% with a warning; a family should not be shown a guess).

The four states of a figure are Chavanni's idea too: exact, estimated, unknown, incomplete. Unknown is shown as unknown,
never as nought."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date

EXACT, ESTIMATED, UNKNOWN, INCOMPLETE = "exact", "estimated", "unknown", "incomplete"
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


@dataclass(frozen=True)
class Figure:
    """an amount and how far it can be trusted; `value` is None when nothing at all is known"""
    value: float | None
    state: str = EXACT
    missing: int = 0              # how many parts have no figure


def add_up(items) -> Figure:
    """total of (value, state) pairs. A part with no value makes the total incomplete; it is never counted as nought."""
    items = list(items)
    known = [(v, s) for v, s in items if v is not None]
    missing = len(items) - len(known)
    if not known:
        return Figure(None, UNKNOWN, missing) if items else Figure(0.0)
    total = math.fsum(v for v, _ in known)
    if missing:
        return Figure(total, INCOMPLETE, missing)
    return Figure(total, ESTIMATED if any(s == ESTIMATED for _, s in known) else EXACT)


def inr(x) -> str:
    """₹ with Indian digit grouping: ₹7,36,500"""
    n = round(float(x))
    sign, d = ("-" if n < 0 else ""), str(abs(n))
    if len(d) > 3:
        head, tail = d[:-3], d[-3:]
        d = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head) + "," + tail
    return f"{sign}₹{d}"


def words(fig: Figure) -> str:
    """the figure as the page prints it"""
    if fig.value is None:
        return "not known"
    if fig.state == ESTIMATED:
        return "about " + inr(round(fig.value, -3) if fig.value >= 1e5 else fig.value)
    return ("at least " if fig.state == INCOMPLETE else "") + inr(fig.value)


def short(v) -> str:
    """₹4.86 crore, ₹32 lakh, ₹45,000: for a first look, never for a sum"""
    a = abs(v)
    if a < 1e5:
        return inr(v)
    x, u = (a / 1e7, "crore") if a >= 0.9995e7 else (a / 1e5, "lakh")
    t = f"{x:.2f}" if u == "crore" else f"{x:.1f}"
    if x >= 1000:
        t = inr(x)[1:]
    return f"{'-' if v < 0 else ''}₹{t.rstrip('0').rstrip('.') if '.' in t else t}\u00a0{u}"


def rounded(fig: Figure) -> str:
    """the figure for a heading or a picture: at least ₹1.32 crore"""
    if fig.value is None:
        return "not known"
    return {ESTIMATED: "about ", INCOMPLETE: "at least "}.get(fig.state, "") + short(fig.value)


def tiny(v) -> tuple:
    """(₹12.3, crore): at most four digits, for a label that has one narrow column to stand in"""
    if v < 1000:
        return inr(v), ""
    x, u = (v / 1e7, "crore") if v >= 0.9995e7 else (v / 1e5, "lakh")
    t = inr(x)[1:] if x >= 99.95 else f"{x:.1f}" if x >= 9.995 or (u == "lakh" and x >= 0.995) else f"{x:.2f}"
    return "₹" + (t.rstrip("0").rstrip(".") if "." in t else t), u


def long_date(d: date) -> str:
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def month_year(d: date) -> str:
    return f"{MONTHS[d.month - 1]} {d.year}"


def add_months(d: date, n: int) -> date:
    """the first day of the month n months after d's month"""
    m = d.year * 12 + d.month - 1 + n
    return date(m // 12, m % 12 + 1, 1)


def joined(parts, last="and") -> str:
    parts = list(parts)
    return parts[0] if len(parts) == 1 else "" if not parts else ", ".join(parts[:-1]) + f" {last} " + parts[-1]


# ------------------------------------------------------------------ return on the money put in
@dataclass(frozen=True)
class Return:
    rate: float | None            # 0.124 = 12.4%; None when it cannot be worked out
    yearly: bool = False          # False: the whole gain so far (under a year), not a yearly rate


_GRID = [-0.999, -0.95, -0.85, -0.75, -0.6, -0.5, -0.35, -0.25, -0.15, -0.1, -0.05, 0.0, 0.04, 0.08, 0.12, 0.16, 0.2, 0.3, 0.45, 0.6, 1.0,
         2.0, 5.0, 10.0, 25.0, 100.0]


def _npv(rate, pts):
    try:
        return math.fsum(a / (1.0 + rate) ** t for t, a in pts)
    except (OverflowError, ZeroDivisionError):        # a century or more at -99.9%: no bracket there
        return math.nan


def xirr(flows) -> Return:
    """money-weighted return of [(date, amount)]: money put in is negative, money back (and today's value) positive.
    Same-day flows are netted. Under a year it is the plain gain, not a yearly rate. None when there is no answer (all
    flows one way, or all on one day) or more than one."""
    by_day: dict = {}
    for d, a in flows:
        by_day[d] = by_day.get(d, 0.0) + float(a)
    f = [(d, a) for d, a in sorted(by_day.items()) if abs(a) > 1e-9]
    if len(f) < 2 or not (any(a > 0 for _, a in f) and any(a < 0 for _, a in f)):
        return Return(None)
    start = f[0][0]
    if (f[-1][0] - start).days < 365:
        put_in = -math.fsum(a for _, a in f if a < 0)
        return Return(math.fsum(a for _, a in f) / put_in)
    pts = [((d - start).days / 365.0, a) for d, a in f]
    vals = [(g, _npv(g, pts)) for g in _GRID]
    roots = [g for g, v in vals if v == 0.0]
    for (lo, flo), (hi, fhi) in zip(vals, vals[1:]):
        if not flo * fhi < 0:
            continue
        for _ in range(100):
            mid = (lo + hi) / 2
            fm = _npv(mid, pts)
            if fm == 0 or hi - lo < 1e-10:
                break
            if flo * fm < 0:
                hi = mid
            else:
                lo, flo = mid, fm
        roots.append((lo + hi) / 2)
    return Return(roots[0], True) if len(roots) == 1 else Return(None)
