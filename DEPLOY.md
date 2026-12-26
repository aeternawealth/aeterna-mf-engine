# How aeternawealth.com is published

Cloudflare Pages, project `aeterna-wealth`, by direct upload. `.github/workflows/deploy.yml` builds the site from the committed data
(`site/build_site.py`, standard library only) and uploads it on every push to `main` or `staging` and after each data run. It needs the
repository secret `CLOUDFLARE_API_TOKEN` (Account, Cloudflare Pages, Edit).

- `main` is the live site. `staging` is https://staging.aeterna-wealth.pages.dev, which search engines do not index.
- Work goes to `staging` first. The checks and the way it reaches `main` are in `AGENTS.md`, "Audit protocol".
- Data runs commit to `main` and publish by themselves. When each may start: `tools/gate.py`.
- The site before January 2027: branch `old-website`, https://old-website.aeterna-wealth.pages.dev.
- `site/site_config.json` holds the Google Analytics number. `site/LAUNCHED` lets search engines in; without it every page says noindex.
