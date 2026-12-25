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
from .model import SHEET, Cover, Family, Goal, Item, Person, before_2018, once, ref_key
from .money import ESTIMATED, EXACT, inr, xirr

PEOPLE_FIELDS = {"name", "relation", "birth_year", "birth_date", "statements", "gains_used", "died", "resident", "separate", "will", "will_where", "will_to"}
FAMILY_FIELDS = {"family", "prepared_on", "monthly_expenses", "people", "goals", "keep", "funds", "loans", "home", "cover", "contacts", "income", "decisions",
                 "corrections", "jobs"}
FUND_FIELDS = {"folio_ends", "name", "held_with", "nominee", "where", "held_as", "paper_seen"}
COVER_FIELDS = {"who", "kind", "amount", "until", "name", "nominee", "where"}
COLUMNS = ("owner", "kind", "name", "value", "as_of", "invested", "rate", "matures", "next_date", "next_amount", "nominee", "where", "ref", "isin",
           "held_as", "maturity_value", "paper_seen", "counts")
COLUMN_ALIASES = {"as of": "as_of", "date": "as_of", "maturity": "matures", "maturity date": "matures", "matures on": "matures", "next": "next_date",
                  "next instalment": "next_date", "amount due": "next_amount", "account": "ref", "account number": "ref", "type": "kind",
                  "holding": "name", "person": "owner", "interest": "rate", "where kept": "where", "where the paper is": "where",
                  "held as": "held_as", "how held": "held_as", "value at maturity": "maturity_value", "maturity amount": "maturity_value", "paper seen on": "paper_seen",
                  "seen": "paper_seen", "expected back": "counts"}


class FamilyError(ValueError):
    """something in the folder needs fixing; the message lists every problem in plain English"""


# ------------------------------------------------------------------ text, dates and amounts as people write them
_PAN = re.compile(r"(?<![A-Z0-9])[A-Z]{5}[ -]?\d{4}[ -]?[A-Z](?![A-Z0-9])|[A-Z]{5}\d{4}[A-Z]", re.I)
_LONG = re.compile(r"(?<![₹\d,.])\d(?:[ -]?\d){7,}(?!\d)")


def clean(text) -> str:
    """text that may be shown: PANs removed, account and other long numbers cut to their last four digits"""
    s = " ".join(str(text or "").replace("[[", "").replace("]]", "").split())
    s = _PAN.sub("[PAN removed]", s)

    def short(m):
        if re.fullmatch(r"\d{4}-\d\d-\d\d|\d\d-\d\d-\d{4}", m.group()):       # a date, not an account number
            return m.group()
        return "ending " + re.sub(r"\D", "", m.group())[-4:]
    return _LONG.sub(short, s)


_SECRET = re.compile(r"\b(pw|pwd|password|passcode|pass ?word|pin|mpin|otp|cvv|locker code|combination)\b", re.I)


def clean_where(text) -> str:
    """where a paper is kept: no passwords, and numbers, e-mails and UPI ids cut short"""
    if _SECRET.search(str(text or "")):
        raise ValueError("'where' must not hold a password, PIN or code. Say who keeps it, never what it is")
    s = re.sub(r"[\w.+-]+@[\w.-]+", "[address removed]", clean(text))
    return re.sub(r"(?<![\d-])\d{6,}(?![\d-])", lambda m: "ending " + m.group()[-4:], s)


def ends(ref) -> str:
    """'ending 4411' for a folio or account number, '' when there is none"""
    d = re.sub(r"[^0-9A-Za-z]", "", str(ref or "").split("/")[0])
    return f"ending {d[-4:]}" if len(d) >= 4 else ""


def read_date(s) -> date | None:
    s = str(s or "").strip()
    if not s:
        return None
    given, s = s, re.sub(r"\bsept\b\.?", "Sep", re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", s.replace(",", " "), flags=re.I), flags=re.I)
    s = " ".join(s.split())
    for f in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y", "%d %b %Y", "%d %B %Y", "%d-%b-%Y", "%d-%b-%y", "%d/%m/%y", "%d-%m-%y", "%d %b %y", "%d %B %y"):
        try:
            d = datetime.strptime(s, f).date()
        except ValueError:
            continue
        if not 1950 <= d.year <= 2100:
            break
        return d
    raise ValueError(f"'{clean(given)}' is not a date we can read. Write it as 14 Aug 2027 or 2027-08-14")


_AMT = re.compile(r"^(about|approx\.?|approximately|around|~)?\s*(?:₹|rs\.?|inr)?\s*([\d,]*\.?\d+)\s*(lakhs?|lacs?|l|crores?|crs?)?\.?\s*(?:/-)?$", re.I)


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
    if t in ("yes", "y", "true", "done", "registered", "on record"):
        return True
    if t in ("no", "n", "false", "missing", "nil", "none", "opted out", "not registered"):
        return False
    if t in ("", "unknown", "?", "not known", "not sure"):
        return None
    raise ValueError(f"'{clean(s)}' should be yes, no or unknown")


def read_nominee(s) -> tuple:
    """(yes, no or unknown; the name). Families may write yes, no or the nominee's name"""
    try:
        return read_yes_no(s), ""
    except ValueError:
        t = clean(s)
        if re.search(r"\d", t) or len(t) > 60:
            raise ValueError(f"'{t}' should be yes, no, unknown or the nominee’s name") from None
        return True, t


def statement_nominee(names) -> tuple:
    """the same from a fund statement, which may print 'Not Registered' or 'Opted out' where a name would be"""
    real = [clean(n) for n in names or [] if str(n).strip() and not re.search(r"\b(not|nil|none|opt\w*|no nominee|without)\b", str(n), re.I)]
    if real:
        shown = [n.title() if n.isupper() else n for n in real if not re.search(r"\b(record|registered|yes|available)\b", n, re.I)]
        return True, ", ".join(shown)
    return (False if names else None), ""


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
    core = [p for p in people if not p.own_line and not p.died and p.minor(on) is not True]
    if not core:                           # everyone is somebody's mother or son: then the adults are the family
        for p in people:
            if p.separate is None and p.minor(on) is not True and not p.huf:
                p.separate = False
    _extras(cfg, fam, cfgs[0].name, bad)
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
                items, notes = read_statement(path, p, people, on, book, ask, fam.team, _typed(folder / SHEET))
                fam.items += items
                fam.notes += notes
            except ValueError as e:
                bad.append(f"{path.name}: {clean(e)}")
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() == ".pdf" and f.name.lower() not in named:
            bad.append(f"{clean(f.name)} is in the folder but {cfgs[0].name} does not say whose it is. Add it under that person's statements.")
    sheet = folder / SHEET
    if sheet.exists():
        fam.items += read_sheet(sheet, people, on, bad, book)
    if bad:
        raise FamilyError(_list(bad))
    _fund_details(cfg, fam, bad)
    if bad:
        raise FamilyError(_list(bad))
    if not fam.items:
        raise FamilyError("Nothing to show: no statement was listed and there is no other.csv.")
    fam.items, notes, team, bad = once(fam.items, fam.who)
    if bad:
        raise FamilyError(_list([b + "." for b in bad]))
    fam.notes += notes
    fam.team += team
    _settle_gains(fam)
    from .history import load_last
    fam.last = load_last(folder, on)
    old = [i for i in fam.items if i.kind == "fund" and i.exact_lots and i.tax_class == "equity" and before_2018(i) and book.nav_2018(i.fund["code"]) is None]
    if old:
        fam.team.append("No price of 31 January 2018 for " + ", ".join(sorted({i.name for i in old})) + ". Their gain is left out of the gain room.")
    return fam


def _extras(cfg, fam, fn, bad):
    """what only the family can say: loans, cover, whom to call, decisions"""
    def rows(key, fields):
        for r in cfg.get(key) or []:
            r = {"on" if k is True else k: v for k, v in r.items()} if isinstance(r, dict) else r      # YAML reads a bare `on:` as true
            if not isinstance(r, dict) or set(r) - fields:
                bad.append(f"{fn}, {key}: each entry can have: {', '.join(sorted(fields))}.")
                continue
            yield r
    for k in ("loans", "home"):
        if k in cfg:
            if str(cfg[k]).strip().lower() not in ("none", "no", "false"):
                bad.append(f"{fn}, {k}: write 'none' if there are none. Otherwise leave it out and list each one in other.csv.")
            else:
                fam.told[k] = True
    try:
        for r in rows("cover", COVER_FIELDS):
            who, kind = find_owner(r.get("who"), fam.people), str(r.get("kind") or "").lower()
            if kind not in ("life", "health", "accident"):
                raise ValueError("the kind of cover is life, health or accident")
            for w in who:
                fam.cover.append(Cover(w, kind, read_amount(r.get("amount"))[0], read_date(r.get("until")), clean(r.get("name")), clean(r.get("nominee")), clean_where(r.get("where"))))
        for r in rows("contacts", {"who", "for", "phone"}):
            tel = str(r.get("phone") or "").strip()
            if tel and not re.fullmatch(r"[+\d][\d -]{4,17}", tel):
                raise ValueError(f"{clean(r.get('who'))}: the phone number should be digits and spaces, in quotes")
            fam.contacts.append((clean(r.get("who")), clean(r.get("for")), tel))
        for r in rows("income", {"who", "what", "amount", "then"}):
            fam.income.append((find_owner(r.get("who"), fam.people)[0], clean(r.get("what")), read_amount(r.get("amount"))[0], clean(r.get("then"))))
        for r in rows("decisions", {"on", "what", "why", "again"}):
            fam.decisions.append((read_date(r.get("on")), clean(r.get("what")), clean(r.get("why")), clean(r.get("again"))))
        for r in rows("corrections", {"on", "what"}):
            fam.corrections.append((read_date(r.get("on")), clean(r.get("what"))))
        for r in rows("jobs", {"what", "by"}):
            fam.jobs.append((clean(r.get("what")), read_date(r.get("by"))))
    except ValueError as e:
        bad.append(f"{fn}: {e}.")


def _typed(sheet) -> dict:
    """{last four of an account number: rupees typed in other.csv against it}: what a statement lists but cannot be read"""
    out: dict = {}
    if sheet.exists():
        for r in csv.DictReader(io.StringIO(sheet.read_bytes().decode("utf-8-sig", errors="replace"))):
            r = {str(k or "").strip().lower(): v for k, v in r.items()}
            try:
                v = read_amount(r.get("value"))[0]
            except ValueError:
                continue
            ref = ref_key(r.get("ref"))
            if v and len(ref) >= 4:
                out[ref[-4:]] = out.get(ref[-4:], 0.0) + v
    return out


def _settle_gains(fam):
    """long-term gain already taken this tax year, per person, each folio counted once however many files it is in"""
    first, best = {}, {}
    for p in fam.people:
        for k, t in p.takings.items():
            first.setdefault(k, p.key)
            if k not in best or (t[1], t[0] is not None, t[2]) > (best[k][1], best[k][0] is not None, best[k][2]):
                best[k] = t
    holder = {(ref_key(i.ref), _what(i)): i.owners[0] for i in fam.items if i.kind == "fund"}
    for p in fam.people:
        mine = [t for k, t in best.items() if holder.get(k, first[k]) == p.key]
        if not mine:
            p.gains_unclear = p.gains_unclear or bool(p.takings) and not all(best[k][1] for k in p.takings)
            p.gains_seen = 0.0 if p.takings and not p.gains_unclear else None
            continue
        p.gains_unclear = any(g is None or not ok for g, ok, _ in mine)
        p.gains_seen = None if p.gains_unclear else sum(g for g, _, _ in mine)
        if p.gains_used is not None and p.gains_seen is not None and abs(p.gains_used - p.gains_seen) > 1:
            fam.team.append(f"{p.name}: the family file says {inr(p.gains_used)} of long-term gain was taken this tax year; the statements show {inr(p.gains_seen)}. "
                            "The page uses the larger. Check which is right.")
    for p in fam.people:
        got = sum(t[0] or 0 for t in p.takings.values())
        if got > 0 and p.minor(fam.on):
            fam.notes.append(f"{p.name}’s statement shows {inr(got)} of gain taken this tax year. A child’s gain counts with a parent’s, and it has not been taken off the room shown.")


def _what(i) -> str:
    return i.same_fund_key + ("|direct" if i.direct else "")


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
        dates = {}
        for f in ("birth_date", "died"):
            try:
                dates[f] = read_date(r.get(f))
            except ValueError as e:
                bad.append(f"{name}, {f}: {e}.")
        yes = {}
        for f in ("resident", "separate", "will"):
            try:
                yes[f] = read_yes_no(r.get(f))
            except ValueError as e:
                bad.append(f"{name}, {f}: {e}.")
        try:
            will_where = clean_where(r.get("will_where"))
        except ValueError as e:
            bad.append(f"{name}: {e}.")
            will_where = ""
        by = r.get("birth_year") or (dates["birth_date"].year if dates.get("birth_date") else None)
        if by is not None and not (isinstance(by, int) and 1900 <= by <= date.today().year + 1):
            bad.append(f"{name}: birth_year should be a year such as 1974.")
            by = None
        try:
            used = read_amount(r.get("gains_used"))[0]
        except ValueError as e:
            bad.append(f"{name}, gains_used: {e}.")
            used = None
        out.append(Person(key, name, clean(r.get("relation")), by, used, born=dates.get("birth_date"), died=dates.get("died"), resident=yes.get("resident") is not False,
                          separate=yes.get("separate"), will=yes.get("will"), will_where=will_where, will_to=clean(r.get("will_to"))))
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


def read_sheet(path, people, on, bad, book=None) -> list:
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
        nominee, nominee_name = get("nominee", read_nominee, (None, ""))
        mval = get("maturity_value", read_amount, (None, ""))[0]
        seen, where, counts = get("paper_seen", read_date), get("where", clean_where, ""), get("counts", read_yes_no)
        if kind in C.KINDS and kind != "loan" and re.search(C.LOAN_WORDS, r.get("name", ""), re.I) and kind != "lent":
            errs.append("this reads like money you owe. Use the kind 'loan', with what is still owed as the value")
        if str(r.get("value", "")).strip().startswith("-"):
            errs = [x for x in errs if "is not an amount" not in x] + ["a value cannot be negative. Money owed goes under the kind 'loan', as a plain amount"]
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
        it = Item(kind, clean(r["name"]), owners, value, EXACT if value is None else state, as_of, inv, rate, mat, nxt, amt, nominee,
                  where, r.get("ref", ""), (r.get("isin") or "").strip().upper(), SHEET, nominee_name=nominee_name, held_as=clean(r.get("held_as")).lower(),
                  maturity_value=mval, paper_seen=seen, counts=counts is not False)
        if kind == "fund" and book is not None:
            it.fund = book.match(r["name"], "Direct" if re.search(r"\bdirect\b", r["name"], re.I) else "Regular", isin=it.isin or None)
        out.append(it)
    return out


# ------------------------------------------------------------------ statements
def read_statement(path, person, people, on, book, ask=None, team=None, typed=None) -> tuple[list, list]:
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
    team = [] if team is None else team
    kind = cas.cas_kind(d)
    if kind == "unknown":
        raise ValueError("this is not a CAMS, KFintech, NSDL or CDSL statement. " + cas.SEND_INSTEAD)
    demat = kind == "demat"
    if demat:
        _check_demat(d, typed or {}, team, path.name)
        if path.suffix.lower() == ".pdf":
            team.append(f"{path.name}: compare the grand total printed on its first page with {inr(_demat_total(d))}, which is what we read. "
                        "The reader skips AIF units, government securities, preference shares and NPS in an NSDL statement. Type those in other.csv.")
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
            if h.exact_lots and not demat:
                lots = sum(l.units * l.cost for l in h.lots)
                if it.invested and abs(it.invested - lots) > .01 * max(lots, 1):
                    team.append(f"{it.name}: the statement prints a cost of {inr(it.invested)} but its own purchases come to {inr(lots)}. The page uses the purchases.")
                it.invested = lots or None
            if it.value is None:
                it.state = EXACT
                notes.append(f"{it.name}: the statement shows units but no value.")
            if s is not None and not demat:
                it.nominee, it.nominee_name = statement_nominee(s.get("nominees"))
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
        for k, t in _takings(d, book, on, as_of, kind == "summary").items():
            old = person.takings.get(k)
            if old is None or (t[1], t[0] is not None, t[2]) > (old[1], old[0] is not None, old[2]):
                person.takings[k] = t
    if d.get("parse_warnings"):
        notes.append(f"{len(d['parse_warnings'])} line(s) of {person.name}’s statement did not add up when read. Our team is checking them.")
    return items, notes


def _demat_total(d) -> float:
    return sum(float(x.get("value") or 0) for a in d.get("accounts") or [] for b in ("equities", "bonds", "mutual_funds") for x in a.get(b) or []) \
        + float((d.get("nps") or {}).get("value") or 0)


def _check_demat(d, typed, team, fn):
    """Our rows against the total the statement prints for each account. Whatever the reader skipped must be typed in
    other.csv against that account number; until it is, there is no page"""
    for a in d.get("accounts") or []:
        printed = a.get("balance")
        if printed in (None, "") or not float(printed):
            continue
        got = sum(float(x.get("value") or 0) for b in ("equities", "bonds", "mutual_funds") for x in a.get(b) or [])
        tail = ref_key(a.get("client_id"))[-4:]
        gap = float(printed) - got
        if abs(gap) <= 1 or abs(gap - typed.get(tail, 0.0)) <= 1:
            continue
        raise ValueError(f"the account ending {tail or 'not shown'} prints a total of {inr(float(printed))}, but the holdings we could read come to {inr(got)}. "
                         f"{inr(abs(gap))} is {'missing' if gap > 0 else 'too much'}. Look for an AIF, government security, preference share or NPS holding on that page and add it to "
                         "other.csv with this account number as its ref.")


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


def _takings(d, book, on, as_of, summary) -> dict:
    """{(folio, fund): (long-term equity gain taken this tax year or None, whether the statement covers the year, its date)}.
    A statement that starts after 1 April, or ends long before the page, does not speak for the year."""
    start, out = T.fy_start(on), {}
    try:
        begins = read_date((d.get("statement_period") or {}).get("from"))
    except ValueError:
        begins = None
    covers = not summary and begins is not None and begins <= start and (on - as_of).days <= C.STATEMENT_FRESH
    for fo in d.get("folios") or []:
        for s in fo.get("schemes") or []:
            plan = "Direct" if re.search(r"\bdirect\b", s["scheme"], re.I) else "Regular"
            row = book.match(s["scheme"], plan, code=s.get("amfi"))
            key = (ref_key(fo.get("folio")), str(row["pair_key"]) + ("|direct" if str(row["plan_type"]) == "Direct" else "") if row is not None else clean(s["scheme"]).lower())
            out[key] = (_taken(s, row, book, start, on), covers, as_of)
    return out


def _taken(s, row, book, start, on) -> float | None:
    txs = [{"date": read_date(str(t["date"])[:10]), "units": float(t["units"]), "nav": float(t.get("nav") or 0),
            "amount": float(t.get("amount") or 0), "type": t.get("type")} for t in s.get("transactions") or [] if t.get("units")]
    txs = T.cancel_reversals(txs)
    sales = [t for t in txs if t["units"] < 0 and start <= t["date"] <= on]
    if not sales or (row is not None and T.tax_class(row) != "equity"):
        return 0.0
    if row is None or float(s.get("open") or 0) > 1e-6:
        return None
    total = 0.0
    for t in sales:
        before = T.lots_fifo([x for x in txs if x["date"] < t["date"] or (x["date"] == t["date"] and x["units"] < 0 and txs.index(x) < txs.index(t))])
        old = any(l.date and l.date <= T.C.TAX["equity"]["grandfather_date"] for l in before)
        price = book.nav_2018(row["code"]) if old else None
        sc = T.sell(before, -t["units"], t["date"], t["nav"], cls="equity", category=str(row["category"]), code=row["code"], grandfather_nav=price)
        if old and price is None and any(x.lot_date and x.lot_date <= T.C.TAX["equity"]["grandfather_date"] for x in sc.slices):
            return None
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
                    i.nominee, i.nominee_name = read_nominee(r["nominee"])
                if r.get("where"):
                    i.where = clean_where(r["where"])
                if r.get("held_as"):
                    i.held_as = clean(r["held_as"]).lower()
                if r.get("paper_seen"):
                    i.paper_seen = read_date(r["paper_seen"])
            except ValueError as e:
                bad.append(f"funds: {e}.")
