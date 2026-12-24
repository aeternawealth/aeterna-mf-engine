"""Capital gains statement for one financial year from a CAS, as an Excel workbook a CA can file from.

    python tools/cg_statement.py clients/x/cas.pdf --fy 2025-26                # asks for the CAS password
    CAS_PASSWORD=... python tools/cg_statement.py clients/x/cas.pdf --fy 2025-26 --out clients/x/cg.xlsx

Sheets: Summary (totals by head, with the quarterly split the return asks for), 112A (lot by lot, in the order of
Schedule 112A's columns), All lots, Notes. The CAS needs the detailed, since-inception statement.
Output goes to clients/ by default (git-ignored): no CAS, PAN or client file ever enters the repository."""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from openpyxl import Workbook                                      # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill            # noqa: E402
from openpyxl.utils import get_column_letter                        # noqa: E402

from rebalance import config as C                                  # noqa: E402
from rebalance import gains as G                                   # noqa: E402

INR = '#,##0;[Red]-#,##0'
INR2 = '#,##0.00;[Red]-#,##0.00'
HEAD = Font(bold=True, color="FFFFFF")
FILL = PatternFill("solid", fgColor="0B4A3C")
BOLD = Font(bold=True)


def _header(ws, row, cols):
    for i, c in enumerate(cols, 1):
        x = ws.cell(row=row, column=i, value=c)
        x.font, x.fill = HEAD, FILL
        x.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[row].height = 48


def _widths(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def section_note(fy: str) -> str:
    if int(fy[:4]) >= 2026:
        return ("Tax year 2026-27 onwards falls under the Income-tax Act, 2025. Section numbers in brackets are the "
                "Income-tax Act, 1961 ones, for reference; map them to the 2025 Act's return schedule.")
    return "Sections are those of the Income-tax Act, 1961."


def write(st: G.Statement, path: Path, prepared_by: str = "Aeterna Wealth") -> None:
    wb = Workbook()
    t = st.totals()

    ws = wb.active
    ws.title = "Summary"
    ws["A1"] = f"Capital gains on mutual funds, FY {st.fy}"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"{st.investor}  PAN {st.pan_masked}" if st.pan_masked else st.investor
    ws["A3"] = f"Prepared from the investor's CAS on {date.today():%d %b %Y} by {prepared_by}. {section_note(st.fy)}"
    ws["A3"].alignment = Alignment(wrap_text=True)
    ws.merge_cells("A3:J3")
    ws.row_dimensions[3].height = 32
    cols = ["Head", "Section (1961 Act)", "Sale value", "Cost (after grandfathering / indexation)", "Gain or loss",
            *[f"Gain {q}" for q in G.QUARTERS]]
    _header(ws, 5, cols)
    r = 6
    for k, (label, sec) in G.HEADS.items():
        x = t[k]
        if not x["sale"]:
            continue
        ws.append([label, sec, x["sale"], x["cost"], x["gain"], *x["q"]])
        for c in range(3, 11):
            ws.cell(row=r, column=c).number_format = INR
        r += 1
    if r == 6:
        ws.append(["No redemptions or switches out in this financial year."])
        r += 1
    r += 1
    ex = C.TAX["equity"]["ltcg_exempt"]
    notes = [
        f"Long-term gains on equity-oriented funds are shown before the yearly exemption of Rs {ex:,.0f}, which is "
        "shared with listed shares and applied in the return.",
        "Losses are shown as negative figures; set-off and carry-forward are applied in the return.",
        "STT is not deductible and is listed separately on the 'All lots' sheet. Stamp duty is part of the cost.",
    ]
    if st.fy == "2024-25":
        sp = st.split_by_cutoff()
        notes.insert(0, "FY 2024-25: equity rates changed on 23 Jul 2024. Short-term: before Rs {:,.0f}, from Rs {:,.0f}. "
                        "Long-term: before Rs {:,.0f}, from Rs {:,.0f}.".format(*sp["equity_st"], *sp["equity_lt"]))
    for n in notes:
        ws.cell(row=r, column=1, value=n).alignment = Alignment(wrap_text=True)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=10)
        ws.row_dimensions[r].height = 30
        r += 1
    _widths(ws, [44, 14, 14, 18, 14, 13, 13, 13, 13, 13])

    # Schedule 112A, lot by lot
    ws = wb.create_sheet("112A")
    cols = ["Acquired before 1 Feb 2018?", "Transferred before 23 Jul 2024?", "ISIN", "Scheme", "Units",
            "Sale price per unit", "Full value of consideration", "Cost of acquisition without indexation",
            "Cost of acquisition (higher of actual cost and the lower of FMV and sale value)",
            "FMV per unit on 31 Jan 2018", "Total FMV on 31 Jan 2018", "Expenditure on transfer", "Total deductions",
            "Balance (gain)"]
    _header(ws, 1, cols)
    for x in (y for y in st.rows if y.head == "equity_lt"):
        be = x.purchase_date <= G.GRANDFATHER
        fmv_total = (x.fmv_nav or 0) * x.units if be else None
        ws.append(["Yes" if be else "No", "Yes" if x.sale_date < G.CUTOFF else "No", x.isin, x.scheme, x.units,
                   x.sale_value / x.units if x.units else 0, x.sale_value, x.cost, x.basis,
                   x.fmv_nav if be else None, fmv_total, 0, x.basis, x.gain])
    for row in ws.iter_rows(min_row=2):
        row[4].number_format = "#,##0.000"
        for c in (5, 9):
            row[c].number_format = "#,##0.0000"
        for c in (6, 7, 8, 10, 11, 12, 13):
            row[c].number_format = INR2
    _widths(ws, [12, 12, 15, 46, 11, 12, 15, 15, 18, 12, 15, 11, 15, 14])

    # every matched lot
    ws = wb.create_sheet("All lots")
    cols = ["Scheme", "Folio", "ISIN", "Tax class", "Head", "Bought", "Sold", "Days held", "Units", "Cost incl. stamp duty",
            "Cost used", "Sale value", "Gain or loss", "STT", "Quarter", "Note"]
    _header(ws, 1, cols)
    for x in sorted(st.rows, key=lambda y: (y.scheme, y.sale_date, y.purchase_date)):
        ws.append([x.scheme, x.folio, x.isin, x.tax_class, G.HEADS[x.head][0], x.purchase_date, x.sale_date, x.days,
                   x.units, x.cost, x.basis, x.sale_value, x.gain, x.stt, G.QUARTERS[x.quarter], x.note])
    for row in ws.iter_rows(min_row=2):
        row[5].number_format = row[6].number_format = "dd-mmm-yyyy"
        row[8].number_format = "#,##0.000"
        for c in (9, 10, 11, 12, 13):
            row[c].number_format = INR2
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    _widths(ws, [46, 14, 15, 9, 34, 12, 12, 9, 11, 14, 14, 14, 14, 9, 16, 40])

    ws = wb.create_sheet("Notes")
    lines = [
        "How this statement is built",
        "Each redemption or switch-out is matched to the earliest units bought (first in, first out), as the law requires.",
        "Equity-oriented funds (65%+ Indian equity, incl. arbitrage and ELSS): long term after 12 months; units bought "
        "on or before 31 Jan 2018 use the 31 Jan 2018 NAV (grandfathering).",
        "Debt funds bought on or after 1 Apr 2023: short term at the slab rate whatever the holding period.",
        "Other funds (debt bought before 1 Apr 2023, 35-65% equity hybrids, gold, overseas funds): sold on or after "
        "23 Jul 2024, long term after 24 months at 12.5% without indexation; sold before, long term after 36 months at "
        "20% with indexation.",
        f"Tax rules last checked {C.TAX_CHECKED:%d %b %Y}. {section_note(st.fy)}",
        "Check against the capital gains statements from CAMS and KFintech before filing. Prepared to support the "
        "return; the filer remains responsible for it.",
        "",
        "Points to check for this investor",
        *st.warnings,
    ]
    for i, n in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=n)
        c.alignment = Alignment(wrap_text=True)
        if n in ("How this statement is built", "Points to check for this investor"):
            c.font = BOLD
    ws.column_dimensions["A"].width = 120
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cas", help="detailed CAS PDF from CAMS or KFintech")
    ap.add_argument("--fy", required=True, help="financial year, e.g. 2025-26")
    ap.add_argument("--out", help="output .xlsx (default: clients/<investor>/capital_gains_FY<fy>.xlsx)")
    a = ap.parse_args()
    pw = os.environ.get("CAS_PASSWORD") or getpass.getpass("CAS password: ")
    st = G.from_cas_pdf(a.cas, pw, a.fy)
    slug = "".join(ch if ch.isalnum() else "-" for ch in (st.investor or "investor").lower()).strip("-")
    out = Path(a.out) if a.out else ROOT / "clients" / slug / f"capital_gains_FY{a.fy}.xlsx"
    write(st, out)
    t = st.totals()
    print(f"{st.investor}: FY {st.fy}, {len(st.rows)} lots sold")
    for k, (label, _) in G.HEADS.items():
        if t[k]["sale"]:
            print(f"  {label:<58} gain {t[k]['gain']:>14,.0f}")
    for w in st.warnings:
        print("  check:", w)
    print(f"workbook: {out}")


if __name__ == "__main__":
    main()
