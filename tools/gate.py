"""When may a scheduled run start? GitHub starts scheduled jobs hours late (2 to 17 hours, Nov and Dec 2026), so each job has
several starts and asks here first. All times are Indian time. Rules are plain functions of the clock (tests/test_gate.py).

    python tools/gate.py daily      go once each trading-day morning, at 07:45: live by about 08:15, 09:00 at the latest
    python tools/gate.py monthly    go once a month: on the first day from the 16th when every fund house's portfolios are in,
                                    on the 19th whatever is missing

Prints the decision and writes go=true/false (and month=YYYY-MM) to GITHUB_OUTPUT, after waiting if it must.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
STATE = ROOT / "outputs" / "monthly_state.json"                 # {"portfolios": the last month rated, "rated_on": date}
COVERAGE = ROOT / "outputs" / "latest" / "portfolio_coverage.json"
DAILY_START = dt.time(7, 45)
LONGEST_WAIT = dt.timedelta(hours=5, minutes=30)                # a GitHub job may run six hours
FIRST_DAY, LAST_DAY = 16, 19                                    # ratings live by the 20th
QUIET = dt.time(5, 30), dt.time(9, 5)                           # the morning refresh comes first


def daily(now: dt.datetime, done: bool) -> tuple[bool, dt.timedelta, str]:
    """(go, wait first, why). `done`: a refresh has been committed since 05:00 this morning."""
    morning = now.date() if now.hour < 12 else now.date() + dt.timedelta(days=1)
    if not 1 <= morning.weekday() <= 5:
        return False, dt.timedelta(0), f"{morning:%A}: no NAVs from the day before"
    start = dt.datetime.combine(morning, DAILY_START, IST)
    if morning == now.date() and done:
        return False, dt.timedelta(0), "already refreshed this morning"
    if start - now > LONGEST_WAIT:
        return False, dt.timedelta(0), "too early to wait for 07:45; a later start will"
    return True, max(start - now, dt.timedelta(0)), "refresh"


def portfolio_month(day: dt.date) -> str:
    return f"{day.replace(day=1) - dt.timedelta(days=1):%Y-%m}"


def monthly(now: dt.datetime, rated: str | None, coverage: dict | None) -> tuple[bool, dt.timedelta, str]:
    """(go, wait first, why). `rated`: the last portfolio month rated. `coverage`: the last check of fund portfolios."""
    month, day = portfolio_month(now.date()), now.day
    if rated and rated >= month:
        return False, dt.timedelta(0), f"{month} portfolios are already rated"
    if day < FIRST_DAY:
        return False, dt.timedelta(0), f"ratings change from the {FIRST_DAY}th"
    c = coverage if coverage and coverage.get("month") == month else None
    if day < LAST_DAY and not (c and c.get("complete")):
        short = ", ".join(h["amc"] for h in c["houses"] if not h["in"]) if c else "nothing collected yet"
        return False, dt.timedelta(0), f"waiting for portfolios: {short}"
    a, b = (dt.datetime.combine(now.date(), t, IST) for t in QUIET)
    why = "every fund house is in" if c and c.get("complete") else f"the {LAST_DAY}th has come: funds without a new portfolio keep their last one"
    return True, b - now if a <= now < b else dt.timedelta(0), why


def _read(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _refreshed(now: dt.datetime) -> bool:
    """Judged by the commit on the branch, not by a green run: a run that skipped itself is green too."""
    since = dt.datetime.combine(now.date(), dt.time(5), IST).astimezone(dt.timezone.utc)
    r = subprocess.run(["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/commits?sha={os.environ['GITHUB_REF_NAME']}&since={since:%Y-%m-%dT%H:%M:%SZ}&per_page=100",
                        "--jq", ".[].commit.message"], capture_output=True, text=True)
    return any(x.startswith("Daily NAV refresh") for x in r.stdout.splitlines())


def main(kind: str) -> int:
    now = dt.datetime.now(IST)
    forced = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"      # a person, or the 09:00 check: start at once
    if forced:
        go, wait, why = True, dt.timedelta(0), "started by hand"
    elif kind == "daily":
        go, wait, why = daily(now, _refreshed(now))
    else:
        go, wait, why = monthly(now, (_read(STATE) or {}).get("portfolios"), _read(COVERAGE))
    print(f"{now:%a %d %b %H:%M} IST: {'go' if go else 'stop'}, {why}" + (f"; waiting {wait.total_seconds() / 60:.0f} minutes" if wait else ""), flush=True)
    time.sleep(wait.total_seconds())
    if wait and kind == "daily" and _refreshed(dt.datetime.now(IST)):        # someone started it by hand meanwhile
        go = False
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"go={str(go).lower()}\n")
    return 0


def mark_rated(month: str, today: dt.date | None = None) -> None:
    """Written by the rating run and committed with its results: later starts that month stop at once."""
    STATE.write_text(json.dumps({"portfolios": month, "rated_on": f"{today or dt.datetime.now(IST).date()}"}) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "rated":
        mark_rated(sys.argv[2])
    else:
        sys.exit(main(sys.argv[1]))
