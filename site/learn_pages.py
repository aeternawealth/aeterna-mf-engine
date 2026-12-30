"""Investor guides (/learn/<slug>/): evergreen answers to the questions Indian investors search for most, each built on
figures recomputed from our own data on every build. Tax rules: Finance (No. 2) Act 2024, as in force for 2025-26.
Called from build_site.main() with its helpers as B."""
import statistics as st

from invest_pages import CSS, _data


def _figs(funds, ins):
    f = {}
    items = {i["id"]: i for i in (ins or {}).get("items", [])}
    f["items"] = items
    sb = (items.get("scoreboard") or {}).get("rows") or []
    f["sb"] = sb
    f["beat3"], f["n3"] = sum(r["beat3"] for r in sb), sum(r["n3"] for r in sb)
    f["beat5"], f["n5"] = sum(r["beat5"] for r in sb), sum(r["n5"] for r in sb)
    lc = next((r for r in sb if r["category"] == "Large Cap"), None)
    f["lc"] = lc
    n50 = [x for x in funds if x.get("peer_group") == "Index: NIFTY 50" and x["plan_type"] == "Direct" and x.get("ter") is not None]
    f["n50_count"] = len({x.get("pair_key") for x in funds if x.get("peer_group") == "Index: NIFTY 50"})
    f["n50_min_ter"] = min((x["ter"] for x in n50), default=None)
    f["n50_med_ter"] = st.median([x["ter"] for x in n50]) if n50 else None
    reg = [x for x in funds if x["plan_type"] == "Regular" and x.get("ter") is not None]
    f["reg_ter"] = {c: st.median([x["ter"] for x in reg if x["category"] == c]) for c in ("Large Cap", "Flexi Cap", "Mid Cap", "Small Cap")
                    if any(x["category"] == c for x in reg)}
    f["cat"] = {c: _cstat(funds, c) for c in ("ELSS", "Flexi Cap", "Multi Cap", "Small Cap", "Large Cap", "Mid Cap")}
    # an example fund for the explainers: the largest A+ flexi cap Regular plan with a rolling record
    ex = sorted([x for x in funds if x["category"] == "Flexi Cap" and x["plan_type"] == "Regular" and x.get("tier") in ("A+", "A")
                 and x.get("roll3y_hit_rate") is not None and x.get("aum_cr")], key=lambda x: -x["aum_cr"])
    f["ex"] = ex[0] if ex else None
    lc = [x for x in funds if x["category"] == "Large Cap" and x["plan_type"] == "Regular" and x.get("active_share") is not None]
    f["as_lc"] = (st.median([x["active_share"] for x in lc]), sum(1 for x in lc if x["active_share"] < 30), len(lc)) if lc else None
    return f


def _cstat(funds, c):
    """category figures for the guides: Regular plans unless stated"""
    R = [x for x in funds if x["category"] == c and x["plan_type"] == "Regular"]
    D = [x for x in funds if x["category"] == c and x["plan_type"] == "Direct"]
    med = lambda L, k: st.median([x[k] for x in L if x.get(k) is not None]) if any(x.get(k) is not None for x in L) else None
    e3 = [x for x in R if x.get("excess_3Y") is not None]
    return {"n": len({x.get("pair_key") for x in R}), "ter_r": med(R, "ter"), "ter_d": med(D, "ter"),
            "beat3": sum(1 for x in e3 if x["excess_3Y"] > 0), "n3": len(e3), "ret3": med(R, "ret_3Y"),
            "large": med(R, "large_pct"), "mid": med(R, "mid_pct"), "small": med(R, "small_pct"),
            "small_hi": max((x["small_pct"] for x in R if x.get("small_pct") is not None), default=None),
            "small_lo": min((x["small_pct"] for x in R if x.get("small_pct") is not None), default=None),
            "lo3": min((x["ret_3Y"] for x in R if x.get("ret_3Y") is not None), default=None),
            "hi3": max((x["ret_3Y"] for x in R if x.get("ret_3Y") is not None), default=None),
            "dd3": med(R, "max_drawdown_3y"), "down": med(R, "downside_capture_3y"), "vol": med(R, "vol_3y")}


def _fv_sip(monthly, years, r):
    mr = (1 + r) ** (1 / 12) - 1
    return sum(monthly * (1 + mr) ** k for k in range(1, years * 12 + 1))


def _L(x):
    return f"₹{x / 1e7:.2f} crore" if x >= 1e7 else f"₹{x / 1e5:.1f} lakh"


def guides(d, f):
    P = lambda v, n=2: f"{v:.{n}f}%"
    gap = d.get("ter_gap") or 1.0
    sip_gap = _fv_sip(10000, 20, 0.12) - _fv_sip(10000, 20, 0.12 - gap / 100)
    it = f["items"]
    lc = f["lc"]
    ov = d.get("overlap", {})
    g10 = it.get("sip-10y-flexi-cap")
    h3 = it.get("held-3y-large-cap")
    pk = [it[k] for k in ("sip-peak-large-cap", "sip-peak-mid-cap", "sip-peak-small-cap", "sip-peak-flexi-cap") if k in it]
    harvest = 125000 * 0.125 * 1.04
    G = []
    G.append(dict(
        slug="regular-vs-direct-mutual-funds",
        title="Regular vs Direct mutual funds: what a Regular plan gives you",
        seo="Regular vs Direct mutual funds: the difference, and what a Regular plan gives you",
        desc="Regular and Direct plans of a fund hold the same portfolio. What a Regular plan's distributor service covers, where investors really win or lose returns, and how to choose.",
        answer=("A Regular plan and a Direct plan of the same fund own exactly the same stocks. A Regular plan comes with a distributor who chooses, combines and reviews your funds and handles tax and paperwork; the fund house pays for that out of the plan's expense ratio. "
                "A Direct plan has no distributor and no service. What investors end up with depends far more on which funds they hold, and whether they stay invested through falls, than on which plan they chose."),
        sections=[
            ("What is the same, and what is not", ["ul", ["Same fund manager, same portfolio, same risk.",
                                                          "A Regular plan includes a distributor's service, paid by the fund house out of the plan's expense ratio; you pay no separate fee.",
                                                          "Different NAVs: the two plans start at the same price and drift apart slightly over time."]]),
            ("Where returns are really won or lost", [f"Fund choice: over the last 3 years, only {f['beat3']} of {f['n3']} diversified funds beat their index after all costs." + (f" Flexi cap funds' 3-year returns ranged from {f['cat']['Flexi Cap']['lo3'] * 100:.1f}% to {f['cat']['Flexi Cap']['hi3'] * 100:.1f}% a year: same category, same market." if f['cat']['Flexi Cap'].get('lo3') is not None else ""),
                                                      "Behaviour: stopping SIPs or selling in a fall, and buying back after a rise, costs investors more than any plan difference. Someone who keeps you invested through those moments earns their keep."]),
            ("What a Regular plan's distributor does", ["ul", ["Choosing funds, and just as important, not choosing the ones that look good only on recent returns.",
                                                               "Combining them so they don't overlap, and rebalancing when markets move.",
                                                               "Moving on from a fund that falls behind its peers, at the right time for tax.",
                                                               "Tax planning: using the ₹1.25 lakh yearly exemption, the order of redemptions, losses.",
                                                               "Paperwork: KYC, nominations, transmission after a death, address changes.",
                                                               "Keeping you invested in falls."]]),
            ("How to choose", ["ul", ["You will research, combine and review funds yourself every year, and won't panic in a fall: Direct.",
                                      "You want the choosing, reviewing and tax planning done for you: Regular, through a distributor you trust and who is open about how they are paid.",
                                      "Moving between the two counts as a sale, so capital-gains tax and any exit load apply."]]),
        ],
        faq=[("Is a Direct plan always better?", "Its NAV grows slightly faster, because the plan pays no distributor. Whether your money does better depends far more on which funds you hold and whether you stay invested."),
             ("Can I switch from Regular to Direct, or the other way?", "Yes, but it is a redemption and a fresh purchase, so capital-gains tax and any exit load apply."),
             ("How do I know which plan I hold?", "Your Consolidated Account Statement shows the plan name; Direct plans say 'Direct' in the scheme name.")],
        links=[("/invest/mutual-funds/", "How we choose mutual funds"), ("/invest/portfolio-review/", "Free portfolio review")],
    ))
    G.append(dict(
        slug="how-to-choose-a-mutual-fund",
        title="How to choose a mutual fund: a six-step check",
        seo="How to choose a mutual fund in India: a 6-step data check",
        desc="A practical six-step check for choosing an equity mutual fund in India: category, the right index, rolling returns, risk, returns after costs and overlap, with what the data shows.",
        answer="Pick the category first (it decides most of the risk), then compare funds only within it: against the category's total-return index over rolling 3-year periods, on how they held up in falls, on cost, and on how much they overlap with what you already own. Recent 1-year returns are the weakest guide of all.",
        sections=[
            ("1. Start with the category, not the fund", ["The SEBI category (large cap, mid cap, flexi cap and so on) decides most of a fund's risk and return. Choose it from your time frame: large and flexi cap for money you need in 5 years or more; mid and small cap only for 7 to 10 years or more."]),
            ("2. Compare against the right index", [f"A fund should be measured against its own category's total-return index, which includes dividends. Over the last 3 years, only {f['beat3']} of {f['n3']} diversified Regular plans beat theirs." + (f" In large caps, only {lc['beat3']} of {lc['n3']} did." if lc else "")]),
            ("3. Use rolling returns, not one period", ["A single 3-year return depends heavily on the start and end dates. Look at every 3-year window: how often the fund was ahead of its index, and by how much in the bad periods. Our fund pages show this for every fund."]),
            ("4. Check how it behaves in falls", ["Downside capture shows how much of the index's fall a fund took. A fund that falls less recovers faster and is easier to hold on to."]),
            ("5. Judge returns after costs", ["Every return a fund reports, and every figure on our site, is already after the fund's expenses: they come out of the NAV every day. So judge funds on what they deliver, not on what they charge. A fund that costs more but has beaten its index by more, consistently, has been the better fund."]),
            ("6. Check overlap with what you own", [f"Among the five largest large cap funds, any two share about {ov['Large Cap']:.0f}% of their portfolios. A second fund that holds the same stocks adds little diversification." if "Large Cap" in ov else "A second fund that holds the same stocks adds little diversification."]),
            ("What not to rely on", ["ul", ["Last year's top performer: in our backtest, top-rated funds did not keep beating their index more often than the average fund.",
                                            "Star ratings alone, NFO launches and fund size on its own.",
                                            "A fund's name: check the portfolio and the SEBI category."]]),
        ],
        faq=[("How many mutual funds should I own?", "Usually 4 to 6 equity funds across categories are enough; more often means more overlap."),
             ("Are past returns useful at all?", "Consistency against the index over many rolling periods is more useful than any single return figure, but none of it predicts the future."),
             ("Should I choose by fund size?", "Size alone says little. Very large small cap funds can find it harder to buy and sell stocks, which can hold returns back.")],
        links=[("/mutual-funds/", "Every fund, by category"), ("/#compare", "Compare funds and overlap"), ("/method/", "How our ratings work")],
    ))
    G.append(dict(
        slug="sip-vs-lump-sum",
        title="SIP or lump sum? What the data says",
        seo="SIP vs lump sum: which is better? What Indian fund data shows",
        desc="SIP or lump sum: the maths, what happened to SIPs started at the last market high, how often 3-year holdings made money, and a simple rule for choosing.",
        answer="If the money is already in hand, a lump sum usually ends higher because more of it is invested for longer; a SIP, or a lump sum spread in over 6 to 12 months through an STP, lowers the risk of investing everything just before a fall. For money that comes in monthly, a SIP is simply the natural fit.",
        sections=[
            ("What happened to SIPs started at the top", [("Even investors who started at the last market high have mostly recovered: " + "; ".join(f"{p['figure']} {p['category'].lower()} funds" for p in pk) + " show SIPs started then worth more than the money put in, though the index itself is still below that high. Instalments made while prices were lower bought more units.") if pk else ""]),
            ("Time in the market matters more than timing", [(f"Across large cap funds with 10 or more years of history, the middle fund made money in {h3['figure']} of all 3-year holding periods since 2006, through the 2008 and 2020 crashes." if h3 else "") + (f" A ₹10,000 monthly SIP over the last 10 years in the middle-ranked flexi cap fund is worth about {g10['figure']} today, on ₹12 lakh put in." if g10 else "")]),
            ("A simple rule", ["ul", ["Monthly income: SIP, and step it up each year with your salary.",
                                      "A bonus, inheritance or property sale: invest part at once and spread the rest over 6 to 12 months with an STP from a liquid fund.",
                                      "Money needed within 3 years: neither; equity is the wrong place for it."]]),
        ],
        faq=[("Is SIP better than lump sum?", "Not always. A lump sum has more time in the market; a SIP spreads the risk of a badly timed start. The right choice depends on whether the money is already in hand."),
             ("What is an STP?", "A systematic transfer plan moves a fixed amount every week or month from a liquid or debt fund into an equity fund, so a lump sum is invested gradually."),
             ("Should I stop my SIP when markets fall?", "Usually not. SIP instalments in a fall buy more units, which is what helps a SIP recover before the market does.")],
        links=[("/calculators/sip/", "SIP calculator"), ("/calculators/lumpsum/", "Lump sum calculator"), ("/#tools-sipreal", "Test a SIP on real NAVs")],
    ))
    G.append(dict(
        slug="mutual-fund-portfolio-overlap",
        title="Mutual fund overlap: why owning six funds can mean owning one",
        seo="Mutual fund overlap: how much is too much, and how to check it",
        desc="Portfolio overlap explained with real data: how much India's largest funds share, why owning more funds can add little diversification, and how to check yours.",
        answer=(f"Overlap is the share of two funds' portfolios invested in the same stocks. Among India's five largest large cap funds, any two share about {ov.get('Large Cap', 50):.0f}% of their holdings. Above about 50%, a second fund adds little diversification: you hold much the same stocks twice."),
        sections=[
            ("What the data shows", ["ul", [f"Five largest large cap funds: typical overlap between any two about {ov.get('Large Cap', 0):.0f}%." if "Large Cap" in ov else "",
                                            f"Five largest flexi cap funds: about {ov.get('Flexi Cap', 0):.0f}%." if "Flexi Cap" in ov else "",
                                            f"Five largest mid cap funds: about {ov.get('Mid Cap', 0):.0f}%." if "Mid Cap" in ov else "",
                                            ""]]),
            ("Why it matters", ["Overlap hides concentration: five funds can end up with the same ten banks and IT companies at the top, and the diversification you think you have is not there in a fall."]),
            ("How to check yours", ["ul", ["Put your funds side by side in our Compare tool: it shows the stocks they share and the overlap.",
                                           "Look at each fund's top 10 holdings in its latest monthly portfolio.",
                                           "Prefer funds from different categories or styles (for example a large cap fund plus a mid cap and a value fund) over several similar flexi caps."]]),
        ],
        faq=[("How much overlap is too much?", "If two funds share more than about half their portfolios, the second one adds little diversification."),
             ("How is overlap calculated?", "For each stock both funds hold, take the smaller of the two weights, and add them up.")],
        links=[("/#compare", "Compare funds and overlap"), ("/invest/portfolio-review/", "Portfolio review")],
    ))
    G.append(dict(
        slug="capital-gains-tax-on-mutual-funds",
        title="Tax on mutual fund gains in 2025-26: LTCG, STCG and how to save",
        seo="Mutual fund capital gains tax 2025-26: LTCG, STCG, how to save",
        desc=f"How equity and debt mutual fund gains are taxed in 2025-26: 12.5% LTCG above ₹1.25 lakh, 20% STCG, debt funds at slab, and legal ways to save, worth up to ₹{harvest:,.0f} a year.",
        answer=f"Equity fund units held more than 12 months: 12.5% tax on gains above ₹1.25 lakh in a financial year. Held 12 months or less: 20%. Debt funds bought from 1 April 2023: your slab rate, however long you hold them. Using the ₹1.25 lakh exemption every year by booking gains and reinvesting can save up to ₹{harvest:,.0f} of tax a year, with cess.",
        sections=[
            ("The rates", ["ul", ["Equity funds (65%+ in Indian equity), held more than 12 months: 12.5% on gains above ₹1.25 lakh a year.",
                                  "Equity funds held 12 months or less: 20%.",
                                  "Debt funds bought from 1 April 2023: slab rate, no indexation.",
                                  "Hybrid funds: taxed as equity or debt if they hold enough of either. Hybrid and gold funds that are neither: slab rate up to 24 months, 12.5% after that.",
                                  "A 4% health and education cess applies on top; surcharge for high incomes."]]),
            ("Five legal ways to pay less", ["ul", [f"Harvest the ₹1.25 lakh exemption every year: sell units with that much long-term gain and reinvest. That saves up to ₹{harvest:,.0f} a year, more for a family where each member has their own exemption.",
                                                   "Set off losses: short-term losses against any capital gains, long-term losses only against long-term gains. Carry unused losses forward for 8 years by filing on time.",
                                                   "Mind the 12-month line: waiting a few weeks can change a 20% tax into 12.5%, or zero within the exemption.",
                                                   "Redeem in the right order: units go out first in, first out, so know which lots you are selling.",
                                                   "Plan switches: moving from Regular to Direct, or between funds, is a sale and can trigger tax."]]),
            ("Worked example", [f"You sell equity fund units held 18 months with a ₹3 lakh gain. Taxable: ₹3,00,000 − ₹1,25,000 = ₹1,75,000. Tax at 12.5% plus 4% cess: ₹{175000 * 0.125 * 1.04:,.0f}."]),
        ],
        faq=[("Is there a wash-sale rule in India?", "There is no specific wash-sale rule today, so reinvesting straight after a tax-harvesting sale is allowed."),
             ("Is SIP taxed differently?", "Each SIP instalment is a separate purchase with its own 12-month clock."),
             ("Do NRIs pay the same tax?", "The rates are similar, but fund houses deduct TDS on NRIs' redemptions; a tax treaty may reduce the final tax.")],
        links=[("/calculators/capital-gains-tax/", "Capital gains tax calculator"), ("/invest/tax-planning/", "Tax planning with us")],
    ))
    G.append(dict(
        slug="pms-vs-mutual-funds",
        title="PMS vs mutual funds: costs, tax and who each suits",
        seo="PMS vs mutual funds: costs, tax, minimum and who each suits",
        desc="PMS vs mutual funds compared: ₹50 lakh minimum, concentration, fees, how each is taxed, and a simple way to decide.",
        answer="A PMS holds 15 to 30 stocks in your own demat account with a ₹50 lakh minimum; a mutual fund pools money into a diversified portfolio from ₹100 a month. PMS can suit large portfolios that want a concentrated strategy, but it usually costs more, every trade is taxed in your hands, and results depend heavily on one manager.",
        sections=[
            ("Side by side", ["ul", ["Minimum: PMS ₹50 lakh (SEBI); mutual funds from about ₹100–500 a month.",
                                     "Ownership: PMS shares sit in your demat; a mutual fund gives you units.",
                                     "Concentration: PMS often 15–30 stocks; diversified funds usually 40–80.",
                                     "Tax: PMS trades are taxed in your hands as they happen; a fund's internal trades are not taxed until you sell units.",
                                     "Fees: PMS fixed fees often 1.5–2.5% a year, or a profit share above a hurdle; equity fund expense ratios are capped by SEBI."]]),
            ("Judge both after fees", ["Compare a PMS and a mutual fund on returns after all fees, against the same benchmark, across good and bad years. A higher fee is worth paying when the manager has delivered more after it."]),
            ("How to decide", ["ul", ["Under ₹50 lakh to invest: mutual funds.",
                                      "Large portfolio with a diversified core already: a PMS can add a concentrated strategy alongside.",
                                      "Compare a PMS on its reported returns against a standard benchmark, its worst periods and its fees after tax, not on its best year."]]),
        ],
        faq=[("Is PMS better than mutual funds?", "Not by default. It is more concentrated and usually costs more; it is worth it only if it adds return or diversification after costs and tax."),
             ("What is the minimum for PMS?", "₹50 lakh, in cash or eligible shares."),
             ("Can I exit a PMS any time?", "Yes; SEBI caps exit loads at 3% in the first year, 2% in the second and 1% in the third.")],
        links=[("/pms/", "PMS returns and how we help"), ("/invest/mutual-funds/", "Mutual funds with us")],
    ))
    G.append(dict(
        slug="index-funds-vs-active-funds",
        title="Active funds vs index funds in India: when active funds earn their place",
        seo="Active vs index funds in India: how many active funds beat their index",
        desc=f"{f['beat3']} of {f['n3']} Indian active equity funds beat their index over 3 years, after all costs. Where active funds have added the most, and why choosing the right one matters.",
        answer=(f"Over the last 3 years, {f['beat3']} of {f['n3']} diversified active Regular plans beat their category's total-return index after all their costs, and {f['beat5']} of {f['n5']} over 5 years. "
                "An index fund can only ever deliver the index, less its own costs; a well-chosen active fund can deliver more. The gap between the best and worst active funds in a category is wide, which is why choosing, and reviewing, matters."),
        sections=[
            ("By category", ["ul", [f"{r['category']}: {r['beat3']} of {r['n3']} beat the index over 3 years" + (f", {r['beat5']} of {r['n5']} over 5." if r.get('n5') else ".") for r in f["sb"]]]),
            ("Where active funds have done best", ["ul", [f"{r['category']}: {r['beat3']} of {r['n3']} ahead of the index over 3 years ({r['beat3'] / r['n3']:.0%})." for r in sorted([r for r in f["sb"] if r.get("n3")], key=lambda r: -r["beat3"] / r["n3"])[:4]]]),
            ("How to pick an active fund that earns its place", ["ul", ["Consistency: ahead of its index in most rolling 3-year periods, not one lucky stretch.",
                                                                          "Behaviour in falls: how much of the index's falls it took.",
                                                                          "A genuinely active portfolio that follows its category's rules.",
                                                                          "A yearly review, and moving on when a fund falls behind its peers for long."]]),
        ],
        faq=[("Do active funds beat index funds in India?", f"Many do: {f['beat3']} of {f['n3']} diversified active funds beat their index over 3 years after all costs. The share varies by category, and the best funds have beaten it by a wide margin."),
             ("Why not just buy an index fund?", "An index fund delivers the index's return less its costs, never more. Funds with a consistent record of beating their index after costs can deliver more; finding them, and reviewing them every year, is the work."),
             ("Do returns already include the fund's costs?", "Yes. Expenses come out of the NAV every day, so every return a fund reports is after its costs.")],
        links=[("/insights/scoreboard/", "Active funds vs their index"), ("/mutual-funds/flexi-cap/top-rated/", "Top-rated flexi cap funds")],
    ))
    sw = _swr()
    if sw:
        a, b = sw["mixes"]["35"], sw["mixes"]["60"]
        r = lambda t, x: next(z for z in t if abs(z["rate"] - x) < .01)
        y0 = sw["from"][:4]
        rows = [[f"{z['multiple']:g}× ({z['rate']:g}%)"] + [f"{z[k]}%" for k in ("last25", "last30", "last35", "last40", "last50", "kept50")] for z in a]
        G.append(dict(
            slug="4-percent-rule-india",
            title="The 4% rule in India: how big a corpus lasts for life",
            seo="The 4% rule in India: retirement corpus, safe withdrawal rate and your freedom number",
            desc=f"Does taking 4% a year from a retirement corpus work in India? Tested on Indian market returns since {y0}: how long 22× to 40× your yearly spending last, and which to aim for.",
            answer=(f"The 4% rule says: take 4% of your corpus in the first year of retirement, raise it with inflation every year, and the money should last about 30 years. "
                    f"That needs a corpus of 25 times your yearly spending. On Indian market returns since {y0}, with inflation at {sw['inflation']:g}%, 25× lasted 30 years in {r(a, 4)['last30']} of 100 cases "
                    f"but 50 years in only {r(a, 4)['last50']}, so it is not 'forever' in India. For money that lasts for life, even if you stop work early, aim for about 33× (3% a year): "
                    f"it lasted 50 years in {r(a, 3)['last50']} of 100. To pass the corpus on with its value intact, aim for about 40× (2.5%)."),
            sections=[
                ("Where the 4% rule comes from", ["It comes from US research in the 1990s (William Bengen, then the 'Trinity study'): a mix of US shares and bonds, from which 4% a year rising with inflation survived every 30-year period in US history.",
                                                  f"India is different. Inflation has been higher (we assume {sw['inflation']:g}% a year), so the withdrawal grows faster, and debt returns are only a little above inflation. Both make a given rate run out sooner."]),
                ("The multiples, in plain words", ["ul", ["Yearly spending means what your investments must pay: your expenses in retirement, less any rent or pension. Not your house, not your income.",
                                                          f"20× (5% a year): lasted 25 years in {r(a, 5)['last25']} of 100 cases. A floor, not a target.",
                                                          f"22× (4.5% a year): lasted 25 years in {r(a, 4.5)['last25']} of 100. Suits retiring at 65 or later.",
                                                          f"25× (4% a year): lasted 30 years in {r(a, 4)['last30']} of 100, but 40 years in only {r(a, 4)['last40']}. Suits retiring at 60 to 64.",
                                                          f"28× (3.6% a year): lasted 35 years in {r(a, 3.6)['last35']} of 100. Suits retiring at 55 to 59; about 30× from 50 to 54.",
                                                          f"33× (3% a year): lasted 50 years in {r(a, 3)['last50']} of 100. Enough for life at almost any retirement age: a sensible 'freedom number'.",
                                                          f"40× (2.5% a year): after 50 years the corpus was still worth what it started with, in today's money, in {r(a, 2.5)['kept50']} of 100. This is the number for passing wealth on."]]),
                ("Tested on Indian markets", ["table", ["Corpus (year-1 withdrawal)", "Lasts 25 yrs", "30 yrs", "35 yrs", "40 yrs", "50 yrs", "Value kept, 50 yrs"], rows,
                                             f"{sw['sequences']:,} sequences of {sw['years']} years built from actual monthly returns of Indian equity, debt and gold funds, {sw['from']} to {sw['to']} (2008 and 2020 included), "
                                             f"in random 12-month blocks. Portfolio: 35% equity, 5% gold, 60% debt, rebalanced monthly. The withdrawal rises {sw['inflation']:g}% a year. Fund returns are after fund costs, before tax."]),
                ("Why aim for a number, not a probability", ["A plan that says 'your money lasts until 82 in 4 out of 5 markets' asks you to bet on how long you will live and on what markets will do. A target asks a simpler question: have you built 25 times what your investments must pay in a year? If yes, the withdrawal is a small enough share of the corpus to survive bad decades; if not, you know exactly how far there is to go.",
                                                             "So retirement is planned to a number, set by how long the money must last (to 90): 22× for retiring at 65 or later, 25× at 60 to 64, 28× at 55 to 59, 30× at 50 to 54, 33× to be free at any age, 40× to pass it on. 20× is a floor, not a target."]),
                ("If the number looks out of reach", ["ul", ["Start with the gap in rupees a month. That is the number to work towards, not a reason to give up.",
                                                             "Grow the income: ask for the raise, change jobs, learn the skill that pays more, build a second income. Over a career this moves the target more than any fund choice.",
                                                             "Raise your SIP with every increase in income, even by 5% a year.",
                                                             "Cut the costs that don't matter to you, and keep the ones that do.",
                                                             "Working two or three years longer both adds to the corpus and shortens the years it must pay for."]]),
                ("What a higher equity share does", [f"More equity makes the corpus grow faster but swing harder. At 60% equity, 4% a year lasted 50 years in {r(b, 4)['last50']} of 100 cases (against {r(a, 4)['last50']} at 35%), "
                                                     f"but early falls hurt more. Most retirees are better served by a modest equity share and a lower withdrawal rate than by a high equity share and a high one."]),
                ("Making any rate safer", ["ul", ["Skip the inflation increase after a year in which the portfolio fell. It costs little and adds years.",
                                                  "Keep two years of spending in liquid and arbitrage funds, so a fall never forces you to sell equity.",
                                                  "Count rent, pension and an annuity first: they shrink what the corpus has to pay.",
                                                  "Keep health cover going after you stop work. Medical costs are the most common reason retirement money runs out early.",
                                                  "Review every year. A rule of thumb is a starting point, not autopilot."]]),
            ],
            faq=[("Is the 4% rule safe in India?", f"For about 30 years, usually: it lasted 30 years in {r(a, 4)['last30']} of 100 cases on Indian market history. For a longer retirement, or to keep the corpus intact, use 3% or less."),
                 ("How much corpus do I need to retire in India?", "Take what your investments must pay each year in retirement, in today's money, after rent and pension. Multiply by 25 for a retirement from about 60, by 33 for one that lasts for life or starts early, and by 40 to pass the corpus on. Then grow it with inflation to your retirement date."),
                 ("Is it 25 times monthly or yearly expenses?", "Yearly. 25 times your monthly spending would be only about two years of spending."),
                 ("Does the 4% rule include tax?", "No. Withdrawals from equity and debt funds are taxed when you redeem; allow for that in the spending figure, or keep the rate a little lower.")],
            links=[("/plan/", "Work out your own freedom number"), ("/calculators/", "Calculators")],
        ))
    G += more_guides(d, f)
    G += explainers(d, f)
    return G


def explainers(d, f):
    """plain-English explainers of the terms on our fund pages, each with a live example (added Nov 2026)"""
    P = lambda v, n=2: "–" if v is None else f"{v:.{n}f}%"
    pc = lambda v, n=1: "–" if v is None else f"{v * 100:.{n}f}%"
    C, ex = f["cat"], f.get("ex")
    lc, mc, sc = C["Large Cap"], C["Mid Cap"], C["Small Cap"]
    exn = ex["name"] if ex else "a large flexi cap fund"
    G = []
    G.append(dict(
        slug="what-is-expense-ratio",
        title="Expense ratio: what it is, and why returns after it are what count",
        seo="What is expense ratio in mutual funds? Meaning, limits and what matters more",
        desc=f"The expense ratio is a fund's yearly running charge, taken out of its NAV, so every return a fund reports is already after it. What it includes, SEBI's limits, and what matters more.",
        answer=("The expense ratio (TER) is a fund's yearly running charge, as a percentage of what you hold. It is taken out of the fund's NAV every day, so you never see a bill, and every return the fund reports, including every figure on our site, is already after it. "
                "That is why a fund is best judged on its returns after costs: a fund with a higher expense ratio that has beaten its index by more has done more for its investors."),
        sections=[
            ("What it includes", ["ul", ["The fund house's management fee, and the costs of running the scheme (registrar, custodian, audit).",
                                         "In Regular plans, the distributor's commission. That is the whole gap between Regular and Direct.",
                                         "GST on the management fee. Brokerage on the fund's own trades is added within limits."]]),
            ("Why returns after costs matter more", ["A fund manager who beats the index by 6% a year after a 1% expense ratio has delivered 6% more than the index, in your hands. Looking at the expense ratio on its own would miss that. Judge funds on what they deliver after costs, over many periods, and on how they behave in falls."]),
            ("The limits", ["SEBI caps the expense ratio by the scheme's size: smaller equity funds may charge up to about 2.25% a year, the largest about 1%, plus taxes."]),
            ("How to use it", ["ul", ["Look at returns against the index after costs, over rolling periods: that already accounts for the expense ratio.",
                                      "Check consistency and behaviour in falls; they say more about a fund than its charge.",
                                      "Your statement shows the plan you hold; a Regular plan includes a distributor's service, paid out of its expense ratio."]]),
        ],
        faq=[("Is the expense ratio deducted from my investment?", "Not as a separate charge. It is taken from the fund's assets daily, so the NAV is always after costs."),
             ("Does the expense ratio change?", "Yes. Fund houses can change it within SEBI's limits and must disclose it; it usually falls as a fund grows."),
             ("What is a good expense ratio?", "On its own it says little: what matters is what the fund delivers after it. A fund's returns, and our ratings, are already net of its expenses.")],
        links=[("/learn/regular-vs-direct-mutual-funds/", "Regular vs Direct"), ("/learn/rolling-returns-mutual-funds/", "Rolling returns")],
    ))
    G.append(dict(
        slug="what-is-nav-in-mutual-funds",
        title="NAV in mutual funds: why a ₹10 fund is not cheaper than a ₹500 fund",
        seo="What is NAV in mutual funds? Why a low NAV is not cheaper",
        desc="NAV is the value of one unit of a mutual fund, worked out every business day. Why a low NAV doesn't mean a fund is cheap, and what actually matters.",
        answer="NAV (net asset value) is the value of one unit of a fund: everything the fund owns, minus its costs, divided by the number of units. It is worked out at the end of every business day. A ₹10 NAV is not cheaper than a ₹500 NAV: ₹10,000 buys 1,000 units of one and 20 of the other, and both grow by the same percentage if their portfolios do.",
        sections=[
            ("How it is worked out", ["ul", ["Add up the market value of everything the fund holds, plus cash.",
                                             "Subtract the fund's liabilities and the day's expenses.",
                                             "Divide by the number of units in issue."]]),
            ("Which NAV you get", ["ul", ["Equity funds: buy or sell before the 3 pm cut-off on a business day and you get that day's NAV, provided the money reaches the fund in time.",
                                         "Liquid and overnight funds have an earlier cut-off (1:30 pm).",
                                         "After the cut-off, the next business day's NAV applies."]]),
            ("What matters instead", ["ul", ["The return over time, compared with the fund's index and its peers.",
                                             "How consistently the fund has beaten its index, and how it held up in falls.",
                                             "A new fund (NFO) at ₹10 is not a bargain: it simply hasn't grown yet."]]),
        ],
        faq=[("Is a low NAV fund better to buy?", "No. Returns are in percentages; the NAV level makes no difference to what you earn."),
             ("Why do Regular and Direct plans have different NAVs?", "They start at the same NAV, but the Direct plan's lower cost makes it grow slightly faster, so the NAVs drift apart."),
             ("Where can I see a fund's NAV?", "On AMFI's website, the fund house's site, and every fund page on our site, updated each business day.")],
        links=[("/mutual-funds/", "Every fund's NAV and record"), ("/learn/how-to-choose-a-mutual-fund/", "How to choose a fund")],
    ))
    G.append(dict(
        slug="rolling-returns-mutual-funds",
        title="Rolling returns: the fairest way to judge a mutual fund",
        seo="Rolling returns in mutual funds explained, with a real example",
        desc="Rolling returns measure a fund over every 3-year period instead of one, so a lucky start or end date can't flatter it. How to read them, with a live example.",
        answer=("A single 3-year return depends on the day you start and stop counting. Rolling returns look at every 3-year period: starting each day over the last few years, how often was the fund ahead of its index, and by how much in the bad periods? "
                + (f"For example, {exn} was ahead of its index in {pc(ex['roll3y_hit_rate'], 0)} of rolling 3-year periods." if ex else "")),
        sections=[
            ("Why one period misleads", ["A fund measured from a market low looks brilliant; from a market high, poor. Two funds can swap places just by moving the end date a few months. Rolling returns remove that luck by using every start date."]),
            ("What we show for every fund", ["ul", ["How often the fund was ahead of its index over rolling 3-year periods (the 'hit rate').",
                                                   "The median margin over the index across those periods.",
                                                   "The worst 10% of periods: how far behind it fell when it was behind.",
                                                   "The same for rolling 1-year periods, for consistency over shorter spans."]]),
            ("How to read them", ["ul", ["A high hit rate with a positive median margin: the fund has added value fairly consistently.",
                                         "A high median but a low hit rate: a few great periods did the work; expect long dry spells.",
                                         "Compare funds only within the same category and against the same index."]]),
        ],
        faq=[("What is a good rolling return?", "One that beat the fund's own index in most periods. Many funds don't: in several categories the median fund was behind its index in most rolling 3-year periods."),
             ("Are rolling returns a forecast?", "No. They describe how consistent the record has been, which is more informative than one period, but not a prediction."),
             ("Where can I see them?", "On every fund page on our site, under consistency.")],
        links=[("/method/", "How our ratings use rolling returns"), ("/mutual-funds/flexi-cap/top-rated/", "Top-rated flexi cap funds")],
    ))
    G.append(dict(
        slug="what-is-tri-total-return-index",
        title="TRI: why funds must be compared with the total return index",
        seo="What is TRI (total return index)? Why fund returns are compared with it",
        desc="The total return index adds dividends to an index's price moves. Why SEBI requires funds to compare themselves with it, and how much difference it makes.",
        answer="A price index (like the Nifty 50 you see on the news) tracks share prices only. A total return index (TRI) also adds back the dividends those companies pay, as if reinvested. A fund collects those dividends too, so comparing it with the price index flatters it by roughly 1 to 1.5% a year. Since 2018 SEBI has required funds to show their returns against the TRI.",
        sections=[
            ("Why it matters", ["Over 10 years, 1.2% a year of dividends adds up to about 13% more wealth. A fund that 'beat the Nifty' by 1% a year against the price index may have fallen behind the TRI."]),
            ("What we use", ["ul", ["Every active fund is measured against its category's TRI: Nifty 100 for large caps, Nifty Midcap 150 for mid caps, Nifty Smallcap 250 for small caps, Nifty 500 for flexi caps, and so on.",
                                    "Index funds are measured against the TRI of the index they track.",
                                    "Hybrid funds against a blend of the Nifty 50 TRI and a bond yardstick."]]),
        ],
        faq=[("Is TRI the same as the Nifty?", "No. The Nifty 50 you see quoted is a price index; the Nifty 50 TRI adds reinvested dividends and is always higher over time."),
             ("Do index funds beat the TRI?", "Almost never: they track it minus their costs. The gap is their tracking difference."),
             ("Where can I see a fund against its TRI?", "On every fund page on our site, for 6 months, 1, 3 and 5 years.")],
        links=[("/learn/index-funds-vs-active-funds/", "Index funds vs active funds"), ("/insights/scoreboard/", "Funds vs their index")],
    ))
    G.append(dict(
        slug="cagr-vs-xirr",
        title="CAGR vs XIRR vs absolute return: which number to use",
        seo="CAGR vs XIRR vs absolute return in mutual funds, explained simply",
        desc="Absolute return, CAGR and XIRR explained with examples: which one to use for a lump sum, which for a SIP, and why your SIP's 'return' looks different from the fund's.",
        answer="Absolute return is the total gain as a percentage, ignoring time. CAGR is the steady yearly rate that turns your starting amount into the ending amount: use it for a single lump sum. XIRR does the same for money that went in (or out) on different dates, like a SIP: it is the right measure for your own portfolio.",
        sections=[
            ("A worked example", ["ul", ["₹1 lakh invested once, worth ₹2 lakh after 6 years: absolute return 100%; CAGR about 12.2% a year.",
                                         "₹10,000 a month for 3 years (₹3.6 lakh in), worth ₹4.4 lakh: absolute return 22%, but the average rupee was invested for only about 18 months, so the XIRR is about 13.5% a year."]]),
            ("Which to use", ["ul", ["A fund's 3-year or 5-year return: CAGR (as on every fund page).",
                                     "Your SIP or a portfolio with many purchases and withdrawals: XIRR.",
                                     "Under a year: absolute return, since annualising a few months exaggerates."]]),
        ],
        faq=[("Why is my SIP return different from the fund's return?", "The fund's return is a CAGR from one date; your SIP's XIRR depends on when each instalment went in and what the market did afterwards."),
             ("Is a higher XIRR always better?", "It is the true rate on your money, but compare it with what the same cash flows would have earned in the fund's index."),
             ("How do I calculate XIRR?", "Spreadsheet XIRR function with each investment as a negative amount and today's value as a positive one, with their dates; or use our SIP calculator.")],
        links=[("/calculators/sip/", "SIP calculator"), ("/calculators/lumpsum/", "Lump sum calculator")],
    ))
    G.append(dict(
        slug="volatility-and-sharpe-ratio",
        title="Volatility and the Sharpe ratio: how bumpy, and was it worth it?",
        seo="Standard deviation and Sharpe ratio in mutual funds, explained",
        desc=f"Volatility (standard deviation) measures how much a fund's returns swing; the Sharpe ratio asks whether the extra return paid for it. Typical volatility today: large caps {pc(lc.get('vol'))}, small caps {pc(sc.get('vol'))} a year.",
        answer=(f"Volatility, measured as the standard deviation of returns, shows how widely a fund's returns swing around their average: the median large cap fund's was about {pc(lc.get('vol'))} a year over the last 3 years, the median small cap fund's {pc(sc.get('vol'))}. "
                "The Sharpe ratio divides the return above a risk-free rate by that volatility: how much extra return each unit of swing earned."),
        sections=[
            ("Reading volatility", ["As a rough guide, in about two years out of three a fund's yearly return lands within one standard deviation of its average. Higher volatility means bigger swings both ways, and a harder ride to sit through."]),
            ("Reading the Sharpe ratio", ["ul", ["Higher is better, but only compare funds in the same category over the same period.",
                                                 "It treats rises and falls alike; downside capture and maximum drawdown say more about the falls.",
                                                 "Three years is a short sample; a Sharpe ratio can change a lot after one good or bad year."]]),
        ],
        faq=[("Is a low-volatility fund always safer?", "Usually smoother, but a fund can be low-volatility and still fall hard in a crash. Check its maximum drawdown too."),
             ("Do your ratings use the Sharpe ratio?", "Not directly; we use the information ratio (return over the index per unit of tracking error), downside behaviour and consistency, which suit comparing funds within a category better."),
             ("Where can I see these numbers?", "On every fund page and comparison page on our site.")],
        links=[("/learn/maximum-drawdown/", "Maximum drawdown"), ("/learn/downside-capture-ratio/", "Downside capture")],
    ))
    G.append(dict(
        slug="downside-capture-ratio",
        title="Downside capture: how much of the market's fall a fund takes",
        seo="Downside capture ratio in mutual funds, explained with real numbers",
        desc=f"Downside capture shows how much of the index's falls a fund took. The median large cap fund took {P(lc.get('down'), 0)} of its index's falls over 3 years; what that means and how to use it.",
        answer=(f"Downside capture compares a fund's returns in the months its index fell with the index's own returns in those months. A downside capture of 80% means that when the index fell 10%, the fund fell about 8% on average. "
                f"Today the median large cap fund's is about {P(lc.get('down'), 0)}, the median small cap fund's {P(sc.get('down'), 0)} (each against its own index). Lower is better, as long as the fund still keeps up when markets rise."),
        sections=[
            ("Why it matters", ["Losses hurt more than gains help: a 30% fall needs a 43% rise to recover. A fund that falls less recovers sooner, and is easier to hold on to, which is where most investors lose money."]),
            ("Read it with upside capture", ["ul", ["Upside capture is the same measure for rising months.",
                                                   "Up 100%, down 80%: the fund kept pace on the way up and fell less: the ideal.",
                                                   "Up 80%, down 80%: just a lower-risk fund; it gives up as much in rises as it saves in falls."]]),
        ],
        faq=[("What is a good downside capture?", "Below 100% means the fund fell less than its index in falling months; below 85% is notably defensive. Compare within a category."),
             ("Is it measured monthly?", "Yes, on our site: monthly returns over the last 3 years."),
             ("Can a fund have low downside capture and still lose money?", "Yes. It falls less than the index, not never.")],
        links=[("/learn/maximum-drawdown/", "Maximum drawdown"), ("/learn/volatility-and-sharpe-ratio/", "Volatility and Sharpe ratio")],
    ))
    G.append(dict(
        slug="maximum-drawdown",
        title="Maximum drawdown: the worst fall you would have sat through",
        seo="Maximum drawdown in mutual funds: what it is and typical falls by category",
        desc=f"Maximum drawdown is a fund's largest fall from a peak. Typical deepest falls over the last 3 years: large caps {pc(abs(lc['dd3']) if lc.get('dd3') is not None else None)}, small caps {pc(abs(sc['dd3']) if sc.get('dd3') is not None else None)}.",
        answer=(f"Maximum drawdown is the largest fall in a fund's NAV from a peak to a later low, before it recovered. It answers the question every investor faces: how much could I have been down at the worst moment? "
                f"Over the last 3 years the median large cap fund's deepest fall was about {pc(abs(lc['dd3']) if lc.get('dd3') is not None else None)}, the median small cap fund's {pc(abs(sc['dd3']) if sc.get('dd3') is not None else None)}. "
                "Over longer periods that include 2008 or 2020, falls of 35 to 60% have been normal for equity funds."),
        sections=[
            ("Why it matters", ["It tells you whether you could have held on. Most investors who lose money in equity funds lose it by selling near the bottom of a fall like this, not because the fund failed."]),
            ("How to use it", ["ul", ["Compare funds in the same category over the same period.",
                                      "Ask yourself honestly whether you would hold through that fall with your own money. If not, the category is too risky for you.",
                                      "Look at how long the fund took to recover, not just how far it fell."]]),
        ],
        faq=[("Is a smaller drawdown always better?", "It is easier to live with. But compare with the return: a fund that never falls much may also never rise much."),
             ("Which period do you use?", "The last 3 and 5 years, shown on every fund page."),
             ("How much can a small cap fund fall?", "Small cap funds fell 50 to 70% in 2008 and around 40% in early 2020; that is the risk that comes with their higher long-run returns.")],
        links=[("/learn/downside-capture-ratio/", "Downside capture"), ("/mutual-funds/small-cap/", "Small cap funds compared")],
    ))
    asl = f.get("as_lc")
    G.append(dict(
        slug="active-share-closet-index-funds",
        title="Active share: is your fund really active?",
        seo="Active share and closet index funds in India, with real numbers",
        desc=(f"Active share measures how different a fund's portfolio is from its index. The median large cap fund's is about {asl[0]:.0f}%; {asl[1]} of {asl[2]} are below 30%." if asl else "Active share measures how different a fund's portfolio is from its index, and how to spot an expensive index-hugger."),
        answer=("Active share is the share of a fund's portfolio that differs from its index: 0% is an index fund, 100% shares nothing with the index. A fund with a low active share charges active fees for a portfolio close to the index, and after costs it almost has to trail it. "
                + (f"Among large cap Regular plans, the median active share is about {asl[0]:.0f}%, and {asl[1]} of {asl[2]} are below 30%." if asl else "")),
        sections=[
            ("How it is worked out", ["For each stock in the fund or the index, take the difference between its weight in the fund and in the index; add those up and halve the total. We use each fund's latest monthly portfolio, against index funds that track its benchmark."]),
            ("What we do with it", ["ul", ["A fund with active share below 50% (30% for large caps) and no 3-year return over its index is flagged as a closet indexer on our site, and its rating is capped.",
                                           "Active share is one input to our ratings for active funds."]]),
            ("What it does not tell you", ["High active share means different, not better. A very different portfolio can do much better or much worse than the index."]),
        ],
        faq=[("What is a good active share?", "Above about 60% for a fund charging active fees is a common guide; large cap funds are naturally lower because their universe is only 100 stocks."),
             ("Should I avoid funds with a low active share?", "Look at the record first. A fund that hugs its index has little room to beat it; we prefer funds that are genuinely different and have used that to beat their index consistently."),
             ("Where can I see a fund's active share?", "On its page on our site, when its monthly portfolio is available.")],
        links=[("/learn/index-funds-vs-active-funds/", "Index funds vs active funds"), ("/learn/mutual-fund-portfolio-overlap/", "Fund overlap")],
    ))
    G.append(dict(
        slug="stp-and-swp",
        title="STP and SWP: moving money in, and taking an income out",
        seo="STP vs SWP in mutual funds: how they work, tax and when to use each",
        desc="A systematic transfer plan moves a lump sum into equity gradually; a systematic withdrawal plan pays you a regular income from a fund. How each works, how they are taxed, and when to use them.",
        answer="A systematic transfer plan (STP) moves a fixed amount every week or month from one fund (usually liquid or arbitrage) into another (usually equity), so a lump sum goes in gradually. A systematic withdrawal plan (SWP) sells a fixed amount every month and pays it to your bank: a regular income from your investments. Each transfer or withdrawal is a redemption, taxed on its gain.",
        sections=[
            ("When to use an STP", ["ul", ["A bonus, inheritance or property sale that you want in equity without investing it all on one day.",
                                           "Typical length: 6 to 12 months, weekly or monthly; longer if a fall right after investing would worry you.",
                                           "Park the money in a liquid or arbitrage fund first; arbitrage funds are taxed as equity, which helps in higher slabs."]]),
            ("When to use an SWP", ["ul", ["A regular income in retirement, from a corpus held in hybrid or debt funds (and some equity).",
                                           "Keep the yearly withdrawal modest relative to the corpus; see our guide to the 4% rule.",
                                           "Each withdrawal is part capital and part gain, so only the gain is taxed, which often makes an SWP more tax-efficient than interest income."]]),
            ("Tax and costs", ["Every STP transfer and SWP withdrawal is a sale: units held under 12 months in equity funds pay 20% on their gain, and exit loads apply to units still inside the load period. Start an SWP from units that are over a year old."]),
        ],
        faq=[("Is an STP better than a lump sum?", "A lump sum usually ends higher because more money is invested for longer; an STP lowers the regret of investing just before a fall."),
             ("How much can I withdraw through an SWP?", "Any fixed amount, but if it is more than the corpus earns, the corpus shrinks. See our SWP calculator."),
             ("Are STP and SWP free?", "The fund houses don't charge for them, but exit loads and tax apply to each transfer or withdrawal.")],
        links=[("/learn/4-percent-rule-india/", "The 4% rule in India"), ("/learn/sip-vs-lump-sum/", "SIP vs lump sum"), ("/learn/mutual-fund-exit-load/", "Exit loads")],
    ))
    return G


def more_guides(d, f):
    """ELSS, exit loads, when to sell, flexi vs multi cap, how many funds (added Nov 2026)"""
    P = lambda v, n=2: "–" if v is None else f"{v:.{n}f}%"
    pc = lambda v: "–" if v is None else f"{v * 100:.1f}%"
    C = f["cat"]
    el, fx, mc = C["ELSS"], C["Flexi Cap"], C["Multi Cap"]
    ov = d.get("overlap", {})
    tax80 = 150000 * 0.312
    G = []
    G.append(dict(
        slug="elss-tax-saving-mutual-funds",
        title="ELSS funds: the tax saving, the 3-year lock-in, and who they still suit",
        seo="ELSS tax saving mutual funds: 80C, lock-in, old vs new regime",
        desc=f"ELSS explained: up to ₹1.5 lakh deduction under 80C in the old tax regime (worth up to ₹{tax80:,.0f}), a 3-year lock-in per instalment, how {el['n']} ELSS funds compare, and when ELSS still makes sense.",
        answer=(f"An ELSS fund is a diversified equity fund with a 3-year lock-in. Under the old tax regime, up to ₹1.5 lakh a year invested in it is deductible under Section 80C, which saves up to ₹{tax80:,.0f} for someone in the 30% slab (with cess). "
                "Under the new regime, which is the default, there is no 80C deduction, so ELSS is just an equity fund with a lock-in. Choose it for the tax saving only if you file under the old regime."),
        sections=[
            ("How it works", ["ul", ["At least 80% in equity, across company sizes; most ELSS funds look like flexi cap funds.",
                                     "Each purchase is locked for 3 years from its own date. A monthly SIP means each instalment unlocks 3 years after it was made.",
                                     "The shortest lock-in of the Section 80C options (PPF: 15 years; tax-saving FDs: 5 years).",
                                     "After the lock-in, gains are taxed like any equity fund: 12.5% on long-term gains above ₹1.25 lakh a year."]]),
            ("Old regime or new?", [f"The deduction exists only in the old tax regime. If your other deductions (home-loan interest, HRA, 80D) don't make the old regime cheaper for you, ELSS saves no tax; then an ordinary flexi cap fund does the same job without the lock-in. Check which regime you file under before buying ELSS for tax."]),
            ("The numbers today", ["ul", [f"{el['n']} ELSS schemes; median expense ratio {P(el['ter_r'])} for Regular plans and {P(el['ter_d'])} for Direct.",
                                          f"{el['beat3']} of {el['n3']} Regular plans beat their index (Nifty 500 total return) over the last 3 years." if el["n3"] else "",
                                          f"Median 3-year return: {pc(el['ret3'])} a year (Regular plans, past returns, not a forecast)." if el["ret3"] is not None else ""]]),
            ("Using it well", ["ul", ["Invest through the year by SIP rather than in a rush in March: you avoid putting the whole year's amount in at one price.",
                                      "Don't redeem the moment the lock-in ends just because you can; treat it as part of your equity allocation.",
                                      "One ELSS fund is enough. It counts towards your flexi-cap-style holdings, so check overlap with them."]]),
        ],
        faq=[("Can I withdraw ELSS before 3 years?", "No. Each investment is locked for 3 years from its own date, even in an emergency."),
             ("Is ELSS worth it under the new tax regime?", "Not for tax. Without the 80C deduction it is an ordinary equity fund with a 3-year lock-in."),
             ("How much can I claim?", "Up to ₹1.5 lakh a year under Section 80C, shared with PPF, EPF, life insurance premiums, home-loan principal and other 80C items.")],
        links=[("/calculators/income-tax-old-vs-new/", "Calculator: old vs new regime, and what ELSS saves you"), ("/mutual-funds/elss/", "Every ELSS fund compared"), ("/mutual-funds/elss/top-rated/", "Top-rated ELSS funds this month"), ("/learn/capital-gains-tax-on-mutual-funds/", "Tax on fund gains")],
    ))
    G.append(dict(
        slug="mutual-fund-exit-load",
        title="Exit loads on mutual funds: what they are and how to avoid paying them",
        seo="Mutual fund exit load explained: equity, liquid, arbitrage, SIP and STP",
        desc="What a mutual fund exit load is, the usual charges for equity, liquid, arbitrage and index funds, how it applies to SIPs, switches and STPs, and how to avoid paying it.",
        answer=("An exit load is a charge for redeeming units within a set period after buying them, deducted from the money you receive. Most equity funds charge about 1% on units sold within 12 months; ELSS has a lock-in instead; liquid funds have a tiny graded charge for the first 6 days; "
                "arbitrage funds often charge about 0.25% within a month. Each SIP instalment has its own clock, so time your redemptions by the age of each instalment."),
        sections=[
            ("Typical exit loads", ["ul", ["Equity funds (large, mid, small, flexi cap and similar): usually 1% within 12 months; some use 6 months or a graded scale.",
                                           "ELSS: no exit load, but a 3-year lock-in.",
                                           "Liquid funds: a small graded load (a few thousandths of a percent) for redemptions within 6 days, then nil.",
                                           "Arbitrage funds: commonly about 0.25% within 15 to 30 days.",
                                           "Index funds: often nil or a small load for a few days or weeks.",
                                           "Debt funds: often nil; some charge for short periods. The scheme document has the exact terms."]]),
            ("Where it catches people out", ["ul", ["SIPs: each instalment is a separate purchase. Redeeming everything after 13 months of SIP still charges the load on the last 12 instalments.",
                                                   "Switches between funds, and Regular to Direct, count as a redemption, so the load applies.",
                                                   "STPs and SWPs are a series of redemptions; transfers out of units still inside the load period are charged.",
                                                   "Units go out first in, first out: the oldest units are sold first."]]),
            ("How it works with tax", ["The load is deducted from the redemption value, so your capital gain is worked out on what you actually receive. It is a cost on top of any tax. The load goes back into the scheme for the remaining investors, not to the fund house's profit."]),
            ("How to avoid it", ["ul", ["Check the load period before redeeming; waiting a few weeks often removes it, and after 12 months the gain also becomes long-term.",
                                        "Redeem the older units: if you need part of the money, the oldest units leave first and are usually out of the load period.",
                                        "For money you may need soon, use liquid or arbitrage funds rather than equity funds."]]),
        ],
        faq=[("Is exit load charged on gains or on the whole amount?", "On the redemption value of the units sold within the load period, whether or not they made a gain."),
             ("Does exit load apply to SIP?", "Yes, to each instalment separately, counted from that instalment's date."),
             ("Where do I find a fund's exit load?", "In the scheme information document and on the fund's factsheet; it can change, and the terms when you invested apply to those units.")],
        links=[("/learn/capital-gains-tax-on-mutual-funds/", "Tax on fund gains"), ("/calculators/capital-gains-tax/", "Capital gains tax calculator")],
    ))
    G.append(dict(
        slug="when-to-sell-a-mutual-fund",
        title="When to sell a mutual fund, and when not to",
        seo="When to sell a mutual fund: five good reasons, and what selling costs",
        desc="Five good reasons to sell or switch a mutual fund, the reasons that are not, what selling costs in tax and exit load, and how to do it in the cheapest order.",
        answer=("Sell or switch a fund only for a reason that will still matter in five years: your goal is near, your mix has drifted far from plan, you own too many overlapping funds, the fund has broken (a manager change, a mandate breach, years at the bottom of its category), "
                "or a tax opportunity. One bad year is not a reason. Every sale costs tax and often an exit load, so first redirect new money, and sell last."),
        sections=[
            ("Five good reasons", ["ul", ["Your goal is close: money needed within 3 to 5 years should move step by step from equity to debt or arbitrage funds.",
                                         "Your mix has drifted: one part of your portfolio is far above its target, say small caps grown from 25% to 40%.",
                                         "Too many funds that hold the same stocks: two funds sharing more than half their portfolios are close to one bet.",
                                         "The fund has broken: a new fund manager with a different style, a merger, a portfolio that breaks its category's rules, or years in the bottom third of its category with no sign of change.",
                                         "Tax: booking up to ₹1.25 lakh of long-term gains each year tax-free and reinvesting."]]),
            ("Reasons that are not good enough", ["ul", ["One bad year, or a fall in the market.",
                                                         "Another fund did better last year: last year's leaders are often not next year's.",
                                                         "A rating moved one step: ratings describe the record so far; a fund that slips from A to B is usually worth holding."]]),
            ("What selling costs", [f"Equity units held 12 months or less: 20% tax on the gain plus usually a 1% exit load. Over 12 months: 12.5% on gains above ₹1.25 lakh a year, often no load. Waiting a few weeks can turn a 20% tax into zero within the exemption. See our guides on tax and exit loads."]),
            ("The cheapest order", ["ul", ["Stop new money into the fund, and point SIPs at the funds you want more of. This costs nothing.",
                                           "Move money parked in liquid or arbitrage funds with a weekly transfer.",
                                           "Sell the oldest units first: they are usually long-term and out of any exit load.",
                                           "Sell the rest as each lot turns 12 months old, using the ₹1.25 lakh exemption each financial year.",
                                           "Write down why you sold, and what would make you buy back."]]),
        ],
        faq=[("Should I sell a fund that is down?", "Not for that reason alone. Check whether the fund has fallen with its category and index, or behind them for years."),
             ("How often should I review my funds?", "Once a year, and after any large market move or change in your goals. Monthly checking leads to too much trading."),
             ("Is switching from Regular to Direct a sale?", "Yes: tax and exit load apply as for any redemption.")],
        links=[("/invest/portfolio-review/", "Portfolio review"), ("/portfolio-check/", "Check your portfolio's overlap"), ("/learn/mutual-fund-exit-load/", "Exit loads explained")],
    ))
    G.append(dict(
        slug="flexi-cap-vs-multi-cap",
        title="Flexi cap vs multi cap funds: the difference that matters",
        seo="Flexi cap vs multi cap funds: SEBI rules, small-cap exposure, which to choose",
        desc=(f"Flexi cap funds can hold any mix of company sizes; multi cap funds must hold at least 25% each in large, mid and small caps. What that means for risk, with figures from {fx['n']} flexi cap and {mc['n']} multi cap funds."),
        answer=(f"A multi cap fund must keep at least 25% each in large, mid and small companies, so it always has a sizeable small-cap share: the median multi cap fund holds about {P(mc['small'], 0)} in small caps. "
                f"A flexi cap fund can hold any mix and usually leans to large companies: the median holds about {P(fx['small'], 0)} in small caps. "
                "Choose multi cap for a fixed spread across sizes and more small-cap risk; flexi cap for a manager who can move between sizes, usually with less risk."),
        sections=[
            ("The SEBI rules", ["ul", ["Multi cap: at least 75% in equity, with at least 25% each in large caps (top 100), mid caps (101 to 250) and small caps (beyond 250).",
                                       "Flexi cap: at least 65% in equity, in any proportion of large, mid and small caps."]]),
            ("What they actually hold", ["ul", [f"Median flexi cap fund: about {P(fx['large'], 0)} large, {P(fx['mid'], 0)} mid, {P(fx['small'], 0)} small caps (ranging from {P(fx['small_lo'], 0)} to {P(fx['small_hi'], 0)} in small caps)." if fx["large"] is not None else "",
                                                f"Median multi cap fund: about {P(mc['large'], 0)} large, {P(mc['mid'], 0)} mid, {P(mc['small'], 0)} small caps." if mc["large"] is not None else "",
                                                "Our figures use each fund's latest monthly portfolio and AMFI's list of company sizes; the remainder is cash, foreign shares or companies not on the list."]]),
            ("How they have behaved", ["ul", [f"Flexi cap: {fx['beat3']} of {fx['n3']} Regular plans beat the Nifty 500 total-return index over 3 years; median deepest fall in that time {pc(abs(fx['dd3']) if fx['dd3'] is not None else None)}." if fx["n3"] else "",
                                              f"Multi cap: {mc['beat3']} of {mc['n3']} beat the Nifty 500 Multicap 50:25:25 index; median deepest fall {pc(abs(mc['dd3']) if mc['dd3'] is not None else None)}." if mc["n3"] else "",
                                              "Each is measured against its own index, so compare funds within a category rather than across the two."]]),
            ("Which to choose", ["ul", ["You want one fund to cover all company sizes, with steady small-cap exposure: multi cap.",
                                        "You want the manager to decide, and usually a gentler ride: flexi cap.",
                                        "If you already own a small cap fund, a multi cap adds more of the same small-cap risk; a flexi cap overlaps less.",
                                        "Holding both is reasonable only if their portfolios overlap less than about half."]]),
        ],
        faq=[("Is multi cap riskier than flexi cap?", "Usually, because it must hold at least 25% in small caps, which fall harder in bad markets."),
             ("Can a flexi cap fund hold only large caps?", "Yes; SEBI sets no minimum for any company size, only for equity as a whole."),
             ("Which index are they compared with?", "Flexi cap with the Nifty 500 total-return index; multi cap with the Nifty 500 Multicap 50:25:25 index, which keeps the same 25% small-cap floor.")],
        links=[("/mutual-funds/flexi-cap/top-rated/", "Top-rated flexi cap funds"), ("/mutual-funds/multi-cap/top-rated/", "Top-rated multi cap funds"), ("/#compare", "Compare two funds")],
    ))
    G.append(dict(
        slug="how-many-mutual-funds-should-i-own",
        title="How many mutual funds should you own?",
        seo="How many mutual funds should I own? Why 4 to 7 is usually enough",
        desc="How many mutual funds is enough: why 4 to 7 equity funds usually cover everything, how overlap makes extra funds pointless, and how to cut a long list down.",
        answer=("For most people, 4 to 7 equity funds is enough: one or two per role (a large cap or index core, a flexi or multi cap, a mid cap, a small cap if your horizon is long), plus a liquid or arbitrage fund for short-term money. "
                "Beyond that, extra funds mostly hold the same stocks again: " + (f"India's five largest large cap funds share about {ov['Large Cap']:.0f}% of their portfolios pairwise. " if "Large Cap" in ov else "") + "More funds add paperwork, not diversification."),
        sections=[
            ("One fund per job", ["ul", ["Core: a large cap fund with a consistent record against its index.",
                                         "All sizes: a flexi cap or multi cap fund.",
                                         "Growth: a mid cap or large & mid cap fund.",
                                         "Higher growth, higher swings: a small cap fund, only for money you won't need for 7 to 10 years.",
                                         "Short-term money: a liquid or arbitrage fund, not equity."]]),
            ("Why more funds don't help", [("Diversified funds in the same category hold many of the same companies. " + (f"Among the five largest flexi cap funds, any two share about {ov['Flexi Cap']:.0f}% of their portfolios; among mid cap funds about {ov.get('Mid Cap', 0):.0f}%. " if "Flexi Cap" in ov else "")
                                            + "Ten funds can amount to the same thirty stocks, with ten statements and ten nominations to keep up.")]),
            ("Cutting a long list down", ["ul", ["Group your funds by role (core, all sizes, mid, small, short-term).",
                                                 "Within each group, keep the one or two with the best long-run record against their index and the least overlap with each other.",
                                                 "Point SIPs only at the funds you keep; stop new money into the rest.",
                                                 "Sell the others in a tax-sensible order: oldest units first, within the yearly ₹1.25 lakh exemption where you can (see our guide on when to sell)."]]),
            ("When more funds make sense", ["ul", ["Different fund houses for the same role, so one house's style doesn't dominate.",
                                                   "Separate goals with different time frames, such as retirement and a child's education.",
                                                   "Very large portfolios, where a second fund in a role caps the risk of one manager."]]),
        ],
        faq=[("Is it bad to own 10 or more mutual funds?", "Not harmful in itself, but it usually means heavy overlap and more paperwork than needed."),
             ("Should I own funds from different fund houses?", "Yes, where you can: a single house's investment style can lag for years."),
             ("How do I check overlap?", "Use our portfolio check or the compare tool: overlap above about half means two funds are close to one bet.")],
        links=[("/portfolio-check/", "Check your portfolio's overlap"), ("/learn/when-to-sell-a-mutual-fund/", "When to sell a fund"), ("/invest/portfolio-review/", "Portfolio review")],
    ))
    return G


def _swr():
    import json, pathlib
    p = pathlib.Path(__file__).parent / "planner" / "swr.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def learn_pages(B, funds, hold, ins, urls, as_of):
    d = _data(funds, hold, ins)
    f = _figs(funds, ins)
    e = B.e
    gs = guides(d, f)
    for g in gs:
        path = f"/learn/{g['slug']}/"
        secs = ""
        for head, body in g["sections"]:
            if body and body[0] == "table":
                inner = ("<div class='tablewrap'><table><thead><tr>" + "".join(f"<th class='{'l' if i == 0 else ''}'>{e(h)}</th>" for i, h in enumerate(body[1]))
                         + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td class='{'l' if i == 0 else 'num'}'>{e(c)}</td>" for i, c in enumerate(row)) + "</tr>" for row in body[2])
                         + f"</tbody></table></div><p class='note' style='margin-top:8px'>{e(body[3])}</p>")
            elif body and body[0] == "ul":
                inner = "<ul>" + "".join(f"<li>{e(x)}</li>" for x in body[1] if x) + "</ul>"
            else:
                inner = "".join(f"<p>{e(x)}</p>" for x in body if x)
            if inner.strip("<ul></ul>"):
                secs += f"<div class='inv-sec'><h2>{e(head)}</h2><div class='body'>{inner}</div></div>"
        faq = "".join(f"<details class='faq'><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in g["faq"])
        others = "".join(f"<li><a href='/learn/{o['slug']}/'>{e(o['title'])}</a></li>" for o in gs if o is not g)
        more = "".join(f"<a class='btn' href='{u}'>{e(t)}</a>" for u, t in g["links"])
        body = f"""{CSS}<section class="band" style="padding-top:28px"><div class="wrap"><div class="inv-page">
<nav aria-label="Breadcrumb" class="muted" style="font-size:13.5px"><a href="/learn/">Learn</a> › {e(g['title'])}</nav>
<div class="eyebrow" style="margin-top:16px">Investor guide</div>
<h1 style="font-size:clamp(30px,4.2vw,46px);margin-top:10px;max-width:24ch">{e(g['title'])}</h1>
<p class="muted" style="margin-top:10px;font-size:13.5px">Aeterna Wealth · figures from our fund data, updated {B.dmy(as_of)}</p>
<div class="card" style="margin-top:22px;border-left:4px solid var(--teal)"><div class="eyebrow">The short answer</div><p style="margin-top:8px;font-size:16.5px;line-height:1.6">{e(g['answer'])}</p></div>
<div style="margin-top:26px">{secs}<div class='inv-sec'><h2>Common questions</h2><div class='body'>{faq}</div></div></div>
<div class="inv-cta"><div><h2>Want this worked out for your money?</h2><p>A first conversation is free. We reply within one working day.</p></div><a class="btn" href="/contact/">Talk to us</a></div>
<div class="inv-more">{more}</div>
<div class='inv-sec' style="margin-top:26px"><h2>More guides</h2><div class='body'><ul>{others}</ul></div></div>
<p class="note" style="margin-top:20px">General information, not investment or tax advice for your situation. Mutual fund investments are subject to market risks; read all scheme-related documents carefully. Past performance does not guarantee future returns.</p>
</div></div></section>"""
        art = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"][:110], "description": g["desc"],
               "datePublished": "2026-11-06", "dateModified": as_of, "inLanguage": "en-IN", "author": {"@id": B.SITE + "/#org"},
               "publisher": {"@id": B.SITE + "/#org"}, "image": B.SITE + "/og.png", "mainEntityOfPage": B.SITE + path}
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
                  "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in
                                 [(g["title"], g["answer"])] + g["faq"]]}
        B.write(path, B.page(g["seo"] + " | Aeterna Wealth", g["desc"], path, body,
                             (art, faq_ld, B.crumbs([("Learn", "/learn/"), (g["title"], path)]))))
        urls.append((path, "weekly", "0.8"))
    import illustrations as ILL
    def _ic(sl):
        for k, v in (("tax", "tax"), ("elss", "tax"), ("drawdown", "fall"), ("capture", "fall"), ("sip", "calendar"), ("swp", "calendar"), ("4-percent", "coins"),
                     ("pms", "layers"), ("overlap", "dots"), ("how-many", "dots"), ("active", "lens"), ("index", "lens"), ("choose", "compass"), ("sell", "compass"),
                     ("expense", "coins"), ("nav", "coins"), ("regular", "people"), ("cagr", "growth"), ("rolling", "growth"), ("tri", "bars"), ("volatility", "bars"),
                     ("flexi", "scale"), ("exit", "calendar")):
            if k in sl:
                return v
        return "growth"
    cards = "".join(f"<a class='card stack sol' href='/learn/{g['slug']}/' style='gap:6px;text-decoration:none;color:inherit'>{ILL.icon(_ic(g['slug']), 44)}<b style='font:500 19px/1.3 var(--f-display)'>{e(g['title'])}</b>"
                    f"<span class='muted' style='font-size:14px'>{e(g['desc'][:140].rsplit(' ', 1)[0])}…</span></a>" for g in gs)
    body = f"""{CSS}<section class="band" style="padding-top:28px"><div class="wrap"><div class="inv-page">
<div class="eyebrow">Learn</div><h1 style="font-size:clamp(32px,4.4vw,48px);margin-top:10px">Investor guides</h1>
<p class="lede" style="margin-top:12px;max-width:70ch">Straight answers to the questions Indian investors ask most, with figures worked out from our own fund data and updated every weekday.</p>
<div class="grid g3" style="margin-top:26px">{cards}</div>
<p style="margin-top:22px"><a class="btn" href="/insights/">This month's insights</a> <a class="btn" href="/calculators/">Calculators</a></p>
</div></div></section>"""
    B.write("/learn/", B.page("Investor guides: mutual funds, SIPs, tax, PMS | Aeterna Wealth",
                              "Straight answers to the questions Indian investors ask most: choosing a fund, SIP vs lump sum, Regular vs Direct, overlap, tax, exit loads, ELSS, when to sell, flexi vs multi cap and PMS.",
                              "/learn/", body, (B.crumbs([("Learn", "/learn/")]),)))
    urls.append(("/learn/", "weekly", "0.8"))
