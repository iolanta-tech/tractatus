"""Extract the numbered passages from locally available Tractatus editions."""

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, Any

import typer
import yaml

from jeeves import pdf_editions, web_editions


_DOCUMENTATION = Path(__file__).resolve().parents[1] / "docs"
_GUTENBERG = "gutenberg-1922"
_PEARS_MCGUINNESS = "pears-mcguinness"
_IOWA_SOURCE = "iowa-map-bundle.js.txt"
_IOWA_EXPORT = "e.exports={sections:["
_SOURCE_NAME = "gutenberg-1922-bilingual.tex"
_SOURCE_URL = "https://www.gutenberg.org/files/5740/5740-t/5740-t.tex"
_GUTENBERG_TEXTS = {
    "de": ("urn:tractatus:edition:german", "Wittgenstein"),
    "en": ("urn:tractatus:edition:ogden-ramsey", "Ogden–Ramsey"),
}
_EDITION_CONTEXT = "urn:tractatus:context:edition"

_JS_STRING = r"""(?:"(?:\\[\s\S]|[^"\\])*"|'(?:\\[\s\S]|[^'\\])*')"""
_IOWA_FIELD = rf"\w+:(?:-?\d+|{_JS_STRING})"
_IOWA_RECORD = re.compile(rf"\{{{_IOWA_FIELD}(?:,{_IOWA_FIELD})*\}}")
_IOWA_STRING_FIELD = re.compile(rf"(\w+):({_JS_STRING})")
_JS_ESCAPE = re.compile(r"\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|.)", re.DOTALL)
_JS_LITERAL_ESCAPES = {
    "\\": "\\",
    '"': '"',
    "'": "'",
    "n": "\n",
    "r": "\r",
    "t": "\t",
}

_PROPOSITION = re.compile(r"\\Proposition([EG])\{([1-7](?:\.[0-9]+)?)\}")
_TOKEN = re.compile(r"\\[A-Za-z]+[ \t]*|\\[\s\S]|%[^\n]*\n?|[{}$]|[^\\%{}$]+")
_LAYOUT = re.compile(r"(?:\s+|%[^\n]*|\\enlargethispage\{[-0-9]+pt\})*")
_MATH_COMMANDS = {
    "Omega",
    "aleph",
    "binom",
    "equiv",
    "eta",
    "exists",
    "flat",
    "frac",
    "kappa",
    "ldots",
    "limits",
    "lor",
    "mu",
    "nu",
    "overline",
    "phi",
    "psi",
    "sharp",
    "sum",
    "text",
    "times",
    "vdash",
    "xi",
}
_EMPHASIS_COMMANDS = {"BookTitle", "Emph", "EmphPart", "emph", "textit"}
_SPACING_COMMANDS = {
    "AllowBreak",
    "centering",
    "footnotesize",
    "hline",
    "noindent",
    "stretchyspace",
    "verystretchyspace",
    "-",
}
_LITERAL_COMMANDS = {
    "DittoInWorten": "„ „",
    "DittoInWords": "„ „",
    "ExempliGratia": "*E.g.*",
    "False": "F",
    "IdEst": "*I.e.*",
    "UndSoWeiter": "U. s. w.",
    "Wahr": "W",
    "ZumBeispiel": "Z. B.",
    "dasHeiszt": "d. h.",
    "exempliGratia": "*e.g.*",
    "glq": "‚",
    "glqq": "„",
    "grq": "‘",
    "grqq": "“",
    "idEst": "*i.e.*",
    "quotedblbase": "„",
    "undAndere": "u. a.",
    "undSoFort": "u. s. f.",
    "zumBeispiel": "z. B.",
    " ": " ",
    ";": " ",
}
_MATH_REPLACEMENTS = {
    "BarOp": r"\mathbin{|}",
    "DotOp": r"\mathbin{.}",
    "Implies": r"\supset",
    "fivedots": r"\mathinner{\ldotp\ldotp\ldotp\ldotp\ldotp}",
    "fourdots": r"\mathinner{\ldotp\ldotp\ldotp\ldotp}",
}
_LITERAL_TEX = str.maketrans({"~": "\u00a0"})


def _readable_text(value: str) -> str:
    """Remove TeX source line wrapping and retain paragraph and block breaks."""
    paragraphs = re.split(r"\n[ \t]*\n", value.strip())
    cleaned = "\n\n".join(part.strip() for part in paragraphs if part.strip())
    return "\n".join(line.rstrip() for line in cleaned.split("\n"))


@dataclass
class _Tex:
    source: str
    position: int = 0
    notes: list[str] = field(default_factory=list)
    illustrations: list[str] = field(default_factory=list)

    def _consume(self, expression: str) -> bool:
        if self.source.startswith(expression, self.position):
            self.position += len(expression)
            return True
        return False

    def _whitespace(self) -> None:
        self.position = re.compile(r"\s*").match(self.source, self.position).end()

    def raw_group(self) -> str:
        """Read a balanced group without interpreting its contents."""
        self._whitespace()
        if not self._consume("{"):
            raise ValueError("Expected a TeX group")
        start = self.position
        depth = 1
        while token := _TOKEN.match(self.source, self.position):
            self.position = token.end()
            if token[0] == "{":
                depth += 1
            elif token[0] == "}":
                depth -= 1
                if depth == 0:
                    return self.source[start : token.start()]
        raise ValueError("Unclosed TeX group")

    def _optional(self) -> None:
        self._whitespace()
        if self._consume("["):
            end = self.source.find("]", self.position)
            if end == -1:
                raise ValueError("Unclosed optional TeX argument")
            self.position = end + 1

    def _argument(self, *, math: bool = False) -> str:
        self._whitespace()
        if not self._consume("{"):
            raise ValueError("Expected a TeX argument")
        return self.render(stop="}", math=math)

    def _environment(self, *, math: bool) -> str:
        name = self.raw_group()
        if name in {"tabular", "table*"}:
            self._optional()
        column_format = self.raw_group() if name in {"array", "tabular"} else ""
        stop = rf"\end{{{name}}}"
        if name in {"center", "table*"}:
            return "\n\n" + self.render(stop=stop, math=math) + "\n\n"
        if name in {"array", "split"}:
            start = rf"\begin{{{name}}}"
            if column_format:
                start += "{" + column_format + "}"
            return start + self.render(stop=stop, math=True) + stop
        if name == "gather*":
            content = self.render(stop=stop, math=True)
            return "\n\n$$\\begin{gathered}" + content + "\\end{gathered}$$\n\n"
        if name == "tabular":
            content = self.render(stop=stop, table=True).strip()
            rows = [
                row.strip().split("&") for row in content.split("\n") if row.strip()
            ]
            widths = [
                max(len(cell.strip()) for cell in column)
                for column in zip(*rows, strict=True)
            ]
            lines = [
                " | ".join(
                    cell.strip().ljust(width)
                    for cell, width in zip(row, widths, strict=True)
                ).rstrip()
                for row in rows
            ]
            return "\n\n```text\n" + "\n".join(lines) + "\n```\n\n"
        raise ValueError(f"Unsupported TeX environment {name}")

    def _command(self, token: str, *, math: bool, table: bool) -> str:
        name = " " if token in {"\\ ", "\\\n"} else token[1:].rstrip()
        if name == "begin":
            return self._environment(math=math)
        if name in _MATH_REPLACEMENTS:
            return _MATH_REPLACEMENTS[name] + " "
        if name == "Not":
            return r"\mathord{\thicksim}" + "{" + self._argument(math=True) + "}"
        if name in _MATH_COMMANDS:
            return token
        if name == "[":
            return "\n\n$$" + self.render(stop=r"\]", math=True) + "$$\n\n"
        if name in _EMPHASIS_COMMANDS:
            return "*" + self._argument(math=math) + "*"
        if name in _LITERAL_COMMANDS:
            return _LITERAL_COMMANDS[name] + (
                " " if token[-1].isspace() and len(token) > 2 else ""
            )
        if name in _SPACING_COMMANDS:
            return "\n" if table and name == "hline" else ""
        if name in {"PropERef", "PropGRef", "mbox"}:
            return self._argument(math=math)
        if name == "DPtypo":
            self.raw_group()
            return self._argument(math=math)
        if name == "discretionary":
            self.raw_group()
            self.raw_group()
            return self._argument(math=math)
        if name == "footnote":
            self.notes.append(_readable_text(self._argument(math=math)))
            return f"[^{len(self.notes)}]"
        if name == "Illustration":
            self._optional()
            illustration = self.raw_group()
            self.illustrations.append(f"images/{illustration}.pdf")
            return f"\n\n[Figure: {illustration}]\n\n"
        if name in {"phantom", "hspace", "enlargethispage"}:
            self.raw_group()
            return ""
        if name == "Strut":
            self._optional()
            return ""
        if name in {"raisebox", "smash"}:
            self._optional()
            if name == "raisebox":
                self.raw_group()
            return self._argument(math=math)
        if name == "\\":
            return token if math else "\n"
        raise ValueError(f"Unsupported TeX command \\{name}")

    def render(self, *, stop: str = "", math: bool = False, table: bool = False) -> str:
        result = []
        while self.position < len(self.source):
            if stop and self._consume(stop):
                return "".join(result)
            token = _TOKEN.match(self.source, self.position)
            if token is None:
                raise ValueError("Invalid TeX token")
            value = token[0]
            self.position = token.end()
            if value.startswith("%"):
                continue
            if value.startswith("\\"):
                result.append(self._command(value, math=math, table=table))
            elif value == "{":
                content = self.render(stop="}", math=math)
                result.append("{" + content + "}" if math else content)
            elif value == "}":
                raise ValueError("Unexpected closing TeX brace")
            elif value == "$":
                result.append("$" + self.render(stop="$", math=True) + "$")
            elif math:
                result.append(value)
            else:
                value = (
                    value.translate(_LITERAL_TEX).replace("``", "“").replace("''", "”")
                )
                value = value.replace("---", "—").replace("--", "–")
                paragraphs = re.split(r"\n[ \t]*\n", value)
                value = "\n\n".join(
                    re.sub(r"[ \t]*\n[ \t]*", " ", part) for part in paragraphs
                )
                result.append(value)
        if stop:
            raise ValueError(f"Missing TeX delimiter {stop}")
        return "".join(result)


class _PassageDumper(yaml.SafeDumper):
    """Use literal blocks and double quotes when YAML syntax requires quotes."""

    def choose_scalar_style(self) -> str:
        style = super().choose_scalar_style()
        return '"' if style == "'" else style


def _string(dumper: yaml.SafeDumper, value: str) -> yaml.ScalarNode:
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_PassageDumper.add_representer(str, _string)


def _passages(section: str, language: str, command: str) -> dict[str, dict[str, Any]]:
    passages = {}
    tex = _Tex(section)
    while True:
        tex.position = _LAYOUT.match(section, tex.position).end()
        if tex.position == len(section):
            return passages
        match = _PROPOSITION.match(section, tex.position)
        if match is None:
            raise ValueError(
                f"Unexpected content after proposition {next(reversed(passages), None)}"
            )
        actual_command, number = match.groups()
        if actual_command != command or number in passages:
            raise ValueError(f"Unexpected {actual_command} proposition {number}")

        tex.position = match.end()
        raw = tex.raw_group()
        body = _Tex(raw)
        try:
            text = _readable_text(body.render())
        except ValueError as error:
            raise ValueError(
                f"Gutenberg {_GUTENBERG} {language} {number}: {error}"
            ) from error
        if not text:
            raise ValueError(f"Empty {language} passage {number}")

        passage = {
            "$id": f"{_GUTENBERG_TEXTS[language][0]}:{language}:{number}",
            "$type": "Passage",
            "remark": f"urn:tractatus:remark:{number}",
            "number": number,
            "locator": f"Prop{command}:{number}",
            "text": text,
            "sourceTeX": raw,
        }
        if body.notes:
            passage["notes"] = [
                {
                    "$id": f"{passage['$id']}:note:{index}",
                    "$type": "Note",
                    "noteNumber": index,
                    "text": note,
                }
                for index, note in enumerate(body.notes, start=1)
            ]
        if body.illustrations:
            passage["illustrations"] = body.illustrations
        passages[number] = passage


def _edition_document(
    language: str, passages: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    return {
        "@context": [
            _EDITION_CONTEXT,
            {"text": {"@id": "schema:text", "@language": language}},
        ],
        "$id": _GUTENBERG_TEXTS[language][0],
        "$type": "Edition",
        "schema:name": _GUTENBERG_TEXTS[language][1],
        "schema:inLanguage": language,
        "schema:encodingFormat": "text/markdown",
        "source": f"sparqld:sources/{_SOURCE_NAME}",
        "sourceDownload": _SOURCE_URL,
        "passages": list(passages.values()),
    }


def _write_editions(
    directory: Path, edition: str, documents: dict[str, dict[str, Any]]
) -> tuple[Path, ...]:
    edition_directory = directory / "editions" / edition
    edition_directory.mkdir(parents=True, exist_ok=True)
    results = []
    with TemporaryDirectory(dir=edition_directory) as temporary:
        for language, document in documents.items():
            result = edition_directory / f"{language}.yamlld"
            output = yaml.dump(
                document,
                Dumper=_PassageDumper,
                allow_unicode=True,
                sort_keys=False,
                width=100,
            )
            temporary_path = Path(temporary) / result.name
            temporary_path.write_text(output, encoding="utf-8")
            temporary_path.chmod(0o644)
            results.append(result)
        for result in results:
            (Path(temporary) / result.name).replace(result)
    return tuple(results)


def _parse_gutenberg(directory: Path) -> tuple[Path, ...]:
    source_path = directory / "sources" / _SOURCE_NAME
    source = source_path.read_text(encoding="utf-8")
    sections = re.findall(
        r"^\\begin\{propositions\}\s*$(.*?)^\\end\{propositions\}$",
        source,
        flags=re.MULTILINE | re.DOTALL,
    )
    if len(sections) != 2:
        raise ValueError(
            f"Expected English and German proposition sections in {source_path}"
        )
    english = _passages(sections[0], "en", "E")
    german = _passages(sections[1], "de", "G")
    if list(english) != list(german):
        raise ValueError(
            "The English and German proposition numbers or their order differ"
        )
    if (
        len(english) != 526
        or next(iter(english)) != "1"
        or next(reversed(english)) != "7"
    ):
        raise ValueError("Expected the 526 propositions from 1 to 7 in each language")

    return _write_editions(
        directory,
        _GUTENBERG,
        {"en": _edition_document("en", english), "de": _edition_document("de", german)},
    )


def _decode_js_string(literal: str) -> str:
    def decode(match: re.Match[str]) -> str:
        escape = match[1]
        if escape in _JS_LITERAL_ESCAPES:
            return _JS_LITERAL_ESCAPES[escape]
        if len(escape) > 1:
            return chr(int(escape[1:], 16))
        raise ValueError(f"Unsupported JavaScript escape {match[0]!r} in Iowa text")

    return _JS_ESCAPE.sub(decode, literal[1:-1])


def _iowa_passages(bundle: str) -> dict[str, str]:
    # The first sections export is the Tractatus. Later exports are related works.
    _, _, export = bundle.partition(_IOWA_EXPORT)
    section, closing, _ = export.partition("]}},function(e){")
    records = _IOWA_RECORD.findall(section)
    if not closing or ",".join(records) != section:
        raise ValueError("Expected the Tractatus sections export in the Iowa bundle")

    passages = {}
    labels = set()
    for record in records:
        fields = dict(_IOWA_STRING_FIELD.findall(record))
        number = _decode_js_string(fields.get("label", '""'))
        if not re.fullmatch(r"[1-7](?:\.[0-9]+)?", number) or number in labels:
            raise ValueError(f"Unexpected Iowa proposition {number!r}")
        labels.add(number)
        if "pmc" in fields:
            text = _decode_js_string(fields["pmc"])
            if text:
                passages[number] = text
    if not {"1", "2", "3", "4", "5", "6", "7"} <= passages.keys():
        raise ValueError("Expected all seven primary Pears–McGuinness passages")
    return passages


def _parse_pears_mcguinness(directory: Path) -> tuple[Path, ...]:
    bundle = (directory / "sources" / _IOWA_SOURCE).read_text(encoding="utf-8")
    passages = _iowa_passages(bundle)
    edition_iri = f"urn:tractatus:edition:{_PEARS_MCGUINNESS}"
    document = {
        "@context": [
            _EDITION_CONTEXT,
            {"text": {"@id": "schema:text", "@language": "en"}},
        ],
        "$id": edition_iri,
        "$type": "Edition",
        "schema:name": "Tractatus Logico-Philosophicus, Pears–McGuinness translation",
        "source": f"sparqld:sources/{_IOWA_SOURCE}",
        "passages": [
            {
                "$id": f"{edition_iri}:en:{number}",
                "$type": "Passage",
                "remark": f"urn:tractatus:remark:{number}",
                "number": number,
                "text": passages[number],
            }
            for number in sorted(passages)
        ],
    }
    return _write_editions(directory, _PEARS_MCGUINNESS, {"en": document})


_TRANSLATIONS = {
    "spanish": ("es", "Buscató", "wittgenstein-project-spanish.pdf"),
    "wikisource-spanish": ("es", "Wikisource", "wikisource-spanish.html.txt"),
    "italian": ("it", "Lavazza", "wittgenstein-project-italian.pdf"),
    "portuguese": ("pt", "Giannotti", "wittgenstein-project-portuguese.pdf"),
    "hindi": ("hi", "Vohra", "wittgenstein-project-hindi.html.txt"),
}


def _parse_translation(slug: str, directory: Path) -> tuple[Path, ...]:
    language, name, source = _TRANSLATIONS[slug]
    path = directory / "sources" / source
    tex = (directory / "sources" / _SOURCE_NAME).read_text(encoding="utf-8")
    expected = [number for command, number in _PROPOSITION.findall(tex) if command == "E"]
    pages = {}
    missing = set()
    if slug == "hindi":
        passages = web_editions.hindi(path)
    elif slug == "wikisource-spanish":
        passages = web_editions.spanish(path)
        missing = web_editions.SPANISH_MISSING
    else:
        passages, pages = pdf_editions.read_edition(path, slug, expected)
    if set(passages) != set(expected) - missing or not all(passages.values()):
        raise ValueError(f"Unexpected or empty propositions in {source}")
    edition = f"urn:tractatus:edition:{slug}"
    data = {
        "@context": [
            _EDITION_CONTEXT,
            {"text": {"@id": "schema:text", "@language": language}},
        ],
        "$id": edition,
        "$type": "Edition",
        "schema:name": name,
        "schema:encodingFormat": "text/plain",
        "source": f"sparqld:sources/{source}",
        "passages": [
            {
                "$id": f"{edition}:{language}:{number}",
                "$type": "Passage",
                "remark": f"urn:tractatus:remark:{number}",
                "number": number,
                **({"schema:pageStart": pages[number]} if pages and number in pages else {}),
                "text": text,
            }
            for number, text in sorted(passages.items())
            if text.strip()
        ],
    }
    return _write_editions(directory, slug, {language: data})


_PARSERS = {
    _GUTENBERG: _parse_gutenberg,
    _PEARS_MCGUINNESS: _parse_pears_mcguinness,
    **{slug: partial(_parse_translation, slug) for slug in _TRANSLATIONS},
}


def parse(edition: Annotated[str | None, typer.Argument()] = None) -> None:
    """Parse EDITION or parse all available editions in parallel."""
    if edition is not None and edition not in _PARSERS:
        available = ", ".join(_PARSERS)
        raise typer.BadParameter(f"Unknown edition {edition!r}. Available: {available}")
    names = [edition] if edition is not None else list(_PARSERS)
    with ThreadPoolExecutor() as executor:
        results = executor.map(lambda name: _PARSERS[name](_DOCUMENTATION), names)
        for edition_results in results:
            for result in edition_results:
                print(f"Wrote {result.relative_to(_DOCUMENTATION.parent)}", flush=True)
