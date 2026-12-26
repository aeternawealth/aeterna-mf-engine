# Size tilt in the equity ratings (December 2026)

Status: test done, not applied. The live v8 model is unchanged until the owner decides.

## The question

The v8 equity model gives about 15% of the score to a fund's size tilt. The tilt is measured from 3 years of weekly
returns: the slope of the fund's return over its benchmark on Smallcap 250 (and Midcap 150) over the benchmark.

- Most categories reward more small and mid cap tilt.
- Small Cap rewards staying in small caps.
- Mid Cap and Multi Cap reward distance from the Nifty 50.
- Focused gives the tilt no weight.
- After a fall (when the category index is below its 200-day average), the rebound half of the score gives the tilt
  25%.

The owner asked whether this should stay, given the street's view (most fund houses, Dec 2025 to Jul 2026) that large
caps may lead for a few years.

## First check: what the tilt predicts

On the live-engine backtest panel (2015 to 2025, Regular plans, monthly), I measured the rank correlation between a
fund's tilt and its next-12-month return over its benchmark, within its peer group.

| Next 12 months | Months | Correlation |
|---|---|---|
| Small caps beat large caps | 78 | +0.28 |
| Large caps beat small caps | 52 | −0.14 |

The tilt is a bet on which segment leads, not a measure of skill. It looked useful on average only because 2015 to
2025 was mostly a small-cap decade.

## The test (`audit/size_tilt_test.py`, results in `audit/size_tilt_results.csv`)

The test uses the same panel and rules as the v8 comparison (`docs/history/rating_research.md`):

- Data: the production engine's measures at every month-end since 2015, Regular and Direct plans, closed funds
  included.
- Tiers as live: A+ at a score of 75, A at 65.
- Outcome: return relative to the benchmark TRI over the next 12 and 36 months.

Four versions were tested:

- **Current:** v8 as live.
- **A:** size tilt removed, its weight spread over the other inputs.
- **B:** size tilt replaced, at the same weight, by return after size: the intercept of a 36-month regression of
  monthly return over the benchmark on (Smallcap 250 minus benchmark) and (Midcap 150 minus benchmark), as a yearly
  figure.
- **C:** size-neutral. The current score is regressed within each peer group on small and mid tilt, and the residual
  is kept. Scores are then mapped back onto the current spread, so C has as many A+ and A places as the current model.

Share of A+ funds ahead of their benchmark:

| | Current | A | B | C |
|---|---|---|---|---|
| All months, after 1 year | 59.7% | 59.5% | 58.7% | 58.4% |
| All months, after 3 years | 56.7% | 56.3% | 55.1% | 54.4% |
| After COVID, after 1 year | 66.6% | 67.1% | 65.9% | 66.1% |
| After COVID, after 3 years | 71.5% | 71.8% | 69.4% | 67.1% |
| Large caps led the next 12 months, after 1 year | 41.9% | 43.3% | 42.8% | 49.1% |
| Small caps led the next 12 months, after 1 year | 71.8% | 70.8% | 70.0% | 64.7% |

Funds whose tier would differ from current on the latest panel month (Oct 2026), out of 803:

| A | B | C |
|---|---|---|
| 53 | 101 | 194 |

Regular plans under A are listed in `audit/size_tilt_movers_A.csv`.

## Findings

1. **Dropping the tilt (A) costs nothing measurable.** It is within half a point of current overall, slightly better
   after COVID and slightly better in large-cap years at 1 year. It moves the fewest funds.
2. **Return after size (B) is worse than current everywhere.** A 36-month regression on monthly data is too noisy to
   earn its weight.
3. **The size bet does not live only in the tilt input.** Momentum, upside capture and beta also favour funds that move
   with small caps. In large-cap years every version's A+ funds trail their benchmark more often than not (42% to 49%
   ahead).
4. **Fully size-neutral scoring (C) is the steadiest across the two kinds of market.** It reaches 49% in large-cap
   years, against 42% for current. But it gives up 7 points in small-cap years and 4 to 5 points at 3 years after
   COVID, and it moves 194 funds.

## Recommendation

**Option A.** Remove size tilt from every category model and from the after-a-fall model, and let the remaining
inputs' weights renormalise.

- It removes an explicit market call from the rating at no measurable cost.
- It is the simplest change to explain, and it moves the fewest funds.
- It does not turn the model into a large-cap bet.

Ratings stay track-record assessments, not forecasts. Pages should keep saying so, especially if large caps lead.

**Not recommended:**

- **B:** worse everywhere.
- **C:** a bigger change. It could be revisited if large caps lead for several years and the 1-year results in
  large-cap years matter more than the full record.

## If approved

- Set the size weights to zero in `engine/config.py` (`_size`, used by every v7/v8 category model and `v7_rebound`).
- Update the Method page and `llms.txt` / `llms-full.txt` text on the size tilt.
- Rerun the monthly rating (11 Dec) so the change lands with the normal monthly revision report, which lists every
  fund whose rating moved and why.
