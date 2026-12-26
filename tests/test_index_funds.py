"""The index-fund pages say what the data says, and nothing more: no letter, no score, no place, no verdict. Needs a built site."""
import json
import re
from pathlib import Path

import pytest
from test_fund_pages import DIST, ROOT, pc, text

HOME = DIST / "mutual-funds" / "index-fund"
pytestmark = pytest.mark.skipif(not HOME.exists(), reason="site not built")


def funds():
    d = json.loads((ROOT / "site" / "data" / "funds.json").read_text(encoding="utf-8"))
    return {str(f["code"]): f for f in d if f["category"] == "Index Fund" and f["plan_type"] == "Regular"}


def pages():
    out = {}
    for p in HOME.glob("*/index.html"):
        if m := re.search(r"<dt>AMFI code</dt><dd>(\d+)</dd>", p.read_text(encoding="utf-8")):
            out[m.group(1)] = p
    return out


def test_every_index_fund_has_a_page_with_its_own_returns():
    F, P = funds(), pages()
    assert set(F) == set(P)
    for c, p in P.items():
        f, raw = F[c], p.read_text(encoding="utf-8")
        for k, lab in (("1Y", "1 year"), ("3Y", "3 years"), ("5Y", "5 years")):
            row = re.search(rf'<th scope="row"[^>]*>{lab}</th>.*?</tr>', raw)
            if f.get("ret_" + k) is not None:
                assert row and pc(f["ret_" + k], 1) in row.group(0), (f["name"], k)


def test_no_letter_place_or_verdict_and_never_a_stand_in_for_the_index():
    F, P = funds(), pages()
    for c, p in P.items():
        raw, t = p.read_text(encoding="utf-8"), text(p)
        assert not re.search(r'class="(?:g g-|fd-l )', raw), p
        assert not re.search(r"\b(?:rated [ABC]|cheap|costs less|best|better|top fund|\d+(?:st|nd|rd|th) of)\b", t, re.I), p
        if not F[c].get("benchmark") and "NIFTY" not in F[c]["name"].upper():
            assert ">Difference<" not in raw and "How closely does it follow" not in t, p


def test_one_page_for_each_index_whatever_the_fund_house_calls_it():
    t = text(HOME / "index.html")
    assert "BSE Sensex" in t and not re.search(r"Kotak BSE|MF BSE|India BSE Sensex", t)
    n = sum("SENSEX" in f["name"].upper() and "NEXT 30" not in f["name"].upper() for f in funds().values())
    assert f"{n} funds hold the shares of this index" in text(HOME / "bse-sensex" / "index.html")
    assert "SBI Nifty Index Fund" in text(HOME / "nifty-50" / "index.html")
