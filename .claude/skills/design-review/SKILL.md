---
name: design-review
description: The test every page, drawing or shared piece of aeternawealth.com passes before anyone says it is done. Use after building or changing anything a visitor sees, when asked to check, sweep, review or approve a page, and before showing the owner anything. Finds what is weird, ugly, confusing or half-made, and has it redone, not removed.
---

# Design review for aeternawealth.com

The owner should never be the first to see a fault. He was once shown market falls drawn as a row of upside-down
triangles. The idea was good. Nobody had looked at the picture and asked what a stranger would see.

**Whoever built a page does not pass it.** Another pair of eyes does, on the finished page, not on the code.

## 1. Look at it

```
python3 site/build_site.py                      # NAV=all KIT=1 also builds /kit/, the gallery of every piece
python3 tools/layout_check.py                   # what can be measured, at 1280, 768 and 390
python3 tools/layout_check.py --only /tax/ /when/retiring/ --shots <folder outside the repo>
```

`--shots` saves screen-sized pictures at 1440, 768 and 390. Open every one at full size. A whole page shrunk into one picture
hides everything this test is for. Also open what is hidden: menu panels, phone menu, search with and without a result,
folds, a filled-in form, a wrong entry, the state after a tap.

A clean run of the tool is where looking starts. It cannot see that a drawing makes no sense.

## 2. The questions, in this order

**The page**
1. Cover everything but the first screen. Who is this for, and what do they get? If you cannot say, stop there.
2. Read only the headings. Do they tell the story?
3. For each section: what would the reader lose without it? Is it said elsewhere on the page?
4. Can a person of sixty, on a phone, without a finance word, say what to do next?

**Each drawing: the three-second test**
Look for three seconds, look away, and say aloud what it shows. Not what it is meant to show.
- If you needed the caption or the key, it fails. If you had to work out how to read it, it fails.
- Use only forms people meet in a newspaper: a line graph, plain bars on one base line, one bar in parts, a dot chart with
  its directions written on it, a calendar, a table.
- Up is more, right is later. Nothing hangs from a line. Nought has no bar.
- The words sit on the thing they name. The yellow mark is the point the heading makes, and there is one.
- The figure in the sentence, in the drawing and in the table is the same figure.
- If one sentence says it faster, write the sentence.

**The surface**
- Anything touching, clipped, crossing or a hair out of line. Labels at both ends of every axis.
- Half a screen of nothing beside a short column. A last line of one word. A heading broken in a silly place.
- Two rules one above the other. A rule that seems to end a table and does not.
- Text under 14px, on screen, after any scaling. Grey on grey. A link too small for a thumb (44px).
- Numbers: ₹ with Indian commas, lakh and crore, a true minus, the same decimals down a column, "6 years 3 months" and not "75 months".
- The same thing looking, or being called, two ways on two pages: a rating colour, a button, "Talk to us".
- Words: AGENTS.md, "The website". Nothing that only makes sense beside its neighbour. No word for its own sake.

**Real data at its worst**
Try the longest name, a missing value, nought, a loss, one item, forty items, a fund with no rating, today being the first and the last day of the year.

**Made by a machine?**
Rows of equal cards, an icon for each point, a small label over every heading, three of everything, a slogan that would suit
any firm, a heading that repeats the text under it. If it would look at home on any other site, it is not finished.

## 3. Redo it. Do not just remove it.

Every piece was put there for a reason. For each fault write three lines:

1. **Meant:** what the piece was there to tell the visitor.
2. **Fails:** why this form does not tell them.
3. **Redo:** the form that does.

Then redo it from the reader's question, not by adjusting what is there. The falls are the example: the idea (how deep, how
long) was right, the triangles were wrong, and one line graph with the falls in yellow kept the first and mended the second.

Removing is the last resort. It is right only when the idea is of no use to the reader, or the page already says it. Then write
what carries it now, and report each removal on its own with its reason.

## 4. Refused, with what replaced it

| Refused | Why | Now |
|---|---|---|
| Market falls as hanging triangles | A shape nobody has met | One line graph, the lost ground in yellow |
| Money paid in as bars hanging under a line | Paying in is not a negative amount | Two plain columns a year on one base line |
| A shaded fan for what a sum could become | Reads as a beam; the eye finds no line | Three named lines, the typical one heavy |
| A row of coloured blocks, one a fund | A barcode | One bar in four parts, with letters, counts and "21st of 37" |
| Dates as flags above and below a line | Half empty, read in no order | Dates in a row, today between them, the next one filled |
| A yellow stub beside ₹0 | Shows something where there is nothing | No bar |
| A yellow rule under the chosen row | Looks like the end of the table | The whole row tinted |
| "Ahead of its yardstick", "swings" on bare axes | Needs a lesson first | "Ahead of its index" above, "Behind" below, "Calmer" to "Bigger swings" |
| B grey on one page, olive on the next | The reader learns the colours twice | One set: `--d-ap` to `--d-c` in `pages.css` |
| A list of the steps directly above the steps (phone) | The same words twice on one screen | Folded; the papers to find stay open |
| Notes laid over messages so words are hidden | Untidy by accident, not by intent | Tilted, with air between them (the home page's opening is the one exception, and approved) |
| Company names cut mid-word inside small blocks (tracker) | A cut name reads as a fault | A name is printed whole or not at all; the list beside it has every name |
| A tracker filled by typing each fund, amount and month | Nobody types hundreds of entries | Files first: every statement dropped in at once, read on the page; typing only for what has no statement |

Add a row whenever something new is refused.

## 5. Say what you found

The page, the fault, the three lines, before and after pictures. Fix what is yours; send the rest to whoever built it and look
again when it comes back. Look once more after other work: fresh eyes find what tired ones forgave.
Never write "looks good". Write what you looked at, at which widths, and what is still wrong.
