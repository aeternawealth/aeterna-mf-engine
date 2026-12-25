"""Builds the made-up family's files in this folder: funds.json and the statements (in the shape casparser returns).
Everyone and everything here is invented: numbered funds, numbered companies, ISINs that do not exist.
family.yaml and other.csv are written by hand. Run: python -m family.sample.make_sample"""
import json
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
END = date(2026, 11, 30)
LAST = date(2026, 6, 20)          # the made-up page before this one


def isin(n):
    return f"INEZ{n:03d}01010"            # no issuer code begins with Z


def book():
    big = {n: w for n, w in zip(range(1, 31), [9.4, 8.6, 7.8, 6.9, 6.1, 5.4, 4.9, 4.4, 4.0, 3.7, 3.4, 3.1, 2.9, 2.7, 2.5, 2.3, 2.1, 1.9, 1.8, 1.7, 1.6,
                                               1.5, 1.4, 1.3, 1.2, 1.1, 1.0, .9, .8, .7])}
    alt = {n: w for n, w in zip([1, 2, 3, 4, 6, 7, 9, 11, 12, 14, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40],
                                [8.8, 8.1, 6.4, 6.0, 5.8, 5.1, 4.3, 3.9, 3.4, 3.0, 6.2, 5.6, 5.2, 4.8, 4.4, 4.1, 3.7, 3.3, 2.9, 2.6])}
    flexi = {n: w for n, w in zip([1, 2, 5, 8, 10, 13, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56],
                                  [7.2, 5.9, 5.1, 4.2, 3.8, 3.3, 6.4, 5.8, 5.3, 5.0, 4.7, 4.4, 4.1, 3.8, 3.5, 3.3, 3.0, 2.8, 2.6, 2.4, 2.2, 2.0])}
    mid = {n: 100 / 42 * (1.2 if n < 78 else .8) for n in range(57, 99)}
    small = {n: 1.6 for n in range(99, 157)}
    hyb = {n: w * .7 for n, w in flexi.items() if n < 50}
    tax = {n: w * .75 for n, w in list(mid.items())[:20] + list(flexi.items())[6:18]}
    rows = [("Flexi Cap Fund 1", "Equity", "Flexi Cap", "flexi", "A+", 3, 38, 84, 1, flexi, "equity"),
            ("Large Cap Fund 1", "Equity", "Large Cap", "large", "B", 14, 32, 52, 2, big, "equity"),
            ("Large Cap Fund 2", "Equity", "Large Cap", "large", "C", 26, 32, 28, 3, alt, "equity"),
            ("Mid Cap Fund 1", "Equity", "Mid Cap", "midlm", "A", 5, 29, 71, 4, mid, "equity"),
            ("Small Cap Fund 1", "Equity", "Small Cap", "small", "B", 11, 27, 49, 5, small, "equity"),
            ("Tax Saver Fund 1", "Equity", "ELSS", "flexi", "B", 12, 35, 55, 6, tax, "equity"),
            ("Hybrid Fund 1", "Hybrid", "Aggressive Hybrid", "hybrid", "B", 9, 27, 57, 7, hyb, "equity"),
            ("Balanced Advantage Fund 1", "Hybrid", "Balanced Advantage", "hybrid", "B", 13, 31, 51, 8, flexi, "equity"),
            ("Corporate Bond Fund 1", "Debt", "Corporate Bond", "debt", "A", 4, 20, 73, 9, {}, "debt"),
            ("Liquid Fund 1", "Debt", "Liquid", "parked", "A", 6, 33, 68, 10, {}, "debt")]
    funds, weights = [], {}
    for k, (n, ac, cat, bucket, tier, rank, count, score, house, w, tax_) in enumerate(rows, 1):
        funds.append({"code": k, "name": n, "asset_class": ac, "category": cat, "peer_group": cat, "bucket": bucket, "tier": tier, "peer_rank": rank,
                      "peer_count": count, "score": score, "amc": f"Fund House {house}", "plan_type": "Regular", "pair_key": n.lower(), "tax": tax_,
                      "age_years": 11.0, "flags": ""})
        if w:
            weights[n.lower()] = {isin(c): round(x / 100, 4) for c, x in w.items()}
    return {"note": "Made up. No real fund or company.", "portfolios_as_of": "2026-11", "ratings_as_of": "2026-12-19", "funds": funds, "weights": weights,
            "companies": {isin(c): f"Company {c}" for c in range(1, 157)}}


THEN: dict = {}                   # what each fund holding was worth on LAST


def scheme(name, value, flows, code, nominee="Meera Rao", nav=100.0):
    """flows: [(date, rupees)], negative = redeemed. The price grows at one steady rate, chosen so that what is left is
    worth `value` today."""
    yrs = [(END - d).days / 365 for d, _ in flows]
    lo, hi = -.5, 1.0
    for _ in range(200):
        g = (lo + hi) / 2
        lo, hi = (g, hi) if sum(a * (1 + g) ** t for (_, a), t in zip(flows, yrs)) < value else (lo, g)
    txs, bal, cost = [], 0.0, 0.0
    for (d, a), t in zip(flows, yrs):
        p = nav / (1 + g) ** t
        u = round(a / p, 3)
        bal = round(bal + u, 3)
        cost += a if a > 0 else 0
        txs.append({"date": d.isoformat(), "description": "Purchase" if a > 0 else "Redemption", "amount": a, "units": u, "nav": round(p, 4), "balance": bal,
                    "type": "PURCHASE_SIP" if a > 0 else "REDEMPTION"})
    t = (END - LAST).days / 365
    THEN[name, value] = round(sum(x["units"] for x in txs if date.fromisoformat(x["date"]) <= LAST) * nav / (1 + g) ** t)
    lots, need = [(x["amount"], x["units"]) for x in txs if x["units"] > 0], -sum(x["units"] for x in txs if x["units"] < 0)
    left = 0.0
    for a, u in lots:
        used = min(u, need)
        need -= used
        left += a * (u - used) / u
    return {"scheme": name, "advisor": None, "rta_code": f"S{code}", "rta": "SAMPLE", "type": None, "isin": None, "amfi": None,
            "nominees": [nominee] if nominee else [], "open": 0, "close": bal, "close_calculated": bal,
            "valuation": {"date": END.isoformat(), "nav": round(value / bal, 6), "cost": round(left, 2), "value": value}, "transactions": txs}


def monthly(y, m, n, amt):
    return [(date(y + (m - 1 + k) // 12, (m - 1 + k) % 12 + 1, 10), amt) for k in range(n)]


def cas(name, folios, cas_type="DETAILED"):
    return {"file_type": "CAMS", "cas_type": cas_type, "statement_period": {"from": "01-Jan-1990", "to": "30-Nov-2026"},
            "investor_info": {"name": name, "email": "", "address": "", "mobile": ""}, "parse_warnings": [],
            "folios": [{"folio": f, "amc": "", "PAN": None, "schemes": [s]} for f, s in folios]}


def main():
    def put(n, d):
        (HERE / n).write_text(json.dumps(d, indent=1), encoding="utf-8")
    put("funds.json", book())
    flexi = scheme("Flexi Cap Fund 1", 1_420_000, monthly(2021, 7, 60, 15_000), 1, "Arvind Rao")
    put("meera_funds.json", cas("Meera Rao", [
        ("50000014411", flexi),
        ("50000027302", scheme("Flexi Cap Fund 1", 380_000, monthly(2023, 1, 30, 9_000), 1, "Arvind Rao")),
        ("50000036120", scheme("Large Cap Fund 2", 900_000, monthly(2021, 1, 48, 12_000) + monthly(2026, 1, 6, 15_000), 3, "Arvind Rao")),
        ("50000049955", scheme("Small Cap Fund 1", 520_000, monthly(2022, 4, 36, 9_500), 5, "Arvind Rao"))]))
    put("arvind_funds.json", cas("Arvind Rao", [
        ("50000053847", scheme("Mid Cap Fund 1", 1_160_000, monthly(2020, 6, 60, 12_000) + [(date(2026, 7, 15), -150_000)], 4)),
        ("50000061206", scheme("Large Cap Fund 1", 700_000, monthly(2021, 10, 48, 10_000), 2)),
        ("50000078834", scheme("Corporate Bond Fund 1", 1_000_000, [(date(2024, 2, 12), 820_000)], 9)),
        ("50000085519", scheme("Tax Saver Fund 1", 360_000, [(date(2022, 3, 21), 100_000), (date(2023, 3, 20), 75_000), (date(2025, 3, 24), 75_000)], 6)),
        ("50000099240", scheme("Liquid Fund 1", 400_000, [(date(2026, 4, 6), 382_000)], 10))]))
    s = scheme("Balanced Advantage Fund 1", 550_000, [(date(2019, 1, 1), 380_000)], 8, nominee=None)
    s["transactions"] = []
    put("savitri_funds.json", cas("Savitri Rao", [("50000101773", s)], "SUMMARY"))
    put("ishaan_funds.json", cas("Ishaan Rao", [("50000112468", scheme("Hybrid Fund 1", 250_000, monthly(2023, 6, 24, 8_000), 7, nominee=None))]))
    # a depository statement: the family's shares, and one of Meera's folios a second time
    put("meera_demat.json", {"file_type": "NSDL", "statement_period": {"from": "01-Nov-2026", "to": "30-Nov-2026"},
        "investor_info": {"name": "Meera Rao", "email": "", "address": "", "mobile": ""}, "parse_warnings": [], "nps": None,
        "accounts": [{"name": "Broker 1", "type": "NSDL", "dp_id": "", "client_id": "90000317", "folios": 1, "balance": 2_600_000,
                      "owners": [{"name": "Meera Rao", "PAN": ""}], "bonds": [], "mutual_funds": [],
                      "equities": [{"name": "Company 1", "isin": isin(1), "num_shares": 2000, "price": 1300, "value": 2_600_000}]},
                     {"name": "Mutual Fund Folios", "type": "MF", "dp_id": "", "client_id": "", "folios": 1, "balance": 1_420_000,
                      "owners": [{"name": "Meera Rao", "PAN": ""}], "bonds": [], "equities": [],
                      "mutual_funds": [{"name": "Flexi Cap Fund 1", "isin": "", "amfi": None, "balance": flexi["close"], "nav": flexi["valuation"]["nav"],
                                        "value": 1_420_000, "avg_cost": None, "total_cost": flexi["valuation"]["cost"], "folio": "50000014411"}]}]})

    last()


def last():
    """the values of the made-up page of June 2026, so that this one can say what changed"""
    from datetime import date as D

    from family.book import SampleBook
    from family.history import NAME, values
    from family.statements import load
    fam = load(HERE, book=SampleBook())
    then = {"Savings account 1": 4_010_000, "Savings account 3": 300_000, "Savings account 2": 410_000, "Fixed deposit 1": 775_000, "Fixed deposit 2": 1_160_000, "Government company bond 1": 500_000,
            "Provident fund (PPF)": 1_640_000, "Employees’ provident fund": 4_200_000, "Equity PMS 1": 6_350_000, "Private credit AIF 1": 5_900_000,
            "Gold jewellery": 820_000, "Home loan 1": 3_340_000, "The flat we live in": 14_000_000, "Company 1": 2_450_000}
    was = values(fam)
    was["on"] = LAST.isoformat()
    for k, i in zip(list(was["items"]), [i for i in fam.items if i.counts]):
        r = was["items"][k]
        r["value"] = THEN.get((i.name, i.value), then.get(i.name)) if i.value is not None else None
        if i.ref.endswith("27302"):
            del was["items"][k]               # the folio traced since
        elif i.name == "Balanced Advantage Fund 1":
            r["value"] = 528_000
    (HERE / NAME.format(D.fromisoformat(was["on"]))).write_text(json.dumps(was, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
