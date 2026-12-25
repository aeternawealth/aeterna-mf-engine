"""Where fund facts come from: the engine's own data for a real family, a small made-up book for the public sample."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path


def _company(s) -> str:
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"\b(limited|ltd|the)\b", " ", str(s).lower())).strip()


@lru_cache(maxsize=512)
def _price_2018(code: int, day) -> float | None:
    from datetime import datetime, timedelta
    from urllib.request import urlopen
    url = f"https://api.mfapi.in/mf/{code}?startDate={day - timedelta(days=10)}&endDate={day}"
    try:
        with urlopen(url, timeout=20) as r:
            rows = json.load(r).get("data") or []
        got = {datetime.strptime(x["date"], "%d-%m-%Y").date(): float(x["nav"]) for x in rows}
        ok = [d for d in got if day - timedelta(days=10) <= d <= day]
        return got[max(ok)] if ok else None
    except Exception:
        return None


class EngineBook:
    """ratings (site/data/funds.json) and monthly portfolios (data/holdings/), read through rebalance.data"""
    made_up = False

    def __init__(self):
        from rebalance import data as D
        self.D = D

    def match(self, name, plan=None, code=None, isin=None):
        return self.D.match(name, plan, code=code)

    def weights(self, pair_key):
        w = self.D.weights().get(pair_key)
        return {} if w is None else w.to_dict()

    def portfolios_as_of(self):
        return self.D.holdings_month()

    def ratings_as_of(self):
        return self.D.as_of()

    def nav_2018(self, code):
        """the price of 31 January 2018, from data/nav or, when that is not here, asked for once. Only the scheme's public
        code leaves this computer. None when it cannot be had: the page then says which fund was left out"""
        from rebalance import config as C
        if not code:
            return None
        day = C.TAX["equity"]["grandfather_date"]
        return self.D.nav_on(code, day) or _price_2018(int(code), day)

    @lru_cache(maxsize=1)
    def _names(self):
        m = self.D.holdings_month()
        p = self.D.ROOT / "data" / "holdings" / (m or "") / "_top.json"
        out = {}
        if m and p.exists():
            for rows in json.loads(p.read_text()).values():
                for isin, name, _ in rows:
                    out.setdefault(isin, name)
        return out

    def company_name(self, isin):
        return self._names().get(isin)

    @lru_cache(maxsize=1)
    def _by_name(self):
        from .lookthrough import company_key
        return {_company(n): company_key(i) for i, n in self._names().items() if company_key(i)}

    def company_by_name(self, name):
        return self._by_name().get(_company(name))


class SampleBook:
    """family/sample/funds.json: numbered funds and numbered companies, none of them real"""
    made_up = True

    def __init__(self, path=Path(__file__).with_name("sample") / "funds.json"):
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        self.rows = {r["code"]: r for r in d["funds"]}
        self.w = d["weights"]
        self.names = d["companies"]
        self.month, self.rated = d["portfolios_as_of"], d["ratings_as_of"]

    def match(self, name, plan=None, code=None, isin=None):
        return next((r for r in self.rows.values() if r["name"].lower() == str(name).strip().lower()), None)

    def weights(self, pair_key):
        return self.w.get(pair_key, {})

    def portfolios_as_of(self):
        return self.month

    def ratings_as_of(self):
        return self.rated

    def nav_2018(self, code):
        return None

    def company_name(self, isin):
        return self.names.get(isin)

    def company_by_name(self, name):
        from .lookthrough import company_key
        return next((company_key(i) for i, n in self.names.items() if _company(n) == _company(name)), None)
