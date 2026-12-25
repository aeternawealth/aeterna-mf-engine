"""Tests for the family page: sums, returns, overlap, the same holding seen twice, unknown figures, masking, the lock.
Every person, fund and number here is made up. Run: python -m pytest tests/test_family.py -q"""
import copy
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
    assert ret(lambda s: None) == pytest.approx(.1548, abs=1e-3)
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
        + 3_800_000 + 450_000 + 800_000 + 1_200_000 + 500_000 + 1_640_000 + 4_200_000 + 6_800_000 + 6_000_000 + 900_000
    assert fam.total == R.Figure(known, R.INCOMPLETE, 1)
    for split in ([f for _, f, _ in fam.by_owner()], list(fam.by_kind().values()), [f for f, _ in fam.by_reach().values()]):
        assert sum(f.value or 0 for f in split) == pytest.approx(known)
    assert sum(len(v) for _, _, v in fam.by_owner()) == len(fam.items) == 23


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
    assert {f.key for f in fs} == {"overdue", "nominee", "aif", "review", "company", "idle", "matures", "twice", "overlap", "gain", "stale", "add"}
    assert [f.weight for f in fs] == sorted((f.weight for f in fs), reverse=True)
    assert all(f.why and f.do and "[[" in f.title or f.key == "overlap" for f in fs)
    idle = 4_250_000 - (6 * 150_000 + 2_000_000 + 120_000 - 400_000)
    assert F.idle(fam) == idle == 1_630_000


def test_nothing_is_invented(tmp_path):
    f = folder(tmp_path, "Meera,savings,Savings account 1,900000,31 Dec 2026,,,,,,yes,Bank 1,\n", extra="monthly_expenses: 150000")
    assert F.find(f) == [] and "Nothing needs doing." in V.fragment(f)
    f = folder(tmp_path, "Meera,savings,Savings account 1,90000000,31 Dec 2026,,,,,,yes,Bank 1,\n")     # expenses not known: cannot call it idle
    assert F.idle(f) is None and F.find(f) == [] and any("spends in a month" in x for x in F.unseen(f))


def test_aif_instalment_not_covered(tmp_path):
    f = folder(tmp_path, "Meera,savings,Savings account 1,500000,31 Dec 2026,,,,,,yes,,\nArvind,aif,AIF 1,6000000,30 Nov 2026,,,1 Jan 2031,17 May 2027,2000000,yes,,\n")
    x = next(x for x in F.find(f) if x.key == "aif")
    assert "₹15,00,000 short" in x.why and x.weight > 90


def test_marks_are_the_rebalance_tools(fam):
    m = {fam.book.rows[c]["name"]: v.word for c, v in F.marks(fam).items()}
    assert m["Flexi Cap Fund 1"] == "Add" and m["Large Cap Fund 1"] == "Keep" and m["Large Cap Fund 2"] == "Review" and m["Hybrid Fund 1"] == "Keep"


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
    assert {p.bucket for p in elss} == {"now", "later"} and sum(p.value for p in elss) == pytest.approx(360_000)
    assert next(p for p in elss if p.bucket == "later").on == D(2028, 3, 23)       # 24 March 2025 + 3 x 365 days
    assert len(fam.months) == 12 and fam.horizon == D(2027, 12, 31)


# ------------------------------------------------------------------ errors and masking
def test_errors_are_listed_in_plain_english(tmp_path):
    with pytest.raises(S.FamilyError) as e:
        folder(tmp_path, "Rohan,fd,Deposit 1,5 dozen,31 Dec 2026,,,,,,maybe,,\nMeera,crypto,Coin 1,500,31 Dec 2026,,,,,,,,\nMeera,fd,Deposit 2,500,,,,,,,,,\nMeera,fd,Deposit 3,5,00,000,31 Dec 2026,,,,,,,,\n")
    t = str(e.value)
    for want in ("4 things to fix", "line 2 (Deposit 1)", "'Rohan' is not one of the people", "'5 dozen'", "yes, no or unknown", "line 3", "'crypto'", "no as_of date", "line 5", "double quotes"):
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
                   r"tax worksheet|direct plans?|index funds?)\b|[—·–]", re.I)


def test_words_and_layout_rules(fam):
    page = V.page(fam)
    text = re.sub(r"<(style|script).*?</\1>|<[^>]+>", " ", page, flags=re.S)
    assert not WORDS.search(text), WORDS.search(text)
    assert not re.search(r"\b(None|nan|undefined|\[\[|\]\])\b", text) and "[[" not in text and "text-transform" not in page
    refs = re.findall(r"""(?:src|href)=["']?([^"' >]+)|url\(([^)]{0,40})""", page)
    assert all((a or b).startswith("data:") for a, b in refs) and "http://" not in page and "https://" not in page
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
    assert html == V.fragment(fam, level=2), "run: python run_family.py --sample"
    assert "<script" not in html and "<h1" not in html and "<html" not in html and "Nobody" not in html
    assert all(c.startswith("fp") for m in re.findall(r'class="?([^">]+)', html) for c in m.split())
    body = re.sub(r"/\*.*?\*/|@page\{[^}]*\}", "", css, flags=re.S)
    for sel in re.findall(r"([^{}]+)\{", body):
        if not sel.strip().startswith("@"):
            assert all(s.strip().startswith(".fp") for s in sel.split(",")), sel
    # the website's build has only the standard library
    code = ("import sys;[sys.modules.__setitem__(m,None) for m in ('pandas','numpy','yaml','casparser','cryptography')];"
            "from family.render import sample_fragment;h,c=sample_fragment();print(len(h)>1000)")
    assert subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True).stdout.strip() == "True"


# ------------------------------------------------------------------ the lock
PASS = "tora-mibu-kesa-lopi"


def test_locked_file_gives_nothing_away(fam):
    page = V.page(fam)
    a, b = K.lock(page, PASS), K.lock(page, PASS)
    assert a != b                                                                 # new salt and IV each time
    box = json.loads(re.search(r'id="box">(.*?)</script>', a, re.S).group(1))
    plain = a.replace(box["data"], "")
    names = {i.name for i in fam.items} | {p.name for p in fam.people} | {i.where for i in fam.items if i.where} | {f"{fam.total.value:.0f}", "₹", "Rao", "Flexi", "3,65,30,000", PASS, "2027"}
    for n in names:
        assert n not in plain, n
    assert box["rounds"] >= 600_000 and set(box) == {"v", "rounds", "salt", "iv", "data"}
    assert K.unseal(box, f" {PASS} ") == page
    with pytest.raises(K.WrongPassphrase):
        K.unseal(box, PASS + "x")
    with pytest.raises(ValueError, match="at least"):
        K.seal(page, "short")
    # the size does not follow the page's length closely
    assert len(K.seal("a" * 10, PASS)["data"]) == len(K.seal("a" * 9000, PASS)["data"])


def test_made_passphrases():
    ps = {K.make_passphrase() for _ in range(200)}
    assert len(ps) == 200 and all(re.fullmatch(r"([a-z]{4}-){5}[a-z]{4}", p) for p in ps)


def test_passphrase_is_never_an_argument(tmp_path, monkeypatch, capsys):
    import run_family
    shutil.copytree(SAMPLE, tmp_path / "rao")
    monkeypatch.setattr("family.book.EngineBook", SampleBook)
    monkeypatch.setattr("getpass.getpass", lambda *_: "")
    assert run_family.main([str(tmp_path / "rao"), "--lock"]) == 0
    out = capsys.readouterr().out
    pw = re.search(r"Passphrase: (\S+)", out).group(1)
    files = [p for p in (tmp_path / "rao").iterdir() if p.suffix == ".html" and p.name != "fragment.html"]
    assert [p.name for p in files] == ["locked_page_2027-01-04.html"] and pw not in files[0].read_text(encoding="utf-8")
    assert "The family’s investments" in K.unseal(json.loads(re.search(r'id="box">(.*?)</script>', files[0].read_text(encoding="utf-8"), re.S).group(1)), pw)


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
    (tmp_path / "p.html").write_text(K.lock(V.page(fam), PASS), encoding="utf-8")
    (tmp_path / "t.js").write_text(BROWSER)
    import os
    r = subprocess.run([node, str(tmp_path / "t.js"), str(tmp_path / "p.html"), "tora-mibu-kesa-lopo", PASS], capture_output=True, text=True,
                       env={**os.environ, "NODE_PATH": root}, timeout=180)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert not d["leak"] and "does not open this page" in d["msg"] and d["out"] == [] and d["bad"] == []
    assert "₹3,65,30,000" in d["text"] and d["n"] == 12 and d["wide"] <= 390 and d["font"]
