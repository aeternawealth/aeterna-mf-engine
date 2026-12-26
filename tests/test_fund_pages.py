"""The built fund pages say what site/data/funds.json says. Needs a built site (python site/build_site.py)."""
import html
import json
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "site" / "dist"
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT))
pytestmark = pytest.mark.skipif(not (DIST / "method" / "index.html").exists(), reason="site not built")
RATED = ("A+", "A", "B", "C")


def text(p):
    t = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", p.read_text(encoding="utf-8"))
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def funds():
    d = json.loads((ROOT / "site" / "data" / "funds.json").read_text(encoding="utf-8"))
    return {str(f["code"]): f for f in (d if isinstance(d, list) else d["funds"])}


def pages():
    """{AMFI code: page}, read from the pages themselves"""
    out = {}
    for p in (DIST / "mutual-funds").glob("*/*/index.html"):
        m = re.search(r"<dt>AMFI code</dt><dd>(\d+)</dd>", p.read_text(encoding="utf-8"))
        assert m, p
        out[m.group(1)] = p
    return out


def pc(v, d):
    s = f"{abs(v) * 100:.{d}f}"
    return ("−" if v < 0 and float(s) else "") + s + "%"


def sample():
    F, P = funds(), pages()
    L = [F[c] for c in P]
    new = [f for f in L if f.get("tier") not in RATED]
    bare = [f for f in L if f.get("tier") in RATED and f.get("tax") == "equity" and not f.get("n_stocks")]
    leads = [f for f in L if f.get("tier") == "C" and (f.get("excess_3Y") or 0) > .001]
    long_ = sorted(L, key=lambda f: -len(f["name"]))[:20]
    r = random.Random(20261225)
    pick = [f for g, n in ((new, 3), (bare, 2), (leads, 3), (long_, 2), ([f for f in L if f.get("tier") in RATED], 5)) for f in r.sample(g, min(n, len(g)))]
    return [(f, P[str(f["code"])]) for f in pick]


def test_every_fund_has_one_page():
    P = pages()
    assert len(P) == len(list((DIST / "mutual-funds").glob("*/*/index.html"))) > 1000


def test_fifteen_funds_match_the_data():
    S = sample()
    assert len(S) >= 15
    for f, p in S:
        raw, t, nm = p.read_text(encoding="utf-8"), text(p), f["name"]
        big = re.search(r'class="fd-l g-\w+"><span class="vh">Rating </span>([ABC]\+?)</p>', raw)
        if f.get("tier") not in RATED:
            assert not big and ("No letter yet" in t or "stopped updating" in t), nm
            continue
        assert big and big.group(1) == f["tier"], nm
        n = int(f["peer_rank"])
        suffix = "th" if n % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
        assert f"{n}{suffix} of {int(f['peer_count'])}" in t.replace("only ", ""), nm
        d = 2 if f.get("tax") == "debt" and "Hybrid" not in f["category"] or f["category"] == "Arbitrage" else 1
        assert f"{pc(f['ret_3Y'], d)} a year over three years" in t, nm
        side = "ahead of" if f["excess_3Y"] > 0 else "behind"
        # a fund house a day late: the page ends the index on the fund's own last price day, so its lead is not the file's
        late = str(f["nav_date"])[:10] < max(str(z["nav_date"])[:10] for z in funds().values() if z.get("nav_date"))
        if late:
            num = lambda z: float(z.replace("\u2212", "-").rstrip("%"))
            for r in re.findall(r'<th scope="row"[^>]*>(?:1 year|3 years|5 years)</th>.*?</tr>', raw):
                v = [z for z in re.findall(r"[+\u2212-]?\d+\.\d+%?", re.sub(r"<[^>]+>", " ", r))]
                assert len(v) < 3 or abs(num(v[0]) - num(v[1]) - num(v[2])) <= 1.6 * 10 ** -d, (nm, v)
        elif abs(f["excess_3Y"]) >= .5 * 10 ** (-2 - d):
            assert re.search(rf"{abs(f['excess_3Y']) * 100:.{d}f} points? a year {side}", t), nm
        for k, lab in (("1Y", "1 year"), ("3Y", "3 years"), ("5Y", "5 years")):
            row = re.search(rf'<th scope="row"[^>]*>{lab}</th>.*?</tr>', raw)
            if f.get("ret_" + k) is not None:
                assert row and pc(f["ret_" + k], d) in row.group(0), (nm, k)
        assert f"₹{f['nav_latest']:,.2f}"[-6:] in t, nm
        if f.get("n_stocks"):
            assert "Its portfolio at the end of" in t, nm


def test_a_c_that_leads_says_why_in_its_opening():
    F, seen = funds(), 0
    for c, p in pages().items():
        f = F[c]
        if f.get("tier") == "C" and (f.get("excess_3Y") or 0) >= .001:
            assert "<dt>Why C, then</dt>" in p.read_text(encoding="utf-8"), f["name"]
            seen += 1
    assert seen


def test_the_points_add_up_to_the_score():
    n = 0
    for p in pages().values():
        m = re.search(r'<table class="[^"]*fd-led.*?</table>', p.read_text(encoding="utf-8"), re.S)
        if not m or "Out of" not in m.group(0):
            continue
        rows = [re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r) for r in re.findall(r"<tr.*?</tr>", m.group(0), re.S)[1:]]
        assert abs(sum(float(r[2]) for r in rows[:-1]) - float(rows[-1][2])) < .6, p
        assert abs(sum(float(r[3]) for r in rows[:-1]) - 100) < .6, p
        n += 1
    assert n > 600


def test_fund_pages_stay_out_of_search_until_released():
    rel = set(json.loads((ROOT / "site" / "index_release.json").read_text(encoding="utf-8"))["pages"])
    sm = "".join(p.read_text(encoding="utf-8") for p in DIST.glob("sitemap*.xml"))
    for p in pages().values():
        u = "/" + str(p.parent.relative_to(DIST)) + "/"
        held = 'content="noindex,follow' in p.read_text(encoding="utf-8").replace("noindex, follow", "noindex,follow")
        assert held == (u not in rel) and (f"{u}</loc>" in sm) == (u in rel), u


def test_the_house_rule_is_on_the_method_page_only():
    assert "New money goes only to funds rated A+ or A" in text(DIST / "method" / "index.html")
    for p in (DIST / "mutual-funds").rglob("index.html"):
        assert "new money" not in text(p).lower(), p


def test_the_method_page_shows_every_year_and_the_engine_weights():
    from engine import config as C
    raw, res = (DIST / "method" / "index.html").read_text(encoding="utf-8"), json.loads((ROOT / "site" / "method_results.json").read_text(encoding="utf-8"))
    t = text(DIST / "method" / "index.html")
    for y, v in res["years"].items():
        assert f"{y} " + " ".join(f"{v[k] * 100:.0f}" for k in (*RATED, "all")) in t, y
    lead = lambda c: sum(w for k, (_, w, _h) in C.v8_protocol(c).items() if k.startswith("mom_"))
    row = re.search(r"Lead over the index, last 1 to 12 months</th>(.*?)</tr>", raw).group(1)
    assert [float(x) for x in re.findall(r">([\d.]+)<", row)] == [lead(c) for c in ("Flexi Cap", "Large & Mid Cap", "Mid Cap", "Small Cap", "Focused")]


def test_the_test_counts_regular_plans_and_never_prints_a_share_of_a_few():
    res = json.loads((ROOT / "site" / "method_results.json").read_text(encoding="utf-8"))
    assert res["plans"] == "Regular"
    for v in res["kinds"].values():
        for w in v.values():
            assert all((w[k] is None) == (w["n"][k] < 30) for k in (*RATED, "all"))
    small = text(DIST / "mutual-funds" / "small-cap" / "index.html")
    assert "June 2018 and February 2020 – – " in small and "fewer than 30 ratings" in small


def test_no_sentence_blames_or_praises_the_expense_ratio():
    for p in pages().values():
        assert not re.search(r"What (?:lifts|holds)[^.]*expense", text(p)), p


def test_exit_loads_are_the_filing_or_not_shown():
    from sections import _exit_load as X
    F, seen = funds(), 0
    assert X.plain("1% if redeemed within 1 year from the date of allotment. Nil thereafter") == "1% of what you redeem within 1 year of purchase. Nothing after that."
    assert X.plain("Upto 10% of units within 12 months: Nil. In excess of the limit: 1%. After 12 months: Nil").startswith("1% of what you redeem within 12 months of purchase, after the first 10%")
    for unclear in ("1% within 90 days, 0.5% within 180 days", "2% within 1 year, 1% within 2 years", "In excess of the limit within 1 year: 1%", "10% Nil, remaining 90% of units within 365 days: 1", "Nil except on switches within 30 days: 1%"):
        assert X.plain(unclear) is None, unclear
    for c, p in pages().items():
        t, r = text(p), X.held().get(F[c].get("pair_key") or "", {})
        if "filed it with AMFI on" in t:
            assert X.words(r["exit_load"])[:60] in t or r["exit_load"].strip().lower().startswith("nil"), p
            seen += 1
        else:
            assert "We do not hold it for this fund" in t, p
    assert seen > 1000
