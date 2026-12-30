# Aeterna MF Engine: agents & protocols

An internal Aeterna tool that ranks every open-ended equity fund and equity index fund in India within its SEBI category. It refreshes monthly and shows Regular and Direct plans side by side.

## Working rules (owner, 25 Dec 2026). They apply to every task and every agent

1. **Look before building.** Search our repo, then GitHub, for someone who has solved it. If a licence allows, use it and credit it.
2. **Go to the source.** Find the system a website itself uses. Never guess links or scrape a third party's index of them.
3. **Fix the method, not the case.** When a second case of the same kind fails, stop patching and ask whether the method is wrong.
4. **"OK" means complete.** Say what was expected and what arrived. Something arriving is not success.
5. **Every failure is named** in the run summary the same day, with what the site shows instead. Never silent, never a made-up value.
6. **One way to do each thing.** A new way removes the old one in the same change. No dead code, no second copy of data.
7. **Rules live once,** here or in one skill, and describe what runs today. Old rules go to `docs/history/`.

8. **Finding nothing is a failure of ours until a person has looked.** Never tell the owner a source "has nothing yet" on our reader's word.

Any code that collects, parses or publishes data: load the `data-pipeline` skill first.

## How the engine runs

- `python run_monthly.py` (`--offline` reuses cached data). Results in `outputs/<YYYY-MM>/`. It stops, and yesterday's site stays, if over 25
  live plans would lose their figures. The test of the rules: `audit/validate_live.py`. Monthly code check: the `clean-up` skill.
- Data: `engine/ingest.py` (AMFI NAVs, index TRI), `engine/extras.py` (expenses, AUM, market-cap list), `engine/holdings.py` (monthly
  portfolios). Sums: `engine/metrics.py`. Rules: `engine/config.py`. Letters: `engine/protocols.py`. Output: `engine/rank.py`.
- Hand-kept inputs in `data/manual/`: `flags.csv` (code, flag, note: manager exit, merger, mandate change, SEBI action), `amfi_mcap.xlsx`.

## Equity ratings: v8 (live). The rules are the code: `engine/config.py`, `v8_protocol`

- Ranked within SEBI category and plan type, against the category's total-return index. Three years of history needed, NAV not over
  10 days old. Value and Contra are one group; small themes are pooled in "Other Themes"; index funds have pages of facts, with no letter shown.
- Core model: return over 1, 3, 6 and 12 months 55, share of market rises kept over 3 years 30, size lean 15. Large & Mid, Mid, Small,
  Multi Cap and Focused have their own models. After a market fall (index below its 200-day average) the after-a-fall inputs count too.
- Letters: A+ at 75 or more, A at 65 or more, C the bottom 30% below that, B the rest. No limit on how many get A+.
- Outside SEBI's limits in two monthly portfolios running: one letter lower, with the reason on the page. A manual flag brings "Watch".
- Early letters (`engine/early.py`, from January 2027): equity, debt and arbitrage funds from six months to three years old get an early
  letter, A at most, set beside the rated funds. It sits in `early_tier`; `tier` stays "Unrated", so no rated fund moves and reviews never
  count it. Hybrids and funds under six months get words. Test and limits: `docs/thesis_early_ratings.md`.
- No rule, weight or letter changes without a written thesis and the owner's yes. Earlier methods: `docs/history/`.

## Hybrid and debt ratings (live since November 2026)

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
- **Before anything that the refresh runs goes to `main`** (`run_monthly.py`, `engine/`): `python -m pytest tests/test_daily_run.py` runs the whole
  daily refresh on a small set of funds, no internet. A part passing its own test is not enough. After publishing, look at the next real run: done means finished, not started.
- **Before telling the owner a change is done:** check it as a visitor would, in a real browser, at phone width (390px) and desktop width. That covers hidden elements, overlapping labels, sideways scrolling, placeholder text ('nan', 'undefined', 'None') and script errors.
- **Rating changes:** for every fund that is #1 in its group or scores 75+ but is not A+, the reason must be a real flag, shown on its page. A portfolio flag must survive data gaps: holdings missing from AMFI's market-cap list count towards the rule.
- **Every run:** the daily and monthly workflows run the audit after building the site (`outputs/latest/audit.md`). The monthly run also writes `outputs/latest/revision_report.md`: what changed in the ratings and why, fund by fund. The monthly scheduled check emails it to the owner.
- **When ratings change:** once a month, on the 20th (owner, 26 Dec 2026). Portfolios, due by the 10th, are collected from the 11th to the 19th. Daily runs update NAVs and returns only.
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
  pages by `site/sections/pms.py`.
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

## Looking at the site: layout check and design review

- Columns (owner, 26 Dec 2026): a section is one column from edge to edge, or two: `--col`, `--loc` (thirds) or `--half`, all in `site/pages.css`.
  Nothing starts anywhere else, a table fills its column, a note sits under its heading, two columns end close together. The check flags
  `off-line`, `short-table`, `gap` and `half-empty`.
- `python tools/layout_check.py` after every build. It serves its own copy, reads its pages from the build, and checks them at 1280, 768 and
  390px: tables wider than their box, anything off the edge or off its column, clipped or colliding text, text under 14px, faint colours,
  half-empty rows, small tap targets, last lines of one word, failed images and script errors. `--only /tax/` picks pages; `--shots <folder>`
  saves screen-sized pictures at 1440, 768 and 390. In tables, `ph` marks a column hidden on phones and `po` words shown only there.
- Then the `design-review` skill, by someone other than the builder. A fault is redone in a form that works, not just removed. Nothing goes
  to the owner before it.

Two columns side by side start on the same line (`not-level`, owner, 26 Dec 2026): fix the shared style, never one page.

## The website (rebuilt December 2026)

One pattern for every page: a plain opening, then sections with the heading on the left and the answer on the right. Lines, not
boxes. Light only: there is no night mode. Archivo for names, headings and figures; Newsreader for the opening sentence.

- **Pages:** every hand-made page is a line in `site/nav.py`; read it for the list. The parts: `/`; `/when/` (seven moments in a family's
  life); `/invest/` (mutual funds, PMS, AIFs, bonds, deposits, the portfolio review and its sample, the family page sample); `/mutual-funds/`
  with a page per category and fund (active funds, Regular plans); `/pms/` with a page per strategy; `/income-tax/`; `/calculators/`;
  `/learn/`; `/method/`; `/about/`, `/start/`, `/how-we-are-paid/`, `/contact/` and the policies. Google sees the category, fund and strategy
  pages listed in `site/index_release.json` (those with a letter that the earlier site already showed it); the rest are noindex. Removed on purpose (an old address redirects only when its subject still has a page; `LET_GO` in `site/build_site.py` lists those that are simply not found):
  Direct-plan pages, comparisons, stock and fund-house pages, insights, rankings by period, the app and its data copies.
  Do not bring them back without the owner's word. Index funds have pages of facts at `/mutual-funds/index-fund/` (owner, 26 Dec 2026;
  `site/sections/_index_funds.py`): no letter, score, place or order but the alphabet, and an index's return only where we hold its history.
- **Building a page:** `docs/site_kit.md` first. A page lives in `site/sections/<name>.py`, composed from `site/kit.py` (sections, tables,
  charts); it is registered in `site/nav.py` (menu, footer, search and breadcrumbs read it; nothing links to a page that is not in the
  build); its closing band is in `site/closings.py`; facts only the owner can give are in `site/owner_facts.py`, printed only once filled.
  The gallery (`KIT=1`, `/kit/`) is never published.
- **Portfolio tracker** (`/portfolio-tracker/`, `site/sections/tracker*`): the visitor's list stays in their own browser. The page has no visitor
  counter and its own strict headers; price lists are fetched by category, never by fund. The sums are in `tracker_core.js`, checked against
  Python in `tests/test_tracker.py`. Its example family and funds are made up; never put a real fund or client in it.
  It fills itself from files dropped in together (CAMS/KFintech, NSDL and CDSL statements, broker Excel or CSV); nobody is asked to type
  what a statement shows. `tracker_files.js` reads them in the browser with PDF.js (`site/sections/pdfjs/`), checks each balance against
  the printed one, and says in plain words what it could not read. A file is never uploaded, a PAN never read out, a password never kept.
  `tests/test_tracker_files.py` compares it with casparser on made-up statements (`tests/statement_kit.py`).
  A broker file alone is enough: `FROM` names the broker by its column heads, one broker's newer file replaces its older one, and two
  brokers add up. Holdings without dates get one question (the year they began) and a rough line, marked as rough. The first figure shown
  is everything in their files, never a part of it. "Something wrong here?" makes a layout report with every name and number blanked out.
  The made-up statements carry what real ones do: the code stamped sideways on every page, dates printed twice, a first page that names NPS and
  then prints the value of everything. NPS counts only by its own rows. The sheet's total is shown beside the total the statement gave.
  Shares, ETFs and gold and government bonds take NSE's latest close (`engine/share_prices.py`, daily; `data/nse/actions.csv`, `site/data/share_prices.json`).
  A split or a bonus counts only when the price moved by the same multiple; after a demerger or a merger the statement's price stays until a newer one.
- **The frame:** `site/build_site.py` (redirects, search, sitemap, llms), `shell.py` + `shell.css` (bar, footer, closing band), `pages.css`
  (base), `names.py`, `tax_facts.py` (dated tax figures, once) and `tax_rules.py` (the deductions), `home/` + `home_page.py`. `old_paths.txt` lists old
  addresses that need a redirect. Calculator sums: `calc.js`, `tax_engine.js`.
- **Made like this:** one builds, another who did not build it checks facts and look, the builder corrects. Look at pages at full size,
  390 and 1280 wide, before they are shown. A drawing must be understood in three seconds: line, bars or table, the point in yellow.
- **Home page story:** one page, three jobs, then March, June and December (26 Dec 2026: most of 18 role-played readers found seven months too long). Do not add steps.
- **Headings:** no full stop, unless the heading is two sentences (`bare_heading` in `build_site.py`).
- **Words:** the firm speaks as "we" or "our team" and names no person, except one line on `/about/` saying who runs
  the firm (`owner_facts.RUN_BY`, no photograph) and the two directors in the company's details there; never "signed"; review or redeem, never sell ("sell" only for
  a property, a business or an employer's shares); purchase,
  never buy; no em dashes or middle dots. `tests/test_home_page.py` checks every built page.

## Portfolio tracker (`/portfolio-tracker/`, on staging until the owner says it goes live)

- Everything happens in the visitor's browser: nothing is uploaded, no login. `site/sections/`: `tracker_files.js` reads one file,
  `tracker_join.js` works the list out of all files, `tracker_core.js` does the sums, `tracker.js` draws the page.
- The list is worked out afresh from every file on each change, never blended. A holding in two files counts once; one missing from a newer
  full statement is not counted, and the page says so. A total "agrees" only with the total printed on the statement.
- Share prices: `engine/share_prices.py`, NSE's end-of-day files, shown with a star. Splits, bonuses and new ISINs are in `data/nse/actions.csv`;
  what NSE's list leaves out goes in `data/manual/share_actions.csv` with its source. A fall nobody explains keeps the statement's price.
- Before any change: `tests/test_tracker_files.py` (600 made-up families through `tests/join_cases.mjs`), `tests/test_share_prices.py`.
