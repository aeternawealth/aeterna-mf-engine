# SEO log (newest first). One entry per daily run.

## 2026-12-27 (/ulta/, one reel's download page; staging)
- `/ulta/`: the free 2027 saving calendar (PDF) for the reel "Mummy ka Ulta Niyam", linked from the Instagram bio. Noindex and out of the menu and
  sitemap on purpose: no new page type while indexing is rationed. No form. Download clicks are the GA4 event `calendar_download`.

## 2026-12-26 (old addresses let go; staging)
- Owner: why keep the old addresses? Now 655 with no matching page (stocks held, fund houses, comparisons, insights, market tables) answer
  404 instead of a redirect to the ratings page, which Google treats as a soft 404 anyway. `LET_GO` in `site/build_site.py`.
- The old WordPress Google tag (GT-NCHTJ2LD) is out of the site (owner): nothing of it loads. The new property, made by the owner the same day, is G-7CKTN2N3GW (`site/site_config.json`).
- Index funds are back as pages of facts, without ratings (owner agreed): 290 fund pages, 49 index pages and the list, at the live addresses; all 634 live
  index-fund addresses open or redirect. Pages of funds under a year old are noindex.
- 1,575 addresses whose subject still has a page keep their 301 (Direct plan to the same fund, moved calculators and tax pages, PMS to the ratings).

## 2026-12-26 (what Google may see when the new site goes live; staging)
- Found by comparing with the live site: the new build kept 1,120 fund pages, 23 category pages and all PMS strategy pages noindex, 1,484 of them at an
  address the live site shows Google today. Going live would have hidden them, on top of about 2,570 addresses that are removed and redirected.
- Changed: `site/index_release.json` lists every one of those that is a category page or has a letter, and PMS pages now read the same file. Pages with no letter stay noindex.
  Not a bulk addition of pages: every address is already in the live sitemap, and the total falls from 4,112 to about 1,480.
- Fund page titles say "NAV, returns and rating" again, as on the live site.
- No Search Console export was available. When there is one, read Pages for the last 3 months and check the addresses that were let go.

## 2026-12-26 (tax pages rewritten, branch ov-tax)
- /income-tax/, /income-tax/slabs-fy-2026-27/, /income-tax/deductions/ and its sixteen pages rewritten at the same addresses. New, one search each: capital-gains, property,
  interest-dividends-tds, dates-and-returns, gifts-and-inheritance, nri. No old address is removed.
- Law read in the Income-tax Act, 2025 and the Finance Act, 2026; the 1961 section numbers people search for stand beside the new ones.
- `site/tax_facts.py` holds the dated facts with a day to read each again; `tools/audit.py` (T1) fails after it. Figures: `tests/test_tax_pages.py`.
- A second reader's 29 points checked against the Acts and corrected the same day: 80DDB after insurance, the old regime lost with a late return, 31 December as the last day for a refund, the Capital Gains Account date, and others (tests/test_tax_pages.py, `test_what_the_checker_found`).

## 2026-12-25 (staging: the whole site rebuilt)
- Owner's decision: start from a blank sheet; no old page has to stay. About 4,100 pages become 1,686: active funds (Regular plan),
  categories, discretionary PMS strategies, tax, four calculators, nine guides, the firm. Comparisons, stock and fund-house pages,
  insights, index-fund and Direct-plan pages are gone, each with a 301 to the nearest page (about 1,300 plain rules, a few with *).
- `tools/seo_guard.py`: the trust box is now required on /mutual-funds/ and /income-tax/ (the /compare/ and /insights/ prefixes no
  longer exist). Every other protection is unchanged.
- Structured data names the firm only, not its founders. Ratings are revised once a month, on the 16th.
- After it goes live: submit the new sitemap in Search Console and watch "Page with redirect" and the indexed count for four weeks.

## 2026-12-25 (home page, fourth design: on staging only, not published)
- The home page is rebuilt on `staging` for the owner to look at: "Nothing you hold changes without a reason", a sample
  written review, its year, its tax worked three ways, the five reasons, what was measured this month. Not on `main`.
- Kept: the title ("Aeterna Wealth: mutual funds, bonds and tax for your family"), canonical, Open Graph, the
  organisation and website structured data (publishingPrinciples, ARN), one printed question as FAQPage. New meta
  description, without "chartered accountant" (owner's wording rule for this page). llms.txt's opening line follows it.
- No new page type and no new URL. Every link on the page is a real, direct, indexable page; tools/link_audit.py now
  also checks the home page's own one-line header (Fund records, Tax, Guides, About).
- To watch if it is published: the home page's own footer is short (nine links). The site's full footer and menu stay
  in the page for the app's other views but are not shown on the home view, so their links to categories and
  calculators carry less weight from the home page than before. /mutual-funds/ and /income-tax/ are one click away.

## 2026-11-30 (home page head; phone layout)
- Home page: the app's font preloads and stylesheet sat at the top of <body> (the head was closed before them). Title,
  description, canonical, robots and structured data were already inside <head>, so Google read them; the rest now
  moves into <head> too. Checked by parsing the live pages as a browser does: every other page was already correct.
- Note on the snippet: Google picked the hero paragraph over the meta description before the fall too (owner's earlier
  screenshot), so this is Google's choice for brand searches, not a crawl block. The home page shows 4,477 characters
  of text with JavaScript off, so nothing at the top stops Google reading the page.
- Phones: every chart is drawn twice (desktop and a narrow phone version), tables drop secondary columns on phones,
  the PMS monthly grid fits. tools/layout_check.py now flags any chart or table that needs sideways scrolling at 390px.

## 2026-11-30 (menu v3, owner asked for a fresh menu built for Google)
- What could hurt in earlier menus, and the rule now: (1) "Fund ratings" and "Compare" were /#ratings and /#compare
  links in both the pre-25 Nov menu and the 25 Nov menu; Google drops everything after #, so on ~4,350 pages the menu's
  main ratings link pointed at the home page, not /mutual-funds/. Now /mutual-funds/ and /compare/. (2) The 25 Nov menu
  had 53 links and duplicated some (phone quick links); now 36 unique, each page once. (3) Links through redirects
  (/invest/pms/, /invest/aif/): none now. (4) Hub anchors in plain words: "Mutual fund ratings", "PMS returns and
  ratings", "Income tax calculator". (5) Editorial policy linked from every page (trust page).
- Groups: Mutual funds (Ratings | Market data), PMS & AIF, Tax & planning, Invest, About. Logo stays centred.
- tools/link_audit.py now fails the build check if any header link is a #hash, a redirect, a 404 or a noindex page
  (except /disclosures/). Tested: flags the old menu's 4 hash links, passes the new one.

## 2026-11-30 (owner: old menu back)
- Owner checked Search Console: impressions fell from 25 Nov after lunch, matching the menu change (e0ccb10/7e7a69b, 25 Nov
  ~17:15 IST). Owner's decision: restore the menu exactly as it was before 25 Nov (Invest, Fund ratings, Plan & learn,
  About; header from 0739321), with its PMS/AIF links pointed at /pms/ and /aif/ (the old /invest/ addresses now redirect).
- data-nosnippet removed from header and footer (back to how it was).
- No further menu, URL or page-type changes while Google re-evaluates; compare Search Console 7 days vs previous 7 on 7 Dec.

## 2026-11-29 (Google snippet showed the menu)
- Owner's screenshot: Google's source card for the home page quoted the Market data dropdown ("# Aeterna Wealth * Market
  data Where the money is goingNet flows..."), because the menu is the first text on every page.
- Fix: data-nosnippet on the site header and footer (every page), so Google quotes page content or the meta description.
  Google picks this up when it recrawls; request indexing on the home page to speed it up.

## 2026-11-28 (owner's Search Console screenshot: impressions falling since 24 Nov)
- Search Console, 28 days: 161 clicks, 33.1K impressions. Impressions about 2.4-2.8K a day 13-23 Nov, then roughly
  1.8K (24 Nov), 0.7K (25 Nov), near 0 on the last point. Clicks held at about 12 a day to 25 Nov; the last point is 6.
- The last 1-2 days in Search Console are always incomplete, so the final point understates. The fall from 24 Nov
  is real, though: it began the day the Nov 2026 core update finished and the brand sitelinks disappeared.
- Live as Googlebot today: home, hubs, a stock page, a category page and the tax calculator all 200, index,follow;
  robots.txt and sitemap fine. Not a technical block. Our trust-box changes went live 27 Nov, after the fall began.
- Reading: a new finance site re-tested after a core update, with about 1,130 pages already "Discovered - not
  indexed". Brand clicks holding means the site is not removed. Need from the owner: Performance > Pages and Queries
  with Compare (last 7 days vs previous 7), Indexing > Pages count, and Security & Manual actions, to see whether the
  fall sits in one page type (stock, compare, fund pages) before acting.
- Proposed: no URL, title, menu or page-type changes for 2 weeks while Google re-evaluates (owner to decide).

## 2026-11-27 (brand sitelinks gone since about 24 Nov)
- Owner: the "aeterna wealth" result had sitelinks until about 24 Nov; now a single result (title, description and logo correct).
- Checked live as Googlebot: home and all section hubs 200, index,follow, self canonical; robots.txt allows all. Homepage
  links vs the build of 23 Nov: none removed, 14 added (tax, compare, market-data pages). Nothing we changed before 24 Nov
  explains it; the menu, noindex and section changes came on 25-27 Nov, after the drop.
- Reading: the Nov 2026 core update finished on 24 Nov; sitelinks are algorithmic and often reshuffle for small brands
  after one. Plan: request indexing for home and section hubs; keep section names and addresses stable; re-check 4 and 11 Dec.
- www: owner added the Cloudflare 301 rule; tested www home, a deep page and a query string (all 301 to the same
  address on aeternawealth.com). Stopgap www script removed from every page.

## 2026-11-27 (trust signals, AI search, skills)
- Audit: 0 FAIL (seo_audit: I1 titles over 70 chars, 580, unchanged; audit.py CHECK lines are data items, unchanged).
- Shipped: trust box on all data and tax pages; /editorial-policy/; publishingPrinciples in the organisation's
  structured data; llms-full.txt method text corrected to match /method/ (it said cost was 10% of the score, against
  the owner's rule and the live method); "How to cite" in llms.txt. Browser-checked at 390/1280, light/dark.
- Skills: seo-programmatic (quality gate for template pages: with ~1,130 pages "Discovered - not indexed", improve
  and earn trust before adding page types), seo-content (YMYL guides and tax pages), geo-ai-search (AI assistants).
- Next: backlog item 1 (AI visibility baseline), then sitemap index by type.

## 2026-11-26 (night re-audit: "impressions fell to under 100")
- Live, as Googlebot smartphone (Playwright, 85 pages: home, hubs, funds, stocks, compare, tax, calculators): all 200,
  rendered meta robots index, one self canonical, valid JSON-LD, visible H1, no script errors. robots.txt allows all;
  sitemap 3,948 URLs; pages.dev carries X-Robots-Tag noindex (correct). <head> holds only meta/title/link/script/style,
  so nothing closes it before the robots and canonical tags.
- Build of 24 Nov (1832e78) vs today: 0 pages removed, 27 added; titles changed 2, H1/canonical/structured data 0;
  descriptions changed only by the NAV date; internal links to stock and compare pages unchanged (43 and 16-17 each).
  Only real difference: the 312 noindex tags (removed today, c45df52).
- Cloudflare: Googlebot fetched 188-266 pages a day on 23-26 Nov, all 200 (crawl unchanged). Visits from Google
  (Web Analytics, sampled): 23 Nov 30, 24 Nov 10, 25 Nov 30, 26 Nov 20, the same range as 10-22 Nov (0-20). 404s fell
  from 2-4K a day to ~400 after 21 Nov.
- Reading: no change of ours explains a sitewide fall. Search Console's "last 24 hours" view is incomplete for 2-3 days
  and the Nov 2026 core update finished rolling out on 24 Nov, when rankings reshuffle. Re-check 25-27 Nov in the
  Performance report (Date compare) on 29 Nov before acting.
- Noindex: restored (2247782) on the 308 less-compared comparison pairs and /privacy/, /terms/, /grievances/,
  /disclosures/, /links/. Reasons: 1,129 pages sit in "Discovered - currently not indexed", so Google is already
  rationing this site; near-duplicate fund-vs-fund pairs dilute quality signals; legal pages crowd brand sitelinks.
  Google had seen only 8 of them as noindex, so neither removing nor restoring caused the fall.
- Next: backlog item 1 (trust box).

## 2026-11-25 (set up)
- Audit: pages clean (0 FAIL); fixed a sitewide broken menu link (/compare/), IndexNow flooding, www duplicate (script;
  Cloudflare 301 pending, owner). tools/seo_audit.py added.
- Signals: no Search Console access; owner reports 2-3 searches dropped off page 1 today. Cloudflare: no fall in visits
  over the last 3 days (Google visits 10-30 a day, the highest yet).
- Shipped: commits a3bc0a1 (fonts, structured data, llms.txt, /links/), 1dd9a71 (SEO fixes).
- Next: backlog item 1 (trust box).
