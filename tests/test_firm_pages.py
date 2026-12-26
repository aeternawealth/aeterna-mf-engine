"""The firm's pages: the registration is still running, and the commission example is AMFI's table added up."""
import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "site"), str(ROOT / "tools")]
import commission_average as CA


def test_registration_has_60_days_left():
    from sections import firm
    assert (firm.ARN_TO - date.today()).days > 60, "renew ARN-317889, then change the dates in site/sections/firm.py"


def test_commission_figure_adds_up():
    c = json.loads((ROOT / "site" / "data" / "commission.json").read_text())
    assert abs(100 * c["paid_crore"] / c["assets_crore"] - c["rate"]) < 0.001 and 0.3 < c["rate"] < 1.5


def table(n, skip=()):
    return "\n".join(f"  {i}   Distributor {i}   10.00   5.00   1.00   1,000.00   3" for i in range(1, n + 1) if i not in skip)


def test_every_row_must_arrive():
    assert len(CA.parse(table(1200))) == 1200
    for bad in (table(1200, {700}), table(50), "<html>Not found</html>"):
        with pytest.raises(SystemExit):
            CA.parse(bad)


def test_the_old_analytics_tag_is_gone_and_the_privacy_page_matches_the_tag():
    cfg = json.loads((ROOT / "site" / "site_config.json").read_text(encoding="utf-8"))
    home, priv = ((ROOT / "site" / "dist" / p / "index.html").read_text(encoding="utf-8") for p in ("", "privacy"))
    assert "GT-NCHTJ2LD" not in home
    assert ("googletagmanager.com/gtag" in home) == bool(cfg["ga4_id"]) == ("Google Analytics" in priv)
