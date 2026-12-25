"""The worked figures on /when/ pages, each worked here a second way: from the rates by hand, not through the page's own code."""
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
from sections import when as W  # noqa: E402

DIST = ROOT / "site" / "dist" / "when"
node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")


def page(name):
    p = DIST / name / "index.html"
    if not p.exists():
        pytest.skip("site not built")
    t = p.read_text(encoding="utf-8")
    return t[t.index("<main"):t.index("</main>")]


@node
def test_three_crore():
    f = W.three_crore()
    # 18 lakh of business income, new regime: 4-8 lakh 5%, 8-12 10%, 12-16 15%, 16-18 20% = 20+40+60+40 = 1,60,000. Gain 2.4 crore at 12.5%.
    assert f["usual"] == round(160000 * 1.04) == 166400
    assert f["all"] == round((160000 + 24000000 * .125) * 1.15 * 1.04)       # surcharge 15% above 1 crore (capped at 15% on such gains), cess 4%
    assert f["due"] == f["all"] - 124800 and f["left"] == 30000000 - f["due"]
    # tax missed: 15 June 15%, 15 September 45%, 15 December 75%, 15 March 100%, each short of what he paid; then April to July at 1% a month
    h = lambda x: x // 100 * 100
    t, late = f["all"], 0
    for share, paid, months in ((.15, 24960, 3), (.45, 74880, 3), (.75, 124800, 3), (1, 124800, 1)):
        late += h(t * share - paid) * .01 * months
    assert abs(f["late"] - (late + h(t - 124800) * .04)) <= 2
    # a dividend of 1 crore: 24 lakh in slabs = 3 lakh, 76 lakh at 30%, surcharge 10%, cess
    assert f["dividend"] == round((300000 + 7600000 * .3) * 1.10 * 1.04)
    assert f["bonus_tax"] == round(1200000 * .3 * 1.04)


def test_death_page_keeps_its_rules():
    t = page("someone-has-died")
    assert "Nothing has to be decided this week." in t and "<mark" not in t
    assert 'href="tel:' in t and "That includes us" in t
    assert not re.search(r"\bfree\b|A\+|rating", re.sub(r'<section class="rs who">.*?</section>', "", t, flags=re.S), re.I)
