"""NSE's closes and corporate actions: the reading, the proof by price, and what the tracker does with them."""
import datetime as D
import json
import subprocess
from pathlib import Path

import pytest

from engine import share_prices as P

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("text,kind,factor", [
    ("BONUS 2:1", "bonus", 3), ("BONUS 1:2/DIV-RS 5", "bonus", 1.5), ("BONUS- 1:1", "bonus", 2), ("FVSPLT FRM RS 10 TO RE 1", "split", 10), ("FV SPLT FRM RS10 TO RS2", "split", 5),
    ("FVSPLTFRM10TO2", "split", 5), ("FVSPLTFRM RS 5 TO RE 1", "split", 5), ("BON 2:1/SPLIT RS10 TO RE1", "bonus and split", 30), ("BONUS1:1/FVSPLIT10TO2", "bonus and split", 10),
    ("CNSLDATNRE1 TO RS10", "consolidation", .1), ("FV SPLT FRM RS 10 TO", "split", 0), ("DEMERGER", "restructured", 0), ("CAP RED RS 10 TO RS 2", "restructured", 0),
    ("SCH AGMT-BONUS NCRPS 4:1", "", 1), ("INT DIV - RS 5 PER SH", "", 1), ("RIGHTS 1:4 @ PRM RS 20", "", 1), ("BUY BACK", "", 1), ("SPL DIV RS 10 & RS 2", "", 1)])
def test_a_notice_is_read(text, kind, factor):
    assert P.meaning(text) == (kind, pytest.approx(factor))


def test_only_a_price_that_moved_proves_it():
    day = lambda px, isin="INE001A01036": {"X": (isin, px, "EQ")}
    of = {D.date(2026, 3, 9): day(1000), D.date(2026, 3, 10): day(204, "INE001A01044"), D.date(2026, 4, 6): day(210), D.date(2026, 4, 7): day(208)}.get
    a = P.settle({("X", D.date(2026, 3, 10), "FVSPLT FRM RS 10 TO RS 2")}, of)[0]
    assert a["ok"] == 1 and a["factor"] == 5 and (a["isin_before"], a["isin"]) == ("INE001A01036", "INE001A01044")
    assert P.settle({("X", D.date(2026, 4, 7), "BONUS 1:1")}, of)[0]["ok"] == "-"        # announced, and the price says it did not happen
    assert P.settle({("X", D.date(2026, 3, 10), "FV SPLT FRM RS 10 TO")}, of)[0]["factor"] == 5   # the notice was cut short
    assert P.settle({("X", D.date(2026, 3, 10), "DEMERGER")}, of)[0]["ok"] == 0

    both = P.settle({("X", D.date(2026, 3, 10), "BONUS 1:1"), ("X", D.date(2026, 3, 10), "FVSPLT FRM RS 5 TO RS 2")}, of)
    assert [r["ok"] for r in both] == [1, 1]                                             # 2 and 2.5 on one day: only together do they fit
    quiet = P.unannounced([D.date(2026, 3, 9), D.date(2026, 3, 10)], of, [])
    assert [(r["factor"], r["ok"], r["isin"]) for r in quiet] == [(5, 1, "INE001A01044")]
    assert not P.unannounced([D.date(2026, 3, 9), D.date(2026, 3, 10)], of, [a])


def test_a_wrong_file_is_refused():
    head = "TradDt,ISIN,TckrSymb,SctySrs,ClsPric\n"
    rows = lambda d, k: head + "".join(f"{d},INE{i:03d}A01011,S{i},EQ,10\n" for i in range(k))
    with pytest.raises(ValueError, match="dated"):
        P.closes(rows("2026-12-23", 999), D.date(2026, 12, 24))
    with pytest.raises(ValueError, match="only 999"):
        P.closes(rows("2026-12-24", 999), D.date(2026, 12, 24))


def today(item, **more):
    p = {"day": "2026-12-24", "from": "2018-01-01", "px": {"INE001A01044": 250, "INE002A01018": 1500, "INE003A07010": 5}, "acts": {}, "stop": {}, "was": {}, **more}
    js = f"const R=require({json.dumps(str(ROOT / 'site/sections/tracker_files.js'))});const s=R.today({json.dumps(item)},{json.dumps(p)});console.log(JSON.stringify([s.u,s.q?s.q.p:s.p,s.net,s.loose]))"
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
