---
icon: material/image-outline
title: Illustrated
hide:
  - navigation
plates:
  "1":
    file: images/1.webp
    width: 1122
    height: 1402
    alt: Pencil drawing of an A-frame house and bare trees, seen upside down as a reflection in still water.
  "1.1":
    file: images/1.1.webp
    remarks: ["1.1", "1.11", "1.12", "1.13"]
    words_from: 55%
    width: 1122
    height: 1402
    alt: Pencil drawing of reeds at the grassy edge of a pond, with rings spreading on the water and pebbles under it.
  "1.2":
    file: images/1.2.webp
    remarks: ["1.2", "1.21"]
    words_from: 82%
    width: 1122
    height: 1402
    alt: Pencil drawing of a wide pond, where two sets of rings overlap and a third, small ring stands apart.
  "2":
    file: images/2.webp
    remarks: ["2", "2.01"]
    words_from: 81%
    width: 1122
    height: 1402
    alt: Pencil drawing of a wooden jetty on still water, seen from above. It has the shape of the sign ∃, and a rowing boat is tied to its middle arm.
  "2.011":
    file: images/2.011.webp
    remarks: ["2.011"]
    words_from: 84%
    width: 1122
    height: 1402
    alt: Pencil drawing of an iron mooring cleat, bolted to the edge of a wooden jetty, with no rope on it. Behind it is still water.
---

<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,600;1,400&amp;family=Tiro+Devanagari+Hindi&amp;display=swap">
<link rel="stylesheet" href="../stylesheets/illustrated.css">
<link rel="stylesheet" href="../stylesheets/book.css" media="print">
<script>
  // Load the print fonts early: a browser prints without waiting for them.
  const loadPrintFonts = () => Promise.allSettled([
    ...["1em", "600 1em", "italic 1em"].map(font => document.fonts.load(`${font} "EB Garamond"`)),
    document.fonts.load('1em "Tiro Devanagari Hindi"', "अ"),
  ]);
  addEventListener("load", loadPrintFonts);
</script>

# :material-image-outline: Tractatus Logico-Philosophicus

By [Ludwig Wittgenstein](https://plato.stanford.edu/entries/wittgenstein/#TracLogiPhil)

<p class="illustrator" markdown>Illustrated by [Anatoly Scherbakov](https://yeti.sh/) with [:fontawesome-brands-openai: ChatGPT 6.3](https://chatgpt.com/)</p>

{{ edition_metadata() }}

<p class="print-book" markdown><button class="md-button" type="button" onclick="loadPrintFonts().then(() => print())">:material-printer: Print as a book</button></p>

{{ illustrated_text() }}
