"""Render edition choices and alternative passages from the edition graphs."""

from html import escape, unescape
from pathlib import Path

import re

import markdown
from latex2mathml.converter import convert



LANGUAGES = {"de": "Deutsch", "en": "English", "es": "Español", "hi": "हिन्दी", "it": "Italiano", "pt": "Português"}


def typeset(formula, display=False):
    """Keep long derivations breakable between equalities in parallel columns."""
    formula = formula.strip()
    if display and formula.startswith(r"\begin{gathered}"):
        formula = re.sub(r"\\(?:begin|end)\{(?:gathered|split)\}", "", formula)
        return "".join(typeset(line, True) for line in formula.split(r"\\") if line.strip())
    if display and "=" in formula and r"\begin" not in formula:
        terms = re.split(r"(?==)", formula)
        parts = "".join(convert(term.strip()) for term in terms if term.strip())
        return f'<div class="equation">{parts}</div>'
    return convert(formula, display="block" if display else "inline")


def render_markdown(parser, text):
    # Sanitize passage markup before inserting generated MathML.
    html = markdown.markdown(
        text, extensions=["footnotes", "tables", "fenced_code", "pymdownx.arithmatex"],
        extension_configs={"pymdownx.arithmatex": {
            "generic": True, "smart_dollar": False, "tex_inline_wrap": ["", ""], "tex_block_wrap": ["", ""],
        }},
    )
    parser.feed(html)
    # Markdown protects equations inside code spans and fenced truth tables.
    for index, part in enumerate(parser.parts):
        if "$" in part:
            parser.parts[index] = re.sub(
                r"\$([^$]+)\$", lambda match: typeset(unescape(match[1])), part
            )

        if part in ('<span class="arithmatex">', '<div class="arithmatex">'):
            parser.parts[index + 1] = typeset(unescape(parser.parts[index + 1]), part.startswith("<div"))


def render_plain(parser, text):
    for index, line in enumerate(text.splitlines()):
        if index:
            parser.parts.append("<br>")
        for part in re.split(r"(\[math\].*?\[/math\])", line):
            if part.startswith("[math]") and part.endswith("[/math]"):
                formula = part[6:-7]
                if formula.startswith(r"\displaystyle{") and formula.endswith("}"):
                    formula = formula[len(r"\displaystyle{"):-1]
                parser.parts.append(typeset(formula, part == line))
            else:
                parser.feed(escape(part))


def edition_rows(env):
    query = Path(env.project_dir, "docs/queries/parallel-editions.rq").read_text(encoding="utf-8")
    editions = {}
    grouped = {}
    primary = None
    for row in env.sparqld.query(query):
        number = row["number"].value
        edition = row["edition"].value
        language = row["language"].value
        if row["primary"]:
            primary = row["primary"].value
        editions[edition] = (
            row["label"].value if row["label"] else
            f"{LANGUAGES.get(language, language.upper())} · {row['name'].value}"
        )
        grouped.setdefault(number, {}).setdefault(edition, []).append(row)
    if not grouped:
        raise ValueError("No passages in the edition graphs")
    if primary in editions:
        editions = {primary: editions[primary], **editions}
    return editions, grouped, primary


def render_passage(entries, parser_class, note_prefix):
    row = entries[0]
    parser = parser_class()
    text = row["introduction"].value if row["introduction"] else row["text"].value
    encoding = row["format"].value
    if encoding == "text/html":
        parser.feed(text)
    elif encoding == "text/markdown":
        for entry in entries:
            if entry["noteNumber"] is None:
                continue
            number = entry["noteNumber"].value
            label = f"{note_prefix}-{number}"
            text = text.replace(f"[^{number}]", f"[^{label}]")
            text += f"\n\n[^{label}]: {entry['noteText'].value}"
        render_markdown(parser, text)
    else:
        render_plain(parser, text)

    if row["equations"]:
        for equation in row["equations"].value.splitlines():
            parser.parts.append(typeset(equation, True))
    if row["proofPage"]:
        filename = escape(row["proofFile"].value.removeprefix("sparqld:"))
        page = int(row["proofPage"].value)
        parser.parts.append(
            f' <a class="source-page" href="{filename}#page={page}" target="_blank"'
            f' rel="noopener" aria-label="Proof on PDF page {page}">PDF {page}</a>'
        )
    if row["issue"]:
        source = escape(row["proofFile"].value.removeprefix("sparqld:"))
        parser.parts.append(
            f'<br><small>{escape(row["issue"].value)} '
            f'<a href="{source}">View the saved transcription</a></small>'
        )
    if row["page"] and not row["proofPage"]:
        filename = escape(row["file"].value.removeprefix("sparqld:"))
        page = int(row["page"].value)
        parser.parts.append(
            f' <a class="source-page" href="{filename}#page={page}"'
            f' target="_blank" rel="noopener" aria-label="PDF page {page}">PDF</a>'
        )
    return parser


def parallel_editions(env, parser_class):
    editions, grouped, primary = edition_rows(env)
    if primary not in editions:
        raise ValueError("Configure the primary graph in editions/reader.yamlld")
    output = {}
    labels = {}
    for number, passages in grouped.items():
        blocks = []
        for edition, entries in passages.items():
            first = edition == primary
            row = entries[0]
            attributes = "" if first else " hidden"
            if row["text"] is None:
                block = (
                    f'<div class="passage missing-passage" data-edition="{escape(edition)}"{attributes}>'
                    'Unavailable in this edition</div>'
                )
                if first:
                    labels[number] = number
            else:
                language = row["language"].value
                parser = render_passage(entries, parser_class, number if first else f"{edition}-{number}")
                if first:
                    labels[number] = parser.toc_label(number)
                block = (
                    f'<div class="passage" data-edition="{escape(edition)}" lang="{escape(language)}"{attributes}>'
                    f"{''.join(parser.parts)}</div>"
                )
            if first:
                blocks.insert(0, block)
            else:
                blocks.append(block)
        output[number] = (blocks[0], "\n".join(blocks[1:]))
    return editions, output, labels
