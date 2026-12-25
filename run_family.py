"""One private page for one family: what they have and owe, what needs doing, and what to do if one of them is not here.

    python run_family.py --example > clients/rao/family.yaml     # a blank family file to fill in
    python run_family.py --example-sheet > clients/rao/other.csv # a blank sheet for everything that is not a mutual fund
    python run_family.py clients/rao                             # the page unlocked, to check it before it goes out
    python run_family.py clients/rao --lock                      # what we send: a password-protected PDF, and the same
                                                                 # page as a locked HTML file; asks for a passphrase
    python run_family.py --sample                                # the made-up family for the website

Writes page_<date>.pdf and locked_page_<date>.html with --lock, page_<date>.html without. The family's folder must be one
git ignores (clients/ is). The team's guide: docs/family_page.md."""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EXAMPLE = """# The family file. Delete any line you do not know: the page then says what is missing. Amounts in rupees.
family: Rao                           # the surname, shown in the title
monthly_expenses: 150000              # what the family spends in a month, loan instalments included
people:
  - name: Meera                       # first names must differ; other.csv uses them
    relation:                         # shown under the name, e.g. Arvind's mother. A child's or a parent's money gets its own line
    birth_year: 1974
    statements: [meera_cas.pdf]       # CAS PDFs in this folder: CAMS, KFintech, NSDL or CDSL
    will: unknown                     # yes, no or unknown; then will_where and will_to
#    gains_used: 40000                # only if the family told us of long-term equity gain taken this tax year. The larger of
                                      # this and what the statements show is used
#    birth_date: 2010-03-14           # for a child, so that the page knows the day they turn 18
#    resident: no                     # lives outside India
#    died: 2026-05-02                 # still a holder in the papers
#    separate: yes                    # keep this person's money out of "what you can use"
  - name: Arvind
    statements: []
# loans: none                         # write this only when the family says there are none. Otherwise list each in other.csv
# home: none                          # the same for a home or land. Until both are known the page does not say "net worth"
goals:
  - name: College fees
    when: 2030-06
    amount: 2500000
cover: []                             # never in the total. For example:
#  - {who: Arvind, kind: life, name: Term policy, amount: 10000000, until: 2035-03-31, nominee: Meera, where: Blue file}
contacts: []                          # who the family calls if something happens:
#  - {who: The bank branch, for: Savings and deposits, phone: "00000 00000"}
income: []                            # what comes in each month, and what happens to it when that person is gone:
#  - {who: Arvind, what: Arvind's salary, amount: 300000, then: Stops}
keep: []                              # funds the family wants kept whatever the ratings say: parts of their names
funds: []                             # what a statement does not say, by the last digits of the folio. For example:
#  - folio_ends: "4411"
#    held_with: Arvind                # a joint holder
#    held_as: either or survivor      # or: both together
#    nominee: no                      # yes, no, unknown or the nominee's name
#    where: Folio ending 4411, kept in the blue file
decisions: []                         # - {on: 2026-06-20, what: Kept the PMS., why: ..., again: We look again in June 2027.}
corrections: []                       # - {on: 2026-12-24, what: What an earlier page had wrong.}
jobs: []                              # what we are doing for them: - {what: A duplicate policy bond, by: 2027-01-15}
"""
SHEET = """owner,kind,name,value,as_of,invested,rate,matures,maturity_value,next_date,next_amount,nominee,held_as,where,paper_seen,ref
Meera,savings,Savings account,1500000,20 Dec 2026,,,,,,,Arvind,,"Bank, branch",12 Dec 2026,
Meera and Arvind,fd,Fixed deposit,600000,30 Nov 2026,550000,7.1,14 Aug 2027,640000,,,no,either or survivor,Receipt in the blue file,,
Arvind,insurance,Savings policy,,,,,10 Mar 2034,,10 Mar 2027,120000,unknown,,Policy bond not found yet,,
Meera and Arvind,home,The flat we live in,about 1.4 crore,1 Jun 2026,,,,,,,,both together,Sale deed in the locker,,
Arvind,loan,Home loan,3200000,30 Nov 2026,,8.4,5 Jun 2034,,5 Jan 2027,45000,,,Statement by email,,
"""


def ask_passphrase(known) -> str | None:
    """typed twice, or made by us and shown once. Never an argument, never written anywhere"""
    from family.lock import LONGEST, make_passphrase, spaced, tidy, weakness
    pw = getpass.getpass("Passphrase for the family (leave empty and we make one): ")
    if not tidy(pw):
        pw = make_passphrase()
        print(f"\nPassphrase: {pw}\nThis is shown once and kept nowhere. Give it to the family by phone, not in the message that carries the page.\n")
        return pw
    if why := weakness(pw, known):
        print(why, file=sys.stderr)
        return None
    if tidy(getpass.getpass("Once more: ")) != tidy(pw):
        print("The two did not match. Nothing was written.", file=sys.stderr)
        return None
    if len(spaced(pw)) > LONGEST:
        print(f"That is over {LONGEST} characters, and some PDF readers cannot take more. Use a shorter one.", file=sys.stderr)
        return None
    print(f'In a PDF reader, type it in small letters, exactly as: {spaced(pw)}')
    return pw


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?", help="the family's folder, e.g. clients/rao")
    ap.add_argument("--lock", action="store_true", help="lock the page with a passphrase (asked for, never given here)")
    ap.add_argument("--on", metavar="DATE", help="the day the page is prepared, e.g. 2027-01-04 (default: today)")
    ap.add_argument("--sample", action="store_true", help="build the made-up family (family/sample/)")
    ap.add_argument("--example", action="store_true", help="print a blank family file")
    ap.add_argument("--example-sheet", action="store_true", help="print a blank other.csv")
    a = ap.parse_args(argv)
    if a.example or a.example_sheet:
        print(EXAMPLE if a.example else SHEET, end="")
        return 0
    if not a.sample and not a.folder:
        ap.error("give the family's folder, or --sample")
    from family import render
    from family.statements import FamilyError, load
    try:
        if a.sample:
            from family.book import SampleBook
            fam, out = load(ROOT / "family" / "sample", book=SampleBook()), ROOT / "clients" / "sample"
            render.SAMPLE.write_text(render.fragment(fam, level=2), encoding="utf-8")
            print(f"for the website: {render.SAMPLE.relative_to(ROOT)}")
        else:
            out = Path(a.folder)
            fam = load(out, on=date.fromisoformat(a.on) if a.on else None,
                       ask=lambda f: os.environ.get("CAS_PASSWORD") or getpass.getpass(f"Password for {f}: "))
    except FamilyError as e:
        print(e, file=sys.stderr)
        return 1
    except ValueError:
        print("Write --on as 2027-01-04.", file=sys.stderr)
        return 1
    from family import safe
    for t in fam.team:
        print("check:", t, file=sys.stderr)
    try:
        safe.check(out)
        out.mkdir(parents=True, exist_ok=True)
        plain = out / f"page_{fam.on:%Y-%m-%d}.html"
        if not a.lock:
            wrote = [safe.write(plain, render.page(fam))]
        else:
            from family.history import save
            from family.lock import NoBrowser, encrypt_pdf, lock, print_pdf
            known = [fam.name, out.name, *(p.name for p in fam.people)]
            pw = ask_passphrase(known)
            if pw is None:
                return 1
            wrote = []
            try:
                wrote.append(safe.write(out / f"page_{fam.on:%Y-%m-%d}.pdf", encrypt_pdf(print_pdf(render.page(fam, paper=True)), pw)))
            except NoBrowser as e:
                print(f"No PDF was made. {e}", file=sys.stderr)
            wrote.append(safe.write(out / f"locked_page_{fam.on:%Y-%m-%d}.html", lock(render.page(fam, locked=True), pw)))
            del pw
            if not a.sample:
                save(fam, out)          # so that the next page can say what changed
            left = sorted(out.glob("page_*.html"))
            if left and input(f"{len(left)} unlocked cop{'y is' if len(left) == 1 else 'ies are'} still in {out}. Delete? [Y/n] ").strip().lower() in ("", "y", "yes"):
                for x in left:
                    x.unlink()
    except safe.UnsafeFolder as e:
        print(e, file=sys.stderr)
        return 1
    from family.findings import find, unseen
    from family.money import inr
    v, word = fam.net
    print(f"{len(fam.items)} holdings; {'net worth' if fam.is_net_worth else 'investments seen'} {word + ' ' if word != 'exact' else ''}{inr(v) if v is not None else 'not known'}; "
          f"{len(find(fam))} findings, {len(unseen(fam))} things we could not see")
    for w in wrote:
        print(f"wrote: {w}")
    if not a.lock:
        print("This file is not locked. Use --lock for what goes to the family.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
