"""Scheme summary documents: what they say is read, what they do not say stays blank, and gaps are named."""
import pandas as pd
import pytest

from engine import fund_facts as F

WORKBOOK = """<?xml version="1.0"?><Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"><Worksheet><Table>{}</Table></Worksheet></Workbook>"""


def doc(**rows):
    base = {"Fund Name": "Alpha Flexi Cap Fund", "Allotment Date": "05 Jan 2010", "Exit Load (if applicable)": "Nil",
            "Fund Manager I - Name": "Mr. Asha Rao", "Fund Manager I - From Date": "01/04/2024", "Minimum Application Amount": "Rs. 5,000/- and in multiples of Re. 1",
            "AMFI Codes (To be phased out)": "123456, 123457", "Minimum amount": "SIP - Rs. 500, SWP - Rs. 1000"}
    base.update({k.replace("_", " "): v for k, v in rows.items()})
    cells = "".join(f"<Row><Cell><Data>{i}</Data></Cell><Cell><Data>{k}</Data></Cell><Cell><Data>{v}</Data></Cell></Row>" for i, (k, v) in enumerate(base.items(), 1))
    return WORKBOOK.format(cells).encode()


def who(names, dates, launch="2010-01-05"):
    return F.managers(dict(manager_names={"": names}, manager_from={"": dates}), launch)


def test_a_document_is_read_and_nil_exit_load_is_kept():
    d = F.read(doc())
    assert d["amfi_codes"] == [123456, 123457]
    assert F.launch_date(d["launch"]) == "2010-01-05" and F.exit_load(d["exit_load"]) == "Nil"
    assert F.managers(d, None) == [{"name": "Asha Rao", "from": "2024-04-01"}]
    assert F.amount(d["min_lumpsum"]) == 5000 and F.sip_minimum(d["sip_amount"]) == 500


def test_one_record_per_manager_layout():
    raw = b"""<root><Fund_Name>Beta Gilt Fund</Fund_Name><Fund_Manager_1><item><Name>Mr. Asha Rao</Name><FundManagerType></FundManagerType>
      <FundManagerFromDate>01-Jul-2025</FundManagerFromDate></item><item><Name>Ms. Bina Shah</Name><FundManagerFromDate/></item></Fund_Manager_1></root>"""
    assert F.managers(F.read(raw), None) == [{"name": "Asha Rao", "from": "2025-07-01"}, {"name": "Bina Shah", "from": None}]


@pytest.mark.parametrize("names,dates,expected", [
    ("Mr. Asha Rao, Ms. Bina Shah", "Mr. Asha Rao - 01/04/2024, Ms. Bina Shah - 1st March 2023", ["2024-04-01", "2023-03-01"]),
    ("FM 1 - Asha Rao, FM 2 - Bina Shah, FM 3 - Chetan Vora", "FM 1, 2 - 01-01-2019, FM 3 - 01-08-2025", ["2019-01-01", "2019-01-01", "2025-08-01"]),
    ("Asha Rao &amp; Bina Shah".replace("&amp;", "&"), "Since Inception", [None, None]),
    ("Asha Rao and Bina Shah", "Asha Rao and Bina Shah - 1 February 2023", ["2023-02-01", "2023-02-01"]),
    ("Asha Rao / Bina Shah", "Since 06-Nov-23 / Since inception", ["2023-11-06", "2010-01-05"]),
    ("Equity: Asha Rao; Debt: Bina Shah (Fixed Income)", "Since Feb 2020 ; Since Sep 2021", ["2020-02", "2021-09"])])
def test_a_date_goes_only_to_the_manager_it_is_written_beside(names, dates, expected):
    got = who(names, dates)
    assert [m["name"] for m in got][:2] == ["Asha Rao", "Bina Shah"]
    assert [m["from"] for m in got] == expected


def test_what_is_unclear_stays_blank():
    assert [m["from"] for m in who("Asha Rao, Bina Shah", "31st December 2021")] == [None, None]      # one date, two managers
    assert who("Asha Rao Bina Shah", "01/04/2024") is None                                            # two names run together
    assert who("December 09, 2026", "") is None
    assert F.exit_load("") is None and F.exit_load("Yes") is None
    assert F.amount("INF247L01AI8") is None and F.amount("Regular 100, others 500 and 700") is None
    assert F.sip_minimum("SIP Details - 100, 150, 200, 1000") is None
    assert F.launch_date("29 July 2025 - 04 August 2025") is None


def test_month_first_dates_are_read_only_when_the_document_shows_it():
    us = F.read(doc(**{"Fund Manager I - From Date": "11/22/2022", "Allotment Date": "1/12/2009"}))
    assert F.launch_date(us["launch"]) == "2009-01-12" and F.managers(us, None)[0]["from"] == "2022-11-22"
    assert F.launch_date(F.read(doc(**{"Allotment Date": "1/12/2009"}))["launch"]) is None            # January or December


class _Reply:
    def __init__(self, content, status=200, modified="Thu, 24 Dec 2026 10:00:00 GMT"):
        self.content, self.status_code, self.headers = content, status, {"last-modified": modified} if modified else {}


class _Session:
    def __init__(self, pages):
        self.pages, self.gets = pages, []

    def head(self, url, **k):
        return self.pages[url]

    def get(self, url, **k):
        self.gets.append(url)
        return self.pages[url]


def test_a_web_page_or_a_missing_file_is_named_and_a_known_file_is_not_fetched_twice(tmp_path, monkeypatch):
    monkeypatch.setattr(F, "OUT", tmp_path)
    monkeypatch.setattr(F, "RAW", tmp_path / "raw")
    monkeypatch.setattr(F.time, "sleep", lambda s: None)
    s = _Session({F.SSD_URL.format(1): _Reply(doc()), F.SSD_URL.format(2): _Reply(b"<html><body>Access denied</body></html>" * 40),
                  F.SSD_URL.format(3): _Reply(b"", 404), F.SSD_URL.format(4): _Reply(b"<a/>")})
    docs = [dict(scheme_id=i, amc="Alpha Mutual Fund", name=f"Fund {i}") for i in (1, 2, 3, 4)]
    man, failed = F.fetch_documents(s, docs, log=lambda *a: None)
    assert list(man) == [1] and failed[3] == "HTTP 404" and "not a document" in failed[2] and "not a document" in failed[4]
    s.gets.clear()
    F.fetch_documents(s, docs[:1], log=lambda *a: None)
    assert s.gets == []


def _build(tmp_path, monkeypatch, first_nav="2010-01-06", filed="2026-12-01", tiers=("A", "B"), **rows):
    monkeypatch.setattr(F, "OUT", tmp_path)
    monkeypatch.setattr(F, "RAW", tmp_path)
    man = {1: dict(scheme_id=1, amc="Alpha Mutual Fund", name="Alpha Flexi Cap Fund", url="u", file_date=filed)}
    F.raw_path(man[1]).write_bytes(doc(**rows))
    funds = pd.DataFrame([dict(code=c, isin="", name=n, amc="Alpha Mutual Fund", pair_key=n, plan_type="Regular", tier=t, first_nav=first_nav)
                          for c, n, t in ((123456, "Alpha Flexi Cap Fund", tiers[0]), (999999, "Alpha Focused Fund", tiers[1]))])
    return F.build(funds, man, today=F.date(2026, 12, 25), log=lambda *a: None)


def test_completeness_names_every_rated_fund_without_a_fact(tmp_path, monkeypatch):
    out = _build(tmp_path, monkeypatch)
    assert out["completeness"]["managers"] == dict(expected=2, received=1, missing=["Alpha Focused Fund"])
    assert out["no_document"] == ["Alpha Focused Fund"] and out["funds"]["Alpha Focused Fund"]["exit_load"] is None
    assert out["completeness"]["aum_cr"]["received"] == 0                          # no performance file: blank, not zero


def test_a_contradicting_date_is_blanked_and_an_old_filing_is_marked(tmp_path, monkeypatch):
    out = _build(tmp_path, monkeypatch, first_nav="2006-04-03", filed="2022-08-22")
    f = out["funds"]["Alpha Flexi Cap Fund"]
    assert f["launch_date"] is None and f["stale"] and f["managers"][0]["from"] is None       # began after the filing
    assert len(out["blanked"]) == 2 and out["stale"] == ["Alpha Flexi Cap Fund (2022-08-22)"]
