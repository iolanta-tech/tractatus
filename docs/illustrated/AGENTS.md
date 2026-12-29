# Layout of the illustrated book

These rules cover the pages of the book. For the drawings, read
[images/AGENTS.md](images/AGENTS.md).

1. **Judge neighbours together.** Look at each plate next to the page before it
   and the page after it. Editions break pages differently, so a page can be on
   the left in one edition and on the right in another. A layout must work on
   both sides.
2. **Keep one place for the words.** The drawing stands above and the words
   below. The reader then finds the words without a search.
3. **Break accidental symmetry.** When two plates follow each other directly in
   print and look almost the same, put the words of the second plate above its
   drawing. Make this exception only for such a pair. Do not alternate the
   layout for variety.
4. **Keep the rest constant.** Margins, type size, and number badges are the
   same on every plate. Words above a drawing start at 8.3%, the top margin of a
   plain page.
5. **Vary the view.** Before you add a plate, compare it with its neighbours. Change
   the distance, the angle, or the subject, unless the repetition is the idea.
6. **Keep words with their drawing.** A plate shows the remarks that it belongs to,
   on the same page. A drawing with a page of its own stands directly before them.
7. **Keep each remark on one page.** A remark must not break between two pages when
   it fits on one. See [Page breaks](#page-breaks).

## Page breaks

The print stylesheet moves a remark that does not fit to the next page. You choose
the plates so that this leaves few gaps. Judge by the edition with the longest words.

- **A long remark with a plate:** set `own_page: true`. In print, the drawing gets a
  page of its own and the remark starts on the next page. Let the drawing fill that
  page and leave out `words_from`. On a screen the words then follow the drawing.
- **A remark that almost fits:** make the drawing lower until all the words fit below it.
- **Too many remarks on a plate:** end `remarks` earlier and give the next remark
  a plate of its own.
- **A page left mostly empty:** put a plate at the remark that moved to the next page, or
  add a remark to the plate before it. Do not close the gap with a broken remark.
- **A remark longer than a page:** some editions have a few of them, such as 6.341.
  Only these can break. Their words start at the top of a page.

## Wide drawings

A picture file that is wider than high holds only the drawing. The layout puts it
at the top of the page, across the full width, and starts the words 3% of the page
below it. Leave out `words_from`. Set it only to move the words further down.

## Words above a drawing

In the plate entry in [index.md](index.md), `words_from` is the height where the
words start. Add `words_to`, the height where the drawing starts. Both are
measured from the top of the plate. The picture file must have empty paper down
to `words_to`. On a narrow screen, longer words push the drawing down.

The plate for 2.012 is the example: it follows 2.011, the same cleat without the rope.

## Check

Run `j print-book` to print every edition into `books/`, or `j print-book german` for
one. Look at the changed plate and both its neighbours in the PDF. The command
names each remark that breaks between pages. Only a remark longer than a page may
be there. Check the page on a narrow screen too.
