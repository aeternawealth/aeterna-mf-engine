"""AMFI's NAVAll sometimes leaves a line's plan and option blank, or mislabels them. Nov 2026: Motilal Oswal Midcap,
HSBC Small Cap, Tata Nifty 50 Index and 17 more schemes were missing from the site; Kotak Active Momentum's Regular
growth and IDCW labels were swapped. The scheme master's line names fill the gaps without disturbing labelled schemes."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine import ingest  # noqa: E402

HEAD = "Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Plan;Option;Net Asset Value;Date\n"
CAT_MID = "Open Ended Schemes(Equity Scheme - Mid Cap Fund)\n"
CAT_LARGE = "Open Ended Schemes(Equity Scheme - Large Cap Fund)\n"
NAVALL = (HEAD + CAT_MID + "Motilal Oswal Mutual Fund\n"
          "127044;INF1;INF2;Motilal Oswal Midcap Fund;;;48.5;20-Nov-2026\n"
          "127042;INF3;-;Motilal Oswal Midcap Fund;;;120.5;20-Nov-2026\n"
          "127040;INF4;INF5;Motilal Oswal Midcap Fund;;;47.0;20-Nov-2026\n"
          "127039;INF6;-;Motilal Oswal Midcap Fund;;;104.1;20-Nov-2026\n"
          + CAT_LARGE + "Edelweiss Mutual Fund\n"
          "200001;INF7;-;Edelweiss Large Cap Fund;Regular Plan;Growth;80.0;20-Nov-2026\n"
          "200002;INF8;-;Edelweiss Large Cap Fund;Direct Plan;Growth;95.0;20-Nov-2026\n"
          "111935;INF9;-;Edelweiss Large Cap Fund;;;79.0;20-Nov-2026\n"
          "Kotak Mahindra Mutual Fund\n"
          "153753;INFa;-;Kotak Active Momentum Fund;Direct Plan;Growth Option;10.5;20-Nov-2026\n"
          "153755;INFb;-;Kotak Active Momentum Fund;Regular Plan;Payout of IDCW option- Direct;10.4;20-Nov-2026\n"
          "153756;INFc;-;Kotak Active Momentum Fund;Regular Plan;Growth;10.4;20-Nov-2026\n"
          "Old Mutual Fund\n"
          "300001;INFd;-;Closed Large Cap Fund;;;12.0;24-Apr-2020\n")
MASTER = ("AMC,Code,Scheme Name,Scheme Type,Scheme Category,Scheme NAV Name,Min,Launch,Closure,ISIN\n"
          "M,127044,Motilal Oswal Midcap Fund,Open Ended,Mid Cap,Motilal Oswal Midcap Fund-Direct - IDCW Payout/Reinvestment,500,,,x\n"
          "M,127042,Motilal Oswal Midcap Fund,Open Ended,Mid Cap,Motilal Oswal Midcap Fund-Direct Plan-Growth Option,500,,,x\n"
          "M,127040,Motilal Oswal Midcap Fund,Open Ended,Mid Cap,Motilal Oswal Midcap Fund-Regular - IDCW Payout/Reinvestment,500,,,x\n"
          "M,127039,Motilal Oswal Midcap Fund,Open Ended,Mid Cap,Motilal Oswal Midcap Fund-Regular Plan-Growth Option,500,,,x\n"
          "E,111935,Edelweiss Large Cap Fund,Open Ended,Large Cap,Edelweiss Large Cap Fund -Plan B - Growth option,500,,,x\n"
          "K,153755,Kotak Active Momentum Fund,Open Ended,Thematic,Kotak Active Momentum Fund - Regular Plan - Growth,500,,,x\n"
          "K,153756,Kotak Active Momentum Fund,Open Ended,Thematic,Kotak Active Momentum Fund - Regular Plan - IDCW - Payout & Reinvestment,500,,,x\n"
          "O,300001,Closed Large Cap Fund,Open Ended,Large Cap,Closed Large Cap Fund - Regular Plan - Growth,500,,,x\n")


def _universe():
    return ingest.build_universe(ingest.fill_plan_option(ingest.parse_navall(NAVALL), MASTER))


def test_unlabelled_scheme_is_added_with_both_plans():
    u = _universe()
    m = u[u["name"] == "Motilal Oswal Midcap Fund"].set_index("plan_type")["code"].to_dict()
    assert m == {"Direct": 127042, "Regular": 127039}


def test_legacy_line_does_not_replace_current_plan():
    u = _universe()
    e = u[u["name"] == "Edelweiss Large Cap Fund"].set_index("plan_type")["code"].to_dict()
    assert e == {"Regular": 200001, "Direct": 200002}       # not 111935 (Plan B)


def test_mislabelled_growth_line_is_corrected():
    u = _universe()
    k = u[u["name"] == "Kotak Active Momentum Fund"].set_index("plan_type")["code"].to_dict()
    assert k.get("Regular") == 153755


def test_closed_scheme_stays_out():
    assert "Closed Large Cap Fund" not in set(_universe()["name"])


def test_no_master_changes_nothing():
    d = ingest.parse_navall(NAVALL)
    assert ingest.fill_plan_option(d, "").equals(d)


def test_cumulative_option_counts_as_growth():
    txt = (HEAD + "Open Ended Schemes(Equity Scheme - Sectoral/ Thematic)\n" + "ICICI Prudential Mutual Fund\n"
           "145896;INFx;-;ICICI Prudential India Opportunities Fund;Regular Plan;Cumulative;38.24;20-Nov-2026\n"
           "145897;INFy;-;ICICI Prudential India Opportunities Fund;Direct Plan;Cumulative;42.16;20-Nov-2026\n"
           "145899;INFz;INFw;ICICI Prudential India Opportunities Fund;Regular Plan;IDCW;22.32;20-Nov-2026\n")
    u = ingest.build_universe(ingest.parse_navall(txt))
    assert sorted(u["code"]) == [145896, 145897]


def test_live_line_beats_a_line_amfi_stopped_pricing():
    txt = (HEAD + "Open Ended Schemes(Debt Scheme - Banking and PSU Fund)\n" + "Sundaram Mutual Fund\n"
           "100781;INFr;-;Sundaram Banking and PSU Debt Fund;Regular Plan;Retail GROWTH;30.1;28-Jun-2024\n"
           "100784;INFs;-;Sundaram Banking and PSU Debt Fund;Regular Plan;GROWTH;45.9;20-Nov-2026\n")
    u = ingest.build_universe(ingest.parse_navall(txt))
    assert list(u["code"]) == [100784]


def _pick(cat, amc, rows):
    """rows: (code, name, plan, option, nav, scheme master line name) -> {plan type: code}"""
    txt = HEAD + f"Open Ended Schemes({cat})\n{amc}\n" + "".join(f"{c};I{c};-;{n};{p};{o};{v};24-Dec-2026\n" for c, n, p, o, v, _ in rows)
    mst = "AMC,Code,Scheme Name,Scheme Type,Scheme Category,Scheme NAV Name,Min,Launch,Closure,ISIN\n" + "".join(
        f"A,{c},{n},Open Ended,x,{m},500,,,x\n" for c, n, _, _, _, m in rows)
    u = ingest.build_universe(ingest.fill_plan_option(ingest.parse_navall(txt), mst))
    return u.set_index("plan_type")["code"].to_dict()


def test_closed_or_side_option_never_replaces_the_growth_plan():
    """Dec 2026: 24 plans followed one, because the older code won. The marker can sit in any of AMFI's columns."""
    reg, d = "Regular Plan", "Direct Plan"
    liq, gilt = "Debt Scheme - Liquid Fund", "Debt Scheme - Gilt Fund"
    assert _pick(liq, "UTI Mutual Fund", [
        (102009, "UTI - Liquid Fund", reg, "Discontinued Growth", 426.0, "UTI Liquid Fund - Discontinued - Regular Plan -Growth"),
        (102012, "UTI - Liquid Fund", reg, "Growth", 469.5, "UTI Liquid Fund - Regular Plan - Growth Option")]) == {"Regular": 102012}
    n = "Nippon India Growth Mid Cap Fund"                                # 'Growth' in the scheme's own name
    assert _pick("Equity Scheme - Mid Cap Fund", "Nippon India Mutual Fund", [
        (100376, n, reg, "Bonus Option", 733.9, n + "-Growth Plan-Bonus Option"),
        (100377, n, reg, "Growth Option", 4408.5, n + "-Growth Plan-Growth Option")]) == {"Regular": 100377}
    assert _pick(liq, "Baroda BNP Paribas Mutual Fund", [                 # only the scheme master says so
        (101408, "BARODA LIQUID FUND", "", "Growth Option", 4839.7, "Baroda LIQUID FUND- Defunct Plan -Growth Option"),
        (111704, "BARODA LIQUID FUND", reg, "Growth Option", 3287.3, "Baroda LIQUID FUND - Regular Plan - GROWTH OPTION")]) == {"Regular": 111704}
    assert _pick("Equity Scheme - Small Cap Fund", "Sundaram Mutual Fund", [   # an IDCW line AMFI labels 'GROWTH'
        (119588, "Sundaram Small Cap Fund", d, "GROWTH", 39.4, "Sundaram Small Cap Fund Direct Plan - Income Distribution (IDCW)"),
        (119589, "Sundaram Small Cap Fund", d, "GROWTH", 319.7, "Sundaram Small Cap Fund Direct Plan - Growth")]) == {"Direct": 119589}
    assert _pick(gilt, "Kotak Mahindra Mutual Fund", [
        (119757, "Kotak Gilt Fund", d, "Investment Provident Fund and Trust-Growth", 115.3, "Kotak Gilt Fund -Investment Provident Fund and Trust-Growth - Direct"),
        (119759, "Kotak Gilt Fund", d, "Growth", 112.6, "Kotak Gilt Fund -Investment Regular-Growth - Direct")]) == {"Direct": 119759}
    assert _pick(liq, "Invesco Mutual Fund", [
        (104486, "Invesco India Liquid Fund", reg, "Growth", 3931.5, "Invesco India Liquid Fund - Growth"),
        (104488, "Invesco India Liquid Fund", reg, "Growth", 3456.1, "Invesco India Liquid Fund - Regular - Growth")]) == {"Regular": 104488}


def test_unclaimed_money_is_never_a_plan():
    assert _pick("Debt Scheme - Overnight Fund", "Jio BlackRock Mutual Fund", [
        (154070, "JioBlackRock Overnight Fund", "", "Unclaimed Redemption - Upto 3 years - Growth Option", 1057.4, "x Unclaimed Redemption")]) == {}


def test_regular_plan_mirrors_the_plan_its_direct_line_belongs_to():
    """Franklin India Liquid's open Regular plan is the 'Super Institutional' one; its 'Regular Plan' is closed."""
    n, g = "Franklin India Liquid Fund", "Super Institutional Growth"
    assert _pick("Debt Scheme - Liquid Fund", "Franklin Templeton Mutual Fund", [
        (100538, n, "Regular Plan", "Growth", 6419.1, n + " - Regular Plan - Growth"),
        (100546, n, "Regular Plan", g, 4310.2, n + " - Super Institutional Plan - Growth"),
        (118577, n, "Direct Plan", g, 4349.8, n + " - Super Institutional - Direct - Growth")]) == {"Regular": 100546, "Direct": 118577}


def test_the_only_line_of_a_plan_is_kept():
    n = "Franklin India Money Market Fund"
    assert _pick("Debt Scheme - Money Market Fund", "Franklin Templeton Mutual Fund", [
        (118506, n, "Direct Plan", "Retail Plan Growth", 57.0, n + " - Direct - Growth")]) == {"Direct": 118506}
