"""Render the English translation from the local sparqld graph."""

from collections import defaultdict
from datetime import date as date_type
from functools import cache
from html import escape
from itertools import count
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote

import material
import yaml
from jinja2 import Template
from mkdocs.structure.toc import get_toc

from tractatus.concordance import Concordance
from tractatus.conversation import render_turn
from tractatus.reader_editions import parallel_editions
from tractatus.signs import render_signs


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


def _children(numbers):
    """Group remark numbers by their closest existing parent."""
    children = defaultdict(list)
    for number in numbers:
        parent = number[:-1].rstrip(".")
        while parent and parent not in numbers:
            parent = parent[:-1].rstrip(".")
        children[parent].append(number)
    return children


def _reading_toc(labels):
    children = _children(labels)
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


def _printed_address(url):
    """Shorten a URL for paper: no scheme, and letters instead of percent codes, except for spaces."""
    return unquote(url).replace(" ", "%20").removeprefix("https://").removeprefix("www.")


def _from_subdirectory(html):
    """Point the site's own files, written relative to the home page, one level up."""
    return re.sub(r'(href|src)="(?=(?:sources|editions)/)', r'\1="../', html)


def _share(percentage):
    return float(percentage.removesuffix("%")) / 100


def _place(plate):
    """Tell where the words of a shared plate start, and how high a wide drawing is, as shares of the page."""
    if plate.get("width", 0) <= plate.get("height", 0):
        # Without `words_from`, the drawing fills its page and the words follow it.
        return (_share(plate["words_from"]) if "words_from" in plate else 1.03), None
    # The page has the shape 3:4, and the drawing has its full width.
    height = plate["height"] / plate["width"] * 3 / 4
    return (_share(plate["words_from"]) if "words_from" in plate else height + 0.03), height


def _sheets(plates, numbers):
    """Map the first and last remark of each plate that several remarks share to the plate."""
    first, last, taken = {}, {}, set()
    for number, plate in plates.items():
        remarks = plate.get("remarks")
        if remarks is None:
            continue
        start = numbers.index(number)
        if not remarks or remarks != numbers[start:start + len(remarks)]:
            raise ValueError(f"Plate {number} needs consecutive remarks, starting with {number}: {remarks}")
        if "words_to" in plate and plate.get("own_page"):
            raise ValueError(f"Plate {number} has its words above the drawing, so it cannot have a page of its own")
        wide = plate.get("width", 0) > plate.get("height", 0)
        if not ((wide or plate.get("own_page")) and "words_from" not in plate) and not re.fullmatch(
            r"\d{1,2}(\.\d+)?%", str(plate.get("words_from"))
        ):
            raise ValueError(f"Plate {number} needs `words_from`, a percentage below 100%: {plate.get('words_from')}")
        if "words_to" in plate and not (
            re.fullmatch(r"\d{1,2}(\.\d+)?%", str(plate["words_to"]))
            and "words_from" in plate
            and _share(plate["words_from"]) < _share(plate["words_to"])
        ):
            raise ValueError(f"Plate {number} needs `words_to`, a percentage above `words_from`: {plate['words_to']}")
        shared = (set(plates) - {number} | taken) & set(remarks)
        if shared:
            raise ValueError(f"Plate {number} has remarks of another plate: {sorted(shared)}")
        taken.update(remarks)
        first[number] = last[remarks[-1]] = plate
    return first, last


def _plate(plate):
    return (
        f'<img class="plate" src="{escape(plate["file"], quote=True)}" alt="{escape(plate["alt"], quote=True)}"'
        f' width="{int(plate["width"])}" height="{int(plate["height"])}">'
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
    def source_files():
        catalog = Path(env.project_dir, "docs/sources/sources.yamlld")
        return yaml.safe_load(catalog.read_text(encoding="utf-8"))["schema:hasPart"]

    @env.macro
    def agent_turn(conversation, turn):
        return render_turn(Path(env.project_dir, "docs/conversations", conversation, turn))

    @env.macro
    def key_to_signs(text_address=""):
        return render_signs(text_address)

    @env.macro
    def edition_metadata():
        template = Path(env.project_dir, "overrides/sources.html")
        icon_dir = Path(material.__file__).parent / "templates/.icons/simple"
        icons = {
            name: (icon_dir / f"{name}.svg").read_text(encoding="utf-8")
            for name in ("creativecommons", "wikisource")
        }
        credits = Template(template.read_text(encoding="utf-8"), autoescape=True).render(
            icons=icons,
            address=_printed_address,
            sources={item["$id"]: item for item in source_files()},
        )
        return credits if env.page.is_homepage else _from_subdirectory(credits)

    @cache
    def editions_by_remark():
        editions, grouped, labels = parallel_editions(env, PassageHTML)
        env.conf.extra["editions"] = edition_groups(editions)
        return grouped, labels

    def reading(plates=None):
        plates = plates or {}
        grouped, labels = editions_by_remark()
        unknown = set(plates) - set(grouped)
        if unknown:
            raise ValueError(f"Plates for unknown remarks: {sorted(unknown)}")
        first, last = _sheets(plates, list(grouped))
        output = []
        for number, (passage, alternatives) in grouped.items():
            remark_number = escape(number)
            level = _remark_level(number, grouped)
            fragment = remark_number
            if number in first:
                plate = first[number]
                kind = "sheet own-page" if plate.get("own_page") else "sheet"
                start, drawing = _place(plate)
                place = f"--words-from: {start:g}"
                if drawing:
                    kind += " wide"
                    place += f"; --drawing: {drawing:g}"
                if "words_to" in plate:
                    kind += " words-above"
                    place += f"; --words-to: {_share(plate['words_to']):g}"
                output.append(f'<div class="{kind}" style="{place}">{_plate(plate)}')
            output.append(
                f'<div class="remark" id="{fragment}" data-remark="{remark_number}" data-level="{level}">'
                f'<span class="remark-legacy-anchor" id="remark-{remark_number}"></span>'
                f'<a class="remark-number" href="#{fragment}" aria-label="Remark {remark_number}">'
                f'<b>{remark_number}</b></a> '
            )
            output.append(passage)
            output.append(_table_anchors(number, alternatives))
            if number in plates and number not in first:
                output.append(_plate(plates[number]))
            output.append("</div>")
            if number in last:
                output.append("</div>")
        env.page.reading_toc = _reading_toc(labels)
        return "\n".join(output)

    @env.macro
    def illustrated_text():
        return _from_subdirectory(reading(env.page.meta["plates"]))

    @env.macro
    def english_translation():
        env.conf.extra["term_filters"] = Concordance(env).filters()
        return reading()
