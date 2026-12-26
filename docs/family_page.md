# The family page

One private page per family: what they have and owe, what needs doing, what to do if one of them is not here, and what we could
not see. Our team prepares it. The family receives a password-protected PDF, and the same page as a locked HTML file.

1. Make `clients/<family>/` (git ignores it; the tool refuses any folder that git does not ignore) and put the family's CAS PDFs in it.
   Ask for the detailed CAS from the first purchase up to today. One that starts after 1 April cannot say what was redeemed this tax year.
2. `python run_family.py --example > clients/<family>/family.yaml` and fill it in: people, whose statement is whose, monthly expenses,
   goals, wills, cover, whom to call. Write `loans: none` or `home: none` only when the family has said so.
3. `python run_family.py --example-sheet > clients/<family>/other.csv` and add everything that is not a mutual fund. Leave a value blank when
   you do not know it. Never type 0 for "do not know".
4. `python run_family.py clients/<family>` and read the page against the papers. Problems are listed at once, in plain English. Lines that
   start with `check:` are for our team only and are not on the page.
5. `python run_family.py clients/<family> --lock` makes what we send: `page_<date>.pdf` and `locked_page_<date>.html`. Give the passphrase by
   phone, never in the same message. The tool offers to delete the unlocked copy.

First time on a computer: `pip install -r requirements.txt -r rebalance/requirements.txt`, then `playwright install chromium` for the PDF.

## Good to know

- **Kinds in other.csv:** savings, fund, share, pms, fd, bond, aif, insurance, ppf, epf, nps, business, other; home, gold; lent; loan. For a
  loan, `value` is what is still owed, `next_amount` the monthly instalment and `matures` the last one. Amounts can be `6,00,000`, `6 lakh`,
  `Rs. 6,00,000/-` or `about 6 lakh`; dates `14 Aug 2027`. Two owners: `Meera and Arvind`.
- **Nominee:** write the name when you know it, else yes, no or unknown. `late Raghav` marks a nominee who has died.
- **Never type a password, PIN or locker code** under `where`: the tool refuses it. Say who keeps it.
- **The same holding in two files** is counted once when the account number matches (`ref` in other.csv). If the tool cannot tell, it stops and
  asks. Look-alikes without a number are both counted, and the page says so.
- **Demat statements:** our reading is checked against the total printed for each account. The reader skips AIF units, government securities,
  preference shares and NPS in an NSDL statement. When the two differ the tool stops; type the missing holding in other.csv with that
  account's number as its `ref`. EPF, PPF and NPS balances are typed by hand.
- **Fund marks** (Keep, Review) are the rebalance tool's rules, not new ones. Everything else is tracked, not marked.
- **What changed:** `--lock` also keeps `values_<date>.json` beside the page, with no account number in it. The next page compares itself with it.
- **The PDF** opens in ordinary phone and computer PDF readers. It wants small letters, with single spaces or none. The locked HTML ignores
  capitals, spaces and dashes; an app's file preview may not run it, so save it and open it in the browser. A lost passphrase cannot be
  recovered; make the page again. Printing or saving after opening leaves a copy that is not locked.
- `python run_family.py --sample` rebuilds the made-up family (`family/sample/`) and the copy the website uses
  (`family.render.sample_fragment()`). Run it after any change to `family/`; a test fails if you forget.
- Numbers you can change: `family/config.py`.

## How it is built, and why

There is no Indian standard for a family's statement. The nearest written one is the US accountants' rule for personal statements
(SOP 82-1, now ASC 274): current values of what is owned, less current amounts owed, on one date. We follow it except where noted.

- **Two figures, never mixed.** Net worth is what the family has less what it owes. Usable money is what could be in the bank within a week, less
  what is promised in the next 30 days. A child's, a parent's or an HUF's money is in the first and has its own line in the second.
- **Two blocks.** Money, and home, land and jewellery. The second never counts as money in reach and never enters a return.
- **Words follow what we know.** Something without a value: "at least". A loan without a balance: "at most". Loans or a home not spoken about:
  "Investments we have seen", never net worth.
- **Reach is when the bank account is credited, on the worst ordinary day:** today; within a week (funds with no lock-in, listed shares); within weeks (PMS,
  and anything past its date that we have not seen in the bank); early, at a cost (a deposit broken early, a policy, PPF, EPF, NPS); on a fixed
  date (AIFs, bonds, locked units); and "we do not know" when our papers give no date.
- **A drawing is understood in three seconds or it goes.** What the family has is plain bars, one a kind, largest first, all on one scale, with no key. A kind with no
  value has words and no bar. The year is one dated list with a bar for each month; a month in which more goes out than comes in is yellow, the only
  use of yellow in a drawing, and one sentence says what to do about it.
- **Three things are open on a screen:** what needs a decision, what there is, and what the year brings. Every other section is behind its own heading, and nothing folds inside a fold.
- **Round money in headings, exact rupees in the rows.** Where rounding loses something and no row says it, the finding adds a row, "In full".
- **The PDF is set for a reader of 68:** 10.5pt for what is read, never under 9pt; findings in one column, each kept whole; the sheet for when one of them is not here comes
  last. The sample is 9 pages; a larger family can take more, and that sheet can run to a second side.
- **Every value has a date and says where it came from.** An old one stays in the total and is flagged. The age limits are ours.
- **Growth and money added are kept apart.** Per holding: put in, worth now, and a yearly return only from a complete record of more than a year. For
  the family: how much was put in where we know it, and how much of the total that covers. No family-wide yearly return.
- **The change since the last page adds up to the rupee:** growth, money added or taken out, loans paid down, estimates revised, what we cannot split,
  and what was found or corrected. A folio we traced is not growth.
- **Tax is not taken off** (the US rule shows it): the family is not redeeming everything at once, and for a PMS or an AIF we do not hold the
  purchase record. The page says the values are before tax.
- **Joint holdings are counted once** on their own line and not split, because the papers do not say whose money it was.
- **Nominee, holder and will are shown together,** since the nominee receives and the heir owns. Nobody under 18 and no HUF is asked for a nominee. Court papers are
  mentioned only with the limits: Rs 15 lakh at a bank, Rs 5 lakh at a co-operative bank (RBI's 2025 directions), Rs 10 lakh a fund house (SEBI, 23 July 2026).
- **Cover is beside the total, never in it.**
- **What rests only on press reports is not printed:** exact PPF, EPF and NPS withdrawal rules, and a PMS's payout time.
- **Passphrase:** five words from the EFF's list of 7,776, kept to 32 characters: about 60 bits. Four words would give less than 52. The PDF format does far less work
  to turn a passphrase into a key than the HTML (600,000 rounds), so the words carry the strength for both.
