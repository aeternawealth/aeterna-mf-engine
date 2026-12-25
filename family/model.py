"""One family: its people, everything they hold, and the sums. No reading of files (statements.py), no opinions
(findings.py), no HTML (render.py)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from rebalance import config as RC
from rebalance import tax as T

from . import config as C
from .money import ESTIMATED, EXACT, INCOMPLETE, UNKNOWN, Figure, Return, add_months, add_up, joined

SHEET = "other.csv"


@dataclass
class Person:
    key: str                       # the first name, lower case
    name: str
    relation: str = ""
    birth_year: int | None = None
    gains_used: float | None = None     # long-term equity gains already taken this tax year, as the family told us
    gains_seen: float | None = None     # ... and as the statements show (mutual funds only)
    gains_unclear: bool = False         # a statement of theirs does not show what was redeemed this year

    def minor(self, on: date) -> bool | None:
        """under 18 on `on`; None when we cannot tell (no birth year for a child, or the year they turn 18)"""
        child = bool(re.search(r"\b(grand)?(son|daughter|child)\b(?!.in.law)|\bminor\b", self.relation, re.I))
        if self.birth_year is None:
            return None if child else False
        age = on.year - self.birth_year
        return True if age < 18 else None if age == 18 else False


@dataclass
class Item:
    """one thing the family holds"""
    kind: str
    name: str
    owners: list                   # Person keys; the first is the first holder
    value: float | None = None
    state: str = EXACT             # exact | estimated | unknown (value is None)
    as_of: date | None = None
    invested: float | None = None
    rate: float | None = None      # % a year
    matures: date | None = None
    next_date: date | None = None
    next_amount: float | None = None
    nominee: bool | None = None    # None: not known
    where: str = ""
    ref: str = ""                  # full folio or account number; used only to spot the same holding twice, never printed
    isin: str = ""
    source: str = ""
    # mutual funds only
    fund: object = None            # row of the fund book, or None
    lots: list = field(default_factory=list)
    exact_lots: bool = False
    units: float = 0.0
    nav: float = 0.0
    flows: list | None = None      # every rupee in and out since the start, or None when the record is not complete
    ret: Return = field(default_factory=lambda: Return(None))

    @property
    def held(self) -> Figure:
        return Figure(self.value, UNKNOWN if self.value is None else self.state)

    @property
    def category(self) -> str:
        return "" if self.fund is None else str(self.fund["category"])

    @property
    def tax_class(self) -> str | None:
        return None if self.fund is None else T.tax_class(self.fund)

    @property
    def same_fund_key(self) -> str:
        return str(self.fund["pair_key"]) if self.fund is not None else self.name.lower()


@dataclass
class Goal:
    name: str
    when: date | None
    amount: float | None


@dataclass
class Part:
    """a piece of a holding and when it can be reached"""
    item: Item
    bucket: str                    # now | year | later | unknown
    value: float | None
    on: date | None = None


@dataclass
class Family:
    name: str
    on: date
    people: list
    items: list
    goals: list = field(default_factory=list)
    monthly_expenses: float | None = None
    keep: list = field(default_factory=list)          # funds the family wants kept
    notes: list = field(default_factory=list)         # what we could not see or had to settle, in plain sentences
    book: object = None
    made_up: bool = False

    # ------------------------------------------------------------ people
    def person(self, key) -> Person:
        return next(p for p in self.people if p.key == key)

    def who(self, item: Item) -> str:
        names = [self.person(k).name for k in item.owners]
        return names[0] if len(names) == 1 else joined(names) + ", jointly"

    # ------------------------------------------------------------ the year the page looks at
    @property
    def months(self) -> list:
        """twelve calendar months from this one; thirteen when this one is more than half gone"""
        return [add_months(self.on, i) for i in range(13 if self.on.day > 15 else 12)]

    @property
    def horizon(self) -> date:
        return add_months(self.months[-1], 1) - timedelta(days=1)

    # ------------------------------------------------------------ sums
    @property
    def total(self) -> Figure:
        return add_up((i.value, i.held.state) for i in self.items)

    def by_kind(self) -> dict:
        out = {}
        for k in C.KINDS:
            xs = [i for i in self.items if i.kind == k]
            if xs:
                out[k] = add_up((i.value, i.held.state) for i in xs)
        return out

    def by_owner(self) -> list:
        """[(owner keys, Figure, items)]: each person alone, then each joint set. Every holding is in exactly one row."""
        rows = [((p.key,), [i for i in self.items if i.owners == [p.key]]) for p in self.people]
        joint = {}
        for i in self.items:
            if len(i.owners) > 1:
                joint.setdefault(tuple(sorted(i.owners)), []).append(i)
        rows = [r for r in rows if r[1]] + [(tuple(k), v) for k, v in joint.items()]
        return [(k, add_up((i.value, i.held.state) for i in v), v) for k, v in rows]

    def dates(self) -> tuple | None:
        ds = [i.as_of for i in self.items if i.as_of]
        return (min(ds), max(ds)) if ds else None

    # ------------------------------------------------------------ when the money can be reached
    def parts(self) -> list:
        out = []
        for i in self.items:
            out.extend(reach(i, self.on, self.horizon))
        return out

    def by_reach(self) -> dict:
        ps = self.parts()
        return {b: (add_up((p.value, p.item.state) for p in ps if p.bucket == b), [p for p in ps if p.bucket == b])
                for b in ("now", "year", "later", "unknown") if any(p.bucket == b for p in ps)}

    # ------------------------------------------------------------ long-term gain room, one person
    def gain_room(self, p: Person) -> dict | None:
        """What is left of the yearly tax-free long-term equity gain, and how much gain there is to take. None for a
        child under 18 (their gains count with a parent's) or when we cannot tell their age."""
        if p.minor(self.on) is not False:
            return None
        used = p.gains_used if p.gains_used is not None else None if p.gains_unclear else p.gains_seen
        limit = RC.TAX["equity"]["ltcg_exempt"]
        there, funds, unclear = 0.0, [], 0
        for i in self.items:
            if i.kind != "fund" or i.owners[0] != p.key or i.tax_class != "equity" or not i.nav:
                continue
            if not i.exact_lots:
                unclear += 1
                continue
            g = long_term_gain(i, self.on, self.book)
            if g is None:
                unclear += 1
            elif g > 0:
                there += g
                funds.append((i, g))
        return {"limit": limit, "used": used, "known": p.gains_used is not None, "left": max(0.0, limit - max(0.0, used or 0.0)),
                "there": there, "funds": sorted(funds, key=lambda x: -x[1]), "unclear": unclear}


def long_term_gain(i: Item, on: date, book) -> float | None:
    """gain in the units of an equity fund that are long-term and free to redeem today. None when a unit is from before
    February 2018 and we do not have the price of 31 January 2018 the law uses."""
    load = T.exit_load(i.fund.get("code"), i.category)
    lots = [l for l in i.lots if l.date and (on - l.date).days > RC.TAX["equity"]["lt_days"] and (on - l.date).days >= load["days"]
            and not (i.category == "ELSS" and (on - l.date).days < RC.ELSS_LOCK_DAYS)]
    if not lots:
        return 0.0
    old = book.nav_2018(i.fund.get("code")) if book else None
    if old is None and any(l.date <= RC.TAX["equity"]["grandfather_date"] for l in lots):
        return None
    sc = T.sell(lots, sum(l.units for l in lots), on, i.nav, cls="equity", category=i.category, code=i.fund.get("code"), grandfather_nav=old)
    return sc.lt_gain


def reach(i: Item, on: date, horizon: date) -> list:
    how = C.KINDS[i.kind][1]
    if how == "fund":
        if i.category != "ELSS":
            how = "now"
        elif not i.exact_lots or not i.nav or i.value is None:
            return [Part(i, "unknown", i.value)]
        else:
            parts, free = [], 0.0
            for l in i.lots:
                until = l.date + timedelta(days=RC.ELSS_LOCK_DAYS)
                v = l.units * i.nav
                if until <= on:
                    free += v
                else:
                    parts.append(Part(i, "year" if until <= horizon else "later", v, until))
            merged = {}
            for p in parts:
                m = merged.setdefault(p.bucket, Part(i, p.bucket, 0.0, p.on))
                m.value += p.value
                m.on = max(m.on, p.on)
            locked = sum(p.value for p in merged.values())
            out = list(merged.values())
            if free > 0.5:
                out.insert(0, Part(i, "now", i.value - locked))
            return out or [Part(i, "now", i.value)]
    if i.matures:
        return [Part(i, "now" if i.matures <= on else "year" if i.matures <= horizon else "later", i.value, i.matures)]
    return [Part(i, "now" if how == "now" else "unknown", i.value)]


# ------------------------------------------------------------------ the same holding seen twice
def once(items: list, who) -> tuple[list, list]:
    """A holding that appears in two statements (a joint folio in both holders' files, or the same folio in a registrar's
    and a depository's statement) is counted once. Same account number, same kind and same thing only; look-alikes with
    no number are left alone and mentioned. Returns (items, notes)."""
    notes, out, seen = [], [], {}
    for i in items:
        ref = "".join(c for c in i.ref.split("/")[0] if c.isalnum()).upper().lstrip("0")
        what = i.isin or i.same_fund_key + "|" + (str(i.fund["plan_type"]) if i.fund is not None else "")
        k = (i.kind, ref, what)
        if ref and k in seen and (seen[k].source != i.source or i.source == SHEET):
            j = seen[k]
            new = [o for o in i.owners if o not in j.owners]
            better = (i.value is not None, i.exact_lots, i.as_of or date.min) > (j.value is not None, j.exact_lots, j.as_of or date.min)
            owners = j.owners + new
            nominee = j.nominee if j.nominee is not None else i.nominee
            if better:
                out[out.index(j)] = i
                seen[k] = i
                j = i
            j.owners, j.nominee = owners, nominee
            notes.append(f"{j.name} is in two of the files we were given" + (f" ({who(j)})" if len(owners) > 1 else "") + ". It is counted once.")
            continue
        if ref:
            seen[k] = i
        out.append(i)
    for a in range(len(out)):
        for b in range(a + 1, len(out)):
            x, y = out[a], out[b]
            if (x.kind == y.kind and x.name.lower() == y.name.lower() and x.value is not None and x.value == y.value and x.matures == y.matures
                    and not (x.ref and y.ref)):
                notes.append(f"{x.name} is listed twice at the same value ({who(x)}; {who(y)}). We have counted both. "
                             "If it is one holding, tell us and we will take one out.")
    return out, notes


__all__ = ["Person", "Item", "Goal", "Part", "Family", "once", "reach", "long_term_gain", "EXACT", "ESTIMATED", "UNKNOWN", "INCOMPLETE"]
