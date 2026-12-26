---
icon: material/file-document-multiple-outline
title: Take the text from published editions only
status: decided
date: 2026-12-26
author: Anatoly Scherbakov
tags: [decision]
hide: [toc]
---

# Take the text from published editions only

{{ adr_metadata(date, status) }}

## :material-text-box-outline: Context

The site presents the text of the Tractatus & does not interpret it. We have also saved files, and looked at formalizations & data about the book, that the site does not use. This record says which sources are used, which are not & why.

### Sources we do not use

- **[OWL](https://www.w3.org/OWL/) ontology by Amélie Zöllner-Weber & Alois Pichler.** It arranges concepts of part of the book in a class hierarchy, so it interprets the book; the authors report that *Tatsache* does not fit fully under *Sachverhalt* ([Utilizing OWL for Wittgenstein’s Tractatus](https://wab.uib.no/ojs/index.php/agora-alws/article/view/2675/3074)). We found the paper, not the ontology file.
- **[Lean](https://lean-lang.org/) formalization.** It models the book’s logic over possible worlds, so it interprets the book, and the repository has no license ([:fontawesome-brands-github: `rjwalters/tractatus`](https://github.com/rjwalters/tractatus)).
- **Wittgenstein ontology of the Wittgenstein Archives at the University of Bergen (WAB).** It is data about the Nachlass, not an edition of the book, and we [decided against links to the typescripts](link-remarks-to-typescripts.md). It [links Nachlass passages to the published works they appear in](https://wab.uib.no/wab_facets.page). An [OWL file contains part of it & the SPARQL endpoint `https://sparql.ub.uib.no/wab/query` answers queries, under CC BY-NC 4.0](https://wab.uib.no/wab_philospace.page).
- **Klagge’s survey of Wittgenstein’s lectures**, saved. It is [about the lectures](../../sources/klagge-wittgenstein-lectures-revisited.pdf), not an edition of the book.
- **The Wittgenstein Project’s [English](../../sources/wittgenstein-project-english.html.txt) & [German](../../sources/wittgenstein-project-german.html.txt) web pages**, saved. The site takes both texts from [Project Gutenberg](https://www.gutenberg.org/ebooks/5740).

## :material-arrow-decision-outline: Decision

The site takes its text from published editions of the book only, from these sources.

| Status | Source | Use on the site |
| --- | --- | --- |
| :white_check_mark: | [Project Gutenberg, 1922 bilingual edition](https://www.gutenberg.org/ebooks/5740) | German & Ogden–Ramsey texts |
| :white_check_mark: | [University of Iowa Tractatus Map](https://tractatus.lib.uiowa.edu/map/) | Pears–McGuinness text |
| :white_check_mark: | [Wittgenstein Project](https://www.wittgensteinproject.org/) | Spanish (Buscató), Italian, Portuguese & Hindi texts |
| :white_check_mark: | [Spanish Wikisource](https://es.wikisource.org/wiki/Tractatus_Logico-Philosophicus) | Wikisource Spanish text |
| :white_check_mark: | [Max Planck Society scan of the 1921 German original](https://pure.mpg.de/rest/items/item_2407573_3/component/file_2563973/content) | Linked as a PDF from the German edition’s credit; its text is not used |

### Saved files

The files saved for this project, from used & unused sources, with their origins & reuse terms.

| Saved file | Origin | Reuse terms |
| --- | --- | --- |
{% for source in source_files() -%}
| {% if source["$id"] == "iowa-map-bundle.js.txt" %}{{ source["$id"] }}{% else %}[{{ source["$id"] }}](../../sources/{{ source["$id"] }}){% endif %} | [{{ source["source"].split("/")[2] }}]({{ source["source"] }}) | {% if source.license %}[{{ "CC BY-SA 4.0" if "/by-sa/" in source.license else "CC BY 4.0" }}]({{ source.license }}){% if source["dcterms:rights"] %}. {% endif %}{% endif %}{{ source["dcterms:rights"] or "" }} |
{% endfor %}

## :material-arrow-right-bold-outline: Consequences

- A source that interprets the book stays out of the site; a reader can still open it from this page.
- A new source is added to this record as used or not used.
- Reuse of the Pears–McGuinness text still [needs its own decision](compare-existing-sites.md).
