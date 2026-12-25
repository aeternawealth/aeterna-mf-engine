"""What needs attention, worked out from the family's own figures. Each finding is a plain sentence with a figure in it, why
it matters, and what we would do. Nothing is said unless a figure on the page backs it.

Fund marks are the rebalance tool's (rebalance.plan.judge and pick_held), put in the three words clients see:
Add (new money may go here), Keep, Review."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import timedelta

from rebalance import config as RC
from rebalance import plan as P
from rebalance import tax as T
from rebalance.cas import Holding, Portfolio

from . import config as C
from . import lookthrough as L
from .money import ESTIMATED, add_up, inr, joined, long_date, month_year


@dataclass
class Finding:
    key: str
    title: str                     # one sentence; the figure that matters is marked by [[ ]]
    why: str
    do: str
    rows: list = field(default_factory=list)      # (what, figure)
    weight: float = 0.0            # higher comes first
    basis: str = ""                # where the figures come from and their date


# ------------------------------------------------------------------ marks
@dataclass
class Mark:
    word: str                      # Add | Keep | Review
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
    """{fund code: Mark}. The same fund in several folios is judged once, on its full value."""
    merged: dict = {}
    for i in fam.items:
        if i.kind != "fund" or i.fund is None:
            continue
        code = int(i.fund["code"])
        h = merged.get(code)
        if h is None:
            merged[code] = Holding(i.name, i.fund["plan_type"], i.units, i.nav, i.value or 0.0, i.invested or 0.0, list(i.lots), code=code, fund=i.fund)
        else:
            h.units += i.units
            h.value += i.value or 0.0
    port = Portfolio("", "", fam.on, list(merged.values()), "")
    # small unrated funds are judged against everything the family holds in funds, as in the written review
    vs = P.judge(port, P.Client(keep=fam.keep))
    ov = lambda a, b: _overlap(fam, a, b)
    chosen, _, _ = P.pick_held(vs, list(RC.EQUITY_BUCKETS) + ["debt"], overlap=ov)
    takes = {int(f["code"]) for fs in chosen.values() for f in fs}
    out = {}
    for v in vs:
        f, codes = v.h.fund, [c for c, _ in v.reasons]
        tier = str(f.get("tier") or "")
        if "keep" in codes:
            m = Mark("Keep", "You asked us to keep it.")
        elif v.action == "deploy":
            m = Mark("Keep", "Ready money.")
        elif v.action == "exit" and tier in RC.EXIT_TIERS:
            m = Mark("Review", "Among the weakest of its kind in our ratings.")
        elif v.action == "exit" and tier == "Unrated":
            m = Mark("Review", "Too new to rate, and too small to matter.")
        elif v.action == "exit":
            m = Mark("Review", "One of too many funds doing the same job.", True)
        elif v.action == "add" and v.h.code in takes:
            m = Mark("Add", "New money can go here.")
        elif v.action == "add":
            m = Mark("Keep", "Rated well. New money goes to another fund first.")
        elif tier == "Unrated":
            m = Mark("Keep", "Too new to rate. No new money for now.")
        elif tier == "B":
            m = Mark("Keep", "A fund rated B is held. It gets no new money.")
        else:
            m = Mark("Keep", "")
        out[v.h.code] = m
    return out


def _overlap(fam, pk_a, pk_b):
    a, b = fam.book.weights(pk_a), fam.book.weights(pk_b)
    return L.overlap(a, b)[0] if a and b else None


# ------------------------------------------------------------------ helpers
def ready_items(fam) -> list:
    """money that is kept ready by its nature: savings accounts and liquid-type funds"""
    return [i for i in fam.items if i.kind == "savings" or (i.kind == "fund" and i.category in C.ALREADY_READY)]


def dues(fam, kinds=None) -> list:
    """instalments that fall due inside the page's year, overdue ones included, earliest first"""
    xs = [i for i in fam.items if i.next_date and i.next_date <= fam.horizon and (kinds is None or i.kind in kinds)]
    return sorted(xs, key=lambda i: i.next_date)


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
    out = [(i, (fam.on - i.as_of).days) for i in fam.items if i.as_of and (fam.on - i.as_of).days > C.KINDS[i.kind][2]]
    return sorted(out, key=lambda x: -x[1])


def pct(x) -> str:
    return f"{x * 100:.0f}%" if x >= 0.0995 else f"{x * 100:.1f}%"


def _with(fam, i):
    return f"{i.name} ({fam.who(i)})"


def _count(n, one, many=None):
    words = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
    return f"{words[n] if n < 10 else n} {one if n == 1 else many or one + 's'}"


def _cap(s):
    return s[:1].upper() + s[1:]


# ------------------------------------------------------------------ the findings
def find(fam) -> list:
    out = []
    mk = marks(fam)
    for f in (_overdue, _nominee, _aif, _short, _review, _company, _idle, _matures, _twice, _overlaps, _gain_room, _stale, _add):
        got = f(fam, mk)
        out += got if isinstance(got, list) else [got] if got else []
    return sorted(out, key=lambda x: -x.weight)


def _overdue(fam, mk):
    xs = sorted((i for i in fam.items if i.matures and i.matures < fam.on and i.kind in ("fd", "bond", "insurance", "ppf", "other")), key=lambda i: i.matures)
    if not xs:
        return None
    tot = add_up((i.value, i.state) for i in xs)
    amt = f"[[{inr(tot.value)}]]" if tot.value is not None else "An amount we do not know"
    one = xs[0]
    title = f"{one.name}, held by {fam.who(one)}, matured on {long_date(one.matures)}, and [[{inr(one.value)}]] is waiting." if len(xs) == 1 and one.value is not None else \
        f"{amt} has already matured and is waiting."
    return Finding("overdue", title, "After the date a deposit usually earns a lower rate or is renewed without anyone asking you.",
                   "Ask the bank this week what it has done with the money. Then decide what it is for.",
                   [(_with(fam, i), f"matured {long_date(i.matures)}") for i in xs] if len(xs) > 1 else [], 100, _asof(xs))


def _nominee(fam, mk):
    xs = [i for i in fam.items if i.nominee is False]
    if not xs:
        return None
    tot = add_up((i.value, i.state) for i in xs)
    amt = f"[[{inr(tot.value)}]]" if tot.value is not None else "money we cannot put a figure on"
    title = f"{_cap(_count(len(xs), 'holding has', 'holdings have'))} no nominee. {'It holds' if len(xs) == 1 else 'Together they hold'} {amt}."
    return Finding("nominee", title, "Without a nominee, the family needs court or succession papers to receive the money. That can take months.",
                   "Fill in the form for each. We prepare it, and the account holder approves it.",
                   [(_with(fam, i), i.where or "") for i in xs], 90, _asof(xs))


def _aif(fam, mk):
    xs = [i for i in dues(fam, ("aif",)) if i.next_amount]
    if not xs:
        return None
    ready = add_up((i.value, i.state) for i in ready_items(fam))
    need = sum(i.next_amount for i in xs)
    first = xs[0]
    late = first.next_date < fam.on
    title = (f"{first.name} {'asked' if late else 'will ask'} for [[{inr(first.next_amount)}]] on {long_date(first.next_date)}." if len(xs) == 1 else
             f"AIF instalments of [[{inr(need)}]] fall due by {long_date(xs[-1].next_date)}.")
    why = "An AIF can charge interest on a late instalment, or give up part of what you have already paid in. "
    if ready.value is None:
        why += "We do not know how much ready money there is."
        do = "Tell us what is in the savings accounts, so that we can set this aside."
    elif ready.value >= need:
        why += f"Savings and liquid funds hold {inr(ready.value)}, so it is covered."
        do = f"Leave {inr(need)} of that untouched until it is paid."
    else:
        why += f"Savings and liquid funds hold {inr(ready.value)}, which is {inr(need - ready.value)} short."
        do = "Decide now where the rest comes from, so that nothing has to be redeemed in a hurry."
    return Finding("aif", title, why, do, [(_with(fam, i), f"{inr(i.next_amount)} on {long_date(i.next_date)}") for i in xs] if len(xs) > 1 else [],
                   99 if late or (ready.value is not None and ready.value < need) else 80, _asof(ready_items(fam)))


def _short(fam, mk):
    """instalments other than AIFs (a policy premium, a deposit) that are past their date"""
    xs = [i for i in dues(fam) if i.kind != "aif" and i.next_date < fam.on]
    if not xs:
        return None
    i = xs[0]
    amt = f"[[{inr(i.next_amount)}]]" if i.next_amount else "A payment"
    title = f"{amt} for {i.name} was due on {long_date(i.next_date)}." if len(xs) == 1 else f"{_cap(_count(len(xs), 'payment'))} went past the due date."
    return Finding("late", title, "Our papers do not show whether it was paid.", "Check the bank statement, and send us the receipt if it was.",
                   [(_with(fam, i), f"{inr(i.next_amount) if i.next_amount else 'amount not known'}, due {long_date(i.next_date)}") for i in xs] if len(xs) > 1 else [], 98)


def _review(fam, mk):
    out: dict = {}
    for i in fam.items:
        if i.kind == "fund" and i.fund is not None and mk[int(i.fund["code"])].word == "Review":
            out.setdefault(int(i.fund["code"]), []).append(i)
    if not out:
        return None
    val = add_up((i.value, i.state) for xs in out.values() for i in xs)
    rows, lines = [], []
    for code, xs in out.items():
        i, m = xs[0], mk[code]
        tier = i.fund.get("tier")
        rows.append((_with(fam, i) if len(xs) == 1 else i.name, f"{tier + ', ' + rank_line(i.fund) if tier in ('A+', 'A', 'B', 'C') else 'not rated yet'}"))
        later = None
        if all(x.exact_lots for x in xs) and i.tax_class == "equity":
            later = max((d for x in xs if (d := T.cheaper_on(x.lots, fam.on, x.nav, cls="equity", category=x.category, code=code))), default=None)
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
        title = f"{_cap(_count(len(out), 'fund'))} need a decision. Together they hold [[{inr(val.value or 0)}]]."
    why = ("Our ratings compare a fund with others of its kind over several years. A fund rated C is among the weakest of them. The rating describes the past. It does not forecast."
           if weak else "Too many funds doing the same job, or a holding too small to matter, make a family’s page longer without making it safer.")
    do = "Stop new money into " + ("it" if one else "them") + " now. Go through the reasons with you before anything is redeemed. " + " ".join(lines)
    return Finding("review", title, why, do.strip(), rows, 78, f"Our ratings as on {long_date(_iso(fam.book.ratings_as_of()))}.")


def _iso(s):
    from datetime import date
    s = str(s)
    return date.fromisoformat(s if len(s) == 10 else s + "-01")


def _company(fam, mk):
    total = fam.total.value
    if not total:
        return None
    s = see(fam)
    big = [c for c in s.companies if c.total > C.COMPANY_MAX * total]
    if not big:
        return None
    c = big[0]
    part = pct(c.total / total)
    title = f"{c.name} is [[{part}]] of everything you own, once funds are counted." if len(big) == 1 else \
        f"{_cap(_count(len(big), 'company', 'companies'))} are each more than {C.COMPANY_MAX:.0%} of everything you own. The largest is {c.name}, at [[{part}]]."
    rows = [(x.name, f"{inr(x.total)}: " + joined(filter(None, [f"{inr(x.direct)} in shares" if x.direct else "", f"{inr(x.funds)} through {_count(len(x.via), 'fund')}" if x.via else ""])))
            for x in big[:5]]
    if len(big) == 1 and c.direct and c.via:
        rows = [(f"In {c.name}’s own shares", inr(c.direct)), (f"Through {_count(len(c.via), 'fund')}", "about " + inr(round(c.funds, -3)))]
    why = f"One company’s bad year should not be the family’s bad year. We look again when a single company passes {C.COMPANY_MAX:.0%}."
    if s.unseen:
        why += " This is the least it can be, because we cannot see inside every fund."
    do = "Hold back from adding more of it, and agree a level to bring it down to, a little in each tax year." if c.direct else \
        "Leave the funds as they are for now, and send new money to funds that hold less of it."
    m = fam.book.portfolios_as_of()
    basis = f"Fund portfolios of {month_year(_iso(m))}, applied to today’s values, so the amounts through funds are estimates." if m else ""
    return Finding("company", title, why, do, rows, 75 + min(10, 50 * (c.total / total - C.COMPANY_MAX)), basis)


def _needs(fam) -> tuple:
    """(rupees to keep ready, sentence parts) for the page's year, or None when we do not know the family's expenses"""
    if fam.monthly_expenses is None:
        return None, []
    parts = [(C.EMERGENCY_MONTHS * fam.monthly_expenses, f"{inr(C.EMERGENCY_MONTHS * fam.monthly_expenses)} for {_count(C.EMERGENCY_MONTHS, 'month')} of expenses")]
    due = sum(i.next_amount for i in dues(fam) if i.next_amount)
    if due:
        parts.append((due, f"{inr(due)} for instalments already promised"))
    for g in fam.goals:
        if g.amount and g.when and fam.on <= g.when <= fam.horizon:
            parts.append((g.amount, f"{inr(g.amount)} for {g.name[:1].lower() + g.name[1:]}"))
    return sum(a for a, _ in parts), [t for _, t in parts]


def idle(fam) -> float | None:
    """savings beyond what has to be kept ready; None when it cannot be judged"""
    need, _ = _needs(fam)
    if need is None:
        return None
    savings = add_up((i.value, i.state) for i in fam.items if i.kind == "savings").value or 0.0
    parked = sum(i.value or 0.0 for i in ready_items(fam) if i.kind != "savings")
    x = savings - max(0.0, need - parked)
    return x if x >= max(C.IDLE_MIN_RS, C.IDLE_MIN * (fam.total.value or 0)) else 0.0


def _idle(fam, mk):
    x = idle(fam)
    if not x:
        return None
    need, parts = _needs(fam)
    xs = ready_items(fam)
    return Finding("idle", f"[[{inr(x)}]] in savings has no job yet.",
                   f"This year the family needs {inr(need)} within reach: {joined(parts)}. Savings and liquid funds together hold {inr(sum(i.value or 0 for i in xs))}.",
                   "Decide together what it is for and when it is needed. Money for the years ahead goes in a little at a time.",
                   [(_with(fam, i), inr(i.value) if i.value is not None else "not known") for i in sorted(xs, key=lambda i: -(i.value or 0))], 74, _asof(xs))


def _matures(fam, mk):
    xs = sorted((i for i in fam.items if i.matures and fam.on <= i.matures <= fam.horizon), key=lambda i: i.matures)
    if not xs:
        return None
    tot = add_up((i.value, i.state) for i in xs)
    amt = f"[[{inr(tot.value)}]]" if tot.value is not None else "Money"
    return Finding("matures", f"{amt} comes back to you by {long_date(xs[-1].matures)}.", "A deposit that is not spoken for is often renewed at whatever rate the bank offers that day.",
                   "Ask you a month before each date what the money is for next.",
                   [(_with(fam, i), f"{inr(i.value) if i.value is not None else 'amount not known'} on {long_date(i.matures)}") for i in xs], 60,
                   "Amounts are today’s values. What arrives will differ by the interest still to come.")


def _twice(fam, mk):
    by: dict = {}
    for i in fam.items:
        if i.kind == "fund":
            by.setdefault(i.same_fund_key, []).append(i)
    twice = [xs for xs in by.values() if len(xs) > 1]
    if not twice:
        return None
    rows = [(f"{i.name}, {(i.where[:1].lower() + i.where[1:]) or 'folio not known'} ({fam.who(i)})", inr(i.value) if i.value is not None else "not known") for xs in twice for i in xs]
    can_join = any(max(Counter((tuple(i.owners), i.fund["plan_type"] if i.fund is not None else "") for i in xs).values()) > 1 for xs in twice)
    across = any(len({tuple(i.owners) for i in xs}) > 1 for xs in twice)
    xs = twice[0]
    tot = add_up((i.value, i.state) for i in xs).value
    title = f"{xs[0].name} is held {_count(len(xs), 'time') if len(xs) > 2 else 'twice'}. It is one fund, with [[{inr(tot or 0)}]] in it." if len(twice) == 1 else \
        f"{_cap(_count(len(twice), 'fund'))} are held more than once."
    do = joined(filter(None, ["Join the folios that are in the same name" if can_join else "", "treat what two people hold as one fund when we decide where new money goes" if across else ""])) + "."
    return Finding("twice", title, "Two folios of one fund look like variety on two apps. They rise and fall together, and each has its own papers.", _cap(do), rows, 50, _asof([i for xs in twice for i in xs]))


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
    rev = [x.name for p in ps for x in p[:2] if mk[int(x.fund["code"])].word == "Review"]
    do = f"{rev[0]} is already up for review, so settling that settles this too." if rev and len(ps) == 1 else \
        "Send new money to only one of each pair. Bring the two into one when tax and exit loads allow."
    m = fam.book.portfolios_as_of()
    return Finding("overlap", title, "Two funds with the same companies inside are one decision made twice.", do,
                   [(f"{a.name} and {b.name}", f"{o:.0%}, {n} companies in common") for a, b, o, n in ps[:6]], 48,
                   f"Fund portfolios of {month_year(_iso(m))}." if m else "")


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
    return Finding("gain", title, why, do, rows, 70 if near <= 100 else 40, basis)


def _stale(fam, mk):
    xs = stale(fam)
    if not xs:
        return None
    i, days = xs[0]
    title = f"Our last figure for {i.name}, held by {fam.who(i)}, is from [[{long_date(i.as_of)}]]." if len(xs) == 1 else \
        f"{_cap(_count(len(xs), 'figure'))} on this page are old. The oldest is from [[{long_date(i.as_of)}]]."
    return Finding("stale", title, "The total is only as good as its oldest figure.", "Ask you for a photo of the latest passbook page or statement for " + ("it." if len(xs) == 1 else "each."),
                   [(_with(fam, i), long_date(i.as_of)) for i, _ in xs[:8]] if len(xs) > 1 else [], 45)


def _add(fam, mk):
    names = {}
    for i in fam.items:
        if i.kind == "fund" and i.fund is not None and mk[int(i.fund["code"])].word == "Add":
            names[i.name] = f"{i.fund['tier']}, {rank_line(i.fund)}"
    if not names:
        return None
    title = f"New money can go to [[{next(iter(names))}]]." if len(names) == 1 else f"New money can go to [[{_count(len(names), 'fund')}]] you already hold."
    return Finding("add", title, "New money goes only to funds rated A+ or A among their own kind, one from each fund house. That avoids opening one more folio.",
                   "Use " + ("it" if len(names) == 1 else "these") + " first when a deposit matures or savings find a job.", list(names.items()), 30,
                   f"Our ratings as on {long_date(_iso(fam.book.ratings_as_of()))}. A rating describes the past. It does not forecast.")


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
        out.append(f"The value of {joined([_with(fam, i) for i in xs])}. The total is what we could count, so the family has at least that much.")
    xs = [i for i in fam.items if i.state == ESTIMATED and i.value is not None]
    if xs:
        out.append(f"An exact value for {joined([_with(fam, i) for i in xs])}. We have used your estimate and marked it “about”.")
    xs = [i for i in fam.items if i.nominee is None]
    if xs:
        out.append(f"Whether {_count(len(xs), 'holding has', 'holdings have')} a nominee: {joined([_with(fam, i) for i in xs[:4]] + ([f'{len(xs) - 4} more'] if len(xs) > 4 else []))}.")
    xs = [i for i in fam.items if i.kind == "fund" and not i.exact_lots]
    if xs:
        out.append(f"Purchase dates for {joined(sorted({_with(fam, i) for i in xs}))}, so we cannot work out the return or say which units are long-term. "
                   "A detailed statement from CAMS or KFintech, from the first purchase, gives them.")
    xs = [i for i in fam.items if i.kind == "fund" and i.exact_lots and i.ret.rate is None]
    if xs:
        out.append(f"The return on {joined(sorted({_with(fam, i) for i in xs}))}. The record of money in and out is not complete enough to give one honest figure.")
    xs = [i for i in fam.items if i.matures is None and C.KINDS[i.kind][1] == "date"]
    if xs:
        out.append(f"When {joined([_with(fam, i) for i in xs])} can be taken out. No date is on the papers we have.")
    xs = [i for i in fam.items if i.kind == "fund" and i.fund is None]
    if xs:
        out.append(f"Our rating of {joined(sorted({i.name for i in xs}))}. We could not match {'it' if len(xs) == 1 else 'them'} to our fund data.")
    if fam.monthly_expenses is None and any(i.kind == "savings" for i in fam.items):
        out.append("What the family spends in a month, so we cannot say how much of the savings has no job.")
    hidden = [u for u in see(fam).unseen if u[2] != "its value is not known"]
    if hidden:
        out.append("What is inside " + joined([f"{n} ({w})" for n, _, w in hidden]) + ".")
    if any(i.kind == "pms" for i in fam.items):
        out.append("The companies inside the PMS. Its shares are not counted when we add up what the family has in one company.")
    unsure = [p.name for p in fam.people if p.minor(fam.on) is None]
    if unsure:
        out.append(f"Whether {joined(unsure)} is under 18 today. A child’s gains count with a parent’s, so no gain room is shown.")
    return out + fam.notes
