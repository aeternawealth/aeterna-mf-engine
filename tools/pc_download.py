"""The office command: collect portfolios from the fund houses that refuse GitHub's servers, on an ordinary computer (PC_SETUP.md).

    python tools/pc_download.py                              # last month, the fund houses still missing on GitHub
    python tools/pc_download.py --only whiteoak,union        # these fund houses
    python tools/pc_download.py --month 2026-11 --no-push    # keep the result on this computer

Runs the same downloaders as GitHub (engine/portfolios.py), reads any file dropped by hand into
data/holdings_inbox/<month>/<fund house>/, saves one small table per fund house in data/holdings/<month>/ and uploads those
tables. The next "Fund portfolios" run on GitHub picks them up. Safe to run again.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
REFUSE = ["navi", "union", "whiteoak"]      # refused GitHub's servers in every month of our logs (Sep to Nov 2026)


def git(*args, check=True):
    print("$ git", " ".join(args), flush=True)
    return subprocess.run(["git", *args], cwd=ROOT, check=check)


def missing(month: str) -> list[str]:
    """What GitHub's last check still lacked, else the fund houses known to refuse it."""
    from engine import portfolios as P
    p = P.OUT / "portfolio_coverage.json"
    c = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return [h["slug"] for h in c["houses"] if not h["in"]] if c.get("month") == month else REFUSE


def save_tables(month: str, slugs: list[str]) -> list[str]:
    """Download, read, and save one table per fund house. Returns those saved."""
    from engine import portfolios as P
    P.fetch(month, slugs)
    saved = []
    for s in slugs:
        raw = P.HOLD_DIR / month / "raw" / s
        files = P.inbox_files(s, month) + (sorted(raw.glob("*")) if raw.exists() else [])
        t, warn = P.read_files(s, month, files)
        print(*[f"  {s}: {w}" for w in warn], sep="\n", end="\n" if warn else "")
        if len(t):
            P.save_table(month, s, "office", t)
            saved.append(s)
        print(f"  {s}: {t['scheme'].nunique()} portfolios {'saved' if len(t) else '- nothing found'}")
    return saved


def main() -> int:
    from engine import portfolios as P
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default=P.previous_month())
    ap.add_argument("--only", help="fund houses, e.g. whiteoak,union")
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args()
    if not a.no_push:
        git("checkout", "--", "data/holdings", check=False)
        git("pull", "--rebase", "--autostash", "origin", "main")
    slugs = a.only.split(",") if a.only else missing(a.month)
    if not slugs:
        print(f"Nothing to do: GitHub has every fund house for {a.month}.")
        return 0
    saved = save_tables(a.month, slugs)
    if a.no_push or not saved:
        return 0 if saved else 1
    git("add", *[str(P.table_path(a.month, s, "office").relative_to(ROOT)) for s in saved])
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:
        git("commit", "-m", f"Office portfolios {a.month}: {', '.join(saved)}")
    git("checkout", "--", "data/holdings", check=False)      # the manifest: GitHub keeps its own
    for _ in range(3):      # GitHub may have pushed meanwhile
        if git("push", "origin", "HEAD:main", check=False).returncode == 0:
            print(f"Done: uploaded {', '.join(saved)} for {a.month}.")
            return 0
        git("pull", "--rebase", "--autostash", "origin", "main", check=False)
    print("UPLOAD FAILED: sign in once with: git push origin HEAD:main")
    return 2


if __name__ == "__main__":
    sys.exit(main())
