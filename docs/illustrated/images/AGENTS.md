# Illustrated plates

Read the remarks together. Choose one visible relation that suggests the idea
without a caption. Reuse the lake house, winter shore, window, desk, or boat
when the same motif can carry a new idea.

Use [1.webp](1.webp) as the definitive style reference, but do not send it with a
request: its upside-down house then appears in the new drawing. Send a plain drawing
and say “Take only the pencil technique and the paper. Do not copy the subject.” Draw on warm ivory
paper with fine, visible hand-drawn graphite strokes. Hatch selectively.
Leave open paper around the subject. Keep scenes spare and unlettered.
Exclude people and hands.

Draw shapes and shadows clearly. Suggest texture with a few strokes and let
the paper show through. For a chair by an open window, use a few long pencil
lines to suggest floorboards so the chair’s cast shadow stands out. Avoid
drawing every knot and grain line.

- In [2.223.webp](2.223.webp), the sketch within the sketch uses just enough
  lines to recognize the object. Keep that inner drawing simple.
- [3.032.webp](3.032.webp) uses precise geometric lines for the impossible
  fork. Preserve the deliberate impossibility.

## Choose the format

- **Wide picture, for most drawings.** The drawing fills a file that is wider than
  high, for example 1536 × 640. It reaches close to all four edges and fades softly
  there. Leave out `words_from`: the layout puts the picture at the top of the page and
  the words directly below it. The page itself supplies the blank paper.
- **Full page, 1122 × 1402, only for a scene that runs from edge to edge** and dissolves
  into the page, such as [2.022.webp](2.022.webp). It needs `words_from`.

Never draw a small object on a large blank sheet. It loses detail in print, and the
blank paper belongs to the layout. The longer the words, the lower the wide picture.

## Compose and check

1. Read the plate entry in [the illustrated book](../index.md). Preserve zeros
   in the remark number. Check the original pixel dimensions and the text
   start before editing. Full-page plates are 1122 × 1402 WebP files.
2. Match the existing soft fade into ivory. Finish the fade before
   `words_from`, measured from the top. Leave quiet paper below it.
   Check single-number plates too. Text starts at 66% for 3, 73% for 4,
   and 62% for 7. Use the current entry for each plate.
   A plate with `words_to` is the reverse: its paper is blank from the top down to
   `words_to`, and the drawing fades in below. Follow the [layout rules](../AGENTS.md).
3. For edits, supply the original plate and keep the camera position, lens,
   framing, and lighting. Specify exactly which detail to change.
4. Inspect the result at full size and at reading size. Trace supports,
   contact points, reflections across the waterline, and shadows from the
   light source. Count repeated details and match them to their reflections.
5. Check the editorial metadata in the plate entry. Verify the file path,
   dimensions, ordered `remarks`, and `words_from` where applicable.
   Describe the visible scene in `alt`. Keep the interpretation private.

## Prompt recipe

> Take only the pencil technique and the paper from the reference. Do not copy its
> subject or composition. Fine hand-drawn graphite on warm ivory paper, selective
> hatching. Draw shapes and shadows clearly. Suggest texture with a few
> strokes and let the paper show through. From [viewpoint], show [objects
> in one visible relation].
> [Specify counts, light, and reflections.] [Wide: the drawing fills the frame and
> fades softly at its edges.] [Full page: fade to blank ivory before [text start]
> and keep the lower paper clear.] No lettering, people, or hands.
