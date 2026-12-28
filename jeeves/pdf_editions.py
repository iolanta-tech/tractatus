"""Extract numbered passages from the three Ludwig Wittgenstein Project PDFs."""

import re

import sh

REMARK = re.compile(r"^\s*([1-7](?:\.\d+)?) +(.+)$")
PAGE_FOOTER = re.compile(r"\n\n+ +\d+\s*$")

# These translator's note numbers are printed as superscripts in the Spanish
# PDF but are extracted on the same line as the preceding word.
SPANISH_NOTES = re.compile(r"(?<=[^\W\d_\s]|[\]»)])([2-9]|1\d|2[0-5])\b")

TABLE_HEADER = re.compile(r"\s*p(?:\s+q(?:\s+r)?)?\s*")
TABLE_ROW = re.compile(r"\s*[VF](?:\s+[VF])*\s*")


def continues_table(collected, line):
    """Tell whether a line only repeats the header of a table that a page break cuts."""
    if not TABLE_HEADER.fullmatch(line):
        return False
    collected = list(collected)
    while collected and not collected[-1].strip():
        collected.pop()
    if not collected or not TABLE_ROW.fullmatch(collected[-1]):
        return False
    while collected and TABLE_ROW.fullmatch(collected[-1]):
        collected.pop()
    return bool(collected) and collected[-1].split() == line.split()


def clean_text(lines, slug):
    text = "\n".join(lines).strip()
    # The PDF represents discretionary hyphens with U+2010 at line endings.
    text = re.sub(r"‐\n\s*(?=\w)", "", text)
    text = re.sub(r"\[\^tlp-\s*note-[^\]]+\]", "", text)
    if slug == "spanish":
        text = SPANISH_NOTES.sub("", text)

    paragraphs = []
    for paragraph in re.split(r"\n\s*\n", text):
        lines = paragraph.splitlines()
        # Keep the printed row structure of extracted tables and formulas.
        if any(
            re.search(r"\S {2,}\S", line)
            or re.fullmatch(r"\s*[pqrVFTW](?:\s+[pqrVFTW])*\s*", line)
            for line in lines
        ):
            paragraphs.append(paragraph.strip("\n"))
        else:
            paragraphs.append(" ".join(line.strip() for line in lines))
    return "\n\n".join(paragraphs).strip()


def read_edition(pdf, slug, expected):
    text = str(sh.pdftotext("-layout", str(pdf), "-"))
    passages = {}
    pages = {}
    current = None
    for page, content in enumerate(text.split("\f"), start=1):
        content = PAGE_FOOTER.sub("", content)
        if slug == "italian":
            # In this edition 3.142 shares a printed line with the end of 3.141.
            content = content.replace(
                "La proposizione è articolata. 3.142 ",
                "La proposizione è articolata.\n  3.142 ",
            )
        lines = content.splitlines()
        printed = [index for index, line in enumerate(lines) if line.strip()]
        if current and printed and continues_table(passages[current], lines[printed[0]]):
            while passages[current] and not passages[current][-1].strip():
                passages[current].pop()
            lines = lines[printed[0] + 1 :]
        if current and lines and lines[0].startswith(" "):
            previous = passages[current][-1].rstrip()
            if previous.endswith((".", ":", ")", "»", "?", "!")):
                passages[current].append("")
        for line in lines:
            match = REMARK.match(line)
            if match and match[1] == expected[len(passages)]:
                current = match[1]
                passages[current] = [match[2]]
                pages[current] = page
                if current == "7":
                    # The remainder of the source contains translator's notes.
                    return {
                        number: clean_text(value, slug)
                        for number, value in passages.items()
                    }, pages
            elif current is not None:
                passages[current].append(line)
    raise ValueError(f"{slug}: missing remarks {expected[len(passages) :]}")
