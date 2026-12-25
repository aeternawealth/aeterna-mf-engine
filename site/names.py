"""Tidy display names: funds from AMFI's file (nice) and holdings from fund houses' portfolios (clean_name)."""
import re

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
