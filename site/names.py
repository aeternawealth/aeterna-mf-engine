"""Tidy display names: funds from AMFI's file (nice) and holdings from fund houses' portfolios (clean_name)."""
import csv
import functools
import re
from pathlib import Path

ACR = {"SBI", "ICICI", "HDFC", "UTI", "DSP", "LIC", "HSBC", "PGIM", "ITI", "JM", "IDBI", "BNP", "ELSS", "ESG", "PSU", "MNC",
       "IT", "US", "ETF", "FOF", "BSE", "NSE", "TRI", "AMC", "BOI", "IDFC", "PSE", "CPSE", "BFSI", "REIT", "REITS", "II", "III",
       "NFO", "GDP", "TATA", "ONE", "AI"}


NICE_WORD = {"TRUSTMF": "TrustMF", "BANDHAN": "Bandhan", "NAVI": "Navi", "QUANT": "Quant", "SAMCO": "Samco", "GROWW": "Groww"}


def nice(name):
    """'SBI CONTRA FUND' -> 'SBI Contra Fund'; 'BANDHAN Small Cap Fund' -> 'Bandhan Small Cap Fund' (shouting words in
    mixed-case names are fixed too; real acronyms stay)."""
    if not name:
        return name
    # stray characters from AMFI's file: 'UTI - Flexi Cap Fund.', 'Bandhan Gilt   Fund', 'ICICI Prudential Liquid Fund -'
    name = re.sub(r"\s{2,}", " ", name).strip()
    name = re.sub(r"[\s.\-–]+$", "", name)
    name = re.sub(r"^(UTI|uti)\s*-\s*", "UTI ", name)
    name = re.sub(r"(?i)[\s-]*\bcash option\b", "", name).strip()
    name = re.sub(r"\bfund$", "Fund", re.sub(r"\bBank Of India\b", "Bank of India", name))
    if not name.isupper():
        return " ".join(NICE_WORD.get(w, w.capitalize() if (w.isalpha() and w.isupper() and len(w) >= 5 and w not in ACR) else w)
                        for w in name.split(" "))
    out = []
    for w in name.split():
        core = re.sub(r"[^A-Z]", "", w)
        if core in ACR and core not in ("TATA", "ONE"):
            out.append(w)
        elif w.upper() == "NIFTY":
            out.append("Nifty")
        elif w in NICE_WORD:
            out.append(NICE_WORD[w])
        else:
            out.append(w.capitalize() if w.isalpha() else w.title())
    return " ".join(out)


ACRONYMS = {"HDFC", "ICICI", "SBI", "ITC", "LIC", "NTPC", "ONGC", "TCS", "HCL", "UPL", "BSE", "MCX", "IRCTC", "BHEL", "GAIL",
            "IOC", "BPCL", "HPCL", "PB", "SRF", "ABB", "DLF", "PNB", "IDFC", "AU", "REC", "PFC", "NHPC", "SJVN", "NMDC", "LTIMindtree",
            "KPIT", "CG", "IIFL", "CRISIL", "ICRA", "MRF", "TVS", "JSW", "UTI", "HDB", "NBCC", "RITES", "IRFC", "RVNL", "KEI",
            "APL", "PI", "GMR", "AIA", "SKF", "3M", "PVR", "INOX", "LT", "L&T", "M&M", "ACC", "BEL", "HAL", "BEML", "IDBI", "IEX", "CDSL"}


def clean_name(n):
    """'HDFC BANK LIMITED' / 'Hdfc Bank Ltd.' -> 'HDFC Bank'"""
    raw = re.sub(r"\s+", " ", str(n)).strip()
    n = re.sub(r"^(?i:EQ) - ", "", raw).rstrip(".")
    if len(raw) == 40:                    # the portfolio files are read to 40 letters: finish or drop the word that was cut
        n = re.sub(r"(?i)[\s,]+l(i(m(i(t(e(d)?)?)?)?)?|td?)?$", "", n)
        n = re.sub(r"(?i)\b(finance|management|insurance) c(o(m(p(a(n)?)?)?)?)?$", r"\1 Company", n)
        n = re.sub(r"(?i)\bcorp(o(r(a(t(i(o)?)?)?)?)?)?$", "Corporation", n)
        n = re.sub(r"(?i)\bpetrochemicals co$", "Petrochemicals", n)
        n = re.sub(r"(?i)\bsystems in$", "Systems India", n)
        n = re.sub(r"(?i)\binfrastructure l$|\bdevelopment$", lambda m: m.group(0).rstrip(" lL") if m.group(0).lower().endswith(" l") else m.group(0), n)
    n = re.sub(r"(?i)\s+(limited|ltd\.?)\s*\([^)]*\)?$", "", n)
    n = re.sub(r"(?i)[\s,]+(limited|ltd\.?)$", "", n).strip()
    n = re.sub(r"(?i)\s*\((?:formerly|erstwhile)[^)]*\)?$", "", n).strip()
    if n.isupper():                       # shouting names from some fund houses' files
        n = " ".join(w.capitalize() if i == 0 or w.lower() not in ("of", "and", "the", "for", "in") else w.lower() for i, w in enumerate(n.split()))
    for a in ACRONYMS:                    # then put the known acronyms back
        n = re.sub(r"(?<![A-Za-z])" + re.escape(a) + r"(?![A-Za-z])", a, n, flags=re.I)
    return n


# one line on each kind of fund, from SEBI's rules; the order is the order of the lists
CAT_SAY = {"Large Cap": "At least 80% in India’s 100 largest companies.", "Mid Cap": "At least 65% in the 101st to 250th largest companies.", "Small Cap": "At least 65% in companies below the 250 largest.",
           "Large & Mid Cap": "At least 35% in large companies and 35% in mid-sized ones.", "Multi Cap": "At least a quarter each in large, mid-sized and small companies.",
           "Flexi Cap": "Large, mid-sized or small: the manager decides.", "Focused": "No more than 30 shares, so each one matters.", "Value / Contra": "Shares the manager thinks are priced too low.",
           "Dividend Yield": "Companies that pay out more of their profit.", "ELSS": "Shares, with a three-year lock-in and the old regime’s deduction.", "Sectoral/Thematic": "One industry or one idea. The widest gap between the best and the worst.",
           "Aggressive Hybrid": "About two-thirds shares, one-third bonds.", "Balanced Advantage": "Moves between shares and bonds as prices change.", "Multi Asset Allocation": "Shares, bonds and gold in one fund.",
           "Balanced Hybrid": "Shares and bonds, near half each.", "Equity Savings": "A third in shares; the rest hedged or in bonds.", "Conservative Hybrid": "Mostly bonds, up to a quarter in shares.", "Arbitrage": "Shares held against futures: steady like a deposit, taxed like shares."}
CAT_SAY.update({"Overnight": "Money lent for one day at a time.", "Liquid": "Loans of up to 91 days. For cash you may need this month.", "Money Market": "Loans of up to a year.", "Ultra Short Term": "Loans of three to six months, on average.",
                "Ultra Short to Short Term": "Loans of six months to a year, on average.", "Short Term": "Loans of one to three years, on average.", "Medium Term": "Loans of three to four years, on average.",
                "Medium to Long Term": "Loans of four to seven years, on average.", "Long Term": "Loans of more than seven years, on average.", "Dynamic Term": "The manager lengthens or shortens the loans as rates change.",
                "Corporate Bond": "At least 80% lent to the highest-rated companies.", "Credit Risk": "Lends to weaker companies for more interest. The risk is a borrower who cannot pay.", "Banking & PSU": "At least 80% lent to banks and public companies.",
                "Gilt": "Lent to the government. No default risk; the price still moves with rates.", "Gilt 10-Year Constant Maturity": "Government bonds of ten years, always.", "Floating Rate": "Loans whose interest moves with the market.", "Debt Sectoral": "Lends within one sector."})


def cat_word(c):
    return {"ELSS": "tax-saving (ELSS)", "Banking & PSU": "banking and PSU"}.get(c, c.replace("/", " and ").replace(" & ", " and ").lower())


# what SEBI called these kinds before 2026: many people, and many statements, still do
OLD_KIND = {"Ultra Short Term": "ultra short duration", "Ultra Short to Short Term": "low duration", "Short Term": "short duration", "Medium Term": "medium duration", "Medium to Long Term": "medium to long duration",
            "Long Term": "long duration", "Dynamic Term": "dynamic bond", "Floating Rate": "floater floating interest", "Gilt 10-Year Constant Maturity": "10 year gilt constant duration", "Balanced Advantage": "dynamic asset allocation"}


@functools.lru_cache(1)
def _old():
    """data/manual/old_names.csv: the names each scheme code has carried since January 2021. Read from AMFI's scheme file of December
    2026 and from the dated scheme lists in the casparser-isin package (MIT licence, by codereverser), January 2021 to June 2026.
    last_seen: the last of those lists that still printed the name; empty where the name came through
    the same ISIN, when a merger gave the scheme a new code (L&T to HSBC, IDBI to LIC). Slips in spelling were left out."""
    out = {}
    with open(Path(__file__).resolve().parents[1] / "data" / "manual" / "old_names.csv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out.setdefault(int(r["code"]), []).insert(0, r["old_name"])
    return out


def old_names(code):
    """the names a scheme had before, the latest first"""
    return _old().get(int(code), [])


# a house's own earlier name, as it still stands in the older schemes of AMFI's list (data/raw/SchemeData.csv), and one short form
OLD_HOUSE = {"Nippon India Mutual Fund": "reliance", "Bandhan Mutual Fund": "idfc", "Invesco Mutual Fund": "religare", "PGIM India Mutual Fund": "dhfl pramerica", "Franklin Templeton Mutual Fund": "templeton", "Aditya Birla Sun Life Mutual Fund": "absl"}


def find_words(f, kind=""):
    """everything a fund answers to when its name is typed: today's name, the old ones, the house and the kind"""
    return " ".join([f["name"], *old_names(f["code"]), f.get("amc") or "", OLD_HOUSE.get(f.get("amc"), ""), kind, OLD_KIND.get(f["category"], "")]).lower()
