"""Read a family's folder: family.yaml (or .json), the statements it names, and other.csv.

Fund statements go through rebalance/cas.py, so lots, reversals and masking are the ones already tested there. PANs and
long account numbers are taken out of every piece of text as it is read; passwords are asked for, used once and dropped."""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import date, datetime
from pathlib import Path

from rebalance import tax as T

from . import config as C
from .model import SHEET, Family, Goal, Item, Person, once
from .money import ESTIMATED, EXACT, xirr

PEOPLE_FIELDS = {"name", "relation", "birth_year", "statements", "gains_used"}
FAMILY_FIELDS = {"family", "prepared_on", "monthly_expenses", "people", "goals", "keep", "funds"}
FUND_FIELDS = {"folio_ends", "name", "held_with", "nominee", "where"}
COLUMNS = ("owner", "kind", "name", "value", "as_of", "invested", "rate", "matures", "next_date", "next_amount", "nominee", "where", "ref", "isin")
COLUMN_ALIASES = {"as of": "as_of", "date": "as_of", "maturity": "matures", "maturity date": "matures", "matures on": "matures", "next": "next_date",
                  "next instalment": "next_date", "amount due": "next_amount", "account": "ref", "account number": "ref", "type": "kind",
                  "holding": "name", "person": "owner", "interest": "rate", "where kept": "where", "where the paper is": "where"}


class FamilyError(ValueError):
    """something in the folder needs fixing; the message lists every problem in plain English"""


# ------------------------------------------------------------------ text, dates and amounts as people write them
_PAN = re.compile(r"(?<![A-Z0-9])[A-Z]{5}[ -]?\d{4}[ -]?[A-Z](?![A-Z0-9])|[A-Z]{5}\d{4}[A-Z]", re.I)
_LONG = re.compile(r"(?<![₹\d,.])\d(?:[ -]?\d){7,}(?!\d)")


def clean(text) -> str:
    """text that may be shown: PANs removed, account and other long numbers cut to their last four digits"""
    s = " ".join(str(text or "").split())
    s = _PAN.sub("[PAN removed]", s)

    def short(m):
        if re.fullmatch(r"\d{4}-\d\d-\d\d|\d\d-\d\d-\d{4}", m.group()):       # a date, not an account number
            return m.group()
        return "ending " + re.sub(r"\D", "", m.group())[-4:]
    return _LONG.sub(short, s)


def ends(ref) -> str:
    """'ending 4411' for a folio or account number, '' when there is none"""
    d = re.sub(r"[^0-9A-Za-z]", "", str(ref or "").split("/")[0])
    return f"ending {d[-4:]}" if len(d) >= 4 else ""


def read_date(s) -> date | None:
    s = str(s or "").strip()
    if not s:
        return None
    for f in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y", "%d %b %Y", "%d %B %Y", "%d-%b-%Y", "%d-%b-%y", "%d/%m/%y"):
        try:
            d = datetime.strptime(s, f).date()
        except ValueError:
            continue
        if not 1950 <= d.year <= 2100:
            break
        return d
    raise ValueError(f"'{clean(s)}' is not a date we can read. Write it as 14 Aug 2027 or 2027-08-14")


_AMT = re.compile(r"^(about|approx\.?|approximately|around|~)?\s*(?:₹|rs\.?|inr)?\s*([\d,]*\.?\d+)\s*(lakhs?|lacs?|l|crores?|crs?\.?)?$", re.I)


def read_amount(s) -> tuple[float | None, str]:
    """(rupees, state). Blank is unknown (None), never nought. 'about 12 lakh' is an estimate."""
    s = str(s if s is not None else "").strip()
    if not s or s.lower() in ("unknown", "not known", "?", "-", "na", "n/a"):
        return None, "unknown"
    m = _AMT.match(s)
    if not m:
        raise ValueError(f"'{clean(s)}' is not an amount we can read. Write it as 600000, 6,00,000 or 6 lakh")
    v = float(m.group(2).replace(",", ""))
    u = (m.group(3) or "").lower()
    v *= 1e7 if u.startswith("cr") else 1e5 if u.startswith("l") else 1
    return v, ESTIMATED if m.group(1) else EXACT


def read_yes_no(s) -> bool | None:
    if isinstance(s, bool):
        return s
    t = str(s if s is not None else "").strip().lower()
    if t in ("yes", "y", "true", "done", "registered"):
        return True
    if t in ("no", "n", "false", "missing"):
        return False
    if t in ("", "unknown", "?", "not known", "not sure"):
        return None
    raise ValueError(f"'{clean(s)}' should be yes, no or unknown")


# ------------------------------------------------------------------ the folder
def load(folder, on: date | None = None, ask=None, book=None) -> Family:
    """The Family in `folder`. `ask(file name) -> password` is called for each PDF. Raises FamilyError with every problem
    it found, not just the first."""
    folder = Path(folder)
    cfgs = [folder / n for n in ("family.yaml", "family.yml", "family.json") if (folder / n).exists()]
    if not folder.is_dir():
        raise FamilyError(f"There is no folder {folder}.")
    if not cfgs:
        raise FamilyError(f"There is no family.yaml in {folder}. Run 'python run_family.py --example' for one to fill in.")
    cfg = _config(cfgs[0])
    if book is None:
        from .book import EngineBook
        book = EngineBook()
    bad: list = []
    try:
        on = on or read_date(cfg.get("prepared_on")) or date.today()
    except ValueError as e:
        raise FamilyError(f"{cfgs[0].name}, prepared_on: {e}.") from None
    people = _people(cfg, bad)
    if bad:
        raise FamilyError(_list(bad))
    fam = Family(name=clean(cfg.get("family")), on=on, people=people, items=[], book=book, made_up=book.made_up,
                 keep=[clean(k) for k in cfg.get("keep") or []])
    try:
        fam.monthly_expenses = read_amount(cfg.get("monthly_expenses"))[0]
    except ValueError as e:
        bad.append(f"{cfgs[0].name}, monthly_expenses: {e}.")
    for g in cfg.get("goals") or []:
        try:
            when = str(g.get("when") or "")
            when = read_date(when + "-01" if re.fullmatch(r"\d{4}-\d{2}", when) else when)
            fam.goals.append(Goal(clean(g.get("name")), when, read_amount(g.get("amount"))[0]))
        except (ValueError, AttributeError) as e:
            bad.append(f"{cfgs[0].name}, goals: {e}.")

    named = set()
    for p, raw in zip(people, cfg["people"]):
        for fn in raw.get("statements") or []:
            path = folder / str(fn)
            named.add(path.name.lower())
            if not path.exists():
                bad.append(f"{fn} is listed for {p.name} in {cfgs[0].name} but is not in the folder.")
                continue
            try:
                items, notes = read_statement(path, p, people, on, book, ask)
                fam.items += items
                fam.notes += notes
            except ValueError as e:
                bad.append(f"{path.name}: {clean(e)}")
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() == ".pdf" and f.name.lower() not in named:
            bad.append(f"{clean(f.name)} is in the folder but {cfgs[0].name} does not say whose it is. Add it under that person's statements.")
    sheet = folder / SHEET
    if sheet.exists():
        fam.items += read_sheet(sheet, people, on, bad)
    if bad:
        raise FamilyError(_list(bad))
    _fund_details(cfg, fam, bad)
    if bad:
        raise FamilyError(_list(bad))
    if not fam.items:
        raise FamilyError("Nothing to show: no statement was listed and there is no other.csv.")
    fam.items, notes = once(fam.items, fam.who)
    fam.notes += notes
    return fam


def _list(bad):
    return bad[0] if len(bad) == 1 else f"{len(bad)} things to fix:\n" + "\n".join(f"  {i}. {b}" for i, b in enumerate(bad, 1))


def _config(path) -> dict:
    text = path.read_text(encoding="utf-8")
    try:
        if path.suffix == ".json":
            cfg = json.loads(text)
        else:
            import yaml
            cfg = yaml.safe_load(text)
    except Exception as e:
        line = getattr(getattr(e, "problem_mark", None), "line", None)
        raise FamilyError(f"{path.name} could not be read" + (f": check line {line + 1}." if line is not None else ".")) from None
    if not isinstance(cfg, dict) or not isinstance(cfg.get("people"), list) or not cfg["people"]:
        raise FamilyError(f"{path.name} needs a list of people.")
    extra = set(cfg) - FAMILY_FIELDS
    if extra:
        raise FamilyError(f"{path.name}: we do not know the word {', '.join(sorted(map(clean, extra)))}. It can have: {', '.join(sorted(FAMILY_FIELDS))}.")
    return cfg


def _people(cfg, bad) -> list:
    out = []
    for n, r in enumerate(cfg["people"], 1):
        if not isinstance(r, dict) or not str(r.get("name") or "").strip():
            bad.append(f"Person {n} in the family file has no name.")
            continue
        extra = set(r) - PEOPLE_FIELDS
        if extra:
            bad.append(f"{clean(r['name'])}: we do not know the word {', '.join(sorted(map(clean, extra)))}. A person can have: {', '.join(sorted(PEOPLE_FIELDS))}.")
        name = clean(r["name"])
        key = name.split()[0].lower()
        if any(p.key == key for p in out):
            key = name.lower()
        if any(p.key == key for p in out):
            bad.append(f"Two people are called {name}. Give one of them a second name so we can tell them apart.")
        by = r.get("birth_year")
        if by is not None and not (isinstance(by, int) and 1900 <= by <= date.today().year + 1):
            bad.append(f"{name}: birth_year should be a year such as 1974.")
            by = None
        try:
            used = read_amount(r.get("gains_used"))[0]
        except ValueError as e:
            bad.append(f"{name}, gains_used: {e}.")
            used = None
        out.append(Person(key, name, clean(r.get("relation")), by, used))
    return out


def find_owner(text, people) -> list:
    """Person keys for 'Meera', 'Meera and Arvind' or 'Meera & Arvind'"""
    keys = []
    for part in re.split(r"\s*(?:&|\+|/|,|;|\band\b)\s*", str(text or "").strip(), flags=re.I):
        if not part:
            continue
        t = part.lower()
        hit = [p for p in people if p.name.lower() == t] or [p for p in people if p.key == t or p.name.lower().split()[0] == t]
        if len(hit) != 1:
            raise ValueError(f"'{clean(part)}' is not one of the people in the family file ({', '.join(p.name for p in people)})")
        if hit[0].key not in keys:
            keys.append(hit[0].key)
    if not keys:
        raise ValueError("no owner is given")
    return keys


# ------------------------------------------------------------------ other.csv
def _split_amount(row, head) -> bool:
    """5,00,000 typed without double quotes lands in three cells: 5 | 00 | 000"""
    k = head.index("value")
    return bool(re.fullmatch(r"\d{1,3}\|\d{2,3}(\|\d{2,3})*", "|".join(c.strip() for c in row[k:k + 2])))


def read_sheet(path, people, on, bad) -> list:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return []
    head = [COLUMN_ALIASES.get(h.strip().lower().replace("_", " "), h.strip().lower().replace(" ", "_")) for h in rows[0]]
    unknown = [h for h in head if h and h not in COLUMNS]
    missing = [h for h in ("owner", "kind", "name", "value") if h not in head]
    if unknown or missing:
        bad.append(f"{path.name}: " + " ".join(filter(None, [
            f"we do not know the column {', '.join(map(clean, unknown))}." if unknown else "",
            f"the column {', '.join(missing)} is missing." if missing else "", f"The columns are: {', '.join(COLUMNS)}."])))
        return []
    out = []
    for n, row in enumerate(rows[1:], 2):
        if not any(c.strip() for c in row):
            continue
        if len(row) > len(head) and (any(c.strip() for c in row[len(head):]) or _split_amount(row, head)):
            bad.append(f"{path.name}, line {n}: more columns than the first line. If an amount has commas, put it in double quotes.")
            continue
        r = dict(zip(head, (c.strip() for c in row)))
        errs = []

        def get(col, how, default=None):
            try:
                return how(r.get(col))
            except ValueError as e:
                errs.append(str(e))
                return default

        kind = r.get("kind", "").strip().lower()
        kind = C.ALIASES.get(kind, kind)
        if kind not in C.KINDS:
            errs.append(f"we do not know the kind '{clean(r.get('kind'))}'. Use one of: {', '.join(C.KINDS)}")
        owners = get("owner", lambda s: find_owner(s, people), [])
        value, state = get("value", read_amount, (None, "unknown"))
        inv, amt = get("invested", read_amount, (None, ""))[0], get("next_amount", read_amount, (None, ""))[0]
        as_of, mat, nxt = get("as_of", read_date), get("matures", read_date), get("next_date", read_date)
        nominee = get("nominee", read_yes_no)
        rate = None
        if r.get("rate"):
            m = re.fullmatch(r"(\d{1,2}(?:\.\d+)?)\s*%?", r["rate"])
            if m:
                rate = float(m.group(1))
            else:
                errs.append(f"'{clean(r['rate'])}' is not a yearly rate. Write it as 7.1")
        if not r.get("name"):
            errs.append("it has no name")
        if value is not None and as_of is None and kind != "":
            errs.append("it has a value but no as_of date. Every figure on the page carries its date")
        if as_of and as_of > on:
            errs.append(f"its as_of date is after {on:%d %b %Y}, the day the page is prepared")
        if errs:
            bad.append(f"{path.name}, line {n}{' (' + clean(r['name']) + ')' if r.get('name') else ''}: " + "; ".join(errs) + ".")
            continue
        out.append(Item(kind, clean(r["name"]), owners, value, EXACT if value is None else state, as_of, inv, rate, mat, nxt, amt, nominee,
                        clean(r.get("where")), r.get("ref", ""), (r.get("isin") or "").strip().upper(), SHEET))
    return out


# ------------------------------------------------------------------ statements
def read_statement(path, person, people, on, book, ask=None) -> tuple[list, list]:
    """Items and notes from one CAS (PDF) or from the same thing already parsed by casparser (.json)"""
    from rebalance import cas
    if path.suffix.lower() == ".json":
        d = json.loads(path.read_text(encoding="utf-8"))
    elif path.suffix.lower() == ".pdf":
        import casparser
        pw = ask(path.name) if ask else None
        if not pw:
            raise ValueError("it needs its password")
        try:
            d = casparser.read_cas_pdf(str(path), pw, output="dict")
        except Exception as e:
            wrong = "password" in f"{type(e).__name__} {e}".lower()
            raise ValueError("the password did not open it. Try again." if wrong else
                             "it opened but could not be read as a CAMS, KFintech, NSDL or CDSL statement.") from None
        finally:
            del pw
        if not isinstance(d, dict):
            d = d.model_dump(by_alias=True, mode="json")
    else:
        raise ValueError("we read CAS statements as PDF files. Put anything else in other.csv.")
    kind = cas.cas_kind(d)
    if kind == "unknown":
        raise ValueError("this is not a CAMS, KFintech, NSDL or CDSL statement. " + cas.SEND_INSTEAD)
    demat = kind == "demat"
    has_funds = not demat or any(float(m.get("balance") or 0) > 1e-6 for a in d.get("accounts") or [] for m in a.get("mutual_funds") or [])
    items, notes = [], []
    as_of = cas._as_of(d)
    if not (d.get("statement_period") or {}).get("to"):
        notes.append(f"{person.name}’s statement does not say which day it is for. We have taken today.")
    if as_of > on:
        raise ValueError(f"it is dated {as_of:%d %b %Y}, after the day the page is prepared.")
    if has_funds:
        port = cas.portfolio_from_casparser(d)
        schemes = _schemes(d)
        for h in port.holdings:
            row = book.match(h.name, h.plan, code=h.code, isin=h.isin) if book.made_up else h.fund
            it = Item("fund", clean(h.name), [person.key], h.value or None, EXACT, as_of, None, ref=h.folio, isin=h.isin or "", source=path.name,
                      fund=row, lots=h.lots, exact_lots=h.exact_lots, units=h.units, nav=h.nav)
            if row is not None:
                it.name = str(row["name"])
            s = schemes.get((h.folio, h.name))
            cost_known = h.exact_lots or not demat or s is None or s.get("total_cost") not in (None, "") or s.get("avg_cost") not in (None, "")
            it.invested = h.invested if cost_known and h.invested else None
            if it.value is None:
                it.state = EXACT
                notes.append(f"{it.name}: the statement shows units but no value.")
            if s is not None and not demat:
                it.nominee = True if s.get("nominees") else None
                it.flows = cash_flows(s, h, as_of)
                if it.flows:
                    it.ret = xirr(it.flows)
            if demat and s is not None:
                it.owners = _demat_owners(s["_account"], person, people)
            held = ends(h.folio)
            it.where = (f"Folio {held}" if held else "In the fund house’s records") if not demat else f"Demat or folio {held}".strip()
            items.append(it)
    if demat:
        for a in d.get("accounts") or []:
            who = _demat_owners(a, person, people)
            held = ends(a.get("client_id"))
            where = "Demat account" + (f" {held}" if held else "") + (f", {clean(a.get('name')).title()}" if a.get("name") else "")
            for e in a.get("equities") or []:
                items.append(Item("share", clean(e.get("name") or e.get("isin")), list(who), float(e["value"]), EXACT, as_of, where=where,
                                  ref=str(a.get("client_id") or ""), isin=e.get("isin") or "", source=path.name))
            for b in a.get("bonds") or []:
                try:
                    mat = read_date(b.get("maturity_date"))
                except ValueError:
                    mat = None
                items.append(Item("bond", clean(b.get("name") or b.get("isin")), list(who), float(b["value"]), EXACT, as_of, matures=mat, where=where,
                                  rate=float(b["coupon_rate"]) if b.get("coupon_rate") else None, ref=str(a.get("client_id") or ""),
                                  isin=b.get("isin") or "", source=path.name))
        n = d.get("nps") or {}
        if n.get("value"):
            items.append(Item("nps", "National Pension System", [person.key], float(n["value"]), EXACT, as_of, where="NPS account " + ends(n.get("pran")),
                              ref=str(n.get("pran") or ""), source=path.name))
    else:
        seen = None if kind == "summary" else _gains_seen(d, book, on)
        if seen is None:
            person.gains_unclear = True
        else:
            person.gains_seen = (person.gains_seen or 0.0) + seen
    if d.get("parse_warnings"):
        notes.append(f"{len(d['parse_warnings'])} line(s) of {person.name}’s statement did not add up when read. Our team is checking them.")
    return items, notes


def _schemes(d) -> dict:
    out = {}
    for fo in d.get("folios") or []:
        for s in fo.get("schemes") or []:
            out[(str(fo.get("folio", "")), s["scheme"])] = s
    for a in d.get("accounts") or []:
        for m in a.get("mutual_funds") or []:
            out[(str(m.get("folio") or a.get("client_id") or ""), m.get("name") or m.get("isin") or "Unnamed fund")] = {**m, "_account": a}
    return out


def _demat_owners(account, person, people) -> list:
    """the person whose statement it is, then any joint holder who is one of the family"""
    keys = [person.key]
    for o in (account.get("owners") or [])[1:]:
        words = str(o.get("name") or "").lower().split()
        hit = [p for p in people if p.name.lower().split()[0] in words]
        if len(hit) == 1 and hit[0].key not in keys:
            keys.append(hit[0].key)
    return keys


_NO_CASH = {"DIVIDEND_REINVEST", "MISC"}
_BREAKS = ("GIFT", "SEGREGATION", "UNKNOWN", "BONUS", "MERGER")


def cash_flows(s, h, as_of) -> list | None:
    """Every rupee between the family and this holding, ending with today's value; None unless the record is complete:
    it starts from nothing, its units add up, and every row that moved units has an amount. Units that came as a gift or
    through a merger have no price the family paid, so they also give None."""
    if float(s.get("open") or 0) > 1e-6 or not h.exact_lots or not h.value or not s.get("transactions"):
        return None
    flows = []
    for t in s["transactions"]:
        ty = str(t.get("type") or "").upper()
        units, amt = float(t.get("units") or 0), t.get("amount")
        if any(b in ty for b in _BREAKS):
            return None
        if ty in _NO_CASH:
            continue
        if amt in (None, ""):
            if units:
                return None
            continue
        amt = abs(float(amt))
        d = read_date(str(t["date"])[:10])
        if ty.startswith("DIVIDEND_PAYOUT"):
            out = amt
        elif ty in ("STAMP_DUTY_TAX", "STT_TAX", "TDS_TAX") or ty.endswith("_TAX"):
            out = -amt
        elif units > 0:
            out = -amt
        elif units < 0:
            out = amt
        else:
            continue
        flows.append((d, out))
    return flows + [(as_of, h.value)] if flows else None


def _gains_seen(d, book, on) -> float | None:
    """long-term equity gains already taken this tax year, as far as this statement shows them. None when a redemption's
    purchase dates are not in it."""
    start, total = T.fy_start(on), 0.0
    for fo in d.get("folios") or []:
        for s in fo.get("schemes") or []:
            txs = [{"date": read_date(str(t["date"])[:10]), "units": float(t["units"]), "nav": float(t.get("nav") or 0),
                    "amount": float(t.get("amount") or 0), "type": t.get("type")} for t in s.get("transactions") or [] if t.get("units")]
            txs = T.cancel_reversals(txs)
            sales = [t for t in txs if t["units"] < 0 and start <= t["date"] <= on]
            if not sales:
                continue
            plan = "Direct" if re.search(r"\bdirect\b", s["scheme"], re.I) else "Regular"
            row = book.match(s["scheme"], plan, code=s.get("amfi"))
            if row is None or T.tax_class(row) != "equity":
                if row is None:
                    return None
                continue
            if float(s.get("open") or 0) > 1e-6:
                return None
            for t in sales:
                before = T.lots_fifo([x for x in txs if x["date"] < t["date"] or (x["date"] == t["date"] and x["units"] < 0 and txs.index(x) < txs.index(t))])
                sc = T.sell(before, -t["units"], t["date"], t["nav"], cls="equity", category=str(row["category"]), code=row["code"],
                            grandfather_nav=book.nav_2018(row["code"]))
                total += sc.lt_gain
    return total


def _fund_details(cfg, fam, bad):
    """what a statement cannot say: `funds:` in the family file, matched by the last digits of the folio or the name"""
    for r in cfg.get("funds") or []:
        extra = set(r) - FUND_FIELDS
        if extra:
            bad.append(f"funds: we do not know the word {', '.join(sorted(map(clean, extra)))}. It can have: {', '.join(sorted(FUND_FIELDS))}.")
            continue
        tail, name = re.sub(r"\W", "", str(r.get("folio_ends") or "")), str(r.get("name") or "").lower()
        hits = [i for i in fam.items if i.kind in ("fund", "share") and i.source != SHEET and (tail or name)
                and (not tail or re.sub(r"\W", "", i.ref.split("/")[0]).endswith(tail)) and (not name or name in i.name.lower())]
        if not hits:
            bad.append(f"funds: nothing in the statements matches {clean(r.get('name') or '')} {('folio ending ' + tail) if tail else ''}".strip() + ".")
        for i in hits:
            try:
                if r.get("held_with"):
                    i.owners = list(dict.fromkeys(i.owners + find_owner(r["held_with"], fam.people)))
                if "nominee" in r:
                    i.nominee = read_yes_no(r["nominee"])
                if r.get("where"):
                    i.where = clean(r["where"])
            except ValueError as e:
                bad.append(f"funds: {e}.")
