"""NSE's closes and corporate actions: the reading, the proof by price, and what the tracker does with them."""
import datetime as D
import json
import subprocess
import sys
from pathlib import Path

import pytest

from engine import share_prices as P

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("text,kind,factor", [
    ("BONUS 2:1", "bonus", 3), ("BONUS 1:2/DIV-RS 5", "bonus", 1.5), ("BONUS- 1:1", "bonus", 2), ("FVSPLT FRM RS 10 TO RE 1", "split", 10), ("FV SPLT FRM RS10 TO RS2", "split", 5),
    ("FVSPLTFRM10TO2", "split", 5), ("FVSPLTFRM RS 5 TO RE 1", "split", 5), ("BON 2:1/SPLIT RS10 TO RE1", "bonus and split", 30), ("BONUS1:1/FVSPLIT10TO2", "bonus and split", 10),
    ("CNSLDATNRE1 TO RS10", "consolidation", .1), ("FV SPLT FRM RS 10 TO", "split", 0), ("DEMERGER", "restructured", 0), ("CAP RED RS 10 TO RS 2", "restructured", 0),
    ("ADD ISSUANCE 9:1", "bonus", 10), ("SCH AGMT-BONUS NCRPS 4:1", "", 1), ("INT DIV - RS 5 PER SH", "", 1), ("RIGHTS 1:4 @ PRM RS 20", "", 1), ("BUY BACK", "", 1), ("SPL DIV RS 10 & RS 2", "", 1)])
def test_a_notice_is_read(text, kind, factor):
    assert P.meaning(text) == (kind, pytest.approx(factor))


def trades(*steps, sym="X"):
    """the days of one share: (month, day, price, isin)"""
    return [(D.date(2026, m, d), {sym: (isin, px, "EQ")}) for m, d, px, isin in steps]


A, B, NIFTY = "INE001A01036", "INE001A01044", ("INF732E01011", "INF204KB14I2")
got = lambda rows: [(r["ex_date"][5:], r["kind"], r["factor"], r["ok"]) for r in rows]


def test_only_a_price_that_moved_proves_it():
    days = trades((3, 9, 1000, A), (3, 10, 204, B), (4, 6, 210, B), (4, 7, 208, B))
    say = lambda *n: P.walk(days, {("X", D.date(2026, m, d), t) for m, d, t in n}, {})
    a = say((3, 10, "FVSPLT FRM RS 10 TO RS 2"))[0]
    assert (a["ok"], a["factor"], a["isin_before"], a["isin"]) == ("1", 5, A, B)
    assert say((3, 10, "FVSPLT FRM RS 10 TO RS 2"), (4, 7, "BONUS 1:1"))[1]["ok"] == "-"  # announced, and the price says it did not happen
    assert got(say((3, 10, "FV SPLT FRM RS 10 TO"))) == [("03-10", "split", 5, "1")]       # the notice was cut short
    assert got(say((3, 10, "DEMERGER"))) == [("03-10", "restructured", "", "0")]
    assert [r["ok"] for r in say((3, 10, "BONUS 1:1"), (3, 10, "FVSPLT FRM RS 5 TO RS 2"))] == ["1", "1"]   # 2 and 2.5 on one day: only together do they fit
    assert got(say()) == [("03-10", "new isin", 5, "1")]


def test_a_share_that_did_not_trade_on_the_ex_date_is_proved_when_it_does():
    rows = P.walk(trades((8, 3, 1, A), (8, 28, 10.4, B)), {("X", D.date(2026, 8, 5), "CNSLDATNRE1 TO RS10")}, {})
    assert got(rows) == [("08-05", "consolidation", .1, "1")] and rows[0]["isin"] == B
    renamed = trades((6, 16, 100, A), sym="N100") + trades((6, 17, 10, A), sym="MON100")
    assert got(P.walk(renamed, {("N100", D.date(2026, 6, 17), "FVSPLT FRM RS 10 TO RE 1")}, {})) == [("06-17", "split", 10, "1")]


def test_an_etf_whose_isin_changed_is_linked():
    days = trades((12, 18, 1290, NIFTY[0]), (12, 21, 129, NIFTY[0]), (12, 22, 129.2, NIFTY[1]))
    rows = P.walk(days, {("X", D.date(2026, 12, 21), "FVSPLT FRM RS 10 TO RS 1")}, {})
    assert got(rows) == [("12-21", "split", 10, "1"), ("12-22", "new isin", 1, "1")]
    was, now = P.follow(rows)
    assert was == dict([NIFTY]) and not P.unlinked({"X": list(NIFTY)}, now)
    assert P.unlinked({"X": list(NIFTY)}, P.follow([])[1]) == [f"X {NIFTY[0]}"]             # the check that names one that was missed


def test_nifty_and_gold_bees_lead_to_today():
    d = json.loads(P.OUT.read_text())
    for old, new, f in ((*NIFTY, 10), ("INF732E01102", "INF204KB17I5", 100)):
        assert d["was"][old] == new and d["acts"][new][0] == ["2019-12-19", f]


def test_a_fall_nobody_explains_keeps_the_statements_price():
    day = lambda px, was=100: P.walk(trades((3, 9, was, A), (3, 10, px, A)), {("X", D.date(2026, 3, 10), "AGM/DIV - RS 1 PER SH")} if px == 49 else (), {})
    assert got(day(60)) == [("03-10", "fall", "", "0")] and got(day(160)) == [("03-10", "rise", "", "0")]
    assert got(day(49)) == [("03-10", "fall", "", "-")]                                     # a dividend or rights that day is a reason
    assert not day(70) and not day(145) and not day(.1, .15)                                # a bad day, a good day, one tick of a penny share


def test_a_bonus_moved_by_a_week_is_one_bonus():
    days = trades((2, 7, 120, A), (2, 9, 114.7, A), (2, 13, 114.7, A), (2, 16, 100, A))
    rows = P.once(P.walk(days, {("X", D.date(2026, 2, 9), "BONUS 1:5"), ("X", D.date(2026, 2, 16), "BONUS 1:5")}, {}))
    assert [r["ok"] for r in rows] == ["-", "1"]


@pytest.fixture
def nse(tmp_path, monkeypatch):
    """a made-up exchange from 1 June 2026: a bonus, a split with a new ISIN, a share asleep for months, a fall with rights and one without"""
    days = [d for i in range(200) if (d := D.date(2026, 6, 1) + D.timedelta(i)).weekday() < 5]
    x = D.date(2026, 9, 1)
    px = {d: {"BON": (A, 500 if d >= x else 1000, "EQ"), "SPL": (("INE002A01028", 20.) if d >= x else ("INE002A01010", 100.)) + ("EQ",),
              "RTS": ("INE003A01010", 50. if d >= x else 100., "EQ"), "BAD": ("INE004A01010", 50. if d >= x else 100., "EQ"),
              **({"ZZZ": (("INE005A01028", 9.8) if d > x else ("INE005A01010", 1.)) + ("BZ",)} if d < D.date(2026, 6, 5) or d > D.date(2026, 10, 9) else {}),
              "INE006A25010": ("INE006A25010", 110., "RR"), "IN0020200001": ("IN0020200001", 15000., "GB")} for d in days}
    said = {("BON", x, "BONUS 1:1"), ("SPL", x, "FVSPLT FRM RS 10 TO RS 2"), ("RTS", x, "RIGHTS 1:1 @ PRM RE 0/-"), ("ZZZ", D.date(2026, 6, 10), "CNSLDATN RE1 TO RS 10")}
    for name in ("ACTIONS", "SEEN", "HAND", "OUT"):
        monkeypatch.setattr(P, name, tmp_path / name)
    monkeypatch.setattr(P, "FROM", days[0])
    late = set()
    monkeypatch.setattr(P, "bhav", lambda d: px.get(d))
    monkeypatch.setattr(P, "notices", lambda d: {n for n in said if d <= n[1] <= d + D.timedelta(9)} if d in px and d not in late else None)
    return lambda day, **k: (P.run(today=day, **k), json.loads(P.OUT.read_text()), P.ACTIONS.read_text(), P.SEEN.read_text())[1:], late, x


def test_day_by_day_ends_where_a_backfill_does(nse):
    run, late, x = nse
    daily = run(x - D.timedelta(20), backfill=True)
    for i in range(-19, 99, 3):
        daily = run(x + D.timedelta(i))
    whole = run(x + D.timedelta(98), backfill=True)
    assert daily == whole
    d = whole[0]
    assert d["acts"] == {A: [["2026-09-01", 2, 2]], "INE002A01028": [["2026-09-01", 5]], "INE005A01028": [["2026-06-10", .1]]}   # a bonus says so: its shares come later
    assert d["stop"] == {"INE004A01010": ["2026-09-01"]} and d["trust"] == ["INE006A25010"] and d["gold"] == ["IN0020200001"]
    assert set(d["was"]) == {"INE002A01010", "INE005A01010"}


def test_a_day_counts_only_with_both_its_files(nse, capsys):
    run, late, x = nse
    before = run(x - D.timedelta(1), backfill=True)[0]
    late.add(x)
    assert run(x)[0] == before and f"FAIL share prices: {x} has prices and no notices" in capsys.readouterr().out
    late.clear()
    after = run(x)[0]
    assert after["day"] == str(x) and after["acts"][A] == [[str(x), 2, 2]]
    assert "CHECK share prices: BAD" in capsys.readouterr().out
    assert run(x) and "new or changed: 0" in capsys.readouterr().out                        # and named once, on its day
    late.add(x + D.timedelta(1))                                                            # one that never comes does not hold up the days after it
    assert run(x + D.timedelta(2))[0]["day"] == str(x + D.timedelta(2))


def test_an_action_nse_left_out_is_read_from_our_own_file(nse):
    run, late, x = nse
    P.HAND.write_text("ex_date,symbol,notice,source\n2026-09-01,BAD,BONUS 1:1,NSE\n")
    d = run(x, backfill=True)[0]
    assert d["acts"]["INE004A01010"] == [["2026-09-01", 2, 2]] and "INE004A01010" not in d["stop"]


def test_a_crash_reaches_the_run_summary(monkeypatch, capsys):
    monkeypatch.setattr(P, "load", lambda: 1 / 0)
    with pytest.raises(SystemExit):
        P.main()
    assert "FAIL share prices: ZeroDivisionError" in capsys.readouterr().out
    step = (ROOT / ".github/workflows/daily.yml").read_text().split("engine.share_prices")
    assert "set -o pipefail" in step[0][-200:] and step[1].startswith(" 2>&1 | tee")


def test_the_audit_sees_an_old_file():
    sys.path.insert(0, str(ROOT / "tools"))
    import audit
    d = {"day": "2026-12-18", "px": {str(i): 1 for i in range(4000)}}
    fell = [{"ex_date": "2026-12-01", "symbol": "BAD", "kind": "fall", "ok": "0", "price_moved": "2.0"}, {"ex_date": "2023-12-01", "symbol": "OLD", "kind": "fall", "ok": "0", "price_moved": "2.0"}]
    levels = lambda newest: [x[0] for x in audit.share_findings(d, fell, newest)]
    assert levels("2026-12-24") == ["INFO", "CHECK"] and levels("2026-12-28") == ["FAIL", "CHECK"]
    assert "BAD" in audit.share_findings(d, fell, "2026-12-24")[1][2] and "OLD" not in audit.share_findings(d, fell, "2026-12-24")[1][2]


def test_a_wrong_file_is_refused():
    head = "TradDt,ISIN,TckrSymb,SctySrs,ClsPric\n"
    rows = lambda d, k: head + "".join(f"{d},INE{i:03d}A01011,S{i},EQ,10\n" for i in range(k))
    with pytest.raises(ValueError, match="dated"):
        P.closes(rows("2026-12-23", 999), D.date(2026, 12, 24))
    with pytest.raises(ValueError, match="only 999"):
        P.closes(rows("2026-12-24", 999), D.date(2026, 12, 24))


def today(item, **more):
    p = {"day": "2026-12-24", "from": "2018-01-01", "px": {"INE001A01044": 250, "INE002A01018": 1500, "INE003A07010": 5}, "acts": {}, "stop": {}, "was": {}, **more}
    row = lambda **k: {"isin": item["isin"], "name": item["name"], "kind": "share", "sym": "", "fo": "", "ac": "", "u": 0, "p": 0, "v": 0, "c": 0, "day": "", "tx": [], **k}
    files = [{"kind": "dep", "who": "", "from": "", "day": h[2], "said": 0, "got": 0, "all": False, "acs": ["a"], "nps": 0, "broker": "", "rows": [row(u=h[0], p=h[1], v=h[0] * h[1], ac="a")]} for h in item["held"].values()]
    files += [{"kind": "book", "who": "", "from": t[0][0], "day": t[-1][0], "said": 0, "got": 0, "all": False, "acs": [], "nps": 0, "broker": b, "rows": [row(tx=t)]} for b, t in item["tx"].items()]
    js = f"const D=require({json.dumps(str(ROOT / 'site/sections/tracker_join.js'))});const s=D.person({json.dumps(files)},{json.dumps(p)}).items[0].s;console.log(JSON.stringify([s.u,s.q?s.q.p:s.p,s.net,s.loose]))"
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


SPLIT = {"acts": {"INE001A01044": [["2026-11-10", 5]]}, "was": {"INE001A01036": "INE001A01044"}}


def test_the_tracker_prices_what_is_held():
    held = lambda isin, u, p, day="2026-10-31": {"isin": isin, "name": "X", "tx": {}, "held": {"d": [u, p, day, 0]}}
    assert today(held("INE002A01018", 10, 1400))[:2] == [10, 1500]
    assert today(held("INE001A01036", 10, 1100), **SPLIT)[:2] == [50, 250]                   # the statement came before the split
    assert today(held("INE001A01044", 50, 240, "2026-11-30"), **SPLIT)[:2] == [50, 250]      # and after it
    assert today(held("INE001A01036", 10, 1100), was=SPLIT["was"])[:2] == [10, 1100]         # a new ISIN and no reason known: the file's price stays
    assert today(held("INE002A01018", 10, 1400), stop={"INE002A01018": ["2026-12-01"]})[:2] == [10, 1400]
    assert today(held("INE002A01018", 10, 1400, "2026-12-15"), stop={"INE002A01018": ["2026-12-01"]})[:2] == [10, 1500]
    assert today(held("INE003A07010", 10, 1000))[:2] == [10, 1000]                           # a bond quoted in another unit
    assert today(held("INE999A01018", 10, 77))[:2] == [10, 77]                               # not on the NSE


def test_entries_before_and_after_a_split_are_in_the_same_shares():
    tx = [["2025-01-06", 9000, 10, ""], ["2026-12-01", 4800, 20, ""]]
    assert today({"isin": "INE001A01044", "name": "X", "tx": {"b1": tx}, "held": {}}, **SPLIT)[:3] == [70, 250, 70]
    assert today({"isin": "INE001A01044", "name": "X", "tx": {"b1": tx}, "held": {"d": [70, 240, "2026-12-15", 0]}}, **SPLIT) == [70, 250, 70, 0]
    done = [["2025-01-06", 9000, 50, ""], tx[1]]                                             # a broker that already wrote it in today's shares
    assert today({"isin": "INE001A01044", "name": "X", "tx": {"b1": done}, "held": {"d": [70, 240, "2026-12-15", 0]}}, **SPLIT) == [70, 250, 70, 0]
