"""One private page for one family: everything they hold, what needs attention, and the year ahead.

    python run_family.py --example > clients/rao/family.yaml     # a blank family file to fill in
    python run_family.py --example-sheet > clients/rao/other.csv # a blank sheet for everything that is not a mutual fund
    python run_family.py clients/rao --lock                      # the page, locked; asks for passwords as it needs them
    python run_family.py clients/rao                             # the same page unlocked, to check it before it goes out
    python run_family.py --sample                                # the made-up family for the website

Writes clients/<family>/page_<date>.html, or locked_page_<date>.html with --lock. clients/ is git-ignored. The team's
guide: docs/family_page.md."""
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
monthly_expenses: 150000              # what the family spends in a month; decides how much cash is kept ready
people:
  - name: Meera                       # first names must differ; other.csv uses them
    relation:                         # shown under the name, e.g. Arvind's mother
    birth_year: 1974                  # under 18: gains count with a parent's
    statements: [meera_cas.pdf]       # CAS PDFs in this folder: CAMS, KFintech, NSDL or CDSL
    gains_used: 0                     # long-term equity gain already taken this tax year, if the family has told us
  - name: Arvind
    statements: []
goals:
  - name: College fees
    when: 2030-06
    amount: 2500000
keep: []                              # funds the family wants kept whatever the ratings say: parts of their names
funds: []                             # what a statement does not say, by the last digits of the folio. For example:
#  - folio_ends: "4411"
#    held_with: Arvind                # a joint holder
#    nominee: no                      # yes, no or unknown
#    where: Folio ending 4411, kept in the blue file
"""
SHEET = """owner,kind,name,value,as_of,invested,rate,matures,next_date,next_amount,nominee,where,ref
Meera,savings,Savings account,1500000,31 Dec 2026,,,,,,yes,"Bank, branch",
Meera and Arvind,fd,Fixed deposit,600000,31 Dec 2026,550000,7.1,14 Aug 2027,,,no,Receipt in the blue file,
Arvind,insurance,Savings policy,,,,,10 Mar 2034,10 Mar 2027,120000,unknown,Policy bond not found yet,
"""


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
    out.mkdir(parents=True, exist_ok=True)
    page = render.page(fam)
    name = f"page_{fam.on:%Y-%m-%d}.html"
    if a.lock:
        from family.lock import LEAST_LENGTH, lock, make_passphrase, tidy
        pw = getpass.getpass("Passphrase for the family (leave empty and we make one): ")
        if tidy(pw):
            if len(tidy(pw)) < LEAST_LENGTH:
                print(f"Use at least {LEAST_LENGTH} characters. Four or more unrelated words work well.", file=sys.stderr)
                return 1
            if getpass.getpass("Once more: ") != pw:
                print("The two did not match. Nothing was written.", file=sys.stderr)
                return 1
        else:
            pw = make_passphrase()
            print(f"\nPassphrase: {pw}\nThis is shown once and kept nowhere. Give it to the family by phone, not in the message that carries the page.\n")
        page, name = lock(page, pw), "locked_" + name
        del pw
    path = out / name
    path.write_text(page, encoding="utf-8")
    from family.findings import find, unseen
    from family.money import words
    print(f"{len(fam.items)} holdings, {words(fam.total)}; {len(find(fam))} findings, {len(unseen(fam))} things we could not see")
    print(f"page: {path}" + ("" if a.lock or a.sample else "\nThis file is not locked. Use --lock for the one that goes to the family."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
