# The family page

One private page per family: the total, what needs attention, the year ahead, each person, every holding and where it lives,
and what we could not see. Our team prepares it. The family receives a file.

1. Make `clients/<family>/` (git ignores it) and put the family's CAS PDFs in it. Ask for the detailed CAS from the first purchase.
2. `python run_family.py --example > clients/<family>/family.yaml` and fill it in: people, whose statement is whose, monthly expenses, goals.
3. `python run_family.py --example-sheet > clients/<family>/other.csv` and add everything that is not a mutual fund: deposits, PPF, EPF,
   PMS, AIFs, bonds, gold, policies. Leave a value blank when you do not know it. Never type 0 for "do not know".
4. `python run_family.py clients/<family>` and read the page against the papers. Problems are listed in plain English, all at once.
5. `python run_family.py clients/<family> --lock` makes the file to send. Give the passphrase by phone, never in the same message.

First time on a computer: `pip install -r requirements.txt -r rebalance/requirements.txt`.

## Good to know

- **Kinds in other.csv:** savings, fund, share, pms, gold, fd, bond, aif, insurance, ppf, epf, nps, other. Amounts can be `6,00,000`,
  `6 lakh` or `about 6 lakh`; dates `14 Aug 2027`. Two owners: `Meera and Arvind`. `next_date` and `next_amount` are for an AIF
  instalment, a premium or anything else that has to be paid.
- **The same holding in two files** is counted once when the account number matches (`ref` in other.csv). Look-alikes without a number are
  both counted, and the page says so.
- **Fund marks** (Add, Keep, Review) are the rebalance tool's rules, not new ones. PMS, AIFs, bonds and deposits are tracked, not marked.
- **Returns** are shown only when the statement has every rupee in and out from the first purchase. Under a year it is the plain gain.
- **Gain room** uses `gains_used` if the family told us, otherwise the redemptions in the statements we hold. It is blank for a child.
- **The locked file** opens in an ordinary browser. An app's file preview (WhatsApp or Files on an iPhone) may not run it: save the
  file, then open it in the browser. Try it on the family's phone the first time. A lost passphrase cannot be recovered; make the page again.
- **Delete the unlocked page** (`page_<date>.html`) once the locked one has gone out.
- `python run_family.py --sample` rebuilds the made-up family (`family/sample/`) and the copy the website uses
  (`family.render.sample_fragment()`). Run it after any change to `family/`; a test fails if you forget.
- Numbers you can change: `family/config.py`.
