# Who uses the portfolio tracker, and how they behave

1. kamla: Kamla, 68, retired school teacher, Kanpur. Android phone (360x740), Hindi first, reads English slowly. Never installed an app herself.
   Taps only big things that look like buttons. Reads the first line, not the second. Presses Back when unsure. Fears that a wrong tap loses money.
   Does not know: PAN password, PDF, browser, CAS, statement, NAV, demat. Stops for good at the second thing she does not understand.
2. ramesh: Ramesh, 55, cloth shop owner, Jaipur. Phone 412x915, WhatsApp all day. Gets everything as a WhatsApp forward. Has FDs, gold, a shop, LIC, two SIPs, no
   statements at hand. Types amounts his own way ("5 lac", "1.2 cr", "50k", "2,00,000/-"). Impatient: thirty seconds. Interrupted, leaves, comes back later and expects all of it there.
3. neha: Neha, 29, marketing, Pune. iPhone (390x844). Uses Groww and INDmoney. Scrolls fast, reads headings only, judges by looks in five seconds. Wants to screenshot it.
   Will upload a phone picture or the wrong file first. Expects login, dark mode, pull to refresh. Gives up on a password prompt unless told exactly what to type.
4. suresh: Suresh, 61, retired bank manager, Chennai. Windows laptop (1366x768), browser zoom 125 to 150%. Reads every word, checks every total with a calculator to the
   rupee. Finds any figure that does not add up. Worried about fraud: looks for who runs this, where data goes. Prints pages.
5. farah: Farah, 42, doctor, Lucknow. Phone and laptop. Manages for herself, husband, mother and two children. Adds many files at once, mixes up whose they are, wants to
   rename, move, hold jointly, see one person at a time, fix a mistake a week later.
6. arjun: Arjun, 34, software engineer in Dubai (NRI), Mac 1440x900. Zerodha tradebooks for several years, CAS, NPS. Uses the keyboard, opens two tabs, uploads the same file twice,
   deletes and undoes, moves to a second device by backup. Notices slow or jumping pages.
7. meera: Meera, 47, uses a screen reader and only the keyboard, low vision, 200% zoom, reduced motion. Bank officer. Judges by names of buttons, focus order, whether the
   chart can be understood without seeing it, contrast, tap size, whether dialogs trap and return focus.
8. vikram: Vikram, 39, chartered accountant and investor. Knows XIRR, splits, bonuses, switches, IDCW, stamp duty, grandfathering. Checks money put in, yearly return, index comparison
   against his own arithmetic. Distrusts words that are not exact. Would judge the firm by one wrong number.
9. zed: Zed, 26, security researcher. Reads the source, watches the network, edits localStorage, feeds broken, huge and hostile files, malformed backups, script in names,
   works offline, checks service worker updates, clicks twice and mid-animation, uses a full disk and blocked storage. Tries to break it and to prove or disprove "nothing is uploaded".

## Before the tracker is shown to anyone

Build the site, serve `site/dist`, then `node tests/tracker_walk.cjs http://localhost:8781/portfolio-tracker/ 390` and again at 1280. It does by hand what these nine tripped on.
A new thing on the page is tried as Kamla first: one line, one button, her words.
