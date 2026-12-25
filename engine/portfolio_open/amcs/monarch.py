# From github.com/captn3m0/india-mutual-funds-info, src/portfolio/amcs/monarch.py, commit f947924836d6 (25 Dec 2026).
# Copyright Abhay Rana, MIT License: see engine/portfolio_open/LICENSE.
from ..base import Disclosure, is_sheet, links, parse_period

AMC = "Monarch Mutual Fund"
SLUG = "monarch"
PAGE = "https://www.monarchamc.in/forms-downloads/portfolio-holdings/monthly"


def list_disclosures(session):
    r = session.get(PAGE, timeout=60)
    r.raise_for_status()
    seen = set()
    for url, _ in links(r.text, PAGE):
        name = url.rsplit("/", 1)[-1]
        if not is_sheet(url) or not name.startswith("Monthly_Portfolio") or url in seen:
            continue
        seen.add(url)
        period = parse_period(name)
        if period:
            yield Disclosure(amc=SLUG, period=period, url=url)
