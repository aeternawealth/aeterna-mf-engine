"""The written review's sample: its sums, its tax, its agreement with the home page, and the words it must keep."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "site")]
import home_page as HP
from sections import review as R

PAGES = {p: ROOT / "site" / "dist" / p.strip("/") / "index.html" for p in (R.PAGE, R.SAMPLE)}
built = pytest.mark.skipif(not all(p.exists() for p in PAGES.values()), reason="the site is not built")


def words(p):
    t = PAGES[p].read_text(encoding="utf-8")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t[t.index("<main"):t.index("</main>")]))


def test_sums_and_tax():
    f = R.check(R.figures())
    assert f["tax"]["now"] == (70_000 * .20 + 15_000 * .125) * 1.04 == 16_510 and f["tax"]["year_old"] == 85_000 * .125 * 1.04 == 11_050 and f["tax"]["two_parts"] == 0
    assert f["total"] == 18_750_000
    assert round(f["part1"] + f["part2"]) == HP.YEARS[R.FUND]
    assert f["gain2"] <= HP.TAX["equity"]["ltcg_exempt"]                # so the second part is free too
    assert sum(f["reach"].values()) == f["total"] and sum(f["who"].values()) == f["total"]
    assert f["week_to"].isoformat() == "2027-09-09"


@built
def test_sample_agrees_with_home():
    home = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (ROOT / "site" / "dist" / "index.html").read_text(encoding="utf-8")))
    t = words(R.SAMPLE)
    for rank in re.findall(r"\d+(?:st|nd|rd|th) of \d+", home[home.index("You get it in writing"):home.index("You always know when")])[:5]:
        assert rank in t, rank
    for x in ("₹1,87,50,000", "₹16,510", "₹11,050", "A made-up family", "New money goes only to funds rated A+ and A"):
        assert x in t, x
    assert "₹16,510" in home and "15,875" not in home
    assert "15,875" not in t and "10,625" not in t                       # the tax is always given with the 4% cess


@built
def test_every_page_but_the_first_folds_on_a_phone():
    t = PAGES[R.SAMPLE].read_text(encoding="utf-8")
    assert t.count('<details class="rv-fold" open>') == 9 and "rv-fold" not in t[t.index('id="p1"'):t.index('id="p2"')]      # open in the HTML; review.js closes them


@built
def test_review_page_keeps_its_promises():
    t = words(R.PAGE)
    for x in ("The review is free", "We earn nothing on it", "Regular plans, and the fund house pays us", "We never ask for an OTP", "You can ask us to delete them"):
        assert x in t, x
    assert 'id="statement"' in PAGES[R.PAGE].read_text(encoding="utf-8")
    for x in ("48 hours", "30 days", "the others we compared", "give you a date"):
        assert x not in t, x


@built
def test_notes_and_marks_match():
    for p in PAGES.values():
        t = p.read_text(encoding="utf-8")
        ids = re.findall(r' id="([^"]+)"', t)
        assert len(ids) == len(set(ids)), "two things share an id"
        assert not [r for r in re.findall(r'class="kt-ref"[^>]*href="#([^"]+)"', t) if r not in ids]


def test_family_sample_is_a_second_family():
    made = R.family_sample()
    assert made and "made-up family" in made[0]
    kinds = re.findall(r'<li(?: class=fp-nobar)?><span>([^<]*)</span>(?:<i aria-hidden="true"><u style="width:[\d.]+%"></u></i>)?<b>([^<]*)</b></li>', "".join(re.findall(r'<ul class="fp-bars.*?</ul>', made[0], re.S)))
    assert len(kinds) > 5 and all(re.search(r"₹[\d.]+.(?:lakh|crore)$", b) or b.replace("\u00a0", " ") == "value not known" for _, b in kinds)
    left = made[0]
    assert "fp-slab" not in left and "fp-months" not in left and left.count("<div") == left.count("</div>")
