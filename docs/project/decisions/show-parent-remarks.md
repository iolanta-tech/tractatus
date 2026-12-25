---
title: Show parent remarks in the table of contents
status: decided
date: 2026-12-08
author: Anatoly Scherbakov
tags: [decision]
hide: [toc]
---

# Show parent remarks in the table of contents

{{ adr_metadata(date, status) }}

## :material-text-box-outline: Context

Readers need to read the [Tractatus](/) continuously and open any numbered remark by direct link. A remark can have up to five ancestors. Readers need access to those parent remarks in either case while keeping the main text unobstructed.

## :material-arrow-decision-outline: Decision

<table data-adr-comparison markdown="1">
<thead markdown="1">
  <tr>
    <th scope="col">Alternative</th>
    <th scope="col">Decision</th>
  </tr>
</thead>
<tbody markdown="1">
  <tr markdown="span">
    <th scope="row" class="chosen">[:simple-materialformkdocs: Material for MkDocs table of contents](https://squidfunk.github.io/mkdocs-material/setup/setting-up-navigation/#table-of-contents)</th>
    <td class="chosen">:white_check_mark: Chosen</td>
  </tr>
  <tr markdown="span">
    <th scope="row" class="not-selected">Inline ancestor list</th>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th scope="row" class="not-selected">Sticky ancestor bar</th>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th scope="row" class="not-selected">Expandable ancestor panel</th>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th scope="row" class="not-selected">Dedicated ancestor sidebar</th>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th scope="row" class="not-selected">Margin links</th>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th scope="row" class="not-selected">Parent popover</th>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th scope="row" class="not-selected">Parent links at section boundaries</th>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th scope="row" class="not-selected">Continuous layout with one column per nesting level</th>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
</tbody>
</table>

## :material-arrow-right-bold-outline: Consequences

- On wide screens, the table of contents nests parent remarks by number. Each entry shows the number and the first two words.
- On narrow screens, readers use the main text and direct remark links.
- Remarks without children appear in the main text, including the final [remark 7](/#remark-7).
