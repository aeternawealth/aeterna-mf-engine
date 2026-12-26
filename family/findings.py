"""What needs attention, worked out from the family's own figures. Each finding is a plain sentence with a figure in it, why
it matters, and what we would do. Nothing is said unless a figure on the page backs it.

Fund marks are the rebalance tool's (rebalance.plan.judge), put in two words: Keep and Review. This page is a record, so
it never says where new money should go."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta

from rebalance import config as RC
from rebalance import plan as P
from rebalance import tax as T
from rebalance.cas import Holding, Portfolio

from . import config as C
from . import lookthrough as L
from .model import before_2018
from .money import ESTIMATED, add_months, add_up, inr, joined, long_date, month_year


@dataclass
class Finding:
    key: str
    title: str                     # one sentence; the figure that matters is marked by [[ ]]
    why: str
    do: str
    rows: list = field(default_factory=list)      # (what, figure)
    weight: float = 0.0            # higher comes first
    basis: str = ""                # where the figures come from and their date
    by: str = ""                   # when, and who does it


# ------------------------------------------------------------------ marks
@dataclass
class Mark:
    word: str                      # Keep | Review
    line: str                      # why, in a few words
    crowded: bool = False


def _n(x):
    try:
        return int(x) if x == x else None
    except (TypeError, ValueError):
        return None


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def rank_line(row) -> str:
    r, n = _n(row.get("peer_rank")), _n(row.get("peer_count"))
    return f"{ordinal(r)} of {n} in {row['peer_group']}" if r and n else ""


def marks(fam) -> dict:
    """{same_fund_key: Mark}. One fund in several folios, or as both a Regular and a Direct plan, is judged once, on its
    full value."""
    groups: dict = {}
    for i in fam.items:
        if i.kind == "fund" and i.fund is not None:
            groups.setdefault(i.same_fund_key, []).append(i)
    holdings = {}
    for k, xs in groups.items():
        row = next((x for x in xs if not x.direct), xs[0]).fund
        holdings[k] = Holding(str(row["name"]), row["plan_type"], sum(x.units for x in xs), xs[0].nav, sum(x.value or 0.0 for x in xs),
                              sum(x.invested or 0.0 for x in xs), [l for x in xs for l in x.lots], code=int(row["code"]), fund=row)
    port = Portfolio("", "", fam.on, list(holdings.values()), "")
    # small unrated funds are judged against everything the family holds in funds, as in the written review
    vs = {id(v.h): v for v in P.judge(port, P.Client(keep=fam.keep))}
    out = {}
    for k, h in holdings.items():
        v, xs = vs[id(h)], groups[k]
        codes = [c for c, _ in v.reasons]
        tier = str(h.fund.get("tier") or "")
        if "keep" in codes:
            m = Mark("Keep", "You asked us to keep it.")
        elif any(x.index for x in xs):
            m = Mark("Keep", "We track it.")
        elif v.action == "exit" and tier in RC.EXIT_TIERS:
            m = Mark("Review", "Among the weakest of its kind in our ratings.")
        elif all(x.direct for x in xs):
            m = Mark("Keep", "We track it.")
        elif v.action == "deploy":
            m = Mark("Keep", "Ready money.")
        elif v.action == "exit" and tier == "Unrated":
            m = Mark("Review", "Too new to rate, and too small to matter.")
        elif v.action == "exit":
            m = Mark("Review", "One of too many funds doing the same job.", True)
        else:
            m = Mark("Keep", {"A+": "Rated well.", "A": "Rated well.", "B": "In the middle of its kind.", "Unrated": "Too new to rate."}.get(tier, "We track it."))
        out[k] = m
    return out


# ------------------------------------------------------------------ helpers
def ready_items(fam) -> list:
    """money that is kept ready by its nature: savings accounts and liquid-type funds"""
    return [i for i in fam.items if i.kind == "savings" or (i.kind == "fund" and i.category in C.ALREADY_READY)]


def dues(fam, kinds=None) -> list:
    """one-off payments that fall due inside the page's year, late ones included, earliest first. A loan's monthly
    instalment is not one of them: it is part of what the family spends in a month"""
    xs = [i for i in fam.items if i.next_date and i.kind != "loan" and i.next_date <= fam.horizon and (kinds is None or i.kind in kinds)]
    return sorted(xs, key=lambda i: i.next_date)


def by(fam, days, who="") -> str:
    d = fam.on + timedelta(days=days)
    return f"By {d.day} {month_year(d).split()[0]}{'. ' + who if who else ''}."


def next_sitting(fam) -> date:
    """the first of June or December after this month"""
    return next(m for k in range(1, 8) if (m := add_months(fam.on, k)).month in (6, 12))


def see(fam) -> L.Seen:
    shares = [(i.name, i.isin, i.value) for i in fam.items if i.kind == "share"]
    funds: dict = {}
    for i in fam.items:
        if i.kind == "fund":
            k = i.same_fund_key
            n, row, v = funds.get(k, (i.name, i.fund, 0.0))
            funds[k] = (n, row, None if v is None or i.value is None else v + i.value)
    return L.see_through(shares, list(funds.values()), fam.book)


def stale(fam) -> list:
    """[(item, days old)] of figures older than we would like for their kind"""
    out = [(i, (fam.on - i.as_of).days) for i in fam.items if i.as_of and i.counts and (fam.on - i.as_of).days > C.KINDS[i.kind][3]]
    return sorted(out, key=lambda x: -x[1])


def pct(x) -> str:
    return f"{x * 100:.0f}%" if x >= 0.0995 else f"{x * 100:.1f}%"


def _with(fam, i):
    return f"{i.name}{', Direct plan' if i.direct else ''} ({fam.who(i)})"


def _some(rows) -> list:
    """a long list, cut short and saying so"""
    return rows if len(rows) <= C.ROWS + 1 else rows[:C.ROWS] + [(f"and {len(rows) - C.ROWS} more", "")]


def _low(s):
    """'College fees' inside a sentence; 'MBA fees' stays as it is"""
    return s[:1].lower() + s[1:] if s[1:2].islower() else s


def _count(n, one, many=None):
    words = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
    return f"{words[n] if n < 10 else n} {one if n == 1 else many or one + 's'}"


def _cap(s):
    return s[:1].upper() + s[1:]


# ------------------------------------------------------------------ the findings
def find(fam) -> list:
    out = []
    mk = marks(fam)
    for f in (_died, _ready, _overdue, _nominee, _clash, _aif, _short, _review, _company, _idle, _matures, _twice, _overlaps, _gain_room, _will, _stale, _jobs):
        got = f(fam, mk)
        if got:
            got.rows = _some(got.rows)
            out.append(got)
    return sorted(out, key=lambda x: -x.weight)


def _died(fam, mk):
    ps = [p for p in fam.people if p.died and any(p.key in i.owners for i in fam.items)]
    if not ps:
        return None
    p = ps[0]
    xs = [i for i in fam.items if p.key in i.owners]
    return Finding("died", f"[[{_count(len(xs), 'holding')}]] {'is' if len(xs) == 1 else 'are'} still in {p.name}’s name.",
                   "Each fund house, bank and company moves a holding to the joint holder, the nominee or the heirs once it has the papers. Nothing has to be redeemed first.",
                   "Send us the death certificate. We fill in the form for each one and follow it up.",
                   [(i.name, "to " + joined([fam.person(k).name for k in i.owners if k != p.key]) if len(i.owners) > 1 else f"nominee {i.nominee_name}" if i.nominee_name else i.where) for i in xs],
                   110, _asof(xs), "Start this week, with us.")


def ready_months(fam) -> float | None:
    """how many months of expenses the family's own ready money covers"""
    if not fam.monthly_expenses:
        return None
    xs = [i for i in ready_items(fam) if not fam.own(i)]
    v = add_up((i.value, i.state) for i in xs)
    return None if v.missing else (v.value or 0.0) / fam.monthly_expenses


def _months(x) -> str:
    return "less than a month" if x < 1 else f"about {_count(int(x), 'month')}"


def _ready(fam, mk):
    m = ready_months(fam)
    if m is None or m >= C.EMERGENCY_MONTHS:
        return None
    xs = [i for i in ready_items(fam) if not fam.own(i)]
    want = C.EMERGENCY_MONTHS * fam.monthly_expenses
    return Finding("ready", f"Ready money covers [[{_months(m)}]] of expenses.",
                   f"We aim for {_count(C.EMERGENCY_MONTHS, 'month')}, which is {inr(want)}. Savings and liquid funds hold {inr(sum(i.value or 0 for i in xs))}.",
                   "Build this up before anything else, from what comes in each month.", [(_with(fam, i), inr(i.value)) for i in xs], 97 if m < 3 else 73, _asof(xs),
                   by(fam, 30, "We plan it together"))


def _overdue(fam, mk):
    xs = sorted((i for i in fam.items if i.matures and i.matures < fam.on and i.kind in ("fd", "bond", "insurance", "ppf", "aif", "other")), key=lambda i: i.matures)
    if not xs:
        return None
    tot = add_up((i.value, i.state) for i in xs)
    amt = f"[[{inr(tot.value)}]]" if tot.value is not None else "An amount we do not know"
    one, years = xs[0], (fam.on - xs[0].matures).days / 365.25
    if len(xs) == 1:
        title = (f"[[{inr(one.value)}]] in {one.name} ({fam.who(one)})" if one.value is not None else f"{one.name} ({fam.who(one)})") + f" was due back on {long_date(one.matures)}."
    else:
        title = f"{amt} has reached its date, and we have not seen it in the bank."
    if years >= 10:
        why = "After ten years a bank passes an unclaimed deposit to a fund kept by the Reserve Bank. It can still be claimed through the bank."
    elif years >= 1:
        why = f"That is {_count(int(years), 'year')} ago. The bank may have renewed it, or may be holding it at a lower rate."
    else:
        why = "There is no sign that anything is wrong. The bank has most likely renewed it, or is holding it at a lower rate until someone asks."
    return Finding("overdue", title, why, "Ask the bank what it has done with the money. Then decide what it is for.",
                   [(_with(fam, i), long_date(i.matures)) for i in xs] if len(xs) > 1 else [], 100, _asof(xs), by(fam, 7, f"{fam.person(one.owners[0]).name}, with our help"))


def _nominee(fam, mk):
    xs = [i for i in fam.items if i.nominee is False and fam.nominee_due(i)]
    ask = [i for i in fam.items if i.nominee is None and fam.nominee_due(i)]
    if not xs:
        return None
    tot = add_up((i.value, i.state) for i in xs)
    amt = f"[[{inr(tot.value)}]]" if tot.value is not None else "money we cannot put a figure on"
    title = f"{_cap(_count(len(xs), 'holding has', 'holdings have'))} no nominee. {'It holds' if len(xs) == 1 else 'Together they hold'} {amt}."
    why = "Without a nominee the family can still claim, with more papers. " + CLAIM_LIMITS
    if any(len(i.owners) > 1 for i in xs):
        why += " Where a joint holder survives, the money passes to them first."
    do = "Fill in the form for each. We prepare it, and the account holder approves it."
    if ask:
        do += f" We also ask about {_count(len(ask), 'holding')} where our papers do not say: {joined([_with(fam, i) for i in ask[:3]] + ([f'{len(ask) - 3} more'] if len(ask) > 3 else []))}."
    who = joined(sorted({fam.person(i.owners[0]).name for i in xs}))
    return Finding("nominee", title, why, do, [(_with(fam, i), i.where or "") for i in xs], 90, _asof(xs), by(fam, 30, f"{who}, with our help"))


CLAIM_LIMITS = (f"A bank must settle up to {inr(C.BANK_SIMPLE)} ({inr(C.COOP_SIMPLE)} at a co-operative bank) without court papers, and a fund house up to "
                f"{inr(C.FUND_SIMPLE)}. Above that it may ask for a succession certificate or a will.")


def clashes(fam) -> list:
    """[(item, why)]: a nominee who has died, or one the holder's will does not name"""
    late = {p.name.lower().split()[0] for p in fam.people if p.died}
    out = []
    for i in fam.items:
        n = i.nominee_name
        if not n or fam.person(i.owners[0]).died:
            continue
        p = fam.person(i.owners[0])
        if i.nominee_late or n.lower().split()[0] in late:
            out.append((i, "late"))
        elif p.will and p.will_to and not any(w in n.lower() for w in p.will_to.lower().replace(",", " ").split() if len(w) > 3):
            out.append((i, "will"))
    return out


def _clash(fam, mk):
    xs = clashes(fam)
    if not xs:
        return None
    gone = [i for i, w in xs if w == "late"]
    i = (gone or [xs[0][0]])[0]
    if gone:
        title = f"{i.name}{f' of [[{inr(i.value)}]]' if i.value else ''} still names someone who has died." if len(xs) == 1 else f"[[{_count(len(xs), 'nominee')}]] should be changed."
        why = "Such a holding is treated as if it had no nominee, so the family would have more papers to give."
    else:
        title = f"[[{_count(len(xs), 'nominee')}]] {'is' if len(xs) == 1 else 'are'} not the person the will names."
        why = "The nominee receives the money and holds it for the heirs. When the two names differ, the family has to settle it between them."
    return Finding("clash", title, why, "Name the person you want now. We bring the form.",
                   [(_with(fam, i), f"nominee {i.nominee_name}" + (f"; the will says {fam.person(i.owners[0]).will_to}" if w == "will" else "")) for i, w in xs], 88, "",
                   by(fam, 30, f"{joined(sorted({fam.person(i.owners[0]).name for i, _ in xs}))}, with our help"))


def _aif(fam, mk):
    xs = [i for i in dues(fam, ("aif",)) if i.next_amount]
    if not xs:
        return None
    ready = add_up((i.value, i.state) for i in ready_items(fam) if not fam.own(i))
    need = sum(i.next_amount for i in xs)
    first = xs[0]
    late = first.next_date < fam.on
    title = (f"{first.name} {'called' if late else 'will call'} for [[{inr(first.next_amount)}]] on {long_date(first.next_date)}." if len(xs) == 1 else
             f"AIF instalments of [[{inr(need)}]] fall due by {long_date(xs[-1].next_date)}.")
    why = "You promised this when you joined the fund. A late payment can cost interest, or part of what is already paid in. "
    if ready.value is None:
        why += "We do not know how much ready money there is."
        do = "Tell us what is in the savings accounts, so that we can set this aside."
    elif ready.value >= need:
        why += f"The family’s savings and liquid funds hold {inr(ready.value)}, so it is covered."
        do = f"Leave {inr(need)} of that untouched until it is paid."
    else:
        why += f"Savings and liquid funds hold {inr(ready.value)}, which is {inr(need - ready.value)} short."
        do = "Decide now where the rest comes from, so that nothing has to be redeemed in a hurry."
    return Finding("aif", title, why, do, [(_with(fam, i), f"{inr(i.next_amount)} on {long_date(i.next_date)}") for i in xs] if len(xs) > 1 else [],
                   99 if late or (ready.value is not None and ready.value < need) else 80, _asof(ready_items(fam)),
                   f"By {long_date(first.next_date)}. {fam.person(first.owners[0]).name}.")


def _short(fam, mk):
    """instalments other than AIFs (a policy premium, a deposit) that are past their date"""
    xs = [i for i in dues(fam) if i.kind != "aif" and i.next_date < fam.on]
    if not xs:
        return None
    i = xs[0]
    amt = f"[[{inr(i.next_amount)}]]" if i.next_amount else "A payment"
    title = f"{amt} for {i.name} was due on {long_date(i.next_date)}." if len(xs) == 1 else f"{_cap(_count(len(xs), 'payment'))} went past the due date."
    return Finding("late", title, "Our papers do not show whether it was paid.", "Check the bank statement, and send us the receipt if it was.",
                   [(_with(fam, i), f"{inr(i.next_amount) if i.next_amount else 'amount not known'}, due {long_date(i.next_date)}") for i in xs] if len(xs) > 1 else [], 98, "", by(fam, 7, fam.person(i.owners[0]).name))


def _review(fam, mk):
    out: dict = {}
    for i in fam.items:
        if i.kind == "fund" and i.fund is not None and mk[i.same_fund_key].word == "Review" and not fam.person(i.owners[0]).died:
            out.setdefault(i.same_fund_key, []).append(i)
    if not out:
        return None
    val = add_up((i.value, i.state) for xs in out.values() for i in xs)
    rows, lines = [], []
    for key, xs in out.items():
        i = xs[0]
        tier = i.fund.get("tier")
        rows.append((_with(fam, i) if len(xs) == 1 else i.name, f"{tier + ', ' + rank_line(i.fund) if tier in ('A+', 'A', 'B', 'C') else 'not rated yet'}"))
        later = None
        if all(x.exact_lots for x in xs) and i.tax_class == "equity":
            later = max((d for x in xs if (d := T.cheaper_on(x.lots, fam.on, x.nav, cls="equity", category=x.category, code=x.fund["code"]))), default=None)
        if later:
            lines.append(f"From {long_date(later)} every unit of {i.name} is long-term and past its exit load, which matters for the timing.")
        elif not all(x.exact_lots for x in xs):
            lines.append(f"For {i.name} we need the purchase dates before we can speak about timing.")
    one = len(out) == 1
    names = [xs[0].name for xs in out.values()]
    weak = [c for c in out if not mk[c].crowded and out[c][0].fund.get("tier") == "C"]
    if one:
        title = f"{names[0]} needs a decision. It holds [[{inr(val.value)}]]." if val.value is not None else f"{names[0]} needs a decision."
    else:
        title = f"{_cap(_count(len(out), 'fund'))} need a decision.{f' Together they hold [[{inr(val.value)}]].' if val.value is not None else ''}"
    why = ("Our ratings compare a fund with others of its kind over several years. A fund rated C is among the weakest of them. The rating describes the past. It does not forecast."
           if weak else "Too many funds doing the same job, or a holding too small to matter, make more papers without making the family safer.")
    do = "Pause any instalments into " + ("it" if one else "them") + " until we have talked. Go through the reasons with you before anything is redeemed. " + " ".join(lines)
    return Finding("review", title, why, do.strip(), rows, 78, f"Our ratings as on {long_date(_iso(fam.book.ratings_as_of()))}.", by(fam, 30, "We bring the reasons"))


def _iso(s):
    s = str(s)
    return date.fromisoformat(s if len(s) == 10 else s + "-01")


def _company(fam, mk):
    total = fam.total.value
    if not total:
        return None
    s = see(fam)
    big = [c for c in s.companies if c.total >= C.COMPANY_MIN_RS and c.total > (C.COMPANY_MAX if c.direct else C.COMPANY_MAX_FUNDS) * total]
    if not big:
        return None
    c = big[0]
    part = pct(c.total / total)
    title = f"{c.name} is [[{part}]] of the family’s money, once funds are counted." if len(big) == 1 else \
        f"{_cap(_count(len(big), 'company', 'companies'))} are each a large part of the family’s money. The largest is {c.name}, at [[{part}]]."
    rows = [(x.name, f"{inr(x.total)}: " + joined(filter(None, [f"{inr(x.direct)} in shares" if x.direct else "", f"{inr(x.funds)} through {_count(len(x.via), 'fund')}" if x.via else ""])))
            for x in big]
    if len(big) == 1 and c.direct and c.via:
        rows = [(f"In {c.name}’s own shares", inr(c.direct)), (f"Through {_count(len(c.via), 'fund')}", "about " + inr(round(c.funds, -3)))]
    why = f"One company’s bad year should not be the family’s bad year. We look again when a company you hold shares of passes {C.COMPANY_MAX:.0%}. The home and jewellery are not counted in this."
    if s.unseen:
        why += " This is the least it can be, because we cannot see inside every fund."
    do = "Add no more of it, and agree a level to bring it down to, a little in each tax year." if c.direct else \
        "Leave the funds as they are for now, and look at this again when one of them is reviewed."
    m = fam.book.portfolios_as_of()
    basis = f"Fund portfolios of {month_year(_iso(m))}, applied to today’s values, so the amounts through funds are estimates." if m else ""
    return Finding("company", title, why, do, rows, 75 + min(10, 50 * (c.total / total - C.COMPANY_MAX)), basis, "When we next sit down.")


def _needs(fam) -> tuple:
    """(rupees to keep ready, sentence parts) for the page's year, or None when we do not know the family's expenses"""
    if fam.monthly_expenses is None:
        return None, []
    parts = [(C.EMERGENCY_MONTHS * fam.monthly_expenses, f"{inr(C.EMERGENCY_MONTHS * fam.monthly_expenses)} for {_count(C.EMERGENCY_MONTHS, 'month')} of expenses")]
    due = sum(i.next_amount for i in dues(fam) if i.next_amount and not fam.own(i))
    if due:
        parts.append((due, f"{inr(due)} for payments already promised"))
    for g in fam.goals:
        if g.amount and g.when and fam.on <= g.when <= fam.horizon:
            parts.append((g.amount, f"{inr(g.amount)} for {_low(g.name)}"))
    return sum(a for a, _ in parts), [t for _, t in parts]


def idle(fam) -> float | None:
    """savings beyond what this year needs; None when it cannot be judged. Only the family's own: not a parent's or a child's"""
    need, _ = _needs(fam)
    if need is None:
        return None
    mine = [i for i in ready_items(fam) if not fam.own(i)]
    savings = add_up((i.value, i.state) for i in mine if i.kind == "savings").value or 0.0
    parked = sum(i.value or 0.0 for i in mine if i.kind != "savings")
    x = savings - max(0.0, need - parked)
    return x if x >= max(C.IDLE_MIN_RS, C.IDLE_MIN * (fam.total.value or 0)) else 0.0


def coming_goals(fam) -> list:
    """goals after the page's year but within three years: money already spoken for"""
    last = T.years_on(fam.on, C.GOAL_YEARS)
    return sorted((g for g in fam.goals if g.when and g.amount and fam.horizon < g.when <= last), key=lambda g: g.when)


def _idle(fam, mk):
    x = idle(fam)
    if not x:
        return None
    need, parts = _needs(fam)
    xs = [i for i in ready_items(fam) if not fam.own(i)]
    have, gs = sum(i.value or 0 for i in xs), coming_goals(fam)
    why = f"This year the family needs {inr(need)} within reach: {joined(parts)}. Its savings and liquid funds hold {inr(have)}."
    if gs:
        want = sum(g.amount for g in gs)
        title = f"[[{inr(x)}]] is not needed this year. {_cap(joined([_low(g.name) for g in gs]))} of {inr(want)} {'comes' if len(gs) == 1 and not gs[0].name.lower().endswith('s') else 'come'} in {month_year(gs[0].when)}."
        due = [i for i in fam.items if i.matures and fam.on <= i.matures <= gs[-1].when and i.value and i.block == "money" and not fam.own(i)]
        back = sum(i.maturity_value or i.value for i in due)
        more = f" Another {inr(back)} matures before then." if back else ""
        short = want - x - back
        why += more + (f" That would still leave {_low(gs[0].name)} {inr(short)} short." if short > 0 else f" Together that covers {_low(gs[0].name)}.")
        do = "Keep it where it can be reached on that date, in a deposit or a fund that suits the time left. Decide together before it is moved."
    else:
        title = f"[[{inr(x)}]] in savings is not needed this year."
        do = "Decide together what it is for and when it is needed."
    return Finding("idle", title, why, do, [(_with(fam, i), inr(i.value) if i.value is not None else "not known") for i in sorted(xs, key=lambda i: -(i.value or 0))], 74, _asof(xs),
                   "When we next sit down.")


def _matures(fam, mk):
    xs = sorted((i for i in fam.block("money") if i.matures and fam.on <= i.matures <= fam.horizon), key=lambda i: i.matures)
    if not xs:
        return None
    tot = add_up((i.maturity_value or i.value, i.state) for i in xs)
    amt = f"[[{inr(tot.value)}]]" if tot.value is not None else "Money"
    return Finding("matures", f"{amt} comes back to you by {long_date(xs[-1].matures)}.", "A deposit that is not spoken for is often renewed at whatever rate the bank offers that day.",
                   "We will ask you, a month before each date, what the money is for next.",
                   [(_with(fam, i), f"{inr(i.maturity_value or i.value) if i.maturity_value or i.value is not None else 'amount not known'} on {long_date(i.matures)}") for i in xs], 60,
                   "" if all(i.maturity_value for i in xs) else "Where the paper does not print the final amount, this is today’s value, before the interest still to come.", f"By {long_date(xs[0].matures - timedelta(days=30))}. We ask you.")


def _twice(fam, mk):
    by: dict = {}
    for i in fam.items:
        if i.kind == "fund":
            by.setdefault(i.same_fund_key, []).append(i)
    twice = [xs for xs in by.values() if len(xs) > 1]
    if not twice:
        return None
    rows = [(f"{i.name}{', Direct plan' if i.direct else ''}, {(i.where[:1].lower() + i.where[1:]) or 'folio not known'} ({fam.who(i)})", inr(i.value) if i.value is not None else "not known") for xs in twice for i in xs]
    can_join = any(max(Counter((tuple(i.owners), i.fund["plan_type"] if i.fund is not None else "") for i in xs).values()) > 1 for xs in twice)
    across = any(len({tuple(i.owners) for i in xs}) > 1 for xs in twice)
    xs = twice[0]
    tot = add_up((i.value, i.state) for i in xs).value
    title = f"{xs[0].name} is held {_count(len(xs), 'time') if len(xs) > 2 else 'twice'}. It is one fund{f', with [[{inr(tot)}]] in it' if tot is not None else ''}." if len(twice) == 1 else \
        f"{_cap(_count(len(twice), 'fund'))} are held more than once."
    do = joined(filter(None, ["Join the folios that are in the same name" if can_join else "", "treat what two people hold as one fund" if across else ""])) or "we track both as one fund"
    do = _cap(do) + "."
    return Finding("twice", title, "They look like two investments, but they rise and fall together. Each folio, the account number at the fund house, has its own papers.", do, rows, 50, _asof([i for xs in twice for i in xs]), "When we next sit down.")


def overlap_pairs(fam) -> list:
    """[(fund item, fund item, share in common, companies in common)] above the rebalance tool's limit, largest first"""
    held = {}
    for i in fam.items:
        if i.kind == "fund" and i.fund is not None and i.fund["asset_class"] != "Debt" and i.category not in C.HEDGED:
            held.setdefault(i.same_fund_key, i)
    xs, out = list(held.values()), []
    for a in range(len(xs)):
        for b in range(a + 1, len(xs)):
            wa, wb = fam.book.weights(xs[a].fund["pair_key"]), fam.book.weights(xs[b].fund["pair_key"])
            if wa and wb:
                o, n = L.overlap(wa, wb)
                if o > RC.OVERLAP_HIGH:
                    out.append((xs[a], xs[b], o, n))
    return sorted(out, key=lambda x: -x[2])


def _overlaps(fam, mk):
    ps = overlap_pairs(fam)
    if not ps:
        return None
    a, b, o, n = ps[0]
    title = f"{a.name} and {b.name} share [[{o:.0%}]] of what they own." if len(ps) == 1 else f"{_cap(_count(len(ps), 'pair'))} of funds share more than half of what they own."
    rev = [x.name for p in ps for x in p[:2] if mk[x.same_fund_key].word == "Review"]
    do = f"{rev[0]} is already up for review, so settling that settles this too." if rev and len(ps) == 1 else \
        "Bring the two into one when tax and exit loads allow."
    m = fam.book.portfolios_as_of()
    return Finding("overlap", title, "Two funds with the same companies inside are one decision made twice.", do,
                   [(f"{a.name} and {b.name}", f"{o:.0%}, {n} companies in common") for a, b, o, n in ps], 48,
                   f"Fund portfolios of {month_year(_iso(m))}." if m else "", "When we next sit down.")


def _gain_room(fam, mk):
    rows, total, est = [], 0.0, False
    for p in fam.people:
        g = fam.gain_room(p)
        if not g or g["used"] is None:          # we do not know what they have already taken: say nothing
            continue
        take = min(g["left"], g["there"])
        if take >= C.GAIN_MIN_RS:
            rows.append((f"{p.name}, from {joined(list(dict.fromkeys(i.name for i, _ in g['funds']))[:2])}", inr(take)))
            total += take
            est = est or not g["known"]
    if not rows:
        return None
    end = T.fy_start(fam.on).replace(year=T.fy_start(fam.on).year + 1) - timedelta(days=1)
    title = f"[[{inr(total)}]] of long-term gain can still be taken free of tax by {long_date(end)}."
    why = f"Each adult can take {inr(RC.TAX['equity']['ltcg_exempt'])} of long-term gain on shares and equity funds in a tax year without tax. What is not used does not carry over."
    do = "In March, redeem units with that much gain and purchase the same fund again, so that a later redemption is taxed on less. The year for long-term tax and the exit load start again on the new units, so we do this only where that suits you."
    near = (end - fam.on).days
    basis = f"Rule checked on {long_date(RC.TAX_CHECKED)}. " + ("Counts the mutual fund statements we hold. Gains on shares or on funds we have not seen would reduce it." if est else "Uses the gains you told us about.")
    left = sorted({i.name for i in fam.items if i.kind == "fund" and i.exact_lots and i.tax_class == "equity" and before_2018(i) and fam.book.nav_2018(i.fund["code"]) is None})
    if left:
        basis += f" {joined(left)} {'is' if len(left) == 1 else 'are'} not in this, because we do not have the price of 31 January 2018."
    return Finding("gain", title, why, do, rows, 70 if near <= 100 else 40, basis, f"By {long_date(end)}. We prepare it.")


def _stale(fam, mk):
    xs = stale(fam)
    if not xs:
        return None
    i, days = xs[0]
    title = f"Our last figure for {i.name}, held by {fam.who(i)}, is from [[{long_date(i.as_of)}]]." if len(xs) == 1 else \
        f"{_cap(_count(len(xs), 'figure'))} on this page are old. The oldest is from [[{long_date(i.as_of)}]]."
    return Finding("stale", title, "The total is only as good as its oldest figure.", "Send us a photo of the latest passbook page or statement for " + ("it." if len(xs) == 1 else "each."),
                   [(_with(fam, i), long_date(i.as_of)) for i, _ in xs] if len(xs) > 1 else [], 45, "", by(fam, 30, joined(list(dict.fromkeys(fam.person(i.owners[0]).name for i, _ in xs)))))


def _will(fam, mk):
    ps = [p for p in fam.adults() if p.will is False]
    if not ps:
        return None
    names = joined([p.name for p in ps])
    return Finding("will", f"[[{names}]] {'has' if len(ps) == 1 else 'have'} no will yet.", "A nominee receives the money and holds it for the heirs. A will says whose it is.",
                   "A lawyer can write a short one, made in front of two witnesses. We bring the list of what there is. Tell us where it is kept, so that this page can say so.", [], 55, "As you told us.",
                   f"{joined([p.name for p in ps])}, before we next sit down.")


def _jobs(fam, mk):
    xs = sorted(fam.jobs, key=lambda j: j[1] or date.max)
    if not xs:
        return None
    late = [j for j in xs if j[1] and j[1] < fam.on]
    return Finding("jobs", f"We are working on [[{_count(len(xs), 'thing')}]] for you.", "These are ours to finish. You need do nothing until we ask.",
                   "We will tell you when each one is done.", [(w, f"by {long_date(d)}" if d else "no date yet") for w, d in xs], 95 if late else 42, "", f"By {long_date(xs[0][1])}. Us." if xs[0][1] else "Us.")


def _asof(items) -> str:
    ds = sorted({i.as_of for i in items if i.as_of and i.value is not None})
    if not ds:
        return ""
    return f"Values as on {long_date(ds[0])}." if len(ds) == 1 else f"Values as on dates between {long_date(ds[0])} and {long_date(ds[-1])}."


# ------------------------------------------------------------------ what we could not see
def unseen(fam) -> list:
    out = []
    xs = [i for i in fam.items if i.value is None]
    if xs:
        out.append(f"The value of {joined([_with(fam, i) for i in xs])}. It is left out of every total and named here.")
    if not fam.is_net_worth:
        kinds = {i.kind for i in fam.items}
        gaps = [w for k, t, w in (("loan", "loans", "loans"), ("home", "home", "a home or land")) if k not in kinds and not fam.told.get(t)]
        out.append(f"Whether the family has {joined(gaps, 'or')}. Until you tell us, the total is only the investments we have seen.")
    xs = [i for i in fam.items if i.state == ESTIMATED and i.value is not None]
    if xs:
        out.append(f"An exact value for {joined([_with(fam, i) for i in xs])}. We have used your estimate and marked it “about”.")
    xs = [i for i in fam.items if i.nominee is None and fam.nominee_due(i)]
    if xs:
        out.append(f"Whether {_count(len(xs), 'holding has', 'holdings have')} a nominee: {joined([_with(fam, i) for i in xs[:4]] + ([f'{len(xs) - 4} more'] if len(xs) > 4 else []))}.")
    xs = [i for i in fam.items if len(i.owners) > 1 and not i.held_as and i.block == "money"]
    if xs:
        out.append(f"How {joined([_with(fam, i) for i in xs[:4]])} {'is' if len(xs) == 1 else 'are'} held: either or survivor, or both together.")
    xs = [i for i in fam.items if i.kind == "fund" and not i.exact_lots]
    if xs:
        out.append(f"Purchase dates for {joined(sorted({_with(fam, i) for i in xs}))}, so we cannot work out the return or say which units are long-term. "
                   "A detailed statement from CAMS or KFintech, from the first purchase, gives them.")
    xs = [i for i in fam.items if i.kind == "fund" and i.exact_lots and i.tax_class == "equity" and before_2018(i) and fam.book.nav_2018(i.fund["code"]) is None]
    if xs:
        out.append(f"The price of 31 January 2018 for {joined(sorted({_with(fam, i) for i in xs}))}, which the law uses for older units. The long-term gain in {'it' if len(xs) == 1 else 'them'} is not counted anywhere on this page.")
    ps = [p for p in fam.adults() if p.gains_unclear and p.gains_used is None]
    if ps:
        upto = [max((t[2] for t in p.takings.values()), default=None) for p in ps]
        out.append(f"What {joined([p.name + (f' (our statement ends on {long_date(d)})' if d else '') for p, d in zip(ps, upto)])} redeemed in this whole tax year. The statement we hold does not cover it, so no gain room is worked out.")
    xs = [i for i in fam.items if i.kind == "fund" and i.exact_lots and i.ret.rate is None]
    if xs:
        out.append(f"The return on {joined(sorted({_with(fam, i) for i in xs}))}. The record of money in and out is not complete enough to give one honest figure.")
    xs = [i for i in fam.block("money") if i.matures is None and C.KINDS[i.kind][2] in ("date", "cond") and i.kind not in ("epf", "nps", "business")]
    if xs:
        out.append(f"When {joined([_with(fam, i) for i in xs])} can be taken out. No date is on the papers we have.")
    xs = [i for i in fam.items if i.kind == "fund" and i.fund is None]
    if xs:
        out.append(f"Our rating of {joined(sorted({i.name for i in xs}))}. We could not match {'it' if len(xs) == 1 else 'them'} to our fund data.")
    if fam.monthly_expenses is None and any(i.kind == "savings" for i in fam.items):
        out.append("What the family spends in a month, so we cannot say how long its savings would last.")
    if not any(c.kind == "life" for c in fam.cover) or not any(c.kind == "health" for c in fam.cover):
        have = {c.kind for c in fam.cover}
        out.append(f"Any {joined([k for k in ('life', 'health') if k not in have], 'or')} cover. No paper for it has been shown to us.")
    ps = [p for p in fam.adults() if p.will is None]
    if ps:
        out.append(f"Whether {joined([p.name for p in ps], 'or')} has a will, and where it is.")
    hidden = [u for u in see(fam).unseen if u[2] != "its value is not known"]
    if hidden:
        out.append("What is inside " + joined([f"{n} ({w})" for n, _, w in hidden]) + ".")
    if any(i.kind == "pms" for i in fam.items):
        out.append("The companies inside the PMS. Its shares are not counted when we add up what the family has in one company.")
    unsure = [p.name for p in fam.people if p.minor(fam.on) is None]
    if unsure:
        out.append(f"Whether {joined(unsure)} is under 18 today. Tell us the date of birth. A child’s gains count with a parent’s, so no gain room is shown.")
    away = [p.name for p in fam.people if not p.resident]
    if away:
        out.append(f"The tax position of {joined(away)}, who {'lives' if len(away) == 1 else 'live'} outside India. Tax is taken before the money is paid, so no gain room is shown.")
    return out + fam.notes


def headline(fam, fs) -> str:
    """what the attention section may honestly say"""
    if fs:
        return ""
    return "unsure" if any(i.value is None for i in fam.items) or fam.monthly_expenses is None or not fam.is_net_worth else "clear"
