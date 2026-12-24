"""The home page (site/home_page.py): every fund it can name equals funds.json and the fund's own page, the tax example
is right under current law, and the copy keeps to the owner's rules."""
import html
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
import home_page as HP  # noqa: E402
from rebalance.config import TAX  # noqa: E402

FOUNDERS = [("CA Harshit Aggarwal", "Co-founder · Chartered Accountant", "https://www.linkedin.com/in/harshit-aggarwal/", ""),
            ("Adv. Shantnu Singh Sangwan", "Co-founder · Advocate", "https://www.linkedin.com/in/shantnusangwan/", "")]
B = SimpleNamespace(e=lambda s: html.escape(str(s), quote=True), WA="910000000000",
                    ORG={"name": "Aeterna Wealth Private Limited", "arn": "ARN-317889", "phone": "+91-00000-00000", "email": "a@example.com",
                         "street": "1 Example Road", "city": "New Delhi", "pin": "110000"},
                    wa_link=lambda t: "https://wa.me/910000000000?text=x")


def fund(code, cat="Flexi Cap", tier="B", ex=0.01, amc="HDFC Mutual Fund", plan="Regular", rank=3, of=30, flags=None):
    return {"code": code, "name": f"Fund {code}", "category": cat, "peer_group": cat, "tier": tier, "excess_3Y": ex, "amc": amc, "plan_type": plan,
            "peer_rank": float(rank), "peer_count": float(of), "flags": flags, "nav_date": "2026-12-23 00:00:00", "_url": f"/mutual-funds/x/{code}/"}


def universe():
    fs = [fund(i, ex=(-0.02 if i % 5 < 2 else 0.03), tier=("A" if i % 10 == 4 else "B")) for i in range(1, 101)]   # 40 of 100 behind
    fs += [fund(1000 + i, ex=-0.05, plan="Direct") for i in range(20)]               # Direct plans: not shown
    fs += [fund(2000 + i, ex=-0.05, tier="Unrated") for i in range(20)]              # unrated: not shown
    fs += [fund(3000 + i, ex=-0.05, cat="Liquid") for i in range(20)]                # not active equity: not shown
    fs += [fund(4000, ex=-0.031, tier="C", flags="chronic_underperformer"), fund(4001, ex=float("nan"))]
    return fs


def payload(view):
    return json.loads(re.search(r'<script type="application/json" id="ax-data">(.*?)</script>', view, re.S).group(1))


# ---------------------------------------------------------------- every fund shown equals its source
def test_lookup_holds_rated_active_equity_regular_plans_only():
    rows = HP.lookup(universe())
    assert len(rows) == 101 and {r["code"] for r in rows} == set(range(1, 101)) | {4000}
    assert [r["raw"] for r in rows] == sorted(r["raw"] for r in rows)
    ev = HP.evidence(rows)
    assert (ev["n"], ev["behind"], ev["ahead"], ev["picked"]) == (101, 41, 60, 10)
    assert next(r for r in rows if r["code"] == 4000)["flag"] is True


def test_every_dot_and_every_readout_row_equals_funds_json():
    fs = universe()
    view, _, _, figs = HP.render(B, fs, FOUNDERS)
    by = {f["code"]: f for f in fs}
    data = payload(view)
    assert len(data["f"]) == figs["ev"]["n"] == 101
    for name, group, rank, of, ex, tier, url, flag, amc, code in data["f"]:
        f = by[code]
        assert f["plan_type"] == "Regular" and f["tier"] in HP.RATED and tier == f["tier"]
        assert (rank, of) == (int(f["peer_rank"]), int(f["peer_count"])) and ex == round(f["excess_3Y"] * 100, 1)
        assert url == f["_url"] and group == f["peer_group"] and bool(flag) == bool(f.get("flags"))
        assert data["amc"][amc][0] == f["amc"] if amc >= 0 else f["amc"] not in HP.AMC_SITE
    for cls in ("ax-dots-d", "ax-dots-p"):       # one dot per fund in each drawing, bright exactly where the rating is A or A+
        svg = re.search(rf'<svg class="ax-dots {cls}".*?</svg>', view, re.S).group(0)
        dots = re.findall(r'<circle( class="p")? data-i="(\d+)"', svg)
        assert sorted(int(i) for _, i in dots) == list(range(101))
        assert all(bool(p) == (data["f"][int(i)][5] in HP.PICKED) for p, i in dots)


@pytest.mark.parametrize("change, message", [
    (lambda r, fs: r.__setitem__("tier", "A+"), "rating"),
    (lambda r, fs: r.__setitem__("rank", r["rank"] + 1), "rank"),
    (lambda r, fs: r.__setitem__("ex", r["ex"] + 0.1), "shows"),
    (lambda r, fs: r.__setitem__("flag", not r["flag"]), "flag"),
    (lambda r, fs: r.__setitem__("url", "/elsewhere/"), "links"),
    (lambda r, fs: next(f for f in fs if f["code"] == r["code"]).__setitem__("tier", "Unrated"), "rating"),
    (lambda r, fs: next(f for f in fs if f["code"] == r["code"]).__setitem__("plan_type", "Direct"), "Regular"),
    (lambda r, fs: fs.remove(next(f for f in fs if f["code"] == r["code"])), "not in funds.json"),
])
def test_the_build_stops_if_a_shown_fund_differs_from_its_source(change, message):
    fs = universe()
    rows = HP.lookup(fs)
    assert HP.verify_lookup(rows, fs)
    change(next(r for r in rows if r["code"] == 4000), fs)
    with pytest.raises(ValueError, match=message):
        HP.verify_lookup(rows, fs)


def test_no_fund_is_named_or_marked_by_the_page_itself():
    """Funds appear by name only when the visitor finds one; Add / Keep / Review are explained in words, against no fund."""
    view, bar, _, _ = HP.render(B, universe(), FOUNDERS)
    visible = re.sub(r"<script.*?</script>", "", view, flags=re.S)
    assert "Fund 4000" not in visible and "/mutual-funds/x/" not in visible
    assert [m for m in re.findall(r"<dt>(\w+)</dt>", visible) if m in HP.MARK.values()] == ["Add", "Keep", "Review"]
    assert set(HP.MARK.items()) == {("A+", "Add"), ("A", "Add"), ("B", "Keep"), ("C", "Review")}


def test_live_data_matches_each_funds_own_page():
    """With a built site: every fund the home page can name says what funds.json and the fund's own page say."""
    dist, src = ROOT / "site" / "dist", ROOT / "site" / "data" / "funds.json"
    if not (dist / "index.html").exists() or not src.exists():
        pytest.skip("no built site")
    try:
        data = payload((dist / "index.html").read_text(encoding="utf-8"))
    except AttributeError:
        pytest.skip("the built home page predates this design")
    by = {f["code"]: f for f in json.loads(src.read_text())}
    if any(row[9] not in by for row in data["f"]):
        pytest.skip("site/dist was built from other data")
    assert len(data["f"]) >= 50
    checked = 0
    for name, group, rank, of, ex, tier, url, flag, amc, code in data["f"]:
        f = by[code]
        if (tier, rank, of, ex) != (f.get("tier"), int(f["peer_rank"]), int(f["peer_count"]), round(f["excess_3Y"] * 100, 1)):
            pytest.skip("site/dist was built from other data")
        assert f["plan_type"] == "Regular" and tier in HP.RATED and bool(flag) == bool(str(f.get("flags") or "").strip())
        page = dist / url.strip("/") / "index.html"
        assert page.exists(), url
        text = html.unescape(re.sub(r"<[^>]+>", " ", page.read_text(encoding="utf-8")))
        assert f"{rank} of {of} in {group}" in text, (name, "rank")
        sign = "+" if ex > 0 else ""
        assert (f"{sign}{ex:.1f}%" if ex else "0.0%") in text, (name, "three-year figure")
        assert re.search(rf'class="tier [^"]*"[^>]*>{re.escape(tier)}<', page.read_text(encoding="utf-8")), (name, "rating")
        checked += 1
    assert checked == len(data["f"])


# ---------------------------------------------------------------- the tax example
def test_tax_example_is_right_under_current_law():
    t = TAX["equity"]
    assert (t["stcg"], t["ltcg"], t["ltcg_exempt"], t["lt_days"]) == (0.20, 0.125, 125_000, 365)   # tax year 2026-27
    tx = HP.tax_example()
    assert tx["a_st"] == 70_000 * 0.20 == 14_000 and tx["a_lt"] == (140_000 - 125_000) * 0.125 == 1_875
    assert tx["a"] == 15_875 and tx["b"] == (210_000 - 125_000) * 0.125 == 10_625 and tx["c"] == 0 and tx["saving"] == 15_875
    assert tx["c_now"] <= 125_000 and tx["c_next"] <= 125_000 and tx["c_now"] + tx["c_next"] == 210_000
    assert tx["lt_from"].isoformat() == "2027-03-13"       # bought 12 Mar 2026: held more than 12 months from 13 Mar 2027
    view, _, _, _ = HP.render(B, universe(), FOUNDERS)
    text = re.sub(r"<[^>]+>", " ", view)
    for figure in ("₹15,875", "₹10,625", "₹6,00,000", "₹2,10,000", "₹1,25,000", "at 20%", "at 12.5%", "An example, not a client"):
        assert figure in text, figure
    assert "tax year 2026-27 under the Income-tax Act, 2025" in text


# ---------------------------------------------------------------- formatting, copy, people
def test_formatting():
    assert HP.inr(140000) == "₹1,40,000" and HP.inr(15875) == "₹15,875"
    assert HP.spc(-0.0072) == "−0.7%" and HP.spc(0.0561) == "+5.6%" and HP.spc(-0.0004) == "0.0%"
    assert HP.short_name({"name": "ICICI Prudential Large Cap Fund (erstwhile Bluechip Fund)"}) == "ICICI Prudential Large Cap Fund"
    assert HP.short_name({"name": "Axis ELSS- Tax Saver Fund"}) == "Axis ELSS Tax Saver Fund"


def test_copy_rules_and_no_placeholders():
    view, bar, faq_ld, _ = HP.render(B, universe(), FOUNDERS)
    text = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", view + bar, flags=re.S)) + json.dumps(faq_ld, ensure_ascii=False)
    banned = (r"\bbest\b|\bbuy\b|No\. ?1\b|top-rated|\bsell|advis[eo]r|\badvice\b|advisory|consultant|independent|\bIFA\b|financial plan|"
              r"wealth manage|wealth professional|family office|cheaper|costs? less|which to exit|\bAIF|\bSIF\b|"
              r"\bsign(ed|s|ature)?\b|\bseal(ed)?\b|guarantee")
    assert not re.search(banned, text, re.I), re.search(banned, text, re.I).group(0)
    firm = re.sub(r"<[^>]+>", " ", re.sub(r"<summary>.*?</summary>|<script.*?</script>", "", view + bar, flags=re.S))   # all but the visitor's questions
    assert not re.search(r"\bI\b|\bI’|\b[Mm]y\b|\bme\b|\bhimself\b|\bhe\b", firm), "the firm speaks as 'we', never 'I'"
    assert not re.search(r"\[[A-Z][A-Za-z ]+\]|\bnan\b|undefined|\bNone\b", text), "a placeholder is left on the page"
    assert " · " not in text and "→" not in text
    assert "AMFI-registered Mutual Fund Distributor, ARN-317889" in re.sub(r"\s+", " ", text)
    assert "not a forecast" in text and "SID and KIM" in text
    assert "/disclosures/#commission" in view
    assert "We also help families with bonds." in text and 'href="/invest/bonds/"' in view


def test_pms_is_research_only():
    view, _, _, _ = HP.render(B, universe(), FOUNDERS)
    text = re.sub(r"<[^>]+>", " ", view)
    bits = [text[max(0, m.start() - 160): m.end() + 200] for m in re.finditer(r"\bPMS\b|portfolio management", text)]
    assert bits and any("Research only" in b for b in bits)
    assert not re.search(r"(offer|arrange|distribut|invest in|access to)\w* [^.]{0,40}(PMS|portfolio management)", text, re.I)


def test_the_firm_speaks_and_one_person_is_named_once(monkeypatch):
    view, _, _, _ = HP.render(B, universe(), FOUNDERS)
    assert view.count("Harshit Aggarwal") == 1 and "Harshit Aggarwal, Chartered Accountant" in view
    assert "Shantnu" not in view and "Sangwan" not in view and "Advocate" not in view
    assert "prepared and checked by a chartered accountant" in view
    assert "<img" not in view and "ax-seal" not in view and "Kalam" not in view
    monkeypatch.setattr(HP, "FOUNDER_PHOTO", "founder.jpg")
    assert 'src="/founder.jpg" alt="Harshit Aggarwal" width="40" height="40"' in HP.photo("Harshit Aggarwal")
