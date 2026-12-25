"""The home page (site/home_page.py): every figure is read from the data at build time (and its line drops when the data
is missing), the sample review's arithmetic and tax are right, the header carries nothing under the logo, and the copy
keeps to the owner's rules."""
import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
import home_page as HP  # noqa: E402
from rebalance.config import TAX, TAX_CHECKED  # noqa: E402

LOGIN = "https://login.example/"
B = SimpleNamespace(e=lambda s: html.escape(str(s), quote=True), CLIENT_LOGIN=LOGIN,
                    ORG={"name": "Aeterna Wealth Private Limited", "arn": "ARN-317889", "phone": "+91-00000-00000", "email": "a@example.com",
                         "street": "1 Example Road", "city": "New Delhi", "pin": "110000"},
                    wa_link=lambda t: "https://wa.me/910000000000?text=x")
GROUPS = {"Flexi Cap": 37, "Large Cap": 30, "Mid Cap": 29, "Small Cap": 26, "Corporate Bond": 21}
META = {"as_of": "2026-12-24", "n_funds": 0, "holdings_month": "2026-11", "holdings_coverage": {"schemes": 1418, "with_holdings": 954}}
REV = ("# Ratings revision, 16 December 2026\n\nEquity funds, Regular plans.\n\n"
       "**Summary.** 587 rated funds; 72 moved up a rating, 62 moved down, 99 kept their rating but moved 3+ places.\n")


def universe(groups=GROUPS, houses=7):
    fs, code = [], 0
    for g, n in groups.items():
        for i in range(n):
            code += 1
            for plan in ("Regular", "Direct"):
                fs.append({"code": code * 10 + (plan == "Direct"), "name": f"Fund {code}", "peer_group": g, "category": g, "plan_type": plan,
                           "tier": "B", "amc": f"House {code % houses}"})
    fs += [{"code": 9000 + i, "name": f"New {i}", "peer_group": "Flexi Cap", "category": "Flexi Cap", "plan_type": "Regular", "tier": "Unrated",
            "amc": "House 0"} for i in range(5)]
    return fs


def render(funds=None, meta=META, rev=REV, repo="/nonexistent"):
    """repo: a folder with no git history, so the month's first revision rests on the schedule (as in the deploy's shallow checkout)"""
    fs = universe() if funds is None else funds
    return HP.render(B, fs, dict(meta, n_funds=len(fs)) if meta else meta, rev, repo=repo)


def text_of(*parts):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<svg.*?</svg>", "", " ".join(parts), flags=re.S))))


# ---------------------------------------------------------------- figures read at build time
def test_every_figure_is_read_from_the_data():
    fs = universe()
    p = render(fs)
    fg, t = p["figures"], text_of(p["view"])
    assert (fg["n_plans"], fg["n_amc"]) == (len(fs), 7) and fg["as_of"] == "2026-12-24"
    assert (fg["rev_date"], fg["rev_n"], fg["rev_up"], fg["rev_down"]) == ("2026-12-16", 587, 72, 62)
    assert (fg["n_port"], fg["port_month"], fg["first_rev"], fg["next_rev"]) == (954, "November", "2026-12-11", "2027-01-11")
    assert f"24 December 2026 Prices and returns for {len(fs):,} fund plans from 7 fund houses, as on every working day." in t
    assert ("16 December 2026 Ratings revised again, for portfolios that arrived late: 954 read for November. Of 587 rated funds that invest in "
            "shares, 72 moved up a rating and 62 moved down, each with its reason.") in t
    assert "11 December 2026 Ratings revised, after fund houses published their November portfolios." in t
    assert "The next revision is on 11 January 2027." in t
    assert t.index("24 December 2026 Prices") < t.index("16 December 2026 Ratings") < t.index("11 December 2026 Ratings")   # newest first
    for name, tier, rank, group in (("Flexi Cap Fund 1", "A+", "3rd", "Flexi Cap"), ("Large Cap Fund 2", "C", "24th", "Large Cap"),
                                    ("Mid Cap Fund 2", "B", "13th", "Mid Cap"), ("Corporate Bond Fund 1", "A", "4th", "Corporate Bond")):
        assert re.search(rf"{name}.*?{re.escape(tier)} {rank} of {GROUPS[group]}\b", t), name


def test_group_sizes_come_from_rated_regular_plans():
    fs = universe()
    assert HP.peer_sizes(fs) == GROUPS                                  # Direct and unrated plans are not counted
    big = render(universe(dict(GROUPS, **{"Flexi Cap": 52})))
    assert "3rd of 52" in text_of(big["view"])


def test_a_rank_always_agrees_with_its_rating():
    """The rank written for the sample is kept only where the rating allows it in the real group; else the nearest that does."""
    for n in range(1, 80):
        for tier, want in (("A+", 3), ("A", 6), ("B", 13), ("C", 24)):
            r = HP.sample_rank(tier, want, n)
            if r is None:
                assert not HP.band(tier, n)
                continue
            share = r / n
            assert {"A+": share <= .10, "A": .10 < share <= .30, "B": .30 < share < .70, "C": share >= .70}[tier], (tier, r, n)
    assert HP.sample_rank("A+", 3, 37) == 3 and HP.sample_rank("A+", 3, 22) == 2 and HP.sample_rank("A+", 3, 8) is None
    assert HP.sample_rank("C", 24, 30) == 24 and HP.sample_rank("C", 24, 20) == 20 and HP.sample_rank("A", 6, None) is None
    small = text_of(render(universe(dict(GROUPS, **{"Flexi Cap": 8})))["view"])       # too small a group for an A+: the rating stands alone
    assert re.search(r"Flexi Cap Fund 1 ₹38,40,000 A\+ Add", small)


@pytest.mark.parametrize("meta, rev, gone, kept", [
    (None, REV, ("Prices and returns", "The next revision", "Ratings revised"), ("A rating is a track record, not a forecast.",)),   # no data date: nothing can be dated
    (META, "", ("Ratings revised", "moved up"), ("Prices and returns", "The next revision is on 11 January 2027.")),
    (META, "# Ratings revision, 17 November 2026\n\n**Summary.** 577 rated funds; 74 moved up a rating, 86 moved down.\n",
     ("17 November", "577", "November portfolios"), ("Prices and returns",)),                                                         # a stale report: not quoted
    (dict(META, holdings_month="2026-10"), REV, ("954", "October", "November portfolios", "for November"), ("16 December 2026 Ratings revised again, for portfolios that arrived late.",
                                                                               "Ratings revised, after fund houses published their monthly portfolios.")),
    (dict(META, holdings_coverage={}), REV, ("954", "None"), ("Ratings revised again, for portfolios that arrived late.", "587 rated funds")),
    (META, "# Ratings revision, 16 December 2026\n", ("moved up", "rated funds that"), ("16 December 2026 Ratings revised again",)),
    (META, REV.replace("16 December", "11 December"), ("revised again", "arrived late"),
     ("11 December 2026 Ratings revised, after fund houses published their November portfolios: 954 read. Of 587 rated funds",)),
])
def test_a_missing_or_stale_source_drops_its_line(meta, rev, gone, kept):
    p = render(meta=meta, rev=rev)
    t = text_of(p["view"], p["top"], p["bottom"])
    for g in gone:
        assert g not in t, g
    for k in kept:
        assert k in t, k
    assert not re.search(r"\bnan\b|undefined|\bNone\b|\bnull\b|\{|\}", t)


def test_with_no_data_at_all_the_section_goes_and_the_page_stands():
    p = HP.render(B, [], None, "", repo="/nonexistent")
    t = text_of(p["view"])
    assert "What we measured this month" not in t and "hx-work" not in p["view"]
    assert "Nothing you hold changes without a reason." in t and "₹2,95,20,000" in t
    assert not re.search(r"\bnan\b|undefined|\bNone\b| of 0\b", t)
    assert "A+ Add" in t          # no group sizes: ratings without ranks


def test_revision_report_and_dates():
    assert HP.revision(REV) == (date(2026, 12, 16), 587, 72, 62)
    assert HP.revision("") == (None, None, None, None) and HP.revision("# Ratings revision, soon\n")[0] is None
    assert HP.next_revision(date(2026, 12, 24)) == date(2027, 1, 11) and HP.next_revision(date(2026, 12, 11)) == date(2026, 12, 16)
    assert HP.next_revision(date(2026, 12, 10)) == date(2026, 12, 11) and HP.next_revision(date(2026, 12, 16)) == date(2027, 1, 11)
    assert HP.earlier_revision(date(2026, 12, 11), "/nonexistent") is None            # the 11th is the month's first revision
    assert HP.earlier_revision(date(2026, 12, 16), "/nonexistent") == date(2026, 12, 11)
    assert HP.earlier_revision(None) is None


def test_first_revision_is_checked_against_the_history_when_there_is_one(tmp_path):
    """A full history without the run's commit means the revision on the 11th did not happen: its line is left out."""
    import subprocess
    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *a],
                       check=True, capture_output=True)
    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "Daily NAV refresh 2026-12-10")
    assert HP.earlier_revision(date(2026, 12, 16), tmp_path) is None
    git("commit", "-q", "--allow-empty", "-m", "Monthly ratings 2026-12-11")
    assert HP.earlier_revision(date(2026, 12, 16), tmp_path) == date(2026, 12, 11)


# ---------------------------------------------------------------- the sample review and its tax
def test_sample_review_adds_up():
    s = HP.sample(GROUPS)
    assert s["total"] == sum(x[1] for x in HP.MF) + sum(v for g in HP.OTHER for _, v in g[3]) == 29_520_000
    assert (s["mf_total"], s["n"]) == (13_420_000, 11)
    assert [r["mark"] for r in s["rows"]].count("Review") == 1 and [r["mark"] for r in s["rows"]].count("Add") == 1
    t = text_of(render()["view"])
    assert "You hold ₹2.95 crore in eleven investments. Ten stay as they are. One fund is rated C" in t
    assert "Mutual funds ₹1,34,20,000 Seven funds" in t and "Everything ₹2,95,20,000" in t
    assert "Bonds ₹35,00,000" in t and "PMS ₹62,00,000" in t and "AIF ₹64,00,000" in t
    assert "Nine more are kept or held as they are. Show all eleven" in t
    assert "This is a sample: the family is made up and the funds are unnamed." in t
    view = render()["view"]
    assert view.count('<tr class="hx-k">') == 9 and view.count('<tr class="hx-chg">') == 2     # a phone shows the two rows where something happens
    assert not re.search(r"We do not rate (bonds|AIFs)</td><td class=\"hx-do\"><(?!span class=\"hx-mk\">Held)", view)   # unrated holdings carry no instruction


def test_tax_example_is_right_under_current_law():
    t = TAX["equity"]
    assert (t["stcg"], t["ltcg"], t["ltcg_exempt"], t["lt_days"], TAX["cess"]) == (0.20, 0.125, 125_000, 365, 0.04)   # tax year 2026-27
    tx = HP.tax_example()
    assert tx["a_st"] == 70_000 * 0.20 == 14_000 and tx["a_lt"] == (140_000 - 125_000) * 0.125 == 1_875
    assert tx["a"] == 15_875 and tx["b"] == (210_000 - 125_000) * 0.125 == 10_625 and tx["c"] == 0 and tx["saving"] == 15_875
    assert tx["c_now"] <= 125_000 and tx["c_next"] <= 125_000 and tx["c_now"] + tx["c_next"] == 210_000 == tx["gain"]
    assert tx["lt_from"].isoformat() == "2027-03-13"       # purchased 12 Mar 2026: held more than 12 months from 13 Mar 2027
    assert tx["checked"] == TAX_CHECKED
    p = text_of(render()["view"])
    for figure in ("Same fund, same money, ₹15,875 less tax.", "₹15,875", "₹10,625", "₹6,00,000 out of Large Cap Fund 2", "Of its ₹2,10,000 of gain",
                   "₹70,000 of the gain is under a year old and taxed at 20%", "₹15,000 is above the yearly tax-free ₹1,25,000 and taxed at 12.5%",
                   "All of it on 13 March 2027", "₹85,000 is above the tax-free amount and taxed at 12.5%",
                   "₹1,25,000 of gain before the tax year ends and ₹85,000 after it", "purchased on 12 March 2026",
                   "13 to 31 March 2027 Redeem the part of Large Cap Fund 2 that carries ₹1,25,000 of gain. Tax ₹0",
                   "a 4% charge added to income tax", f"Rates as last checked on {HP.long_date(TAX_CHECKED)}."):
        assert figure in p, figure


def test_tax_strip_places_each_date():
    assert HP.strip_pos(date(2026, 12, 1)) == 0 and HP.strip_pos(date(2026, 12, 25)) == 15.5
    assert HP.strip_pos(date(2027, 3, 13)) == 67.7 and 79 < HP.strip_pos(date(2027, 3, 31)) < 80 < HP.strip_pos(date(2027, 4, 1)) + 0.1
    view = render()["view"]
    assert 'class="hx-dot" style="left:15.5%"' in view and 'class="hx-seg" style="left:67.7%;width:11.2%"' in view


# ---------------------------------------------------------------- header, links, copy
def test_header_has_one_line_and_nothing_under_the_logo():
    top = render()["top"]
    head = re.search(r'<header class="hx-head">(.*?)</header>', top, re.S).group(1)
    assert [t for t in re.findall(r'<nav class="hx-nav"[^>]*>(.*?)</nav>', head, re.S)[0].replace("</a>", "|").split("|") if t] == [
        '<a href="/mutual-funds/">Fund records', '<a href="/income-tax/">Tax', '<a href="/learn/">Guides', '<a href="/about/">About']
    assert f'href="{LOGIN}">Client login</a>' in head and head.count("Ask for a review") == 2 and "data-hx-theme" in head
    t = text_of(top)
    assert t.split() == "Skip to the page Aeterna Wealth Fund records Tax Guides About Client login Ask for a review Menu Fund records Tax Guides About Ask for a review Light or dark".split()
    for gone in ("ARN", "AMFI", "Distributor", "registered", "Investments for families", "research we publish", "Private Limited"):
        assert gone not in top, gone
    assert "regstrip" not in top and not re.search(r"<p[ >]|<small|<br", top)


def test_links_are_real_direct_pages():
    p = render()
    hrefs = set(re.findall(r'href="([^"]+)"', p["top"] + p["view"] + p["bottom"]))
    internal = {h for h in hrefs if h.startswith("/")}
    assert internal == {"/", "/mutual-funds/", "/income-tax/", "/learn/", "/about/", "/method/", "/ratings-update/", "/disclosures/", "/grievances/", "/privacy/"}
    assert not any("#" in h and not h.startswith("#hx-") for h in hrefs)
    assert not any(x in h for h in hrefs for x in ("/portfolio-check", "/plan/", "/sample", "aeternawealth.com/"))
    outside = {h for h in hrefs if h.startswith("http")}
    assert outside == {LOGIN, "https://wa.me/910000000000?text=x", HP.AMFI_REGISTER}
    dist = ROOT / "site" / "dist"
    if (dist / "index.html").exists() and (dist / "_redirects").exists():
        red = {ln.split()[0] for ln in (dist / "_redirects").read_text().splitlines() if ln.split()}
        for h in internal - {"/"}:
            assert (dist / h.strip("/") / "index.html").exists() and h not in red and h.rstrip("/") not in red, h


def test_copy_rules_and_no_placeholders():
    p = render()
    t = text_of(p["top"], p["view"], p["bottom"]) + " " + json.dumps(p["faq_ld"], ensure_ascii=False)
    banned = (r"\bbest\b|\bbuy(s|ing)?\b|\bbought\b|No\. ?1\b|top-rated|\bsell(s|ing)?\b|\bsold\b|advis[eo]r|\badvice\b|advisory|consultant|independent|"
              r"\bIFA\b|wealth manage|family office|chartered|accountant|\bCA\b|cheaper|costs? less|low(er)?[- ]cost|"
              r"\bsign(ed|s|ature)?\b|\bseal(ed)?\b|guarantee|index funds?|Direct plans?")
    m = re.search(banned, t, re.I)
    assert not m, m.group(0)
    assert not re.search(r"\bI\b|\bI’|\b[Mm]y\b|\bme\b|\bhe\b|\bshe\b|Harshit|Shantnu|co-founder", t), "the firm speaks as 'we' and names no one"
    assert not re.search(r"\[[A-Z][A-Za-z ]+\]|\bnan\b|undefined|\bNone\b|\bnull\b", t), "a placeholder is left on the page"
    assert " · " not in t and "→" not in t and " — " not in t
    assert t.count("A rating is a track record, not a forecast.") == 3          # in the review, under the month's work, in the footer
    assert "AMFI-registered Mutual Fund Distributor, ARN-317889" in t
    assert "earns commission from fund houses on Regular plans, included in the expense ratio" in t
    assert "you pay us no separate fee" in t and "Mutual fund investments are subject to market risks" in t
    assert "we tell you how we are paid before you invest" in t
    funds_named = set(re.findall(r"\b[A-Z][A-Za-z]+(?: [A-Z][a-z]+)* (?:Fund|bond|strategy|fund) \d\b", t))
    assert funds_named and all(re.search(r" \d$", n) for n in funds_named)        # sample holdings are numbered, never a real scheme
    assert not re.search(r"HDFC|ICICI|SBI|Nippon|Axis|Kotak|Parag|Quant\b|Motilal", t)


def test_one_question_is_printed_and_marked_up():
    p = render()
    q = p["faq_ld"]["mainEntity"]
    assert len(q) == 1 and q[0]["name"] == "Do we have to move our investments to you?"
    assert q[0]["name"] in text_of(p["view"]) and q[0]["acceptedAnswer"]["text"] in text_of(p["view"])       # structured data only for what is shown


def test_formatting():
    assert HP.inr(140000) == "₹1,40,000" and HP.inr(15875) == "₹15,875" and HP.inr(0) == "₹0" and HP.inr(29_520_000) == "₹2,95,20,000"
    assert HP.crore(29_520_000) == "₹2.95 crore" and HP.crore(30_000_000) == "₹3 crore"
    assert [HP.ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21, 22, 23, 24)] == ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "23rd", "24th"]
    assert HP.long_date(date(2027, 1, 11)) == "11 January 2027" and HP.pct(0.125) == "12.5%" and HP.pct(0.2) == "20%"


# ---------------------------------------------------------------- the built page
def test_built_page_matches_the_data():
    """With a built site: the home page says what funds.json, meta.json and the revision report say, keeps what search
    needs in its head, and serves its own fonts."""
    dist, data = ROOT / "site" / "dist", ROOT / "site" / "data"
    if not (dist / "index.html").exists() or not (data / "funds.json").exists():
        pytest.skip("no built site")
    page = (dist / "index.html").read_text(encoding="utf-8")
    if 'class="hx-head"' not in page:
        pytest.skip("the built home page predates this design")
    funds, meta = json.loads((data / "funds.json").read_text()), json.loads((data / "meta.json").read_text())
    body = page[page.index('<div class="hx hx-top">'):]
    t = text_of(body[:body.index("<!-- RATINGS -->")])
    as_of = date.fromisoformat(meta["as_of"][:10])
    if f"{HP.long_date(as_of)} Prices and returns" not in t:
        pytest.skip("site/dist was built from other data")
    assert f"Prices and returns for {len(funds):,} fund plans from {len({f['amc'] for f in funds if f.get('amc')})} fund houses" in t
    for r in HP.sample(HP.peer_sizes(funds))["rows"]:
        if r["rank"]:
            assert f"{r['tier']} {HP.ordinal(r['rank'])} of {r['of']}" in t, r["name"]
    head = page[:page.index("</head>")]
    assert '<link rel="canonical" href="https://aeternawealth.com/">' in head and 'property="og:title"' in head and "<title>Aeterna Wealth" in head
    assert '"publishingPrinciples"' in head and '"FAQPage"' in head and '"WebSite"' in head and "ARN-317889" in page
    desc = re.search(r'<meta name="description" content="([^"]*)"', head).group(1)
    assert 60 < len(desc) <= 158 and not re.search(r"chartered|accountant|advis|\bbest\b", desc, re.I)
    assert not re.search(r'(?:src|href)="https?://(?!aeternawealth\.com|onedigital\.centricity\.co\.in|wa\.me|www\.amfiindia\.com|schema\.org)[^"]+\.(?:css|js|woff2?)', page)
    for n in re.findall(r"url\(/fonts/([^)]+)\)", page):
        assert (dist / "fonts" / n).exists(), n
    assert (dist / "fonts" / "OFL-STIXTwoText.txt").exists() and (dist / "fonts" / "OFL-LibreFranklin.txt").exists()
    top = page[page.index('<header class="hx-head">'):page.index("</header>", page.index('<header class="hx-head">'))]
    assert "ARN" not in top and "Distributor" not in top and "Client login" in top
