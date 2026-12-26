"""The home page (site/home_page.py): the copy's own arithmetic and tax are right, the ranks agree with real group sizes,
nothing sits under the logo, and the words keep to the owner's rules. Also the same word rules over every built page."""
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
import home_page as HP  # noqa: E402
import owner_facts as OF  # noqa: E402
import shell as SH  # noqa: E402
from rebalance.config import TAX  # noqa: E402

GROUPS = {"Flexi Cap": 37, "Large Cap": 30, "Mid Cap": 29, "Small Cap": 26, "Corporate Bond": 21}
FUNDS = [{"peer_group": g, "plan_type": "Regular", "tier": "B"} for g, n in GROUPS.items() for _ in range(n)] + [{"peer_group": "Flexi Cap", "plan_type": "Direct", "tier": "B"}]
PMS = {"n_all": 1884, "strategies": [{"group": "Equity", "peer_group": "Large and multi cap", "service": "D", "months": 60, "rank": i + 1, "tier": "B"} for i in range(147)]}
DIST = ROOT / "site" / "dist"
# "sold", "sale", "selling": only of a property, a business, an employer's shares, or what a fund manager or a seller of policies did.
# Investors purchase and redeem. The word must stand within 90 characters of one of these.
SALE = r"\b(sold|sales?|selling)\b"
SELLING = r"\bsell(s|ing)?\b"          # our own word only for a property, a business or an employer's shares, close by. Never for funds
SELLING_OF = r"\b(flats?|house|home|property|land|plots?|deed|business|employer|vesting|private company|which shares|the rest)\b"
SALE_OF = (r"\b(flats?|house|home|property|properties|land|plots?|building|deed|business|company.s shares|employer|RSUs?|ESOPs?|gold|jewell?ery|agreement|insurance|polic(y|ies)|"
           r"personal data|data is never|managers?|fund houses?|funds|stocks?|shares|bonds?|sale value|sale price)\b")
BANNED = (r"\bbuy(s|ing)?\b|\bbought\b|No\. ?1\b|top-rated|consultant|\bindependent\b|\bIFA\b|wealth manage(r|ment) firm|family office|"
          r"chartered|accountant|cheaper|\bsigned\b|\bsignature\b|index funds?\b|Harshit|Shantnu|Sangwan|co-founder|Centricity" + ("" if OF.APRN else "|APRN"))


def render(funds=FUNDS, pms=PMS):
    return HP.render(lambda t: "https://wa.me/910000000000?text=x", funds, pms)


def text_of(s):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style|svg|title)\b.*?</\1>", "", s, flags=re.S)))).replace("\u00a0", " ")


def test_figures_add_up_and_come_from_the_data():
    p = render()
    f = p["figures"]
    assert f["total"] == 18_750_000 and f["n_pms"] == 1884 and "1,884 strategies" in text_of(p["main"])
    assert f["ranks"] == {"flexi": "3rd of 37", "mid": "5th of 29", "small": "11th of 26", "large": "24th of 30", "corp": "4th of 21", "pms": "21st of 147"}
    assert "{{" not in p["main"]


def test_missing_data_leaves_no_hole():
    t = text_of(render([], {})["main"])
    assert "every strategy" in t and not re.search(r"\bnan\b|undefined|\bnull\b|\{|\}", t)


def test_a_rank_always_agrees_with_its_rating():
    for n in range(1, 80):
        for tier, want in (("A+", 3), ("A", 6), ("B", 13), ("C", 24)):
            r = HP.sample_rank(tier, want, n)
            if r is not None:
                assert {"A+": r / n <= .10, "A": .10 < r / n <= .30, "B": .30 < r / n < .70, "C": r / n >= .70}[tier], (tier, r, n)


def test_tax_example_is_right_under_current_law():
    t = TAX["equity"]
    assert (t["stcg"], t["ltcg"], t["ltcg_exempt"], TAX["cess"]) == (0.20, 0.125, 125_000, 0.04)   # tax year 2026-27
    tx = HP.tax_example()
    assert tx["now"] == 70_000 * .20 + (140_000 - 125_000) * .125 == 15_875
    assert tx["year_old"] == (210_000 - 125_000) * .125 == 10_625 and tx["two_parts"] == 0 and tx["from"] == date(2027, 3, 13)


def test_the_opening_carries_no_registration_line():
    top = render()["main"].split("</h1>")[0] + SH.header("#", home=True)
    for gone in ("ARN", "AMFI", "Distributor", "registered", "research we publish", "Private Limited"):
        assert gone not in top, gone


def test_one_revision_a_month():
    wf = (ROOT / ".github" / "workflows" / "monthly.yml").read_text()
    assert '"23 20,22 19 * *"' in wf      # rated just after midnight on the 20th
    assert "By 20 March, we check your funds" in text_of(render()["main"])


@pytest.mark.skipif(not (DIST / "about" / "index.html").exists(), reason="the site is not built")
def test_words_on_every_page():
    bad = {}
    for f in DIST.rglob("*.html"):
        u = "/" + f.relative_to(DIST).as_posix().replace("index.html", "")
        s = re.sub(r'<(table|ul) class="(lt|nl)[^"]*".*?</\1>', "", f.read_text(encoding="utf-8"), flags=re.S)      # lists of other people's names
        s = re.sub(r"<h1.*?</h1>", "", s, flags=re.S)
        t = text_of(s[s.find("<main"):s.rfind("</footer>")])
        if u == "/about/":          # the one page that says who runs the firm, once
            who = "Aeterna Wealth is run by {}, {}.".format(*OF.RUN_BY)
            assert t.count(who) == 1
            assert t.count(OF.DIRECTORS) == 1
            t = t.replace(who, "").replace(OF.DIRECTORS, "")
        if u.startswith("/mutual-funds/index-fund/"):      # facts about index funds stand here and nowhere else (tests/test_index_funds.py)
            t = re.sub(r"[Ii]ndex [Ff]unds?\b", "", t)
        if u == "/mutual-funds/":                          # and one row that leads there
            assert len(re.findall(r"[Ii]ndex funds?\b", t)) <= 2
            t = re.sub(r"[Ii]ndex funds?\b", "", t)
        m = re.search(BANNED, t) or re.search(r"\bnan\b|\bundefined\b|\[object|\bNone\b|—| · ", t)
        if not m:
            m = next((x for x in re.finditer(SALE, t, re.I) if not re.search(SALE_OF, t[max(0, x.start() - 90):x.end() + 90], re.I)), None)
        if not m:
            m = next((x for x in re.finditer(SELLING, t, re.I) if not re.search(SELLING_OF, t[max(0, x.start() - 90):x.end() + 90], re.I)), None)
        if m:
            bad[u] = t[max(0, m.start() - 40):m.end() + 40]
    assert not bad, (len(bad), json.dumps(dict(list(bad.items())[:12]), ensure_ascii=False, indent=1))


def test_headings_have_no_full_stop():
    """no full stop at the end of a heading, unless it is two sentences"""
    import html
    import re
    from pathlib import Path
    for p in (Path(__file__).resolve().parents[1] / "site" / "dist").rglob("*.html"):
        for _, x in re.findall(r"<(h[1-4])\b[^>]*>(.*?)</\1>", p.read_text(encoding="utf-8"), re.S):
            x = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br[^>]*>", " ", x))).strip()
            assert not x.endswith(".") or re.search(r"[.?!]\s", x[:-1]), (str(p), x)
