---
title: Link each remark to the three typescripts
status: decided
date: 2026-12-26
author: Anatoly Scherbakov
tags: [decision]
hide: [toc]
---

# Link each remark to the three typescripts

{{ adr_metadata(date, status) }}

## :material-text-box-outline: Context

A reader who studies a remark may want to see it in Wittgenstein’s own typescripts. The site does not link any remark to a source document.

[Bergen lists three typescripts of the book](https://wab.uib.no/wab_nachlass-table.page): Ts-202 (Engelmann, 1918), Ts-203 (Vienna, 1919) and Ts-204 (Gmunden, 1918).

The Wittgenstein Archives at the University of Bergen publish the [Wittgenstein ontology](https://wab.uib.no/wab_facets.page) (an [83 MB file](https://wab.uib.no/cost-a32_philospace/wittgenstein.owl), [RDF/XML](https://www.w3.org/TR/rdf-syntax-grammar/), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)), a work in progress since 2007. It says which typescript passage each numbered remark comes from. Each passage has a web page with a transcription and a page with a facsimile, for example the [transcription](https://wab.uib.no/nachlass/bemerkung/Ts-202%2C3r%5B16%5D_linear.html) and the [facsimile](http://wittgensteinsource.org/Ts-202%2C3r_f) for 2.06.

The ontology covers 525 of the site’s 526 remarks; only 4.0141 has no entry. The typescripts number some remarks differently from the book. For example, 2.131 is 2.132 in Ts-203. We compared the text of every transcription with the site’s German text & found 19 passages whose number in the ontology does not lead to the right remark. For the other passages, the wording is usually the same or nearly so. Formulas can differ: in 5.5321, the Ts-202 transcription lacks part of a formula that the site’s German text has.

## :material-arrow-decision-outline: Options

### The three typescripts

A remark links to its passage in each typescript that has it: Ts-202 (525 remarks), Ts-203 (511) and Ts-204 (524).

- :material-plus: It shows a remark in each typescript that Bergen lists.
- :material-plus: It covers 525 of 526 remarks.
- :material-minus: A remark has links to up to three typescripts, which adds several links to it.

### One typescript, Ts-202

- :material-plus: It adds one link to each remark, with the highest coverage of any single typescript (525).
- :material-minus: It hides the differences between typescripts.

### The typescripts & the Prototractatus manuscript

The ontology also has the Prototractatus manuscript, Ms-104 (873 passages), but under Prototractatus numbers.

- :material-plus: It shows an earlier stage of the text.
- :material-minus: Someone must map Prototractatus numbers to Tractatus numbers, as the Bergen file does not.

### No source document

The site currently works this way.

- :material-plus: There is nothing to maintain.
- :material-minus: The reader must search the Bergen site for a remark.

## :material-check-circle-outline: Decision

Link to the three typescripts. A reader can then compare them, and the data already exists for all three.

## :material-arrow-right-bold-outline: Consequences

- The site links to Bergen and copies no transcription or facsimile.
- Each link opens the transcription of the passage, so the reader can compare its wording with the German edition at once. The facsimile has no link.
- Where the numbers differ, a link follows the text, not the number. The linked page then shows another number than the site.
- One passage of Ts-204, numbered 6.011, has no remark in the book & no link.
- The repository keeps an extract of the links only, not the whole ontology.
- The site credits the Wittgenstein Archives. The extract records CC BY-NC 4.0 and may not be used commercially.
- 4.0141 has no link.
- The links work only while Bergen keeps its addresses.
- How the page displays the links is a separate decision.
