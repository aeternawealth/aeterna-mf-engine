"""What fund houses paid the distributors AMFI lists, as a share of the money they look after. Feeds the example on /how-we-are-paid/.

    python tools/commission_average.py            # downloads AMFI's file for the year in site/data/commission.json
    python tools/commission_average.py 2025-2026  # a new year: run when AMFI puts it up (about August), then rebuild the site

Source: https://www.amfiindia.com/research-information/commission-disclosure (one PDF a year; rupees in lakh, GST included).
Every serial number must arrive, or nothing is written. Needs pdftotext (poppler-utils)."""
import json
import re
import statistics
import subprocess
import sys
import tempfile
import urllib.request
from datetime import date
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "site" / "data" / "commission.json"
URL = "https://portal.amfiindia.com/spages/ACDVol-{}.pdf"
AMT = r"(-?[\d,]+\.\d+|-)"
ROW = re.compile(r"^\s*(\d+)\s{2,}(.+?)\s+" + r"\s+".join([AMT] * 4) + r"\s+(-?[\d,.]+|-)\s*$")
START = re.compile(r"^\s*(\d+)\s{2,}\S.*\d")
num = lambda s: 0.0 if s == "-" else float(s.replace(",", ""))


def parse(text):
    """[(paid, average assets)] in lakh, one for each distributor; stops if a row is missing"""
    rows, seen = {}, set()
    for line in text.splitlines():
        if START.match(line):
            seen.add(int(START.match(line)[1]))
        m = ROW.match(line)
        if m:
            rows[int(m[1])] = (num(m[3]), num(m[6]))
    want = set(range(1, max(seen, default=0) + 1))
    if len(rows) < 1000 or set(rows) != want:
        raise SystemExit(f"expected {len(want)} rows, read {len(rows)}; missing {sorted(want - set(rows))[:10]}")
    return list(rows.values())


def summary(rows, year, url):
    paid, assets = sum(p for p, _ in rows), sum(a for _, a in rows)
    each = sorted(100 * p / a for p, a in rows if a and p)
    cut = statistics.quantiles(each, n=10)
    return {"year": year, "distributors": len(rows), "paid_crore": round(paid / 100), "assets_crore": round(assets / 100), "rate": round(100 * paid / assets, 4),
            "low": round(cut[0], 2), "high": round(cut[8], 2), "url": url, "read": date.today().isoformat()}


def main():
    year = sys.argv[1] if len(sys.argv) > 1 else json.loads(OUT.read_text())["year"]
    url = URL.format(year)
    with tempfile.TemporaryDirectory() as d:
        pdf = Path(d) / "a.pdf"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
            pdf.write_bytes(r.read())
        if pdf.read_bytes()[:4] != b"%PDF":
            raise SystemExit(f"{url} did not give a PDF")
        text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    s = summary(parse(text), year, url)
    OUT.write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()
