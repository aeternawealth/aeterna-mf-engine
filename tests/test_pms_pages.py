"""The PMS pages never compare unequal spans: a line stops where a manager's report is missing."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
from sections import pms as M  # noqa: E402

D = json.loads((ROOT / "site/data/pms.json").read_text(encoding="utf-8"))
S = [s for s in D["strategies"] if s.get("service") == "D" and s.get("months")]
IDX = {"Nifty 50 TRI": "NIFTY 50", "Nifty 500 TRI": "NIFTY 500", "Nifty 500 Multicap 50:25:25 TRI": "NIFTY500 MULTICAP 50:25:25", "Nifty Midcap 150 TRI": "NIFTY MIDCAP 150", "Nifty Smallcap 250 TRI": "NIFTY SMALLCAP 250"}


def number(m):
    return int(m[:4]) * 12 + int(m[5:7])


def test_a_line_covers_months_in_a_row_and_so_does_its_index():
    broken = 0
    for s in S:
        a, z = M.drawn(s)
        ms = s["months"][a:z]
        assert number(ms[-1]) - number(ms[0]) + 1 == len(ms), s["name"]
        broken += z - a < len(s["months"])
        k = IDX.get((s.get("yard") or {}).get("name"))
        if k:                                       # the index over the same calendar months, from its own series
            g = 50.0
            for n in range(number(ms[0]), number(ms[-1]) + 1):
                g *= 1 + D["bench"][k][f"{(n - 1) // 12}-{(n - 1) % 12 + 1:02d}"] / 100
            assert abs(g - M.grown(s["b"][a:z])[-1]) < .05, s["name"]
    assert broken == sum(number(s["months"][-1]) - number(s["months"][0]) + 1 != len(s["months"]) for s in S)


def test_the_longest_gap_is_named():
    s = next(s for s in S if s["slug"].startswith("fundamental-based") and "laburnum" in s["mslug"])
    if s["months"][0] == "2023-04":
        assert M.missing(s["months"]) == "July 2023 to October 2024"
        assert s["months"][M.drawn(s)[0]] == "2024-11" and M.growth(s)[1] == "₹50 lakh, from November 2024"


def test_missing_months_in_words():
    assert M.missing(["2024-01", "2024-03", "2024-04", "2024-12"]) == "February 2024 and May 2024 to November 2024"
    assert M.after("2024-12") == "2025-01" and M.after("2024-01", -1) == "2023-12"


def test_a_fall_stays_inside_a_stretch():
    assert round(M.deepest([-10, -10], [(0, 2)]), 1) == 19.0 and round(M.deepest([-10, -10], [(0, 1), (1, 2)]), 1) == 10.0


def test_the_rule_on_the_page_is_the_rule_in_the_code():
    code, page = (ROOT / "tools/pms_build.py").read_text(), (ROOT / "site/sections/pms.py").read_text()
    assert "MIN_AUM, KEEP_AUM, MIN_MONTHS = 100.0, 75.0, 24" in code
    assert "at least 24 monthly figures and ₹100 crore. It stays until it falls below ₹75 crore" in page
