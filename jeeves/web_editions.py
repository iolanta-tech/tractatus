"""Extract numbered passages from the saved HTML editions."""

from dataclasses import dataclass, field
from html.parser import HTMLParser
import re

# Confirmed against the adjacent remarks and the 1922 edition.
SPANISH_NUMBER_CORRECTIONS = {"4.4.11": "4.411", "5.74321": "5.47321"}
SPANISH_MISSING = {"2.1513", "2.21", "3.22", "3.251", "3.26", "3.263", "4.27"}
NUMBER = re.compile(r"^([1-7](?:\.\d+)+|[1-7])\s+")
VOID = frozenset(
    "area base br col embed hr img input link meta param source track wbr".split()
)


@dataclass
class Element:
    tag: str
    attrs: dict
    children: list = field(default_factory=list)

    def descendants(self):
        yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.descendants()

    def contains_class(self, name):
        return name in (self.attrs.get("class") or "").split()


class HTMLTree(HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = Element("document", {})
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        element = Element(tag, dict(attrs))
        self.stack[-1].children.append(element)
        if tag not in VOID:
            self.stack.append(element)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def read_source(filename):
    parser = HTMLTree()
    parser.feed(filename.read_text(encoding="utf-8"))
    parser.close()
    return parser.root


def plain_text(element):
    if isinstance(element, str):
        return re.sub(r"\s+", " ", element)
    if element.contains_class("tlp-aside-par") or element.contains_class("reference"):
        return ""
    if element.tag == "img":
        return element.attrs.get("alt") or ""
    if element.tag == "sub":
        return "_(" + "".join(map(plain_text, element.children)) + ")"
    if element.tag == "br":
        return "\n"
    if element.tag == "tr":
        cells = [
            plain_text(child).strip()
            for child in element.children
            if isinstance(child, Element) and child.tag in {"td", "th"}
        ]
        return "\n" + "\t".join(cells) + "\n"
    text = "".join(map(plain_text, element.children))
    if element.tag in {
        "p",
        "div",
        "blockquote",
        "dl",
        "dd",
        "figure",
        "table",
        "caption",
    }:
        return "\n" + text + "\n"
    return text


def clean(text):
    return "\n".join(
        line.strip(" ") for line in text.splitlines() if line.strip()
    ).strip()


def add_passage(passages, number):
    if number in passages:
        raise ValueError(f"Duplicate passage {number}")
    passages[number] = []


def hindi(source):
    root = read_source(source)
    content = next(
        node for node in root.descendants() if node.contains_class("tlp-container")
    )
    passages = {}
    number = None
    for child in content.children:
        if isinstance(child, str):
            continue
        marker = next(
            (
                node
                for node in child.descendants()
                if node.contains_class("tlp-aside-par")
            ),
            None,
        )
        if marker:
            number = marker.attrs["id"]
            add_passage(passages, number)
        if number:
            passages[number].append(plain_text(child))
    return {number: clean("\n".join(parts)) for number, parts in passages.items()}


def spanish(source):
    root = read_source(source)
    passages = {}
    number = None

    def read_list(element):
        nonlocal number
        if element.tag == "li":
            body = []
            nested = []
            for child in element.children:
                if isinstance(child, Element) and child.tag in {"ul", "ol"}:
                    nested.append(child)
                else:
                    body.append(plain_text(child))
            text = clean("".join(body))
            if match := NUMBER.match(text):
                number = SPANISH_NUMBER_CORRECTIONS.get(match.group(1), match.group(1))
                add_passage(passages, number)
                passages[number].append(text[match.end() :])
            elif text:
                passages[number].append(text)
            for child in nested:
                read_list(child)
        else:
            for child in element.children:
                if isinstance(child, Element):
                    read_list(child)

    for section in root.descendants():
        if section.tag != "section" or section.attrs.get("aria-labelledby") not in set(
            "1234567"
        ):
            continue
        for child in section.children:
            if isinstance(child, str):
                continue
            if child.tag in {"ul", "ol"}:
                read_list(child)
            elif child.tag in {"table", "p"} and clean(plain_text(child)):
                passages[number].append(plain_text(child))
    return {number: clean("\n".join(parts)) for number, parts in passages.items()}
