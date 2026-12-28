"""Made-up statements laid out as the registrars and depositories lay them out, drawn as real, locked PDFs.
Everyone in them is invented; the ISINs are real funds and companies so prices can be found."""
import random
from datetime import date

from reportlab.lib.pagesizes import A4
from reportlab.lib.pdfencrypt import StandardEncryption
from reportlab.pdfgen import canvas

FONT = "Helvetica"


def inr(x, d=2):
    s = f"{abs(x):,.{d}f}"
    a, _, b = s.replace(",", "").partition(".")
    if len(a) > 3:
        h, t = a[:-3], a[-3:]
        a = ",".join(([h[:len(h) % 2]] if len(h) % 2 else []) + [h[i:i + 2] for i in range(len(h) % 2, len(h), 2)] + [t])
    s = a + ("." + b if d else "")
    return f"({s})" if x < 0 else s


class Page:
    shadow = False

    def __init__(self, path, password):
        self.c = canvas.Canvas(str(path), pagesize=A4, encrypt=StandardEncryption(password, ownerPassword="owner", canPrint=1))
        self.y, self.top, self.stamp, self.pages = 800, None, "", 0

    def put(self, x, text, right=False, y=None, size=7):
        self.c.setFont(FONT, size)
        y = self.y if y is None else y
        (self.c.drawRightString if right else self.c.drawString)(x, y, text)
        if self.shadow:                                 # some statements draw every word twice, the second a point away
            (self.c.drawRightString if right else self.c.drawString)(x + 1, y - .9, text)

    def down(self, d=10, need=0):
        self.y -= d
        if self.y < 50 + need:
            self.new()

    def edge(self):
        """the code the registrars stamp down the edge of every page, turned on its side: whole on one page, letter by letter on the next"""
        self.pages += 1
        if not self.stamp:
            return
        for x in (12, 572):
            self.c.saveState()
            self.c.translate(x, 60)
            self.c.rotate(90)
            self.c.setFont(FONT, 7)
            if self.pages % 2:
                self.c.drawString(0, 0, self.stamp * 8)
            else:
                for i, ch in enumerate(self.stamp * 8):
                    self.c.drawString(i * 5.5, 0, ch)
            self.c.restoreState()

    def new(self):
        self.edge()
        self.c.showPage()
        self.y = 800
        if self.top:
            self.top()

    def save(self):
        self.edge()
        self.c.showPage()
        self.c.save()


def cams(path, password, name, funds, start="01-Jan-1990", end="24-Dec-2026", kfin=False):
    """funds: [{amc, folio, code, name, isin, open, rows: [(date, text, amount, units, price)], nav, cost}]. Returns what it holds"""
    p = Page(path, password)
    p.stamp = "KFINCASWS-1.017 Version:V3.4 Live-1017 " if kfin else "CAMSCASWS-1.017 Version:V3.4 Live-1017 "
    p.put(230, "Consolidated Account Statement", size=11)
    p.down(14)
    p.put(250, f"{start} To {end}")
    p.down(16)
    p.put(20, "Email Id: someone@example.com")
    p.put(300, "This Consolidated Account Statement is brought to you as an investor friendly initiative")
    p.down(12)
    p.put(20, name)
    p.put(300, "by CAMS and KFintech, and lists the transactions in Mutual Funds")
    for ln in ("12 Some Street", "NEW DELHI - 110001", "Mobile: +910000000000"):
        p.down(9)
        p.put(20, ln)

    def head():
        p.put(5, "KFINCASWS-1" if kfin else "CAMSCASWS-1", y=5)
        p.put(20, "Date"), p.put(75, "Transaction")
        for x, w in ((340, "Amount"), (410, "Units"), (475, "Price"), (550, "Unit")):
            p.put(x, w, True)
        p.y -= 8
        p.put(340, "(INR)", True), p.put(475, "(INR)", True), p.put(550, "Balance", True)
        p.y -= 12
    p.down(20)
    head()
    p.top = head
    held, amc = [], None
    for f in funds:
        p.down(14, 90)
        if f["amc"] != amc:
            amc = f["amc"]
            p.put(20, amc, size=9)
            p.down(12)
        p.put(20, f"Folio No: {f['folio']}")
        p.put(300, "PAN: ABCDE1234F KYC: OK PAN: OK")
        p.down(9)
        p.put(20, name)
        p.down(9)
        if f.get("wrap"):                               # the ISIN breaks behind the registrar's label
            p.put(20, f"{f['code']}-{f['name']} - ISIN: {f['isin'][:7]}")
            p.put(480, "Registrar : CAMS")
            p.down(8)
            p.put(20, f"{f['isin'][7:]}(Advisor: ARN-0001)")
        else:
            p.put(20, f"{f['code']}-{f['name']} (formerly Old Name Fund) - ISIN: {f['isin']}(Advisor: ARN-0001)")
            p.put(480, "Registrar : " + ("KFINTECH" if kfin else "CAMS"))
        p.down(9)
        p.put(20, "Nominee 1: SOMEONE ELSE Nominee 2: Nominee 3:")
        p.down(9)
        bal = f.get("open", 0)
        p.put(340, f"Opening Unit Balance: {bal:.3f}")
        for d, text, amt, units, price in f["rows"]:
            p.down(11)
            p.put(20, d.strftime("%d-%b-%Y"))
            if kfin:                                    # its dates are printed twice, a hair apart
                p.put(20, d.strftime("%d-%b-%Y"), y=p.y - .7)
            if len(text) > 55:
                p.put(75, text[:55])
                p.put(75, text[55:].strip(), y=p.y - 7.5)
            else:
                p.put(75, text)
            if amt is not None:
                p.put(340, inr(amt), True)
            if units is not None:
                bal = round(bal + units, 3)
                p.put(410, inr(units, 3), True), p.put(475, inr(price, 4), True), p.put(550, inr(bal, 3), True)
            if len(text) > 55:
                p.down(7.5)
        p.down(12)
        p.put(20, f"Closing Unit Balance: {inr(bal, 3)}")
        p.put(170, f"NAV on {end}: INR {inr(f['nav'], 4)}")
        p.put(300, f"Total Cost Value: {inr(f.get('cost', 0))}")
        p.put(430, f"Market Value on {end}: INR {inr(bal * f['nav'])}")
        p.down(9)
        p.put(20, "Entry Load - NIL Exit Load - 1% if redeemed within 01-Jan-2020 to 1 year")
        held.append((f["isin"], bal, round(bal * f["nav"], 2)))
    p.save()
    return held


def summary(path, password, name, folios, day="24-Dec-2026"):
    """the registrars' short statement: one line a fund, no entries. folios: [(isin, name, folio, units, avg, nav)]"""
    p = Page(path, password)
    p.stamp = "CAMSCASWS-1.017 Version:V3.4 Live-1017 "
    p.put(230, "Consolidated Account Summary", size=11)
    p.down(14)
    p.put(250, f"As on {day}")
    p.down(20)
    p.put(20, "Email Id: someone@example.com")
    p.down(12)
    p.put(20, name)
    p.down(20)
    for x, w in ((15, "Folio No."), (60, "ISIN"), (110, "Scheme Name"), (560, "Registrar")):
        p.put(x, w, size=5)
    for x, w in ((330, "Cost Value"), (390, "Unit Balance"), (440, "NAV Date"), (490, "NAV"), (550, "Market Value")):
        p.put(x, w, True, size=5)
    for isin, n, fo, u, avg, nav in folios:
        p.down(16)
        p.put(15, fo, size=5), p.put(60, isin, size=5), p.put(110, "ABC-" + n, size=5), p.put(560, "CAMS", size=5)
        for x, w in ((330, inr(u * avg)), (390, inr(u, 3)), (440, day), (490, inr(nav, 4)), (550, inr(round(u * nav, 2)))):
            p.put(x, w, True, size=5)
    p.down(16)
    p.put(15, "Total", size=5), p.put(550, inr(sum(round(u * v, 2) for *_, u, _a, v in folios)), True, size=5)
    p.save()


def depository(path, password, name, shares, funds, folios, bonds=(), end="30-Nov-2026", cdsl=False, shadow=False, nps=()):
    """shares, funds: [(isin, name, units, price)], folios: [(isin, name, folio, units, avg, nav)]"""
    p = Page(path, password)
    p.shadow = shadow
    who = "Central Depository Services (India) Limited" if cdsl else "NSDL Consolidated Account Statement"
    p.put(200, who, size=10)
    p.down(14)
    if cdsl:
        p.put(120, "CONSOLIDATED ACCOUNT STATEMENT (CAS) FOR SECURITIES HELD IN DEMAT")
        p.down(14)
    p.put(60, f"Statement for the period from 01-Nov-2026 to {end}")
    p.down(14)
    p.new()
    tot = sum(round(u * x, 2) for _, _, u, x in [*shares, *funds, *bonds]), sum(round(u * n, 2) for *_, u, _a, n in folios)
    every = sum(tot) + round(sum(u * x for _, _, u, x in nps), 2)
    p.put(20, "In the single name of")
    p.down(12)
    p.put(20, f"{name} (PAN:ABXXXXXX4F)")
    p.down(12)
    p.put(20, "CDSL Demat Account" if cdsl else "NSDL Demat Account"), p.put(150, "SOME BROKER LIMITED DP ID:IN300000 Client ID:10000001"), p.put(560, inr(tot[0]), True)
    p.down(12)
    p.put(20, "Mutual Fund Folios"), p.put(150, f"{len(folios)} Folios"), p.put(560, inr(tot[1]), True)
    p.down(12)
    p.put(400, "Grand Total"), p.put(560, inr(every), True)
    if cdsl:                                            # the first page speaks of NPS, then prints the value of everything
        p.down(20)
        p.put(20, "Demat Accounts   Mutual Fund Folios   NPS")
        p.down(12)
        p.put(20, f"Consolidated Portfolio Value ` {inr(every)} as on {end}")
    p.new()
    p.put(20, "NSDL Demat Account  DP ID:IN300000 Client ID:10000001  ACCOUNT HOLDER")
    for title, rows in (("Equity Shares", shares), ("Mutual Funds (M)", funds), ("Corporate Bonds (C)", bonds)):
        if not rows:
            continue
        p.down(20)
        p.put(20, title)
        p.down(12)
        p.put(20, "ISIN"), p.put(100, "Company Name")
        for x, w in ((300, "Current Bal"), (340, "Frozen Bal"), (370, "Pledge Bal"), (430, "Free Bal")) if cdsl else ((315, "Face Value"), (430, "No. of Shares")):
            p.put(x, w, True)
        p.put(480, "Market Price"), p.put(560, "Value in", True)
        for isin, n, u, x in rows:
            p.down(16, 30)
            p.put(20, isin), p.put(100, n[:26]), p.put(100, n[26:], y=p.y - 7)
            if cdsl:                                    # current, frozen, pledged, free balance
                p.put(300, inr(u, 3), True), p.put(340, "--"), p.put(370, "0.000", True), p.put(430, inr(u, 3), True)
            else:
                p.put(310, "1.00", True), p.put(430, inr(u, 0 if u == int(u) else 3), True)
            p.put(500, inr(x, 4 if isin.startswith("INF") else 2), True), p.put(560, inr(u * x), True)
            p.down(7)
        p.down(12)
        p.put(20, "Sub Total"), p.put(560, inr(sum(u * x for _, _, u, x in rows)), True)
    p.new()
    p.put(20, "MUTUAL FUND UNITS HELD AS ON " + end if cdsl else "Mutual Fund Folios (F)")
    p.down(12)
    p.put(140 if cdsl else 20, "ISIN"), p.put(20 if cdsl else 90, "Scheme Name" if cdsl else "ISIN Description"), p.put(200 if cdsl else 230, "Folio No.")
    for x, w in ((300, "Closing Units"), (350, "NAV"), (410, "Amount Invested"), (470, "Valuation")) if cdsl else ((320, "No. of Units"), (370, "Average Cost"), (420, "Total Cost"), (470, "Current NAV"), (520, "Current Value")):
        p.put(x, w, True)
    for isin, n, fo, u, avg, nav in folios:
        p.down(20, 30)
        c, v = round(u * avg, 2), round(u * nav, 2)
        if cdsl:
            p.put(20, n[:30]), p.put(20, n[30:60], y=p.y - 7)
            p.put(140, isin[:9] + "-"), p.put(140, isin[9:], y=p.y - 7)
            p.put(200, fo), p.put(300, inr(u, 3), True), p.put(350, inr(nav, 4), True), p.put(410, inr(c), True), p.put(470, inr(v), True)
        else:
            p.put(20, isin), p.put(20, "MFAAAA0001", y=p.y - 7), p.put(90, n[:28]), p.put(90, n[28:56], y=p.y - 7)
            p.put(230, fo), p.put(320, inr(u, 3), True), p.put(370, inr(avg, 4), True), p.put(420, inr(c), True), p.put(470, inr(nav, 4), True), p.put(520, inr(v), True)
        p.put(550, inr(v - c), True), p.put(585, f"{(v / c - 1) * 100:.2f}", True)
        p.down(7)
    if nps:                                             # [(scheme, manager, units, nav)]
        p.new()
        p.put(20, "NPS-SP : PROT PRAN ID : XXXXXXXX1234")
        p.down(12)
        p.put(20, "HOLDING STATEMENT AS ON " + end)
        for n, m, u, x in nps:
            p.down(24)
            p.put(20, "NPS TRUST- A/C " + n), p.put(260, m), p.put(450, f"{u:.4f}", True), p.put(540, f"{x:.4f}", True)
            p.put(20, "SCHEME E - TIER I", y=p.y - 7)
        p.down(20)
        p.put(20, f"Portfolio Value ` {inr(sum(u * x for _, _, u, x in nps))} as on {end}")
    p.new()
    p.put(20, "Statement of Transactions for the period from 01-Nov-2026")
    for isin, n, u, x in shares[:3]:
        p.down(14)
        p.put(20, isin), p.put(100, "05-Nov-2026"), p.put(200, "1.000", True), p.put(260, "1.000", True), p.put(320, "1.000", True), p.put(380, inr(u, 3), True)
    p.save()
    return tot


def sheet(path, *pages, password=""):
    """any page at all: a page is a list of rows, a row a list of (x, text), a text may run over several lines. The first cell may be a number: the step down"""
    p = Page(path, password)
    for i, page in enumerate(pages):
        if i:
            p.new()
        for row in page:
            step = row[0] if isinstance(row[0], (int, float)) else 14
            p.y -= step
            for x, text in row[isinstance(row[0], (int, float)):]:
                for k, part in enumerate(text.split("\n")):
                    p.put(x, part, y=p.y - 7 * k, size=6)
    p.save()


def sip(prices, months, amount, day=5, start=(2016, 1), text="SIP Purchase - Instalment {} - INZ000000001"):
    """monthly rows priced from a {(y, m): price} table"""
    out, y, m = [], *start
    for k in range(months):
        nav = prices(y, m)
        out.append((date(y, m, day), text.format(k + 1), round(amount - amount * .00005, 2), round(amount / nav, 3), nav))
        out.append((date(y, m, day), "*** Stamp Duty ***", round(amount * .00005, 2), None, None))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


rnd = random.Random(7)
