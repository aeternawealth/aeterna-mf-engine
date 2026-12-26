# Aeterna MF Engine

Rates Indian mutual funds and PMS strategies on their track record, and builds aeternawealth.com.

- `AGENTS.md`: the rules, the rating method and how everything runs. Read it first.
- `engine/`: prices, portfolios, sums and letters. `run_monthly.py` is the monthly run (`--daily`: new prices only).
- `site/`: the website. `build_data.py`, `build_series.py`, then `build_site.py` make `site/dist/`.
- `rebalance/` and `family/`: the client review and the family page. `tools/`: checks and schedules.
- `.github/workflows/`: daily prices, portfolios from the 11th, ratings on the 20th, PMS, tests, publishing.
- `audit/`: the evidence behind today's rules. `docs/`: theses; `docs/history/`: what is no longer in use.
- `DEPLOY.md`: how the site is published. `PC_SETUP.md`: when a fund house refuses our servers.
