"""Capital gains statement for one financial year from a CAS, as an Excel workbook a CA can file from.

    python tools/cg_statement.py clients/x/cas.pdf --fy 2025-26                # asks for the CAS password
    CAS_PASSWORD=... python tools/cg_statement.py clients/x/cas.pdf --fy 2025-26 --out clients/x/cg.xlsx

Sheets: Summary (totals by head, with the quarterly split the return asks for), 112A (the Schedule 112A rows, exactly
as in the upload CSV), All lots, IDCW (other sources) (dividends paid out or reinvested, with TDS), Notes. The CAS needs
the detailed, since-inception statement.

For FY 2025-26 (AY 2026-27) a second file, `<workbook name>_112A.csv`, is written in the Schedule 112A CSV upload
layout of the AY 2026-27 utilities (ITR-2 V1.3 by default, `--itr 3` for the ITR-3 V1.2 header). The layout was taken
from a GitHub mirror of the utilities: re-check it against the template on incometax.gov.in before a firm files with it.
The CSV holds only the header and data rows (the utility reads every line after the header as data), so this note
lives in the workbook and here, not in the CSV.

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
from rebalance.plan import inr                                     # noqa: E402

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


# Schedule 112A CSV headers, byte for byte as in the AY 2026-27 utilities' templates (ITR-2 utility V1.3
# "112A & 115AD/CSV_112A.csv"; ITR-3 utility V1.2 "112A & 115AD/CSV_112A and 115AD.csv"), taken from a GitHub mirror of
# the utilities. RE-CHECK AGAINST THE TEMPLATE ON incometax.gov.in BEFORE A FIRM FILES WITH IT. Both utilities skip the
# header line and read 14 comma-separated columns from every following CRLF-terminated line; rules in
# rebalance/gains.py (schedule_112a).
HEADER_112A = {
    "ITR-2": ('"Share/Unit acquired (On or before / after 31st Jan 2018)\n(Col 1a)","ISIN Code\n(Col 2)",'
              '"Name of the Share/Unit \n(Col 3)","No. of Shares/Units \n(Col 4)","Sale-price per Share/Unit \n(Col 5)",'
              '"Full Value of Consideration\nIf shares/units are acquired on or before 31st January, 2018 (Total Sale '
              'Value) (4*5) or  If  shares/units are acquired after 31st January, 2018 - Please enter Full Value of '
              'Consideration\n(Col 6)","Cost of acquisition without indexation (higher of 8 or 9 )\n(Col 7)",'
              '"Cost of acquisition\n(Col 8)","If the long term capital asset was acquired before 01.02.2018, Lower of '
              '6 & 11\n(Col 9)","Fair Market Value per share/unit as on 31st January,2018\n(Col 10)","Total Fair Market '
              'Value as on 31st January, 2018 of capital asset as per section 55(2)(ac)- (4*10)\n(Col 11)",'
              '"Expenditure wholly and exclusively in connection with transfer\n(Col 12)","Total deductions (7+12)\n'
              '(Col 13)","Balance (6-13)  Item 7(a) of LTCG Schedule of ITR2\n(Col 14)"\r\n'),
    "ITR-3": ('Share/Unit acquired(1a),ISIN Code(2),Name of the Share/Unit(3),No. of Shares/Units(4),Sale-price per '
              'Share/Unit(5),Full Value of Consideration(Total Sale Value)(6) = 4 * 5,Cost of acquisition without '
              'indexation(7),Cost of acquisition(8),If the long term capital asset was acquired before 01.02.2018(9),'
              '"Fair Market Value per share/unit as on 31st January,2018(10)",Total Fair Market Value of capital asset as '
              'per section 55(2)(ac)(11) = 4 * 10,Expenditure wholly and exclusively in connection with transfer(12),'
              'Total deductions(13) = 7 + 12,Balance(14) = 6 - 13\r\n'),
}
COLS_112A = ("1a", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14")
LAYOUT_NOTE = ("Schedule 112A layout: AY 2026-27 ITR-2 utility V1.3 / ITR-3 utility V1.2 CSV template, taken from a "
               "GitHub mirror of the utilities. Re-check the template on incometax.gov.in before filing with it, and "
               "import the CSV into the utility on a test return first.")


def _cell(v) -> str:
    """CSV text: blank for None, whole rupees as integers, quantities with up to 4 decimals and no trailing zeros"""
    if v is None:
        return ""
    if isinstance(v, int):
        return str(v)
    if hasattr(v, "quantize"):
        t = format(v.quantize(G._Q4), "f")
        return t.rstrip("0").rstrip(".") if "." in t else t
    return str(v)


def csv_112a(st: G.Statement, itr: str = "ITR-2") -> bytes:
    """the Schedule 112A upload CSV for FY 2025-26 (AY 2026-27): the template's header, then one CRLF-terminated line
    per row. Refuses other years: FY 2024-25 had a column 1b; FY 2026-27 falls under the Income-tax Act, 2025."""
    if st.fy != G.SCHEDULE_112A_FY:
        raise ValueError(f"The Schedule 112A CSV is built for FY {G.SCHEDULE_112A_FY} (AY 2026-27) only, not FY {st.fy}: "
                         "the layout differs by year. Use the workbook's 112A sheet as working papers instead.")
    if itr not in HEADER_112A:
        raise ValueError(f"itr must be one of {', '.join(HEADER_112A)}")
    lines = [HEADER_112A[itr]]
    for r in G.schedule_112a(st).rows:
        cells = [_cell(r[k]) for k in COLS_112A]
        if any("," in c or '"' in c or "\n" in c or "\r" in c for c in cells):    # the utility splits on commas
            raise ValueError(f"Schedule 112A row cannot be written as plain CSV: {cells}")
        lines.append(",".join(cells) + "\r\n")
    return "".join(lines).encode("ascii")


def write_112a_csv(st: G.Statement, path: Path, itr: str = "ITR-2") -> None:
    data = csv_112a(st, itr)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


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
        f"Long-term gains on equity-oriented funds are shown before the yearly exemption of {inr(ex)}, which is "
        "shared with listed shares and applied in the return.",
        "Losses are shown as negative figures; set-off and carry-forward are applied in the return.",
        "STT is not deductible and is listed separately on the 'All lots' sheet. Stamp duty is part of the cost.",
    ]
    if st.fy == "2024-25":
        sp = st.split_by_cutoff()
        notes.insert(0, "FY 2024-25: equity rates changed on 23 Jul 2024. Short-term: before {}, from {}. "
                        "Long-term: before {}, from {}.".format(*map(inr, (*sp["equity_st"], *sp["equity_lt"]))))
    for n in notes:
        ws.cell(row=r, column=1, value=n).alignment = Alignment(wrap_text=True)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=10)
        ws.row_dimensions[r].height = 30
        r += 1
    _widths(ws, [44, 14, 14, 18, 14, 13, 13, 13, 13, 13])

    # Schedule 112A: the same rows as the upload CSV
    ws = wb.create_sheet("112A")
    cols = ["Acquired on or before 31 Jan 2018 (BE) or after (AE) (col 1a)", "ISIN (col 2)", "Name (col 3)",
            "Units (col 4)", "Sale price per unit (col 5)", "Full value of consideration (col 6)",
            "Cost of acquisition without indexation: higher of 8 and 9 (col 7)", "Cost of acquisition (col 8)",
            "Acquired before 1 Feb 2018: lower of 6 and 11 (col 9)", "FMV per unit on 31 Jan 2018 (col 10)",
            "Total FMV on 31 Jan 2018: 4 x 10 (col 11)", "Expenditure on transfer (col 12)",
            "Total deductions: 7 + 12 (col 13)", "Balance: 6 - 13 (col 14)"]
    _header(ws, 1, cols)
    sch = G.schedule_112a(st)
    for x in sch.rows:
        ws.append([float(x[k]) if hasattr(x[k], "quantize") else x[k] for k in COLS_112A])
    for row in ws.iter_rows(min_row=2):
        for c in (3, 4, 7, 9, 11):
            row[c].number_format = "#,##0.0000"
        for c in (5, 6, 8, 10, 12, 13):
            row[c].number_format = INR
    r = ws.max_row + 2
    for n in [LAYOUT_NOTE, "AE: every lot bought after 31 Jan 2018 goes into one consolidated row (ISIN INNOTREQUIRD, "
              "name CONSOLIDATED). BE: one row per lot, with its 31 Jan 2018 NAV.", *sch.excluded, *sch.warnings]:
        ws.cell(row=r, column=1, value=n).alignment = Alignment(wrap_text=True)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=14)
        ws.row_dimensions[r].height = 30
        r += 1
    _widths(ws, [14, 15, 46, 12, 12, 15, 15, 15, 15, 12, 15, 11, 15, 14])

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

    # IDCW (dividends): income from other sources
    ws = wb.create_sheet("IDCW (other sources)")
    ws["A1"] = f"IDCW (dividends) from mutual funds, FY {st.fy}: income from other sources, not capital gains"
    ws["A1"].font = Font(bold=True, size=12)
    _header(ws, 3, ["Scheme", "Folio", "ISIN", "Date", "Paid out or reinvested", "Amount (as shown in the CAS)",
                    "TDS (as shown in the CAS)", "Advance-tax period"])
    for x in st.dividends:
        ws.append([x.scheme, x.folio, x.isin, x.date, x.kind, x.amount, x.tds, G.QUARTERS[x.quarter]])
    dt = st.dividend_totals()
    if st.dividends:
        ws.append(["Total", None, None, None, None, dt["amount"], dt["tds"], None])
        ws.cell(row=ws.max_row, column=1).font = BOLD
    else:
        ws.append(["No IDCW paid out or reinvested in this financial year."])
    for row in ws.iter_rows(min_row=4):
        row[3].number_format = "dd-mmm-yyyy"
        for c in (5, 6):
            row[c].number_format = INR2
    r = ws.max_row + 2
    ws.cell(row=r, column=1, value="By advance-tax period").font = BOLD
    for i, q in enumerate(G.QUARTERS):
        ws.cell(row=r + 1 + i, column=1, value=q)
        ws.cell(row=r + 1 + i, column=6, value=dt["q"][i]).number_format = INR2
    r += 7
    for n in ["Reinvested IDCW is income too: the reinvested amount is also the cost of the units it bought.",
              "Schedule OS needs the gross IDCW (before TDS). Check whether the CAS amount is gross or net of TDS "
              "against Form 26AS / AIS (TDS-194K and SFT-018 dividend rows) before filing; claim the TDS in the return."]:
        ws.cell(row=r, column=1, value=n).alignment = Alignment(wrap_text=True)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
        ws.row_dimensions[r].height = 30
        r += 1
    _widths(ws, [46, 14, 15, 12, 14, 16, 14, 18])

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
        LAYOUT_NOTE,
        "Only equity-oriented funds go into Schedule 112A. Gold and silver funds, funds of funds, overseas funds, "
        "debt funds and specified mutual funds never do.",
        "Purchase and redemption reversals (bounced SIPs, rejected redemptions) cancel the transaction they undo before "
        "units are matched.",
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
    ap.add_argument("--itr", choices=("2", "3"), default="2", help="header of the 112A CSV: ITR-2 (default) or ITR-3")
    a = ap.parse_args()
    pw = os.environ.get("CAS_PASSWORD") or getpass.getpass("CAS password: ")
    try:
        st = G.from_cas_pdf(a.cas, pw, a.fy)
    except ValueError as e:              # demat or summary CAS, partial period: the message says what to send instead
        sys.exit(f"{a.cas}: {e}")
    slug = "".join(ch if ch.isalnum() else "-" for ch in (st.investor or "investor").lower()).strip("-")
    out = Path(a.out) if a.out else ROOT / "clients" / slug / f"capital_gains_FY{a.fy}.xlsx"
    write(st, out)
    t = st.totals()
    print(f"{st.investor}: FY {st.fy}, {len(st.rows)} lots sold")
    for k, (label, _) in G.HEADS.items():
        if t[k]["sale"]:
            print(f"  {label:<58} gain {inr(t[k]['gain']):>14}")
    if st.dividends:
        dt = st.dividend_totals()
        print(f"  {'IDCW (income from other sources)':<58}      {inr(dt['amount']):>14}  TDS {inr(dt['tds'])}")
    for w in st.warnings:
        print("  check:", w)
    print(f"workbook: {out}")
    if st.fy == G.SCHEDULE_112A_FY:
        csv_path = out.with_name(out.stem + "_112A.csv")
        write_112a_csv(st, csv_path, itr=f"ITR-{a.itr}")
        print(f"Schedule 112A CSV (ITR-{a.itr}): {csv_path}")
        print(f"  {LAYOUT_NOTE}")
    else:
        print(f"Schedule 112A CSV: not written (built for FY {G.SCHEDULE_112A_FY} only); see the workbook's 112A sheet.")


if __name__ == "__main__":
    main()
