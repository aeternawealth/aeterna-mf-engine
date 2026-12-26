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


def rated_pages():
    """the fund pages with a letter or a place in the queue for one; index funds have pages of facts (tests/test_index_funds.py)"""
    return [p for p in (DIST / "mutual-funds").glob("*/*/index.html") if p.parts[-3] != "index-fund"]


def pages():
    """{AMFI code: page}, read from the pages themselves"""
    out = {}
    for p in rated_pages():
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
    assert len(P) == len(rated_pages()) > 1000


def test_fifteen_funds_match_the_data():
    S = sample()
    assert len(S) >= 15
    for f, p in S:
        raw, t, nm = p.read_text(encoding="utf-8"), text(p), f["name"]
        big = re.search(r'class="fd-l g-\w+"><span class="vh">Rating </span>([ABC]\+?)</p>', raw)
        if f.get("tier") not in RATED:
            assert not big, nm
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
            assert "<dt>Why a C</dt><dd><p>Its three-year return is stronger than its letter." in p.read_text(encoding="utf-8"), f["name"]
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


def test_one_month_made_the_lead_only_when_it_did():
    F, seen = funds(), 0
    for c, p in pages().items():
        f, said = F[c], "Most of the last year’s lead came in one month" in text(p)
        e1, g = f.get("excess_1Y"), f.get("one_month_gain")
        assert said == bool(f.get("one_month_lead") and e1 is not None and g is not None and e1 > 0 and g > e1 / 2), f["name"]
        seen += said
    assert seen


def test_the_words_about_the_points_match_the_table_of_points():
    seen = {"earned most points for": 0, "lost most on": 0}
    for p in pages().values():
        raw = p.read_text(encoding="utf-8")
        m = re.search(r'<div id="why">.*?<dd>(.*?)<details.*?(<table class="[^"]*fd-led.*?</table>)', raw, re.S)
        if not m or "Out of" not in m[2]:
            continue
        rows = [re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r) for r in re.findall(r"<tr.*?</tr>", m[2], re.S)[1:]][:-1]
        say = text_of(m[1])
        got = [(float(r[2]), float(r[3]) - float(r[2])) for r in rows]
        assert raw.count("points of 100.") == 1 and "holds it back" not in raw and "lifts it" not in raw, p      # explained once
        for words, i in (("earned most points for", 0), ("lost most on", 1)):
            for a, b in re.findall(words + r"[^.]*?(?:\.\d[^.]*?)?, for ([\d.]+) of ([\d.]+) points", say):
                v = float(a) if i == 0 else float(b) - float(a)
                assert v >= max(r[i] for r in got) - .11, (p, words, v, got)
                seen[words] += 1
    assert min(seen.values()) > 300


def text_of(raw):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("&", " and ")).strip("-")


def unpack(z):
    """a chart line: a first day, the days between points, the values"""
    from datetime import date, timedelta
    d, out = date.fromisoformat(z["s"]), []
    for g, v in zip(z["d"], z["v"]):
        d += timedelta(days=g)
        out.append((d, v))
    return out


def test_hybrid_and_debt_charts_land_on_the_engines_three_year_figures():
    from datetime import date, timedelta
    F, seen, kinds, D = funds(), 0, set(), DIST / "data" / "fund"
    last = max(str(f["nav_date"])[:10] for f in F.values() if f.get("nav_date"))
    at = lambda L, d: [v for t, v in L if t <= d][-1]
    for c, p in pages().items():
        f = F[c]
        if f["asset_class"] not in ("Hybrid", "Debt") or f.get("excess_3Y") is None or f["nav_date"][:10] < last:      # a price a day late ends on its own day
            continue
        fund, yard = (unpack(json.loads((D / n).read_text(encoding="utf-8"))["d"]) for n in (f"{c}.json", f"index-kind-{slug(f['category'])}.json"))
        z = date.fromisoformat(f["nav_date"][:10])
        a = z.replace(year=z.year - 3)
        a -= timedelta(days=max(0, a.weekday() - 4))      # the engine measures from a working day
        near = lambda L: sum(1 for t, _ in L if a <= t <= z)
        assert near(yard) > 100 and near(fund) > 100, (f["name"], "both lines day by day or week by week")
        g = lambda L: (at(L, z) / at(L, a)) ** (1 / 3) - 1
        assert abs(g(fund) - f["ret_3Y"]) < .0002, (f["name"], g(fund), f["ret_3Y"])
        assert abs(g(yard) - (f["ret_3Y"] - f["excess_3Y"])) < .0002, (f["name"], g(yard))
        seen, kinds = seen + 1, kinds | {f["category"]}
    assert seen > 380 and len(kinds) >= 22


def test_the_heading_is_the_tables_three_year_figure():
    F, seen = funds(), 0
    for c, p in pages().items():
        t, f = text(p), F[c]
        m = re.search(r"₹10 lakh put in three years ago is now ₹([\d.]+) lakh", t)
        if m and f.get("ret_3Y") is not None:
            assert abs(float(m[1]) - 10 * (1 + f["ret_3Y"]) ** 3) < .0501, f["name"]
            seen += 1
    assert seen > 700


def test_the_words_beside_a_letter_are_the_keys():
    from sections.funds import KEY
    F, hub, held = funds(), text(DIST / "mutual-funds" / "index.html"), 0
    want = {"A+": "Among the leaders", "A": "Ahead of most", "B": "In the middle", "C": "Behind most"}
    assert all(KEY[t] in hub and KEY[t].startswith(w) for t, w in want.items())
    for c, p in pages().items():
        raw, t = p.read_text(encoding="utf-8"), F[c].get("tier")
        m = re.search(r'<p class="fd-st">(.*?)</p>', raw)
        if t not in RATED:
            assert not m, p
        elif "Held at B" in m[1]:
            assert t == "B" and ("held at B" in text(p) or "one letter lower" in text(p).lower()), p
            held += 1
        else:
            assert m[1].startswith(want[t]) or "Too few of its kind" in m[1], (p, m[1])
            assert t == "C" or "It is held at B" not in raw, p
    assert held


def test_a_letter_that_moved_gives_only_reasons_that_moved_with_it():
    rung = ["bottom tenth", "bottom quarter", "lower half", "upper half", "top quarter", "top tenth"]
    n = 0
    for p in pages().values():
        for a, b, why in re.findall(r"<td[^>]*>(A\+|A|B|C) to (A\+|A|B|C)</td>.*?<td[^>]*>([^<]*)</td></tr>", p.read_text(encoding="utf-8")):
            up = RATED.index(b) < RATED.index(a)
            for x, y in re.findall(r"moved from the (.+?) to the (.+?) of the group", why):
                assert (rung.index(y) > rung.index(x)) == up, (p, a, b, why)
            assert not re.search(" slipped within " if up else " rose within ", why), (p, a, b, why)
            assert ("moved ahead of it" if up else "fell behind it") not in why, (p, a, b, why)
            n += 1
    assert n > 1000


def test_an_age_is_an_age_only_where_the_launch_date_agrees():
    import csv
    from datetime import datetime
    day = {}
    for r in csv.DictReader(open(ROOT / "data" / "raw" / "SchemeData.csv", encoding="utf-8", errors="replace")):
        try:
            day[r["Code"]] = datetime.strptime(r["Launch Date"].strip(), "%d-%b-%Y")
        except ValueError:
            pass
    F, since = funds(), 0
    for c, p in pages().items():
        t = text(p)
        if m := re.search(r"fund from [^,]+(?:, [^,]+)?, (\d+) years? old", t):
            real = (datetime.fromisoformat(F[c]["nav_date"][:10]) - day[c]).days / 365.25
            assert abs(real - int(m[1])) < 1.6, (F[c]["name"], real)
        since += "prices since " in t
    assert since > 200


def test_every_unrated_fund_shows_its_mark():
    """an early letter exactly where the data has one, never as a full letter; and no page left without a mark or a reason"""
    F = funds()
    for c, p in pages().items():
        f, raw = F[c], p.read_text(encoding="utf-8")
        got = re.search(r'fd-early g-[abc]"><span class="vh">Early rating </span>([ABC])</p>', raw)
        assert (got.group(1) if got else None) == (f.get("early_tier") if f.get("tier") not in RATED else None), f["name"]
        if got:
            assert "First full rating due" in raw and "How far to trust it" in raw, f["name"]
        elif f.get("tier") not in RATED:
            assert re.search(r'class="fd-no">(New|Early\. No view yet|Not rated( yet)?)</p>', raw) and "<dt>Why not</dt>" in raw, f["name"]


def test_every_released_address_is_a_real_page_open_to_google():
    rel = json.loads((ROOT / "site" / "index_release.json").read_text(encoding="utf-8"))["pages"]
    sm = (DIST / "sitemap.xml").read_text(encoding="utf-8")
    kinds = {f"/mutual-funds/{p.parent.name}/" for p in (DIST / "mutual-funds").glob("*/index.html")}
    assert not [u for u in rel if not (DIST / u.strip("/") / "index.html").exists()]
    assert not [u for u in [*rel, *kinds] if f"{u}</loc>" not in sm]
    assert sum(u.startswith("/pms/") for u in rel) > 200 and sum(u.count("/") == 4 for u in rel) > 900


def test_an_old_address_redirects_only_when_its_subject_has_a_page():
    import build_site as B
    rules = [x.split()[0] for x in (DIST / "_redirects").read_text(encoding="utf-8").splitlines()]
    assert not [a for a in rules if a.startswith(B.LET_GO)]
    assert "/mutual-funds/flexi-cap/parag-parikh-flexi-cap-fund-direct/" in rules
    assert not [a for a in B.LET_GO if (DIST / a.strip("/") / "index.html").exists()]
