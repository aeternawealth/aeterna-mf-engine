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
    gains_unclear: bool = False         # a statement of theirs does not show the whole tax year so far
    born: date | None = None
    died: date | None = None
    resident: bool = True
    separate: bool | None = None        # their money is not in "what you can use"; None: a child's, a parent's or an HUF's
    will: bool | None = None
    will_where: str = ""
    will_to: str = ""
    takings: dict = field(default_factory=dict)      # {(folio, fund): (gain or None, statement covers the year, statement date)}

    @property
    def huf(self) -> bool:
        return bool(re.search(r"\bHUF\b", f"{self.relation} {self.name}", re.I))

    @property
    def own_line(self) -> bool:
        if self.separate is not None:
            return self.separate
        return self.huf or bool(re.search(r"\b(grand)?(mother|father|parents?|(son|daughter)(?!.in.law)|child)\b|\bminor\b", self.relation, re.I))

    def turns_18(self) -> date | None:
        return T.years_on(self.born, 18, leap_to_march=True) if self.born else None

    def minor(self, on: date) -> bool | None:
        """under 18 on `on`; None when we cannot tell (no birth year for a child, or only the year they turn 18)"""
        if self.born:
            return on < self.turns_18()
        child = bool(re.search(r"\b(grand)?(son|daughter|child)\b(?!.in.law)|\bminor\b", self.relation, re.I)) and not self.huf
        if self.birth_year is None:
            return None if child else False
        age = on.year - self.birth_year
        return True if age < 18 else None if age == 18 else False


@dataclass
class Item:
    """one thing the family holds, or owes"""
    kind: str
    name: str
    owners: list                   # Person keys; the first is the first holder
    value: float | None = None     # for a loan: what is still owed, as a positive amount
    state: str = EXACT             # exact | estimated | unknown (value is None)
    as_of: date | None = None
    invested: float | None = None  # what was put in for what is still held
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
    nominee_name: str = ""
    held_as: str = ""              # either or survivor | jointly | ...; as the paper says
    maturity_value: float | None = None
    paper_seen: date | None = None # the day our team saw the paper
    counts: bool = True            # money lent: do you expect it back?

    @property
    def block(self) -> str:
        return C.KINDS[self.kind][1]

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
    def direct(self) -> bool:
        return self.fund is not None and str(self.fund["plan_type"]) == "Direct"

    @property
    def index(self) -> bool:
        return self.category == "Index Fund"

    @property
    def same_fund_key(self) -> str:
        return str(self.fund["pair_key"]) if self.fund is not None else self.name.lower()

    @property
    def nominee_late(self) -> bool:
        return bool(re.match(r"late\b", self.nominee_name, re.I))


@dataclass
class Goal:
    name: str
    when: date | None
    amount: float | None


@dataclass
class Cover:
    """insurance that pays if something happens. It stands beside the total, never in it"""
    who: str                       # Person key
    kind: str                      # life | health | accident
    amount: float | None
    until: date | None = None
    name: str = ""
    nominee: str = ""
    where: str = ""


@dataclass
class Part:
    """a piece of a holding and when it can be reached"""
    item: Item
    bucket: str                    # a key of config.STEPS
    value: float | None
    on: date | None = None
    why: str = ""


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
    team: list = field(default_factory=list)          # for our team only: printed when the page is made, never on it
    cover: list = field(default_factory=list)
    contacts: list = field(default_factory=list)      # [(who, what for, number)]
    income: list = field(default_factory=list)        # [(Person key, what, rupees a month, what happens to it)]
    decisions: list = field(default_factory=list)     # [(date, what, why, look again)]
    corrections: list = field(default_factory=list)   # [(date, what)]
    jobs: list = field(default_factory=list)          # [(what, by)]
    told: dict = field(default_factory=dict)          # {"loans": True} when the family said there are none
    last: dict | None = None                          # the values of the page before this one

    # ------------------------------------------------------------ people
    def person(self, key) -> Person:
        return next(p for p in self.people if p.key == key)

    def who(self, item: Item) -> str:
        names = [self.person(k).name for k in item.owners]
        return names[0] if len(names) == 1 else joined(names) + ", jointly"

    def adults(self) -> list:
        return [p for p in self.people if not p.died and not p.huf and p.minor(self.on) is False]

    def own(self, item: Item) -> bool:
        """on its owner's own line: a child's, a parent's or an HUF's money"""
        return self.person(item.owners[0]).own_line

    def nominee_due(self, i: Item) -> bool:
        """whether this holding should have a nominee at all: not a child's, an HUF's or a late holder's"""
        p = self.person(i.owners[0])
        if i.nominee is None and i.kind in C.NO_NOMINEE:
            return False
        return i.kind not in ("loan", "lent") and p.minor(self.on) is not True and not p.huf and not p.died

    # ------------------------------------------------------------ the year the page looks at
    @property
    def months(self) -> list:
        """twelve calendar months from this one; thirteen when this one is more than half gone"""
        return [add_months(self.on, i) for i in range(13 if self.on.day > 15 else 12)]

    @property
    def horizon(self) -> date:
        return add_months(self.months[-1], 1) - timedelta(days=1)

    # ------------------------------------------------------------ sums
    def block(self, *names) -> list:
        return [i for i in self.items if i.block in names and i.counts]

    def add(self, items) -> Figure:
        return add_up((i.value, i.held.state) for i in items)

    @property
    def total(self) -> Figure:
        """the family's money: everything that is an investment or a balance. Not the home, jewellery or loans"""
        return self.add(self.block("money"))

    @property
    def owned(self) -> Figure:
        return self.add(self.block("money", "things", "lent"))

    @property
    def owed(self) -> Figure:
        return self.add(self.block("owed"))

    @property
    def net(self) -> tuple:
        """(rupees or None, 'exact' | 'about' | 'at least' | 'at most' | 'so far')"""
        a, b = self.owned, self.owed
        if a.value is None:
            return None, "exact"
        word = "so far" if a.missing and b.missing else "at least" if a.missing else "at most" if b.missing else \
            "about" if ESTIMATED in (a.state, b.state) else "exact"
        return a.value - (b.value or 0.0), word

    @property
    def is_net_worth(self) -> bool:
        """loans and the home have both been spoken about; until then it is only 'what we have seen'"""
        kinds = {i.kind for i in self.items}
        return ("loan" in kinds or bool(self.told.get("loans"))) and ("home" in kinds or bool(self.told.get("home")))

    def by_kind(self) -> dict:
        return {k: self.add(xs) for k in C.KINDS if (xs := [i for i in self.items if i.kind == k])}

    def by_owner(self) -> list:
        """[(owner keys, Figure of what is owned, items)]: each person alone, then each joint set. Every holding is in
        exactly one row; the Figure leaves loans out."""
        rows = [((p.key,), [i for i in self.items if i.owners == [p.key]]) for p in self.people]
        joint = {}
        for i in self.items:
            if len(i.owners) > 1:
                joint.setdefault(tuple(sorted(i.owners)), []).append(i)
        rows = [r for r in rows if r[1]] + [(tuple(k), v) for k, v in joint.items()]
        return [(k, self.add(i for i in v if i.block != "owed" and i.counts), v) for k, v in rows]

    def dates(self) -> tuple | None:
        ds = [i.as_of for i in self.items if i.as_of]
        return (min(ds), max(ds)) if ds else None

    def put_in(self) -> tuple:
        """(what was put in, what it is worth now, how many holdings, the money left out) where both are known"""
        xs = [i for i in self.block("money") if i.invested and i.value is not None]
        return sum(i.invested for i in xs), sum(i.value for i in xs), len(xs), (self.total.value or 0.0) - sum(i.value for i in xs)

    # ------------------------------------------------------------ when the money can be reached
    def parts(self) -> list:
        return [p for i in self.block("money") for p in reach(i, self.on)]

    def by_reach(self) -> dict:
        ps = self.parts()
        return {b: (add_up((p.value, p.item.state) for p in ps if p.bucket == b), [p for p in ps if p.bucket == b])
                for b in C.STEPS if any(p.bucket == b for p in ps)}

    def promised(self, days: int = 30) -> list:
        """payments that fall due in the next `days`, and any that are late"""
        end = self.on + timedelta(days=days)
        return [i for i in self.items if i.next_amount and i.next_date and i.next_date <= end and not self.own(i)]

    def usable(self) -> tuple:
        """(Figure, promised rupees, [(person, Figure)]): what could be in the bank within a week, less what is promised in
        30 days; and the same for each person whose money has its own line"""
        ps = [p for p in self.parts() if p.bucket in ("today", "week") and not self.person(p.item.owners[0]).died]
        f = add_up((p.value, p.item.state) for p in ps if not self.own(p.item))
        due = sum(i.next_amount for i in self.promised())
        own = [(q, add_up((p.value, p.item.state) for p in ps if p.item.owners[0] == q.key)) for q in self.people
               if q.own_line and any(p.item.owners[0] == q.key for p in ps)]
        return Figure(None if f.value is None else max(0.0, f.value - due), f.state, f.missing), due, own

    # ------------------------------------------------------------ long-term gain room, one person
    def gain_room(self, p: Person) -> dict | None:
        """What is left of the yearly tax-free long-term equity gain, and how much gain there is to take. None for a
        child under 18 (their gains count with a parent's), when we cannot tell their age, for someone who has died, and for
        someone who lives abroad (tax is taken before the money is paid)."""
        if p.minor(self.on) is not False or p.died or not p.resident:
            return None
        seen = None if p.gains_unclear else p.gains_seen
        used = p.gains_used if seen is None else seen if p.gains_used is None else max(seen, p.gains_used)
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
        return {"limit": limit, "used": used, "known": p.gains_used is not None and used == p.gains_used, "left": max(0.0, limit - max(0.0, used or 0.0)),
                "there": there, "funds": sorted(funds, key=lambda x: -x[1]), "unclear": unclear}


def before_2018(i: Item) -> bool:
    return any(l.date and l.date <= RC.TAX["equity"]["grandfather_date"] for l in i.lots)


def long_term_gain(i: Item, on: date, book) -> float | None:
    """gain in the units of an equity fund that are long-term and free to redeem today. None when a unit is from before
    February 2018 and we do not have the price of 31 January 2018 the law uses."""
    load = T.exit_load(i.fund.get("code"), i.category)
    lots = [l for l in i.lots if l.date and on >= T.long_term_from("equity", l.date) and (on - l.date).days >= load["days"]
            and not (i.category == "ELSS" and on < T.elss_free_on(l.date))]
    if not lots:
        return 0.0
    old = book.nav_2018(i.fund.get("code")) if book and before_2018(i) else None
    if old is None and before_2018(i):
        return None
    sc = T.sell(lots, sum(l.units for l in lots), on, i.nav, cls="equity", category=i.category, code=i.fund.get("code"), grandfather_nav=old)
    return sc.lt_gain


def reach(i: Item, on: date) -> list:
    """when the bank account would be credited, on the worst ordinary day"""
    step = C.KINDS[i.kind][2]
    if i.kind == "fund" and i.category == "ELSS":
        if not i.exact_lots or not i.nav or i.value is None:
            return [Part(i, "unknown", i.value, None, "each purchase is locked for three years")]
        locked: dict = {}
        for l in i.lots:
            until = T.elss_free_on(l.date)
            if until > on:
                locked[until] = locked.get(until, 0.0) + l.units * i.nav
        held = sum(locked.values())
        out = [Part(i, "date", held, max(locked), "the last of it")] if locked else []
        if i.value - held > 0.5:
            out.insert(0, Part(i, "week", i.value - held))
        return out
    if i.matures and i.matures <= on and i.kind not in ("fund", "share", "pms"):
        return [Part(i, "weeks", i.value, i.matures, "past its date, and not yet seen in the bank")]
    if step == "date" and not i.matures:
        step = "unknown"
    return [Part(i, step, i.value, i.matures if step in ("cond", "date") else None)]


# ------------------------------------------------------------------ the same holding seen twice
def ref_key(ref) -> str:
    return "".join(c for c in str(ref or "").split("/")[0] if c.isalnum()).upper().lstrip("0")


def _same(i: Item, j: Item) -> bool | None:
    """whether two holdings with one account number are the same thing; None when it cannot be told"""
    if i.isin and j.isin:
        return i.isin == j.isin
    if i.fund is not None and j.fund is not None:
        return i.same_fund_key == j.same_fund_key and i.direct == j.direct
    if i.name.lower() == j.name.lower():
        return True
    return None if i.kind == "fund" else False


def once(items: list, who) -> tuple[list, list, list, list]:
    """A holding that appears in two files (a joint folio in both holders' statements, a folio in a registrar's and a
    depository's statement, or a statement and other.csv) is counted once: same kind, same account number, same thing.
    One account number that we cannot settle is a problem to fix, never a guess. Look-alikes without a number are both
    counted and mentioned. Returns (items, notes for the page, notes for our team, problems)."""
    notes, team, bad, out = [], [], [], []
    for i in items:
        ref, twin = ref_key(i.ref), None
        for j in out if ref else []:
            if j.kind != i.kind or ref_key(j.ref) != ref or (j.source == i.source and i.source != SHEET):
                continue
            same = _same(i, j)
            if same is None:
                bad.append(f"The account ending {ref[-4:]} is in two files, as {j.name} and as {i.name}. We cannot tell whether that is one holding. "
                           "Use the same name in other.csv, or take one out")
            if same is not False:
                twin = j
                break
        if twin is None:
            out.append(i)
            continue
        better = (i.value is not None, i.exact_lots, i.as_of or date.min) > (twin.value is not None, twin.exact_lots, twin.as_of or date.min)
        a, b = (i, twin) if better else (twin, i)
        a.owners = twin.owners + [o for o in i.owners if o not in twin.owners]
        a.nominee = twin.nominee if twin.nominee is not None else i.nominee
        for f in ("nominee_name", "held_as", "isin", "paper_seen"):
            setattr(a, f, getattr(a, f) or getattr(b, f))
        if b.source == SHEET and b.where:
            a.where = b.where
        if better:
            out[out.index(twin)] = i
        notes.append(f"{a.name} is in two of the files we were given" + (f" ({who(a)})" if len(a.owners) > 1 else "") + ". It is counted once.")
    for a in range(len(out)):
        for b in range(a + 1, len(out)):
            x, y = out[a], out[b]
            if x.kind != y.kind or x.value is None or y.value is None or (x.ref and y.ref):
                continue
            if x.name.lower() == y.name.lower() and x.value == y.value and x.matures == y.matures:
                notes.append(f"{x.name} is listed twice at the same value ({who(x)}; {who(y)}). We have counted both. "
                             "If it is one holding, tell us and we will take one out.")
            elif x.kind == "fund" and x.same_fund_key == y.same_fund_key and set(x.owners) & set(y.owners):
                team.append(f"{x.name} ({who(x)}) is listed twice, at {x.value:,.0f} and {y.value:,.0f}, and one has no folio number. Both are counted. "
                            "Put the folio in the ref column if it is one holding.")
    return out, notes, team, bad


__all__ = ["Person", "Item", "Goal", "Cover", "Part", "Family", "once", "reach", "long_term_gain", "EXACT", "ESTIMATED", "UNKNOWN", "INCOMPLETE"]
