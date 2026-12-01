"""Coverage audit (Dec 2026): is every live mutual fund and every sizeable PMS strategy on the site?

Mutual funds: every scheme x plan in AMFI's NAVAll (data/raw/NAVAll.txt, or a path given) against site/data/funds.json,
matched by scheme code or by cleaned name + plan. Each one not on the site gets a reason: closed-ended, ETF, fund of
funds, IDCW option, stale NAV, debt/hybrid index fund, solution-oriented (retirement, children, life cycle), legacy
plan, or MISSING (a real gap to fix).
PMS: every strategy in APMI's latest month (data/pms/apmi_monthly.csv) against site/data/pms.json, with the reason a
strategy has no page (under Rs 100 crore, non-discretionary, under 3 years, cash or special situations), plus history
splits (a strategy whose track record was cut by a new APMI ID) and short records where APMI itself reports 3 years.

    python tools/coverage_audit.py [NAVAll.txt]      -> prints, and writes outputs/latest/coverage.md
"""
import datetime as dt
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


def _nk(n):
    n = re.sub(r"\(.*?\)", "", n.lower())
    n = re.sub(r"\b(fund|scheme|plan|option|growth|direct|regular|the)\b", "", n)
    return re.sub(r"[^a-z0-9]", "", n)


def mf(navall_path):
    f = json.loads((ROOT / "site/data/funds.json").read_text(encoding="utf-8"))
    site = {int(x["code"]) for x in f}
    sitek = {(_nk(x["name"]), x["plan_type"]) for x in f}
    rows, cat = [], None
    for ln in Path(navall_path).read_text(encoding="utf-8", errors="replace").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if ";" not in ln:
            if re.match(r"(Open|Close|Interval) Ended Schemes", ln):
                cat = ln
            continue
        p = ln.split(";")
        if not p[0].isdigit() or len(p) < 8:
            continue
        try:
            d = dt.datetime.strptime(p[7].strip(), "%d-%b-%Y").date()
        except ValueError:
            d = None
        full = " ".join(p[3:6]).lower()
        rows.append(dict(code=int(p[0]), name=p[3].strip(), full=full, plan="Direct" if "direct" in full else "Regular", cat=cat or "", date=d))
    latest = max(r["date"] for r in rows if r["date"])

    def why(r):
        c, n = r["cat"].lower(), r["full"]
        if not c.startswith("open ended"):
            return "Closed-ended or interval scheme"
        if r["date"] is None or (latest - r["date"]).days > 10:
            return "Stale NAV (merged or wound up)"
        if re.search(r"\betf\b|exchange traded", n):
            return "ETF"
        if "fund of fund" in c or "fof" in c or re.search(r"\bfof\b|fund of fund|off-?shore|feeder|gold (savings )?fund", n):
            return "Fund of funds (incl. overseas feeders, gold funds)"
        if re.search(r"idcw|dividend|income distribution|bonus|payout|reinvest", n):
            return "IDCW or bonus option"
        if re.search(r"retirement|children|life cycle", c):
            return "Solution-oriented (retirement, children, life cycle)"
        if re.search(r"index funds - (debt|hybrid)", c) or ("index" in n and re.search(r"\b(sdl|g-?sec|gilt|crisil|ibx|bond|aaa|debt)\b", n)):
            return "Debt or hybrid index fund"
        if re.search(r"segregated|retail|institutional|unclaimed", n):
            return "Legacy or segregated plan"
        return None
    schemes = defaultdict(list)
    for r in rows:
        schemes[(_nk(r["name"]), r["plan"])].append(r)
    res, gaps = Counter(), []
    for k, rs in schemes.items():
        if k in sitek or any(r["code"] in site for r in rs):
            res["On the site"] += 1
            continue
        w = [why(r) for r in rs]
        if all(w):
            res[Counter(w).most_common(1)[0][0]] += 1
        else:
            res["MISSING"] += 1
            gaps.append(next(r for r, x in zip(rs, w) if not x))
    return latest, res, gaps


def pms():
    import pandas as pd
    from pms_build import link_successors
    d = pd.read_csv(ROOT / "data/pms/apmi_monthly.csv")
    P = json.loads((ROOT / "site/data/pms.json").read_text(encoding="utf-8"))
    S = {s["id"]: s for s in P["strategies"]}
    last = d.month.max()
    L = d[d.month == last]
    out = {"month": last, "n": len(L), "aum": float(L.aum.sum()), "reasons": Counter(), "aum_r": Counter(), "big_unrated": [], "short_with_3y": []}
    for _, r in L.iterrows():
        s = S.get(r.iaid)
        k = ("Rated: has its own page" if s and s["rated"] else
             (s["why_unrated"].split(":")[0] if s and s["why_unrated"] else "Eligible: rated at the next review") if s else
             "Under Rs 100 crore (not tracked)")
        out["reasons"][k] += 1
        out["aum_r"][k] += float(r.aum) if r.aum == r.aum else 0.0
    _, remap = link_successors(d)
    out["linked"] = len(remap)
    for s in sorted(P["strategies"], key=lambda s: -s["aum"]):
        if not s["rated"] and s["aum"] >= 1000:
            out["big_unrated"].append(s)
        if not s["rated"] and s["why_unrated"].startswith("Less") and s["apmi"].get("r3y") is not None:
            out["short_with_3y"].append(s)
    return out


def main():
    nav = sys.argv[1] if len(sys.argv) > 1 else ROOT / "data/raw/NAVAll.txt"
    latest, res, gaps = mf(nav)
    o = pms()
    L = [f"# Coverage audit {dt.date.today()}", "", f"## Mutual funds (AMFI NAVAll, NAVs to {latest})", "",
         "| Scheme x plan | Count |", "|---|---:|"] + [f"| {k} | {v:,} |" for k, v in res.most_common()]
    L += ["", f"### Missing: {len(gaps)} (live, open-ended, growth, in a category we cover)", ""]
    L += [f"- {r['code']} {r['name']} ({r['plan']}): {re.sub(r'^Open Ended Schemes\s*\(?', '', r['cat']).rstrip(')')}" for r in gaps] or ["- none"]
    L += ["", f"## PMS (APMI {o['month']}: {o['n']:,} strategies, Rs {o['aum']:,.0f} crore)", "",
          "| Status | Strategies | Rs crore |", "|---|---:|---:|"]
    L += [f"| {k} | {v} | {o['aum_r'][k]:,.0f} |" for k, v in o["reasons"].most_common()]
    L += ["", f"History links (strategies renumbered by APMI after a change of company, joined): {o['linked']}", "",
          "### Rs 1,000 crore or more, not rated", ""]
    L += [f"- {s['manager']}: {s['name']}, Rs {s['aum']:,.0f} cr. {s['why_unrated'] or 'Eligible: rated at the next review'}" for s in o["big_unrated"]]
    L += ["", "### Short record here, but APMI reports a 3-year return (history held under another ID or name)", ""]
    L += [f"- {s['manager']}: {s['name']}, Rs {s['aum']:,.0f} cr, our record from {s['months'][0] if s['months'] else '-'}" for s in o["short_with_3y"]] or ["- none"]
    txt = "\n".join(L) + "\n"
    print(txt)
    (ROOT / "outputs/latest").mkdir(parents=True, exist_ok=True)
    (ROOT / "outputs/latest/coverage.md").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
