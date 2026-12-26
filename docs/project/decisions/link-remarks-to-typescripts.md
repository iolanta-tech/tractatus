---
title: Read the book without links to the typescripts
status: decided
date: 2026-12-26
author: Anatoly Scherbakov
tags: [decision]
hide: [toc]
---

# Read the book without links to the typescripts

{{ adr_metadata(date, status) }}

## :material-text-box-outline: Context

A reader who studies a remark may want to see it in Wittgenstein’s own typescripts. For a short time on 2026-12-26, the site showed links to the typescripts under the selected remark. We then asked whether readers need them.

[Bergen lists three typescripts of the book](https://wab.uib.no/wab_nachlass-table.page): Ts-202 (Engelmann, 1918), Ts-203 (Vienna, 1919) and Ts-204 (Gmunden, 1918).

The Wittgenstein Archives at the University of Bergen publish the [Wittgenstein ontology](https://wab.uib.no/wab_facets.page) (an [83 MB file](https://wab.uib.no/cost-a32_philospace/wittgenstein.owl), [RDF/XML](https://www.w3.org/TR/rdf-syntax-grammar/), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)), a work in progress since 2007. It says which typescript passage each numbered remark comes from. Each passage has a web page with a transcription and a page with a facsimile, for example the [transcription](https://wab.uib.no/nachlass/bemerkung/Ts-202%2C3r%5B16%5D_linear.html) and the [facsimile](http://wittgensteinsource.org/Ts-202%2C3r_f) for 2.06.

The ontology covers 525 of the site’s 526 remarks; only 4.0141 has no entry. The typescripts number some remarks differently from the book. For example, 2.131 is 2.132 in Ts-203. We compared the text of every transcription with the site’s German text & found 19 passages whose number in the ontology does not lead to the right remark. For the other passages, the wording is usually the same or nearly so. Formulas can differ: in 5.5321, the Ts-202 transcription lacks part of a formula that the site’s German text has.

## :material-arrow-decision-outline: Options

### The three typescripts

A remark links to its passage in each typescript that has it: Ts-202 (525 remarks), Ts-203 (511) and Ts-204 (524).

- :material-plus: It shows a remark in each typescript that Bergen lists.
- :material-plus: It covers 525 of 526 remarks.
- :material-minus: A remark has links to up to three typescripts, which adds several links to it.
- :material-minus: The transcriptions are in German, so they help little in a translation.
- :material-minus: They serve none of the reader’s use cases for the site.

### One typescript, Ts-202

- :material-plus: It adds one link to each remark, with the highest coverage of any single typescript (525).
- :material-minus: It hides the differences between typescripts.

### The typescripts & the Prototractatus manuscript

The ontology also has the Prototractatus manuscript, Ms-104 (873 passages), but under Prototractatus numbers.

- :material-plus: It shows an earlier stage of the text.
- :material-plus: Under its own numbers, Bergen links 512 of the book’s 526 remarks to Ms-104 passages, through `variant` links from the passages of Ts-202, Ts-203 & Ts-204 (queried on 2026-12-26 at its SPARQL endpoint, `https://sparql.ub.uib.no/wab/query`).
- :material-minus: These links have not been checked against the text.

### The typescripts as editions

The reader selects a typescript in the edition lists, as with any other edition.

- :material-plus: The reader compares a typescript with the book on the same page.
- :material-minus: We found no license for the transcriptions; CC BY-NC 4.0 covers the ontology.
- :material-minus: The wording is usually the same as in the book or nearly so, and the site does not mark differences.

### No typescripts

- :material-plus: The page shows only what the reader needs to read, compare & follow terms.
- :material-plus: There is nothing to maintain.
- :material-minus: The reader must search the Bergen site for a remark.

## :material-check-circle-outline: Decision

No typescripts for the time being. Perhaps no reader of the site needs them.

## :material-arrow-right-bold-outline: Consequences

- A remark shows no link to a typescript, and the repository keeps no extract of the ontology.
- A reader who studies the typescripts uses the Bergen site.
- If readers ask for the typescripts, [the removed links and their extractor](https://github.com/iolanta-tech/tractatus/pull/2) are a starting point, with the 19 corrected numbers.
