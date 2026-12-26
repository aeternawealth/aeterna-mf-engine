"""Tests for the family page: sums, net worth, reach, nominees, what changed, the same holding seen twice, masking, the locks.
Every person, fund and number here is made up. Run: python -m pytest tests/test_family.py -q"""
import copy
import io
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from family import findings as F, lock as K, lookthrough as L, model as M, money as R, render as V, statements as S  # noqa: E402
from family.book import SampleBook  # noqa: E402

SAMPLE = ROOT / "family" / "sample"
D = date


@pytest.fixture(scope="module")
def fam():
    return S.load(SAMPLE, book=SampleBook())


def folder(tmp_path, sheet="", people="people: [{name: Meera, birth_year: 1974}, {name: Arvind, birth_year: 1971}]", extra=""):
    (tmp_path / "family.yaml").write_text(f"prepared_on: 2027-01-04\n{people}\n{extra}", encoding="utf-8")
    if sheet:
        (tmp_path / "other.csv").write_text("owner,kind,name,value,as_of,invested,rate,matures,next_date,next_amount,nominee,where,ref\n" + sheet, encoding="utf-8")
    return S.load(tmp_path, book=SampleBook())


# ------------------------------------------------------------------ return on the money put in
def test_xirr_known_answers():
    assert R.xirr([(D(2024, 1, 1), -100), (D(2024, 12, 31), 110)]) == R.Return(pytest.approx(.10), True)      # 365 days
    # 100 a year ago and 100 two years ago worth 231: 100 x 1.1^2 + 100 x 1.1 = 121 + 110
    r = R.xirr([(D(2022, 1, 1), -100), (D(2023, 1, 1), -100), (D(2024, 1, 1), 231)])
    assert r.rate == pytest.approx(.10, abs=1e-9) and r.yearly
    assert R.xirr([(D(2020, 1, 1), -1000), (D(2024, 12, 30), 500)]).rate == pytest.approx(.5 ** (365 / 1825) - 1, abs=1e-6)


def test_xirr_agrees_with_plain_bisection():
    flows = [(D(2021 + k // 12, k % 12 + 1, 10), -5000 - 37 * k) for k in range(48)] + [(D(2023, 6, 3), 40_000), (D(2026, 12, 31), 310_000)]
    lo, want = -.5, 1.0
    for _ in range(200):                                                          # one sign change in the sum: money in, then money out
        mid = (lo + want) / 2
        lo, want = (mid, want) if sum(a * (1 + mid) ** ((D(2026, 12, 31) - d).days / 365) for d, a in flows) > 0 else (lo, mid)
    assert R.xirr(flows).rate == pytest.approx(want, abs=1e-8)


@pytest.mark.parametrize("flows", [
    [], [(D(2024, 1, 1), -100)],
    [(D(2020, 1, 1), -100), (D(2024, 1, 1), -50)],                       # no sign change
    [(D(2024, 1, 1), -100), (D(2024, 1, 1), 120)],                       # everything on one day
    [(D(2024, 1, 1), -100), (D(2024, 1, 1), 100), (D(2026, 1, 1), 5)],   # the same day cancels out; one flow is left
    [(D(2020, 1, 1), -100), (D(2021, 1, 1), 230), (D(2022, 1, 1), -132)],  # two answers, 10% and 20%: say neither
])
def test_xirr_says_nothing_when_there_is_no_single_answer(flows):
    assert R.xirr(flows).rate is None


def test_xirr_same_day_flows_are_netted_and_under_a_year_is_not_annualised():
    assert R.xirr([(D(2024, 1, 1), -150), (D(2024, 1, 1), 50), (D(2024, 12, 31), 110)]).rate == pytest.approx(.10)
    assert R.xirr([(D(2026, 7, 1), -100), (D(2026, 12, 31), 104)]) == R.Return(pytest.approx(.04), False)
    assert R.xirr([(D(1880, 1, 1), -1), (D(2026, 1, 1), 9000)]).rate == pytest.approx(9000 ** (365 / (D(2026, 1, 1) - D(1880, 1, 1)).days) - 1, abs=1e-6)


def test_a_return_needs_the_whole_record(tmp_path):
    raw = json.loads((SAMPLE / "meera_funds.json").read_text())

    def ret(change):
        d = copy.deepcopy(raw)
        d["folios"] = d["folios"][:1]
        change(d["folios"][0]["schemes"][0])
        (tmp_path / "s.json").write_text(json.dumps(d))
        p = M.Person("meera", "Meera")
        items, _ = S.read_statement(tmp_path / "s.json", p, [p], D(2027, 1, 4), SampleBook())
        return items[0].ret.rate
    assert ret(lambda s: None) == pytest.approx(.1589, abs=1e-3)
    assert ret(lambda s: s["transactions"].pop(0)) is None                       # units do not add up
    assert ret(lambda s: s["transactions"][3].update(amount=None)) is None       # a row with no amount
    assert ret(lambda s: s["transactions"][0].update(type="GIFT_IN")) is None    # nothing was paid for it


# ------------------------------------------------------------------ overlap and look-through
def test_overlap_by_hand():
    a = {"INEZ00101010": .5, "INEZ00201010": .3, "INEZ00301010": .2}
    b = {"INEZ00101010": .2, "INEZ00201010": .4, "INEZ00401010": .4}
    assert L.overlap(a, b) == (pytest.approx(.2 + .3), 2)
    assert L.overlap(a, a)[0] == pytest.approx(1) and L.overlap(a, {}) == (0, 0)
    assert L.company_key("INEZ00108019") is None and L.company_key("INF200K01222") is None       # a bond, a fund unit
    assert L.company_key("IN9Z00101018") == L.company_key("INEZ00101010")                         # two share classes, one company
    assert L.effective_number([25, 25, 25, 25]) == pytest.approx(4) and L.effective_number([]) is None


def test_overlap_agrees_with_the_rebalance_tool():
    from rebalance import data as RD
    w = RD.weights()
    f = RD.funds()
    keys = [k for k in f[(f.category == "Flexi Cap") & (f.plan_type == "Regular")].pair_key if k in w][:4]
    for a, b in zip(keys, keys[1:]):
        assert L.overlap(w[a].to_dict(), w[b].to_dict())[0] == pytest.approx(RD.overlap(a, b), abs=.02)      # theirs also counts the odd bond or trust


def test_company_exposure_by_hand(fam):
    """Company 1: 26,00,000 in shares, plus its weight in each fund times what the family has in that fund"""
    w, by_hand = fam.book.w, 0
    for i in fam.items:
        if i.kind == "fund" and i.fund["asset_class"] != "Debt" and i.category != "Balanced Advantage":
            by_hand += i.value * w[i.fund["pair_key"]].get("INEZ00101010", 0)
    c = F.see(fam).companies[0]
    assert c.name == "Company 1" and c.direct == 2_600_000 and c.funds == pytest.approx(by_hand) and by_hand > 100_000
    assert any("hedged" in why for _, _, why in F.see(fam).unseen)


# ------------------------------------------------------------------ sums, and unknown is never nought
def test_total_and_its_parts(fam):
    known = 1_420_000 + 380_000 + 900_000 + 520_000 + 1_160_000 + 700_000 + 1_000_000 + 360_000 + 400_000 + 550_000 + 250_000 + 2_600_000 \
        + 3_600_000 + 300_000 + 450_000 + 800_000 + 1_200_000 + 500_000 + 1_640_000 + 4_200_000 + 6_800_000 + 6_000_000
    assert fam.total == R.Figure(known, R.INCOMPLETE, 1)
    things, owed = 14_000_000 + 900_000, 3_200_000
    assert sum(f.value or 0 for f, _ in fam.by_reach().values()) == pytest.approx(known)
    assert sum(f.value or 0 for _, f, _ in fam.by_owner()) == pytest.approx(known + things) == pytest.approx(fam.owned.value)
    assert sum(f.value or 0 for f in fam.by_kind().values()) == pytest.approx(known + things + owed)
    assert fam.net == (known + things - owed, "at least") and fam.is_net_worth      # one policy has no value: the total is a floor
    assert sum(len(v) for _, _, v in fam.by_owner()) == len(fam.items) == 26


def test_unknown_is_shown_as_unknown(fam, tmp_path):
    assert R.add_up([(None, R.UNKNOWN)]) == R.Figure(None, R.UNKNOWN, 1) and R.words(R.Figure(None, R.UNKNOWN)) == "not known"
    assert R.add_up([(5, R.EXACT), (None, R.UNKNOWN)]).state == R.INCOMPLETE and R.add_up([(5, R.EXACT), (6, R.ESTIMATED)]).state == R.ESTIMATED
    assert not re.search(r"₹0(?![\d,])", V.fragment(fam))
    f = folder(tmp_path, "Meera,insurance,Policy 1,,,,,,,,,,\n")
    page = V.fragment(f)
    assert f.total.value is None and "not known" in page and not re.search(r"₹0(?![\d,])", page) and "nan" not in page.lower().split()
    assert any("value of Policy 1" in x for x in F.unseen(f))


def test_amounts_and_dates_as_people_write_them():
    assert S.read_amount("₹12,00,000") == (1_200_000, "exact") and S.read_amount("1.2 crore")[0] == 12_000_000
    assert S.read_amount("about 9 lakh") == (900_000, "estimated") and S.read_amount("") == (None, "unknown") and S.read_amount("0") == (0, "exact")
    assert S.read_date("3/4/2027") == S.read_date("3 Apr 2027") == D(2027, 4, 3)
    for bad in ("twelve", "12 dozen", "-5"):
        with pytest.raises(ValueError):
            S.read_amount(bad)
    assert R.inr(12345678.4) == "₹1,23,45,678" and R.inr(999) == "₹999" and R.inr(100000) == "₹1,00,000"


# ------------------------------------------------------------------ one holding, two files
def test_same_folio_in_two_statements_is_counted_once(fam):
    flexi = [i for i in fam.items if i.name == "Flexi Cap Fund 1"]
    assert [i.value for i in flexi] == [1_420_000, 380_000] and all(i.exact_lots for i in flexi)
    assert any("counted once" in n for n in fam.notes)


def test_joint_holding_in_both_statements(tmp_path):
    raw = json.loads((SAMPLE / "ishaan_funds.json").read_text())
    for n in ("a.json", "b.json"):
        (tmp_path / n).write_text(json.dumps(raw))
    f = folder(tmp_path, people="people: [{name: Meera, statements: [a.json]}, {name: Arvind, statements: [b.json]}]")
    assert len(f.items) == 1 and f.items[0].owners == ["meera", "arvind"] and f.total.value == 250_000
    assert [k for k, _, _ in f.by_owner()] == [("arvind", "meera")]


def test_sheet_duplicates(tmp_path):
    row = "fd,Deposit 1,500000,31 Dec 2026,,,1 Aug 2027,,,yes,,"
    f = folder(tmp_path, f"Meera,{row}778899\nArvind,{row}778899\n")
    assert f.total.value == 500_000 and f.items[0].owners == ["meera", "arvind"]
    f = folder(tmp_path, f"Meera,{row}\nArvind,{row}\n")                          # no number: both counted, and said
    assert f.total.value == 1_000_000 and any("counted both" in n for n in f.notes)


# ------------------------------------------------------------------ findings
def test_the_sample_shows_every_kind_of_finding(fam):
    fs = F.find(fam)
    assert {f.key for f in fs} == {"overdue", "nominee", "clash", "aif", "review", "company", "idle", "matures", "twice", "overlap", "gain", "stale", "will", "jobs"}
    assert [f.weight for f in fs] == sorted((f.weight for f in fs), reverse=True)
    assert all(f.why and f.do and "[[" in f.title or f.key == "overlap" for f in fs)
    idle = 3_900_000 - (6 * 150_000 + 2_000_000 + 120_000 - 400_000)            # Savitri’s 4,50,000 is hers: not idle family money
    assert F.idle(fam) == idle == 1_280_000


def test_nothing_is_invented(tmp_path):
    f = folder(tmp_path, "Meera,savings,Savings account 1,900000,31 Dec 2026,,,,,,yes,Bank 1,\n", extra="monthly_expenses: 150000\nloans: none\nhome: none")
    assert F.find(f) == [] and "Nothing needs doing." in V.fragment(f)
    f = folder(tmp_path, "Meera,savings,Savings account 1,90000000,31 Dec 2026,,,,,,yes,Bank 1,\n")     # expenses not known: cannot call it idle
    assert F.idle(f) is None and F.find(f) == [] and any("spends in a month" in x for x in F.unseen(f))
    assert "We cannot say yet." in V.fragment(f) and "Nothing needs doing" not in V.fragment(f)


def test_aif_instalment_not_covered(tmp_path):
    f = folder(tmp_path, "Meera,savings,Savings account 1,500000,31 Dec 2026,,,,,,yes,,\nArvind,aif,AIF 1,6000000,30 Nov 2026,,,1 Jan 2031,17 May 2027,2000000,yes,,\n")
    x = next(x for x in F.find(f) if x.key == "aif")
    assert "₹15,00,000 short" in x.why and x.weight > 90


def test_marks_are_the_rebalance_tools(fam):
    m = {i.name: F.marks(fam)[i.same_fund_key].word for i in fam.items if i.fund is not None}
    assert m["Flexi Cap Fund 1"] == "Keep" and m["Large Cap Fund 1"] == "Keep" and m["Large Cap Fund 2"] == "Review" and m["Hybrid Fund 1"] == "Keep"
    text = re.sub(r"<[^>]+>", " ", V.fragment(fam))
    assert set(m.values()) == {"Keep", "Review"} and not re.search(r"\bAdd\.|new money", text)       # a record, not a pitch


def test_gain_room(fam):
    p = {x.key: x for x in fam.people}
    assert fam.gain_room(p["meera"])["left"] == 85_000                             # told: 40,000 already taken
    assert fam.gain_room(p["ishaan"]) is None                                      # under 18
    assert fam.gain_room(p["savitri"])["used"] is None                             # her statement has no transactions
    # Arvind redeemed 1,50,000 of Mid Cap Fund 1 on 15 July 2026: first in, first out, units over a year old
    tx = json.loads((SAMPLE / "arvind_funds.json").read_text())["folios"][0]["schemes"][0]["transactions"]
    need, cost = 0, 0.0
    sale = next(t for t in tx if t["units"] < 0)
    need = -sale["units"]
    for t in tx:
        if t["units"] > 0 and need > 1e-9:
            u = min(need, t["units"])
            cost, need = cost + u * t["amount"] / t["units"], need - u
    assert p["arvind"].gains_seen == pytest.approx(-sale["units"] * sale["nav"] - cost, abs=1)


def test_age_and_relation():
    on = D(2027, 1, 4)
    assert M.Person("a", "A", "their son", 2010).minor(on) is True and M.Person("a", "A", "son").minor(on) is None
    assert M.Person("a", "A", "son", 2009).minor(on) is None                       # turns 18 this year: we cannot tell
    assert M.Person("a", "A", "son-in-law").minor(on) is False and M.Person("a", "A", "mother").minor(on) is False


def test_when_money_can_be_reached(fam):
    elss = [p for p in fam.parts() if p.item.name == "Tax Saver Fund 1"]
    assert {p.bucket for p in elss} == {"week", "date"} and sum(p.value for p in elss) == pytest.approx(360_000)
    assert next(p for p in elss if p.bucket == "date").on == D(2028, 3, 24)        # three calendar years from 24 March 2025
    assert len(fam.months) == 13 and fam.horizon == D(2027, 12, 31)
    where = {p.item.name: p.bucket for p in fam.parts()}
    assert where["Equity PMS 1"] == "weeks" and where["Private credit AIF 1"] == "date" and where["Savings policy 1"] == "cond"
    assert where["Fixed deposit 1"] == "cond" and where["Fixed deposit 2"] == "weeks" and "Gold jewellery" not in where
    usable, due, own = fam.usable()
    # savings, funds with no lock-in and shares, not Savitri's or Ishaan's, less the loan instalment of 5 January
    free = 3_900_000 + (7_640_000 - 550_000 - 250_000 - next(p.value for p in elss if p.bucket == "date")) + 2_600_000
    assert due == 45_000 and usable.value == pytest.approx(free - 45_000) and {p.name: f.value for p, f in own} == {"Savitri": 1_000_000, "Ishaan": 250_000}


# ------------------------------------------------------------------ errors and masking
def test_errors_are_listed_in_plain_english(tmp_path):
    with pytest.raises(S.FamilyError) as e:
        folder(tmp_path, "Rohan,fd,Deposit 1,5 dozen,31 Dec 2026,,,,,,maybe 12,,\nMeera,crypto,Coin 1,500,31 Dec 2026,,,,,,,,\nMeera,fd,Deposit 2,500,,,,,,,,,\nMeera,fd,Deposit 3,5,00,000,31 Dec 2026,,,,,,,,\n")
    t = str(e.value)
    for want in ("4 things to fix", "line 2 (Deposit 1)", "'Rohan' is not one of the people", "'5 dozen'", "line 2", "line 3", "'crypto'", "no as_of date", "line 5", "double quotes"):
        assert want in t, (want, t)
    with pytest.raises(S.FamilyError, match="no family.yaml"):
        S.load(tmp_path / "..", book=SampleBook())
    (tmp_path / "other.csv").unlink()
    (tmp_path / "papa.pdf").write_bytes(b"%PDF")
    with pytest.raises(S.FamilyError, match="does not say whose"):
        folder(tmp_path)


def test_pans_and_account_numbers_never_reach_the_page(tmp_path):
    raw = json.loads((SAMPLE / "ishaan_funds.json").read_text())
    raw["folios"][0]["PAN"] = "ABCDE1234F"
    raw["investor_info"].update(name="Meera ABCDE1234F", email="someone@example.com", mobile="9999988888", address="1 Some Road")
    (tmp_path / "a.json").write_text(json.dumps(raw))
    f = folder(tmp_path, 'Arvind,fd,Deposit abcde1234f,500000,31 Dec 2026,,,,,,no,"PAN ABCDE 1234 F, a/c 1234 5678 9012 3456, renewed 14-08-2026",55500011122233\n',
               people="people: [{name: Meera, statements: [a.json]}, {name: Arvind}]")
    out = V.page(f) + "".join(x.title + x.why + str(x.rows) for x in F.find(f))
    low = re.sub(r"base64,[A-Za-z0-9+/=]+", "", out).lower()
    for secret in ("abcde", "1234f", "9012", "50000112468", "55500011122233", "someone@", "99999", "some road"):
        assert secret not in low, secret
    assert "ending 3456" in out and "14-08-2026" in out and "ending 2468" in out


# ------------------------------------------------------------------ the page
WORDS = re.compile(r"\b(signed|signature|advis[eo]rs?|advice|advisory|consultants?|independent|financial plan|best|buy|buys|buying|bought|sell|sells|selling|sold|"
                   r"tax worksheet|index funds?)\b|[—·–]", re.I)


def test_words_and_layout_rules(fam):
    page = V.page(fam)
    text = re.sub(r"<(style|script).*?</\1>|<[^>]+>", " ", page, flags=re.S)
    assert not WORDS.search(text), WORDS.search(text)
    assert not re.search(r"\b(None|nan|undefined|\[\[|\]\])\b", text) and "[[" not in text and "text-transform" not in page
    refs = re.findall(r"""(?:src|href)=["']?([^"' >]+)|url\(([^)]{0,40})""", page)
    assert all((a or b).startswith(("data:", "tel:")) for a, b in refs) and "http://" not in page and "https://" not in page and page.count("tel:") >= 2
    assert "default-src 'none'" in page
    for i in fam.items:
        assert i.name in text
    src = " ".join(p.read_text(encoding="utf-8") for p in (ROOT / "family").glob("*.py"))
    assert "[[" in src                                                            # the marker is used, and never shown


def test_text_from_the_family_is_escaped(tmp_path):
    f = folder(tmp_path, "Meera,fd,<script>alert(1)</script>,500000,31 Dec 2026,,,1 Aug 2027,,,no,<img src=x onerror=alert(1)>,\n")
    page = V.fragment(f)
    assert "<script" not in page and "<img" not in page and "&lt;script&gt;" in page


def test_sample_fragment_for_the_website(fam):
    html, css = V.sample_fragment()
    assert html == V.fragment(fam, level=2) and "second made-up family" in html, "run: python run_family.py --sample"
    assert "<script" not in html and "<h1" not in html and "<html" not in html and "Nobody" not in html
    assert all(c.startswith("fp") for m in re.findall(r'class="?([^">]+)', html) for c in m.split())
    body = re.sub(r"/\*.*?\*/", "", re.sub(r"@page\{(?:[^{}]|\{[^}]*\})*\}", "", css), flags=re.S)
    for sel in re.findall(r"([^{}]+)\{", body):
        if not sel.strip().startswith("@"):
            assert all(s.strip().startswith(".fp") for s in sel.split(",")), sel
    # the website's build has only the standard library
    code = ("import sys;[sys.modules.__setitem__(m,None) for m in ('pandas','numpy','yaml','casparser','cryptography')];"
            "from family.render import sample_fragment;h,c=sample_fragment();print(len(h)>1000)")
    assert subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True).stdout.strip() == "True"


# ------------------------------------------------------------------ the lock
PASS = "tora mibu kesa lopi"


def test_locked_file_gives_nothing_away(fam):
    page = V.page(fam)
    a, b = K.lock(page, PASS), K.lock(page, PASS)
    assert a != b                                                                 # new salt and IV each time
    box = json.loads(re.search(r'id="box">(.*?)</script>', a, re.S).group(1))
    plain = a.replace(box["data"], "")
    names = {i.name for i in fam.items} | {p.name for p in fam.people} | {i.where for i in fam.items if len(i.where) > 6} | {f"{fam.total.value:.0f}", "₹", "Rao", "Flexi", "4.74", PASS, "2026"}
    for n in names:
        assert n not in plain, n
    assert box["rounds"] >= 600_000 and set(box) == {"v", "rounds", "salt", "iv", "data"}
    for typed in (PASS, "Tora-Mibu Kesa  lopi ", "toramibukesalopi", " TORA MIBU KESA LOPI"):
        assert K.unseal(box, typed) == page
    with pytest.raises(K.WrongPassphrase):
        K.unseal(box, PASS + "x")
    with pytest.raises(ValueError, match="too easy"):
        K.seal(page, "short")
    # the size does not follow the page's length closely
    assert len(K.seal("a" * 10, PASS)["data"]) == len(K.seal("a" * 9000, PASS)["data"])


def test_made_passphrases():
    ps = {K.make_passphrase() for _ in range(200)}
    # how many different passphrases there are, counted by word length: about 60 bits, and four words would not be enough
    from collections import Counter
    from math import log2
    sizes, ways = Counter(len(w) for w in K.word_list() if "-" not in w), {0: 1}
    for _ in range(K.WORDS):
        nxt = Counter()
        for a, n in ways.items():
            for b, k in sizes.items():
                nxt[a + b] += n * k
        ways = nxt
    bits = log2(sum(n for size, n in ways.items() if size + K.WORDS - 1 <= K.LONGEST))
    assert len(set(K.word_list())) == 7776 and 59.5 < bits < 60 and 4 * log2(7776) < 52
    assert len(ps) == 200 and all(len(p) <= K.LONGEST and len(p.split()) == K.WORDS and set(p.split()) <= set(K.word_list()) and K.weakness(p) is None for p in ps)


@pytest.mark.parametrize("weak", ["Aeterna@2026", "12345678901234567890", "aaaa bbbb cccc dddd", "river river river river", "meera arvind rao family", "abcdefghijklmnopqrst",
                                  "garden lamp river", "password one two three four five", "correct horse battery staple"])
def test_weak_passphrases_are_refused(weak):
    assert K.weakness(weak, ["Rao", "Meera", "Arvind"]) and K.weakness("garden lamp river stone", ["Rao"]) is None


def private(tmp_path):
    """a folder git ignores, as clients/ is"""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("clients/\n")
    out = tmp_path / "clients" / "rao"
    shutil.copytree(SAMPLE, out)
    return out


def test_what_we_send_is_locked(tmp_path, monkeypatch, capsys):
    import run_family
    out = private(tmp_path)
    monkeypatch.setattr("family.book.EngineBook", SampleBook)
    monkeypatch.setattr("getpass.getpass", lambda *_: "")
    monkeypatch.setattr("builtins.input", lambda *_: "y")
    seen = {}
    monkeypatch.setattr(K, "print_pdf", lambda page: seen.setdefault("page", page) and blank_pdf())
    assert run_family.main([str(out)]) == 0 and (out / "page_2026-12-24.html").stat().st_mode & 0o777 == 0o600
    assert run_family.main([str(out), "--lock"]) == 0
    said = capsys.readouterr().out
    pw = re.search(r"Passphrase: (.+)", said).group(1)
    made = {p.name for p in out.iterdir()} - {p.name for p in SAMPLE.iterdir()}
    assert made == {"locked_page_2026-12-24.html", "page_2026-12-24.pdf", "values_2026-12-24.json"}          # the unlocked copy is gone
    for n in made:
        raw = (out / n).read_bytes()
        assert (out / n).stat().st_mode & 0o777 == 0o600 and pw.encode() not in raw and K.tidy(pw).encode() not in raw
    page = K.unseal(json.loads(re.search(r'id="box">(.*?)</script>', (out / "locked_page_2026-12-24.html").read_text(encoding="utf-8"), re.S).group(1)), pw)
    assert "The Rao family" in page and "Lock again" in page and "that copy is not locked" in page and "The Rao family" in seen["page"]


def test_nothing_is_written_outside_a_private_folder(tmp_path, monkeypatch, capsys):
    import run_family
    monkeypatch.setattr("family.book.EngineBook", SampleBook)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    out = tmp_path / "docs" / "rao"
    shutil.copytree(SAMPLE, out)
    before = {p.name for p in out.iterdir()}
    for args in ([], ["--lock"]):
        assert run_family.main([str(out), *args]) == 1 and "not a private folder" in capsys.readouterr().err
    assert {p.name for p in out.iterdir()} == before


def blank_pdf():
    from pypdf import PdfWriter
    w, out = PdfWriter(), io.BytesIO()
    w.add_blank_page(200, 200)
    w.write(out)
    return out.getvalue()


def test_the_pdf_is_locked_and_short(fam):
    from pypdf import PdfReader
    try:
        raw = K.print_pdf(V.page(fam, paper=True))
    except K.NoBrowser as e:
        pytest.skip(str(e))
    locked = K.encrypt_pdf(raw, "Tora-mibu Kesa lopi")
    for secret in (b"Rao family", b"Meera", b"Flexi Cap", "Rao family".encode("utf-16-be")):
        assert secret not in locked
    r = PdfReader(io.BytesIO(locked))
    assert r.is_encrypted and r.decrypt("wrong words here now") == 0
    enc = r.trailer["/Encrypt"].get_object()
    assert enc["/V"] == 5 and enc["/R"] == 6 and enc["/CF"]["/StdCF"]["/CFM"] == "/AESV3"       # AES-256
    for typed in ("tora mibu kesa lopi", "toramibukesalopi"):
        r = PdfReader(io.BytesIO(locked))
        assert r.decrypt(typed) and len(r.pages) <= 9
    text = [" ".join(p.extract_text().split()) for p in r.pages]
    assert "4.74 crore" in text[0] and "If something happens to one of you" in text[-1] and "Page 1 of" in text[0]
    assert "What to do, in this order" in text[-1] and "If Savitri is not here" in text[-1]        # one sheet, to keep


BROWSER = """
const {chromium}=require('playwright');(async()=>{const [,,file,wrong,right]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:390,height:844}});
const out=[],bad=[];p.on('request',r=>{if(!/^(file|data):/.test(r.url()))out.push(r.url())});p.on('pageerror',e=>bad.push(''+e));p.on('console',m=>{if(m.type()==='error')bad.push(m.text())});
await p.goto('file://'+file);const before=await p.evaluate(()=>document.documentElement.outerHTML);
await p.fill('#p',wrong);await p.click('#b');await p.waitForFunction(()=>/does not open/.test(document.getElementById('msg').textContent),null,{timeout:60000});
const msg=await p.textContent('#msg');await p.fill('#p',right+' ');await p.click('#b');await p.waitForSelector('.fp',{timeout:60000});
const after=await p.evaluate(()=>({text:document.body.innerText,wide:document.documentElement.scrollWidth,font:document.fonts.check('16px Archivo'),n:document.querySelectorAll('.fp-f').length}));
console.log(JSON.stringify({leak:/Meera|Flexi/.test(before),msg,out,bad,...after}));await b.close()})().catch(e=>{console.error(e);process.exit(1)})
"""


def test_unlock_in_a_real_browser(fam, tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not here")
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    if not (Path(root) / "playwright").exists():
        pytest.skip("playwright for node is not here")
    (tmp_path / "p.html").write_text(K.lock(V.page(fam, locked=True), PASS), encoding="utf-8")
    (tmp_path / "t.js").write_text(BROWSER)
    import os
    r = subprocess.run([node, str(tmp_path / "t.js"), str(tmp_path / "p.html"), "tora mibu kesa lopo", "Tora-MIBU kesa lopi"], capture_output=True, text=True,
                       env={**os.environ, "NODE_PATH": root}, timeout=180)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert not d["leak"] and "does not open this page" in d["msg"] and d["out"] == [] and d["bad"] == []
    assert "₹4.74\u00a0crore" in d["text"] and d["n"] == 14 and d["wide"] <= 390 and d["font"]


# ------------------------------------------------------------------ what the first version got wrong. Each of these failed before
def statement(folios, start="01-Apr-2020", end="31-Dec-2026"):
    return {"cas_type": "DETAILED", "file_type": "CAMS", "statement_period": {"from": start, "to": end}, "investor_info": {"name": "Meera"}, "folios": folios}


ONE = json.loads((SAMPLE / "arvind_funds.json").read_text())["folios"][0]          # Mid Cap Fund 1, part redeemed in July 2026


def test_a_blank_gains_used_does_not_override_the_statement(tmp_path):
    import yaml

    import run_family
    blank = yaml.safe_load(run_family.EXAMPLE)
    assert all("gains_used" not in p for p in blank["people"])
    shown = S.load(SAMPLE, book=SampleBook()).person("arvind").gains_seen
    (tmp_path / "s.json").write_text(json.dumps(statement([ONE])))
    f = folder(tmp_path, people="people: [{name: Arvind, birth_year: 1971, statements: [s.json], gains_used: 0}]")
    assert f.gain_room(f.person("arvind"))["used"] == pytest.approx(shown) and shown > 80_000
    assert any("the statements show" in t for t in f.team)                          # and our team is told the two differ


def test_one_folio_in_two_files_is_one_holding_and_one_gain(tmp_path):
    a, b = copy.deepcopy(ONE), copy.deepcopy(ONE)
    b["schemes"][0].pop("isin", None)
    (tmp_path / "a.json").write_text(json.dumps(statement([a])))
    (tmp_path / "b.json").write_text(json.dumps(statement([b])))
    one = folder(tmp_path, people="people: [{name: Arvind, birth_year: 1971, statements: [a.json]}]")
    f = folder(tmp_path, people="people: [{name: Arvind, birth_year: 1971, statements: [a.json, b.json]}]")
    assert f.total.value == one.total.value == 1_160_000
    assert f.person("arvind").gains_seen == pytest.approx(one.person("arvind").gains_seen)
    # and the same folio typed into other.csv
    ref = ONE["folio"]
    f = folder(tmp_path, f"Arvind,fund,Mid Cap Fund 1,1160000,31 Dec 2026,,,,,,yes,,{ref}\n", people="people: [{name: Arvind, birth_year: 1971, statements: [a.json]}]")
    assert f.total.value == 1_160_000 and len(f.items) == 1
    with pytest.raises(S.FamilyError, match="cannot tell whether that is one holding"):
        folder(tmp_path, f"Arvind,fund,The mid cap one,1160000,31 Dec 2026,,,,,,yes,,{ref}\n", people="people: [{name: Arvind, birth_year: 1971, statements: [a.json]}]")


def test_a_statement_must_cover_the_year_to_speak_for_it(tmp_path):
    for start, end, known in (("01-Apr-2026", "31-Dec-2026", True), ("01-Jul-2026", "31-Dec-2026", False), ("01-Apr-2020", "30-Sep-2026", False)):
        (tmp_path / "s.json").write_text(json.dumps(statement([ONE], start, end)))
        f = folder(tmp_path, people="people: [{name: Arvind, birth_year: 1971, statements: [s.json]}]")
        assert (f.gain_room(f.person("arvind"))["used"] is not None) is known, start
        if not known:
            assert any("does not cover it" in x for x in F.unseen(f)) and not any(x.key == "gain" and "[[" in x.title for x in F.find(f))


def test_savings_are_not_idle_when_a_goal_is_near(fam):
    x = next(x for x in F.find(fam) if x.key == "idle")
    assert "College fees of ₹25,00,000 come in July 2028" in x.title and "suits the time left" in x.do


def test_unknown_parts_are_never_nought(tmp_path):
    f = folder(tmp_path, "Meera,insurance,Policy 1,,,,,,,,yes,,\nMeera,ppf,PPF 1,500000,31 Mar 2026,,,,,,yes,,\n")
    page = V.fragment(f)
    for part in ("Early, at a cost</span><em>", 'fp-st">Meera</span><em>'):              # the step and the person, not only the total
        assert part + "at least ₹5,00,000" in page
    assert "at least ₹5,00,000" in page and "not known" in page and not re.search(r"₹0(?![\d,.])", page)


def test_low_ready_money_is_said(tmp_path):
    f = folder(tmp_path, "Meera,savings,Savings account 1,300000,31 Dec 2026,,,,,,yes,,\n", extra="monthly_expenses: 150000")
    x = next(x for x in F.find(f) if x.key == "ready")
    assert "about two months" in x.title and "₹9,00,000" in x.why


def test_loans_come_off_and_have_their_own_kind(tmp_path):
    f = folder(tmp_path, "Meera,savings,Savings account 1,9000000,31 Dec 2026,,,,,,yes,,\nMeera,home loan,Home loan 1,4000000,31 Dec 2026,,8.5,,5 Jan 2027,40000,,,\n", extra="home: none")
    assert f.net == (5_000_000, "exact") and f.is_net_worth and "less ₹40,00,000" in re.sub(r"<[^>]+>", "", V.fragment(f))
    f = folder(tmp_path, "Meera,savings,Savings account 1,9000000,31 Dec 2026,,,,,,yes,,\nMeera,loan,Car loan 1,,,,,,,,,,\n", extra="home: none")
    assert f.net == (9_000_000, "at most")
    f = folder(tmp_path, "Meera,savings,Savings account 1,9000000,31 Dec 2026,,,,,,yes,,\n")
    assert not f.is_net_worth and "Investments we have seen" in V.fragment(f) and "net worth" not in V.fragment(f).lower()
    for row in ("Meera,other,Car loan 1,500000,31 Dec 2026,,,,,,,,\n", "Meera,savings,Bank overdraft,500000,31 Dec 2026,,,,,,,,\n"):
        with pytest.raises(S.FamilyError, match="money you owe"):
            folder(tmp_path, row)


def test_units_from_before_2018_are_never_dropped_in_silence(tmp_path):
    fo = copy.deepcopy(next(x for x in json.loads((SAMPLE / "arvind_funds.json").read_text())["folios"] if x["schemes"][0]["scheme"].startswith("Large Cap")))
    fo["schemes"][0]["transactions"][0]["date"] = "2017-06-12"
    (tmp_path / "s.json").write_text(json.dumps(statement([fo], start="01-Apr-2015")))
    book = SampleBook()
    book.nav_2018 = lambda code: None
    (tmp_path / "family.yaml").write_text("prepared_on: 2027-01-04\npeople: [{name: Arvind, birth_year: 1971, statements: [s.json]}]\n")
    f = S.load(tmp_path, book=book)
    assert any("31 January 2018" in x for x in F.unseen(f)) and any("31 January 2018" in t for t in f.team)
    book.nav_2018 = lambda code: 60.0
    assert not any("31 January 2018" in x for x in F.unseen(S.load(tmp_path, book=book)))


def test_index_and_direct_plans_are_plain_facts(tmp_path, fam):
    i = copy.copy(next(i for i in fam.items if i.name == "Flexi Cap Fund 1"))
    j = copy.copy(i)
    j.fund = i.fund.copy()
    j.fund["plan_type"], j.fund["code"], j.ref = "Direct", 999, "777"
    f = M.Family("Rao", fam.on, fam.people, [i, j], book=fam.book)
    mk = F.marks(f)
    assert len(mk) == 1 and mk[i.same_fund_key].word == "Keep"                      # one fund, judged once
    x = next(x for x in F.find(f) if x.key == "twice")
    assert x.do == "We track both as one fund." and ". ." not in V.fragment(f)
    k = copy.copy(i)
    k.fund = i.fund.copy()
    k.fund["category"], k.fund["tier"] = "Index Fund", "A+"
    m = F.marks(M.Family("Rao", fam.on, fam.people, [k], book=fam.book))[k.same_fund_key]
    assert (m.word, m.line) == ("Keep", "We track it.")


def test_nominees(tmp_path):
    f = folder(tmp_path, "Ishaan,savings,Savings account 1,500000,31 Dec 2026,,,,,,no,,\nRao HUF,savings,Savings account 2,500000,31 Dec 2026,,,,,,no,,\n"
                         "Meera,savings,Savings account 3,500000,31 Dec 2026,,,,,,Not Registered,,\nMeera,savings,Savings account 4,500000,31 Dec 2026,,,,,,Late Raghav,,\n",
               people="people: [{name: Meera, birth_year: 1974, will: yes, will_to: Arvind}, {name: Ishaan, relation: son, birth_date: 2012-02-03}, {name: Rao HUF, relation: HUF}]")
    x = next(x for x in F.find(f) if x.key == "nominee")
    assert "₹5,00,000" in x.title and "One holding" in x.title and "Ishaan" not in str(x.rows) and "HUF" not in str(x.rows)
    assert "more papers" in x.why and "₹15,00,000" in x.why and "₹10,00,000" in x.why       # court papers only with the limits beside them
    assert next(x for x in F.find(f) if x.key == "clash").title.startswith("Savings account 4")
    assert "Under 18: none allowed" in V.fragment(f)
    assert S.statement_nominee(["Not Registered"]) == (False, "") and S.statement_nominee(["OPTED OUT"]) == (False, "") and S.statement_nominee([]) == (None, "")


def test_someone_who_has_died(tmp_path):
    f = folder(tmp_path, "Meera,savings,Savings account 1,500000,31 Dec 2026,,,,,,Arvind,,\n", people="people: [{name: Meera, birth_year: 1950, died: 2026-11-02}, {name: Arvind, birth_year: 1971}]")
    x = F.find(f)[0]
    assert x.key == "died" and "death certificate" in x.do and f.gain_room(f.person("meera")) is None
    assert not f.usable()[0].value and "If Meera is not here" not in V.fragment(f)


def test_the_day_a_child_turns_18():
    p = M.Person("i", "I", "son", born=D(2009, 1, 20))
    assert p.minor(D(2027, 1, 19)) is True and p.minor(D(2027, 1, 20)) is False
    f = M.Family("", D(2027, 1, 4), [p], [])
    assert any("turns 18" in t for _, _, t, _, _ in V.events(f))
    assert M.Person("a", "A", "their son", 2015).own_line and not M.Person("a", "A", "daughter-in-law").own_line and M.Person("a", "A", "Rao HUF").huf


def test_amounts_and_dates_families_really_write():
    for t, v in (("Rs. 5,00,000/-", 500_000), ("6 Lakh.", 600_000), ("Rs 2.5 Cr.", 25_000_000)):
        assert S.read_amount(t)[0] == v
    for t in ("14 Aug 27", "14th Aug 2027", "14-08-27", "14 August 2027"):
        assert S.read_date(t) == D(2027, 8, 14)
    assert S.read_date("1 Sept 2027") == D(2027, 9, 1)


def test_where_never_holds_a_secret(tmp_path):
    for bad in ("Locker, PIN 4411", "Net banking password in diary", "pw: tiger"):
        with pytest.raises(S.FamilyError, match="must not hold a password"):
            folder(tmp_path, f"Meera,fd,Deposit 1,500000,31 Dec 2026,,,1 Aug 2027,,,yes,\"{bad}\",\n")
    assert S.clean_where("a/c 123456789012, meera@upi, a@b.com") == "a/c ending 9012, [address removed], [address removed]"


def test_long_term_starts_the_day_after_a_year_and_elss_opens_after_three():
    from rebalance import tax as T
    assert T.long_term_from("equity", D(2025, 12, 24)) == D(2026, 12, 25) and T.elss_free_on(D(2025, 3, 24)) == D(2028, 3, 24)
    assert T.elss_free_on(D(2024, 2, 29)) == D(2027, 3, 1)


def test_what_a_statement_lists_but_we_cannot_read(tmp_path):
    raw = json.loads((SAMPLE / "meera_demat.json").read_text())
    a = raw["accounts"][0]
    everything = sum(float(x["value"]) for y in raw["accounts"] for b in ("equities", "bonds", "mutual_funds") for x in y.get(b) or [])
    a["balance"] = sum(float(x["value"]) for b in ("equities", "bonds", "mutual_funds") for x in a.get(b) or []) + 700_000
    (tmp_path / "d.json").write_text(json.dumps(raw))
    people = "people: [{name: Meera, birth_year: 1974, statements: [d.json]}]"
    with pytest.raises(S.FamilyError, match="₹7,00,000 is missing"):
        folder(tmp_path, people=people)
    f = folder(tmp_path, f"Meera,aif,AIF 1,700000,31 Dec 2026,,,1 Jan 2031,,,yes,,{a['client_id']}\n", people=people)
    assert f.total.value == pytest.approx(everything + 700_000)


def test_what_changed_adds_up(fam):
    from family import history as H
    c = H.changes(fam)
    assert c["on"] == D(2026, 6, 20) and sum(v for _, _, v in c["lines"]) == pytest.approx(c["now"] - c["then"])
    assert c["now"] == pytest.approx(fam.net[0]) and dict((k, v) for k, _, v in c["lines"])["found"] == 380_000      # the folio we traced is not growth
    assert dict((k, v) for k, _, v in c["lines"])["loans"] == 140_000
    kept = json.dumps(H.values(fam))
    assert not any(i.ref in kept or M.ref_key(i.ref) in kept for i in fam.items if len(i.ref) > 5)                  # no account number in it


def test_if_one_of_them_is_not_here(fam):
    page = re.sub(r"<[^>]+>", " ", V.fragment(fam))
    for want in ("Call us before you fill in any form", "ten copies", "Whom to call", "If Arvind is not here", "₹36,00,000 in Savings account 1", "Term policy 1: ₹1,00,00,000",
                 "either of you can use it", "Names Meera. Blue file, in the study.", "Not made yet.", "Meera can use at once", "a bank has 15 days"):
        assert want in page, want
    lines = dict(V._gone_lines(fam, fam.person("meera")))
    assert lines["Arvind can use at once"].startswith("₹3,00,000 in Savings account 3. At today’s spending that lasts about two months")


def test_the_bars_say_what_we_own_without_a_key(tmp_path, fam):
    page = V.fragment(fam)
    names = re.findall(r'<li[^>]*><span>([^<]+)</span>', page[page.index('class="fp-bars'):page.index("</section>", page.index('class="fp-bars'))])
    assert names == ["Mutual funds", "PMS", "AIFs", "Savings accounts", "EPF", "Shares", "Fixed deposits", "PPF", "Bonds", "Savings policies", "Home and land", "Gold and jewellery",
                     "Loans, still to be paid"]                                    # largest first in each group, the unknown one last
    assert "<li class=fp-nobar><span>Savings policies</span><b>value not known</b>" in page and "gradient" not in page and "fp-key" not in page
    wide = [float(x) for x in re.findall(r'<u style="width:([\d.]+)%', page)]
    assert max(wide) == 100 and min(wide) > 0 and wide[0] == pytest.approx(100 * 7_640_000 / 14_000_000, abs=0.1)              # one scale for all


def test_headings_carry_round_money(fam):
    page = V.fragment(fam)
    heads = " ".join(re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<h2>.*?</h2>|<summary>.*?</summary>|fp-now\"><b>.*?</b>", re.sub(r"<em>.*?</em>", "", page)))
    for want in ("₹1.32\u00a0crore could be in your bank within a week", "Up ₹12\u00a0lakh since June 2026", "₹13.4\u00a0lakh comes back and ₹21.2\u00a0lakh is to be paid", "₹12\u00a0lakh in Fixed deposit 2"):
        assert want in heads, want
    assert not re.search(r"₹\d+,\d\d,\d{3}", heads)
    assert "In full</span><b>₹1,23,527" in page and page.count("In full") == 1      # exact rupees only where rounding lost some


def test_a_date_and_no_date_are_two_steps(tmp_path):
    f = folder(tmp_path, "Meera,aif,AIF 1,6000000,30 Sep 2026,,,30 Jun 2031,,,yes,,\nMeera,aif,AIF 2,1000000,30 Sep 2026,,,,,,yes,,\nMeera,business,Family company,,,,,,,,,,\n")
    assert [p.bucket for i in f.items for p in M.reach(i, f.on)] == ["date", "unknown", "unknown"]
    page = V.fragment(f)
    assert "On a fixed date</span>" in page and "AIFs, on 30 June 2031" in page and "We do not know</span>" in page


def test_the_year_is_one_list_with_a_bar_a_month(tmp_path, fam):
    year = V._year(fam, {n: f"h{n}" for n in (1, 2, 3)})
    assert re.findall(r'<li><h3 class="fp-mon">(.*?)</h3>', year) == ["March 2027", "May 2027", "August 2027", "September 2027"] and year.count("fp-flow1") == 4
    assert year.count("fp-short") == 2 and "In March and May, marked in yellow, more goes out than comes in: keep ₹21.2\u00a0lakh in savings until they are paid." in year
    # a month with both has two bars, and is yellow only when more goes out
    rows = "Meera,savings,Savings 1,{},31 Dec 2026,,,,,,yes,,\nMeera,fd,Deposit 1,500000,31 Dec 2026,,7,5 Mar 2027,,,yes,,\nMeera,insurance,Policy 1,,,,,,9 Mar 2027,{},yes,,\n"
    for have, pay, want in ((900_000, 400_000, None), (900_000, 700_000, "keep ₹2\u00a0lakh in savings, besides what comes back before then, until it is paid"),
                            (100_000, 700_000, "hold ₹1\u00a0lakh, so decide now where the other ₹1\u00a0lakh will come from")):
        y = V._year(folder(tmp_path, rows.format(have, pay)), {n: f"h{n}" for n in (1, 2, 3)})
        assert y.count("fp-flow1") == 2 and ("fp-short" in y) is bool(want) and (want or "to pay") in y, want
    f = folder(tmp_path, "Meera,fd,Deposit 1,500000,31 Dec 2026,,7,5 Feb 2027,,,yes,,\nMeera,insurance,Policy 1,,,,,,9 Mar 2027,300000,yes,,\n")
    assert "but enough comes back before then" in V._year(f, {n: f"h{n}" for n in (1, 2, 3)})


def test_three_things_are_open_and_nothing_folds_twice(fam):
    page = V.fragment(fam)
    first, rest = page.split('<section class="fp-sec fp-rest">')
    assert first.count("fp-now") == 3 and "Three things need a decision" in first and "What the family has" in first and "The year ahead" in first
    assert first.count("<details") == 1 and rest.count("<details") == rest.count("fp-big") == 7
    for one in rest.split("<details")[1:]:
        assert "</details>" in one                                     # closed before the next one opens
    assert page.count("<div") == page.count("</div>") and page.count('data-f="') == 14
    paper = V.fragment(fam, opened=True)
    assert "fp-now" not in paper and paper.count('data-f="') == 14 and paper.count("<div") == paper.count("</div>")


def test_we_promise_only_what_the_disclosures_say():
    assert "receive a fee or commission" in V.FOOT and "we can tell you the amount for any product before you invest" in V.FOOT and "For bonds" not in V.FOOT


def test_long_lists_are_cut_and_big_sums_fit(tmp_path):
    rows = "".join(f"Meera,savings,Savings account {n},2000000,31 Dec 2026,,,,,,no,,\n" for n in range(1, 13))
    f = folder(tmp_path, rows + "Meera,share,Company 1,2000000000,31 Dec 2026,,,,,,yes,,\n")
    x = next(x for x in F.find(f) if x.key == "nominee")
    assert len(x.rows) == 7 and x.rows[-1][0] == "and 6 more"
    assert R.short(2_024_000_000) == "₹202.4\u00a0crore" and "₹202.4" in V.fragment(f)


def test_the_blank_files_we_hand_out_load(tmp_path):
    import run_family
    (tmp_path / "family.yaml").write_text(run_family.EXAMPLE.replace("[meera_cas.pdf]", "[]"), encoding="utf-8")
    (tmp_path / "other.csv").write_text(run_family.SHEET, encoding="utf-8")
    f = S.load(tmp_path, on=D(2026, 12, 25), book=SampleBook())
    assert len(f.items) == 5 and f.is_net_worth and "nan" not in V.fragment(f).lower().split()
