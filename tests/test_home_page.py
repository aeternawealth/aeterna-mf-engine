"""The home page (site/home_page.py): live figures, the tax computation, the sample's fallbacks and the copy rules."""
import html
import re
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
import home_page as HP  # noqa: E402

FOUNDERS = [("CA Harshit Aggarwal", "Co-founder · Chartered Accountant", "https://www.linkedin.com/in/harshit-aggarwal/", ""),
            ("Adv. Shantnu Singh Sangwan", "Co-founder · Advocate", "https://www.linkedin.com/in/shantnusangwan/", "")]
B = SimpleNamespace(e=lambda s: html.escape(str(s), quote=True), WA="910000000000",
                    ORG={"name": "Aeterna Wealth Private Limited", "arn": "ARN-317889", "phone": "+91-00000-00000"},
                    wa_link=lambda t: "https://wa.me/910000000000?text=x")


def fund(code, cat="Flexi Cap", tier="B", ex=0.01, amc="HDFC Mutual Fund", plan="Regular", rank=3, of=30, aum=1000):
    return {"code": code, "name": f"Fund {code}", "category": cat, "tier": tier, "excess_3Y": ex, "amc": amc, "plan_type": plan,
            "peer_rank": rank, "peer_count": of, "aum_cr": aum, "nav_date": "2026-12-23", "_url": f"/mutual-funds/x/{code}/"}


def universe():
    fs = [fund(i, ex=(-0.02 if i % 5 < 2 else 0.03)) for i in range(1, 101)]          # 40 of 100 behind
    fs += [fund(1000 + i, ex=-0.05, plan="Direct") for i in range(20)]               # Direct plans: not counted
    fs += [fund(2000 + i, ex=-0.05, tier="Unrated") for i in range(20)]              # unrated: not counted
    fs += [fund(3000 + i, ex=-0.05, cat="Liquid") for i in range(20)]                # not active equity: not counted
    return fs


def test_evidence_counts_rated_active_equity_regular_only():
    ev = HP.evidence(universe())
    assert (ev["n"], ev["behind"], ev["ahead"], ev["pct"]) == (100, 40, 60, 40)


def test_tax_example_matches_the_copy():
    tx = HP.tax_example()
    assert (tx["a"], tx["b"], tx["c"], tx["saving"]) == (15_875, 10_625, 0, 15_875)
    assert tx["lt_from"].isoformat() == "2027-03-13"


def test_sample_marks_follow_tiers_and_missing_funds_are_replaced():
    fs = universe()
    codes = [c for c, _ in HP.SAMPLE]
    fs += [fund(codes[0], tier="A+"), fund(codes[1], tier="C", ex=-0.01), fund(codes[2], tier="B"), fund(codes[3], tier="A")]
    rows = HP.sample_funds(fs)       # codes[4] and codes[5] are missing: replaced from the same pool
    assert len(rows) == 6
    assert [r["mark"] for r in rows] == sorted([r["mark"] for r in rows], key=["Add", "Keep", "Review"].index)
    by = {r["f"]["code"]: r["mark"] for r in rows}
    assert by[codes[0]] == "Add" and by[codes[1]] == "Review" and by[codes[2]] == "Keep"
    assert len({r["f"]["code"] for r in rows}) == 6


def test_formatting():
    assert HP.inr(140000) == "₹1,40,000" and HP.inr(15875) == "₹15,875"
    assert HP.spc(-0.0072) == "−0.7%" and HP.spc(0.0561) == "+5.6%" and HP.spc(-0.0004) == "0.0%"
    assert HP.lakh(3660000) == "₹36.60 lakh"
    assert HP.short_name({"name": "ICICI Prudential Large Cap Fund (erstwhile Bluechip Fund)"}) == "ICICI Prudential Large Cap Fund"
    assert HP.short_name({"name": "Axis ELSS- Tax Saver Fund"}) == "Axis ELSS Tax Saver Fund"


def test_copy_rules_and_no_placeholders():
    fs = universe()
    view, bar, faq_ld, _ = HP.render(B, fs, FOUNDERS)
    text = re.sub(r"<[^>]+>", " ", view + bar)
    banned = r"\bbest\b|\bbuy\b|No\. ?1\b|top-rated|\bsell|advis[eo]r|\badvice\b|consultant|independent|\bIFA\b|financial plan|wealth professional|cheaper|costs? less|which to exit|\bPMS\b|\bAIF|\bSIF\b"
    assert not re.search(banned, text, re.I), re.search(banned, text, re.I).group(0)
    assert not re.search(r"\[[A-Z][A-Za-z ]+\]", text), "a bracketed placeholder is left on the page"
    assert "Harshit Aggarwal, Chartered Accountant" in text
    assert "tax year 2026-27 under the Income-tax Act, 2025" in text
    assert "not a forecast" in text
    assert "/disclosures/#commission" in view


def test_founder_is_a_byline_only_and_the_review_carries_the_seal(monkeypatch):
    view, _, _, _ = HP.render(B, universe(), FOUNDERS)
    assert "portrait" not in view and view.count('class="ax-avatar ax-mono"') == 2        # hero byline and the signed note
    assert 'class="ax-seal"' in view and "AETERNA WEALTH PRIVATE LIMITED · ARN-317889" in view
    assert view.count("M0 0H137V43H43V137H0Z") >= 2                                         # the mark, on the review's letterhead and in the seal
    monkeypatch.setattr(HP, "FOUNDER_PHOTO", "founder.jpg")
    assert 'src="/founder.jpg" alt="Harshit Aggarwal" width="44" height="44"' in HP.avatar("Harshit Aggarwal")
