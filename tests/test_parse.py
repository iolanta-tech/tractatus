"""Regression checks for the extracted Gutenberg edition."""

import re
import unittest
from collections import Counter
from pathlib import Path
from shutil import copyfile
from stat import S_IMODE
from tempfile import TemporaryDirectory

import yaml

from jeeves.parse import _parse_gutenberg, _passages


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
            self.assertEqual(edition["$id"], "urn:tractatus:edition:gutenberg-1922")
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
