---
name: clean-up
description: Monthly check of our own code for what is unused, what fails without saying so, and what no longer matches how the engine runs. Use a few days after the ratings of the 20th, or when asked to audit, tidy or slim the code. Never changes a letter or a page.
---

# Clean-up

Two questions of every file: **does anything use it**, and **if it fails, who finds out?** Work on `staging`. The owner sees a
before and after list; it goes live with their yes.

## 1. Look

- **Silent failures first: they do the damage.** Read every `except` that passes, continues, or returns an empty or default value,
  and every retry loop that can end with nothing. Ask what a visitor or a client would see. A made-up default (today's date, a zero) is
  the worst kind.
- **Unused code:** `python -m pyflakes $(git ls-files '*.py' ':!.claude' ':!site/dist')`, then functions, constants and data files whose name
  appears nowhere else (`git grep`). Read the callers: a name built at run time is still a use.
- **Old switches:** settings, versions and branches the live path never takes.
- **Heavy files:** `git ls-files | xargs du -k | sort -n | tail -30`. What reads each one?
- **Workflows and skills:** does each workflow still run something that exists? Is each skill for work we do?
- **Documents:** does each statement describe what runs today? If not, correct it, or move it to `docs/history/`.

## 2. Decide, one item at a time

Fix, keep or remove, with a reason written down. Fix before you remove. Keep evidence behind a live rule. Leave copied code's licence
notices alone. When research files go, add the commit that still has them to `docs/history/rating_research.md`.

A failure is fixed when the run names what is missing and what the site shows instead. A failure that would wipe good figures stops the run.

## 3. Prove nothing moved

1. **Ratings:** run `rank_universe` from the old and the new code on the same saved data, for today and for a day after a market fall.
   Fill plan names first (`ingest.fill_plan_option`), as `run_monthly.py` does. Every column must be equal, fund by fund.
2. **Pages:** build the site before and after: `diff -rq` must list nothing, or only what you meant to change.
3. Build, `python -m pytest -q`, `tools/audit.py`, `tools/link_audit.py`, `tools/seo_guard.py`, `tools/layout_check.py`.

If a letter moves, stop: that is a rating change and needs a thesis.

## 4. Report

Counts from `git diff --shortstat`, not from memory. List what was removed and why, what now speaks up when it fails, and what was left
and why.
