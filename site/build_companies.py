"""site/data/companies.json: every company our funds hold, with its plain name, what it does and its size.

    python site/build_companies.py          after the month's portfolios are in (monthly workflow)

The industry is the one most fund houses print beside the company in their own monthly portfolios (AMFI's list), folded into
fifteen everyday groups. Size is AMFI's half-yearly list (data/manual/amfi_mcap.xlsx). Read by site/sections/tracker.py."""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from family.lookthrough import company_key  # noqa: E402

OUT = ROOT / "site" / "data" / "companies.json"
# the first group whose words are in the industry's name
GROUPS = (("Banks", "bank"), ("Lenders and insurance", "financ|insur|capital market|fintech|nbfc|exchange"), ("Software and IT", r"software|\bit\b|information tech"), ("Medicines and hospitals", "pharma|health|biotech|hospital"),
          ("Cars and parts", "auto|vehicle|tyre"), ("Telecom and media", "telecom|media|entertain|print"), ("Power, oil and gas", "power|petrol|oil|gas|fuel|coal|utilit"),
          ("Food and household", "food|fmcg|beverage|personal prod|cigar|household|tobacco|agricultural prod"), ("Shops, travel and leisure", "retail|leisure|hotel|consumer service|e-commerce|restaurant"),
          ("Clothes and home goods", "textile|apparel|consumer durable|jewel|paint|footwear"), ("Building and property", "cement|construct|realty|real estate|building"),
          ("Chemicals and farm inputs", "chemical|fertili|agro"), ("Metals and mining", "metal|steel|mining|mineral"), ("Transport", "transport|logistic|airline|port|rail|shipping"),
          ("Machines and defence", "electrical|industrial|engineer|aerospace|defen|machin|capital good"))


def group(industry):
    s = str(industry).lower()
    return next((g for g, words in GROUPS if re.search(words, s)), "Other")


def plain(name):
    """'HDFC Bank Ltd.' and 'Adani Ports and Special Economic Zone Li' as people say them"""
    n = re.sub(r"\s+", " ", str(name)).strip(" .*#@^$£-")
    n = re.sub(r"\s*\((formerly|erstwhile)[^)]*\)?|\s*[-–]?\s*(eq(uity)?\s*(shares?)?|fully paid.*|partly paid.*)$", "", n, flags=re.I)
    n = re.sub(r"\s*\b(limited|ltd)\b\.?\s*[\[(].*$", "", n, flags=re.I)
    n = re.sub(r"[\s,]+(limited|ltd|limite|limit|limi|lim|li|l)\.?$", "", n, flags=re.I).strip(" .,-")
    if n.isupper() and (" " in n or len(n) > 6):
        n = n.title()
    n = re.sub(r"(?<=\s)(Of|And|The)(?=\s)", lambda m: m[1].lower(), n).replace("AXIS", "Axis")
    return n.replace("(India)", "India").replace(" & ", " and ")


def main():
    from engine import portfolios as P
    month = sorted(p.name for p in (ROOT / "data" / "holdings").glob("20??-??"))[-1]
    seen, _ = P.load(month, log=lambda *a: None)
    ind, nm = defaultdict(Counter), defaultdict(Counter)
    for _titles, df, *_ in seen:
        col = next((c for c in df.columns if "industry" in c), None)
        for r in df.to_dict("records"):
            k = company_key(r.get("isin"))
            if k:
                nm[k][plain(r.get("name", r.get("security", "")))] += 1
                if col and re.search(r"[a-z]{3}", str(r[col]).lower()) and str(r[col]).lower() != "nan":
                    ind[k][group(r[col])] += 1
    m = pd.read_excel(ROOT / "data" / "manual" / "amfi_mcap.xlsx", header=1)
    cat = next(c for c in m.columns if str(c).startswith("Categorization"))
    cap = {company_key(i): (plain(n), str(c)[0]) for i, n, c in zip(m["ISIN"], m["Company name"], m[cat]) if company_key(i)}
    was = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    out = {}
    for k in sorted(set(nm) | set(ind)):
        words = Counter({g: n for g, n in ind[k].items() if g != "Other"}) or ind[k]
        n = cap.get(k, ("",))[0] or next((x for x, _ in nm[k].most_common() if x), "") or was.get(k, ["", "", ""])[0]
        out[k] = [n, words.most_common(1)[0][0] if words else was.get(k, ["", "Other", ""])[1], cap.get(k, ("", ""))[1]]
    if len(out) < 1200:
        raise SystemExit(f"companies: only {len(out)} found for {month}, expected about 1,700. The old file stays.")
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"companies: {len(out)} for {month}, {sum(v[1] == 'Other' for v in out.values())} without a group, {sum(not v[2] for v in out.values())} not on AMFI's size list, {sum(not v[0] for v in out.values())} without a name")


if __name__ == "__main__":
    main()
