"""Check the parallel edition passages and their note references."""

from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile
from types import SimpleNamespace
import unittest

from sparqld import Sparqld

from tractatus.macros import PassageHTML
from tractatus.reader_editions import edition_rows, parallel_editions


class ParallelEditionTest(unittest.TestCase):
    def test_1922_passages_and_missing_text(self):
        root = Path(__file__).resolve().parents[1]
        store = Sparqld(root / "docs", patterns=("editions/**/*.yamlld",), watch=False)
        env = SimpleNamespace(project_dir=root, sparqld=store)
        editions, blocks, _ = parallel_editions(env, PassageHTML)
        rendered = {number: "".join(parts) for number, parts in blocks.items()}
        reading, comparisons = blocks["6.021"]
        self.assertIn('data-edition="pears-mcguinness">Unavailable in this edition', reading)
        self.assertNotIn("ogden-ramsey", reading)
        self.assertIn('data-edition="ogden-ramsey" lang="en" hidden', comparisons)
        proof = rendered["6.241"]
        self.assertIn("spanish.pdf#page=111", proof)
        self.assertNotIn("<img", proof)
        self.assertIn("<msup>", proof)
        reading, comparisons = blocks["6.241"]
        self.assertEqual(reading.count('class="equation"'), 4)
        self.assertEqual(comparisons.count('class="equation"'), 18)
        for edition in editions:
            passage = proof.split(f'data-edition="{edition}"', 1)[1].split("</div>", 1)[0]
            self.assertIn("<math ", passage, edition)
        for passage, _ in blocks.values():
            self.assertNotIn('class="mathmode"', passage)
        self.assertIn("<mtable>", rendered["4.31"])
        self.assertIn("<msubsup>", rendered["4.42"].split('data-edition="hindi"')[1].split("</div>")[0])
        for edition in ("spanish", "italian", "portuguese"):
            self.assertIn("<mover>", rendered["6"].split(f'data-edition="{edition}"')[1].split("</div>")[0])
        self.assertNotIn("mathmode", reading)
        self.assertNotIn("<sup>", reading)
        self.assertIn("runs as follows:", reading)
        for number in ("3.1432", "5.101", "5.5", "6.02", "6.241"):
            self.assertNotIn("$", blocks[number][1])
            self.assertIn("<math ", rendered[number])
        for edition in ("spanish", "italian", "portuguese"):
            table = rendered["5.101"].split(f'data-edition="{edition}"')[1].split("</div>")[0]
            self.assertEqual(table.count("<tr>"), 17, edition)
            self.assertNotIn("transcription\"", table, edition)
        self.assertIn("bilingual.pdf#page=85", proof)
        self.assertIn("bilingual.pdf#page=156", proof)
        self.assertNotIn("[math]", proof)
        self.assertNotIn(r"\begin{gathered}", proof)
        self.assertIn('lang="de"', rendered["1"])
        self.assertIn("जो कुछ है वही संसार है।", rendered["1"])
        self.assertIn("O mundo é tudo o que ocorre.", rendered["1"])
        self.assertIn("wittgenstein-project-italian.pdf#page=10", rendered["1"])
        self.assertIn('data-edition="spanish"', rendered["1"])
        self.assertIn('data-edition="wikisource-spanish"', rendered["1"])
        self.assertIn('data-edition="wikisource-spanish" hidden>Unavailable', rendered["2.21"])
        self.assertIn('lang="en"', rendered["1"])
        self.assertIn("Die Welt ist alles, was der Fall ist.", rendered["1"])
        self.assertIn("The world is everything that is the case.", rendered["1"])
        for edition in ("german", "ogden-ramsey"):
            note = f"{edition}-1-1"
            self.assertIn(f'id="fn:{note}"', rendered["1"])
            self.assertIn(f'href="#fn:{note}"', rendered["1"])
        self.assertIn("Die Welt ist die Gesamtheit der Tatsachen", rendered["1.1"])
        self.assertEqual(rendered["1.1"].count('lang="en"'), 2)

    def test_discovers_another_language_without_changing_the_menu(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as directory:
            target = Path(directory)
            copyfile(root / "docs/editions/reader.yamlld", target / "reader.yamlld")
            copyfile(root / "docs/editions/context.yamlld", target / "context.yamlld")
            (target / "sample.yamlld").write_text("""\
"@context":
- urn:tractatus:context:edition
- text:
    "@id": schema:text
    "@language": ru
$id: urn:tractatus:edition:sample
$type: Edition
schema:name: Test edition
passages:
- remark: urn:tractatus:remark:1
  number: "1"
  text: Пример
""")
            store = Sparqld(target, patterns=("**/*.yamlld",), watch=False)
            env = SimpleNamespace(project_dir=root, sparqld=store)
            editions, rows, _ = edition_rows(env)
            self.assertIn("RU · Test edition", editions.values())
            self.assertEqual(rows["1"]["sample"][0]["text"].value, "Пример")
