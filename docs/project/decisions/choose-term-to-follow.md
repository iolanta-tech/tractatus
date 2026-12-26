---
title: Choose a term to follow by clicking it in the text
status: decided
date: 2026-12-26
author: Anatoly Scherbakov
tags: [decision]
hide: [toc]
---

# Choose a term to follow by clicking it in the text

{{ adr_metadata(date, status, {"title": "Select remarks by the German term", "url": "select-remarks-by-german-term.md"}) }}

## :material-text-box-outline: Context

A reader at remark 2.06 sees the word “reality” and wants the other remarks about it. With a Term menu, the reader must find the word there, although it is already in the text.

The site indexes the words of three editions: Wittgenstein, Pears–McGuinness and Ogden–Ramsey. The other five editions have no word index.

A translator can use an English word where the German has another. “Reality” translates *Realität* in 5.5561 and 5.64, so these two remarks are not among the 26 remarks with *Wirklichkeit*. A reader who followed the word from 5.64 would lose 5.64 itself.

## :material-arrow-decision-outline: Options

### The word in the text

A click on “reality” in 2.06 shows the 26 remarks, and 2.06 stays where it is on the screen. A label appears: “Wirklichkeit (26) ×”. The × shows all remarks again, and the browser’s Back button returns to 2.06.

A word is clickable only where the German remark has the term. The text has no permanent marks. An underline appears when the pointer is on a clickable word.

- :material-plus: The reader follows a word directly from the text.
- :material-plus: The remark that the reader came from is always among the results.
- :material-plus: The page has one control less.
- :material-minus: Nobody can choose a term with the keyboard or a screen reader.
- :material-minus: A reader cannot see which terms exist, and on a touch screen nothing shows which words are clickable.
- :material-minus: In the five editions without a word index, the reader must add an indexed edition to compare with.
- :material-minus: Some words do not react. “Fact” is not clickable in 27 of the 63 Pears–McGuinness remarks that have it, often because the phrase is “in fact”.
- :material-minus: A double-click that selects a word also follows it, so the page must wait briefly after each click.

### The word in the text, with a list of terms

A “Terms” button also opens the list of 12 terms.

- :material-plus: The list serves the keyboard, screen readers and the five editions without a word index.
- :material-plus: A reader can see which terms exist.
- :material-minus: The page keeps a control that a reader of the text seldom needs.

### Words that are always marked

Each clickable word has a permanent underline.

- :material-plus: Touch screen readers see which words are clickable.
- :material-minus: Pears–McGuinness gets about 1,080 marks, which disturb close reading.

### The Term menu

- :material-plus: It works in every edition and with the keyboard.
- :material-minus: The reader must leave the text to find a word that is already in view.

## :material-check-circle-outline: Decision

Choose the word in the text, without a list of terms.

## :material-arrow-right-bold-outline: Consequences

- Links that contain a term continue to work, also in editions without a word index.
- A line at the top of the page says that terms are clickable.
- The page must remember the reader’s position to return to it.
- The page finds the word when the reader points at it, so the text needs no added markup.
- Dragging across a term selects text and does not follow the term.
- Words become clickable in another edition when the site indexes its words.
