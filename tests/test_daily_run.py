"""The whole daily refresh, start to finish, on a small set of real schemes with made-up prices and no internet. A part can pass its own test
and still stop the run: on 29 Dec 2026 a check that crashed on an ordinary day kept the site on old prices for two days."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine import config as C, ingest  # noqa: E402

DAY = "2026-12-29"


@pytest.fixture(scope="module")
def home(tmp_path_factory):
    """a copy of the engine with its committed data, and prices of our own"""
    h = tmp_path_factory.mktemp("daily")
    for d in ("engine", "data/manual", "data/aum_hist"):
        if (ROOT / d).exists():
            shutil.copytree(ROOT / d, h / d, ignore=shutil.ignore_patterns("__pycache__"))
    month = sorted(p.parent.name for p in (ROOT / "data/holdings").glob("20??-??/holdings_valid.csv"))[-1]
    shutil.copytree(ROOT / "data/holdings" / month, h / "data/holdings" / month)
    shutil.copy(ROOT / "run_monthly.py", h)
    (h / "outputs/latest").mkdir(parents=True)
    shutil.copy(ROOT / "outputs/ratings_snapshot.csv", h / "outputs")
    (h / "data/raw").mkdir(parents=True)
    shutil.copy(ROOT / "data/raw/tri_groups.csv", h / "data/raw")
    text = (ROOT / "tests/data/navall_small.txt").read_text(encoding="utf-8")
    (h / "data/raw/NAVAll.txt").write_text(text, encoding="utf-8")
    codes = ingest.parse_navall(text).code.tolist()
    days, rng = pd.bdate_range("2015-01-01", DAY), np.random.default_rng(1)
    market = rng.normal(.0005, .01, len(days))
    walk = lambda k: 100 * np.exp(np.cumsum(market * k + rng.normal(0, .003, len(days))))
    pd.DataFrame({n: walk(1) for n in pd.read_csv(ROOT / "data/raw/tri_groups.csv").iloc[:, 0]}, index=days).to_csv(h / "data/raw/tri.csv")
    (h / C.NAV_DIR.relative_to(C.ROOT)).mkdir(parents=True)
    for c in codes:
        pd.DataFrame({"date": days, "nav": walk(.9).round(4)}).to_csv(h / C.NAV_DIR.relative_to(C.ROOT) / f"{c}.csv", index=False)
    return h


def run(home):
    return subprocess.run([sys.executable, "run_monthly.py", "--daily", "--offline"], cwd=home, capture_output=True, text=True, timeout=600)


def test_the_daily_refresh_runs_to_the_end(home):
    r = run(home)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-3000:]
    out = pd.read_csv(home / "outputs/latest/rankings.csv")
    assert len(out) > 80 and out.nav_date.max() == DAY
    assert json.loads((home / "outputs/latest/rankings.json").read_text())["funds"]
    r = run(home)                                       # the usual morning: yesterday's list is there and nothing is missing
    assert r.returncode == 0, r.stderr[-3000:]
    assert "have no figures today" not in r.stdout


def test_a_lost_plan_is_named_and_a_failed_source_saves_nothing(home):
    if not (home / "outputs/latest/rankings.csv").exists():
        run(home)
    had = (home / "outputs/latest/rankings.csv").read_bytes()
    navs = sorted((home / C.NAV_DIR.relative_to(C.ROOT)).glob("*.csv"))
    shown = set(pd.read_csv(home / "outputs/latest/rankings.csv").code)
    kept = {p: p.read_bytes() for p in navs if int(p.stem) in shown}
    for p in list(kept)[:40]:
        p.unlink()
    r = run(home)
    assert r.returncode != 0 and "Nothing is saved" in r.stderr
    assert (home / "outputs/latest/rankings.csv").read_bytes() == had
    for p in list(kept)[1:40]:
        p.write_bytes(kept[p])
    r = run(home)
    assert r.returncode == 0 and "1 live plans on the site have no figures today" in r.stdout, r.stdout[-800:] + r.stderr[-1500:]
