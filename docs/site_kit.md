# The site kit

For anyone building a page on aeternawealth.com. See every piece with sample content:
`NAV=all KIT=1 python3 site/build_site.py`, then `python3 -m http.server 8130 -d site/dist` and open `/kit/`.
(`KIT=1` builds the gallery, `NAV=all` shows the whole menu before the pages exist. Never publish such a build: build again without them.)
The gallery's code, `site/kit_gallery.py`, is a working example of every call.

## A page in one screen

`site/sections/<name>.py`:

```python
import kit as K, nav

ORDER = 50                       # lower runs first; legacy.py is 0 and builds the old pages
GONE = {"/old/page/": "/new/page/"}   # old addresses that need a redirect
CLOSING = (("/when/property-sold/", "Is the money already in the bank?", "Tell us the date it came.", "Tell us", "Hello Aeterna, we have sold a flat ...", None),)
#           address, heading, line, button, WhatsApp message, second link or None

def build(B, urls):
    body = (K.opening("A flat has been sold.", "Keep the tax aside first.", "said", "/when/property-sold/", actions=K.say("Hello ...", "Tell us what has happened"), slips=[...])
            + K.spine([...], "In this order, by these dates.")
            + K.nexts(work, why, then))
    K.put(B, urls, "/when/property-sold/", "Property sale: tax, dates and what to do next", "description, 120 to 155 characters", body)
```

- The page must be in `site/nav.py` (address, name, one line, search words). Menu, footer, search, breadcrumbs and `nav.link()` read it there.
- `sections/<name>.css` and `sections/<name>.js` are loaded only on that module's pages, after the kit's own. Prefix your classes.
- Rewriting an address that `legacy.py` builds: a later module that writes the same path replaces it.
- Every tax or fund page carries `B.trust_box(...)`; the deploy is blocked without it.

## Links

`nav.link("/learn/gain-on-a-house/", "why there are two ways out")` is a link if the page is in the build, else plain words
(`missing="drop"` leaves nothing). `nav.when(path, html)` keeps a row only if its page exists. Never write a bare `<a href>` to a page that may not be built.

## Openings: `K.opening(h1, line, kind, path, ...)`

| kind | for | not for |
|---|---|---|
| `question` | hubs, service pages; `facts` at the right | guides |
| `said` | life events: the family's words on `K.slip(text, "msg"/"note"/"paper"/"stub")` | anything we say ourselves |
| `finding` | ratings, method: the finding, then its drawing (`figure=`) | a page with no figure of its own |
| `answer` | guides, tax rules: small question, large answer | selling a service |
| `tool` | calculators: leaves the first screen to the inputs | everything else |

## Sections: no two neighbours the same shape, at least four shapes a page

| shape | call | for | not for |
|---|---|---|---|
| S1 | `aside(title, html, note)` | definitions, short notes, a small table | more than two a page |
| S2 | `wide(title, figure, line)` | one drawing or table, full width | text |
| S3 | `reading([(id, heading, html)])`, side note: `Text.[[the note]]` | guides | short pages |
| S4 | `sheet(title, html, notes, total, foot)` with `ref(1)` | a paper you could hold | links, topics, ordinary tables |
| S5 | `spine([{when, title, body, now, ways}], rail=)` | steps with dates; `ways` are joined by "or" | lists without an order |
| S6 | `ledger([(label, amount, "less"/"sum"/"total")])` | working | comparisons (use `table`) |
| S7 | `pair((heading, points), (heading, points))` | fits or not, before and after | more than two things |
| S8 | `statement(text, source)` | one finding | more than one a page |
| band | `consequence(title, line, html, fine)` | the moment of consequence | twice on a page |

`section(html, title, line)` frames anything else.

## Pieces

```python
K.act_by(date(2027, 3, 15), "Pay the last instalment", "...")   # the filled date: only something the reader must do
K.hl("companies you already own")                               # yellow: the point of the page, once in words and once in the drawing
K.figures([("26 of 37", "ahead of the index over three years")])  # 3 to 5 facts on one line; never about us
K.table(head, rows, num=(1, 2))                                 # folds on phones; fit=True keeps 3 or 4 narrow columns; row ("cells", "me"/"tot"/"sep")
K.answers([("Putting money in", [(path, "Question?", "answer")])])   # contents with the answer at the right
K.rows([(path, name, line)])      K.qa([(question, answer)])      K.more("Year by year", html)   # never fold a warning, a cost or a source
K.fold("The largest: ICICI Bank, 10.2%", html)   # open on a wide screen, folded on a phone under one line that gives the finding. Never a warning, a cost, a tax rule or a source
K.plate("₹1,25,000", "what it is", [("Who", "..."), ("Section", "new, and the 1961 number")], "24 December 2026", ("Income-tax Act, 2025", url))
K.sources([(name, url, "read 24 December 2026")], [("24 December 2026", "First published.")], method="...")
K.nexts(work=(path, words, reason), why=(...), then=(...))        # the last thing on the page
K.on_path("/calculators/property-sale/", "/when/property-sold/", 2)   # that page then says "Part of: A property is being sold, step 2"
```

## Drawings

Put the body in `K.figure(body, caption, label=, data=K.table(...))`. The caption says what it shows. Each is drawn separately for a phone.
Bodies: `bars`, `lines` (named at their ends), `range_band` (three named lines: worse, typical, better, in place of a promise; `low=True` in calculators),
`falls` (one line for the whole period, each big fall filled yellow with its depth; `deep_falls` finds them), `flows` (what you pay in and get back,
two columns a year), `year_line` (dates in order, today between them, the next one filled).
`strip` with `find_box` is all the funds of a kind as one bar in four parts, and "21st of 37" when a fund is found: the heading over it is about our ratings.
`scatter` is every fund on one chart, and carries its own table: call the axes in words ("ahead of its index, points a year").
Rating colours come from `pages.css` (`--d-ap` to `--d-c` for shapes, `--t-ap` to `--t-c` for letters). Never set your own.

**A drawing must be understood in three seconds, by someone who has never seen it.** Use a form people already read: one line graph, plain bars, a table.
Mark the point on it in yellow, with the words beside it. No invented shapes, no picture that needs a legend or an explanation, no many small charts where one
will do. If a sentence or a table says it better, there is no drawing. (Owner, 26 Dec 2026, on the first `falls`: "weirdly placed triangles".)

## Calculators

```python
K.opening(question, line, "tool", path)
K.calc("sip", [K.field("m", "Each month", 25000, 500, 1000000), K.field("r", "Return a year", 11, 2, 13, "pct", .5)],
       f'{K.out("m", "₹25,000")} a month could become <mark>{K.out("fv", "₹1.09 crore")}</mark>.', "₹1.09 crore",
       working=K.ledger([...]), drawing=K.figure("<div data-draw>...</div>", label="..."), leaves_out="tax and exit load",
       ask=("Ask us about this", "Hello Aeterna, ..."))
```
```js
KT.calc("sip", function (v, el) { return { out: { m: KT.inr(v.m), fv: KT.words(f) }, short: KT.words(f), ask: "Hello Aeterna, ..." } })
```
`sections/<name>.js` runs after `kit.js`, so `KT` is there (an inline script must wait for `DOMContentLoaded`). Values printed by Python must be the worked example's true result.
`field` reads "25 lakh" and "2.5 cr"; `?m=25000` in the address fills it. `KT.inr`, `KT.words`, `KT.parse` format.
Four inputs, a `low` drawing and a ledger of four or five lines fit one screen at 1280 by 900; put rare inputs in `detail=`.

## Closing band, owner's facts

- The band's words and WhatsApp message come from `CLOSING` in your module or `site/closings.py` (longest address wins). Do not write one in the page.
- `site/owner_facts.py` holds what only the owner can tell us. `owner_facts.line("Reviewed within {} days.", F.REVIEW_DAYS)` is empty until it is filled.
  Print nothing in its place.

## Before you say it is done

Build without `KIT` or `NAV`, then `python3 -m pytest -q tests`, `tools/link_audit.py`, `tools/seo_guard.py`, `tools/layout_check.py`, and ask someone else to run the `design-review` skill on it.
"Sold", "sale" and "selling" are for a property, a business or an employer's shares; investors purchase and redeem. `tests/test_home_page.py` checks it.
