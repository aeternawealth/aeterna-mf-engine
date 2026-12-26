"""The kinds of fund, in words. RULE: what SEBI requires (circular of 26 February 2026, read in full on 25 December 2026).
READ: a reading written by hand; a kind that has one is open to search engines, the rest are noindex until theirs is written.
No figure that can change stands in these texts: figures come from the data, beside them."""

SEBI = ("SEBI, categories of mutual fund schemes, 26 February 2026", "https://www.sebi.gov.in/legal/circulars/feb-2026/categorization-and-rationalization-of-mutual-fund-schemes_99983.html")

ORDER = ("Large Cap", "Large & Mid Cap", "Mid Cap", "Small Cap", "Multi Cap", "Flexi Cap", "Focused", "Value / Contra", "Dividend Yield", "ELSS", "Sectoral/Thematic",
         "Aggressive Hybrid", "Balanced Advantage", "Multi Asset Allocation", "Balanced Hybrid", "Equity Savings", "Conservative Hybrid", "Arbitrage",
         "Overnight", "Liquid", "Money Market", "Ultra Short Term", "Ultra Short to Short Term", "Short Term", "Medium Term", "Medium to Long Term", "Long Term", "Dynamic Term",
         "Corporate Bond", "Banking & PSU", "Credit Risk", "Floating Rate", "Gilt", "Gilt 10-Year Constant Maturity", "Debt Sectoral")

WORD = {"ELSS": "tax saver (ELSS)", "Banking & PSU": "banking and PSU", "Value / Contra": "value and contra", "Sectoral/Thematic": "sector and theme", "Multi Asset Allocation": "multi asset",
        "Gilt 10-Year Constant Maturity": "10-year gilt", "Debt Sectoral": "single-sector debt"}

RULE = {
    "Large Cap": "At least 80% must be in India’s hundred largest companies.",
    "Large & Mid Cap": "At least 35% must be in the hundred largest companies, and at least 35% in the next hundred and fifty.",
    "Mid Cap": "At least 65% must be in mid-sized companies, the 101st to the 250th largest.",
    "Small Cap": "At least 65% must be in small companies, from the 251st largest down.",
    "Multi Cap": "At least a quarter each must be in large, mid-sized and small companies.",
    "Flexi Cap": "At least 65% must be in shares. Large, mid-sized or small, the manager decides.",
    "Focused": "No more than 30 shares, with at least 80% of the money in shares.",
    "Value / Contra": "Value funds look for shares priced below what they may be worth; contra funds go against the crowd. At least 80% must be in shares.",
    "Dividend Yield": "Mostly companies that pay out a good part of their profit. At least 80% must be in shares.",
    "ELSS": "At least 80% must be in shares, and each purchase is locked in for three years.",
    "Sectoral/Thematic": "At least 80% must be in one industry, or one idea.",
    "Aggressive Hybrid": "Between 65% and 80% must be in shares, and between 20% and 35% in bonds.",
    "Balanced Advantage": "The manager moves the money between shares and bonds. SEBI sets no fixed share for either.",
    "Multi Asset Allocation": "At least three kinds of asset, with at least 10% in each. Usually shares, bonds and gold.",
    "Balanced Hybrid": "Between 40% and 60% in shares, and the same in bonds. Hedged shares are not allowed.",
    "Equity Savings": "At least 65% in shares, but much of it hedged: only 15% to 40% may move with the market. At least 10% in bonds.",
    "Conservative Hybrid": "Between 75% and 90% in bonds, and between 10% and 25% in shares.",
    "Arbitrage": "At least 65% in shares, each matched by a contract to deliver it later at a price already agreed.",
    "Overnight": "Money lent for one day at a time.",
    "Liquid": "Loans of up to 91 days, and nothing longer.",
    "Money Market": "Loans of up to one year.",
    "Ultra Short Term": "Loans that run three to six months on average.",
    "Ultra Short to Short Term": "Loans that run six to twelve months on average.",
    "Short Term": "Loans that run one to three years on average.",
    "Medium Term": "Loans that run three to four years on average.",
    "Medium to Long Term": "Loans that run four to seven years on average.",
    "Long Term": "Loans that run more than seven years on average.",
    "Dynamic Term": "The manager lengthens or shortens the loans as interest rates change.",
    "Corporate Bond": "At least 80% must be lent to companies rated AA+ or higher.",
    "Banking & PSU": "At least 80% must be lent to banks, public sector companies, public financial institutions and municipal bodies.",
    "Credit Risk": "At least 65% must be lent to companies rated AA or lower, for the extra interest they pay.",
    "Floating Rate": "At least 65% must be in loans whose interest moves with the market.",
    "Gilt": "At least 80% must be lent to the government, for any length of time.",
    "Gilt 10-Year Constant Maturity": "At least 80% lent to the government, kept at a ten-year average length.",
    "Debt Sectoral": "At least 80% must be lent within one sector, to borrowers rated AA+ or higher.",
}

READ = {
    "Large Cap": (
        "These are the companies most people can name: the big banks, the refiners, the software exporters, the soap makers. Every fund here has to choose most of its shares from the same hundred.",
        "So the funds are alike, and it is hard for one to pull far away from the others. That is the point of the kind. It is the part of the shares money that is meant to surprise you least.",
        "When you read the list below, look at the gap from the index before you look at the return. In a good year every fund here looks good. The gap shows what the manager added after costs."),
    "Flexi Cap": (
        "A flexi cap fund has no home of its own. It can sit in the largest companies when prices look high and move down to smaller ones when they do not. You are paying for that decision.",
        "That is also why two funds with the same label can hold very different things. Before comparing two of them, open both and read what they own: one may be a large cap fund in all but name.",
        "Many families hold two or three of these. The question then is whether they hold the same shares twice."),
    "Mid Cap": (
        "A hundred and fifty companies, large enough to have a record and small enough to still be growing into something. Many of the names are ones you use without noticing.",
        "The long-run record of this kind has been stronger than that of the large companies, and the falls have been deeper. The two come together. A family that needed the money in the wrong year would remember only the second.",
        "The three-year figure moves a good deal with the day it is measured from. Look at the deepest fall beside it."),
    "Small Cap": (
        "Everything below the 250 largest listed companies. There are thousands of them, few people follow most of them, and a fund that does its homework can find what others have missed.",
        "They are also hard to leave in a hurry. When markets fall, few people want small companies, and their prices can drop a long way in days. This is the kind with the deepest falls among the broad equity funds.",
        "Size matters here in a way it does not elsewhere. A very large small cap fund has to spread its money over many companies, or hold some that are no longer small. You can see both on each fund’s page."),
    "Multi Cap": (
        "The name sounds like flexi cap, and the rule is the opposite. A multi cap fund must keep at least a quarter of its money in small companies and a quarter in mid-sized ones, whatever the manager thinks of their prices.",
        "So at least half the money is always outside the largest companies. In a year when smaller companies lead, that helps. In a year when they fall, the manager may not step away from them.",
        "If you hold one of these beside a small cap fund, you hold more in small companies than either page shows."),
    "ELSS": (
        "These are ordinary share funds with one difference: each purchase is locked in for three years. In the old tax regime the money you put in can be deducted from your income, up to the yearly limit. In the new regime there is no deduction, and the lock-in stays.",
        "The lock-in runs from each purchase, not from the first. A monthly plan of three years ends with the last instalment still locked for another three.",
        "Many families hold several, one for each year they needed the deduction. They are often the least looked-at funds in a statement, and the first of them usually came free of the lock-in long ago."),
    "Balanced Advantage": (
        "The fund decides how much stays in shares, and changes its mind as prices change. For someone who would find it hard to hold on through a fall, that decision is made by someone else.",
        "How it is made differs a great deal from house to house. Some follow a fixed rule on prices. Some leave it to judgement. That is why two funds with this name can fall by very different amounts in the same month.",
        "SEBI sets no fixed share for either side, so the name tells you little. The deepest fall in the list tells you more."),
    "Aggressive Hybrid": (
        "About two-thirds in shares and the rest in bonds, held together in one fund and brought back into line by the manager. The bonds soften a fall. They do not prevent one.",
        "Because at least 65% is in shares, the whole fund is taxed as shares are, including the part that is lent out.",
        "The word aggressive is SEBI’s name for the category. Among share funds this is one of the calmer kinds; among funds with bonds in them it is one of the less calm."),
    "Multi Asset Allocation": (
        "Shares, bonds and gold do not usually fall together. A fund that holds all three has often had something that was rising. That is the whole idea.",
        "The mixes differ widely. One fund may be mostly shares with a little gold, another close to equal parts, and the record of each depends on what happened to lead. Read the list below with that in mind.",
        "The mix also decides the tax. Only a fund that keeps at least 65% in Indian shares is taxed as shares are, and most of these do not promise that. Check yours before you plan around it."),
    "Arbitrage": (
        "The fund purchases a share today and agrees, the same day, to deliver it next month at a slightly higher price. The gap between the two is the return. Whether the share then rises or falls makes almost no difference.",
        "It behaves much like a place to keep cash, and is taxed as shares are, because on paper it holds shares. For a person in a high slab, money that can stay for more than a year often keeps more after tax here than in a liquid fund.",
        "It is steady but not a deposit. There are months when the gap is thin and the return is low, and a few when it is slightly below nothing."),
    "Liquid": (
        "This is where money waits: for a tax payment, for school fees, for a property that has not closed. The loans are so short that a change in interest rates hardly touches the price.",
        "There is little to choose between the funds on return, and the list below shows it. What matters more is that nothing in the fund goes wrong. A fund that earns noticeably more than the others here is lending to someone the others would not.",
        "Money you take out usually reaches the bank on the next working day. Any gain is added to your income and taxed at your slab."),
    "Corporate Bond": (
        "The fund lends to India’s strongest companies, those rated AA+ or higher, and passes on the interest. It is a common home for the money a family wants to keep out of shares.",
        "Two things move the price. One is interest rates: when they rise, the bonds already held are worth a little less for a while. The other is a borrower in trouble, which is rare at this rating and not impossible.",
        "The funds are close together on return. The bad days separate them better than the good ones, so that is what to look at."),
}

FOR = {  # our rule of thumb for how long the money can stay, said as one
    "Equity": "seven years or more", "Hybrid": "five years or more", "Liquid": "days to a few months", "Overnight": "days", "Arbitrage": "more than a year", "Money Market": "up to a year",
    "Ultra Short Term": "three months to a year", "Ultra Short to Short Term": "six months to a year", "Short Term": "one to three years", "Medium Term": "three to four years",
    "Medium to Long Term": "four to seven years", "Long Term": "seven years or more", "Debt": "three years or more"}
