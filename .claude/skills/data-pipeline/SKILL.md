---
name: data-pipeline
description: Hard rules for any code that collects, parses, checks or publishes data (fund portfolios, NAVs, PMS reports, tax tables, prices). Load before writing or fixing a downloader, a parser, a scheduled workflow or a data check.
---

# Data pipeline rules

Learned from captn3m0/india-mutual-funds-info (MIT), which collected 51 fund houses by the 11th with one small file each, while ours
got 38 on the 16th with 1,500 lines of guesses. Five steps, always in this order, each runnable alone.

`list` what the source has, `fetch` what we lack, `parse` to one table, `check` against what was expected, `publish` only what passed.

## Rules

1. **One source, one small file, one function.** `list_disclosures(session)` returns (period, url, filename). Nothing else is special to
   a source. Over about 100 lines means the approach is wrong.
2. **Ask the site's own system.** Open the page's network calls and script; use the endpoint it uses. No link guessing from month
   words, no third-party index. A headless browser is the last resort and needs a comment saying why.
3. **Shared parts are shared.** One date reader, one sheet reader, one session. A site that refuses a plain client gets the
   browser-like one. A site that refuses our servers is not worked around: use a published copy, or show last month's with its date.
4. **Keep a manifest.** One row per file: period, filename, url, sha256, size, date fetched. Known files are never fetched twice; gaps
   are visible at a glance.
5. **Check every file on arrival.** Under 512 bytes or starting as a web page: failed. Every holding dated in the wrong month: dropped,
   and said so.
6. **Check every fund.** Weights add to 98 to 102% (hedged and debt funds have their own band), a date is present, names do not collide.
7. **Check every source.** Expected funds against received. "In" means every rated fund is in. Fewer than half the files giving data is a
   warning, not a pass.
8. **Run daily while data is due,** in parallel, each source on its own: one failure never stops the rest. The deadline run is not
   the first run.
9. **Name what failed** in the run summary: source, period, reason. The site shows the last good data and its date.
10. **Raw files are kept outside git** (release files or cache), so a parser fix can re-read them without fetching. Git holds code, manifests and
    small results.
11. **A fix is one place.** If a second source fails the same way, the shared part changes, not the source file.

12. **Finding nothing is a failure, not an answer.** Never write or say "not published yet" because our reader returned nothing. Say "our
   reader found nothing", then open the page and look. (Dec 2026: Carnelian and Lakshya had published; our readers missed both.)
13. **Know a file by what the site calls it and by its first bytes,** never by the words in its address or by its stated type. (Carnelian's
   address did not say "Monthly"; Lakshya sent an older kind of Excel file.)
14. **Count every open scheme on AMFI's list,** rated or not, index and debt too. A count of the rated ones hid 300 schemes.
15. **When a sheet is refused, open it before blaming it.** Hedges, a subtotal, a line printed twice, or a note about an old merger with its
   own date are ours to read (`whole` in `engine/portfolios.py`, `find_meta` in `parse.py`).

## The month, for fund portfolios

11th to 21st, three times a day (fund houses publish by the 10th): `portfolios.yml` asks every fund house with any scheme missing. From the 12th the run is red and names each
missing scheme, and somebody opens that fund house's page the same day. 20th, just after midnight: the ratings run, live that morning. Then the report to the owner gives
received of open schemes for each fund house.

## Before saying it works

- Run `list`, `fetch`, `parse --check` for one source, then for all. Paste expected, received, missing.
- A test for each check: a web page saved as .xls, a wrong month, half the funds missing, a fund at 60%. Each must fail loudly.
- Delete what this replaces, in the same change.
