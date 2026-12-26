"""When scheduled runs may start: once each trading morning before 09:00, and one re-rating a month (tools/gate.py)."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import gate  # noqa: E402


def at(y, m, d, hh=1, mm=53):
    return dt.datetime(y, m, d, hh, mm, tzinfo=gate.IST)


def cover(month, complete):
    return {"month": month, "complete": complete, "houses": [{"amc": "Union Mutual Fund", "in": complete}]}


def simulate(starts, complete_from=None, fails=()):
    """Every start of the monthly workflow in order: the ones that rated. `fails`: starts whose run broke."""
    rated, done = None, []
    for i, now in enumerate(starts):
        month = gate.portfolio_month(now.date())
        ready = complete_from is not None and now >= complete_from
        go, _, _ = gate.monthly(now, rated, cover(month, ready))
        if go and i in fails:
            continue
        if go:
            rated = month
            done.append(now)
    return done


JAN = [at(2027, 1, d, h) for d in range(1, 32) for h in (1, 9, 13, 17)]


def test_all_in_on_the_16th_rates_that_day_and_only_once():
    assert simulate(JAN, at(2027, 1, 9)) == [at(2027, 1, 16, 1)]        # a Saturday: any day will do


def test_all_in_on_the_18th():
    assert simulate(JAN, at(2027, 1, 18, 5)) == [at(2027, 1, 18, 9)]


def test_never_all_in_rates_on_the_19th_regardless():
    assert simulate(JAN) == [at(2027, 1, 19, 1)]


def test_a_failed_run_is_tried_again_by_the_next_start():
    i = JAN.index(at(2027, 1, 16, 1))
    assert simulate(JAN, at(2027, 1, 2), fails={i, i + 1}) == [at(2027, 1, 16, 13)]
    j = JAN.index(at(2027, 1, 19, 1))
    assert simulate(JAN, fails=set(range(j, j + 4))) == [at(2027, 1, 20, 1)]


def test_one_rating_a_month_across_a_year_end():
    starts = [at(y, m, d, h) for y, m in ((2026, 12), (2027, 1), (2027, 2), (2027, 3)) for d in range(1, 29) for h in (1, 13)]
    done = simulate(starts, at(2026, 12, 1))
    assert [f"{x:%Y-%m-%d}" for x in done] == ["2026-12-16", "2027-01-16", "2027-02-16", "2027-03-16"]
    assert gate.portfolio_month(dt.date(2027, 1, 1)) == "2026-12"
    assert gate.portfolio_month(dt.date(2027, 3, 31)) == "2027-02"


def test_last_months_complete_check_does_not_count_for_this_month():
    assert not gate.monthly(at(2027, 1, 16), "2026-11", cover("2026-11", True))[0]
    assert not gate.monthly(at(2027, 1, 16), None, None)[0]
    assert gate.monthly(at(2027, 1, 19), None, None)[0]


def test_ratings_wait_for_the_morning_refresh():
    go, wait, _ = gate.monthly(at(2027, 1, 16, 7, 5), None, cover("2026-12", True))
    assert go and wait == dt.timedelta(hours=2)
    assert not gate.monthly(at(2027, 1, 16, 1), None, cover("2026-12", True))[1]


def test_mark(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "STATE", tmp_path / "s.json")
    gate.mark_rated("2026-12", dt.date(2027, 1, 16))
    assert json.loads((tmp_path / "s.json").read_text()) == {"portfolios": "2026-12", "rated_on": "2027-01-16"}


CRONS = [(16, 7), (17, 7), (18, 23), (19, 23), (20, 23), (21, 23), (22, 41), (23, 41), (24, 19), (25, 19), (26, 19), (30, 7)]   # UTC, from the evening


@pytest.mark.parametrize("late", [x / 4 for x in range(0, 37)])      # on time to 9 hours late
def test_some_start_makes_0745_however_late_github_is(late):
    evening = dt.datetime(2027, 1, 4, tzinfo=dt.timezone.utc)           # Monday: the first morning of the week
    begins = []
    for h, m in CRONS:
        now = (evening + dt.timedelta(hours=h + late, minutes=m)).astimezone(gate.IST)
        go, wait, _ = gate.daily(now, done=False)
        if go:
            begins.append(now + wait)
    assert min(begins) == dt.datetime(2027, 1, 5, 7, 45, tzinfo=gate.IST)


def test_daily_days_and_repeats():
    assert not gate.daily(at(2027, 1, 3, 7), False)[0]          # Sunday
    assert not gate.daily(at(2027, 1, 4, 7), False)[0]          # Monday: nothing new since Saturday
    assert gate.daily(at(2027, 1, 2, 7), False)[0]              # Saturday: Friday's NAVs
    assert not gate.daily(at(2027, 1, 5, 8, 20), True)[0]       # already refreshed
    assert gate.daily(at(2027, 1, 5, 8, 20), False) == (True, dt.timedelta(0), "refresh")     # the 07:45 run failed: again at once
    assert not gate.daily(at(2027, 1, 4, 21, 37), False)[0]     # on time: ten hours is too long to hold


def test_the_workflow_has_the_starts_tested_here():
    import re
    text = (Path(__file__).resolve().parent.parent / ".github/workflows/daily.yml").read_text()
    got = {(int(h) + (24 if days == "2-6" else 0), int(m)) for m, hs, days in re.findall(r'cron: "(\d+) ([\d,]+) \* \* (\S+)"', text) for h in hs.split(",")}
    assert got == set(CRONS)
