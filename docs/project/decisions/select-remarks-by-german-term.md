---
title: Select remarks by …
status: undecided
date: 2026-12-25
author: Anatoly Scherbakov
tags: [decision]
hide: [toc]
---

# Select remarks by …

{{ adr_metadata(date, status) }}

## :material-text-box-outline: Context

The term filter shows the remarks that contain a chosen term. Translators choose different words: *Sachverhalt* is “state of affairs” in Pears–McGuinness and “atomic fact” in Ogden–Ramsey. One English word can also stand for several German words. “Fact” occurs in 63 remarks of Pears–McGuinness, but *Tatsache* occurs in 36.

## :material-arrow-decision-outline: Options

### The German term

The filter selects the remarks in which the German text has the term. It highlights the matching words in the editions with a word index: Wittgenstein, Pears–McGuinness and Ogden–Ramsey.

- :material-plus: Every edition shows the same remarks, so editions can be compared.
- :material-plus: The filter also selects remarks in editions without a word index.
- :material-minus: It omits remarks in which only the translator uses the word.

### The words of the reading edition

The filter selects the remarks in which the reading edition has the word.

- :material-plus: It finds every use of the English word.
- :material-minus: It mixes German terms, and the selection changes with the edition.
- :material-minus: It needs a word index for each edition.

## :material-thumb-up-outline: Recommendation

Select by the German term. The site currently works this way.

## :material-arrow-right-bold-outline: Consequences

- The menu shows the translator’s word beside the German term, for example “fact · Tatsache (36)”.
- A selected remark has no highlight where the translator uses another word.
- The index does not cover the Spanish, Italian, Portuguese and Hindi words, so those editions have no highlights.
