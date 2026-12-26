"""Check the links from remarks to typescripts."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from sparqld import Sparqld

from jeeves.typescripts import read_links, write_links
from tractatus.typescripts import Typescripts

ROOT = Path(__file__).resolve().parents[1]
WAB = "http://purl.org/wittgensteinsource/ont/"
ONTOLOGY = f"""<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="{WAB}">
  <Bemerkung rdf:about="http://wittgensteinsource.org/Ts-202%2C1r%5B1%5D_d">
    <hasHtmlView>https://example.org/202</hasHtmlView>
    <isPublishedInWork rdf:resource="{WAB}instances/W-TLP%3A%202.06"/>
  </Bemerkung>
  <Bemerkung rdf:about="http://wittgensteinsource.org/Ts-203%2C4r%5B3%5D_d">
    <hasHtmlView>https://example.org/203</hasHtmlView>
    <isPublishedInWork rdf:resource="{WAB}instances/W-TLP%3A%202.132"/>
  </Bemerkung>
  <Bemerkung rdf:about="http://wittgensteinsource.org/Ms-104%2C3%5B1%5D_d">
    <hasHtmlView>https://example.org/104</hasHtmlView>
    <isPublishedInWork rdf:resource="{WAB}instances/W-PT%3A%202.06"/>
  </Bemerkung>
</rdf:RDF>"""


class TypescriptsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        store = Sparqld(ROOT / "docs", patterns=("**/*.yamlld",), watch=False)
        cls.typescripts = Typescripts(SimpleNamespace(project_dir=ROOT, sparqld=store))

    def test_remarks_link_to_each_typescript_that_has_them(self):
        transcriptions = self.typescripts.transcriptions
        self.assertEqual(len(transcriptions), 525)
        self.assertEqual(list(transcriptions["2.06"]), ["Ts-202", "Ts-203", "Ts-204"])
        self.assertEqual(self.typescripts.render("4.0141"), "")

    def test_links_follow_the_text_when_the_numbers_differ(self):
        for number, typescript, page in (
            ("5.233", "Ts-202", "Ts-202%2C28r%5B10%5D"),
            ("2.131", "Ts-203", "Ts-203%2C4r%5B3%5D"),
            ("3.142", "Ts-203", "Ts-203%2C6r%5B10%5D"),
            ("6.031", "Ts-204", "Ts-204%2C42r%5B7%5D"),
        ):
            address = f"https://wab.uib.no/nachlass/bemerkung/{page}_linear.html"
            self.assertEqual(
                [remark for remark, links in self.typescripts.transcriptions.items() if address in links[typescript]],
                [number],
            )

    def test_two_passages_in_one_typescript_are_in_page_order(self):
        line = self.typescripts.render("6.022")
        first, second = line.index(">Ts-204, passage 1</a>"), line.index(">Ts-204, passage 2</a>")
        self.assertLess(line.index("Ts-204%2C42r%5B5%5D"), first)
        self.assertLess(first, line.index("Ts-204%2C42ar%5B8%5D"))
        self.assertLess(line.index("Ts-204%2C42ar%5B8%5D"), second)

    def test_extraction_reads_the_typescripts_and_corrects_the_numbers(self):
        with TemporaryDirectory() as directory:
            ontology = Path(directory, "ontology.owl")
            ontology.write_text(ONTOLOGY, encoding="utf-8")
            links = read_links(ontology)
        self.assertEqual(
            {typescript: dict(remarks) for typescript, remarks in links.items()},
            {"Ts-202": {"2.06": ["https://example.org/202"]}, "Ts-203": {"2.131": ["https://example.org/203"]}, "Ts-204": {}},
        )

    def test_a_number_outside_the_book_stops_the_extraction(self):
        with TemporaryDirectory() as directory:
            ontology = Path(directory, "ontology.owl")
            ontology.write_text(ONTOLOGY.replace("W-TLP%3A%202.06", "W-TLP%3A%202.999"), encoding="utf-8")
            edition = Path(directory, "editions/gutenberg-1922/de.yamlld")
            edition.parent.mkdir(parents=True)
            edition.write_text('passages: [{number: "2.06"}]', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "2.999"):
                write_links(ontology, directory)


if __name__ == "__main__":
    unittest.main()
