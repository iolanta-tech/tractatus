# Illustrated plates

## Start from the idea

The idea is primary, and the picture carries it out. Each picture has one entry in
`illustrations/ideas.yamlld` at the root of the repository. For a new picture, or for
another subject, work in this order:

1. **Write the idea.** Read the remarks together, with their neighbours. Choose one
   visible relation that suggests the thought without a caption. In `idea`, say in one
   sentence what in the picture stands for what in the remark.
2. **Check the idea against the text.** It must not claim what the remark does not say.
   Change a weak idea now, before anything is drawn.
3. **Draw from the idea.** Put its visible relation into the prompt.
4. **Compare the picture with the idea.** If the picture misses it, draw again. Do not
   rewrite the idea to describe what came out.
5. **Rate the picture.** `fit` is `clear` when a reader sees the idea at once, `loose` when
   the reader needs the sentence, and `none` when the picture does not show the remark.
   `expresses` names the remarks that the picture shows. Do not add a new picture with `none`.

When you correct an idea, look at its picture again: it may need a new drawing. A
correction that leaves the idea as it is, such as a wrong shadow, starts at step 3.
The `idea` of an entry with `none` only says what its picture misses. Write an idea to
draw from before you redraw that picture.

## Draw in one style

Reuse the lake house, winter shore, window, desk, or boat
when the same motif can carry a new idea.

Use a plain style reference such as the [walnut shell halves](3.04.webp).
Reserve the upside-down house for remark 1. Never send its plate as a reference.
Keep the upper corners free of hanging branches. Begin every prompt with the
two sentences in the recipe below.

Draw on warm ivory
paper with fine, visible hand-drawn graphite strokes. Hatch selectively.
Leave open paper around the subject. Keep scenes spare and unlettered.
Exclude people, hands and handprints. Check silhouettes for unintended shapes
such as a noose, coffin or weapon.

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
- **Full page without words, 1122 × 1402**, for a plate with `own_page: true`. The scene
  fills the whole page down to its foot. Leave out `words_from`.

Use an isolated object as an occasional pause. Give small objects a place in the
book’s world. Show where they rest on a jetty, a sill or a workshop bench.
When the words need most of the page, draw a low, wide strip of the scene.
Let the page supply the blank paper.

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
   After a repair, look at the picture with strongly raised contrast. If an edge or a
   change of colour shows around the repaired part, redraw the whole picture in one pass.
4. Inspect the result at full size and at reading size. Trace supports,
   contact points, reflections across the waterline, and shadows from the
   light source. Count repeated details and match them to their reflections.
5. Check the editorial metadata in the plate entry. Verify the file path,
   dimensions, ordered `remarks`, and `words_from` where applicable.
   Describe the visible scene in `alt`. Keep the interpretation out of the site: it
   belongs in the ideas file.
   Avoid `: ` and ` #` in unquoted YAML descriptions.

## Prompt recipe

> Take only the pencil technique and the paper from the reference. Do not copy its subject or its composition.
> Fine hand-drawn graphite on warm ivory paper, selective
> hatching. Draw shapes and shadows clearly. Suggest texture with a few
> strokes and let the paper show through. From [viewpoint], show [objects
> in one visible relation].
> [Specify counts, light, and reflections.] [Wide: the drawing fills the frame and
> fades softly at the sides and bottom into ivory.] [Full page: fade to blank ivory before [text start]
> and keep the lower paper clear.] No lettering, people, hands, handprints,
> upside-down houses or branches hanging from corners.
