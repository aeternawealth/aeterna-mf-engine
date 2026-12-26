"""When scheduled runs may start: once each trading morning before 09:00, and one re-rating a month (tools/gate.py)."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import gate  # noqa: E402


def at(y, m, d, hh=1, mm=53):
    return dt.datetime(y, m, d, hh, mm, tzinfo=gate.IST)


def simulate(starts, fails=()):
    """Every start of the monthly workflow in order: when the ones that rated began. `fails`: starts whose run broke."""
    rated, done = None, []
    for i, now in enumerate(starts):
        go, wait, _ = gate.monthly(now, rated)
        if go and i not in fails:
            rated = gate.portfolio_month(now.date())
            done.append(now + wait)
    return done


MONTHLY = [(19, 12, 7), (19, 14, 7), (19, 16, 7), (19, 18, 7), (19, 20, 23), (19, 22, 23)] + [(d, h, 51) for d in (20, 21, 22) for h in (3, 7, 11)]      # UTC


def starts(late=0.0, y=2027, m=1):
    return [(dt.datetime(y, m, d, h, mm, tzinfo=dt.timezone.utc) + dt.timedelta(hours=late)).astimezone(gate.IST) for d, h, mm in MONTHLY]


@pytest.mark.parametrize("late", [x / 2 for x in range(0, 35)])      # on time to 17 hours late
def test_one_rating_on_the_20th_however_late_github_is(late):
    done = simulate(starts(late))
    assert len(done) == 1 and done[0].date() == dt.date(2027, 1, 20)
    if late <= 9:
        assert done[0] < at(2027, 1, 20, 9, 30)


def test_a_failed_run_is_tried_again_by_the_next_start():
    s = starts()
    first = next(i for i, x in enumerate(s) if gate.monthly(x, None)[0])
    done = simulate(s, fails={first})
    assert len(done) == 1 and done[0].date() == dt.date(2027, 1, 20)


def test_never_before_the_20th():
    assert not any(gate.monthly(at(2027, 1, d, h), None)[0] for d in range(1, 20) for h in range(0, 19))
    assert gate.monthly(at(2027, 1, 19, 21, 30), None)[:2] == (True, dt.timedelta(hours=3))


def test_one_rating_a_month_across_a_year_end():
    s = [x for y, m in ((2026, 12), (2027, 1), (2027, 2), (2027, 3)) for x in starts(0, y, m)]
    assert [f"{x:%Y-%m-%d}" for x in simulate(s)] == ["2026-12-20", "2027-01-20", "2027-02-20", "2027-03-20"]
    assert gate.portfolio_month(dt.date(2027, 1, 1)) == "2026-12"
    assert gate.portfolio_month(dt.date(2027, 3, 31)) == "2027-02"


def test_ratings_wait_for_the_morning_refresh():
    assert gate.monthly(at(2027, 1, 20, 7, 5), None)[:2] == (True, dt.timedelta(hours=2))
    assert gate.monthly(at(2027, 1, 20, 1), None)[1] == dt.timedelta(0)


def test_the_monthly_workflow_has_the_starts_tested_here():
    text = (Path(__file__).resolve().parent.parent / ".github/workflows/monthly.yml").read_text()
    got = set()
    for m, hs, days in re.findall(r'cron: "(\d+) ([\d,]+) (\S+) \* \*"', text):
        a, _, b = days.partition("-")
        got |= {(d, int(h), int(m)) for d in range(int(a), int(b or a) + 1) for h in hs.split(",")}
    assert got == set(MONTHLY)


def test_mark(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "STATE", tmp_path / "s.json")
    gate.mark_rated("2026-12", dt.date(2027, 1, 20))
    assert json.loads((tmp_path / "s.json").read_text()) == {"portfolios": "2026-12", "rated_on": "2027-01-20"}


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
    text = (Path(__file__).resolve().parent.parent / ".github/workflows/daily.yml").read_text()
    got = {(int(h) + (24 if days == "2-6" else 0), int(m)) for m, hs, days in re.findall(r'cron: "(\d+) ([\d,]+) \* \* (\S+)"', text) for h in hs.split(",")}
    assert got == set(CRONS)
