# Decision, written before the locked years were opened (2026-12-26 14:38 UTC)

**Candidate: replace v8 with "four equal votes", if and only if it passes the exam below.** Script final.py, sha256 b71cd73bef593126.
Score, ranks inside category and month, 36 months of history: 25 momentum (3 and 6 month return over index), 25 out-of-favour style, 25 value lean, 25 small-company lean. No smoothing.
Letters: A+ in at top 10%, out below top 25%. A in at top 15%, out below top 60%. C in at bottom 20%, out above bottom 40%.
Check inside the letters: a fund of a weak house (lowest 30% of the category on five-year style-free skill, released above 40%) cannot be raised to A or A+; a letter held stays.

Figures on 2015-25 (v8 in brackets): pick 1y .129 (.133), 3y .166 (.109), 5y .133 (.037). 3y pick by era .012/.171/.277 (-.014/.046/.254).
A+/A beat peers 1y .555 (.573), 3y .572 (.549), 5y .566 (.510). Kept 12m .678 (.494). Letter changes a year 1.19 (3.77). Rated A+/A 25% (23%).
Without the house check it still passes: beat peers 3y .551, kept .672.

Versions tried in this seat: 24 (4 weight sets x house check on or off x 3 exit lines for A), all in choose.py. The specialists and sides tried about 2,000 before that.
Why equal weights and not 20/30/25/25 (slightly better at 5y, steadier): the difference is noise, four equal votes need no defence, and the owner asked to keep momentum. At the chosen doors 30 and 40 of momentum fail the steadiness mark (30 passes only with A held to the top 65).
Why the exit at top 60 and not top 50: top 50 beats peers more often (.587) but keeps only .636. The margin on steadiness decides.

**Exam, once.** Score months 2011-01 to 2014-12. Pass = 3y and 5y pick above zero AND not below lab.v8_like, both on the rows both can rate and on each one's own rows.
Letters are printed for information; they are not in the pass mark for those years. Fail = v8 stays, with the steady-letters doors on its untouched score (in at top 6%, A+ held to top 30%, A to top 60%, C in at bottom 15%, out above bottom 45%).
Nothing in final.py changes after this point.

---
# Added after the exam (nothing above was changed)
FAILED. Rows both can rate, 2011-14, candidate against lab.v8_like: pick 1y .018 v .134, 3y .117 v .290, 5y .120 v .251. Above zero, but far below v8_like. Full table: exam_result.txt.
The frozen candidate is exam_candidate.py (same sha256 b71cd73bef593126). final.py now holds the fallback named above: v8's score untouched, steadier letters. The locked years were opened once and not again.
In those years the value and style votes pointed the wrong way (3y -.137 and -.046); momentum (+.178) and the small-company lean (+.252) did the work. The house check also lowered "beat peers" there (3y .514 to .499), so it is not used.
The steadier letters themselves were not tested in 2011-14: the fallback keeps v8's score, and the exam was not reopened.
