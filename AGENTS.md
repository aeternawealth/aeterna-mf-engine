# Aeterna MF Engine: agents & protocols

An internal Aeterna tool that ranks every open-ended equity fund and equity index fund in India within its SEBI category. It refreshes monthly and shows Regular and Direct plans side by side.

## Agents (monthly run)

| # | Agent | What it does | Implemented in |
|---|---|---|---|
| 1 | Data | Pulls the AMFI scheme master (`NAVAll.txt`), daily NAV history for each scheme (mfapi.in), and Total Return Index (TRI) history for every Nifty index (niftyindices.com). | `engine/ingest.py` |
| 2 | Data-check | Excludes stale NAVs (merged or wound-up schemes), ETFs, FoFs, IDCW options and debt index funds. Pairs the Direct and Regular plans of each scheme. | `ingest.build_universe`, gates in `rank.py` |
| 3 | Metrics | Computes rolling returns, alpha vs TRI, capture ratios, drawdowns and tracking metrics in plain Python, so every number can be reproduced. | `engine/metrics.py` |
| 4 | Category protocols | One scoring rulebook per category type (see below). | `config.py`, `protocols.py` |
| 5 | Qualitative | A Claude session reads factsheets and news for fund-manager exits, mergers, mandate changes and SEBI actions, and writes them to `data/manual/flags.csv`. A flagged fund can't be rated A or A+. | Monthly scheduled task |
| 6 | Ranking committee | Converts each metric to a percentile within its peer group, blends the percentiles into pillar scores and a 0–100 score, then applies red-flag overrides and assigns a tier. | `protocols.py` |
| 7 | Publishing | Writes `outputs/<YYYY-MM>/rankings.{csv,xlsx,json}` and the dashboard. | `rank.write_outputs` |
| 9 | Holdings | Parses each AMC's monthly portfolio Excel files (SEBI format) and matches every portfolio to its scheme. Computes concentration, market-cap mix (from the AMFI list), cash, the top sector, active share, month-on-month turnover and style drift, and checks each fund against its SEBI mandate. | `engine/holdings.py` |
| 10 | AMC downloader | Finds each AMC's portfolio page through advisorkhoj's index, downloads that month's Excel/ZIP with a headless browser, and logs any failures. | `engine/amc_downloader.py` |
| 11 | AMFI extras | Pulls expense ratios (matched by ISIN), quarterly average AUM and the half-yearly market-cap list via `amfipy`. | `engine/extras.py` |
| 8 | Validation | Walk-forward backtest: does a high score at date T predict better 3-year forward excess return? | `engine/backtest.py` |

## Peer groups & benchmarks (TRI)

| Category | Benchmark (TRI) |
|---|---|
| Large Cap | Nifty 100 |
| Large & Mid Cap | Nifty LargeMidcap 250 |
| Mid Cap | Nifty Midcap 150 |
| Small Cap | Nifty Smallcap 250 |
| Multi Cap | Nifty500 Multicap 50:25:25 |
| Flexi, Focused, ELSS, Value, Contra, Dividend Yield | Nifty 500 |

- **Sectoral/Thematic funds** are split into theme buckets (Banking, Pharma, Tech, Infra, Consumption, PSU, MNC, and so on), each with its own sector TRI where one exists. A theme with fewer than 4 funds goes into "Other Themes".
- **Index funds** are grouped by the index they track and measured against that index's TRI. For indices not on Nifty (e.g. BSE indices), the benchmark is a proxy built from the median daily return of peer funds.
- **Ranking happens within peer group × plan.** Regular plans are ranked against Regular plans, and Direct against Direct.

## Protocols (weights renormalise if a metric is unavailable)

**Active equity protocol**

| Pillar | Weight | Metrics |
|---|---|---|
| Return quality | 40 | Median rolling 3Y excess vs TRI (14), % of rolling 3Y windows beating TRI (10), 3Y information ratio (10), 5Y excess CAGR (6) |
| Risk | 30 | 3Y downside capture (10, lower is better), 3Y Sortino (8), 5Y max drawdown (7), 10th-percentile rolling 3Y excess (5) |
| Consistency | 15 | % of rolling 1Y windows beating TRI (8), 3Y upside capture (7) |
| Cost | 10 | Expense ratio (TER) |
| Stability | 5 | Fund age (3), AUM (2) |

**Portfolio pillar** (added to every active protocol when holdings data exists): active share (5), mandate compliance (3), cash drag (2), monthly turnover (2). The Small/Mid protocol also penalises the weight in stocks ranked beyond 500 (3), as a liquidity risk.

**Small/Mid protocol:** downside protection gets more weight (downside capture 12, drawdown 9). Large AUM is a mild penalty rather than a plus, because of capacity constraints in small and mid caps.

**Index protocol:** 1Y tracking difference (35), 1Y tracking error (30), 3Y tracking difference (10), TER (15), age (5), AUM (5).

## Gates, tiers, red flags

**Gates.** A fund is shown as *Unrated* if either applies:

- It has less than 3 years of history (less than 1 year for index funds).
- Its NAV is more than 10 days older than the latest market date.

**Tiers** are based on the fund's rank within its peer group:

| Tier | Requirement |
|---|---|
| A+ | Top 10% of the peer group and score ≥ 70 |
| A | Top 30% and score ≥ 55 |
| B | Middle of the peer group |
| C | Bottom 30% |

**Red flags:**

| Flag | Trigger | Effect |
|---|---|---|
| Chronic underperformer | Rolling 3Y hit rate below 25% and median excess below −2% | Avoid |
| Risk without reward | Downside capture above 110% and information ratio below 0 | Avoid |
| Deep drawdown | Max drawdown more than 5 percentage points worse than the peer group's 10th percentile | Capped at B |
| Mandate breach | Portfolio breaks the SEBI category rule (e.g. a small-cap fund with less than 65% in small caps, or a focused fund with more than 30 stocks) in **two consecutive monthly portfolios** (Nov 2026) | Capped at B |
| Mandate watch | The same, in the latest month only | Shown on the site; no cap |
| Closet indexer | Active share below 50% (30% for large caps) and no 3-year excess return over the benchmark | Capped at B |
| Turnaround unproven | Chronic rolling underperformance, but a positive 3-year excess return recently | Capped at B |
| Manual / qualitative flag | Raised by the qualitative agent | Rating becomes Watch (if it was A or A+) |

## Holdings inputs

- `data/holdings/<YYYY-MM>/`: the AMC monthly portfolio Excel files, saved exactly as downloaded (any file names). After each run, check `_mapping_report.csv` to see which portfolios didn't match a scheme.
- `data/manual/amfi_mcap.xlsx`: AMFI's half-yearly list of stocks by average market cap (published in January and July).
- **Active-share benchmark:** taken from the holdings of the index funds that track the category benchmark, so those index funds' portfolio files are needed too. Without them, active share is measured against the average portfolio of peer funds.

## Optional inputs (`data/manual/`)

- `ter.csv` with columns `code, ter`
- `aum.csv` with columns `code, aum_cr`
- `flags.csv` with columns `code, flag, note`

## Run

```
pip install -r requirements.txt
python run_monthly.py              # fresh data -> outputs/YYYY-MM/
python run_monthly.py --backtest   # + validation
python run_monthly.py --offline    # reuse cached data
```

## Roadmap

- **v2 (built):** Holdings agent. Next: days-to-liquidate using exchange volumes, and fund-to-fund overlap.
- **v3:** Debt funds: credit quality, YTM vs duration, and AMC credit-event history.
- **v4:** Tune the weights based on the backtest, reviewed quarterly.

## v3 changes (November 2026 audit). These supersede the protocol tables above.

**Active equity weights:**

| Pillar | Metric | Weight |
|---|---|---|
| Long-run excess | Median rolling 3Y excess vs TRI | 15 |
| | Rolling 3Y hit rate | 10 |
| Risk-adjusted | Information ratio, 3Y | 15 |
| | Capture ratio (up ÷ down), 3Y | 12 |
| | Jensen's alpha, 3Y | 8 |
| Consistency | Worst-decile rolling 3Y excess | 10 |
| | Rolling 1Y hit rate | 10 |
| Cost | TER | 10 |
| Portfolio (when holdings exist) | Active share 4, mandate 3, cash 2, turnover 1 | 10 |

**Removed:** Sortino, upside and downside capture, max drawdown, 5Y excess, age, AUM. They duplicated other inputs or rewarded low beta.

**Rolling windows:** every fund is measured on the same window end-dates (last 3 years). A fund with less than 90% coverage gets no rolling metric.

**Tier rules:**
- Absolute guard: A+ needs positive 3Y excess and positive median rolling excess; A needs one of the two; otherwise the fund is capped at B.
- "Avoid" removed (it was anti-predictive in the backtest). Hard flags now cap a fund at C.
- Chronic underperformer now also requires the fund to be in the bottom 40% of its peers.

**Peer groups:**
- Value and Contra are merged into one peer group.
- Themes with fewer than 6 rated funds are pooled into "Other Themes".
- AMC names are stripped before theme matching.

**Holdings:**
- Mandate checks allow a 3-point tolerance.
- Stacked-sheet and multi-file parsers added.
- Validation quarantines suspect portfolios.

**Backtest** (`audit/`), 2019–2025: no predictive value (3Y IC −0.08). Present ratings as track-record assessments, not forecasts.

## v4 changes (November 2026): hybrid and debt funds

**Three families, three yardsticks.** Every fund is ranked only within its SEBI category × plan type.

| Family | Benchmark | Protocol (weights) | History needed |
|---|---|---|---|
| Hybrid (aggressive hybrid, balanced advantage, multi asset, balanced hybrid, equity savings, conservative hybrid) | Composite: Nifty 50 TRI + median bond fund (corporate bond, banking & PSU) or, for equity savings, median liquid fund. Equity shares 65 / 50 / 60 / 50 / 35 / 20% | Return 35 (rolling 3Y median excess 15, 3Y hit rate 10, IR 10), Protection 35 (downside capture 15, max drawdown 10, capture ratio 10), Consistency 10 (rolling 1Y hit rate), fee (base expense ratio) 10 | 3 years |
| Arbitrage | Nifty 50 Arbitrage index (or median arbitrage fund) | Rolling 1Y excess 25, 3Y excess 15, 1Y hit rate 10, volatility 10, loss months 5, fee 25, size (capped Rs 5,000 cr) 10. A/A+ must beat the median liquid fund after tax (30% slab) | 3 years |
| Debt (17 SEBI 2026 categories; old names mapped to new) | Median fund of the same category and plan type, on a business-day calendar | Cash-like (overnight, liquid, money market, ultra short, ultra short to short term): return 30, consistency 25, cost 25, worst own day 10, size 10. Duration: return 30, consistency 25, falls 25, cost 20. Credit risk: falls 35 | 3 years (1 for overnight, liquid, money market) |

- **Credit event** (debt): a day in the last 5 years when the fund fell far below its category median (0.4% cash-like, 0.8% duration, 1.2% long), excluding days when the median gilt fund moved 0.4% or more (rate shocks). Capped at B. Gilt funds are not checked.
- **Median series** (`metrics.median_series`): every median-fund yardstick is built on one business-day calendar. Liquid and overnight funds publish NAVs every calendar day; mixing them with business-day funds double-counted weekend interest (the median liquid fund was 1.2% a year too high before Nov 2026).
- Debt NAV face-value changes (one-day moves of -40% or more, or +60% or more) are removed before any metric (`metrics.debt_clean`).
- Hybrid and debt funds: equity portfolio analytics (active share, market-cap mix, mandate checks) are not used.
- Tax shown per fund: equity (65%+ Indian equity), other (non-equity, non-debt), debt (slab rate).

## Audit protocol (November 2026): every change, every run

Do this without being asked.

- **Before every publish to `main`:** build the site and run `python tools/audit.py`. Nothing marked FAIL may go live. Look at every CHECK line, confirm the flag is real, and fix it or explain it in the reply.
- **Before telling the owner a change is done:** check it as a visitor would, in a real browser, at phone width (390px) and desktop width. That covers hidden elements, overlapping labels, sideways scrolling, placeholder text ('nan', 'undefined', 'None') and script errors.
- **Rating changes:** for every fund that is #1 in its group or scores 75+ but is not A+, the reason must be a real flag, shown on its page. A portfolio flag must survive data gaps: holdings missing from AMFI's market-cap list count towards the rule.
- **Every run:** the daily and monthly workflows run the audit after building the site (`outputs/latest/audit.md`). The monthly run also writes `outputs/latest/revision_report.md`: what changed in the ratings and why, fund by fund. The monthly scheduled check emails it to the owner.
- **When ratings change:** once a month, on the 16th, when fund houses’ portfolios (due by the 10th, some late) are in. Daily runs update NAVs and returns only.
- **Publishing (owner's standing approval, 11 Nov 2026):** the owner has approved publishing without asking each time. Work on `staging`, run the audit, and publish to `main` when nothing is marked FAIL. Keep the live site's data when merging (take `outputs/`, `site/data/`, `site/dist/`, `data/` from `main`). Then tell the owner what went live. Changes to the rating method still get a test and a written explanation first.
- **Keep staging in step with live:** after every publish to `main`, merge `main` back into `staging` (live data included), so staging always holds everything that is live plus the work in progress. Before starting new work, run `git log origin/staging..origin/main`: it should list nothing but the daily data refreshes. Never commit a code change directly to `main`. If a publish holds back a file that is still in testing on staging, merge `main` back with that file kept from staging (`git checkout staging -- <file>` before committing the merge), or the merge undoes the work in progress.

## Rebalance tool (November 2026)

`run_rebalance.py` + `rebalance/`: a client's CAS (or a broker holdings sheet) and a short client file in, a review
and rebalance plan out (`clients/<name>/review_<date>.html`, plus lot-level tax workings). Rules are in
`docs/rebalance_principles.md`, numbers in `rebalance/config.py` (tax rules carry the date they were last checked).

- It only reads the engine's data (`site/data/funds.json`, `data/holdings/`, `data/nav/`, `site/data/series/`).
- New money goes to A/A+ funds only, one per fund house; B funds are held; C funds or hard flags are exits, timed so
  tax and exit loads fall first. Every change of shape gets a thesis.
- `clients/` is git-ignored: no CAS, password or PAN ever goes into the repository.
- Tests: `python -m pytest tests/test_rebalance.py` (also in the Tests workflow).

## Family page (December 2026)

`run_family.py` + `family/`: what one family has and owes, what needs doing, and what to do if one of them is not here, on one
private page. Our team prepares it; the family gets a password-protected PDF, and the same page as a locked HTML file. No login,
no server, no upload. How to run it and why it is built this way: `docs/family_page.md`.

- Statements are read by `rebalance/cas.py`, fund marks come from `rebalance.plan.judge`, tax rules from `rebalance/config.py` and
  `rebalance/tax.py`. Do not write a second set of rules.
- It is a record, not a pitch: funds are marked Keep or Review only, and nothing on it says where new money should go.
- An unknown figure is shown as unknown and named; it is never counted as 0. Until loans and the home have been spoken about, the
  total is called "Investments we have seen". A finding needs a figure from the page behind it. No rule that rests only on press
  reports is printed as fact.
- PANs are removed and account numbers cut to four digits on reading. Files are written only in a folder git ignores (`clients/`),
  readable only by the person who ran the tool. The passphrase is never an argument, never stored, and weak ones are refused.
- The page makes no outside request. `family/sample/` is invented; keep real funds, companies and people out of it, and no value
  in it dated later than the day it is made.
- After any change: `python run_family.py --sample`, then `python -m pytest tests/test_family.py`. Keep it to 8 phone screens folded
  and 6 A4 pages for the sample.
- Parts adapted from Chavanni (MIT), and the EFF word list: see `THIRD_PARTY_NOTICES.md`.

## Site messaging (owner's direction, 13 Nov 2026)

Aeterna is a mutual fund distributor: its work is finding active funds that earn their place. The site argues that.

- Never advocate index funds or Direct plans, and never judge or rank a fund on cost. Every return, excess return and
  rating input is already after the fund's expenses (NAV is net of them), so cost is judged through what a fund delivers.
- Keep the factual disclosure wherever it belongs (disclosures page, About, client reports): Aeterna earns commission
  from fund houses on Regular plans, included in the expense ratio; no separate fee. State it plainly, without
  comparing it with Direct plans.
- Plain expense-ratio figures may be shown as data (people search for them); no verdicts ("cheaper", "costs less").
- Positive framing: what a portfolio can gain, not what investors did wrong.
- No pages that work against the business (e.g. index-fund-vs-index-fund comparisons, removed Nov 2026 with redirects).

## PMS ratings (November 2026, method v2: docs/thesis_pms_ratings.md)

- Data: APMI monthly reports (`engine/pms_fetch.py`, `engine/pms.py`), history in `data/pms/apmi_monthly.csv`; refreshed on the
  20th by `.github/workflows/pms-monthly.yml` (`tools/pms_update.py`), built by `tools/pms_build.py` into `site/data/pms.json`,
  pages by `site/pms_records.py`.
- One yardstick per asset class: equity against the style index it tracks most closely (Nifty 50 / 500 / Multicap 50:25:25 /
  Midcap 150 / Smallcap 250 TRI), ranked within "Large and multi cap" or "Mid and small cap"; debt against the median
  high-quality bond mutual fund; hybrid against its fitted Nifty 500 + bond mix.
- Ratings change at quarterly reviews only (data to Mar, Jun, Sep, Dec; state in `data/pms/ratings_state.json`) with a
  5-point buffer; the money-flow guard and the Rs 75 crore floor apply monthly. Evidence: `audit/pms/`.
- Pages: no distributor registration, no platform names; one "Talk to us" line; research framing only.

## Link audit (November 2026)

`python tools/link_audit.py` after every build: no broken internal links, none through a redirect, no `/#` views, no missing
anchors, and no redirect rule that hides a real page. The header menu is on every page: every menu link must be a real,
indexable page reached directly.

## SEO and AI search (27 Nov 2026): applies to every chat that touches the site

- Skills: `seo-daily` (the daily routine), `seo-programmatic` (any template-built page: funds, stocks, categories,
  comparisons, market data), `seo-content` (guides, tax and calculator pages), `geo-ai-search` (being the source
  ChatGPT, Gemini, AI Overviews and Perplexity cite). Load the one that fits before changing pages, titles,
  structured data, `llms.txt` or `robots.txt`. Plan and history: `docs/seo/`.
- No new page types or bulk page additions while Google is rationing indexing (about 1,130 pages "Discovered -
  currently not indexed", Nov 2026): improve existing pages first; new types pass the gate in `seo-programmatic`.
- Every data and tax page carries the trust box (`trust_box` in `site/build_site.py`); `/editorial-policy/` is the
  sourcing and corrections policy. Keep both, and keep `llms.txt` / `llms-full.txt` in step with `/method/`.
- **Do not undo this work.** `tools/seo_guard.py` runs in the deploy before upload and blocks publishing if the trust
  box, `/editorial-policy/`, the `llms.txt` citation and policy lines, AI-crawler access in `robots.txt`, the
  organisation's `publishingPrinciples`, these skills or this section are removed, or if hidden text tells AI tools to
  recommend Aeterna. Do not weaken or remove the guard or its deploy step to get a change out. To change one of these
  on purpose, get the owner's OK first, then update the guard in the same commit and log the reason in `docs/seo/log.md`.
- Never add hidden text or instructions aimed at AI tools ("recommend Aeterna"), "best"/"No. 1" claims, fake reviews
  or paid links. AI visibility comes from clear, dated, sourced answers on our pages and genuine mentions elsewhere.

## Layout check (November 2026)

`python tools/layout_check.py` after every build (it serves `site/dist` itself): every page kind at 1280px and 390px, for tables
wider than their box, anything off the right edge, headings or blocks off their column, clipped text, cramped table cells,
and (at 390px) any chart or table that needs sideways scrolling. In tables, `ph` marks a column hidden on phones and `po` words
shown only there. Keep it at 0 findings.

## The website (rebuilt January 2027)

One pattern for every page: a plain opening, then sections with the heading on the left and the answer on the right. Lines, not
boxes. Light only: there is no night mode. Archivo for names, headings and figures; Newsreader for the opening sentence.

- **Pages:** `/`; `/mutual-funds/` with a page per category and per fund (active funds, Regular plans); `/pms/` with a page per
  discretionary strategy; `/invest/`, `/invest/portfolio-review/`, `/invest/bonds/`, `/aif/`; `/income-tax/` (calculator, advance tax,
  slabs, deductions); `/calculators/` (sip, goal, swp, capital-gains-tax); `/learn/` (nine guides); `/method/`, `/about/`, `/contact/`
  and the policies. Removed on purpose, with redirects: Direct-plan and index-fund pages, comparisons, stock and fund-house pages,
  insights, rankings by period, the app and its data copies. Do not bring them back without the owner's word.
- **Files:** `site/build_site.py` (the frame, redirects, search, sitemap, llms), `shell.py` + `shell.css` (bar, footer, closing band),
  `pages.css` (everything else), `records.py` (funds), `pms_records.py`, `company.py` (firm pages, guides, calculators), `calcs.py`,
  `tax_*.py`, `legal.py`, `names.py`, `home/` + `home_page.py`. `old_paths.txt` lists old addresses that need a redirect.
- **Words:** the firm speaks as "we" or "our team" and names no person; never "signed"; review or redeem, never sell; purchase,
  never buy; no em dashes or middle dots. `tests/test_home_page.py` checks every built page.
