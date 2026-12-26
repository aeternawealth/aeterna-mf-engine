# From github.com/captn3m0/india-mutual-funds-info, src/portfolio/amcs/carnelian.py, commit f947924836d6 (25 Dec 2026).
# Copyright Abhay Rana, MIT License: see engine/portfolio_open/LICENSE.
import re
from html import unescape
from urllib.parse import urljoin

from ..base import Disclosure, parse_period

AMC = "Carnelian Mutual Fund"
SLUG = "carnelian"
INDEX = "https://carnelianmf.com/statutory-disclosures"
# Ours: every file is read by the name its page gives it. The address says "monthly", "MP" or nothing, as the uploader chose.
ITEM = re.compile(r'\\"url\\":\\"([^"\\]*)\\"(?:(?!\\"url\\").){0,300}?\\"name\\":\\"([^"\\]*)\\"', re.S)


def list_disclosures(session):
    html = unescape(session.get(INDEX, timeout=60).text)
    seen = set()
    for path, name in ITEM.findall(html):
        period = parse_period(name)
        url = urljoin(INDEX, path)
        if period and url not in seen and re.search(r"monthly[_ ]portfolio", name, re.I):
            seen.add(url)
            yield Disclosure(amc=SLUG, period=period, url=url, filename=f"{name}.xlsx")
