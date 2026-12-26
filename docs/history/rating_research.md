# Rating research that was used and put away (26 December 2026)

The scripts and result files behind rating versions 1 to 8 were taken out of the working tree: nothing runs them, and three of the
files alone were 64 MB. Everything is in git at commit `8daca33f` (`git show 8daca33f:audit/compare_live.py`, or check that commit out).

| What it settled | Files at that commit |
|---|---|
| v8 against v3, v5 and v7, category by category, on the live engine | `audit/compare_live.py`, `select_live.py`, `wf_select.py`, `live/compare_*.csv`, `live/rated_v3/v5/v7.csv.gz` |
| Which inputs predict, 2012 to 2026; market cycles; after a fall | `audit/research_*.py` and `.csv`, `bt_metrics_long.csv.gz` |
| The fitted models of v5 and v7 (not used by v8) | `audit/equity_models*.json`, `fit_v7.py` |
| First back-tests, flows, fund-level breakdowns | `audit/bt_*.py`, `fund_decomp.py`, `rankings_v1/v2/v3/final.csv` |
| The first walk-forward test (`run_monthly.py --backtest`), replaced by `audit/validate_live.py` | `engine/backtest.py` |
| What cost does to hybrid and debt letters | `tools/cost_test.py` |

Still in the tree, because something uses it: `audit/validate_live.py` (rates every month-end with today's rules), its results in
`audit/live/`, the tests behind the theses in `docs/`, `audit/rating_lab/`, and `audit/pms/`. The v8 paper: `ratings_v8_paper.html`.
