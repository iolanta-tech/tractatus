"""Render edition choices and alternative passages from the edition graphs."""

from html import escape, unescape
from pathlib import Path

import re

import markdown
from latex2mathml.converter import convert

from tractatus.mathematics import markdown as markdown_math
from tractatus.mathematics import pears_mcguinness, plain_text


LANGUAGES = {"de": "Deutsch", "en": "English", "es": "Español", "hi": "हिन्दी", "it": "Italiano", "pt": "Português"}


def typeset(formula, display=False):
    """Keep long derivations breakable between equalities in parallel columns."""
    formula = formula.strip()
    if display and formula.startswith(r"\begin{gathered}"):
        formula = re.sub(r"\\(?:begin|end)\{(?:gathered|split)\}", "", formula)
        return "".join(typeset(line, True) for line in formula.split(r"\\") if line.strip())
    if display and "=" in formula and r"\begin" not in formula:
        # An equality in a sum's lower limit belongs to that limit.
        depth = 0
        boundaries = [0]
        for index, symbol in enumerate(formula):
            if symbol == "{":
                depth += 1
            elif symbol == "}":
                depth -= 1
            elif symbol == "=" and depth == 0:
                boundaries.append(index)
        boundaries.append(len(formula))
        terms = [formula[start:end] for start, end in zip(boundaries, boundaries[1:])]
        parts = "".join(convert(term.strip()) for term in terms if term.strip())
        return f'<div class="equation">{parts}</div>'
    return convert(formula, display="block" if display else "inline")


_MATH = r'<math [^>]*display="inline"[^>]*>(?:(?!</math>).)*</math>'
_FORMULA = rf'(?:<span class="arithmatex">{_MATH}</span>|{_MATH})'
# A line may break at a space and after a dash or a hyphen, but not at a no-break space.
_ATTACHED = r"[^ \t\r\n<>—–-]"
_ATTACHED_FORMULAS = re.compile(
    rf"(?<!{_ATTACHED}){_ATTACHED}*{_FORMULA}(?:{_ATTACHED}+{_FORMULA})*{_ATTACHED}*[—–-]?", re.S
)


def bind_formulas(html):
    """Keep each formula on one line with the quotation marks and punctuation that touch it."""
    def bind(match):
        attached = match[0]
        if re.fullmatch(_FORMULA, attached, re.S):
            return attached
        return f'<span class="unbroken">{attached}</span>'

    html = _ATTACHED_FORMULAS.sub(bind, html)
    # The emphasis closes and opens again, so that the tags stay nested.
    return re.sub(
        rf"({_FORMULA})</em>({_ATTACHED}+)", r'</em><span class="unbroken"><em>\1</em>\2</span>', html, flags=re.S
    )


_FENCED_TABLES = re.compile(
    r"(?P<opening>[“„]\s*)?(?P<tables>(?:```text\n(?:(?!```).)*```\s*)+)(?(opening)(?P<closing>[”“]))", re.S
)


def truth_tables(match):
    """Set neighbouring truth tables side by side, with the lines and quotation marks of the source."""
    tables = [
        [[cell.strip() for cell in line.split("|")] for line in table.splitlines()]
        for table in re.findall(r"```text\n(.*?)```", match["tables"], re.S)
    ]
    drawn = []
    for header, *rows in tables:
        # The classes name the left, middle and end columns, as in the Pears–McGuinness source.
        columns = ["l", *["m"] * (len(header) - 2), "e"][-len(header):]
        # The source has upright letters here.
        header = [rf"$\text{{{cell}}}$" if cell else "" for cell in header]
        drawn.append("<table class=\"truthtable\">" + "".join(
            "<tr>" + "".join(f'<{tag} class="{column}">{cell}</{tag}>' for column, cell in zip(columns, row)) + "</tr>"
            for tag, row in [("th", header), *(("td", row) for row in rows)]
        ) + "</table>")
    opening, closing = (f"<span>{mark.strip()}</span>" if mark else "" for mark in match.group("opening", "closing"))
    return f'\n\n<div class="schemata">{opening}{"".join(drawn)}{closing}</div>\n\n'


def fenced_tables(match):
    """Tell truth tables from the list of truth-functions, which has formulas in Markdown."""
    if "$" not in match["tables"]:
        return truth_tables(match)
    # Keep the translated explanations in Markdown alongside the formulas.
    rows = re.search(r"```text\n(.*?)```", match["tables"], re.S)[1]
    return "| | | |\n|---|---|---|\n" + rows.replace(r"\mathbin{|}", r"\mathbin{\vert}") + "\n"


def render_inline(parser):
    for index, part in enumerate(parser.parts):
        if "$" in part:
            parser.parts[index] = re.sub(
                r"\$([^$]+)\$", lambda match: typeset(unescape(match[1])), part
            )


def render_markdown(parser, text):
    # Sanitize passage markup before inserting generated MathML.
    text = markdown_math.convert_passage(text)
    text = _FENCED_TABLES.sub(fenced_tables, text)
    html = markdown.markdown(
        text, extensions=["footnotes", "tables", "fenced_code", "pymdownx.arithmatex"],
        extension_configs={"pymdownx.arithmatex": {
            "generic": True, "smart_dollar": False, "tex_inline_wrap": ["", ""], "tex_block_wrap": ["", ""],
        }},
    )
    parser.feed(html)
    # Markdown protects equations inside code spans and fenced truth tables.
    render_inline(parser)
    for index, part in enumerate(parser.parts):
        if part in ('<span class="arithmatex">', '<div class="arithmatex">'):
            parser.parts[index + 1] = typeset(unescape(parser.parts[index + 1]), part.startswith("<div"))


def plain_lines(text):
    """Keep each source row, including repeated headers and empty cells."""
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if not re.fullmatch(r" *p(?:[ \t]+q(?:[ \t]+r)?)?[ \t]*", line):
            yield line
            index += 1
            continue
        rows = [line.split()]
        index += 1
        while index < len(lines) and re.fullmatch(r"[ \t]*[TVF](?:[ \t]+[TVF])*[ \t]*", lines[index]):
            rows.append(lines[index].split())
            index += 1
        if len(rows) == 1:
            yield line
            continue
        width = max(map(len, rows))
        body = r" \\ ".join(" & ".join(row + [""] * (width - len(row))) for row in rows)
        yield rf"[math]\begin{{array}}{{{'|'.join('c' * width)}}}{body}\end{{array}}[/math]"


def render_plain(parser, text):
    if re.search(r"(?m)^\s*\([TVF]{4}\)", text):
        parser.parts.append('<div class="transcription">')
        render_plain_lines(parser, text)
        parser.parts.append("</div>")
    else:
        render_plain_lines(parser, text)


def render_plain_lines(parser, text):
    displayed = False
    for index, line in enumerate(plain_lines(text)):
        # A displayed formula ends its line by itself.
        if index and not displayed:
            parser.parts.append("<br>")
        displayed = False
        for part in re.split(r"(\[math\].*?\[/math\])", plain_text.convert_passage(line)):
            if part.startswith("[math]") and part.endswith("[/math]"):
                formula = part[6:-7]
                if formula.startswith(r"\displaystyle{") and formula.endswith("}"):
                    formula = formula[len(r"\displaystyle{"):-1]
                displayed = part == line
                parser.parts.append(typeset(formula, displayed))
            else:
                parser.feed(escape(part))


def link_remarks(html, numbers):
    """Link each number of a remark in the words of a passage to that remark. Formulas and links stay as they are."""
    def link(match):
        if not match["number"] or match["number"] not in numbers:
            return match[0]
        return f'<a class="remark-reference" href="#{match["number"]}">{match["number"]}</a>'

    return re.sub(
        r"(?s)<(math|a)\b.*?</\1>|<[^>]*>|(?<![\d.,])(?P<number>[1-7]\.\d+)(?!\d|[.,]\d)", link, html
    )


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
        parser.feed(pears_mcguinness.convert_passage(text))
        render_inline(parser)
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
        if row["issue"]:
            parser.parts.append('<div class="transcription">')
            parser.parts.append(escape(text))
            parser.parts.append("</div>")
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
            f' rel="noopener" aria-label="Source on PDF page {page}">PDF {page}</a>'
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
                # Markdown replaces a literal tab with spaces that depend on the tags before it.
                html = link_remarks(bind_formulas("".join(parser.parts)), grouped).replace("\t", "&#9;")
                block = (
                    f'<div class="passage" data-edition="{escape(edition)}" lang="{escape(language)}"{attributes}>'
                    f"{html}</div>"
                )
            if first:
                blocks.insert(0, block)
            else:
                blocks.append(block)
        output[number] = (blocks[0], "\n".join(blocks[1:]))
    return editions, output, labels
