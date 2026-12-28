"""Regression checks for extracted Tractatus editions."""

import re
import unittest
from collections import Counter
from pathlib import Path
from shutil import copyfile
from stat import S_IMODE
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

from jeeves import pdf_editions
from jeeves.parse import (
    _iowa_passages,
    _parse_gutenberg,
    _parse_pears_mcguinness,
    _passages,
)


class GutenbergParserTest(unittest.TestCase):
    def test_complete_bilingual_edition(self):
        source = (
            Path(__file__).resolve().parents[1]
            / "docs"
            / "sources"
            / "gutenberg-1922-bilingual.tex"
        )
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / "sources").mkdir()
            copyfile(source, directory / "sources" / source.name)
            results = _parse_gutenberg(directory)
            first_run = {result.stem: result.read_bytes() for result in results}
            self.assertEqual(
                {result.name for result in results}, {"en.yamlld", "de.yamlld"}
            )
            for result in results:
                self.assertEqual(S_IMODE(result.stat().st_mode), 0o644)
            self.assertEqual(
                {
                    result.stem: result.read_bytes()
                    for result in _parse_gutenberg(directory)
                },
                first_run,
            )

        passages = []
        for language, output in first_run.items():
            edition = yaml.safe_load(output)
            self.assertEqual(
                edition["@context"],
                [
                    "urn:tractatus:context:edition",
                    {"text": {"@id": "schema:text", "@language": language}},
                ],
            )
            key = {"en": "ogden-ramsey", "de": "german"}[language]
            self.assertEqual(edition["$id"], f"urn:tractatus:edition:{key}")
            self.assertEqual(edition["schema:inLanguage"], language)
            self.assertEqual(edition["schema:encodingFormat"], "text/markdown")
            self.assertEqual(edition["source"], f"sparqld:sources/{source.name}")
            self.assertEqual(len(edition["passages"]), 526)
            for passage in edition["passages"]:
                self.assertEqual(
                    passage["$id"], f"{edition['$id']}:{language}:{passage['number']}"
                )
                self.assertIsInstance(passage["text"], str)
                for note in passage.get("notes", []):
                    self.assertIsInstance(note["text"], str)
            passages.extend(edition["passages"])
        expected_locators = set(
            re.findall(
                r"^\\Proposition([EG])\{([0-9.]+)\}",
                source.read_text(encoding="utf-8"),
                re.MULTILINE,
            )
        )
        self.assertEqual(len(passages), 1052)
        self.assertEqual(len({passage["$id"] for passage in passages}), len(passages))
        self.assertEqual(
            {
                tuple(passage["locator"].removeprefix("Prop").split(":"))
                for passage in passages
            },
            expected_locators,
        )
        self.assertEqual(
            set(Counter(passage["remark"] for passage in passages).values()), {2}
        )
        indexed = {passage["locator"]: passage for passage in passages}
        self.assertEqual(indexed["PropE:1"]["notes"][0]["noteNumber"], 1)
        self.assertIn(r"\footnote{", indexed["PropE:1"]["sourceTeX"])
        self.assertIn("T | T | T", indexed["PropE:4.31"]["text"])
        self.assertEqual(
            indexed["PropG:5.6331"]["illustrations"], ["images/sight-de.pdf"]
        )
        self.assertIn(r"\begin{array}{l}", indexed["PropE:6.02"]["text"])

    def test_unknown_macro_and_duplicate_label_fail(self):
        with self.assertRaisesRegex(ValueError, r"en 1: Unsupported TeX command"):
            _passages(r"\PropositionE{1}{\unknown{body}}", "en", "E")
        with self.assertRaisesRegex(ValueError, r"Unexpected E proposition 1"):
            _passages(r"\PropositionE{1}{First}\PropositionE{1}{Second}", "en", "E")


class PDFParserTest(unittest.TestCase):
    def read(self, *pages):
        with patch.object(pdf_editions, "sh") as shell:
            shell.pdftotext.return_value = "\f".join(pages)
            passages, _ = pdf_editions.read_edition("source.pdf", "spanish", ["1", "2", "7"])
        return [line.split() for line in passages["1"].splitlines() if line.strip()]

    def test_a_table_that_a_page_break_cuts_has_one_header(self):
        rows = self.read(" 1 Texto:\n\n p   q\n V   V\n\n   51", " p   q\n F   V\n\n p\n V\n\n   52", " 2 Dos\n 7 Siete\n")
        self.assertEqual(rows, [["Texto:"], ["p", "q"], ["V", "V"], ["F", "V"], ["p"], ["V"]])

    def test_a_new_table_on_the_next_page_keeps_its_header(self):
        rows = self.read(" 1 Texto:\n\n p   q\n V   V\n\n   51", " p\n V\n\n   52", " 2 Dos\n 7 Siete\n")
        self.assertEqual(rows, [["Texto:"], ["p", "q"], ["V", "V"], ["p"], ["V"]])


class IowaParserTest(unittest.TestCase):
    def test_reproduces_pears_mcguinness_edition(self):
        documentation = Path(__file__).resolve().parents[1] / "docs"
        source = documentation / "sources" / "iowa-map-bundle.js.txt"
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / "sources").mkdir()
            copyfile(source, directory / "sources" / source.name)
            (result,) = _parse_pears_mcguinness(directory)
            output = result.read_bytes()
            self.assertEqual(
                output,
                (documentation / result.relative_to(directory)).read_bytes(),
            )
            self.assertEqual(S_IMODE(result.stat().st_mode), 0o644)

        edition = yaml.safe_load(output)
        self.assertEqual(edition["source"], f"sparqld:sources/{source.name}")
        passages = {passage["number"]: passage for passage in edition["passages"]}
        self.assertEqual(len(edition["passages"]), 525)
        self.assertEqual(list(passages), sorted(passages))
        self.assertNotIn("6.021", passages)
        self.assertIn("<em>all</em>", passages["1.11"]["text"])
        self.assertIn('data="../images/theeye.svg"', passages["5.6331"]["text"])
        self.assertIn("<br />\n", passages["4.1273"]["text"])

    def test_isolates_tractatus_export_and_allows_source_updates(self):
        primary = [f'{{label:"{number}",pmc:"Text"}}' for number in range(1, 8)]
        omitted = '{label:"6.021",ogd:"Separate translation"}'
        recovered = r"""{label:"6.021",pmc:'\x3cem\x3eNumber\x3c/em\x3e\n2'}"""
        next_export = (
            ']}},function(e){e.exports={sections:[{label:"1",pmc:"Later work"}]}}'
        )
        missing_bundle = (
            "e.exports={sections:[" + ",".join([*primary, omitted]) + next_export
        )
        self.assertNotIn("6.021", _iowa_passages(missing_bundle))
        updated_bundle = missing_bundle.replace(omitted, recovered)
        self.assertEqual(_iowa_passages(updated_bundle)["6.021"], "<em>Number</em>\n2")
        with self.assertRaisesRegex(ValueError, "Unexpected Iowa proposition"):
            _iowa_passages(updated_bundle.replace(recovered, primary[0]))
