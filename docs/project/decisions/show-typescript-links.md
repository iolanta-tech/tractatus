---
title: Show the typescript links under the selected remark
status: decided
date: 2026-12-26
author: Anatoly Scherbakov
tags: [decision]
hide: [toc]
---

# Show the typescript links under the selected remark

{{ adr_metadata(date, status, {"title": "Link each remark to the three typescripts", "url": "link-remarks-to-typescripts.md"}) }}

## :material-text-box-outline: Context

Each remark gets links to up to three typescripts, about 1,570 links in total. All of them at once would disturb close reading. The reader must keep the place in the book, and selecting text must change nothing.

A remark now shows its number and text, sometimes with notes or a link to a PDF page. The number links to the remark: a click puts the remark in the address and scrolls to it. While a term filters the page, the number opens the full text at that remark. A click on a word in the text follows a term, and a line at the top of the page says so.

## :material-arrow-decision-outline: Options

### Under the selected remark

A click on the number of 2.06 shows one line under it: “Ts-202 · Ts-203 · Ts-204”. A click on another number moves the line there.

- :material-plus: The text has no permanent marks.
- :material-plus: It works with the keyboard and on a touch screen, as the number is already a link.
- :material-plus: A shared link to a remark shows its typescripts.
- :material-minus: Nothing at the number says so. The line at the top of the page must explain it.
- :material-minus: A click on the number also scrolls the remark to the top of the page, as it does now, and the new line moves the text below it down.
- :material-minus: While the page shows the results for a term, the number opens the full text at that remark. The reader sees the links only there, not among the results.

### With a “Typescripts” switch

A switch beside the edition menus shows the links under every remark.

- :material-plus: The reader turns the links on & sees them for all remarks, also among the results for a term.
- :material-plus: A shared link can keep the choice.
- :material-plus: The reader can still compare two editions.
- :material-minus: The page has one control more.
- :material-minus: While the switch is on, about 1,570 links stand between the remarks.

### An icon beside each number

The icon opens the remark’s links.

- :material-plus: The reader sees where the links are.
- :material-minus: It adds 525 marks to the page.

### A line under every remark

- :material-plus: There is nothing to discover.
- :material-minus: It puts about 1,570 links between the remarks.

## :material-check-circle-outline: Decision

Show the links under the remark that the reader selects. The text stays clean, and the reader gets the links at the remark being studied.

## :material-arrow-right-bold-outline: Consequences

- The remark number keeps its current action.
- The page explains the numbers in a line at the top, in every edition. The line about terms appears only for editions with a word index.
- 4.0141 shows no links.
- A remark can have two passages in one typescript. The line shows both.
