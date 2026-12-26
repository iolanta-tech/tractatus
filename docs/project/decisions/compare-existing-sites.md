---
title: Read and compare the Tractatus with our own site
status: decided
date: 2026-12-26
author: Anatoly Scherbakov
tags: [decision]
hide: [toc]
---

# Read and compare the Tractatus with our own site

{{ adr_metadata(date, status) }}

## :material-text-box-outline: Context

A reader of the Tractatus could use an existing site. This record says why we keep our own, a reason we had not recorded before. We compare Klement’s edition, the Wittgenstein Project, the Iowa Tractatus Map and the Bergen tools. Our site shows editions side by side, remark by remark. A click on a term shows every remark that has the German word behind it; this covers 12 terms in three editions. We started the site on 2026-12-04.

The reader studies the text slowly and needs to follow a word, compare wording, cite & share, all without knowing German.

## :material-arrow-decision-outline: Decision

<table data-adr-comparison markdown="1">
  <tr markdown="span">
    <th>Alternative</th>
    <th>German</th>
    <th>Ogden–<br>Ramsey</th>
    <th>Pears–<br>McGuinness</th>
    <th>Other languages</th>
    <th>Click a word to see its remarks</th>
    <th>Term index</th>
    <th>Link to one remark</th>
    <th>Decision</th>
  </tr>
  <tr markdown="span">
    <th class="chosen">[Our site](../../index.md)</th>
    <td class="chosen">[:material-check:](../../index.md "Edition menu")</td>
    <td class="chosen">[:material-check:](../../index.md "Edition menu")</td>
    <td class="chosen">[:material-check:](../../index.md "Edition menu")</td>
    <td class="chosen">[Spanish, Italian, Portuguese, Hindi](../../index.md)</td>
    <td class="chosen">[:material-check:](../../terms/concordance.yamlld "12 terms, in German, Ogden–Ramsey and Pears–McGuinness") 12 terms</td>
    <td class="chosen">[:material-close:](../../index.md "No index page of terms")</td>
    <td class="chosen">[:material-check:](../../index.md "A click on a remark’s number puts the remark in the address")</td>
    <td class="chosen">:white_check_mark: Chosen</td>
  </tr>
  <tr markdown="span">
    <th class="not-selected">[Klement’s edition](https://people.umass.edu/klement/tlp/)</th>
    <td class="not-selected">[:material-check:](https://people.umass.edu/klement/tlp/tlp.html "One of three columns")</td>
    <td class="not-selected">[:material-check:](https://people.umass.edu/klement/tlp/tlp.html "One of three columns")</td>
    <td class="not-selected">[:material-check:](https://people.umass.edu/klement/tlp/tlp.html "One of three columns")</td>
    <td class="not-selected">[:material-close:](https://people.umass.edu/klement/tlp/tlp.html "German and two English translations only")</td>
    <td class="not-selected">[:material-close:](https://people.umass.edu/klement/tlp/tlp.html "Words in the text are not links")</td>
    <td class="not-selected">[:material-check:](https://people.umass.edu/klement/tlp/tlp.html "Pears–McGuinness subject index, with German in brackets and links to remarks")</td>
    <td class="not-selected">[:material-check:](https://people.umass.edu/klement/tlp/tlp.html#p2.06 "Stable anchors")</td>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th class="not-selected">[Wittgenstein Project](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29)</th>
    <td class="not-selected">[:material-check:](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29 "One table column")</td>
    <td class="not-selected">[:material-check:](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29 "The one English column, labelled 'Ramsey translation'")</td>
    <td class="not-selected">[:material-close:](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29 "Not in the view")</td>
    <td class="not-selected">[French, Spanish, Italian, Portuguese, Hindi](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29)</td>
    <td class="not-selected">[:material-close:](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29 "Links in the text go only to remark numbers, notes and edition titles")</td>
    <td class="not-selected">[:material-close:](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29 "None on the page")</td>
    <td class="not-selected">[:material-check:](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29#2.06 "Each remark has an anchor")</td>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th class="not-selected">[Iowa Tractatus Map](https://tractatus.lib.uiowa.edu/)</th>
    <td class="not-selected">[:material-check:](https://web.archive.org/web/20261208043151/http://tractatus.lib.uiowa.edu/ "Shown by default in a panel (archived copy)")</td>
    <td class="not-selected">[:material-check:](https://web.archive.org/web/20261208043151/http://tractatus.lib.uiowa.edu/ "Can be chosen in the panel (archived copy)")</td>
    <td class="not-selected">[:material-check:](https://web.archive.org/web/20261208043151/http://tractatus.lib.uiowa.edu/ "Can be chosen in the panel (archived copy)")</td>
    <td class="not-selected">Not checked</td>
    <td class="not-selected">Not checked</td>
    <td class="not-selected">Not checked</td>
    <td class="not-selected">Not checked</td>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th class="not-selected">[Bergen tools](https://wab.uib.no/wittgensteinonline.page)</th>
    <td class="not-selected">[:material-close:](https://wab.uib.no/wittgensteinonline.page "The page offers no reading edition of the published book")</td>
    <td class="not-selected">[:material-close:](https://wab.uib.no/wittgensteinonline.page "The page offers no reading edition of the published book")</td>
    <td class="not-selected">[:material-close:](https://wab.uib.no/wittgensteinonline.page "The page offers no reading edition of the published book")</td>
    <td class="not-selected">[:material-close:](https://wab.uib.no/wittgensteinonline.page "The page offers no reading edition of the published book")</td>
    <td class="not-selected">Not checked</td>
    <td class="not-selected">Not checked</td>
    <td class="not-selected">Not checked</td>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th class="not-selected">Contribute to one of these projects</th>
    <td class="not-selected" colspan="7">Depends on the project that accepts</td>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
</table>

:material-check: offered · :material-close: not offered · “Not checked”: nobody verified it. Hover over an icon for the reason.

The Iowa cells describe the [archived copy of 2026-12-08](https://web.archive.org/web/20261208043151/http://tractatus.lib.uiowa.edu/). The map also lists many more Tractatus sites, which we did not test.

### Keep our own site

- :material-plus: The reader follows a term from the text itself. The [address then carries](../../javascripts/reader.js) the edition, the compared edition, the term & the remark, so a shared link keeps them.
- :material-minus: It compares two editions at a time.
- :material-minus: Term following covers [only 12 terms, in German, Ogden–Ramsey & Pears–McGuinness](../../terms/concordance.yamlld); [Klement’s index](https://people.umass.edu/klement/tlp/tlp.html) covers many more subjects.
- :material-minus: We maintain it alone.
- :material-minus: It repeats texts that others publish; our Spanish, Italian, Portuguese & Hindi texts include [copies from the Wittgenstein Project](../../sources/sources.yamlld).
- :material-minus: [Reuse terms are not established](../../sources/sources.yamlld) for the Pears–McGuinness text, which we took from the Iowa map; our source record says the Iowa bundle includes copyrighted translations.

### Klement’s edition

- :material-plus: Shows three editions at once & can [limit the numbering depth](https://people.umass.edu/klement/tlp/tlp.html).
- :material-plus: Also comes as [PDF & ePub](https://people.umass.edu/klement/tlp/); [version 0.69](https://people.umass.edu/klement/tlp/tlp.html) is dated 2 September 2025.
- :material-minus: The reader gets from a term to its remarks only through the index, away from the text.

### Wittgenstein Project

- :material-plus: Shows the most languages together, with [checkboxes to hide columns & tree views](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29).
- :material-minus: A shared link [does not keep the choice of columns](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29).

### Iowa Tractatus Map

- :material-plus: [Draws the numbering as a subway map](https://web.archive.org/web/20261208043151/http://tractatus.lib.uiowa.edu/).
- :material-plus: Has a parallel map of the Prototractatus, which [it calls the only such access on a Tractatus website](https://web.archive.org/web/20261208043151/http://tractatus.lib.uiowa.edu/).
- :material-minus: On 2026-12-26 the live server timed out on repeated tries, so we could not test it.

### Bergen tools

- :material-plus: Offers [transcriptions, facsimiles, semantic search, an ontology & SPARQL](https://wab.uib.no/wittgensteinonline.page) for the unpublished papers (Nachlass). Our site already [links to its transcriptions](link-remarks-to-typescripts.md).
- :material-minus: Its tools page lists no reading edition of the book with translations.

### Contribute our features to one of these projects

- :material-plus: Readers get term following on a site with more readings of the text, & others can help maintain it.
- :material-plus: [Klement’s source is public](https://bitbucket.org/frabjous/tractatus), with the layout under CC BY-SA 3.0 US. The Wittgenstein Project is run by volunteers & [invites contributors](https://www.wittgensteinproject.org/w/index.php/Project:FAQ); its content is [CC BY-SA 4.0 unless noted](https://www.wittgensteinproject.org/w/index.php/Tractatus_Logico-Philosophicus_%28multilingual_side-by-side_view%29).
- :material-minus: We have asked neither project whether it wants these features.
- :material-minus: Klement’s index is the Pears–McGuinness one only, the Wittgenstein Project page has none, and neither links words in the text, so we would have to supply a word list for each edition & clickable words.

### Why our own site

We keep our own site for following a term from the text through the German to every remark. Neither Klement’s edition nor the Wittgenstein Project links words in the text to remarks. Side-by-side reading alone would not justify the site, since two of the tested sites already have it.

## :material-arrow-right-bold-outline: Consequences

- New work goes first to following terms & comparing wording.
- Nachlass research stays with Bergen.
- The site points readers to these other sites.
- Reuse of the Pears–McGuinness text needs its own decision.
