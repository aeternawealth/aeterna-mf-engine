"""What changed since the last page.

When a page is made to be sent, a small file of its values is kept beside it (clients/<family>/values_<date>.json, readable
only by the person who ran the tool). The next page compares itself with the newest one from an earlier day.

The lines always add up to the change in what is left after loans. What cannot be split into growth and money added is said
to be so; the idea of leaving out what is not known, rather than guessing it, is from Monido (MIT); nothing is copied."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

from .model import Family, Item, ref_key

NAME = "values_{:%Y-%m-%d}.json"
ORDER = (("growth", "Growth on what you held"), ("added", "Added from income, less what was taken out"), ("loans", "Loans paid down"),
         ("estimates", "Home, gold and other estimates"), ("unsplit", "Provident funds, savings plans and others we cannot split into growth and money added"),
         ("found", "New on this page, no longer on it, or corrected"))


def ident(i: Item) -> str:
    """one holding, the same on every page. The account number goes in as a hash, never as itself"""
    ref = ref_key(i.ref)
    what = (i.same_fund_key + ("|direct" if i.direct else "")) if i.kind == "fund" else i.isin or i.name.lower()
    return hashlib.sha256("|".join((i.kind, ref, what, "" if ref else "+".join(sorted(i.owners)))).encode()).hexdigest()[:20]


def _r(v):
    return None if v is None else round(v, 2)


def values(fam: Family) -> dict:
    out: dict = {}
    for i in fam.items:
        if not i.counts:
            continue
        k = ident(i)
        while k in out:                    # two rows nothing tells apart
            k += "+"
        out[k] = {"kind": i.kind, "name": i.name, "value": _r(i.value), "invested": _r(i.invested), "matures": i.matures.isoformat() if i.matures else None}
    return {"on": fam.on.isoformat(), "items": out}


def save(fam: Family, folder) -> Path:
    from .safe import write
    return write(Path(folder) / NAME.format(fam.on), json.dumps(values(fam), indent=1, ensure_ascii=False))


def load_last(folder, on: date) -> dict | None:
    best = None
    for p in sorted(Path(folder).glob("values_????-??-??.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if date.fromisoformat(d["on"]) < on and (best is None or d["on"] > best["on"]):
                best = d
        except (ValueError, KeyError, TypeError):
            continue
    return best


def changes(fam: Family) -> dict | None:
    """{'on', 'then', 'now', 'lines': [(key, words, rupees)]}; the lines sum to now - then. None on a first page"""
    if not fam.last:
        return None
    then_on, old, new = date.fromisoformat(fam.last["on"]), fam.last["items"], values(fam)["items"]
    live = dict(zip(new, (i for i in fam.items if i.counts)))
    sums = {k: 0.0 for k, _ in ORDER}
    sign = lambda r: -1 if r["kind"] == "loan" else 1
    for k in old.keys() | new.keys():
        a, b = old.get(k), new.get(k)
        va, vb = (a or {}).get("value"), (b or {}).get("value")
        if va is None and vb is None:
            continue
        s = sign(b or a)
        d = s * ((vb or 0.0) - (va or 0.0))
        if a is not None and b is not None and (va is None or vb is None):
            sums["found"] += d
            continue
        if b is None:                      # gone: a deposit past its date went to the bank account; anything else we ask about
            m = a.get("matures")
            sums["added" if a["kind"] in ("fd", "bond") and m and then_on < date.fromisoformat(m) <= fam.on else "found"] += d
            continue
        i = live[k]
        flows = [x for x in (i.flows or [])[:-1]]
        if a is None:
            if flows and min(x for x, _ in flows) > then_on:
                put = -sum(x for _, x in flows)
                sums["added"] += put
                sums["growth"] += d - put
            else:
                sums["found"] += d
            continue
        if i.kind == "loan":
            sums["loans"] += d
        elif i.block == "things" or i.kind == "business":
            sums["estimates"] += d
        elif i.kind in ("savings", "lent"):
            sums["added"] += d
        elif flows:
            put = -sum(x for on, x in flows if on > then_on)
            sums["added"] += put
            sums["growth"] += d - put
        elif i.kind in ("fd", "bond", "share", "pms") and i.invested and a.get("invested"):
            put = i.invested - a["invested"]
            sums["added"] += put
            sums["growth"] += d - put
        else:
            sums["unsplit"] += d
    tot = lambda rows: sum(sign(r) * (r["value"] or 0.0) for r in rows.values())
    return {"on": then_on, "then": tot(old), "now": tot(new), "lines": [(k, w, sums[k]) for k, w in ORDER if abs(sums[k]) >= 0.5]}
