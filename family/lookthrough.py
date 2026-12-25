"""Seeing through funds to the companies inside them.

Adapted from Chavanni (src/chavanni/core/analytics/lookthrough.py, https://github.com/shantanugoel/chavanni):

    MIT License. Copyright (c) 2026 Shantanu Goel
    Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
    documentation files, to deal in the Software without restriction, subject to the above copyright notice and this
    permission notice being included in all copies or substantial portions of the Software. The Software is provided
    "as is", without warranty of any kind. Full text: THIRD_PARTY_NOTICES.md.

Taken: the overlap formula SEBI set out in February 2026 (sum of the smaller weight of each company share two funds have
in common), the effective number of holdings, reading the security type from the ISIN, and saying how much could be seen.
Changed: plain dicts of weights from our own monthly portfolios instead of their database rows; share classes of one
company are added together; funds with hedged positions are left out rather than overstated."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .config import HEDGED


def company_key(isin: str) -> str | None:
    """one key per company: an Indian company share is IN + E or 9 + issuer (4) + 01. None for anything that is not a
    company share (debt, trust units, fund units). A foreign ISIN is its own key."""
    s = str(isin or "").strip().upper()
    if len(s) != 12 or not s.isalnum():
        return None
    if s.startswith("IN"):
        return s[3:7] if s[2] in "E9" and s[7:9] == "01" else None
    return s


def shares_only(weights) -> dict:
    """{company: weight} from {isin: weight}"""
    out: dict = {}
    for isin, w in weights.items():
        k = company_key(isin)
        if k and w > 0:
            out[k] = out.get(k, 0.0) + float(w)
    return out


def overlap(a, b) -> tuple[float, int]:
    """(share in common 0-1, number of common companies) of two funds' weights: sum of min(weight in A, weight in B)"""
    a, b = shares_only(a), shares_only(b)
    common = a.keys() & b.keys()
    return min(1.0, math.fsum(min(a[k], b[k]) for k in common)), len(common)


def effective_number(values) -> float | None:
    """how many equal holdings would be as spread out as these: 1 / sum of squared shares"""
    v = [x for x in values if x > 0]
    t = math.fsum(v)
    return t * t / math.fsum(x * x for x in v) if v else None


@dataclass
class Company:
    key: str
    name: str
    direct: float = 0.0
    funds: float = 0.0
    via: list = field(default_factory=list)          # (fund name, rupees)

    @property
    def total(self):
        return self.direct + self.funds


@dataclass
class Seen:
    companies: list                # Company, largest first
    seen: float                    # rupees of shares we could see
    unseen: list                   # (name, value or None, why)
    effective: float | None


def see_through(shares, funds, book) -> Seen:
    """shares: [(name, isin, value)]; funds: [(name, fund row, value)]. `book` gives weights(pair_key) and
    company_name(isin). A value of None is listed as unseen, never counted as nought."""
    comp: dict = {}
    unseen: list = []

    def at(key, name):
        return comp.setdefault(key, Company(key, name))

    for name, isin, value in shares:
        key = company_key(isin) or book.company_by_name(name)
        if value is None:
            unseen.append((name, None, "its value is not known"))
            continue
        c = at(key or "name:" + name.lower(), name)
        c.direct += value
    for name, row, value in funds:
        if row is None:
            unseen.append((name, value, "it is not in our fund data"))
            continue
        if row["asset_class"] == "Debt":
            continue
        if row["category"] in HEDGED:
            unseen.append((name, value, "part of its shares are hedged"))
            continue
        w = book.weights(row["pair_key"])
        if not w:
            unseen.append((name, value, "its portfolio is not in our data"))
            continue
        if value is None:
            unseen.append((name, None, "its value is not known"))
            continue
        names = {company_key(i): i for i in w}
        for key, share in shares_only(w).items():
            c = at(key, book.company_name(names[key]) or names[key])
            c.funds += value * share
            c.via.append((name, value * share))
    cs = sorted(comp.values(), key=lambda c: -c.total)
    return Seen(cs, math.fsum(c.total for c in cs), unseen, effective_number([c.total for c in cs]))
