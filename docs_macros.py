"""Render the English translation from the local sparqld graph."""

from datetime import date as date_type
from html import escape
from itertools import count
from html.parser import HTMLParser
from pathlib import Path
import re

import markdown
import yaml
from jinja2 import Template
from mkdocs.structure.toc import get_toc

from reader_editions import parallel_editions
from concordance import Concordance, hierarchy


_ADR_STATUS = {
    'draft': 'Draft',
    'undecided': 'Undecided',
    'decided': 'Decided',
}


_ADR_STATUS_ADMONITION = {
    'draft': 'note',
    'undecided': 'warning',
    'decided': 'success',
}


def _human_date(value):
    if not value:
        return ''
    parsed = date_type.fromisoformat(value) if isinstance(value, str) else value
    return f'{parsed.day} {parsed.strftime("%B %Y")}'


def _adr_metadata_prerequisite(value):
    if not isinstance(value, dict):
        return ''
    title = value.get('title')
    url = value.get('url')
    if not title or not url:
        return ''
    return f'Depends on [{title}]({url})'


def _adr_metadata(date, status, prerequisite=None):
    key = str(status).lower()
    parts = [_ADR_STATUS.get(key, str(status).replace('_', ' ').title())]
    if date:
        parts.append(f':material-calendar-clock: {_human_date(date)}')
    prerequisite_part = _adr_metadata_prerequisite(prerequisite)
    if prerequisite_part:
        parts.append(prerequisite_part)
    return f'!!! {_ADR_STATUS_ADMONITION.get(key, "note")} "{" · ".join(parts)}"\n'


def _reading_toc(labels):
    _, children = hierarchy(labels)
    roots = children[""]

    def token(number, level):
        return {
            "id": number,
            "name": labels[number],
            "level": level,
            "children": [
                token(child, level + 1) for child in children[number] if children[child]
            ],
        }

    return get_toc([token(number, 2) for number in roots if children[number]])


def _remark_level(number, numbers):
    level = 0
    while len(number) > 1:
        number = number[:-1].rstrip('.')
        if number in numbers:
            level += 1
    return level


def on_page_content(html, *, page, **kwargs):
    if hasattr(page, "reading_toc"):
        page.toc = page.reading_toc
    return html


class PassageHTML(HTMLParser):
    """Keep text and presentational markup from the saved source."""

    allowed = {"a", "b", "br", "code", "hr", "li", "ol", "p", "pre", "div", "em", "span", "sub", "sup", "table", "td", "th", "tr", "var"}
    text_blocks = {"div", "li", "p", "pre", "td", "th"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.text_parts = []
        self.in_object = False
        self.figure = None

    def handle_starttag(self, tag, attrs):
        if tag == "object":
            self.in_object = True
            filename = Path(dict(attrs).get("data", "")).name
            if filename.endswith(".svg") and filename.replace(".", "").isalnum():
                self.figure = filename
        elif tag == "img" and self.in_object:
            description = dict(attrs).get("alt", "Figure")
            if self.figure:
                self.parts.append(
                    f'<img src="editions/pears-mcguinness/images/{escape(self.figure, quote=True)}" '
                    f'alt="{escape(description, quote=True)}">'
                )
            else:
                self.parts.append(f"[Illustration: {escape(description)}]")
        elif tag in self.allowed and not self.in_object:
            if tag in {"br", "hr"}:
                self.text_parts.append(" ")
            safe_attrs = []
            for name, value in attrs:
                if name == "class" and value and all(c.isalnum() or c in " -_" for c in value):
                    safe_attrs.append(f' class="{escape(value, quote=True)}"')
                elif name == "id" and value and re.fullmatch(r"[A-Za-z0-9_.:-]+", value):
                    safe_attrs.append(f' id="{escape(value, quote=True)}"')
                elif name == "href" and value and re.fullmatch(r"#[A-Za-z0-9_.:-]+", value):
                    safe_attrs.append(f' {name}="{escape(value, quote=True)}"')
                elif name in {"colspan", "rowspan"} and value and value.isdigit():
                    safe_attrs.append(f' {name}="{value}"')
            self.parts.append(f"<{tag}{''.join(safe_attrs)}>")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == "object":
            self.in_object = False
            self.figure = None
        elif tag in self.allowed and tag not in {"br", "hr"} and not self.in_object:
            self.parts.append(f"</{tag}>")
            if tag in self.text_blocks:
                self.text_parts.append(" ")

    def handle_data(self, data):
        if not self.in_object:
            self.parts.append(escape(data))
            self.text_parts.append(data)

    def toc_label(self, number):
        words = re.findall(r"[^\W_]+(?:[’'-][^\W_]+)*", "".join(self.text_parts))
        if words:
            return f"{number} {escape(' '.join(words[:2]))}…"
        return number


def _table_anchors(number, context):
    """Material derives code anchors from the closest element with an ID."""
    sequence = count(1)
    return re.sub(
        r"<pre>",
        lambda _: f'<pre id="parallel-{number}-{next(sequence)}">',
        context,
    )


def edition_groups(editions):
    groups = {}
    for key, label in editions.items():
        language, name = label.split(" · ", 1)
        groups.setdefault(language, {})[key] = name
    return groups


def define_env(env):
    @env.macro
    def adr_metadata(date, status, prerequisite=None):
        return _adr_metadata(date, status, prerequisite)

    @env.macro
    def edition_metadata():
        catalog = Path(env.project_dir, "docs/sources/sources.yamlld")
        sources = yaml.safe_load(catalog.read_text(encoding="utf-8"))["schema:hasPart"]
        template = Path(env.project_dir, "overrides/sources.html")
        return Template(template.read_text(encoding="utf-8"), autoescape=True).render(
            sources={item["$id"]: item for item in sources},
        )

    @env.macro
    def english_translation():
        query = Path(env.project_dir, "docs/queries/english-translation.rq").read_text(encoding="utf-8")
        rows = list(env.sparqld.query(query))
        if not rows:
            raise ValueError("The English translation is missing from the graph")
        grouped = {}
        for row in rows:
            number = row["number"].value
            grouped.setdefault(number, []).append(row)
        selected = {number: entries[0]["edition"].value for number, entries in grouped.items()}
        editions, parallel = parallel_editions(env, PassageHTML, selected)
        labels = {}
        env.conf.extra["editions"] = edition_groups(editions)
        env.conf.extra["term_filters"] = Concordance(env).filters()
        output = []
        for number, entries in grouped.items():
            row = entries[0]
            text = row["text"].value
            edition = row["edition"].value
            if edition == "ogden-ramsey":
                notes = [(entry["noteNumber"].value, entry["noteText"].value)
                         for entry in entries if entry["noteNumber"] is not None]
                for note_number, note_text in notes:
                    label = f"{number}-{note_number}"
                    text = text.replace(f"[^{note_number}]", f"[^{label}]")
                    text += f"\n\n[^{label}]: {note_text}"
                text = markdown.markdown(text, extensions=["footnotes", "tables", "fenced_code"])
            parser = PassageHTML()
            parser.feed(text)
            labels[number] = parser.toc_label(number)
            remark_number = escape(number)
            level = _remark_level(number, grouped)
            fragment = remark_number
            output.append(
                f'<div class="remark" id="{fragment}" data-remark="{remark_number}" data-level="{level}">'
                f'<span class="remark-legacy-anchor" id="remark-{remark_number}"></span>'
                f'<a class="remark-number" href="#{fragment}" aria-label="Remark {remark_number}">'
                f'<b>{remark_number}</b></a> '
            )
            output.append(f'<div class="passage" data-edition="{edition}" lang="en">')
            if edition == "ogden-ramsey":
                output.append('<small class="edition-note">Ogden–Ramsey translation</small> ')
            output.append("".join(parser.parts))
            output.append("</div>")
            output.append(_table_anchors(number, parallel.get(number, "")))
            output.append("</div>")
        env.page.reading_toc = _reading_toc(labels)
        return "\n".join(output)
