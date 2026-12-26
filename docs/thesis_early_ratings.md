# A mark for every fund, and the one-day fault (26 December 2026)

Status: the early marks are **approved** (owner, 26 Dec 2026) and built in `engine/early.py`, for the January 2027 ratings on. The one-day fault below is
**still a proposal**: it moves letters of rated funds, so it waits for the owner's yes.

## Why funds are left out today
Of 1,415 regular-plan funds in the latest file, 306 are unrated because the record is shorter than our rule asks (three years; one year for
index, overnight, liquid and money market funds): 173 equity, 52 hybrid, 30 debt, 51 index. Another 12 have crossed the line since
the last rating and get a letter at the next one.

## The question
Did a letter given to a young fund, from only what was known that day, say anything about its next twelve months?
Month-ends December 2011 to November 2025, with ranges that allow for overlapping years.

| Age of the equity fund | Link with next year's place in its group | A or A+ ahead of the index a year later | C ahead | All funds |
|---|---|---|---|---|
| Under 6 months | 0.10 (−0.03 to 0.22), not proven | 56% | 50% | 54% |
| 6 to 11 months | 0.13 (0.01 to 0.25) | 60% | 52% | 54% |
| 1 to 2 years | 0.15 (0.07 to 0.23) | 53% | 46% | 50% |
| 2 to 3 years | 0.11 (0.00 to 0.20) | 53% | 43% | 48% |
| 3 years and more (rated today) | 0.14 (0.03 to 0.22) | 56% | 43% | 49% |

So an equity letter from six months on carried about as much as today's letters do. Before six months it was not proven.
Between 6 and 35 months, A and A+ funds finished about 10 places in 100 above C funds (range 4 to 16).

Other kinds, 6 to 35 months: overnight to short-term debt 0.66 (strong); longer debt 0.22; arbitrage 0.52, from only 24 funds; hybrid 0.07, not proven.
Index funds: too few with enough rated peers to set a rule.

## The proposed rule
| Fund | What the page shows |
|---|---|
| Under 6 months | "New. First rating in <month>." No letter. |
| 6 to 36 months, equity | An **early** letter, from the inputs that exist at that age, weights scaled up to 100. |
| 6 to 36 months, debt and arbitrage | An **early** letter, from the lead over the middle fund over 1, 3, 6 and 12 months. |
| Under 36 months, hybrid | "Early. No view yet", with its return so far and the month of its first rating. |
| Index funds under one year | "New", with how closely it has followed its index. |

An early letter always says "early" and the fund's age, and stops at A: young A+ funds did no better than young A funds.
It is scored against the funds already rated, so **no rated fund's letter moves**. (Ranked inside the group instead, 35 of 854 would.)

Effect on the December ratings: 177 more funds with a letter (equity 151: A 56, B 68, C 27; debt 15: A 1, B 9, C 5; arbitrage 11: A 3, B 4, C 4).
Built, it is 186: nine liquid, overnight and money market funds between one and two years old (A 2, B 1, C 6) passed the one-year gate but
had no letter, because their score needs nearly three years. No fund of those kinds under three years ever had one.
The other 126 get a mark in words: 47 under six months, 29 hybrid, 50 index. No fund is left blank.

## What speaks against it
- On beating the index, the gap between A and C is 8 points in 100 (range 0 to 18): it is mostly about place in the group.
- Early letters move more: 40% to 52% change in a month, against 33% for rated funds. A third match the letter the fund has at three years.
- Young funds get more high letters: about 30% are A or A+, against 22%.
- Funds that failed young and were closed are mostly missing from the data, which flatters the result.
- The equity weights were chosen on these same years, which flatters it too.

Also tried: pulling young scores to the middle (no better), the fund house's other funds as a stand-in (no use),
the portfolio held (cannot be tested: we have three months of portfolios).

## The one-day fault, separate from the above
On 16 December, 86 of about 2,800 plans had a price of the 15th, because the fund house publishes a day late. The index was read on the 16th,
a day it fell 0.8%. Those funds were compared with an index one day newer than their own price, and looked better than they were.

The repair: end the index on the fund's own last price date (`engine/metrics.py`, `fund_metrics`). It is right in principle, and it would have
moved 22 of the December letters (11 of the regular plans shown on the site), most of them not the late funds but neighbours that a corrected score pushed across a line.
The largest: HDFC Technology, B to A+.

Proposed: put it in at the January rating (16 to 19 January), with the list of every letter that moves in the ratings report.
December letters stay as published.
